from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime, timezone

import psutil


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def nvidia_smi_snapshot() -> dict:
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
                "--format=csv,noheader,nounits",
            ],
            text=True,
            stderr=subprocess.STDOUT,
            timeout=4,
        ).strip()
        values = [x.strip() for x in out.splitlines()[0].split(",")]
        return {
            "gpu_util_pct": float(values[0]),
            "vram_used_mb": float(values[1]),
            "vram_total_mb": float(values[2]),
            "gpu_temp_c": float(values[3]) if values[3] not in ("[N/A]", "") else None,
            "gpu_power_w": float(values[4]) if values[4] not in ("[N/A]", "") else None,
        }
    except Exception as exc:
        return {"gpu_error": str(exc)}


def snapshot() -> dict:
    vm = psutil.virtual_memory()
    data = {
        "timestamp": utc_now(),
        "cpu_pct": psutil.cpu_percent(interval=None),
        "ram_used_mb": round(vm.used / 1024 / 1024, 1),
        "ram_total_mb": round(vm.total / 1024 / 1024, 1),
    }
    data.update(nvidia_smi_snapshot())
    return data
