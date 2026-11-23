@echo off
rem Double-click for the Meet look (a late-night car meet under the overpass: cars roll in, a burnout, then red and blue and everyone scatters): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Meet.ps1"
