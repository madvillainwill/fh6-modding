@echo off
rem Double-click for the window shaped like the word ViBECHECK (drag it by the letters): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Logo.ps1"
