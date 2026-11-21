# In-game test plan: one offline session that settles what the files cannot

The other docs in this folder were built from the game's files. A number of questions cannot be answered from files
at all: what the game does at runtime, how units turn into pixels, and which loose files it actually reads. This page
is a checklist that settles as many of them as possible in **one short offline session**: about 10.5 minutes in
game (13 with the optional estate step, at most 15 if the drivatar fallback of step B is needed), **two installs**
(the probe build in, the standard minimap back), and one Process Monitor capture running the whole time.

Nothing on this page has been run yet. The probe build is specified here but not created or deployed. Line numbers
marked "deployed" were read from the minimap archive currently in the game (`<game>/Content/mediapc/UI.zip`,
2,559,588 bytes, SHA-256 `ffb2b641...`, the same hash as `DeployedSHA256` in the VCCC-Minimap install record),
extracted read-only to `work/knowledge_x/test-plan/deployed/`. The staged `mods/VCCC-Minimap/mediapc/UI.zip` (v4.8)
differs from it in one entry, `Controls/HUDAnnaControl.xaml`, and there only in the two version strings (L4803,
L5334; `tools/fzip_compare.py` plus a text diff), so every deployed line number below also holds for the staged copy.
"Stock" line numbers are from `work/stock/UI`. `<game>` is the game's install folder. Paths without a prefix are
repo-relative.

---

## Contents

1. [What gets settled](#1-what-gets-settled)
2. [Before the session](#2-before-the-session)
3. [The probe build: VCCC-Minimap-Probe](#3-the-probe-build-vccc-minimap-probe)
4. [Session script (timed)](#4-session-script-timed)
5. [Reading the results](#5-reading-the-results)
6. [Measuring a screenshot with tools/hud_coords.py](#6-measuring-a-screenshot-with-toolshud_coordspy)
7. [Not covered by this session](#7-not-covered-by-this-session)
8. [After the session](#8-after-the-session)
9. [Sources](#9-sources)
10. [Fact-check notes](#10-fact-check-notes)

---

## 1. What gets settled

Question numbers refer to the "Gaps" list of the project's opportunity review (items 1-6, 9, 10, 13-16) and to the
open-question sections of the docs. "Probe" = needs the planted test build of section 3; "free" = visible with the
current install, no plant needed; "capture" = read from the Process Monitor CSV afterwards.

| # | Question | Source | How | Step |
|---|---|---|---|---|
| Q1 | Do HUD road widths follow zoom (world-sized), and is a line `Size` the full or half width? | gap 1; `map-roads.md` 14 q3 | probe: world ruler (ellipse) around your car, two zoom levels | A, C |
| Q2 | Which extent `MaxiumProjectionSize` measures (width, height or diagonal) | gap 1; `map-roads.md` 14 q2 | probe: ruler px per world unit x map size in units | A |
| Q3 | How many pixels a map icon unit is (40 units for a 4x4 icon) | gap 1; `map-icons.md` 15 q9 | probe: a 40-unit icon with a known cell coverage | A |
| Q4 | Chained `TransformScale factor="1"`: pure ratio, or follows zoom? | gap 2; `map-roads.md` 14 q1, `map-icons.md` 15 | probe: own arrow px at two zoom levels vs the ruler | A, C |
| Q5 | Transform order: does a translate placed before `TransformIconOrientation` turn with the car? | gap 2; `map-icons.md` 15 q6 | probe: two offset dots on every drivatar | B |
| Q6 | Switch resources: first matching `Value` or last? | gap 2; `map-icons.md` 15 q1 | probe: drivatar colour from a switch where both Values match | B |
| Q7 | Missing tag: is `NotFilter` true and `Filter` false? | gap 2; `map-icons.md` 15 q2 | probe: two halo groups keyed on a tag nobody has | B |
| Q8 | Layout model: does the UI scale apply to boxed pages, and do negative margins / render shifts leave the 16:9 box? | gap 3; `layout.md` 3.3, 7.1 | free: telemetry table + a stock page element | D, E |
| Q9 | Elevation convention (degrees from straight down, or from the horizon) | gap 4; `map-roads.md` 11.1 | probe: standing elevation 89 | A |
| Q10 | Speed units of `MinSpeed`/`MaxSpeed`; do FOV/elevation blend with speed? | gap 5; `map-roads.md` 11.1 | probe: elevation 89 -> 60 between speed 10 and 20, short video | C |
| Q11 | Estate: does the minimap zoom out by itself, and which `game_state` does the local car carry there? | gap 6; `map-icons.md` 15 q3 | probe: ruler colour = local `game_state` | G (optional) |
| Q12 | Colour pipeline: does an XAML colour reach the screen unchanged; is alpha blended in sRGB or linear? | gap 9 | probe: colour swatches | A |
| Q13 | `CapHeight` / `FontSize` to pixels; `%` and degree-sign coverage per face | gap 10 | probe: font sample rows | A |
| Q14 | `mediapc` coverage for track settings, distant trees, lens flares, weather, dynamic post, `.ppr`, car library, physics, photo presets | gap 13; `cut-content-data.md` open questions | probe (byte-identical copies) + capture | whole session |
| Q15 | Is a loose `HUD/HUDPriorities.xml` read at runtime? | gap 14; `layout.md` 9 q5 | probe (byte copy) + capture | whole session |
| Q16 | Which app root runs, `App.xaml` or `AnthemApp.xaml`? | gap 14; `hud-scenes.md` "How scenes are sized" | probe (byte copies) + capture | whole session |
| Q17 | How name tags (AR pages) scale with distance | gap 14 | free: one drivatar near and far | B |
| Q18 | What `CarOpacity` on radar items means | gap 15; `hud-controls.md` opportunities | probe: value printed next to each radar marker | B |
| Q19 | Is the ANNA `Header` (car name, PI) filled outside the ForzaLink menu? | gap 15; `hud-controls.md` U5 | probe: `Header.CarShortName` printed on the HUD | A |
| Q20 | Do `GlowEffect`, `BlurEffect`, `SaturationEffect` render in a real HUD scene? | gap 16; `xaml-toolkit.md` 6 | probe: an effect row on the radio card (a separate control, so a failure cannot take the minimap down) | H |
| Q21 | Radar code offset: sign and size of Y | `layout.md` 9 q4, 5.4 | free: ring position | A |
| Q22 | Safe-frame slider fraction -> `SafeFrameMargin` units; is `HUDSafeFrameMargin` = `SafeFrameMargin`? | `layout.md` 9 q3, q7 | free: preview corners + HUD shift | D |
| Q23 | Does the route line draw 7 m or 13 m (misspelled restriction ignored?) | `map-roads.md` 14 q5 | free: route vs road width | H |
| Q24 | Is `DynamicSize` honoured by `line_coloured_noalpha_fow`? | `map-roads.md` 14 q4 | probe: dirt-road colour pass | A, C |
| Q25 | What the HUD alpha-only road passes look like against the glass | `map-roads.md` 14 q7 | free: look closely at S01 | A |
| Q26 | Do brand-new texture file names load from `mediapc` (XAML and map), and does a loose WebP decode? | `map-icons.md` 15 q10; `packaging.md` 9 | probe: three new-name textures + capture | A |
| Q27 | Are `TimeOfDay*.xml` read later (photo mode, Homespace)? | `cut-content-data.md` open questions | capture (photo mode and estate visits) | F, G |
| Q28 | Does `A_Double_MiniMap_PositionInViewportY` -0.5 put the car below the map centre, and where does the arrow sit? | `our-build.md` open q1 | free: arrow position in the map | A |
| Q29 | In-game text of the second LINK-row button (`InGame.IDS_ANNA`) | `our-build.md` open q2 | free: read it with the row on screen | A |
| Q30 | The "~12 units more on the left" of the minimap block: safe frame or inner layout? | `our-build.md` open q3, `layout.md` 5.1 | free: map block left edge vs root margin 7 | A, D |
| Q31 | Does a loose `mediapc/UI/...` file win over the same entry in a `mediapc/UI.zip`? | `mod-file-matrix.md` 16 open q1 | already in the 2026-11-15 capture; the new capture repeats it | none (see 5.5) |

Gaps 7, 8, 11, 12 and 17 of the same list are file work (menu data maps, a texture contact sheet, an inventory of
our own build, a mod-by-file matrix, a broken link); they need no game session and are not part of this plan.
`our-build.md` open q4 is Q21; its q5 (hit testing of the empty `Messages` column) has no visible signature and is
left out.

---

## 2. Before the session

| Item | Why | Source |
|---|---|---|
| Screen 3840 x 1600, "User Interface Scale" 0.66 (66 %), default safe area | every prediction below uses `S = 0.66 x 1600/1080 = 0.9778 px per unit`; read the real UI scale in step D and redo the numbers with `--scale` if it differs | `layout.md` 1, 3.1, 4.2 |
| HDR off (Windows and in game) | the colour swatches (Q12) need an SDR PNG; an HDR capture is tone-mapped | (inferred) |
| Daytime in game, headlights off for every screenshot | the installed theme sets the whole safe-frame grid `AdjustableSafeFrame` (every HUD control, the probe plants included) to opacity 0.7 while `AreHeadlightsOn` is true; that would spoil the colour readings and the effect row | deployed `<game>/Content/mediapc/UI/Scenes/Anthem/A_Hud.xaml:89-91` (VCCC-DarkMode-Silver) |
| Radio on (any station) | step H shows the effect row on the radio card, which appears only when the station changes (`HasChangedStation`) | stock `Controls/HUDRadioControl.xaml:240` |
| Screenshots as lossless PNG at native size (Xbox Game Bar: Win+Alt+PrtScn), one 20 s clip (Win+Alt+R) | pixel measurements; the clip times the speed blend | |
| Name the shots S01..S13 after the step that takes them (rename afterwards) | section 5 refers to them by number | |
| Network unplugged or disabled **before** launch | Process Monitor must never run online: with it running online the game closed itself (exit 200) right after an online check | `tools/capture_crash.ps1` header, lines 22-23 |
| Double-click `Capture-Crash.cmd` first (admin prompt once) and leave its window open | it runs in watch mode: recording starts when the game process appears, so only the game's first second or two is missed (lines 8-14). The first `mediapc` access came ~7.8 s after the first recorded event in the 2026-11-15 capture (12:40:45.06 -> 12:40:52.84, a `QueryOpen` of `mediapc\hash.manifest`), so the probe files must be in place before launch and the capture must already be watching | `tools/capture_crash.ps1` lines 8-14; `work/procmon/session_2026-11-15_124044_fh6.csv` (computed) |
| If the game refuses to start without a connection: stop | the capture must not run online; settle Q14-Q16 and Q26-Q27 another time and run the rest without the capture | |
| Launch rule: choose Accessibility first and let "Syncing data..." finish | a Continue mid-sync can crash even a clean build | project notes (launch for testing) |

---

## 3. The probe build: VCCC-Minimap-Probe

One experimental **variant of VCCC-Minimap**, so installing it is one switch in the installer and going back is
another (the two installs). Every visible change lives in files the minimap already owns (its `UI.zip`) or in new
file names no installed mod owns, so Deploy-Mod's shared-file refusal is not triggered. Do not create it before the
session is planned; do not commit it (it holds byte copies of game data files).

### 3.1 Folder and mod.json

`mods/VCCC-Minimap-Probe/mod.json`:

```json
{"order":40,"variantOf":"VCCC-Minimap","title":"VCCC-Minimap-Probe","category":"map","experimental":true,"optIn":true,
 "summary":"One-session test build: planted map, HUD and file probes. Switch back to the standard minimap afterwards."}
```

`variantOf` makes it a member of the minimap group, so only one of the two can be installed and the installer
offers a switch; `experimental` keeps it out of `A` and profile `*`; `optIn` keeps it out of `A` as well (project
notes: variants, experimental flag). The installer's per-PC angle, road-width and arrow bakes run only for a mod
named exactly `VCCC-Minimap` (`scripts/Mod-Menu.ps1` lines 750-751; the pop-up banner position bake likewise, line
710), so they will not overwrite the planted camera values; the copied loose `A_NotificationLayer.xaml` already
carries the baked banner position. The FX bake runs for the whole group (`$FxGroups`, line 768) and rewrites only FX keys to the current pick,
which the deployed copy already has.

### 3.2 Base files

Copy every file listed in `backups/installed/VCCC-Minimap.json` (63 entries) from `<game>/Content` (the deployed
state, read-only) into the probe folder at the same relative path. This keeps the probe identical to what is on
screen today apart from the plants. Then replace `mediapc/UI.zip` as in 3.3 and add the loose files of 3.4.

### 3.3 `mediapc/UI.zip`: five entries edited

Start from a copy of the deployed `<game>/Content/mediapc/UI.zip` in `work/knowledge_x/test-plan/probe/`. Edit the
five extracted entries, rebuild with `python -I tools/fzip_repack.py base_UI.zip out_UI.zip Entry=file ...` and check
with `python -I tools/fzip_compare.py base_UI.zip out_UI.zip`: it must list exactly these five entries. Each plant
sits in a different file on purpose: the riskiest one (P8, effects) is in a control nothing else in the session
needs, so a load failure there costs only that answer.

**P1. Camera** (`Controls/HUDAnnaControl.xaml`, deployed L2947-2957). Values only:

| Key | Deployed | Probe | Why |
|---|---|---|---|
| `A_Double_MiniMap_MinSpeed` | 999 | **10** | blend starts at 10 (unit unknown, Q10) |
| `A_Double_MiniMap_MaxSpeed` | 1000 | **20** | blend ends at 20 |
| `A_Double_MiniMap_MinDistance` | 170 | 170 | standing view as today |
| `A_Double_MiniMap_MaxDistance` | 170 | **340** | doubled at speed (Q1, Q4) |
| `A_Double_MiniMap_MinFOV` / `MaxFOV` | 55 / 55 | 55 / 55 | kept, so FOV is not a second variable |
| `A_Double_MiniMap_MinElevation` | 50 | **89** | the installer's "Top down" value (`Mod-Menu.ps1` line 726); Q9 |
| `A_Double_MiniMap_MaxElevation` | 50 | **60** | a tilt that appears only if elevation blends (Q10) |
| `A_Double_MiniMap_MaxiumProjectionSize` | 242 | **483** | 1.42 x 340, the ratio that reproduced the standing view (`tools/make_navi_v42.py:3-6`, via `map-roads.md` 11.1) |

**P2. Probe panel** (`Controls/HUDAnnaControl.xaml`). Insert one Grid as a child of `PART_LayoutRoot` (deployed
L4504), after its main Grid (closes at L5418) and directly before `<local:AudioEvent x:Name="AnnaWake" />` (L5420;
the two `AudioEvent`s stay last). `PART_LayoutRoot` has no row definitions (its children are the state groups, a
render transform, one Grid and the two `AudioEvent`s; the history row and the map row belong to that inner Grid), so
the panel cannot be put in the map row with `Grid.Row`; it sits at the top of `PART_LayoutRoot`, which is the top of
the chat-history row above the map: 6 units above the map top while no history card is listed (`VCCC_History`,
deployed L4535, `Margin="-2,0,0,6"`; inferred from Auto row sizing), about y 930 px, and higher while chat cards
show. A render shift places it so nothing else moves (`layout.md` 6), right of the map block (474 units from the
root's left edge; the root is at 7, so about x 470 px; the inner Grid is 950 units wide with the empty `Messages`
column, so the panel stays inside it):

```xml
<Grid x:Name="VCCC_Probe" HorizontalAlignment="Left" VerticalAlignment="Top" Width="230"
      IsHitTestVisible="False" ZPanel.ZIndex="20">
  <Grid.RenderTransform><TranslateTransform X="474" Y="0"/></Grid.RenderTransform>
  <StackPanel>
    <!-- Q12 colours: 24x24 units each, 4 apart -->
    <StackPanel Orientation="Horizontal">
      <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Width="24" Height="24" Color="#FF808080"/>
      <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Width="24" Height="24" Margin="4,0,0,0" Color="#FF404040"/>
      <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Width="24" Height="24" Margin="4,0,0,0" Color="#FFC0C0C0"/>
      <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Width="24" Height="24" Margin="4,0,0,0" Color="#FFFF2BD6"/>
      <Grid Width="24" Height="24" Margin="4,0,0,0">
        <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#FF000000"/>
        <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#80FFFFFF"/>
      </Grid>
    </StackPanel>
    <!-- Q13 fonts: Text="H0%&#xB0;" (H, zero, percent, degree sign), CapHeight 20 -->
    <local:FZTextBlock Text="A H0%&#xB0;"  FontFamily="Horizon_A"    CapHeight="20" Color="#FFFFFFFF" Margin="0,8,0,0"/>
    <local:FZTextBlock Text="B H0%&#xB0;"  FontFamily="Horizon_B"    CapHeight="20" Color="#FFFFFFFF" Margin="0,6,0,0"/>
    <local:FZTextBlock Text="C H0%&#xB0;"  FontFamily="Horizon_C"    CapHeight="20" Color="#FFFFFFFF" Margin="0,6,0,0"/>
    <local:FZTextBlock Text="D H0%&#xB0;"  FontFamily="Horizon_D"    CapHeight="20" Color="#FFFFFFFF" Margin="0,6,0,0"/>
    <local:FZTextBlock Text="Atf H0%&#xB0;" FontFamily="Horizon_A_tf" CapHeight="20" Color="#FFFFFFFF" Margin="0,6,0,0"/>
    <local:FZTextBlock Text="LCD H0%&#xB0;" FontFamily="DG2_LCD"     CapHeight="20" Color="#FFFFFFFF" Margin="0,6,0,0"/>
    <local:FZTextBlock Text="R7 H0%&#xB0;" FontFamily="DG4_PF_Ronda_Seven" CapHeight="20" Color="#FFFFFFFF" Margin="0,6,0,0"/>
    <local:FastTextBlock Text="FS H0%&#xB0;" FontFamily="Horizon_A" FontSize="20" Color="#FFFFFFFF" Margin="0,6,0,0"/>
    <!-- Q19 ANNA header outside the menu -->
    <StackPanel Orientation="Horizontal" Margin="0,8,0,0">
      <local:FZTextBlock Text="{Binding Header.CarShortName}" FontFamily="Horizon_A" CapHeight="14" Color="#FFFFFFFF"/>
      <local:FastTextBlock Text="{Binding Header.CarPI, Converter={StaticResource A_NumUnitConverter_NoUnit_0dp}}"
                           FontFamily="Horizon_A" FontSize="14" Color="#FFFFFFFF" Margin="8,0,0,0"/>
    </StackPanel>
    <!-- Q26 textures: control (existing file), new name, WebP; 32x32 each -->
    <StackPanel Orientation="Horizontal" Margin="0,8,0,0">
      <local:FZMaterial Width="32" Height="32" ImageSource="/ForzaUI;component/Textures/Anthem/HUD/ANNA/NorthIndicator.png"/>
      <local:FZMaterial Width="32" Height="32" Margin="8,0,0,0" ImageSource="/ForzaUI;component/Textures/Anthem/HUD/ANNA/VCCC_ProbeA.png"/>
      <local:FZMaterial Width="32" Height="32" Margin="8,0,0,0" ImageSource="/ForzaUI;component/Textures/Anthem/HUD/ANNA/VCCC_ProbeW.webp"/>
    </StackPanel>
  </StackPanel>
</Grid>
```

Syntax precedents in the same deployed file: `VCCC_Preset_Square` and `FZMaterial ... Color` (L5010-5011),
`FZTextBlock ... FontFamily="Horizon_A" CapHeight=... Color=...` (L5017, L4795), the `Header` / `CarShortName` /
`CarPI` bindings (L5246-5256: `DataContext` L5246, `CarShortName` L5250, `CarPI` L5255), `FZMaterial ImageSource="/ForzaUI;component/Textures/Anthem/HUD/ANNA/...png"` (L1970).
`FastTextBlock` with `Color`, `FontSize`, `FontFamily` is the stock telemetry pattern
(`work/stock/UI/Scenes/Anthem/A_Telemetry.xaml:115-127`); a number goes through `A_NumUnitConverter_NoUnit_0dp`
(`Resources/Anthem/Global_Converters.xaml:259`). Text uses `&#xB0;` because stock XAML is pure ASCII
(`packaging.md` text conventions). Face names: `xaml-toolkit.md` 5.3.

Only one `DataContext` change exists between `PART_LayoutRoot` and the stock `Header` grid (deployed L5246,
`DataContext="{Binding Header}"`; scripted scan of L4504-5256), so `Header.CarShortName` from the panel resolves
against the same data object (inferred from the scan). A texture name that does not exist does not break a page:
stock XAML holds 187 live references to textures that are not shipped (`cut-content-ui.md`, "Referenced but not
shipped"), so the two new names can at worst draw nothing.

**P3. Radar readout** (`Controls/HUDProximityRadarControl.xaml`, byte-identical to stock in the deployed zip; no
installed mod ships it loose). Inside the item template's `Grid_Rotation` (stock L47-62), after the closing tag of
`Grid_Opacity` (L61), add:

```xml
<local:FastTextBlock Text="{Binding CarOpacity, Converter={StaticResource A_NumUnitConverter_NoUnit_1dp}}"
                     FontFamily="Horizon_A" FontSize="16" Color="#FFFFFFFF" HorizontalAlignment="Left" Margin="20,0,0,0"/>
```

`A_NumUnitConverter_NoUnit_1dp` is `Global_Converters.xaml:261`. The text rotates and moves with each marker
(it is inside the `RotateTransform`/`TranslateTransform` group, L48-53), so it reads beside the car it belongs to.

**P4. Map resources** (`MapProfiles/MapIncludes/MapIncludeHudVehicles.xml`). Add inside the existing ResourceGroup,
before its closing tag (deployed L321; L320 closes the group's last `Resource`):

| Key | Content |
|---|---|
| `vccc_probe_red` / `_green` / `_blue` | colours 255,40,40 / 40,255,40 / 60,120,255, a 255 |
| `vccc_probe_order` | switch: `DefaultValue` `vccc_probe_blue`; Value 1 `vccc_probe_red` with `<Filter tag="type" value="vehicle"/>`; Value 2 `vccc_probe_green` with `<Filter tag="car_controller_state" value="ai"/>`. A drivatar carries both tags (its group needs both, deployed L450, L463) |
| `vccc_probe_st_*` | fill colours at a 70: none-of-these 255,0,255 (magenta); `free_roam` 255,255,255; `race` 255,140,0; `copter_mode` 0,255,255; `multiplayer_building` 255,255,0; `rivals` 0,255,0; `race_encounter` 255,0,0 |
| `vccc_probe_state` | switch on `game_state`: `DefaultValue` magenta, one Value per state above with `<Filter tag="game_state" value="..."/>` (the states are mutually exclusive, so the order question does not affect it) |
| `vccc_probe_tex` | `filepath="Data_Bound\Horizon_Map\icons\MapIcons\VCCC_ProbeMap.png" x="15" y="0" x_slots="16" y_slots="8" load_on_demand="true"` (the shape of the stock atlas-location resources, `mapincludeatlaslocations.xml:351`, used through `<TextureAtlas resource_key=.../>` as in `MapIncludeMainShowcases.xml:140`); cell (15,0) of a 16 x 8 grid is the drivatar disc |

Colour switch shape: `vccc_friend_fill`, deployed L276-293. Value syntax for a state: `<Value resource_key="vccc_probe_st_free"><Filter tag="game_state" value="free_roam"/></Value>`.

**P5. Drivatar colour** (same file, deployed L446-447): `ColourPrimary` and `ColourSecondary` of the
`vehicle_festival_ai_local` symbolizer -> `resource_key="vccc_probe_order"`.

**P6. New groups** (same file):

- After deployed L347 (end of `vehicle_player_local_plain`), group `vccc_probe_local` with the local filter copied
  from L337-346, and two symbolizers:
  - `type="ellipse" sort_order="150"`, `<Size value="25"/>`, `<ColourPrimary resource_key="vccc_probe_state"/>` (the
    stock HUD ellipse shape, `MapIncludeHudBarnFinds.xml:15-18`). The world ruler for Q1-Q4 and the `game_state`
    indicator for Q11. An ellipse `Size` takes a region's radius 1:1 (`map-roads.md` 4.1), so this disc should be
    50 world units across.
  - `type="icon" sort_order="590"`: `<TransformScale order="100" value="40"/>` (no factor), `<TransformViewOrientation/>`,
    `<TransformIconPosition order="10000"/>`, `<TextureAtlas resource_key="vccc_probe_tex"/>`, colour 255,200,0 a 200.
    An amber disc under your arrow: Q3 (40 icon units) and Q26 (new map texture name).
- After deployed L465 (end of `vehicle_festival_ai_local`), three groups, each with the drivatar filter copied from
  L449-464:
  - `vccc_probe_drivatar`: (a) heading chevron: the player arrow recipe of L324-330 with `vccc_player_size_4x4`,
    second step `value="0.15" factor="1"`, `TransformIconOrientation order="150"`, `pos_local_player`, white,
    `sort_order="182"`; (b) dot A: `vccc_vehicle_size_2x2`, second step `0.25 factor="1"`,
    **`<TransformTranslate order="140" x="0" y="0" z="16"/>`** then `TransformIconOrientation order="150"`,
    `pos_drivatar` in `atlas_2x2`, magenta 255,0,255, `sort_order="183"`; (c) dot B: the same but
    `TransformIconOrientation order="150"` then **`<TransformTranslate order="160" x="0" y="0" z="16"/>`**, cyan
    0,255,255, `sort_order="184"`. Translate syntax: literal `x`/`y`/`z` with an `order` in stock
    `MapProfileTest.xml:636` (`<TransformTranslate x="-8702" y="0" z="-8702" order="10" />`); an icon offset with an
    order in `MapIncludeMainCampaign.xml:522`; map "up" offsets are in `z` (`tick_laurel_offset_default` x 0, y 0,
    z 34, `MapIncludeSharedResources.xml:12`). Translate units for icons (world or icon units) are not known, which
    is why the reading in 5.1 allows for "huge or tiny".
  - `vccc_probe_missing_not`: filter + `<NotFilter tag="vccc_probe_missing" value="1"/>`; a `pos_drivatar` disc at
    second step `0.9` (2.4 x the drivatar), yellow 255,230,0 a 200, `TransformViewOrientation`, `sort_order="170"`.
  - `vccc_probe_missing_yes`: filter + `<Filter tag="vccc_probe_missing" value="1"/>`; disc at `1.3`, white a 110,
    `sort_order="169"`.

  `vccc_probe_missing` is a made-up key no element carries, so it answers "unknown or absent key"; whether a real
  key that is merely absent behaves the same is (inferred).

**P7. Dirt road** (`MapProfiles/MapIncludes/MapIncludeHudRoads.xml`, deployed L104, the `line_coloured_noalpha_fow`
colour pass of group `dirt roads`): `<Size value="11.5" />` -> `<DynamicSize value="11.5" factor="0"/>` (the stock
constant-width form, `MapProfileMapIsolated.xml:47,52`). All other road `Size` lines stay as deployed (stock values,
`map-roads.md` 12).

**P8. Effect row on the radio card** (`Controls/HUDRadioControl.xaml`; in the deployed zip it differs from stock
only in its root `Margin`, `0,0,0,639` instead of `0,0,0,351` (line 13); no installed mod ships it loose, checked
against all 15 install records). Two edits, stock line numbers:

1. In the control's `ResourceDictionary` (opened at L16, closed at L276), before `</ResourceDictionary>`, three keyed
   effects, the same way stock keys its `DropShadowEffect`s (`Global_Theme_Default.xaml:7-13`); attribute values are
   copied from `work/stock/UI/Scenes/Anthem/A_EffectGallery.xaml:22, 37, 47`:

   ```xml
   <GlowEffect x:Key="VCCC_ProbeGlow" BlurSize="2" BlurQuality="KawaseLow"/>
   <BlurEffect x:Key="VCCC_ProbeBlur" Radius="5"/>
   <SaturationEffect x:Key="VCCC_ProbeGrey" Saturation="0"/>
   ```

2. Inside the card template's `MainStackPanel`, directly before `<local:EventFire x:Name="EventFire" />` (L236):

   ```xml
   <StackPanel Orientation="Horizontal" Margin="0,10,0,0" HorizontalAlignment="Left">
     <local:FZTextBlock Text="FX" FontFamily="Horizon_A" CapHeight="24" Color="#FFFFFFFF"/>
     <local:FZTextBlock Text="FX" FontFamily="Horizon_A" CapHeight="24" Color="#FFFFFFFF" Margin="20,0,0,0" Effect="{StaticResource VCCC_ProbeGlow}"/>
     <local:FZTextBlock Text="FX" FontFamily="Horizon_A" CapHeight="24" Color="#FFFFFFFF" Margin="20,0,0,0" Effect="{StaticResource VCCC_ProbeBlur}"/>
     <local:FZTextBlock Text="FX" FontFamily="Horizon_A" CapHeight="24" Color="#FFFF2BD6" Margin="40,0,0,0"/>
     <local:FZTextBlock Text="FX" FontFamily="Horizon_A" CapHeight="24" Color="#FFFF2BD6" Margin="20,0,0,0" Effect="{StaticResource VCCC_ProbeGrey}"/>
   </StackPanel>
   ```

The card fades in over 0.5 s each time the station changes and resets at 3.9 s (stock L240-251), so the row is on
screen for about 3 s per press and can be called up again at will. The gallery applies each effect through
`Effect="{Binding Value}"` to a Rectangle, an FZMaterial and Decorators around a TextBlock and an FZTextBlock
(`A_EffectGallery.xaml:103-112`), so the classes parse; `Effect="{StaticResource ...}"` directly on an `FZTextBlock`
is the project's working text-edge pattern (deployed `HUDAnnaControl.xaml` L4795 and L5017, `VCCC_Effect_TextEdge`,
a `DropShadowEffect` keyed at L75). Whether
these three render in a HUD scene is the question. If this control
fails to load, only the radio card is missing; the minimap, radar and probe panel are separate files.

### 3.4 Loose files

| Probe path (under `mediapc/`) | Copied from | Bytes | For |
|---|---|---:|---|
| `UI/Textures/Anthem/HUD/ANNA/VCCC_ProbeA.swatchbin` and `UI/Textures/HiRes/Anthem/HUD/ANNA/VCCC_ProbeA.swatchbin` | the deployed `NorthIndicator.swatchbin` of the same folder | 1,164 / 4,236 | Q26, new XAML texture name |
| `UI/Textures/Anthem/HUD/ANNA/VCCC_ProbeW.webp` and the `HiRes` twin | new: `ffmpeg -f lavfi -i testsrc2=s=64x64 -frames:v 1 -c:v libwebp VCCC_ProbeW.webp` (128 x 128 for HiRes); ffmpeg here has `libwebp` | small | Q26, loose WebP |
| `UI/Textures/data_bound/Horizon_Map/icons/MapIcons/VCCC_ProbeMap.swatchbin` and `UI/Textures/HiRes/data_bound/...` | the deployed `ForteMapIconSheet.swatchbin` of the same folders | 524,428 / 2,097,292 | Q26 map texture name; Q3 |
| `UI/HUD/HUDPriorities.xml` | entry `HUD/HUDPriorities.xml` of the deployed `UI.zip` (byte-identical to stock) | 11,507 | Q15 |
| `UI/App.xaml`, `UI/AnthemApp.xaml` | the same entries of the deployed `UI.zip` (both byte-identical to stock) | 8,219 / 8,796 | Q16 |
| `tracks/DefaultTrackSettings.xml` | `<game>/Content/media/tracks/DefaultTrackSettings.xml` as deployed now (AtmosphereMax's copy) | 52,871 | Q14 |
| `tracks/brio/distanttrees/{autumn,spring,summer,winter}_distant_tree_templates.xml` | `media/tracks/brio/distanttrees/` as deployed | 124,738 / 124,783 / 124,779 / 124,736 | Q14 |
| `lensflare/LensFlares.xml` | `media/lensflare/LensFlares.xml` | 179,274 | Q14 |
| `weather/Presets.xml`, `weather/SkyZonesEffectsDefinitions.xml`, `weather/StormEffects.xml` | `media/weather/` as deployed | 2,372 / 9,871 / 629 | Q14 |
| `dynamicpost/Presets.xml` | `media/dynamicpost/Presets.xml` | 8,243 | Q14 |
| `cars/_library/DefaultLightControllers.xml` | `media/cars/_library/` | 30,273 | Q14 |
| `TimeOfDay/TimeOfDay.ppr`, `TimeOfDay_Brio.ppr`, `Homespace.ppr` | `media/timeofday/` | 1,086,259 / 1,714,176 / 24 | Q14 (new files next to RosySunsets' XMLs; no file shared) |
| `physics/PhysicsSettings.ini` | `media/physics/` (encrypted on PC; a byte copy is fine) | 68,676 | Q14 |
| `stripped/gs/instancebudget.xml` | `media/stripped/gs/` as deployed | 1,538 | Q14 |
| `PhotoModeEffectPresets.xml` | `media/PhotoModeEffectPresets.xml` as deployed | 13,857 | Q14 (opened in step F) |
| optional: `cars/<the car you will drive>.zip` | `media/cars/` | tens of MB | the "is `mediapc/cars/<car>/` probed" question (README open list) |

Every data copy is byte-identical to the file the game uses today, so whether or not the game reads it, nothing
looks different. It only becomes wrong if the `media` original changes while the probe is installed (for example
AtmosphereMax removed): install 2 removes all of them. Deploy-Mod will warn that another mod changes the same file
in the other layer (`media` vs `mediapc`); that warning is expected here.

### 3.5 Checks before staging

1. `python -I tools/fzip_compare.py <base_UI.zip> mods/VCCC-Minimap-Probe/mediapc/UI.zip` lists exactly
   `Controls/HUDAnnaControl.xaml`, `Controls/HUDProximityRadarControl.xaml`, `Controls/HUDRadioControl.xaml`,
   `MapProfiles/MapIncludes/MapIncludeHudVehicles.xml`, `MapProfiles/MapIncludes/MapIncludeHudRoads.xml`.
2. `python -I tools/validate.py mods/VCCC-Minimap-Probe` passes (it is not run by the hooks on files built through a
   shell). If it objects only to the `.webp`, drop the WebP plant; nothing else depends on it.
3. `python -I tools/check_resources.py`-style check that every `StaticResource` a plant uses exists where it is used:
   `VCCC_Preset_Square`, `A_NumUnitConverter_NoUnit_0dp` (panel), `A_NumUnitConverter_NoUnit_1dp` (radar),
   `VCCC_ProbeGlow` / `VCCC_ProbeBlur` / `VCCC_ProbeGrey` (radio).
4. The installer lists the probe under the minimap as an experimental option.

### 3.6 What can go wrong, and what it tells you

| Symptom | Meaning |
|---|---|
| Minimap missing from the first HUD load | the edited `HUDAnnaControl.xaml` failed to load (panel or camera values). Switch back is still one install; Q1-Q7, Q9-Q13, Q19, Q24-Q26 and Q28 are lost for this session, the rest still runs |
| Radar markers missing | the radar readout broke `HUDProximityRadarControl.xaml`: `FastTextBlock` with a number did not work there (Q18 open, Q21 not measurable) |
| Map draws but no probe markers | a map XML parse problem in `MapIncludeHudVehicles.xml`; the camera and panel tests still run |
| Dirt roads gone | `DynamicSize` not supported on `line_coloured_noalpha_fow` (Q24 answered) |
| No radio card when the station changes | `HUDRadioControl.xaml` failed to load: the effect classes cannot be used from a HUD control's resources (Q20 answered for the set; repeat later with one effect at a time to find which) |
| Crash the moment the radio card appears | an effect without a working renderer (Q20 answered); everything before step H is already captured |

---

## 4. Session script (timed)

Times are in-game minutes after the HUD first appears; times in brackets apply when the optional estate step G is
done. Installs are outside the game.

| Step | Time | Do | Capture |
|---|---|---|---|
| Install 1 | before | Installer: minimap row -> VCCC-Minimap-Probe (switch) -> Apply. Unplug network. Start `Capture-Crash.cmd`. Daytime, headlights off. Launch, Accessibility first | |
| A. Standing | 0:00-1:30 | Stop on a straight paved road, car pointing along it. Wait ~6 s for the boot screen to finish (fade-out ends at 5.15 s, `tools/make_navi_v40.py:5-6`). Take the shots within 40 s of stopping: the first idle "SIGNAL RECALIBRATING" screen covers the map 45 s after you stop (`tools/make_navi_v40.py:7,35`); if it appears, roll a few metres and stop again. If a dirt road is in view, good (Q24) | **S01** full screen (also read the second LINK-row button, Q29). **S02** the same after opening the ForzaLink (ANNA) menu once and closing it (Q19) |
| B. Drivatars | 1:30-4:00 | Wait for or drive towards a drivatar (AI car). Keep it on the minimap while it turns. Then let it pass close (5-15 m) and drop back to ~100 m. **Fallback** if no drivatar disc shows on the minimap within 90 s (with P5 it is tinted red, green or blue; the atlas cell itself is grey, mean 154 of 255 over its opaque texels): the drivatar group admits only cars without `is_in_world_car` (deployed `MapIncludeHudVehicles.xml` L462), and open-world traffic drew nothing in an earlier test (`map-icons.md` 5.1), so start the nearest road-race event and take S03-S05 on the grid and first straight (race opponents carry `game_state` `race`, admitted at L452), then quit the event. Adds ~2 min | **S03** minimap with a drivatar turning (Q5-Q7). **S04** drivatar close: name tag + radar readout. **S05** the same drivatar ~100 m away: name tag + radar readout |
| C. Speed ramp | 4:00-5:00 | On a straight road: start the clip (Win+Alt+R), accelerate steadily from 0 to ~70 mph over ~15 s, hold 70 mph ~5 s, stop the clip | **clip C**, and **S06** at a steady 60-70 mph |
| D. Settings | 5:00-7:30 | Pause -> Settings -> the HUD options page (the one with "HUD Safe Frame" sliders; `A_HUDOptions.xaml`). Note the "User Interface Scale" value. Focus the horizontal safe-frame slider: corner marks appear | **S07** page with corners at 0 %. Press Right 4 times, note the % shown -> **S08**. Resume to free roam -> **S09** HUD with that safe frame. Back to the slider, Left 4 times until it reads 0 %, resume |
| E. Telemetry | 7:30-8:00 | Open the telemetry overlay on its General page (the game hides the HUD while it is open) | **S10** |
| F. Photo mode | 8:00-8:30 | Enter photo mode, wait 5 s, leave | none (capture: Q14 photo presets, Q27) |
| G. Estate (optional) | 8:30-11:00 | Fast travel to a house / estate you own, drive into the estate area, stop | **S11** standing in the estate (Q11) |
| H. Route + effects | 8:30-10:00 (11:00-12:30) | Pause map -> set a waypoint 300-500 m away -> resume, stay stopped. Then change the radio station once | **S12** within 15 s of resuming (route vs road, Q23, Q25). **S13** 1-3 s after the station change, while the radio card with its effect row is up (Q20); change station again if the shot misses |
| Quit | 10:00-10:30 (12:30-13:00) | Quit to desktop normally. Recording stops when the game process ends and the report is written; then close the Capture window | `work/procmon/session_<time>_report.txt`, `..._fh6.csv` |
| Install 2 | after | Installer: minimap row -> VCCC-Minimap (standard) -> Apply. Check the safe frame reads 0 %. Reconnect the network | |

---

## 5. Reading the results

### 5.1 Map scale and transforms (S01, S06, S03)

Measure in S01 and S06: the ellipse's horizontal diameter `E` (px), the colour band of the road you stand on
(horizontal width, so tilt does not shorten it) `R` (px), your arrow's drawn width `Aw` (px), the amber disc's
diameter `P` (px), and the map element's size in px (it is 460 x 660 units, deployed L31-32, so ~449.8 x 645.3 px).

| Q | Computation | Reading |
|---|---|---|
| Q1 world-sized roads | `R/E` in S01 vs S06 | equal -> road width follows zoom (world-sized). `R/E` changing with `R` constant -> screen-sized |
| Q1 full or half width | metres per px `m = 50 / E` (if the ellipse `Size` is a radius); road width = `R x m` vs its `Size` (A-road colour pass 11.5, deployed `MapIncludeHudRoads.xml` L165) | `R x m` ~ 11.5 -> `Size` is the full width; ~ 23 -> half width. The radius reading of the ellipse is itself inferred (`map-roads.md` 4.1); the cross-check is the map art: 2.69 world units per level-3 texel (`map-roads.md` 7.1; 22035 / 8192), measured on any painted feature you can find in the decoded tile |
| Q2 projection extent | visible world width `460 x u`, height `660 x u`, diagonal, with `u = m x 0.9778` world units per UI unit, from S01 (top-down) | whichever is closest to 242 (the deployed standing cap, `HUDAnnaControl.xaml` L2957; 1.42 x 170) is what `MaxiumProjectionSize` measures; none close -> it is not a visible extent (record the ratios) |
| Q3 icon units | `P / (0.625 x 40)` px per icon unit (the disc fills 40 of the cell's 64 texels: decoded from the deployed sheet, cell (15,0), alpha >= 128) | expected ~0.98 if icon units are UI units at `S` (inferred). Same check from the arrow: drawn width / (0.594 x 40 x 0.18326) (arrow cell (5,0) is 76 x 101 of 128 texels) |
| Q4 chained factor | `Aw` in S01 vs S06, and `Aw/E` | `Aw` constant -> the second `TransformScale ... factor="1"` is a pure ratio (icons stay screen-sized); `Aw/E` constant -> it makes the icon world-sized. `P` (no factor) is the control and should stay constant |
| Q24 DynamicSize | dirt-road colour band px in S01 vs S06 | constant while paved roads shrink -> honoured on `line_coloured_noalpha_fow`; dirt colour pass missing -> not supported there |
| Q25 alpha-only passes | zoom into S01 at a road edge | dark band = the alpha pass darkens the glass; a see-through band = it cuts the glass |
| Q5 transform order | S03: where the magenta (order 140) and cyan (order 160) dots sit relative to the white heading chevron of the same drivatar, on a drivatar that is not heading straight up | magenta ahead along the chevron and turning with it, cyan always the same screen direction -> `order` sorts transforms and a translate before orientation turns with the car (the snake tails idea works). Both turn -> orientation is applied last whatever the order. Both fixed -> translate is screen-space after orientation; tails need another method. No dots -> the 16-unit offset is huge or tiny (look further out / closer), or the symbolizer was rejected |
| Q6 switch order | S03: drivatar disc colour | red -> the first matching `Value` wins; green -> the last wins; blue -> neither matched (filters inside switch Values not evaluated as assumed) |
| Q7 missing tag | S03: halos | yellow halo -> `NotFilter` on a missing tag is true (the assumption behind `map-icons.md` 8 holds, and NotFilter-only branches admit elements without the tag). No yellow halo -> `NotFilter` on a missing tag is false. Big white disc -> `Filter` on a missing tag is true (unexpected) |
| Q9 elevation | S01 | top-down (no perspective; road you stand on equally wide near and far) -> elevation is measured from the horizon, 89 = straight down, the installer's "Top down" is right. Edge-on view of the map -> measured from straight down |
| Q11 estate | S11: ellipse colour and `E` vs S01 | colour = the local car's `game_state` there (magenta = none of the six listed states, or no tag). `E` smaller than in S01 -> the game zooms the minimap out in estates by itself (our camera values are fixed while standing) |
| Q28 car position | S01: `box` on the map frame and on your arrow; arrow centre y relative to the map's top edge (map 660 units tall, deployed L32, so its centre is 330 units down; the VCCC trail starts 515 down, deployed L5002) | arrow below the centre -> `PositionInViewportY` -0.5 lowers the car, and `(arrow y - 330) / 330` is the fraction of the half-height it moves (0.5 expected if the key is a fraction of the half-height, inferred). Arrow at the centre -> the key does not move the car (or moves the map instead) |
| Q30 left inset | S01: `box` on the map frame; its left margin in units vs the root margin 7 (`layout.md` 5.1, 7) | ~7 -> no extra inset. ~19 at 0 % safe frame -> the 12 units come from the control's own layout (host margin or inner grid), not the safe frame. The S09 shift (Q22) shows how much the safe frame adds on top |

### 5.2 Speed blend (clip C, S06)

Step the clip frame by frame (`ffmpeg -i clipC.mp4 -vf fps=10 work/knowledge_x/test-plan/frames/c_%03d.png`). Note
the speedometer reading at the frame where the view starts to tilt away from top-down and where the tilt stops.

| Tilt from ... to ... | Unit of `MinSpeed`/`MaxSpeed` (10 / 20) |
|---|---|
| ~22 mph to ~45 mph (36 to 72 km/h) | m/s (the assumption in `tools/make_minimap_11.ps1:3-12`) |
| ~10 to ~20 mph | mph |
| ~6 to ~12 mph (10 to 20 km/h) | km/h |
| no tilt at all, view only zooms | elevation does not blend with speed (FOV probably not either, inferred); speed units stay open, because the game's own speed zoom up to the cap also opens the view (`map-roads.md` 11.1) |

### 5.3 Layout model (S07, S08, S09, S10, S01)

| Q | Measure | Model A: UI scale applies to pages (`layout.md` 3.3) | Model B: pages ignore it (S = 1.4815) |
|---|---|---|---|
| Q8 telemetry | S10: gap from the table's right edge to the screen's right edge, and from its bottom edge to the screen bottom (the table is right/bottom aligned, so its 1.5625 scale, deployed `A_Telemetry.xaml:1418`, does not move these edges) | right ~239 px (244.6 units), bottom ~113 px (115.2 units) (`layout.md` 7.1) | right ~25 px, bottom ~13 px (the measured 658 / 317 px before the shift, minus 427 / 205 page units at 1.4815) |
| Q8 stock page element | S07: left edge of the page title (78 units inside the box: `A_Thickness_ScenePadding` 78, `Global_Sizes.xaml:88`; that the title sits on this padding is inferred) | ~1057 px from the left (`px2u 1057 100 --boxed` gives 77.4) | ~614 px (`px2u 614 100 --boxed --scale 1` gives 78.5) |
| Q8 box clipping | S10 | box right edge at x 2859 px (band 981 px), table right edge at ~3601 px: ~742 px of the table lie outside the box; if that part is drawn, render shifts are not clipped at the box | box right edge at x 3342 px (band 498 px), table at ~3815 px: ~473 px outside, same reading |

Model A also means the margin note behind the installer's shift ("the page won't let a margin push it out of its
16:9 box", `scripts/Mod-Menu.ps1` line 694; `tools/make_telemetry.py:200-201`) came from reading pixels at 1.4815.

| Q | Measure | Reading |
|---|---|---|
| Q22 slider -> margin | S07: corner marks at the screen corners, each 64 x 64 units (`A_HUDOptions.xaml:94-97`) -> about 62.6 px if `S` = 0.9778 (also confirms `S` for a stretched page). S08: the corner's inner offset `px2u` at the shown % | margin units per slider fraction = offset units / (% / 100). The slider steps 0.025 by tick, max 0.69 (`layout.md` 5.2) |
| Q22 equality | S09 vs S01: shift of the minimap block's left edge (root margin 7, `layout.md` 7) | shift = the S08 corner offset -> `SafeFrameMargin` = `HUDSafeFrameMargin` |
| Q21 radar Y | S01: bottom edge of the radar ring (the 186-unit panel at scale 0.864 = 160.7 units, dock `323,0,0,31`, deployed `A_Hud.xaml:71,131`) | ring bottom at y ~1561 px (39.6 units up) -> code offset -10 x scale (up, the tool's assumption, `tools/make_radar.py:45-46`); ~1576 px (25.0 units) -> +7 x scale (down); ~1580 px (20.6 units) -> +12 x scale. The ring's left edge should be at ~27 px in every case (X offset -342 x 0.864) |

### 5.4 HUD data, text and colour (S01, S02, S04, S05, S13)

| Q | Where | Reading |
|---|---|---|
| Q12 colours | S01, the five swatches: read one pixel in the middle of each (command in section 6) | `#808080` -> (128,128,128) means colours pass through unchanged. Values near 55 or 188 mean a linear/sRGB conversion. The 50 % white over black: 128 -> blending in sRGB space; ~188 -> blending in linear space (a stock `LinearToSRGBEffect` exists, `xaml-toolkit.md` 6, which hints at linear work somewhere, inferred). Pink (255,43,214) checks channel accuracy |
| Q13 fonts | S01, the eight rows | height of the "H" in px / 20 = px per `CapHeight` unit (expected 0.9778 if `CapHeight` is in UI units). The `FastTextBlock` row gives the `FontSize`-to-cap ratio. `%` and the degree sign: drawn, blank or a box, per face |
| Q19 Header | S01, S02 | car name and PI shown in S01 -> `Header` is filled outside the menu. Blank in S01 but shown in S02 -> filled once the menu has opened. Blank in both -> menu-only (or never in free roam) |
| Q26 textures | S01, the three 32-unit squares; the amber disc on the map | left (existing `NorthIndicator`) drawn and middle drawn -> new swatchbin names load from `mediapc`. Right drawn -> a loose WebP decodes from a XAML path. Amber disc under your arrow -> new map texture names load. Cross-check in the capture: opened or not |
| Q18 CarOpacity | S04 vs S05, the number beside each radar marker | 1.0 everywhere -> not a distance fade; lower when farther -> a distance fade usable for size or colour rules. The marker's own transparency should match the number (stock binds it to `Opacity`, L58) |
| Q17 name tags | S04 vs S05: the label's text height in px | same height -> screen-space labels; smaller when far -> scaled with distance in the world. If drivatars show no tag offline, Q17 stays open |
| Q20 effects | S13, the effect row under the radio card: white "FX" (control), glow, blur; pink "FX" (control), saturation 0 | each effect: visibly applied (glow halo, soft blur, pink turned grey), drawn without the effect, invisible, or the card missing / a crash. A missing card or a crash answers "not usable" for the set (it cannot say which one; repeat with one effect at a time) |
| Q23 route width | S12: on a stretch where the route follows the road class you stand on, the route band px vs the same road's colour band px just off the route (measure both across the road) | ratio ~0.61 -> route `Size` 7 everywhere (the misspelled `profile_track_restruction` is ignored); ~1.13 -> 13 (`MapIncludeRoutes.xml` L20, L23; `map-roads.md` 6) |

### 5.5 Files the game opened (capture)

The report `work/procmon/session_<time>_report.txt` lists every installed mod file the game opened, with first/last
time and result (`tools/procmon_crash_report.py` docstring lines 1-14); the probe's files are in it. To see whether
the `media` twin was opened instead, filter the session CSV:

```python
# python -I scan.py work/procmon/session_<time>_fh6.csv tracks\defaulttracksettings.xml
import csv, sys
S = chr(92)
want = sys.argv[2].lower().replace('/', S)
r = csv.reader(open(sys.argv[1], encoding='utf-8-sig', errors='replace'))
h = next(r); t, o, p, res = (h.index(k) for k in ('Time of Day', 'Operation', 'Path', 'Result'))
for row in r:
    if row[o] == 'CreateFile' and row[p].lower().endswith(want):
        print(row[t], row[res], row[p].split(S + 'Content' + S, 1)[-1])
```

| Q | Opened from `mediapc` | Only the `media` twin opened | Neither |
|---|---|---|---|
| Q14 (each data file) | that area honours `mediapc` overrides: mods can stop replacing `media` files | not honoured: keep replacing in `media` via Deploy-Mod | not read in this session (for example `Presets_Island.xml`, never opened in the 2026-11-15 capture) |
| Q15 `UI/HUD/HUDPriorities.xml` | read at runtime: HUD status routing is moddable as a loose file | | built into the scenes ("Build UI Scenes", its header line 17): not moddable loose (inferred) |
| Q16 `UI/App.xaml` / `UI/AnthemApp.xaml` | the one opened is the runtime root (`hud-scenes.md` says App.xaml, inferred) | | both read from inside the archive only, or neither: still open |
| Q26 `VCCC_Probe*` | the loader looks up new names | | not looked up |
| Q27 RosySunsets' `mediapc/TimeOfDay/*.xml` | read later (photo mode or Homespace) | | still never read: RosySunsets can be trimmed to its LUTs (`cut-content-data.md` opportunities) |
| Q31 loose over a `mediapc` archive | `mediapc\ui\scenes\anthem\a_hud.xaml` opened while `mediapc\ui.zip` is open (again; see below) | | |

Loose UI files are opened on demand, not when listed: in the 2026-11-15 capture the startup listing named many
loose scenes, but `a_hud.xaml` and `a_pausemenu.xaml` were opened only at 12:42:51, when the HUD loaded (computed
from `work/procmon/session_2026-11-15_124044_fh6.csv`: 136 distinct paths under `mediapc` with a `CreateFile`, 74
`QueryDirectory` events there). An open is therefore a read, not a side effect of the listing.

Q31 is already answered by that capture: `mediapc\ui.zip` (then the minimap archive) had 25 file events from
12:40:53.78 to 12:42:51.41 (5 of them `CreateFile`, the last at 12:42:45.93), and the loose
`mediapc\ui\scenes\anthem\a_hud.xaml` was opened at 12:42:51.44 (one `CreateFile`, SUCCESS; 2 events)
(`work/procmon/session_2026-11-15_124044_report.txt` lines 158 and 169; the report's `xN` counts `CreateFile`,
`QueryOpen`, `ReadFile` and `CreateFileMapping` events together, `tools/procmon_crash_report.py` line 160; the
`CreateFile` counts are from the session CSV). The game looked the loose file up although
the archive it had open contains the same entry. That the loose copy then wins is inferred from what has been seen in
game since (the theme's radar dock and layout edits, which live only in the loose `A_Hud.xaml`), not from the
capture. `mod-file-matrix.md` 8 and its open question 1 can cite this for the lookup. The new capture repeats the
observation for free.

---

## 6. Measuring a screenshot with tools/hud_coords.py

`tools/hud_coords.py` converts between screenshot pixels and UI units with `S = k x min(W/1920, H/1080)`
(defaults 3840 x 1600, k 0.66; pass `--screen WxH` and `--scale k` for anything else). It has four commands:

| Command | Use here |
|---|---|
| `python -I tools/hud_coords.py grid S01.png S01_grid.png [--boxed]` | draws a thin cyan line every 100 units and a pink line every 500 units (ffmpeg), counted from the top-left screen corner, or with `--boxed` from the page box corner; plain for HUD shots (S01-S06, S09, S11-S13), `--boxed` for pages (S07, S08, S10) |
| `python -I tools/hud_coords.py box x0 y0 x1 y1 [--boxed]` | a rectangle you read off the screenshot (pixel corners) -> its size in units and the margins for each anchor (inside the page box with `--boxed`). Use it on the radar ring, the map frame, your arrow, the telemetry table, the font rows, the ellipse's bounding box |
| `python -I tools/hud_coords.py px2u x y [--boxed]` | one pixel -> units from each edge; `--boxed` measures inside the centred 1920 x 1080 page box (pages such as Settings and Telemetry). Run it twice, with `--scale 0.66` and `--scale 1`, to compare the two layout models (section 5.3) |
| `python -I tools/hud_coords.py u2px L T R B` | the other way: where a margin lands in px. The predictions above came from it (radar ring: `u2px 27.5 0 0 39.6` -> left 26.9 px, bottom edge y 1561.3) |

Reading pixel positions: any viewer that shows the cursor position (Paint shows it in the status bar), or crop with
ffmpeg. Reading a pixel colour without extra Python packages:

```sh
ffmpeg -v error -i S01.png -vf "crop=1:1:X:Y" -f rawvideo -pix_fmt rgb24 - | python -I -c "import sys; print(list(sys.stdin.buffer.read()))"
```

For an element under a `RenderTransform` scale `s` about origin `o`, the drawn box is `o + s (box - o)`; undo that
before comparing with margins (`layout.md` 8 step 6). The probe panel has no scale; the radar has 0.864 about its
bottom-left (deployed `A_Hud.xaml:130-131`).

---

## 7. Not covered by this session

| Question | Why not | What would settle it |
|---|---|---|
| Remote players' `game_state` and `universe_state` in an estate; estate popping (`map-icons.md` 15 q3-4) | needs other players (online); this session gives only the local car's state (Q11) | an online session with the standard minimap, no capture running |
| `link_skill_state` frequency; `vccc_friend_fill` order on real convoy members | online only | an online convoy; Q6 already answers the order rule |
| Electric-only speedometer values for combustion cars (`hud-controls.md` U6) | the speedometer is a loose file owned by the installed VCCC-Speedo option; planting there means a variant of that group, a third install | a later probe as a variant of VCCC-Speedo printing `GearNext`, `GearPrevious`, `Regen*`, `Power*` |
| Fractional `PlacementRatio`, HUD `scale`/`dynamic_pos` animations, mode HUD swap, full tag vocabulary (`map-icons.md` 15 q5, q7, q8, q11) | q5 and q7 need more plants than one short session should carry; q8 needs Eliminator (online); q11 is in the exe | a second map probe; an Eliminator session |
| `SnapSize`, `OptimizeDiscontinuousColourChange`, `ColorChallenge` (`map-roads.md` 14 q6) | no clear on-screen signature to look for | |
| FOV blending | FOV is held at 55/55 to keep the scale measurement clean | repeat P1 with `MaxFOV` changed instead of elevation |
| Narrower-than-16:9 formula, `AutoScaleValue`, pause-menu root clipping (`layout.md` 9 q1, q2, q6) | need a different window shape or an element that crosses the box | a windowed 4:3 run |
| Which `.ppr` drives the open world, `.ppr` value patches, bloom interplay, light-controller details, `x64` folder, method-22 contents (`cut-content-data.md` open questions) | either unreadable from screen or needs a real value change, which is not a probe | targeted mods one at a time |
| `zipmanifest.xml` trust, manifest priority, seeds, envelope field (`packaging.md` 9) | would need a replaced `media` zip; the `mediapc` route already works | |
| Pause tile elevation, race-border timing, Hide & Seek storyboards, screen-shadow timing (`hud-scenes.md` fact-check notes) | not on the path of this session | |
| Last merged dictionary wins (`global-knobs.md` lookup point 5) | needs a duplicate key planted in a later-merged dictionary | a one-value probe in `Shared_Hud.xaml` |
| `Horizon_A_tf` in RU/EL/PL (`xaml-toolkit.md` 5.3) | needs a language switch | |

---

## 8. After the session

1. Install 2 (standard minimap back) and confirm the safe frame is 0 %. The switch installs the staged
   `mods/VCCC-Minimap` (v4.8, see the top of this page), so the installer's angle, road-width and arrow bakes run on
   it again (`scripts/Mod-Menu.ps1` lines 750-764). Delete the probe folder or keep it out of Git.
2. Write each answer into the open-question section of the doc it came from (`map-roads.md` 14, `map-icons.md` 15,
   `layout.md` 9, `cut-content-data.md` open questions, `packaging.md` 9, `xaml-toolkit.md` 6 and 13,
   `hud-controls.md` opportunities, `our-build.md` open questions, `mod-file-matrix.md` 16) with the screenshot
   number and the measured px, and turn the matching "(inferred)" marks into facts or corrections. The README's "Open" paragraph and its "Corrections" table follow.
3. If Q8 confirms model A, the telemetry shift and the 16:9 pop-up banner position in `scripts/Mod-Menu.ps1`
   (lines 695, 698) need the values from `layout.md` 7.1; if model B, `layout.md` 3.3 and 7.1 are wrong and get
   rewritten.
4. Keep the capture CSV (`work/procmon/session_<time>_fh6.csv`) next to the 2026-11-15 one; the `.pml` is deleted
   after a normal exit (`tools/capture_crash.ps1` lines 13 and 19-20).

---

## 9. Sources

| What | Where |
|---|---|
| Gap list this plan answers | the project's opportunity review, section "Gaps" (items 1-6, 9, 10, 13-16) |
| Open questions | `map-roads.md` 14, `map-icons.md` 15, `layout.md` 9, `cut-content-data.md` "Open questions", `packaging.md` 9, `hud-controls.md` opportunities and line 2231, `hud-scenes.md` lines 67 and 1982-1992, `xaml-toolkit.md` 6, `our-build.md` "Open questions" (L526-538), `mod-file-matrix.md` 16 (open questions 1-4), `README.md` "Open" |
| Deployed minimap files | `<game>/Content/mediapc/UI.zip`, extracted to `work/knowledge_x/test-plan/deployed/` (74 files: `MapProfiles/`, `Controls/HUDAnnaControl*`, `Controls/HUDProximity*`, `Controls/HUDRadioControl.xaml`, `HUD/`, the app roots); staged v4.8 copy compared with `tools/fzip_compare.py` (1 entry differs, 2 lines) |
| Camera keys | deployed `Controls/HUDAnnaControl.xaml` L2947-2957; map size L31-32; root `PART_LayoutRoot` L4504 |
| Player and drivatar groups | deployed `MapIncludeHudVehicles.xml` L276-293 (switch shape), L323-347 (you), L437-465 (drivatars); size keys `MapIncludeSharedResources.xml` L818-821 (`vccc_vehicle_size_2x2` 22, `vccc_player_size_4x4` 40 for `hud`) |
| Icon cell coverage | deployed `mediapc/UI/Textures/data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin` (identical to the staged copy), decoded with `tools/swatch_view.py`: drivatar (15,0) 40 x 40 of 64; arrow (5,0) 76 x 101 of 128 |
| What the game read on 2026-11-15 | `work/procmon/session_2026-11-15_124044_fh6.csv`: 136 distinct `CreateFile` paths under `mediapc`, 74 `QueryDirectory` events; `work/procmon/session_2026-11-15_124044_report.txt` lines 158, 169 (Q31); `cut-content-data.md` "What the game actually reads" |
| Installed mods and files | `backups/installed/*.json` (15 records; VCCC-Minimap 63 files); `<game>/Content/mediapc` top level: `Audio`, `PostEffects`, `TimeOfDay`, `UI`, `UI.zip`, `colourgrades` |
| Installer behaviour | `scripts/Mod-Menu.ps1` lines 668-675 (`Update-AllBakes`), 694-698 (screen presets), 726 (angles), 750-751 (angle bake only for `VCCC-Minimap`), 768 (FX groups) |
| Effect syntax | `work/stock/UI/Scenes/Anthem/A_EffectGallery.xaml:22, 37, 47` (values), 103-112 (how they are applied); keyed effect pattern `Resources/Anthem/Global_Theme_Default.xaml:9-13` |
| Radio card (P8) | stock `Controls/HUDRadioControl.xaml` L16/L276 (resources), L236 (insert point), L240-251 (show/reset timing); deployed copy differs only at line 13 (`Margin="0,0,0,639"`); not shipped loose by any of the 15 install records |
| Night dim | deployed `<game>/Content/mediapc/UI/Scenes/Anthem/A_Hud.xaml:91` (opacity 0.7 while `AreHeadlightsOn`) |
| Drivatar fallback | deployed `MapIncludeHudVehicles.xml` L452 (`race` admitted), L462 (`NotFilter is_in_world_car`) |
| Telemetry geometry | deployed `<game>/Content/mediapc/UI/Scenes/Anthem/A_Telemetry.xaml:1387, 1417-1419`; `tools/make_telemetry.py:195-203` |
| Radar dock | deployed `<game>/Content/mediapc/UI/Scenes/Anthem/A_Hud.xaml:71-73, 126-131`; `tools/make_radar.py:35-46` |

---

## 10. Fact-check notes

Second pass, 2026-11-21: 62 claims re-derived with separate scripts against the deployed archive
(`<game>/Content/mediapc/UI.zip`, SHA-256 and size matched, its 74 extracted entries byte-equal to the copy in
`work/knowledge_x/test-plan/deployed/`), the stock `media/UI.zip`, the install records, the tools and the 2026-11-15
capture.

Confirmed as written (selection): the staged-versus-deployed difference (1 of 455 entries, lines 4803 and 5334 only);
63 files in the VCCC-Minimap record and 15 records; all eight camera values at L2947-2957; map 460 x 660 at L31-32;
the trail at L5002; `HUDProximityRadarControl.xaml`, `HUD/HUDPriorities.xml` (11,507), `App.xaml` (8,219) and
`AnthemApp.xaml` (8,796) byte-identical to stock; `HUDRadioControl.xaml` differing from stock only at line 13; no
record ships the radio or radar control loose; every data-file size in 3.4 and the AtmosphereMax ownership of the
"as deployed" copies; the drivatar and player group lines (L323-347, L437-465, L446-447, L450, L452, L462-463); size
keys at `MapIncludeSharedResources.xml` L818-821; route sizes 13 / 7 at `MapIncludeRoutes.xml` L20 / L23 and the
0.61 / 1.13 ratios; road `Size` lines L104 (dirt) and L165 (A roads), with all 46 `Size` lines of the deployed
`MapIncludeHudRoads.xml` equal to stock; atlas coverage (drivatar cell 40 x 40 of 64, arrow cell 76 x 101 of 128,
decoded; 80 x 80 and 151 x 202 on the HiRes sheet); the stock map syntax precedents (`MapProfileTest.xml:636`,
`MapIncludeMainCampaign.xml:522`, `mapincludeatlaslocations.xml:351`, `MapIncludeMainShowcases.xml:140`,
`MapIncludeHudBarnFinds.xml:15-18`, `MapProfileMapIsolated.xml:47,52`); the six `game_state` values all occur in stock
map XML; the effect gallery values (L22, 37, 47) and uses (L103-112); radio card lines L16 / L236 / L240-251 / L276;
converters at `Global_Converters.xaml:259, 261`; corner marks 64 x 64; the night dim at `A_Hud.xaml:89-91` (all 43
HUD controls sit inside `AdjustableSafeFrame`); radar dock 323,0,0,31 and scale 0.864 about 0,1; telemetry margins,
1.5625 scale and 427 / 205 shift at `A_Telemetry.xaml:1417-1419`; installer lines 668-675, 693-698, 710, 726,
750-751 and 768 (`Update-Fx` returns unless the mod's group is in `$FxGroups`, line 780); capture header lines 8-14
and 22-23; the capture's first event 12:40:45.06, first `mediapc` access 12:40:52.84 (`QueryOpen` of
`mediapc\hash.manifest`), 136 distinct `CreateFile` paths and 74 `QueryDirectory` events under `mediapc`, and the
first `CreateFile` of `a_hud.xaml` / `a_pausemenu.xaml` at 12:42:51.44 / 12:42:51.65. Every pixel prediction was
recomputed, and `tools/hud_coords.py` reproduces the three quoted outputs (`u2px 27.5 0 0 39.6` -> 26.9 / 1561.3;
`px2u 1057 100 --boxed` -> 77.4; `px2u 614 100 --boxed --scale 1` -> 78.5).

Corrected in place:

- P2: `PART_LayoutRoot` has no row definitions (children: state groups, render transform, one Grid, two
  `AudioEvent`s), so `Grid.Row="1"` did nothing and the panel was not "in the map row"; it sits at the top of the
  chat-history row, at least 6 units above the map top (about y 930 px, not 936). `Grid.Row` was removed from the
  snippet. It is also not the last child: the two `AudioEvent`s follow it.
- Text-edge precedent: L5016 is a `Grid`; the `FZTextBlock` with `VCCC_Effect_TextEdge` is L5017 (also L4795).
- `Header` bindings: `CarPI` is at L5255, outside the cited L5246-5254 (now L5246-5256).
- Radar template: `Grid_Opacity` closes at L61 and `Grid_Rotation` at L62 (were L60 / L61).
- `MapIncludeHudVehicles.xml`: the ResourceGroup closes at L321 (L320 closes a `Resource`); `vccc_friend_fill` ends
  at L293.
- Step B fallback: the drivatar disc is not grey with the probe in (P5 tints it); the atlas cell is grey.
- Q31: the report's x25 / x2 are event counts over four operations, not opens; `ui.zip` had 5 `CreateFile`s
  (last 12:42:45.93) and the loose `a_hud.xaml` one.
- Line references: `make_radar.py` -10 x scale at L45-46 (not 44-45); `Mod-Menu.ps1` minimap bakes end at L764;
  the `.pml` rule is `capture_crash.ps1` L13 with L19-20; `our-build.md` open questions are L526-538.
- Filled in the missing byte sizes (distant-tree templates, weather files, HiRes icon sheet).

Still inferred or unverified: that the page title sits on the 78-unit scene padding (Q8 prediction); that
`tools/validate.py` accepts or rejects a loose `.webp` (unverified; the validator modules have no WebP handling);
that the FX bake leaves the probe's copied files unchanged (inferred: the deployed copy already carries the current
pick); every "expected" reading in section 5 is a hypothesis for the session to test.
