# HUD controls: stock catalogue and data map

Reference for `media/UI.zip` -> `Controls/*.xaml` (stock copy extracted to `work/stock/UI/Controls`, 46 files). Every number below was produced by the scripts in `work/knowledge_x/hud-controls/` (`analyze.py`, `hosts.py`, `dormant.py`, `closure.py`, `gen.py`) run over the stock files; line numbers are 1-based lines in the stock file. A loose override goes to `mediapc/UI/Controls/<File>.xaml` (entry rule: `media/UI.zip` entry `Controls/X.xaml` -> `mediapc/UI/Controls/X.xaml`).

## Counts at a glance

| Item | Count | Source |
|---|---|---|
| Control files | 46 | `work/stock/UI/Controls/*.xaml` |
| Total lines / bytes | 22929 lines (22902 newline characters) / 1833524 bytes | `wc -l`, Python `splitlines()`. The per-file "Lines" figures in this doc are newline count + 1, so the 19 files that end with a newline show one more line than `wc -l` (sum 22948). |
| Files that are not strict XML (game tolerates them) | 2 (HUDMiniLeaderboardControl, HUDRewardRevealsControl) | expat parse; patched in memory only for analysis |
| `{Binding}` + `{HUDDataBinding}` occurrences outside XML comments | 1819 (1713 + 106; 1827 counting commented-out ones) | `analyze.py`; regex recount |
| ... of which `{HUDDataBinding ...}` | 106 in 5 files | same |
| Distinct data paths (status data, HUDDataBinding, Tag) | 424 | cross-index below |
| Root `DataContext="{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}"` | 38 of 46 | root attribute |
| Root element `local:HUDControl` (`DataContext="{x:Null}"`) | 3 (HUDRivalsEverywhereControl, HUDSkillControl, HUDSkillTokenControl) | root tag |
| DataTriggers / MultiDataTriggers | 402 | `analyze.py` |
| Visual state groups / states | 39 / 130 | `VisualStateGroup`, `UIVisualStateGroup` |
| Named elements | 894 (885 `x:Name=` + 9 plain `Name=`) | `analyze.py`; regex recount |
| Local `x:Key` resources | 1924 outside XML comments (1928 in the raw text) | `analyze.py`; regex recount |
| Texture references (`/ForzaUI;component/...`) | 519 unique | `analyze.py` |

## How a HUD control gets its data

| Mechanism | Where it is written | Files | What it means for a mod |
|---|---|---|---|
| Root `DataContext="{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}"` | root element of 38 control files (e.g. `HUDWrongWayControl.xaml` L2) | 38 of 46 | Every relative `{Binding X}` in the file reads property `X` of the status object the host's `HUDData.Type` selects. |
| `{HUDDataBinding X}` | `HUDSkillControl`, `HUDSkillTokenControl`, `HUDRivalsEverywhereControl` (roots are `local:HUDControl` with `DataContext="{x:Null}"`), plus one use each in `HUDAnnaControl` (L1134 `IsMapVisible`) and `HUDProximityBlindspotControl` (L56 `BlindspotItems`) | 5 | Reads the status object no matter what the local DataContext is. Usable anywhere inside a HUD control (inferred from these uses). |
| Value pushed into `Tag` | `HUDSkillControl.xaml` L1180, 1184, 1215 (`Tag="{HUDDataBinding Skills[0]}"`) and L1243, 1247, 1278 (`Skills[1]`) (attribute lines; the elements start at L1179, 1184, 1214, 1242, 1247, 1277); children read `Tag.SkillStyle`, `Tag.Skill`, `Tag.SkillType`, `Tag.SkillScore`, `Tag.LinkSkillGrade` via `RelativeSource AncestorType=FZMaterial` or `Self` | 1 | The skill feed only ever shows `Skills[0]` and `Skills[1]` (6 Tag sources, no other index in the file). |
| Page properties (`RelativeSource AncestorType=Page`) | `ActiveTrack` (HUDSkillControl x5, HUDSkillTokenControl x1), `IsControllerActiveInput` (HUDAnnaControl, HUDPressButtonControl), `IsInitialized` (HUDRadioControl, HUDSkillSongControl), `SceneEnum` (HUDChallengeControl x2). The HUD page itself binds `SafeFrameMargin` (`Scenes/Anthem/A_Hud.xaml` L83), `ProximityRadarPosition` (L100-101), `IsSpeedoVisible` (L115). | 7 | Page-level values are reachable from any control with an ancestor binding. |
| Scene context (`Source={StaticResource PART_UISceneContext}`) | `LangStr` (HUD321Control, HUDActivationControl, HUDMajorNotificationControl, HUDRivalsEverywhereControl, NotificationPopupControl), `SpeedometerOption` (HUDSpeedometerControl L2602, 2614), `AreRaceBordersActive` (`A_Hud.xaml` L17) | 6 | Language and option values for layout switches. `PART_UIPlayerData` gives `UserProfile.XP` (HUDRewardRevealsControl L891-892). |
| Control properties set by the host | `HUDAnnaControl`: `CanShowDestination` (10 occurrences in the file, all DataTrigger conditions, e.g. L392; set `False` at `A_CarMeetsHud.xaml:285`, `A_CopterHud.xaml:47`, `A_PropPlacementHud.xaml:986`), `ElementToTrack` (L1661, 1689; set at `A_CopterHud.xaml:47` and `A_PropPlacementHud.xaml:986`). `DVRControls`: `CameraGroupOptions`, `CameraGroupIndex`, `ShowCameraGroups`, `ReplayMode`, `IsPaused`, `CanExportPhoto` via `ElementName=UserControl`. | 2 | Same control, different behaviour per scene. |
| Code-driven visual states | `PART_Hidden` in 37 of the 39 state groups (both `PART_Hidden` and `PART_Shown` in 30); HUDHideSeekCompassControl and HUDHideSeekProgressControl use plain `Hidden` / `Shown`; special sets: HUDNetworkStatusControl (22 states in an unnamed group at L118-145: `PART_Hidden`, `PART_RaceStarting`, `PART_ActionForbidden`, `PART_LeaderChange`, `PART_PlayerLeft`, `PART_PlayerJoined`, `PART_PlayerJoining`, `PART_ConvoySynchronizing`, ... `PART_QuickChatPartyState`; L59 is `PART_LayoutRoot`), HUDRivalsEverywhereControl (20), HUDSkillControl (9: `PART_SkillNewA/B`, `PART_SkillExpiringA/B`, `PART_HideA/B`, `PART_ChainCompleted`, `PART_ChainCancelled`), HUDSkillTokenControl (5), HUDMinorNotificationControl (`PART_Shown_E3`), HUDDriveToEventControl / HUDRaceFinishCountdownControl (`PART_Countdown`, `PART_CountdownWarning`) | 39 groups | State names are the contract with game code (inferred): keep every `PART_*` name when restyling; storyboards inside them can be rewritten. |

Notes:
- `ControllerButtonControl.xaml` is a dead file: its comment (L11-17) says the control is now built into the game with its default style in `Global_DefaultStyles.xaml`. The 429 `ControllerButtonControl` element tags outside XML comments (108 files; `hosts.py` reported 432 because it also counted 3 commented-out tags) found across stock XAML use that built-in control, not this file.
- `PlayerListControl.xaml` is an empty stub (comment "Moved to Shared_Leaderboard", L8); `TestControl.xaml` has no host in any stock XAML.
- `NetworkCountdownControl.xaml` (14 lines) is a menu control (20 instances in menu scenes and `Resources/Anthem/Shared_Map.xaml`), not a HUD status.
- `HUDPriorities.xml` misspells `<statud id="HUDStatusScheduledEventConfirmation"/>` at L45 and L84 (the game may skip those entries; inferred).
- Placement is set in two places: the control's root attributes and the attributes on the instance in the host scene. Where both exist the host value applies (normal WPF rule that an instance attribute is set after the control's own XAML; inferred). Example: HUDActivationControl root `Margin="0,0,0,507"` (L11) vs host `Margin="25,0,0,452"` (`A_Hud.xaml:86`).

- Workspace state (checked 2026-11-21): `mods/VCCC-Minimap/mediapc/UI.zip` is a complete `UI.zip` (455 entries) and so carries all 46 `Controls/*.xaml`. Only three differ from stock: `HUDAnnaControl.xaml` (435929 vs 134732 bytes), `HUDInfoFeedControl.xaml` (root `Margin` 0,0,0,312 -> 0,0,0,600) and `HUDRadioControl.xaml` (0,0,0,351 -> 0,0,0,639). The other 43 are byte-identical to `work/stock/UI/Controls`. With that mod installed, a stock-based loose override in `mediapc/UI/Controls/` of InfoFeed or Radio would undo those two margins.

## Screen layout of the stock HUD (A_Hud.xaml)

All entries sit inside `Grid x:Name="AdjustableSafeFrame" Margin="{Binding SafeFrameMargin}"` (`Scenes/Anthem/A_Hud.xaml` L82-83). Anchor = alignment and margin from the control root, overridden by the host where given (`A_Hud.xaml` line in brackets).

| Screen area | Control (A_Hud line) | Anchor (root / host) |
|---|---|---|
| Bottom left | HUDAnnaControl (L107) minimap | root Left/Bottom, Margin -4,0,0,-11 |
| Left column above map | HUDActivationControl (L86) | host Left/Bottom, Margin 25,0,0,452 |
| Left column | HUDRadioControl (L89) | root Left/Bottom, Margin 0,0,0,351 |
| Left column | HUDInfoFeedControl (L91) | root Left/Bottom, Margin 0,0,0,312 |
| Top centre | HUDSkillControl / HUDSkillTokenControl / HUDSkillSongControl (L94-96, Grid `HUDSkill`) | roots Center/Top, Margin 0,80 / 0,37 / 0,-6 |
| Set by game option | HUDProximityBlindspotControl + HUDProximityRadarControl (L102-103, Grid `HUDProximity`) | Grid alignment from `ProximityRadarPosition` through `A_Converter_RadarPositionEnum_to_*` (L51-67): RightBottom = Right/Bottom, RightTop = Right/Bottom (as written, L57/L66), others Center/Center |
| Bottom right | HUDSpeedometerControl (L114) with HUDWaitSpinnerControl + HUDConvertibleControl stacked to its left (L110-113) | StackPanel `HUDSpeedometerAndHUDStatusConvertible` Right/Bottom (L108) |
| Upper centre | HUDWrongWayControl (L120) | host Top, Margin 0,260 |
| Top left | HUDEliminatorProgressControl (L124), HUDHideSeekProgressControl (L127) | roots Left/Top |
| Top left stack (L131) | HUDRaceProgressControl, HUDCreationInfoControl, HUDTestDriveTimeLeftControl, HUDInstructionControl (L134-143) | StackPanel Left/Top |
| Top right stack (L146) | HUDEliminatorCarGradeControl, HUDMiniLeaderboardControl (L147-148) | roots Right/Top |
| Upper centre | HUDMajorNotificationControl (L152) | root Top, Margin 0,247 |
| Upper centre | HUDAnnouncementControl (L154) | root Center/Top, Margin 0,155 |
| Centre | HUDRaceVersusControl (L156) | root Center/Center |
| Left of centre | HUDCurrencyAwardControl (L158) | root Left/Center, Margin 490,0,0,0 |
| Top centre | HUDNetworkStatusControl (L161) | root Center/Top, Margin 0,13 |
| Top left | HUDDriveToEventControl (L163) | root Left/Top |
| Bottom centre | HUDRaceFinishCountdownControl (L165) above a subtitle spacer | root Center/Bottom, Margin 0,0,0,29 |
| Top left | HUDChallengeControl (L171) | StackPanel Left/Top |
| Bottom centre stack (L174) | HUDEliminatorUpgradeChoiceControl, then a Grid of HUDMinorNotificationControl / HUDStuntPartyProgressControl / HUDRivalsEverywhereControl / HUDStagedAmbientEventControl, then HUDPressButtonControl + subtitle spacer | StackPanel Bottom; PressButton root Center/Bottom Margin 0,0,0,14, but the host sets `Margin="0"` (`A_Hud.xaml` L183) inside a StackPanel with `Margin="0,0,0,-12"` (L182) |
| Right centre | HUDRewardRevealsControl (L188) | root Right/Center |
| Bottom centre | HUDHideSeekCompassControl (L191) | host Center, Margin 0,0,0,-58 |

`Scenes/Anthem/A_NotificationLayer.xaml` (a separate layer) hosts NotificationPopupControl (L833, Center/Top, Margin 0,43), HUD321Control (L838, Center/Top, Margin 0,300), a second HUDRaceFinishCountdownControl (L845) and HUDFullscreenTitleControl (L946).

## Value-shaping helpers used inside these controls

Counts are text occurrences / files in `work/stock/UI/Controls/*.xaml` (grep). These are the tools available for deriving new visuals from existing data without code.

| Helper | Occurrences / files | Example (file, line) | What it does (from use) |
|---|---|---|---|
| `MappingConverter` / `MappingConverterEntry` | 1908 / 31 | `HUDSpeedometerControl.xaml` L2558-2563 (option -> template) | Lookup table from an enum, int, bool or string to any value (template, colour, texture, margin). |
| `CompareConverter` | 156 / 8 | `HUDSpeedometerControl.xaml` L1468 (`Value=0, Equal=Visible, NotEqual=Hidden`) | Compares a value with `Value`; outputs `Equal` / `NotEqual`, and in other stock files `LessThan`, `LessThanOrEqual`, `GreaterThan`, `GreaterThanOrEqual` (seen across `work/stock/UI`, none in `Controls`: `LessThan` 1, `LessThanOrEqual` 4, `GreaterThan` 3, `GreaterThanOrEqual` 2; `Resources/Anthem/Shared_Campaign.xaml` L294, `Resources/Anthem/Shared_CarSelect.xaml` L1031, `Scenes/Anthem/A_CampaignCollectionCategories.xaml` L100 and L430-431, `Scenes/Anthem/A_CampaignCollectionRoot.xaml` L167). |
| `LinearTransformConverter` | 30 / 10 | `HUDRivalsEverywhereControl.xaml` L650 (`Scale=1.25`) | `Scale` and `Add` properties (stock uses e.g. `Scale=500, Add=500`); a linear map of a number (inferred: value*Scale+Add). |
| `MathOperationConverter` | 21 / 4 | `HUDSpeedometerControl.xaml` L2285 (`Operation=Add`, element starts L2280) | `Operation` = Add (8), Multiply (10), Divide (2), Subtract (1) in Controls. |
| `MultiDataConversion.*` attached properties | 12 / 1 (across all of `work/stock/UI`: 33 `.Value` uses in 22 files) | `HUDSpeedometerControl.xaml` L2529-2533 | Combines two bound values: `Value` (`{Binding RegenPowerRatio}`), `Parameter` (second binding), `Converter` (`MathOperationConverter Operation=Multiply`), `TargetType`, `Output`. Arithmetic on two data values is possible in XAML. |
| `StringVisConverter` | 75 / 18 | `HUDAnnouncementControl.xaml` L118 | Empty string -> collapsed; used to hide a text line when its data is empty. |
| `local:BindingProxy.A/B/...` | 326 / 9 | `HUDSpeedometerControl.xaml` L1468 (`BindingProxy.B`), `HUDRivalsEverywhereControl.xaml` L3663 | Parks a bound value on an element so triggers and other bindings can read it. |
| `local:PropertyChangeHistory.Input/Previous` | 9 / 1 | `HUDRivalsEverywhereControl.xaml` L3418 | Keeps the previous value of a binding (used for cross-fades between old and new text/icon). |
| `local:BlendValue.*` | 31 / 3 | `HUDStuntPartyProgressControl.xaml` L509 (`BlendValue.Input`) | Smoothly animates towards a new bound value; `InputChangedStoryboard` picks the storyboard. |
| `local:MultiStringFormatter.*` | 83 / 8 | `HUDAnnaControl.xaml` L1197 | Builds one string from `Param0`/`Param1` and a format. |

Related notes: `notes/knowledge/layout.md` (placement maths and screenshot-to-margin conversion).

## Summary table (all 46 files)

Root = root element attributes (alignment / margin / size) as written in the control. Host = where the control is instantiated (`HUDData.Type` given by the host). Data = distinct data paths (status data + HUDDataBinding + Tag). DT = DataTrigger count.

| Control | Lines | Root element | Root layout | Data | DT | States | Hosts (HUDData.Type) |
|---|---|---|---|---|---|---|---|
| [ControllerButtonControl](#controllerbuttoncontrol) | 19 | `UserControl` | - | 0 | 0 | 0 | 429 uses in 108 files (outside comments) |
| [DVRControls](#dvrcontrols) | 469 | `UserControl` | - | 0 | 1 | 0 | 1 uses |
| [HUD321Control](#hud321control) | 263 | `UserControl` | - | 3 | 2 | 2 | `HUDStatus321` |
| [HUDActivationControl](#hudactivationcontrol) | 489 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Bottom Margin=0,0,0,507 | 9 | 9 | 0 | `HUDStatusActivation` |
| [HUDAnnaControl](#hudannacontrol) | 1806 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Bottom Margin=-4,0,0,-11 | 49 | 83 | 3 | 7 hosts; `HUDStatusAnna` |
| [HUDAnnouncementControl](#hudannouncementcontrol) | 161 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Top Margin=0,155,0,0 | 5 | 0 | 2 | `HUDStatusAnnouncement` |
| [HUDChallengeControl](#hudchallengecontrol) | 391 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Top Margin=0,0,0,0 | 23 | 7 | 2 | `HUDStatusChallenge` |
| [HUDConvertibleControl](#hudconvertiblecontrol) | 197 | `UserControl` | HorizontalAlignment=Right VerticalAlignment=Bottom | 6 | 6 | 2 | `HUDStatusConvertible` |
| [HUDCreationInfoControl](#hudcreationinfocontrol) | 101 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Top Margin=0,23,0,0 | 1 | 0 | 2 | `HUDStatusCreationInfo` |
| [HUDCurrencyAwardControl](#hudcurrencyawardcontrol) | 123 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Center Margin=490,0,0,0 | 4 | 0 | 2 | `HUDStatusCurrencyAward` |
| [HUDDriveToEventControl](#huddrivetoeventcontrol) | 124 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Top Margin=0,0,0,0 | 3 | 0 | 3 | `HUDStatusNetworkRoadTripDestinationDrive` |
| [HUDEliminatorCarGradeControl](#hudeliminatorcargradecontrol) | 45 | `UserControl` | HorizontalAlignment=Right VerticalAlignment=Top | 2 | 0 | 2 | `HUDStatusEliminatorCarGrade` |
| [HUDEliminatorProgressControl](#hudeliminatorprogresscontrol) | 201 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Top | 8 | 8 | 2 | `HUDStatusEliminatorProgress` |
| [HUDEliminatorUpgradeChoiceControl](#hudeliminatorupgradechoicecontrol) | 905 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Bottom | 16 | 4 | 2 | `HUDStatusEliminatorUpgradeChoiceBase` |
| [HUDFullscreenTitleControl](#hudfullscreentitlecontrol) | 67 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Center | 2 | 0 | 2 | `HUDStatusFullscreenTitle` |
| [HUDHideSeekCompassControl](#hudhideseekcompasscontrol) | 481 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Bottom | 9 | 5 | 2 | `HUDStatusHideSeekCompass` |
| [HUDHideSeekProgressControl](#hudhideseekprogresscontrol) | 226 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Top | 6 | 3 | 2 | `HUDStatusHideSeekProgress` |
| [HUDInfoFeedControl](#hudinfofeedcontrol) | 147 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Bottom Margin=0,0,0,312 | 2 | 0 | 2 | `HUDStatusInfoFeed` |
| [HUDInstructionControl](#hudinstructioncontrol) | 58 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Top | 3 | 0 | 2 | `HUDStatusInstruction` |
| [HUDMajorNotificationControl](#hudmajornotificationcontrol) | 395 | `UserControl` | VerticalAlignment=Top Margin=0,247,0,0 | 9 | 4 | 2 | 4 hosts; `HUDStatusMajorNotification` |
| [HUDMiniLeaderboardControl](#hudminileaderboardcontrol) | 1693 | `UserControl` | HorizontalAlignment=Right VerticalAlignment=Top Margin=0,0,0,0 | 54 | 84 | 2 | 5 hosts; `HUDStatusMiniLeaderboard` |
| [HUDMinorNotificationControl](#hudminornotificationcontrol) | 744 | `UserControl` | VerticalAlignment=Bottom Margin=0,0,0,0 | 12 | 6 | 3 | 4 hosts; `HUDStatusMinorNotification` |
| [HUDNetworkStatusControl](#hudnetworkstatuscontrol) | 180 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Top Margin=0,13,0,0 | 5 | 2 | 22 | 6 hosts; `HUDStatusNetworkStatus` |
| [HUDPressButtonControl](#hudpressbuttoncontrol) | 196 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Bottom Margin=0,0,0,14 | 6 | 5 | 2 | 6 hosts; `HUDStatusPressButton` |
| [HUDProximityBlindspotControl](#hudproximityblindspotcontrol) | 128 | `UserControl` | HorizontalAlignment=Stretch VerticalAlignment=Stretch | 9 | 0 | 2 | `HUDStatusProximityBlindspot` |
| [HUDProximityRadarControl](#hudproximityradarcontrol) | 74 | `UserControl` | HorizontalAlignment=Stretch VerticalAlignment=Stretch | 6 | 0 | 2 | `HUDStatusProximityRadar` |
| [HUDRaceFinishCountdownControl](#hudracefinishcountdowncontrol) | 94 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Bottom Margin=0,0,0,29 | 2 | 0 | 3 | `HUDStatusRaceCountdown` |
| [HUDRaceProgressControl](#hudraceprogresscontrol) | 187 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Top | 13 | 6 | 2 | `HUDStatusRaceProgress` |
| [HUDRaceVersusControl](#hudraceversuscontrol) | 478 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Center Margin=0,0,0,0 | 7 | 0 | 2 | `HUDStatusRaceVersus` |
| [HUDRadioControl](#hudradiocontrol) | 305 | `UserControl` | HorizontalAlignment=Left VerticalAlignment=Bottom Margin=0,0,0,351 | 9 | 11 | 2 | 6 hosts; `HUDStatusRadio` |
| [HUDRewardRevealsControl](#hudrewardrevealscontrol) | 1321 | `UserControl` | HorizontalAlignment=Right VerticalAlignment=Center Margin=0,0,0,0 | 31 | 10 | 2 | `HUDStatusRewardReveals` |
| [HUDRivalsEverywhereControl](#hudrivalseverywherecontrol) | 3799 | `local:HUDControl` | VerticalAlignment=Bottom Margin=0,0,0,0 | 29 | 34 | 20 | `HUDStatusRivalsEverywhere` |
| [HUDSkillControl](#hudskillcontrol) | 1325 | `local:HUDControl` | HorizontalAlignment=Center VerticalAlignment=Top Margin=0, 80, 0, 0 | 17 | 8 | 9 | `HUDStatusSkill` |
| [HUDSkillSongControl](#hudskillsongcontrol) | 201 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Top Margin=0,-6,0,0 | 2 | 1 | 2 | `HUDStatusSkillSong` |
| [HUDSkillTokenControl](#hudskilltokencontrol) | 653 | `local:HUDControl` | HorizontalAlignment=Center VerticalAlignment=Top Margin=0,37,0,0 | 6 | 0 | 5 | `HUDStatusSkillToken` |
| [HUDSpeedometerControl](#hudspeedometercontrol) | 2625 | `UserControl` | HorizontalAlignment=Right VerticalAlignment=Bottom | 48 | 52 | 2 | `HUDStatusSpeedometer` |
| [HUDStagedAmbientEventControl](#hudstagedambienteventcontrol) | 363 | `UserControl` | - | 9 | 1 | 2 | `HUDStatusStagedAmbientEvent` |
| [HUDStuntPartyProgressControl](#hudstuntpartyprogresscontrol) | 587 | `UserControl` | VerticalAlignment=Bottom Margin=0,0,0,0 | 4 | 3 | 2 | `HUDStatusStuntPartyProgress` |
| [HUDTestDriveTimeLeftControl](#hudtestdrivetimeleftcontrol) | 139 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Top Margin=0,0,0,0 | 2 | 0 | 2 | `HUDStatusTestDriveTimeLeft` |
| [HUDWaitSpinnerControl](#hudwaitspinnercontrol) | 81 | `UserControl` | - | 0 | 0 | 2 | 5 hosts; `HUDStatusWaitSpinner` |
| [HUDWarningToastControl](#hudwarningtoastcontrol) | 162 | `UserControl` | HorizontalAlignment=Center VerticalAlignment=Top Margin=0,23,0,0 | 7 | 1 | 2 | `HUDStatusWarningToast` |
| [HUDWrongWayControl](#hudwrongwaycontrol) | 52 | `UserControl` | - | 0 | 0 | 2 | `HUDStatusWrongWay` |
| [NetworkCountdownControl](#networkcountdowncontrol) | 14 | `UserControl` | - | 1 | 0 | 0 | 20 hosts; 20 uses |
| [NotificationPopupControl](#notificationpopupcontrol) | 852 | `UserControl` | - | 41 | 46 | 0 | `HUDStatusNotificationPopup` |
| [PlayerListControl](#playerlistcontrol) | 12 | `UserControl` | - | 0 | 0 | 0 | 5 hosts; 5 uses |
| [TestControl](#testcontrol) | 15 | `UserControl` | Width=169.5 Height=155 | 0 | 0 | 0 | none |

## Where each HUD status is hosted

`HUDData.Type` values set on control instances, with the host line and the placement attributes written there. Priority groups are from `work/stock/UI/HUD/HUDPriorities.xml` (a status listed in several groups competes in each).

| HUDData.Type | Control | Host file:line | Placement attributes at host | HUDPriorities groups |
|---|---|---|---|---|
| `HUDStatus321` | HUD321Control | `Scenes/Anthem/A_NotificationLayer.xaml:838` | Margin=0,300,0,0 VerticalAlignment=Top HorizontalAlignment=Center | (unnamed priority, HUDPriorities.xml:242) |
| `HUDStatusActivation` | HUDActivationControl | `Scenes/Anthem/A_Hud.xaml:86` | x:Name=HUDStatusActivation HorizontalAlignment=Left VerticalAlignment= Bottom Margin=25,0,0,452 | PressToActivate, CenterTopScreen, LeftCenterTopScreen, LeftCenterCenterScreen |
| `HUDStatusAnna` | HUDAnnaControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:51` | - | LeftBottomScreen |
| `HUDStatusAnna` | HUDAnnaControl | `Scenes/Anthem/A_CarMeetsHud.xaml:285` | CanShowDestination=False | LeftBottomScreen |
| `HUDStatusAnna` | HUDAnnaControl | `Scenes/Anthem/A_CopterHud.xaml:47` | ElementToTrack=copter_local_player CanShowDestination=False | LeftBottomScreen |
| `HUDStatusAnna` | HUDAnnaControl | `Scenes/Anthem/A_Hud.xaml:107` | - | LeftBottomScreen |
| `HUDStatusAnna` | HUDAnnaControl | `Scenes/Anthem/A_PropPlacementHud.xaml:986` | ElementToTrack=prop_placement_camera CanShowDestination=False | LeftBottomScreen |
| `HUDStatusAnna` | HUDAnnaControl | `Scenes/Anthem/A_RouteBlueprintCheckpointEditor.xaml:107` | Visibility=Collapsed | LeftBottomScreen |
| `HUDStatusAnna` | HUDAnnaControl | `Scenes/Anthem/A_RouteBlueprintHud.xaml:89` | - | LeftBottomScreen |
| `HUDStatusAnnouncement` | HUDAnnouncementControl | `Scenes/Anthem/A_CopterHud.xaml:68` | - | CenterTopTopScreen, CenterTopScreen |
| `HUDStatusAnnouncement` | HUDAnnouncementControl | `Scenes/Anthem/A_Hud.xaml:154` | - | CenterTopTopScreen, CenterTopScreen |
| `HUDStatusChallenge` | HUDChallengeControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:83` | - | LeftTopScreen |
| `HUDStatusChallenge` | HUDChallengeControl | `Scenes/Anthem/A_Hud.xaml:171` | - | LeftTopScreen |
| `HUDStatusConvertible` | HUDConvertibleControl | `Scenes/Anthem/A_Hud.xaml:112` | VerticalAlignment=Bottom HorizontalAlignment=Right | (unnamed priority, HUDPriorities.xml:246) |
| `HUDStatusCreationInfo` | HUDCreationInfoControl | `Scenes/Anthem/A_Hud.xaml:137` | - | LeftTopScreen |
| `HUDStatusCreationInfo` | HUDCreationInfoControl | `Scenes/Anthem/A_PropPlacementHud.xaml:752` | - | LeftTopScreen |
| `HUDStatusCurrencyAward` | HUDCurrencyAwardControl | `Scenes/Anthem/A_Hud.xaml:158` | - | LeftCenterCenterScreen, XPHudSkillsTiming |
| `HUDStatusEliminatorCarGrade` | HUDEliminatorCarGradeControl | `Scenes/Anthem/A_Hud.xaml:147` | - | (unnamed priority, HUDPriorities.xml:250) |
| `HUDStatusEliminatorProgress` | HUDEliminatorProgressControl | `Scenes/Anthem/A_Hud.xaml:124` | VerticalAlignment=Top | (unnamed priority, HUDPriorities.xml:254) |
| `HUDStatusEliminatorUpgradeChoiceBase` | HUDEliminatorUpgradeChoiceControl | `Scenes/Anthem/A_Hud.xaml:175` | - | (none) |
| `HUDStatusFullscreenTitle` | HUDFullscreenTitleControl | `Scenes/Anthem/A_NotificationLayer.xaml:946` | - | LeftCenterScreen, LeftCenterCenterScreen |
| `HUDStatusHideSeekCompass` | HUDHideSeekCompassControl | `Scenes/Anthem/A_Hud.xaml:191` | HorizontalAlignment=Center Margin=0,0,0,-58 local:BindingProxy.A={Binding (local:BlendValue.Blend), ElementName=SubtitleSpaceMakerCompass} | CenterBottomScreen |
| `HUDStatusHideSeekProgress` | HUDHideSeekProgressControl | `Scenes/Anthem/A_Hud.xaml:127` | VerticalAlignment=Top | (unnamed priority, HUDPriorities.xml:258) |
| `HUDStatusInfoFeed` | HUDInfoFeedControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:62` | - | LeftCenterScreen, LeftCenterTopScreen |
| `HUDStatusInfoFeed` | HUDInfoFeedControl | `Scenes/Anthem/A_Hud.xaml:91` | - | LeftCenterScreen, LeftCenterTopScreen |
| `HUDStatusInstruction` | HUDInstructionControl | `Scenes/Anthem/A_Hud.xaml:141` | VerticalAlignment=Top Visibility={Binding IsVisibilityOptionEnabled, Converter={StaticResource A_FZBooleanToVisibilityConverter}} | LeftTopScreen |
| `HUDStatusMajorNotification` | HUDMajorNotificationControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:76` | - | PressToActivate, CenterTopScreen |
| `HUDStatusMajorNotification` | HUDMajorNotificationControl | `Scenes/Anthem/A_CopterHud.xaml:70` | - | PressToActivate, CenterTopScreen |
| `HUDStatusMajorNotification` | HUDMajorNotificationControl | `Scenes/Anthem/A_Hud.xaml:152` | - | PressToActivate, CenterTopScreen |
| `HUDStatusMajorNotification` | HUDMajorNotificationControl | `Scenes/Anthem/A_PropPlacementHud.xaml:741` | - | PressToActivate, CenterTopScreen |
| `HUDStatusMiniLeaderboard` | HUDMiniLeaderboardControl | `Scenes/Anthem/A_CarMeetsHud.xaml:293` | Visibility={Binding CarMeetsState, Converter={StaticResource A_Converter_HudStateToPanelVisibility}} | PlayerList |
| `HUDStatusMiniLeaderboard` | HUDMiniLeaderboardControl | `Scenes/Anthem/A_CopterHud.xaml:60` | - | PlayerList |
| `HUDStatusMiniLeaderboard` | HUDMiniLeaderboardControl | `Scenes/Anthem/A_Hud.xaml:148` | - | PlayerList |
| `HUDStatusMiniLeaderboard` | HUDMiniLeaderboardControl | `Scenes/Anthem/A_PropPlacementHud.xaml:748` | - | PlayerList |
| `HUDStatusMiniLeaderboard` | HUDMiniLeaderboardControl | `Scenes/Anthem/A_RouteBlueprintHud.xaml:113` | - | PlayerList |
| `HUDStatusMinorNotification` | HUDMinorNotificationControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:100` | - | PressToActivate, CenterBottomScreen |
| `HUDStatusMinorNotification` | HUDMinorNotificationControl | `Scenes/Anthem/A_CarMeetsHud.xaml:298` | - | PressToActivate, CenterBottomScreen |
| `HUDStatusMinorNotification` | HUDMinorNotificationControl | `Scenes/Anthem/A_CopterHud.xaml:64` | - | PressToActivate, CenterBottomScreen |
| `HUDStatusMinorNotification` | HUDMinorNotificationControl | `Scenes/Anthem/A_Hud.xaml:177` | - | PressToActivate, CenterBottomScreen |
| `HUDStatusNetworkRoadTripDestinationDrive` | HUDDriveToEventControl | `Scenes/Anthem/A_Hud.xaml:163` | - | LeftTopScreen |
| `HUDStatusNetworkStatus` | HUDNetworkStatusControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:79` | - | (none) |
| `HUDStatusNetworkStatus` | HUDNetworkStatusControl | `Scenes/Anthem/A_CarMeetsHud.xaml:305` | - | (none) |
| `HUDStatusNetworkStatus` | HUDNetworkStatusControl | `Scenes/Anthem/A_CopterHud.xaml:73` | - | (none) |
| `HUDStatusNetworkStatus` | HUDNetworkStatusControl | `Scenes/Anthem/A_Hud.xaml:161` | - | (none) |
| `HUDStatusNetworkStatus` | HUDNetworkStatusControl | `Scenes/Anthem/A_PropPlacementHud.xaml:996` | - | (none) |
| `HUDStatusNetworkStatus` | HUDNetworkStatusControl | `Scenes/Anthem/A_RouteBlueprintHud.xaml:154` | - | (none) |
| `HUDStatusNotificationPopup` | NotificationPopupControl | `Scenes/Anthem/A_NotificationLayer.xaml:833` | HorizontalAlignment=Center VerticalAlignment=Top Margin=0,43,0,0 Style={StaticResource A_Style_FrameworkElement_NotificationPopupControl} | (none) |
| `HUDStatusPressButton` | HUDPressButtonControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:107` | Margin=0,0,0,0 | CenterBottomScreen |
| `HUDStatusPressButton` | HUDPressButtonControl | `Scenes/Anthem/A_Hud.xaml:183` | Margin=0 | CenterBottomScreen |
| `HUDStatusPressButton` | HUDPressButtonControl | `Scenes/Anthem/A_PropPlacementHud.xaml:999` | Margin=0,0,0,0 | CenterBottomScreen |
| `HUDStatusPressButton` | HUDPressButtonControl | `Scenes/Anthem/A_RouteBlueprintCheckpointEditor.xaml:118` | Margin=0 | CenterBottomScreen |
| `HUDStatusPressButton` | HUDPressButtonControl | `Scenes/Anthem/A_RouteBlueprintHud.xaml:159` | Margin=0,0,0,0 | CenterBottomScreen |
| `HUDStatusProximityBlindspot` | HUDProximityBlindspotControl | `Scenes/Anthem/A_Hud.xaml:102` | - | Blindspot |
| `HUDStatusProximityRadar` | HUDProximityRadarControl | `Scenes/Anthem/A_Hud.xaml:103` | - | Radar |
| `HUDStatusRaceCountdown` | HUDRaceFinishCountdownControl | `Scenes/Anthem/A_Hud.xaml:165` | - | CenterBottomScreen, (unnamed priority, HUDPriorities.xml:286) |
| `HUDStatusRaceCountdown` | HUDRaceFinishCountdownControl | `Scenes/Anthem/A_NotificationLayer.xaml:845` | - | CenterBottomScreen, (unnamed priority, HUDPriorities.xml:286) |
| `HUDStatusRaceProgress` | HUDRaceProgressControl | `Scenes/Anthem/A_Hud.xaml:134` | VerticalAlignment=Top | (unnamed priority, HUDPriorities.xml:262) |
| `HUDStatusRaceVersus` | HUDRaceVersusControl | `Scenes/Anthem/A_Hud.xaml:156` | - | CenterTopScreen |
| `HUDStatusRadio` | HUDRadioControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:59` | - | LeftCenterScreen, LeftCenterTopScreen |
| `HUDStatusRadio` | HUDRadioControl | `Scenes/Anthem/A_CarMeetsHud.xaml:302` | Margin=0,0,0,320 | LeftCenterScreen, LeftCenterTopScreen |
| `HUDStatusRadio` | HUDRadioControl | `Scenes/Anthem/A_CopterHud.xaml:54` | - | LeftCenterScreen, LeftCenterTopScreen |
| `HUDStatusRadio` | HUDRadioControl | `Scenes/Anthem/A_Hud.xaml:89` | - | LeftCenterScreen, LeftCenterTopScreen |
| `HUDStatusRadio` | HUDRadioControl | `Scenes/Anthem/A_RouteBlueprintHud.xaml:97` | - | LeftCenterScreen, LeftCenterTopScreen |
| `HUDStatusRadio` | HUDRadioControl | `Scenes/Anthem/A_ViewGarage.xaml:36` | - | LeftCenterScreen, LeftCenterTopScreen |
| `HUDStatusRewardReveals` | HUDRewardRevealsControl | `Scenes/Anthem/A_CopterHud.xaml:75` | - | PressToActivate, (unnamed priority, HUDPriorities.xml:234) |
| `HUDStatusRewardReveals` | HUDRewardRevealsControl | `Scenes/Anthem/A_Hud.xaml:188` | - | PressToActivate, (unnamed priority, HUDPriorities.xml:234) |
| `HUDStatusRivalsEverywhere` | HUDRivalsEverywhereControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:105` | Margin=0,0,0,0 | PressToActivate, CenterBottomScreen |
| `HUDStatusRivalsEverywhere` | HUDRivalsEverywhereControl | `Scenes/Anthem/A_Hud.xaml:179` | - | PressToActivate, CenterBottomScreen |
| `HUDStatusSkill` | HUDSkillControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:67` | - | CenterTopTopScreen |
| `HUDStatusSkill` | HUDSkillControl | `Scenes/Anthem/A_Hud.xaml:94` | - | CenterTopTopScreen |
| `HUDStatusSkillSong` | HUDSkillSongControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:69` | - | SkillSongTiming |
| `HUDStatusSkillSong` | HUDSkillSongControl | `Scenes/Anthem/A_Hud.xaml:96` | - | SkillSongTiming |
| `HUDStatusSkillToken` | HUDSkillTokenControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:68` | - | XPHudSkillsTiming, SkillSongTiming |
| `HUDStatusSkillToken` | HUDSkillTokenControl | `Scenes/Anthem/A_Hud.xaml:95` | - | XPHudSkillsTiming, SkillSongTiming |
| `HUDStatusSpeedometer` | HUDSpeedometerControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:54` | x:Name=HUDStatusSpeedometer | (unnamed priority, HUDPriorities.xml:274) |
| `HUDStatusSpeedometer` | HUDSpeedometerControl | `Scenes/Anthem/A_Hud.xaml:114` | VerticalAlignment=Bottom HorizontalAlignment=Right Visibility={Binding IsSpeedoVisible, RelativeSource={RelativeSource AncestorType=Page}, Converter={StaticResource A_FZBooleanToVisibilityConverter}} | (unnamed priority, HUDPriorities.xml:274) |
| `HUDStatusSpeedometer` | HUDSpeedometerControl | `Scenes/Anthem/A_RouteBlueprintHud.xaml:92` | x:Name=HUDStatusSpeedometer | (unnamed priority, HUDPriorities.xml:274) |
| `HUDStatusStagedAmbientEvent` | HUDStagedAmbientEventControl | `Scenes/Anthem/A_Hud.xaml:180` | - | CenterBottomScreen |
| `HUDStatusStuntPartyProgress` | HUDStuntPartyProgressControl | `Scenes/Anthem/A_Hud.xaml:178` | - | CenterBottomScreen |
| `HUDStatusTestDriveTimeLeft` | HUDTestDriveTimeLeftControl | `Scenes/Anthem/A_Hud.xaml:139` | VerticalAlignment=Top HorizontalAlignment=Left | (unnamed priority, HUDPriorities.xml:270) |
| `HUDStatusWaitSpinner` | HUDWaitSpinnerControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:65` | - | (unnamed priority, HUDPriorities.xml:282) |
| `HUDStatusWaitSpinner` | HUDWaitSpinnerControl | `Scenes/Anthem/A_CarMeetsHud.xaml:288` | HorizontalAlignment=Right VerticalAlignment=Bottom | (unnamed priority, HUDPriorities.xml:282) |
| `HUDStatusWaitSpinner` | HUDWaitSpinnerControl | `Scenes/Anthem/A_CopterHud.xaml:56` | HorizontalAlignment=Right VerticalAlignment=Bottom | (unnamed priority, HUDPriorities.xml:282) |
| `HUDStatusWaitSpinner` | HUDWaitSpinnerControl | `Scenes/Anthem/A_Hud.xaml:111` | HorizontalAlignment=Right | (unnamed priority, HUDPriorities.xml:282) |
| `HUDStatusWaitSpinner` | HUDWaitSpinnerControl | `Scenes/Anthem/A_RouteBlueprintHud.xaml:101` | - | (unnamed priority, HUDPriorities.xml:282) |
| `HUDStatusWarningToast` | HUDWarningToastControl | `Scenes/Anthem/A_PropPlacementHud.xaml:744` | - | (unnamed priority, HUDPriorities.xml:291) |
| `HUDStatusWarningToast` | HUDWarningToastControl | `Scenes/Anthem/A_RouteBlueprintCheckpointEditor.xaml:113` | - | (unnamed priority, HUDPriorities.xml:291) |
| `HUDStatusWarningToast` | HUDWarningToastControl | `Scenes/Anthem/A_RouteBlueprintHud.xaml:108` | - | (unnamed priority, HUDPriorities.xml:291) |
| `HUDStatusWrongWay` | HUDWrongWayControl | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:71` | Margin=0,243,0,0 VerticalAlignment=Top | CenterTopScreen |
| `HUDStatusWrongWay` | HUDWrongWayControl | `Scenes/Anthem/A_Hud.xaml:120` | VerticalAlignment=Top Margin=0,260,0,0 | CenterTopScreen |

Status ids (`<status>` / misspelled `<statud>`) that appear in `HUDPriorities.xml` but on no `HUDData.Type` in any stock XAML (76 of the 117 status ids, comments stripped). They are drawn by a control that switches content by state (for example the `PART_*` states of HUDNetworkStatusControl, or NotificationPopupControl for `HUDStatusPopup*`) or by AR/world-space scenes (`Scenes/Anthem/AR_*.xaml`) (inferred from names; not proven by any file): `HUDPriorityStuntPartySignup`, `HUDStatusARRaceEncounterActivation`, `HUDStatusAuctionNotification`, `HUDStatusAutoDriveInactivityWarning`, `HUDStatusCeasedEarningRewardsWarning`, `HUDStatusChallengeObjectives`, `HUDStatusChevrons`, `HUDStatusCountdownNotification`, `HUDStatusCreationInfo_Activatable`, `HUDStatusCurrencyAward_HiPri`, `HUDStatusDisconnectedNotification`, `HUDStatusDragRaceLights`, `HUDStatusDummyHideSeekAnnouncement`, `HUDStatusEliminatorAREncounterActivation`, `HUDStatusEliminatorActivityNotice`, `HUDStatusEliminatorChallenge`, `HUDStatusEliminatorPlayerEliminated`, `HUDStatusEliminatorUpgradeChoice`, `HUDStatusEliminatorUpgradeLoot`, `HUDStatusHorizonChaseKickoff`, `HUDStatusInactivityWarning`, `HUDStatusMajorNotificationHeadToHead`, `HUDStatusMatchmakingNotification`, `HUDStatusMinorNotificationForzathon`, `HUDStatusMinorNotificationInRace`, `HUDStatusNetworkActionForbidden`, `HUDStatusNetworkBucketListWaitPlayer`, `HUDStatusNetworkConvoySynchronizing`, `HUDStatusNetworkEventProgress`, `HUDStatusNetworkLatencyWarning`, `HUDStatusNetworkLeaderChange`, `HUDStatusNetworkLifeMigration`, `HUDStatusNetworkMatchMakingComplete`, `HUDStatusNetworkMatchMakingProgress`, `HUDStatusNetworkOnlyPlayerPrompt`, `HUDStatusNetworkPartyStatus`, `HUDStatusNetworkPartyStatusPrompt`, `HUDStatusNetworkPlayerJoined`, `HUDStatusNetworkPlayerJoining`, `HUDStatusNetworkPlayerLeft`, `HUDStatusNetworkRaceStarting`, `HUDStatusPartyLeaderActionPrompt`, `HUDStatusPartyNotification`, `HUDStatusPauseBlockedMinorNotification`, `HUDStatusPlayerList`, `HUDStatusPopupAvailableHorizonArcadeEvent`, `HUDStatusPopupColabEnded`, `HUDStatusPopupConnectionPreference`, `HUDStatusPopupConvoyInvite`, `HUDStatusPopupDeepLink`, `HUDStatusPopupEventInvite`, `HUDStatusPopupFriendRequest`, `HUDStatusPopupGroupFormConvoy`, `HUDStatusPopupHeadToHead`, `HUDStatusPopupHorizonTour`, `HUDStatusPopupLeftConvoyOnEstateEntry`, `HUDStatusPopupSessionInvite`, `HUDStatusPopupSynchronization`, `HUDStatusPressButtonStack`, `HUDStatusQuickChatPartyState`, `HUDStatusResetCarPosPrompt`, `HUDStatusReticle`, `HUDStatusRivalsEverywhereAmbient`, `HUDStatusRivalsEverywhereParking`, `HUDStatusRoadTripEventStarting`, `HUDStatusScheduledEvent`, `HUDStatusScheduledEventConfirmation`, `HUDStatusScheduledEventSignup`, `HUDStatusSeasonCountdown`, `HUDStatusSeasonCountdown_Activatable`, `HUDStatusStuntParty`, `HUDStatusSyncIssue`, `HUDStatusSystemWarning`, `HUDStatusTutorialInRace`, `HUDStatusTutorialPrompt`, `HUDStatusWarningToastEstateTutorial`.

The 7 `<bundle id=...>` entries in the same file are not status ids: `HUDStatusARActivation`, `HUDStatusARBullseye`, `HUDStatusARCheckpoint`, `HUDStatusARFlagRushFlag`, `HUDStatusARLocation`, `HUDStatusEliminatorLootActivation`, `HideSeekStatusPickupActivation`. Three status ids are set as `HUDData.Type` on plain `Decorator` placeholders, not on a `Controls/*.xaml` control: `HUDStatusDummyNotInHUD` and `HUDStatusDummyEliminatorAnnouncement` (`Scenes/Anthem/A_Hud.xaml` L199-200), `HUDStatusActivateBlocker` (`A_Hud.xaml` L201, `A_CarMeetsHud.xaml` L308, `A_CopterHud.xaml` L77). Stock XAML sets 44 distinct `HUDData.Type` values in total.

`HUDData.Type` values with no entry in `HUDPriorities.xml`: `HUDStatusEliminatorUpgradeChoiceBase`, `HUDStatusNetworkStatus`, `HUDStatusNotificationPopup`.

## Per-control catalogue

Each section: root and anchor, hosts, named parts, visual states, every data path with how it is used, DataTriggers, resources, textures. "ctx" is the data context the path is relative to (empty = the control's status data object; `X[]` = an item of list `X`; `X[i]` = indexed element). Kinds: Binding = `{Binding}` against the status data; HUDDataBinding = `{HUDDataBinding}` (always the status data); Tag = value pushed into an element's `Tag`; Page = `RelativeSource AncestorType=Page` (the hosting HUD page); Scene context = `Source={StaticResource PART_UISceneContext}` etc.

### ControllerButtonControl

- File: `work/stock/UI/Controls/ControllerButtonControl.xaml` (19 lines, 743 bytes); `x:Class` `ForzaUI.ControllerButtonControl`; root `<UserControl>`.
- Root attributes: `x:Name="ControllerBtnUserControl"`
- Instantiated 429 times in 108 files outside XML comments (432 if 3 commented-out tags are counted) (top: `Scenes/Anthem/A_PropPlacementHud.xaml` x37, `Resources/Anthem/Global_Controls.xaml` x25, `Scenes/Anthem/A_FestivalPassScene.xaml` x15, `Scenes/Anthem/A_CarMeetsHud.xaml` x13, `Scenes/Anthem/A_LiveryLayerSelect.xaml` x11, `Scenes/Anthem/A_OptionsMenu.xaml` x11).
- Named parts (1 outside resources, not counting visual states; 0 inside resources): `ControllerBtnUserControl` (UserControl L1)
- Other bindings (element names, self, templated parent, static sources): 0.

### DVRControls

- File: `work/stock/UI/Controls/DVRControls.xaml` (469 lines, 32520 bytes); `x:Class` `ForzaUI.DVRControls`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`
- `PART_LayoutRoot`: `<Grid>` line 390.
- Layout root children: `<local:FZMaterial>` L400 x:Name=DescriptionContainer Height=50 Margin=0,0,0,12; `<local:SpinnerControl>` L417 x:Name=PART_CameraSpinner Width={Binding Path=ActualWidth, ElementName=PART_ButtonContainer} Margin=0,0,0,0; `<StackPanel>` L426 Margin=0,0,0,6
- Hosts: `Scenes/Anthem/A_ReplayHud.xaml:78` x:Name=PART_MyDVRControls ReplayMode=True Canvas.Left=80 Canvas.Top=769
- Named parts (15 outside resources, not counting visual states; 16 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L390), `DescriptionContainer` (FZMaterial L400), `DescriptionTxt` (FZTextBlock L405), `PART_CameraSpinner` (SpinnerControl L417), `PART_ButtonContainer` (StackPanel L427), `PART_RestartBtn` (FZButton L428), `PART_RewindBtn` (FZButton L432), `PART_PausePlayToggleBtn` (ToggleButton L437), `PART_FastForwardBtn` (FZButton L441), `PART_CamerasBtn` (FZButton L445), `PART_TelemetryBtn` (FZButton L448), `PART_MovieBtn` (FZButton L452), `PART_PhotoBtn` (FZButton L457), `PART_ExitBtn` (FZButton L461)

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `ShowCameraGroups` | Control property |  | trigger, SpinnerControl.Visibility | A_FZBooleanToVisibilityConverter | 143,417 |
| `CameraGroupOptions.Count` **screen reader only** | Control property |  | FZTextBlock.ScreenReader.SelectedCount |  | 260 |
| `CameraGroupIndex` | Control property |  | FZTextBlock.ScreenReader.SelectedNumber, SpinnerControl.SelectedIndex | A_IndexToNumberConverter | 260,417 |
| `CameraGroupOptions` | Control property |  | SpinnerControl.ItemsSource |  | 417 |
| `ReplayMode` | Control property |  | FZButton.Visibility, ToggleButton.Visibility | A_FZBooleanToVisibilityConverter | 428,437 |
| `IsPaused` | Control property |  | ToggleButton.IsChecked |  | 437 |
| `CanExportPhoto` | Control property |  | FZButton.Visibility | A_FZBooleanToVisibilityConverter | 457 |

- Other bindings (element names, self, templated parent, static sources): 11.
- DataTriggers (1): `ShowCameraGroups [relative:{RelativeSource FindAncestor, AncestorType={x:Type local:DVRControls}}] = True`
- Property triggers (7): `IsKeyboardFocused=True` x3, `IsFocused=True`, `IsChecked=False`, `IsChecked=True`, `Visibility=Visible`
- EventTriggers: `Keyboard.GotKeyboardFocus` x9
- Local resources (21): Style 10, System:Double 5, ColorAlias 2, Storyboard 2, SolidColorBrush 1, AutoScrollSettings 1
- Shared resources referenced (20 distinct, defined outside the file): `A_Color_White` x5, `A_FZBooleanToVisibilityConverter` x4, `H_Style_StrokeHighlight_Instant` x3, `H_Roundtangle_Outer_2px` x2, `H_Color_Primary_White` x2, `A_Color_OptionsItem_Focused` x2, `H_Converter_SpinnerStateToEnabled` x2, `A_Style_Button_SpinnerArrowButton` x2, `A_Color_Tile_Background` x1, `A_Style_FZMaterial_AcrylicPanel_Tile_Background` x1, `A_Style_FZMaterial_FlatPanel_Highlight` x1, `H_Color_HighlightedItemBg` x1 (+8)
- Fonts: `Horizon_B` x1
- Localised strings: `InGame.IDS_CameraType`, `InGame.IDS_Exit`, `InGame.IDS_Movie`, `InGame.IDS_Pause`, `InGame.IDS_Play`, `InGame.IDS_Restart`, `InGame.IDS_SkipBack`, `InGame.IDS_SkipForward`, `InGame.IDS_TakePhoto`, `InGame.IDS_Telemetry`
- Bindings inside XML comments: `CanSkip` (element:UserControl, L436), `CanSkip` (element:UserControl, L444)
- Statically hidden elements (literal Visibility/Opacity, not targeted by name in this file): `<FZButton>` `PART_RewindBtn` L432 Visibility=Collapsed (0 descendants, 0 bindings); `<FZButton>` `PART_FastForwardBtn` L441 Visibility=Collapsed (0 descendants, 0 bindings); `<FZButton>` `PART_TelemetryBtn` L448 Visibility=Collapsed (0 descendants, 0 bindings); `<FZButton>` `PART_MovieBtn` L452 Visibility=Collapsed (0 descendants, 0 bindings)

### HUD321Control

- File: `work/stock/UI/Controls/HUD321Control.xaml` (263 lines, 18756 bytes); `x:Class` `ForzaUI.HUD321Control`; root `<UserControl>`.
- Root attributes: none; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- Hosts: `Scenes/Anthem/A_NotificationLayer.xaml:838` HUDData.Type=HUDStatus321 Margin=0,300,0,0 VerticalAlignment=Top HorizontalAlignment=Center
- Named parts (9 outside resources, not counting visual states; 0 inside resources): `OuterPanel` (Grid L190), `VisualStateGroup` (UIVisualStateGroup L200), `Background` (FZMaterial L228), `DiamondLayer` (FZMaterial L233), `GoText` (FZTextBlock L235), `StrokeLayer` (FZMaterial L237), `StokeLayerPreset` (FZMaterialPresetDistanceField L241), `FillLayer` (FZMaterial L249), `FillLayerPreset` (FZMaterialPresetDistanceField L252)
- UIVisualStateGroup `VisualStateGroup` (L200): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `CountdownValue` | Binding |  | setter ImageSource, setter Margin, setter RenderTransformOrigin | A_CountdownValueToMargin, A_CountdownValueToTexturePath, A_CountdownValueToThinOutlineTransformOrigin | 135,149,157 |
| `PART_UISceneContext.LangStr` | Scene context |  | setter Margin | A_LangStrToMarginForDiamond | 175 |
| `Active` **trigger only** | Binding |  | trigger |  | 220 |
| `Text` | Binding |  | FZTextBlock.Text |  | 235 |

- Other bindings (element names, self, templated parent, static sources): 7.
- DataTriggers (2): `Tag [self] = {StaticResource A_Boolean_True}`, `Active = True`
- Local resources (14): Style 4, MappingConverter 4, CubicEase 3, Storyboard 1, UIStoryboard 1, FZMaterialPresetDistanceField 1
- Shared resources referenced (5 distinct, defined outside the file): `A_Boolean_False` x3, `A_Boolean_True` x2, `A_Style_FZTextBlock_HorizonC` x1, `A_DropShadowEffect_DefaultHud` x1, `PART_UISceneContext` x1
- Literal colours (2 distinct): `#FFFFFFFF` x1, `#AAFFFFFF` x1

### HUDActivationControl

- File: `work/stock/UI/Controls/HUDActivationControl.xaml` (489 lines, 31508 bytes); `x:Class` `ForzaUI.HUDActivationControl`; root `<UserControl>`.
- Root attributes: `HorizontalAlignment="Left"`, `VerticalAlignment="Bottom"`, `Margin="0,0,0,507"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- Hosts: `Scenes/Anthem/A_Hud.xaml:86` x:Name=HUDStatusActivation HUDData.Type=HUDStatusActivation HorizontalAlignment=Left VerticalAlignment= Bottom Margin=25,0,0,452
- Named parts (19 outside resources, not counting visual states; 0 inside resources): `OuterPanel` (Grid L266), `TopIconContainer` (Decorator L313), `PART_TopIcon` (ContentControl L326), `IconToLine1Div2d` (FrameworkElement L342), `TopValue` (ContentControl L350), `TopValueContainer` (Decorator L352), `Divider` (ContentControl L360), `Line1ToLine2Div2d` (FrameworkElement L375), `TopValue2` (ContentControl L379), `TopValue2TextContainer` (Decorator L381), `Line2ToHeader2Div2d` (FrameworkElement L393), `TopValue3` (ContentControl L397), `ToButtonPromptDiv2d` (FrameworkElement L408), `PadButtonPromptDiv2d` (FrameworkElement L411), `ActivationButtonControlViewBox` (Viewbox L414), `PART_ActivationButtonControl` (ControllerButtonControl L418), `ControllerButtonLockMaterial` (FZMaterial L425), `ButtonToIntstructionDiv2d` (FrameworkElement L449), `ShowAudioEvent` (AudioEvent L485)

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `NameLine1Text` | Binding |  | trigger x2, setter MultiStringFormatter.Param0, FZTextBlock.Text, FZTextBlock.Visibility, ContentControl.Visibility | A_Converter_TrimInlineMarkup, A_StringToUpper, A_StringVisConverter | 211,223,231,353,360 |
| `NameLine2Text` | Binding |  | trigger x2, setter MultiStringFormatter.Param1, FrameworkElement.Visibility, FZTextBlock.Text, FZTextBlock.Visibility | A_Converter_TrimInlineMarkup, A_StringVisConverter | 212,226,232,375,383 |
| `InstructionText` | Binding |  | setter MultiStringFormatter.Param1, FZTextBlock.Text | A_Converter_TrimInlineMarkup | 242,470 |
| `ActivateCommand.Enabled` | Binding |  | trigger x2, Viewbox.Visibility | A_FZBooleanToVisibilityConverter, A_FZBooleanToVisibilityConverter_Inverse | 253,414,438 |
| `AugmentedRealityData.ObjectType` | Binding |  | ScaleTransform.ScaleX, ScaleTransform.ScaleY | A_MappingConverter_ScaleTransform_Scale_FromDataType | 318 |
| `AugmentedRealityData` | Binding |  | ContentControl.Content x2 |  | 326,371 |
| `PART_UISceneContext.LangStr` | Scene context |  | ContentControl.Margin x2 | A_LangStrToThicknessConverter_Hud_TopValue2_Space, A_LangStrToThicknessConverter_Hud_TopValue_Space | 350,379 |
| `HeaderText` | Binding |  | FrameworkElement.Visibility, FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 393,401 |
| `ActivateCommand` | Binding |  | ControllerButtonControl.Command |  | 418 |
| `CanUseLockIcon` **trigger only** | Binding |  | trigger |  | 439 |

- Other bindings (element names, self, templated parent, static sources): 13.
- DataTriggers (9): `Opacity [element:OuterPanel] = 0` x2, `NameLine1Text = {x:Static Visibility.Visible}`, `NameLine2Text = {x:Static Visibility.Visible}`, `NameLine1Text={x:Static Visibility.Visible} & NameLine2Text={x:Static Visibility.Visible} = multi`, `ActivateCommand.Enabled = False`, `ActivateCommand.Enabled={x:Static Visibility.Visible} & CanUseLockIcon=True = multi`, `Visibility [element:ControllerButtonLockMaterial] = {x:Static Visibility.Visible}`, `Visibility [element:ActivationButtonControlViewBox] = {x:Static Visibility.Visible}`
- Local resources (19): Style 9, MappingConverter 6, Color 2, UIStoryboard 2
- Shared resources referenced (20 distinct, defined outside the file): `A_StringVisConverter` x10, `A_DropShadowEffect_DefaultHud` x5, `A_Style_ContentControl_AnimatedTagSlideFromLeft_HUD` x4, `A_SkewTransform_HUD_Italics` x4, `A_Converter_TrimInlineMarkup` x3, `A_Style_FZTextBlock_HorizonB` x2, `PART_UISceneContext` x2, `A_Style_FZTextBlock_HorizonE` x1, `H_Color_Primary_White` x1, `A_Style_FZTextBlock_HorizonC` x1, `A_Visibility_ShowForHighContrastOnly` x1, `A_Color_ActivationSpatial2DBackground` x1 (+8)
- Textures (1): `Textures/Data_Bound/UI_Symbols/Lock_Light.png`
- Localised strings: `GameOptions2.IDS_QuickChat_ScreenReader_ItemState_Locked`, `Main.IDS_ScreenReader_Format_Tile_DescriptionOnly`, `Main.IDS_ScreenReader_Format_Tile_HeadingAndDescription`, `Main.IDS_ScreenReader_Format_Tile_HeadingOnly`

### HUDAnnaControl

- File: `work/stock/UI/Controls/HUDAnnaControl.xaml` (1806 lines, 134732 bytes); `x:Class` `ForzaUI.HUDAnnaControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `HorizontalAlignment="Left"`, `VerticalAlignment="Bottom"`, `Margin="-4,0,0,-11"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 1429 `RenderTransformOrigin="0.5,0.5"`.
- Layout root children: `<Grid>` L1454 HorizontalAlignment=Left VerticalAlignment=Bottom; `<local:AudioEvent>` L1802 x:Name=AnnaWake; `<local:AudioEvent>` L1803 x:Name=AnnaSleep
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:51` HUDData.Type=HUDStatusAnna; `Scenes/Anthem/A_CarMeetsHud.xaml:285` HUDData.Type=HUDStatusAnna CanShowDestination=False; `Scenes/Anthem/A_CopterHud.xaml:47` HUDData.Type=HUDStatusAnna ElementToTrack=copter_local_player CanShowDestination=False; `Scenes/Anthem/A_Hud.xaml:107` HUDData.Type=HUDStatusAnna; `Scenes/Anthem/A_PropPlacementHud.xaml:986` HUDData.Type=HUDStatusAnna ElementToTrack=prop_placement_camera CanShowDestination=False; `Scenes/Anthem/A_RouteBlueprintCheckpointEditor.xaml:107` HUDData.Type=HUDStatusAnna Visibility=Collapsed; `Scenes/Anthem/A_RouteBlueprintHud.xaml:89` HUDData.Type=HUDStatusAnna
- Named parts (24 outside resources, not counting visual states; 7 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L1429), `VisualStateGroup` (VisualStateGroup L1431), `BottomButtons` (Decorator L1455), `AnnaButton` (Grid L1460), `ControllerButtonControl_Anna` (ControllerButtonControl L1468), `ChatButton` (Grid L1481), `ControllerButtonControl_QuickChat` (ControllerButtonControl L1495), `QuickChatNotificationIcon` (Grid L1537), `RegionEnteredText` (FZTextBlock L1583), `Minimap` (Grid L1588), `MiniMapBackgroundContainerGlow` (FZMaterial L1609), `DestinationContainer` (StackPanel L1620), `AutoDriveContainer` (Grid L1628), `MiniMapView` (MapViewControllerTrackingMiniMap L1648), `PART_MapCustomRenderElement` (MapCustomRenderElement L1663), `MiniMapAnchoredItemsView` (MapViewControllerTrackingMiniMapAnchoring L1674), `PART_MapCustomRenderElementAnchoredItems` (MapCustomRenderElement L1691), `Messages` (Grid L1709), `QuickChatOptions` (CommonListBox L1715), `ItemHost` (StackPanel L1737), `HistoryItems` (StackPanel L1764), `AnnaWake` (AudioEvent L1802), `AnnaSleep` (AudioEvent L1803)
- VisualStateGroup `VisualStateGroup` (L1431): `PART_ShownMinimized`, `PART_ShownFull`, `PART_Hidden`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `CanShowDestination` **trigger only** | Control property |  | trigger x10 |  | 392,400,408,425,439,458,492,743...(10) |
| `DestinationDistance` | Binding |  | trigger x9, setter Visibility, setter Text | A_StringVisConverter | 393,401,409,424,440,457,493,732...(11) |
| `IsAutoDrive` | Binding |  | trigger x11, setter Visibility, setter ImageSource | A_Converter_BoolToVis, A_Converter_IsAutoDriveToImageSource | 399,407,623,627,718,720,788,1241...(13) |
| `IsAnnaVisible` | Binding |  | trigger x7, setter Visibility | A_FZBooleanToVisibilityConverter | 415,422,447,455,512,532,551,1371 |
| `IsQuickChatVisible` | Binding |  | trigger x7, setter Visibility, StackPanel.Visibility | A_FZBooleanToVisibilityConverter | 416,423,448,456,515,536,547,1388...(9) |
| `IsMapVisible` | Binding |  | trigger x5, FZTextBlock.Visibility, Grid.Visibility, Decorator.Visibility | A_FZBooleanToVisibilityConverter, A_FZBooleanToVisibilityConverter_Inverse | 537,552,565,902,926,1583,1588,1762 |
| `IsControllerActiveInput` **trigger only** | Page |  | trigger |  | 579 |
| `ChatCooldown` | Binding |  | setter Visibility, FZMaterial.Visibility, FZTextBlock.Text | A_StringVisConverter, A_StringVisConverter_UseHidden_Inverse | 591,1500,1506 |
| `HasPage` **trigger only** | Binding |  | trigger x14 |  | 613,622,637,646,671,677,695,701...(14) |
| `AnnaRootCommand.Enabled` **trigger only** | Binding |  | trigger x2 |  | 616,708 |
| `CommandsSource` | Binding |  | trigger x4, setter Color | A_Converter_ANNA_MinimapGlowColor, A_Converter_IsSourceQuickChat | 621,645,676,700,1341 |
| `QuickChatCommand.Enabled` **trigger only** | Binding |  | trigger x2 |  | 640,684 |
| `MaskImageSource` | Binding | Header \| OptionsList[] | setter ImageSource |  | 821 |
| `NewDQC` **trigger only** | Binding | Header \| OptionsList[] | trigger |  | 824 |
| `IsSelected` **trigger only** | Binding | Header \| OptionsList[] | trigger x4 |  | 827,834,842,951 |
| `Source` | Binding | Header \| OptionsList[] | setter Color, trigger | A_Converter_ANNA_MenuColour | 829,843 |
| `IsDynamicOption` | Binding | Header \| OptionsList[] | trigger, setter Color | A_Converter_IsDynamicToOptionTextColor | 835,952 |
| `IsMapVisible` **trigger only** | Binding | (ancestor DataContext) | trigger x2 |  | 855,888 |
| `OutlineImageSource` | Binding | OptionsList[] | setter ImageSource |  | 863 |
| `Source` | Binding | OptionsList[] | trigger x5, FZMaterial.Color x2, setter Color, Grid.Visibility, FZMaterial.ImageSource | A_Converter_ANNA_MenuColour, A_Converter_CommunicationCommandSourceToColor, A_Converter_CommunicationCommandSourceToIconColor, A_Converter_CommunicationCommandSourceToImageSource, A_Converter_CommunicationCommandSourceToVisibility, A_Converter_IsSourceQuickChatNonKudos | 865,870,1044,1046,1049,1093,1105,1114...(9) |
| `IsDynamicOption` **trigger only** | Binding | OptionsList[] | trigger |  | 867 |
| `IsLocked` | Binding | OptionsList[] | trigger x3, FZMaterial.Visibility | A_Converter_BoolToVis | 873,976,988,1073 |
| `OptionsList.Count` **trigger only** | Binding | (ancestor DataContext) | trigger | A_CompareConverter | 885 |
| `OptionsList.Count` **trigger only** | Binding |  | trigger x4 | A_CompareConverter | 1001,1004,1007,1010 |
| `Command` | Binding | OptionsList[] | DockPanel.MultiStringFormatter.Param1, FZTextBlock.Text, setter ScreenReader.Line |  | 1059,1081,1129 |
| `ScreenReaderName` **screen reader only** | Binding | OptionsList[] | DockPanel.MultiStringFormatter.Output, setter AncestorPropertySetter.Value |  | 1059,1756 |
| `AnnaItemActivationCommand` | Binding | OptionsList[] | ControllerButtonControl.Command |  | 1064 |
| `IsSelected` **trigger only** | Binding | OptionsList[] | trigger x4 |  | 1092,1104,1113,1122 |
| `IsMapVisible` **trigger only** | HUDDataBinding |  | trigger |  | 1134 |
| `IsSystemMessage` | Binding | HistoryList[] | trigger x2, FZTextBlock.Visibility | A_FZBooleanToVisibilityConverter_Inverse | 1145,1170,1192 |
| `UserProfile.IsLocalPlayer` **trigger only** | Binding | HistoryList[] | trigger x2 |  | 1150,1173 |
| `UserProfile.FormattedGamertag` | Binding | HistoryList[] | FZTextBlock.Text, FZTextBlock.MultiStringFormatter.Param0 |  | 1189,1197 |
| `Message` | Binding | HistoryList[] | FZTextBlock.Text, FZTextBlock.MultiStringFormatter.Param1 |  | 1197 |
| `IsActive` **trigger only** | Binding | HistoryList[] | trigger |  | 1209 |
| `IsMoving` **trigger only** | Binding | HistoryList[] | trigger |  | 1217 |
| `CancelAutoDriveInputState` **trigger only** | Binding |  | trigger x4 |  | 1281,1293,1301,1313 |
| `IsAnnaAvailable` **trigger only** | Binding |  | trigger |  | 1370 |
| `IsQuickChatAvailable` **trigger only** | Binding |  | trigger |  | 1387 |
| `EnteredRegionName` | Binding |  | setter Text |  | 1397 |
| `IsEnteredNewRegion` **trigger only** | Binding |  | trigger |  | 1406 |
| `Vibration.OffsetAngle` | Binding |  | RotateTransform.Angle |  | 1449 |
| `Vibration.OffsetX` | Binding |  | TranslateTransform.X |  | 1450 |
| `Vibration.OffsetY` | Binding |  | TranslateTransform.Y |  | 1450 |
| `AnnaRootCommand` | Binding |  | ControllerButtonControl.Command |  | 1468 |
| `QuickChatCommand` | Binding |  | ControllerButtonControl.Command |  | 1495 |
| `IsNewDQCNotificationVisible` **trigger only** | Binding |  | trigger x2 |  | 1524,1547 |
| `ElementToTrack` | Control property |  | MapViewControllerTrackingMiniMap.ElementToTrack, MapViewControllerTrackingMiniMapAnchoring.ElementToTrack |  | 1648,1674 |
| `MapViewContextDataSource` | Binding |  | MapViewControllerTrackingMiniMap.ViewContextDataSource, MapViewControllerTrackingMiniMapAnchoring.ViewContextDataSource |  | 1648,1674 |
| `OptionsList` | Binding |  | CommonListBox.ItemsSource |  | 1715 |
| `.` | Binding | Header | Grid.Visibility | A_FZBooleanToVisibilityConverter_UseHidden | 1720 |
| `Header` | Binding |  | Grid.DataContext |  | 1720 |
| `CarShortName` | Binding | Header | FZTextBlock.Text |  | 1725 |
| `CarPI` | Binding | Header | Control.BindingProxy.A |  | 1729 |
| `CarClass` | Binding | Header | Control.BindingProxy.B |  | 1729 |
| `HistoryList` | Binding |  | CommonListBox.ItemsSource |  | 1766 |
| `MaxHistoryItemCount` | Binding |  | CommonListBox.Height | A_Converter_TotalMaxHistoryItemHeight | 1766 |
| `RelativeXOffset` (flagged statically hidden; not, see U1) | Binding | HistoryList[] | TranslateTransform.X |  | 1787 |
| `RelativeYOffset` (flagged statically hidden; not, see U1) | Binding | HistoryList[] | TranslateTransform.Y |  | 1787 |

- Other bindings (element names, self, templated parent, static sources): 27.
- DataTriggers (83): `HasPage = True` x6, `CanShowDestination=True & DestinationDistance={x:Static Visibility.Visible} = multi` x4, `OptionsList.Count = 1` x4, `(local:BindingProxy.A) [self] = False` x3, `IsAutoDrive = True` x3, `IsLocked = True` x3, `IsAnnaVisible=False & IsQuickChatVisible=False = multi` x2, `IsAnnaVisible=False & IsQuickChatVisible=False & DestinationDistance={x:Static Visibility.Visible} & CanShowDestination=True = multi` x2, `IsMapVisible=False = multi` x2, `AnnaRootCommand.Enabled = False` x2, `QuickChatCommand.Enabled = False` x2, `CommandsSource=True & HasPage=True = multi` x2, `IsSelected = True` x2, `IsSelected=True & Source={x:Static local:CommunicationCommandSource.DynamicQuickChatKudos} = multi` x2, `IsMapVisible = False` x2, `IsSystemMessage = True` x2, `UserProfile.IsLocalPlayer = True` x2, `HasPage=True & IsAutoDrive=False = multi` x2, `IsNewDQCNotificationVisible = True` x2, `IsAutoDrive=True & CanShowDestination=True & DestinationDistance={x:Static Visibility.Visible} = multi`, `IsAutoDrive=True & CanShowDestination=True & DestinationDistance={x:Static Visibility.Collapsed} = multi`, `IsAnnaVisible = True`, `IsQuickChatVisible = True`, `IsQuickChatVisible=False & IsMapVisible=True = multi`, `IsAnnaVisible=False & IsMapVisible=True = multi`, `IsControllerActiveInput [ancestor:Page] = False`, `IsValid [self] = False`, `CommandsSource={x:Static local:CommunicationCommandSource.ANNA} & HasPage=True & IsAutoDrive=False = multi`, `CommandsSource={x:Static local:CommunicationCommandSource.ANNA} & HasPage=True = multi`, `DestinationDistance={x:Static Visibility.Visible} & CanShowDestination=True = multi`, `CanShowDestination [ancestor:local:HUDAnnaControl] = False`, `NewDQC = True`, `IsSelected=True & IsDynamicOption=True = multi`, `DataContext.IsMapVisible [ancestor:local:CommonListBox] = {StaticResource A_Boolean_False}`, `IsDynamicOption = True`, `Source = {x:Static local:CommunicationCommandSource.DynamicQuickChatKudos}`, `DataContext.OptionsList.Count [relative:{RelativeSource FindAncestor, AncestorType={x:Type local:HUDAnnaControl}}] = 1`, `DataContext.IsMapVisible [relative:{RelativeSource FindAncestor, AncestorType={x:Type local:HUDAnnaControl}}] = False`, `HasPage = False`, `IsSelected=True & Source={x:Static local:CommunicationCommandSource.ANNA} = multi` (+13)
- Local resources (173): Style 44, ImageSource 28, UIStoryboard 25, System:Double 21, MappingConverter 14, Color 9, Duration 7, ImageBrush 6, OffsetKeyTime 3, ColorAlias 2, Storyboard 2, AnglePositionConverter 2, DataTemplate 2, LinearTransformConverter 1, KeyTime 1, FZMaterialPresetRoundtangleStroke 1, DropShadowEffect 1, FZMaterialUVMap 1, FZMaterialPresetGlass 1, AutoScrollSettings 1, FZMaterialPresetRoundtangle 1
- Shared resources referenced (34 distinct, defined outside the file): `A_StringVisConverter` x12, `A_Color_QuickChat_Dynamic` x11, `H_Color_Primary_White` x7, `A_Color_QuickChat_Activated` x7, `A_Boolean_True` x6, `A_FZBooleanToVisibilityConverter` x5, `A_Color_Communication_Disabled` x5, `A_Style_FZTextBlock_HudMedium` x5, `A_Color_HUDAnna_CommandGlassPanel` x5, `A_CompareConverter` x5, `A_Color_Anna_Activated` x3, `A_FZMaterialPreset_Cutout` x2 (+22)
- Textures (41): `Textures/Anthem/HUD/ANNA/AutoDrive_Icon.png`, `Textures/Anthem/HUD/ANNA/Cool_Down_Icon.png`, `Textures/Anthem/HUD/ANNA/List_Item_1of1.png`, `Textures/Anthem/HUD/ANNA/List_Item_1of2.png`, `Textures/Anthem/HUD/ANNA/List_Item_1of3.png`, `Textures/Anthem/HUD/ANNA/List_Item_1of4.png`, `Textures/Anthem/HUD/ANNA/List_Item_2of2.png`, `Textures/Anthem/HUD/ANNA/List_Item_2of3.png`, `Textures/Anthem/HUD/ANNA/List_Item_2of4.png`, `Textures/Anthem/HUD/ANNA/List_Item_3of3.png`, `Textures/Anthem/HUD/ANNA/List_Item_3of4.png`, `Textures/Anthem/HUD/ANNA/List_Item_4of4.png`, `Textures/Anthem/HUD/ANNA/List_Item_Any.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_1of1.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_1of2.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_1of3.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_1of4.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_2of2.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_2of3.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_2of4.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_3of3.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_3of4.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_4of4.png`, `Textures/Anthem/HUD/ANNA/List_Item_Mask_Any.png`, `Textures/Anthem/HUD/ANNA/List_Item_Title_1_Item.png`, `Textures/Anthem/HUD/ANNA/List_Item_Title_2_Items.png`, `Textures/Anthem/HUD/ANNA/List_Item_Title_3_Items.png`, `Textures/Anthem/HUD/ANNA/List_Item_Title_4_Items.png`, `Textures/Anthem/HUD/ANNA/Mini-Map_Border_Full.png`, `Textures/Anthem/HUD/ANNA/Minimap_OpacityMask.png`, `Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_AutoDrive_NoDestination.png`, `Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_AutoDrive_WithDestination.png`, `Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_MapOnly.png`, `Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_MapOnly_WithDestination.png`, `Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_WithDestination.png`, `Textures/Anthem/HUD/ANNA/NorthIndicator.png`, `Textures/Anthem/HUD/ANNA/QuickChat_Event_Icon.png`, `Textures/Anthem/HUD/ANNA/QuickChat_Kudos_Icon.png`, `Textures/Anthem/HUD/ANNA/QuickChat_NewMessage_Icon.png`, `Textures/Anthem/HUD/ANNA/Way_Point_Icon.png`, `Textures/Anthem/Icons/Lock.png`
- Fonts: `Horizon_C` x1
- Literal colours (1 distinct): `#00000000` x2
- Localised strings: `AccessibilityAutoDrive.IDS_AutoDrive_On`, `Anna.IDS_QuickChatHistory_Separator`, `InGame.IDS_ANNA`, `InGame.IDS_CHAT`, `Main.IDS_ScreenReader_ActivateAnna_Format`, `Main.IDS_ScreenReader_ActivateQuickChat_Format`, `Main.IDS_ScreenReader_Format_QuickChatItem`, `Main.IDS_ScreenReader_QuickChatOption_Format`, `Main.IDS_ScreenReader_QuickChatOptionsList_Format_1`, `Main.IDS_ScreenReader_QuickChatOptionsList_Format_2`, `Main.IDS_ScreenReader_QuickChatOptionsList_Format_3`, `Main.IDS_ScreenReader_QuickChatOptionsList_Format_4`
- Statically hidden elements (literal Visibility/Opacity, not targeted by name in this file): `<ContentPresenter>` L1785 Opacity=0 (2 descendants, 2 bindings) (fact-check: not dormant, see U7 second table)
- Shipped modified in this workspace: VCCC-Minimap (UI.zip), VCCC-Minimap-CarSprite (UI.zip, retired), VCCC-Minimap-Classic (UI.zip, retired), VCCC-Minimap-Hidden (UI.zip, retired), VCCC-Minimap-NaviLink (UI.zip, retired), VCCC-Minimap-NorthUp (UI.zip, retired), VCCC-Minimap-Silver (UI.zip, retired), VCCC-Minimap-Yesterday (UI.zip, retired).

### HUDAnnouncementControl

- File: `work/stock/UI/Controls/HUDAnnouncementControl.xaml` (161 lines, 9868 bytes); `x:Class` `ForzaUI.HUDAnnouncementControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `Margin="0,155,0,0"`, `VerticalAlignment="Top"`, `HorizontalAlignment="Center"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 68 `Opacity="0"`.
- Layout root children: `<StackPanel>` L111 x:Name=DisplayPanel Margin=15,0,15,0
- Hosts: `Scenes/Anthem/A_CopterHud.xaml:68` HUDData.Type=HUDStatusAnnouncement; `Scenes/Anthem/A_Hud.xaml:154` HUDData.Type=HUDStatusAnnouncement
- Named parts (6 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L68), `VisualStateGroup` (UIVisualStateGroup L70), `DisplayPanel` (StackPanel L111), `MainTitle` (FZTextBlock L142), `BottomText` (FZTextBlock L154)
- UIVisualStateGroup `VisualStateGroup` (L70): `PART_Shown`, `PART_Hidden`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `TopText` | Binding |  | FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 118 |
| `TopHighlightText` | Binding |  | FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 124 |
| `TopImagePath` | Binding |  | FZMaterial.ImageSource, FZMaterial.Visibility | A_StringVisConverter | 130 |
| `MainTitle` | Binding |  | FZTextBlock.Visibility, FZTextBlock.Text | A_StringVisConverter | 142 |
| `BottomText` | Binding |  | FZTextBlock.Visibility, FZTextBlock.Text | A_StringVisConverter | 154 |

- Other bindings (element names, self, templated parent, static sources): 1.
- Local resources (12): Style 6, CircleEase 2, Double 2, ExponentialEase 1, MappingConverter 1
- Shared resources referenced (4 distinct, defined outside the file): `A_StringVisConverter` x5, `H_Color_Primary_Yellow` x2, `H_Color_Primary_White` x1, `A_DropShadowEffect_DefaultHud` x1
- Textures (1): `Textures/Anthem/HUD/HUDAnnouncement/bottom_line.png`
- Shipped modified in this workspace: VCCC-DarkMode (loose), VCCC-DarkMode-Dim (loose, retired), VCCC-DarkMode-Glass (loose, retired), VCCC-DarkMode-Glass-Light (loose, retired), VCCC-DarkMode-GlassArt (loose), VCCC-DarkMode-GlassArt-Chase (loose), VCCC-DarkMode-Mono (loose, retired), VCCC-DarkMode-Neon (loose, retired), VCCC-DarkMode-Silver (loose), VCCC-DarkMode-Tint (loose, retired), VCCC-DarkMode-Tint60 (loose, retired), VCCC-DarkMode-Tint75 (loose, retired), VCCC-DarkMode-Tint85 (loose, retired).

### HUDChallengeControl

- File: `work/stock/UI/Controls/HUDChallengeControl.xaml` (391 lines, 31279 bytes); `x:Class` `ForzaUI.HUDChallengeControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `RenderTransformOrigin="0.5,0.5"`, `Margin="0,0,0,0"`, `HorizontalAlignment="Left"`, `VerticalAlignment="Top"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<StackPanel>` line 314 `VerticalAlignment="Top"`, `HorizontalAlignment="Right"`, `Width="625"`.
- Layout root children: `<StackPanel>` L338 VerticalAlignment=Top HorizontalAlignment=Left x:Name=PillsContainer
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:83` HUDData.Type=HUDStatusChallenge; `Scenes/Anthem/A_Hud.xaml:171` HUDData.Type=HUDStatusChallenge
- Named parts (5 outside resources, not counting visual states; 4 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (StackPanel L314), `VisualStateGroup` (VisualStateGroup L316), `PillsContainer` (StackPanel L338), `EventFire` (EventFire L387)
- VisualStateGroup `VisualStateGroup` (L316): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `ChallengeType` | Binding | (ancestor DataContext) | setter ImageSource, setter Visibility, setter Margin | A_MappingConverter_ChallengeLogo, A_MappingConverter_ChallengeLogo_Visibility, A_MappingConverter_TimeRemainingMargin | 108,109,143 |
| `IsStuntParty` **trigger only** | Binding | (ancestor DataContext) | trigger x2 |  | 111,145 |
| `ShowMiniMissionItem` | Binding | MiniMissionTimeRemaining \| TimeRemaining | FZMaterial.Margin | A_Converter_TimeRemainingMargin | 152 |
| `Label` | Binding | MiniMissionTimeRemaining \| TimeRemaining | FZMaterial.Visibility, FZTextBlock.Text | A_StringVisConverter | 152,163 |
| `FormattedValue` | Binding | MiniMissionTimeRemaining \| TimeRemaining | FZTextBlock.Text | A_StringToUpper | 165 |
| `ChallengeType` | Binding |  | Control.Visibility x4, setter MinWidth, setter Width, FZTextBlock.Visibility, trigger, ContentControl.Visibility | A_MappingConverter_Current_Visibility, A_MappingConverter_Current_Visibility_CreateFlow, A_MappingConverter_Damage_Visibility, A_MappingConverter_PillWidth, A_MappingConverter_SecondaryProgressVisibility, A_MappingConverter_Target_Remaining_Visibility | 179,188,204,236,346,356,358,367...(9) |
| `IsStuntParty` **trigger only** | Binding |  | trigger x2 |  | 181,190 |
| `Target.Label` | Binding |  | FZTextBlock.Text |  | 203 |
| `Target.FormattedValue` | Binding |  | FZTextBlock.Text | A_StringToUpper | 206 |
| `Current.Label` | Binding |  | FZTextBlock.Text |  | 220 |
| `Current.FormattedValue` | Binding |  | FZTextBlock.Text | A_StringToUpper | 226 |
| `Damage.Label` | Binding |  | FZTextBlock.Text |  | 250 |
| `Damage.Value` | Binding |  | Grid.Width | A_LinearTransformConverter_MaxBarWidth | 254 |
| `ShowCurrent` | Binding |  | Decorator.Visibility x2, trigger | {FZBooleanToVisibilityConverter} | 268,355,366 |
| `ShowTarget` | Binding |  | trigger, Control.Visibility | {FZBooleanToVisibilityConverter} | 269,354 |
| `ShowTimeRemaining` **trigger only** | Binding | TimeRemaining | trigger |  | 280 |
| `ChallengeText` | Binding | StandaloneChallenges[] | ContentControl.Content, ContentControl.Visibility | A_StringVisConverter | 287 |
| `SecondaryProgressCurrent` | Binding |  | FZTextBlock.Text | A_NumUnitConverter_SecondaryProgress | 303 |
| `SecondaryProgressTarget` | Binding |  | FZTextBlock.Text | A_NumUnitConverter_SecondaryProgress | 305 |
| `SecondaryProgressUnits` | Binding |  | FZTextBlock.Text |  | 307 |
| `ChallengeTitle` | Binding |  | StackPanel.Visibility, FZTextBlock.Text | A_StringToUpper, A_StringVisConverter | 339,341 |
| `SceneEnum` | Page |  | StackPanel.Visibility x2 | A_Converter_HUDSceneToVisibility_CreateFlow, A_Converter_HUDSceneToVisibility_Default | 350,363 |
| `TimeRemaining` | Binding |  | Control.DataContext x2 |  | 351,364 |
| `MiniMissionTimeRemaining` | Binding |  | Control.DataContext |  | 352 |
| `ShowMiniMissionItem` | Binding | MiniMissionTimeRemaining | Control.Visibility | A_FZBooleanToVisibilityConverter | 352 |
| `ChallengeObjective` | Binding |  | ContentControl.Content, ContentControl.Visibility | A_StringVisConverter | 375 |
| `StandaloneChallenges` | Binding |  | ItemsControl.ItemsSource |  | 381 |

- Other bindings (element names, self, templated parent, static sources): 4.
- DataTriggers (7): `DataContext.IsStuntParty [ancestor:UserControl] = True` x2, `IsStuntParty = True` x2, `ChallengeType = {x:Static local:HUDChallengeType.DamageControl}`, `ShowCurrent=False & ShowTarget=False = multi`, `ShowTimeRemaining = False`
- Local resources (41): Style 13, MappingConverter 13, ControlTemplate 5, Thickness 3, Double 2, System:Double 1, LinearTransformConverter 1, Color 1, DataTemplate 1, NumUnitConverter 1
- Shared resources referenced (10 distinct, defined outside the file): `A_StringVisConverter` x4, `A_StringToUpper` x4, `A_SkewTransform_HUD_Italics` x2, `A_Template_Control_HudInstruction` x2, `A_Style_FZTextBlock_HUDBase` x1, `A_Color_HUD_HighlightText` x1, `A_Style_FZMaterial_DarkGlassHudItem` x1, `A_Color_HUD_Text` x1, `A_Color_HUD_AlternateText` x1, `A_FZBooleanToVisibilityConverter` x1
- Textures (2): `Textures/Data_Bound/HUD/ChallengeType/Chase.png`, `Textures/Data_Bound/HUD/ChallengeType/Stunt_Party_Logo.png`
- Localised strings: `BucketList.IDS_HUD_TargetRemaining`

### HUDConvertibleControl

- File: `work/stock/UI/Controls/HUDConvertibleControl.xaml` (197 lines, 11136 bytes); `x:Class` `ForzaUI.HUDConvertibleControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `HorizontalAlignment="Right"`, `VerticalAlignment="Bottom"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 138.
- Layout root children: `<StackPanel>` L161 Margin=0,0,0,-8
- Hosts: `Scenes/Anthem/A_Hud.xaml:112` HUDData.Type=HUDStatusConvertible VerticalAlignment=Bottom HorizontalAlignment=Right
- Named parts (5 outside resources, not counting visual states; 2 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L138), `VisualStateGroup` (VisualStateGroup L140), `ConvertibleIcon` (FZMaterial L165), `ControllerButtonControl_Convertible` (ControllerButtonControl L188)
- VisualStateGroup `VisualStateGroup` (L140): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `CanStartAnimation` **trigger only** | Binding |  | trigger x2 |  | 20,40 |
| `StateName1` | Binding |  | trigger x2, FZTextBlock.Text | A_StringVisConverter | 25,56,181 |
| `StateName2` | Binding |  | trigger x2, FZTextBlock.Text | A_StringVisConverter | 26,57,173 |
| `ConvertibleState` | Binding |  | trigger x2, FZTextBlock.Color x2 | A_Converter_ConvertibleStateToState1Color, A_Converter_ConvertibleStateToState2Color | 110,125,173,181 |
| `IsConvertibleVisible` | Binding |  | StackPanel.Visibility | A_FZBooleanToVisibilityConverter | 161 |
| `ConvertibleTriggerCommand` | Binding |  | ControllerButtonControl.Command |  | 188 |

- Other bindings (element names, self, templated parent, static sources): 1.
- DataTriggers (6): `CanStartAnimation = False` x2, `StateName1={x:Static Visibility.Visible} & StateName2={x:Static Visibility.Visible} = multi` x2, `ConvertibleState = {x:Static local:ConvertibleState.Closing}`, `ConvertibleState = {x:Static local:ConvertibleState.Opening}`
- Local resources (13): Style 7, Color 2, MappingConverter 2, FZMaterialPresetRoundtangleStroke 1, Storyboard 1
- Shared resources referenced (8 distinct, defined outside the file): `A_StringVisConverter` x4, `A_Color_HUD_Text_NoBackground` x1, `A_Color_HUD_FadedText` x1, `A_Style_ControllerButtonControl_Standalone` x1, `A_Style_FZMaterial_GlassPanel_NonInteractive` x1, `A_FZMaterialPresetGlassRoundtangle_GlassPanel_OuterAll3px` x1, `A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px` x1, `A_FZBooleanToVisibilityConverter` x1
- Textures (1): `Textures/Anthem/HUD/HUD_Convertible_Icon.png`
- Literal colours (1 distinct): `#80A6A8AB` x1

### HUDCreationInfoControl

- File: `work/stock/UI/Controls/HUDCreationInfoControl.xaml` (101 lines, 6221 bytes); `x:Class` `ForzaUI.HUDCreationInfoControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `Margin="0,23,0,0"`, `VerticalAlignment="Top"`, `HorizontalAlignment="Left"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 49.
- Layout root children: `<StackPanel>` L90 x:Name=DisplayPanel
- Hosts: `Scenes/Anthem/A_Hud.xaml:137` HUDData.Type=HUDStatusCreationInfo; `Scenes/Anthem/A_PropPlacementHud.xaml:752` HUDData.Type=HUDStatusCreationInfo
- Named parts (4 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L49), `VisualStateGroup` (UIVisualStateGroup L51), `DisplayPanel` (StackPanel L90)
- UIVisualStateGroup `VisualStateGroup` (L51): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `ActivateCommand` | Binding |  | Control.BindingProxy.A |  | 97 |

- Other bindings (element names, self, templated parent, static sources): 1.
- Local resources (7): Style 4, CircleEase 2, ExponentialEase 1
- Shared resources referenced (5 distinct, defined outside the file): `A_DropShadowEffect_DefaultHud` x1, `H_Color_Primary_Black` x1, `H_Color_Primary_Yellow` x1, `H_Color_Primary_White` x1, `A_ControlTemplate_CreationInfo_Content` x1

### HUDCurrencyAwardControl

- File: `work/stock/UI/Controls/HUDCurrencyAwardControl.xaml` (123 lines, 8993 bytes); `x:Class` `ForzaUI.HUDCurrencyAwardControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `Margin="490,0,0,0"`, `VerticalAlignment="Center"`, `HorizontalAlignment="Left"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 58 `VerticalAlignment="Top"`, `HorizontalAlignment="Center"`.
- Layout root children: `<StackPanel>` L93 x:Name=MainPanel HorizontalAlignment=Right
- Hosts: `Scenes/Anthem/A_Hud.xaml:158` HUDData.Type=HUDStatusCurrencyAward
- Named parts (4 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L58), `VisualStateGroup` (UIVisualStateGroup L60), `MainPanel` (StackPanel L93)
- UIVisualStateGroup `VisualStateGroup` (L60): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `ReasonString` | Binding |  | FZTextBlock.Text |  | 97 |
| `Type` | Binding |  | Control.Visibility, FZTextBlock.Text, FZTextBlock.Visibility | H_Converter_CurrencyTypeToCreditsIconVisibility, H_CurrencyTypeToUnitString, H_CurrencyType_HiddenInEventLab | 99,109 |
| `Earned` | Binding |  | FZTextBlock.Text | A_NumUnitConverter_XPConverterSpecific | 103 |
| `XAMLHUDColorType` | Binding |  | FZTextBlock.Color | H_ColorType_To_XAMLHUDColor | 103 |

- Other bindings (element names, self, templated parent, static sources): 1.
- Local resources (9): MappingConverter 4, CircleEase 2, Style 2, NumUnitConverter 1
- Shared resources referenced (7 distinct, defined outside the file): `H_Color_Primary_White` x3, `A_SkewTransform_HUD_Italics` x3, `A_Style_FZTextBlock_HudMedium_Tight` x2, `H_Color_Primary_Yellow` x1, `H_Color_Primary_Pink` x1, `H_Color_Primary_Purple` x1, `H_Style_Control_CreditsIcon` x1
- Fonts: `Horizon_A` x1
- Literal colours (3 distinct): `#FFFF6060` x1, `#FF1DFF8F` x1, `#FF6060FF` x1
- Localised strings: `UnitStrings.IDS_Units_Kudos_Label`, `UnitStrings.IDS_Units_XP_Label`

### HUDDriveToEventControl

- File: `work/stock/UI/Controls/HUDDriveToEventControl.xaml` (124 lines, 8384 bytes); `x:Class` `ForzaUI.HUDDriveToEventControl`; root `<UserControl>`.
- Root attributes: `HorizontalAlignment="Left"`, `VerticalAlignment="Top"`, `Margin="0,0,0,0"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 96.
- Layout root children: `<Decorator>` L109
- Hosts: `Scenes/Anthem/A_Hud.xaml:163` HUDData.Type=HUDStatusNetworkRoadTripDestinationDrive
- Named parts (3 outside resources, not counting visual states; 0 inside resources): `PART_LayoutRoot` (Grid L96), `TimePanel` (StackPanel L110), `Time` (FZTextBlock L115)
- VisualStateGroup `(unnamed)` (L98): `PART_Hidden`, `PART_Countdown`, `PART_CountdownWarning`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `InstructionText` | Binding |  | FZTextBlock.Text |  | 111 |
| `Time` | Binding |  | FZTextBlock.Text |  | 115 |
| `ShowTime` | Binding |  | FZTextBlock.Visibility | A_FZBooleanToVisibilityConverter | 115 |

- Other bindings (element names, self, templated parent, static sources): 1.
- Local resources (11): Storyboard 6, CircleEase 2, Duration 1, BackEase 1, Style 1
- Shared resources referenced (5 distinct, defined outside the file): `A_Color_Tile_Selected` x2, `A_SkewTransform_HUD_Italics` x1, `A_Style_FZTextBlock_HudMedium` x1, `A_Style_FZTextBlock_HudLarge` x1, `A_FZBooleanToVisibilityConverter` x1
- Literal colours (1 distinct): `#FFFF6000` x1

### HUDEliminatorCarGradeControl

- File: `work/stock/UI/Controls/HUDEliminatorCarGradeControl.xaml` (45 lines, 2346 bytes); `x:Class` `ForzaUI.HUDEliminatorCarGradeControl`; root `<UserControl>`.
- Root attributes: `HorizontalAlignment="Right"`, `VerticalAlignment="Top"`, `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 20.
- Layout root children: `<StackPanel>` L38 VerticalAlignment=Top HorizontalAlignment=Right Margin=0,1,0,20
- Hosts: `Scenes/Anthem/A_Hud.xaml:147` HUDData.Type=HUDStatusEliminatorCarGrade
- Named parts (3 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L20), `VisualStateGroup` (VisualStateGroup L23)
- VisualStateGroup `VisualStateGroup` (L23): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `TopString` | Binding |  | FZTextBlock.Text | A_StringToUpper | 40 |
| `EliminatorCarInfo` | Binding |  | Control.DataContext |  | 42 |

- Other bindings (element names, self, templated parent, static sources): 1.
- Shared resources referenced (4 distinct, defined outside the file): `A_SkewTransform_HUD_Italics` x1, `A_StringToUpper` x1, `A_Style_FZTextBlock_HudMediumLarge_Tight` x1, `A_Style_Control_EliminatorCar_GradeAlignedRight` x1
- Fonts: `Horizon_A` x1

### HUDEliminatorProgressControl

- File: `work/stock/UI/Controls/HUDEliminatorProgressControl.xaml` (201 lines, 14915 bytes); `x:Class` `ForzaUI.HUDEliminatorProgressControl`; root `<UserControl>`.
- Root attributes: `HorizontalAlignment="Left"`, `VerticalAlignment="Top"`, `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 158.
- Layout root children: `<StackPanel>` L175 VerticalAlignment=Center HorizontalAlignment=Left Margin=0,1,0,20
- Hosts: `Scenes/Anthem/A_Hud.xaml:124` HUDData.Type=HUDStatusEliminatorProgress VerticalAlignment=Top
- Named parts (3 outside resources, not counting visual states; 2 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L158), `VisualStateGroup` (VisualStateGroup L161)
- VisualStateGroup `VisualStateGroup` (L161): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `Progress` | Binding |  | FZTextBlock.Text |  | 20 |
| `Units` | Binding |  | FZTextBlock.Text |  | 23 |
| `EliminatorPhase` | Binding |  | trigger, CommonListBox.Visibility, Control.Visibility | A_Converter_EliminatorPhase_Active, A_Converter_EliminatorPhase_Collapsed_In_LastRace, A_Converter_EliminatorPhase_Collapsed_No_New_Changes | 44,177,198 |
| `Label` | Binding | Items[] | FZTextBlock.Text |  | 56 |
| `Value` | Binding | Items[] | FZTextBlock.Text |  | 57 |
| `TimeOut` | Binding |  | trigger x7, FZMaterial.Visibility, Grid.Width | A_CompareConverter, A_Converter_VisibleIfGreaterThanZero, A_LinearTransformConverter_MaxBarWidth | 94,99,104,109,114,119,124,136...(9) |
| `Items` | Binding |  | CommonListBox.ItemsSource |  | 177 |
| `Enabled` | Binding | Items[] | ContentPresenter.Visibility | A_FZBooleanToVisibilityConverter | 190 |

- Other bindings (element names, self, templated parent, static sources): 9.
- DataTriggers (8): `TimeOut = {x:Static local:CompareResult.GreaterThan}` x7, `EliminatorPhase = {StaticResource A_Boolean_True}`
- Local resources (23): System:Int32 8, Style 4, MappingConverter 3, ControlTemplate 2, Thickness 1, DataTemplate 1, MultiConverter 1, FZMaterialPresetRoundtangle 1, LinearTransformConverter 1, Color 1
- Shared resources referenced (20 distinct, defined outside the file): `A_CompareConverter` x8, `A_NumUnitConverter_Percent` x7, `A_Boolean_True` x2, `A_Double_HUDProgressItem_Width` x2, `A_Style_FZTextBlock_HUDProgressItem_Label` x2, `A_SkewTransform_HUD_Italics` x1, `A_Style_FZTextBlock_HudVeryLarge_Tight` x1, `A_Style_FZTextBlock_HudMediumLarge_Tight` x1, `A_Boolean_False` x1, `A_Style_FZMaterial_GlassHudItem` x1, `A_Style_FZTextBlock_HUDProgressItem_Value` x1, `A_Style_FZMaterial_HighlightHudItem` x1 (+8)
- Fonts: `Horizon_A` x2
- Localised strings: `InGame.IDS_Eliminator_Progress_TimeOut`, `InGame.IDS_Eliminator_ScreenReader_PercentTimeRemaining`

### HUDEliminatorUpgradeChoiceControl

- File: `work/stock/UI/Controls/HUDEliminatorUpgradeChoiceControl.xaml` (905 lines, 69300 bytes); `x:Class` `ForzaUI.HUDEliminatorUpgradeChoiceControl`; root `<UserControl>`.
- Root attributes: `HorizontalAlignment="Center"`, `VerticalAlignment="Bottom"`, `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Decorator>` line 702.
- Layout root children: `<Grid>` L741 x:Name=Container
- Hosts: `Scenes/Anthem/A_Hud.xaml:175` HUDData.Type=HUDStatusEliminatorUpgradeChoiceBase
- Named parts (13 outside resources, not counting visual states; 24 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Decorator L702), `VisualStateGroup` (UIVisualStateGroup L704), `Container` (Grid L741), `ChoiceCollection` (Grid L742), `SlamGlow` (FZMaterial L743), `LeftChoiceContainer` (Decorator L751), `LeftChoice` (Control L752), `RightChoiceContainer` (Decorator L755), `RightChoice` (Control L756), `InputDial` (Control L759), `SlamSheen` (FZMaterial L765), `DownChoice` (StackPanel L779)
- UIVisualStateGroup `VisualStateGroup` (L704): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `CarGrade` | Binding | LeftChoice.CarInfo \| RightChoice.CarInfo | FZMaterial.Color x2, FZMaterial.Preset, FZMaterial.ImageSourceNoPreload | A_Converter_Grade_To_BaseColor, A_Converter_Grade_To_BaseColor_Dark, A_Converter_Grade_To_Preset, A_Converter_HUD_CarGradeLevelTexture | 134,142,154,185 |
| `CarDisplayName` | Binding | LeftChoice.CarInfo \| RightChoice.CarInfo | FZTextBlock.Text | A_StringToUpper | 219 |
| `ActivateChoiceCommand` | Binding | DownChoice \| LeftChoice \| RightChoice | setter Command |  | 405 |
| `.` | Binding | DownChoice.ActivateChoiceCommand \| LeftChoice.ActivateChoiceCommand \| RightChoice.ActivateChoiceCommand | setter Visibility | A_FZBooleanToVisibilityConverter | 413 |
| `ShouldShowAsDpad` | Binding |  | trigger, Grid.Visibility, StackPanel.Visibility, Decorator.Visibility | A_FZBooleanToVisibilityConverter, A_FZBooleanToVisibilityConverter_Inverse | 450,490,499,781 |
| `CarInfo` | Binding | LeftChoice \| RightChoice | setter Visibility | A_FZBooleanToVisibilityConverter | 460 |
| `CarInfo.CarGrade` | Binding | LeftChoice \| RightChoice | setter Color | A_Converter_Grade_To_BaseColor | 463 |
| `LeftChoice.ActivateChoiceCommand` | Binding |  | FZMaterial.DataContext |  | 493 |
| `RightChoice.ActivateChoiceCommand` | Binding |  | FZMaterial.DataContext |  | 494 |
| `DownChoice.ActivateChoiceCommand` | Binding |  | FZMaterial.DataContext |  | 495 |
| `LeftChoice` | Binding |  | FZMaterial.DataContext x2, setter DataContext x2, ControllerButtonControl.DataContext, trigger, Decorator.Visibility | A_FZBooleanToVisibilityConverter_UseHidden | 505,525,530,683,688,689,751 |
| `RightChoice` | Binding |  | FZMaterial.DataContext x2, setter DataContext x2, ControllerButtonControl.DataContext, trigger, Decorator.Visibility | A_FZBooleanToVisibilityConverter_UseHidden | 511,520,540,684,685,687,755 |
| `RemainingTimeRatio` | Binding |  | FZMaterial.Visibility, FZMaterialPresetRadialBar.Ratio | A_Converter_NullCollapsed | 551,558 |
| `LeftChoice.CarInfo` | Binding |  | Control.DataContext |  | 752 |
| `RightChoice.CarInfo` | Binding |  | Control.DataContext |  | 756 |
| `DownChoice` | Binding |  | StackPanel.Visibility, ControllerButtonControl.DataContext | A_FZBooleanToVisibilityConverter_UseHidden | 779,782 |

- Other bindings (element names, self, templated parent, static sources): 5.
- DataTriggers (4): `. [source:A_Visibility_ShowForHighContrastOnly] = {x:Static Visibility.Visible}`, `ShouldShowAsDpad = True`, `LeftChoice = {x:Null}`, `RightChoice = {x:Null}`
- Property triggers (1): `Visibility=Visible`
- Local resources (40): Style 11, DoubleAnimationUsingKeyFrames 6, SineEase 3, UIStoryboard 3, CircleEase 2, ImageSource 2, ControlTemplate 2, HorizontalAlignment 2, Dock 2, TransformGroup 2, QuadraticEase 1, QuinticEase 1, FZMaterialPresetRoundtangle 1, System:Double 1, MappingConverter 1
- Shared resources referenced (17 distinct, defined outside the file): `A_FZMaterialPresetAdditive` x6, `A_FZBooleanToVisibilityConverter` x3, `A_FZBooleanToVisibilityConverter_UseHidden` x3, `A_Converter_Grade_To_BaseColor` x2, `A_SkewTransform_HUD_Italics` x2, `A_StringToUpper` x2, `A_FZBooleanToVisibilityConverter_Inverse` x2, `A_FZMaterialPreset_FlatPanel_Base` x1, `A_Style_FZTextBlock_HUDBase` x1, `A_AutoScrollSettings_HUDText` x1, `A_Visibility_ShowForHighContrastOnly` x1, `A_Effect_HighContrastModeDropShadow_Large` x1 (+5)
- Textures (9): `Textures/Anthem/TextureMaskGradients/Diagonal_Gradient.png`, `Textures/Data_Bound/Eliminator/TextureMasks/SlamSheenMask.png`, `Textures/Data_Bound/Eliminator/UpgradeWidget/CarNameRibbon.png`, `Textures/Data_Bound/Eliminator/UpgradeWidget/LVLNumberBack.png`, `Textures/Data_Bound/Eliminator/UpgradeWidget/SelectGlow.png`, `Textures/Data_Bound/Eliminator/UpgradeWidget/SelectPulse.png`, `Textures/Data_Bound/Eliminator/UpgradeWidget/SelectSheen.png`, `Textures/Data_Bound/Eliminator/UpgradeWidget/SpikeCircleBack.png`, `Textures/Data_Bound/Eliminator/UpgradeWidget/SpikeCircleFront.png`
- Fonts: `Horizon_A` x1
- Literal colours (2 distinct): `#FFFFFFFF` x1, `#66FFFFFF` x1
- Localised strings: `HelpButtons.IDS_Cancel`
- Statically hidden elements (literal Visibility/Opacity, not targeted by name in this file): `<FZMaterial>` `SlamGlow` L743 Opacity=0 (2 descendants, 0 bindings) (fact-check: not dormant, see U7 second table)

### HUDFullscreenTitleControl

- File: `work/stock/UI/Controls/HUDFullscreenTitleControl.xaml` (67 lines, 5003 bytes); `x:Class` `ForzaUI.HUDFullscreenTitleControl`; root `<UserControl>`.
- Root attributes: `HorizontalAlignment="Center"`, `VerticalAlignment="Center"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 10 `RenderTransformOrigin="0.5,0.5"`, `MaxWidth="1440"`.
- Layout root children: `<StackPanel>` L56
- Hosts: `Scenes/Anthem/A_NotificationLayer.xaml:946` HUDData.Type=HUDStatusFullscreenTitle
- Named parts (5 outside resources, not counting visual states; 0 inside resources): `PART_LayoutRoot` (Grid L10), `TextScaler` (ScaleTransform L13), `VisualStateGroup` (UIVisualStateGroup L20), `Title` (FZTextBlock L57), `SubTitle` (FZTextBlock L60)
- UIVisualStateGroup `VisualStateGroup` (L20): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `Title` | Binding |  | FZTextBlock.Text |  | 57 |
| `SubTitle` | Binding |  | FZTextBlock.Text |  | 60 |

- Other bindings (element names, self, templated parent, static sources): 3.
- Shared resources referenced (7 distinct, defined outside the file): `A_LoadingScreenText_Opacity_Shown` x4, `A_LoadingScreenText_Scale_Minimum` x2, `A_LoadingScreenText_TrackingAdjust_Minimum` x2, `A_LoadingScreenText_TrackingAdjust_Maximum` x2, `A_LoadingScreenText_Scale_Maximum` x1, `A_Style_FZTextBlock_TransitionTitle` x1, `A_Style_FZTextBlock_TransitionSubTitle` x1
- Shipped modified in this workspace: VCCC-DarkMode (loose), VCCC-DarkMode-Dim (loose, retired), VCCC-DarkMode-Glass (loose, retired), VCCC-DarkMode-Glass-Light (loose, retired), VCCC-DarkMode-GlassArt (loose), VCCC-DarkMode-GlassArt-Chase (loose), VCCC-DarkMode-Mono (loose, retired), VCCC-DarkMode-Neon (loose, retired), VCCC-DarkMode-Silver (loose), VCCC-DarkMode-Tint (loose, retired), VCCC-DarkMode-Tint60 (loose, retired), VCCC-DarkMode-Tint75 (loose, retired), VCCC-DarkMode-Tint85 (loose, retired).

### HUDHideSeekCompassControl

- File: `work/stock/UI/Controls/HUDHideSeekCompassControl.xaml` (481 lines, 31285 bytes); `x:Class` `ForzaUI.HUDHideSeekCompassControl`; root `<UserControl>`.
- Root attributes: `HorizontalAlignment="Center"`, `VerticalAlignment="Bottom"`, `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 381.
- Layout root children: `<Grid>` L397 HorizontalAlignment=Center VerticalAlignment=Center
- Hosts: `Scenes/Anthem/A_Hud.xaml:191` HUDData.Type=HUDStatusHideSeekCompass HorizontalAlignment=Center Margin=0,0,0,-58 local:BindingProxy.A={Binding (local:BlendValue.Blend), ElementName=SubtitleSpaceMakerCompass}
- Named parts (4 outside resources, not counting visual states; 6 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L381), `VisualStateGroup` (VisualStateGroup L383), `CompassIndicator` (FZMaterial L432)
- VisualStateGroup `VisualStateGroup` (L383): `Hidden`, `Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `CompassRatio` | Binding |  | FZMaterialPresetRadialBar.Ratio |  | 137 |
| `CompassState` | Binding |  | trigger x2, FZMaterial.Visibility x2, FZTextBlock.Visibility | A_MappingConverter_DisabledStateToVisible, A_MappingConverter_DisabledStateToVisible_Inverse | 145,177,432,452,472 |
| `HiderDetectionAnimationState` **trigger only** | Binding |  | trigger |  | 209 |
| `HiderDetection` | Binding |  | ProgressBar.Value |  | 244 |
| `IsTargetZoneLocked` | Binding |  | FZMaterial.Opacity, FZTextBlock.Opacity, FZMaterial.Visibility, Grid.Visibility | A_Converter_IsTargetZoneLocked_To_DimOpacity, A_Converter_IsTargetZoneLocked_To_Visible, A_Converter_IsTargetZoneLocked_To_Visible_Inverse | 255,261,276,280 |
| `HiderProgressToGoal` | Binding |  | ProgressBar.Value |  | 267 |
| `IsLocalPlayerHider` | Binding |  | Control.Margin x2, trigger, Grid.Visibility, Decorator.Visibility | A_MappingConverter_IsHider_To_HidersProgressBarMargin, A_MappingConverter_IsHider_To_SeekerDetectionBarMargin, A_MappingConverter_IsHider_To_Visible_Inverse | 326,402,461,465,471 |
| `Angle` | Binding |  | RotateTransform.Angle |  | 438 |
| `CompassBlockedRemainingTime` | Binding |  | FZTextBlock.Text |  | 472 |

- Other bindings (element names, self, templated parent, static sources): 5.
- DataTriggers (5): `CompassState = {x:Static local:CompassStateEnum.Close}` x2, `HiderDetectionAnimationState = {x:Static local:HiderDetectionAnimationState.Animating}`, `IsLocalPlayerHider = True`, `A [source:A_GlobalStorageValue_SubtitlesHeight_BlendValue] = {x:Static local:CompareResult.GreaterThan}`
- Local resources (44): MappingConverter 9, Style 6, OffsetKeyTime 6, Double 5, MultiConverter 3, UIStoryboard 3, ControlTemplate 3, KeyTime 2, CubicEase 2, Color 1, FZMaterialPresetRadialBar 1, CornerRadius 1, FZMaterialPresetRoundtangle 1, ExponentialEase 1
- Shared resources referenced (9 distinct, defined outside the file): `H_Color_Primary_White` x9, `A_Color_ClearGlass` x2, `H_Double_One` x2, `A_GlobalStorageValue_SubtitlesHeight_BlendValue` x2, `A_Style_FZTextBlock_HorizonA` x1, `A_DropShadowEffect_DefaultHud` x1, `A_Transform_Italic` x1, `H_Color_Glass_Purple_20pc` x1, `A_CompareConverter` x1
- Textures (8): `Textures/Data_Bound/Hide_Seek/Compass/backing/hider_backing.png`, `Textures/Data_Bound/Hide_Seek/Compass/backing/seeker_backing.png`, `Textures/Data_Bound/Hide_Seek/Compass/compass_blocked.png`, `Textures/Data_Bound/Hide_Seek/Compass/progress_bars/blank_bar.png`, `Textures/Data_Bound/Hide_Seek/Compass/progress_bars/detection_icon.png`, `Textures/Data_Bound/Hide_Seek/Compass/progress_bars/hider_fill.png`, `Textures/Data_Bound/Hide_Seek/Compass/progress_bars/progress_icon.png`, `Textures/Data_Bound/Hide_Seek/Compass/progress_bars/seeker_fill.png`
- Literal colours (1 distinct): `#00FFFFFF` x1
- Localised strings: `HideSeek.IDS_ProgressStatus_HiderProgress`, `HideSeek.IDS_ProgressStatus_SeekerProgress`
- Statically hidden elements (literal Visibility/Opacity, not targeted by name in this file): `<FZMaterial>` L442 Visibility=Collapsed (3 descendants, 0 bindings) (fact-check: not dormant, see U7 second table)

### HUDHideSeekProgressControl

- File: `work/stock/UI/Controls/HUDHideSeekProgressControl.xaml` (226 lines, 15706 bytes); `x:Class` `ForzaUI.HUDHideSeekProgressControl`; root `<UserControl>`.
- Root attributes: `HorizontalAlignment="Left"`, `VerticalAlignment="Top"`, `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 198.
- Layout root children: `<StackPanel>` L214 VerticalAlignment=Center HorizontalAlignment=Left Margin=0,1,0,20
- Hosts: `Scenes/Anthem/A_Hud.xaml:127` HUDData.Type=HUDStatusHideSeekProgress VerticalAlignment=Top
- Named parts (3 outside resources, not counting visual states; 6 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L198), `VisualStateGroup` (VisualStateGroup L200)
- VisualStateGroup `VisualStateGroup` (L200): `Hidden`, `Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `IsTargetZoneLocked` **trigger only** | Binding |  | trigger |  | 32 |
| `IsLocalPlayerHider` | Binding |  | FZMaterial.ImageSource x2, FZTextBlock.Text | A_MappingConverter_IsLocalPlayerHider_To_BarText, A_MappingConverter_IsLocalPlayerHider_To_LeftSideImageSource, A_MappingConverter_IsLocalPlayerHider_To_RightSideImageSource | 129,155,176 |
| `RechargingRatio` | Binding |  | ProgressBar.Value |  | 133 |
| `CountdownRemainingTimeString` | Binding |  | FZTextBlock.Text |  | 151 |
| `CountdownActive` **trigger only** | Binding |  | trigger x2 |  | 181,189 |
| `RemainingTime` | Binding |  | FZTextBlock.Text |  | 216 |

- Other bindings (element names, self, templated parent, static sources): 1.
- DataTriggers (3): `IsTargetZoneLocked = True`, `CountdownActive = False`, `CountdownActive = True`
- Local resources (15): Style 3, MappingConverter 3, OffsetKeyTime 2, ExponentialEase 2, CircleEase 2, KeyTime 1, UIStoryboard 1, ControlTemplate 1
- Shared resources referenced (11 distinct, defined outside the file): `H_Color_Primary_White` x4, `A_DropShadowEffect_DefaultHud` x3, `A_Boolean_True` x3, `A_Boolean_False` x3, `A_Style_FZTextBlock_HorizonA` x2, `A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base` x2, `H_Double_One` x1, `H_Color_Glass_Purple_20pc` x1, `H_Color_Glass_Purple_60pc` x1, `A_Style_ControllerButtonControl_Standalone` x1, `A_Transform_Italic` x1
- Textures (4): `Textures/Data_Bound/Hide_Seek/Progress_HUD/hider_chasebreak.png`, `Textures/Data_Bound/Hide_Seek/Progress_HUD/hider_chasebreak_end.png`, `Textures/Data_Bound/Hide_Seek/Progress_HUD/seeker_ping.png`, `Textures/Data_Bound/Hide_Seek/Progress_HUD/seeker_ping_end.png`
- Localised strings: `HideSeek.IDS_ProgressStatus_Available`, `HideSeek.IDS_ProgressStatus_ChaseBreaker`, `HideSeek.IDS_ProgressStatus_HiderPing`, `HideSeek.IDS_ProgressStatus_TargetUnlockTimeRemaining`, `HideSeek.IDS_ProgressStatus_TimeRemaining`

### HUDInfoFeedControl

- File: `work/stock/UI/Controls/HUDInfoFeedControl.xaml` (147 lines, 9514 bytes); `x:Class` `ForzaUI.HUDInfoFeedControl`; root `<UserControl>`.
- Root attributes: `HorizontalAlignment="Left"`, `VerticalAlignment="Bottom"`, `Margin="0,0,0,312"`, `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 116.
- Layout root children: `<local:TickerItemsControl>` L133 x:Name=Carousel VerticalAlignment=Bottom
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:62` HUDData.Type=HUDStatusInfoFeed; `Scenes/Anthem/A_Hud.xaml:91` HUDData.Type=HUDStatusInfoFeed
- Named parts (4 outside resources, not counting visual states; 1 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L116), `VisualStateGroup` (VisualStateGroup L118), `Carousel` (TickerItemsControl L133)
- VisualStateGroup `VisualStateGroup` (L118): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `Message` | Binding |  | FZMaterial.Visibility, FZTextBlock.Text | A_StringVisConverter | 104,106 |
| `ActiveCollection` | Binding |  | TickerItemsControl.ItemsSource |  | 133 |

- Other bindings (element names, self, templated parent, static sources): 1.
- Local resources (14): Style 11, FZMaterialPresetGlassRoundtangle 2, MappingConverter 1
- Shared resources referenced (10 distinct, defined outside the file): `A_Color_Eliminator` x2, `A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base` x2, `A_Color_EliminatorCarGrade_Tier1_GradientA` x1, `A_Color_EliminatorCarGrade_Tier2_GradientA` x1, `A_Color_EliminatorCarGrade_Tier3_GradientA` x1, `A_Color_EliminatorCarGrade_Tier4_GradientA` x1, `A_CornerRadius_Outer_All` x1, `A_Color_GlassPanel_NonInteractive` x1, `A_StringVisConverter` x1, `A_Color_White` x1
- Textures (4): `Textures/Data_Bound/Eliminator/InfoFeed/ArenaWall.png`, `Textures/Data_Bound/Eliminator/InfoFeed/DNF.png`, `Textures/Data_Bound/Eliminator/InfoFeed/Eliminated.png`, `Textures/Data_Bound/Eliminator/InfoFeed/NewCar.png`
- Fonts: `Horizon_A` x1
- Shipped modified in this workspace: VCCC-DarkMode (loose), VCCC-DarkMode-Dim (loose, retired), VCCC-DarkMode-Glass (loose, retired), VCCC-DarkMode-Glass-Light (loose, retired), VCCC-DarkMode-GlassArt (loose), VCCC-DarkMode-GlassArt-Chase (loose), VCCC-DarkMode-Mono (loose, retired), VCCC-DarkMode-Neon (loose, retired), VCCC-DarkMode-Silver (loose), VCCC-DarkMode-Tint (loose, retired), VCCC-DarkMode-Tint60 (loose, retired), VCCC-DarkMode-Tint75 (loose, retired), VCCC-DarkMode-Tint85 (loose, retired), VCCC-Minimap (UI.zip), VCCC-Minimap-CarSprite (UI.zip, retired), VCCC-Minimap-Classic (UI.zip, retired), VCCC-Minimap-Hidden (UI.zip, retired), VCCC-Minimap-NaviLink (UI.zip, retired), VCCC-Minimap-NorthUp (UI.zip, retired), VCCC-Minimap-Silver (UI.zip, retired), VCCC-Minimap-Yesterday (UI.zip, retired).

### HUDInstructionControl

- File: `work/stock/UI/Controls/HUDInstructionControl.xaml` (58 lines, 3162 bytes); `x:Class` `ForzaUI.HUDInstructionControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `HorizontalAlignment="Left"`, `VerticalAlignment="Top"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<StackPanel>` line 37 `VerticalAlignment="Top"`, `HorizontalAlignment="Left"`.
- Layout root children: `<ContentControl>` L54
- Hosts: `Scenes/Anthem/A_Hud.xaml:141` HUDData.Type=HUDStatusInstruction VerticalAlignment=Top Visibility={Binding IsVisibilityOptionEnabled, Converter={StaticResource A_FZBooleanToVisibilityConverter}}
- Named parts (3 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (StackPanel L37), `VisualStateGroup` (VisualStateGroup L39)
- VisualStateGroup `VisualStateGroup` (L39): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `ActivateCommand` **only in a resource this file never references** | Binding | (res:A_MappingConverter_Instruction unused) | ControllerButtonControl.Command |  | 24 |
| `Maintext` | Binding |  | ContentControl.Content |  | 54 |
| `Subtext` | Binding |  | ContentControl.Tag |  | 54 |

- Other bindings (element names, self, templated parent, static sources): 2.
- Local resources (3): Style 2, MappingConverter 1
- Shared resources referenced (3 distinct, defined outside the file): `A_Color_HUD_HighlightText` x1, `A_Style_ControllerButtonControl_ActivationButton` x1, `A_Template_Control_HudInstruction` x1
- Shipped modified in this workspace: VCCC-DarkMode (loose), VCCC-DarkMode-Dim (loose, retired), VCCC-DarkMode-Glass (loose, retired), VCCC-DarkMode-Glass-Light (loose, retired), VCCC-DarkMode-GlassArt (loose), VCCC-DarkMode-GlassArt-Chase (loose), VCCC-DarkMode-Mono (loose, retired), VCCC-DarkMode-Neon (loose, retired), VCCC-DarkMode-Silver (loose), VCCC-DarkMode-Tint (loose, retired), VCCC-DarkMode-Tint60 (loose, retired), VCCC-DarkMode-Tint75 (loose, retired), VCCC-DarkMode-Tint85 (loose, retired).

### HUDMajorNotificationControl

- File: `work/stock/UI/Controls/HUDMajorNotificationControl.xaml` (395 lines, 28547 bytes); `x:Class` `ForzaUI.HUDMajorNotificationControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `Margin="0,247,0,0"`, `VerticalAlignment="Top"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 218 `HorizontalAlignment="Center"`, `RenderTransformOrigin="0.5,0.5"`.
- Layout root children: `<Viewbox>` L312 x:Name=BgEllipseForContrast Margin={StaticResource A_Thickness_BgEllipseMargins}; `<StackPanel>` L319 x:Name=MajorNotificationContent HorizontalAlignment=Center
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:76` HUDData.Type=HUDStatusMajorNotification; `Scenes/Anthem/A_CopterHud.xaml:70` HUDData.Type=HUDStatusMajorNotification; `Scenes/Anthem/A_Hud.xaml:152` HUDData.Type=HUDStatusMajorNotification; `Scenes/Anthem/A_PropPlacementHud.xaml:741` HUDData.Type=HUDStatusMajorNotification
- Named parts (13 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L218), `VisualStateGroup` (UIVisualStateGroup L221), `BgEllipseForContrast` (Viewbox L312), `MajorNotificationContent` (StackPanel L319), `ClipGrid` (Grid L320), `TopLineScrollOff` (ContentControl L322), `TopLineScrollOn` (ContentControl L323), `TopLine` (StackPanel L324), `GlowSlide` (Grid L355), `Glow` (FZMaterial L365), `BottomLine` (StackPanel L377), `MajorNotificationPromptButton` (ControllerButtonControl L378)
- UIVisualStateGroup `VisualStateGroup` (L221): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `OptionalInput` | Binding |  | ControllerButtonControl.InputOverride |  | 124 |
| `ShowAsLarge` **trigger only** | Binding |  | trigger |  | 168 |
| `TexturePath` | Binding |  | setter Visibility, FZMaterial.ImageSource | A_StringVisConverter | 179,334 |
| `Maintext` | Binding |  | setter MultiStringFormatter.Param0, FZTextBlock.Text | A_StringToUpper | 188,337 |
| `Subtext` | Binding |  | trigger x3, setter MultiStringFormatter.Param2, StackPanel.Visibility, FZTextBlock.Text | A_StringToUpper, A_StringVisConverter | 190,195,202,209,377,384 |
| `IsActivatable` | Binding |  | trigger x3, ControllerButtonControl.Visibility | A_FZBooleanToVisibilityConverter | 194,201,208,378 |
| `PART_UISceneContext.LangStr` | Scene context |  | FZTextBlock.LineHeight | A_LangStrToMajorNotificationLineHeight | 337 |
| `IsCountdown` | Binding |  | Decorator.Visibility | A_FZBooleanToVisibilityConverter | 347 |
| `Countdown` | Binding |  | FZTextBlock.Text |  | 348 |
| `ActivateCommand` | Binding |  | ControllerButtonControl.Command |  | 378 |

- Other bindings (element names, self, templated parent, static sources): 8.
- DataTriggers (4): `ShowAsLarge = True`, `IsActivatable={StaticResource A_Boolean_True} & Subtext={x:Static Visibility.Visible} = multi`, `IsActivatable={StaticResource A_Boolean_False} & Subtext={x:Static Visibility.Visible} = multi`, `IsActivatable={StaticResource A_Boolean_False} & Subtext={x:Static Visibility.Collapsed} = multi`
- Local resources (30): Style 21, System:Double 2, CircleEase 2, MappingConverter 2, BitmapImage 1, ImageSource 1, DropShadowEffect 1
- Shared resources referenced (28 distinct, defined outside the file): `A_StringVisConverter` x5, `A_Boolean_False` x3, `A_Color_HUD_AlternateText` x2, `A_StringToUpper` x2, `A_FZBooleanToVisibilityConverter` x2, `A_Color_FlagRush_Flag0` x1, `A_Color_FlagRush_Flag1` x1, `A_Color_FlagRush_Flag2` x1, `A_Color_FlagRush_Flag3` x1, `A_Color_FlagRush_Flag4` x1, `A_Color_King_Text` x1, `A_Color_HUD_Team_A_NotificationText` x1 (+16)
- Textures (2): `Textures/Data_Bound/Anthem/Rivals/ElipseGlow.png`, `Textures/Data_Bound/Horizon_Map/icons/MapIcons/wristband_objective.png`
- Fonts: `Horizon_B` x1
- Literal colours (4 distinct): `#FFFFEA29` x1, `#79af4a` x1, `#ff8500` x1, `#ac6de8` x1
- Shipped modified in this workspace: VCCC-DarkMode (loose), VCCC-DarkMode-Dim (loose, retired), VCCC-DarkMode-Glass (loose, retired), VCCC-DarkMode-Glass-Light (loose, retired), VCCC-DarkMode-GlassArt (loose), VCCC-DarkMode-GlassArt-Chase (loose), VCCC-DarkMode-Mono (loose, retired), VCCC-DarkMode-Neon (loose, retired), VCCC-DarkMode-Silver (loose), VCCC-DarkMode-Tint (loose, retired), VCCC-DarkMode-Tint60 (loose, retired), VCCC-DarkMode-Tint75 (loose, retired), VCCC-DarkMode-Tint85 (loose, retired).

### HUDMiniLeaderboardControl

- File: `work/stock/UI/Controls/HUDMiniLeaderboardControl.xaml` (1693 lines, 139188 bytes), not strict XML (patched in memory for analysis only); `x:Class` `ForzaUI.HUDMiniLeaderboardControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `HorizontalAlignment="Right"`, `VerticalAlignment="Top"`, `Margin="0,0,0,0"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 1607.
- Layout root children: `<Decorator>` L1629 HorizontalAlignment=Right VerticalAlignment=Top
- Hosts: `Scenes/Anthem/A_CarMeetsHud.xaml:293` HUDData.Type=HUDStatusMiniLeaderboard Visibility={Binding CarMeetsState, Converter={StaticResource A_Converter_HudStateToPanelVisibility}}; `Scenes/Anthem/A_CopterHud.xaml:60` HUDData.Type=HUDStatusMiniLeaderboard; `Scenes/Anthem/A_Hud.xaml:148` HUDData.Type=HUDStatusMiniLeaderboard; `Scenes/Anthem/A_PropPlacementHud.xaml:748` HUDData.Type=HUDStatusMiniLeaderboard; `Scenes/Anthem/A_RouteBlueprintHud.xaml:113` HUDData.Type=HUDStatusMiniLeaderboard
- Named parts (5 outside resources, not counting visual states; 102 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L1607), `VisualStateGroup` (VisualStateGroup L1609), `SizeHelper` (Grid L1665), `LeftScale` (ScaleTransform L1675)
- VisualStateGroup `VisualStateGroup` (L1609): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `IsLocalPlayer` **trigger only** | Binding | Items[] | trigger x17 |  | 72,165,221,808,865,905,1078,1114...(17) |
| `TotalScore` | Binding | TeamScores | setter Maximum |  | 100 |
| `TeamLeftScore` | Binding | TeamScores | FastTextBlock.Text x4, setter Value | A_Converter_ElapsedTime, A_NumUnitConverter_NoUnit_0dp | 129,343,383,412,439 |
| `IsInfected` **trigger only** | Binding | TeamScores | trigger x6 |  | 132,143,180,190,199,208 |
| `TeamRightScore` | Binding | TeamScores | FastTextBlock.Text x4, setter Value | A_Converter_ElapsedTime, A_NumUnitConverter_NoUnit_0dp | 139,346,386,415,443 |
| `RaceModeTemplateName` **trigger only** | Binding | (ancestor DataContext) | trigger x2 |  | 265,291 |
| `IsInPartyWithLocalPlayer` **trigger only** | Binding | (root) \| Items[] | trigger |  | 271 |
| `IsConnecting` **trigger only** | Binding | (root) \| Items[] | trigger |  | 272 |
| `HasNetworkWarning` **trigger only** | Binding | (root) \| Items[] | trigger |  | 273 |
| `InEvent` **trigger only** | Binding | (root) \| Items[] | trigger |  | 274 |
| `RichPresenceIcon` **trigger only** | Binding | (root) \| Items[] | trigger | A_Converter_TrueIfNotNull | 275 |
| `RichPresenceIconOverride` **trigger only** | Binding | (root) \| Items[] | trigger | A_Converter_TrueIfNotNull | 276 |
| `HasNetworkWarning` **trigger only** | Binding | Items[] | trigger x3 |  | 297,734,753 |
| `IsInPartyWithLocalPlayer` **trigger only** | Binding | Items[] | trigger |  | 298 |
| `IsConnecting` **trigger only** | Binding | Items[] | trigger x4 |  | 299,730,750,770 |
| `PlayerPosition` | Binding |  | FZTextBlock.Text |  | 318 |
| `ParticipantCount` | Binding |  | FZTextBlock.Text, trigger |  | 322,1520 |
| `TeamScores` | Binding |  | Grid.DataContext x4 |  | 328,368,397,424 |
| `TeamScores.CurrentRound` **trigger only** | Binding |  | trigger x3 |  | 454,466,478 |
| `TeamScores.AttackingTeam` **trigger only** | Binding |  | trigger x2 |  | 455,467 |
| `TeamScores.TeamLeftScore` **trigger only** | Binding |  | trigger |  | 479 |
| `TeamScores.TeamRightScore` **trigger only** | Binding |  | trigger |  | 480 |
| `IsVisible` | Binding |  | FZMaterial.Visibility x6 | A_FZBooleanToVisibilityConverter | 491,521,553,585,605,635 |
| `MemberDisplayCount` | Binding |  | FZTextBlock.Text x5 |  | 504,533,565,617,647 |
| `IsLeader` **trigger only** | Binding | Items[] | trigger x2 |  | 692,708 |
| `InEvent` **trigger only** | Binding | Items[] | trigger x3 |  | 693,731,751 |
| `RichPresenceIcon` | Binding | Items[] | setter ImageSource, trigger | A_Converter_TrueIfNotNull | 722,732 |
| `RichPresenceIconOverride` | Binding | Items[] | trigger x2, setter ImageSource | A_Converter_TrueIfNotNull | 733,742,752 |
| `IsVisible` | Binding | Items[] | Grid.Visibility x13, trigger, StackPanel.Visibility | A_FZBooleanToVisibilityConverter | 769,789,819,882,912,945,987,1023...(15) |
| `ShowSplit` | Binding | Items[] | FZMaterial.Visibility x5 | A_FZBooleanToVisibilityConverter | 791,822,948,1362,1394 |
| `Split` | Binding | Items[] | FZTextBlock.Text x5 |  | 792,830,951,1363,1397 |
| `Place` | Binding | Items[] | FastTextBlock.Text x8 | A_NumUnitConverter_Min2Digits_0dp | 798,919,960,1000,1102,1337,1369,1407 |
| `UserProfile.FormattedGamertag` | Binding | Items[] | FZTextBlock.Text x14 |  | 801,853,895,922,963,1003,1038,1105...(14) |
| `UserProfile.BadgeId` | Binding | Items[] | FZMaterial.Tag x14 |  | 802,854,896,923,964,1004,1039,1106...(14) |
| `IsStillInGame` **trigger only** | Binding | Items[] | trigger x12 |  | 812,938,980,1016,1082,1143,1223,1268...(12) |
| `ShowSeparator` | Binding | Items[] | FZMaterial.Visibility | A_FZBooleanToVisibilityConverter | 862 |
| `Score` | Binding | Items[] | FZTextBlock.Text x8 |  | 917,998,1100,1162,1236,1282,1332,1405 |
| `ShowScore` | Binding | Items[] | FZTextBlock.Visibility x3, FZMaterial.Visibility | A_FZBooleanToVisibilityConverter | 917,1236,1331,1405 |
| `TeamID` **trigger only** | Binding | Items[] | trigger x16 |  | 930,934,972,976,1046,1050,1058,1069...(16) |
| `IsIt` | Binding | Items[] | trigger x7, FZMaterial.Visibility x2 | A_FZBooleanToVisibilityConverter | 990,1012,1026,1056,1067,1249,1255,1299...(9) |
| `BucketExpired` **trigger only** | Binding | Items[] | trigger x2 |  | 1057,1068 |
| `IsFlagColour0` **trigger only** | Binding | Items[] | trigger x2 |  | 1117,1207 |
| `IsFlagColour1` **trigger only** | Binding | Items[] | trigger x2 |  | 1122,1210 |
| `IsFlagColour2` **trigger only** | Binding | Items[] | trigger x2 |  | 1127,1213 |
| `IsFlagColour3` **trigger only** | Binding | Items[] | trigger x2 |  | 1132,1216 |
| `IsFlagColour4` **trigger only** | Binding | Items[] | trigger x2 |  | 1137,1219 |
| `IsSurvivorTeam` **trigger only** | Binding | Items[] | trigger x3 |  | 1298,1307,1314 |
| `DisplayMode` | Binding |  | setter Template, trigger, setter ItemTemplate | A_MappingConverter_HUDMiniLeaderboardDisplayMode_TemplateSelectionTriggersList, A_MappingConverter_HUDMiniLeaderboardDisplayMode_TemplateSelectionTriggersTitle | 1461,1475,1538 |
| `ShowOnlyPlayerPosition` **trigger only** | Binding |  | trigger x4 |  | 1463,1519,1527,1540 |
| `IsTeamRace` **trigger only** | Binding |  | trigger x2 |  | 1468,1545 |
| `TeamDisplayMode` **trigger only** | Binding |  | trigger x2 |  | 1469,1546 |
| `TeamScores.AnyTeamMembersStillInGame` **trigger only** | Binding |  | trigger |  | 1476 |
| `ShouldHideIfOnlyLocalPlayer` **trigger only** | Binding |  | trigger x2 |  | 1510,1518 |
| `Items.Count` **trigger only** | Binding |  | trigger |  | 1511 |
| `ShouldHideIfOnlyOnePopulatedTeam` **trigger only** | Binding |  | trigger |  | 1526 |
| `PopulatedTeamCount` **trigger only** | Binding |  | trigger |  | 1528 |
| `PlayerBucketExpiryTimeRemaining` | Binding |  | Grid.Visibility, FastTextBlock.Text | A_StringVisConverter | 1558,1576 |
| `PlayerBucketExpiryRatio` | Binding |  | ScaleTransform.ScaleX, trigger |  | 1566,1587 |
| `Items` | Binding |  | CommonListBox.ItemsSource |  | 1640 |
| `TimeRemaining` | Binding |  | Grid.Visibility, FastTextBlock.Text | A_StringVisConverter | 1660,1685 |
| `TimeRatio` | Binding |  | ScaleTransform.ScaleX |  | 1675 |

- Other bindings (element names, self, templated parent, static sources): 11.
- DataTriggers (84): `IsStillInGame = False` x12, `IsLocalPlayer = True` x11, `IsInfected = True` x6, `TeamID = 0` x5, `TeamID = 1` x5, `DataContext.RaceModeTemplateName [ancestor:local:CommonListBox] = Party` x2, `IsIt = True` x2, `IsLocalPlayer=True = multi` x2, `IsFlagColour0 = True` x2, `IsFlagColour1 = True` x2, `IsFlagColour2 = True` x2, `IsFlagColour3 = True` x2, `IsFlagColour4 = True` x2, `IsTeamRace=True & TeamDisplayMode={x:Static local:XAMLNerdTeamDisplayMode.TeamVsTime} = multi` x2, `IsInPartyWithLocalPlayer=True & IsConnecting=False & HasNetworkWarning=false & InEvent=False & RichPresenceIcon=False & RichPresenceIconOverride=False = multi`, `HasNetworkWarning=True & IsInPartyWithLocalPlayer=True & IsConnecting=False = multi`, `TeamScores.CurrentRound=1 & TeamScores.AttackingTeam=0 = multi`, `TeamScores.CurrentRound=1 & TeamScores.AttackingTeam=1 = multi`, `TeamScores.CurrentRound=2 & TeamScores.TeamLeftScore=0 & TeamScores.TeamRightScore=0 = multi`, `IsLeader=False & InEvent=True = multi`, `IsLeader = True`, `IsConnecting=False & InEvent=False & RichPresenceIcon=True & RichPresenceIconOverride=False & HasNetworkWarning=false = multi`, `IsConnecting=False & InEvent=False & RichPresenceIconOverride=True & HasNetworkWarning=false = multi`, `IsVisible={StaticResource A_Boolean_True} & IsConnecting={StaticResource A_Boolean_True} & Visibility={x:Static Visibility.Visible} = multi`, `IsIt=True & BucketExpired=True & TeamID=0 = multi`, `IsIt=True & BucketExpired=True & TeamID=1 = multi`, `IsLocalPlayer=True & TeamID=0 = multi`, `IsLocalPlayer=False & TeamID=0 = multi`, `IsLocalPlayer=True & TeamID=1 = multi`, `IsLocalPlayer=False & TeamID=1 = multi`, `IsIt = False`, `IsSurvivorTeam=True & IsIt=False = multi`, `IsSurvivorTeam=True & IsIt=True = multi`, `IsSurvivorTeam = False`, `ShowOnlyPlayerPosition = True`, `DisplayMode={x:Static local:MiniLeaderboardDisplayMode.TeamSplitTime} & TeamScores.AnyTeamMembersStillInGame=False = multi`, `ShouldHideIfOnlyLocalPlayer=True & Items.Count=1 = multi`, `ShouldHideIfOnlyLocalPlayer=True & ShowOnlyPlayerPosition=True & ParticipantCount=1 = multi`, `ShouldHideIfOnlyOnePopulatedTeam=True & ShowOnlyPlayerPosition=True & PopulatedTeamCount=1 = multi`, `ShowOnlyPlayerPosition = {StaticResource A_Boolean_True}` (+1)
- Local resources (97): Style 41, DataTemplate 15, ControlTemplate 14, System:Double 11, BitmapImage 8, Thickness 2, MappingConverter 2, QuadraticEase 1, TransformGroup 1, ElapsedTimeConverter 1, LinearTransformConverter 1
- Shared resources referenced (66 distinct, defined outside the file): `A_FZBooleanToVisibilityConverter` x32, `A_Double_HUDMiniLeaderboard_RowHeight` x25, `A_Color_MiniLeaderboard_LocalPlayerItem` x15, `H_Style_FZMaterial_Adornment_Default` x14, `A_Style_FZTextBlock_HudMedium` x10, `A_Double_HUDMiniLeaderboard_PlaceWidth` x10, `A_Color_HUD_Team_A_ItemBackground` x9, `A_Color_HUD_Team_B_ItemBackground` x9, `A_NumUnitConverter_Min2Digits_0dp` x8, `H_Color_Primary_Yellow` x7, `A_NumUnitConverter_NoUnit_0dp` x6, `A_Converter_TrueIfNotNull` x5 (+54)
- Textures (24): `Textures/Anthem/HUD/LeaderboardIcons/Disconnected.png`, `Textures/Anthem/HUD/LeaderboardIcons/Leaderboard_Convoy.png`, `Textures/Anthem/HUD/LeaderboardIcons/Leaderboard_Icon_BurdenedKing_Team1.png`, `Textures/Anthem/HUD/LeaderboardIcons/Leaderboard_Icon_BurdenedKing_Team2.png`, `Textures/Anthem/HUD/LeaderboardIcons/Leaderboard_Icon_Contaminated.png`, `Textures/Anthem/HUD/LeaderboardIcons/Leaderboard_Icon_Flag.png`, `Textures/Anthem/HUD/LeaderboardIcons/Leaderboard_Icon_FlagRush.png`, `Textures/Anthem/HUD/LeaderboardIcons/Leaderboard_Icon_Infected.png`, `Textures/Anthem/HUD/LeaderboardIcons/Leaderboard_Icon_King.png`, `Textures/Anthem/HUD/LeaderboardIcons/Leaderboard_Icon_Leader.png`, `Textures/Anthem/HUD/LeaderboardIcons/Leaderboard_Icon_Survivor.png`, `Textures/Anthem/HUD/LeaderboardIcons/Timer_Icon.png`, `Textures/Anthem/HUD/MiniLeaderboard/BurdenedKingTimer.png`, `Textures/Anthem/HUD/MiniLeaderboard/HUDTeamScoreIcons_Blue.png`, `Textures/Anthem/HUD/MiniLeaderboard/HUDTeamScoreIcons_Red.png`, `Textures/Anthem/HUD/MiniLeaderboard/KingTimer.png`, `Textures/Anthem/Icons/RichPresencePlayerListHUD/Car_Meet.png`, `Textures/Anthem/Icons/RichPresencePlayerListHUD/Estate.png`, `Textures/Anthem/Icons/RichPresencePlayerListHUD/Eventlab.png`, `Textures/Anthem/Icons/RichPresencePlayerListHUD/RP_DragMeet.png`, `Textures/Anthem/Icons/RichPresencePlayerListHUD/RP_DriftAttack.png`, `Textures/Anthem/Icons/RichPresencePlayerListHUD/RP_TimeAttack.png`, `Textures/Anthem/Icons/RichPresencePlayerListHUD/Racing.png`, `Textures/Anthem/Icons/RichPresencePlayerListHUD/Test_Drive.png`
- Fonts: `Horizon_A_tf` x6, `Horizon_A` x2, `Horizon_B` x2
- Literal colours (5 distinct): `#1AF7F7F7` x1, `#66000000` x1, `#33000000` x1, `#00FFFFFF` x1, `#22000000` x1
- Localised strings: `BucketList.IDS_HorizonStory_PlayerList_CountText`, `BucketList.IDS_Job_PlayerList_CountText`, `ForzaEvents.IDS_ForzathonLive_PlayerList_CountText`, `InGame.IDS_GameParty`, `InGame.IDS_Players`, `InGame.IDS_Position`, `PlaygroundGames.IDS_TeamKing_Burdened`, `Scoreboard.IDS_Star_Scoring_Race`
- Shipped modified in this workspace: VCCC-DarkMode (loose), VCCC-DarkMode-Dim (loose, retired), VCCC-DarkMode-Glass (loose, retired), VCCC-DarkMode-Glass-Light (loose, retired), VCCC-DarkMode-GlassArt (loose), VCCC-DarkMode-GlassArt-Chase (loose), VCCC-DarkMode-Mono (loose, retired), VCCC-DarkMode-Neon (loose, retired), VCCC-DarkMode-Silver (loose), VCCC-DarkMode-Tint (loose, retired), VCCC-DarkMode-Tint60 (loose, retired), VCCC-DarkMode-Tint75 (loose, retired), VCCC-DarkMode-Tint85 (loose, retired).

### HUDMinorNotificationControl

- File: `work/stock/UI/Controls/HUDMinorNotificationControl.xaml` (744 lines, 72359 bytes); `x:Class` `ForzaUI.HUDMinorNotificationControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `Margin="0,0,0,0"`, `VerticalAlignment="Bottom"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<StackPanel>` line 672 `HorizontalAlignment="Center"`.
- Layout root children: `<StackPanel>` L732 x:Name=FlippingControl; `<local:EventFire>` L739 x:Name=EventFire; `<local:AudioEvent>` L742 x:Name=MinorOffAudioEvent
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:100` HUDData.Type=HUDStatusMinorNotification; `Scenes/Anthem/A_CarMeetsHud.xaml:298` HUDData.Type=HUDStatusMinorNotification; `Scenes/Anthem/A_CopterHud.xaml:64` HUDData.Type=HUDStatusMinorNotification; `Scenes/Anthem/A_Hud.xaml:177` HUDData.Type=HUDStatusMinorNotification
- Named parts (7 outside resources, not counting visual states; 15 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (StackPanel L672), `VisualStateGroup` (VisualStateGroup L674), `FlippingControl` (StackPanel L732), `NotificationContent` (ContentControl L733), `EventFire` (EventFire L739), `MinorOffAudioEvent` (AudioEvent L742)
- VisualStateGroup `VisualStateGroup` (L674): `PART_Hidden`, `PART_Shown`, `PART_Shown_E3`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `NotificationType` | Binding |  | trigger x6, setter Text, setter ImageSource, setter Color, ContentControl.Template | A_MappingConverter_Control_ControlTemplate_FromMinorNotificationType, A_MappingConverter_FZMaterial_Color_FromMinorNotificationType, A_MappingConverter_FZMaterial_ImageSource_FromMinorNotificationType, A_MappingConverter_FZTextBlock_Text_FromMinorNotificationType | 217,221,249,253,258,266,270,277...(10) |
| `CustomNotificationData.ForzathonSeasonString` | Binding |  | setter Text |  | 222 |
| `CustomNotificationData.UIReference` | Binding |  | trigger, setter ImageSource | A_MappingConverter_FZMaterial_ImageSource_FromUIReference, H_TrueIfNotNull | 254,256 |
| `CustomNotificationData.IsFirstTeam` | Binding |  | setter ImageSource, setter Color | A_MappingConverter_FZMaterial_Color_FromIsFirstTeam, A_MappingConverter_FZMaterial_ImageSource_FromIsLeftTeam | 259,283 |
| `CustomNotificationData.IsTeam` **trigger only** | Binding |  | trigger x2 |  | 271,278 |
| `CustomNotificationData.TeamId` | Binding |  | setter Color | A_MappingConverter_FZMaterial_Color_FromTeamID | 273 |
| `CustomNotificationData.FlagId` | Binding |  | setter Color | A_MappingConverter_FZMaterial_Color_FromFlagID | 280 |
| `IsActivatable` | Binding |  | StackPanel.Visibility x3 | A_FZBooleanToVisibilityConverter, A_FZBooleanToVisibilityConverter_Inverse | 331,344,557 |
| `Maintext` | Binding |  | FZTextBlock.Text x3 | A_StringToUpper | 332,345,564 |
| `Subtext` | Binding |  | FZTextBlock.Text x2 |  | 337,351 |
| `ActivateCommand` | Binding |  | ControllerButtonControl.Command |  | 358 |
| `CustomNotificationData.Season` | Binding |  | FZMaterial.ImageSource | A_MappingConverter_FZMaterial_Icon_SeasonEnumToMinorNotificationIcon | 521 |

- Other bindings (element names, self, templated parent, static sources): 4.
- DataTriggers (6): `NotificationType = {x:Static local:UIMinorNotificationType.RaceOffProgress}` x2, `NotificationType = {x:Static local:UIMinorNotificationType.Forzathon}`, `NotificationType={x:Static local:UIMinorNotificationType.BucketList} & CustomNotificationData.UIReference={StaticResource A_Boolean_True} = multi`, `NotificationType={x:Static local:UIMinorNotificationType.FlagScored} & CustomNotificationData.IsTeam=True = multi`, `NotificationType={x:Static local:UIMinorNotificationType.FlagScored} & CustomNotificationData.IsTeam=False = multi`
- Property triggers (2): `Tag=shown` x2
- Local resources (81): ColorAlias 17, Color 13, Style 11, MappingConverter 11, KeyTime 6, BitmapImage 4, ExponentialEase 4, Storyboard 3, ControlTemplate 2, System:Double 2, Duration 2, Double 1, FZMaterialPresetGlass 1, LinearTransformConverter 1, FZMaterialPresetRoundtangle 1, ObjectAnimationUsingKeyFrames 1, UIStoryboard 1
- Shared resources referenced (29 distinct, defined outside the file): `A_Color_HUD_HighlightText` x6, `A_Style_FZTextBlock_HudMedium` x3, `H_Color_Primary_Yellow` x2, `A_Double_MinorNotification_Height` x2, `A_FZBooleanToVisibilityConverter_Inverse` x2, `A_FZMaterialPresetAdditive` x2, `A_Style_FZTextBlock_HudMediumLarge` x2, `A_StringToUpper` x2, `PART_A_Color_ProgressionThread_speed_zone` x1, `PART_A_Color_ProgressionThread_speed_trap` x1, `PART_A_Color_ProgressionThread_danger_sign` x1, `PART_A_Color_ProgressionThread_drift_zones` x1 (+17)
- Textures (41): `Textures/Anthem/HUD/AmbientChallengeMedals/GlowCloud.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Achievement.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_BarnFind.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Beauty.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Boards.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Bucket.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_CarCollection.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_ChampionSeries.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DangerSign.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DirtyLap.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DragEvent.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DriftZone.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Fallback.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_FestivalChallenge.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Flag.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Forzathon.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_H2H.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Influence.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Mascots.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Mixer.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Payout.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Photo.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_PlayerHouse.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_RaceOffProgress_FirstTeam.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_RaceOffProgress_SecondTeam.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_RegionRevealed.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Roads.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Route.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_SpeedTrap.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_SpeedZone.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_TrackChallenge.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Trailblazer.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_TreasureCars.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_TreasureHunt.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Upgraded.png`, `Textures/Anthem/Icons/NotificationPopup/Autumn.png`, `Textures/Anthem/Icons/NotificationPopup/Complete_Gold.png`, `Textures/Anthem/Icons/NotificationPopup/Spring.png`, `Textures/Anthem/Icons/NotificationPopup/Summer.png`, `Textures/Anthem/Icons/NotificationPopup/Winter.png`, `Textures/Data_Bound/Anthem/Rivals/SwipeGlow.png`
- Literal colours (2 distinct): `#FFFFFFFF` x5, `#9AFFFFFF` x1
- Localised strings: `ForzaEvents.IDS_Complete`, `PreRaceMenu.IDS_Showcase_Objective_Title_E3`, `Rivals.IDS_MinorNotification_Area_Achievements`, `Rivals.IDS_MinorNotification_Area_AlienTree`, `Rivals.IDS_MinorNotification_Area_Barnfind`, `Rivals.IDS_MinorNotification_Area_BeautySpot`, `Rivals.IDS_MinorNotification_Area_Bucketlist`, `Rivals.IDS_MinorNotification_Area_CarCollection`, `Rivals.IDS_MinorNotification_Area_ChampionsSeries`, `Rivals.IDS_MinorNotification_Area_CollectableEverywhere`, `Rivals.IDS_MinorNotification_Area_DangerSign`, `Rivals.IDS_MinorNotification_Area_DragEvent`, `Rivals.IDS_MinorNotification_Area_DriftZone`, `Rivals.IDS_MinorNotification_Area_DrivatarPayout`, `Rivals.IDS_MinorNotification_Area_EnergyCell`, `Rivals.IDS_MinorNotification_Area_FestivalPlaylist`, `Rivals.IDS_MinorNotification_Area_LandmarkArea`, `Rivals.IDS_MinorNotification_Area_PhotoCollection`, `Rivals.IDS_MinorNotification_Area_PlayerHouse`, `Rivals.IDS_MinorNotification_Area_RegionRevealed`, `Rivals.IDS_MinorNotification_Area_RegionalMascot`, `Rivals.IDS_MinorNotification_Area_RewardBoards`, `Rivals.IDS_MinorNotification_Area_RoadDiscovery`, `Rivals.IDS_MinorNotification_Area_Route`, `Rivals.IDS_MinorNotification_Area_SpeedTrap`, `Rivals.IDS_MinorNotification_Area_SpeedZone`, `Rivals.IDS_MinorNotification_Area_StreamerMilestone`, `Rivals.IDS_MinorNotification_Area_StreetRace`, `Rivals.IDS_MinorNotification_Area_TrackChallenge`, `Rivals.IDS_MinorNotification_Area_Trailblazer`, `Rivals.IDS_MinorNotification_Area_TreasureCar`, `Rivals.IDS_MinorNotification_Area_TreasureHunt`, `Rivals.IDS_MinorNotification_Area_WhatsNext`
- Shipped modified in this workspace: VCCC-DarkMode (loose), VCCC-DarkMode-Dim (loose, retired), VCCC-DarkMode-Glass (loose, retired), VCCC-DarkMode-Glass-Light (loose, retired), VCCC-DarkMode-GlassArt (loose), VCCC-DarkMode-GlassArt-Chase (loose), VCCC-DarkMode-Mono (loose, retired), VCCC-DarkMode-Neon (loose, retired), VCCC-DarkMode-Silver (loose), VCCC-DarkMode-Tint (loose, retired), VCCC-DarkMode-Tint60 (loose, retired), VCCC-DarkMode-Tint75 (loose, retired), VCCC-DarkMode-Tint85 (loose, retired).

### HUDNetworkStatusControl

- File: `work/stock/UI/Controls/HUDNetworkStatusControl.xaml` (180 lines, 12921 bytes); `x:Class` `ForzaUI.HUDNetworkStatusControl`; root `<UserControl>`.
- Root attributes: `Margin="0,13,0,0"`, `VerticalAlignment="Top"`, `HorizontalAlignment="Center"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 59.
- Layout root children: `<Decorator>` L149 x:Name=TextBlock; `<local:EventFire>` L178 x:Name=EventFire
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:79` HUDData.Type=HUDStatusNetworkStatus; `Scenes/Anthem/A_CarMeetsHud.xaml:305` HUDData.Type=HUDStatusNetworkStatus; `Scenes/Anthem/A_CopterHud.xaml:73` HUDData.Type=HUDStatusNetworkStatus; `Scenes/Anthem/A_Hud.xaml:161` HUDData.Type=HUDStatusNetworkStatus; `Scenes/Anthem/A_PropPlacementHud.xaml:996` HUDData.Type=HUDStatusNetworkStatus; `Scenes/Anthem/A_RouteBlueprintHud.xaml:154` HUDData.Type=HUDStatusNetworkStatus
- Named parts (4 outside resources, not counting visual states; 0 inside resources): `PART_LayoutRoot` (Grid L59), `TextBlock` (Decorator L149), `SubText` (FZTextBlock L167), `EventFire` (EventFire L178)
- VisualStateGroup `(unnamed)` (L118): `PART_Hidden`, `PART_RaceStarting`, `PART_ActionForbidden`, `PART_LeaderChange`, `PART_PlayerLeft`, `PART_PlayerJoined`, `PART_PlayerJoining`, `PART_ConvoySynchronizing`, `PART_OnlyPlayerPrompt`, `PART_MatchMakingComplete`, `PART_MatchMakingProgress`, `PART_EventProgress`, `PART_BucketListWaitPlayer`, `PART_BucketListStarted`, `PART_BucketListEnded`, `PART_LatencyWarning`, `PART_PartyStatus`, `PART_ScheduledEventSignup`, `PART_ScheduledEventCountdown`, `PART_EliminatorPlayerEliminated`, `PART_EliminatorActivityNotice`, `PART_QuickChatPartyState`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `TextScreenReader` **screen reader only** | Binding |  | setter ScreenReader.Line | A_Converter_TrimInlineMarkup | 23 |
| `SubtextScreenReader` **screen reader only** | Binding |  | setter ScreenReader.Line | A_Converter_TrimInlineMarkup | 37 |
| `HasLatencyIcon` | Binding |  | trigger, FZMaterial.Visibility | A_FZBooleanToVisibilityConverter | 51,157 |
| `Text` | Binding |  | FZTextBlock.Text |  | 161 |
| `SubText` | Binding |  | FZTextBlock.Tag, FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 161,167 |

- Other bindings (element names, self, templated parent, static sources): 2.
- DataTriggers (2): `Tag [self] = {x:Static Visibility.Collapsed}`, `HasLatencyIcon = True`
- Local resources (13): Storyboard 6, Style 4, QuadraticEase 2, MappingConverter 1
- Shared resources referenced (9 distinct, defined outside the file): `A_Converter_TrimInlineMarkup` x2, `A_StringVisConverter` x2, `A_Style_FZTextBlock_HudMedium` x1, `A_Color_HUD_AlternateText` x1, `A_FZMaterialPresetGlassRoundtangle_GlassPanel_Base` x1, `H_Color_Glass_Purple_20pc` x1, `A_Style_FZMaterial_HudNetworkStatus_PoorNetworkIcon` x1, `A_FZBooleanToVisibilityConverter` x1, `H_Color_Primary_Yellow` x1

### HUDPressButtonControl

- File: `work/stock/UI/Controls/HUDPressButtonControl.xaml` (196 lines, 13158 bytes); `x:Class` `ForzaUI.HUDPressButtonControl`; root `<UserControl>`.
- Root attributes: `Margin="0,0,0,14"`, `VerticalAlignment="Bottom"`, `HorizontalAlignment="Center"`, `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 69 `Height="100"`.
- Layout root children: `<Grid>` L114
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:107` HUDData.Type=HUDStatusPressButton Margin=0,0,0,0; `Scenes/Anthem/A_ConfirmCarE3.xaml:39` x:Name=PART_HUDStatusPressButton Margin=0 DataContext={Binding NotificationData}; `Scenes/Anthem/A_Hud.xaml:183` HUDData.Type=HUDStatusPressButton Margin=0; `Scenes/Anthem/A_PropPlacementHud.xaml:999` HUDData.Type=HUDStatusPressButton Margin=0,0,0,0; `Scenes/Anthem/A_RouteBlueprintCheckpointEditor.xaml:118` HUDData.Type=HUDStatusPressButton Margin=0; `Scenes/Anthem/A_RouteBlueprintHud.xaml:159` HUDData.Type=HUDStatusPressButton Margin=0,0,0,0
- Named parts (12 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L69), `VisualStateGroup` (UIVisualStateGroup L72), `BackgroundPill` (FZMaterial L115), `DisplayPanel` (StackPanel L120), `IconPanel` (StackPanel L131), `TopIconBackground` (FZMaterial L134), `TopIcon` (FZMaterial L139), `ButtonIconContainer` (Grid L156), `ButtonControl` (ControllerButtonControl L157), `ButtonIconContainer_LinearHigh` (Grid L170), `ButtonControl_High` (ControllerButtonControl L171)
- UIVisualStateGroup `VisualStateGroup` (L72): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `IsControllerActiveInput` **trigger only** | Page |  | trigger x2 |  | 23,43 |
| `LeftText` | Binding |  | setter MultiStringFormatter.Param0, trigger, FZTextBlock.Text, FZTextBlock.Visibility | A_FZBooleanToVisibilityConverter | 31,49,150 |
| `RightText` | Binding |  | setter MultiStringFormatter.Param2, trigger, FZTextBlock.Text |  | 33,52,186 |
| `TopIconPath` | Binding |  | StackPanel.Visibility, FZMaterial.ImageSource | A_StringVisConverter | 131,139 |
| `TopIconBackgroundPath` | Binding |  | FZMaterial.ImageSource |  | 134 |
| `ActivateCommand` | Binding |  | ControllerButtonControl.Command x2 |  | 157,171 |
| `Input` | Binding |  | ControllerButtonControl.InputOverride x2, ControllerButtonControl.Visibility | A_FZBooleanToVisibilityConverter | 157,171 |

- Other bindings (element names, self, templated parent, static sources): 8.
- DataTriggers (5): `IsControllerActiveInput [ancestor:Page] = {StaticResource A_Boolean_True}`, `IsControllerActiveInput={StaticResource A_Boolean_False} & IsKeyboardLinear=True = multi`, `LeftText = {x:Null}`, `RightText = {x:Null}`, `Opacity [element:LayoutRoot] = 0`
- Local resources (6): Style 3, CircleEase 2, ExponentialEase 1
- Shared resources referenced (10 distinct, defined outside the file): `A_FZBooleanToVisibilityConverter` x3, `A_SkewTransform_HUD_Italics` x2, `A_Color_HUD_Text_NoBackground` x2, `A_Boolean_True` x1, `A_Boolean_False` x1, `A_Style_FZTextBlock_HUDBase` x1, `A_Style_ControllerButton_Background` x1, `A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll` x1, `A_Visibility_ShowForHighContrastOnly` x1, `A_StringVisConverter` x1
- Localised strings: `Main.IDS_ScreenReader_ButtonPrompt_Format`, `Main.IDS_ScreenReader_EmptyString`

### HUDProximityBlindspotControl

- File: `work/stock/UI/Controls/HUDProximityBlindspotControl.xaml` (128 lines, 9927 bytes); `x:Class` `ForzaUI.HUDProximityBlindspotControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `VerticalAlignment="Stretch"`, `HorizontalAlignment="Stretch"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<ContentControl>` line 48.
- Layout root children: `<Grid>` L55
- Hosts: `Scenes/Anthem/A_Hud.xaml:102` HUDData.Type=HUDStatusProximityBlindspot
- Named parts (13 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (ContentControl L48), `VisualStateGroup` (VisualStateGroup L50), `ItemsControl_HudBlindspot` (ItemsControl L56), `Grid_Rotation` (Grid L78), `RadarBackground` (FZMaterial L85), `RadarMarkings` (FZMaterial L93), `RadarBorder` (FZMaterial L99), `Grid_Opacity` (Grid L106), `Image_BlindspotLeft` (FZMaterial L111), `Image_BlindspotRight` (FZMaterial L112), `Image_BlindspotFront` (FZMaterial L113), `Image_BlindspotRear` (FZMaterial L114)
- VisualStateGroup `VisualStateGroup` (L50): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `BlindspotItems` | HUDDataBinding |  | ItemsControl.ItemsSource |  | 56 |
| `LocationX` | Binding | BlindspotItems[] | TranslateTransform.X |  | 81 |
| `LocationY` | Binding | BlindspotItems[] | TranslateTransform.Y |  | 81 |
| `RadarBackgroundOpacity` | Binding | BlindspotItems[] | FZMaterial.Opacity |  | 85 |
| `Theme` | Binding | BlindspotItems[] | FZMaterial.Color x2, FZMaterial.Visibility, FZMaterial.ImageSource | A_Converter_ProximityRadarTheme_to_BackgroundColor, A_Converter_ProximityRadarTheme_to_BackgroundVisibility, A_Converter_ProximityRadarTheme_to_BorderImageSource, A_Converter_ProximityRadarTheme_to_MarkingsColor | 85,93,99 |
| `BlindLeft` | Binding | BlindspotItems[] | FZMaterial.Color | A_Converter_CarClosenessEnum_to_Color | 111 |
| `BlindRight` | Binding | BlindspotItems[] | FZMaterial.Color | A_Converter_CarClosenessEnum_to_Color | 112 |
| `BlindFront` | Binding | BlindspotItems[] | FZMaterial.Color | A_Converter_CarClosenessEnum_to_Color | 113 |
| `BlindRear` | Binding | BlindspotItems[] | FZMaterial.Color | A_Converter_CarClosenessEnum_to_Color | 114 |

- Other bindings (element names, self, templated parent, static sources): 1.
- Local resources (12): MappingConverter 5, Color 4, Double 1, CornerRadius 1, Thickness 1
- Shared resources referenced (4 distinct, defined outside the file): `A_Color_RadarCarCloseness_Clear` x2, `A_Color_Transparent` x2, `A_Color_RadarCarCloseness_Close` x1, `A_Color_RadarCarCloseness_ReallyClose` x1
- Textures (8): `Textures/Anthem/HUD/Full_Radar_V1.png`, `Textures/Anthem/HUD/Radar_BG.png`, `Textures/Anthem/HUD/Radar_Blindspot_Front.png`, `Textures/Anthem/HUD/Radar_Blindspot_Left.png`, `Textures/Anthem/HUD/Radar_Blindspot_Rear.png`, `Textures/Anthem/HUD/Radar_Blindspot_Right.png`, `Textures/Anthem/HUD/Radar_Border_Dark.png`, `Textures/Anthem/HUD/Radar_Border_Light.png`
- Bindings inside XML comments: `SafeFrameMargin` (ancestor:Page, L66)
- Shipped modified in this workspace: VCCC-DarkMode (loose), VCCC-DarkMode-Dim (loose, retired), VCCC-DarkMode-Glass (loose, retired), VCCC-DarkMode-Glass-Light (loose, retired), VCCC-DarkMode-GlassArt (loose), VCCC-DarkMode-GlassArt-Chase (loose), VCCC-DarkMode-Neon (loose, retired), VCCC-DarkMode-Silver (loose), VCCC-DarkMode-Tint (loose, retired), VCCC-DarkMode-Tint60 (loose, retired), VCCC-DarkMode-Tint75 (loose, retired), VCCC-DarkMode-Tint85 (loose, retired).

### HUDProximityRadarControl

- File: `work/stock/UI/Controls/HUDProximityRadarControl.xaml` (74 lines, 4654 bytes); `x:Class` `ForzaUI.HUDProximityRadarControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `VerticalAlignment="Stretch"`, `HorizontalAlignment="Stretch"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<ContentControl>` line 21.
- Layout root children: `<Grid>` L28
- Hosts: `Scenes/Anthem/A_Hud.xaml:103` HUDData.Type=HUDStatusProximityRadar
- Named parts (7 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (ContentControl L21), `VisualStateGroup` (VisualStateGroup L23), `ItemsControl_HudRadar` (ItemsControl L29), `Grid_Rotation` (Grid L47), `Grid_Opacity` (Grid L54), `Image_rectangle_player` (FZMaterial L55)
- VisualStateGroup `VisualStateGroup` (L23): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `RadarItems` | Binding |  | ItemsControl.ItemsSource |  | 29 |
| `RadarCarRotation` | Binding | RadarItems[] | RotateTransform.Angle |  | 50 |
| `LocationX` | Binding | RadarItems[] | TranslateTransform.X |  | 51 |
| `LocationY` | Binding | RadarItems[] | TranslateTransform.Y |  | 51 |
| `CarOpacity` | Binding | RadarItems[] | FZMaterial.Opacity |  | 55 |
| `ProximityCarType` | Binding | RadarItems[] | FZMaterial.Color | A_Converter_ProximityCarType_to_Color | 55 |

- Other bindings (element names, self, templated parent, static sources): 1.
- Local resources (1): MappingConverter 1
- Shared resources referenced (4 distinct, defined outside the file): `A_Color_RadarCarType_Player` x1, `A_Color_RadarCarType_Opponent` x1, `A_Color_RadarCarType_Friendly` x1, `A_Color_RadarCarType_Traffic` x1
- Textures (1): `Textures/Anthem/HUD/Radar_Rectangle_Cars.png`

### HUDRaceFinishCountdownControl

- File: `work/stock/UI/Controls/HUDRaceFinishCountdownControl.xaml` (94 lines, 6049 bytes); `x:Class` `ForzaUI.HUDRaceFinishCountdownControl`; root `<UserControl>`.
- Root attributes: `Margin="0,0,0,29"`, `HorizontalAlignment="Center"`, `VerticalAlignment="Bottom"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 59 `Opacity="0"`.
- Layout root children: `<StackPanel>` L73
- Hosts: `Scenes/Anthem/A_Hud.xaml:165` HUDData.Type=HUDStatusRaceCountdown; `Scenes/Anthem/A_NotificationLayer.xaml:845` HUDData.Type=HUDStatusRaceCountdown
- Named parts (2 outside resources, not counting visual states; 0 inside resources): `PART_LayoutRoot` (Grid L59), `Time` (FZTextBlock L83)
- VisualStateGroup `(unnamed)` (L62): `PART_Hidden`, `PART_Countdown`, `PART_CountdownWarning`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `Text` | Binding |  | FZTextBlock.Text |  | 74 |
| `Time` | Binding |  | FZTextBlock.Text |  | 83 |

- Other bindings (element names, self, templated parent, static sources): 1.
- Local resources (6): Storyboard 5, Duration 1
- Shared resources referenced (7 distinct, defined outside the file): `A_Color_Tile_Selected` x3, `A_SkewTransform_HUD_Italics` x2, `A_Style_FZTextBlock_HudMedium` x1, `A_FZMaterialPresetGlass_HudItem` x1, `H_Color_Glass_Purple_20pc` x1, `A_Style_FZTextBlock_HudLarge_Tight` x1, `H_Color_Primary_Yellow` x1
- Fonts: `Horizon_A` x1, `Horizon_A_tf` x1

### HUDRaceProgressControl

- File: `work/stock/UI/Controls/HUDRaceProgressControl.xaml` (187 lines, 12717 bytes); `x:Class` `ForzaUI.HUDRaceProgressControl`; root `<UserControl>`.
- Root attributes: `HorizontalAlignment="Left"`, `VerticalAlignment="Top"`, `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 124.
- Layout root children: `<StackPanel>` L141 VerticalAlignment=Center HorizontalAlignment=Left Margin=0,1,0,11
- Hosts: `Scenes/Anthem/A_Hud.xaml:134` HUDData.Type=HUDStatusRaceProgress VerticalAlignment=Top
- Named parts (3 outside resources, not counting visual states; 3 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L124), `VisualStateGroup` (VisualStateGroup L127)
- VisualStateGroup `VisualStateGroup` (L127): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `CurrentLap` | Binding |  | FZTextBlock.Text |  | 28 |
| `NumLaps` | Binding |  | FZTextBlock.Text |  | 30 |
| `Units` | Binding |  | FZTextBlock.Text x2 |  | 31,39 |
| `Progress` | Binding |  | FZTextBlock.Text x2 |  | 37,47 |
| `RaceProgressType` | Binding |  | trigger x5, CommonListBox.Margin | A_Converter_RaceProgressType_to_CustomItem_Margin | 59,62,65,68,71,161 |
| `RaceSplitGateState` | Binding | CustomItems[] \| Items[] | setter Color | A_Converter_ItemSplitGateState_to_Item_Color | 90 |
| `IsVisible` | Binding | CustomItems[] \| Items[] | FZMaterial.Visibility | A_Converter_BoolToVis | 94 |
| `Label` | Binding | CustomItems[] \| Items[] | FZTextBlock.Text |  | 101 |
| `Value` | Binding | CustomItems[] \| Items[] | FZTextBlock.Text |  | 102 |
| `IsDirty` | Binding | CustomItems[] \| Items[] | FZMaterial.Visibility | A_FZBooleanToVisibilityConverter_UseHidden | 103 |
| `HighlightValue` **trigger only** | Binding | CustomItems[] \| Items[] | trigger |  | 112 |
| `Items` | Binding |  | CommonListBox.ItemsSource |  | 143 |
| `CustomItems` | Binding |  | CommonListBox.ItemsSource |  | 161 |

- Other bindings (element names, self, templated parent, static sources): 1.
- DataTriggers (6): `RaceProgressType = {x:Static local:HUDRaceProgressType.Timed}`, `RaceProgressType = {x:Static local:HUDRaceProgressType.Circuit}`, `RaceProgressType = {x:Static local:HUDRaceProgressType.P2P}`, `RaceProgressType = {x:Static local:HUDRaceProgressType.Rush}`, `RaceProgressType = {x:Static local:HUDRaceProgressType.CustomScoring}`, `HighlightValue = True`
- Local resources (14): Style 4, ControlTemplate 4, Color 2, MappingConverter 2, Thickness 1, DataTemplate 1
- Shared resources referenced (11 distinct, defined outside the file): `A_SkewTransform_HUD_Italics` x4, `A_Color_HUD_ClearItemBackground` x3, `A_Style_FZTextBlock_HUDBase` x1, `A_Style_FZTextBlock_HudMediumLarge` x1, `A_Style_FZMaterial_GlassHudItem` x1, `A_Double_HUDProgressItem_Width` x1, `A_Converter_BoolToVis` x1, `A_Style_FZTextBlock_HUDProgressItem_Label` x1, `A_Style_FZTextBlock_HUDProgressItem_Value` x1, `A_FZBooleanToVisibilityConverter_UseHidden` x1, `H_Color_Primary_Yellow` x1
- Textures (1): `Textures/Anthem/Icons/Dirty_Lap_Small.png`

### HUDRaceVersusControl

- File: `work/stock/UI/Controls/HUDRaceVersusControl.xaml` (478 lines, 34599 bytes); `x:Class` `ForzaUI.HUDRaceVersusControl`; root `<UserControl>`.
- Root attributes: `Margin="0,0,0,0"`, `HorizontalAlignment="Center"`, `VerticalAlignment="Center"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 226 `Opacity="0"`.
- Layout root children: `<Grid>` L254
- Hosts: `Scenes/Anthem/A_Hud.xaml:156` HUDData.Type=HUDStatusRaceVersus
- Named parts (11 outside resources, not counting visual states; 2 inside resources): `PART_LayoutRoot` (Grid L226), `VisualStateGroup` (UIVisualStateGroup L229), `LeftSide` (Control L257), `RightSide` (Control L270), `VSSlash` (FZMaterial L283), `VSSlashSheen_Down` (FZMaterial L290), `VSSlashSheen_Up` (FZMaterial L291), `VSDropShadow` (FZMaterial L301), `VS` (FZMaterial L305), `VSSheen` (FZMaterial L315), `VSGlow` (FZMaterial L333)
- UIVisualStateGroup `VisualStateGroup` (L229): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `CarGrade` | Binding | LeftPlayer/CarInfo \| RightPlayer/CarInfo | setter Preset, FZMaterial.ImageSourceNoPreload | A_Converter_Grade_To_Preset, A_Converter_HUD_CarGradeLevelTexture | 108,154 |
| `CarInfo` | Binding | LeftPlayer \| RightPlayer | Grid.DataContext |  | 144 |
| `CarDisplayName` | Binding | LeftPlayer/CarInfo \| RightPlayer/CarInfo | FZTextBlock.Text | A_StringToUpper | 162 |
| `UserProfile.FormattedGamertag` | Binding | LeftPlayer \| RightPlayer | FZTextBlock.MultiStringFormatter.Param1 | A_StringToUpper | 175 |
| `LeftPlayer` | Binding |  | Control.DataContext |  | 257 |
| `RightPlayer` | Binding |  | Control.DataContext |  | 270 |
| `TextureContextFilter` | Binding |  | FZMaterial.AttachedTextureContextLoader.ContextFilterSource x3 |  | 283,305,333 |

- Other bindings (element names, self, templated parent, static sources): 10.
- Local resources (54): System:Double 8, LinearTransformConverter 8, Thickness 8, Style 7, TransformGroup 4, KeyTime 3, SineEase 3, ImageSource 2, System:TimeSpan 2, OffsetKeyTime 2, HorizontalAlignment 2, Dock 2, CircleEase 1, MappingConverter 1, ControlTemplate 1
- Shared resources referenced (10 distinct, defined outside the file): `A_FZMaterialPresetAdditive` x2, `A_Color_White` x2, `A_DropShadowEffect_DefaultHud` x2, `A_StringToUpper` x2, `A_Converter_Grade_To_Preset` x1, `A_Style_FZTextBlock_HorizonA` x1, `A_Style_FZTextBlock_HorizonB` x1, `A_Converter_HUD_CarGradeLevelTexture` x1, `A_String_01FormatString` x1, `A_Style_FZMaterial_TextMenuItemShadow` x1
- Textures (8): `Textures/Anthem/TextureMaskGradients/Diagonal_Gradient.png`, `Textures/Anthem/TextureMaskGradients/Vertical_Gradient.png`, `Textures/Data_Bound/Eliminator/VS_Hud/CarNameRibbon.png`, `Textures/Data_Bound/Eliminator/VS_Hud/SlashMask_Bottom.png`, `Textures/Data_Bound/Eliminator/VS_Hud/VS.png`, `Textures/Data_Bound/Eliminator/VS_Hud/VSGlow.png`, `Textures/Data_Bound/Eliminator/VS_Hud/VSMask.png`, `Textures/Data_Bound/Eliminator/VS_Hud/VSSlash.png`

### HUDRadioControl

- File: `work/stock/UI/Controls/HUDRadioControl.xaml` (305 lines, 26687 bytes); `x:Class` `ForzaUI.HUDRadioControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `HorizontalAlignment="Left"`, `VerticalAlignment="Bottom"`, `Margin="0,0,0,351"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<ContentControl>` line 279 `Style="{StaticResource A_Style_RadioTransitions}"`.
- Layout root children: `<Grid>` L298
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:59` HUDData.Type=HUDStatusRadio; `Scenes/Anthem/A_CarMeetsHud.xaml:302` HUDData.Type=HUDStatusRadio Margin=0,0,0,320; `Scenes/Anthem/A_CopterHud.xaml:54` HUDData.Type=HUDStatusRadio; `Scenes/Anthem/A_Hud.xaml:89` HUDData.Type=HUDStatusRadio; `Scenes/Anthem/A_RouteBlueprintHud.xaml:97` HUDData.Type=HUDStatusRadio; `Scenes/Anthem/A_ViewGarage.xaml:36` HUDData.Type=HUDStatusRadio
- Named parts (4 outside resources, not counting visual states; 7 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (ContentControl L279), `VisualStateGroup` (VisualStateGroup L281), `EventFire` (EventFire L300)
- VisualStateGroup `VisualStateGroup` (L281): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `StationName` | Binding |  | trigger x6, setter ImageSource | A_MappingConverter_FZMaterial_Icon_FromStationString | 37,39,44,48,52,57,60 |
| `IsSkillSong` | Binding |  | setter Visibility | A_FZBooleanToVisibilityConverter | 88 |
| `IsInitialized` **trigger only** | Page |  | trigger |  | 108 |
| `IsLoading` | Binding |  | StackPanel.Visibility x2, trigger | A_FZBooleanToVisibilityConverter, A_FZBooleanToVisibilityConverter_Inverse | 148,172,187 |
| `ShouldDisplayError` | Binding |  | StackPanel.Visibility x2, trigger | A_FZBooleanToVisibilityConverter, A_FZBooleanToVisibilityConverter_Inverse | 149,167,215 |
| `TrackName` | Binding |  | FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 189 |
| `ArtistName` | Binding |  | FZMaterial.Visibility, FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter, A_StringVisConverter_UseHidden | 199,205 |
| `ErrorTitle` | Binding |  | FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 218 |
| `ErrorMessage` | Binding |  | FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 227 |
| `HasChangedStation` **trigger only** | Binding |  | trigger |  | 240 |

- Other bindings (element names, self, templated parent, static sources): 13.
- DataTriggers (11): `StationName = Horizon Wave`, `StationName = Horizon Block Party`, `StationName = Hospital Records`, `StationName = Horizon Pulse`, `StationName = StationOff`, `StationName = E3`, `HorizontalAlignment [ancestor:UserControl] = {x:Static HorizontalAlignment.Left}`, `HorizontalAlignment [ancestor:UserControl] = {x:Static HorizontalAlignment.Right}`, `Visibility={x:Static Visibility.Visible} & IsInitialized={StaticResource A_Boolean_True} = multi`, `IsLoading=True & ShouldDisplayError=False = multi`, `HasChangedStation = True`
- Local resources (12): Style 6, Color 2, System:Double 2, MappingConverter 1, ExponentialEase 1
- Shared resources referenced (9 distinct, defined outside the file): `A_Style_FZMaterial_DarkGlassHudItem` x4, `A_StringVisConverter` x4, `A_FZBooleanToVisibilityConverter` x3, `A_FZBooleanToVisibilityConverter_Inverse` x2, `A_Color_HUD_RadioAlternateText` x2, `A_Style_FZTextBlock_HudMedium` x1, `A_Boolean_True` x1, `A_Style_ProgressBar_WaitSpinner` x1, `A_StringVisConverter_UseHidden` x1
- Textures (12): `Textures/Anthem/HUD/RadioLogos/Gacha_City_Radio.png`, `Textures/Anthem/HUD/RadioLogos/HUD_RadioIcon_Off.png`, `Textures/Anthem/HUD/RadioLogos/Horizon_BassArena.png`, `Textures/Anthem/HUD/RadioLogos/Horizon_BlockParty.png`, `Textures/Anthem/HUD/RadioLogos/Horizon_Opus.png`, `Textures/Anthem/HUD/RadioLogos/Horizon_Pulse.png`, `Textures/Anthem/HUD/RadioLogos/Horizon_Wave.png`, `Textures/Anthem/HUD/RadioLogos/Horizon_XS.png`, `Textures/Anthem/HUD/RadioLogos/Hospital_Records.png`, `Textures/Anthem/HUD/RadioLogos/Streamer_Mode.png`, `Textures/Anthem/HUD/RadioLogos/Sub_Pop_black_and_white.png`, `Textures/Anthem/HUD/Skill_Song_Icon_Small.png`
- Fonts: `Horizon_B` x1
- Localised strings: `InGame.IDS_RadioLoading`
- Shipped modified in this workspace: VCCC-Minimap (UI.zip), VCCC-Minimap-CarSprite (UI.zip, retired), VCCC-Minimap-Classic (UI.zip, retired), VCCC-Minimap-Hidden (UI.zip, retired), VCCC-Minimap-NaviLink (UI.zip, retired), VCCC-Minimap-NorthUp (UI.zip, retired), VCCC-Minimap-Silver (UI.zip, retired), VCCC-Minimap-Yesterday (UI.zip, retired).

### HUDRewardRevealsControl

- File: `work/stock/UI/Controls/HUDRewardRevealsControl.xaml` (1321 lines, 108352 bytes), not strict XML (patched in memory for analysis only); `x:Class` `ForzaUI.HUDRewardRevealsControl`; root `<UserControl>`.
- Root attributes: `Margin="0,0,0,0"`, `VerticalAlignment="Center"`, `HorizontalAlignment="Right"`, `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 1290 `Height="242"`.
- Layout root children: `<Grid>` L1312 Width={StaticResource A_Double_RewardReveals_Width}
- Hosts: `Scenes/Anthem/A_CopterHud.xaml:75` HUDData.Type=HUDStatusRewardReveals; `Scenes/Anthem/A_Hud.xaml:188` HUDData.Type=HUDStatusRewardReveals
- Named parts (9 outside resources, not counting visual states; 61 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L1290), `VisualStateGroup` (UIVisualStateGroup L1292), `PART_XP` (Control L1313), `PART_Credits` (Control L1314), `PART_HorizonOpenXP` (Control L1315), `PART_FestivalCampaign` (Control L1316), `PART_DiscoveryCampaign` (Control L1317), `PART_Discoveries` (Control L1318)
- UIVisualStateGroup `VisualStateGroup` (L1292): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `Amount` | Binding | Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[] | DockPanel.Visibility x3, setter Visibility, setter Text, Decorator.Visibility, FZTextBlock.Text | A_NumUnitConverter_NoUnit_0dp, A_NumUnitConverter_ShowUnit_0dp_InsertMarkup, H_VisibleIfGreaterThanZero | 440,444,456,465,474,483,485 |
| `CurrentProgression.Id` | Binding | DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | FZMaterialPresetRoundtangle.GradientColorA, FZMaterialPresetRoundtangle.GradientColorB | H_MilestoneIdToColourA, H_MilestoneIdToColourB | 510 |
| `RequiredSlots` | Binding | Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[] | trigger x2, setter Height | A_RequiredSlotsToWinningsHeight, {CompareConverter} | 550,565,580 |
| `IsComplete` **trigger only** | Binding | Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[] | trigger x3 |  | 558,564,579 |
| `IsRevealed` **trigger only** | Binding | Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[] | trigger x2 |  | 563,578 |
| `ShowTick` | Binding | Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[] | setter Visibility | {FZBooleanToVisibilityConverter} | 603 |
| `IconPath` | Binding | Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[] | setter Visibility, setter MultiStringFormatter.Param1 | A_StringVisConverter | 633,638 |
| `Title` | Binding | Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[] | FZTextBlock.Text, FZTextBlock.Visibility | {StringVisConverter} | 663 |
| `Subtitle` | Binding | Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[] | FZTextBlock.Text, FZTextBlock.Visibility | {StringVisConverter} | 669 |
| `TotalTicker.TickerValue` | Binding | Credits \| DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | setter Text | A_NumUnitConverter_NoUnit_0dp | 703 |
| `CurrentProgression.MinAmount` | Binding | DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | ProgressBar.Minimum | A_IntToFloatConverter | 723 |
| `CurrentProgression.MaxAmount` | Binding | DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | ProgressBar.Maximum | A_IntToFloatConverter | 723 |
| `CurrentProgression.BarTicker.TickerValue` | Binding | DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | ProgressBar.Value | A_IntToFloatConverter | 723 |
| `CurrentProgression.BlockedText` | Binding | DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 732 |
| `CurrentProgression.LevelUpType` **trigger only** | Binding | DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | trigger |  | 762 |
| `WinningsScrollOffset` | Binding | Credits \| Discoveries \| DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | StackPanel.BlendValue.Input | {MathOperationConverter Operation=Multiply} | 771 |
| `Winnings` | Binding | Credits \| Discoveries \| DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | ItemsControl.ItemsSource |  | 785 |
| `CurrentProgression.Id` | Binding | Discoveries \| DiscoveryCampaign \| FestivalCampaign | setter ImageSource | H_MilestoneIdToBigBadgeImageSourcePath | 864 |
| `PART_UIPlayerData.UserProfile.XP` **only in a resource this file never references** | Scene context |  | FZMaterial.Color, FZTextBlock.Color | A_XPConverter, A_XPConverter_Text | 891,892 |
| `ActivateCommand` | Binding | (ancestor DataContext) | setter Command |  | 951 |
| `ActivateCommand.Enabled` | Binding | (ancestor DataContext) | setter Visibility, trigger | {FZBooleanToVisibilityConverter} | 952,976 |
| `CurrentProgression.Id` | Binding | Discoveries \| DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | setter Text | H_MilestoneIdToBigBadgeTitleText | 993 |
| `CurrentReward.Granted` **trigger only** | Binding | DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | trigger x2 |  | 1030,1054 |
| `CurrentReward.Reward.RewardType` | Binding | DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP | trigger x2, setter ImageSource, setter Text | A_GrantedRewardTypeToImageSourcePath, A_GrantedRewardTypeToTitleText | 1031,1033,1055,1057 |
| `XP` | Binding |  | StackPanel.DataContext |  | 1078 |
| `TotalTicker.TickerValue` | Binding | XP | FZTextBlock.Text | A_NumUnitConverter_ShowUnit_0dp_InsertMarkup | 1083 |
| `CurrentProgression.FromUserProfile` | Binding | XP | ContentControl.DataContext |  | 1090 |
| `CurrentProgression.ToUserProfile` | Binding | XP | ContentControl.DataContext |  | 1098 |
| `Credits` | Binding |  | StackPanel.DataContext |  | 1121 |
| `HorizonOpenXP` | Binding |  | StackPanel.DataContext |  | 1145 |
| `TotalTicker.TickerValue` | Binding | HorizonOpenXP | FZTextBlock.Text | A_NumUnitConverter_ShowUnit_0dp_InsertMarkup | 1150 |
| `CurrentProgression.FromAmount` | Binding | HorizonOpenXP | ContentControl.Content x2 |  | 1158,1167 |
| `FestivalCampaign` | Binding |  | StackPanel.DataContext |  | 1187 |
| `DiscoveryCampaign` | Binding |  | StackPanel.DataContext |  | 1224 |
| `Discoveries` | Binding |  | StackPanel.DataContext |  | 1260 |
| `TotalTicker.TargetTickerValue` | Binding | Discoveries | ContentControl.Content | A_NumUnitConverter_NoUnit_0dp | 1263 |

- Other bindings (element names, self, templated parent, static sources): 33.
- DataTriggers (10): `Tag [relative:{RelativeSource FindAncestor, AncestorType={x:Type Control}}] = {StaticResource A_Boolean_True}` x2, `CurrentReward.Granted={StaticResource A_Boolean_True} & CurrentReward.Reward.RewardType={x:Null} = multi` x2, `IsComplete = True`, `IsRevealed=True & IsComplete=False & RequiredSlots={Static CompareResult.LessThan} = multi`, `IsRevealed=True & IsComplete=False & RequiredSlots={Static CompareResult.GreaterThan} = multi`, `Tag [relative:{RelativeSource FindAncestor, AncestorType={x:Type ItemsControl}}] = {x:Static HUDRewardRevealType.Discoveries}`, `CurrentProgression.LevelUpType = {Static HUDProgressBarLevelUpType.Blocked}`, `DataContext.ActivateCommand.Enabled [relative:{RelativeSource FindAncestor, AncestorType={x:Type UserControl}}] = {x:Static Visibility.Collapsed}`
- Local resources (131): Style 22, MappingConverter 19, ControlTemplate 19, TimeSpan 18, UIStoryboard 18, OffsetKeyTime 12, KeyTime 7, Double 6, QuadraticEase 4, SkewTransform 1, Thickness 1, Color 1, Duration 1, Storyboard 1, DataTemplate 1
- Shared resources referenced (41 distinct, defined outside the file): `H_Color_Primary_White` x14, `H_Style_PostRaceItalicise` x9, `A_Boolean_True` x8, `H_VisibleIfGreaterThanZero` x5, `H_Color_Primary_Black` x5, `A_Color_HorizonOpen` x3, `A_NumUnitConverter_NoUnit_0dp` x3, `A_NumUnitConverter_ShowUnit_0dp_InsertMarkup` x3, `A_StringVisConverter` x3, `A_IntToFloatConverter` x3, `H_Color_Primary_Pink` x2, `H_Color_Glass_Purple_40pc` x2 (+29)
- Textures (26): `Textures/Anthem/Icons/PostRace/`, `Textures/Anthem/Icons/PostRace/Discover_Icon_Small.png`, `Textures/Anthem/Icons/PostRace/Discover_Japan_Topper.png`, `Textures/Anthem/Icons/PostRace/Discover_Map.png`, `Textures/Anthem/Icons/PostRace/Discovery_Topper.png`, `Textures/Anthem/Icons/PostRace/Eki_Stamp_01.png`, `Textures/Anthem/Icons/PostRace/Eki_Stamp_02.png`, `Textures/Anthem/Icons/PostRace/Eki_Stamp_03.png`, `Textures/Anthem/Icons/PostRace/Eki_Stamp_04.png`, `Textures/Anthem/Icons/PostRace/Eki_Stamp_05.png`, `Textures/Anthem/Icons/PostRace/Eki_Stamp_06.png`, `Textures/Anthem/Icons/PostRace/Eki_Stamp_07.png`, `Textures/Anthem/Icons/PostRace/Festival_Reward.png`, `Textures/Anthem/Icons/PostRace/Festival_Topper.png`, `Textures/Anthem/Icons/PostRace/Horizon_Play_Topper.png`, `Textures/Anthem/Icons/PostRace/Japan_Reward.png`, `Textures/Anthem/Icons/PostRace/Super_Wheelspin_Reward.png`, `Textures/Anthem/Icons/PostRace/Tick_Box.png`, `Textures/Anthem/Icons/PostRace/Wheelspin_Reward.png`, `Textures/Anthem/Icons/PostRace/Wristband_01.png`, `Textures/Anthem/Icons/PostRace/Wristband_02.png`, `Textures/Anthem/Icons/PostRace/Wristband_03.png`, `Textures/Anthem/Icons/PostRace/Wristband_04.png`, `Textures/Anthem/Icons/PostRace/Wristband_05.png`, `Textures/Anthem/Icons/PostRace/Wristband_06.png`, `Textures/Anthem/Icons/PostRace/Wristband_07.png`
- Fonts: `Horizon_A_tf` x1, `Horizon_B_tf` x1, `Horizon_C_tf` x1, `Horizon_C` x1
- Localised strings: `InGame.IDS_PostRace_Claim_Now`, `InGame.IDS_PostRace_Claim_Now_Fallback`, `InGame.IDS_PostRace_CreditsTitle`, `InGame.IDS_PostRace_DiscoveriesTitle`, `InGame.IDS_PostRace_LevelUp`, `InGame.IDS_PostRace_NewDiscoveryCampaignObjective`, `InGame.IDS_PostRace_NewFestivalCampaignObjective`, `InGame.IDS_PostRace_OpenMap`, `InGame.IDS_PostRace_OpenMap_Fallback`, `InGame.IDS_PostRace_Reward_Ready`, `InGame.IDS_PostRace_SuperWheelspin_Received`, `InGame.IDS_PostRace_Wheelspin_Received`, `InGame.IDS_PostRace_XPRewardsTitle`

### HUDRivalsEverywhereControl

- File: `work/stock/UI/Controls/HUDRivalsEverywhereControl.xaml` (3799 lines, 321551 bytes); `x:Class` `ForzaUI.HUDRivalsEverywhereControl`; root `<local:HUDControl>`.
- Root attributes: `Margin="0,0,0,0"`, `VerticalAlignment="Bottom"`; DataContext `{x:Null}`
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:105` HUDData.Type=HUDStatusRivalsEverywhere Margin=0,0,0,0; `Scenes/Anthem/A_Hud.xaml:179` HUDData.Type=HUDStatusRivalsEverywhere
- Named parts (55 outside resources, not counting visual states; 8 inside resources): `PART_OuterPanel` (Grid L3192), `PART_RecentBestPanel` (Grid L3406), `RecentBestBackground` (FZMaterial L3407), `RecentBestScoreText` (FZTextBlock L3415), `RecentBestScoreTextPrevious` (FZTextBlock L3418), `RecentBestPanelBoom` (FZMaterial L3428), `PanelRoot` (Grid L3439), `PanelContents` (Decorator L3444), `PanelBackground` (FZMaterial L3445), `ScoreScreenContents` (Decorator L3447), `ScoreScreenText` (FZTextBlock L3450), `NewPersonalBestContents` (Decorator L3458), `FailedContents` (Decorator L3465), `MedalEarnedContents` (Decorator L3473), `TargetToNextMedalContents` (Decorator L3486), `NewMedalEarnedContents` (Decorator L3503), `Star1` (FZMaterial L3510), `Star2` (FZMaterial L3511), `Star3` (FZMaterial L3512), `NewStar1` (FZMaterial L3513), `GlowStar1` (FZMaterial L3514), `NewStar2` (FZMaterial L3516), `GlowStar2` (FZMaterial L3517), `NewStar3` (FZMaterial L3519), `GlowStar3` (FZMaterial L3520), `GoldStar1` (FZMaterial L3522), `GoldStar2` (FZMaterial L3523), `GoldStar3` (FZMaterial L3524), `NewSeasonalMedalEarnedContents` (Decorator L3528), `RivalsComparisonContents` (Decorator L3546), `RivalPlayerEntry` (DockPanel L3552), `LocalPlayerEntry` (DockPanel L3559), `GlobalPositionContents` (Decorator L3570), `SplitContents` (Decorator L3595), `DriftAttackClippingZoneContents_Left` (Decorator L3608), `LeftUpChevron` (DockPanel L3612), `LeftDownChevron` (DockPanel L3615), `DriftAttackClippingZoneContents_Right` (Decorator L3621), `RightUpChevron` (DockPanel L3625), `RightDownChevron` (DockPanel L3628), `TextDisplayContents` (Decorator L3634), `TextDisplayText` (FZTextBlock L3640), `PanelGlow` (FZMaterial L3648), `PanelHeader` (Decorator L3652), `DriftAttackClippingZoneMultiplier` (FZTextBlock L3663), `ActivityTitlePrevious` (FZTextBlock L3676), `ActivityTitle` (FZTextBlock L3682), `IconBackingPrevious` (FZMaterial L3686), `IconBackingCurrent` (FZMaterial L3691), `PanelSheen` (FZMaterial L3696), `PanelBoom` (FZMaterial L3719), `Boom` (FZMaterial L3740), `IconRoot` (Grid L3759), `IconPrevious` (FZMaterial L3770), `IconCurrent` (FZMaterial L3775)
- UIVisualStateGroup `(unnamed)` (L3207): `PART_Hidden`, `PART_Hidden_Incomplete`, `PART_Failed`, `PART_ScoreScreen`, `PART_NewPersonalBest`, `PART_NewMedalEarned`, `PART_NewGoldMedalEarned`, `PART_NewSeasonalMedalEarned`, `PART_MedalEarned`, `PART_TargetToNextMedal`, `PART_RivalComparisonGood`, `PART_RivalComparisonBad`, `PART_RivalComparisonBeat`, `PART_RivalComparisonTie`, `PART_GlobalPosition`, `PART_SplitGood`, `PART_SplitBad`, `PART_SplitDragMeetsHold`, `PART_FinalScoreScreen`, `PART_TextDisplay`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `IsInDriftAttackClippingZone` **trigger only** | HUDDataBinding |  | trigger x4 |  | 749,1070,1306,1326 |
| `RivalEventType` | HUDDataBinding |  | trigger x6, setter ImageSource x2, Decorator.Visibility x2, FZTextBlock.Visibility | A_MappingConverter_DriftAttackVisibility, A_MappingConverter_FZMaterial_Icon_CanUseSeasonalIconBoolean, A_MappingConverter_FZMaterial_Icon_FromActivity, A_MappingConverter_FZMaterial_SeasonalIcon_FromActivity | 881,888,891,898,999,1087,1090,1093...(11) |
| `HasSeasonalObjective` **trigger only** | HUDDataBinding |  | trigger x5 |  | 889,982,1006,1016,1054 |
| `UITheme` **only in a resource this file never references** | HUDDataBinding |  | setter Color | A_MappingConverter_FZMaterial_IconBacking_FromUITheme | 975 |
| `CurrentSeason` **only in a resource this file never references** | HUDDataBinding |  | setter Color | A_MappingConverter_SeasonColor | 984 |
| `IsStuntPartyChallenge` **only in a resource this file never references; trigger only** | HUDDataBinding |  | trigger |  | 989 |
| `NewMedalIsAtMaximum` **trigger only** | HUDDataBinding |  | trigger x3 |  | 1005,1015,1053 |
| `CurrentMedalIsAtMaximum` **trigger only** | HUDDataBinding |  | trigger x2 |  | 1026,1062 |
| `NewMedal` **trigger only** | HUDDataBinding |  | trigger x5 | A_CompareConverter | 1116,1224,1238,1252,1270 |
| `State` | HUDDataBinding |  | FZTextBlock.BindingProxy.A x2, FZMaterial.PropertyChangeHistory.Input x2, FZMaterial.BindingProxy.A x2, trigger, setter Visibility, FZTextBlock.PropertyChangeHistory.Input | A_MappingConverter_DriftAttackVisibility_FromRivalsState | 1117,1296,3663,3676,3682,3686,3691,3770...(9) |
| `CurrentMedal` **trigger only** | HUDDataBinding |  | trigger x10 | A_CompareConverter | 1136,1140,1151,1155,1166,1170,1225,1239...(10) |
| `IsGoodSplit` **trigger only** | HUDDataBinding |  | trigger |  | 1283 |
| `IsDrifting` **trigger only** | HUDDataBinding |  | trigger x2 |  | 1307,1327 |
| `ActivateCommand` **trigger only** | HUDDataBinding |  | trigger | A_Converter_IsNotNull | 1347 |
| `RecentBestScoreText` | HUDDataBinding |  | trigger, FZTextBlock.Text, FZTextBlock.PropertyChangeHistory.Input | A_StringVisConverter | 1396,3415,3418 |
| `ScoreText` | HUDDataBinding |  | FZTextBlock.Text | A_StringToUpper | 3450 |
| `FailedText` | HUDDataBinding |  | FZTextBlock.Text |  | 3466 |
| `MedalAwardSubString` | HUDDataBinding |  | FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 3488 |
| `PART_UISceneContext.LangStr` | Scene context |  | FZTextBlock.Margin x3 | A_LangStrToTargetToNextMedalSubStringMargin | 3488,3531,3572 |
| `MedalAwardMainString` | HUDDataBinding |  | FZTextBlock.Text |  | 3495 |
| `RivalComparison.ScoreText` | HUDDataBinding |  | FZTextBlock.Text | A_Converter_TrimInlineMarkupAndToUpper | 3553 |
| `RivalComparison.UserProfile.FormattedGamertag` | HUDDataBinding |  | FZTextBlock.Text |  | 3557 |
| `PlayerComparison.ScoreText` | HUDDataBinding |  | FZTextBlock.Text | A_Converter_TrimInlineMarkupAndToUpper | 3560 |
| `PlayerComparison.UserProfile.FormattedGamertag` | HUDDataBinding |  | FZTextBlock.Text |  | 3565 |
| `GlobalPositionScoreText` | HUDDataBinding |  | FZTextBlock.Text |  | 3572 |
| `ActivateCommand` | Binding |  | ControllerButtonControl.Command x2 |  | 3587,3636 |
| `SplitText` | HUDDataBinding |  | FZTextBlock.Text |  | 3603 |
| `TextDisplayText` | HUDDataBinding |  | FZTextBlock.Text |  | 3640 |
| `DriftAttackClippingZoneMultiplier` | HUDDataBinding |  | FZTextBlock.Text |  | 3663 |
| `ActivityTitle` | HUDDataBinding |  | FZTextBlock.Text x2 |  | 3676,3682 |
| `Reward.RewardType` | HUDDataBinding |  | FZMaterial.BindingProxy.B |  | 3775 |

- Other bindings (element names, self, templated parent, static sources): 32.
- DataTriggers (34): `NewMedal=1 & CurrentMedal=-1 = multi` x4, `CurrentMedal [huddata] = 1` x3, `CurrentMedal [huddata] = -1` x3, `IsInDriftAttackClippingZone [huddata] = True` x2, `(local:BindingProxy.A) [self] = {StaticResource A_Boolean_True}` x2, `RivalEventType [huddata] = {x:Static local:HUDRivalEventType.LabyrinthSkillMode}` x2, `NewMedalIsAtMaximum={StaticResource A_Boolean_True} & HasSeasonalObjective={StaticResource A_Boolean_False} & (local:BindingProxy.A)={x:Static local:HUDRivalState.NewGoldMedalEarned} = multi` x2, `(local:BindingProxy.A)={StaticResource A_Boolean_True} & CurrentMedalIsAtMaximum={StaticResource A_Boolean_True} = multi` x2, `IsInDriftAttackClippingZone={StaticResource A_Boolean_True} & IsDrifting={StaticResource A_Boolean_True} = multi` x2, `ImageSource [self] = {x:Static Visibility.Collapsed}`, `RivalEventType={StaticResource A_Boolean_True} & HasSeasonalObjective={StaticResource A_Boolean_True} = multi`, `(local:BindingProxy.A)={StaticResource A_Boolean_True} & HasSeasonalObjective={StaticResource A_Boolean_True} = multi`, `IsStuntPartyChallenge [huddata] = True`, `NewMedalIsAtMaximum={StaticResource A_Boolean_True} & HasSeasonalObjective={StaticResource A_Boolean_True} & (local:BindingProxy.A)={x:Static local:HUDRivalState.NewSeasonalMedalEarned} = multi`, `RivalEventType [huddata] = {x:Static local:HUDRivalEventType.DangerSign}`, `RivalEventType [huddata] = {x:Static local:HUDRivalEventType.HeadToHead}`, `RivalEventType [huddata] = {x:Static local:HUDRivalEventType.DriftAttack}`, `NewMedal=-1 & State={x:Static local:HUDRivalState.NewMedalEarned} = multi`, `IsGoodSplit [huddata] = False`, `ActivateCommand [huddata] = {StaticResource A_Boolean_True}`, `RecentBestScoreText [huddata] = {x:Static Visibility.Visible}`
- Local resources (341): UIStoryboard 89, DoubleAnimationUsingKeyFrames 56, Style 39, KeyTime 31, ObjectAnimationUsingKeyFrames 30, ImageSource 30, System:Double 23, MappingConverter 14, System:String 5, Storyboard 5, Duration 4, Thickness 3, ExponentialEase 3, ColorAnimationUsingKeyFrames 3, FZMaterialPresetRoundtangle 2, PowerEase 1, CubicEase 1, MultiConverter 1, LinearTransformConverter 1
- Shared resources referenced (63 distinct, defined outside the file): `A_Boolean_True` x57, `A_CompareConverter` x15, `A_Color_HUD_HighlightText` x11, `A_Color_DriftAttack_ClippingZoneChevronInactive` x8, `H_Color_Primary_White` x7, `A_Boolean_False` x6, `H_Color_Primary_Pink` x4, `A_FZMaterialPresetAdditive` x4, `A_SkewTransform_HUD_Italics` x4, `H_Color_Primary_Yellow` x3, `A_Color_DriftAttack_ClippingZoneChevronActive` x3, `A_Color_Notifications_UITheme_HorizonRush` x3 (+51)
- Textures (39): `Textures/Anthem/HUD/AmbientChallengeMedals/GlowCloud.png`, `Textures/Anthem/HUD/AmbientChallengeMedals/Gold_Star.png`, `Textures/Anthem/HUD/AmbientChallengeMedals/Icon_Backing_Complete.png`, `Textures/Anthem/HUD/AmbientChallengeMedals/Star_Glow.png`, `Textures/Anthem/HUD/AmbientChallengeMedals/Star_Mask.png`, `Textures/Anthem/HUD/Drift_Attack_Chevron.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Accolades.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Bucket.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Bullseye.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DangerSign.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DangerSign_Seasonal.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DragEvent.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DragMeet.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DragMeet_Seasonal.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DriftAttack.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DriftAttack_Seasonal.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DriftRun.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DriftZone.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_DriftZone_Seasonal.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_H2H.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Horizon_Rush.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Leaderboard.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_LimitBreaker.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_MiniMissions.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Mixer.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Perks.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_PinataPop.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Rivals.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_SpeedTrap.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_SpeedTrap_Seasonal.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_SpeedZone.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_SpeedZone_Seasonal.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_TimeAttack.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_TimeAttack_Seasonal.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Trailblazer.png`, `Textures/Anthem/HUD/MinorNotificationIcons/Notification_Trailblazer_Seasonal.png`, `Textures/Data_Bound/Anthem/Rivals/Accolades.png`, `Textures/Data_Bound/Anthem/Rivals/ElipseGlow.png`, `Textures/Data_Bound/HUD/StuntParty/Notification_StuntParty_Backing.png`
- Fonts: `Horizon_B_tf` x1
- Literal colours (5 distinct): `#FFFFFFFF` x13, `#00000000` x2, `#9AFFFFFF` x2, `#FFFEFF49` x1, `#FFFFFF` x1
- Localised strings: `Rivals.IDS_AccoladesFormat`, `Rivals.IDS_NewPBSmall`, `Rivals.IDS_RecentBest`, `Rivals.IDS_SeasonalObjectiveCompleted_Bottom`, `Rivals.IDS_SeasonalObjectiveCompleted_Top`, `Rivals.IDS_ViewLeaderboard`
- Bindings inside XML comments: `(local:PropertyChangeHistory.Previous)` (element:IconPrevious, L3780), `(local:BindingProxy.A)` (element:IconCurrent, L3780), `(local:BindingProxy.B)` (element:IconCurrent, L3780)
- Statically hidden elements (literal Visibility/Opacity, not targeted by name in this file): `<FZMaterial>` `PanelGlow` L3648 Opacity=0 (0 descendants, 0 bindings)

### HUDSkillControl

- File: `work/stock/UI/Controls/HUDSkillControl.xaml` (1325 lines, 123512 bytes); `x:Class` `ForzaUI.HUDSkillControl`; root `<local:HUDControl>`.
- Root attributes: `x:Name="HUDSkillControl"`, `Margin="0, 80, 0, 0"`, `VerticalAlignment="Top"`, `HorizontalAlignment="Center"`; DataContext `{x:Null}`
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:67` HUDData.Type=HUDStatusSkill; `Scenes/Anthem/A_Hud.xaml:94` HUDData.Type=HUDStatusSkill
- Named parts (29 outside resources, not counting visual states; 0 inside resources): `HUDSkillControl` (HUDControl L1), `OuterPanel` (Grid L440), `FinalScore` (StackPanel L1057), `FinalScoreGlow` (FZMaterial L1072), `TopBounds` (Grid L1094), `ChainPanel` (StackPanel L1107), `ChainScorePanel` (Decorator L1117), `ChainScore` (FZTextBlock L1126), `ChainMultiplier` (Grid L1129), `ChainX` (FZTextBlock L1141), `ChainMultiplierNum` (Decorator L1143), `ChainMultiplierGlow` (FZMaterial L1154), `BottomBounds` (Grid L1176), `SkillPanelA` (Decorator L1177), `SkillComboBackingALeft` (FZMaterial L1179), `SkillIconA` (Decorator L1185), `SkillNameA` (Decorator L1197), `SkillScoreA` (Decorator L1212), `SkillComboBackingARight` (FZMaterial L1214), `SkillPanelB` (Decorator L1240), `SkillComboBackingBLeft` (FZMaterial L1242), `SkillIconB` (Decorator L1248), `SkillNameB` (Decorator L1260), `SkillScoreB` (Decorator L1275), `SkillComboBackingBRight` (FZMaterial L1277), `SkillPanelGlow` (FZMaterial L1303), `EventFire` (EventFire L1319), `MultiplierAudioEvent` (AudioEvent L1320), `SkillChainBankedAudioEvent` (AudioEvent L1321)
- VisualStateGroup `(unnamed)` (L1028): `PART_Hidden`, `PART_SkillNewA`, `PART_SkillNewB`, `PART_SkillExpiringA`, `PART_SkillExpiringB`, `PART_HideA`, `PART_HideB`, `PART_ChainCompleted`, `PART_ChainCancelled`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `ActiveTrack` | Page |  | setter Color x5 | A_Converter_ExpansionToComboIconColor, A_Converter_ExpansionToMultiplierTextColor, A_Converter_ExpansionToScoreColor, A_Converter_ExpansionToTextXForSkillSongs | 159,186,204,347,423 |
| `IsSkillSong` | HUDDataBinding |  | trigger x4, setter Visibility | A_FZBooleanToVisibilityConverter | 171,183,201,427,435 |
| `Skills[i].SkillStyle` | Tag (code-pushed) | Tag <- {HUDDataBinding Skills[0\|1]} | setter Color x4, trigger x4, setter Margin x2, setter Effect, setter Visibility | A_Converter_SkillStyleToLinkIconVisibility, A_MappingConverter_UISkillStyleToNameTextMargin, A_MappingConverter_UISkillStyleToScorePanelColor, A_MappingConverter_UISkillStyleToScoreTextColor, A_MappingConverter_UISkillStyleToScoreTextMargin, A_MappingConverter_UISkillStyleToSkillPanelColor, A_MappingConverter_UISkillStyleToTextColor, A_MappingConverter_UISkillStyleToTextEffect | 220,258,259,263,266,291,292,315...(12) |
| `Skills[i].Skill` | Tag (code-pushed) | Tag <- {HUDDataBinding Skills[0\|1]} | setter Text x3 | A_StringToUpper | 260,264,267 |
| `Skills[i].SkillType` | Tag (code-pushed) | Tag <- {HUDDataBinding Skills[0\|1]} | setter Margin, setter ImageSource | A_MappingConverter_UISkillTypeToComboIconImageSource, A_MappingConverter_UISkillTypeToComboIconMargin | 346,348 |
| `Skills[i].LinkSkillGrade` | Tag (code-pushed) | Tag <- {HUDDataBinding Skills[0\|1]} | setter ImageSource | A_Converter_LinkSkillGrade_to_ImageSource | 373 |
| `IsPB` | HUDDataBinding |  | FZTextBlock.Visibility | A_FZBooleanToVisibilityConverter | 1058 |
| `FinalScore` | HUDDataBinding |  | FZTextBlock.Text |  | 1060 |
| `HideScores` | HUDDataBinding |  | Decorator.Visibility x2, Grid.Visibility | A_FZBooleanToVisibilityConverter_Inverse | 1094,1212,1275 |
| `ScaleX` | HUDDataBinding |  | ScaleTransform.ScaleX |  | 1098 |
| `ScaleY` | HUDDataBinding |  | ScaleTransform.ScaleY |  | 1098 |
| `NoiseOffsetAngle` | HUDDataBinding |  | RotateTransform.Angle |  | 1100 |
| `NoiseOffsetX` | HUDDataBinding |  | TranslateTransform.X |  | 1101 |
| `NoiseOffsetY` | HUDDataBinding |  | TranslateTransform.Y |  | 1101 |
| `Score` | HUDDataBinding |  | FZTextBlock.Text |  | 1126 |
| `MultiplierString` | HUDDataBinding |  | FZTextBlock.Text |  | 1149 |
| `Skills[i]` | HUDDataBinding |  | FZMaterial.Tag x6 |  | 1179,1184,1214,1242,1247,1277 |
| `Skills[i].SkillScore` | Tag (code-pushed) | Tag <- {HUDDataBinding Skills[0\|1]} | FZTextBlock.Text x2 |  | 1217,1280 |

- Other bindings (element names, self, templated parent, static sources): 1.
- DataTriggers (8): `IsSkillSong [huddata] = True` x4, `Tag.SkillStyle [ancestor:FZMaterial] = {x:Static UISkillStyle.Combo}`, `Tag.SkillStyle [ancestor:FZMaterial] = {x:Static UISkillStyle.FastAndClean}`, `Tag.SkillStyle [ancestor:FZMaterial] = {x:Static UISkillStyle.HotWheels}`, `Tag.SkillStyle [ancestor:FZMaterial] = {x:Static UISkillStyle.Thrill}`
- Local resources (114): ImageSource 42, MappingConverter 16, Style 16, Storyboard 14, System:Double 8, CircleEase 4, UIStoryboard 4, QuadraticEase 3, Duration 3, FZMaterialPresetRoundtangle 2, ExponentialEase 1, KeyTime 1
- Shared resources referenced (22 distinct, defined outside the file): `A_SkewTransform_HUD_Italics` x6, `A_Color_Transparent` x6, `A_DropShadowEffect_SkillsHud` x5, `A_Color_Skills_Combo_Foreground` x5, `A_Color_HUD_SkillsText` x3, `A_Color_HUD_Text` x3, `A_FZBooleanToVisibilityConverter` x3, `A_Color_HUD_GlowTint` x3, `A_FZMaterialPresetAdditive` x3, `A_FZBooleanToVisibilityConverter_Inverse` x3, `A_Style_FZTextBlock_HorizonA` x2, `A_Color_Skills_FastAndClean_Foreground` x2 (+10)
- Textures (43): `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Abominable.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_AirbornePass.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Bamboo.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Barrel.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_BarrelRoll.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Candy.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Charge.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Corkscrew.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_CrashLanding.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Daredevil.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_DoubleInfection.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_DoubleKing.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_EbisuStyle.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_FeedMe.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Goal.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_HardCharger.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Kangaroo.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_KeepUp.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Landscaping.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_LoopTheLoop.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_LuckyEscape.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Lumberjack.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Prickly.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_ShowOff.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Shredder.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_SideSwipe.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_SkillChain.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Skillboard.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_SlingShot.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Snack.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Snowman.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_SpeedBoost.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Stuntman.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_ThreadingTheNeedle.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Thrill.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_Trashman.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_TreasureChest.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_TriplePass.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_UnderTheSea.png`, `Textures/Anthem/HUD/SkillCombos/Combo_Icon_WreckingBall.png`, `Textures/Anthem/HUD/Skill_Player_Icon.png`, `Textures/Anthem/HUD/SkillsLargeGlow.png`, `Textures/Data_Bound/PDLC1/Skills_Hot_Wheels_Logo.png`
- Literal colours (1 distinct): `#FFFFFFFE` x1
- Localised strings: `RaceFeats.IDS_Multiplier_X`, `RaceFeats.IDS_NewPB`
- Shipped modified in this workspace: VCCC-SkillHUD (loose).

### HUDSkillSongControl

- File: `work/stock/UI/Controls/HUDSkillSongControl.xaml` (201 lines, 15240 bytes); `x:Class` `ForzaUI.HUDSkillSongControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `Margin="0,-6,0,0"`, `VerticalAlignment="Top"`, `HorizontalAlignment="Center"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 113 `VerticalAlignment="Top"`, `HorizontalAlignment="Center"`.
- Layout root children: `<StackPanel>` L165 x:Name=MainPanel HorizontalAlignment=Right; `<local:FZMaterial>` L188 x:Name=Boom Width=400 Height=200 VerticalAlignment=Center Margin=-200,-40,-200,-100; `<local:EventFire>` L197 x:Name=EventFire; `<local:AudioEvent>` L198 x:Name=ShowAudioEvent
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:69` HUDData.Type=HUDStatusSkillSong; `Scenes/Anthem/A_Hud.xaml:96` HUDData.Type=HUDStatusSkillSong
- Named parts (8 outside resources, not counting visual states; 3 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L113), `VisualStateGroup` (VisualStateGroup L115), `MainPanel` (StackPanel L165), `SkillSongIcon` (FZMaterial L169), `Boom` (FZMaterial L188), `EventFire` (EventFire L197), `ShowAudioEvent` (AudioEvent L198)
- VisualStateGroup `VisualStateGroup` (L115): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `IsInitialized` **trigger only** | Page |  | trigger |  | 78 |
| `CompletionPercent` | Binding |  | ProgressBar.Value |  | 171 |
| `RemainingTime` | Binding |  | FZTextBlock.Text |  | 180 |

- Other bindings (element names, self, templated parent, static sources): 2.
- DataTriggers (1): `Visibility={x:Static Visibility.Visible} & IsInitialized={StaticResource A_Boolean_True} = multi`
- Local resources (8): ExponentialEase 3, Style 3, System:Double 2
- Shared resources referenced (4 distinct, defined outside the file): `H_Color_Primary_Black` x2, `A_Style_FZTextBlock_HudMediumLarge` x1, `A_Boolean_True` x1, `A_FZMaterialPresetAdditive` x1
- Textures (3): `Textures/Anthem/HUD/Skill_Song_Glow.png`, `Textures/Anthem/HUD/Skill_Song_Icon_Large.png`, `Textures/Anthem/HUD/SkillsLargeGlow.png`
- Literal colours (3 distinct): `#CC888888` x1, `#FFFFF200` x1, `#CDFFFFFF` x1
- Localised strings: `InGame.IDS_HUD_SkillSong`
- Shipped modified in this workspace: VCCC-SkillHUD (loose).

### HUDSkillTokenControl

- File: `work/stock/UI/Controls/HUDSkillTokenControl.xaml` (653 lines, 55874 bytes); `x:Class` `ForzaUI.HUDSkillTokenControl`; root `<local:HUDControl>`.
- Root attributes: `Margin="0,37,0,0"`, `VerticalAlignment="Top"`, `HorizontalAlignment="Center"`, `x:Name="ControlRoot"`; DataContext `{x:Null}`
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:68` HUDData.Type=HUDStatusSkillToken; `Scenes/Anthem/A_Hud.xaml:95` HUDData.Type=HUDStatusSkillToken
- Named parts (15 outside resources, not counting visual states; 5 inside resources): `ControlRoot` (HUDControl L1), `OuterPanel` (Grid L128), `TokenElement` (StackPanel L531), `TokenIcon` (Grid L541), `SmallTokenIcon` (FZMaterial L554), `LargeTokenIcon` (FZMaterial L564), `LargeTokenGlowSoft` (FZMaterial L574), `TokenSilhouette` (FZMaterial L584), `TokenBar` (Grid L610), `TokenCounter` (Control L641), `AwardTokenAudioEvent` (AudioEvent L645), `FinishedAudioEvent` (AudioEvent L646), `CountPointsAudioEvent` (AudioEvent L647), `EventFire` (EventFire L648), `EventFireSheenTrigger` (EventFire L649)
- VisualStateGroup `(unnamed)` (L512): `PART_Hidden`, `PART_CountPoints`, `PART_AwardToken`, `PART_CountTokens`, `PART_Finished`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `TokenMultiplierNoiseOffsetAngle` | HUDDataBinding |  | RotateTransform.Angle |  | 39 |
| `TokenMultiplierNoiseOffsetX` | HUDDataBinding |  | TranslateTransform.X |  | 40 |
| `TokenMultiplierNoiseOffsetY` | HUDDataBinding |  | TranslateTransform.Y |  | 40 |
| `TokenMultiplier` | HUDDataBinding |  | FZTextBlock.Text |  | 48 |
| `ActiveTrack` | Page |  | FZMaterial.Color | A_Converter_ExpansionToBarColor | 611 |
| `BarGlowOpacity` | HUDDataBinding |  | FZMaterialPresetRadialBar.TipGlowFade |  | 615 |
| `SliderPoints` | HUDDataBinding |  | FZMaterialPresetRadialBar.Ratio |  | 615 |

- Other bindings (element names, self, templated parent, static sources): 0.
- EventTriggers: `Binding.TargetUpdated` x1
- Local resources (24): Storyboard 12, ExponentialEase 3, CircleEase 3, ImageBrush 2, MappingConverter 1, Duration 1, QuadraticEase 1, ControlTemplate 1
- Shared resources referenced (6 distinct, defined outside the file): `H_Color_Primary_Yellow` x2, `A_FZMaterialPresetRoundtangle_FlatPanel_InnerAll` x2, `H_Color_Primary_Black` x2, `A_Color_HUD_SkillsText` x1, `A_SkewTransform_HUD_Italics` x1, `A_FZMaterialPresetAdditive` x1
- Textures (8): `Textures/Anthem/HUD/SkillBarTipGlow.png`, `Textures/Anthem/HUD/SkillTokenGlow.png`, `Textures/Anthem/HUD/SkillTokenIcon.png`, `Textures/Anthem/HUD/SkillTokenIcon_Small.png`, `Textures/Anthem/HUD/SkillTokenSilhouetteIcon.png`, `Textures/Anthem/HUD/Skills_Bar_Outline.png`, `Textures/Anthem/HUD/TokenMultiplierSheenTexture.png`, `Textures/Anthem/TextureMaskGradients/Diagonal_Gradient.png`
- Fonts: `Horizon_A_tf` x2
- Literal colours (3 distinct): `#40000000` x1, `#CC888888` x1, `#66000000` x1
- Localised strings: `RaceFeats.IDS_Multiplier_X`
- Shipped modified in this workspace: VCCC-SkillHUD (loose).

### HUDSpeedometerControl

- File: `work/stock/UI/Controls/HUDSpeedometerControl.xaml` (2625 lines, 248306 bytes); `x:Class` `ForzaUI.HUDSpeedometerControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `HorizontalAlignment="Right"`, `VerticalAlignment="Bottom"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 2568 `RenderTransformOrigin="0.5,0.5"`.
- Layout root children: `<Control>` L2596 x:Name=Speedo HorizontalAlignment=Center VerticalAlignment=Center; `<MappingConverterResourcePreloader>` L2611
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:54` x:Name=HUDStatusSpeedometer HUDData.Type=HUDStatusSpeedometer; `Scenes/Anthem/A_Hud.xaml:114` HUDData.Type=HUDStatusSpeedometer VerticalAlignment=Bottom HorizontalAlignment=Right Visibility={Binding IsSpeedoVisible, RelativeSource={RelativeSource AncestorType=Page}, Converter={StaticResource A_FZBooleanToVisibilityConverter}}; `Scenes/Anthem/A_RouteBlueprintHud.xaml:92` x:Name=HUDStatusSpeedometer HUDData.Type=HUDStatusSpeedometer
- Named parts (4 outside resources, not counting visual states; 81 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L2568), `VisualStateGroup` (VisualStateGroup L2570), `Speedo` (Control L2596)
- VisualStateGroup `VisualStateGroup` (L2570): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `IsABSAvailable` | Binding |  | Grid.Visibility x2 | A_FZBooleanToVisibilityConverter | 963,1076 |
| `IsABSOn` **trigger only** | Binding |  | trigger x4 |  | 971,979,1084,1092 |
| `AreHeadlightsOn` **trigger only** | Binding |  | trigger x28 |  | 972,980,998,1006,1024,1032,1050,1058...(28) |
| `IsTCRAvailable` | Binding |  | Grid.Visibility x2 | A_FZBooleanToVisibilityConverter | 989,1102 |
| `IsTCROn` **trigger only** | Binding |  | trigger x4 |  | 997,1005,1110,1118 |
| `IsLCAvailable` | Binding |  | Grid.Visibility x2 | A_FZBooleanToVisibilityConverter | 1015,1128 |
| `IsLCOn` **trigger only** | Binding |  | trigger x4 |  | 1023,1031,1136,1144 |
| `IsSTMAvailable` | Binding |  | Grid.Visibility x2 | A_FZBooleanToVisibilityConverter | 1041,1154 |
| `IsSTMOn` **trigger only** | Binding |  | trigger x4 |  | 1049,1057,1162,1170 |
| `IsUsingMPH` **trigger only** | Binding |  | trigger x4 |  | 1185,1189,1204,1207 |
| `IsShiftLightOn` | Binding |  | setter Visibility x9, trigger x2 | A_FZBooleanToVisibilityConverter, A_FZBooleanToVisibilityConverter_Inverse | 1234,1239,1251,1264,1298,1310,1350,1359...(11) |
| `Gear` | Binding |  | setter ImageSourceNoPreload x16, trigger x2 | A_MappingConverter_Gear_Analog, A_MappingConverter_Gear_Analog_Redline, A_MappingConverter_Gear_Analog_Redline_Glow, A_MappingConverter_Gear_Digital, A_MappingConverter_Gear_Digital_Redline, A_MappingConverter_Gear_Digital_Redline_Glow, A_MappingConverter_Gear_Digital_Redline_Glow_UseDriveFor1, A_MappingConverter_Gear_Digital_Redline_UseDriveFor1, A_MappingConverter_Gear_Digital_UseDriveFor1, A_MappingConverter_Gear_Electric, A_MappingConverter_Gear_Electric_Redline, A_MappingConverter_Gear_Electric_Redline_Glow, A_MappingConverter_Gear_Electric_Redline_Glow_UseDriveFor1, A_MappingConverter_Gear_Electric_Redline_UseDriveFor1, A_MappingConverter_Gear_Electric_UseDriveFor1, {CompareConverter } | 1235,1242,1245,1252,1255,1258,1271,1278...(18) |
| `UseDriveFor1` **trigger only** | Binding |  | trigger x18 |  | 1254,1257,1269,1276,1283,1290,1300,1303...(18) |
| `GearNext` | Binding |  | setter ImageSourceNoPreload x4 | A_MappingConverter_Gear_Electric, A_MappingConverter_Gear_Electric_UseDriveFor1, A_MappingConverter_Gear_Small_Electric, A_MappingConverter_Gear_Small_Electric_UseDriveFor1 | 1371,1374,1383,1386 |
| `GearPrevious` | Binding |  | setter ImageSourceNoPreload x2 | A_MappingConverter_Gear_Small_Electric, A_MappingConverter_Gear_Small_Electric_UseDriveFor1 | 1395,1398 |
| `IsVisible` | Binding | RPMGaugeNumbers[i] | setter Visibility | A_FZBooleanToVisibilityConverter | 1404 |
| `XPos` | Binding | RPMGaugeNumbers[i] | TranslateTransform.X |  | 1410 |
| `YPos` | Binding | RPMGaugeNumbers[i] | TranslateTransform.Y |  | 1410 |
| `IsRedline` **trigger only** | Binding | RPMGaugeNumbers[i] | trigger x2 |  | 1415,1423 |
| `IsLit` **trigger only** | Binding | RPMGaugeNumbers[i] | trigger x2 |  | 1418,1424 |
| `Number` | Binding | SpeedoDialNumbers[i] | setter ImageSourceNoPreload | A_MappingConverter_SpeedNumber_To_TexturePath_Electric | 1435 |
| `SpeedLessHundred` | Binding |  | FZMaterial.BindingProxy.B x40 |  | 1468,1472,1476,1480,1484,1488,1492,1496...(40) |
| `SpeedDigitHundred` | Binding |  | FZMaterial.Visibility x40 | {CompareConverter Value=0, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=1, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=2, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=3, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=4, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=5, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=6, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=7, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=8, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=9, Equal=Visible, NotEqual=Hidden} | 1468,1472,1476,1480,1484,1488,1492,1496...(40) |
| `SpeedLessTen` | Binding |  | FZMaterial.BindingProxy.B x40 |  | 1510,1514,1518,1522,1526,1530,1534,1538...(40) |
| `SpeedDigitTen` | Binding |  | FZMaterial.Visibility x40 | {CompareConverter Value=0, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=1, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=2, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=3, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=4, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=5, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=6, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=7, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=8, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=9, Equal=Visible, NotEqual=Hidden} | 1510,1514,1518,1522,1526,1530,1534,1538...(40) |
| `SpeedLessOrEqualOne` | Binding |  | FZMaterial.BindingProxy.B x40 |  | 1552,1556,1560,1564,1568,1572,1576,1580...(40) |
| `SpeedDigitOne` | Binding |  | FZMaterial.Visibility x40 | {CompareConverter Value=0, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=1, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=2, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=3, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=4, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=5, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=6, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=7, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=8, Equal=Visible, NotEqual=Hidden}, {CompareConverter Value=9, Equal=Visible, NotEqual=Hidden} | 1552,1556,1560,1564,1568,1572,1576,1580...(40) |
| `GaugeRedlineAmount` | Binding |  | FZMaterialPresetDigitalGauge.RedLineAmount, FZMaterialPresetAnalogGauge.RedLineAmount |  | 1643,1760 |
| `GaugeSmallDashAmount` | Binding |  | FZMaterialPresetDigitalGauge.SmallDash, FZMaterialPresetAnalogGauge.SmallDash |  | 1643,1760 |
| `GaugeLargeDashAmount` | Binding |  | FZMaterialPresetDigitalGauge.LargeDash, FZMaterialPresetAnalogGauge.LargeDash |  | 1643,1760 |
| `RPMGaugeNumbers[i]` | Binding |  | FZMaterial.DataContext x31 |  | 1764,1765,1766,1767,1768,1769,1770,1771...(31) |
| `ABSAngle` | Binding |  | RotateTransform.Angle x2 |  | 1802,2074 |
| `TCRAngle` | Binding |  | RotateTransform.Angle x2 |  | 1808,2080 |
| `LCAngle` | Binding |  | RotateTransform.Angle x2 |  | 1814,2086 |
| `STMAngle` | Binding |  | RotateTransform.Angle x2 |  | 1820,2092 |
| `NeedleAngle` | Binding |  | RotateTransform.Angle x2 |  | 1831,2122 |
| `NeedleBlur` | Binding |  | FZMaterialPresetAnalogNeedle.BlurAmount x2 |  | 1840,2131 |
| `GearGaugeState` | Binding |  | FZMaterial.ImageSourceNoPreload x2, ProgressBar.MultiDataConversion.Parameter x2, StackPanel.Margin | A_MappingConverter_GearGaugeState_To_ElectricDigital_RegenPowerBarMargins, A_MappingConverter_GearGaugeState_To_ElectricDigital_RegenPowerBarWidth, A_MappingConverter_GearGaugeState_To_TexturePath_Electric, A_MappingConverter_GearGaugeState_To_TexturePath_ElectricDigital | 1996,2315,2515,2521,2537 |
| `SpeedoDialNumbers[i]` | Binding |  | FZMaterial.DataContext x9 |  | 2004,2011,2018,2025,2032,2039,2046,2053...(9) |
| `RegenFillAmount` | Binding |  | ProgressBar.Value x2 | {MathOperationConverter Operation=Add} | 2280,2521 |
| `RegenPowerRatio` | Binding |  | ProgressBar.Width x2, ProgressBar.MultiDataConversion.Value x2 | A_Converter_Digital_PowerBarWidth, A_Converter_PowerBarWidth, A_Converter_RegenBarWidth | 2280,2289,2521,2537 |
| `RegenBarVisible` | Binding |  | ProgressBar.Visibility x2 | A_FZBooleanToVisibilityConverter | 2280,2521 |
| `PowerFillAmount` | Binding |  | ProgressBar.Value x2 |  | 2289,2537 |
| `PowerBarVisible` | Binding |  | ProgressBar.Visibility x2 | A_FZBooleanToVisibilityConverter | 2289,2537 |
| `Vibration.OffsetAngle` | Binding |  | RotateTransform.Angle |  | 2592 |
| `Vibration.OffsetX` | Binding |  | TranslateTransform.X |  | 2593 |
| `Vibration.OffsetY` | Binding |  | TranslateTransform.Y |  | 2593 |
| `PART_UISceneContext.SpeedometerOption` | Scene context |  | setter Template, setter Converter | A_MappingConverter_SpeedometerOptionsToPreloadedTexturePaths, A_MappingConverter_SpeedometerOptionsToTemplate | 2602,2614 |
| `SpeedometerOption` | Binding |  | trigger x2, setter Template, setter Converter | A_MappingConverter_SpeedometerOptionsToPreloadedTexturePaths, A_MappingConverter_SpeedometerOptionsToTemplate | 2604,2605,2616,2617 |

- Other bindings (element names, self, templated parent, static sources): 24.
- DataTriggers (52): `UseDriveFor1 = True` x5, `UseDriveFor1 = False` x5, `(local:BindingProxy.B) [self] = True` x3, `IsABSOn=True & AreHeadlightsOn=True = multi` x2, `IsABSOn=True & AreHeadlightsOn=False = multi` x2, `IsTCROn=True & AreHeadlightsOn=True = multi` x2, `IsTCROn=True & AreHeadlightsOn=False = multi` x2, `IsLCOn=True & AreHeadlightsOn=True = multi` x2, `IsLCOn=True & AreHeadlightsOn=False = multi` x2, `IsSTMOn=True & AreHeadlightsOn=True = multi` x2, `IsSTMOn=True & AreHeadlightsOn=False = multi` x2, `IsUsingMPH = True` x2, `IsUsingMPH = False` x2, `AreHeadlightsOn=True & UseDriveFor1=False = multi` x2, `AreHeadlightsOn=True & UseDriveFor1=True = multi` x2, `AreHeadlightsOn=False & UseDriveFor1=False = multi` x2, `AreHeadlightsOn=False & UseDriveFor1=True = multi` x2, `Visibility={Static Visibility.Collapsed} & Visibility={Static Visibility.Collapsed} & Visibility={Static Visibility.Collapsed} & Visibility={Static Visibility.Collapsed} = multi` x2, `SpeedometerOption = {Null}` x2, `AreHeadlightsOn = True`, `AreHeadlightsOn = False`, `Gear={Static CompareResult.GreaterThan} & IsShiftLightOn=True & AreHeadlightsOn=False = multi`, `Gear={Static CompareResult.GreaterThan} & IsShiftLightOn=True & AreHeadlightsOn=True = multi`, `IsRedline = True`, `IsLit = True`, `IsRedline=True & IsLit=True = multi`
- Local resources (329): String 227, MappingConverter 31, Style 23, ControlTemplate 13, System:Double 12, Color 10, Thickness 5, Double 4, MultiConverter 3, Margin 1
- Shared resources referenced (5 distinct, defined outside the file): `A_FZBooleanToVisibilityConverter` x16, `A_FZBooleanToVisibilityConverter_Inverse` x6, `A_StringVisConverter` x5, `PART_UISceneContext` x2, `H_InvertConverter` x1
- Textures (227): `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_1.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_10.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_2.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_3.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_4.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_5.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_6.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_7.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_8.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_9.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_N.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_R.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_1.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_10.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_2.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_3.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_4.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_5.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_6.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_7.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_8.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_9.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_glow_1.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_glow_10.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_glow_2.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_glow_3.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_glow_4.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_glow_5.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_glow_6.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_glow_7.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_glow_8.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Analog_Gear_Redline_glow_9.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_ABS_Off.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_ABS_On.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_ABS_On_glow.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_LC_Off.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_LC_On.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_LC_On_glow.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_STM_Off.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_STM_On.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_STM_On_glow.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_TCR_Off.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_TCR_On.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Assist_Analogue_TCR_On_glow.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_0.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_1.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_10.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_11.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_12.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_13.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_14.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_15.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_16.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_17.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_18.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_19.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_2.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_20.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_21.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_22.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_23.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_24.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_25.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_26.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_27.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_28.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_29.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_3.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_30.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_4.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_5.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_6.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_7.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_8.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_RevNumbers_9.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Speed_Analogue_0.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Speed_Analogue_1.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Speed_Analogue_2.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Speed_Analogue_3.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Speed_Analogue_4.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Speed_Analogue_5.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Speed_Analogue_6.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Speed_Analogue_7.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Speed_Analogue_8.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Speed_Analogue_9.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Unit_KPH.png`, `Textures/Data_Bound/Speedo_Analogue/HUD_Dial_Unit_MPH.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_ABS_Off.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_ABS_On.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_ABS_On_glow.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_LC_Off.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_LC_On.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_LC_On_glow.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_STM_Off.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_STM_On.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_STM_On_glow.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_TCR_Off.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_TCR_On.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Assist_Digital_TCR_On_glow.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_1.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_10.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_2.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_3.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_4.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_5.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_6.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_7.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_8.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_9.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Drive.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_N.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_R.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_1.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_10.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_2.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_3.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_4.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_5.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_6.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_7.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_8.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_9.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_Drive.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_Reverse.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_1.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_10.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_2.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_3.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_4.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_5.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_6.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_7.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_8.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_9.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_Drive.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Redline_glow_Reverse.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Digital_Gear_Reverse.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Speed_Digital_0.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Speed_Digital_1.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Speed_Digital_2.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Speed_Digital_3.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Speed_Digital_4.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Speed_Digital_5.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Speed_Digital_6.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Speed_Digital_7.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Speed_Digital_8.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Speed_Digital_9.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Unit_Digital_KPH.png`, `Textures/Data_Bound/Speedo_Digital/HUD_Dial_Unit_Digital_MPH.png`, `Textures/Data_Bound/Speedo_Electric/GearGauge0.png`, `Textures/Data_Bound/Speedo_Electric/GearGauge1.png`, `Textures/Data_Bound/Speedo_Electric/GearGauge2.png`, `Textures/Data_Bound/Speedo_Electric/GearGauge3.png`, `Textures/Data_Bound/Speedo_Electric/GearGauge4.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed0.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed10.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed100.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed120.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed140.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed150.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed160.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed180.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed20.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed200.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed210.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed240.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed250.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed280.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed30.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed300.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed320.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed350.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed360.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed40.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed400.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed420.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed480.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed490.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed50.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed560.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed60.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed70.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed80.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Dial_Speed90.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Digital_Bar_0bar.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Digital_Bar_1bar.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Digital_Bar_2bar.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Digital_Bar_3bar.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Digital_Bar_max.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_1.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_1_Red.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_1_Red_Glow.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_2.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_2_Red.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_2_Red_Glow.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_3.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_3_Red.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_3_Red_Glow.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_4.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_4_Red.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_4_Red_Glow.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Arc.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Arc_Red.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Arc_Red_Glow.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Drive.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Drive_Red.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Drive_Red_Glow.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Reverse.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Small_1.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Small_2.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Small_3.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Small_4.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Small_Drive.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Gear_Small_Reverse.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_PWR.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_RGN.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Speed0.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Speed1.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Speed2.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Speed3.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Speed4.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Speed5.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Speed6.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Speed7.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Speed8.png`, `Textures/Data_Bound/Speedo_Electric/HUD_EV_Speed9.png`, `Textures/Data_Bound/Speedo_Electric/SpeedDial.png`
- Literal colours (4 distinct): `#AAFFFFFF` x4, `#66FFFFFF` x3, `#4DFFFFFF` x2, `#FF429BA5` x1
- Shipped modified in this workspace: VCCC-Speedo (loose), VCCC-Speedo-Minimal (loose), VCCC-Speedo-Neon (loose).

### HUDStagedAmbientEventControl

- File: `work/stock/UI/Controls/HUDStagedAmbientEventControl.xaml` (363 lines, 24002 bytes); `x:Class` `ForzaUI.HUDStagedAmbientEventControl`; root `<UserControl>`.
- Root attributes: none; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 250 `HorizontalAlignment="Center"`, `VerticalAlignment="Bottom"`.
- Layout root children: `<local:FZMaterial>` L270 Width=320 Height=104
- Hosts: `Scenes/Anthem/A_Hud.xaml:180` HUDData.Type=HUDStatusStagedAmbientEvent
- Named parts (12 outside resources, not counting visual states; 6 inside resources): `PART_LayoutRoot` (Grid L250), `VisualStateGroup` (VisualStateGroup L254), `LeftVerticalChevrons` (TickerItemsControl L282), `RightVerticalChevrons` (TickerItemsControl L286), `ProgressBarRoot` (Grid L290), `Glow` (FZMaterial L291), `Hatching` (FZMaterial L295), `ProgressBar` (ProgressBar L297), `StageText` (FZTextBlock L308), `FlashMaterial` (FZMaterial L316), `LevelText` (FZTextBlock L322), `PanelBoom` (FZMaterial L330)
- VisualStateGroup `VisualStateGroup` (L254): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `(local:TickerItemsControlItem.Reached)` **trigger only** | Binding | ?[] | trigger |  | 43 |
| `StageCount` | Binding |  | setter Max |  | 61 |
| `StageIndex` | Binding |  | setter Value |  | 62 |
| `UsesStages` | Binding |  | setter Visibility | A_FZBooleanToVisibilityConverter | 65 |
| `EventMode` (flagged statically hidden; not, see U1) | Binding |  | FZMaterial.Color x2, setter Color | A_MappingConverter_EventModeToColor | 90,241,291 |
| `StageText` | Binding |  | setter Text |  | 142 |
| `LevelText` | Binding |  | setter Text |  | 148 |
| `TitleText` | Binding |  | FZTextBlock.Text |  | 276 |
| `StageProgress` | Binding |  | ProgressBar.Value |  | 297 |

- Other bindings (element names, self, templated parent, static sources): 3.
- DataTriggers (1): `(local:TickerItemsControlItem.Reached) = True`
- Local resources (37): Style 10, OffsetKeyTime 6, UIStoryboard 5, Color 4, System:TimeSpan 3, KeyTime 3, MappingConverter 2, DataTemplate 1, LinearTransformConverter 1, FZMaterialPresetRoundtangle 1, System:String 1
- Shared resources referenced (10 distinct, defined outside the file): `H_Color_Primary_White` x2, `H_Color_Glass_Purple_20pc` x2, `A_FZBooleanToVisibilityConverter` x1, `A_SkewTransform_HUD_Italics_Angle` x1, `H_InvertConverter` x1, `H_Color_Primary_Yellow` x1, `A_Style_FZTextBlock_HorizonA` x1, `H_Style_FZMaterial_Event_Zone_Glow` x1, `H_Style_FZMaterial_Event_Hash_Background` x1, `A_SkewTransform_HUD_Italics` x1
- Textures (3): `Textures/Anthem/Icons/CRIcon/CR_85_FilledCircle.png`, `Textures/Data_Bound/HUD/Chevron.png`, `Textures/Data_Bound/HUD/Chevron_Inner_Stroke.png`
- Literal colours (1 distinct): `#FFFFFFFF` x1
- Statically hidden elements (literal Visibility/Opacity, not targeted by name in this file): `<FZMaterial>` `Glow` L291 Opacity=0 (0 descendants, 1 bindings); `<FZTextBlock>` `LevelText` L322 Opacity=0 (2 descendants, 0 bindings) (fact-check: not dormant, see U7 second table)

### HUDStuntPartyProgressControl

- File: `work/stock/UI/Controls/HUDStuntPartyProgressControl.xaml` (587 lines, 42713 bytes); `x:Class` `ForzaUI.HUDStuntPartyProgressControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `Margin="0,0,0,0"`, `VerticalAlignment="Bottom"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<StackPanel>` line 442 `HorizontalAlignment="Center"`.
- Layout root children: `<local:FZMaterial>` L483 Width=320 Height=104 x:Name=FlippingControl; `<local:EventFire>` L581 x:Name=EventFire; `<local:EventFire>` L582 x:Name=AnimBeginEventFire; `<local:AudioEvent>` L585 x:Name=MinorOffAudioEvent
- Hosts: `Scenes/Anthem/A_Hud.xaml:178` HUDData.Type=HUDStatusStuntPartyProgress
- Named parts (14 outside resources, not counting visual states; 5 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (StackPanel L442), `VisualStateGroup` (VisualStateGroup L446), `FlippingControl` (FZMaterial L483), `Title` (FZTextBlock L491), `Glow` (FZMaterial L503), `Hatching` (FZMaterial L507), `ProgressBar_Background` (ProgressBar L509), `ProgressBar_Foreground` (ProgressBar L516), `HardEdgeGlow` (FZMaterial L532), `SoftEdgeGlow` (FZMaterial L554), `EventFire` (EventFire L581), `AnimBeginEventFire` (EventFire L582), `MinorOffAudioEvent` (AudioEvent L585)
- VisualStateGroup `VisualStateGroup` (L446): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `ChallengeType` **trigger only** | Binding |  | trigger x3 | A_MappingConverter_ChallengeTypeToLengthUnitBoolean, A_MappingConverter_ChallengeTypeToPointsUnitBoolean, A_MappingConverter_ChallengeTypeToSpeedUnitBoolean | 101,104,107 |
| `TargetScore` | Binding |  | ProgressBar.Maximum x2 |  | 509,516 |
| `CurrentScore` | Binding |  | ProgressBar.BlendValue.Input x2 |  | 509,516 |
| `IsLocalPlayerContribution` | Binding |  | ProgressBar.BlendValue.InputChangedStoryboard x2 | A_Converter_BooleanToBackgroundBlendValueChangedStoryboard, A_Converter_BooleanToForegroundBlendValueChangedStoryboard | 509,516 |

- Other bindings (element names, self, templated parent, static sources): 10.
- DataTriggers (3): `ChallengeType = {StaticResource A_Boolean_True}` x3
- Local resources (65): OffsetKeyTime 16, System:TimeSpan 11, Style 6, MappingConverter 6, KeyTime 6, UIStoryboard 6, ExponentialEase 6, MultiConverter 4, Duration 2, System:Double 1, System:String 1
- Shared resources referenced (21 distinct, defined outside the file): `A_Boolean_True` x21, `A_StringToUpper` x4, `A_Boolean_False` x3, `A_Double_MinorNotification_Height` x3, `A_NumUnitConverter_ShowUnit_2dp_InsertMarkup` x2, `A_Color_ForzathonLive_Highlight` x2, `H_Color_Glass_Purple_20pc` x2, `A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll` x2, `H_Color_Primary_White` x1, `A_NumUnitConverter_NoUnit_0dp_InsertMarkup` x1, `A_NumUnitConverter_ShowUnit_0dp_InsertMarkup` x1, `A_Style_FZTextBlock_HorizonA` x1 (+9)
- Textures (1): `Textures/Data_Bound/HUD/StuntParty/Notification_StuntParty_Backing.png`
- Fonts: `Horizon_A` x1
- Literal colours (1 distinct): `#FFFFFFFF` x3
- Localised strings: `InGame.IDS_StuntParty_GroupProgress`
- Statically hidden elements (literal Visibility/Opacity, not targeted by name in this file): `<FZMaterial>` `Glow` L503 Opacity=0 (0 descendants, 0 bindings) (fact-check: not dormant, see U7 second table)

### HUDTestDriveTimeLeftControl

- File: `work/stock/UI/Controls/HUDTestDriveTimeLeftControl.xaml` (139 lines, 9015 bytes); `x:Class` `ForzaUI.HUDTestDriveTimeLeftControl`; root `<UserControl>`.
- Root attributes: `Margin="0,0,0,0"`, `VerticalAlignment="Top"`, `HorizontalAlignment="Center"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 49.
- Layout root children: `<Decorator>` L109 x:Name=TextBlock; `<local:EventFire>` L137 x:Name=EventFire
- Hosts: `Scenes/Anthem/A_Hud.xaml:139` VerticalAlignment=Top HorizontalAlignment=Left HUDData.Type=HUDStatusTestDriveTimeLeft
- Named parts (4 outside resources, not counting visual states; 0 inside resources): `PART_LayoutRoot` (Grid L49), `TextBlock` (Decorator L109), `SubText` (FZTextBlock L128), `EventFire` (EventFire L137)
- VisualStateGroup `(unnamed)` (L98): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `Text` | Binding |  | FZTextBlock.Text |  | 115 |
| `SubText` | Binding |  | FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 128 |

- Other bindings (element names, self, templated parent, static sources): 1.
- Local resources (10): Storyboard 4, Style 3, QuadraticEase 2, System:Double 1
- Shared resources referenced (11 distinct, defined outside the file): `H_Color_Primary_White` x1, `A_DropShadowEffect_DefaultHud` x1, `A_AutoScrollSettings_HUDText` x1, `A_Color_HUD_Text` x1, `H_Color_Primary_Green` x1, `H_Roundtangle_TopOnly_3px` x1, `H_Color_Primary_Black` x1, `H_Color_Glass_Purple_40pc` x1, `H_GlassRoundtangle_BottomOnly_3px` x1, `A_SkewTransform_HUD_Italics` x1, `A_StringVisConverter` x1
- Bindings inside XML comments: `TextScreenReader` (data, L25), `SubtextScreenReader` (data, L35)

### HUDWaitSpinnerControl

- File: `work/stock/UI/Controls/HUDWaitSpinnerControl.xaml` (81 lines, 4742 bytes); `x:Class` `ForzaUI.HUDWaitSpinnerControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 11 `Margin="0"`.
- Layout root children: `<Decorator>` L71 HorizontalAlignment=Right Margin=0,0,7,0; `<local:EventFire>` L79 x:Name=EventFire
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:65` HUDData.Type=HUDStatusWaitSpinner; `Scenes/Anthem/A_CarMeetsHud.xaml:288` HUDData.Type=HUDStatusWaitSpinner HorizontalAlignment=Right VerticalAlignment=Bottom; `Scenes/Anthem/A_CopterHud.xaml:56` HUDData.Type=HUDStatusWaitSpinner HorizontalAlignment=Right VerticalAlignment=Bottom; `Scenes/Anthem/A_Hud.xaml:111` HUDData.Type=HUDStatusWaitSpinner HorizontalAlignment=Right; `Scenes/Anthem/A_RouteBlueprintHud.xaml:101` HUDData.Type=HUDStatusWaitSpinner
- Named parts (5 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L11), `VisualStateGroup` (VisualStateGroup L13), `IdleIndicator` (ProgressBar L73), `EventFire` (EventFire L79)
- VisualStateGroup `VisualStateGroup` (L13): `PART_Hidden`, `PART_Shown`
- Other bindings (element names, self, templated parent, static sources): 1.
- Shared resources referenced (1 distinct, defined outside the file): `A_Style_ProgressBar_WaitSpinner` x1

### HUDWarningToastControl

- File: `work/stock/UI/Controls/HUDWarningToastControl.xaml` (162 lines, 9092 bytes); `x:Class` `ForzaUI.HUDWarningToastControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `Margin="0,23,0,0"`, `VerticalAlignment="Top"`, `HorizontalAlignment="Center"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 114.
- Layout root children: `<Grid>` L143 x:Name=DisplayPanel
- Hosts: `Scenes/Anthem/A_PropPlacementHud.xaml:744` HUDData.Type=HUDStatusWarningToast; `Scenes/Anthem/A_RouteBlueprintCheckpointEditor.xaml:113` HUDData.Type=HUDStatusWarningToast; `Scenes/Anthem/A_RouteBlueprintHud.xaml:108` HUDData.Type=HUDStatusWarningToast
- Named parts (4 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L114), `VisualStateGroup` (UIVisualStateGroup L116), `DisplayPanel` (Grid L143)
- UIVisualStateGroup `VisualStateGroup` (L116): `PART_Hidden`, `PART_Shown`

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `ToastType` | Binding | Categories[] | setter Color | A_MappingConverter_ToastType_To_HeaderColor | 30 |
| `HasListMarker` | Binding | Categories[]/Items[] | FZMaterial.Visibility | A_FZBooleanToVisibilityConverter | 63 |
| `Text` | Binding | Categories[]/Items[] | FZTextBlock.Text |  | 68 |
| `Items.Count` **trigger only** | Binding | Categories[] | trigger | A_CompareConverter | 79 |
| `Title` | Binding | Categories[] | FZTextBlock.Text |  | 93 |
| `Items` | Binding | Categories[] | ItemsControl.ItemsSource |  | 100 |
| `Categories` | Binding |  | ItemsControl.ItemsSource |  | 150 |

- Other bindings (element names, self, templated parent, static sources): 1.
- DataTriggers (1): `Items.Count = {x:Static local:CompareResult.LessThan}`
- Local resources (14): Style 6, CircleEase 2, MappingConverter 2, DataTemplate 2, ExponentialEase 1, Color 1
- Shared resources referenced (9 distinct, defined outside the file): `H_Color_Primary_White` x2, `H_Color_Secondary_Negative` x1, `A_FZMaterialPresetRoundtangle_FlatPanel_OuterTopOnly4px` x1, `H_GlassRoundtangle_Medium_4px_BottomOnly` x1, `H_Color_Glass_Purple_40pc` x1, `H_Color_Primary_Black` x1, `H_Color_Primary_Yellow` x1, `A_FZBooleanToVisibilityConverter` x1, `A_CompareConverter` x1

### HUDWrongWayControl

- File: `work/stock/UI/Controls/HUDWrongWayControl.xaml` (52 lines, 2707 bytes); `x:Class` `ForzaUI.HUDWrongWayControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 19.
- Layout root children: `<Grid>` L40 HorizontalAlignment=Center VerticalAlignment=Center
- Hosts: `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:71` HUDData.Type=HUDStatusWrongWay Margin=0,243,0,0 VerticalAlignment=Top; `Scenes/Anthem/A_Hud.xaml:120` HUDData.Type=HUDStatusWrongWay VerticalAlignment=Top Margin=0,260,0,0
- Named parts (3 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L19), `VisualStateGroup` (VisualStateGroup L22)
- VisualStateGroup `VisualStateGroup` (L22): `PART_Hidden`, `PART_Shown`
- Other bindings (element names, self, templated parent, static sources): 1.
- Local resources (1): Style 1
- Shared resources referenced (2 distinct, defined outside the file): `A_FZMaterialPreset_AlphaOnly` x1, `A_Color_HUDDropShadow` x1
- Textures (1): `Textures/Anthem/HUD/HUD_Wrong_Way_Icon.png`

### NetworkCountdownControl

- File: `work/stock/UI/Controls/NetworkCountdownControl.xaml` (14 lines, 788 bytes); `x:Class` `ForzaUI.NetworkCountdownControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`
- Instantiated 20 times in 20 files (top: `Resources/Anthem/Shared_Map.xaml` x1, `Scenes/Anthem/A_AmbientChallengeLeaderboard.xaml` x1, `Scenes/Anthem/A_BlueprintSettings.xaml` x1, `Scenes/Anthem/A_BucketListBlueprintCarousel.xaml` x1, `Scenes/Anthem/A_BucketListLeaderboard.xaml` x1, `Scenes/Anthem/A_CampaignBlueprintSelect.xaml` x1).
- Named parts (1 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1)

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `.` | Binding |  | FZTextBlock.Text |  | 12 |
| `TimeRemaining` | Control property |  | FZTextBlock.DataContext |  | 12 |

- Other bindings (element names, self, templated parent, static sources): 0.
- Shared resources referenced (3 distinct, defined outside the file): `A_Style_FZMaterial_ScreenTitle_Background` x1, `A_Style_FZTextBlock_Heading_Large` x1, `A_Color_ScreenTitle_Text` x1

### NotificationPopupControl

- File: `work/stock/UI/Controls/NotificationPopupControl.xaml` (852 lines, 60107 bytes); `x:Class` `ForzaUI.NotificationPopupControl`; root `<UserControl>`.
- Root attributes: none; DataContext `{Binding (HUDData.Data), RelativeSource={RelativeSource Self}}`
- `PART_LayoutRoot`: `<Grid>` line 653 `Style="{StaticResource A_Style_FrameworkElement_Notification}"`.
- Layout root children: `<local:ZPanel.Transform>` L654; `<local:FZMaterial>` L670; `<Grid>` L673; `<FZMaterial>` L772 x:Name=AutoDriveWarningContainer Margin=50,0; `<local:EventFire>` L794 x:Name=EventFire; `<local:AudioEvent>` L795 x:Name=ShowAudioEvent; `<local:FZMaterial>` L797 HorizontalAlignment=Stretch Height={StaticResource A_Double_MinorNotification_HeaderHeight}; `<Grid>` L802 Height={StaticResource A_Double_MinorNotification_HeaderHeight}
- Hosts: `Scenes/Anthem/A_NotificationLayer.xaml:833` HUDData.Type=HUDStatusNotificationPopup HorizontalAlignment=Center VerticalAlignment=Top Margin=0,43,0,0 Style={StaticResource A_Style_FrameworkElement_NotificationPopupControl}
- Named parts: none outside resources; 19 inside resources.

| Path | Kind | ctx | Uses | Converters | Lines |
|---|---|---|---|---|---|
| `IsStuntParty` **only in a resource this file never references; trigger only** | Binding | (res:A_Style_FZMaterial_Notifaction_Preset unused) | trigger |  | 35 |
| `IsEliminator` **only in a resource this file never references; trigger only** | Binding | (res:A_Style_FZMaterial_Notifaction_Preset unused) | trigger |  | 38 |
| `Show` **trigger only** | Binding |  | trigger x3 |  | 90,98,643 |
| `PART_UISceneContext.LangStr` | Scene context |  | setter LineAdjust | A_LangStrToNotificationTextLineAdjust | 121 |
| `IsStuntParty` **trigger only** | Binding |  | trigger x3 |  | 137,317,360 |
| `IsChallenge` **trigger only** | Binding |  | trigger x3 |  | 140,344,369 |
| `IsSeasonal` **trigger only** | Binding |  | trigger x3 |  | 143,268,363 |
| `Season` | Binding |  | setter Color x2, setter ImageSource | A_Converter_Season_To_Color, A_MappingConverter_Color_SeasonToTitleTextColor, A_MappingConverter_FZMaterial_Icon_SeasonEnumToNotificationIcon | 144,269,364 |
| `CanBeActivated` | Binding |  | trigger x3, Grid.Visibility | A_FZBooleanToVisibilityConverter | 191,209,226,733 |
| `PlayerHasAccepted` | Binding |  | trigger x3, Grid.Visibility, StackPanel.Visibility | A_FZBooleanToVisibilityConverter, A_FZBooleanToVisibilityConverter_Inverse | 192,210,227,734,759 |
| `IsInputBlocked` | Binding |  | trigger x2, StackPanel.Visibility, FZTextBlock.Visibility | A_FZBooleanToVisibilityConverter, A_FZBooleanToVisibilityConverter_Inverse | 193,211,735,752 |
| `InputBlockedText` | Binding |  | setter ScreenReader.Line, FZTextBlock.Text |  | 215,752 |
| `AcceptedText` | Binding |  | setter ScreenReader.Line, FZTextBlock.Text |  | 231,761 |
| `IsNetworkIssue` **trigger only** | Binding |  | trigger |  | 251 |
| `IsSyncIssue` **trigger only** | Binding |  | trigger |  | 255 |
| `IsSyncing` **trigger only** | Binding |  | trigger |  | 259 |
| `IsConvoy` **trigger only** | Binding |  | trigger x3 |  | 263,341,357 |
| `IsInfectedEvent` **trigger only** | Binding |  | trigger |  | 289 |
| `IsKingEvent` **trigger only** | Binding |  | trigger |  | 293 |
| `IsRaceEvent` **trigger only** | Binding |  | trigger |  | 297 |
| `IsHorizonChaseHelicopter` **trigger only** | Binding |  | trigger x2 |  | 301,372 |
| `IsBucketListEvent` **trigger only** | Binding |  | trigger |  | 305 |
| `IsDeepLink` **trigger only** | Binding |  | trigger |  | 309 |
| `IsDrivatar` **trigger only** | Binding |  | trigger |  | 313 |
| `IsEliminator` **trigger only** | Binding |  | trigger |  | 323 |
| `IsHorizonPlay` **trigger only** | Binding |  | trigger |  | 330 |
| `UserProfile` | Binding |  | trigger x2, setter ImageSource | A_GamerPicConverter, H_TrueIfNotNull | 331,383,386 |
| `IsEventInvitation` **trigger only** | Binding |  | trigger x2 |  | 347,366 |
| `ShowGamerpic` **trigger only** | Binding |  | trigger |  | 384 |
| `UserProfile.FormattedGamertag` | Binding |  | FZTextBlock.Text x3, FZTextBlock.AncestorPropertySetter.Value x3 |  | 479,499,517 |
| `XAMLCarRestrictions.CarPIMaxRestriction` | Binding |  | setter BindingProxy.A |  | 532 |
| `XAMLCarRestrictions.CarClassRestriction` | Binding |  | setter BindingProxy.B |  | 533 |
| `XAMLCarRestrictions.CarPIMinRestriction` | Binding |  | setter BindingProxy.C |  | 534 |
| `Title` | Binding |  | setter MultiStringFormatter.Format, FZTextBlock.Text | A_Converter_NotificationMarkupSubstitution | 572,805 |
| `TitleScreenReader` **screen reader only** | Binding |  | trigger, setter MultiStringFormatter.Format | A_Converter_NotificationMarkupSubstitution, A_StringVisConverter | 577,580 |
| `ShowCountdown` | Binding |  | setter Visibility | A_FZBooleanToVisibilityConverter | 632 |
| `Countdown` | Binding |  | trigger, ContentControl.Content | A_CompareConverter, A_NumUnitConverter_NoUnit_0dp | 634,814 |
| `TopText` | Binding |  | FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 682 |
| `BottomText` | Binding |  | FZTextBlock.Text, FZTextBlock.Visibility | A_StringVisConverter | 709 |
| `ActivateCommand` | Binding |  | ControllerButtonControl.Command |  | 740 |
| `InputDisplayOverride` | Binding |  | ControllerButtonControl.InputOverride |  | 740 |
| `ActivateDescription` | Binding |  | FZTextBlock.Text, FZTextBlock.MultiStringFormatter.Param1 |  | 746 |
| `UnsupportedAutoDriveMessage` | Binding |  | FZMaterial.Visibility, FZTextBlock.Text | A_StringVisConverter | 772,788 |
| `ShowSpinner` | Binding |  | ProgressBar.Visibility | A_FZBooleanToVisibilityConverter | 818 |

- Other bindings (element names, self, templated parent, static sources): 28.
- DataTriggers (46): `IsStuntParty = True` x4, `IsChallenge = True` x3, `IsSeasonal = True` x3, `IsConvoy = True` x3, `IsEliminator = True` x2, `Show = True` x2, `IsHorizonChaseHelicopter = True` x2, `IsEventInvitation = True` x2, `Opacity [element:PART_LayoutRoot] = {x:Static local:CompareResult.GreaterThan}`, `Show = {StaticResource A_Boolean_True}`, `CanBeActivated={StaticResource A_Boolean_True} & PlayerHasAccepted={StaticResource A_Boolean_False} & IsInputBlocked={StaticResource A_Boolean_False} & (local:BindingProxy.A)={StaticResource A_Boolean_True} & (local:MultiStringFormatter.Output)={x:Static Visibility.Visible} = multi`, `CanBeActivated={StaticResource A_Boolean_True} & PlayerHasAccepted={StaticResource A_Boolean_False} & IsInputBlocked={StaticResource A_Boolean_True} & (local:BindingProxy.A)={StaticResource A_Boolean_True} & (local:MultiStringFormatter.Output)={x:Static Visibility.Visible} = multi`, `CanBeActivated={StaticResource A_Boolean_True} & PlayerHasAccepted={StaticResource A_Boolean_True} & (local:BindingProxy.A)={StaticResource A_Boolean_True} & (local:MultiStringFormatter.Output)={x:Static Visibility.Visible} = multi`, `IsNetworkIssue = True`, `IsSyncIssue = True`, `IsSyncing = True`, `Visibility={Static Visibility.Visible} = multi`, `IsInfectedEvent = True`, `IsKingEvent = True`, `IsRaceEvent = True`, `IsBucketListEvent = True`, `IsDeepLink = True`, `IsDrivatar = True`, `IsHorizonPlay=True & UserProfile={x:Null} = multi`, `Visibility [element:GamerPicMaterial] = True`, `UserProfile=True & ShowGamerpic=True = multi`, `(local:BindingProxy.B) [self] = {StaticResource H_InvalidCarClassRestriction}`, `(local:BindingProxy.A) [element:LayoutRoot] = {StaticResource A_Boolean_True}`, `TitleScreenReader={x:Static Visibility.Visible} & (local:BindingProxy.A)={StaticResource A_Boolean_True} = multi`, `Countdown = 1`, `Visibility={Static Visibility.Visible} & ActualHeight={Static Visibility.Visible} = multi`, `Visibility={Static Visibility.Visible} & Visibility={Static Visibility.Visible} = multi`, `Visibility={Static Visibility.Collapsed} & Visibility={Static Visibility.Collapsed} = multi`
- Local resources (65): Style 36, System:Double 10, MappingConverter 6, Storyboard 4, FZMaterialPresetRoundtangle 2, KeyTime 2, ExponentialEase 2, Size 1, StringSubstitutionConverter 1, ControlTemplate 1
- Shared resources referenced (37 distinct, defined outside the file): `A_Boolean_True` x15, `A_StringVisConverter` x7, `A_Boolean_False` x5, `H_Color_Primary_White` x5, `A_FZBooleanToVisibilityConverter` x5, `H_Color_Primary_Yellow` x3, `A_Color_ForzathonLive_Highlight` x3, `A_String_0FormatString` x3, `A_Color_Notification_HighlightText` x3, `H_Color_Primary_Black` x2, `A_CompareConverter` x2, `H_AutoScrollSettings_Horizontal_Title` x2 (+25)
- Textures (19): `Textures/Anthem/Icons/NotificationPopup/Autumn.png`, `Textures/Anthem/Icons/NotificationPopup/Bucket_List_Invite.png`, `Textures/Anthem/Icons/NotificationPopup/Convoy.png`, `Textures/Anthem/Icons/NotificationPopup/Deep_Link.png`, `Textures/Anthem/Icons/NotificationPopup/Drivatar.png`, `Textures/Anthem/Icons/NotificationPopup/Forzathon_Live.png`, `Textures/Anthem/Icons/NotificationPopup/HorizonChase_Helicopter.png`, `Textures/Anthem/Icons/NotificationPopup/Horizon_Play.png`, `Textures/Anthem/Icons/NotificationPopup/Infected_Invite.png`, `Textures/Anthem/Icons/NotificationPopup/King_Invite.png`, `Textures/Anthem/Icons/NotificationPopup/Notification_Alert.png`, `Textures/Anthem/Icons/NotificationPopup/Party_Invite.png`, `Textures/Anthem/Icons/NotificationPopup/Race_Invite.png`, `Textures/Anthem/Icons/NotificationPopup/Spring.png`, `Textures/Anthem/Icons/NotificationPopup/Summer.png`, `Textures/Anthem/Icons/NotificationPopup/Sync.png`, `Textures/Anthem/Icons/NotificationPopup/Warning_Icon.png`, `Textures/Anthem/Icons/NotificationPopup/Winter.png`, `Textures/Data_Bound/Eliminator/Eliminator.png`
- Fonts: `Horizon_A_tf` x1
- Literal colours (3 distinct): `#FFAC33F2` x1, `#FF36BBCC` x1, `#B0B0B0` x1
- Localised strings: `InGame.IDS_Trademark`, `Main.IDS_ScreenReader_Format_NotificationPrompt_WithButton`
- Shipped modified in this workspace: VCCC-DarkMode (loose), VCCC-DarkMode-Dim (loose, retired), VCCC-DarkMode-Glass (loose, retired), VCCC-DarkMode-Glass-Light (loose, retired), VCCC-DarkMode-GlassArt (loose), VCCC-DarkMode-GlassArt-Chase (loose), VCCC-DarkMode-Mono (loose, retired), VCCC-DarkMode-Neon (loose, retired), VCCC-DarkMode-Silver (loose), VCCC-DarkMode-Tint (loose, retired), VCCC-DarkMode-Tint60 (loose, retired), VCCC-DarkMode-Tint75 (loose, retired), VCCC-DarkMode-Tint85 (loose, retired).

### PlayerListControl

- File: `work/stock/UI/Controls/PlayerListControl.xaml` (12 lines, 518 bytes); `x:Class` `ForzaUI.PlayerListControl`; root `<UserControl>`.
- Root attributes: none
- Hosts: `Scenes/Anthem/A_AdventurePlayerList.xaml:56` x:Name=PART_PlayerList DataContext={Binding EventViewModel.Participants} ShowTeams=True ShowPlayerIcon=True ShowCar=False ShowCarClass=False ShowStatus=True ShowDrivatar=True ForceSelection=True Style={StaticResource A_Style_PlayerListControl_Default}; `Scenes/Anthem/A_OnlinePlayerList.xaml:64` x:Name=PART_PlayerList DataContext={Binding Participants} ShowStatus=True StatusHeaderText={Binding EnumSelected, RelativeSource={RelativeSource AncestorType=Page}, Converter={StaticResource A_SelectedCategoryToStatusHeaderText}, FallbackValue={local:Loc Scoreboard.IDS_Status}} ForceSelection=True Style={StaticResource A_Style_PlayerListControl_Default}; `Scenes/Anthem/A_PostRaceEventResults.xaml:1785` x:Name=PART_PlayerList Style={StaticResource A_Style_PlayerListControl_Default} local:ZPanel.ZIndex=1 ShowFinishedStatus=True DataContext={Binding EventViewModel.Participants}; `Scenes/Anthem/A_PreRaceChampionshipStandings.xaml:105` x:Name=PART_PlayerList DataContext={Binding EventViewModel.Participants} ShowPosition=False ShowPoints=True ForceSelection=True Panel.ZIndex=2 Style={StaticResource A_Style_PlayerListControl_ChampionshipStandings}; `Scenes/Anthem/A_StartingGrid.xaml:362` x:Name=PART_PlayerList Style={StaticResource A_Style_PlayerListControl_StartingGrid} DataContext={Binding EventViewModel.Participants} Panel.ZIndex=2
- Other bindings (element names, self, templated parent, static sources): 0.

### TestControl

- File: `work/stock/UI/Controls/TestControl.xaml` (15 lines, 828 bytes); `x:Class` `ForzaUI.TestControl`; root `<UserControl>`.
- Root attributes: `x:Name="UserControl"`, `Width="169.5"`, `Height="155"`
- `PART_LayoutRoot`: `<Grid>` line 10 `Margin="0,0,-71,-80"`.
- Layout root children: `<TextBlock>` L11 Margin=0 VerticalAlignment=Center; `<TextBlock>` L12 VerticalAlignment=Bottom; `<TextBlock>` L13 VerticalAlignment=Top
- Hosts: none in stock XAML.
- Named parts (2 outside resources, not counting visual states; 0 inside resources): `UserControl` (UserControl L1), `PART_LayoutRoot` (Grid L10)
- Other bindings (element names, self, templated parent, static sources): 0.
- Literal colours (2 distinct): `#FF69DC2A` x3, `#FF6E5128` x1

## Cross-index: data path -> controls

All paths of kind Binding / HUDDataBinding / Tag / Page / Scene context / Control property, alphabetical. A path with a ctx is relative to that context (e.g. `Place` under `Items[]` is a property of each list item). "uses" = number of binding occurrences.

| Path | Kind | Controls (ctx, uses) |
|---|---|---|
| `(local:TickerItemsControlItem.Reached)` | Binding | HUDStagedAmbientEventControl [?[]] x1 |
| `.` | Binding | HUDAnnaControl [Header] x1; HUDEliminatorUpgradeChoiceControl [DownChoice.ActivateChoiceCommand \| LeftChoice.ActivateChoiceCommand \| RightChoice.ActivateChoiceCommand] x1; NetworkCountdownControl x1 |
| `ABSAngle` | Binding | HUDSpeedometerControl x2 |
| `AcceptedText` | Binding | NotificationPopupControl x2 |
| `ActivateChoiceCommand` | Binding | HUDEliminatorUpgradeChoiceControl [DownChoice \| LeftChoice \| RightChoice] x1 |
| `ActivateCommand` | Binding | HUDActivationControl x1; HUDCreationInfoControl x1; HUDInstructionControl [(res:A_MappingConverter_Instruction unused)] x1; HUDMajorNotificationControl x1; HUDMinorNotificationControl x1; HUDPressButtonControl x2; HUDRewardRevealsControl [(ancestor DataContext)] x1; HUDRivalsEverywhereControl x2; NotificationPopupControl x1 |
| `ActivateCommand` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `ActivateCommand.Enabled` | Binding | HUDActivationControl x3; HUDRewardRevealsControl [(ancestor DataContext)] x2 |
| `ActivateDescription` | Binding | NotificationPopupControl x2 |
| `Active` | Binding | HUD321Control x1 |
| `ActiveCollection` | Binding | HUDInfoFeedControl x1 |
| `ActiveTrack` | Page | HUDSkillControl x5; HUDSkillTokenControl x1 |
| `ActivityTitle` | HUDDataBinding | HUDRivalsEverywhereControl x2 |
| `Amount` | Binding | HUDRewardRevealsControl [Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[]] x7 |
| `Angle` | Binding | HUDHideSeekCompassControl x1 |
| `AnnaItemActivationCommand` | Binding | HUDAnnaControl [OptionsList[]] x1 |
| `AnnaRootCommand` | Binding | HUDAnnaControl x1 |
| `AnnaRootCommand.Enabled` | Binding | HUDAnnaControl x2 |
| `AreHeadlightsOn` | Binding | HUDSpeedometerControl x28 |
| `ArtistName` | Binding | HUDRadioControl x3 |
| `AugmentedRealityData` | Binding | HUDActivationControl x2 |
| `AugmentedRealityData.ObjectType` | Binding | HUDActivationControl x2 |
| `BarGlowOpacity` | HUDDataBinding | HUDSkillTokenControl x1 |
| `BlindFront` | Binding | HUDProximityBlindspotControl [BlindspotItems[]] x1 |
| `BlindLeft` | Binding | HUDProximityBlindspotControl [BlindspotItems[]] x1 |
| `BlindRear` | Binding | HUDProximityBlindspotControl [BlindspotItems[]] x1 |
| `BlindRight` | Binding | HUDProximityBlindspotControl [BlindspotItems[]] x1 |
| `BlindspotItems` | HUDDataBinding | HUDProximityBlindspotControl x1 |
| `BottomText` | Binding | HUDAnnouncementControl x2; NotificationPopupControl x2 |
| `BucketExpired` | Binding | HUDMiniLeaderboardControl [Items[]] x2 |
| `CameraGroupIndex` | Control property | DVRControls x2 |
| `CameraGroupOptions` | Control property | DVRControls x1 |
| `CameraGroupOptions.Count` | Control property | DVRControls x1 |
| `CanBeActivated` | Binding | NotificationPopupControl x4 |
| `CancelAutoDriveInputState` | Binding | HUDAnnaControl x4 |
| `CanExportPhoto` | Control property | DVRControls x1 |
| `CanShowDestination` | Control property | HUDAnnaControl x10 |
| `CanStartAnimation` | Binding | HUDConvertibleControl x2 |
| `CanUseLockIcon` | Binding | HUDActivationControl x1 |
| `CarClass` | Binding | HUDAnnaControl [Header] x1 |
| `CarDisplayName` | Binding | HUDEliminatorUpgradeChoiceControl [LeftChoice.CarInfo \| RightChoice.CarInfo] x1; HUDRaceVersusControl [LeftPlayer/CarInfo \| RightPlayer/CarInfo] x1 |
| `CarGrade` | Binding | HUDEliminatorUpgradeChoiceControl [LeftChoice.CarInfo \| RightChoice.CarInfo] x4; HUDRaceVersusControl [LeftPlayer/CarInfo \| RightPlayer/CarInfo] x2 |
| `CarInfo` | Binding | HUDEliminatorUpgradeChoiceControl [LeftChoice \| RightChoice] x1; HUDRaceVersusControl [LeftPlayer \| RightPlayer] x1 |
| `CarInfo.CarGrade` | Binding | HUDEliminatorUpgradeChoiceControl [LeftChoice \| RightChoice] x1 |
| `CarOpacity` | Binding | HUDProximityRadarControl [RadarItems[]] x1 |
| `CarPI` | Binding | HUDAnnaControl [Header] x1 |
| `CarShortName` | Binding | HUDAnnaControl [Header] x1 |
| `Categories` | Binding | HUDWarningToastControl x1 |
| `ChallengeObjective` | Binding | HUDChallengeControl x2 |
| `ChallengeText` | Binding | HUDChallengeControl [StandaloneChallenges[]] x2 |
| `ChallengeTitle` | Binding | HUDChallengeControl x2 |
| `ChallengeType` | Binding | HUDChallengeControl [(ancestor DataContext)] x3; HUDChallengeControl x9; HUDStuntPartyProgressControl x3 |
| `ChatCooldown` | Binding | HUDAnnaControl x3 |
| `Command` | Binding | HUDAnnaControl [OptionsList[]] x3 |
| `CommandsSource` | Binding | HUDAnnaControl x5 |
| `CompassBlockedRemainingTime` | Binding | HUDHideSeekCompassControl x1 |
| `CompassRatio` | Binding | HUDHideSeekCompassControl x1 |
| `CompassState` | Binding | HUDHideSeekCompassControl x5 |
| `CompletionPercent` | Binding | HUDSkillSongControl x1 |
| `ConvertibleState` | Binding | HUDConvertibleControl x4 |
| `ConvertibleTriggerCommand` | Binding | HUDConvertibleControl x1 |
| `Countdown` | Binding | HUDMajorNotificationControl x1; NotificationPopupControl x2 |
| `CountdownActive` | Binding | HUDHideSeekProgressControl x2 |
| `CountdownRemainingTimeString` | Binding | HUDHideSeekProgressControl x1 |
| `CountdownValue` | Binding | HUD321Control x3 |
| `Credits` | Binding | HUDRewardRevealsControl x1 |
| `Current.FormattedValue` | Binding | HUDChallengeControl x1 |
| `Current.Label` | Binding | HUDChallengeControl x1 |
| `CurrentLap` | Binding | HUDRaceProgressControl x1 |
| `CurrentMedal` | HUDDataBinding | HUDRivalsEverywhereControl x10 |
| `CurrentMedalIsAtMaximum` | HUDDataBinding | HUDRivalsEverywhereControl x2 |
| `CurrentProgression.BarTicker.TickerValue` | Binding | HUDRewardRevealsControl [DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x1 |
| `CurrentProgression.BlockedText` | Binding | HUDRewardRevealsControl [DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x2 |
| `CurrentProgression.FromAmount` | Binding | HUDRewardRevealsControl [HorizonOpenXP] x2 |
| `CurrentProgression.FromUserProfile` | Binding | HUDRewardRevealsControl [XP] x1 |
| `CurrentProgression.Id` | Binding | HUDRewardRevealsControl [DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x2; HUDRewardRevealsControl [Discoveries \| DiscoveryCampaign \| FestivalCampaign] x1; HUDRewardRevealsControl [Discoveries \| DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x1 |
| `CurrentProgression.LevelUpType` | Binding | HUDRewardRevealsControl [DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x1 |
| `CurrentProgression.MaxAmount` | Binding | HUDRewardRevealsControl [DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x1 |
| `CurrentProgression.MinAmount` | Binding | HUDRewardRevealsControl [DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x1 |
| `CurrentProgression.ToUserProfile` | Binding | HUDRewardRevealsControl [XP] x1 |
| `CurrentReward.Granted` | Binding | HUDRewardRevealsControl [DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x2 |
| `CurrentReward.Reward.RewardType` | Binding | HUDRewardRevealsControl [DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x4 |
| `CurrentScore` | Binding | HUDStuntPartyProgressControl x2 |
| `CurrentSeason` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `CustomItems` | Binding | HUDRaceProgressControl x1 |
| `CustomNotificationData.FlagId` | Binding | HUDMinorNotificationControl x1 |
| `CustomNotificationData.ForzathonSeasonString` | Binding | HUDMinorNotificationControl x1 |
| `CustomNotificationData.IsFirstTeam` | Binding | HUDMinorNotificationControl x2 |
| `CustomNotificationData.IsTeam` | Binding | HUDMinorNotificationControl x2 |
| `CustomNotificationData.Season` | Binding | HUDMinorNotificationControl x1 |
| `CustomNotificationData.TeamId` | Binding | HUDMinorNotificationControl x1 |
| `CustomNotificationData.UIReference` | Binding | HUDMinorNotificationControl x2 |
| `Damage.Label` | Binding | HUDChallengeControl x1 |
| `Damage.Value` | Binding | HUDChallengeControl x1 |
| `DestinationDistance` | Binding | HUDAnnaControl x11 |
| `Discoveries` | Binding | HUDRewardRevealsControl x1 |
| `DiscoveryCampaign` | Binding | HUDRewardRevealsControl x1 |
| `DisplayMode` | Binding | HUDMiniLeaderboardControl x3 |
| `DownChoice` | Binding | HUDEliminatorUpgradeChoiceControl x2 |
| `DownChoice.ActivateChoiceCommand` | Binding | HUDEliminatorUpgradeChoiceControl x1 |
| `DriftAttackClippingZoneMultiplier` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `Earned` | Binding | HUDCurrencyAwardControl x1 |
| `ElementToTrack` | Control property | HUDAnnaControl x2 |
| `EliminatorCarInfo` | Binding | HUDEliminatorCarGradeControl x1 |
| `EliminatorPhase` | Binding | HUDEliminatorProgressControl x3 |
| `Enabled` | Binding | HUDEliminatorProgressControl [Items[]] x1 |
| `EnteredRegionName` | Binding | HUDAnnaControl x1 |
| `ErrorMessage` | Binding | HUDRadioControl x2 |
| `ErrorTitle` | Binding | HUDRadioControl x2 |
| `EventMode` | Binding | HUDStagedAmbientEventControl x3 |
| `FailedText` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `FestivalCampaign` | Binding | HUDRewardRevealsControl x1 |
| `FinalScore` | HUDDataBinding | HUDSkillControl x1 |
| `FormattedValue` | Binding | HUDChallengeControl [MiniMissionTimeRemaining \| TimeRemaining] x1 |
| `GaugeLargeDashAmount` | Binding | HUDSpeedometerControl x2 |
| `GaugeRedlineAmount` | Binding | HUDSpeedometerControl x2 |
| `GaugeSmallDashAmount` | Binding | HUDSpeedometerControl x2 |
| `Gear` | Binding | HUDSpeedometerControl x18 |
| `GearGaugeState` | Binding | HUDSpeedometerControl x5 |
| `GearNext` | Binding | HUDSpeedometerControl x4 |
| `GearPrevious` | Binding | HUDSpeedometerControl x2 |
| `GlobalPositionScoreText` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `HasChangedStation` | Binding | HUDRadioControl x1 |
| `HasLatencyIcon` | Binding | HUDNetworkStatusControl x2 |
| `HasListMarker` | Binding | HUDWarningToastControl [Categories[]/Items[]] x1 |
| `HasNetworkWarning` | Binding | HUDMiniLeaderboardControl [(root) \| Items[]] x1; HUDMiniLeaderboardControl [Items[]] x3 |
| `HasPage` | Binding | HUDAnnaControl x14 |
| `HasSeasonalObjective` | HUDDataBinding | HUDRivalsEverywhereControl x5 |
| `Header` | Binding | HUDAnnaControl x1 |
| `HeaderText` | Binding | HUDActivationControl x3 |
| `HiderDetection` | Binding | HUDHideSeekCompassControl x1 |
| `HiderDetectionAnimationState` | Binding | HUDHideSeekCompassControl x1 |
| `HiderProgressToGoal` | Binding | HUDHideSeekCompassControl x1 |
| `HideScores` | HUDDataBinding | HUDSkillControl x3 |
| `HighlightValue` | Binding | HUDRaceProgressControl [CustomItems[] \| Items[]] x1 |
| `HistoryList` | Binding | HUDAnnaControl x1 |
| `HorizonOpenXP` | Binding | HUDRewardRevealsControl x1 |
| `IconPath` | Binding | HUDRewardRevealsControl [Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[]] x2 |
| `InEvent` | Binding | HUDMiniLeaderboardControl [(root) \| Items[]] x1; HUDMiniLeaderboardControl [Items[]] x3 |
| `Input` | Binding | HUDPressButtonControl x3 |
| `InputBlockedText` | Binding | NotificationPopupControl x2 |
| `InputDisplayOverride` | Binding | NotificationPopupControl x1 |
| `InstructionText` | Binding | HUDActivationControl x2; HUDDriveToEventControl x1 |
| `IsABSAvailable` | Binding | HUDSpeedometerControl x2 |
| `IsABSOn` | Binding | HUDSpeedometerControl x4 |
| `IsActivatable` | Binding | HUDMajorNotificationControl x4; HUDMinorNotificationControl x3 |
| `IsActive` | Binding | HUDAnnaControl [HistoryList[]] x1 |
| `IsAnnaAvailable` | Binding | HUDAnnaControl x1 |
| `IsAnnaVisible` | Binding | HUDAnnaControl x8 |
| `IsAutoDrive` | Binding | HUDAnnaControl x13 |
| `IsBucketListEvent` | Binding | NotificationPopupControl x1 |
| `IsChallenge` | Binding | NotificationPopupControl x3 |
| `IsComplete` | Binding | HUDRewardRevealsControl [Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[]] x3 |
| `IsConnecting` | Binding | HUDMiniLeaderboardControl [(root) \| Items[]] x1; HUDMiniLeaderboardControl [Items[]] x4 |
| `IsControllerActiveInput` | Page | HUDAnnaControl x1; HUDPressButtonControl x2 |
| `IsConvertibleVisible` | Binding | HUDConvertibleControl x1 |
| `IsConvoy` | Binding | NotificationPopupControl x3 |
| `IsCountdown` | Binding | HUDMajorNotificationControl x1 |
| `IsDeepLink` | Binding | NotificationPopupControl x1 |
| `IsDirty` | Binding | HUDRaceProgressControl [CustomItems[] \| Items[]] x1 |
| `IsDrifting` | HUDDataBinding | HUDRivalsEverywhereControl x2 |
| `IsDrivatar` | Binding | NotificationPopupControl x1 |
| `IsDynamicOption` | Binding | HUDAnnaControl [Header \| OptionsList[]] x2; HUDAnnaControl [OptionsList[]] x1 |
| `IsEliminator` | Binding | NotificationPopupControl [(res:A_Style_FZMaterial_Notifaction_Preset unused)] x1; NotificationPopupControl x1 |
| `IsEnteredNewRegion` | Binding | HUDAnnaControl x1 |
| `IsEventInvitation` | Binding | NotificationPopupControl x2 |
| `IsFlagColour0` | Binding | HUDMiniLeaderboardControl [Items[]] x2 |
| `IsFlagColour1` | Binding | HUDMiniLeaderboardControl [Items[]] x2 |
| `IsFlagColour2` | Binding | HUDMiniLeaderboardControl [Items[]] x2 |
| `IsFlagColour3` | Binding | HUDMiniLeaderboardControl [Items[]] x2 |
| `IsFlagColour4` | Binding | HUDMiniLeaderboardControl [Items[]] x2 |
| `IsGoodSplit` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `IsHorizonChaseHelicopter` | Binding | NotificationPopupControl x2 |
| `IsHorizonPlay` | Binding | NotificationPopupControl x1 |
| `IsInDriftAttackClippingZone` | HUDDataBinding | HUDRivalsEverywhereControl x4 |
| `IsInfected` | Binding | HUDMiniLeaderboardControl [TeamScores] x6 |
| `IsInfectedEvent` | Binding | NotificationPopupControl x1 |
| `IsInitialized` | Page | HUDRadioControl x1; HUDSkillSongControl x1 |
| `IsInPartyWithLocalPlayer` | Binding | HUDMiniLeaderboardControl [(root) \| Items[]] x1; HUDMiniLeaderboardControl [Items[]] x1 |
| `IsInputBlocked` | Binding | NotificationPopupControl x4 |
| `IsIt` | Binding | HUDMiniLeaderboardControl [Items[]] x9 |
| `IsKingEvent` | Binding | NotificationPopupControl x1 |
| `IsLCAvailable` | Binding | HUDSpeedometerControl x2 |
| `IsLCOn` | Binding | HUDSpeedometerControl x4 |
| `IsLeader` | Binding | HUDMiniLeaderboardControl [Items[]] x2 |
| `IsLit` | Binding | HUDSpeedometerControl [RPMGaugeNumbers[i]] x2 |
| `IsLoading` | Binding | HUDRadioControl x3 |
| `IsLocalPlayer` | Binding | HUDMiniLeaderboardControl [Items[]] x17 |
| `IsLocalPlayerContribution` | Binding | HUDStuntPartyProgressControl x2 |
| `IsLocalPlayerHider` | Binding | HUDHideSeekCompassControl x5; HUDHideSeekProgressControl x3 |
| `IsLocked` | Binding | HUDAnnaControl [OptionsList[]] x4 |
| `IsMapVisible` | Binding | HUDAnnaControl x8; HUDAnnaControl [(ancestor DataContext)] x2 |
| `IsMapVisible` | HUDDataBinding | HUDAnnaControl x1 |
| `IsMoving` | Binding | HUDAnnaControl [HistoryList[]] x1 |
| `IsNetworkIssue` | Binding | NotificationPopupControl x1 |
| `IsNewDQCNotificationVisible` | Binding | HUDAnnaControl x2 |
| `IsPaused` | Control property | DVRControls x1 |
| `IsPB` | HUDDataBinding | HUDSkillControl x1 |
| `IsQuickChatAvailable` | Binding | HUDAnnaControl x1 |
| `IsQuickChatVisible` | Binding | HUDAnnaControl x9 |
| `IsRaceEvent` | Binding | NotificationPopupControl x1 |
| `IsRedline` | Binding | HUDSpeedometerControl [RPMGaugeNumbers[i]] x2 |
| `IsRevealed` | Binding | HUDRewardRevealsControl [Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[]] x2 |
| `IsSeasonal` | Binding | NotificationPopupControl x3 |
| `IsSelected` | Binding | HUDAnnaControl [Header \| OptionsList[]] x4; HUDAnnaControl [OptionsList[]] x4 |
| `IsShiftLightOn` | Binding | HUDSpeedometerControl x11 |
| `IsSkillSong` | Binding | HUDRadioControl x1 |
| `IsSkillSong` | HUDDataBinding | HUDSkillControl x5 |
| `IsStillInGame` | Binding | HUDMiniLeaderboardControl [Items[]] x12 |
| `IsSTMAvailable` | Binding | HUDSpeedometerControl x2 |
| `IsSTMOn` | Binding | HUDSpeedometerControl x4 |
| `IsStuntParty` | Binding | HUDChallengeControl [(ancestor DataContext)] x2; HUDChallengeControl x2; NotificationPopupControl [(res:A_Style_FZMaterial_Notifaction_Preset unused)] x1; NotificationPopupControl x3 |
| `IsStuntPartyChallenge` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `IsSurvivorTeam` | Binding | HUDMiniLeaderboardControl [Items[]] x3 |
| `IsSyncing` | Binding | NotificationPopupControl x1 |
| `IsSyncIssue` | Binding | NotificationPopupControl x1 |
| `IsSystemMessage` | Binding | HUDAnnaControl [HistoryList[]] x3 |
| `IsTargetZoneLocked` | Binding | HUDHideSeekCompassControl x4; HUDHideSeekProgressControl x1 |
| `IsTCRAvailable` | Binding | HUDSpeedometerControl x2 |
| `IsTCROn` | Binding | HUDSpeedometerControl x4 |
| `IsTeamRace` | Binding | HUDMiniLeaderboardControl x2 |
| `IsUsingMPH` | Binding | HUDSpeedometerControl x4 |
| `IsVisible` | Binding | HUDMiniLeaderboardControl x6; HUDMiniLeaderboardControl [Items[]] x15; HUDRaceProgressControl [CustomItems[] \| Items[]] x1; HUDSpeedometerControl [RPMGaugeNumbers[i]] x1 |
| `Items` | Binding | HUDEliminatorProgressControl x1; HUDMiniLeaderboardControl x1; HUDRaceProgressControl x1; HUDWarningToastControl [Categories[]] x1 |
| `Items.Count` | Binding | HUDMiniLeaderboardControl x1; HUDWarningToastControl [Categories[]] x1 |
| `Label` | Binding | HUDChallengeControl [MiniMissionTimeRemaining \| TimeRemaining] x2; HUDEliminatorProgressControl [Items[]] x1; HUDRaceProgressControl [CustomItems[] \| Items[]] x1 |
| `LCAngle` | Binding | HUDSpeedometerControl x2 |
| `LeftChoice` | Binding | HUDEliminatorUpgradeChoiceControl x7 |
| `LeftChoice.ActivateChoiceCommand` | Binding | HUDEliminatorUpgradeChoiceControl x1 |
| `LeftChoice.CarInfo` | Binding | HUDEliminatorUpgradeChoiceControl x1 |
| `LeftPlayer` | Binding | HUDRaceVersusControl x1 |
| `LeftText` | Binding | HUDPressButtonControl x4 |
| `LevelText` | Binding | HUDStagedAmbientEventControl x1 |
| `LocationX` | Binding | HUDProximityBlindspotControl [BlindspotItems[]] x1; HUDProximityRadarControl [RadarItems[]] x1 |
| `LocationY` | Binding | HUDProximityBlindspotControl [BlindspotItems[]] x1; HUDProximityRadarControl [RadarItems[]] x1 |
| `Maintext` | Binding | HUDInstructionControl x1; HUDMajorNotificationControl x2; HUDMinorNotificationControl x3 |
| `MainTitle` | Binding | HUDAnnouncementControl x2 |
| `MapViewContextDataSource` | Binding | HUDAnnaControl x2 |
| `MaskImageSource` | Binding | HUDAnnaControl [Header \| OptionsList[]] x1 |
| `MaxHistoryItemCount` | Binding | HUDAnnaControl x1 |
| `MedalAwardMainString` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `MedalAwardSubString` | HUDDataBinding | HUDRivalsEverywhereControl x2 |
| `MemberDisplayCount` | Binding | HUDMiniLeaderboardControl x5 |
| `Message` | Binding | HUDAnnaControl [HistoryList[]] x2; HUDInfoFeedControl x2 |
| `MiniMissionTimeRemaining` | Binding | HUDChallengeControl x1 |
| `MultiplierString` | HUDDataBinding | HUDSkillControl x1 |
| `NameLine1Text` | Binding | HUDActivationControl x6 |
| `NameLine2Text` | Binding | HUDActivationControl x6 |
| `NeedleAngle` | Binding | HUDSpeedometerControl x2 |
| `NeedleBlur` | Binding | HUDSpeedometerControl x2 |
| `NewDQC` | Binding | HUDAnnaControl [Header \| OptionsList[]] x1 |
| `NewMedal` | HUDDataBinding | HUDRivalsEverywhereControl x5 |
| `NewMedalIsAtMaximum` | HUDDataBinding | HUDRivalsEverywhereControl x3 |
| `NoiseOffsetAngle` | HUDDataBinding | HUDSkillControl x1 |
| `NoiseOffsetX` | HUDDataBinding | HUDSkillControl x1 |
| `NoiseOffsetY` | HUDDataBinding | HUDSkillControl x1 |
| `NotificationType` | Binding | HUDMinorNotificationControl x10 |
| `Number` | Binding | HUDSpeedometerControl [SpeedoDialNumbers[i]] x1 |
| `NumLaps` | Binding | HUDRaceProgressControl x1 |
| `OptionalInput` | Binding | HUDMajorNotificationControl x1 |
| `OptionsList` | Binding | HUDAnnaControl x1 |
| `OptionsList.Count` | Binding | HUDAnnaControl [(ancestor DataContext)] x1; HUDAnnaControl x4 |
| `OutlineImageSource` | Binding | HUDAnnaControl [OptionsList[]] x1 |
| `PART_UIPlayerData.UserProfile.XP` | Scene context | HUDRewardRevealsControl x2 |
| `PART_UISceneContext.LangStr` | Scene context | HUD321Control x1; HUDActivationControl x2; HUDMajorNotificationControl x1; HUDRivalsEverywhereControl x3; NotificationPopupControl x1 |
| `PART_UISceneContext.SpeedometerOption` | Scene context | HUDSpeedometerControl x2 |
| `ParticipantCount` | Binding | HUDMiniLeaderboardControl x2 |
| `Place` | Binding | HUDMiniLeaderboardControl [Items[]] x8 |
| `PlayerBucketExpiryRatio` | Binding | HUDMiniLeaderboardControl x2 |
| `PlayerBucketExpiryTimeRemaining` | Binding | HUDMiniLeaderboardControl x2 |
| `PlayerComparison.ScoreText` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `PlayerComparison.UserProfile.FormattedGamertag` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `PlayerHasAccepted` | Binding | NotificationPopupControl x5 |
| `PlayerPosition` | Binding | HUDMiniLeaderboardControl x1 |
| `PopulatedTeamCount` | Binding | HUDMiniLeaderboardControl x1 |
| `PowerBarVisible` | Binding | HUDSpeedometerControl x2 |
| `PowerFillAmount` | Binding | HUDSpeedometerControl x2 |
| `Progress` | Binding | HUDEliminatorProgressControl x1; HUDRaceProgressControl x2 |
| `ProximityCarType` | Binding | HUDProximityRadarControl [RadarItems[]] x1 |
| `QuickChatCommand` | Binding | HUDAnnaControl x1 |
| `QuickChatCommand.Enabled` | Binding | HUDAnnaControl x2 |
| `RaceModeTemplateName` | Binding | HUDMiniLeaderboardControl [(ancestor DataContext)] x2 |
| `RaceProgressType` | Binding | HUDRaceProgressControl x6 |
| `RaceSplitGateState` | Binding | HUDRaceProgressControl [CustomItems[] \| Items[]] x1 |
| `RadarBackgroundOpacity` | Binding | HUDProximityBlindspotControl [BlindspotItems[]] x1 |
| `RadarCarRotation` | Binding | HUDProximityRadarControl [RadarItems[]] x1 |
| `RadarItems` | Binding | HUDProximityRadarControl x1 |
| `ReasonString` | Binding | HUDCurrencyAwardControl x1 |
| `RecentBestScoreText` | HUDDataBinding | HUDRivalsEverywhereControl x3 |
| `RechargingRatio` | Binding | HUDHideSeekProgressControl x1 |
| `RegenBarVisible` | Binding | HUDSpeedometerControl x2 |
| `RegenFillAmount` | Binding | HUDSpeedometerControl x2 |
| `RegenPowerRatio` | Binding | HUDSpeedometerControl x4 |
| `RelativeXOffset` | Binding | HUDAnnaControl [HistoryList[]] x1 |
| `RelativeYOffset` | Binding | HUDAnnaControl [HistoryList[]] x1 |
| `RemainingTime` | Binding | HUDHideSeekProgressControl x1; HUDSkillSongControl x1 |
| `RemainingTimeRatio` | Binding | HUDEliminatorUpgradeChoiceControl x2 |
| `ReplayMode` | Control property | DVRControls x2 |
| `RequiredSlots` | Binding | HUDRewardRevealsControl [Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[]] x3 |
| `Reward.RewardType` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `RichPresenceIcon` | Binding | HUDMiniLeaderboardControl [(root) \| Items[]] x1; HUDMiniLeaderboardControl [Items[]] x2 |
| `RichPresenceIconOverride` | Binding | HUDMiniLeaderboardControl [(root) \| Items[]] x1; HUDMiniLeaderboardControl [Items[]] x3 |
| `RightChoice` | Binding | HUDEliminatorUpgradeChoiceControl x7 |
| `RightChoice.ActivateChoiceCommand` | Binding | HUDEliminatorUpgradeChoiceControl x1 |
| `RightChoice.CarInfo` | Binding | HUDEliminatorUpgradeChoiceControl x1 |
| `RightPlayer` | Binding | HUDRaceVersusControl x1 |
| `RightText` | Binding | HUDPressButtonControl x3 |
| `RivalComparison.ScoreText` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `RivalComparison.UserProfile.FormattedGamertag` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `RivalEventType` | HUDDataBinding | HUDRivalsEverywhereControl x11 |
| `RPMGaugeNumbers[i]` | Binding | HUDSpeedometerControl x31 |
| `ScaleX` | HUDDataBinding | HUDSkillControl x1 |
| `ScaleY` | HUDDataBinding | HUDSkillControl x1 |
| `SceneEnum` | Page | HUDChallengeControl x2 |
| `Score` | Binding | HUDMiniLeaderboardControl [Items[]] x8 |
| `Score` | HUDDataBinding | HUDSkillControl x1 |
| `ScoreText` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `ScreenReaderName` | Binding | HUDAnnaControl [OptionsList[]] x2 |
| `Season` | Binding | NotificationPopupControl x3 |
| `SecondaryProgressCurrent` | Binding | HUDChallengeControl x1 |
| `SecondaryProgressTarget` | Binding | HUDChallengeControl x1 |
| `SecondaryProgressUnits` | Binding | HUDChallengeControl x1 |
| `ShouldDisplayError` | Binding | HUDRadioControl x3 |
| `ShouldHideIfOnlyLocalPlayer` | Binding | HUDMiniLeaderboardControl x2 |
| `ShouldHideIfOnlyOnePopulatedTeam` | Binding | HUDMiniLeaderboardControl x1 |
| `ShouldShowAsDpad` | Binding | HUDEliminatorUpgradeChoiceControl x4 |
| `Show` | Binding | NotificationPopupControl x3 |
| `ShowAsLarge` | Binding | HUDMajorNotificationControl x1 |
| `ShowCameraGroups` | Control property | DVRControls x2 |
| `ShowCountdown` | Binding | NotificationPopupControl x1 |
| `ShowCurrent` | Binding | HUDChallengeControl x3 |
| `ShowGamerpic` | Binding | NotificationPopupControl x1 |
| `ShowMiniMissionItem` | Binding | HUDChallengeControl [MiniMissionTimeRemaining \| TimeRemaining] x1; HUDChallengeControl [MiniMissionTimeRemaining] x1 |
| `ShowOnlyPlayerPosition` | Binding | HUDMiniLeaderboardControl x4 |
| `ShowScore` | Binding | HUDMiniLeaderboardControl [Items[]] x4 |
| `ShowSeparator` | Binding | HUDMiniLeaderboardControl [Items[]] x1 |
| `ShowSpinner` | Binding | NotificationPopupControl x1 |
| `ShowSplit` | Binding | HUDMiniLeaderboardControl [Items[]] x5 |
| `ShowTarget` | Binding | HUDChallengeControl x2 |
| `ShowTick` | Binding | HUDRewardRevealsControl [Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[]] x1 |
| `ShowTime` | Binding | HUDDriveToEventControl x1 |
| `ShowTimeRemaining` | Binding | HUDChallengeControl [TimeRemaining] x1 |
| `Skills[i]` | HUDDataBinding | HUDSkillControl x6 |
| `Skills[i].LinkSkillGrade` | Tag (code-pushed) | HUDSkillControl [Tag <- {HUDDataBinding Skills[0\|1]}] x1 |
| `Skills[i].Skill` | Tag (code-pushed) | HUDSkillControl [Tag <- {HUDDataBinding Skills[0\|1]}] x3 |
| `Skills[i].SkillScore` | Tag (code-pushed) | HUDSkillControl [Tag <- {HUDDataBinding Skills[0\|1]}] x2 |
| `Skills[i].SkillStyle` | Tag (code-pushed) | HUDSkillControl [Tag <- {HUDDataBinding Skills[0\|1]}] x12 |
| `Skills[i].SkillType` | Tag (code-pushed) | HUDSkillControl [Tag <- {HUDDataBinding Skills[0\|1]}] x2 |
| `SliderPoints` | HUDDataBinding | HUDSkillTokenControl x1 |
| `Source` | Binding | HUDAnnaControl [Header \| OptionsList[]] x2; HUDAnnaControl [OptionsList[]] x10 |
| `SpeedDigitHundred` | Binding | HUDSpeedometerControl x40 |
| `SpeedDigitOne` | Binding | HUDSpeedometerControl x40 |
| `SpeedDigitTen` | Binding | HUDSpeedometerControl x40 |
| `SpeedLessHundred` | Binding | HUDSpeedometerControl x40 |
| `SpeedLessOrEqualOne` | Binding | HUDSpeedometerControl x40 |
| `SpeedLessTen` | Binding | HUDSpeedometerControl x40 |
| `SpeedoDialNumbers[i]` | Binding | HUDSpeedometerControl x9 |
| `SpeedometerOption` | Binding | HUDSpeedometerControl x4 |
| `Split` | Binding | HUDMiniLeaderboardControl [Items[]] x5 |
| `SplitText` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `StageCount` | Binding | HUDStagedAmbientEventControl x1 |
| `StageIndex` | Binding | HUDStagedAmbientEventControl x1 |
| `StageProgress` | Binding | HUDStagedAmbientEventControl x1 |
| `StageText` | Binding | HUDStagedAmbientEventControl x1 |
| `StandaloneChallenges` | Binding | HUDChallengeControl x1 |
| `State` | HUDDataBinding | HUDRivalsEverywhereControl x9 |
| `StateName1` | Binding | HUDConvertibleControl x3 |
| `StateName2` | Binding | HUDConvertibleControl x3 |
| `StationName` | Binding | HUDRadioControl x7 |
| `STMAngle` | Binding | HUDSpeedometerControl x2 |
| `Subtext` | Binding | HUDInstructionControl x1; HUDMajorNotificationControl x6; HUDMinorNotificationControl x2 |
| `SubText` | Binding | HUDNetworkStatusControl x3; HUDTestDriveTimeLeftControl x2 |
| `SubtextScreenReader` | Binding | HUDNetworkStatusControl x1 |
| `SubTitle` | Binding | HUDFullscreenTitleControl x1 |
| `Subtitle` | Binding | HUDRewardRevealsControl [Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[]] x2 |
| `Target.FormattedValue` | Binding | HUDChallengeControl x1 |
| `Target.Label` | Binding | HUDChallengeControl x1 |
| `TargetScore` | Binding | HUDStuntPartyProgressControl x2 |
| `TCRAngle` | Binding | HUDSpeedometerControl x2 |
| `TeamDisplayMode` | Binding | HUDMiniLeaderboardControl x2 |
| `TeamID` | Binding | HUDMiniLeaderboardControl [Items[]] x16 |
| `TeamLeftScore` | Binding | HUDMiniLeaderboardControl [TeamScores] x5 |
| `TeamRightScore` | Binding | HUDMiniLeaderboardControl [TeamScores] x5 |
| `TeamScores` | Binding | HUDMiniLeaderboardControl x4 |
| `TeamScores.AnyTeamMembersStillInGame` | Binding | HUDMiniLeaderboardControl x1 |
| `TeamScores.AttackingTeam` | Binding | HUDMiniLeaderboardControl x2 |
| `TeamScores.CurrentRound` | Binding | HUDMiniLeaderboardControl x3 |
| `TeamScores.TeamLeftScore` | Binding | HUDMiniLeaderboardControl x1 |
| `TeamScores.TeamRightScore` | Binding | HUDMiniLeaderboardControl x1 |
| `Text` | Binding | HUD321Control x1; HUDNetworkStatusControl x1; HUDRaceFinishCountdownControl x1; HUDTestDriveTimeLeftControl x1; HUDWarningToastControl [Categories[]/Items[]] x1 |
| `TextDisplayText` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `TextScreenReader` | Binding | HUDNetworkStatusControl x1 |
| `TextureContextFilter` | Binding | HUDRaceVersusControl x3 |
| `TexturePath` | Binding | HUDMajorNotificationControl x2 |
| `Theme` | Binding | HUDProximityBlindspotControl [BlindspotItems[]] x4 |
| `Time` | Binding | HUDDriveToEventControl x1; HUDRaceFinishCountdownControl x1 |
| `TimeOut` | Binding | HUDEliminatorProgressControl x9 |
| `TimeRatio` | Binding | HUDMiniLeaderboardControl x1 |
| `TimeRemaining` | Control property | NetworkCountdownControl x1 |
| `TimeRemaining` | Binding | HUDChallengeControl x2; HUDMiniLeaderboardControl x2 |
| `Title` | Binding | HUDFullscreenTitleControl x1; HUDRewardRevealsControl [Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[]] x2; HUDWarningToastControl [Categories[]] x1; NotificationPopupControl x2 |
| `TitleScreenReader` | Binding | NotificationPopupControl x2 |
| `TitleText` | Binding | HUDStagedAmbientEventControl x1 |
| `ToastType` | Binding | HUDWarningToastControl [Categories[]] x1 |
| `TokenMultiplier` | HUDDataBinding | HUDSkillTokenControl x1 |
| `TokenMultiplierNoiseOffsetAngle` | HUDDataBinding | HUDSkillTokenControl x1 |
| `TokenMultiplierNoiseOffsetX` | HUDDataBinding | HUDSkillTokenControl x1 |
| `TokenMultiplierNoiseOffsetY` | HUDDataBinding | HUDSkillTokenControl x1 |
| `TopHighlightText` | Binding | HUDAnnouncementControl x2 |
| `TopIconBackgroundPath` | Binding | HUDPressButtonControl x1 |
| `TopIconPath` | Binding | HUDPressButtonControl x2 |
| `TopImagePath` | Binding | HUDAnnouncementControl x2 |
| `TopString` | Binding | HUDEliminatorCarGradeControl x1 |
| `TopText` | Binding | HUDAnnouncementControl x2; NotificationPopupControl x2 |
| `TotalScore` | Binding | HUDMiniLeaderboardControl [TeamScores] x1 |
| `TotalTicker.TargetTickerValue` | Binding | HUDRewardRevealsControl [Discoveries] x1 |
| `TotalTicker.TickerValue` | Binding | HUDRewardRevealsControl [Credits \| DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x1; HUDRewardRevealsControl [XP] x1; HUDRewardRevealsControl [HorizonOpenXP] x1 |
| `TrackName` | Binding | HUDRadioControl x2 |
| `Type` | Binding | HUDCurrencyAwardControl x3 |
| `UITheme` | HUDDataBinding | HUDRivalsEverywhereControl x1 |
| `Units` | Binding | HUDEliminatorProgressControl x1; HUDRaceProgressControl x2 |
| `UnsupportedAutoDriveMessage` | Binding | NotificationPopupControl x2 |
| `UseDriveFor1` | Binding | HUDSpeedometerControl x18 |
| `UserProfile` | Binding | NotificationPopupControl x3 |
| `UserProfile.BadgeId` | Binding | HUDMiniLeaderboardControl [Items[]] x14 |
| `UserProfile.FormattedGamertag` | Binding | HUDAnnaControl [HistoryList[]] x2; HUDMiniLeaderboardControl [Items[]] x14; HUDRaceVersusControl [LeftPlayer \| RightPlayer] x1; NotificationPopupControl x6 |
| `UserProfile.IsLocalPlayer` | Binding | HUDAnnaControl [HistoryList[]] x2 |
| `UsesStages` | Binding | HUDStagedAmbientEventControl x1 |
| `Value` | Binding | HUDEliminatorProgressControl [Items[]] x1; HUDRaceProgressControl [CustomItems[] \| Items[]] x1 |
| `Vibration.OffsetAngle` | Binding | HUDAnnaControl x1; HUDSpeedometerControl x1 |
| `Vibration.OffsetX` | Binding | HUDAnnaControl x1; HUDSpeedometerControl x1 |
| `Vibration.OffsetY` | Binding | HUDAnnaControl x1; HUDSpeedometerControl x1 |
| `Winnings` | Binding | HUDRewardRevealsControl [Credits \| Discoveries \| DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x1 |
| `WinningsScrollOffset` | Binding | HUDRewardRevealsControl [Credits \| Discoveries \| DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] x1 |
| `XAMLCarRestrictions.CarClassRestriction` | Binding | NotificationPopupControl x1 |
| `XAMLCarRestrictions.CarPIMaxRestriction` | Binding | NotificationPopupControl x1 |
| `XAMLCarRestrictions.CarPIMinRestriction` | Binding | NotificationPopupControl x1 |
| `XAMLHUDColorType` | Binding | HUDCurrencyAwardControl x1 |
| `XP` | Binding | HUDRewardRevealsControl x1 |
| `XPos` | Binding | HUDSpeedometerControl [RPMGaugeNumbers[i]] x1 |
| `YPos` | Binding | HUDSpeedometerControl [RPMGaugeNumbers[i]] x1 |

Paths used by more than one control (37): `.` (3), `ActivateCommand` (9), `ActivateCommand.Enabled` (2), `BottomText` (2), `CarDisplayName` (2), `CarGrade` (2), `CarInfo` (2), `ChallengeType` (2), `Countdown` (2), `InstructionText` (2), `IsActivatable` (2), `IsLocalPlayerHider` (2), `IsStuntParty` (2), `IsTargetZoneLocked` (2), `IsVisible` (3), `Items` (4), `Items.Count` (2), `Label` (3), `LocationX` (2), `LocationY` (2), `Maintext` (3), `Message` (2), `Progress` (2), `RemainingTime` (2), `SubText` (2), `Subtext` (3), `Text` (5), `Time` (2), `TimeRemaining` (2), `Title` (4), `TopText` (2), `Units` (2), `UserProfile.FormattedGamertag` (4), `Value` (2), `Vibration.OffsetAngle` (2), `Vibration.OffsetX` (2), `Vibration.OffsetY` (2).

## Untapped and dormant data

Data the game hands to a control that no visible stock element shows. Each list is computed, not hand-picked.

### U1. Bound only to statically hidden elements

None confirmed. The script flagged three paths, but each element is shown by an animation the script does not follow (it only checked `Storyboard.TargetName` / `TargetName` aimed at an `x:Name`):

| Control | Path | ctx | Flagged because | Why it is not hidden |
|---|---|---|---|---|
| HUDAnnaControl | `RelativeXOffset`, `RelativeYOffset` | HistoryList[] | `<ContentPresenter Opacity="0">` L1785 (item container of the chat history list), bindings L1787 | `Opacity="0"` is the start value: the history item template (`A_DataTemplate_HistoryItem`) plays `A_Storyboard_QuickChatHistoryItem_Show` (an Opacity animation to 1.0 with `Storyboard.TargetName="{x:Null}"`) when `IsActive` is True and `..._Move` when `IsMoving` is True (L1209-1225). That the targetless animation lands on the item container is inferred. |
| HUDStagedAmbientEventControl | `EventMode` | | `FZMaterial x:Name="Glow"` L291 `Opacity="0"` | `EventMode` is also used at L90 (`FZMaterial.Color`) and L241 (`A_Style_FZMaterial_FlashBox`). `Glow` uses the shared style `H_Style_FZMaterial_Event_Zone_Glow` (`Resources/Anthem/Shared_Hud.xaml` L842), whose DataTriggers on `InZone` fade Opacity to 1 / 0. |

### U2. Bound only for the screen reader (never drawn)

| Control | Path | Target | Lines |
|---|---|---|---|
| DVRControls | `CameraGroupOptions.Count` | FZTextBlock.ScreenReader.SelectedCount | 260 |
| HUDAnnaControl | `ScreenReaderName` | DockPanel.MultiStringFormatter.Output, setter AncestorPropertySetter.Value | 1059,1756 |
| HUDNetworkStatusControl | `TextScreenReader` | setter ScreenReader.Line | 23 |
| HUDNetworkStatusControl | `SubtextScreenReader` | setter ScreenReader.Line | 37 |
| NotificationPopupControl | `TitleScreenReader` | trigger, setter MultiStringFormatter.Format | 577,580 |

### U3. Bindings that only exist inside XML comments

| Control | Path | Source | Comment line |
|---|---|---|---|
| DVRControls | `CanSkip` | element:UserControl | 436 |
| DVRControls | `CanSkip` | element:UserControl | 444 |
| HUDProximityBlindspotControl | `SafeFrameMargin` | ancestor:Page | 66 |
| HUDRivalsEverywhereControl | `(local:PropertyChangeHistory.Previous)` | element:IconPrevious | 3780 |
| HUDRivalsEverywhereControl | `(local:BindingProxy.A)` | element:IconCurrent | 3780 |
| HUDRivalsEverywhereControl | `(local:BindingProxy.B)` | element:IconCurrent | 3780 |
| HUDTestDriveTimeLeftControl | `TextScreenReader` | data | 25 |
| HUDTestDriveTimeLeftControl | `SubtextScreenReader` | data | 35 |

### U4. Bound only inside resources the file never references

These resources are not used by `{StaticResource}` anywhere in the same file (they may still be looked up by code or by name; not checked outside the file).

| Control | Path | Resource | Lines |
|---|---|---|---|
| HUDInstructionControl | `ActivateCommand` | `A_MappingConverter_Instruction` | 24 |
| HUDRewardRevealsControl | `UserProfile.XP` | `A_Control_Template_BigBadgeXP` | 891 |
| HUDRivalsEverywhereControl | `RivalEventType` | `A_AnimationUsingKeyFrames_IconCurrent_ForceNoGoldAtZero` | 881 |
| HUDRivalsEverywhereControl | `HasSeasonalObjective` | `A_AnimationUsingKeyFrames_IconCurrent_ForceNoGoldAtZero` | 889 |
| HUDRivalsEverywhereControl | `UITheme` | `A_AnimationUsingKeyFrames_IconBackingCurrent_ForceNoGoldAtZero` | 975 |
| HUDRivalsEverywhereControl | `HasSeasonalObjective` | `A_AnimationUsingKeyFrames_IconBackingCurrent_ForceNoGoldAtZero` | 982 |
| HUDRivalsEverywhereControl | `CurrentSeason` | `A_AnimationUsingKeyFrames_IconBackingCurrent_ForceNoGoldAtZero` | 984 |
| HUDRivalsEverywhereControl | `IsStuntPartyChallenge` | `A_AnimationUsingKeyFrames_IconBackingCurrent_ForceNoGoldAtZero` | 989 |
| NotificationPopupControl | `IsStuntParty` | `A_Style_FZMaterial_Notifaction_Preset` | 35 |
| NotificationPopupControl | `IsEliminator` | `A_Style_FZMaterial_Notifaction_Preset` | 38 |

### U5. Trigger-only data (state flags never shown as text or image)

Every use of these paths is a DataTrigger / MultiDataTrigger condition. The value exists and changes, but only switches styles; it can drive new visuals the same way.

| Control | Paths (ctx) |
|---|---|
| HUD321Control | `Active` |
| HUDActivationControl | `CanUseLockIcon` |
| HUDAnnaControl | `IsControllerActiveInput`, `HasPage`, `AnnaRootCommand.Enabled`, `QuickChatCommand.Enabled`, `NewDQC` [Header \| OptionsList[]], `IsSelected` [Header \| OptionsList[]], `IsMapVisible` [(ancestor DataContext)], `IsDynamicOption` [OptionsList[]], `OptionsList.Count` [(ancestor DataContext)], `OptionsList.Count`, `IsSelected` [OptionsList[]], `IsMapVisible`, `UserProfile.IsLocalPlayer` [HistoryList[]], `IsActive` [HistoryList[]], `IsMoving` [HistoryList[]], `CancelAutoDriveInputState`, `IsAnnaAvailable`, `IsQuickChatAvailable`, `IsEnteredNewRegion`, `IsNewDQCNotificationVisible` |
| HUDChallengeControl | `IsStuntParty` [(ancestor DataContext)], `IsStuntParty`, `ShowTimeRemaining` [TimeRemaining] |
| HUDConvertibleControl | `CanStartAnimation` |
| HUDHideSeekCompassControl | `HiderDetectionAnimationState` |
| HUDHideSeekProgressControl | `IsTargetZoneLocked`, `CountdownActive` |
| HUDMajorNotificationControl | `ShowAsLarge` |
| HUDMiniLeaderboardControl | `IsLocalPlayer` [Items[]], `IsInfected` [TeamScores], `RaceModeTemplateName` [(ancestor DataContext)], `IsInPartyWithLocalPlayer` [(root) \| Items[]], `IsConnecting` [(root) \| Items[]], `HasNetworkWarning` [(root) \| Items[]], `InEvent` [(root) \| Items[]], `RichPresenceIcon` [(root) \| Items[]], `RichPresenceIconOverride` [(root) \| Items[]], `HasNetworkWarning` [Items[]], `IsInPartyWithLocalPlayer` [Items[]], `IsConnecting` [Items[]], `TeamScores.CurrentRound`, `TeamScores.AttackingTeam`, `TeamScores.TeamLeftScore`, `TeamScores.TeamRightScore`, `IsLeader` [Items[]], `InEvent` [Items[]], `IsStillInGame` [Items[]], `TeamID` [Items[]], `BucketExpired` [Items[]], `IsFlagColour0` [Items[]], `IsFlagColour1` [Items[]], `IsFlagColour2` [Items[]], `IsFlagColour3` [Items[]], `IsFlagColour4` [Items[]], `IsSurvivorTeam` [Items[]], `ShowOnlyPlayerPosition`, `IsTeamRace`, `TeamDisplayMode`, `TeamScores.AnyTeamMembersStillInGame`, `ShouldHideIfOnlyLocalPlayer`, `Items.Count`, `ShouldHideIfOnlyOnePopulatedTeam`, `PopulatedTeamCount` |
| HUDMinorNotificationControl | `CustomNotificationData.IsTeam` |
| HUDPressButtonControl | `IsControllerActiveInput` |
| HUDRaceProgressControl | `HighlightValue` [CustomItems[] \| Items[]] |
| HUDRadioControl | `IsInitialized`, `HasChangedStation` |
| HUDRewardRevealsControl | `IsComplete` [Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[]], `IsRevealed` [Credits/Winnings[] \| Discoveries/Winnings[] \| DiscoveryCampaign/Winnings[] \| FestivalCampaign/Winnings[] \| HorizonOpenXP/Winnings[] \| XP/Winnings[]], `CurrentProgression.LevelUpType` [DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP], `CurrentReward.Granted` [DiscoveryCampaign \| FestivalCampaign \| HorizonOpenXP \| XP] |
| HUDRivalsEverywhereControl | `IsInDriftAttackClippingZone`, `HasSeasonalObjective`, `IsStuntPartyChallenge`, `NewMedalIsAtMaximum`, `CurrentMedalIsAtMaximum`, `NewMedal`, `CurrentMedal`, `IsGoodSplit`, `IsDrifting`, `ActivateCommand` |
| HUDSkillSongControl | `IsInitialized` |
| HUDSpeedometerControl | `IsABSOn`, `AreHeadlightsOn`, `IsTCROn`, `IsLCOn`, `IsSTMOn`, `IsUsingMPH`, `UseDriveFor1`, `IsRedline` [RPMGaugeNumbers[i]], `IsLit` [RPMGaugeNumbers[i]] |
| HUDStagedAmbientEventControl | `(local:TickerItemsControlItem.Reached)` [?[]] |
| HUDStuntPartyProgressControl | `ChallengeType` |
| HUDWarningToastControl | `Items.Count` [Categories[]] |
| NotificationPopupControl | `IsStuntParty` [(res:A_Style_FZMaterial_Notifaction_Preset unused)], `IsEliminator` [(res:A_Style_FZMaterial_Notifaction_Preset unused)], `Show`, `IsStuntParty`, `IsChallenge`, `IsSeasonal`, `IsNetworkIssue`, `IsSyncIssue`, `IsSyncing`, `IsConvoy`, `IsInfectedEvent`, `IsKingEvent`, `IsRaceEvent`, `IsHorizonChaseHelicopter`, `IsBucketListEvent`, `IsDeepLink`, `IsDrivatar`, `IsEliminator`, `IsHorizonPlay`, `IsEventInvitation`, `ShowGamerpic` |

### U6. Data that only one display variant uses

The speedometer picks one of four ControlTemplates from `SpeedometerOption` (`A_MappingConverter_SpeedometerOptionsToTemplate`, `HUDSpeedometerControl.xaml` L2558-2563; default = empty template). Paths reachable from each template (transitively through `{StaticResource}`):

| Path | Digital | Analog | ElectricAnalog | ElectricDigital |
|---|---|---|---|---|
| `ABSAngle` |  | x | x |  |
| `AreHeadlightsOn` | x | x | x | x |
| `GaugeLargeDashAmount` | x | x |  |  |
| `GaugeRedlineAmount` | x | x |  |  |
| `GaugeSmallDashAmount` | x | x |  |  |
| `Gear` | x | x | x | x |
| `GearGaugeState` |  |  | x | x |
| `GearNext` |  |  | x | x |
| `GearPrevious` |  |  | x |  |
| `IsABSAvailable` | x | x | x | x |
| `IsABSOn` | x | x | x | x |
| `IsLCAvailable` | x | x | x | x |
| `IsLCOn` | x | x | x | x |
| `IsLit` |  | x |  |  |
| `IsRedline` |  | x |  |  |
| `IsSTMAvailable` | x | x | x | x |
| `IsSTMOn` | x | x | x | x |
| `IsShiftLightOn` | x | x | x | x |
| `IsTCRAvailable` | x | x | x | x |
| `IsTCROn` | x | x | x | x |
| `IsUsingMPH` | x | x | x | x |
| `IsVisible` |  | x |  |  |
| `LCAngle` |  | x | x |  |
| `NeedleAngle` |  | x | x |  |
| `NeedleBlur` |  | x | x |  |
| `Number` |  |  | x |  |
| `PowerBarVisible` |  |  | x | x |
| `PowerFillAmount` |  |  | x | x |
| `RPMGaugeNumbers[i]` |  | x |  |  |
| `RegenBarVisible` |  |  | x | x |
| `RegenFillAmount` |  |  | x | x |
| `RegenPowerRatio` |  |  | x | x |
| `STMAngle` |  | x | x |  |
| `SpeedDigitHundred` | x | x | x | x |
| `SpeedDigitOne` | x | x | x | x |
| `SpeedDigitTen` | x | x | x | x |
| `SpeedLessHundred` | x | x | x | x |
| `SpeedLessOrEqualOne` | x | x | x | x |
| `SpeedLessTen` | x | x | x | x |
| `SpeedoDialNumbers[i]` |  |  | x |  |
| `TCRAngle` |  | x | x |  |
| `UseDriveFor1` | x |  | x | x |
| `XPos` |  | x |  |  |
| `YPos` |  | x |  |  |

Paths missing from the Analog template that other templates read: `GearGaugeState`, `GearNext`, `GearPrevious`, `Number`, `PowerBarVisible`, `PowerFillAmount`, `RegenBarVisible`, `RegenFillAmount`, `RegenPowerRatio`, `SpeedoDialNumbers[i]`, `UseDriveFor1`.
Whether the game fills the electric-only values (`GearNext`, `GearPrevious`, `Regen*`, `Power*`, `SpeedoDialNumbers`) for combustion cars is not shown by any file (open question).

The mini leaderboard (convoy / race list) picks a row template from `DisplayMode` (`A_MappingConverter_HUDMiniLeaderboardDisplayMode_TemplateSelectionTriggersList`, `HUDMiniLeaderboardControl.xaml` L1483-1504, default `A_DataTemplate_ListItem_Default`). Per-row paths by template:

| Path | Invisible | Default | Party | HorizonStory | Team | CoopShowcase | King | TeamKing | FlagRush | TeamFlagRush | Infected | TeamInfected | DriftRun | SplitTime | TeamSplitTime |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `BucketExpired` |  |  |  |  |  |  |  | x |  |  |  |  |  |  |  |
| `HasNetworkWarning` |  |  | x | x |  |  |  |  |  |  |  |  |  |  |  |
| `InEvent` |  |  | x | x |  |  |  |  |  |  |  |  |  |  |  |
| `IsConnecting` |  |  | x | x |  |  |  |  |  |  |  |  |  |  |  |
| `IsFlagColour0` |  |  |  |  |  |  |  |  | x | x |  |  |  |  |  |
| `IsFlagColour1` |  |  |  |  |  |  |  |  | x | x |  |  |  |  |  |
| `IsFlagColour2` |  |  |  |  |  |  |  |  | x | x |  |  |  |  |  |
| `IsFlagColour3` |  |  |  |  |  |  |  |  | x | x |  |  |  |  |  |
| `IsFlagColour4` |  |  |  |  |  |  |  |  | x | x |  |  |  |  |  |
| `IsInPartyWithLocalPlayer` |  |  | x | x |  |  |  |  |  |  |  |  |  |  |  |
| `IsIt` |  |  |  |  |  |  | x | x |  |  | x | x |  |  |  |
| `IsLeader` |  |  | x | x |  |  |  |  |  |  |  |  |  |  |  |
| `IsLocalPlayer` |  | x | x | x | x | x | x | x | x | x | x | x | x | x | x |
| `IsStillInGame` |  | x |  |  | x | x | x | x | x | x | x | x | x | x | x |
| `IsSurvivorTeam` |  |  |  |  |  |  |  |  |  |  |  | x |  |  |  |
| `IsVisible` |  | x | x | x | x | x | x | x | x | x | x | x | x | x | x |
| `Place` |  | x |  |  | x | x | x |  | x |  |  |  | x | x | x |
| `RichPresenceIcon` |  |  | x | x |  |  |  |  |  |  |  |  |  |  |  |
| `RichPresenceIconOverride` |  |  | x | x |  |  |  |  |  |  |  |  |  |  |  |
| `Score` |  |  |  |  | x |  | x |  | x | x | x | x | x |  | x |
| `ShowScore` |  |  |  |  | x |  |  |  |  |  | x |  | x |  | x |
| `ShowSeparator` |  |  | x |  |  |  |  |  |  |  |  |  |  |  |  |
| `ShowSplit` |  | x | x |  |  | x |  |  |  |  |  |  |  | x | x |
| `Split` |  | x | x |  |  | x |  |  |  |  |  |  |  | x | x |
| `TeamID` |  |  |  |  | x | x |  | x |  | x |  |  |  |  | x |
| `UserProfile.BadgeId` |  | x | x | x | x | x | x | x | x | x | x | x | x | x | x |
| `UserProfile.FormattedGamertag` |  | x | x | x | x | x | x | x | x | x | x | x | x | x | x |

Header templates (`A_MappingConverter_HUDMiniLeaderboardDisplayMode_TemplateSelectionTriggersTitle`, L1438-1457): `Default`: `ParticipantCount`, `PlayerPosition`; `TeamScores`: `IsInfected`, `TeamLeftScore`, `TeamRightScore`, `TeamScores`, `TotalScore`; `TeamScoresWithPosition`: `IsInfected`, `ParticipantCount`, `PlayerPosition`, `TeamLeftScore`, `TeamRightScore`, `TeamScores`, `TotalScore`; `TeamInfectedScores`: `IsInfected`, `TeamLeftScore`, `TeamRightScore`, `TeamScores`, `TotalScore`; `TeamKingScores`: `IsInfected`, `TeamLeftScore`, `TeamRightScore`, `TeamScores`, `TotalScore`; `TeamFlagRushScores`: `IsInfected`, `TeamLeftScore`, `TeamRightScore`, `TeamScores`, `TeamScores.AttackingTeam`, `TeamScores.CurrentRound`, `TeamScores.TeamLeftScore`, `TeamScores.TeamRightScore`, `TotalScore`; `StuntPartyCount`: `IsVisible`, `MemberDisplayCount`; `HorizonStoryCount`: `HasNetworkWarning`, `InEvent`, `IsConnecting`, `IsInPartyWithLocalPlayer`, `IsVisible`, `MemberDisplayCount`, `RichPresenceIcon`, `RichPresenceIconOverride`; `JobCount`: `HasNetworkWarning`, `InEvent`, `IsConnecting`, `IsInPartyWithLocalPlayer`, `IsVisible`, `MemberDisplayCount`, `RichPresenceIcon`, `RichPresenceIconOverride`; `StarScoring_Tile`: `IsVisible`; `PartyCount`: `IsVisible`, `MemberDisplayCount`; `SessionCount`: `IsVisible`, `MemberDisplayCount`; `Invisible`: (none).

### U7. Dormant named parts

Elements with a literal `Visibility="Collapsed"`/`Hidden` or `Opacity="0"` that nothing in the stock files is shown to animate or set (code may still drive `PART_*` names; inferred).

| Control | Element | Line | Why | Descendants | Bindings |
|---|---|---|---|---|---|
| DVRControls | `<FZButton>` `PART_RewindBtn` | 432 | Visibility=Collapsed (a comment at L436 keeps the old `CanSkip` binding: "Not part of Anthem's design") | 0 | 0 |
| DVRControls | `<FZButton>` `PART_FastForwardBtn` | 441 | Visibility=Collapsed (same comment, L444) | 0 | 0 |
| DVRControls | `<FZButton>` `PART_TelemetryBtn` | 448 | Visibility=Collapsed | 0 | 0 |
| DVRControls | `<FZButton>` `PART_MovieBtn` | 452 | Visibility=Collapsed | 0 | 0 |
| HUDRivalsEverywhereControl | `<FZMaterial>` `PanelGlow` | 3648 | Opacity=0; the name appears nowhere else in the file (`A_LinearTransformConverter_PanelGlowSoft` L1358 is a different resource) | 0 | 0 |

Flagged by the script but animated in stock (not dormant):

| Control | Element | Line | Shown by |
|---|---|---|---|
| HUDAnnaControl | `<ContentPresenter>` (chat history item) | 1785 | Start value of the history item Show storyboard (see U1). |
| HUDEliminatorUpgradeChoiceControl | `<FZMaterial>` `SlamGlow` | 743 | `local:BeginUIStoryboard local:EventFireTrigger.Event="ShowAnimation" local:EventFireTrigger.TargetName="SlamGlow"` with `A_Storyboard_SlamGlow` (L851-853; storyboard L75, animations L53-74 use `Storyboard.TargetName="{x:Null}"`). |
| HUDHideSeekCompassControl | `<FZMaterial>` (compass glow) | 442 | Its style `A_Style_FZMaterial_CompassGlow` (L165) starts `A_Storyboard_Compass_CloseIn_Glow` when `CompassState` = `Close`; the storyboard pulses Visibility to Visible and back. |
| HUDStagedAmbientEventControl | `<FZMaterial>` `Glow` | 291 | Shared style `H_Style_FZMaterial_Event_Zone_Glow` (`Shared_Hud.xaml` L842): `InZone` True / False fades Opacity. |
| HUDStagedAmbientEventControl | `<FZTextBlock>` `LevelText` | 322 | Own `EventFireTrigger Event="TextFlash"` (L326), raised by `RaiseFzEvent EventName="TextFlash" ... EventFireTrigger.TargetName="LevelText"` (L359) on `PART_StageIndexChanged`. |
| HUDStuntPartyProgressControl | `<FZMaterial>` `Glow` | 503 | Same shared `H_Style_FZMaterial_Event_Zone_Glow` (`InZone`). |

## Method and limits

- Parser: Python `xml.parsers.expat` without namespace processing, so prefixes stay as written (`local:FZMaterial` and `FZMaterial` are both used in stock files). Two stock files are not well-formed: `HUDMiniLeaderboardControl.xaml` L1576 (missing space before `FontFamily`) and `HUDRewardRevealsControl.xaml` L100 (`<Duration>` closed by `</TimeSpan>`). The analysis patches those two spots in memory; nothing on disk is changed.
- Bindings: every `{Binding ...}` and `{HUDDataBinding ...}` in any attribute (brace-matched, nested markup kept). No `<Binding>` property elements exist in these 46 files. Paths keep their original spelling, including indexers.
- Context ("ctx") is resolved through `DataContext=`, inline `ItemTemplate` / `ItemContainerStyle`, and keyed resources: a binding inside a keyed resource takes the context of every place that resource is used (`ItemTemplate`, `ContentTemplate`, `Style` with an `ItemTemplate` setter, nested resources up to 6 levels). Indexes are folded to `[i]`.
- "Statically hidden" only looks at literal attribute values in the same file. Elements hidden by a style setter, or shown by code, are not detected.
- Hosts are found by tag name across all `work/stock/UI/**/*.xaml`, without stripping XML comments (this only changes the ControllerButtonControl count: 3 commented-out tags).
- Line numbers: for anything found by the parser (named parts, bindings, triggers, data-path tables) the number is the line where the element's start tag begins (expat `CurrentLineNumber`). In a start tag spread over several lines the attribute itself can sit a few lines lower (e.g. `HUDSkillControl.xaml` `Tag=` at L1180 for the element at L1179; `HUDProximityRadarControl.xaml` `Opacity="{Binding CarOpacity}"` at L58 for the element at L55). Grep for the attribute to land on it exactly.
- "Statically hidden" and "dormant" also miss three ways stock shows such elements: storyboards with `Storyboard.TargetName="{x:Null}"` started from the element's own style or template triggers, `local:EventFireTrigger.TargetName="<name>"` on `BeginUIStoryboard` / `RaiseFzEvent`, and shared styles defined outside the file (e.g. `Shared_Hud.xaml`). U1 and U7 were rechecked by hand for these.
- Nothing here was checked in game. Data availability (which paths are filled when) comes only from the XAML that reads it.

## Fact-check notes

Rechecked against `work/stock/UI` (stock `media/UI.zip` extract), `work/stock/UI/HUD/HUDPriorities.xml` and `mods/` on 2026-11-21 with grep and short Python counts. 34 claims checked; these were corrected in place:

1. Total line count: 22929 lines (22902 newline characters), not 22948. The per-file "Lines" figures are newline count + 1 (one extra for each of the 19 files that end with a newline); they were left as is and the convention is stated in the counts table.
2. Binding / `x:Name` / `x:Key` totals were right but undefined: 1819 = bindings outside XML comments; 894 = 885 `x:Name` + 9 `Name`; 1924 = `x:Key` outside comments.
3. `HUDSkillControl` `Tag="{HUDDataBinding Skills[n]}"`: attribute lines are 1180, 1184, 1215, 1243, 1247, 1278 (the old numbers were element start lines).
4. `CanShowDestination` occurs 10 times in `HUDAnnaControl.xaml`, not 11.
5. HUDNetworkStatusControl's state group is at L118-145; L59 is `PART_LayoutRoot`.
6. ControllerButtonControl: 429 instances in 108 files outside XML comments (432 counted 3 commented-out tags).
7. `CompareConverter` comparison properties across `work/stock/UI`: `LessThan` 1, `LessThanOrEqual` 4, `GreaterThan` 3, `GreaterThanOrEqual` 2 (was "3 / 2 / 1 / 1"); none in `Controls`.
8. Status ids with no `HUDData.Type`: 76, not 86. The old list also held the 7 `<bundle>` ids and 3 ids that sit on `Decorator` placeholders (`A_Hud.xaml` L199-201, `A_CarMeetsHud.xaml` L308, `A_CopterHud.xaml` L77).
9. HUDPressButtonControl in `A_Hud.xaml`: the host sets `Margin="0"` (L183), so the root `0,0,0,14` does not apply there.
10. U1 ("bound only to statically hidden elements") was wrong for all three rows, and 6 of the 11 U7 "dormant" parts are animated by stock (`EventFireTrigger.TargetName`, targetless storyboards in their own style or template, or the shared `H_Style_FZMaterial_Event_Zone_Glow`). Only the four DVR buttons and Rivals `PanelGlow` remain dormant. The method section now lists these blind spots.
11. Helper example lines: `Scale=1.25` is at L650 and `Operation=Add` at L2285 (attribute lines). `MultiDataConversion` is used beyond Controls (33 `.Value` uses in 22 stock files).

Confirmed as written (sample): 46 files and 1833524 bytes; 2 non-strict files (expat: HUDMiniLeaderboardControl L1576 col 169, HUDRewardRevealsControl L100); 106 `{HUDDataBinding}` in 5 files; 38 roots with the `HUDData.Data` DataContext; 3 `local:HUDControl` roots with `DataContext="{x:Null}"`; 402 DataTriggers + MultiDataTriggers (273 + 129); 39 state groups / 130 states, `PART_Hidden` in 37 and `PART_Shown` in 30; 519 unique texture paths (the script's regex); every Lines / Root / Root layout / DT / States cell of the summary table (script recount, 46 of 46 rows); every per-control byte size; helper counts for MappingConverter, CompareConverter, LinearTransformConverter, MathOperationConverter (Add 8, Multiply 10, Divide 2, Subtract 1), StringVisConverter, BindingProxy, PropertyChangeHistory, BlendValue, MultiStringFormatter (word counts); Page-ancestor bindings in 7 files and `PART_UISceneContext` / `PART_UIPlayerData` sources in 6 + 1 files; all `A_Hud.xaml` and `A_NotificationLayer.xaml` line references in the layout table; the radar position converters (L51-67); `statud` typos at `HUDPriorities.xml` L45 and L84; ControllerButtonControl comment L11-17; NetworkCountdownControl in 20 files; the 6 skill `Tag` sources with only `Skills[0]`/`Skills[1]`; mini leaderboard selectors (L1438, L1483); host rows checked for `A_ViewGarage.xaml:36`, `A_CarMeetsHud.xaml:302`, `A_RouteBlueprintCheckpointEditor.xaml:107`.

Not rechecked: the 424 distinct data paths and the per-control data-path tables (script output only).

### Opportunities reviewed

| Idea | Verdict | Notes |
|---|---|---|
| Radar markers scaled or recoloured from `CarOpacity` | Plausible | Stock template is L47-60 (`Opacity="{Binding CarOpacity}"` at L58, `Color` from `ProximityCarType` at L59). `CompareConverter` `GreaterThan` / `LessThanOrEqual` exist in stock (menus only, see item 7). What `CarOpacity` encodes is unverified. No mod ships this file loose; with VCCC-Minimap installed the copy comes from its `UI.zip` (identical to stock). |
| Car name + PI/class chip from ANNA `Header` | Plausible, low | `Header` is the title row of the quick-chat/ANNA options list (`QuickChatOptions` template, `HUDAnnaControl.xaml` L1715-1735; `CarShortName` L1725, `CarPI`/`CarClass` via `BindingProxy.A/B` L1730-1731 on `A_Style_Control_CarClassBadge_Small`). Whether `Header` is filled outside that menu is unverified. |
| Steady skill feed (no noise shake) | Mostly done already | Stock transforms: `HUDSkillControl.xaml` L1098-1101, `HUDSkillTokenControl.xaml` L39-41. `mods/VCCC-SkillHUD` already empties the Rotate/Translate in `HUDSkillControl.xaml` (L1486-1489; `ScaleX`/`ScaleY` kept). Its `HUDSkillTokenControl.xaml` keeps the token noise, but the token is collapsed in the DarkMode `A_Hud.xaml` (L109). `ScaleX`/`ScaleY` may be the score pop rather than shake (inferred). |
| Steady minimap (drop `Vibration.*`) | Open | Stock L1449-1450. The current `VCCC-Minimap` `UI.zip` still binds `Vibration.OffsetAngle/X/Y` (its `HUDAnnaControl.xaml` L4524-4525), so this is not done yet. |
| Convoy list status as text / dim rows | Plausible | `A_DataTemplate_ListItem_Party` is L818-880. The flag styles are at L257-305 (convoy / disconnected icons) and L683-776 (event flag, leader container and star, rich-presence icons, connecting spinner), not L721-760. Stock already shows these as icons. All 13 DarkMode theme folders ship this file loose. |
| Network ticker restyle | Plausible | Root `Margin="0,13,0,0"` Center/Top (L9-11). State group L118-145 (not L59), 22 states including `PART_PlayerLeft` / `PART_PlayerJoined` / `PART_LatencyWarning`. `TextScreenReader` / `SubtextScreenReader` are passed through `A_Converter_TrimInlineMarkup` (L23, L37); whether the raw values are markup-free is not shown. Text at L161, SubText L167, latency icon L157-160. |
| Pink drift pulse in Rivals | Plausible | Line refs check out: `IsInDriftAttackClippingZone` triggers at L749, L1070, L1306; `IsGoodSplit` L1283; `IsDrifting` L1327; `PanelGlow` L3648 (Opacity 0, never animated in stock). |
| Gear ghost digits on the analog speedo | Plausible, low | `GearNext` / `GearPrevious` setters L1371-1398 (styles used by the electric templates); analog template L1751-1985. Whether combustion cars fill them is unverified. |
| XAML arithmetic via `MultiDataConversion` | Plausible | Pattern at `HUDSpeedometerControl.xaml` L2526-2535 (`Value` = `RegenPowerRatio`, `Parameter` = a MappingConverter result of `GearGaugeState`, read back through `(MultiDataConversion.Output)` and `BindingProxy.AlwaysValidNumeric`). It is not a one-off: 33 uses in 22 stock UI files. |
