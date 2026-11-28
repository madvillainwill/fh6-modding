# ViBECHECK

My Forza Horizon 6 mod pack, plus the loader that installs it. Dark glass menus, a GPS-style navi minimap, themed loading screens, a calmer HUD and a pile of smaller fixes, all reworked for the current game. One window puts them in, takes them out, and puts them back after the game patches itself, because I got tired of redoing it all by hand every time Forza updated, broke or reinstalled.

Made for the vibecheck car club: **[www.vibecheckcarclub.net](https://www.vibecheckcarclub.net)**

> **Heads-up: this is not a public release.** If you're running it, you're doing so without permission for now, so tread carefully while I verify the original creators and give them proper credit.
>
> A few of these mods started from other creators' public work, and including them is pending approval from those creators. That said, I've touched every single one: changed most of it, streamlined it, tested it, updated it for the current game, made it work at any resolution and kept it simple, all down to my own taste, expertise and opinion.

![The installer](docs/installer.png)

## Features
- **ViBELiNK navi minimap.** GPS-style map on dark glass with a close zoom for tandems: you in amber, friends and convoy in violet. GPS and COMMS chips that boot up (and drop out when you've been parked too long), ForzaLink options and chat cards inside the map, and players that actually stay on it in estates. Road width, marker and map-at-night are settings in the loader.
- **Dark glass menus** across the whole game, or **Black Ice** if you want everything monochrome. Player list on the left, a compass radar on the map, telemetry as one clean table.
- **Loading screens worth looking at:** eleven themed videos cut from the club's own shots, useful tips instead of the "favourite radio station" filler, and a spinning vibecheck logo.
- **Start screen:** the vibecheck welcome video with Continue / Options tucked into the corner, a Now Playing card, and your pick of start-menu song (or none).
- **Calmer HUD:** a speedo that doesn't shake, the skill chain as a feed that stays put, plain name tags with no bars or boxes.
- **The look:** atmosphere overhaul (plus a Lite version for your frames), natural weather, pinker sunsets, no vignette, a faster boot.
- **Safe installs:** every file is checked against the game's own before it ships, every original is backed up, and one click puts back whatever a game update undid.
- **vibecheckGPS:** an HD satnav map of the game in any browser, on a tablet or a SimHub dash.
- Talks in 12 languages.

## Requirements
- Forza Horizon 6 on PC (Xbox app / Game Pass), launched once to the start screen.
- Windows 10 or 11. The loader runs on the PowerShell that comes with Windows.
- Python 3 for the minimap settings (angle, road width, marker, map at night). Everything else installs without it; the loader just ends on CHECK THE LOG.
- The game closed while you install.

## Install
1. **Code → Download ZIP**, unzip anywhere.
2. Double-click `Install-Mods.cmd`. If Windows says it protected your PC: **More info → Run anyway**.
3. Pick what you want (a dropdown where a mod comes in versions), hit **Apply**. It shows the plan and asks once.

It finds the game by itself and shows the folder at the top; if it picks the wrong one, set `GamePath` in `fh6.config.psd1`. It uses your PC's display language, and `Language` in the same file overrides that. After a game update, hit **Fix after game update** and everything it undid goes back. The dot by each mod says installed (white), update ready (blue) or undone by a game update (amber).

### Pick a look
Same mods, same checks, different window. Switch under **Looks**, or start one directly:

| Look | Start | What it is |
|---|---|---|
| VML | `Install-Mods.cmd` | the normal window, with a sine scroller along the bottom |
| VML-Seasons | `Install-VML-Seasons.cmd` | the normal window with seasons (snow, leaves, showers, fireworks) |
| ViBECiTY | `Install-ViBECiTY.cmd` | a slow night cruise into the neon city with big checkboxes (a few scenes; S switches) |
| NiGHTDRiVE | `Install-NiGHTDRiVE.cmd` | the same window on a rainy 3am run: out of the city, up a touge, through a tunnel and over the bridge |

Build the launcher (`tools\launcher\build.ps1`) and each one gets a `VML-<Look>.exe` too. Every look plays quiet music (M or the Disable music button turns it off for good); drop an mp3 at `scripts\vml_music.mp3` to hear your own.

<details>
<summary><b>The old text menu</b> (still there: <i>Text menu</i> in the window)</summary>

| Key | What it does |
|---|---|
| number | install / remove that mod (shows you exactly what it'll touch first); a mod with versions asks which one |
| `2B` / `2B!` | pick version B of mod 2 straight away (`!` skips the question) |
| `1C!, 2A!, 5!` | several at once; a list never removes anything |
| `A` / `A!` | install everything except the options |
| `F` / `F!` | put back whatever a game update or repair undid, or pull in mods I've updated |
| `P` | profiles: *best* (the setup I run), *everything*, *performance* (Lite atmosphere), *known-good* |
| `K` / `K!` | straight back to the last setup I know is solid |
| `T` | next loading-screen theme |
| `U` | remove everything, originals back |

Picking a preset (`P`, then "online"; answered no at the end):

![Picking a preset](docs/installer_profile.gif)

Picking one version of a mod (`2B`, preview first):

![Picking a version](docs/installer_pick.gif)

</details>

## The mods
In menu order. Each mod folder has its own README with the gory details (a few folders under `mods\` still carry their old working names).

| Mod | What it does | Versions |
|---|---|---|
| VCCC-DarkMode | dark glass menus and the HUD layout | Black Ice |
| VCCC-Minimap | the ViBELiNK navi minimap | settings in the loader |
| VCCC-CarAudio | car audio overhaul (ships a DLL loader; not in this repo) | |
| VCCC-Atmosphere | denser grass, fog, rain and dust; no bloom, god rays or lens flares. Costs FPS | Lite |
| VCCC-Speedo | a still, monochrome speedo with a steady glow at the shift point | Minimal |
| VCCC-Sunsets | pinker, warmer sunrises and sunsets | |
| VCCC-Weather | natural weather: scripted weather and roaming drivatars off | Keep drivatars |
| VCCC-NoVignette | no dark screen corners | |
| VCCC-FastBoot | skips the black-screen wait on boot (DLL) | |
| VCCC-QuietStart | no start-screen music | four start-menu songs |
| VCCC-SkillHUD | the skill chain as a feed in the left column | |
| VCCC-NameTags | plain white names above cars, violet for friends and convoy | |
| VCCC-StartScreenVideo | the vibecheck welcome video, menu tucked into the corner | Now Playing card |
| VCCC-Splash | club shots as the launch splash (built locally) | |
| VCCC-LoadingScreens | eleven themed loading videos with tips | theme pick |
| VCCC-LoadingLogo | spinning vibecheck logo on a black disc | Silver ring |

The big videos, the menu songs and the car audio aren't in the repo, so those mods only show up in the loader if you've got the files.

## Make it yours
Colours, sizes and timings sit as plain values at the top of small build scripts, away from the parts that make things work. Change one, run the script, hit **F** (or Fix) in the loader.

| What | Where |
|---|---|
| HUD layout (player list, banner, skill feed) | `tools\make_hud_layout.py` |
| compass radar | `tools\make_radar.py` |
| speedo / telemetry page | `tools\make_speedo.py` / `tools\make_telemetry.py` |
| name tags | `tools\make_nametags.py` |
| rows in car select / Creative Hub | `tools\make_carselect_rows.py` / `tools\make_hub_rows.py` |
| loading tips, theme, website line | `tools\make_loadingscreens_xaml.ps1` |
| loading logo | `tools\make_loadinglogo_xaml.ps1` |
| start screen corner and website line | `tools\make_splash_xaml.py` |
| your own loading videos | pick shots with `tools\contact_sheet.py`, list them in `tools\make_storyboards.py`, render with `tools\render_theme.ps1`, drop in with `tools\stage_theme.ps1` |
| minimap settings | the loader's dropdowns (`tools\set_minimap_*.py` underneath) |
| translations | `scripts\lang\<language>.json` (anything missing falls back to English) |
| presets | `mods\profiles.json` |
| GPS map | `gps\web\gps.js` (`CFG` at the top) |

## vibecheckGPS
A satnav-style map of FH6 in any browser, fed by the game's built-in Data Out telemetry: the game's own map art upscaled 2x, turning with your car, pink trail. Second screen, tablet, phone or SimHub dash, and fine online since it only reads telemetry. Build the map once with `python -I gps\make_gps_tiles.py`, turn on Data Out in the game (127.0.0.1, port 8787), double-click `gps\Start-GPS.cmd`. The rest is in [`gps\README.md`](gps/README.md). Inspired by TagForce's FH5 GPS maps for SimHub.

## If it crashes
- **Check Gaming Services before blaming the mods.** On my machine it crashed 37 times in three days, always at the same spot, and took FH6 down with it more than once. Not the mods' fault, for once. Update it from Microsoft Store → Library → Get updates; keeping the Xbox app open seems to help meanwhile. Details in [`notes/known-good.md`](notes/known-good.md).
- `scripts\Test-ModSetup.ps1` checks, read-only, that every installed file is exactly what was deployed.
- `Capture-Crash.cmd` records a session with Process Monitor and writes a report. **Offline only:** online, the game shuts itself down while Procmon runs. `tools\watch_game.ps1` is the online-safe version.
- Testing tip: pick Accessibility first and let "Syncing data…" finish before you hit Continue.

## How it got here

- First pass - game detection, backups, uninstall and repair after updates. Rebuilt the minimap and DarkMode on current game files. [Build 178](https://github.com/madvillainwill/fh6-modding/commit/2226a1e)
- Built out the navi HUD with player arrows, ForzaLink and radar. [Build 235](https://github.com/madvillainwill/fh6-modding/commit/ef81145)
- Put a window on the installer. Pick your mods, see the plan, hit Apply. [Build 346](https://github.com/madvillainwill/fh6-modding/commit/7fb9de8)
- Found why players vanished in estates - the close camera. Went back to the stock camera and gave the HUD its own car marker. [Build 462](https://github.com/madvillainwill/fh6-modding/commit/d0f8ca9)
- **5.0** - the core was working. All four loaders on the same engine, mod previews and a pass on GPS and telemetry. [Build 509](https://github.com/madvillainwill/fh6-modding/releases/tag/release%2Fv5.0-final)
- **6.0** - cleaned up the navi and convoy list, checked layout presets at eight screen sizes, made settings wait for Apply. [Build 577](https://github.com/madvillainwill/fh6-modding/commit/e5e0bbbf1ffcebb3269a88bf5921c715a907db88)

More in the [changelog](CHANGELOG.md).

## Credits
**Credit where it's due.** Some of these grew out of other creators' public work; what's here is my take, rebuilt my way. Their OK is still pending.

| Mine | Grew out of | By |
|---|---|---|
| VCCC-DarkMode | [Dark UI Overhaul - Dark Mode](https://www.nexusmods.com/forzahorizon6/mods/1202) | HUUSTL3R |
| VCCC-Minimap | [Enhanced Minimap HUD more FullScreen Loading](https://www.nexusmods.com/forzahorizon6/mods/1192) | Extressado |
| VCCC-Atmosphere (+ Lite) | [Atmosphere Max](https://www.nexusmods.com/forzahorizon6/mods/432) | MikeSaito |
| VCCC-NoVignette | [No Vignette](https://www.nexusmods.com/forzahorizon6/mods/1572) (the idea; mine is rebuilt from the game's own textures) | Bigdaddy2I42 |
| VCCC-Sunsets | [Rosy Sunsets And Sunrises](https://www.nexusmods.com/forzahorizon6/mods/1682) | TheBlackHand666 |
| VCCC-FastBoot | [Fast Startup](https://www.nexusmods.com/forzahorizon6/mods/522) | TigerHix |
| VCCC-QuietStart | [Silent Startup](https://www.nexusmods.com/forzahorizon6/mods/255) | MadMERCY |
| VCCC-CarAudio | [RevoluSound Team Pack](https://www.nexusmods.com/forzahorizon6/mods/56) (not in this repo) | RevoluSound Team |
| VCCC-NoTraffic | [True No Traffic](https://www.nexusmods.com/forzahorizon6/mods/541) | ItsReaperGirl |
| VCCC-NoTransmissionWhine | [No Transmission Whine](https://www.nexusmods.com/forzahorizon6/mods/97) | TheCordisDie |
| Wheelspins: Quick (theme setting) | [Quick Wheelspins](https://www.nexusmods.com/forzahorizon6/mods/793) | Nelethor |

Everything in here has been reworked by me, and the loaders, the scripts, the rebuilds, the new mods and the videos are mine. The start-menu songs belong to their artists and aren't in the repo.

A big thank you to the original designers, and to everyone who put scripts, ideas and groundwork out there for the rest of us to learn from: none of this exists without you. I ran my own never-released version of this setup back on Forza Horizon 5, and every one of those first experiments started from something someone was generous enough to share. This pack is me paying that forward.

## License
No license yet. It's a private build for now, so please don't repost it, and the mods that grew out of other people's work are still partly theirs (see Credits).

## Loader smoke test

Run from the repository root in PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\test_loaders.ps1
```

The test renders VML, VML-Seasons, ViBECiTY, and NiGHTDRiVE headlessly, then applies a tiny test mod through each loader and checks the file, backup, and install record. Each loader gets an isolated dummy game folder. Screenshots and logs are saved under `work/loader-smoke/`. A failing loader makes the command exit with code 1.

## What's in here
- `Install-*.cmd` → `scripts\Install-Gui.ps1` and the other looks, all on one engine (`scripts\VML.Core.ps1`); `scripts\Mod-Menu.ps1` does the work underneath and is the text menu
- `scripts\`: deploy, restore, snapshot, compare, check, translations
- `tools\`: generators for every mod, the zip repacker, video and music pipelines, the checkers, crash capture
- `tools\validate.py`: checks every changed mod and installer file against the game's own (`--all` for the lot); runs before every commit
- `gps\`: vibecheckGPS (the server, the page, the tile builder)
- `mods\<Name>\`: each mod, laid out like the game's `Content` folder
- `builds\`: minimap builds, with hashes
- `snapshots\`: manifests of the game folder, to spot what an update changed
- `notes\`: findings, file formats, the last confirmed-good setup
- `docs\`: screenshots and a music preview
