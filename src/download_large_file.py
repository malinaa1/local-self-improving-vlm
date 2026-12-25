from __future__ import annotations

import os
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = ROOT / "artifacts" / "base_model_v3"
URL = "https://hf-mirror.com/Qwen/Qwen2.5-VL-3B-Instruct/resolve/main/model-00002-of-00002.safetensors"
OUT = MODEL_DIR / "model-00002-of-00002.safetensors"
SIZE = 3526688744
THREADS = 10
PART_DIR = MODEL_DIR / ".parts_model2"


def download_part(index: int, start: int, end: int) -> tuple[int, int]:
    PART_DIR.mkdir(parents=True, exist_ok=True)
    part = PART_DIR / f"part_{index:02d}.bin"
    expected = end - start + 1
    if part.exists() and part.stat().st_size == expected:
        return index, expected
    headers = {"Range": f"bytes={start}-{end}"}
    with requests.get(URL, headers=headers, stream=True, timeout=(20, 120), allow_redirects=True) as r:
        r.raise_for_status()
        if r.status_code != 206:
            raise RuntimeError(f"part {index}: expected 206, got {r.status_code}")
        tmp = part.with_suffix(".tmp")
        with tmp.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
        if tmp.stat().st_size != expected:
            raise RuntimeError(f"part {index}: size {tmp.stat().st_size} != {expected}")
        os.replace(tmp, part)
    return index, expected


def main() -> None:
    if OUT.exists() and OUT.stat().st_size == SIZE:
        print(f"already complete: {OUT}")
        return
    chunk = (SIZE + THREADS - 1) // THREADS
    jobs = []
    for i in range(THREADS):
        start = i * chunk
        end = min(SIZE - 1, start + chunk - 1)
        jobs.append((i, start, end))
    print(f"downloading {SIZE / 1024**3:.2f} GiB in {THREADS} ranged parts")
    done = 0
    with ThreadPoolExecutor(max_workers=THREADS) as pool:
        futures = {pool.submit(download_part, *job): job for job in jobs}
        for fut in as_completed(futures):
            index, expected = fut.result()
            done += expected
            print(f"part {index:02d} complete; total {done / 1024**3:.2f}/{SIZE / 1024**3:.2f} GiB", flush=True)
    tmp_out = OUT.with_suffix(".assembling")
    with tmp_out.open("wb") as out:
        for i, _, _ in jobs:
            with (PART_DIR / f"part_{i:02d}.bin").open("rb") as f:
                shutil.copyfileobj(f, out, length=8 * 1024 * 1024)
    if tmp_out.stat().st_size != SIZE:
        raise RuntimeError(f"assembled size {tmp_out.stat().st_size} != {SIZE}")
    os.replace(tmp_out, OUT)
    print(f"complete: {OUT}")


if __name__ == "__main__":
    main()
