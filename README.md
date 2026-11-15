# My Forza

A collection of mods I've made some subtle/major changes to and thrown into a neat package, so I can easily install, remove, revert and test various mods with a simple mouse click. I was tired of having to do this manually every time the game updated/broke/reinstalled/etc.

Forza Horizon 6, PC (Xbox app / Game Pass). Every install backs up the originals, so vanilla is always one keypress away.

![The mod menu](docs/menu.png)

## Install
1. Launch FH6 once to the start screen, then quit.
2. **Code → Download ZIP**, unzip anywhere.
3. Double-click `Install-Mods.cmd`. "Windows protected your PC"? **More info → Run anyway**.
4. Pick a number to install or remove that mod, confirm with `y`. Game must be closed.

The menu finds the game by itself and shows the folder at the top. Wrong install? Put the path in `GamePath` in `fh6.config.psd1`.

| Key | Does |
|---|---|
| number | install / remove / switch that mod (shows a preview first) |
| `A` | install everything except options |
| `F` | fix anything a game repair or update undid, or install updated mods |
| `U` | remove everything, originals back |

## Mods

Top to bottom: must-have → optional QoL (also the menu and install order).

| Mod | What it does |
|---|---|
| `VCCC-DarkMode` | dark glass UI theme |
| `VCCC-DarkMode-Dim` | *option:* DarkMode + dims the bright picture tiles (untested) |
| `VCCC-Minimap` | vibecheckGPS minimap: 612×512, close zoom under 60 mph / 25% out above, small black arrow, purple friends, white players (black borders) |
| `VCCC-Minimap-NorthUp` | *option:* same map, north always up |
| `Revolusound` | RevoluSound Team Pack 2.0.1 car audio (code DLL loader: keep it offline). Not in Git (licence): grab it from Nexus #56 |
| `AtmosphereMax` | grass, fog, god rays, flares, rain, dust (rebased onto current game files). Heavy on FPS |
| `RosySunsets` | pinker, warmer sunrises/sunsets |
| `NoVignette` | no dark screen corners |
| `FastStartup` | skips the black-screen hold on the intro (code DLL: keep it offline) |
| `SilentStartMenu` | mutes the start-screen music |
| `VCCC-StartScreenVideo` | custom welcome video (21:9, fills 3840×1600) |
| `VCCC-LoadingScreens` | same video on all loading screens (silent) |
| `VCCC-LoadingLogo` | custom spinning loading logo, top-right corner |

Each mod folder has a README with details. Big videos and third-party files (AtmosphereMax, BrakeHeat) aren't in Git, so those mods only show up in the menu if you have the files locally (rebuild steps are in their READMEs).

## If it crashes
- **Check Gaming Services first.** On this PC it crashed 37 times in 3 days (same spot every time), and FH6 died right after it several times. Update it in Microsoft Store → Library → Get updates. Details: [`notes/known-good.md`](notes/known-good.md).
- `scripts\Test-ModSetup.ps1`: read-only check that every installed file is exactly what was deployed.
- `Capture-Crash.cmd`: records a session with Process Monitor and writes a crash report. **Offline only:** online, the game closes itself while it runs.
- `tools\watch_game.ps1`: online-safe watcher (no driver), grabs Windows crash logs after a session.
- Launch for testing: pick Accessibility first and let "Syncing data…" finish.

## Credits
Builds on mods by **TigerHix**, **MadMERCY**, **TheBlackHand666** and others. The mods are theirs; go endorse them.

| Mod | Author | Page |
|---|---|---|
| Fast Startup | **TigerHix** | [Nexus #522](https://www.nexusmods.com/forzahorizon6/mods/522) · [GitHub](https://github.com/TigerHix/fh6_fastboot) |
| Silent Startup | **MadMERCY** | [Nexus #255](https://www.nexusmods.com/forzahorizon6/mods/255) |
| Rosy Sunsets And Sunrises | **TheBlackHand666** | [Nexus #1682](https://www.nexusmods.com/forzahorizon6/mods/1682) |
| RevoluSound Team Pack 2.0.1 | **RevoluSound Team** | [Nexus #56](https://www.nexusmods.com/forzahorizon6/mods/56) |
| AtmosphereMax 2.3.1 (rebased onto current game files) | its Nexus author | [Nexus #432](https://www.nexusmods.com/forzahorizon6/mods/432) |
| Realistic Brake Heat & Cooling | its Nexus author | [Nexus #1598](https://www.nexusmods.com/forzahorizon6/mods/1598) |
| FH6 No Vignette (idea; ours is rebuilt) | its Nexus author | [Nexus #1572](https://www.nexusmods.com/forzahorizon6/mods/1572) |
| DARKMODE 1.4.1 (in VCCC-DarkMode) | *to be credited* | Nexus Mods |
| Enhanced Minimap HUD + FullScreen Loading (base of VCCC-Minimap) | *to be credited* | Nexus Mods |

Scripts, installer and packaging are mine.

## What's in here
- `Install-Mods.cmd` → `scripts\Mod-Menu.ps1`: the menu
- `scripts\`: deploy, restore, snapshot, compare, check
- `tools\`: zip repacker, mod generators (Dim, AtmosphereMax, NoVignette), crash capture
- `mods\<Name>\`: each mod, laid out like the game's `Content` folder
- `snapshots\`: manifests of the game folder (spot what an update changed)
- `notes\known-good.md`: the last confirmed-good setup
- `notes\`: working notes
