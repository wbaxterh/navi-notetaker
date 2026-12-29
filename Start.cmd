@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe goto install
goto launch
:install
python -m venv .venv || goto failed
.venv\Scripts\python -m pip install -r requirements.txt || goto failed
:launch
if not exist build\webview\index.html (
  call npm ci || goto failed
  call npm run build:webview || goto failed
)
start "" ".venv\Scripts\pythonw.exe" "%~dp0desktop.py"
exit /b
:failed
pause
