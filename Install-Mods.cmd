@echo off
rem Double-click to install or remove FH6 mods from the mods folder.
title FH6 mods
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Mod-Menu.ps1"
echo.
pause
