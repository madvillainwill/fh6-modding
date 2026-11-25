# FH6 UI toolkit: what the game's XAML supports

A reference for building UI mods from stock evidence. Everything below was counted over the stock UI
archive (`media/UI.zip`, extracted: 386 `.xaml` + 69 `.xml`) with comments stripped, plus
`media/UI/Fonts.zip` and `media/UI/Effects.zip`. Paths are relative to the extracted `UI.zip` root unless
they start with `media/`. Line numbers are 1-based. "(guess)" marks anything not proven by a stock file
or an in-game test.

Counting method: a tolerant tag/attribute tokenizer (the game's XAML is not strict XML; at least
`Controls/HUDMiniLeaderboardControl.xaml` has a missing space near line 1576). 1,423 comments were removed
before counting. Generated tables are in the appendix (section A).

Contents
1. Loading model and resource scopes
2. Namespaces and prefixes
3. Element families
4. FZMaterial (the drawing primitive)
5. Text: FZTextBlock, FZRun, FastTextBlock, fonts
6. Effects
7. Triggers and events
8. Storyboards, keyframes, easing
9. Markup extensions
10. Converters
11. Attached helpers
12. 3D: ZPanel
13. Limits learned in game (from my notes)
14. Cookbook: patterns that work
15. Patterns to avoid
A. Generated tables

---

## 1. Loading model and resource scopes

| Fact | Evidence |
|---|---|
| Two app roots merge the global dictionaries: `AnthemApp.xaml` (62 `ResourceDictionary Source=`) and `App.xaml` (64). | `grep -c "ResourceDictionary Source"` on both files |
| Merge order in `AnthemApp.xaml`: DataSources, Colors, Theme_Default, Converters, Sizes, Brushes, Transitions, Material, TextStyles, Timings, Textures, KitParts, Controls, Transforms, DefaultStyles (lines 15-29), then the `Shared_*.xaml` files (e.g. `Shared_Hud.xaml` at line 47). A key used with `StaticResource` must be defined earlier in this order or locally. | `AnthemApp.xaml:15-47` |
| Root element types: 234 `<Page>`, 70 `<ResourceDictionary>`, 43 `<UserControl>`, 4 `<Application>`, 3 `<local:HUDControl>`, plus 32 files with a scene-specific root (`<EstateMenu>` x2, `<PauseMenuTiled>` x2, `<CarSelect>`, `<ARActivation>`, ...). | root-tag count over all 386 files (first non-comment element) |
| `Controls/` holds 46 files, all with an `x:Class`. 40 are `x:Class="ForzaUI.HUD*Control"` (e.g. `HUDAnnaControl`, `HUDSpeedometerControl`, `HUDProximityRadarControl`): 37 with a `<UserControl>` root and 3 with `<local:HUDControl>` (`HUDRivalsEverywhereControl`, `HUDSkillControl`, `HUDSkillTokenControl`). The other 6 are `ControllerButtonControl`, `DVRControls`, `NetworkCountdownControl`, `NotificationPopupControl`, `PlayerListControl`, `TestControl`. The code-behind class is fixed, so you can restyle and rearrange the XAML but not add data (guess: there is no XAML way to add a data property). | `Controls/*.xaml` `x:Class` and root tag |
| Key prefixes (comments stripped): 9,708 `x:Key="A_..."`, 1,005 `H_...`, 554 `PART_...` (9,714 / 1,007 / 557 if commented-out keys are counted too). `PART_` keys/names are looked up by code (guessed from the WPF convention and names such as `PART_UISceneContext`, `PART_LayoutRoot`): keep them. | key-prefix count |
| Theme files are almost all colours: `Global_Theme_Default.xaml` has 430 keys = 393 `<Color>`, 26 `<ColorAlias>`, 4 `<DropShadowEffect>`, 2 `<Double>`, 2 `<String>`, 1 `<Visibility>`, 1 `<Boolean>`, 1 `<MappingConverter>`. The four colour-blind/high-contrast themes have 428-431 keys with the same names. Restyling colour = editing these keys, not the controls. | `Resources/Anthem/Global_Theme_*.xaml` |
| Global dictionary sizes (x:Key count / lines): Colors 250/403, Converters 128/713, KitParts 217/5009, Material 188/1233, Controls 112/2441, TextStyles 57/232, Transitions 109/717, Textures 78/107, Sizes 37/118. | per-file count |
| `Global_Material.xaml` keyed resources: 52 Style, 48 `FZMaterialPresetRoundtangle`, 35 `FZMaterialPresetGlassRoundtangle`, 18 CornerRadius, 10 `FZMaterialPresetAcrylicPanel`, 6 `FZMaterialPreset`, 5 `FZMaterialPresetGlass`, 3 `FZMaterialPresetRoundtangleStroke`, 4 `Double`, 1 each `MotionBlurEffect`, `FZMaterialPresetAlphaOnly`, `FZMaterialPresetScreenBlur`, `FZMaterialPresetPauseBackground`, `FZGeometry`, `Color`, `MappingConverter`. | keyed-element count |

Texture paths come in three spellings, all used by stock: `/ForzaUI;component/Textures/Anthem/...png`
(maps to `media/UI/Textures/Anthem.zip`, stored as `.swatchbin`; e.g. `TextureMaskGradients/Diagonal_Gradient.swatchbin`
is referenced as `.../TextureMaskGradients/Diagonal_Gradient.png` in `Resources/Anthem/Global_DefaultStyles.xaml:281`),
`game:\media\UI\Textures\...` (`Controls/HUD321Control.xaml:125`) and bare `Textures\Data_Bound\...`
(`Resources/Anthem/Shared_Bars.xaml:485`).

## 2. Namespaces and prefixes

| Declaration | files |
|---|---:|
| `xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"` | 386 |
| `xmlns:System="clr-namespace:System;assembly=mscorlib"` | 307 |
| `xmlns:mc=".../markup-compatibility/2006"` | 281 |
| `xmlns:d="http://schemas.microsoft.com/expression/blend/2008"` | 277 |
| `xmlns:local="clr-namespace:ForzaUI"` | 241 |
| `xmlns:local="clr-namespace:ForzaUI;assembly="` | 113 |
| `xmlns:ed="http://schemas.microsoft.com/expression/2010/drawing"` (only `ed:Arc`, 2 uses) | 15 |
| `xmlns:devonly="http://schemas.playground-games.com/xaml/devonly"` | 6 |
| `xmlns:ForzaUI="clr-namespace:ForzaUI;assembly="` | 4 |
| `xmlns:ForzaUI_Controls="clr-namespace:ForzaUI.Controls"` (only `StoryboardController`) | 2 |
| `xmlns:Dynamic`, `xmlns:Controls`, `xmlns:ForzaUI` (single files) | 1 each |

**The default namespace resolves ForzaUI types too.** The same classes appear both prefixed and bare:
`local:FZMaterial` 2,188 vs `FZMaterial` 1,010; `local:FZTextBlock` 1,275 vs `FZTextBlock` 884;
`local:MappingConverter` 607 vs `MappingConverter` 491; `local:UIStoryboard` 322 vs `UIStoryboard` 125
(appendix A1). Either spelling works in stock; pick one per file for readability.

Extension spellings are equally loose: `{x:Static}` 3,926 and `{Static}` 346; `{x:Type}` 1,928 and `{Type}` 635;
`{x:Null}` 419 and `{Null}` 110; `{local:Loc}` 1,701 and `{Loc}` 740. Even typos parse in stock
(`{locacl:Loc ...}` 9x in `Resources/Anthem/Shared_Leaderboard.xaml:438`, `{local.Loc ...}` in
`Controls/HUDMajorNotificationControl.xaml:197`, `FontFamily="Horzion_A"` x2) - the parser is lenient, so a
typo in a mod may fail silently rather than crash (guess).

## 3. Element families

478 distinct tag spellings, 410 distinct local names (full table: A1). Grouped highlights:

| Family | Types (count of occurrences) |
|---|---|
| Layout (WPF) | Grid 2,513, StackPanel 1,284, DockPanel 586, Decorator 1,140+2, Canvas 70, Viewbox 85, UniformGrid 51, WrapPanel 14, Border 262, ScrollViewer 16, ItemsControl 46, ContentControl 1,030, ContentPresenter 191, Control 904+1 |
| Forza drawing | FZMaterial 3,198, FZMaterialGlassCapture 110, FZGeometry 13, FZMaterialUVMap 9, FZMediaElement 10, MediaElement 7 |
| Forza text | FZTextBlock 2,159 (+2 `devonly:`), FZRun 90, FastTextBlock 45, ScrollingTextBlock 1, ChatTextBlock 1, FZTextBox 1, TextBlock 41 |
| Forza controls | FZButton 284, CommonListBox 89, WrapListBox 62, SpinnerControl 60, StrokeHighlightControl 57, ControllerButtonControl 130, ControllerButtonPanel 104, PlayerBarControl 68, FZScrollViewer 20, ItemsSelector 8, FZTabButtonsSelector 29, PageInputHandler 88, UIPageTransitionManager 188 |
| WPF shapes | Rectangle 42, Path 77, Ellipse 4, Line 9, `ed:Arc` 2 |
| Brushes | LinearGradientBrush 38, ImageBrush 36, SolidColorBrush 34 (no RadialGradientBrush anywhere: 0) |
| Map | MapViewControllerTrackingMiniMap, MapViewControllerTrackingMiniMapAnchoring, MapViewControllerWindowed (10), MapViewControllerInteractive (2), MapCustomRenderElement (17) |
| Data | DynamicDataSource 104, DynamicDataItem 269, MappingConverter 1,098, MappingConverterEntry 4,670, MultiConverter 95, MultiConverterEntry 182 |

## 4. FZMaterial (the drawing primitive)

`FZMaterial` draws a rectangle (optionally textured) through a material preset. It is the panel, icon,
glow, stroke, glass and blur primitive of the whole UI.

### 4.1 FZMaterial properties seen in stock (attribute counts over 3,198 elements)

`Style` 1,730, `Color` 1,052, `ImageSource` 710, `Preset` 549, `Opacity` 200, `Stretch` 169
(`Uniform` 87, `UniformToFill` 13, `Fill` 4 on `local:` spelling), `ImageSourceNoPreload` 121,
`GreedyMeasure` 60, `GetSizeFromTexture` 35, `ClipToBounds` 26, `CaptureSubgraph` 22, `Effect` 7, `Data` 7,
`StretchDirection` 6. Also present: `OpacityMask`, `TextureWrap`, `ImageTransform`, `PlaceholderColor`,
`ShouldWaitForImageSource`, `RenderTransform`, `RenderTransformOrigin`, and the attached helpers of section 11.

| Property | What it does (evidence) |
|---|---|
| `Color` | Tint / fill colour (ARGB). `Color="#00000000"` + `OpacityMask` is how the minimap mask layer is drawn (`Controls/HUDAnnaControl.xaml:386-388`). Animatable: `(local:FZMaterial.Color)` 14 storyboard targets. |
| `ImageSource` / `ImageSourceNoPreload` | Texture. `NoPreload` used for rarely shown art (`Resources/Anthem/Shared_Hud.xaml:804`). |
| `Preset` | Material preset object (section 4.2). Can be a `StaticResource`, an inline markup preset (`{Roundtangle CornerRadius=9}`), a property element, or a `Binding` through a converter (`{Binding Rarity, Converter={StaticResource A_Converter_RarityToPreset}}`, 2x). |
| `CaptureSubgraph="True"` | Renders the children into an offscreen layer so masks/effects apply to the whole group (guessed from use): the minimap is `FZMaterial CaptureSubgraph` > `FZMaterial Style=A_Style_FZMaterial_MapOpacity` (OpacityMask) > map (`Controls/HUDAnnaControl.xaml:1644-1648`). 22 attribute uses (19 `True` on `local:FZMaterial`, 1 `True` and 2 `False` on bare `FZMaterial`) plus 7 `Setter Property="CaptureSubgraph"`. |
| `OpacityMask` | ImageBrush or LinearGradientBrush mask. See 4.6. |
| `TextureWrap="True"` + `ImageTransform` | Tiles the texture; `ImageTransform` (a Transform/TransformGroup) scales or scrolls it. Animated scroll: `Resources/Anthem/Shared_Hud.xaml:797-821` (`TranslateTransform.X` 0 to 17 over 20 s, `RepeatBehavior="Forever"`). 17 `ImageTransform` uses. |
| `GetSizeFromTexture="True"` | Element takes the texture's pixel size (`Controls/HUD321Control.xaml:136`). |
| `Effect` | Any effect from section 6 (`{StaticResource A_DropShadowEffect_DefaultHud}`, or a TextureMaskEffect property element). |

### 4.2 Preset classes (element form) and every property seen

| Preset class | occurrences | properties seen (count) |
|---|---:|---|
| `FZMaterialPresetRoundtangle` | 289 | CornerRadius 189, BasedOn 149, GradientColorB 84, GradientColorA 82, GradientAngle 65, Softness 32, AlphaMode 30, Unlit 18, Saturation 12, Reflectivity 2, SpecularBrightness 2, SpecularPower 2 |
| `FZMaterialPresetRoundtangleStroke` | 65 | Thickness 59, CornerRadius 47, BasedOn 24, GradientColorA/B 7, GradientAngle 5, AlphaMode 2, Softness 1, Saturation 1 |
| `FZMaterialPresetGlassRoundtangle` | 60 | CornerRadius 54, BlurAmount 33, BasedOn 31, GlassColor 4, DepthTest 1 |
| `FZMaterialPreset` | 15 | DepthTest 5, AlphaMode 5, Reflectivity 2, ReflectionTextureType 1, Unlit 1 |
| `FZMaterialPresetAcrylicPanel` | 13 | Reflectivity 11, BasedOn 11, NormalDepth 10, GlassColor 9, EdgeColor 9, BlurAmount 9, FrontEdgeTransparency 8, SubsurfaceSize 8, SubsurfaceIntensity 8, ReflectionTextureType 7, SideReflectionIntensity 7, EdgeEmission 7, GlassEmission 6, RearTransparency 5, Depth 4, OuterEdgeTransparency 2 |
| `FZMaterialPresetRadialBar` | 10 | BarWidth 9, BackgroundColor 9, Ratio 9, TargetRatio 6, ShadowIntensity 6, TipGlowFade 6, AngleAmount 6, InnerRingPosition 5, BasedOn 4 |
| `FZMaterialPresetSelfShadow` | 10 | Softness 10, CornerRadius 5 |
| `FZMaterialPresetGlass` | 8 | BlurAmount 8, AlphaMode 2, GlassColor 2, HighQuality 1 |
| `FZMaterialPresetGlassRoundtangleStroke` | 5 | CornerRadius 5, Thickness 5, BlurAmount 2 |
| `FZMaterialPresetDistanceField` | 3 | AlphaMode 2, BasedOn 2, PxRange 1, StrokeColor 1, StrokeStart 1, StrokeEnd 1, GlowColor 1, GlowRange 1, GlowAdditive 1 |
| `FZMaterialPresetAnalogNeedle` | 2 | BlurAmount 2 (`{Binding NeedleBlur}`) |
| `FZMaterialPresetAlphaOnly` | 2 | AlphaMode 1 |
| `FZMaterialPresetHDR` | 2 | BrightnessScale 2, Unlit 2, CornerRadius 1 |
| `FZMaterialPresetAnalogGauge` / `FZMaterialPresetDigitalGauge` | 1 / 1 | RedLineAmount, SmallDash, LargeDash (no colour property) |
| `FZMaterialPresetLoadingSpinner` | 1 | DotRadius, OrbitRadius |
| `FZMaterialPresetScreenBlur` | 1 | AlphaMode (`Clear`), BlurColor |
| `FZMaterialPresetPauseBackground` | 1 | MaskTexture (`Game:\Media\UI\Textures\Data_Bound\BackgroundMasks\Mask.tga`, `Resources/Anthem/Global_Material.xaml:645-647`) |
| `FZMaterialPresetStencilHighlight` | 1 | StencilRef/InteriorColor/EdgeColor and 1-3 suffixed copies (`Resources/Anthem/Shared_Hud.xaml:877`) |
| `FZMaterialPresetScreenShadow` | 1 | BlurAmount, Intensity (`Scenes/Anthem/A_ScreenShadow.xaml:12`) |

Enumerated values seen:

| Property | values (count) |
|---|---|
| `BlurAmount` | `High`, `Medium`, `Low` only (GlassRoundtangle element: High 19, Low 6, Medium 5; markup GlassRoundtangle: High 8, Low 6, Medium 2) |
| `AlphaMode` | `Additive` (most), `MultiplyInvColorOnly`, `Normal`, `MultSrcAlpha`, `MultiplyInv`, `Multiply`, `Cutout`, `Clear` |
| `ReflectionTextureType` | `Sharp` (`Global_Material.xaml:677`) |
| `GradientAngle` | 90, -90, 0 (markup and element) |
| `Softness` | 4 to 250 (`A_FZMaterialPresetRoundtangle_Vignette` = 250, `Global_Material.xaml:655`) |

### 4.3 Inline preset markup (markup-extension form)

| Markup head | uses | named parameters seen | example |
|---|---:|---|---|
| `{Roundtangle ...}` | 156 | CornerRadius 135, Softness 8, GradientAngle 7, GradientColorA 6, GradientColorB 6, AlphaMode 4, Saturation 2, BasedOn 1 | `{Roundtangle GradientAngle=-90, GradientColorA=#ffff, GradientColorB=#0fff}`; `{Roundtangle AlphaMode=Additive, CornerRadius=40, Softness=40}` |
| `{GlassRoundtangle ...}` | 22 | BlurAmount 16, CornerRadius 15, BasedOn 5 | `{GlassRoundtangle BlurAmount=High, CornerRadius=16}` (`Resources/Anthem/Shared_CarLabel.xaml:1040`) |
| `{RoundtangleStroke ...}` | 20 | Thickness 20, CornerRadius 16 | `{RoundtangleStroke CornerRadius=28, Thickness=6}` (`Scenes/Anthem/A_BatchRewardsPopup.xaml:137`) |
| `{FZMaterialPresetGlass ...}` | 8 | BlurAmount 8 | `{FZMaterialPresetGlass BlurAmount=Medium}` (`Controls/HUDMiniLeaderboardControl.xaml:43`) |
| `{FZMaterialPresetRoundtangle ...}` | 1 | CornerRadius | `Scenes/Anthem/A_PropPlacementHud.xaml:174` |
| `{CornerRadius ...}` (nested) | 31 | BottomLeft 24, TopLeft 19, BottomRight 12, TopRight 7 | `{Roundtangle CornerRadius={CornerRadius TopLeft=16, BottomLeft=16}}` |

`CornerRadius` also accepts a single number (`CornerRadius=9`), a resource (`{StaticResource H_CornerRadius_All_2px}`),
or a four-value string in element form (`<CornerRadius x:Key="H_CornerRadius_All_6px">6,6,6,6</CornerRadius>`,
`Controls/HUDHideSeekCompassControl.xaml:24`). Gradient colours accept short hex (`#ffff`, `#0fff`).

### 4.4 Glass

- `FZMaterialGlassCapture` (110 uses: 65 `local:` + 45 bare) captures what is behind for glass presets to blur
  (guessed from name and placement; project note: the pause screen's capture sits in the screen background,
  so tile glass shows the blurred world).
- Glass presets: `FZMaterialPresetGlass` (BlurAmount, GlassColor, `HighQuality="True"` once at
  `Resources/Anthem/Global_Material.xaml:639`), `FZMaterialPresetGlassRoundtangle`, `FZMaterialPresetGlassRoundtangleStroke`,
  `FZMaterialPresetAcrylicPanel` (3D acrylic slab: Depth, edge colour, reflections; used by 5 styles,
  e.g. `A_FZMaterialPresetAcrylicPanel_TitleBlock`, `Global_Material.xaml:683`).
- Keyed glass presets in `Global_Material.xaml`: `A_FZMaterialPresetGlass_Low/Standard/High` (Low/Medium/High),
  `..._ScreenBlurMedium` / `..._ScreenBlurHigh` (`AlphaMode="Clear"`, GlassColor `#ffd0d0d0`), and 21
  `H_GlassRoundtangle_*` corner/blur variants (e.g. `H_GlassRoundtangle_Medium_4px_TopOnly`).

### 4.5 Special presets worth knowing

| Preset | What it gives | Evidence |
|---|---|---|
| `FZMaterialPresetRadialBar` | A ring/arc progress bar drawn on a texture: `Ratio` (fill 0-1, bindable), `TargetRatio`, `BarWidth`, `InnerRingPosition`, `BackgroundColor`, `TipGlowFade` (bindable to HUD data), `ShadowIntensity`, `AngleAmount`. `Preset.Ratio` and `Preset.BackgroundColor` are animatable. | `Controls/HUDHideSeekCompassControl.xaml:17-21, 137-141`; `Controls/HUDSkillTokenControl.xaml:615-617`; `Resources/Anthem/Shared_OptionsScreens.xaml:75` |
| `FZMaterialPresetDistanceField` | Signed-distance-field texture rendering with an outline band (`StrokeColor`, `StrokeStart`, `StrokeEnd`) and glow (`GlowColor`, `GlowRange`, `GlowAdditive`), `PxRange`. StrokeStart/End are animatable. Needs an SDF texture (the 3-2-1 digits `Horizon_C_x003N.png`). | `Controls/HUD321Control.xaml:120-142, 236-262, 53-58` |
| `FZMaterialPresetSelfShadow` | Soft drop shadow box (`Softness`, `CornerRadius`) - drawn as its own element under a panel, with negative margin. | `Resources/Anthem/Global_Controls.xaml:55-70` (Softness 30, Margin -10) |
| `FZMaterialPresetRoundtangle Softness=` | Feathered edges. `Softness="250"` = full vignette; `AlphaMode="Multiply" Softness="40" Unlit="True"` white = soft edge fader over content. | `Global_Material.xaml:654-659`; `Resources/Anthem/Shared_ClubNoticeboard.xaml:22-34` |
| `Saturation="0"` on Roundtangle | Greyscale of the textured fill. | `Resources/Anthem/Shared_RewardPreview.xaml:161-176`; `Shared_TiledMenus.xaml:452` |
| `FZMaterialPresetLoadingSpinner` | Code-drawn dot spinner (DotRadius, OrbitRadius). | `Resources/Anthem/Global_Controls.xaml:384` |
| `FZMaterialPresetAnalogGauge` / `AnalogNeedle` / `DigitalGauge` | Speedometer arc/ticks/needle drawn by code; only RedLineAmount/SmallDash/LargeDash/BlurAmount exposed - no colours. | `Controls/HUDSpeedometerControl.xaml:1643, 1760, 1840, 2131` |

Animatable preset sub-properties proven in stock storyboards: `(local:FZMaterial.Preset)` (swap whole preset,
3x, ObjectAnimation), `(local:FZMaterial.Preset).(GradientColorB)` 2, `Preset.Ratio` 2, `Preset.BackgroundColor` 2,
`Preset.Softness` 1, `(FZMaterial.Preset).(FZMaterialPresetDistanceField.StrokeStart|StrokeEnd)` 1 each (A8).

### 4.6 Masks: OpacityMask and TextureMaskEffect

Stock assigns real opacity masks 23 times in 12 files: 3 `OpacityMask="..."` attributes, 13 `<X.OpacityMask>` property
elements and 7 `Setter Property="OpacityMask"` (6 in `HUDAnnaControl.xaml`, 1 in `A_FestivalPassScene.xaml:2595`).
47 lines mention "OpacityMask" in total (the rest are closing tags and brush keys/file names containing the word).

| Where | Mask brush |
|---|---|
| Minimap (`Controls/HUDAnnaControl.xaml:379-427`, applied at 1646 inside a `CaptureSubgraph` FZMaterial) | `ImageBrush` of `HUD/ANNA/Minimap_OpacityMask*.png` (six brushes at 379-384: a default Setter at 388 plus 5 MultiDataTriggers on `CanShowDestination`/`DestinationDistance`, `IsAutoDrive`, `IsAnnaVisible`/`IsQuickChatVisible`) |
| `Controls/HUDActivationControl.xaml:270-275` (Decorator) | `LinearGradientBrush StartPoint="0,0.5" EndPoint="1,0.5"`, White at 0.8 to Transparent at 1. Note: this Decorator has `Visibility="{StaticResource A_Visibility_ShowForHighContrastOnly}"` (line 269), so it is only drawn in high-contrast mode |
| `Controls/HUDRewardRevealsControl.xaml:907-917` (FZMaterial) | LinearGradientBrush whose stop Offsets are bound through `MathOperationConverter Add/Subtract` (moving sheen) |
| `Resources/Anthem/Shared_PanelStarRewards.xaml:316` (`UIElement.OpacityMask` on a Grid) | ImageBrush `Star_Full.png` |
| `Scenes/Anthem/A_EliminatorAnnouncement.xaml:451` | `OpacityMask="{StaticResource A_Brush_AnimatedContentOpacityMask}"` (ImageBrush) |
| `Scenes/Anthem/A_CampaignCollectionItems.xaml:491`, `A_CampaignSlotMenu.xaml:623`, `A_ContentHighlightSheet.xaml:156`, `A_FestivalPassScene.xaml` (4 places), `A_HorizonOpenMenu.xaml:595`, `A_PostRaceEventResults.xaml` (4), `A_PostRaceFinishLine.xaml:475` | property-element masks on Grid/Decorator/FZMaterial |

Mask textures in `media/UI/Textures/Anthem.zip` (1,555 entries; names containing "mask", 34): `HUD/ANNA/Minimap_OpacityMask*.swatchbin` (6),
`HUD/ANNA/List_Item_Mask_*` (11), `TextureMaskGradients/{Diagonal_Gradient, Vertical_Gradient, Major_mask, Minor_mask, Rank_bar_Mask}`,
`Highlights/SheenMask`, `Infographics/*Mask` (6), `HUD/AmbientChallengeMedals/{Medal,Star}_Mask`, `Paintshop/{Layer_Mask_Icon,tool_mask}`,
`A_Photomode_Reticle_Glassmask`. The six minimap masks are BC7 (swatchbin format u32 at 0x74 = 9): stock 300x300
(`hires/Anthem.zip`: 600x600); the copies shipped in `mods/VCCC-Minimap/mediapc/UI/Textures/{Anthem,HiRes/Anthem}/HUD/ANNA/`
are already redrawn at 400x380 / 800x760.

`TextureMaskEffect` (11 uses, compiled shader present in `media/UI/Effects.zip` as `TextureMaskEffect.bin.dx11/.dx12`):
`Texture` (shape brush), `Mask` (gradient brush), `FadeInStart`, `FadeInEnd`, `FadeOutStart`, `FadeOutEnd`, `Color`.
The four Fade values are bindable and animatable (`(UIElement.Effect).(FadeInStart)` etc., 6 each) and drive
gradient wipes/sheens (`Controls/HUDRaceVersusControl.xaml:86-100, 315-331`; `Resources/Anthem/Shared_Infographics.xaml:457-469`).
Semantics (guess): pixels whose mask value lies between FadeInStart..FadeInEnd ramp in and between
FadeOutStart..FadeOutEnd ramp out.

## 5. Text: FZTextBlock, FZRun, FastTextBlock, fonts

### 5.1 FZTextBlock properties (2,159 elements; counts merged over both spellings)

| Property | uses | notes / evidence |
|---|---:|---|
| `Text` | 1,800 | string, Binding, `{Loc Table.IDS_Key}`, or `MultiStringFormatter.Output` |
| `Color` | 620 | text colour (not `Foreground`); animatable as `(local:FZTextBlock.Color)` 7 + `(FZTextBlock.Color)` 6 |
| `CapHeight` | 545 | size in UI units measured as capital-letter height; values 0-200 seen, most common 18 (65), 16 (26), 20 (25); also bound (`SubtitlesFontCapHeight`) and `DynamicResource` |
| `FontFamily` | 506 | see 5.3 |
| `TextAlignment` | 162 | |
| `MarkupConverter` | 150 | inline markup (5.2) |
| `TextWrapping` | 138 | `Wrap` 67, `NoWrap` 17, `WrapWithOverflow` 7 (local spelling) |
| `Stretch` | 84 | `None`, `Uniform`, `UniformToFill` - the text scales into its box like an image |
| `FontSize` | 69 | alternative to CapHeight (inline test scene uses FontSize 75) |
| `AutoScroll` | 50 | marquee for long text: an `AutoScrollSettings` resource (`ScrollSeparation`, `ScrollOrientation`, `Speed`, `InitialPause`; `Resources/Anthem/Global_KitParts.xaml:15-19`) |
| `LineAdjust` | 42 | line spacing tweak, negative values -0.2..-0.75 |
| `Effect` | 42 | `A_DropShadowEffect_DefaultHud` 18, `A_Effect_HighContrastModeDropShadow` 6, `A_DropShadowEffect_SkillsHud` 2 |
| `TextTrimming` | 22 | `CharacterEllipsis`, `None` |
| `TrackingAdjust` | 19 | letter spacing (em fraction): -0.03 to 0.3; animatable (`TrackingAdjust` 8 storyboard targets) |
| `Preset` | 4 | material preset on text: `A_FZMaterialPresetAdditive` (glowing additive text) and `A_FZMaterialPreset_Cutout` (`Resources/Anthem/Shared_PostRaceCutscenes.xaml:1165`) |
| `AlignToCapAndBaseLines` | 4 | `Resources/Anthem/Resources_Tombola.xaml:186` |
| `LineHeight` | 4 | |
| `LayoutTransform` | 2 | |
| `UseBitmapRender` / `BitmapRenderType="2"` / `VerifyTextSize` | 1 each | |

`FZRun` (90): `Text`, `Color`, `FontFamily`, `x:Name` - a span inside an FZTextBlock
(`Resources/Anthem/Global_Controls.xaml:2250`).

`FastTextBlock` (45 elements, only in `Controls/HUDMiniLeaderboardControl.xaml` (18) and `Scenes/Anthem/A_Telemetry.xaml` (27);
`Resources/Anthem/Shared_Hud.xaml:52-53` holds a Style for it, `A_Style_FastTextBlock_HudMedium`): `Text`, `Style`, `FontFamily`, `FontSize`, `TextAlignment`. Project note: in the
telemetry page, FZTextBlock showed blank values in game and `local:FastTextBlock` with
`A_Style_TextBlock_TelemetryDefault` worked.

### 5.2 Inline markup (MarkupConverter)

`MarkupConverter` points to a `MappingConverter` whose keys are `{NoCase TAG}` and whose values are styles.
Syntax in the text, proven by `Scenes/Anthem/InlineMarkupTest.xaml:55-79`:

- `[TAG:some text]` styles that run with the `FZRun` style mapped to TAG (e.g. key `{NoCase 0}` -> Style TargetType FZRun with Color/FontFamily/FontSize).
- `[TAG]` alone inserts an inline control whose style is mapped to TAG (e.g. `[Button]` -> a Control template holding a ControllerButtonControl).
- `&#x0a;` is a line break inside `Text`.
- Outside `InlineMarkupTest.xaml` (a test page) no stock `Text="..."` literal contains `[TAG:...]` markup (regex search, 0 hits);
  the 150 `MarkupConverter` uses get their tags from localised strings (guess). So a literal-markup Text in a mod is
  proven only by the test page.

Stock tag names (279 `{NoCase}` uses): HIGHLIGHT 59 (+9 lowercase), BOLD 43, NUM 17, YELLOW 10, CREDITS 8,
SUPERSCRIPT 7, FP_ICON 5, currency 5, THIN 4, SMALL 3, GAMERTAG, TEXT, LARGE, HIGHLIGHT_LARGE, SUB, BIG, BIGYELLOW
(`Controls/HUDMinorNotificationControl.xaml:36-42`, `Controls/NotificationPopupControl.xaml:547-550`).

### 5.3 Fonts

`media/UI/Fonts.zip` holds 83 entries (`.vfont` + numbered pages) and `fontsettings.xml` (137 lines). Families per
language include block (`<Include lang="CHT|CHS|JP|KO|RU|EL|PL|*|default">`):

| Font name (use in `FontFamily`) | file | fallback | default tracking | stock FontFamily uses |
|---|---|---|---|---:|
| `Horizon_A` (default="true") | Horizon_A.vfont | Horizon_RU_A | 0.03 | 177 |
| `Horizon_B` | Horizon_B.vfont | Horizon_RU_A | 0.03 | 118 |
| `Horizon_C` | Horizon_C.vfont | Horizon_RU_C | 0.0 | 92 |
| `Horizon_D` | Horizon_D.vfont | Horizon_RU_D | 0.0 | 27 |
| `Horizon_A_tf`, `_B_tf`, `_C_tf`, `_D_tf` | `*_tf.vfont` | the non-tf face | same as base | 31 / 7 / 5 / 3 |
| `Horizon_RU_A/C/D`, `Horizon_CHS`, `Horizon_CHT`, `Horizon_JP`, `Horizon_KO` | per language | chain to each other | - | 10 each, all in `Scenes/Anthem/A_FontTestMenu.xaml` (a test page) |
| `DG1_ArialBold`, `DG2_LCD` (fallback Horizon_A), `Moire` (file DG3_Moire-Bold, fallback Horizon_C), `DG4_PF_Ronda_Seven`, `DG5_QuartzMS` | `DG*.vfont` | as listed | - | **0** |

- The `DG*` faces are in the `<Include lang="default">` block, commented "defaults, always included", all
  `preload="true"` (`fontsettings.xml` lines 128-135). No stock XAML uses them (0 hits for `DG1`..`DG5`/`Moire`);
  they look like in-car digital display faces (LCD, seven-segment, quartz) (guess).
- `_tf` faces are likely tabular-figure variants (fixed-width digits) (guessed from name and use on numbers).
- In the RU, EL and PL blocks the names `Horizon_A/B/C/D` are remapped to the RU files (`fontsettings.xml` lines 81-84 RU,
  92-95 EL, 103-106 PL; `Horizon_B` uses `Horizon_RU_A.vfont` there, fallback `Horizon_KO`, tracking 0.0195-0.025), so
  writing `Horizon_A` stays valid in every language. Those three blocks define no `_tf` names; what `Horizon_A_tf` resolves
  to in RU/EL/PL is (unverified).
- Default tracking 0.03 / 0.0 in the table is from the CHT/CHS/JP/KO and `*` blocks (e.g. lines 118-125).
- All 10 `DG*` files exist in `Fonts.zip` (`.vfont` + `.vfont0` each), so the faces are shipped, not just declared.
- Stock also contains 2 FontFamily values that name no declared font: `Anthem_A` and `HorizonB` (1 each), besides the
  `Horzion_A` typo (2).
- Project note: Horizon_A = a condensed bold grotesque that works in mixed case.

## 6. Effects

Shader blobs in `media/UI/Effects.zip` (21 entries, `.bin.dx11`, `.dx11.pc`, `.dx12` each): `CircularProgress`,
`NormalEffect`, `SRGBShader`, `TintShader`, `SaturationShader`, `MotionBlur`, `TextureMaskEffect`.

| Effect | occurrences | where used in stock | properties | shader in Effects.zip | status |
|---|---:|---|---|---|---|
| `DropShadowEffect` | 27 | real HUD/menus; theme keys in `Global_Theme_Default.xaml:8-27` | Color, BlurRadius (0 x23, 3, 5, 15), ShadowDepth (0-8) | no (native, my guess) | works in game (project: text edge = ShadowDepth 0, BlurRadius 3, black) |
| `MotionBlurEffect` | 14 | 9 files incl. `Global_Material.xaml`, `Global_KitParts.xaml` (`A_Style_OptInMotionBlur`, line 3478) | MotionBlurMinThreshold; attached `MotionBlurEffect.MotionBlurPositionXControl/YControl` | MotionBlur | stock in menus and in one HUD control (`Controls/HUDRewardRevealsControl.xaml:327, 355, 376`) |
| `TextureMaskEffect` | 11 | 6 files (HUD versus, skill token, infographics) | Texture, Mask, FadeIn/OutStart/End, Color | TextureMaskEffect | stock HUD use |
| `TintEffect` | 7 | colour-blind theme keys (`Global_Theme_Deuteranopia.xaml:91-92`) + gallery | Tint | TintShader | stock |
| `LinearToSRGBEffect` | 7 | `Global_Converters.xaml`, livery layer/vinyl pages | - | SRGBShader | stock |
| `OutlineEffect` | 12 | **test/debug only**: `Global_TextStyles.xaml:232` (key `PART_DEBUG_TextContrastTest_Outline`), `A_BitmapTestMenu.xaml`, `A_OutlineTest.xaml`, `A_EffectGallery.xaml` | ThicknessInPixels, UiScalerValue, Color | no | avoid (project note) |
| `BlurEffect` | 2 | `A_EffectGallery.xaml`, `A_OutlineTest.xaml` only | Radius | no | untested |
| `GlowEffect` | 1 | `A_EffectGallery.xaml:22` only | BlurSize, BlurQuality (`KawaseLow`) | no | untested |
| `SaturationEffect` | 1 | `A_EffectGallery.xaml:47` only | Saturation | SaturationShader | untested |
| `RadialBlurEffect` | 1 | gallery only | Quality (`Radial32`) | no | untested |
| `CircularProgressEffect` | 1 | gallery only | FillProgress | CircularProgress | untested |
| `GlassEffect` | 1 | gallery only | - | no | untested |

`Scenes/Anthem/A_EffectGallery.xaml` is a test page that applies each effect to a Rectangle, an FZMaterial,
a TextBlock and an FZTextBlock (lines 3-111). It proves the classes parse, not that they render in the HUD.
Effects with a shader in `Effects.zip` are the safer bet (guess).

## 7. Triggers and events

| Kind | occurrences | notes |
|---|---:|---|
| `DataTrigger` | 1,812 | `Binding` + `Value`; FZ extension `LogicalOp="NotEquals"` (9; e.g. `Controls/HUDSpeedometerControl.xaml:2604`) |
| `MultiDataTrigger` | 537 | `<Condition Binding Value>` (1,182 `Condition` elements in all, MultiTrigger ones included); Condition also takes `LogicalOp="NotEquals"` (5) |
| `Trigger` | 338 | property triggers; Property values: Tag 80, IsEnabled 51, IsKeyboardFocusWithin 35, IsKeyboardFocused 23, Selector.IsSelected 19, IsMouseOver 18 ... (A7) |
| `MultiTrigger` | 5 | `Resources/Anthem/Global_KitParts.xaml:3682` |
| `EventTrigger` | 59 | `RoutedEvent` (+ `SourceName` 11). Events: see table below |
| `EventFireTrigger` | 105 | fires a storyboard on a named game/UI event: `<local:EventFireTrigger Event="ShowRibbon"><local:EventFireTrigger.Storyboard><local:UIStoryboard>...` (`Controls/HUDEliminatorUpgradeChoiceControl.xaml:229`) |
| `StartAudioTrigger` / `StopAudioTrigger` / `AudioEventFireTrigger` | 134 / 1 / 2 | `EventName="/Master/UI/..."` or an audio trigger name; usually placed in `UIStoryboard.TriggerAnimation` with `TriggerAnimation.KeyTime` |
| `PlayVideoTrigger` / `StopVideoTrigger` / `PauseVideoTrigger` | 7 / 2 / 2 | target an FZMediaElement (`Scenes/Anthem/A_CampaignMilestoneReward.xaml:65`) |
| `RaiseFzEvent` | 281 | raises a named event at a key time inside a storyboard (`EventName="PART_SelectComplete"`, `Controls/HUDAnnaControl.xaml:299`). Names starting `PART_` are read by code (guess). |
| `RaiseRoutedEvent` | 8 | `RoutedEvent=` |
| `SetProperty` | 3 | sets an attached property on an FZ event: `<SetProperty EventFireTrigger.Event="fzCollectionChanged" Property="(BlendValue.SkipInitialInputChanges)" Value=.../>` inside `EventFire.FzTriggers` (`Resources/Anthem/Global_KitParts.xaml:1153`) |
| `CommandAction`, `RaiseEntityModelEvent` | 6 / 4 | |

RoutedEvent values used in stock (A6): `UIElement.MouseLeftButtonUp` 30, `UIElement.MouseLeftButtonDown` 22,
`FrameworkElement.Loaded` 20, `Binding.TargetUpdated` 16, `UIElement.MouseLeave` 12, `Keyboard.GotKeyboardFocus` 9,
`Selector.Selected` 8, `UIElement.MouseEnter` 8, `Selector.SelectionChanged` 5, `Mouse.MouseUp` 2, `Loaded` 2, plus
`ControllerButtonPanel.Show/HideControllerButtonPanel(Instant)`, `ItemsSelector.NextSel/PrevSel`, bare `NextSel/PrevSel`,
`PreviewNextSel/PreviewPrevSel`, `GotKeyboardFocus`, `LostKeyboardFocus`, `FrameworkElement.SizeChanged`,
`Selector.GotFocus` (1 each).

- `Binding.TargetUpdated` needs `NotifyOnTargetUpdated=True` on the source binding (18 such bindings: 17 `{Binding}` + 1 `{HUDDataBinding}`; e.g.
  `{HUDDataBinding TokenMultiplier, NotifyOnTargetUpdated=True}` at `Controls/HUDSkillTokenControl.xaml:48`,
  EventTrigger at line 105). This is the stock "value changed" hook.
- `CompareConverter` with only `ConverterParameter` returns a `CompareResult` enum: stock compares against
  `local:CompareResult.GreaterThan` 52, `LessThan` 25, `Equal` 10 (e.g. `Controls/NotificationPopupControl.xaml:85-86`).
  That gives numeric threshold triggers without maths.

## 8. Storyboards, keyframes, easing

### 8.1 Storyboard containers and actions

| Type | occurrences | properties seen |
|---|---:|---|
| `Storyboard` | 441 | x:Key 284, RepeatBehavior 9, TargetName 8, Duration 8, TargetProperty 6, FillBehavior 4 |
| `UIStoryboard` (Forza) | 447 | x:Key 363, DurationOverride 93, FillBehavior 46 (`Stop` 11, `HoldEnd` 8), RepeatBehavior 12 (all `Forever`), Duration 12, BeginTime 8; child property element `UIStoryboard.TriggerAnimation` holds RaiseFzEvent / StartAudioTrigger / PlayVideoTrigger at `TriggerAnimation.KeyTime` |
| `BeginStoryboard` | 211 | Storyboard 162, x:Name 68, HandoffBehavior 43 |
| `BeginUIStoryboard` | 136 | Storyboard 88, x:Name 24, `EventFireTrigger.Event` 29, HandoffBehavior 14 (`SnapshotAndReplace` 12, `Compose` 2) |
| `StopStoryboard` | 50 | BeginStoryboardName |
| `SeekStoryboard` | 7 | BeginStoryboardName, Offset, `Origin="{x:Static TimeSeekOrigin.BeginTime}"` (`Resources/Anthem/Resources_Tombola.xaml:266`) |
| `PauseStoryboard` / `ResumeStoryboard` | 1 / 1 | BeginStoryboardName |
| `VisualStateManager.VisualStateGroups` / `UIVisualStateGroup` | 73 / 15 | VisualState 314, VisualTransition 197 (GeneratedDuration, From, To, Storyboard) |
| `UIPageTransitionManager` | 188 | `Preset` = `A_UIPageTransitionManagerPreset_Menu` 108, `_Popup` 40, `_TiledSubMenu` 10, `_Hud` 8, `_NoAudio` 7, `_Map`, `_NoAudio_Instant`, `_PostRace`, `_ActivityInfoPanel` 2 each, `_TiledRootMenu`, `_PauseMenu`, `_PostRaceLeaderboard` 1 each; 4 have no Preset (multi-line elements counted) |

**DurationOverride time-scales a normalised timeline (guess, strong evidence):** of 86 UIStoryboards with
`DurationOverride` and keyframes, 62 have their last KeyTime at exactly `0:0:1.0`, 16 below 1.0 and 8 above;
without DurationOverride only 7 of 262 end at 1.0. Example: `Controls/HUDSkillTokenControl.xaml:107-110`
(`DurationOverride="0:0:0.3"`, keyframe at `0:0:1.0`). So with DurationOverride, write KeyTimes as fractions of 1 s.

### 8.2 Animation and keyframe types

| Animation | uses | Keyframe | uses |
|---|---:|---|---:|
| DoubleAnimationUsingKeyFrames | 1,474 | EasingDoubleKeyFrame | 1,412 |
| ObjectAnimationUsingKeyFrames | 347 | DiscreteDoubleKeyFrame | 977 |
| BooleanAnimationUsingKeyFrames | 178 | DiscreteObjectKeyFrame | 397 |
| StringAnimationUsingKeyFrames | 94 | LinearDoubleKeyFrame | 287 |
| Int32AnimationUsingKeyFrames | 52 | DiscreteBooleanKeyFrame | 185 |
| DoubleAnimation | 47 | DiscreteStringKeyFrame | 142 |
| ColorAnimationUsingKeyFrames | 45 | EasingColorKeyFrame | 88 |
| SingleAnimationUsingKeyFrames | 28 | DiscreteInt32KeyFrame | 62 |
| ColorAnimation | 4 | DiscreteColorKeyFrame | 41 |
| ThicknessAnimationUsingKeyFrames | 4 | EasingSingleKeyFrame | 40 |
| ThicknessAnimation | 2 | LinearColorKeyFrame | 21 |
| PointAnimationUsingKeyFrames | 1 | DiscreteSingleKeyFrame | 20 |
| | | SplineDoubleKeyFrame (KeySpline "0.3,0,0.1,1.0") | 18 |
| | | EasingInt32KeyFrame | 12 |
| | | EasingThicknessKeyFrame / DiscreteThicknessKeyFrame / EasingPointKeyFrame | 4 / 1 / 1 |

KeyTime formats seen: `h:m:s.fff` (the norm), bare `0` (317), percentages `0%` (15) / `100%` (13), and
`{StaticResource ...}` / `local:OffsetKeyTime` (238 keyed: `KeyTime` base + `Offset`, chaining times;
`Controls/HUDHideSeekCompassControl.xaml:69-80`).

Animated targets (A8): Opacity dominates (`(UIElement.Opacity)` 657 + `Opacity` 213), then Visibility (286),
RenderTransform members, `Tag` 61, `(local:EventFire.EventName)` 36, `(local:AudioEvent.SoundName)` 29,
`(local:BlendValue.Blend)` 28, `(Panel.ZIndex)` 21, `(local:FZTextBlock.Text)` 15, `(local:FZMaterial.Color)` 14,
`(ZPanel.ClippingBias)` 14, ZPanel 3D rotation 12, `(UIElement.Effect)` 10, `TrackingAdjust` 8, effect Fade values 6 each.

### 8.3 Easing functions

Element form (as `EasingFunction` property element or keyed resource): QuarticEase 44, CircleEase 42,
ExponentialEase 41, QuadraticEase 21, CubicEase 19, PowerEase 14, SineEase 7, QuinticEase 5, ElasticEase 4,
BackEase 2 (`Amplitude="0.5"`, `Controls/HUDDriveToEventControl.xaml:18`).

Markup form (Forza): `{QuadraticEasing EasingMode=EaseIn}` 92, `{local:LinearEasing}` 63, `{CircleEasing ...}` 67,
`{ExponentialEasing ...}` 36, `{QuarticEasing ...}` 34, `{CubicEasing ...}` 19, `{QuinticEasing ...}` 10,
`{ElasticEasing EasingMode=EaseOut, Oscillations=2, Springiness=7}` 6 (`Scenes/Anthem/AR_OpponentLabel.xaml:122`).
Note the markup names end in `-Easing`, the element names in `-Ease`; WPF element names also appear inside
markup 22x (`{ExponentialEase}`, `{QuadraticEase}`, `{CubicEase}`, `{SineEase}`, `{QuarticEase}`).
EasingMode values: `EaseIn`, `EaseOut`, `EaseInOut`.

## 9. Markup extensions

Full table: A3. The non-WPF ones:

| Extension | uses | syntax and meaning (evidence) |
|---|---:|---|
| `{Loc Table.IDS_Key}` / `{local:Loc ...}` | 2,454 | localised string (`{local:Loc InGame.IDS_Play}`, `Controls/DVRControls.xaml:292`). Also as Binding `Source` |
| `{local:LocalizedResource Key}` | 7 | per-language resource value (`A_Double_HeadingText_CapHeight`) |
| `{NoCase TAG}` | 279 | case-insensitive key for MappingConverterEntry |
| `{HUDDataBinding Path, Converter=..., ConverterParameter=..., NotifyOnTargetUpdated=True}` | 106 | binds to the HUD data model regardless of DataContext. Used in 5 files: `HUDRivalsEverywhereControl` (75), `HUDSkillControl` (23: `Skills[0]`, `Skills[1]`, `IsSkillSong`), `HUDSkillTokenControl` (6), `HUDAnnaControl` (1: `IsMapVisible`, line 1134), `HUDProximityBlindspotControl` (1: `BlindspotItems`). `HUDSkillSongControl` has none |
| `{DynamicDataBinding Name, FallbackValue=...}` | 69 | reads a `DynamicDataItem` from the nearest `DynamicDataSource` (`Resources/Anthem/Global_KitParts.xaml:474`) |
| `{Convert value, Converter=..., Parameter=..., TargetType=...}` | 132 | converts a constant at load time: `{Convert {StaticResource H_PipGap}, Converter={LinearTransformConverter Scale=0.5}}`, `{Convert {Loc Campaign.IDS_CreditsReward}, Converter={StringToUpper}}` (`Resources/Anthem/Global_Controls.xaml:2116`) |
| `{Margin Left=..., Top=..., Right=..., Bottom=...}` | 5 | Thickness with per-side expressions (`Scenes/Anthem/A_CampaignCollectionItems.xaml:252`) |
| `{CornerRadius TopLeft=...}` | 31 | see 4.3 |
| `{ScaleTransform ScaleX=-1}`, `{TranslateTransform X=...}`, `{SkewTransform AngleX=...}`, `{RotateTransform}` | 14 | transforms as one-liners (`Controls/HUDStagedAmbientEventControl.xaml:54, 102`) |
| `{SolidColorBrush Color=...}` | 1 | `Scenes/Anthem/A_HorizonOpenMenu.xaml:422` |
| `{Input Command=INPUTCMD_..., Context=INPUTCONTEXT_...}` | 82 | binds a controller command (button prompts) |
| `{Identifier64 name}` | 31 | hashed id constants |
| `{TileMenuNavigationManager Width=8, Height=4}` | 15 | tiled menu grid |
| Converters as markup: `{CompareConverter}`, `{FZBooleanToVisibilityConverter}`, `{LinearTransformConverter}`, `{MathOperationConverter}`, `{NumUnitConverter}`, `{StringToUpper}`, `{StringVisConverter}`, `{Clamp}`, `{TypeCompareConverter}`, `{CarOrdinalConverter}`, `{StringFormatConverter}`, ... | ~900 | inline converter instances, no resource key needed |

## 10. Converters

1,344 keyed converter definitions; classes in A5, global ones in A5b. Semantics:

| Converter | parameters | behaviour (evidence) |
|---|---|---|
| `MappingConverter` (1,090 keyed + inline) | `Default`, `CheckEnumKey` (enum type name, 70), entries `MappingConverterEntry Key= Value=` (4,670; values may be property elements `<MappingConverterEntry.Value>`) | lookup table: value -> anything (Visibility, colours, styles, presets, textures, templates). `Key="{x:Null}"` / `{Null}` matches null (`Global_Converters.xaml:19-42`) |
| `MultiConverter` (94) | `ConvertNullValues`; entries `MultiConverterEntry Converter= Parameter= TargetType=` | chain: each entry's converter runs on the previous output. `Parameter` can be a constant, a property element, or a **Binding with Source=** (`Controls/HUDHideSeekCompassControl.xaml:352-356`) |
| `LinearTransformConverter` (78 keyed + 123 inline) | `Scale`, `Add`, `Sub`, `Round`, `CeilInput`, `CeilOutput` | `x*Scale + Add` (Sub also seen: `Scale="50" Sub="25"`, `A_EffectGallery.xaml`). No parameter = int to float (`A_IntToFloatConverter`, `Global_Converters.xaml:263`) |
| `MathOperationConverter` (114 inline) | `Operation=Add|Subtract|Multiply|Divide|Power` (also `{Static XAMLMathOperation.Add}`) | binary op with `ConverterParameter` (or MultiConverterEntry Parameter / MultiDataConversion Parameter). `H_InvertConverter` = Multiply by -1, `H_ReciprocalConverter` = Power -1 (`Global_Converters.xaml:158-177`; Power at line 172). Power with 0.5 would give a square root (guess, not in stock) |
| `Clamp` (15 inline) | `Min`, `Max` | clamps a number (`{Clamp Min=0, Max=1}`, `Scenes/Anthem/A_CampaignCollectionCategories.xaml:27`) |
| `AnglePositionConverter` (2) | `Cosine` (True/False), `ResultScale` | sin or cos of an angle times scale; used to orbit the minimap north marker (`Controls/HUDAnnaControl.xaml:467-468, 1703-1704`) |
| `CompareConverter` (4 keyed + 191 inline) | `Value`, `Equal`, `NotEqual`, `GreaterThan`, `GreaterThanOrEqual`, `LessThan`, `LessThanOrEqual`; or just `ConverterParameter` | with Value/Equal/NotEqual: returns the mapped value (speedo digits: `{CompareConverter Value=1, Equal=Visible, NotEqual=Hidden}`, `Controls/HUDSpeedometerControl.xaml:1475`); with ConverterParameter only: returns `CompareResult` |
| `TypeCompareConverter` | ConverterParameter=`{Type String}` | is-type test (`Global_KitParts.xaml:3784`) |
| `FZBooleanToVisibilityConverter` | `InvertResult`, `UseHidden` | bool -> Visible/Collapsed(Hidden) |
| `StringVisConverter` | `InvertResult`, `UseHidden` | non-empty string -> Visible |
| `NumUnitConverter` (29 keyed + 79 inline) | `FractionDigits`, `ShowUnit`, `PositiveSign`, `InsertMarkup`, `MinDigits`, `Add`, `Scale`, `FormatString`; ConverterParameter unit: money 15, fracpercentage 10, torque/power/mass 4, tokenmoney/percentage/experiencepoints/angle/PowerToWeight 3, year_time/displacement 2, length 1 | number + unit in the player's unit system |
| `StringToUpper` / `StringToLower` | - | case |
| `StringSubstitutionConverter` | child `StringSubstitution Find= Replace=` | text replace (`Global_Converters.xaml:178-186`) |
| `TrimInlineMarkupConverter` | - | removes `[TAG:...]` markup |
| `StringFormatConverter`, `MarkupConverter`, `XPConverter`, `WristbandConverter`, `CarOrdinalConverter` (ConverterParameter year/makename/displayname), `CarClassConverter`, `PIConverter`, `DriveTypeConverter`, `PowertrainConverter`, `ElapsedTimeConverter`, `AbbreviatedTimeConverter`, `TimeDurationNarrationConverter`, `GamerPicConverter`, `TypeSafeConverter`, `TypeOfConverter`, `FZGridLengthConverter`, `IsANumberConverter`, `BadgeIdToPathConverter`, `CarStatsToDoubleCollectionConverter`, `HorizonOpenXPConverter`, `BooleanToVisibilityConverter` (WPF) | - | domain formatters, 1-7 definitions each |

## 11. Attached helpers

Full list: A4 (114 distinct after merging spellings). The ones that change what is possible:

| Helper | Members | What it does (evidence) |
|---|---|---|
| `BindingProxy` | `A` (354+65), `B` (270+33), `C` (62+11), `AlwaysValidNumeric` (11), `TunnelIn`, `TunnelOut` | spare attached slots on any element to park a value and bind to it (`{Binding (local:BindingProxy.A), RelativeSource=...}`). As a **keyed resource** (`<local:BindingProxy x:Key="A_GlobalStorageValue_NotificationPopupHeight"/>`, `Resources/Anthem/Shared_Hud.xaml:231, 257-258`) it is global storage shared by different controls/scenes: one side writes `TunnelOut="{Binding A, Source={StaticResource ...}, Mode=OneWayToSource}"` with `TunnelIn` = the value (`Controls/NotificationPopupControl.xaml:72-87`, `Scenes/Anthem/A_NotificationLayer.xaml:562-563`), the other reads `{Binding A, Source={StaticResource ...}}` (`Shared_Hud.xaml:252, 279`). `AlwaysValidNumeric` = numeric slot with fallback, also the animation target in `A_EffectGallery.xaml` |
| `MultiDataConversion` | `Value`, `Parameter`, `Converter`, `TargetType`, `Output` (first four: 23 attribute uses + 10 `Setter`s each, 33 in 20 files) | **two live inputs into one converter**: Value and Parameter are both Bindings (each may carry its own Converter, e.g. the Parameter at `HUDSpeedometerControl.xaml:2533`), Output is readable (`Controls/HUDSpeedometerControl.xaml:2527-2535`: regen ratio x bar width; `Resources/Anthem/Shared_Bars.xaml:488-499`: width / width -> tiling scale). 11 of the 33 sit inside a `DataTemplate` (e.g. `Scenes/Anthem/A_CampaignCollectionCategories.xaml:52`, `A_PropPlacementHud.xaml:219`, `A_FestivalPassScene.xaml:4775`), so per-item use is stock. One per element (guessed from the attached-property shape); chain by nesting elements |
| `BlendValue` | `Input`, `Output`, `Blend`, `InputChangedStoryboard`, `BlendFromPreviousOutput`, `ShouldSkipInitialInputChange`, `SkipInitialInputChanges` | smooth tweening of a changing number: when Input changes, the storyboard animates `(local:BlendValue.Blend)` 0->1 and Output moves from the old to the new value (`Resources/Anthem/Shared_Bars.xaml:330-335`, `Shared_Infographics.xaml:106-114`, `Shared_Hud.xaml:233-254`) |
| `CompareValue` | `A`, `B`, `Result` | compares two bindings (`Global_KitParts.xaml:3577-3582`, used with `H_TrueIfEqual`) |
| `MinValue` | `A`, `B`, `Result` | min of two values (returns double; `Global_KitParts.xaml:3475-3483` comment) |
| `PropertyChangeHistory` | `Input`, `Previous` | the previous value of a binding (`Controls/HUDRivalsEverywhereControl.xaml:3419-3420, 3677-3689`) |
| `LastBinding` | `Input` | (6 uses, `Shared_Campaign.xaml:288`) |
| `MultiStringFormatter` | `Format`, `Param0..Param3`, `Output` | string.Format into `Text` (`Resources/Anthem/Shared_Bars.xaml:339-342`) |
| `AncestorPropertySetter` | `Type`, `AttachedPropertyType`, `Property`, `Value`, `AllowParentBindingFailure` | writes a property on an ancestor of a given type (`Controls/NotificationPopupControl.xaml:479-488`) |
| `ManualPassthroughProperty` | `Input`, `Allowed` | gated pass-through (`Controls/HUDActivationControl.xaml:216`) |
| `TriggerAnimation.KeyTime` | - | time of a RaiseFzEvent / audio / video trigger inside a UIStoryboard (406 uses) |
| `EventFireTrigger` | `Event`, `TargetName` | ties BeginUIStoryboard / RaiseFzEvent / SetProperty to an FZ event |
| `ZPanel` | `ZIndex`, `ZOffset`, `Transform`, `TransformOrigin`, `DisableClipping`, `SortByDepth`, `ClippingBias` | depth sorting and 3D (section 12) |
| `ScreenReader` | `Event`, `LineType`, `Line`, `ControlType`, `SelectedNumber`, `SelectedCount`, `InterruptBehavior`, `PageRequiresKeyboardFocusWithin` | narration metadata; visual mods can leave it alone |
| `ControllerButtonPanel` | `A/B/X/YDescription` | button-hint labels per page |
| `TileMenuNavigationManager` | `GridX/GridY`, `TileState`, `IsOnActiveMenu`, `InitialSelection`, `TextColorScheme`, `EnabledMenuIndex` | tiled-menu layout and state (pause menu and hubs) |
| `FocusOnPageFocusGained`, `FocusSelf.WhenTrue`, `FocusOnMouseOverBehaviour` | | focus helpers |
| `RoutedEventCommand` | `Action`, `Action2`, `Action3` | mouse/command bindings (50+ uses) |
| `AutoScroll.AllowScrolling` | | enable marquee scrolling |
| `FzMediaElementExtension.Loop` | | loop a video (`Scenes/Anthem/A_Billboard.xaml:13`) |
| `TextBlockInlineMarkup` | `Markup`, `ResourceBaseName` | `Scenes/Anthem/A_LabyrinthAnnouncement.xaml:277` |
| `MotionBlurEffect` | `MotionBlurPositionXControl/YControl` | feeds motion to the blur |
| `HUDData` | `Type`, `Data` | 95 uses in 9 files (`Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:51`) |

## 12. 3D: ZPanel

`local:ZPanel.Transform` accepts 3D transforms on ordinary elements (50 uses):

- `XRotation Angle=-72` on a Grid tilts the Hide & Seek compass back into the screen. It is set by a Style Setter
  (`A_Style_Grid_CompassElement`, `Controls/HUDHideSeekCompassControl.xaml:361-366`, Angle = `A_Double_MinusSeventyTwo`);
  while subtitles are on screen a DataTrigger (367-375) swaps in an angle bound through a converter. The Grid using the
  style sets `ZPanel.TransformOrigin="0.5,0.5"` (lines 400-407).
- `Transform3DGroup` > `RotateTransform3D` (`AxisAngleRotation3D Axis="-1,0,0" Angle=`) + `TranslateTransform3D OffsetZ=`
  flips minor notifications; the angle is animated at
  `(local:ZPanel.Transform).(Transform3DGroup.Children)[0].(RotateTransform3D.Rotation).(AxisAngleRotation3D.Angle)`
  (`Controls/HUDMinorNotificationControl.xaml:647-658, 681-716`).
- Also `ScaleTransform3D` (6), `XRotation` (2), `ZRotation` (1), `ZPanel.ZOffset` animatable (14), `ZPanel.ClippingBias` (18).
- A `<local:ZPanel>` container exists (`Scenes/Anthem/A_AutovistaHome.xaml:842`) but the compass and notification
  transforms work on a plain Grid/StackPanel.

## 13. Limits learned in game (my notes) and how they compare with stock

These come from in-game tests recorded in my notes, not from stock files. Where stock evidence
contradicts or refines a note, the last column says so.

| Limit / finding | Source of the finding | Stock evidence | Status |
|---|---|---|---|
| `OutlineEffect` for text outlines: avoid | project note (2026-11-17) | only in debug/test files (`PART_DEBUG_TextContrastTest_Outline`, `A_OutlineTest.xaml`, `A_BitmapTestMenu.xaml`, `A_EffectGallery.xaml`); no shader in `Effects.zip` | confirmed: avoid. Use DropShadowEffect ShadowDepth 0 BlurRadius ~3, or 8 offset black copies of the text |
| "No opacity masks, so no centre-to-edge map fade" | project note (2026-11-17, map Opacity 0.4/0.52 instead) | **stock assigns `OpacityMask` 23 times** (47 lines mention it), including the minimap itself (`HUDAnnaControl.xaml:379-427, 1644-1648`, ImageBrush masks) and LinearGradientBrush masks (`HUDActivationControl.xaml:270-275`, `HUDRewardRevealsControl.xaml:907-917`). The project already ships edited `Minimap_OpacityMask*.swatchbin` loose | **contradicted by stock**: masks exist. An edge fade can be drawn into the mask texture or done with nested LinearGradientBrush masks. Not yet tested in game by the project |
| Video player has no `Volume` | project note | 0 occurrences of "Volume" in all 386 XAML; `IsMuted` exists (3 files) | confirmed (only mute) |
| "Per-car colour by distance not possible: items expose only LocationX/Y, no maths in converters" (radar) | project note (2026-11-17) | maths exists: `MathOperationConverter` (Add/Subtract/Multiply/Divide/Power), `LinearTransformConverter`, `Clamp`, `AnglePositionConverter` (sin/cos), and `MultiDataConversion` takes two live bindings | **refined**: the maths is there. x^2+y^2 fits one MultiDataConversion if each input binding squares itself (`{Binding LocationX, Converter={MathOperationConverter Operation=Power}, ConverterParameter=2}`; stock only uses Power with -1, `Global_Converters.xaml:168-177`, so exponent 2 is guessed) and the MultiDataConversion converter is Add; a CompareConverter then gives the threshold. MultiDataConversion inside a DataTemplate is stock (11 uses). Note the project's radar edits target `Controls/HUDProximityBlindspotControl.xaml` (its items template, lines 77-117, also binds LocationX/Y); stock's other radar list is `HUDProximityRadarControl.xaml:46-63`. Untested in game |
| `Saturation=0` added to shared `Global_KitParts.xaml` presets coincided with Options crashes | project note (2026-11-15) | `Saturation="0"` on Roundtangle is stock in `Shared_RewardPreview.xaml:161-176` and `Shared_TiledMenus.xaml:452` | property is valid; the crash cause was never isolated (Gaming Services crashes were found later). Still: avoid effects on widely shared presets |
| Telemetry values blank in FZTextBlock; FastTextBlock works | project note (2026-11-17) | FastTextBlock is what `A_Telemetry.xaml` and `HUDMiniLeaderboardControl.xaml` use | confirmed |
| Pages use a fixed 1920x1080 LayoutRoot (`A_Style_FrameworkElement_LayoutRoot`); negative margins do not leave the 16:9 box, a RenderTransform TranslateTransform does | project note (2026-11-19/20) | - | use RenderTransform to reach the side bands on ultrawide |
| Animation beats local values (VisualStates set `ItemTemplate`, so a local edit is overwritten) | project note (Creative Hub rows) | VisualState 314 uses | edit the storyboard targets, not only the local property |
| Speedo arc/needle/redline colour not restylable | project note | `FZMaterialPresetAnalogGauge` / `AnalogNeedle` expose no colour (`HUDSpeedometerControl.xaml:1760, 1840`) | confirmed |
| No clock, car photo, tunnel, convoy-on-HUD data | my notes | not present in HUD bindings searched | data limits: code decides what the HUD gets |
| Game XAML is not strict XML; non-ASCII must be `&#xNNNN;` | my notes | `HUDMiniLeaderboardControl.xaml` missing space; 0 bytes above 0x7F in all 386 stock XAML files (BOM excluded) | confirmed |
| Map-profile `TransformScale factor=` is ignored with `resource_key` | project note | (map XML, not XAML) | n/a here |
| `EventTrigger Loaded` + `RepeatBehavior="Forever"` loops work in the HUD | project note (blink, recalibration screen) | `FrameworkElement.Loaded` 20 uses; `RepeatBehavior="Forever"` on 12 UIStoryboards, 9 Storyboards | confirmed |
| `Binding.TargetUpdated` as a "value changed" hook | project note (car-change boot replay; later removed for other reasons) | 16 stock `EventTrigger RoutedEvent="Binding.TargetUpdated"`, 18 bindings with `NotifyOnTargetUpdated=True` | valid pattern |
| `SeekStoryboard` to jump a storyboard to its end | project note (boot skip) | 7 stock uses (`Resources_Tombola.xaml:266`) | valid pattern |

## 14. Cookbook: patterns that work

Every snippet is shaped after a stock file (cited). Keep `x:Name`s unique per scope and keys defined before use.

### 14.1 Dark glass panel with soft edge and stroke

```xml
<Grid>
  <FZMaterial Preset="{GlassRoundtangle BlurAmount=Medium, CornerRadius=4}" Color="#B8000000"/>
  <FZMaterial Preset="{RoundtangleStroke CornerRadius=4, Thickness=1.5}" Color="#80FFFFFF"/>
</Grid>
```
Shapes from `Resources/Anthem/Shared_Hud.xaml:537` (`{GlassRoundtangle BlurAmount=Medium, CornerRadius=1}`) and
`Controls/HUDSkillSongControl.xaml:49` (`{RoundtangleStroke CornerRadius=2, Thickness=2}`). Glass needs a
`FZMaterialGlassCapture` behind it in the scene to blur anything (guessed from stock placement).

### 14.2 Soft shadow under a panel

```xml
<FZMaterial Margin="-10" IsHitTestVisible="False" Color="#66000000">
  <FZMaterial.Preset><FZMaterialPresetSelfShadow Softness="30"/></FZMaterial.Preset>
</FZMaterial>
```
`Resources/Anthem/Global_Controls.xaml:55-70`.

### 14.3 Gradient fill and gradient fade

```xml
<FZMaterial Preset="{Roundtangle GradientAngle=-90, GradientColorA=#ffff, GradientColorB=#0fff}" Color="White"/>
```
(stock markup, A3 / 4.3). Edge fade of any group with a LinearGradientBrush mask:
```xml
<Decorator>
  <Decorator.OpacityMask>
    <LinearGradientBrush StartPoint="0,0.5" EndPoint="1,0.5">
      <GradientStop Color="White" Offset="0.8"/>
      <GradientStop Color="Transparent" Offset="1"/>
    </LinearGradientBrush>
  </Decorator.OpacityMask>
  ...content...
</Decorator>
```
`Controls/HUDActivationControl.xaml:268-279`. For an FZMaterial subtree, wrap it in `FZMaterial CaptureSubgraph="True"`
like the minimap (`HUDAnnaControl.xaml:1644-1648`).

### 14.4 Ring / arc gauge

```xml
<local:FZMaterial Width="125" Height="125" ImageSource="/ForzaUI;component/Textures/Anthem/HUD/SkillBarTipGlow.png" Color="White">
  <local:FZMaterial.Preset>
    <local:FZMaterialPresetRadialBar TargetRatio="1.0" TipGlowFade="0" ShadowIntensity="0" AngleAmount="0"
        InnerRingPosition="0.575" BarWidth="0.35" BackgroundColor="#00FFFFFF" Ratio="{Binding SomeRatio}"/>
  </local:FZMaterial.Preset>
</local:FZMaterial>
```
`Controls/HUDHideSeekCompassControl.xaml:17-21, 137-141`; `Controls/HUDSkillTokenControl.xaml:611-617`. Ratio must be a
bound or animated 0-1 value the control actually has.

### 14.5 Scrolling tiled texture (scanlines, hatching)

```xml
<FZMaterial ImageSourceNoPreload="/ForzaUI;component/Textures/Anthem/Touge/Hash_Pattern.png" TextureWrap="True" Opacity="0.2" Color="Black">
  <FZMaterial.ImageTransform>
    <TransformGroup><TranslateTransform/><ScaleTransform ScaleX="0.35" ScaleY="1"/></TransformGroup>
  </FZMaterial.ImageTransform>
</FZMaterial>
<!-- storyboard: DoubleAnimation (FZMaterial.ImageTransform).(TransformGroup.Children)[0].(TranslateTransform.X) From=0 To=17 Duration=0:0:20 RepeatBehavior=Forever -->
```
`Resources/Anthem/Shared_Hud.xaml:795-821` (the stock storyboard is a `UIStoryboard` with `Duration="1:0:0"`, started by a
`DataTrigger Binding="{Binding Active}"`). Texture caveat: `Touge/Hash_Pattern` is referenced there (line 804) but is not
present in any UI texture archive checked (`media/UI/Textures/Anthem.zip`, `hires/Anthem.zip`, every zip under
`data_bound/` and `hires/data_bound/`, `media/UI/Textures.zip`), so it may load nothing (unverified in game). A pattern that does
exist: `Data_Bound/PostRace/Stripe_Overlay.png` = `Stripe_Overlay.swatchbin` in `media/UI/Textures/data_bound/PostRace.zip`
(not in the hires copy), used by `Shared_Hud.xaml:872` and `Shared_PostRaceCutscenes.xaml:1292`.

### 14.6 Value-changed pulse

```xml
<local:FZTextBlock Text="{HUDDataBinding TokenMultiplier, NotifyOnTargetUpdated=True}" .../>
<!-- ControlTemplate.Triggers -->
<EventTrigger RoutedEvent="Binding.TargetUpdated">
  <local:BeginUIStoryboard>
    <local:UIStoryboard DurationOverride="0:0:0.3">
      <DoubleAnimationUsingKeyFrames Storyboard.TargetName="ScaleTransform"
          Storyboard.TargetProperty="(UIElement.RenderTransform).(TransformGroup.Children)[0].(ScaleTransform.ScaleX)">
        <DiscreteDoubleKeyFrame KeyTime="0:0:0.0" Value="1.2"/>
        <EasingDoubleKeyFrame KeyTime="0:0:1.0" Value="1.0" EasingFunction="{StaticResource A_EasingFunction_Circle_EaseIn}"/>
      </DoubleAnimationUsingKeyFrames>
    </local:UIStoryboard>
  </local:BeginUIStoryboard>
</EventTrigger>
```
`Controls/HUDSkillTokenControl.xaml:48, 105-111` (note the normalised 1.0 end with `DurationOverride`).

### 14.7 Threshold trigger without maths

```xml
<DataTrigger Binding="{Binding Opacity, ElementName=PART_LayoutRoot, Converter={StaticResource A_CompareConverter}, ConverterParameter=0}"
             Value="{x:Static local:CompareResult.GreaterThan}"> ... </DataTrigger>
```
`Controls/NotificationPopupControl.xaml:85-86`. Inline mapped form:
`{Binding SpeedDigitHundred, Converter={CompareConverter Value=1, Equal=Visible, NotEqual=Hidden}}` (`HUDSpeedometerControl.xaml:1475`).

### 14.8 Arithmetic on two live values

```xml
<ProgressBar MultiDataConversion.Value="{Binding RegenPowerRatio}"
             MultiDataConversion.Parameter="{Binding GearGaugeState, Converter={StaticResource ...}}"
             MultiDataConversion.Converter="{MathOperationConverter Operation=Multiply}"
             MultiDataConversion.TargetType="Double"
             BindingProxy.AlwaysValidNumeric="{Binding (MultiDataConversion.Output), RelativeSource={RelativeSource Self}, FallbackValue=0}"
             Width="{Binding Path=(BindingProxy.AlwaysValidNumeric), RelativeSource={RelativeSource Self}}"/>
```
`Controls/HUDSpeedometerControl.xaml:2527-2535`. One constant operand: `{Binding X, Converter={MathOperationConverter Operation=Add}, ConverterParameter=0.04}` (same file, line 2526). Clamp the result with `{Clamp Min=0, Max=1}` (`A_CampaignCollectionCategories.xaml:64`).

### 14.9 Smoothly animate a jumping number

```xml
<ProgressBar BlendValue.Input="{Binding CurrentProgression, Converter={StaticResource A_IntToFloatConverter}}"
             BlendValue.ShouldSkipInitialInputChange="False"
             BlendValue.InputChangedStoryboard="{StaticResource MyBlendStoryboard}"
             Value="{Binding (local:BlendValue.Output), RelativeSource={RelativeSource Self}}"/>
<!-- MyBlendStoryboard: UIStoryboard animating (local:BlendValue.Blend) 0 -> 1 with Storyboard.TargetName="{x:Null}", FillBehavior="Stop" -->
```
`Resources/Anthem/Shared_Bars.xaml:330-336`, storyboard shape `Resources/Anthem/Shared_Hud.xaml:233-243`.

### 14.10 Share a value between two controls or scenes

```xml
<!-- in a dictionary both can see (stock: Shared_Hud.xaml) -->
<local:BindingProxy x:Key="My_GlobalStorageValue"/>
<!-- writer -->
<Setter Property="local:BindingProxy.TunnelIn" Value="{Binding ActualHeight, RelativeSource={RelativeSource Self}}"/>
<Setter Property="local:BindingProxy.TunnelOut" Value="{Binding A, Source={StaticResource My_GlobalStorageValue}, Mode=OneWayToSource}"/>
<!-- reader -->
<Setter Property="Height" Value="{Binding A, Source={StaticResource My_GlobalStorageValue}}"/>
```
`Controls/NotificationPopupControl.xaml:72-87`, `Resources/Anthem/Shared_Hud.xaml:231-254, 282-285`,
`Scenes/Anthem/A_NotificationLayer.xaml:562-563`.

### 14.11 3D tilt or flip

```xml
<Grid ZPanel.TransformOrigin="0.5,0.5">
  <local:ZPanel.Transform><XRotation Angle="-72"/></local:ZPanel.Transform>
  ...
</Grid>
```
`Controls/HUDHideSeekCompassControl.xaml:361-367, 401-407`. Flip: `Transform3DGroup` with
`RotateTransform3D` (`AxisAngleRotation3D Axis="-1,0,0"`) animated as in `HUDMinorNotificationControl.xaml:647-716`.

### 14.12 Mixed styling inside one text line

```xml
<MappingConverter x:Key="My_Markup">
  <MappingConverterEntry Key="{NoCase HIGHLIGHT}" Value="{StaticResource My_Style_FZRun_Highlight}"/>
</MappingConverter>
<local:FZTextBlock Text="Plain [HIGHLIGHT:accent] plain" MarkupConverter="{StaticResource My_Markup}" CapHeight="18" FontFamily="Horizon_A"/>
```
`Scenes/Anthem/InlineMarkupTest.xaml:55-73`, `Controls/HUDMinorNotificationControl.xaml:36-42`.

### 14.13 Orbiting element (position on a circle from an angle)

```xml
<local:AnglePositionConverter x:Key="NorthX" Cosine="False" ResultScale="-125"/>
<local:AnglePositionConverter x:Key="NorthY" Cosine="True" ResultScale="-92"/>
<TranslateTransform X="{Binding NorthAngle, ElementName=MiniMapView, Converter={StaticResource NorthX}}"
                    Y="{Binding NorthAngle, ElementName=MiniMapView, Converter={StaticResource NorthY}}"/>
```
`Controls/HUDAnnaControl.xaml:467-468, 1703-1704` (different X/Y scales give an ellipse).

### 14.14 Timed events inside a storyboard

```xml
<local:UIStoryboard x:Key="..." DurationOverride="{StaticResource A_Duration_Options_Selected}">
  <local:UIStoryboard.TriggerAnimation>
    <local:RaiseFzEvent local:TriggerAnimation.KeyTime="0:0:1.0" EventName="PART_SelectComplete"/>
    <local:StartAudioTrigger local:TriggerAnimation.KeyTime="0:0:0.0" EventName="AudioUITrigger_ChatMessageSend"/>
  </local:UIStoryboard.TriggerAnimation>
</local:UIStoryboard>
```
`Controls/HUDAnnaControl.xaml:296-312`. Keep stock `PART_` event names and timings where code waits for them.

## 15. Patterns to avoid

| Avoid | Why (evidence) |
|---|---|
| `OutlineEffect`, `GlowEffect`, `BlurEffect`, `RadialBlurEffect`, `GlassEffect`, `CircularProgressEffect` in shipped UI | appear only in test pages (`A_EffectGallery.xaml`, `A_OutlineTest.xaml`, `A_BitmapTestMenu.xaml`, debug key in `Global_TextStyles.xaml:232`); project note says avoid Outline. Untested in real HUD |
| Effects or new properties on widely shared presets/styles in `Global_KitParts.xaml` | one change hits every menu that uses the preset; my notes record crashes while such edits were installed |
| Animating a `Volume` on video | no such property in stock; only `IsMuted` |
| Removing or renaming `PART_*` names, `PART_*` keys, or `RaiseFzEvent EventName="PART_..."` | names read by code (guessed from naming); 557 `PART_` keys in stock |
| Raw non-ASCII characters in XAML | stock uses `&#xNNNN;` only (project note) |
| Expecting negative margins to leave a page's 1920x1080 layout box | project measurement; use RenderTransform |
| Writing local values that a VisualState or storyboard also sets | animation wins (project note) |
| Relying on lenient parsing | typos such as `{locacl:Loc}` and `Horzion_A` parse in stock without error, so a typo in a mod can fail silently (guess) - validate keys with the project's resource checker |
| `RadialGradientBrush` | 0 uses in stock: unproven in this renderer; prefer a mask texture or Roundtangle `Softness` |
| Adding data the code does not send (clock, car image, tunnel flag, per-player convoy on HUD) | XAML can only bind what the control's data context exposes |

---

## A. Generated tables

Generated from `work/stock/UI` by a tolerant scanner (comments stripped, line numbers preserved). Scripts: `work/knowledge_x/toolkit/scan.py`, `ext.py`, `appendix.py` (work folder, not tracked). Re-run after a game update.

### A1. Every element type used in stock XAML (410 distinct local names, 386 files)

Counts are element occurrences with comments stripped. "default" = written without a prefix, "local:" = written as `local:Name`. Files = files containing it (summed over both spellings, so a file using both is counted twice). Example = first occurrence.

| Element | default | local: | files | first example |
|---|---:|---:|---:|---|
| `Setter` | 13421 | 0 | 297 | AnthemApp.xaml:82 |
| `MappingConverterEntry` | 1578 | 3092 | 231 | Controls/HUDActivationControl.xaml:190 |
| `Style` | 3459 | 3 | 296 | AnthemApp.xaml:81 |
| `FZMaterial` | 1010 | 2188 | 377 | Controls/DVRControls.xaml:58 |
| `Grid` | 2513 | 0 | 346 | SystemResources.xaml:290 |
| `Color` | 2435 | 0 | 85 | Controls/HUDActivationControl.xaml:14 |
| `FZTextBlock` | 884 | 1275 | 338 | Controls/DVRControls.xaml:260 |
| `DataTrigger` | 1812 | 0 | 205 | AnthemApp.xaml:90 |
| `DoubleAnimationUsingKeyFrames` | 1474 | 0 | 130 | AnthemApp.xaml:108 |
| `EasingDoubleKeyFrame` | 1412 | 0 | 124 | AnthemApp.xaml:109 |
| `StackPanel` | 1284 | 0 | 273 | SystemResources.xaml:393 |
| `Condition` | 1182 | 0 | 110 | SystemResources.xaml:1510 |
| `Decorator` | 1140 | 2 | 224 | Controls/HUDActivationControl.xaml:268 |
| `MappingConverter` | 491 | 607 | 236 | Controls/HUDActivationControl.xaml:189 |
| `ContentControl` | 1030 | 0 | 259 | Controls/DVRControls.xaml:241 |
| `DiscreteDoubleKeyFrame` | 977 | 0 | 90 | Controls/HUD321Control.xaml:31 |
| `ControlTemplate` | 913 | 0 | 205 | EditorApp.xaml:16 |
| `Control` | 904 | 1 | 183 | Controls/HUDAnnaControl.xaml:1729 |
| `StaticResourceExtension` | 730 | 0 | 12 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:47 |
| `DockPanel` | 586 | 0 | 157 | SystemResources.xaml:1005 |
| `RowDefinition` | 543 | 0 | 65 | SystemResources.xaml:809 |
| `MultiDataTrigger` | 537 | 0 | 109 | Controls/HUDActivationControl.xaml:229 |
| `System:Double` | 477 | 0 | 104 | Controls/DVRControls.xaml:16 |
| `UIStoryboard` | 125 | 322 | 89 | AnthemApp.xaml:107 |
| `Storyboard` | 435 | 6 | 109 | SystemResources.xaml:1162 |
| `ControllerButtonControl` | 130 | 299 | 116 | Controls/HUDActivationControl.xaml:418 |
| `ColumnDefinition` | 423 | 0 | 68 | SystemResources.xaml:292 |
| `ResourceDictionary` | 399 | 0 | 233 | AnthemApp.xaml:12 |
| `DiscreteObjectKeyFrame` | 397 | 0 | 54 | SystemResources.xaml:1634 |
| `DataTemplate` | 374 | 0 | 148 | Controls/HUDAnnaControl.xaml:1035 |
| `ObjectAnimationUsingKeyFrames` | 347 | 0 | 54 | SystemResources.xaml:1633 |
| `Trigger` | 338 | 0 | 65 | SystemResources.xaml:46 |
| `VisualState` | 314 | 0 | 69 | SystemResources.xaml:970 |
| `FZMaterialPresetRoundtangle` | 122 | 167 | 96 | Controls/HUDAnnaControl.xaml:1332 |
| `LinearDoubleKeyFrame` | 287 | 0 | 35 | Controls/HUDAnnaControl.xaml:247 |
| `FZButton` | 155 | 129 | 43 | Resources/Anthem/Global_KitParts.xaml:2947 |
| `RaiseFzEvent` | 115 | 166 | 35 | Controls/HUDAnnaControl.xaml:299 |
| `DynamicDataItem` | 269 | 0 | 40 | Resources/Anthem/Global_KitParts.xaml:1344 |
| `TranslateTransform` | 267 | 0 | 103 | Controls/HUD321Control.xaml:196 |
| `ScaleTransform` | 266 | 0 | 96 | SystemResources.xaml:1150 |
| `String` | 263 | 0 | 12 | Controls/HUDSpeedometerControl.xaml:50 |
| `Border` | 262 | 0 | 117 | EditorApp.xaml:17 |
| `OffsetKeyTime` | 58 | 180 | 31 | Controls/HUDAnnaControl.xaml:353 |
| `Page` | 234 | 0 | 234 | Scenes/Anthem/AR_Billboard.xaml:1 |
| `TransformGroup` | 226 | 0 | 89 | Controls/HUD321Control.xaml:179 |
| `BeginStoryboard` | 211 | 0 | 66 | AnthemApp.xaml:105 |
| `ImageSource` | 210 | 0 | 18 | Controls/HUDAnnaControl.xaml:40 |
| `ColorAlias` | 208 | 0 | 20 | Controls/DVRControls.xaml:208 |
| `VisualTransition` | 197 | 0 | 29 | SystemResources.xaml:1629 |
| `Double` | 196 | 0 | 71 | Controls/HUDAnnouncementControl.xaml:20 |
| `ContentPresenter` | 191 | 0 | 86 | EditorApp.xaml:19 |
| `UIPageTransitionManager` | 42 | 146 | 188 | Scenes/Anthem/A_AdventurePlayerList.xaml:18 |
| `DiscreteBooleanKeyFrame` | 185 | 0 | 20 | Controls/HUD321Control.xaml:65 |
| `MultiConverterEntry` | 94 | 88 | 39 | Controls/HUDHideSeekCompassControl.xaml:61 |
| `RotateTransform` | 181 | 0 | 68 | Controls/HUD321Control.xaml:181 |
| `BooleanAnimationUsingKeyFrames` | 178 | 0 | 20 | Controls/HUD321Control.xaml:64 |
| `TileMenuDataItem` | 66 | 106 | 19 | Scenes/Anthem/A_AuctionHouseMenuTiled.xaml:61 |
| `Thickness` | 148 | 0 | 68 | Controls/HUDChallengeControl.xaml:51 |
| `KeyTime` | 143 | 0 | 29 | Controls/HUDAnnaControl.xaml:352 |
| `DiscreteStringKeyFrame` | 142 | 0 | 29 | Controls/DVRControls.xaml:292 |
| `BeginUIStoryboard` | 45 | 91 | 38 | Controls/HUDAnnaControl.xaml:1096 |
| `StartAudioTrigger` | 38 | 96 | 29 | Controls/HUDAnnaControl.xaml:301 |
| `SkewTransform` | 132 | 0 | 56 | Controls/HUD321Control.xaml:194 |
| `GradientStop` | 114 | 0 | 13 | SystemResources.xaml:118 |
| `FZMaterialGlassCapture` | 45 | 65 | 88 | Resources/Anthem/Resources_Tombola.xaml:570 |
| `EventFireTrigger` | 0 | 105 | 18 | Controls/HUDActivationControl.xaml:261 |
| `DynamicDataSource` | 104 | 0 | 33 | Resources/Anthem/Global_KitParts.xaml:1343 |
| `ControllerButtonPanel` | 44 | 60 | 101 | Scenes/Anthem/A_AdventurePlayerList.xaml:26 |
| `CornerRadius` | 96 | 0 | 43 | Controls/HUDHideSeekCompassControl.xaml:23 |
| `ProgressBar` | 95 | 0 | 64 | Controls/HUDHideSeekCompassControl.xaml:244 |
| `MultiConverter` | 47 | 48 | 38 | Controls/HUDEliminatorProgressControl.xaml:74 |
| `StringAnimationUsingKeyFrames` | 94 | 0 | 29 | Controls/DVRControls.xaml:291 |
| `FZRun` | 69 | 21 | 20 | Resources/Anthem/Global_Controls.xaml:2250 |
| `CommonListBox` | 26 | 63 | 78 | Controls/HUDAnnaControl.xaml:1715 |
| `EasingColorKeyFrame` | 88 | 0 | 9 | Controls/HUDAnnaControl.xaml:186 |
| `PageInputHandler` | 70 | 18 | 36 | Scenes/Anthem/A_BatchRewardsPopup.xaml:367 |
| `Viewbox` | 85 | 0 | 54 | Controls/HUDActivationControl.xaml:325 |
| `LinearTransformConverter` | 1 | 79 | 49 | Controls/HUDAnnaControl.xaml:38 |
| `Path` | 77 | 0 | 7 | SystemResources.xaml:309 |
| `VisualStateGroup` | 77 | 0 | 57 | SystemResources.xaml:969 |
| `RoutedEventCommand` | 22 | 52 | 36 | Resources/Anthem/Shared_Leaderboard.xaml:364 |
| `Canvas` | 70 | 0 | 19 | SystemResources.xaml:1114 |
| `PlayerBarControl` | 13 | 55 | 68 | Scenes/Anthem/A_AuctionHouseMenuTiled.xaml:28 |
| `BitmapImage` | 65 | 0 | 12 | Controls/HUDMajorNotificationControl.xaml:20 |
| `FZMaterialPresetRoundtangleStroke` | 36 | 29 | 32 | Controls/HUDHideSeekCompassControl.xaml:173 |
| `GridLength` | 64 | 0 | 24 | Resources/Anthem/Resources_SuperTombola.xaml:219 |
| `DiscreteInt32KeyFrame` | 62 | 0 | 10 | Resources/Anthem/Global_KitParts.xaml:1357 |
| `WrapListBox` | 27 | 35 | 59 | Scenes/Anthem/A_BadgeSelect.xaml:378 |
| `SpinnerControl` | 2 | 58 | 15 | Controls/DVRControls.xaml:417 |
| `FZMaterialPresetGlassRoundtangle` | 48 | 12 | 15 | Resources/Anthem/Global_DefaultStyles.xaml:11 |
| `EventTrigger` | 59 | 0 | 25 | Controls/DVRControls.xaml:305 |
| `StrokeHighlightControl` | 57 | 0 | 40 | Controls/DVRControls.xaml:93 |
| `AutoScrollSettings` | 57 | 0 | 38 | Controls/DVRControls.xaml:225 |
| `Duration` | 57 | 0 | 19 | Controls/HUDAnnaControl.xaml:116 |
| `FrameworkElement` | 56 | 0 | 25 | Controls/HUDActivationControl.xaml:342 |
| `Int32AnimationUsingKeyFrames` | 52 | 0 | 12 | Resources/Anthem/Global_KitParts.xaml:1355 |
| `UniformGrid` | 51 | 0 | 32 | Controls/HUDStagedAmbientEventControl.xaml:71 |
| `StopStoryboard` | 50 | 0 | 19 | AnthemApp.xaml:117 |
| `ScrollBar` | 48 | 0 | 41 | SystemResources.xaml:933 |
| `DoubleAnimation` | 47 | 0 | 14 | Controls/HUDRewardRevealsControl.xaml:113 |
| `ItemsControl` | 46 | 0 | 31 | Controls/HUDChallengeControl.xaml:381 |
| `ColorAnimationUsingKeyFrames` | 45 | 0 | 12 | Controls/HUDAnnaControl.xaml:185 |
| `FastTextBlock` | 0 | 45 | 2 | Controls/HUDMiniLeaderboardControl.xaml:343 |
| `System:TimeSpan` | 45 | 0 | 8 | Controls/HUDRaceVersusControl.xaml:42 |
| `QuarticEase` | 44 | 0 | 12 | Controls/HUDActivationControl.xaml:81 |
| `UserControl` | 43 | 0 | 43 | Controls/ControllerButtonControl.xaml:1 |
| `TimeSpan` | 43 | 0 | 3 | Controls/HUDRewardRevealsControl.xaml:17 |
| `Rectangle` | 42 | 0 | 11 | SystemResources.xaml:75 |
| `CircleEase` | 42 | 0 | 17 | Controls/HUDAnnouncementControl.xaml:17 |
| `ExponentialEase` | 41 | 0 | 23 | Controls/HUDAnnouncementControl.xaml:16 |
| `DiscreteColorKeyFrame` | 41 | 0 | 6 | Controls/HUDConvertibleControl.xaml:100 |
| `TextBlock` | 41 | 0 | 8 | Controls/TestControl.xaml:11 |
| `EasingSingleKeyFrame` | 40 | 0 | 3 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:91 |
| `UIPageTransition` | 4 | 36 | 5 | Resources/Anthem/Global_Transitions.xaml:489 |
| `LinearGradientBrush` | 38 | 0 | 13 | SystemResources.xaml:115 |
| `ItemsPanelTemplate` | 38 | 0 | 28 | Controls/HUDInfoFeedControl.xaml:136 |
| `ImageBrush` | 36 | 0 | 14 | AnthemApp.xaml:84 |
| `Int32` | 36 | 0 | 6 | Resources/Anthem/Global_KitParts.xaml:1020 |
| `HeaderedContentControl` | 36 | 0 | 12 | Resources/Anthem/Shared_PostRaceCutscenes.xaml:318 |
| `SolidColorBrush` | 34 | 0 | 18 | SystemResources.xaml:162 |
| `System:String` | 34 | 0 | 16 | Controls/HUDRivalsEverywhereControl.xaml:15 |
| `AudioEvent` | 0 | 32 | 21 | Controls/HUDActivationControl.xaml:485 |
| `System:Int32` | 32 | 0 | 11 | Controls/HUDEliminatorProgressControl.xaml:73 |
| `EventFire` | 2 | 29 | 23 | Controls/HUDChallengeControl.xaml:387 |
| `FZTabButtonsSelector` | 29 | 0 | 27 | Scenes/Anthem/A_BadgeSelect.xaml:241 |
| `NumUnitConverter` | 2 | 27 | 16 | Controls/HUDCurrencyAwardControl.xaml:20 |
| `SingleAnimationUsingKeyFrames` | 28 | 0 | 4 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:87 |
| `DropShadowEffect` | 27 | 0 | 16 | Controls/HUDAnnaControl.xaml:653 |
| `Track` | 23 | 0 | 9 | SystemResources.xaml:822 |
| `Size` | 23 | 0 | 18 | Controls/NotificationPopupControl.xaml:22 |
| `ListBoxItem` | 22 | 0 | 6 | Scenes/Anthem/A_BlueprintSettings.xaml:168 |
| `MappingConverterResourcePreloader` | 12 | 10 | 16 | Controls/HUD321Control.xaml:215 |
| `QuadraticEase` | 21 | 0 | 11 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:25 |
| `LinearColorKeyFrame` | 21 | 0 | 3 | Controls/HUDRivalsEverywhereControl.xaml:707 |
| `Identifier64` | 21 | 0 | 2 | Resources/Anthem/Global_Converters.xaml:660 |
| `DiscreteSingleKeyFrame` | 20 | 0 | 4 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:88 |
| `Slider` | 20 | 0 | 4 | Controls/HUDMiniLeaderboardControl.xaml:341 |
| `NetworkCountdownControl` | 2 | 18 | 20 | Resources/Anthem/Shared_Map.xaml:973 |
| `FZScrollViewer` | 8 | 12 | 18 | Resources/Anthem/Shared_ClubNoticeboard.xaml:72 |
| `ItemsPresenter` | 19 | 0 | 13 | SystemResources.xaml:34 |
| `CubicEase` | 19 | 0 | 7 | Controls/HUD321Control.xaml:25 |
| `Boolean` | 19 | 0 | 10 | Resources/Anthem/Global_Controls.xaml:517 |
| `RadioButton` | 19 | 0 | 2 | Scenes/Anthem/A_OutlineTest.xaml:306 |
| `SplineDoubleKeyFrame` | 18 | 0 | 5 | Resources/Anthem/Global_Transitions.xaml:91 |
| `RepeatButton` | 17 | 0 | 6 | SystemResources.xaml:824 |
| `MapCustomRenderElement` | 3 | 14 | 13 | Controls/HUDAnnaControl.xaml:1663 |
| `ScrollViewer` | 16 | 0 | 9 | SystemResources.xaml:392 |
| `ScrollContentPresenter` | 16 | 0 | 13 | SystemResources.xaml:930 |
| `ExposeScreenSpacePosition` | 16 | 0 | 1 | Scenes/Anthem/A_DebugThumbnailEditor.xaml:425 |
| `Thumb` | 15 | 0 | 8 | SystemResources.xaml:829 |
| `System:Boolean` | 15 | 0 | 9 | Resources/Anthem/Global_Converters.xaml:476 |
| `UIPageTransitionManagerPreset` | 1 | 14 | 5 | Resources/Anthem/Global_Transitions.xaml:509 |
| `FZMaterialPreset` | 9 | 6 | 7 | Resources/Anthem/Global_Material.xaml:211 |
| `PowerEase` | 14 | 0 | 5 | Controls/HUDRivalsEverywhereControl.xaml:64 |
| `WrapPanel` | 14 | 0 | 9 | Resources/Anthem/Shared_GridMenus.xaml:355 |
| `MotionBlurEffect` | 12 | 2 | 9 | Controls/HUDRewardRevealsControl.xaml:327 |
| `RotateTransform3D` | 13 | 0 | 8 | Controls/HUDMinorNotificationControl.xaml:651 |
| `NavigationArrows` | 0 | 13 | 11 | Resources/Anthem/Shared_Carousel.xaml:610 |
| `ForzaUI_Controls:StoryboardController` | 13 | 0 | 2 | Scenes/Anthem/A_AutovistaHome.xaml:910 |
| `FZMaterialPresetAcrylicPanel` | 10 | 3 | 2 | Resources/Anthem/Global_Material.xaml:666 |
| `FZGeometry` | 4 | 9 | 9 | Resources/Anthem/Shared_Carousel.xaml:527 |
| `AxisAngleRotation3D` | 12 | 0 | 8 | Controls/HUDMinorNotificationControl.xaml:653 |
| `EasingInt32KeyFrame` | 12 | 0 | 9 | Resources/Anthem/Global_KitParts.xaml:1446 |
| `OutlineEffect` | 12 | 0 | 4 | Resources/Anthem/Global_TextStyles.xaml:232 |
| `VirtualizingStackPanel` | 12 | 0 | 10 | Resources/Anthem/Shared_Leaderboard.xaml:332 |
| `FZButtonsSelector` | 12 | 0 | 12 | Scenes/Anthem/A_BucketListBlueprintCarousel.xaml:256 |
| `UIVisualStateGroup` | 9 | 3 | 12 | Controls/HUD321Control.xaml:200 |
| `TextureMaskEffect` | 2 | 9 | 7 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:767 |
| `GradientStopCollection` | 10 | 0 | 2 | SystemResources.xaml:117 |
| `FZMaterialPresetRadialBar` | 0 | 10 | 5 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:558 |
| `Margin` | 9 | 1 | 8 | Controls/HUDSpeedometerControl.xaml:27 |
| `FZMediaElement` | 8 | 2 | 10 | Resources/Anthem/Global_KitParts.xaml:4221 |
| `MapViewControllerWindowed` | 3 | 7 | 8 | Resources/Anthem/Shared_EventBlueprints.xaml:2464 |
| `StringSubstitution` | 4 | 6 | 5 | Controls/NotificationPopupControl.xaml:393 |
| `FZMaterialPresetSelfShadow` | 6 | 4 | 7 | Resources/Anthem/Global_Controls.xaml:61 |
| `TranslateTransform3D` | 9 | 0 | 5 | Controls/HUDMinorNotificationControl.xaml:656 |
| `Line` | 9 | 0 | 1 | Scenes/Anthem/A_DebugThumbnailEditor.xaml:607 |
| `Transform3DGroup` | 8 | 1 | 6 | Controls/HUDMinorNotificationControl.xaml:650 |
| `TickerItemsControl` | 3 | 6 | 6 | Controls/HUDInfoFeedControl.xaml:133 |
| `FZMaterialUVMap` | 4 | 5 | 9 | Controls/HUDAnnaControl.xaml:795 |
| `RaiseRoutedEvent` | 8 | 0 | 7 | Resources/Anthem/Global_KitParts.xaml:1544 |
| `SizedSlider` | 8 | 0 | 4 | Resources/Anthem/Shared_OptionsScreens.xaml:361 |
| `VirtualizingWrapPanel` | 6 | 2 | 6 | Resources/Anthem/Global_KitParts.xaml:1131 |
| `FZMaterialPresetGlass` | 5 | 3 | 4 | Resources/Anthem/Global_Material.xaml:621 |
| `ItemsSelector` | 4 | 4 | 7 | Resources/Anthem/Shared_FeaturedLiveTile.xaml:388 |
| `SineEase` | 7 | 0 | 3 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:22 |
| `XPConverter` | 0 | 7 | 4 | Resources/Anthem/Global_Converters.xaml:246 |
| `Visibility` | 7 | 0 | 6 | Resources/Anthem/Global_Theme_Default.xaml:4 |
| `SeekStoryboard` | 7 | 0 | 4 | Resources/Anthem/Resources_SuperTombola.xaml:502 |
| `MediaElement` | 7 | 0 | 7 | Resources/Anthem/Shared_LoadingScreens.xaml:345 |
| `HUDAnnaControl` | 0 | 7 | 7 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:51 |
| `HierarchicalDataTemplate` | 7 | 0 | 1 | Scenes/Anthem/A_RuleTreeMenu.xaml:304 |
| `TintEffect` | 1 | 6 | 4 | Resources/Anthem/Global_Theme_Deuteranopia.xaml:91 |
| `PlayerAdornmentControl` | 1 | 6 | 5 | Resources/Anthem/Shared_Bars.xaml:378 |
| `PlayVideoTrigger` | 5 | 2 | 4 | Resources/Anthem/Global_KitParts.xaml:4252 |
| `LinearToSRGBEffect` | 2 | 5 | 4 | Scenes/Anthem/A_LiveryLayerSelect.xaml:116 |
| `ScaleTransform3D` | 6 | 0 | 4 | Controls/DVRControls.xaml:80 |
| `FZBooleanToVisibilityConverter` | 0 | 6 | 1 | Resources/Anthem/Global_Converters.xaml:8 |
| `StringVisConverter` | 0 | 6 | 3 | Resources/Anthem/Global_Converters.xaml:14 |
| `TextAlignment` | 6 | 0 | 2 | Scenes/Anthem/A_AuctionListings.xaml:125 |
| `HUDRadioControl` | 0 | 6 | 6 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:59 |
| `HUDNetworkStatusControl` | 0 | 6 | 6 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:79 |
| `HUDPressButtonControl` | 0 | 6 | 6 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:107 |
| `LiveryPositionTabType` | 0 | 6 | 1 | Scenes/Anthem/A_LiveryPosition.xaml:255 |
| `CommandAction` | 1 | 5 | 3 | Resources/Anthem/Shared_TiledMenus.xaml:375 |
| `ToggleButton` | 5 | 0 | 3 | SystemResources.xaml:349 |
| `MultiTrigger` | 5 | 0 | 3 | SystemResources.xaml:1508 |
| `QuinticEase` | 5 | 0 | 2 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:26 |
| `HorizontalAlignment` | 5 | 0 | 3 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:373 |
| `Dock` | 5 | 0 | 3 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:374 |
| `WristbandConverter` | 0 | 5 | 4 | Resources/Anthem/Global_Converters.xaml:244 |
| `FZMaterialPresetGlassRoundtangleStroke` | 0 | 5 | 5 | Resources/Anthem/Resources_SuperTombola.xaml:393 |
| `VideoTileMenuDataItem` | 5 | 0 | 2 | Resources/Anthem/Shared_FeaturedLiveTile.xaml:155 |
| `PlayerListControl` | 0 | 5 | 5 | Scenes/Anthem/A_AdventurePlayerList.xaml:56 |
| `Image` | 5 | 0 | 2 | Scenes/Anthem/A_AutovistaHome.xaml:142 |
| `HUDWaitSpinnerControl` | 0 | 5 | 5 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:65 |
| `HUDMiniLeaderboardControl` | 0 | 5 | 5 | Scenes/Anthem/A_CarMeetsHud.xaml:293 |
| `FZVirtualizingTilePanel` | 0 | 5 | 2 | Scenes/Anthem/A_CarRestrictionsSelect.xaml:233 |
| `ComboBox` | 5 | 0 | 1 | Scenes/Anthem/A_RuleTreeMenu.xaml:533 |
| `StringSubstitutionConverter` | 2 | 3 | 5 | Controls/NotificationPopupControl.xaml:392 |
| `CompareConverter` | 2 | 3 | 5 | Resources/Anthem/Global_Converters.xaml:7 |
| `VirtualizingScrollPanel` | 3 | 2 | 4 | Resources/Anthem/Global_KitParts.xaml:3116 |
| `Application` | 4 | 0 | 4 | AnthemApp.xaml:1 |
| `Ellipse` | 4 | 0 | 2 | SystemResources.xaml:619 |
| `ColorAnimation` | 4 | 0 | 1 | SystemResources.xaml:1163 |
| `RaiseEntityModelEvent` | 0 | 4 | 3 | Controls/HUDRaceVersusControl.xaml:470 |
| `ResizableTextSettings` | 4 | 0 | 3 | Resources/Anthem/Global_DefaultStyles.xaml:255 |
| `ElasticEase` | 4 | 0 | 2 | Resources/Anthem/Resources_SuperTombola.xaml:22 |
| `DeltaProgressBar` | 4 | 0 | 3 | Resources/Anthem/Shared_CreationScreens.xaml:278 |
| `ThicknessAnimationUsingKeyFrames` | 4 | 0 | 3 | Resources/Anthem/Shared_Hud.xaml:735 |
| `EasingThicknessKeyFrame` | 4 | 0 | 2 | Resources/Anthem/Shared_Hud.xaml:736 |
| `Binding` | 4 | 0 | 3 | Resources/Anthem/Shared_LiveTile.xaml:48 |
| `HUDMajorNotificationControl` | 0 | 4 | 4 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:76 |
| `HUDMinorNotificationControl` | 0 | 4 | 4 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:100 |
| `CarRestrictionsCategory` | 0 | 4 | 1 | Scenes/Anthem/A_CarRestrictionsSelect.xaml:258 |
| `ColorType` | 0 | 4 | 1 | Scenes/Anthem/A_ColorSelect.xaml:288 |
| `FrictionCircleRenderer` | 0 | 4 | 1 | Scenes/Anthem/A_Telemetry.xaml:1524 |
| `Run` | 4 | 0 | 1 | Scenes/Anthem/A_UpgradeCarConfirmPopup.xaml:93 |
| `AutoSizeCanvas` | 1 | 3 | 4 | Scenes/Anthem/A_BucketListBlueprintTypeSelect.xaml:156 |
| `AdornerDecorator` | 3 | 0 | 2 | EditorApp.xaml:18 |
| `FZMaterialPresetDistanceField` | 3 | 0 | 1 | Controls/HUD321Control.xaml:130 |
| `HUDControl` | 0 | 3 | 3 | Controls/HUDRivalsEverywhereControl.xaml:1 |
| `AbbreviatedTimeConverter` | 0 | 3 | 3 | Resources/Anthem/Global_Converters.xaml:270 |
| `SetProperty` | 3 | 0 | 2 | Resources/Anthem/Global_KitParts.xaml:1153 |
| `BindingProxy` | 0 | 3 | 1 | Resources/Anthem/Shared_Hud.xaml:231 |
| `HUDSpeedometerControl` | 0 | 3 | 3 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:54 |
| `ListBox` | 3 | 0 | 3 | Scenes/Anthem/A_Placeholder.xaml:108 |
| `HUDWarningToastControl` | 0 | 3 | 3 | Scenes/Anthem/A_PropPlacementHud.xaml:744 |
| `EventBlueprintFlyerTemplateSelector` | 1 | 2 | 3 | Resources/Anthem/Shared_EventBlueprints.xaml:34 |
| `AutoScrollPanel` | 2 | 1 | 3 | Scenes/Anthem/A_MessageBox.xaml:398 |
| `Popup` | 2 | 0 | 2 | SystemResources.xaml:375 |
| `AnglePositionConverter` | 0 | 2 | 1 | Controls/HUDAnnaControl.xaml:467 |
| `BackEase` | 2 | 0 | 2 | Controls/HUDDriveToEventControl.xaml:18 |
| `XRotation` | 2 | 0 | 1 | Controls/HUDHideSeekCompassControl.xaml:365 |
| `FZMaterialPresetAnalogNeedle` | 0 | 2 | 1 | Controls/HUDSpeedometerControl.xaml:1840 |
| `InlineUIContainer` | 2 | 0 | 2 | Resources/Anthem/Global_Controls.xaml:2251 |
| `FZMaterialPresetAlphaOnly` | 2 | 0 | 2 | Resources/Anthem/Global_DefaultStyles.xaml:276 |
| `StopVideoTrigger` | 2 | 0 | 1 | Resources/Anthem/Global_KitParts.xaml:4247 |
| `CornerRadiusAlias` | 2 | 0 | 1 | Resources/Anthem/Shared_Bars.xaml:457 |
| `BooleanToVisibilityConverter` | 2 | 0 | 2 | Resources/Anthem/Shared_CarLabel.xaml:7 |
| `MessageTypeSelector` | 0 | 2 | 2 | Resources/Anthem/Shared_MessagesLiveTile.xaml:9 |
| `KeySpline` | 2 | 0 | 1 | Resources/Anthem/Shared_PostRaceCutscenes.xaml:888 |
| `EllipseGeometry` | 2 | 0 | 1 | Scenes/Anthem/A_AutovistaHome.xaml:405 |
| `ed:Arc` | 2 | 0 | 1 | Scenes/Anthem/A_AutovistaHome.xaml:883 |
| `devonly:FZTextBlock` | 2 | 0 | 2 | Scenes/Anthem/A_BucketListBlueprintCarousel.xaml:332 |
| `HUDInfoFeedControl` | 0 | 2 | 2 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:62 |
| `HUDSkillControl` | 0 | 2 | 2 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:67 |
| `HUDSkillTokenControl` | 0 | 2 | 2 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:68 |
| `HUDSkillSongControl` | 0 | 2 | 2 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:69 |
| `HUDWrongWayControl` | 0 | 2 | 2 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:71 |
| `HUDChallengeControl` | 0 | 2 | 2 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:83 |
| `HUDRivalsEverywhereControl` | 0 | 2 | 2 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:105 |
| `devonly:Control` | 2 | 0 | 2 | Scenes/Anthem/A_CampaignCollectionCategories.xaml:96 |
| `ThicknessAnimation` | 2 | 0 | 1 | Scenes/Anthem/A_CampaignCollectionItems.xaml:288 |
| `EventFireTriggerCollection` | 2 | 0 | 1 | Scenes/Anthem/A_CampaignMilestoneReward.xaml:59 |
| `PauseVideoTrigger` | 2 | 0 | 1 | Scenes/Anthem/A_CampaignMilestoneReward.xaml:66 |
| `HUDAnnouncementControl` | 0 | 2 | 2 | Scenes/Anthem/A_CopterHud.xaml:68 |
| `HUDRewardRevealsControl` | 0 | 2 | 2 | Scenes/Anthem/A_CopterHud.xaml:75 |
| `BlurEffect` | 2 | 0 | 2 | Scenes/Anthem/A_EffectGallery.xaml:37 |
| `EstateMenu` | 2 | 0 | 2 | Scenes/Anthem/A_EstateMenu.xaml:1 |
| `HUDCreationInfoControl` | 2 | 0 | 2 | Scenes/Anthem/A_Hud.xaml:137 |
| `HUDRaceFinishCountdownControl` | 0 | 2 | 2 | Scenes/Anthem/A_Hud.xaml:165 |
| `MapViewControllerInteractive` | 0 | 2 | 2 | Scenes/Anthem/A_IconTestMap.xaml:42 |
| `PolyStatsControl` | 2 | 0 | 1 | Scenes/Anthem/A_LoadSaveTuning.xaml:651 |
| `PauseMenuTiled` | 2 | 0 | 2 | Scenes/Anthem/A_PauseMenu.xaml:1 |
| `MessagesLiveTile` | 2 | 0 | 2 | Scenes/Anthem/A_PauseMenu.xaml:720 |
| `MarketplaceFeaturedLiveTile` | 2 | 0 | 2 | Scenes/Anthem/A_PauseMenu.xaml:1309 |
| `AudioEventFireTrigger` | 2 | 0 | 1 | Scenes/Anthem/A_PhotoAnalysis.xaml:28 |
| `FZMaterialPresetHDR` | 0 | 2 | 1 | Scenes/Anthem/A_VideoOptions.xaml:406 |
| `CheckBox` | 2 | 0 | 1 | Scenes/Anthem/TextblockTest.xaml:146 |
| `TextBox` | 1 | 0 | 1 | SystemResources.xaml:365 |
| `GridViewHeaderRowPresenter` | 1 | 0 | 1 | SystemResources.xaml:1010 |
| `GridViewRowPresenter` | 1 | 0 | 1 | SystemResources.xaml:1145 |
| `TabPanel` | 1 | 0 | 1 | SystemResources.xaml:1294 |
| `MapViewControllerTrackingMiniMap` | 0 | 1 | 1 | Controls/HUDAnnaControl.xaml:1648 |
| `MapViewControllerTrackingMiniMapAnchoring` | 0 | 1 | 1 | Controls/HUDAnnaControl.xaml:1674 |
| `ElapsedTimeConverter` | 0 | 1 | 1 | Controls/HUDMiniLeaderboardControl.xaml:394 |
| `FZMaterialPresetDigitalGauge` | 0 | 1 | 1 | Controls/HUDSpeedometerControl.xaml:1643 |
| `FZMaterialPresetAnalogGauge` | 0 | 1 | 1 | Controls/HUDSpeedometerControl.xaml:1760 |
| `FZMaterialPresetLoadingSpinner` | 1 | 0 | 1 | Resources/Anthem/Global_Controls.xaml:384 |
| `Geometry` | 1 | 0 | 1 | Resources/Anthem/Global_Controls.xaml:940 |
| `HorizonOpenXPConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:249 |
| `TimeDurationNarrationConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:250 |
| `CarClassConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:251 |
| `PIConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:252 |
| `DriveTypeConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:253 |
| `PowertrainConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:254 |
| `GamerPicConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:276 |
| `StringToUpper` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:279 |
| `StringToLower` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:280 |
| `TypeSafeConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:286 |
| `TypeOfConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:287 |
| `StringFormatConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:466 |
| `TrimInlineMarkupConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:580 |
| `FZGridLengthConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:650 |
| `IsANumberConverter` | 0 | 1 | 1 | Resources/Anthem/Global_Converters.xaml:652 |
| `UIResolutionScaler` | 0 | 1 | 1 | Resources/Anthem/Global_DataSources.xaml:7 |
| `UISceneContext` | 0 | 1 | 1 | Resources/Anthem/Global_DataSources.xaml:8 |
| `PlayerBarDataSource` | 0 | 1 | 1 | Resources/Anthem/Global_DataSources.xaml:9 |
| `BadgeIdToPathConverter` | 1 | 0 | 1 | Resources/Anthem/Global_DefaultStyles.xaml:621 |
| `ItemScrollViewer` | 1 | 0 | 1 | Resources/Anthem/Global_KitParts.xaml:3191 |
| `FZMaterialPresetScreenBlur` | 1 | 0 | 1 | Resources/Anthem/Global_Material.xaml:630 |
| `FZMaterialPresetPauseBackground` | 1 | 0 | 1 | Resources/Anthem/Global_Material.xaml:645 |
| `Decortator` | 1 | 0 | 1 | Resources/Anthem/Resources_Tombola.xaml:369 |
| `BaseFeaturedLiveTileTemplateSelector` | 1 | 0 | 1 | Resources/Anthem/Shared_FeaturedLiveTile.xaml:151 |
| `GridIconTemplateSelector` | 0 | 1 | 1 | Resources/Anthem/Shared_GridMenus.xaml:337 |
| `PointAnimationUsingKeyFrames` | 1 | 0 | 1 | Resources/Anthem/Shared_Hud.xaml:491 |
| `EasingPointKeyFrame` | 1 | 0 | 1 | Resources/Anthem/Shared_Hud.xaml:494 |
| `ResumeStoryboard` | 1 | 0 | 1 | Resources/Anthem/Shared_Hud.xaml:829 |
| `PauseStoryboard` | 1 | 0 | 1 | Resources/Anthem/Shared_Hud.xaml:832 |
| `FZMaterialPresetStencilHighlight` | 0 | 1 | 1 | Resources/Anthem/Shared_Hud.xaml:877 |
| `ZRotation` | 0 | 1 | 1 | Resources/Anthem/Shared_PanelStarRewards.xaml:331 |
| `ARActivation` | 1 | 0 | 1 | Scenes/Anthem/AR_Activation.xaml:1 |
| `ZPanel` | 0 | 1 | 1 | Scenes/Anthem/A_AutovistaHome.xaml:842 |
| `PopupCarFilter` | 1 | 0 | 1 | Scenes/Anthem/A_CarFilter.xaml:1 |
| `CarSelect` | 1 | 0 | 1 | Scenes/Anthem/A_CarSelect.xaml:1 |
| `ChatTextBlock` | 0 | 1 | 1 | Scenes/Anthem/A_ChatLog.xaml:62 |
| `PopupColorSliders` | 1 | 0 | 1 | Scenes/Anthem/A_ColorSelectSliders.xaml:1 |
| `CreateEventlabMenu` | 1 | 0 | 1 | Scenes/Anthem/A_CreateEventlabMenu.xaml:1 |
| `ThumbnailEditor` | 1 | 0 | 1 | Scenes/Anthem/A_DebugThumbnailEditor.xaml:1 |
| `ThumbnailEditorPopup` | 1 | 0 | 1 | Scenes/Anthem/A_DebugThumbnailEditorPopup.xaml:1 |
| `RadialBlurEffect` | 1 | 0 | 1 | Scenes/Anthem/A_EffectGallery.xaml:12 |
| `GlowEffect` | 1 | 0 | 1 | Scenes/Anthem/A_EffectGallery.xaml:22 |
| `SaturationEffect` | 1 | 0 | 1 | Scenes/Anthem/A_EffectGallery.xaml:47 |
| `CircularProgressEffect` | 1 | 0 | 1 | Scenes/Anthem/A_EffectGallery.xaml:52 |
| `GlassEffect` | 1 | 0 | 1 | Scenes/Anthem/A_EffectGallery.xaml:62 |
| `ArrayList` | 1 | 0 | 1 | Scenes/Anthem/A_FestivalPassScene.xaml:258 |
| `MarkupConverter` | 1 | 0 | 1 | Scenes/Anthem/A_FestivalPassScene.xaml:311 |
| `FestivalPassUpsellLiveTile` | 0 | 1 | 1 | Scenes/Anthem/A_FestivalPassScene.xaml:3708 |
| `VirtualizingMultiSizeItemPanel` | 1 | 0 | 1 | Scenes/Anthem/A_FestivalPassScene.xaml:6114 |
| `HallOfFameBannerScene` | 1 | 0 | 1 | Scenes/Anthem/A_HallOfFameBanner.xaml:1 |
| `HorizonStoriesChapterSelect` | 1 | 0 | 1 | Scenes/Anthem/A_HorizonStoriesChapterSelect.xaml:1 |
| `Hud` | 1 | 0 | 1 | Scenes/Anthem/A_Hud.xaml:1 |
| `HUDActivationControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:86 |
| `HUDProximityBlindspotControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:102 |
| `HUDProximityRadarControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:103 |
| `HUDConvertibleControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:112 |
| `HUDEliminatorProgressControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:124 |
| `HUDHideSeekProgressControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:127 |
| `HUDRaceProgressControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:134 |
| `HUDTestDriveTimeLeftControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:139 |
| `HUDInstructionControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:141 |
| `HUDEliminatorCarGradeControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:147 |
| `HUDRaceVersusControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:156 |
| `HUDCurrencyAwardControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:158 |
| `HUDDriveToEventControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:163 |
| `HUDEliminatorUpgradeChoiceControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:175 |
| `HUDStuntPartyProgressControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:178 |
| `HUDStagedAmbientEventControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:180 |
| `HUDHideSeekCompassControl` | 0 | 1 | 1 | Scenes/Anthem/A_Hud.xaml:191 |
| `InputOptions` | 1 | 0 | 1 | Scenes/Anthem/A_InputOptions.xaml:1 |
| `InWorldLeaderboardScene` | 1 | 0 | 1 | Scenes/Anthem/A_InWorldLeaderboardScene.xaml:1 |
| `LiveryTextureRenderElement` | 0 | 1 | 1 | Scenes/Anthem/A_LiveryBackground.xaml:43 |
| `PopupLoadSaveRoute` | 1 | 0 | 1 | Scenes/Anthem/A_LoadSaveRoute.xaml:1 |
| `PopupLoadSaveTuneCuration` | 1 | 0 | 1 | Scenes/Anthem/A_LoadSaveTuning.xaml:1 |
| `MapScene` | 1 | 0 | 1 | Scenes/Anthem/A_Map.xaml:1 |
| `ScrollingTextBlock` | 0 | 1 | 1 | Scenes/Anthem/A_MarketplaceAddOnSelect.xaml:105 |
| `VideoSequence` | 1 | 0 | 1 | Scenes/Anthem/A_MotionGraphics.xaml:34 |
| `NotificationPopupControl` | 0 | 1 | 1 | Scenes/Anthem/A_NotificationLayer.xaml:833 |
| `HUD321Control` | 0 | 1 | 1 | Scenes/Anthem/A_NotificationLayer.xaml:838 |
| `DialogueControl` | 0 | 1 | 1 | Scenes/Anthem/A_NotificationLayer.xaml:939 |
| `HUDFullscreenTitleControl` | 1 | 0 | 1 | Scenes/Anthem/A_NotificationLayer.xaml:946 |
| `OptionsMenu` | 1 | 0 | 1 | Scenes/Anthem/A_OptionsMenu.xaml:1 |
| `Button` | 1 | 0 | 1 | Scenes/Anthem/A_OptionsMenu.xaml:741 |
| `MapViewControllerTracking` | 1 | 0 | 1 | Scenes/Anthem/A_PauseMenu.xaml:365 |
| `PhotoAnalysis` | 1 | 0 | 1 | Scenes/Anthem/A_PhotoAnalysis.xaml:1 |
| `PlayerNameSelect` | 1 | 0 | 1 | Scenes/Anthem/A_PlayerNameSelect.xaml:1 |
| `GridListBox` | 0 | 1 | 1 | Scenes/Anthem/A_PopupGridMenuIcons.xaml:54 |
| `FollowedPlayers` | 1 | 0 | 1 | Scenes/Anthem/A_PopupPlayerList.xaml:1 |
| `PostRacePodiumFinish` | 1 | 0 | 1 | Scenes/Anthem/A_PostRacePodiumFinish.xaml:1 |
| `PostRaceTeamFinish` | 1 | 0 | 1 | Scenes/Anthem/A_PostRaceTeamFinish.xaml:1 |
| `PreRaceMenu` | 1 | 0 | 1 | Scenes/Anthem/A_PreRaceMenu.xaml:1 |
| `QuickChatContextSelect` | 1 | 0 | 1 | Scenes/Anthem/A_QuickChatContextSelect.xaml:1 |
| `DVRControls` | 0 | 1 | 1 | Scenes/Anthem/A_ReplayHud.xaml:78 |
| `RivalsMenu` | 1 | 0 | 1 | Scenes/Anthem/A_RivalsMenu.xaml:1 |
| `FZVirtualizingStackPanel` | 1 | 0 | 1 | Scenes/Anthem/A_RuleTreeMenu.xaml:948 |
| `TreeView` | 1 | 0 | 1 | Scenes/Anthem/A_RuleTreeMenu.xaml:1258 |
| `FZMaterialPresetScreenShadow` | 1 | 0 | 1 | Scenes/Anthem/A_ScreenShadow.xaml:12 |
| `XYGraphRenderer` | 0 | 1 | 1 | Scenes/Anthem/A_SelectUpgradePart.xaml:1070 |
| `AuctionStartPopup` | 1 | 0 | 1 | Scenes/Anthem/A_SettingsPopup.xaml:1 |
| `StopAudioTrigger` | 0 | 1 | 1 | Scenes/Anthem/A_SuperTombola.xaml:195 |
| `TelemetryScene` | 1 | 0 | 1 | Scenes/Anthem/A_Telemetry.xaml:1 |
| `AccelGraphRenderer` | 0 | 1 | 1 | Scenes/Anthem/A_Telemetry.xaml:1762 |
| `TuneMenu` | 1 | 0 | 1 | Scenes/Anthem/A_TuningOptions.xaml:1 |
| `TransGraphRenderer` | 0 | 1 | 1 | Scenes/Anthem/A_TuningOptions.xaml:928 |
| `VideoOptions` | 1 | 0 | 1 | Scenes/Anthem/A_VideoOptions.xaml:1 |
| `FZMaterialPresetHDRCalibration` | 0 | 1 | 1 | Scenes/Anthem/A_VideoOptions.xaml:376 |
| `FZTextBox` | 1 | 0 | 1 | Scenes/Anthem/A_VirtualKeyboardPopup.xaml:52 |
| `DiscreteThicknessKeyFrame` | 1 | 0 | 1 | Scenes/Anthem/Loading.xaml:183 |
| `SceneListViewModel` | 0 | 1 | 1 | Scenes/WPF/SceneList.xaml:13 |

### A2. Most used property-element forms (`<Owner.Property>`), top 60 of 223

| Property element | count |
|---|---:|
| `Style.Triggers` | 1058 |
| `Setter.Value` | 704 |
| `MultiDataTrigger.Conditions` | 537 |
| `ControlTemplate.Triggers` | 248 |
| `Page.Resources` | 219 |
| `Style.Resources` | 149 |
| `local:UIPageTransitionManager.TransitionManager` | 146 |
| `local:UIStoryboard.TriggerAnimation` | 144 |
| `Grid.RowDefinitions` | 118 |
| `Grid.ColumnDefinitions` | 115 |
| `DataTrigger.EnterActions` | 113 |
| `DataTemplate.Triggers` | 104 |
| `ControlTemplate.Resources` | 88 |
| `local:FZMaterial.RenderTransform` | 86 |
| `VisualStateManager.VisualStateGroups` | 73 |
| `DynamicData.Data` | 68 |
| `FZButton.DataContext` | 67 |
| `UIStoryboard.TriggerAnimation` | 66 |
| `FZMaterial.Preset` | 66 |
| `Grid.RenderTransform` | 65 |
| `EasingDoubleKeyFrame.EasingFunction` | 62 |
| `local:FZMaterial.Preset` | 61 |
| `local:FZButton.DataContext` | 57 |
| `MultiDataTrigger.EnterActions` | 52 |
| `Decorator.RenderTransform` | 52 |
| `DataTrigger.ExitActions` | 51 |
| `local:EventFire.FzTriggers` | 45 |
| `DataTemplate.Resources` | 42 |
| `UIPageTransitionManager.TransitionManager` | 42 |
| `UserControl.Resources` | 40 |
| `Trigger.EnterActions` | 36 |
| `Trigger.Value` | 36 |
| `MultiDataTrigger.ExitActions` | 29 |
| `DynamicDataItem.Value` | 29 |
| `Trigger.ExitActions` | 27 |
| `VisualStateGroup.Transitions` | 26 |
| `FZMaterial.RenderTransform` | 24 |
| `UIElement.RenderTransform` | 20 |
| `BeginStoryboard.Storyboard` | 19 |
| `MultiDataTrigger.Setters` | 19 |
| `Grid.Style` | 19 |
| `StackPanel.RenderTransform` | 17 |
| `ItemsControl.ItemsPanel` | 15 |
| `FZMaterial.Style` | 15 |
| `local:FZTextBlock.Style` | 15 |
| `Track.Thumb` | 14 |
| `local:FZMaterial.Style` | 14 |
| `MappingConverterEntry.Value` | 14 |
| `ItemsControl.ItemTemplate` | 14 |
| `local:FZMaterial.Effect` | 12 |
| `Grid.LayoutTransform` | 12 |
| `RotateTransform3D.Rotation` | 12 |
| `Style.Setters` | 12 |
| `WrapListBox.Resources` | 11 |
| `LinearGradientBrush.GradientStops` | 10 |
| `Track.DecreaseRepeatButton` | 10 |
| `BeginUIStoryboard.Storyboard` | 10 |
| `ItemsControl.Template` | 10 |
| `DataTrigger.Setters` | 10 |
| `PageInputHandler.Style` | 10 |

### A3. Every markup extension head (`{Head ...}`) found in attribute values

Nested extensions are counted too. Spellings column lists the prefixes seen. Parameters are the named arguments seen anywhere (with counts).

| Head | uses | files | spellings | named parameters (count) | first example |
|---|---:|---:|---|---|---|
| `StaticResource` | 27177 | 369 | StaticResource |  | AnthemApp.xaml:87 |
| `Binding` | 12144 | 347 | Binding | Converter (3995), RelativeSource (3486), ElementName (1139), FallbackValue (1006), Path (296), ConverterParameter (244), Mode (225), Source (207), NotifyOnTargetUpdated (17) | AnthemApp.xaml:90 |
| `x:Static` | 3926 | 187 | x:Static |  | SystemResources.xaml:50 |
| `RelativeSource` | 3459 | 319 | RelativeSource | AncestorType (1910), Mode (61), AncestorLevel (13) | SystemResources.xaml:349 |
| `Loc` | 2454 | 316 | Loc Local:Loc locacl:Loc local.Loc local:Loc |  | Controls/DVRControls.xaml:292 |
| `x:Type` | 1928 | 206 | x:Type |  | AnthemApp.xaml:81 |
| `Type` | 635 | 119 | Type |  | Controls/HUD321Control.xaml:134 |
| `x:Null` | 419 | 108 | x:Null |  | SystemResources.xaml:211 |
| `TemplateBinding` | 418 | 64 | TemplateBinding | Converter (9), ConverterParameter (1) | EditorApp.xaml:17 |
| `Static` | 352 | 42 | Static X:Static |  | Controls/HUDHideSeekCompassControl.xaml:33 |
| `NoCase` | 279 | 94 | NoCase |  | Controls/HUDActivationControl.xaml:291 |
| `DynamicResource` | 216 | 42 | DynamicResource |  | SystemResources.xaml:50 |
| `CompareConverter` | 191 | 20 | CompareConverter | Value (169), NotEqual (141), Equal (137), LessThanOrEqual (3), GreaterThanOrEqual (2), GreaterThan (2), LessThan (1) | Controls/HUDRewardRevealsControl.xaml:565 |
| `Roundtangle` | 156 | 45 | Roundtangle | CornerRadius (135), Softness (8), GradientAngle (7), GradientColorA (6), GradientColorB (6), AlphaMode (4), Saturation (2), BasedOn (1) | Controls/HUDAnnaControl.xaml:1046 |
| `FZBooleanToVisibilityConverter` | 139 | 54 | FZBooleanToVisibilityConverter | UseHidden (23), InvertResult (21) | Controls/HUD321Control.xaml:148 |
| `Convert` | 132 | 28 | Convert | Converter (131), Parameter (24), TargetType (19), Value (1) | Controls/HUDSpeedometerControl.xaml:1228 |
| `LinearTransformConverter` | 123 | 29 | LinearTransformConverter | Scale (72), Add (60) | Controls/HUDAnnaControl.xaml:1182 |
| `MathOperationConverter` | 114 | 33 | MathOperationConverter | Operation (114) | Controls/HUDHideSeekCompassControl.xaml:61 |
| `Null` | 110 | 37 | Null |  | Controls/HUD321Control.xaml:218 |
| `HUDDataBinding` | 106 | 5 | HUDDataBinding | Converter (35), ConverterParameter (15), NotifyOnTargetUpdated (1) | Controls/HUDAnnaControl.xaml:1134 |
| `QuadraticEasing` | 92 | 19 | QuadraticEasing local:QuadraticEasing | EasingMode (90) | Controls/HUDRewardRevealsControl.xaml:262 |
| `Input` | 82 | 20 | Input local:Input | Command (82), Context (82) | Resources/Anthem/Global_DefaultStyles.xaml:528 |
| `NumUnitConverter` | 79 | 27 | NumUnitConverter local:NumUnitConverter | FractionDigits (79), ShowUnit (11), Scale (2), InsertMarkup (1) | Resources/Anthem/Global_Controls.xaml:2250 |
| `StringToUpper` | 71 | 24 | StringToUpper |  | Resources/Anthem/Global_Controls.xaml:2115 |
| `DynamicDataBinding` | 69 | 10 | DynamicDataBinding | FallbackValue (41), Converter (7), ConverterParameter (1) | Resources/Anthem/Global_KitParts.xaml:473 |
| `CircleEasing` | 67 | 14 | CircleEasing local:CircleEasing | EasingMode (15) | Resources/Anthem/Global_KitParts.xaml:554 |
| `LinearEasing` | 63 | 11 | local:LinearEasing |  | Controls/HUDStuntPartyProgressControl.xaml:196 |
| `ExponentialEasing` | 36 | 9 | local:ExponentialEasing | EasingMode (36) | Controls/HUDAnnaControl.xaml:136 |
| `QuarticEasing` | 34 | 20 | QuarticEasing local:QuarticEasing | EasingMode (34) | Controls/HUDRewardRevealsControl.xaml:368 |
| `StringVisConverter` | 32 | 15 | StringVisConverter | UseHidden (1) | Controls/HUDFullscreenTitleControl.xaml:60 |
| `CornerRadius` | 31 | 11 | CornerRadius | BottomLeft (24), TopLeft (19), BottomRight (12), TopRight (7) | Controls/HUDAnnaControl.xaml:1046 |
| `Identifier64` | 31 | 2 | Identifier64 |  | Controls/HUDRewardRevealsControl.xaml:828 |
| `GlassRoundtangle` | 22 | 16 | GlassRoundtangle | BlurAmount (16), CornerRadius (15), BasedOn (5) | Controls/HUDStagedAmbientEventControl.xaml:270 |
| `RoundtangleStroke` | 20 | 11 | RoundtangleStroke | Thickness (20), CornerRadius (16) | Controls/HUD321Control.xaml:174 |
| `CubicEasing` | 19 | 8 | CubicEasing local:CubicEasing | EasingMode (10) | Controls/HUDMinorNotificationControl.xaml:459 |
| `CarOrdinalConverter` | 17 | 6 | CarOrdinalConverter |  | Resources/Anthem/Shared_Bars.xaml:438 |
| `Clamp` | 15 | 8 | Clamp | Min (15), Max (11) | Resources/Anthem/Global_KitParts.xaml:4549 |
| `TileMenuNavigationManager` | 15 | 15 | TileMenuNavigationManager local:TileMenuNavigationManager | Width (3), Height (3) | Scenes/Anthem/A_AuctionHouseMenuTiled.xaml:1 |
| `QuinticEasing` | 10 | 2 | local:QuinticEasing | EasingMode (10) | Controls/HUDRivalsEverywhereControl.xaml:1504 |
| `ExponentialEase` | 10 | 1 | ExponentialEase | EasingMode (10) | Scenes/Anthem/A_PostRaceFinishLine.xaml:119 |
| `TypeCompareConverter` | 9 | 3 | TypeCompareConverter |  | Resources/Anthem/Global_KitParts.xaml:3784 |
| `FZMaterialPresetGlass` | 8 | 4 | FZMaterialPresetGlass | BlurAmount (8) | Controls/HUDChallengeControl.xaml:39 |
| `ScaleTransform` | 8 | 4 | ScaleTransform | ScaleY (5), ScaleX (4) | Controls/HUDStagedAmbientEventControl.xaml:54 |
| `LocalizedResource` | 7 | 4 | local:LocalizedResource |  | Scenes/Anthem/AR_HideSeekPickupActivation.xaml:218 |
| `QuadraticEase` | 7 | 2 | QuadraticEase | EasingMode (7) | Scenes/Anthem/A_PostRaceFinishLine.xaml:125 |
| `CubicEase` | 7 | 3 | CubicEase local:CubicEase | EasingMode (7) | Resources/Anthem/Global_KitParts.xaml:4377 |
| `ElasticEasing` | 6 | 2 | local:ElasticEasing | EasingMode (6), Oscillations (6), Springiness (6) | Scenes/Anthem/AR_OpponentLabel.xaml:120 |
| `Margin` | 5 | 4 | Margin | Bottom (5), Left (4), Right (4), Top (3) | Scenes/Anthem/A_CampaignCollectionCategories.xaml:609 |
| `StringFormatConverter` | 4 | 3 | StringFormatConverter |  | Controls/HUDRivalsEverywhereControl.xaml:1355 |
| `TrimInlineMarkupConverter` | 4 | 2 | TrimInlineMarkupConverter |  | Resources/Anthem/Global_Converters.xaml:189 |
| `TranslateTransform` | 3 | 1 | TranslateTransform | X (3) | Scenes/Anthem/A_BatchRewardsPopup.xaml:204 |
| `SineEase` | 3 | 1 | SineEase | EasingMode (3) | Scenes/Anthem/A_PostRaceFinishLine.xaml:166 |
| `CarClassConverter` | 2 | 1 | CarClassConverter | AllowInvalidClassID (2) | Resources/Anthem/Global_KitParts.xaml:1839 |
| `RotateTransform` | 2 | 1 | RotateTransform | Angle (2) | Scenes/Anthem/A_CampaignMilestoneReward.xaml:295 |
| `TypeOfConverter` | 2 | 1 | TypeOfConverter |  | Scenes/Anthem/A_FestivalPassScene.xaml:3105 |
| `CarStatsToDoubleCollectionConverter` | 2 | 1 | CarStatsToDoubleCollectionConverter |  | Scenes/Anthem/A_LoadSaveTuning.xaml:651 |
| `SkewTransform` | 1 | 1 | SkewTransform | AngleX (1) | Controls/HUDStagedAmbientEventControl.xaml:102 |
| `PIConverter` | 1 | 1 | PIConverter |  | Resources/Anthem/Global_KitParts.xaml:1867 |
| `ElapsedTimeConverter` | 1 | 1 | ElapsedTimeConverter | UsePositiveSign (1), ForceMilliseconds (1), HideMilliseconds (1), NumDecimalsToShow (1) | Scenes/Anthem/A_FontTestMenu.xaml:36 |
| `SolidColorBrush` | 1 | 1 | SolidColorBrush | Color (1) | Scenes/Anthem/A_HorizonOpenMenu.xaml:418 |
| `XAMLVWPThumbnailSeparatorPlacement` | 1 | 1 | XAMLVWPThumbnailSeparatorPlacement |  | Scenes/Anthem/A_PopupThumbnailOptions.xaml:164 |
| `FZMaterialPresetRoundtangle` | 1 | 1 | FZMaterialPresetRoundtangle | CornerRadius (1) | Scenes/Anthem/A_PropPlacementHud.xaml:174 |
| `XAMLVWPSeparatorPlacement` | 1 | 1 | XAMLVWPSeparatorPlacement | InitialSeparator (1) | Scenes/Anthem/A_QuickChatContextSelect.xaml:166 |
| `QuarticEase` | 1 | 1 | QuarticEase | EasingMode (1) | Scenes/Anthem/A_WelcomeToHorizon.xaml:25 |
| `AbbreviatedTimeConverter` | 1 | 1 | AbbreviatedTimeConverter |  | Scenes/Anthem/A_WhatsNext.xaml:77 |

### A4. Every attached property (`Owner.Property="..."` attribute), 114 distinct

`local:` and unprefixed spellings are merged. Grid/DockPanel/Canvas/Storyboard ones are standard WPF.

| Attached property | uses | files | first example |
|---|---:|---:|---|
| `Storyboard.TargetProperty` | 2270 | 158 | AnthemApp.xaml:108 |
| `Storyboard.TargetName` | 2223 | 151 | SystemResources.xaml:1163 |
| `DockPanel.Dock` | 961 | 158 | SystemResources.xaml:1006 |
| `Grid.Row` | 724 | 68 | SystemResources.xaml:813 |
| `Grid.Column` | 647 | 67 | SystemResources.xaml:302 |
| `BindingProxy.A` | 419 | 101 | Controls/HUDAnnaControl.xaml:1473 |
| `TriggerAnimation.KeyTime` | 406 | 42 | Controls/HUDAnnaControl.xaml:299 |
| `BindingProxy.B` | 303 | 37 | Controls/HUDAnnaControl.xaml:1729 |
| `ScreenReader.LineType` | 134 | 68 | Controls/HUDAnnaControl.xaml:1036 |
| `ScreenReader.Event` | 134 | 68 | Controls/HUDAnnaControl.xaml:1036 |
| `Grid.ColumnSpan` | 104 | 22 | SystemResources.xaml:295 |
| `Canvas.Top` | 103 | 10 | Resources/Anthem/Global_Controls.xaml:722 |
| `HUDData.Type` | 95 | 9 | Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:51 |
| `ScreenReader.Line` | 94 | 54 | Controls/HUDAnnaControl.xaml:1197 |
| `Grid.RowSpan` | 79 | 18 | Controls/HUDMajorNotificationControl.xaml:312 |
| `Canvas.Left` | 76 | 11 | Resources/Anthem/Global_Controls.xaml:810 |
| `BindingProxy.C` | 73 | 5 | Resources/Anthem/Shared_EventBlueprints.xaml:1789 |
| `Panel.ZIndex` | 69 | 43 | SystemResources.xaml:1294 |
| `KeyboardNavigation.DirectionalNavigation` | 67 | 46 | SystemResources.xaml:393 |
| `ControllerButtonPanel.BDescription` | 62 | 62 | Scenes/Anthem/A_AmbientChallengeLeaderboard.xaml:251 |
| `MultiStringFormatter.Format` | 59 | 45 | Controls/HUDAnnaControl.xaml:1059 |
| `ControllerButtonPanel.ADescription` | 57 | 57 | Scenes/Anthem/A_BlueprintSettings.xaml:100 |
| `RoutedEventCommand.Action` | 57 | 34 | Resources/Anthem/Shared_Leaderboard.xaml:1419 |
| `MultiStringFormatter.Param0` | 54 | 38 | Controls/HUDAnnaControl.xaml:1059 |
| `FocusOnPageFocusGained.SelectorSelectedItem` | 54 | 52 | Scenes/Anthem/A_AuctionOptions.xaml:51 |
| `UIPageTransitionManager.TransitionIndex` | 51 | 28 | Resources/Anthem/Shared_Rivals.xaml:203 |
| `EventFireTrigger.Event` | 51 | 15 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:801 |
| `AutoScroll.AllowScrolling` | 42 | 31 | Controls/DVRControls.xaml:260 |
| `ScreenReader.ControlType` | 41 | 28 | Controls/DVRControls.xaml:260 |
| `MultiStringFormatter.Param1` | 40 | 27 | Controls/HUDAnnaControl.xaml:1059 |
| `ScreenReader.SelectedCount` | 34 | 30 | Controls/DVRControls.xaml:260 |
| `ScreenReader.SelectedNumber` | 34 | 30 | Controls/DVRControls.xaml:260 |
| `Canvas.Right` | 33 | 6 | Resources/Anthem/Global_Controls.xaml:722 |
| `ManualPassthroughProperty.Input` | 29 | 13 | Resources/Anthem/Shared_CarSelect.xaml:973 |
| `TileMenuNavigationManager.GridX` | 26 | 3 | Scenes/Anthem/A_BucketListBlueprintTypeSelect.xaml:157 |
| `TileMenuNavigationManager.GridY` | 26 | 3 | Scenes/Anthem/A_BucketListBlueprintTypeSelect.xaml:157 |
| `BlendValue.Input` | 25 | 14 | Controls/HUDRewardRevealsControl.xaml:771 |
| `BlendValue.InputChangedStoryboard` | 25 | 15 | Controls/HUDRewardRevealsControl.xaml:771 |
| `MultiDataConversion.TargetType` | 23 | 16 | Controls/HUDSpeedometerControl.xaml:2521 |
| `MultiDataConversion.Value` | 23 | 16 | Controls/HUDSpeedometerControl.xaml:2521 |
| `MultiDataConversion.Parameter` | 23 | 16 | Controls/HUDSpeedometerControl.xaml:2521 |
| `MultiDataConversion.Converter` | 23 | 16 | Controls/HUDSpeedometerControl.xaml:2521 |
| `TileMenuNavigationManager.InitialSelection` | 20 | 12 | Scenes/Anthem/A_AuctionHouseMenuTiled.xaml:55 |
| `Storyboard.Target` | 19 | 9 | Resources/Anthem/Global_KitParts.xaml:1389 |
| `RoutedEventCommand.Action2` | 19 | 10 | Scenes/Anthem/A_CharacterCustomisation.xaml:443 |
| `PropertySetter.Property` | 18 | 14 | Resources/Anthem/Shared_TextMenus.xaml:503 |
| `ControllerButtonPanel.XDescription` | 17 | 17 | Scenes/Anthem/A_AmbientChallengeLeaderboard.xaml:251 |
| `MotionBlurEffect.MotionBlurPositionXControl` | 17 | 8 | Scenes/Anthem/A_CharacterCustomisation.xaml:320 |
| `TileMenuNavigationManager.TextColorScheme` | 15 | 5 | Scenes/Anthem/A_CreateEventlabMenu.xaml:100 |
| `BlendValue.BlendFromPreviousOutput` | 15 | 10 | Controls/HUDRewardRevealsControl.xaml:771 |
| `AttachedTileMenu.TileMenuNavigationManager` | 15 | 15 | Scenes/Anthem/A_AuctionHouseMenuTiled.xaml:1 |
| `VirtualizingStackPanel.VirtualizationMode` | 14 | 13 | Resources/Anthem/Shared_Leaderboard.xaml:332 |
| `ManualPassthroughProperty.Allowed` | 14 | 10 | Resources/Anthem/Shared_CarSelect.xaml:973 |
| `EventFireTrigger.TargetName` | 14 | 5 | Controls/HUDEliminatorUpgradeChoiceControl.xaml:848 |
| `ZPanel.ZOffset` | 14 | 11 | Resources/Anthem/Shared_Carousel.xaml:324 |
| `PropertySetter.Value` | 12 | 11 | Resources/Anthem/Shared_TextMenus.xaml:503 |
| `ZPanel.ZIndex` | 11 | 8 | Controls/HUDAnnaControl.xaml:1628 |
| `ZPanel.DisableClipping` | 11 | 9 | Controls/HUDMinorNotificationControl.xaml:314 |
| `BindingProxy.AlwaysValidNumeric` | 11 | 5 | Controls/HUDSpeedometerControl.xaml:2521 |
| `ZPanel.SortByDepth` | 10 | 4 | Resources/Anthem/Shared_Bars.xaml:368 |
| `BlendValue.ShouldSkipInitialInputChange` | 10 | 8 | Resources/Anthem/Global_KitParts.xaml:1131 |
| `Canvas.Bottom` | 9 | 5 | Resources/Anthem/Shared_Campaign.xaml:232 |
| `AttachedRoutedEventCommand.RoutedEvent` | 9 | 5 | Scenes/Anthem/A_BucketListBlueprintCarousel.xaml:256 |
| `AttachedRoutedEventCommand.Command` | 9 | 5 | Scenes/Anthem/A_BucketListBlueprintCarousel.xaml:256 |
| `MotionBlurEffect.MotionBlurPositionYControl` | 9 | 6 | Resources/Anthem/Resources_SuperTombola.xaml:614 |
| `FzMediaElementExtension.Loop` | 9 | 9 | Scenes/Anthem/A_Billboard.xaml:13 |
| `TileMenuNavigationManager.TileState` | 8 | 3 | Scenes/Anthem/A_DestinationMenu.xaml:156 |
| `TextBlockInlineMarkup.Markup` | 8 | 4 | Scenes/Anthem/A_LabyrinthAnnouncement.xaml:277 |
| `TextBlockInlineMarkup.ResourceBaseName` | 8 | 4 | Scenes/Anthem/A_LabyrinthAnnouncement.xaml:277 |
| `PropertyChangeHistory.Input` | 8 | 4 | Controls/HUDRivalsEverywhereControl.xaml:3676 |
| `BlendValue.SkipInitialInputChanges` | 8 | 5 | Resources/Anthem/Shared_Carousel.xaml:951 |
| `MultiStringFormatter.Param2` | 8 | 7 | Resources/Anthem/Shared_AuctionHouse.xaml:1003 |
| `FocusManager.IsFocusScope` | 7 | 6 | Controls/DVRControls.xaml:231 |
| `ScrollViewer.CanContentScroll` | 7 | 7 | Scenes/Anthem/A_AmbientChallengeLeaderboard.xaml:277 |
| `ControllerButtonPanel.YDescription` | 7 | 7 | Scenes/Anthem/A_DesignSearch.xaml:64 |
| `LastBinding.Input` | 6 | 3 | Resources/Anthem/Shared_Campaign.xaml:288 |
| `FZScrollViewer.IsAtTop` | 6 | 5 | Resources/Anthem/Shared_GridMenus.xaml:396 |
| `FZScrollViewer.IsAtBottom` | 6 | 5 | Resources/Anthem/Shared_GridMenus.xaml:396 |
| `AncestorPropertySetter.Type` | 6 | 4 | Controls/NotificationPopupControl.xaml:479 |
| `AncestorPropertySetter.Property` | 6 | 4 | Controls/NotificationPopupControl.xaml:479 |
| `AncestorPropertySetter.Value` | 6 | 4 | Controls/NotificationPopupControl.xaml:479 |
| `ScrollViewer.VerticalScrollBarVisibility` | 5 | 4 | Scenes/Anthem/A_BenchmarkResults.xaml:412 |
| `RoutedEventCommand.Action3` | 5 | 3 | Scenes/Anthem/A_IconTestMap.xaml:173 |
| `ScreenReader.InterruptBehavior` | 5 | 5 | Scenes/Anthem/A_CampaignEventSelect.xaml:466 |
| `FocusSelf.WhenTrue` | 4 | 4 | Resources/Anthem/Shared_OptionsScreens.xaml:361 |
| `AncestorPropertySetter.AttachedPropertyType` | 4 | 2 | Controls/NotificationPopupControl.xaml:479 |
| `AncestorPropertySetter.AllowParentBindingFailure` | 4 | 2 | Controls/NotificationPopupControl.xaml:479 |
| `KeyboardNavigation.TabNavigation` | 3 | 2 | SystemResources.xaml:1289 |
| `AttachedTextureContextLoader.TextureContext` | 3 | 1 | Controls/HUDRaceVersusControl.xaml:283 |
| `AttachedTextureContextLoader.ContextFilterSource` | 3 | 1 | Controls/HUDRaceVersusControl.xaml:283 |
| `MultiDataConversion.Output` | 3 | 2 | Controls/HUDSpeedometerControl.xaml:2521 |
| `UIPageTransitionManager.TransitionTags` | 3 | 3 | Resources/Anthem/Global_Controls.xaml:2338 |
| `FocusManager.FocusedElement` | 3 | 3 | Scenes/Anthem/A_DebugCarRestrictionsGenerator.xaml:1 |
| `ZPanel.TransformOrigin` | 3 | 3 | Controls/HUDHideSeekCompassControl.xaml:402 |
| `CollectionIndexer.Collection` | 3 | 3 | Scenes/Anthem/A_CarSelect.xaml:697 |
| `KeyboardNavigation.TabIndex` | 2 | 1 | SystemResources.xaml:1294 |
| `FindVisualOffset.SelectedItem` | 2 | 2 | Scenes/Anthem/A_CampaignEventSelect.xaml:529 |
| `FocusOnPageFocusGained.VirtualizingSelectorSelectedItem` | 2 | 2 | Scenes/Anthem/A_HUDOptions.xaml:181 |
| `FocusOnPageFocusGained.Self` | 2 | 2 | Scenes/Anthem/A_LivePreviewPopup.xaml:23 |
| `ForzaScene.SelectCommand` | 2 | 2 | Scenes/Anthem/A_OptionsPopup.xaml:1 |
| `MinValue.A` | 2 | 1 | Scenes/Anthem/A_PostRaceBucketListStarsWithInput.xaml:107 |
| `MinValue.B` | 2 | 1 | Scenes/Anthem/A_PostRaceBucketListStarsWithInput.xaml:107 |
| `ScreenReader.PageRequiresKeyboardFocusWithin` | 2 | 2 | Scenes/Anthem/A_PostRaceEventResults.xaml:1 |
| `VirtualizingStackPanel.IsVirtualizing` | 2 | 2 | Scenes/Anthem/A_RuleTreeMenu.xaml:1258 |
| `MultiStringFormatter.Output` | 1 | 1 | Controls/HUDAnnaControl.xaml:1059 |
| `FocusOnMouseOverBehaviour.Self` | 1 | 1 | Resources/Anthem/Shared_GridMenus.xaml:298 |
| `TextElement.FontFamily` | 1 | 1 | Scenes/Anthem/A_BatchRewardsPopup.xaml:455 |
| `MultiStringFormatter.Param3` | 1 | 1 | Scenes/Anthem/A_CampaignCollectionRoot.xaml:111 |
| `KeyboardNavigation.ControlTabNavigation` | 1 | 1 | Scenes/Anthem/A_ColorSelect.xaml:568 |
| `DialogueControl.TextHeight` | 1 | 1 | Scenes/Anthem/A_NotificationLayer.xaml:630 |
| `AttachedRoutedEventCommand2.Command` | 1 | 1 | Scenes/Anthem/A_RuleTreeMenu.xaml:1258 |
| `AttachedRoutedEventCommand2.RoutedEvent` | 1 | 1 | Scenes/Anthem/A_RuleTreeMenu.xaml:1258 |
| `ControllerButtonPanel.StartDescription` | 1 | 1 | Scenes/Anthem/A_UpgradeBasket.xaml:240 |
| `TileMenuNavigationManager.GridHeight` | 1 | 1 | Scenes/Anthem/A_UserContentShowroom.xaml:432 |

### A5. Keyed converter definitions by class (1344 keyed definitions)

| Class | keyed defs | files | attributes used (count) | first example |
|---|---:|---:|---|---|
| `MappingConverter` | 1090 | 179 | Default (684), CheckEnumKey (70) | Controls/HUD321Control.xaml:110 `A_CountdownValueToMargin` |
| `MultiConverter` | 94 | 34 | ConvertNullValues (14) | Controls/HUDEliminatorProgressControl.xaml:74 `A_Converter_VisibleIfGreaterThanZero` |
| `LinearTransformConverter` | 78 | 48 | Scale (52), Add (25), Sub (8), CeilOutput (1), Round (1), CeilInput (1) | Controls/HUDAnnaControl.xaml:38 `A_Converter_TotalMaxHistoryItemHeight` |
| `NumUnitConverter` | 29 | 16 | FractionDigits (29), ShowUnit (20), PositiveSign (4), InsertMarkup (3), MinDigits (3), Add (1), FormatString (1), Scale (1) | Controls/HUDChallengeControl.xaml:298 `A_NumUnitConverter_SecondaryProgress` |
| `XPConverter` | 7 | 4 | ColorConverter (4), StyleConverter (4), StringMode (1) | Resources/Anthem/Global_Converters.xaml:246 `A_XPConverter_Text` |
| `FZBooleanToVisibilityConverter` | 6 | 1 | InvertResult (6), UseHidden (2) | Resources/Anthem/Global_Converters.xaml:8 `A_Converter_BoolToVis` |
| `StringVisConverter` | 6 | 3 | InvertResult (2), UseHidden (2) | Resources/Anthem/Global_Converters.xaml:14 `A_StringVisConverter` |
| `WristbandConverter` | 5 | 4 | ColorConverter (4), StyleConverter (4) | Resources/Anthem/Global_Converters.xaml:244 `A_WristbandConverter_Text` |
| `StringSubstitutionConverter` | 4 | 4 |  | Controls/NotificationPopupControl.xaml:392 `A_Converter_NotificationMarkupSubstitution` |
| `CompareConverter` | 4 | 4 | Value (2), Equal (2), NotEqual (2) | Resources/Anthem/Global_Converters.xaml:7 `A_CompareConverter` |
| `AnglePositionConverter` | 2 | 1 | Cosine (2), ResultScale (2) | Controls/HUDAnnaControl.xaml:467 `A_AnglePositionConverter_NorthX` |
| `BooleanToVisibilityConverter` | 2 | 2 |  | Resources/Anthem/Shared_CarLabel.xaml:7 `BoolVisConverter` |
| `ElapsedTimeConverter` | 1 | 1 |  | Controls/HUDMiniLeaderboardControl.xaml:394 `A_Converter_ElapsedTime` |
| `HorizonOpenXPConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:249 `A_HorizonOpenXPConverter` |
| `TimeDurationNarrationConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:250 `A_TimeDurationNarrationConverter` |
| `CarClassConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:251 `A_CarClassConverter` |
| `PIConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:252 `A_PIConverter` |
| `DriveTypeConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:253 `A_DriveTypeConverter` |
| `PowertrainConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:254 `A_PowertrainConverter` |
| `AbbreviatedTimeConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:270 `A_Converter_AbbreviatedTime` |
| `GamerPicConverter` | 1 | 1 | FallbackValue (1) | Resources/Anthem/Global_Converters.xaml:276 `A_GamerPicConverter` |
| `TypeSafeConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:286 `A_TypeSafeConverter` |
| `TypeOfConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:287 `A_TypeOfConverter` |
| `StringFormatConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:466 `A_Converter_StringFormatConverter` |
| `TrimInlineMarkupConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:580 `A_Converter_TrimInlineMarkup` |
| `FZGridLengthConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:650 `H_FZGridLengthConverter` |
| `IsANumberConverter` | 1 | 1 |  | Resources/Anthem/Global_Converters.xaml:652 `H_IsANumberConverter` |
| `BadgeIdToPathConverter` | 1 | 1 |  | Resources/Anthem/Global_DefaultStyles.xaml:621 `BadgeIdToPathConverter` |
| `MarkupConverter` | 1 | 1 |  | Scenes/Anthem/A_FestivalPassScene.xaml:311 `A_MarkupConverter_RewardGoalScore` |

#### A5b. Every keyed converter in `Resources/Anthem/Global_Converters.xaml` (global scope)

| line | key | class | inline attributes |
|---:|---|---|---|
| 7 | `A_CompareConverter` | `CompareConverter` |  |
| 8 | `A_Converter_BoolToVis` | `FZBooleanToVisibilityConverter` | InvertResult=false |
| 9 | `A_Converter_BoolToVis_Inverted` | `FZBooleanToVisibilityConverter` | InvertResult=true |
| 10 | `A_FZBooleanToVisibilityConverter` | `FZBooleanToVisibilityConverter` | InvertResult=false |
| 11 | `A_FZBooleanToVisibilityConverter_Inverse` | `FZBooleanToVisibilityConverter` | InvertResult=true |
| 12 | `A_FZBooleanToVisibilityConverter_UseHidden` | `FZBooleanToVisibilityConverter` | UseHidden=true, InvertResult=false |
| 13 | `A_FZBooleanToVisibilityConverter_UseHidden_Inverse` | `FZBooleanToVisibilityConverter` | UseHidden=true, InvertResult=true |
| 14 | `A_StringVisConverter` | `StringVisConverter` |  |
| 15 | `A_StringVisConverter_Inverse` | `StringVisConverter` | InvertResult=true |
| 16 | `A_StringVisConverter_UseHidden` | `StringVisConverter` | UseHidden=true |
| 17 | `A_StringVisConverter_UseHidden_Inverse` | `StringVisConverter` | UseHidden=true, InvertResult=true |
| 19 | `H_TrueIfNotNull` | `MappingConverter` |  |
| 31 | `H_TrueIfNull` | `MappingConverter` |  |
| 43 | `H_IndexToNumberConverter` | `MultiConverter` |  |
| 49 | `H_CollapseIfZeroOrOne` | `MappingConverter` | Default={x:Static Visibility.Visible} |
| 59 | `H_TrueIfEqual` | `MappingConverter` |  |
| 71 | `H_CollapseIfLessThanZero` | `MultiConverter` |  |
| 88 | `H_CollapseIfLessThanOne` | `MultiConverter` |  |
| 105 | `H_VisibleIfLessThanOne` | `MultiConverter` |  |
| 122 | `H_VisibleIfGreaterThanZero` | `MultiConverter` | ConvertNullValues=True |
| 140 | `H_VisibleIfGreaterThanOne` | `MultiConverter` | ConvertNullValues=True |
| 158 | `H_InvertConverter` | `MultiConverter` | ConvertNullValues=True |
| 168 | `H_ReciprocalConverter` | `MultiConverter` | ConvertNullValues=True |
| 178 | `H_TextForDisplayToTextForScreenReader` | `MultiConverter` |  |
| 193 | `A_Converter_VisibleWhenNotNull` | `MappingConverter` | Default={x:Static Visibility.Visible} |
| 199 | `A_Converter_XPTierToGradientColorA` | `MappingConverter` |  |
| 214 | `A_Converter_XPTierToGradientColorB` | `MappingConverter` |  |
| 229 | `A_Converter_XPTierToReadableColor` | `MappingConverter` |  |
| 244 | `A_WristbandConverter_Text` | `WristbandConverter` | ColorConverter={StaticResource A_Converter_XPTierToReadableColor} |
| 246 | `A_XPConverter_Text` | `XPConverter` | ColorConverter={StaticResource A_Converter_XPTierToReadableColor} |
| 248 | `A_XPConverter_Prestige` | `XPConverter` | StringMode={x:Static local:XPConverterStringMode.Prestige} |
| 249 | `A_HorizonOpenXPConverter` | `HorizonOpenXPConverter` |  |
| 250 | `A_TimeDurationNarrationConverter` | `TimeDurationNarrationConverter` |  |
| 251 | `A_CarClassConverter` | `CarClassConverter` |  |
| 252 | `A_PIConverter` | `PIConverter` |  |
| 253 | `A_DriveTypeConverter` | `DriveTypeConverter` |  |
| 254 | `A_PowertrainConverter` | `PowertrainConverter` |  |
| 255 | `A_NumUnitConverter_ShowUnit_0dp` | `NumUnitConverter` | FractionDigits=0, ShowUnit=true |
| 256 | `A_NumUnitConverter_ShowUnit_0dp_InsertMarkup` | `NumUnitConverter` | FractionDigits=0, ShowUnit=true, InsertMarkup=True |
| 257 | `A_NumUnitConverter_ShowUnit_0dp_Positive` | `NumUnitConverter` | FractionDigits=0, ShowUnit=true, PositiveSign=True |
| 258 | `A_NumUnitConverter_ShowUnit_2dp_InsertMarkup` | `NumUnitConverter` | FractionDigits=2, ShowUnit=True, InsertMarkup=True |
| 259 | `A_NumUnitConverter_NoUnit_0dp` | `NumUnitConverter` | FractionDigits=0, ShowUnit=false |
| 260 | `A_NumUnitConverter_NoUnit_0dp_InsertMarkup` | `NumUnitConverter` | FractionDigits=0, ShowUnit=false, InsertMarkup=True |
| 261 | `A_NumUnitConverter_NoUnit_1dp` | `NumUnitConverter` | FractionDigits=1, ShowUnit=false |
| 262 | `A_NumUnitConverter_Min2Digits_0dp` | `NumUnitConverter` | MinDigits=2, FractionDigits=0, ShowUnit=false |
| 263 | `A_IntToFloatConverter` | `LinearTransformConverter` |  |
| 264 | `A_AddOneConverter` | `LinearTransformConverter` | Add=1 |
| 266 | `A_IndexToNumberConverter` | `MultiConverter` |  |
| 270 | `A_Converter_AbbreviatedTime` | `AbbreviatedTimeConverter` |  |
| 276 | `A_GamerPicConverter` | `GamerPicConverter` | FallbackValue={StaticResource A_BitmapImage_GamerPicFallback} |
| 282 | `H_Converter_CollapsedIfNull` | `MappingConverter` | Default=Visible |
| 286 | `A_TypeSafeConverter` | `TypeSafeConverter` |  |
| 287 | `A_TypeOfConverter` | `TypeOfConverter` |  |
| 289 | `A_Converter_Season_To_Color` | `MappingConverter` | Default=#FF414141 |
| 297 | `A_Converter_Season_To_String` | `MappingConverter` |  |
| 304 | `A_Converter_Season_To_String_Highlight` | `MappingConverter` |  |
| 311 | `A_Converter_Season_To_String_Global` | `MappingConverter` |  |
| 318 | `A_Converter_Season_To_ShortForm_String` | `MappingConverter` |  |
| 326 | `A_Converter_ProgressionThreadIdToColor` | `MappingConverter` |  |
| 371 | `A_Converter_RarityToColor` | `MappingConverter` | Default=#FFFFFFFF |
| 380 | `A_Converter_RarityToNameString` | `MappingConverter` | CheckEnumKey=XAMLRarity |
| 390 | `A_Converter_RarityToUpperNameString` | `MultiConverter` |  |
| 395 | `A_Converter_CarRarityToTextColor` | `MappingConverter` | Default={StaticResource H_Color_Primary_White} |
| 399 | `A_Converter_RewardTypeToIcon` | `MappingConverter` |  |
| 415 | `H_Converter_RewardTypeToIconEffect` | `MappingConverter` | Default={x:Null} |
| 423 | `A_Converter_RewardSubTypeToIcon` | `MappingConverter` |  |
| 427 | `A_Converter_PrizeTypeToImageSource_Badge` | `MappingConverter` | Default=game:\Media\UI\Textures\Data_Bound\Reward\prize_icon.png |
| 433 | `A_Converter_RewardTypeToString` | `MappingConverter` |  |
| 449 | `A_Converter_RewardTypeToNewString` | `MappingConverter` |  |
| 466 | `A_Converter_StringFormatConverter` | `StringFormatConverter` |  |
| 469 | `A_NumUnitConverter_NoUnit_0dp_WithMultiplier` | `MultiConverter` |  |
| 480 | `A_Converter_Boolean_Invert` | `MappingConverter` |  |
| 485 | `A_Converter_TrueIfNotNull` | `MappingConverter` | Default={StaticResource A_Boolean_True} |
| 489 | `A_Converter_Categories_CountToVisibility` | `MappingConverter` | Default={x:Static Visibility.Visible} |
| 494 | `A_Converter_RewardTypeShouldUseNoRarityColor` | `MappingConverter` | Default={StaticResource A_Boolean_True} |
| 507 | `A_Converter_LockState_To_Boolean` | `MappingConverter` | Default={StaticResource A_Boolean_False}, CheckEnumKey=LockState |
| 517 | `A_ObjectToStringConverter` | `MultiConverter` |  |
| 521 | `A_CarClassToStringConverter` | `MultiConverter` |  |
| 525 | `A_PowertrainToStringConverter` | `MultiConverter` |  |
| 529 | `A_Converter_VisibleIfEqual` | `MappingConverter` | Default={x:Static Visibility.Collapsed} |
| 533 | `A_Converter_VisibleIfGreaterThan` | `MappingConverter` | Default={x:Static Visibility.Collapsed} |
| 537 | `A_Converter_VisibleIfGreaterThan_UseHidden` | `MappingConverter` | Default={x:Static Visibility.Hidden} |
| 541 | `A_Converter_VisibleIfLessThan` | `MappingConverter` | Default={x:Static Visibility.Collapsed} |
| 545 | `A_Converter_VisibleIfGreaterThanOrEqual` | `MappingConverter` | Default={x:Static Visibility.Collapsed} |
| 555 | `A_Converter_VisibleIfGreaterThanZero` | `MultiConverter` |  |
| 559 | `A_Converter_VisibleIfGreaterThanZero_UseHidden` | `MultiConverter` |  |
| 563 | `A_Converter_VisibleIfGreaterOrEqualZero` | `MultiConverter` |  |
| 567 | `A_Converter_VisibleIfLessThanZero` | `MultiConverter` |  |
| 571 | `A_Converter_VisibleIfGreaterOrEqualOne` | `MultiConverter` |  |
| 575 | `A_Converter_VisibleIfLessThanOne` | `MultiConverter` |  |
| 580 | `A_Converter_TrimInlineMarkup` | `TrimInlineMarkupConverter` |  |
| 582 | `A_Converter_NewlinesToVoicedLineSeparator` | `StringSubstitutionConverter` |  |
| 586 | `A_Converter_TrimInlineMarkupAndNewlines` | `MultiConverter` |  |
| 591 | `A_Converter_TrimInlineMarkupAndToUpper` | `MultiConverter` |  |
| 596 | `A_Converter_SubtitlesFontSizeValue` | `LinearTransformConverter` | Sub=18, Add=1 |
| 600 | `A_MappingConverter_ShowMassUnlockPanelStateToADescription` | `MappingConverter` | Default={local:Loc HelpButtons.IDS_Select} |
| 605 | `H_Converter_IsTrackDefault` | `MappingConverter` | Default={StaticResource A_Boolean_False} |
| 610 | `H_Converter_IsTrackNotAnExpansion` | `MappingConverter` | Default={StaticResource A_Boolean_False} |
| 615 | `H_Converter_TileStateDisabledOnTrackDefault` | `MappingConverter` | Default={Static TileState.Enabled} |
| 620 | `H_Converter_IsTrackExpansionOne` | `MappingConverter` | Default={StaticResource A_Boolean_False} |
| 625 | `H_Converter_IsTrackExpansionTwo` | `MappingConverter` | Default={StaticResource A_Boolean_False} |
| 630 | `H_Converter_TileStateDisabledOnTrackExpansionOne` | `MappingConverter` | Default={Static TileState.Enabled} |
| 635 | `H_Converter_TileStateDisabledOnTrackExpansionTwo` | `MappingConverter` | Default={Static TileState.Enabled} |
| 640 | `H_Converter_InvertTileState` | `MappingConverter` | Default={Static TileState.Enabled} |
| 646 | `H_Converter_VisibleIfAccolade` | `MappingConverter` | Default={Static Visibility.Collapsed} |
| 650 | `H_FZGridLengthConverter` | `FZGridLengthConverter` |  |
| 652 | `H_IsANumberConverter` | `IsANumberConverter` |  |
| 654 | `H_NumberToVisibilityConverter` | `MultiConverter` |  |
| 663 | `H_Converter_CampaignToColour` | `MappingConverter` | Default= |
| 671 | `H_Converter_CampaignToTitleBlock` | `MappingConverter` | Default= |
| 679 | `H_Converter_CampaignToItemTexture` | `MappingConverter` | Default= |
| 688 | `A_MappingConverter_PickupType_To_Name` | `MappingConverter` |  |
| 701 | `A_MappingConverter_PickupType_To_Name_UpperCase` | `MappingConverter` |  |

### A6. RoutedEvent values (EventTrigger, RaiseRoutedEvent and similar)

| RoutedEvent | uses | first example |
|---|---:|---|
| `UIElement.MouseLeftButtonUp` | 30 | Resources/Anthem/Shared_Leaderboard.xaml:364 |
| `UIElement.MouseLeftButtonDown` | 22 | Resources/Anthem/Global_Controls.xaml:1497 |
| `FrameworkElement.Loaded` | 20 | Resources/Anthem/Global_Transitions.xaml:425 |
| `Binding.TargetUpdated` | 16 | Controls/HUDSkillTokenControl.xaml:105 |
| `UIElement.MouseLeave` | 12 | Scenes/Anthem/A_CharacterCustomisation.xaml:448 |
| `Keyboard.GotKeyboardFocus` | 9 | Controls/DVRControls.xaml:305 |
| `Selector.Selected` | 8 | Resources/Anthem/Global_KitParts.xaml:1544 |
| `UIElement.MouseEnter` | 8 | Scenes/Anthem/A_CharacterCustomisation.xaml:445 |
| `Mouse.MouseUp` | 2 | Scenes/Anthem/A_IconTestMap.xaml:34 |
| `Loaded` | 2 | Scenes/Anthem/A_PreraceCutsceneTrackName2Panel.xaml:86 |
| `ControllerButtonPanel.ShowControllerButtonPanel` | 1 | Resources/Anthem/Shared_Bars.xaml:681 |
| `ControllerButtonPanel.ShowControllerButtonPanelInstant` | 1 | Resources/Anthem/Shared_Bars.xaml:684 |
| `ControllerButtonPanel.HideControllerButtonPanel` | 1 | Resources/Anthem/Shared_Bars.xaml:687 |
| `ControllerButtonPanel.HideControllerButtonPanelInstant` | 1 | Resources/Anthem/Shared_Bars.xaml:690 |
| `NextSel` | 1 | Resources/Anthem/Shared_LiveTile.xaml:92 |
| `PrevSel` | 1 | Resources/Anthem/Shared_LiveTile.xaml:95 |
| `ItemsSelector.PrevSel` | 1 | Scenes/Anthem/A_CampaignCollectionItems.xaml:777 |
| `ItemsSelector.NextSel` | 1 | Scenes/Anthem/A_CampaignCollectionItems.xaml:780 |
| `PreviewNextSel` | 1 | Scenes/Anthem/A_InputOptions.xaml:170 |
| `PreviewPrevSel` | 1 | Scenes/Anthem/A_InputOptions.xaml:173 |
| `LostKeyboardFocus` | 1 | Scenes/Anthem/A_InputOptions.xaml:176 |
| `GotKeyboardFocus` | 1 | Scenes/Anthem/A_InputOptions.xaml:179 |

### A7. `Property` values on Trigger / MultiTrigger / Condition elements

| Property | uses |
|---|---:|
| `Tag` | 80 |
| `IsEnabled` | 51 |
| `IsKeyboardFocusWithin` | 35 |
| `IsKeyboardFocused` | 23 |
| `Selector.IsSelected` | 19 |
| `IsMouseOver` | 18 |
| `Text` | 18 |
| `IsSelected` | 11 |
| `IsChecked` | 10 |
| `Orientation` | 7 |
| `Content` | 7 |
| `IsPressed` | 6 |
| `HasItems` | 4 |
| `Visibility` | 4 |
| `ScrollOrientation` | 4 |
| `TileMenuNavigationManager.TileState` | 3 |
| `local:BindingProxy.A` | 3 |
| `HasDropShadow` | 2 |
| `IsGrouping` | 2 |
| `Role` | 2 |
| `IsExpanded` | 2 |
| `IsFocused` | 2 |
| `SelectionWindowOffset` | 2 |
| `Command` | 2 |
| `Description` | 2 |
| `AllowsTransparency` | 1 |
| `IsEditable` | 1 |
| `IsHighlighted` | 1 |
| `IsDefaulted` | 1 |
| `IsValid` | 1 |
| `InputDeviceType` | 1 |
| `IsMouseCaptureWithin` | 1 |
| `ItemsSelector.AlternationIndex` | 1 |
| `TileMenuNavigationManager.IsOnActiveMenu` | 1 |
| `Opacity` | 1 |
| `IsVisible` | 1 |
| `Height` | 1 |
| `local:TileMenuNavigationManager.IsOnActiveMenu` | 1 |
| `local:TileMenuNavigationManager.TileState` | 1 |
| `local:CompareValue.Result` | 1 |
| `ItemsSource` | 1 |
| `Focusable` | 1 |
| `OptionsFocus` | 1 |
| `local:BindingProxy.B` | 1 |

### A8. Storyboard.TargetProperty paths, top 80 of 145 distinct

| path | uses |
|---|---:|
| `(UIElement.Opacity)` | 657 |
| `Opacity` | 213 |
| `(UIElement.Visibility)` | 205 |
| `(UIElement.RenderTransform).(TransformGroup.Children)[0].(ScaleTransform.ScaleX)` | 81 |
| `Visibility` | 81 |
| `(UIElement.RenderTransform).(TranslateTransform.X)` | 63 |
| `Tag` | 61 |
| `(UIElement.RenderTransform).(TransformGroup.Children)[0].(ScaleTransform.ScaleY)` | 61 |
| `(UIElement.RenderTransform).(TransformGroup.Children)[3].(TranslateTransform.Y)` | 50 |
| `(local:EventFire.EventName)` | 36 |
| `(UIElement.RenderTransform).(ScaleTransform.ScaleX)` | 30 |
| `(local:AudioEvent.SoundName)` | 29 |
| `(local:PlayerListControl.ShowPosition)` | 27 |
| `(UIElement.RenderTransform).(TransformGroup.Children)[3].(TranslateTransform.X)` | 21 |
| `(local:BlendValue.Blend)` | 21 |
| `(ScaleTransform.ScaleX)` | 21 |
| `(ScaleTransform.ScaleY)` | 21 |
| `(Panel.ZIndex)` | 21 |
| `(UIElement.RenderTransform).(ScaleTransform.ScaleY)` | 19 |
| `(local:PlayerListControl.ShowTime)` | 18 |
| `(local:PlayerListControl.ShowDrivatar)` | 17 |
| `(local:FZTextBlock.Text)` | 15 |
| `(UIElement.RenderTransform).(TransformGroup.Children)[1].(TranslateTransform.Y)` | 14 |
| `(local:FZMaterial.Color)` | 14 |
| `(ZPanel.ClippingBias)` | 14 |
| `(local:ZPanel.Transform).(Transform3DGroup.Children)[0].(RotateTransform3D.Rotation).(AxisAngleRotation3D.Angle)` | 12 |
| `(Background).(SolidColorBrush.Color)` | 12 |
| `(FrameworkElement.RenderTransform).(ScaleTransform.ScaleY)` | 11 |
| `(FrameworkElement.RenderTransform).(ScaleTransform.ScaleX)` | 11 |
| `(UIElement.RenderTransform).(TransformGroup.Children)[2].(RotateTransform.Angle)` | 11 |
| `(local:ZPanel.ZOffset)` | 10 |
| `(UIElement.Effect)` | 10 |
| `(local:PlayerListControl.ShowProgress)` | 9 |
| `TrackingAdjust` | 8 |
| `(HUDData.Data).Complete` | 8 |
| `(local:ZPanel.Transform).(Transform3DGroup.Children)[1].(TranslateTransform3D.OffsetX)` | 8 |
| `(UIElement.RenderTransform).(TransformGroup.Children)[2].(TranslateTransform.X)` | 7 |
| `(local:FZTextBlock.Color)` | 7 |
| `(UIElement.RenderTransform).(TranslateTransform.Y)` | 7 |
| `Width` | 7 |
| `(BlendValue.Blend)` | 7 |
| `Style` | 7 |
| `DataContext.Complete` | 7 |
| `(FrameworkElement.LayoutTransform).(ScaleTransform.ScaleY)` | 6 |
| `(UIElement.Effect).(FadeInStart)` | 6 |
| `(UIElement.Effect).(FadeInEnd)` | 6 |
| `(UIElement.Effect).(FadeOutStart)` | 6 |
| `(UIElement.Effect).(FadeOutEnd)` | 6 |
| `ScaleX` | 6 |
| `(FZTextBlock.Color)` | 6 |
| `(FrameworkElement.Style)` | 6 |
| `Focusable` | 6 |
| `Command` | 6 |
| `(local:BindingProxy.AlwaysValidNumeric)` | 6 |
| `(local:PlayerListControl.ShowPoints)` | 6 |
| `(local:PlayerListControl.ShowScore)` | 6 |
| `(local:PlayerListControl.ShowTeams)` | 6 |
| `(local:PlayerListControl.ShowPlayerIcon)` | 6 |
| `(local:PlayerListControl.ShowFinishedStatus)` | 6 |
| `(UIElement.RenderTransform).(TransformGroup.Children)[0].(TranslateTransform.Y)` | 5 |
| `EventName` | 5 |
| `(local:ZPanel.DisableClipping)` | 5 |
| `ClipToBounds` | 5 |
| `(RelativeTranslate.RelX)` | 5 |
| `Margin` | 5 |
| `(UIElement.ClipToBounds)` | 4 |
| `(HUDData.Data).ReadyToStartCounting` | 4 |
| `(HUDData.Data).ReadyToStartNewBar` | 4 |
| `(FrameworkElement.Opacity)` | 4 |
| `(ZPanel.ZOffset)` | 4 |
| `(UIElement.IsHitTestVisible)` | 4 |
| `(TileMenuNavigationManager.IsOnActiveMenu)` | 4 |
| `(MinValue.B)` | 4 |
| `FontSize` | 4 |
| `(local:ZPanel.ClippingBias)` | 4 |
| `(FrameworkElement.Visibility)` | 4 |
| `(ContentControl.Content)` | 4 |
| `ItemTemplate` | 4 |
| `ImageSourceNoPreload` | 4 |
| `(local:PlayerListControl.ShowBestLap)` | 4 |

### A9. Setter `Property` values, top 80

| Property | uses |
|---|---:|
| `Color` | 1685 |
| `Visibility` | 1333 |
| `Margin` | 778 |
| `Template` | 586 |
| `Height` | 585 |
| `VerticalAlignment` | 522 |
| `Width` | 489 |
| `HorizontalAlignment` | 489 |
| `CapHeight` | 486 |
| `FontFamily` | 428 |
| `ImageSource` | 416 |
| `Text` | 397 |
| `Preset` | 394 |
| `Opacity` | 237 |
| `Stretch` | 177 |
| `TextAlignment` | 162 |
| `FontSize` | 147 |
| `TextWrapping` | 137 |
| `Focusable` | 129 |
| `Tag` | 123 |
| `RenderTransform` | 117 |
| `AutoScroll.AllowScrolling` | 115 |
| `ImageSourceNoPreload` | 108 |
| `MarkupConverter` | 104 |
| `MaxWidth` | 91 |
| `AutoScroll` | 87 |
| `RenderTransformOrigin` | 86 |
| `Command` | 83 |
| `Effect` | 80 |
| `local:MultiStringFormatter.Format` | 80 |
| `LineAdjust` | 75 |
| `TextTrimming` | 73 |
| `local:ScreenReader.Line` | 71 |
| `local:BindingProxy.A` | 68 |
| `local:MultiStringFormatter.Param0` | 59 |
| `ItemContainerStyle` | 52 |
| `IsEnabled` | 50 |
| `DynamicData.Data` | 48 |
| `local:MultiStringFormatter.Param1` | 45 |
| `MinWidth` | 43 |
| `MaxHeight` | 42 |
| `Background` | 40 |
| `StretchDirection` | 38 |
| `Content` | 37 |
| `Source` | 35 |
| `local:ScreenReader.LineType` | 33 |
| `local:BindingProxy.B` | 33 |
| `ContentTemplate` | 33 |
| `local:ScreenReader.Event` | 32 |
| `FocusSelf.WhenTrue` | 31 |
| `Foreground` | 30 |
| `ClipToBounds` | 30 |
| `MinHeight` | 29 |
| `FocusVisualStyle` | 29 |
| `BindingProxy.A` | 29 |
| `DataContext` | 28 |
| `IsHitTestVisible` | 28 |
| `local:ManualPassthroughProperty.Allowed` | 27 |
| `ScreenReader.Line` | 26 |
| `ItemTemplate` | 26 |
| `OverridesDefaultStyle` | 25 |
| `Panel.ZIndex` | 24 |
| `local:MultiStringFormatter.Param2` | 23 |
| `Style` | 22 |
| `TrackingAdjust` | 21 |
| `GreedyMeasure` | 21 |
| `SnapsToDevicePixels` | 20 |
| `Data` | 20 |
| `local:UIPageTransitionManager.TransitionIndex` | 20 |
| `Description` | 20 |
| `local:ManualPassthroughProperty.Input` | 19 |
| `MultiStringFormatter.Format` | 19 |
| `local:ZPanel.ZIndex` | 19 |
| `local:FocusOnMouseOverBehaviour.Self` | 18 |
| `HorizontalContentAlignment` | 17 |
| `Padding` | 17 |
| `local:BindingProxy.C` | 17 |
| `ItemHeight` | 17 |
| `MultiStringFormatter.Param0` | 17 |
| `ItemWidth` | 16 |

---

## Fact-check notes

Re-checked against `work/stock/UI` (386 XAML, comments stripped), `media/UI/Fonts.zip`, `media/UI/Effects.zip`,
`media/UI/Textures/**.zip` and the staged mod files. About 70 claims were re-counted or opened at the cited line; most
held. Corrected in place:

| Claim as written | Checked value |
|---|---|
| 232 `<Page>` roots, ~35 scene roots | 234 Page roots (matches A1), 32 scene-specific roots |
| HUD widgets: 46 `UserControl`s with `x:Class="ForzaUI.HUD*Control"` | 46 files in `Controls/`; 40 are `HUD*Control` (37 UserControl + 3 `local:HUDControl` roots), 6 are other controls |
| 9,714 / 1,007 / 557 `A_` / `H_` / `PART_` keys "comments stripped" | those numbers include commented-out keys; stripped: 9,708 / 1,005 / 554 |
| Theme files hold colours only | `Global_Theme_Default.xaml` also keys 2 Double, 2 String, 1 Visibility, 1 Boolean, 1 MappingConverter (393+26+4+7 = 430) |
| `Global_Material.xaml` keyed list | 4 Double, 1 Color, 1 MappingConverter were missing |
| OpacityMask "in 47 places" | 47 lines mention it; actual assignments 23 (3 attributes, 13 property elements, 7 Setters) |
| HUDActivationControl gradient mask as a normal HUD example | it is real, but only shown in high-contrast mode (`A_Visibility_ShowForHighContrastOnly`, line 269) |
| 35 mask textures in `Anthem.zip` | 34 |
| FastTextBlock in 3 files incl. `Shared_Hud.xaml` | elements only in 2 files (18 + 27); `Shared_Hud.xaml` holds a Style for it |
| RU remap at `fontsettings.xml` 103-106 | 103-106 is the PL block; RU is 81-84, EL 92-95; none of them defines `_tf` names |
| `Horizon_C_tf` 4 uses | 5 |
| MotionBlurEffect "stock only on menus" | also 3x in `Controls/HUDRewardRevealsControl.xaml` (327, 355, 376) |
| 1,180 Conditions | 1,182 |
| RoutedEvent list | added `Selector.SelectionChanged` 5, `FrameworkElement.SizeChanged` 1, `Selector.GotFocus` 1, bare `NextSel`/`PrevSel` |
| 17 bindings with `NotifyOnTargetUpdated=True` | 18 (17 Binding + 1 HUDDataBinding); 16 EventTriggers listen for it |
| UIPageTransitionManager preset counts (Menu 89, Popup 25, TiledSubMenu 5, no PauseMenu) | Menu 108, Popup 40, TiledSubMenu 10, PauseMenu 1, ActivityInfoPanel 2; 4 without Preset |
| HUDDataBinding files incl. `HUDSkillSongControl` | 5 files: RivalsEverywhere 75, Skill 23, SkillToken 6, Anna 1, ProximityBlindspot 1 |
| `{Margin}` 9 uses | 5 (appendix A3 already said 5) |
| MultiDataConversion "22 each" | 23 attribute uses + 10 Setters per member; 11 of 33 inside a DataTemplate |
| Compass angle "bound through a MultiConverter" | static -72 by Style Setter; converter-bound only in the subtitles DataTrigger |

Verified as written (sample): AnthemApp/App merge counts 62/64 and order (lines 15-29, Shared_Hud 47); namespace file
counts; prefixed vs bare element counts; RadialGradientBrush 0; DG fonts 0 uses and lines 128-135; Effects.zip 21 entries;
effect element counts and files; trigger, storyboard, keyframe and easing counts; DurationOverride 86/62/16/8 and 7/262;
CompareResult 52/25/10; the typos (`{locacl:Loc}` x9 at Shared_Leaderboard 438-446, `{local.Loc}` at HUDMajorNotification
197/204/211, `Horzion_A` x2); `CaptureSubgraph` 22 attributes (19 on `local:FZMaterial`); 0 `Volume`; 3 files with
`IsMuted`; 0 non-ASCII bytes; the leaderboard missing space at 1576; and 75 cited line ranges, of which 70 matched exactly
and 5 were off by 1-2 lines to the attribute inside the cited element (A_Billboard 13 vs 17, A_LabyrinthAnnouncement
277 vs 279, Shared_Campaign 288 vs 289, Shared_OptionsScreens 75 vs 76; Global_Material Softness 250 is at 656, key at 655).

Opportunity review:

| Idea | Verdict |
|---|---|
| Minimap edge fade via mask textures | Holds. Staged `mods/VCCC-Minimap/mediapc/UI.zip` `Controls/HUDAnnaControl.xaml` still uses `A_Style_FZMaterial_MapOpacity` (brushes 1823-1828, style 1830, applied 4724 inside `CaptureSubgraph` at 4722; stock line numbers do not apply to it). Masks are BC7 (format 9), so `tools/bc7.py` fits. They exist in 7 minimap mods (Minimap, -CarSprite, -Classic, -Hidden, -NorthUp, -Silver, -Yesterday) x 2 resolutions x 6 files = 84 files; `tools/sync_minimap_textures.py` covers `HUD/ANNA` normal + HiRes. Confidence should read medium until seen in game. |
| Scrolling scanline texture | Pattern holds (`Shared_Hud.xaml:795-821`); the staged recalibration screen does stack ~40 one-unit FZMaterials (4830-4870). But `Touge/Hash_Pattern.png` is in no UI texture archive found; use `Data_Bound/PostRace/Stripe_Overlay.png` (normal-res `data_bound/PostRace.zip` only) or ship our own texture. |
| LCD / seven-segment fonts | Faces declared (lines 129-135) and files present. Correction: the project's speedo already draws speed digits as FZTextBlock text (`tools/make_speedo.py:168-171`), so the fonts could apply there too; the stock speedo uses digit textures. Glyph coverage (`%`, degree sign) of the DG faces is (unverified). |
| RadialBar ring gauges | Stock usage verified (HideSeek 17-21/137-141, SkillToken 609-618). AngleAmount/start-angle meaning is (unverified). |
| Radar dots coloured by distance | Feasible on paper and better than stated: one MultiDataConversion with two squared input bindings; MultiDataConversion in a DataTemplate is stock (11 uses), not unproven. Target file in this project is `HUDProximityBlindspotControl.xaml`, not `HUDProximityRadarControl.xaml`. Stock blindspot zones already colour by `CarClosenessEnum` (`HUDProximityBlindspotControl.xaml:21-24`), but that is per zone, not per car. Power with exponent 2 is (guess). |
| BlendValue tweening | Verified pattern (`Shared_Hud.xaml:233-254`, `Shared_Bars.xaml:330-336`). |
| Global BindingProxy channel | Verified pattern: keyed proxies at `Shared_Hud.xaml:231, 257, 258`, read by another control (`HUDHideSeekCompassControl.xaml:368`). No mod overrides `Shared_Hud.xaml` today, so this would be a new loose app dictionary to keep in sync. |
| Inline markup accents | Syntax verified, but literal `[TAG:...]` text appears only on the test page; confidence medium, not high. |
| 3D tilt (ZPanel) | Verified (50 `ZPanel.Transform` mentions; property-element form at `NotificationPopupControl.xaml:654-660`). |

**DG\* faces are gear-display only (checked 2026-11-24, build 624):** all five (`DG1_ArialBold`, `DG2_LCD`, `Moire`,
`DG4_PF_Ronda_Seven`, `DG5_QuartzMS`) carry just `space " , - . / 0-9 : D N P R` (glyph table in each `.vfont`). Any
other letter draws nothing, so `VIBELINK//` showed only `N //`. Use them for digits/gears only.
