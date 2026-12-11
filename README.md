# ViBECHECK

a UI and HUD overhaul for Forza Horizon 6 on PC, plus the installer that puts it in, takes it out and puts it back every time the game patches itself.

made for the vibecheck car club: **[vibecheckcarclub.net](https://www.vibecheckcarclub.net)**

<p align="center">
  <img src="scripts/looks/vml.jpg" width="24%" alt="VML">
  <img src="scripts/looks/seasons.jpg" width="24%" alt="VML-Seasons">
  <img src="scripts/looks/retro.jpg" width="24%" alt="ViBECiTY">
  <img src="scripts/looks/nightdrive.jpg" width="24%" alt="NiGHTDRiVE">
</p>

same installer, four skins. yes it got out of hand.

## why

this whole thing started with my brothers and a few people in the car club who struggle with this stuff. for people with autism or Asperger's, loud menu music and bright, busy screens (which is most of the game) can be a real trigger. i wanted a version they could sit in comfortably. that's where the quiet start screen, the dark menus, the speedo that doesn't shake and the bloom and glare being off all come from. everything else grew out of that.

i love this game. i didn't want to change how it drives, what it pays out or what anyone else sees. i wanted everything around the driving to feel as good as the driving does.

so one rule for the whole project: work with what the game already ships. open its own xaml and xml, read all of it, move things to better spots, restyle them, fix the bits that were broken and switch on a few things that were sitting in the files unused. no new code goes into the game.

then Forza kept updating and undoing all of it, so it grew an installer. about 670 commits and 25 tagged builds later, here we are. build number = commit count, the [changelog](CHANGELOG.md) has the lot.

> not a public release. a few of these mods started from other people's work on nexus and i'm still waiting on their ok. credits are at the bottom.

![The installer](docs/installer.png)

## what's in it

- **ViBELiNK navi minimap.** GPS style map on dark glass with a close zoom for tandems. friends and convoy get their own colour, GPS and COMMS chips boot up like an old terminal, ForzaLink options and chat cards open inside the map, and players actually stay on it in estates. road width, marker and map mode are settings in the loader.
- **dark glass menus** across the whole game, or **Black Ice** if you want it all monochrome. player list on the left, compass radar on the map, telemetry as one clean table.
- **loading screens worth looking at.** eleven themed videos cut from the club's own shots, useful tips instead of the "favourite radio station" filler, a spinning vibecheck logo.
- **start screen.** the vibecheck welcome video with Continue / Options tucked into the corner, a Now Playing card and your pick of start menu song (or none).
- **calmer HUD.** a speedo that doesn't shake, the skill chain as a feed that stays put, plain name tags with no bars or boxes.
- **the look.** atmosphere overhaul (plus a Lite version for your frames), pinker sunsets, no vignette.
- **vibecheckGPS.** an HD satnav map of the game in any browser, on a tablet or a SimHub dash, fed by the game's own Data Out.
- talks in 12 languages.

## what it touches and what it doesn't

every mod is a folder laid out like the game's own `Content` folder, holding edited copies of files the game already loads. this is what's in `mods\` right now, counting every variant:

| what | game folder | files |
|---|---|---|
| menus, HUD, map layouts | `UI\Scenes`, `UI\Controls`, `UI\Resources`, `UI\MapProfiles` (xaml / xml) | about 1,100 |
| UI art | `UI\Textures` | about 1,170 |
| loading and start screen clips | `UI\videos` | 160 |
| vignette | `PostEffects\Textures` | 10 |
| sunsets | `TimeOfDay` xml and three colour grade LUTs | 6 |
| audio | one start menu music bank, 12 transmission synth xml | 13 |

Atmosphere is the one that reaches furthest. it's a render preset (grass distance, fog, debris, bloom off) in the track settings xml, and its payload isn't in this repo because it's still the original author's.

what's not in here:

- no dlls, no exes, no injector, nothing that reads or writes game memory.
- no physics, cars, tunes, credits, progression or save files.
- nothing that runs inside the game. the installer wants the game closed. the only things that run next to it are the GPS, which listens to Data Out (the game's own telemetry feed), and the crash capture tools, which watch from outside.

earlier builds carried two dll mods from other creators (a boot skip and a car audio loader), a no traffic tweak and a drivatar / weather rules edit. i pulled all four. the pack is files only now and it's staying that way.

if you work on the game and something in here is a problem, tell me and it's gone.

## how it stays out of trouble

- every changed file is checked against the game's own copy before it goes in (`tools\validate.py`, runs before every commit).
- every original gets backed up and verified first, so remove really means the stock file is back.
- after a game update one button puts back whatever the update undid. the dot by each mod says installed (white), update ready (blue) or undone by an update (amber).
- build scripts stop if the game's files changed under them instead of guessing.
- `scripts\Test-ModSetup.ps1` checks, read-only, that every installed file is exactly what was deployed.
- a smoke test runs all four loaders headless against a dummy game folder (bottom of this page).

## things the game taught me

the part i enjoyed most, honestly.

- the game's zips want every entry's data on a 4096 byte boundary (extra field `0x1123`). repack with a normal zip tool and it crashes the moment the menus load. `tools\fzip_repack.py` does it properly.
- the UI xaml isn't strict xml. comments have `--` inside them and sometimes another `<!--` nested in there, so a normal parser chokes. every count in my notes comes from regex passes over the whole set.
- players dropping off the minimap in estates was the close camera. went back to the stock camera and gave the HUD its own car marker.
- the minimap's speed zoom zoomed out and never came back, so mine sits at one fixed close zoom.
- the spare pixel fonts only have a gear display's digits and letters. tried one for the VIBELINK title and it drew the N and nothing else.
- some things you just can't do from xaml. the speedo arc and needle are code presets with no colour property, there's no way to draw a line between two players on the map, and video has `IsMuted` but no volume.
- before blaming the mods check Gaming Services. it crashed 37 times in three days on my machine, same spot every time, and took FH6 down with it more than once.

[`notes\knowledge\`](notes/knowledge/README.md) is the full writeup: all 386 xaml and 69 xml in the stock UI archive read by script (not sampled), 11,614 keyed resources mapped with how far each one reaches, and a list of what the stock UI ships but never shows, ranked by what's worth switching on.

## requirements

- Forza Horizon 6 on PC (Xbox app / Game Pass), launched once to the start screen.
- Windows 10 or 11. the loader runs on the PowerShell that comes with Windows.
- Python 3 for the minimap settings (angle, road width, marker, map mode). everything else installs without it, the loader just ends on CHECK THE LOG.
- the game closed while you install.

## install

1. **Code > Download ZIP**, unzip anywhere.
2. double-click `Install-Mods.cmd`. if Windows says it protected your PC: **More info > Run anyway**.
3. pick what you want (a dropdown where a mod comes in versions), hit **Apply**. it shows the plan and asks once.

it finds the game by itself and shows the folder at the top. if it picks the wrong one set `GamePath` in `fh6.config.psd1`. it uses your PC's display language and `Language` in the same file overrides that.

### pick a look

same mods, same checks, different window. switch under **Looks** or start one directly:

| Look | Start | What it is |
|---|---|---|
| VML | `Install-Mods.cmd` | the normal window, with a sine scroller along the bottom |
| VML-Seasons | `Install-VML-Seasons.cmd` | the normal window with seasons (snow, leaves, showers, fireworks) |
| ViBECiTY | `Install-ViBECiTY.cmd` | a slow night cruise into the neon city with big checkboxes (a few scenes, S switches) |
| NiGHTDRiVE | `Install-NiGHTDRiVE.cmd` | the same window on a rainy 3am run: out of the city, up a touge, through a tunnel and over the bridge |

build the launcher (`tools\launcher\build.ps1`) and each one gets a `VML-<Look>.exe` too. every look plays quiet music (M or the Disable music button turns it off for good). drop an mp3 at `scripts\vml_music.mp3` to hear your own.

<details>
<summary><b>the old text menu</b> (still there: <i>Text menu</i> in the window)</summary>

| Key | What it does |
|---|---|
| number | install / remove that mod (shows exactly what it'll touch first). a mod with versions asks which one |
| `2B` / `2B!` | pick version B of mod 2 straight away (`!` skips the question) |
| `1C!, 2A!, 5!` | several at once. a list never removes anything |
| `A` / `A!` | install everything except the options |
| `F` / `F!` | put back whatever a game update or repair undid, or pull in mods i've updated |
| `P` | profiles: *best* (the setup i run), *everything*, *Performance*, *known-good*, *Vanilla* |
| `K` / `K!` | straight back to the last setup i know is solid |
| `T` | next loading screen theme |
| `U` | remove everything, originals back |

picking a preset:

![Picking a preset](docs/installer_profile.gif)

picking one version of a mod (`2B`, preview first):

![Picking a version](docs/installer_pick.gif)

</details>

## the mods

in menu order. each mod folder has its own README with the gory details (a few folders under `mods\` still carry their old working names).

| Mod | What it does | Versions |
|---|---|---|
| VCCC-DarkMode | dark glass menus and the HUD layout | Black Ice |
| VCCC-Minimap | the ViBELiNK navi minimap | settings in the loader |
| VCCC-Atmosphere | denser grass, fog, rain and dust. no bloom, god rays or lens flares. costs FPS | Lite |
| VCCC-Speedo | a still, monochrome speedo with a steady glow at the shift point | Minimal |
| VCCC-Sunsets | pinker, warmer sunrises and sunsets | |
| VCCC-NoVignette | no dark screen corners | |
| VCCC-QuietStart | no start screen music | four start menu songs |
| VCCC-NoTransmissionWhine | whine volume to 0 on the 12 transmission synth files where it's worst | |
| VCCC-SkillHUD | the skill chain as a feed in the left column | |
| VCCC-NameTags | plain white names above cars, their own colour for friends and convoy | |
| VCCC-StartScreenVideo | the vibecheck welcome video, menu tucked into the corner | Now Playing card |
| VCCC-Splash | club shots as the launch splash (built locally) | |
| VCCC-LoadingScreens | eleven themed loading videos with tips | theme pick |
| VCCC-LoadingLogo | spinning vibecheck logo on a black disc | Silver ring |
| Wheelspins: Quick | shorter animation timings on the three wheelspin pages. same spin, less waiting | Vanilla |

the big videos and the menu songs aren't in the repo, so those mods only show up in the loader if you've got the files.

## make it yours

colours, sizes and timings sit as plain values at the top of small build scripts, away from the parts that make things work. change one, run the script, hit **F** (or Fix) in the loader.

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

a satnav style map of FH6 in any browser, fed by the game's built-in Data Out telemetry: the game's own map art upscaled 2x, turning with your car, pink trail. second screen, tablet, phone or SimHub dash. it only reads telemetry, it never touches the game.

build the map once with `python -I gps\make_gps_tiles.py`, turn on Data Out in the game (127.0.0.1, port 8787), double-click `gps\Start-GPS.cmd`. the rest is in [`gps\README.md`](gps/README.md). inspired by TagForce's FH5 GPS maps for SimHub.

## if it crashes

- **check Gaming Services first.** update it from Microsoft Store > Library > Get updates. keeping the Xbox app open seems to help meanwhile. details in [`notes/known-good.md`](notes/known-good.md).
- `scripts\Test-ModSetup.ps1` checks, read-only, that every installed file is exactly what was deployed.
- `Capture-Crash.cmd` records a session with Process Monitor and writes a report. offline only, the game closes itself online while Procmon is running. `tools\watch_game.ps1` works online too.
- testing tip: pick Accessibility first and let "Syncing data..." finish before you hit Continue.

## how it got here

- first pass: game detection, backups, uninstall and repair after updates. rebuilt the minimap and DarkMode on current game files. [Build 178](https://github.com/madvillainwill/fh6-modding/commit/2226a1e)
- built out the navi HUD with player arrows, ForzaLink and radar. [Build 235](https://github.com/madvillainwill/fh6-modding/commit/ef81145)
- put a window on the installer. pick your mods, see the plan, hit Apply. [Build 346](https://github.com/madvillainwill/fh6-modding/commit/7fb9de8)
- found why players vanished in estates (the close camera). went back to the stock camera and gave the HUD its own car marker. [Build 462](https://github.com/madvillainwill/fh6-modding/commit/d0f8ca9)
- **5.0** the core was working. all four loaders on the same engine, mod previews and a pass on GPS and telemetry. [Build 509](https://github.com/madvillainwill/fh6-modding/releases/tag/release%2Fv5.0-final)
- **6.0** cleaned up the navi and convoy list, checked layout presets at eight screen sizes, made settings wait for Apply. [Build 577](https://github.com/madvillainwill/fh6-modding/commit/e5e0bbbf1ffcebb3269a88bf5921c715a907db88)
- pulled the dll mods and the traffic / weather tweaks. files only from here on.

more in the [changelog](CHANGELOG.md).

## credits

some of these grew out of other creators' public work. what's here is my take, rebuilt on the current game files, but it started with them and their ok is still pending.

| Mine | Grew out of | By |
|---|---|---|
| VCCC-DarkMode | [Dark UI Overhaul - Dark Mode](https://www.nexusmods.com/forzahorizon6/mods/1202) | HUUSTL3R |
| VCCC-Minimap | [Enhanced Minimap HUD more FullScreen Loading](https://www.nexusmods.com/forzahorizon6/mods/1192) | Extressado |
| VCCC-Atmosphere (+ Lite) | [Atmosphere Max](https://www.nexusmods.com/forzahorizon6/mods/432) | MikeSaito |
| VCCC-NoVignette | [No Vignette](https://www.nexusmods.com/forzahorizon6/mods/1572) (the idea, mine is rebuilt from the game's own textures) | Bigdaddy2I42 |
| VCCC-Sunsets | [Rosy Sunsets And Sunrises](https://www.nexusmods.com/forzahorizon6/mods/1682) | TheBlackHand666 |
| VCCC-QuietStart | [Silent Startup](https://www.nexusmods.com/forzahorizon6/mods/255) | MadMERCY |
| VCCC-NoTransmissionWhine | [No Transmission Whine](https://www.nexusmods.com/forzahorizon6/mods/97) | TheCordisDie |
| Wheelspins: Quick | [Quick Wheelspins](https://www.nexusmods.com/forzahorizon6/mods/793) | Nelethor |

no longer in the pack, but they were part of earlier builds: [Fast Startup](https://www.nexusmods.com/forzahorizon6/mods/522) by TigerHix, the [RevoluSound Team Pack](https://www.nexusmods.com/forzahorizon6/mods/56) and [True No Traffic](https://www.nexusmods.com/forzahorizon6/mods/541) by ItsReaperGirl.

the start menu songs belong to their artists and aren't in the repo.

big thank you to the original designers and to everyone who put scripts, ideas and groundwork out there for the rest of us to learn from. none of this exists without you. i ran my own never released version of this setup back on Forza Horizon 5 and every one of those first experiments started from something someone was generous enough to share. this pack is me paying that forward.

## license

no license yet. private build for now so please don't repost it, and the mods that grew out of other people's work are still partly theirs (see credits).

## loader smoke test

from the repo root in PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\test_loaders.ps1
```

renders VML, VML-Seasons, ViBECiTY and NiGHTDRiVE headless, then applies a tiny test mod through each loader and checks the file, the backup and the install record. each loader gets its own dummy game folder. screenshots and logs land in `work/loader-smoke/`. a failing loader makes the command exit with code 1.

## what's in here

- `Install-*.cmd` > `scripts\Install-Gui.ps1` and the other looks, all on one engine (`scripts\VML.Core.ps1`). `scripts\Mod-Menu.ps1` does the work underneath and is the text menu
- `scripts\`: deploy, restore, snapshot, compare, check, translations
- `tools\`: generators for every mod, the zip repacker, video and music pipelines, the checkers, crash capture
- `tools\validate.py`: checks every changed mod and installer file against the game's own (`--all` for the lot)
- `gps\`: vibecheckGPS (the server, the page, the tile builder)
- `mods\<Name>\`: each mod, laid out like the game's `Content` folder
- `builds\`: minimap builds, with hashes
- `snapshots\`: manifests of the game folder, to spot what an update changed
- `notes\`: findings, file formats, the last confirmed-good setup
- `docs\`: screenshots and a music preview
