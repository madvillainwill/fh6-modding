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

- atlas: 46 PNG files
- zip: 219 PNG files
- focus: 5 PNG files
- mod: 2 PNG files
- total: 272 PNG files, 94 index TSVs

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

| File | Sheet | Grid (slots x by y) | Image px | Decoded from |
|---|---|---|---|---|
| `EliminatorMapIconSheet_atlas_1x1.png` | EliminatorMapIconSheet | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `EliminatorMapIconSheet_atlas_2x2.png` | EliminatorMapIconSheet | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `EliminatorMapIconSheet_atlas_4x4.png` | EliminatorMapIconSheet | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `EliminatorMapIconSheet_atlas_4x2.png` | EliminatorMapIconSheet | `atlas_4x2` (8 x 8) | 2048x1024 | hires |
| `EliminatorMapIconSheet_Deuteranopia_atlas_1x1.png` | EliminatorMapIconSheet_Deuteranopia | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `EliminatorMapIconSheet_Deuteranopia_atlas_2x2.png` | EliminatorMapIconSheet_Deuteranopia | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `EliminatorMapIconSheet_Deuteranopia_atlas_4x4.png` | EliminatorMapIconSheet_Deuteranopia | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `EliminatorMapIconSheet_Deuteranopia_atlas_4x2.png` | EliminatorMapIconSheet_Deuteranopia | `atlas_4x2` (8 x 8) | 2048x1024 | hires |
| `EliminatorMapIconSheet_Protanopia_atlas_1x1.png` | EliminatorMapIconSheet_Protanopia | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `EliminatorMapIconSheet_Protanopia_atlas_2x2.png` | EliminatorMapIconSheet_Protanopia | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `EliminatorMapIconSheet_Protanopia_atlas_4x4.png` | EliminatorMapIconSheet_Protanopia | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `EliminatorMapIconSheet_Protanopia_atlas_4x2.png` | EliminatorMapIconSheet_Protanopia | `atlas_4x2` (8 x 8) | 2048x1024 | hires |
| `EliminatorMapIconSheet_Tritanopia_atlas_1x1.png` | EliminatorMapIconSheet_Tritanopia | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `EliminatorMapIconSheet_Tritanopia_atlas_2x2.png` | EliminatorMapIconSheet_Tritanopia | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `EliminatorMapIconSheet_Tritanopia_atlas_4x4.png` | EliminatorMapIconSheet_Tritanopia | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `EliminatorMapIconSheet_Tritanopia_atlas_4x2.png` | EliminatorMapIconSheet_Tritanopia | `atlas_4x2` (8 x 8) | 2048x1024 | hires |
| `ForteMapIconSheet_atlas_1x1.png` | ForteMapIconSheet | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `ForteMapIconSheet_atlas_2x2.png` | ForteMapIconSheet | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `ForteMapIconSheet_atlas_4x4.png` | ForteMapIconSheet | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `ForteMapIconSheet_atlas_4x2.png` | ForteMapIconSheet | `atlas_4x2` (8 x 8) | 2048x1024 | hires |
| `ForteMapIconSheet_Deuteranopia_atlas_1x1.png` | ForteMapIconSheet_Deuteranopia | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `ForteMapIconSheet_Deuteranopia_atlas_2x2.png` | ForteMapIconSheet_Deuteranopia | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `ForteMapIconSheet_Deuteranopia_atlas_4x4.png` | ForteMapIconSheet_Deuteranopia | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `ForteMapIconSheet_Deuteranopia_atlas_4x2.png` | ForteMapIconSheet_Deuteranopia | `atlas_4x2` (8 x 8) | 2048x1024 | hires |
| `ForteMapIconSheet_Protanopia_atlas_1x1.png` | ForteMapIconSheet_Protanopia | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `ForteMapIconSheet_Protanopia_atlas_2x2.png` | ForteMapIconSheet_Protanopia | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `ForteMapIconSheet_Protanopia_atlas_4x4.png` | ForteMapIconSheet_Protanopia | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `ForteMapIconSheet_Protanopia_atlas_4x2.png` | ForteMapIconSheet_Protanopia | `atlas_4x2` (8 x 8) | 2048x1024 | hires |
| `ForteMapIconSheet_Tritanopia_atlas_1x1.png` | ForteMapIconSheet_Tritanopia | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `ForteMapIconSheet_Tritanopia_atlas_2x2.png` | ForteMapIconSheet_Tritanopia | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `ForteMapIconSheet_Tritanopia_atlas_4x4.png` | ForteMapIconSheet_Tritanopia | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `ForteMapIconSheet_Tritanopia_atlas_4x2.png` | ForteMapIconSheet_Tritanopia | `atlas_4x2` (8 x 8) | 2048x1024 | hires |
| `HideSeekMapIconSheet_atlas_1x1.png` | HideSeekMapIconSheet | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `HideSeekMapIconSheet_atlas_2x2.png` | HideSeekMapIconSheet | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `HideSeekMapIconSheet_atlas_4x4.png` | HideSeekMapIconSheet | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `HideSeekMapIconSheet_Deuteranopia_atlas_1x1.png` | HideSeekMapIconSheet_Deuteranopia | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `HideSeekMapIconSheet_Deuteranopia_atlas_2x2.png` | HideSeekMapIconSheet_Deuteranopia | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `HideSeekMapIconSheet_Deuteranopia_atlas_4x4.png` | HideSeekMapIconSheet_Deuteranopia | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `HideSeekMapIconSheet_Protanopia_atlas_1x1.png` | HideSeekMapIconSheet_Protanopia | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `HideSeekMapIconSheet_Protanopia_atlas_2x2.png` | HideSeekMapIconSheet_Protanopia | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `HideSeekMapIconSheet_Protanopia_atlas_4x4.png` | HideSeekMapIconSheet_Protanopia | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `HideSeekMapIconSheet_Tritanopia_atlas_1x1.png` | HideSeekMapIconSheet_Tritanopia | `atlas_1x1` (32 x 16) | 4096x2048 | hires |
| `HideSeekMapIconSheet_Tritanopia_atlas_2x2.png` | HideSeekMapIconSheet_Tritanopia | `atlas_2x2` (16 x 8) | 2048x1024 | hires |
| `HideSeekMapIconSheet_Tritanopia_atlas_4x4.png` | HideSeekMapIconSheet_Tritanopia | `atlas_4x4` (8 x 4) | 2048x1024 | hires |
| `MiniMapVehicleSheet_minimap_vehicle_atlas_4x4.png` | MiniMapVehicleSheet | `minimap_vehicle_atlas_4x4` (4 x 5) | 1024x1280 | hires |
| `private_adventure_radius_inline.png` | private_adventure_radius | `inline` (1 x 1) | 1388x1388 | hires |

### 1.2 Zip sheet files

One row per low-res zip under `media/UI/Textures/` (the `hires/` zips hold the same entries at double size and are
not drawn separately). "Stock XAML refs" counts entries named literally by at least one stock XAML/XML file outside
`MapProfiles/`; "Map XML refs" counts entries named by a map profile (`filepath=`, `value=` or a map tile set).

| Zip (`media/UI/Textures/...`) | Entries | Pages | Formats | Stock XAML refs | Map XML refs | Entries our mods override (loose) |
|---|---|---|---|---|---|---|
| `Anthem.zip` | 1555 | `zip_Anthem_p01` .. `p17` | BC7 1484, RGBA8 36, R8(20) 24, R8(19) 11 | 495 | 0 | 30 |
| `Localized.zip` | 24 | `zip_Localized_p01` | BC7 24 | 0 | 0 | 0 |
| `OfflineThumbnails.zip` | 154 | `zip_OfflineThumbnails_p01` .. `p02` | WebP 154 | 0 | 0 | 0 |
| `data_bound/Aftermarket_Logos.zip` | 351 | `zip_data_bound__Aftermarket_Logos_p01` .. `p04` | BC7 351 | 0 | 0 | 0 |
| `data_bound/Anthem.zip` | 486 | `zip_data_bound__Anthem_p01` .. `p06` | BC7 486 | 52 | 0 | 0 |
| `data_bound/BackgroundMasks.zip` | 1 | `zip_data_bound__BackgroundMasks_p01` | RGBA8 1 | 1 | 0 | 0 |
| `data_bound/Badges.zip` | 200 | `zip_data_bound__Badges_p01` .. `p03` | BC7 200 | 2 | 0 | 0 |
| `data_bound/CarCollection.zip` | 5 | `zip_data_bound__CarCollection_p01` | BC7 5 | 0 | 0 | 0 |
| `data_bound/CarPassUpsell.zip` | 2 | `zip_data_bound__CarPassUpsell_p01` | BC7 2 | 0 | 0 | 0 |
| `data_bound/CharacterCustomisation.zip` | 1584 | `zip_data_bound__CharacterCustomisation_p01` .. `p17` | BC7 1584 | 7 | 0 | 0 |
| `data_bound/Checkbox.zip` | 5 | `zip_data_bound__Checkbox_p01` | BC7 5 | 5 | 0 | 0 |
| `data_bound/CollectionCampaign.zip` | 932 | `zip_data_bound__CollectionCampaign_p01` .. `p10` | BC7 932 | 100 | 0 | 0 |
| `data_bound/CommunityGiftEvents.zip` | 7 | `zip_data_bound__CommunityGiftEvents_p01` | BC7 7 | 3 | 0 | 0 |
| `data_bound/ControllerIcons.zip` | 66 | `zip_data_bound__ControllerIcons_p01` | RGBA8 33, BC7 33 | 66 | 0 | 0 |
| `data_bound/CreativeHub.zip` | 15 | `zip_data_bound__CreativeHub_p01` | BC7 15 | 15 | 0 | 0 |
| `data_bound/Creator_Level.zip` | 11 | `zip_data_bound__Creator_Level_p01` | BC7 11 | 7 | 0 | 0 |
| `data_bound/Currency.zip` | 16 | `zip_data_bound__Currency_p01` | BC7 16 | 16 | 0 | 0 |
| `data_bound/DestinationMenu.zip` | 2 | `zip_data_bound__DestinationMenu_p01` | BC7 2 | 2 | 0 | 0 |
| `data_bound/Drivetrain_Icons.zip` | 11 | `zip_data_bound__Drivetrain_Icons_p01` | BC7 11 | 1 | 0 | 0 |
| `data_bound/Eliminator.zip` | 146 | `zip_data_bound__Eliminator_p01` .. `p02` | BC7 146 | 77 | 38 | 0 |
| `data_bound/Estate.zip` | 9 | `zip_data_bound__Estate_p01` | BC7 9 | 5 | 1 | 0 |
| `data_bound/EventIcons.zip` | 24 | `zip_data_bound__EventIcons_p01` | BC7 24 | 19 | 0 | 0 |
| `data_bound/EventInfoKeyArt.zip` | 4 | `zip_data_bound__EventInfoKeyArt_p01` | BC7 4 | 4 | 0 | 0 |
| `data_bound/EventLab.zip` | 2 | `zip_data_bound__EventLab_p01` | BC7 2 | 2 | 0 | 0 |
| `data_bound/Event_Blueprint.zip` | 688 | `zip_data_bound__Event_Blueprint_p01` .. `p08` | BC7 688 | 125 | 0 | 0 |
| `data_bound/FestivalPass.zip` | 811 | `zip_data_bound__FestivalPass_p01` .. `p09` | BC7 811 | 111 | 0 | 0 |
| `data_bound/Forza_Events.zip` | 114 | `zip_data_bound__Forza_Events_p01` .. `p02` | BC7 114 | 100 | 0 | 0 |
| `data_bound/Forzathon_WeeklyImages.zip` | 1 | `zip_data_bound__Forzathon_WeeklyImages_p01` | BC7 1 | 0 | 0 | 0 |
| `data_bound/Garage.zip` | 6 | `zip_data_bound__Garage_p01` | BC7 6 | 2 | 0 | 0 |
| `data_bound/Generated.zip` | 9 | `zip_data_bound__Generated_p01` | RGBA8 9 | 9 | 0 | 0 |
| `data_bound/HDRImages.zip` | 1 | `zip_data_bound__HDRImages_p01` | code7 1 | 1 | 0 | 0 |
| `data_bound/HUD.zip` | 38 | `zip_data_bound__HUD_p01` | BC7 38 | 27 | 0 | 0 |
| `data_bound/HallOfFame.zip` | 1 | `zip_data_bound__HallOfFame_p01` | BC7 1 | 1 | 0 | 0 |
| `data_bound/Hide_Seek.zip` | 72 | `zip_data_bound__Hide_Seek_p01` | BC7 72 | 23 | 0 | 0 |
| `data_bound/Horizon_Map.zip` | 1017 | `zip_data_bound__Horizon_Map_p01` .. `p11` | BC7 1017 | 68 | 314 | 472 |
| `data_bound/InWorldLeaderboard.zip` | 9 | `zip_data_bound__InWorldLeaderboard_p01` | BC7 9 | 9 | 0 | 0 |
| `data_bound/InfluenceThreads.zip` | 1 | `zip_data_bound__InfluenceThreads_p01` | BC7 1 | 1 | 0 | 0 |
| `data_bound/KeyboardIcons.zip` | 11 | `zip_data_bound__KeyboardIcons_p01` | BC7 11 | 10 | 0 | 0 |
| `data_bound/Labyrinth.zip` | 18 | `zip_data_bound__Labyrinth_p01` | BC7 18 | 3 | 0 | 0 |
| `data_bound/LaunchChunk.zip` | 1 | `zip_data_bound__LaunchChunk_p01` | BC7 1 | 0 | 0 | 0 |
| `data_bound/LiveryMaterials.zip` | 69 | `zip_data_bound__LiveryMaterials_p01` | RGBA8 69 | 0 | 0 | 0 |
| `data_bound/LoadSaveRouteKeyArt.zip` | 3 | `zip_data_bound__LoadSaveRouteKeyArt_p01` | BC7 3 | 3 | 0 | 0 |
| `data_bound/Map_Brio_Autumn.zip` | 85 | `zip_data_bound__Map_Brio_Autumn_p01` | BC1 85 | 0 | 85 | 0 |
| `data_bound/Map_Brio_Spring.zip` | 85 | `zip_data_bound__Map_Brio_Spring_p01` | BC1 85 | 0 | 85 | 0 |
| `data_bound/Map_Brio_Summer.zip` | 85 | `zip_data_bound__Map_Brio_Summer_p01` | BC1 85 | 0 | 85 | 0 |
| `data_bound/Map_Brio_Winter.zip` | 85 | `zip_data_bound__Map_Brio_Winter_p01` | BC1 85 | 0 | 85 | 0 |
| `data_bound/MessageCenter.zip` | 4 | `zip_data_bound__MessageCenter_p01` | BC7 4 | 4 | 0 | 0 |
| `data_bound/OnlineAdventurePreview.zip` | 23 | `zip_data_bound__OnlineAdventurePreview_p01` | BC7 23 | 23 | 0 | 0 |
| `data_bound/OptionsPreview.zip` | 152 | `zip_data_bound__OptionsPreview_p01` .. `p02` | BC7 152 | 0 | 0 | 0 |
| `data_bound/OptionsPreviews.zip` | 324 | `zip_data_bound__OptionsPreviews_p01` .. `p04` | BC1 324 | 0 | 0 | 0 |
| `data_bound/PauseMenu_Icons.zip` | 1 | `zip_data_bound__PauseMenu_Icons_p01` | BC7 1 | 1 | 0 | 0 |
| `data_bound/PauseMenu_Images.zip` | 50 | `zip_data_bound__PauseMenu_Images_p01` | BC7 50 | 37 | 0 | 0 |
| `data_bound/PlayerBar.zip` | 8 | `zip_data_bound__PlayerBar_p01` | BC7 8 | 2 | 0 | 0 |
| `data_bound/PlaylistVoting.zip` | 3 | `zip_data_bound__PlaylistVoting_p01` | BC7 3 | 3 | 0 | 0 |
| `data_bound/PostRace.zip` | 21 | `zip_data_bound__PostRace_p01` | BC7 21 | 13 | 0 | 0 |
| `data_bound/PrestigeLevels.zip` | 1 | `zip_data_bound__PrestigeLevels_p01` | BC7 1 | 1 | 0 | 0 |
| `data_bound/Promo.zip` | 20 | `zip_data_bound__Promo_p01` | BC7 20 | 9 | 0 | 0 |
| `data_bound/PropPlacement.zip` | 3271 | `zip_data_bound__PropPlacement_p01` .. `p35` | BC7 3271 | 18 | 0 | 0 |
| `data_bound/RaceType.zip` | 13 | `zip_data_bound__RaceType_p01` | BC7 13 | 0 | 0 | 0 |
| `data_bound/Rare_Car_Dealership.zip` | 29 | `zip_data_bound__Rare_Car_Dealership_p01` | BC7 29 | 13 | 1 | 0 |
| `data_bound/Replay_Icons.zip` | 6 | `zip_data_bound__Replay_Icons_p01` | BC7 6 | 6 | 0 | 0 |
| `data_bound/Reward.zip` | 12 | `zip_data_bound__Reward_p01` | BC7 12 | 6 | 0 | 0 |
| `data_bound/Rivals.zip` | 4 | `zip_data_bound__Rivals_p01` | BC7 4 | 3 | 0 | 0 |
| `data_bound/SeeItDriveIt.zip` | 19 | `zip_data_bound__SeeItDriveIt_p01` | BC7 19 | 8 | 0 | 0 |
| `data_bound/SellSheet.zip` | 4 | `zip_data_bound__SellSheet_p01` | BC7 4 | 0 | 0 | 0 |
| `data_bound/Series0.zip` | 29 | `zip_data_bound__Series0_p01` | BC7 29 | 0 | 0 | 0 |
| `data_bound/Series1.zip` | 242 | `zip_data_bound__Series1_p01` .. `p03` | BC7 242 | 0 | 0 | 0 |
| `data_bound/Series2.zip` | 86 | `zip_data_bound__Series2_p01` | BC7 86 | 0 | 0 | 0 |
| `data_bound/Series3.zip` | 87 | `zip_data_bound__Series3_p01` | BC7 87 | 0 | 0 | 0 |
| `data_bound/Series4.zip` | 85 | `zip_data_bound__Series4_p01` | BC7 85 | 0 | 0 | 0 |
| `data_bound/Series5.zip` | 86 | `zip_data_bound__Series5_p01` | BC7 86 | 0 | 0 | 0 |
| `data_bound/Series6.zip` | 90 | `zip_data_bound__Series6_p01` | BC7 90 | 0 | 0 | 0 |
| `data_bound/Series7.zip` | 103 | `zip_data_bound__Series7_p01` .. `p02` | BC7 103 | 0 | 0 | 0 |
| `data_bound/SeriesRewards.zip` | 23 | `zip_data_bound__SeriesRewards_p01` | BC7 23 | 16 | 0 | 0 |
| `data_bound/Spatial.zip` | 230 | `zip_data_bound__Spatial_p01` .. `p03` | BC7 230 | 2 | 0 | 0 |
| `data_bound/Speedo_Analogue.zip` | 90 | `zip_data_bound__Speedo_Analogue_p01` | BC7 90 | 87 | 0 | 0 |
| `data_bound/Speedo_Digital.zip` | 72 | `zip_data_bound__Speedo_Digital_p01` | BC7 72 | 62 | 0 | 0 |
| `data_bound/Speedo_Electric.zip` | 78 | `zip_data_bound__Speedo_Electric_p01` | BC7 78 | 78 | 0 | 0 |
| `data_bound/Spinner.zip` | 1 | `zip_data_bound__Spinner_p01` | BC7 1 | 1 | 0 | 0 |
| `data_bound/Telemetry.zip` | 19 | `zip_data_bound__Telemetry_p01` | BC7 19 | 19 | 0 | 0 |
| `data_bound/The_Island.zip` | 2 | `zip_data_bound__The_Island_p01` | BC7 2 | 0 | 0 | 0 |
| `data_bound/UI_Symbols.zip` | 40 | `zip_data_bound__UI_Symbols_p01` | BC7 40 | 31 | 0 | 0 |
| `data_bound/UltimateAddOn.zip` | 2 | `zip_data_bound__UltimateAddOn_p01` | BC7 2 | 0 | 0 | 0 |
| `data_bound/Upgrade_Class.zip` | 17 | `zip_data_bound__Upgrade_Class_p01` | BC7 17 | 0 | 0 | 0 |
| `data_bound/Upgrade_Parts.zip` | 902 | `zip_data_bound__Upgrade_Parts_p01` .. `p10` | BC7 902 | 0 | 0 | 0 |
| `data_bound/VideoTiles.zip` | 4 | `zip_data_bound__VideoTiles_p01` | BC7 4 | 0 | 0 | 0 |
| `data_bound/WeatherTypes.zip` | 14 | `zip_data_bound__WeatherTypes_p01` | BC7 14 | 0 | 0 | 0 |
| `data_bound/WheelIcons.zip` | 34 | `zip_data_bound__WheelIcons_p01` | BC7 34 | 2 | 0 | 0 |

## 2. Formats and decoding

### 2.1 What is in the UI texture zips

Header census of every entry of the 165 zips under `media/UI/Textures/` (88 low-res, 77 under `hires/`; no loose
files), reading the swatchbin header fields named in `packaging.md` / `tools/fh6check/textures.py` (format = u32 at
0x74). Every swatchbin here has one slice and one mip level; the kind byte at 0x5B is 6 for 28,647 entries and 4 for
30.

| Format (u32 @0x74) | Low-res entries | Hires entries | Decoded here |
|---|---|---|---|
| BC7 (16 B per 4x4 block) | 14121 | 13273 | yes, all eight BC7 modes |
| BC1 (8 B per 4x4 block) | 664 | 324 | yes |
| RGBA8 (4 B/px, R,G,B,A) | 148 | 75 | yes |
| WebP (not a swatchbin) | 154 | 0 | yes, through ffmpeg |
| code 20, 1 B/px | 24 | 24 | shown as grey (one channel) |
| code 19, 1 B/px | 11 | 11 | shown as grey (one channel) |
| code 7, 16 B per 4x4 block | 1 | 1 | **no** (left magenta on the sheet) |
| total | 15123 | 13708 | |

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

| Sheet | Low-res | Hires | Format | Colour-blind variants decoded |
|---|---|---|---|---|
| `ForteMapIconSheet` | 1024x512 | 2048x1024 | BC7 | Deuteranopia, Protanopia, Tritanopia |
| `EliminatorMapIconSheet` | 1024x512 | 2048x1024 | BC7 | Deuteranopia, Protanopia, Tritanopia |
| `HideSeekMapIconSheet` | 1024x512 | 2048x1024 | BC7 | Deuteranopia, Protanopia, Tritanopia |
| `MiniMapVehicleSheet` | 512x640 | 1024x1280 | BC7 | - |
| `private_adventure_radius` | 694x694 | 1388x1388 | BC7 | - |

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

| Grid | Cell | Pixels x / y (low-res) | Position name(s) | Drawn by (file, symbolizer line, group) | Decoded content | Looks like |
|---|---|---|---|---|---|---|
| `atlas_4x4` | (0,0) | 0-127 / 0-127 | `pos_prstunt_speedcamera` | MapIncludeMainAmbientGameplay.xml L510 `speedtrap` | mean 192,118,118, cover 0.26 | speed camera sign: white disc, red ring, camera glyph |
| `atlas_4x4` | (1,0) | 128-255 / 0-127 | `pos_prstunt_dangersign` | MapIncludeMainAmbientGameplay.xml L456 `dangersign` | mean 227,120,120, cover 0.19 | danger sign: white triangle, red edge, "!" |
| `atlas_4x4` | (2,0) | 256-383 / 0-127 | `pos_prstunt_driftzone` | MapIncludeMainAmbientGameplay.xml L746 `driftzone` | mean 197,112,112, cover 0.25 | drift zone: white diamond, red edge, drifting car |
| `atlas_4x4` | (3,0) | 384-511 / 0-127 | `pos_prstunt_speedzone` | MapIncludeMainAmbientGameplay.xml L564 `speedzone` | mean 199,123,123, cover 0.26 | speed zone: red octagon, camera glyph |
| `atlas_4x4` | (4,0) | 512-639 / 0-127 | `pos_local_player_drone` | MapIncludeHudVehicles.xml L372 `copter`; MapIncludeHudVehicles.xml L413 `vehicle_player_remote_plain`; MapIncludeMainVehicles.xml L174 `copter`; MapIncludeMainVehicles.xml L299 `vehicle_player_remote`; +1 more | mean 122,122,122, cover 0.11 | drone: white quad-rotor glyph, black outline |
| `atlas_4x4` | (5,0) | 640-767 / 0-127 | `pos_local_player` | MapIncludeHudVehicles.xml L273 `vehicle_player_local_plain`; MapIncludeMainVehicles.xml L148 `vehicle_player_local`; MapProfileMapIsolated.xml L61 `circuit_routes`; MapProfilePreRace.xml L52 `circuit_routes`; +1 more | mean 135,135,135, cover 0.11 | white arrow with black outline and grey right half (your car) |
| `atlas_4x4` | (0,1) | 0-127 / 128-255 | `pos_prstunt_trailblazer_start` | MapIncludeMainAmbientGameplay.xml L800 `trailblazer_start` | mean 201,123,123, cover 0.30 | trailblazer start: red-framed white square, map pin |
| `atlas_4x4` | (1,1) | 128-255 / 128-255 | `pos_prstunt_trailblazer_end` | MapIncludeMainAmbientGameplay.xml L854 `trailblazer_end` | mean 209,131,131, cover 0.30 | trailblazer end: red-framed white square, chequered flag |
| `atlas_4x4` | (2,1) | 256-383 / 128-255 | `pos_tanky_collectible` | MapIncludeMainRewardBoards.xml L68 `tanky` | **empty** |  |
| `atlas_4x4` | (3,1) | 384-511 / 128-255 | `pos_cursor` | MapIncludeMainCommon.xml L95 `cursor` | mean 145,145,145, cover 0.18 | white ring with four ticks, black edge |
| `atlas_4x4` | (5,1) | 640-767 / 128-255 | `pos_beautyspot_notfound`, `pos_remote_eliminator_h2h_opponent` | MapIncludeHudVehicles.xml L413 `vehicle_player_remote_plain`; MapIncludeMainAmbientGameplay.xml L1047 `beauty_spot_discovered` | **empty** |  |
| `atlas_4x4` | (6,1) | 768-895 / 128-255 | `pos_beautyspot_found`, `pos_remote_hide_seek_target` | MapIncludeHUDAnchoredItems.xml L121 `hide_seek_target_destination`; MapIncludeMainAmbientGameplay.xml L1069 `beauty_spot_activated` | mean 171,150,66, cover 0.06 | small gold disc with a black tick (top of the cell only) |
| `atlas_4x4` | (0,2) | 0-127 / 256-383 | `pos_generic_shadow` | MapIncludeMainGenericTags.xml L235 `above_arrow_shadow`; MapIncludeMainGenericTags.xml L241 `above_arrow_shadow`; MapIncludeMainGenericTags.xml L286 `-`; MapIncludeMainGenericTags.xml L294 `-`; +4 more | mean 0,0,0, cover 0.17 | soft black blurred blob (shadow) |
| `atlas_4x4` | (1,2) | 128-255 / 256-383 | `pos_story_background` | MapIncludeMainBucketList.xml L286 `horizon_story_bg` | mean 238,176,0, cover 0.42 | yellow rounded tab with darker rim |
| `atlas_4x4` | (2,2) | 256-383 / 256-383 | `pos_raceevent_gold_background`, `pos_tanky_collected` | MapIncludeMainCampaign.xml L742 `-`; MapIncludeMainRewardBoards.xml L68 `tanky` | mean 231,192,72, cover 0.48 | metallic gold disc |
| `atlas_4x4` | (3,2) | 384-511 / 256-383 | `pos_radar_ping` | MapIncludeMainAmbientGameplay.xml L1228 `stunt_party_common`; MapIncludeMainAmbientGameplay.xml L1357 `horizon_chase_common`; MapIncludeMainAmbientGameplay.xml L415 `-`; MapIncludeMainAmbientGameplay.xml L860 `trailblazer_end`; +3 more | mean 129,129,129, cover 0.00 | faint grey ring |
| `atlas_4x4` | (4,2) | 512-639 / 256-383 | `pos_raceevent_touge_default` | MapIncludeMainCampaign.xml L730 `-` | mean 55,159,155, cover 0.37 | touge: teal disc, two drifting cars |
| `atlas_4x4` | (5,2) | 640-767 / 256-383 | `pos_flash` | MapIncludeHudVehicles.xml L438 `vehicle_player_remote_plain` | mean 160,160,160, cover 0.03 | soft white glow |
| `atlas_4x4` | (0,3) | 0-127 / 384-511 | `pos_raceevent_crosscountry_p2p_default` | MapIncludeMainCampaign.xml L640 `-` | mean 97,158,63, cover 0.37 | green disc, tree and road (cross country sprint) |
| `atlas_4x4` | (1,3) | 128-255 / 384-511 | `pos_raceevent_crosscountry_circuit_default` | MapIncludeMainCampaign.xml L650 `-` | mean 96,158,62, cover 0.37 | green disc, tree and loop (cross country circuit) |
| `atlas_4x4` | (2,3) | 256-383 / 384-511 | `pos_raceevent_asphalt_p2p_default` | MapIncludeMainCampaign.xml L660 `-` | mean 42,133,174, cover 0.37 | blue disc, chequered flag and road (road sprint) |
| `atlas_4x4` | (3,3) | 384-511 / 384-511 | `pos_raceevent_asphalt_circuit_default` | MapIncludeMainCampaign.xml L670 `-` | mean 42,133,174, cover 0.37 | blue disc, chequered flag and loop (road circuit) |
| `atlas_4x4` | (4,3) | 512-639 / 384-511 | `pos_raceevent_mixedsurface_p2p_default` | MapIncludeMainCampaign.xml L680 `-` | mean 181,84,49, cover 0.37 | orange disc, kite and road (dirt sprint) |
| `atlas_4x4` | (5,3) | 640-767 / 384-511 | `pos_raceevent_mixedsurface_circuit_default` | MapIncludeMainCampaign.xml L690 `-` | mean 181,84,49, cover 0.37 | orange disc, kite and loop (dirt circuit) |
| `atlas_4x4` | (6,3) | 768-895 / 384-511 | `pos_raceevent_dragracing_default` | MapIncludeMainCampaign.xml L700 `-` | mean 173,67,119, cover 0.37 | magenta disc, two cars side by side (drag) |
| `atlas_4x4` | (7,3) | 896-1023 / 384-511 | `pos_raceevent_streetracing_default` | MapIncludeMainCampaign.xml L710 `-` | mean 144,62,143, cover 0.37 | purple disc, two cars (street race) |
| `atlas_4x2` | (6,0) | 768-895 / 0-63 | `pos_tick_laurel` | MapIncludeMainGenericTags.xml L496 `golden_completion_tick_laurel` | mean 154,135,58, cover 0.27 | gold laurel wreath around a trophy disc |
| `atlas_4x2` | (6,1) | 768-895 / 64-127 | `pos_stars_laurel` | MapIncludeMainGenericTags.xml L566 `stars_laurel` | mean 138,119,50, cover 0.15 | three gold stars |
| `atlas_4x2` | (6,2) | 768-895 / 128-191 | `pos_tick_gold` | MapIncludeMainGenericTags.xml L538 `golden_completion_tick` | mean 171,150,66, cover 0.12 | gold disc with black tick |
| `atlas_2x2` | (4,0) | 256-319 / 0-63 | `pos_local_player_drone` | MapIncludeHudVehicles.xml L413 `vehicle_player_remote_plain`; MapIncludeMainVehicles.xml L299 `vehicle_player_remote`; MapIncludeMainVehicles.xml L356 `vehicle_player_out_of_universe` (switch pairing only) | mean 192,107,107, cover 0.25 | top-left quarter of the drift-zone sign (artefact of the switch pairing) |
| `atlas_2x2` | (15,0) | 960-1023 / 0-63 | `pos_drivatar` | MapIncludeHudVehicles.xml L384 `vehicle_festival_ai_local`; MapIncludeMainVehicles.xml L249 `vehicle_festival_ai_local`; MapIncludeMainVehicles.xml L299 `vehicle_player_remote`; MapIncludeMainVehicles.xml L356 `vehicle_player_out_of_universe` | mean 151,151,151, cover 0.30 | white disc with black ring and a dark stylised glyph |
| `atlas_2x2` | (5,1) | 320-383 / 64-127 | `pos_remote_eliminator_h2h_opponent` | MapIncludeHudVehicles.xml L413 `vehicle_player_remote_plain` (switch pairing only) | mean 200,116,116, cover 0.24 | lower-right quarter of the drift-zone sign (artefact of the switch pairing) |
| `atlas_2x2` | (14,1) | 896-959 / 64-127 | `pos_clock_face` | MapIncludeMainAmbientGameplay.xml L1019 `ambient_gameplay_dangersign_season_clock`; MapIncludeMainAmbientGameplay.xml L983 `ambient_gameplay_season_clock`; MapIncludeMainBucketList.xml L255 `bucket_list_season_clock`; MapIncludeMainCampaign.xml L1397 `sunrise_campaign_event_season_clock`; +1 more | mean 170,89,0, cover 0.30 | red stopwatch face with yellow rim |
| `atlas_2x2` | (15,1) | 960-1023 / 64-127 | `pos_clock_hand` | MapIncludeMainAmbientGameplay.xml L1025 `ambient_gameplay_dangersign_season_clock`; MapIncludeMainAmbientGameplay.xml L989 `ambient_gameplay_season_clock`; MapIncludeMainBucketList.xml L261 `bucket_list_season_clock`; MapIncludeMainCampaign.xml L1415 `sunrise_campaign_event_season_clock`; +1 more | mean 218,207,1, cover 0.01 | small yellow clock hand |
| `atlas_2x2` | (8,2) | 512-575 / 128-191 | `pos_fasttravelboard_notfound` | MapIncludeMainRewardBoards.xml L45 `reward_board` | **empty** |  |
| `atlas_2x2` | (9,2) | 576-639 / 128-191 | `pos_fasttravelboard_found` | MapIncludeMainRewardBoards.xml L45 `reward_board` | **empty** |  |
| `atlas_2x2` | (15,2) | 960-1023 / 128-191 | `pos_remote_hide_seek_pinged_hider`, `pos_remote_player_friend` | MapIncludeHUDAnchoredItems.xml L97 `vehicle_player_remote_hide_seek_ping`; MapIncludeHudVehicles.xml L413 `vehicle_player_remote_plain`; MapIncludeHudVehicles.xml L488 `vehicle_player_remote_hide_seek_ping`; MapIncludeMainVehicles.xml L278 `vehicle_player_remote_hide_seek_ping`; +2 more | mean 87,148,155, cover 0.30 | cyan disc, white ring, person glyph |
| `atlas_2x2` | (8,3) | 512-575 / 192-255 | `pos_influenceboard_notfound` | MapIncludeMainRewardBoards.xml L45 `reward_board` | mean 93,73,172, cover 0.16 | purple "H" tag |
| `atlas_2x2` | (9,3) | 576-639 / 192-255 | `pos_influenceboard_found` | MapIncludeMainRewardBoards.xml L45 `reward_board` | mean 116,116,116, cover 0.16 | grey "H" tag |
| `atlas_2x2` | (14,3) | 896-959 / 192-255 | `pos_remote_player_convoy` | MapIncludeHudVehicles.xml L413 `vehicle_player_remote_plain`; MapIncludeMainCommon.xml L133 `track_expedition`; MapIncludeMainVehicles.xml L299 `vehicle_player_remote`; MapIncludeMainVehicles.xml L356 `vehicle_player_out_of_universe`; +6 more | mean 159,183,68, cover 0.30 | lime disc in a white ring |
| `atlas_2x2` | (15,3) | 960-1023 / 192-255 | `pos_remote_hide_seek_seeker_broken`, `pos_remote_player_friendandconvoy`, `pos_remote_player_link_skill_awesome_eliminator`, `pos_remote_player_link_skill_base_eliminator`, `pos_remote_player_link_skill_great_eliminator`, `pos_remote_player_link_skill_ultimate_eliminator` | MapIncludeHudVehicles.xml L413 `vehicle_player_remote_plain`; MapIncludeHudVehicles.xml L425 `vehicle_player_remote_plain`; MapIncludeMainVehicles.xml L299 `vehicle_player_remote`; MapIncludeMainVehicles.xml L356 `vehicle_player_out_of_universe` | mean 138,156,68, cover 0.30 | lime disc, white ring, person glyph |
| `atlas_2x2` | (12,4) | 768-831 / 256-319 | `pos_remote_player_link_skill_awesome`, `pos_remote_player_link_skill_base`, `pos_remote_player_link_skill_great`, `pos_remote_player_link_skill_ultimate` | MapIncludeHudVehicles.xml L425 `vehicle_player_remote_plain`; MapIncludeMainVehicles.xml L299 `vehicle_player_remote`; MapIncludeMainVehicles.xml L356 `vehicle_player_out_of_universe` | mean 65,82,0, cover 0.31 | dark disc with lime ring and lime star |
| `atlas_2x2` | (14,4) | 896-959 / 256-319 | `pos_hotspot` | MapIncludeMainCommon.xml L143 `track_expedition`; MapIncludeMainCommon.xml L84 `hotspot`; MapIncludeRoutes.xml L104 `group_route`; MapIncludeRoutes.xml L135 `stunt_party_route`; +5 more | mean 240,240,240, cover 0.14 | white target (ring and dot) |
| `atlas_2x2` | (15,4) | 960-1023 / 256-319 | `pos_remote_hide_seek_seeker`, `pos_remote_player_default` | MapIncludeHudVehicles.xml L413 `vehicle_player_remote_plain`; MapIncludeHudVehicles.xml L425 `vehicle_player_remote_plain`; MapIncludeHudVehicles.xml L563 `vehicle_showcase_player`; MapIncludeMainVehicles.xml L299 `vehicle_player_remote`; +1 more | mean 128,128,128, cover 0.30 | white ring, grey centre |
| `atlas_2x2` | (14,5) | 896-959 / 320-383 | `pos_road_highlight_caps` | MapIncludeMainAmbientGameplay.xml L247 `ambient_challenge_road_highlight`; MapIncludeMainAmbientGameplay.xml L259 `ambient_challenge_road_highlight` | mean 247,247,247, cover 0.20 | white horizontal bar |
| `atlas_2x2` | (15,5) | 960-1023 / 320-383 | `pos_remote_eliminator_h2h` | MapIncludeHudVehicles.xml L413 `vehicle_player_remote_plain` (switch pairing only) | **empty** |  |
| `atlas_1x1` | (28,0) | 896-927 / 0-31 | `pos_star_grey` | MapIncludeMainGenericTags.xml L328 `challenge_star_middle`; MapIncludeMainGenericTags.xml L384 `challenge_star_left`; MapIncludeMainGenericTags.xml L440 `challenge_star_right` | mean 78,64,26, cover 0.41 | dark (grey) star |
| `atlas_1x1` | (29,0) | 928-959 / 0-31 | `pos_star_gold` | MapIncludeMainGenericTags.xml L328 `challenge_star_middle`; MapIncludeMainGenericTags.xml L384 `challenge_star_left`; MapIncludeMainGenericTags.xml L440 `challenge_star_right` | mean 134,115,48, cover 0.41 | gold star |
| `atlas_1x1` | (28,1) | 896-927 / 32-63 | `pos_offscreen_player_arrow` | MapIncludeHUDAnchoredItems.xml L142 `vehicle_player_out_of_universe`; MapIncludeHUDAnchoredItems.xml L3 `vehicle_player_remote`; MapIncludeHUDAnchoredItems.xml L41 `job_destination`; MapIncludeHUDAnchoredItems.xml L60 `trailblazer_end_gate`; +7 more | mean 233,233,233, cover 0.11 | white up-pointing triangle |
| `atlas_1x1` | (29,1) | 928-959 / 32-63 | `pos_location_arrow` | MapIncludeMainGenericTags.xml L180 `position_arrow`; MapIncludeMainGenericTags.xml L218 `-`; MapIncludeMainGenericTags.xml L222 `-`; MapIncludeMainGenericTags.xml L230 `-`; +1 more | mean 233,233,233, cover 0.11 | white down-pointing triangle |

Cells reached by symbolizers but empty in the Forte sheet: 4x4 (2,1) `pos_tanky_collectible`, 4x4 (5,1)
`pos_beautyspot_notfound` / `pos_remote_eliminator_h2h_opponent`, 2x2 (8,2) / (9,2) `pos_fasttravelboard_*`, 2x2
(15,5) `pos_remote_eliminator_h2h`. Anything drawn into those cells shows up wherever those positions are used.

### 3.5 Eliminator and Hide & Seek sheets

Same positions, different art; most cells are empty. A cell "not drawn" here has no in-range use by any symbolizer of
that family, per the include closure `xref_map.py` computes (e.g. no race-event disc is reached there).

| Grid | Cell | Position name(s) | Eliminator sheet | Hide & Seek sheet |
|---|---|---|---|---|
| `atlas_4x4` | (0,0) | `pos_prstunt_speedcamera` | **empty** | **empty** |
| `atlas_4x4` | (1,0) | `pos_prstunt_dangersign` | **empty** | **empty** |
| `atlas_4x4` | (2,0) | `pos_prstunt_driftzone` | **empty** | **empty** |
| `atlas_4x4` | (3,0) | `pos_prstunt_speedzone` | **empty** | **empty** |
| `atlas_4x4` | (4,0) | `pos_local_player_drone` | mean 199,236,248, cover 0.07 - white arrow, cyan right half, dark teal glow | **empty** |
| `atlas_4x4` | (5,0) | `pos_local_player` | mean 137,129,156, cover 0.12 - white arrow, lilac right half, dark purple outline | mean 141,141,141, cover 0.11 - white arrow, grey right half, black outline |
| `atlas_4x4` | (0,1) | `pos_prstunt_trailblazer_start` | **empty** | **empty** |
| `atlas_4x4` | (1,1) | `pos_prstunt_trailblazer_end` | **empty** | **empty** |
| `atlas_4x4` | (3,1) | `pos_cursor` | mean 155,147,176, cover 0.18 - white ring with four ticks, dark purple edge | mean 146,146,146, cover 0.18 - white ring with four ticks, black edge |
| `atlas_4x4` | (5,1) | `pos_beautyspot_notfound`, `pos_remote_eliminator_h2h_opponent` | mean 129,224,253, cover 0.28 - cyan target / crosshair badge | **empty** |
| `atlas_4x4` | (6,1) | `pos_beautyspot_found`, `pos_remote_hide_seek_target` | mean 52,96,165, cover 0.16 - navy disc, cyan ring, chequered flag | mean 111,69,22, cover 0.16 - orange disc, black centre, chequered flag |
| `atlas_4x4` | (0,2) | `pos_generic_shadow` | **empty** | not drawn (no in-range use in this family) |
| `atlas_4x4` | (3,2) | `pos_radar_ping` | mean 129,129,129, cover 0.00 - faint grey ring | **empty** |
| `atlas_4x4` | (5,2) | `pos_flash` | mean 160,160,160, cover 0.07 - soft white glow | mean 160,160,160, cover 0.09 - soft white glow |
| `atlas_4x2` | (6,0) | `pos_tick_laurel` | mean 253,253,253, cover 0.20 - upper half of a white teardrop pin | not drawn (no in-range use in this family) |
| `atlas_4x2` | (6,1) | `pos_stars_laurel` | mean 253,253,253, cover 0.31 - lower half of the white teardrop pin | not drawn (no in-range use in this family) |
| `atlas_4x2` | (6,2) | `pos_tick_gold` | mean 56,100,167, cover 0.16 - top of the navy flag disc | not drawn (no in-range use in this family) |
| `atlas_2x2` | (4,0) | `pos_local_player_drone` | **empty** | **empty** |
| `atlas_2x2` | (15,0) | `pos_drivatar` | **empty** | **empty** |
| `atlas_2x2` | (5,1) | `pos_remote_eliminator_h2h_opponent` | **empty** | **empty** |
| `atlas_2x2` | (14,1) | `pos_clock_face` | **empty** | **empty** |
| `atlas_2x2` | (15,1) | `pos_clock_hand` | **empty** | **empty** |
| `atlas_2x2` | (15,2) | `pos_remote_hide_seek_hider_pickup`, `pos_remote_hide_seek_pinged_hider`, `pos_remote_player_friend` | **empty** | mean 197,158,116, cover 0.63 - orange disc with white car, white ring |
| `atlas_2x2` | (14,3) | `pos_remote_player_convoy` | **empty** | **empty** |
| `atlas_2x2` | (15,3) | `pos_remote_hide_seek_seeker_broken`, `pos_remote_hide_seek_seeker_pickup`, `pos_remote_player_friendandconvoy`, `pos_remote_player_link_skill_awesome_eliminator`, `pos_remote_player_link_skill_base_eliminator`, `pos_remote_player_link_skill_great_eliminator`, `pos_remote_player_link_skill_ultimate_eliminator` | mean 67,84,1, cover 0.58 - dark disc with a lime ring and a lime arrow (partly hidden by labels on the sheet) | mean 183,112,162, cover 0.63 - magenta disc in a white ring |
| `atlas_2x2` | (12,4) | `pos_remote_player_link_skill_awesome`, `pos_remote_player_link_skill_base`, `pos_remote_player_link_skill_great`, `pos_remote_player_link_skill_ultimate` | mean 121,158,201, cover 0.42 | mean 66,83,1, cover 0.48 - dark disc with lime ring and lime star |
| `atlas_2x2` | (14,4) | `pos_hotspot` | mean 240,240,240, cover 0.14 - white target (ring and dot) | **empty** |
| `atlas_2x2` | (15,4) | `pos_remote_hide_seek_seeker`, `pos_remote_player_default` | mean 253,111,189, cover 0.56 - pink disc in a white ring | mean 164,65,133, cover 0.30 - magenta disc, white and black rings |
| `atlas_2x2` | (14,5) | `pos_road_highlight_caps` | mean 247,247,247, cover 0.20 - white horizontal bar | **empty** |
| `atlas_2x2` | (15,5) | `pos_remote_eliminator_h2h` | mean 190,96,152, cover 0.39 - magenta "no entry" disc | **empty** |
| `atlas_1x1` | (28,0) | `pos_star_grey` | **empty** | not drawn (no in-range use in this family) |
| `atlas_1x1` | (29,0) | `pos_star_gold` | **empty** | not drawn (no in-range use in this family) |
| `atlas_1x1` | (28,1) | `pos_offscreen_player_arrow` | mean 243,243,243, cover 0.15 - white up-pointing triangle | mean 244,244,244, cover 0.15 - white up-pointing triangle |
| `atlas_1x1` | (29,1) | `pos_location_arrow` | mean 242,242,242, cover 0.15 - white down-pointing triangle | not drawn (no in-range use in this family) |

### 3.6 MiniMapVehicleSheet (Playground game players and Flag Rush zones)

512 x 640 low-res, grid `minimap_vehicle_atlas_4x4` = 4 x 5 cells of 128 px. Used by the `local_player_pg*` /
`vehicle_player_remote_pg*` groups of `MapIncludeHudVehicles.xml` / `MapIncludeMainVehicles.xml` and the Flag Rush
zones of `MapIncludeHudPlaygroundGames.xml`. The switch resources `local_player_pg_foreground_icon_pos` and
`remote_player_pg_foreground_icon_pos` pick the game-mode glyph (shield, skull, plus, crown, shattered crown).

| Cell | Pixels x / y (low-res) | Position name(s) | Drawn by | Decoded content | Looks like |
|---|---|---|---|---|---|
| (0,0) | 0-127 / 0-127 | `local_player_pg_background_pos` | MapIncludeHudVehicles.xml L295 `local_player_pg` | mean 148,148,148, cover 0.16 | white disc in a black ring with a small arrow cap on top |
| (1,0) | 128-255 / 0-127 | `local_player_pg_foreground_pos` | MapIncludeHudVehicles.xml L303 `local_player_pg` | mean 250,250,250, cover 0.02 | small white dot |
| (2,0) | 256-383 / 0-127 | `local_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L326 `local_player_pg_foreground_icon` | mean 252,252,252, cover 0.12 | large white flag on a pole (diagonal) |
| (3,0) | 384-511 / 0-127 | `local_player_pg_foreground_icon_inner_pos` | MapIncludeHudVehicles.xml L335 `local_player_pg_foreground_icon` | mean 251,251,251, cover 0.07 | smaller white flag on a pole |
| (0,1) | 0-127 / 128-255 | `inline x=0 y=1`, `local_player_pg_foreground_pos`, `remote_player_pg_background_pos`, `remote_player_pg_foreground_pos` | MapIncludeHudPlaygroundGames.xml L245 `flagrush_score_zone`; MapIncludeHudPlaygroundGames.xml L254 `flagrush_score_zone`; MapIncludeHudVehicles.xml L303 `local_player_pg`; +4 more | mean 253,253,253, cover 0.09 | white disc |
| (1,1) | 128-255 / 128-255 | `inline x=1 y=1` | MapIncludeHudPlaygroundGames.xml L263 `flagrush_score_zone` | mean 237,237,237, cover 0.02 | white double ring |
| (2,1) | 256-383 / 128-255 | `inline x=2 y=1`, `remote_player_pg_foreground_icon_pos` | MapIncludeHudPlaygroundGames.xml L283 `flagrush_spawn_zone`; MapIncludeHudVehicles.xml L530 `vehicle_player_remote_pg_foreground_icon`; MapIncludeMainVehicles.xml L215 `vehicle_player_remote_pg_foreground_icon_main_map` | mean 251,251,251, cover 0.07 | white flag, upright |
| (3,1) | 384-511 / 128-255 | `inline x=3 y=1`, `remote_player_pg_foreground_icon_inner_pos` | MapIncludeHudPlaygroundGames.xml L291 `flagrush_spawn_zone`; MapIncludeHudVehicles.xml L539 `vehicle_player_remote_pg_foreground_icon`; MapIncludeMainVehicles.xml L224 `vehicle_player_remote_pg_foreground_icon_main_map` | mean 249,249,249, cover 0.04 | small white flag, upright |
| (0,2) | 0-127 / 256-383 | `local_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L326 `local_player_pg_foreground_icon` | mean 235,235,235, cover 0.02 | white shield with cross, soft shadow |
| (1,2) | 128-255 / 256-383 | `local_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L326 `local_player_pg_foreground_icon` | mean 233,233,233, cover 0.02 | white skull, soft shadow |
| (2,2) | 256-383 / 256-383 | `local_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L326 `local_player_pg_foreground_icon` | mean 229,229,229, cover 0.02 | white plus in a ring, soft shadow |
| (3,2) | 384-511 / 256-383 | `local_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L326 `local_player_pg_foreground_icon` | mean 233,233,233, cover 0.02 | white crown, soft shadow |
| (0,3) | 0-127 / 384-511 | `remote_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L530 `vehicle_player_remote_pg_foreground_icon`; MapIncludeMainVehicles.xml L215 `vehicle_player_remote_pg_foreground_icon_main_map` | mean 237,237,237, cover 0.01 | small shield with cross |
| (1,3) | 128-255 / 384-511 | `remote_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L530 `vehicle_player_remote_pg_foreground_icon`; MapIncludeMainVehicles.xml L215 `vehicle_player_remote_pg_foreground_icon_main_map` | mean 230,230,230, cover 0.01 | small skull |
| (2,3) | 256-383 / 384-511 | `remote_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L530 `vehicle_player_remote_pg_foreground_icon`; MapIncludeMainVehicles.xml L215 `vehicle_player_remote_pg_foreground_icon_main_map` | mean 217,217,217, cover 0.01 | small plus in a ring |
| (3,3) | 384-511 / 384-511 | `remote_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L530 `vehicle_player_remote_pg_foreground_icon`; MapIncludeMainVehicles.xml L215 `vehicle_player_remote_pg_foreground_icon_main_map` | mean 231,231,231, cover 0.01 | small crown |
| (0,4) | 0-127 / 512-639 | `local_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L326 `local_player_pg_foreground_icon` | mean 222,222,222, cover 0.02 | white shattered-crown glyph, soft shadow |
| (1,4) | 128-255 / 512-639 | `remote_player_pg_foreground_icon_pos` | MapIncludeHudVehicles.xml L530 `vehicle_player_remote_pg_foreground_icon`; MapIncludeMainVehicles.xml L215 `vehicle_player_remote_pg_foreground_icon_main_map` | mean 217,217,217, cover 0.01 | small shattered-crown glyph |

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

- `EliminatorMapIconSheet` `atlas_4x4` (15,0): `pos_drivatar`
- `EliminatorMapIconSheet` `atlas_4x4` (15,2): `pos_remote_hide_seek_pinged_hider`, `pos_remote_player_friend`
- `EliminatorMapIconSheet` `atlas_4x4` (14,3): `pos_remote_player_convoy`
- `EliminatorMapIconSheet` `atlas_4x4` (15,3): `pos_remote_hide_seek_seeker_broken`, `pos_remote_player_friendandconvoy`, `pos_remote_player_link_skill_awesome_eliminator`, `pos_remote_player_link_skill_base_eliminator`, `pos_remote_player_link_skill_great_eliminator`, `pos_remote_player_link_skill_ultimate_eliminator`
- `EliminatorMapIconSheet` `atlas_4x4` (12,4): `pos_remote_player_link_skill_awesome`, `pos_remote_player_link_skill_base`, `pos_remote_player_link_skill_great`, `pos_remote_player_link_skill_ultimate`
- `EliminatorMapIconSheet` `atlas_4x4` (15,4): `pos_remote_hide_seek_seeker`, `pos_remote_player_default`
- `EliminatorMapIconSheet` `atlas_4x4` (15,5): `pos_remote_eliminator_h2h`
- `ForteMapIconSheet` `atlas_4x4` (15,0): `pos_drivatar`
- `ForteMapIconSheet` `atlas_4x4` (15,2): `pos_remote_hide_seek_pinged_hider`, `pos_remote_player_friend`
- `ForteMapIconSheet` `atlas_4x4` (14,3): `pos_remote_player_convoy`
- `ForteMapIconSheet` `atlas_4x4` (15,3): `pos_remote_hide_seek_seeker_broken`, `pos_remote_player_friendandconvoy`, `pos_remote_player_link_skill_awesome_eliminator`, `pos_remote_player_link_skill_base_eliminator`, `pos_remote_player_link_skill_great_eliminator`, `pos_remote_player_link_skill_ultimate_eliminator`
- `ForteMapIconSheet` `atlas_4x4` (12,4): `pos_remote_player_link_skill_awesome`, `pos_remote_player_link_skill_base`, `pos_remote_player_link_skill_great`, `pos_remote_player_link_skill_ultimate`
- `ForteMapIconSheet` `atlas_4x4` (15,4): `pos_remote_hide_seek_seeker`, `pos_remote_player_default`
- `ForteMapIconSheet` `atlas_4x4` (15,5): `pos_remote_eliminator_h2h`
- `HideSeekMapIconSheet` `atlas_4x4` (15,0): `pos_drivatar`
- `HideSeekMapIconSheet` `atlas_4x4` (15,2): `pos_remote_hide_seek_pinged_hider`, `pos_remote_player_friend`
- `HideSeekMapIconSheet` `atlas_4x4` (14,3): `pos_remote_player_convoy`
- `HideSeekMapIconSheet` `atlas_4x4` (15,3): `pos_remote_hide_seek_seeker_broken`, `pos_remote_player_friendandconvoy`, `pos_remote_player_link_skill_awesome_eliminator`, `pos_remote_player_link_skill_base_eliminator`, `pos_remote_player_link_skill_great_eliminator`, `pos_remote_player_link_skill_ultimate_eliminator`
- `HideSeekMapIconSheet` `atlas_4x4` (12,4): `pos_remote_player_link_skill_awesome`, `pos_remote_player_link_skill_base`, `pos_remote_player_link_skill_great`, `pos_remote_player_link_skill_ultimate`
- `HideSeekMapIconSheet` `atlas_4x4` (15,4): `pos_remote_hide_seek_seeker`, `pos_remote_player_default`
- `HideSeekMapIconSheet` `atlas_4x4` (15,5): `pos_remote_eliminator_h2h`

### 3.9 Position names nothing draws

66 of the 392 `pos_*` keys defined in the stock map XML are not drawn under their own name by any symbolizer (neither as a cell nor as a
single file; two of them are switch resources a symbolizer does use, see below):

`pos_active_races`, `pos_alejandra_board_collected`, `pos_alejandra_board_collectible`, `pos_alex_board_collected`, `pos_alex_board_collectible`, `pos_collectable`, `pos_collectable_alientree`, `pos_collectable_alientree_collected`, `pos_collectable_energycell`, `pos_collectable_energycell_collected`, `pos_eventtlab_icon`, `pos_expedition_accolade_complete`, `pos_expedition_accolade_incomplete`, `pos_finale_astra`, `pos_icon_upsell_placeholder`, `pos_multiplayer_building_state_building`, `pos_multiplayer_building_state_creating_challenge`, `pos_multiplayer_building_state_route_creator`, `pos_multiplayer_building_state_test_drive`, `pos_prstunt_dangersign_dirt`, `pos_prstunt_dangersign_road`, `pos_prstunt_dangersign_street`, `pos_prstunt_driftzone_dirt`, `pos_prstunt_driftzone_road`, `pos_prstunt_driftzone_street`, `pos_prstunt_speedcamera_dirt`, `pos_prstunt_speedcamera_road`, `pos_prstunt_speedcamera_street`, `pos_prstunt_speedzone_dirt`, `pos_prstunt_speedzone_road`, `pos_prstunt_speedzone_street`, `pos_prstunt_trailblazer_end_dirt`, `pos_prstunt_trailblazer_end_road`, `pos_prstunt_trailblazer_end_street`, `pos_prstunt_trailblazer_start_dirt`, `pos_prstunt_trailblazer_start_road`, `pos_prstunt_trailblazer_start_street`, `pos_raceevent_extreme_circuit_default`, `pos_raceevent_extreme_p2p_default`, `pos_raceevent_rally_boss_default`, `pos_raceevent_rally_cross_default`, `pos_raceevent_rally_race_default`, `pos_raceevent_speed_circuit_default`, `pos_raceevent_speed_p2p_default`, `pos_rami_board_collected`, `pos_rami_board_collectible`, `pos_reward_board`, `pos_season_playground_arena_active`, `pos_spectrum_rank_elite`, `pos_spectrum_rank_expert`, `pos_spectrum_rank_legend`, `pos_spectrum_rank_pro`, `pos_spectrum_rank_rookie`, `pos_speedchamp_shadow`, `pos_story_donut_media`, `pos_story_donut_media_hi`, `pos_story_donut_media_hiLow`, `pos_story_donut_media_low`, `pos_story_el_saltador`, `pos_story_horizon_origins`, `pos_story_icons_of_speed`, `pos_story_made_in_mexico`, `pos_story_maravillas`, `pos_story_v10`, `pos_story_vocho`, `pos_tanky`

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

276 distinct `filepath=` icons drawn by stock symbolizers, 265 shipped, 11 not shipped. Each is a `pos_*` resource with `filepath=` and `load_on_demand="true"`, drawn through
`TextureAtlas` or `AtlasPos` (the whole file is one cell). By folder:

| Folder (under `Data_Bound/`) | Icons named | Shipped in `data_bound/Horizon_Map.zip` | Drawn from |
|---|---|---|---|
| `Horizon_Map/icons/MapIcons` | 17 | 17 | MapIncludeHudBarnFinds.xml, MapIncludeMainAmbientGameplay.xml, MapIncludeMainBarnFinds.xml, MapIncludeMainBucketList.xml, MapIncludeMainCampaign.xml, MapIncludeMiscActivations.xml |
| `Horizon_Map/icons/MapIcons/CampaignObjective` | 8 | 8 | MapIncludeMainCampaign.xml |
| `Horizon_Map/icons/MapIcons/CommunityGiftEvents` | 2 | 2 | MapIncludeMiscActivations.xml |
| `Horizon_Map/icons/MapIcons/FestivalSites` | 7 | 2 | MapIncludeMainFestival.xml |
| `Horizon_Map/icons/MapIcons/Finales` | 17 | 17 | MapIncludeMainCampaign.xml |
| `Horizon_Map/icons/MapIcons/HorizonStories` | 18 | 16 | MapIncludeMainBucketList.xml |
| `Horizon_Map/icons/MapIcons/HorizonStories/Choices` | 3 | 3 | MapIncludeMainBucketList.xml |
| `Horizon_Map/icons/MapIcons/Landmarks` | 72 | 68 | MapIncludeBackgroundAnnotations.xml |
| `Horizon_Map/icons/MapIcons/Milestones` | 7 | 7 | MapIncludeMainCampaign.xml |
| `Horizon_Map/icons/MapIcons/PRStunts` | 24 | 24 | MapIncludeMainAmbientGameplay.xml |
| `Horizon_Map/icons/MapIcons/PhotoChallenges` | 2 | 2 | MapIncludeMainBucketList.xml |
| `Horizon_Map/icons/MapIcons/PlayerHouse` | 6 | 6 | MapIncludeMainAmbientGameplay.xml |
| `Horizon_Map/icons/MapIcons/PlaygroundGames` | 2 | 2 | MapIncludeHudPlaygroundGames.xml, MapIncludeMainPlaygroundGames.xml |
| `Horizon_Map/icons/MapIcons/RaceEvents` | 35 | 35 | MapIncludeMainCampaign.xml |
| `Horizon_Map/icons/MapIcons/Rush` | 15 | 15 | MapIncludeMainCampaign.xml |
| `Horizon_Map/icons/MapIcons/SeeItDriveIt` | 6 | 6 | MapIncludeSeeItDriveIt.xml |
| `Horizon_Map/icons/MapIcons/Showcases` | 10 | 10 | MapIncludeMainShowcases.xml |
| `Horizon_Map/icons/MapIcons/Super7` | 3 | 3 | MapIncludeMainCampaign.xml, MapIncludeMiscActivations.xml |
| `Horizon_Map/icons/MapIcons/TreasureHunt` | 4 | 4 | MapIncludeTreasureHunt.xml |
| `Horizon_Map/regions/Mascots` | 18 | 18 | MapIncludeRegionalMascots.xml |

Named by a stock symbolizer but not in the zip (the icon cannot appear unless the game supplies it elsewhere):

- `Data_Bound/Horizon_Map/icons/MapIcons/FestivalSites/Icon_HorizonFestival_Asphalt.png`
- `Data_Bound/Horizon_Map/icons/MapIcons/FestivalSites/Icon_HorizonFestival_CrossCountry.png`
- `Data_Bound/Horizon_Map/icons/MapIcons/FestivalSites/Icon_HorizonFestival_MixedSurface.png`
- `Data_Bound/Horizon_Map/icons/MapIcons/FestivalSites/Icon_HorizonFestival_PRStunts.png`
- `Data_Bound/Horizon_Map/icons/MapIcons/FestivalSites/Icon_HorizonFestival_StreetRace.png`
- `Data_Bound/Horizon_Map/icons/MapIcons/HorizonStories/Icon_HorizonStory_Cabs.png`
- `Data_Bound/Horizon_Map/icons/MapIcons/HorizonStories/Icon_HorizonStory_TestDriver.png`
- `Data_Bound/Horizon_Map/icons/MapIcons/Landmarks/landmark_place_tokyo_railway_station.png`
- `Data_Bound/Horizon_Map/icons/MapIcons/Landmarks/landmark_place_tokyo_tower.png`
- `Data_Bound/Horizon_Map/icons/MapIcons/Landmarks/landmark_place_venus_line.png`
- `Data_Bound/Horizon_Map/icons/MapIcons/Landmarks/landmark_place_wind_farm.png`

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

| # | Entry | Low / hires px | Format | Stock XAML references | Our mods | Looks like |
|---|---|---|---|---|---|---|
| 175 | `HUD/ANNA/AutoDrive_Icon.swatchbin` | 24x24 / 48x48 | BC7 | Controls/HUDAnnaControl.xaml L784 | 8 XAML refs | steering wheel, dark on white square |
| 176 | `HUD/ANNA/Cool_Down_Icon.swatchbin` | 32x32 / 64x64 | BC7 | Controls/HUDAnnaControl.xaml L1504 | 8 XAML refs | dark disc with a faint ring |
| 177 | `HUD/ANNA/D-PAD_Up_Disabled.swatchbin` | 32x32 / 64x64 | BC7 | **none** | - | grey D-pad cross, up arm highlighted, crossed out |
| 178 | `HUD/ANNA/D_PAD_Down_Disabled.swatchbin` | 32x32 / 64x64 | BC7 | **none** | - | grey D-pad cross, down arm highlighted, crossed out |
| 179 | `HUD/ANNA/List_Item_1of1.swatchbin` | 82x41 / 164x82 | BC7 | Controls/HUDAnnaControl.xaml L41 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined row segment, slanted edge (segment 1 of 1 of a list) |
| 180 | `HUD/ANNA/List_Item_1of2.swatchbin` | 82x41 / 164x82 | BC7 | Controls/HUDAnnaControl.xaml L42 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined row segment, slanted edge (segment 1 of 2 of a list) |
| 181 | `HUD/ANNA/List_Item_1of3.swatchbin` | 82x41 / 164x82 | BC7 | Controls/HUDAnnaControl.xaml L44 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined row segment, slanted edge (segment 1 of 3 of a list) |
| 182 | `HUD/ANNA/List_Item_1of4.swatchbin` | 82x41 / 165x82 | BC7 | Controls/HUDAnnaControl.xaml L47 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined row segment, slanted edge (segment 1 of 4 of a list) |
| 183 | `HUD/ANNA/List_Item_2of2.swatchbin` | 82x41 / 164x82 | BC7 | Controls/HUDAnnaControl.xaml L43 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined row segment, slanted edge (segment 2 of 2 of a list) |
| 184 | `HUD/ANNA/List_Item_2of3.swatchbin` | 82x41 / 164x82 | BC7 | Controls/HUDAnnaControl.xaml L45 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined row segment, slanted edge (segment 2 of 3 of a list) |
| 185 | `HUD/ANNA/List_Item_2of4.swatchbin` | 82x41 / 165x82 | BC7 | Controls/HUDAnnaControl.xaml L48 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined row segment, slanted edge (segment 2 of 4 of a list) |
| 186 | `HUD/ANNA/List_Item_3of3.swatchbin` | 82x41 / 164x82 | BC7 | Controls/HUDAnnaControl.xaml L46 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined row segment, slanted edge (segment 3 of 3 of a list) |
| 187 | `HUD/ANNA/List_Item_3of4.swatchbin` | 82x41 / 165x82 | BC7 | Controls/HUDAnnaControl.xaml L49 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined row segment, slanted edge (segment 3 of 4 of a list) |
| 188 | `HUD/ANNA/List_Item_4of4.swatchbin` | 82x41 / 165x82 | BC7 | Controls/HUDAnnaControl.xaml L50 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined row segment, slanted edge (segment 4 of 4 of a list) |
| 189 | `HUD/ANNA/List_Item_Any.swatchbin` | 82x41 / 165x82 | BC7 | Controls/HUDAnnaControl.xaml L40 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white outlined rectangle (row frame) |
| 190 | `HUD/ANNA/List_Item_Mask_1of1.swatchbin` | 82x41 / 164x83 | BC7 | Controls/HUDAnnaControl.xaml L53 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white fill of the same segment (mask) |
| 191 | `HUD/ANNA/List_Item_Mask_1of2.swatchbin` | 82x41 / 164x83 | BC7 | Controls/HUDAnnaControl.xaml L54 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white fill of the same segment (mask) |
| 192 | `HUD/ANNA/List_Item_Mask_1of3.swatchbin` | 82x41 / 164x83 | BC7 | Controls/HUDAnnaControl.xaml L56 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white fill of the same segment (mask) |
| 193 | `HUD/ANNA/List_Item_Mask_1of4.swatchbin` | 82x41 / 165x83 | BC7 | Controls/HUDAnnaControl.xaml L59 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white fill of the same segment (mask) |
| 194 | `HUD/ANNA/List_Item_Mask_2of2.swatchbin` | 82x41 / 164x83 | BC7 | Controls/HUDAnnaControl.xaml L55 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white fill of the same segment (mask) |
| 195 | `HUD/ANNA/List_Item_Mask_2of3.swatchbin` | 82x41 / 164x83 | BC7 | Controls/HUDAnnaControl.xaml L57 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white fill of the same segment (mask) |
| 196 | `HUD/ANNA/List_Item_Mask_2of4.swatchbin` | 82x41 / 165x83 | BC7 | Controls/HUDAnnaControl.xaml L60 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white fill of the same segment (mask) |
| 197 | `HUD/ANNA/List_Item_Mask_3of3.swatchbin` | 82x41 / 164x83 | BC7 | Controls/HUDAnnaControl.xaml L58 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white fill of the same segment (mask) |
| 198 | `HUD/ANNA/List_Item_Mask_3of4.swatchbin` | 82x41 / 165x83 | BC7 | Controls/HUDAnnaControl.xaml L61 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white fill of the same segment (mask) |
| 199 | `HUD/ANNA/List_Item_Mask_4of4.swatchbin` | 82x41 / 165x83 | BC7 | Controls/HUDAnnaControl.xaml L62 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white fill of the same segment (mask) |
| 200 | `HUD/ANNA/List_Item_Mask_Any.swatchbin` | 82x41 / 165x83 | BC7 | Controls/HUDAnnaControl.xaml L52 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | solid white rectangle (mask) |
| 201 | `HUD/ANNA/List_Item_Title_1_Item.swatchbin` | 82x41 / 164x82 | BC7 | Controls/HUDAnnaControl.xaml L64 | 8 XAML refs | solid white title segment with curved left edge (1-item list) |
| 202 | `HUD/ANNA/List_Item_Title_2_Items.swatchbin` | 82x41 / 164x82 | BC7 | Controls/HUDAnnaControl.xaml L65 | 8 XAML refs | solid white title segment with curved left edge (2-item list) |
| 203 | `HUD/ANNA/List_Item_Title_3_Items.swatchbin` | 82x41 / 164x82 | BC7 | Controls/HUDAnnaControl.xaml L66 | 8 XAML refs | solid white title segment with curved left edge (3-item list) |
| 204 | `HUD/ANNA/List_Item_Title_4_Items.swatchbin` | 82x41 / 164x82 | BC7 | Controls/HUDAnnaControl.xaml L67 | 8 XAML refs | solid white title segment with curved left edge (4-item list) |
| 205 | `HUD/ANNA/Mini-Map_Border_Full.swatchbin` | 300x300 / 600x600 | BC7 | Controls/HUDAnnaControl.xaml L472 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | thin white circle (map frame) |
| 206 | `HUD/ANNA/Minimap_OpacityMask.swatchbin` | 300x300 / 600x600 | BC7 | Controls/HUDAnnaControl.xaml L379 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | white disc with feathered edge, flat bottom (map mask) |
| 207 | `HUD/ANNA/Minimap_OpacityMask_AutoDrive_NoDestination.swatchbin` | 300x300 / 600x600 | BC7 | Controls/HUDAnnaControl.xaml L384 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | feathered disc, flat bottom |
| 208 | `HUD/ANNA/Minimap_OpacityMask_AutoDrive_WithDestination.swatchbin` | 300x300 / 600x600 | BC7 | Controls/HUDAnnaControl.xaml L383 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | feathered disc, flat bottom, higher cut |
| 209 | `HUD/ANNA/Minimap_OpacityMask_MapOnly.swatchbin` | 300x300 / 600x600 | BC7 | Controls/HUDAnnaControl.xaml L381 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | full feathered disc |
| 210 | `HUD/ANNA/Minimap_OpacityMask_MapOnly_WithDestination.swatchbin` | 300x300 / 600x600 | BC7 | Controls/HUDAnnaControl.xaml L382 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | feathered disc, slightly flattened bottom |
| 211 | `HUD/ANNA/Minimap_OpacityMask_WithDestination.swatchbin` | 300x300 / 600x600 | BC7 | Controls/HUDAnnaControl.xaml L380 | 8 XAML refs; loose override: 7 mods (Minimap, Minimap-CarSprite, Minimap-Classic, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver, Minimap-Yesterday) | feathered disc, flat top and bottom |
| 212 | `HUD/ANNA/NorthIndicator.swatchbin` | 32x32 / 64x64 | BC7 | Controls/HUDAnnaControl.xaml L1701 | 4 XAML refs; loose override: 5 mods (Minimap, Minimap-CarSprite, Minimap-Hidden, Minimap-NorthUp, Minimap-Silver) | white "N" |
| 213 | `HUD/ANNA/QuickChat_Event_Icon.swatchbin` | 38x38 / 76x76 | BC7 | Controls/HUDAnnaControl.xaml L99 | 8 XAML refs | white chequered flag on a pole |
| 214 | `HUD/ANNA/QuickChat_Kudos_Icon.swatchbin` | 38x38 / 76x76 | BC7 | Controls/HUDAnnaControl.xaml L100 | 8 XAML refs | pink disc with white thumbs-up, white ring |
| 215 | `HUD/ANNA/QuickChat_NewMessage_Icon.swatchbin` | 30x30 / 60x60 | BC7 | Controls/HUDAnnaControl.xaml L1562 | 8 XAML refs | two speech bubbles (filled and outlined) |
| 216 | `HUD/ANNA/Way_Point_Icon.swatchbin` | 24x24 / 48x48 | BC7 | Controls/HUDAnnaControl.xaml L783 | 8 XAML refs | map pin with ring, dark on white square |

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

| # | Entry | Low / hires px | Format | Stock XAML references | Our mods | Looks like |
|---|---|---|---|---|---|---|
| 766 | `Icons/Spatial/Driverlabel/Arrow.swatchbin` | 82x82 / 164x164 | BC7 | Scenes/Anthem/AR_OpponentLabel.xaml L467, Scenes/Anthem/A_PlayerSpotlightPanel.xaml L163 | 19 XAML refs | white down-pointing triangle |
| 767 | `Icons/Spatial/Driverlabel/Away.swatchbin` | 166x150 / 332x300 | BC7 | **none** | - | clock face |
| 768 | `Icons/Spatial/Driverlabel/BurdenedKing_DriverLabel.swatchbin` | 182x184 / 364x368 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L603, Resources/Anthem/Shared_CarLabel.xaml L622 | 16 XAML refs | shattered crown |
| 769 | `Icons/Spatial/Driverlabel/ChatPill.swatchbin` | 67x38 / 134x77 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L1025 | 8 XAML refs | white speech bubble pill |
| 770 | `Icons/Spatial/Driverlabel/ConvoyIcon.swatchbin` | 166x150 / 332x300 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L674 | 8 XAML refs | two cars |
| 771 | `Icons/Spatial/Driverlabel/Convoy_Leader.swatchbin` | 166x150 / 332x300 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L681 | 8 XAML refs | star |
| 772 | `Icons/Spatial/Driverlabel/Drone.swatchbin` | 166x150 / 332x300 | BC7 | **none** | - | drone |
| 773 | `Icons/Spatial/Driverlabel/EventSetup.swatchbin` | 166x150 / 332x300 | BC7 | **none** | - | gear wheel |
| 774 | `Icons/Spatial/Driverlabel/Flag_DriverLabel.swatchbin` | 166x150 / 332x300 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L328, Resources/Anthem/Shared_CarLabel.xaml L329, Resources/Anthem/Shared_CarLabel.xaml L330 +2 | 40 XAML refs | flag on a pole |
| 775 | `Icons/Spatial/Driverlabel/Friend.swatchbin` | 166x150 / 332x300 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L689 | 8 XAML refs | person glyph |
| 776 | `Icons/Spatial/Driverlabel/Infected_DriverLabel.swatchbin` | 166x150 / 332x300 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L325 | 8 XAML refs | plus in a ring |
| 777 | `Icons/Spatial/Driverlabel/King_DriverLabel.swatchbin` | 166x150 / 332x300 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L327 | 8 XAML refs | crown |
| 778 | `Icons/Spatial/Driverlabel/Map.swatchbin` | 166x150 / 332x300 | BC7 | **none** | - | map pin |
| 779 | `Icons/Spatial/Driverlabel/MultiplayerBuilding/Building_DriverLabel.swatchbin` | 100x100 / 200x200 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L847 | 8 XAML refs | hammer and screwdriver |
| 780 | `Icons/Spatial/Driverlabel/MultiplayerBuilding/CreatingChallenge_DriverLabel.swatchbin` | 166x150 / 332x300 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L848 | 8 XAML refs | plus in a ring under pink text "creating challenge placeholder" |
| 781 | `Icons/Spatial/Driverlabel/MultiplayerBuilding/RouteCreator_DriverLabel.swatchbin` | 100x100 / 200x200 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L849 | 8 XAML refs | route between two pins |
| 782 | `Icons/Spatial/Driverlabel/MultiplayerBuilding/TestDrive_DriverLabel.swatchbin` | 100x100 / 200x200 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L850 | 8 XAML refs | car front |
| 783 | `Icons/Spatial/Driverlabel/Pause.swatchbin` | 166x150 / 332x300 | BC7 | **none** | - | pause bars |
| 784 | `Icons/Spatial/Driverlabel/Photo.swatchbin` | 166x150 / 332x300 | BC7 | **none** | - | camera |
| 785 | `Icons/Spatial/Driverlabel/StatusPill.swatchbin` | 164x82 / 328x164 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L1027 | 8 XAML refs | grey rounded pill |
| 786 | `Icons/Spatial/Driverlabel/Survivor_DriverLabel.swatchbin` | 166x150 / 332x300 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L326 | 8 XAML refs | shield with cross |
| 787 | `Icons/Spatial/Driverlabel/Upgrading.swatchbin` | 166x150 / 332x300 | BC7 | **none** | - | wrench |
| 788 | `Icons/Spatial/Driverlabel/Zombie_DriverLabel.swatchbin` | 166x150 / 332x300 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L324 | 8 XAML refs | skull |
| 789 | `Icons/Spatial/FlagRush/FlagZone_Icon.swatchbin` | 80x80 / 160x160 | BC7 | Scenes/Anthem/AR_FlagRush.xaml L227 | 8 XAML refs | white double ring (target) |
| 790 | `Icons/Spatial/FlagRush/Flag_Icon.swatchbin` | 80x80 / 160x160 | BC7 | Scenes/Anthem/AR_FlagRush.xaml L232 | 8 XAML refs | flag on a pole |

- 7 icons have no literal stock reference (`Away`, `Drone`, `EventSetup`, `Map`, `Pause`, `Photo`, `Upgrading`);
  `Resources/Anthem/Shared_CarLabel.xaml` names the others one by one, so these 7 are either picked by code or unused
  (inferred).
- `CreatingChallenge_DriverLabel` is a placeholder: the art carries the pink words "creating challenge placeholder"
  over a plus-in-ring glyph, and `Shared_CarLabel.xaml` L848 references it.
- The pointer under far-away name tags is `Arrow.swatchbin` (`Scenes/Anthem/AR_OpponentLabel.xaml` L467).

## 6. `Anthem.zip` (1,555 entries)

### 6.1 By folder

| Folder | Entries | Formats | With a literal stock XAML reference | Thumbnail pages (`zip_Anthem_pNN`) |
|---|---|---|---|---|
| `(root)` | 21 | BC7 20, RGBA8 1 | 17 | 01-15 |
| `CarRestrictions/CarBuckets/` | 40 | BC7 40 | 0 | 01 |
| `CarRestrictions/CarClasses/` | 9 | BC7 9 | 0 | 01 |
| `CarRestrictions/Countries/` | 7 | BC7 7 | 0 | 01 |
| `CarRestrictions/CurrentCar/` | 2 | BC7 2 | 0 | 01 |
| `CarRestrictions/Custom/` | 2 | BC7 2 | 0 | 01 |
| `CarRestrictions/Decades/` | 9 | BC7 9 | 0 | 01 |
| `CarRestrictions/HorizonSpecials/` | 26 | BC7 26 | 0 | 01-02 |
| `CharacterCustomisation/CharacterHeadshots/` | 35 | BC7 35 | 0 | 02 |
| `Gradients/` | 4 | BC7 4 | 2 | 02 |
| `Highlights/` | 8 | BC7 8 | 4 | 02 |
| `HorizonPlay/` | 2 | BC7 2 | 2 | 02 |
| `HUD/AmbientChallengeMedals/` | 12 | BC7 12 | 5 | 02 |
| `HUD/ANNA/` | 42 | BC7 42 | 40 | 02-03 |
| `HUD/` | 39 | BC7 39 | 29 | 03-05 |
| `HUD/HUDAnnouncement/` | 3 | BC7 3 | 2 | 03 |
| `HUD/LeaderboardIcons/` | 14 | RGBA8 14 | 12 | 03 |
| `HUD/LINKSkills/` | 3 | BC7 3 | 2 | 03 |
| `HUD/MiniLeaderboard/` | 7 | BC7 7 | 4 | 03 |
| `HUD/MinorNotificationIcons/` | 68 | BC7 68 | 53 | 03-04 |
| `HUD/RadioLogos/` | 14 | BC7 14 | 11 | 04 |
| `HUD/SkillCombos/` | 40 | BC7 40 | 40 | 04-05 |
| `Icons/Auction/` | 10 | BC7 10 | 10 | 05 |
| `Icons/` | 51 | BC7 51 | 28 | 05-13 |
| `Icons/Creation/` | 4 | BC7 4 | 0 | 05 |
| `Icons/CRIcon/` | 11 | BC7 11 | 3 | 05 |
| `Icons/DrivatarLineup/` | 2 | BC7 2 | 0 | 05 |
| `Icons/FansIcon/` | 4 | BC7 4 | 2 | 05 |
| `Icons/Garage/` | 14 | BC7 14 | 9 | 05 |
| `Icons/HEICons/` | 1 | BC7 1 | 0 | 05 |
| `Icons/InfoBoxes/` | 4 | BC7 4 | 2 | 05 |
| `Icons/Livery/` | 15 | BC7 15 | 2 | 05-06 |
| `Icons/Lobby/` | 17 | BC7 17 | 16 | 06 |
| `Icons/MessageCentre/` | 2 | BC7 2 | 0 | 06 |
| `Icons/NotificationPopup/` | 20 | BC7 20 | 19 | 06 |
| `Icons/PauseMenu/` | 80 | BC7 80 | 2 | 06-07 |
| `Icons/PlayerLevel/` | 7 | BC7 7 | 6 | 07 |
| `Icons/PostRace/` | 35 | BC7 35 | 25 | 07 |
| `Icons/PreRace/` | 1 | BC7 1 | 0 | 07 |
| `Icons/RaceMode/` | 46 | BC7 46 | 3 | 07-08 |
| `Icons/RadioStations/` | 1 | BC7 1 | 1 | 08 |
| `Icons/ReturnToGame/` | 21 | BC7 21 | 0 | 08 |
| `Icons/RichPresencePlayerListHUD/` | 13 | BC7 13 | 8 | 08 |
| `Icons/RivalsLeaderboard/` | 5 | BC7 5 | 1 | 08 |
| `Icons/Seasons/` | 8 | BC7 8 | 0 | 08 |
| `Icons/Spatial/` | 25 | BC7 25 | 18 | 08-09 |
| `Icons/Stories/` | 23 | BC7 23 | 3 | 09 |
| `Icons/TiledMenus/` | 302 | BC7 302 | 15 | 09-12 |
| `Icons/Titles/` | 63 | BC7 63 | 20 | 12-13 |
| `Icons/TokenIcon/` | 3 | BC7 3 | 0 | 13 |
| `Icons/VO/` | 9 | BC7 9 | 0 | 13 |
| `Icons/Weather/` | 13 | BC7 13 | 0 | 13 |
| `Icons/XPIcon/` | 90 | BC7 72, RGBA8 18 | 1 | 13-14 |
| `Infographics/` | 30 | R8(20) 24, R8(19) 6 | 0 | 14 |
| `LicensePlates/` | 1 | BC7 1 | 1 | 14 |
| `Map/` | 2 | BC7 2 | 0 | 14 |
| `Marketplace/` | 10 | BC7 10 | 6 | 14-15 |
| `Material/` | 3 | RGBA8 3 | 0 | 15 |
| `Paintshop/` | 48 | BC7 48 | 34 | 15 |
| `PauseMenuTileBackgrounds/` | 3 | BC7 3 | 1 | 15 |
| `RadioStations/Signing/` | 16 | BC7 16 | 0 | 15 |
| `Rivals/` | 2 | BC7 2 | 1 | 15 |
| `SignLanguage/` | 2 | BC7 2 | 2 | 15 |
| `SocialFeedIcons/` | 5 | BC7 5 | 0 | 15 |
| `TextureMaskGradients/` | 5 | R8(19) 5 | 2 | 15 |
| `TileBackgrounds/` | 51 | BC7 51 | 2 | 15-16 |
| `TileBackgrounds/Rivals/` | 12 | BC7 12 | 0 | 16 |
| `Tombola/` | 7 | BC7 7 | 4 | 16 |
| `Tombola/Normal/` | 12 | BC7 12 | 12 | 16 |
| `Tombola/Super/` | 12 | BC7 12 | 11 | 16 |
| `Tuning/` | 2 | BC7 2 | 2 | 16 |
| `UpgradePresets/` | 21 | BC7 21 | 0 | 16-17 |
| `XPBar/` | 4 | BC7 4 | 0 | 17 |

`Icons/TiledMenus/` (302 entries, 15 with a literal reference) and `Icons/PauseMenu/` (80, 2) are most likely named
through runtime-built paths (section 10.2; inferred).

### 6.2 `HUD/` (everything except `HUD/ANNA/`)

| # | Entry | Low / hires px | Format | Stock XAML references | Our mods |
|---|---|---|---|---|---|
| 163 | `HUD/AmbientChallengeMedals/DangerSign.swatchbin` | 76x76 / 152x152 | BC7 | **none** | - |
| 164 | `HUD/AmbientChallengeMedals/DriftZone.swatchbin` | 76x76 / 152x152 | BC7 | **none** | - |
| 165 | `HUD/AmbientChallengeMedals/FreeroamPointsIcon.swatchbin` | 20x20 / 40x40 | BC7 | **none** | - |
| 166 | `HUD/AmbientChallengeMedals/GlowCloud.swatchbin` | 545x112 / 1090x224 | BC7 | Controls/HUDMinorNotificationControl.xaml L619, Controls/HUDRivalsEverywhereControl.xaml L3748 | 29 XAML refs |
| 167 | `HUD/AmbientChallengeMedals/Gold_Star.swatchbin` | 44x42 / 88x84 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L1137, Controls/HUDRivalsEverywhereControl.xaml L1152, Controls/HUDRivalsEverywhereControl.xaml L1167 +1 | 32 XAML refs |
| 168 | `HUD/AmbientChallengeMedals/Icon_Backing_Complete.swatchbin` | 320x34 / 640x68 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L1010, Controls/HUDRivalsEverywhereControl.xaml L1020, Controls/HUDRivalsEverywhereControl.xaml L1029 | 24 XAML refs |
| 169 | `HUD/AmbientChallengeMedals/Medal_Mask.swatchbin` | 90x90 / - | BC7 | **none** | - |
| 170 | `HUD/AmbientChallengeMedals/Medal_Trailblazer.swatchbin` | 76x76 / 152x152 | BC7 | **none** | - |
| 171 | `HUD/AmbientChallengeMedals/SpeedTrap.swatchbin` | 76x76 / 152x152 | BC7 | **none** | - |
| 172 | `HUD/AmbientChallengeMedals/SpeedZone.swatchbin` | 76x76 / 152x152 | BC7 | **none** | - |
| 173 | `HUD/AmbientChallengeMedals/Star_Glow.swatchbin` | 122x122 / 244x244 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L1182 | 8 XAML refs |
| 174 | `HUD/AmbientChallengeMedals/Star_Mask.swatchbin` | 41x39 / 82x78 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L1129 | 8 XAML refs |
| 217 | `HUD/DiagonalGradient.swatchbin` | 64x64 / - | BC7 | **none** | - |
| 218 | `HUD/Diamond_Inner.swatchbin` | 88x88 / - | BC7 | Scenes/Anthem/AR_HideSeekPickupActivation.xaml L304, Scenes/Anthem/AR_LootActivation.xaml L296 | 16 XAML refs |
| 219 | `HUD/Diamond_Outer.swatchbin` | 88x88 / - | BC7 | Scenes/Anthem/AR_HideSeekPickupActivation.xaml L297, Scenes/Anthem/AR_LootActivation.xaml L288 | 16 XAML refs |
| 220 | `HUD/DJ.swatchbin` | 216x216 / - | BC7 | **none** | - |
| 221 | `HUD/Drift_Attack_Chevron.swatchbin` | 28x16 / 56x32 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L1295 | 8 XAML refs |
| 222 | `HUD/Finish_Line.swatchbin` | 216x216 / - | BC7 | **none** | - |
| 223 | `HUD/Finish_Line_Eliminator.swatchbin` | 216x216 / - | BC7 | **none** | - |
| 224 | `HUD/Full_Radar_V1.swatchbin` | 186x186 / 372x372 | BC7 | Controls/HUDProximityBlindspotControl.xaml L97 | 8 XAML refs |
| 225 | `HUD/HUDAnnouncement/bottom_line.swatchbin` | 680x50 / 1360x100 | BC7 | Controls/HUDAnnouncementControl.xaml L152, Scenes/Anthem/A_PostRaceFinishLine.xaml L432 | 29 XAML refs |
| 226 | `HUD/HUDAnnouncement/pattern.swatchbin` | 790x100 / 1580x200 | BC7 | Controls/HUDAnnouncementControl.xaml L140 | 21 XAML refs |
| 227 | `HUD/HUDAnnouncement/top_line_mapregion.swatchbin` | 680x50 / 1360x100 | BC7 | **none** | - |
| 228 | `HUD/HUD_Convertible_Icon.swatchbin` | 54x23 / 108x47 | BC7 | Controls/HUDConvertibleControl.xaml L167 | 8 XAML refs |
| 229 | `HUD/HUD_Wrong_Way_Icon.swatchbin` | 80x80 / 160x160 | BC7 | Controls/HUDWrongWayControl.xaml L13 | 8 XAML refs |
| 230 | `HUD/InfoIconBreadcrumb.swatchbin` | 24x28 / 48x56 | BC7 | Resources/Anthem/Global_KitParts.xaml L841 | 47 XAML refs |
| 231 | `HUD/InfoIconSmall.swatchbin` | 20x20 / 40x40 | BC7 | Resources/Anthem/Shared_Hud.xaml L184, Scenes/Anthem/A_Map.xaml L183 | 16 XAML refs |
| 232 | `HUD/LeaderboardIcons/Disconnected.swatchbin` | 36x36 / 72x72 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L289 | 21 XAML refs |
| 233 | `HUD/LeaderboardIcons/Drag_Icon.swatchbin` | 36x36 / 72x72 | RGBA8 | **none** | - |
| 234 | `HUD/LeaderboardIcons/Leaderboard_Convoy.swatchbin` | 30x30 / 60x60 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L263 | 21 XAML refs |
| 235 | `HUD/LeaderboardIcons/Leaderboard_Icon_BurdenedKing_Team1.swatchbin` | 46x46 / 92x92 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L1029 | 21 XAML refs |
| 236 | `HUD/LeaderboardIcons/Leaderboard_Icon_BurdenedKing_Team2.swatchbin` | 46x46 / 92x92 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L1030 | 21 XAML refs |
| 237 | `HUD/LeaderboardIcons/Leaderboard_Icon_Contaminated.swatchbin` | 36x36 / 72x72 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L374, Controls/HUDMiniLeaderboardControl.xaml L1310 | 42 XAML refs |
| 238 | `HUD/LeaderboardIcons/Leaderboard_Icon_Flag.swatchbin` | 32x32 / 64x64 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L696 | 21 XAML refs |
| 239 | `HUD/LeaderboardIcons/Leaderboard_Icon_FlagRush.swatchbin` | 36x36 / 72x72 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L1093, Controls/HUDMiniLeaderboardControl.xaml L1155 | 42 XAML refs |
| 240 | `HUD/LeaderboardIcons/Leaderboard_Icon_Infected.swatchbin` | 36x36 / 72x72 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L200, Controls/HUDMiniLeaderboardControl.xaml L1259, Controls/HUDMiniLeaderboardControl.xaml L1315 | 63 XAML refs |
| 241 | `HUD/LeaderboardIcons/Leaderboard_Icon_King.swatchbin` | 36x36 / 72x72 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L991, Controls/HUDMiniLeaderboardControl.xaml L1028 | 42 XAML refs |
| 242 | `HUD/LeaderboardIcons/Leaderboard_Icon_Leader.swatchbin` | 30x30 / 60x60 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L715 | 21 XAML refs |
| 243 | `HUD/LeaderboardIcons/Leaderboard_Icon_Survivor.swatchbin` | 36x36 / 72x72 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L209, Controls/HUDMiniLeaderboardControl.xaml L378, Controls/HUDMiniLeaderboardControl.xaml L1253 +1 | 84 XAML refs |
| 244 | `HUD/LeaderboardIcons/Timer_Icon.swatchbin` | 36x36 / 72x72 | RGBA8 | Controls/HUDMiniLeaderboardControl.xaml L1663 | 21 XAML refs |
| 245 | `HUD/LeaderboardIcons/Time_Attack_Icon.swatchbin` | 36x36 / 72x72 | RGBA8 | **none** | - |
| 246 | `HUD/LINKSkills/LINK_Skill_Icon.swatchbin` | 55x52 / 110x104 | BC7 | Resources/Anthem/Global_KitParts.xaml L4980, Resources/Anthem/Global_KitParts.xaml L4981, Resources/Anthem/Global_KitParts.xaml L4982 +1 | 84 XAML refs |
| 247 | `HUD/LINKSkills/LINK_Skill_MiniMap_Icon.swatchbin` | 15x15 / 30x30 | BC7 | **none** | - |
| 248 | `HUD/LINKSkills/LINK_Skill_PlayerLabel_Icon.swatchbin` | 20x20 / 40x40 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L931 | 8 XAML refs |
| 249 | `HUD/MiniLeaderboard/BurdenedKingTimer.swatchbin` | 40x40 / 80x80 | BC7 | Controls/HUDMiniLeaderboardControl.xaml L1588 | 21 XAML refs |
| 250 | `HUD/MiniLeaderboard/HUDTeamScoreIcons_Blue.swatchbin` | 36x36 / 72x72 | BC7 | Controls/HUDMiniLeaderboardControl.xaml L206 | 21 XAML refs |
| 251 | `HUD/MiniLeaderboard/HUDTeamScoreIcons_Contaminated.swatchbin` | 36x36 / 72x72 | BC7 | **none** | - |
| 252 | `HUD/MiniLeaderboard/HUDTeamScoreIcons_Infected.swatchbin` | 36x36 / 72x72 | BC7 | **none** | - |
| 253 | `HUD/MiniLeaderboard/HUDTeamScoreIcons_Red.swatchbin` | 36x36 / 72x72 | BC7 | Controls/HUDMiniLeaderboardControl.xaml L197 | 21 XAML refs |
| 254 | `HUD/MiniLeaderboard/HUDTeamScoreIcons_Survivor.swatchbin` | 36x36 / 72x72 | BC7 | **none** | - |
| 255 | `HUD/MiniLeaderboard/KingTimer.swatchbin` | 36x36 / 72x72 | BC7 | Controls/HUDMiniLeaderboardControl.xaml L1581 | 21 XAML refs |
| 256 | `HUD/MinorNotificationIcons/Notification_Accolades.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L764 | 8 XAML refs |
| 257 | `HUD/MinorNotificationIcons/Notification_Achievement.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L54 | 21 XAML refs |
| 258 | `HUD/MinorNotificationIcons/Notification_BarnFind.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L47, Controls/HUDMinorNotificationControl.xaml L48, Controls/HUDMinorNotificationControl.xaml L49 | 63 XAML refs |
| 259 | `HUD/MinorNotificationIcons/Notification_Beauty.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L65, Controls/HUDMinorNotificationControl.xaml L66 | 42 XAML refs |
| 260 | `HUD/MinorNotificationIcons/Notification_Boards.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L52 | 21 XAML refs |
| 261 | `HUD/MinorNotificationIcons/Notification_Bucket.swatchbin` | 80x80 / 160x160 | BC7 | Controls/HUDMinorNotificationControl.xaml L53, Controls/HUDRivalsEverywhereControl.xaml L777 | 29 XAML refs |
| 262 | `HUD/MinorNotificationIcons/Notification_Bullseye.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L783 | 8 XAML refs |
| 263 | `HUD/MinorNotificationIcons/Notification_CarCollection.swatchbin` | 100x100 / 201x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L76 | 21 XAML refs |
| 264 | `HUD/MinorNotificationIcons/Notification_ChampionSeries.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L67 | 21 XAML refs |
| 265 | `HUD/MinorNotificationIcons/Notification_ClubTier.swatchbin` | 100x100 / 200x200 | BC7 | **none** | - |
| 266 | `HUD/MinorNotificationIcons/Notification_DangerSign.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDMinorNotificationControl.xaml L60, Controls/HUDRivalsEverywhereControl.xaml L772 | 29 XAML refs |
| 267 | `HUD/MinorNotificationIcons/Notification_DangerSign_Seasonal.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L773 | 8 XAML refs |
| 268 | `HUD/MinorNotificationIcons/Notification_DirtyLap.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L56, Controls/HUDMinorNotificationControl.xaml L74 | 42 XAML refs |
| 269 | `HUD/MinorNotificationIcons/Notification_DragEvent.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L77, Controls/HUDRivalsEverywhereControl.xaml L787 | 29 XAML refs |
| 270 | `HUD/MinorNotificationIcons/Notification_DragMeet.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L789 | 8 XAML refs |
| 271 | `HUD/MinorNotificationIcons/Notification_DragMeet_Seasonal.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L791 | 8 XAML refs |
| 272 | `HUD/MinorNotificationIcons/Notification_DriftAttack.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L793 | 8 XAML refs |
| 273 | `HUD/MinorNotificationIcons/Notification_DriftAttack_Seasonal.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L794 | 8 XAML refs |
| 274 | `HUD/MinorNotificationIcons/Notification_DriftRun.swatchbin` | 100x100 / 201x200 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L785 | 8 XAML refs |
| 275 | `HUD/MinorNotificationIcons/Notification_DriftZone.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDMinorNotificationControl.xaml L61, Controls/HUDRivalsEverywhereControl.xaml L774 | 29 XAML refs |
| 276 | `HUD/MinorNotificationIcons/Notification_DriftZone_Seasonal.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L775 | 8 XAML refs |
| 277 | `HUD/MinorNotificationIcons/Notification_FestivalChallenge.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L75 | 21 XAML refs |
| 278 | `HUD/MinorNotificationIcons/Notification_Flag.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L69 | 21 XAML refs |
| 279 | `HUD/MinorNotificationIcons/Notification_Forzathon.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L57 | 21 XAML refs |
| 280 | `HUD/MinorNotificationIcons/Notification_H2H.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L64, Controls/HUDRivalsEverywhereControl.xaml L776 | 29 XAML refs |
| 281 | `HUD/MinorNotificationIcons/Notification_Horizon_Rush.swatchbin` | 60x60 / 120x120 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L792 | 8 XAML refs |
| 282 | `HUD/MinorNotificationIcons/Notification_Influence.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L72 | 21 XAML refs |
| 283 | `HUD/MinorNotificationIcons/Notification_Leaderboard.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L766 | 8 XAML refs |
| 284 | `HUD/MinorNotificationIcons/Notification_LimitBreaker.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L782 | 8 XAML refs |
| 285 | `HUD/MinorNotificationIcons/Notification_Mascots.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L80 | 21 XAML refs |
| 286 | `HUD/MinorNotificationIcons/Notification_MiniMissions.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L784 | 8 XAML refs |
| 287 | `HUD/MinorNotificationIcons/Notification_Mixer.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L71, Controls/HUDRivalsEverywhereControl.xaml L779 | 29 XAML refs |
| 288 | `HUD/MinorNotificationIcons/Notification_Payout.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L55 | 21 XAML refs |
| 289 | `HUD/MinorNotificationIcons/Notification_Perks.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L778, Controls/HUDRivalsEverywhereControl.xaml L900 | 16 XAML refs |
| 290 | `HUD/MinorNotificationIcons/Notification_Photo.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L51 | 21 XAML refs |
| 291 | `HUD/MinorNotificationIcons/Notification_PinataPop.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L786 | 8 XAML refs |
| 292 | `HUD/MinorNotificationIcons/Notification_PlayerHouse.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L70 | 21 XAML refs |
| 293 | `HUD/MinorNotificationIcons/Notification_Prestige.swatchbin` | 100x100 / 200x200 | BC7 | **none** | - |
| 294 | `HUD/MinorNotificationIcons/Notification_RaceOffProgress_FirstTeam.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L78, Controls/HUDMinorNotificationControl.xaml L95 | 42 XAML refs |
| 295 | `HUD/MinorNotificationIcons/Notification_RaceOffProgress_SecondTeam.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L94 | 21 XAML refs |
| 296 | `HUD/MinorNotificationIcons/Notification_RegionRevealed.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L79 | 21 XAML refs |
| 297 | `HUD/MinorNotificationIcons/Notification_Rivals.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L765 | 8 XAML refs |
| 298 | `HUD/MinorNotificationIcons/Notification_Roads.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L50 | 21 XAML refs |
| 299 | `HUD/MinorNotificationIcons/Notification_Route.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L63 | 21 XAML refs |
| 300 | `HUD/MinorNotificationIcons/Notification_SpeedTrap.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDMinorNotificationControl.xaml L59, Controls/HUDRivalsEverywhereControl.xaml L768 | 29 XAML refs |
| 301 | `HUD/MinorNotificationIcons/Notification_SpeedTrap_Seasonal.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L769 | 8 XAML refs |
| 302 | `HUD/MinorNotificationIcons/Notification_SpeedZone.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDMinorNotificationControl.xaml L58, Controls/HUDRivalsEverywhereControl.xaml L770 | 29 XAML refs |
| 303 | `HUD/MinorNotificationIcons/Notification_SppedZone_Seasonal.swatchbin` | 70x70 / 140x140 | BC7 | **none** | - |
| 304 | `HUD/MinorNotificationIcons/Notification_TimeAttack.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L788 | 8 XAML refs |
| 305 | `HUD/MinorNotificationIcons/Notification_TimeAttack_Seasonal.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L790 | 8 XAML refs |
| 306 | `HUD/MinorNotificationIcons/Notification_TrackChallenge.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L68 | 21 XAML refs |
| 307 | `HUD/MinorNotificationIcons/Notification_Trailblazer.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDMinorNotificationControl.xaml L62, Controls/HUDRivalsEverywhereControl.xaml L780 | 29 XAML refs |
| 308 | `HUD/MinorNotificationIcons/Notification_Trailblazer_Seasonal.swatchbin` | 70x70 / 140x140 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L781 | 8 XAML refs |
| 309 | `HUD/MinorNotificationIcons/Notification_TreasureCars.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L81 | 21 XAML refs |
| 310 | `HUD/MinorNotificationIcons/Notification_TreasureHunt.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L73 | 21 XAML refs |
| 311 | `HUD/MinorNotificationIcons/Notification_Upgraded.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDMinorNotificationControl.xaml L86, Controls/HUDMinorNotificationControl.xaml L87, Controls/HUDMinorNotificationControl.xaml L88 +3 | 126 XAML refs |
| 312 | `HUD/MinorNotificationIcons/Notification_Wristband.swatchbin` | 100x100 / 200x200 | BC7 | **none** | - |
| 313 | `HUD/MinorNotificationIcons/Rewards/Prize_BarnFindRumour.swatchbin` | 100x100 / 201x200 | BC7 | **none** | - |
| 314 | `HUD/MinorNotificationIcons/Rewards/Prize_Car.swatchbin` | 100x100 / 201x200 | BC7 | **none** | - |
| 315 | `HUD/MinorNotificationIcons/Rewards/Prize_Clothing.swatchbin` | 100x100 / 201x200 | BC7 | **none** | - |
| 316 | `HUD/MinorNotificationIcons/Rewards/Prize_CR.swatchbin` | 100x100 / 201x201 | BC7 | **none** | - |
| 317 | `HUD/MinorNotificationIcons/Rewards/Prize_Emote.swatchbin` | 100x100 / 201x200 | BC7 | **none** | - |
| 318 | `HUD/MinorNotificationIcons/Rewards/Prize_Forzathon_Points.swatchbin` | 100x100 / 201x200 | BC7 | **none** | - |
| 319 | `HUD/MinorNotificationIcons/Rewards/Prize_Horn.swatchbin` | 100x100 / 201x200 | BC7 | **none** | - |
| 320 | `HUD/MinorNotificationIcons/Rewards/Prize_QuickChat.swatchbin` | 100x100 / 201x200 | BC7 | **none** | - |
| 321 | `HUD/MinorNotificationIcons/Rewards/Prize_SuperWheelspin.swatchbin` | 100x100 / 201x200 | BC7 | **none** | - |
| 322 | `HUD/MinorNotificationIcons/Rewards/Prize_Tokens.swatchbin` | 100x100 / 200x200 | BC7 | **none** | - |
| 323 | `HUD/MinorNotificationIcons/Rewards/Prize_Wheelspin.swatchbin` | 100x100 / 201x200 | BC7 | **none** | - |
| 324 | `HUD/Parade.swatchbin` | 216x216 / - | BC7 | **none** | - |
| 325 | `HUD/Parade2.swatchbin` | 217x216 / - | BC7 | **none** | - |
| 326 | `HUD/Poor_Network_Icon.swatchbin` | 28x28 / 56x56 | BC7 | Resources/Anthem/Shared_Hud.xaml L214 | 8 XAML refs |
| 327 | `HUD/Radar_BG.swatchbin` | 186x186 / 372x372 | BC7 | Controls/HUDProximityBlindspotControl.xaml L91 | 8 XAML refs |
| 328 | `HUD/Radar_Blindspot_Front.swatchbin` | 186x186 / 372x372 | BC7 | Controls/HUDProximityBlindspotControl.xaml L113 | 20 XAML refs |
| 329 | `HUD/Radar_Blindspot_Left.swatchbin` | 186x186 / 372x372 | BC7 | Controls/HUDProximityBlindspotControl.xaml L111 | 20 XAML refs |
| 330 | `HUD/Radar_Blindspot_Rear.swatchbin` | 186x186 / 372x372 | BC7 | Controls/HUDProximityBlindspotControl.xaml L114 | 20 XAML refs |
| 331 | `HUD/Radar_Blindspot_Right.swatchbin` | 186x186 / 372x372 | BC7 | Controls/HUDProximityBlindspotControl.xaml L112 | 20 XAML refs |
| 332 | `HUD/Radar_Border_Dark.swatchbin` | 186x186 / 372x372 | BC7 | Controls/HUDProximityBlindspotControl.xaml L44 | 20 XAML refs |
| 333 | `HUD/Radar_Border_Light.swatchbin` | 186x186 / 372x372 | BC7 | Controls/HUDProximityBlindspotControl.xaml L43 | 20 XAML refs |
| 334 | `HUD/Radar_Rectangle_Cars.swatchbin` | 16x26 / 32x52 | BC7 | Controls/HUDProximityRadarControl.xaml L56 | 8 XAML refs |
| 335 | `HUD/RadioLogos/Epitaph_Records.swatchbin` | 210x180 / 420x360 | BC7 | **none** | - |
| 336 | `HUD/RadioLogos/Gacha_City_Radio.swatchbin` | 269x124 / 538x248 | BC7 | Controls/HUDRadioControl.xaml L27, Scenes/Anthem/A_MusicSelect.xaml L101 | 16 XAML refs |
| 337 | `HUD/RadioLogos/Horizon_Anniversary.swatchbin` | 220x80 / 441x160 | BC7 | **none** | - |
| 338 | `HUD/RadioLogos/Horizon_BassArena.swatchbin` | 196x104 / 392x208 | BC7 | Controls/HUDRadioControl.xaml L23, Scenes/Anthem/A_MusicSelect.xaml L89 | 16 XAML refs |
| 339 | `HUD/RadioLogos/Horizon_BlockParty.swatchbin` | 185x144 / 370x288 | BC7 | Controls/HUDRadioControl.xaml L24, Scenes/Anthem/A_MusicSelect.xaml L85 | 16 XAML refs |
| 340 | `HUD/RadioLogos/Horizon_Opus.swatchbin` | 247x115 / 494x230 | BC7 | Controls/HUDRadioControl.xaml L30, Scenes/Anthem/A_MusicSelect.xaml L113 | 16 XAML refs |
| 341 | `HUD/RadioLogos/Horizon_Pulse.swatchbin` | 196x104 / 392x208 | BC7 | Controls/HUDRadioControl.xaml L22, Scenes/Anthem/A_MusicSelect.xaml L93 | 16 XAML refs |
| 342 | `HUD/RadioLogos/Horizon_Wave.swatchbin` | 196x104 / 392x208 | BC7 | Controls/HUDRadioControl.xaml L29, Scenes/Anthem/A_MusicSelect.xaml L117 | 16 XAML refs |
| 343 | `HUD/RadioLogos/Horizon_XS.swatchbin` | 196x112 / 392x224 | BC7 | Controls/HUDRadioControl.xaml L25, Scenes/Anthem/A_MusicSelect.xaml L97 | 16 XAML refs |
| 344 | `HUD/RadioLogos/Hospital_Records.swatchbin` | 185x126 / 370x252 | BC7 | Controls/HUDRadioControl.xaml L26, Scenes/Anthem/A_MusicSelect.xaml L105 | 16 XAML refs |
| 345 | `HUD/RadioLogos/HUD_RadioIcon_Off.swatchbin` | 196x104 / 392x208 | BC7 | Controls/HUDRadioControl.xaml L21 | 8 XAML refs |
| 346 | `HUD/RadioLogos/Streamer_Mode.swatchbin` | 196x104 / 392x208 | BC7 | Controls/HUDRadioControl.xaml L31 | 8 XAML refs |
| 347 | `HUD/RadioLogos/Sub_Pop_black_and_white.swatchbin` | 159x101 / 319x202 | BC7 | Controls/HUDRadioControl.xaml L28, Scenes/Anthem/A_MusicSelect.xaml L109 | 16 XAML refs |
| 348 | `HUD/RadioLogos/Timeless.swatchbin` | 192x102 / 384x205 | BC7 | **none** | - |
| 349 | `HUD/Seismometer.swatchbin` | 216x216 / - | BC7 | **none** | - |
| 350 | `HUD/SkillBarTipGlow.swatchbin` | 36x36 / - | BC7 | Controls/HUDSkillTokenControl.xaml L613 | 9 XAML refs |
| 351 | `HUD/SkillCombos/Combo_Icon_Abominable.swatchbin` | 64x64 / 129x128 | BC7 | Controls/HUDSkillControl.xaml L53 | 9 XAML refs |
| 352 | `HUD/SkillCombos/Combo_Icon_AirbornePass.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L21 | 9 XAML refs |
| 353 | `HUD/SkillCombos/Combo_Icon_Bamboo.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L54 | 9 XAML refs |
| 354 | `HUD/SkillCombos/Combo_Icon_Barrel.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L39 | 9 XAML refs |
| 355 | `HUD/SkillCombos/Combo_Icon_BarrelRoll.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L37 | 9 XAML refs |
| 356 | `HUD/SkillCombos/Combo_Icon_Candy.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L40 | 9 XAML refs |
| 357 | `HUD/SkillCombos/Combo_Icon_Charge.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L41 | 9 XAML refs |
| 358 | `HUD/SkillCombos/Combo_Icon_Corkscrew.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L51 | 9 XAML refs |
| 359 | `HUD/SkillCombos/Combo_Icon_CrashLanding.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L26 | 9 XAML refs |
| 360 | `HUD/SkillCombos/Combo_Icon_Daredevil.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L18 | 9 XAML refs |
| 361 | `HUD/SkillCombos/Combo_Icon_DoubleInfection.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L32 | 9 XAML refs |
| 362 | `HUD/SkillCombos/Combo_Icon_DoubleKing.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L33 | 9 XAML refs |
| 363 | `HUD/SkillCombos/Combo_Icon_EbisuStyle.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L28 | 9 XAML refs |
| 364 | `HUD/SkillCombos/Combo_Icon_FeedMe.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L55 | 9 XAML refs |
| 365 | `HUD/SkillCombos/Combo_Icon_Goal.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L42 | 9 XAML refs |
| 366 | `HUD/SkillCombos/Combo_Icon_HardCharger.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L22 | 9 XAML refs |
| 367 | `HUD/SkillCombos/Combo_Icon_Kangaroo.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L23 | 9 XAML refs |
| 368 | `HUD/SkillCombos/Combo_Icon_KeepUp.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L43 | 9 XAML refs |
| 369 | `HUD/SkillCombos/Combo_Icon_Landscaping.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L34 | 9 XAML refs |
| 370 | `HUD/SkillCombos/Combo_Icon_LoopTheLoop.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L50 | 9 XAML refs |
| 371 | `HUD/SkillCombos/Combo_Icon_LuckyEscape.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L29 | 9 XAML refs |
| 372 | `HUD/SkillCombos/Combo_Icon_Lumberjack.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L46 | 9 XAML refs |
| 373 | `HUD/SkillCombos/Combo_Icon_Prickly.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L44 | 9 XAML refs |
| 374 | `HUD/SkillCombos/Combo_Icon_Showoff.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L27 | 9 XAML refs |
| 375 | `HUD/SkillCombos/Combo_Icon_Shredder.swatchbin` | 64x64 / 129x128 | BC7 | Controls/HUDSkillControl.xaml L56 | 9 XAML refs |
| 376 | `HUD/SkillCombos/Combo_Icon_SideSwipe.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L25 | 9 XAML refs |
| 377 | `HUD/SkillCombos/Combo_Icon_Skillboard.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L47 | 9 XAML refs |
| 378 | `HUD/SkillCombos/Combo_Icon_SkillChain.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L17, Controls/HUDSkillControl.xaml L48 | 18 XAML refs |
| 379 | `HUD/SkillCombos/Combo_Icon_Slingshot.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L30 | 9 XAML refs |
| 380 | `HUD/SkillCombos/Combo_Icon_Snack.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L45 | 9 XAML refs |
| 381 | `HUD/SkillCombos/Combo_Icon_Snowman.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L36 | 9 XAML refs |
| 382 | `HUD/SkillCombos/Combo_Icon_SpeedBoost.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L38 | 9 XAML refs |
| 383 | `HUD/SkillCombos/Combo_Icon_Stuntman.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L19 | 9 XAML refs |
| 384 | `HUD/SkillCombos/Combo_Icon_ThreadingTheNeedle.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L20 | 9 XAML refs |
| 385 | `HUD/SkillCombos/Combo_Icon_Thrill.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L52 | 9 XAML refs |
| 386 | `HUD/SkillCombos/Combo_Icon_Trashman.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L35 | 9 XAML refs |
| 387 | `HUD/SkillCombos/Combo_Icon_TreasureChest.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L49 | 9 XAML refs |
| 388 | `HUD/SkillCombos/Combo_Icon_TriplePass.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L24 | 9 XAML refs |
| 389 | `HUD/SkillCombos/Combo_Icon_UnderTheSea.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L57 | 9 XAML refs |
| 390 | `HUD/SkillCombos/Combo_Icon_WreckingBall.swatchbin` | 64x64 / 128x128 | BC7 | Controls/HUDSkillControl.xaml L31 | 9 XAML refs |
| 391 | `HUD/SkillsLargeGlow.swatchbin` | 256x256 / - | BC7 | Controls/HUDSkillControl.xaml L1072, Controls/HUDSkillControl.xaml L1154, Controls/HUDSkillControl.xaml L1303 +4 | 73 XAML refs |
| 392 | `HUD/Skills_Bar_Outline.swatchbin` | 100x84 / 200x168 | BC7 | Controls/HUDSkillTokenControl.xaml L633 | 9 XAML refs |
| 393 | `HUD/SkillTokenGlow.swatchbin` | 156x156 / 312x312 | BC7 | Controls/HUDSkillTokenControl.xaml L574 | 9 XAML refs |
| 394 | `HUD/SkillTokenIcon.swatchbin` | 108x108 / 216x216 | BC7 | Controls/HUDSkillTokenControl.xaml L564 | 9 XAML refs |
| 395 | `HUD/SkillTokenIcon_Small.swatchbin` | 58x58 / 116x116 | BC7 | Controls/HUDSkillTokenControl.xaml L554 | 9 XAML refs |
| 396 | `HUD/SkillTokenSilhouetteIcon.swatchbin` | 100x100 / 200x200 | BC7 | Controls/HUDSkillTokenControl.xaml L593 | 9 XAML refs |
| 397 | `HUD/Skill_Player_Icon.swatchbin` | 21x28 / 42x56 | BC7 | Controls/HUDSkillControl.xaml L59 | 9 XAML refs |
| 398 | `HUD/Skill_Song_Glow.swatchbin` | 36x36 / - | BC7 | Controls/HUDSkillSongControl.xaml L47 | 9 XAML refs |
| 399 | `HUD/Skill_Song_Icon_Large.swatchbin` | 90x90 / 180x180 | BC7 | Controls/HUDSkillSongControl.xaml L64 | 9 XAML refs |
| 400 | `HUD/Skill_Song_Icon_Small.swatchbin` | 48x48 / 96x96 | BC7 | Controls/HUDRadioControl.xaml L87 | 8 XAML refs |
| 401 | `HUD/Thermal.swatchbin` | 216x216 / - | BC7 | **none** | - |
| 402 | `HUD/TokenMultiplierSheenTexture.swatchbin` | 70x42 / 140x84 | BC7 | Controls/HUDSkillTokenControl.xaml L59 | 9 XAML refs |
| 403 | `HUD/VerticalGradient.swatchbin` | 64x64 / - | BC7 | **none** | - |
| 404 | `HUD/Way_Point.swatchbin` | 216x216 / - | BC7 | **none** | - |

## 7. HUD zips outside `Anthem.zip`

### 7.1 `data_bound/HUD.zip` and `data_bound/Telemetry.zip`

| # | Entry | Low / hires px | Format | Stock XAML references | Our mods |
|---|---|---|---|---|---|
| 0 | `accolades_tick.swatchbin` | 30x30 / 60x60 | BC7 | Resources/Anthem/Shared_Hud.xaml L314 | 8 XAML refs |
| 1 | `CareerProgress/Accolade_Icon_White.swatchbin` | 40x35 / 81x70 | BC7 | **none** | - |
| 2 | `CareerProgress/Accolade_Icon_White_Large.swatchbin` | 57x50 / 114x100 | BC7 | **none** | - |
| 3 | `CareerProgress/Chapter_Progress_Cap_End_Gold.swatchbin` | 4x54 / 8x108 | BC7 | **none** | - |
| 4 | `CareerProgress/Chapter_Progress_Icon_Bg_Gold.swatchbin` | 55x54 / 110x108 | BC7 | **none** | - |
| 5 | `CareerProgress/Prize_Icon.swatchbin` | 43x43 / 87x87 | BC7 | **none** | - |
| 6 | `CareerProgress/Prize_icon_glow.swatchbin` | 68x68 / 137x136 | BC7 | **none** | - |
| 7 | `CareerProgress/Sparkle.swatchbin` | 26x26 / 53x53 | BC7 | **none** | - |
| 8 | `ChallengeType/Chase.swatchbin` | 130x80 / 260x160 | BC7 | Controls/HUDChallengeControl.xaml L104 | 8 XAML refs |
| 9 | `ChallengeType/Stunt_Party_Logo.swatchbin` | 130x80 / 260x160 | BC7 | Controls/HUDChallengeControl.xaml L113 | 8 XAML refs |
| 10 | `Chevron.swatchbin` | 28x16 / 56x32 | BC7 | Controls/HUDStagedAmbientEventControl.xaml L55 | 8 XAML refs |
| 11 | `Chevron_Inner_Stroke.swatchbin` | 28x16 / 56x32 | BC7 | Controls/HUDStagedAmbientEventControl.xaml L56 | 8 XAML refs |
| 12 | `Glow.swatchbin` | 242x70 / 484x140 | BC7 | Resources/Anthem/Shared_Hud.xaml L855 | 8 XAML refs |
| 13 | `HUD_321Background.swatchbin` | 402x287 / 804x574 | BC7 | Controls/HUD321Control.xaml L229 | 8 XAML refs |
| 14 | `HUD_HorizonLine.swatchbin` | 160x160 / 320x320 | BC7 | **none** | - |
| 15 | `HUD_Reticle.swatchbin` | 160x160 / 320x320 | BC7 | **none** | - |
| 16 | `HUD_Reticle_Glow.swatchbin` | 180x180 / 360x360 | BC7 | **none** | - |
| 17 | `StuntParty/Notification_StuntParty.swatchbin` | 150x110 / 300x220 | BC7 | **none** | - |
| 18 | `StuntParty/Notification_StuntParty_Backing.swatchbin` | 150x150 / 300x300 | BC7 | Controls/HUDRivalsEverywhereControl.xaml L991, Controls/HUDStuntPartyProgressControl.xaml L117 | 16 XAML refs |
| 19 | `Voiceover_Icons/Amy.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L377 | 9 XAML refs |
| 20 | `Voiceover_Icons/Ashley.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L381 | 9 XAML refs |
| 21 | `Voiceover_Icons/Darius.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L379 | 9 XAML refs |
| 22 | `Voiceover_Icons/Hayley.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L383 | 9 XAML refs |
| 23 | `Voiceover_Icons/Helena.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L368 | 9 XAML refs |
| 24 | `Voiceover_Icons/Isabel.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L378 | 9 XAML refs |
| 25 | `Voiceover_Icons/Isamu.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L373 | 9 XAML refs |
| 26 | `Voiceover_Icons/Jordan.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L369 | 9 XAML refs |
| 27 | `Voiceover_Icons/Keiko.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L370 | 9 XAML refs |
| 28 | `Voiceover_Icons/Keira.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L382 | 9 XAML refs |
| 29 | `Voiceover_Icons/LarryChen.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L384 | 9 XAML refs |
| 30 | `Voiceover_Icons/Mei.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L367 | 9 XAML refs |
| 31 | `Voiceover_Icons/Midori.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L372 | 9 XAML refs |
| 32 | `Voiceover_Icons/Nico.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L375 | 9 XAML refs |
| 33 | `Voiceover_Icons/Radio_VO_Icon.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L362 | 9 XAML refs |
| 34 | `Voiceover_Icons/Robert.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L374 | 9 XAML refs |
| 35 | `Voiceover_Icons/Scott.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L376 | 9 XAML refs |
| 36 | `Voiceover_Icons/Warren.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L380 | 9 XAML refs |
| 37 | `Voiceover_Icons/Yuji.swatchbin` | 68x68 / 136x136 | BC7 | Scenes/Anthem/A_NotificationLayer.xaml L371 | 9 XAML refs |
| 0 | `Friction_Tire.swatchbin` | 231x231 / 463x463 | BC7 | Scenes/Anthem/A_Telemetry.xaml L1522, Scenes/Anthem/A_Telemetry.xaml L1546, Scenes/Anthem/A_Telemetry.xaml L1567 +1 | 84 XAML refs |
| 1 | `SteeringIndicator.swatchbin` | 62x34 / 125x69 | BC7 | Scenes/Anthem/A_Telemetry.xaml L1475 | 21 XAML refs |
| 2 | `SteeringRange.swatchbin` | 218x141 / 437x283 | BC7 | Scenes/Anthem/A_Telemetry.xaml L1460 | 21 XAML refs |
| 3 | `TelemetryAcceleration.swatchbin` | 543x543 / 1086x1086 | BC7 | Scenes/Anthem/A_Telemetry.xaml L1761 | 21 XAML refs |
| 4 | `TelemetryDamage_AeroFront.swatchbin` | 235x71 / 470x142 | BC7 | Scenes/Anthem/A_Telemetry.xaml L32 | 21 XAML refs |
| 5 | `TelemetryDamage_AeroRear.swatchbin` | 235x71 / 470x142 | BC7 | Scenes/Anthem/A_Telemetry.xaml L34 | 21 XAML refs |
| 6 | `TelemetryDamage_BodyLeft.swatchbin` | 40x198 / 80x396 | BC7 | Scenes/Anthem/A_Telemetry.xaml L46 | 21 XAML refs |
| 7 | `TelemetryDamage_BodyRight.swatchbin` | 40x198 / 80x396 | BC7 | Scenes/Anthem/A_Telemetry.xaml L48 | 21 XAML refs |
| 8 | `TelemetryDamage_BrakeLeft.swatchbin` | 18x60 / 36x120 | BC7 | Scenes/Anthem/A_Telemetry.xaml L38 | 21 XAML refs |
| 9 | `TelemetryDamage_BrakeRight.swatchbin` | 18x60 / 36x120 | BC7 | Scenes/Anthem/A_Telemetry.xaml L40 | 21 XAML refs |
| 10 | `TelemetryDamage_Outline.swatchbin` | 398x584 / 796x1168 | BC7 | Scenes/Anthem/A_Telemetry.xaml L2376 | 21 XAML refs |
| 11 | `TelemetryDamage_SuspensionLeft.swatchbin` | 25x105 / 50x210 | BC7 | Scenes/Anthem/A_Telemetry.xaml L42 | 21 XAML refs |
| 12 | `TelemetryDamage_SuspensionRight.swatchbin` | 25x105 / 50x210 | BC7 | Scenes/Anthem/A_Telemetry.xaml L44 | 21 XAML refs |
| 13 | `TelemetryDamage_Tire.swatchbin` | 38x92 / 77x185 | BC7 | Scenes/Anthem/A_Telemetry.xaml L36 | 21 XAML refs |
| 14 | `TelemetryHeat_Outline.swatchbin` | 98x174 / 196x349 | BC7 | Scenes/Anthem/A_Telemetry.xaml L1999, Scenes/Anthem/A_Telemetry.xaml L2051, Scenes/Anthem/A_Telemetry.xaml L2110 +1 | 84 XAML refs |
| 15 | `TelemetrySuspension_Left.swatchbin` | 38x138 / 76x277 | BC7 | Scenes/Anthem/A_Telemetry.xaml L1630, Scenes/Anthem/A_Telemetry.xaml L1664 | 42 XAML refs |
| 16 | `TelemetrySuspension_Right.swatchbin` | 38x138 / 76x277 | BC7 | Scenes/Anthem/A_Telemetry.xaml L1704, Scenes/Anthem/A_Telemetry.xaml L1737 | 42 XAML refs |
| 17 | `TelemetryTires_Left.swatchbin` | 137x174 / 274x349 | BC7 | Scenes/Anthem/A_Telemetry.xaml L1796, Scenes/Anthem/A_Telemetry.xaml L1836 | 42 XAML refs |
| 18 | `TelemetryTires_Right.swatchbin` | 137x174 / 274x349 | BC7 | Scenes/Anthem/A_Telemetry.xaml L1881, Scenes/Anthem/A_Telemetry.xaml L1920 | 42 XAML refs |

### 7.2 Eliminator HUD labels (`data_bound/Eliminator.zip!HUD_Label/`)

| # | Entry | Low / hires px | Format | Stock XAML references | Our mods |
|---|---|---|---|---|---|
| 29 | `HUD_Label/DriverLabel_LevelBack.swatchbin` | 301x165 / 602x330 | BC7 | Scenes/Anthem/AR_OpponentLabel.xaml L351 | 11 XAML refs |
| 30 | `HUD_Label/DriverLabel_lvl1.swatchbin` | 320x320 / 640x640 | BC7 | Resources/Anthem/Shared_Eliminator.xaml L103 | 8 XAML refs |
| 31 | `HUD_Label/DriverLabel_lvl10.swatchbin` | 320x320 / 640x640 | BC7 | Resources/Anthem/Shared_Eliminator.xaml L112 | 8 XAML refs |
| 32 | `HUD_Label/DriverLabel_lvl2.swatchbin` | 320x320 / 640x640 | BC7 | Resources/Anthem/Shared_Eliminator.xaml L104 | 8 XAML refs |
| 33 | `HUD_Label/DriverLabel_lvl3.swatchbin` | 320x320 / 640x640 | BC7 | Resources/Anthem/Shared_Eliminator.xaml L105 | 8 XAML refs |
| 34 | `HUD_Label/DriverLabel_lvl4.swatchbin` | 320x320 / 640x640 | BC7 | Resources/Anthem/Shared_Eliminator.xaml L106 | 8 XAML refs |
| 35 | `HUD_Label/DriverLabel_lvl5.swatchbin` | 320x320 / 640x640 | BC7 | Resources/Anthem/Shared_Eliminator.xaml L107 | 8 XAML refs |
| 36 | `HUD_Label/DriverLabel_lvl6.swatchbin` | 320x320 / 640x640 | BC7 | Resources/Anthem/Shared_Eliminator.xaml L108 | 8 XAML refs |
| 37 | `HUD_Label/DriverLabel_lvl7.swatchbin` | 320x320 / 640x640 | BC7 | Resources/Anthem/Shared_Eliminator.xaml L109 | 8 XAML refs |
| 38 | `HUD_Label/DriverLabel_lvl8.swatchbin` | 320x320 / 640x640 | BC7 | Resources/Anthem/Shared_Eliminator.xaml L110 | 8 XAML refs |
| 39 | `HUD_Label/DriverLabel_lvl9.swatchbin` | 320x320 / 640x640 | BC7 | Resources/Anthem/Shared_Eliminator.xaml L111 | 8 XAML refs |
| 40 | `HUD_Label/ELIM_TargetPrompt.swatchbin` | 158x158 / 316x316 | BC7 | **none** | - |
| 41 | `HUD_Label/H2H_Target.swatchbin` | 256x256 / 512x512 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L887 | 8 XAML refs |
| 42 | `HUD_Label/H2H_Unavailable.swatchbin` | 256x256 / 512x512 | BC7 | Resources/Anthem/Shared_CarLabel.xaml L889 | 8 XAML refs |

### 7.3 Speedometer zips

The digit, needle and number pictures of the three speedometer styles. Per-entry rows are in `data/texture-index.tsv`.

| Zip | Entries | Sizes (low-res, count) | Entries with a literal stock reference | Referencing files (refs) |
|---|---|---|---|---|
| `data_bound/Speedo_Analogue.zip` | 90 | 100x100 (32), 18x18 (31), 54x34 (15), 60x93 (9), 61x93 (1), 62x23 (1) ... | 87 | Controls/HUDSpeedometerControl.xaml (87) |
| `data_bound/Speedo_Digital.zip` | 72 | 68x68 (45), 54x32 (15), 70x106 (10), 44x23 (2) | 62 | Controls/HUDSpeedometerControl.xaml (62) |
| `data_bound/Speedo_Electric.zip` | 78 | 20x14 (30), 25x30 (16), 60x93 (9), 345x320 (6), 16x24 (6), 34x98 (5) ... | 78 | Controls/HUDSpeedometerControl.xaml (78) |

## 8. `data_bound/Horizon_Map.zip` by folder

1,017 entries: the atlas sheets, the single-file icons of section 3.10, region art, filters and map legends.
"Overridden by our mods" is dominated by VCCC-MapIcons-Mono, which ships greyed copies of the `icons/MapIcons/` files.

| Folder in `data_bound/Horizon_Map.zip` | Entries | Literal stock XAML refs | Map XML refs | Overridden by our mods (loose) |
|---|---|---|---|---|
| `(root)` | 2 | 0 | 2 | 0 |
| `filters/default/` | 39 | 0 | 0 | 0 |
| `filters/deuteranopia/` | 40 | 0 | 0 | 0 |
| `filters/protanopia/` | 40 | 0 | 0 | 0 |
| `filters/tritanopia/` | 40 | 0 | 0 | 0 |
| `icons/MapIcons/` | 40 | 1 | 40 | 40 |
| `icons/MapIcons/CampaignObjective/` | 9 | 1 | 8 | 9 |
| `icons/MapIcons/CommunityGiftEvents/` | 2 | 0 | 2 | 2 |
| `icons/MapIcons/FestivalSites/` | 2 | 0 | 2 | 2 |
| `icons/MapIcons/Finales/` | 18 | 0 | 18 | 18 |
| `icons/MapIcons/HideSeek/` | 4 | 3 | 3 | 4 |
| `icons/MapIcons/HorizonLife/` | 12 | 0 | 12 | 12 |
| `icons/MapIcons/HorizonStories/` | 19 | 0 | 19 | 19 |
| `icons/MapIcons/Landmarks/` | 68 | 0 | 68 | 68 |
| `icons/MapIcons/Loc/` | 175 | 0 | 7 | 175 |
| `icons/MapIcons/Milestones/` | 9 | 0 | 7 | 9 |
| `icons/MapIcons/PRStunts/` | 27 | 0 | 24 | 27 |
| `icons/MapIcons/PhotoChallenges/` | 2 | 0 | 2 | 2 |
| `icons/MapIcons/PlayerHouse/` | 6 | 0 | 6 | 6 |
| `icons/MapIcons/PlaygroundGames/` | 3 | 0 | 3 | 3 |
| `icons/MapIcons/RaceEvents/` | 36 | 0 | 35 | 36 |
| `icons/MapIcons/Rush/` | 15 | 0 | 15 | 15 |
| `icons/MapIcons/SeeItDriveIt/` | 7 | 0 | 6 | 7 |
| `icons/MapIcons/Showcases/` | 10 | 0 | 10 | 10 |
| `icons/MapIcons/Super7/` | 4 | 0 | 3 | 4 |
| `icons/MapIcons/TreasureHunt/` | 4 | 0 | 4 | 4 |
| `masks/` | 1 | 0 | 0 | 0 |
| `pins/` | 102 | 7 | 0 | 0 |
| `pins/Arena_Icons/` | 3 | 0 | 0 | 0 |
| `pins/CampaignProgress/` | 12 | 4 | 0 | 0 |
| `pins/CommunityGiftEvents/` | 2 | 0 | 0 | 0 |
| `pins/Event_Icons/` | 56 | 0 | 0 | 0 |
| `pins/Finale_Icons/` | 15 | 0 | 0 | 0 |
| `pins/Forzathon_Icons/` | 5 | 0 | 0 | 0 |
| `pins/Header_Pictures/` | 4 | 4 | 0 | 0 |
| `pins/PRStunts_Icons/` | 42 | 0 | 0 | 0 |
| `pins/Seasonal/` | 20 | 19 | 0 | 0 |
| `pins/Seasonal_Icons/` | 14 | 0 | 0 | 0 |
| `pins/Showcase_Icons/` | 8 | 0 | 0 | 0 |
| `pins/Stories_Icons/` | 17 | 0 | 0 | 0 |
| `pins/TopPictures/` | 23 | 0 | 0 | 0 |
| `pins/Undiscovered_Icon/` | 12 | 0 | 0 | 0 |
| `pins/Wristbands/` | 7 | 7 | 0 | 0 |
| `regions/` | 1 | 0 | 0 | 0 |
| `regions/Mascots/` | 18 | 0 | 18 | 0 |
| `regions/TopHeaderImages/` | 10 | 10 | 0 | 0 |
| `regions/TypeIcons/` | 12 | 12 | 0 | 0 |

## 9. All UI texture zips

The per-zip table with sheet pages is in 1.2. Summary: 12,616 of 15,123 low-res entries have no literal stock XAML or map XML reference. Zero literal references does not mean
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

- texture-looking strings in stock XAML/XML outside `MapProfiles/`: 2,523 in 221 files
- resolved to a shipped entry: 2,334 (1,817 distinct textures)
- full path that names no shipped entry: 152 (144 distinct)
- fragment without a `Textures/` folder (suffix, file name or comment): 37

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

| Folder named (case folded) | References |
|---|---|
| `data_bound/pdlc2` | 69 |
| `data_bound/pdlc1` | 25 |
| `data_bound/series32` | 11 |
| `data_bound/devimages` | 6 |
| `data_bound/festivalpass` | 6 |
| `data_bound/debugonly` | 4 |
| `data_bound/replay_icons` | 4 |
| `data_bound/influencethreads` | 4 |
| `data_bound/event_blueprint` | 4 |
| `data_bound/accoladesicons` | 3 |
| `data_bound/series5` | 3 |
| `anthem/hud` | 2 |
| `data_bound/showcase_flyer` | 2 |
| `data_bound/creativehub` | 2 |
| `data_bound/opusisland` | 1 |
| `anthem/touge` | 1 |
| `data_bound/collectioncampaign` | 1 |
| `data_bound/series6` | 1 |
| `data_bound/inworldleaderboard` | 1 |
| `data_bound/pausemenu_images` | 1 |
| `anthem/a_photomode_customflyerbackground` | 1 |

Every reference, with file, line, the resolved zip and entry, size and format, is in `data/texture-xaml-refs.tsv`;
`cut-content-ui.md` keeps its own list of live references to textures that are not shipped (187 there; the two
scripts do not count references the same way).

## 11. Our mods

- Our XAML (theme folders, minimap `UI.zip` copies, 32 mods with any texture reference) names
  0 texture paths that stock does not already name: every texture our XAML uses is a stock texture or a
  loose override of one.
- Loose texture overrides per mod (files under `mods/<Mod>/mediapc|media/UI/Textures/`, keyed like the stock entries;
  a hires file is one under `HiRes/`). VCCC-MapHD (retired) ships 4 x 256 tiles `Map_Brio_<Season>/4-x-y.swatchbin`, a
  level 4 that stock does not have, plus its own `MapProfileBrioHud.xml`; those files add entries rather than replace
  any, so they count 0 in the zip tables of section 1.2:

| Mod | Loose low-res textures | Loose hires textures |
|---|---|---|
| `VCCC-CarArrow` | 1 | 1 |
| `VCCC-MapHD` | 1024 | 0 |
| `VCCC-MapIcons-Mono` | 470 | 470 |
| `VCCC-Minimap` | 30 | 31 |
| `VCCC-Minimap-CarSprite` | 30 | 31 |
| `VCCC-Minimap-Classic` | 28 | 29 |
| `VCCC-Minimap-Hidden` | 29 | 30 |
| `VCCC-Minimap-NorthUp` | 29 | 30 |
| `VCCC-Minimap-Silver` | 29 | 30 |
| `VCCC-Minimap-Yesterday` | 28 | 29 |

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
