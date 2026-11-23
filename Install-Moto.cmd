@echo off
rem Double-click for the Moto look (a night run on an elevated highway: our rider, a rival, a wheelie, the city streaming past): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Moto.ps1"
