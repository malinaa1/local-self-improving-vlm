from pathlib import Path
p=Path('src/run_top_benchmarks.py')
s=p.read_text(encoding='utf-8')
s=s.replace('''            match = re.search(r"assert\\s+(\\w+)\\(", test_code)
            entry = match.group(1) if match else ""
            prompt = f"Write a Python function named {entry} that solves this problem. Return only Python code.\\n\\n{r['prompt']}"''', '''            match = re.search(r"def\\s+(\\w+)\\s*\\(", str(r.get("code", "")))
            if not match:
                match = re.search(r"(?:assert|assertion)\\s*\\(\\s*(\\w+)\\s*\\(", test_code)
            entry = match.group(1) if match else ""
            prompt = f"Write a Python function named {entry} that solves this problem. Return only Python code.\\n\\n{r['prompt']}"''')
p.write_text(s,encoding='utf-8')
