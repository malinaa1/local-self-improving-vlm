@echo off
cd /d "%~dp0"
set PYTHONPATH=%cd%\src
".venv\Scripts\python.exe" "src\serve_model.py" %*
