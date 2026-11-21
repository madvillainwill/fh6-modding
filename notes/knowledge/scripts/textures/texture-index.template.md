# Texture index: which file is this icon

A visual index of the UI textures in `media/UI/Textures/` (low-res zips and their `hires/` twins), so that "which
texture is this icon" can be answered by looking it up instead of guessing. It covers the map icon atlases cell by cell
(with the position names and map symbolizers that point at each cell), thumbnail sheets of every UI texture zip, the
HUD / ANNA (minimap) and driver-label textures in detail, and which XAML file references which texture.

Game state: the same files the other docs use (`media/UI.zip` dated 2026-11-03, see `packaging.md` 5.3). Stock XAML
and map XML were read from the extracted copy of `media/UI.zip` (`work/stock/UI`); textures were read straight from
`<game>/Content/media/UI/Textures/` without writing anything there. Paths below are relative to
`media/UI/Textures/` (`Anthem.zip!HUD/ANNA/NorthIndicator.swatchbin` = entry `HUD/ANNA/NorthIndicator.swatchbin` of
`media/UI/Textures/Anthem.zip`) or to the root of `media/UI.zip` (`Controls/...`, `MapProfiles/...`). Line numbers are
1-based lines in the stock file. "(inferred)" marks anything not read directly from a file.

Related: `map-icons.md` (how the map draws vehicles and icons, filters, tags), `map-roads.md` (roads and the map tile
pyramid), `packaging.md` (zip layout, swatchbin header), `cut-content-ui.md` (unreferenced and missing textures),
`hud-controls.md` (what each HUD control binds).

---

## 0. Finding a texture from a screenshot

1. **Map icon (minimap, pause map, edge arrows):** open the atlas sheet of the right family (section 3.3; normal play
   = `ForteMapIconSheet_*`), find the cell, read its position name and symbolizer in section 3.4. If the icon is not in
   any atlas, it is a single-file icon (section 3.10): look at `zip_data_bound__Horizon_Map_pNN.png` and search the
   name in `data/texture-index.tsv`.
2. **HUD element:** the HUD textures live in `Anthem.zip` folder `HUD/` (sections 4 and 6.2) and in
   `data_bound/HUD.zip`, `data_bound/Speedo_*.zip`, `data_bound/Telemetry.zip` (section 7). Each thumbnail carries an
   index `#N`; the same `N` is column `sheet_idx` of `data/texture-index.tsv`, which also names the referencing XAML.
3. **Name tags over cars:** section 5.
4. **Anything else:** find the zip in section 9, page through its sheet, then look the entry up in
   `data/texture-index.tsv` (size, format, hires size, reference counts) and `data/texture-xaml-refs.tsv` (every stock
   reference with file and line).
5. Before trusting "no reference": many textures are named by building a path at runtime (section 10.2), so a
   texture with zero literal references can still be in use.

## 1. Sheets made

All sheets are PNG files in `work/knowledge_x/sheets/` (not tracked; rebuild with section 12). Counts:

{{SHEET_COUNTS}}

| Sheet family | Files | What is on it |
|---|---|---|
| Map icon atlases | `<Sheet>[_<Variant>]_<grid>.png` (table in 3.3) | the whole atlas decoded at hires, grid of the named slot layout drawn in cyan with `x,y` in every cell; cells a stock position name points at are outlined (yellow = drawn directly, orange = only reached through a switch resource pairing, see 3.8) and labelled with their position names (`pos_` dropped) |
| Every UI texture zip | `zip_<zip path, / as __>_pNN.png` + `..._index.tsv` | all entries in archive order, 128 px thumbnails, 12 x 8 per page, label `#index WxH format` and the entry name; transparent pixels over a grey checkerboard |
| `HUD/ANNA` (minimap HUD) | `HUD_ANNA_p01.png`, `HUD_ANNA_hires_p01.png` (+ index TSVs) | the 42 entries of `Anthem.zip!HUD/ANNA/` at 192 px, low-res and hires |
| Driver labels | `Driverlabel_p01.png` (+ index) | the 25 entries of `Anthem.zip!Icons/Spatial/` (23 driver-label icons, 2 Flag Rush icons) at 192 px |
| Map tiles | `Map_tiles_Summer_L0-2_p01.png`, `Map_tiles_Summer_L3_mosaic.png` | `data_bound/Map_Brio_Summer.zip` levels 0-2 as thumbnails, and the 64 level-3 tiles assembled, each labelled `3-x-y` |
| Our mods | `mod_VCCC-Minimap_textures.png`, `mod_VCCC-CarArrow_textures.png` (+ index) | the loose texture overrides those mods ship (low-res only for the minimap) |

The thumbnails of large textures are built from every k-th 4x4 block (k chosen so the result is about twice the
thumbnail size), then box-filtered; they show the picture, not every pixel. The atlas sheets and the `HUD_ANNA` /
`Driverlabel` sheets decode every block.

### 1.1 Atlas sheet files

{{ATLAS_SHEET_FILES}}

### 1.2 Zip sheet files

One row per low-res zip under `media/UI/Textures/` (the `hires/` zips hold the same entries at double size and are
not drawn separately). "Stock XAML refs" counts entries named literally by at least one stock XAML/XML file outside
`MapProfiles/`; "Map XML refs" counts entries named by a map profile (`filepath=`, `value=` or a map tile set).

{{ZIP_TABLE}}

## 2. Formats and decoding

### 2.1 What is in the UI texture zips

Header census of every entry of the 165 zips under `media/UI/Textures/` (88 low-res, 77 under `hires/`; no loose
files), reading the swatchbin header fields named in `packaging.md` / `tools/fh6check/textures.py` (format = u32 at
0x74). Every swatchbin here has one slice and one mip level; the kind byte at 0x5B is 6 for 28,647 entries and 4 for
30.

{{CENSUS}}

- Of the 13,708 hires entries, 13,691 are about twice the width of their low-res twin (ratio rounds to 2.0; this
  includes off-by-one sizes such as `List_Item_1of4` 82 -> 165), 11 have the same width and 6 other ratios (1.4-2.2).
  1,415 low-res entries have no hires twin (8 of the 21 `Anthem.zip` root files among them, and every entry of the 11 zips with
  no `hires/` copy: `Localized`, `OfflineThumbnails`, `Aftermarket_Logos`, `LiveryMaterials`, the four
  `Map_Brio_<Season>`, `OptionsPreview`, `The_Island`, `VideoTiles`). `data_bound/UI_Symbols.zip` does have one, spelled
  `hires/data_bound/ui_symbols.zip`.
- `OfflineThumbnails.zip` holds 154 WebP images (RIFF/WEBP), not swatchbins.
- Code 7 appears twice: `data_bound/HDRImages.zip!CalibrationBG.swatchbin` (1920x1080) and its hires twin (3840x2160).
  16 bytes per 4x4 block; for an HDR calibration image this is most likely BC6H (inferred). Not decoded.
- Codes 19 and 20 are one byte per pixel (`tools/fh6check/textures.py` format table): `Anthem.zip!Infographics/`
  (24 code 20, 6 code 19) and `Anthem.zip!TextureMaskGradients/` (5 code 19). They are drawn as grey here; that they
  are single-channel masks is inferred from the names and the byte count.

### 2.2 Decoder and how far it is checked

`texdec.py` (section 12) decodes BC7 with numpy, all eight modes, using the standard BC7 partition and anchor tables;
BC1 and RGBA8 are straightforward. `tools/bc7.py` only decodes modes 4-6 exactly and approximates the multi-subset
modes, which is not enough here: in the first 400 entries of `Anthem.zip` (1,496,838 blocks) the modes split
7: 1,045,471, 6: 151,224, 3: 92,289, 0: 77,152, 5: 72,513, 1: 42,781, 4: 13,998, 2: 1,410, so 70 % of the blocks are
mode 7.

Checks run (`t_selftest.py`, `t_partcheck.py`):

- table self-check: pixel 0 is subset 0 in every 2- and 3-subset partition and every anchor index points into its own
  subset (0 problems);
- modes 4-6: 3,178 sampled blocks decode bit-identical to `tools/bc7.py` (0 mismatches);
- multi-subset modes: no reference decoder is available, so they were checked for consistency: for each (mode,
  partition) the mean colour jump across block edges was compared with the jump inside blocks over `Anthem.zip`,
  `data_bound/Anthem.zip` and `data_bound/Horizon_Map.zip`. No partition stands out except mode 3 partitions 1, 15, 8
  and 2 (edge jump 2.2-3.3x the median of a mode whose median edge jump is only 5.8); those partitions put their
  subset boundary on the block border, so a real edge there is expected (inferred). The decoded sheets show clean
  shapes with no block noise (sections 3-5).

### 2.3 Decode failures

- 2 entries not decoded: the code-7 HDR calibration image and its hires twin (2.1). They show as magenta squares on
  `zip_data_bound__HDRImages_p01.png`.
- 0 reserved (mode 8) BC7 blocks were met in the blocks counted above; the decoder would paint them magenta.
- 0 thumbnails failed in the 88 zip runs (`notes` column of every `*_index.tsv` is empty except the HDR entry).
- `MapProfiles/MapIncludes/MapIncludeDebugBackgroundTileLayout.xml` is not well-formed XML (line 4, comment
  `<!------------------- -->` contains `--`); no profile includes it, so the cross-reference below skips it.
- One stock symbolizer resolves to no texture: `MapIncludeMainCampaign.xml` L1468 uses `pos_finale_shadow` without a
  `Texture` child; `pos_finale_shadow` is defined twice (atlas cell (0,4) and a single file, `map-icons.md` 1).

## 3. Map icon atlases

### 3.1 Textures

All in `data_bound/Horizon_Map.zip` (hires in `hires/data_bound/Horizon_Map.zip`) under `icons/MapIcons/`. The map
XML names them `Data_Bound\Horizon_Map\icons\MapIcons\<name>.png`: `atlas_texture` in
`MapIncludeColorblindMode<Mode>.xml` L19 (Forte), `MapIncludeEliminatorColorblindMode<Mode>.xml` L40,
`MapIncludeHideSeekColorblindMode<Mode>.xml` L36 (L35 in the Deuteranopia file) (Hide & Seek); `minimap_vehicle_atlas_texture`
(`MapIncludeSharedResources.xml` L319) and `private_adventure_radius_texture` (L712). HighContrast reuses the normal
sheet in all three families.

{{ATLAS_TEX}}

### 3.2 How a symbolizer picks a cell

A symbolizer draws one cell: `Texture` picks the sheet, `AtlasSlots` the grid (`atlas_4x4` = 8 x 4 cells of 128 px on
the 1024 x 512 low-res sheet, grids in `map-icons.md` 7.2) and `AtlasPos` the cell (`x`, `y` counted in that grid).
Any of the three can be a switch resource whose `Value`s change with element tags, so one symbolizer can reach several
cells. `cells.py` resolves every `resource_key` chain to its leaf values, which family (Forte / Eliminator / Hide &
Seek) a symbolizer belongs to from the colour-blind include its profile pulls in, and pairs every reachable position
with every reachable grid.

- 8 cell positions carry their own `x_slots="1" y_slots="1"` (`mapincludeatlaslocations.xml` L8-13, L216, L233,
  e.g. `pos_prstunt_dangersign` x=1). Read literally, x=1 in a 1 x 1 grid is out of range; the art at 4x4 cell (1,0)
  is the danger sign, so the symbolizer's `AtlasSlots` wins and the position's own slot count is ignored for sheet
  cells (inferred from the decoded art).
- 328 `pos_*` resources are single files (`filepath=`, all with `x_slots="1" y_slots="1"`), 92 are sheet cells
  (`x=` / `y=` and no `filepath=`) and 3 are switch resources with `Value` children (`pos_reward_board`,
  `pos_collectable`, `pos_tanky`: `MapIncludeMainRewardBoards.xml` L3, L18, L33); counts per definition, including
  duplicates and the 18 `Key=` spellings.
- Stock totals: 67 map XML files (16 profiles + 51 includes; 66 parsed, the failure is in 2.3), 470 symbolizers or symbolizer templates with an atlas or texture
  child, 151 (sheet, grid, cell) combinations reached, 130 of them inside the grid, 276 distinct single-file icons.

### 3.3 Atlas sheet files

Listed in 1.1. The four colour-blind variants of each family have the same layout; only colours differ (the
Deuteranopia / Protanopia / Tritanopia PNGs are there to compare). Labels on the sheets are the position names
without the `pos_` prefix.

### 3.4 Forte sheet (normal play), every named cell

"Decoded content" is from the low-res decode: mean RGB of the pixels with alpha > 128 and the share of the cell they
cover (`cover`), or `empty` when no pixel reaches alpha 8. "Looks like" was written from the hires sheet. "Drawn by"
gives the symbolizer line and its group (`-` = a symbolizer outside a named group); all uses are in
`data/atlas-cells.tsv`.

{{FORTE_CELLS}}

Cells reached by symbolizers but empty in the Forte sheet: 4x4 (2,1) `pos_tanky_collectible`, 4x4 (5,1)
`pos_beautyspot_notfound` / `pos_remote_eliminator_h2h_opponent`, 2x2 (8,2) / (9,2) `pos_fasttravelboard_*`, 2x2
(15,5) `pos_remote_eliminator_h2h`. Anything drawn into those cells shows up wherever those positions are used.

### 3.5 Eliminator and Hide & Seek sheets

Same positions, different art; most cells are empty. A cell "not drawn" here has no in-range use by any symbolizer of
that family, per the include closure `xref_map.py` computes (e.g. no race-event disc is reached there).

{{ELIM_HS_CELLS}}

### 3.6 MiniMapVehicleSheet (Playground game players and Flag Rush zones)

512 x 640 low-res, grid `minimap_vehicle_atlas_4x4` = 4 x 5 cells of 128 px. Used by the `local_player_pg*` /
`vehicle_player_remote_pg*` groups of `MapIncludeHudVehicles.xml` / `MapIncludeMainVehicles.xml` and the Flag Rush
zones of `MapIncludeHudPlaygroundGames.xml`. The switch resources `local_player_pg_foreground_icon_pos` and
`remote_player_pg_foreground_icon_pos` pick the game-mode glyph (shield, skull, plus, crown, shattered crown).

{{MINI_CELLS}}

### 3.7 Art that no position name points at

Opaque pixels (alpha > 128) outside every in-range named cell, collected per 32-px cell (`unnamed.py`):

| Sheet | Opaque px | Unnamed opaque px | Where (atlas_4x4 cell, atlas_2x2 cells) | Looks like |
|---|---|---|---|---|
| Forte | 124,706 | 2,325 | 4x4 (7,1) = 2x2 (14,2); 4x4 (6,2) = 2x2 (13,4) | yellow disc with black tick (mean 224,213,0); pink disc in a dark ring (mean 173,39,94) |
| Eliminator | 36,026 | 7,724 | 2x2 (14,2); 4x4 (6,2) = 2x2 (12,5), (13,4), (13,5) | cyan target badge; navy chequered-flag tile in a cyan rounded frame |
| Hide & Seek | 21,674 | 4,296 | 4x4 (6,0) = 2x2 (12-13, 0-1); 2x2 (14,0) | white teardrop pin (Forte and Eliminator reach this area through the `atlas_4x2` laurel cells, Hide & Seek has no such use); the down triangle at 1x1 (29,1) (only (28,1) is used in this family) |
| MiniMapVehicleSheet | 12,982 | 632 | (2,4) | white crosshair target |

These are free art for a mod (point a position at them) and also places a sheet edit can change without touching any
icon the game draws today.

### 3.8 Switch pairings and out-of-range combinations

Groups such as `vehicle_player_remote_plain` (`MapIncludeHudVehicles.xml` L413), `vehicle_player_remote`
(`MapIncludeMainVehicles.xml` L299) and `vehicle_player_out_of_universe` (L356) take position and grid from two switch
resources (`remote_player_pos` with `remote_player_plain_atlas_slots` / `remote_player_atlas_slots`) whose values
change together. Pairing every reachable position with every reachable grid therefore also lists combinations the
game presumably never forms (inferred); they are marked "switch pairing only" in 3.4 (orange outline on the sheets).
21 (sheet, grid, cell) combinations fall outside their grid, all 2x2 positions met with the 4x4 grid. They come from
those three groups, plus the two `vehicle_player_remote_hide_seek_ping` groups (`MapIncludeHudVehicles.xml` L488,
`MapIncludeMainVehicles.xml` L278), which fix `pos_remote_hide_seek_pinged_hider` (2x2 cell (15,2)) but take the grid
from the same switch; in Hide & Seek that switch presumably yields the 2x2 grid (inferred):

{{OOR}}

### 3.9 Position names nothing draws

{{UNUSED_COUNT}} defined in the stock map XML are not drawn under their own name by any symbolizer (neither as a cell nor as a
single file; two of them are switch resources a symbolizer does use, see below):

{{UNUSED}}

By kind: 28 are sheet cells (the four `pos_collectable_*` cells, the four multiplayer-building states, the race types
`speed` / `extreme` / `rally_*`, the five `pos_spectrum_rank_*`, the three character boards, `pos_active_races`,
`pos_speedchamp_shadow`); 3 are switch resources (`pos_reward_board`, `pos_collectable`, `pos_tanky`); 18 are single
files under `Data_Bound\PDLC2\` (the `pos_prstunt_*_dirt|road|street` set); 17 are other single files (the eleven
`pos_story_*`, `pos_finale_astra`, `pos_eventtlab_icon`, `pos_icon_upsell_placeholder`, the two
`pos_expedition_accolade_*`, `pos_season_playground_arena_active`).

- `pos_reward_board` and `pos_tanky` are not dead: they are the `AtlasPos` of the `reward_board` and `tanky`
  symbolizers (`MapIncludeMainRewardBoards.xml` L53, L75), and the cells they switch to are listed under their leaf
  names in 3.4. Only `pos_collectable` (L18) has no user, which leaves its four leaf cells unreached. The four
  multiplayer-building cells are named only inside a commented-out block (`MapIncludeHudVehicles.xml` L135).
- 5 of the 35 unused single files are shipped in `data_bound/Horizon_Map.zip`: `icons/MapIcons/Appendage_EventLab`
  (`pos_eventtlab_icon`), `icons/MapIcons/Icon_Accolades_MiniMap` and `Icon_Accolades_MiniMap_Complete` (the two
  `pos_expedition_accolade_*`), `icons/MapIcons/Finales/Icon_Finale_Astra` (`pos_finale_astra`) and
  `icons/MapIcons/PlaygroundGames/Icon_PlaygroundGames_Seasonal_Active` (`pos_season_playground_arena_active`). The
  other 30 (all 18 PDLC2 files, the eleven `pos_story_*`, `pos_icon_upsell_placeholder`) are not in any UI texture zip.

### 3.10 Single-file map icons

{{SINGLE_COUNTS}}. Each is a `pos_*` resource with `filepath=` and `load_on_demand="true"`, drawn through
`TextureAtlas` or `AtlasPos` (the whole file is one cell). By folder:

{{SINGLE_TABLE}}

Named by a stock symbolizer but not in the zip (the icon cannot appear unless the game supplies it elsewhere):

{{SINGLE_MISSING}}

### 3.11 What our minimap builds change

Running the same cross-reference on the map profiles inside each `mods/VCCC-Minimap*/mediapc/UI.zip`: the only change
in reached cells against stock is that 4x4 (5,0) `pos_local_player` (the white arrow) is also drawn by
`vehicle_player_remote_plain` (`MapIncludeHudVehicles.xml`) and `vehicle_player_remote_pg_main_map`
(`MapIncludeMainVehicles.xml`) in VCCC-Minimap, -CarSprite, -Hidden, -NorthUp, -Silver and -Yesterday; -NaviLink adds
only the HUD one plus 2x2 (15,4) for its `vehicle_vccc_traffic` group; -Classic matches stock. No build adds a
single-file icon. Loose sheet overrides: `mods/VCCC-Minimap/mediapc/UI/Textures/data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin`
(low-res) and both resolutions in `mods/VCCC-CarArrow` (`mod_*_textures.png`, section 1).

## 4. HUD/ANNA and minimap textures

`Anthem.zip!HUD/ANNA/` holds the minimap frame, its opacity masks, the ANNA / ForzaLink list segments and a few
icons; 40 of the 42 are referenced from `Controls/HUDAnnaControl.xaml`. Sheets: `HUD_ANNA_p01.png` (low-res),
`HUD_ANNA_hires_p01.png`; `#` below is the index on those sheets and in `zip_Anthem_p02/p03.png` minus 175.
"Our mods" counts references in our XAML (the theme and minimap folders carry copies of `HUDAnnaControl.xaml`) and
the mods that ship a loose file at the same path (`mediapc/UI/Textures/Anthem/HUD/ANNA/...` or `.../HiRes/...`).

{{ANNA_TABLE}}

- The map picture itself is not here: it is the tile pyramid `data_bound/Map_Brio_<Season>.zip` (85 BC1 tiles
  1024 x 1024 per season: level 0 = 1 tile, 1 = 4, 2 = 16, 3 = 64; `map-roads.md` 8). In `Map_tiles_Summer_L3_mosaic.png`
  tile `3-x-y` sits at column x, row y and the tiles join seamlessly, so `x` runs east and `y` south (inferred from the
  coastlines matching across tile borders).
- `D-PAD_Up_Disabled` and `D_PAD_Down_Disabled` have no literal stock reference.
- Our minimap mods ship 400 x 380 low-res masks and frame (`mod_VCCC-Minimap_textures_index.tsv` rows 21-27) where
  stock is 300 x 300.

## 5. Driver labels (name tags)

`Anthem.zip!Icons/Spatial/` = 23 driver-label icons under `Driverlabel/` plus 2 Flag Rush icons. All white on
transparent except the grey `StatusPill` and the pink placeholder text on `CreatingChallenge_DriverLabel` (the label
XAML tints them). Sheet `Driverlabel_p01.png`; `#` = index in `zip_Anthem_p08/p09.png` (766-790).

{{DRIVER_TABLE}}

- 7 icons have no literal stock reference (`Away`, `Drone`, `EventSetup`, `Map`, `Pause`, `Photo`, `Upgrading`);
  `Resources/Anthem/Shared_CarLabel.xaml` names the others one by one, so these 7 are either picked by code or unused
  (inferred).
- `CreatingChallenge_DriverLabel` is a placeholder: the art carries the pink words "creating challenge placeholder"
  over a plus-in-ring glyph, and `Shared_CarLabel.xaml` L848 references it.
- The pointer under far-away name tags is `Arrow.swatchbin` (`Scenes/Anthem/AR_OpponentLabel.xaml` L467).

## 6. `Anthem.zip` (1,555 entries)

### 6.1 By folder

{{ANTHEM_FOLDERS}}

`Icons/TiledMenus/` (302 entries, 15 with a literal reference) and `Icons/PauseMenu/` (80, 2) are most likely named
through runtime-built paths (section 10.2; inferred).

### 6.2 `HUD/` (everything except `HUD/ANNA/`)

{{HUD_TABLE}}

## 7. HUD zips outside `Anthem.zip`

### 7.1 `data_bound/HUD.zip` and `data_bound/Telemetry.zip`

{{HUDZIP_TABLE}}

### 7.2 Eliminator HUD labels (`data_bound/Eliminator.zip!HUD_Label/`)

{{ELIM_LABEL_TABLE}}

### 7.3 Speedometer zips

The digit, needle and number pictures of the three speedometer styles. Per-entry rows are in `data/texture-index.tsv`.

{{SPEEDO_TABLE}}

## 8. `data_bound/Horizon_Map.zip` by folder

1,017 entries: the atlas sheets, the single-file icons of section 3.10, region art, filters and map legends.
"Overridden by our mods" is dominated by VCCC-MapIcons-Mono, which ships greyed copies of the `icons/MapIcons/` files.

{{HMAP_TABLE}}

## 9. All UI texture zips

The per-zip table with sheet pages is in 1.2. Summary: {{UNREF_COUNT}}. Zero literal references does not mean
unused (10.2): `Upgrade_Parts` (902), `Series0-7` (808), `Aftermarket_Logos` (351), `OptionsPreview(s)` (476) and
`CharacterCustomisation` (1,584, 7 literal) are presumably named by data-driven paths (inferred: almost none of their
entries is named literally, yet the menus they belong to show pictures).

## 10. How XAML names textures, and which ones

### 10.1 Reference forms

A texture is named by a path ending in `.png` (sometimes `.tga`); the archive holds a `.swatchbin` at the same path,
and `<zip path>/<entry>` maps to the folder `Textures/<zip path without .zip>/<entry>` (`packaging.md` 5.4). In stock
XAML/XML outside `MapProfiles/` the path starts with `/ForzaUI;component/Textures/` 2,123 times (once without the
leading slash), `game:/Media/UI/Textures/` 318 times (288 of them written with backslashes and in mixed case,
`game:\Media\UI\Textures\`), `/Textures/` 25 and `Textures/` 20 times. Map XML uses `Data_Bound\...\name.png` relative to
`Textures/`.
`xref_xaml.py` keys every reference by the part after the last `Textures/`, without extension, case folded, and
matches it against the census.

{{REF_STATS}}

### 10.2 Runtime-built paths

The fragments without a folder are pieces of paths that XAML assembles: for example
`Resources/Anthem/Shared_Spatial.xaml` L202-205 maps the festival site to `HorizonFestival_Main.png` /
`HorizonFestival_LegendIsland.png` through a `MappingConverter` (`A_Converter_FestivalSiteImageSource`), and L207 feeds
`FestivalSiteId` through it to `local:MultiStringFormatter.Param1`
of an `FZMaterial` style; L216 defines the suffix `.png` as `A_String_DefaultFileSuffix`;
`Resources/Anthem/Global_Theme_Default.xaml` L655-657 sets a folder prefix
`/ForzaUI;component/Textures/Data_Bound/Horizon_Map/filters/default/` and the suffix `A_String_ColorblindModeSuffix`
`.png` (the colour-blind themes swap the suffix for `_Deuteranopia.png`, `_Colorblind.png`, ...). Any texture in a
folder used this way can be live without a literal reference. One stock "reference" is a comment pointing at an art
source file (`Resources/Anthem/Global_Colors.xaml` L71, `//woodstock_ui_art/PDLC_1/.../Colour_Palette.png`).

### 10.3 Full paths that name nothing shipped

By folder (the PDLC folders are the bulk; their textures are not in this install's `media/UI/Textures/`; whether
DLC content would bring them is inferred):

{{MISS_TABLE}}

Every reference, with file, line, the resolved zip and entry, size and format, is in `data/texture-xaml-refs.tsv`;
`cut-content-ui.md` keeps its own list of live references to textures that are not shipped (187 there; the two
scripts do not count references the same way).

## 11. Our mods

- Our XAML (theme folders, minimap `UI.zip` copies, {{MOD_REF_MODS}} mods with any texture reference) names
  {{MOD_NEW_REFS}} texture paths that stock does not already name: every texture our XAML uses is a stock texture or a
  loose override of one.
- Loose texture overrides per mod (files under `mods/<Mod>/mediapc|media/UI/Textures/`, keyed like the stock entries;
  a hires file is one under `HiRes/`). VCCC-MapHD (retired) ships 4 x 256 tiles `Map_Brio_<Season>/4-x-y.swatchbin`, a
  level 4 that stock does not have, plus its own `MapProfileBrioHud.xml`; those files add entries rather than replace
  any, so they count 0 in the zip tables of section 1.2:

{{MOD_OVERRIDES}}

## 12. Data files and regenerating

Tracked data (tab-separated, UTF-8):

- `data/texture-index.tsv`: one row per low-res entry of every UI texture zip (15,123 rows): zip, entry, width, height,
  format, mips, hires size, sheet file and index, counts of stock XAML / map XML / our-mod XAML references, our mods
  that override it loose, decode note.
- `data/texture-xaml-refs.tsv`: every texture-looking string in stock XAML/XML outside `MapProfiles/` (2,523 rows) with
  file, line, the raw reference, resolved zip, entry, size and format (empty when nothing shipped matches), plus one
  row per mod for references stock does not have.
- `data/atlas-cells.tsv`: one row per (sheet, grid, cell, symbolizer use), with pixel box, position name, file, line,
  group, symbolizer name, type, sort order, whether it is a switch pairing or out of range, and the decoded content.

Scripts: `scripts/textures/` (run with `python -I` from a scratch copy so outputs stay out of `notes/`; `W` = a work
folder, `S` = a sheets folder, `UI` = the extracted stock `media/UI.zip`):

```
python -I census.py W/census.tsv                                  # header census of all UI texture zips
python -I t_selftest.py ; python -I t_partcheck.py                # decoder checks (2.2)
python -I run_all_thumbs.py S                                     # zip_*.png + zip_sheets.json (reads W/census.tsv next to it)
python -I thumbs.py S HUD_ANNA Anthem.zip --prefix HUD/ANNA/ --size 192 --cols 8
python -I thumbs.py S HUD_ANNA_hires hires/Anthem.zip --prefix HUD/ANNA/ --size 192 --cols 8
python -I thumbs.py S Driverlabel Anthem.zip --prefix Icons/Spatial/ --size 192 --cols 8
python -I thumbs.py S Map_tiles_Summer_L0-2 data_bound/Map_Brio_Summer.zip --prefix 0- --prefix 1- --prefix 2- --size 128 --cols 16 --rows 6
python -I tile_mosaic.py S Summer
python -I loose_sheet.py S mod_VCCC-Minimap_textures mods/VCCC-Minimap/mediapc/UI/Textures --skip-hires
python -I loose_sheet.py S mod_VCCC-CarArrow_textures mods/VCCC-CarArrow/mediapc/UI/Textures
python -I xref_map.py UI/MapProfiles W/map_xref.json
python -I cells.py W/map_xref.json S W/cells.json                 # atlas sheets + cell table
python -I unnamed.py W/cells.json                                 # 3.7
python -I xref_xaml.py UI mods W/census.tsv W/xaml_xref.json
python -I aggregate.py W S W/data_out W/frag.md UI/MapProfiles    # data/*.tsv
python -I texdoc.py W S UI/MapProfiles texture-index.template.md texture-index.md
```

`texdec.py` (BC7 / BC1 / RGBA8 decoder) and `imgio.py` (PNG writing and labels through ffmpeg `drawtext`) are shared
by all of them. Rerun everything after a game update; the census, the cross-references and the doc are rebuilt in a
few minutes, the 88 zip sheets in about five and a half (327 s in the last run; unverified, not re-timed).

## 13. Fact-check notes

Second pass over the generated numbers:

- The census was run twice from scratch and produced byte-identical output (28,831 rows).
- Spot checks against the XML: `pos_prstunt_speedcamera` is `mapincludeatlaslocations.xml` L8 (x=0 y=0), the
  `speedtrap` group draws it with `atlas_4x4` at `MapIncludeMainAmbientGameplay.xml` L510-513; `pos_local_player` is
  L134 (x=5 y=0), drawn by `vehicle_player_local_plain` at `MapIncludeHudVehicles.xml` L273-282. Both match the art
  on the sheet (speed camera at 4x4 (0,0), arrow at (5,0)).
- The Forte cell contents agree with `map-icons.md` 7.3 (arrow at (5,0), drivatar disc (15,0), cyan friend (15,2),
  lime convoy (14,3) / (15,3), empty (15,5), white bar (14,5)), decoded independently with a different decoder.
- `HUD/ANNA` and `Icons/Spatial` index files were regenerated and came out byte-identical to the first run.
- The minimap mods' textures: low-res frame and masks are 400 x 380 in our build (`mod_VCCC-Minimap_textures_index.tsv`),
  stock 300 x 300 (census).
- Corrected while checking: the first summary called all hires twins "exactly" double size; 13,691 only round to a
  ratio of 2.0 and include off-by-one sizes (2.1). `UI_Symbols` was first listed among the zips without a hires copy;
  its hires copy differs only in letter case.
- Every "Looks like" entry was written from the hires sheets and compared with the low-res mean colours in the same
  row; descriptions are deliberately short and say nothing about use beyond the position name.
- The 21 out-of-range combinations were traced use by use (3.8): 117 uses, all from the three remote-player groups
  and the two Hide & Seek ping groups; none from a symbolizer with a fixed grid.

## Open questions

- Code 7 (`HDRImages.zip!CalibrationBG`): BC6H or something else? Needs a BC6H decoder.
- Formats 19 vs 20: both one byte per pixel; what separates them (UNORM vs sRGB, or R8 vs A8) is unknown.
- The 7 driver-label icons and other textures with no literal reference: picked by code, or unused? A Process
  Monitor capture cannot tell (they live inside zips); an in-game override test of one icon would.
- Whether the game honours a loose single-file map icon override under `mediapc/UI/Textures/data_bound/Horizon_Map/`
  for `load_on_demand` icons the same way it does for the atlas sheets (our CarSprite build relies on it; untested
  here).

## Fact-check notes (independent re-check)

A second pass re-derived 42 concrete claims from the files with separate scripts (zip headers read with Python
`zipfile`, the map XML and stock XAML read as text, cells decoded with `tools/swatch_view.py`), not with the
generators in section 12.

Corrected:

- Map XML count: 67 files under `MapProfiles/` (16 profiles + 51 includes; the same 67 are in `media/UI.zip`), 66 of
  them parse. The doc said 66 (65 parsed). Fixed in 3.2.
- `pos_*` definitions: 328 single files, 92 sheet cells and 3 switch resources (`MapIncludeMainRewardBoards.xml` L3,
  L18, L33). The doc counted the switches as sheet cells (95). Fixed in 3.2.
- Unused positions (3.9): the 66 split into 28 sheet cells + 3 switch resources + 18 PDLC2 files + 17 other files (it
  said 31 cells). `pos_reward_board` and `pos_tanky` are used through `AtlasPos` (L53, L75); only their leaf names are
  drawn. "None of the 35 unused single files is shipped" was wrong: 5 are in `data_bound/Horizon_Map.zip` (listed in
  3.9).
- Reference forms (10.1): `/ForzaUI;component/Textures/` is 2,123 rows of `data/texture-xaml-refs.tsv`, one without
  the leading slash (it said 2,122, so the five forms summed to 2,522 instead of 2,523). 288 of the 318
  `game:/Media/UI/Textures/` rows are written with backslashes; a forward-slash-only grep finds 30.
- `Shared_Spatial.xaml`: the `MappingConverter` spans L202-205 and the `FestivalSiteId` binding is at L207 (was
  "L202-204 maps `FestivalSiteId`").
- 2.1: 8 of the 21 `Anthem.zip` root files lack a hires twin (13 have one); the old wording read as all of them.
- 3.1: Hide & Seek `atlas_texture` line numbers added (L36; L35 in the Deuteranopia file).

Confirmed exactly: 165 zips (88 low-res, 77 hires, no loose files); 15,123 / 13,708 entries; every row of the format
table in 2.1; kind byte 6 x 28,647 and 4 x 30; one slice and mip byte 1 in all 28,677 swatchbins; 1,415 entries
without a twin, 13,691 / 11 / 6 ratio split and the six odd ratios; the 11 zips without a hires copy and the
`ui_symbols.zip` spelling; `CalibrationBG` 1920x1080 / 3840x2160 code 7; the code 19/20 split in `Infographics/` and
`TextureMaskGradients/`; the BC7 mode counts of 2.2 (1,496,838 blocks, 69.8 % mode 7); the five atlas sheet sizes;
the grid sizes in `MapIncludeSharedResources.xml` L19-26 and L320; the eight `x_slots="1"` cell positions at
`mapincludeatlaslocations.xml` L8-13, L216, L233; `pos_prstunt_speedcamera` L8 and `pos_local_player` L134; 392
distinct `pos_*` keys and 18 `Key=` spellings; 470 symbolizers, 151 / 130 / 21 combinations and 117 out-of-range
uses; the debug include's bad comment on line 4 and that nothing includes it; `pos_finale_shadow` at
`MapIncludeMainCampaign.xml` L1471 (inside the L1468 symbolizer) with no `Texture` child, defined at L173 and L363;
the 276 / 265 single-file totals of 3.10 and four of the 11 missing names; 42 `HUD/ANNA` entries with 40 named in
`HUDAnnaControl.xaml` and nine of their line numbers; no literal reference to the two D-pad textures or the seven
driver-label icons; the driver-label line numbers (AR_OpponentLabel L467, A_PlayerSpotlightPanel L163,
Shared_CarLabel L603 / L848 / L1027, AR_FlagRush L227) and three other HUD texture lines; archive indices 175 and
766-790; the 85 BC1 map tiles (1 / 4 / 16 / 64, all 1024x1024); literal reference counts for 10 zips in 1.2
(Telemetry 19, HUD 27, Speedo 87 / 62 / 78, Checkbox 5, Currency 16, CreativeHub 15, UI_Symbols 31, Upgrade_Parts 0);
12,616 entries with no reference; the loose texture counts of all 10 mods in section 11, the 472 `Horizon_Map.zip`
overrides, the 400 x 380 minimap masks and which mods ship `NorthIndicator` / `List_Item_*`; 272 PNG sheets and 94
TSVs; `pos_local_player` in the remote-player groups of VCCC-Minimap and -NaviLink and not in -Classic (3.11).

Cell contents: 13 atlas cells and 3 MiniMapVehicleSheet cells re-decoded with `tools/swatch_view.py` agree on empty
versus drawn and on colour within its approximation. Cell 1x1 (28,1) does not (146 grey, cover 0.14 against 233,
0.11): half its blocks are mode 7, which `tools/bc7.py` only approximates; `texdec.py` reproduces the doc's value. The
multi-subset BC7 modes (0-3, 7) still have no reference decoder, so decoded colours of cells made mostly of those
blocks rest on `texdec.py` alone (unverified independently). The sheet build time (section 12) was not re-timed and is
marked unverified.
