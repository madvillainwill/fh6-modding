ViBECHECK!

My Forza Horizon 6 setup, packaged. A pile of mods I've reworked (some lightly, most heavily), a bunch I wrote from scratch, and one installer that puts them in, takes them out and puts them back after the game updates itself. I got tired of redoing all of it by hand every time the game patched, broke or reinstalled, so now it's a keypress.

Made for the vibecheck car club: **[www.vibecheckcarclub.net](https://www.vibecheckcarclub.net)**

![The mod menu](docs/menu.png)

## What you get
- **A real minimap.** Bigger and taller, zoomed in close around town and pulling out at speed, crisp roads with the map art fading in when you're moving, a little car for you instead of the arrow, clean dots for everyone else, and a neon edge glow when ForzaLink is open.
- **Dark menus that don't burn your eyes,** with an option that tones down the bright picture tiles too.
- **Loading screens worth looking at.** Eleven themed videos cut from the club's own screenshots (snow runs, golden hour, sakura, neon nights, tandem trains, the FH5 days), the vibecheck mascot in the corner, tips that are actually useful, and none of the "favourite radio station" filler.
- **Start screen with its own music.** Pick an original drift phonk beat or a synth-trance theme (or silence). It's the game's own menu-music slot, so it fades out by itself when you hit Continue.
- **Calmer HUD.** The skill chain stays in one spot, and name tags over cars are smaller, see-through and point at the car with a thin line.
- **Atmosphere** (grass, fog, god rays, flares) rebuilt on the current game files, plus a Lite version when you want the frames back.
- Car audio overhaul, pinker sunsets, no vignette, a faster boot.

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
| `P` | profiles: *everything*, *online* (no DLL mods), *performance* (Lite atmosphere), *known-good*, *vanilla* |
| `K` / `K!` | straight back to the last setup I know is solid |
| `T` | next loading-screen theme |
| `U` | remove everything, originals back |

## The mods
Same order as the menu, must-haves first.

| Mod | What it does |
|---|---|
| `VCCC-DarkMode` | dark glass theme across the menus; player list moved left, spinners in neon pink |
| `VCCC-DarkMode-Dim` | *option:* the same, plus darker picture tiles |
| `VCCC-Minimap` | the vibecheckGPS minimap described above |
| `VCCC-Minimap-NorthUp` | *option:* same map, north always up |
| `VCCC-CarArrow` | your map arrow becomes a little top-down car |
| `Revolusound` | car audio overhaul (ships a DLL loader, so offline only). Not in this repo: see Credits |
| `AtmosphereMax` | grass, fog, god rays, flares, rain, dust. Looks great, costs frames |
| `AtmosphereMax-Lite` | *option:* the same look without the expensive bits |
| `RosySunsets` | pinker, warmer sunrises and sunsets |
| `NoVignette` | no dark screen corners |
| `FastStartup` | skips the black-screen wait on boot (DLL, offline only) |
| `SilentStartMenu` | no start-screen music |
| `VCCC-MenuMusic-Phonk` | *option:* our drift phonk on the start screen |
| `VCCC-MenuMusic-Trance` | *option:* our synth-trance theme on the start screen |
| `VCCC-SkillHUD` | skill chain in one fixed spot, cross-fades instead of sliding around |
| `VCCC-NameTags` | name tags at half size, see-through, name-only in free roam, pink leader line |
| `VCCC-StartScreenVideo` | the vibecheck welcome video, Continue / Options tucked into the corner |
| `VCCC-LoadingScreens` | eleven themed loading videos (T picks), tips, no filler |
| `VCCC-LoadingLogo` | spinning vibecheck logo, top-left, black disc with a neon ring |

Each mod folder has its own README with the gory details. The big videos and the third-party audio aren't in the repo, so those mods only show up in the menu if you've got the files (the READMEs say how to rebuild them).

## Make it yours
Colours, sizes and timings live as plain values in small build scripts, kept away from the parts that make things work. Change a value, run the script, hit **F** in the menu.

| What | Where |
|---|---|
| minimap size, zoom, dot sizes and colours | `tools\make_minimap_10.ps1` … `_13`, then `_18` for the current sizes |
| minimap glow, GPS tag, sparks | `tools\make_minimap_14.py` / `_16.py` |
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

Every minimap build is kept in `builds\` with its hash, and every one of them rebuilds byte for byte from its script, so rolling back is a copy.

## If it crashes
- **Check Gaming Services before blaming the mods.** On my machine it crashed 37 times in three days, always at the same spot, and FH6 went down right after it more than once. Update it from Microsoft Store → Library → Get updates. Keeping the Xbox app open seems to help in the meantime. Details in [`notes/known-good.md`](notes/known-good.md).
- `scripts\Test-ModSetup.ps1` checks, read-only, that every installed file is exactly what was deployed.
- `Capture-Crash.cmd` records a session with Process Monitor and writes a report. **Offline only:** online, the game shuts itself down while Procmon is running.
- `tools\watch_game.ps1` is the online-safe version: it just collects Windows' crash logs after a session.
- Testing tip: pick Accessibility first and let "Syncing data…" finish before you hit Continue.

## A big thank you
To the original designers, and everyone who put the scripts, ideas and groundwork out there for the rest of us to learn from: none of this exists without you. I've been at this for a while (I ran my own personal, never-released version of this setup back on Forza Horizon 5), and every one of those first experiments started from something someone else was generous enough to share. This pack is my way of paying that forward. Thank you.

## Credits
The mods this collection builds on. They're the authors' work, and their pages are worth a visit and an endorsement.

| Mod | Author | Page |
|---|---|---|
| Fast Startup | **TigerHix** | [Nexus #522](https://www.nexusmods.com/forzahorizon6/mods/522) · [GitHub](https://github.com/TigerHix/fh6_fastboot) |
| Silent Startup | **MadMERCY** | [Nexus #255](https://www.nexusmods.com/forzahorizon6/mods/255) |
| Rosy Sunsets And Sunrises | **TheBlackHand666** | [Nexus #1682](https://www.nexusmods.com/forzahorizon6/mods/1682) |
| RevoluSound Team Pack 2.0.1 | **RevoluSound Team** | [Nexus #56](https://www.nexusmods.com/forzahorizon6/mods/56) |
| AtmosphereMax 2.3.1 | its Nexus author | [Nexus #432](https://www.nexusmods.com/forzahorizon6/mods/432) |
| FH6 No Vignette (the idea behind ours) | its Nexus author | [Nexus #1572](https://www.nexusmods.com/forzahorizon6/mods/1572) |
| DARKMODE 1.4.1 (in VCCC-DarkMode) | *to be credited* | Nexus Mods |
| Enhanced Minimap HUD + FullScreen Loading (base of VCCC-Minimap) | *to be credited* | Nexus Mods |

The installer, the scripts, the rebuilds, the new mods, the videos and the music are mine.

## What's in here
- `Install-Mods.cmd` → `scripts\Mod-Menu.ps1`: the menu
- `scripts\`: deploy, restore, snapshot, compare, check
- `tools\`: generators for every mod, the zip repacker, video and music pipelines, the checkers (resources, duplicate keys, zip layout, comment-only diffs), crash capture
- `mods\<Name>\`: each mod, laid out like the game's `Content` folder
- `builds\`: every minimap build, with hashes
- `snapshots\`: manifests of the game folder, to spot what an update changed
- `notes\`: findings, file formats and the last confirmed-good setup
- `docs\`: the menu screenshot and a music preview
