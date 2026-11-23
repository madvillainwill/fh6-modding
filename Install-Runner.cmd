@echo off
rem Double-click for the Runner look (a 16-bit rooftop run at night: our rabbit leaps the gaps, grinds the rails and grabs the letters): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Runner.ps1"
