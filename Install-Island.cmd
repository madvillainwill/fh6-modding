@echo off
rem Double-click for the Island look (a tiny pink car laps a tropical island picking up the ViBECHECK letters, then the name and version slide in): same jobs as Install-Mods.cmd.
rem ExecutionPolicy Bypass covers this one run only.
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%~dp0scripts\Install-Island.ps1"
