from pathlib import Path
p=Path('src/run_top_benchmarks.py')
s=p.read_text(encoding='utf-8').replace('import io\n', 'import ast\nimport io\n')
p.write_text(s,encoding='utf-8')
