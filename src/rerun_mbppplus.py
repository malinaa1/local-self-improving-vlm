import json
from pathlib import Path
from infer import load_model
from run_top_benchmarks import BENCH, OUT, run_code
model, processor = load_model()
result = run_code(model, processor, 'MBPPPlus', BENCH/'code/mbppplus.parquet', 30, 'mbppplus')
data = json.loads(OUT.read_text(encoding='utf-8'))
data['results'] = [r for r in data['results'] if r.get('benchmark') != 'MBPPPlus'] + [result]
OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='items'}, ensure_ascii=False, indent=2))
