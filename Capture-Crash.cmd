@echo off
rem Records one Forza Horizon 6 session with Process Monitor and writes a crash report to work\procmon\.
rem Changes nothing in the game folder. Asks for admin once (Process Monitor needs it).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\capture_crash.ps1"
