# FastStartup

Skips the black-screen hold during the Turn 10 / Microsoft startup video (`T10_MS_Combined.bk2`). F8 skips the intro manually.

- **Author:** TigerHix. [Nexus Mods #522](https://www.nexusmods.com/forzahorizon6/mods/522) · [source on GitHub](https://github.com/TigerHix/fh6_fastboot)
- **Source:** "Fast Startup v1.3.1" (Nexus file `Fast Startup v1.3.1 522 5 2026-06-22T22-27Z s3zLbs9kK.zip`, downloaded 2026-11-14). The originals are in `work\FastStartup-1.3.1\`.
- **Files:** `version.dll` (302,080 bytes, SHA256 starting `8F47514B464BD931`, unsigned) and `fastboot.ini` (SHA256 starting `D13E34AC5D44A839`). Both go next to `forzahorizon6.exe` and are added, not replaced.
- **How it works:** a `version.dll` proxy. The game loads it in place of Windows' `version.dll`, and it forwards the version calls on. It hooks `QueryPerformanceCounter` and watches `BinkOpen` for the intro video, then pushes the clock forward while that video is on screen.
- **Static check (2026-11-14):** imports kernel32, user32, winmm, dbghelp, bink2w64 and the C runtime only. No network libraries, URLs, process creation, remote-thread or registry-writing APIs.
- **Settings:** `enter_spammer = 0` (off). Turning it on presses Enter for 12 s after the skip, clicking through the start prompts automatically.
- **Same mod as before:** the fastboot files removed from the game on 2026-11-14 at 13:29 had the same sizes and dates. Their hashes weren't recorded, so an exact match is unconfirmed.

## Risks
- Unsigned code runs inside the game process. Online play uses anti-cheat: only start the game with this installed when you'll stay offline.
- The DLL writes `fastboot.log` next to the exe on every launch. `Restore-Vanilla.ps1` doesn't remove it (it's not in the install record); delete it by hand if you want.
- If a game update renames the intro video, set `intro_video` in `fastboot.ini` to the new name.

## Install / remove
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\FastStartup -WhatIf
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\FastStartup
.\scripts\Restore-Vanilla.ps1 -ModName FastStartup
```
