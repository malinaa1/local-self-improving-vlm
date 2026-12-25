from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import secrets
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import torch
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from peft import PeftModel
from PIL import Image
from transformers import (
    AutoProcessor,
    BitsAndBytesConfig,
    Qwen2_5_VLForConditionalGeneration,
    TextIteratorStreamer,
)

ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = ROOT / "artifacts" / "base_model_v3"
ADAPTER_DIR = ROOT / "artifacts" / "best_adapter_v3"
ADAPTER_ENV = os.getenv("MODEL_ADAPTER", "")
ADAPTER_PATH = Path(ADAPTER_ENV) if ADAPTER_ENV else None
DATA_DIR = ROOT / "data"
RUNS_DIR = ROOT / "runs"
KEYS_FILE = DATA_DIR / "api_keys.json"
CREDS_FILE = DATA_DIR / "api_credentials.json"
USAGE_FILE = RUNS_DIR / "api_usage.jsonl"
MODEL_NAME = os.getenv("MODEL_NAME", "local-qwen2.5-vl-3b-v3" if ADAPTER_PATH else "local-qwen2.5-vl-3b-base")
HOST = os.getenv("API_HOST", "127.0.0.1")
PORT = int(os.getenv("API_PORT", "8000"))

app = FastAPI(title="Local Multimodal Developer API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ModelRuntime:
    def __init__(self):
        self.model = None
        self.processor = None
        self.loaded_at = None

    def load(self):
        if self.model is not None:
            return
        self.processor = AutoProcessor.from_pretrained(str(BASE_DIR), trust_remote_code=True)
        quant = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
        )
        base = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            str(BASE_DIR),
            quantization_config=quant,
            low_cpu_mem_usage=True,
            device_map={"": "cuda"},
            attn_implementation="sdpa",
        )
        if ADAPTER_PATH is not None and ADAPTER_PATH.exists():
            self.model = PeftModel.from_pretrained(base, str(ADAPTER_PATH), is_trainable=False)
        else:
            self.model = base
        self.model.eval()
        self.loaded_at = time.time()

    def ready(self) -> bool:
        return self.model is not None and self.processor is not None


RUNTIME = ModelRuntime()


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def hash_key(secret: str) -> str:
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def init_keys() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    keys = read_json(KEYS_FILE, [])
    creds = read_json(CREDS_FILE, {})
    if not keys:
        admin_secret = "sk-admin-" + secrets.token_urlsafe(32)
        dev_secret = "sk-dev-" + secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc).isoformat()
        keys = [
            {"id": "admin", "name": "Administrator", "role": "admin", "prefix": admin_secret[:12], "key_hash": hash_key(admin_secret), "created_at": now, "revoked": False},
            {"id": "developer-default", "name": "Default Developer", "role": "developer", "prefix": dev_secret[:12], "key_hash": hash_key(dev_secret), "created_at": now, "revoked": False},
        ]
        creds = {"admin_key": admin_secret, "developer_key": dev_secret, "warning": "Local-only credentials. Keep this file private."}
        write_json(KEYS_FILE, keys)
        write_json(CREDS_FILE, creds)
    return creds


CREDENTIALS = init_keys()


def authenticate(authorization: str | None, roles: set[str], x_api_key: str | None = None) -> dict:
    if authorization and authorization.startswith("Bearer "):
        secret = authorization.removeprefix("Bearer ").strip()
    elif x_api_key:
        secret = x_api_key.strip()
    else:
        raise HTTPException(status_code=401, detail="Missing Bearer or X-Api-Key")
    token_hash = hash_key(secret)
    for row in read_json(KEYS_FILE, []):
        if row.get("key_hash") == token_hash and not row.get("revoked"):
            if row.get("role") not in roles:
                raise HTTPException(status_code=403, detail="Insufficient role")
            return row
    raise HTTPException(status_code=401, detail="Invalid API key")


def track_usage(key: dict, endpoint: str, started: float, status: int, detail: str = "") -> None:
    USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "key_id": key.get("id"),
        "key_name": key.get("name"),
        "endpoint": endpoint,
        "status": status,
        "latency_ms": round((time.time() - started) * 1000, 2),
        "detail": detail,
    }
    with USAGE_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def pil_from_url(url: str) -> Image.Image:
    if url.startswith("data:"):
        header, data = url.split(",", 1)
        return Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB")
    parsed = urlparse(url)
    if parsed.scheme == "file":
        raw = unquote(parsed.path)
        if raw.startswith("/") and len(raw) > 2 and raw[2] == ":":
            raw = raw[1:]
        path = Path(raw)
    elif url.startswith("http://") or url.startswith("https://"):
        import requests

        response = requests.get(url, timeout=20)
        response.raise_for_status()
        return Image.open(io.BytesIO(response.content)).convert("RGB")
    else:
        path = Path(url)
    if not path.exists():
        raise HTTPException(status_code=400, detail=f"Image not found: {path}")
    return Image.open(path).convert("RGB")


def parse_messages(payload: dict[str, Any]) -> tuple[list[dict], list[Image.Image]]:
    messages: list[dict] = []
    images: list[Image.Image] = []
    for message in payload.get("messages", []):
        role = message.get("role", "user")
        content = message.get("content", "")
        if isinstance(content, str):
            messages.append({"role": role, "content": content})
            continue
        out = []
        for item in content:
            kind = item.get("type")
            if kind == "text":
                out.append({"type": "text", "text": item.get("text", "")})
            elif kind == "image_url":
                url = item.get("image_url", {}).get("url") or item.get("image_url")
                if url:
                    out.append({"type": "image"})
                    images.append(pil_from_url(url))
            elif kind == "image":
                out.append({"type": "image"})
                images.append(pil_from_url(item.get("url", "")))
        messages.append({"role": role, "content": out})
    if payload.get("image_path"):
        question = payload.get("question", "请描述这张图片。")
        messages.append({"role": "user", "content": [{"type": "image"}, {"type": "text", "text": question}]})
        images.append(pil_from_url(str(payload["image_path"])))
    if not messages:
        messages = [{"role": "user", "content": payload.get("question", "你好")}]
    return messages, images


def generate_from_messages(messages: list[dict], images: list[Image.Image], payload: dict[str, Any], stream: bool = False):
    RUNTIME.load()
    prompt = RUNTIME.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    enc = RUNTIME.processor(text=[prompt], images=images if images else None, return_tensors="pt", padding=True)
    enc = {k: v.to("cuda") for k, v in enc.items()}
    max_tokens = int(payload.get("max_tokens", payload.get("max_new_tokens", 256)))
    temperature = float(payload.get("temperature", 0.2))
    top_p = float(payload.get("top_p", 0.9))
    do_sample = temperature > 0.01
    kwargs = dict(
        max_new_tokens=max_tokens,
        do_sample=do_sample,
        pad_token_id=RUNTIME.processor.tokenizer.eos_token_id,
        temperature=temperature if do_sample else None,
        top_p=top_p if do_sample else None,
    )
    prompt_len = enc["input_ids"].shape[1]
    if not stream:
        with torch.no_grad():
            out = RUNTIME.model.generate(**enc, **kwargs)
        answer = RUNTIME.processor.tokenizer.decode(out[0][prompt_len:], skip_special_tokens=True).strip()
        prompt_tokens = len(RUNTIME.processor.tokenizer(prompt, add_special_tokens=False)["input_ids"])
        completion_tokens = len(RUNTIME.processor.tokenizer(answer, add_special_tokens=False)["input_ids"])
        return answer, {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens, "total_tokens": prompt_tokens + completion_tokens}
    streamer = TextIteratorStreamer(RUNTIME.processor.tokenizer, skip_prompt=True, skip_special_tokens=True)
    thread = threading.Thread(target=lambda: RUNTIME.model.generate(**enc, streamer=streamer, **kwargs), daemon=True)
    thread.start()
    return streamer, thread


def generate(payload: dict[str, Any], stream: bool = False):
    messages, images = parse_messages(payload)
    return generate_from_messages(messages, images, payload, stream=stream)


def parse_anthropic_messages(payload: dict[str, Any]) -> tuple[list[dict], list[Image.Image]]:
    messages: list[dict] = []
    images: list[Image.Image] = []
    system = payload.get("system")
    if isinstance(system, str) and system.strip():
        messages.append({"role": "system", "content": system})
    elif isinstance(system, list):
        text = "\n".join(x.get("text", "") for x in system if isinstance(x, dict) and x.get("type") == "text")
        if text:
            messages.append({"role": "system", "content": text})
    for message in payload.get("messages", []):
        role = message.get("role", "user")
        content = message.get("content", "")
        if isinstance(content, str):
            messages.append({"role": role, "content": content})
            continue
        out = []
        for item in content:
            kind = item.get("type")
            if kind == "text":
                out.append({"type": "text", "text": item.get("text", "")})
            elif kind == "image":
                source = item.get("source", {})
                if source.get("type") == "base64":
                    media = source.get("media_type", "image/png")
                    url = f"data:{media};base64,{source.get('data', '')}"
                else:
                    url = source.get("url") or item.get("url", "")
                if url:
                    out.append({"type": "image"})
                    images.append(pil_from_url(url))
        messages.append({"role": role, "content": out})
    if not messages:
        raise HTTPException(status_code=400, detail="messages is required")
    return messages, images


def anthropic_generate(payload: dict[str, Any], stream: bool = False):
    messages, images = parse_anthropic_messages(payload)
    return generate_from_messages(messages, images, payload, stream=stream)


def completion_response(answer: str, usage: dict) -> dict:
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": MODEL_NAME,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": answer}, "finish_reason": "stop"}],
        "usage": usage,
    }


@app.on_event("startup")
def startup_event():
    RUNTIME.load()


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME, "ready": RUNTIME.ready(), "loaded_at": RUNTIME.loaded_at, "api_version": "v1"}


@app.get("/v1/models")
def models(authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):
    started = time.time()
    key = authenticate(authorization, {"admin", "developer"}, x_api_key)
    track_usage(key, "/v1/models", started, 200)
    return {"object": "list", "data": [{"id": MODEL_NAME, "object": "model", "owned_by": "local"}]}


@app.post("/v1/chat/completions")
def chat_completions(payload: dict[str, Any], authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):
    started = time.time()
    key = authenticate(authorization, {"admin", "developer"}, x_api_key)
    try:
        if payload.get("stream"):
            streamer, thread = generate(payload, stream=True)

            def sse():
                for text in streamer:
                    chunk = {
                        "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": MODEL_NAME,
                        "choices": [{"index": 0, "delta": {"content": text}, "finish_reason": None}],
                    }
                    yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                thread.join()
                yield "data: [DONE]\n\n"

            track_usage(key, "/v1/chat/completions", started, 200, "stream")
            return StreamingResponse(sse(), media_type="text/event-stream")
        answer, usage = generate(payload, stream=False)
        track_usage(key, "/v1/chat/completions", started, 200, f"chars={len(answer)}")
        return JSONResponse(completion_response(answer, usage))
    except HTTPException:
        track_usage(key, "/v1/chat/completions", started, 400)
        raise
    except Exception as exc:
        track_usage(key, "/v1/chat/completions", started, 500, str(exc))
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/v1/messages")
def anthropic_messages(payload: dict[str, Any], authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):
    started = time.time()
    key = authenticate(authorization, {"admin", "developer"}, x_api_key)
    try:
        if payload.get("stream"):
            streamer, thread = anthropic_generate(payload, stream=True)

            def sse():
                message_id = f"msg_{uuid.uuid4().hex[:12]}"
                yield f"event: message_start\ndata: {json.dumps({'type': 'message_start', 'message': {'id': message_id, 'type': 'message', 'role': 'assistant', 'model': payload.get('model', MODEL_NAME), 'content': [], 'usage': {'input_tokens': 0, 'output_tokens': 0}}}, ensure_ascii=False)}\n\n"
                yield f"event: content_block_start\ndata: {json.dumps({'type': 'content_block_start', 'index': 0, 'content_block': {'type': 'text', 'text': ''}}, ensure_ascii=False)}\n\n"
                for text in streamer:
                    yield f"event: content_block_delta\ndata: {json.dumps({'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': text}}, ensure_ascii=False)}\n\n"
                thread.join()
                yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': 0}, ensure_ascii=False)}\n\n"
                yield f"event: message_delta\ndata: {json.dumps({'type': 'message_delta', 'delta': {'stop_reason': 'end_turn', 'stop_sequence': None}, 'usage': {'output_tokens': 0}}, ensure_ascii=False)}\n\n"
                yield f"event: message_stop\ndata: {json.dumps({'type': 'message_stop'}, ensure_ascii=False)}\n\n"

            track_usage(key, "/v1/messages", started, 200, "stream")
            return StreamingResponse(sse(), media_type="text/event-stream")
        answer, usage = anthropic_generate(payload, stream=False)
        track_usage(key, "/v1/messages", started, 200, f"chars={len(answer)}")
        return JSONResponse({
            "id": f"msg_{uuid.uuid4().hex[:12]}",
            "type": "message",
            "role": "assistant",
            "model": payload.get("model", MODEL_NAME),
            "content": [{"type": "text", "text": answer}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": usage["prompt_tokens"], "output_tokens": usage["completion_tokens"]},
        })
    except HTTPException:
        track_usage(key, "/v1/messages", started, 400)
        raise
    except Exception as exc:
        track_usage(key, "/v1/messages", started, 500, str(exc))
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/chat")
def api_chat(payload: dict[str, Any], authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):
    started = time.time()
    key = authenticate(authorization, {"admin", "developer"}, x_api_key)
    answer, usage = generate(payload, stream=False)
    track_usage(key, "/api/chat", started, 200, f"chars={len(answer)}")
    return {"answer": answer, "model": MODEL_NAME, "usage": usage}


@app.get("/admin/keys")
def list_keys(authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):
    started = time.time()
    key = authenticate(authorization, {"admin"}, x_api_key)
    rows = [{k: v for k, v in row.items() if k != "key_hash"} for row in read_json(KEYS_FILE, [])]
    track_usage(key, "/admin/keys", started, 200)
    return {"keys": rows}


@app.post("/admin/keys")
def create_key(payload: dict[str, Any], authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):
    started = time.time()
    admin = authenticate(authorization, {"admin"}, x_api_key)
    name = str(payload.get("name", "developer")).strip()[:64]
    role = payload.get("role", "developer")
    if role not in {"developer", "admin"}:
        raise HTTPException(status_code=400, detail="role must be developer or admin")
    secret = "sk-" + secrets.token_urlsafe(32)
    row = {"id": uuid.uuid4().hex[:12], "name": name, "role": role, "prefix": secret[:12], "key_hash": hash_key(secret), "created_at": datetime.now(timezone.utc).isoformat(), "revoked": False}
    rows = read_json(KEYS_FILE, [])
    rows.append(row)
    write_json(KEYS_FILE, rows)
    track_usage(admin, "/admin/keys", started, 201, f"created {row['id']}")
    return {"key": secret, "metadata": {k: v for k, v in row.items() if k != "key_hash"}}


@app.delete("/admin/keys/{key_id}")
def revoke_key(key_id: str, authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):
    started = time.time()
    admin = authenticate(authorization, {"admin"}, x_api_key)
    rows = read_json(KEYS_FILE, [])
    for row in rows:
        if row.get("id") == key_id:
            row["revoked"] = True
            write_json(KEYS_FILE, rows)
            track_usage(admin, "/admin/keys", started, 200, f"revoked {key_id}")
            return {"status": "revoked", "id": key_id}
    raise HTTPException(status_code=404, detail="key not found")


@app.get("/admin/usage")
def usage(authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key"), limit: int = 100):
    started = time.time()
    admin = authenticate(authorization, {"admin"}, x_api_key)
    rows = []
    if USAGE_FILE.exists():
        for line in USAGE_FILE.read_text(encoding="utf-8").splitlines()[-limit:]:
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
    track_usage(admin, "/admin/usage", started, 200)
    return {"usage": rows}


@app.get("/", response_class=HTMLResponse)
def index():
    return HTMLResponse(PAGE)


PAGE = r"""
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Local AI Developer Console</title>
<style>
:root{--bg:#07111f;--panel:#102238;--panel2:#142b46;--line:#284563;--text:#eaf3ff;--muted:#94acc8;--blue:#5c9dff;--green:#3ddc97;--amber:#ffc66d}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 0% 0%,#15365e,transparent 36%),var(--bg);color:var(--text);font-family:Inter,system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:26px 18px 48px}header{display:flex;justify-content:space-between;gap:18px;align-items:flex-start}.eyebrow{color:#78b5ff;font-size:11px;letter-spacing:.16em;font-weight:800}h1{font-size:31px;letter-spacing:-.04em;margin:6px 0}.sub{color:var(--muted);font-size:13px}.badge{border:1px solid var(--line);background:#11243b;border-radius:999px;padding:9px 12px;color:#bad3f3;font-size:12px}
.grid{display:grid;grid-template-columns:1.1fr .9fr;gap:15px;margin-top:22px}.card{background:rgba(15,32,53,.92);border:1px solid var(--line);border-radius:18px;padding:18px;box-shadow:0 18px 55px rgba(0,0,0,.16)}h2{font-size:15px;margin:0 0 13px}label{font-size:12px;color:var(--muted);display:block;margin:12px 0 6px}input,textarea,select{width:100%;border:1px solid var(--line);background:#091626;color:var(--text);border-radius:10px;padding:11px 12px;outline:none;font-size:13px}textarea{min-height:105px;resize:vertical}button{border:0;border-radius:10px;padding:11px 14px;background:var(--blue);color:white;font-weight:750;cursor:pointer;margin-top:10px}button.secondary{background:#1b3552;color:#d7e8ff;border:1px solid var(--line)}code,pre{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}pre{white-space:pre-wrap;background:#091626;border:1px solid var(--line);border-radius:11px;padding:12px;color:#b8cae1;font-size:11px;line-height:1.55;overflow:auto}
.row{display:flex;gap:9px;align-items:center}.row>button{margin-top:0}.ok{color:var(--green);font-size:12px}.muted{color:var(--muted);font-size:12px}.chat{min-height:360px;display:flex;flex-direction:column;gap:10px}.msg{padding:11px 13px;border-radius:13px;line-height:1.55;white-space:pre-wrap;word-break:break-word}.user{background:#2865c8;align-self:flex-end;max-width:86%}.assistant{background:#193452;border:1px solid var(--line);align-self:flex-start;max-width:86%}
table{width:100%;border-collapse:collapse;font-size:11px}th,td{padding:8px 7px;text-align:left;border-bottom:1px solid rgba(40,69,99,.7)}th{color:#8da9c8}.pill{padding:4px 8px;border-radius:999px;background:#1c395a;color:#bfe5d2;font-size:10px}
@media(max-width:850px){.grid{grid-template-columns:1fr}header{display:block}.badge{display:inline-block;margin-top:14px}}
</style>
</head>
<body><main>
<header><div><div class="eyebrow">LOCAL MODEL API · DEVELOPER CONSOLE</div><h1>多模态模型 API 控制台</h1><div class="sub">API 密钥鉴权、模型调用、图片输入、密钥管理和调用记录。</div></div><div id="health" class="badge">服务检查中...</div></header>
<div class="grid">
  <section class="card"><h2>API 调用测试</h2>
    <label>Developer API Key</label><input id="apiKey" type="password" placeholder="sk-dev-...">
    <div class="row"><button id="saveKey">保存密钥</button><button id="clearKey" class="secondary">清除</button><span id="keyStatus" class="muted"></span></div>
    <label>问题</label><textarea id="question">What is 2+2?</textarea>
    <label>图片（可选）</label><input id="image" type="file" accept="image/*">
    <button id="send">发送到 API</button>
    <div id="answer" style="margin-top:12px"></div>
    <h2 style="margin-top:22px">调用结果</h2><div id="chat" class="chat"></div>
  </section>
  <section class="card">
    <h2>接口信息</h2>
    <label>Base URL</label><input value="http://127.0.0.1:8000" readonly>
    <label>OpenAI Compatible</label><pre>POST /v1/chat/completions
Authorization: Bearer &lt;DEVELOPER_KEY&gt;
Content-Type: application/json</pre>
    <label>Python 示例</label><pre id="pythonCode"></pre>
    <label>curl 示例</label><pre id="curlCode"></pre>
    <label>管理员密钥（仅用于密钥管理）</label><input id="adminKey" type="password" placeholder="sk-admin-...">
    <button id="loadKeys">查看密钥列表</button>
    <button id="createKey" class="secondary">创建新的开发者密钥</button>
    <div id="adminResult" class="muted" style="margin-top:10px"></div>
  </section>
</div>
<section class="card" style="margin-top:15px"><h2>密钥列表</h2><div id="keysTable" class="muted">尚未加载</div></section>
</main>
<script>
const $=id=>document.getElementById(id); let imageData=null;
function add(role,text){const el=document.createElement('div');el.className='msg '+role;el.textContent=text;$('chat').appendChild(el);el.scrollIntoView({block:'end'});}
function save(){localStorage.setItem('local_api_key',$('apiKey').value.trim());$('keyStatus').textContent='已保存到本机浏览器';}
function key(){return $('apiKey').value.trim()||localStorage.getItem('local_api_key')||''}
function updateSnippets(){const k=key()||'<DEVELOPER_KEY>';const q=$('question').value.trim()||'What is 2+2?';$('pythonCode').textContent=`import requests\n\nr = requests.post(\n  "http://127.0.0.1:8000/v1/chat/completions",\n  headers={"Authorization": "Bearer ${k}"},\n  json={"messages": [{"role": "user", "content": "${q}"}], "max_tokens": 128}\n)\nprint(r.json()["choices"][0]["message"]["content"])`;$('curlCode').textContent=`curl http://127.0.0.1:8000/v1/chat/completions \\\n  -H "Authorization: Bearer ${k}" \\\n  -H "Content-Type: application/json" \\\n  -d '{"messages":[{"role":"user","content":"${q}"}],"max_tokens":128}'`;}
$('image').onchange=e=>{const f=e.target.files[0];if(!f)return;const r=new FileReader();r.onload=()=>imageData=r.result;r.readAsDataURL(f);};
$('saveKey').onclick=()=>{save();updateSnippets()};$('clearKey').onclick=()=>{localStorage.removeItem('local_api_key');$('apiKey').value='';$('keyStatus').textContent='';updateSnippets()};
async function send(){const k=key();if(!k){alert('请先填写 Developer API Key');return}const q=$('question').value.trim();add('user',q);const content=[{type:'text',text:q}];if(imageData)content.push({type:'image_url',image_url:{url:imageData}});try{const r=await fetch('/v1/chat/completions',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+k},body:JSON.stringify({messages:[{role:'user',content}],max_tokens:128,temperature:0.2})});if(!r.ok)throw new Error((await r.json()).detail||r.status);const d=await r.json();const a=d.choices[0].message.content;add('assistant',a);$('answer').innerHTML=`<span class="ok">请求成功 · ${d.usage.total_tokens} tokens</span>`;}catch(e){add('assistant','API 调用失败：'+e.message)}}
async function loadKeys(){const k=$('adminKey').value.trim();if(!k){alert('请填写管理员密钥');return}const r=await fetch('/admin/keys',{headers:{'Authorization':'Bearer '+k}});const d=await r.json();if(!r.ok){$('adminResult').textContent=d.detail||'请求失败';return}$('keysTable').innerHTML=`<table><tr><th>ID</th><th>名称</th><th>角色</th><th>前缀</th><th>状态</th></tr>${d.keys.map(x=>`<tr><td>${x.id}</td><td>${x.name}</td><td>${x.role}</td><td><code>${x.prefix}</code></td><td><span class="pill">${x.revoked?'已撤销':'有效'}</span></td></tr>`).join('')}</table>`;$('adminResult').textContent='密钥列表已加载';}
async function createKey(){const k=$('adminKey').value.trim();if(!k){alert('请填写管理员密钥');return}const name=prompt('开发者名称','new-developer');if(!name)return;const r=await fetch('/admin/keys',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+k},body:JSON.stringify({name,role:'developer'})});const d=await r.json();if(!r.ok){$('adminResult').textContent=d.detail||'创建失败';return}$('adminResult').innerHTML=`新密钥：<code>${d.key}</code>（仅显示一次）`;await loadKeys();}
$('send').onclick=send; $('loadKeys').onclick=loadKeys; $('createKey').onclick=createKey; $('question').addEventListener('input',updateSnippets); $('apiKey').addEventListener('input',updateSnippets);
(async()=>{try{const h=await (await fetch('/health')).json();$('health').textContent=h.ready?'模型已就绪':'模型加载中';}catch(e){$('health').textContent='服务离线'};if(localStorage.getItem('local_api_key'))$('apiKey').value=localStorage.getItem('local_api_key');updateSnippets();})();
</script></body></html>
"""


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=HOST, port=PORT)
