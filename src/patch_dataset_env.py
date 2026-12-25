from pathlib import Path
p=Path('src/config.py')
s=p.read_text(encoding='utf-8')
s=s.replace('DATASET_V3_FILE = DATA_DIR / "dataset_v3.jsonl"', 'DATASET_V3_FILE = Path(os.getenv("DATASET_V3_FILE", str(DATA_DIR / "dataset_v3.jsonl")))')
p.write_text(s,encoding='utf-8')
