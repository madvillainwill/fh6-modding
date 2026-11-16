ViBECHECK! The all-in-one installer for installing specialized mods all at once, one at a time, or uninstall 'em right back to vanilla. One app, no install necessary.

Injects no code! Tested & Working on 4K and 108P, 1440P pending

Maintains HUD safezone modifier located in the Forza5 settings

Credit given :)

A collection of Forza Horizon 6 mods I've reworked, some lightly and some heavily, and packaged into one installer, so installing, removing, reverting and testing them takes a click instead of an afternoon. I got tired of redoing it all by hand every time the game updated, broke or reinstalled.

![The mod menu](docs/menu.png)

## How it came together
Most of what I know about the game's files came from taking apart mods and tools the community shared, then figuring out the rest myself. From there it grew:

- **Rebuilt, not copied:** mods are rebased onto the current game files, so a game update doesn't quietly roll anything back.
- **Better plumbing:** manual copy-paste installs became a backup-first installer that refuses anything that could crash the game (wrong zip layouts, protected Xbox files, two mods fighting over one file).
- **The checks I wished existed:** a read-only setup scan, update/repair detection, and crash capture for tracking down what actually broke.
- **Tested** across more than one PC and tuned until my OCD/ADHD was finally satisfied.

Forza Horizon 6, PC (Xbox app / Game Pass). Every install backs up the originals, so vanilla is always one keypress away.

## Install
1. Launch FH6 once to the start screen, then quit.
2. **Code → Download ZIP**, unzip anywhere.
3. Double-click `Install-Mods.cmd`. "Windows protected your PC"? **More info → Run anyway**.
4. Pick a number to install or remove that mod, confirm with `y`. Game must be closed.

The menu finds the game by itself and shows the folder at the top. Wrong install? Put the path in `GamePath` in `fh6.config.psd1`.

| Key | Does |
|---|---|
| number | install / remove / switch that mod (shows a preview first) |
| `A` / `A!` | install everything except options (`!` = no questions) |
| `F` / `F!` | fix anything a game repair or update undid, or install updated mods (`!` = no questions) |
| `P` | profiles: *everything* / *online* (no DLL mods) / *performance* (online minus AtmosphereMax) / *known-good* / *vanilla*. Shows the plan, one question (`1!` = none) |
| `K` / `K!` | back to the known-good set in one key |
| `U` | remove everything, originals back |

## Mods
Top to bottom: must-have → optional QoL (same order as the menu).

| Mod | What it does |
|---|---|
| `VCCC-DarkMode` | dark glass UI theme |
| `VCCC-DarkMode-Dim` | *option:* DarkMode + darker picture tiles |
| `VCCC-Minimap` | vibecheckGPS minimap: 551×614, sharpest map tiles the game has, close zoom under 60 mph / 25% out above, small black arrow, purple friends, white players (black borders), soft pink edge glow while ForzaLink is open, glowing GPS tag with sparks |
| `VCCC-Minimap-NorthUp` | *option:* same map, north always up |
| `VCCC-CarArrow` | your map arrow becomes a little top-down car (GTA style) |
| `Revolusound` | RevoluSound 2.0.1 car audio (code DLL loader: keep it offline). Not in Git (licence): grab it from Nexus #56 |
| `AtmosphereMax` | grass, fog, god rays, flares, rain, dust (rebased onto current game files). Heavy on FPS |
| `RosySunsets` | pinker, warmer sunrises/sunsets |
| `NoVignette` | no dark screen corners |
| `FastStartup` | skips the black-screen hold on the intro (code DLL: keep it offline) |
| `SilentStartMenu` | mutes the start-screen music |
| `VCCC-SkillHUD` | skill chain in one fixed spot: entries cross-fade instead of sliding, no wobble |
| `VCCC-NameTags` | calmer name tags over cars: see-through, smaller, name-only in free roam, pink leader line |
| `VCCC-StartScreenVideo` | custom welcome video (21:9, fills 3840×1600) |
| `VCCC-LoadingScreens` | that video on every loading screen |
| `VCCC-LoadingLogo` | spinning loading logo on a black disc with a neon pink ring, top-right corner |

Each mod folder has a README with the details. Big videos and some third-party files aren't in Git, so those mods only show up in the menu if you have the files locally (their READMEs say how to rebuild them).

## Make it yours
Colours, sizes and graphics are kept as plain, commented values in small build scripts, so you can personalise them without touching anything that makes the mods work. Change a value, run the script, press **F** in the menu:

| What | Where |
|---|---|
| minimap size, zoom, arrow and dot colours/sizes | `tools\make_minimap_10.ps1` … `_13` (one value per line) |
| minimap chase / GPS tag / sparks (colours, lap time, count) | `tools\make_minimap_14.py` (`PINK`, `lap`, `range(1, 19)`) |
| loadouts | `mods\profiles.json` (names, `*` = everything, `@dll` = code mods) |
| menu dimming strength | `tools\make_darkmode_dim.ps1 -Dim 140 -DimFocused 110` |
| loading-logo size, ring colour, position | `tools\make_loadinglogo_xaml.ps1 -Size 225 -RingColor '#FFFF2BD6' -MarginPx 4` |
| welcome / loading video | `tools\render_welcome.py` with your own screenshots, then `tools\encode_welcome.ps1` |
| vignette strength | `tools\make_novignette.py` |

Every build is kept in `builds\` with its hash, so rolling back is just as easy.

## If it crashes
- **Check Gaming Services first.** On my PC it crashed 37 times in 3 days (same spot every time), and FH6 died right after it several times. Update it in Microsoft Store → Library → Get updates. Details: [`notes/known-good.md`](notes/known-good.md).
- `scripts\Test-ModSetup.ps1`: read-only check that every installed file is exactly what was deployed.
- `Capture-Crash.cmd`: records a session with Process Monitor and writes a crash report. **Offline only:** online, the game closes itself while it runs.
- `tools\watch_game.ps1`: online-safe watcher, grabs Windows crash logs after a session.
- Testing tip: pick Accessibility first and let "Syncing data…" finish.

## A big thank you
To the original designers, and everyone who put the scripts, ideas and groundwork out there for the rest of us to learn from: none of this exists without you. I've been at this for a while (I ran my own personal, never-released version of this setup back on Forza Horizon 5), and every one of those first experiments started from something someone else was generous enough to share. This pack is my way of paying that forward. Thank you.
## Credits
These are the mods this collection builds on. They're the authors' work; their pages are worth a visit and an endorsement.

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

The installer, scripts, rebuilds and packaging are mine.

## What's in here
- `Install-Mods.cmd` → `scripts\Mod-Menu.ps1`: the menu
- `scripts\`: deploy, restore, snapshot, compare, check
- `tools\`: zip repacker, mod generators, crash capture
- `mods\<Name>\`: each mod, laid out like the game's `Content` folder
- `builds\`: every minimap build, with hashes
- `snapshots\`: manifests of the game folder (spot what an update changed)
- `notes\`: findings, file formats and the last confirmed-good setup (`known-good.md`)
