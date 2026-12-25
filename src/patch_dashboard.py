from pathlib import Path
p = Path("src/dashboard.py")
s = p.read_text(encoding="utf-8")
s = s.replace(
    "from config import METRICS_FILE, ROUNDS_FILE, STATUS_FILE, CONTROL_FILE, DASHBOARD_PORT",
    "from config import METRICS_FILE, ROUNDS_FILE, STATUS_FILE, CONTROL_FILE, DASHBOARD_PORT, METRICS_V2_FILE, ROUNDS_V2_FILE, STATUS_V2_FILE",
)
s = s.replace(
    "    data[\"control\"] = read_control()\n    return data",
    "    try:\n        v2 = json.loads(STATUS_V2_FILE.read_text(encoding=\"utf-8\"))\n        if STATUS_V2_FILE.stat().st_mtime >= STATUS_FILE.stat().st_mtime:\n            data.update(v2)\n            data[\"schema\"] = \"v2\"\n    except Exception:\n        pass\n    rounds = read_jsonl(ROUNDS_FILE, limit=1)\n    if rounds:\n        last = rounds[-1]\n        data.setdefault(\"best\", last.get(\"best\", {}))\n        data.setdefault(\"current\", {\n            \"exact\": last.get(\"eval_after_exact\"),\n            \"f1\": last.get(\"eval_after_f1\"),\n            \"loss\": last.get(\"avg_loss\"),\n            \"review\": last.get(\"review_score\"),\n        })\n    data[\"control\"] = read_control()\n    return data",
)
s = s.replace(
    "    return {\"rounds\": rounds, \"metrics\": metrics}",
    "    return {\n        \"rounds\": rounds,\n        \"metrics\": metrics,\n        \"rounds_v2\": read_jsonl(ROUNDS_V2_FILE, limit=limit),\n        \"metrics_v2\": read_jsonl(METRICS_V2_FILE, limit=limit),\n    }",
)
s = s.replace(
    "  const keys = ['eval_after_exact','eval_after_f1','review_score'];",
    "  const v2 = pts[0] && Object.prototype.hasOwnProperty.call(pts[0], 'after_quality');\n  const keys = v2 ? ['after_visual_exact','after_visual_f1','after_quality'] : ['eval_after_exact','eval_after_f1','review_score'];",
)
s = s.replace("drawChart(hist.rounds);", "drawChart(hist.rounds_v2?.length ? hist.rounds_v2 : hist.rounds);")
s = s.replace(
    "$('table').innerHTML = `<table><tr><th>轮次</th><th>损失</th><th>精确</th><th>F1</th><th>审查</th><th>保留</th></tr>${hist.rounds.slice(-30).reverse().map(r => `<tr><td>${r.round}</td><td>${fmt(r.avg_loss,4)}</td><td>${fmt(r.eval_after_exact)}</td><td>${fmt(r.eval_after_f1)}</td><td>${fmt(r.review_score)}</td><td>${r.kept ? '是' : '否'}</td></tr>`).join('')}</table>`;",
    "const rs = hist.rounds_v2?.length ? hist.rounds_v2 : hist.rounds;\n  $('table').innerHTML = `<table><tr><th>轮次</th><th>损失</th><th>视觉精确</th><th>F1</th><th>质量</th><th>保留</th></tr>${rs.slice(-30).reverse().map(r => `<tr><td>${r.round}</td><td>${fmt(r.avg_loss,4)}</td><td>${fmt(r.after_visual_exact ?? r.eval_after_exact)}</td><td>${fmt(r.after_visual_f1 ?? r.eval_after_f1)}</td><td>${fmt(r.after_quality ?? r.review_score)}</td><td>${r.kept ? '是' : '否'}</td></tr>`).join('')}</table>`;",
)
p.write_text(s, encoding="utf-8")
