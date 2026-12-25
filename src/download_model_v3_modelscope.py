from __future__ import annotations

import os

from modelscope import snapshot_download

from config import MODEL_V3_DIR, MODEL_V3_ID

MODELSCOPE_ID = os.getenv("MODELSCOPE_ID", MODEL_V3_ID)


def main() -> None:
    marker = MODEL_V3_DIR / "DOWNLOAD_COMPLETE"
    if marker.exists():
        print(f"model already present: {MODEL_V3_DIR}")
        return
    print(f"downloading {MODELSCOPE_ID} from ModelScope to {MODEL_V3_DIR}")
    snapshot_download(
        MODELSCOPE_ID,
        local_dir=str(MODEL_V3_DIR),
        revision="master",
    )
    marker.write_text("downloaded from ModelScope", encoding="utf-8")
    print(f"downloaded: {MODEL_V3_DIR}")


if __name__ == "__main__":
    main()
