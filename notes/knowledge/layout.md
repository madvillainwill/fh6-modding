# Layout: how on-screen placement works (and how to turn a screenshot into margins)

Reference for placing HUD and page elements exactly. Sources are the stock UI archive `media/UI.zip`
(extracted to `work/stock/UI`, 386 `.xaml` + 69 `.xml`), the English string table
`media/Stripped/stringtables/EN.zip`, the project's own mod files, and in-game measurements recorded in the
project notes and tool docstrings. Paths without a prefix are relative to the extracted `UI.zip` root; line numbers
are 1-based. "(inferred)" marks anything not proven by a stock file or an in-game measurement.

Helper scripts used for the counts (all read-only): `work/knowledge_x/layout/root_attrs.py` (root alignment of every
control), `work/knowledge_x/layout/layoutroot_scan.py` (every LayoutRoot-styled element).

Related notes: `notes/knowledge/hud-controls.md` (per-control catalogue), `notes/knowledge/_toolkit_head.md`
(XAML features, converters, ZPanel).

---

## 1. The model in one paragraph

Every scene draws in **UI units**. One resource, `PART_UIResolutionScaler` (`Resources/Anthem/Global_DataSources.xaml:7`,
type `local:UIResolutionScaler`), supplies a single scale `S = ScaleValue`. Every scene root uses the style
`A_Style_FrameworkElement_LayoutRoot` (`Resources/Anthem/Global_Sizes.xaml:65-85`), which applies
`LayoutTransform = ScaleTransform(S, S)`. What differs between scenes is only the **root size**:

- **Boxed pages** (234 of 251 LayoutRoot-styled elements): the root is exactly 1920 x 1080 units (style
  `A_Style_ScreenSize`, `Global_Sizes.xaml:60-63`, from `A_Double_SceneWidth`/`A_Double_SceneHeight` = 1920/1080 at
  lines 55-56), centred on screen (`HorizontalAlignment`/`VerticalAlignment` = Center, lines 66-71). Anything left
  over on screen is an empty band around the box.
- **Stretched scenes** (9 elements, incl. the HUD and the notification layer): same style, but the instance sets
  `Width="Auto" Height="Auto" HorizontalAlignment="Stretch" VerticalAlignment="Stretch"`, so the root covers the
  whole screen: `W/S` x `H/S` units.
- **Auto-sized centred** (6 elements, e.g. the pause menu): `Width="Auto"` with Center alignment, so the root is as
  big as its content and centred.

These 251 are the elements whose style name contains `LayoutRoot` or `ScenePadding`. Another **75** elements use
styles that derive from `A_Style_FrameworkElement_LayoutRoot` under other names, all 1920 units wide and centred
except the stretched safe-frame indicators (the player-bar styles keep Width 1920 but set Height auto,
`Shared_Bars.xaml:705-706`; per-instance overrides not checked): `A_Style_PlayerBarControl` (56), `A_Style_PlayerBarControl_WithTokens` (11),
`H_Style_CameraControl_Container_UnderPlayerBar` (5, `Resources/Anthem/Global_Controls.xaml:2437`),
`A_Style_Grid_HUDSafeFrameIndicators` (2, stretched), `A_Style_PlayerBarControl_Map` (1). The button bar's boxed Grid
lives once in `A_ControlTemplate_ButtonBar` (`Shared_Bars.xaml:644`) and is counted once although every page shows it.

`S` itself (best-supported model, details and evidence in section 3):

```
S = k * min(W / 1920, H / 1080)          W, H = render resolution in px; k = "User Interface Scale" option (1.0 = 100 %)
px = units * S          units = px / S
```

The `min()` part is (inferred) for screens narrower than 16:9; for 16:9 and wider screens it is `H / 1080`. The whole
formula is fitted to measurements at a single resolution and a single UI scale (3840 x 1600, k = 0.66, section 3.2);
other resolutions and other k values are (inferred) from it.

---

## 2. Scene roots: exact definitions

### 2.1 Styles

| Style | File:line | What it sets |
|---|---|---|
| `A_Style_ScreenSize` | `Resources/Anthem/Global_Sizes.xaml:60` | Width 1920, Height 1080 |
| `A_Style_FrameworkElement_LayoutRoot` | `Global_Sizes.xaml:65` | BasedOn ScreenSize; H/V alignment Center; RenderTransformOrigin 0.5,0.5; `LayoutTransform` ScaleTransform `ScaleX/ScaleY = {Binding ScaleValue, Source=PART_UIResolutionScaler}`; `local:ZPanel.Transform` ScaleTransform3D `ScaleZ` = same value |
| `A_Style_Border_ScenePadding` | `Global_Sizes.xaml:93` | LayoutRoot + Padding `A_Thickness_ScenePadding` = 78 (line 88) |
| `A_Style_Border_ScenePadding_TiledScene` | `Global_Sizes.xaml:99` | Padding 72,72,72,120 (line 89) |
| `A_Style_Border_ScenePadding_Opus` | `Global_Sizes.xaml:105` | Padding 78,120,78,152 (line 90) |
| `A_Style_Border_ScenePadding_Opus_BottomAnchor` | `Global_Sizes.xaml:111` | Padding 78,120,78,102 (line 91), VerticalAlignment Bottom |
| `A_Style_Border_ScenePadding_Playlist` | `Resources/Anthem/Shared_FestivalPass.xaml:11` | Padding 78,132,78,102 (line 9); no element in the archive uses it |
| `A_Style_PlayerBarControl` (top bar) | `Resources/Anthem/Shared_Bars.xaml:696` | BasedOn LayoutRoot, VerticalAlignment Top, Height auto (lines 700-706), so the top bar is 1920 units wide and horizontally centred like the box, but Top-aligned in the full-screen page grid, i.e. at the screen's top edge rather than the box's (inferred from the alignment) |
| `A_ControlTemplate_ButtonBar` (bottom button hints) | `Shared_Bars.xaml:643-661` | Grid with LayoutRoot style, VerticalAlignment Bottom; inner margin `A_Thickness_Margin_ButtonBar` = 72,0,72,51 (line 10) |
| `A_Style_Control_ScreenBackground` | `Resources/Anthem/Global_Controls.xaml:12-34` | full-screen glass (`FZMaterial` + `FZMaterialGlassCapture`, not boxed) + a boxed LayoutRoot for the loading spinner |
| `A_Style_FrameworkElement_LayoutRoot_HUD` | `Scenes/Anthem/A_Hud.xaml:12-49` | BasedOn LayoutRoot; Opacity 1, fades to 0 (0.4 s delay, 0.75 s) while `AreRaceBordersActive` |
| `A_Style_Grid_HUDSafeFrameIndicators` | `Scenes/Anthem/A_HUDOptions.xaml:62`, `A_OptionsMenu.xaml:190` | LayoutRoot, Width/Height Auto, Stretch (full screen), Hidden unless a safe-frame slider is focused |

14 styles are directly `BasedOn` LayoutRoot or ScreenSize (grep over the archive); 16 derive from LayoutRoot
directly or through another style.

Page size: `A_Style_Page_Generic` (used by `A_Hud.xaml:9`, `A_Telemetry.xaml:2`, `A_NotificationLayer.xaml:9` and
most scenes) has two definitions. `App.xaml:84` only hides the page while `IsUIVisible` is false;
`AnthemApp.xaml:81-96` also sets Width/Height 1920 x 1080 and a `DebugOnly/SampleBackgrounds/Hud1.png` background.
Since the HUD spans the whole screen in game, the 1920 x 1080 page size is not what runs (inferred: the
`AnthemApp.xaml` copy is an editor/preview setting).

### 2.2 Usage counts (all `Style="{StaticResource ...LayoutRoot|ScenePadding...}"` elements, comments stripped)

| Style reference | Elements |
|---|---|
| `A_Style_FrameworkElement_LayoutRoot` | 152 |
| `A_Style_Border_ScenePadding` | 54 |
| `A_Style_Border_ScenePadding_Opus` | 39 |
| `A_Style_Border_ScenePadding_TiledScene` | 2 |
| `A_Style_FrameworkElement_LayoutRoot_HUD` | 1 |
| `..._ViewAuction`, `..._SIDIPurchaseCar`, `..._Opus_BottomAnchor` | 1 each |

Classification by instance attributes (`layoutroot_scan.py`): **234 boxed**, **9 stretched**, **6 auto-centred**,
**2** fixed to `A_Double_PanelWidth`.

Stretched (full-screen) roots:

| Scene | Line | Element |
|---|---|---|
| `Scenes/Anthem/A_Hud.xaml` | 76 | `Grid PART_LayoutRoot` (style `..._HUD`) |
| `Scenes/Anthem/A_NotificationLayer.xaml` | 828 | `Grid` (pop-up banner, 3-2-1, race countdown, sign-language video) |
| `Scenes/Anthem/A_Map.xaml` | 846 | `Grid` in the template of the map pin `ContentControl x:Name="Pin"` (lines 836-845) |
| `Scenes/Anthem/A_PhotoMode.xaml` | 821 | `Decorator Canvas_Watermark` (also `MaxWidth`/`MaxHeight` bound to `WatermarkCanvasMaxWidth/Height`, lines 828-829) |
| `Scenes/Anthem/A_CopterHud.xaml` | 35 | `Grid` |
| `Scenes/Anthem/A_PropPlacementHud.xaml` | 734 | `Grid` |
| `Scenes/Anthem/A_RouteBlueprintHud.xaml` | 78 | `Grid` |
| `Scenes/Anthem/A_ConfirmCarE3.xaml` | 26 | `Grid` |
| `Scenes/Anthem/A_IconTestMap.xaml` | 94 | `Decorator` |

Auto-sized, centred roots: `A_PauseMenu.xaml:405` (`scene_decorator`), `A_EstateMenu.xaml:37`, `A_RivalsMenu.xaml:37`,
`A_CreateEventlabMenu.xaml:31`, `A_EventLabMenuTiled.xaml:31`, `A_RareCarDealershipLanding.xaml:93`.

Fixed to `Width="{StaticResource A_Double_PanelWidth}"`: `A_OnlineAdventurePlayerSettings.xaml:67`,
`A_OnlineAdventureSettings.xaml:70`.

Scenes with their own `Grid x:Name="AdjustableSafeFrame"` (`Margin="{Binding SafeFrameMargin}"`), 8 in all:
`A_Hud.xaml:82`, `A_CarMeetsHud.xaml:200`, `A_CopterHud.xaml:40`, `A_BucketListChallengeCreationHud.xaml:45`,
`A_PropPlacementHud.xaml:739`, `A_ConfirmCarE3.xaml:33`, `A_RouteBlueprintHud.xaml:83`,
`A_RouteBlueprintCheckpointEditor.xaml:43`; plus a test scene binding the same margin on a Decorator
(`A_MimicControlTestScene.xaml:13`).

### 2.3 Typical boxed page skeleton (stock `A_HUDOptions.xaml:148-165`)

```
Grid                                   (page, full screen, unscaled container)
  Control  A_Style_Control_ScreenBackground     full-screen glass, not boxed
  PlayerBarControl  A_Style_PlayerBarControl     boxed (LayoutRoot), top
  ContentControl  A_Style_ButtonBar              boxed (LayoutRoot in its template), bottom, margin 72,0,72,51
  Grid
    Border  A_Style_Border_ScenePadding          boxed 1920x1080, padding 78
      Grid PART_LayoutRoot ... content
    Grid  A_Style_Grid_HUDSafeFrameIndicators    stretched, Margin = HUDSafeFrameMargin
```

So on a page, only backgrounds bleed to the screen edges; titles and lists sit in the centred 1920 x 1080 box. The top
bar and the button hints use the same 1920-wide, horizontally centred box, but their styles override the vertical
alignment (PlayerBar: Top + Height auto; button-bar Grid: Bottom, `Shared_Bars.xaml:644-646`), so on screens with a
top/bottom band (By > 0) they sit at the screen's top and bottom edges, not the box's (inferred from the alignments;
not measured).

### 2.4 Other scaler properties

| Property of `PART_UIResolutionScaler` | Uses | Where | Meaning |
|---|---|---|---|
| `ScaleValue` | 19 (7 files) | LayoutRoot style (`Global_Sizes.xaml:76,77,82`), separate ScaleTransforms in `Shared_CarLabel.xaml:222-223` and `Shared_TiledMenus.xaml:1233,1245`, `Global_KitParts.xaml:3765`, and `OutlineEffect UiScalerValue` in debug/test files | `S` |
| `HorizontalScaleValue` | 1 | `A_FestivalPassScene.xaml:6651` | Used as `screenFraction = offsetUnits / 1920 * HorizontalScaleValue + 0.5` (converter at lines 6646-6656), so it equals `1920 * S / W`: the share of screen width the 1920 box covers (inferred from that formula) |
| `IsScreenVisiblePastUISizeHorizontal` | 1 | `A_FestivalPassScene.xaml:6636` | Shows a widescreen side-gradient when the screen is wider than the box (inferred: `HorizontalScaleValue < 1`) |
| `AutoScaleValue` | 6 | `A_NotificationLayer.xaml:762,787,820` | LayoutTransform on watermark / build-info text; meaning unknown (open question) |

All 28 references to `PART_UIResolutionScaler` in the archive are the definition plus the 27 uses above
(19 + 1 + 1 + 6). No vertical counterpart of `HorizontalScaleValue` is referenced anywhere in the XAML.

The FestivalPass comments at `A_FestivalPassScene.xaml:6641-6642` call 980 units from centre "the edge of the 16:9
area" and 1070 "past the edge ... but still within ... fullscreen bleed". Reading 980 as 960 plus a 20-unit bleed is
(inferred).

---

## 3. What `S` is: evidence

### 3.1 The UI scale option

The only UI-size option string in `EN.zip` is `MyProfile.str`: "User Interface Scale" / "The scale of the User
Interface. Use this to adjust the UI size until it best fits your setup." (`IDS_UIScale`, `IDS_UIScaleDesc`). There is
no separate HUD-scale string (searched `MyProfile.str`, `InGame.str`, `GameOptions.str` for scale/HUD/interface/safe).
The "HUD scale 66 %" in the project notes is therefore this option (inferred), written `k = 0.66` below. The option
list itself is code-driven (`A_OptionsMenu.xaml` has no per-option XAML), so the option's range is not in the files.

### 3.2 Measurements that pin `S` (3840 x 1600, k = 0.66)

| # | Scene type | Measurement | Source | Implied S |
|---|---|---|---|---|
| M1 | stretched page (`A_NotificationLayer`) | stock pop-up `Margin="0,43,0,0"` sat 42 px down | `tools/make_convoy_toast.py:4-6` | 0.977 |
| M2 | HUD | minimap root `Margin` 7 units = "6 px padding to the border" | project notes (minimap position) | ~0.9 to 1.0 (consistent with 0.978) |
| M1b | stretched page (`A_NotificationLayer`) | first toast try at top 635 "landed ~650 px down"; a later try at 488,935 landed "~10 px left / 17 px higher than aimed" | `tools/make_convoy_toast.py:6,9-10` | ~1.02 (rough: the banner's own inner offsets at that time are not recorded; 4.5 % off M1) |
| M3 | boxed page (`A_Telemetry`) | table with right margin -414 / bottom -90 (inside the stock grid `Margin="72,215,82,132"`, `A_Telemetry.xaml:1378`; mod copy `mods/VCCC-DarkMode/mediapc/UI/Scenes/Anthem/A_Telemetry.xaml:1387,1417`) sat "~444 page units" from the right and "~214" up. The note's own model is "scaled to the screen height" (`tools/make_telemetry.py:193`), so it converted px with 1.4815 px/unit (inferred), i.e. ~658 px and ~317 px | `tools/make_telemetry.py:200-201` | see 3.3 |

### 3.3 The telemetry measurement decides between the two models

Prediction for M3 (table right-aligned, so its right edge = box right edge + 414 - 82 = 332 units outside the box;
bottom edge = box bottom - 132 + 90 = 42 units above the box bottom):

| Model | S | Box on screen | Right gap predicted | Bottom gap predicted | Measured |
|---|---|---|---|---|---|
| k applies to pages too | 0.9778 | 1877 x 1056 px, bands 981 px (sides) / 272 px (top, bottom) | 981 - 332*0.9778 = **656 px** | 272 + 42*0.9778 = **313 px** | ~658 px / ~317 px |
| pages ignore k | 1.4815 | 2844 x 1600 px, bands 498 px / 0 | 498 - 332*1.4815 = 6 px | 0 + 42*1.4815 = 62 px | ~658 px / ~317 px |

The first model matches both axes within 1-2 %, provided the px figures behind M3 were converted at 1.4815 (see M3).
Independently of M3, every scene root binds the same `ScaleValue` (2.4), and M1 shows a page-type scene (the
notification layer) at ~0.98 px per unit, not 1.48. Conclusions:

1. **The UI scale applies to every scene, boxed pages included** (inferred from the shared binding plus M1 and M3).
   At k = 0.66 on 3840 x 1600 the 1920 x 1080 page box is then only 1877 x 1056 px.
2. **Negative margins do push past the 16:9 box** (inferred from the M3 fit, not seen directly). The note "negative
   margins do NOT push past the page's 16:9 box" (project notes, telemetry entry) came from reading the result with
   S = 1.4815; with S = 0.9778 the table was ~325 px outside the box.
3. The "336-unit band each side" in the project notes is the k = 1.0 figure. At k = 0.66 the bands are 1003.6
   units (sides) and 278.2 units (top/bottom), see 4.2.

### 3.4 HUD and pages share one S

The HUD root (`A_Hud.xaml:76-81`) uses the same style and the same `ScaleValue` binding as pages; it only stretches.
M1 (a stretched page) and M2 (the HUD) give the same ~0.98 px per unit. So a stretched page and the HUD have identical
unit grids (inferred from the shared binding, consistent with M1/M2).

---

## 4. Conversion tables

### 4.1 Formulas

```
S  = k * min(W/1920, H/1080)
Wu = W / S        Hu = H / S                 screen size in units (what a stretched root spans)
Bx = (Wu - 1920) / 2                          side band around a boxed page, units
By = (Hu - 1080) / 2                          top/bottom band, units
HorizontalScaleValue = 1920 * S / W           (inferred)
```

For any 16:9-or-wider screen, `Hu = 1080 / k` regardless of resolution, so **a bottom- or top-anchored offset in
units lands at the same fraction of screen height on every such screen** at a given k. Only `Wu` changes with aspect.

### 4.2 Values

| k | Screen | S (px per unit) | Wu x Hu (units) | Bx | By |
|---|---|---|---|---|---|
| 1.00 | 1920x1080 | 1.0000 | 1920 x 1080 | 0 | 0 |
| 1.00 | 2560x1440 | 1.3333 | 1920 x 1080 | 0 | 0 |
| 1.00 | 3840x2160 | 2.0000 | 1920 x 1080 | 0 | 0 |
| 1.00 | 3840x1600 | 1.4815 | 2592 x 1080 | 336.0 | 0 |
| 1.00 | 3440x1440 | 1.3333 | 2580 x 1080 | 330.0 | 0 |
| 1.00 | 2560x1080 | 1.0000 | 2560 x 1080 | 320.0 | 0 |
| 0.66 | 1920x1080 | 0.6600 | 2909.1 x 1636.4 | 494.5 | 278.2 |
| 0.66 | 2560x1440 | 0.8800 | 2909.1 x 1636.4 | 494.5 | 278.2 |
| 0.66 | 3840x2160 | 1.3200 | 2909.1 x 1636.4 | 494.5 | 278.2 |
| 0.66 | **3840x1600** | **0.9778** | **3927.3 x 1636.4** | **1003.6** | **278.2** |
| 0.66 | 3440x1440 | 0.8800 | 3909.1 x 1636.4 | 994.5 | 278.2 |
| 0.66 | 2560x1080 | 0.6600 | 3878.8 x 1636.4 | 979.4 | 278.2 |

At 3840 x 1600, k = 0.66: 1 unit = 0.9778 px, 1 px = 1.0227 units (the "~0.98 px" in the project notes).
At 16:9, k = 1.0: units = px at 1080p, px/1.333 at 1440p, px/2 at 2160p.

---

## 5. The HUD

### 5.1 Root chain (`Scenes/Anthem/A_Hud.xaml`, stock, 205 lines)

| Line | Element | Layout |
|---|---|---|
| 1-10 | `Hud` page, style `A_Style_Page_Generic` | |
| 75 | `Grid` style `A_Style_FrameworkElement_FadeOnlyTransition_0` | full screen |
| 76-81 | `Grid PART_LayoutRoot` style `..._LayoutRoot_HUD`, `HorizontalAlignment/VerticalAlignment=Stretch`, `Width/Height=Auto` | scaled by S, spans Wu x Hu |
| 82-83 | `Grid AdjustableSafeFrame Margin="{Binding SafeFrameMargin}"` | safe area inset (code-supplied) |
| 85-201 | 25 direct children (controls, grids, stack panels, 3 dummy decorators) | overlap in one Grid cell |

Ultrawide behaviour: the HUD spans the whole screen width (stretched root); pages stay in the centred box. At
default safe area the HUD edge is the screen edge (project notes, measured). A later project note (v3.9 entry) says
the minimap block sits "~12 more on the left" than its root margin; whether that is the safe frame or the map's own
inner layout is (unverified).

### 5.2 Safe frame

| Item | Value | Source |
|---|---|---|
| HUD Safe Frame Horizontal slider | 0 to 0.69 (`PART_A_Double_HUDSafeFrameHorizontalMax`), tick 0.025, SmallChange 0.015, snap to tick | `A_HUDOptions.xaml:59,118-135` |
| HUD Safe Frame Vertical slider | 0 to 0.25 (`PART_A_Double_HUDSafeFrameVerticalMax`) | `A_HUDOptions.xaml:60,137-144` |
| Sliders visible | PC only (`IsPC`) | `A_HUDOptions.xaml:218-227` |
| Value shown | `NormalizedHUDSafeFrameHorizontal/Vertical` as a percentage | `A_HUDOptions.xaml:134,143` |
| Preview | four 64 x 64-unit `Icons/Corner.png` corners (rotated 90/0/180/270 deg) in a stretched LayoutRoot grid with `Margin="{Binding HUDSafeFrameMargin}"`; the same indicator grid also exists in `A_OptionsMenu.xaml:190,703` | `A_HUDOptions.xaml:89-99,271-297` |
| Applied to | `AdjustableSafeFrame.Margin` (`SafeFrameMargin`) in 8 HUD-type scenes (2.2). The preview binds `HUDSafeFrameMargin`, a different property; that both give the same value is (inferred) | |
| Default | HUD edge = screen edge | project notes (measured) |

How a slider fraction maps to a margin in units is code (unknown). Because the preview corners are 64 units and live
in the same unit grid, a screenshot of the HUD options page with a safe-frame slider focused gives S directly
(corner px / 64) and the margin (corner offset px / S). (inferred: corners use the same S as the HUD, and the
visible mark fills the whole 64-unit box. The texture is `Icons/Corner.swatchbin` in `media/UI/textures/Anthem.zip`,
4,236 bytes, 64 x 64, format 9; read as BC3 (inferred), its alpha is a 4-texel-wide opaque L along the left and
bottom edges spanning all 64 texels, so the arm length of the mark is the full 64 units.)

### 5.3 Every top-level HUD element (stock)

Precedence: attributes written on the instance in `A_Hud.xaml` win over the attributes on the control's own root
(`Controls/<Name>.xaml`). Observed in game: the mini leaderboard's root says Right/Top
(`Controls/HUDMiniLeaderboardControl.xaml` root), the modded `A_Hud.xaml` instance says Left/Bottom, and the list
showed on the left. "Effective" below applies that rule. Margins are L,T,R,B in units from the safe-frame edge.

| A_Hud line | Element (HUDData.Type) | Container | A_Hud instance attrs | Control root attrs | Effective anchor / margin | Notes |
|---|---|---|---|---|---|---|
| 86 | `HUDActivationControl` x:Name `HUDStatusActivation` (location / activation banner) | safe frame | Left, Bottom, 25,0,0,452 | Left, Bottom, 0,0,0,507 | Left/Bottom 25,0,0,452 | regions `CenterTopScreen`, `LeftCenterTopScreen`, `LeftCenterCenterScreen` |
| 89 | `HUDRadioControl` | safe frame | - | Left, Bottom, 0,0,0,351 | Left/Bottom 0,0,0,351 | |
| 91 | `HUDInfoFeedControl` | safe frame | - | Left, Bottom, 0,0,0,312 | Left/Bottom 0,0,0,312 | |
| 93-97 | `Grid HUDSkill` | safe frame | - | (Grid, Stretch) | full area | |
| 94 | `HUDSkillControl` | HUDSkill | - | Center, Top, 0,80,0,0 | Center/Top 80 down | root is `local:HUDControl` |
| 95 | `HUDSkillTokenControl` | HUDSkill | - | Center, Top, 0,37,0,0 | Center/Top 37 down | |
| 96 | `HUDSkillSongControl` | HUDSkill | - | Center, Top, 0,-6,0,0 | Center/Top -6 | |
| 99-104 | `Grid HUDProximity` | safe frame | H/V alignment from converters (5.4) | | RightBottom: Right/Bottom | code adds LocationX/Y (5.4) |
| 102 | `HUDProximityBlindspotControl` (radar panel 186 x 186, `A_Radar_Size`) | HUDProximity | - | Stretch, Stretch | fills HUDProximity | item `TranslateTransform X/Y = LocationX/Y` (`Controls/HUDProximityBlindspotControl.xaml:81`) |
| 103 | `HUDProximityRadarControl` (car rectangles 16 x 26) | HUDProximity | - | Stretch, Stretch | fills HUDProximity | items rotate + translate by `RadarCarRotation`, `LocationX/Y` (`Controls/HUDProximityRadarControl.xaml:50-51`) |
| 106-117 | `Grid HUDAnnaAndSpeedometerAndConvertibleAndLoadingSpinner` | safe frame | - | (Grid) | full area | |
| 107 | `HUDAnnaControl` (minimap + ForzaLink; map 300 x 300, `A_Double_Map_Width/Height`) | that grid | - | Left, Bottom, -4,0,0,-11 | Left/Bottom -4,0,0,-11 | `PART_LayoutRoot` carries the Vibration RenderTransform |
| 108 | `StackPanel HUDSpeedometerAndHUDStatusConvertible`, Horizontal | that grid | Right, Bottom | | Right/Bottom 0 | children left to right |
| 110 | `StackPanel ConvertibleAndLoadingSpinner`, Vertical | above | Right, Bottom | | | |
| 111 | `HUDWaitSpinnerControl` | above | Right | (none) | | |
| 112 | `HUDConvertibleControl` | above | Right, Bottom | Right, Bottom | | |
| 114 | `HUDSpeedometerControl` (analog 288 x 288, digital 302 x 24, electric 345 x 320) | speedo stack | Right, Bottom | Right, Bottom | Right/Bottom corner | Vibration RenderTransform on `PART_LayoutRoot` |
| 120 | `HUDWrongWayControl` | safe frame | Top, 0,260,0,0 | (none) | Stretch(centre)/Top 260 | |
| 124 | `HUDEliminatorProgressControl` | safe frame | Top | Left, Top | Left/Top 0 | |
| 127 | `HUDHideSeekProgressControl` | safe frame | Top | Left, Top | Left/Top 0 | |
| 131-144 | `StackPanel` Vertical, Left, Top | safe frame | | | Left/Top 0, stacked downward | |
| 134 | `HUDRaceProgressControl` | stack | Top | Left, Top | first in stack | |
| 137 | `HUDCreationInfoControl` | stack | - | Left, Top, 0,23,0,0 | 23 below previous | |
| 139 | `HUDTestDriveTimeLeftControl` | stack | Left, Top | Center, Top | left in stack | |
| 141 | `HUDInstructionControl` | stack | Top | Left, Top | | Visibility bound to an option |
| 146-149 | `StackPanel` (default Stretch, items from top) | safe frame | | | top, full width | |
| 147 | `HUDEliminatorCarGradeControl` | stack | - | Right, Top | Right/Top | |
| 148 | `HUDMiniLeaderboardControl` (rows 350 wide, `A_Double_MiniLeaderboard_RowWidth`) | stack | - | Right, Top, 0 | Right/Top, below car grade | region `PlayerList` |
| 152 | `HUDMajorNotificationControl` (max width 1000) | safe frame | - | Top, 0,247,0,0 | Stretch/Top 247 | |
| 154 | `HUDAnnouncementControl` | safe frame | - | Center, Top, 0,155,0,0 | Center/Top 155 | |
| 156 | `HUDRaceVersusControl` | safe frame | - | Center, Center | centre of screen | |
| 158 | `HUDCurrencyAwardControl` | safe frame | - | Left, Center, 490,0,0,0 | Left 490 / vertical centre | |
| 161 | `HUDNetworkStatusControl` | safe frame | - | Center, Top, 0,13,0,0 | Center/Top 13 | |
| 163 | `HUDDriveToEventControl` | safe frame | - | Left, Top, 0 | Left/Top 0 | |
| 164-167 | `StackPanel` Bottom | safe frame | | | bottom, grows up | |
| 165 | `HUDRaceFinishCountdownControl` | stack | - | Center, Bottom, 0,0,0,29 | Center, 29 above subtitle space | |
| 166 | `Decorator` `A_Style_FrameworkElement_SubtitlesSpaceMaker` | stack | | | height = subtitle height (5.6) | |
| 169-172 | `StackPanel` Left, Top | safe frame | | | | |
| 171 | `HUDChallengeControl` (rows 32 high) | stack | - | Left, Top, 0 | Left/Top 0 | |
| 174-186 | `StackPanel` Bottom | safe frame | | | bottom, grows up | |
| 175 | `HUDEliminatorUpgradeChoiceControl` | stack | - | Center, Bottom | | |
| 176-181 | `Grid` | stack | | | | |
| 177 | `HUDMinorNotificationControl` | grid | - | Bottom, 0 | bottom centre | region `CenterBottomScreen` |
| 178 | `HUDStuntPartyProgressControl` (contents 320 wide) | grid | - | Bottom, 0 | | |
| 179 | `HUDRivalsEverywhereControl` (contents 320-400) | grid | - | Bottom, 0 | | root is `local:HUDControl` |
| 180 | `HUDStagedAmbientEventControl` | grid | - | (none) | | |
| 182 | `StackPanel Margin 0,0,0,-12` | stack | | | 12 below the stack bottom | |
| 183 | `HUDPressButtonControl` | above | Margin 0 | Center, Bottom, 0,0,0,14 | Center, margin 0 (instance wins) | |
| 184 | `Decorator` SubtitlesSpaceMaker | above | | | | |
| 188 | `HUDRewardRevealsControl` | safe frame | - | Right, Center, 0 | Right / vertical centre | |
| 190-196 | `StackPanel` Bottom | safe frame | | | | |
| 191 | `HUDHideSeekCompassControl` | stack | Center, 0,0,0,-58 | Center, Bottom | Center, 58 below subtitle space | |
| 195 | `Decorator SubtitleSpaceMakerCompass` | stack | | | | |
| 199-201 | 3 `Decorator`s (dummy statuses) | safe frame | | | | no visuals |

The notification layer (separate stretched page, `A_NotificationLayer.xaml:833-847`) holds
`NotificationPopupControl` (Center/Top `0,43,0,0`), `HUD321Control` (Center/Top `0,300,0,0`) and a bottom
StackPanel (`Margin 0,0,0,128`, Center) with a second `HUDRaceFinishCountdownControl`.

### 5.4 Radar position option

`A_Hud.xaml:51-67` maps `ProximityRadarPositionOptionsEnum` (6 values) to alignments of `HUDProximity`:

| Option | HorizontalAlignment | VerticalAlignment |
|---|---|---|
| RightBottom | Right | Bottom |
| RightTop | Right | **Bottom** (not Top) |
| CenterLeft | Center | Center |
| CenterRight | Center | Center |
| CenterTop | Center | Center |
| CenterBottom | Center | Center |
| (default) | Center | Center |

Four of six options produce the same alignment and RightTop is vertically identical to RightBottom, so the real
screen position comes from code through `LocationX/LocationY`, bound to a `TranslateTransform` on each radar item
(inferred from the mapping plus the item templates). Measured code offset for RightBottom (HUD units, at radar scale
1; with a `RenderTransform` scale `s` on `HUDProximity` it is multiplied by `s`):

| Date (project notes) | Anchor used | X offset | Y offset | Source |
|---|---|---|---|---|
| 2026-11-17 | Right/Bottom (stock) | ~ -342 | "a few units up" | radar measured entry |
| 2026-11-17 | Left/Bottom | ~ -347 (measured twice) | +7 | "Radar dock 930,107" entry |
| 2026-11-17 | Left, s = 1.35 | -469 (= -347 x 1.35) | +16 | "dock 993,-9" entry |
| 2026-11-17 | Left, s = 1.69 | ~ -347 per unit of s | ~ +12 per unit | "Radar SCALE 1.69" entry |
| current tool | Left, s = 0.864 | -342 x s | -10 x s (up) | `tools/make_radar.py:36-46` |

X is stable (-342 to -347 per unit of s) and the same for Left and Right anchoring, so it is a constant translate,
not alignment-relative (inferred). The Y sign differs between notes (open question). In stock that puts the 186-unit
radar ~342 units in from the right edge, i.e. ~54 units left of the 288-unit analog speedo (inferred).

The project's modded `A_Hud.xaml` (`mods/VCCC-DarkMode/mediapc/UI/Scenes/Anthem/A_Hud.xaml:50-73,126-134`) maps
RightBottom to Left, adds a margin converter (`VCCC_Thickness_RadarDock` 323,0,0,31) and scales the grid 0.864 about
its bottom-left (`RenderTransformOrigin="0,1"`): ring box left = 323 - 342 x 0.864 = 27.5 units, matching
`RING_LEFT = 28` (`tools/make_radar.py:38,45`).

### 5.5 Z order

- Inside a Grid, later children draw over earlier ones. Stock `A_Hud.xaml` uses no `Panel.ZIndex` (0 hits), so
  document order is the z order (WPF rule; inferred to hold in the game's UI runtime). The project moved the
  `HUDProximity` grid after the minimap grid so the radar draws over the map (project notes, compass entry; the
  modded `A_Hud.xaml` has `HUDAnnaAndSpeedometer...` at line 114 and `HUDProximity` at 126); the note records the
  change, not an explicit in-game check (unverified).
- `Panel.ZIndex` (not counting `ZPanel.ZIndex`), comments stripped: 114 mentions in 58 files. Explicit values:
  1 (23), 10 (23), 0 (12), -1 (9), 2 (8), 3 (4), 100 (3), -10 (3), 5, 20, 50, -4, -5 (1 each), a resource
  `A_Int32_Icon_ZIndex` (2) and one binding to `UIPageTransitionManager.TransitionIndex`; the other 21 mentions are
  property paths or setters with the value elsewhere.
- `local:ZPanel.*` attached properties (3D panel), all mentions (attributes, setters, property paths), comments
  stripped: `Transform` 50, `ZOffset` 32, `ZIndex` 30, `DisableClipping` 28, `ClippingBias` 26, `SortByDepth` 10,
  `TransformOrigin` 4. The LayoutRoot style also scales Z by S (`Global_Sizes.xaml:80-84`).
- Separate pages (HUD vs notification layer vs menus) are ordered by the game; not controllable from XAML (inferred).

### 5.6 Things that move HUD elements without your edit

| Mechanism | Where | Effect |
|---|---|---|
| Subtitle space makers | `Resources/Anthem/Shared_Hud.xaml:272-287`; used at `A_Hud.xaml:166,184,195` | Decorator height follows `A_GlobalStorageValue_SubtitlesHeight`, animated over 0.15 s; anything above it in a bottom StackPanel lifts while subtitles show |
| Vibration | `RenderTransform` on `PART_LayoutRoot` of `HUDAnnaControl` and `HUDSpeedometerControl` (Rotate `Vibration.OffsetAngle`, Translate `Vibration.OffsetX/Y`) | shakes; replacing that `RenderTransform` removes the shake |
| Race borders | `A_Style_FrameworkElement_LayoutRoot_HUD` (`A_Hud.xaml:16-47`) | whole HUD fades out |
| Code offsets | radar `LocationX/Y` | see 5.4 |
| Region priorities | `HUD/HUDPriorities.xml` (305 lines; 167 `status` entries in 32 `priority` groups, 17 of them named, plus 3 example entries in the header comment) | statuses in one named region hide each other: e.g. `LeftCenterTopScreen` = Activation, Radio, InfoFeed; `CenterTopScreen` = 9 statuses incl. Announcement, MajorNotification, Activation, WrongWay; `CenterBottomScreen` = 15; `LeftBottomScreen` = Anna. Moving an element on screen does not change its region (inferred) |

---

## 6. Transforms as escape hatches

| Tool | Changes layout? | Use |
|---|---|---|
| `Margin` | yes | primary positioning; negative values are fine and do reach outside a boxed page (3.3) |
| `LayoutTransform` (ScaleTransform) | yes: the scaled size is what the parent arranges, so alignment keeps the anchored edge | resize while keeping alignment logic (131 uses in 39 files; telemetry table 1.5625 in the project) |
| `RenderTransform` + `RenderTransformOrigin` | no: siblings and parent do not see it | move or scale after layout. Scale about the anchored corner (origin 0,1 for Left/Bottom, 1,1 for Right/Bottom, 1,0 for Right/Top) to keep that corner fixed. the string `RenderTransform` occurs 1,629 times in 164 files, of which 398 (133 files) are `RenderTransformOrigin` and 3 `RenderTransformable`, leaving 1,228 `RenderTransform` mentions in 148 files (attributes, property elements, paths) |
| `TranslateTransform` X/Y | no | exact shift in units; px = X x S |
| Stretching a boxed root | yes | set `Width="Auto" Height="Auto" HorizontalAlignment="Stretch" VerticalAlignment="Stretch"` on the LayoutRoot element (the 9 stock stretched roots in 2.2 do exactly this) to make margins count from the screen edges |

Scale about origin `(ox, oy)` (fractions of the element size `w x h`): a point `p` maps to
`o + s (p - o)` with `o = (left + ox*w, top + oy*h)`. Transforms inside a scaled element (like the radar's code
translate) are scaled too.

Arithmetic in bindings is available for layout: `MathOperationConverter` (Multiply 44, Divide 35, Add 21+5,
Subtract 7+1, Power 1; the "+5"/"+1" are written `Operation={Static XAMLMathOperation.Add/Sub...}`), chained with
`MultiConverter` (95 elements, comments stripped: 47 `<MultiConverter`, 48 `<local:MultiConverter`) and
`LinearTransformConverter` (80 elements in 49 files); a ready reciprocal is `H_ReciprocalConverter`
(`Resources/Anthem/Global_Converters.xaml:168-177`, Power -1). The FestivalPass
converter (`A_FestivalPassScene.xaml:6646-6656`) shows a bound `Parameter` (`HorizontalScaleValue`) inside a chain.

---

## 7. Validation against the measured facts

| Fact (project notes / tools) | Formula check | Result |
|---|---|---|
| "1 UI unit = (1600/1080) x 0.66 ~ 0.98 px" | S = 0.66 x 1600/1080 = 0.9778 | consistent |
| HUD "~1636 units tall" at 66 % (`tools/make_hud_layout.py:16`) | Hu = 1080/0.66 = 1636.4 | consistent |
| Minimap root `Margin 7,0,0,7` = ~6 px (now `7,0,0,19` in `mods/VCCC-Minimap/mediapc/UI.zip` `Controls/HUDAnnaControl.xaml` root) | 7 x 0.9778 = 6.8 px | consistent |
| Notification pop-up `0,43` sat 42 px down (M1) | 43 x 0.9778 = 42.0 px | consistent |
| Telemetry at -414/-90 sat ~658 px / ~317 px from right/bottom (M3) | 656 / 313 px with k on pages | consistent; contradicts "pages ignore k" |
| "336-unit band each side" at 3840 x 1600 | true only at k = 1.0; at k = 0.66 it is 1003.6 (sides) and 278.2 (top/bottom) | correction |
| Radar code offset ~ -342..-347 per unit of radar scale | independent of S in units | consistent across 4 notes; Y sign unclear |

### 7.1 Consequences for current project values (predictions, not tested in game)

| Value | Where | Prediction at k = 0.66 | Suggested |
|---|---|---|---|
| Telemetry shift X 427 / Y 205 (3840 x 1600) | `tools/make_telemetry.py:202-203`, `scripts/Mod-Menu.ps1:687` | right gap 671.6 - 427 = 244.6 units (~239 px), bottom gap 320.2 - 205 = 115.2 units (~113 px); the intent was ~17 / ~9 | X 655, Y 311 for a 17 / 9 gap; or stretch the container (section 6, last row; Fact-check notes) |
| Telemetry shift X 90 (16:9) | `scripts/Mod-Menu.ps1:687` | right gap 162.5 - 90 = 72.5 units; bottom as above | X 146, Y 311 |
| Pop-up banner `403,2058` (16:9) | `tools/make_convoy_toast.py:11`, `scripts/Mod-Menu.ps1:690` | top 2058 > Hu 1636.4: below the screen bottom | same `277,1531` as 3840 x 1600 (both screens are 1636.4 units tall and the HUD's map is bottom-left anchored), or bottom-anchor it |

The derivation in `tools/make_convoy_toast.py:4-11` assumes `units = px / (W/3840)`. That equals `px / S` only at
3840 x 1600 with k = 0.66 (0.9778 vs 1.0, a coincidence); at 1920 x 1080 it gives 0.5 instead of 0.66.

---

## 8. Recipe: from a screenshot to an edit

1. **Get W, H and k.** W x H = screenshot size if it is a native capture. k = the "User Interface Scale" setting.
2. **Compute S** = k x min(W/1920, H/1080). Cross-check with one known-size stock element in the same shot (pick one
   that your mods have not resized):

   | Reference | Size in units | Source |
   |---|---|---|
   | Analog speedometer | 288 x 288 | `Controls/HUDSpeedometerControl.xaml:16-17` |
   | Radar panel | 186 x 186 | `Controls/HUDProximityBlindspotControl.xaml:17` |
   | Stock minimap | 300 x 300 | `Controls/HUDAnnaControl.xaml:22-23` |
   | Safe-frame preview corner | 64 x 64 | `A_HUDOptions.xaml:94-97` |
   | Mini leaderboard row | 350 wide | `Controls/HUDMiniLeaderboardControl.xaml:23` |
   | Page title block / content inset | 78 from the box edge | `A_Thickness_ScenePadding`, `Global_Sizes.xaml:88` |
   | Button bar | 72 from box left, 51 from the bottom of its Bottom-aligned 1080 box, i.e. the screen bottom (inferred, 2.3) | `Shared_Bars.xaml:10,644-646` |

   `S = measured px / units`. If it disagrees with the formula by more than ~2 %, trust the measurement and note it.
3. **Decide which unit grid the element lives in.**
   - HUD and stretched pages: origin = screen corner (plus safe frame; 0 at default).
   - Boxed pages: origin = box corner; `box_left_px = (W - 1920 S)/2`, `box_top_px = (H - 1080 S)/2`.
4. **Convert the target to units from the edge you anchor to.**
   - Left/Top anchor: `L = x_px / S - safeL - boxBand`, `T = y_px / S - safeT - boxBand`.
   - Right/Bottom anchor: `R = (W - x_right_px) / S - ...`, `B = (H - y_bottom_px) / S - ...`.
   - Centre anchor: `offset = (x_centre_px - W/2) / S`; write it as `Margin="2*offset,0,0,0"` (a centred element
     moves by half the margin difference).
   Choose the anchor of the nearest screen edge: a bottom anchor is stable across aspect ratios and UI scales for
   things near the bottom (`Hu` depends only on k), a left/right anchor for things near the sides.
5. **Subtract everything between the root and the element:** ancestor margins (sum along the tree), the control's
   own root margin when you set none on the instance (e.g. stock minimap -4,0,0,-11), padding of `ScenePadding`
   borders, and transparent padding inside textures (measure it once).
6. **Account for transforms:** for `RenderTransform` scale `s` about origin `o`, the drawn box is
   `o + s (box - o)`; solve for the margin that puts the drawn box where you want. For a code offset (radar), add
   `s x offset`.
7. **Write the edit** in the element that owns the position (instance attributes in the scene file beat the control's
   root attributes). Prefer one edit per element; keep `RenderTransform` for scale and fine shifts.
8. **Check neighbours** (same gaps, aligned edges), then test one change in game and record the measured px back
   into the notes so S stays verified.

Worked example (HUD, 3840 x 1600, k = 0.66): to put an element's bottom-left corner 10 px from the left edge and
19 px above the bottom: S = 0.9778, `Margin = 10/0.9778, 0, 0, 19/0.9778 = 10.2, 0, 0, 19.4`. Same element on a
1920 x 1080 screen at the same k: S = 0.66, the same margins give 6.7 px and 12.8 px, i.e. the same fraction of the
screen height (1636.4 units tall in both cases).

Worked example (boxed page, telemetry, 3840 x 1600, k = 0.66): a right-aligned element with total right margin `R`
inside the box ends `Bx + R = 1003.6 + R` units from the screen's right edge; a `TranslateTransform X = t` moves it to
`1003.6 + R - t`. With the stock grid (R = 82) plus the mod's -414: 671.6 - t.

---

## 9. Open questions

1. Exact formula of `ScaleValue` for screens narrower than 16:9 (`min()` is inferred) and the range of the UI scale
   option.
2. Meaning of `AutoScaleValue` (used only for the notification layer's watermark/build-info text).
3. Mapping from the safe-frame slider fraction (0..0.69 / 0..0.25) to `SafeFrameMargin` units.
4. Sign and size of the radar's Y code offset (notes say +7, +12 per unit of scale, and -10).
5. Whether `HUD/HUDPriorities.xml` is read at runtime from `mediapc/UI/HUD/` (its header, line 17, says changes need
   a "Build UI Scenes" step).
6. Whether the pause menu's auto-sized root clips at the box or the screen (no measurement).
7. Whether `SafeFrameMargin` (HUD scenes) and `HUDSafeFrameMargin` (options preview) are always equal.

---

## Fact-check notes

Re-checked against `work/stock/UI` (the extracted stock `media/UI.zip`), `media/Stripped/stringtables/EN.zip`
(extracted to `work/knowledge_x/layout_fc/strings`), `media/UI/textures/Anthem.zip`, the mod files and the tools.
Scripts: `work/knowledge_x/layout_fc/roots.py` (control root attributes), `work/knowledge_x/layout_fc/lr.py`
(LayoutRoot element classes, line numbers kept with comments blanked rather than removed).

Confirmed as written (sample): scaler resource `Global_DataSources.xaml:7`; LayoutRoot style lines 65-85 and its
1920/1080 sizes at 55-56/60-63; all ScenePadding thicknesses (88-91, Playlist 9) and the button-bar margin
(`Shared_Bars.xaml:10`); 251 = 234 boxed + 9 stretched + 6 auto + 2 PanelWidth, and every per-style usage count in
2.2; the 9 stretched roots and their lines (except the A_Map description); stock `A_Hud.xaml` is 205 lines with 25
direct children of `AdjustableSafeFrame`; every instance and control-root attribute in the 5.3 table (37 controls);
reference sizes 288/302x24/345x320, 186, 300, 350, 64; radar translate lines (`HUDProximityBlindspotControl.xaml:81`,
`HUDProximityRadarControl.xaml:50-51`); the radar enum mapping (`A_Hud.xaml:51-67`); the modded radar dock (323,0,0,31,
scale 0.864, `make_radar.py:38,45`); safe-frame maxima 0.69/0.25, tick 0.025, SmallChange 0.015, PC-only sliders;
`EN.zip` `MyProfile.str` "User Interface Scale" with `IDS_UIScale`/`IDS_UIScaleDesc` and no HUD-scale string in any of
the 291 tables (the only other "UI Size" string is "Time Splits UI Size"); `HorizontalScaleValue` /
`IsScreenVisiblePastUISizeHorizontal` / `AutoScaleValue` counts and lines; `LayoutTransform` 131 in 39 files; the
`MathOperationConverter` operation counts; `LinearTransformConverter` 80; HUDPriorities region memberships; subtitle
space maker (`Shared_Hud.xaml:272-287`, 0.15 s); Vibration transforms on `PART_LayoutRoot`
(`HUDAnnaControl.xaml:1429,1449-1450`, `HUDSpeedometerControl.xaml:2568,2592-2593`); all of table 4.2, the 3.3
predictions and the 7.1 arithmetic; mod minimap root `7,0,0,19`; mod toast `Left/Top 277,1531`
(`mods/VCCC-Minimap/mediapc/UI/Scenes/Anthem/A_NotificationLayer.xaml:834-837`); `Mod-Menu.ps1:687,690`.

Corrected:

1. `ScaleValue` has 19 uses in 7 files, not 28 (28 is every reference to `PART_UIResolutionScaler`).
2. `Panel.ZIndex`: 114 mentions in 58 files, not 144 in 70 (the old count included the 30 `ZPanel.ZIndex`); value
   counts redone. `ZPanel.*` counts redone with a stated definition.
3. `RenderTransform` "1,629 uses" included `RenderTransformOrigin`; split out.
4. `MultiConverter`: 95 elements, not 86.
5. `AdjustableSafeFrame`: 8 scenes, not 6 (added `A_RouteBlueprintHud.xaml:83`,
   `A_RouteBlueprintCheckpointEditor.xaml:43`); opening-tag lines fixed.
6. HUDPriorities: 167 real `status` entries (170 counted the 3 examples in the header comment).
7. `A_PauseMenu.xaml` root is at line 405, not 404; FestivalPass comment lines are 6641-6642; horizontal safe-frame
   slider style is lines 118-135; preview corners 271-297; `H_ReciprocalConverter` ends at 177.
8. `A_Map.xaml:846` is the map pin's template root, not "map floating panels".
9. Activation status sits in three regions, not only `LeftCenter*`.
10. 7.1 pointed at a non-existent section 8.1.
11. Softened to (inferred): "pages honour k" and "negative margins pass the box" rest on the M3 fit, which assumes the
    note converted px at 1.4815; the in-game confirmation of radar-over-map z order is not explicit in the note.
12. Top bar and button hints are not fully "in the box": both keep the 1920 width but are Top / Bottom aligned
    (`Shared_Bars.xaml:644-646,700-706`), so vertically they follow the screen edges (inferred); 2.1, 2.3 and the
    recipe table updated.

Gaps filled: 75 further elements with LayoutRoot-derived styles under other names; the two `A_Style_Page_Generic`
definitions (one fixes 1920 x 1080); the unused Playlist padding style; the two PanelWidth roots; a second, rougher
toast measurement (M1b); `HUDSafeFrameMargin` vs `SafeFrameMargin`; `Corner.swatchbin` size and shape; the PhotoMode
watermark's bound max size; the formula being fitted at one resolution and one k.

Opportunities checked:

| Idea | Verdict |
|---|---|
| Stretch a separate telemetry container | Feasible in pattern (9 stock stretched roots, e.g. `A_NotificationLayer.xaml:828`). Correction: the table has no opacity binding today; it inherits `GeneralPanel`'s animated opacity as a child (`A_Telemetry.xaml:1415-1417` in the mod), so a sibling needs a new `Opacity="{Binding Opacity, ElementName=GeneralPanel}"`. The page root sets `DataContext="{Binding TelemData}"` on `PART_LayoutRoot` (stock line 1266), so a sibling must sit inside that Grid to keep its bindings. An earlier cluster outside `GeneralPanel` showed only the steering in game (project notes, later traced to FZTextBlock). Confidence medium, not high. |
| Toast at 277,1531 on every 16:9-or-wider screen | Arithmetic holds under the model (Hu = 1636.4 at k = 0.66; 2058 > 1636.4). Prediction, not seen in game. |
| Interim telemetry shifts X 655 / Y 311 (21:9), X 146 / Y 311 (16:9) | Arithmetic re-done and correct; model-derived (inferred). |
| Binding maths on `HorizontalScaleValue` | Algebra correct if `HorizontalScaleValue = 1920 S / W` (inferred from one stock formula). Only `ScaleValue`, `HorizontalScaleValue`, `IsScreenVisiblePastUISizeHorizontal` and `AutoScaleValue` are referenced in XAML; whether a vertical property exists in code is (unverified). |
| Calibration overlay | Sound; plain FZMaterial rectangles only. |
| Safe-frame preview corners for zero-mod calibration | Sound: 64-unit corners, L mark spans the texture (inferred decode). Sliders are PC-only (`A_HUDOptions.xaml:218-227`). |
| Counter-translate the radar's code offset | `LocationX/Y` is per item inside each ItemsControl's template; a parent outside the item has no access to the panel item's data, so the counter-shift would have to go into both item templates. Confidence low is right. |
| Split moved statuses in HUDPriorities | Region facts confirmed. Loose-file loading unverified; header line 17 points to a build step. |
