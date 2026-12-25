@echo off
cd /d "%~dp0"
set "APP_DIR=%LOCALAPPDATA%\PersonalWingman"

if exist "%~dp0PersonalWingman.exe" (
  set "EXE_SRC=%~dp0PersonalWingman.exe"
) else (
  set "EXE_SRC=%~dp0dist\PersonalWingman.exe"
)

if not exist "%EXE_SRC%" (
  echo PersonalWingman.exe not found. Building first...
  call "%~dp0build.bat"
  if not exist "%EXE_SRC%" (
    echo Install aborted because build failed.
    pause
    exit /b 1
  )
)

echo Installing Personal Wingman to %APP_DIR% ...
taskkill /F /IM PersonalWingman.exe >nul 2>&1
if not exist "%APP_DIR%" mkdir "%APP_DIR%"
copy /Y "%EXE_SRC%" "%APP_DIR%\PersonalWingman.exe" >nul

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; " ^
  "$desk = [Environment]::GetFolderPath('Desktop'); " ^
  "$s1 = $ws.CreateShortcut((Join-Path $desk 'Personal Wingman.lnk')); " ^
  "$s1.TargetPath = '%APP_DIR%\PersonalWingman.exe'; " ^
  "$s1.WorkingDirectory = '%APP_DIR%'; " ^
  "$s1.Save(); " ^
  "$start = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'; " ^
  "$s2 = $ws.CreateShortcut((Join-Path $start 'Personal Wingman.lnk')); " ^
  "$s2.TargetPath = '%APP_DIR%\PersonalWingman.exe'; " ^
  "$s2.WorkingDirectory = '%APP_DIR%'; " ^
  "$s2.Save();"

echo.
echo Installed successfully!
echo Shortcut created on Desktop and Start Menu: Personal Wingman
start "" "%APP_DIR%\PersonalWingman.exe"
