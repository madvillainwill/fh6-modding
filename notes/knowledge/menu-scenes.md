# Menu scenes (stock UI): which file and which template draws what

Data map of the menu pages: car select and garage, the pause menu tiles, options and settings, Creative Hub and the
design lists, the loading screen, the start screen, photo mode and the world map. The HUD is mapped in
[hud-controls.md](hud-controls.md) and [hud-scenes.md](hud-scenes.md); this page does not repeat what those two say
about `Loading.xaml`, `A_Splash.xaml` and the pause tile grid, it links to them. Paths are relative to the root of the
stock UI archive `media/UI.zip` (`Scenes/...`, `Resources/...`), extracted to `work/stock/UI`. `<game>` is the game's
`Content` folder. "Lxxx" is a line in the file named in the same row or heading. "(inferred)" marks anything that no
stock file or in-game test proves.

Use it like this: find the menu in "Menu to scene file", look the element up in that area's "On screen -> file and
template" table, then go to the per-scene reference (generated, at the end) for every template, binding path, named
part, visual state, texture and the mod files that replace it.

## Contents

- [Sources and method](#sources-and-method)
- [Menu to scene file](#menu-to-scene-file)
- [The frame every menu shares](#the-frame-every-menu-shares)
- [Car select and garage](#car-select-and-garage)
- [Pause menu tiles](#pause-menu-tiles)
- [Options and settings](#options-and-settings)
- [Creative Hub and the design lists](#creative-hub-and-the-design-lists)
- [Loading screen and start screen](#loading-screen-and-start-screen)
- [Photo mode](#photo-mode)
- [World map (A_Map)](#world-map-a_map)
- [Templates the game picks by data type](#templates-the-game-picks-by-data-type)
- [Which menu dictionaries are used where](#which-menu-dictionaries-are-used-where)
- [Mod files that replace menu files](#mod-files-that-replace-menu-files)
- [Per-scene reference (generated)](#per-scene-reference-generated)
- [Data files](#data-files)
- [Regenerating](#regenerating)
- [Fact-check notes](#fact-check-notes)

---

## Sources and method

`notes/knowledge/scripts/menuscenes.py` reads every `.xaml` in `work/stock/UI` with a tolerant tokenizer (comments
blanked, offsets kept, so line numbers are the file's own) and, for the 43 scenes in eight groups listed below
(16,330 lines in total):

- resolves every `{StaticResource}`, `{DynamicResource}` and `<StaticResourceExtension>` reference: first to a key in
  the scene itself, then to a dictionary-level key in `App.xaml`, `AnthemApp.xaml`, `SystemResources.xaml` or
  `Resources/**`. When a global key exists in several files the winner is listed first: `App.xaml`'s own keys, then
  the dictionary merged last in `App.xaml` (L13-78). Keys that exist only in the four colour-blind and high-contrast
  theme dictionaries, which `App.xaml` does not merge, are listed last (the game swaps those in, inferred);
- follows templates, styles, `MappingConverter`s and selectors from those definitions up to 8 levels deep (3,844
  closure entries over the 43 scenes) and adds keyless (implicit) styles for every element type the scene uses;
- records every binding (`{Binding}`, `{TemplateBinding}`, `{DynamicDataBinding}`, `{HUDDataBinding}`, `<Binding>`):
  path, `ElementName`, `RelativeSource`, converter, the element and attribute it sits on, and its scope (page,
  keyed template or style, or the items of a named list). `DataContext` bindings on ancestors are joined in front of
  the path (`#PART_List.SelectedItem.SpeedRating` = the `SpeedRating` of `PART_List`'s selected item). 1,655
  bindings sit in the 43 scene files (828 distinct paths); 8,982 counting the templates they pull in;
- lists named elements (843, of which 327 `PART_*`), visual state groups and states (55 states), keyed storyboards
  and routed events;
- resolves every texture and video path (`/ForzaUI;component/Textures/...png`, `game:/Media/UI/...`) to the shipped
  file and checks it exists in `<game>/media/UI` (read only): 479 references, 249 distinct files, 433 found, 2 not
  shipped, 44 pointing at archives that do not exist (`DebugOnly`, `PDLC1`, `PDLC2`);
- compares every loose `mods/*/mediapc/UI/...xaml` file and every entry of every `mods/*/mediapc/UI.zip` with stock
  (SHA-1, then a line diff), and splits each theme file into hunks: `VCCC-DarkMode` against stock, every other
  distinct theme version against `VCCC-DarkMode` (699 hunks in 32 files).

`notes/knowledge/scripts/menuscenes_report.py` turns that into the generated sections of this page. Texture rule used
throughout: `/ForzaUI;component/Textures/Data_Bound/<Zip>/<path>.png` is the entry `<path>.swatchbin` in
`media/UI/textures/data_bound/<Zip>.zip` (a second copy in `media/UI/textures/hires/data_bound/<Zip>.zip`), and
`/ForzaUI;component/Textures/Anthem/<path>.png` is `<path>.swatchbin` in `media/UI/textures/Anthem.zip` (and
`hires/Anthem.zip`); `game:/Media/UI/Videos/<name>.bk2` is `media/UI/videos/<name>.bk2`. Checked on the pause tile
pictures (50 entries in each `PauseMenu_Images.zip`) and the photo-mode textures (the 6 `A_Photomode_*` entries plus
`PhotomodeWatermark` in each `Anthem.zip`).

Limits. Code-behind (`x:Class`) can set any property, pick visual states and fill lists; this page only sees the XAML.
Bindings whose source is set by code (a list's items, a `DataContext` set in code) are listed with the path as
written. Which visual state the game selects, and when, is code (inferred from the `PART_` naming).

---

## Menu to scene file

| Menu (what you see) | Scene file | Root element | Lines | Replaced by mods |
|---|---|---|---|---|
| Car select (garage, autoshow, Hide & Seek pick, barn finds) | `Scenes/Anthem/A_CarSelect.xaml` | `CarSelect` | 1,154 | theme folders |
| Car filter pop-up | `A_CarFilter.xaml` | `PopupCarFilter` | 363 | theme folders |
| Car info label in the car viewer | `A_CarSelectCarInfoLabel.xaml` | `Page` | 254 | - |
| In-world car select / confirm (drive-up dealerships) | `A_InWorldCarSelect.xaml`, `A_InWorldCarSelectConfirm.xaml` | `Page` | 142, 22 | - |
| Car details | `A_CarDetails.xaml` | `Page` | 207 | - |
| Garage menu (edit / manage / browse garages) | `A_GarageMenu.xaml` | `EstateMenu` | 113 | - |
| Garage options, garage info, display cars | `A_GarageOptions.xaml`, `A_GarageInfo.xaml`, `A_GarageDisplayCars.xaml` | `Page` | 134, 89, 56 | `A_GarageDisplayCars` by theme folders |
| View garage, view car | `A_ViewGarage.xaml`, `A_ViewCar.xaml` | `Page` | 41, 20 | - |
| Tuning (tune menu, gear graph) | `A_TuningOptions.xaml` | `TuneMenu` | 989 | theme folders |
| Car action pop-up | `A_PopupCarAction.xaml` | `Page` | 440 | theme folders |
| Pause menu (tabbed tiles) | `A_PauseMenu.xaml` | `PauseMenuTiled` | 1,353 | theme folders (7 versions) |
| Pause menu, first drive | `A_PauseMenuInitialDrive.xaml` | `PauseMenuTiled` | 282 | - |
| Empty pause page | `A_PauseMenuEmptyScene.xaml` | `Page` | 22 | - |
| Settings (categories + option rows) | `A_OptionsMenu.xaml` | `OptionsMenu` (no `x:Class`) | 746 | - |
| HUD and gameplay options | `A_HUDOptions.xaml` | `Page` (`x:Class` `ForzaUI.A_HudOptions`) | 300 | - |
| Video / calibration (first boot, HDR) | `A_VideoOptions.xaml` | `VideoOptions` | 567 | - |
| Controls / remapping | `A_InputOptions.xaml` | `InputOptions` | 459 | - |
| PC video option pop-up, safety net | `A_PopupPCVideoOptions.xaml`, `A_PopupPCVideoSafetyNet.xaml` | `Page` | 113, 59 | - |
| Option pop-up, option preview | `A_OptionsPopup.xaml`, `A_OptionPreviewPopup.xaml` | `Page` | 87, 51 | - |
| Stateflow option list, file options | `A_StateflowOptionMenu.xaml`, `A_FileOptions.xaml` | `Page` | 62, 587 | - |
| (`A_SettingsPopup.xaml` is the auction start pop-up: root `AuctionStartPopup`, `x:Class` `ForzaUI.Scenes.Anthem.A_AuctionSettings`) | `A_SettingsPopup.xaml` | `AuctionStartPopup` | 165 | - |
| Creative Hub (my showroom) | `A_UserContentShowroom.xaml` | `Page` | 527 | theme folders |
| Design catalogue, vinyl group catalogue, save design | `A_LoadSaveLivery.xaml` | `Page` (`x:Class` `ForzaUI.A_LoadSave`) | 487 | theme folders |
| Vinyl select (livery editor) | `A_LiveryVinylSelect.xaml` | `Page` | 331 | 4 minimap `UI.zip` builds |
| Design search, recommended designs | `A_DesignSearch.xaml`, `A_RecommendedDesigns.xaml` | `Page` | 195, 355 | `A_RecommendedDesigns` by theme folders |
| Photo gallery | `A_LoadSavePhoto.xaml` | `Page` | 188 | 12 theme folders |
| Tuning setups browser | `A_LoadSaveTuning.xaml` | `PopupLoadSaveTuneCuration` | 1,287 | - |
| Livery mode select, layer select | `A_LiveryModeSelect.xaml`, `A_LiveryLayerSelect.xaml` | `Page` | 118, 509 | `A_LiveryLayerSelect` by theme folders |
| Loading screen | `Loading.xaml` | `Page` | 436 | `VCCC-LoadingScreens`; 8 minimap `UI.zip` builds |
| Start screen | `A_Splash.xaml` | `Page` | 328 | `VCCC-StartScreenVideo(-NowPlaying)`; 8 minimap `UI.zip` builds |
| Photo mode | `A_PhotoMode.xaml` | `Page` | 875 | theme folders |
| Photo viewer, photo analysis | `A_PhotoViewer.xaml`, `A_PhotoAnalysis.xaml` | `Page`, `PhotoAnalysis` | 24, 561 | `A_PhotoAnalysis` by theme folders |
| World map | `A_Map.xaml` | `MapScene` | 1,232 | - |

"Theme folders" = the 13 `VCCC-DarkMode*` folders (all 13 unless a number is given; see
[mod-file-matrix.md](mod-file-matrix.md) section 6 for which are retired). "Lines" is the file's line count (the
number of the last line). The other 219 of the 262 `Scenes/Anthem` scenes, and the 4 in `Scenes/WPF`, are listed with
one line each in `hud-scenes.md` "Scene catalogue (all 266 scenes)".

---

## The frame every menu shares

Almost every menu scene is the same sandwich. The pieces, their styles and their data (scene lines are for
`A_CarSelect.xaml`; the same keys appear in the other scenes, see each scene's generated table):

| On screen | Element in the scene | Style / template | Defined at | Data it shows |
|---|---|---|---|---|
| Blurred or patterned backdrop | `Control` L615 | `A_Style_Control_ScreenBackground` | `Global_Controls:11-34` | `IsReadyToPlayIntroLoadingString` (L26-27) |
| Patterned backdrop (tiled sub-menus such as the garage menu) | `Control` (`A_GarageMenu` L21) | `A_ControlTemplate_PatternedBackground` | `Shared_TiledMenus:1210-1260` | - |
| Top player bar (gamertag, level, credits, car) | `PlayerBarControl#TopBar` L631 | `A_Style_PlayerBarControl` (`A_Style_PlayerBarControl_WithTokens` here) -> `A_ControlTemplate_PlayerBar` | `Shared_Bars:696-714`, `716-718`; template `361-450` | `DataContext` = `PART_UIPlayerData` (L707): `UserProfile.FormattedGamertag`, `UserProfile.BadgeId`, `Credits`, `CarId`, `ClassID`, `PerformanceIndex`, `ShowCurrencies`, `ShowCarInfo`, `ShowPlayerAndCarInfo`, `IsCreditsIntroduced` |
| Big player bar (pause menu) | `PlayerBarControl#TopBar` (`A_PauseMenu` L387) | `A_ControlTemplate_BigPlayerBar` (200 tall, `A_Double_Size_BigPlayerBar`) | `Shared_Bars:472-619` | as above plus `CarThumbnail` |
| Bottom button hints | `ContentControl#BottomBar` L633 > `ControllerButtonPanel#PART_HelpPanel` L635 | `A_Style_ButtonBar` -> `A_ControlTemplate_ButtonBar`; `A_Style_ControllerButtonPanel_Default` | `Shared_Bars:720-723`, `643-694`; `Global_DefaultStyles:541` | `IsControllerActiveInput` |
| Default hint set (scenes without their own buttons) | `ContentControl#PART_DefaultHelpPanel` | `A_Style_ContentControl_DefaultButtonBar` | `Global_Controls:205-360` | - |
| The 1920 x 1080 page box | any element with the style | `A_Style_FrameworkElement_LayoutRoot` (scaled by `PART_UIResolutionScaler.ScaleValue`) | `Global_Sizes:65-85` | see [layout.md](layout.md) 1-3 |
| Page padding | `Border` L664 | `A_Style_Border_ScenePadding` (78 all round), `_Opus` (78,120,78,152), `_TiledScene` (72,72,72,120) | `Global_Sizes:93-109` (values L88-91) | - |
| Slight 3D tilt of the content | `Grid` (`A_HUDOptions` L164) | `A_Style_FrameworkElement_ScreenTilt` | `Global_Transforms:6-9` | - |
| Screen title (top left) | `ContentControl` | `A_Style_ContentControl_ScreenTitleBlock`, based on `H_Style_TemplatedWrapper_ScreenTitle`, whose template is an `FZMaterial` panel with the text in `H_Style_Text_ScreenTitle` (a `DynamicResource`, `Global_KitParts` L194) | `Global_Controls:193-196`; `Global_KitParts:170`; `151-169` | `Content` = a `Loc` string or `{Binding Title}` |
| Tab bar (pause tabs, design categories, makes) | `FZTabButtonsSelector` / `FZButtonsSelector` | `H_Style_TabBar` (38 tall, `H_Height_TabBar` `Global_KitParts:2288-2289`), `H_Style_TabBar_Scrolling` (1726 wide); buttons `H_Style_TabButton`, `H_Style_TabButton_Scrolling` | `Global_KitParts:3155-3291`, `3103-3146`, `2799-2882`, `2883-2887` | the selector's `ItemsSource` |
| Enter / leave animation | elements with the style | `A_Style_FrameworkElement_DefaultTransition(_0)`, `A_Style_FrameworkElement_TiledMenuTransition_0` | `Global_Transitions:17`, `432`, `458` | - |
| Page transition preset | `UIPageTransitionManager` (L515) | `A_UIPageTransitionManagerPreset_Menu` (most), `_PauseMenu`, `_Map`, `_TiledSubMenu`, `_NoAudio_Instant` (photo mode) | per scene, first table | - |

The page root itself takes `A_Style_Page_Generic` (`App.xaml:84`, a copy in `AnthemApp.xaml:81`), which binds
`IsUIVisible` (L86). `A_CarSelect` instead sets `H_Style_ThisPage` (local L14-46, based on `A_Style_Page_Generic`)
through a `<Page.Style>` property element (L511-513); `A_OptionsMenu` sets no page style in markup.

---

## Car select and garage

### A_CarSelect layout (stock)

`Border` `A_Style_Border_ScenePadding_Opus` (L664) > `Decorator#Frame` Width 1688, Margin 0,96,0,0 (L666) > Grid
(L669) with three rows: the title block (L673), the make tab bar `PART_ManufacturerItemsSelector` (L678, 1688 wide,
`ItemsSource` `Groups`, selected index `CurrentGroupIndex`) and a Grid (L695) holding the car grid `PART_List` and,
on top of it at the left, the side panel (L708). The side panel's `DataContext` is `PART_List.SelectedItem` (L708),
so every value in it is a property of the highlighted car.

| On screen | File and line | Template / style (defined at) | Size | Data |
|---|---|---|---|---|
| Title ("MY CARS", "AUTOSHOW", price tag on sale) | `A_CarSelect` L673 | local `A_Style_ContentControl_ScreenTitleBlock_CarSelect` L315-371 (based on `A_Style_ContentControl_ScreenTitleBlock`) | - | `Title`; `SelectedItem`, `SelectedItem.IsOnSale`, `IsBuyCarScene`, `IsBarnFindsScene`, `SelectedItem.Discount` (L321-364) |
| Make tabs | L678-693 | `H_Style_TabBar_Scrolling` (`Global_KitParts:3103`), items `H_Style_TabButton_Scrolling` (L688) | 1688 wide here | items of `Groups`, `Text` (L690) |
| Car grid | `WrapListBox#PART_List` L697-707 | `H_Style_FullScreenCarousel` (`Global_KitParts:4681-4718`): template `H_Template_FullScreenCarousel` (`4591-4620`, a `VirtualizingWrapPanel`), container `H_Style_FullScreenCarousel_ContainerStyle` (`4648-4679`, based on `H_Style_ContentControl_Carousel_ContainerStyle` `1452-1560`) | cell 332 x 252 (L4685-4688), list height 759 = `H_Height_FullScreenCarousel` (`4544`), width = page width (L4715) | `ItemsSource` `Collection` (L700) |
| One car tile | `ItemTemplate` L698 | `A_DataTemplate_CarSelectCarouselItem` (`Shared_CarSelect:927-1525`) | thumbnail Grid 308 x 172 at Margin 8,8,8,38 (L933); status row 30 tall (`A_Height_StatusIconContainer` `Shared_CarSelect:554`) | see "Car tile data" below |
| Tile thumbnail | `Shared_CarSelect` L941 (`FZMaterial#Icon`) | - | 308 x 172 | `BigThumbnail` (L941-948), hidden when the page sets `HideDefaultThumbnail` |
| Car name / make on the tile | L990 `CarName`, L995 `Manufacturer` | `A_Style_FZTextBlock_CarSelectCarousel_MainTitle_Dynamic` (`Shared_CarSelect:351-428`, looked up as a `DynamicResource`), `A_Style_FZTextBlock_CarSelectCarousel_Manufacturer` (`430-479`) | - | `Name`, `MakeName`, `Year`, `DisplayName` (L1370-1387) |
| Glass band behind the name | L984 `ItemTileBackground` | `A_Style_FZMaterial_CarSelectCarouselItem_ItemTitleBackground` (`Shared_CarSelect:328-332`), Opacity 0.5 | - | - |
| Status icons (current, new, owned, DLC, favourite, photo, voucher, warning) | L1008-1081 | `A_Style_FZMaterial_CarSelectCarouselItem_StatusIcon` (`Shared_CarSelect:217-229`) | 18 x 18 icons in a 30-tall row | `IsCurrent`, `IsNew`, `IsOwned`, `IsDLC`, `IsFavorite`, `IsPhotoCaptured`, `IsCurrentlySelected`, `IsVoucher`, `IsWarning`, `BlammoType`, `IsFree` |
| Class badge / rarity stripe (bottom of tile) | L1250, L1260-1279 | `H_Style_TemplatedElement_CarClassBadge` (`Global_KitParts:1884-1940`, 40 tall); rarity text `A_Style_FZTextBlock_CarSelectCarouselItem_RarityText` (`Shared_CarSelect:576-587`) | - | `ClassID`, `PerformanceIndex`, `Rarity`, `EliminatorLevel`, `IsRecommended` |
| Drivetrain / tune / tyre chips | L1206-1222 | inline | 30 x 30 | `PowertrainID`, `HasPreset`, `TireLevel` |
| Lock overlay | L999, L1225-1236 | inline (`H_Color_Glass_Purple_40pc`) | max 202 wide | `IsLocked` |
| Side panel: manufacturer logo | L732-748 | local `A_Style_FZMaterial_CarSelect_CurrentLargeIcon(_SecondItem)` L123-152, container L154-171 | container 256 x 166 | `ManufacturerIcon`, `CarBucketIcon` |
| Side panel: rarity / Forza Edition box | L770-800 | local `A_Style_FZMaterial_RarityAndHorizonEditionBonusContainer` L63-74 (MinHeight 32, 47 with a bonus) | 60 tall row | `Rarity`, `HorizonEditionBonus` |
| Side panel: price block | `FZMaterial#FooterBox` L816 | local `A_Style_FZMaterial_CarSelect_CostBlock` L91-121 (64 tall, yellow, sale colour on `BlammoType`) | - | `CarCreditCost`, `CarTokenCost`, `CannotBeObtained`, `ShowCost` (page), `AreTokensEnabled` (`PART_UISceneContext`) |
| Side panel: class badge + drivetrain | L899-917 | `A_Style_Control_CarClassBadge_Small` (`Global_Controls:559`), `A_Style_Control_DriveTrainDisplay` (`Shared_CarInfoControls:230-235`) | 40 tall | `ClassID`, `PerformanceIndex`, `PowertrainID`, `EliminatorLevel` |
| Side panel: stat bars (speed, handling, ...) | `Grid#PerformanceBars` L939-1018 | values `H_Style_StatValue` (local L944-975), names `H_Style_StatName` (L927-937), dividers `H_Style_StatDivider_InfoPanel` (`Shared_Carousel:1078-1082`, 2 tall) | rows 43 tall | `SpeedRating`, `HandlingRating`, `AccelerationRating`, `LaunchRating`, `BrakingRating`, `OffroadRating`, `TireLevel` |
| Side panel: numbers page (power, torque, weight, ...) | `Grid#PerformanceStats` L1043-1095 (Hidden until `PART_CarStatsPerfStats`) | same styles | rows 43 tall | `SimPeakPower`, `SimPeakTorque`, `CurbWeight`, `WeightDistribution`, `Displacement` (hidden for electric cars via `EngineConfigID`) |
| Side panel frame | L724 | `A_ControlTemplate_SidePanelContent` (`Shared_OptionsScreens:30-35`) inside a 284 x 748 `DockPanel` (L712) | 284 x 748 | - |
| Network countdown (lobbies) | L660 | local `A_Style_NetworkCountdownControl_CarSelectCustom` L76-88, based on `Shared_MultiplayerLobby:108` | - | `ShowEventSetupCountdown` (page) |

Visual states (code-picked, inferred): `RightPanelContentStateGroup` (L519) `PART_CarStatsPerfBars` /
`PART_CarStatsPerfStats` swap the two side-panel pages; `SpecialSelectionVisualStateGroup` (L559) has seven states
for the special first tiles (view car, buy car, all cars, rentals, borrow leader's car, loyalty reward);
`BackgroundVisualStateGroup` (L608) one.

Car tile data (`A_DataTemplate_CarSelectCarouselItem`, every path in the template): see the generated A_CarSelect
section; 41 distinct paths, among them `BarnFindState`, `DiscoveryState` (treasure cars), `LostCar`, `IsLost`,
`EliminatorLevel`, `LocalPlayerIsHider` and `SceneEnum` (Hide & Seek variants, read from the page through
`AncestorType=Page`).

### What the theme folders change in car select

All 12 non-Mono theme folders ship the same `A_CarSelect.xaml` (+135/-2 lines against stock). Hunks in
`VCCC-DarkMode` (stock line numbers):

| Stock lines | Change |
|---|---|
| before L686 | make tabs: own `ItemsPanel`, `VirtualizingScrollPanel` `ItemWidth` 190, `Padding` 190,0,0,0 (comment "VCCC rows: narrower make tabs") |
| L698 | `PART_List`: the shared `ItemTemplate` reference replaced by `ItemWidth` 305, `ItemHeight` 232, `Height` 928 (4 rows) |
| L707 | an inline `ItemTemplate`: `Decorator` 332 x 252 with `LayoutTransform` scale 0.92 around the stock `A_DataTemplate_CarSelectCarouselItem`, plus an inline `ItemContainerStyle` based on `H_Style_FullScreenCarousel_ContainerStyle` whose `DynamicData` sets `ItemBackgroundStyle` = `H_Style_Container_Carousel_Tile_Dark` and a selected-tile scale 1.2 with a short rotate wobble |
| before L711 | side panel `Margin` -40,0,0,0 |
| before L1153 | a 41-line logo block ("VCCC menu logo (tools\make_menu_logos.py)") bottom-right |

`Shared_CarSelect.xaml` (+22/-3, same in all 13): a glass version of the tile name band
(`A_Style_FZMaterial_CarSelectCarouselItem_ItemTitleBackground_Glass`, used at L985), white name and manufacturer
text (L354, L433), `FZMaterialPresetAlphaOnly` on the rarity background (L932), a white icon tint (L1353).
`Shared_Carousel.xaml` (+28/-6): the carousel selection animation (L140-211). The theme `Global_KitParts.xaml`
recolours the class badges (hunk at L1856, "VCCC classes: pink-teal ramp"); Silver, Glass, Glass-Light, GlassArt,
GlassArt-Chase and the four Tint folders set the badge to steel grey `#FF4E545C` (line 1880 of both the
`VCCC-DarkMode` file and theirs); Dim and Neon keep the pink-teal ramp, and Mono has neither edit.

### Other car and garage scenes

| Scene | What draws it | Key facts |
|---|---|---|
| `A_CarFilter` | local styles + `Shared_TextMenus` lists | themes add a glass header pill `A_Style_FZMaterial_FlatPanel_HeaderPill_CarFilter_Glass` (stock L177) and white text (L277) |
| `A_GarageMenu` | tiled text menu: `A_Style_Grid_Tiled_TextMenu` (`Shared_TiledMenus:1271-1278`, 370 wide), buttons `A_Style_FZButton_Tiled_TextMenu` (`1280-1291`, 50 tall), title `A_Style_ContentControl_ScreenTitleBlock_Tile_TextMenu` (`1262-1269`) | five buttons `PART_EditGarageInfo`, `PART_ManageYourGarages`, `PART_BrowseCommunityGarages`, `PART_ResetGarage`, `PART_EmptyGarage` (L53-98); icons from `textures/data_bound/Garage.zip` (`GarageMenu/*.swatchbin`) |
| `A_GarageDisplayCars` | list with an `ItemContainerStyle` | themes add an 83-line `Page.Resources` block and `A_Style_ContentControl_GarageDisplayCars_ContainerStyle` (stock L11, L41) |
| `A_TuningOptions` | `Shared_OptionsScreens` sliders (12 keys) + `Shared_TextMenus` (7) + `Shared_GarageMenus` (3); gear graph map `MapProfile="geargraph"` (L933) | themes: dark glass panel `#CC000000` (L479), white text (L485-499), logo block (L988) |
| `A_PopupCarAction` | `Shared_Popups` + text menu rows | themes: glass rows, `#B3000000` focus, shake storyboard (L103-197) |

---

## Pause menu tiles

The tile grid (which tile sits in which cell on each tab, spans, commands, state-driven spans) is in
`hud-scenes.md` "A_PauseMenu.xaml (tiled pause menu)". This section covers what draws a tile.

### Anatomy of one tile

Every tile is an `FZButton` whose style is based on `H_Style_Tile` (`Global_KitParts:3574-3729`). That base style
sets the control template, a 0,0,4,4 gap (L3587), the grid size hooks for keyboard navigation (L3589-3595) and the
`TileState` visibility (L3633).

| Layer (back to front) | Element | Defined at | What it shows |
|---|---|---|---|
| Shadow | `FZMaterial#TileShadow` | `H_Template_TileButton` (`Global_KitParts:3488-3515`) L3494, style `H_Style_Tile_Shadow` (`3438-3472`) | drop shadow |
| Focus outline | `StrokeHighlightControl#StrokeHighlight` | L3498, style `H_Style_StrokeHighlight_Animated` (`547-584`) | the animated outline on the selected tile |
| Content | `ContentPresenter` | L3507; `ContentTemplate` set by the tile style (next table) | background, picture, text |
| Notification badge | `ContentControl#Breadcrumb` | L3508, style `H_Style_NotificationBadge_Tile_Button` (`2200-2210`, a `DynamicResource`) | `BindingProxy.A` of the tile (pause tiles bind it to `NotificationBadge*` page properties, e.g. L580) |

| Tile style | Content template | Background / text styles | Data |
|---|---|---|---|
| `H_Style_SingleLineTextTile` (`Global_KitParts:3940-3947`) | `H_Template_SingleLineTextTile` (`3930-3938`) | `H_Style_Tile_Background` (`3761-3813`); heading `H_Style_SingleLineTextTile_HeadingText` (`3889-3928`) | `Heading` |
| `H_Style_MultiLineTextTile` (`4003-4013`, RowSpan 2) | `H_Template_MultiLineTextTile` (`3993-4001`) | heading `H_Style_MultiLineTextTile_HeadingText` (`3949-3991`) | `Heading` |
| `H_Style_ImageTile` (`4199-4212`, ColumnSpan 2, RowSpan 8) | `H_Template_ImageTile` (`4182-4197`) | background as above + lock layers `A_Style_ImageTile_LockBackground` (`3815-3858`), `A_Style_ImageTile_LockMaterial` (`3863-3887`); heading `H_Style_ImageTile_HeadingText` (`4018-4071`), description `H_Style_ImageTile_DescriptionText` (`4099-4144`) in `H_Style_ImageTile_ContentsPanel` (`4159`) | `Heading`, `Description`, `Icon` (picture) |
| `H_Style_VideoTile` (`4320-4333`) | `H_Template_VideoTile` (`4214-4318`) | as the image tile plus `FZMediaElement#Video` (L4221) that plays while the tile is focused and unlocked (L4241-4263) | `Source` (video), `VideoWidth`, `VideoHeight`, alignments |
| `H_Style_WorldMapTile_Default` (local L176-181) | `H_Template_WorldMapTile` (L76-153): a live `MapCustomRenderElement` (L91-97, profile `ActiveMapProfile`, `MapId` default) under `Map_Vignette.png` (L99) | - | `ActiveMapProfile`, `ActiveMapRotation`, `ActiveMapView` (page) |
| `H_Style_SocialTile_Default` (local L266-271) | `H_Template_SocialTile` (L205-264), background `A_Style_SocialTile_Background` (L183-203) | - | player / convoy pictures |
| `H_Style_FestivalPassTile` (L305-309), `H_Style_SyncAndExitTile` (L344-358) | local | - | - |
| `A_Style_Button_FeaturedTile` (`Shared_FeaturedLiveTile:354-451`), Store upsell `MarketplaceFeaturedLiveTile` (L1309) | item templates by data type (`Shared_FeaturedLiveTile:148-352`, see "Templates the game picks by data type") | - | `TitleText`, `CarImageSource` / `ImageSource`, `DataItem.*` |

The picture: `H_Style_Tile_Background` sets `ImageSource` to `{Binding Icon}` when `Icon` is an image (L3792-3801),
and when there is no `Icon` it tiles `PauseMenu_Images/Hazard_Stripe_Pattern.png` across the menu
(`TransformImageToAncestorBounds.AncestorName` `PART_MenuContent`, L3780-3791). Disabled or locked tiles switch to
`GlassRoundtangle` with `H_Color_Glass_Purple_40pc` (`H_Style_Tile_Background_NoTexture`, L3731-3759). Each tile's
data is a `TileMenuDataItem` (42 in `A_PauseMenu`) or `VideoTileMenuDataItem` (4) set as the button's `DataContext`
in markup (for example L589-593).

### Tile pictures and videos (stock markup)

All pictures are entries of `media/UI/textures/data_bound/PauseMenu_Images.zip` (and `hires/...`), videos are in
`media/UI/videos/`.

| Tile (`PART_Button_*`, line) | Heading string | Picture (`.swatchbin`) | Video |
|---|---|---|---|
| Campaign_FestivalPass L491 | - | `FestivalPass_Tile` | - |
| Campaign_CampaignProgress L578 | `PauseMenu.IDS_TileTitle_CampaignProgress` | `CampaignProgress_Tile` | - |
| Campaign_GoldenPath L597 | `IDS_TileTitle_GoldenPath` | by `Grid.ColumnSpan` through `A_Converter_ColumnSpan_To_GoldenPath_Icon` (L21-24): span 1 -> `GoldenPath_Locked_Tile` (not shipped), span 2 -> `GoldenPath_Tile` | - |
| Campaign_QuitEvent L664 / RestartEvent L681 | `IDS_TileTitle_RestartEvent` | `Quit_Event` / `Restart_Event` | - |
| MyHorizon_Tombola L767 / SuperTombola L783 | `IDS_TileTitle_Tombola` / `_SuperTombola` | `Tombola_Tile` / `SuperTombola_Tile` | - |
| MyHorizon_EstateMenu L798 | `IDS_TileTitle_EstateMenu` | `EstateMenu_Tile` | - |
| MyHorizon_CustomiseCharacter L826 | `IDS_TileTitle_CustomiseCharacter` | `CustomiseCharacter_Tile` | `My_Horizon_Tab_Animation.bk2` (L837) |
| Online_HorizonOpen L867 | `IDS_TileTitle_HorizonOpen` | `HorizonOpen_Tile` | `Online_Tab_Animation.bk2` (L878) |
| Online_Rivals L887 | `IDS_TileTitle_Rivals` | `Rivals_Tile` | - |
| Online_PlayerList L935 / Convoy L951 | `IDS_TileTitle_PlayerList` / `_Convoy` | `JoinFriend_Tile` / `Convoy_Tile` | - |
| CreativeHub_Blueprints L1030 | `IDS_TileTitle_Blueprints` | `Blueprints_Tile` | `Creative_Hub_Tab_Animation.bk2` |
| Browse_Estates L1098 / Browse_Garage_Layouts L1114 | `IDS_TileTitle_Browse_Estates` / `_Garage_Layouts` | `BrowseEstates_Tile` / `BrowseGarageLayouts_Tile` | - |
| Cars_CarMastery L1151 | `IDS_TileTitle_CarMastery` | `CarMastery_Tile` | - |
| Cars_GoToAutoshow L1167 | `IDS_TileTitle_BuyCar` | `Autoshow_Tile` | - |
| Cars_TuneCar L1225 | `IDS_TileTitle_TuneCar` | `TuneCar_Tile` | - |
| Cars_MyCars L1242 | `IDS_TileTitle_MyCars` | `MyCars_Tile` | `Cars_Tab_Animation.bk2` |
| CreativeHub_MyShowroom L1004, CreativeHub_Paints L1084, Store_SeasonPass L1334 | `TiledMenus.IDS_TileTitle_MyShowroom`, `IDS_TileTitle_Paints`, `IDS_TileTitle_SeasonPass` | none in markup (image tiles; the picture comes from code, inferred) | - |

Text-only tiles (no picture): ExitToDesktop, Settings, Map (live map), MessageCenter, Badges, Stats, DroneMode,
HorizonOnline, HorizonSolo, QuickChat, Photos, Tunings, VinylGroups, PhotoMode, TreasureCars, BarnFinds,
BarnFindBlueprint, Horn, CarPacks, TreasureMap. Tab headers are `FZButton`s `PART_GROUP_*` (L428-453) with
`H_Style_TabButton` in an `FZTabButtonsSelector` `H_Style_TabBar` (L422).

### What the theme folders change in the pause menu

`A_PauseMenu.xaml` comes in 6 versions across the 12 non-Mono folders ([mod-file-matrix.md](mod-file-matrix.md) 6).
In the four that are not retired:

| Theme | Change (line numbers: stock for `VCCC-DarkMode`, `VCCC-DarkMode`'s file for the others) |
|---|---|
| `VCCC-DarkMode` | MyShowroom (L1006), Paints (L1086) and SeasonPass (L1336) switch to `H_Style_ImageTile_Glass` (added to the theme `Global_KitParts.xaml`, key at L4373); logo block inserted before L1352. Its `Global_KitParts.xaml` points the text tiles at `H_Style_Tile_Background_PlainTextGlass` (L4023 in the theme file) with white headings (hunks at stock L3930-3935, L3993-3998) |
| `VCCC-DarkMode-Silver` (= Dim's version) | a `VCCC_Style_TileDim` layer added to the map, social and image tiles (L101, L208, L281), white heading / description styles (L258-299, L326-341). `Global_KitParts.xaml` adds the dim layer to the shared image and video tile templates (base L4304-4316, style at theme L4305) and drops the lock material on one template (base L4387); `Shared_TiledMenus.xaml` dims the code-built picture tiles (`VCCC_Style_TiledDim`, L998); `Shared_FeaturedLiveTile.xaml` dims the Store featured tiles (`VCCC_Style_FeaturedDim`, L132) |
| `VCCC-DarkMode-GlassArt` | the picture is drawn over the glass with clicks passing through (L78-100, L207, L279, L326; comment "VCCC GlassArt: picture over the glass"), and an own backdrop (L383: "the paused world sharp under a dark tint; tiles blur this"); `Global_KitParts.xaml` replaces the video element of one tile template (base L4383-4435) |
| `VCCC-DarkMode-GlassArt-Chase` | GlassArt plus `VCCC_Style_TileChaseTop/Right/Bottom/Left/Settle` (theme `Global_KitParts.xaml` L3570-3674, base hunk at L3569 "a line runs round the highlighted tile, then settles into a thin border") |

---

## Options and settings

### A_OptionsMenu (the main settings screen)

`Border` `A_Style_Border_ScenePadding` (L577) > `StackPanel` (L581) > title (L588, local `H_Style_Options_Title`
L229-238) and a `DockPanel` Height 698 (L600) with, left to right:

| On screen | Element | Template / style (defined at) | Size | Data |
|---|---|---|---|---|
| Category list (left column) | `WrapListBox#CategoryList` L605 | template `H_ControlTemplate_TextMenu_Default` (`Global_KitParts:1171-1242`), container `A_Style_ListBoxItem_TextMenu_Gaps` (`Shared_TextMenus:992-1008`), item `CategoryItemTemplate` (local L30-119) | 364 wide (`A_Double_CategoryListItem_Width` L8), rows 54 | `Categories`, `SelectedCategory`, `OptionsFocus` |
| Option rows (centre) | `WrapListBox#OptionsList` L669 | template `H_ControlTemplate_TextMenu_Default`, container `A_Style_ListBoxItem_TextMenu_OptionsMenuItems` (`Shared_OptionsScreens:1008-1029`, based on `..._Gaps`); **no item template**: each row is drawn by the data template of its type (next table) | 1000 wide, rows 54 | `CurrentCategory.Options.OptionsView`, `SelectedOption` |
| Row background and focus | the container's template | `A_ControlTemplate_TextMenu_Default` (`Shared_TextMenus:617-767`): `BackgroundMaterial` white `H_Roundtangle_Outer_2px` (L661), focus colour `H_Color_HighlightedItemBg` (L730), inactive / disabled = `H_GlassRoundtangle_2px` + `H_Color_Glass_Purple_40pc` (L693-712), outline `H_Style_StrokeHighlight_Instant_TextMenu` (L671; `Global_KitParts:597-602`) | row 50 + 2 + 2 gap (`A_Double_TextMenu_Height_Default` = 50, `Shared_TextMenus:356-357`; margin 0,2,0,2 L1005) | item `IsEnabled` -> `Tag` Inactive (L1016) |
| Scroll bar | `ScrollBar` L658 | `A_Style_ScrollBar_Default` (`Global_Controls:1310`) | - | `OptionsList.ScrollWindow*` |
| Description / preview panel (right) | `ContentControl` L640 | `A_ControlTemplate_SidePanel` (`Shared_OptionsScreens:110-115`); presenters `A_Style_SidePanelPreview_Options` (L304-310), `A_Style_SidePanelDetails_Options` (L249-255), `A_Style_SidePanel_Options` (L240-247) | 364 wide | the selected option's description (`OptionsMenuItemDescription` template, `Shared_OptionsScreens:161-172`) |
| PC performance read-out under the panel | `ContentPresenter` L639 | `OptionsMenuPerformancePanel` template (`Shared_OptionsScreens:1063-1100`) | 364 wide | `FPSText`, `CPUTimingText`, `GPUTimingText`, memory bars |
| Safe-area corner markers | `Grid` L703 | local `A_Style_Grid_HUDSafeFrameIndicators` (L190-215), `A_Style_FZMaterial_HUDSafeFrameIndicator` (L217-227, 64 x 64) | - | `SafeFrameSliderOption.SafeFrame` (static) |

Option rows, by the type of the option object (`Shared_OptionsScreens.xaml`, keyless `DataTemplate`s):

| Row type | Template | What it draws | Data |
|---|---|---|---|
| `OptionsMenuSpinnerOption` | L314-356 | indent icon `H_Style_FZMaterial_ListOptionIndentIcon` (L284-312, 15 x 15), `SpinnerControl` based on `A_Style_SpinnerControl_Default` (`Shared_Spinners:287-299`), label `H_Style_Text_ListOptionLabelForAutoScroll` (L259-282) | `Title`, `Items`, `ValueIndex`, `IsEnabled` |
| `OptionsMenuSliderOption` | L358-403 | `SizedSlider` based on `A_Style_Slider_Options_Internal` (L935-971; thumb `A_Style_Thumb_OptionsSlider` L580-654, track buttons `A_Style_RepeatButton_Left/Right` L492-573), value text with 0/1/2 decimals | `Title`, `Value`, `Min`, `Max`, `Step`, `Decimals`, `SliderAudioEvent` |
| `OptionsMenuButtonOption` | L405-414 | label only (MaxWidth 370) | `Title` |
| `OptionsMenuHeaderOption` | L416-437 | green `HeaderBackground` (`H_Color_Primary_Green`, L418) with black text | `Title` |
| `OptionsMenuTextEntryOption` | L439-461 | label + right-aligned value 300 wide (`H_Style_Text_ListOptionTextValue` L177-217) | `Title`, `Value`, `EmptyValue` |
| `OptionsMenuAssistDetails` | L57-108 | assist infographic | `TotalBonus` |

### A_HUDOptions and the fixed option screens

`A_HUDOptions` has no option objects: `CommonListBox#OptionsList` (L181, 824 wide, `A_Style_ListBox_List_Default_ScrollBar`
`Shared_TextMenus:1069-1082`, container `A_Style_ListBoxItem_TextMenu_NotFocusable` `961-980`) holds 24
`SpinnerControl`s (a 25th, the speedometer option at L198, is commented out) with `A_Style_SpinnerControl_Default_InItemsList` (`Shared_Spinners:301-311`, 50 tall) and 5
`Slider`s (L190-256). The text and description of each row come from 29 local `TileMenuDataItem`s (L19-55) and the
description panel `A_Style_DescriptionPanel_Options` (`Shared_OptionsScreens:470-472`, 661 tall) bound to
`OptionsList.SelectedItem.Tag.Description` (L178). The page's `DataContext` is its `DataSource` (root attribute, L10); the lists come
from `CameraAngleOptions`, `OnOffOptions`, `UnitsOptions`, `PartyPrivacyOptions`, `DriftHeadMotionOptions`,
`HorizonPromoCarLabelOptions`, `OnlineFreeroamRewindModeOptions`, `TelemetryDataOutAddressOptions`,
`TelemetryDataOutPortOptions`. The safe-frame sliders (L218, L223) are PC only (`IsPC`) and drive the corner markers
through `HUDSafeFrameMargin` (L271); their ranges are in `hud-scenes.md` (A_HUDOptions).
`A_VideoOptions` (first boot / HDR calibration) and `A_InputOptions` (controls) use local list templates with the
same row parts (`A_Style_FZTextBlock_SpinnerTitle` `Shared_OptionsScreens:695-699`, `A_Style_FZTextBlock_SpinnerItem`
`Shared_TextMenus:1083-1108`).

### What the theme folders change in the options screens

`Shared_OptionsScreens.xaml` (+11/-7 in 10 folders; GlassArt and GlassArt-Chase differ in one value):

| Stock line | Change |
|---|---|
| L419-423 | header row: green -> `#CC000000`, text white (GlassArt: `#F2000000`) |
| L502-503, L543-544 | slider track buttons: a dark 9-tall rounded bar `#B3000000` is added and the pink fill turns white |
| L599, L603 | slider thumb: pink -> `#FF000000`, margin 2.5 |

`Shared_TextMenus.xaml` (+27/-7): the row `BackgroundMaterial` becomes `H_GlassRoundtangle_2px` (L501, L665), the
focus colour `#B3000000` (L576, L733), a focus shake storyboard (`A_StoryBoard_TextMenuDefault_Shake`, L638; trigger
L724) and a white icon (L910). GlassArt and GlassArt-Chase change five of those values again: `#8F000000` at L508, L681, L718, L730 and
`#47000000` at L556 (line numbers of the `VCCC-DarkMode` file). `tools/make_menu_nudge.py` edits this file in every theme folder (mod-file-matrix 6.1).

---

## Creative Hub and the design lists

### A_UserContentShowroom (Creative Hub)

`Border` `A_Style_Border_ScenePadding` (L410) > title (L420, width 398) > profile strip (L426, local
`A_ControlTemplate_UserProfileStrip` L323-388) > `AutoSizeCanvas#PART_SCOPE_Main` (L431). The page sets a 4 x 3
`TileMenuNavigationManager` (L11). Tiles are placed on the canvas from their grid position, not in a Grid:

| Tile kind | Style (local) | Size | Position on the canvas | Template |
|---|---|---|---|---|
| Big tiles (9) | `A_Style_Button_CreativeHubTile` L271-283 (based on `A_Style_Button_RootTile`, `Shared_TiledMenus:277-400`) | 360 x 212 (L18-19) | Left = GridX x 364 + 46, Top = GridY x 216 (L279-281; converters L266-269) | `A_ControlTemplate_IconTileWithCount` L199-264 (white `H_Style_Tile_Background_NoTexture` at L206, icon, shared / download counts) |
| Left buttons (2) | `A_Style_Button_CreativeHubTile_Left` L285-302 | 398 x 68 (L16-17) | Left = GridX x 364, Top = `BindingProxy.B` x 72 + 504 | `A_ControlTemplate_IconTile_Tile` L176-198 |

| Tile | Line | GridX, GridY | Data |
|---|---|---|---|
| Visit houses / visit estate | L432 / L444 | 0,0 / 0,2 (left buttons, B = 0 / 1) | `TileMenuDataItem` in markup, icons `CreativeHub/visit_house.png`, `visit_estate.png` |
| Blueprint, Livery, Tuning, Vinyl, Photo, Community challenge, Prop prefab, Estate, Garage layout | L455-512 | 2,0 / 3,1 / 3,0 / 3,2 / 2,2 / 2,1 / 1,0 / 1,2 / 1,1 | `DataContext` = `Collection[0..8]` (code-filled): `Heading`, `Icon`, `SharedCountValue`, `SharedCountTitle`, `DownloadCountValue`; `ThreadType`, `ThreadValue` for the creator rank (L141-169) |

Icons are entries of `media/UI/textures/data_bound/CreativeHub.zip` (15 entries: `blueprint_events`, `liveries`,
`tunes`, `vinyl_groups`, `photos`, `community_challenges`, `prop_prefab`, `estate`, `garage_layout`, `visit_house`,
`visit_estate`, `downloads`, `FollowedHeart`, `FollowedHeartShadow`, `locked`).

Themes (+66/-5): a glass tile background `A_Style_ShowroomTile_Background_Glass` (added at stock L32, used at L206
in place of the white background), white text (L56, L76, L111), `FZMaterialPresetAlphaOnly` icons (L92, L150), logo
block (L526).

### A_LoadSaveLivery (design catalogue, vinyl group catalogue, save)

`Border` `A_Style_Border_ScenePadding_Opus` (L406) > title `ContentControl_SceneTitle` (L414) + category tabs
`PART_CategoryList` (L420, `H_Style_TabBar`, `ItemsSource` `Categories`) > `WrapListBox#PART_ItemList` (L428,
`H_Style_FullScreenCarousel_TwoRows`, `Global_KitParts:4720-4727`: cell 332 x 332, height 664) and the side panel
(L434, `A_ControlTemplate_UserContent_SidePanel` `Shared_CreationScreens:272-333`, 284 wide, style
`A_Style_ControlTemplate_UserContent_SidePanel_TwoRowsCarousel` `257-260`, 656 tall; `DataContext`
`PART_ItemList.SelectedItem`).

The item template is chosen by visual state (`TypeStateGroup`, L341-397), which also sets the title:

| State | Title string | `PART_ItemList.ItemTemplate` (local) |
|---|---|---|
| `PART_LiveryCatalogState` L342 | `Livery.IDS_DesignCatalog` | `A_DataTemplate_Carousel_LockableCarItem_Livery` L218-296 |
| `PART_LiveryCatalogState_Save` L353 | `Livery.IDS_SaveDesign_Title` | same |
| `PART_LiveryGroupState` L364 | `Livery.IDS_VinylGroupCatalog` | `A_DataTemplate_Carousel_GroupCatalogVinylItem` L173-216 (also shows `InfoPanelLayerCount`) |
| `PART_LiveryGroupState_Save` L381 | `Livery.IDS_SaveLayerGroup_Title` | `A_DataTemplate_Carousel_VinylItem` L113-172 |

Because the states set `ItemTemplate` on the list, an `ItemTemplate` written on the list element is overridden as soon
as a state applies (the animation wins over the local value). The design tile binds `DisplayName`,
`UserProfile.FormattedGamertag`, `DateCreated`, `Thumbnail`, `IsReady`, `IsNewItem`, `IsOnDisc`, `IsSavingMode`,
`IsFavorite`, `CurrentLayerCount`; the side panel `DownloadCount` / like / follower rows (local
`H_Style_UserContent_SidePanelItemWithHeader_*` from L324) and `UserProfile.IsLocalPlayer`.

Themes (+125/-17): the states point at `VCCC_Scaled_*` copies of the three templates (L337-390, "VCCC rows: scaled
tiles for the page states"), the list gets `ItemWidth` 164, `ItemHeight` 164, `Height` 820 (L429) and a 0.494-scaled
tile (L432), glass name band (L241-253), side panel margin -40 (L437); `tools/make_hub_rows.py` (mod-file-matrix 6.1).

### Other Creative Hub scenes

| Scene | Item template / list | Notes |
|---|---|---|
| `A_LoadSavePhoto` | `H_Style_FullScreenCarousel` list | themes: `ItemWidth` 221 and a 0.666-scaled tile (L137-141) |
| `A_RecommendedDesigns` | `PART_ItemList` (L291) | themes: +77 lines at L291 (scaled rows), white text, glass |
| `A_LiveryVinylSelect` | `PART_ItemList`; templates from `Shared_Carousel` | 4 VCCC-Minimap `UI.zip` builds add one line `ItemsSource="{Binding VinylItems}"` (mod-file-matrix 7.1, open question 2 there) |
| `A_DesignSearch` | spinners from `Shared_Spinners` (2 keys) | - |
| `A_LoadSaveTuning` | 70 named parts, 133 bindings | not themed |
| `A_LiveryLayerSelect` | `Shared_Carousel` (4 keys) | themes: `#66000000` backgrounds, alpha-only icons, white text |

---

## Loading screen and start screen

Covered in `hud-scenes.md` ("Loading.xaml" with every visual state and target, "A_Splash.xaml" with its layout and
states) and in [mod-file-matrix.md](mod-file-matrix.md) 8 (the loose `Loading.xaml` / `A_Splash.xaml` that replace the
minimap archive's copies). Additions from this map:

- `Loading.xaml` pulls 13 keys from `Shared_LoadingScreens.xaml` (more than any other scene; the biggest other
  users are `HUDFullscreenTitleControl` 7 and `A_Splash` 3, then eight files with 1 each; `A_InitialDriveSeasonTransitionFMV`
  also names `A_Style_FZTextBlock_TransitionTitle`, but its own copy at L15 wins). `VCCC-LoadingLogo`
  and `-Silver` replace that dictionary loose (+29/-12, adding `VCCC_Color_LoadingSpinner`); the 8 minimap builds'
  `UI.zip` copies change it too (+24/-5).
- `VCCC-LoadingScreens`' `Loading.xaml` is +350/-12 lines against stock; the minimap archives' copy +6/-8.
- `A_Splash.xaml`: `VCCC-StartScreenVideo` +20/-12, `-NowPlaying` +55/-12, minimap archives +2/-3.

---

## Photo mode

`A_PhotoMode.xaml` (transition `A_UIPageTransitionManagerPreset_NoAudio_Instant`, L15). `PART_LayoutRoot` (L338)
holds three layers:

| On screen | Element | Template / style | Size / place | Data |
|---|---|---|---|---|
| Composition guides (thirds, crops, diagonals, 1:1, 4:3, 21:9, prop prefab, custom flyer) | `Grid#GuidelineOverlay` L451, states `GuidelineState_*` L454-500 | crop and diagonal overlays are textures (L509-511) | full screen | `ScreenWidth_4by3`, `ScreenHeight_21by9`, `ScreenWidth_PropPrefab`, `ScreenHeight_PropPrefab`, `*_CustomFlyer` |
| Settings list (left) | `StackPanel#CameraEffects` L567 in a LayoutRoot Grid (L564) | `FZScrollViewer` with `A_ControlTemplate_ScrollViewer_Popup_ExternalRightPosition` (`Shared_Popups:156-180`), 866 tall; preset spinner local `A_Style_ContentControl_EffectsSpinnerPreset` L170-245; rows local `A_Style_Control_Slider` L247-304 and `A_Style_Control_EffectsSpinner` L123-168 | 548 wide at 75,50 | each row's `DataContext` = one `CurrentSettings.*` object; visibility from `Vis*` page flags (L600-742) |
| Camera read-out (bottom centre) | `Grid#Grid_CameraTelemetry` L757 | glass pill `A_Style_FZMaterial_GlassPanel_Pill` (`Global_Material:557-564`) with local preset `A_GlassRoundtangle_Options_Background` (L32); text `A_Style_FZTextBlock_CameraPanelTitle` / `Value` (L106-120) | - | `CurrentSettings.Altitude`, `TelephotoMultiplier`, `Pitch`, `Yaw`, `Roll`; shown by `IsCameraPanelVisible` |
| Reticle | `Grid#FZMaterial_CameraReticle` L796 | `A_PhotoMode_Reticle_Glassmask` + `A_PhotoMode_Reticle` textures (L797-798) | 224 x 224 | hidden in custom flyer mode |
| Custom flyer preview | `Grid#CustomFlyerPreview` L803 | `A_Style_ContentControl_CampaignFlyerFront`; gradient background 480 x 708 (L813; its texture `A_PhotoMode_CustomFlyerBackground` is not shipped) | - | `CampaignSetupItem`, `VisFlyer`, `VisFlyerBackground` |
| Watermark | `Decorator#Canvas_Watermark` L821 | `PhotomodeWatermark` texture (L831) | from `WatermarkWidth/Height` and alignment | - |

Settings rows (in order, L600-742): ShutterSpeed, FocusMode, Focus, Exposure, Aperture, BokehShape, SamplingMode,
Contrast, Color, Brightness, Sepia, Vignette, Temperature, TimeOfDay, Weather, CarLights, WheelTilt, Drivers,
DriverPositions, Emotes, Crowds, Creatures, Guidelines. Page states (L342-426): `PART_InvisibleMode`,
`PART_PictureMode`, `PART_EffectsMode`, `PART_FullScreenMode`, `PART_PreSaveMode`, `PropPrefabPreSaveMode`,
`PART_WatermarkMode`. Themes (+23/-1): a render transform and an enter animation on the settings rows (L131, L161),
one state change (L409). `A_PhotoAnalysis` (themes: background `#CC000000`, L17) and `A_PhotoViewer` (24 lines) are
the gallery's viewers.

---

## World map (A_Map)

The map image is not XAML: `MapCustomRenderElement#PART_MapCustomRenderElement` (L676-683) draws the profile in
`{Binding MapProfile}` (set by code; the profiles, groups and symbolizers are in [map-roads.md](map-roads.md) and
[map-icons.md](map-icons.md), section 1 of each). The camera is `MapViewControllerInteractive#PART_ViewController`
(L672) with a style picked per track by `A_Converter_TrackToMapViewStyle` (L239-243: default, ExpansionOne,
ExpansionTwo; values in `map-roads.md` "Main map" row). Everything else is XAML:

| On screen | Element | Template / style | Data |
|---|---|---|---|
| Top bar | `PlayerBarControl#TopBar` L692 | `A_Style_PlayerBarControl_Map` (`Shared_Map:1869-1888`) | player data |
| Campaign objective card (top right) | `Control` L706 | local `H_Template_CampaignObjective` L580-662 | `CampaignProgress[0]`, `IsCollectionCampaignIntroduced` |
| Instruction prompt | `FZMaterial#InfoPrompt` L711 | `A_Style_FZMaterial_InstructionBacking` | `InstructionText` |
| "Events selected" counter (bottom right) | `Viewbox` L726 (MaxWidth 375) | `A_Style_FZMaterial_EventCounter` | `NumEventsSelected` |
| Eliminator timer | `Grid#EliminatorTimer` L746 | local styles, bar 220 wide | `TimeRemaining`, `TimeRemainingRatio` |
| Filter text | `FZMaterial` L775 (`#80000000`) | - | `SelectionFilters` |
| Hide & Seek side bar, pre-game map | L789-799 | `A_ControlTemplate_HideSeek_SideBar`; `A_Style_MapCustomRenderElement_UIMap` (`Shared_Map:1906-1910`) | `SceneEnum`, `MainMapData` |
| Upsell panel (left, 470 wide) | `DockPanel#upsell` L800 | `A_ControlTemplate_SidePanel`, `A_ControlTemplate_ContentControl_DescriptionPanel_DescriptionText` (`Shared_OptionsScreens:110`, `139`) | `UpsellMapData.Description` |
| Pin card (the card next to the cursor) | `ContentControl#Pin` L836 in `Grid#PinContainer` L834 (local `A_Style_PinContainer` L47-61) | `A_Style_ContentControl_MapPin` (`Shared_Map:1554-1830`), which holds one keyless `DataTemplate` per pin type (next section): player card L1558, car pack L1655, generic pin L1704 (top image, banner, title pill, car info, sub info, campaign progress), rare car dealership L1775; shadow `A_Style_FZMaterial_MapFloatingPanelShadow` (`1918-1925`) | `SnapContext` |
| Region panel (left) | `Grid#PART_RegionsRoot` L889 (Margin 0,205,0,0) > `DockPanel#RegionsPanel` L1084 | local sizes L895-...: panel 502 wide, top image 116 (152 drawn); stats list `A_DataTemplate_StatItem` L1030-1064 | `MapRegionContext`: `CurrentRegion.RegionName`, `TitleText`, `CurrentRegion.Stats`, `CurrentRegion.CompletionText`, `CompletionTitleText`, `Restriction`; states `PART_RegionsPanel_Disabled/Hidden/Shown` L1069-1071 |
| Button hints | `ContentControl#BottomBar` L1204 | seven local `A_Style_ControllerButtonControl_Map*` styles | - |

`Shared_Map.xaml` is replaced by every theme folder (+54/-20; Mono differs): white map pin text, `#66000000`
backgrounds (L418-777), a pin-card shake storyboard `A_StoryBoard_MapPinCard_Shake` (L8).

---

## Templates the game picks by data type

These `DataTemplate`s have a `DataType` and no key, so nothing references them by name: WPF applies the one matching
the item's type (the standard rule, inferred for this runtime from the fact that nothing else points at them). They
are invisible to a key search, so they are listed here (Spatial, Tombola and post-race ones left out; all 65 are in
`data/menu-scenes-datatype-templates.tsv`).

| Data type | Defined at | Inside | Size | Data paths it binds |
|---|---|---|---|---|
| `ActivityInfoPanelDataSource` | `Shared_ActivityInfoPanel:149-182` | - |  | `Description`, `LangStr`, `Line1`, `Line2` |
| `CreationButtonItemDataSource` | `Shared_CreationScreens:160-166` | - |  | `Title` |
| `CreationSeparatorItemDataSource` | `Shared_CreationScreens:168-172` | - |  | - |
| `BaseFeaturedLiveTileItem` | `Shared_FeaturedLiveTile:148-166` | - |  | - |
| `FeaturedPaintLiveTileItem` | `Shared_FeaturedLiveTile:168-203` | - |  | `CarImageSource`, `DataItem.LikesCount`, `TitleText`, `UserProfile.FormattedGamertag` |
| `FeaturedPhotoLiveTileItem` | `Shared_FeaturedLiveTile:205-241` | - |  | `DataItem.LikesCount`, `ImageSource`, `TitleText`, `UserProfile.FormattedGamertag` |
| `JoinFriendItem` | `Shared_FeaturedLiveTile:246-271` | - |  | `UserProfile`, `UserProfile.FormattedGamertag` |
| `FeaturedAuctionLiveTileItem` | `Shared_FeaturedLiveTile:280-352` | - |  | `CarImageSource`, `DataItem`, `DataItem.HighestBid`, `DataItem.Seller.FormattedGamertag`, `DataItem.TimeRemaining`, `TitleText` |
| `FeaturedForzaEventsLiveTileItem` | `Shared_ForzaEvents:37-74` | - |  | - |
| `MapVehicleDataSource` | `Shared_Map:1558-1653` | `A_Style_ContentControl_MapPin` | {StaticResource A_Double_MapPin_Width} x - | `CarClass`, `Description`, `PerformanceIndex`, `UserProfile`, `UserProfile.FormattedGamertag`, `UserProfile.XP` |
| `MapSIDICarPackUpsellCarLocationDataSource` | `Shared_Map:1655-1701` | `A_Style_ContentControl_MapPin` | {StaticResource A_Double_MapPin_Width} x - | `.`, `SeasonalInfo` |
| `MapPinDataSource` | `Shared_Map:1704-1773` | `A_Style_ContentControl_MapPin` |  | `.`, `CampaignProgressInfo`, `CarInfo`, `ProgressInfo`, `ScoreInfo`, `SeasonalInfo`, `SubInfo` |
| `MapRareCarDealershipLocationDataSource` | `Shared_Map:1775-1828` | `A_Style_ContentControl_MapPin` |  | `Description`, `Icon` |
| `OptionsMenuAssistDetails` | `Shared_OptionsScreens:57-108` | - |  | `TotalBonus` |
| `OptionsMenuItemDescription` | `Shared_OptionsScreens:161-172` | - |  | `LangStr`, `TextDescription` |
| `OptionsMenuSpinnerOption` | `Shared_OptionsScreens:314-356` | - |  | `IsEnabled`, `Items`, `Title`, `ValueIndex` |
| `OptionsMenuSliderOption` | `Shared_OptionsScreens:358-403` | - |  | `Decimals`, `Max`, `Min`, `SliderAudioEvent`, `Step`, `Title`, `Value` |
| `OptionsMenuButtonOption` | `Shared_OptionsScreens:405-414` | - |  | `Title` |
| `OptionsMenuHeaderOption` | `Shared_OptionsScreens:416-437` | - |  | `Title` |
| `OptionsMenuTextEntryOption` | `Shared_OptionsScreens:439-461` | - |  | `EmptyValue`, `Title`, `Value` |
| `OptionsMenuPerformancePanel` | `Shared_OptionsScreens:1063-1100` | - |  | `CPUTimingText`, `FPSText`, `FrameTimingText`, `GPUTimingText`, `IsSystemMemoryUsageOverSystemMemory`, `IsVideoMemoryUsageOverBudget`, `SystemMemoryUsageRatio`, `SystemMemoryUsageText`, `VideoMemoryUsageRatio`, `VideoMemoryUsageText` |
| `UGCLocationPosterDataSource` | `Shared_Posters:84-111` | `A_Style_ContentControl_Poster` | {StaticResource A_Double_Poster_Width} x {StaticResource A_Double_Poster_Height} | `Description`, `EstateInfo`, `Image`, `Title`, `UGCInfo`, `VisitableInfo` |
| `XAMLReward` | `Shared_RewardPreview:88-197` | - | 178 x 178 | `(local:TickerItemsControlItem.Index)`, `Rarity`, `RewardType`, `SmallThumbnail`, `Thumbnail` |

The options rows are the case that matters most for menu mods: `A_OptionsMenu`'s option list has no `ItemTemplate`,
so restyling a slider or spinner row means editing these keyless templates in `Shared_OptionsScreens.xaml`, not the
scene. The pause Store tile's featured items work the same way (`Shared_FeaturedLiveTile.xaml`), as do the world map's
pin cards (inside `A_Style_ContentControl_MapPin`).

---

## Which menu dictionaries are used where

Counted over all 262 `Scenes/Anthem` scenes and the 46 `Controls` (the 4 `Scenes/WPF` files are left out): only
dictionary-level keys count (a key inside a template's or style's own `Resources` cannot be reached from another file),
and a key counts as used by a file when that file references it directly (`{StaticResource}`, `{DynamicResource}`,
`<StaticResourceExtension>`) and does not define a key of the same name itself (its own copy wins; `A_CarSelect`, for
example, redefines six `Shared_CarSelect` keys in `Page.Resources`, L123-287). Use through another dictionary is not
counted here. Per-key lists (which scenes use `A_DataTemplate_CarSelectCarouselItem`, and so on) are in
`data/menu-scenes-users.tsv` (same rules). `Shared_LiveryMenus.xaml` (14 lines)
and `Shared_DesignSelection.xaml` (12 lines) define no keys.

| Dictionary | Keys (dictionary level) | Keys referenced by a scene or control | Scenes and controls referencing it | Most frequent users (keys used) |
|---|---|---|---|---|
| `Shared_Bars` | 81 | 13 | 204 | A_Map (5), A_CarSelect (3), A_PauseMenu (3), A_RuleTreeMenu (3), A_AuctionHouseMenuTiled (2), A_AuctionListings (2), A_BadgeSelect (2), A_BucketListBlueprintCarousel (2) |
| `Shared_CarInfoControls` | 14 | 4 | 8 | A_LoadSaveTuning (2), A_AuctionListings (1), A_CarSelect (1), A_FileOptions (1), A_RivalsSelect (1), A_SIDIViewCar (1), A_SelectUpgradePart (1), A_ViewAuction (1) |
| `Shared_CarSelect` | 115 | 27 | 19 | A_CarSelect (18), A_LoadSaveTuning (3), A_MarketplaceAddOnSelect (2), A_RecommendedDesigns (2), A_SIDIViewCar (2), A_AuctionListings (1), A_GarageDisplayCars (1), A_LoadSaveEstate (1) |
| `Shared_CarStats` | 2 | 0 | 0 |  |
| `Shared_Carousel` | 62 | 23 | 36 | A_FestivalPassScene (5), A_CharacterCustomisation (3), A_LiveryLayerSelect (3), A_CampaignCollectionRoot (2), A_CampaignRaceModeSelect (2), A_LabyrinthModeSelect (2), A_LoadSaveEstate (2), A_LoadSaveGarageLayout (2) |
| `Shared_CreationScreens` | 42 | 25 | 20 | A_PropPlacementHud (7), A_UserContentPropPrefab (7), A_LoadSavePhoto (6), A_LoadSavePropPrefab (6), A_LoadSaveEstate (5), A_LoadSaveGarageLayout (5), A_UserContentEstate (5), A_UserContentGarageLayout (5) |
| `Shared_FeaturedLiveTile` | 18 | 2 | 3 | A_PauseMenu (2), A_FestivalPassScene (1), A_PlayerInfoMessageBox (1) |
| `Shared_GarageMenus` | 32 | 21 | 11 | A_SelectUpgradePart (13), A_UpgradeCarConfirmPopup (5), A_LoadSaveTuning (4), A_SelectUpgradeArea (3), A_TuningOptions (3), A_UserContentShowroom (3), A_QuickUpgradeSelect (2), A_LiveryPaintSelect (1) |
| `Shared_GridMenus` | 37 | 8 | 4 | A_PopupGridMenuOptions (5), A_PopupGridMenuIcons (2), A_PlayerNameSelect (1), A_QuickChatPhraseSelectPopup (1) |
| `Shared_LiveTile` | 16 | 4 | 3 | A_CarSelect (4), A_FestivalPassScene (4), A_SIDIViewCar (4) |
| `Shared_LoadingScreens` | 32 | 17 | 12 | Loading (13), HUDFullscreenTitleControl (7), A_Splash (3), A_EmptySceneWithSpinner (1), A_FullScreenWaitMessageBox (1), A_InitialDriveSeasonTransitionFMV (1), A_LabyrinthSelectMenu (1), A_LoadSaveTuning (1) |
| `Shared_Map` | 153 | 11 | 5 | A_Map (8), A_IconTestMap (3), A_CampaignSetupRoot (2), A_LoadSaveRoute (2), A_RivalsSelect (2) |
| `Shared_OptionsScreens` | 57 | 28 | 29 | A_TuningOptions (12), A_OptionsMenu (4), A_PhotoMode (4), A_HUDOptions (3), A_InputOptions (3), A_LiveryMaterialReflectivity (3), A_VideoOptions (3), A_DebugThumbnailEditor (2) |
| `Shared_Popups` | 21 | 14 | 40 | A_MessageBox (6), A_PopupNetworkInfo (6), A_ActiveDeviceContentionPopup (5), A_DifficultyBoot (5), A_PopupAccountMismatch (5), A_PopupPCVideoSafetyNet (5), A_PopupSaveConflict (5), A_AuctionOptions (4) |
| `Shared_Spinners` | 18 | 12 | 14 | A_PhotoMode (6), DVRControls (4), A_LicensePlateCustomisation (3), A_SettingsPopup (3), A_ViewAuction (3), A_DesignSearch (2), A_BlueprintSettings (1), A_DebugCarRestrictionsGenerator (1) |
| `Shared_TextMenus` | 44 | 30 | 62 | A_ActiveDeviceContentionPopup (7), A_DifficultyBoot (7), A_MessageBox (7), A_PopupAccountMismatch (7), A_PopupNetworkInfo (7), A_PopupSaveConflict (7), A_TuningOptions (7), A_OnlineAdventurePlayerSettings (6) |
| `Shared_TiledMenus` | 110 | 27 | 23 | A_DestinationMenu (7), A_UserContentShowroom (6), A_HorizonOpenMenu (5), A_PopupPurchaseOptions (5), A_AuctionHouseMenuTiled (4), A_BucketListBlueprintTypeSelect (4), A_EstateMenu (4), A_FestivalPassScene (4) |

---

## Mod files that replace menu files

Every file in the template closure of the 43 scenes that a mod in `mods/` ships, as a loose file under
`mediapc/UI/...` or as a changed entry of a `mediapc/UI.zip`. "Versions" are distinct file contents; "+a/-r" are
lines added and removed against stock. A loose file replaces the archive entry of the same path per file, and a
`mediapc/UI.zip` replaces the whole stock `UI.zip` (project notes, Process Monitor capture of 2026-11-14; the
loose-over-mod-archive case is inferred, [mod-file-matrix.md](mod-file-matrix.md) 8). Retired theme folders are
included because they are still in `mods/`; [mod-file-matrix.md](mod-file-matrix.md) 6 marks which are retired (only
`VCCC-DarkMode`, `-Silver`, `-GlassArt` and `-GlassArt-Chase` are not).

| File | Menu scenes (of the 43 mapped) that use it | Shipped by |
|---|---|---|
| `Resources/Anthem/Global_Colors.xaml` | 26 | 13 theme folders, 6 versions (Glass/Glass-Light/GlassArt/Silver/Tint/Tint60/Tint75/Tint85: +54/-56 lines; DarkMode: +17/-19 lines; Dim: +16/-18 lines; GlassArt-Chase: +56/-56 lines; Mono: +10/-12 lines; Neon: +56/-58 lines); 8 VCCC-Minimap builds (UI.zip) (+3/-3 lines) |
| `Resources/Anthem/Global_Controls.xaml` | 41 | 13 theme folders, one version (+5/-4 lines); 8 VCCC-Minimap builds (UI.zip) (+1/-0 lines) |
| `Resources/Anthem/Global_Converters.xaml` | 37 | 13 theme folders, one version (+1/-1 lines) |
| `Resources/Anthem/Global_KitParts.xaml` | 37 | 13 theme folders, 13 versions (DarkMode: +190/-23 lines; Dim: +226/-28 lines; Glass: +228/-29 lines; Glass-Light: +228/-29 lines; GlassArt: +295/-82 lines; GlassArt-Chase: +429/-84 lines; Mono: +169/-25 lines; Neon: +227/-28 lines; Silver: +227/-29 lines; Tint: +228/-29 lines; Tint60: +228/-29 lines; Tint75: +228/-29 lines; Tint85: +228/-29 lines) |
| `Resources/Anthem/Global_Material.xaml` | 43 | 13 theme folders, one version (+18/-6 lines) |
| `Resources/Anthem/Global_Theme_Default.xaml` | 8 | 13 theme folders, 4 versions (Glass/Glass-Light/GlassArt/GlassArt-Chase/Silver/Tint/Tint60/Tint75/Tint85: +16/-16 lines; DarkMode/Dim: +10/-10 lines; Mono: +4/-7 lines; Neon: +16/-16 lines) |
| `Resources/Anthem/Global_Transitions.xaml` | 37 | VCCC-QuickMenus (loose) (+11/-11 lines) |
| `Resources/Anthem/Shared_Bars.xaml` | 40 | 13 theme folders, one version (+13/-4 lines) |
| `Resources/Anthem/Shared_CarSelect.xaml` | 7 | 13 theme folders, one version (+22/-3 lines) |
| `Resources/Anthem/Shared_Carousel.xaml` | 11 | 13 theme folders, one version (+28/-6 lines) |
| `Resources/Anthem/Shared_CreationScreens.xaml` | 7 | 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +81/-9 lines; Mono: +81/-11 lines) |
| `Resources/Anthem/Shared_EventBlueprints.xaml` | 5 | 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +19/-11 lines; Mono: +35/-48 lines) |
| `Resources/Anthem/Shared_FeaturedLiveTile.xaml` | 1 | 11 theme folders, 9 versions (Dim/Silver: +45/-2 lines; GlassArt/GlassArt-Chase: +107/-32 lines; Glass: +47/-2 lines; Glass-Light: +47/-2 lines; Neon: +47/-2 lines; Tint: +47/-2 lines; Tint60: +47/-2 lines; Tint75: +47/-2 lines; Tint85: +47/-2 lines); 8 VCCC-Minimap builds (UI.zip) (+35/-0 lines) |
| `Resources/Anthem/Shared_GarageMenus.xaml` | 3 | 13 theme folders, one version (+3/-3 lines) |
| `Resources/Anthem/Shared_Leaderboard.xaml` | 16 | 13 theme folders, one version (+103/-23 lines) |
| `Resources/Anthem/Shared_LoadingScreens.xaml` | 18 | VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines) |
| `Resources/Anthem/Shared_Map.xaml` | 1 | 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +54/-20 lines; Mono: +66/-53 lines) |
| `Resources/Anthem/Shared_MultiplayerLobby.xaml` | 1 | 13 theme folders, one version (+2/-1 lines) |
| `Resources/Anthem/Shared_OptionsScreens.xaml` | 15 | 13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines) |
| `Resources/Anthem/Shared_RewardPreview.xaml` | 1 | 8 VCCC-Minimap builds (UI.zip) (+2/-2 lines) |
| `Resources/Anthem/Shared_TextMenus.xaml` | 23 | 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines) |
| `Resources/Anthem/Shared_TiledMenus.xaml` | 8 | 11 theme folders, 9 versions (Dim/Silver: +18/-5 lines; GlassArt/GlassArt-Chase: +20/-5 lines; Glass: +19/-5 lines; Glass-Light: +19/-5 lines; Neon: +19/-5 lines; Tint: +19/-5 lines; Tint60: +19/-5 lines; Tint75: +19/-5 lines; Tint85: +19/-5 lines); VCCC-MonoMenus (loose) (+26/-15 lines; adds `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerLeftOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerRightOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll`) |
| `Scenes/Anthem/A_CarFilter.xaml` | 1 | 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +13/-2 lines; Mono: +13/-5 lines) |
| `Scenes/Anthem/A_CarSelect.xaml` | 1 | 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +135/-2 lines; Mono: +83/-1 lines) |
| `Scenes/Anthem/A_GarageDisplayCars.xaml` | 1 | 13 theme folders, one version (+84/-1 lines) |
| `Scenes/Anthem/A_LiveryLayerSelect.xaml` | 1 | 13 theme folders, one version (+7/-4 lines) |
| `Scenes/Anthem/A_LiveryVinylSelect.xaml` | 1 | 4 VCCC-Minimap builds (UI.zip) (+1/-0 lines) |
| `Scenes/Anthem/A_LoadSaveLivery.xaml` | 1 | 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +125/-17 lines; Mono: +94/-13 lines) |
| `Scenes/Anthem/A_LoadSavePhoto.xaml` | 1 | 12 theme folders, one version (+9/-2 lines) |
| `Scenes/Anthem/A_PauseMenu.xaml` | 1 | 13 theme folders, 7 versions (Neon/Tint/Tint60/Tint75/Tint85: +63/-13 lines; Dim/Silver: +58/-12 lines; GlassArt/GlassArt-Chase: +98/-39 lines; DarkMode: +44/-3 lines; Glass: +64/-13 lines; Glass-Light: +63/-13 lines; Mono: +8/-9 lines) |
| `Scenes/Anthem/A_PhotoAnalysis.xaml` | 1 | 13 theme folders, one version (+3/-2 lines) |
| `Scenes/Anthem/A_PhotoMode.xaml` | 1 | 13 theme folders, one version (+23/-1 lines) |
| `Scenes/Anthem/A_PopupCarAction.xaml` | 1 | 13 theme folders, one version (+19/-3 lines) |
| `Scenes/Anthem/A_RecommendedDesigns.xaml` | 1 | 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +86/-6 lines; Mono: +87/-7 lines) |
| `Scenes/Anthem/A_Splash.xaml` | 1 | 8 VCCC-Minimap builds (UI.zip) (+2/-3 lines); VCCC-StartScreenVideo (loose) (+20/-12 lines); VCCC-StartScreenVideo-NowPlaying (loose) (+55/-12 lines) |
| `Scenes/Anthem/A_TuningOptions.xaml` | 1 | 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +48/-3 lines; Mono: +7/-3 lines) |
| `Scenes/Anthem/A_UserContentShowroom.xaml` | 1 | 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +66/-5 lines; Mono: +25/-5 lines) |
| `Scenes/Anthem/Loading.xaml` | 1 | VCCC-LoadingScreens (loose) (+350/-12 lines); 8 VCCC-Minimap builds (UI.zip) (+6/-8 lines) |

Reading the table: the global dictionaries reach almost every menu (`Global_Material.xaml` is in the template closure
of all 43 mapped scenes, `Global_Controls.xaml` of 41), so a theme's `Global_*` change shows up on every screen at
once; `Shared_*` and scene files are local to the screens listed in each scene's section below.

---

## Per-scene reference (generated)

Written by `scripts/menuscenes_report.py`; do not edit by hand, rerun it (see "Regenerating"). For each scene:

- **First line**: file, size, root element, `x:Class`, page style.
- **Scene file shipped by mods**: the loose or archive copies of the scene itself, grouped by identical content.
  "Global dictionaries ..." names the `Global_*` files in its closure that mods replace (details in the table above);
  "Dictionaries this scene pulls templates from ..." does the same for `Shared_*` files.
- **Templates and styles from shared dictionaries**: every key the scene file references directly whose definition
  is a `Style`, `DataTemplate`, `ControlTemplate`, `ItemsPanelTemplate` or template selector outside the scene, with the
  winning definition (`file:first line`), its size where it states one, the attribute it is set through and the lines
  that use it. Templates reached only through other templates are in `data/menu-scenes-templates.tsv` (column `depth`).
- **Local templates and styles**: keys defined inside the scene (line range, size).
- **Element types with an implicit style**: keyless dictionary-level styles that apply to element types the scene uses
  (only types other than the very common ones are worth a look; all are listed).
- **Data paths bound in the scene file**: grouped by what they are relative to. "page" = the scene's own
  `DataContext`: the scene object itself (`RelativeSource Self`) in 38 of the 43 mapped scenes, its `DataSource`
  property in `A_HUDOptions` (root attribute, L10), and not set in markup in `A_CarSelectCarInfoLabel`, `A_InWorldCarSelect`,
  `A_InWorldCarSelectConfirm` and `A_PauseMenuEmptyScene` (set by code or inherited, inferred); "DataContext `#X.Path`" = relative to a named element's property; "ItemTemplate in ... items of
  P" = relative to one item of list `P`; "Style K" = relative to whatever element uses local style `K`; control
  state, element-to-element and explicit `Source` bindings are listed separately because they are not game data.
- **Data paths inside the shared templates**: the paths each directly used shared template binds, relative to the item
  or element it is applied to (for an `ItemTemplate`, one list item).
- **Textures and videos**: every texture or video path in the scene file and where it is shipped (`archive not
  shipped` = the archive is absent; `NOT SHIPPED` = the archive exists but has no such entry), then the textures named
  inside its `Shared_*` templates.
- **Named elements**, **Visual states** (group: states with lines), **Keyed storyboards**, **Routed events**.

### Car select and garage

#### A_CarSelect

`Scenes/Anthem/A_CarSelect.xaml`, 1154 lines. Root `<CarSelect>`, `x:Class` `ForzaUI.A_CarSelect`, page style `H_Style_ThisPage` (property element L512).

Scene file shipped by mods: 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +135/-2 lines; Mono: +83/-1 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Theme_Default`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_CarSelect` (13 theme folders, one version (+22/-3 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_MultiplayerLobby` (13 theme folders, one version (+2/-1 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | BasedOn | L16 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L616 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | BasedOn | L316 |
| `A_Style_Control_MouseRollover_Outer_All` | Style | `Global_Controls:201` |  | Style | L1127 |
| `A_Style_Control_CarClassBadge_Small` | Style | `Global_Controls:559` |  | Style | L906 |
| `A_ControlTemplate_EliminatorCarLevel_Large` | ControlTemplate | `Global_Controls:1823` | 120 x 40 | Template | L911 |
| `H_Style_Control_CreditsIcon` | Style | `Global_Controls:1971` |  | Style | L829 |
| `A_Style_ControllerButtonControl_Default` | Style | `Global_DefaultStyles:463` |  | BasedOn | L385 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L636 |
| `H_Style_Text_ScreenTitle` | Style | `Global_KitParts:151` |  | Style | L354 |
| `H_Style_TabButton_Scrolling` | Style | `Global_KitParts:2883` |  | BasedOn | L688 |
| `H_Style_TabBar_Scrolling` | Style | `Global_KitParts:3103` | 1726 x - | Style | L683 |
| `H_Style_FullScreenCarousel` | Style | `Global_KitParts:4681` | {Binding Width, RelativeSource={RelativeSource AncestorType=Page}} x {StaticResource H_Height_FullScreenCarousel} | Style | L697 |
| `H_Style_Container_GlassHighBlur_Description` | Style | `Global_Material:157` |  | Style | L1105 |
| `H_Style_Container_ScreenTitle` | Style | `Global_Material:195` | - x 50 | Style | L331 |
| `A_Style_FZMaterial_FlatPanel_FooterPanel` | Style | `Global_Material:417` |  | BasedOn | L93, L219 |
| `A_Style_Border_ScenePadding_Opus` | Style | `Global_Sizes:105` |  | Style | L664 |
| `A_Style_FZTextBlock_Body` | Style | `Global_TextStyles:169` |  | Style | L1113 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L669 |
| `A_Style_PlayerBarControl_WithTokens` | Style | `Shared_Bars:716` |  | Style | L631 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L633 |
| `A_Style_Control_DriveTrainDisplay` | Style | `Shared_CarInfoControls:230` |  | Style | L914, L917 |
| `A_Style_TextBlock_CarSelect_Cost` | Style | `Shared_CarSelect:120` |  | BasedOn | L299 |
| `A_Style_TextBlock_CarSelect_CostOrFree` | Style | `Shared_CarSelect:133` |  | BasedOn, Style | L499, L831, L843 |
| `A_Style_TextBlock_CarSelect_CapturedNotCaptured` | Style | `Shared_CarSelect:159` |  | Style | L863 |
| `A_DataTemplate_CarSelectCarouselItem` | DataTemplate | `Shared_CarSelect:927` |  | ItemTemplate | L698 |
| `H_Style_StatDivider_InfoPanel` | Style | `Shared_Carousel:1078` | - x 2 | Style | L983, L990, L997, L1004, L1011, L1018 (+6) |
| `A_Style_Tile_SelectionDots_Base` | Style | `Shared_LiveTile:115` |  | Style | L193 |
| `A_Style_Tile_SelectionDots_Selected_Base` | Style | `Shared_LiveTile:119` |  | Value | L201 |
| `A_Style_Tile_SelectionDots_Base_Outline` | Style | `Shared_LiveTile:123` |  | Style | L195 |
| `A_Style_Tile_SelectionDots_Selected_Base_Outline` | Style | `Shared_LiveTile:127` |  | Value | L200 |
| `A_Style_NetworkCountdownControl_Base` | Style | `Shared_MultiplayerLobby:108` |  | BasedOn | L78 |
| `A_ControlTemplate_SidePanelContent` | ControlTemplate | `Shared_OptionsScreens:30` |  | Template | L724 |

Local templates and styles (23): `H_Style_ThisPage` (Style L14-46), `A_Style_FZRun_CarSelect_BOLD` (Style L52-56), `A_Style_FZMaterial_RarityAndHorizonEditionBonusContainer` (Style L63-74), `A_Style_NetworkCountdownControl_CarSelectCustom` (Style L76-88), `A_Style_FZMaterial_CarSelect_CostBlock` (Style L91-121, - x 64), `A_Style_FZMaterial_CarSelect_CurrentLargeIcon` (Style L123-135), `A_Style_FZMaterial_CarSelect_CurrentLargeIcon_SecondItem` (Style L142-152), `A_Style_FZMaterial_CarSelect_CurrentLargeIconContainer` (Style L154-171, 256 x 166), `A_Style_ListBoxItem_CurrentLargeIcon` (Style L173-177), `A_Style_Control_CarSelect_CurrentLargeIconSelection` (Style L187-215, 20 x 20), `A_Style_FZMaterial_CarSelect_BackstagePassCostBlock` (Style L217-225, - x 72), `A_Style_FrameworkElement_NoDataContextIfBarnFindUnrestored` (Style L228-237), `A_Style_FrameworkElement_NoDataContextIfBarnFindUndiscovered` (Style L239-248), `A_Style_FrameworkElement_HiddenIfBarnFindUndiscovered` (Style L250-259), `A_Style_FZMaterial_UnknownManufacturerIcon` (Style L261-273), `A_Style_TextBlock_CarSelect_BarnFindStatus` (Style L298-313), `A_Style_ContentControl_ScreenTitleBlock_CarSelect` (Style L315-371), `A_Style_ControllerButtonControl_CycleBadge` (Style L383-398), `A_Style_FrameworkElement_CarSelectSidePanelContainer` (Style L401-455), `A_Style_FrameworkElement_PhotoCaptureFooterInfo` (Style L479-497), `A_Style_TextBlock_CarSelect_CostBackstagePass` (Style L499-508), `H_Style_StatName` (Style L927-937), `H_Style_StatValue` (Style L944-975).

Other local resources (16): MappingConverter 9, MultiConverter 2, NumUnitConverter 1, CornerRadius 1, FZMaterialPresetRoundtangle 1, LinearTransformConverter 1, Color 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (120 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Collection` L700, L704, `CurrentGroupIndex` L682, `CycleBadgeCommand` L628, `DetailsToggle` L11, `Groups` L681, `IsBarnFindsScene` L643, L646, L650 (+1), `SelectedItem` L699, `Title` L673, `ToggleDetailsCommand` L612, L620, `ToggleStatsCommand` L624
- DataContext `#PART_List.SelectedItem` (bound to a named element): `AccelerationRating` L993, `BackstagePassCost` L883, `BrakingRating` L1007, `CannotBeObtained` L828, `CarCreditCost` L832, `CarTokenCost` L844, `ClassID` L909, `CurbWeight` L1077, `Displacement` L1091, `EliminatorLevel` L910, L912, `EngineConfigID` L1089, L1095, `HandlingRating` L986, `HorizonEditionBonus` L794, L799, `IsBarnFindsScene` L821, L869, `IsFakeCarRecord` L723, L1102, `LaunchRating` L1000, `LocalPlayerIsHider` L804, L807, `ManufacturerIcon` L742, `OffroadRating` L1014, `PerformanceIndex` L908, `Rarity` L771, L772, L776 (+1), `SceneEnum` L773, L805, L880 (+3), `ShowCost` L819, `SimPeakPower` L1063, `SimPeakTorque` L1070, `SpeedRating` L979, `TireLevel` L1020, L1032, L1039, `WeightDistribution` L1084
- DataContext `[Ancestor:Page].SelectedItem` (relative source): `Discount` L348
- ItemContainerStyle in FZButtonsSelector#PART_ManufacturerItemsSelector L678 items of Groups: `Text` L690
- Style A_Style_ContentControl_ScreenTitleBlock_CarSelect: `IsBarnFindsScene` L321
- Style A_Style_ControllerButtonControl_CycleBadge: `SelectedItem.BarnFindState` L392, `SelectedItem.IsFakeCarRecord` L387
- Style A_Style_FZMaterial_CarSelect_CostBlock: `BlammoType` L105, `IsPhotoCaptured` L112
- Style A_Style_FZMaterial_CarSelect_CurrentLargeIcon_SecondItem: `CarBucketIcon` L145, `LocalPlayerIsHider` L149, `SceneEnum` L147
- Style A_Style_FZMaterial_RarityAndHorizonEditionBonusContainer: `HorizonEditionBonus` L68
- Style A_Style_FZMaterial_UnknownManufacturerIcon: `BarnFindState` L267
- Style A_Style_FrameworkElement_CarSelectSidePanelContainer: `BarnFindState` L444, L449, `ClassID` L417, `HorizonEditionBonus` L431, L437, `IsFakeCarRecord` L412, L429, L439, `PerformanceIndex` L419, `PowertrainID` L421, `Rarity` L423
- Style A_Style_FrameworkElement_HiddenIfBarnFindUndiscovered: `BarnFindState` L253
- Style A_Style_FrameworkElement_PhotoCaptureFooterInfo: `ShowPhotoInfo` L488
- Style A_Style_NetworkCountdownControl_CarSelectCustom: `ShowEventSetupCountdown` L82
- Style A_Style_TextBlock_CarSelect_BarnFindStatus: `BarnFindState` L302, L307, `CurrentTask` L310
- Style A_Style_TextBlock_CarSelect_CostBackstagePass: `BackstagePassCost` L505, `BackstagePurchaseLimitReached` L501, L504
- Style H_Style_ThisPage: `AnimateDetailsToggle` L18
- Style in FZTextBlock L776: `Rarity` L784
- Value in Setter L327 < Style A_Style_ContentControl_ScreenTitleBlock_CarSelect: `IsBuyCarScene` L364, `SelectedItem` L335, `SelectedItem.IsOnSale` L361
- Value in Setter L950 < Style H_Style_StatValue: `.` L958, L960, L966
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(local:ManualPassthroughProperty.Output)` L406, `(local:MultiStringFormatter.Output)` L425, `.` L1, `Content` L332, `IsSelected` L165, L198, `Tag` L490, `[Ancestor:Page].SelectedItem.Content` L355
- element-to-element (`ElementName`): `CycleBadgeRoutedEventCommand..` L656, `PART_CurrentCarLargeIconBox.SelectedIndex` L756, `PART_List.SelectedItem` L404, L708, `PART_List.SelectedItem.BarnFindState` L231, L242, `PerformancePanel.IsMouseOver` L1128, `PhotoCapturedFooterInfo.Visibility` L114, L826, `SpecialItemInfoDesc.Text` L442, `ToggleDetailsRoutedEventCommand..` L651, `ToggleStatsRoutedEventCommand..` L718
- explicit `Source`: `PART_UISceneContext : AreTokensEnabled` L835

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27
- `H_Style_FullScreenCarousel` (`Global_KitParts`): `Width` L4717
- `A_DataTemplate_CarSelectCarouselItem` (`Shared_CarSelect`): `(local:CollectionIndexer.Index)` L980, `BarnFindState` L949, L952 (+9), `BigThumbnail` L941, L948 (+1), `BlammoType` L1070, L1456 (+1), `CarBucketIcon` L1352, `ClassID` L1253, `DiscoveryState` L960, L966 (+1), `DisplayName` L1381, `EliminatorLevel` L1254, L1256 (+4), `HasPreset` L1215, `HideDefaultThumbnail` L943, `IsBarnFindsScene` L947, `IsBuyCarScene` L1468, `IsCurrent` L1011, `IsCurrentlySelected` L1059, `IsDLC` L1050, L1095, `IsFakeCarRecord` L994, L1089 (+5), `IsFavorite` L1053, `IsFree` L1477, `IsHorizonPromoScene` L1086, `IsLocked` L1002, L1226 (+2), `IsLost` L1420, `IsNew` L1022, `IsOwned` L1079, L1092, `IsPhotoCaptured` L1047, L1098, `IsRecommended` L1268, L1278 (+1), `IsTreasureCarScene` L959, L1208, `IsVoucher` L1063, `IsWarning` L1066, `LocalPlayerIsHider` L938, L1271 (+1), `LostCar` L1426, `MakeName` L1387, `Name` L1370, `PerformanceIndex` L1252, `PowertrainID` L1210, `Rarity` L1260, L1261 (+2), `SceneEnum` L940, L1249 (+4), `ShowPhotoInfo` L1275, L1447, `Tag` L1003, `TireLevel` L1219, L1222, `Year` L1384
- `A_Style_TextBlock_CarSelect_CapturedNotCaptured` (`Shared_CarSelect`): `IsPhotoCaptured` L168
- `A_ControlTemplate_EliminatorCarLevel_Large` (`Global_Controls`): `EliminatorLevel` L1829, L1847
- `A_Style_Control_DriveTrainDisplay` (`Shared_CarInfoControls`): `PowertrainID` L232

Textures and videos named in the scene file (10 references, 10 files): `media/UI/textures/data_bound/Hide_Seek.zip : Car_Selection/seeker_car_icon.swatchbin` L138, `media/UI/textures/data_bound/Hide_Seek.zip : Car_Selection/hider_car_icon.swatchbin` L139, `media/UI/textures/data_bound/Rare_Car_Dealership.zip : Backstage_Pattern.swatchbin` L221, `media/UI/textures/Anthem.zip : Icons/Titles/SteeringWheel.swatchbin` L319, `media/UI/textures/Anthem.zip : Icons/Titles/BarnFinds.swatchbin` L324, `media/UI/textures/data_bound/SeeItDriveIt.zip : Aftermarket/Sale_Sticker.swatchbin` L337, `media/UI/textures/data_bound/UI_Symbols.zip : BarnFind_UnknownManufacturer.swatchbin` L748, `media/UI/textures/data_bound/Anthem.zip : CarSelect/Token_CarSelect.swatchbin` L836, `media/UI/textures/data_bound/Promo.zip : Car_Collection/CarSelectDescription_CameraIcon.swatchbin` L856, `media/UI/textures/data_bound/Rare_Car_Dealership.zip : Backstage_Currency_Box_Large.swatchbin` L882.

Textures named inside its shared templates (`Shared_*` only; 29 files): `media/UI/textures/Anthem.zip : A_Current.swatchbin` (Shared_CarSelect:1016), `media/UI/textures/data_bound/UI_Symbols.zip : BarnFind_Stopwatch.swatchbin` (Shared_CarSelect:1039), `media/UI/textures/data_bound/Promo.zip : Car_Collection/Carousel_CameraIcon.swatchbin` (Shared_CarSelect:1045, Shared_CarSelect:1096), `media/UI/textures/Anthem.zip : A_DLC.swatchbin` (Shared_CarSelect:1048, Shared_CarSelect:1093), `media/UI/textures/Anthem.zip : A_Star.swatchbin` (Shared_CarSelect:1051), `media/UI/textures/Anthem.zip : A_SnowParts.swatchbin` (Shared_CarSelect:1054), `media/UI/textures/Anthem.zip : A_Tick.swatchbin` (Shared_CarSelect:1057), `media/UI/textures/Anthem.zip : A_Voucher.swatchbin` (Shared_CarSelect:1061), `media/UI/textures/Anthem.zip : A_Garage.swatchbin` (Shared_CarSelect:1090), `media/UI/textures/data_bound/Drivetrain_Icons.zip : Drivetrain_NULL.swatchbin` (Shared_CarInfoControls:163, Shared_CarInfoControls:183 +1), `media/UI/textures/data_bound/Hide_Seek.zip : Car_Selection/hider_base.swatchbin` (Shared_CarSelect:59), `media/UI/textures/data_bound/Hide_Seek.zip : Car_Selection/seeker_base.swatchbin` (Shared_CarSelect:60), `media/UI/textures/data_bound/SeeItDriveIt.zip : TreasureCars/UnknownTreasureCarIcon.swatchbin` (Shared_CarSelect:737), `media/UI/textures/data_bound/SeeItDriveIt.zip : TreasureCars/MagnifyingGlassIcon.swatchbin` (Shared_CarSelect:779), `media/UI/textures/data_bound/SeeItDriveIt.zip : TreasureCars/FoundTreasureCarIcon.swatchbin` (Shared_CarSelect:833), `media/UI/textures/data_bound/SeeItDriveIt.zip : TreasureCars/CollectedTreasureCarIcon.swatchbin` (Shared_CarSelect:841), `media/UI/textures/data_bound/Anthem.zip : CarSelect/Forza_Edition_BG.swatchbin` (Shared_CarSelect:870), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_1.swatchbin` (Shared_Eliminator:90), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_2.swatchbin` (Shared_Eliminator:91), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_3.swatchbin` (Shared_Eliminator:92), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_4.swatchbin` (Shared_Eliminator:93), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_5.swatchbin` (Shared_Eliminator:94), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_6.swatchbin` (Shared_Eliminator:95), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_7.swatchbin` (Shared_Eliminator:96), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_8.swatchbin` (Shared_Eliminator:97), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_9.swatchbin` (Shared_Eliminator:98), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_10.swatchbin` (Shared_Eliminator:99), `media/UI/textures/Anthem.zip : Icons/Timer_Countdown.swatchbin` (Shared_MultiplayerLobby:78), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (46; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L517), `PART_CarStatsPerfBars` (VisualState L520), `PART_CarStatsPerfStats` (VisualState L539), `PART_ViewCarVisualState` (VisualState L560), `PART_ViewCarSaleVisualState` (VisualState L561), `PART_BuyCarButtonVisualState` (VisualState L562), `PART_AllCarsButtonVisualState` (VisualState L571), `PART_RentalCarsButtonVisualState` (VisualState L580), `PART_BorrowLeadersCarButtonVisualState` (VisualState L589), `PART_LoyaltyRewardVisualState` (VisualState L598), `PART_DefaultBackgroundVisualState` (VisualState L609), `PART_HelpPanel` (ControllerButtonPanel L635), `PART_ManufacturerItemsSelector` (FZButtonsSelector L678), `PART_List` (WrapListBox L697), `PART_CurrentCarLargeIconBox` (CommonListBox L732), `InnerFilling` (FZMaterial L192), `OutlineStroke` (FZMaterial L194), `TextBacking` (FZMaterial L330), `DiscountPriceSign` (FZMaterial L336), `RightPanelContentStateGroup` (VisualStateGroup L519), `SpecialSelectionVisualStateGroup` (VisualStateGroup L559), `BackgroundVisualStateGroup` (VisualStateGroup L608), `details_toggle_input` (PageInputHandler L612), `DefaultBackground` (Control L615), `ToggleDetailsRoutedEventCommand` (RoutedEventCommand L618), `ToggleStatsRoutedEventCommand` (RoutedEventCommand L622), `CycleBadgeRoutedEventCommand` (RoutedEventCommand L626), `TopBar` (PlayerBarControl L631), `BottomBar` (ContentControl L633), `Frame` (Decorator L666), `TitleBlock` (ContentControl L673), `PerformancePanel` (Grid L715), `PerformanceInfo` (DockPanel L722), `CurrentSelectionInCarLargeIconBox` (CommonListBox L755), `FooterBox` (FZMaterial L816), `CreditsCostBlock` (FZTextBlock L830), `TokensCostBlock` (DockPanel L833), `PhotoCapturedFooterInfo` (StackPanel L850), `PromoPhotoCapturedBlock` (DockPanel L855), `BackstagePassFooterBox` (FZMaterial L877), `DriveTrainBackground` (FZMaterial L895), `PerformanceStatsBackground` (FZMaterial L922), `PerformanceBars` (Grid L939), `text` (FZTextBlock L953), `PerformanceStats` (Grid L1043), `SpecialItemInfoDesc` (FZTextBlock L1113).

Visual states: RightPanelContentStateGroup (L519): PART_CarStatsPerfBars L520, PART_CarStatsPerfStats L539; SpecialSelectionVisualStateGroup (L559): PART_ViewCarVisualState L560, PART_ViewCarSaleVisualState L561, PART_BuyCarButtonVisualState L562, PART_AllCarsButtonVisualState L571, PART_RentalCarsButtonVisualState L580, PART_BorrowLeadersCarButtonVisualState L589, PART_LoyaltyRewardVisualState L598; BackgroundVisualStateGroup (L608): PART_DefaultBackgroundVisualState L609.

Routed events used by triggers: `UIElement.MouseLeftButtonDown`.

#### A_CarFilter

`Scenes/Anthem/A_CarFilter.xaml`, 363 lines. Root `<PopupCarFilter>`, `x:Class` `ForzaUI.Scenes.Anthem.A_CarFilter`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +13/-2 lines; Mono: +13/-5 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Theme_Default`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L4 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L327 |
| `A_Style_Control_Checkbox` | Style | `Global_Controls:475` | 24 x 24 | Style | L255 |
| `A_Style_FZTextBlock_OptionText` | Style | `Global_Controls:571` |  | Style | L243 |
| `A_Style_FZMaterial_FlatPanel_HeaderPill_Green` | Style | `Global_Material:472` |  | Style | L195 |
| `A_Style_FZMaterial_Popup_Background` | Style | `Global_Material:1040` |  | Style | L316 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L331 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L337 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L321 |
| `A_Style_ContentControl_PopupTitleBlock` | Style | `Shared_Popups:69` | {StaticResource A_Double_Default_TitleBlock_Width} x - | Style | L341 |
| `A_ControlTemplate_ScrollViewer_Popup_ExternalRightPosition` | ControlTemplate | `Shared_Popups:156` |  | Template | L287 |
| `A_Style_ListBoxItem_TextMenu_Default` | Style | `Shared_TextMenus:947` |  | BasedOn | L178 |
| `A_Style_ListBox_TextMenu_Default` | Style | `Shared_TextMenus:981` |  | Style | L348 |

Local templates and styles (4): `A_Style_FZMaterial_FilterIcon` (Style L117-175, 42 x 42), `A_Style_ListBoxItem_CarFilterItem` (Style L176-210), `A_DataTemplate_ListBoxItem_CarFilterItem` (DataTemplate L231-280, - x {Binding CategoryIconSet, RelativeSource={RelativeSource AncestorType=Page}, Converter={StaticResource A_Converter_CategoryIconSetToListBoxItemHeight}}), `A_Template_ListBox_FilterPopup` (ControlTemplate L281-305).

Other local resources (6): MappingConverter 3, Double 3.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (28 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `CategoryIconSet` L352, `Collection` L351, `SelectedItem` L354, `Title` L340
- DataTemplate A_DataTemplate_ListBoxItem_CarFilterItem: `CategoryIconSet` L235, `IsToggle` L250, L264, `Text` L242, `Value` L256
- Style A_Style_FZMaterial_FilterIcon: `ActiveTrack` L150, `Category` L153, L161, `CategoryIconSet` L146, L164
- Style A_Style_ListBoxItem_CarFilterItem: `IsToggle` L182
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(ScrollViewer.VerticalScrollBarVisibility)` L291, `(local:FZScrollViewer.IsAtBottom)` L293, `(local:FZScrollViewer.IsAtTop)` L292, `(local:MultiStringFormatter.Output)` L128, `.` L5, `Focusable` L197, L261, `IsKeyboardFocused` L199, `IsSelected` L167, `SelectedItem.Text` L357
- element-to-element (`ElementName`): `MainContent.ActualHeight` L318, `MainContent.ActualWidth` L317, `PART_Menu.SelectedItem.CategoryName` L345

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZMaterial_Popup_Background` (`Global_Material`): `MovingBackgrounds` L1054, L1074

Named elements (8; `PART_` names are looked up by code, inferred from the WPF convention): `PART_DefaultHelpPanel` (ContentControl L322), `PART_Menu` (CommonListBox L346), `Presenter` (ContentPresenter L196), `ItemContainer` (Grid L233), `Text` (FZTextBlock L240), `CheckBox` (Control L252), `BottomBar` (ContentControl L319), `MainContent` (StackPanel L333).

#### A_CarSelectCarInfoLabel

`Scenes/Anthem/A_CarSelectCarInfoLabel.xaml`, 254 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_CarSelectCarInfoLabel`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_Material`, `Global_Theme_Default`.

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ContentControl_AnimatedTagSlideFromBottom` | Style | `Global_Controls:1139` |  | Style | L195 |
| `A_Style_ContentControl_AnimatedTagSlideFromTop` | Style | `Global_Controls:1180` |  | Style | L228 |
| `A_Style_ControllerButtonControl_Standalone` | Style | `Global_DefaultStyles:512` |  | Style | L240 |
| `A_Style_FZTextBlock_HorizonB` | Style | `Global_TextStyles:66` |  | BasedOn | L13 |

Local templates and styles (5): `A_Style_FZTextBlock_Base` (Style L13-22), `A_Style_Manufactur_Icon_Texture` (Style L69-75, {Binding MfrId, Converter={StaticResource A_MappingConverter_Override_Logo_Width}, FallbackValue=160} x {Binding MfrId, Converter={StaticResource A_MappingConverter_Override_Logo_Height}, FallbackValue=160}), `A_Style_FZTextBlock_CarName_Mfr` (Style L77-80), `A_Style_FZTextBlock_CarName` (Style L82-85), `A_Style_FZTextBlock_InstructionText` (Style L87-89).

Other local resources (18): MappingConverter 7, UIStoryboard 5, Boolean 2, MultiConverter 2, ExponentialEase 1, FZMaterialPresetRoundtangle 1.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (12 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `MfrId` L225, `ModelId` L208, L230, `NameLine1` L203, `NameLine2` L207
- Style A_Style_FZTextBlock_CarName_Mfr: `MfrId` L79
- Style A_Style_Manufactur_Icon_Texture: `MfrId` L70, L73, L74, `MfrLogo` L71
- element-to-element (`ElementName`): `CarInfoContainer.ActualWidth` L219
- explicit `Source`: `PART_UISceneContext : LangStr` L198

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90

Textures and videos named in the scene file (2 references, 1 files): `media/UI/textures/Anthem.zip : Gradients/PreEventShadow.swatchbin` L206, L243.

Named elements (13; `PART_` names are looked up by code, inferred from the WPF convention): `PART_FrameworkElement_LayoutRoot` (Grid L147), `PART_Hidden` (VisualState L159), `PART_Focused` (VisualState L166), `PART_Unfocused` (VisualState L170), `GeneralStates` (VisualStateGroup L149), `ContainerGrid` (Grid L185), `TagSlideCarInfo` (ContentControl L195), `CarInfoContainer` (StackPanel L198), `MfrLogoImage` (FZMaterial L199), `LineDivide` (Decorator L218), `TagSlideInstruction` (ContentControl L228), `Instruction` (StackPanel L231), `CarSelectInfoAppearAudioEvent` (AudioEvent L252).

Visual states: GeneralStates (L149): PART_Hidden L159, PART_Focused L166, PART_Unfocused L170.

#### A_InWorldCarSelect

`Scenes/Anthem/A_InWorldCarSelect.xaml`, 142 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_InWorldCarSelect`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Theme_Default`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L110 |
| `A_Style_Border_ScenePadding` | Style | `Global_Sizes:93` |  | Style | L119 |
| `A_Style_FZTextBlock_HorizonC` | Style | `Global_TextStyles:73` |  | BasedOn | L65 |
| `A_Style_FZTextBlock_HorizonD` | Style | `Global_TextStyles:80` |  | BasedOn | L60 |
| `A_Style_FZTextBlock_Heading_Minimum` | Style | `Global_TextStyles:162` |  | Style | L27 |
| `A_Style_FrameworkElement_FadeOnlyTransition_0` | Style | `Global_Transitions:436` |  | Style | L120, L129 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L107 |
| `A_ControlTemplate_InWorldScrollWidget` | ControlTemplate | `Shared_Carousel:625` |  | Template | L133 |

Local templates and styles (5): `A_Style_ListBoxItem_CarListItem` (Style L20-47), `A_Style_ListBox_CarList` (Style L49-58), `A_Style_FZTextblock_TimerDescriptionText` (Style L60-64), `A_Style_FZTextblock_Timer_Text` (Style L65-68), `A_ControlTemplate_Countdown_Timer` (ControlTemplate L72-100).

Other local resources (2): StringVisConverter 1, UIStoryboard 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (8 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `CarItems` L123, `IsControllerActiveInput` L115
- ControlTemplate A_ControlTemplate_Countdown_Timer: `SelectTimeoutMessage` L85, `ShowTimeoutMessage` L94, `TimeRemainingString` L88
- Value in Setter L21 < Style A_Style_ListBoxItem_CarListItem: `PlayerName` L26
- element-to-element (`ElementName`): `PART_CarList..` L134
- explicit `Source`: `PART_UISceneContext : IsE3Sled` L138

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_ControlTemplate_InWorldScrollWidget` (`Shared_Carousel`): `CanSelectNext` L688, `CanSelectPrev` L677, `IsControllerActiveInput` L647, `Items.Count` L665, `ScrollPageNextCommand` L687, `ScrollPagePrevCommand` L676, `SelectedIndex` L657

Textures named inside its shared templates (`Shared_*` only; 2 files): `media/UI/textures/Anthem.zip : Icons/scroll_page_arrow_left.swatchbin` (Shared_Carousel:679), `media/UI/textures/Anthem.zip : Icons/scroll_page_arrow_right.swatchbin` (Shared_Carousel:690).

Named elements (7; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L105), `PART_HelpPanel` (ControllerButtonPanel L109), `PART_CarList` (CommonListBox L123), `ItemBackground` (FZMaterial L25), `TimerDecorator` (Decorator L82), `BottomBar` (ContentControl L107), `CarControlWidget` (Control L132).

Routed events used by triggers: `Selector.Selected`.

#### A_InWorldCarSelectConfirm

`Scenes/Anthem/A_InWorldCarSelectConfirm.xaml`, 22 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_InWorldCarSelectConfirm`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Material`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L16 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L14 |

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90

Named elements (3; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L12), `PART_DefaultHelpPanel` (ContentControl L15), `BottomBar` (ContentControl L14).

#### A_CarDetails

`Scenes/Anthem/A_CarDetails.xaml`, 207 lines. Root `<Page>`, `x:Class` `ForzaUI.A_CarDetails`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L2 |
| `A_Style_FZTextBlock_IconBarText` | Style | `Global_Controls:173` |  | BasedOn | L24, L56, L109 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L148 |
| `A_Style_FZMaterial_FlatPanel_Base` | Style | `Global_Material:410` |  | BasedOn | L61 |
| `A_Style_Border_ScenePadding` | Style | `Global_Sizes:93` |  | Style | L155 |
| `A_Style_FrameworkElement_FadeOnlyTransition_0` | Style | `Global_Transitions:436` |  | Style | L158 |
| `A_Style_PlayerBarControl_WithTokens` | Style | `Shared_Bars:716` |  | Style | L144 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L146 |

Local templates and styles (8): `A_Style_FZTextBlock_Sales` (Style L23-28), `A_Style_IconValueBar_SaleIcon` (Style L30-50), `A_Style_IconValueBar` (Style L52-104), `A_Style_FZTextBlock_IconValueBar` (Style L55-59), `A_Style_IconBackground` (Style L60-68, 300 x -), `A_Style_IconColor` (Style L69-72), `A_Style_IconValueBar_FreeConditional` (Style L107-118), `A_Style_IconValueBar_Tokens` (Style L121-127).

Other local resources (2): CornerRadius 1, FZMaterialPresetRoundtangle 1.

Element types with an implicit (keyless) style: `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (19 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `.` L1
- DataContext `[x:Static .Self]..` (relative source): `CarCreditCost` L169, L187, `CarTokenCost` L176, L193, `DiscountPercentage` L199, `OriginalCreditCost` L171, `OriginalTokenCost` L178, `ShowCost` L157
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(BindingProxy.B)` L97, `(local:BindingProxy.A)` L112, `Tag` L41, L58, L110
- element-to-element (`ElementName`): `RetailPrice.ActualWidth` L95, `SaleRow.Visibility` L170, L177
- explicit `Source`: `PART_UISceneContext : AreTokensEnabled` L174, L191

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90

Textures and videos named in the scene file (4 references, 4 files): `media/UI/textures/Anthem.zip : Icons/Garage/Discount_Tag_End_1.swatchbin` L37, `media/UI/textures/Anthem.zip : Icons/Garage/Discount_Tag_Middle.swatchbin` L39, `media/UI/textures/Anthem.zip : Icons/Garage/Discount_Tag_End_2.swatchbin` L44, `media/UI/textures/Anthem.zip : Icons/Garage/Tokens_Icon.swatchbin` L124.

Textures named inside its shared templates (`Shared_*` only; 1 files): `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (17; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L132), `PART_OnSale` (VisualState L135), `PART_DefaultHelpPanel` (ContentControl L148), `Page` (Page L1), `RetailPrice` (FZTextBlock L88), `DashedCredit` (FZMaterial L91), `Price` (VisualStateGroup L134), `TopBar` (PlayerBarControl L144), `BottomBar` (ContentControl L146), `Costs` (Grid L156), `CreditBlock` (Grid L166), `CreditCost` (Control L167), `TokenBlock` (Grid L174), `SaleRow` (StackPanel L183), `DiscountedCreditBlock` (Decorator L185), `DiscountedTokenBlock` (Decorator L190), `DiscountBlock` (Decorator L196).

Visual states: Price (L134): PART_OnSale L135.

#### A_GarageMenu

`Scenes/Anthem/A_GarageMenu.xaml`, 113 lines. Root `<EstateMenu>`, `x:Class` `ForzaUI.A_GarageMenu`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)); `Shared_TiledMenus` (11 theme folders, 9 versions (Dim/Silver: +18/-5 lines; GlassArt/GlassArt-Chase: +20/-5 lines; Glass: +19/-5 lines; Glass-Light: +19/-5 lines; Neon: +19/-5 lines; Tint: +19/-5 lines; Tint60: +19/-5 lines; Tint75: +19/-5 lines; Tint85: +19/-5 lines); VCCC-MonoMenus (loose) (+26/-15 lines; adds `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerLeftOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerRightOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll`)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L4 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L28 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L35 |
| `A_Style_FrameworkElement_TiledMenuTransition_0` | Style | `Global_Transitions:458` |  | Style | L37 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L23 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L25 |
| `A_ControlTemplate_PatternedBackground` | ControlTemplate | `Shared_TiledMenus:1210` |  | Template | L21 |
| `A_Style_ContentControl_ScreenTitleBlock_Tile_TextMenu` | Style | `Shared_TiledMenus:1262` | 370 x - | Style | L39 |
| `A_Style_Grid_Tiled_TextMenu` | Style | `Shared_TiledMenus:1271` | 370 x auto | Style | L44 |
| `A_Style_FZButton_Tiled_TextMenu` | Style | `Shared_TiledMenus:1280` | - x 50 | Style | L55, L67, L79, L90, L100 |

Other local resources (1): MappingConverter 1.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553).

Data paths bound in the scene file (7 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `BrowseCommunityGaragesCommand` L81, `EditGarageInfoCommand` L57, `EditGarageInfoCommand.DeniedCommand` L58, `EmptyGarageLayoutCommand` L102, `ManageGaragesCommand` L69, `ResetGarageLayoutCommand` L92
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L5

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90

Textures named inside its shared templates (`Shared_*` only; 4 files): `media/UI/textures/data_bound/DestinationMenu.zip : Pattern_Background.swatchbin` (Shared_TiledMenus:1216), `media/UI/textures/data_bound/DestinationMenu.zip : gradient_strip.swatchbin` (Shared_TiledMenus:1219), `media/UI/textures/Anthem.zip : Icons/TiledMenus/SlotMenu/Locked.swatchbin` (Shared_TiledMenus:1169), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (10; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L19), `PART_HelpPanel` (ControllerButtonPanel L27), `PART_MenuContent` (Decorator L41), `PART_EditGarageInfo` (FZButton L53), `PART_ManageYourGarages` (FZButton L65), `PART_BrowseCommunityGarages` (FZButton L77), `PART_ResetGarage` (FZButton L88), `PART_EmptyGarage` (FZButton L98), `TopBar` (PlayerBarControl L23), `BottomBar` (ContentControl L25).

#### A_GarageOptions

`Scenes/Anthem/A_GarageOptions.xaml`, 134 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_GarageOptions`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_CreationScreens` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +81/-9 lines; Mono: +81/-11 lines)); `Shared_EventBlueprints` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +19/-11 lines; Mono: +35/-48 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)); `Shared_TiledMenus` (11 theme folders, 9 versions (Dim/Silver: +18/-5 lines; GlassArt/GlassArt-Chase: +20/-5 lines; Glass: +19/-5 lines; Glass-Light: +19/-5 lines; Neon: +19/-5 lines; Tint: +19/-5 lines; Tint60: +19/-5 lines; Tint75: +19/-5 lines; Tint85: +19/-5 lines); VCCC-MonoMenus (loose) (+26/-15 lines; adds `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerLeftOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerRightOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll`)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L84 |
| `A_Style_FZMaterial_Popup_Background` | Style | `Global_Material:1040` |  | Style | L76 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L88 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L93 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L80 |
| `H_Style_FZMaterial_Button_Icon` | Style | `Shared_CreationScreens:101` | 40 x 40 | Style | L58 |
| `A_Style_ListBoxItem_Creation_Button_Text` | Style | `Shared_CreationScreens:147` |  | Style | L60 |
| `A_Style_Carousel_Creation_ButtonList` | Style | `Shared_CreationScreens:178` |  | Style | L107 |
| `A_Style_Control_CampaignFlyer` | Style | `Shared_EventBlueprints:2232` |  | Style | L101 |
| `A_Style_ContentControl_PopupTitleBlock` | Style | `Shared_Popups:69` | {StaticResource A_Double_Default_TitleBlock_Width} x - | Style | L95 |
| `A_Style_ContentControl_PopupContentBlock` | Style | `Shared_Popups:106` |  | Style | L111 |
| `A_Style_ContentControl_Text_Badge` | Style | `Shared_TiledMenus:1117` |  | Style | L61 |

Local templates and styles (5): `H_Style_Text_Description_Body` (Style L19-29), `H_Style_Text_AdditionalInfo_Title` (Style L31-37), `H_Style_Text_AdditionalInfo_Entry` (Style L38-44), `A_Style_FZMaterial_Tiled_Notification_Background` (Style L48-50), `A_Style_FZMaterial_Tiled_Notification_Text` (Style L51-54).

Other local resources (1): Double 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (13 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Description` L114, `Items` L108, `Poster` L100, `PublishedDate` L124, L125, `SelectedItem` L109
- Resources in Page L1: `IsVisitorPermissionButton` L66, `Title` L60
- Style A_Style_FZMaterial_Tiled_Notification_Background: `IsGarageOpenForVisits` L49
- Style A_Style_FZMaterial_Tiled_Notification_Text: `IsGarageOpenForVisits` L52, L53
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L10
- element-to-element (`ElementName`): `PublishedDateText.Visibility` L120

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `H_Style_FZMaterial_Button_Icon` (`Shared_CreationScreens`): `Command.DeniedCommand` L125, L131 (+1), `LockedIcon` L134, L141, `SelectedIcon` L113, `ShouldShowIcon` L110, L117 (+1), `UnselectedIcon` L120
- `A_Style_ListBoxItem_Creation_Button_Text` (`Shared_CreationScreens`): `Command.DeniedCommand` L151
- `A_Style_FZMaterial_Popup_Background` (`Global_Material`): `MovingBackgrounds` L1054, L1074

Named elements (6; `PART_` names are looked up by code, inferred from the WPF convention): `PART_DefaultHelpPanel` (ContentControl L81), `PART_Flyer` (ContentControl L99), `Badge` (ContentControl L61), `BottomBar` (ContentControl L79), `MainContent` (StackPanel L90), `PublishedDateText` (FZTextBlock L122).

#### A_GarageInfo

`Scenes/Anthem/A_GarageInfo.xaml`, 89 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_GarageInfo`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_CreationScreens` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +81/-9 lines; Mono: +81/-11 lines)); `Shared_EventBlueprints` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +19/-11 lines; Mono: +35/-48 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)); `Shared_TiledMenus` (11 theme folders, 9 versions (Dim/Silver: +18/-5 lines; GlassArt/GlassArt-Chase: +20/-5 lines; Glass: +19/-5 lines; Glass-Light: +19/-5 lines; Neon: +19/-5 lines; Tint: +19/-5 lines; Tint60: +19/-5 lines; Tint75: +19/-5 lines; Tint85: +19/-5 lines); VCCC-MonoMenus (loose) (+26/-15 lines; adds `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerLeftOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerRightOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll`)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L34 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L55 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L43 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L47 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L53 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L39 |
| `A_Style_Carousel_Creation_ButtonList` | Style | `Shared_CreationScreens:178` |  | Style | L76 |
| `A_Style_Control_CampaignFlyer` | Style | `Shared_EventBlueprints:2232` |  | Style | L62 |
| `A_Style_Event_UGCLocation_FlyerPopup` | Style | `Shared_EventBlueprints:3117` | 317 x - | Style | L71 |
| `A_Style_ContentControl_PopupContentBlock` | Style | `Shared_Popups:106` |  | Style | L80 |

Local templates and styles (1): `H_Style_Text_Description_Body` (Style L18-28).

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (8 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `BackgroundEnabled` L36, `Items` L77, `Poster` L61, L72, `Poster.Show` L67, `SelectedItem` L78, `SelectedItem.Description` L82
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L10

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27

Textures named inside its shared templates (`Shared_*` only; 9 files): `media/UI/textures/data_bound/Event_Blueprint.zip : Date_Published.swatchbin` (Shared_EventBlueprints:2978), `media/UI/textures/data_bound/Event_Blueprint.zip : AdditionalInfo/Arrows.swatchbin` (Shared_EventBlueprints:2526), `media/UI/textures/data_bound/Event_Blueprint.zip : EventBorderIcons/Horizon_Mexico.swatchbin` (Shared_EventBlueprints:524), `media/UI/textures/data_bound/Event_Blueprint.zip : EventBorderIcons/Horizon_Apex.swatchbin` (Shared_EventBlueprints:526), `media/UI/textures/data_bound/Event_Blueprint.zip : EventBorderIcons/Horizon_Wilds.swatchbin` (Shared_EventBlueprints:528), `media/UI/textures/data_bound/Event_Blueprint.zip : EventBorderIcons/Horizon_Baja.swatchbin` (Shared_EventBlueprints:530), `media/UI/textures/data_bound/Event_Blueprint.zip : EventBorderIcons/Horizon_StreetScene.swatchbin` (Shared_EventBlueprints:532), `media/UI/textures/data_bound/Event_Blueprint.zip : EventBorderIcons/Horizon_Spectrum.swatchbin` (Shared_EventBlueprints:534), `media/UI/textures/data_bound/Event_Blueprint.zip : EventBorderIcons/Horizon_Falcon.swatchbin` (Shared_EventBlueprints:536).

Named elements (4; `PART_` names are looked up by code, inferred from the WPF convention): `PART_DefaultHelpPanel` (ContentControl L40), `PART_Flyer` (ContentControl L60), `BottomBar` (ContentControl L38), `MainContent` (StackPanel L49).

#### A_ViewGarage

`Scenes/Anthem/A_ViewGarage.xaml`, 41 lines. Root `<Page>`, `x:Class` `ForzaUI.A_ViewGarage`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_Material`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_CreationScreens` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +81/-9 lines; Mono: +81/-11 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L11 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L17 |
| `A_Style_Border_ScenePadding` | Style | `Global_Sizes:93` |  | Style | L27 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L15 |
| `A_ControlTemplate_CreationInfo_Content` | ControlTemplate | `Shared_CreationScreens:559` |  | Template | L30 |

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553).

Data paths bound in the scene file (3 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `CycleRadioCommand` L23, `GarageOptionCommand` L31
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L12

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_ControlTemplate_CreationInfo_Content` (`Shared_CreationScreens`): `CreationData.ActivateTileTitle` L634, `CreationData.MainTileIcon` L608, L612, `CreationData.MainTileTitle` L615, `CreationData.MainTitle` L600, L601 (+1), `CreationData.SecondaryTileTitle` L621

Named elements (3; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L14), `PART_HelpPanel` (ControllerButtonPanel L16), `BottomBar` (ContentControl L15).

#### A_GarageDisplayCars

`Scenes/Anthem/A_GarageDisplayCars.xaml`, 56 lines. Root `<Page>`, `x:Class` `ForzaUI.A_GarageDisplayCars`, page style none in markup (set in code or by the root type, inferred).

Scene file shipped by mods: 13 theme folders, one version (+84/-1 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_CarSelect` (13 theme folders, one version (+22/-3 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L17 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L35 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L23 |
| `H_Style_FullScreenCarousel` | Style | `Global_KitParts:4681` | {Binding Width, RelativeSource={RelativeSource AncestorType=Page}} x {StaticResource H_Height_FullScreenCarousel} | Style | L40 |
| `A_Style_Border_ScenePadding_Opus` | Style | `Global_Sizes:105` |  | Style | L30 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L33 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L20 |
| `A_DataTemplate_CarSelectCarouselItem` | DataTemplate | `Shared_CarSelect:927` |  | ItemTemplate | L41 |

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (5 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `BackgroundEnabled` L19, `Collection` L45, L49, `SelectedItem` L42
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L1

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27
- `H_Style_FullScreenCarousel` (`Global_KitParts`): `Width` L4717
- `A_DataTemplate_CarSelectCarouselItem` (`Shared_CarSelect`): `(local:CollectionIndexer.Index)` L980, `BarnFindState` L949, L952 (+9), `BigThumbnail` L941, L948 (+1), `BlammoType` L1070, L1456 (+1), `CarBucketIcon` L1352, `ClassID` L1253, `DiscoveryState` L960, L966 (+1), `DisplayName` L1381, `EliminatorLevel` L1254, L1256 (+4), `HasPreset` L1215, `HideDefaultThumbnail` L943, `IsBarnFindsScene` L947, `IsBuyCarScene` L1468, `IsCurrent` L1011, `IsCurrentlySelected` L1059, `IsDLC` L1050, L1095, `IsFakeCarRecord` L994, L1089 (+5), `IsFavorite` L1053, `IsFree` L1477, `IsHorizonPromoScene` L1086, `IsLocked` L1002, L1226 (+2), `IsLost` L1420, `IsNew` L1022, `IsOwned` L1079, L1092, `IsPhotoCaptured` L1047, L1098, `IsRecommended` L1268, L1278 (+1), `IsTreasureCarScene` L959, L1208, `IsVoucher` L1063, `IsWarning` L1066, `LocalPlayerIsHider` L938, L1271 (+1), `LostCar` L1426, `MakeName` L1387, `Name` L1370, `PerformanceIndex` L1252, `PowertrainID` L1210, `Rarity` L1260, L1261 (+2), `SceneEnum` L940, L1249 (+4), `ShowPhotoInfo` L1275, L1447, `Tag` L1003, `TireLevel` L1219, L1222, `Year` L1384

Textures named inside its shared templates (`Shared_*` only; 27 files): `media/UI/textures/Anthem.zip : A_Current.swatchbin` (Shared_CarSelect:1016), `media/UI/textures/data_bound/UI_Symbols.zip : BarnFind_Stopwatch.swatchbin` (Shared_CarSelect:1039), `media/UI/textures/data_bound/Promo.zip : Car_Collection/Carousel_CameraIcon.swatchbin` (Shared_CarSelect:1045, Shared_CarSelect:1096), `media/UI/textures/Anthem.zip : A_DLC.swatchbin` (Shared_CarSelect:1048, Shared_CarSelect:1093), `media/UI/textures/Anthem.zip : A_Star.swatchbin` (Shared_CarSelect:1051), `media/UI/textures/Anthem.zip : A_SnowParts.swatchbin` (Shared_CarSelect:1054), `media/UI/textures/Anthem.zip : A_Tick.swatchbin` (Shared_CarSelect:1057), `media/UI/textures/Anthem.zip : A_Voucher.swatchbin` (Shared_CarSelect:1061), `media/UI/textures/Anthem.zip : A_Garage.swatchbin` (Shared_CarSelect:1090), `media/UI/textures/data_bound/Drivetrain_Icons.zip : Drivetrain_NULL.swatchbin` (Shared_CarSelect:1210), `media/UI/textures/data_bound/Hide_Seek.zip : Car_Selection/hider_base.swatchbin` (Shared_CarSelect:59), `media/UI/textures/data_bound/Hide_Seek.zip : Car_Selection/seeker_base.swatchbin` (Shared_CarSelect:60), `media/UI/textures/data_bound/SeeItDriveIt.zip : TreasureCars/UnknownTreasureCarIcon.swatchbin` (Shared_CarSelect:737), `media/UI/textures/data_bound/SeeItDriveIt.zip : TreasureCars/MagnifyingGlassIcon.swatchbin` (Shared_CarSelect:779), `media/UI/textures/data_bound/SeeItDriveIt.zip : TreasureCars/FoundTreasureCarIcon.swatchbin` (Shared_CarSelect:833), `media/UI/textures/data_bound/SeeItDriveIt.zip : TreasureCars/CollectedTreasureCarIcon.swatchbin` (Shared_CarSelect:841), `media/UI/textures/data_bound/Anthem.zip : CarSelect/Forza_Edition_BG.swatchbin` (Shared_CarSelect:870), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_1.swatchbin` (Shared_Eliminator:90), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_2.swatchbin` (Shared_Eliminator:91), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_3.swatchbin` (Shared_Eliminator:92), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_4.swatchbin` (Shared_Eliminator:93), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_5.swatchbin` (Shared_Eliminator:94), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_6.swatchbin` (Shared_Eliminator:95), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_7.swatchbin` (Shared_Eliminator:96), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_8.swatchbin` (Shared_Eliminator:97), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_9.swatchbin` (Shared_Eliminator:98), `media/UI/textures/data_bound/Eliminator.zip : HUD/Level_10.swatchbin` (Shared_Eliminator:99).

Named elements (4; `PART_` names are looked up by code, inferred from the WPF convention): `PART_HelpPanel` (ControllerButtonPanel L22), `PART_LayoutRoot` (Grid L33), `PART_List` (WrapListBox L40), `BottomBar` (ContentControl L20).

#### A_ViewCar

`Scenes/Anthem/A_ViewCar.xaml`, 20 lines. Root `<Page>`, `x:Class` `ForzaUI.A_ViewCar`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Material`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L17 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L13 |

Data paths bound in the scene file (1 bindings; DataContext prefixes joined with "."):

- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L10

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90

Named elements (3; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L12), `PART_DefaultHelpPanel` (ContentControl L14), `BottomBar` (ContentControl L13).

#### A_TuningOptions

`Scenes/Anthem/A_TuningOptions.xaml`, 989 lines. Root `<TuneMenu>`, `x:Class` `ForzaUI.Scenes.Anthem.A_TuningOptions`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +48/-3 lines; Mono: +7/-3 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_GarageMenus` (13 theme folders, one version (+3/-3 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L2 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L754 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L773 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L761 |
| `A_Style_FZTextBlock_OptionText` | Style | `Global_Controls:571` |  | BasedOn | L40, L50 |
| `H_Style_Text_DescriptionTitle` | Style | `Global_KitParts:310` |  | Style | L484, L489, L493, L498 |
| `H_Style_TabBar` | Style | `Global_KitParts:3155` | - x {StaticResource H_Height_TabBar} | Style | L786 |
| `H_Style_Container_GlassHighBlur_Description` | Style | `Global_Material:157` |  | Style | L585, L608, L631, L661, L815 |
| `A_Style_FZMaterial_GlassPanel_NonInteractive` | Style | `Global_Material:535` |  | Style | L944 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L766 |
| `A_Style_FZTextBlock_Body` | Style | `Global_TextStyles:169` |  | BasedOn | L28 |
| `A_Style_FZTextBlock_Heading_Small_Tight` | Style | `Global_TextStyles:180` |  | BasedOn | L357, L371 |
| `A_Style_FrameworkElement_DefaultTransition` | Style | `Global_Transitions:17` |  | BasedOn, Style | L22, L769, L971 |
| `A_Style_FrameworkElement_DefaultTransition_1` | Style | `Global_Transitions:444` |  | Style | L776 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L756 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L758 |
| `A_Style_FZTextBlock_StatLabel` | Style | `Shared_GarageMenus:290` |  | Style | L598, L603, L621, L626, L646, L651 (+4) |
| `A_Style_TextBlock_BenchmarkSectionHeader` | Style | `Shared_GarageMenus:330` |  | Style | L595, L618, L643, L673 |
| `A_Style_TextBlock_BenchmarkStatValue` | Style | `Shared_GarageMenus:351` |  | Style | L600, L605, L623, L628, L648, L653 (+4) |
| `A_Style_DescriptionPanelHeader` | Style | `Shared_OptionsScreens:22` |  | Style | L797 |
| `A_ControlTemplate_SidePanel` | ControlTemplate | `Shared_OptionsScreens:110` |  | Template | L941 |
| `A_Style_RepeatButton` | Style | `Shared_OptionsScreens:479` |  | BasedOn | L134, L170 |
| `A_Style_RepeatButton_Right` | Style | `Shared_OptionsScreens:533` |  | Value | L315 |
| `A_Style_Thumb_OptionsSlider` | Style | `Shared_OptionsScreens:580` |  | Style | L295 |
| `A_Style_Track_OptionsSlider` | Style | `Shared_OptionsScreens:687` | - x {Binding Height, RelativeSource={RelativeSource AncestorType=Slider}} | Style | L250, L260, L272, L279, L290 |
| `A_Style_ScrollViewer_TextMenu` | Style | `Shared_TextMenus:144` |  | Style | L712 |
| `A_Style_FZMaterial_TextMenu_LockIcon` | Style | `Shared_TextMenus:325` | 30 x 34 | BasedOn | L19 |
| `A_Style_ListBoxItem_TextMenu_NotFocusable` | Style | `Shared_TextMenus:961` |  | BasedOn | L91 |
| `A_ControlTemplate_ScrollViewer_TextMenu` | ControlTemplate | `Shared_TextMenus:1038` |  | Template | L713 |
| `A_Style_ListBox_List_Default` | Style | `Shared_TextMenus:1058` | - x 663 | BasedOn | L83 |

Local templates and styles (31): `A_Style_FZMaterial_TextMenu_LockIcon_Preload` (Style L17-21), `A_Style_DockPanel_SideBlock` (Style L22-27, - x 752), `A_Style_FZTextBlock_Tuning_DescriptionBlockBody` (Style L28-39), `A_Style_FZTextBlock_Tune_ItemLabel` (Style L40-49), `A_Style_FZTextBlock_Tune_ItemValue` (Style L50-59), `A_Style_TuningSliderColumn` (Style L62-68, {StaticResource A_Double_Tuning_SliderWidth} x -), `A_Style_TuningValueColumn` (Style L69-75, {StaticResource A_Double_Tuning_ValueWidth} x -), `A_Style_DockPanel_1x3_TuningSpaced` (Style L76-82, - x {StaticResource A_Double_TextMenu_Height_Default}), `A_Style_ListBox_List_Tuning` (Style L83-90), `A_Style_ListBoxItem_List_Tuning` (Style L91-104), `A_Style_Thumb_OptionsSlider_History` (Style L106-130, 0 x -), `A_Style_RepeatButton_Right_Tuning` (Style L132-166), `A_Style_RepeatButton_Left_Tuning` (Style L168-202), `A_Style_Slider_Tuning_Internal` (Style L205-343), `A_Style_Slider_Tuning_InItemsList` (Style L345-355, - x {StaticResource A_Double_TextMenu_Height_Default}), `A_Style_FZTextBlock_Dyno_Label` (Style L357-370), `A_Style_FZTextBlock_Dyno_Legend` (Style L371-384), `A_Style_Material_DynoBorder` (Style L385-391), `A_Style_Path_DynoGraphVertLine` (Style L394-410), `A_Style_Path_DynoGraphHorzLine` (Style L411-425), `A_Style_FZTextBlock_AutoScroll_TuningDescription` (Style L426-430), `A_Style_TransGraphRenderer_Tuning` (Style L508-517), `A_Style_VisibleWhenGearing` (Style L519-530), `A_Style_VisibleWhenAero` (Style L532-541), `A_Style_TuneHelp_Bold` (Style L543-547), `A_Style_FZMaterial_Tuning_BenchMarkDivider` (Style L553-557, - x 2), `A_Style_FZMaterial_Tuning_BenchMarkStatsDivider` (Style L558-560), `A_ControlTemplate_TopBottom_Dividers` (ControlTemplate L562-567), `A_Template_Control_Benchmark` (ControlTemplate L569-692), `A_Style_EmptyItem_Tuning` (Style L694-708), `A_ControlTemplate_ListBox_Tuning` (ControlTemplate L710-749).

Other local resources (9): GridLength 3, Double 2, BitmapImage 1, SolidColorBrush 1, LinearTransformConverter 1, MappingConverter 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `FZTextBlock` (Global_TextStyles:11), `Thumb` (Shared_TextMenus:6).

Data paths bound in the scene file (81 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Benchmark` L801, `Categories` L780
- ControlTemplate A_Template_Control_Benchmark: `Accel100Label` L650, `Accel100Stat` L652, `Accel60Label` L645, `Accel60Stat` L647, `AeroBalance` L682, `AeroEfficiency` L687, `Brake100Label` L602, `Brake100Stat` L604, `Brake60Label` L597, `Brake60Stat` L599, `LatG120Label` L625, `LatG120Stat` L627, `LatG60Label` L620, `LatG60Stat` L622, `RoadBalance` L677, `TopSpeedStat` L657
- Resources in TuneMenu L1: `IsReadOnly` L442, L447, L456 (+2), `Max` L494, `Min` L490, `Text` L438, `Title` L452, L500, `Units` L485
- Style A_Style_ListBoxItem_List_Tuning: `IsHeader` L96
- Style A_Style_Slider_Tuning_Internal: `IsReadOnly` L337, `LargeChange` L212, `Maximum` L216, `Minimum` L214, `SmallChange` L210, `Title` L329, `Value` L218
- Value in Setter L230 < Style A_Style_Slider_Tuning_Internal: `Bidirectional` L301, `History` L251, `IsReadOnly` L253, L292, L319, `Middle` L274, L281
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(ScrollViewer.VerticalScrollBarVisibility)` L716, `(local:BindingProxy.C)` L222, `(local:FZScrollViewer.IsAtBottom)` L718, `(local:FZScrollViewer.IsAtTop)` L717, `.` L1, `ActualWidth` L785, `IsEnabled` L159, L195, `IsFocused` L353, `IsKeyboardFocusWithin` L155, L191, L320 (+2), `Padding` L234, `Tag` L148, L154, L184 (+1), `Text` L473
- element-to-element (`ElementName`): `PART_ChassisTuningGroupList.SelectedIndex` L511, L524, L535, `PART_ChassisTuningGroupList.SelectedItem.Options` L976, `PART_GearGraph.TextMaxRPM` L875, `PART_GearGraph.TextMaxSpeed` L901, `PART_GearGraph.TextMidRPM` L881, `PART_GearGraph.TextMidSpeed` L894, `PART_GearGraph.TextSpeedUnits` L908, `PART_OptionList.SelectedIndex` L514, `PART_OptionList.SelectedItem.Help` L961, `PART_OptionList.SelectedItem.IsReadOnly` L947, `PART_OptionList.SelectedItem.UnlockHelp` L466, L952, `PART_Track.Value` L261, L273, L280

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27
- `H_Style_TabBar` (`Global_KitParts`): `TabHeight` L3250

Textures and videos named in the scene file (4 references, 4 files): `media/UI/textures/Anthem.zip : Icons/Pad_Lock.swatchbin` L16, `media/UI/textures/Anthem.zip : A_Slider_Center.swatchbin` L248, `media/UI/textures/Anthem.zip : Icons/Titles/Tuning.swatchbin` L774, `media/UI/textures/Anthem.zip : Icons/Lock.swatchbin` L949.

Textures named inside its shared templates (`Shared_*` only; 2 files): `media/UI/textures/Anthem.zip : Icons/Pad_Lock.swatchbin` (Shared_TextMenus:336), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (47; `PART_` names are looked up by code, inferred from the WPF convention): `PART_Track` (Track L289), `PART_DefaultHelpPanel` (ContentControl L760), `PART_LayoutRoot` (Border L766), `PART_ChassisTuningGroupList` (FZTabButtonsSelector L778), `PART_GearGraph` (TransGraphRenderer L928), `PART_OptionList` (CommonListBox L974), `thumb` (Grid L113), `OuterMaterial` (FZMaterial L118), `CenterMaterial` (FZMaterial L121), `MouseHitTestHelper` (FZMaterial L141), `Background` (FZMaterial L142), `MouseHitTestHelper` (FZMaterial L177), `Background` (FZMaterial L178), `track_bg` (FZMaterial L236), `Centre` (FZMaterial L240), `MonoTrack` (Track L259), `Left` (RepeatButton L263), `BidiTrack` (Grid L268), `Bidi_Foreground` (UniformGrid L271), `Thumb` (Thumb L294), `Value` (FZTextBlock L437), `LockIcon` (FZMaterial L441), `TopDivider` (FZMaterial L564), `BottomDivider` (FZMaterial L565), `BrakingDistancePanel` (RowDefinition L577), `LateralGsPanel` (RowDefinition L579), `AccelerationandSpeedPanel` (RowDefinition L581), `MiscellaneousPanel` (RowDefinition L583), `BrakingDistance` (RowDefinition L588), `60To0` (RowDefinition L590), `100To0` (RowDefinition L592), `LateralGs` (RowDefinition L611), `Lat60` (RowDefinition L613), `Lat120` (RowDefinition L615), `AccelerationAndSpeed` (RowDefinition L634), `0To60` (RowDefinition L636), `0To100` (RowDefinition L638), `TopSpeed` (RowDefinition L640), `Miscellaneous` (RowDefinition L664), `RoadBalance` (RowDefinition L666), `AeroBalance` (RowDefinition L668), `AeroEfficiency` (RowDefinition L670), `ScrollViewer` (FZScrollViewer L712), `EmptyItems` (StackPanel L731), `TopBar` (PlayerBarControl L756), `BottomBar` (ContentControl L758), `Panel_BenchmarkInfo` (Control L798).

#### A_PopupCarAction

`Scenes/Anthem/A_PopupCarAction.xaml`, 440 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_PopupCarAction`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 13 theme folders, one version (+19/-3 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Theme_Default`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)); `Shared_TiledMenus` (11 theme folders, 9 versions (Dim/Silver: +18/-5 lines; GlassArt/GlassArt-Chase: +20/-5 lines; Glass: +19/-5 lines; Glass-Light: +19/-5 lines; Neon: +19/-5 lines; Tint: +19/-5 lines; Tint60: +19/-5 lines; Tint75: +19/-5 lines; Tint85: +19/-5 lines); VCCC-MonoMenus (loose) (+26/-15 lines; adds `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerLeftOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerRightOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll`)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L4 |
| `A_Style_FZMaterial_ShadowBase_ForSubgraph` | Style | `Global_Controls:72` |  | Style | L258 |
| `A_Style_Control_CarClassBadge_Small` | Style | `Global_Controls:559` |  | Style | L419 |
| `A_Style_FZTextBlock_OptionText` | Style | `Global_Controls:571` |  | Style | L262 |
| `H_Style_Text_Description_Body_16px_Scrolling` | Style | `Global_KitParts:78` |  | BasedOn | L237 |
| `H_Style_StrokeHighlight_Instant` | Style | `Global_KitParts:499` |  | Style | L134 |
| `A_Style_FZMaterial_FlatPanel_Tile` | Style | `Global_Material:494` |  | Style | L126 |
| `A_Style_FZMaterial_Popup_Background` | Style | `Global_Material:1040` |  | Style | L350 |
| `H_Style_Selected_Shadow` | Style | `Global_Material:1219` |  | BasedOn | L99 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L363 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L255, L368 |
| `A_Style_Control_AuctionHouse_RarityPill` | Style | `Shared_AuctionHouse:1081` |  | Style | L415 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L354 |
| `A_Style_FZTextBlock_PopupText` | Style | `Shared_Popups:4` | {StaticResource A_Double_PopupTextWidth} x - | BasedOn | L14 |
| `A_Style_ContentControl_PopupTitleBlock` | Style | `Shared_Popups:69` | {StaticResource A_Double_Default_TitleBlock_Width} x - | Style | L371 |
| `A_Style_ContentControl_PopupContentBlock` | Style | `Shared_Popups:106` |  | BasedOn | L42 |
| `A_Style_ListBoxItem_TextMenu_Default` | Style | `Shared_TextMenus:947` |  | BasedOn | L72 |
| `A_Style_ListBox_TextMenu_Default` | Style | `Shared_TextMenus:981` |  | Style | L433 |
| `A_Style_ContentControl_TileSelectionStroke` | Style | `Shared_TiledMenus:831` |  | Style | L285 |

Local templates and styles (11): `A_Style_FZTextBlock_MessageBox_Text` (Style L12-38, Auto x -), `A_Style_ContentControl_MessageBoxPopupContentBlock` (Style L40-54), `A_Style_FZMaterial_Image` (Style L56-68, 240 x 240), `A_Style_ListBoxItem_TextMenu_Default_MessageBox` (Style L70-234), `A_Style_RoutedEventCommand_MouseLeftButtonUp` (Style L81-96), `H_Style_Selected_Shadow_MessageBox` (Style L97-102), `A_Style_FZTextBlock_AutoScroll_Message` (Style L236-242), `A_Style_PopupCarAction_ListBoxItem` (Style L244-252), `A_DataTemplate_ListItem_CarActionItem` (DataTemplate L254-301, - x min 50), `A_Style_FZTextBlock_CarActions_CarDetail` (Style L303-317), `A_Style_Control_CarActions_Owned` (Style L319-342).

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (35 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `CarClass` L421, `CarManufacturer` L395, `CarModel` L382, `CarPerformanceRating` L420, `CarYear` L392, `HasImage` L408, `Image` L407, `IsCarThumbnail` L404, `Options` L436, `Title` L372
- DataTemplate A_DataTemplate_ListItem_CarActionItem: `IsEnabled` L291, `Text` L261
- Style A_Style_ContentControl_MessageBoxPopupContentBlock: `HasImage` L46, `HasMessage` L47
- Style A_Style_FZMaterial_Image: `ImageMargin` L60, `IsCarThumbnail` L62
- Style A_Style_PopupCarAction_ListBoxItem: `IsEnabled` L248
- Style A_Style_RoutedEventCommand_MouseLeftButtonUp: `ItemFuncCommand` L86, L89
- Value in Setter L321 < Style A_Style_Control_CarActions_Owned: `IsOwned` L326
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(ItemContainerGenerator.ItemForItemContainer)` L209, `(VirtualizingWrapPanel.ItemIndex)` L274, `.` L5, `Focusable` L130, L219, `IsKeyboardFocusWithin` L137, L206, L288, `IsKeyboardFocused` L132, L297, `Items.Count` L275, `SelectCommand` L93, `Tag` L222
- element-to-element (`ElementName`): `MouseLeftButtonUpCommand..` L125, `SlotText.Text` L289

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZMaterial_Popup_Background` (`Global_Material`): `MovingBackgrounds` L1054, L1074
- `A_Style_Control_AuctionHouse_RarityPill` (`Shared_AuctionHouse`): `Rarity` L1091, L1093 (+1)

Textures and videos named in the scene file (2 references, 2 files): `media/UI/textures/Anthem.zip : Icons/TiledMenus/SlotMenu/Locked.swatchbin` L277, `media/UI/textures/Anthem.zip : DotPatternA.swatchbin` L400.

Named elements (15; `PART_` names are looked up by code, inferred from the WPF convention): `PART_HelpPanel` (ControllerButtonPanel L355), `PART_Menu` (CommonListBox L431), `SelectedShadow` (FZMaterial L106), `Background` (Grid L108), `MouseLeftButtonUpCommand` (RoutedEventCommand L119), `BackgroundMaterial` (FZMaterial L123), `Presenter` (ContentPresenter L129), `ShowSelected_BeginStoryboard1` (BeginStoryboard L185), `ShowSelected_BeginStoryboard2` (BeginStoryboard L190), `DropShadow` (FZMaterial L257), `SlotText` (FZTextBlock L260), `PadLock` (FZMaterial L276), `BottomBar` (ContentControl L352), `MainContent` (DockPanel L364), `Image` (FZMaterial L405).

Routed events used by triggers: `UIElement.MouseLeftButtonUp`.

### Pause menu

#### A_PauseMenu

`Scenes/Anthem/A_PauseMenu.xaml`, 1353 lines. Root `<PauseMenuTiled>`, `x:Class` `ForzaUI.A_PauseMenu`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 13 theme folders, 7 versions (Neon/Tint/Tint60/Tint75/Tint85: +63/-13 lines; Dim/Silver: +58/-12 lines; GlassArt/GlassArt-Chase: +98/-39 lines; DarkMode: +44/-3 lines; Glass: +64/-13 lines; Glass-Light: +63/-13 lines; Mono: +8/-9 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_EventBlueprints` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +19/-11 lines; Mono: +35/-48 lines)); `Shared_FeaturedLiveTile` (11 theme folders, 9 versions (Dim/Silver: +45/-2 lines; GlassArt/GlassArt-Chase: +107/-32 lines; Glass: +47/-2 lines; Glass-Light: +47/-2 lines; Neon: +47/-2 lines; Tint: +47/-2 lines; Tint60: +47/-2 lines; Tint75: +47/-2 lines; Tint85: +47/-2 lines); 8 VCCC-Minimap builds (UI.zip) (+35/-0 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_TiledMenus` (11 theme folders, 9 versions (Dim/Silver: +18/-5 lines; GlassArt/GlassArt-Chase: +20/-5 lines; Glass: +19/-5 lines; Glass-Light: +19/-5 lines; Neon: +19/-5 lines; Tint: +19/-5 lines; Tint60: +19/-5 lines; Tint75: +19/-5 lines; Tint85: +19/-5 lines); VCCC-MonoMenus (loose) (+26/-15 lines; adds `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerLeftOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerRightOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll`)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L4 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L383 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L395 |
| `H_Style_TabButton` | Style | `Global_KitParts:2799` |  | Style | L430, L435, L440, L445, L450, L455 |
| `H_Style_TabBar` | Style | `Global_KitParts:3155` | - x {StaticResource H_Height_TabBar} | Style | L424 |
| `H_Style_Tile` | Style | `Global_KitParts:3574` |  | BasedOn | L158, L269, L307, L346 |
| `H_Style_Tile_Background` | Style | `Global_KitParts:3761` |  | BasedOn, Style | L185, L279, L327 |
| `A_Style_ImageTile_LockBackground` | Style | `Global_KitParts:3815` |  | Style | L280 |
| `A_Style_ImageTile_LockMaterial` | Style | `Global_KitParts:3863` |  | Style | L208, L281 |
| `H_Style_SingleLineTextTile_HeadingText` | Style | `Global_KitParts:3889` |  | Style | L331 |
| `H_Style_SingleLineTextTile` | Style | `Global_KitParts:3940` |  | BasedOn, Style | L540, L544, L742, L754, L815, L1020 (+7) |
| `H_Style_MultiLineTextTile` | Style | `Global_KitParts:4003` |  | BasedOn, Style | L621, L721, L907, L922, L970, L1299 (+1) |
| `H_Style_ImageTile_HeadingText` | Style | `Global_KitParts:4018` |  | Style | L104, L258, L283 |
| `H_Style_ImageTile_DescriptionText` | Style | `Global_KitParts:4099` |  | Style | L261, L299, L337 |
| `H_Style_ImageTile_ContentsPanel` | Style | `Global_KitParts:4159` |  | Style | L102, L256, L282, L329 |
| `H_Template_ImageTile` | DataTemplate | `Global_KitParts:4182` |  | Value | L167 |
| `H_Style_ImageTile` | Style | `Global_KitParts:4199` |  | Style | L581, L599, L666, L683, L769, L784 (+10) |
| `H_Style_VideoTile` | Style | `Global_KitParts:4320` |  | Style | L828, L869, L1032, L1244 |
| `H_Style_Grid_5TileMenu` | Style | `Global_KitParts:4539` | {StaticResource H_Width_5TileMenu} x - | Style | L472, L700, L847, L984, L1132, L1278 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L407 |
| `A_Style_FrameworkElement_TiledMenuTransition_0` | Style | `Global_Transitions:458` |  | Style | L386, L420 |
| `A_ControlTemplate_BigPlayerBar` | ControlTemplate | `Shared_Bars:472` | - x {StaticResource A_Double_Size_BigPlayerBar} | Template | L388 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L387 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L392 |
| `A_Style_Button_FeaturedTile` | Style | `Shared_FeaturedLiveTile:354` |  | Style | L1311 |

Local templates and styles (11): `H_Template_WorldMapTile` (DataTemplate L76-153), `H_Style_WorldMapTile` (Style L155-174), `H_Style_WorldMapTile_Default` (Style L176-181), `A_Style_SocialTile_Background` (Style L183-203), `H_Template_SocialTile` (DataTemplate L205-264), `H_Style_SocialTile_Default` (Style L266-271), `H_Template_FestivalPassTile` (DataTemplate L277-303), `H_Style_FestivalPassTile` (Style L305-309), `H_Style_CloudSaveWarningIcon` (Style L311-323), `H_Template_SyncAndExitTile` (DataTemplate L325-342), `H_Style_SyncAndExitTile` (Style L344-358).

Other local resources (9): MappingConverter 8, FZMaterialPresetRoundtangle 1.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (130 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `(AttachedTileMenu.TileMenuNavigationManager).SelectedMenu` L426, `ActiveTrack` L371, L372, `BadgesCommand` L744, `BarnFindBlueprintCommand` L1218, `BarnFindsCommand` L1205, `BlueprintsCommand` L1039, `BrowseEstatesCommand` L1106, `BrowseGarageLayoutsCommand` L1121, `CampaignProgressCommand` L587, `CanQuitEvent` L501, L672, `CanRestartEvent` L588, L689, `CarMasteryCommand` L1159, `CarMasteryTileDescription` L1163, `CarPacksCommand` L1303, `ConvoyCommand` L958, `ConvoyTileDescription` L963, `CurrentEventState` L675, L676, `DroneModeCommand` L820, `EstateMenuCommand` L805, `ExitToDesktopCommand` L541, `FestivalPassCommand` L500, `FestivalPlaylistTileDescription` L505, `FestivalPlaylistTileTitle` L504, `GoFromFeaturedTileCommand` L1318, `GoToAutoshowCommand` L1175, `GoToHomeCommand` L834, `GoldenPathCommand` L604, `HorizonOnlineCommand` L913, `HorizonOpenCommand` L876, `HorizonSoloCommand` L928, `HornCommand` L1268, `IsInMultiplayerOrMatchmaking` L912, L927, `MessageCenterCommand` L727, `MyCarsCommand` L1251, `MyCarsTileDescription` L1256, `MyShowroomCommand` L1011, `NotificationBadgeBadges` L745, `NotificationBadgeBarnFinds` L1204, `NotificationBadgeBuyCar` L1174, `NotificationBadgeCampaign` L431, `NotificationBadgeCampaignProgress` L580, `NotificationBadgeCarHorns` L1269, `NotificationBadgeCarMastery` L1158, `NotificationBadgeCars` L436, `NotificationBadgeCreativeHub` L451, `NotificationBadgeFestivalPass` L499, `NotificationBadgeMap` L650, `NotificationBadgeMessageCenter` L722, `NotificationBadgeMyHorizon` L441, `NotificationBadgeOnline` L446, `NotificationBadgeRivals` L891, `NotificationBadgeStore` L456, `NotificationBadgeStoreCarPacks` L1302, `NotificationBadgeSuperTombola` L789, `NotificationBadgeTombola` L774, `NotificationBadgeTreasureCars` L1190, `PaintsCommand` L1091, `PhotoModeCommand` L1078, `PhotosCommand` L1023, `PlayerListCommand` L942, `PlayerListTileDescription` L947, `QuickChatCommand` L975, `QuitEventCommand` L667, `RestartEventCommand` L684, `RivalsCommand` L896, `SeasonPassCommand` L1341, `SettingsCommand` L618, `StatsCommand` L760, `SuperTombolaCommand` L790, `SuperTombolaTileDescription` L794, `SyncAndExitCommand` L569, `SyncAndExitDescription` L574, `SyncAndExitTitle` L573, `TombolaCommand` L775, `TombolaTileDescription` L779, `TreasureCarsCommand` L1191, `TreasureMapCommand` L1328, `TuneCarCommand` L1233, `TuningsCommand` L1054, `VinylGroupsCommand` L1066, `WorldMapTileDescription` L661
- DataTemplate H_Template_FestivalPassTile: `FestivalPlaylistTimer` L287
- DataTemplate H_Template_WorldMapTile: `ActiveMapProfile` L95, `ActiveMapRotation` L96, `ActiveMapView` L97, `CurrentTimeOfDay` L117, `CurrentWeather` L112, `VisualSeason` L110, `WorldMapTileDescription` L133, `WorldMapTileMascotImagePath` L131
- Style A_Style_SocialTile_Background: `ConvoyLeaderUserProfile` L190, `OnlineFriendUserProfile` L198
- Style H_Style_CloudSaveWarningIcon: `SyncAndExitShowWarning` L318
- Style H_Style_WorldMapTile_Default: `MapCommand` L180
- Style in FZMaterial L209 < DataTemplate H_Template_SocialTile: `ConvoyLeaderUserProfile` L214, L222, `OnlineFriendUserProfile` L217, L229
- Style in FZTextBlock L239 < DataTemplate H_Template_SocialTile: `ConvoyLeaderUserProfile.FormattedGamertag` L244, `OnlineFriendUserProfile.FormattedGamertag` L247
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(Grid.ColumnSpan)` L609, `(local:TileMenuNavigationManager.LockState)` L84, L285, L294, `.` L2, `Downloaded` L320, `IsKeyboardFocusWithin` L146, `Tag` L169, L189, L197 (+6)
- element-to-element (`ElementName`): `scene_decorator.ActualWidth` L389
- explicit `Source`: `PART_UISceneContext : IsPC` L352, L549, L624 (+1), `PART_UISceneContext : IsPlayFabInProcUploadingOnly` L353, L550, L627 (+1)

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `H_Style_ImageTile_HeadingText` (`Global_KitParts`): `Heading` L4048, L4051
- `H_Style_Tile` (`Global_KitParts`): `(AttachedTileMenu.TileMenuNavigationManager).SelectedMenu.(TileMenuNavigationManager.EnabledMenuIndex)` L3580, `.` L3586, `Description` L3612, L3693 (+3), `Heading` L3610, L3703 (+3)
- `H_Style_Tile_Background` (`Global_KitParts`): `Icon` L3784, L3785 (+4), `IsInitialized` L3783, L3795 (+1)
- `A_Style_ImageTile_LockMaterial` (`Global_KitParts`): `IsInitialized` L3874
- `H_Style_ImageTile_DescriptionText` (`Global_KitParts`): `Description` L4122, L4128
- `A_Style_ImageTile_LockBackground` (`Global_KitParts`): `IsInitialized` L3834, L3847, `LockedIcon` L3835, L3839 (+2)
- `H_Style_SingleLineTextTile_HeadingText` (`Global_KitParts`): `Heading` L3912, L3915
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27
- `A_ControlTemplate_BigPlayerBar` (`Shared_Bars`): `CarId` L599, L602 (+1), `CarThumbnail` L578, `ClassID` L592, `Credits` L561, `IsCreditsIntroduced` L557, `PerformanceIndex` L587, `ShowCarInfo` L575, `UserProfile` L536, L539, `UserProfile.BadgeId` L549, `UserProfile.FormattedGamertag` L545
- `H_Style_TabBar` (`Global_KitParts`): `TabHeight` L3250
- `H_Style_TabButton` (`Global_KitParts`): `(AttachedTileMenu.TileMenuNavigationManager).SelectGroup` L2809, L2823, `.` L2831, `Index` L2850, L2862 (+1)

Textures and videos named in the scene file (46 references, 46 files): `media/UI/textures/data_bound/PauseMenu_Images.zip : GoldenPath_Locked_Tile.swatchbin (NOT SHIPPED)` L22, `media/UI/textures/data_bound/PauseMenu_Images.zip : GoldenPath_Tile.swatchbin` L23, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Clear.swatchbin` L62, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Clear_Night.swatchbin` L63, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Cloudy.swatchbin` L64, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Overcast.swatchbin` L65, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Light_Precipitation.swatchbin` L66, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Heavy_Precipitation.swatchbin` L67, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Light_Snow.swatchbin` L68, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Heavy_Snow.swatchbin` L69, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Gale.swatchbin` L70, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Fog.swatchbin` L71, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Lightning.swatchbin` L72, `media/UI/textures/data_bound/Event_Blueprint.zip : Weather/Aurora.swatchbin` L73, `media/UI/textures/data_bound/PauseMenu_Images.zip : Map_Vignette.swatchbin` L99, `media/UI/textures/data_bound/Event_Blueprint.zip : ToD.swatchbin` L115, `media/UI/textures/data_bound/PauseMenu_Images.zip : Map_Location_Icon.swatchbin` L130, `media/UI/textures/data_bound/PauseMenu_Images.zip : Convoy_Tile_NoIcon.swatchbin` L192, `media/UI/textures/data_bound/PauseMenu_Images.zip : JoinFriend_Tile_NoIcon.swatchbin` L200, `media/UI/textures/data_bound/Anthem.zip : Icons/Timer.swatchbin` L297, `media/UI/textures/data_bound/ui_symbols.zip : CloudSaves_Offline_Warning.swatchbin` L319, `media/UI/textures/data_bound/PauseMenu_Images.zip : FestivalPass_Tile.swatchbin` L506, `media/UI/textures/data_bound/PauseMenu_Images.zip : CampaignProgress_Tile.swatchbin` L593, `media/UI/textures/data_bound/PauseMenu_Images.zip : Quit_Event.swatchbin` L677, `media/UI/textures/data_bound/PauseMenu_Images.zip : Restart_Event.swatchbin` L694, `media/UI/textures/data_bound/PauseMenu_Images.zip : Tombola_Tile.swatchbin` L780, `media/UI/textures/data_bound/PauseMenu_Images.zip : SuperTombola_Tile.swatchbin` L795, `media/UI/textures/data_bound/PauseMenu_Images.zip : EstateMenu_Tile.swatchbin` L810, `media/UI/textures/data_bound/PauseMenu_Images.zip : CustomiseCharacter_Tile.swatchbin` L840, `media/UI/videos/my_horizon_tab_animation.bk2` L841, `media/UI/textures/data_bound/PauseMenu_Images.zip : HorizonOpen_Tile.swatchbin` L881, `media/UI/textures/data_bound/PauseMenu_Images.zip : HorizonOpen_Locked.swatchbin` L882, `media/UI/videos/online_tab_animation.bk2` L883, `media/UI/textures/data_bound/PauseMenu_Images.zip : Rivals_Tile.swatchbin` L901, `media/UI/textures/data_bound/PauseMenu_Images.zip : JoinFriend_Tile.swatchbin` L948, `media/UI/textures/data_bound/PauseMenu_Images.zip : Convoy_Tile.swatchbin` L964, `media/UI/textures/data_bound/PauseMenu_Images.zip : Blueprints_Tile.swatchbin` L1044, `media/UI/textures/data_bound/PauseMenu_Images.zip : Blueprints_Locked.swatchbin` L1045, `media/UI/videos/creative_hub_tab_animation.bk2` L1046, `media/UI/textures/data_bound/PauseMenu_Images.zip : BrowseEstates_Tile.swatchbin` L1111, `media/UI/textures/data_bound/PauseMenu_Images.zip : BrowseGarageLayouts_Tile.swatchbin` L1126, `media/UI/textures/data_bound/PauseMenu_Images.zip : CarMastery_Tile.swatchbin` L1164, `media/UI/textures/data_bound/PauseMenu_Images.zip : Autoshow_Tile.swatchbin` L1180, `media/UI/textures/data_bound/PauseMenu_Images.zip : TuneCar_Tile.swatchbin` L1238, `media/UI/textures/data_bound/PauseMenu_Images.zip : MyCars_Tile.swatchbin` L1257, `media/UI/videos/cars_tab_animation.bk2` L1258.

Textures named inside its shared templates (`Shared_*` only; 7 files): `media/UI/textures/data_bound/Event_Blueprint.zip : Footer/Seasons/Season_Spring.swatchbin` (Shared_EventBlueprints:235), `media/UI/textures/data_bound/Event_Blueprint.zip : Footer/Seasons/Season_Summer.swatchbin` (Shared_EventBlueprints:236), `media/UI/textures/data_bound/Event_Blueprint.zip : Footer/Seasons/Season_Autumn.swatchbin` (Shared_EventBlueprints:237), `media/UI/textures/data_bound/Event_Blueprint.zip : Footer/Seasons/Season_Winter.swatchbin` (Shared_EventBlueprints:238), `media/UI/textures/Anthem.zip : Icons/TiledMenus/Toggle_Disabled.swatchbin` (Shared_TiledMenus:875, Shared_TiledMenus:877), `media/UI/textures/Anthem.zip : Icons/TiledMenus/Toggle_Enabled.swatchbin` (Shared_TiledMenus:876), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (68; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L376), `PART_HelpPanel` (ControllerButtonPanel L394), `PART_MenuGroupsSelector` (FZTabButtonsSelector L422), `PART_GROUP_Campaign` (FZButton L428), `PART_GROUP_Cars` (FZButton L433), `PART_GROUP_MyHorizon` (FZButton L438), `PART_GROUP_Online` (FZButton L443), `PART_GROUP_CreativeHub` (FZButton L448), `PART_GROUP_Store` (FZButton L453), `PART_MenuContent` (Grid L461), `PART_SCOPE_Campaign` (Grid L470), `PART_Button_Campaign_FestivalPass` (FZButton L491), `PART_Button_Campaign_ExitToDesktop` (FZButton L535), `PART_Button_Campaign_SyncAndExit` (FZButton L563), `PART_Button_Campaign_CampaignProgress` (FZButton L578), `PART_Button_Campaign_GoldenPath` (FZButton L597), `PART_Button_Campaign_Settings` (FZButton L613), `PART_Button_Campaign_Map` (FZButton L647), `PART_Button_Campaign_QuitEvent` (FZButton L664), `PART_Button_Campaign_RestartEvent` (FZButton L681), `PART_SCOPE_MyHorizon` (Grid L699), `PART_Button_MyHorizon_MessageCenter` (MessagesLiveTile L720), `PART_Button_MyHorizon_Badges` (FZButton L736), `PART_Button_MyHorizon_Stats` (FZButton L752), `PART_Button_MyHorizon_Tombola` (FZButton L767), `PART_Button_MyHorizon_SuperTombola` (FZButton L783), `PART_Button_MyHorizon_EstateMenu` (FZButton L798), `PART_Button_MyHorizon_DroneMode` (FZButton L813), `PART_Button_MyHorizon_CustomiseCharacter` (FZButton L826), `PART_SCOPE_Online` (Grid L846), `PART_Button_Online_HorizonOpen` (FZButton L867), `PART_Button_Online_Rivals` (FZButton L887), `PART_Button_Online_HorizonOnline` (FZButton L905), `PART_Button_Online_HorizonSolo` (FZButton L920), `PART_Button_Online_PlayerList` (FZButton L935), `PART_Button_Online_Convoy` (FZButton L951), `PART_Button_Online_QuickChat` (FZButton L968), `PART_SCOPE_CreativeHub` (Grid L983), `PART_Button_CreativeHub_MyShowroom` (FZButton L1004), `PART_Button_CreativeHub_Photos` (FZButton L1018), `PART_Button_CreativeHub_Blueprints` (FZButton L1030), `PART_Button_CreativeHub_Tunings` (FZButton L1049), `PART_Button_CreativeHub_VinylGroups` (FZButton L1061), `PART_Button_CreativeHub_PhotoMode` (FZButton L1073), `PART_Button_CreativeHub_Paints` (FZButton L1084), `PART_Button_Browse_Estates` (FZButton L1098), `PART_Button_Browse_Garage_Layouts` (FZButton L1114), `PART_SCOPE_Cars` (Grid L1131), `PART_Button_Cars_CarMastery` (FZButton L1151), `PART_Button_Cars_GoToAutoshow` (FZButton L1167), `PART_Button_Cars_TreasureCars` (FZButton L1183), `PART_Button_Cars_BarnFinds` (FZButton L1197), `PART_Button_Cars_BarnFindBlueprint` (FZButton L1211), `PART_Button_Cars_TuneCar` (FZButton L1225), `PART_Button_Cars_MyCars` (FZButton L1242), `PART_Button_Cars_Horn` (FZButton L1261), `PART_SCOPE_Store` (Grid L1277), `PART_Button_Store_CarPacks` (FZButton L1297), `PART_Button_Store_Upsell` (MarketplaceFeaturedLiveTile L1309), `PART_Button_Store_TreasureMap` (FZButton L1323), `PART_Button_Store_SeasonPass` (FZButton L1334), `Page` (PauseMenuTiled L1), `MapCaptureMaterial` (FZMaterial L78), `TimeOfDayText` (FZTextBlock L116), `LocationText` (FZTextBlock L132), `TopBar` (PlayerBarControl L387), `BottomBar` (ContentControl L392), `scene_decorator` (Decorator L405).

#### A_PauseMenuInitialDrive

`Scenes/Anthem/A_PauseMenuInitialDrive.xaml`, 282 lines. Root `<PauseMenuTiled>`, `x:Class` `ForzaUI.A_PauseMenuInitialDrive`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)); `Shared_TiledMenus` (11 theme folders, 9 versions (Dim/Silver: +18/-5 lines; GlassArt/GlassArt-Chase: +20/-5 lines; Glass: +19/-5 lines; Glass-Light: +19/-5 lines; Neon: +19/-5 lines; Tint: +19/-5 lines; Tint60: +19/-5 lines; Tint75: +19/-5 lines; Tint85: +19/-5 lines); VCCC-MonoMenus (loose) (+26/-15 lines; adds `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerLeftOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerRightOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll`)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L4 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L85 |
| `A_Style_Control_ControllerMapping` | Style | `Global_Controls:689` |  | Style | L58 |
| `A_Style_Control_WheelMapping` | Style | `Global_Controls:912` |  | Style | L62 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L94 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L57, L182 |
| `A_Style_FrameworkElement_FadeOnlyTransition_0` | Style | `Global_Transitions:436` |  | Style | L270 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L88 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L91 |
| `A_Style_Grid_Tiled_TextMenu` | Style | `Shared_TiledMenus:1271` | 370 x auto | Style | L186 |
| `A_Style_FZButton_Tiled_TextMenu` | Style | `Shared_TiledMenus:1280` | - x 50 | BasedOn | L40 |

Local templates and styles (2): `A_Style_Button_PauseMenuInitialDrive` (Style L39-49), `A_Style_Control_Loading_ControllerMappingIE_Pause` (Style L51-71).

Other local resources (2): MappingConverter 2.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553).

Data paths bound in the scene file (13 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `CurrentEventState` L252, L253, `ExitToDesktopCommand` L260, `QuitEventCommand` L232, `RestartEventCommand` L207, `SettingsCommand` L199
- Style in FZButton L206: `CanRestartEvent` L216
- Style in FZButton L231: `CanQuitEvent` L241
- Value in Setter L54 < Style A_Style_Control_Loading_ControllerMappingIE_Pause: `IsWheel` L59, L63
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(local:TileMenuNavigationManager.TileState)` L43, `.` L2
- explicit `Source`: `PART_UISceneContext : IsPC` L259

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Control_ControllerMapping` (`Global_Controls`): `CurrentControls` L703, `CurrentControls.AString` L873, L879, `CurrentControls.BString` L850, L856, `CurrentControls.BackString` L795, L801, `CurrentControls.DPadDownString` L773, L779, `CurrentControls.DPadLeftString` L762, L768, `CurrentControls.DPadRightString` L784, L790, `CurrentControls.DPadUpString` L751, L757, `CurrentControls.LBString` L729, L735, `CurrentControls.LTString` L718, L724, `CurrentControls.LThumbString` L740, L746, `CurrentControls.RBString` L828, L834, `CurrentControls.RTString` L817, L823, `CurrentControls.RThumb1String` L884, L890, `CurrentControls.RThumb2String` L895, L901, `CurrentControls.StartString` L806, L812, `CurrentControls.XString` L861, L867, `CurrentControls.YString` L839, L845
- `A_Style_Control_WheelMapping` (`Global_Controls`): `CurrentControls` L920, `CurrentControls.AString` L1053, L1059, `CurrentControls.BString` L1031, L1037, `CurrentControls.BackString` L998, L1004, `CurrentControls.ClutchPathVisible` L1095, `CurrentControls.ClutchTextVisible` L1101, `CurrentControls.DPadDownString` L974, L980, `CurrentControls.DPadRightString` L986, L992, `CurrentControls.DPadUpString` L962, L968, `CurrentControls.InvertHandbrakeClutch` L1107, `CurrentControls.LBString` L950, L956, `CurrentControls.LTString` L1111, L1117, `CurrentControls.LThumbString` L937, L944, `CurrentControls.RBString` L1009, L1015, `CurrentControls.RTString` L1122, L1128, `CurrentControls.StartString` L1064, L1070, `CurrentControls.XString` L1042, L1048, `CurrentControls.YString` L1020, L1026
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27

Textures named inside its shared templates (`Shared_*` only; 4 files): `media/UI/textures/Anthem.zip : Icons/TiledMenus/Toggle_Disabled.swatchbin` (Shared_TiledMenus:875, Shared_TiledMenus:877), `media/UI/textures/Anthem.zip : Icons/TiledMenus/Toggle_Enabled.swatchbin` (Shared_TiledMenus:876), `media/UI/textures/Anthem.zip : Icons/TiledMenus/SlotMenu/Locked.swatchbin` (Shared_TiledMenus:1169), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (66; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L78), `PART_HelpPanel` (ControllerButtonPanel L93), `PART_GROUP_Campaign` (FZButton L105), `PART_GROUP_Cars` (FZButton L106), `PART_GROUP_MyHorizon` (FZButton L107), `PART_GROUP_Online` (FZButton L108), `PART_GROUP_CreativeHub` (FZButton L109), `PART_GROUP_Store` (FZButton L110), `PART_SCOPE_Campaign` (Grid L114), `PART_Button_Campaign_FestivalPass` (FZButton L115), `PART_Button_Campaign_SaveAndSync` (FZButton L116), `PART_Button_Campaign_ExitToDesktop` (FZButton L117), `PART_Button_Campaign_CampaignProgress` (FZButton L118), `PART_Button_Campaign_GoldenPath` (FZButton L119), `PART_Button_Campaign_Settings` (FZButton L120), `PART_Button_Campaign_Map` (FZButton L121), `PART_Button_Campaign_QuitEvent` (FZButton L122), `PART_Button_Campaign_RestartEvent` (FZButton L123), `PART_SCOPE_MyHorizon` (Grid L126), `PART_Button_MyHorizon_MessageCenter` (MessagesLiveTile L127), `PART_Button_MyHorizon_Badges` (FZButton L128), `PART_Button_MyHorizon_Stats` (FZButton L129), `PART_Button_MyHorizon_Tombola` (FZButton L130), `PART_Button_MyHorizon_SuperTombola` (FZButton L131), `PART_Button_MyHorizon_EstateMenu` (FZButton L132), `PART_Button_MyHorizon_BarnFindBlueprint` (FZButton L133), `PART_Button_MyHorizon_DroneMode` (FZButton L134), `PART_Button_MyHorizon_CustomiseCharacter` (FZButton L135), `PART_SCOPE_Online` (Grid L138), `PART_Button_Online_HorizonOpen` (FZButton L139), `PART_Button_Online_Rivals` (FZButton L140), `PART_Button_Online_HorizonOnline` (FZButton L141), `PART_Button_Online_HorizonSolo` (FZButton L142), `PART_Button_Online_PlayerList` (FZButton L143), `PART_Button_JoinFriend` (FZButton L144), `PART_Button_Online_Convoy` (FZButton L145), `PART_Button_Online_QuickChat` (FZButton L146), `PART_SCOPE_CreativeHub` (Grid L149), `PART_Button_CreativeHub_MyShowroom` (FZButton L150), `PART_Button_CreativeHub_Photos` (FZButton L151), `PART_Button_CreativeHub_Blueprints` (FZButton L152), `PART_Button_CreativeHub_Tunings` (FZButton L153), `PART_Button_CreativeHub_VinylGroups` (FZButton L154), `PART_Button_CreativeHub_PhotoMode` (FZButton L155), `PART_Button_CreativeHub_Paints` (FZButton L156), `PART_Button_Browse_Estates` (FZButton L157), `PART_Button_Browse_Garage_Layouts` (FZButton L158), `PART_SCOPE_Cars` (Grid L161), `PART_Button_Cars_CarMastery` (FZButton L162), `PART_Button_Cars_GoToAutoshow` (FZButton L163), `PART_Button_Cars_TreasureCars` (FZButton L164), `PART_Button_Cars_BarnFinds` (FZButton L165), `PART_Button_Cars_TuneCar` (FZButton L166), `PART_Button_Cars_MyCars` (FZButton L167), `PART_Button_Cars_Horn` (FZButton L168), `PART_SCOPE_Store` (Grid L171), `PART_Button_Store_CarPacks` (FZButton L172), `PART_Button_Store_Upsell` (MarketplaceFeaturedLiveTile L173), `PART_Button_Store_TreasureMap` (FZButton L174), `PART_Button_Store_SeasonPass` (FZButton L175), `PART_MenuContent` (Decorator L185), `PART_IE_Settings_Button` (FZButton L195), `Page` (PauseMenuTiled L1), `TopBar` (PlayerBarControl L88), `BottomBar` (ContentControl L91), `A_ControllerLoadingForeground` (Grid L181).

#### A_PauseMenuEmptyScene

`Scenes/Anthem/A_PauseMenuEmptyScene.xaml`, 22 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_PauseMenuEmptyScene`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L12 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L18 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L13 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L15 |

Element types with an implicit (keyless) style: `ControllerButtonPanel` (Global_DefaultStyles:553).

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27

Textures named inside its shared templates (`Shared_*` only; 1 files): `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (3; `PART_` names are looked up by code, inferred from the WPF convention): `PART_HelpPanel` (ControllerButtonPanel L17), `TopBar` (PlayerBarControl L13), `BottomBar` (ContentControl L15).

### Options and settings

#### A_OptionsMenu

`Scenes/Anthem/A_OptionsMenu.xaml`, 746 lines. Root `<OptionsMenu>`, `x:Class` `-`, page style none in markup (set in code or by the root type, inferred).

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Theme_Default`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | BasedOn | L19 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L537 |
| `A_Style_FZTextBlock_OptionText` | Style | `Global_Controls:571` |  | Style | L66 |
| `A_Style_ScrollBar_Default` | Style | `Global_Controls:1310` |  | Style | L659 |
| `A_Style_Control_Checkbox_Radio` | Style | `Global_Controls:1863` | 48 x 48 | Style | L140 |
| `A_Style_ControllerButtonControl_Default` | Style | `Global_DefaultStyles:463` |  | BasedOn, Style | L257, L266, L390 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L547 |
| `H_Style_Text_Description_Body_16px` | Style | `Global_KitParts:50` |  | BasedOn | L366, L378 |
| `H_Style_TemplatedWrapper_ScreenTitle` | Style | `Global_KitParts:170` |  | BasedOn | L231 |
| `H_ControlTemplate_TextMenu_Default` | ControlTemplate | `Global_KitParts:1171` |  | Template | L609, L672 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | BasedOn | L192 |
| `A_Style_Border_ScenePadding` | Style | `Global_Sizes:93` |  | Style | L578 |
| `A_Style_FrameworkElement_DefaultTransition` | Style | `Global_Transitions:17` |  | Style | L586, L595 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L540 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L544 |
| `A_ControlTemplate_SidePanel` | ControlTemplate | `Shared_OptionsScreens:110` |  | Template | L640 |
| `H_Style_Text_ListOptionLabel` | Style | `Shared_OptionsScreens:219` |  | Style | L127, L136 |
| `H_Style_Text_ListOptionLabelForAutoScroll` | Style | `Shared_OptionsScreens:259` |  | Style | L327 |
| `A_Style_ListBoxItem_TextMenu_OptionsMenuItems` | Style | `Shared_OptionsScreens:1008` |  | ItemContainerStyle | L683 |
| `A_Style_ListBoxItem_TextMenu_Gaps` | Style | `Shared_TextMenus:992` |  | ItemContainerStyle | L618 |

Local templates and styles (17): `A_Style_Background_NonInteractive` (Style L10-15), `CategoryItemTemplate` (DataTemplate L30-119), `A_Style_Control_EmptyItemStyle` (Style L150-167), `OnTopWhenFocusInside` (Style L168-180), `A_Style_Grid_HUDSafeFrameIndicators` (Style L190-215, Auto x Auto), `A_Style_FZMaterial_HUDSafeFrameIndicator` (Style L217-227, 64 x 64), `H_Style_Options_Title` (Style L229-238), `A_Style_SidePanel_Options` (Style L240-247), `A_Style_SidePanelDetails_Options` (Style L249-255), `A_Style_ControllerButtonControl_FullscreenPreviewButton` (Style L257-264), `A_Style_ControllerButtonControl_LivePreviewButton` (Style L266-273), `A_Style_SidePanelPreview_Options` (Style L304-310), `A_Style_ContentPresenter_PerformancePanelPresenter` (Style L312-319), `A_Style_FZRun_Description_Markup_HIGHLIGHT` (Style L343-345), `A_Style_InfoPanel_Text` (Style L366-372), `A_Style_InfoPanel_Text_Header` (Style L374-376), `A_Style_InfoPanel_ServiceStatusText` (Style L378-381).

Other local resources (8): MappingConverter 5, Double 2, ColorAlias 1.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11), `ScrollBar` (Shared_TextMenus:38), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (109 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Categories` L617, `Categories.Count` L604, `CurrentCategory.Options.IsDirty` L737, `CurrentCategory.Options.OptionsView` L682, `CurrentCategory.Options.SaveCommand` L471, `IsInPauseFlow` L541, `OptionsFocus` L606, L670, `PerformancePanel` L639, `SelectCommand` L467, `SelectCommandText` L550, `SelectedOption.PreviewText` L565, L569
- DataTemplate CategoryItemTemplate: `Active` L100, `Current` L92, `Title` L57, L77
- Resources in OptionsMenu L1: `ConnStats` L435, L438, L439, `Current` L140, `DataVersion` L410, `NarratorNetworkStatus` L395, `NetworkFeaturesOnline` L425, L426, L432, `SelectedPreview` L301, `ServerHostName` L447, L450, L451, `ServerRegion` L441, L444, L445, `ShowWarningIcon` L336, `Spinner` L146, `ThumbnailPath` L279, L289, `Title` L137, L326, `Version` L406
- Style A_Style_ContentPresenter_PerformancePanelPresenter: `CurrentCategory.ShowsPerformancePanel` L316
- Style A_Style_ControllerButtonControl_FullscreenPreviewButton: `SelectedOption.PreviewText` L259
- Style A_Style_ControllerButtonControl_LivePreviewButton: `SelectedOption.PreviewText` L268
- Style A_Style_Grid_HUDSafeFrameIndicators: `OptionsFocus` L209, `SelectedOption.ShowSafeFrame` L204
- Style A_Style_InfoPanel_ServiceStatusText: `NetworkFeaturesOnline` L379, L380
- Style A_Style_SidePanelDetails_Options: `CurrentCategory.Details` L252
- Style H_Style_Options_Title: `Categories.Count` L234, `SelectedCategory.Title` L235, `Title` L232
- Style in PageInputHandler#FullscreenPreviewButtonInput L487: `OptionsFocus` L494, `SelectedOption.FullscreenPreviewCommand` L492, `SelectedOption.Preview.SelectedPreview` L498
- Style in PageInputHandler#ItemXButtonInput L519: `OptionsFocus` L529, `ShowAccountPickerPopupCommand` L524
- Style in PageInputHandler#PreviewButtonInput L473: `OptionsFocus` L480, `SelectedOption.PreviewCommand` L478
- Style in PageInputHandler#ResetDefaultButtonInput L505: `CurrentCategory.Options.ResetToDefaultCommand` L510, `OptionsFocus` L512
- Style in WrapListBox#CategoryList L605 items of Categories: `OptionsFocus` L624, `SelectedCategory` L627
- Style in WrapListBox#OptionsList L669 items of CurrentCategory.Options.OptionsView: `OptionsFocus` L688, `SelectedOption` L691
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(FocusManager.FocusedElement)` L740, `(ItemsControl.AlternationIndex)` L64, `.` L2, `CategorySelectedCommand` L20, `Downloaded` L427, `IsKeyboardFocusWithin` L72, `IsKeyboardFocused` L148, `Items.Count` L65
- element-to-element (`ElementName`): `CategoryList.SelectedIndex` L734, `CategoryList.SelectedItem.Description` L244, `FullscreenPreviewButtonInput.Button` L258, L568, `FullscreenPreviewButtonInput.Command` L260, L570, `ItemXButtonInput.Button` L572, `ItemXButtonInput.Command` L574, `ItemXButtonInput.Command.Name` L573, `OptionsList.IsEnabled` L243, L251, L306 (+1), `OptionsList.ScrollWindowMax` L662, `OptionsList.ScrollWindowMin` L661, `OptionsList.ScrollWindowSize` L664, `OptionsList.ScrollWindowValue` L663, `OptionsList.SelectedItem.AuxCommand` L530, `OptionsList.SelectedItem.Description` L241, `OptionsList.SelectedItem.Preview` L307, `OptionsList.SelectedItem.SelectCommand` L24, `OptionsList.SelectedItem.SelectCommandText` L25, `PreviewButtonInput.Button` L267, L564, `PreviewButtonInput.Command` L269, L566, L646, `ResetDefaultButtonInput.Button` L556, `ResetDefaultButtonInput.Command` L558, `SaveButtonInput.Button` L560, `SaveButtonInput.Command` L562, `SelectButtonInput.Button` L549, `SelectButtonInput.Command` L551, `TextBlock.Color` L42, `VirtualizingWrapPanel.IsKeyboardFocusWithin` L80
- explicit `Source`: `PART_UISceneContext : IsPC` L526, `{x:Static SafeFrameSliderOption.SafeFrame} : SafeFrame` L704

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `H_Style_Text_ListOptionLabel` (`Shared_OptionsScreens`): `Title` L222, L230
- `H_Style_Text_ListOptionLabelForAutoScroll` (`Shared_OptionsScreens`): `.` L273
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27
- `H_ControlTemplate_TextMenu_Default` (`Global_KitParts`): `WrapListBox_Margin_Blur` L1191, `WrapListBox_Margin_Negate` L1181, `WrapListBox_Margin_Scroll` L1194, `WrapListBox_SeparatorItemStyle` L1211
- `A_Style_ListBoxItem_TextMenu_OptionsMenuItems` (`Shared_OptionsScreens`): `IsEnabled` L1016, L1021, `IsFocusable` L1012

Textures and videos named in the scene file (4 references, 4 files): `media/UI/textures/Anthem.zip : Icons/Corner.swatchbin` L220, `media/UI/textures/data_bound/ui_symbols.zip : Network_Warning_Breadcrumb.swatchbin` L335, `media/UI/textures/data_bound/ui_symbols.zip : Network_Tick.swatchbin` L357, `media/UI/textures/data_bound/ui_symbols.zip : Network_Warning.swatchbin` L358.

Textures named inside its shared templates (`Shared_*` only; 1 files): `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (18; `PART_` names are looked up by code, inferred from the WPF convention): `PART_SignLanguage_Video` (FZMediaElement L288), `PART_HelpPanel` (ControllerButtonPanel L545), `SelectedItemBackground` (FZMaterial L33), `Arrow` (FZMaterial L37), `TextBlock` (FZTextBlock L54), `TextBlock` (FZTextBlock L124), `CheckBox` (Control L140), `SelectButtonInput` (PageInputHandler L465), `SaveButtonInput` (PageInputHandler L469), `PreviewButtonInput` (PageInputHandler L473), `FullscreenPreviewButtonInput` (PageInputHandler L487), `ResetDefaultButtonInput` (PageInputHandler L505), `ItemXButtonInput` (PageInputHandler L519), `TopBar` (PlayerBarControl L538), `BottomBar` (ContentControl L542), `CategoryDisplayer` (Decorator L601), `CategoryList` (WrapListBox L605), `OptionsList` (WrapListBox L669).

#### A_HUDOptions

`Scenes/Anthem/A_HUDOptions.xaml`, 300 lines. Root `<Page>`, `x:Class` `ForzaUI.A_HudOptions`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L150 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L172 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L158 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | BasedOn | L64 |
| `A_Style_Border_ScenePadding` | Style | `Global_Sizes:93` |  | Style | L162 |
| `A_Style_FrameworkElement_ScreenTilt` | Style | `Global_Transforms:6` |  | Style | L164 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L168, L176 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L152 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L153 |
| `A_Style_DescriptionPanel_Options` | Style | `Shared_OptionsScreens:470` | - x 661 | Style | L178 |
| `A_Style_Slider_Options_InItemsList` | Style | `Shared_OptionsScreens:973` | - x {StaticResource A_Double_TextMenu_Height_Default} | BasedOn | L104, L119 |
| `A_Style_SpinnerControl_Default_InItemsList` | Style | `Shared_Spinners:301` | - x {StaticResource A_Double_TextMenu_Height_Default} | Style | L190, L191, L192, L193, L194, L195 (+18) |
| `A_Style_ListBoxItem_TextMenu_NotFocusable` | Style | `Shared_TextMenus:961` |  | ItemContainerStyle | L184 |
| `A_Style_ListBox_List_Default_ScrollBar` | Style | `Shared_TextMenus:1069` |  | Style | L183 |

Local templates and styles (5): `A_Style_Grid_HUDSafeFrameIndicators` (Style L62-87, Auto x Auto), `A_Style_FZMaterial_HUDSafeFrameIndicator` (Style L89-99, 64 x 64), `A_Style_Slider_Options_DriftHead` (Style L103-116), `A_Style_Slider_Options_HUD_SafeFrameHorizontal` (Style L118-135), `A_Style_Slider_Options_HUD_SafeFrameVertical` (Style L137-144).

Other local resources (32): TileMenuDataItem 29, Double 2, LinearTransformConverter 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697).

Data paths bound in the scene file (66 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `ActivityInviteNotifications` L203, `Anna` L192, `CameraAngle` L190, `CameraAngleOptions` L190, `Convertible` L193, `DriftHeadMotion` L207, `DriftHeadMotionLookSpeed` L212, `DriftHeadMotionOptions` L207, `DriftHeadMotionRange` L215, `DriftHeadMotionStrength` L209, `EnableDrivatarLiveries` L204, `EnablePlayerLiveries` L205, `Ghosts` L200, `HUDSafeFrameHorizontal` L219, `HUDSafeFrameMargin` L272, `HUDSafeFrameVertical` L224, `HideInactiveMouseOnHUD` L230, `HorizonPromoCarLabel` L208, `HorizonPromoCarLabelOptions` L208, `LensEffects` L236, `Map` L191, `MinorNotifications` L202, `NamesOverCars` L197, `OnOffOptions` L191, L192, L193 (+13), `OnlineFreeroamRewindMode` L242, `OnlineFreeroamRewindModeOptions` L243, `PartyPrivacy` L206, `PartyPrivacyOptions` L206, `QuickChat` L194, `RaceFeats` L201, `Tag.Description` L178, `TelemetryDataOut` L247, `TelemetryDataOutAddressOptions` L254, `TelemetryDataOutPortOptions` L260, `Timers` L195, `Units` L199, `UnitsOptions` L199, `WrongWay` L196
- Style A_Style_Slider_Options_HUD_SafeFrameHorizontal: `NormalizedHUDSafeFrameHorizontal` L134
- Style A_Style_Slider_Options_HUD_SafeFrameVertical: `NormalizedHUDSafeFrameVertical` L143
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `DataSource` L10, `Value` L115
- element-to-element (`ElementName`): `HUDSafeFrameHorizontalSpinner.IsKeyboardFocusWithin` L76, `HUDSafeFrameVerticalSpinner.IsKeyboardFocusWithin` L81, `OptionsList..` L11, `OptionsList.SelectedItem` L178
- explicit `Source`: `A_DataItem_DriftHeadEnabled : Heading` L207, `PART_UISceneContext : IsPC` L222, L227, L233 (+1)

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27

Textures and videos named in the scene file (2 references, 2 files): `media/UI/textures/Anthem.zip : Icons/Corner.swatchbin` L92, `media/UI/textures/Anthem.zip : Icons/Titles/Options.swatchbin` L171.

Textures named inside its shared templates (`Shared_*` only; 2 files): `media/UI/textures/Anthem.zip : A_Slider_Center.swatchbin` (Shared_OptionsScreens:742), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (10; `PART_` names are looked up by code, inferred from the WPF convention): `PART_DefaultHelpPanel` (ContentControl L154), `PART_LayoutRoot` (Grid L163), `PART_TelemetryDataOutAddressControl` (SpinnerControl L250), `PART_TelemetryDataOutPortControl` (SpinnerControl L256), `TopBar` (PlayerBarControl L152), `BottomBar` (ContentControl L153), `OptionsList` (CommonListBox L181), `FirstItem` (SpinnerControl L190), `HUDSafeFrameHorizontalSpinner` (Slider L218), `HUDSafeFrameVerticalSpinner` (Slider L223).

#### A_VideoOptions

`Scenes/Anthem/A_VideoOptions.xaml`, 567 lines. Root `<VideoOptions>`, `x:Class` `ForzaUI.A_VideoOptions`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L440 |
| `A_Style_Button_EmptyButton` | Style | `Global_Controls:1421` |  | BasedOn | L274 |
| `A_Style_ControllerButtonControl_Default` | Style | `Global_DefaultStyles:463` |  | BasedOn | L176 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L383 |
| `H_Style_Container_GlassLowBlur_Description` | Style | `Global_Material:167` |  | BasedOn, Style | L60, L337 |
| `A_Style_FZMaterial_FlatPanel_HeaderPill` | Style | `Global_Material:439` |  | Style | L426 |
| `A_Style_Border_ScenePadding` | Style | `Global_Sizes:93` |  | Style | L390 |
| `A_Style_FrameworkElement_ScreenTilt` | Style | `Global_Transforms:6` |  | Style | L392 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L393 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L381 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L382 |
| `A_Style_FZTextBlock_DescriptionBlockBody` | Style | `Shared_OptionsScreens:25` |  | Style | L64 |
| `A_Style_FZTextBlock_SpinnerTitle` | Style | `Shared_OptionsScreens:695` |  | Style | L144 |
| `A_Style_Slider_Options_InItemsList` | Style | `Shared_OptionsScreens:973` | - x {StaticResource A_Double_TextMenu_Height_Default} | BasedOn | L212 |
| `A_Style_SpinnerControl_Default_InItemsList` | Style | `Shared_Spinners:301` | - x {StaticResource A_Double_TextMenu_Height_Default} | BasedOn | L197 |
| `A_ControlTemplate_ListBox_TextMenu_Default` | ControlTemplate | `Shared_TextMenus:153` |  | Template | L459 |
| `A_Style_ListBoxItem_TextMenu_NotFocusable` | Style | `Shared_TextMenus:961` |  | BasedOn | L111 |
| `A_Style_FZTextBlock_SpinnerItem` | Style | `Shared_TextMenus:1083` |  | Style | L148 |

Local templates and styles (15): `A_ControlTemplate_DescriptionPanelContent` (ControlTemplate L59-74), `A_Style_ListBoxItem_List_VideoOptions` (Style L109-127), `A_ControlTemplate_Control_SelectableOption` (ControlTemplate L129-163), `A_Style_ControllerButtonControl_AButton` (Style L176-192), `A_Style_SpinnerControl_Default_VideoOption` (Style L196-209), `A_Style_Slider_Options_Default_VideoOption` (Style L211-227), `A_Style_Slider_Options_Default_VideoOption_SDR` (Style L229-241), `A_Style_Slider_Options_Default_VideoOption_HDR` (Style L243-256), `A_Style_Slider_Options_Default_VideoOption_HDRWhitePoint` (Style L260-272), `A_Style_Default_VideoOptions_Button` (Style L274-293), `A_Style_SpinnerControl_Xbox60HzMode` (Style L295-307), `A_Style_SpinnerControl_ScreenReaderSetting` (Style L309-321), `A_Style_SpinnerControl_AudioPlaybackSystemSetting` (Style L323-335), `A_Style_FZMaterial_GlassPanel_Pill_VideoOptions_HDR` (Style L337-346), `A_Style_FrameworkElement_TitleAndHDRContainer` (Style L362-368).

Other local resources (33): Double 14, TileMenuDataItem 12, MappingConverter 5, NumUnitConverter 1, Storyboard 1.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (74 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `AcceptCommand` L548, L554, `AccessibilityCommand` L530, `AnyOptions` L386, `AudioPlaybackSystemDataSource.PlaybackSystemIndex` L541, `AudioPlaybackSystemDataSource.PlaybackSystemOptions` L542, `Console60HzDataSource.Xbox60HzMode` L535, `Console60HzDataSource.Xbox60HzModeOptions` L536, `HDRContentExposureDefault` L491, `HDRDataSource.HDRContentExposure` L485, `HDRDataSource.HDRLogoBrightness` L417, `HDRDataSource.HDRSaturation` L505, `HDRDataSource.HDRUIExposure` L495, `HDRDataSource.HDRWhitePoint` L474, `HDRUIExposureDefault` L501, `IsInitialBootFlow` L374, L439, L525 (+3), `SDRBrightnessDataSource.Gamma` L466, `ScreenReaderDataSource.ScreenReaderOptions` L518, `ScreenReaderDataSource.ScreenReaderPlatformOverride` L517, `SelectedItem` L461, `SettingsCommand` L524, `Tag.Description` L450
- Style A_Style_ControllerButtonControl_AButton: `IsIE` L180
- Style A_Style_FrameworkElement_TitleAndHDRContainer: `HDRDataSource.HDRWhitePoint` L364
- Style A_Style_Slider_Options_Default_VideoOption: `HDRDataSource` L226
- Style A_Style_Slider_Options_Default_VideoOption_HDR: `HDRDataSource` L250, `IsInitialBootFlow` L251
- Style A_Style_Slider_Options_Default_VideoOption_HDRWhitePoint: `HDRDataSource.HDRWhitePoint` L267, L355
- Style A_Style_Slider_Options_Default_VideoOption_SDR: `SDRBrightnessDataSource` L236
- Style A_Style_SpinnerControl_AudioPlaybackSystemSetting: `AudioPlaybackSystemDataSource` L330
- Style A_Style_SpinnerControl_ScreenReaderSetting: `ScreenReaderDataSource` L316
- Style A_Style_SpinnerControl_Xbox60HzMode: `Console60HzDataSource` L302
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(ItemsControl.AlternationIndex)` L202, L219, L282, `(ListBoxItem.Content).(local:BindingProxy.A)` L113, `(Selector.IsSelected)` L153, `(local:BindingProxy.A)` L147, `(local:BindingProxy.B).(Name)` L179, L182, L185 (+2), `(local:FindSelfIndexInCollection.Index)` L206, L223, L286, `.` L10, `ActualHeight` L137, `ActualWidth` L136, `Content` L65, `SelectedItem` L465, `Tag.Heading` L143, L291, `Value` L471, L482, L492 (+2)
- element-to-element (`ElementName`): `OptionsList.(local:AccumulateSelfOnParent.Output)` L204, L221, L284, `OptionsList.(local:AccumulateSelfOnParent.Output).Count` L208, L225, L288, `OptionsList.SelectedItem` L384, L400, L451
- explicit `Source`: `{local:Loc MyProfile.IDS_VideoOption_HDR_Slider_Notification} : .` L427

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90

Textures and videos named in the scene file (3 references, 3 files): `media/UI/textures/data_bound/HDRImages.zip : CalibrationBG.swatchbin` L373, `media/UI/textures/Anthem.zip : HDR_Forza_Logo.swatchbin` L409, `media/UI/textures/Anthem.zip : Icons/Titles/Options.swatchbin` L441.

Textures named inside its shared templates (`Shared_*` only; 2 files): `media/UI/textures/Anthem.zip : A_Slider_Center.swatchbin` (Shared_OptionsScreens:742), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (17; `PART_` names are looked up by code, inferred from the WPF convention): `PART_HelpPanel` (ControllerButtonPanel L383), `PART_LayoutRoot` (Grid L391), `PART_FirstItem` (SizedSlider L466), `PART_HDRControl` (SizedSlider L474), `PART_SettingsButton` (FZButton L521), `PART_AccessibilityButton` (FZButton L527), `PART_StartGameButton` (FZButton L545), `PART_AcceptButton` (FZButton L551), `Presenter` (ContentPresenter L119), `MouseHitHelper` (FZMaterial L135), `ButtonText` (FZTextBlock L142), `ButtonValue` (FZTextBlock L146), `TopBar` (PlayerBarControl L381), `BottomBar` (ContentControl L382), `BasicOptions` (StackPanel L393), `OptionsList` (WrapListBox L456), `Fader` (FZMaterial L565).

Keyed storyboards: `PART_A_Storyboard_FadeOut` L52.

#### A_InputOptions

`Scenes/Anthem/A_InputOptions.xaml`, 459 lines. Root `<InputOptions>`, `x:Class` `ForzaUI.A_InputOptions`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L387 |
| `A_Style_ScrollBar_Default` | Style | `Global_Controls:1310` |  | Style | L444 |
| `A_Style_Button_EmptyButton` | Style | `Global_Controls:1421` |  | Style | L230 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L365 |
| `H_ControlTemplate_TextMenu_Default` | ControlTemplate | `Global_KitParts:1171` |  | Template | L427 |
| `H_Style_TabBar` | Style | `Global_KitParts:3155` | - x {StaticResource H_Height_TabBar} | Style | L396 |
| `A_Style_FZMaterial_Popup_Background` | Style | `Global_Material:1040` |  | Style | L355 |
| `A_Style_Border_ScenePadding` | Style | `Global_Sizes:93` |  | Style | L379 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | Style | L33 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L384, L392 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L358 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L363 |
| `A_Style_FZTextBlock_DescriptionBlockBody` | Style | `Shared_OptionsScreens:25` |  | BasedOn | L290 |
| `A_ControlTemplate_DescriptionPanel` | ControlTemplate | `Shared_OptionsScreens:152` |  | Template | L403 |
| `A_Style_FZTextBlock_SpinnerTitle` | Style | `Shared_OptionsScreens:695` |  | Style | L252 |
| `A_Style_SpinnerControl_Default` | Style | `Shared_Spinners:287` |  | BasedOn | L130 |
| `A_ControlTemplate_TextMenu_Default` | ControlTemplate | `Shared_TextMenus:617` |  | Value | L339 |
| `A_Style_ListBoxItem_TextMenu_Gaps` | Style | `Shared_TextMenus:992` |  | BasedOn | L334 |
| `A_Style_FZTextBlock_SpinnerItem` | Style | `Shared_TextMenus:1083` |  | Style | L269 |

Local templates and styles (9): `A_Style_Control_RequiredMappingIcon` (Style L20-43), `A_Style_Control_RequiredMappingIcon_Perm` (Style L45-84), `A_Style_StackPanel_ShowRemappingRequirement` (Style L86-126), `A_Style_SpinnerControl_Default_InItemsList_SelfFocusing` (Style L129-152, - x {StaticResource A_Double_TextMenu_Height_Default}), `A_Style_InputOptions_PresetSpinner` (Style L154-183), `A_Style_InputOptions_ToggleSpinner` (Style L185-192), `A_Style_ControllerButton_Unbound` (Style L208-226), `A_Style_FZTextBlock_RequiredMapping` (Style L288-331), `A_Style_ListBoxItem_InputOptions` (Style L333-349).

Other local resources (3): Thickness 2, FZMaterialPresetRoundtangle 1.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11), `ScrollBar` (Shared_TextMenus:38), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (85 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `A_Style_FrameworkElement_LayoutRoot` L455, `Categories` L397, `ChangesMadeInThisTab` L399, `ClearCommand` L361, `Description` L406, `IsInPauseFlow` L359, `SelectedGroupIndex` L398, `ShouldShowRemapButton` L368, `TestPackageMessage` L456
- DataContext `#PART_GroupList.SelectedItem.DataSource` (bound to a named element): `Options` L436, `SelectedItem` L437
- Resources in InputOptions L1: `Name` L251, L282, `OnOffOptions` L204, `Profiles` L197, `SelectedItem` L196, `Value` L268, `ValueScreenReader` L283
- Style A_Style_Control_RequiredMappingIcon_Perm: `IsRemapped` L55, L66, L77, `IsRequiredForController` L52, `IsRequiredForKeyboard` L63, `IsRequiredForWheel` L74
- Style A_Style_ControllerButton_Unbound: `IsRemapped` L211
- Style A_Style_FZTextBlock_RequiredMapping: `ShouldShowRemapButton` L298, L310, L322
- Style A_Style_InputOptions_ToggleSpinner: `Name` L189, `Selection` L191
- Style A_Style_StackPanel_ShowRemappingRequirement: `ShouldShowRemapButton` L94, L106, L118
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(ItemsControl.AlternationIndex)` L257, `(Selector.IsSelected)` L342, `.` L10, `DataContext` L232, `IsFocused` L138, L148, `IsKeyboardFocused` L233, `Items.Count` L258
- element-to-element (`ElementName`): `PART_GroupList.SelectedItem.DataSource` L425, `PART_GroupList.SelectedItem.DataSource.IsControllerDataSource` L53, L93, L160 (+3), `PART_GroupList.SelectedItem.DataSource.IsKeyboardDataSource` L64, L105, L219 (+1), `PART_GroupList.SelectedItem.DataSource.IsLockedToCurrentProfile` L199, `PART_GroupList.SelectedItem.DataSource.IsWheelDataSource` L75, L117, L165 (+2), `PART_GroupList.SelectedItem.DataSource.Options.CurrentItem.SelectedItem.IsDefaultProfile` L56, L67, L78 (+3), `PART_GroupList.SelectedItem.DataSource.RemapInput` L231, `PART_OptionsList.ScrollWindowMax` L446, `PART_OptionsList.ScrollWindowMin` L445, `PART_OptionsList.ScrollWindowSize` L448, `PART_OptionsList.ScrollWindowValue` L447, `PART_OptionsList.SelectedItem` L404, `PART_OptionsList.SelectedItem.IsRemapped` L95, L107, L119 (+3), `PART_OptionsList.SelectedItem.IsRequiredForController` L92, L296, `PART_OptionsList.SelectedItem.IsRequiredForKeyboard` L104, L308, `PART_OptionsList.SelectedItem.IsRequiredForWheel` L116, L320, `RemapButton.IsKeyboardFocusWithin` L278, `x_button.Button` L371, `x_button.Command.Enabled` L373

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_ControlTemplate_TextMenu_Default` (`Shared_TextMenus`): `ItemFuncCommand` L627, L630
- `A_Style_FZMaterial_Popup_Background` (`Global_Material`): `MovingBackgrounds` L1054, L1074
- `H_Style_TabBar` (`Global_KitParts`): `TabHeight` L3250
- `H_ControlTemplate_TextMenu_Default` (`Global_KitParts`): `WrapListBox_Margin_Blur` L1191, `WrapListBox_Margin_Negate` L1181, `WrapListBox_Margin_Scroll` L1194, `WrapListBox_SeparatorItemStyle` L1211

Textures and videos named in the scene file (1 references, 1 files): `media/UI/textures/Anthem.zip : Icons/Titles/Options.swatchbin` L388.

Textures named inside its shared templates (`Shared_*` only; 1 files): `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (14; `PART_` names are looked up by code, inferred from the WPF convention): `PART_HelpPanel` (ControllerButtonPanel L364), `PART_LayoutRoot` (Grid L382), `PART_GroupList` (FZTabButtonsSelector L393), `PART_OptionsList` (WrapListBox L426), `Breadcrumb` (FZMaterial L25), `RemapButton` (FZButton L229), `MouseHitHelper` (FZMaterial L236), `Breadcrumb` (Control L242), `RemapButtonNameText` (FZTextBlock L250), `RemapButtonValueText` (FZTextBlock L267), `TopBar` (PlayerBarControl L358), `x_button` (PageInputHandler L360), `BottomBar` (ContentControl L363), `BasicOptions` (StackPanel L383).

Routed events used by triggers: `GotKeyboardFocus`, `LostKeyboardFocus`, `PreviewNextSel`, `PreviewPrevSel`.

#### A_SettingsPopup

`Scenes/Anthem/A_SettingsPopup.xaml`, 165 lines. Root `<AuctionStartPopup>`, `x:Class` `ForzaUI.Scenes.Anthem.A_AuctionSettings`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L136 |
| `A_Style_FZMaterial_Popup_Background` | Style | `Global_Material:1040` |  | Style | L129 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L139 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L144 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L133 |
| `A_Style_FZTextBlock_TitleInListboxItem` | Style | `Shared_OptionsScreens:701` |  | Style | L72, L79 |
| `A_Style_FZTextBlock_PopupText` | Style | `Shared_Popups:4` | {StaticResource A_Double_PopupTextWidth} x - | Style | L152 |
| `A_Style_ContentControl_PopupTitleBlock` | Style | `Shared_Popups:69` | {StaticResource A_Double_Default_TitleBlock_Width} x - | Style | L147 |
| `A_Style_ContentControl_PopupContentBlock` | Style | `Shared_Popups:106` |  | Style | L150 |
| `A_Style_FZTextBlock_SpinnerTitle_Default` | Style | `Shared_Spinners:275` |  | BasedOn | L47 |
| `A_Style_SpinnerControl_Default_InItemsList` | Style | `Shared_Spinners:301` | - x {StaticResource A_Double_TextMenu_Height_Default} | Style | L24, L41 |
| `A_Style_ListBox_TextMenu` | Style | `Shared_TextMenus:233` |  | BasedOn | L112 |
| `A_Style_ListBoxItem_TextMenu_Gaps` | Style | `Shared_TextMenus:992` |  | BasedOn | L116 |
| `A_ControlTemplate_Button_TextMenu` | ControlTemplate | `Shared_TextMenus:1109` | - x {StaticResource A_Double_TextMenu_Height_Default} | Template | L91 |
| `A_ControlTemplate_Button_ToItemSelect_TextMenu` | ControlTemplate | `Shared_TextMenus:1174` | - x {StaticResource A_Double_TextMenu_Height_Default} | Template | L64 |

Local templates and styles (3): `A_Style_FZTextBlock_SpinnerTitle_Dynamic` (Style L46-49), `A_Style_ListBox_TextMenu_SettingsPopup` (Style L110-113), `A_Style_ListBoxItem_SettingsPopup` (Style L115-121).

Other local resources (3): Double 1, GridLength 1, Thickness 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (23 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `HasMessage` L150, `Message` L151, `SelectedItem` L159, `Settings` L158, `ShowBlur` L127, `Title` L146
- Resources in AuctionStartPopup L1: `Command` L63, `ConfirmCommand` L89, `Enabled` L31, L54, `Name` L23, L40, L71, `Options` L25, L42, `SelectedItem.Text` L77, `SelectedValue` L27, L44, `WrapSelection` L26, L43
- Style A_Style_ListBoxItem_SettingsPopup: `Enabled` L120
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L10, `IsFocused` L95

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZMaterial_Popup_Background` (`Global_Material`): `MovingBackgrounds` L1054, L1074

Named elements (6; `PART_` names are looked up by code, inferred from the WPF convention): `PART_DefaultHelpPanel` (ContentControl L134), `PART_Menu` (CommonListBox L155), `Spinner` (SpinnerControl L22), `Spinner` (SpinnerControl L39), `BottomBar` (ContentControl L132), `MainContent` (StackPanel L140).

#### A_OptionsPopup

`Scenes/Anthem/A_OptionsPopup.xaml`, 87 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_OptionsPopup`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L44 |
| `A_Style_FZMaterial_Popup_Background` | Style | `Global_Material:1040` |  | Style | L38 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L47 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L51 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L41 |
| `A_Style_FZTextBlock_PopupText` | Style | `Shared_Popups:4` | {StaticResource A_Double_PopupTextWidth} x - | Style | L64 |
| `A_Style_ContentControl_PopupTitleBlock` | Style | `Shared_Popups:69` | {StaticResource A_Double_Default_TitleBlock_Width} x - | Style | L54 |
| `A_Style_ContentControl_PopupContentBlock` | Style | `Shared_Popups:106` |  | Style | L58 |
| `A_Style_ListBoxItem_TextMenu_NoGaps` | Style | `Shared_TextMenus:1009` |  | BasedOn | L23 |

Local templates and styles (2): `A_Style_ListBoxItem_TextMenu_SpinnerSetting` (Style L21-26, - x {StaticResource A_Double_TextMenu_Height_Default}), `A_ControlTemplate_ListBox_OptionsList` (ControlTemplate L28-30).

Other local resources (2): Double 2.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (7 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Options.Options` L76, `Title` L53
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L10
- element-to-element (`ElementName`): `OptionsList.SelectedItem.Description.TextDescription` L62, L63, `OptionsList.SelectedItem.SelectCommand` L11, L84

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZMaterial_Popup_Background` (`Global_Material`): `MovingBackgrounds` L1054, L1074

Named elements (5; `PART_` names are looked up by code, inferred from the WPF convention): `PART_DefaultHelpPanel` (ContentControl L42), `BottomBar` (ContentControl L41), `MainContent` (StackPanel L48), `OptionsList` (CommonListBox L72), `SelectButtonInput` (PageInputHandler L82).

#### A_OptionPreviewPopup

`Scenes/Anthem/A_OptionPreviewPopup.xaml`, 51 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_OptionPreviewPopup`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Material`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L44 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L41 |

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553).

Data paths bound in the scene file (5 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Preview` L35
- Resources in Page L1: `FullscreenPath` L15, L20, `SelectedPreview` L28
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L10

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90

Named elements (3; `PART_` names are looked up by code, inferred from the WPF convention): `PART_SignLanguage_Video` (FZMediaElement L19), `PART_HelpPanel` (ControllerButtonPanel L42), `BottomBar` (ContentControl L39).

#### A_PopupPCVideoOptions

`Scenes/Anthem/A_PopupPCVideoOptions.xaml`, 113 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_PopupPCVideoOption`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L8 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L67 |
| `A_Style_FZTextBlock_OptionText` | Style | `Global_Controls:571` |  | Style | L22 |
| `A_Style_Control_Checkbox_Radio` | Style | `Global_Controls:1863` | 48 x 48 | Style | L19 |
| `H_Style_Text_Description_Body_16px_Scrolling` | Style | `Global_KitParts:78` |  | Style | L85 |
| `A_Style_FZMaterial_Popup_Background` | Style | `Global_Material:1040` |  | Style | L59 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L70 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L75 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L63 |
| `A_Style_ContentControl_PopupTitleBlock` | Style | `Shared_Popups:69` | {StaticResource A_Double_Default_TitleBlock_Width} x - | Style | L77 |
| `A_Style_ContentControl_PopupContentBlock` | Style | `Shared_Popups:106` |  | Style | L80 |
| `A_Style_ListBoxItem_TextMenu_Default` | Style | `Shared_TextMenus:947` |  | ItemContainerStyle | L104 |
| `A_Style_ListBox_List_Default_ScrollBar` | Style | `Shared_TextMenus:1069` |  | Style | L100 |

Local templates and styles (3): `A_DataTemplate_ListBoxItem_OptionItem` (DataTemplate L16-39, - x {StaticResource A_Double_TextMenu_Height_Default}), `A_Style_FZRun_Description_Markup_BOLD` (Style L41-44), `A_Style_FZRun_Description_Markup_SUPERSCRIPT` (Style L46-49).

Other local resources (1): MappingConverter 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (14 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Collection` L101, `Message` L82, L86, L90, `SelectedItem` L105, `Title` L78
- DataTemplate A_DataTemplate_ListBoxItem_OptionItem: `IsCurrentSelection` L19, `Name` L21, L36
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(ItemsControl.AlternationIndex)` L28, `(local:MultiStringFormatter.Output)` L87, `.` L9, `IsKeyboardFocusWithin` L33, `Items.Count` L29

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZMaterial_Popup_Background` (`Global_Material`): `MovingBackgrounds` L1054, L1074

Named elements (6; `PART_` names are looked up by code, inferred from the WPF convention): `PART_DefaultHelpPanel` (ContentControl L64), `CheckBox` (Control L19), `TextBlock` (FZTextBlock L20), `BottomBar` (ContentControl L62), `MainContent` (StackPanel L71), `PopupItems` (CommonListBox L99).

#### A_PopupPCVideoSafetyNet

`Scenes/Anthem/A_PopupPCVideoSafetyNet.xaml`, 59 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_PopupPCVideoSafetyNet`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L8 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L23 |
| `A_Style_FZMaterial_Popup_Background` | Style | `Global_Material:1040` |  | Style | L17 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L31 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L36 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L20 |
| `A_Style_FZTextBlock_PopupText` | Style | `Shared_Popups:4` | {StaticResource A_Double_PopupTextWidth} x - | Style | L47, L50 |
| `A_Style_ContentControl_PopupTitleBlock` | Style | `Shared_Popups:69` | {StaticResource A_Double_Default_TitleBlock_Width} x - | Style | L38 |
| `A_Style_ContentControl_PopupContentBlock` | Style | `Shared_Popups:106` |  | Style | L42 |

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (5 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `HideHelpBar` L21, `Message` L45, `TimeRemaining` L49, `Title` L39
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L9

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZMaterial_Popup_Background` (`Global_Material`): `MovingBackgrounds` L1054, L1074

Named elements (3; `PART_` names are looked up by code, inferred from the WPF convention): `PART_HelpPanel` (ControllerButtonPanel L22), `BottomBar` (ContentControl L20), `MainContent` (StackPanel L32).

#### A_StateflowOptionMenu

`Scenes/Anthem/A_StateflowOptionMenu.xaml`, 62 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_CarAquiredActions`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L7 |
| `A_Style_ContentControl_Header` | Style | `Global_Controls:146` |  | Style | L41 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L31 |
| `A_Style_FZTextBlock_OptionText` | Style | `Global_Controls:571` |  | Style | L16 |
| `A_Style_Border_ScenePadding_Opus` | Style | `Global_Sizes:105` |  | Style | L33 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L36 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L29 |
| `A_Style_ListBox_TextMenu_Default` | Style | `Shared_TextMenus:981` |  | Style | L47 |
| `A_Style_ListBoxItem_TextMenu_Gaps` | Style | `Shared_TextMenus:992` |  | ItemContainerStyle | L48 |

Local templates and styles (1): `H_DataTemplate_TextMenu_Default_CarAquired` (DataTemplate L14-21, - x {StaticResource A_Double_TextMenu_Height_Default}).

Other local resources (1): Double 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (9 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Options` L50, `Options.Count` L57, `SelectedItem` L52, `SelectedItem.ScreenReaderText` L53, `Title` L39, L42
- DataTemplate H_DataTemplate_TextMenu_Default_CarAquired: `Text` L17
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L8, `SelectedIndex` L58

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90

Named elements (4; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L27), `PART_DefaultHelpPanel` (ContentControl L30), `PART_List` (CommonListBox L45), `BottomBar` (ContentControl L28).

#### A_FileOptions

`Scenes/Anthem/A_FileOptions.xaml`, 587 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_FileOptions`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L3 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L393 |
| `A_Style_FZTextBlock_OptionText` | Style | `Global_Controls:571` |  | Style | L374 |
| `A_Style_FZMaterial_Popup_Background` | Style | `Global_Material:1040` |  | Style | L384 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L396 |
| `A_Style_FZTextBlock_HorizonB` | Style | `Global_TextStyles:66` |  | BasedOn | L42, L62 |
| `A_Style_FZTextBlock_Body` | Style | `Global_TextStyles:169` |  | Style | L424 |
| `A_Style_FZTextBlock_Heading_ExtraSmallInactive` | Style | `Global_TextStyles:205` |  | BasedOn | L22 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L401 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L387 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L390 |
| `A_Style_DeltaProgressBar_Popularity` | Style | `Shared_CarInfoControls:45` | {Binding Height, RelativeSource={RelativeSource Self}, Converter={StaticResource A_RatingConverter}} x 40 | Style | L566 |
| `A_Style_ContentControl_PopupTitleBlock` | Style | `Shared_Popups:69` | {StaticResource A_Double_Default_TitleBlock_Width} x - | Style | L404 |
| `A_Style_ContentControl_PopupContentBlock_IconFront` | Style | `Shared_Popups:145` |  | Style | L407 |
| `A_Style_ListBox_TextMenu_Default` | Style | `Shared_TextMenus:981` |  | Style | L581 |

Local templates and styles (11): `A_Style_FZTextBlock_TitleElement` (Style L19-38), `A_Style_FZTextBlock_InfoElement` (Style L39-58), `A_Style_FZTextBlock_FileNameElement` (Style L59-78), `A_Style_FZMaterial_Divider` (Style L79-88), `A_Style_FZMaterial_PopularityBacking` (Style L89-107), `A_Style_DockPanel_ShareStats` (Style L108-117), `A_Style_DockPanel_DownloadStats` (Style L118-131), `A_Style_DockPanel_UsageStats` (Style L132-152), `A_Style_DockPanel_LikeStats` (Style L153-173), `A_Style_FZMaterial_Thumbnail` (Style L174-366, - x 280), `A_DataTemplate_TextMenu_FileOption` (DataTemplate L367-377, - x {StaticResource A_Double_TextMenu_Height_Default}).

Other local resources (4): Color 3, Double 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (40 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Creator.FormattedGamertag` L457, `Description` L423, `DownloadCount` L491, `Filename` L559, `IsCarThumbnail` L547, `LikeCount` L531, `Options` L583, `Popularity` L564, L565, `ShareStatus` L475, `ShowDescription` L416, `ShowPrivacy` L464, `ShowShareStats` L569, `Thumbnail` L549, `UseCount` L511
- DataTemplate A_DataTemplate_TextMenu_FileOption: `Text` L373
- Style A_Style_DockPanel_DownloadStats: `ShowShareStats` L124
- Style A_Style_DockPanel_LikeStats: `ShowLikeStats` L166, `ShowShareStats` L159
- Style A_Style_DockPanel_UsageStats: `ShowShareStats` L138, `ShowUsageStats` L145
- Style A_Style_FZMaterial_PopularityBacking: `FileType` L100
- Style A_Style_FZMaterial_Thumbnail: `FileType` L200, L225, L237 (+8), `ShouldShowThumbnail` L191, `ShowShareStats` L229, L256, L297 (+2)
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L4

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZMaterial_Popup_Background` (`Global_Material`): `MovingBackgrounds` L1054, L1074
- `A_Style_DeltaProgressBar_Popularity` (`Shared_CarInfoControls`): `BaseValueWidth` L96

Textures and videos named in the scene file (2 references, 2 files): `media/UI/textures/Anthem.zip : Icons/Titles/PopupSettings.swatchbin` L408, `media/UI/textures/Anthem.zip : DotPatternA.swatchbin` L543.

Textures named inside its shared templates (`Shared_*` only; 3 files): `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star_Large.swatchbin` (Shared_CarInfoControls:22, Shared_CarInfoControls:34), `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star.swatchbin` (Shared_CarInfoControls:26, Shared_CarInfoControls:38), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (7; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L380), `PART_DefaultHelpPanel` (ContentControl L391), `PART_Menu` (CommonListBox L578), `TopBar` (PlayerBarControl L385), `BottomBar` (ContentControl L388), `MainContent` (StackPanel L397), `Value_Popularity` (DeltaProgressBar L562).

### Creative Hub and designs

#### A_UserContentShowroom

`Scenes/Anthem/A_UserContentShowroom.xaml`, 527 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_UserContentShowroom`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +66/-5 lines; Mono: +25/-5 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)); `Shared_GarageMenus` (13 theme folders, one version (+3/-3 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)); `Shared_TiledMenus` (11 theme folders, 9 versions (Dim/Silver: +18/-5 lines; GlassArt/GlassArt-Chase: +20/-5 lines; Glass: +19/-5 lines; Glass-Light: +19/-5 lines; Neon: +19/-5 lines; Tint: +19/-5 lines; Tint60: +19/-5 lines; Tint75: +19/-5 lines; Tint85: +19/-5 lines); VCCC-MonoMenus (loose) (+26/-15 lines; adds `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerLeftOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerRightOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll`)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L397 |
| `A_Style_ContentControl_Header_Custom` | Style | `Global_Controls:119` |  | Style | L331 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L421 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L407 |
| `A_Style_ProgressBar_WaitSpinner` | Style | `Global_Controls:416` | {Binding Height, RelativeSource={RelativeSource Self}} x 59 | Style | L359 |
| `H_Style_Tile_Background_NoTexture` | Style | `Global_KitParts:3731` |  | BasedOn, Style | L34, L206 |
| `A_Style_Border_ScenePadding` | Style | `Global_Sizes:93` |  | Style | L410 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | BasedOn | L55, L73, L101, L313 |
| `A_Style_FrameworkElement_ScreenTilt` | Style | `Global_Transforms:6` |  | Style | L413 |
| `A_Style_FrameworkElement_DefaultTransition` | Style | `Global_Transitions:17` |  | Style | L178, L201 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L417, L426 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L400 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L403 |
| `A_Style_FZTextBlock_CreatorInfo_Gamertag` | Style | `Shared_Carousel:17` |  | Style | L356 |
| `A_Style_FrameworkElement_UserContent_Base` | Style | `Shared_GarageMenus:215` |  | Style | L143, L165 |
| `A_Style_UGC_Text_Style` | Style | `Shared_GarageMenus:277` |  | BasedOn | L127 |
| `A_ControlTemplate_SidePanel` | ControlTemplate | `Shared_OptionsScreens:110` |  | Template | L330 |
| `A_Style_Grid_MotionBlur` | Style | `Shared_TiledMenus:64` |  | Style | L204 |
| `A_Style_FZMaterial_MotionBlurExpander` | Style | `Shared_TiledMenus:65` |  | Style | L205 |
| `A_Style_FZTextBlock_TileText` | Style | `Shared_TiledMenus:112` |  | BasedOn | L110 |
| `A_Style_Button_RootTile` | Style | `Shared_TiledMenus:277` | {Binding Path=(local:TileMenuNavigationManager.GridWidth) ,RelativeSource={RelativeSource Self}, Converter={StaticResource A_LinearTransformConverter_SunriseTileSizeTransform}} x {Binding Path=(local:TileMenuNavigationManager.GridHeight) ,RelativeSource={RelativeSource Self}, Converter={StaticResource A_LinearTransformConverter_SunriseTileSizeTransform}} | BasedOn | L272 |
| `A_Style_FZMaterial_TileShadow` | Style | `Shared_TiledMenus:776` |  | Style | L180, L203 |
| `A_Style_ContentControl_TileSelectionStroke` | Style | `Shared_TiledMenus:831` |  | Style | L190, L247 |

Local templates and styles (16): `A_Style_Left_Button_Background` (Style L32-51), `A_Style_FZTextBlock_SharedCount` (Style L53-69), `A_Style_FZTextBlock_Left_Button_Heading` (Style L71-84), `A_Style_FZMaterial_Left_Button_Icon` (Style L86-97, - x 40), `A_Style_FZTextBlock_DownloadCount` (Style L99-106), `A_Style_FZTextBlock_TileText_CreativeHubTile_Header` (Style L108-123), `A_Style_FZTextBlock_RankText_CreativeHubTile` (Style L125-139), `A_ControlTemplate_SharedIcon` (ControlTemplate L141-161, - x 52), `A_ControlTemplate_RankLevel_CreativeHub` (ControlTemplate L163-174), `A_ControlTemplate_IconTile_Tile` (ControlTemplate L176-198), `A_ControlTemplate_IconTileWithCount` (ControlTemplate L199-264), `A_Style_Button_CreativeHubTile` (Style L271-283, {StaticResource A_CreativeHubTile_Width} x {StaticResource A_CreativeHubTile_Height}), `A_Style_Button_CreativeHubTile_Left` (Style L285-302, {StaticResource A_CreativeHubTile_Width_Left} x {StaticResource A_CreativeHubTile_Height_Left}), `A_FZTextBlock_FollowerCount_Markup_PINK` (Style L304-306), `A_Style_FZTextBlock_FollowerCountTitle` (Style L312-321), `A_ControlTemplate_UserProfileStrip` (ControlTemplate L323-388).

Other local resources (17): Double 10, LinearTransformConverter 4, Color 1, Size 1, MappingConverter 1.

Element types with an implicit (keyless) style: `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (60 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `BlueprintCommand` L461, `Collection[0]` L456, `Collection[1]` L463, `Collection[2]` L470, `Collection[3]` L477, `Collection[4]` L484, `Collection[5]` L491, `Collection[6]` L498, `Collection[7]` L506, `Collection[8]` L513, `CommunityChallengeCommand` L496, `EstateCommand` L511, `GarageLayoutCommand` L518, `IsInPauseFlow` L401, `LiveryCommand` L468, `PhotoCommand` L489, `PropPrefabCommand` L504, `TuningCommand` L475, `VinylCommand` L482, `VisitEstateCommand` L449, `VisitHousesCommand` L438
- ControlTemplate A_ControlTemplate_IconTileWithCount: `UserProfile` L213, L226
- ControlTemplate A_ControlTemplate_IconTile_Tile: `Heading` L185
- ControlTemplate A_ControlTemplate_RankLevel_CreativeHub: `ThreadValue` L169
- ControlTemplate A_ControlTemplate_SharedIcon: `ThreadType` L144
- ControlTemplate A_ControlTemplate_UserProfileStrip: `FollowerCount` L337, `IsSelf` L370, L376, `UserProfile` L351, `UserProfile.FormattedGamertag` L356
- Style A_Style_Button_CreativeHubTile_Left: `IsSelf` L296
- Style A_Style_FZMaterial_Left_Button_Icon: `Icon` L88
- Style A_Style_FZTextBlock_FollowerCountTitle: `FollowerCount` L319
- Style in FZMaterial L371 < ControlTemplate A_ControlTemplate_UserProfileStrip: `IsFollowed` L380
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(BindingProxy.A)` L280, L292, `(BindingProxy.B)` L291, `(TileMenuNavigationManager.LockState)` L37, L62, L80 (+5), `(local:TileMenuNavigationManager.GridX)` L279, L293, `(local:TileMenuNavigationManager.GridY)` L281, `(local:UIPageTransitionManager.TransitionIndex)` L179, L202, `.` L10, `Command.DeniedCommand` L288, `DataContext.DownloadCountValue` L242, `DataContext.SharedCountTitle` L224, `DataContext.SharedCountValue` L217, `Downloaded` L352, `Tag` L212, L225
- element-to-element (`ElementName`): `GamerPicMaterial.Downloaded` L362

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZTextBlock_TileText` (`Shared_TiledMenus`): `UseAlternateColors` L117
- `A_Style_UGC_Text_Style` (`Shared_GarageMenus`): `ThreadValue` L281
- `A_Style_FrameworkElement_UserContent_Base` (`Shared_GarageMenus`): `ThreadLevels.BlueprintThread` L218, `ThreadLevels.EstateThread` L239, `ThreadLevels.GarageLayoutThread` L242, `ThreadLevels.LiveryThread` L221, `ThreadLevels.PhotoThread` L224, `ThreadLevels.PropPrefabThread` L236, `ThreadLevels.SuperSevenThread` L233, `ThreadLevels.TuningThread` L227, `ThreadLevels.VinylThread` L230
- `A_Style_Button_RootTile` (`Shared_TiledMenus`): `(AttachedTileMenu.TileMenuNavigationManager).SelectedMenu.(TileMenuNavigationManager.EnabledMenuIndex)` L337, `Description` L301, L378 (+2), `Heading` L299, L381 (+2)
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27

Textures and videos named in the scene file (6 references, 6 files): `media/UI/textures/data_bound/CreativeHub.zip : locked.swatchbin` L94, `media/UI/textures/data_bound/CreativeHub.zip : downloads.swatchbin` L234, `media/UI/textures/data_bound/CreativeHub.zip : FollowedHeartShadow.swatchbin` L365, `media/UI/textures/data_bound/CreativeHub.zip : FollowedHeart.swatchbin` L371, `media/UI/textures/data_bound/CreativeHub.zip : visit_house.swatchbin` L441, `media/UI/textures/data_bound/CreativeHub.zip : visit_estate.swatchbin` L452.

Textures named inside its shared templates (`Shared_*` only; 10 files): `media/UI/textures/data_bound/CreativeHub.zip : blueprint_events.swatchbin` (Shared_GarageMenus:254), `media/UI/textures/data_bound/CreativeHub.zip : liveries.swatchbin` (Shared_GarageMenus:255), `media/UI/textures/data_bound/CreativeHub.zip : photos.swatchbin` (Shared_GarageMenus:256), `media/UI/textures/data_bound/CreativeHub.zip : tunes.swatchbin` (Shared_GarageMenus:257), `media/UI/textures/data_bound/CreativeHub.zip : vinyl_groups.swatchbin` (Shared_GarageMenus:258), `media/UI/textures/data_bound/CreativeHub.zip : community_challenges.swatchbin` (Shared_GarageMenus:259), `media/UI/textures/data_bound/CreativeHub.zip : prop_prefab.swatchbin` (Shared_GarageMenus:260), `media/UI/textures/data_bound/CreativeHub.zip : estate.swatchbin` (Shared_GarageMenus:261), `media/UI/textures/data_bound/CreativeHub.zip : garage_layout.swatchbin` (Shared_GarageMenus:262), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (28; `PART_` names are looked up by code, inferred from the WPF convention): `PART_TopBar` (PlayerBarControl L399), `PART_DefaultHelpPanel` (ContentControl L404), `PART_LayoutRoot` (Grid L411), `PART_MenuContent` (Grid L429), `PART_SCOPE_Main` (AutoSizeCanvas L431), `PART_Button_Visit_Houses` (FZButton L432), `PART_Button_Visit_Estate` (FZButton L444), `PART_Button_Blueprint` (FZButton L455), `PART_Button_Livery` (FZButton L462), `PART_Button_Tuning` (FZButton L469), `PART_Button_Vinyl` (FZButton L476), `PART_Button_Photo` (FZButton L483), `PART_Button_CommunityChallenge` (FZButton L490), `PART_Button_PropPrefab` (FZButton L497), `PART_Button_Estate` (FZButton L505), `PART_Button_GarageLayout` (FZButton L512), `SharedIcon` (FZMaterial L142), `RankText` (FZTextBlock L166), `RankTextValue` (FZTextBlock L169), `Container` (Grid L184), `SharedCountText` (FZTextBlock L215), `DownloadCountIcon` (FZMaterial L233), `DownloadCountText` (FZTextBlock L240), `Profile_Root` (DockPanel L325), `Description` (ContentControl L328), `GamerPicContainer` (Grid L342), `GamerPicMaterial` (FZMaterial L344), `BottomBar` (ContentControl L402).

#### A_LoadSaveLivery

`Scenes/Anthem/A_LoadSaveLivery.xaml`, 487 lines. Root `<Page>`, `x:Class` `ForzaUI.A_LoadSave`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +125/-17 lines; Mono: +94/-13 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_CarSelect` (13 theme folders, one version (+22/-3 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)); `Shared_CreationScreens` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +81/-9 lines; Mono: +81/-11 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L398 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L417 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L403 |
| `A_Style_ProgressBar_WaitSpinnerDark` | Style | `Global_Controls:446` |  | Style | L275 |
| `H_Style_ContentControl_ContainerBackground` | Style | `Global_KitParts:1299` |  | BasedOn | L33 |
| `H_Style_TabBar` | Style | `Global_KitParts:3155` | - x {StaticResource H_Height_TabBar} | Style | L423 |
| `H_Style_FullScreenCarousel_EmptyItemStyle` | Style | `Global_KitParts:4622` |  | BasedOn | L47 |
| `H_Style_FullScreenCarousel_ContainerStyle` | Style | `Global_KitParts:4648` |  | BasedOn | L56 |
| `H_Style_FullScreenCarousel_TwoRows` | Style | `Global_KitParts:4720` | - x {StaticResource H_Height_FullScreenCarousel_TwoRows} | Style | L428 |
| `A_Style_Border_ScenePadding_Opus` | Style | `Global_Sizes:105` |  | Style | L406 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | BasedOn, Style | L132, L162, L188, L222, L470 |
| `A_Style_FZTextBlock_HorizonB` | Style | `Global_TextStyles:66` |  | BasedOn | L233 |
| `A_Style_FZTextBlock_InfoLabel` | Style | `Global_TextStyles:219` |  | Style | L96 |
| `A_Style_FZTextBlock_InfoValue` | Style | `Global_TextStyles:226` |  | Style | L106 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L407 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L401 |
| `A_Style_FZMaterial_CarSelectCarouselItem_ItemTitleBackground` | Style | `Shared_CarSelect:328` |  | Style | L250 |
| `A_ControlTemplate_CarouselItemContent_WithBottomHighlightTag` | ControlTemplate | `Shared_Carousel:400` |  | Template | L114, L174 |
| `H_Style_StatDivider_InfoPanel` | Style | `Shared_Carousel:1078` | - x 2 | Style | L446, L449, L455, L476 |
| `H_Style_UserContent_SidePanelItemWithHeader` | Style | `Shared_CreationScreens:189` | - x 44 | BasedOn | L312 |
| `A_Style_ControlTemplate_UserContent_SidePanel_TwoRowsCarousel` | Style | `Shared_CreationScreens:257` | - x 656 | Style | L435 |
| `A_ControlTemplate_UserContent_SidePanel` | ControlTemplate | `Shared_CreationScreens:272` | 284 x - | Template | L434 |
| `H_Style_UserContent_SidePanelItemFollower` | Style | `Shared_CreationScreens:335` | - x 44 | Style | L452 |

Local templates and styles (14): `A_Style_Container_LiveryBackground` (Style L28-31), `A_Style_ContentControl_LiverySelect_ContainerBackground` (Style L33-44), `A_Style_ItemList_EmptyItemStyle` (Style L47-54), `A_Style_FullScreenCarousel_ContainerStyle` (Style L56-77), `H_Style_SidePanelItemWithHeader` (Style L79-111, - x 44), `A_DataTemplate_Carousel_VinylItem` (DataTemplate L113-172), `A_DataTemplate_Carousel_GroupCatalogVinylItem` (DataTemplate L173-216), `A_DataTemplate_Carousel_LockableCarItem_Livery` (DataTemplate L218-296), `H_Style_PrimaryText` (Style L220-229), `H_Style_SecondaryText` (Style L231-240), `H_Style_FrameworkElement_HiddenIfLoading` (Style L298-309), `H_Style_UserContent_SidePanelItemWithHeader_Livery` (Style L311-322), `H_Style_UserContent_SidePanelItemWithHeader_DownloadCount` (Style L324-328), `H_Style_UserContent_SidePanelItemWithHeader_LikeCount` (Style L330-334).

Other local resources (4): Color 3, MultiConverter 1.

Element types with an implicit (keyless) style: `FZTextBlock` (Global_TextStyles:11), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (34 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Categories` L422
- DataContext `#PART_ItemList.SelectedItem` (bound to a named element): `CurrentLayerCount` L469, `IsOnDisc` L439, `UserProfile.IsLocalPlayer` L451
- DataTemplate A_DataTemplate_Carousel_GroupCatalogVinylItem: `DisplayName` L185, `IsFavorite` L201, `IsSavingMode` L176, `Thumbnail` L194
- DataTemplate A_DataTemplate_Carousel_LockableCarItem_Livery: `DateCreated` L269, `DisplayName` L257, `IsNewItem` L243, L281, `IsOnDisc` L267, `IsReady` L244, L276, `Thumbnail` L246, `UserProfile.FormattedGamertag` L262
- DataTemplate A_DataTemplate_Carousel_VinylItem: `CurrentLayerCount` L161, `DisplayName` L128, `IsSavingMode` L116, `Thumbnail` L137
- Style H_Style_FrameworkElement_HiddenIfLoading: `IsLoadingHeader` L305, `IsUpdatingStorefrontInfo` L302
- Style H_Style_UserContent_SidePanelItemWithHeader_DownloadCount: `DownloadCount` L327
- Style H_Style_UserContent_SidePanelItemWithHeader_LikeCount: `LikeCount` L333
- Style H_Style_UserContent_SidePanelItemWithHeader_Livery: `IsLoadingHeader` L318, `IsUpdatingStorefrontInfo` L315
- Value in Setter L101 < Style H_Style_SidePanelItemWithHeader: `.` L107
- Value in Setter L92 < Style H_Style_SidePanelItemWithHeader: `.` L97
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(MultiDataConversion.Output)` L51, L60, `.` L10
- element-to-element (`ElementName`): `PART_ItemList.SelectedItem` L436, L443

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `H_Style_ContentControl_ContainerBackground` (`Global_KitParts`): `DarkItemBackgroundStyle` L1314, `ItemBackgroundStyle` L1304, `UseDarkBg` L1309
- `H_Style_UserContent_SidePanelItemWithHeader` (`Shared_CreationScreens`): `.` L207, L217
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27
- `H_Style_TabBar` (`Global_KitParts`): `TabHeight` L3250
- `A_ControlTemplate_UserContent_SidePanel` (`Shared_CreationScreens`): `IsPopularityEnabled` L276, L288, `Popularity` L282, L283, `UserProfile` L304, L329, `UserProfile.FormattedGamertag` L318
- `H_Style_UserContent_SidePanelItemFollower` (`Shared_CreationScreens`): `.` L353, L368

Textures and videos named in the scene file (6 references, 4 files): `media/UI/textures/Anthem.zip : Icons/Livery/VinylGroups_Checkerboard.swatchbin` L119, `media/UI/textures/Anthem.zip : Icons/Livery/Vinyl_Layers.swatchbin` L153, L463, `media/UI/textures/data_bound/CreativeHub.zip : FollowedHeart.swatchbin` L209, L454, `media/UI/textures/Anthem.zip : Icons/Titles/Car.swatchbin` L416.

Textures named inside its shared templates (`Shared_*` only; 2 files): `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star_Large.swatchbin` (Shared_CarInfoControls:22, Shared_CarInfoControls:34), `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star.swatchbin` (Shared_CarInfoControls:26, Shared_CarInfoControls:38).

Named elements (25; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L339), `PART_LiveryCatalogState` (VisualState L342), `PART_LiveryCatalogState_Save` (VisualState L353), `PART_LiveryGroupState` (VisualState L364), `PART_LiveryGroupState_Save` (VisualState L381), `PART_DefaultHelpPanel` (ContentControl L402), `PART_CategoryList` (FZTabButtonsSelector L420), `PART_ItemList` (WrapListBox L428), `DarkItemBackgroundStyle` (DynamicDataItem L37), `MouseRolloverCornerRadius` (DynamicDataItem L66), `ItemBackgroundContainerControlStyle` (DynamicDataItem L70), `ItemGridRoot` (Grid L117), `NameAndIcon` (DockPanel L121), `NameLabel` (FZMaterial L122), `Icon` (FZMaterial L136), `ItemGridRootGroupCatalog` (Grid L177), `NameAndIcon` (DockPanel L178), `NameLabel` (FZMaterial L179), `Icon` (FZMaterial L193), `Loading` (ProgressBar L273), `TypeStateGroup` (VisualStateGroup L341), `BottomBar` (ContentControl L401), `ContentControl_SceneTitle` (ContentControl L414), `PopularityInfo_Panel` (StackPanel L438), `InfoPanelLayerCount` (Decorator L458).

Visual states: TypeStateGroup (L341): PART_LiveryCatalogState L342, PART_LiveryCatalogState_Save L353, PART_LiveryGroupState L364, PART_LiveryGroupState_Save L381.

#### A_LiveryVinylSelect

`Scenes/Anthem/A_LiveryVinylSelect.xaml`, 331 lines. Root `<Page>`, `x:Class` `ForzaUI.A_LiveryVinylSelect`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 4 VCCC-Minimap builds (UI.zip) (+1/-0 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)); `Shared_CreationScreens` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +81/-9 lines; Mono: +81/-11 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L10 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L228 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L245 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L233 |
| `A_Style_ProgressBar_WaitSpinner` | Style | `Global_Controls:416` | {Binding Height, RelativeSource={RelativeSource Self}} x 59 | Style | L35 |
| `A_Style_ScrollBar_Default` | Style | `Global_Controls:1310` |  | Style | L316 |
| `H_ControlTemplate_Carousel_Default` | ControlTemplate | `Global_KitParts:1111` |  | Template | L301 |
| `H_Style_ContentControl_ContainerBackground` | Style | `Global_KitParts:1299` |  | BasedOn | L102 |
| `H_Style_ContentControl_Carousel_ContainerStyle` | Style | `Global_KitParts:1452` |  | BasedOn | L122 |
| `H_Style_TabBar` | Style | `Global_KitParts:3155` | - x {StaticResource H_Height_TabBar} | Style | L259 |
| `H_Style_Container_GlassHighBlur_Description` | Style | `Global_Material:157` |  | BasedOn | L110 |
| `A_Style_Border_ScenePadding` | Style | `Global_Sizes:93` |  | Style | L236 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | BasedOn | L149 |
| `A_Style_FZTextBlock_HorizonB` | Style | `Global_TextStyles:66` |  | BasedOn | L158, L167 |
| `A_Style_FZTextBlock_InfoLabel` | Style | `Global_TextStyles:219` |  | Style | L280 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L243 |
| `A_Style_FrameworkElement_DefaultTransition_1` | Style | `Global_Transitions:444` |  | Style | L256, L265, L296 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L231 |
| `H_Style_StatDivider_InfoPanel` | Style | `Shared_Carousel:1078` | - x 2 | Style | L282, L286, L290 |
| `H_Style_UserContent_SidePanelItemMultilineWithHeader` | Style | `Shared_CreationScreens:222` |  | Style | L287 |
| `A_Style_ControlTemplate_UserContent_SidePanel_FourRowsCarousel` | Style | `Shared_CreationScreens:267` | - x 652 | Style | L269 |
| `A_ControlTemplate_UserContent_SidePanel` | ControlTemplate | `Shared_CreationScreens:272` | 284 x - | Template | L268 |
| `H_Style_UserContent_SidePanelItemFollower` | Style | `Shared_CreationScreens:335` | - x 44 | Style | L283 |

Local templates and styles (10): `A_Style_FzMaterial_LiveryShape` (Style L18-28, 70 x 70), `A_ControlTemplate_Spinner` (ControlTemplate L32-37, - x 56), `A_DataTemplate_LiveryVinylItem` (DataTemplate L41-100), `A_Style_ContentControl_LiverySelect_ContainerBackground` (Style L102-120), `A_Style_ContentControl_Carousel_ContainerStyle` (Style L121-139, 160 x 160), `A_Style_FrameworkElement_CategoryContainer` (Style L141-145, - x 48), `A_Style_FZTextBlock_CreatorInfoLabel` (Style L147-154), `A_Style_FZTextBlock_FileName` (Style L156-163), `A_Style_FZTextBlock_CreatorInfoValue` (Style L165-172), `A_Style_FZMaterial_RowSeparator` (Style L173-186, - x 1).

Other local resources (6): Double 2, SolidColorBrush 1, LinearTransformConverter 1, Int32 1, MultiConverter 1.

Element types with an implicit (keyless) style: `FZTextBlock` (Global_TextStyles:11), `ScrollBar` (Shared_TextMenus:38), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (30 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `CurrentScreenLocation` L247, `CurrentScreenTitle` L244, `MenuItems` L260
- DataContext `#PART_ItemList.SelectedItem` (bound to a named element): `DateCreated` L289, `Filename` L278
- DataTemplate A_DataTemplate_LiveryVinylItem: `.` L69, `IsFavorite` L94, `IsLocked` L82, `IsReady` L69, L71, `IsStorefrontItem` L43, L55, L67, `LiveryImage` L75, `LiveryImages[0]` L50, `LiveryImages[1]` L62, `XTranslate` L45, L57
- Style A_Style_FrameworkElement_CategoryContainer: `ShowTabs` L143
- Style A_Style_FzMaterial_LiveryShape: `IsDecal` L23
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(Selector.IsSelected)` L42, `.` L11
- element-to-element (`ElementName`): `PART_CategoryList.SelectedItem.LiveryCategoryType` L302, `PART_CategoryList.Visibility` L251, `PART_ItemList.Items.Count` L317, `PART_ItemList.ScrollWindowMax` L322, `PART_ItemList.ScrollWindowMin` L321, `PART_ItemList.ScrollWindowSize` L324, `PART_ItemList.ScrollWindowValue` L323, `PART_ItemList.SelectedItem` L270

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `H_Style_ContentControl_ContainerBackground` (`Global_KitParts`): `DarkItemBackgroundStyle` L1314, `ItemBackgroundStyle` L1304, `UseDarkBg` L1309
- `H_Style_ContentControl_Carousel_ContainerStyle` (`Global_KitParts`): `DropShadowStyle` L1481, `HasPopups` L1552, `ItemBackgroundContainerControlStyle` L1506, `ScaledContainerStyle` L1495
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27
- `H_Style_TabBar` (`Global_KitParts`): `TabHeight` L3250
- `A_ControlTemplate_UserContent_SidePanel` (`Shared_CreationScreens`): `IsPopularityEnabled` L276, L288, `Popularity` L282, L283, `UserProfile` L304, L329, `UserProfile.FormattedGamertag` L318
- `H_Style_UserContent_SidePanelItemFollower` (`Shared_CreationScreens`): `.` L353, L368
- `H_Style_UserContent_SidePanelItemMultilineWithHeader` (`Shared_CreationScreens`): `.` L241, L251

Textures and videos named in the scene file (4 references, 3 files): `media/UI/textures/Anthem.zip : Icons/Pad_Lock.swatchbin` L83, `media/UI/textures/data_bound/CreativeHub.zip : FollowedHeart.swatchbin` L95, L285, `media/UI/textures/Anthem.zip : Icons/Titles/Layers.swatchbin` L246.

Textures named inside its shared templates (`Shared_*` only; 2 files): `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star_Large.swatchbin` (Shared_CarInfoControls:22, Shared_CarInfoControls:34), `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star.swatchbin` (Shared_CarInfoControls:26, Shared_CarInfoControls:38).

Named elements (27; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L200), `PART_InfoAvailableState` (VisualState L203), `PART_InfoUnavailableState` (VisualState L213), `PART_VinylSelectVisualState` (VisualState L216), `PART_DecalSelectVisualState` (VisualState L217), `PART_DefaultHelpPanel` (ContentControl L232), `PART_CategoryList` (FZTabButtonsSelector L257), `PART_ItemList` (WrapListBox L300), `Page` (Page L1), `Spinner` (ProgressBar L33), `FzMaterial_LiveryShape1` (FZMaterial L43), `FzMaterial_LiveryShape2` (FZMaterial L55), `FzMaterial_LiveryShape_UGC` (FZMaterial L70), `Lock` (FZMaterial L81), `FavoritedIcon` (FZMaterial L91), `DarkItemBackgroundStyle` (DynamicDataItem L106), `MouseRolloverCornerRadius` (DynamicDataItem L128), `ItemBackgroundContainerControlStyle` (DynamicDataItem L132), `LiveryVinylInfoStateGroup` (VisualStateGroup L202), `LiveryVisualStateGroup` (VisualStateGroup L215), `BottomBar` (ContentControl L231), `MainContainer` (Grid L237), `ParentStackPanel` (StackPanel L239), `Decorator_CategoryRibbon` (Decorator L252), `InfoPanel` (ContentControl L266), `PopularityInfo_Panel` (StackPanel L273), `ItemContainer` (Grid L295).

Visual states: LiveryVinylInfoStateGroup (L202): PART_InfoAvailableState L203, PART_InfoUnavailableState L213; LiveryVisualStateGroup (L215): PART_VinylSelectVisualState L216, PART_DecalSelectVisualState L217.

#### A_DesignSearch

`Scenes/Anthem/A_DesignSearch.xaml`, 195 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_DesignSearch`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L68 |
| `A_Style_ProgressBar_WaitSpinner` | Style | `Global_Controls:416` | {Binding Height, RelativeSource={RelativeSource Self}} x 59 | Style | L85 |
| `A_Style_FZMaterial_Popup_Background` | Style | `Global_Material:1040` |  | Style | L60 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L71 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L72, L93 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L63 |
| `A_Style_FZTextBlock_PopupText` | Style | `Shared_Popups:4` | {StaticResource A_Double_PopupTextWidth} x - | Style | L82 |
| `A_Style_ContentControl_PopupTitleBlock` | Style | `Shared_Popups:69` | {StaticResource A_Double_Default_TitleBlock_Width} x - | Style | L76 |
| `A_Style_ContentControl_PopupContentBlock` | Style | `Shared_Popups:106` |  | Style | L78 |
| `A_Style_SpinnerControl_Default_InItemsList` | Style | `Shared_Spinners:301` | - x {StaticResource A_Double_TextMenu_Height_Default} | BasedOn | L31 |
| `A_Style_SpinnerControl_Default_InItemsList_Ellipsis` | Style | `Shared_Spinners:313` |  | BasedOn, Style | L44, L177 |
| `A_Style_ListBoxItem_TextMenu_NotFocusable` | Style | `Shared_TextMenus:961` |  | BasedOn, Style | L18, L174, L182 |
| `A_Style_ListBox_TextMenu_Default` | Style | `Shared_TextMenus:981` |  | Style | L96 |
| `A_ControlTemplate_Button_TextMenu` | ControlTemplate | `Shared_TextMenus:1109` | - x {StaticResource A_Double_TextMenu_Height_Default} | Template | L185 |

Local templates and styles (3): `A_Style_ListBoxItem_DesignSearch_NotShareCode` (Style L17-28), `A_Style_SpinnerControl_DesignSearch_NotShareCode` (Style L30-41), `A_Style_SpinnerControl_DesignSearch_NotShareCodeEllipsis` (Style L43-54).

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (29 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `ActionText` L184, `CarClassOptions` L140, `IsSearching` L80, L95, `Keyword1Options` L148, `Keyword2Options` L155, `LabelCreatorOptions` L162, `LabelDescriptionOptions` L170, `LayersOptions` L117, `MakeOptions` L124, `MaxCostOptions` L110, `MinCostOptions` L103, `ModelOptions` L132, `SearchMessage` L81, `ShareCodeOptions` L178, `ShowCarClass` L141, `ShowCreator` L163, `ShowDescription` L171, `ShowLayers` L118, `ShowMake` L125, `ShowMaxCost` L111, `ShowMinCost` L104, `ShowModel` L133, `ShowShareCode` L179, `Title` L77
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L10
- element-to-element (`ElementName`): `PART_ShareCodeSpinner.SelectedIndex` L23, L36, L49

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZMaterial_Popup_Background` (`Global_Material`): `MovingBackgrounds` L1054, L1074

Named elements (18; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L57), `PART_DefaultHelpPanel` (ContentControl L64), `PART_CommonListBox_SpinnerContainer` (CommonListBox L94), `PART_MinCostSpinner` (SpinnerControl L100), `PART_MaxCostSpinner` (SpinnerControl L107), `PART_LayersSpinner` (SpinnerControl L114), `PART_MakeSpinner` (SpinnerControl L121), `PART_ModelSpinner` (SpinnerControl L129), `PART_CarClassSpinner` (SpinnerControl L137), `PART_Keyword1Spinner` (SpinnerControl L145), `PART_Keyword2Spinner` (SpinnerControl L152), `PART_CreatorSpinner` (SpinnerControl L159), `PART_DescriptionSpinner` (SpinnerControl L167), `PART_ShareCodeSpinner` (SpinnerControl L175), `PART_ActionButton` (FZButton L183), `BottomBar` (ContentControl L63), `IdleIndicator` (ProgressBar L83), `MainContent` (StackPanel L90).

#### A_RecommendedDesigns

`Scenes/Anthem/A_RecommendedDesigns.xaml`, 355 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.RecommendedDesigns`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +86/-6 lines; Mono: +87/-7 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_CarSelect` (13 theme folders, one version (+22/-3 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)); `Shared_CreationScreens` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +81/-9 lines; Mono: +81/-11 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L236 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L274 |
| `A_Style_ProgressBar_WaitSpinnerDark` | Style | `Global_Controls:446` |  | Style | L191 |
| `H_Style_TabBar` | Style | `Global_KitParts:3155` | - x {StaticResource H_Height_TabBar} | Style | L280 |
| `H_Style_FullScreenCarousel` | Style | `Global_KitParts:4681` | {Binding Width, RelativeSource={RelativeSource AncestorType=Page}} x {StaticResource H_Height_FullScreenCarousel} | Style | L286 |
| `A_Style_Border_ScenePadding_Opus` | Style | `Global_Sizes:105` |  | Style | L264 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | BasedOn, Style | L74, L331 |
| `A_Style_FZTextBlock_HorizonB` | Style | `Global_TextStyles:66` |  | BasedOn | L103 |
| `A_Style_FZTextBlock_InfoLabel` | Style | `Global_TextStyles:219` |  | Style | L38 |
| `A_Style_FZTextBlock_InfoValue` | Style | `Global_TextStyles:226` |  | Style | L48 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L265 |
| `A_Style_PlayerBarControl_WithTokens` | Style | `Shared_Bars:716` |  | Style | L239 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L242 |
| `A_ControlTemplate_NavigationArrows_FullscreenCarousel` | ControlTemplate | `Shared_CarSelect:1604` |  | Template | L343 |
| `A_Style_Control_NavigationArrows` | Style | `Shared_Carousel:549` |  | Style | L342 |
| `H_Style_StatDivider_InfoPanel` | Style | `Shared_Carousel:1078` | - x 2 | Style | L305, L309, L313, L318, L337 |
| `H_Style_UserContent_SidePanelItemWithHeader` | Style | `Shared_CreationScreens:189` | - x 44 | Style | L303, L306, L310 |
| `A_Style_ControlTemplate_UserContent_SidePanel_ThreeRowsCarousel` | Style | `Shared_CreationScreens:262` | - x 750 | Style | L293 |
| `A_ControlTemplate_UserContent_SidePanel` | ControlTemplate | `Shared_CreationScreens:272` | 284 x - | Template | L292 |
| `H_Style_UserContent_SidePanelItemFollower` | Style | `Shared_CreationScreens:335` | - x 44 | Style | L315 |

Local templates and styles (6): `H_Style_SidePanelItemWithHeader` (Style L22-53, - x 44), `A_ControlTemplate_LiveryStatIcon` (ControlTemplate L55-68, 30 x 30), `A_DataTemplate_Carousel_RecommendedDesignItem` (DataTemplate L70-230), `H_Style_PrimaryText` (Style L72-99), `H_Style_SecondaryText` (Style L101-130), `H_Style_DesignContent` (Style L132-143).

Other local resources (2): Color 2.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (38 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `CanShowShareCode` L259, `DesignCategories` L279, `DesignCollectionDataSource` L288, `DesignCollectionDataSource.IsDownloading` L249, L255, `SelectedCategory` L281, `Title` L272
- DataContext `#PART_ItemList.SelectedItem` (bound to a named element): `CreatorRank` L304, `CurrentLayerCount` L330, `DownloadCount` L308, `IsManufacturingColorOption` L301, `LikeCount` L312, `UserProfile.IsLocalPlayer` L314
- DataTemplate A_DataTemplate_Carousel_RecommendedDesignItem: `DisplayName` L154, `IsCurrent` L186, `IsFavorite` L182, `IsManufacturingColorOption` L197, `IsNewItem` L213, `IsReady` L149, L192, `LargeThumbnail` L165, L170, `Thumbnail` L169, `UserProfile.FormattedGamertag` L161
- Style H_Style_DesignContent: `IsManufacturingColorOption` L138, `IsNewItem` L137
- Value in Setter L34 < Style H_Style_SidePanelItemWithHeader: `.` L39
- Value in Setter L43 < Style H_Style_SidePanelItemWithHeader: `.` L49
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(Selector.IsSelected)` L94, L125, `.` L11, `Content` L65
- element-to-element (`ElementName`): `PART_ItemList.CanSelectNext` L348, `PART_ItemList.CanSelectPrev` L347, `PART_ItemList.ScrollPageNextCommand` L350, `PART_ItemList.ScrollPagePrevCommand` L349, `PART_ItemList.SelectedItem` L294, L300

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27
- `H_Style_TabBar` (`Global_KitParts`): `TabHeight` L3250
- `H_Style_FullScreenCarousel` (`Global_KitParts`): `Width` L4717
- `A_ControlTemplate_UserContent_SidePanel` (`Shared_CreationScreens`): `IsPopularityEnabled` L276, L288, `Popularity` L282, L283, `UserProfile` L304, L329, `UserProfile.FormattedGamertag` L318
- `H_Style_UserContent_SidePanelItemWithHeader` (`Shared_CreationScreens`): `.` L207, L217
- `H_Style_UserContent_SidePanelItemFollower` (`Shared_CreationScreens`): `.` L353, L368
- `A_Style_Control_NavigationArrows` (`Shared_Carousel`): `IsControllerActiveInput` L560

Textures and videos named in the scene file (5 references, 4 files): `media/UI/textures/data_bound/CreativeHub.zip : FollowedHeart.swatchbin` L183, L317, `media/UI/textures/Anthem.zip : A_Current.swatchbin` L187, `media/UI/textures/Anthem.zip : Icons/Titles/Painting.swatchbin` L273, `media/UI/textures/Anthem.zip : Icons/Livery/Vinyl_Layers.swatchbin` L324.

Textures named inside its shared templates (`Shared_*` only; 5 files): `media/UI/textures/Anthem.zip : Icons/scroll_page_arrow_left.swatchbin` (Shared_CarSelect:1613, Shared_Carousel:497), `media/UI/textures/Anthem.zip : Icons/scroll_page_arrow_right.swatchbin` (Shared_CarSelect:1622, Shared_Carousel:506), `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star_Large.swatchbin` (Shared_CarInfoControls:22, Shared_CarInfoControls:34), `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star.swatchbin` (Shared_CarInfoControls:26, Shared_CarInfoControls:38), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (15; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L234), `PART_HelpPanel` (ControllerButtonPanel L243), `PART_DesignCategoryList` (FZTabButtonsSelector L277), `PART_ItemList` (WrapListBox L286), `IconBG` (FZMaterial L56), `Icon` (FZMaterial L62), `IconContainer` (StackPanel L175), `FavoirtedIcon` (ContentControl L180), `CurrentCarIcon` (ContentControl L184), `Loading` (ProgressBar L189), `TopBar` (PlayerBarControl L238), `BottomBar` (ContentControl L241), `ContentControl_SceneTitle` (ContentControl L270), `PopularityInfo_Panel` (StackPanel L296), `InfoPanelLayerCount` (Decorator L320).

#### A_LoadSavePhoto

`Scenes/Anthem/A_LoadSavePhoto.xaml`, 188 lines. Root `<Page>`, `x:Class` `ForzaUI.A_LoadSavePhoto`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 12 theme folders, one version (+9/-2 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_CarSelect` (13 theme folders, one version (+22/-3 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)); `Shared_CreationScreens` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +81/-9 lines; Mono: +81/-11 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L110 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L124 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L112 |
| `A_Style_ProgressBar_WaitSpinnerDark` | Style | `Global_Controls:446` |  | Style | L76 |
| `H_Style_TabBar` | Style | `Global_KitParts:3155` | - x {StaticResource H_Height_TabBar} | Style | L130 |
| `H_Style_FullScreenCarousel_TwoRows` | Style | `Global_KitParts:4720` | - x {StaticResource H_Height_FullScreenCarousel_TwoRows} | Style | L136 |
| `A_Style_Border_ScenePadding_Opus` | Style | `Global_Sizes:105` |  | Style | L115 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | BasedOn | L28 |
| `A_Style_FZTextBlock_HorizonB` | Style | `Global_TextStyles:66` |  | BasedOn | L39 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L117 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L111 |
| `A_ControlTemplate_NavigationArrows_FullscreenCarousel` | ControlTemplate | `Shared_CarSelect:1604` |  | Template | L176 |
| `A_Style_Control_NavigationArrows` | Style | `Shared_Carousel:549` |  | Style | L175 |
| `H_Style_StatDivider_InfoPanel` | Style | `Shared_Carousel:1078` | - x 2 | Style | L156, L161, L165, L170 |
| `H_Style_UserContent_SidePanelItemWithHeader` | Style | `Shared_CreationScreens:189` | - x 44 | Style | L158, L162 |
| `H_Style_UserContent_SidePanelItemMultilineWithHeader` | Style | `Shared_CreationScreens:222` |  | Style | L154 |
| `A_Style_ControlTemplate_UserContent_SidePanel_TwoRowsCarousel` | Style | `Shared_CreationScreens:257` | - x 656 | Style | L144 |
| `A_ControlTemplate_UserContent_SidePanel` | ControlTemplate | `Shared_CreationScreens:272` | 284 x - | Template | L143 |
| `H_Style_UserContent_SidePanelItemFollower` | Style | `Shared_CreationScreens:335` | - x 44 | Style | L167 |
| `H_Style_ContentControl_CustomisationItem_ContainerStyle_TransparentBackground` | Style | `Shared_CreationScreens:407` |  | ItemContainerStyle | L138 |

Local templates and styles (3): `A_DataTemplate_Carousel_PhotoItemContent` (DataTemplate L24-105), `H_Style_PrimaryText` (Style L26-35), `H_Style_SecondaryText` (Style L37-48).

Other local resources (1): MappingConverter 1.

Element types with an implicit (keyless) style: `FZTextBlock` (Global_TextStyles:11), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (25 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `CategoryItems` L129, `Title` L123
- DataContext `#PART_ItemList.SelectedItem` (bound to a named element): `CreatorRank` L155, `DownloadCount` L160, `LikeCount` L164, `ShowCreatorRank` L153, L157, `UserProfile.IsLocalPlayer` L166
- DataTemplate A_DataTemplate_Carousel_PhotoItemContent: `DateCreated` L66, `DisplayName` L57, `IsFavorite` L99, `IsNewItem` L51, L82, `IsReady` L53, L77, `Thumbnail` L70, `UserProfile.FormattedGamertag` L62
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L10, `Downloaded` L72
- element-to-element (`ElementName`): `PART_ItemList.CanSelectNext` L181, `PART_ItemList.CanSelectPrev` L180, `PART_ItemList.ScrollPageNextCommand` L183, `PART_ItemList.ScrollPagePrevCommand` L182, `PART_ItemList.SelectedItem` L145, L151

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27
- `H_Style_TabBar` (`Global_KitParts`): `TabHeight` L3250
- `A_ControlTemplate_UserContent_SidePanel` (`Shared_CreationScreens`): `IsPopularityEnabled` L276, L288, `Popularity` L282, L283, `UserProfile` L304, L329, `UserProfile.FormattedGamertag` L318
- `H_Style_UserContent_SidePanelItemMultilineWithHeader` (`Shared_CreationScreens`): `.` L241, L251
- `H_Style_UserContent_SidePanelItemWithHeader` (`Shared_CreationScreens`): `.` L207, L217
- `H_Style_UserContent_SidePanelItemFollower` (`Shared_CreationScreens`): `.` L353, L368
- `A_Style_Control_NavigationArrows` (`Shared_Carousel`): `IsControllerActiveInput` L560

Textures and videos named in the scene file (2 references, 1 files): `media/UI/textures/data_bound/CreativeHub.zip : FollowedHeart.swatchbin` L100, L169.

Textures named inside its shared templates (`Shared_*` only; 4 files): `media/UI/textures/Anthem.zip : Icons/scroll_page_arrow_left.swatchbin` (Shared_CarSelect:1613, Shared_Carousel:497), `media/UI/textures/Anthem.zip : Icons/scroll_page_arrow_right.swatchbin` (Shared_CarSelect:1622, Shared_Carousel:506), `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star_Large.swatchbin` (Shared_CarInfoControls:22, Shared_CarInfoControls:34), `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star.swatchbin` (Shared_CarInfoControls:26, Shared_CarInfoControls:38).

Named elements (9; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L109), `PART_DefaultHelpPanel` (ContentControl L112), `PART_GalleryCategoryList` (FZTabButtonsSelector L127), `PART_ItemList` (WrapListBox L135), `Loading` (ProgressBar L74), `FavoritedIcon` (FZMaterial L96), `BottomBar` (ContentControl L111), `ContentControl_SceneTitle` (ContentControl L121), `PopularityInfo_Panel` (StackPanel L147).

#### A_LoadSaveTuning

`Scenes/Anthem/A_LoadSaveTuning.xaml`, 1287 lines. Root `<PopupLoadSaveTuneCuration>`, `x:Class` `ForzaUI.A_LoadSaveTuning`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_CarSelect` (13 theme folders, one version (+22/-3 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)); `Shared_GarageMenus` (13 theme folders, one version (+3/-3 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L3 |
| `A_Style_Control_ScreenBackground` | Style | `Global_Controls:11` |  | Style | L492 |
| `A_Style_ContentControl_Header_Custom` | Style | `Global_Controls:119` |  | Style | L882 |
| `A_Style_ContentControl_Header` | Style | `Global_Controls:146` |  | Style | L528, L632 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | Style | L509 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L497 |
| `A_Style_Control_CarClassBadge_Small` | Style | `Global_Controls:559` |  | Style | L424 |
| `A_Style_FZScrollViewer_Default_Vertical` | Style | `Global_Controls:1368` |  | Style | L908 |
| `H_Style_Text_DescriptionTitle` | Style | `Global_KitParts:310` |  | BasedOn | L86 |
| `H_Style_Carousel_Square_10Items` | Style | `Global_KitParts:1623` | 1560 x 156 | Style | L1269 |
| `H_Style_TemplatedElement_CarClassBadge` | Style | `Global_KitParts:1884` | - x 40 | Style | L811, L817 |
| `H_Style_TabBar` | Style | `Global_KitParts:3155` | - x {StaticResource H_Height_TabBar} | Style | L512 |
| `H_Style_Container_GlassHighBlur_Description` | Style | `Global_Material:157` |  | BasedOn | L43 |
| `A_Style_Border_ScenePadding_Opus` | Style | `Global_Sizes:105` |  | Style | L500 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | BasedOn | L69 |
| `A_Style_FZTextBlock_HorizonB` | Style | `Global_TextStyles:66` |  | BasedOn | L49 |
| `A_Style_FZTextBlock_HeaderBlock` | Style | `Global_TextStyles:209` |  | BasedOn | L842 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L505 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L494 |
| `A_Style_DeltaProgressBar_Popularity` | Style | `Shared_CarInfoControls:45` | {Binding Height, RelativeSource={RelativeSource Self}, Converter={StaticResource A_RatingConverter}} x 40 | Style | L592 |
| `A_ControlTemplate_DriveTrainDisplay` | ControlTemplate | `Shared_CarInfoControls:150` |  | Value | L1240 |
| `A_Style_ContentControl_Carousel_ContainerStyle` | Style | `Shared_Carousel:380` |  | BasedOn | L382 |
| `A_Style_FZMaterial_PerformanceChangeArrow` | Style | `Shared_GarageMenus:85` | 17 x 2 | Style | L182 |
| `A_Style_FZMaterial_PerformanceChangeArrowBox` | Style | `Shared_GarageMenus:135` |  | Style | L179 |
| `H_Style_TemplatedWrapper_PerformanceChangeBox` | Style | `Shared_GarageMenus:175` | {Binding ActualHeight, RelativeSource={RelativeSource Self}} x 30 | Style | L222, L416, L676, L684, L702, L720 (+3) |
| `H_Style_Control_UpgradeGrid_EmptyItemStyle` | Style | `Shared_GarageMenus:548` |  | EmptyItemStyle | L1276 |
| `A_Style_Progressbar_Loading_SmallSpinner` | Style | `Shared_LoadingScreens:361` |  | BasedOn, Style | L113, L548 |

Local templates and styles (22): `A_Style_FZRun_LoadSaveTuning_YEAR` (Style L13-19), `A_Style_FZMaterial_ShadowBase_Dynamic` (Style L23-27), `A_Style_FZMaterial_Stats_Background` (Style L41-45), `A_Style_FZTextBlock_Label` (Style L46-65), `A_Style_FZTextBlock_Value` (Style L66-82), `A_Style_FZTextBlock_CarStatHeader` (Style L83-93), `A_Style_FZTextBlock_CarStatLabel` (Style L94-101), `A_Style_FZTextBlock_CarStatValue` (Style L102-109), `A_Style_Progressbar_TuneSetup_SmallSpinner` (Style L110-133), `A_Style_FZMaterial_RowSeparator` (Style L134-150, - x 2), `A_Style_FZMaterial_RowSeparator_CarDetails` (Style L151-158), `H_Style_TemplatedWrapper_PerformanceIcon` (Style L159-189, {Binding ActualHeight, RelativeSource={RelativeSource Self}} x 30), `A_Style_TemplatedElement_Row_CarStat_Numeric` (Style L190-232), `A_Style_TemplatedElement_Row_CarStat_Textual` (Style L233-309), `A_Style_FZMaterial_CarStat_TextContainer` (Style L238-264, 118 x -), `A_Style_TemplatedElement_Row_CarStat_Icons` (Style L310-380), `A_Style_ContentControl_Carousel_ContainerStyle_Tunings` (Style L381-385), `A_Style_FZMaterial_Thumbnail` (Style L387-401), `A_DataTemplate_Carousel_SimpleCarItem_Tuning` (DataTemplate L403-457), `A_Style_FZTextBlock_PolyStatsValueText` (Style L459-471), `A_Style_FZTextBlock_AutoScroll_CarName` (Style L479-486), `A_Style_Control_CarStat_Icon` (Style L1238-1241).

Other local resources (10): Int32 3, Size 1, CornerRadius 1, NumUnitConverter 1, AutoScrollSettings 1, Thickness 1, Color 1, ColorAlias 1.

Element types with an implicit (keyless) style: `FZTextBlock` (Global_TextStyles:11), `PolyStatsControl` (Global_KitParts:3323), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (133 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `Categories` L513, `ItemsCollection` L1268, `Title` L508
- DataContext `#PART_ItemList.SelectedItem.Stats` (bound to a named element): `AeroBalance` L1160, `AeroEfficiency` L1136, `CompareTuneBenchmark.Accel100kphStat` L991, `CompareTuneBenchmark.Accel60Stat` L968, `CompareTuneBenchmark.AeroBalance` L1156, `CompareTuneBenchmark.AeroEfficiency` L1132, `CompareTuneBenchmark.LatG60Stat` L1108, `CompareTuneBenchmark.RoadBalance` L1180, `CompareTuneBenchmark.TopSpeedStat` L944, `CompareTuneSuspension` L1204, `CompareTuneTyreCompound` L1223, L1231, `CurbWeightChange` L1066, `Current.CurbWeight` L1058, `Current.PowerToWeight` L1081, `Current.PowertrainID` L1252, `Current.SimPeakPower` L1011, `Current.SimPeakTorque` L1035, `CurrentTuneBenchmark.Accel100kphStat` L987, `CurrentTuneBenchmark.Accel60Stat` L964, `CurrentTuneBenchmark.AeroBalance` L1152, `CurrentTuneBenchmark.AeroEfficiency` L1128, `CurrentTuneBenchmark.LatG60Stat` L1104, `CurrentTuneBenchmark.RoadBalance` L1176, `CurrentTuneBenchmark.TopSpeedStat` L940, `CurrentTuneSuspension` L1200, `CurrentTuneTyreCompound` L1219, L1227, `IsUsingMPH` L954, L977, `LateralGsChange` L1112, `Mph60Change` L972, `PowerToWeightChange` L1089, `RoadBalance` L1184, `SimPeakPowerChange` L1019, `SimPeakTorqueChange` L1043, `TopSpeedChange` L948, `Upgraded.CurbWeight` L1062, `Upgraded.PowerToWeight` L1085, `Upgraded.PowertrainID` L1256, `Upgraded.SimPeakPower` L1015, `Upgraded.SimPeakTorque` L1039, `kmh100Change` L995
- DataContext `#PART_ItemList.SelectedItem` (bound to a named element): `CarDisplayName` L604, `CarMakeName` L611, `CarYear` L610, `DateCreated` L583, `DisplayName` L527, `HasCarInfoPanelLoaded` L536, L621, `HasCarStatPanelLoaded` L776, L780, L922 (+1), `HasPerformancePanelLoaded` L638, L833, `Popularity` L594, L595, `Stats` L927, `Stats.AccelerationRatingChange` L677, `Stats.BrakingRatingChange` L721, `Stats.Current` L654, `Stats.Current.ClassID` L813, `Stats.Current.PerformanceIndex` L812, `Stats.HandlingRatingChange` L747, `Stats.LaunchRatingChange` L766, `Stats.OffroadRatingChange` L685, `Stats.PerformanceIndexChange` L823, `Stats.SpeedRatingChange` L703, `Stats.Upgraded` L658, `Stats.Upgraded.AccelerationRating` L672, `Stats.Upgraded.BrakingRating` L729, `Stats.Upgraded.ClassID` L819, `Stats.Upgraded.HandlingRating` L741, `Stats.Upgraded.LaunchRating` L761, `Stats.Upgraded.OffroadRating` L693, `Stats.Upgraded.PerformanceIndex` L818, `Stats.Upgraded.SpeedRating` L712, `UserProfile` L546, `UserProfile.FormattedGamertag` L558, `UserProfile.ThreadLevels.TuningThread.ThreadValue` L574
- DataTemplate A_DataTemplate_Carousel_SimpleCarItem_Tuning: `IsNewItem` L414, L433, `IsSavingMode` L445, `Stats.Current.ClassID` L454, `Stats.Current.PerformanceIndex` L450, `Stats.PerformanceIndexChange` L417, `Stats.Upgraded.ClassID` L427, `Stats.Upgraded.PerformanceIndex` L426, `Thumbnail` L409
- Style A_Style_Progressbar_TuneSetup_SmallSpinner: `FetchingItems` L119
- Style in FZTextBlock L834: `FetchingItems` L853
- Value in Setter L193 < Style A_Style_TemplatedElement_Row_CarStat_Numeric: `CarStatChange` L223, `CarStatLabel` L208, `CarStatNew` L225, `CarStatPrevious` L213
- Value in Setter L267 < Style A_Style_TemplatedElement_Row_CarStat_Textual: `CarStatIconNew` L301, `CarStatIconPrevious` L291, `CarStatLabel` L282, `CarStatNew` L302, `CarStatPrevious` L292
- Value in Setter L344 < Style A_Style_TemplatedElement_Row_CarStat_Icons: `CarStatLabel` L359, `CarStatNew` L374, `CarStatPrevious` L367
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `#PART_ItemList.SelectedItem.(MultiStringFormatter.Output)` L612, `#PART_ItemList.SelectedItem.Downloaded` L547, `(ItemContainerGenerator.ItemForItemContainer)` L392, `.` L4, `ActualHeight` L167, `Content` L175, L177, L181, `ImageSource` L398, `IsSelected` L393, `Tag` L461, L467, L468
- element-to-element (`ElementName`): `GamerPic.Downloaded` L554, `PART_ItemList.(BindingProxy.A)` L615, `PART_ItemList.HasItems` L126, L850, `PART_ItemList.SelectedItem` L522
- explicit `Source`: `A_Size_GamerPicSize : Height` L542, `A_Size_GamerPicSize : Width` L543, `{local:Loc CarFlow.IDS_Stat_Accel} : .` L664, `{local:Loc CarFlow.IDS_Stat_Braking} : .` L724, `{local:Loc CarFlow.IDS_Stat_Handling} : .` L736, `{local:Loc CarFlow.IDS_Stat_Launch} : .` L755, `{local:Loc CarFlow.IDS_Stat_Offroad} : .` L687, `{local:Loc CarFlow.IDS_Stat_Speed} : .` L706

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Control_ScreenBackground` (`Global_Controls`): `IsReadyToPlayIntroLoadingString` L26, L27
- `H_Style_TabBar` (`Global_KitParts`): `TabHeight` L3250
- `A_Style_DeltaProgressBar_Popularity` (`Shared_CarInfoControls`): `BaseValueWidth` L96
- `H_Style_TemplatedElement_CarClassBadge` (`Global_KitParts`): `CarClassText` L1902

Textures and videos named in the scene file (2 references, 2 files): `media/UI/textures/Anthem.zip : Tuning/vehicle_background.swatchbin` L532, `media/UI/textures/anthem.zip : tuning/polystats_grid.swatchbin` L641.

Textures named inside its shared templates (`Shared_*` only; 3 files): `media/UI/textures/data_bound/Drivetrain_Icons.zip : Drivetrain_NULL.swatchbin` (Shared_CarInfoControls:163, Shared_CarInfoControls:183), `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star_Large.swatchbin` (Shared_CarInfoControls:22, Shared_CarInfoControls:34), `media/UI/textures/Anthem.zip : Icons/A_Popularity_Star.swatchbin` (Shared_CarInfoControls:26, Shared_CarInfoControls:38).

Named elements (70; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L489), `PART_DefaultHelpPanel` (ContentControl L495), `PART_CategoryList` (FZTabButtonsSelector L511), `PART_ItemList` (WrapListBox L1266), `Icon` (FZMaterial L406), `CarClassBadge` (Control L421), `ContentControl_SceneTitle` (ContentControl L506), `MainContent` (StackPanel L517), `CarInfoPanel` (DockPanel L525), `GamerPic` (FZMaterial L545), `GamerTag` (FZTextBlock L556), `PerformancePanel` (DockPanel L627), `Grid_PerformanceBars` (Grid L639), `CarStatsPanel` (DockPanel L873), `StatsGrid` (StackPanel L926), `CarStatLabel` (DynamicDataItem L933), `CarStatPrevious` (DynamicDataItem L937), `CarStatNew` (DynamicDataItem L941), `CarStatChange` (DynamicDataItem L945), `CarStatLabel` (DynamicDataItem L957), `CarStatPrevious` (DynamicDataItem L961), `CarStatNew` (DynamicDataItem L965), `CarStatChange` (DynamicDataItem L969), `CarStatLabel` (DynamicDataItem L980), `CarStatPrevious` (DynamicDataItem L984), `CarStatNew` (DynamicDataItem L988), `CarStatChange` (DynamicDataItem L992), `CarStatLabel` (DynamicDataItem L1004), `CarStatPrevious` (DynamicDataItem L1008), `CarStatNew` (DynamicDataItem L1012), `CarStatChange` (DynamicDataItem L1016), `CarStatLabel` (DynamicDataItem L1028), `CarStatPrevious` (DynamicDataItem L1032), `CarStatNew` (DynamicDataItem L1036), `CarStatChange` (DynamicDataItem L1040), `CarStatLabel` (DynamicDataItem L1051), `CarStatPrevious` (DynamicDataItem L1055), `CarStatNew` (DynamicDataItem L1059), `CarStatChange` (DynamicDataItem L1063), `CarStatLabel` (DynamicDataItem L1074), `CarStatPrevious` (DynamicDataItem L1078), `CarStatNew` (DynamicDataItem L1082), `CarStatChange` (DynamicDataItem L1086), `CarStatLabel` (DynamicDataItem L1097), `CarStatPrevious` (DynamicDataItem L1101), `CarStatNew` (DynamicDataItem L1105), `CarStatChange` (DynamicDataItem L1109), `CarStatLabel` (DynamicDataItem L1121), `CarStatPrevious` (DynamicDataItem L1125), `CarStatNew` (DynamicDataItem L1129), `CarStatChange` (DynamicDataItem L1133), `CarStatLabel` (DynamicDataItem L1145), `CarStatPrevious` (DynamicDataItem L1149), `CarStatNew` (DynamicDataItem L1153), `CarStatChange` (DynamicDataItem L1157), `CarStatLabel` (DynamicDataItem L1169), `CarStatPrevious` (DynamicDataItem L1173), `CarStatNew` (DynamicDataItem L1177), `CarStatChange` (DynamicDataItem L1181), `CarStatLabel` (DynamicDataItem L1193), `CarStatPrevious` (DynamicDataItem L1197), `CarStatNew` (DynamicDataItem L1201), `CarStatLabel` (DynamicDataItem L1212), `CarStatIconPrevious` (DynamicDataItem L1216), `CarStatIconNew` (DynamicDataItem L1220), `CarStatPrevious` (DynamicDataItem L1224), `CarStatNew` (DynamicDataItem L1228), `CarStatLabel` (DynamicDataItem L1245), `CarStatPrevious` (DynamicDataItem L1249), `CarStatNew` (DynamicDataItem L1253).

#### A_LiveryModeSelect

`Scenes/Anthem/A_LiveryModeSelect.xaml`, 118 lines. Root `<Page>`, `x:Class` `ForzaUI.A_LiveryModeSelect`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)); `Shared_TiledMenus` (11 theme folders, 9 versions (Dim/Silver: +18/-5 lines; GlassArt/GlassArt-Chase: +20/-5 lines; Glass: +19/-5 lines; Glass-Light: +19/-5 lines; Neon: +19/-5 lines; Tint: +19/-5 lines; Tint60: +19/-5 lines; Tint75: +19/-5 lines; Tint85: +19/-5 lines); VCCC-MonoMenus (loose) (+26/-15 lines; adds `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerLeftOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_InnerRightOnly`, `VCCC_Mono_A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll`)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L10 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L26 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L30 |
| `A_Style_FrameworkElement_TiledMenuTransition_0` | Style | `Global_Transitions:458` |  | Style | L31 |
| `A_Style_PlayerBarControl` | Style | `Shared_Bars:696` | - x auto | Style | L20 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L22 |
| `A_ControlTemplate_PatternedBackground` | ControlTemplate | `Shared_TiledMenus:1210` |  | Template | L19 |
| `A_Style_ContentControl_ScreenTitleBlock_Tile_TextMenu` | Style | `Shared_TiledMenus:1262` | 370 x - | Style | L33 |
| `A_Style_Grid_Tiled_TextMenu` | Style | `Shared_TiledMenus:1271` | 370 x auto | Style | L37 |
| `A_Style_FZButton_Tiled_TextMenu` | Style | `Shared_TiledMenus:1280` | - x 50 | Style | L49, L58, L67, L75, L83, L92 (+2) |

Data paths bound in the scene file (1 bindings; DataContext prefixes joined with "."):

- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L11

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90

Textures named inside its shared templates (`Shared_*` only; 4 files): `media/UI/textures/data_bound/DestinationMenu.zip : Pattern_Background.swatchbin` (Shared_TiledMenus:1216), `media/UI/textures/data_bound/DestinationMenu.zip : gradient_strip.swatchbin` (Shared_TiledMenus:1219), `media/UI/textures/Anthem.zip : Icons/TiledMenus/SlotMenu/Locked.swatchbin` (Shared_TiledMenus:1169), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94).

Named elements (14; `PART_` names are looked up by code, inferred from the WPF convention): `PART_DefaultHelpPanel` (ContentControl L23), `PART_LayoutRoot` (Grid L29), `PART_MenuContent` (Grid L35), `PART_SCOPE_Home` (Grid L36), `PART_Button_PaintCar` (FZButton L48), `PART_Button_ApplyDecals` (FZButton L57), `PART_Button_FindDesign` (FZButton L66), `PART_Button_MyDesigns` (FZButton L74), `PART_Button_LoadVinylGroup` (FZButton L82), `PART_Button_CreateVinylGroup` (FZButton L91), `PART_Button_FollowedPlayers` (FZButton L99), `PART_Button_PaintOtherCars` (FZButton L106), `TopBar` (PlayerBarControl L20), `BottomBar` (ContentControl L22).

#### A_LiveryLayerSelect

`Scenes/Anthem/A_LiveryLayerSelect.xaml`, 509 lines. Root `<Page>`, `x:Class` `ForzaUI.A_LiveryLayerSelect`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 13 theme folders, one version (+7/-4 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_CarSelect` (13 theme folders, one version (+22/-3 lines)); `Shared_Carousel` (13 theme folders, one version (+28/-6 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L10 |
| `A_Style_Control_MouseRollover_Outer_All` | Style | `Global_Controls:201` |  | BasedOn | L38 |
| `H_Style_CameraControl` | Style | `Global_Controls:2417` |  | Style | L500 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L313 |
| `H_Style_ScrollBar` | Style | `Global_KitParts:622` | Auto x {DynamicDataBinding ScrollBarThickness, FallbackValue={StaticResource ScrollBarThickness_Default}} | Style | L390 |
| `H_Style_TabButton_SquareIcons` | Style | `Global_KitParts:2993` |  | BasedOn | L245 |
| `H_Style_TabBar_SquareIcons` | Style | `Global_KitParts:3293` | - x 60 | BasedOn | L239 |
| `H_Style_Container_GlassHighBlur_Description` | Style | `Global_Material:157` |  | Style | L375 |
| `A_Style_FZMaterial_FlatPanel_Tile` | Style | `Global_Material:494` |  | BasedOn, Style | L59, L109 |
| `A_Style_Border_ScenePadding_Opus` | Style | `Global_Sizes:105` |  | Style | L346, L498 |
| `A_Style_FZTextBlock_SubHeading` | Style | `Global_TextStyles:165` |  | Style | L176 |
| `A_Style_FZTextBlock_HeaderBlock` | Style | `Global_TextStyles:209` |  | BasedOn | L229 |
| `A_Style_FrameworkElement_DefaultTransition_1` | Style | `Global_Transitions:444` |  | Style | L350, L357, L407, L492 |
| `A_Style_FrameworkElement_DefaultTransition_2` | Style | `Global_Transitions:449` |  | Style | L370 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L310 |
| `A_Style_FZMaterial_RaiseFocusItemBackground` | Style | `Shared_Carousel:114` |  | BasedOn | L71 |
| `A_Style_Carousel_Square_Vertical_Item` | Style | `Shared_Carousel:1050` | {StaticResource A_Double_Carousel_Vertical_Item_Tile_Width} x {StaticResource A_Double_Carousel_Vertical_Item_Total_Height} | Style | L381 |

Local templates and styles (12): `A_Style_Control_MouseRollover_Outer_All_ToggleButton` (Style L38-55), `A_Style_FZMaterial_FlatPanel_IconBackground` (Style L57-62), `A_Style_FZMaterial_ShadowBase_Dynamic` (Style L64-68), `A_Style_FZMaterial_RaiseFocusItemBackground_Dynamic` (Style L70-76), `A_Style_FZMaterial_FlatPanel_IconBackground_VerticalContainer` (Style L78-83, 27 x 27), `A_Style_FZMaterial_FlatPanel_IconBackground_Clipboard` (Style L85-90, 32 x 32), `A_Style_Hideable_Button_Prompt` (Style L92-103), `A_DataTemplate_Layer` (DataTemplate L105-165), `A_ControlTemplate_ClipboardItem` (ControlTemplate L167-227, 172 x 172), `A_Style_FZTextBlock_LayerCount` (Style L229-233), `A_Style_FZTextBlock_LayerMaxCount` (Style L235-237), `H_Style_TabBar_LayerSelect` (Style L239-285, - x 48).

Other local resources (7): UIStoryboard 2, MappingConverter 2, ColorAlias 1, Color 1, CornerRadius 1.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11), `ScrollBar` (Shared_TextMenus:38), `WrapListBox` (Global_KitParts:1105).

Data paths bound in the scene file (62 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `AdvancedCameraControl.DisableMouseCamera` L504, `AdvancedCameraControl.EnableMouseCamera` L507, `ClearMultiSelectState` L301, L304, `CurrentLayerCount` L425, `IsControllerActiveInput` L342, L447, `IsMoreOptionsEnabled` L320, L323, L326 (+4), `IsMultiSection` L332, L358, `IsVisible` L490, `LiveryClipboard` L489, `MaxLayerCount` L427, `MenuItems` L363, `SelectedView` L364, `StartMultiSelect` L307, `ToggleMoreOptionsCommand` L295, L298
- ControlTemplate A_ControlTemplate_ClipboardItem: `IsGroup` L217, `IsLocked` L213, `IsMask` L220, L222, `LiveryImage` L206
- DataTemplate A_DataTemplate_Layer: `IsCreateNew` L108, L156, `IsGroup` L134, `IsLayer` L112, `IsLocked` L142, L144, `IsMask` L137, L139, `IsMultiSelected` L150, `LayerCount` L124, `LiveryImage` L118
- Style A_Style_Hideable_Button_Prompt: `AdvancedCameraEnabled` L94
- Value in Setter L243 < Style H_Style_TabBar_LayerSelect: `Data.IconPath` L246, `Data.Title` L247
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(DynamicData.Data).MouseRolloverCornerRadius` L48, `(local:BindingProxy.B)` L417, `.` L11, `IsMouseOver` L483
- element-to-element (`ElementName`): `ButtonBarDisableMouseCursorMovement..` L365, L386, `ButtonBarEnableMouseCursorMovement..` L366, L387, `ClearMultiSelectStateRoutedEventCommandLeave..` L337, `ClearMultiSelectStateRoutedEventCommandUp..` L336, `PART_LayerItemList.ScrollWindowMax` L393, `PART_LayerItemList.ScrollWindowMin` L392, `PART_LayerItemList.ScrollWindowSize` L395, `PART_LayerItemList.ScrollWindowValue` L394, `PART_LayerSectionList.SelectedItem` L384, `PART_LayerSectionList.SelectedItem.Data.SelectedItem` L385, `StartMultiSelectRoutedEventCommand..` L335, `ToggleMoreOptionsRoutedEventCommand..` L438, `details_toggle_more_options.Button` L444

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZMaterial_RaiseFocusItemBackground` (`Shared_Carousel`): `UseDarkBg` L124
- `H_Style_TabButton_SquareIcons` (`Global_KitParts`): `ButtonWidth` L2998, `IconColor` L3003, `IconHeight` L3008, `IconPath` L2997, `IconWidth` L3007
- `H_Style_ScrollBar` (`Global_KitParts`): `ScrollBarBackgroundMaterial` L665, `ScrollBarHideWhenNotNeeded` L734, `ScrollBarThickness` L653, L751

Textures and videos named in the scene file (10 references, 6 files): `media/UI/textures/Anthem.zip : Paintshop/Checkerboard.swatchbin` L109, L189, `media/UI/textures/Anthem.zip : Paintshop/Layer_Grouped_Icon.swatchbin` L135, L218, `media/UI/textures/Anthem.zip : Paintshop/layer_mask_icon.swatchbin` L140, L223, `media/UI/textures/Anthem.zip : Paintshop/Lock.swatchbin` L145, L214, `media/UI/textures/Anthem.zip : Paintshop/new_layer.swatchbin` L158, `media/UI/textures/Anthem.zip : Paintshop/layer_icon.swatchbin` L420.

Textures named inside its shared templates (`Shared_*` only; 1 files): `media/UI/textures/Anthem.zip : Icons/Garage/Basket_Icon_Carousel.swatchbin` (Shared_Carousel:796).

Named elements (37; `PART_` names are looked up by code, inferred from the WPF convention): `PART_HelpPanel` (ControllerButtonPanel L312), `PART_LayoutRoot` (Border L346), `PART_CategoryRibbon` (Grid L357), `PART_LayerSectionList` (FZButtonsSelector L359), `PART_LayerItemList` (WrapListBox L379), `Page` (Page L1), `Grid_Container` (Grid L106), `Checkerboard` (FZMaterial L109), `FzMaterial_LiveryShape` (FZMaterial L113), `Path_Selected` (Path L149), `Colour` (FZMaterial L183), `Checkerboard` (FZMaterial L187), `Border` (FZMaterial L193), `FzMaterial_LiveryShape` (FZMaterial L202), `TabHeight` (DynamicDataItem L254), `NextOrPreviousWidth` (DynamicDataItem L258), `NextOrPreviousHeight` (DynamicDataItem L262), `ButtonWidth` (DynamicDataItem L266), `IconWidth` (DynamicDataItem L270), `IconHeight` (DynamicDataItem L274), `IconColor` (DynamicDataItem L278), `details_toggle_more_options` (PageInputHandler L295), `ToggleMoreOptionsRoutedEventCommand` (RoutedEventCommand L296), `ClearMultiSelectStateRoutedEventCommandUp` (RoutedEventCommand L299), `ClearMultiSelectStateRoutedEventCommandLeave` (RoutedEventCommand L302), `StartMultiSelectRoutedEventCommand` (RoutedEventCommand L305), `BottomBar` (ContentControl L310), `LiveryStack` (StackPanel L347), `Background` (FZMaterial L374), `ScrollBarHideWhenNotNeeded` (DynamicDataItem L398), `Icon` (FZMaterial L413), `FZ_Material_Background` (FZMaterial L423), `More_Options_Button_Prompt` (Grid L432), `Grid_Clipboard` (Grid L487), `ClipboardElement` (Control L493), `ButtonBarDisableMouseCursorMovement` (RoutedEventCommand L502), `ButtonBarEnableMouseCursorMovement` (RoutedEventCommand L505).

Routed events used by triggers: `UIElement.MouseEnter`, `UIElement.MouseLeave`, `UIElement.MouseLeftButtonDown`, `UIElement.MouseLeftButtonUp`.

### Loading

#### Loading

`Scenes/Anthem/Loading.xaml`, 436 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.Loading`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: VCCC-LoadingScreens (loose) (+350/-12 lines); 8 VCCC-Minimap builds (UI.zip) (+6/-8 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L10 |
| `A_Style_ScreenSize` | Style | `Global_Sizes:60` | {StaticResource A_Double_SceneWidth} x {StaticResource A_Double_SceneHeight} | Style | L387 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L378, L384, L400, L406, L429 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | BasedOn | L116 |
| `A_Style_Control_Loading_StatsDisplay` | Style | `Shared_LoadingScreens:119` |  | Style | L408 |
| `A_Style_Control_Loading_InstallProgress` | Style | `Shared_LoadingScreens:268` |  | Style | L411 |
| `A_Style_ContentControl_VideoLoadingSpinnerWithMessage` | Style | `Shared_LoadingScreens:335` |  | Style | L409 |
| `A_Style_ContentControl_LoadingSpinnerWithMessage` | Style | `Shared_LoadingScreens:372` |  | Style | L410 |
| `A_Style_Control_CyclingLoadingBackground` | Style | `Shared_LoadingScreens:435` |  | Style | L380 |
| `A_Style_Control_Loading_ControllerMappingIE` | Style | `Shared_LoadingScreens:485` |  | Style | L396 |
| `A_Style_FZTextBlock_TransitionTitle` | Style | `Shared_LoadingScreens:509` |  | Style | L421 |
| `A_Style_FZTextBlock_TransitionSubTitle` | Style | `Shared_LoadingScreens:524` |  | Style | L424 |

Local templates and styles (6): `A_Style_FZMaterial_Watermark_Default` (Style L16-36), `A_Style_FZMaterial_Watermark_ExpansionOne` (Style L38-46, 567 x 123), `A_Style_FZMaterial_Watermark_ExpansionTwo` (Style L48-56, 500 x 90), `A_Style_FZMaterial_StaticLoadingBackground` (Style L74-101), `A_Style_FZMaterial_E3ObjectiveLoadingForeground` (Style L103-112), `A_Style_FZTextBlock_E3ObjectivesInstruction` (Style L114-135).

Other local resources (17): KeyTime 14, Color 1, MappingConverter 1, Double 1.

Element types with an implicit (keyless) style: `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (14 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `CurrentVideoTrack` L432, `LoadingReason` L409, L410, `SeasonSubTitle` L425, `SeasonTitle` L422, `Stats` L408
- Style A_Style_FZMaterial_StaticLoadingBackground: `IsInitialExperienceState` L86, L94, `IsWheel` L87, L95
- Style A_Style_FZTextBlock_E3ObjectivesInstruction: `AreE3PrizesAvailable` L130
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `.` L11, `ScaleX` L416, `Visibility` L22

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Control_CyclingLoadingBackground` (`Shared_LoadingScreens`): `CurrentImageAnimation` L468, L473, `CurrentImageBackground` L458, L461
- `A_Style_Control_Loading_ControllerMappingIE` (`Shared_LoadingScreens`): `IsWheel` L491, L492
- `A_Style_Control_Loading_StatsDisplay` (`Shared_LoadingScreens`): `ItemType` L171, L172, `ItemTypePrev` L183, L184, `StatName` L152, L157, `StatValue` L174, L186
- `A_Style_Control_Loading_InstallProgress` (`Shared_LoadingScreens`): `CustomSubtitle` L293, L295, `InstallationMessage` L279, `InstallationProgress` L285, L289 (+1)

Textures and videos named in the scene file (5 references, 5 files): `media/UI/textures/data_bound/PDLC1.zip : Logo.swatchbin (archive not shipped)` L45, `media/UI/textures/data_bound/PDLC2.zip : Logo.swatchbin (archive not shipped)` L55, `media/UI/textures/data_bound/Anthem.zip : LoadingScreensIE/controller.swatchbin` L90, `media/UI/textures/data_bound/Anthem.zip : LoadingScreensIE/wheel.swatchbin` L98, `media/UI/textures/data_bound/Anthem.zip : LoadingScreensIE/E3Objectives.swatchbin` L111.

Textures named inside its shared templates (`Shared_*` only; 1 files): `media/UI/videos/loading_spinner.bk2` (Shared_LoadingScreens:350).

Named elements (27; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L151), `PART_InitialExperience` (VisualState L157), `PART_E3Showfloor` (VisualState L180), `PART_ContinueNoStats` (VisualState L225), `PART_Continue` (VisualState L235), `PART_Install` (VisualState L249), `PART_LoadingWithMessage` (VisualState L263), `PART_Season` (VisualState L277), `PART_SeasonVideoOnly` (VisualState L320), `PART_FMVLoading` (VisualState L357), `PART_Video` (MediaElement L387), `VisualStateGroup` (VisualStateGroup L153), `A_CyclingLoadingBackgrounds` (Decorator L379), `A_VideoLoadingBackgrounds` (Decorator L385), `A_StaticLoadingBackground` (FZMaterial L392), `A_ControllerLoadingForeground` (Grid L394), `A_E3ObjectiveLoadingForeground` (FZMaterial L398), `A_E3ObjectivesInstruction` (Decorator L401), `A_Stats` (Control L408), `A_Spinner` (ContentControl L409), `A_Spinner_ForIE` (ContentControl L410), `A_InstallProgress` (Control L411), `A_TransitionTitle` (Decorator L413), `TextScaler` (ScaleTransform L416), `TitleText` (FZTextBlock L420), `SubTitleText` (FZTextBlock L423), `A_Watermark` (Decorator L431).

Visual states: VisualStateGroup (L153): PART_InitialExperience L157, PART_E3Showfloor L180, PART_ContinueNoStats L225, PART_Continue L235, PART_Install L249, PART_LoadingWithMessage L263, PART_Season L277, PART_SeasonVideoOnly L320, PART_FMVLoading L357.

### Start screen

#### A_Splash

`Scenes/Anthem/A_Splash.xaml`, 328 lines. Root `<Page>`, `x:Class` `ForzaUI.Scenes.Anthem.A_Splash`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 8 VCCC-Minimap builds (UI.zip) (+2/-3 lines); VCCC-StartScreenVideo (loose) (+20/-12 lines); VCCC-StartScreenVideo-NowPlaying (loose) (+55/-12 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Theme_Default`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ControllerButtonControl_Standalone` | Style | `Global_DefaultStyles:512` |  | Style | L276, L289 |
| `A_Style_FZMaterial_GlassPanel_Pill` | Style | `Global_Material:557` |  | BasedOn, Style | L247, L262 |
| `A_Style_FZMaterial_ScreenBackground_MovingBackgroundsOffOnly` | Style | `Global_Material:1020` |  | Style | L223 |
| `A_Style_ScreenSize` | Style | `Global_Sizes:60` | {StaticResource A_Double_SceneWidth} x {StaticResource A_Double_SceneHeight} | Style | L220 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L219, L226 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | BasedOn | L21 |
| `A_Style_FrameworkElement_FadeOnlyTransition_0` | Style | `Global_Transitions:436` |  | BasedOn | L183 |
| `A_Style_ContentControl_BottomLeft` | Style | `Shared_LoadingScreens:394` |  | Style | L242 |
| `A_Style_Text_LoadingSmall` | Style | `Shared_LoadingScreens:400` |  | Style | L281, L294 |
| `A_Style_Control_LoadingMini` | Style | `Shared_LoadingScreens:407` |  | Style | L250 |
| `A_Style_ListBoxItem_TextMenu_Default` | Style | `Shared_TextMenus:947` |  | ItemContainerStyle | L308 |
| `A_Style_ListBox_TextMenu_Default` | Style | `Shared_TextMenus:981` |  | Style | L303 |

Local templates and styles (5): `A_Style_FZTextBlock_WelcomeBase` (Style L21-24), `A_Style_FZTextBlock_Welcome` (Style L26-28), `A_Style_FZTextBlock_WelcomeGamertag` (Style L30-32), `A_Style_FZMaterial_Logo` (Style L169-179, {StaticResource A_Double_LogoWidth} x -), `A_Style_FrameworkElement_SplashFadeOnlyTransition` (Style L181-190).

Other local resources (13): Storyboard 6, BitmapImage 2, UIStoryboard 2, MappingConverter 1, Double 1, Color 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `ControllerButtonControl` (Global_DefaultStyles:537), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (14 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `BootOptions` L309, `Gamertag` L229, L238, `PressAccessibilityRightText` L293, `PressStartRightText` L280, `SelectedIndex` L311, `Version` L314, L315
- Style in FZMaterial#HelpButton L252: `TriggerScreenNarration` L264
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(local:MultiStringFormatter.Output)` L265, `.` L10
- element-to-element (`ElementName`): `ControllerButton.ScreenReaderName` L256, `ControllerButton2.ScreenReaderName` L257
- explicit `Source`: `PART_UISceneContext : LangStr` L172

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_FZMaterial_ScreenBackground_MovingBackgroundsOffOnly` (`Global_Material`): `MovingBackgrounds` L1028

Named elements (19; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L200), `PART_IdleState` (VisualState L203), `PART_LoadingState` (VisualState L205), `PART_PopupShowingState` (VisualState L207), `PART_TransitionToLoadingState` (VisualState L209), `PART_TransitionToLoadingWithPopupShowingState` (VisualState L211), `PART_MainMenuState` (VisualState L213), `PART_Video` (MediaElement L220), `PART_List` (CommonListBox L303), `States` (VisualStateGroup L202), `BlackBG` (FZMaterial L218), `Welcome` (Decorator L229), `TitleLogo` (FZMaterial L244), `LoadingControl` (FZMaterial L246), `HelpButton` (FZMaterial L252), `ControllerButton` (ControllerButtonControl L274), `ControllerButton2` (ControllerButtonControl L287), `Fader` (FZMaterial L323), `EventFire` (EventFire L324).

Visual states: States (L202): PART_IdleState L203, PART_LoadingState L205, PART_PopupShowingState L207, PART_TransitionToLoadingState L209, PART_TransitionToLoadingWithPopupShowingState L211, PART_MainMenuState L213.

Keyed storyboards: `A_Storyboard_IdleState` L34, `A_Storyboard_LoadingState` L46, `A_Storyboard_PopupShowingState` L68, `A_Storyboard_TransitionToLoadingState` L83, `A_Storyboard_TransitionToLoadingWithPopupShowingState` L112, `A_Storyboard_MainMenuState` L138.

### Photo mode

#### A_PhotoMode

`Scenes/Anthem/A_PhotoMode.xaml`, 875 lines. Root `<Page>`, `x:Class` `ForzaUI.A_PhotoMode`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 13 theme folders, one version (+23/-1 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_EventBlueprints` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +19/-11 lines; Mono: +35/-48 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)); `Shared_TextMenus` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/Mono/Neon/Silver/Tint/Tint60/Tint75/Tint85: +27/-7 lines; GlassArt/GlassArt-Chase: +30/-10 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L11 |
| `A_Style_ControllerButtonControl_Default` | Style | `Global_DefaultStyles:463` |  | BasedOn | L307, L321 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L846 |
| `H_Style_StrokeHighlight_Instant` | Style | `Global_KitParts:499` |  | Style | L55 |
| `A_Style_FZMaterial_GlassPanel_NonInteractive` | Style | `Global_Material:535` |  | BasedOn, Value | L47, L62 |
| `A_Style_FZMaterial_GlassPanel_Pill` | Style | `Global_Material:557` |  | Style | L759 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L564, L754, L792, L804, L827 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | BasedOn | L91 |
| `A_Style_FZTextBlock_HorizonB` | Style | `Global_TextStyles:66` |  | BasedOn | L78, L85 |
| `A_Style_FZTextBlock_HorizonC` | Style | `Global_TextStyles:73` |  | BasedOn | L115 |
| `A_Style_FZTextBlock_HorizonD` | Style | `Global_TextStyles:80` |  | BasedOn | L107 |
| `A_Style_FrameworkElement_DefaultTransition_0` | Style | `Global_Transitions:432` |  | Style | L567, L757, L834 |
| `A_Style_FrameworkElement_FadeOnlyTransition_0` | Style | `Global_Transitions:436` |  | Style | L796 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L843 |
| `A_Style_ContentControl_CampaignFlyerFront` | Style | `Shared_EventBlueprints:2079` | {StaticResource A_Double_CampaignSetupFlyerWidth} x {StaticResource A_Double_CampaignSetupFlyerHeight} | Style | L809 |
| `A_Style_FZTextBlock_SpinnerTitle` | Style | `Shared_OptionsScreens:695` |  | BasedOn | L144 |
| `A_Style_FZTextBlock_Slider_Label` | Style | `Shared_OptionsScreens:757` |  | BasedOn | L266 |
| `A_Style_FZTextBlock_Slider_Value` | Style | `Shared_OptionsScreens:768` |  | BasedOn | L258 |
| `A_Style_Slider_Options_Internal` | Style | `Shared_OptionsScreens:935` |  | BasedOn | L255 |
| `A_ControlTemplate_ScrollViewer_Popup_ExternalRightPosition` | ControlTemplate | `Shared_Popups:156` |  | Template | L569 |
| `A_Style_Arrow_Left` | Style | `Shared_Spinners:42` |  | Style | L203 |
| `A_Style_Arrow_Right` | Style | `Shared_Spinners:50` |  | Style | L224 |
| `A_Style_Button_SpinnerArrowButton` | Style | `Shared_Spinners:110` | 28 x 28 | Style | L198, L219 |
| `A_Style_FZTexBlock_SpinnerItem_Default` | Style | `Shared_Spinners:281` |  | BasedOn | L150 |
| `A_Style_SpinnerControl_Default` | Style | `Shared_Spinners:287` |  | Style | L139 |

Local templates and styles (20): `A_Style_FZMaterial_MouseOverMaterial` (Style L36-43), `A_Style_FZMaterial_PanelBackground` (Style L46-49), `A_ControlTemplate_OptionsBackground` (ControlTemplate L51-67, - x min 50), `A_Style_FZTextBlock_TelemetryLabelSmall` (Style L78-83), `A_Style_FZTextBlock_TelemetryValueSmall` (Style L85-89), `A_Style_FZTextBlock_PresetLabel` (Style L91-94), `A_Style_FZTextBlock_SpinnerValue` (Style L96-99), `A_Style_FZTextBlock_SpinnerLabel` (Style L101-104), `A_Style_FZTextBlock_CameraPanelTitle` (Style L106-112), `A_Style_FZTextBlock_CameraPanelValue` (Style L114-120), `A_Style_Control_EffectsSpinner` (Style L123-168, - x 50), `A_Style_FZTextBlock_SpinnerTitle_Dynamic` (Style L143-148), `A_Style_FZTextBlock_SpinnerItem_Dynamic` (Style L149-152), `A_Style_ContentControl_EffectsSpinnerPreset` (Style L170-245, - x 110), `A_Style_Control_Slider` (Style L247-304, - x 50), `A_Style_SizedSlider_PhotoEffects` (Style L254-278), `A_Style_FZTextBlock_SizedSlider_Value` (Style L257-263), `A_Style_FZTextBlock_SizedSlider_Label` (Style L265-269), `A_Style_ControllerButtonControl_ControllerOnly` (Style L306-318), `A_Style_ControllerButtonControl_KeyboardOnly` (Style L320-332).

Other local resources (13): Color 4, Double 4, NumUnitConverter 3, FZMaterialPresetGlassRoundtangle 1, GridLength 1.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (109 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `ActualHeight` L514, `CampaignSetupItem` L810, `CurrentSettings.Altitude` L768, `CurrentSettings.Aperture` L629, `CurrentSettings.BokehShape` L636, `CurrentSettings.Brightness` L662, `CurrentSettings.CarLights` L702, `CurrentSettings.Color` L655, `CurrentSettings.Contrast` L648, `CurrentSettings.Creatures` L738, `CurrentSettings.Crowds` L732, `CurrentSettings.DriverPositions` L720, `CurrentSettings.Drivers` L714, `CurrentSettings.Emotes` L726, `CurrentSettings.Exposure` L622, `CurrentSettings.Focus` L615, `CurrentSettings.FocusMode` L609, `CurrentSettings.Guidelines` L744, `CurrentSettings.Pitch` L776, `CurrentSettings.Roll` L784, `CurrentSettings.SamplingMode` L642, `CurrentSettings.Sepia` L669, `CurrentSettings.ShutterSpeed` L602, `CurrentSettings.TelephotoMultiplier` L772, `CurrentSettings.Temperature` L683, `CurrentSettings.TimeOfDay` L690, `CurrentSettings.Vignette` L676, `CurrentSettings.Weather` L696, `CurrentSettings.WheelTilt` L708, `CurrentSettings.Yaw` L780, `IsCameraPanelVisible` L761, `IsCustomFlyerMode` L544, L795, L807, `Presets` L586, `ScreenHeightOffset_CustomFlyer` L551, `ScreenHeight_21by9` L524, `ScreenHeight_CustomFlyer` L552, `ScreenHeight_PropPrefab` L535, `ScreenWidth_4by3` L519, `ScreenWidth_CustomFlyer` L547, `ScreenWidth_PropPrefab` L530, `SelectedPresetIndex` L587, `VisAperture` L630, `VisBokehShape` L637, `VisBrightness` L663, `VisCarLights` L703, `VisColor` L656, `VisContrast` L649, `VisCreatures` L739, `VisCrowds` L733, `VisDriverPositions` L721, `VisDrivers` L715, `VisEmotes` L727, `VisExposure` L623, `VisFlyer` L808, `VisFlyerBackground` L818, `VisFocus` L616, `VisFocusMode` L610, `VisGuidelines` L745, `VisSamplingMode` L643, `VisSepia` L670, `VisShuterSpeed` L603, `VisTemperature` L684, `VisTimeOfDay` L691, `VisVignette` L677, `VisWeather` L697, `VisWheelTilt` L709, `WatermarkAngle` L839, `WatermarkCanvasMaxHeight` L829, `WatermarkCanvasMaxWidth` L828, `WatermarkCenterX` L839, `WatermarkCenterY` L839, `WatermarkHeight` L833, `WatermarkHorizontalAlignment` L835, `WatermarkMargin` L837, `WatermarkVerticalAlignment` L836, `WatermarkWidth` L832
- Style A_Style_ControllerButtonControl_ControllerOnly: `IsControllerActiveInput` L312
- Style A_Style_ControllerButtonControl_KeyboardOnly: `IsControllerActiveInput` L326
- Value in Setter L127 < Style A_Style_Control_EffectsSpinner: `Collection` L137, `Value` L138
- Value in Setter L250 < Style A_Style_Control_Slider: `Value` L290
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(local:FZScrollViewer.IsAtBottom)` L576, `(local:FZScrollViewer.IsAtTop)` L575, `.` L12, `Description` L315, L329, `IsKeyboardFocusWithin` L58, L61, `ItemsSource.Count` L215, `Label` L145, L186, `LeftButtonState` L201, `NextSelectCommand` L218, `PrevSelectCommand` L197, `RightButtonState` L222, `SelectedIndex` L214, `SelectedItem` L207, `Tag` L136, L287, `Text` L238, L239, `Value` L288
- element-to-element (`ElementName`): `FocusElement..` L40, `L3Button.Description` L868, `LBumperButton.Description` L865, `RBumperButton.Description` L862
- explicit `Source`: `{local:Loc InGame.IDS_Label_Preset} : .` L585

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_Style_Slider_Options_Internal` (`Shared_OptionsScreens`): `Pivot` L966
- `A_Style_ContentControl_CampaignFlyerFront` (`Shared_EventBlueprints`): `.` L2096

Textures and videos named in the scene file (7 references, 7 files): `media/UI/textures/Anthem.zip : A_Photomode_Overlay_Crop1.swatchbin` L509, `media/UI/textures/Anthem.zip : A_Photomode_Overlay_Crop2.swatchbin` L510, `media/UI/textures/Anthem.zip : A_Photomode_Overlay_Diagonals.swatchbin` L511, `media/UI/textures/Anthem.zip : A_PhotoMode_Reticle_Glassmask.swatchbin` L797, `media/UI/textures/Anthem.zip : A_PhotoMode_Reticle.swatchbin` L798, `media/UI/textures/Anthem.zip : A_PhotoMode_CustomFlyerBackground.swatchbin (NOT SHIPPED)` L814, `media/UI/textures/Anthem.zip : PhotomodeWatermark.swatchbin` L831.

Textures named inside its shared templates (`Shared_*` only; 1 files): `media/UI/textures/Anthem.zip : A_Slider_Center.swatchbin` (Shared_OptionsScreens:742).

Named elements (54; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L338), `PART_InvisibleMode` (VisualState L342), `PART_PictureMode` (VisualState L364), `PART_EffectsMode` (VisualState L371), `PART_FullScreenMode` (VisualState L378), `PART_PreSaveMode` (VisualState L394), `PART_WatermarkMode` (VisualState L426), `PART_StackPanel_CameraEffects` (StackPanel L581), `PART_HelpPanel` (ControllerButtonPanel L845), `Background` (FZMaterial L53), `StrokeHighlight` (StrokeHighlightControl L54), `grid` (Grid L130), `FocusElement` (SpinnerControl L135), `FocusAudioEvent` (AudioEvent L157), `grid` (Grid L177), `TextBlock_Label` (FZTextBlock L185), `LeftArrow` (FZButton L196), `TextBlock_Value` (FZTextBlock L206), `RightArrow` (FZButton L217), `FocusAudioEvent` (AudioEvent L232), `FocusElement` (SizedSlider L284), `FocusAudioEvent` (AudioEvent L292), `PropPrefabPreSaveMode` (VisualState L413), `GuidelineOverlay` (Grid L451), `GuidelineState_Off` (VisualState L454), `GuidelineState_1by1` (VisualState L458), `GuidelineState_4by3` (VisualState L465), `GuidelineState_21by9` (VisualState L472), `GuidelineState_Crop1` (VisualState L479), `GuidelineState_Crop2` (VisualState L486), `GuidelineState_Diagonals` (VisualState L493), `GuidelineState_PropPrefab` (VisualState L500), `Crop1` (FZMaterial L509), `Crop2` (FZMaterial L510), `Diagonals` (FZMaterial L511), `1by1` (StackPanel L512), `4by3` (StackPanel L517), `21by9` (StackPanel L522), `PropPrefab` (Grid L527), `CustomFlyer` (Grid L544), `CameraEffects` (StackPanel L567), `PresetSpinner` (SpinnerControl L583), `Grid_CameraTelemetry` (Grid L757), `FZMaterial_CameraTelemetryInternal` (FZMaterial L758), `FZMaterial_CameraReticle` (Grid L796), `CustomFlyerPreview` (Grid L803), `FlyerHolder` (Decorator L808), `CustomFlyerGradientBackground` (FZMaterial L813), `Canvas_Watermark` (Decorator L821), `FZMaterial_Watermark` (FZMaterial L830), `BottomBar` (ContentControl L843), `LBumperButton` (ControllerButtonControl L852), `RBumperButton` (ControllerButtonControl L855), `L3Button` (ControllerButtonControl L858).

Visual states: (unnamed) (L341): PART_InvisibleMode L342, PART_PictureMode L364, PART_EffectsMode L371, PART_FullScreenMode L378, PART_PreSaveMode L394, PropPrefabPreSaveMode L413, PART_WatermarkMode L426; (unnamed) (L453): GuidelineState_Off L454, GuidelineState_1by1 L458, GuidelineState_4by3 L465, GuidelineState_21by9 L472, GuidelineState_Crop1 L479, GuidelineState_Crop2 L486, GuidelineState_Diagonals L493, GuidelineState_PropPrefab L500.

#### A_PhotoViewer

`Scenes/Anthem/A_PhotoViewer.xaml`, 24 lines. Root `<Page>`, `x:Class` `ForzaUI.A_PhotoViewer`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Controls`, `Global_Material`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L8 |
| `A_Style_ContentControl_DefaultButtonBar` | Style | `Global_Controls:205` |  | Style | L20 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L18 |

Data paths bound in the scene file (2 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `.` L9
- DataContext `[x:Static .Self]..` (relative source): `ContentImage` L13

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90

Named elements (4; `PART_` names are looked up by code, inferred from the WPF convention): `PART_DefaultHelpPanel` (ContentControl L19), `Page` (Page L1), `Photo` (FZMaterial L13), `BottomBar` (ContentControl L17).

#### A_PhotoAnalysis

`Scenes/Anthem/A_PhotoAnalysis.xaml`, 561 lines. Root `<PhotoAnalysis>`, `x:Class` `ForzaUI.Scenes.Anthem.A_PhotoAnalysis`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: 13 theme folders, one version (+3/-2 lines).
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_RewardPreview` (8 VCCC-Minimap builds (UI.zip) (+2/-2 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L9 |
| `A_Style_ProgressBar_WaitSpinner` | Style | `Global_Controls:416` | {Binding Height, RelativeSource={RelativeSource Self}} x 59 | Style | L531 |
| `H_Style_Control_FPIcon` | Style | `Global_Controls:1999` |  | Value | L63 |
| `H_Style_Control_DJIcon` | Style | `Global_Controls:2027` |  | Value | L62 |
| `A_DataTemplate_SmallReward` | DataTemplate | `Global_Controls:2202` |  | ContentTemplate | L259 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L552 |
| `A_Style_FZMaterial_Panel_HorizontalDivider` | Style | `Global_Material:1099` | - x {StaticResource A_Double_DividerSize} | Style | L76, L118, L225 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L510 |
| `A_Style_FZTextBlock_HorizonA` | Style | `Global_TextStyles:59` |  | BasedOn | L186 |
| `A_Style_FZTextBlock_Heading_Small` | Style | `Global_TextStyles:156` |  | Style | L537 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L550 |

Local templates and styles (9): `A_DataTemplate_PhotoAnalysisList_Item` (DataTemplate L71-148, - x 80), `A_Style_FZRun_Markup_LevelProgress_BOLD` (Style L150-152), `H_Style_Control_Inline_CurrencyIcon` (Style L154-166), `A_Style_FrameworkElement_RewardTitleContainer` (Style L173-182, - x 72), `A_Style_FZTextBlock_PhotoChallenges_RewardTitle` (Style L184-207), `A_DataTemplate_PhotoAnalysisLevelListItem` (DataTemplate L223-337), `H_Markup_Totals_Title` (Style L393-396), `H_Markup_Totals_Progress` (Style L398-401), `H_Template_ItemsList` (DataTemplate L418-496, 540 x -).

Other local resources (19): MappingConverter 6, Duration 3, Storyboard 3, Color 2, MultiConverter 2, Double 2, UIStoryboard 1.

Element types with an implicit (keyless) style: `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (54 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `IsPromoEnabled` L516, `Items.Count` L521, `Lists[0]` L517, `Lists[1]` L514, `Lists[2]` L520
- DataTemplate A_DataTemplate_PhotoAnalysisLevelListItem: `(TickerItemsControlItem.Index)` L311, L318, `(TickerItemsControlItem.IsFinalItem)` L304, `(TickerItemsControlItem.Reached)` L310, L317, `ProgressCurrentNum` L229, `ProgressOutOf` L230, L241, `Rewards` L257, L258
- DataTemplate A_DataTemplate_PhotoAnalysisList_Item: `(TickerItemsControlItem.Index)` L78, `(TickerItemsControlItem.Reached)` L124, L137, `Currency` L103, L107, `Info` L86, `Name` L97, `Success` L128, L132
- DataTemplate H_Template_ItemsList: `CategoryId` L422, L434, L483 (+1), `CurrentItemIndex` L451, `CurrentLevelItemIndex` L470, `IsStoryCapture` L484, L491, `Items` L448, `LevelItems` L469, `Progress` L435, `Title` L437, `Total` L436
- Style A_Style_FZTextBlock_PhotoChallenges_RewardTitle: `HorizonPhotoChallenge.AreAllChallengesComplete` L203
- Style A_Style_FrameworkElement_RewardTitleContainer: `HorizonPhotoChallenge.AreAllChallengesComplete` L178
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(MultiDataConversion.Output)` L159, L245, `(MultiStringFormatter.Output)` L439, `.` L10, `ActualHeight` L449, `Color` L159, `DataContext.CategoryId` L112, L143, L161 (+1), `DataContext.Currency` L242, `Description` L556
- element-to-element (`ElementName`): `items_control.(BlendValue.Output)` L458, `remaining_count.(PropertyChangeHistory.Current)` L267, `remaining_count.(PropertyChangeHistory.Previous)` L268

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `A_DataTemplate_SmallReward` (`Global_Controls`): `Amount` L2250, `Description` L2242, `RewardType` L2230, L2241 (+1)

Named elements (25; `PART_` names are looked up by code, inferred from the WPF convention): `PART_LayoutRoot` (Grid L499), `PART_HelpPanel` (ControllerButtonPanel L551), `root` (Grid L72), `ItemAppearAudioEvent` (AudioEvent L73), `CarItemGrid` (DockPanel L80), `tick` (FZMaterial L91), `CarNameNormal` (FZTextBlock L96), `currency_parts` (StackPanel L102), `Currency` (FZTextBlock L105), `line` (FZMaterial L117), `translator` (StackPanel L224), `Container` (StackPanel L227), `gift` (FZMaterial L237), `remaining_count` (FZTextBlock L239), `flash` (FZMaterial L251), `banner` (FZMaterial L422), `promo_title` (FZTextBlock L427), `items_control` (TickerItemsControl L445), `rewards_control` (TickerItemsControl L466), `BackgroundFader` (FZMaterial L504), `ProcessingPhotoText` (StackPanel L524), `EventFire` (EventFire L544), `LevelItemChangeover` (AudioEvent L545), `ButtonBarAnimHelper` (Decorator L547), `BottomBar` (ContentControl L549).

Keyed storyboards: `PART_A_Storyboard_ProcessingFade` L339, `PART_A_Storyboard_ProcessingComplete` L359, `H_Storyboard_BlendScroll` L386.

### Map screen

#### A_Map

`Scenes/Anthem/A_Map.xaml`, 1232 lines. Root `<MapScene>`, `x:Class` `ForzaUI.Scenes.Anthem.A_Map`, page style `A_Style_Page_Generic`.

Scene file shipped by mods: none.
Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): `Global_Colors`, `Global_Controls`, `Global_Converters`, `Global_KitParts`, `Global_Material`, `Global_Theme_Default`, `Global_Transitions`.
Dictionaries this scene pulls templates from that mods replace: `Shared_Bars` (13 theme folders, one version (+13/-4 lines)); `Shared_EventBlueprints` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +19/-11 lines; Mono: +35/-48 lines)); `Shared_Leaderboard` (13 theme folders, one version (+103/-23 lines)); `Shared_LoadingScreens` (VCCC-LoadingLogo (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); VCCC-LoadingLogo-Silver (loose) (+29/-12 lines; adds `VCCC_Color_LoadingSpinner`); 8 VCCC-Minimap builds (UI.zip) (+24/-5 lines)); `Shared_Map` (13 theme folders, 2 versions (DarkMode/Dim/Glass/Glass-Light/GlassArt/GlassArt-Chase/Neon/Silver/Tint/Tint60/Tint75/Tint85: +54/-20 lines; Mono: +66/-53 lines)); `Shared_OptionsScreens` (13 theme folders, 3 versions (DarkMode/Dim/Glass/Glass-Light/Neon/Silver/Tint/Tint60/Tint75/Tint85: +11/-7 lines; GlassArt/GlassArt-Chase: +11/-7 lines; Mono: +3/-3 lines)).

Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):

| Key | Kind | Defined at | Size | Set as | Used at |
|---|---|---|---|---|---|
| `A_Style_Page_Generic` | Style | `App:84` (also AnthemApp:81) |  | Style | L2 |
| `A_Style_ContentControl_Header` | Style | `Global_Controls:146` |  | Style | L441 |
| `A_Style_ContentControl_ScreenTitleBlock` | Style | `Global_Controls:193` |  | BasedOn | L368 |
| `H_Style_Control_FPIcon` | Style | `Global_Controls:1999` |  | BasedOn | L550 |
| `A_Style_ControllerButtonControl_Default` | Style | `Global_DefaultStyles:463` |  | BasedOn | L73, L90, L120, L352 |
| `A_Style_ControllerButtonPanel_Default` | Style | `Global_DefaultStyles:541` |  | Style | L1213 |
| `A_Style_FZMaterial_FlatPanel_Base` | Style | `Global_Material:410` |  | Style | L756, L758 |
| `A_Style_FZMaterial_FlatPanel_TileRight` | Style | `Global_Material:505` |  | Style | L737 |
| `A_Style_FZMaterial_GlassPanel_Pill` | Style | `Global_Material:557` |  | BasedOn | L173 |
| `A_Style_FrameworkElement_LayoutRoot` | Style | `Global_Sizes:65` |  | Style | L696, L788, L846, L884 |
| `A_Style_FZTextBlock_Heading_Large` | Style | `Global_TextStyles:150` |  | Style | L763 |
| `A_Style_FZTextBlock_PlayerBar` | Style | `Shared_Bars:17` |  | BasedOn | L197 |
| `A_Style_FZTextBlock_PlayerBarBold` | Style | `Shared_Bars:31` |  | Style | L718 |
| `A_Style_ButtonBar` | Style | `Shared_Bars:720` |  | Style | L1204 |
| `H_Template_Milestone_ProgressBarOnly` | ControlTemplate | `Shared_Campaign:873` |  | Template | L593 |
| `A_Style_ContentControl_LoadingSpinnerWithMessage` | Style | `Shared_LoadingScreens:372` |  | Style | L793 |
| `A_Style_ContentControl_MapPin` | Style | `Shared_Map:1554` |  | Style | L837 |
| `A_Style_ControllerButtonControl_MapAButton` | Style | `Shared_Map:1833` |  | Style | L1215 |
| `A_Style_ControllerButtonControl_MapXButton` | Style | `Shared_Map:1842` |  | Style | L1219 |
| `A_Style_ControllerButtonControl_MapYButton` | Style | `Shared_Map:1856` |  | Style | L1221 |
| `A_Style_PlayerBarControl_Map` | Style | `Shared_Map:1869` |  | Style | L692 |
| `A_Style_MapCustomRenderElement_UIMap` | Style | `Shared_Map:1906` |  | Style | L795 |
| `A_Style_FZMaterial_MapFloatingPanelShadow` | Style | `Shared_Map:1918` |  | Style | L852 |
| `A_ControlTemplate_SidePanel` | ControlTemplate | `Shared_OptionsScreens:110` |  | Template | L822 |
| `A_ControlTemplate_ContentControl_DescriptionPanel_DescriptionText` | ControlTemplate | `Shared_OptionsScreens:139` |  | Template | L825 |

Local templates and styles (31): `A_Style_PinContainer` (Style L47-61), `A_Style_FZRun_MapFestivalInstruction_HIGHLIGHT` (Style L62-66), `A_Style_ControllerButtonControl_MapBackButton` (Style L73-83), `A_Style_ControllerButtonControl_MapStartButton` (Style L90-118), `A_Style_ControllerButtonControl_MapRBButton` (Style L120-132), `A_Style_FZMaterial_EliminatorTimer` (Style L134-144, 290 x 144), `A_Style_FZMaterial_InstructionBacking` (Style L151-171, - x {StaticResource A_Double_Size_PlayerBar}), `A_Style_FZMaterial_EventCounter` (Style L173-180), `A_Style_FZMaterial_InfoPromptIcon` (Style L182-195, 32 x 32), `A_Style_FZTextBlock_ProgressionText` (Style L197-201), `A_Style_MapViewControllerInteractive_DefaultController` (Style L205-227), `A_Style_MapViewControllerInteractive_ExpansionOne` (Style L229-232), `A_Style_MapViewControllerInteractive_ExpansionTwo` (Style L234-237), `A_Style_TextBlock_HideSeek_DetailPanel_Base` (Style L245-249), `A_Style_FZRun_Markup_HideSeek_TitlePanel_HIGHLIGHT` (Style L251-258), `A_Style_FZRun_Markup_HideSeek_TitlePanel_YELLOW` (Style L260-263), `A_Style_ControllerButtonControl_MapRegionButton` (Style L352-364), `A_Style_ContentControl_MapNameTitleBlock` (Style L366-376), `H_Style_Container_ScreenTitle` (Style L370-374), `A_ControlTemplate_HideSeek_SideBar_Pill` (ControlTemplate L378-395, - x 104), `A_Style_FZTextBlock_AutoScrollHideSeekDetailPanelDescription` (Style L404-414), `A_ControlTemplate_HideSeek_SideBar` (ControlTemplate L416-529, 364 x -), `A_Style_FZMaterial_HideSeek_Arrow` (Style L418-435, 18 x 15), `A_Style_FZRun_Markup_CampaignObjective_HIGHLIGHT` (Style L542-547), `A_Style_Control_Map_HFICON` (Style L549-555, 24 x 24), `A_Style_FZRun_Markup_CampaignObjective_HF_ICON` (Style L557-567), `H_Template_CampaignObjective` (ControlTemplate L580-662, 416 x -), `A_Style_FZTextBlock_Regions` (Style L907-917), `H_Style_FZMaterial_StatTypeImage` (Style L1000-1014), `A_Style_CompletionValueText_HIGHLIGHT` (Style L1021-1024), `A_DataTemplate_StatItem` (DataTemplate L1030-1064, - x 42).

Other local resources (62): MappingConverter 28, BitmapImage 11, Double 8, Storyboard 7, UIStoryboard 2, Color 2, LinearTransformConverter 1, Thickness 1, AutoScrollSettings 1, Margin 1.

Element types with an implicit (keyless) style: `CommonListBox` (SystemResources:1697), `ControllerButtonControl` (Global_DefaultStyles:537), `ControllerButtonPanel` (Global_DefaultStyles:553), `FZTextBlock` (Global_TextStyles:11).

Data paths bound in the scene file (130 bindings; DataContext prefixes joined with "."):

- page (the scene object or its DataContext; includes `AncestorType=Page`): `ActualHeight` L679, L797, `ActualWidth` L680, L798, `CampaignProgress` L703, `CampaignProgress[0]` L707, `DisableMouseCursorMovement` L687, `DisplayTrack` L673, `DisplayTrackMapRotation` L678, `EnableMouseCursorMovement` L690, `InstructionText` L712, L717, `IsCollectionCampaignIntroduced` L705, `MainMapData` L795, `MapProfile` L677, `MapRegionContext` L887, `MapRegionContext.CompletionTitleText` L1196, `MapRegionContext.CurrentRegion` L1096, L1153, `MapRegionContext.CurrentRegion.CompletionText` L1191, `MapRegionContext.CurrentRegion.RegionName` L1125, `MapRegionContext.CurrentRegion.TopImagePath` L1102, `MapRegionContext.Restriction` L891, `MapRegionContext.Stats` L1154, `MapRegionContext.TitleText` L1148, `MapStopZoomCommand` L876, L879, `MapZoomInCommand` L870, `MapZoomOutCommand` L873, `NumEventsSelected` L738, `OnLeftMouseDown` L670, `OnMouseUp` L668, `OnPinSizeChangedCommand` L841, `SceneEnum` L697, L792, L794 (+1), `SelectionFilters` L776, L779, `SnapContext` L836, `TimeRemaining` L762, `TimeRemainingRatio` L757, `UpsellMapData.Description` L826, `UpsellMapData.LogoPath` L819, `UpsellMapData.Title` L823, `XAMLMapId` L676
- ControlTemplate A_ControlTemplate_HideSeek_SideBar: `IsLocalPlayerHider` L442, L445, L446 (+13), `MapName` L438
- ControlTemplate H_Template_CampaignObjective: `Id` L584, L657, `Progress` L596, `SelectedMilestone` L594, L620, `SelectedMilestone.Blocked` L655, `SelectedMilestone.Id` L642, L648, L651, `SelectedMilestone.Progress` L639, `SelectedMilestone.Total` L638, `Total` L595
- DataTemplate A_DataTemplate_StatItem: `IsCompleted` L1047, `StatTitle` L1054, `StatValue` L1048
- Style A_Style_ControllerButtonControl_MapBackButton: `EliminatorPhase` L79, `SceneEnum` L76
- Style A_Style_ControllerButtonControl_MapRBButton: `SceneEnum` L122, L125, L128
- Style A_Style_ControllerButtonControl_MapRegionButton: `CanHandleInput` L359, `MapRegionContext.Restriction` L358
- Style A_Style_ControllerButtonControl_MapStartButton: `ActiveTrack` L94, `CanHandleInput` L93, `SceneEnum` L96, L99, L102 (+3), `ShouldDisplayViewChallengeButton` L114
- Style A_Style_FZMaterial_EliminatorTimer: `EliminatorPhase` L142
- Style A_Style_FZMaterial_EventCounter: `NumEventsSelected` L176
- Style A_Style_FZMaterial_InfoPromptIcon: `SceneEnum` L188
- Style A_Style_FZMaterial_InstructionBacking: `SceneEnum` L165
- Style A_Style_FZRun_Markup_HideSeek_TitlePanel_HIGHLIGHT: `IsLocalPlayerHider` L254
- Style A_Style_MapViewControllerInteractive_DefaultController: `MapMaxDistance` L208, `MapMinDistance` L207
- Style A_Style_PinContainer: `CanShowPin` L56, L60, `PinPosX` L51, `PinPosY` L52
- Style H_Style_FZMaterial_StatTypeImage: `IsObscured` L1003, L1008, `StatType` L1011
- Style in DockPanel#upsell L800: `UpsellMapData` L809, `UpsellMapData.Title` L812
- Style in FZTextBlock#RegionJapaneseName L1106: `EnglishRegionName` L1118, `JapaneseRegionName` L1113
- control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`): `(local:BindingProxy.A)` L384, `(local:BindingProxy.B)` L390, `(local:BlendValue.Output)` L59, L807, `.` L1, `SelectedMilestone.(MultiDataConversion.Output)` L643, `SelectedMilestone.(MultiStringFormatter.Output)` L637, `Visibility` L157
- element-to-element (`ElementName`): `AccoladesBlock.Visibility` L162, `ButtonBarDisableMouseCursorMovement..` L1209, `ButtonBarEnableMouseCursorMovement..` L1210, `HideSeekMapView..` L796, `MouseLeftButtonDownRoutedEventCommand..` L866, `MouseUpRoutedEventCommand..` L865, `PART_MapCustomRenderElement.MapId` L226, `PART_ViewController..` L681, `PART_ViewController.CursorX` L804
- explicit `Source`: `PART_UISceneContext : LangStr` L1115

Data paths inside the shared templates and styles above (relative to the element or item they are applied to):

- `A_Style_Page_Generic` (`App`): `IsUIVisible` L86
- `A_Style_Page_Generic` (`AnthemApp`): `IsUIVisible` L90
- `H_Template_Milestone_ProgressBarOnly` (`Shared_Campaign`): `Id` L903, L904, `Thickness` L886
- `A_Style_PlayerBarControl_Map` (`Shared_Map`): `SceneEnum` L1875, L1878 (+2)
- `A_Style_MapCustomRenderElement_UIMap` (`Shared_Map`): `MapProfileName` L1909
- `A_Style_ContentControl_MapPin` (`Shared_Map`): `CampaignProgressInfo` L1751, `CarClass` L1629, `CarInfo` L1743, `Description` L1634, L1641 (+1), `Icon` L1814, `PerformanceIndex` L1628, `ProgressInfo` L1759, `ScoreInfo` L1755, `SeasonalInfo` L1693, L1763, `SubInfo` L1747, `UserProfile` L1567, `UserProfile.FormattedGamertag` L1619, `UserProfile.XP` L1570, L1592 (+1)
- `A_Style_ControllerButtonControl_MapAButton` (`Shared_Map`): `ADescription` L1837
- `A_Style_ControllerButtonControl_MapXButton` (`Shared_Map`): `IsMapFastTravelEnabled` L1848, `XDescription` L1846
- `A_Style_ControllerButtonControl_MapYButton` (`Shared_Map`): `YDescription` L1860

Textures and videos named in the scene file (34 references, 33 files): `media/UI/textures/data_bound/Eliminator.zip : Map/ELIM_TimerHousing.swatchbin` L143, `media/UI/textures/Anthem.zip : HUD/InfoIconSmall.swatchbin` L183, `media/UI/textures/data_bound/Eliminator.zip : Map/ELIM_InfoPromptIcon.swatchbin` L192, `media/UI/textures/data_bound/Horizon_Map.zip : icons/MapIcons/HideSeek/hider_icon.swatchbin` L286, `media/UI/textures/data_bound/Horizon_Map.zip : icons/MapIcons/HideSeek/seeker_icon.swatchbin` L287, L296, `media/UI/textures/data_bound/Horizon_Map.zip : icons/MapIcons/HideSeek/hiderfind_icon.swatchbin` L297, `media/UI/textures/data_bound/Hide_Seek.zip : Pre_Game_Map/hider_clock.swatchbin` L329, `media/UI/textures/data_bound/Hide_Seek.zip : Pre_Game_Map/seeker_far.swatchbin` L330, `media/UI/textures/data_bound/Hide_Seek.zip : Pre_Game_Map/hider_zone.swatchbin` L334, `media/UI/textures/data_bound/Hide_Seek.zip : Pre_Game_Map/seeker_near.swatchbin` L335, `media/UI/textures/data_bound/Eliminator.zip : Map/ELIM_TimerIcon.swatchbin` L751, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/POIs.swatchbin` L962, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/HiddenCars.swatchbin` L963, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/Stories.swatchbin` L964, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/Jobs.swatchbin` L965, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/Buildings.swatchbin` L966, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/Collectibles.swatchbin` L967, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/Races.swatchbin` L968, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/PRStunts.swatchbin` L969, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/WristbandEvents.swatchbin` L970, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/RegionDiscovered.swatchbin` L971, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/RoadsDriven.swatchbin` L972, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TypeIcons/Obscured.swatchbin` L975, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TopHeaderImages/Ito.swatchbin` L979, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TopHeaderImages/Nangan.swatchbin` L981, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TopHeaderImages/Minamino.swatchbin` L983, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TopHeaderImages/Sotoyama.swatchbin` L985, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TopHeaderImages/Ohtani.swatchbin` L987, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TopHeaderImages/Legend.swatchbin` L989, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TopHeaderImages/Shimanoyama.swatchbin` L991, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TopHeaderImages/Takashiro.swatchbin` L993, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TopHeaderImages/Hokubu.swatchbin` L995, `media/UI/textures/data_bound/Horizon_Map.zip : regions/TopHeaderImages/Tokyo.swatchbin` L997.

Textures named inside its shared templates (`Shared_*` only; 39 files): `media/UI/textures/data_bound/Rare_Car_Dealership.zip : Backstage_Pin_Image.swatchbin` (Shared_Map:1798), `media/UI/textures/data_bound/Rare_Car_Dealership.zip : Backstage_Pin_Colour_Strip.swatchbin` (Shared_Map:1810), `media/UI/textures/data_bound/FestivalPass.zip : Festival_Playlist_Icon.swatchbin` (Shared_Map:962), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/present.swatchbin` (Shared_Map:1048), `media/UI/textures/data_bound/Horizon_Map.zip : pins/completed_progress.swatchbin` (Shared_Map:1164), `media/UI/textures/data_bound/PrestigeLevels.zip : Prestige_Star.swatchbin` (Shared_PlayerLevel:94), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/timer.swatchbin` (Shared_Map:941), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/evolving_world_timer.swatchbin` (Shared_Map:942), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Header_Pictures/discover_japan.swatchbin` (Shared_Map:250), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Header_Pictures/horizon_festival.swatchbin` (Shared_Map:251), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Header_Pictures/seasonal.swatchbin` (Shared_Map:252), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Wristbands/wristband_yellow.swatchbin` (Shared_Map:263, Shared_Map:453), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Wristbands/wristband_green.swatchbin` (Shared_Map:264, Shared_Map:454), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Wristbands/wristband_blue.swatchbin` (Shared_Map:265, Shared_Map:455), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Wristbands/wristband_pink.swatchbin` (Shared_Map:266, Shared_Map:456), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Wristbands/wristband_orange.swatchbin` (Shared_Map:267, Shared_Map:457), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Wristbands/wristband_purple.swatchbin` (Shared_Map:268, Shared_Map:458), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Wristbands/wristband_gold.swatchbin` (Shared_Map:269, Shared_Map:459), `media/UI/textures/data_bound/Horizon_Map.zip : pins/CampaignProgress/race_gold.swatchbin` (Shared_Map:732), `media/UI/textures/data_bound/Horizon_Map.zip : pins/CampaignProgress/finish_grey.swatchbin` (Shared_Map:697), `media/UI/textures/data_bound/Horizon_Map.zip : pins/CampaignProgress/won_grey.swatchbin` (Shared_Map:715), `media/UI/textures/data_bound/Horizon_Map.zip : pins/CampaignProgress/won.swatchbin` (Shared_Map:718), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/ticket.swatchbin` (Shared_Map:864), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/ticket_completed.swatchbin` (Shared_Map:865), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/ticket_short.swatchbin` (Shared_Map:869), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/ticket_short_completed.swatchbin` (Shared_Map:870), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_credits.swatchbin` (Shared_Map:875), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_currency.swatchbin` (Shared_Map:876), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_car.swatchbin` (Shared_Map:877), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_cosmetic.swatchbin` (Shared_Map:878), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_horn.swatchbin` (Shared_Map:879), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_forzalink.swatchbin` (Shared_Map:880), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_emote.swatchbin` (Shared_Map:881), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_superwheelspin.swatchbin` (Shared_Map:882), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_wheelspin.swatchbin` (Shared_Map:883), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_barnfindrumour.swatchbin` (Shared_Map:884), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_skillpoints.swatchbin` (Shared_Map:885), `media/UI/textures/data_bound/Horizon_Map.zip : pins/Seasonal/reward_decal.swatchbin` (Shared_Map:886), `media/UI/textures/data_bound/Drivetrain_Icons.zip : Drivetrain_NULL.swatchbin` (Shared_CarInfoControls:163, Shared_CarInfoControls:183 +2).

Named elements (55; `PART_` names are looked up by code, inferred from the WPF convention): `PART_ViewController` (MapViewControllerInteractive L672), `PART_LayoutRoot` (Canvas L675), `PART_MapCustomRenderElement` (MapCustomRenderElement L676), `PART_RegionsRoot` (Grid L889), `PART_RegionsPanel_Disabled` (VisualState L1069), `PART_RegionsPanel_Hidden` (VisualState L1070), `PART_RegionsPanel_Shown` (VisualState L1071), `PART_HelpPanel` (ControllerButtonPanel L1212), `MapName` (ContentControl L438), `CampaignObjectiveRoot` (DockPanel L581), `CollectionHeader` (FZMaterial L582), `CampaignProgressBar` (ProgressBar L592), `Thickness` (DynamicDataItem L601), `milestone_text` (FZTextBlock L606), `blocked_info` (Grid L619), `blocked_icon` (FZMaterial L626), `blocked_text` (FZTextBlock L628), `MouseUpRoutedEventCommand` (RoutedEventCommand L667), `MouseLeftButtonDownRoutedEventCommand` (RoutedEventCommand L669), `ButtonBarDisableMouseCursorMovement` (RoutedEventCommand L685), `ButtonBarEnableMouseCursorMovement` (RoutedEventCommand L688), `TopBar` (PlayerBarControl L692), `InfoPrompt` (FZMaterial L711), `EliminatorTimer` (Grid L746), `ClockIconContainer` (FZMaterial L750), `ClockIcon` (FZMaterial L751), `TimerBackground` (FZMaterial L756), `TimerFill` (FZMaterial L757), `HideSeekSideBar` (Grid L787), `upsell` (DockPanel L800), `PinCanvas` (Canvas L833), `PinContainer` (Grid L834), `Pin` (ContentControl L836), `PinShadow` (FZMaterial L851), `MouseClickHelperMaterial` (FZMaterial L862), `MapZoomInRoutedEventCommand` (RoutedEventCommand L868), `MapZoomOutRoutedEventCommand` (RoutedEventCommand L871), `UpMapZoomStopRoutedEventCommand` (RoutedEventCommand L874), `LeaveMapZoomStopRoutedEventCommand` (RoutedEventCommand L877), `RegionsParent` (Grid L883), `StatValueText` (FZTextBlock L1043), `VisualStateGroup` (VisualStateGroup L1068), `RegionsPanel` (DockPanel L1084), `RegionsTopImageParent` (Decorator L1095), `RegionsTopImage` (FZMaterial L1099), `RegionJapaneseName` (FZTextBlock L1106), `RegionName` (FZTextBlock L1124), `TopImageSeperator` (FZMaterial L1134), `RegionPanelTitle` (FZTextBlock L1144), `RegionStats` (CommonListBox L1152), `RegionsFooter` (FZMaterial L1183), `RegionFooterValue` (FZTextBlock L1188), `RegionFooterTitle` (FZTextBlock L1193), `BottomBar` (ContentControl L1204), `MouseButtonBarHitHelper` (FZMaterial L1208).

Visual states: VisualStateGroup (L1068): PART_RegionsPanel_Disabled L1069, PART_RegionsPanel_Hidden L1070, PART_RegionsPanel_Shown L1071.

Keyed storyboards: `A_Storyboard_RegionsPanel_Show` L919, `A_Storyboard_RegionsPanel_Hide` L925, `A_Storyboard_RegionsPanel_Disable` L931, `A_Storyboard_Disabled_To_Any` L937, `A_Storyboard_Any_To_Disabled` L943, `A_Storyboard_Hidden_To_Any` L949, `A_Storyboard_Any_To_Hidden` L955.

Routed events used by triggers: `Mouse.MouseUp`, `UIElement.MouseEnter`, `UIElement.MouseLeave`, `UIElement.MouseLeftButtonDown`, `UIElement.MouseLeftButtonUp`.

---

## Data files

All in `data/`, tab separated, UTF-8, one header row. Paths are relative to the stock UI root.

| File | Rows | One row per |
|---|---|---|
| `menu-scenes-bindings.tsv` | 8,982 | binding in a mapped scene or in a template it pulls in: scene, file, line, kind, path, `DataContext` prefix, `ElementName`, `RelativeSource`, converter, element, attribute, scope |
| `menu-scenes-templates.tsv` | 4,497 | template or style in a scene's closure (`depth` 0 = referenced by the scene, `local` = defined in it): file, first and last line, kind, key, width, height |
| `menu-scenes-elements.tsv` | 2,313 | element with a name or a layout attribute (style, template, size, margin, alignment, grid cell, visibility, opacity, source, text): scene, line, depth, `tree` or `res` (inside resources), element, name, attributes |
| `menu-scenes-textures.tsv` | 479 | texture or video reference: file, line, element, attribute, XAML path, shipped file, found, and the template it came through |
| `menu-scenes-themediff.tsv` | 699 | hunk of a theme file: file, theme version, compared to, line ranges, lines added / removed, first added line or `VCCC` comment |
| `menu-scenes-datatype-templates.tsv` | 65 | keyless `DataType` template in `Resources/`: file, lines, data type, enclosing key, size, binding paths |
| `menu-scenes-users.tsv` | 854 | dictionary-level key of 17 menu dictionaries (the two key-less ones have no rows; no key is defined in two of them): dictionary, line, kind, key, number of `Scenes/Anthem` scenes / controls that reference it without defining it themselves, their names |

---

## Regenerating

From a scratch folder (nothing is written outside the output folder; the game folder is only read):

```
python -I notes/knowledge/scripts/menuscenes.py work/stock/UI mods <scratch> <game>/media
python -I notes/knowledge/scripts/menuscenes_report.py <scratch>
```

`menuscenes.py` writes `menuscenes.json` and the seven TSV files above (plus `menu-scenes-overrides.tsv`, the per-scene
form of the override table); `menuscenes_report.py` writes `menu-scenes-generated.md` (the per-scene reference),
`menu-scenes-overrides-table.md`, `menu-scenes-datatypes.md` and `menu-scenes-dictusage.md`, which are the generated
tables on this page. The scene list is `SCENES` at the top of `menuscenes.py`. The `<media>` argument is optional;
without it the "found" column stays empty. Rerun after a game update (new `media/UI.zip`, re-extracted to
`work/stock/UI`) and after any theme rebuild (the override and hunk columns read `mods/`).

---

## Fact-check notes

Second pass, after the first draft:

- Every generated row was re-read against its source line by a separate script: all 8,982 binding rows (the path's
  last segment is on the stated line or the next two), all 4,497 template rows (the key is within the first 5 lines of
  the stated definition), all 2,313 element rows (the element name is on the stated line) and all 479 texture rows
  (the file name is on the stated line) matched.
- Hand-written facts re-checked against the files: car-select layout values (Frame 1688 at 0,96; cell 332 x 252;
  list 759; thumbnail 308 x 172 at 8,8,8,38; status row 30; side panel 284 x 748; side panel `DataContext`
  `PART_List.SelectedItem`); the tile anatomy (`H_Template_TileButton` parts L3494-3508; the four tile styles and their
  content templates; `H_Style_Tile` margin, grid hooks and visibility lines); the 42 `TileMenuDataItem` and 4
  `VideoTileMenuDataItem` in `A_PauseMenu` and every picture and video path in the tile table (extracted by a script
  from the markup, then looked up in both `PauseMenu_Images.zip` archives: 50 entries each, no
  `GoldenPath_Locked_Tile`); options list widths (364 / 1000), row height 50 + 2 + 2, the five option-row templates
  and their bindings; Creative Hub tile sizes, offsets and the 11 tiles' grid positions (script-extracted); the
  `A_LoadSaveLivery` state-to-template table; photo-mode rows (23) and states; `A_Map` panel sizes and pin templates.
- Corrections made while checking: the carousel item template binds 41 distinct paths (the draft said 45);
  `A_HUDOptions` has 24 live `SpinnerControl`s, not 25 (the speedometer one at L198 is commented out); the hazard
  stripe and `Icon` triggers of `H_Style_Tile_Background` are L3780-3791 and L3792-3801, and
  `H_Style_Tile_Background_NoTexture` starts at L3731; the Creative Hub position setters are L279-281; insertions in
  the theme hunk tables are now written "before Lnnn" (a hunk that adds lines has no stock line of its own); the
  GlassArt values in `Shared_TextMenus.xaml` are listed per line instead of being named "40 % / 20 % keys", which no
  file states.
- Key resolution: the first draft resolved some colour keys to a colour-blind theme dictionary (for example
  `A_Color_ItemStatusBackground_Sale` to `Global_Theme_Deuteranopia.xaml`) and treated keys nested inside templates as
  global, and inline `<X.Style><Style TargetType=...>` blocks as implicit styles; the analyser now ranks `App.xaml`
  first and unmerged theme files last, and only counts dictionary-level keys and styles. `A_Style_Page_Generic` lives
  in `App.xaml` (L84) and `AnthemApp.xaml` (L81), outside `Resources/`; it is now found.
- Not verified here (left as stated in the linked docs): which visual state the game picks and when; whether the
  pictures of MyShowroom, Paints and SeasonPass tiles come from code (no `Icon` in markup); whether WPF's
  `DataType` template lookup works the same in the game's runtime (inferred from nothing else referencing those
  templates and from the option rows rendering in game).

Open questions:

1. `A_OptionsMenu.xaml` has no `x:Class` and no page style in markup (root `OptionsMenu`, L1-3): whether the game
   applies `A_Style_Page_Generic` to it by type is not visible in XAML.
2. `A_PhotoMode`'s custom flyer background (`A_PhotoMode_CustomFlyerBackground.png`, L814) and the pause menu's
   `GoldenPath_Locked_Tile.png` (L22) are referenced but not shipped; what the game draws in their place is unknown.
3. The 44 references to `DebugOnly`, `PDLC1` and `PDLC2` archives point at archives that do not exist in this
   install; whether they arrive with expansions is unknown.

### Re-check (third pass)

Forty groups of hand-written and generated claims were re-derived from the files by separate scripts (not the
generator), against `work/stock/UI`, the theme folders and minimap archives in `mods/`, and the shipped texture
archives (read only).

Confirmed: the roots and `x:Class` of all 43 scenes; the car-select layout values (Frame 1688 at 0,96, L666-668;
cell 332 x 252, `Global_KitParts` L4685-4690; list 759, L4544; thumbnail Margin 8,8,8,38, `Shared_CarSelect` L933;
status row 30, L554; side panel 284 x 748, L712-714); `H_Style_Tile` (L3574, gap 0,0,4,4 at L3587-3588) and the
`H_Template_TileButton` parts; 42 `TileMenuDataItem` and 4 `VideoTileMenuDataItem` in `A_PauseMenu`, the 46
`PART_Button_*` tiles at the stated start lines and the four tab videos; 50 entries in each `PauseMenu_Images.zip`
(no `GoldenPath_Locked_Tile`) and 15 in each `CreativeHub.zip`; the Creative Hub sizes, spacings (364, 216, 46, 72,
504) and the 11 tiles' grid cells; the options sizes (698, 364, 1000, row 50 + 2 + 2) and the eight option-row
`DataTemplate` lines; `A_HUDOptions` (24 live spinners plus the commented one at L198, 5 sliders, 29 data items at
L19-55, 824 wide at L185, nine option lists, `IsPC` on the safe-frame sliders); the `A_LoadSaveLivery` states and
templates; the photo-mode rows (23, in the stated order), page states (7), panel 548 at 75,50 and reticle 224 x 224;
the `A_Map` renderer, camera, converter, upsell and region-panel values; all 479 texture rows (433 found, 44 in
missing archives, 2 missing entries, 249 distinct files, re-resolved against the zips); 843 named elements (327
`PART_*`), 55 visual states and 1,655 binding markups in the scene files; 65 keyless `DataType` templates in 12
files; the TSV row counts; every theme version count and +/- line figure quoted in the hand-written sections
(recomputed with a line diff), 699 hunks in 32 files; the five GlassArt values in `Shared_TextMenus.xaml`; which
theme folders are retired; the 4 minimap builds that add `ItemsSource="{Binding VinylItems}"` (L309); the
`Loading.xaml`, `A_Splash.xaml` and `Shared_LoadingScreens.xaml` override figures.

Corrected:

- Line counts: the generator counted one line too many for every file that ends with a line break (31 of the 43
  scenes), so "Lines" in "Menu to scene file", the per-scene first lines and the total (16,361, now 16,330) were off
  by one. `menuscenes.py` now counts lines with `splitlines()`.
- "Which menu dictionaries are used where" credited keys that only exist inside a template's or style's own
  `Resources` (for example `SelectItemStory` / `DeselectItemStory` in `Shared_TextMenus`, which six scenes define
  for themselves), counted references a file resolves to its own key of the same name (six `Shared_CarSelect` keys
  that `A_CarSelect` redefines), and included `Scenes/WPF/MinimalWaitMessageBoxDebug.xaml`. The table and
  `data/menu-scenes-users.tsv` (928 rows, now 854) were rebuilt with dictionary-level keys only and shadowing
  respected; the patched generator reproduces the new table exactly. Biggest changes: `Shared_TextMenus` 34 / 68
  -> 30 / 62, `Shared_Carousel` 26 / 40 -> 23 / 36, `Shared_CreationScreens` 30 / 24 -> 25 / 20, `A_CarSelect`'s use of
  `Shared_CarSelect` 24 -> 18 keys.
- `A_InitialDriveSeasonTransitionFMV` uses 1 `Shared_LoadingScreens` key, not 2 (its own
  `A_Style_FZTextBlock_TransitionTitle` at L15 wins).
- `A_HUDOptions`' `DataContext` attribute is on L10 (of the root element L1-11), not L1.
- The frame table named `A_Style_FrameworkElement_TiledMenuTransition_0` without its line (`Global_Transitions`
  L458).
- The steel-grey class badge (`#FF4E545C`, line 1880) is in Silver, Glass, Glass-Light, GlassArt, GlassArt-Chase and
  the four Tint folders; Dim and Neon keep the pink-teal ramp and Mono has neither ("Silver and later versions" was
  vague).
- The photo-mode texture check covered 6 `A_Photomode_*` entries plus `PhotomodeWatermark`, not 7 `A_Photomode_*`.
- "The other 219 scenes": 219 of the 262 `Scenes/Anthem` scenes; the catalogue in `hud-scenes.md` also lists the 4
  `Scenes/WPF` files (266 in all).

(unverified) here: that `Global_Material.xaml` is in the template closure of all 43 scenes and `Global_Controls.xaml`
of 41 (generator output, not re-derived), and the 3,844 closure entries beyond being the 4,497 template rows minus
the 653 local ones.
