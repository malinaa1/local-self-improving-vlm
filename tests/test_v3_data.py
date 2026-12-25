from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
rows=[json.loads(x) for x in (ROOT/'data/dataset_v3.jsonl').read_text(encoding='utf-8').splitlines() if x.strip()]
assert rows
assert {'train','val','test'} <= {r['split'] for r in rows}
assert {'image_recognition','reading','code','chart','comprehension'} <= {r['capability'] for r in rows}
for r in rows:
    assert (ROOT/r['image']).exists()
    assert r['question'] and r['answer'] and r['text_question'] and r['text_answer']
print('v3 dataset tests passed')

