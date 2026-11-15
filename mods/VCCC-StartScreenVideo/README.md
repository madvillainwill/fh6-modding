# VCCC-StartScreenVideo

Custom welcome / start-screen video (behind "Welcome, …" and the Continue / Options menu). 21:9, so it fills a 3840×1600 screen exactly once the splash video is full-screen (VCCC-Minimap build 05 or later).

## The video (v2, 2026-11-14)
- **Shots:** 21 of your FH6 screenshots from `Z:\sitegfx\wwelcomescreen`, in 8 groups (by screenshot time): `[45,47] [7,9,8] [14,13] [22,23,24] [40,41,42] [57,58,56] [33,35] [61,62,66]`.
- **Motion:** slow Ken Burns zoom/pan with sub-pixel (bilinear) sampling, so no stair-step jitter. Zoom never drops below 1.05, which always crops off the top 38 px where the screenshots' FPS counter sits: it never shows in any frame (checked on all 3278 frames).
- **Cuts:** 0.75 s crossfades inside a group; 1.6 s dips (to about 27%) between groups. Seamless loop: frame 0 is the middle of the last→first dip.
- **Badge:** the club mascot (`wmark.png`) lounging bottom-right on a small smoked-glass plaque with a neon "vibecheck" sign (Segoe Script, pink tube with a white-hot core, glow kept off the letters). Static, composited after the camera moves.
- **FX:** neon embers drifting up behind her, four-point glitter glints around the plaque, and two real-tube flickers of the sign per loop (12.3 s and 39.7 s). All loop seamlessly.
- **Format:** Bink 2 (`KB2n`), 59.94 fps, 3277 frames (54.7 s; RAD drops the final frame, at the dimmed loop point), no audio track (like the original).

## Files
- `mediapc\UI\videos\pgc3556_start_screen_01.bk2`: 1920×800, 78,739,852 bytes, SHA256 starting `73499F7899BBC3D7`.
- `mediapc\UI\videos\hires\pgc3556_start_screen_01.bk2`: 3840×1600, 314,919,576 bytes, SHA256 starting `A1AB2526B6D7726B`.
- Adds files only; overrides the game's `media\ui\videos\pgc3556_start_screen_01.bk2`. **Contains no code.**
- **Not in Git:** the 4K file is over GitHub's 100 MB limit, so both `.bk2` files are excluded by `.gitignore`. Rebuild them with the tools below, or keep a copy outside the repo.
- The previous video (v1, from the loading-screen chat: 1,638 frames, `B9CE3800D1C259AA` / `ED5A7D03F3BF9F9F`) is kept in `work\welcome\previous_mod_videos\`.

## Rebuilding
```powershell
python -I tools\render_welcome.py Z:\sitegfx\wwelcomescreen work\welcome\master_3840x1600_clean.mp4   # clean master (--scale 0.25 for a quick preview)
python -I tools\make_badge.py Z:\sitegfx\wwelcomescreen\wmark.png work\welcome\badge.png --crop 1261:805:89:6 --font C:/Windows/Fonts/segoesc.ttf --layers work\welcome\badge
python -I tools\badge_fx.py work\welcome\master_3840x1600_clean.mp4 work\welcome\final_3840x1600_fx.mp4 --base work\welcome\badge_base.png --neon work\welcome\badge_neon.png
.\tools\encode_welcome.ps1 -Master work\welcome\final_3840x1600_fx.mp4 -OutDir work\welcome\out   # 1080p + 4K Bink via RAD Video Tools
```
`encode_welcome.ps1` also takes `-BinkOnly` (reuse the mp4s), `-Bink hd|4k` (one file only) and `-LowPriority` (while the game runs).

## Install / remove
Use `Install-Mods.cmd` (shows `[update ready]` after the files change; press **F**), or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-StartScreenVideo -Reinstall
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-StartScreenVideo
```
