@echo off
rem Double-click for the NiGHTDRiVE look (a rainy 3am run out of the city, up a touge and over the bridge; M mutes the music): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-NightDrive.ps1"
