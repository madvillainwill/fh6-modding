@echo off
rem Double-click to open the mod installer window (scripts\Install-Gui.ps1): install, remove or
rem repair the mods in the mods folder. ExecutionPolicy Bypass covers this one run only, nothing
rem system-wide gets changed. The text menu (scripts\Mod-Menu.ps1) is a button inside the window.
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0scripts\Show-Disclaimer.ps1" || exit /b
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Gui.ps1"
