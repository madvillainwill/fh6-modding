@echo off
rem Copies vibecheckGPS into SimHub so SimHub serves it (no extra window needed). Asks for admin once.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-SimHub.ps1" %*
pause
