@echo off
rem Double-click for the Drift look (two R34s tandem drifting at sunset; M mutes the music): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Drift.ps1"
