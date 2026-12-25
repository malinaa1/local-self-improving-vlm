from pathlib import Path
p=Path('src/run_top_benchmarks.py')
s=p.read_text(encoding='utf-8')
s=s.replace('''        else:
            tests = list(r["test_list"])
            test_code = "\\n".join(str(x) for x in tests) + "\\n"
            match = re.search(r"assert\\s+(\\w+)\\(", test_code)
            entry = match.group(1) if match else ""
            prompt = f"Write a Python function named {entry} that solves this problem. Return only Python code.\\n\\n{r['prompt']}"''', '''        elif kind == "mbppplus":
            test_code = str(r["test"]) + "\\n"
            match = re.search(r"assert\\s+(\\w+)\\(", test_code)
            entry = match.group(1) if match else ""
            prompt = f"Write a Python function named {entry} that solves this problem. Return only Python code.\\n\\n{r['prompt']}"
        else:
            tests = list(r["test_list"])
            test_code = "\\n".join(str(x) for x in tests) + "\\n"
            match = re.search(r"assert\\s+(\\w+)\\(", test_code)
            entry = match.group(1) if match else ""
            prompt = f"Write a Python function named {entry} that solves this problem. Return only Python code.\\n\\n{r['prompt']}"''')
p.write_text(s,encoding='utf-8')
