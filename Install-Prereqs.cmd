@echo off
rem One-time setup for the ViBECHECK Mod Loader. Double-click it once.
rem What it does: checks for a real Python 3, and if there isn't one, installs Python 3.12
rem for your user account from Microsoft's winget tool (python.org's official build).
rem It does NOT need Administrator rights, and it does not touch the game folder.
setlocal
title ViBECHECK Mod Loader: prerequisites

echo.
echo  ViBECHECK Mod Loader - prerequisites
echo  ------------------------------------
echo.

rem A real Python runs a command and exits 0. The Windows "python" alias in WindowsApps only opens the Store, so test by running it.
python -c "import sys; sys.exit(0 if sys.version_info[0] >= 3 else 1)" >nul 2>&1
if not errorlevel 1 (
  for /f "delims=" %%v in ('python --version 2^>^&1') do echo  Found %%v - nothing to install.
  goto :done
)

echo  Python 3 was not found. Installing Python 3.12 for your user account...
echo.

where winget >nul 2>&1
if errorlevel 1 (
  echo  winget is not on this PC, so this script cannot install Python for you.
  echo  Install Python 3 by hand from https://www.python.org/downloads/ and tick
  echo  "Add python.exe to PATH" in the installer, then run this again.
  goto :fail
)

winget install --id Python.Python.3.12 -e --scope user --accept-package-agreements --accept-source-agreements
if errorlevel 1 (
  echo.
  echo  winget could not install Python. See the message above.
  goto :fail
)

echo.
echo  Python installed. Open a NEW window before checking, so PATH is refreshed.
goto :done_new

:done
echo.
echo  All set. You can run Install-Mods.cmd now.
echo.
pause
exit /b 0

:done_new
echo  Then double-click Install-Mods.cmd.
echo.
pause
exit /b 0

:fail
echo.
pause
exit /b 1
