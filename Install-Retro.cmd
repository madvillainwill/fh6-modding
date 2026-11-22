@echo off
rem Double-click for the trainer-style mod installer (scripts\Install-Retro.ps1): same jobs as Install-Mods.cmd,
rem with a starfield and a chiptune on top (M mutes it). ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Retro.ps1"
