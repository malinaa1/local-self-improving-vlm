from __future__ import annotations

import argparse
import os

os.environ["HF_ENDPOINT"] = os.getenv("HF_ENDPOINT_OVERRIDE", "https://hf-mirror.com")

from huggingface_hub import snapshot_download

from config import MODEL_DIR, MODEL_ID


def download() -> None:
    endpoint = os.environ["HF_ENDPOINT"]
    required = [
        MODEL_DIR / "config.json",
        MODEL_DIR / "model.safetensors.index.json",
        MODEL_DIR / "model-00001-of-00002.safetensors",
        MODEL_DIR / "model-00002-of-00002.safetensors",
    ]
    marker = MODEL_DIR / "DOWNLOAD_COMPLETE"
    if marker.exists() or all(p.exists() and p.stat().st_size > 0 for p in required):
        marker.write_text("downloaded", encoding="utf-8")
        print(f"model already present: {MODEL_DIR}")
        return
    print(f"downloading {MODEL_ID} from {endpoint} to {MODEL_DIR}")
    snapshot_download(
        repo_id=MODEL_ID,
        local_dir=str(MODEL_DIR),
        local_dir_use_symlinks=False,
        resume_download=True,
        max_workers=4,
    )
    marker.write_text("downloaded", encoding="utf-8")
    print(f"downloaded: {MODEL_DIR}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.parse_args()
    download()
