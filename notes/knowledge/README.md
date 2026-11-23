# Knowledge base: how Forza Horizon 6 (PC) draws its UI, map and visuals, file by file

Reference notes for making visual and UI mods from a screenshot, without guessing. Every doc below was built by
scripts that read the stock files in full (not samples) and was then re-checked in a second pass; each ends with a
"Fact-check notes" section that lists what was corrected. Paths in the docs are relative to the game's `Content`
folder (`media/...`) or to the root of the stock UI archive `media/UI.zip` (`Controls/...`, `Scenes/...`,
`MapProfiles/...`, `Resources/...`). "(guess)" marks anything not proven by a stock file or an in-game test.

Game state covered: UI archive dated 2026-11-03, exe dated 2026-11-05 (`packaging.md` 5.3, `cut-content-ui.md`
fact-check). Rerun the generators after every game update (each doc has a "Regenerating" or "Method" section).

---

## Index

**[packaging.md](packaging.md): how the game's files are stored, and how to write one it accepts.**
Census of all 16,466 files in `media/` (9,177 zips, 6 `.minizip` world packs, loose XML, FMOD banks, Bink videos).
Covers the four zip layouts (8,045 "game layout" archives with every entry aligned to 4096 bytes through a zero-filled
`0x1123` extra field; 1,102 method-22 encrypted archives; 7 plain; 23 empty), the exact pad rule, header fields, entry
order, the encrypted envelope (`36 + 528k` bytes), the update history from file dates, the encrypted
`zipmanifest.xml`, text conventions of stock XAML (no BOM, no declaration, ASCII, CRLF) versus tool-written XML, the
`Fonts.zip`/`fontsettings.xml` schema, and a checklist for writing zips, loose XAML and data XML (section 8).
Key point for tools: `tools/fh6check/zips.py` `rebuild()` follows the stock pad rule; `tools/fzip_repack.py` always
writes the field (section 8, item 3).

**[hud-controls.md](hud-controls.md): the 46 files in `Controls/`, and every piece of data they bind.**
How a control gets its data (38 roots bind `HUDData.Data`; `{HUDDataBinding}` in 5 files; page and scene-context
properties), the stock HUD screen map, the value-shaping helpers (MappingConverter, CompareConverter,
MathOperationConverter, `MultiDataConversion`, BindingProxy, BlendValue), a summary table of all 46 files, where each
HUD status is hosted, one section per control (named parts, states, every data path with line numbers, triggers,
textures, colours), a cross-index from data path to control, and seven computed lists of untapped data (U1-U7):
screen-reader-only values, trigger-only flags, data only one speedometer or leaderboard template reads, dormant parts.

**[hud-scenes.md](hud-scenes.md): the scenes that host the HUD and overlays.**
A lookup table from on-screen element to control file, host line and default placement; how scenes are sized (the
1920 x 1080 `LayoutRoot` box and the 9 stretched roots); `A_Hud.xaml` in full (37 hosted controls, radar position
converters); which HUD settings reach XAML and which are applied by code; the full `HUD/HUDPriorities.xml` table
(169 entries, 117 ids, region competition); every `AR_*` in-world scene (name tags, checkpoints); `A_NotificationLayer`,
`A_Telemetry`, `Loading`, `A_Splash`, the pause menu tile grid per tab; a binding cross-index for 14 core scenes and a
one-line purpose for all 266 scenes.

**[menu-scenes.md](menu-scenes.md): the menu pages, which file and which template draws each part.**
43 scenes in eight groups (car select and garage, pause menu, options, Creative Hub and design lists, loading, start
screen, photo mode, world map; 16,330 lines): menu to scene file, the frame every menu shares (backdrop, player bar,
button hints, page box, padding, title, tab bar, transitions), per-area "on screen -> file and template" tables
(car-select grid and side panel, the pause tile layers and every tile picture and video, the options rows and their
keyless `DataType` templates, the Creative Hub canvas, the design catalogue's state-chosen templates, photo-mode
rows, world-map panels and pin cards), what the 13 theme folders change in each, which of 17 `Shared_*`
dictionaries the 262 scenes and 46 controls use, every mod file that replaces a file in the scenes' template
closure, and a generated per-scene reference (templates, bindings, named parts, visual states, textures: 479
references, 2 entries not shipped). Data: [data/menu-scenes-bindings.tsv](data/menu-scenes-bindings.tsv) and six more
`data/menu-scenes-*.tsv`; generators `scripts/menuscenes.py` and `scripts/menuscenes_report.py` (its "Regenerating").

**[grid.md](grid.md): the HUD grid (1 line = 12 units), where every piece's position lives, and how to move it.**
The shorthand for layout talk ("pad everything one line", "row 4"), with `tools/hud_grid.py` (table, overlays,
previews) and `tools/hud_sim.ps1` (renders the navi screen without the game).

**[layout.md](layout.md): placement maths, and turning a screenshot into margins.**
The model: every scene draws in UI units scaled by one value `S = k * min(W/1920, H/1080)` (`k` = the "User Interface
Scale" option); boxed pages sit in a centred 1920 x 1080 box, the HUD and 8 other roots stretch to the screen. Exact
style definitions, conversion tables for common resolutions, the HUD element table with instance-versus-root
precedence, safe frame, radar code offset, z order, what moves elements without an edit (subtitle spacers, vibration,
race borders), transforms as escape hatches, and an 8-step screenshot-to-edit recipe (section 8).

**[map-roads.md](map-roads.md): map rendering part 1 (roads, terrain tiles, fog of war, routes, camera).**
Profiles, includes, groups, symbolizers and filters; the 33 symbolizer types and their children; sizes and units
(line `Size` is world metres and grows on screen as the camera closes in; icon scales are screen units); the HUD and
pause road tables per class; road colours; routes and track lines; the map tile pyramid (`Map_Brio_<Season>.zip`,
levels 0-3); fog of war; the HUD draw order; resource kinds and `VisibleRange`; the minimap camera keys in
`HUDAnnaControl.xaml`; a stock-versus-mod diff; and a knob list for a thin "navigation app" minimap (section 13).

**[map-icons.md](map-icons.md): map rendering part 2 (vehicles, players, icons, filters).**
Which XAML draws which profile, the include closure of every profile, the filter grammar, the full tag vocabulary
(85 tag keys, 233 `type` values; what is not available: convoy order, leader, distance, speed, class), the stock
vehicle groups for the minimap, pause map and edge arrows, atlas sheets and decoded vehicle cells, transforms and their
order values, size and colour resources, z-order ladder, show/hide animations, the build history of the project's
minimap player files, why players popped or vanished in filter terms (section 13), and what data exists for a convoy
"snake" look (section 14).

**[xaml-toolkit.md](xaml-toolkit.md): what the game's XAML supports.**
Loading model and resource scopes, namespaces, element families, `FZMaterial` and its presets (glass, radial bar,
distance field, self shadow, soft edges), masks (`OpacityMask`, `TextureMaskEffect`), text (`FZTextBlock`, `FZRun`,
`FastTextBlock`, fonts), effects and which have a compiled shader in `media/UI/Effects.zip`, triggers and events,
storyboards and easing, markup extensions, converters, attached helpers, 3D (`ZPanel`), limits learned in game, a
14-recipe cookbook, patterns to avoid, and generated tables of every element type, attached property, converter class,
routed event and storyboard target path.

**[global-knobs.md](global-knobs.md): shared resources and how far each one reaches.**
Census of all 11,614 keyed resources, the lookup order (element tree beats application scope; local attributes beat
style setters; last merged dictionary wins, my guess), the 64-dictionary merge order of `App.xaml`, reach per key
(how many files one value moves), top colour, size, corner, timing, effect and material knobs, HUD-relevant keys,
style reference counts, theme files, the `_Dynamic` override pattern, duplicates and dead keys, a colour value census,
recurring magic numbers and value-only recipes. Data: [data/global-knobs-all.tsv](data/global-knobs-all.tsv) (every
global key) and [data/global-knobs-hud-local.tsv](data/global-knobs-hud-local.tsv) (value keys inside HUD files).

**[cut-content-ui.md](cut-content-ui.md): cut, hidden, debug and unused content in the stock UI.**
1,535 comment blocks (105 with commented-out markup, 29 commented attributes), the 35 default-hidden elements no XAML
shows, 27 debug/test scenes, the `devonly:` namespace, flag-like bindings (E3, debug values), constant switches
(`A_Int32_EnableMotionBlur`), 815 unreferenced keys, unreferenced shipped textures by folder, 187 live references to
textures that are not shipped, strings only in comments, HUD statuses with no control, a ranking of what is worth
turning on, and a dead-ends table.

**[cut-content-data.md](cut-content-data.md): cut, disabled and tunable visual data outside the UI.**
Track settings, time of day (`.ppr` binary property files, decoded), weather, lens flares, dynamic post, HDR skies,
colour grades (`.lut`), sky, particles, water, car light controllers, photo presets, hardware profiles and budgets.
Includes which of these files the game actually opened and from which layer (from a full Process Monitor capture),
every commented-out setting, switches that are off, what the literal 4s and 5s are, quality tiers, conservative
limits, PC-versus-console sections, duplicated settings, leftovers from earlier games and stock data bugs.

**[our-build.md](our-build.md): inventory of the project's own HUD build (minimap v4.8, build 362).**
Every element, style and resource our `HUDAnnaControl.xaml` adds or changes against stock (113 added and 41 changed
keys, the layout tree with rows, margins, transforms and z order), the boot / hold / idle / offline / chase / trail
timelines, the 22 changed entries of the minimap `UI.zip` (10 map profile files summarised), the theme `A_Hud.xaml`
edits (radar dock, convoy list, banner, notifications, speedometer, skill feed) and which of the 13 theme folders
carry each HUD file, which loose files in themes and other mods shadow zip entries, the installer picks baked into the
working copy (angle, roads, arrows, FX, event score), plus screen positions of the main blocks at 3840 x 1600, UI
scale 0.66. Its fact-check has two passes (the second re-derived about 70 claims with separate scripts).

**[mod-file-matrix.md](mod-file-matrix.md): which mod ships which game file, and which copies one edit has to touch.**
All 5,978 deployable files of the 56 folders in `mods/` (4,427 distinct paths, 189 shipped by more than one mod),
per mod and inverted: the stock target of each path (zip entry, loose `media` file, whole archive, new), the 9
variant groups, an inverted index with distinct-content counts, letter matrices for the 13 `VCCC-DarkMode*` theme
folders (86 files identical across the 12 non-Mono themes, 7 that differ) and the 8 minimap builds (the 31
`UI.zip` entries any build changes), the 9 minimap archive entries a loose theme or loading file shadows, the
theme and minimap build chains, the files the installer bakes per PC at install time, and every gitignored payload
with its ignore rule and builder. Data: [data/mod-files.tsv](data/mod-files.tsv); generator
`scripts/modfiles.py` (section 15).

**[ingame-test-plan.md](ingame-test-plan.md): one offline session that settles what the files cannot.**
A checklist for about 10.5 minutes in game (two installs, one Process Monitor capture) that answers 31 open questions
from the other docs: map scale and units (road `Size` full or half width, `MaxiumProjectionSize` extent, icon units,
chained `TransformScale` factors), transform order, switch-resource order, missing-tag filters, elevation convention
and speed units, the layout model for boxed pages (telemetry, page title), safe-frame units, the radar Y offset,
colour and font pipelines, `CarOpacity`, the ANNA `Header`, HUD effects, new texture names and WebP, and which
`mediapc` data files and app roots the game reads. It specifies a planted test variant `VCCC-Minimap-Probe` (camera
values, a probe panel, radar readout, map probe groups, an effect row on the radio card, byte-identical data copies),
a timed session script with screenshots S01-S13, the expected pixel readings per answer at 3840 x 1600, UI scale 0.66,
and how to measure with `tools/hud_coords.py`. Nothing in it has been run yet; its fact-check corrected the probe
panel's placement (no rows in `PART_LayoutRoot`) and the capture's open counts.

**[texture-index.md](texture-index.md): which texture is this icon.**
A visual index of all 28,831 entries of the 165 UI texture zips (15,123 low-res, 13,708 hires; BC7, BC1, RGBA8, two
one-byte formats, WebP, one undecoded code-7 HDR image). Contact sheets (built locally into `work/knowledge_x/sheets/`)
for the map icon atlases with a labelled cell grid and the position names on each cell, every UI texture zip as
numbered thumbnails, the `HUD/ANNA` minimap textures, the driver-label icons and the level-3 map tile mosaic. Tables:
every named atlas cell of the Forte, Eliminator, Hide & Seek and MiniMapVehicle sheets with its position names, the
map symbolizers that draw it and what it looks like; art no position points at; unused positions; the 276 single-file
map icons (11 not shipped); texture -> size / format -> referencing XAML for `HUD/ANNA`, driver labels, `HUD/`, the HUD,
telemetry, Eliminator-label and speedometer zips; how XAML builds texture paths at runtime; what our mods override.
Data: [data/texture-index.tsv](data/texture-index.tsv), [data/texture-xaml-refs.tsv](data/texture-xaml-refs.tsv),
[data/atlas-cells.tsv](data/atlas-cells.tsv); generators in `scripts/textures/` (section 12). Its fact-check
re-derived 42 claims with separate scripts and corrected the map XML count (67 files, 66 parsed), the `pos_*` split
(3 switch resources had been counted as cells; 2 of them are used), the unused single-file icons (5 of 35 are shipped)
and the `/ForzaUI;component/Textures/` reference count (2,123).

**[scripts/](scripts/)**: generators behind the numbers. `ourbuild_inventory.py` produces the counts in `our-build.md`; `scripts/textures/` produces `texture-index.md` and its data. `census.py`, `analyze.py`, `magic.py`, `report.py`,
`verify_stock.py`, `align.py`, `strict_parse.py` produce `global-knobs.md` (usage in its "Regenerating" section);
`cutdata_gather.py`, `cutdata_census.py`, `cutdata_pprdec.py`, `cutdata_pprsky.py` produce `cut-content-data.md`
(its "Regenerating" section). Run with `python -I`, from a scratch copy, so nothing generated lands in `notes/`.

---

## Quick answers

### Where is X on screen, and which file draws it?

Full table: `hud-scenes.md` "Quick lookup". Default placement is in UI units from the safe-frame edge
(`layout.md` 5.3); the instance attributes in `Scenes/Anthem/A_Hud.xaml` win over the control's own root attributes.

| On screen | File | Host line | Stock anchor and margin |
|---|---|---|---|
| Minimap, GPS, ForzaLink (ANNA) menus | `Controls/HUDAnnaControl.xaml` | `A_Hud.xaml` L107 | Left/Bottom, -4,0,0,-11 |
| Speedometer | `Controls/HUDSpeedometerControl.xaml` | L114 (StackPanel L108) | Right/Bottom |
| Proximity radar / blind-spot zones | `Controls/HUDProximityRadarControl.xaml`, `HUDProximityBlindspotControl.xaml` | L103 / L102 (Grid L99) | from the radar option plus a code offset (`layout.md` 5.4) |
| Convoy / player list | `Controls/HUDMiniLeaderboardControl.xaml` | L148 | Right/Top |
| Skill score, multiplier token, song | `HUDSkillControl.xaml`, `HUDSkillTokenControl.xaml`, `HUDSkillSongControl.xaml` | L94-96 | Center/Top, 80 / 37 / -6 down |
| Location / activity banner | `HUDActivationControl.xaml` | L86 | Left/Bottom, 25,0,0,452 (instance) |
| Radio card, info feed | `HUDRadioControl.xaml`, `HUDInfoFeedControl.xaml` | L89, L91 | Left/Bottom, 351 / 312 up |
| Player joined/left, latency toasts | `HUDNetworkStatusControl.xaml` | L161 | Center/Top, 13 down |
| Announcement, major notification | `HUDAnnouncementControl.xaml`, `HUDMajorNotificationControl.xaml` | L154, L152 | Top, 155 / 247 down |
| Minor notification, "press X" prompt | `HUDMinorNotificationControl.xaml`, `HUDPressButtonControl.xaml` | L177, L183 | bottom centre stack |
| Invite / convoy pop-up card, 3-2-1 | `Controls/NotificationPopupControl.xaml`, `HUD321Control.xaml` | `A_NotificationLayer.xaml` L833, L838 | Center/Top, 43 / 300 down |
| Name tags over cars | `Scenes/Anthem/AR_OpponentLabel.xaml` | own page per car | `hud-scenes.md` AR section |
| Telemetry overlay | `Scenes/Anthem/A_Telemetry.xaml` | own page | boxed, grid Margin 72,215,82,132 |
| Pause tiles, loading screen, start screen | `A_PauseMenu.xaml`, `Loading.xaml`, `A_Splash.xaml` | own pages | `hud-scenes.md` sections |
| Map roads, icons, players | `MapProfiles/...` (profile `hud` = minimap, `brio_pause` = pause map) | `HUDAnnaControl.xaml` L1664 / `A_PauseMenu.xaml` L95 | `map-icons.md` 1 |

### What data does Y expose?

A control can only show what its data object carries; XAML cannot add data (`xaml-toolkit.md` 1, 15).

| Control | Data worth knowing | Source |
|---|---|---|
| Speedometer | speed digits (`SpeedDigitHundred/Ten/One`, `SpeedLess*`), `Gear`, `IsShiftLightOn`, `NeedleAngle`, `NeedleBlur`, `RPMGaugeNumbers[i]` (`XPos`, `YPos`, `IsLit`, `IsRedline`), ABS/TCS/STM/launch flags, `AreHeadlightsOn`, `IsUsingMPH`; electric templates also read `GearNext`, `GearPrevious`, `Regen*`, `Power*` (filled for combustion cars: unknown) | `hud-controls.md` U6 |
| Radar items | `RadarCarRotation`, `LocationX/Y`, `CarOpacity`, `ProximityCarType` (blind-spot items: `LocationX/Y`, `Blind*`, `Theme`) | `Controls/HUDProximityRadarControl.xaml` L50-55, 58-59; `hud-controls.md` opportunities |
| Minimap / ANNA | `IsMapVisible`, `CanShowDestination` (set by host), `HistoryList[]`, `OptionsList[]`, `Header` (`CarShortName`, `CarPI`, `CarClass`; whether filled outside the menu: unknown), `MiniMapView.NorthAngle` | `hud-controls.md` HUDAnnaControl, U5; `HUDAnnaControl.xaml` L1720-1729 |
| Skill feed | only `Skills[0]` and `Skills[1]` (double buffer) | `HUDSkillControl.xaml` L1180-1278 |
| Convoy / player list rows | `IsLocalPlayer`, `IsLeader`, `IsConnecting`, `HasNetworkWarning`, `InEvent`, `RichPresenceIcon`, `UserProfile.FormattedGamertag`, `Place`, `Score`, `Split` (per template) | `hud-controls.md` U6 (leaderboard table) |
| Map elements (players, drivatars) | tags `type`, `car_controller_state`, `friend_state`, `car_state` (`convoy`, `convoy_race_opponent`, ...), `game_state`, `label_state`, `link_skill_state`, heading. Not available: convoy order or leader, distance, speed, level, car class, club | `map-icons.md` 5.1 |
| Telemetry page | `TelemData` paths, eight visual states | `hud-scenes.md` A_Telemetry |
| Any HUD control | page properties `SafeFrameMargin`, `ProximityRadarPosition`, `IsSpeedoVisible`, `ActiveTrack`; scene context `LangStr`, `SpeedometerOption`, `AreRaceBordersActive` | `hud-controls.md` "How a HUD control gets its data" |

Values only some states use, screen-reader-only text and trigger-only flags are listed in `hud-controls.md` U2-U6:
for example `IsDrifting`, `IsInDriftAttackClippingZone` (rivals HUD) and the party-row flags can drive new visuals the
same way stock triggers use them.

### How do I move Z?

1. Screen pixels to UI units: `S = k * min(W/1920, H/1080)`, `units = px / S` (`layout.md` 1, 4). At 3840 x 1600
   with UI scale 0.66: `S = 0.9778`, the HUD is 3927.3 x 1636.4 units (`layout.md` 4.2). For any 16:9-or-wider screen
   the HUD is `1080/k` units tall, so bottom-anchored offsets land at the same height fraction everywhere (4.1).
2. Edit the instance in the host scene (`A_Hud.xaml`), not the control's root, when both set a value (`layout.md` 5.3).
3. Use `RenderTransform` (with `RenderTransformOrigin` at the anchored corner) to scale or nudge without moving
   neighbours; `LayoutTransform` when the parent should see the new size (`layout.md` 6).
4. Radar: the game adds a code offset of about -342 to -347 units per unit of radar scale on X (`layout.md` 5.4).
5. Things that shift elements on their own: subtitle space makers, `Vibration.*` render transforms on the minimap and
   speedometer, the race-borders fade (`layout.md` 5.6).
6. Full recipe with worked examples: `layout.md` 8.

### How do I recolour Z?

| Target | Where | Source |
|---|---|---|
| Accent, glass and panel colours everywhere | `Resources/Anthem/Global_Colors.xaml`, `Global_Theme_Default.xaml` (ship the whole dictionary loose) | `global-knobs.md` "What this means for a loose override", "Colour knobs" |
| One screen or control only | redefine the key in that file's root `*.Resources` (element tree wins) | `global-knobs.md` lookup order point 3 |
| Glass darkness dial | `H_Color_Glass_Purple_20pc/40pc/60pc` (`#33/#66/#99000000`), reach 247 / 188 / 15 files | `global-knobs.md` "Recipes" |
| HUD text shadow, italic skew | `A_DropShadowEffect_DefaultHud` (`Global_Theme_Default.xaml:7-13`); `A_SkewTransform_HUD_Italics_Angle` -8 (`Shared_Hud.xaml:7`) | `global-knobs.md` "Recipes" |
| Map road colours | `MapIncludeHudRoads.xml` (minimap), `MapIncludeMainRoads.xml` (pause/world); one `discovered_road_color` feeds every paved class | `map-roads.md` 5.4 |
| Route colours | `MapIncludeColorblindModeDefault.xml` (other colour-blind modes and the Eliminator / Hide & Seek sets use their own files) | `map-roads.md` 6, `map-icons.md` 2 |
| Player and drivatar icons | `ColourPrimary` multiplies the atlas cell; a white cell takes any tint | `map-icons.md` 10.2 |
| Colour-blind and high-contrast players | theme keys live in four more theme files that the game swaps in (guess) | `global-knobs.md` "Themes" |

### What cannot be done, and why

| Not possible (or not from XAML) | Why | Source |
|---|---|---|
| Recolour the speedometer arc, ticks, needle or redline | drawn by `FZMaterialPresetAnalogGauge` / `AnalogNeedle` code presets with no colour property | `xaml-toolkit.md` 4.5, 13 |
| Show data the code does not send (clock, car photo, tunnel flag, convoy order) | a control binds only its data object; `x:Class` code-behind is fixed | `xaml-toolkit.md` 1, 15; `map-icons.md` 5.1 |
| Draw a line between two players on the map | line symbolizers need elements with their own points (roads, routes, regions) | `map-icons.md` 14 |
| Open-world traffic on the minimap | one in-game test drew nothing (guess: not sent as map elements) | `map-icons.md` 5.1 (`is_in_world_car`) |
| A ninth photo-mode guide | guides are 8 visual states picked by a code-driven spinner; an existing one can be repointed | `cut-content-ui.md` rank 2 |
| Video volume | no `Volume` property in any stock XAML; only `IsMuted` | `xaml-toolkit.md` 13 |
| Text outlines with `OutlineEffect` | debug/test pages only, no shader in `Effects.zip`; use `DropShadowEffect` depth 0 or offset copies | `xaml-toolkit.md` 6, 13 |
| Change time of day / sky through `TimeOfDay*.xml` | the game listed but never opened those XMLs; it reads `timeofday/*.ppr` | `cut-content-data.md` key finding 1 |
| Edit `Rendering.zip`, `Camera.zip`, `GameTunableSettings.zip`, `RenderScenarios.zip`, `stateflow.zip`, engine-audio zips | method 22, an encrypted envelope | `packaging.md` 4.7; `cut-content-data.md` key finding 6 |
| Override global or car audio through `mediapc` | those banks were opened only from `media` | `cut-content-data.md` "What the game actually reads" (with the 2026-11-14 capture) |
| Turn on the debug map layers | their background textures are not shipped; profiles are picked in code | `cut-content-ui.md` "Dead ends" |
| Recolour the convoy colour on the map through `color_convoy` | the key has 0 references; convoy green is baked into atlas cells (14,3)/(15,3) | `map-icons.md` 10.2 |

Open (not yet decided by any file or test): whether a loose `HUD/HUDPriorities.xml` is read at runtime, whether
`mediapc` is honoured for track settings, lens flares, weather and dynamic post, whether `mediapc/cars/<car>/` is
probed, and the exact meaning of a chained `TransformScale factor="1"` (`layout.md` 9, `cut-content-data.md` open
questions, `map-roads.md` 14, `map-icons.md` 15).

### Corrections these docs make to my older notes

| Older note | What the files show | Source |
|---|---|---|
| "No opacity masks, so no centre-to-edge map fade" | the stock minimap uses a feathered `Minimap_OpacityMask`; stock assigns `OpacityMask` 23 times | `xaml-toolkit.md` 4.6, 13; `map-roads.md` 13.5 |
| "Radar items expose only LocationX/Y; no maths in converters" | radar items also carry rotation, opacity and car type; `MathOperationConverter` and `MultiDataConversion` do arithmetic | `hud-controls.md` opportunities; `xaml-toolkit.md` 13 |
| Negative margins cannot leave a page's 16:9 box | a fit of the telemetry measurement says they can when the UI scale applies to pages (guess); `xaml-toolkit.md` 13 still records the in-game note. Settle with one screenshot | `layout.md` 3.3; `xaml-toolkit.md` 13 |
| "336-unit band each side" at 3840 x 1600 | true at UI scale 1.0; at 0.66 the bands are 1003.6 (sides) and 278.2 units (top/bottom) | `layout.md` 3.3, 4.2 |
| 79 loose August XAML still in `media/ui` | an old hand install, "since gone" from `media/ui` | `packaging.md` 5.3 (line 340) |
| Route line width 13 | probably 7 everywhere: the group that sets 7 has a misspelled restriction attribute (guess) | `map-roads.md` 6 |
| A TimeOfDay XML mod changes the sky | those XMLs were not opened in the capture | `cut-content-data.md` key finding 1 |
