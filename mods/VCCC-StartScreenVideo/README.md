# VCCC-StartScreenVideo

Custom welcome / start-screen video (behind "Welcome, …" and the Continue / Options menu), made from your FH6 screenshots in the loading-screen chat. 21:9, so it fills a 3840×1600 screen exactly once the splash video is full-screen (VCCC-Minimap build 05 or later).

- **Source:** the "Loading screen media requirements" chat, `preview\title\bink\` (made and confirmed working there on 2026-11-14).
- **Installs to:** `mediapc\UI\videos\pgc3556_start_screen_01.bk2` (1920×800, 62,858,492 bytes, SHA256 starting `B9CE3800D1C259AA`) and `mediapc\UI\videos\hires\pgc3556_start_screen_01.bk2` (3840×1600, 251,419,428 bytes, SHA256 starting `ED5A7D03F3BF9F9F`). Adds files only; overrides the game's `media\ui\videos\pgc3556_start_screen_01.bk2`.
- **Format:** Bink 2 (`KB2n`), 1,638 frames, no audio track (like the original start-screen video).
- **Not in Git:** the 4K file is 251 MB and GitHub rejects files over 100 MB, so both `.bk2` files are excluded by `.gitignore`. On a fresh copy of the repo, copy them back in from the source above before installing.
- **Contains no code.**

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-StartScreenVideo
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-StartScreenVideo
```
