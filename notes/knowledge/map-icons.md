# Map rendering part 2: vehicles, players, icons and filters

Reference for the vector map renderer's icon layer in `media/UI.zip` -> `MapProfiles/` (stock copy extracted to `work/stock/UI/MapProfiles`, stock `UI.zip` dated 2026-11-03). It covers how player and NPC vehicles reach the minimap, the pause map and the edge arrows: the tag vocabulary the game attaches to map elements, the filter grammar, groups and symbolizers, icon atlases, transforms, sizes, colours, sort order, visibility ranges and animations. The last sections compare our minimap builds (`mods/VCCC-Minimap/mediapc/UI.zip` and its Git history) with stock and explain the player pop-in / vanish reports in filter terms.

Scripts and raw outputs behind every count: `work/knowledge_x/map-icons/` (`vocab.py` tag and element census, `groups.py` group dump, `evalgrp.py` filter evaluator, `sheet.py` atlas decoder; outputs `vocab_stock.txt`, `vehicle_groups_stock.txt`, `hud_sort_orders_stock.txt`, `*_grid.png`). Line numbers are 1-based lines in the stock file. "(guess)" marks anything not read directly from a file or confirmed in game.

A loose override of any file below goes to `mediapc/UI/MapProfiles/...`; our builds instead ship a whole `mediapc/UI.zip` (zip rule: a same-named archive in `mediapc` replaces the whole stock archive).

## Counts at a glance

| Item | Count | Source |
|---|---|---|
| XML files under `MapProfiles/` | 67 (16 profile files + 51 includes) | `ls` |
| Files that are not well-formed XML | 1: `MapIncludeDebugBackgroundTileLayout.xml` (line 4 col 14) | expat, `vocab.py` |
| `<Profile>` blocks | 24 in 16 files | `vocab.py` |
| `<Group>` elements | 514 (333 named); the malformed debug include holds 2 more groups (L101, L109) that a parser never reaches, so a regex count gives 516 | `vocab.py`, re-count with expat and regex |
| `<Symbolizer>` elements | 638 (314 with an explicit `type`, 119 of them `icon`; 324 reference a symbolizer template via `resource_key`) | `vocab.py` |
| `<Filter>` / `<NotFilter>` / `<AndFilter>` / `<OrFilter>` / `<ResourceFilter>` / `<InverseFilter>` | 1600 / 209 / 616 / 192 / 240 / 8 | `vocab.py` |
| `<Resource>` elements | 1560 | `vocab.py` |
| Distinct tag keys used in Filter/NotFilter | 85 (plus `road_level` via `CloneGroup`, `MapIncludeHudRoads.xml` L50) | `vocab_stock.txt` |
| Distinct `type` values | 233 (700 live Filter/NotFilter uses; 706 if the 6 uses inside XML comments are counted) | regex over all 67 files, with and without comments |
| Vehicle element types | 9 (`vehicle`, `vehicle_local_player`, `copter_local_player`, `vehicle_out_of_shard`, `vehicle_out_of_universe`, `vehicle_player_remote`, `vehicle_showcase`, `vehicle_showcase_red_team`/`_blue_team`) | same |
| Groups in `MapIncludeHudVehicles.xml` / `MapIncludeMainVehicles.xml` / `MapIncludeHUDAnchoredItems.xml` | 10 / 8 / 7 | `grep -c 'Group name'` |
| Atlas location resources (`pos_*`) in `mapincludeatlaslocations.xml` | 385 elements, 384 distinct keys (293 of them single-file icons with `filepath=`). 18 of them (mascots, L262-279) are written `Key=`, so a search for lowercase `key="pos_` finds only 367. `pos_finale_shadow` is defined twice: atlas cell (0,4) at L173 and a single file at L363 | grep (both key spellings) |
| Symbolizers in the stock HUD profile (all includes) | 370 | `hud_sort_orders_stock.txt` |
| Game exe strings (for code-side tag names) | not readable: `forzahorizon6.exe` open fails with permission denied (Xbox app protection) | `exestr.py` attempt |

## 1. Which XAML draws which profile

| XAML (stock `UI.zip`) | Line | `MapProfile=` | View controller |
|---|---|---|---|
| `Controls/HUDAnnaControl.xaml` | 1664 | `hud` (MapId `default`) | `MapViewControllerTrackingMiniMap` `MiniMapView` (L1648, `IsRotatedToCarHeading="true"`) |
| `Controls/HUDAnnaControl.xaml` | 1692 | `hud_anchored_items` | `MapViewControllerTrackingMiniMapAnchoring` `MiniMapAnchoredItemsView` (L1674), same camera values, plus `ViewportExtentTop/Bottom` |
| `Scenes/Anthem/A_PauseMenu.xaml` | 95 | `{Binding ActiveMapProfile}` (page property) | pause map |
| `Scenes/Anthem/A_Map.xaml` | 677 | `{Binding MapProfile}` | world map |
| `Resources/Anthem/Global_KitParts.xaml` | 3331 | `polystats` | debug |
| `Scenes/Anthem/A_Telemetry.xaml` | 1527, 1551, 1572, 1594 / 1765 | `frictioncircle` / `accelgraph` | telemetry graphs (same renderer) |
| `Scenes/Anthem/A_TuningOptions.xaml` | 933 | `geargraph` | tuning graph |
| `Scenes/Anthem/A_SelectUpgradePart.xaml` | 1074 | `upgradegraph_akz` | upgrade graph |
| `Scenes/Anthem/A_BenchmarkResults.xaml` | 598 | `benchmark` | benchmark graph |

The HUD XAML always names `hud` and `hud_anchored_items`. Profiles `eliminator_hud`, `hide_seek_hud`, `eliminator_hud_anchored_items` and `hide_seek_hud_anchored_items` exist (`MapProfileEliminator.xml` L95/L224, `MapProfileHideSeek.xml` L80/L193), so the game switches profile names in code during those modes (guess).

## 2. Profiles and their include sets

`{colorblindmode}` in an include path is replaced by `Default`, `Deuteranopia`, `HighContrast`, `Protanopia` or `Tritanopia` (five files each exist for the normal, Eliminator and Hide & Seek sets); `{active_season}` by `Spring|Summer|Autumn|Winter` (`MapIncludeSharedResources.xml` L3). Include file names are matched without case (`MapIncludeAtlasLocations.xml` is included, the file is `mapincludeatlaslocations.xml`). Counts below come from walking the include closure with `Default` / `Summer`. Group counts leave out groups inside `<Debug>` blocks (e.g. `zones_debug`, `cursor_bounds`, `view_bounds` at `MapProfileBrio.xml` L57-90); counting those too gives brio 383, eliminator 141, hide_seek 120, hide_seek_pause 47, hide_seek_pre_game 106.

| Profile (file) | `MapProfileType` | Includes | Groups | Vehicle include |
|---|---|---|---|---|
| `hud` (`MapProfileBrioHud.xml`) | hud | 21 | 302 | `MapIncludeHudVehicles.xml` |
| `hud_anchored_items` (`MapProfileHudAnchoredItems.xml`) | hud | 6 | 7 | `MapIncludeHUDAnchoredItems.xml` |
| `brio_pause` (`MapProfileBrioPause.xml`) | pause | 22 | 305 | `MapIncludeMainVehicles.xml` |
| `brio` (`MapProfileBrio.xml`) | main | 24 | 380 | `MapIncludeMainVehicles.xml` |
| `eliminator` / `eliminator_hud` / `eliminator_pause` | main / hud / pause | 13 / 12 / 12 | 138 / 131 / 67 | Main / **Hud** / Main |
| `hide_seek` / `hide_seek_hud` / `hide_seek_pause` / `hide_seek_pre_game` | main / hud / pause / main | 11 / 10 / 10 / 10 | 117 / 110 / 46 / 105 | Main / **Hud** / Main / none |
| `*_hud_anchored_items` (Eliminator, Hide & Seek) | hud | 6 | 7 | `MapIncludeHUDAnchoredItems.xml` |
| `map_prerace`, `map_isolated`, `route_isolated` | none | 4 / 5 / 4 | 4 / 14 / 3 | none (route previews) |
| `test` (`MapProfileTest.xml`) | none | 16 | 263 | `MapIncludeMainVehicles.xml` (L599) |
| `brio_map_cache` (`MapProfileBrio.xml` L110) | none | 2 | 1 | none |
| graph profiles (`accelgraph`, `benchmark`, `frictioncircle`, `geargraph`, `polystats`, `upgradegraph_akz`) | none | 0 | 2-4 each | none |

Consequences for mods:
- `MapIncludeHudVehicles.xml` also renders the HUD minimap in Eliminator and Hide & Seek (`MapProfileEliminator.xml` L131, `MapProfileHideSeek.xml` L115), but those profiles load `MapIncludeEliminatorColorblindMode*.xml` / `MapIncludeHideSeekColorblindMode*.xml` instead of `MapIncludeColorblindMode*.xml`, so `atlas_texture` becomes `EliminatorMapIconSheet` / `HideSeekMapIconSheet` (`MapIncludeEliminatorColorblindModeDefault.xml` L40, `MapIncludeHideSeekColorblindModeDefault.xml` L36) and route colours edited only in `MapIncludeColorblindModeDefault.xml` do not apply there.
- `MapIncludeMainVehicles.xml` feeds the world map, the pause map and the Eliminator / Hide & Seek main and pause maps.
- Colour edits made only in `...ColorblindModeDefault.xml` vanish for anyone using a colour-blind setting.
- No group name repeats inside one profile except `background` (pause profiles) and `route` (Eliminator profiles); every group has at most one top-level filter child (closure walk).

## 3. Data model

```
map element (from game code)  --tags-->  Group filter  --match-->  every Symbolizer in that Group draws
                                                               Symbolizer = type + transforms + atlas cell + colours + animations
Resources (ResourceGroup)  = named values, filters, colour/size/position switches, symbolizer templates
```

| Concept | Syntax | Notes and evidence |
|---|---|---|
| Group | `<Group name="...">` symbolizers + one filter element | Name is optional (181 unnamed). Filter-less groups (`vehicle icon group`, `BrioHud` L3) only hold a `type="group"` layer symbolizer. |
| Symbolizer | `<Symbolizer type="icon" sort_order="180" sort_group="vehicle" name="..." profile_type_restriction="main">` | 33 types seen (`vocab_stock.txt`). `profile_type_restriction` on a symbolizer (25 uses) limits it to listed profile types, e.g. `main_pulse` (`MainVehicles` L160, `main`). `wait_for_load` seen 4 times. |
| Symbolizer template | `<Resource key="symbolizermilestone" type="icon" sort_order="350" ...>` children; used as `<Symbolizer resource_key="symbolizermilestone">` with extra children | `SharedResources` L888-904; 324 symbolizers use `resource_key`. Children added at the use site extend the template (e.g. `TextureAtlas` in `BackgroundAnnotations` L145-147). |
| ResourceGroup | `<ResourceGroup profile_type_restriction="hud" profile_track_restriction="brio">` | 45 / 28 uses. A key defined in an unrestricted group and again in a restricted group takes the restricted value in that profile type: `all_sunrise_dynamic_size_4x4` = 54 (L29), 75 in pause (L785), 40 in hud (L812). One stock typo `profile_track_restruction` (`MapIncludeRoutes.xml` L22) makes that group unrestricted or ignored (guess). |
| Switch resource | `<Resource key="k"><DefaultValue .../><Value ...>filter</Value>...</Resource>` | Value children carry a filter evaluated against the element being drawn. 72 DefaultValue, 239 Value. Stock ordering puts the specific case before the general one (e.g. `local_player_pg_foreground_color` L12-47: infected+team_infected before plain infected), which suggests first matching Value wins (guess, open question 1). |
| Value payloads | `resource_key=` (195), `value=` (19), `x= y=` (16), `r g b a` (9), `z` (2), `factor` (1) | A Value can point to another resource (`resource_key`), so colours, sizes, atlas positions and slot grids are all switchable per element. |
| Filter resource | `<Resource key="is_infected"><AndFilter>...</AndFilter></Resource>` | Referenced by `<ResourceFilter resource_key>` (240) or `<AndFilter resource_key>` / `<NotFilter resource_key>` (72 AndFilter). |
| Key attribute case | `key=` 1462, `Key=` 98 on `<Resource>`; `value=` 1568, `Value=` 32 on `<Filter>` | Both spellings are in stock and in use (Hide & Seek filters use `Value=`), so attribute names are read without case (guess). |

## 4. Filter grammar

| Element | Form | Meaning |
|---|---|---|
| `<Filter tag="k" value="v"/>` | 1600 | element tag `k` equals `v` |
| `<NotFilter tag="k" value="v"/>` | 207 with `tag` | tag `k` is not `v`. A missing tag counts as "not v" (guess; this is what makes NotFilter-only branches act as catch-alls, section 12) |
| `<NotFilter>children</NotFilter>` | 2 | NOT of the AND of the children (`HudVehicles` L478-483, `MainVehicles` L332-338) |
| `<AndFilter>` / `<OrFilter>` | 616 / 192 | all / any of the children |
| `<AndFilter resource_key="x"/>`, `<ResourceFilter resource_key="x"/>` | 72 / 240 | the filter stored in resource `x` |
| `<InverseFilter>` | 8 | negation wrapper (`MainBucketList` L294, L330; `MainCampaign` L271, L759; `MainGenericTags` L358, L414, L470, L518) |
| `<Filter tag="custom_type" value=""/>` | 3 | empty value; matches player houses with no custom type (`MainAmbientGameplay` L1150, L1162, L1173) |
| `<CloneGroup base_filter_tag base_filter_value>` + `<CloneEntry new_filter_value sort_offset>` + `<UseForCloning/>` | 2 / 8 / 2 | copies groups with a different filter value and sort offset (road levels `lower`/`low`/`high`/`higher`, offsets -2..2: `HudRoads` L50-55, L150; `MainRoads` L56-61, L155) |

## 5. Tag vocabulary

Counts are `Filter uses / NotFilter uses` over all 67 files (`vocab_stock.txt`). Meanings are guessed from names and the groups that use them unless stated.

### 5.1 Tags that matter for vehicles and players

| Tag | Values (Filter/NotFilter uses) | Meaning / where |
|---|---|---|
| `type` | `vehicle` (10/0), `vehicle_local_player` (5/2), `copter_local_player` (2/0), `vehicle_out_of_shard` (3/0), `vehicle_out_of_universe` (2/0), `vehicle_player_remote` (1/0), `vehicle_showcase` (1/0), `vehicle_showcase_red_team` (1/0), `vehicle_showcase_blue_team` (1/0) | Element kind. Remote players and AI are both `vehicle`; `car_controller_state` separates them. `vehicle_player_remote` appears only in `HUDAnchoredItems` L19. |
| `car_controller_state` | `human` (8/0), `ai` (2/0) | Player vs NPC driver. |
| `friend_state` | `friends` (4/1), `not_friends` (2/0) | Platform friend. |
| `car_state` | `convoy` (4/3), `convoy_race_opponent` (6/3), `race_opponent` (4/0), `eliminator_current_h2h_opponent` (3/0), `eliminator_h2h_in_progress` (1/0), `hide_seek_hider` (3/4), `hide_seek_seeker` (4/0), `showcase` (0/2) | Per-car role. `convoy` = in your convoy (group). |
| `game_state` | `free_roam` (3/0), `race` (5/0), `race_encounter` (4/0), `rivals` (3/0), `copter_mode` (7/0), `eliminator` (10/11), `hide_seek` (11/7), `multiplayer_building` (1/0), `flag_rush` (9/1), `team_flag_rush` (4/1), `infected` (6/1), `team_infected` (15/1), `king` (5/1), `team_king` (6/1), `team_race` (5/1) | 15 values. There is no `game_state=estate`; the word `estate` appears in stock map data only as `custom_type=estate` on player-house icons (`MainAmbientGameplay` L1185, L1197, L1208) and in three `pos_house_estate_*` atlas keys. |
| `local_player_game_state` | `free_roam` (3/0) | The local player's state, read on other elements (out-of-shard / out-of-universe groups). |
| `local_player_network_session` | `eliminator` (2/0) | Local player's session kind. |
| `universe_state` | `not_visible` (3/0) | Element is in a universe the local player cannot see. |
| `in_visible_universe` | `false` (1/0) | Used only on `vehicle_out_of_universe` (`HUDAnchoredItems` L160). |
| `label_state` | `in_range` (1/0) | Car is within name-tag (label) range; gates the free-roam edge arrows (`HUDAnchoredItems` L26). |
| `link_skill_state` | `link_skill_base`, `_great`, `_awesome`, `_ultimate` (5/0 each) | ForzaLink skill chain with that player. Drives the star and flash symbolizers (`HudVehicles` L99-115, L425-448). |
| `is_in_world_car` | `true` (0/1) | NPC cars that belong to the open world; stock hides them (`HudVehicles` L407). Commit 86985b6 added a group for these cars (`is_in_world_car=true` + `car_controller_state=ai` + `free_roam`); my notes say it drew nothing in game and was switched off. So open-world traffic is probably not sent as map elements, or not with that tag set (guessed from one in-game test). |
| `tag_state`, `local_player_tag_state` | `it`, `not_it`, `expired_it` | Infected / King modes. |
| `team_state`, `team_role`, `is_local_player_team` | `team_0`, `team_1` / `attacker`, `defender` / `true` | Team modes. |
| `flag_state`, `local_player_flag_state` | `flag_0`..`flag_4`, `no_flag` | Flag Rush. |
| `is_local_player_hider`, `is_player_hider`, `is_seeker_broken`, `is_pinged`, `can_hider_see_seekers`, `is_target_destination_active`, `is_hider_spawn`, `is_hider_start_position`, `pickup_team` | `true`/`false`; `hider`/`seeker`/`shared` | Hide & Seek. |

Not present anywhere in map data: convoy leader, convoy order or index, distance to the local player, speed, player level, car class, crew/club membership.

### 5.2 All other tag keys (non-vehicle)

| Key | Values |
|---|---|
| `Isolated` | arena, circuit, p2p |
| `accel`, `currentpower`, `currenttorque`, `upgradedpower`, `upgradedtorque`, `friction`, `gear`, `redline`, `zonepeak`, `gets`, `wants`, `history` | same as key (graph profiles) |
| `data` | avg_fps, cpu_render, cpu_sim, gpu |
| `compare`, `stats` | fill, stroke |
| `accolade_state` | AllComplete, true |
| `active_events_state` | has_active_events |
| `blueprint_state` | Xblueprint |
| `championship` | active, not_active |
| `choice_index` | 0, 1, 2 |
| `collected_state` | collected, not_collected |
| `cursor` | cursor, hotspot |
| `custom_route_creator_mode` | CreateRoute |
| `custom_type` | "" (empty), estate |
| `discovery_state` | discovered |
| `evolving_world_road_type`, `road_type` | a, b, bottom_layer_road, bridge, dirt, freeway, raised_road, shortcut, trail (+ evolving_world for road_type) |
| `festival_outpost_type` | CrossCountryOutpost, DirtRacingOutpost, LegendIslandOutpost, MainOutpost, PRStuntOutpost, RoadRacingOutpost, StreetRacingOutpost |
| `horizon_chase_theme` | 0 |
| `horizon_rush_type` | Rush_Docks, Rush_Rocket, Rush_Ski |
| `identity` | z (always added by code, per the comment in `MapProfileBrioHud.xml` L110-111; used by the fog-of-war group L103-113) |
| `increase_sort_priority` | true |
| `inner_races` | all_complete, any_complete |
| `is_blueprint`, `is_blueprint_only_route`, `is_evolving_world`, `is_milestone`, `is_tunnel`, `stunt_party_mode`, `touchdown_ramp`, `test_drive_in_cooldown` | true / false |
| `milestone_event_type` | Horizon_Invitational, Horizon_Legend |
| `never` | never |
| `progress_state` | activated, bronze, champions_series, complete, complete_elite_series, complete_exhibition, complete_seasonal_championship, exhibition, finished, finished_exhibition, gold, home, new, new_elite_series, new_seasonal_championship, no_medal, owned, silver |
| `progression_thread` | 23 values (asphalt_series ... touge_series) |
| `prompt_lock` | locked |
| `race_type` | 21 values (CrossCountry ... goliath) |
| `region_radius_size` | 50, 100, 150, 250, 266, 500, 750, 798, 1000, 1064 |
| `season_state` | Autumn, Spring, Summer, Winter, active, inactive |
| `seasonal_completion_state` | active, complete |
| `state` | discovered, has_gift |
| `story_id` | 25 values |
| `stunt_party_theme` | 0-4 |
| `trigger` | box, plane, sphere |
| `wristband_state` | active |
| `xaml_id` | "", Juggernaut |

`type` values by family (233 total): landmark 72, mascot 19, flag (rush zones) 14, ambient 9, vehicle 8, expedition 7, hide (and seek) 6, horizon 6, treasure 6, barn 4, collectable 4, community 4, eliminator 4, expansion 4, track 4, arena 3, stunt 3, and 1-2 each for the rest (full list in `vocab_stock.txt`).

## 6. Vehicle groups, stock

### 6.1 HUD minimap: `MapIncludeHudVehicles.xml`

| Group (lines) | Filter (summary) | Symbolizers |
|---|---|---|
| `vehicle_player_local_plain` (272-293) | `type=vehicle_local_player` and not flag_rush / infected / king / team_* | sort 600, no sort_group; `all_sunrise_dynamic_size_4x4` (HUD 40), `TransformIconOrientation` 150, atlas_4x4 `pos_local_player` (5,0), no colour (texture colours), `hide`->`ghost`, `show`->`unghost` |
| `local_player_pg` (294-324) | local player in the 7 party-game states | 600 background `MiniMapVehicleSheet` (0,0); 601 foreground circle, colour `local_player_pg_foreground_color`; both IconOrientation |
| `local_player_pg_foreground_icon` (325-369) | local player king/infected/flag carrier | 602/603 mode badge (`TransformViewOrientation`, offset `local_player_pg_foreground_icon_offset` x=21 when carrying a flag) |
| `copter` (371-381) | `type=copter_local_player` | 610, drone cell (4,0), IconOrientation |
| `vehicle_festival_ai_local` (383-410) | `vehicle`, NPC, in race / team_race / free_roam / rivals / race_encounter opponent, not showcase, not `is_in_world_car` | 180 sort_group `vehicle`, 2x2 size (HUD 22), `TransformViewOrientation`, `pos_drivatar` (15,0), white |
| `vehicle_player_remote_plain` (412-485) | `vehicle`, human, game_state in free_roam / copter_mode / rivals / race / eliminator / multiplayer_building / race_encounter opponents / Hide & Seek cases; excluded when the local session is Eliminator and the element's universe is not visible | 180 dot (`remote_player_plain_pos`: friend (15,2), convoy (14,3), friend+convoy (15,3), default `pos_remote_player_default` (15,4); copter / Hide & Seek / Eliminator variants), 181 link-skill star (12,4) tinted `colour_player_remote_link_skill`, 182 flash `pos_flash` (5,2) on `link_skill_show`. All `TransformViewOrientation` (dots do not turn with the car). `hide`->`fade_out`, `show`->`fade_in` |
| `vehicle_player_remote_hide_seek_ping` (487-506) | pinged hider seen by a seeker | 180, `pos_remote_hide_seek_pinged_hider` |
| `vehicle_player_remote_pg` (508-528) | `@should_show_remote_player_in_event` | 180/181 sort_group `vehicle`, `MiniMapVehicleSheet` (0,1), team / mode colours |
| `vehicle_player_remote_pg_foreground_icon` (529-560) | in-event players with a mode badge | 182/183 badges |
| `vehicle_showcase_player` (562-576) | `vehicle_showcase*` | 180, default dot |

`remote_player_plain_pos` (L116-199) gives friend, convoy and friend+convoy cells only outside Eliminator and Hide & Seek; every other human uses `pos_remote_player_default`. Sizes: `remote_player_plain_dynamic_size` (L261-269) = 2x2 size, 4x4 in copter mode, 53 for the Eliminator head-to-head opponent.

### 6.2 Pause / world map: `MapIncludeMainVehicles.xml`

| Group (lines) | Filter | Symbolizers |
|---|---|---|
| `vehicle_player_local` (137-171) | `type=vehicle_local_player` | 859 `offscreen_arrow` (`TransformViewBearing`, `TransformViewClip`, `TransformViewClamp`, 1x1 cell (28,1)); 860 `main_foreground` arrow (5,0) with `~scale` and `~dynamic_pos_x/y` animation inputs, `DynamicSnapSize 35`, `hover`->`bulge`; 350 `main_pulse` (main profile only) radar ping (3,2), `default`->`radar` |
| `copter` (173-183) | `copter_local_player` | 610 |
| `vehicle_player_remote_pg_main_map` (185-212) | `@should_show_remote_player_in_event` | 180/181 sort_group `vehicle`, MiniMapVehicleSheet |
| `vehicle_player_remote_pg_foreground_icon_main_map` (214-245) | in-event players with a badge | 182/183 |
| `vehicle_festival_ai_local` (248-275) | NPCs in race / team_race / race_encounter opponents (no free_roam, unlike the HUD) | 180; stock typo `ColorPrimary` (L259) next to `ColourSecondary` |
| `vehicle_player_remote_hide_seek_ping` (277-296) | pinged hider | 180 |
| `vehicle_player_remote` (298-353) | OR of: `vehicle_out_of_shard` + `universe_state=not_visible` + `local_player_game_state=free_roam`; Hide & Seek seeker cases; human `vehicle` in race / rivals / race_encounter opponents (and not Eliminator-session invisible) | 180, `remote_player_pos` (L13-122: `DefaultValue` is `pos_drivatar`, not the default ring; Values in order copter, H&S seeker / broken seeker, 8 link-skill cells, friend, convoy, friend+convoy, then `pos_remote_player_default` for `vehicle_out_of_shard` or a human that is neither friend nor convoy), white, `TransformViewOrientation`, `hover`->`bulge`; **no show/hide animation** |
| `vehicle_player_out_of_universe` (355-374) | `vehicle_out_of_universe` + local free roam | 180, same look |

In stock, a remote human in the same shard in free roam matches no visible pause-map group (section 8): the pause map shows `vehicle_out_of_shard` proxies, race opponents and party-game players only. Unused stock resources in this file: `drivatar_target`, `credits_target`, `drivatar`, `drivatar_convoy`, `livatar`, `livatar_favorite`, `remote_player`, `team_color_dot`, `player_shadow`, `player_arrow` (L3-12, 22x8 slot grid, 0 references).

### 6.3 Edge arrows: `MapIncludeHUDAnchoredItems.xml` (profile `hud_anchored_items`)

| Group (lines) | Filter | Look |
|---|---|---|
| `vehicle_player_remote` (2-38) | `type=vehicle_player_remote`, or human `vehicle` in (free_roam AND `label_state=in_range`) / race / eliminator / King not-it | sort 180, sort_group `vehicle`; 1x1 (HUD 12) `pos_offscreen_player_arrow` (28,1), white, `TransformViewBearing`, `TransformViewClip radius="0.85"`, `TransformViewClamp radius="0.8"`, fade in/out. None of its transforms carries an `order` attribute (L4-9) |
| `job_destination` (40-57) | `job_destination` | same arrow |
| `trailblazer_end_gate` (59-73) | `ambient_trailblazer_gate_end` | arrow, scale value 18 factor 0, colour `color_ambient_challenge_thread` |
| `eliminator_challenge_destination` (75-94) | | Eliminator textures |
| `vehicle_player_remote_hide_seek_ping` (96-118) | pinged hider | `ViewportAnchoring enable="true" rotate="false"` (only use) |
| `hide_seek_target_destination` (120-139) | | (6,1) |
| `vehicle_player_out_of_universe` (141-162) | `vehicle_out_of_universe` + local free roam + `in_visible_universe=false` | arrow in lime `202,255,2` |

So the free-roam edge arrows only exist for players inside label range; players further away get no arrow.

### 6.4 Other modes

- `MapIncludeHideSeek.xml`: no vehicle groups of its own; pickups (L94-144, 2x2 size) and the goal marker (L62-79, 4x4 size, sort_group `vehicle`).
- `MapIncludeEliminator.xml`: arena hatch/line and path dots only (L11-59).
- `MapIncludeHideSeekPreGame.xml`: spawn markers from single textures (`HideSeek\hider_icon.png`, `hiderfind_icon.png`, size 40).

## 7. Atlases and cells

### 7.1 Textures

| Resource | Texture (`media/UI/Textures/[hires/]data_bound/Horizon_Map.zip` entry) | Size low / hires | Header format u32 @0x74 |
|---|---|---|---|
| `atlas_texture` (normal) | `icons/MapIcons/ForteMapIconSheet.swatchbin` (+ `_Deuteranopia`, `_Protanopia`, `_Tritanopia`; HighContrast reuses the normal sheet) | 1024x512 / 2048x1024, 524428 / 2097292 bytes (140-byte header + 1 byte per pixel) | 9 |
| `atlas_texture` (Eliminator profiles) | `EliminatorMapIconSheet*.swatchbin` | same | 9 |
| `atlas_texture` (Hide & Seek profiles) | `HideSeekMapIconSheet*.swatchbin` | same | 9 |
| `minimap_vehicle_atlas_texture` (`SharedResources` L319) | `MiniMapVehicleSheet.swatchbin` | 512x640 / 1024x1280, 327820 / 1310860 bytes | 9 |
| single icons | 293 `pos_*` resources with `filepath=` (`load_on_demand="true"`), drawn through `<TextureAtlas resource_key=...>` (268 uses) | per file | |

The XML names the sheets as `Data_Bound\Horizon_Map\icons\MapIcons\<name>.png` (`MapIncludeColorblindModeDefault.xml` L19); the archive holds `.swatchbin` files under those names, so the extension is swapped by the game (guess). Low-res and hires Forte sheets have the same layout: the share of pixels with alpha > 128 per 4x4 cell matches within 0.026 for all 32 cells (largest gaps at cells (0,1) and (1,1); full hires BC7 decode with `tools/bc7.py`, re-run during fact-check). Loose overrides that already ship: `mods/VCCC-Minimap/mediapc/UI/Textures/data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin`, `mods/VCCC-CarArrow/mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin`, and the greyed sheets in `mods/VCCC-MapIcons-Mono/`.

### 7.2 Slot grids (`SharedResources` L19-26, L320)

| Resource | Slots x by y | Cell size low / hires (Forte sheet) |
|---|---|---|
| `atlas_1x1` | 32 x 16 | 32 / 64 px |
| `atlas_1x2` | 32 x 8 | 32x64 / 64x128 |
| `atlas_2x1` | 16 x 16 | 64x32 / 128x64 |
| `atlas_2x2` | 16 x 8 | 64 / 128 |
| `atlas_2x4` | 16 x 4 | 64x128 / 128x256 |
| `atlas_4x2` | 8 x 8 | 128x64 / 256x128 |
| `atlas_4x4` | 8 x 4 | 128 / 256 |
| `atlas_4x8` | 8 x 2 | 128x256 / 256x512 |
| `minimap_vehicle_atlas_4x4` | 4 x 5 | 128 / 256 (MiniMapVehicleSheet) |

`AtlasPos x y` is a cell index in whatever grid `AtlasSlots` names, so the same `pos_*` key means different pixels under different grids (e.g. `pos_remote_eliminator_h2h_opponent` (5,1) is used with `atlas_4x4` when the slot resource switches, `HudVehicles` L252-260).

### 7.3 Vehicle cells (Forte sheet, low-res pixels; double for hires)

| Key (`mapincludeatlaslocations.xml` line) | Cell | Grid | Pixels x / y | Content (decoded) |
|---|---|---|---|---|
| `pos_local_player` (134) | (5,0) | 4x4 | 640-767 / 0-127 | white arrow with dark edge (also in the Eliminator and Hide & Seek sheets) |
| `pos_local_player_drone` (135) | (4,0) | 4x4 | 512-639 / 0-127 | drone (empty in the Hide & Seek sheet) |
| `pos_drivatar` (136) | (15,0) | 2x2 | 960-1023 / 0-63 | grey-white disc with a dashed rim and a dark glyph in the middle (opaque-pixel mean RGB 154,154,154); not a plain dot |
| `pos_remote_player_friend` (146) | (15,2) | 2x2 | 960-1023 / 128-191 | cyan disc with person glyph |
| `pos_remote_player_convoy` (147) | (14,3) | 2x2 | 896-959 / 192-255 | lime disc (opaque-pixel mean 159,184,64) in a dashed white ring (also reused as the black route waypoint dot, tinted `0,0,0,127.5`, `MapIncludeRoutes.xml` L68, L98, L129, `BrioHud` L66) |
| `pos_remote_player_friendandconvoy` (148) | (15,3) | 2x2 | 960-1023 / 192-255 | lime disc with person glyph |
| `pos_remote_player_default` (149) | (15,4) | 2x2 | 960-1023 / 256-319 | white ring with grey centre |
| `pos_remote_player_link_skill_*` (137-140) | (12,4) | 2x2 | 768-831 / 256-319 | dark olive/lime target badge with a star (opaque-pixel mean 70,88,1) |
| `pos_remote_player_link_skill_*_eliminator` (141-144) | (15,3) | 2x2 | | same cell as friend+convoy |
| `pos_flash` (145) | (5,2) | 4x4 | 640-767 / 256-383 | soft white glow |
| `pos_radar_ping` (166) | (3,2) | 4x4 | 384-511 / 256-383 | thin grey ring, half transparent (alpha max 129) |
| `pos_cursor` (150) | (3,1) | 4x4 | 384-511 / 128-255 | white ring with a dark dashed outline |
| `pos_hotspot` (151) | (14,4) | 2x2 | 896-959 / 256-319 | white target ring |
| `pos_offscreen_player_arrow` (133) | (28,1) | 1x1 | 896-927 / 32-63 | small white chevron |
| `pos_remote_eliminator_h2h` (153) | (15,5) | 2x2 | 960-1023 / 320-383 | **empty** in the Forte sheet (alpha max 0); the Eliminator sheet has a pink icon there (mean 189,96,152). The white bar next to it is cell (14,5) = `pos_road_highlight_caps` (L165) |
| `pos_road_highlight_caps` (165) | (14,5) | 2x2 | 896-959 / 320-383 | white bar (end caps of highlighted roads, `MainAmbientGameplay` L247-268) |
| `pos_remote_hide_seek_*` (156-163) | (15,2)-(15,4), (6,1) | 2x2 / 4x4 | | reuse friend / convoy / default cells |

Empty (alpha max < 8) in the stock Forte sheet: 4x4 cells (2,1) and (5,1); 2x2 cells (4,2) (5,2) (8,2) (9,2) (10,2) (11,2) (4,3) (5,3) (10,3) (11,3) (12,3) (13,3) (12,5) (13,5) (15,5) (15 cells; (15,5) is fully empty here, which does not matter in stock because the h2h dot is only used in Eliminator, whose profiles switch `atlas_texture` to the Eliminator sheet where (15,5) is filled). Some of these coordinates are still referenced by keys used with other textures or grids (`pos_beautyspot_notfound` (5,1) with `atlas_4x4`, `MainAmbientGameplay` L1053; `pos_tanky_collectible` (2,1)), so drawing into them can make other icons appear. The Eliminator and Hide & Seek sheets have a white teardrop pin at 4x4 cell (6,0) where the Forte sheet has gold laurel/star art.

The Eliminator and Hide & Seek sheets are mostly empty (20 and 23 of 32 4x4 cells empty). Vehicle cells empty there: Eliminator 2x2 (15,0) drivatar, (15,2) friend, (14,3) convoy; Hide & Seek 2x2 (15,0), (14,3), (14,4) hotspot, (14,5). `MapIncludeRoutes.xml` (included by every Eliminator / Hide & Seek profile, e.g. `MapProfileEliminator.xml` L128, `MapProfileHideSeek.xml` L113) draws its waypoint dots from (14,3), so those dots are blank in those modes (guessed from the empty cells).

### 7.4 MiniMapVehicleSheet (4 x 5 cells of 128 px)

| Row | (0,y) | (1,y) | (2,y) | (3,y) |
|---|---|---|---|---|
| 0 | local player disc with heading notch (`local_player_pg_background_pos`) | small dot (`local_player_pg_foreground_pos` default) | flag (local carrying) | small flag |
| 1 | large disc (`remote_player_pg_background_pos` / `_foreground_pos`, also local foreground in modes) | ring | flag (remote carrying) | flag |
| 2 | shield = survivor (local) | skull = infected (local) | crosshair = contaminated (local) | crown = king (local) |
| 3 | survivor (remote) | infected (remote) | contaminated (remote) | king (remote) |
| 4 | burdened king (local) | burdened king (remote) | target | empty |

Positions from `HudVehicles` L48-67 and `SharedResources` L626-646.

## 8. Which groups match which car (filter evaluation)

`evalgrp.py` evaluates every group of a profile's include closure against a tag set (missing tag: `Filter` false, `NotFilter` true). `sunrise_all_selection` (`MainGenericTags` L91-107) matches every `type=vehicle` element but draws a zero-size icon that only carries the hover sound, so it is left out below.

| Element (tags) | Stock `hud` | Stock `brio_pause` | Stock `hud_anchored_items` | Current build `hud` | Current build `brio_pause` |
|---|---|---|---|---|---|
| stranger, free_roam | remote_plain | none | none | remote_plain | remote |
| friend, free_roam | remote_plain | none | none | remote_plain | remote |
| convoy, not friend | remote_plain | none | none | remote_plain | remote |
| convoy + friend | remote_plain | none | none | remote_plain | remote |
| stranger, free_roam, `label_state=in_range` | remote_plain | none | vehicle_player_remote | remote_plain | remote |
| human vehicle with no `game_state` tag | none | none | none | **remote_plain** | none |
| human vehicle with a state not in the stock list | none | none | none | **remote_plain** | none |
| NPC, free_roam, not in-world | festival_ai_local | none | none | festival_ai_local | none |
| NPC, `is_in_world_car=true` | none | none | none | none | none |
| `vehicle_out_of_shard` (not_visible, local free roam) | none | remote | none | none | remote |
| `vehicle_out_of_universe` (local free roam) | none | out_of_universe | out_of_universe | none | out_of_universe |
| human vehicle, race | remote_plain | remote | vehicle_player_remote | remote_plain | remote |
| local player, free_roam | local_plain | local | none | local_plain | local |

Bold rows are the effect of the "estate" branch (section 11).

## 9. Transforms and placement

Counts and attribute patterns from all 67 files.

| Element | Uses | Attributes seen | What it does |
|---|---|---|---|
| `TransformIconPosition` | 172 (177 counting commented-out copies) | `order="10000"` (158), `1000` (2, stunt-party / Horizon Chase pings, `MainAmbientGameplay` L1231, L1360), `200` (2, road highlight caps L255, L267), none (10) | Moves the icon to the element's map position. It has the highest order in every symbolizer where orders are given. |
| `TransformScale` | 242 | `resource_key` (148), `value` (94), `factor` (121), `order` (165); `value="~scale"` (62 live) | Sets size. Several steps multiply: stock `vehicle_player_local` L149-150 (size, then `~scale`), and our builds' `order="101" value="0.24255" factor="1"` second step (in game since build 35, commit 1d40590 "icon sizes via a second scale step (factor was ignored)"). `factor` values seen: 1, 0.8, 0, -0.75, -0.0001; background tiles use `factor="1"` with world sizes (`background_size` 22035, `SharedResources` L744) and route previews use negative factors with `DynamicSize`, so factor appears to set how the size follows map zoom (guess). |
| `TransformIconOrientation` | 12 (+ our builds) | `order` 150 or 100 | Turns the icon with the element's heading. Stock: local player, copter, party-game local discs; and on **line** elements it turns a `PlacementRatio` icon along the line (`MapProfileRouteIsolated.xml` L31-39, `MapProfilePreRace.xml` L53-61, road highlight caps `MainAmbientGameplay` L247-268). On remote players it works too (our builds 37-43 and `712f019`). |
| `TransformViewOrientation` | 114 (118 counting commented-out copies) | none (101), `order` 9999 (9), 400 (2: `MainAmbientGameplay` L1389, `MainCampaign` L524), 50 (2: `RegionalMascots` L4, `TreasureHunt` L9) | Keeps the icon upright on screen (no heading). All stock remote players and NPCs. |
| `TransformViewBearing` | 9 | none / `order` 150 | Turns an arrow to point from the view centre toward the element (edge arrows, offscreen arrow). |
| `TransformViewClip` / `TransformViewClamp` | 12 / 14 | `radius` 0.85 / 0.8; `order` | Clip: hide inside the radius (only shown when off view) (guess); Clamp: pin to an ellipse at that fraction of the viewport. |
| `TransformTranslate` | 155 | `resource_key` (105) `factor` (54) `order` (90: 1000 x67, 10 x17, 1001 x4, 200 x2); `x`/`z` (50, of which 49 are `~dynamic_pos_x/y` and one is `x="-8702"`) | Offset in map-plane units, +z = up on an unrotated icon (`star_offset_middle` z=32 puts stars above the icon, `SharedResources` L7). |
| `TransformRotate` | 12 | `angle` fixed (90 x5, 180 x2) or `~angle` (5); `order` 105 (3), 99 (2), 5 (2), 101 (1), none (4) | Fixed or animated rotation. |
| `PlacementRatio` | 53 (54 counting a commented-out one, `MapIncludeRoutes.xml` L62) | 0 / 0.0 (4), 0.5 (28), 1 / 1.0 (21) | Where along a line element a symbolizer's icon sits (0 start, 1 end; 0.5 also on area elements). Other fractions are not used in stock. |
| `DynamicSnapSize` | 41 (42 counting a commented-out one) | `value` (23) / `resource_key` (18) | Pointer snap size on interactive maps. |
| `ViewportAnchoring` | 1 | `enable="true" rotate="false"` | `HUDAnchoredItems` L106. |
| `Visibility` | 1 | `always_visible="true"` | private adventure radius (`MainCampaign` L327). |
| `SortOrderOffset` | 20 | `resource_key="common_sort_order_offset"` | +1000 when `increase_sort_priority=true` (`SharedResources` L828-833). |

Order: transforms may carry an `order`; stock mostly puts scale at 100 (or 0/50/101), icon orientation at 100-150, translate at 1000 (also 10, 200, 1001), view orientation at 9999 (also 50 and 400) and position at 10000 (also 200 or 1000 when nothing later follows), so they apply in ascending order (guessed from the pattern). Many transforms have no `order` at all (101 of 114 `TransformViewOrientation`, every transform in the stock edge-arrow group), so the default order of an unnumbered transform is unknown. One stock template puts a translate before a view-orientation step (`MainCampaign` L522-524: translate order 200, view orientation 400). Under the ascending reading a translate placed before `TransformIconOrientation` (order below 150) would turn with the car, one placed after it would not (guess, untested). A comment in `MapProfileRouteIsolated.xml` L25 names two further icon symbolizer types, `icon_facing` and `icon_up`, unused in stock XML.

`~scale`, `~dynamic_pos_x`, `~dynamic_pos_y`, `~angle` are animation channels: animation keys of type `scale`, `dynamic_pos_x`, `dynamic_pos_y`, `angle` (`MainAnimations`) write them. Key types seen: alpha 44, scale 45, angle 24, dynamic_pos_y 24, dynamic_pos_x 18, blend 3, shader_value_a 2, cursor_x 1, cursor_y 1, zoom 1.

## 10. Sizes, colours, z-order, visibility

### 10.1 Size resources (`SharedResources`)

| Key | Base (L27-33) | main | pause (L783-787) | hud (L810-814) |
|---|---|---|---|---|
| `all_sunrise_dynamic_size_1x1` | 14.5 | base | 25 | 12 |
| `all_sunrise_dynamic_size_2x2` | 28 | base | 45 | 22 |
| `all_sunrise_dynamic_size_4x4` | 54 | base | 75 | 40 |
| `all_sunrise_dynamic_size_4x8` / `_8x8` | 108 | base | 150 | 80 |
| `sunrise_snap_size_4x4` / `_8x8` | 41 / 82 (factor 0.8) | | | |
| `minimap_vehicle_dynamic_size_4x4` (L321) | 54 | | | |
| `vehicle_remote_player_foreground_size` (L430) | 43 | | | |
| `vehicle_local_player_withflag_foreground_size` | | | | 35 (L808) |
| `route_waypoint_size` / `route_hotspot_size` (`MapIncludeRoutes.xml` L2-17) | | 21 / 2x2 | 30 / 2x2 | 20 / 41 |
| `route_line_size` (L20) | 13 | | | |

Every event and activity icon also keys off `all_sunrise_dynamic_size_*`, so changing those resizes players and map icons together; our current build moves players to separate keys first (section 11).

### 10.2 Colours

- `ColourPrimary` tints by multiplication (guess): stock remote players use white `255,255,255,255` over coloured cells (cyan friend, green convoy) whose colours do show, and our white arrow cell takes any tint. `ColourSecondary` is usually set equal to it on vehicles; its separate role is unknown.
- Vehicle colour resources (`SharedResources`): `color_vehicle_background` white (L419), team / mode backgrounds (L421-428), `color_vehicle_unaffiliated_background` 117 grey (L473), `color_flag_*_remote_foreground` (L474-478), `color_contaminated` / `survivor` / `infected` / `team_red` / `team_blue` / `king` (L480-487); switch resources `remote_player_pg_background_color` (L433-471), `remote_player_pg_foreground_color` (L489-536), `player_pg_foreground_icon_inner_color` (L602-624).
- `color_convoy` (`SharedResources` L39, stock 11,216,94) has **0 references** in all 67 files; editing it changes nothing. The convoy green on the map is baked into atlas cells (14,3)/(15,3); `color_group_route` (`MapIncludeColorblindModeDefault.xml` L3, same green) colours the convoy route line.
- Off-screen out-of-universe arrow: lime `202,255,2,255` (`HUDAnchoredItems` L152-153).

### 10.3 HUD z-order ladder (stock `hud` profile)

From `hud_sort_orders_stock.txt` (370 symbolizers): fog of war 9; region ellipses 21-24; roads 90-112; route back band 110; ambient highlight 130-140; region ellipses 150; expedition 154-155; your route line 156; stunt party / group route / tracks 161-167; **vehicle layer group 180** (`BrioHud` L3-7, `LayerGroupId vehicle`); remote players 180-182 (no sort_group); in-event players 180-183 (sort_group `vehicle`); arrow shadows 199; event layer 200 (`LayerGroupId default`) and playground layer 200 (`LayerGroupId playground`, `Mode Basic`); event icons 325-500; **local player 600-603**, copter 610; activations 605-1000; debug frustum 2000. Symbolizers with a `sort_group` are drawn inside that layer group's slot (guessed from the `type="group"` symbolizers at 180/200).

### 10.4 VisibleRange

`<VisibleRange resource_key="static_icon_visible_range"/>` (68 uses) or inline (3: `MapProfileMapIsolated.xml` L35, `MapIncludeMainCommon.xml` L52 and L63; L52 hides below 2400 / shows fully from 2500, L35 and L63 fade out between 2400 and 2500). The resource has `min_distance`, `min_fade_distance`, `max_distance`, `max_fade_distance` in minimap camera distance (the same scale as `A_Double_MiniMap_MinDistance/MaxDistance`). HUD: 330 / 360 / 0 / 0 (`SharedResources` L796): icon hidden below camera distance 330, fully shown from 360, no upper limit (0 = off). Main and pause: all 0 (always shown, L762, L771). `map_isolated`: shown up to 2400, gone by 2500. No stock vehicle symbolizer has a VisibleRange; our CarSprite option uses one (`vccc_car_sprite_range` max 330 / fade 300, `mods/VCCC-Minimap-CarSprite/mediapc/UI.zip`).

## 11. Animations

| Event | Uses | Where vehicles use it |
|---|---|---|
| `hide` / `show` | 122 / 23 | remote players `fade_out` / `fade_in` (0.3 s alpha ramp, `MapIncludeHudAnimations.xml` L11-18, L36-43); local player `ghost` (to 0.3 alpha) / `unghost` |
| `hover` | 76 | `bulge` on pause/world map icons |
| `link_skill_show` / `link_skill_hide` | 2 / 2 | star fades in; `pos_flash` plays `flash` (0 -> 1 in 0.1 s -> 0 in 0.3 s, L102-112) |
| `default` / `idle` | 16 / 5 | `main_pulse` radar (main only), season clocks, road highlight `hidden` |
| `reveal`, `ghost`, `unghost` | 66 / 62 / 57 | event icons |

The HUD profile includes `MapIncludeHudAnimations.xml` (alpha and angle keys only; `radar` is declared empty, L35), the main/world profiles `MapIncludeMainAnimations.xml` (adds scale and dynamic_pos keys; `radar` L55-66 = hold 1.2 s at alpha 0.5 / scale 0, then 0.6 s to alpha 0 / scale 8, then a 1.2 s empty frame, looping, about 3 s per cycle (guessed from the `advance` values)). The HUD vehicle file uses no `~scale` or `~dynamic_pos`, but the HUD profile does contain symbolizers that read them: shared includes in the HUD closure such as `MapIncludeMainCampaign.xml` (6 `~scale`, incl. the `symbolizermilestone` template, `SharedResources` L888-904), `MapIncludeMainGenericTags.xml` (7) and `MapIncludeMainAmbientGameplay.xml` (17). In the HUD every animation that might write them (`bulge`, `reveal_drop`, `radar`, ...) is declared empty (`MapIncludeHudAnimations.xml` L35, L44-63), and those event icons still draw at their normal size on the stock minimap, so an unwritten `~scale` acts as 1 (guess). Whether the HUD applies `scale` / `dynamic_pos` keys when an animation does write them is untested. The `default` event is used inside the HUD closure (road highlight caps `default`->`hidden`, `MainAmbientGameplay` L257).

The show/hide fade is the visible part of every group membership change: when an element stops matching a group (or a different group starts matching), that group's symbolizers get `hide` and fade out over 0.3 s, and new ones fade in. Groups without these animations (stock pause `vehicle_player_remote`, our old catch-all group) switch instantly (guessed from the event names).

## 12. Our minimap builds vs stock

`mods/VCCC-Minimap/mediapc/UI.zip` has 123 commits. Files differing from stock per build (`work/knowledge_x/map-icons/x_<rev>/`):

| Rev (date) | Player-file changes vs stock | Notes from commit messages |
|---|---|---|
| e2a865d .. 8457cda (11-16, builds 28-31) | `HudVehicles` rewritten: colour/size switch resources keyed on `friend_state` / `car_state` / `game_state`, a black border dot symbolizer, estate branch (build 22) in `vehicle_player_remote_plain`, extra groups `vccc_vehicle_player_other_shard` (`vehicle_out_of_shard`, `vehicle_out_of_universe`, `vehicle_player_remote`; has fade in/out; already in e2a865d) and, by 8457cda, `vccc_vehicle_player_any` (catch-all: human + type vehicle / vehicle_player_remote / out_of_shard / out_of_universe, minus 5 game states; no show/hide animation; not in e2a865d), local arrow size 13 | 1c85f8e: "stock player icons (vanilla shows every player; ours dropped far ones)" |
| 1c85f8e (build 32) | `HudVehicles` identical to stock | |
| b59ab1f (37) .. 712f019 (11-17 22:02) | stock filters; extra symbolizers inside `vehicle_player_remote_plain`: sort 176 rim dot, 177 near-black arrow (pos_local_player, IconOrientation) for others, 178 rim arrow and 180 tinted arrow for friends/convoy; colour switch resources `vccc_friend_fill`, `vccc_friend_rim`, `vccc_other_fill`, `vccc_other_rim`; local arrow 0.24255 multiplier, purple; drivatars 0.5; link star alpha 0. `MainVehicles`: in-event players drawn as white arrows | 712f019 is the set my notes record as running well all night |
| cfb71ed (11-17 22:15) | + estate branch in `vehicle_player_remote_plain` (`AndFilter` of nine `NotFilter game_state`) | f73a263 (22:21): "Pull the estate player branch (popping)" |
| 8acf231 / 37e1927 (11-19) | branch re-added, then removed | 37e1927: "no extra estate rule (it made players pop in free roam)" |
| f554c6b (11-19 21:46) | 712f019 + estate branch + `game_state=free_roam` added to pause `vehicle_player_remote` | |
| eaddfcb, 51451b4, de3a94d (11-19/20) | value-only: colours to violet/amber (also pause `vehicle_player_remote` tint `138,43,226` and edge arrow tint), smaller multipliers (strangers 0.1) | cfe5fd8 (11-20 18:51) reset the player files to f554c6b |
| cfe5fd8 .. current working copy (v4.6) | f554c6b + white local arrow, grey `120,125,132,230` others and edge arrows, edge arrows x0.6; players moved to own size keys (`vccc_player_size_4x4` 40, `vccc_vehicle_size_2x2` 22/28/45, `vccc_mode_size_*`) so map icons could shrink to 45 % (`all_sunrise_dynamic_size_2x2` 9.9, `_4x4` 18); `static_icon_visible_range` 50000/50030 (event icons off); `color_convoy` violet (no effect, see 10.2); Hide & Seek target/pickups on `vccc_mode_size_*` | |

Variant zips (`mods/VCCC-Minimap-*/mediapc/UI.zip`): estate branch present in Minimap, Yesterday, NorthUp, CarSprite; absent in Classic, Silver, Hidden, NaviLink. Pause free-roam rule only in the standard Minimap. Yesterday's `mod.json` says it was retired because it "made other players pop in and out or vanish".

## 13. Why players popped or vanished, in filter terms

1. **Extra groups that double up a player (builds 24-31).** `vehicle_out_of_shard` / `vehicle_out_of_universe` / `vehicle_player_remote` elements are proxies the stock pause map and edge-arrow layer use for players outside your shard or universe; the stock HUD minimap never draws them. Drawing them on the HUD adds a second icon for some players at a position that updates differently, and when a player crosses a shard boundary one element ends and another starts. The catch-all group had no show/hide animation, so those switches were instant pops (guessed from the filters; fixed in build 32 by going back to stock).
2. **NotFilter-only branches (estate rule).** `AndFilter` of `NotFilter game_state=...` has no positive condition, so it also admits elements with no `game_state` or with a state stock never lists (section 8, bold rows). Elements in those states are ones the designers chose not to draw, and the tag can change while a player loads, joins an estate or changes session, so the car keeps entering and leaving `vehicle_player_remote_plain`, firing `hide`/`show` and the 0.3 s fades (guess). The commit history ties this branch to popping twice (f73a263, 37e1927) and the retired Yesterday variant carries it; the current build also carries it (via f554c6b), so the evidence is mixed (open question 4).
3. **Switch resources whose Values key on tags that come and go (builds 08-31).** Size and colour Values filtered on `friend_state` / `car_state` fall back to `DefaultValue` for any element missing those tags, so a car can change size or colour (to a fully transparent default in later builds) between frames. With colours whose default is `vccc_col_none` (alpha 0), a player with an unexpected tag set draws nothing in that symbolizer (guess).
4. **Vanishing by colour, not by filter (11-19/20).** Between f554c6b and de3a94d the three player files changed only values. The pause map's `vehicle_player_remote` multiplies coloured atlas cells; a `138,43,226` tint turns the cyan friend, green convoy and white default cells into dark violet dots on a map picture that was darkened at the same time (`MapProfileBrioPause.xml` tiles tint 185 then 140), and strangers shrank to a 0.1 multiplier (commit 133a302 had already noted near-black arrows "vanished on a dark or zoomed-out map"). This reads as players vanishing although every filter still matched.
5. **Stock pause map in free roam.** Stock draws no in-shard remote players on the pause map in free roam (section 8); only out-of-shard proxies and event players show. Adding `free_roam` (f554c6b) is what makes them appear; that group has no show/hide animation, so any membership change there is instant.

Safe pattern supported by this history: keep every stock group filter as is, add or recolour symbolizers inside the stock groups, and change only values (sizes, colours, cells). Builds that did that (712f019, cfe5fd8 and later) are the ones recorded as stable.

## 14. Convoy styling ("snake") - what data exists

| Need | Available? | Evidence |
|---|---|---|
| Know who is in my convoy | yes: `car_state=convoy` (and `convoy_race_opponent` in convoy races), combined with `friend_state` | `HudVehicles` L165-198 |
| Their heading | yes: `TransformIconOrientation` on remote players | our builds 37-43 |
| Convoy order / leader / follow target | no tag; the leader star exists only in XAML (`IsLeader` in the convoy list) | section 5.1 |
| Draw a line between members | no: lines come only from elements that have their own points (roads, routes, regions); nothing links two vehicle elements | symbolizer types in `vocab_stock.txt` |
| Convoy destination path | yes: `type=group_route` line with `color_group_route`, waypoint dot at `PlacementRatio 1.0` and hotspot (`MapIncludeRoutes.xml` L87-116). The stock hotspot symbolizer has two `ColourPrimary` children (white at L107, `color_group_route` at L111); which one wins is unknown | |
| Icons along a route, turned along it | yes on line elements: `PlacementRatio` + `TransformIconOrientation` (stock circuit start arrow) | `MapProfileRouteIsolated.xml` L31-39 |
| Linked skill chain with a player | yes: `link_skill_state` and the `link_skill_show` / `link_skill_hide` events | `HudVehicles` L99-115, L425-448 |

So a snake look has to come from the members themselves: chevrons that turn with each car (convoy members driving in line already form a line of chevrons), optional short tails behind each chevron (extra symbolizers offset backwards before the orientation step), and chevrons placed along the convoy's `group_route`.

## 15. Open questions

1. Value selection in switch resources: first matching `Value` or last? (Our `vccc_friend_fill` gives a convoy non-friend both silver (first) and the friend colour (second); what shows in game answers it.)
2. Does a missing tag make `NotFilter` true and `Filter` false? (Assumed throughout section 8.)
3. Which `game_state` (if any) do players carry inside an estate, and do estate players carry `universe_state`?
4. Is the current build's estate branch causing any popping? It is present in the build the notes record as stable after cfe5fd8, yet two earlier commits removed it for popping.
5. Do fractional `PlacementRatio` values other than 0, 0.5, 1 work, and do multiple symbolizers with different ratios on one line all draw?
6. Transform order: does a `TransformTranslate` with order below the `TransformIconOrientation` order turn with the car?
7. Do `scale` / `dynamic_pos` animation keys take effect in the HUD profile if animations with those keys are added to `MapIncludeHudAnimations.xml`? (HUD symbolizers already read `~scale`, and the `default` event is already used in the HUD closure; see section 11.)
8. Does the game swap `hud` for `eliminator_hud` / `hide_seek_hud` by itself (assumed from the profile list)?
9. Map icon units vs screen pixels on the HUD (40 units for a 4x4 icon at the default camera).
10. Are brand-new texture files (names not in the stock zip) loaded from `mediapc`, so a custom icon could get its own file instead of reusing a cell?
11. The complete tag vocabulary set by code is unknown: only values used in stock XML are listed (the exe could not be read).

## Fact-check notes

Re-verified against `work/stock/UI/MapProfiles` (67 files), the stock `Horizon_Map.zip` sheets (low and hires), the current `mods/VCCC-Minimap/mediapc/UI.zip` (extracted to `work/knowledge_x/map-icons-fc/cur/`), the variant zips and the Git history. About 60 claims checked; most counts, values, line numbers and group filters held. Corrected in place:

- `pos_*` resources: 385 (384 distinct), not 367; the old count missed the 18 mascot entries written `Key=`. `pos_finale_shadow` is defined twice.
- `type` uses: 700 live, 706 only when commented-out elements are counted. Several transform counts in section 9 also included commented-out copies: `TransformIconPosition` 172 (not 177), `TransformViewOrientation` 114 (not 118), `PlacementRatio` 53 (not 54; ratio 1 used 21 times, not 22), `DynamicSnapSize` 41 (18 with `resource_key`, not 19), `~scale` 62 (not 63). The order values seen were incomplete (view orientation also at 50/400, position also at 200/1000, rotate also 180 and orders 5/101).
- Animation event `ghost`: 62 uses, not 57.
- `MiniMapAnchoredItemsView` is at `HUDAnnaControl.xaml` L1674, not L1673. The `identity` comment is at `MapProfileBrioHud.xml` L110-111, not L104-106.
- `InverseFilter` locations: 8, not 6 (added `MainBucketList` L330 and `MainGenericTags` L518).
- Inline `VisibleRange`: 3 in total across two files (`MainCommon` L52, L63 and `MapIsolated` L35), not 3 in `MapIsolated`.
- Atlas cells: `pos_remote_eliminator_h2h` (15,5) is empty in the Forte sheet; the "white bar" is the neighbouring (14,5) `pos_road_highlight_caps`. `pos_drivatar` is a grey-white disc with a glyph, not a plain white disc. The convoy cells are lime, not green. Low/hires coverage match is within 0.026, not 0.02.
- "No `estate` value exists": true only for `game_state`. `custom_type=estate` exists for house icons.
- "No HUD symbolizer uses `~scale`": false. Shared includes in the HUD closure read `~scale` and `~dynamic_pos`. Only the HUD animations that would write them are empty.
- Build history: build 28 (e2a865d) has only the other-shard group. The catch-all group arrives by build 31 (8457cda). NaviLink also lacks the estate branch.
- Marked as a guess: the conclusion that open-world traffic is not sent as map elements (one in-game test, recorded in my notes).

Added: the `test` and `brio_map_cache` profiles and the graph profiles; group counts with and without `<Debug>` groups; `remote_player_pos` default (`pos_drivatar`) and Value order on the pause map; empty vehicle cells in the Eliminator / Hide & Seek sheets (route waypoint cell (14,3) blank there); duplicate `ColourPrimary` in the stock group-route hotspot; sheet byte sizes; the `.png` names the XML uses for the swatchbin sheets.

Sanity check of the opportunities proposed from this note:

| Opportunity | Verdict |
|---|---|
| Link-skill highlight via symbolizers 181/182 | Mechanism confirmed: `colour_player_remote_link_skill_on` is `a="0"` in the current build (`MapIncludeHudVehicles.xml` L100). Both 181 and 182 read it, so the flash (182) comes back too. Corrections: the cited L99-115 / L425-448 are stock line numbers; in the current file the symbolizers are at L520-543. Symbolizer 181 fixes `AtlasSlots` to `atlas_2x2`, so pointing it at the 4x4 cells `pos_radar_ping` (3,2) or `pos_cursor` (3,1) also needs `AtlasSlots atlas_4x4`. Without that, (3,2) in the 2x2 grid is a different 64-px cell. `pos_radar_ping` is only half opaque (alpha max 129). How often `link_skill_state` is set in free roam: (unverified). |
| Chevrons along the route / group route | Plausible. `profile_type_restriction` on a `Symbolizer` is a stock pattern (25 uses). Correction: `pos_offscreen_player_arrow` is a 1x1 cell and needs `atlas_1x1`, not `atlas_4x4`. Precedents are confirmed: `MapProfileRouteIsolated.xml` L31-39 and the road caps `MainAmbientGameplay` L247-268 (orientation 100, position 200). Fractional ratios: (unverified). |
| Fading tails behind convoy chevrons | Low confidence is right. Transform order semantics are guessed, and many stock transforms carry no `order`. `car_state=convoy` exists as a tag (4 Filter uses). |
| Pause-map heading arrows | Plausible. The pause group uses `remote_player_atlas_slots` and `remote_player_pos` (default `pos_drivatar`), so an arrow stack must set `AtlasSlots atlas_4x4` / `AtlasPos pos_local_player` explicitly. The same file also drives the Eliminator / Hide & Seek main and pause maps and the `test` profile. That multiplying tints darken the cells is guessed. |
| Edge arrows by relationship | Plausible, value-only. In the current file the colour is at `MapIncludeHUDAnchoredItems.xml` L14-15 (a scale line was added at L5). Whether `vehicle_player_remote` elements carry `friend_state`: (unverified). |
| Colour-blind / mode consistency | Confirmed: of the 15 colour-blind includes, only `MapIncludeColorblindModeDefault.xml` differs from stock in the current build. Note that Eliminator / Hide & Seek sheets have no convoy cell (14,3), so route waypoint dots are blank there anyway. |
| Dead `color_convoy` / `vccc_friend_fill` order test | Confirmed: `color_convoy` has 0 references (stock and current). A convoy non-friend with `car_state=convoy` matches both the silver Value (L278) and the pink Value (L287, friends OR convoy). A `convoy_race_opponent` non-friend matches only silver. |
| Breathing pulse on convoy arrows | Risk restated: an unwritten `~scale` already acts as 1 in the HUD (guess, section 11), so "invisible at scale 0" is unlikely. The open point is whether HUD animations with `scale` keys run at all: (unverified). |
| Distinct look for free-roam drivatars | My note on this one got cut off, so I only half checked it. The stock HUD group `vehicle_festival_ai_local` (L383-410) does include free-roam drivatars and uses `TransformViewOrientation` with `pos_drivatar`. |

**Map picture tint doesn't work (2026-11-24, build 619 -> 628):** a `ColourPrimary` on the `tiles_fow` background
symbolizers (MapIncludeMainCommon, MapProfileBrioPause) changed nothing in game: the pause map stayed bright. Darken
the art itself instead: VCCC-MapDim scales every BC1 block's endpoints in the Map_Brio_<Season> tiles
(`tools/make_map_dim_tiles.py`), loose under `mediapc/UI/Textures/Data_Bound/Map_Brio_<Season>/`.
