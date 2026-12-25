from pathlib import Path
p=Path('src/eval_v2.py')
s=p.read_text(encoding='utf-8')
s=s.replace('from scoring import exact_score, normalize, token_f1','from scoring import answer_f1, answer_score, normalize')
s=s.replace('            "exact": exact_score(pred, row.get("answer", "")),\n            "f1": token_f1(pred, row.get("answer", "")),','            "exact": answer_score(pred, row),\n            "f1": answer_f1(pred, row),')
p.write_text(s,encoding='utf-8')
