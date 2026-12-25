from pathlib import Path
p=Path("src/serve_model.py")
s=p.read_text(encoding="utf-8")
s=s.replace('app = FastAPI(title="Local Multimodal Model API", version="1.0.0")\nMODEL = None\nPROCESSOR = None', 'app = FastAPI(title="Local Multimodal Model API", version="1.0.0")\nMODEL = None\nPROCESSOR = None\n\n\n@app.on_event("startup")\ndef startup_event():\n    RUNTIME.load()\n')
p.write_text(s,encoding="utf-8")
