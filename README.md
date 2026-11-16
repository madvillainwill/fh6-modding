ViBECHECK!

> **Heads-up: this is not a public release.** If you're running it, you're doing so without permission for now, so tread carefully while I verify the original creators and give them proper credit.
>
> A few of these mods started from other creators' public work, and including them is pending approval from those creators. That said, I've touched every single one: changed most of it, streamlined it, tested it, updated it for the current game, made it work at any resolution and kept it simple, all down to my own taste, expertise and opinion.

**Credit where it's due.** These are the mods some of mine grew out of. What's here is my take on them, rebuilt my way; the originals are theirs, so go give them some love.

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

My Forza Horizon 6 setup, packaged: reworked mods, a bunch written from scratch, and one installer that puts them in, takes them out and puts them back after the game updates itself. I got tired of redoing all of it by hand every time the game patched, broke or reinstalled, so now it's a keypress.

Made for the vibecheck car club: **[www.vibecheckcarclub.net](https://www.vibecheckcarclub.net)**

![The mod menu](docs/menu.png)

## What you get
- **A real minimap.** Compact and sharp: locked at a close zoom, crisp roads over the map art, a clean white arrow for you, white dots for everyone else (even in estates and while paused), a thin black frame that pops hot pink when you open LINK or CHAT, enter a region or set a destination, and a neon-pink chase round the frame while the ForzaLink menu is open. The LINK menu, location banner and player list stack above it in the left column (sized for a HUD scale around 66%).
- **Dark menus that don't burn your eyes,** with an option that tones down the bright picture tiles too.
- **Loading screens worth looking at.** Eleven themed videos cut from the club's own screenshots (snow runs, golden hour, sakura, neon nights, tandem trains, the FH5 days), the vibecheck mascot in the corner, tips that are actually useful, and none of the "favourite radio station" filler.
- **Start screen with its own music.** Pick an original drift phonk beat or a synth-trance theme (or silence). It's the game's own menu-music slot, so it fades out by itself when you hit Continue.
- **Calmer HUD.** The skill chain stays in one spot, and name tags over cars are smaller, see-through and point at the car with a thin line.
- **Atmosphere** (grass, fog, god rays, flares) rebuilt on the current game files, plus a Lite version when you want the frames back.
- Car audio overhaul, pinker sunsets, no vignette, a faster boot.
- **vibecheckGPS:** a clean HD GPS map on a second screen, tablet, phone or SimHub dash, drawn from the game's own map art.

Forza Horizon 6 on PC (Xbox app / Game Pass). Every install backs up what it replaces, so stock is always one key away.

## Install
1. Launch FH6 once to the start screen, then quit.
2. **Code → Download ZIP**, unzip anywhere.
3. Double-click `Install-Mods.cmd`. If Windows says it protected your PC: **More info → Run anyway**.
4. Pick a number to install or remove that mod, confirm with `y`. The game has to be closed.

It finds the game by itself and shows the folder at the top. If it picks the wrong one, put your path in `GamePath` in `fh6.config.psd1`.

The menu talks in your PC's display language: English, 简体中文, Español, Português, Français, Deutsch, Русский, 日本語, 한국어, Italiano, Türkçe or Polski, and the loading-screen tips follow along. Want a different one? Set `Language` in `fh6.config.psd1` (`'de'`, `'ja'`...).

| Key | What it does |
|---|---|
| number | install / remove / switch that mod (shows you exactly what it'll touch first) |
| `A` / `A!` | install everything except the options (`!` skips the questions) |
| `F` / `F!` | put back whatever a game update or repair undid, or pull in mods I've updated |
| `P` | profiles: *everything*, *online* (no DLL mods), *performance* (Lite atmosphere), *known-good*, *vanilla*, *silver* (the whole pack in monochrome) |
| `K` / `K!` | straight back to the last setup I know is solid |
| `T` | next loading-screen theme |
| `U` | remove everything, originals back |

## The mods
Same order as the menu, must-haves first.

| Mod | What it does |
|---|---|
| `VCCC-DarkMode` | dark glass theme across the menus; player list moved left, spinners in neon pink |
| `VCCC-DarkMode-Dim` | *option:* the same, plus darker picture tiles |
| `VCCC-DarkMode-Silver` | *option:* monochrome: silver accents on black glass, dim tiles (class and team colours kept) |
| `VCCC-Minimap` | the vibecheckGPS minimap described above |
| `VCCC-Minimap-NorthUp` | *option:* same map, north always up |
| `VCCC-Minimap-Silver` | *option:* same map in monochrome: silver GPS tag |
| `VCCC-CarArrow` | your map arrow becomes a sharp white arrow with a black outline |
| `VCCC-MapHD` | sharper map art under the minimap: the game's map upscaled 2x as an extra tile level (built locally, not in Git) |
| `VCCC-CarAudio` | car audio overhaul (ships a DLL loader, so offline only). Not in this repo |
| `VCCC-Atmosphere` | grass, fog, god rays, flares, rain, dust. Looks great, costs frames |
| `VCCC-Atmosphere-Lite` | *option:* the same look without the expensive bits |
| `VCCC-Sunsets` | pinker, warmer sunrises and sunsets |
| `VCCC-NoVignette` | no dark screen corners |
| `VCCC-FastBoot` | skips the black-screen wait on boot (DLL, offline only) |
| `VCCC-QuietStart` | no start-screen music |
| `VCCC-MenuMusic-Phonk` | *option:* our drift phonk on the start screen |
| `VCCC-MenuMusic-Trance` | *option:* our synth-trance theme on the start screen |
| `VCCC-SkillHUD` | the whole score block on the left, feed-style: stays put and cross-fades |
| `VCCC-NameTags-Silver` | *option:* the same name tags with a silver line |
| `VCCC-NameTags` | name tags at half size, see-through, name-only in free roam, pink leader line |
| `VCCC-StartScreenVideo` | the vibecheck welcome video, Continue / Options tucked into the corner |
| `VCCC-Splash` | club shots as the launch splash images instead of the stock key art (built locally, not in Git) |
| `VCCC-LoadingScreens` | eleven themed loading videos (T picks), tips, no filler |
| `VCCC-LoadingLogo` | spinning vibecheck logo, top-left, black disc with a neon ring |
| `VCCC-LoadingLogo-Silver` | *option:* the same logo with a silver ring |

Each mod folder has its own README with the gory details (a few folders under `mods\` still carry their old working names). The big videos and the car audio aren't in the repo, so those mods only show up in the menu if you've got the files.

## Make it yours
Colours, sizes and timings live as plain values in small build scripts, kept away from the parts that make things work. Change a value, run the script, hit **F** in the menu.

| What | Where |
|---|---|
| minimap size, zoom, dot sizes and colours | `tools\make_minimap_10.ps1` … `_13`, then `_18` for the current sizes |
| minimap GPS tag, thin frame, no glow | `tools\make_minimap_14.py` / `_27.py` |
| minimap size, neon chase, glitch GPS tag, arrow / friend sizes | `tools\make_minimap_29.py --width --height --you` |
| where the map art kicks in, how far cars stay visible | `tools\make_minimap_17.py --from --full`, `tools\make_minimap_19.py --fade-from --fade-to` |
| name tags (size, see-through, line) | `tools\make_nametags.py --scale 0.64 --opacity 0.45 --lift 70` |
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
- **Check Gaming Services before blaming the mods.** On my machine it crashed 37 times in three days, always at the same spot, and FH6 went down right after it more than once. Update it from Microsoft Store → Library → Get updates. Keeping the Xbox app open seems to help in the meantime. Details in [`notes/known-good.md`](notes/known-good.md).
- `scripts\Test-ModSetup.ps1` checks, read-only, that every installed file is exactly what was deployed.
- `Capture-Crash.cmd` records a session with Process Monitor and writes a report. **Offline only:** online, the game shuts itself down while Procmon is running.
- `tools\watch_game.ps1` is the online-safe version: it just collects Windows' crash logs after a session.
- Testing tip: pick Accessibility first and let "Syncing data…" finish before you hit Continue.

## A big thank you
To the original designers, and everyone who put the scripts, ideas and groundwork out there for the rest of us to learn from: none of this exists without you. I've been at this for a while (I ran my own personal, never-released version of this setup back on Forza Horizon 5), and every one of those first experiments started from something someone else was generous enough to share. This pack is my way of paying that forward. Thank you.

## Credits
The creators whose mods some of this grew out of are listed at the top, with links; their OK is still pending. Everything in here has been reworked by me, and the installer, the scripts, the rebuilds, the new mods, the videos and the music are mine.

## What's in here
- `Install-Mods.cmd` → `scripts\Mod-Menu.ps1`: the menu
- `scripts\`: deploy, restore, snapshot, compare, check
- `tools\`: generators for every mod, the zip repacker, video and music pipelines, the checkers (resources, duplicate keys, zip layout, comment-only diffs), crash capture
- `gps\`: vibecheckGPS, the browser map (`Start-GPS.cmd`, the server, the page, the tile builder)
- `mods\<Name>\`: each mod, laid out like the game's `Content` folder
- `builds\`: every minimap build, with hashes
- `snapshots\`: manifests of the game folder, to spot what an update changed
- `notes\`: findings, file formats and the last confirmed-good setup
- `docs\`: the menu screenshot and a music preview
