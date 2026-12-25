from __future__ import annotations

import hashlib
import json
import shutil
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "external" / "twemoji"
MANIFEST = ROOT / "data" / "external" / "twemoji_manifest.jsonl"
LICENSE_FILE = OUT_DIR / "LICENSE-GRAPHICS.txt"

CODEPOINTS = [
    0x1F600, 0x1F603, 0x1F604, 0x1F601, 0x1F606, 0x1F923, 0x1F60A, 0x1F60D,
    0x1F970, 0x1F618, 0x1F617, 0x1F61A, 0x1F619, 0x1F92A, 0x1F928, 0x1F610,
    0x1F614, 0x1F634, 0x1F637, 0x1F912, 0x1F915, 0x1F922, 0x1F92E, 0x1F927,
    0x1F635, 0x1F92F, 0x1F973, 0x1F97A, 0x1F621, 0x1F620, 0x1F47B, 0x1F47D,
    0x1F47E, 0x1F480, 0x1F4A9, 0x1F388, 0x1F389, 0x1F381, 0x1F382, 0x1F3C6,
    0x1F3C5, 0x1F3AF, 0x1F3B2, 0x1F3B3, 0x1F3AE, 0x1F579, 0x1F5A5, 0x1F4BB,
    0x1F4F1, 0x1F4F7, 0x1F4F8, 0x1F50B, 0x1F50C, 0x1F4A1, 0x1F526, 0x1F52C,
    0x1F52D, 0x1F6B2, 0x1F697, 0x1F695, 0x1F68C, 0x1F682, 0x1F6A2, 0x26F5,
    0x2708, 0x1F680, 0x1F681, 0x1F3E0, 0x1F3E1, 0x1F3EA, 0x1F3EB, 0x1F3E5,
    0x1F3E6, 0x1F3ED,
]

FACE_PREFIXES = ("GRINNING", "SMILING", "KISSING", "WINKING", "FACE", "THINKING", "NEUTRAL", "CONFUSED", "FROWNING", "ANGRY", "CRYING", "NAUSEATED", "DIZZY", "HALO", "PARTY", "CLOWN", "GHOST", "SKULL", "PILE OF POO", "ALIEN", "ROBOT")
BASE = "https://cdnjs.cloudflare.com/ajax/libs/twemoji/14.0.2/72x72/{code}.png"
LICENSE_URL = "https://unpkg.com/@twemoji/svg@15.0.0/LICENSE"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download_license() -> None:
    if LICENSE_FILE.exists():
        return
    r = requests.get(LICENSE_URL, timeout=30)
    r.raise_for_status()
    LICENSE_FILE.write_text(r.text, encoding="utf-8")


def category(name: str) -> str:
    if name.startswith(FACE_PREFIXES) or "FACE" in name:
        return "face"
    if any(token in name for token in ("CAR", "BUS", "TRUCK", "BICYCLE", "MOTOR", "SHIP", "BOAT", "AIRPLANE", "ROCKET", "TRAIN", "HELICOPTER")):
        return "vehicle"
    if any(token in name for token in ("HOUSE", "BUILDING", "HOSPITAL", "SCHOOL", "HOTEL", "STADIUM", "CASTLE")):
        return "place"
    return "object"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    download_license()
    rows = []
    for cp in CODEPOINTS:
        code = format(cp, "x")
        name = unicodedata.name(chr(cp), f"U+{cp:04X}")
        url = BASE.format(code=code)
        dest = OUT_DIR / f"{code}.png"
        if not dest.exists():
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            dest.write_bytes(r.content)
        with Image.open(dest) as im:
            im.verify()
        rows.append({
            "source": "twemoji",
            "version": "14.0.2",
            "codepoint": f"U+{cp:04X}",
            "code": code,
            "name": name.lower(),
            "category": category(name),
            "image": str(dest.relative_to(ROOT)).replace("\\", "/"),
            "source_url": url,
            "license": "CC-BY-4.0",
            "license_url": LICENSE_URL,
            "sha256": sha256(dest),
            "collected_at": datetime.now(timezone.utc).isoformat(),
        })
    MANIFEST.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"downloaded {len(rows)} Twemoji images")
    print(f"manifest: {MANIFEST}")
    print(f"license: {LICENSE_FILE}")


if __name__ == "__main__":
    main()
