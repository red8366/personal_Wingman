@echo off
cd /d "%~dp0"
echo Starting JARVIS Blueprint HUD on http://localhost:8765 ...
echo Keep this window open while using the app.
start /b "" cmd /c "timeout /t 2 /nobreak >nul & start http://localhost:8765"
uv run server.py
pause
