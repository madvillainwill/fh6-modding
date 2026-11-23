@echo off
rem Double-click for the Rally look (a 90s arcade rally stage at sunset, chase cam behind a sliding rally hatch): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Rally.ps1"
