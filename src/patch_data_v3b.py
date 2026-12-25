from pathlib import Path
p = Path("src/data_gen_v3.py")
lines = p.read_text(encoding="utf-8").splitlines()
out = []
for line in lines:
    if line.strip() == "OUT.write_text(\"\\n\".join(json.dumps(r, ensure_ascii=False) for r in rows) + \"\\n\", encoding=\"utf-8\")":
        out.extend([
            "    for row in rows:",
            "        q = row[\"question\"].strip()",
            "        if \"briefly with only\" not in q.lower():",
            "            q += \" Answer briefly with only the exact answer.\"",
            "            row[\"question\"] = q",
            "            row[\"text_question\"] = row[\"text_question\"].strip() + \" Answer briefly with only the exact answer.\"",
            "        if row.get(\"source\") == \"capability_benchmark\":",
            "            _, idx = row[\"id\"].split(\"_\")[:2]",
            "            bucket = int(idx) % 20",
            "            row[\"split\"] = \"train\" if bucket < 14 else (\"val\" if bucket < 17 else \"test\")",
        ])
    out.append(line)
p.write_text("\n".join(out) + "\n", encoding="utf-8")
