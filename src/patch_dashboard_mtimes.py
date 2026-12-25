from pathlib import Path
p = Path("src/dashboard.py")
s = p.read_text(encoding="utf-8")
s = s.replace('    for schema, status_path in [("v3", STATUS_V3_FILE), ("v2", STATUS_V2_FILE)]:\n        try:\n            candidate = json.loads(status_path.read_text(encoding="utf-8"))\n            if status_path.stat().st_mtime >= STATUS_FILE.stat().st_mtime:\n                data.update(candidate)\n                data["schema"] = schema\n                break\n        except Exception:\n            pass',
'''    base_mtime = STATUS_FILE.stat().st_mtime if STATUS_FILE.exists() else 0
    for schema, status_path in [("v3", STATUS_V3_FILE), ("v2", STATUS_V2_FILE)]:
        try:
            candidate = json.loads(status_path.read_text(encoding="utf-8"))
            if status_path.stat().st_mtime >= base_mtime:
                data.update(candidate)
                data["schema"] = schema
                break
        except Exception:
            pass''')
p.write_text(s, encoding="utf-8")
