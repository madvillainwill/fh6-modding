# FH6 Modding

Personal mod workspace for Forza Horizon 6 (PC, Xbox app install). Mods live in `mods\`, and a double-click menu installs or removes them with backups, so getting back to vanilla is always one keypress away.

## Quick start
1. Install FH6, launch it once to the start screen, then quit.
2. Download this repo (**Code → Download ZIP**) and unzip it anywhere.
3. Double-click `Install-Mods.cmd`. If Windows says "Windows protected your PC", click **More info → Run anyway**.
4. Pick mods by number (or `A` for all) and confirm with `y`.

No setup needed: the menu finds the game by itself (any `...6\Content` folder with `forzahorizon6.exe`, on any drive, or a Steam `steamapps\common` install) and shows the folder it picked at the top. To force a different install, put its path in `GamePath` in `fh6.config.psd1`.

Installed mods stay installed across launches. If a game repair or update undoes one, the menu marks it `[needs reinstall]` and `F` fixes it. `U` removes everything and restores the original files.

## Mods included

| Mod | What it does | Installs to |
|---|---|---|
| `FastStartup` | Skips the black-screen hold behind the Turn 10 / Microsoft intro; F8 skips it manually | next to `forzahorizon6.exe` (contains a DLL: play offline only) |
| `SilentStartMenu` | Mutes the music on the Continue / Options screen | replaces one bank in `media\audio\fmodbanks\` (original backed up) |
| `RosySunsets` | Pinker, warmer sunrises and sunsets (also tints daytime clouds and turns light rays pink) | `mediapc\colourgrades\`, `mediapc\TimeOfDay\` |

Each mod's folder has a README with what it changes, compatibility notes and how to remove it.

## Credits
This project builds upon programming, modifications and scripts released by **TigerHix**, **MadMERCY** and **TheBlackHand666**, integrating their work with my own tooling, installation fixes and refinements. The mods themselves are theirs, and full credit belongs to them; please visit the original pages and give them an endorsement.

| Mod | Author | Original page |
|---|---|---|
| Fast Startup (ACTUALLY Skips Intro Videos - No Black Screen) | **TigerHix** | [Nexus Mods #522](https://www.nexusmods.com/forzahorizon6/mods/522) · [source on GitHub](https://github.com/TigerHix/fh6_fastboot) |
| Silent Startup - Completely Silent Start Menu | **MadMERCY** | [Nexus Mods #255](https://www.nexusmods.com/forzahorizon6/mods/255) |
| Rosy Sunsets And Sunrises | **TheBlackHand666** | [Nexus Mods #1682](https://www.nexusmods.com/forzahorizon6/mods/1682) |

The scripts, installer menu and packaging in this repo are my own.

## What's in here
- `Install-Mods.cmd`: the double-click menu (runs `scripts\Mod-Menu.ps1`)
- `scripts\`: snapshot, compare, deploy, restore and menu scripts
- `mods\<Name>\`: each mod, laid out like the game's `Content` folder
- `snapshots\`: manifests of the game folder, for spotting what an update changed
- `notes\`: working notes (paths, rules, how `mediapc` overrides behave)
