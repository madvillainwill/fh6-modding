# VCCC-LoadingScreens

Replaces all six loading-screen videos with the VCCC welcome video (the same file as `VCCC-StartScreenVideo`, v3: half-speed Ken Burns over your screenshots, mascot badge, neon "vibecheck" sign, embers and glints). The video is a seamless loop, so it carries on smoothly however long a load takes.

- **Replaces (as overrides, adds files only):** `pgc3600_loading_1`, `pgc3601_loading_2`, `pgc3602_loading_3`, `pgc3604_loading_5`, `pgc3605_loading_6`, `pgc3606_loading_7` (there is no loading_4), each as `mediapc\UI\videos\<name>.bk2` (1920×800) and `mediapc\UI\videos\hires\<name>.bk2` (3840×1600). The game's own copies in `media\UI\Videos\` are untouched.
- **Needs VCCC-Minimap build 05 or later** for full-screen loading videos (`Loading.xaml`: UniformToFill, out of the scaled box). Without it the 21:9 video is letterboxed in the old box.
- **Loading.xaml (2026-11-15):** normal loads don't use the loading videos at all: they show panning stills (`A_CyclingLoadingBackgrounds`) in a box, and only season transitions play `pgc36xx` videos. A loose `mediapc\UI\Scenes\Anthem\Loading.xaml` (built by `tools\make_loadingscreens_xaml.ps1` from VCCC-Minimap's copy) makes the stills background play `pgc3600_loading_1.bk2` full-window, looping (same fixed-source video element the game's spinner uses). Untested in game. If VCCC-Minimap's `Loading.xaml` changes, rebuild.
- **Silent:** the stock loading videos carry 6 audio tracks (5.1); this one has none, like the stock start-screen video. Expect no sound on loading screens.
- **Every slot is identical**, so each load starts on the first shot group. Rotated copies (each slot starting on a different group) are possible but need one Bink encode per slot (~40 min each at 4K).
- Not touched: `pgc3532_ie_dj_opening_loading` (the first-launch DJ intro, a cutscene with 8 audio tracks).
- **Files:** every 1920×800 copy is 157,504,032 bytes (SHA256 `8E72CC125E663228…`), every 3840×1600 copy 629,936,268 bytes (`9271C9E734A90B6F…`), 109.4 s at 59.94 fps. In this folder they are hard links to `work\welcome\out_v4\`, so they take about 0.8 GB here; installed in the game they are real copies (about 4.7 GB).
- **Not in Git:** the `.bk2` files are gitignored (4K copies are over 100 MB). Rebuild from `work\welcome\out_v4\` (see `VCCC-StartScreenVideo\README.md`) by copying the welcome file under each name.
- **Contains no code.**

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-LoadingScreens
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-LoadingScreens
```

## vibecheck tips (2026-11-15)
The game has no rotating tip list (its loading screens show your own stats), so `Loading.xaml` now adds one: a small dark tag in the top-left corner with a pink stripe, "VIBECHECK TIP", and one line at a time, 7 s each, fading in and out (8 tips, 56 s loop). Only on normal loads (the video background), not season changes. Change them with `powershell -File tools\make_loadingscreens_xaml.ps1 -Tips 'first','second' -TipSeconds 7` (short lines, no `& < > "`; the whole cycle must stay under 60 s), then press F in the menu. Untested in game.

- **Stat blurbs hidden (2026-11-15):** the game's loading-screen stats (favourite radio station etc.) are made invisible (`Opacity=0`; the element stays because the scene's storyboards switch it by name). `tools\make_loadingscreens_xaml.ps1 -ShowStats` brings them back.
