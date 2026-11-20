# VCCC-StartScreenVideo

Custom welcome / start-screen video (behind "Welcome, …" and the Continue / Options menu). 21:9, so it fills a 3840×1600 screen exactly once the splash video is full-screen (any VCCC-Minimap build does that).

## The video
- **Shots:** 21 of my FH6 screenshots, in 8 groups (by screenshot time): `[45,47] [7,9,8] [14,13] [22,23,24] [40,41,42] [57,58,56] [33,35] [61,62,66]`.
- **Motion:** slow Ken Burns zoom/pan with sub-pixel (bilinear) sampling, so no stair-step jitter. Zoom never drops below 1.05, which always crops off the top 38 px where the screenshots' FPS counter sits: it never shows in any frame (checked on all 6556 frames).
- **Speed:** everything runs at half speed (camera moves, fades, FX), so the loop is 109.4 s (`SLOW = 2` in `render_welcome.py` and `badge_fx.py`). Full speed felt rushed.
- **Cuts:** 1.5 s crossfades inside a group; 3.2 s dips (to about 27%) between groups. Seamless loop: frame 0 is the middle of the last→first dip.
- **Badge:** the club mascot (`wmark.png`) lounging bottom-right on a small smoked-glass plaque with a neon "vibecheck" sign (Segoe Script, pink tube with a white-hot core, glow kept off the letters). Static, composited after the camera moves.
- **FX:** a pink aura that breathes around her silhouette (and dips with the sign's flicker), neon embers drifting up behind her, four-point glitter glints around the plaque, and four real-tube flickers of the sign per loop (12.3, 39.7, 67.0 and 94.4 s). All loop seamlessly. The calmer settings are noted in `tools\badge_fx.py` if it's ever too much.
- **Format:** Bink 2 (`KB2n`), 59.94 fps, 6555 frames (109.4 s; RAD drops the final frame, at the dimmed loop point), no audio track (like the original).

## Files
- `mediapc\UI\videos\pgc3556_start_screen_01.bk2`: 1920×800, 157,502,512 bytes, SHA256 starting `367B43E147E9CBFB`.
- `mediapc\UI\videos\hires\pgc3556_start_screen_01.bk2`: 3840×1600, 629,935,620 bytes, SHA256 starting `943FC19347947656`.
- Adds files only; overrides the game's `media\ui\videos\pgc3556_start_screen_01.bk2`. **Contains no code.**
- **Not in Git:** the 4K file is over GitHub's 100 MB limit, so both `.bk2` files are excluded by `.gitignore`. Rebuild them with the tools below, or keep a copy outside the repo.
- Older renders are kept under `work\welcome\` (`out\`, `out_v3\`, `previous_mod_videos\`) in case I ever want one back.

## Start screen layout
A loose `A_Splash.xaml` (`tools\make_splash_xaml.py`) pulls the Continue / Options list out of the game's centred 16:9 box into the real bottom-left corner (`--margin 40` screen units, ~60 px), so it stops sitting on top of the video on wide screens. `--website` adds the club site small in the bottom-right. Untested in game.

## Rebuilding
`<shots>` is the folder with the screenshots and `wmark.png`.
```powershell
python -I tools\render_welcome.py <shots> work\welcome\master_v3_clean.mp4   # clean master (--scale 0.25 for a quick preview)
python -I tools\make_badge.py <shots>\wmark.png work\welcome\badge.png --crop 1261:805:89:6 --font C:/Windows/Fonts/segoesc.ttf --layers work\welcome\badge
python -I tools\badge_fx.py work\welcome\master_v3_clean.mp4 work\welcome\final_v4_fx.mp4 --base work\welcome\badge_base.png --neon work\welcome\badge_neon.png
.\tools\encode_welcome.ps1 -Master work\welcome\final_v4_fx.mp4 -OutDir work\welcome\out_v4 -LowPriority   # 1080p + 4K Bink via RAD Video Tools
```
`encode_welcome.ps1` also takes `-BinkOnly` (reuse the mp4s), `-Bink hd|4k` (one file only) and `-LowPriority` (while the game runs).

## Install / remove
Use `Install-Mods.cmd` (shows `[update ready]` after the files change; press **F**), or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-StartScreenVideo -Reinstall
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-StartScreenVideo
```
