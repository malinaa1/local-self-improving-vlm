from __future__ import annotations

import json

from infer import load_model
from guard_core import BASELINE_FILE, derive_probes, evaluate_candidate, save_probes, summarize


def main() -> None:
    probes = derive_probes(code_pos=17, code_neg=3)
    save_probes(probes)
    model, processor = load_model(load_adapter=False)
    items = evaluate_candidate(model, processor, probes)
    summary = summarize(items)
    BASELINE_FILE.parent.mkdir(parents=True, exist_ok=True)
    BASELINE_FILE.write_text(json.dumps({"probes": probes, "summary": summary, "items": items}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
