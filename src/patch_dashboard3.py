from pathlib import Path
p = Path("src/dashboard.py")
lines = p.read_text(encoding="utf-8").splitlines()
for i, line in enumerate(lines):
    if "bestExact').textContent" in line:
        lines[i] = "  $('bestExact').textContent = fmt(status.best?.exact ?? status.best?.quality);"
    if "loss').textContent" in line:
        lines[i] = "  $('loss').textContent = fmt(status.loss ?? status.current?.loss, 4);"
    if "review').textContent" in line:
        lines[i] = "  $('review').textContent = `质量/审查 ${fmt(status.current?.quality ?? status.current?.review)}`;"
p.write_text("\n".join(lines) + "\n", encoding="utf-8")
