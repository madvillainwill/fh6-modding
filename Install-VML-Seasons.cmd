@echo off
rem Double-click for VML-Seasons (the clean window with the seasons: snow, leaves, showers, fireworks): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0scripts\Show-Disclaimer.ps1" || exit /b
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Seasons.ps1"
