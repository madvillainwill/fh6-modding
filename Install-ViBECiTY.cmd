@echo off
rem Double-click for the ViBECiTY look (a slow night cruise towards a neon city; M mutes the music): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Retro.ps1"
