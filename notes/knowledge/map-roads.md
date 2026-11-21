# Map rendering, part 1: roads, terrain tiles, fog of war, routes, camera

Reference for editing the minimap (HUD) and pause/main map look by file, without guessing. Sources: the stock UI
archive `media/UI.zip` (extracted to `work/stock/UI`; all 455 entries checked byte-identical to the installed
archive), the map tile archives `media/UI/Textures/data_bound/Map_Brio_<Season>.zip`, the icon archive
`media/UI/Textures/(hires/)data_bound/Horizon_Map.zip`, and the VCCC-Minimap mod's `mediapc/UI.zip` (map files
extracted to `work/knowledge_x/map-roads/mod_ui`). Paths without a prefix are relative to the `UI.zip` root
(`MapProfiles/...`, `Controls/...`). Line numbers are 1-based. **(inferred)** marks anything not proven by a stock
file or an in-game observation recorded in a tracked tool docstring.

Helper scripts (read-only, in `work/knowledge_x/map-roads/`): `inventory.py` (every element/attribute count),
`symbolizer_types.py` (children per symbolizer type), `road_tables.py` (the road tables below),
`sort_orders.py` (draw order of a whole profile with its includes).

Related: `notes/knowledge/hud-controls.md`, `notes/knowledge/layout.md` (UI units vs pixels).

---

## 1. The system in one paragraph

A map view in XAML is a pair: a **view controller** (camera: `MapViewControllerTrackingMiniMap`,
`MapViewControllerTracking`, `...Interactive`, `...Windowed`) and a `MapCustomRenderElement` that names a
**profile** (`MapProfile="hud"`). A profile (`MapProfiles/MapProfile*.xml`, root `<MapRenderProfiles><Profile name=...>`)
pulls in **includes** (`MapProfiles/MapIncludes/*.xml`, root `<ProfileInclude>`). Profiles and includes hold
`ResourceGroup`s (named values, optionally restricted to a profile type/track) and `Group`s. A `Group` = one or more
`Symbolizer`s (how to draw) + a filter on the **tags** of map elements the game feeds in (`road_type=a`,
`is_tunnel=true`, `type=vehicle_local_player`, ...). Every element that passes the filter is drawn by every symbolizer
of the group, ordered by `sort_order` across the whole profile. Roads, routes, region outlines and graphs are
**line/dot** symbolizers with a `Size`; icons are `icon` symbolizers with a chain of `Transform*` steps; the map art is
`tiles_fow`; the HUD fog is one `fog_of_war` symbolizer.

---

## 2. Files

### 2.1 Profiles (16 files, 24 `<Profile>` elements)

| File | Profile name(s) | `MapProfileType` | Roads include | Tiles |
|---|---|---|---|---|
| `MapProfileBrioHud.xml` | `hud` | hud (l.22) | `MapIncludeHudRoads` (l.34) | **none in stock** |
| `MapProfileHudAnchoredItems.xml` | `hud_anchored_items` | hud | none | none |
| `MapProfileBrioPause.xml` | `brio_pause` | pause | `MapIncludeMainRoads` (l.15) | own level 3, always (l.32-42); plus level 0 (always) and level 2 (camera distance >= 2400-2500) from `MapIncludeMainCommon` (included at l.25) |
| `MapProfileBrio.xml` | `brio`, `brio_map_cache` | main / (none) | `MapIncludeMainRoads` (l.20) | via `MapIncludeMainCommon` (levels 0/2/3); cache: level 0 |
| `MapProfileEliminator.xml` | `eliminator`, `eliminator_hud`, `eliminator_pause`, `eliminator_hud_anchored_items` | main/hud/pause/hud | Main (main, pause), Hud (hud) | main+pause |
| `MapProfileHideSeek.xml` | `hide_seek`, `hide_seek_hud`, `hide_seek_pause`, `hide_seek_hud_anchored_items`, `hide_seek_pre_game` | main/hud/pause/hud/main | Main / Hud | main+pause |
| `MapProfileMapIsolated.xml` | `map_isolated` | (none; used as a type name in `MapIncludeMainRoads.xml:50`) | Main (l.42) | levels 0+2 |
| `MapProfilePreRace.xml` | `map_prerace` | (none) | none | levels 0+3 |
| `MapProfileRouteIsolated.xml` | `route_isolated` | (none) | none | none |
| `MapProfileTest.xml` | `test` | - | Main | - |
| `MapProfileAccelGraph/Benchmark/FrictionCircle/GearGraph/PolyStats/UpgradeGraph.xml` | graph profiles | - | - | - |

The map renderer is also used for graphs: `accelgraph`, `benchmark` (`A_BenchmarkResults.xaml:597`), `polystats`
(`Resources/Anthem/Global_KitParts.xaml:3330`), `frictioncircle`, `geargraph`, `upgradegraph_akz`.

### 2.2 Includes (51 files)

Road/terrain/route-relevant: `MapIncludeHudRoads.xml` (HUD roads), `MapIncludeMainRoads.xml` (main + pause roads),
`MapIncludeRoutes.xml` (GPS route, group route, stunt party route; included by hud, main, pause),
`MapIncludeMainCommon.xml` (main/pause tiles, track lines, layer groups), `MapIncludeSharedResources.xml`
(atlas slots, icon sizes, tile resources, visible ranges), `MapIncludeColorblindMode{Default,Deuteranopia,HighContrast,Protanopia,Tritanopia}.xml`
(route/track colours, icon atlas path), `MapIncludeSeason{Autumn,Spring,Summer,Winter}.xml` (only
`color_barnfind_border_seasonal`), `MapIncludeMainRegions.xml` (region outlines), `MapIncludeBackgroundAnnotations.xml`
(landmark labels, main/eliminator/hide_seek only), `MapIncludeDebugBackgroundTileLayout.xml` (debug only: not
included by any profile, and not well-formed XML: `<!------------------- -->` at line 4).

Profile includes use `{colorblindmode}` and `{active_season}` placeholders in the path
(`MapProfileBrioHud.xml:28`, `MapIncludeSharedResources.xml:3`).

### 2.3 Inventory counts (stock, the 66 well-formed XML files)

- 638 `<Symbolizer>` elements: 314 with `type=`, 324 that reference a symbolizer template via `resource_key`
  (35 templates: 32 `icon`, 2 `line_fade_lr`, 1 `line_coloured`).
- 514 `<Group>`, 1560 `<Resource>` (attribute spelled `key` 1462 times, `Key` 98 times: both work), 153 `<ResourceGroup>`.
- Filters: 1600 `Filter`, 616 `AndFilter`, 209 `NotFilter`, 192 `OrFilter`, 240 `ResourceFilter`, 8 `InverseFilter`.
  The attribute is `value`, but `Value` also appears (e.g. `MapIncludeHUDAnchoredItems.xml:113-116`).

---

## 3. Symbolizer types (33 seen) and their child elements

Counts are symbolizers of that type (direct + via template). Children are every element seen under that type.

| Type | n | Children seen |
|---|---|---|
| `icon` | 435 | `TransformScale`, `TransformIconPosition`, `TransformTranslate`, `TransformViewOrientation`, `TransformIconOrientation`, `TransformViewClamp`, `TransformViewClip`, `TransformViewBearing`, `TransformRotate`, `Texture`, `TextureAtlas`, `AtlasSlots`, `AtlasPos`, `Atlas`, `ColourPrimary`, `ColourSecondary`, `ColorPrimary` (1, typo), `DynamicSnapSize`, `DynamicSize`, `VisibleRange`, `PlacementRatio`, `SortOrderOffset`, `ViewportAnchoring`, `Visibility`, `animation` |
| `icon_active_championship` | 5 | `TransformScale`, `TransformViewOrientation`, `TransformIconPosition`, `TextureAtlas`, `Texture`, `animation` |
| `line` | 14 | `Size`, `ColourPrimary`, `ColourSecondary`, `OptimizeSplineInterpolationAccuracy`, `animation` |
| `line_coloured` | 34 | `Size`, `DynamicSize`, `ColourPrimary`, `ColourSecondary`, `OptimizeSplineInterpolationAccuracy`, `OptimizeInlinePointThreshold` |
| `line_coloured_fow` | 11 | `Size`, `ColourPrimary`, `ColourSecondary`, `ColorUnrevealed`, `ColorChallenge`, `OptimizeDiscontinuousColourChange`, `SnapSize`, `VisibleRange`, `animation` |
| `line_coloured_noalpha` | 1 | `Size`, colours, `OptimizeDiscontinuousColourChange`, `SnapSize` |
| `line_coloured_noalpha_fow` | 6 | `Size`, `ColourPrimary`, `ColourSecondary`, `ColorUnrevealed`, `ColorChallenge` |
| `line_alphaonly` | 4 | `Size`, `ColourPrimary`, `ColourSecondary` |
| `line_alphaonly_fow` | 3 | `Size`, colours, `ColorUnrevealed` |
| `line_fade_lr` | 17 | `Size`, `DynamicSize` (template in `MapProfileMapIsolated.xml:46-55`), colours, `ColorChallenge`, `VisibleRange`, `OptimizeDiscontinuousColourChange`, `animation` |
| `line_fade_lr_fow` | 3 | `Size`, colours, `ColorUnrevealed` |
| `line_nocaps` | 5 | `Size` (also lowercase `size`, `MapIncludeMainCommon.xml:168,175`), `ColourPrimary`, `animation` |
| `line_outline_outward_caps_fow` | 2 | `Size`, `CapSize`, `DistanceFromCenter`, `DistanceFromSides`, colours, `OptimizeDiscontinuousColourChange`, `SnapSize`, `VisibleRange`, `animation` |
| `line_outline_inward_caps_fow` | 2 | `Size`, `CapSize`, `DistanceFromCenter`, colours, `OptimizeDiscontinuousColourChange`, `SnapSize`, `VisibleRange`, `animation` |
| `dots_coloured` | 3 | `Size`, colours, `DashLength`, `GapLength`, `OptimizeDiscontinuousColourChange`, `RoundEdges` |
| `dots_coloured_fow` | 5 | `Size`, colours, `ColorUnrevealed`, `ColorChallenge`, `DashLength`, `GapLength`, `OptimizeDiscontinuousColourChange`, `SnapSize`, `VisibleRange`, `animation` |
| `dots_coloured_noalpha` | 3 | `Size`, colours, `OptimizeDiscontinuousColourChange`, `SnapSize` |
| `dots_coloured_noalpha_fow` | 4 | `Size`, colours, `ColorUnrevealed`, `ColorChallenge`, `DashLength`, `GapLength`, `OptimizeDiscontinuousColourChange`, `SnapSize`, `VisibleRange`, `animation` |
| `dots_alphaonly` / `dots_alphaonly_fow` | 3 / 4 | `Size`, colours (`ColorUnrevealed`, `DashLength`, `GapLength` on the fow one) |
| `dots_fade_lr` / `dots_fade_lr_fow` | 3 / 4 | `Size`, colours (fow: `ColorUnrevealed`, `ColorChallenge`, `DashLength`, `GapLength`, `OptimizeDiscontinuousColourChange`, `VisibleRange`, `animation`) |
| `vertex_dots` | 3 | `Size`, colours (benchmark graph) |
| `ellipse` | 13 | `Size`, colours, `BorderColor`, `BorderThickness`, `animation` |
| `ellipse_alphaonly` | 2 | `ColourPrimary` |
| `hatch` | 11 | `Size`, colours, `HatchWidth`, `HatchWidthRatio`, `OptimizeSplineInterpolationAccuracy` |
| `expand_solid` | 1 | `Size` (450), colours, `OptimizeSplineInterpolationAccuracy`, `animation` (`MapIncludeMainRegions.xml:3`) |
| `polygon` | 2 | `ColourPrimary` |
| `text` | 1 | `Font`, `Size`, `ColourPrimary` (`MapProfileTest.xml:571`; also in the debug include) |
| `tiles_fow` | 17 | `Texture`, `Tiles`, `Season`, `TransformScale`, `TransformTranslate`, `TransformIconPosition`, `VisibleRange`, `NoiseTexture`, `TexturePriority` |
| `fog_of_war` | 1 | `ColourPrimary`, `OverlayTexture`, `NoiseTexture`, `UseGlass` (`MapProfileBrioHud.xml:104-109`) |
| `group` / `priority_group` | 13 / 3 | `LayerGroupId`, `Mode` (`Basic` 3x, `ElementGroupZValue` 7x) |

Symbolizer attributes: `sort_order` (349), `resource_key` (324), `type` (314), `sort_group` (77 on symbolizers:
`default` 46, `vehicle` 19, `playground` 5, `player` 4, `private_adventure` 3; another 32 template `<Resource>`s carry
`sort_group="default"`, so 277 symbolizers end up in `default` once templates are resolved), `name` (31),
`profile_type_restriction` (25), `profile_track_restriction` (4), `wait_for_load` (4).

### 3.1 Name grammar (inferred from where each variant is used)

- `line` = plain stroke; `_nocaps` = no end caps; `_outline_inward/outward_caps` = two side strokes with caps
  (bridges, raised roads).
- `_coloured` = the colour comes from Primary/Secondary per vertex (graphs give Primary and Secondary different
  colours, e.g. `MapProfileAccelGraph.xml:4-8`).
- `_fade_lr` = soft falloff across the width (used for every road **shadow** and the route shadow).
- `_alphaonly` = writes only alpha; `_noalpha` = writes colour but not alpha. Only the HUD road set uses this split
  (alpha pass at sort 95, colour pass at 106-130), presumably because the HUD map is composited over glass (inferred).
- `_fow` = fog-of-war aware: takes `ColorUnrevealed` (colour inside undiscovered fog) and usually `ColorChallenge`.
- `dots_*` = dashed version; `DashLength`/`GapLength` (values 0.5-1) are probably multiples of `Size` (inferred).
- Colour roles on road symbolizers: `ColourPrimary` = **undiscovered** colour, `ColourSecondary` = **discovered**
  colour (inferred from the wiring: the colour passes of trail, dirt, b, a, tunnel, freeway, shortcut, bridge and raised
  road put `color_undiscovered_road_color` in Primary and a `discovered_*` key in Secondary, e.g.
  `MapIncludeHudRoads.xml:105-106`; exceptions: touchdown ramp uses literal colours, l.229-242, and
  `bottom_layer_road` puts `discovered_double_layer_road_dot_color` in both, l.390-391).

---

## 4. Sizes and units (the important part)

### 4.1 Evidence

| Element | Example | What it proves |
|---|---|---|
| ellipse `Size`, **no factor** | photo challenge region: `photochallenge_boundary_size` = 50/100/150/250/500 when the element's `region_radius_size` tag is 50/100/150/250/500 (default 586) (`MapIncludeMainBucketList.xml:562-579`, used as ellipse `Size` at l.583) | an ellipse `Size` takes the region's radius number 1:1, so it is a **world radius** (metres inferred from the tag name; not proven) |
| icon `TransformScale` of the same region mask | `<TransformScale order="100" factor="1" resource_key="photochallenge_boundary_size"/>` (`MapIncludeMainBucketList.xml:602`) | an icon scale needs `factor="1"` to be world-sized; without it, it is not |
| tiles | `background_size` 22035 `factor="1"` (`MapIncludeSharedResources.xml:744`) vs view bounds z -11269..10750 = 22019 m (`MapProfileBrio.xml:51-56`) | `factor="1"` on a `TransformScale` = world metres |
| barn finds | HUD `barn_find_boundary_size` 586 / jungle 210, both `factor="1"` (`MapIncludeHudBarnFinds.xml:3-4`), picked through the conditional `boundary_size` (l.6-11) and used as ellipse `Size` (l.16, 33). The main file defines its own 390 / 139 `factor="1"` (`MapIncludeMainBarnFinds.xml:6-7`) and uses `boundary_size` both as ellipse `Size` (l.30, 69) and as `TransformScale` (l.48, 88) | the factor sits on the resource because the same value also feeds a `TransformScale` (inferred) |
| region outline | `expand_solid` `Size` 450 + `line` `Size` 18 around a region (`MapIncludeMainRegions.xml:3-19`) | line-family sizes describe map-space widths (inferred: 450 screen units would cover half the screen) |
| road highlight | `line_nocaps` `Size` 11 (`ambient_route_line_size`, `MapIncludeMainAmbientGameplay.xml:229,242`) capped by end icons `TransformScale value="35" factor="1"` (l.253, 265) | the caps are world-sized, so the line they cap is world-sized too (inferred) |
| route preview profiles | `DynamicSize value="3" factor="0"` in the two track-line templates of `map_isolated` (`MapProfileMapIsolated.xml:47,52`; the game shows the Goliath with this profile per the comment at `MapIncludeMainRoads.xml:51`); `DynamicSize value="9"` (`MapProfilePreRace.xml:48`); `DynamicSize value="3" factor="-0.75"` (`MapProfileRouteIsolated.xml:28`). The comment "These need to not be dynamic. Meaning no DynamicSize DynamicOffset etc." (`MapProfileRouteIsolated.xml:25`) sits directly above that DynamicSize, so it does not hold literally | `DynamicSize` is a view-dependent width and plain `Size` the static one (inferred). Only 6 `DynamicSize` elements exist in all map files |
| icon sizes | HUD `all_sunrise_dynamic_size_4x4` 40, pause 75, unrestricted default 54 (used by main, which has no override) (`MapIncludeSharedResources.xml:812, 785, 29`; the default sits in the unrestricted group opened at l.6); in game, player icons did not shrink when the camera moved closer (`tools/make_minimap_43.py:69`) | icon base scale = constant screen size |

### 4.2 Rules (as far as the files show)

| Element | Unit | Changes with zoom? | Confidence |
|---|---|---|---|
| `Size` on line, dots, ellipse, hatch, expand_solid | world metres | **yes**: closer camera = thicker on screen | high for ellipse (value copied 1:1 from a radius tag), medium-high for lines (inferred from the same element + region/highlight cases) |
| `DynamicSize value=V factor=F` | screen-relative; F = how strongly it follows zoom (0 = constant on screen, negative = grows when zoomed out) | by F | medium (only seen on `line_coloured`, `line_fade_lr`, `icon`) |
| `TransformScale value/resource_key` without factor | screen units | no | high |
| `TransformScale ... factor="1"` | world-scaled | yes | high for single steps (tiles, region masks) |
| `TransformScale` second step `value="0.5" factor="1"` (the mod's multiplier trick, `tools/make_minimap_35.py:35`) | multiplier | **unknown**: either a pure ratio, or a ratio that also follows zoom | open (see 11) |
| `factor="0.8"` (90 uses: `sunrise_snap_size_*`, milestone offsets/sizes) | partly world-scaled (inferred) | partly | low |

Other size elements: `CapSize` (bridge 30, raised 20), `DistanceFromCenter` (0.32 / 0.4, fraction of `Size`),
`DistanceFromSides` (0.5), `SnapSize value="60" pull="false"` (25 uses, purpose unknown), `DynamicSnapSize`
(icons, screen-space snap/declutter radius, inferred), `BorderThickness` (ellipse border, 10), `HatchWidth`,
`HatchWidthRatio`.

### 4.3 What makes the HUD roads look fat next to the car

1. **Road `Size` is in metres and the minimap camera is much closer than stock.** Stock HUD camera: distance
   500-700, projection cap 2400 on a 300x300 map (`Controls/HUDAnnaControl.xaml:22-23, 1415-1425`). VCCC-Minimap:
   distance 170/170, projection cap 242 on a 460x660 map (mod `Controls/HUDAnnaControl.xaml:31-32, 2949-2957`).
   With the project's own rule "projection cap = 1.42 x distance gives the standing-still view"
   (`tools/make_navi_v42.py:2-6`; the ratio is carried over from builds 23-29, 262/184, rather than measured, and the
   stock cap 2400 is 4.8x its distance, so stock is not cap-limited at all), stock shows about 710 m across 300 units (~2.4 m per unit) and the mod about
   242 m across 460-660 units (~0.37-0.53 m per unit) (inferred: which map dimension the projection size spans is
   not known). The same 11.5 m road is therefore **~4.5-6.4x thicker on screen** than in stock: about 22-31 units for
   the colour pass and 30-43 units for the 16 m shadow, against ~5 units in stock.
2. **The player arrow was shrunk** to 40 x 0.18326 of its stock scale (mod `MapIncludeHudVehicles.xml:325-326`,
   base `vccc_player_size_4x4` = 40 in the HUD group of the mod's `MapIncludeSharedResources.xml`); the build history
   multiplies out to about that (`0.35 x 1.1 x 0.6 x 1.05 x 0.756` = 0.18337, `tools/make_minimap_37.py:25`,
   `tools/make_minimap_43.py:53-69`; the shipped value is 0.18326).
3. **The arrow fills only part of its atlas cell**: measured on cell (5,0) of `ForteMapIconSheet` (1024x512 BC7,
   128 px cells; alpha > 127 bounding box, multi-subset blocks approximated by `tools/bc7.py approx_block`):
   stock arrow 50% wide x 56% tall, the VCCC-CarArrow chevron 59% x 84%. VCCC-Minimap ships its own copy of the
   sheet (`mods/VCCC-Minimap/mediapc/UI/Textures/data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin`)
   whose cell (5,0) measures 59% x 79%.
4. **Three passes per road, the widest wins**: shadow `line_fade_lr(_fow)` 16, alpha pass 11.5, colour pass 11.5.
5. **The map art has roads painted in it.** Level-3 tiles are 2.69 m per texel and their painted roads are 3-4
   texels wide, i.e. 8-11 m (measured on `Map_Brio_Summer.zip` `3-4-4.swatchbin`, decoded to
   `work/knowledge_x/map-roads/tiles/`; the 2.69 m/texel figure is exact arithmetic, the 3-4 texel road width was not
   re-measured in the fact-check: unverified). The mod draws that art under the vector roads at alpha 90 (mod
   `MapProfiles/MapProfileBrioHud.xml:106`), so each vector road sits on a blurry grey band ~15-30 units wide.
6. Map size and HUD scale do **not** change the road/arrow ratio (both scale together).

---

## 5. Roads

### 5.1 Road tags (from the filters)

| Tag | Values seen |
|---|---|
| `road_type` | `trail`, `dirt`, `b`, `a`, `freeway`, `shortcut`, `bridge`, `raised_road`, `bottom_layer_road`, and `evolving_world` (only inside colour resources) |
| `evolving_world_road_type` | same set as `road_type` (every road group ORs both) |
| `is_tunnel` | `true` (tunnel group; every other group has `NotFilter is_tunnel=true`) |
| `touchdown_ramp` | `true` |
| `road_level` | `level`, `lower`, `low`, `high`, `higher` (via `CloneGroup`) |

`CloneGroup base_filter_tag="road_level" base_filter_value="level"` with `CloneEntry` lower -2, low -1, high +1,
higher +2 (`MapIncludeHudRoads.xml:50-55`, `MapIncludeMainRoads.xml:56-61`) copies the group marked
`<UseForCloning/>`, which is only `a roads` in both files (`MapIncludeHudRoads.xml:150`, `MapIncludeMainRoads.xml:155`),
once per stacking level with the sort order shifted (inferred: so overpassing A-roads layer correctly). Edits to the
`a roads` group carry into the clones (inferred).

### 5.2 HUD roads: `MapIncludeHudRoads.xml` (11 groups, 34 symbolizers)

Sizes are metres (see 4). P = Primary (undiscovered), S = Secondary (discovered), U = ColorUnrevealed.

| Group (line) | Pass | Type | sort | Size | Colours |
|---|---|---|---|---|---|
| trail (57) | shadow | dots_fade_lr_fow | 90 | 5 | dots shadow 0,0,0,40 |
| | alpha | dots_alphaonly_fow | 95 | 5 | a 80 / 145, U `color_unrevealed_road` |
| | colour | dots_coloured_noalpha_fow | 107 | 5 | P undiscovered, S **offroad** orange, SnapSize 60 |
| dirt roads (89) | shadow | line_fade_lr_fow | 90 | 16 | 0,0,0,32 |
| | alpha | line_alphaonly_fow | 95 | 11.5 | a 80 / 145 |
| | colour | line_coloured_noalpha_fow | 108 | 11.5 | P undiscovered, S offroad orange |
| b roads (119) | shadow / alpha / colour | as dirt | 90 / 95 / 109 | 16 / 11.5 / 11.5 | S `discovered_road_color` |
| a roads (149) | shadow / alpha / colour | as dirt | 90 / 95 / 110 | 16 / 11.5 / 11.5 | S `discovered_road_color`; `UseForCloning` |
| tunnel (180) | 6 passes | line_alphaonly 12, line_coloured_noalpha_fow 12, line_alphaonly 10, line_coloured_noalpha_fow 10 (35,35,35), dots_alphaonly_fow 6, dots_coloured_noalpha_fow 6 | 90/95/90/95/99/100 | 12/12/10/10/6/6 | dark core with dashed centre |
| touchdown ramp (226) | dots / alpha / line | dots_coloured_noalpha 5, line_alphaonly 11.5, line_coloured_noalpha 11.5 | 112 / 95 / 111 | 5 / 11.5 / 11.5 | S 246,137,51 orange line, white/grey dots |
| freeways (249) | shadow / alpha / colour | line_fade_lr, line_alphaonly (a 128/178), line_coloured_noalpha_fow | 90 / 95 / **130** | 16 / 11.5 / 11.5 | |
| shortcut (277) | shadow / alpha / colour | dots_*, Dash 1 Gap 1 | 90 / 95 / 106 | 4 | S shortcut teal 52,224,183 |
| bridge (316) | shadow / core / outline | line_fade_lr 7, line_coloured_fow 5, line_outline_outward_caps_fow 16 (CapSize 30, DistanceFromCenter 0.32, DistanceFromSides 0.5) | 90 / 107 / 107 | 7 / 5 / 16 | |
| raised_road (352) | shadow / core / outline | line_fade_lr 7, line_coloured_fow 5, line_outline_inward_caps_fow 14 (CapSize 20, DistanceFromCenter 0.4) | 90 / 107 / 107 | 7 / 5 / 14 | |
| bottom_layer_road (387) | dots | dots_coloured_fow, Dash 0.5 Gap 1 | 108 | 2 | 66,66,66 |

Notes: the HUD gives freeway, A, B and dirt the **same width** (11.5); only colour and sort order differ. Bridges and
raised roads use the pause-map widths (5 core), so on the HUD a bridge deck is narrower than the road it joins.

### 5.3 Main and pause roads: `MapIncludeMainRoads.xml` (11 groups, 25 symbolizers)

Two passes per paved class (shadow `line_fade_lr`, colour `line_coloured_fow`) and no alpha split, except the
shortcut, which keeps the HUD's three dotted passes including `dots_alphaonly_fow` / `dots_coloured_noalpha_fow`
(l.276-318). 24 of the 25 symbolizers have `VisibleRange resource_key="roads_visible_range"` (the shortcut alpha pass,
l.290-297, has none). The range is 0/0/0/0 = always (l.47); `map_isolated` sets `max_distance` 3200 to hide roads
on far views and stay under the primitive limit (l.50-54).

| Class | Shadow size | Colour size | Colour sort | vs HUD colour size |
|---|---|---|---|---|
| freeway | 9 | 8 | 110 | 11.5 |
| a | 7 | 6 | 109 | 11.5 |
| b | 6 | 5 | 108 | 11.5 |
| dirt | 7 | 5 | 107 | 11.5 |
| trail (dots) | 5 | 5 | 106 | 5 |
| tunnel (no shadow pass) | - | 7 road colour (sort 75), 4 dark 35,35,35 (80), dots 3 (106) | 75 / 80 / 106 | 12/10/6 |
| touchdown | dots 2 (110), line 5 (109) | | | 5 / 11.5 |
| shortcut | 4 (+ alpha 4, colour 4) | | 106 | 4 |
| bridge / raised | 7 / 5 / 16 (caps 30) and 7 / 5 / 14 (caps 20) | | 107 | same as HUD |
| bottom_layer | dots 2 | | 108 | 2 |

### 5.4 Road colours

| Resource | HUD (`MapIncludeHudRoads.xml`) | Main/pause (`MapIncludeMainRoads.xml`) |
|---|---|---|
| `color_primary_road_shadow` / `secondary` | 0,0,0,32 (l.3-4) | 0,0,0,128 (l.3-4) |
| `color_trail_road_dots_shadow` | 0,0,0,40 | 0,0,0,80 |
| `color_discovered_road_color` | 165,165,165 | 247,247,247 |
| `color_undiscovered_road_color` | 80,80,80 | 128,128,128 |
| `color_discovered_offroad_color` | 255,125,80 | same |
| `color_discovered_shortcut_color` | 52,224,183 | same |
| `color_discovered_double_layer_road_dot_color` | 66,66,66 | same |
| `color_unrevealed_road` | 80,80,80 | 128,128,128 |
| `color_unrevealed_road_dotshadow` | 0,0,0,40 | (not defined) |
| `color_challenge` | 255,242,0 | same |
| `color_evolving_world` | 149,24,237 (mod: 177,44,150) | 149,24,237 (mod: 177,44,150) |

`discovered_road_color`, `discovered_offroad_color`, `discovered_shortcut_color`,
`discovered_double_layer_road_dot_color` are **conditional resources**: default = the plain colour, value
`color_evolving_world` when the element has `road_type=evolving_world` (`MapIncludeHudRoads.xml:20-46`). There is one
discovered colour for all paved classes; a per-class colour needs new resource keys.

---

## 6. Routes and track lines

`MapIncludeRoutes.xml` (included by hud, main, pause and the mode profiles):

| Item | Value | Line |
|---|---|---|
| `route_waypoint_size` | main 21, pause 30, hud 20 | 3, 9, 15 |
| `route_hotspot_size` | main/pause = `all_sunrise_dynamic_size_2x2`, hud 41 | 4-6, 10-12, 16 |
| `route_line_size` | 13 (no restriction) | 20 |
| `route_line_size` | 7 in a group restricted by `profile_track_restruction="expansion_two"` (misspelled attribute) | 22-24 |
| route shadow | `line_fade_lr` sort 110, 0,62,76,255 | 48-52 |
| route line | `line_coloured` sort 156, `color_player_route` | 53-57 |
| group route | `line_coloured` sort 163, `color_group_route` | 88-92 |
| stunt party route | `line_coloured` sort 161, `color_stunt_party_route` 255,85,203 | 119-123 |
| waypoint / hotspot icons | atlas 2x2 icons: route 166-167 (l.64-83), group route 164-165 (l.94-114), stunt route from 162 (l.125-) | 64-130 |

The misspelled `profile_track_restruction` is probably ignored, so the second group would apply everywhere and the
route line is 7 m in every profile (inferred; the attribute is spelled correctly 33 times elsewhere: 28
`ResourceGroup`s, 4 `Symbolizer`s, 1 `Resource`). (unverified in game)

Route colours per colour-blind mode:

| Mode | `color_player_route` | `color_group_route` | `track_color_default` |
|---|---|---|---|
| Default | 62,237,255 | 11,216,94 | 62,237,255 |
| Deuteranopia | 255,250,0 | 139,252,18 | 255,250,0 |
| HighContrast | 62,237,255 | 11,216,94 | 62,237,255 |
| Protanopia | 255,250,0 | 89,220,30 | 255,250,0 |
| Tritanopia | 62,237,255 | 11,216,94 | 62,237,255 |
| VCCC-Minimap (Default) | 255,255,255 | 138,43,226 | unchanged |

Track lines: HUD `symbolizer_track_route` = `line_coloured` Size 14, sort 164 (`MapProfileBrioHud.xml:51-55`);
main/pause `track_line_size` 8 (`MapIncludeMainCommon.xml:3`) in two `line_fade_lr` templates sort 110/111 (l.106-117).
Isolated/prerace previews use `DynamicSize` 3 / 9 (section 4.1).

---

## 7. Terrain tiles (map art)

### 7.1 Data

`media/UI/Textures/data_bound/Map_Brio_{Autumn,Spring,Summer,Winter}.zip`, 85 entries each, named
`<level>-<x>-<y>.swatchbin`, every one 1024x1024 BC1 (swatchbin format 0, 524,428 bytes = 140 header + 1024*1024/2).
Satellite-style art with roads, rivers and fields painted in.

| Level | Tiles | Whole map | Metres per texel | Used by (stock) |
|---|---|---|---|---|
| 0 | 1x1 | 1024 px | 21.5 | every profile that includes `MapIncludeMainCommon` (sort 0, always, l.35-43: main, pause, and the eliminator/hide_seek main/pause/pre_game profiles), `brio_map_cache`, `map_isolated`, `map_prerace` |
| 1 | 2x2 | 2048 px | 10.8 | resources defined (`MapIncludeSharedResources.xml:749,753-754`), no symbolizer uses them |
| 2 | 4x4 | 4096 px | 5.4 | main **and pause** profiles (the MainCommon symbolizer has only a track restriction) when camera distance >= 2500 (fade-in 2400-2500) (`MapIncludeMainCommon.xml:44-53`); `map_isolated` |
| 3 | 8x8 | 8192 px | 2.69 | main below 2400 (MainCommon l.54-64, restricted to `main`), pause always (`MapProfileBrioPause.xml:32-42`), prerace, eliminator/hide_seek pause; **VCCC HUD** |

Placement resources (`MapIncludeSharedResources.xml:742-759`, restricted to `main,pause` + track `brio`):
`background_size` 22035 factor 1, `background_offset` x -12548 z -11281 factor 1 (covers x -12548..9487,
z -11281..10754), `background_tiles_N` horizontal/vertical, `background_textures_N(_load_on_demand)` =
`Data_Bound\Map_Brio_[season]\N.png` with `texture_season_replace_string` `[season]`. `.png` in the path resolves to the
`.swatchbin` (inferred from the archive contents).

### 7.2 Stock HUD has no map art

`MapProfileBrioHud.xml` has no `tiles_fow` symbolizer and does not include `MapIncludeMainCommon.xml`, and the tile
resources are restricted to `main,pause`, so the **stock minimap draws only vector roads over the fog/glass**.
VCCC-Minimap adds `hud` to that restriction (mod `MapIncludeSharedResources.xml:745`) and two `tiles_fow` symbolizers
inside the `FogOfWar` group (mod `MapProfileBrioHud.xml:105-106`): sort 0 level 3 at alpha 0, sort 1 level 3 tinted
140,140,148 alpha 90 with `VisibleRange vccc_tiles_visible_range` (all 0 = always, l.52). (The comment on line 106 says
stock uses level 2; that is not true of the current stock file.) The pause tiles get the same 140,140,148 tint
(mod `MapProfileBrioPause.xml:34`).

---

## 8. Fog of war

- HUD: one symbolizer (`MapProfileBrioHud.xml:103-113`): `fog_of_war` sort 9, `ColourPrimary` white,
  `OverlayTexture` `Data_Bound\Horizon_Map\HUDFogOfWarPattern.png` scale 20 (a 2x2 px BC7 texture),
  `NoiseTexture` `FogOfWarNoise.png` scale 50 (1024x1024 BC7), `UseGlass IsUsingSubGraph="true"`. Filter
  `identity=z`: the comment says the game always adds an identity-z element (l.110-111), so this group always draws.
- Main/pause: no `fog_of_war` symbolizer; the MainCommon tiles are `tiles_fow` with `NoiseTexture FogOfWarNoise.png`
  (`MapIncludeMainCommon.xml:42, 51, 62`). The pause profile's own level-3 `tiles_fow` has no `NoiseTexture`
  (`MapProfileBrioPause.xml:33-40`). Both textures are format 9 in `media/UI/Textures/data_bound/Horizon_Map.zip`
  (`HUDFogOfWarPattern` 2x2, 156 bytes; `FogOfWarNoise` 1024x1024).
- Roads: every `_fow` symbolizer takes `ColorUnrevealed` for roads inside the fog (HUD `color_unrevealed_road`
  80,80,80; main 128,128,128).
- Draw order in the HUD: (mod tiles 0-1) < fog 9 < road shadows 90 < alpha 95 < road colours 106-130.

---

## 9. Draw order (stock HUD profile with all its includes)

From `sort_orders.py` on `MapProfileBrioHud.xml`:

| sort | What |
|---|---|
| 9 | fog of war |
| 21-24 | photo-challenge / treasure-hunt regions |
| 90 | all road shadows (+ tunnel alpha) |
| 95 | road alpha passes (+ tunnel colour) |
| 99-100 | tunnel dashes |
| 106-112 | shortcut 106, trail/bridge/raised 107, dirt + bottom layer 108, b 109, a 110, touchdown 111-112 |
| 110 | route shadow (same as A-road colour) |
| 130 | freeway colour; ambient road-highlight caps 130-131, highlight line 140 |
| 150-155 | barn-find / region ellipses, expedition hatch |
| 156 | route line |
| 161-167 | stunt route 161, group route 163, track 164, waypoint/hotspot icons 162-167 |
| 180-183 | vehicle group (`LayerGroupId vehicle`), other players, computer-driven cars (drivatars) |
| 199-202 | arrows/shadows, event group (`default`), playground |
| 325-500 | event/activity icons (350: 183 symbolizers) |
| 600-603 | local player |
| 605-1000 | activations, beauty spots, trailblazer ends |

`group`/`priority_group` symbolizers with `LayerGroupId` gather icons with the same `sort_group` into one layer;
`Mode ElementGroupZValue` vs `Basic` sets how they sort inside it (inferred). `SortOrderOffset` (20 uses, resource
`common_sort_order_offset` = +1000 when `increase_sort_priority=true`, `MapIncludeSharedResources.xml:827-833`) lifts
single elements.

---

## 10. Resources

| Kind | Attributes | Example |
|---|---|---|
| colour | `r g b a` (a may be fractional, e.g. 127.5) | `MapIncludeHudRoads.xml:3` |
| scalar | `value` [`factor`] | `route_line_size`, `background_size` |
| vector | `x y z` [`factor`] [`is_linear`] | `background_offset`, `star_offset_*` |
| atlas slots / position | `x_slots y_slots` / `x y` | `atlas_4x4` = 8x4 slots (`MapIncludeSharedResources.xml:25`) |
| texture | `value` [`load_on_demand`], or `filepath x y x_slots y_slots load_on_demand` | `background_textures_3` |
| tiles | `horizontal vertical` | `background_tiles_3` |
| season | `texture_replace_string` | `texture_season_replace_string` |
| visible range | `min_distance min_fade_distance max_fade_distance max_distance` | below |
| symbolizer template | `type sort_order [sort_group]` + children; used by `<Symbolizer resource_key=...>` | `symbolizer_track_route` |
| predicate | only filter children; used by `<ResourceFilter resource_key=...>` | `is_campaign_event` |
| conditional | `<DefaultValue .../>` + `<Value ...><Filter/></Value>`; evaluated per element | `discovered_road_color` |

Restriction attribute values seen (counted on every element; 45 `ResourceGroup`s, 25 `Symbolizer`s and 7
`Resource`s carry `profile_type_restriction`): `hud` (22), `main` (20), `main,pause` (16), `main, pause` (4), `pause`
(14), `map_isolated` (1); `profile_track_restriction="brio"` (33: 28 groups, 4 symbolizers, 1 resource). An override
replaces a value: `MapIncludeSharedResources.xml` defines `all_sunrise_dynamic_size_*` in an unrestricted group
(l.6-14) and again in the `pause` (l.783-787) and `hud` (l.810-814) groups further down. Whether the later definition
wins or the type-restricted one wins is not distinguishable from the files, because every override seen is both later
and more specific (inferred).

**VisibleRange** works on camera distance: hidden below `min_distance`, fading in to full at `min_fade_distance`;
full up to `max_fade_distance`, gone at `max_distance`; 0 = no limit. Proof: level-2 tiles 2400/2500 min and level-3
tiles 2400/2500 max cross-fade (`MapIncludeMainCommon.xml:52, 63`); HUD event icons `static_icon_visible_range`
min 330/360 (`MapIncludeSharedResources.xml:796`), which is why they never show at a closer zoom.

---

## 11. Camera (minimap and other views)

### 11.1 Minimap: `Controls/HUDAnnaControl.xaml`

Two views share the same resources: `MapViewControllerTrackingMiniMap` + `MapCustomRenderElement MapProfile="hud"`
(stock l.1648-1669) and `MapViewControllerTrackingMiniMapAnchoring` + `hud_anchored_items` (l.1674-1694; edge
arrows; also takes `ViewportExtentTop/Bottom`). Both: `IsRotatedToCarHeading="true"`,
`ElementToTrack`, `ViewContextDataSource`. The map sits inside an `FZMaterial` with
`OpacityMask = A_Brush_MapOpacity` (`Textures/Anthem/HUD/ANNA/Minimap_OpacityMask.png`; brushes l.379-384, style
`A_Style_FZMaterial_MapOpacity` l.386-430), switched by five `MultiDataTrigger`s to the other five masks
(WithDestination, AutoDrive With/NoDestination, MapOnly, MapOnly_WithDestination; setters at l.~393-427). The mod keeps
the same brushes and style (mod l.1823-1830) and applies it to the map's `FZMaterial` (mod l.4724).

| Resource | Stock (l.1415-1425, 22-23) | VCCC-Minimap (mod l.2947-2957, 31-32) |
|---|---|---|
| `A_Double_MiniMap_MinSpeed` / `MaxSpeed` | 2 / 50 | 999 / 1000 (speed zoom off) |
| `A_Double_MiniMap_MinDistance` / `MaxDistance` | 500 / 700 | 170 / 170 |
| `A_Double_MiniMap_MinFOV` / `MaxFOV` | 55 / 55 | 55 / 55 |
| `A_Double_MiniMap_MinElevation` / `MaxElevation` | 60 / 60 | 50 / 50 |
| `A_Double_MiniMap_PositionInViewportY` / `X` | -0.3 / 0 | -0.5 / 0 |
| `A_Double_MiniMap_MaxiumProjectionSize` (game's spelling) | 2400 | 242 |
| `A_Double_Map_Width` / `Height` | 300 / 300 | 460 / 660 |
| `A_Color_Minimap_Background` | #26FFFFFF (l.107) | #26FFFFFF, unchanged (mod l.1550) |
| opacity mask (all 6) | 300x300 (HiRes 600x600) format 9, in `media/UI/Textures/(HiRes/)Anthem.zip` `HUD/ANNA/`; feathered: every alpha value 0-255 occurs, edge-region blocks ramp e.g. 12 -> 129 -> 241 (decoded with `tools/bc7.py`; about half the blocks use multi-subset modes it cannot decode) | 400x380 (HiRes 800x760) format 9, every texel alpha 204 in all 12 files |

Behaviour recorded in game (tracked tool docstrings):
- Speed blends distance between `MinDistance` (at `MinSpeed`) and `MaxDistance` (at `MaxSpeed`), speed presumably in
  m/s (`tools/make_minimap_11.ps1:3-12`). That FOV and elevation blend the same way is inferred from the Min/Max pairs;
  no tool docstring records it.
- `MaxiumProjectionSize` is the zoom-out limit of the game's own speed zoom "and the value that actually moves the
  view" (`tools/make_minimap_11.ps1:8-9`); with distance fixed at 170 the view still opened up to the cap (614) at
  speed until the cap was set to the standing-still value 242 (`tools/make_navi_v42.py:3-6`).
- Projection cap ~= 1.42 x distance reproduces the standing-still view (262/184 and 242/170, same file).
- Player icons do not shrink when the camera moves closer (`tools/make_minimap_43.py:69`).
- Elevation: (unverified, conflicting evidence). The pause-menu map tile uses 0 with FOV 90 (below), which suggests
  the angle is measured from straight down. But the in-game note at `tools/make_minimap_43.py:52` says 45 "looked
  zoomed out: it shows far more ground ahead" than the stock 60, which fits an angle measured from the horizon
  (lower = flatter). The pause tile uses a different controller (`MapViewControllerTracking`), so the two may not
  share a convention.

### 11.2 Other views

| View | Where | Settings |
|---|---|---|
| Pause-menu map tile | `Scenes/Anthem/A_PauseMenu.xaml:364-375` | `MapViewControllerTracking`, not rotated, elevation 0, FOV 90, `PositionInViewportY` -0.1, distance from `A_Converter_MapTileZoomLevel` = 650 (400 for ExpansionTwo) (l.56-58) |
| Main map | `Scenes/Anthem/A_Map.xaml:205-226, 672-683` | `MapViewControllerInteractive`, `MinMapDistance`/`MaxMapDistance` bound to track data, `ZoomSpeed` 3, `CursorScaleFactor` 0.75, inertia springs; `Roll` from `DisplayTrackMapRotation` |
| Icon test map | `Scenes/Anthem/A_IconTestMap.xaml:42-60` | distance 600-2500 |
| Thumbnails / route cards | `Shared_Campaign.xaml:966`, `Shared_Rivals.xaml:155`, `A_RivalsSelect.xaml:389`, `Shared_EventBlueprints.xaml:2464, 2734`, `A_LoadSaveRoute.xaml:51, 286` | `MapViewControllerWindowed`: `MinMapHeight` (1000/1800), `InterpolationTime`, `DesiredMargin` |

---

## 12. VCCC-Minimap vs stock (map files only)

10 of the 67 map XML files differ (diff of `work/stock/UI` vs the mod zip):

| File | Changed lines | What |
|---|---|---|
| `MapIncludeHudRoads.xml` | 2 | `color_evolving_world` 177,44,150 |
| `MapIncludeMainRoads.xml` | 2 | same |
| `MapProfileBrioHud.xml` | 5 | tile art in the HUD (7.2), `vccc_tiles_visible_range` |
| `MapProfileBrioPause.xml` | 2 | tile tint 140,140,148 |
| `MapIncludeColorblindModeDefault.xml` | 6 | route colours (section 6) |
| `MapIncludeSharedResources.xml` | 26 | `hud` added to the tile group; event icons off (`static_icon_visible_range` 50000/50030); HUD icon sizes at 45%; new `vccc_*` size keys; `color_convoy` 11,216,94 -> 138,43,226 |
| `MapIncludeHudVehicles.xml` | 129 | player icons (sizes, colours, groups) |
| `MapIncludeMainVehicles.xml` | 16 | world-map player arrows |
| `MapIncludeHUDAnchoredItems.xml` | 14 | edge arrows |
| `MapIncludeHideSeek.xml` | 6 | mode icon sizes |

**No road width (`Size`) is changed in the current mod**, in either road file, and `MapIncludeRoutes.xml` is stock
(checked against `mods/VCCC-Minimap/mediapc/UI.zip` as of 2026-11-21; earlier builds are not covered).

---

## 13. Knobs for a thin, crisp "Google Maps" minimap

Target look: roads thinner than the arrow, a visible hierarchy (freeway > A > B > dirt > trail), little or no halo.
All values are world metres (section 4) and only affect the HUD if they go in `MapIncludeHudRoads.xml`
(the pause/main map uses `MapIncludeMainRoads.xml`). `MapIncludeHudRoads.xml` is included by all three HUD profiles
(`hud`, `eliminator_hud`, `hide_seek_hud`), so the mode HUDs change too.

### 13.1 Road widths (HUD only). Confidence: thinner = high; exact numbers = medium

About 0.25-0.3 of stock, keeping each class's internal ratios. At the current zoom (~0.37-0.53 m per UI unit,
inferred) an A-road core of 3 m draws ~6-8 units wide instead of ~22-31.

| Group | Pass | Stock | Try |
|---|---|---|---|
| freeways | shadow / alpha / colour | 16 / 11.5 / 11.5 | 4.5 / 3.5 / 3.5 |
| a roads | shadow / alpha / colour | 16 / 11.5 / 11.5 | 4 / 3 / 3 |
| b roads | shadow / alpha / colour | 16 / 11.5 / 11.5 | 3.5 / 2.5 / 2.5 |
| dirt roads | shadow / alpha / colour | 16 / 11.5 / 11.5 | 3 / 2 / 2 |
| trail (dots) | all three | 5 | 1.5 |
| shortcut (dots) | all three | 4 | 1.2 |
| tunnel | 12 / 12 / 10 / 10 / 6 / 6 | | 3.5 / 3.5 / 2.5 / 2.5 / 1.5 / 1.5 |
| touchdown ramp | dots 5, lines 11.5 | | dots 1.5, lines 3 |
| bridge | shadow 7, core 5, outline 16 (CapSize 30) | | 3.5, 2.5, 4.5 (CapSize 8.5) |
| raised_road | shadow 7, core 5, outline 14 (CapSize 20) | | 3.5, 2.5, 4 (CapSize 5.7) |
| bottom_layer_road | dots 2 | | 1 |
| HUD track line | `symbolizer_track_route` 14 (`MapProfileBrioHud.xml:52`) | | 4 |
| HUD route line | `route_line_size` 7 or 13 (shared) | | 3.5-4 via a new `<ResourceGroup profile_type_restriction="hud">` placed after line 24 of `MapIncludeRoutes.xml` (later and more specific, so it wins under either override rule, see 10; inferred) |

Shadow rule of thumb: shadow = core + 1 m. For a halo-free look set the shadow `Size` equal to the core. (The alpha
passes already equal the core in stock for every class, so only the shadow passes stick out.)

### 13.2 Painted roads under the vector roads. Confidence: medium

With thin vector roads, the 8-11 m roads painted into the level-3 art show as a soft grey band. Lower the art alpha
in mod `MapProfileBrioHud.xml:106` (`ColourPrimary ... a="90"`) to ~30-45, or 0 for vector roads only.

### 13.3 Hierarchy by brightness. Confidence: medium-high

One `discovered_road_color` feeds all paved classes. Add keys (e.g. a freeway colour ~225, A ~190, B ~160 grey) as
conditional resources shaped like `discovered_road_color` (`MapIncludeHudRoads.xml:20-25`, keep the evolving-world
value) and point each group's `ColourSecondary` at its own key. Thin lines need more contrast than fat ones.

### 13.4 Making it "dynamic"

- **Gentle speed zoom only above 75 mph**: `MinSpeed` 33.5, `MaxSpeed` ~45 (m/s, inferred), `MinDistance` 170,
  `MaxDistance` ~230, `MaxiumProjectionSize` ~1.42 x 230 = ~330. World-sized roads thin out as the view opens, like a
  navigation app. Risk: an earlier build "zoomed out and stayed out"; the cap is what moves the view (11.1).
  Confidence: medium-low.
- **Detail by zoom**: give trails, dirt and shortcuts a `VisibleRange` with `max_fade_distance`/`max_distance` just
  above the close distance (e.g. 200/215) so minor roads fade when the speed zoom pulls out. Same mechanism as
  `roads_visible_range` in the main file. Only useful together with a speed zoom. `VisibleRange` has been seen on
  `dots_fade_lr_fow` and `dots_coloured_noalpha_fow` (main trail/shortcut), but never on `line_fade_lr_fow`,
  `line_alphaonly_fow`, `dots_alphaonly_fow` or `line_coloured_noalpha_fow`, the types the HUD dirt road and the
  trail/shortcut alpha passes use (unverified that they honour it). Confidence: medium-low.
- **Constant-width roads**: replace `<Size value=.../>` with `<DynamicSize value="3" factor="0"/>` so width no longer
  follows zoom. Only seen on `line_coloured`/`line_fade_lr`; untested on the `_fow`/`_noalpha` types (a road that
  disappears = not supported). Confidence: low-medium.

### 13.5 Edge fade

The stock map already fades out at its edges through `Minimap_OpacityMask` (300x300, feathered). The VCCC copies are
a flat 204 (400x380 and HiRes 800x760, six state masks each, `mods/VCCC-Minimap/mediapc/UI/Textures/(HiRes/)Anthem/HUD/ANNA/`).
Drawing a gradient into those 12 textures (format 9 / BC7, `tools/bc7.py` encodes modes 5/6) gives a centre-to-edge
or bottom fade. Confidence: medium-high (stock does it, and the current mod still applies the mask through
`A_Style_FZMaterial_MapOpacity`, mod `HUDAnnaControl.xaml:1830, 4724`). Note: the comment at
`tools/make_minimap_43.py:67` ("No centre-to-edge fade: no opacity masks") is contradicted by these files.

### 13.6 How to read the result

Take a screenshot standing still, measure in pixels the arrow's width and an A-road's colour band, and convert with
1 UI unit = (screen height / 1080) x HUD scale pixels. Check: road band / arrow width ~0.5-0.8 for the Google look.
Then a second screenshot with `MinDistance`/`MaxDistance` doubled (340): if the road band halves, road `Size` is
confirmed world-sized; if the arrow also halves, the `factor="1"` multiplier on the arrow follows zoom (11, open
questions).

---

## 14. Open questions

1. Chained `TransformScale` with `factor="1"` (the mod's second-step multipliers): pure ratio, or a ratio that also
   follows zoom? Decides whether the road/arrow ratio stays fixed when the camera moves.
2. Which world extent `MaxiumProjectionSize` measures (map width, height, or diagonal), so metres per UI unit can be
   computed exactly.
3. Whether line `Size` is the full width or half width (assumed full). Note that the ellipse `Size` takes a
   radius (4.1), so a half-width reading for lines is not ruled out.
4. Whether `DynamicSize` is honoured by `line_coloured_noalpha_fow` / `line_alphaonly_fow`.
5. Whether `profile_track_restruction` (misspelled) is ignored, i.e. whether the route is 7 m everywhere.
6. What `SnapSize value="60" pull="false"`, `OptimizeDiscontinuousColourChange` and `ColorChallenge` do on screen.
7. What the HUD alpha-only passes look like against the glass (dark band, or a cut-out).

---

## 15. Fact-check notes

Re-checked against `work/stock/UI` (all 67 map XML files; 66 parse, the debug include does not), a fresh extract of
`mods/VCCC-Minimap/mediapc/UI.zip` (68 map/HUD entries, to `work/knowledge_x/map-roads-fc/mod`), the four
`Map_Brio_*.zip`, `Horizon_Map.zip`, the stock and mod `Minimap_OpacityMask*` and `ForteMapIconSheet` textures, and the
quoted tool docstrings. Confirmed unchanged: all counts in 2.1-2.3 and 3 (638 symbolizers, 35 templates with 32
`icon`, 33 types, 514 groups, 1560 resources with 1462/98 key spellings, 153 resource groups, every filter count,
24 profiles, 51 includes), both road tables in 5.2/5.3 (every Size, type, sort order and colour), the colour table in
5.4, route values and colour-blind colours in 6, tile archive facts in 7.1 (85 entries x 4 seasons, all 1024x1024,
format 0, 524,428 bytes), the HUD draw-order table in 9 (350 = 183 symbolizers), the camera values in 11.1, and the
10-file / changed-line table in 12.

Corrected:
- 2.1 / 7.1: the pause profile includes `MapIncludeMainCommon` (`MapProfileBrioPause.xml:25`), so it also draws the
  level-0 tiles and the far-distance level-2 tiles, not only its own level 3.
- 3: `sort_group` counts ("default 82 incl. templates") replaced by the real figures (46 direct, 32 template
  resources, 277 effective).
- 3.1: road colour roles have two exceptions (touchdown ramp, bottom layer); the Primary/Secondary meaning is inferred.
- 4.1: photo-challenge evidence downgraded from "proves metres" to "copies a radius tag 1:1"; barn-find row
  rewritten (the ellipse uses the conditional `boundary_size`; main values are 390/139, not 586); ambient cap lines
  are 253/265, not 256/269; the `MapProfileRouteIsolated.xml:25` comment is contradicted by the `DynamicSize` on line
  28; the "main 54" icon size is the unrestricted default.
- 4.3: arrow multiplier product is 0.18337, the shipped value 0.18326; VCCC-Minimap ships its own icon sheet
  (arrow cell 59% x 79%). Painted-road width marked unverified. The 1.42 ratio is carried over, not measured.
- 5.3: main roads are not all two-pass (the shortcut keeps an alpha pass) and 24 of 25 symbolizers carry
  `VisibleRange`, not all 25. The tunnel row listed colour passes as shadow sizes.
- 6: icon sort orders span 162-167 across the three route groups.
- 8: the pause profile's own level-3 tiles have no `NoiseTexture`.
- 10: restriction counts are per attribute over all element kinds; "later definition wins" cannot be told apart from
  "more specific wins" in the stock files.
- 11.1: mask lines (brushes 379-384, style 386-430), mod background colour is unchanged (#26FFFFFF), mask sizes
  include the HiRes versions; FOV/elevation blending marked inferred; the elevation convention is now marked
  unverified because an in-game note (`tools/make_minimap_43.py:52`) contradicts the "from straight down" reading.
- 12: `color_convoy` change added; "never changed" narrowed to the current mod.
- 13.5: the opacity-mask route contradicts the comment at `tools/make_minimap_43.py:67`; the files show the mask is
  still applied in the current mod.

Gaps filled: only `hud` and `hud_anchored_items` are named literally in XAML (`MapProfile="..."` appears 13 times;
the other map views bind `MapProfile` / `ActiveMapProfile`), so the mode profiles (`eliminator_hud`, ...) are picked by
game code (inferred). There are 7 `MapViewControllerWindowed` instances in the stock XAML, more than the six files
listed in 11.2 (`Shared_RaceStandings.xaml`, `A_CampaignSetupRoot.xaml` and others also use it).

Opportunities, sanity check:
- Thin HUD roads: values are consistent (CapSize 8.5 and 5.7 keep the stock cap/outline ratios 30/16 and 20/14).
  It changes all three HUD profiles, not only `hud`. Confidence medium stands.
- HUD-only route line: the new `hud` group is both later and more specific, so it wins under either override rule;
  confidence medium stands.
- Art halo (mod `MapProfileBrioHud.xml:106`, a=90): line and value confirmed.
- Brightness hierarchy: the quoted colour lines 105-106, 135-136, 166-167, 263-264 are correct.
- Opacity-mask fade: confirmed feasible on file evidence (12 flat masks, stock feathered, mask still applied);
  the stock style spans l.379-430, not 379-410.
- Speed zoom above 75 mph: 33.5 m/s = 75 mph; low confidence stands given the "zoomed out and stayed out" history.
- Minor roads by zoom: `VisibleRange` has never been seen on the line `_fow` / `_alphaonly_fow` types the HUD
  dirt road uses, so support is unverified; lowered to medium-low.
- Constant-width roads: only 6 `DynamicSize` uses exist (2 `line_fade_lr` templates, 3 `line_coloured`, 1 `icon`);
  low confidence stands.
- Crisper roads: the alpha passes already equal the core in stock, so only the shadow change does anything.
