# VCCC-Minimap

The vibecheckGPS minimap (build 29, rebased onto the current game): 340×720, bottom-left, one fixed close zoom at any speed, crisp roads over the map art, thin 2-unit black frame, rotates with the car. You: a white arrow (VCCC-CarArrow); friends/convoy: white dots 80% of your arrow; other players: smaller white dots, all with a black border, including players in another server shard, in estates and while paused. LINK / CHAT row on top of the map, with their menu and chat history opening above it. Hot-pink pop (wash + frame, back to black in under a second) when LINK or CHAT opens, on entering a region and when a destination is set; the LINK / CHAT outline is hot pink while active, and a neon-pink comet chases round the frame until you pick a ForzaLink option. Region names show over the top of the map. GPS tag in the corner: wide VIBECHECK caps with a cyan / pink split that glitches now and then, GPS on a pink chip, sparks rising off it (VCCC-Minimap-Silver: silver instead of pink). The left column (map, LINK menu, location banner, player list) is sized for a HUD scale around 66%. Players can still blink while the game moves them between server shards; the stock pause map does that too.

- **Credit:** see Credits in the main README.
- **Source:** extracted from `VCCC_mediapc_link_left.zip` (last known good, 2026-11-14). Originals in `work\VCCC_link_left\`.
- **Installs to:**
  - `mediapc\UI.zip`: a complete replacement for the game's `media\UI.zip`. The main minimap edit is `Controls\HUDAnnaControl.xaml`; it also carries the base minimap edits it grew out of and the loading-screen XAML (`Resources\Anthem\Shared_LoadingScreens.xaml`, `Scenes\Anthem\Loading.xaml`).
  - `mediapc\UI\Textures\Anthem.zip`: a complete replacement for `media\UI\Textures\Anthem.zip`, with 7 minimap masks/border and 21 ForzaLink list-item textures changed.
  - `mediapc\UI\Textures\HiRes\Anthem\HUD\ANNA\`: 29 loose 4K versions of those textures.
- **Contains no code.**

## Changes since the link_left build
- **2026-11-14, 6 px padding:** the whole minimap block's root margin in `Controls\HUDAnnaControl.xaml` went from `Margin="-126,0,0,-55"` (tuned for a pushed-in HUD safe area) to `Margin="7,0,0,7"`. With the **default** safe area at **66% HUD** on 3840×1600, 1 UI unit ≈ 0.98 px, so the map's black border (1 unit outside the map) sits about 6 px from the left and bottom screen edges. Repacked with `tools\fzip_repack.py`; only that one entry differs from the link_left `UI.zip`.

- **2026-11-14, speed zoom (checkpoint `minimap-02-speedzoom`):** 2× zoom when slow, stock zoom from about 60 mph. In `HUDAnnaControl.xaml`: `A_Double_MiniMap_MinSpeed` 2→24, `MaxSpeed` 50→27 (assumed m/s, so about 54→60 mph), `MinDistance` 500→250 (half = 2×), `MaxDistance` 700→600 (about stock at 60 mph). The game blends between the two over that speed range. Applies to both the map and its icon layer. (It had no visible effect; neither did FOV in 02b.)

- **2026-11-14, builds 05–08:** see `builds\minimap\BUILDS.md` for every build. Now in the mod: **08** — map 680×410, zoomed in about 2.7× vs stock (`MaxiumProjectionSize` 900; this is the setting that actually zooms), you = black 50% triangle arrow that turns with the car, friends + convoy green and 1.5× bigger. North-up version: **VCCC-Minimap-NorthUp** (install one or the other; the menu switches between them).
- **2026-11-15, build 09:** 08 zoomed out about 3× once you drove off and stayed there. `MaxiumProjectionSize` 900→300 caps that at about the standing-still view, so the zoom holds steady. `UI_09w_gentle.zip` (450) allows a little zoom-out if you prefer.

- **2026-11-15, builds 10-11:** map 612×512, arrow halved, white/purple dots with black borders (10); speed zoom close/far around 60 mph (11); sharper map tiles from the pause map's level (12); taller/narrower, smaller dots with thin borders (13); FX pass: Horizon_A italic GPS tag with pink glow, 18 sparks, pink chase border (14); rebased onto the current game files: only our edits ride on top of the stock UI.zip, textures loose (15). Map tiles: the game's highest level is 3 (8×8 tiles of 1024², 8192² for the whole map, BC1); 12+ already uses it. Fallbacks with height 410: `UI_11s_speedzoom_h410.zip`. See `builds\minimap\BUILDS.md`.

## Rules (from the minimap chat)
- The game's zips need every entry's data on a 4096-byte boundary (extra field `0x1123`). Repacking with a normal zip tool crashes the game when it loads the menus.
- Any minimap height above 380 crashed in testing (400–760). Width up to 840 is fine. Lead: the masks and border are exactly 400×380 / 800×760.
- Launch with Accessibility first and let "Syncing data…" finish; pressing Continue mid-sync crashes even clean builds.

## Rebased onto the current game (build 15, 2026-11-15)
Builds up to 14 shipped VCCC's whole `UI.zip` and `Anthem.zip`, cut from game files older than the Drift Attack update. With them installed the Drift Attack rivals HUD (chevrons, clipping-zone multiplier), the new evolving-world roads on the maps and other 11-03/11-05 changes were missing.
- `UI.zip` is now built from the **current** stock `UI.zip`: our 7 rewritten files kept, 11 small edits re-applied as hunks (HUD margins, purple ForzaLink/chat colours, red GPS route, pink evolving-world roads, level-3 map tiles, full-window welcome video, reward thumbnail), everything else stock. `tools\classify_zip_diff.py` sorts edits from old copies; `tools\make_minimap_15.py` builds it.
- `Anthem.zip` is gone: its 28 changed textures (minimap masks, border, list frames) ship loose in `mediapc\UI\Textures\Anthem\HUD\ANNA\`, like the HiRes ones always did. The 4 Drift Attack textures come from the game again.
- After the next game update: rerun `tools\make_minimap_15.py` (it refuses if one of our hunks no longer applies).
## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-Minimap
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-Minimap
```
