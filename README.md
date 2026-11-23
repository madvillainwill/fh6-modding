ViBECHECK!

> **Heads-up: this is not a public release.** If you're running it, you're doing so without permission for now, so tread carefully while I verify the original creators and give them proper credit.
>
> A few of these mods started from other creators' public work, and including them is pending approval from those creators. That said, I've touched every single one: changed most of it, streamlined it, tested it, updated it for the current game, made it work at any resolution and kept it simple, all down to my own taste, expertise and opinion.

**Credit where it's due.** Some of these grew out of other creators' public work; what's here is my take, rebuilt my way.

<details>
<summary><b>Click for the original creators</b> (go give them some love)</summary>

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

</details>

My Forza Horizon 6 setup, packaged: reworked mods, a bunch written from scratch, and one installer that puts them in, takes them out and puts them back after the game updates itself. I got tired of redoing all of it by hand every time the game patched, broke or reinstalled, so now it's a keypress.

Made for the vibecheck car club: **[www.vibecheckcarclub.net](https://www.vibecheckcarclub.net)**

![The installer](docs/installer.png)

<details>
<summary><b>The old text menu in action</b> (still there: <i>Text menu</i> in the window)</summary>

Picking a preset (`P`, then "online"; answered no at the end):

![Picking a preset](docs/installer_profile.gif)

Picking one version of a mod (`2B`, preview first):

![Picking a version](docs/installer_pick.gif)

</details>

## What you get
- **A minimap that looks like a real GPS.** Monochrome with hot pink as the only accent: a boot screen ("ACQUIRING SIGNAL… SIGNAL FOUND") every time it comes up, a signal chip, a square N, sharp corner brackets, NOW ENTERING on region changes, ROUTE SET when you drop a waypoint, undiscovered roads in pink. Friends and convoy are small hot-pink arrows, so a convoy reads as a snake; everyone else is a small grey pellet. It zooms out with speed, keeps showing players in estates, and ForzaLink messages pop up inside the map as alert cards with the sender's name. Sized for a HUD scale around 66%.
- **Dark menus that don't burn your eyes,** with an option that tones down the bright picture tiles too.
- **Loading screens worth looking at.** Eleven themed videos cut from the club's own screenshots (snow runs, golden hour, sakura, neon nights, tandem trains, the FH5 days), the vibecheck mascot in the corner, tips that are actually useful, and none of the "favourite radio station" filler.
- **Start screen with its own music.** Pick an original drift phonk beat or a synth-trance theme (or silence). It's the game's own menu-music slot, so it fades out by itself when you hit Continue.
- **Calmer HUD.** The skill chain stays in one spot, and name tags over cars are smaller, see-through and point at the car with a thin line.
- **Atmosphere** (grass, fog, god rays, flares) rebuilt on the current game files, plus a Lite version when you want the frames back.
- Car audio overhaul, pinker sunsets, no vignette, a faster boot.
- **vibecheckGPS:** a clean HD GPS map on a second screen, tablet, phone or SimHub dash, drawn from the game's own map art.

Forza Horizon 6 on PC (Xbox app / Game Pass). Every file in a release gets checked against the game's own originals before it ships (zip layout, textures, videos, sound banks, menu files), so a broken file never reaches your game, and every install backs up what it replaces, so stock is always one key away.

## Install
1. Launch FH6 once to the start screen, then quit.
2. **Code → Download ZIP**, unzip anywhere.
3. Double-click `Install-Mods.cmd` (or `VML.exe` if you built the launcher). If Windows says it protected your PC: **More info → Run anyway**.
4. Open a section, set what you want (a dropdown where a mod comes in versions, a switch where it doesn't), then **Apply**. It shows the plan and asks once. The game has to be closed.

Want a different look? Same mods, same safety checks, pick one from **Looks** in the window or double-click:
- `Install-Drift.cmd` / `VML-Drift.exe`: a 90s trainer with an 8-bit tandem drift up top, a starfield and a sine scroller
- `Install-Retro.cmd` / `VML-Retro.exe`: a slow night cruise towards a neon city (one car drives into the lights, another comes out of them) with big checkboxes and dropdowns
- `Install-Throwback.cmd` / `VML-Throwback.exe`: a window shaped like the word ViBECHECK; drag it by the letters
- `Install-Island.cmd` / `VML-Island.exe`: a tiny pink car laps a tropical island picking up the ViBECHECK letters, then the name and version slide in
- `Install-Tape.cmd` / `VML-Tape.exe`: 2am in a car with a ViBECHECK mixtape in the tape deck; the name and version scroll across its neon display
- `Install-Bunny.cmd` / `VML-Bunny.exe`: a cartoon platformer: the bunny knocks the ViBECHECK letters out of their blocks, then the name and version slide in

Every window plays music (quiet; the big Disable music button on the loading screen or M turns it off for good). Drop your own mp3 at `scripts\vml_music.mp3` and they all play that instead.

It finds the game by itself and shows the folder at the top. If it picks the wrong one, put your path in `GamePath` in `fh6.config.psd1`.

The menu talks in your PC's display language: English, 简体中文, Español, Português, Français, Deutsch, Русский, 日本語, 한국어, Italiano, Türkçe or Polski, and the loading-screen tips follow along. Want a different one? Set `Language` in `fh6.config.psd1` (`'de'`, `'ja'`...).

In the window: the dot by each mod says installed (white), update ready (blue) or undone by a game update (amber); **Fix after game update** puts all of those back. **Load a profile** fills the list with a preset (nothing changes until Apply). Hover a mod for what it does.

<details>
<summary><b>Text menu keys</b> (the <i>Text menu</i> button)</summary>

| Key | What it does |
|---|---|
| number | install / remove that mod (shows you exactly what it'll touch first). A mod with versions asks which one |
| `2B` / `2B!` | pick version B of mod 2 straight away (`!` skips the question) |
| `1C!, 2A!, 5!` | several at once; a list never removes anything |
| `A` / `A!` | install everything except the options (`!` skips the questions) |
| `F` / `F!` | put back whatever a game update or repair undid, or pull in mods I've updated |
| `P` | profiles: *best* (the setup I run), *everything*, *performance* (Lite atmosphere), *known-good*, *vanilla* |
| `K` / `K!` | straight back to the last setup I know is solid |
| `T` | next loading-screen theme |
| `U` | remove everything, originals back |

</details>

## The mods
Same order as the menu. Mods with versions show them underneath as A, B, C; pick one with e.g. `2B`.

<details>
<summary><b>1 · Menus</b>: dark glass (A DarkMode · B Dim · C Black Ice)</summary>

- **A DarkMode:** dark glass theme across the menus; player list moved left, spinners in neon pink; 4 rows of cars in car select, 3 rows in the Creative Hub designs and photos.
- **B Dim:** the same, plus darker picture tiles.
- **C Black Ice:** monochrome everything: silver accents on black glass, dim tiles, grey rarity and class bars on car tiles.
</details>

<details>
<summary><b>2 · vibecheckGPS minimap</b> (Standard · Classic · NorthUp · Silver)</summary>

- **Standard:** the GPS-style minimap described above, plus a NOW ENTERING strip on region changes, a ROUTE SET chip, and undiscovered roads in hot pink (minimap and pause map).
- **Classic:** the older build 35 I know works in game: the one-key fallback.
- **NorthUp:** same map, north always up.
- **Silver:** same map with a silver tag.
- Plus opt-in **VCCC-MapHD** (experimental sharper map art, built locally). Your arrow ships inside the minimap now, so the old CarArrow mod is retired.
</details>

<details>
<summary><b>Big stuff</b>: atmosphere, car audio</summary>

- **VCCC-Atmosphere:** denser grass, fog, rain and dust; stock bloom, no god rays or lens flares. Costs frames. Option **B Lite** keeps the look without the expensive bits.
- **VCCC-CarAudio:** car audio overhaul (ships a DLL loader). Not in this repo.
</details>

<details>
<summary><b>Visual tweaks</b>: sunsets, vignette</summary>

- **VCCC-Sunsets:** pinker, warmer sunrises and sunsets.
- **VCCC-NoVignette:** no dark screen corners.
</details>

<details>
<summary><b>QoL and extras</b>: boot, music, HUD, name tags, start and loading screens</summary>

- **VCCC-FastBoot:** skips the black-screen wait on boot (DLL).
- **VCCC-QuickMenus** (opt-in): menu transitions at about 40% of their stock time.
- **VCCC-QuietStart:** no start-screen music. Options **B Phonk** / **C Trance**: our own tracks on the start screen, faded out by the game on Continue.
- **VCCC-SkillHUD:** the score block as a small feed in the top-left; stays put and cross-fades.
- **VCCC-NameTags:** name tags right above the cars, half size, see-through, name-only in free roam; long gamertags shrink to fit.
- **VCCC-StartScreenVideo:** the vibecheck welcome video, Continue / Options tucked into the corner.
- **VCCC-Splash:** club shots as the launch splash images (built locally, not in Git).
- **VCCC-LoadingScreens:** themed loading videos (T picks the theme) with useful tips.
- **VCCC-LoadingLogo:** spinning vibecheck logo, top-left. Option **B Silver** with a silver ring.
</details>

Each mod folder has its own README with the gory details (a few folders under `mods\` still carry their old working names). The big videos and the car audio aren't in the repo, so those mods only show up in the menu if you've got the files.

## Make it yours
Colours, sizes and timings live as plain values in small build scripts, kept away from the parts that make things work. Change a value, run the script, hit **F** in the menu.

| What | Where |
|---|---|
| minimap size, camera (base) | `tools\make_minimap_31.py --width 480 --height 760 --tag 36base_wide` |
| minimap GPS look (signal chip, N chip, corner brackets) | `tools\make_minimap_34.py` |
| dot sizes and colours (you, friends, others) | `tools\make_minimap_35.py` / `_37.py` (`YOU`, `FRIEND`, `OTHER` at the top) |
| ForzaLink inside the map, speed zoom, boot screen, message cards | `tools\make_minimap_36.py` / `_37.py` / `_38.py` |
| HUD layout (player list, banner, skill feed) | `tools\make_hud_layout.py --bottom --list-scale --skill-top --skill-scale` |
| Proximity radar beside the map, GPS-style (game setting: Right Bottom) | `tools\make_radar.py --left --bottom` |
| name tags (size, see-through, height) | `tools\make_nametags.py --scale 0.64 --opacity 0.45 --lift -40` |
| rows in car select / Creative Hub | `tools\make_carselect_rows.py --scale 0.75`, `tools\make_hub_rows.py` |
| loading tips, theme, website line | `tools\make_loadingscreens_xaml.ps1 -Tips '...' -Slot ... -Website ... -Lang ...` |
| start screen website line, menu corner | `tools\make_splash_xaml.py --website ... --margin 40` |
| menu and tip translations | `scripts\lang\<language>.json` (anything missing falls back to English) |
| loading logo size, ring, corner | `tools\make_loadinglogo_xaml.ps1 -Size 169 -RingColor '#FFFF2BD6' -Corner TopLeft` |
| your own loading videos | pick shots with `tools\contact_sheet.py`, list them in `tools\make_storyboards.py`, render with `tools\render_theme.ps1`, drop in with `tools\stage_theme.ps1` |
| menu music | `tools\make_phonk.py` / `tools\make_synth.py`, then `tools\make_menu_bank.py` |
| menu dimming | `tools\make_darkmode_dim.ps1 -Dim 140 -DimFocused 110` |
| loadouts | `mods\profiles.json` |
| GPS map: zoom, speed zoom, trail, where the car sits | `gps\web\gps.js` (`CFG` at the top) or URL options, see `gps\README.md` |

Every minimap build is kept in `builds\` with its hash, and every one of them rebuilds byte for byte from its script, so rolling back is a copy.

## vibecheckGPS
A satnav-style map of FH6 in any browser, fed by the game's built-in Data Out telemetry: the game's own map art upscaled 2x, turning with your car, black frame, pink trail. Works on a second screen, a tablet or phone on your Wi-Fi, or as a SimHub dash / overlay, and it's fine online (it only reads the game's telemetry). Build the map once with `python -I gps\make_gps_tiles.py`, turn on Data Out in the game (127.0.0.1, port 8787), double-click `gps\Start-GPS.cmd`. Everything else is in [`gps\README.md`](gps/README.md). Inspired by TagForce's FH5 GPS maps for SimHub.

## If it crashes
- **Check Gaming Services before blaming the mods.** On my machine it crashed 37 times in three days, always at the same spot, and FH6 went down right after it more than once. Not the mods' fault, for once. Update it from Microsoft Store → Library → Get updates. Keeping the Xbox app open seems to help in the meantime. Details in [`notes/known-good.md`](notes/known-good.md).
- `scripts\Test-ModSetup.ps1` checks, read-only, that every installed file is exactly what was deployed.
- `Capture-Crash.cmd` records a session with Process Monitor and writes a report. **Offline only:** online, the game shuts itself down while Procmon is running.
- `tools\watch_game.ps1` is the online-safe version: it just collects Windows' crash logs after a session.
- Testing tip: pick Accessibility first and let "Syncing data…" finish before you hit Continue.

## How long this took
As of v5.0: 486 commits over eight days (Nov 14-22, 2026), about 76 hours of active work going by the commit times. The build number is the commit count, so that's build 486. Roughly 35-50 of those hours were me in the game: close Forza, install, launch, sit through "Syncing data…", drive to the spot, check it, screenshot it, change one number, go again. What changed in each version is in [`CHANGELOG.md`](CHANGELOG.md).

## A big thank you
To the original designers, and everyone who put the scripts, ideas and groundwork out there for the rest of us to learn from: none of this exists without you. I've been at this for a while (I ran my own personal, never-released version of this setup back on Forza Horizon 5), and every one of those first experiments started from something someone else was generous enough to share. This pack is my way of paying that forward. Thank you.

## Credits
The creators whose mods some of this grew out of are listed at the top, with links; their OK is still pending. Everything in here has been reworked by me, and the installer, the scripts, the rebuilds, the new mods, the videos and the music are mine.

## What's in here
- `Install-Mods.cmd` → `scripts\Install-Gui.ps1`: the installer window; `scripts\Mod-Menu.ps1` does the work underneath and is the text menu
- `Install-Drift.cmd` / `Install-Retro.cmd` / `Install-Throwback.cmd` / `Install-Bunny.cmd` → `scripts\Install-Drift.ps1` / `Install-Retro.ps1` / `Install-Throwback.ps1` / `Install-Bunny.ps1`: the extra looks, all on one shared engine (`scripts\VML.Core.ps1`, plus `VML.Panel.ps1` for the checkbox menus); tunes from `tools\make_retro_tune.py`
- `scripts\`: deploy, restore, snapshot, compare, check
- `tools\`: generators for every mod, the zip repacker, video and music pipelines, the checkers (resources, duplicate keys, zip layout, comment-only diffs), crash capture
- `tools\validate.py`: checks every changed mod and installer file against the game's own before it goes anywhere (`--all` for the lot); runs before every commit
- `gps\`: vibecheckGPS, the browser map (`Start-GPS.cmd`, the server, the page, the tile builder)
- `mods\<Name>\`: each mod, laid out like the game's `Content` folder
- `builds\`: every minimap build, with hashes
- `snapshots\`: manifests of the game folder, to spot what an update changed
- `notes\`: findings, file formats and the last confirmed-good setup
- `docs\`: the menu screenshot and a music preview
