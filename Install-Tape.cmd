@echo off
rem Double-click for the Tape look (2am in a car with a ViBECHECK mixtape in the tape deck; the name and version scroll across its neon display): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Tape.ps1"
