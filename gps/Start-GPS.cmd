@echo off
rem vibecheckGPS: starts the map server and opens the map in your browser. Close this window to stop it.
rem Options go after the name, e.g.  Start-GPS.cmd --lan --forward 127.0.0.1:8888   (or put them in gps.config.json)
rem Each Python is test-run first: "where python" also finds the Microsoft Store alias, which isn't a real Python.
setlocal
cd /d "%~dp0"
title vibecheckGPS
python -I -c "import sys" >nul 2>nul
if not errorlevel 1 (
    python -I "%~dp0vibecheck_gps.py" --open %*
    goto :done
)
py -3 -I -c "import sys" >nul 2>nul
if not errorlevel 1 (
    py -3 -I "%~dp0vibecheck_gps.py" --open %*
    goto :done
)
echo Python 3 was not found. Install it from python.org (tick "Add python.exe to PATH"), then run this again.
:done
echo.
pause
