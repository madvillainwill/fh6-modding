@echo off
rem Watches Forza Horizon 6: every session gets recorded with Process Monitor and reported in
rem work\procmon\ (one line per session in watch.log). Close the window to stop watching.
rem Only reads, never touches the game folder. Asks for admin once, Process Monitor needs it.
rem OFFLINE ONLY. Online, the game shut itself down (exit code 200) with this running; most
rem likely anti-cheat taking a dim view of Process Monitor's driver. Same mods without it were fine.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\capture_crash.ps1" -Watch
