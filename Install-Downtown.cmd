@echo off
rem Double-click for the Downtown look (2am over the city grid: two coupes tandem the blocks and pick up the letters): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Downtown.ps1"
