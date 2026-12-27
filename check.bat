@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    py -3 -m venv .venv || python -m venv .venv
)
.venv\Scripts\python -m pip install -q -r requirements.txt || (pause & exit /b 1)
set QT_QPA_PLATFORM=offscreen
.venv\Scripts\python -m pytest -v -rs > test_results.txt 2>&1
type test_results.txt
pause
