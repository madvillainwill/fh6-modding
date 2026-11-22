@echo off
rem Double-click for the arcade-racer look (square window, road, sunset, 16-bit tune; M mutes it): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Arcade.ps1"
