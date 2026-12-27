@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    py -3 -m venv .venv || python -m venv .venv
)
if not exist .venv\Scripts\python.exe goto :nopython
.venv\Scripts\python -c "import sys; sys.exit(sys.version_info < (3, 11))" || goto :nopython
.venv\Scripts\python -m pip install -q -r requirements.txt || goto :fail
start "" .venv\Scripts\pythonw.exe main.py
exit /b 0
:nopython
echo Python 3.11 or newer is required: https://www.python.org/downloads/
:fail
pause
exit /b 1
