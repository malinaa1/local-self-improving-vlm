from pathlib import Path
p = Path("src/dashboard.py")
s = p.read_text(encoding="utf-8")
s = s.replace("METRICS_V2_FILE, ROUNDS_V2_FILE, STATUS_V2_FILE", "METRICS_V2_FILE, ROUNDS_V2_FILE, STATUS_V2_FILE, METRICS_V3_FILE, ROUNDS_V3_FILE, STATUS_V3_FILE")
s = s.replace(
    '    try:\n        v2 = json.loads(STATUS_V2_FILE.read_text(encoding="utf-8"))\n        if STATUS_V2_FILE.stat().st_mtime >= STATUS_FILE.stat().st_mtime:\n            data.update(v2)\n            data["schema"] = "v2"\n    except Exception:\n        pass',
    '    for schema, status_path in [("v3", STATUS_V3_FILE), ("v2", STATUS_V2_FILE)]:\n        try:\n            candidate = json.loads(status_path.read_text(encoding="utf-8"))\n            if status_path.stat().st_mtime >= STATUS_FILE.stat().st_mtime:\n                data.update(candidate)\n                data["schema"] = schema\n                break\n        except Exception:\n            pass',
)
s = s.replace(
    '        "rounds_v2": read_jsonl(ROUNDS_V2_FILE, limit=limit),\n        "metrics_v2": read_jsonl(METRICS_V2_FILE, limit=limit),',
    '        "rounds_v2": read_jsonl(ROUNDS_V2_FILE, limit=limit),\n        "metrics_v2": read_jsonl(METRICS_V2_FILE, limit=limit),\n        "rounds_v3": read_jsonl(ROUNDS_V3_FILE, limit=limit),\n        "metrics_v3": read_jsonl(METRICS_V3_FILE, limit=limit),',
)
s = s.replace("drawChart(hist.rounds_v2?.length ? hist.rounds_v2 : hist.rounds);", "drawChart(hist.rounds_v3?.length ? hist.rounds_v3 : (hist.rounds_v2?.length ? hist.rounds_v2 : hist.rounds));")
s = s.replace("const rs = hist.rounds_v2?.length ? hist.rounds_v2 : hist.rounds;", "const rs = hist.rounds_v3?.length ? hist.rounds_v3 : (hist.rounds_v2?.length ? hist.rounds_v2 : hist.rounds);")
p.write_text(s, encoding="utf-8")
