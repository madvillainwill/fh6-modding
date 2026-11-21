# Global knobs: shared tunable resources in the stock UI

Census of every keyed resource in the stock UI archive (`media/UI.zip`), what each one is worth as a "knob" (how much UI one value moves or recolours), and how the game finds a key when a mod redefines it. Companion data: `data/global-knobs-all.tsv` (every global key, 3,705 rows) and `data/global-knobs-hud-local.tsv` (455 value keys defined inside HUD controls and HUD scenes). The scripts that produced every number here are in `scripts/` (see [Regenerating](#regenerating)).

Source checked: the 455 entries of `<game>/Content/media/UI.zip` (386 `.xaml`, 69 `.xml`), extracted to `work/stock/UI`. All 455 extracted files are byte-identical to the zip entries (`scripts/verify_stock.py`: same 455, diff 0, missing 0). Game exe dated 2026-11-05.

## Contents
- [Key numbers](#key-numbers)
- [How a key is found (lookup order)](#how-a-key-is-found-lookup-order)
- [Dictionary load order](#dictionary-load-order)
- [How "reach" is measured](#how-reach-is-measured)
- [Top knobs overall](#top-knobs-overall)
- [Colour knobs](#colour-knobs)
- [Size, spacing and corner knobs](#size-spacing-and-corner-knobs)
- [Timing knobs](#timing-knobs)
- [Effect knobs](#effect-knobs)
- [Material preset knobs](#material-preset-knobs)
- [HUD-relevant knobs](#hud-relevant-knobs)
- [Global styles by reference count](#global-styles-by-reference-count)
- [Themes (colour-blind and high-contrast dictionaries)](#themes)
- [DynamicResource keys and the `_Dynamic` override pattern](#dynamicresource-keys-and-the-_dynamic-override-pattern)
- [Local redefinitions of global keys](#local-redefinitions-of-global-keys)
- [Duplicates, misses and dead keys](#duplicates-misses-and-dead-keys)
- [Colour value census](#colour-value-census)
- [Recurring magic numbers](#recurring-magic-numbers)
- [Type and naming census](#type-and-naming-census)
- [Recipes](#recipes)
- [Regenerating](#regenerating)
- [Fact-check notes](#fact-check-notes)

## Key numbers

| Measure | Count | Source |
|---|---|---|
| XAML files scanned | 386 | `census.py` |
| Keyed definitions (`x:Key`) in all XAML | 11,614 | `census.py` |
| ... top-level key definitions of the 64 dictionaries App.xaml merges, plus App.xaml's own 2 (3,695 distinct keys: 10 keys are defined twice, see [Duplicates](#duplicates-misses-and-dead-keys)) | 3,705 | `analyze.py` (`global`); distinct count from `data/global-knobs-all.tsv` |
| ... keys nested inside another keyed resource (`Style.Resources`, `ControlTemplate.Resources`, ...) | 749 | `census.py` (`nested_in_resource`) |
| ... everything not global (scene/control locals, the 4 alternative theme files, the 2 Tombola dictionaries, nested keys) | 7,909 | `analyze.py` |
| `{StaticResource}` / `<StaticResource>` references | 27,177 | `census.py` |
| `{DynamicResource}` references | 216 | `census.py` |
| References resolved to a definition by the model below | 27,334 of 27,393 | `analyze.py` |
| Global key definitions with zero XAML references (possibly used from game code) | 499 (489 after leaving out the 10 shadowed duplicate definitions, which nothing can reach) | `analyze.py`; TSV column `shadowed` |
| Global `Style` keys / of them `A_Style_*` / `H_Style_*` | 1,220 / 957 / 183 | `report.py` |
| Total references to global styles | 5,811 | `report.py` |
| Distinct final ARGB colours in `Global_Colors.xaml` + `Global_Theme_Default.xaml` | 315 | `report.py` |
| Stock files that are not strict XML (ElementTree fails) | 23 = 22 `.xaml` + 1 `.xml` | `scripts/strict_parse.py` (it scans `.xaml` and `.xml`); the census uses a tolerant tokenizer |

The 22 non-strict XAML files (duplicate attributes, mismatched tags, an unbound prefix, a missing space) are 2 controls (`Controls/HUDMiniLeaderboardControl.xaml` line 1576, `Controls/HUDRewardRevealsControl.xaml` line 100), 4 resource dictionaries (`Resources/Anthem/Shared_Map.xaml` duplicate attribute line 614, `Shared_BucketListBlueprints.xaml` line 266, `Resources_Tombola.xaml` line 528, `Resources_SuperTombola.xaml` line 523) and 16 scenes. The 23rd file is `MapProfiles/MapIncludes/MapIncludeDebugBackgroundTileLayout.xml` (invalid token, line 4). A strict XML tool will refuse to read these; the game loads them (inferred for the debug map include).

## How a key is found (lookup order)

What the files show, in order of strength of evidence:

1. **The runtime is WPF-shaped but not WPF.** The stock XAML uses markup extensions that do not exist in WPF: `{Roundtangle ...}` (145 uses with arguments, plus 11 bare `{Roundtangle}`), `{GlassRoundtangle ...}` (22), `{RoundtangleStroke ...}` (20), `{Convert ...}` (132), `{MathOperationConverter ...}` (114), `{NoCase ...}` (279), `{HUDDataBinding ...}` (106), `{DynamicDataBinding ...}` (69), `{Type ...}` without `x:` (638), `{Null}` (110), `{Loc ...}` / `{local:Loc ...}` (741 + 1,708 = 2,449), plus types such as `ColorAlias` (208 definitions), `CornerRadiusAlias`, `OffsetKeyTime` (238) and `Margin` as a resource (counts: `grep -o '{Name '` over all 386 files). Rules below that come from WPF semantics are therefore marked (inferred) unless the files prove them.
2. **Application scope = App.xaml's merged list.** `App.xaml` (lines 12-82) merges 64 dictionaries; see [Dictionary load order](#dictionary-load-order). `AnthemApp.xaml` carries the same list minus `SystemResources.xaml` and minus `Shared_FestivalPass.xaml` (diff of the two `Source=` lists). Which of the two the game uses is not visible in the files; `App.xaml` is the one that includes `SystemResources.xaml`, which holds the implicit `{x:Type UserControl}` / `ContentControl` / `ItemsControl` templates (`SystemResources.xaml` lines 6-30) (inferred: App.xaml is the runtime one). `EditorApp.xaml` and `UIEditorSandboxApp.xaml` are tool apps (no merged dictionaries).
3. **Element-tree lookup beats application scope.** The stock files rely on this on purpose:
   - `Resources/Anthem/Shared_AuctionHouse.xaml:163` (a setter in a global style) reads `{DynamicResource A_TextAlignment_BidBox_Title}`, a key that no global dictionary defines; `Scenes/Anthem/A_AuctionListings.xaml:125,134,160,167` define it as `Right` and `Scenes/Anthem/A_ViewAuction.xaml:19,26` as `Left`. The same global style lays out differently per screen.
   - `Resources/Anthem/Global_Controls.xaml:2312,2316` reads `{DynamicResource A_ControlTemplate_AutoscrollTemplate_Dynamic}`, defined only at `Scenes/Anthem/A_MessageBox.xaml:408`.
   - 61 keys contain `Dynamic` in their name and have 153 definitions between them, mostly in `Style.Resources`, `ControlTemplate.Resources` and `Page.Resources` (table in [the `_Dynamic` section](#dynamicresource-keys-and-the-_dynamic-override-pattern)). 214 of the 216 `DynamicResource` references sit inside keyed resources (an independent tag-span recount finds 213; exact figure unverified), i.e. they are written to be answered by whatever tree the style lands in.
   - Our own build: `mods/VCCC-DarkMode/mediapc/UI/Controls/HUDMiniLeaderboardControl.xaml:16` redefines `A_Double_HUDMiniLeaderboard_RowHeight` (global value 36 at `Shared_Hud.xaml:11`) as 30 in `UserControl.Resources`, and the control's own 25 `{StaticResource}` uses (stock lines 44, 173, 229, 248, 499-500, ... 1668) pick it up (the rows looked shorter in game; not tested in isolation).
4. **A local attribute value beats a style setter.** `Scenes/Anthem/A_Hud.xaml:76-81`: `PART_LayoutRoot` uses `A_Style_FrameworkElement_LayoutRoot_HUD` (based on `A_Style_FrameworkElement_LayoutRoot`, which sets `Width`/`Height` to 1920/1080, `Global_Sizes.xaml:60-65`) but sets `Width="Auto" Height="Auto"` and `Stretch` alignment locally. In game, on a 21:9 screen, the HUD spans the full width while menus and the telemetry page stay in a centred 16:9 box (observed 2026-11-19), so the local attributes win.
5. **Last merged dictionary wins for application-level duplicates** (inferred, WPF rule; no in-game test). 10 keys are defined twice among the merged dictionaries; 5 of the pairs are in different files (e.g. `A_MappingConverter_Instruction` in `Shared_Hud.xaml:159` and `Shared_RaceStandings.xaml:50`, merged at positions 32 and 36). See [Duplicates](#duplicates-misses-and-dead-keys).
6. **Duplicate keys inside one dictionary do not stop the game.** `Shared_Carousel.xaml:109-110` defines `A_Opacity_Dynamic_CarouselTile` twice in a row; `Shared_EventBlueprints.xaml` defines `A_FZRun_BOLD` (36, 758), `A_MappingConverter_BoldText` (40, 762) and `A_Style_FZTextBlock_RaceInfo_HeaderText` (666, 2982) twice; `Shared_RewardPreview.xaml` defines `A_AutoScrollSettings_RewardPreviewTitle` twice (18, 612). All three files are merged at startup by `App.xaml`. Strict WPF throws on this. Which copy wins is not determined by the files.
7. **StaticResource misses are not fatal at dictionary load.** 9 keys are referenced but defined nowhere in the 386 files (list in [Duplicates, misses and dead keys](#duplicates-misses-and-dead-keys)): 7 through `StaticResource`, 2 through `DynamicResource` (`Shared_ForzaEvents.xaml:716`, `Shared_PostRaceCutscenes.xaml:1855`; a missing dynamic key just leaves the property unset). Two of the `StaticResource` misses sit in a globally merged dictionary (`Shared_Map.xaml:1810,1817`, inside a map-pin template) that loads at startup, so the runtime resolves at least these lazily (when the template is used) or tolerates the miss (inferred). Do not rely on this for our own keys: `tools/check_resources.py` treats a miss as a crash risk.

### What this means for a loose override

The game reads loose files from `mediapc\UI\...` instead of the same entry in `UI.zip`, per file (Process Monitor capture, 2026-11-14). So the unit of override is the whole file. Consequences:

| You want to change | Do this | Why |
|---|---|---|
| A global key's value everywhere | Ship the defining dictionary (e.g. `Resources/Anthem/Global_Colors.xaml`) with the value changed in place | Same key, same dictionary, same merge position; nothing else to reason about. This is what DarkMode/Silver/Neon do (`mods/VCCC-DarkMode/mediapc/UI/Resources/Anthem/`, 22 resource dictionaries). |
| A global key's value on one screen or control | Add the key to that file's root `*.Resources` | Element-tree lookup wins (point 3). Leaves every other screen stock. |
| A global key without shipping its big dictionary | Redefine it in a later-merged dictionary you already ship (e.g. `Shared_Hud.xaml`, merge position 32, or `Shared_HorizonPlay.xaml`, position 64, which is 1 key long) | Last merged wins (point 5, inferred). Untested: try one value first. |
| Something a style sets | Set it as a local attribute on the element | Point 4. |
| A key in `Global_Theme_Default.xaml` | Change it there, and expect it to be ignored when the player picks a colour-blind or high-contrast mode | The 4 alternative theme files carry the same keys (430; Tritanopia 427, see [Themes](#themes)); the game presumably swaps the theme dictionary (inferred). |

## Dictionary load order

`App.xaml` merges these in this order; position 1 loads first. "Top-level keys" counts only direct children of the dictionary (nested `Style.Resources` keys excluded).

| # | Dictionary (App.xaml MergedDictionaries order) | Top-level keys | Main types |
|---|---|---|---|
| 1 | Global_DataSources.xaml | 3 | UIResolutionScaler 1, UISceneContext 1, PlayerBarDataSource 1 |
| 2 | SystemResources.xaml | 68 | Style 45, LinearGradientBrush 11, SolidColorBrush 7, ControlTemplate 5 |
| 3 | Global_Colors.xaml | 250 | Color 214, ColorAlias 36 |
| 4 | Global_Theme_Default.xaml | 430 | Color 393, ColorAlias 26, DropShadowEffect 4, Double 2 |
| 5 | Global_Converters.xaml | 128 | MappingConverter 49, MultiConverter 24, NumUnitConverter 8, FZBoolean… |
| 6 | Global_Sizes.xaml | 37 | CornerRadius 20, Thickness 8, Style 6, Double 3 |
| 7 | Global_Brushes.xaml | 0 |  |
| 8 | Global_Transitions.xaml | 60 | Style 27, Duration 12, UIPageTransitionManagerPreset 11, KeyTime 4 |
| 9 | Global_Material.xaml | 182 | Style 52, FZMaterialPresetRoundtangle 45, FZMaterialPresetGlassRoundt… |
| 10 | Global_TextStyles.xaml | 57 | Style 47, Double 7, MappingConverter 1, SkewTransform 1 |
| 11 | Global_Timings.xaml | 1 | Duration 1 |
| 12 | Global_Textures.xaml | 78 | ImageSource 78 |
| 13 | Global_KitParts.xaml | 183 | Style 104, MappingConverter 19, Double 14, DataTemplate 8 |
| 14 | Global_Controls.xaml | 104 | Style 63, BitmapImage 16, MappingConverter 9, ControlTemplate 7 |
| 15 | Global_Transforms.xaml | 1 | Style 1 |
| 16 | Global_DefaultStyles.xaml | 32 | Style 13, MappingConverter 6, ControlTemplate 3, FZMaterialPresetGlas… |
| 17 | Shared_PlayerLevel.xaml | 35 | Style 18, MappingConverter 4, MultiConverter 3, XPConverter 3 |
| 18 | Shared_Bars.xaml | 81 | Style 33, FZMaterialPresetRoundtangle 11, Double 9, MappingConverter 6 |
| 19 | Shared_CarInfoControls.xaml | 14 | Style 9, ControlTemplate 2, Thickness 1, LinearTransformConverter 1 |
| 20 | Shared_PostRaceCutscenes.xaml | 183 | Style 50, OffsetKeyTime 38, TimeSpan 25, UIStoryboard 24 |
| 21 | Shared_CarLoadingCutscenes.xaml | 1 | Style 1 |
| 22 | Shared_Carousel.xaml | 63 | Style 31, Double 15, ControlTemplate 9, Storyboard 3 |
| 23 | Shared_CarSelect.xaml | 115 | MappingConverter 38, Style 35, Int32 20, Double 6 |
| 24 | Shared_CarStats.xaml | 2 | Style 2 |
| 25 | Shared_DesignSelection.xaml | 0 |  |
| 26 | Shared_MultiplayerLobby.xaml | 13 | Style 8, ControlTemplate 3, ImageSource 2 |
| 27 | Shared_DriverList.xaml | 26 | Style 9, Double 6, GridLength 3, Color 3 |
| 28 | Shared_TextMenus.xaml | 44 | Style 24, ControlTemplate 8, Color 2, Thickness 2 |
| 29 | Shared_TiledMenus.xaml | 110 | Style 47, MappingConverter 22, ControlTemplate 8, Double 7 |
| 30 | Shared_LiveTile.xaml | 16 | Style 8, Double 2, LinearTransformConverter 2, Storyboard 1 |
| 31 | Shared_GarageMenus.xaml | 32 | Style 26, MappingConverter 4, ControlTemplate 2 |
| 32 | Shared_Hud.xaml | 78 | Style 37, MappingConverter 12, Double 11, UIStoryboard 5 |
| 33 | Shared_Infographics.xaml | 53 | Style 17, ControlTemplate 9, MappingConverter 7, FZMaterialPresetRoun… |
| 34 | Shared_Map.xaml | 153 | Style 65, MappingConverter 32, Color 25, ControlTemplate 13 |
| 35 | Shared_Leaderboard.xaml | 50 | Style 22, ControlTemplate 15, Color 4, MappingConverter 4 |
| 36 | Shared_RaceStandings.xaml | 18 | Style 13, Double 2, ControlTemplate 2, MappingConverter 1 |
| 37 | Shared_LiveryMenus.xaml | 0 |  |
| 38 | Shared_LoadingScreens.xaml | 32 | Style 21, Double 5, UIStoryboard 3, Color 1 |
| 39 | Shared_Marketplace.xaml | 7 | Style 5, MappingConverter 2 |
| 40 | Shared_MessagesLiveTile.xaml | 1 | MessageTypeSelector 1 |
| 41 | Shared_GridMenus.xaml | 37 | Style 13, Double 9, MappingConverter 7, DataTemplate 3 |
| 42 | Shared_OptionsScreens.xaml | 57 | Style 33, ControlTemplate 6, Double 5, ColorAlias 4 |
| 43 | Shared_Rivals.xaml | 18 | Style 11, DataTemplate 2, MappingConverter 1, FZMaterialPresetRoundta… |
| 44 | Shared_Spinners.xaml | 18 | Style 13, ControlTemplate 1, CornerRadius 1, Thickness 1 |
| 45 | Shared_ClubDetail.xaml | 2 | Style 2 |
| 46 | Shared_ClubNoticeboard.xaml | 9 | Color 2, SolidColorBrush 2, ControlTemplate 2, Style 2 |
| 47 | Shared_Popups.xaml | 21 | Style 11, Double 4, MappingConverter 2, ImageSource 1 |
| 48 | Shared_EventBlueprints.xaml | 195 | Style 84, MappingConverter 45, ControlTemplate 19, DataTemplate 15 |
| 49 | Shared_BucketListBlueprints.xaml | 24 | Double 7, Style 7, Storyboard 4, MappingConverter 3 |
| 50 | Shared_AuctionHouse.xaml | 50 | Style 26, ControlTemplate 11, MappingConverter 4, MultiConverter 3 |
| 51 | Shared_FeaturedLiveTile.xaml | 18 | Style 10, MappingConverter 2, Thickness 1, ControlTemplate 1 |
| 52 | Shared_ForzaEvents.xaml | 51 | Style 18, Color 13, MappingConverter 8, ControlTemplate 8 |
| 53 | Shared_Spatial.xaml | 26 | Style 6, Color 5, KeyTime 4, FZGeometry 3 |
| 54 | Shared_CarLabel.xaml | 75 | Style 36, MappingConverter 10, Double 6, ControlTemplate 6 |
| 55 | Shared_Tombola.xaml | 75 | Style 20, FZMaterialPresetRoundtangle 13, TimeSpan 8, MappingConverte… |
| 56 | Shared_PanelStarRewards.xaml | 34 | OffsetKeyTime 12, Double 5, UIStoryboard 5, Color 4 |
| 57 | Shared_RewardPreview.xaml | 51 | Style 21, ControlTemplate 12, MappingConverter 5, AutoScrollSettings 3 |
| 58 | Shared_Eliminator.xaml | 14 | MappingConverter 7, FZMaterialPresetRoundtangle 5, ControlTemplate 1,… |
| 59 | Shared_Campaign.xaml | 95 | MappingConverter 23, Identifier64 19, Style 15, OffsetKeyTime 11 |
| 60 | Shared_ActivityInfoPanel.xaml | 21 | Style 10, MappingConverter 3, Double 2, Duration 2 |
| 61 | Shared_Posters.xaml | 10 | ControlTemplate 4, Style 3, Double 2, MappingConverter 1 |
| 62 | Shared_CreationScreens.xaml | 42 | Style 26, ControlTemplate 6, MappingConverter 4, Color 3 |
| 63 | Shared_FestivalPass.xaml | 18 | Style 9, MappingConverter 4, Double 2, Thickness 1 |
| 64 | Shared_HorizonPlay.xaml | 1 | FZMaterialPresetRoundtangle 1 |
| (own) | App.xaml (inline keys) | 2 | Style 2 |

Not merged by `App.xaml`: `Global_Theme_Deuteranopia/HighContrast/Protanopia/Tritanopia.xaml` (no XAML references at all), `Resources_Tombola.xaml` and `Resources_SuperTombola.xaml` (merged locally by `Scenes/Anthem/A_Tombola.xaml:15` and `A_SuperTombola.xaml:15`). `Global_Brushes.xaml`, `Shared_DesignSelection.xaml` and `Shared_LiveryMenus.xaml` are empty.

## How reach is measured

- **Direct refs**: `{StaticResource K}` / `{DynamicResource K}` / `<StaticResource ResourceKey="K"/>` occurrences that resolve to this definition. A reference resolves to a key defined in the same file if there is one (local scope), else to the last definition among the merged dictionaries.
- **Reach sites**: direct refs plus, recursively, every reference to a resource whose definition contains one of those refs. Example: `A_Double_SceneWidth` has 5 direct refs, but `A_Style_ScreenSize` uses it, `A_Style_FrameworkElement_LayoutRoot` is based on that, and 141 files use the layout root, so its reach is 700 sites in 244 files.
- **Reach files**: distinct files among reach sites. This is the best single "how much of the UI moves" number.
- **HUD files**: reach files that belong to the HUD set: `Controls/*.xaml` except `TestControl`, `DVRControls` (replay) and `ControllerButtonControl`; `Scenes/Anthem/A_Hud.xaml`, `A_NotificationLayer.xaml`, `A_Telemetry.xaml`, the 8 `AR_*.xaml` in-world scenes; `Resources/Anthem/Shared_Hud.xaml` and `Shared_CarLabel.xaml` (56 files).
- Line numbers in the tables are the line where the element's start tag begins (for multi-line tags the `x:Key` is on a following line).
- Caveats: counts are XAML sites, not on-screen instances (a style used once in a list template draws many times). Reach through a style says the style is applied, not that the value is visible: for example `A_Double_FontSize_Minimum` reaches 259 files through the text styles, but most text sets `CapHeight` (530 numeric `CapHeight` attributes), which presumably overrides font size (inferred). Values set by game code or by literals in the XAML are not reached by any key.

## Top knobs overall

Value-type keys only (colours, numbers, thicknesses, corner radii, times, effects, strings, booleans), material presets excluded (own table below). Sorted by reach files.

| Key | Type | Value | Defined at | Direct refs (files) | Reach files | Reach sites | HUD files |
|---|---|---|---|---|---|---|---|
| `H_Color_Primary_White` | Color | #FFffffff | Global_Colors.xaml:19 | 664 (159) | 283 | 4687 | 39 |
| `H_Color_Primary_Black` | Color | #FF000000 | Global_Colors.xaml:32 | 485 (121) | 263 | 3355 | 23 |
| `A_Double_FontSize_Minimum` | Double | 19.24 | Global_TextStyles.xaml:29 | 12 (4) | 259 | 2789 | 42 |
| `H_Color_Glass_Purple_20pc` | Color | #33000000 | Global_Colors.xaml:55 | 78 (50) | 247 | 886 | 23 |
| `A_Double_SceneWidth` | Double | 1920 | Global_Sizes.xaml:55 | 5 (5) | 244 | 700 | 7 |
| `A_Double_SceneHeight` | Double | 1080 | Global_Sizes.xaml:56 | 3 (3) | 244 | 693 | 7 |
| `A_Double_LineAdjust_HorizonA` | Double | -0.125 | Global_TextStyles.xaml:15 | 3 (3) | 238 | 2081 | 40 |
| `A_Color_ButtonBar_Background` | ColorAlias | {SR H_Color_Glass_Purple_20pc} → #33000000 | Global_Theme_Default.xaml:333 | 4 (2) | 231 | 486 | 17 |
| `H_Color_Primary_Green` | Color | #FFcaff02 | Global_Colors.xaml:17 | 130 (69) | 219 | 1565 | 11 |
| `A_CornerRadius_ConsoleButtonBarBackground_All` | CornerRadius | 22.5 | Global_Material.xaml:252 | 2 (2) | 207 | 212 | 1 |
| `A_Thickness_Margin_ButtonBar` | Thickness | 72,0,72,51 | Shared_Bars.xaml:10 | 5 (4) | 206 | 243 | 1 |
| `H_Color_Primary_Yellow` | Color | #FFfff200 | Global_Colors.xaml:11 | 232 (92) | 196 | 1311 | 21 |
| `H_Color_Glass_Purple_40pc` | Color | #66000000 | Global_Colors.xaml:59 | 68 (37) | 188 | 1192 | 9 |
| `A_Duration_Transition_Spread` | Duration | 0:0:0.0 | Global_Transitions.xaml:12 | 21 (4) | 176 | 215 | 2 |
| `A_Boolean_True` | Boolean | True | Global_Converters.xaml:477 | 317 (63) | 171 | 1334 | 23 |
| `A_Duration_Transition_Delay` | Duration | 0:0:0.15 | Global_Transitions.xaml:13 | 17 (3) | 169 | 195 | 2 |
| `A_Boolean_False` | Boolean | False | Global_Converters.xaml:476 | 203 (56) | 168 | 1141 | 16 |
| `H_Color_StrokeHighlight_DefaultInner` | ColorAlias | {SR H_Color_Primary_Black} → #FF000000 | Global_Theme_Default.xaml:105 | 3 (1) | 158 | 656 | 0 |
| `H_Color_StrokeHighlight_DefaultOuter` | ColorAlias | {SR H_Color_Primary_Green} → #FFcaff02 | Global_Theme_Default.xaml:106 | 3 (1) | 158 | 656 | 0 |
| `A_Thickness_StrokeHighlight_DefaultInner` | Thickness | 4 | Global_Sizes.xaml:8 | 2 (1) | 158 | 655 | 0 |
| `A_Thickness_StrokeHighlight_DefaultOuter` | Thickness | 4 | Global_Sizes.xaml:9 | 2 (1) | 158 | 655 | 0 |
| `H_CornerRadius_All_1px` | CornerRadius | 1,1,1,1 | Global_Sizes.xaml:13 | 6 (3) | 155 | 831 | 3 |
| `A_Double_LineAdjust_HorizonC` | Double | -0.125 | Global_TextStyles.xaml:17 | 1 (1) | 145 | 491 | 19 |
| `A_Color_LoadingSpinner_Default` | Color | #FFFFFFFF | Global_Colors.xaml:362 | 1 (1) | 120 | 240 | 4 |
| `H_CornerRadius_All_2px` | CornerRadius | 2,2,2,2 | Global_Sizes.xaml:15 | 13 (8) | 119 | 570 | 0 |
| `A_Double_LineAdjust_HorizonD` | Double | 0 | Global_TextStyles.xaml:18 | 1 (1) | 101 | 446 | 15 |
| `H_Color_CarClassBadge_Unknown` | Color | #FF969696 | Global_KitParts.xaml:1817 | 2 (1) | 101 | 206 | 2 |
| `H_InvalidCarClassRestriction` | Int32 | -1 | Global_KitParts.xaml:1815 | 5 (3) | 101 | 204 | 2 |
| `H_Color_CarClassBadge_PIRange` | Color | #FF404040 | Global_KitParts.xaml:1819 | 1 (1) | 101 | 200 | 2 |
| `H_Color_Primary_Pink` | Color | #FFff0088 | Global_Colors.xaml:9 | 75 (37) | 98 | 574 | 7 |
| `A_Span_LoadingMargin` | Thickness | 43, 60 | Shared_LoadingScreens.xaml:9 | 5 (1) | 95 | 121 | 0 |
| `A_Double_LoadingSpinner_Height` | Double | 59 | Global_Controls.xaml:2 | 4 (1) | 95 | 118 | 0 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier1` | Color | #333333 | Global_Theme_Default.xaml:503 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier10` | Color | #1C1C1C | Global_Theme_Default.xaml:512 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier11` | Color | #1C1C1C | Global_Theme_Default.xaml:513 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier12` | Color | #000000 | Global_Theme_Default.xaml:514 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier2` | Color | #000000 | Global_Theme_Default.xaml:504 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier3` | Color | #000000 | Global_Theme_Default.xaml:505 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier4` | Color | #000000 | Global_Theme_Default.xaml:506 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier5` | Color | #333333 | Global_Theme_Default.xaml:507 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier6` | Color | #000000 | Global_Theme_Default.xaml:508 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier7` | Color | #000000 | Global_Theme_Default.xaml:509 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier8` | Color | #FFFFFF | Global_Theme_Default.xaml:510 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier9` | Color | #000000 | Global_Theme_Default.xaml:511 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_Background_Tier1` | Color | #F2F2F2 | Global_Theme_Default.xaml:479 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier10` | Color | #DD4236 | Global_Theme_Default.xaml:497 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier11` | Color | #97A8BA | Global_Theme_Default.xaml:499 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier12` | Color | #1A1A1A | Global_Theme_Default.xaml:501 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier2` | Color | #FFD900 | Global_Theme_Default.xaml:481 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier3` | Color | #FFA71E | Global_Theme_Default.xaml:483 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier4` | Color | #7FFC08 | Global_Theme_Default.xaml:485 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier5` | Color | #41FFDB | Global_Theme_Default.xaml:487 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier6` | Color | #3182F7 | Global_Theme_Default.xaml:489 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier7` | Color | #B732FD | Global_Theme_Default.xaml:491 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier8` | Color | #DB1514 | Global_Theme_Default.xaml:493 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier9` | Color | #FF42A7 | Global_Theme_Default.xaml:495 | 1 (1) | 94 | 197 | 3 |
| `A_Duration_Button_Select` | Duration | 0:0:0.36 | Global_Timings.xaml:7 | 5 (4) | 93 | 303 | 0 |
| `A_Color_GlassDescriptionContainer` | ColorAlias | {SR H_Color_Glass_Purple_40pc} → #66000000 | Global_Theme_Default.xaml:376 | 8 (3) | 93 | 222 | 0 |
| `H_CornerRadius_Level` | CornerRadius | 2,2,2,2 | Shared_PlayerLevel.xaml:6 | 5 (1) | 93 | 216 | 3 |
| `H_CornerRadius_LevelWithPrestige` | CornerRadius | 0,2,2,0 | Shared_PlayerLevel.xaml:7 | 1 (1) | 93 | 212 | 3 |

Notes:
- `H_Color_Glass_Purple_20pc/40pc/60pc` are named purple but hold black (`#33000000`, `#66000000`, `#99000000`, `Global_Colors.xaml:55-61`). Together with `A_Color_ButtonBar_Background` they are the dial for "how dark is glass" across most menus.
- `A_Double_SceneWidth`/`A_Double_SceneHeight` (1920/1080) define the page box that every menu is laid out in; see [magic numbers](#recurring-magic-numbers).
- `A_Boolean_True/False`, `A_StringVisConverter`, `A_FZBooleanToVisibilityConverter` have huge reach but are plumbing, not knobs.

## Colour knobs

`Color`, `ColorAlias`, `SolidColorBrush`, `LinearGradientBrush`; aliases are followed to the final literal (`→`).

| Key | Type | Value | Defined at | Direct refs (files) | Reach files | Reach sites | HUD files |
|---|---|---|---|---|---|---|---|
| `H_Color_Primary_White` | Color | #FFffffff | Global_Colors.xaml:19 | 664 (159) | 283 | 4687 | 39 |
| `H_Color_Primary_Black` | Color | #FF000000 | Global_Colors.xaml:32 | 485 (121) | 263 | 3355 | 23 |
| `H_Color_Glass_Purple_20pc` | Color | #33000000 | Global_Colors.xaml:55 | 78 (50) | 247 | 886 | 23 |
| `A_Color_ButtonBar_Background` | ColorAlias | {SR H_Color_Glass_Purple_20pc} → #33000000 | Global_Theme_Default.xaml:333 | 4 (2) | 231 | 486 | 17 |
| `H_Color_Primary_Green` | Color | #FFcaff02 | Global_Colors.xaml:17 | 130 (69) | 219 | 1565 | 11 |
| `H_Color_Primary_Yellow` | Color | #FFfff200 | Global_Colors.xaml:11 | 232 (92) | 196 | 1311 | 21 |
| `H_Color_Glass_Purple_40pc` | Color | #66000000 | Global_Colors.xaml:59 | 68 (37) | 188 | 1192 | 9 |
| `H_Color_StrokeHighlight_DefaultInner` | ColorAlias | {SR H_Color_Primary_Black} → #FF000000 | Global_Theme_Default.xaml:105 | 3 (1) | 158 | 656 | 0 |
| `H_Color_StrokeHighlight_DefaultOuter` | ColorAlias | {SR H_Color_Primary_Green} → #FFcaff02 | Global_Theme_Default.xaml:106 | 3 (1) | 158 | 656 | 0 |
| `A_Color_LoadingSpinner_Default` | Color | #FFFFFFFF | Global_Colors.xaml:362 | 1 (1) | 120 | 240 | 4 |
| `H_Color_CarClassBadge_Unknown` | Color | #FF969696 | Global_KitParts.xaml:1817 | 2 (1) | 101 | 206 | 2 |
| `H_Color_CarClassBadge_PIRange` | Color | #FF404040 | Global_KitParts.xaml:1819 | 1 (1) | 101 | 200 | 2 |
| `H_Color_Primary_Pink` | Color | #FFff0088 | Global_Colors.xaml:9 | 75 (37) | 98 | 574 | 7 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier1` | Color | #333333 | Global_Theme_Default.xaml:503 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier10` | Color | #1C1C1C | Global_Theme_Default.xaml:512 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier11` | Color | #1C1C1C | Global_Theme_Default.xaml:513 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier12` | Color | #000000 | Global_Theme_Default.xaml:514 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier2` | Color | #000000 | Global_Theme_Default.xaml:504 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier3` | Color | #000000 | Global_Theme_Default.xaml:505 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier4` | Color | #000000 | Global_Theme_Default.xaml:506 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier5` | Color | #333333 | Global_Theme_Default.xaml:507 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier6` | Color | #000000 | Global_Theme_Default.xaml:508 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier7` | Color | #000000 | Global_Theme_Default.xaml:509 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier8` | Color | #FFFFFF | Global_Theme_Default.xaml:510 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_ReadableOnBackground_Tier9` | Color | #000000 | Global_Theme_Default.xaml:511 | 1 (1) | 94 | 234 | 3 |
| `A_Color_PlayerLevel_Background_Tier1` | Color | #F2F2F2 | Global_Theme_Default.xaml:479 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier10` | Color | #DD4236 | Global_Theme_Default.xaml:497 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier11` | Color | #97A8BA | Global_Theme_Default.xaml:499 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier12` | Color | #1A1A1A | Global_Theme_Default.xaml:501 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier2` | Color | #FFD900 | Global_Theme_Default.xaml:481 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier3` | Color | #FFA71E | Global_Theme_Default.xaml:483 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier4` | Color | #7FFC08 | Global_Theme_Default.xaml:485 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier5` | Color | #41FFDB | Global_Theme_Default.xaml:487 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier6` | Color | #3182F7 | Global_Theme_Default.xaml:489 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier7` | Color | #B732FD | Global_Theme_Default.xaml:491 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier8` | Color | #DB1514 | Global_Theme_Default.xaml:493 | 1 (1) | 94 | 197 | 3 |
| `A_Color_PlayerLevel_Background_Tier9` | Color | #FF42A7 | Global_Theme_Default.xaml:495 | 1 (1) | 94 | 197 | 3 |
| `A_Color_GlassDescriptionContainer` | ColorAlias | {SR H_Color_Glass_Purple_40pc} → #66000000 | Global_Theme_Default.xaml:376 | 8 (3) | 93 | 222 | 0 |
| `H_Color_HighlightedItemBg` | ColorAlias | {SR H_Color_Primary_Black} → #FF000000 | Global_Theme_Default.xaml:102 | 13 (12) | 91 | 290 | 0 |
| `H_Color_StrokeHighlight_ListInner` | ColorAlias | {SR H_Color_Primary_Green} → #FFcaff02 | Global_Theme_Default.xaml:107 | 2 (1) | 91 | 281 | 0 |
| `H_Color_StrokeHighlight_ListOuter` | ColorAlias | {SR H_Color_Primary_Black} → #FF000000 | Global_Theme_Default.xaml:108 | 2 (1) | 91 | 281 | 0 |
| `A_Color_Tint_ScreenBackground` | Color | #40000000 | Global_Colors.xaml:141 | 4 (2) | 89 | 96 | 0 |
| `A_Color_DropShadow` | Color | #38000000 | Global_Colors.xaml:202 | 17 (9) | 78 | 348 | 15 |
| `A_Color_DarkenedBar_Background` | Color | #33000000 | Global_Theme_Default.xaml:336 | 6 (4) | 74 | 101 | 4 |
| `H_Color_Primary_Purple` | Color | #FF341735 | Global_Colors.xaml:7 | 70 (33) | 69 | 214 | 2 |
| `A_Color_ListItemText_Focused` | ColorAlias | {SR H_Color_Primary_White} → #FFffffff | Global_Theme_Default.xaml:330 | 10 (10) | 64 | 244 | 0 |
| `A_Color_HUDDropShadow` | Color | #3C000000 | Global_Theme_Default.xaml:7 | 6 (6) | 60 | 616 | 36 |
| `A_Color_Body_Text` | Color | #FFFFFFFF | Global_Colors.xaml:195 | 20 (14) | 56 | 142 | 0 |
| `A_Color_PopupBgGlass` | Color | #26000000 | Global_Colors.xaml:240 | 1 (1) | 51 | 52 | 1 |
| `H_Color_Primary_Grey_80pc` | Color | #FFCECECE | Global_Colors.xaml:27 | 35 (15) | 48 | 302 | 0 |
| `A_Color_White` | Color | #FFFEFEFE | Global_Colors.xaml:67 | 76 (37) | 47 | 264 | 7 |
| `A_Color_SubHeader_Text` | Color | #FFFFFFFF | Global_Colors.xaml:193 | 45 (29) | 47 | 216 | 1 |
| `H_Color_UISelfShadow_ForSubgraph` | Color | #66FFFFFF | Global_KitParts.xaml:1077 | 1 (1) | 47 | 128 | 0 |
| `A_Color_GlassPanel_Interactive` | Color | #26FFFFFF | Global_Theme_Default.xaml:342 | 8 (6) | 45 | 121 | 0 |
| `A_Color_Header_Text` | ColorAlias | {SR H_Color_Primary_Black} → #FF000000 | Global_Colors.xaml:185 | 26 (10) | 41 | 160 | 0 |
| `H_Color_TabBar_Button` | ColorAlias | {SR H_Color_Primary_White} → #FFffffff | Global_Colors.xaml:34 | 1 (1) | 39 | 93 | 0 |
| `H_Color_TabBar_Button_Highlight_Inner` | ColorAlias | {SR H_Color_Primary_Black} → #FF000000 | Global_Colors.xaml:37 | 1 (1) | 39 | 93 | 0 |
| `H_Color_TabBar_Button_Highlight_Outer` | ColorAlias | {SR H_Color_Primary_Green} → #FFcaff02 | Global_Colors.xaml:40 | 1 (1) | 39 | 93 | 0 |
| `H_Color_TabBar_Divider` | Color | #FF666666 | Global_Colors.xaml:47 | 1 (1) | 39 | 93 | 0 |
| `H_Color_TabBar_DisabledContent` | Color | #FF666666 | Global_Colors.xaml:45 | 2 (1) | 39 | 92 | 0 |
| `H_Color_Primary_Grey_70pc` | Color | #FFB3B3B3 | Global_Colors.xaml:25 | 51 (20) | 38 | 346 | 1 |
| `A_Color_Rarity_Legendary` | Color | #ED8507 | Global_Theme_Default.xaml:119 | 7 (3) | 34 | 120 | 0 |
| `A_Color_Rarity_Common` | Color | #2AA819 | Global_Theme_Default.xaml:113 | 4 (4) | 34 | 118 | 0 |
| `A_Color_Rarity_Epic` | Color | #D147EA | Global_Theme_Default.xaml:117 | 4 (4) | 34 | 118 | 0 |
| `A_Color_Rarity_Rare` | Color | #07ABD1 | Global_Theme_Default.xaml:115 | 3 (3) | 34 | 116 | 0 |
| `A_Color_TextMenu_Text_Default` | Color | #000000 | Global_Theme_Default.xaml:320 | 10 (7) | 33 | 210 | 1 |
| `A_Color_HorizonEditionGradientA` | Color | #FFDF39DC | Global_Theme_Default.xaml:121 | 11 (9) | 31 | 123 | 0 |
| `A_Color_HorizonEditionGradientB` | Color | #FF406FFF | Global_Theme_Default.xaml:123 | 11 (9) | 31 | 123 | 0 |
| `A_Color_UISelfShadow` | Color | #4D000000 | Global_Colors.xaml:312 | 2 (2) | 31 | 117 | 1 |
| `A_Color_HUD_Text` | ColorAlias | {SR H_Color_Primary_White} → #FFffffff | Global_Colors.xaml:199 | 14 (10) | 30 | 438 | 23 |
| `A_Color_Tab_Shadow_End` | Color | #00000000 | Global_Theme_Default.xaml:32 | 2 (1) | 27 | 31 | 0 |
| `A_Color_Tab_Shadow_Start` | Color | #40000000 | Global_Theme_Default.xaml:31 | 2 (1) | 27 | 31 | 0 |
| `A_Color_TextMenu_Text_Highlighted` | Color | #FFFFFFFF | Global_Colors.xaml:315 | 15 (8) | 26 | 85 | 0 |
| `A_Color_Tile_Title_Alternate` | Color | #FFFFFFFF | Global_Colors.xaml:145 | 17 (7) | 25 | 108 | 0 |
| `A_Color_Transparent` | Color | #00000000 | Global_Colors.xaml:66 | 18 (7) | 23 | 207 | 3 |
| `A_Color_Network_CountdownText` | ColorAlias | {SR H_Color_Primary_White} → #FFffffff | Global_Colors.xaml:220 | 2 (1) | 20 | 34 | 0 |
| `A_Color_Network_CountdownTimeText` | ColorAlias | {SR H_Color_Primary_Yellow} → #FFfff200 | Global_Colors.xaml:222 | 1 (1) | 20 | 33 | 0 |
| `A_Color_OptionsItem_Disabled` | ColorAlias | {SR H_Color_Primary_White} → #FFffffff | Global_Colors.xaml:106 | 21 (5) | 18 | 166 | 1 |
| `A_Color_Stat_Negative` | Color | #EA1F54 | Global_Colors.xaml:218 | 5 (2) | 18 | 128 | 0 |
| `A_Color_Stat_Positive` | Color | #82D81D | Global_Colors.xaml:211 | 4 (2) | 18 | 127 | 0 |

## Size, spacing and corner knobs

`Double`, `Thickness`, `CornerRadius`, `GridLength`, `Margin`, `CornerRadiusAlias`, `Size`, `Int32`.

| Key | Type | Value | Defined at | Direct refs (files) | Reach files | Reach sites | HUD files |
|---|---|---|---|---|---|---|---|
| `A_Double_FontSize_Minimum` | Double | 19.24 | Global_TextStyles.xaml:29 | 12 (4) | 259 | 2789 | 42 |
| `A_Double_SceneWidth` | Double | 1920 | Global_Sizes.xaml:55 | 5 (5) | 244 | 700 | 7 |
| `A_Double_SceneHeight` | Double | 1080 | Global_Sizes.xaml:56 | 3 (3) | 244 | 693 | 7 |
| `A_Double_LineAdjust_HorizonA` | Double | -0.125 | Global_TextStyles.xaml:15 | 3 (3) | 238 | 2081 | 40 |
| `A_CornerRadius_ConsoleButtonBarBackground_All` | CornerRadius | 22.5 | Global_Material.xaml:252 | 2 (2) | 207 | 212 | 1 |
| `A_Thickness_Margin_ButtonBar` | Thickness | 72,0,72,51 | Shared_Bars.xaml:10 | 5 (4) | 206 | 243 | 1 |
| `A_Thickness_StrokeHighlight_DefaultInner` | Thickness | 4 | Global_Sizes.xaml:8 | 2 (1) | 158 | 655 | 0 |
| `A_Thickness_StrokeHighlight_DefaultOuter` | Thickness | 4 | Global_Sizes.xaml:9 | 2 (1) | 158 | 655 | 0 |
| `H_CornerRadius_All_1px` | CornerRadius | 1,1,1,1 | Global_Sizes.xaml:13 | 6 (3) | 155 | 831 | 3 |
| `A_Double_LineAdjust_HorizonC` | Double | -0.125 | Global_TextStyles.xaml:17 | 1 (1) | 145 | 491 | 19 |
| `H_CornerRadius_All_2px` | CornerRadius | 2,2,2,2 | Global_Sizes.xaml:15 | 13 (8) | 119 | 570 | 0 |
| `A_Double_LineAdjust_HorizonD` | Double | 0 | Global_TextStyles.xaml:18 | 1 (1) | 101 | 446 | 15 |
| `H_InvalidCarClassRestriction` | Int32 | -1 | Global_KitParts.xaml:1815 | 5 (3) | 101 | 204 | 2 |
| `A_Span_LoadingMargin` | Thickness | 43, 60 | Shared_LoadingScreens.xaml:9 | 5 (1) | 95 | 121 | 0 |
| `A_Double_LoadingSpinner_Height` | Double | 59 | Global_Controls.xaml:2 | 4 (1) | 95 | 118 | 0 |
| `H_CornerRadius_Level` | CornerRadius | 2,2,2,2 | Shared_PlayerLevel.xaml:6 | 5 (1) | 93 | 216 | 3 |
| `H_CornerRadius_LevelWithPrestige` | CornerRadius | 0,2,2,0 | Shared_PlayerLevel.xaml:7 | 1 (1) | 93 | 212 | 3 |
| `A_Double_PrestigeIcon_Height` | Double | 30 | Shared_Leaderboard.xaml:15 | 1 (1) | 89 | 130 | 1 |
| `A_Int32_DisableMotionBlur` | Int32 | 0 | Global_KitParts.xaml:1020 | 5 (3) | 85 | 317 | 0 |
| `A_CornerRadius_Inner_All` | CornerRadius | 4 | Global_Material.xaml:236 | 5 (4) | 80 | 382 | 17 |
| `A_Int32_EnableMotionBlur` | Int32 | 1 | Global_KitParts.xaml:1022 | 22 (4) | 78 | 259 | 0 |
| `A_Double_LineAdjust_HorizonB` | Double | -0.125 | Global_TextStyles.xaml:16 | 2 (2) | 72 | 440 | 9 |
| `A_Thickness_Margin_PlayerBar` | Thickness | 36,44,36,0 | Global_Controls.xaml:2414 | 3 (3) | 72 | 80 | 0 |
| `A_Double_Size_PlayerBar_Height` | Double | 34 | Shared_Bars.xaml:56 | 6 (1) | 71 | 82 | 0 |
| `H_CornerRadius_All_3px` | CornerRadius | 3,3,3,3 | Global_Sizes.xaml:17 | 9 (5) | 70 | 318 | 7 |
| `A_Double_Size_PlayerBar` | Double | 44 | Shared_Bars.xaml:55 | 4 (2) | 70 | 83 | 0 |
| `A_Preset_CornerRadius_Divider` | CornerRadius | 2,2,2,2 | Shared_LiveTile.xaml:101 | 4 (2) | 63 | 299 | 2 |
| `H_Margin_Text_ListOption` | Thickness | 24,0,24,0 | Global_KitParts.xaml:96 | 3 (3) | 63 | 257 | 0 |
| `A_Thickness_KeyboardButtonBorder` | Thickness | 3 | Global_DefaultStyles.xaml:326 | 3 (1) | 59 | 272 | 14 |
| `A_CornerRadius_KeyboardButtonBarBackground_All` | CornerRadius | 4 | Global_Material.xaml:250 | 2 (1) | 59 | 272 | 14 |
| `A_Double_One` | Double | 1 | Global_DefaultStyles.xaml:324 | 2 (2) | 59 | 271 | 14 |
| `A_Double_Invert` | Double | -1 | Global_DefaultStyles.xaml:325 | 1 (1) | 59 | 270 | 14 |
| `A_Thickness_ScenePadding` | Thickness | 78 | Global_Sizes.xaml:88 | 2 (2) | 56 | 56 | 0 |
| `A_Int32_One` | Int32 | 1 | Global_Converters.xaml:553 | 7 (4) | 49 | 76 | 0 |
| `A_Double_TextMenu_Height_Default` | Double | 50 | Shared_TextMenus.xaml:356 | 30 (22) | 47 | 250 | 0 |
| `A_CornerRadius_Outer_All` | CornerRadius | 8 | Global_Material.xaml:222 | 5 (3) | 46 | 168 | 6 |
| `A_Thickness_ScrollViewer_TextMenu_Margin_Dynamic` | Thickness | -18,0,-18,0 | Shared_TextMenus.xaml:143 | 1 (1) | 43 | 80 | 0 |
| `A_Thickness_ScenePadding_Opus` | Thickness | 78,120,78,152 | Global_Sizes.xaml:90 | 2 (2) | 42 | 46 | 0 |
| `A_Thickness_ListBox_TextMenu_PanelMargin_Dynamic` | Thickness | 18,0,18,0 | Shared_TextMenus.xaml:151 | 2 (2) | 41 | 59 | 0 |
| `H_CapHeight_TabBar` | Double | 18 | Global_KitParts.xaml:2293 | 3 (2) | 40 | 112 | 0 |
| `H_Height_TabBar` | Double | 38 | Global_KitParts.xaml:2288 | 5 (1) | 40 | 73 | 0 |
| `A_Double_Default_TitleBlock_Width` | Double | 668 | Shared_Popups.xaml:57 | 5 (4) | 37 | 42 | 0 |
| `H_Margin_ScrollingTabBar` | Thickness | 0,30 | Global_KitParts.xaml:2290 | 3 (1) | 34 | 47 | 0 |
| `A_SkewTransform_HUD_Italics_Angle` | Double | -8 | Shared_Hud.xaml:7 | 2 (2) | 25 | 102 | 21 |
| `A_Double_PopupTextWidth` | Double | 650 | Shared_Popups.xaml:2 | 1 (1) | 22 | 27 | 0 |
| `A_Double_LineAdjust_HorizonF` | Double | 0 | Global_TextStyles.xaml:20 | 1 (1) | 20 | 157 | 3 |
| `A_CornerRadius_InnerInner_All` | CornerRadius | 2 | Global_Material.xaml:246 | 4 (2) | 20 | 125 | 0 |
| `A_Double_OptionsItemOpacity_Disabled` | Double | 0.6 | Global_Controls.xaml:4 | 12 (4) | 19 | 168 | 1 |
| `A_Thickness_StrokeHighlight_TileInner` | Thickness | 8 | Global_Sizes.xaml:10 | 4 (2) | 19 | 156 | 0 |
| `A_Thickness_StrokeHighlight_TileOuter` | Thickness | 4 | Global_Sizes.xaml:11 | 4 (2) | 19 | 156 | 0 |
| `A_Double_CampaignSetupFlyerHeight` | Double | 708 | Shared_EventBlueprints.xaml:31 | 3 (2) | 18 | 35 | 0 |
| `A_Double_CampaignSetupFlyerWidth` | Double | 442 | Shared_EventBlueprints.xaml:29 | 3 (2) | 18 | 35 | 0 |
| `A_CornerRadius_Outer_Bottom` | CornerRadius | 0,0,8,8 | Global_Material.xaml:230 | 3 (2) | 17 | 42 | 0 |
| `A_Stroke_CornerRadius_Divider` | CornerRadius | 2,2,2,2 | Shared_Spinners.xaml:85 | 1 (1) | 16 | 108 | 1 |
| `A_CapHeight_Cell` | Double | 18 | Shared_DriverList.xaml:29 | 1 (1) | 16 | 79 | 0 |
| `A_CapHeight_DriverListHeading` | Double | 22 | Shared_DriverList.xaml:28 | 1 (1) | 15 | 38 | 0 |
| `H_Double_Shift_Amount_Min` | Double | -310 | Shared_CarSelect.xaml:685 | 2 (1) | 15 | 23 | 0 |
| `ListItemWidthScale` | Double | -1 | Shared_Carousel.xaml:699 | 1 (1) | 15 | 23 | 0 |
| `hfjdsklahfds` | Double | 200 | Shared_CarSelect.xaml:692 | 1 (1) | 15 | 22 | 0 |
| `H_CornerRadius_Bottom_1px` | CornerRadius | 0,0,1,1 | Global_Sizes.xaml:45 | 2 (1) | 15 | 17 | 0 |
| `H_CornerRadius_Top_2px` | CornerRadius | 2,2,0,0 | Global_Sizes.xaml:35 | 2 (1) | 15 | 16 | 0 |
| `A_Size_ColumnWidthPopoutIcon` | Double | 48 | Shared_Leaderboard.xaml:11 | 3 (1) | 14 | 84 | 0 |
| `A_CornerRadius_AdditionalInfoPanel_Background` | CornerRadius | 0 | Shared_EventBlueprints.xaml:2371 | 1 (1) | 14 | 36 | 0 |
| `A_Double_CampaignSetupFlyerHalfWidth` | Double | 221 | Shared_EventBlueprints.xaml:30 | 2 (1) | 14 | 29 | 0 |
| `A_Size_RowHeight` | Double | 50 | Shared_DriverList.xaml:9 | 2 (2) | 14 | 26 | 0 |
| `A_Thickness_Popularity_StarGaps` | Thickness | 0,0,14.5,0 | Shared_CarInfoControls.xaml:6 | 8 (1) | 14 | 22 | 0 |
| `H_Height_FullScreenCarousel` | Double | 759 | Global_KitParts.xaml:4544 | 2 (1) | 14 | 18 | 0 |
| `A_Size_HeaderRowHeight` | Double | 50 | Shared_DriverList.xaml:8 | 1 (1) | 14 | 17 | 0 |
| `A_Margin_SpinnerTrailingMargin` | Thickness | 0,0,0,0 | Shared_Spinners.xaml:141 | 2 (2) | 13 | 80 | 1 |
| `H_Width_PopUp` | Double | 668 | Global_Material.xaml:193 | 13 (12) | 12 | 13 | 0 |

Inline radii bypass these keys: there are 198 inline material extensions (156 `{Roundtangle}` including 11 bare ones, 22 `{GlassRoundtangle ...}`, 20 `{RoundtangleStroke ...}`); 166 of them set a `CornerRadius` (most common: `2` about 25 times, a `{CornerRadius ...}` sub-extension about 24, `8` about 15), 5 of those through `H_CornerRadius_All_1px/2px/3px`, and none through an `A_CornerRadius_*` key; the other 32 set no radius (their default is set by game code, unverified). Changing `A_CornerRadius_Outer_All` (8) or `A_CornerRadius_Inner_All` (4) does not round or square any of them.

## Timing knobs

| Key | Type | Value | Defined at | Direct refs (files) | Reach files | Reach sites | HUD files |
|---|---|---|---|---|---|---|---|
| `A_Duration_Transition_Spread` | Duration | 0:0:0.0 | Global_Transitions.xaml:12 | 21 (4) | 176 | 215 | 2 |
| `A_Duration_Transition_Delay` | Duration | 0:0:0.15 | Global_Transitions.xaml:13 | 17 (3) | 169 | 195 | 2 |
| `A_Duration_Button_Select` | Duration | 0:0:0.36 | Global_Timings.xaml:7 | 5 (4) | 93 | 303 | 0 |
| `A_Duration_Transition_TiledMenu_FastDelay` | Duration | 0:0:0.325 | Global_Transitions.xaml:77 | 7 (1) | 13 | 19 | 0 |
| `A_Duration_Transition_TiledMenu_Spread` | Duration | 0:0:0.25 | Global_Transitions.xaml:74 | 7 (1) | 13 | 19 | 0 |
| `A_Duration_Transition_TiledMenu_FastSpread` | Duration | 0:0:0.125 | Global_Transitions.xaml:75 | 5 (1) | 13 | 17 | 0 |
| `A_Duration_Transition_TiledMenu_Delay` | Duration | 0:0:0.450 | Global_Transitions.xaml:76 | 3 (1) | 13 | 15 | 0 |
| `time_show_discovered` | KeyTime | 0:0:0.5 | Shared_Spatial.xaml:16 | 8 (2) | 8 | 22 | 4 |
| `time_show_icon_speed_up` | KeyTime | 0:0:0.6 | Shared_Spatial.xaml:17 | 4 (2) | 8 | 18 | 4 |
| `A_Duration_Transition_Delay_PostRace_InOnly` | Duration | 0:0:0.3 | Global_Transitions.xaml:675 | 4 (3) | 5 | 10 | 0 |
| `A_Duration_Transition_Spread_PostRace_InOnly` | Duration | 0:0:0.3 | Global_Transitions.xaml:674 | 4 (3) | 5 | 10 | 0 |
| `A_KeyTime_TombolaResetTime` | KeyTime | 0:0:0.3495 | Shared_Tombola.xaml:459 | 8 (4) | 4 | 25 | 0 |
| `A_TimeSpan_TombolaFlashOffsetFadeInEnd` | TimeSpan | -0:0:0.0495 | Shared_Tombola.xaml:462 | 3 (3) | 4 | 10 | 0 |
| `A_TimeSpan_TombolaFlashOffsetFadeInStart` | TimeSpan | -0:0:0.3 | Shared_Tombola.xaml:461 | 3 (3) | 4 | 8 | 0 |
| `A_TimeSpan_TombolaFlashOffsetFadeOutStart` | TimeSpan | 0:0:0.0495 | Shared_Tombola.xaml:463 | 3 (3) | 4 | 8 | 0 |
| `A_TimeSpan_TombolaFlashOffsetFadeOutEnd` | TimeSpan | 0:0:0.3495 | Shared_Tombola.xaml:464 | 3 (3) | 4 | 6 | 0 |
| `H_Wibble_Start` | KeyTime | 0:0:0.6 | Shared_Campaign.xaml:24 | 4 (1) | 3 | 34 | 0 |
| `H_Wibble_OutTime` | TimeSpan | 0:0:0.1 | Shared_Campaign.xaml:20 | 3 (1) | 3 | 33 | 0 |
| `H_Wibble_Out1` | OffsetKeyTime | KeyTime={SR H_Wibble_Start} Offset={SR H_Wibble_OutTime} | Shared_Campaign.xaml:25 | 4 (1) | 3 | 30 | 0 |
| `H_Wibble_InTime` | TimeSpan | 0:0:0.1 | Shared_Campaign.xaml:21 | 3 (1) | 3 | 29 | 0 |
| `H_Wibble_In1` | OffsetKeyTime | KeyTime={SR H_Wibble_Out1} Offset={SR H_Wibble_InTime} | Shared_Campaign.xaml:28 | 4 (1) | 3 | 26 | 0 |
| `H_Wibble_Out2` | OffsetKeyTime | KeyTime={SR H_Wibble_In1} Offset={SR H_Wibble_OutTime} | Shared_Campaign.xaml:31 | 4 (1) | 3 | 22 | 0 |
| `H_Wibble_In2` | OffsetKeyTime | KeyTime={SR H_Wibble_Out2} Offset={SR H_Wibble_InTime} | Shared_Campaign.xaml:34 | 4 (1) | 3 | 18 | 0 |
| `H_Wibble_Out3` | OffsetKeyTime | KeyTime={SR H_Wibble_In2} Offset={SR H_Wibble_OutTime} | Shared_Campaign.xaml:37 | 4 (1) | 3 | 14 | 0 |
| `H_Widget_SlideBegin` | KeyTime | 0:0:0.0 | Shared_Campaign.xaml:155 | 2 (1) | 3 | 12 | 0 |
| `A_Duration_ActivityInfoPanel_Transition` | Duration | 0:0:0.5 | Shared_ActivityInfoPanel.xaml:94 | 7 (1) | 3 | 11 | 0 |
| `H_Widget_SlideDelayTime` | TimeSpan | 0:0:0.3 | Shared_Campaign.xaml:150 | 1 (1) | 3 | 11 | 0 |
| `H_Wibble_In3` | OffsetKeyTime | KeyTime={SR H_Wibble_Out3} Offset={SR H_Wibble_InTime} | Shared_Campaign.xaml:40 | 4 (1) | 3 | 10 | 0 |
| `H_Widget_SlideWait` | OffsetKeyTime | KeyTime={SR H_Widget_SlideBegin} Offset={SR H_Widget_SlideDelayTime} | Shared_Campaign.xaml:156 | 2 (1) | 3 | 10 | 0 |
| `H_Widget_SlideInTime` | TimeSpan | 0:0:0.2 | Shared_Campaign.xaml:151 | 1 (1) | 3 | 9 | 0 |
| `A_Duration_ActivityInfoPanel_Delay` | Duration | 0:0:0.5 | Shared_ActivityInfoPanel.xaml:95 | 2 (1) | 3 | 8 | 0 |
| `H_Widget_SlideIn` | OffsetKeyTime | KeyTime={SR H_Widget_SlideWait} Offset={SR H_Widget_SlideInTime} | Shared_Campaign.xaml:159 | 2 (1) | 3 | 8 | 0 |
| `H_Wibble_Pause` | TimeSpan | 0:0:4.0 | Shared_Campaign.xaml:22 | 1 (1) | 3 | 7 | 0 |
| `H_Widget_SlideStayTime` | TimeSpan | 0:0:2.0 | Shared_Campaign.xaml:152 | 1 (1) | 3 | 7 | 0 |
| `H_Wibble_Loop` | OffsetKeyTime | KeyTime={SR H_Wibble_In3} Offset={SR H_Wibble_Pause} | Shared_Campaign.xaml:43 | 3 (1) | 3 | 6 | 0 |
| `A_KeyTime_GlowFade` | OffsetKeyTime | KeyTime=0:0:0.06 Offset=0:0:0 | Shared_Hud.xaml:838 | 2 (1) | 3 | 6 | 3 |
| `H_Widget_SlideStay` | OffsetKeyTime | KeyTime={SR H_Widget_SlideIn} Offset={SR H_Widget_SlideStayTime} | Shared_Campaign.xaml:162 | 2 (1) | 3 | 6 | 0 |
| `H_Widget_SlideOutTime` | TimeSpan | 0:0:0.2 | Shared_Campaign.xaml:153 | 1 (1) | 3 | 5 | 0 |
| `H_Widget_SlideOut` | OffsetKeyTime | KeyTime={SR H_Widget_SlideStay} Offset={SR H_Widget_SlideOutTime} | Shared_Campaign.xaml:165 | 1 (1) | 3 | 4 | 0 |
| `A_KeyTime_Star_Slam_AlphaOn_Begin` | OffsetKeyTime | KeyTime=0:0:0 Offset=0:0:0 | Shared_PanelStarRewards.xaml:46 | 3 (1) | 2 | 75 | 0 |

`VCCC-QuickMenus` already changes `A_Duration_Transition_Delay` (0.15 → 0.06 s, `mods/VCCC-QuickMenus/mediapc/UI/Resources/Anthem/Global_Transitions.xaml`). `A_Duration_Button_Select` (0.36 s, the only key in `Global_Timings.xaml`, reach 93 files) has not been touched by any of our mods.

## Effect knobs

| Key | Type | Value | Defined at | Direct refs (files) | Reach files | Reach sites | HUD files |
|---|---|---|---|---|---|---|---|
| `A_MotionBlurEffect` | MotionBlurEffect |  | Global_Material.xaml:209 | 39 (15) | 106 | 411 | 1 |
| `A_DropShadowEffect_HelpBar` | DropShadowEffect | Color={SR A_Color_DropShadow} BlurRadius=0 ShadowDepth=2 | Global_DefaultStyles.xaml:6 | 1 (1) | 59 | 275 | 14 |
| `A_DropShadowEffect_DefaultHud` | DropShadowEffect | Color={SR A_Color_HUDDropShadow} BlurRadius=0 ShadowDepth=2 | Global_Theme_Default.xaml:9 | 54 (30) | 56 | 576 | 35 |
| `A_Effect_HighContrastModeDropShadow` | DropShadowEffect | Color=#00000000 BlurRadius=0 ShadowDepth=0 | Global_Theme_Default.xaml:19 | 15 (7) | 7 | 33 | 1 |
| `A_Effect_HighContrastModeDropShadow_Large` | DropShadowEffect | Color=#00000000 BlurRadius=0 ShadowDepth=0 | Global_Theme_Default.xaml:24 | 3 (3) | 3 | 8 | 1 |
| `H_MilestoneBlur` | MotionBlurEffect |  | Shared_Campaign.xaml:301 | 2 (1) | 2 | 4 | 0 |
| `A_DropShadowEffect_SkillsHud` | DropShadowEffect | Color=#3C000000 BlurRadius=0 ShadowDepth=2 | Global_Theme_Default.xaml:14 | 5 (1) | 1 | 20 | 1 |
| `A_DropShadow_ActivityInfoPanel` | DropShadowEffect | BlurRadius=0 ShadowDepth=2.5 Color={SR A_Color_HUDDropShadow} | Shared_ActivityInfoPanel.xaml:6 | 1 (1) | 1 | 7 | 0 |
| `PART_DEBUG_TextContrastTest_Outline` | OutlineEffect | ThicknessInPixels=3 UiScalerValue={Binding Path=ScaleValue, Source={S… | Global_TextStyles.xaml:232 | 0 (0) | 0 | 0 | 0 |

`A_DropShadowEffect_DefaultHud` is the shared drop shadow of HUD text: 54 direct refs in 30 files, 35 HUD files reached. Its colour is `A_Color_HUDDropShadow` (`#3C000000`, `Global_Theme_Default.xaml:7`). The high-contrast theme sets the colour to `#FF000000` and `ShadowDepth` 3 (`Global_Theme_HighContrast.xaml:86-87`). Two exceptions: `Controls/HUDMajorNotificationControl.xaml:154` defines its own `A_DropShadowEffect_DefaultHud` (same colour key, `ShadowDepth` 3) for its 2 uses (lines 341, 348), so a global `BlurRadius`/`ShadowDepth` change does not reach it (a colour change does); and `A_DropShadowEffect_SkillsHud` (used only by `Controls/HUDSkillControl.xaml`) has the literal `#3C000000`, so it ignores `A_Color_HUDDropShadow`.

## Material preset knobs

`FZMaterialPreset*` resources are the game's own panel/glass/stroke definitions. They inherit through their own `BasedOn` attribute (e.g. `A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base` `BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}" BlurAmount="Medium"`, `Global_Material.xaml:218-221`). `A_FZMaterialPreset_FlatPanel_Base` itself is empty (`Global_Material.xaml:216`) and is the `BasedOn` root of 74 presets/styles (direct refs that are `BasedOn`: 74 of 108).

| Key | Type | Value | Defined at | Direct refs (files) | Reach files | Reach sites | HUD files |
|---|---|---|---|---|---|---|---|
| `A_FZMaterialPreset_FlatPanel_Base` | FZMaterialPreset |  | Global_Material.xaml:216 | 108 (34) | 277 | 2298 | 35 |
| `A_FZMaterialPreset_Glossy` | FZMaterialPreset | Reflectivity=0.2 ReflectionTextureType=Sharp | Global_Material.xaml:849 | 7 (2) | 246 | 2539 | 30 |
| `A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base` | FZMaterialPresetGlassRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} BlurAmount=Medium | Global_Material.xaml:218 | 37 (19) | 243 | 976 | 20 |
| `A_FZMaterialPresetGlassRoundtangle_GlassPanel_ControllerButtonBackgr… | FZMaterialPresetGlassRoundtangle | BasedOn={SR A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base} Corne… | Global_DefaultStyles.xaml:15 | 1 (1) | 205 | 209 | 1 |
| `A_FZMaterialPresetRoundtangle_FlatPanel_ConsoleButtonBarBackground_A… | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} CornerRadius={SR A_Cor… | Global_Material.xaml:318 | 1 (1) | 205 | 209 | 1 |
| `H_Roundtangle_Outer_1px` | FZMaterialPresetRoundtangle | CornerRadius={SR H_CornerRadius_All_1px} | Global_Material.xaml:3 | 48 (24) | 154 | 793 | 3 |
| `H_GlassRoundtangle_2px` | FZMaterialPresetGlassRoundtangle | BlurAmount=High CornerRadius=2,2,2,2 | Global_Material.xaml:69 | 12 (8) | 125 | 469 | 3 |
| `H_Roundtangle_Outer_2px` | FZMaterialPresetRoundtangle | CornerRadius={SR H_CornerRadius_All_2px} | Global_Material.xaml:6 | 46 (24) | 112 | 452 | 0 |
| `A_FZMaterialPresetGlass_Standard` | FZMaterialPresetGlass | BlurAmount=Medium | Global_Material.xaml:624 | 8 (4) | 92 | 126 | 1 |
| `A_FZMaterialPresetPauseBackground` | FZMaterialPresetPauseBackground | MaskTexture=Game:\Media\UI\Textures\Data_Bound\BackgroundMasks\Mask.t… | Global_Material.xaml:645 | 3 (1) | 89 | 92 | 0 |
| `A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} CornerRadius={SR A_Cor… | Global_Material.xaml:294 | 28 (21) | 79 | 365 | 16 |
| `H_GlassRoundtangle_Low_1px` | FZMaterialPresetGlassRoundtangle | BlurAmount=Low CornerRadius=1,1,1,1 | Global_Material.xaml:77 | 1 (1) | 70 | 74 | 0 |
| `A_FZMaterialPreset_AlphaOnly` | FZMaterialPresetAlphaOnly |  | Global_Material.xaml:214 | 14 (8) | 64 | 302 | 15 |
| `A_FZMaterialPresetGlassRoundtangle_GlassPanel_KeyboardButtonBackgrou… | FZMaterialPresetGlassRoundtangle | BasedOn={SR A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base} Corne… | Global_DefaultStyles.xaml:11 | 1 (1) | 59 | 269 | 14 |
| `A_FZMaterialPresetRoundtangleStroke_FlatPanel_Medium_Inner_All` | FZMaterialPresetRoundtangleStroke | BasedOn={SR A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll} Thickne… | Global_Material.xaml:613 | 1 (1) | 59 | 269 | 14 |
| `A_FZMaterialPresetRoundtangleStroke_FlatPanel_Thin_Inner_All` | FZMaterialPresetRoundtangleStroke | BasedOn={SR A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll} Thickne… | Global_Material.xaml:617 | 1 (1) | 59 | 269 | 14 |
| `H_Roundtangle_Outer_3px` | FZMaterialPresetRoundtangle | CornerRadius={SR H_CornerRadius_All_3px} | Global_Material.xaml:42 | 27 (16) | 58 | 242 | 3 |
| `A_FZMaterialPresetGlass_ScreenBlurMedium` | FZMaterialPresetGlass | BlurAmount=Medium AlphaMode=Clear GlassColor=#ffd0d0d0 HighQuality=Tr… | Global_Material.xaml:634 | 1 (1) | 51 | 52 | 1 |
| `H_GlassRoundtangle_8px` | FZMaterialPresetGlassRoundtangle | BlurAmount=High CornerRadius=8,8,8,8 | Global_Material.xaml:113 | 8 (7) | 44 | 135 | 0 |
| `A_FZMaterialPresetGlassRoundtangle_EmptyItem` | FZMaterialPresetGlassRoundtangle | BasedOn={SR A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base} Corne… | Shared_TextMenus.xaml:358 | 1 (1) | 42 | 97 | 0 |
| `A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} CornerRadius={SR A_Cor… | Global_Material.xaml:254 | 27 (14) | 33 | 119 | 3 |
| `A_FZMaterialPresetGlassRoundtangle_GlassPanel_OuterAll` | FZMaterialPresetGlassRoundtangle | BasedOn={SR A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base} Corne… | Global_Material.xaml:322 | 12 (8) | 33 | 112 | 2 |
| `H_GlassRoundtangle_3px` | FZMaterialPresetGlassRoundtangle | BlurAmount=High CornerRadius=3,3,3,3 | Global_Material.xaml:93 | 10 (7) | 32 | 84 | 4 |
| `H_GlassRoundtangle_1px` | FZMaterialPresetGlassRoundtangle | BlurAmount=High CornerRadius=1,1,1,1 | Global_Material.xaml:65 | 28 (18) | 23 | 50 | 0 |
| `A_FZMaterialPresetAdditive` | FZMaterialPreset | AlphaMode=Additive | Global_Material.xaml:211 | 37 (19) | 22 | 108 | 12 |
| `A_FZMaterialPresetRoundtangle_FlatPanel_InnerInnerAll` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} CornerRadius={SR A_Cor… | Global_Material.xaml:310 | 20 (8) | 20 | 120 | 0 |
| `A_Preset_AdditionalInfoPanel_Background_Opaque` | FZMaterialPresetRoundtangle | CornerRadius={SR A_CornerRadius_AdditionalInfoPanel_Background} | Shared_EventBlueprints.xaml:2372 | 5 (2) | 14 | 35 | 0 |
| `H_Roundtangle_TopOnly_2px` | FZMaterialPresetRoundtangle | CornerRadius={SR H_CornerRadius_Top_2px} | Global_Material.xaml:51 | 4 (4) | 14 | 14 | 0 |
| `A_FZMaterialPresetGlass_Low` | FZMaterialPresetGlass | BlurAmount=Low | Global_Material.xaml:621 | 3 (3) | 13 | 18 | 0 |
| `A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} CornerRadius={SR H_Cor… | Global_Material.xaml:266 | 11 (9) | 11 | 29 | 3 |
| `H_GlassRoundtangle_BottomOnly_1px` | FZMaterialPresetGlassRoundtangle | BlurAmount=High CornerRadius={SR H_CornerRadius_Bottom_1px} | Global_Material.xaml:133 | 1 (1) | 11 | 11 | 0 |
| `H_Roundtangle_TopOnly_1px` | FZMaterialPresetRoundtangle | CornerRadius={SR H_CornerRadius_Top_1px} | Global_Material.xaml:48 | 1 (1) | 11 | 11 | 0 |
| `A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll1px` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} CornerRadius={SR H_Cor… | Global_Material.xaml:258 | 11 (8) | 10 | 40 | 0 |
| `A_Preset_FZMaterial_Base_EliminatorCarGrade_Gradient` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} GradientAngle=-90 | Shared_Eliminator.xaml:6 | 5 (1) | 10 | 39 | 4 |
| `A_FZMaterialPresetGlassRoundtangle_GlassPanel_OuterBottomOnly` | FZMaterialPresetGlassRoundtangle | BasedOn={SR A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base} Corne… | Global_Material.xaml:350 | 4 (2) | 10 | 16 | 0 |
| `H_Roundtangle_LeftOnly_1px` | FZMaterialPresetRoundtangle | CornerRadius={SR H_CornerRadius_Left_1px} | Global_Material.xaml:9 | 6 (6) | 9 | 59 | 1 |
| `A_Preset_FZMaterial_CarGrade_Gradient_Tier_1` | FZMaterialPresetRoundtangle | BasedOn={SR A_Preset_FZMaterial_Base_EliminatorCarGrade_Gradient} Gra… | Shared_Eliminator.xaml:8 | 6 (2) | 9 | 25 | 3 |
| `A_Preset_FZMaterial_CarGrade_Gradient_Tier_2` | FZMaterialPresetRoundtangle | BasedOn={SR A_Preset_FZMaterial_Base_EliminatorCarGrade_Gradient} Gra… | Shared_Eliminator.xaml:12 | 3 (1) | 9 | 22 | 3 |
| `A_Preset_FZMaterial_CarGrade_Gradient_Tier_3` | FZMaterialPresetRoundtangle | BasedOn={SR A_Preset_FZMaterial_Base_EliminatorCarGrade_Gradient} Gra… | Shared_Eliminator.xaml:16 | 3 (1) | 9 | 22 | 3 |
| `A_Preset_FZMaterial_CarGrade_Gradient_Tier_4` | FZMaterialPresetRoundtangle | BasedOn={SR A_Preset_FZMaterial_Base_EliminatorCarGrade_Gradient} Gra… | Shared_Eliminator.xaml:20 | 1 (1) | 9 | 20 | 3 |
| `A_FZMaterialPresetRoundtangle_GradientHorizonEdition` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} GradientColorA={SR A_C… | Global_Material.xaml:384 | 2 (2) | 9 | 17 | 0 |
| `H_GlassRoundtangle_Medium_2px` | FZMaterialPresetGlassRoundtangle | BlurAmount=Medium CornerRadius=2,2,2,2 | Global_Material.xaml:73 | 2 (2) | 8 | 41 | 0 |
| `A_FZMaterialPresetRoundtangle_FlatPanel_OuterTopOnly` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} CornerRadius={SR A_Cor… | Global_Material.xaml:286 | 10 (5) | 8 | 28 | 0 |
| `A_FZMaterialPresetRoundtangle_GradientHighlight` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} GradientColorA={SR A_C… | Global_Material.xaml:370 | 6 (5) | 8 | 26 | 2 |
| `A_FZMaterialPresetRoundtangle_Bucketlist_GamerPic` | FZMaterialPresetRoundtangle | CornerRadius=3 | Shared_Spatial.xaml:20 | 1 (1) | 8 | 15 | 4 |

`A_FZMaterialPreset_Glossy` (`Reflectivity="0.2" ReflectionTextureType="Sharp"`, `Global_Material.xaml:849-852`) is the `Preset` of every base text style `A_Style_FZTextBlock_HorizonA`..`F` (`Global_TextStyles.xaml:59-100`), which is why it reaches 246 files and 30 HUD files without a single direct HUD reference. Inline `BlurAmount` values in the stock XAML: `High` 35, `Low` 23, `Medium` 19.

## HUD-relevant knobs

### Global value keys that reach HUD files

Sorted by HUD files reached.

| Key | Type | Value | Defined at | HUD direct refs | HUD files reached | All files reached |
|---|---|---|---|---|---|---|
| `A_Double_FontSize_Minimum` | Double | 19.24 | Global_TextStyles.xaml:29 | 1 | 42 | 259 |
| `A_Double_LineAdjust_HorizonA` | Double | -0.125 | Global_TextStyles.xaml:15 | 1 | 40 | 238 |
| `H_Color_Primary_White` | Color | #FFffffff | Global_Colors.xaml:19 | 64 | 39 | 283 |
| `A_Color_HUDDropShadow` | Color | #3C000000 | Global_Theme_Default.xaml:7 | 3 | 36 | 60 |
| `A_DropShadowEffect_DefaultHud` | DropShadowEffect | Color={SR A_Color_HUDDropShadow} BlurRadius=0 ShadowDepth=2 | Global_Theme_Default.xaml:9 | 31 | 35 | 56 |
| `A_FZMaterialPreset_FlatPanel_Base` | FZMaterialPreset |  | Global_Material.xaml:216 | 11 | 35 | 277 |
| `A_FZMaterialPreset_Glossy` | FZMaterialPreset | Reflectivity=0.2 ReflectionTextureType=Sharp | Global_Material.xaml:849 | 0 | 30 | 246 |
| `A_Boolean_True` | Boolean | True | Global_Converters.xaml:477 | 139 | 23 | 171 |
| `H_Color_Primary_Black` | Color | #FF000000 | Global_Colors.xaml:32 | 21 | 23 | 263 |
| `H_Color_Glass_Purple_20pc` | Color | #33000000 | Global_Colors.xaml:55 | 14 | 23 | 247 |
| `A_Color_HUD_Text` | ColorAlias | {SR H_Color_Primary_White} → #FFffffff | Global_Colors.xaml:199 | 13 | 23 | 30 |
| `H_Color_Primary_Yellow` | Color | #FFfff200 | Global_Colors.xaml:11 | 33 | 21 | 196 |
| `A_SkewTransform_HUD_Italics_Angle` | Double | -8 | Shared_Hud.xaml:7 | 2 | 21 | 25 |
| `A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base` | FZMaterialPresetGlassRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} BlurAmount=Medium | Global_Material.xaml:218 | 5 | 20 | 243 |
| `A_Double_LineAdjust_HorizonC` | Double | -0.125 | Global_TextStyles.xaml:17 | 0 | 19 | 145 |
| `A_Color_ButtonBar_Background` | ColorAlias | {SR H_Color_Glass_Purple_20pc} → #33000000 | Global_Theme_Default.xaml:333 | 3 | 17 | 231 |
| `A_CornerRadius_Inner_All` | CornerRadius | 4 | Global_Material.xaml:236 | 0 | 17 | 80 |
| `A_Boolean_False` | Boolean | False | Global_Converters.xaml:476 | 46 | 16 | 168 |
| `A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} CornerRadius={SR A_Cor… | Global_Material.xaml:294 | 2 | 16 | 79 |
| `A_Color_DropShadow` | Color | #38000000 | Global_Colors.xaml:202 | 5 | 15 | 78 |
| `A_FZMaterialPreset_AlphaOnly` | FZMaterialPresetAlphaOnly |  | Global_Material.xaml:214 | 3 | 15 | 64 |
| `A_Double_LineAdjust_HorizonD` | Double | 0 | Global_TextStyles.xaml:18 | 0 | 15 | 101 |
| `A_CornerRadius_KeyboardButtonBarBackground_All` | CornerRadius | 4 | Global_Material.xaml:250 | 0 | 14 | 59 |
| `A_Double_Invert` | Double | -1 | Global_DefaultStyles.xaml:325 | 0 | 14 | 59 |
| `A_Double_One` | Double | 1 | Global_DefaultStyles.xaml:324 | 0 | 14 | 59 |
| `A_DropShadowEffect_HelpBar` | DropShadowEffect | Color={SR A_Color_DropShadow} BlurRadius=0 ShadowDepth=2 | Global_DefaultStyles.xaml:6 | 0 | 14 | 59 |
| `A_FZMaterialPresetGlassRoundtangle_GlassPanel_KeyboardButtonBackgrou… | FZMaterialPresetGlassRoundtangle | BasedOn={SR A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base} Corne… | Global_DefaultStyles.xaml:11 | 0 | 14 | 59 |
| `A_FZMaterialPresetRoundtangleStroke_FlatPanel_Medium_Inner_All` | FZMaterialPresetRoundtangleStroke | BasedOn={SR A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll} Thickne… | Global_Material.xaml:613 | 0 | 14 | 59 |
| `A_FZMaterialPresetRoundtangleStroke_FlatPanel_Thin_Inner_All` | FZMaterialPresetRoundtangleStroke | BasedOn={SR A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll} Thickne… | Global_Material.xaml:617 | 0 | 14 | 59 |
| `A_Thickness_KeyboardButtonBorder` | Thickness | 3 | Global_DefaultStyles.xaml:326 | 0 | 14 | 59 |
| `A_FZMaterialPresetAdditive` | FZMaterialPreset | AlphaMode=Additive | Global_Material.xaml:211 | 23 | 12 | 22 |
| `H_Color_Primary_Green` | Color | #FFcaff02 | Global_Colors.xaml:17 | 5 | 11 | 219 |
| `H_Color_Glass_Purple_40pc` | Color | #66000000 | Global_Colors.xaml:59 | 5 | 9 | 188 |
| `A_Double_LineAdjust_HorizonB` | Double | -0.125 | Global_TextStyles.xaml:16 | 0 | 9 | 72 |
| `A_Color_White` | Color | #FFFEFEFE | Global_Colors.xaml:67 | 12 | 7 | 47 |
| `H_Color_Primary_Pink` | Color | #FFff0088 | Global_Colors.xaml:9 | 8 | 7 | 98 |
| `A_Double_SceneHeight` | Double | 1080 | Global_Sizes.xaml:56 | 1 | 7 | 244 |
| `A_Double_SceneWidth` | Double | 1920 | Global_Sizes.xaml:55 | 1 | 7 | 244 |
| `H_CornerRadius_All_3px` | CornerRadius | 3,3,3,3 | Global_Sizes.xaml:17 | 1 | 7 | 70 |
| `A_Double_HUDMiniLeaderboard_RowHeight` | Double | 36 | Shared_Hud.xaml:11 | 28 | 6 | 7 |
| `A_Color_HUD_HighlightText` | ColorAlias | {SR H_Color_Primary_Yellow} → #FFfff200 | Global_Colors.xaml:299 | 22 | 6 | 10 |
| `A_Color_FlagRush_Flag0` | Color | #FFEA1F54 | Global_Theme_Default.xaml:614 | 6 | 6 | 6 |
| `A_Color_FlagRush_Flag1` | Color | #FF0091E2 | Global_Theme_Default.xaml:615 | 6 | 6 | 6 |
| `A_Color_FlagRush_Flag2` | Color | #FFEF7C26 | Global_Theme_Default.xaml:616 | 6 | 6 | 6 |
| `A_Color_FlagRush_Flag3` | Color | #FF36BBCC | Global_Theme_Default.xaml:617 | 6 | 6 | 6 |
| `A_Color_FlagRush_Flag4` | Color | #FFEA1F54 | Global_Theme_Default.xaml:618 | 6 | 6 | 6 |
| `A_String_01FormatString` | String | {0}{1} | Global_Converters.xaml:513 | 2 | 6 | 14 |
| `A_Color_EliminatorCarGrade_Tier1_GradientA` | Color | #FF12D833 | Global_Theme_Default.xaml:526 | 1 | 6 | 12 |
| `A_Color_EliminatorCarGrade_Tier2_GradientA` | Color | #FF33CFFF | Global_Theme_Default.xaml:530 | 1 | 6 | 12 |
| `A_Color_EliminatorCarGrade_Tier3_GradientA` | Color | #FFBB39FF | Global_Theme_Default.xaml:534 | 1 | 6 | 12 |
| `A_Color_EliminatorCarGrade_Tier4_GradientA` | Color | #FFFFD62C | Global_Theme_Default.xaml:538 | 1 | 6 | 12 |
| `A_CornerRadius_Outer_All` | CornerRadius | 8 | Global_Material.xaml:222 | 1 | 6 | 46 |
| `A_Visibility_ShowForHighContrastOnly` | Visibility | Collapsed | Global_Theme_Default.xaml:4 | 5 | 5 | 10 |
| `time_show_discovered` | KeyTime | 0:0:0.5 | Shared_Spatial.xaml:16 | 7 | 4 | 8 |
| `A_Color_HUD_ClearItemBackground` | Color | #33FFFFFF | Global_Theme_Default.xaml:622 | 4 | 4 | 5 |
| `H_Color_Primary_LightBlue` | Color | #FF38e9fc | Global_Colors.xaml:15 | 3 | 4 | 16 |
| `time_show_icon_speed_up` | KeyTime | 0:0:0.6 | Shared_Spatial.xaml:17 | 3 | 4 | 8 |
| `A_Color_DarkenedBar_Background` | Color | #33000000 | Global_Theme_Default.xaml:336 | 2 | 4 | 74 |
| `H_GlassRoundtangle_3px` | FZMaterialPresetGlassRoundtangle | BlurAmount=High CornerRadius=3,3,3,3 | Global_Material.xaml:93 | 2 | 4 | 32 |
| `A_Color_EliminatorCarGrade_Tier1_GradientB` | Color | #FF469C32 | Global_Theme_Default.xaml:528 | 0 | 4 | 10 |
| `A_Color_EliminatorCarGrade_Tier2_GradientB` | Color | #FF2C84E5 | Global_Theme_Default.xaml:532 | 0 | 4 | 10 |
| `A_Color_EliminatorCarGrade_Tier3_GradientB` | Color | #FF8900E6 | Global_Theme_Default.xaml:536 | 0 | 4 | 10 |
| `A_Color_EliminatorCarGrade_Tier4_GradientB` | Color | #FFFFAC25 | Global_Theme_Default.xaml:540 | 0 | 4 | 10 |
| `A_Color_LoadingSpinner_Default` | Color | #FFFFFFFF | Global_Colors.xaml:362 | 0 | 4 | 120 |
| `A_Double_SpatialIconDefault_Height` | Double | 159 | Shared_Spatial.xaml:25 | 0 | 4 | 8 |
| `A_Double_SpatialIconDefault_Width` | Double | 210 | Shared_Spatial.xaml:24 | 0 | 4 | 8 |
| `A_FZMaterialPresetRoundtangle_Bucketlist_GamerPic` | FZMaterialPresetRoundtangle | CornerRadius=3 | Shared_Spatial.xaml:20 | 0 | 4 | 8 |
| `A_Preset_FZMaterial_Base_EliminatorCarGrade_Gradient` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} GradientAngle=-90 | Shared_Eliminator.xaml:6 | 0 | 4 | 10 |
| `A_Size_Spatial_GamerPicSizeParams` | Size | 342,342 | Shared_Spatial.xaml:53 | 0 | 4 | 8 |
| `A_String_012FormatString` | String | {0}{1}{2} | Global_Converters.xaml:514 | 0 | 4 | 10 |
| `A_String_ColorblindModeSuffix` | String | .png | Global_Theme_Default.xaml:657 | 0 | 4 | 8 |
| `A_Color_HUD_Team_A_LocalPlayerBackground` | Color | #FFEA1F54 | Global_Theme_Default.xaml:636 | 13 | 3 | 3 |
| `A_Color_HUD_Team_B_LocalPlayerBackground` | Color | #FF0091E2 | Global_Theme_Default.xaml:640 | 13 | 3 | 3 |
| `A_Color_Transparent` | Color | #00000000 | Global_Colors.xaml:66 | 10 | 3 | 23 |
| `A_Double_MinorNotification_Height` | Double | 70 | Shared_Hud.xaml:761 | 7 | 3 | 3 |
| `A_Color_HUD_AlternateText` | Color | #FFFFF539 | Global_Colors.xaml:292 | 4 | 3 | 4 |
| `A_Color_HUD_Team_A_BurdenedKingBackground` | Color | #FF8C1332 | Global_Theme_Default.xaml:638 | 4 | 3 | 3 |
| `A_Color_HUD_Team_B_BurdenedKingBackground` | Color | #FF005788 | Global_Theme_Default.xaml:642 | 4 | 3 | 3 |
| `A_Double_MinorNotification_HeaderHeight` | Double | 34 | Shared_Hud.xaml:758 | 4 | 3 | 3 |
| `A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} CornerRadius={SR A_Cor… | Global_Material.xaml:254 | 4 | 3 | 33 |
| `A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px` | FZMaterialPresetRoundtangle | BasedOn={SR A_FZMaterialPreset_FlatPanel_Base} CornerRadius={SR H_Cor… | Global_Material.xaml:266 | 4 | 3 | 11 |
| `A_KeyTime_GlowFade` | OffsetKeyTime | KeyTime=0:0:0.06 Offset=0:0:0 | Shared_Hud.xaml:838 | 2 | 3 | 3 |
| `H_Color_Glass_Black_30pc` | Color | #4D000000 | Global_Colors.xaml:57 | 2 | 3 | 3 |
| `H_Roundtangle_Outer_1px` | FZMaterialPresetRoundtangle | CornerRadius={SR H_CornerRadius_All_1px} | Global_Material.xaml:3 | 2 | 3 | 154 |
| `H_Roundtangle_Outer_3px` | FZMaterialPresetRoundtangle | CornerRadius={SR H_CornerRadius_All_3px} | Global_Material.xaml:42 | 2 | 3 | 58 |
| `A_Double_HudInstruction_MaxWidth` | Double | 625 | Shared_Hud.xaml:164 | 1 | 3 | 5 |
| `H_GlassRoundtangle_2px` | FZMaterialPresetGlassRoundtangle | BlurAmount=High CornerRadius=2,2,2,2 | Global_Material.xaml:69 | 1 | 3 | 125 |
| `A_Color_PlayerLevel_Background_Tier1` | Color | #F2F2F2 | Global_Theme_Default.xaml:479 | 0 | 3 | 94 |
| `A_Color_PlayerLevel_Background_Tier10` | Color | #DD4236 | Global_Theme_Default.xaml:497 | 0 | 3 | 94 |
| `A_Color_PlayerLevel_Background_Tier11` | Color | #97A8BA | Global_Theme_Default.xaml:499 | 0 | 3 | 94 |

### `Shared_Hud.xaml` (the HUD's global dictionary, merge position 32)

| Key | Type | Value | Line | Direct refs (files) | HUD files reached |
|---|---|---|---|---|---|
| `A_SkewTransform_HUD_Italics_Angle` | Double | -8 | 7 | 2 (2) | 21 |
| `A_SkewTransform_HUD_Italics` | SkewTransform | AngleX={SR A_SkewTransform_HUD_Italics_Angle} | 8 | 49 (24) | 20 |
| `A_Double_HUDMiniLeaderboard_RowHeight` | Double | 36 | 11 | 28 (2) | 6 |
| `A_Double_HUDMiniLeaderboard_PlaceWidth` | Double | 40 | 12 | 10 (1) | 1 |
| `A_Style_FZMaterial_GlassHudItem` | Style | TargetType=local:FZMaterial | 14 | 4 (4) | 3 |
| `A_Style_FZMaterial_DarkGlassHudItem` | Style | TargetType=local:FZMaterial | 20 | 5 (2) | 2 |
| `A_Style_FZMaterial_HighlightHudItem` | Style | TargetType=local:FZMaterial BasedOn={SR A_Style_FZMaterial_FlatPanel_… | 26 | 1 (1) | 1 |
| `A_Style_FZTextBlock_HUDBase` | Style | TargetType={x:Type local:FZTextBlock} | 31 | 15 (9) | 19 |
| `A_Style_FZTextBlock_HudVeryLarge` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 39 | 1 (1) | 2 |
| `A_Style_FZTextBlock_HudLarge` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 42 | 2 (2) | 3 |
| `A_Style_FZTextBlock_HudMediumLarge` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 45 | 6 (5) | 6 |
| `A_Style_FZTextBlock_HudMedium` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 48 | 29 (11) | 13 |
| `A_Style_FastTextBlock_HudMedium` | Style | TargetType={x:Type local:FastTextBlock} | 52 | 3 (1) | 1 |
| `A_Style_FZTextBlock_HudVeryLarge_Tight` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 66 | 1 (1) | 1 |
| `A_Style_FZTextBlock_HudLarge_Tight` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 68 | 1 (1) | 1 |
| `A_Style_FZTextBlock_HudMediumLarge_Tight` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 70 | 3 (3) | 2 |
| `A_Style_FZTextBlock_HudMedium_Tight` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 72 | 4 (2) | 1 |
| `A_Double_HUDProgressItem_Width` | Double | 310 | 75 | 3 (2) | 2 |
| `A_Style_FZTextBlock_HUDProgressItem_Value` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 77 | 3 (3) | 3 |
| `A_AutoScrollSettings_HUDText` | AutoScrollSettings | ScrollSeparation=50 InitialPause=0:0:0.5 Speed=40 ScrollOrientation=H… | 84 | 3 (3) | 5 |
| `A_Style_FZTextBlock_HUDProgressItem_Label` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 90 | 3 (2) | 2 |
| `A_Style_ContentControl_AnimatedTagSlideFromLeft_HUD` | Style | TargetType=ContentControl | 97 | 10 (2) | 2 |
| `A_Style_Run_Instruction_HIGHLIGHT` | Style | TargetType={Type FZRun} | 140 | 1 (1) | 1 |
| `A_Style_Run_Instruction_ACTIVATE` | Style | TargetType={Type Control} | 145 | 1 (1) | 1 |
| `A_MappingConverter_Instruction` | MappingConverter |  | 159 | 0 (0) | 0 |
| `A_Double_HudInstruction_MaxWidth` | Double | 625 | 164 | 1 (1) | 3 |
| `A_Style_FZTextBlock_HudInstruction` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 166 | 2 (1) | 3 |
| `A_Style_FZMaterial_HudInstruction_InfoIcon` | Style | TargetType={x:Type local:FZMaterial} | 179 | 1 (1) | 3 |
| `A_Template_Control_HudInstruction` | ControlTemplate | TargetType=ContentControl | 195 | 5 (4) | 2 |
| `A_Style_FZMaterial_HudNetworkStatus_PoorNetworkIcon` | Style | TargetType={x:Type local:FZMaterial} | 209 | 1 (1) | 1 |
| `A_Style_FrameworkElement_WaitSpinnerPositioner` | Style | TargetType=FrameworkElement | 217 | 2 (2) | 0 |
| `A_GlobalStorageValue_NotificationPopupHeight` | BindingProxy |  | 231 | 3 (3) | 3 |
| `A_Storyboard_BlendValueNotificationPopupSpaceMaker` | UIStoryboard |  | 233 | 1 (1) | 1 |
| `A_Style_FrameworkElement_NotificationPopupSpaceMaker` | Style | TargetType=FrameworkElement | 245 | 3 (3) | 0 |
| `A_GlobalStorageValue_SubtitlesHeight` | BindingProxy |  | 257 | 3 (2) | 3 |
| `A_GlobalStorageValue_SubtitlesHeight_BlendValue` | BindingProxy |  | 258 | 3 (2) | 3 |
| `A_Storyboard_BlendValueSubtitlesSpaceMaker` | UIStoryboard |  | 260 | 1 (1) | 2 |
| `A_Style_FrameworkElement_SubtitlesSpaceMaker` | Style | TargetType=FrameworkElement | 272 | 12 (9) | 2 |
| `A_Style_FrameworkElement_SubtitlesSpaceMaker_WithMinHeight` | Style | TargetType=FrameworkElement BasedOn={SR A_Style_FrameworkElement_Subt… | 288 | 0 (0) | 0 |
| `H_TickBox_Box` | FZMaterialPresetRoundtangleStroke | Thickness=2 CornerRadius=3 | 299 | 1 (1) | 1 |
| `H_TickBox_Circle` | FZMaterialPresetRoundtangleStroke | Thickness=2 CornerRadius=10 | 303 | 1 (1) | 1 |
| `H_Converter_TickBoxPreset_CircleIfTrue` | MappingConverter | Default={SR H_TickBox_Box} | 307 | 1 (1) | 1 |
| `A_Style_Material_Tick` | Style | TargetType=local:FZMaterial | 312 | 2 (1) | 1 |
| `H_Template_TickBox` | DataTemplate |  | 326 | 1 (1) | 1 |
| `H_BG_Swoosh` | FZMaterialPresetRoundtangle | Softness=75 | 393 | 1 (1) | 1 |
| `A_Style_FZRun_Markup_HudChallenge_HIGHLIGHT` | Style | TargetType=local:FZRun | 396 | 1 (1) | 1 |
| `A_MappingConverter_HudChallenge` | MappingConverter |  | 402 | 2 (1) | 1 |
| `A_Style_FZTextBlock_HudChallengeText` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 406 | 1 (1) | 1 |
| `A_Style_FZTextBlock_HudChallengeObjectiveDescription` | Style | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… | 418 | 0 (0) | 0 |
| `H_AmbientAccolade_Complete` | UIStoryboard |  | 425 | 1 (1) | 1 |
| `A_Converter_Astra_TeamToAccoladeDividerColor` | MappingConverter |  | 506 | 1 (1) | 1 |
| `H_Style_AmbientAccoladeDividerMaterial` | Style | TargetType=FZMaterial | 512 | 1 (1) | 1 |
| `A_Converter_Astra_TeamToTitleBackground` | MappingConverter |  | 528 | 1 (1) | 1 |
| `H_Style_FZMaterial_ChallengeNotification_Background` | Style | TargetType={Type FZMaterial} | 534 | 1 (1) | 1 |
| `H_Converter_ChallengeCategoryToHUDAmbientAccoladeEdgeFadePreset` | MappingConverter | Default={Roundtangle CornerRadius=1, GradientColorA={SR H_Color_Trans… | 556 | 1 (1) | 1 |
| `H_Converter_ChallengeCategoryToHUDAmbientAccoladeMinHeight` | MappingConverter | Default=61 | 562 | 1 (1) | 1 |
| `H_Converter_TeamToReputationIconPath` | MappingConverter | Default= | 568 | 0 (0) | 0 |
| `H_Converter_CollapsedIfMissionOrAstraChallenge` | MappingConverter | Default={Static Visibility.Visible} | 574 | 1 (1) | 1 |
| `A_Converter_ChallengeTypeToTickColor` | MappingConverter | Default= | 579 | 1 (1) | 1 |
| `A_Converter_InputDeviceTypeToMargin` | MappingConverter | Default=0 | 583 | 1 (1) | 1 |
| `H_Template_AmbientAccolade` | DataTemplate |  | 587 | 0 (0) | 0 |
| `H_AmbientAccolade_Show` | UIStoryboard |  | 725 | 0 (0) | 0 |
| `H_AmbientAccolade_Hide` | UIStoryboard |  | 743 | 0 (0) | 0 |
| `A_Double_MinorNotification_HeightWithHeader` | Double | 108 | 757 | 1 (1) | 1 |
| `A_Double_MinorNotification_HeaderHeight` | Double | 34 | 758 | 4 (3) | 3 |
| `A_Double_MinorNotification_SubheaderHeight` | Double | 4 | 759 | 3 (2) | 2 |
| `A_Double_MinorNotification_HeaderWithSubheaderHeight` | Double | 38 | 760 | 2 (1) | 1 |
| `A_Double_MinorNotification_Height` | Double | 70 | 761 | 7 (3) | 3 |
| `A_Double_MinorNotification_CapWidth` | Double | 4 | 762 | 0 (0) | 0 |
| `A_Thickness_MinorNotification_ContentsMargin` | Thickness | 18,14 | 763 | 1 (1) | 1 |
| `A_Style_FZMaterial_MinorNotification_Glass` | Style | TargetType={x:Type local:FZMaterial} | 764 | 2 (2) | 2 |
| `A_Style_ControllerButtonControl_MinorNotification_ActivationButton` | Style | TargetType={x:Type local:ControllerButtonControl} BasedOn={SR A_Style… | 768 | 2 (1) | 1 |
| `A_Style_FZMaterial_ChallengeNotification_Glass` | Style | TargetType={Type FZMaterial} BasedOn={SR A_Style_FZMaterial_MinorNoti… | 776 | 0 (0) | 0 |
| `A_Converter_ChallengeCategoryToHUDGlassColor` | MappingConverter | Default=#1000 | 790 | 0 (0) | 0 |
| `H_Style_FZMaterial_Event_Hash_Background` | Style | TargetType=FZMaterial | 795 | 2 (2) | 2 |
| `A_KeyTime_GlowFade` | OffsetKeyTime | KeyTime=0:0:0.06 Offset=0:0:0 | 838 | 2 (1) | 3 |
| `H_Style_FZMaterial_Event_Zone_Glow` | Style | TargetType=FZMaterial | 842 | 2 (2) | 2 |
| `A_Style_FZMaterialPresetStencilHighlight_ARUI` | Style | TargetType=FZMaterial | 871 | 2 (2) | 0 |

### Keys defined inside HUD controls and HUD scenes

These are file-local: a loose copy of the control is enough to change them, and nothing else is affected. Full list (455 keys) in `data/global-knobs-hud-local.tsv`.

| HUD file | Local value keys |
|---|---|
| Controls/HUDRivalsEverywhereControl.xaml | 61 |
| Controls/HUDRewardRevealsControl.xaml | 46 |
| Controls/HUDAnnaControl.xaml | 44 |
| Controls/HUDMinorNotificationControl.xaml | 41 |
| Controls/HUDStuntPartyProgressControl.xaml | 36 |
| Controls/HUDSpeedometerControl.xaml | 32 |
| Controls/HUDRaceVersusControl.xaml | 23 |
| Scenes/Anthem/A_NotificationLayer.xaml | 18 |
| Controls/HUDStagedAmbientEventControl.xaml | 16 |
| Controls/HUDHideSeekCompassControl.xaml | 15 |
| Scenes/Anthem/A_Telemetry.xaml | 14 |
| Controls/HUDMiniLeaderboardControl.xaml | 13 |
| Controls/NotificationPopupControl.xaml | 13 |
| Controls/HUDSkillControl.xaml | 12 |
| Controls/HUDEliminatorProgressControl.xaml | 10 |
| Scenes/Anthem/AR_HideSeekPickupActivation.xaml | 9 |
| Controls/HUDChallengeControl.xaml | 7 |
| Controls/HUDProximityBlindspotControl.xaml | 7 |
| Controls/HUDRadioControl.xaml | 4 |
| Scenes/Anthem/AR_LootActivation.xaml | 4 |
| Controls/HUDHideSeekProgressControl.xaml | 3 |
| Controls/HUDMajorNotificationControl.xaml | 3 |
| Controls/HUDRaceProgressControl.xaml | 3 |
| Controls/HUDActivationControl.xaml | 2 |
| Controls/HUDAnnouncementControl.xaml | 2 |
| Controls/HUDConvertibleControl.xaml | 2 |
| Controls/HUDSkillSongControl.xaml | 2 |
| Scenes/Anthem/AR_Activation.xaml | 2 |
| Scenes/Anthem/AR_Checkpoint.xaml | 2 |
| Scenes/Anthem/AR_FlagRush.xaml | 2 |
| Controls/HUDDriveToEventControl.xaml | 1 |
| Controls/HUDEliminatorUpgradeChoiceControl.xaml | 1 |
| Controls/HUDRaceFinishCountdownControl.xaml | 1 |
| Controls/HUDSkillTokenControl.xaml | 1 |
| Controls/HUDTestDriveTimeLeftControl.xaml | 1 |
| Controls/HUDWarningToastControl.xaml | 1 |
| Scenes/Anthem/AR_RaceEncounterActivation.xaml | 1 |

**Controls/HUDAnnaControl.xaml**

| Line | Key | Type | Value | Refs in file |
|---|---|---|---|---|
| 19 | `A_Double_StatusContainer_Height` | Double | 37 | 2 |
| 20 | `A_Double_StatusContainer_Height_Cutout` | Double | 42 | 1 |
| 21 | `A_Double_StatusContainer_MaxWidth` | Double | 200 | 3 |
| 22 | `A_Double_Map_Width` | Double | 300 | 4 |
| 23 | `A_Double_Map_Height` | Double | 300 | 7 |
| 24 | `A_Double_HistoryItem_CapHeight` | Double | 17 | 3 |
| 26 | `PART_A_Double_HistoryItem_Height` | Double | 28 | 3 |
| 27 | `PART_A_Double_HistoryItem_Radius` | Double | 154 | 0 |
| 28 | `PART_A_Double_History_BottomOffset` | Double | 14 | 1 |
| 30 | `A_Double_QuickChatIconSize` | Double | 38 | 3 |
| 32 | `A_Color_HUDAnnaControl_NewDQCOption` | Color | #33FF0088 | 1 |
| 34 | `A_Color_HUDAnnaControl_SystemMessage_Gamertag` | Color | #FFFFFFFF | 1 |
| 36 | `A_Color_HUDAnnaControl_Locked` | Color | #FF828282 | 3 |
| 107 | `A_Color_Minimap_Background` | Color | #26FFFFFF | 2 |
| 108 | `A_Color_Minimap_Glow` | Color | #FFFFFFFF | 3 |
| 109 | `A_Color_Minimap_Glow_FadeOut` | Color | #80FFFFFF | 1 |
| 110 | `A_Color_Communication_SelectedText` | ColorAlias | Color={SR H_Color_Primary_Black} | 1 |
| 111 | `A_Color_Communication_SelectedDynamicText` | ColorAlias | Color={SR H_Color_Primary_White} | 1 |
| 112 | `A_Color_Status_Text` | Color | #E6FFFFFF | 3 |
| 113 | `A_Color_Status_Text_Faded` | Color | #80A6A8AB | 6 |
| 114 | `A_Color_Destination_Text` | Color | #F7FFFFFF | 1 |
| 116 | `A_Duration_Destination_FadeIn` | Duration | 0:0:1.0 | 4 |
| 117 | `A_Duration_Destination_FadeOut` | Duration | 0:0:1.0 | 4 |
| 118 | `A_Duration_MiniMap_GlowReveal` | Duration | 0:0:0.75 | 2 |
| 119 | `A_Duration_MiniMap_GlowHide` | Duration | 0:0:1.0 | 2 |
| 120 | `A_Duration_Options_FadeIn` | Duration | 0:0:0.5 | 2 |
| 121 | `A_Duration_Options_Selected` | Duration | 0:0:0.25 | 3 |
| 122 | `A_Duration_ChatNotification_AppearAndBlink` | Duration | 0:0:5 | 1 |
| 352 | `A_KeyTime_ReginEntered_Start` | KeyTime | 0:0:0 | 2 |
| 353 | `A_KeyTime_RegionEntered_FadeIn` | OffsetKeyTime | KeyTime={SR A_KeyTime_ReginEntered_Start} Offset=0:0:0.200 | 2 |
| 356 | `A_KeyTime_RegionEntered_Hold` | OffsetKeyTime | KeyTime={SR A_KeyTime_RegionEntered_FadeIn} Offset=0:0:2.5 | 2 |
| 359 | `A_KeyTime_RegionEntered_FadeOut` | OffsetKeyTime | KeyTime={SR A_KeyTime_RegionEntered_Hold} Offset=0:0:0.200 | 2 |
| 653 | `A_DropShadowEffect_StatusHud` | DropShadowEffect | Color={SR A_Color_DropShadow} BlurRadius=0 ShadowDepth=2.0 | 1 |
| 1415 | `A_Double_MiniMap_MinSpeed` | Double | 2.0 | 2 |
| 1416 | `A_Double_MiniMap_MaxSpeed` | Double | 50.0 | 2 |
| 1417 | `A_Double_MiniMap_MinDistance` | Double | 500.0 | 2 |
| 1418 | `A_Double_MiniMap_MaxDistance` | Double | 700.0 | 2 |
| 1419 | `A_Double_MiniMap_MinFOV` | Double | 55.0 | 2 |
| 1420 | `A_Double_MiniMap_MaxFOV` | Double | 55.0 | 2 |
| 1421 | `A_Double_MiniMap_MinElevation` | Double | 60.0 | 2 |
| 1422 | `A_Double_MiniMap_MaxElevation` | Double | 60.0 | 2 |
| 1423 | `A_Double_MiniMap_PositionInViewportY` | Double | -0.3 | 2 |
| 1424 | `A_Double_MiniMap_PositionInViewportX` | Double | 0.0 | 2 |
| 1425 | `A_Double_MiniMap_MaxiumProjectionSize` | Double | 2400 | 2 |

**Controls/HUDSpeedometerControl.xaml**

| Line | Key | Type | Value | Refs in file |
|---|---|---|---|---|
| 16 | `A_Double_Speedo_Analog_Width` | Double | 288 | 2 |
| 17 | `A_Double_Speedo_Analog_Height` | Double | 288 | 2 |
| 18 | `A_Double_Speedo_Digital_Width` | Double | 302 | 3 |
| 19 | `A_Double_Speedo_Digital_Height` | Double | 24 | 1 |
| 20 | `A_Double_Speedo_Electric_Width` | Double | 345 | 4 |
| 21 | `A_Double_Speedo_Electric_Height` | Double | 320 | 2 |
| 23 | `A_Double_Speed_Analog_Height` | Double | 93 | 1 |
| 24 | `A_Double_Speed_Analog_Width` | Double | 60 | 1 |
| 25 | `A_Thickness_Speed_Analog_Margin` | Thickness | -4,0,0,0 | 1 |
| 27 | `A_Margin_Speedo_Analog_Assists_Spacing` | Margin | 0,-5.5 | 0 |
| 29 | `A_Double_Speed_Digital_Height` | Double | 106 | 1 |
| 30 | `A_Double_Speed_Digital_Width` | Double | 70 | 1 |
| 31 | `A_Thickness_Speed_Digital_Margin` | Thickness | -10,0,0,0 | 1 |
| 33 | `A_Double_Speed_Electric_Height` | Double | 93 | 1 |
| 34 | `A_Double_Speed_Electric_Width` | Double | 60 | 1 |
| 35 | `A_Thickness_Speed_Electric_Margin` | Thickness | -9.5,0,0,0 | 1 |
| 37 | `A_Color_Faded_HUDInfo_Analog` | Color | #80FFFFFF | 1 |
| 38 | `A_Color_Faded_HUDInfo_Digital` | Color | #4DFFFFFF | 2 |
| 39 | `A_Color_HUDInfo` | Color | #FFFFFFFF | 16 |
| 40 | `A_Color_Faded_HUDSpeedDigit_Analog` | Color | #29FFFFFF | 2 |
| 41 | `A_Color_Faded_HUDSpeedDigit_Digital` | Color | #4DFFFFFF | 1 |
| 42 | `A_Color_HUDSpeedDigit_Digital` | Color | #CCFFFFFF | 1 |
| 44 | `A_Color_GaugeNumber` | Color | #66FFFFFF | 2 |
| 45 | `A_Color_GaugeNumber_Lit` | Color | #66FFFFFF | 1 |
| 46 | `A_Color_GaugeNumber_Redline` | Color | #FFFF0088 | 1 |
| 47 | `A_Color_GaugeNumber_LitRedline` | Color | #CDFF0088 | 1 |
| 1213 | `A_Double_Digital_SpeedUnitsAndAssists_SkewAngle` | Double | -11 | 2 |
| 1689 | `A_Double_Electric_RegenPowerBarWidth` | Double | 204 | 2 |
| 1690 | `A_Double_ElectricDigital_RegenPowerBarWidth` | Double | 215 | 6 |
| 1691 | `A_Double_ElectricDigitalMultiGear_RegenPowerBarWidth` | Double | 234 | 5 |
| 1692 | `A_Thickness_RegenPowerBarDigitalMargins` | Thickness | 24,0,6,7 | 2 |
| 1693 | `A_Thickness_RegenPowerBarDigitalMargins_MultiGear` | Thickness | 24,0,-13,7 | 5 |

**Controls/HUDMiniLeaderboardControl.xaml**

| Line | Key | Type | Value | Refs in file |
|---|---|---|---|---|
| 17 | `A_Thickness_TemplateSelectionTitleMargin` | Thickness | 0,0,0,8 | 10 |
| 18 | `A_Thickness_LeaderboardItemMargin` | Thickness | 0,0,0,4 | 14 |
| 22 | `A_Double_MiniLeaderboard_IconSize` | Double | 36 | 12 |
| 23 | `A_Double_MiniLeaderboard_RowWidth` | Double | 350 | 1 |
| 24 | `A_Double_MiniLeaderboard_ConvoyRowWidth` | Double | 350 | 0 |
| 25 | `A_Double_MiniLeaderboard_Score_RowWidth` | Double | 388 | 1 |
| 26 | `A_Double_MiniLeaderboard_Time_RowWidth` | Double | 400 | 1 |
| 28 | `A_Double_MiniLeaderboard_ScoreWidth` | Double | 68 | 2 |
| 29 | `A_Double_MiniLeaderboard_TimeWidth` | Double | 70 | 2 |
| 30 | `A_Double_MiniLeaderboard_SplitTimeWidth` | Double | 116 | 2 |
| 31 | `A_Double_MiniLeaderboard_TextWidth` | Double | 272 | 4 |
| 32 | `A_Double_MiniLeaderboard_TextWidth_WithScore` | Double | 240 | 6 |
| 33 | `A_Double_MiniLeaderboard_TextWidth_WithTime` | Double | 224 | 3 |

**Controls/HUDProximityBlindspotControl.xaml**

| Line | Key | Type | Value | Refs in file |
|---|---|---|---|---|
| 13 | `A_Color_Radar_Background_Light` | Color | #4DFFFFFF | 1 |
| 14 | `A_Color_Radar_Background_Dark` | Color | #4D000000 | 1 |
| 15 | `A_Color_Radar_Markings_Light` | Color | #33000000 | 1 |
| 16 | `A_Color_Radar_Markings_Dark` | Color | #33FFFFFF | 1 |
| 17 | `A_Radar_Size` | Double | 186 | 8 |
| 18 | `A_Radar_CornerRadius` | CornerRadius | 93 | 0 |
| 19 | `A_Radar_Thickness` | Thickness | 2 | 0 |

**Controls/NotificationPopupControl.xaml**

| Line | Key | Type | Value | Refs in file |
|---|---|---|---|---|
| 14 | `A_Double_NotificationPopup_MinHeight` | Double | 96 | 1 |
| 15 | `A_Double_NotificationPopup_MinWidth` | Double | 380 | 1 |
| 16 | `A_Double_NotificationPopup_ContentMinHeight` | Double | 74 | 1 |
| 17 | `A_Double_NotificationPopup_MaxWidth` | Double | 760 | 1 |
| 18 | `A_Double_NotificationPopup_MaxWidthWithSideIcon` | Double | 856 | 1 |
| 20 | `A_Double_NotificationPopup_Unsupported_AutoDrive_Msg_MaxWidth` | Double | 600 | 2 |
| 22 | `A_Size_Notification_GamerPicSizeParams` | Size | 208,208 | 1 |
| 46 | `A_Double_LoadingSpinner_DotRadius_Dynamic` | Double | 0.3 | 0 |
| 47 | `A_Double_LoadingSpinner_OrbitRadius_Dynamic` | Double | 0.7 | 0 |
| 109 | `A_Double_NotificationPopup_TitleTextSize_Default` | Double | 16 | 1 |
| 110 | `A_Double_NotificationPopup_TitleTextSize_Large` | Double | 16 | 5 |
| 590 | `A_KeyTime_NotificationShowAnimation` | KeyTime | 0:0:0.45 | 1 |
| 591 | `A_KeyTime_NotificationHideAnimation` | KeyTime | 0:0:0.20 | 2 |

**Scenes/Anthem/A_Telemetry.xaml**

| Line | Key | Type | Value | Refs in file |
|---|---|---|---|---|
| 20 | `A_Size_Panel` | Double | 310 | 4 |
| 21 | `A_Size_Panel_Big` | Double | 330 | 2 |
| 22 | `A_Size_Panel_Large` | Double | 460 | 4 |
| 23 | `ColdTireColor` | Color | #FF91C9E8 | 24 |
| 24 | `TransparentColdTireColor` | Color | #0091C9E8 | 12 |
| 25 | `TransparentYellowTireColor` | Color | #00C0970C | 12 |
| 26 | `YellowTireColor` | Color | #FFC0970C | 24 |
| 27 | `RedTireColor` | Color | #FFC00C0C | 12 |
| 28 | `A_Color_GreenDamage` | Color | Transparent | 1 |
| 29 | `A_Color_YellowDamage` | Color | #FFC0970C | 1 |
| 30 | `A_Color_OrangeDamage` | Color | #FFC0550C | 1 |
| 31 | `A_Color_RedDamage` | Color | #FFC00C0C | 1 |
| 1259 | `A_Double_FrictionAlpha` | Double | 1 | 5 |
| 1393 | `A_GridLength_SpinnerWidth` | GridLength | 306 | 0 |

**Controls/HUDSkillControl.xaml**

| Line | Key | Type | Value | Refs in file |
|---|---|---|---|---|
| 130 | `A_Double_ChainMultiplierNum_ScalePulse` | Double | 1.4 | 2 |
| 132 | `A_Double_Opacity_ChainMultiplierGlow` | Double | 1 | 1 |
| 133 | `A_Double_Opacity_SkillPanelGlow` | Double | 1 | 4 |
| 134 | `A_Double_Opacity_FinalScoreGlow` | Double | 1.0 | 1 |
| 145 | `A_KeyTime_BankFlash_Duration` | KeyTime | 0:0:1.1 | 6 |
| 146 | `A_Duration_FallDuration` | Duration | 0:0:0.8 | 2 |
| 147 | `A_Double_BankFlash_Scale` | Double | 8 | 4 |
| 148 | `A_Double_CancelFallDistance` | Double | 150 | 2 |
| 149 | `A_Double_SkillsPanel_NegativeYOffset` | Double | -64 | 4 |
| 150 | `A_Double_SkillsPanel_PositiveYOffset` | Double | 64 | 18 |
| 152 | `PART_A_Duration_SkillNew` | Duration | 0:0:2.9 | 0 |
| 153 | `PART_A_Duration_Counting` | Duration | 0:0:1.0 | 0 |

### Styles that reach HUD files

| Style | Defined at | HUD direct refs | HUD files reached | All files reached |
|---|---|---|---|---|
| `A_Style_FZTextBlock_HorizonA` | Global_TextStyles.xaml:59 | 16 | 28 | 225 |
| `A_Style_FZTextBlock_HorizonC` | Global_TextStyles.xaml:73 | 7 | 19 | 145 |
| `A_Style_FZMaterial_FlatPanel_Base` | Global_Material.xaml:410 | 0 | 19 | 252 |
| `A_Style_FZTextBlock_HUDBase` | Shared_Hud.xaml:31 | 12 | 19 | 25 |
| `A_Style_ControllerButton_Background` | Global_DefaultStyles.xaml:19 | 2 | 16 | 230 |
| `A_Style_FZTextBlock_HorizonD` | Global_TextStyles.xaml:80 | 1 | 15 | 101 |
| `A_Style_ControllerButtonControl_Standalone` | Global_DefaultStyles.xaml:512 | 6 | 14 | 52 |
| `A_Style_ControllerButtonControl_Default` | Global_DefaultStyles.xaml:463 | 1 | 14 | 59 |
| `A_Style_ControllerButtonControl_ControllerInputIcon` | Global_DefaultStyles.xaml:131 | 0 | 14 | 59 |
| `A_Style_FZTextBlock_ButtonBarDescription` | Global_DefaultStyles.xaml:171 | 0 | 14 | 59 |
| `A_Style_ControllerButtonControl_KeyboardInputIcon` | Global_DefaultStyles.xaml:157 | 0 | 14 | 59 |
| `A_Style_FZMaterial_KeyboardButtonBorder` | Global_DefaultStyles.xaml:327 | 0 | 14 | 59 |
| `A_Style_FZTextBlock_HudMedium` | Shared_Hud.xaml:48 | 27 | 13 | 17 |
| `A_Style_FZTextBlock_HorizonB` | Global_TextStyles.xaml:66 | 12 | 9 | 72 |
| `A_Style_ControllerButtonControl_ActivationButton` | Global_DefaultStyles.xaml:525 | 9 | 9 | 14 |
| `A_Style_ContentControl_AnimatedTagSlideFromTop` | Global_Controls.xaml:1180 | 15 | 7 | 9 |
| `A_Style_ScreenSize` | Global_Sizes.xaml:60 | 0 | 7 | 244 |
| `A_Style_FZTextBlock_HudMediumLarge` | Shared_Hud.xaml:45 | 5 | 6 | 8 |
| `A_Style_ContentControl_AnimatedTagSlideFromBottom` | Global_Controls.xaml:1139 | 5 | 5 | 7 |
| `A_Style_ProgressBar_WaitSpinner` | Global_Controls.xaml:416 | 3 | 4 | 120 |
| `A_Style_FZMaterial_GlassPanel_NonInteractive` | Global_Material.xaml:535 | 5 | 4 | 37 |
| `A_FZMaterial_SpatialIcon` | Shared_Spatial.xaml:27 | 0 | 4 | 8 |
| `A_FZMaterial_TrackSpecificSpatialIcon` | Shared_Spatial.xaml:40 | 0 | 4 | 8 |
| `A_PageStyle_AR_Activation` | App.xaml:94 | 4 | 4 | 4 |
| `A_Style_ContentControl_SpatialIcon` | Shared_Spatial.xaml:483 | 0 | 4 | 8 |
| `A_Style_Page_Generic` | App.xaml:84 | 3 | 3 | 245 |
| `A_Style_FrameworkElement_LayoutRoot` | Global_Sizes.xaml:65 | 3 | 3 | 237 |
| `H_Style_Control_CreditsIcon` | Global_Controls.xaml:1971 | 3 | 3 | 117 |
| `A_Style_Control_PlayerLevel_Base` | Shared_PlayerLevel.xaml:147 | 0 | 3 | 93 |
| `A_Style_FZTextBlock_HorizonF` | Global_TextStyles.xaml:94 | 1 | 3 | 20 |
| `A_Style_FZTextBlock_PlayerLevelText_Base` | Shared_PlayerLevel.xaml:20 | 1 | 3 | 93 |
| `A_Style_FZMaterial_GlassHudItem` | Shared_Hud.xaml:14 | 3 | 3 | 4 |
| `H_Style_Control_CurrencyIcon` | Global_Controls.xaml:1954 | 0 | 3 | 126 |
| `A_Style_ContentControl_SpatialIcon_ForAR` | Shared_Spatial.xaml:491 | 3 | 3 | 3 |
| `A_Style_FZTextBlock_HUDProgressItem_Value` | Shared_Hud.xaml:77 | 3 | 3 | 3 |
| `A_Style_FZRun_StartingGrid_KING` | Shared_RaceStandings.xaml:33 | 0 | 3 | 8 |
| `A_Style_FZTextBlock_HudInstruction` | Shared_Hud.xaml:166 | 2 | 3 | 5 |
| `A_Style_FZTextBlock_HudLarge` | Shared_Hud.xaml:42 | 2 | 3 | 3 |
| `A_Style_Control_PlayerLevel_Tier1` | Shared_PlayerLevel.xaml:161 | 0 | 3 | 93 |
| `A_Style_Control_PlayerLevel_Tier10` | Shared_PlayerLevel.xaml:205 | 0 | 3 | 93 |

## Global styles by reference count

### `A_Style_*` (top 100 of 957, by direct references)

| Style | TargetType / BasedOn | Defined at | Direct refs | Files | of which BasedOn | Reach files | HUD files |
|---|---|---|---|---|---|---|---|
| `A_Style_Page_Generic` | {x:Type Page} | App.xaml:84 | 245 | 245 | 2 | 245 | 3 |
| `A_Style_ButtonBar` | ContentControl | Shared_Bars.xaml:720 | 207 | 204 | 0 | 204 | 1 |
| `A_Style_FrameworkElement_LayoutRoot` | {x:Type FrameworkElement} BasedOn={SR A_Style_ScreenSize} | Global_Sizes.xaml:65 | 163 | 141 | 11 | 237 | 3 |
| `A_Style_FZTextBlock_HorizonA` | local:FZTextBlock | Global_TextStyles.xaml:59 | 159 | 86 | 108 | 225 | 28 |
| `A_Style_FrameworkElement_DefaultTransition_0` | {x:Type FrameworkElement} BasedOn={SR A_Style_FrameworkElement_Defaul… | Global_Transitions.xaml:432 | 158 | 124 | 3 | 124 | 0 |
| `A_Style_ContentControl_DefaultButtonBar` | ContentControl | Global_Controls.xaml:205 | 104 | 104 | 4 | 104 | 0 |
| `A_Style_ContentControl_ScreenTitleBlock` | ContentControl BasedOn={SR H_Style_TemplatedWrapper_ScreenTitle} | Global_Controls.xaml:193 | 89 | 89 | 7 | 93 | 0 |
| `A_Style_Control_ScreenBackground` | {Type Control} | Global_Controls.xaml:11 | 86 | 85 | 0 | 85 | 0 |
| `A_Style_ControllerButtonPanel_Default` | local:ControllerButtonPanel | Global_DefaultStyles.xaml:541 | 83 | 80 | 1 | 80 | 1 |
| `A_Style_FZTextBlock_HorizonB` | local:FZTextBlock | Global_TextStyles.xaml:66 | 75 | 49 | 57 | 72 | 9 |
| `A_Style_PlayerBarControl` | {x:Type local:PlayerBarControl} BasedOn={SR A_Style_FrameworkElement_… | Shared_Bars.xaml:696 | 58 | 58 | 2 | 70 | 0 |
| `A_Style_Border_ScenePadding` | Border BasedOn={SR A_Style_FrameworkElement_LayoutRoot} | Global_Sizes.xaml:93 | 54 | 54 | 0 | 54 | 0 |
| `A_Style_FZMaterial_Popup_Background` | local:FZMaterial | Global_Material.xaml:1040 | 50 | 50 | 0 | 50 | 1 |
| `A_Style_FrameworkElement_DefaultTransition` | {x:Type FrameworkElement} | Global_Transitions.xaml:17 | 44 | 24 | 9 | 170 | 0 |
| `A_Style_FZTextBlock_OptionText` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_OptionText_Base} | Global_Controls.xaml:571 | 44 | 31 | 20 | 55 | 0 |
| `A_Style_FZMaterial_FlatPanel_Tile` | {Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_FlatPanel_Base} | Global_Material.xaml:494 | 43 | 27 | 17 | 123 | 0 |
| `A_Style_Border_ScenePadding_Opus` | Border BasedOn={SR A_Style_FrameworkElement_LayoutRoot} | Global_Sizes.xaml:105 | 42 | 40 | 3 | 40 | 0 |
| `A_Style_FZButton_Tiled_TextMenu` | FZButton BasedOn={SR H_Style_MultiLineTextTile} | Shared_TiledMenus.xaml:1280 | 41 | 6 | 3 | 6 | 0 |
| `A_Style_FZMaterial_TombolaBackgroundSpoke` | {x:Type local:FZMaterial} | Shared_Tombola.xaml:148 | 40 | 2 | 0 | 2 | 0 |
| `A_Style_ProgressBar_WaitSpinner` | {Type ProgressBar} | Global_Controls.xaml:416 | 39 | 31 | 10 | 120 | 4 |
| `A_Style_ContentControl_PopupTitleBlock` | ContentControl | Shared_Popups.xaml:69 | 36 | 36 | 1 | 36 | 0 |
| `A_Style_ControllerButtonControl_Standalone` | {x:Type local:ControllerButtonControl} BasedOn={SR A_Style_Controller… | Global_DefaultStyles.xaml:512 | 34 | 19 | 8 | 52 | 14 |
| `A_Style_ContentControl_PopupContentBlock` | ContentControl | Shared_Popups.xaml:106 | 34 | 33 | 8 | 34 | 0 |
| `A_Style_FrameworkElement_DefaultTransition_1` | {x:Type FrameworkElement} BasedOn={SR A_Style_FrameworkElement_Defaul… | Global_Transitions.xaml:444 | 34 | 25 | 0 | 25 | 0 |
| `A_Style_FZTextBlock_DriverListHeading` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_HorizonA} | Shared_DriverList.xaml:51 | 33 | 8 | 2 | 13 | 0 |
| `A_Style_FZTextBlock_HorizonC` | local:FZTextBlock | Global_TextStyles.xaml:73 | 32 | 24 | 25 | 145 | 19 |
| `A_Style_FrameworkElement_FadeOnlyTransition_0` | {x:Type FrameworkElement} BasedOn={SR A_Style_FrameworkElement_FadeOn… | Global_Transitions.xaml:436 | 32 | 27 | 6 | 60 | 2 |
| `A_Style_SpinnerControl_Default_InItemsList` | local:SpinnerControl BasedOn={SR A_Style_SpinnerControl_Default} | Shared_Spinners.xaml:301 | 32 | 8 | 4 | 8 | 0 |
| `A_Style_ControllerButtonControl_Default` | {x:Type local:ControllerButtonControl} | Global_DefaultStyles.xaml:463 | 30 | 15 | 28 | 59 | 14 |
| `A_Style_FZMaterial_FlatPanel_Base` | {Type local:FZMaterial} | Global_Material.xaml:410 | 29 | 8 | 27 | 252 | 19 |
| `A_Style_FZTextBlock_HudMedium` | {x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock_HUDBase} | Shared_Hud.xaml:48 | 29 | 11 | 12 | 17 | 13 |
| `A_Style_ScrollBar_Default` | {Type ScrollBar} BasedOn={SR H_Style_ScrollBar} | Global_Controls.xaml:1310 | 28 | 26 | 1 | 87 | 0 |
| `A_Style_ListBox_TextMenu_Default` | {Type local:CommonListBox} BasedOn={SR A_Style_ListBox_TextMenu} | Shared_TextMenus.xaml:981 | 25 | 23 | 1 | 23 | 0 |
| `A_Style_FZTextBlock_PopupText` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_Body_Tight} | Shared_Popups.xaml:4 | 24 | 21 | 9 | 21 | 0 |
| `A_Style_ContentControl_ControllerLabel_Left` | ContentControl BasedOn={SR A_Style_ContentControl_ControllerLabel} | Global_Controls.xaml:676 | 23 | 1 | 0 | 4 | 0 |
| `A_Style_ScreenReader_EventFlyer_Details` | None BasedOn={SR A_Style_ManualPassThrough_Visible_And_AncestorListBo… | Shared_EventBlueprints.xaml:67 | 21 | 2 | 0 | 5 | 0 |
| `A_Style_ListBoxItem_TextMenu_Gaps` | {Type ListBoxItem} BasedOn={SR A_Style_ListBoxItem_TextMenu} | Shared_TextMenus.xaml:992 | 20 | 19 | 11 | 26 | 0 |
| `A_Style_ControllerButtonControl_Tooltip` | {x:Type local:ControllerButtonControl} BasedOn={SR A_Style_Controller… | Shared_CreationScreens.xaml:525 | 20 | 1 | 0 | 1 | 0 |
| `A_Style_FrameworkElement_ScreenTilt` | FrameworkElement | Global_Transforms.xaml:6 | 19 | 19 | 0 | 19 | 0 |
| `A_Style_ListBoxItem_TextMenu_NotFocusable` | ListBoxItem BasedOn={SR A_Style_ListBoxItem_TextMenu} | Shared_TextMenus.xaml:961 | 19 | 11 | 9 | 11 | 0 |
| `A_Style_ContentControl_Header_Custom` | ContentControl | Global_Controls.xaml:119 | 18 | 16 | 3 | 41 | 0 |
| `A_Style_ListBoxItem_TextMenu_Default` | {Type ListBoxItem} BasedOn={SR A_Style_ListBoxItem_TextMenu} | Shared_TextMenus.xaml:947 | 18 | 18 | 13 | 32 | 0 |
| `A_Style_FZTextBlock_DescriptionBlockBody` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_Body} | Shared_OptionsScreens.xaml:25 | 18 | 12 | 12 | 16 | 0 |
| `A_Style_ContentControl_TileSelectionStroke` | {x:Type StrokeHighlightControl} BasedOn={SR H_Style_StrokeHighlight_A… | Shared_TiledMenus.xaml:831 | 18 | 12 | 0 | 13 | 0 |
| `A_Style_FZMaterial_GlassPanel_NonInteractive` | {Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_FlatPanel_Base} | Global_Material.xaml:535 | 17 | 10 | 11 | 37 | 4 |
| `A_Style_ContentControl_Header` | ContentControl | Global_Controls.xaml:146 | 17 | 15 | 5 | 30 | 0 |
| `A_Style_FZTextBlock_TileTitle` | {x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock_Title} | Shared_TiledMenus.xaml:199 | 17 | 9 | 8 | 10 | 0 |
| `A_Style_ContentControl_AnimatedTagSlideFromTop` | ContentControl | Global_Controls.xaml:1180 | 17 | 9 | 1 | 9 | 7 |
| `A_Style_FrameworkElement_DefaultTransition_2` | {x:Type FrameworkElement} BasedOn={SR A_Style_FrameworkElement_Defaul… | Global_Transitions.xaml:449 | 16 | 13 | 0 | 13 | 0 |
| `A_Style_FZMaterial_TextMenuEmptyItem` | {Type local:FZMaterial} | Shared_TextMenus.xaml:364 | 15 | 3 | 2 | 42 | 0 |
| `A_Style_FZTextBlock_Title` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_HorizonA} | Global_TextStyles.xaml:127 | 15 | 11 | 14 | 28 | 0 |
| `A_Style_FZTextBlock_HUDBase` | {x:Type local:FZTextBlock} | Shared_Hud.xaml:31 | 15 | 9 | 13 | 25 | 19 |
| `A_Style_FZTextBlock_HorizonD` | local:FZTextBlock | Global_TextStyles.xaml:80 | 14 | 12 | 13 | 101 | 15 |
| `A_Style_ControllerButtonControl_ActivationButton` | local:ControllerButtonControl BasedOn={SR A_Style_ControllerButtonCon… | Global_DefaultStyles.xaml:525 | 14 | 11 | 2 | 14 | 9 |
| `A_Style_Track_OptionsSlider` | FrameworkElement | Shared_OptionsScreens.xaml:687 | 14 | 3 | 0 | 6 | 0 |
| `A_Style_ListBox_TextMenu` | {Type local:CommonListBox} | Shared_TextMenus.xaml:233 | 13 | 11 | 9 | 40 | 0 |
| `A_Style_FrameworkElement_TiledMenuTransition_0` | {x:Type FrameworkElement} BasedOn={SR A_Style_FrameworkElement_TiledM… | Global_Transitions.xaml:458 | 13 | 12 | 0 | 12 | 0 |
| `A_Style_Control_CampaignFlyer` | Control | Shared_EventBlueprints.xaml:2232 | 13 | 11 | 0 | 11 | 0 |
| `A_Style_FZTextBlock_CarSelectCarouseItem_StatusText` | local:FZTextBlock | Shared_CarSelect.xaml:231 | 13 | 4 | 5 | 11 | 0 |
| `A_Style_FZMaterial_CarSelectCarouselItem_StatusIcon` | local:FZMaterial | Shared_CarSelect.xaml:217 | 13 | 2 | 1 | 7 | 0 |
| `A_Style_FZMaterial_FlyerBackgroundImage` | local:FZMaterial BasedOn={SR A_Style_FZMaterial_FlatPanel_Tile} | Shared_EventBlueprints.xaml:366 | 13 | 2 | 3 | 5 | 0 |
| `A_Style_FZTextBlock_StatLabel` | {x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock_HorizonB} | Shared_GarageMenus.xaml:290 | 13 | 3 | 2 | 3 | 0 |
| `A_Style_Control_PlayerLevel_Base` | Control | Shared_PlayerLevel.xaml:147 | 12 | 1 | 12 | 93 | 3 |
| `A_Style_FZTextBlock_LeaderboardRow` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_HorizonB} | Shared_DriverList.xaml:59 | 12 | 8 | 5 | 16 | 0 |
| `A_Style_Control_NavigationArrows` | {x:Type local:NavigationArrows} | Shared_Carousel.xaml:549 | 12 | 11 | 1 | 14 | 0 |
| `A_Style_FrameworkElement_SubtitlesSpaceMaker` | FrameworkElement | Shared_Hud.xaml:272 | 12 | 9 | 1 | 9 | 2 |
| `A_Style_Control_PlayerLevel_CarLabel_Base` | Control | Shared_CarLabel.xaml:90 | 12 | 1 | 12 | 3 | 2 |
| `A_Style_FZTextBlock_InfoLabel` | FZTextBlock BasedOn={SR A_Style_FZTextBlock_HorizonA} | Global_TextStyles.xaml:219 | 11 | 8 | 1 | 12 | 0 |
| `A_Style_PlayerBarControl_WithTokens` | local:PlayerBarControl BasedOn={SR A_Style_PlayerBarControl} | Shared_Bars.xaml:716 | 11 | 11 | 0 | 11 | 0 |
| `A_Style_FZMaterial_TileShadow` | {x:Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_ShadowBase} | Shared_TiledMenus.xaml:776 | 11 | 6 | 0 | 6 | 0 |
| `A_Style_TextBlock_CampaignSetupFlyer_Heading_Base` | {x:Type local:FZTextBlock} BasedOn={SR A_Style_TextBlock_CampaignSetu… | Shared_EventBlueprints.xaml:655 | 11 | 3 | 6 | 6 | 0 |
| `A_Style_TextBlock_BenchmarkStatValue` | {x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock_StatInfo} | Shared_GarageMenus.xaml:351 | 11 | 2 | 1 | 2 | 0 |
| `A_Style_FZTextBlock_OptionsMenuPerformancePanelText` | {Type FZTextBlock} BasedOn={SR A_Style_FZTextBlock_DescriptionBlockBo… | Shared_OptionsScreens.xaml:1031 | 11 | 1 | 0 | 1 | 0 |
| `A_Style_ScreenSize` | FrameworkElement | Global_Sizes.xaml:60 | 10 | 8 | 3 | 244 | 7 |
| `A_Style_FZTextBlock_Heading` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_HorizonA} | Global_TextStyles.xaml:146 | 10 | 3 | 9 | 60 | 2 |
| `A_Style_FZTextBlock_Body` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_HorizonD} | Global_TextStyles.xaml:169 | 10 | 9 | 6 | 48 | 1 |
| `A_Style_FZMaterial_ShadowBase` | {Type local:FZMaterial} | Global_Controls.xaml:49 | 10 | 7 | 6 | 31 | 1 |
| `A_Style_FZTextBlock_Heading_Small` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_Heading} | Global_TextStyles.xaml:156 | 10 | 7 | 7 | 20 | 1 |
| `A_Style_MapCustomRenderElement_UIMap` | local:MapCustomRenderElement | Shared_Map.xaml:1906 | 10 | 8 | 2 | 18 | 0 |
| `A_Style_Button_SpinnerArrowButton` | local:FZButton | Shared_Spinners.xaml:110 | 10 | 5 | 0 | 16 | 1 |
| `A_Style_FZMaterial_FlatPanel_HeaderPill_Green` | {Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_FlatPanel_Base} | Global_Material.xaml:472 | 10 | 7 | 0 | 14 | 0 |
| `A_Style_FZTextBlock_Heading_Medium` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_Heading} | Global_TextStyles.xaml:153 | 10 | 3 | 1 | 11 | 0 |
| `A_Style_ProgressBar_WaitSpinnerDark` | {Type ProgressBar} BasedOn={SR A_Style_ProgressBar_WaitSpinner} | Global_Controls.xaml:446 | 10 | 10 | 2 | 10 | 1 |
| `A_Style_FZTextBlock_HeaderBlock` | local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_Heading_Medium} | Global_TextStyles.xaml:209 | 10 | 8 | 9 | 8 | 0 |
| `A_Style_ContentControl_ControllerLabel_Right` | ContentControl BasedOn={SR A_Style_ContentControl_ControllerLabel} | Global_Controls.xaml:663 | 10 | 1 | 0 | 4 | 0 |
| `A_Style_FZTextBlock_StatInfo` | {x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock_Heading_Sm… | Shared_GarageMenus.xaml:311 | 10 | 3 | 1 | 4 | 0 |
| `A_Style_ContentControl_AnimatedTagSlideFromLeft_HUD` | ContentControl | Shared_Hud.xaml:97 | 10 | 2 | 0 | 2 | 2 |
| `A_Style_FZMaterial_FlyerHighContrastUnderlay` | local:FZMaterial BasedOn={SR A_Style_FZMaterial_FlatPanel_Tile} | Shared_EventBlueprints.xaml:382 | 10 | 1 | 0 | 1 | 0 |
| `A_Style_FZMaterial_CarSelectCarouselItem_StatusIconBackground` | local:FZMaterial BasedOn={SR H_Style_Container_StateBox_Green} | Shared_CarSelect.xaml:280 | 9 | 4 | 1 | 20 | 0 |
| `A_Style_FZTextBlock_HorizonF` | local:FZTextBlock | Global_TextStyles.xaml:94 | 9 | 7 | 4 | 20 | 3 |
| `A_Style_ContentControl_Carousel_ContainerStyle` | ContentControl BasedOn={SR A_Style_ContentControl_Carousel_ContainerS… | Shared_Carousel.xaml:380 | 9 | 5 | 6 | 16 | 0 |
| `A_Style_MapViewController_UIMap` | {x:Type local:MapViewControllerWindowed} | Shared_Map.xaml:1890 | 9 | 7 | 1 | 16 | 0 |
| `A_Style_HeaderRow` | FrameworkElement | Shared_DriverList.xaml:108 | 9 | 8 | 0 | 13 | 0 |
| `A_Style_FZMaterial_GlassPanel_Pill` | {Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_GlassPanel_Non… | Global_Material.xaml:557 | 9 | 8 | 3 | 12 | 0 |
| `A_Style_FZMaterial_ShadowBase_ForSubgraph` | {Type local:FZMaterial} | Global_Controls.xaml:72 | 9 | 9 | 2 | 10 | 0 |
| `A_Style_ContentControl_SelectableRow` | ContentControl | Shared_Leaderboard.xaml:408 | 9 | 8 | 0 | 8 | 0 |
| `A_Style_FZMaterial_PlayerBar_PlayerBackground_Default` | {x:Type local:FZMaterial} | Shared_Bars.xaml:122 | 9 | 1 | 9 | 5 | 0 |
| `A_Style_FZMaterial_RewardThumbnail` | {Type FZMaterial} | Shared_RewardPreview.xaml:200 | 9 | 1 | 2 | 5 | 0 |
| `A_Style_FZTextBlock_TileText_ImageTile` | {x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock_TileText} | Shared_TiledMenus.xaml:153 | 9 | 4 | 5 | 5 | 0 |
| `A_Style_Grid_MotionBlur` | {x:Type Grid} BasedOn={SR A_Style_MotionBlur} | Shared_TiledMenus.xaml:64 | 9 | 5 | 1 | 5 | 0 |

### `H_Style_*` (top 30 of 183)

| Style | TargetType / BasedOn | Defined at | Direct refs | Files | BasedOn | Reach files |
|---|---|---|---|---|---|---|
| `H_Style_Container_GlassHighBlur_Description` | FZMaterial | Global_Material.xaml:157 | 52 | 30 | 5 | 88 |
| `H_Style_StatDivider_InfoPanel` | {Type FZMaterial} | Shared_Carousel.xaml:1078 | 50 | 12 | 0 | 12 |
| `H_Style_Control_CreditsIcon` | Control BasedOn={SR H_Style_Control_CurrencyIcon} | Global_Controls.xaml:1971 | 43 | 27 | 5 | 117 |
| `H_Style_ImageTile` | {Type FZButton} BasedOn={SR H_Style_Tile} | Global_KitParts.xaml:4199 | 34 | 6 | 0 | 6 |
| `H_Style_TabBar` | FZTabButtonsSelector | Global_KitParts.xaml:3155 | 28 | 26 | 1 | 26 |
| `H_Style_Text_DescriptionTitle` | FZTextBlock | Global_KitParts.xaml:310 | 28 | 19 | 3 | 43 |
| `H_Style_TabButton` | {Type FZButton} BasedOn={SR H_Style_TabButton_NonInteractive} | Global_KitParts.xaml:2799 | 26 | 9 | 7 | 39 |
| `H_Style_ContentControl_Carousel_ContainerStyle` | ContentControl | Global_KitParts.xaml:1452 | 21 | 17 | 18 | 37 |
| `H_Style_Text_Description_Body_16px` | FZTextBlock | Global_KitParts.xaml:50 | 20 | 7 | 5 | 20 |
| `H_Style_UserContent_SidePanelItemWithHeader` | {Type HeaderedContentControl} | Shared_CreationScreens.xaml:189 | 20 | 9 | 1 | 9 |
| `H_Style_StrokeHighlight_Animated` | {x:Type StrokeHighlightControl} BasedOn={SR H_Style_StrokeHighlight_I… | Global_KitParts.xaml:547 | 18 | 14 | 6 | 84 |
| `H_Style_Divider_ListOption` | FZMaterial BasedOn={SR H_Style_LineBreak_Purple} | Global_KitParts.xaml:380 | 17 | 2 | 1 | 2 |
| `H_Style_PostRaceItalicise` | {Type FrameworkElement} | Shared_PostRaceCutscenes.xaml:15 | 15 | 5 | 0 | 5 |
| `H_Style_SingleLineTextTile` | {Type FZButton} BasedOn={SR H_Style_Tile} | Global_KitParts.xaml:3940 | 15 | 2 | 1 | 2 |
| `H_Style_Text_Description_Body_16px_Scrolling` | FZTextBlock BasedOn={SR H_Style_Text_Description_Body_16px} | Global_KitParts.xaml:78 | 15 | 12 | 11 | 12 |
| `H_Style_FZMaterial_Adornment_Default` | {x:Type FZMaterial} | Global_DefaultStyles.xaml:623 | 14 | 1 | 0 | 1 |
| `H_Style_FZMaterial_ShadowBase_ForSubgraph` | {Type FZMaterial} | Global_KitParts.xaml:1079 | 14 | 9 | 2 | 47 |
| `H_Style_StrokeHighlight_Instant_TextMenu` | {x:Type StrokeHighlightControl} BasedOn={SR H_Style_StrokeHighlight_I… | Global_KitParts.xaml:597 | 12 | 11 | 0 | 90 |
| `H_Style_TemplatedElement_CarClassBadge` | {Type Control} | Global_KitParts.xaml:1884 | 12 | 11 | 3 | 93 |
| `H_Style_MultiLineTextTile` | {Type FZButton} BasedOn={SR H_Style_Tile} | Global_KitParts.xaml:4003 | 11 | 3 | 2 | 9 |
| `H_Style_ScrollBar` | {Type ScrollBar} | Global_KitParts.xaml:622 | 11 | 10 | 1 | 93 |
| `H_Style_StrokeHighlight_Instant` | {x:Type StrokeHighlightControl} | Global_KitParts.xaml:499 | 11 | 7 | 4 | 158 |
| `H_Style_Container_GlassMediumBlur_Description` | FZMaterial | Global_Material.xaml:180 | 10 | 2 | 0 | 2 |
| `H_Style_Control_FPIcon` | Control BasedOn={SR H_Style_Control_CurrencyIcon} | Global_Controls.xaml:1999 | 10 | 8 | 4 | 42 |
| `H_Style_TemplatedWrapper_PerformanceChangeBox` | ContentControl | Shared_GarageMenus.xaml:175 | 10 | 2 | 0 | 2 |
| `H_Style_Tile` | {Type FZButton} | Global_KitParts.xaml:3574 | 10 | 4 | 10 | 17 |
| `H_Style_UserContent_SidePanelItemFollower` | {Type HeaderedContentControl} | Shared_CreationScreens.xaml:335 | 10 | 10 | 0 | 10 |
| `H_Style_Control_Carousel_EmptyItemStyle` | Control | Global_KitParts.xaml:960 | 9 | 5 | 3 | 23 |
| `H_Style_ImageTile_ContentsPanel` | {Type Panel} | Global_KitParts.xaml:4159 | 9 | 4 | 0 | 9 |
| `H_Style_NotificationBadge` | {Type ContentControl} | Global_KitParts.xaml:2095 | 9 | 5 | 3 | 60 |

## Themes

| Theme file (not merged by App.xaml) | Keys | Keys missing vs Default | Values different from Default |
|---|---|---|---|
| Global_Theme_Deuteranopia.xaml | 430 | 0 | 76 |
| Global_Theme_HighContrast.xaml | 430 | 0 | 124 |
| Global_Theme_Protanopia.xaml | 430 | 0 | 79 |
| Global_Theme_Tritanopia.xaml | 427 | 3 | 93 |

Keys changed by all four alternative themes: 56

Keys changed by HighContrast (first 60): `A_Color_ActivationSpatial2DBackground`, `A_Color_AuctionHouse_BuyOutPrice`, `A_Color_AuctionHouse_PillDetailText`, `A_Color_BgEllipse`, `A_Color_ButtonBar_Background`, `A_Color_ControllerButton_Background`, `A_Color_CurrencyValueContainer_Dark`, `A_Color_DarkenedBar_Background`, `A_Color_DriftAttack_ClippingZoneChevronActive`, `A_Color_DrivatarIcon`, `A_Color_DriverListRowText`, `A_Color_Eliminator`, `A_Color_EliminatorCarGrade_Tier1_GradientA`, `A_Color_EliminatorCarGrade_Tier1_GradientA_Dark`, `A_Color_EliminatorCarGrade_Tier1_GradientB`, `A_Color_EliminatorCarGrade_Tier2_GradientA`, `A_Color_EliminatorCarGrade_Tier2_GradientA_Dark`, `A_Color_EliminatorCarGrade_Tier2_GradientB`, `A_Color_EliminatorCarGrade_Tier3_GradientA`, `A_Color_EliminatorCarGrade_Tier3_GradientA_Dark`, `A_Color_EliminatorCarGrade_Tier3_GradientB`, `A_Color_EliminatorCarGrade_Tier4_GradientA`, `A_Color_EliminatorCarGrade_Tier4_GradientA_Dark`, `A_Color_EliminatorCarGrade_Tier4_GradientB`, `A_Color_EliminatorHudColor_GradientA`, `A_Color_Eliminator_GradientA`, `A_Color_FlagRush_Flag0`, `A_Color_FlagRush_Flag1`, `A_Color_FlagRush_Flag2`, `A_Color_FlagRush_Flag3`, `A_Color_FlagRush_Flag4`, `A_Color_ForzaEvents_CostBackground`, `A_Color_ForzaEvents_DailyChallenge_BackgroundBacking`, `A_Color_ForzaEvents_ItemDescription`, `A_Color_ForzaEvents_ShopTile_SubTitle`, `A_Color_ForzaEvents_ShopTile_Title`, `A_Color_ForzaEvents_WeeklyChallenge_TimerNumbers`, `A_Color_ForzathonLive_Highlight`, `A_Color_ForzathonWeeklyDescriptionPanelBacking`, `A_Color_GlassPanel_Interactive`, `A_Color_GlassPanel_NonInteractive`, `A_Color_GlassPanel_TileMenu_NonInteractive`, `A_Color_HUDAnna_CommandGlassPanel`, `A_Color_HUDDropShadow`, `A_Color_HUD_ClearItemBackground`, `A_Color_HUD_FadedText`, `A_Color_HUD_GlowTint`, `A_Color_HUD_ItemBackground`, `A_Color_HUD_ItemBackgroundHighlight`, `A_Color_HUD_PartyListTypeBackground_StuntParty`, `A_Color_HUD_Team_A_BurdenedKingBackground`, `A_Color_HUD_Team_A_ItemBackground`, `A_Color_HUD_Team_A_LocalPlayerBackground`, `A_Color_HUD_Team_A_NotificationText`, `A_Color_HUD_Team_B_BurdenedKingBackground`, `A_Color_HUD_Team_B_ItemBackground`, `A_Color_HUD_Team_B_LocalPlayerBackground`, `A_Color_HUD_Team_B_NotificationText`, `A_Color_HUD_Team_Contaminated_ItemBackground`, `A_Color_HUD_Team_Contaminated_LocalPlayerBackground`

The 4 alternative files are not referenced by any XAML (`grep Global_Theme_` finds only `App.xaml` and `AnthemApp.xaml`, both merging `Global_Theme_Default.xaml`). Map colours have their own parallel set: `MapProfiles/MapIncludes/MapIncludeColorblindMode{Deuteranopia,HighContrast,Protanopia,Tritanopia}.xml`. Three theme-driven switches exist in `Global_Theme_Default.xaml:2-6`:

| Key | Default | HighContrast | What reads it |
|---|---|---|---|
| `A_Visibility_ShowForHighContrastOnly` | `Collapsed` | `Visible` | 10 references in 10 files (8 element `Visibility` attributes, 1 style setter at `Shared_EventBlueprints.xaml:386`, 1 DataTrigger binding at `HUDEliminatorUpgradeChoiceControl.xaml:121`), 5 of the files HUD: backing glass behind ForzaLink history items (`Controls/HUDAnnaControl.xaml:1182`), the activation banner backing (`Controls/HUDActivationControl.xaml:269`), `HUDPressButtonControl.xaml:118`, `AR_RaceEncounterActivation.xaml:103`, `HUDEliminatorUpgradeChoiceControl.xaml:121` |
| `H_UseBoldFontsForHigherContrast` | `False` | `True` | 2 DataTriggers in `Shared_OptionsScreens.xaml:197,662` |
| `A_Double_PreRaceIntro_UnderlayOpacity` | `0.2` | `0.4` | 2 refs in 1 file |

## DynamicResource keys and the `_Dynamic` override pattern

Every key read through `{DynamicResource}`: 132 keys, 206 sites (the 216 `DynamicResource` references in the key-numbers table include the 10 `{DynamicResource {x:Static ...}}` system-colour references in `SystemResources.xaml`, which are left out here).

| Key | DynamicResource refs | Referencing files |
|---|---|---|
| `A_Dynamic_HorizontalAlignment` | 9 | Controls/HUDEliminatorUpgradeChoiceControl.xaml, Controls/HUDRaceVers… |
| `A_Style_ProgressBar_WaitSpinner_Dynamic` | 6 | Shared_AuctionHouse.xaml, Scenes/Anthem/A_CarMeetsHud.xaml, Scenes/An… |
| `A_Colour_Dynamic_ForzathonPoints` | 4 | Shared_ForzaEvents.xaml, Scenes/Anthem/A_FestivalPassScene.xaml |
| `A_Colour_Dynamic_ForzathonPointsComplete` | 4 | Shared_ForzaEvents.xaml, Scenes/Anthem/A_FestivalPassScene.xaml |
| `A_CornerRadius_Dynamic_CarouselTile` | 4 | Shared_Carousel.xaml |
| `A_Dynamic_DockPanel_Dock` | 4 | Controls/HUDEliminatorUpgradeChoiceControl.xaml, Controls/HUDRaceVers… |
| `A_FZMaterialPresetRoundtangle_FlatPanel_PlayerLevelBase_Dynamic` | 4 | Shared_Bars.xaml |
| `A_TransformGroup_HorizontalFlip` | 4 | Controls/HUDEliminatorUpgradeChoiceControl.xaml, Controls/HUDRaceVers… |
| `A_ControlTemplate_SidePanelContent` | 3 | Shared_GarageMenus.xaml, Shared_OptionsScreens.xaml, Scenes/Anthem/A_… |
| `A_Preset_FlatPanel_PlayerLevelBase_Dynamic` | 3 | Shared_Bars.xaml |
| `A_Style_FZMaterial_ShadowBase_Dynamic` | 3 | Shared_Carousel.xaml, Scenes/Anthem/A_ColorSelectSliders.xaml |
| `A_Color_Reward_Text` | 2 | Shared_RewardPreview.xaml |
| `A_Color_Tile_Text_Alternate` | 2 | Shared_TiledMenus.xaml |
| `A_ControlTemplate_AutoscrollTemplate_Dynamic` | 2 | Global_Controls.xaml |
| `A_Double_AuctionState_Text_CapHeight` | 2 | Shared_AuctionHouse.xaml |
| `A_Int32_Icon_ZIndex` | 2 | Shared_Popups.xaml, Scenes/Anthem/A_QuickChatContextSelect.xaml |
| `A_Margin_AuctionState_Text` | 2 | Shared_AuctionHouse.xaml |
| `A_Style_ColumnDefinition_BestLap` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Car` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Car_Spacer` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Class` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_InviteTimer` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Player` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_PlayerIcon` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Player_Spacer` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Points` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_PosDelta` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_PositionSpacer` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Progress` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Rank` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Rank_Space` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Score` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Status` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Status_Spacer` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_Time` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ColumnDefinition_TotalXP` | 2 | Shared_Leaderboard.xaml |
| `A_Style_ContentControl_NotificationBadge_ImageTile` | 2 | Shared_TiledMenus.xaml |
| `A_Style_Control_CarStat_Icon` | 2 | Scenes/Anthem/A_LoadSaveTuning.xaml |
| `A_Style_FZTextBlock_ButtonBarDescription_Dynamic` | 2 | Global_DefaultStyles.xaml |
| `A_Style_Page_Generic` | 2 | Scenes/Anthem/A_BenchmarkResults.xaml, Scenes/Anthem/A_CinematicUIVid… |
| `A_Thickness_ListBox_TextMenu_PanelMargin_Dynamic` | 2 | Shared_TextMenus.xaml, Scenes/Anthem/A_TuningOptions.xaml |
| `A_Thickness_SelectionDot_Margin` | 2 | Shared_LiveTile.xaml |
| `A_VirtualizingWrapPanel_Default_Dynamic` | 2 | Shared_Carousel.xaml, Scenes/Anthem/A_CharacterCustomisation.xaml |
| `H_Dynamic_CarouselInnerClip` | 2 | Shared_Carousel.xaml |
| `H_Dynamic_CarouselOuterClip` | 2 | Shared_Carousel.xaml |
| `H_Slider_Track_Height` | 2 | Shared_OptionsScreens.xaml |
| `H_Style_Container_ScreenTitle` | 2 | Global_KitParts.xaml |
| `H_Style_TemplatedElement_MouseRollover` | 2 | Global_KitParts.xaml, Shared_Carousel.xaml |
| `A_BitmapImage_MissionPin_Icon` | 1 | Shared_RewardPreview.xaml |
| `A_Color_NotificationBadge_Text_Alternate_Dynamic` | 1 | Shared_TiledMenus.xaml |
| `A_Color_Spinner_ArrowDisabled` | 1 | Shared_Spinners.xaml |
| `A_Color_Spinner_ArrowSelected` | 1 | Shared_Spinners.xaml |
| `A_Color_Spinner_ArrowUnselected` | 1 | Shared_Spinners.xaml |
| `A_Color_Stat_Neutral` | 1 | Shared_GarageMenus.xaml |
| `A_Color_Stat_Neutral_Light` | 1 | Shared_GarageMenus.xaml |
| `A_CornerRadius_RewardBacking_Dynamic` | 1 | Global_Material.xaml |
| `A_Double_Badge_Width` | 1 | Shared_TiledMenus.xaml |
| `A_Double_LoadingSpinner_DotRadius_Dynamic` | 1 | Global_Controls.xaml |
| `A_Double_LoadingSpinner_OrbitRadius_Dynamic` | 1 | Global_Controls.xaml |
| `A_Double_NotificationBadge_Tile_BackgroundHeight_Dynamic` | 1 | Shared_TiledMenus.xaml |
| `A_Double_SelectionDot_Height` | 1 | Shared_LiveTile.xaml |
| `A_Double_SelectionDot_Width` | 1 | Shared_LiveTile.xaml |
| `A_Double_TeamNameLabelCapHeight` | 1 | Shared_PostRaceCutscenes.xaml |
| `A_Double_TotalLabelTextSize` | 1 | Shared_PostRaceCutscenes.xaml |
| `A_Dynamic_Style_FZMaterial_DriveTrain_background` | 1 | Shared_CarInfoControls.xaml |
| `A_Dynamic_Thickness_CarName` | 1 | Controls/HUDRaceVersusControl.xaml |
| `A_Dynamic_Thickness_CarNameDockPanel` | 1 | Controls/HUDRaceVersusControl.xaml |
| `A_Dynamic_Thickness_GamertagSpace` | 1 | Controls/HUDRaceVersusControl.xaml |
| `A_Dynamic_Thickness_Ribbon` | 1 | Controls/HUDRaceVersusControl.xaml |
| `A_GridLength_SpinnerWidth` | 1 | Shared_Spinners.xaml |
| `A_ImageSource_NotificationBadge_Tile_Background_Alternate_Dynamic` | 1 | Shared_TiledMenus.xaml |
| `A_ImageSource_NotificationBadge_Tile_Background_Dynamic` | 1 | Shared_TiledMenus.xaml |
| `A_Margin_Dynamic_CarouselTile` | 1 | Shared_Carousel.xaml |
| `A_Margin_FZButton_Badge` | 1 | Shared_TiledMenus.xaml |
| `A_Margin_Tab_SelectedShadow` | 1 | Global_KitParts.xaml |
| `A_Margin_Tab_SelectedShadow_Container` | 1 | Global_KitParts.xaml |
| `A_Margin_VirtualizingWrapPanel` | 1 | Global_KitParts.xaml |
| `A_Opacity_Dynamic_CarouselTile` | 1 | Shared_Carousel.xaml |
| `A_StrokeHighlight_ContentRadius` | 1 | Global_KitParts.xaml |
| `A_Style_BlammoIcon_Dynamic` | 1 | Shared_Marketplace.xaml |
| `A_Style_BlammoText_Dynamic` | 1 | Shared_Marketplace.xaml |
| `A_Style_ContentControl_NotificationBadge_IconTile` | 1 | Shared_TiledMenus.xaml |
| `A_Style_FZMaterial_PillBG_Dynamic` | 1 | Shared_AuctionHouse.xaml |
| `A_Style_FZMaterial_RaiseFocusItemBackground_Dynamic` | 1 | Shared_Carousel.xaml |
| `A_Style_FZMaterial_SeasonalBackground` | 1 | Shared_Map.xaml |
| `A_Style_FZMaterial_TextMenuItemShadow` | 1 | Shared_TextMenus.xaml |
| `A_Style_FZMaterial_ThreadColorMaterial_Dynamic` | 1 | Shared_Infographics.xaml |
| `A_Style_FZMaterial_Tiled_Notification_Background` | 1 | Shared_TiledMenus.xaml |
| `A_Style_FZMaterial_Tiled_Notification_Text` | 1 | Shared_TiledMenus.xaml |
| `A_Style_FZTextBlock_AutoScroll_OptionsDescription` | 1 | Shared_OptionsScreens.xaml |
| `A_Style_FZTextBlock_BidBoxTitle_Dynamic` | 1 | Shared_AuctionHouse.xaml |
| `A_Style_FZTextBlock_ButtonText_Dynamic` | 1 | Shared_TextMenus.xaml |
| `A_Style_FZTextBlock_CarSelectCarouseItem_StatusText` | 1 | Shared_Marketplace.xaml |
| `A_Style_FZTextBlock_CarSelectCarousel_MainTitle_Dynamic` | 1 | Shared_CarSelect.xaml |
| `A_Style_FZTextBlock_ControllerMappingLabel_Dynamic` | 1 | Global_Controls.xaml |
| `A_Style_FZTextBlock_HorizonA` | 1 | Scenes/Anthem/A_ColorSelect.xaml |
| `A_Style_FZTextBlock_IconValueBar` | 1 | Scenes/Anthem/A_CarDetails.xaml |
| `A_Style_FZTextBlock_PostRace_TotalText` | 1 | Shared_PostRaceCutscenes.xaml |
| `A_Style_FZTextBlock_PresetLabel` | 1 | Scenes/Anthem/A_PhotoMode.xaml |
| `A_Style_FZTextBlock_SizedSlider_Label` | 1 | Shared_OptionsScreens.xaml |
| `A_Style_FZTextBlock_SizedSlider_Value` | 1 | Shared_OptionsScreens.xaml |
| `A_Style_FZTextBlock_SpinnerItem_Dynamic` | 1 | Shared_Spinners.xaml |
| `A_Style_FZTextBlock_SpinnerTitle_Dynamic` | 1 | Shared_Spinners.xaml |
| `A_Style_FZTextBlock_SpinnerValue` | 1 | Scenes/Anthem/A_PhotoMode.xaml |
| `A_Style_FrameworkElement_TextMenuItemContainer_Dynamic` | 1 | Shared_TextMenus.xaml |
| `A_Style_IconBackground` | 1 | Scenes/Anthem/A_CarDetails.xaml |
| `A_Style_IconColor` | 1 | Scenes/Anthem/A_CarDetails.xaml |
| `A_Style_Tile_SelectionDots_Dynamic` | 1 | Shared_LiveTile.xaml |
| `A_Style_Tile_SelectionDots_Dynamic_Outline` | 1 | Shared_LiveTile.xaml |
| `A_Style_Tile_SelectionDots_Selected_Dynamic` | 1 | Shared_LiveTile.xaml |
| `A_Style_Tile_SelectionDots_Selected_Dynamic_Outline` | 1 | Shared_LiveTile.xaml |
| `A_Template_Control_Auction_HighestBidder` | 1 | Shared_AuctionHouse.xaml |
| `A_Template_Control_Auction_Seller` | 1 | Shared_AuctionHouse.xaml |
| `A_Template_Control_CarMeet_Owner` | 1 | Scenes/Anthem/A_CarMeetsHud.xaml |
| `A_Template_Control_ViewAuction_HighestBidder` | 1 | Scenes/Anthem/A_ViewAuction.xaml |
| `A_Template_Control_ViewAuction_Seller` | 1 | Scenes/Anthem/A_ViewAuction.xaml |
| `A_TextAlignment_BidBox_Title` | 1 | Shared_AuctionHouse.xaml |
| `A_Thickness_FlyerBorderMargin` | 1 | Shared_EventBlueprints.xaml |
| `A_Thickness_ScrollViewer_TextMenu_Margin_Dynamic` | 1 | Shared_TextMenus.xaml |
| `A_Thickness_ShadowMargin_Dynamic` | 1 | Global_Controls.xaml |
| `A_Thickness_SpinnerMargin_Dynamic` | 1 | Shared_Spinners.xaml |
| `A_Thickness_StrokeHighlight_DefaultInner` | 1 | Global_KitParts.xaml |
| `A_Thickness_StrokeHighlight_DefaultOuter` | 1 | Global_KitParts.xaml |
| `A_Visibility_HEBonus_Dynamic` | 1 | Shared_AuctionHouse.xaml |
| `A_Visibility_Timer_Dynamic` | 1 | Shared_ForzaEvents.xaml |
| `H_Color_Primary_Grey_70pc` | 1 | Shared_Spinners.xaml |
| `H_Color_Primary_White` | 1 | Shared_Spinners.xaml |
| `H_Dynamic_Style_StrokeHighlight_Carousel` | 1 | Shared_Carousel.xaml |
| `H_Roundtangle_LeftOnly_1px` | 1 | Shared_Bars.xaml |
| `H_Style_FZMaterial_Player_Outline` | 1 | Shared_PostRaceCutscenes.xaml |
| `H_Style_NotificationBadge_Tile_Button` | 1 | Global_KitParts.xaml |
| `H_Style_Text_ScreenTitle` | 1 | Global_KitParts.xaml |

## Local redefinitions of global keys

local redefinitions of global keys (themes excluded): 173 sites, 101 keys, 87 files, 82 with a different value

| File | Global keys redefined locally |
|---|---|
| Scenes/Anthem/A_FestivalPassScene.xaml | 8 |
| Scenes/Anthem/A_CarSelect.xaml | 7 |
| Scenes/Anthem/A_LiveryLayerSelect.xaml | 6 |
| Shared_Carousel.xaml | 5 |
| Shared_EventBlueprints.xaml | 5 |
| Scenes/Anthem/A_EstateMenu.xaml | 5 |
| Scenes/Anthem/A_RallyRaceLineSelect.xaml | 4 |
| Scenes/Anthem/A_CampaignCollectionRoot.xaml | 4 |
| Scenes/Anthem/A_CharacterCustomisation.xaml | 4 |
| Scenes/Anthem/A_LoadSaveTuning.xaml | 4 |
| Scenes/Anthem/A_ColorSelect.xaml | 4 |
| Controls/HUDInstructionControl.xaml | 3 |
| Scenes/Anthem/A_CampaignRaceModeSelect.xaml | 3 |
| Scenes/Anthem/A_LabyrinthModeSelect.xaml | 3 |
| Scenes/Anthem/A_PopupNetworkInfo.xaml | 3 |
| Scenes/Anthem/A_RareCarDealershipShop.xaml | 3 |
| Scenes/Anthem/A_LiveryPosition.xaml | 3 |
| Scenes/Anthem/A_DestinationMenu.xaml | 3 |
| Scenes/Anthem/A_GarageOptions.xaml | 3 |
| Scenes/Anthem/A_LiveryMaterialReflectivity.xaml | 3 |

| Key | Local definition | Local value | Global value |
|---|---|---|---|
| `A_AutoScrollSettings_OptionText` | Scenes/Anthem/A_ActiveDeviceContentionPopup.xaml:239 | ScrollSeparation=50 InitialPause=0:0:0.5 Speed=40 ScrollOrientation=H… | InitialPause=0:0:0.5 Speed=40.0 ScrollOrientation=Horizontal |
| `A_AutoScrollSettings_OptionText` | Scenes/Anthem/A_DifficultyBoot.xaml:239 | ScrollSeparation=50 InitialPause=0:0:0.5 Speed=40 ScrollOrientation=H… | InitialPause=0:0:0.5 Speed=40.0 ScrollOrientation=Horizontal |
| `A_AutoScrollSettings_OptionText` | Scenes/Anthem/A_MessageBox.xaml:240 | ScrollSeparation=50 InitialPause=0:0:0.5 Speed=40 ScrollOrientation=H… | InitialPause=0:0:0.5 Speed=40.0 ScrollOrientation=Horizontal |
| `A_AutoScrollSettings_OptionText` | Scenes/Anthem/A_PopupAccountMismatch.xaml:239 | ScrollSeparation=50 InitialPause=0:0:0.5 Speed=40 ScrollOrientation=H… | InitialPause=0:0:0.5 Speed=40.0 ScrollOrientation=Horizontal |
| `A_AutoScrollSettings_OptionText` | Scenes/Anthem/A_PopupNetworkInfo.xaml:239 | ScrollSeparation=50 InitialPause=0:0:0.5 Speed=40 ScrollOrientation=H… | InitialPause=0:0:0.5 Speed=40.0 ScrollOrientation=Horizontal |
| `A_AutoScrollSettings_OptionText` | Scenes/Anthem/A_PopupSaveConflict.xaml:221 | ScrollSeparation=50 InitialPause=0:0:0.5 Speed=40 ScrollOrientation=H… | InitialPause=0:0:0.5 Speed=40.0 ScrollOrientation=Horizontal |
| `A_Brush_ScrollBarBackground` | Scenes/Anthem/A_ColorSelect.xaml:42 | {SR A_Color_Ribbon_Item_Separator} | {SR A_Color_ScrollBarBackground} |
| `A_Color_ActivationNameText` | Controls/HUDActivationControl.xaml:15 | #FFFFFFFF | #FFFEFEFE |
| `A_Color_ActivationNameText` | Scenes/Anthem/AR_Activation.xaml:19 | #FFFFFFFF | #FFFEFEFE |
| `A_Color_ActivationNameText` | Scenes/Anthem/AR_HideSeekPickupActivation.xaml:17 | #FFFFFFFF | #FFFEFEFE |
| `A_Color_ActivationNameText` | Scenes/Anthem/AR_LootActivation.xaml:17 | #FFFFFFFF | #FFFEFEFE |
| `A_Color_Cutscene_Subtitle_Foreground` | Scenes/Anthem/A_PreraceCutscene_TrackName.xaml:14 | #FFFFFE4B | #FF00E2FF |
| `A_Color_FestivalPass_Complete_Text` | Scenes/Anthem/A_FestivalPassScene.xaml:104 | #D4332A02 | #BF000000 |
| `A_Color_OptionsItem_EnabledNotFocused` | Controls/DVRControls.xaml:208 | {SR A_Color_OptionsItem_Focused} | {SR H_Color_Primary_Black} |
| `A_Color_ScreenTitle_IconBackground` | Scenes/Anthem/A_RareCarDealershipShop.xaml:407 | #FFFFFF | #FF00B592 |
| `A_Color_Spinner_ArrowUnselected` | Scenes/Anthem/A_LicensePlateCustomisation.xaml:220 | #FFF7F7F7 | {SR H_Color_Primary_Pink} |
| `A_Color_Stat_Neutral` | Scenes/Anthem/A_LoadSaveTuning.xaml:1280 | {SR H_Color_Primary_White} | #FF969696 |
| `A_Color_Stat_Neutral_Light` | Scenes/Anthem/A_LoadSaveTuning.xaml:1279 | #FF969696 | {SR H_Color_Primary_White} |
| `A_Color_Tile_Text_Alternate` | Shared_TiledMenus.xaml:114 | #FFFFFFFF | #FF00B592 |
| `A_Converter_Season_To_Color` | Scenes/Anthem/A_FestivalPassScene.xaml:19 |  | Default=#FF414141 |
| `A_CornerRadius_Dynamic_CarouselTile` | Shared_Carousel.xaml:76 | 0 | 8 |
| `A_CornerRadius_Dynamic_CarouselTile` | Shared_EventBlueprints.xaml:2250 | 16 | 8 |
| `A_CornerRadius_Dynamic_CarouselTile` | Shared_GridMenus.xaml:342 | 0 | 8 |
| `A_CornerRadius_Dynamic_CarouselTile` | Scenes/Anthem/A_CampaignRaceModeSelect.xaml:36 | 3 | 8 |
| `A_CornerRadius_Dynamic_CarouselTile` | Scenes/Anthem/A_CharacterCustomisation.xaml:18 | 3 | 8 |
| `A_CornerRadius_Dynamic_CarouselTile` | Scenes/Anthem/A_FestivalPassScene.xaml:43 | 2 | 8 |
| `A_CornerRadius_Dynamic_CarouselTile` | Scenes/Anthem/A_LabyrinthModeSelect.xaml:83 | 3 | 8 |
| `A_CornerRadius_Dynamic_CarouselTile` | Scenes/Anthem/A_LiveryLayerSelect.xaml:74 | 0 | 8 |
| `A_CornerRadius_Dynamic_CarouselTile` | Scenes/Anthem/A_LoadSaveTuning.xaml:21 | 2 | 8 |
| `A_CornerRadius_Dynamic_CarouselTile` | Scenes/Anthem/A_RallyRaceLineSelect.xaml:35 | 3 | 8 |
| `A_Double_Badge_Width` | Scenes/Anthem/A_DestinationMenu.xaml:16 | 95 | 64 |
| `A_Double_Badge_Width` | Scenes/Anthem/A_EstateMenu.xaml:137 | 95 | 64 |
| `A_Double_Badge_Width` | Scenes/Anthem/A_GarageOptions.xaml:55 | 95 | 64 |
| `A_Double_Logo_Height` | Scenes/Anthem/A_WelcomeToHorizon.xaml:13 | 568 | 750 |
| `A_Double_Logo_Width` | Scenes/Anthem/A_WelcomeToHorizon.xaml:12 | 568 | 750 |
| `A_Double_PrestigeIcon_Width` | Scenes/Anthem/A_CarMeetsHud.xaml:13 | 40 | 30 |
| `A_DropShadowEffect_DefaultHud` | Controls/HUDMajorNotificationControl.xaml:154 | Color={SR A_Color_HUDDropShadow} BlurRadius=0 ShadowDepth=3 | Color={SR A_Color_HUDDropShadow} BlurRadius=0 ShadowDepth=2 |
| `A_LangStrToHeadingTextLineAdjust` | Scenes/Anthem/A_FestivalPassScene.xaml:52 | Default=-0.7 | Default=-0.62 |
| `A_Margin_Dynamic_CarouselTile` | Shared_Carousel.xaml:78 | 0 | 1 |
| `A_Margin_FZButton_Badge` | Scenes/Anthem/A_EstateMenu.xaml:136 | 18,-32,0,0 | 0,0 |
| `A_Opacity_Dynamic_CarouselTile` | Shared_Carousel.xaml:77 | 0.0 | 0.3 |
| `A_Opacity_Dynamic_CarouselTile` | Shared_EventBlueprints.xaml:2251 | 0.0 | 0.3 |
| `A_Style_ContentControl_Carousel_ContainerStyle` | Scenes/Anthem/A_LiveryVinylSelect.xaml:121 | TargetType=ListBoxItem BasedOn={SR H_Style_ContentControl_Carousel_Co… | TargetType=ContentControl BasedOn={SR A_Style_ContentControl_Carousel… |
| `A_Style_FZMaterial_RaiseFocusItemBackground_Dynamic` | Scenes/Anthem/A_CampaignCollectionRoot.xaml:11 | TargetType=local:FZMaterial BasedOn={SR A_Style_FZMaterial_RaiseFocus… | TargetType=local:FZMaterial BasedOn={SR A_Style_FZMaterial_RaiseFocus… |
| `A_Style_FZMaterial_ShadowBase_Dynamic` | Shared_Carousel.xaml:919 | TargetType=local:FZMaterial BasedOn={SR A_Style_FZMaterial_ShadowBase… | TargetType={Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_Sha… |
| `A_Style_FZMaterial_ShadowBase_Dynamic` | Shared_EventBlueprints.xaml:2252 | TargetType=local:FZMaterial BasedOn={SR A_Style_FZMaterial_ShadowBase… | TargetType={Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_Sha… |
| `A_Style_FZMaterial_ShadowBase_Dynamic` | Scenes/Anthem/A_CampaignRaceModeSelect.xaml:25 | TargetType={Type FZMaterial} BasedOn={SR A_Style_FZMaterial_ShadowBas… | TargetType={Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_Sha… |
| `A_Style_FZMaterial_ShadowBase_Dynamic` | Scenes/Anthem/A_CharacterCustomisation.xaml:309 | TargetType=local:FZMaterial BasedOn={SR A_Style_FZMaterial_ShadowBase… | TargetType={Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_Sha… |
| `A_Style_FZMaterial_ShadowBase_Dynamic` | Scenes/Anthem/A_FestivalPassScene.xaml:5932 | TargetType=local:FZMaterial BasedOn={SR A_Style_FZMaterial_ShadowBase… | TargetType={Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_Sha… |
| `A_Style_FZMaterial_ShadowBase_Dynamic` | Scenes/Anthem/A_LabyrinthModeSelect.xaml:25 | TargetType={Type FZMaterial} BasedOn={SR A_Style_FZMaterial_ShadowBas… | TargetType={Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_Sha… |
| `A_Style_FZMaterial_ShadowBase_Dynamic` | Scenes/Anthem/A_LiveryLayerSelect.xaml:64 | TargetType={Type FZMaterial} BasedOn={SR A_Style_FZMaterial_ShadowBas… | TargetType={Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_Sha… |
| `A_Style_FZMaterial_ShadowBase_Dynamic` | Scenes/Anthem/A_LoadSaveTuning.xaml:23 | TargetType={Type FZMaterial} BasedOn={SR A_Style_FZMaterial_ShadowBas… | TargetType={Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_Sha… |
| `A_Style_FZMaterial_ShadowBase_Dynamic` | Scenes/Anthem/A_RallyRaceLineSelect.xaml:25 | TargetType={Type FZMaterial} BasedOn={SR A_Style_FZMaterial_ShadowBas… | TargetType={Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_Sha… |
| `A_Style_FZMaterial_TextMenuItemShadow` | Scenes/Anthem/A_RareCarDealershipShop.xaml:484 | TargetType={x:Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_T… | TargetType={Type local:FZMaterial} BasedOn={SR A_Style_FZMaterial_Sha… |
| `A_Style_FZRun_HIGHLIGHT` | Scenes/Anthem/A_GiftSummary.xaml:134 | TargetType=local:FZRun | TargetType={x:Type local:FZRun} |
| `A_Style_FZRun_HIGHLIGHT` | Scenes/Anthem/A_HorizonOpenMenu.xaml:23 | TargetType=local:FZRun | TargetType={x:Type local:FZRun} |
| `A_Style_FZTextBlock_CarSelectCarouseItem_StatusText` | Scenes/Anthem/A_BadgeSelect.xaml:34 | TargetType={x:Type FZTextBlock} BasedOn={SR H_Style_Text_StateBox_Tex… | TargetType=local:FZTextBlock |
| `A_Style_FZTextBlock_CarSelectCarouseItem_StatusText` | Scenes/Anthem/A_CarHornSelect.xaml:22 | TargetType={x:Type FZTextBlock} BasedOn={SR H_Style_Text_StateBox_Tex… | TargetType=local:FZTextBlock |
| `A_Style_FZTextBlock_Description` | Scenes/Anthem/A_LiveryMaterialReflectivity.xaml:24 | TargetType=local:FZTextBlock | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… |
| `A_Style_FZTextBlock_Description` | Scenes/Anthem/A_RallyRaceLineSelect.xaml:111 | TargetType=local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_HorizonD} | TargetType={x:Type local:FZTextBlock} BasedOn={SR A_Style_FZTextBlock… |

## Duplicates, misses and dead keys

### Keys defined twice among the merged dictionaries

| Key | Defined at | Value | Status |
|---|---|---|---|
| `H_Style_TemplatedElement_Basket` | Global_KitParts.xaml:1694 | TargetType=Control | shadowed |
| `H_Style_TemplatedElement_Basket` | Shared_GarageMenus.xaml:630 | TargetType=Control | wins (inferred) |
| `A_Preset_CornerRadius_Divider` | Global_KitParts.xaml:2082 | 2,2,2,2 | shadowed |
| `A_Preset_CornerRadius_Divider` | Shared_LiveTile.xaml:101 | 2,2,2,2 | wins (inferred) |
| `A_Converter_MediaTrackToVisibility` | Shared_EventBlueprints.xaml:619 |  | shadowed |
| `A_Converter_MediaTrackToVisibility` | Shared_BucketListBlueprints.xaml:18 |  | wins (inferred) |
| `A_Opacity_Dynamic_CarouselTile` | Shared_Carousel.xaml:109 | 0.3 | shadowed |
| `A_Opacity_Dynamic_CarouselTile` | Shared_Carousel.xaml:110 | 0.3 | wins (inferred) |
| `A_FZRun_BOLD` | Shared_EventBlueprints.xaml:36 | TargetType=local:FZRun | shadowed |
| `A_FZRun_BOLD` | Shared_EventBlueprints.xaml:758 | TargetType=local:FZRun | wins (inferred) |
| `A_MappingConverter_BoldText` | Shared_EventBlueprints.xaml:40 |  | shadowed |
| `A_MappingConverter_BoldText` | Shared_EventBlueprints.xaml:762 |  | wins (inferred) |
| `A_Style_FZTextBlock_RaceInfo_HeaderText` | Shared_EventBlueprints.xaml:666 | TargetType=local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_FlyerHor… | shadowed |
| `A_Style_FZTextBlock_RaceInfo_HeaderText` | Shared_EventBlueprints.xaml:2982 | TargetType=local:FZTextBlock BasedOn={SR A_Style_FZTextBlock_HorizonA} | wins (inferred) |
| `A_Style_FZRun_CR_ICON` | Shared_Map.xaml:430 | TargetType={x:Type Control} BasedOn={SR H_Style_Control_CreditsIcon} | shadowed |
| `A_Style_FZRun_CR_ICON` | Shared_EventBlueprints.xaml:792 | TargetType=Control | wins (inferred) |
| `A_MappingConverter_Instruction` | Shared_Hud.xaml:159 |  | shadowed |
| `A_MappingConverter_Instruction` | Shared_RaceStandings.xaml:50 |  | wins (inferred) |
| `A_AutoScrollSettings_RewardPreviewTitle` | Shared_RewardPreview.xaml:18 | InitialPause=0:0:2.0 ScrollOrientation=Vertical Speed=20 ScrollSepara… | shadowed |
| `A_AutoScrollSettings_RewardPreviewTitle` | Shared_RewardPreview.xaml:612 | InitialPause=0:0:2.0 ScrollSeparation=40 ScrollOrientation=Horizontal | wins (inferred) |

### References with no definition in reach

Keys a reference cannot reach through its own file or the merged dictionaries. Most are fine: the Tombola keys live in `Resources_Tombola.xaml`/`Resources_SuperTombola.xaml` (merged by the two Tombola scenes), `A_ControlTemplate_AutoscrollTemplate_Dynamic` is supplied by `A_MessageBox.xaml:408` through the element tree, `A_Int32_Icon_ZIndex` by `Shared_Popups.xaml` locally. Defined nowhere in the 386 files: `A_Style_PostRace_AnimatedControl` (`A_PreraceCutscene_TrackName.xaml:82,87`), `H_Style_ImageTile_Background` (`A_RareCarDealershipLanding.xaml:35,59`), `A_Visibility_Timer_Dynamic` (`Shared_ForzaEvents.xaml:716`), `A_Style_FZMaterial_MapPinHeader_LocationBase` (`Shared_Map.xaml:1810`), `A_Style_AutoScrollPanel_MapPinTitle` (`Shared_Map.xaml:1817`), `A_Double_TeamNameLabelCapHeight` (`Shared_PostRaceCutscenes.xaml:1855`), `A_Style_FZTextBlock_AnthemA` (`A_PostRaceDNF.xaml:14`), `A_Color_ForzaEvents_ItemTitle` (`A_RareCarDealershipShop.xaml:130`) and `A_Style_FZMaterial_FloatingIconShadow` (`A_RareCarDealershipShop.xaml:263`). `A_Visibility_Timer_Dynamic` and `A_Double_TeamNameLabelCapHeight` are `DynamicResource` reads. `A_TextAlignment_BidBox_Title` is scene-supplied (lookup point 3).

| Key with no definition reachable from the referencing file (the 9 named above are defined nowhere; the rest are supplied by a locally merged dictionary or the element tree) | Sites |
|---|---|
| `PART_A_KeyTime_TombolaRightLockInTime` | 4 |
| `A_ControlTemplate_AutoscrollTemplate_Dynamic` | 2 |
| `A_Style_PostRace_AnimatedControl` | 2 |
| `H_Style_ImageTile_Background` | 2 |
| `PART_A_TimeSpan_TombolaSkipOffset` | 2 |
| `A_TextAlignment_BidBox_Title` | 1 |
| `A_Visibility_Timer_Dynamic` | 1 |
| `A_Style_FZMaterial_MapPinHeader_LocationBase` | 1 |
| `A_Style_AutoScrollPanel_MapPinTitle` | 1 |
| `A_Double_TeamNameLabelCapHeight` | 1 |
| `A_Style_FZTextBlock_AnthemA` | 1 |
| `A_Int32_Icon_ZIndex` | 1 |
| `A_Color_ForzaEvents_ItemTitle` | 1 |
| `A_Style_FZMaterial_FloatingIconShadow` | 1 |
| `A_Template_SuperTombola_FlashGlow` | 1 |
| `A_Style_Control_SuperTombolaPanelContents` | 1 |
| `A_Template_Tombola_FlashGlow` | 1 |
| `A_Style_FZMaterial_TombolaDrumBackground` | 1 |
| `A_Style_Control_TombolaPanelContents` | 1 |
| `A_Style_FZMaterial_TombolaDrumForeground` | 1 |
| `A_ControlTemplate_TombolaBorder` | 1 |
| `A_KeyTime_TombolaSkipEnabledTime` | 1 |
| `A_KeyTime_TombolaSkipDisabledTime` | 1 |
| `A_KeyTime_TombolaPlayWinAudio` | 1 |
| `PART_A_KeyTime_TombolaLockInTime` | 1 |
| `PART_A_KeyTime_TombolaSpinAgainTime` | 1 |
| `A_KeyTime_TombolaLockInFlashFadeInStart` | 1 |
| `A_KeyTime_TombolaLockInFlashFadeInEnd` | 1 |
| `A_KeyTime_TombolaLockInFlashFadeOutStart` | 1 |
| `A_KeyTime_TombolaLockInFlashFadeOutEnd` | 1 |

### Global keys nobody references in XAML

499 global key definitions have zero XAML references (10 of them are the shadowed copies of duplicated keys, so 489 live keys). Some are probably read by game code (`PART_` keys are code-facing by naming convention (inferred)). Treat these as "editing does nothing visible, probably".

| Type | Global keys with 0 XAML references |
|---|---|
| Style | 151 |
| Color | 134 |
| MappingConverter | 42 |
| UIStoryboard | 25 |
| DataTemplate | 21 |
| ControlTemplate | 20 |
| Double | 16 |
| MultiConverter | 10 |
| FZMaterialPresetRoundtangle | 10 |
| DoubleAnimationUsingKeyFrames | 8 |
| FZMaterialPresetGlassRoundtangle | 7 |
| Thickness | 7 |
| ColorAlias | 6 |
| WristbandConverter | 5 |
| LinearTransformConverter | 4 |
| CornerRadius | 3 |
| FZMaterialPresetRoundtangleStroke | 3 |
| AutoScrollSettings | 2 |
| Margin | 2 |
| ImageBrush | 2 |

## Colour value census

How many colour keys in `Global_Colors.xaml` + `Global_Theme_Default.xaml` end on each ARGB value (aliases followed). A recolour that only edits the base keys (`H_Color_Primary_*`) misses the keys that repeat the literal instead of aliasing it.

distinct final colours in Global_Colors + Global_Theme_Default: 315

| ARGB | Keys resolving to it | Example keys |
|---|---|---|
| #FFFFFFFF | 39 | H_Color_Primary_White, H_Color_TabBar_Button, A_Color_WhitePanel, A_C… |
| #FF000000 | 29 | H_Color_Primary_Black, H_Color_TabBar_Button_Highlight_Inner, A_Color… |
| #FFCAFF02 | 28 | H_Color_Primary_Green, H_Color_TabBar_Button_Highlight_Outer, H_Color… |
| #FFFFF200 | 25 | H_Color_Primary_Yellow, A_Color_Network_CountdownTimeText, A_Color_Sk… |
| #FF00B592 | 19 | A_Color_ScreenTitle_IconBackground, A_Color_Infographics_Background, … |
| #FF969696 | 17 | A_Color_Tile_FloatingIcon_Background_Locked, A_Color_Tile_Title_Locke… |
| #FFFFB000 | 15 | PART_A_Color_ProgressionThread_horizon_stories, PART_A_Color_Progress… |
| #66000000 | 8 | H_Color_Glass_Purple_40pc, A_Color_GlassDescriptionContainer, A_Color… |
| #FFFF0088 | 7 | H_Color_Primary_Pink, A_Color_Spinner_ArrowUnselected, A_Color_Spinne… |
| #FF38E9FC | 7 | H_Color_Primary_LightBlue, A_Color_Anna_Activated, A_Color_AutoDrive_… |
| #FFEA1F54 | 7 | A_Color_List_TeamA_Background, A_Color_Stat_Negative, A_Color_MiniLea… |
| #FFFF7110 | 7 | A_Color_DirtRacing, PART_A_Color_ProgressionThread_mixed_surface_seri… |
| #FFB52DAE | 7 | A_Color_StreetRacing, PART_A_Color_ProgressionThread_street_racing_se… |
| #FFE50C0C | 7 | PART_A_Color_ProgressionThread_pr_stunt, PART_A_Color_ProgressionThre… |
| #00000000 | 6 | A_Color_Transparent, A_Color_Tab_Shadow_End, A_Color_HUDAnna_CommandG… |
| #FF0091E2 | 6 | A_Color_List_TeamB_Background, A_Color_VO_Keira, A_Color_MiniLeaderbo… |
| #FFEA1E77 | 6 | A_Color_MainFestival, A_Color_FestivalPlaylist, A_Color_HorizonArcade… |
| #FF0090D5 | 6 | A_Color_RoadRacing, A_Color_Discoverables, PART_A_Color_ProgressionTh… |
| #FF36BBCC | 6 | A_Color_Painting, A_Color_Photo, A_Color_Tuning, A_Color_Super7 |
| #FFFF5500 | 5 | A_Color_Acrylic_HighlightEdge, PART_A_Color_ProgressionThread_extreme… |
| #FF00E59E | 5 | PART_A_Color_ProgressionThread_online_adventure_racing, PART_A_Color_… |
| #33000000 | 4 | H_Color_Glass_Purple_20pc, A_Color_ButtonBar_Background, A_Color_Dark… |
| #FFFF3302 | 4 | A_Color_Tile_Selected, A_Color_SmallTile_Icon, A_Color_ItemStatusBack… |
| #FF00FFC6 | 4 | A_Color_ScreenTitle_Background, A_Color_Tile_LiveText, A_Color_Acryli… |
| #FF00E2FF | 4 | A_Color_PostRace_ARUI_Title, A_Color_Bucketlist_Text, A_Color_Cutscen… |
| #FFE24040 | 4 | A_Color_AuctionHouse_Status_Lost, A_Color_AuctionHouse_Status_DidntSe… |
| #FF1CA352 | 4 | A_Color_CrossCountry, PART_A_Color_ProgressionThread_cross_country_se… |
| #FFA74BAA | 4 | PART_A_Color_ProgressionThread_painter, PART_A_Color_ProgressionThrea… |
| #FF6449D6 | 4 | PART_A_Color_ProgressionThread_car_collector, PART_A_Color_Progressio… |
| #FFEF6100 | 4 | A_Color_VO_Helena, A_Color_MiniLeaderboard_Contaminated_TitleBackgrou… |

Stock yellow accent `#FFFFF200` is `H_Color_Primary_Yellow` (232 direct refs, 33 in HUD files) plus 24 more keys: 9 alias the base key (they follow it) and 15 repeat the literal (written `#FFFFF200` or `#FFF200`; 9 of the 15 are `A_Color_VO_*` subtitle colours; 3 are HUD keys: `A_Color_HUD_RadioAlternateText`, `A_Color_King_LocalPlayer`, `A_Color_MiniLeaderboard_BurdenedKingTimer_Background`). Green `#FFCAFF02` is `H_Color_Primary_Green` plus 27 more: 7 aliases and 20 literals (`#CAFF02` or `#FFCAFF02`; 17 are `A_Color_VO_*`, plus `H_Color_Secondary_Positive`, `A_Color_AuctionHouse_Status_Won`, `A_Color_PlayerLevel_Background_Tier4_GradientB`). Note the TSV's `final` column keeps the 6-digit spelling, so filter on both spellings. Our Silver and Neon themes recolour both base keys but leave 1 yellow and 1 green literal in `Global_Colors.xaml` and 14 yellow and 18 green literals in `Global_Theme_Default.xaml` (grep of `mods/VCCC-DarkMode-Silver` and `-Neon`).

## Recurring magic numbers

Numeric attribute values across all 386 files (`scripts/magic.py`).

| Number | Attribute occurrences | Files | Example files |
|---|---|---|---|
| 1920 | 26 | 18 | Global_KitParts.xaml, Shared_PostRaceCutscenes.xaml, Shared_Tombola.x… |
| 1080 | 15 | 11 | Shared_Tombola.xaml, Scenes/Anthem/AR_Activation.xaml, Scenes/Anthem/… |
| 960 | 0 | 0 |  |
| 540 | 11 | 11 | Scenes/Anthem/AR_HideSeekPickupActivation.xaml, Scenes/Anthem/AR_Loot… |
| 3840 | 0 | 0 |  |
| 2160 | 0 | 0 |  |
| 1280 | 1 | 1 | Scenes/Anthem/A_InWorldLeaderboardScene.xaml |
| 720 | 2 | 2 | Scenes/Anthem/A_InWorldLeaderboardScene.xaml, Scenes/Anthem/A_RuleTre… |
| 37 | 23 | 14 | Controls/HUDSkillControl.xaml, Controls/HUDSkillSongControl.xaml, Con… |
| 4096 | 0 | 0 |  |
| 36 | 101 | 53 | Controls/HUDActivationControl.xaml, Controls/HUDMiniLeaderboardContro… |
| 72 | 46 | 29 | Controls/HUDRewardRevealsControl.xaml, Global_Controls.xaml, Global_K… |
| 24 | 352 | 107 | Controls/DVRControls.xaml, Controls/HUDAnnaControl.xaml, Controls/HUD… |
| 0.66 | 1 | 1 | Scenes/Anthem/A_EffectGallery.xaml |
| 1.5 | 20 | 11 | Controls/HUD321Control.xaml, Controls/HUDEliminatorUpgradeChoiceContr… |

| Attribute | Numeric values (total) |
|---|---|
| Value | 6191 |
| Margin | 3343 |
| Height | 1695 |
| Width | 1252 |
| Grid.Row | 724 |
| Grid.Column | 635 |
| CapHeight | 530 |
| Key | 524 |
| Opacity | 327 |
| KeyTime | 317 |
| RenderTransformOrigin | 311 |
| local:BindingProxy.A | 180 |
| CornerRadius | 176 |
| MaxWidth | 153 |
| BorderThickness | 106 |
| Grid.ColumnSpan | 104 |
| ScaleX | 104 |
| Canvas.Top | 102 |
| Offset | 96 |
| ScaleY | 85 |
| FontSize | 83 |
| Default | 80 |
| Grid.RowSpan | 79 |
| Canvas.Left | 76 |
| MinWidth | 75 |
| MaxHeight | 75 |
| GradientAngle | 70 |
| Panel.ZIndex | 67 |
| Tag | 65 |
| Angle | 60 |

**Margin** top values: `0`×128 (83 files), `0,0,0,0`×117 (74 files), `0,0,0,4`×56 (27 files), `0,0,4,0`×51 (18 files), `4`×44 (23 files), `0, 24, 0, 0`×41 (1 files), `2`×38 (22 files), `8,0`×35 (15 files), `10,0,0,0`×31 (22 files), `4,24,0,0`×31 (1 files), `4,0,0,0`×30 (22 files), `10`×30 (21 files), `8,0,0,0`×26 (19 files), `0,0,10,0`×26 (20 files), `2,0,0,0`×26 (10 files)

**Width** top values: `10`×30 (19 files), `8`×26 (19 files), `40`×26 (16 files), `0`×22 (17 files), `32`×21 (15 files), `100`×21 (14 files), `364`×21 (15 files), `30`×19 (16 files), `28`×19 (15 files), `230`×19 (1 files), `20`×18 (12 files), `1920`×18 (11 files), `6`×17 (11 files), `50`×17 (12 files), `24`×16 (13 files)

**Height** top values: `50`×60 (40 files), `30`×58 (33 files), `40`×57 (34 files), `32`×56 (24 files), `48`×39 (29 files), `2`×39 (22 files), `28`×36 (26 files), `35`×36 (17 files), `24`×34 (22 files), `200`×33 (12 files), `10`×31 (17 files), `34`×30 (22 files), `8`×29 (19 files), `18`×28 (15 files), `25`×27 (19 files)

**CapHeight** top values: `18`×94 (46 files), `16`×66 (29 files), `20`×44 (26 files), `14`×36 (20 files), `22`×26 (14 files), `15`×25 (17 files), `21`×22 (14 files), `19`×21 (16 files), `17`×19 (11 files), `30`×18 (10 files), `24`×17 (13 files), `32`×10 (7 files), `23`×9 (8 files), `25.333`×9 (1 files), `28`×8 (6 files)

**Opacity** top values: `0`×185 (66 files), `1`×44 (27 files), `0.6`×17 (9 files), `0.2`×16 (9 files), `0.5`×13 (11 files), `0.4`×11 (9 files), `0.0`×9 (4 files), `0.7`×5 (4 files), `0.15`×5 (3 files), `0.25`×5 (3 files), `0.3`×5 (4 files), `0.8`×4 (4 files), `1.0`×3 (3 files), `0.75`×2 (2 files), `0.65`×1 (1 files)

**CornerRadius** top values: `8`×19 (13 files), `2`×13 (5 files), `1`×11 (10 files), `4`×10 (9 files), `0`×9 (7 files), `20`×7 (6 files), `16`×7 (3 files), `3`×7 (5 files), `15`×6 (2 files), `14`×5 (5 files), `2,2,2,2`×4 (2 files), `7`×4 (3 files), `0,0,0,0`×4 (2 files), `25`×4 (4 files), `4,4,4,4`×4 (2 files)

**Canvas.Top** top values: `877`×4 (1 files), `109`×3 (1 files), `0`×3 (3 files), `117`×3 (2 files), `925`×3 (1 files), `411`×2 (1 files), `16`×2 (1 files), `153`×2 (2 files), `400`×2 (1 files), `79`×2 (1 files), `-264`×2 (1 files), `201`×2 (1 files), `61`×2 (1 files), `60`×2 (1 files), `193`×2 (1 files)

**FontSize** top values: `20`×8 (4 files), `18`×7 (3 files), `28`×7 (2 files), `22`×7 (6 files), `24`×7 (4 files), `36`×4 (2 files), `60`×4 (3 files), `30`×4 (4 files), `110`×4 (1 files), `25`×3 (3 files), `50`×3 (3 files), `100`×3 (3 files), `75`×3 (1 files), `19`×2 (2 files), `27.7`×2 (1 files)

| Root element | Width | Height | Files | Examples |
|---|---|---|---|---|
| Page | None | None | 229 | AR_Billboard.xaml, AR_HideSeekPickupActivation.xaml, AR_LootActivatio… |
| ResourceDictionary | None | None | 70 | SystemResources.xaml, Global_Brushes.xaml, Global_Colors.xaml, Global… |
| UserControl | None | None | 42 | ControllerButtonControl.xaml, DVRControls.xaml, HUD321Control.xaml, H… |
| Application | None | None | 4 | AnthemApp.xaml, App.xaml, EditorApp.xaml, UIEditorSandboxApp.xaml |
| HUDControl | None | None | 3 | HUDRivalsEverywhereControl.xaml, HUDSkillControl.xaml, HUDSkillTokenC… |
| Page | 192 | 108 | 2 | AR_Checkpoint.xaml, AR_FlagRush.xaml |
| EstateMenu | None | None | 2 | A_EstateMenu.xaml, A_GarageMenu.xaml |
| PauseMenuTiled | None | None | 2 | A_PauseMenu.xaml, A_PauseMenuInitialDrive.xaml |
| UserControl | 169.5 | 155 | 1 | TestControl.xaml |
| ARActivation | None | None | 1 | AR_Activation.xaml |
| Page | {Binding TargetWidth} | {Binding TargetHeight} | 1 | A_Billboard.xaml |
| PopupCarFilter | None | None | 1 | A_CarFilter.xaml |

What the recurring ones are:

| Number | What it is | Evidence |
|---|---|---|
| 1920 × 1080 | The UI's native page size. `A_Double_SceneWidth`/`A_Double_SceneHeight` (`Global_Sizes.xaml:55-56`, comment "this is the native resolution for the UI") feed `A_Style_ScreenSize` (60-63) and `A_Style_FrameworkElement_LayoutRoot` (65-85), which centres the page and scales it with `LayoutTransform ScaleTransform ScaleX/Y = PART_UIResolutionScaler.ScaleValue`. 141 files use the layout root directly; reach 244 files. `A_Telemetry.xaml:3-4` sets `WindowHeight/WindowWidth` from the same keys. 26 literal `1920` and 15 literal `1080` values bypass the keys (e.g. `AR_FlagRush.xaml:255,301,310,346`, `A_HideSeekAnnouncement.xaml:301`, `A_PreRace_Gantry.xaml:10`, `Global_KitParts.xaml:4897 MaxWidth="1920"`). | `Global_Sizes.xaml`, `magic.py` |
| `ScaleValue` / `AutoScaleValue` | Code-supplied scale on `PART_UIResolutionScaler` (`Global_DataSources.xaml:7`). 17 bindings to `ScaleValue`, 6 to `AutoScaleValue` (all in `A_NotificationLayer.xaml:762-821`). The value itself comes from code. | `grep Path=` |
| 540 | Half of 1080 (11 uses, 11 files: leaderboard/gantry/sell-sheet scenes) | `magic.py` |
| 192 × 108 | `AR_Checkpoint.xaml` and `AR_FlagRush.xaml` root `Page Width="192" Height="108"` (in-world panels at 1/10 page size) | root census |
| 78 / 72 / 120 / 152 | Scene padding: `A_Thickness_ScenePadding` 78, `_TiledScene` `72,72,72,120`, `_Opus` `78,120,78,152`, `_Opus_BottomAnchor` `78,120,78,102` (`Global_Sizes.xaml:88-91`) | `Global_Sizes.xaml` |
| 72,0,72,51 | `A_Thickness_Margin_ButtonBar` (`Shared_Bars.xaml:10`): where the button-hint bar sits on 206 screens | reach table |
| 37 | `A_Double_StatusContainer_Height` in `Controls/HUDAnnaControl.xaml:19`: height of the minimap's status chips (GPS / LINK row); `_Cutout` variant 42, `_MaxWidth` 200 (lines 20-21). Other 37s are unrelated (skill HUD `Value="37"` `HUDSkillControl.xaml:316,330`, `HUDSkillTokenControl.xaml:9 Margin="0,37,0,0"`, `CapHeight="37"` in `Shared_Rivals.xaml:221`). 23 occurrences in 14 files. | `grep 37` |
| 36 | `A_Double_HUDMiniLeaderboard_RowHeight` (`Shared_Hud.xaml:11`) and many HUD rows (101 occurrences in 53 files) | `magic.py` |
| 19.24 | `A_Double_FontSize_Minimum` (`Global_TextStyles.xaml:29`), default size of every base text style | reach table |
| -0.125 | `A_Double_LineAdjust_HorizonA/B/C` (`Global_TextStyles.xaml:15-17`); D/E/F are 0 | reach table |
| -8 | `A_SkewTransform_HUD_Italics_Angle` (`Shared_Hud.xaml:7`): the slant of HUD italics, reaches 21 HUD files | HUD table |
| 4096 | Not a XAML number (0 occurrences). It is the alignment of every entry's data in `UI.zip`: all 455 entries start on a 4096-byte boundary and all carry local extra field `0x1123`; all are deflate (method 8) (`scripts/align.py`). | `align.py` |

Root elements: 229 `Page` scenes and 42 `UserControl` controls set no `Width`/`Height` themselves; size comes from `A_Style_Page_Generic` (245 direct refs; the `AnthemApp.xaml` copy sets `Width`/`Height` to the scene keys, the `App.xaml` copy does not) and from the layout-root style inside.

## Type and naming census

### Global keys by type

| Type | Global keys | Direct refs to them | Unreferenced |
|---|---|---|---|
| Style | 1220 | 5811 | 151 |
| Color | 691 | 3231 | 134 |
| MappingConverter | 364 | 737 | 42 |
| ControlTemplate | 197 | 464 | 20 |
| Double | 179 | 526 | 16 |
| FZMaterialPresetRoundtangle | 110 | 408 | 10 |
| ImageSource | 94 | 114 | 1 |
| ColorAlias | 71 | 271 | 6 |
| OffsetKeyTime | 67 | 222 | 1 |
| CornerRadius | 52 | 117 | 3 |
| UIStoryboard | 48 | 60 | 25 |
| DataTemplate | 47 | 47 | 21 |
| MultiConverter | 45 | 147 | 10 |
| FZMaterialPresetGlassRoundtangle | 43 | 159 | 7 |
| Thickness | 42 | 84 | 7 |
| TimeSpan | 40 | 86 | 1 |
| Int32 | 28 | 107 | 1 |
| LinearTransformConverter | 26 | 39 | 4 |
| Storyboard | 22 | 32 | 1 |
| BitmapImage | 21 | 20 | 1 |
| Identifier64 | 21 | 356 | 0 |
| Duration | 21 | 134 | 0 |
| AutoScrollSettings | 20 | 93 | 2 |
| FZMaterialPresetRoundtangleStroke | 17 | 22 | 3 |
| KeyTime | 16 | 51 | 0 |
| FZMaterialPresetAcrylicPanel | 13 | 21 | 1 |
| UIPageTransitionManagerPreset | 12 | 184 | 0 |
| NumUnitConverter | 11 | 174 | 0 |
| LinearGradientBrush | 11 | 50 | 0 |
| SolidColorBrush | 10 | 62 | 0 |
| String | 8 | 33 | 1 |
| DoubleAnimationUsingKeyFrames | 8 | 0 | 8 |
| XPConverter | 7 | 26 | 0 |
| FZMaterialPreset | 7 | 166 | 0 |
| FZBooleanToVisibilityConverter | 6 | 858 | 0 |
| DropShadowEffect | 6 | 79 | 0 |
| UIPageTransition | 6 | 20 | 0 |
| Size | 6 | 12 | 1 |
| FZGeometry | 5 | 13 | 0 |
| StringVisConverter | 5 | 360 | 0 |
| WristbandConverter | 5 | 0 | 5 |
| FZMaterialPresetGlass | 5 | 19 | 1 |
| Margin | 4 | 2 | 2 |
| SkewTransform | 4 | 120 | 0 |
| GridLength | 4 | 37 | 1 |

### Naming prefixes

`A_` = Anthem (this game's UI set), `H_` = shared/Horizon-wide helpers, `PART_` = keys that code or templates look up by name (inferred from WPF's `PART_` convention and from `PART_UIResolutionScaler`, `PART_UISceneContext`, `PART_LayoutRoot`). The second token is the type.

| Prefix | Global keys |
|---|---|
| A_Style_ | 957 |
| A_Color_ | 653 |
| A_Converter_ | 254 |
| H_Style_ | 183 |
| A_ControlTemplate_ | 135 |
| A_Double_ | 131 |
| PART_A_ | 91 |
| A_BitmapImage_ | 88 |
| A_FZMaterialPresetRoundtangle_ | 78 |
| A_MappingConverter_ | 61 |
| H_Converter_ | 55 |
| H_Color_ | 40 |
| A_KeyTime_ | 40 |
| A_Template_ | 38 |
| A_Storyboard_ | 36 |
| A_Thickness_ | 33 |
| A_CornerRadius_ | 25 |
| H_CornerRadius_ | 24 |
| H_KeyTime_ | 24 |
| H_Template_ | 21 |
| H_GlassRoundtangle_ | 21 |
| H_TimeSpan_ | 20 |
| H_Roundtangle_ | 18 |
| H_BitmapImage_ | 16 |
| A_FZMaterialPresetGlassRoundtangle_ | 16 |
| H_Key_ | 16 |
| A_DataTemplate_ | 15 |
| A_Preset_ | 15 |
| A_Duration_ | 15 |
| A_TimeSpan_ | 15 |
| A_AutoScrollSettings_ | 14 |
| H_Wibble_ | 13 |
| A_FZMaterialPresetRoundtangleStroke_ | 12 |
| A_FZMaterialPresetAcrylicPanel_ | 12 |
| A_UIPageTransitionManagerPreset_ | 12 |
| A_NumUnitConverter_ | 11 |
| A_FZMaterialPresetGlass_ | 11 |
| A_Size_ | 11 |
| H_Storyboard_ | 9 |
| H_Run_ | 9 |

## Recipes

Concrete, value-only changes that follow from the tables. None of these have been tried in game unless stated.

| Goal | Change | File | Reach |
|---|---|---|---|
| Darker / lighter glass everywhere | `H_Color_Glass_Purple_20pc` (`#33000000`), `_40pc` (`#66000000`), `_60pc` (`#99000000`); `A_Color_ButtonBar_Background` aliases the 20pc one | `Global_Colors.xaml:55-61`, `Global_Theme_Default.xaml:333` | 247 / 188 / 15 files; button bar 231 |
| Matte text | `A_FZMaterialPreset_Glossy` `Reflectivity` 0.2 → 0 | `Global_Material.xaml:849` | 246 files, 30 HUD |
| One HUD text shadow | `A_Color_HUDDropShadow` + `A_DropShadowEffect_DefaultHud` (`BlurRadius`, `ShadowDepth`) | `Global_Theme_Default.xaml:7-13` | 35 HUD files (not the skill HUD's `A_DropShadowEffect_SkillsHud`; depth/blur not in `HUDMajorNotificationControl`, see [Effect knobs](#effect-knobs)) |
| Upright HUD text | `A_SkewTransform_HUD_Italics_Angle` -8 → 0 | `Shared_Hud.xaml:7` | 21 HUD files |
| Square or rounder panels | `A_CornerRadius_Outer_*` (8) and `A_CornerRadius_Inner_*` (4) families | `Global_Material.xaml:222-249` | 46 / 80 files (inline radii not affected) |
| Move the button-hint bar | `A_Thickness_Margin_ButtonBar` `72,0,72,51` | `Shared_Bars.xaml:10` | 206 files |
| Snappier button press | `A_Duration_Button_Select` 0.36 s | `Global_Timings.xaml:7` | 93 files |
| Recolour all accents | `H_Color_Primary_Yellow/Green/Pink/LightBlue` plus the literal repeats in the [colour census](#colour-value-census) | `Global_Colors.xaml:9-18` | 196 / 219 / 98 files (Yellow / Green / Pink) |

## Regenerating

From the repo root, with the stock archive extracted to `work/stock/UI` (Python standard library only):

```
python -I notes/knowledge/scripts/census.py work/stock/UI        # writes census.json next to the script
python -I notes/knowledge/scripts/analyze.py work/stock/UI <tsv_dir>
python -I notes/knowledge/scripts/magic.py work/stock/UI
python -I notes/knowledge/scripts/report.py                      # tables.md, tables_hud_local.md (KNOBS_TSV=<dir> also writes the HUD-local TSV)
python -I notes/knowledge/scripts/verify_stock.py                # extracted copy == media/UI.zip
python -I notes/knowledge/scripts/align.py                       # 4096 alignment / 0x1123 check of media/UI.zip
python -I notes/knowledge/scripts/strict_parse.py work/stock/UI  # which stock files are not strict XML
```

The scripts write their JSON next to themselves; copy them into a scratch folder under `work/` before running so nothing generated lands in `notes/`. Rerun after every game update and diff the TSVs.

## Fact-check notes

A second pass re-checked 40 claims in this file directly against `work/stock/UI` (byte-identical to `media/UI.zip`, `scripts/verify_stock.py`: 455 same, 0 diff), `mods/` and `data/global-knobs-all.tsv`, with separate scripts (regex counts with XML comments stripped, and an independent tag-span reach model). Confirmed as written: 386/69 file split; 11,614 keys, 27,177 StaticResource and 216 DynamicResource references (comments excluded); App.xaml lines 12-82 merging 64 dictionaries and AnthemApp's two missing entries; per-dictionary key and type counts for `Global_Colors` (250 = 214 Color + 36 ColorAlias) and `Global_Theme_Default` (430); the theme table (76/124/79/93 changed values, Tritanopia 427 keys); every line number spot-checked in the lookup-order section except one (below); the 10 duplicate keys and 9 keys defined nowhere; 61 `Dynamic` keys with 153 definitions; 530 numeric `CapHeight` attributes; 238 `OffsetKeyTime` and 208 `ColorAlias` definitions; Style counts 1,220 / 957 / 183 and 5,811 style references; the literal 1920 (26 attributes in 18 files) and 1080 (15 in 11) counts; `A_FZMaterialPreset_FlatPanel_Base` 74 `BasedOn` of 108 refs; `A_DropShadowEffect_DefaultHud` 54 refs in 30 files; direct refs of `H_Color_Primary_White` 664 (159), `H_Color_Primary_Yellow` 232 (92, 33 in HUD files), `A_SkewTransform_HUD_Italics` 49 (24); reach of `A_SkewTransform_HUD_Italics_Angle` (25 files, 21 HUD), `A_Thickness_Margin_ButtonBar` (206), `A_CornerRadius_ConsoleButtonBarBackground_All` (207), `A_Duration_Button_Select` (93), `A_CornerRadius_Outer_All` (46), `H_Color_Glass_Purple_40pc` (188) and `_60pc` (15). Other reach figures agree with the independent model within a few files (for example `A_Double_SceneWidth` 244 vs 240, `A_FZMaterialPreset_Glossy` 246 vs 248, `A_CornerRadius_Inner_All` 80 vs 82); the differences come from model details (duplicate-key handling), not from missing files.

Corrected in place:
- Non-strict files: 23 is 22 `.xaml` + 1 `.xml`; the XAML ones are 2 controls, 4 resource dictionaries and 16 scenes (was "14 scenes"); `HUDRewardRevealsControl.xaml` and the debug map include added.
- 3,705 is a count of definitions; distinct keys are 3,695. Zero-reference count 499 includes the 10 shadowed duplicate definitions (489 live).
- `{Roundtangle}`: 156 uses (145 with arguments + 11 bare). `{Loc}`/`{local:Loc}`: 2,449, not 2,446.
- `Shared_AuctionHouse.xaml:162` is line 163.
- The stock MiniLeaderboard control uses the row-height key 25 times, not only at the 6 lines listed.
- DynamicResource table: 132 keys and 206 sites (the 216 total includes the 10 `x:Static` references the text said were left out). "214 of 216 inside keyed resources" recounts as 213 (marked unverified).
- Theme key sets: Tritanopia has 427 keys, not 430.
- Inline radii: 198 inline extensions, of which 166 set `CornerRadius` (5 through `H_CornerRadius_All_*` keys); the old text implied every one carries its own radius.
- `A_Visibility_ShowForHighContrastOnly` reads are 8 element attributes, 1 style setter and 1 DataTrigger, not "10 elements".
- Yellow/green literal repeats: 15 yellow and 20 green keys repeat the literal; the other 9 and 7 are aliases (the old text counted aliases as literals).
- The "no definition in reach" table header said "defined nowhere", but most rows are Tombola or element-tree keys that are defined.
- Recipe line range `Global_Colors.xaml:8-18` is 9-18.

Gaps filled: `HUDMajorNotificationControl.xaml:154` redefines `A_DropShadowEffect_DefaultHud` locally and `A_DropShadowEffect_SkillsHud` uses a literal colour (both escape a global shadow edit); Silver and Neon still contain 15/19 stock yellow/green literals.

### Opportunities from the first pass, checked

| Idea | Verdict |
|---|---|
| One shared HUD drop shadow (`Global_Theme_Default.xaml:7-13`) | Numbers hold (54 refs / 30 files, 35 HUD files). Add: the skill HUD (`A_DropShadowEffect_SkillsHud`, literal colour) and the major notification (local copy, depth 3) do not follow a depth/blur change. `Global_Theme_Default.xaml` is already shipped by every DarkMode theme, so the edit goes into each theme's copy. |
| Dark glass from the high-contrast backings (`A_Visibility_ShowForHighContrastOnly`) | Counts hold (10 refs, 10 files, 5 HUD; `A_Color_HUDAnna_CommandGlassPanel` `#00000000` at `Global_Theme_Default.xaml:405`, `#CC2E2E2E` in HighContrast line 284). But our `VCCC-Minimap` ships its own `Controls/HUDAnnaControl.xaml` (in `mediapc/UI.zip`), which no longer contains the history-item backing (0 references to the key), so the ForzaLink history part does nothing while that mod is installed. The style setter (`Shared_EventBlueprints.xaml:386`), `Shared_ForzaEvents.xaml:507` and 3 scenes (`A_EliminatorAnnouncement.xaml:424`, `A_InGameAnnouncement.xaml:364`, `A_PostRaceBucketListStarsWithInput.xaml:237`) would also change. |
| Matte text (`A_FZMaterialPreset_Glossy`, `Global_Material.xaml:849-852`) | Holds: Preset setter at `Global_TextStyles.xaml:63,70,77,84,91,98` (styles HorizonA-F at 59-94), 7 refs in 2 files. Visual effect of `Reflectivity` is (inferred). `Global_Material.xaml` is shipped by every DarkMode theme. |
| Upright HUD text (`Shared_Hud.xaml:7`, -8) | Holds (feeds `A_SkewTransform_HUD_Italics`, 49 refs / 24 files; 21 HUD files reached). No mod ships `Shared_Hud.xaml` yet. |
| Glass darkness dial (`Global_Colors.xaml:55-61`) | Holds; none of our theme copies changes the three values (all still `#33/#66/#99000000`). |
| Button-hint bar (3 keys) | Holds: margin used at `Shared_Bars.xaml:647`, `Shared_MultiplayerLobby.xaml:102,173`, `A_Map.xaml:726`; radius at `Global_DefaultStyles.xaml:17` and `Global_Material.xaml:321`; colour setter at `Global_DefaultStyles.xaml:22`. |
| Full-width menus via `A_Double_SceneWidth` | Refs confirmed (`Global_Sizes.xaml:61`, `A_Telemetry.xaml:4`, `A_BucketListWaitForFinish.xaml:39`, `A_FestivalPassScene.xaml:6648`, `AnthemApp.xaml:87`); 26 literal 1920s confirmed (`A_HideSeekAnnouncement.xaml:301`, `Global_KitParts.xaml:4897`, 4 in `AR_FlagRush.xaml`). The page box is also scaled by `ScaleValue` from `PART_UIResolutionScaler` (`Global_Sizes.xaml:74-79`), set by game code, so the outcome is (unverified). Low confidence stands. |
| Per-screen override via root `*.Resources` | Holds (stock examples verified above). |
| Snappier button press (`Global_Timings.xaml:7`) | Holds: only key in the file, reach 93 files; no mod redefines it (several DarkMode files reference it). |
| Accent literal repeats | Corrected: 15 yellow and 20 green literal repeats (not 24/27); see [Colour value census](#colour-value-census). |
| Square/rounder panels (`Global_Material.xaml:222-249`) | Holds for 46/80 files; Outer is 7 keys (value 8), Inner 4 keys (value 4). None of the 198 inline radii use these keys. |
| Material change through `A_FZMaterialPreset_FlatPanel_Base` (`Global_Material.xaml:216`) | 74 `BasedOn` of 108 refs confirmed. Which properties the base type accepts is known only from stock use (`Reflectivity`, `ReflectionTextureType`, `AlphaMode` appear on plain `FZMaterialPreset` keys); the effect across 277 files is untested, so treat as high risk. |
