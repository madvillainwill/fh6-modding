@echo off
rem Double-click for the Bunny look (a cartoon platformer: the bunny knocks the ViBECHECK letters out of their blocks): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Bunny.ps1"
