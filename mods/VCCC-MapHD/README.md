# VCCC-MapHD

A sharper map picture under the minimap's roads. The game ships its map art up to level 3 (8 x 8 tiles, 8192 x 8192 for the whole map); this adds a level 4 (16 x 16 tiles, 16384 x 16384): the level-3 art upscaled 2x with the vibecheckGPS recipe (light denoise, lanczos, unsharp on brightness), re-encoded as BC1.

- **Installs to:** `mediapc\UI\Textures\Data_Bound\Map_Brio_<Season>\4-<row>-<col>.swatchbin` (256 tiles per season, four seasons) and `mediapc\UI\MapProfiles\MapProfileBrioHud.xml`.
- **Profile:** VCCC-Minimap's own `MapProfileBrioHud.xml` plus `background_tiles_4` / `background_textures_4_load_on_demand` and one level-4 tiles layer drawn above the level-3 ones. Level 3 stays underneath, so the map never goes blank while level-4 tiles load. Needs VCCC-Minimap (any variant); the loose profile overrides the copy inside the minimap's `UI.zip`.
- **Size:** about 540 MB (1,024 files of 524,428 bytes). Not in Git: build it locally.
- **Built by:** `python -I tools\make_map_hd.py` (about 70 s for all four seasons on 16 threads; numpy + ffmpeg). Reads the game, never writes it. Deterministic.
- **Rebuild** after a game update that touches the map art, and after every minimap rebuild (the profile is a copy of the minimap's): `python -I toolsmake_map_hd.py --xml-only` is enough when only the minimap changed. Level 4 is dimmed like level 3 (a=140) since minimap 41.
- **Contains no code.** Cosmetic, fine online. Untested in game (2026-11-16): not yet confirmed that the game loads a tile level the stock files don't have.
