# VCCC-LoadingScreens

Loading screens that are actually worth staring at: full-window looping videos cut from the club's own screenshots, a small tips box, and the club site. **T** in the installer picks which theme plays.

## The themes
Eleven of them, each about 110 s, seamless loop, the vibecheck mascot in the corner. Every shot is a car shot: no empty scenery, no tiny or far-off cars, no straight-down hood shots, no blurry or menu frames (all eleven storyboards re-picked to that rule on 2026-11-16; the videos are still the earlier renders until `toolsender_theme.ps1` runs again). The game only has six loading videos, so some themes share a slot: when you pick one whose slot holds another, the installer swaps the files in.

| Theme | Slot | What's in it |
|---|---|---|
| snowline | `pgc3600_loading_1` | the blue Hakosuka in the snow, snowy lots and drift runs, then after dark |
| golden-hour | `pgc3600_loading_1` | sunsets and dusk light: the teal Hakosuka, the airfield meet, the port at golden hour |
| purple-reign | `pgc3601_loading_2` | black and purple cars: the Z on the snow road, the purple R34, purple-lit nights |
| sakura | `pgc3601_loading_2` | cherry blossom, ginkgo, autumn touge, temple towns |
| night-shift | `pgc3602_loading_3` | night runs, rain, wet tarmac and tail-light glow |
| red-line | `pgc3604_loading_5` | everything red: the ADVAN Mustang, the Corvette at the port, red Supras and S13s |
| neon-nights | `pgc3604_loading_5` | LED walls, neon signs, lamp-lit park drifts, foggy floodlights |
| tandem | `pgc3605_loading_6` | drift trains and team liveries |
| club-colors | `pgc3605_loading_6` | the liveries up close: S13s, Mustang, E46, Aston, the 190E |
| throwback | `pgc3606_loading_7` | Forza Horizon 5 days, where the look started |
| mexico | `pgc3606_loading_7` | FH5 take two: coast, festival, desert, night lights |

Normal loads play whichever theme you picked (the game uses stills there by default; our `Loading.xaml` plays the video instead). Season-change loads play whatever sits in each slot.

## How it fits together
- **Videos:** `mediapc\UI\videos\<slot>.bk2` (1920×800) and `hires\<slot>.bk2` (3840×1600), Bink 2, silent. In this folder they're hard links to `work\themes\<theme>\out\`, so a theme costs ~0.8 GB once; installed in the game they're real copies. Not in Git (way past GitHub's size limits).
- **`Loading.xaml`** (built by `tools\make_loadingscreens_xaml.ps1` from VCCC-Minimap's copy): points the normal-load background at the picked slot, full-window, looping; adds the tips box bottom-left (8 tips, 7 s each) with www.vibecheckcarclub.net under it; hides the game's stat blurbs (`-ShowStats` brings them back). Tips come out in the PC's language when there's a translation in `scripts\lang`.
- **`mod.json`** (never deployed): `theme` = the slot normal loads play, `slots` = which theme is in each slot right now.

## Make your own
1. Pick shots: `tools\contact_sheet.py` (one folder) or the media sweep's sheets; `tools\club_shots.py --sheets` previews every storyboard. Keep the car the clear subject of every frame.
2. List them in `tools\make_storyboards.py` (each group is one slow camera move over 1-3 shots of the same car/session) and run it.
3. `tools\render_theme.ps1 -Name yourtheme` (about 1.5 h; run a few in parallel).
4. `tools\stage_theme.ps1 -Name yourtheme`, then **T** or **F** in the menu.

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-LoadingScreens
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-LoadingScreens
```
Contains no code. Untested in game: the second-wave themes and the slot swapping.
