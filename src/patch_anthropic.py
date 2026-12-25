from pathlib import Path
p = Path("src/serve_model.py")
s = p.read_text(encoding="utf-8")
s = s.replace("from fastapi import FastAPI, Header, HTTPException", "from fastapi import FastAPI, Header, HTTPException\nfrom fastapi.middleware.cors import CORSMiddleware")
s = s.replace('app = FastAPI(title="Local Multimodal Developer API", version="1.0.0")', 'app = FastAPI(title="Local Multimodal Developer API", version="1.0.0")\napp.add_middleware(\n    CORSMiddleware,\n    allow_origins=["*"],\n    allow_credentials=False,\n    allow_methods=["*"],\n    allow_headers=["*"],\n)')
s = s.replace(
    'def generate(payload: dict[str, Any], stream: bool = False):\n    RUNTIME.load()\n    messages, images = parse_messages(payload)\n',
    'def generate_from_messages(messages: list[dict], images: list[Image.Image], payload: dict[str, Any], stream: bool = False):\n    RUNTIME.load()\n',
)
s = s.replace(
    '    prompt_len = enc["input_ids"].shape[1]\n    if not stream:',
    '    prompt_len = enc["input_ids"].shape[1]\n    if not stream:',
)
s = s.replace(
    '    streamer = TextIteratorStreamer(RUNTIME.processor.tokenizer, skip_prompt=True, skip_special_tokens=True)\n    thread = threading.Thread(target=lambda: RUNTIME.model.generate(**enc, streamer=streamer, **kwargs), daemon=True)\n    thread.start()\n    return streamer, thread\n',
    '    streamer = TextIteratorStreamer(RUNTIME.processor.tokenizer, skip_prompt=True, skip_special_tokens=True)\n    thread = threading.Thread(target=lambda: RUNTIME.model.generate(**enc, streamer=streamer, **kwargs), daemon=True)\n    thread.start()\n    return streamer, thread\n\n\ndef generate(payload: dict[str, Any], stream: bool = False):\n    messages, images = parse_messages(payload)\n    return generate_from_messages(messages, images, payload, stream=stream)\n',
)
# Insert auth header support and anthropic parsing before completion_response.
anchor = 'def completion_response(answer: str, usage: dict) -> dict:'
insert = '''def parse_anthropic_messages(payload: dict[str, Any]) -> tuple[list[dict], list[Image.Image]]:
    messages: list[dict] = []
    images: list[Image.Image] = []
    system = payload.get("system")
    if isinstance(system, str) and system.strip():
        messages.append({"role": "system", "content": system})
    elif isinstance(system, list):
        text = "\\n".join(x.get("text", "") for x in system if isinstance(x, dict) and x.get("type") == "text")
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


'''
s = s.replace(anchor, insert + anchor)
# Update authenticate function to accept X-Api-Key.
s = s.replace(
    'def authenticate(authorization: str | None, roles: set[str]) -> dict:\n    if not authorization or not authorization.startswith("Bearer "):\n        raise HTTPException(status_code=401, detail="Missing Bearer API key")\n    secret = authorization.removeprefix("Bearer ").strip()',
    'def authenticate(authorization: str | None, roles: set[str], x_api_key: str | None = None) -> dict:\n    if authorization and authorization.startswith("Bearer "):\n        secret = authorization.removeprefix("Bearer ").strip()\n    elif x_api_key:\n        secret = x_api_key.strip()\n    else:\n        raise HTTPException(status_code=401, detail="Missing Bearer or X-Api-Key")'
)
# Add x_api_key params to endpoints.
s = s.replace('def models(authorization: str | None = Header(default=None)):', 'def models(authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):')
s = s.replace('def chat_completions(payload: dict[str, Any], authorization: str | None = Header(default=None)):', 'def chat_completions(payload: dict[str, Any], authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):')
s = s.replace('def api_chat(payload: dict[str, Any], authorization: str | None = Header(default=None)):', 'def api_chat(payload: dict[str, Any], authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):')
s = s.replace('def list_keys(authorization: str | None = Header(default=None)):', 'def list_keys(authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):')
s = s.replace('def create_key(payload: dict[str, Any], authorization: str | None = Header(default=None)):', 'def create_key(payload: dict[str, Any], authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):')
s = s.replace('def revoke_key(key_id: str, authorization: str | None = Header(default=None)):', 'def revoke_key(key_id: str, authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):')
s = s.replace('def usage(authorization: str | None = Header(default=None), limit: int = 100):', 'def usage(authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key"), limit: int = 100):')
s = s.replace('authenticate(authorization, {"admin", "developer"})', 'authenticate(authorization, {"admin", "developer"}, x_api_key)')
s = s.replace('authenticate(authorization, {"admin"})', 'authenticate(authorization, {"admin"}, x_api_key)')
# Add Anthropic endpoint before /api/chat.
anchor2 = '@app.post("/api/chat")'
anthropic_route = '''@app.post("/v1/messages")
def anthropic_messages(payload: dict[str, Any], authorization: str | None = Header(default=None), x_api_key: str | None = Header(default=None, alias="X-Api-Key")):
    started = time.time()
    key = authenticate(authorization, {"admin", "developer"}, x_api_key)
    try:
        if payload.get("stream"):
            streamer, thread = anthropic_generate(payload, stream=True)

            def sse():
                message_id = f"msg_{uuid.uuid4().hex[:12]}"
                yield f"event: message_start\\ndata: {json.dumps({'type': 'message_start', 'message': {'id': message_id, 'type': 'message', 'role': 'assistant', 'model': payload.get('model', MODEL_NAME), 'content': [], 'usage': {'input_tokens': 0, 'output_tokens': 0}}}, ensure_ascii=False)}\\n\\n"
                yield f"event: content_block_start\\ndata: {json.dumps({'type': 'content_block_start', 'index': 0, 'content_block': {'type': 'text', 'text': ''}}, ensure_ascii=False)}\\n\\n"
                for text in streamer:
                    yield f"event: content_block_delta\\ndata: {json.dumps({'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': text}}, ensure_ascii=False)}\\n\\n"
                thread.join()
                yield f"event: content_block_stop\\ndata: {json.dumps({'type': 'content_block_stop', 'index': 0}, ensure_ascii=False)}\\n\\n"
                yield f"event: message_delta\\ndata: {json.dumps({'type': 'message_delta', 'delta': {'stop_reason': 'end_turn', 'stop_sequence': None}, 'usage': {'output_tokens': 0}}, ensure_ascii=False)}\\n\\n"
                yield f"event: message_stop\\ndata: {json.dumps({'type': 'message_stop'}, ensure_ascii=False)}\\n\\n"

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


'''
s = s.replace(anchor2, anthropic_route + anchor2)
p.write_text(s, encoding="utf-8")
