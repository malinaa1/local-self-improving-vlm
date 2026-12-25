import json
from pathlib import Path
from infer import load_model
from run_top_benchmarks import BENCH, OUT, run_code
model, processor = load_model()
result = run_code(model, processor, 'MBPP-sanitized-test', BENCH/'code/mbpp_test.parquet', 30, 'mbpp')
data = json.loads(OUT.read_text(encoding='utf-8'))
data['results'] = [r for r in data['results'] if r.get('benchmark') != 'MBPP-sanitized-test'] + [result]
OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='items'}, ensure_ascii=False, indent=2))
