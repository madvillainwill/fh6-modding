@echo off
rem Double-click for the Quest look (an old point-and-type adventure screen: talk your way past the bouncer at the ViBECHECK Lounge): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Quest.ps1"
