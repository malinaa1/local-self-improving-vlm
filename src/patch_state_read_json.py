from pathlib import Path
p = Path("src/state.py")
s = p.read_text(encoding="utf-8")
if "def read_json(" not in s:
    s = s.replace("def read_jsonl(path: Path, limit: int | None = None) -> list[dict[str, Any]]:", "def read_json(path: Path, default: Any = None) -> Any:\n    try:\n        return json.loads(path.read_text(encoding=\"utf-8\"))\n    except Exception:\n        return default\n\n\ndef read_jsonl(path: Path, limit: int | None = None) -> list[dict[str, Any]]:")
p.write_text(s, encoding="utf-8")
