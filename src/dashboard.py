from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from config import (
    CONTROL_FILE,
    DASHBOARD_PORT,
    METRICS_FILE,
    METRICS_V2_FILE,
    METRICS_V3_FILE,
    ROUNDS_FILE,
    ROUNDS_V2_FILE,
    ROUNDS_V3_FILE,
    RUNS_DIR,
    STATUS_FILE,
    STATUS_V2_FILE,
    STATUS_V3_FILE,
)
from state import read_control, read_jsonl, read_log, set_control

app = FastAPI(title="Self-Improving VLM Observatory")


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def current_status() -> dict:
    candidates = [("v3", STATUS_V3_FILE), ("v2", STATUS_V2_FILE), ("v1", STATUS_FILE)]
    latest = ("unknown", {})
    latest_mtime = -1.0
    for schema, path in candidates:
        if not path.exists():
            continue
        if path.stat().st_mtime > latest_mtime:
            latest_mtime = path.stat().st_mtime
            latest = (schema, _read_json(path))
    schema, data = latest
    data.setdefault("state", "unknown")
    data["schema"] = schema
    data["control"] = read_control()
    process = _read_json(RUNS_DIR / "training_v3_process.json") or _read_json(RUNS_DIR / "training_v2_process.json") or _read_json(RUNS_DIR / "training_process.json")
    data["process"] = process
    data["rounds_count"] = len(read_jsonl(ROUNDS_V3_FILE)) or len(read_jsonl(ROUNDS_V2_FILE)) or len(read_jsonl(ROUNDS_FILE))
    return data


@app.get("/api/status")
def status():
    return current_status()


@app.get("/api/history")
def history(limit: int = 200):
    return {
        "rounds": read_jsonl(ROUNDS_FILE, limit=limit),
        "rounds_v2": read_jsonl(ROUNDS_V2_FILE, limit=limit),
        "rounds_v3": read_jsonl(ROUNDS_V3_FILE, limit=limit),
        "metrics": read_jsonl(METRICS_FILE, limit=limit),
        "metrics_v2": read_jsonl(METRICS_V2_FILE, limit=limit),
        "metrics_v3": read_jsonl(METRICS_V3_FILE, limit=limit),
        "lessons": read_jsonl(RUNS_DIR / "lessons_v3.jsonl", limit=20),
    }


@app.get("/api/logs")
def logs(limit: int = 260):
    return {"lines": read_log(limit=limit)}


@app.post("/api/control")
def control(payload: dict):
    return set_control(**{k: v for k, v in payload.items() if k in {"running", "paused"}})


@app.get("/", response_class=HTMLResponse)
def index():
    return HTMLResponse(PAGE)


PAGE = r"""
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>VLM Observatory</title>
<style>
:root{
  --bg:#07111f;--panel:#0d1b2d;--panel2:#11243b;--line:#203754;--text:#e8f0fb;
  --muted:#8da4c2;--green:#3ddc97;--blue:#63a4ff;--amber:#ffbe63;--red:#ff6b7c;--purple:#b58cff;
}
*{box-sizing:border-box} html,body{margin:0;background:var(--bg);color:var(--text);font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
body{min-height:100vh;background-image:radial-gradient(circle at 15% -10%,rgba(76,132,255,.18),transparent 32%),radial-gradient(circle at 100% 0%,rgba(181,140,255,.12),transparent 28%)}
main{max-width:1440px;margin:0 auto;padding:28px 28px 50px}
header{display:flex;justify-content:space-between;gap:20px;align-items:flex-start;margin-bottom:22px}
.eyebrow{color:#70b7ff;font-size:12px;font-weight:750;letter-spacing:.18em;text-transform:uppercase}
h1{font-size:34px;line-height:1.1;margin:6px 0 8px;letter-spacing:-.04em}
.subtitle{color:var(--muted);font-size:14px}
.header-actions{display:flex;gap:10px;align-items:center;flex-wrap:wrap;justify-content:flex-end}
.pill{padding:8px 12px;border:1px solid var(--line);border-radius:999px;background:rgba(17,36,59,.72);font-size:12px;color:#bcd0ea}
.pill.live{border-color:rgba(61,220,151,.35);color:#baf7df}.pill.live:before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--green);margin-right:7px;box-shadow:0 0 12px var(--green)}
button{border:0;border-radius:10px;padding:10px 13px;background:#2468d8;color:white;font-weight:700;cursor:pointer}
button.secondary{background:#172c46;color:#d8e7fb;border:1px solid var(--line)}button:hover{filter:brightness(1.12)}
.grid{display:grid;gap:14px}.kpis{grid-template-columns:repeat(6,minmax(0,1fr));margin-bottom:14px}
.card{background:linear-gradient(180deg,rgba(17,36,59,.96),rgba(12,27,45,.96));border:1px solid var(--line);border-radius:18px;padding:18px;box-shadow:0 18px 50px rgba(0,0,0,.16)}
.kpi h3,.card h2{margin:0;color:var(--muted);font-size:12px;letter-spacing:.05em;font-weight:750;text-transform:uppercase}
.kpi .value{font-size:28px;font-weight:800;letter-spacing:-.03em;margin:10px 0 4px}.kpi .foot{color:var(--muted);font-size:12px}
.two{grid-template-columns:1.35fr .9fr}.three{grid-template-columns:1fr 1fr 1fr}
.chart-card{min-height:320px}.chart-card canvas{width:100%;height:238px;display:block;margin-top:16px;background:rgba(6,17,31,.38);border-radius:12px}
.card h2{font-size:14px;color:#d9e8fa;letter-spacing:.01em;text-transform:none}
.card-head{display:flex;justify-content:space-between;gap:10px;align-items:center}.card-head span{color:var(--muted);font-size:12px}
.legend{display:flex;gap:14px;flex-wrap:wrap;margin-top:12px;color:var(--muted);font-size:12px}.dot{width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:6px}
.cap-row{margin-top:16px}.cap-title{display:flex;justify-content:space-between;font-size:12px;color:#c6d7ed;margin-bottom:7px}.bar{height:9px;border-radius:99px;background:#1b304b;overflow:hidden;display:flex;gap:2px}.bar i{height:100%;display:block}.bar .v{background:var(--green)}.bar .t{background:var(--blue)}.bar .g{background:var(--amber)}
.progress{height:10px;background:#1a304a;border-radius:99px;overflow:hidden;margin:12px 0 7px}.progress i{display:block;height:100%;background:linear-gradient(90deg,var(--green),#70e0bd)}
table{width:100%;border-collapse:collapse;font-size:12px}th{color:#829bbd;text-align:left;font-weight:700;padding:10px 8px;border-bottom:1px solid var(--line)}td{padding:10px 8px;border-bottom:1px solid rgba(32,55,84,.7);color:#d7e4f5}tr:hover{background:rgba(36,83,139,.16)}
.tag{padding:4px 8px;border-radius:999px;font-size:11px;font-weight:750}.tag.ok{background:rgba(61,220,151,.13);color:#8bf0c6}.tag.bad{background:rgba(255,107,124,.13);color:#ff9aa5}.tag.warn{background:rgba(255,190,99,.14);color:#ffd28c}
pre{white-space:pre-wrap;word-break:break-word;max-height:360px;overflow:auto;background:#091626;border:1px solid var(--line);border-radius:12px;padding:14px;color:#a9bdd6;font-size:11px;line-height:1.55}
.lesson{padding:11px 12px;border-left:3px solid var(--purple);background:rgba(181,140,255,.08);border-radius:10px;margin-top:10px;color:#d7c9ff;font-size:12px;line-height:1.55}
.muted{color:var(--muted)}.right{text-align:right}.nowrap{white-space:nowrap}
@media(max-width:1100px){.kpis{grid-template-columns:repeat(3,1fr)}.two,.three{grid-template-columns:1fr}}
@media(max-width:650px){main{padding:18px 14px 34px}header{display:block}.header-actions{justify-content:flex-start;margin-top:14px}.kpis{grid-template-columns:repeat(2,1fr)}h1{font-size:28px}.kpi .value{font-size:23px}}
</style>
</head>
<body>
<main>
  <header>
    <div>
      <div class="eyebrow">LOCAL TRAINING OBSERVATORY</div>
      <h1>多模态模型训练与自我进化</h1>
      <div class="subtitle">能力指标、视觉证据、硬件状态与训练经验全部集中在一处。</div>
    </div>
    <div class="header-actions">
      <div id="livePill" class="pill live">系统运行中</div>
      <div id="modelPill" class="pill">Qwen2.5-VL-3B · 4-bit QLoRA</div>
      <button id="pauseBtn">暂停训练</button>
      <button id="stopBtn" class="secondary">停止训练</button>
    </div>
  </header>

  <section class="grid kpis">
    <div class="card kpi"><h3>当前轮次</h3><div id="round" class="value">-</div><div id="stateFoot" class="foot">等待状态</div></div>
    <div class="card kpi"><h3>综合质量</h3><div id="quality" class="value">-</div><div id="qualityFoot" class="foot">加权准确率、F1、视觉证据</div></div>
    <div class="card kpi"><h3>视觉精确</h3><div id="visualExact" class="value">-</div><div id="bestFoot" class="foot">最佳轮次 -</div></div>
    <div class="card kpi"><h3>视觉证据依赖</h3><div id="grounding" class="value">-</div><div id="driftFoot" class="foot">Evidence drift -</div></div>
    <div class="card kpi"><h3>幻觉误报</h3><div id="hallucination" class="value">-</div><div class="foot">不存在目标被误判比例</div></div>
    <div class="card kpi"><h3>GPU 状态</h3><div id="gpuValue" class="value">-</div><div id="gpuFoot" class="foot">显存 / 温度</div></div>
  </section>

  <section class="grid two">
    <div class="card chart-card">
      <div class="card-head"><h2>核心质量趋势</h2><span>最近轮次</span></div>
      <canvas id="qualityChart"></canvas>
      <div class="legend">
        <span><i class="dot" style="background:#3ddc97"></i>综合质量</span>
        <span><i class="dot" style="background:#63a4ff"></i>视觉精确</span>
        <span><i class="dot" style="background:#b58cff"></i>文本精确</span>
      </div>
    </div>
    <div class="card">
      <div class="card-head"><h2>能力矩阵</h2><span>当前模型版本</span></div>
      <div id="capMatrix"></div>
    </div>
  </section>

  <section class="grid three">
    <div class="card chart-card">
      <div class="card-head"><h2>视觉证据与安全</h2><span>反事实检测</span></div>
      <canvas id="groundingChart"></canvas>
      <div class="legend">
        <span><i class="dot" style="background:#3ddc97"></i>视觉依赖</span>
        <span><i class="dot" style="background:#ffbe63"></i>Evidence drift</span>
        <span><i class="dot" style="background:#ff6b7c"></i>幻觉误报</span>
      </div>
    </div>
    <div class="card chart-card">
      <div class="card-head"><h2>训练损失</h2><span>LoRA 优化过程</span></div>
      <canvas id="lossChart"></canvas>
      <div class="legend"><span><i class="dot" style="background:#70b7ff"></i>平均损失</span></div>
    </div>
    <div class="card chart-card">
      <div class="card-head"><h2>硬件实时状态</h2><span>RTX 4060</span></div>
      <canvas id="hardwareChart"></canvas>
      <div class="legend">
        <span><i class="dot" style="background:#3ddc97"></i>GPU %</span>
        <span><i class="dot" style="background:#63a4ff"></i>显存 %</span>
        <span><i class="dot" style="background:#ffbe63"></i>温度 °C</span>
      </div>
    </div>
  </section>

  <section class="grid two">
    <div class="card">
      <div class="card-head"><h2>逐轮训练记录</h2><span>回归门控与能力变化</span></div>
      <div id="roundTable" style="margin-top:10px"></div>
    </div>
    <div class="card">
      <div class="card-head"><h2>训练经验与下一轮策略</h2><span>自动归纳</span></div>
      <div id="lessonList"></div>
    </div>
  </section>

  <section class="card" style="margin-top:14px">
    <div class="card-head"><h2>运行日志</h2><span>实时追加</span></div>
    <pre id="logs">加载中...</pre>
  </section>
</main>
<script>
const $ = id => document.getElementById(id);
const colors = {green:'#3ddc97',blue:'#63a4ff',amber:'#ffbe63',red:'#ff6b7c',purple:'#b58cff',cyan:'#70b7ff'};
const fmt = (n,d=3) => (typeof n === 'number' && Number.isFinite(n)) ? n.toFixed(d) : '-';
const pct = (n,d=1) => (typeof n === 'number' && Number.isFinite(n)) ? `${(n*100).toFixed(d)}%` : '-';
const pick = (obj, keys, fallback=null) => { for (const k of keys) if (obj && obj[k] !== undefined && obj[k] !== null) return obj[k]; return fallback; };

function setupCanvas(canvas){
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  canvas.width = Math.max(1, rect.width*dpr); canvas.height = Math.max(1, rect.height*dpr);
  const ctx = canvas.getContext('2d'); ctx.setTransform(dpr,0,0,dpr,0,0);
  return {ctx,w:rect.width,h:rect.height};
}
function drawLineChart(canvas, rows, series, fixedMax=null){
  const {ctx,w,h} = setupCanvas(canvas); ctx.clearRect(0,0,w,h);
  const pad={l:36,r:14,t:16,b:24}; const iw=w-pad.l-pad.r, ih=h-pad.t-pad.b;
  const values=series.flatMap(s=>rows.map(r=>Number(s.get(r)||0)).filter(Number.isFinite));
  const max=fixedMax ?? Math.max(1, ...values)*1.12; const min=Math.min(0,...values);
  ctx.strokeStyle='rgba(115,151,195,.18)';ctx.lineWidth=1;
  for(let i=0;i<=4;i++){const y=pad.t+ih*i/4;ctx.beginPath();ctx.moveTo(pad.l,y);ctx.lineTo(w-pad.r,y);ctx.stroke();}
  series.forEach(s=>{
    ctx.beginPath();ctx.strokeStyle=s.color;ctx.lineWidth=2.2;ctx.lineJoin='round';ctx.lineCap='round';
    rows.forEach((r,i)=>{const x=pad.l+(rows.length<2?iw/2:iw*i/(rows.length-1));const v=Number(s.get(r)||0);const y=pad.t+ih*(1-(v-min)/(max-min||1));if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);});
    ctx.stroke();
    rows.forEach((r,i)=>{const x=pad.l+(rows.length<2?iw/2:iw*i/(rows.length-1));const v=Number(s.get(r)||0);const y=pad.t+ih*(1-(v-min)/(max-min||1));ctx.fillStyle=s.color;ctx.beginPath();ctx.arc(x,y,2.4,0,Math.PI*2);ctx.fill();});
  });
  ctx.fillStyle='#6f86a5';ctx.font='11px sans-serif';ctx.fillText(fmt(max,2),5,pad.t+4);ctx.fillText(fmt(min,2),5,h-pad.b);
}
function renderCaps(cap){
  const el=$('capMatrix');
  const entries=Object.entries(cap||{});
  if(!entries.length){el.innerHTML='<div class="muted">等待能力指标...</div>';return;}
  el.innerHTML=entries.map(([name,m])=>{
    const visual=Number(m.visual_exact||0),text=Number(m.text_exact||0),ground=Number(m.visual_dependence||0);
    return `<div class="cap-row"><div class="cap-title"><b>${name}</b><span>${pct(visual,0)} · text ${pct(text,0)}</span></div><div class="bar"><i class="v" style="width:${visual*100}%"></i><i class="t" style="width:${Math.max(0,text-visual)*100}%"></i><i class="g" style="width:${Math.max(0,ground-Math.max(visual,text))*100}%"></i></div></div>`;
  }).join('') + '<div class="legend"><span><i class="dot" style="background:#3ddc97"></i>视觉精确</span><span><i class="dot" style="background:#63a4ff"></i>文本增益</span><span><i class="dot" style="background:#ffbe63"></i>视觉证据</span></div>';
}
function renderTable(rounds){
  const rows=rounds.slice(-35).reverse();
  $('roundTable').innerHTML=`<div style="overflow:auto"><table><thead><tr><th>轮次</th><th>损失</th><th>质量</th><th>视觉</th><th>文本</th><th>证据依赖</th><th>幻觉</th><th>门控</th></tr></thead><tbody>${rows.map(r=>`<tr><td class="nowrap">${r.round??'-'}</td><td>${fmt(r.avg_loss,3)}</td><td>${fmt(pick(r,['after_quality','quality'],0),3)}</td><td>${pct(pick(r,['after_visual_exact','visual_exact'],0),0)}</td><td>${pct(pick(r,['after_text_exact','text_exact'],0),0)}</td><td>${pct(pick(r,['after_visual_dependence','visual_dependence'],0),0)}</td><td>${pct(pick(r,['after_hallucination_fp','hallucination_fp'],0),0)}</td><td><span class="tag ${r.kept===false?'bad':'ok'}">${r.kept===false?'回滚':'保留'}</span></td></tr>`).join('')}</tbody></table></div>`;
}
function renderLessons(lessons){
  $('lessonList').innerHTML=(lessons||[]).slice(-4).reverse().map(l=>`<div class="lesson"><b>第 ${l.round??'-'} 轮</b> · 质量 ${fmt(l.quality||l.metrics?.quality||0)}<br>${(l.lessons||[]).map(x=>'• '+x).join('<br>')}</div>`).join('') || '<div class="muted">暂无经验记录</div>';
}
async function refresh(){
  try{
    const [s,h,l]=await Promise.all([fetch('/api/status').then(r=>r.json()),fetch('/api/history?limit=120').then(r=>r.json()),fetch('/api/logs?limit=220').then(r=>r.json())]);
    const rounds=h.rounds_v3?.length?h.rounds_v3:(h.rounds_v2?.length?h.rounds_v2:h.rounds);
    const cur=s.current||s.best||{}; const hard=s.hardware||{};
    $('round').textContent=s.round??'-';
    $('stateFoot').textContent=`${s.state||'unknown'} · ${s.message||''}`;
    $('quality').textContent=fmt(pick(cur,['quality'],pick(s.best,['quality'],0)),3);
    $('visualExact').textContent=pct(pick(cur,['visual_exact'],pick(s.best,['visual_exact'],0)),1);
    $('bestFoot').textContent=`最佳轮次 ${s.best?.round??'-'} · 最佳质量 ${fmt(s.best?.quality,3)}`;
    $('grounding').textContent=pct(pick(cur,['visual_dependence'],0),1);
    $('driftFoot').textContent=`Evidence drift ${pct(pick(cur,['evidence_drift'],0),1)}`;
    $('hallucination').textContent=pct(pick(cur,['hallucination_fp'],0),1);
    $('gpuValue').textContent=`${fmt(hard.gpu_util_pct,0)}%`;
    $('gpuFoot').textContent=`显存 ${fmt(hard.vram_used_mb,0)} / ${fmt(hard.vram_total_mb,0)} MB · ${fmt(hard.gpu_temp_c,0)}°C`;
    $('livePill').textContent=s.control?.paused?'训练已暂停':'系统运行中';
    $('livePill').style.color=s.control?.paused?'#ffd28c':'#baf7df';
    $('pauseBtn').textContent=s.control?.paused?'继续训练':'暂停训练';
    renderCaps(cur.capability_metrics||s.best?.capability_metrics||{});
    renderTable(rounds); renderLessons(h.lessons);
    drawLineChart($('qualityChart'),rounds,[
      {color:colors.green,get:r=>pick(r,['after_quality','quality'],0)},
      {color:colors.blue,get:r=>pick(r,['after_visual_exact','visual_exact'],0)},
      {color:colors.purple,get:r=>pick(r,['after_text_exact','text_exact'],0)}
    ],1);
    drawLineChart($('groundingChart'),rounds,[
      {color:colors.green,get:r=>pick(r,['after_visual_dependence','visual_dependence'],0)},
      {color:colors.amber,get:r=>pick(r,['after_evidence_drift','evidence_drift'],0)},
      {color:colors.red,get:r=>pick(r,['after_hallucination_fp','hallucination_fp'],0)}
    ],1);
    drawLineChart($('lossChart'),rounds,[{color:colors.cyan,get:r=>pick(r,['avg_loss','loss'],0)}]);
    drawLineChart($('hardwareChart'),rounds,[
      {color:colors.green,get:r=>pick(r,['hardware.gpu_util_pct'],0)},
      {color:colors.blue,get:r=>(pick(r,['hardware.vram_used_mb'],0)/(pick(r,['hardware.vram_total_mb'],1)||1))*100},
      {color:colors.amber,get:r=>pick(r,['hardware.gpu_temp_c'],0)}
    ],100);
    $('logs').textContent=(l.lines||[]).join('\n');
  }catch(e){console.error(e)}
}
$('pauseBtn').onclick=async()=>{const s=await fetch('/api/status').then(r=>r.json());await fetch('/api/control',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({paused:!s.control?.paused})});refresh();};
$('stopBtn').onclick=async()=>{await fetch('/api/control',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({running:false})});refresh();};
window.addEventListener('resize',refresh); setInterval(refresh,3500); refresh();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=DASHBOARD_PORT)
