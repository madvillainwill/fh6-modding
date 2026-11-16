@echo off
rem Double-click to open the mod menu (scripts\Mod-Menu.ps1): install, remove or repair
rem the mods in the mods folder. ExecutionPolicy Bypass covers this one run only, nothing
rem system-wide gets changed.
title FH6 mods
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Mod-Menu.ps1"
echo.
pause
