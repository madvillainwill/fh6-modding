# Our build: inventory of the project's current HUD (navi screen, map files, HUD layout)

What the project's own HUD files contain today, element by element, so an edit to the minimap ("navi screen") or the
HUD layout can start from this page instead of from the 436 KB `HUDAnnaControl.xaml`. Everything below was read from
the working copy of the repository on 2026-11-21 and diffed against the stock UI archive (`media/UI.zip`, extracted to
`work/stock/UI`; all 455 entries of the extract were checked byte for byte against `<game>/media/UI.zip` first, 0
mismatches). Line numbers are 1-based and refer to:

- **ours**: `Controls/HUDAnnaControl.xaml` inside `mods/VCCC-Minimap/mediapc/UI.zip` (the zip entry, not a loose file);
- **stock**: `work/stock/UI/Controls/HUDAnnaControl.xaml`;
- **A_Hud**: `mods/VCCC-DarkMode/mediapc/UI/Scenes/Anthem/A_Hud.xaml` (loose);
- other files by their path.

"(inferred)" marks anything not proven by a file or an in-game observation. Counts come from
`scripts/ourbuild_inventory.py` (section 9); nothing was sampled.

---

## 0. Which build this is

| Item | Value | Source |
|---|---|---|
| Installer version | `4.8` | repo `VERSION` |
| Version tag on the map | `v4.8 (build 362)` (`x:Name="VCCC_BrandText"`) | ours L5334 |
| Boot screen title | `ViBELiNK v4.8` | ours L4803 |
| Last commit that changed the zip | `fb2992d` "v4.8: Arrows setting for the minimap (Standard / Snake)" | `git log -- mods/VCCC-Minimap/mediapc/UI.zip` |
| Working copy vs that commit | 2 entries differ, both installer picks baked for one PC (below) | diff of `git show HEAD:...UI.zip` vs the working file |

The installer bakes some settings into the mod files right before install. The working copy described here carries
these picks:

| Setting (tool) | Picked value | What it changes | Committed default |
|---|---|---|---|
| Minimap angle (`tools/set_minimap_angle.py`) | 50 degrees + faint map art ("Google") | ours L2953-2954 `A_Double_MiniMap_Min/MaxElevation` 50; `MapProfiles/MapProfileBrioHud.xml` L106 tile alpha 90 | 75 degrees, tile alpha 255 |
| Road width (`tools/set_minimap_roads.py --show`) | Stock | `MapIncludeHudRoads.xml` line sizes (stock 11.5 / 16 m) | Stock |
| Arrows (`tools/set_minimap_arrows.py --show`) | Standard | `MapIncludeHudVehicles.xml` scale steps + `ForteMapIconSheet.swatchbin` | Standard |
| FX (`tools/set_fx.py`) | Spark pack, intensity 100 | ours L20-23: `VCCC_FX_Intensity` 1, `VCCC_FX_Spark` 1, `VCCC_FX_Signal` 0, `VCCC_FX_Glint` 0 | same |
| Event score (`tools/set_event_score.py`) | top-left | A_Hud L99-105 and L200-202 in 4 theme folders (section 6.3) | game spot (bottom centre) |

`tools/set_brand.py` refuses to stamp a zip that carries a per-PC angle, road or arrow pick, so the committed zip is
always 75 degrees / Stock / Standard (`tools/set_brand.py` docstring).

The other 7 `VCCC-Minimap-*` folders (CarSprite, Classic, Hidden, NaviLink, NorthUp, Silver, Yesterday) are all
`"retired": true` in their `mod.json`, and each ships a `UI.zip` whose `HUDAnnaControl.xaml` differs from this one
(9 or 19 entries differ per zip). Only `VCCC-Minimap` is live.

---

## 1. Files in the build

### 1.1 VCCC-Minimap (65 files)

| Path in the mod | Count | Role |
|---|---|---|
| `mediapc/UI.zip` | 1 (455 entries, 22 differ from stock) | whole replacement of `media/UI.zip` (a same-named archive in `mediapc` replaces the whole stock archive) |
| `mediapc/UI/Scenes/Anthem/A_NotificationLayer.xaml` | 1 | loose: pop-up banner position (6.5) |
| `mediapc/UI/Textures/Anthem/HUD/...` | 29 | HUD textures (ANNA set) |
| `mediapc/UI/Textures/HiRes/Anthem/...` | 30 | hi-res copies |
| `mediapc/UI/Textures/HiRes/data_bound/...`, `mediapc/UI/Textures/data_bound/Horizon_Map/...` | 1 + 1 | arrow atlas `ForteMapIconSheet.swatchbin` (low and high resolution) |
| `mod.json`, `README.md` | 2 | not deployed |

### 1.2 The 22 zip entries that differ from stock

| Entry | Stock bytes -> ours | Change | Section |
|---|---|---|---|
| `Controls/HUDAnnaControl.xaml` | 134,732 -> 435,929 | the navi screen | 2-4 |
| `Controls/HUDInfoFeedControl.xaml` | 9,514 -> 9,514 | root `Margin` 0,0,0,312 -> 0,0,0,600 (L12) | 6.4 |
| `Controls/HUDRadioControl.xaml` | 26,687 -> 26,687 | root `Margin` 0,0,0,351 -> 0,0,0,639 (L13) | 6.4 |
| `Scenes/Anthem/A_Hud.xaml` | 13,293 -> 13,293 | `HUDStatusActivation` margin 25,0,0,452 -> 25,0,0,740 (L86); shadowed by every theme's loose `A_Hud.xaml` | 6 |
| `Resources/Anthem/Global_Colors.xaml` | 19,577 -> 19,546 | L321-323: `A_Color_Anna_Activated` #FFB277ED, `A_Color_QuickChat_Activated` #FF9D6BFF, `A_Color_QuickChat_Dynamic` #FFFFFFFF (were aliases of LightBlue / Green / Pink) | 1.3 |
| `Resources/Anthem/Global_Controls.xaml` | 135,316 -> 135,356 | one added `Width="10"` (L1386) | 1.3 |
| `Resources/Anthem/Shared_FeaturedLiveTile.xaml` | 27,173 -> 29,270 | added `DataTemplate` for `FeaturedLayerGroupLiveTileItem` (L243-277) | not HUD |
| `Resources/Anthem/Shared_LoadingScreens.xaml` | 35,657 -> 36,951 | loading spinner 100 -> 300 units with a radial `OpacityMask`, a hidden (`Opacity="0"`) black glow border, margin 30,48 -> 10,10 (L340-374) | not HUD |
| `Resources/Anthem/Shared_RewardPreview.xaml` | 60,543 -> 60,487 | two reward thumbnails point at `game:/Media/Stripped/RC0/Thumbnail_1215_Big.png` (L324, L334) | not HUD |
| `Scenes/Anthem/A_LiveryVinylSelect.xaml` | 21,022 -> 21,105 | adds `ItemsSource="{Binding VinylItems}"` (L309) | not HUD |
| `Scenes/Anthem/A_Splash.xaml` | 22,323 -> 22,300 | start-screen video taken out of the scene box, `Stretch="UniformToFill"` (L219-220) | not HUD |
| `Scenes/Anthem/Loading.xaml` | 34,118 -> 34,069 | loading video full window, spinner moved out of the scene box (L379-432) | not HUD |
| 10 map profile files | | see section 5 | 5 |

### 1.3 Zip entries that a theme's loose files shadow

Every `VCCC-DarkMode*` theme ships loose files at `mediapc/UI/<entry>`; a loose file wins over the zip entry. Four of
the 22 entries above are shadowed by every theme folder (all 13), a fifth by 11 of them:

| Entry | Shipped loose by | Effect of the loose copy |
|---|---|---|
| `Scenes/Anthem/A_Hud.xaml` | all 13 themes | the whole HUD layout comes from the theme (section 6); the zip's activation margin 740 is not used |
| `Resources/Anthem/Global_Colors.xaml` | all 13 themes | DarkMode's copy (`mods/VCCC-DarkMode/mediapc/UI/Resources/Anthem/Global_Colors.xaml` L319-321) keeps `A_Color_Anna_Activated` as the stock LightBlue alias; the two QuickChat colours match the zip |
| `Resources/Anthem/Global_Controls.xaml` | all 13 themes | theme copy wins |
| `Controls/HUDInfoFeedControl.xaml` | all 13 themes | DarkMode's copy is byte-identical to the zip entry (root margin 600) |
| `Resources/Anthem/Shared_FeaturedLiveTile.xaml` | Silver, GlassArt, GlassArt-Chase and the retired Dim, Glass, Glass-Light, Neon, Tint, Tint60, Tint75, Tint85 (not the base `VCCC-DarkMode`, not Mono) | theme copy wins (not HUD) |

Other mods shadow three more of the 22 entries (not HUD): `Resources/Anthem/Shared_LoadingScreens.xaml`
(`VCCC-LoadingLogo`, `VCCC-LoadingLogo-Silver`), `Scenes/Anthem/A_Splash.xaml` (`VCCC-StartScreenVideo`,
`VCCC-StartScreenVideo-NowPlaying`) and `Scenes/Anthem/Loading.xaml` (`VCCC-LoadingScreens`); the retired `VCCC-MapHD`
ships a loose `MapProfiles/MapProfileBrioHud.xml`. So the zip's loading-spinner, start-screen and loading-video edits
apply only when those mods are not installed (a scan of every `mods/*/mediapc/UI` folder for the 22 entry paths).

`HUDRadioControl.xaml` is not shipped loose by any mod, so the zip's root margin 0,0,0,639 applies whenever
VCCC-Minimap is installed (6.4).

---

## 2. HUDAnnaControl.xaml at a glance

| | Stock | Ours |
|---|---|---|
| Size | 134,732 bytes, 1,805 lines | 435,929 bytes, 5,423 lines |
| `UserControl.Resources` | L17-1427 | L17-4502 |
| Layout tree (`PART_LayoutRoot`) | L1429-1804 | L4504-5422 |
| Keyed resources | 173 | 286 (113 added, 41 changed, 0 removed) |
| Named elements (`x:Name`) | 34 | 84 (all 34 stock names kept; +11 elements, +39 named storyboards) |
| Unkeyed resources, merged dictionaries | 0, 0 | 0, 0 |
| Comments (`<!--`) | 7 | 159 |
| Unreferenced keys | 22 | 47 (section 4.4) |

Where the bytes go: the ten-segment idle-screen styles (L211-1010) take 68.8 KB because each one carries the whole
19.5-minute keyframe schedule; the 18 spark, 3 ping, 6 tick and 1 glint styles (L3368-4500) take 80.7 KB; the idle
screen's scanlines are 110 one-unit `FZMaterial`s written out (L4831-4940).

Root: `UserControl` L1-15, `HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="7,0,0,19"` (stock
`-4,0,0,-11`). A_Hud L115 sets no margin on the instance, so the root margin is the effective one.
`PART_LayoutRoot` keeps the stock Vibration `RenderTransform` (ours L4522-4527: Rotate `Vibration.OffsetAngle`,
Translate `Vibration.OffsetX/Y`), so the block still shakes with the game's vibration (inferred from the binding; the
speedometer's copy was removed by VCCC-Speedo, see 6.6).

### 2.1 Three inputs from A_Hud

The navi screen reacts to three attached values that the theme's A_Hud sets on the control instance (A_Hud L115):

| Value | Bound to | Used for |
|---|---|---|
| `local:BindingProxy.A` | `DataContext.SpeedLessOrEqualOne` of the speedometer (`ElementName=VCCC_Speedo`, A_Hud L122) | True = standing still: idle screen, trail, boot hide (4.2) |
| `local:BindingProxy.B` | `DataContext.RPMGaugeNumbers` of the speedometer | car change: every boot / hold style replays on `Binding.TargetUpdated` |
| `local:BindingProxy.C` | `DataContext.GaugeRedlineAmount` of the speedometer | same as B |

Styles read them with `RelativeSource AncestorType=local:HUDAnnaControl` (for example ours L214, L1013-1014). The zip's
own `A_Hud.xaml` does not set them (it differs from stock only at L86), so without a theme installed: the idle screen
and the trail never run (their triggers need A = True / False and A stays unset), and the boot sequence plays only on
`FrameworkElement.Loaded` (inferred from the trigger conditions; not tested).

---

## 3. Layout tree (ours), with placement

Units are HUD units (section 7 converts to pixels). "Map-local" = offset from the map's top-left corner. Line numbers
are the element's start line in ours.

### 3.1 Skeleton

```
UserControl                     L1     Left/Bottom, Margin 7,0,0,19
 Grid PART_LayoutRoot           L4504  Vibration RenderTransform L4522
  Grid (outer)                  L4529  Left/Bottom, 2 rows (Auto, Auto)
   Row 0: Grid VCCC_History     L4535  chat cards, above the map
   Row 1: Grid (inner)          L4574  2 columns (Auto, Auto) x 2 rows (Auto, Auto); row 0 is empty
     Col 0 Row 1: Grid Minimap  L4584  460 x 660, the map and everything drawn over it
     Col 0 Row 1 overlays (siblings of Minimap, same cell, drawn after it):
       region strip L4985, RegionEnteredText L4991, trail L5002, VCCC_Status L5009, VCCC_Comms L5080,
       BottomButtons L5114, VCCC_Options L5237, DestinationContainer L5300, VCCC_Label L5314
     Col 1 Row 1: Grid Messages L5410  460 x 660, Margin 30,0,0,0, now empty
  AudioEvent AnnaWake / AnnaSleep L5420-5421 (stock)
```

Stock had the region text in inner row 0, the destination chip inside `Minimap`, the LINK/ANNA buttons in a
`Decorator` below the inner grid (outer level), and the options list plus chat history inside `Messages` (column 1,
right of the map). Ours keeps `Messages` (stock name, so code that looks it up still finds it, inferred) but moves its
children into the map column. `Messages` still takes 490 units of width to the right of the map; the block is
left-anchored, so this does not move anything (inferred: an empty Grid draws nothing).

### 3.2 Inside `Minimap` (L4584-4982, 460 x 660)

`A_Double_Map_Width` 460 (L31, stock 300) and `A_Double_Map_Height` 660 (L32, stock 300). The stock
`Visibility="{Binding IsMapVisible ...}"` on `Minimap` is gone (stock L1590), so the map grid is always laid out;
`IsMapVisible` now only starts `A_Storyboard_Minimap_OpenBounce` (L4592-4600; storyboard L1946-1957: scale 0 -> 1.06
at 0.35 s -> 1.0 at 0.5 s, about the centre, `RenderTransformOrigin 0.5,0.5` L4588). Children in draw order
(`ZPanel.ZIndex` where set):

| Line | Element | Placement | Look | Driven by |
|---|---|---|---|---|
| 4603-4612 | map backing | fills | `VCCC_Preset_Square` `#D8050508` + stock `MiniMapBackgroundContainer` with `MiniMapOutline` (stock cutout materials removed) | outline colour animates via the outline style (4.3) |
| 4615-4624 | stock glow copy | fills | `Opacity="0"` (L4615) | - |
| 4627 | map frame | Margin -2 | `VCCC_Preset_MapFrame` (stroke 2) `#FF000000` | - |
| 4631-4660 | `VCCC_Flash` (Z 5) | fills | `#47E8EBEF` fill + `#FFE8EBEF` frame, Opacity 0 | `VCCC_Storyboard_Flash` (0.8 s) on `IsAnnaVisible`, `IsQuickChatVisible`, `IsEnteredNewRegion`, `CanShowDestination` turning True (L4635-4655) |
| 4663-4701 | `VCCC_Chase` (Z 6) | Margin -6 | pink stroke `VCCC_Preset_StrokeSquare2` `#FFFF2BD6` Margin 5 with `VCCC_Effect_PinkGlow`; four 6-unit clipped edges, each with a 110-unit white comet (5 bars, alphas 80/99/E6/FF) | `Visibility` = `IsAnnaVisible` (L4664); comets loop 2.4 s from `Loaded` (`VCCC_Style_ChaseTop/Right/Bottom/Left`) |
| 4706-4720 | `AutoDriveContainer` (Z 1, stock) | stock style | stock | stock |
| 4722-4778 | map views (stock) | fills | `MiniMapView` + `PART_MapCustomRenderElement` (profile `hud`), `MiniMapAnchoredItemsView` + `PART_MapCustomRenderElementAnchoredItems`; all attributes as stock | camera keys (4.3) |
| 4780-4789 | corner brackets (Z 4) | Margin -2 | eight white `FZMaterial`s, 18 x 2 and 2 x 18, one L per corner | - |
| 4792-4796 | ROUTE SET chip (Z 6) | Center/Bottom, Margin 0,0,0,44 | `#EB050508` box (pad 10,6), 3-unit pink stripe, `ROUTE SET` Horizon_A CapHeight 11 | `VCCC_Style_RouteSet`: on `CanShowDestination` True, shown 0-2.0 s, fades by 2.5 s |
| 4798-4825 | boot screen (Z 8) | fills | `VCCC_Style_BootHide` wrapper > `VCCC_Boot` (`VCCC_Style_BootScreen`): `#8C050508` glass; text stack (`VCCC_Style_BootText`): `ViBELiNK v4.8` CapHeight 22, 220 x 3 progress bar (`VCCC_Style_BootBar`), `ACQUIRING SIGNAL` (`VCCC_Style_BootSearching`) / `SIGNAL FOUND` pink (`VCCC_Style_BootFound`); club card (`VCCC_Style_BootClub`): `#B3050508`, `VIBECHECK` / `CAR` / `CLUB` CapHeight 34 skewed -10 degrees (L4818), 3-unit underline | 4.1 |
| 4828-4960 | idle screen (Z 8) | fills | `VCCC_Style_RecalHold` wrapper > `VCCC_Recal` (`VCCC_Style_Recal`): `#C0050508`, 110 scanlines (1 unit, every 6 units, `#1AFFFFFF`), `SIGNAL RECALIBRATING` CapHeight 12 + block cursor (`VCCC_Style_RecalCursor`), ten 14 x 6 segments (`VCCC_Style_RecalSeg0-9`), `STAND BY` CapHeight 8 | 4.2 |
| 4963-4979 | north marker ring (Z 7) | Left/Bottom, 160.7 x 160.7, Margin 21,0,0,21 | 16 x 16 grid translated by `MiniMapView.NorthAngle` through `VCCC_AnglePositionConverter_RingX/Y` (`ResultScale` -88.35, L1912-1913); `N` Horizon_A CapHeight 14: eight black copies offset for an outline (L4970-4977) + one `#FFC9A6FF` copy (L4978) | map heading (code) |

The stock north indicator (`NorthIndicator.png` with `A_AnglePositionConverter_NorthX/Y`, stock L1701-1707) is gone;
both converters are still defined (ours L1911, L1914, with changed scales) but unreferenced. The ring sits on the
radar compass from A_Hud (section 7: ring box 28-188.7 vs radar ring 27.5-188.2 units).

### 3.3 Overlays in the map cell (inner grid column 0, row 1)

| Line | Element | Margin / size / alignment | Transform | Z | Look | Driven by |
|---|---|---|---|---|---|---|
| 4985 | region strip | Top, Height 58, Margin 218,34,6,0 | - | - | `#EB050508`, pink 3-unit stripe, `NOW ENTERING` pink CapHeight 8 at top 8 | `VCCC_Style_RegionStrip`: on `IsEnteredNewRegion`, plays `VCCC_Storyboard_RegionStrip` (L1302-1309), a copy of the stock region timing keys `A_KeyTime_Regi(o)nEntered_*` |
| 4991 | `RegionEnteredText` (stock, moved) | Top, Margin 218,62,6,0; was inner row 0 | - | - | stock style, `MaxWidth` 300 -> 180 (L2927-2944) | `IsMapVisible` visibility (stock) |
| 5002 | trail | Center/Top, Margin 0,515,0,0 | - | - | 4 `#FFA66BFF` bars 22 high, widths 5/4/3/2, opacities 0.55/0.36/0.2/0.09 | `VCCC_Style_Trail`: fades in 0.4-0.9 s when A turns False (moving), stopped (back to 0) when A turns True |
| 5009 | `VCCC_Status` (GPS chip) | Left/Top, 190 x 13, Margin 14,37 | - | - | box `#E6050508` + `StrokeSquare2` `#59FFFFFF` at Margin -7,-5; blinking 6 x 6 dot (`VCCC_Style_Blink`, 1.4 s), `GPS SIGNAL FOUND` CapHeight 9, satellite icon (6 `VCCC_Preset_SatViolet` parts, rotated -30, right 38-unit zone) | three copies: normal (`RecalHold` > `SigOnline`, L5012), during the 13.2 s hold (`RecalHoldInv`, L5035), offline (`RecalHold` > `SigOffline`: red `OFFLINE` + `VCCC_Preset_SatRed`, L5056) |
| 5080 | `VCCC_Comms` (COMMS chip) | Left/Top, 190 x 13, Margin 14,62 | - | - | same box; blink dot + `COMMS: ACTIVE`; right: four bars 3 wide (4/6/8/11 high) + `5G` | bars 3-4 dip to opacity 0.15 on a 13 s loop from `Loaded` (`VCCC_Style_BarComms4` L3015: 2.2-2.7 s and 9.6-10.3 s; `VCCC_Style_BarComms3` L3033: 9.6-10.3 s only); bars+5G in two copies (`RecalHold`>`SigOnline` L5087, `RecalHoldInv` L5100) |
| 5114 | `BottomButtons` (stock, moved: LINK row) | Left/Top, Width 728, Margin 7,82 | `LayoutTransform` Scale 0.6216 (L5115) | 11 | Grid 728 wide, columns 328 / * (L5117-5119); col 0 = `ChatButton` (text `InGame.IDS_CHAT`, L2194; reads LINK in game per the comment at L5118), col 1 = `AnnaButton` Margin 4,0,0,0 (text `InGame.IDS_ANNA`, L2218); backgrounds `#E6050508` (L5122, L5145), extra stroke `VCCC_Preset_StrokeLink` (3.22) `#59FFFFFF` (L5139, L5180) | `VCCC_Style_BottomButtons`: on `HasPage` True, `VCCC_Storyboard_Buttons_Out` (fade by 0.08 s, drop 14 by 0.18 s); on exit `..._In` (from 0.22 s to 0.5 s) |
| 5237 | `VCCC_Options` (LINK/CHAT option list) | Left/Top, 347 x 216, Margin 7,107 | Render Scale 0.7, origin 0,0 | 12 | stock `QuickChatOptions` list (moved from `Messages`), panel `Width` 347 top-pinned (L5239); rows `VCCC_Preset_LinkGrad` `#E6050508`, selected `VCCC_Preset_LinkGradSel` `#F24E545C` (L2326-2327); row outline `StrokeSquare2` `#59FFFFFF`; `ItemHost` wrapped in a Grid with a black `StrokeSquare2` frame (L5262-5265) | stock option-list behaviour; per-row slide removed (comment L5287): the list fades in as one |
| 5300 | `DestinationContainer` (stock, moved: distance chip) | style: Left/Top, Margin 14,112, MinHeight 14 (L2256-2282) | - | 10 | `VCCC_DistanceChip` (L5301): same glass box as the chips; 14 x 14 destination icon + distance text (CapHeight 12, Horizon_A, tracking 0.18, L2284-2293) | stock fade-in/out storyboards on `DestinationDistance` + `CanShowDestination` |
| 5314 | `VCCC_Label` (tag) | Left/Top, Margin 14,10 | StackPanel `SkewTransform AngleX -12` (L5323); version tag skewed back +12 (L5332) | - | `ViBELiNK` CapHeight 14 in three layers (`#59A3AAB3` with `VCCC_Style_Glitch1`, `#8CFFFFFF` with `VCCC_Style_Glitch2`, white), 2-unit underline (L5329); version text `VCCC_BrandText` CapHeight 8 `#B3FFFFFF` + 4 x 8 blinking cursor | glitch layers jump on X on a 5.6 s loop |
| 5340-5407 | FX strip (child of `VCCC_Label`) | Left/Bottom, 190 x 20 | - | - | `Opacity` = `VCCC_FX_Intensity`; sparks: 30-high clipped strip (L5342) with 18 rising embers (`VCCC_Style_Spark1-18`, 1.5-3.5 x 6.6-10, white / `#FF8AEA` / `#C9A6FF`, loops 1.89-4.35 s) under `VCCC_FX_Spark`; tag chase: four clipped edges with 40-unit comets (`VCCC_Style_TagChase*`, 4 s) under `VCCC_FX_Spark`; 3 ping rings + 6 ticks under `VCCC_FX_Signal`; one glint under `VCCC_FX_Glint` | FX pick (section 0); Signal and Glint are 0 in this build, so hidden |

### 3.4 Above the map: `VCCC_History` (L4535-4570)

Outer row 0, `Width` 440, Left/Bottom, `Margin -2,0,0,6`, Z 6, Render Scale 1 (origin 0,1), not hit-testable. Holds
the stock `HistoryItems` panel (moved from `Messages`) without its stock `Visibility="{Binding IsQuickChatVisible}"`,
so live messages show whether or not the chat menu is open (comment L4538). List height from
`A_Converter_TotalMaxHistoryItemHeight`, capped at `MaxHeight="112"` (L4547) = 4 cards of
`PART_A_Double_HistoryItem_Height` 28 (L1469); the stock bottom spacer is removed (comment L4569). Card template
`A_DataTemplate_HistoryItem` (L2710-2759): `#EB050508` box widened 20 units past the text, 3-unit `#FF8A2BE2` stripe,
sender name `VCCC_Style_ChatName` (L2702-2709: `#FF8A2BE2`, white when `UserProfile.IsLocalPlayer`), message white
(L2687-2699).

---

## 4. Behaviour (timelines and triggers)

### 4.1 Boot sequence

Every boot style starts on `FrameworkElement.Loaded` (a fresh HUD load) and again on `Binding.TargetUpdated` of
BindingProxy B / C (car change). Times from the start:

| Time (s) | What | Style (line) |
|---|---|---|
| 0 | boot screen at full opacity; text stack visible | `VCCC_Style_BootScreen` (L1155), `VCCC_Style_BootText` (L1068) |
| 0.40 | `ACQUIRING SIGNAL` on; progress bar starts | `BootSearching` (L1184), `BootBar` (L1262) |
| 0.90 / 1.30 / 1.80 | bar at 45 % / 62 % / 100 % | `BootBar` |
| 1.80 | `ACQUIRING SIGNAL` off (1.81), `SIGNAL FOUND` on | `BootFound` (L1215) |
| 2.40-2.60 | text stack fades out | `BootText` |
| 2.70-2.96 | club card on with a flicker (1, 0.3, 1, 0.6, 1) | `BootClub` (L1011) |
| 4.60-5.15 | whole boot screen fades out | `BootScreen` |
| 13.20-13.21 | hold ends: `RecalHold` content (idle screen, normal and offline chip pieces) switches on, `RecalHoldInv` copies switch off | `VCCC_Style_RecalHold` (L1097), `RecalHoldInv` (L1126) |

`VCCC_Style_BootHide` (L1047-1066) wraps the boot screen: when A turns False (car moving) it holds 0.10 s, then fades
the boot screen to 0 by 0.25 s; it stops when A turns True again. The three `VCCC_Style_Chip*` styles (L95-209) are a
leftover boot animation for chips that no longer exist (0 references).

### 4.2 Idle screen ("SIGNAL RECALIBRATING") and offline chip

`VCCC_Style_Recal` (L211-326) runs while A is True (standing still) as a `RepeatBehavior="Forever"` storyboard with a
period of 1,171 s (0:19:31); leaving the state stops it (`StopStoryboard`). Sixteen screens per period start at 45,
117, 181, 269, 330, 409, 476, 561, 631, 693, 783, 849, 930, 1004, 1064 and 1141 s after stopping; each is on for about
3 s (on, a 0.07 s dip to 0.35, on until +2.70, 0.4 at +2.85, off at +2.99). The cursor and the ten segments
(`RecalCursor`, `RecalSeg0-9`) run the same schedule with their own inner keys. `VCCC_Style_SigOnline` (L3053) hides
the online chip pieces for exactly those windows and `VCCC_Style_SigOffline` (L3106) shows the red OFFLINE pieces
(verified: same 16 start times, `scripts/ourbuild_inventory.py`). All of it sits inside `RecalHold`, so nothing shows
in the first 13.2 s after a boot.

### 4.3 Camera and map-view keys (ours L2947-2957)

| Key | Stock | Ours | Effect |
|---|---|---|---|
| `A_Double_MiniMap_MinSpeed` / `MaxSpeed` | 2.0 / 50.0 | 999 / 1000 | speed zoom never reached |
| `A_Double_MiniMap_MinDistance` / `MaxDistance` | 500 / 700 | 170 / 170 | fixed close zoom |
| `A_Double_MiniMap_MinFOV` / `MaxFOV` | 55.0 / 55.0 | 55 / 55 | same value (text differs) |
| `A_Double_MiniMap_MinElevation` / `MaxElevation` | 60.0 / 60.0 | 50 / 50 in this working copy (installer pick; committed 75) | camera tilt |
| `A_Double_MiniMap_PositionInViewportY` | -0.3 | -0.5 | car further down the map (inferred from the name) |
| `A_Double_MiniMap_MaxiumProjectionSize` | 2400 | 242 | zoom-out cap = the standing view |

Map outline (`A_Style_FZMaterial_MiniMapOutline`, L1968-1995) gains three triggers that colour the outline with
`A_Color_Neon_Purple` `#FFB277ED` (L1551): `IsEnteredNewRegion` (white -> purple -> white over 1 s), `IsAutoDrive` and
`CanShowDestination` (0.4 / 0.5 s to purple and back), storyboards L1916-1944.

### 4.4 Resources: what was added, changed and left unused

**Added keys (113).** By family, with lines in ours:

| Family | Keys | Lines | Purpose |
|---|---|---|---|
| FX switches | `VCCC_FX_Intensity`, `_Spark`, `_Signal`, `_Glint` (Double) | 20-23 | opacities set by the installer's FX pick |
| Presets | `VCCC_Preset_PingRing`, `_Square` (27 refs), `_GlassSquare`, `_StrokeLink` (3.22), `_StrokeSquare2` (2), `_StrokeSquare3` (1), `_MapFrame` (2), `_Dot`, `_Ember`, `_GlowStroke2/5/9/14`, `_LinkGrad`, `_LinkGradSel`, `_SatViolet`, `_SatRed` | 24-74, 2326-2327, 3050-3051 | square (corner radius 0) panels and strokes, based on the stock flat / glass presets; exceptions: `PingRing` radius 9 (L26), `Dot` radius 2 (L55) |
| Effects | `VCCC_Effect_TextEdge` (DropShadow depth 0, blur 3, black; 20 refs), `VCCC_Effect_PinkGlow` (blur 10, `#FF2BD6`) | 75-76 | text edge, chase glow |
| Blink | `VCCC_Style_Blink` | 78-92 | 1.4 s opacity loop for dots and the cursor |
| Boot | `VCCC_Style_BootClub`, `BootHide`, `BootText`, `BootScreen`, `BootSearching`, `BootFound`, `BootBar`; dead: `ChipFirmware`, `ChipBluetooth`, `ChipGps` | 95-209, 1011-1299 | 4.1 |
| Idle / hold / signal | `VCCC_Style_Recal`, `RecalCursor`, `RecalSeg0-9`, `RecalHold`, `RecalHoldInv`, `SigOnline`, `SigOffline`; dead: `SigDrop` | 211-1010, 1097-1154, 3053-3210 | 4.2 |
| Route / region / flash | `VCCC_Style_RouteSet`, `VCCC_Storyboard_RegionStrip`, `VCCC_Style_RegionStrip`, `VCCC_Storyboard_Flash` | 1244-1326 | 3.2, 3.3 |
| Chase | `VCCC_Style_ChaseTop/Right/Bottom/Left` | 1329-1415 | map frame comets while ForzaLink is open |
| Tag | `VCCC_Style_Glitch1/2`, `TagChaseTop/Right/Bottom/Left`; dead: `LabelPulse` | 1417-1465, 3252-3367 | tag animation |
| Compass N | `VCCC_AnglePositionConverter_RingX/Y` | 1912-1913 | N on the ring |
| Outline storyboards | `A_Color_Neon_Purple`, `A_Storyboard_MiniMapOutline_RegionPulse`, `_AutoDriveGlow_On/Off`, `_DestinationGlow_On/Off`, `A_Storyboard_Minimap_OpenBounce`; dead: `A_Storyboard_QuickChatItem_EntranceSlide` | 1551, 1916-1957, 1959 | 4.3, 3.2 |
| Chat | `VCCC_Style_ChatName` | 2702-2709 | 3.4 |
| Buttons | `VCCC_Storyboard_Buttons_Out/In`, `VCCC_Style_BottomButtons` | 2960-2979, 3233-3249 | LINK row out/in with the menu page |
| Bars | `VCCC_Style_BarComms3/4`; dead: `BarGps3/4` | 2981-3048 | COMMS bar dips |
| Trail | `VCCC_Style_Trail` | 3212-3232 | 3.3 |
| FX packs | `VCCC_Style_Spark1-18`, `Ping1-3`, `Tick1-6`, `Glint` | 3368-4500 | 3.3 |

**Changed stock keys (41).** Values and the first lines that differ:

| Key | Stock -> ours | What changed |
|---|---|---|
| `A_Double_Map_Width` / `_Height` | L22-23 -> L31-32 | 300 / 300 -> 460 / 660 |
| `PART_A_Double_History_BottomOffset` | L28 -> L1471 | 14 -> 46 (now unreferenced) |
| `A_AnglePositionConverter_NorthX` / `NorthY` | L467-468 -> L1911, 1914 | `ResultScale` -125 / -92 -> -212 / -312 (both unreferenced) |
| `A_Style_FZMaterial_MiniMapOutline` | L470 -> L1968 | three colour triggers (4.3) |
| `A_Style_FZMaterial_MiniMapDestinationCutout` | L476 -> L1997 | `Visibility Collapsed` (style now unreferenced) |
| `A_Style_FrameworkElement_StatusContainer_QuickChat` | L544 -> L2066 | `MinWidth` 34 |
| `A_Style_StackPanel_BottomButtons` | L559 -> L2082 | Left instead of Center (unreferenced: the stock StackPanel is gone) |
| `A_FZMaterialPresetRoundtangleStroke_StatusStroke` | L594 -> L2117 | corner radius 0, thickness 2 -> 1 |
| `A_Style_FZMaterial_StatusStroke_Shared` | L598 -> L2122 | idle colour transparent |
| `A_Style_FZMaterial_StatusStroke_Anna` / `_QuickChat` | L609, 633 -> L2133, 2157 | active colour `#FFE8EBEF` |
| `A_Style_FZTextBlock_StatusBase` | L655 -> L2179 | CapHeight 16 -> 14, tracking 0.24, effect `VCCC_Effect_TextEdge` |
| `A_Style_StackPanel_Destination` | L731 -> L2256 | MinHeight 24 -> 14, Left, Margin 14,112 (was Center, 0,8,0,0) |
| `A_Style_FZTextBlock_Destination` | L759 -> L2284 | CapHeight 19 -> 12, tracking 0.18, `Horizon_A` (was `Horizon_A_tf`), text edge |
| `A_Style_FZMaterial_CommandItem_Background` | L817 -> L2346 | `VCCC_Preset_LinkGrad` / `LinkGradSel`, no mask image or UV map |
| `A_Style_FZMaterial_CommandTitle_Background` | L850 -> L2377 | mask image and its trigger removed |
| `A_Style_FZMaterial_CommandItem_Outline` | L861 -> L2382 | `VCCC_Preset_StrokeSquare2` `#59FFFFFF` instead of the outline image |
| `A_Style_FrameworkElement_CommandItem` | L879 -> L2399 | Margin 73,0,11,0 -> 13,0,11,0 |
| `A_Style_StackPanel_CommandOptions` | L894 -> L2414 | Bottom, Margin -65 -> -18, Width 456 (VCCC_Options overrides alignment and width locally) |
| `A_Style_StackPanel_HistoryItems` | L918 -> L2439 | Margin 8,0,0,0 -> 0 |
| `A_Style_FZTextBlock_CommandItemText` | L940 -> L2461 | text edge |
| `A_Style_FZMaterial_ButtonBackground` | L1019 -> L2541 | `VCCC_Preset_GlassSquare` |
| `A_DataTemplate_SpeechItem` | L1035 -> L2557 | `MinWidth` 377 -> 0 |
| `A_Style_FZTextBlock_HistoryItemPlayerID` / `HistoryItemMessage` | L1141, 1165 -> L2663, 2687 | white |
| `A_DataTemplate_HistoryItem` | L1179 -> L2710 | card (3.4) |
| `A_Style_FrameworkElement_MapBackgroundClip` / `MapGlowClip` | L1229, 1253 -> L2761, 2785 | `Height` from `A_Double_Map_Height` (stock used the width key, fine only for a square map) |
| `A_Style_FZTextBlock_RegionEntered` | L1395 -> L2927 | MaxWidth 300 -> 180 |
| 10 `A_Double_MiniMap_*` keys | L1415-1425 -> L2947-2957 (of the 11 keys there, `PositionInViewportX` 0.0 at ours L2956 is unchanged) | 4.3 |

**Unreferenced keys (47).** 22 were already unused in stock (the `PART_BitmapImage_CommandItem_*` masks and
outlines, `PART_A_Double_HistoryItem_Radius`, and others). 11 became unused through our edits:
`PART_A_Double_History_BottomOffset`, `A_Color_HUDAnnaControl_SystemMessage_Gamertag`,
`A_Converter_ItemsCountToCommandTitleMaskImageSource`, `A_AnglePositionConverter_NorthX`, `..._NorthY`,
`A_Style_FZMaterial_MiniMapDestinationCutout`, `A_Style_FZMaterial_MiniMapStatusContainerCutout`,
`A_Style_StackPanel_BottomButtons`, `A_FZMaterialUVMap_CommandItem`, `A_FZMaterialPresetGlass_CommandItemBackground`,
`A_Converter_ANNA_MenuColour`. 14 of our own keys are unused: `VCCC_Preset_StrokeSquare3`, `VCCC_Preset_Dot`,
`VCCC_Preset_GlowStroke2/5/9/14`, `VCCC_Style_ChipFirmware/Bluetooth/Gps`, `VCCC_Style_BarGps3/4`,
`VCCC_Style_SigDrop`, `VCCC_Style_LabelPulse`, `A_Storyboard_QuickChatItem_EntranceSlide`.

**Stock parts removed from the layout:** the two cutout materials in each background copy (stock L1600-1601,
L1612-1613), the north indicator (stock L1701-1707), the bottom-buttons `StackPanel` (stock L1457) and the horizontal
`StackPanel` around `ChatButton` (stock L1480; the buttons now sit in the columns of a 728-wide Grid, ours L5116-5121, L5142), the `Minimap` visibility binding (stock L1590), the `HistoryItems`
visibility binding (stock L1764) and its bottom spacer (stock L1796).

---

## 5. Map profile files in the zip (10 of the 67 map XML files)

`map-roads.md` 12 and `map-icons.md` 12-13 cover the history and the filter logic; this is the current state. Entry
paths: `MapProfiles/<file>` for the two profiles, `MapProfiles/MapIncludes/<file>` for the eight includes (shortened to
`MapIncludes/` below).

| File | Lines changed (ours) | What |
|---|---|---|
| `MapProfiles/MapProfileBrioHud.xml` | 51-52, 105-106 | resource `vccc_tiles_visible_range` (all four distances 0; read as "always visible", inferred: the comment on L51 still describes an older speed-dependent range); two `tiles_fow` symbolizers inside `FogOfWar`: sort 0 level-3 art at alpha 0, sort 1 level-3 art tinted 140,140,148 at alpha 90 (working copy; 255 committed) |
| `MapProfiles/MapProfileBrioPause.xml` | 34 | pause-map tiles tinted 140,140,148 |
| `MapIncludes/MapIncludeSharedResources.xml` | 27-29, 42, 745, 786-788, 802, 817-834 | `vccc_vehicle_size_2x2` / `vccc_mode_size_4x4` / `vccc_mode_size_2x2` in three groups (any profile 28/54/28 L27-29; `pause` 45/75/45 L786-788; `hud` 22/40/22 L818-820) plus `vccc_player_size_4x4` 40 (`hud`, L821); HUD icon sizes at 45 % (`all_sunrise_dynamic_size_2x2` 22 -> 9.9, `_4x4` 40 -> 18, `_4x8` and `_8x8` 80 -> 36, `milestone_icon_size_default` 65 -> 29.25); `static_icon_visible_range` 330/360 -> 50000/50030 (event icons off the minimap, L802); `color_convoy` 11,216,94 -> 138,43,226 (L42); `hud` added to the tile group restriction (L745) |
| `MapIncludes/MapIncludeHudVehicles.xml` | 100, 262-320, 325-333, 427, 439-440, 468-530, 554-565, 671 | link-skill star alpha 0 (L100); size resource defaults to the `vccc_*` keys (L262-263); colour resources `vccc_col_pink` (201,166,255), `_silver` (163,170,179), `_grey` (120,125,132,230), `_white`, `_none` and the switching resources `vccc_friend_fill` (convoy non-friend silver, friend or convoy light purple), `vccc_friend_rim`, `vccc_other_fill` (grey unless friend/convoy), `vccc_other_rim` (L270-320); you (`vehicle_player_local_plain`): second scale step 0.18326, solid white (L325-333); drivatars (`vehicle_festival_ai_local`): x0.377778 (L439-440); `vehicle_player_remote_plain`: four arrow symbolizers sort 176-180 (others' rim 0.205284, others' fill 0.124667, friend rim 0.204531, friend fill 0.163625) using the `pos_local_player` sprite with `TransformIconOrientation` (L468-530), plus an extra `game_state` branch for any state that is not one of 9 special modes (estates, L554-565); showcase size key (L671) |
| `MapIncludes/MapIncludeMainVehicles.xml` | 188-197, 209, 340 | pause/world map remote players: x0.6, white `pos_local_player` arrow turning with the car, badge icon hidden; free-roam players allowed on the pause map (L340) |
| `MapIncludes/MapIncludeHUDAnchoredItems.xml` | 5, 14-15, 78, 87, 145, 154-155 | edge arrows x0.6 and grey 120,125,132,230; mode sizes to `vccc_mode_size_4x4` |
| `MapIncludes/MapIncludeHideSeek.xml` | 64, 96, 122 | mode sizes to `vccc_mode_size_4x4` / `_2x2` |
| `MapIncludes/MapIncludeColorblindModeDefault.xml` | 3-5 | group route 138,43,226; your route and its end point white |
| `MapIncludes/MapIncludeHudRoads.xml` | 18 | `color_evolving_world` 149,24,237 -> 177,44,150 |
| `MapIncludes/MapIncludeMainRoads.xml` | 17 | same |

(`map-roads.md` 12 lists the same 10 files.)

**On top of the table (staged, untested in game): `tools/make_map_v49.py`.** It touches 21 map files, and line numbers above have shifted.
- Convoy violet 128,125,207: `color_group_route`, the `vccc_col_violet` key (replaces `vccc_col_silver`), `vccc_friend_fill` (convoy or convoy race opponent = violet; friend and neither = light purple; the two Values never overlap), `vccc_other_fill` (also none for convoy race opponents), the pause/world map players through the `vccc_pm_tint` switch (MainVehicles), and the edge arrows through the `vccc_edge_tint` switch (SharedResources base group, grey default).
- You in amber 255,176,0 on both maps (HUD `vehicle_player_local_plain`; MainVehicles `main_foreground` + `offscreen_arrow`); the pause/world arrow gets an extra `TransformScale value="0.5"`. `color_player_route` and `_end_point` are amber too.
- Sizes: players, the pause cursor and the hotspot read the new `vccc_full_size_1x1/2x2/4x4` keys (stock values per group: 14.5/28/54 base, 25/45/75 pause, 12/22/40 hud). The shared icon sizes are x0.5 in the base and pause groups (with star / tick / shadow / milestone offsets) and x0.75 in the hud group (the 2x2 key is now 7.425).
- Icon tints: 260 icon symbolizers in 15 event/activity includes now get `ColourPrimary/Secondary resource_key="vccc_ic_tint"`. The 3 literal colours become `vccc_ic_<r>_<g>_<b>_<a>`. These keys are defined twice: in the base group (alpha x0.75; used by the world and pause maps) and in the hud group (alpha x0.5). Untinted and white icons get 170,170,176, and coloured ones get x2/3. Icons whose colour is already a resource (9 sites, 14 template uses) are left alone.

**Then `tools/make_maybes_v49.py` (staged, untested in game).**
- Edge arrows: `TransformViewClamp` 0.8 -> 0.92 and `TransformViewClip` 0.85 -> 0.97 in all 8 groups of `MapIncludeHUDAnchoredItems.xml`. `A_Style_FZMaterial_MiniMapAnchoredItems` (HUDAnnaControl) now always sets `ViewportExtentTop/Bottom` to 1 / -1. Stock used 0.55 / -0.55 while ForzaLink, quick chat or a route distance was up.
- Car chip in the four live theme `A_Hud.xaml` files: `VCCC_CarChip` sits Right/Top at 0,7,7,0, 26 tall. It shows the class badge (`A_Style_Control_CarClassBadge_Small`) and `CarShortName`, bound through `DataContext.Header` of the map instance, which is now named `x:Name="VCCC_Anna"`. It drops to Opacity 0 whenever `IsMapVisible` is False.

---

## 6. HUD layout: loose files in the themes

### 6.1 The 13 theme folders

All 13 `VCCC-DarkMode*` folders are variants of `VCCC-DarkMode` (`"variantOf"` in `mod.json`, except the base).
Live: `VCCC-DarkMode`, `-Silver`, `-GlassArt` (experimental), `-GlassArt-Chase` (experimental). Retired: `-Dim`,
`-Glass`, `-Glass-Light`, `-Mono`, `-Neon`, `-Tint`, `-Tint60`, `-Tint75`, `-Tint85`.

HUD-related loose files (`mods/VCCC-DarkMode/mediapc/UI/...`, 12 files) and which folders carry the same bytes. The
"vs stock" line counts come from Python `difflib.unified_diff` (n=0, CR stripped) in the inventory script; GNU `diff`
pairs lines differently and reports +44 -23 for `A_Hud.xaml`, +27 -54 for `NotificationPopupControl.xaml` and
+83 -96 for `A_Telemetry.xaml` (the other rows agree):

| File | vs stock | Same in | Different in | Missing in |
|---|---|---|---|---|
| `Scenes/Anthem/A_Hud.xaml` | +46 -25 lines | Silver, GlassArt, GlassArt-Chase | Dim, Glass, Glass-Light, Neon, Tint, Tint60, Tint75, Tint85 (all 8 identical to each other and to the committed DarkMode copy: event score at the game spot), Mono (older layout) | - |
| `Controls/HUDProximityBlindspotControl.xaml` | +35 -20 | 11 others | - | Mono |
| `Controls/HUDMiniLeaderboardControl.xaml` | +26 -19 | 11 others | Mono | - |
| `Controls/NotificationPopupControl.xaml` | +29 -55 | 11 others | Mono | - |
| `Scenes/Anthem/A_Telemetry.xaml` | +88 -101 | 11 others | Mono | - |
| `Scenes/Anthem/A_PropPlacementHud.xaml` | +15 -0 | all 12 | - | - |
| `Controls/HUDInfoFeedControl.xaml` | +1 -1 (root margin 600) | all 12 | - | - |
| `Controls/HUDAnnouncementControl.xaml`, `HUDFullscreenTitleControl.xaml`, `HUDInstructionControl.xaml`, `HUDMajorNotificationControl.xaml`, `HUDMinorNotificationControl.xaml` | identical to stock | all 12 | - | - |

The five stock-identical files change nothing on screen (their placement is set from A_Hud). The working-copy
difference between the four live themes and the eight retired ones is only the event-score bake (A_Hud L99-105,
L200-202).

### 6.2 A_Hud.xaml: our edits (DarkMode, working copy)

| Line | Element | Stock (`work/stock/UI/Scenes/Anthem/A_Hud.xaml`) | Ours |
|---|---|---|---|
| 52 | radar converter, `RightBottom` | HorizontalAlignment Right | Left |
| 69-74 | `VCCC_Thickness_Zero`, `VCCC_Thickness_RadarDock` 323,0,0,31, `VCCC_Converter_RadarPosition_to_Margin` (RightBottom -> dock, else 0) | - | added |
| 91 | `AdjustableSafeFrame` style | - | Opacity 0.7 while the speedometer's `AreHeadlightsOn` is True (night dim) |
| 94 | `HUDActivationControl` `HUDStatusActivation` (location banner) | Left/Bottom 25,0,0,452 | Right/Top 0,58,7,0 |
| 99-104 | `Grid VCCC_EventScore` (`HUDStuntPartyProgressControl`, `HUDRivalsEverywhereControl`, `HUDStagedAmbientEventControl`) | in the bottom stack (stock L178-180) | Left/Top 7,232, Render Scale 0.6 (origin 0,0), `Tag="feed 7,250"`; the bottom-stack copies replaced by a comment (L200-202) |
| 105 | `HUDInfoFeedControl` | default (root Left/Bottom 0,0,0,312) | Left/Top 7,300, Render Scale 0.75 (7,250 with the event score at the game spot) |
| 107-111 | `Grid HUDSkill` (skill score, token, song) | full-area Grid | Left/Top 7,36, Height 260, Render Scale 0.75 (origin 0,0); `HUDSkillTokenControl` `Visibility="Collapsed"` (L109) |
| 115 | `HUDAnnaControl` | no attributes | BindingProxy A / B / C (2.1) |
| 122 | `HUDSpeedometerControl` | Right/Bottom | `x:Name="VCCC_Speedo"`, Margin 0, Render Scale 1.2 (origin 1,1) |
| 126-134 | `Grid HUDProximity` (radar) | before the minimap grid (stock L99-104) | after the minimap grid (draws over it), Margin from the dock converter, Render Scale 0.864 (origin 0,1) |
| 161-164 | `HUDCreationInfoControl` | in the top-left race stack (stock L137) | own element, Left/Bottom -5,0,0,-54 |
| 170-172 | `HUDMiniLeaderboardControl` (convoy / player list) | in a top stack, root Right/Top | Left/Bottom 7,0,0,807, Render Scale 1.2 (origin 0,1) |
| 175 | `HUDMajorNotificationControl` | root Top 0,247 | Right/Top 0,200,30,0, Render Scale 0.75 (origin 1,0) |
| 176 | `HUDMinorNotificationControl` | bottom stack (stock L177) | Right/Top 0,120,30,0, Render Scale 0.75 (origin 1,0) |
| 178 | `HUDAnnouncementControl` | root Center/Top 0,155 | Right/Top 0,40,30,0, Render Scale 0.75 (origin 1,0) |

### 6.3 Event-score bake

`tools/set_event_score.py <mod> game|topleft` moves the three score controls between the stock bottom stack and the
top-left `VCCC_EventScore` grid, and moves the info feed between 7,250 and 7,300 (its docstring). In the working copy,
DarkMode, Silver, GlassArt and GlassArt-Chase are `topleft` (uncommitted; `git status`), the 8 retired themes are
`game`.

### 6.4 Other HUD controls

| File (mod) | What we changed |
|---|---|
| `Controls/HUDProximityBlindspotControl.xaml` (themes) | stock `RadarBackground` / `RadarMarkings` / `RadarBorder` (stock L85-104) replaced by `VCCC_RadarPanel` (186 x 186, `A_Radar_Size`): disc `VCCC_Preset_RadarDisc` (corner radius 93) `#70000000`, 12 bezel ticks every 30 degrees (long `#AEFFFFFF` at 0/90/180/270, short `#5CFFFFFF`), ring `VCCC_Preset_RadarRing` (thickness 1.5) `#8FFFFFFF`; an unused `VCCC_Style_RadarSweep` (3 s rotation) and `VCCC_Preset_RadarSquare` are defined. Car and closeness colours live in `Global_Theme_Default.xaml` (`tools/make_radar.py` `THEME`) |
| `Controls/HUDMiniLeaderboardControl.xaml` (themes) | row height 30 (local `A_Double_HUDMiniLeaderboard_RowHeight` L16; global stock value 36, `Resources/Anthem/Shared_Hud.xaml` L11), item margin 0,0,0,4 -> 0,0,0,1, leader star tinted `H_Color_Primary_Yellow` and its container background `#00000000` (L722, L709; stock container `#22000000` glass, stock L702-703), row widths 350/350/388/400 -> 290/290/328/340, text widths 272/240/224 -> 212/180/164, text edge effect, glass backgrounds removed (alpha-only), convoy header `#CC000000` glass, gamertag opacity 0.7, list left-aligned |
| `Controls/NotificationPopupControl.xaml` (themes) | text-only banner: Horizon_A everywhere (tracking 0.24 on the title), white text, header and side icons collapsed, profile picture removed, glass `#CC000000` header and `#26000000` body |
| `Controls/HUDInfoFeedControl.xaml` (zip and themes) | root margin 312 -> 600 (overridden by A_Hud L105 when a theme is installed) |
| `Controls/HUDRadioControl.xaml` (zip only) | root margin 351 -> 639: the radio card's bottom edge is 639 units above the HUD bottom, i.e. 40 units below the map top (section 7) |
| `Scenes/Anthem/A_Telemetry.xaml` (themes) | General page as one table (`TELEMETRY`, gear, speed, RPM, G-force, power, torque, boost, pedals) shifted by `TranslateTransform X="427" Y="205"` (L1419; the installer rewrites X per screen) |
| `Scenes/Anthem/A_PropPlacementHud.xaml` (themes) | dark carousel tiles (`H_Style_Container_Carousel_Tile_Dark`) for the prop lists |

### 6.5 Pop-up banner (VCCC-Minimap, loose)

`mods/VCCC-Minimap/mediapc/UI/Scenes/Anthem/A_NotificationLayer.xaml` L833-840: `NotificationPopupControl` Left/Top
`Margin 277,1531`, Render Scale 0.5 (origin 0,0); stock Center/Top `0,43`. The page root is a stretched LayoutRoot
(L828-832), so its units are the HUD's units (`layout.md` 3.4; its measurement M1, 43 units = 42 px, gives 0.977 px
per unit). Note that the tool's own docstring (`tools/make_convoy_toast.py` L4-7) describes this page as "~1 px" per
unit at 3840 wide and scales the spot by screen width / 3840; the two models differ by about 2 % at 3840 x 1600
(1531 units = 1497 px under the HUD scale, 1531 px under the docstring's model). `tools/make_convoy_toast.py` documents the target: the
text-only banner (~199 x 57 px at 50 %, the docstring's estimate, unverified) inside the map's bottom-right corner; the installer rewrites the pair per
screen (`layout.md` 7.1 notes that the 16:9 value 403,2058 lands below the screen bottom).

### 6.6 HUD controls in other mods

| Mod | Files | Note |
|---|---|---|
| `VCCC-Speedo` (+ `-Neon`, `-Minimal`) | `Controls/HUDSpeedometerControl.xaml` (+145 -183 lines vs stock) | own dial on the stock 288 x 288 analog frame (glass disc `#8C000000`, ring, L1818-1820); the root Vibration transform removed (project notes) |
| `VCCC-SkillHUD` | `HUDSkillControl.xaml` (+423 -35), `HUDSkillTokenControl.xaml` (root Margin 0,37 -> 0,43, Left), `HUDSkillSongControl.xaml` (root Margin 0,-6 -> 0, Left) | left-aligned score block for the top-left column |
| `VCCC-NameTags` (+ `-Box`, `-Silver`) | `Scenes/Anthem/AR_OpponentLabel.xaml` (+67 -20) | name tags over cars; not part of the HUD page |

---

## 7. Screen positions at 3840 x 1600, UI scale 0.66

`S = 0.66 x 1600 / 1080 = 0.9778` px per unit; the HUD spans 3927.3 x 1636.4 units with its origin at the screen's
top-left corner (default safe area = screen edge, `layout.md` 5.2). Pixels = units x S. These are computed from the
files, not measured; `layout.md` 5.1 records an unverified note that the minimap block sits "~12 more on the left"
than its root margin in game.

| Block | Rule | Units (x; y from top) | Pixels (x; y) |
|---|---|---|---|
| Map (`Minimap` 460 x 660) | root Left/Bottom 7,0,0,19 | x 7-467; y 957.4-1617.4 | x 6.8-456.6; y 936.1-1581.4 |
| Tag (`VCCC_Label` top-left) | map-local 14,10 | x 21; y 967.4 | x 20.5; y 945.9 |
| GPS chip box | map-local 7-211 x 32-55 | x 14-218; y 989.4-1012.4 | x 13.7-213.2; y 967.4-989.9 |
| COMMS chip box | map-local 7-211 x 57-80 | x 14-218; y 1014.4-1037.4 | x 13.7-213.2; y 991.8-1014.3 |
| LINK row (left button) | map-local 7 + 328 x 0.6216, 82 + 37 x 0.6216 | x 14-217.9; y 1039.4-1062.4 | x 13.7-213.0; y 1016.3-1038.8 |
| Second button (`AnnaButton`) | column 1 after a 4-unit margin, x0.6216 | x 220.4-466.5; y 1039.4-1062.4 | x 215.5-456.2; y 1016.3-1038.8 |
| Option list (`VCCC_Options`) | map-local 7,107, 347 x 216 x0.7 | x 14-256.9; y 1064.4-1215.6 | x 13.7-251.2; y 1040.7-1188.6 |
| Distance chip box (top-left) | style Margin 14,112, box pad 7,5 | x 14; y 1064.4 | x 13.7; y 1040.7 |
| Region strip | map-local 218-454 x 34-92 | x 225-461; y 991.4-1049.4 | x 220.0-450.8; y 969.3-1026.0 |
| Trail | map-local centre, 515-603 | x 234.5-239.5; y 1472.4-1560.4 | x 229.3-234.2; y 1439.6-1525.7 |
| North ring box | map-local Left/Bottom 21, 160.7 square | x 28-188.7; y 1435.7-1596.4 | x 27.4-184.5; y 1403.8-1560.9 |
| Radar ring (A_Hud) | dock 323,0,0,31, scale 0.864, code offset (-342, -10 up) x 0.864 (`tools/make_radar.py` L36-46) | x 27.5-188.2; y 1436.0-1596.7 | x 26.9-184.0; y 1404.1-1561.2 |
| Chat cards (`VCCC_History`, full = 4 cards) | outer row 0, Margin -2,0,0,6, max 112 high | x 5-445; y 839.4-951.4 | x 4.9-435.1; y 820.7-930.2 |
| Convoy list bottom edge | Left/Bottom 7,0,0,807, scale 1.2 (origin 0,1) | x 7; y 829.4 (grows up); rows 348 wide (393.6 with score) | x 6.8; y 810.9; rows 340.3 px (384.9) |
| Speedometer (analog) | Right/Bottom, 288 x 1.2 (origin 1,1); assumes the analog template's 288 x 288 (`VCCC-Speedo` L16-17) and no host margin (unverified) | x 3581.7-3927.3; y 1290.8-1636.4 | x 3502.1-3840; y 1262.1-1600 |
| Location banner (right/top edge) | Right/Top 0,58,7,0 | right edge 3920.3; top 58 | right edge 3833.2; top 56.7 |
| Announcement / minor / major | Right/Top, right 30; tops 40 / 120 / 200; x0.75 (origin 1,0) | right edge 3897.3 | right edge 3810.6; tops 39.1 / 117.3 / 195.6 |
| Skill feed box | Left/Top 7,36, 260 high x0.75 | x 7; y 36-231 | x 6.8; y 35.2-225.9 |
| Event score | Left/Top 7,232, x0.6 | x 7; y 232 | x 6.8; y 226.8 |
| Info feed | Left/Top 7,300, x0.75 | x 7; y 300 | x 6.8; y 293.3 |
| Radio card bottom edge (zip) | root Left/Bottom 0,0,0,639 | x 0; y 997.4 | x 0; y 975.2 |
| Pop-up banner (notification layer) | Left/Top 277,1531, x0.5 | x 277; y 1531 | x 270.8; y 1497.0 |

Derived gaps: convoy list bottom to full chat stack top 10 units; chat stack bottom to map top 6 units; radar ring
and north ring boxes agree within 0.5 units on x and 0.4 units on y.

---

## 8. Observations from the numbers

These follow from the positions above; none was checked in game.

- The region strip (y 991.4-1049.4) reaches 10 units into the LINK row's second button (y 1039.4-1062.4) where both
  span x 225-461; they overlap only when the strip shows (`IsEnteredNewRegion`) while the second button is visible
  (inferred).
- The distance chip and the option list share their top edge (map-local 107); both can be up at once when a route is
  set and the LINK menu is open (inferred).
- The radio card's bottom (y 997.4) is 40 units below the map top (957.4), so a radio card that shows would cover the
  top of the chip column (inferred; the card's height is not computed here).
- Without a theme's A_Hud the BindingProxy values are unset (2.1), so the idle screen and trail never run.
- `HUDProximityBlindspotControl.xaml` is missing from the retired Mono theme, and its `A_Hud.xaml` predates the
  compass dock (no `VCCC_Converter_RadarPosition_to_Margin`).

---

## 9. Regenerating

```
python -I notes/knowledge/scripts/ourbuild_inventory.py [mods/VCCC-Minimap/mediapc/UI.zip] [work/stock/UI]
```

Run from the repository root; it reads in memory and writes nothing. It prints the 22 differing zip entries, the key
and named-element counts (added keys with line, type and reference lines; changed keys by element, attribute and text
comparison, comments ignored), stock parts whose parent or layout attributes changed, unreferenced keys, the
idle-screen and offline schedules, and the theme-folder comparison table. Positions in section 7 are hand arithmetic
from the margins listed in sections 3 and 6 with the formulas in `layout.md` 4.1. Rerun after every minimap build,
installer bake or theme rebuild; line numbers in this page move with every edit.

---

## Open questions

1. Whether the game honours `A_Double_MiniMap_PositionInViewportY` -0.5 as "car lower" (name-based inference), and
   where exactly your arrow sits relative to the trail top (map-local 515).
2. The in-game text of `InGame.IDS_ANNA` (the second button in the LINK row); the comment at ours L5118 says
   `IDS_CHAT` reads LINK.
3. The "~12 units more on the left" note for the minimap block (`layout.md` 5.1): safe frame or inner layout.
4. Whether the radar code offset's Y component (-10 per unit of scale, `tools/make_radar.py`) holds; the ring
   agreement in section 7 depends on it.
5. Whether the empty `Messages` column (490 units) or the unused `AnnaButton` width affects hit testing or the
   ANNA menu's own placement (code reads `Messages` by name, inferred).

---

## Fact-check notes

- Stock extract verified: all 455 entries of `work/stock/UI` equal `<game>/media/UI.zip` (0 mismatches).
- Key counts re-derived twice: once by ElementTree serialisation (113 added / 41 changed / 0 removed) and once by
  `scripts/ourbuild_inventory.py` (element, attribute and text comparison): same 113 / 41. The two
  `A_Double_MiniMap_*FOV` keys count as changed only because their text is `55` instead of `55.0`.
- Idle-screen schedule: the first draft of the script halved the keyframe list and reported a 564 s period; corrected
  to the full list, which gives 1,171 s and the same 16 start times as `VCCC_Style_SigOffline`.
- The working copy differs from the last commit in `HUDAnnaControl.xaml` L2953-2954 (elevation 75 -> 50) and
  `MapProfileBrioHud.xml` L106 (tile alpha 255 -> 90); both are the installer's angle pick, not committed design.
- Theme A_Hud equality checked byte for byte: the 8 retired themes' copies are identical to each other and to
  `git show HEAD:mods/VCCC-DarkMode/mediapc/UI/Scenes/Anthem/A_Hud.xaml`.

### Second pass (skeptical re-check, 2026-11-21)

About 70 claims were re-derived straight from the files with separate scripts and greps (not with
`scripts/ourbuild_inventory.py`, which was only rerun to compare its output). Confirmed unchanged: the stock extract
(455 entries, 0 mismatches against `<game>/media/UI.zip`, read only); the 22 differing entries and their byte sizes;
the 65 files of `VCCC-Minimap` and their split (1 / 1 / 29 / 30 / 1 + 1 / 2); `retired`, `variantOf` and
`experimental` flags of all 7 minimap and 13 theme folders; 9 or 19 differing entries for each retired minimap zip;
`VERSION` 4.8, `v4.8 (build 362)` (L5334) and `ViBELiNK v4.8` (L4803); last zip commit `fb2992d`; the two working-copy
differences (L2953-2954 50 vs 75, `MapProfileBrioHud.xml` L106 alpha 90 vs 255); the angle / roads / arrows picks
(`set_minimap_arrows.py --show` = Standard, `set_minimap_roads.py --show` = Stock); 5,423 lines / 435,929 bytes;
286 / 173 keys, 113 added and 0 removed by key-name set difference; 84 / 34 names; 159 comments; 47 / 22 unreferenced
keys by an independent reference scan (same lists); the scanline count (110, L4831-4940, 6 units apart) and the
68.8 / 80.7 KB byte totals; every boot, hold, route-chip, button, trail, glitch, blink and chase keyframe in section 4;
the idle schedule (98 keyframes: 1 + 16 x 6 + period end at 0:19:31); the camera keys; the outline storyboards;
all diffs of the 10 map files (values and line numbers); the A_Hud lines in 6.2 against both the DarkMode and stock
files; the radar ring maths (`tools/make_radar.py` L38-46: dock 323 = round(28 + 342 x 0.864), 31 =
round(40 - 10 x 0.864)); the radar panel colours (0.8 fade of 8C / B3 / D9 / 73 gives 70 / 8F / AE / 5C; 4 long and
8 short ticks); the telemetry table labels and `TranslateTransform X="427" Y="205"` (L1419); the diff line counts of
`VCCC-Speedo`, `VCCC-SkillHUD` and `VCCC-NameTags`; and every pixel value in section 7 (S = 0.97778).

Corrected in this pass:

- Stock `PART_LayoutRoot` ends at L1804, not L1801 (L1802-1803 are the two `AudioEvent`s); `Minimap` closes at ours
  L4982, not L4980.
- Stock comment count was blank: 7.
- 1.3 said four entries are shadowed "when a theme is installed": four are shadowed by all 13 themes, and
  `Shared_FeaturedLiveTile.xaml` by 11 (including the live Silver, GlassArt and GlassArt-Chase); three more entries
  are shadowed by non-theme mods (LoadingLogo, StartScreenVideo, LoadingScreens). Added the table column and paragraph.
- COMMS bars: only bar 4 dips at 2.2-2.7 s; bar 3 dips only at 9.6-10.3 s; both drop to opacity 0.15, not off.
- History spacer comment is at L4569 (L4567 closes `ItemContainerStyle`).
- "11 `A_Double_MiniMap_*` keys" changed: 10 (the eleventh, `PositionInViewportX`, is unchanged); the table total of
  41 only adds up with 10.
- Section 5 table paths are `MapProfiles/MapIncludes/...`; the note that `map-roads.md` 12 misses
  `MapIncludeHideSeek.xml` is out of date (it now lists all 10).
- `vccc_tiles_visible_range` = always visible is marked inferred.
- 6.1 line counts are difflib numbers; GNU diff differs for three files (listed there).
- 6.4 leaderboard: added the stock row height (36), the item margin's stock value and the leader-star tint.
- 6.5: recorded that `tools/make_convoy_toast.py`'s docstring uses a different unit model for the notification page
  than `layout.md`.
- Presets row: `PingRing` and `Dot` are not square (radius 9 and 2).

Still (unverified): every in-game effect in sections 4, 7 and 8 (none was seen in game for this build); the exact
pixel size of the pop-up banner (`~199 x 57 px` is the tool docstring's estimate); the speedometer box in section 7
assumes the analog 288 x 288 template (`VCCC-Speedo` L16-17) and a zero safe-frame margin.
