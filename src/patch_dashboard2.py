from pathlib import Path
p = Path("src/dashboard.py")
s = p.read_text(encoding="utf-8")
s = s.replace('$(`bestExact`).textContent = fmt(status.best?.exact);', '$(`bestExact`).textContent = fmt(status.best?.exact ?? status.best?.quality);')
s = s.replace('$(`loss`).textContent = fmt(status.current?.loss, 4);', '$(`loss`).textContent = fmt(status.loss ?? status.current?.loss, 4);')
s = s.replace('$(`review`).textContent = `自动审查 ${fmt(status.current?.review)}`;', '$(`review`).textContent = `质量/审查 ${fmt(status.current?.quality ?? status.current?.review)}`;')
p.write_text(s, encoding="utf-8")
