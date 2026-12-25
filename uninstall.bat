@echo off
echo Uninstalling Personal Wingman ...
taskkill /F /IM PersonalWingman.exe >nul 2>&1
if exist "%LOCALAPPDATA%\PersonalWingman" rmdir /S /Q "%LOCALAPPDATA%\PersonalWingman"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$desk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Personal Wingman.lnk'; " ^
  "$start = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Personal Wingman.lnk'; " ^
  "if (Test-Path $desk) { Remove-Item $desk -Force }; " ^
  "if (Test-Path $start) { Remove-Item $start -Force };"
echo Personal Wingman has been uninstalled.
pause
