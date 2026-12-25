import json
from pathlib import Path
d=json.loads(Path('runs/top_benchmark_results.json').read_text(encoding='utf-8'))
r=[x for x in d['results'] if x['benchmark'].startswith('MBPP')][0]
for x in r['items'][:8]:
    print(x['id'], 'passed=', x['passed'])
    print('detail=', x['detail'][-220:].replace('\n',' '))
    print('output=', x['output'][:260].replace('\n',' '))
