# HUD and overlay scenes (stock UI)

Reference for the driving HUD, the in-world (AR) labels and the full-screen overlays of Forza Horizon 6 (PC), read from the stock UI archive. Use it to go from "something on screen" to the file, element, binding and setting that controls it.

## Sources and method

- Stock files: `media/UI.zip`, extracted to `work/stock/UI/` (Git ignores `work/`). Scenes live in `work/stock/UI/Scenes/Anthem/` (262 `.xaml`) and `work/stock/UI/Scenes/WPF/` (4). The HUD widgets the scenes host live in `work/stock/UI/Controls/` (46 `.xaml`). HUD status ordering is in `work/stock/UI/HUD/HUDPriorities.xml` (305 lines).
- Every table below was produced by a tolerant XAML scanner run over all 312 files (266 scenes + 46 controls): `work/knowledge_x/hud-scenes/analyze.py` (output `scan.json`), the HUD status cross-index `hudtypes.py`, element trees `tree.py` (one per scene in `trees/`), the pause tile extractor `pause_tiles.py` and this page's generator `gen.py`. The game's XAML is not strict XML, so the scanner works on tags and markup extensions, not an XML parser.
- "Size N bytes" and the catalogue's "Bytes" column are character counts after normalising line endings to LF. The extracted files use CRLF, so the size on disk is larger by one byte per line (for example `A_Hud.xaml` is 13293 bytes on disk = 13088 + 205 CRs; `A_PauseMenu.xaml` 92277 = 90924 + 1353).
- Line numbers (`L123`) are the line where the element's start tag begins in the stock file. "Bindings" counts every `{Binding}`/`{TemplateBinding}` markup extension and element-form `<Binding>`; Path is the first positional argument or `Path=`.
- "Source" column values: `DataContext` (no explicit source), `ElementName=x`, `Source=<resource key>`, `Ancestor=<type>` (RelativeSource AncestorType/FindAncestor), `Self`, `TemplatedParent`.
- "(inferred)" marks anything that is a conclusion rather than something read directly in a file. The one-line purposes in the scene catalogue are inferred from names, root types, `x:Class`, screen-title string keys and content, except rows marked "(checked)", which were read in full.
- Overrides: a loose file at `mediapc/UI/<path inside UI.zip>` replaces that one entry (see the workspace notes on the `mediapc` layer). Every scene and control named here is an entry of `media/UI.zip` under the same relative path (`Scenes/Anthem/...`, `Controls/...`, `HUD/HUDPriorities.xml`). The "Overridden by mods" rows list loose files only: every VCCC-Minimap variant also ships a complete `mediapc/UI.zip` (455 entries = the 386 XAML + 69 XML of the stock archive, including `Scenes/Anthem/A_Hud.xaml`, `A_NotificationLayer.xaml` and `Controls/HUD321Control.xaml`), and a loose file of the same path wins over that zip's entry.
- Textures referenced as `/ForzaUI;component/Textures/<path>.png` are stored as `.swatchbin` inside `media/UI/textures/<first folder>.zip` (and `textures/hires/...` for 2x copies). Example: `Textures/Anthem/Icons/Corner.png` is `Icons/Corner.swatchbin` in `media/UI/textures/Anthem.zip` (64x64; 128x128 in `textures/hires/Anthem.zip`); `Textures/Anthem/Gradients/SpatialStalk.png` is `Gradients/SpatialStalk.swatchbin` in `textures/Anthem.zip` (8x64, no hires copy). Width/height read from the swatchbin header at +76/+80.

## Quick lookup: on-screen element -> file

Default positions are in 1920x1080 scene units inside the HUD safe frame (A_Hud fills the full screen width, see "How scenes are sized"). "Host" is the scene and line that places the control; "Own placement" is the root of the control file.

| On screen | Control / scene file | Host | Own placement (H, V, Margin) | Status |
|---|---|---|---|---|
| Minimap / GPS / ANNA and LINK menus (bottom-left) | `Controls/HUDAnnaControl.xaml` | A_Hud L107 | Left, Bottom, -4,0,0,-11 | HUDStatusAnna |
| Speedometer / gear / rev dial (bottom-right) | `Controls/HUDSpeedometerControl.xaml` | A_Hud L114 (in StackPanel L108, Right/Bottom) | Right, Bottom | HUDStatusSpeedometer |
| Convertible roof prompt (left of the speedo) | `Controls/HUDConvertibleControl.xaml` | A_Hud L112 | Right, Bottom | HUDStatusConvertible |
| Loading spinner above the convertible prompt | `Controls/HUDWaitSpinnerControl.xaml` | A_Hud L111 | (none) | HUDStatusWaitSpinner |
| Radio station / track card (left) | `Controls/HUDRadioControl.xaml` | A_Hud L89 | Left, Bottom, 0,0,0,351 | HUDStatusRadio |
| Info feed lines (left) | `Controls/HUDInfoFeedControl.xaml` | A_Hud L91 | Left, Bottom, 0,0,0,312 | HUDStatusInfoFeed |
| Location / activity banner ("press to start" card) | `Controls/HUDActivationControl.xaml` | A_Hud L86 (instance Left, Bottom, 25,0,0,452) | Left, Bottom, 0,0,0,507 | HUDStatusActivation |
| Skill chain score (top centre) | `Controls/HUDSkillControl.xaml` | A_Hud L94 | Center, Top, 0,80,0,0 | HUDStatusSkill |
| Skill multiplier token (above the score) | `Controls/HUDSkillTokenControl.xaml` | A_Hud L95 | Center, Top, 0,37,0,0 | HUDStatusSkillToken |
| Skill song progress | `Controls/HUDSkillSongControl.xaml` | A_Hud L96 | Center, Top, 0,-6,0,0 | HUDStatusSkillSong |
| Proximity radar | `Controls/HUDProximityRadarControl.xaml` | A_Hud L103 (Grid L99 aligned by radar setting) | Stretch, Stretch | HUDStatusProximityRadar |
| Blind-spot warnings | `Controls/HUDProximityBlindspotControl.xaml` | A_Hud L102 | Stretch, Stretch | HUDStatusProximityBlindspot |
| Player / convoy list (top-right) | `Controls/HUDMiniLeaderboardControl.xaml` | A_Hud L148 | Right, Top | HUDStatusMiniLeaderboard |
| Eliminator car grade (top-right) | `Controls/HUDEliminatorCarGradeControl.xaml` | A_Hud L147 | Right, Top | HUDStatusEliminatorCarGrade |
| Race position / lap / checkpoint counter (top-left) | `Controls/HUDRaceProgressControl.xaml` | A_Hud L134 (StackPanel L131 top-left) | Left, Top | HUDStatusRaceProgress |
| Challenge / objective panel (top-left) | `Controls/HUDChallengeControl.xaml` | A_Hud L171 | Left, Top | HUDStatusChallenge |
| Instruction text (top-left) | `Controls/HUDInstructionControl.xaml` | A_Hud L141 | Left, Top | HUDStatusInstruction |
| Network status toasts (player joined/left, latency) | `Controls/HUDNetworkStatusControl.xaml` | A_Hud L161 | Center, Top, 0,13,0,0 | HUDStatusNetworkStatus |
| Announcement banner (top centre) | `Controls/HUDAnnouncementControl.xaml` | A_Hud L154 | Center, Top, 0,155,0,0 | HUDStatusAnnouncement |
| Major notification (top centre) | `Controls/HUDMajorNotificationControl.xaml` | A_Hud L152 | (H not set), Top, 0,247,0,0 | HUDStatusMajorNotification |
| Wrong way | `Controls/HUDWrongWayControl.xaml` | A_Hud L120 (instance Top, 0,260,0,0) | (none) | HUDStatusWrongWay |
| Head-to-head "versus" card | `Controls/HUDRaceVersusControl.xaml` | A_Hud L156 | Center, Center | HUDStatusRaceVersus |
| XP / credits award popup (left of centre) | `Controls/HUDCurrencyAwardControl.xaml` | A_Hud L158 | Left, Center, 490,0,0,0 | HUDStatusCurrencyAward |
| Reward reveals (right) | `Controls/HUDRewardRevealsControl.xaml` | A_Hud L188 | Right, Center | HUDStatusRewardReveals |
| Minor notification (bottom) | `Controls/HUDMinorNotificationControl.xaml` | A_Hud L177 | (H not set), Bottom | HUDStatusMinorNotification |
| "Press X to ..." prompt (bottom centre) | `Controls/HUDPressButtonControl.xaml` | A_Hud L183 (instance Margin 0) | Center, Bottom, 0,0,0,14 | HUDStatusPressButton |
| Race finish countdown | `Controls/HUDRaceFinishCountdownControl.xaml` | A_Hud L165 and A_NotificationLayer L842 | Center, Bottom, 0,0,0,29 | HUDStatusRaceCountdown |
| 3-2-1 start countdown | `Controls/HUD321Control.xaml` | A_NotificationLayer L838 (Center, Top, 0,300,0,0) | (none) | HUDStatus321 |
| Invite / convoy / event pop-up card (top centre) | `Controls/NotificationPopupControl.xaml` | A_NotificationLayer L833 (Center, Top, 0,43,0,0) | (none) | HUDStatusNotificationPopup |
| Full-screen title | `Controls/HUDFullscreenTitleControl.xaml` | A_NotificationLayer L946 | Center, Center | HUDStatusFullscreenTitle |
| Subtitles, captions, "please wait", sign-language video, watermark | `Scenes/Anthem/A_NotificationLayer.xaml` | own page | see section | - |
| Name tags over other cars | `Scenes/Anthem/AR_OpponentLabel.xaml` | own page per car | ScaleX/Y 1.3 | - |
| Floating world labels (events, locations) | `Scenes/Anthem/AR_Activation.xaml` | own page per label | - | bundle HUDStatusARActivation / HUDStatusARLocation (inferred) |
| Race checkpoints | `Scenes/Anthem/AR_Checkpoint.xaml` | own 192x108 page | - | bundle HUDStatusARCheckpoint (inferred) |
| Telemetry overlay | `Scenes/Anthem/A_Telemetry.xaml` | own page | 16:9 box, Margin 72,215,82,132 | - |
| Loading screen | `Scenes/Anthem/Loading.xaml` | own page | - | - |
| Start screen | `Scenes/Anthem/A_Splash.xaml` | own page | - | - |
| Pause menu tiles | `Scenes/Anthem/A_PauseMenu.xaml` | own page | 5x8 tile grid per tab | - |
| Full-screen map | `Scenes/Anthem/A_Map.xaml` | own page | - | - |

## How scenes are sized

Two application resource files define the page base style:

- `work/stock/UI/App.xaml` L84-92: `A_Style_Page_Generic` only sets `Opacity=0` when `IsUIVisible` is False. No size.
- `work/stock/UI/AnthemApp.xaml` L81-97: the same key also sets `Width=1920`, `Height=1080` and a debug background image `Textures/Data_Bound/DebugOnly/SampleBackgrounds/Hud1.png`. Because of the debug image this looks like the designer copy; which of the two the game loads is not stated in any file (inferred: App.xaml at runtime, since a full-width HUD needs an unsized page).

The fixed-size scene box comes from `work/stock/UI/Resources/Anthem/Global_Sizes.xaml`:

| Key | Line | Definition |
|---|---|---|
| `A_Double_SceneWidth` / `A_Double_SceneHeight` | L55-56 | 1920 / 1080 ("native resolution for the UI", comment L54) |
| `A_Style_ScreenSize` | L60-63 | Width/Height = scene size |
| `A_Style_FrameworkElement_LayoutRoot` | L65-85 | BasedOn ScreenSize; centred (H and V); `LayoutTransform` ScaleX/ScaleY = `PART_UIResolutionScaler.ScaleValue`; `ZPanel.Transform` ScaleZ = same |
| `A_Thickness_ScenePadding` | L88 | 78 |
| `A_Thickness_ScenePadding_TiledScene` | L89 | 72,72,72,120 |
| `A_Thickness_ScenePadding_Opus` / `_Opus_BottomAnchor` | L90-91 | 78,120,78,152 / 78,120,78,102 |
| `A_Style_Border_ScenePadding*` | L93-117 | LayoutRoot + the paddings above (`_Opus_BottomAnchor` also bottom-aligned) |

`PART_UIResolutionScaler` is `<local:UIResolutionScaler>` in `work/stock/UI/Resources/Anthem/Global_DataSources.xaml` L7 (next to `PART_UISceneContext` L8 and `PART_UIPlayerData` L9). Its `ScaleValue` drives every LayoutRoot; `A_NotificationLayer.xaml` also uses a second property, `AutoScaleValue` (L762, L787, L820); `A_FestivalPassScene.xaml` uses `HorizontalScaleValue`; `A_FontTestMenu.xaml` uses `DebugForceScaleValue`.

Consequence (inferred from the style): anything inside an element styled `A_Style_FrameworkElement_LayoutRoot` lives in a 1920x1080 box scaled uniformly and centred, so on a wider-than-16:9 screen it cannot reach the side bands. Scenes that override `Width="Auto" Height="Auto"` and `Stretch` alignment on that element keep the scale but fill the whole width. Overrides found:

| Scene | Element | Line |
|---|---|---|
| `A_Hud.xaml` | `PART_LayoutRoot` (style `A_Style_FrameworkElement_LayoutRoot_HUD`, BasedOn LayoutRoot) | L76-81 |
| `A_NotificationLayer.xaml` | unnamed Grid inside the root Grid | L828-832 |
| `A_CopterHud.xaml` | Grid holding `AdjustableSafeFrame` | L35 |
| `A_PropPlacementHud.xaml` | Grid holding `AdjustableSafeFrame` | L734 |
| `A_RouteBlueprintHud.xaml` | Grid holding `AdjustableSafeFrame` | L78 |
| `A_PauseMenu.xaml` | `scene_decorator` (Width/Height Auto, but centred, Margin 0,-42,0,0) | L405-412 |
| `A_HUDOptions.xaml` / `A_OptionsMenu.xaml` | `A_Style_Grid_HUDSafeFrameIndicators` (setters Width/Height Auto, Stretch) | L62-87 / L190-215 |

`A_CarMeetsHud.xaml` L199 and `A_BucketListChallengeCreationHud.xaml` L44 use the plain LayoutRoot (16:9 box) around their safe frame. `A_Telemetry.xaml` puts its pages in a plain LayoutRoot Decorator (L1377) inside a Grid that has no LayoutRoot (L1266), so its content is boxed. `Loading.xaml` and `A_Splash.xaml` draw full-screen backgrounds outside the box and their text inside boxed Grids (see their sections).

AR (in-world) scenes are separate small pages: `A_PageStyle_AR_Activation` (`App.xaml` L94-117) is BasedOn `A_Style_ScreenSize` and fades the page out (to 0 over 1 s, `DurationOverride` 0.3 s) while `ShownOnHUD` is True. `AR_Checkpoint.xaml` and `AR_FlagRush.xaml` set `Width=192 Height=108` on the page; `A_PreRace_Gantry.xaml` is 1920x540, `A_HallOfFameBanner.xaml` 200x540, `A_InWorldLeaderboardScene.xaml` draws a 1280x720 Grid, `A_Billboard.xaml` binds `TargetWidth`/`TargetHeight`. These pages are rendered onto textures or world-space quads by code (inferred from sizes and `ZPanel.Transform` in `A_Billboard.xaml` L19-24).

### Page transition presets used by overlay scenes

From `work/stock/UI/Resources/Anthem/Global_Transitions.xaml`: `_Hud` L509 (all four transitions `A_UIPageTransition_DefaultNoAudio`), `_Map` L515, `_NoAudio` L521, `_NoAudio_Instant` L527, `_TiledRootMenu` L533, `_PauseMenu` L558 (audio `HZ5_SFX_UI_PauseMenu_Enter`), `_TiledSubMenu` L582, `_Menu` L605, `_PostRaceLeaderboard` L628, `_Popup` L651, `_PostRace` L676. Scenes using `_Hud`: A_Hud, A_Telemetry, A_CarMeetsHud, A_CopterHud, A_PropPlacementHud, A_RouteBlueprintHud, A_BucketListChallengeCreationHud, A_ConfirmCarE3. `Loading.xaml` L147-149 has a `UIPageTransitionManager` with no preset.

## A_Hud.xaml (main driving HUD)

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/A_Hud.xaml |
| Size | 13088 bytes, 205 lines, 91 elements |
| Root element / x:Class | Hud / ForzaUI.A_Hud |
| Root attributes | x:Name=Page; WindowTitle=Page; FlowDirection=LeftToRight; Style={StaticResource A_Style_Page_Generic}; DataContext={Binding RelativeSource={x:Static RelativeSource.Self}} |
| Transition preset | A_UIPageTransitionManagerPreset_Hud |
| Layout-root elements | Grid PART_LayoutRoot L76 A_Style_FrameworkElement_LayoutRoot_HUD Width=Auto Height=Auto HorizontalAlignment=Stretch VerticalAlignment=Stretch |
| Bindings | 8 total, 7 unique path+source |
| Triggers | 1 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | (none) |
| Style setters Visibility=Collapsed/Hidden | 0 |
| Named elements | 10 |
| Overridden by mods in this repo | DarkMode family (13) |

### Structure

- Root `<Hud>` (`x:Class ForzaUI.A_Hud`, DataContext = itself, L1-10). Page resources: `A_Style_FrameworkElement_LayoutRoot_HUD` (L12-49) and the two radar converters (L51-67).
- L75 outer Grid style `A_Style_FrameworkElement_FadeOnlyTransition_0` -> L76 `PART_LayoutRoot` (full width, scaled; fades out when race borders are active) -> L82 `AdjustableSafeFrame` with `Margin="{Binding SafeFrameMargin}"`. Every HUD control sits inside `AdjustableSafeFrame`.
- Children of `AdjustableSafeFrame` in document order (inferred: later children draw on top, standard WPF Grid z-order): 37 HUD controls plus 3 `Decorator`s that only carry a status type.

### Hosted HUD controls (document order)

`HUDData.Type` names the status the game routes to that control. Each control's own file sets its default alignment and margin on the root `UserControl`; the instance in A_Hud can override them (inferred: standard WPF, attributes on the usage win over the control's own root attributes because they are applied after the control's `InitializeComponent`). "Priority groups" come from `HUDPriorities.xml`.

| # | Line | Control | HUDData.Type | Instance attrs in A_Hud | Control root attrs (Controls/*.xaml) | Priority groups |
|---|---|---|---|---|---|---|
| 1 | L86 | HUDActivationControl | HUDStatusActivation | H=Left V=Bottom Margin=25,0,0,452 | H=Left V=Bottom Margin=0,0,0,507 | CenterTopScreen, LeftCenterCenterScreen, LeftCenterTopScreen, PressToActivate |
| 2 | L89 | HUDRadioControl | HUDStatusRadio | - | H=Left V=Bottom Margin=0,0,0,351 | LeftCenterScreen, LeftCenterTopScreen |
| 3 | L91 | HUDInfoFeedControl | HUDStatusInfoFeed | - | H=Left V=Bottom Margin=0,0,0,312 | LeftCenterScreen, LeftCenterTopScreen |
| 4 | L94 | HUDSkillControl | HUDStatusSkill | - | H=Center V=Top Margin=0, 80, 0, 0 | CenterTopTopScreen |
| 5 | L95 | HUDSkillTokenControl | HUDStatusSkillToken | - | H=Center V=Top Margin=0,37,0,0 | SkillSongTiming, XPHudSkillsTiming |
| 6 | L96 | HUDSkillSongControl | HUDStatusSkillSong | - | H=Center V=Top Margin=0,-6,0,0 | SkillSongTiming |
| 7 | L102 | HUDProximityBlindspotControl | HUDStatusProximityBlindspot | - | H=Stretch V=Stretch | Blindspot |
| 8 | L103 | HUDProximityRadarControl | HUDStatusProximityRadar | - | H=Stretch V=Stretch | Radar |
| 9 | L107 | HUDAnnaControl | HUDStatusAnna | - | H=Left V=Bottom Margin=-4,0,0,-11 | LeftBottomScreen |
| 10 | L111 | HUDWaitSpinnerControl | HUDStatusWaitSpinner | H=Right | - | (unnamed) |
| 11 | L112 | HUDConvertibleControl | HUDStatusConvertible | V=Bottom H=Right | H=Right V=Bottom | (unnamed) |
| 12 | L114 | HUDSpeedometerControl | HUDStatusSpeedometer | V=Bottom H=Right Visibility={Binding IsSpeedoVisible, RelativeSource={RelativeSource AncestorType=Page}, Converter={StaticResource A_FZBooleanToVisibilityConverter}} | H=Right V=Bottom | (unnamed) |
| 13 | L120 | HUDWrongWayControl | HUDStatusWrongWay | V=Top Margin=0,260,0,0 | - | CenterTopScreen |
| 14 | L124 | HUDEliminatorProgressControl | HUDStatusEliminatorProgress | V=Top | H=Left V=Top | (unnamed) |
| 15 | L127 | HUDHideSeekProgressControl | HUDStatusHideSeekProgress | V=Top | H=Left V=Top | (unnamed) |
| 16 | L134 | HUDRaceProgressControl | HUDStatusRaceProgress | V=Top | H=Left V=Top | (unnamed) |
| 17 | L137 | HUDCreationInfoControl | HUDStatusCreationInfo | - | H=Left V=Top Margin=0,23,0,0 | LeftTopScreen |
| 18 | L139 | HUDTestDriveTimeLeftControl | HUDStatusTestDriveTimeLeft | V=Top H=Left | H=Center V=Top Margin=0,0,0,0 | (unnamed) |
| 19 | L141 | HUDInstructionControl | HUDStatusInstruction | V=Top Visibility={Binding IsVisibilityOptionEnabled, Converter={StaticResource A_FZBooleanToVisibilityConverter}} | H=Left V=Top | LeftTopScreen |
| 20 | L147 | HUDEliminatorCarGradeControl | HUDStatusEliminatorCarGrade | - | H=Right V=Top | (unnamed) |
| 21 | L148 | HUDMiniLeaderboardControl | HUDStatusMiniLeaderboard | - | H=Right V=Top Margin=0,0,0,0 | PlayerList |
| 22 | L152 | HUDMajorNotificationControl | HUDStatusMajorNotification | - | V=Top Margin=0,247,0,0 | CenterTopScreen, PressToActivate |
| 23 | L154 | HUDAnnouncementControl | HUDStatusAnnouncement | - | H=Center V=Top Margin=0,155,0,0 | CenterTopScreen, CenterTopTopScreen |
| 24 | L156 | HUDRaceVersusControl | HUDStatusRaceVersus | - | H=Center V=Center Margin=0,0,0,0 | CenterTopScreen |
| 25 | L158 | HUDCurrencyAwardControl | HUDStatusCurrencyAward | - | H=Left V=Center Margin=490,0,0,0 | LeftCenterCenterScreen, XPHudSkillsTiming |
| 26 | L161 | HUDNetworkStatusControl | HUDStatusNetworkStatus | - | H=Center V=Top Margin=0,13,0,0 | - |
| 27 | L163 | HUDDriveToEventControl | HUDStatusNetworkRoadTripDestinationDrive | - | H=Left V=Top Margin=0,0,0,0 | LeftTopScreen |
| 28 | L165 | HUDRaceFinishCountdownControl | HUDStatusRaceCountdown | - | H=Center V=Bottom Margin=0,0,0,29 | (unnamed), CenterBottomScreen |
| 29 | L171 | HUDChallengeControl | HUDStatusChallenge | - | H=Left V=Top Margin=0,0,0,0 | LeftTopScreen |
| 30 | L175 | HUDEliminatorUpgradeChoiceControl | HUDStatusEliminatorUpgradeChoiceBase | - | H=Center V=Bottom | - |
| 31 | L177 | HUDMinorNotificationControl | HUDStatusMinorNotification | - | V=Bottom Margin=0,0,0,0 | CenterBottomScreen, PressToActivate |
| 32 | L178 | HUDStuntPartyProgressControl | HUDStatusStuntPartyProgress | - | V=Bottom Margin=0,0,0,0 | CenterBottomScreen |
| 33 | L179 | HUDRivalsEverywhereControl | HUDStatusRivalsEverywhere | - | V=Bottom Margin=0,0,0,0 | CenterBottomScreen, PressToActivate |
| 34 | L180 | HUDStagedAmbientEventControl | HUDStatusStagedAmbientEvent | - | - | CenterBottomScreen |
| 35 | L183 | HUDPressButtonControl | HUDStatusPressButton | Margin=0 | H=Center V=Bottom Margin=0,0,0,14 | CenterBottomScreen |
| 36 | L188 | HUDRewardRevealsControl | HUDStatusRewardReveals | - | H=Right V=Center Margin=0,0,0,0 | (unnamed), PressToActivate |
| 37 | L191 | HUDHideSeekCompassControl | HUDStatusHideSeekCompass | H=Center Margin=0,0,0,-58 | H=Center V=Bottom | CenterBottomScreen |
| 38 | L199 | Decorator | HUDStatusDummyNotInHUD | - | (no control file) | ActiveOnHUDOnly |
| 39 | L200 | Decorator | HUDStatusDummyEliminatorAnnouncement | - | (no control file) | CenterTopScreen |
| 40 | L201 | Decorator | HUDStatusActivateBlocker | - | (no control file) | PressToActivate |

Containers worth knowing (all inside `AdjustableSafeFrame`):

| Container | Line | Holds | Placement |
|---|---|---|---|
| `HUDSkill` Grid | L93 | Skill, SkillToken, SkillSong | none (each control positions itself: Skill top-centre margin 0,80; Token top-centre 0,37; Song top-centre 0,-6) |
| `HUDProximity` Grid | L99-104 | ProximityBlindspot, ProximityRadar | H/V alignment from `ProximityRadarPosition` (radar setting) |
| `HUDAnnaAndSpeedometerAndConvertibleAndLoadingSpinner` Grid | L106 | Anna (minimap), then StackPanel `HUDSpeedometerAndHUDStatusConvertible` (L108, horizontal, bottom-right) holding StackPanel `ConvertibleAndLoadingSpinner` (WaitSpinner, Convertible) and the Speedometer | speedometer `Visibility` = Page `IsSpeedoVisible` |
| unnamed StackPanel | L131 | RaceProgress, CreationInfo, TestDriveTimeLeft, Instruction | top-left, vertical |
| unnamed StackPanel | L146 | EliminatorCarGrade, MiniLeaderboard | stretch (controls align themselves: both top-right) |
| unnamed StackPanel | L164 | RaceFinishCountdown + subtitle spacer | bottom |
| unnamed StackPanel | L169 | Challenge | top-left |
| unnamed StackPanel | L174 | EliminatorUpgradeChoice, Grid (MinorNotification, StuntPartyProgress, RivalsEverywhere, StagedAmbientEvent), StackPanel (PressButton + subtitle spacer, Margin 0,0,0,-12) | bottom |
| unnamed StackPanel | L190 | HideSeekCompass (Margin 0,0,0,-58, `BindingProxy.A` = spacer's `BlendValue.Blend`) + spacer `SubtitleSpaceMakerCompass` | bottom |

The "subtitle spacer" is a `Decorator` styled `A_Style_FrameworkElement_SubtitlesSpaceMaker` (`work/stock/UI/Resources/Anthem/Shared_Hud.xaml` L272-285): its Height animates (0.15 s, `A_Storyboard_BlendValueSubtitlesSpaceMaker`) to the global value `A_GlobalStorageValue_SubtitlesHeight`, so bottom HUD items lift when subtitles show.

### Bindings

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| AreRaceBordersActive | Source=PART_UISceneContext |  | DataTrigger.Binding | L17 |
| SafeFrameMargin | DataContext |  | Grid.Margin | L82 |
| ProximityRadarPosition | DataContext | A_Converter_RadarPositionEnum_to_HorizontalAlignment | Grid.HorizontalAlignment | L99 |
| ProximityRadarPosition | DataContext | A_Converter_RadarPositionEnum_to_VerticalAlignment | Grid.VerticalAlignment | L99 |
| IsSpeedoVisible | Ancestor=Page | A_FZBooleanToVisibilityConverter | HUDSpeedometerControl.Visibility | L114 |
| IsVisibilityOptionEnabled | DataContext | A_FZBooleanToVisibilityConverter | HUDInstructionControl.Visibility | L141 |
| (local:BlendValue.Blend) | ElementName=SubtitleSpaceMakerCompass |  | HUDHideSeekCompassControl.local:BindingProxy.A | L191 |

### Triggers

| Kind | Path / Property | Source | Value | Lines |
|---|---|---|---|---|
| DataTrigger | AreRaceBordersActive | Source=PART_UISceneContext | {StaticResource A_Boolean_True} | L17 |

`AreRaceBordersActive` (source `PART_UISceneContext`) -> `PART_LayoutRoot` Opacity animates to 0 (begin 0.4 s, 0.75 s long); on exit back to 1 (begin 0.1 s, 0.1 s, `FillBehavior=Stop`). L17-47.

### Radar position converters (L51-67)

`ProximityRadarPositionOptionsEnum` has six values in this file. The game setting picks one; A_Hud only maps it to the `HUDProximity` Grid alignment, the rest of the positioning is done in code through each radar item's `LocationX`/`LocationY` (inferred from `HUDProximityRadarControl.xaml`/`HUDProximityBlindspotControl.xaml` binding those paths).

| Enum value | HorizontalAlignment | VerticalAlignment |
|---|---|---|
| RightBottom | Right | Bottom |
| RightTop | Right | Bottom (same as RightBottom in XAML) |
| CenterLeft | Center | Center |
| CenterRight | Center | Center |
| CenterTop | Center | Center |
| CenterBottom | Center | Center |
| (Default) | Center | Center |

## HUD settings and what they drive

| Setting (where the option lives) | Binding / mechanism | Consumer (file:line) | Effect |
|---|---|---|---|
| HUD safe frame horizontal / vertical (`A_HUDOptions.xaml` L218-227, sliders shown only when `IsPC`) | `HUDSafeFrameHorizontal`, `HUDSafeFrameVertical`; slider ranges 0-0.69 and 0-0.25 (`PART_A_Double_HUDSafeFrame*Max` L59-60), tick 0.025, SmallChange 0.015 (L118-144) | `SafeFrameMargin` on `AdjustableSafeFrame`: `A_Hud.xaml` L82, `A_CarMeetsHud.xaml` L200, `A_CopterHud.xaml` L40, `A_PropPlacementHud.xaml` L739, `A_RouteBlueprintHud.xaml` L83, `A_BucketListChallengeCreationHud.xaml` L45, `A_ConfirmCarE3.xaml`, `A_RouteBlueprintCheckpointEditor.xaml`, `A_MimicControlTestScene.xaml`; `HUDProximityBlindspotControl.xaml` L66 has a `SafeFrameMargin` binding only inside an XML comment (not active) | Insets every HUD control. Preview corners: `A_HUDOptions.xaml` L272 (`HUDSafeFrameMargin`, `Textures/Anthem/Icons/Corner.png` L92 = `Icons/Corner.swatchbin` 64x64 in `media/UI/textures/Anthem.zip`) and `A_OptionsMenu.xaml` L190-227 (`SelectedOption.ShowSafeFrame`) |
| Radar position | `ProximityRadarPosition` | `A_Hud.xaml` L99-101 | `HUDProximity` alignment (table above) |
| Speedometer type (Analog / Digital / ElectricAnalog / ElectricDigital) | `SpeedometerOption` from `PART_UISceneContext`, overridden by the HUD data's own `SpeedometerOption` when not null | `HUDSpeedometerControl.xaml` L2558-2563 (template map, default `A_ControlTemplate_EmptySpeedometer`), L2602-2620 | Picks the speedometer template and its preloaded texture set (L908-917) |
| Speedometer shown | Page property `IsSpeedoVisible` | `A_Hud.xaml` L114; `Shared_Hud.xaml` L225 | Hides the speedo; the wait-spinner positioner (`A_Style_FrameworkElement_WaitSpinnerPositioner`, Shared_Hud L217-229) moves from right margin 254 (analog) / 360 (digital, `IsAnalog` False) to 0 |
| Units (`A_HUDOptions.xaml` L199, `Units`) | `IsUsingMPH` | `HUDSpeedometerControl.xaml` (4 bindings) | Speed unit textures/text |
| Instructions visibility | `IsVisibilityOptionEnabled` (on the HUD data of `HUDInstructionControl`) | `A_Hud.xaml` L141 | Collapses the instruction panel |
| Race borders | `AreRaceBordersActive` (`PART_UISceneContext`) | `A_Hud.xaml` L17 | Whole HUD fades out |
| Hide UI | `IsUIVisible` | `App.xaml` L86; `Global_Controls.xaml` L1509 | Page opacity 0 (every page with `A_Style_Page_Generic`) |
| Subtitles on / size / background | `SubtitlesEnabled`, `SubtitlesFontCapHeight`, `SubtitlesLineCount`, `SubtitlesBackgroundOpacity`, `SubtitlesLineHeight` on `DialogueControl` | `A_NotificationLayer.xaml` L547-630, L921-948 | Subtitle panel; the panel height is written to `A_GlobalStorageValue_SubtitlesHeight` (L562) which lifts HUD items |
| Subtitle/please-wait position | `DialoguePosition` (enum `DialogueSubtitlePosition`: HudAnalogSpeedometer, HudDigitalSpeedometer, HudNoSpeedometer, Normal) | `A_NotificationLayer.xaml` L457-536, L714-733, L904 | "Please wait" panel TranslateY -305 / -152 / -40 / 0 |
| Sign-language video size / position / background | `Video.VideoSize` (Small 400, Medium 500, Large 600; backgrounds 428x430 / 528x530 / 628x630), `Video.PositionOnScreen` (BottomLeft, CenterLeft, CenterRight, BottomRight; default Right/Bottom), `Video.BackgroundColor` | `A_NotificationLayer.xaml` L14-110, L846-880 | Sign-language video element |
| Other HUD options in `A_HUDOptions.xaml` L190-260 (Camera, Map, Anna, Convertible, QuickChat, Timers, WrongWay, Names, Ghosts, RaceFeats, MinorNotifications, ActivityInviteNotifications, Drivatar/Player liveries, PartyPrivacy, DriftHead*, HorizonPromoCarLabel, HideInactiveMouseOnHUD, LensEffects, OnlineFreeroamRewindMode, TelemetryDataOut*) | `SpinnerControl SelectedIndex="{Binding <Name>}"` | No HUD scene or control binds these names | Applied by code: they decide whether a HUD status is raised at all (inferred). The Speedometer option is commented out twice: its `TileMenuDataItem` at L27 and its `SpinnerControl` at L198 |
| HUD scale | none | No XAML binding contains a HUD-scale property (searched every `.xaml` for bindings whose path contains `Scale`; only the resolution scaler, transform `ScaleX/ScaleY` element bindings and livery/photo properties exist) | Applied by code (inferred) |

`A_OptionsMenu.xaml` (root `OptionsMenu`) is data-driven: categories and options come from code (`Categories`, `CurrentCategory.Options`, `SelectedOption.*`), so the newer settings pages (including HUD scale and radar) have no per-option XAML (inferred from L600-664).

## HUD status routing (HUDPriorities.xml)

The file comment (L1-18) says: a priority with a single status is for statuses shown unconditionally, multi-instance statuses (spatials) are `<bundle>`s, and changes need "Build UI Scenes" from "the launcher" and a reboot. That statuses in one `<priority>` compete with the first listed winning is inferred from the comment's example (to make activation prompts appear instead of the radio, `HUDStatusActivation` is listed before `HUDStatusRadio`, L5-8); the comment does not state the rule outright. 7 bundles (L23-29): HideSeekStatusPickupActivation, HUDStatusARActivation, HUDStatusARLocation, HUDStatusARCheckpoint, HUDStatusARFlagRushFlag, HUDStatusEliminatorLootActivation, HUDStatusARBullseye. 169 status entries, 117 unique ids. Two entries are spelled `<statud ...>` (L45 and L84, both `HUDStatusScheduledEventConfirmation`).

| Priority name | Line | Entries | Order (first wins; [x] = inside priority_group) |
|---|---|---|---|
| PressToActivate | L33 | 36 | HUDStatusActivateBlocker > HUDStatusSyncIssue > HUDStatusPopupConvoyInvite > HUDStatusPopupSessionInvite > HUDStatusPopupFriendRequest > HUDStatusDisconnectedNotification > HUDStatusPopupEventInvite > HUDStatusPartyLeaderActionPrompt > HUDStatusMatchmakingNotification > HUDStatusPopupGroupFormConvoy > HUDStatusResetCarPosPrompt > HUDStatusScheduledEventConfirmation (statud typo) > HUDStatusPopupHeadToHead > HUDStatusNetworkPartyStatusPrompt > HUDStatusAutoDriveInactivityWarning > HUDStatusCeasedEarningRewardsWarning > HUDStatusNetworkLifeMigration > HUDStatusMajorNotification > HUDStatusNetworkBucketListWaitPlayer > HUDStatusPopupConnectionPreference > HUDStatusActivation > HUDPriorityStuntPartySignup > HUDStatusRivalsEverywhereParking > HUDStatusRivalsEverywhereAmbient > HUDStatusCreationInfo_Activatable > [HUDStatusMinorNotificationForzathon] > [HUDStatusMinorNotification] > [HUDStatusRivalsEverywhere] > HUDStatusARRaceEncounterActivation > HUDStatusStuntParty > HUDStatusPopupAvailableHorizonArcadeEvent > HUDStatusPopupDeepLink > HUDStatusAuctionNotification > HUDStatusRewardReveals > HUDStatusHorizonChaseKickoff > HUDStatusSeasonCountdown_Activatable |
| CenterExtremeTopScreen | L74 | 52 | HUDStatusSyncIssue > HUDStatusPopupConvoyInvite > HUDStatusPopupSessionInvite > HUDStatusDisconnectedNotification > HUDStatusPopupEventInvite > HUDStatusPartyLeaderActionPrompt > HUDStatusMatchmakingNotification > HUDStatusPopupGroupFormConvoy > HUDStatusResetCarPosPrompt > HUDStatusScheduledEventConfirmation (statud typo) > HUDStatusPopupHeadToHead > HUDStatusEliminatorChallenge > HUDStatusPopupHorizonTour > HUDStatusNetworkPartyStatusPrompt > HUDStatusAutoDriveInactivityWarning > HUDStatusInactivityWarning > HUDStatusCeasedEarningRewardsWarning > HUDStatusNetworkLifeMigration > HUDStatusPopupSynchronization > HUDStatusRoadTripEventStarting > HUDStatusNetworkBucketListWaitPlayer > HUDStatusSystemWarning > HUDStatusNetworkLeaderChange > HUDStatusEliminatorActivityNotice > HUDStatusEliminatorPlayerEliminated > HUDStatusPopupConnectionPreference > HUDStatusNetworkMatchMakingProgress > HUDStatusPartyNotification > HUDPriorityStuntPartySignup > HUDStatusNetworkRaceStarting > HUDStatusNetworkActionForbidden > HUDStatusNetworkLatencyWarning > HUDStatusStuntParty > HUDStatusPopupAvailableHorizonArcadeEvent > HUDStatusNetworkPlayerLeft > HUDStatusNetworkPlayerJoined > HUDStatusNetworkPlayerJoining > HUDStatusNetworkMatchMakingComplete > HUDStatusQuickChatPartyState > HUDStatusPopupDeepLink > HUDStatusNetworkOnlyPlayerPrompt > HUDStatusPopupColabEnded > HUDStatusScheduledEventSignup > HUDStatusScheduledEvent > HUDStatusNetworkEventProgress > HUDStatusNetworkPartyStatus > HUDStatusNetworkConvoySynchronizing > HUDStatusAuctionNotification > HUDStatusHorizonChaseKickoff > HUDStatusSeasonCountdown_Activatable > HUDStatusSeasonCountdown > HUDStatusPopupLeftConvoyOnEstateEntry |
| CenterTopTopScreen | L131 | 3 | HUDStatusDragRaceLights > HUDStatusAnnouncement > HUDStatusSkill |
| CenterTopScreen | L137 | 9 | HUDStatusDummyEliminatorAnnouncement > HUDStatusDummyHideSeekAnnouncement > HUDStatusCountdownNotification > HUDStatusRaceVersus > HUDStatusMajorNotificationHeadToHead > HUDStatusMajorNotification > HUDStatusAnnouncement > HUDStatusActivation > HUDStatusWrongWay |
| LeftCenterScreen | L149 | 4 | HUDStatusFullscreenTitle > HUDStatusChallengeObjectives > HUDStatusRadio > HUDStatusInfoFeed |
| LeftCenterTopScreen | L156 | 3 | HUDStatusActivation > HUDStatusRadio > HUDStatusInfoFeed |
| LeftCenterCenterScreen | L162 | 4 | HUDStatusFullscreenTitle > HUDStatusCurrencyAward_HiPri > HUDStatusActivation > HUDStatusCurrencyAward |
| XPHudSkillsTiming | L169 | 3 | HUDStatusCurrencyAward_HiPri > HUDStatusSkillToken > HUDStatusCurrencyAward |
| SkillSongTiming | L175 | 2 | HUDStatusSkillToken > HUDStatusSkillSong |
| Radar | L180 | 1 | HUDStatusProximityRadar |
| Blindspot | L184 | 1 | HUDStatusProximityBlindspot |
| CenterBottomScreen | L188 | 15 | HUDStatusPauseBlockedMinorNotification > HUDStatusStagedAmbientEvent > HUDStatusEliminatorUpgradeChoice > HUDStatusEliminatorUpgradeLoot > HUDStatusHideSeekCompass > HUDStatusTutorialInRace > HUDStatusMinorNotificationInRace > HUDStatusRaceCountdown > HUDStatusRivalsEverywhereParking > HUDStatusRivalsEverywhereAmbient > HUDStatusStuntPartyProgress > [HUDStatusMinorNotificationForzathon] > [HUDStatusMinorNotification] > [HUDStatusRivalsEverywhere] > HUDStatusPressButton |
| LeftTopScreen | L208 | 5 | HUDStatusCreationInfo > HUDStatusCreationInfo_Activatable > HUDStatusChallenge > HUDStatusNetworkRoadTripDestinationDrive > HUDStatusInstruction |
| LeftBottomScreen | L216 | 1 | HUDStatusAnna |
| PlayerList | L220 | 2 | HUDStatusMiniLeaderboard > HUDStatusPlayerList |
| ActiveOnHUDOnly | L225 | 1 | HUDStatusDummyNotInHUD |
| ARRaceEncounter | L230 | 1 | HUDStatusEliminatorAREncounterActivation |
| (unnamed) | L234 | 1 | HUDStatusRewardReveals |
| (unnamed) | L238 | 1 | HUDStatusPressButtonStack |
| (unnamed) | L242 | 1 | HUDStatus321 |
| (unnamed) | L246 | 1 | HUDStatusConvertible |
| (unnamed) | L250 | 1 | HUDStatusEliminatorCarGrade |
| (unnamed) | L254 | 1 | HUDStatusEliminatorProgress |
| (unnamed) | L258 | 1 | HUDStatusHideSeekProgress |
| (unnamed) | L262 | 1 | HUDStatusRaceProgress |
| (unnamed) | L266 | 1 | HUDStatusReticle |
| (unnamed) | L270 | 1 | HUDStatusTestDriveTimeLeft |
| (unnamed) | L274 | 1 | HUDStatusSpeedometer |
| (unnamed) | L278 | 1 | HUDStatusTutorialPrompt |
| (unnamed) | L282 | 1 | HUDStatusWaitSpinner |
| (unnamed) | L286 | 2 | HUDStatusRaceCountdown > HUDStatusChevrons |
| (unnamed) | L291 | 11 | HUDStatusNetworkLatencyWarning > HUDStatusNetworkPlayerLeft > HUDStatusNetworkPlayerJoined > HUDStatusNetworkPlayerJoining > HUDStatusNetworkMatchMakingComplete > HUDStatusNetworkOnlyPlayerPrompt > HUDStatusNetworkEventProgress > HUDStatusNetworkPartyStatus > HUDStatusNetworkConvoySynchronizing > HUDStatusWarningToastEstateTutorial > HUDStatusWarningToast |

## AR scenes (in-world labels)

All eight `AR_*` pages have no transition preset and no LayoutRoot box. Named storyboards prefixed `PART_` are started by code (inferred from the naming convention shared with `PART_` element names):

| Scene | `PART_` storyboards |
|---|---|
| AR_Activation | PART_A_Storyboard_AR_Appear, PART_A_Storyboard_AR_Abandon, PART_A_Storyboard_AR_Discover |
| AR_Billboard | PART_A_Storyboard_AR_Appear, PART_A_Storyboard_AR_Abandon |
| AR_Checkpoint | PART_A_Storyboard_AR_Appear, PART_A_Storyboard_AR_FastAppear, PART_A_Storyboard_AR_Abandon |
| AR_FlagRush | PART_A_Storyboard_AR_Appear, PART_A_Storyboard_AR_Abandon |
| AR_HideSeekPickupActivation | none: its storyboards are keyed `A_Storyboard_AR_Appear` (L60-61), `A_Storyboard_AR_Abandon` (L113), `A_Storyboard_AR_Discover` (L126) without the prefix, unlike its near-copy AR_LootActivation (L54-55, L107) (inferred: code may not find them) |
| AR_LootActivation | PART_A_Storyboard_AR_Appear, PART_A_Storyboard_AR_Abandon, PART_A_Storyboard_AR_Discover |
| AR_OpponentLabel | PART_ShowCarLabel, PART_HideCarLabel, PART_DetailedCarLabel, PART_SimpleCarLabel |
| AR_RaceEncounterActivation | PART_TransitionIn, PART_Focus, PART_Blur, PART_Activated, PART_A_Storyboard_AR_Abandon |

`AR_HideSeekPickupActivation.xaml` and `AR_LootActivation.xaml` share `x:Class ForzaUI.Scenes.Anthem.AR_EliminatorLootActivation`.

### AR_Activation

Floating label for activities and locations: a vertical stalk (`Textures/Anthem/Gradients/SpatialStalk.png`), top icon (`PART_TopIcon`, also exposed as the page's `TopIcon`), up to two name lines (`ARNameLine1Text`, `ARNameLine2Text`, line 1 upper-cased), a header (`ARHeaderText`) and alternative text while undiscovered (`AugmentedRealityData.UndiscoveredLine1Text/2Text`, shown when `IsDiscovered` is False). Name text colours: `A_Color_ActivationPreNameText` #FF00FFEF, `A_Color_ActivationNameText` #FFFFFFFF (L18-19). Line spacing switches to 34 for CHS/CHT/JP/KO (`A_LangStrToSpatialLineSpacingHeight` L21-26, via `PART_UISceneContext.LangStr`). Name text styles: top line Horizon A 48 (L31-41), bottom line Horizon C 88, wraps at MaxWidth 800 (L42-58).

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/AR_Activation.xaml |
| Size | 30325 bytes, 501 lines, 198 elements |
| Root element / x:Class | ARActivation / ForzaUI.Scenes.Anthem.AR_Activation |
| Root attributes | HorizontalAlignment=Center; RenderTransformOrigin=0.5,0.5; VerticalAlignment=Center; x:Name=page; Opacity=0; Style={StaticResource A_PageStyle_AR_Activation}; TopIcon={Binding ElementName=PART_TopIcon} |
| Transition preset | (none) |
| Layout-root elements | (none) |
| Bindings | 31 total, 15 unique path+source |
| Triggers | 4 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | ARActivation page L1 |
| Style setters Visibility=Collapsed/Hidden | 0 |
| Named elements | 15 |
| Overridden by mods in this repo | (none) |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| (source object) | ElementName=PART_TopIcon |  | ARActivation.TopIcon | L1 |
| ARNameLine1Text | DataContext | A_StringVisConverter | DataTrigger.Binding, FZTextBlock.Visibility, Setter.Setter:Visibility | L55,404,436 |
| AugmentedRealityData.IsDiscovered | DataContext |  | DataTrigger.Binding | L280,424,438 |
| LangStr | Source=PART_UISceneContext | A_LangStrToSpatialLineSpacingHeight | RowDefinition.Height | L335 |
| AugmentedRealityData.ObjectType | DataContext | A_MappingConverter_FZMaterial_Margin_FromDataType | ContentControl.Margin | L340 |
| AugmentedRealityData | DataContext |  | ContentControl.Content | L354,433 |
| AugmentedRealityData.ObjectType | DataContext | A_MappingConverter_FZMaterial_VerticalContentAlignment_FromDataType | ContentControl.VerticalContentAlignment | L354 |
| ShownOnHUD | DataContext | A_FZBooleanToVisibilityConverter_UseHidden_Inverse | ContentControl.Visibility | L354 |
| Height | DataContext |  | FZMaterial.Height | L392 |
| AugmentedRealityData.IsDiscovered | DataContext | A_FZBooleanToVisibilityConverter | ContentControl.Visibility | L399,448 |
| ARNameLine1Text | DataContext | A_StringToUpper | FZTextBlock.Text | L404 |
| ActualWidth | ElementName=TopValue2TextContainer |  | Setter.Setter:Width | L421 |
| ActualWidth | ElementName=TopValueUndiscovered2TextContainer |  | Setter.Setter:Width | L425 |
| ActualWidth | ElementName=TopValueContainer |  | FrameworkElement.Width | L431 |
| AugmentedRealityData.UndiscoveredLine1Text | DataContext | A_StringVisConverter | FZTextBlock.Visibility, Setter.Setter:Visibility | L439,466 |
| ARNameLine2Text | DataContext | A_StringVisConverter | FZTextBlock.Visibility | L454 |
| ARNameLine2Text | DataContext |  | FZTextBlock.Text | L454 |
| AugmentedRealityData.IsDiscovered | DataContext | A_FZBooleanToVisibilityConverter_Inverse | ContentControl.Visibility | L461,472 |
| AugmentedRealityData.UndiscoveredLine1Text | DataContext |  | FZTextBlock.Text | L466 |
| AugmentedRealityData.UndiscoveredLine2Text | DataContext | A_StringVisConverter | FZTextBlock.Visibility | L478 |
| AugmentedRealityData.UndiscoveredLine2Text | DataContext |  | FZTextBlock.Text | L478 |
| ARHeaderText | DataContext | A_StringVisConverter | ContentControl.Visibility | L485 |
| ARHeaderText | DataContext |  | FZTextBlock.Text | L493 |

| Kind | Path / Property | Source | Value | Lines |
|---|---|---|---|---|
| DataTrigger | ARNameLine1Text | DataContext | {x:Static Visibility.Collapsed} | L55 |
| DataTrigger | AugmentedRealityData.IsDiscovered | DataContext | False | L280,424,438 |

Named elements: `page` (ARActivation L1), `TopIconContainer` (ContentControl L340), `PART_TopIcon` (ContentControl L354), `StalkTop` (FZMaterial L375), `LongStalk` (ContentControl L388), `TopValue` (ContentControl L399), `TopValueContainer` (Decorator L403), `Divider` (ContentControl L410), `TopValue2` (ContentControl L448), `TopValue2TextContainer` (Decorator L453), `TopValueUndiscovered` (ContentControl L461), `TopValueUndiscovered2` (ContentControl L472), `TopValueUndiscovered2TextContainer` (Decorator L477), `Header` (ContentControl L485), `PlayStoryboardEventFire` (EventFire L498)

### AR_Billboard

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/AR_Billboard.xaml |
| Size | 4110 bytes, 80 lines, 32 elements |
| Root element / x:Class | Page / ForzaUI.Scenes.Anthem.AR_Billboard |
| Root attributes | HorizontalAlignment=Center; RenderTransformOrigin=0.5,0.5; VerticalAlignment=Center; x:Name=page; Style={StaticResource A_PageStyle_AR_Activation} |
| Transition preset | (none) |
| Layout-root elements | (none) |
| Bindings | 1 total, 1 unique path+source |
| Triggers | 0 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | (none) |
| Style setters Visibility=Collapsed/Hidden | 0 |
| Named elements | 2 |
| Overridden by mods in this repo | (none) |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| BillboardImage | DataContext |  | FZMaterial.ImageSource | L77 |

### AR_Checkpoint

Race checkpoint marker. `A_Style_HideWhenIsClose` (L59-77) compares `ARDistance` with `MinDistance` (`CompareValue.A/B`); result -1 (closer than the minimum) runs `A_Storyboard_HideMe`, otherwise `A_Storyboard_ShowMe`. Colour and size come from `CheckPointTypes` through `A_Converter_CheckPointTypeToColor` / `A_Converter_CheckPointTypeToSize`.

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/AR_Checkpoint.xaml |
| Size | 18843 bytes, 329 lines, 125 elements |
| Root element / x:Class | Page / ForzaUI.Scenes.Anthem.AR_Checkpoint |
| Root attributes | x:Name=page; Height=108; Width=192; RenderTransformOrigin=0.5,0.5 |
| Transition preset | (none) |
| Layout-root elements | (none) |
| Bindings | 13 total, 10 unique path+source |
| Triggers | 1 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | (none) |
| Style setters Visibility=Collapsed/Hidden | 0 |
| Named elements | 8 |
| Overridden by mods in this repo | (none) |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| ARDistance | DataContext |  | Setter.Setter:local:CompareValue.A | L61 |
| MinDistance | DataContext |  | Setter.Setter:local:CompareValue.B | L63 |
| CheckPointTypes | DataContext | A_Converter_CheckPointTypeToColor | FZMaterialPresetRoundtangle.GradientColorA, FZMaterialPresetRoundtangle.GradientColorB | L208 |
| Icon | DataContext |  | Setter.Setter:Tag | L220 |
| Tag | ElementName=PART_IconMaterial | A_StringVisConverter | Decorator.Visibility | L233 |
| Tag | Self |  | FZMaterial.ImageSource | L240 |
| Downloaded | Self | A_FZBooleanToVisibilityConverter_UseHidden | FZMaterial.Visibility | L240 |
| CheckPointTypes | DataContext | A_Converter_CheckPointTypeToSize | FZMaterial.Height, FZMaterial.Width | L240 |
| Distance | DataContext | A_StringToUpper | FZTextBlock.Text | L256 |
| Title | DataContext |  | FZTextBlock.Text | L288 |
| Height | DataContext |  | FZMaterial.Height | L318 |

| Kind | Path / Property | Source | Value | Lines |
|---|---|---|---|---|
| Trigger | local:CompareValue.Result |  | -1 | L68 |

Named elements: `page` (Page L1), `IconContainer` (Decorator L233), `PART_IconMaterial` (FZMaterial L240), `TopTitle` (ContentControl L250), `Divider` (FZMaterial L267), `TopTitle2` (ContentControl L280), `Arrow` (ContentControl L298), `AllStalk` (ContentControl L311)

### AR_FlagRush

Flag Rush flag/zone marker. `A_Style_HideWhenClose` (L104-119) hides when `ARDistance` compared with `ConverterParameter=50` returns -1. `IsFlag` switches between the flag and zone icon (`Icons/Spatial/FlagRush/Flag_Icon.png`, `FlagZone_Icon.png`); `ColorIndex` -> `A_Converter_ColorIndexToColor` tints it.

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/AR_FlagRush.xaml |
| Size | 20305 bytes, 374 lines, 150 elements |
| Root element / x:Class | Page / ForzaUI.Scenes.Anthem.AR_FlagRush |
| Root attributes | x:Name=page; Height=108; Width=192; RenderTransformOrigin=0.5,0.5 |
| Transition preset | (none) |
| Layout-root elements | (none) |
| Bindings | 14 total, 6 unique path+source |
| Triggers | 3 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | (none) |
| Style setters Visibility=Collapsed/Hidden | 0 |
| Named elements | 8 |
| Overridden by mods in this repo | (none) |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| ColorIndex | DataContext | A_Converter_ColorIndexToColor | Setter.Setter:Color | L36,248 |
| ARDistance | DataContext | A_Converter_Compare_MinDistance | DataTrigger.Binding | L107 |
| IsFlag | DataContext |  | DataTrigger.Binding | L209,229 |
| IsFlag | DataContext | A_FZBooleanToVisibilityConverter_Inverse | StackPanel.Visibility | L255 |
| Distance | DataContext | A_StringToUpper | FZTextBlock.Text | L268,335 |
| Title | DataContext |  | FZTextBlock.Text | L282,320 |
| IsFlag | DataContext | A_FZBooleanToVisibilityConverter | FZMaterial.Visibility, Grid.Visibility | L301,310,351 |
| Height | DataContext |  | FZMaterial.Height | L363 |

| Kind | Path / Property | Source | Value | Lines |
|---|---|---|---|---|
| DataTrigger | ARDistance | DataContext | -1 | L107 |
| DataTrigger | IsFlag | DataContext | True | L209,229 |

### AR_HideSeekPickupActivation

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/AR_HideSeekPickupActivation.xaml |
| Size | 17505 bytes, 308 lines, 129 elements |
| Root element / x:Class | Page / ForzaUI.Scenes.Anthem.AR_EliminatorLootActivation |
| Root attributes | HorizontalAlignment=Center; RenderTransformOrigin=0.5,0.5; VerticalAlignment=Center; x:Name=page; Style={StaticResource A_PageStyle_AR_Activation} |
| Transition preset | (none) |
| Layout-root elements | (none) |
| Bindings | 10 total, 8 unique path+source |
| Triggers | 0 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | (none) |
| Style setters Visibility=Collapsed/Hidden | 0 |
| Named elements | 7 |
| Overridden by mods in this repo | (none) |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| IsLocalPlayerHider | DataContext | A_Converter_IsLocalPlayerHider_To_Color | Setter.Setter:Color | L173 |
| AugmentedRealityData.ObjectType | DataContext | A_MappingConverter_FZMaterial_Margin_FromDataType | Decorator.Margin | L226 |
| AugmentedRealityData | DataContext |  | ContentControl.Content, FZMaterial.DataContext | L240,278 |
| ShownOnHUD | DataContext | A_FZBooleanToVisibilityConverter_UseHidden_Inverse | ContentControl.Visibility | L240 |
| Height | DataContext |  | FZMaterial.Height | L262 |
| AugmentedRealityData.PickupType | DataContext | A_MappingConverter_PickupType_To_Name_UpperCase | FZTextBlock.Text | L273 |
| AugmentedRealityData.Distance | DataContext | A_FZBooleanToVisibilityConverter | FZTextBlock.Visibility | L284 |
| AugmentedRealityData.Distance | DataContext | A_Converter_MediumLengthUnit | FZTextBlock.Text | L284 |
| AugmentedRealityData.IsLocalPlayerHider | DataContext | A_Converter_IsLocalPlayerHider_To_Color | FZMaterial.Color | L293 |

### AR_LootActivation

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/AR_LootActivation.xaml |
| Size | 17012 bytes, 300 lines, 122 elements |
| Root element / x:Class | Page / ForzaUI.Scenes.Anthem.AR_EliminatorLootActivation |
| Root attributes | HorizontalAlignment=Center; RenderTransformOrigin=0.5,0.5; VerticalAlignment=Center; x:Name=page; Style={StaticResource A_PageStyle_AR_Activation} |
| Transition preset | (none) |
| Layout-root elements | (none) |
| Bindings | 14 total, 8 unique path+source |
| Triggers | 0 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | (none) |
| Style setters Visibility=Collapsed/Hidden | 0 |
| Named elements | 7 |
| Overridden by mods in this repo | (none) |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| CarInfo.CarGrade | DataContext | A_Converter_Grade_To_BaseColor | FZMaterial.Color, Setter.Setter:Color | L162,284 |
| LangStr | Source=PART_UISceneContext | A_LangStrToSpatialLineSpacingHeight | RowDefinition.Height | L208,210 |
| AugmentedRealityData.ObjectType | DataContext | A_MappingConverter_FZMaterial_Margin_FromDataType | Decorator.Margin | L216 |
| AugmentedRealityData | DataContext |  | ContentControl.Content, FZMaterial.DataContext | L230,269,284 |
| ShownOnHUD | DataContext | A_FZBooleanToVisibilityConverter_UseHidden_Inverse | ContentControl.Visibility | L230 |
| Height | DataContext |  | FZMaterial.Height | L252 |
| AugmentedRealityData.CarInfo.CarDisplayName | DataContext | A_StringVisConverter | FZTextBlock.Visibility | L263 |
| AugmentedRealityData.CarInfo.CarDisplayName | DataContext | A_StringToUpper | FZTextBlock.Text | L263 |
| AugmentedRealityData.Distance | DataContext | A_FZBooleanToVisibilityConverter | FZTextBlock.Visibility | L275 |
| AugmentedRealityData.Distance | DataContext | A_Converter_MediumLengthUnit | FZTextBlock.Text | L275 |

### AR_OpponentLabel (player name tags)

Root Page Opacity 0 (shown by code storyboards). `PART_LayoutRoot` (L275) Opacity = `OpacityOverride`, RenderTransform ScaleX/ScaleY 1.3 (L278-281). The first child Grid collapses when `CarLabelSessionMode` = Rivals (L286-297). `DetailedOpacity` collapses when `HideSeekShowIconOnly`. Text box: `UserProfile.FormattedGamertag` (L509, L517), badge `UserProfile.BadgeId` (L525); status pill `StatusText` (L452); quick chat `ChatText` (L456, Collapsed in markup, shown by the `NewChat` EventFire storyboard L571); far-player pointer `Icons/Spatial/Driverlabel/Arrow.png` 164x164 at Margin 0,0,0,-80 (L463). `IsLightweightLabelFeatureEnabled` inverts `DepthTest` on four inline `FZMaterialPreset`s (L495, L504, L514, L520), so the light-weight label draws without depth testing (inferred from the property name); the `LightweightBackground` material (L482-483) instead uses a fixed preset named `A_FZMaterialPresetGlass_LightweightCarLabelBackground_WithoutDepthTest`.

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/AR_OpponentLabel.xaml |
| Size | 39163 bytes, 586 lines, 197 elements |
| Root element / x:Class | Page / ForzaUI.Scenes.Anthem.AR_OpponentLabel |
| Root attributes | x:Name=page; DataContext={Binding RelativeSource={RelativeSource Self}}; Opacity=0 |
| Transition preset | (none) |
| Layout-root elements | Grid PART_LayoutRoot L275   |
| Bindings | 33 total, 22 unique path+source |
| Triggers | 1 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | FZTextBlock ChatText L456 (Collapsed) |
| Opacity="0" in markup | Page page L1, FZMaterial StatusPill L439, FZMaterial LightweightBackground L482 |
| Style setters Visibility=Collapsed/Hidden | 1 |
| Named elements | 23 |
| Overridden by mods in this repo | VCCC-NameTags, VCCC-NameTags-Box, VCCC-NameTags-Silver |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| OpacityOverride | DataContext |  | Grid.Opacity | L275 |
| CarLabelSessionMode | DataContext |  | DataTrigger.Binding | L290 |
| HideSeekShowIconOnly | DataContext | A_FZBooleanToVisibilityConverter_Inverse | Decorator.Visibility, Grid.Visibility | L298,508,524 |
| EliminatorCarInfo.CarGrade | DataContext | A_Converter_Grade_To_Preset | FZMaterialPresetRoundtangle.BasedOn | L308 |
| UserProfile.Wristband | DataContext | CompareConverter(inline) | Decorator.Visibility | L319 |
| CarLabelSessionMode | DataContext | CompareConverter(inline) | Decorator.Visibility | L320 |
| UserProfile.XP | DataContext | A_Converter_PrestigeLevelToVisibilityFromXP | FZMaterial.Visibility | L321 |
| UserProfile.XP | DataContext | A_XPConverter_Prestige | FZTextBlock.Text | L329,337 |
| ActualWidth | ElementName=TextBox |  | Decorator.Width | L356 |
| ActualWidth | ElementName=TrimSize |  | Control.Width | L367 |
| ActualHeight | ElementName=TrimSize |  | Control.Height | L367 |
| Interacting | DataContext | A_FZBooleanToVisibilityConverter_UseHidden_Inverse | Control.Visibility | L367 |
| EliminatorCarInfo.CarGrade | DataContext | A_Converter_HUD_Label_LevelTexture | FZMaterial.ImageSource | L376 |
| Interacting | DataContext | A_FZBooleanToVisibilityConverter_UseHidden | FZMaterial.Visibility | L380 |
| IsHighValueTarget | DataContext | A_FZBooleanToVisibilityConverter | FZMaterial.Visibility | L402 |
| StatusText | DataContext |  | FZTextBlock.Text | L452 |
| ChatText | DataContext |  | FZTextBlock.Text | L456 |
| ActualWidth | ElementName=LeftBoxes |  | Decorator.Width | L479 |
| HideSeekPingActive | DataContext | A_FZBooleanToVisibilityConverter | FZMaterial.Visibility | L489 |
| IsLightweightLabelFeatureEnabled | DataContext | A_Converter_Boolean_Invert | FZMaterialPreset.DepthTest | L495,504,514,520 |
| HideSeekChaseBreakerActive | DataContext | A_FZBooleanToVisibilityConverter | FZMaterial.Visibility | L498 |
| UserProfile.FormattedGamertag | DataContext |  | FZTextBlock.Text | L509,517 |
| UserProfile.BadgeId | DataContext |  | PlayerAdornmentControl.BadgeId | L525 |
| ActualWidth | ElementName=RightBox |  | Decorator.Width | L532 |
| Visibility | ElementName=RightBox |  | Decorator.Visibility | L532 |

| Kind | Path / Property | Source | Value | Lines |
|---|---|---|---|---|
| DataTrigger | CarLabelSessionMode | DataContext | {x:Static local:CarLabelSessionMode.Rivals} | L290 |

Named elements: `page` (Page L1), `PART_LayoutRoot` (Grid L275), `DetailedOpacity` (Decorator L298), `TrimSize` (Grid L301), `LeftBoxes` (StackPanel L317), `PrestigeIcon` (Decorator L319), `LeftBox` (Control L345), `EliminatorLevelBacking` (FZMaterial L348), `RightBox` (Control L359), `EliminatorLevelPanel` (Decorator L375), `H2HIcon` (FZMaterial L394), `HVTIcon` (FZMaterial L402), `PhotoIcon` (FZMaterial L414), `QuickChatHeightCalc` (Decorator L420), `StatusHeightCalc` (Decorator L424), `MultiplayerBuildingIcon` (FZMaterial L432), `StatusPill` (FZMaterial L439), `StatusText` (FZTextBlock L452), `ChatText` (FZTextBlock L456), `TextBox` (Decorator L480), `LightweightBackground` (FZMaterial L482), `NewChat` (BeginUIStoryboard L571), `NewStatus` (BeginUIStoryboard L575)

### AR_RaceEncounterActivation

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/AR_RaceEncounterActivation.xaml |
| Size | 8459 bytes, 143 lines, 52 elements |
| Root element / x:Class | Page / ForzaUI.Scenes.Anthem.AR_RaceEncounterActivation |
| Root attributes | HorizontalAlignment=Center; RenderTransformOrigin=0.5,0.5; VerticalAlignment=Stretch; x:Name=page |
| Transition preset | (none) |
| Layout-root elements | (none) |
| Bindings | 7 total, 6 unique path+source |
| Triggers | 1 (DataTrigger/Trigger/Multi*), 1 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | (none) |
| Style setters Visibility=Collapsed/Hidden | 0 |
| Named elements | 4 |
| Overridden by mods in this repo | (none) |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| ActivateCommand | DataContext |  | ControllerButtonControl.Command | L107 |
| ScreenReaderName | Self |  | ControllerButtonControl.local:MultiStringFormatter.Param0 | L107 |
| Text | ElementName=ActionText |  | ControllerButtonControl.local:MultiStringFormatter.Param1 | L107 |
| (local:MultiStringFormatter.Output) | Self |  | ControllerButtonControl.local:ScreenReader.Line | L107 |
| RaceDifficultyText | DataContext |  | DataTrigger.Binding, Setter.Setter:Text | L128,130 |
| InteractionText | DataContext |  | Setter.Setter:Text | L131 |

| Kind | Path / Property | Source | Value | Lines |
|---|---|---|---|---|
| DataTrigger | RaceDifficultyText | DataContext | {x:Null} | L130 |

## A_NotificationLayer.xaml (overlay above the HUD)

Separate page (not part of A_Hud) that hosts three HUD statuses plus the subtitle, caption, sign-language and watermark systems. The whole page collapses when `IsEnabled` is False (L827). Layout (L826-1021):

| Element | Line | Status / binding | Placement |
|---|---|---|---|
| `NotificationPopupControl` | L833 | `HUDStatusNotificationPopup`; style `A_Style_FrameworkElement_NotificationPopupControl` (L793-802) writes its height to `A_GlobalStorageValue_NotificationPopupHeight` while visible | Center/Top, Margin 0,43,0,0 |
| `HUD321Control` | L838 | `HUDStatus321` (race start countdown) | Center/Top, Margin 0,300,0,0 |
| StackPanel | L842 | `HUDRaceFinishCountdownControl` (`HUDStatusRaceCountdown`, also hosted by A_Hud L165) + 64-unit spacer visible only when `PART_UISceneContext.IsE3` | Center/Bottom, Margin 0,0,0,128 |
| `SignLanguageElement` | L849 | `Video.*` (see settings table); `PART_SignLanguage_Video` plays `Video.VideoPath`, no loop | from converters |
| Decorator > StackPanel | L879-945 (`Captions` L929, `DialogueControl` L939, `Move_Normal` L882) | Captions (`Subtitles.AudioCaption`, black backing at `SubtitlesBackgroundOpacity`) and `DialogueControl` (template `A_ControlTemplate_DialogueControl`) | Bottom; slides with `Move_Normal` when `DialoguePosition` = Normal |
| `HUDFullscreenTitleControl` | L946 | `HUDStatusFullscreenTitle` | Center/Center (control root) |
| `Subtitles` FZTextBlock | L948 | `Subtitles.Subtitle` | Width 1000, Center/Bottom, Margin 0,0,0,50 |
| FPS text | L957 | `VideoStats.Visible`, `VideoStats.FPS` (fallback Collapsed) | top-right |
| `FlightingWatermark` DockPanel | L966 | `ShowWatermark`; 15 gamertag copies (`WatermarkGamertag`, CapHeight 120, rotated -30) + `WatermarkBuildInfo` | full page, Opacity 0.2, scaled by `AutoScaleValue` |
| Build info | L1017 | `ShowBuildInfo`, `BuildInfo` | bottom-left, Opacity 0.8 |

Voice-over character icons (`Textures/Data_Bound/HUD/Voiceover_Icons/<Name>.png`) are picked from `CharacterId` by `A_MappingConverter_FZMaterial_Icon_FromCharacterId`.

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/A_NotificationLayer.xaml |
| Size | 75951 bytes, 1020 lines, 529 elements |
| Root element / x:Class | Page / ForzaUI.A_NotificationLayer |
| Root attributes | Style={StaticResource A_Style_Page_Generic}; DataContext={Binding RelativeSource={x:Static RelativeSource.Self}} |
| Transition preset | (none) |
| Layout-root elements | Grid  L828 A_Style_FrameworkElement_LayoutRoot Width=Auto Height=Auto HorizontalAlignment=Stretch VerticalAlignment=Stretch |
| Bindings | 86 total, 46 unique path+source |
| Triggers | 15 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | FZMaterial SpeakerIcon L390 (Hidden) |
| Opacity="0" in markup | Grid control_root L588 |
| Style setters Visibility=Collapsed/Hidden | 1 |
| Named elements | 20 |
| Overridden by mods in this repo | VCCC-Minimap |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| Video.VideoSize | DataContext | A_MappingConverter_SignLanguageVideoSize | Setter.Setter:Height, Setter.Setter:Width | L111,112,206 |
| Video.PositionOnScreen | DataContext | A_MappingConverter_SignLanguageVideoPositionOnScreen_HorizontalAlignment | Grid.HorizontalAlignment, Setter.Setter:HorizontalAlignment | L132,163,854 |
| Video.PositionOnScreen | DataContext | A_MappingConverter_SignLanguageVideoPositionOnScreen_VerticalAlignment | Condition.Binding, Grid.VerticalAlignment, Setter.Setter:VerticalAlignment | L133,164,212,854 |
| Video.PositionOnScreen | DataContext | A_MappingConverter_SignLanguageElement_Margin | Setter.Setter:Margin | L137 |
| Video.IsPlaying | DataContext |  | DataTrigger.Binding | L139 |
| Video.VideoSize | DataContext | A_MappingConverter_SignLanguageBackground_Width | Setter.Setter:Width | L165 |
| Video.VideoSize | DataContext | A_MappingConverter_SignLanguageBackground_Height | Setter.Setter:Height | L166 |
| Video.BackgroundColor | DataContext | A_MappingConverter_SignLanguageVideoBackgroundColorToColor | Setter.Setter:Color | L168 |
| Video.BackgroundColor | DataContext | A_MappingConverter_SignLanguageIsBackgroundActive | Condition.Binding, DataTrigger.Binding | L170,213 |
| Downloaded | Self | FZBooleanToVisibilityConverter(inline) | Setter.Setter:Visibility | L171,216 |
| Video.PositionOnScreen | DataContext | A_MappingConverter_SignLanguageVideoAndNoBackgroundAnchor_Margin | Setter.Setter:Margin | L186 |
| CharacterId | Ancestor=local:DialogueControl | A_MappingConverter_FZMaterial_Icon_FromCharacterId | FZMaterial.ImageSource | L392 |
| ImageSource | ElementName=CharacterIcon |  | DataTrigger.Binding | L397 |
| SubtitlesLineCount | Ancestor=local:DialogueControl | A_CompareConverter | DataTrigger.Binding | L547,552 |
| SubtitlesFontCapHeight | Ancestor=local:DialogueControl | A_Converter_SubtitleContainerSizeSingleLine | Setter.Setter:Height | L549 |
| SubtitlesFontCapHeight | Ancestor=local:DialogueControl | A_Converter_SubtitleContainerSizeMultiLine | Setter.Setter:Height | L554 |
| A | Source=A_GlobalStorageValue_SubtitlesHeight |  | Setter.Setter:local:BindingProxy.TunnelOut | L562 |
| SubtitlesFontCapHeight | Ancestor=local:DialogueControl | A_Converter_SubtitlesFontSizeValue | Setter.Setter:Tag | L568 |
| Opacity | ElementName=control_root | A_CompareConverter | DataTrigger.Binding | L571 |
| ActualHeight | Self |  | FZTextBlock.local:DialogueControl.TextHeight, Setter.Setter:local:BindingProxy.TunnelIn | L573,630,798 |
| Tag | Self | A_CompareConverter | DataTrigger.Binding | L576 |
| SubtitlesBackgroundOpacity | Ancestor=local:DialogueControl |  | FZMaterial.Opacity | L594 |
| SubtitlesEnabled | Ancestor=local:DialogueControl | A_FZBooleanToVisibilityConverter | DockPanel.Visibility, FZMaterial.Visibility | L594,600 |
| SubtitlesFontCapHeight | Ancestor=DialogueControl | A_Converter_SubtitleTopSpacing | Decorator.Height | L602,628 |
| CharacterDisplayName | Ancestor=local:DialogueControl |  | FZTextBlock.Text, FZTextBlock.local:MultiStringFormatter.Param0 | L603,676 |
| (local:MultiStringFormatter.Output) | Self |  | FZTextBlock.Text | L603 |
| CharacterId | Ancestor=local:DialogueControl | A_MappingConverter_FZMaterial_Color_FromCharacterId | FZTextBlock.Color | L603,676 |
| SubtitlesFontCapHeight | Ancestor=local:DialogueControl |  | FZTextBlock.CapHeight | L603,630 |
| Text | Ancestor=local:DialogueControl |  | FZTextBlock.Text | L630 |
| TextOffset | Ancestor=local:DialogueControl |  | FZTextBlock.local:BlendValue.Input | L630 |
| SubtitlesLineHeight | Ancestor=local:DialogueControl |  | FZTextBlock.LineHeight | L630 |
| (local:BlendValue.Output) | ElementName=text_element |  | TranslateTransform.Y | L642 |
| Blocking | Ancestor=local:DialogueControl | A_FZBooleanToVisibilityConverter | Grid.Visibility | L654 |
| DialoguePosition | DataContext | A_MappingConverter_FZMaterialGlassCapture_SubtitlePositionToVisibility | FZMaterialGlassCapture.Visibility | L670 |
| Show | Self |  | DataTrigger.Binding | L705 |
| DialoguePosition | DataContext |  | DataTrigger.Binding | L714,719,724,729,904 |
| WatermarkGamertag | DataContext |  | Setter.Setter:Text | L741 |
| AutoScaleValue | Source=PART_UIResolutionScaler |  | ScaleTransform.ScaleX, ScaleTransform.ScaleY | L762,787,820 |
| WatermarkBuildInfo | DataContext |  | Setter.Setter:Text | L773 |
| A | Source=A_GlobalStorageValue_NotificationPopupHeight |  | Setter.Setter:local:BindingProxy.TunnelOut | L794 |
| Visibility | Self |  | DataTrigger.Binding | L797 |
| BuildInfo | DataContext |  | Setter.Setter:Text | L806 |
| IsEnabled | DataContext | A_FZBooleanToVisibilityConverter | Grid.Visibility | L827 |
| IsE3 | Source=PART_UISceneContext | A_FZBooleanToVisibilityConverter | Decorator.Visibility | L846 |
| Video.PositionOnScreen | DataContext | A_MappingConverter_SignLanguageVideoPositionToBackgroundOrientation | ScaleTransform.ScaleX | L852,867 |
| Video.VideoPath | DataContext |  | FZMediaElement.Source | L860 |
| Subtitles.AudioCaption | DataContext | A_StringVisConverter | FZMaterial.Visibility | L921 |
| ActualWidth | ElementName=Captions | LinearTransformConverter(inline) | FZMaterial.Width | L921 |
| ActualHeight | ElementName=Captions | LinearTransformConverter(inline) | FZMaterial.Height | L921 |
| SubtitlesBackgroundOpacity | ElementName=DialogueControl |  | FZMaterial.Opacity | L921 |
| Subtitles.AudioCaption | DataContext |  | FZTextBlock.Text | L929 |
| SubtitlesFontCapHeight | ElementName=DialogueControl |  | FZTextBlock.CapHeight | L929 |
| SubtitlesLineHeight | Self |  | DialogueControl.TextLineHeight | L939 |
| Subtitles.Subtitle | DataContext |  | FZTextBlock.Text | L948 |
| VideoStats.Visible | DataContext | A_FZBooleanToVisibilityConverter | FZTextBlock.Visibility | L957 |
| VideoStats.FPS | DataContext |  | FZTextBlock.Text | L957 |
| ShowWatermark | DataContext | A_FZBooleanToVisibilityConverter | DockPanel.Visibility | L966 |
| ShowBuildInfo | DataContext | A_FZBooleanToVisibilityConverter | FZTextBlock.Visibility | L1017 |

| Kind | Path / Property | Source | Value | Lines |
|---|---|---|---|---|
| DataTrigger | Video.IsPlaying | DataContext | True | L139 |
| DataTrigger | Video.BackgroundColor | DataContext | True | L170 |
| MultiDataTrigger | (conditions) |  |  | L210 |
| DataTrigger | ImageSource | ElementName=CharacterIcon | {x:Null} | L397 |
| DataTrigger | SubtitlesLineCount | Ancestor=local:DialogueControl | {x:Static local:CompareResult.Equal} | L547 |
| DataTrigger | SubtitlesLineCount | Ancestor=local:DialogueControl | {x:Static local:CompareResult.GreaterThan} | L552 |
| DataTrigger | Opacity | ElementName=control_root | {x:Static local:CompareResult.GreaterThan} | L571 |
| DataTrigger | Tag | Self | {x:Static local:CompareResult.GreaterThan} | L576 |
| DataTrigger | Show | Self | True | L705 |
| DataTrigger | DialoguePosition | DataContext | {x:Static local:DialogueSubtitlePosition.HudAnalogSpeedometer} | L714 |
| DataTrigger | DialoguePosition | DataContext | {x:Static local:DialogueSubtitlePosition.HudDigitalSpeedometer} | L719 |
| DataTrigger | DialoguePosition | DataContext | {x:Static local:DialogueSubtitlePosition.HudNoSpeedometer} | L724 |
| DataTrigger | DialoguePosition | DataContext | {x:Static local:DialogueSubtitlePosition.Normal} | L729,904 |
| DataTrigger | Visibility | Self | {x:Static Visibility.Visible} | L797 |

## A_Telemetry.xaml (telemetry overlay)

Root `<TelemetryScene>` with `WindowWidth`/`WindowHeight` = scene size (L1-4). `PART_LayoutRoot` (L1266) has DataContext `TelemData` (all value paths below are on that object) and one state group `TelemetryStateGroup` with 8 states; every state and transition storyboard is a page resource (`A_Storyboard_<State>State`, `A_Storyboard_Transition_<From>To<To>`, 0.2 s generated duration). Content (L1377-2420) sits in a LayoutRoot Decorator, Grid Margin 72,215,82,132 (L1378). Page selector: `SpinnerControl` `Menu` (L1386, `MenuItems`/`MenuIndex` on the page) in a 330x50 white header pill. Panels (all `Opacity="0"` in markup, shown by the state storyboards): `GeneralPanel` L1402 (Height 614), `FrictionPanel` L1502, `SuspensionPanel` L1609, `AccelerationPanel` L1753, `TiresPanel` L1776, `HeatPanel` L1947, `DamagePanel` L2171. Code-drawn renderers: `FrictionCircleRenderer` x4 (`PART_TireFriction*`, L1524-1592), `AccelGraphRenderer` `PART_BodyAccelgraph` (L1762). Heat colour is driven by 12 `StoryboardController`s (`TireHeat<Wheel><L/M/R>_SBC`, L1981-2150). `BottomBar` (button hints, L1360) starts at Opacity 0; its Exit button is visible only when the page's `IsTelemetryToggleVisible` (L1365).

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/A_Telemetry.xaml |
| Size | 164354 bytes, 2419 lines, 861 elements |
| Root element / x:Class | TelemetryScene / ForzaUI.A_Telemetry |
| Root attributes | DataContext={Binding RelativeSource={RelativeSource Self}}; Style={StaticResource A_Style_Page_Generic}; WindowHeight={StaticResource A_Double_SceneHeight}; WindowWidth={StaticResource A_Double_SceneWidth}; x:Name=Page; IsPC={Binding IsPC, Source={StaticResource PART_UISceneContext}} |
| Transition preset | A_UIPageTransitionManagerPreset_Hud |
| Layout-root elements | Grid PART_LayoutRoot L1266 A_Style_FrameworkElement_FadeOnlyTransition_0 ; Decorator  L1377 A_Style_FrameworkElement_LayoutRoot  |
| Bindings | 139 total, 87 unique path+source |
| Triggers | 3 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | PART_HiddenState, PART_GeneralState, PART_FrictionState, PART_SuspensionState, PART_AccelerationState, PART_TiresState, PART_HeatState, PART_DamageState |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | ContentControl BottomBar L1360, Grid GeneralPanel L1402, Grid FrictionPanel L1502, Grid SuspensionPanel L1609, Grid AccelerationPanel L1753, Grid TiresPanel L1776, Grid HeatPanel L1947, Grid DamagePanel L2171 |
| Style setters Visibility=Collapsed/Hidden | 0 |
| Named elements | 64 |
| Overridden by mods in this repo | DarkMode family (13) |

| Visual state | Targets: property=final value(s) |
|---|---|
| PART_HiddenState | PART_LayoutRoot: Opacity=1; GeneralPanel: Opacity=0; FrictionPanel: Opacity=0; SuspensionPanel: Opacity=0; AccelerationPanel: Opacity=0; TiresPanel: Opacity=0; HeatPanel: Opacity=0; DamagePanel: Opacity=0; Menu: Opacity=0; BottomBar: Opacity=0 |
| PART_GeneralState | GeneralPanel: Opacity=1; FrictionPanel: Opacity=0; SuspensionPanel: Opacity=0; AccelerationPanel: Opacity=0; TiresPanel: Opacity=0; HeatPanel: Opacity=0; DamagePanel: Opacity=0; Menu: Opacity=1; BottomBar: Opacity=1 |
| PART_FrictionState | GeneralPanel: Opacity=0; FrictionPanel: Opacity=1; SuspensionPanel: Opacity=0; AccelerationPanel: Opacity=0; TiresPanel: Opacity=0; HeatPanel: Opacity=0; DamagePanel: Opacity=0; Menu: Opacity=1; BottomBar: Opacity=1 |
| PART_SuspensionState | GeneralPanel: Opacity=0; FrictionPanel: Opacity=0; SuspensionPanel: Opacity=1; AccelerationPanel: Opacity=0; TiresPanel: Opacity=0; HeatPanel: Opacity=0; DamagePanel: Opacity=0; Menu: Opacity=1; BottomBar: Opacity=1 |
| PART_AccelerationState | GeneralPanel: Opacity=0; FrictionPanel: Opacity=0; SuspensionPanel: Opacity=0; AccelerationPanel: Opacity=1; TiresPanel: Opacity=0; HeatPanel: Opacity=0; DamagePanel: Opacity=0; Menu: Opacity=1; BottomBar: Opacity=1 |
| PART_TiresState | GeneralPanel: Opacity=0; FrictionPanel: Opacity=0; SuspensionPanel: Opacity=0; AccelerationPanel: Opacity=0; TiresPanel: Opacity=1; HeatPanel: Opacity=0; DamagePanel: Opacity=0; Menu: Opacity=1; BottomBar: Opacity=1 |
| PART_HeatState | GeneralPanel: Opacity=0; FrictionPanel: Opacity=0; SuspensionPanel: Opacity=0; AccelerationPanel: Opacity=0; TiresPanel: Opacity=0; HeatPanel: Opacity=1; DamagePanel: Opacity=0; Menu: Opacity=1; BottomBar: Opacity=1 |
| PART_DamageState | GeneralPanel: Opacity=0; FrictionPanel: Opacity=0; SuspensionPanel: Opacity=0; AccelerationPanel: Opacity=0; TiresPanel: Opacity=0; HeatPanel: Opacity=0; DamagePanel: Opacity=1; Menu: Opacity=1; BottomBar: Opacity=1 |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| IsPC | Source=PART_UISceneContext |  | TelemetryScene.IsPC | L1 |
| (TemplateBinding) Content | TemplatedParent |  | ContentControl.Content, FastTextBlock.Text | L190,201,211,223,237,249,263,275,+1 |
| (TemplateBinding) Tag | TemplatedParent |  | FastTextBlock.Text | L214,226,240,252,266,278,291 |
| Speed | DataContext |  | ContentControl.Tag, FastTextBlock.Text | L305,1810,1850,1885,1924 |
| SpeedUnit | DataContext |  | FastTextBlock.Text | L308 |
| (TemplateBinding) Width | TemplatedParent |  | Grid.Height | L329 |
| (TemplateBinding) Height | TemplatedParent |  | Grid.Width | L329 |
| TelemData | DataContext |  | Grid.DataContext | L1266 |
| IsTelemetryToggleVisible | Ancestor=Page | A_FZBooleanToVisibilityConverter | ControllerButtonControl.Visibility | L1365 |
| MenuItems | ElementName=Page |  | SpinnerControl.ItemsSource | L1386 |
| MenuIndex | ElementName=Page |  | SpinnerControl.SelectedIndex | L1386 |
| SelectedItem.Title | Ancestor=SpinnerControl |  | Setter.Setter:Text | L1396 |
| EnginePower | DataContext |  | ContentControl.Tag | L1409 |
| EngineTorque | DataContext |  | ContentControl.Tag | L1413 |
| Boost | DataContext |  | ContentControl.Tag | L1417 |
| RPM | DataContext |  | ContentControl.Tag | L1425 |
| HandBrakeMeter | DataContext |  | ContentControl.Tag | L1428 |
| Gear | DataContext |  | ContentControl.Tag | L1435 |
| ClutchMeter | DataContext |  | ContentControl.Tag | L1438 |
| SteeringAngle | DataContext | A_Converter_TelemetrySteering | RotateTransform.Angle | L1469 |
| AccelMeter | DataContext |  | ContentControl.Tag | L1485 |
| BrakeMeter | DataContext |  | ContentControl.Tag | L1488 |
| TireFrontLeft.Friction | DataContext |  | ContentControl.Tag | L1511 |
| TireRearLeft.Friction | DataContext |  | ContentControl.Tag | L1535 |
| TireFrontRight.Friction | DataContext |  | ContentControl.Tag | L1576 |
| TireRearRight.Friction | DataContext |  | ContentControl.Tag | L1598 |
| SuspensionFrontLeft.PositionString | DataContext |  | ContentControl.Tag | L1617 |
| SuspensionFrontLeft.Position | DataContext |  | ProgressBar.Value | L1633 |
| SuspensionRearLeft.PositionString | DataContext |  | ContentControl.Tag | L1651 |
| SuspensionRearLeft.Position | DataContext |  | ProgressBar.Value | L1667 |
| SuspensionFrontRight.Position | DataContext |  | ProgressBar.Value | L1699 |
| SuspensionFrontRight.PositionString | DataContext |  | ContentControl.Tag | L1710 |
| SuspensionRearRight.Position | DataContext |  | ProgressBar.Value | L1732 |
| SuspensionRearRight.PositionString | DataContext |  | ContentControl.Tag | L1743 |
| GForce | DataContext |  | ContentControl.Tag | L1769 |
| TireFrontLeft | DataContext |  | Grid.DataContext, StackPanel.DataContext | L1781,1952 |
| Temperature | DataContext |  | ContentControl.Tag | L1785,1825,1874,1913 |
| Pressure | DataContext |  | ContentControl.Tag | L1800,1840,1894,1933 |
| WearText | DataContext |  | ContentControl.Tag | L1803,1843,1897,1936 |
| Camber | DataContext |  | ContentControl.Tag | L1813,1853,1888,1927 |
| TireRearLeft | DataContext |  | Grid.DataContext, StackPanel.DataContext | L1820,2003 |
| TireFrontRight | DataContext |  | Grid.DataContext, StackPanel.DataContext | L1866,2062 |
| TireRearRight | DataContext |  | Grid.DataContext, StackPanel.DataContext | L1904,2114 |
| TemperatureRight | DataContext |  | ContentControl.Tag | L1959,2011,2076,2129 |
| TemperatureMid | DataContext |  | ContentControl.Tag | L1962,2014,2072,2125 |
| TemperatureLeft | DataContext |  | ContentControl.Tag | L1966,2018,2069,2122 |
| HeatLeft | DataContext |  | StoryboardController.SeekPct | L1981,2033,2092,2144 |
| HeatRight | DataContext |  | StoryboardController.SeekPct | L1984,2036,2095,2147 |
| HeatMid | DataContext |  | StoryboardController.SeekPct | L1987,2039,2098,2150 |
| BrakeFrontLeft.Damage | DataContext |  | FastTextBlock.Text | L2180 |
| TireFrontLeft.WearText | DataContext |  | FastTextBlock.Text | L2186 |
| SuspensionFrontLeft.Damage | DataContext |  | FastTextBlock.Text | L2192 |
| BodyLeftDmg | DataContext |  | FastTextBlock.Text | L2198 |
| SuspensionRearLeft.Damage | DataContext |  | FastTextBlock.Text | L2204 |
| TireRearLeft.WearText | DataContext |  | FastTextBlock.Text | L2210 |
| BrakeRearLeft.Damage | DataContext |  | FastTextBlock.Text | L2216 |
| ColorAeroFrontDmg | DataContext |  | FZMaterial.Tag | L2224 |
| TireFrontLeft.ColorWear | DataContext |  | FZMaterial.Tag | L2231 |
| BrakeFrontLeft.ColorDamage | DataContext |  | FZMaterial.Tag | L2238 |
| SuspensionFrontLeft.ColorDamage | DataContext |  | FZMaterial.Tag | L2245 |
| SuspensionFrontRight.ColorDamage | DataContext |  | FZMaterial.Tag | L2252 |
| BrakeFrontRight.ColorDamage | DataContext |  | FZMaterial.Tag | L2259 |
| TireFrontRight.ColorWear | DataContext |  | FZMaterial.Tag | L2266 |
| ColorBodyLeftDmg | DataContext |  | FZMaterial.Tag | L2273 |
| ColorBodyRightDmg | DataContext |  | FZMaterial.Tag | L2280 |
| ColorAeroRearDmg | DataContext |  | FZMaterial.Tag | L2287 |
| TireRearLeft.ColorWear | DataContext |  | FZMaterial.Tag | L2294 |
| BrakeRearLeft.ColorDamage | DataContext |  | FZMaterial.Tag | L2301 |
| SuspensionRearLeft.ColorDamage | DataContext |  | FZMaterial.Tag | L2308 |
| SuspensionRearRight.ColorDamage | DataContext |  | FZMaterial.Tag | L2315 |
| BrakeRearRight.ColorDamage | DataContext |  | FZMaterial.Tag | L2322 |
| TireRearRight.ColorWear | DataContext |  | FZMaterial.Tag | L2329 |
| AeroFrontDmg | DataContext |  | FastTextBlock.Text | L2338 |
| BrakeFrontRight.Damage | DataContext |  | FastTextBlock.Text | L2342 |
| TireFrontRight.WearText | DataContext |  | FastTextBlock.Text | L2346 |
| SuspensionFrontRight.Damage | DataContext |  | FastTextBlock.Text | L2350 |
| BodyRightDmg | DataContext |  | FastTextBlock.Text | L2354 |
| SuspensionRearRight.Damage | DataContext |  | FastTextBlock.Text | L2358 |
| TireRearRight.WearText | DataContext |  | FastTextBlock.Text | L2362 |
| BrakeRearRight.Damage | DataContext |  | FastTextBlock.Text | L2366 |
| AeroRearDmg | DataContext |  | FastTextBlock.Text | L2370 |
| SteeringDmg | DataContext |  | ContentControl.Tag | L2389 |
| EngineDmg | DataContext |  | ContentControl.Tag | L2394 |
| ClutchDmg | DataContext |  | ContentControl.Tag | L2399 |
| TransmissionDmg | DataContext |  | ContentControl.Tag | L2404 |
| DriveTrainDmg | DataContext |  | ContentControl.Tag | L2409 |

## Loading.xaml (loading screen)

Everything except the full-page fill (`FZMaterial Color=A_Color_Loading_Bars`, L376; the colour is #000000, L15) is Collapsed in markup and made visible by the visual state the game selects. The cycling stills (`A_CyclingLoadingBackgrounds`, `A_Style_Control_CyclingLoadingBackground`, L378-382) and the video background (`A_VideoLoadingBackgrounds` > `PART_Video` MediaElement in a UniformToFill Viewbox, L384-390) are both 692 units tall and clipped, inside LayoutRoot boxes. Full-screen (outside the box): `A_StaticLoadingBackground` L392, `A_ControllerLoadingForeground` L394 (glass capture + controller map), `A_E3ObjectiveLoadingForeground` L398. Stats (`A_Stats`, DataContext `Stats`), spinners (`A_Spinner`, `A_Spinner_ForIE`, content `LoadingReason`), `A_InstallProgress` and the season title (`A_TransitionTitle` with `TitleText`/`SubTitleText` and `TextScaler`) sit in a bottom-aligned LayoutRoot Grid (L406-427); `A_Watermark` (style from `CurrentVideoTrack` via `A_Converter_TrackToWatermarkStyle`) in a top-aligned one (L429-433).

In this repository `mods/VCCC-LoadingScreens/mediapc/UI/Scenes/Anthem/Loading.xaml` already removes the 692-unit band: its `A_CyclingLoadingBackgrounds` (L379) and `A_VideoLoadingBackgrounds` (L725) have no `Height` and no LayoutRoot wrapper, and their `MediaElement`s use `Stretch="UniformToFill"` (L381, L726).

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/Loading.xaml |
| Size | 33683 bytes, 436 lines, 265 elements |
| Root element / x:Class | Page / ForzaUI.Scenes.Anthem.Loading |
| Root attributes | Style={StaticResource A_Style_Page_Generic}; DataContext={Binding RelativeSource={RelativeSource Self}} |
| Transition preset | (none) |
| Layout-root elements | Grid PART_LayoutRoot L151  ; Decorator  L378 A_Style_FrameworkElement_LayoutRoot ; Decorator  L384 A_Style_FrameworkElement_LayoutRoot VerticalAlignment=Center; Decorator  L400 A_Style_FrameworkElement_LayoutRoot ; Grid  L406 A_Style_FrameworkElement_LayoutRoot VerticalAlignment=Bottom; Grid  L429 A_Style_FrameworkElement_LayoutRoot VerticalAlignment=Top |
| Bindings | 14 total, 11 unique path+source |
| Triggers | 4 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | PART_InitialExperience, PART_E3Showfloor, PART_ContinueNoStats, PART_Continue, PART_Install, PART_LoadingWithMessage, PART_Season, PART_SeasonVideoOnly, PART_FMVLoading |
| Visibility=Collapsed/Hidden in markup | Decorator A_CyclingLoadingBackgrounds L379 (Collapsed), Decorator A_VideoLoadingBackgrounds L385 (Collapsed), FZMaterial A_StaticLoadingBackground L392 (Collapsed), Grid A_ControllerLoadingForeground L394 (Collapsed), FZMaterial A_E3ObjectiveLoadingForeground L398 (Collapsed), Decorator A_E3ObjectivesInstruction L401 (Collapsed), Control A_Stats L408 (Collapsed), ContentControl A_Spinner L409 (Collapsed), ContentControl A_Spinner_ForIE L410 (Collapsed), Control A_InstallProgress L411 (Collapsed), Decorator A_TransitionTitle L413 (Collapsed), Decorator A_Watermark L431 (Collapsed) |
| Opacity="0" in markup | (none) |
| Style setters Visibility=Collapsed/Hidden | 1 |
| Named elements | 27 |
| Overridden by mods in this repo | VCCC-LoadingScreens |

### Visual state -> visible elements

| Visual state | Targets: property=final value(s) |
|---|---|
| PART_InitialExperience | A_Spinner_ForIE: Visibility=Visible; A_StaticLoadingBackground: Visibility=Visible, Opacity=0>1; A_ControllerLoadingForeground: Visibility=Visible, Opacity=0>1 |
| PART_E3Showfloor | A_Spinner: Margin=50,30, Visibility=Visible; A_StaticLoadingBackground: Visibility=Visible; A_ControllerLoadingForeground: Visibility=Visible>Collapsed, Opacity=1>0; A_E3ObjectiveLoadingForeground: Visibility=Collapsed>Visible, Opacity=0>1, local:ZPanel.ZOffset=A_Double_TransitionZOffset_Inwards>0; A_E3ObjectivesInstruction: Visibility=Collapsed>Visible, Opacity=0>1 |
| PART_ContinueNoStats | A_Spinner: Visibility=Visible; A_CyclingLoadingBackgrounds: Visibility=Visible |
| PART_Continue | A_Stats: Visibility=Visible; A_Spinner: Visibility=Visible; A_CyclingLoadingBackgrounds: Visibility=Visible |
| PART_Install | A_InstallProgress: Visibility=Visible; A_CyclingLoadingBackgrounds: Visibility=Visible; A_Spinner: Visibility=Visible |
| PART_LoadingWithMessage | A_InstallProgress: Visibility=Visible; A_CyclingLoadingBackgrounds: Visibility=Visible; A_Spinner: Visibility=Visible |
| PART_Season | A_Stats: Visibility=Visible; A_Spinner: Visibility=Visible; A_VideoLoadingBackgrounds: Visibility=Visible; A_TransitionTitle: Visibility=Visible; TitleText: Opacity=A_LoadingScreenText_Opacity_Shown>0, TrackingAdjust=A_LoadingScreenText_TrackingAdjust_Minimum>A_LoadingScreenText_TrackingAdjust_Maximum; SubTitleText: Opacity=A_LoadingScreenText_Opacity_Shown>0, TrackingAdjust=A_LoadingScreenText_TrackingAdjust_Minimum>A_LoadingScreenText_TrackingAdjust_Maximum; TextScaler: ScaleX=A_LoadingScreenText_Scale_Minimum>A_LoadingScreenText_Scale_Maximum |
| PART_SeasonVideoOnly | A_VideoLoadingBackgrounds: Visibility=Visible; A_TransitionTitle: Visibility=Visible; TitleText: Opacity=A_LoadingScreenText_Opacity_Shown>0, TrackingAdjust=A_LoadingScreenText_TrackingAdjust_Minimum>A_LoadingScreenText_TrackingAdjust_Maximum; SubTitleText: Opacity=A_LoadingScreenText_Opacity_Shown>0, TrackingAdjust=A_LoadingScreenText_TrackingAdjust_Minimum>A_LoadingScreenText_TrackingAdjust_Maximum; TextScaler: ScaleX=A_LoadingScreenText_Scale_Minimum>A_LoadingScreenText_Scale_Maximum |
| PART_FMVLoading | A_Stats: Visibility=Visible; A_Spinner: Visibility=Visible; A_Watermark: Visibility=Visible; A_VideoLoadingBackgrounds: Visibility=Visible |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| Visibility | Self |  | DataTrigger.Binding | L22 |
| IsInitialExperienceState | DataContext |  | Condition.Binding | L86,94 |
| IsWheel | DataContext |  | Condition.Binding | L87,95 |
| AreE3PrizesAvailable | DataContext |  | DataTrigger.Binding | L130 |
| Stats | DataContext |  | Control.DataContext | L408 |
| LoadingReason | DataContext |  | ContentControl.Content | L409,410 |
| ScaleX | Self |  | ScaleTransform.ScaleY | L416 |
| SeasonTitle | DataContext |  | FZTextBlock.Text | L420 |
| SeasonSubTitle | DataContext |  | FZTextBlock.Text | L423 |
| CurrentVideoTrack | DataContext | A_Converter_TrackToWatermarkStyle | FZMaterial.Style | L432 |

| Kind | Path / Property | Source | Value | Lines |
|---|---|---|---|---|
| DataTrigger | Visibility | Self | {x:Static Visibility.Visible} | L22 |
| MultiDataTrigger | (conditions) |  |  | L84,92 |
| DataTrigger | AreE3PrizesAvailable | DataContext | False | L130 |

## A_Splash.xaml (start screen)

Black fill `BlackBG` (L218), then `PART_Video` in a LayoutRoot Grid (L219-221), then the moving-background material (L223), then a fade-only Grid (`A_Style_FrameworkElement_SplashFadeOnlyTransition`, L225) with a LayoutRoot Grid holding: glass capture, `Welcome` (L229; gamertag greeting, bottom-right, Margin 0,0,50,74, Opacity 0, visible only when `Gamertag` is not empty), bottom-left `ContentControl` (L242, Margin 50,0,0,64) with `TitleLogo` (348 wide; Chinese variant for CHS via `A_LangStrToLogoBitmapImage`), `LoadingControl` (Opacity 0) and `HelpButton` (press A / press X pill, `#45000000` backing), `PART_List` (`CommonListBox` L303; boot options, 396 wide, Margin 50,82), `Version` text (bottom-left 12,0,0,12, Horizon_B, #99FFFFFF, "Only appears on PC Splash"), `Fader` (L323; black, Opacity 0) and an `EventFire` (L324; its `EventName` is set by the transition storyboards, L107, L133).

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/A_Splash.xaml |
| Size | 21995 bytes, 328 lines, 144 elements |
| Root element / x:Class | Page / ForzaUI.Scenes.Anthem.A_Splash |
| Root attributes | Style={StaticResource A_Style_Page_Generic}; DataContext={Binding RelativeSource={RelativeSource Self}} |
| Transition preset | A_UIPageTransitionManagerPreset_NoAudio |
| Layout-root elements | Grid PART_LayoutRoot L200  ; Grid  L219 A_Style_FrameworkElement_LayoutRoot ; Grid  L226 A_Style_FrameworkElement_LayoutRoot  |
| Bindings | 14 total, 12 unique path+source |
| Triggers | 1 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | PART_IdleState, PART_LoadingState, PART_PopupShowingState, PART_TransitionToLoadingState, PART_TransitionToLoadingWithPopupShowingState, PART_MainMenuState |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | Decorator Welcome L229, FZMaterial LoadingControl L246, FZMaterial Fader L323 |
| Style setters Visibility=Collapsed/Hidden | 0 |
| Named elements | 19 |
| Overridden by mods in this repo | VCCC-StartScreenVideo, VCCC-StartScreenVideo-NowPlaying |

| Visual state | Targets: property=final value(s) |
|---|---|
| PART_IdleState | HelpButton: Opacity=1; LoadingControl: Opacity=0; Welcome: Opacity=1 |
| PART_LoadingState | HelpButton: Opacity=0; LoadingControl: Opacity=1; Welcome: Opacity=0>1, RenderTransform.TransformGroup.Children[0].TranslateTransform.X=-20.0>0.0 |
| PART_PopupShowingState | HelpButton: Opacity=0; LoadingControl: Opacity=0; Welcome: Opacity=0; TitleLogo: Opacity=0 |
| PART_TransitionToLoadingState | HelpButton: Opacity=0; LoadingControl: Opacity=1; Welcome: Opacity=1; PART_List: Opacity=0; TitleLogo: Opacity=0; Fader: Opacity=0>1; EventFire: local:EventFire.EventName=TransitionToLoadingComplete |
| PART_TransitionToLoadingWithPopupShowingState | HelpButton: Opacity=0; LoadingControl: Opacity=0; Welcome: Opacity=0; TitleLogo: Opacity=0; Fader: Opacity=0>1; EventFire: local:EventFire.EventName=TransitionToLoadingComplete |
| PART_MainMenuState | HelpButton: Opacity=0; LoadingControl: Opacity=0; TitleLogo: Opacity=0; PART_List: Opacity=1; Welcome: Opacity=1 |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| LangStr | Source=PART_UISceneContext | A_LangStrToLogoBitmapImage | Setter.Setter:ImageSource | L171 |
| Gamertag | DataContext | A_StringVisConverter | Decorator.Visibility | L229 |
| Gamertag | DataContext |  | FZTextBlock.Text | L238 |
| ScreenReaderName | ElementName=ControllerButton |  | FZMaterial.local:MultiStringFormatter.Param0 | L252 |
| ScreenReaderName | ElementName=ControllerButton2 |  | FZMaterial.local:MultiStringFormatter.Param1 | L252 |
| TriggerScreenNarration | DataContext |  | DataTrigger.Binding | L264 |
| (local:MultiStringFormatter.Output) | Self |  | Setter.Setter:local:ScreenReader.Line | L265 |
| PressStartRightText | DataContext |  | FZTextBlock.Text | L280 |
| PressAccessibilityRightText | DataContext |  | FZTextBlock.Text | L293 |
| BootOptions | DataContext |  | CommonListBox.ItemsSource | L303 |
| SelectedIndex | DataContext |  | CommonListBox.SelectedIndex | L303 |
| Version | DataContext |  | FZTextBlock.Text | L314 |
| Version | DataContext | A_StringVisConverter | FZTextBlock.Visibility | L314 |

## A_PauseMenu.xaml (tiled pause menu)

Root `<PauseMenuTiled>` with `AttachedTileMenu.TileMenuNavigationManager` (L14). `PART_LayoutRoot` (L376): `A_Style_Control_ScreenBackground` (L383, the blurred backdrop), `TopBar` (`PlayerBarControl`, template `A_ControlTemplate_BigPlayerBar`, width bound to `scene_decorator.ActualWidth`), `BottomBar` (A, B, X, L3 hints), and `scene_decorator` (L405, LayoutRoot with Auto size, Margin 0,-42,0,0) holding the tab bar `PART_MenuGroupsSelector` (6 `H_Style_TabButton`s, Tag = notification badge) and `PART_MenuContent` with one `PART_SCOPE_<Group>` Grid per tab, all styled `H_Style_Grid_5TileMenu` and each declaring its own 5 equal (`*`) columns x 8 equal rows locally (counted in all six scopes). The style (`Resources/Anthem/Global_KitParts.xaml` L4539-4542, BasedOn `H_Style_Grid_TileMenuBase` L4335) fixes the grid at Width 1440 (`H_Width_5TileMenu`, L4525) x Height 576 (L4347), so one cell is 288 x 72 units, Margin 0,0,-4,-4, centred; `TileMenuNavigationManager.GridWidth`/`GridHeight` are bound to the grid's column/row definition counts (L4353-4357, fallbacks 4 and 8). The world-map tile (`H_Template_WorldMapTile`, L76-153) renders a live `MapCustomRenderElement` (MapId default, `ActiveMapProfile`, `ActiveMapRotation`, `ActiveMapView`) with the view from `PauseMenuTiled.ActiveMapView` (L364-375: `MapViewControllerTracking`, not rotated to heading, elevation 0, PositionInViewportY -0.1, FOV 90, Min/MaxDistance from `ActiveTrack` via `A_Converter_MapTileZoomLevel`, a page `MappingConverter` at L56-59: default 650, `XAMLTrack.ExpansionTwo` 400), plus vignette, season/weather/time-of-day icons and location text. Tab videos (`Source` attributes): `game:/Media/UI/Videos/My_Horizon_Tab_Animation.bk2` (L841), `Online_Tab_Animation.bk2` (L883), `Creative_Hub_Tab_Animation.bk2` (L1046), `Cars_Tab_Animation.bk2` (L1258).

### Tile grid (column, row, span) per tab

Tiles sharing a cell (Campaign c0 RestartEvent/CampaignProgress, c4 QuitEvent/FestivalPass; Online c3 r6 HorizonOnline/HorizonSolo) are alternatives: their `TileState` comes from `CanQuitEvent`, `CanRestartEvent`, `IsInMultiplayerOrMatchmaking` through `A_Converter_BooleanToTileState(_Inverse)` (inferred: the hidden one is collapsed by state).

| Tab scope (line) | Tile | Col | Row | ColSpan | RowSpan | Style | Command |
|---|---|---|---|---|---|---|---|
| Campaign (L470) | PART_Button_Campaign_FestivalPass | 4 | 0 | 1 | 8 | H_Style_FestivalPassTile | FestivalPassCommand |
| | PART_Button_Campaign_ExitToDesktop | 3 | 7 | 1 | 1 | H_Style_SingleLineTextTile | ExitToDesktopCommand |
| | PART_Button_Campaign_SyncAndExit | 3 | 6 | 1 | 2 | H_Style_SyncAndExitTile | SyncAndExitCommand |
| | PART_Button_Campaign_CampaignProgress | 0 | 0 | 1 | 8 | H_Style_ImageTile | CampaignProgressCommand |
| | PART_Button_Campaign_GoldenPath | 1 | 4 | 2 | 4 | H_Style_ImageTile | GoldenPathCommand |
| | PART_Button_Campaign_Settings | 3 | 4 | 1 | 4 / 3 / 2 | (element style BasedOn H_Style_MultiLineTextTile) | SettingsCommand |
| | PART_Button_Campaign_Map | 1 | 0 | 3 | 4 | H_Style_WorldMapTile_Default | MapCommand (L180) |
| | PART_Button_Campaign_QuitEvent | 4 | 0 | 1 | 8 | H_Style_ImageTile | QuitEventCommand |
| | PART_Button_Campaign_RestartEvent | 0 | 0 | 1 | 8 | H_Style_ImageTile | RestartEventCommand |
| MyHorizon (L699) | PART_Button_MyHorizon_MessageCenter (`MessagesLiveTile`, L720) | 3 | 4 | 1 | 2 | H_Style_MultiLineTextTile | MessageCenterCommand |
| | PART_Button_MyHorizon_Badges | 3 | 7 | 1 | 1 | H_Style_SingleLineTextTile | BadgesCommand |
| | PART_Button_MyHorizon_Stats | 3 | 6 | 1 | 1 | H_Style_SingleLineTextTile | StatsCommand |
| | PART_Button_MyHorizon_Tombola | 4 | 0 | 1 | 7 | H_Style_ImageTile | TombolaCommand |
| | PART_Button_MyHorizon_SuperTombola | 0 | 0 | 1 | 8 | H_Style_ImageTile | SuperTombolaCommand |
| | PART_Button_MyHorizon_EstateMenu | 1 | 4 | 2 | 4 | H_Style_ImageTile | EstateMenuCommand |
| | PART_Button_MyHorizon_DroneMode | 4 | 7 | 1 | 1 | H_Style_SingleLineTextTile | DroneModeCommand |
| | PART_Button_MyHorizon_CustomiseCharacter | 1 | 0 | 3 | 4 | H_Style_VideoTile | GoToHomeCommand |
| Online (L846) | PART_Button_Online_HorizonOpen | 1 | 0 | 3 | 4 | H_Style_VideoTile | HorizonOpenCommand |
| | PART_Button_Online_Rivals | 1 | 4 | 2 | 4 | H_Style_ImageTile | RivalsCommand |
| | PART_Button_Online_HorizonOnline | 3 | 6 | 1 | 2 | H_Style_MultiLineTextTile | HorizonOnlineCommand |
| | PART_Button_Online_HorizonSolo | 3 | 6 | 1 | 2 | H_Style_MultiLineTextTile | HorizonSoloCommand |
| | PART_Button_Online_PlayerList | 4 | 0 | 1 | 8 | H_Style_SocialTile_Default | PlayerListCommand |
| | PART_Button_Online_Convoy | 0 | 0 | 1 | 8 | H_Style_SocialTile_Default | ConvoyCommand |
| | PART_Button_Online_QuickChat | 3 | 4 | 1 | 2 | H_Style_MultiLineTextTile | QuickChatCommand |
| CreativeHub (L983) | PART_Button_CreativeHub_MyShowroom | 4 | 0 | 1 | 4 | H_Style_ImageTile | MyShowroomCommand |
| | PART_Button_CreativeHub_Photos | 4 | 7 | 1 | 1 | H_Style_SingleLineTextTile | PhotosCommand |
| | PART_Button_CreativeHub_Blueprints | 1 | 0 | 3 | 4 | H_Style_VideoTile | BlueprintsCommand |
| | PART_Button_CreativeHub_Tunings | 4 | 5 | 1 | 1 | H_Style_SingleLineTextTile | TuningsCommand |
| | PART_Button_CreativeHub_VinylGroups | 4 | 4 | 1 | 1 | H_Style_SingleLineTextTile | VinylGroupsCommand |
| | PART_Button_CreativeHub_PhotoMode | 4 | 6 | 1 | 1 | H_Style_SingleLineTextTile | PhotoModeCommand |
| | PART_Button_CreativeHub_Paints | 3 | 4 | 1 | 4 | H_Style_ImageTile | PaintsCommand |
| | PART_Button_Browse_Estates | 0 | 0 | 1 | 8 | H_Style_ImageTile | BrowseEstatesCommand |
| | PART_Button_Browse_Garage_Layouts | 1 | 4 | 2 | 4 | H_Style_ImageTile | BrowseGarageLayoutsCommand |
| Cars (L1131) | PART_Button_Cars_CarMastery | 1 | 4 | 2 | 4 | H_Style_ImageTile | CarMasteryCommand |
| | PART_Button_Cars_GoToAutoshow | 0 | 0 | 1 | 8 | H_Style_ImageTile | GoToAutoshowCommand |
| | PART_Button_Cars_TreasureCars | 3 | 4 | 1 | 1 | H_Style_SingleLineTextTile | TreasureCarsCommand |
| | PART_Button_Cars_BarnFinds | 3 | 5 | 1 | 1 | H_Style_SingleLineTextTile | BarnFindsCommand |
| | PART_Button_Cars_BarnFindBlueprint | 3 | 6 | 1 | 1 | H_Style_SingleLineTextTile | BarnFindBlueprintCommand |
| | PART_Button_Cars_TuneCar | 4 | 0 | 1 | 8 | H_Style_ImageTile | TuneCarCommand |
| | PART_Button_Cars_MyCars | 1 | 0 | 3 | 4 | H_Style_VideoTile | MyCarsCommand |
| | PART_Button_Cars_Horn | 3 | 7 | 1 | 1 | H_Style_SingleLineTextTile | HornCommand |
| Store (L1277) | PART_Button_Store_CarPacks | 4 | 4 | 1 | 1 | H_Style_MultiLineTextTile | CarPacksCommand |
| | PART_Button_Store_Upsell (`MarketplaceFeaturedLiveTile`, L1309) | 0 | 0 | 4 | 8 | A_Style_Button_FeaturedTile | GoFromFeaturedTileCommand |
| | PART_Button_Store_TreasureMap | 4 | 6 | 1 | 1 | H_Style_MultiLineTextTile | TreasureMapCommand |
| | PART_Button_Store_SeasonPass | 4 | 0 | 1 | 4 | H_Style_ImageTile | SeasonPassCommand |

Spans of 1 and row 0 in the table are XAML defaults where the attribute is absent. `PART_Button_Campaign_Settings` (L613) gets its RowSpan from its element style: 4, 3 when `IsPC` or `IsPlayFabInProcUploadingOnly` is True, 2 when both are True (L622-635). A `PART_Button_Campaign_SaveAndSync` tile (L510-533) is commented out in stock. `MessagesLiveTile` and `MarketplaceFeaturedLiveTile` are tile elements of their own type (not `FZButton`). The tile positions are plain `Grid.Column/Row/Span` attributes, so moving or resizing tiles is a markup edit (inferred); which tiles exist and their enabled state is driven by the page's commands and `TileMenuNavigationManager.LockState` (L84, L284, L293).

| Fact | Value |
|---|---|
| File | work/stock/UI/Scenes/Anthem/A_PauseMenu.xaml |
| Size | 90924 bytes, 1353 lines, 457 elements |
| Root element / x:Class | PauseMenuTiled / ForzaUI.A_PauseMenu |
| Root attributes | DataContext={Binding RelativeSource={RelativeSource Self}}; FlowDirection=LeftToRight; Style={StaticResource A_Style_Page_Generic}; x:Name=Page; AttachedTileMenu.TileMenuNavigationManager={TileMenuNavigationManager} |
| Transition preset | A_UIPageTransitionManagerPreset_PauseMenu |
| Layout-root elements | Grid PART_LayoutRoot L376  ; Decorator scene_decorator L405 A_Style_FrameworkElement_LayoutRoot Width=Auto Height=Auto HorizontalAlignment=Center VerticalAlignment=Center Margin=0,-42,0,0 |
| Bindings | 130 total, 105 unique path+source |
| Triggers | 17 (DataTrigger/Trigger/Multi*), 0 EventTrigger |
| Visual states | (none) |
| Visibility=Collapsed/Hidden in markup | (none) |
| Opacity="0" in markup | (none) |
| Style setters Visibility=Collapsed/Hidden | 1 |
| Named elements | 68 |
| Overridden by mods in this repo | DarkMode family (13) |

| Path | Source | Converter | Target(s) | Lines |
|---|---|---|---|---|
| (local:TileMenuNavigationManager.LockState) | Ancestor=Button |  | DataTrigger.Binding | L84 |
| ActiveMapProfile | Ancestor=Page |  | MapCustomRenderElement.MapProfile | L91 |
| ActiveMapRotation | Ancestor=Page |  | MapCustomRenderElement.Roll | L91 |
| ActiveMapView | Ancestor=Page |  | MapCustomRenderElement.MapView | L91 |
| VisualSeason | Ancestor=Page | A_Converter_Season_To_FooterIcon | FZMaterial.ImageSource | L109 |
| CurrentWeather | Ancestor=Page | A_Converter_UIWeatherType_To_Icon | FZMaterial.ImageSource | L111 |
| CurrentTimeOfDay | Ancestor=Page | A_Converter_TimeOfDay_To_String | FZTextBlock.Text | L116 |
| WorldMapTileMascotImagePath | Ancestor=Page |  | FZMaterial.ImageSource | L131 |
| WorldMapTileDescription | Ancestor=Page |  | FZTextBlock.Text, TileMenuDataItem.Description | L132,659 |
| IsKeyboardFocusWithin | Ancestor=FZButton |  | DataTrigger.Binding | L146 |
| Tag | Self |  | DataTrigger.Binding | L169 |
| MapCommand | Ancestor=Page |  | Setter.Setter:Command | L180 |
| Tag | Ancestor=FZButton |  | Condition.Binding, DataTrigger.Binding | L189,197,213,216,221,228,243,246 |
| ConvoyLeaderUserProfile | Ancestor=Page | H_TrueIfNotNull | Condition.Binding | L190 |
| OnlineFriendUserProfile | Ancestor=Page | H_TrueIfNotNull | Condition.Binding | L198 |
| ConvoyLeaderUserProfile | Ancestor=Page | A_GamerPicConverter | Setter.Setter:ImageSource | L214 |
| OnlineFriendUserProfile | Ancestor=Page | A_GamerPicConverter | Setter.Setter:ImageSource | L217 |
| ConvoyLeaderUserProfile | Ancestor=Page |  | Condition.Binding | L222 |
| OnlineFriendUserProfile | Ancestor=Page |  | Condition.Binding | L229 |
| ConvoyLeaderUserProfile.FormattedGamertag | Ancestor=Page |  | Setter.Setter:Text | L244 |
| OnlineFriendUserProfile.FormattedGamertag | Ancestor=Page |  | Setter.Setter:Text | L247 |
| (local:TileMenuNavigationManager.LockState) | Ancestor=Button | A_Converter_CollapsedIfLocked | DockPanel.Visibility, Grid.Visibility | L284,293 |
| FestivalPlaylistTimer | Ancestor=Page |  | FZTextBlock.Text | L287 |
| SyncAndExitShowWarning | Ancestor=Page |  | DataTrigger.Binding | L318 |
| Downloaded | Self | A_FZBooleanToVisibilityConverter | Setter.Setter:Visibility | L320 |
| IsPC | Source=PART_UISceneContext |  | Condition.Binding, DataTrigger.Binding | L352,549,624,632 |
| IsPlayFabInProcUploadingOnly | Source=PART_UISceneContext |  | Condition.Binding, DataTrigger.Binding | L353,550,627,633 |
| ActiveTrack | DataContext | A_Converter_MapTileZoomLevel | MapViewControllerTracking.MaxDistance, MapViewControllerTracking.MinDistance | L365 |
| ActualWidth | ElementName=scene_decorator |  | PlayerBarControl.Width | L387 |
| (AttachedTileMenu.TileMenuNavigationManager).SelectedMenu | Ancestor=Page |  | FZTabButtonsSelector.SelectedItem | L422 |
| NotificationBadgeCampaign | DataContext |  | FZButton.Tag | L428 |
| NotificationBadgeCars | DataContext |  | FZButton.Tag | L433 |
| NotificationBadgeMyHorizon | DataContext |  | FZButton.Tag | L438 |
| NotificationBadgeOnline | DataContext |  | FZButton.Tag | L443 |
| NotificationBadgeCreativeHub | DataContext |  | FZButton.Tag | L448 |
| NotificationBadgeStore | DataContext |  | FZButton.Tag | L453 |
| NotificationBadgeFestivalPass | Ancestor=Page |  | FZButton.BindingProxy.A | L491 |
| FestivalPassCommand | Ancestor=Page |  | FZButton.Command | L491 |
| CanQuitEvent | Ancestor=Page | A_Converter_BooleanToTileState_Inverse | FZButton.TileMenuNavigationManager.TileState | L491 |
| FestivalPlaylistTileTitle | Ancestor=Page |  | TileMenuDataItem.Heading | L503 |
| FestivalPlaylistTileDescription | Ancestor=Page |  | TileMenuDataItem.Description | L503 |
| ExitToDesktopCommand | Ancestor=Page |  | FZButton.Command | L535 |
| SyncAndExitCommand | Ancestor=Page |  | FZButton.Command | L563 |
| SyncAndExitTitle | Ancestor=Page |  | TileMenuDataItem.Heading | L572 |
| SyncAndExitDescription | Ancestor=Page |  | TileMenuDataItem.Description | L572 |
| NotificationBadgeCampaignProgress | Ancestor=Page |  | FZButton.BindingProxy.A | L578 |
| CampaignProgressCommand | Ancestor=Page |  | FZButton.Command | L578 |
| CanRestartEvent | Ancestor=Page | A_Converter_BooleanToTileState_Inverse | FZButton.TileMenuNavigationManager.TileState | L578 |
| GoldenPathCommand | Ancestor=Page |  | FZButton.Command | L597 |
| (Grid.ColumnSpan) | Ancestor=FZButton | A_Converter_ColumnSpan_To_GoldenPath_Icon | TileMenuDataItem.Icon | L606 |
| SettingsCommand | Ancestor=Page |  | FZButton.Command | L613 |
| NotificationBadgeMap | Ancestor=Page |  | FZButton.BindingProxy.A | L647 |
| QuitEventCommand | Ancestor=Page |  | FZButton.Command | L664 |
| CanQuitEvent | Ancestor=Page | A_Converter_BooleanToTileState | FZButton.TileMenuNavigationManager.TileState | L664 |
| CurrentEventState | Ancestor=Page | H_PauseMenuEventState_ToQuitEventHeading | TileMenuDataItem.Heading | L674 |
| CurrentEventState | Ancestor=Page | H_PauseMenuEventState_ToQuitEventDescription | TileMenuDataItem.Description | L674 |
| RestartEventCommand | Ancestor=Page |  | FZButton.Command | L681 |
| CanRestartEvent | Ancestor=Page | A_Converter_BooleanToTileState | FZButton.TileMenuNavigationManager.TileState | L681 |
| NotificationBadgeMessageCenter | Ancestor=Page |  | MessagesLiveTile.BindingProxy.A | L720 |
| MessageCenterCommand | Ancestor=Page |  | MessagesLiveTile.Command | L720 |
| BadgesCommand | Ancestor=Page |  | FZButton.Command | L736 |
| NotificationBadgeBadges | Ancestor=Page |  | FZButton.BindingProxy.A | L736 |
| StatsCommand | Ancestor=Page |  | FZButton.Command | L752 |
| NotificationBadgeTombola | Ancestor=Page |  | FZButton.BindingProxy.A | L767 |
| TombolaCommand | Ancestor=Page |  | FZButton.Command | L767 |
| TombolaTileDescription | Ancestor=Page |  | TileMenuDataItem.Description | L777 |
| NotificationBadgeSuperTombola | Ancestor=Page |  | FZButton.BindingProxy.A | L783 |
| SuperTombolaCommand | Ancestor=Page |  | FZButton.Command | L783 |
| SuperTombolaTileDescription | Ancestor=Page |  | TileMenuDataItem.Description | L792 |
| EstateMenuCommand | Ancestor=Page |  | FZButton.Command | L798 |
| DroneModeCommand | Ancestor=Page |  | FZButton.Command | L813 |
| GoToHomeCommand | Ancestor=Page |  | FZButton.Command | L826 |
| HorizonOpenCommand | Ancestor=Page |  | FZButton.Command | L867 |
| NotificationBadgeRivals | Ancestor=Page |  | FZButton.BindingProxy.A | L887 |
| RivalsCommand | Ancestor=Page |  | FZButton.Command | L887 |
| IsInMultiplayerOrMatchmaking | Ancestor=Page | A_Converter_BooleanToTileState_Inverse | FZButton.TileMenuNavigationManager.TileState | L905 |
| HorizonOnlineCommand | Ancestor=Page |  | FZButton.Command | L905 |
| IsInMultiplayerOrMatchmaking | Ancestor=Page | A_Converter_BooleanToTileState | FZButton.TileMenuNavigationManager.TileState | L920 |
| HorizonSoloCommand | Ancestor=Page |  | FZButton.Command | L920 |
| PlayerListCommand | Ancestor=Page |  | FZButton.Command | L935 |
| PlayerListTileDescription | Ancestor=Page |  | TileMenuDataItem.Description | L945 |
| ConvoyCommand | Ancestor=Page |  | FZButton.Command | L951 |
| ConvoyTileDescription | Ancestor=Page |  | TileMenuDataItem.Description | L961 |
| QuickChatCommand | Ancestor=Page |  | FZButton.Command | L968 |
| MyShowroomCommand | Ancestor=Page |  | FZButton.Command | L1004 |
| PhotosCommand | Ancestor=Page |  | FZButton.Command | L1018 |
| BlueprintsCommand | Ancestor=Page |  | FZButton.Command | L1030 |
| TuningsCommand | Ancestor=Page |  | FZButton.Command | L1049 |
| VinylGroupsCommand | Ancestor=Page |  | FZButton.Command | L1061 |
| PhotoModeCommand | Ancestor=Page |  | FZButton.Command | L1073 |
| PaintsCommand | Ancestor=Page |  | FZButton.Command | L1084 |
| BrowseEstatesCommand | Ancestor=Page |  | FZButton.Command | L1098 |
| BrowseGarageLayoutsCommand | Ancestor=Page |  | FZButton.Command | L1114 |
| NotificationBadgeCarMastery | Ancestor=Page |  | FZButton.BindingProxy.A | L1151 |
| CarMasteryCommand | Ancestor=Page |  | FZButton.Command | L1151 |
| CarMasteryTileDescription | Ancestor=Page |  | TileMenuDataItem.Description | L1161 |
| NotificationBadgeBuyCar | Ancestor=Page |  | FZButton.BindingProxy.A | L1167 |
| GoToAutoshowCommand | Ancestor=Page |  | FZButton.Command | L1167 |
| NotificationBadgeTreasureCars | Ancestor=Page |  | FZButton.BindingProxy.A | L1183 |
| TreasureCarsCommand | Ancestor=Page |  | FZButton.Command | L1183 |
| NotificationBadgeBarnFinds | Ancestor=Page |  | FZButton.BindingProxy.A | L1197 |
| BarnFindsCommand | Ancestor=Page |  | FZButton.Command | L1197 |
| BarnFindBlueprintCommand | Ancestor=Page |  | FZButton.Command | L1211 |
| TuneCarCommand | Ancestor=Page |  | FZButton.Command | L1225 |
| MyCarsCommand | Ancestor=Page |  | FZButton.Command | L1242 |
| MyCarsTileDescription | Ancestor=Page |  | VideoTileMenuDataItem.Description | L1254 |
| HornCommand | Ancestor=Page |  | FZButton.Command | L1261 |
| NotificationBadgeCarHorns | Ancestor=Page |  | FZButton.BindingProxy.A | L1261 |
| NotificationBadgeStoreCarPacks | Ancestor=Page |  | FZButton.BindingProxy.A | L1297 |
| CarPacksCommand | Ancestor=Page |  | FZButton.Command | L1297 |
| GoFromFeaturedTileCommand | Ancestor=Page |  | MarketplaceFeaturedLiveTile.Command | L1309 |
| TreasureMapCommand | Ancestor=Page |  | FZButton.Command | L1323 |
| SeasonPassCommand | Ancestor=Page |  | FZButton.Command | L1334 |

| Kind | Path / Property | Source | Value | Lines |
|---|---|---|---|---|
| DataTrigger | (local:TileMenuNavigationManager.LockState) | Ancestor=Button | {x:Static local:LockState.Locked} | L84 |
| DataTrigger | IsKeyboardFocusWithin | Ancestor=FZButton | True | L146 |
| DataTrigger | Tag | Self | True | L169 |
| MultiDataTrigger | (conditions) |  |  | L187,195,219,226,350,547,630 |
| DataTrigger | Tag | Ancestor=FZButton | Convoy | L213,243 |
| DataTrigger | Tag | Ancestor=FZButton | PlayerList | L216,246 |
| DataTrigger | SyncAndExitShowWarning | Ancestor=Page | True | L318 |
| DataTrigger | IsPC | Source=PART_UISceneContext | True | L624 |
| DataTrigger | IsPlayFabInProcUploadingOnly | Source=PART_UISceneContext | True | L627 |

## Other HUD-like and overlay scenes

Alternate HUD hosts reuse the same controls with their own wrappers. Copter/Car-meets/Route/Bucket-list HUDs wrap `HUDAnnaControl` in a bottom-left Decorator (Margin 0,0,0,83, or 0,0,0,60 for route/prop HUDs) and `HUDRadioControl` in one at 0,0,0,49 (car meets: Radio Margin 0,0,0,320).

| Scene | Root | Page size | Transition | Layout roots | Safe frame | HUD statuses hosted | Visual states | Bindings | First data paths |
|---|---|---|---|---|---|---|---|---|---|
| A_CarMeetsHud | Page | - | Hud | PART_LayoutRoot (no style); LayoutRoot | SafeFrameMargin | Anna, WaitSpinner, MiniLeaderboard, MinorNotification, Radio, NetworkStatus, ActivateBlocker | - | 37 | Owner, Owner.FormattedClubTag, Owner.FormattedGamertag, IsControllerNavigateActive, IsKeyboardNavigateActive, IsCurrentCarElectric, IsPlayerCar, CarMeetsState, PhotoModeCommand, CinematicCameraCommand ... |
| A_CopterHud | Page | - | Hud | PART_LayoutRoot (no style); LayoutRoot (Auto/Stretch) | SafeFrameMargin | Anna, Radio, WaitSpinner, MiniLeaderboard, MinorNotification, Announcement, MajorNotification, NetworkStatus, RewardReveals, ActivateBlocker | - | 2 | SafeFrameMargin |
| A_PropPlacementHud | Page | - | Hud | PART_LayoutRoot (no style); LayoutRoot (Auto/Stretch); LayoutRoot | SafeFrameMargin | MajorNotification, WarningToast, MiniLeaderboard, CreationInfo, Anna, NetworkStatus, PressButton | - | 169 | PropsPlacedRatio, HasChild, IsLocked, ChildCount, Image, CurrentAvailableCredits, Cost, State, HasVariants, IsSmashable ... |
| A_RouteBlueprintHud | Page | - | Hud | PART_LayoutRoot (no style); LayoutRoot (Auto/Stretch) | SafeFrameMargin | Anna, Speedometer, Radio, WaitSpinner, WarningToast, MiniLeaderboard, NetworkStatus, PressButton | - | 17 | IsArena, CanPlaceCheckpoint, CanRewind, CanOpenBuilder, CanExitFreeDrive, CanOpenRouteOptions, CanOpenFreeDriveOptions, SafeFrameMargin, IsRecordingRoute, IsFreeDriving ... |
| A_RouteBlueprintCheckpointEditor | Page | - | NoAudio | PART_LayoutRoot (no style); LayoutRoot | SafeFrameMargin | Anna, WarningToast, PressButton | - | 22 | IsControllerActiveInput, IsCurrentCheckpointEditable, SafeFrameMargin, IsEditingCheckpoints, IsCurrentCheckpointStartline, CurrentCheckpointIndex, CheckpointCount, AllowNextPrevCheckpoint |
| A_BucketListChallengeCreationHud | Page | - | Hud | PART_LayoutRoot (no style); LayoutRoot | SafeFrameMargin | Anna, Speedometer, Radio, InfoFeed, WaitSpinner, Skill, SkillToken, SkillSong, WrongWay, MajorNotification, NetworkStatus, Challenge, MinorNotification, RivalsEverywhere, PressButton | - | 7 | CanRewind, TestPropMode, SafeFrameMargin |
| A_ReplayHud | Page | - | NoAudio | DefaultTransition_0; LayoutRoot | - | - | PART_IdleState, PART_ActiveState | 11 | FastForwardCommand, RewindCommand, StopFastForwardOrRewindCommand |
| A_Rewind | Page | - | - | PART_LayoutRoot (no style); LayoutRoot | - | - | - | 17 | IsControllerActiveInput, CanRewindFurther, EnableReplayButton, IsRewinding, ShouldShowSpinner, RewindCommand, AcceptButton, RewindButton, CancelButton, ViewReplayButton ... |
| A_PhotoMode | Page | - | NoAudio_Instant | PART_LayoutRoot (no style); LayoutRoot; LayoutRoot | - | - | PART_InvisibleMode, PART_PictureMode, PART_EffectsMode, PART_FullScreenMode, PART_PreSaveMode, PropPrefabPreSaveMode, PA | 109 | Collection, Value, IsControllerActiveInput, ActualHeight, ScreenWidth_4by3, ScreenHeight_21by9, ScreenWidth_PropPrefab, ScreenHeight_PropPrefab, IsCustomFlyerMode, ScreenWidth_CustomFlyer ... |
| A_Map | MapScene | - | Map | PART_LayoutRoot (no style); LayoutRoot; LayoutRoot | - | - | PART_RegionsPanel_Disabled, PART_RegionsPanel_Hidden, PART_RegionsPanel_Shown | 130 | PinPosX, PinPosY, CanShowPin, SceneEnum, EliminatorPhase, CanHandleInput, ActiveTrack, ShouldDisplayViewChallengeButton, NumEventsSelected, MapMinDistance ... |
| A_InGameAnnouncement | Page | - | - | LayoutRoot | - | - | - | 31 | TopLine, BottomLine, ExtremeBottomLine, AnnouncementAudio, PrimaryDescription, SecondaryDescription, TertiaryDescription, PrimaryCommand, SecondaryCommand, TertiaryCommand ... |
| A_EliminatorAnnouncement | Page | - | - | LayoutRoot | - | - | - | 24 | AnnouncementContext, PrimaryDescription, SecondaryDescription, TertiaryDescription, PrimaryCommand, SecondaryCommand, TertiaryCommand, TopLine, BottomLine, ExtremeBottomLine |
| A_HideSeekAnnouncement | Page | - | - | LayoutRoot | - | - | - | 26 | ExtremeBottomLine, AnnouncementContext, AnnouncementAudio, PrimaryDescription, SecondaryDescription, TertiaryDescription, PrimaryCommand, SecondaryCommand, TertiaryCommand, TopLine ... |
| A_LabyrinthAnnouncement | Page | - | - | LayoutRoot | - | - | - | 15 | AnnouncementAudio, PrimaryDescription, SecondaryDescription, TertiaryDescription, PrimaryCommand, SecondaryCommand, TertiaryCommand, TopLine, BottomLine, ExtremeBottomLine |
| A_ScreenShadow | Page | - | - | - | - | - | - | 0 |  |
| A_ChatLog | Page | - | - | PART_LayoutRoot (no style) (Auto/Stretch) | - | - | PART_Hidden, PART_Shown | 2 | ChatMessages |
| A_Billboard | Page | Width={Binding TargetWidth} Height={Binding TargetHeight} | - | - | - | - | - | 4 | TargetWidth, TargetHeight, AspectCorrection |
| A_InWorldLeaderboardScene | InWorldLeaderboardScene | - | - | - | - | - | - | 70 | PlayerEntry.ClassID, CarThumbnail, PlayerEntry.CarName, PlayerEntry.UserProfile.FormattedGamertag, PlayerEntry.Score, TopPercentText, PlayerEntry.Position, ClassID, UserProfile.FormattedGamertag, IsLocalPlayer ... |
| A_HallOfFameBanner | HallOfFameBannerScene | Width=200 Height=540 | - | - | - | - | - | 6 | UserProfile, XP, UserProfile.FormattedGamertag |
| A_PlayerSpotlightPanel | Page | - | - | - | - | - | - | 14 | TeamID, UserProfile, TeamTitle, UserProfile.FormattedGamertag |
| A_CarSelectCarInfoLabel | Page | - | - | PART_FrameworkElement_LayoutRoot (no style) | - | - | PART_Hidden, PART_Focused, PART_Unfocused | 12 | MfrId, MfrLogo, NameLine1, NameLine2, ModelId |
| A_PreRace_Gantry | Page | Width=1920 Height=540 | - | - | - | - | - | 1 |  |
| A_MotionGraphics | Page | - | - | PART_LayoutRoot (no style); LayoutRoot | - | - | - | 1 |  |
| A_StartingGrid | Page | - | Menu | PART_LayoutRoot (no style) | - | - | - | 50 | HasCustomRules, Instruction1, Instruction2, Instruction3, TeamDisplayMode, IsRaceEvent, TeamColor, IsInfected, IsKing, IsTeam ... |
| A_PostRaceFinishLine | Page | - | - | PART_LayoutRoot (no style); LayoutRoot | - | - | - | 23 | UserTime, EventName, EventState, FinishState, FinishPosition, FinishPositionPostfix |
| A_PostRacePodiumFinish | PostRacePodiumFinish | - | - | LayoutRoot | - | - | - | 3 | FinishPosText, UserProfile |
| A_PostRaceTeamFinish | PostRaceTeamFinish | - | - | LayoutRoot | - | - | - | 5 | WinningTeamID, WinningTeamString, WinningTeamProfiles |
| A_PostRaceDNF | Page | - | - | LayoutRoot | - | - | - | 1 |  |
| A_PreraceCutsceneTrackName | Page | - | - | - | - | - | - | 7 | Panel1Title, Panel1Content1, Panel1Content2 |
| A_PreraceCutsceneTrackName2Panel | Page | - | - | - | - | - | - | 15 | Panel1Title, Panel1Content1, Panel1Content2, Panel2Title, Panel2Content1, Panel2Content2 |
| A_PreraceCutscene_TrackName | Page | - | - | PART_LayoutRoot (no style) | - | - | - | 9 | BucketName, EventTitle, EventProgress, EventType |
| A_PreraceCutscene_ReadyupLeft | Page | - | - | PART_LayoutRoot (no style) | - | - | - | 0 |  |
| A_PreraceCutscene_ReadyupRight | Page | - | - | PART_LayoutRoot (no style) | - | - | - | 0 |  |
| A_PreRaceCutsceneBucketListInfo | Page | - | - | PART_LayoutRoot (no style) | - | - | - | 4 | InstructionLine1, InstructionLine2 |
| A_PreRaceCutsceneChampionshipInfo | Page | - | - | PART_LayoutRoot (no style) | - | - | - | 3 | Author, Title |
| A_ViewGarage | Page | - | - | PART_LayoutRoot (no style) | - | Radio | - | 3 | CycleRadioCommand, GarageOptionCommand |
| A_ViewCar | Page | - | - | PART_LayoutRoot (no style) | - | - | - | 1 |  |
| A_InWorldCarSelect | Page | - | NoAudio | PART_LayoutRoot (no style) | - | - | - | 8 | PlayerName, SelectTimeoutMessage, TimeRemainingString, ShowTimeoutMessage, IsControllerActiveInput, CarItems |
| A_InWorldCarSelectConfirm | Page | - | - | PART_LayoutRoot (no style) | - | - | - | 0 |  |
| A_ConfirmCarE3 | Page | - | Hud | LayoutRoot (Auto/Stretch) | SafeFrameMargin | - | - | 3 | SafeFrameMargin, NotificationData |
| A_PauseMenuEmptyScene | Page | - | - | - | - | - | - | 0 |  |
| A_PauseMenuInitialDrive | PauseMenuTiled | - | TiledSubMenu | LayoutRoot; PART_LayoutRoot (no style); LayoutRoot | - | - | - | 13 | IsWheel, SettingsCommand, RestartEventCommand, CanRestartEvent, QuitEventCommand, CanQuitEvent, CurrentEventState, ExitToDesktopCommand |
| A_CinematicUIPanelPlaceholder | Page | - | - | - | - | - | - | 1 |  |
| A_CinematicUIVideoPanel | Page | - | - | PART_LayoutRoot (no style) | - | - | - | 1 |  |
| A_InitialDriveSeasonTransition | Page | - | - | PART_LayoutRoot (no style); LayoutRoot | - | - | PART_PostVideoLoading, PART_Hidden, PART_Volcano, PART_Desert, PART_Jungle, PART_Coast | 0 |  |
| A_InitialDriveSeasonTransitionFMV | Page | - | - | LayoutRoot | - | - | PART_PostVideoLoading, PART_Hidden, PART_Volcano, PART_Desert, PART_Jungle, PART_Coast | 2 | IsSkippable |
| A_VideoPlayer | Page | - | - | LayoutRoot | - | - | PART_PostVideoLoading, PART_Hidden | 2 | IsSkippable |
| A_WelcomeToHorizon | Page | - | - | PART_LayoutRoot (no style); LayoutRoot | - | - | - | 0 |  |
| A_WelcomeToOnline | Page | - | NoAudio_Instant | LayoutRoot | - | - | - | 2 | OnlineTypeString |
| A_MimicSceneBackground | Page | - | - | - | - | - | - | 1 |  |
| A_LiveryBackground | Page | - | - | PART_LayoutRoot (no style) | - | - | - | 11 | BackgroundScaleY, BackgroundScaleX, UseDarkBackground, ActualWidth, ActualHeight, ShowGrid |

Notes:
- `A_ScreenShadow.xaml` is a single full-page `FZMaterial` with `FZMaterialPresetScreenShadow` (BlurAmount Medium, Intensity 2.0, L12-15); `x:Class` is `ForzaUI.Scenes.Anthem.A_EmptyScene`.
- `A_ChatLog.xaml` L56: right-centre box 350x225, Margin 10, `InnerBorder` Opacity 0, one `ChatTextBlock` (style `A_Style_ChatTextBlock_HorizonA`).
- `A_PhotoMode.xaml` draws composition guides full screen (no LayoutRoot box) and exposes screen-size helpers `ScreenWidth_4by3` (L519), `ScreenHeight_21by9` (L524), `ScreenWidth/Height_PropPrefab` (L530, L535), `ScreenWidth/Height(Offset)_CustomFlyer` (L547-552). Guide states: `GuidelineState_Off`, `GuidelineState_1by1`, ... (L451+); page state `PART_InvisibleMode` hides `CameraEffects`, `Grid_CameraTelemetry`, `BottomBar` (L342-350).
- `A_Map.xaml` (root `MapScene`): `PART_ViewController` (`MapViewControllerInteractive`, style from `DisplayTrack`), `PART_LayoutRoot` Canvas with `PART_MapCustomRenderElement` (L676) sized to the page, glass capture, `TopBar` (`A_Style_PlayerBarControl_Map`), info prompt, event counter and `EliminatorTimer` in a LayoutRoot Grid (L696-750).

## Binding cross-index (core scenes)

308 distinct path+source pairs across A_Hud, the 8 AR scenes, A_NotificationLayer, A_Telemetry, Loading, A_Splash and A_PauseMenu. TemplateBindings and source-object-only bindings are left out.

| Path | Source | Scenes and lines |
|---|---|---|
| (AttachedTileMenu.TileMenuNavigationManager).SelectedMenu | Ancestor=Page | A_PauseMenu L422 |
| (Grid.ColumnSpan) | Ancestor=FZButton | A_PauseMenu L606 |
| (local:BlendValue.Blend) | ElementName=SubtitleSpaceMakerCompass | A_Hud L191 |
| (local:BlendValue.Output) | ElementName=text_element | A_NotificationLayer L642 |
| (local:MultiStringFormatter.Output) | Self | AR_RaceEncounterActivation L107; A_NotificationLayer L603; A_Splash L265 |
| (local:TileMenuNavigationManager.LockState) | Ancestor=Button | A_PauseMenu L84,284,293 |
| A | Source=A_GlobalStorageValue_NotificationPopupHeight | A_NotificationLayer L794 |
| A | Source=A_GlobalStorageValue_SubtitlesHeight | A_NotificationLayer L562 |
| AccelMeter | DataContext | A_Telemetry L1485 |
| ActivateCommand | DataContext | AR_RaceEncounterActivation L107 |
| ActiveMapProfile | Ancestor=Page | A_PauseMenu L91 |
| ActiveMapRotation | Ancestor=Page | A_PauseMenu L91 |
| ActiveMapView | Ancestor=Page | A_PauseMenu L91 |
| ActiveTrack | DataContext | A_PauseMenu L365 |
| ActualHeight | ElementName=Captions | A_NotificationLayer L921 |
| ActualHeight | ElementName=TrimSize | AR_OpponentLabel L367 |
| ActualHeight | Self | A_NotificationLayer L573,630,798 |
| ActualWidth | ElementName=Captions | A_NotificationLayer L921 |
| ActualWidth | ElementName=LeftBoxes | AR_OpponentLabel L479 |
| ActualWidth | ElementName=RightBox | AR_OpponentLabel L532 |
| ActualWidth | ElementName=TextBox | AR_OpponentLabel L356 |
| ActualWidth | ElementName=TopValue2TextContainer | AR_Activation L421 |
| ActualWidth | ElementName=TopValueContainer | AR_Activation L431 |
| ActualWidth | ElementName=TopValueUndiscovered2TextContainer | AR_Activation L425 |
| ActualWidth | ElementName=TrimSize | AR_OpponentLabel L367 |
| ActualWidth | ElementName=scene_decorator | A_PauseMenu L387 |
| AeroFrontDmg | DataContext | A_Telemetry L2338 |
| AeroRearDmg | DataContext | A_Telemetry L2370 |
| ARDistance | DataContext | AR_Checkpoint L61; AR_FlagRush L107 |
| AreE3PrizesAvailable | DataContext | Loading L130 |
| AreRaceBordersActive | Source=PART_UISceneContext | A_Hud L17 |
| ARHeaderText | DataContext | AR_Activation L485,493 |
| ARNameLine1Text | DataContext | AR_Activation L55,404,436 |
| ARNameLine2Text | DataContext | AR_Activation L454 |
| AugmentedRealityData | DataContext | AR_Activation L354,433; AR_HideSeekPickupActivation L240,278; AR_LootActivation L230,269,284 |
| AugmentedRealityData.CarInfo.CarDisplayName | DataContext | AR_LootActivation L263 |
| AugmentedRealityData.Distance | DataContext | AR_HideSeekPickupActivation L284; AR_LootActivation L275 |
| AugmentedRealityData.IsDiscovered | DataContext | AR_Activation L280,399,424,438,448,+2 |
| AugmentedRealityData.IsLocalPlayerHider | DataContext | AR_HideSeekPickupActivation L293 |
| AugmentedRealityData.ObjectType | DataContext | AR_Activation L340,354; AR_HideSeekPickupActivation L226; AR_LootActivation L216 |
| AugmentedRealityData.PickupType | DataContext | AR_HideSeekPickupActivation L273 |
| AugmentedRealityData.UndiscoveredLine1Text | DataContext | AR_Activation L439,466 |
| AugmentedRealityData.UndiscoveredLine2Text | DataContext | AR_Activation L478 |
| AutoScaleValue | Source=PART_UIResolutionScaler | A_NotificationLayer L762,787,820 |
| BadgesCommand | Ancestor=Page | A_PauseMenu L736 |
| BarnFindBlueprintCommand | Ancestor=Page | A_PauseMenu L1211 |
| BarnFindsCommand | Ancestor=Page | A_PauseMenu L1197 |
| BillboardImage | DataContext | AR_Billboard L77 |
| Blocking | Ancestor=local:DialogueControl | A_NotificationLayer L654 |
| BlueprintsCommand | Ancestor=Page | A_PauseMenu L1030 |
| BodyLeftDmg | DataContext | A_Telemetry L2198 |
| BodyRightDmg | DataContext | A_Telemetry L2354 |
| Boost | DataContext | A_Telemetry L1417 |
| BootOptions | DataContext | A_Splash L303 |
| BrakeFrontLeft.ColorDamage | DataContext | A_Telemetry L2238 |
| BrakeFrontLeft.Damage | DataContext | A_Telemetry L2180 |
| BrakeFrontRight.ColorDamage | DataContext | A_Telemetry L2259 |
| BrakeFrontRight.Damage | DataContext | A_Telemetry L2342 |
| BrakeMeter | DataContext | A_Telemetry L1488 |
| BrakeRearLeft.ColorDamage | DataContext | A_Telemetry L2301 |
| BrakeRearLeft.Damage | DataContext | A_Telemetry L2216 |
| BrakeRearRight.ColorDamage | DataContext | A_Telemetry L2322 |
| BrakeRearRight.Damage | DataContext | A_Telemetry L2366 |
| BrowseEstatesCommand | Ancestor=Page | A_PauseMenu L1098 |
| BrowseGarageLayoutsCommand | Ancestor=Page | A_PauseMenu L1114 |
| BuildInfo | DataContext | A_NotificationLayer L806 |
| Camber | DataContext | A_Telemetry L1813,1853,1888,1927 |
| CampaignProgressCommand | Ancestor=Page | A_PauseMenu L578 |
| CanQuitEvent | Ancestor=Page | A_PauseMenu L491,664 |
| CanRestartEvent | Ancestor=Page | A_PauseMenu L578,681 |
| CarInfo.CarGrade | DataContext | AR_LootActivation L162,284 |
| CarLabelSessionMode | DataContext | AR_OpponentLabel L290,320 |
| CarMasteryCommand | Ancestor=Page | A_PauseMenu L1151 |
| CarMasteryTileDescription | Ancestor=Page | A_PauseMenu L1161 |
| CarPacksCommand | Ancestor=Page | A_PauseMenu L1297 |
| CharacterDisplayName | Ancestor=local:DialogueControl | A_NotificationLayer L603,676 |
| CharacterId | Ancestor=local:DialogueControl | A_NotificationLayer L392,603,676 |
| ChatText | DataContext | AR_OpponentLabel L456 |
| CheckPointTypes | DataContext | AR_Checkpoint L208,240 |
| ClutchDmg | DataContext | A_Telemetry L2399 |
| ClutchMeter | DataContext | A_Telemetry L1438 |
| ColorAeroFrontDmg | DataContext | A_Telemetry L2224 |
| ColorAeroRearDmg | DataContext | A_Telemetry L2287 |
| ColorBodyLeftDmg | DataContext | A_Telemetry L2273 |
| ColorBodyRightDmg | DataContext | A_Telemetry L2280 |
| ColorIndex | DataContext | AR_FlagRush L36,248 |
| ConvoyCommand | Ancestor=Page | A_PauseMenu L951 |
| ConvoyLeaderUserProfile | Ancestor=Page | A_PauseMenu L190,214,222 |
| ConvoyLeaderUserProfile.FormattedGamertag | Ancestor=Page | A_PauseMenu L244 |
| ConvoyTileDescription | Ancestor=Page | A_PauseMenu L961 |
| CurrentEventState | Ancestor=Page | A_PauseMenu L674 |
| CurrentTimeOfDay | Ancestor=Page | A_PauseMenu L116 |
| CurrentVideoTrack | DataContext | Loading L432 |
| CurrentWeather | Ancestor=Page | A_PauseMenu L111 |
| DialoguePosition | DataContext | A_NotificationLayer L670,714,719,724,729,+1 |
| Distance | DataContext | AR_Checkpoint L256; AR_FlagRush L268,335 |
| Downloaded | Self | AR_Checkpoint L240; A_NotificationLayer L171,216; A_PauseMenu L320 |
| DriveTrainDmg | DataContext | A_Telemetry L2409 |
| DroneModeCommand | Ancestor=Page | A_PauseMenu L813 |
| EliminatorCarInfo.CarGrade | DataContext | AR_OpponentLabel L308,376 |
| EngineDmg | DataContext | A_Telemetry L2394 |
| EnginePower | DataContext | A_Telemetry L1409 |
| EngineTorque | DataContext | A_Telemetry L1413 |
| EstateMenuCommand | Ancestor=Page | A_PauseMenu L798 |
| ExitToDesktopCommand | Ancestor=Page | A_PauseMenu L535 |
| FestivalPassCommand | Ancestor=Page | A_PauseMenu L491 |
| FestivalPlaylistTileDescription | Ancestor=Page | A_PauseMenu L503 |
| FestivalPlaylistTileTitle | Ancestor=Page | A_PauseMenu L503 |
| FestivalPlaylistTimer | Ancestor=Page | A_PauseMenu L287 |
| Gamertag | DataContext | A_Splash L229,238 |
| Gear | DataContext | A_Telemetry L1435 |
| GForce | DataContext | A_Telemetry L1769 |
| GoFromFeaturedTileCommand | Ancestor=Page | A_PauseMenu L1309 |
| GoldenPathCommand | Ancestor=Page | A_PauseMenu L597 |
| GoToAutoshowCommand | Ancestor=Page | A_PauseMenu L1167 |
| GoToHomeCommand | Ancestor=Page | A_PauseMenu L826 |
| HandBrakeMeter | DataContext | A_Telemetry L1428 |
| HeatLeft | DataContext | A_Telemetry L1981,2033,2092,2144 |
| HeatMid | DataContext | A_Telemetry L1987,2039,2098,2150 |
| HeatRight | DataContext | A_Telemetry L1984,2036,2095,2147 |
| Height | DataContext | AR_Activation L392; AR_Checkpoint L318; AR_FlagRush L363; AR_HideSeekPickupActivation L262; AR_LootActivation L252 |
| HideSeekChaseBreakerActive | DataContext | AR_OpponentLabel L498 |
| HideSeekPingActive | DataContext | AR_OpponentLabel L489 |
| HideSeekShowIconOnly | DataContext | AR_OpponentLabel L298,508,524 |
| HorizonOnlineCommand | Ancestor=Page | A_PauseMenu L905 |
| HorizonOpenCommand | Ancestor=Page | A_PauseMenu L867 |
| HorizonSoloCommand | Ancestor=Page | A_PauseMenu L920 |
| HornCommand | Ancestor=Page | A_PauseMenu L1261 |
| Icon | DataContext | AR_Checkpoint L220 |
| ImageSource | ElementName=CharacterIcon | A_NotificationLayer L397 |
| Interacting | DataContext | AR_OpponentLabel L367,380 |
| InteractionText | DataContext | AR_RaceEncounterActivation L131 |
| IsE3 | Source=PART_UISceneContext | A_NotificationLayer L846 |
| IsEnabled | DataContext | A_NotificationLayer L827 |
| IsFlag | DataContext | AR_FlagRush L209,229,255,301,310,+1 |
| IsHighValueTarget | DataContext | AR_OpponentLabel L402 |
| IsInitialExperienceState | DataContext | Loading L86,94 |
| IsInMultiplayerOrMatchmaking | Ancestor=Page | A_PauseMenu L905,920 |
| IsKeyboardFocusWithin | Ancestor=FZButton | A_PauseMenu L146 |
| IsLightweightLabelFeatureEnabled | DataContext | AR_OpponentLabel L495,504,514,520 |
| IsLocalPlayerHider | DataContext | AR_HideSeekPickupActivation L173 |
| IsPC | Source=PART_UISceneContext | A_Telemetry L1; A_PauseMenu L352,549,624,632 |
| IsPlayFabInProcUploadingOnly | Source=PART_UISceneContext | A_PauseMenu L353,550,627,633 |
| IsSpeedoVisible | Ancestor=Page | A_Hud L114 |
| IsTelemetryToggleVisible | Ancestor=Page | A_Telemetry L1365 |
| IsVisibilityOptionEnabled | DataContext | A_Hud L141 |
| IsWheel | DataContext | Loading L87,95 |
| LangStr | Source=PART_UISceneContext | AR_Activation L335; AR_LootActivation L208,210; A_Splash L171 |
| LoadingReason | DataContext | Loading L409,410 |
| MapCommand | Ancestor=Page | A_PauseMenu L180 |
| MenuIndex | ElementName=Page | A_Telemetry L1386 |
| MenuItems | ElementName=Page | A_Telemetry L1386 |
| MessageCenterCommand | Ancestor=Page | A_PauseMenu L720 |
| MinDistance | DataContext | AR_Checkpoint L63 |
| MyCarsCommand | Ancestor=Page | A_PauseMenu L1242 |
| MyCarsTileDescription | Ancestor=Page | A_PauseMenu L1254 |
| MyShowroomCommand | Ancestor=Page | A_PauseMenu L1004 |
| NotificationBadgeBadges | Ancestor=Page | A_PauseMenu L736 |
| NotificationBadgeBarnFinds | Ancestor=Page | A_PauseMenu L1197 |
| NotificationBadgeBuyCar | Ancestor=Page | A_PauseMenu L1167 |
| NotificationBadgeCampaign | DataContext | A_PauseMenu L428 |
| NotificationBadgeCampaignProgress | Ancestor=Page | A_PauseMenu L578 |
| NotificationBadgeCarHorns | Ancestor=Page | A_PauseMenu L1261 |
| NotificationBadgeCarMastery | Ancestor=Page | A_PauseMenu L1151 |
| NotificationBadgeCars | DataContext | A_PauseMenu L433 |
| NotificationBadgeCreativeHub | DataContext | A_PauseMenu L448 |
| NotificationBadgeFestivalPass | Ancestor=Page | A_PauseMenu L491 |
| NotificationBadgeMap | Ancestor=Page | A_PauseMenu L647 |
| NotificationBadgeMessageCenter | Ancestor=Page | A_PauseMenu L720 |
| NotificationBadgeMyHorizon | DataContext | A_PauseMenu L438 |
| NotificationBadgeOnline | DataContext | A_PauseMenu L443 |
| NotificationBadgeRivals | Ancestor=Page | A_PauseMenu L887 |
| NotificationBadgeStore | DataContext | A_PauseMenu L453 |
| NotificationBadgeStoreCarPacks | Ancestor=Page | A_PauseMenu L1297 |
| NotificationBadgeSuperTombola | Ancestor=Page | A_PauseMenu L783 |
| NotificationBadgeTombola | Ancestor=Page | A_PauseMenu L767 |
| NotificationBadgeTreasureCars | Ancestor=Page | A_PauseMenu L1183 |
| OnlineFriendUserProfile | Ancestor=Page | A_PauseMenu L198,217,229 |
| OnlineFriendUserProfile.FormattedGamertag | Ancestor=Page | A_PauseMenu L247 |
| Opacity | ElementName=control_root | A_NotificationLayer L571 |
| OpacityOverride | DataContext | AR_OpponentLabel L275 |
| PaintsCommand | Ancestor=Page | A_PauseMenu L1084 |
| PhotoModeCommand | Ancestor=Page | A_PauseMenu L1073 |
| PhotosCommand | Ancestor=Page | A_PauseMenu L1018 |
| PlayerListCommand | Ancestor=Page | A_PauseMenu L935 |
| PlayerListTileDescription | Ancestor=Page | A_PauseMenu L945 |
| PressAccessibilityRightText | DataContext | A_Splash L293 |
| PressStartRightText | DataContext | A_Splash L280 |
| Pressure | DataContext | A_Telemetry L1800,1840,1894,1933 |
| ProximityRadarPosition | DataContext | A_Hud L99 |
| QuickChatCommand | Ancestor=Page | A_PauseMenu L968 |
| QuitEventCommand | Ancestor=Page | A_PauseMenu L664 |
| RaceDifficultyText | DataContext | AR_RaceEncounterActivation L128,130 |
| RestartEventCommand | Ancestor=Page | A_PauseMenu L681 |
| RivalsCommand | Ancestor=Page | A_PauseMenu L887 |
| RPM | DataContext | A_Telemetry L1425 |
| SafeFrameMargin | DataContext | A_Hud L82 |
| ScaleX | Self | Loading L416 |
| ScreenReaderName | ElementName=ControllerButton | A_Splash L252 |
| ScreenReaderName | ElementName=ControllerButton2 | A_Splash L252 |
| ScreenReaderName | Self | AR_RaceEncounterActivation L107 |
| SeasonPassCommand | Ancestor=Page | A_PauseMenu L1334 |
| SeasonSubTitle | DataContext | Loading L423 |
| SeasonTitle | DataContext | Loading L420 |
| SelectedIndex | DataContext | A_Splash L303 |
| SelectedItem.Title | Ancestor=SpinnerControl | A_Telemetry L1396 |
| SettingsCommand | Ancestor=Page | A_PauseMenu L613 |
| Show | Self | A_NotificationLayer L705 |
| ShowBuildInfo | DataContext | A_NotificationLayer L1017 |
| ShownOnHUD | DataContext | AR_Activation L354; AR_HideSeekPickupActivation L240; AR_LootActivation L230 |
| ShowWatermark | DataContext | A_NotificationLayer L966 |
| Speed | DataContext | A_Telemetry L305,1810,1850,1885,1924 |
| SpeedUnit | DataContext | A_Telemetry L308 |
| Stats | DataContext | Loading L408 |
| StatsCommand | Ancestor=Page | A_PauseMenu L752 |
| StatusText | DataContext | AR_OpponentLabel L452 |
| SteeringAngle | DataContext | A_Telemetry L1469 |
| SteeringDmg | DataContext | A_Telemetry L2389 |
| Subtitles.AudioCaption | DataContext | A_NotificationLayer L921,929 |
| Subtitles.Subtitle | DataContext | A_NotificationLayer L948 |
| SubtitlesBackgroundOpacity | Ancestor=local:DialogueControl | A_NotificationLayer L594 |
| SubtitlesBackgroundOpacity | ElementName=DialogueControl | A_NotificationLayer L921 |
| SubtitlesEnabled | Ancestor=local:DialogueControl | A_NotificationLayer L594,600 |
| SubtitlesFontCapHeight | Ancestor=DialogueControl | A_NotificationLayer L602,628 |
| SubtitlesFontCapHeight | Ancestor=local:DialogueControl | A_NotificationLayer L549,554,568,603,630 |
| SubtitlesFontCapHeight | ElementName=DialogueControl | A_NotificationLayer L929 |
| SubtitlesLineCount | Ancestor=local:DialogueControl | A_NotificationLayer L547,552 |
| SubtitlesLineHeight | Ancestor=local:DialogueControl | A_NotificationLayer L630 |
| SubtitlesLineHeight | Self | A_NotificationLayer L939 |
| SuperTombolaCommand | Ancestor=Page | A_PauseMenu L783 |
| SuperTombolaTileDescription | Ancestor=Page | A_PauseMenu L792 |
| SuspensionFrontLeft.ColorDamage | DataContext | A_Telemetry L2245 |
| SuspensionFrontLeft.Damage | DataContext | A_Telemetry L2192 |
| SuspensionFrontLeft.Position | DataContext | A_Telemetry L1633 |
| SuspensionFrontLeft.PositionString | DataContext | A_Telemetry L1617 |
| SuspensionFrontRight.ColorDamage | DataContext | A_Telemetry L2252 |
| SuspensionFrontRight.Damage | DataContext | A_Telemetry L2350 |
| SuspensionFrontRight.Position | DataContext | A_Telemetry L1699 |
| SuspensionFrontRight.PositionString | DataContext | A_Telemetry L1710 |
| SuspensionRearLeft.ColorDamage | DataContext | A_Telemetry L2308 |
| SuspensionRearLeft.Damage | DataContext | A_Telemetry L2204 |
| SuspensionRearLeft.Position | DataContext | A_Telemetry L1667 |
| SuspensionRearLeft.PositionString | DataContext | A_Telemetry L1651 |
| SuspensionRearRight.ColorDamage | DataContext | A_Telemetry L2315 |
| SuspensionRearRight.Damage | DataContext | A_Telemetry L2358 |
| SuspensionRearRight.Position | DataContext | A_Telemetry L1732 |
| SuspensionRearRight.PositionString | DataContext | A_Telemetry L1743 |
| SyncAndExitCommand | Ancestor=Page | A_PauseMenu L563 |
| SyncAndExitDescription | Ancestor=Page | A_PauseMenu L572 |
| SyncAndExitShowWarning | Ancestor=Page | A_PauseMenu L318 |
| SyncAndExitTitle | Ancestor=Page | A_PauseMenu L572 |
| Tag | Ancestor=FZButton | A_PauseMenu L189,197,213,216,221,+3 |
| Tag | ElementName=PART_IconMaterial | AR_Checkpoint L233 |
| Tag | Self | AR_Checkpoint L240; A_NotificationLayer L576; A_PauseMenu L169 |
| TelemData | DataContext | A_Telemetry L1266 |
| Temperature | DataContext | A_Telemetry L1785,1825,1874,1913 |
| TemperatureLeft | DataContext | A_Telemetry L1966,2018,2069,2122 |
| TemperatureMid | DataContext | A_Telemetry L1962,2014,2072,2125 |
| TemperatureRight | DataContext | A_Telemetry L1959,2011,2076,2129 |
| Text | Ancestor=local:DialogueControl | A_NotificationLayer L630 |
| Text | ElementName=ActionText | AR_RaceEncounterActivation L107 |
| TextOffset | Ancestor=local:DialogueControl | A_NotificationLayer L630 |
| TireFrontLeft | DataContext | A_Telemetry L1781,1952 |
| TireFrontLeft.ColorWear | DataContext | A_Telemetry L2231 |
| TireFrontLeft.Friction | DataContext | A_Telemetry L1511 |
| TireFrontLeft.WearText | DataContext | A_Telemetry L2186 |
| TireFrontRight | DataContext | A_Telemetry L1866,2062 |
| TireFrontRight.ColorWear | DataContext | A_Telemetry L2266 |
| TireFrontRight.Friction | DataContext | A_Telemetry L1576 |
| TireFrontRight.WearText | DataContext | A_Telemetry L2346 |
| TireRearLeft | DataContext | A_Telemetry L1820,2003 |
| TireRearLeft.ColorWear | DataContext | A_Telemetry L2294 |
| TireRearLeft.Friction | DataContext | A_Telemetry L1535 |
| TireRearLeft.WearText | DataContext | A_Telemetry L2210 |
| TireRearRight | DataContext | A_Telemetry L1904,2114 |
| TireRearRight.ColorWear | DataContext | A_Telemetry L2329 |
| TireRearRight.Friction | DataContext | A_Telemetry L1598 |
| TireRearRight.WearText | DataContext | A_Telemetry L2362 |
| Title | DataContext | AR_Checkpoint L288; AR_FlagRush L282,320 |
| TombolaCommand | Ancestor=Page | A_PauseMenu L767 |
| TombolaTileDescription | Ancestor=Page | A_PauseMenu L777 |
| TransmissionDmg | DataContext | A_Telemetry L2404 |
| TreasureCarsCommand | Ancestor=Page | A_PauseMenu L1183 |
| TreasureMapCommand | Ancestor=Page | A_PauseMenu L1323 |
| TriggerScreenNarration | DataContext | A_Splash L264 |
| TuneCarCommand | Ancestor=Page | A_PauseMenu L1225 |
| TuningsCommand | Ancestor=Page | A_PauseMenu L1049 |
| UserProfile.BadgeId | DataContext | AR_OpponentLabel L525 |
| UserProfile.FormattedGamertag | DataContext | AR_OpponentLabel L509,517 |
| UserProfile.Wristband | DataContext | AR_OpponentLabel L319 |
| UserProfile.XP | DataContext | AR_OpponentLabel L321,329,337 |
| Version | DataContext | A_Splash L314 |
| Video.BackgroundColor | DataContext | A_NotificationLayer L168,170,213 |
| Video.IsPlaying | DataContext | A_NotificationLayer L139 |
| Video.PositionOnScreen | DataContext | A_NotificationLayer L132,133,137,163,164,+5 |
| Video.VideoPath | DataContext | A_NotificationLayer L860 |
| Video.VideoSize | DataContext | A_NotificationLayer L111,112,165,166,206 |
| VideoStats.FPS | DataContext | A_NotificationLayer L957 |
| VideoStats.Visible | DataContext | A_NotificationLayer L957 |
| VinylGroupsCommand | Ancestor=Page | A_PauseMenu L1061 |
| Visibility | ElementName=RightBox | AR_OpponentLabel L532 |
| Visibility | Self | A_NotificationLayer L797; Loading L22 |
| VisualSeason | Ancestor=Page | A_PauseMenu L109 |
| WatermarkBuildInfo | DataContext | A_NotificationLayer L773 |
| WatermarkGamertag | DataContext | A_NotificationLayer L741 |
| WearText | DataContext | A_Telemetry L1803,1843,1897,1936 |
| WorldMapTileDescription | Ancestor=Page | A_PauseMenu L132,659 |
| WorldMapTileMascotImagePath | Ancestor=Page | A_PauseMenu L131 |

## Shared binding sources

| Source | Defined | Paths used across all UI XAML (count of occurrences) |
|---|---|---|
| `PART_UISceneContext` (`UISceneContext`) | `Global_DataSources.xaml` L8 | Active (outside XML comments): LangStr 62, IsPC 15, IsInPlayerHouse 7 (`Global_Material.xaml` L932/L1000/L1072, `A_CampaignCollectionCategories.xaml`, `A_CampaignCollectionRoot.xaml`), AreTokensEnabled 5, InSplash 4 (`Global_Material.xaml` L980/L1026/L1052, `Shared_Bars.xaml` L710), IsPlayFabInProcUploadingOnly 4, SpeedometerOption 2, IsInLiveryEditor 2, AreRaceBordersActive 1, IsE3 1 (`A_NotificationLayer.xaml` L846), IsE3Sled 1 (`A_InWorldCarSelect.xaml`). One more IsPC and one more IsPlayFabInProcUploadingOnly sit in the commented-out SaveAndSync tile of `A_PauseMenu.xaml` |
| `PART_UIResolutionScaler` | `Global_DataSources.xaml` L7 | ScaleValue (LayoutRoot, text, car labels, tiled menus), AutoScaleValue (notification layer watermark/build info), HorizontalScaleValue (festival pass), DebugForceScaleValue (font test) |
| `PART_UIPlayerData` (`PlayerBarDataSource`) | `Global_DataSources.xaml` L9 | player bar data |
| `A_GlobalStorageValue_NotificationPopupHeight` (`BindingProxy`) | `Shared_Hud.xaml` L231 | written OneWayToSource by `A_NotificationLayer.xaml` L794 and `NotificationPopupControl.xaml`; read by `A_Style_FrameworkElement_NotificationPopupSpaceMaker` (Shared_Hud L245-255, used in `A_PropPlacementHud.xaml` L743, `A_RouteBlueprintHud.xaml` L107 and `A_RouteBlueprintCheckpointEditor.xaml` L112) |
| `A_GlobalStorageValue_SubtitlesHeight` | `Shared_Hud.xaml` L257 | written by `A_NotificationLayer.xaml` L562; read by every subtitle spacer |
| `A_GlobalStorageValue_SubtitlesHeight_BlendValue` | `Shared_Hud.xaml` L258 | written by the spacer style (TunnelOut); read by `HUDHideSeekCompassControl.xaml` (2) |

The three `A_GlobalStorageValue_*` proxies live in `Shared_Hud.xaml`, which is merged into the application resources (`App.xaml` L49, `AnthemApp.xaml` L47), so one page writes and another page reads the same object: `A_NotificationLayer` writes `A_GlobalStorageValue_SubtitlesHeight` (L562-563) and `A_Hud`'s subtitle spacers read it; `A_NotificationLayer` writes `A_GlobalStorageValue_NotificationPopupHeight` (L794) and `A_PropPlacementHud`/`A_RouteBlueprintHud`/`A_RouteBlueprintCheckpointEditor` read it. No other cross-page channel between the notification layer and the HUD was found in the XAML (inferred: the game may pass more through code).

## Scene catalogue (all 266 scenes)

Root = root element type (`Page` unless the scene has its own page class). Transition = `A_UIPageTransitionManagerPreset_` suffix. First layout root = style of the first element whose style or name contains "LayoutRoot" (FrameworkElement_/Border_ prefixes trimmed). "Overridden by" = loose override files shipped under `mods/*/mediapc/UI/Scenes/Anthem/` in this repository (the DarkMode family has 13 variant folders).

| Scene | Purpose | Root | Transition | First layout root | Bytes | Bindings | Overridden by (this repo) |
|---|---|---|---|---|---|---|---|
| AR_Activation | In-world floating label over an activity/location (stalk, icon, name lines, discovered/undiscovered text). (checked) | ARActivation | - | - | 30325 | 31 | - |
| AR_Billboard | In-world billboard image (single FZMaterial bound to BillboardImage). (checked) | Page | - | - | 4110 | 1 | - |
| AR_Checkpoint | In-world race checkpoint marker (icon, distance, title, stalk); 192x108 page. (checked) | Page | - | - | 18843 | 13 | - |
| AR_FlagRush | In-world Flag Rush flag/zone marker (coloured by team index); 192x108 page. (checked) | Page | - | - | 20305 | 14 | - |
| AR_HideSeekPickupActivation | In-world Hide & Seek pickup marker (diamond icon, pickup name, distance). (checked) | Page | - | - | 17505 | 10 | - |
| AR_LootActivation | In-world Eliminator loot/car-drop marker (diamond, car name, distance, grade colour). (checked) | Page | - | - | 17012 | 14 | - |
| AR_OpponentLabel | Name tag over other players' cars (gamertag, badge, prestige, status/chat pill, H2H/HVT icons). (checked) | Page | - | - | 39163 | 33 | VCCC-NameTags, VCCC-NameTags-Box, VCCC-NameTags-Silver |
| AR_RaceEncounterActivation | In-world "press to race" prompt for a road encounter (button + difficulty text). (checked) | Page | - | - | 8459 | 7 | - |
| A_ActiveDeviceContentionPopup | Popup when another input device/user takes over (x:Class A_MessageBox). | Page | Popup | LayoutRoot | 23526 | 37 | DarkMode family (13) |
| A_AdventurePlayerList | Player list for an online adventure session. | Page | Menu | ScenePadding | 4307 | 3 | - |
| A_AmbientChallengeLeaderboard | Leaderboard for ambient challenges (danger sign etc., x:Class A_DangerSignLeaderboard). | Page | Menu | - | 21754 | 24 | - |
| A_AuctionHouseMenuTiled | Auction House tiled root menu. | Page | TiledSubMenu | - | 7148 | 10 | - |
| A_AuctionListings | Auction House search results / listings. | Page | Menu | - | 64528 | 101 | DarkMode family (13) |
| A_AuctionOptions | Auction details/options popup. | Page | Popup | LayoutRoot | 3569 | 5 | - |
| A_AutovistaHome | Autovista (car walk-around) home screen. | Page | - | - | 67296 | 74 | - |
| A_BadgeSelect | Player badge picker. | Page | Menu | LayoutRoot | 25353 | 34 | - |
| A_BatchRewardsPopup | Popup listing several rewards at once. | Page | Popup | - | 30973 | 41 | - |
| A_BenchmarkResults | PC benchmark results screen. | Page | Menu | - | 59391 | 42 | - |
| A_Billboard | Video billboard page (MediaElement sized by TargetWidth/TargetHeight). | Page | - | - | 1505 | 4 | - |
| A_BitmapTestMenu | Debug bitmap/scaling test page. | Page | - | LayoutRoot | 6609 | 3 | - |
| A_BlueprintSettings | Event blueprint settings popup. | Page | Popup | LayoutRoot | 10819 | 19 | - |
| A_BucketListBlueprintCarousel | Community challenges (bucket list blueprints) browser. | Page | Menu | ScenePadding | 23873 | 40 | - |
| A_BucketListBlueprintShareOptions | Share options for a bucket list blueprint. | Page | Menu | - | 8396 | 8 | - |
| A_BucketListBlueprintTypeSelect | Pick a challenge type when creating a bucket list blueprint. | Page | Menu | - | 16207 | 9 | - |
| A_BucketListChallengeCreationHud | HUD used while creating/testing a bucket list challenge (Anna, speedo, skills, challenge). | Page | Hud | - | 7258 | 7 | - |
| A_BucketListFinishResult | Result card after a bucket list challenge. | Page | - | - | 11535 | 8 | - |
| A_BucketListLeaderboard | Bucket list challenge leaderboard. | Page | Menu | - | 14243 | 19 | - |
| A_BucketListWaitForFinish | Wait screen until other players finish a bucket list challenge. | Page | Menu | LayoutRoot | 3300 | 3 | - |
| A_CampaignBlueprintSelect | Pick an event blueprint for a campaign slot. | Page | Menu | ScenePadding | 29453 | 49 | - |
| A_CampaignCollectionCategories | Collection journal categories. | Page | Menu | - | 47552 | 92 | DarkMode family (13) |
| A_CampaignCollectionItemInfo | Collection journal item details. | Page | Menu | - | 26051 | 55 | DarkMode family (13) |
| A_CampaignCollectionItems | Collection journal item grid. | Page | Menu | - | 64393 | 115 | DarkMode family (13) |
| A_CampaignCollectionRoot | Collection journal root. | Page | Menu | - | 27075 | 65 | DarkMode family (13) |
| A_CampaignEventSelect | Campaign event picker. | Page | Menu | - | 40209 | 55 | - |
| A_CampaignMilestoneReward | Campaign milestone reward (stamp / wristband) screen. | Page | Menu | - | 26291 | 13 | - |
| A_CampaignRaceModeSelect | Race mode select for a campaign event. | Page | Menu | - | 16273 | 23 | - |
| A_CampaignSetupRoot | Campaign event setup root. | Page | Menu | - | 10960 | 13 | - |
| A_CampaignSlotMenu | Campaign slot/event board menu. | Page | Menu | - | 84254 | 120 | - |
| A_CarDetails | Car details panel (store / marketplace). | Page | NoAudio | - | 13790 | 19 | - |
| A_CarFilter | Car list filter popup. | PopupCarFilter | Popup | LayoutRoot | 19137 | 28 | DarkMode family (13) |
| A_CarHornSelect | Car horn picker. | Page | Menu | - | 13509 | 22 | - |
| A_CarMeetsHud | HUD for car meets (owner panel, Anna, mini leaderboard, radio). | Page | Hud | - | 21426 | 37 | - |
| A_CarRestrictionsSelect | Car restriction rules picker (event lab). | Page | Menu | - | 40816 | 40 | - |
| A_CarSelect | Garage / car select grid. | CarSelect | Menu | - | 95946 | 120 | DarkMode family (13) |
| A_CarSelectCarInfoLabel | Car name + manufacturer label shown over a car during car select / pre-race. | Page | - | - | 17890 | 12 | - |
| A_CharacterCustomisation | Character select and customisation. | Page | Menu | LayoutRoot | 34518 | 60 | DarkMode family (13) |
| A_ChatLog | Text chat log box (right edge, 350x225). | Page | - | - | 3209 | 2 | - |
| A_CinematicUIPanelPlaceholder | Placeholder panel for cinematics. | Page | - | - | 1152 | 1 | - |
| A_CinematicUIVideoPanel | Video panel shown inside cinematics. | Page | - | - | 1931 | 1 | - |
| A_ColorSelect | Paint colour picker. | Page | Menu | ScenePadding | 45491 | 74 | DarkMode family (13) |
| A_ColorSelectSliders | Paint colour sliders popup. | PopupColorSliders | Menu | ScenePadding | 28977 | 33 | DarkMode family (13) |
| A_ConfirmCarE3 | Show-floor build car confirm overlay (has its own safe frame). | Page | Hud | LayoutRoot | 2239 | 3 | - |
| A_ContentHighlightSheet | Content highlight / exclusive reward sheet. | Page | Menu | LayoutRoot | 27945 | 32 | - |
| A_CopterHud | HUD while in a helicopter/drone segment (Anna, radio, notifications). | Page | Hud | - | 4548 | 2 | - |
| A_CreateEventlabMenu | EventLab create menu (tiled). | CreateEventlabMenu | TiledSubMenu | - | 7443 | 5 | DarkMode family (13) |
| A_DebugCarRestrictionsGenerator | Debug: car restrictions generator. | Page | Menu | - | 5645 | 10 | - |
| A_DebugThumbnailEditor | Debug: thumbnail editor. | ThumbnailEditor | - | - | 46353 | 101 | - |
| A_DebugThumbnailEditorPopup | Debug: thumbnail editor popup. | ThumbnailEditorPopup | - | ScenePadding | 5694 | 16 | - |
| A_DesignSearch | Search popup for designs/tunes. | Page | Popup | - | 14338 | 29 | - |
| A_DestinationMenu | Festival site / destination tiled menu. | Page | TiledRootMenu | - | 34916 | 50 | - |
| A_DevImages | Debug image viewer. | Page | - | - | 2937 | 2 | - |
| A_DifficultyBoot | First-boot difficulty prompt (x:Class A_MessageBox). | Page | Popup | LayoutRoot | 24217 | 39 | DarkMode family (13) |
| A_EffectGallery | Debug effect gallery (x:Class TestMenu). | Page | - | - | 6815 | 8 | - |
| A_EliminatorAnnouncement | Full-screen Eliminator announcement (round/phase banners). | Page | - | LayoutRoot | 38916 | 24 | - |
| A_EmptyScene | Empty scene. | Page | - | - | 520 | 0 | - |
| A_EmptySceneWithBackground | Empty scene with screen background. | Page | Menu | - | 1166 | 0 | - |
| A_EmptySceneWithBlack | Empty scene with black fill. | Page | - | - | 562 | 0 | - |
| A_EmptySceneWithButtonBar | Empty scene with a button bar. | Page | - | - | 862 | 1 | - |
| A_EmptySceneWithContinue | Empty scene with a continue prompt. | Page | Menu | - | 1133 | 0 | - |
| A_EmptySceneWithSpinner | Empty scene with a wait spinner. | Page | - | LayoutRoot | 852 | 2 | - |
| A_EmptySceneWithVignette | Empty scene with a vignette. | Page | - | - | 855 | 0 | - |
| A_EmptySceneWithoutSSAO | Empty scene variant (SSAO off). | Page | - | - | 528 | 0 | - |
| A_EstateInfo | Estate info popup. | Page | Popup | LayoutRoot | 5044 | 7 | - |
| A_EstateMenu | Estate tiled menu. | EstateMenu | TiledSubMenu | - | 12291 | 12 | DarkMode family (13) |
| A_EstateOptions | Estate options popup. | Page | Popup | LayoutRoot | 6442 | 8 | - |
| A_EventAdditionalInfo | Extra event info panel. | Page | Menu | - | 22566 | 13 | - |
| A_EventLabMenuTiled | EventLab tiled menu. | Page | TiledSubMenu | - | 10646 | 7 | - |
| A_ExpansionUpsell | Expansion upsell screen. | Page | Menu | FadeOnlyTransition_0 | 8285 | 16 | - |
| A_FestivalPassScene | Festival pass track (largest scene, 480 KB). | Page | Menu | LayoutRoot | 473397 | 516 | DarkMode family (13) |
| A_FileOptions | File/save options popup. | Page | Popup | - | 28807 | 40 | - |
| A_FontTestMenu | Debug font test. | Page | - | LayoutRoot | 27116 | 45 | - |
| A_FontUpperLowerTestMenu | Debug upper/lower case font test. | Page | - | LayoutRoot | 7192 | 5 | - |
| A_FullScreenWaitMessageBox | Full-screen wait message. | Page | - | LayoutRoot | 1173 | 1 | - |
| A_GarageDisplayCars | Garage display cars picker. | Page | Menu | DefaultTransition_0 | 3371 | 5 | DarkMode family (13) |
| A_GarageInfo | Garage info popup. | Page | Popup | LayoutRoot | 5228 | 8 | - |
| A_GarageMenu | Garage tiled menu (root EstateMenu). | EstateMenu | TiledSubMenu | - | 6707 | 7 | - |
| A_GarageOptions | Garage options popup. | Page | Popup | LayoutRoot | 8479 | 13 | - |
| A_GiftSummary | Gift / barn-find blueprint sender summary. | Page | Popup | LayoutRoot | 18979 | 18 | - |
| A_HUDOptions | Legacy HUD options list (spinners for map, anna, names, units, safe frame...). | Page | Menu | - | 29401 | 66 | - |
| A_HallOfFameBanner | Hall of fame banner texture page (200x540). | HallOfFameBannerScene | - | - | 2922 | 6 | - |
| A_HideSeekAnnouncement | Full-screen Hide & Seek announcement. | Page | - | LayoutRoot | 29370 | 26 | - |
| A_HorizonOpenLeaderboard | Horizon Open leaderboard. | Page | Menu | - | 8158 | 7 | - |
| A_HorizonOpenMenu | Horizon Open (online playlist) menu. | Page | Menu | - | 47640 | 58 | - |
| A_HorizonStoriesChapterSelect | Horizon Stories chapter select. | HorizonStoriesChapterSelect | Menu | - | 31914 | 46 | - |
| A_Hud | Main driving HUD host (37 HUD status controls). (checked) | Hud | Hud | LayoutRoot_HUD | 13088 | 8 | DarkMode family (13) |
| A_IconTestMap | Debug map icon test. | Page | Map | - | 13193 | 36 | - |
| A_IconTestMapFilterPopup | Debug map icon filter popup. | Page | Popup | LayoutRoot | 4571 | 10 | - |
| A_InGameAnnouncement | Full-screen in-game announcement (top/bottom line banners). | Page | - | LayoutRoot | 32478 | 31 | - |
| A_InWorldCarSelect | In-world car select (button bar overlay). | Page | NoAudio | - | 8754 | 8 | - |
| A_InWorldCarSelectConfirm | In-world car select confirm overlay. | Page | - | - | 1183 | 0 | - |
| A_InWorldLeaderboardScene | In-world leaderboard board texture (1280x720 render). | InWorldLeaderboardScene | - | - | 31095 | 70 | - |
| A_InitialDriveSeasonTransition | Season transition during the initial drive. | Page | - | - | 12187 | 0 | - |
| A_InitialDriveSeasonTransitionFMV | Season transition video during the initial drive. | Page | - | LayoutRoot | 16299 | 2 | - |
| A_InputOptions | Controller / input options. | InputOptions | Menu | - | 31744 | 85 | - |
| A_JobLeaderboard | Horizon job leaderboard popup. | Page | Menu | - | 8844 | 7 | - |
| A_LabyrinthAnnouncement | Full-screen announcement for the Labyrinth (world remix) mode. | Page | - | LayoutRoot | 18869 | 15 | - |
| A_LabyrinthModeSelect | Labyrinth mode select. | Page | Menu | - | 13087 | 12 | - |
| A_LabyrinthRealmLeaderboard | Labyrinth realm leaderboard. | Page | Menu | - | 9095 | 6 | - |
| A_LabyrinthSelectMenu | Labyrinth select menu. | Page | Menu | - | 11236 | 13 | - |
| A_LabyrinthTotalLeaderboard | Labyrinth total leaderboard. | Page | Menu | - | 7550 | 6 | - |
| A_LicensePlateCustomisation | Licence plate customisation. | Page | Menu | - | 29996 | 19 | - |
| A_LineBreakLocTest | Debug line-break localisation test. | Page | - | LayoutRoot | 25414 | 36 | - |
| A_LivePreviewPopup | Live preview popup (options). | Page | - | - | 2123 | 4 | - |
| A_LiveryBackground | Livery editor background. | Page | - | - | 4209 | 11 | - |
| A_LiveryLayerSelect | Livery layer list. | Page | Menu | ScenePadding_Opus | 34897 | 62 | DarkMode family (13) |
| A_LiveryMaterialReflectivity | Vinyl material reflectivity. | Page | - | ScenePadding | 10369 | 4 | - |
| A_LiveryModeSelect | Livery editor mode select. | Page | TiledSubMenu | LayoutRoot | 7675 | 1 | - |
| A_LiveryPaintSelect | Livery paint select. | Page | Menu | ScenePadding_TiledScene | 6668 | 11 | DarkMode family (13) |
| A_LiveryPosition | Vinyl position/scale/rotate editor. | Page | Menu | ScenePadding_Opus | 30704 | 31 | - |
| A_LiveryVinylSelect | Vinyl shape picker. | Page | Menu | - | 20692 | 30 | - |
| A_LoadSaveEstate | Load/save estate designs. | Page | Menu | - | 12325 | 25 | DarkMode family (13) |
| A_LoadSaveGarageLayout | Load/save garage layouts. | Page | Menu | - | 12559 | 26 | - |
| A_LoadSaveLivery | Load/save liveries (designs & vinyl groups). | Page | Menu | - | 31866 | 34 | DarkMode family (13) |
| A_LoadSavePhoto | Load/save photos. | Page | Menu | - | 12532 | 25 | DarkMode family (12) |
| A_LoadSavePropPrefab | Load/save prop prefabs. | Page | Menu | - | 12474 | 24 | - |
| A_LoadSaveRoute | Load/save route blueprints. | PopupLoadSaveRoute | Menu | - | 26804 | 36 | - |
| A_LoadSaveTuning | Load/save tunes. | PopupLoadSaveTuneCuration | Menu | - | 92120 | 121 | - |
| A_Map | Full-screen pause/world map. | MapScene | Map | - | 86700 | 130 | - |
| A_MarketplaceAddOnSelect | Marketplace add-on select. | Page | Menu | - | 8745 | 14 | - |
| A_MarketplacePackSelect | Marketplace pack select. | Page | Menu | - | 20197 | 18 | - |
| A_MessageBox | Generic message box popup. | Page | Popup | LayoutRoot | 27186 | 47 | DarkMode family (13) |
| A_MimicControlTestScene | Debug mimic control test. | Page | - | LayoutRoot | 1080 | 3 | - |
| A_MimicSceneBackground | Glass background for mimic scenes. | Page | - | - | 769 | 1 | - |
| A_MotionGraphics | Full-screen motion graphics video sequence. | Page | - | - | 2222 | 1 | - |
| A_MusicSelect | Music / radio select. | Page | Menu | - | 19927 | 28 | - |
| A_NotificationLayer | Always-on overlay above the HUD: notification popups, 3-2-1, race countdown, subtitles, captions, sign-language video, watermark. (checked) | Page | - | LayoutRoot | 75951 | 86 | VCCC-Minimap |
| A_OnlineAdventureFlyerView | Online event sign-up flyer. | Page | Menu | - | 11779 | 17 | DarkMode family (13) |
| A_OnlineAdventurePlayerSettings | Online adventure player settings popup. | Page | Popup | LayoutRoot | 7332 | 12 | - |
| A_OnlineAdventureSettings | Online adventure settings popup. | Page | Popup | LayoutRoot | 6972 | 14 | - |
| A_OnlinePlayerList | Online player list. | Page | Menu | ScenePadding | 4407 | 7 | - |
| A_OptionPreviewPopup | Option preview popup. | Page | - | - | 2214 | 5 | - |
| A_OptionsMenu | Data-driven settings menu (categories, option lists, safe-frame indicators). | OptionsMenu | Menu | - | 44645 | 109 | - |
| A_OptionsPopup | Generic options popup. | Page | Popup | LayoutRoot | 4890 | 7 | - |
| A_OutlineTest | Debug outline effect test. | Page | - | - | 22877 | 35 | - |
| A_PauseMenu | Tiled pause menu (6 tab groups, world map tile). (checked) | PauseMenuTiled | PauseMenu | - | 90924 | 130 | DarkMode family (13) |
| A_PauseMenuEmptyScene | Empty pause-menu scene. | Page | - | - | 1099 | 0 | - |
| A_PauseMenuInitialDrive | Pause menu used during the initial drive. | PauseMenuTiled | TiledSubMenu | LayoutRoot | 17951 | 13 | - |
| A_PhotoAnalysis | Photo challenge analysis. | PhotoAnalysis | Menu | - | 34627 | 54 | DarkMode family (13) |
| A_PhotoMode | Photo mode HUD/controls. | Page | NoAudio_Instant | - | 67889 | 109 | DarkMode family (13) |
| A_PhotoViewer | Photo viewer. | Page | - | - | 1030 | 2 | - |
| A_Placeholder | Placeholder scene. | Page | Menu | LayoutRoot | 8453 | 6 | - |
| A_PlaceholderTextScene | Placeholder text scene. | Page | - | LayoutRoot | 1106 | 2 | - |
| A_PlayerInfoMessageBox | Player info message box. | Page | Popup | LayoutRoot | 6601 | 14 | - |
| A_PlayerLevelTestMenu | Debug player level test. | Page | - | LayoutRoot | 4624 | 6 | - |
| A_PlayerNameSelect | Player name (callsign) select. | PlayerNameSelect | Menu | - | 16423 | 25 | DarkMode family (13) |
| A_PlayerPropertyPurchase | House / business purchase screen. | Page | Menu | DefaultTransition_0 | 22287 | 33 | - |
| A_PlayerSpotlightPanel | Player spotlight panel (gamerpic, team title, gamertag). | Page | - | - | 8886 | 14 | - |
| A_PlaygroundGamesCampaignSlotMenu | Playground games campaign slot menu (x:Class A_CampaignSlotMenu). | Page | Menu | - | 15326 | 21 | - |
| A_PopupAccountMismatch | Account mismatch popup. | Page | Popup | LayoutRoot | 25117 | 40 | DarkMode family (13) |
| A_PopupBuyTokens | Buy tokens popup. | Page | Popup | LayoutRoot | 5001 | 6 | - |
| A_PopupCarAction | Car action popup (garage). | Page | Popup | LayoutRoot | 26620 | 35 | DarkMode family (13) |
| A_PopupGridMenuIcons | Grid menu popup (icons). | Page | Popup | LayoutRoot | 3320 | 4 | - |
| A_PopupGridMenuOptions | Grid menu popup (options). | Page | Popup | LayoutRoot | 4993 | 10 | DarkMode family (13) |
| A_PopupInstalling | Installing popup. | Page | Popup | LayoutRoot | 4725 | 8 | - |
| A_PopupNetworkInfo | Network info popup. | Page | Popup | LayoutRoot | 35534 | 59 | DarkMode family (13) |
| A_PopupPCVideoOptions | PC video options popup. | Page | Popup | LayoutRoot | 6969 | 14 | - |
| A_PopupPCVideoSafetyNet | PC video settings safety-net popup. | Page | Popup | LayoutRoot | 3266 | 5 | - |
| A_PopupPickCarManufacturerColor | Manufacturer colour picker. | Page | Menu | LayoutRoot | 9761 | 18 | - |
| A_PopupPlayerList | Followed players popup. | FollowedPlayers | Menu | LayoutRoot | 6582 | 14 | - |
| A_PopupPurchaseOptions | Purchase options popup. | Page | Popup | - | 30702 | 64 | - |
| A_PopupRateGame | Rate the game popup. | Page | Popup | LayoutRoot | 4128 | 3 | - |
| A_PopupSaveConflict | Save conflict popup. | Page | Popup | LayoutRoot | 25531 | 44 | DarkMode family (13) |
| A_PopupThumbnailOptions | Thumbnail options popup. | Page | Popup | LayoutRoot | 11907 | 33 | - |
| A_PostJobSummary | Horizon job summary after a job. | Page | NoAudio | - | 68292 | 47 | - |
| A_PostRaceBucketListStarsWithInput | Post-race bucket list stars. | Page | PostRace | - | 23112 | 19 | - |
| A_PostRaceCreditsReward | Post-race credits reward. | Page | - | LayoutRoot | 5537 | 1 | - |
| A_PostRaceDNF | Post-race did-not-finish. | Page | - | LayoutRoot | 2461 | 1 | - |
| A_PostRaceEventResults | Post-race results leaderboard. | Page | PostRaceLeaderboard | - | 133386 | 40 | - |
| A_PostRaceFinishLine | Finish line overlay (place / time). | Page | - | - | 37710 | 23 | - |
| A_PostRacePodiumFinish | Podium finish overlay. | PostRacePodiumFinish | - | LayoutRoot | 3415 | 3 | - |
| A_PostRaceRivalsChallengeChoice | Post-race rivals challenge choice. | Page | PostRace | LayoutRoot | 5890 | 11 | - |
| A_PostRaceTeamFinish | Team race finish overlay. | PostRaceTeamFinish | - | LayoutRoot | 7737 | 5 | - |
| A_PreRaceChampionshipStandings | Championship standings before a race. | Page | Menu | - | 6801 | 5 | - |
| A_PreRaceCutsceneBucketListInfo | Bucket list info during the pre-race cutscene. | Page | - | - | 3854 | 4 | - |
| A_PreRaceCutsceneChampionshipInfo | Championship info during the pre-race cutscene. | Page | - | - | 4355 | 3 | - |
| A_PreRaceEncounter | Pre-race road encounter screen. | Page | NoAudio | - | 13786 | 7 | - |
| A_PreRaceEventInfo | Pre-race event info panel. | Page | ActivityInfoPanel | - | 1803 | 3 | - |
| A_PreRaceMenu | Pre-race menu (start, car select, tune...). | PreRaceMenu | ActivityInfoPanel | - | 6354 | 12 | - |
| A_PreRace_Gantry | Start gantry video texture (1920x540, Gantry_Go.bk2). | Page | - | - | 1507 | 1 | - |
| A_PreraceCutsceneTrackName | Track name during pre-race cutscene. | Page | - | - | 2712 | 7 | - |
| A_PreraceCutsceneTrackName2Panel | Two-panel track name during pre-race cutscene. | Page | - | - | 17169 | 15 | - |
| A_PreraceCutscene_ReadyupLeft | Ready-up panel (left) during pre-race cutscene. | Page | - | - | 2329 | 0 | - |
| A_PreraceCutscene_ReadyupRight | Ready-up panel (right) during pre-race cutscene. | Page | - | - | 2563 | 0 | - |
| A_PreraceCutscene_TrackName | Track name variant during pre-race cutscene. | Page | - | - | 6029 | 9 | - |
| A_PropPlacementHud | Prop placement (estate / blueprint building) HUD. | Page | Hud | - | 98002 | 169 | DarkMode family (13) |
| A_QuickChatContextSelect | Quick chat context select. | QuickChatContextSelect | Menu | LayoutRoot | 12727 | 23 | - |
| A_QuickChatPhraseSelectPopup | Quick chat phrase select popup. | Page | Popup | LayoutRoot | 22355 | 35 | DarkMode family (13) |
| A_QuickUpgradeSelect | Quick upgrade select. | Page | Menu | ScenePadding_Opus | 6790 | 12 | - |
| A_RaceCustomiser | Race customiser (rules) screen. | Page | Menu | - | 13500 | 22 | - |
| A_RallyRaceLineSelect | Rally race line on/off select. | Page | Menu | - | 10091 | 7 | - |
| A_RareCarDealershipLanding | Rare car dealership landing (x:Class A_RareCarDealershipLanging). | Page | TiledSubMenu | - | 8505 | 6 | - |
| A_RareCarDealershipShop | Rare car dealership shop. | Page | Menu | - | 31474 | 25 | - |
| A_RareCarDealershipVote | Rare car dealership vote. | Page | Menu | - | 47278 | 23 | - |
| A_RecommendedDesigns | Recommended designs / manufacturer colour option. | Page | Menu | - | 23473 | 38 | DarkMode family (13) |
| A_ReplayHud | Replay HUD (DVR controls). | Page | NoAudio | DefaultTransition_0 | 5524 | 11 | - |
| A_Rewind | Rewind overlay (rewinding spinner + button bar). | Page | - | - | 9199 | 17 | - |
| A_RivalsDisciplineSelect | Rivals discipline select. | Page | Menu | - | 9501 | 9 | - |
| A_RivalsLeaderboard | Rivals leaderboard. | Page | Menu | - | 13043 | 7 | - |
| A_RivalsMenu | Rivals tiled menu. | RivalsMenu | TiledSubMenu | - | 7462 | 6 | DarkMode family (13) |
| A_RivalsResultsMenu | Rivals results. | Page | Menu | - | 14727 | 31 | - |
| A_RivalsSelect | Rivals event select. | Page | Menu | - | 45027 | 66 | - |
| A_RouteBlueprintCheckpointEditor | Route blueprint checkpoint editor HUD. | Page | NoAudio | - | 13540 | 22 | - |
| A_RouteBlueprintHud | Route blueprint (route creator / free drive) HUD. | Page | Hud | - | 10960 | 17 | - |
| A_RuleTreeMenu | Rules of play tree editor (EventLab). | Page | Menu | - | 85144 | 119 | - |
| A_SIDIViewCar | Car purchase / view car (x:Class A_SIDIPurchaseCar). | Page | Menu | - | 56033 | 93 | - |
| A_ScreenShadow | Full-screen shadow behind AR UI (FZMaterialPresetScreenShadow, x:Class A_EmptyScene). | Page | - | - | 794 | 0 | - |
| A_SelectUpgradeArea | Upgrade area select. | Page | Menu | LayoutRoot | 7654 | 18 | DarkMode family (13) |
| A_SelectUpgradePart | Upgrade part select. | Page | Menu | - | 78837 | 90 | DarkMode family (13) |
| A_SellSheet | Patch notes / sell sheet. | Page | Menu | LayoutRoot | 34520 | 45 | - |
| A_SeriesChampionsLeaderboardsPopup | Series champions leaderboards popup. | Page | - | - | 8555 | 6 | - |
| A_SeriesIESplash | Series splash for the initial experience. | Page | Menu | FadeOnlyTransition_0 | 1519 | 2 | - |
| A_SettingsPopup | Settings popup (root AuctionStartPopup). | AuctionStartPopup | Popup | LayoutRoot | 9508 | 23 | - |
| A_SkillSelect | Skill picker (blueprints). | Page | Menu | - | 9104 | 10 | - |
| A_SkillTree | Car mastery skill tree. | Page | Menu | - | 68129 | 72 | DarkMode family (13) |
| A_SocialFeed | Social feed. | Page | Menu | ScenePadding | 38313 | 55 | DarkMode family (13) |
| A_Splash | Start screen ("press A", accessibility, boot option list, version text). (checked) | Page | NoAudio | - | 21995 | 14 | VCCC-StartScreenVideo, VCCC-StartScreenVideo-NowPlaying |
| A_StartingGrid | Starting grid list. | Page | Menu | - | 27362 | 50 | - |
| A_StateflowOptionMenu | Car acquired actions menu (x:Class A_CarAquiredActions). | Page | Menu | - | 3719 | 9 | - |
| A_Stats | Player stats. | Page | Menu | ScenePadding | 17890 | 23 | - |
| A_SuperTombola | Super wheelspin. | Page | Menu | LayoutRoot | 17903 | 7 | DarkMode family (13) |
| A_TabBarTestMenu | Debug tab bar test. | Page | - | LayoutRoot | 4150 | 8 | - |
| A_TeamCredits | Team credits roll. | Page | - | LayoutRoot | 9205 | 8 | - |
| A_Telemetry | Telemetry overlay (7 pages: general, friction, suspension, acceleration, tyres, heat, damage). (checked) | TelemetryScene | Hud | FadeOnlyTransition_0 | 164354 | 139 | DarkMode family (13) |
| A_TestMenu | Debug test menu. | Page | - | - | 646 | 0 | - |
| A_ThemeSelect | Theme select. | Page | Menu | - | 1929 | 2 | - |
| A_Tombola | Wheelspin. | Page | Menu | LayoutRoot | 17439 | 7 | DarkMode family (13) |
| A_TreasureCarMenu | Treasure cars menu. | Page | Menu | - | 28972 | 39 | DarkMode family (13) |
| A_TuningOptions | Tuning menu. | TuneMenu | Menu | LayoutRoot | 69053 | 81 | DarkMode family (13) |
| A_UpgradeBasket | Upgrade basket popup. | Page | Popup | LayoutRoot | 23824 | 29 | DarkMode family (13) |
| A_UpgradeCarConfirmPopup | Upgrade confirm popup. | Page | Popup | LayoutRoot | 22793 | 41 | - |
| A_UpgradePresets | Upgrade presets. | Page | Menu | LayoutRoot | 9606 | 16 | - |
| A_Upgrades | Upgrades tiled menu. | Page | TiledSubMenu | - | 9617 | 12 | - |
| A_UserContentEstate | User content: estates. | Page | Menu | - | 13283 | 28 | - |
| A_UserContentGarageLayout | User content: garage layouts. | Page | Menu | - | 13367 | 28 | - |
| A_UserContentPropPrefab | User content: prop prefabs. | Page | Menu | - | 9226 | 17 | - |
| A_UserContentShowroom | Creative Hub showroom. | Page | Menu | - | 38696 | 60 | DarkMode family (13) |
| A_UserPickerPopup | User picker popup. | Page | Menu | LayoutRoot | 15598 | 25 | - |
| A_VideoOptions | Video options. | VideoOptions | Menu | - | 41969 | 74 | - |
| A_VideoPlayer | Full-screen video player. | Page | - | LayoutRoot | 4403 | 2 | - |
| A_ViewAuction | View auction. | Page | Menu | - | 66608 | 103 | - |
| A_ViewCar | View car (empty overlay). | Page | - | - | 1060 | 1 | - |
| A_ViewGarage | View garage (button bar + radio). | Page | - | - | 2068 | 3 | - |
| A_VirtualKeyboardPopup | Virtual keyboard popup. | Page | Popup | LayoutRoot | 3437 | 6 | - |
| A_WaitMessageBox | Wait message box. | Page | Popup | LayoutRoot | 2744 | 5 | - |
| A_WaitMessageBoxNoGlass | Wait message box without glass. | Page | Popup | LayoutRoot | 2767 | 4 | - |
| A_WelcomeToHorizon | Welcome to Horizon title card. | Page | - | - | 2790 | 0 | - |
| A_WelcomeToOnline | Welcome to online title card. | Page | NoAudio_Instant | LayoutRoot | 5550 | 2 | - |
| A_WhatsNew | What's new (series status). | Page | Menu | LayoutRoot | 35038 | 62 | DarkMode family (13) |
| A_WhatsNext | What's next (campaign). | Page | Menu | LayoutRoot | 19201 | 31 | DarkMode family (13) |
| InlineMarkupTest | Debug inline markup test. | Page | - | - | 5442 | 0 | - |
| Loading | Loading screen (9 visual states: initial experience, continue, install, season, FMV...). (checked) | Page | - | - | 33683 | 14 | VCCC-LoadingScreens |
| TextblockTest | Debug text block test. | Page | - | - | 25260 | 29 | - |
| WPF/CinematicsTest | WPF debug: cinematics test. | Page | - | LayoutRoot | 11750 | 19 | - |
| WPF/CrashUploader | WPF: crash uploader page. | Page | - | - | 13671 | 15 | - |
| WPF/MinimalWaitMessageBoxDebug | WPF debug: minimal wait message box. | Page | Popup | LayoutRoot | 2681 | 4 | - |
| WPF/SceneList | WPF debug: scene list. | Page | - | - | 4209 | 7 | - |

## Appendix A: HUD controls (work/stock/UI/Controls)

DataContext `HUDData.Data` = `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`: the control's data object is attached by the game according to the `HUDData.Type` on the instance. `HUDRivalsEverywhereControl`, `HUDSkillControl` and `HUDSkillTokenControl` are `local:HUDControl` roots with `DataContext="{x:Null}"`. Root placement is the default the control gives itself; A_Hud (or another host) may override it on the instance.

| Control | Root | DataContext | Root placement | Lines | Bindings | Visual states | Collapsed | Opacity0 |
|---|---|---|---|---|---|---|---|---|
| ControllerButtonControl | UserControl |  | (none) | 19 | 0 | - | 0 | 0 |
| DVRControls | UserControl |  | (none) | 468 | 27 | - | 4 | 0 |
| HUD321Control | UserControl | HUDData.Data | (none) | 262 | 13 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDActivationControl | UserControl | HUDData.Data | H=Left V=Bottom Margin=0,0,0,507 | 488 | 41 | - | 0 | 1 |
| HUDAnnaControl | UserControl | HUDData.Data | H=Left V=Bottom Margin=-4,0,0,-11 | 1805 | 196 | PART_ShownMinimized, PART_ShownFull, PART_Hidden | 0 | 1 |
| HUDAnnouncementControl | UserControl | HUDData.Data | H=Center V=Top Margin=0,155,0,0 | 161 | 11 | PART_Shown, PART_Hidden | 0 | 1 |
| HUDChallengeControl | UserControl | HUDData.Data | H=Left V=Top Margin=0,0,0,0 | 390 | 52 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDConvertibleControl | UserControl | HUDData.Data | H=Right V=Bottom | 197 | 15 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDCreationInfoControl | UserControl | HUDData.Data | H=Left V=Top Margin=0,23,0,0 | 101 | 2 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDCurrencyAwardControl | UserControl | HUDData.Data | H=Left V=Center Margin=490,0,0,0 | 122 | 7 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDDriveToEventControl | UserControl | HUDData.Data | H=Left V=Top Margin=0,0,0,0 | 123 | 4 | PART_Hidden, PART_Countdown, PART_CountdownWarning | 0 | 0 |
| HUDEliminatorCarGradeControl | UserControl | HUDData.Data | H=Right V=Top | 45 | 3 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDEliminatorProgressControl | UserControl | HUDData.Data | H=Left V=Top | 201 | 27 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDEliminatorUpgradeChoiceControl | UserControl | HUDData.Data | H=Center V=Bottom | 905 | 41 | PART_Hidden, PART_Shown | 0 | 13 |
| HUDFullscreenTitleControl | UserControl | HUDData.Data | H=Center V=Center | 66 | 5 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDHideSeekCompassControl | UserControl | HUDData.Data | H=Center V=Bottom | 481 | 25 | Hidden, Shown | 1 | 0 |
| HUDHideSeekProgressControl | UserControl | HUDData.Data | H=Left V=Top | 226 | 10 | Hidden, Shown | 0 | 1 |
| HUDInfoFeedControl | UserControl | HUDData.Data | H=Left V=Bottom Margin=0,0,0,312 | 147 | 4 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDInstructionControl | UserControl | HUDData.Data | H=Left V=Top | 58 | 5 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDMajorNotificationControl | UserControl | HUDData.Data | V=Top Margin=0,247,0,0 | 394 | 28 | PART_Hidden, PART_Shown | 0 | 1 |
| HUDMiniLeaderboardControl | UserControl | HUDData.Data | H=Right V=Top Margin=0,0,0,0 | 1692 | 247 | PART_Hidden, PART_Shown | 4 | 0 |
| HUDMinorNotificationControl | UserControl | HUDData.Data | V=Bottom Margin=0,0,0,0 | 744 | 33 | PART_Hidden, PART_Shown, PART_Shown_E3 | 1 | 3 |
| HUDNetworkStatusControl | UserControl | HUDData.Data | H=Center V=Top Margin=0,13,0,0 | 180 | 10 | PART_Hidden, PART_RaceStarting, PART_ActionForbidden, PART_LeaderChange, PART_PlayerLeft, PART_PlayerJoined, PART_PlayerJoining, PART_ConvoySynchronizing, PART_OnlyPlayerPrompt, PART_MatchMakingComplete, PART_MatchMakingProgress, PART_EventProgress, PART_BucketListWaitPlayer, PART_BucketListStarted, PART_BucketListEnded, PART_LatencyWarning, PART_PartyStatus, PART_ScheduledEventSignup, PART_ScheduledEventCountdown, PART_EliminatorPlayerEliminated, PART_EliminatorActivityNotice, PART_QuickChatPartyState | 0 | 1 |
| HUDPressButtonControl | UserControl | HUDData.Data | H=Center V=Bottom Margin=0,0,0,14 | 196 | 25 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDProximityBlindspotControl | UserControl | HUDData.Data | H=Stretch V=Stretch | 128 | 12 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDProximityRadarControl | UserControl | HUDData.Data | H=Stretch V=Stretch | 74 | 7 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDRaceFinishCountdownControl | UserControl | HUDData.Data | H=Center V=Bottom Margin=0,0,0,29 | 93 | 3 | PART_Hidden, PART_Countdown, PART_CountdownWarning | 0 | 1 |
| HUDRaceProgressControl | UserControl | HUDData.Data | H=Left V=Top | 187 | 21 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDRaceVersusControl | UserControl | HUDData.Data | H=Center V=Center Margin=0,0,0,0 | 477 | 20 | PART_Hidden, PART_Shown | 0 | 5 |
| HUDRadioControl | UserControl | HUDData.Data | H=Left V=Bottom Margin=0,0,0,351 | 304 | 38 | PART_Hidden, PART_Shown | 0 | 1 |
| HUDRewardRevealsControl | UserControl | HUDData.Data | H=Right V=Center Margin=0,0,0,0 | 1321 | 92 | PART_Hidden, PART_Shown | 0 | 29 |
| HUDRivalsEverywhereControl | local:HUDControl | {x:Null} | V=Bottom Margin=0,0,0,0 | 3798 | 37 | PART_Hidden, PART_Hidden_Incomplete, PART_Failed, PART_ScoreScreen, PART_NewPersonalBest, PART_NewMedalEarned, PART_NewGoldMedalEarned, PART_NewSeasonalMedalEarned, PART_MedalEarned, PART_TargetToNextMedal, PART_RivalComparisonGood, PART_RivalComparisonBad, PART_RivalComparisonBeat, PART_RivalComparisonTie, PART_GlobalPosition, PART_SplitGood, PART_SplitBad, PART_SplitDragMeetsHold, PART_FinalScoreScreen, PART_TextDisplay | 11 | 9 |
| HUDSkillControl | local:HUDControl | {x:Null} | H=Center V=Top Margin=0, 80, 0, 0 | 1324 | 26 | PART_Hidden, PART_SkillNewA, PART_SkillNewB, PART_SkillExpiringA, PART_SkillExpiringB, PART_HideA, PART_HideB, PART_ChainCompleted, PART_ChainCancelled | 0 | 4 |
| HUDSkillSongControl | UserControl | HUDData.Data | H=Center V=Top Margin=0,-6,0,0 | 200 | 5 | PART_Hidden, PART_Shown | 1 | 1 |
| HUDSkillTokenControl | local:HUDControl | {x:Null} | H=Center V=Top Margin=0,37,0,0 | 652 | 1 | PART_Hidden, PART_CountPoints, PART_AwardToken, PART_CountTokens, PART_Finished | 0 | 5 |
| HUDSpeedometerControl | UserControl | HUDData.Data | H=Right V=Bottom | 2625 | 465 | PART_Hidden, PART_Shown | 16 | 0 |
| HUDStagedAmbientEventControl | UserControl | HUDData.Data | (none) | 363 | 14 | PART_Hidden, PART_Shown | 0 | 4 |
| HUDStuntPartyProgressControl | UserControl | HUDData.Data | V=Bottom Margin=0,0,0,0 | 587 | 19 | PART_Hidden, PART_Shown | 0 | 4 |
| HUDTestDriveTimeLeftControl | UserControl | HUDData.Data | H=Center V=Top Margin=0,0,0,0 | 139 | 4 | PART_Hidden, PART_Shown | 0 | 1 |
| HUDWaitSpinnerControl | UserControl | HUDData.Data | (none) | 81 | 1 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDWarningToastControl | UserControl | HUDData.Data | H=Center V=Top Margin=0,23,0,0 | 162 | 8 | PART_Hidden, PART_Shown | 0 | 0 |
| HUDWrongWayControl | UserControl | HUDData.Data | (none) | 52 | 1 | PART_Hidden, PART_Shown | 0 | 0 |
| NetworkCountdownControl | UserControl |  | (none) | 14 | 2 | - | 0 | 0 |
| NotificationPopupControl | UserControl | HUDData.Data | (none) | 851 | 112 | - | 0 | 0 |
| PlayerListControl | UserControl |  | (none) | 11 | 0 | - | 0 | 0 |
| TestControl | UserControl |  | Width=169.5 Height=155 | 15 | 0 | - | 0 | 0 |

### Data paths per control (DataContext source)

- **DVRControls** (0 data paths): other sources: `ShowCameraGroups [Ancestor=local:DVRControls]`
- **HUD321Control** (3 data paths): `Active`, `CountdownValue`, `Text`; other sources: `LangStr [Source=PART_UISceneContext]`
- **HUDActivationControl** (9 data paths): `ActivateCommand`, `ActivateCommand.Enabled`, `AugmentedRealityData`, `AugmentedRealityData.ObjectType`, `CanUseLockIcon`, `HeaderText`, `InstructionText`, `NameLine1Text`, `NameLine2Text`; other sources: `Color [Ancestor=local:FZTextBlock]`, `LangStr [Source=PART_UISceneContext]`
- **HUDAnnaControl** (48 data paths): `AnnaItemActivationCommand`, `AnnaRootCommand`, `AnnaRootCommand.Enabled`, `CancelAutoDriveInputState`, `CarClass`, `CarPI`, `CarShortName`, `ChatCooldown`, `Command`, `CommandsSource`, `DestinationDistance`, `EnteredRegionName`, `HasPage`, `Header`, `HistoryList`, `IsActive`, `IsAnnaAvailable`, `IsAnnaVisible`, `IsAutoDrive`, `IsDynamicOption`, `IsEnteredNewRegion`, `IsLocked`, `IsMapVisible`, `IsMoving`, `IsNewDQCNotificationVisible`, `IsQuickChatAvailable`, `IsQuickChatVisible`, `IsSelected`, `IsSystemMessage`, `MapViewContextDataSource`, `MaskImageSource`, `MaxHistoryItemCount`, `Message`, `NewDQC`, `OptionsList`, `OptionsList.Count`, `OutlineImageSource`, `QuickChatCommand`, `QuickChatCommand.Enabled`, `RelativeXOffset`, `RelativeYOffset`, `ScreenReaderName`, `Source`, `UserProfile.FormattedGamertag`, `UserProfile.IsLocalPlayer`, `Vibration.OffsetAngle`, `Vibration.OffsetX`, `Vibration.OffsetY`; other sources: `(local:BindingProxy.A) [Ancestor=local:FZMaterial]`, `(local:BindingProxy.B) [Ancestor=local:FZMaterial]`, `CanShowDestination [Ancestor=local:HUDAnnaControl]`, `DataContext.IsMapVisible [Ancestor=local:CommonListBox]`, `DataContext.IsMapVisible [Ancestor=local:HUDAnnaControl]`, `DataContext.OptionsList.Count [Ancestor=local:HUDAnnaControl]`, `ElementToTrack [Ancestor=local:HUDAnnaControl]`, `IsControllerActiveInput [Ancestor=Page]`, `Items.Count [Ancestor=local:CommonListBox]`
- **HUDAnnouncementControl** (5 data paths): `BottomText`, `MainTitle`, `TopHighlightText`, `TopImagePath`, `TopText`
- **HUDChallengeControl** (23 data paths): `ChallengeObjective`, `ChallengeText`, `ChallengeTitle`, `ChallengeType`, `Current.FormattedValue`, `Current.Label`, `Damage.Label`, `Damage.Value`, `FormattedValue`, `IsStuntParty`, `Label`, `MiniMissionTimeRemaining`, `SecondaryProgressCurrent`, `SecondaryProgressTarget`, `SecondaryProgressUnits`, `ShowCurrent`, `ShowMiniMissionItem`, `ShowTarget`, `ShowTimeRemaining`, `StandaloneChallenges`, `Target.FormattedValue`, `Target.Label`, `TimeRemaining`; other sources: `ChallengeType [Ancestor=UserControl]`, `DataContext.ChallengeType [Ancestor=UserControl]`, `DataContext.IsStuntParty [Ancestor=UserControl]`, `SceneEnum [Ancestor=Page]`
- **HUDConvertibleControl** (6 data paths): `CanStartAnimation`, `ConvertibleState`, `ConvertibleTriggerCommand`, `IsConvertibleVisible`, `StateName1`, `StateName2`
- **HUDCreationInfoControl** (1 data paths): `ActivateCommand`
- **HUDCurrencyAwardControl** (4 data paths): `Earned`, `ReasonString`, `Type`, `XAMLHUDColorType`
- **HUDDriveToEventControl** (3 data paths): `InstructionText`, `ShowTime`, `Time`
- **HUDEliminatorCarGradeControl** (2 data paths): `EliminatorCarInfo`, `TopString`
- **HUDEliminatorProgressControl** (8 data paths): `EliminatorPhase`, `Enabled`, `Items`, `Label`, `Progress`, `TimeOut`, `Units`, `Value`
- **HUDEliminatorUpgradeChoiceControl** (15 data paths): `ActivateChoiceCommand`, `CarDisplayName`, `CarGrade`, `CarInfo`, `CarInfo.CarGrade`, `DownChoice`, `DownChoice.ActivateChoiceCommand`, `LeftChoice`, `LeftChoice.ActivateChoiceCommand`, `LeftChoice.CarInfo`, `RemainingTimeRatio`, `RightChoice`, `RightChoice.ActivateChoiceCommand`, `RightChoice.CarInfo`, `ShouldShowAsDpad`
- **HUDFullscreenTitleControl** (2 data paths): `SubTitle`, `Title`
- **HUDHideSeekCompassControl** (9 data paths): `Angle`, `CompassBlockedRemainingTime`, `CompassRatio`, `CompassState`, `HiderDetection`, `HiderDetectionAnimationState`, `HiderProgressToGoal`, `IsLocalPlayerHider`, `IsTargetZoneLocked`; other sources: `(local:BindingProxy.A) [Ancestor=local:HUDHideSeekCompassControl]`, `A [Source=A_GlobalStorageValue_SubtitlesHeight_BlendValue]`
- **HUDHideSeekProgressControl** (6 data paths): `CountdownActive`, `CountdownRemainingTimeString`, `IsLocalPlayerHider`, `IsTargetZoneLocked`, `RechargingRatio`, `RemainingTime`
- **HUDInfoFeedControl** (2 data paths): `ActiveCollection`, `Message`
- **HUDInstructionControl** (3 data paths): `ActivateCommand`, `Maintext`, `Subtext`; other sources: `ResizedCapHeight [Ancestor=FZTextBlock]`
- **HUDMajorNotificationControl** (9 data paths): `ActivateCommand`, `Countdown`, `IsActivatable`, `IsCountdown`, `Maintext`, `OptionalInput`, `ShowAsLarge`, `Subtext`, `TexturePath`; other sources: `LangStr [Source=PART_UISceneContext]`
- **HUDMiniLeaderboardControl** (53 data paths): `BucketExpired`, `DisplayMode`, `HasNetworkWarning`, `InEvent`, `IsConnecting`, `IsFlagColour0`, `IsFlagColour1`, `IsFlagColour2`, `IsFlagColour3`, `IsFlagColour4`, `IsInPartyWithLocalPlayer`, `IsInfected`, `IsIt`, `IsLeader`, `IsLocalPlayer`, `IsStillInGame`, `IsSurvivorTeam`, `IsTeamRace`, `IsVisible`, `Items`, `Items.Count`, `MemberDisplayCount`, `ParticipantCount`, `Place`, `PlayerBucketExpiryRatio`, `PlayerBucketExpiryTimeRemaining`, `PlayerPosition`, `PopulatedTeamCount`, `RichPresenceIcon`, `RichPresenceIconOverride`, `Score`, `ShouldHideIfOnlyLocalPlayer`, `ShouldHideIfOnlyOnePopulatedTeam`, `ShowOnlyPlayerPosition`, `ShowScore`, `ShowSeparator`, `ShowSplit`, `Split`, `TeamDisplayMode`, `TeamID`, `TeamLeftScore`, `TeamRightScore`, `TeamScores`, `TeamScores.AnyTeamMembersStillInGame`, `TeamScores.AttackingTeam`, `TeamScores.CurrentRound`, `TeamScores.TeamLeftScore`, `TeamScores.TeamRightScore`, `TimeRatio`, `TimeRemaining`, `TotalScore`, `UserProfile.BadgeId`, `UserProfile.FormattedGamertag`; other sources: `(local:BindingProxy.A) [Ancestor=Slider]`, `DataContext.RaceModeTemplateName [Ancestor=local:CommonListBox]`, `Tag [Ancestor=Slider]`, `Visibility [Ancestor=local:CommonListBox]`
- **HUDMinorNotificationControl** (12 data paths): `ActivateCommand`, `CustomNotificationData.FlagId`, `CustomNotificationData.ForzathonSeasonString`, `CustomNotificationData.IsFirstTeam`, `CustomNotificationData.IsTeam`, `CustomNotificationData.Season`, `CustomNotificationData.TeamId`, `CustomNotificationData.UIReference`, `IsActivatable`, `Maintext`, `NotificationType`, `Subtext`
- **HUDNetworkStatusControl** (5 data paths): `HasLatencyIcon`, `SubText`, `SubtextScreenReader`, `Text`, `TextScreenReader`
- **HUDPressButtonControl** (6 data paths): `ActivateCommand`, `Input`, `LeftText`, `RightText`, `TopIconBackgroundPath`, `TopIconPath`; other sources: `IsControllerActiveInput [Ancestor=Page]`
- **HUDProximityBlindspotControl** (8 data paths): `BlindFront`, `BlindLeft`, `BlindRear`, `BlindRight`, `LocationX`, `LocationY`, `RadarBackgroundOpacity`, `Theme`
- **HUDProximityRadarControl** (6 data paths): `CarOpacity`, `LocationX`, `LocationY`, `ProximityCarType`, `RadarCarRotation`, `RadarItems`
- **HUDRaceFinishCountdownControl** (2 data paths): `Text`, `Time`
- **HUDRaceProgressControl** (13 data paths): `CurrentLap`, `CustomItems`, `HighlightValue`, `IsDirty`, `IsVisible`, `Items`, `Label`, `NumLaps`, `Progress`, `RaceProgressType`, `RaceSplitGateState`, `Units`, `Value`
- **HUDRaceVersusControl** (7 data paths): `CarDisplayName`, `CarGrade`, `CarInfo`, `LeftPlayer`, `RightPlayer`, `TextureContextFilter`, `UserProfile.FormattedGamertag`; other sources: `(local:BindingProxy.A) [Ancestor=local:FZMaterial]`
- **HUDRadioControl** (9 data paths): `ArtistName`, `ErrorMessage`, `ErrorTitle`, `HasChangedStation`, `IsLoading`, `IsSkillSong`, `ShouldDisplayError`, `StationName`, `TrackName`; other sources: `HorizontalAlignment [Ancestor=UserControl]`, `IsInitialized [Ancestor=Page]`
- **HUDRewardRevealsControl** (29 data paths): `Amount`, `Credits`, `CurrentProgression.BarTicker.TickerValue`, `CurrentProgression.BlockedText`, `CurrentProgression.FromAmount`, `CurrentProgression.FromUserProfile`, `CurrentProgression.Id`, `CurrentProgression.LevelUpType`, `CurrentProgression.MaxAmount`, `CurrentProgression.MinAmount`, `CurrentProgression.ToUserProfile`, `CurrentReward.Granted`, `CurrentReward.Reward.RewardType`, `Discoveries`, `DiscoveryCampaign`, `FestivalCampaign`, `HorizonOpenXP`, `IconPath`, `IsComplete`, `IsRevealed`, `RequiredSlots`, `ShowTick`, `Subtitle`, `Title`, `TotalTicker.TargetTickerValue`, `TotalTicker.TickerValue`, `Winnings`, `WinningsScrollOffset`, `XP`; other sources: `(BlendValue.Output) [Ancestor=FrameworkElement]`, `DataContext.ActivateCommand [Ancestor=UserControl]`, `DataContext.ActivateCommand.Enabled [Ancestor=UserControl]`, `Tag [Ancestor=Control]`, `Tag [Ancestor=ItemsControl]`, `UserProfile.XP [Source=PART_UIPlayerData]`
- **HUDRivalsEverywhereControl** (1 data paths): `ActivateCommand`; other sources: `Color [Ancestor=FZTextBlock]`, `Effect [Ancestor=FZTextBlock]`, `LangStr [Source=PART_UISceneContext]`, `ResizedCapHeight [Ancestor=FZTextBlock]`
- **HUDSkillControl** (0 data paths): other sources: `ActiveTrack [Ancestor=Page]`, `Tag.Skill [Ancestor=FZMaterial]`, `Tag.SkillScore [Ancestor=FZMaterial]`, `Tag.SkillStyle [Ancestor=FZMaterial]`, `Tag.SkillType [Ancestor=FZMaterial]`
- **HUDSkillSongControl** (2 data paths): `CompletionPercent`, `RemainingTime`; other sources: `IsInitialized [Ancestor=Page]`
- **HUDSkillTokenControl** (0 data paths): other sources: `ActiveTrack [Ancestor=Page]`
- **HUDSpeedometerControl** (86 data paths): `ABSAngle`, `AreHeadlightsOn`, `GaugeLargeDashAmount`, `GaugeRedlineAmount`, `GaugeSmallDashAmount`, `Gear`, `GearGaugeState`, `GearNext`, `GearPrevious`, `IsABSAvailable`, `IsABSOn`, `IsLCAvailable`, `IsLCOn`, `IsLit`, `IsRedline`, `IsSTMAvailable`, `IsSTMOn`, `IsShiftLightOn`, `IsTCRAvailable`, `IsTCROn`, `IsUsingMPH`, `IsVisible`, `LCAngle`, `NeedleAngle`, `NeedleBlur`, `Number`, `PowerBarVisible`, `PowerFillAmount`, `RPMGaugeNumbers[0]`, `RPMGaugeNumbers[10]`, `RPMGaugeNumbers[11]`, `RPMGaugeNumbers[12]`, `RPMGaugeNumbers[13]`, `RPMGaugeNumbers[14]`, `RPMGaugeNumbers[15]`, `RPMGaugeNumbers[16]`, `RPMGaugeNumbers[17]`, `RPMGaugeNumbers[18]`, `RPMGaugeNumbers[19]`, `RPMGaugeNumbers[1]`, `RPMGaugeNumbers[20]`, `RPMGaugeNumbers[21]`, `RPMGaugeNumbers[22]`, `RPMGaugeNumbers[23]`, `RPMGaugeNumbers[24]`, `RPMGaugeNumbers[25]`, `RPMGaugeNumbers[26]`, `RPMGaugeNumbers[27]`, `RPMGaugeNumbers[28]`, `RPMGaugeNumbers[29]`, `RPMGaugeNumbers[2]`, `RPMGaugeNumbers[30]`, `RPMGaugeNumbers[3]`, `RPMGaugeNumbers[4]`, `RPMGaugeNumbers[5]`, `RPMGaugeNumbers[6]`, `RPMGaugeNumbers[7]`, `RPMGaugeNumbers[8]`, `RPMGaugeNumbers[9]`, `RegenBarVisible`, `RegenFillAmount`, `RegenPowerRatio`, `STMAngle`, `SpeedDigitHundred`, `SpeedDigitOne`, `SpeedDigitTen`, `SpeedLessHundred`, `SpeedLessOrEqualOne`, `SpeedLessTen`, `SpeedoDialNumbers[0]`, `SpeedoDialNumbers[1]`, `SpeedoDialNumbers[2]`, `SpeedoDialNumbers[3]`, `SpeedoDialNumbers[4]`, `SpeedoDialNumbers[5]`, `SpeedoDialNumbers[6]`, `SpeedoDialNumbers[7]`, `SpeedoDialNumbers[8]`, `SpeedometerOption`, `TCRAngle`, `UseDriveFor1`, `Vibration.OffsetAngle`, `Vibration.OffsetX`, `Vibration.OffsetY`, `XPos`, `YPos`; other sources: `SpeedometerOption [Source=PART_UISceneContext]`
- **HUDStagedAmbientEventControl** (8 data paths): `EventMode`, `LevelText`, `StageCount`, `StageIndex`, `StageProgress`, `StageText`, `TitleText`, `UsesStages`
- **HUDStuntPartyProgressControl** (4 data paths): `ChallengeType`, `CurrentScore`, `IsLocalPlayerContribution`, `TargetScore`
- **HUDTestDriveTimeLeftControl** (2 data paths): `SubText`, `Text`
- **HUDWarningToastControl** (7 data paths): `Categories`, `HasListMarker`, `Items`, `Items.Count`, `Text`, `Title`, `ToastType`
- **NotificationPopupControl** (41 data paths): `AcceptedText`, `ActivateCommand`, `ActivateDescription`, `BottomText`, `CanBeActivated`, `Countdown`, `InputBlockedText`, `InputDisplayOverride`, `IsBucketListEvent`, `IsChallenge`, `IsConvoy`, `IsDeepLink`, `IsDrivatar`, `IsEliminator`, `IsEventInvitation`, `IsHorizonChaseHelicopter`, `IsHorizonPlay`, `IsInfectedEvent`, `IsInputBlocked`, `IsKingEvent`, `IsNetworkIssue`, `IsRaceEvent`, `IsSeasonal`, `IsStuntParty`, `IsSyncIssue`, `IsSyncing`, `PlayerHasAccepted`, `Season`, `Show`, `ShowCountdown`, `ShowGamerpic`, `ShowSpinner`, `Title`, `TitleScreenReader`, `TopText`, `UnsupportedAutoDriveMessage`, `UserProfile`, `UserProfile.FormattedGamertag`, `XAMLCarRestrictions.CarClassRestriction`, `XAMLCarRestrictions.CarPIMaxRestriction`, `XAMLCarRestrictions.CarPIMinRestriction`; other sources: `A [Source=A_GlobalStorageValue_NotificationPopupHeight]`, `LangStr [Source=PART_UISceneContext]`

`HUDNetworkStatusControl.xaml` has 22 visual states named after network statuses (`PART_RaceStarting`, `PART_PlayerLeft`, `PART_PlayerJoined`, `PART_LatencyWarning`, `PART_ConvoySynchronizing`, `PART_QuickChatPartyState`, ...), which matches the `HUDStatusNetwork*` ids in HUDPriorities.xml that no XAML names as a `HUDData.Type` (inferred: one control renders all of them). `NotificationPopupControl.xaml` switches its look through flags on its data (`IsConvoy`, `IsStuntParty`, `IsEliminator`, `IsSeasonal`, `IsChallenge`, `IsEventInvitation`, `IsSyncIssue`, `IsNetworkIssue`, `IsDeepLink`, `IsDrivatar`, ... L35-372) rather than by status type.

## Appendix B: HUDData.Type cross-index

44 status types are named in XAML (`HUDData.Type="..."` across every `.xaml`).

| HUDData.Type | Hosting scenes | In HUDPriorities.xml |
|---|---|---|
| HUDStatus321 | A_NotificationLayer | yes |
| HUDStatusActivateBlocker | A_CarMeetsHud, A_CopterHud, A_Hud | yes |
| HUDStatusActivation | A_Hud | yes |
| HUDStatusAnna | A_BucketListChallengeCreationHud, A_CarMeetsHud, A_CopterHud, A_Hud, A_PropPlacementHud, A_RouteBlueprintCheckpointEditor, A_RouteBlueprintHud | yes |
| HUDStatusAnnouncement | A_CopterHud, A_Hud | yes |
| HUDStatusChallenge | A_BucketListChallengeCreationHud, A_Hud | yes |
| HUDStatusConvertible | A_Hud | yes |
| HUDStatusCreationInfo | A_Hud, A_PropPlacementHud | yes |
| HUDStatusCurrencyAward | A_Hud | yes |
| HUDStatusDummyEliminatorAnnouncement | A_Hud | yes |
| HUDStatusDummyNotInHUD | A_Hud | yes |
| HUDStatusEliminatorCarGrade | A_Hud | yes |
| HUDStatusEliminatorProgress | A_Hud | yes |
| HUDStatusEliminatorUpgradeChoiceBase | A_Hud | no |
| HUDStatusFullscreenTitle | A_NotificationLayer | yes |
| HUDStatusHideSeekCompass | A_Hud | yes |
| HUDStatusHideSeekProgress | A_Hud | yes |
| HUDStatusInfoFeed | A_BucketListChallengeCreationHud, A_Hud | yes |
| HUDStatusInstruction | A_Hud | yes |
| HUDStatusMajorNotification | A_BucketListChallengeCreationHud, A_CopterHud, A_Hud, A_PropPlacementHud | yes |
| HUDStatusMiniLeaderboard | A_CarMeetsHud, A_CopterHud, A_Hud, A_PropPlacementHud, A_RouteBlueprintHud | yes |
| HUDStatusMinorNotification | A_BucketListChallengeCreationHud, A_CarMeetsHud, A_CopterHud, A_Hud | yes |
| HUDStatusNetworkRoadTripDestinationDrive | A_Hud | yes |
| HUDStatusNetworkStatus | A_BucketListChallengeCreationHud, A_CarMeetsHud, A_CopterHud, A_Hud, A_PropPlacementHud, A_RouteBlueprintHud | no |
| HUDStatusNotificationPopup | A_NotificationLayer | no |
| HUDStatusPressButton | A_BucketListChallengeCreationHud, A_Hud, A_PropPlacementHud, A_RouteBlueprintCheckpointEditor, A_RouteBlueprintHud | yes |
| HUDStatusProximityBlindspot | A_Hud | yes |
| HUDStatusProximityRadar | A_Hud | yes |
| HUDStatusRaceCountdown | A_Hud, A_NotificationLayer | yes |
| HUDStatusRaceProgress | A_Hud | yes |
| HUDStatusRaceVersus | A_Hud | yes |
| HUDStatusRadio | A_BucketListChallengeCreationHud, A_CarMeetsHud, A_CopterHud, A_Hud, A_RouteBlueprintHud, A_ViewGarage | yes |
| HUDStatusRewardReveals | A_CopterHud, A_Hud | yes |
| HUDStatusRivalsEverywhere | A_BucketListChallengeCreationHud, A_Hud | yes |
| HUDStatusSkill | A_BucketListChallengeCreationHud, A_Hud | yes |
| HUDStatusSkillSong | A_BucketListChallengeCreationHud, A_Hud | yes |
| HUDStatusSkillToken | A_BucketListChallengeCreationHud, A_Hud | yes |
| HUDStatusSpeedometer | A_BucketListChallengeCreationHud, A_Hud, A_RouteBlueprintHud | yes |
| HUDStatusStagedAmbientEvent | A_Hud | yes |
| HUDStatusStuntPartyProgress | A_Hud | yes |
| HUDStatusTestDriveTimeLeft | A_Hud | yes |
| HUDStatusWaitSpinner | A_BucketListChallengeCreationHud, A_CarMeetsHud, A_CopterHud, A_Hud, A_RouteBlueprintHud | yes |
| HUDStatusWarningToast | A_PropPlacementHud, A_RouteBlueprintCheckpointEditor, A_RouteBlueprintHud | yes |
| HUDStatusWrongWay | A_BucketListChallengeCreationHud, A_Hud | yes |

Statuses in HUDPriorities.xml that no XAML names as a `HUDData.Type` (rendered by a shared control, by AR bundles or by code): 76 statuses: `HUDPriorityStuntPartySignup`, `HUDStatusARRaceEncounterActivation`, `HUDStatusAuctionNotification`, `HUDStatusAutoDriveInactivityWarning`, `HUDStatusCeasedEarningRewardsWarning`, `HUDStatusChallengeObjectives`, `HUDStatusChevrons`, `HUDStatusCountdownNotification`, `HUDStatusCreationInfo_Activatable`, `HUDStatusCurrencyAward_HiPri`, `HUDStatusDisconnectedNotification`, `HUDStatusDragRaceLights`, `HUDStatusDummyHideSeekAnnouncement`, `HUDStatusEliminatorAREncounterActivation`, `HUDStatusEliminatorActivityNotice`, `HUDStatusEliminatorChallenge`, `HUDStatusEliminatorPlayerEliminated`, `HUDStatusEliminatorUpgradeChoice`, `HUDStatusEliminatorUpgradeLoot`, `HUDStatusHorizonChaseKickoff`, `HUDStatusInactivityWarning`, `HUDStatusMajorNotificationHeadToHead`, `HUDStatusMatchmakingNotification`, `HUDStatusMinorNotificationForzathon`, `HUDStatusMinorNotificationInRace`, `HUDStatusNetworkActionForbidden`, `HUDStatusNetworkBucketListWaitPlayer`, `HUDStatusNetworkConvoySynchronizing`, `HUDStatusNetworkEventProgress`, `HUDStatusNetworkLatencyWarning`, `HUDStatusNetworkLeaderChange`, `HUDStatusNetworkLifeMigration`, `HUDStatusNetworkMatchMakingComplete`, `HUDStatusNetworkMatchMakingProgress`, `HUDStatusNetworkOnlyPlayerPrompt`, `HUDStatusNetworkPartyStatus`, `HUDStatusNetworkPartyStatusPrompt`, `HUDStatusNetworkPlayerJoined`, `HUDStatusNetworkPlayerJoining`, `HUDStatusNetworkPlayerLeft`, `HUDStatusNetworkRaceStarting`, `HUDStatusPartyLeaderActionPrompt`, `HUDStatusPartyNotification`, `HUDStatusPauseBlockedMinorNotification`, `HUDStatusPlayerList`, `HUDStatusPopupAvailableHorizonArcadeEvent`, `HUDStatusPopupColabEnded`, `HUDStatusPopupConnectionPreference`, `HUDStatusPopupConvoyInvite`, `HUDStatusPopupDeepLink`, `HUDStatusPopupEventInvite`, `HUDStatusPopupFriendRequest`, `HUDStatusPopupGroupFormConvoy`, `HUDStatusPopupHeadToHead`, `HUDStatusPopupHorizonTour`, `HUDStatusPopupLeftConvoyOnEstateEntry`, `HUDStatusPopupSessionInvite`, `HUDStatusPopupSynchronization`, `HUDStatusPressButtonStack`, `HUDStatusQuickChatPartyState`, `HUDStatusResetCarPosPrompt`, `HUDStatusReticle`, `HUDStatusRivalsEverywhereAmbient`, `HUDStatusRivalsEverywhereParking`, `HUDStatusRoadTripEventStarting`, `HUDStatusScheduledEvent`, `HUDStatusScheduledEventConfirmation`, `HUDStatusScheduledEventSignup`, `HUDStatusSeasonCountdown`, `HUDStatusSeasonCountdown_Activatable`, `HUDStatusStuntParty`, `HUDStatusSyncIssue`, `HUDStatusSystemWarning`, `HUDStatusTutorialInRace`, `HUDStatusTutorialPrompt`, `HUDStatusWarningToastEstateTutorial`

`HUDStatusEliminatorUpgradeChoiceBase`, `HUDStatusNetworkStatus` and `HUDStatusNotificationPopup` are named in XAML but not in HUDPriorities.xml.

## Fact-check notes

Re-checked against `work/stock/UI` (extracted `media/UI.zip`), the texture zips under `media/UI/textures/` and `mods/` in this repository. About 60 claims were re-verified directly, among them: every control root placement in the A_Hud table (19 control files read), the A_Hud structure, bindings, race-border storyboard (L17-47: To 0, begin 0.4 s, 0.75 s; exit To 1, begin 0.1 s, 0.1 s, FillBehavior Stop) and the radar converters (RightTop maps to Right/Bottom, L57/L66); the 13 DarkMode-family `A_Hud.xaml` overrides; HUDPriorities.xml (7 bundles, 32 priorities with the listed entry counts and lines, 169 status entries, 117 unique ids, `<statud>` at L45/L84, `priority_group` at L59-63 and L200-204); 44 `HUDData.Type` values in XAML, 76 priority statuses with no XAML host and the 3 XAML-only types; the 11 transition presets and their lines, the 8 scenes using `_Hud`; App.xaml/AnthemApp.xaml page styles; the LayoutRoot override table; A_HUDOptions safe-frame sliders (max 0.69 / 0.25, SmallChange 0.015, tick 0.025); the AR storyboard keys and the AR_HideSeekPickupActivation / AR_LootActivation near-copy (same `x:Class`; differences are the `PART_` prefix, the hider colour converter, pickup-type name and localized line spacing); AR_Checkpoint `A_Style_HideWhenIsClose` (L59-77, used L316) and AR_FlagRush `A_Style_HideWhenClose` (L104-119, `ConverterParameter=50`, used L349); `SpatialStalk` in exactly 5 AR scenes; A_NotificationLayer placements (popup 0,43; 3-2-1 0,300; countdown StackPanel 0,0,0,128 with a 64-unit IsE3 spacer; subtitles width 1000 at 0,0,0,50; 15 watermark copies at CapHeight 120 rotated -30, Opacity 0.2; build info Opacity 0.8 at 12,12 bottom-left), please-wait offsets -305/-152/-40/0 (storyboards L457/L477/L497/L517), sign-language sizes 400/500/600 and backgrounds 428x430/528x530/628x630; A_Telemetry panel lines, Margin 72,215,82,132, 12 `_SBC` controllers, 4 friction renderers, 8 visual states; Loading.xaml layout (fill #000000 L15, both 692-tall clipped Decorators); A_Splash layout values (logo width 348 = `A_Double_LogoWidth` L167, pill #45000000 L192); A_PauseMenu tile placements (re-extracted for all `PART_Button_*`); Shared_Hud spacer and wait-spinner styles; A_ChatLog 350x225; A_ScreenShadow preset values; alternate-HUD Anna/Radio wrapper margins; world-page sizes (Gantry 1920x540, Hall of Fame 200x540, in-world leaderboard Grid 1280x720 at L298).

Corrections made in place:
- Byte sizes are LF-normalised character counts, not on-disk sizes (added to "Sources and method").
- `Global_Sizes.xaml` line numbers were one low for most keys: scene size L55-56, `A_Style_ScreenSize` L60-63, LayoutRoot ends L85, paddings L88-91, padding border styles L93-117.
- `HUDProximityBlindspotControl.xaml` does not bind `SafeFrameMargin`: the only occurrence (L66) is inside an XML comment.
- A_HUDOptions L27 is a commented-out Speedometer `TileMenuDataItem`, not a spinner (the spinner is L198).
- HUDPriorities.xml: "first listed wins" is now marked as inferred from the comment's example; the comment says "the launcher", not "developer launcher".
- AR_OpponentLabel: `DepthTest` is bound on four presets (L495, L504, L514, L520), not three.
- A_PauseMenu: `H_Template_WorldMapTile` spans L76-153 (was L77-140); tab video sources carry the `game:` prefix; the 5x8 definitions are local to each scope and the tile grid is 1440x576 (288x72 per cell); `PART_Button_Campaign_Settings` RowSpan is 4/3/2 from its element style (was 1); the table lacked `PART_Button_MyHorizon_MessageCenter` and `PART_Button_Store_Upsell` (both non-`FZButton` tile types); map-tile distance values added (650 default, 400 for ExpansionTwo).
- Shared binding sources: `PART_UISceneContext` path counts were wrong or incomplete (missing IsInPlayerHouse 7, IsE3Sled 1; InSplash is 4, not 1; IsPC and IsPlayFabInProcUploadingOnly counts included a commented-out tile). Added `A_RouteBlueprintCheckpointEditor` as a reader of the popup-height proxy. The "only stock mechanism" sentence is now marked inferred.
- A_Splash `PART_List` start tag is L303 (L304 is its `x:Name` line).
- Added: texture `.png` paths resolve to `.swatchbin` entries in `media/UI/textures/*.zip`; every VCCC-Minimap variant's complete `UI.zip` also contains the stock scenes.

Opportunity review (the list handed in with this page):
- Full-screen loading video: already done in this repository. `VCCC-LoadingScreens`'s `Loading.xaml` has no `Height="692"` and no LayoutRoot wrapper on either background (L379, L725). Note for any future edit: setting `Height="1080"` alone would not reach the side bands on a wider-than-16:9 screen, because the Decorator stays inside a LayoutRoot box (1920x1080 scaled and centred); only removing the wrapper fills the screen.
- Pause-menu map tile camera: lines and values confirmed (L364-375; distance converter L56-59). Medium confidence stands: whether `MapViewControllerTracking` honours non-zero elevation on this tile is unverified.
- Rearranging pause tiles: placements are plain attributes, and the navigation manager reads the grid size from the definition counts (Global_KitParts L4353-4357), which supports a grid-based focus order (inferred). Cells are 288x72 units. State-driven spans (Settings) and shared cells (RestartEvent/CampaignProgress, QuitEvent/FestivalPass, HorizonOnline/HorizonSolo) must be kept consistent. Medium risk stands.
- Race-border fade: confirmed as one storyboard on `PART_LayoutRoot` (L17-47); when the game sets `AreRaceBordersActive` is unverified.
- Cross-page BindingProxy: the "unknown whether pages share one dictionary instance" risk is largely answered by stock usage. `Shared_Hud.xaml` is merged at application level (App.xaml L49), and stock already writes a proxy on one page and reads it on another (subtitles height: A_NotificationLayer to A_Hud; popup height: A_NotificationLayer to A_PropPlacementHud and others). The remaining risk is the loose override of the shared dictionary itself.
- HUD items outside the safe frame: supported by stock; A_NotificationLayer hosts HUD-status controls (L833-847) directly in a LayoutRoot Grid with no `AdjustableSafeFrame`. With the default safe area the margin is presumably zero, so the visible gain is limited to users with a non-zero safe frame (inferred).
- Subtitle lift: the stock mechanism is confirmed (spacers at A_Hud L166, L184, L195; style Shared_Hud L272-286).
- World-marker fade distance: confirmed. AR_Checkpoint compares against the data value `MinDistance` (no constant to edit, only the -1 trigger and the 0.3 s ShowMe/HideMe storyboards, L16-27); AR_FlagRush uses the constant 50 (L107). The stalk texture is an 8x64 swatchbin, so restyling it is a texture edit in `textures/Anthem.zip`.
- Hide & Seek pickup storyboards: facts confirmed (L60-61, L113, L126 without `PART_`); whether code looks them up is unverified, so low confidence stands.
- Name-tag depth test: four presets, not three (L495, L504, L514, L520); the background preset is fixed `_WithoutDepthTest` (L483).
- 3-2-1 and race countdown: placements confirmed (L838, L842); `HUD321Control.xaml` and `A_NotificationLayer.xaml` are both in VCCC-Minimap's `UI.zip`, and `A_NotificationLayer.xaml` is also shipped loose by VCCC-Minimap (the loose copy wins).
- Screen shadow: values confirmed (L12-15, `x:Class ForzaUI.Scenes.Anthem.A_EmptyScene`); when the page is shown is unverified.
