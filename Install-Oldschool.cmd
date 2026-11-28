@echo off
rem Old-school text menu: the numbered list in the console, no window. Same installs as the rest.
rem ExecutionPolicy Bypass covers this one run only, nothing system-wide gets changed.
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0scripts\Show-Disclaimer.ps1" || exit /b
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Mod-Menu.ps1"
