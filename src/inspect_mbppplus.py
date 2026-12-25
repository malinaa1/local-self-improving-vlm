import json
from pathlib import Path
d=json.loads(Path('runs/top_benchmark_results.json').read_text(encoding='utf-8'))
r=[x for x in d['results'] if x['benchmark']=='MBPPPlus'][0]
for x in r['items'][:6]:
 print(x['id'],x['passed'],x['detail'][-180:].replace('\n',' '),x['output'][:180].replace('\n',' '))
