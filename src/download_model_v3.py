from __future__ import annotations

import os

os.environ["HF_ENDPOINT"] = os.getenv("HF_ENDPOINT_OVERRIDE", "https://hf-mirror.com")

from huggingface_hub import snapshot_download

from config import MODEL_V3_DIR, MODEL_V3_ID


def main() -> None:
    marker = MODEL_V3_DIR / "DOWNLOAD_COMPLETE"
    if marker.exists():
        print(f"model already present: {MODEL_V3_DIR}")
        return
    print(f"downloading {MODEL_V3_ID} to {MODEL_V3_DIR}")
    snapshot_download(repo_id=MODEL_V3_ID, local_dir=str(MODEL_V3_DIR), max_workers=4)
    marker.write_text("downloaded", encoding="utf-8")
    print(f"downloaded: {MODEL_V3_DIR}")


if __name__ == "__main__":
    main()
