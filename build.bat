@echo off
cd /d "%~dp0"
echo Building PersonalWingman.exe ...
uv sync --python 3.12
if errorlevel 1 (
  echo Failed to sync dependencies.
  pause
  exit /b 1
)
uv run --python 3.12 pyinstaller --noconfirm --clean --onefile --windowed --name PersonalWingman --add-data "index.html;." app.py
if errorlevel 1 (
  echo Build failed.
  pause
  exit /b 1
)
echo Build succeeded: dist\PersonalWingman.exe
