# VCCC-Minimap

The ViBELiNK navi screen: a GPS-style minimap bottom-left, built by `tools\make_minimap_43.py`.

- **The map:** 460×660, bottom-left, one fixed close zoom at any speed (Forza's speed zoom zoomed out and never came back), tilted a bit for a 3D look, dark glass behind it.
- **Top-left stack:** the ViBELiNKv<version> tag, the GPS chip with its boot lines, the distance-to-waypoint chip.
- **Boot screen** every time the map shows up: spinning bunny, the stacked VIBECHECK / CAR / CLUB logo, ACQUIRING SIGNAL. It jumps to the end the moment you drive off.
- **LINK / CHAT** in their own row above the map; the options and the last few chat cards open right above LINK.
- **Players:** you = a see-through purple arrow (it ships inside this mod now, so CarArrow is retired), friends light purple, convoy silver, everyone else small dark arrows, drivatars half size.
- **Compass:** the N orbits the compass ring bottom-left as you turn (the ring itself comes with DarkMode).
- **Parked:** sit still for a bit and the map does a SIGNAL RECALIBRATING screen (needs DarkMode's HUD file, that's where it gets your speed).
- **Routes and icons:** thin route lines (group silver, yours hot pink, both half see-through), map icons at 50%. Those live in shared map files, so the pause map gets them too.
- **Versions** (pick one in the installer): NorthUp, Silver, CarSprite (car sprite over your arrow, experimental), Hidden (map invisible, for the vibecheckGPS overlay), Classic (build 35, the old fallback).
- **Installs to:** `mediapc\UI.zip` (a complete copy of the game's `media\UI.zip` with my edits in it: `Controls\HUDAnnaControl.xaml`, the map include XMLs and a few small ones) plus loose HUD textures in `mediapc\UI\Textures\(HiRes\)Anthem\HUD\ANNA\` (map masks, border, list rows, the bunny).
- **Rebuild after a game update:** `make_minimap_43.py`, then `make_minimap_40.py`, `make_car_sprite.py`, `make_minimap_silver.py`, `make_minimap_hidden.py`, `sync_minimap_textures.py`, `make_boot_logo.py`. Every step stops if the game's files changed under it instead of guessing.
- **Credit:** see Credits in the main README. Grew out of my first VCCC minimap (`VCCC_mediapc_link_left.zip`; originals in `work\VCCC_link_left\`).
- **Contains no code.**

## Rules I learned the hard way
- The game's zips need every entry's data on a 4096-byte boundary (extra field `0x1123`). Repack with a normal zip tool and the game crashes as soon as it loads the menus. `tools\fzip_repack.py` does it right.
- `UI.zip` is the **current** stock `UI.zip` with only my edits re-applied as hunks, and the textures ship loose. So after a game update, rerun the build: it refuses if one of my hunks no longer applies instead of shipping a stale copy of the game's UI.
- Launch with Accessibility first and let "Syncing data…" finish; pressing Continue mid-sync crashes even clean builds.
- Every build is kept in `builds\minimap\` with its hash (see `BUILDS.md` there), so rolling back is a copy.

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-Minimap
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-Minimap
```
