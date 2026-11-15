@echo off
rem Watches Forza Horizon 6: every game session is recorded with Process Monitor and reported
rem in work\procmon\ (one line per session in watch.log). Close the window to stop watching.
rem Changes nothing in the game folder. Asks for admin once (Process Monitor needs it).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\capture_crash.ps1" -Watch
