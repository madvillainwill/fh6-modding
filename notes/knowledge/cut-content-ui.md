# Cut, hidden, debug and unused content in the stock UI

Reference for what the shipped UI files contain but never show, and which of it is worth turning on.
Everything here was counted by script over the whole stock set, not sampled.

## Sources and conventions

| Short form | What it is |
|---|---|
| `UI.zip:<path>` | A file inside `Content/media/UI.zip` (386 `.xaml` + 69 `.xml`; archive dated 2026-11-03, exe dated 2026-11-05). Line numbers are 1-based. |
| `tex/Anthem.zip` | `Content/media/UI/textures/Anthem.zip` (1,555 `.swatchbin`), static UI art, addressed in XAML as `/ForzaUI;component/Textures/Anthem/<name>.png`. |
| `tex/hires/Anthem.zip` | 4K copy (1,460 entries). |
| `db/<Name>.zip` | `Content/media/UI/textures/data_bound/<Name>.zip` (85 archives); `hires/data_bound` has 76. Addressed as `Textures/Data_Bound/<Name>/<entry>.png`. |
| `str/<Table>.str` | English string tables, `Content/media/stripped/stringtables/EN.zip` (290 `.str`). Key names (`IDS_...`) are stored as plain text, so key existence can be checked. |

- A reference to `X.png` in XAML/XML resolves to archive entry `X.swatchbin` (verified for every live reference that resolved; 2,363 distinct live texture references).
- "Live" means outside `<!-- -->`. The game's XAML is not strict XML (comments contain `--` and even nested `<!--`), so all counts below come from regex passes, not an XML parser.
- Anything not directly read from a file is marked **(inferred)**.

## Summary counts

| Item | Count | Where it comes from |
|---|---|---|
| Comment blocks in all 455 UI files | **1,535** | in 298 files |
| ... containing commented-out markup (a `<Tag`) | **105** | full list in [Commented-out markup](#commented-out-markup-105-blocks) |
| ... prose comments whose text is a commented attribute/binding | **29** | [list](#commented-out-attributes-29) |
| Elements with a literal `Visibility="Collapsed"` | 137 | 89 inside templates (plain attribute regex on comment-stripped text: 138) |
| Elements with a literal `Visibility="Hidden"` | 72 | 58 inside templates (regex recount: 72) |
| Elements with a literal `Opacity="0"` | 192 | 93 inside templates (regex recount: 185 exact `"0"`, 194 including `"0.0"`/`"0.00"`) |
| ... of those 401, never targeted by name and not shown by any trigger in the same file | **35** | [table](#default-hidden-elements-never-shown-by-xaml) |
| Debug / test / dev scenes and app roots | **27** files (26 + `A_EffectGallery.xaml`; not counting `A_ConfirmCarE3` and the real `A_BenchmarkResults`) | [table](#debug-test-and-dev-scenes) |
| `x:Key` definitions | 11,614 (8,907 distinct keys, 945 defined more than once), plain `x:Key="..."` regex on comment-stripped text; an earlier tokenizer pass gave 11,563 / 8,864 / 941 | |
| Keys never referenced anywhere in the UI (comments stripped) | **815** | 564 `A_`, 162 `PART_` (code-side), 83 `H_`, 6 other |
| Texture entries in UI archives (static + data-bound, de-duplicated by path) | 14,945 | |
| ... not named by any UI XAML/XML | 12,073 | most are data-driven; see [Textures](#textures). Counts folder-prefix references (e.g. `Data_Bound/Horizon_Map/Pins/`) as covering their folder; a plain full-path recount gives 12,795 |
| Live texture references whose file is not shipped at all | **187** | 107 of them under `PDLC1/PDLC2` |
| `{Loc Table.IDS_*}` keys used live | 1,660 | 1 missing from `str/`: `ForzaEvents.IDS_ForzaEventsShop_RewardItemTypeFormat` (`A_RareCarDealershipShop.xaml:241-243`) |
| `{Loc}` keys that appear only inside comments | **6** | 5 still ship in `str/` |
| HUD status IDs in `UI.zip:HUD/HUDPriorities.xml` | 116 distinct (167 `<status>` elements) | 75 have no `HUDData.Type` control in any XAML; 73 never appear by full name in live XAML |

## Ranking: what is worth turning on

Ranking weighs how visible the result is against how safe it is (pure XAML/texture edit, no new data or code needed).

| Rank | Item | Visible effect | Safety | Confidence |
|---|---|---|---|---|
| 1 | Menu motion-blur switch `A_Int32_EnableMotionBlur` (`UI.zip:Resources/Anthem/Global_KitParts.xaml:1022-1023`) | Turns off (value 0) the blur on tile buttons (`A_Style_OptInMotionBlur`, `:3478`) and on the sliding wrap-panel lists that switch it off via `MaxValue.Result = 0` (`Global_KitParts.xaml:1161-1168`, `:1233-1240`, `Shared_GridMenus.xaml:494`, `A_CharacterCustomisation.xaml:354`). Not "everywhere": 41 other live `{StaticResource A_MotionBlurEffect}` uses in 17 files (announcements, post-race, `HUDActivationControl.xaml:328`, live tiles via `A_Style_MotionBlur` at `Shared_TiledMenus.xaml:56`, `Shared_ClubNoticeboard.xaml:25` ...) ignore it. Carousel blur is already commented out in stock (`Shared_Carousel.xaml:940-944`) | Pure value edit, one file | High (for the covered menus) |
| 2 | Golden-ratio photo-mode guide `A_Photomode_Overlay_GoldenRatio` (tex/Anthem.zip, 1920x1080, unreferenced) | New composition guide in photo mode, by pointing an existing guide (`Crop1`/`Crop2`/`Diagonals`, `UI.zip:Scenes/Anthem/A_PhotoMode.xaml:509-511`) at it. The guide shown is one of 8 visual states (`GuidelineState_Off/1by1/4by3/21by9/Crop1/Crop2/Diagonals/PropPrefab`, `:454-506`) driven by the `CurrentSettings.Guidelines` spinner (`:744`), so a 9th guide cannot be added from XAML (inferred) | Pure XAML; replaces one existing guide. 4K twin in tex/hires/Anthem.zip (3840x2160) | High |
| 3 | Photo-mode guide strength `A_Float_GuidelineOpacity` = 0.6 (`A_PhotoMode.xaml:75`) | Darker/lighter crop bars and guide lines | Pure value | High |
| 4 | Cloud-save warning icon on the Sync & Exit tile (`UI.zip:Scenes/Anthem/A_PauseMenu.xaml:334-335`) | Small offline-warning icon on the pause tile when the game flags it | Uncomment. The style `H_Style_CloudSaveWarningIcon` (`:311-323`) is defined live but used only by this commented element, and `SyncAndExitShowWarning` appears only inside that style (`:318`), so nothing live proves the page still provides the property (unverified). Texture `db/UI_Symbols.zip:CloudSaves_Offline_Warning` ships (also in `hires/data_bound/ui_symbols.zip`) | Medium (rarely seen) |
| 5 | Bold-font theme switch `H_UseBoldFontsForHigherContrast` (`UI.zip:Resources/Anthem/Global_Theme_Default.xaml:6`, `False`) | Option-list text switches to `FontFamily="Horizon_A"` (only 2 triggers use it: `Shared_OptionsScreens.xaml:197, 662`) | Pure value. The key is also defined in the 4 other theme files (`Global_Theme_HighContrast.xaml:9` = True; Deuteranopia/Protanopia/Tritanopia `:11`/`:11`/`:11` = False); only Default is merged statically (`AnthemApp.xaml:17`), the others are presumably swapped in by code for those accessibility settings (inferred), so the edit only applies with the default theme | High (small effect) |
| 6 | Campaign-collection reward box (`UI.zip:Scenes/Anthem/A_CampaignCollectionCategories.xaml:167-214` + `:369-444`) | Reward icon + description box on each milestone row; uses 17 `db/CollectionCampaign.zip:UnlockIcons/*` textures that only these comments reference | Two blocks to uncomment; bindings `Rewards`, `MainReward.*` not used live in this file. The styles it needs (`H_Style_WristbandTick`, `H_Style_WristbandRewardsBox`, `H_MarkupConverter_WristbandReward`) are still defined live | Low |
| 7 | HUD option "Speedometer" (`UI.zip:Scenes/Anthem/A_HUDOptions.xaml:27`, `:198`) | Extra spinner in HUD options; strings `InGame.IDS_HudOption_Speedometer` / `_Desc` still ship ("Adjust how the speedometer looks in the HUD.") | Uncomment; `Speedometer`/`SpeedometerOptions` are not bound anywhere live in a HUD-options context, so the spinner may be empty. The speedo itself still picks its template from `SpeedometerOption` on the scene context (`Controls/HUDSpeedometerControl.xaml:2602-2605`) through the enum `XAMLSpeedometerOptions` = Analog / Digital / ElectricAnalog / ElectricDigital (`:2558-2562`), so the setting exists code-side in some form (inferred) | Low-medium |
| 8 | Car-select source flags (`UI.zip:Scenes/Anthem/A_CarSelect.xaml:1138-1152`) | Plain text list "Purchasable / Wheelspin / IsBarnFind / PerkCar / ThreadRewardCar / HouseRewardCar" for the highlighted car | Uncomment; 5 of 6 properties are bound nowhere else | Low-medium |
| 9 | `devonly:` debug labels (4 elements, see [Dev-only namespace](#dev-only-namespace)) | Item IDs / challenge details printed on screen | Change prefix `devonly:` to `local:`; behaviour of the loader for this namespace unknown | Low |
| 10 | Replay skip buttons (`UI.zip:Controls/DVRControls.xaml:432-456`) | Rewind / fast-forward / telemetry / movie buttons in the replay bar | `Visibility="Collapsed"` literals; their icons (`Icon_Rewind` etc.) are **not** in `db/Replay_Icons.zip` (6 entries), so `Tag` must be repointed | Low-medium |
| 11 | Playground-games seasonal map art (`UI.zip:MapProfiles/MapIncludes/MapIncludeMainPlaygroundGames.xml:5,11,81,144`; `MapIncludeHudPlaygroundGames.xml:5,169,226`) | Arena background shield and "complete" border on seasonal playground-games map icons | Map XML only, but uncommenting is not enough: the blocks use `campaign_seasonal_event_offset`, `seasonal_campaign_event_background_pos` and `pos_trial_complete_border`, which are defined nowhere in the UI (live or commented); only `seasonal_offset_complete` exists (commented). The atlas positions would have to be found and defined first | Low |
| 12 | Unused shipped art for our own designs (Infographics, XP bar medals, glows, sign icons, tile pictures; see [Textures](#textures)) | Any | Reference by path from our XAML | High that they load (inferred: same archive, same path scheme as live art) |

Not worth it, with reason, is listed in [Dead ends](#dead-ends).

## Commented-out markup (105 blocks)

Columns: location, size, what it would do if uncommented, and a verdict.
"Effect" says what the markup draws or changes; it is read from the block itself.

### HUD controls

| Location | Lines | If enabled | Verdict |
|---|---|---|---|
| `Controls/HUDActivationControl.xaml:181` | 5 | Sets `DataContext.Complete` = True 1 s into a storyboard (test driver for the "complete" state) | Debug |
| `Controls/HUDRewardRevealsControl.xaml:25`, `:27` | 1+1 | Linear easing for `PART_` progress-bar keys (mid-level-up, blocked) instead of the live easing | Timing tweak |
| `Controls/HUDRewardRevealsControl.xaml:90` | 5 | Note: `BeginTime` must be updated by hand (prose with example) | Not code |
| `Controls/HUDRewardRevealsControl.xaml:372` | 9 | `MotionBlurEffect` on the winnings panel while it slides in | Visual, low value |
| `Controls/HUDRivalsEverywhereControl.xaml:3780` | 14 | Black debug numbers (previous/current icon values) over the rivals panel; comment at `:3779` says it is for debugging transitions | Debug |
| `Controls/HUDSkillControl.xaml:169` | 1 | `FontFamily="Horizon_A_tf"` (tabular-figures font) on a skill text style | Small visual |
| `Controls/HUDStuntPartyProgressControl.xaml:161`, `:175` | 1+1 | Alternative 0 s fade-in start key times | Timing |
| `Controls/HUDStuntPartyProgressControl.xaml:322`, `:349` | 3+3 | `RaiseFzEvent "AnimBegin"` at 0 s (code event) | Leave |
| `Controls/HUDTestDriveTimeLeftControl.xaml:25`, `:35` | 4+2 | Screen-reader lines for the test-drive timer | Accessibility only |

### Map profiles (`UI.zip:MapProfiles/...`)

| Location | Lines | If enabled | Verdict |
|---|---|---|---|
| `MapProfileBrio.xml:41-42`, `MapProfileEliminator.xml:44-45`, `MapProfileHideSeek.xml:29-30` | 1 each (6) | Two extra cursor-bounds points (NW, NWW); comment says they were dropped because the bounds became concave | Leave (breaks bounds) |
| `MapProfileTest.xml:668` | 9 | White crosshair cursor icon `Anthem\Map\map_crosshair.png`; that texture is not in tex/Anthem.zip (a `masks/map_crosshair` does ship in `db/Horizon_Map.zip`, under a different path) | Dead at that path |
| `MapIncludes/MapIncludeHudPlaygroundGames.xml:5` | 1 | `seasonal_offset_complete` resource (z 40), "used in a commented group" | Needed by `:226` |
| `MapIncludes/MapIncludeHudPlaygroundGames.xml:169` | 17 | HUD minimap: shield background icon behind seasonal playground-games arena icons | Candidate (rank 11), but its resources `campaign_seasonal_event_offset` / `seasonal_campaign_event_background_pos` are not defined anywhere |
| `MapIncludes/MapIncludeHudPlaygroundGames.xml:226` | 17 | HUD minimap: "trial complete" border on seasonal icons | Candidate, but `pos_trial_complete_border` is not defined anywhere |
| `MapIncludes/MapIncludeMainPlaygroundGames.xml:5`, `:11` | 1+1 | Same resource for the pause map (z 65 / z 78) | Needed by `:144` |
| `MapIncludes/MapIncludeMainPlaygroundGames.xml:81` | 23 | Pause map: arena background shield | Candidate |
| `MapIncludes/MapIncludeMainPlaygroundGames.xml:144` | 24 | Pause map: complete border | Candidate |
| `MapIncludes/MapIncludeHudVehicles.xml:3` | 7 | "test case for all vehicles" filter (`vehicle` or `vehicle_local_player`) | Debug |
| `MapIncludes/MapIncludeHudVehicles.xml:135` | 24 | Icon positions for `multiplayer_building` states (building / creating challenge / route creator) | Leave (player-icon file; changes there caused popping before) |
| `MapIncludes/MapIncludeHudVehicles.xml:172`, `:184`, `:196` | 1 each | `NotFilter game_state=multiplayer_building` | Leave |
| `MapIncludes/MapIncludeMiscActivations.xml:87` | 3 | Placeholder `community_challenge_offset_new` with `resource_key="..."` | Incomplete |
| `MapIncludes/MapIncludeRoutes.xml:59` | 5 | Size-2000 white ellipse at the route end; comment says "Ellipse is experiencing issues", replaced by an icon | Dead |

### Shared resources (`UI.zip:Resources/Anthem/...` and root)

| Location | Lines | If enabled | Verdict |
|---|---|---|---|
| `SystemResources.xaml:687`, `:749` | 61+16 | WPF scroll-bar styles (page buttons, thumb, implicit `ScrollBar` style) | Editor-only file: `SystemResources.xaml` is merged only by `App.xaml:15`, not by `AnthemApp.xaml` |
| `Global_Controls.xaml:392` | 22 | Spinner starts its spin storyboard only when visible, opaque and the page is initialised | Behaviour, leave |
| `Global_KitParts.xaml:4285` | 3 | Extra condition "tile menu is the active menu" | Leave |
| `Global_KitParts.xaml:4297` | 14 | Attach video sequence to a tile only after the page initialises | Leave |
| `Global_KitParts.xaml:4823` | 10 | Editable text box inside the combo-box template (`Visibility="Hidden"`) | Leave |
| `Shared_Campaign.xaml:776` | 13 | Screen-reader formatter for milestone progress; string `Campaign.IDS_ScreenReader_Format_CampaignProgress` is **not** in `str/Campaign.str` | Dead |
| `Shared_Campaign.xaml:792`, `:875` | 4+3 | Notes listing dynamic data a template expects | Not code |
| `Shared_CarSelect.xaml:1518` | 6 | Hides `sale_text` when the car has an Eliminator level | Leave |
| `Shared_Carousel.xaml:388` | 1 | `HorizontalAlignment=Left` on a carousel style | Layout tweak |
| `Shared_ClubNoticeboard.xaml:24` | 1 | Same `Grid` as the live line `:25` plus a `MotionBlurPositionYControl` binding to the scroll offset; the live `:25` already applies `A_MotionBlurEffect`, only without that binding | Visual, low value |
| `Shared_EventBlueprints.xaml:1144` | 1 | Debug name label on a campaign-setup tile (`A_Style_Control_EventBlueprint_DebugName`, defined at `:88`, otherwise unused) | Debug |
| `Shared_EventBlueprints.xaml:1551` | 1 | Races footer content on a template | Leave |
| `Shared_GridMenus.xaml:365` | 13 | `A_Style_ListBoxItem_GridPopup` | Leave |
| `Shared_Hud.xaml:429`, `:443`, `:462`, `:477` | 9+7+13+14 | Parts of `H_AmbientAccolade_Complete`: show/clip, a "complete" state flip at 2.2 s, collapse height and fade at 2.0-2.5 s, white capture flash | Part of an unused template (see [Unused templates](#notable-unused-resource-keys)) |
| `Shared_Map.xaml:94` | 2 | Map pins from `Textures/Data_Bound/PDLC1/Map/Pins/` and `PDLC2/...` per expansion track; neither folder ships | Dead |
| `Shared_TextMenus.xaml:651` | 1 | Empty `ScaleTransform` | Nothing |

### Scenes (`UI.zip:Scenes/Anthem/...`)

| Location | Lines | If enabled | Verdict |
|---|---|---|---|
| `AR_OpponentLabel.xaml:538` | 31 | Purple box with `DebugLabelDescription` under a name tag; comment `:537` says it is for testing with the "OpponentLabel" mimic scene | Debug |
| `A_BatchRewardsPopup.xaml:356` | 6 | LB/RB page input handlers for the tab bar | Leave |
| `A_BitmapTestMenu.xaml:23`, `:24`, `:33` | 1+1+41 | Bitmap-rendered text test rows | Test scene |
| `A_CampaignBlueprintSelect.xaml:170` | 2 | Fixed tile size 494x716 | Layout |
| `A_CampaignCollectionCategories.xaml:167` | 48 | `H_RewardIdToTexture`: 21 entries (5 `brio_*` event IDs -> `showcase`, 7 `player_house_*` -> `House_Icon_01-07`, 9 `MapRegionContentGroup_*` -> POIs/HiddenCars/Stories/Jobs/Buildings/Collectibles/Races/PRStunts/WristbandEvents) mapping to 17 distinct `CollectionCampaign/UnlockIcons/*.png` | Needed by `:369` |
| `A_CampaignCollectionCategories.xaml:369` | 76 | Milestone reward box (tick, main reward icon, "+", reward description, extra reward list) | Candidate (rank 6) |
| `A_CampaignCollectionCategories.xaml:525`, `A_CampaignCollectionItemInfo.xaml:281`, `A_CampaignCollectionItems.xaml:651` | 8 each | LB/RB hints with placeholder text `"xPrev milestone"` / `"xNext milestone"` (not localised) | Dead (placeholder strings) |
| `A_CampaignCollectionItemInfo.xaml:238` | 6 | LB/RB page handlers | Leave |
| `A_CarSelect.xaml:1138` | 15 | Car source flags as text | Candidate (rank 8) |
| `A_ColorSelectSliders.xaml:139` | 32 | Slider track colours follow hue/saturation/brightness | Visual, medium |
| `A_DebugThumbnailEditor.xaml:369` | 7 | "SELECT SIZE/SHAPE" spinner | Debug scene |
| `A_EmptySceneWithVignette.xaml:11` | 6 | Black 25 % vignette at the bottom of the empty scene (the scene is named for it) | Low value |
| `A_EventLabMenuTiled.xaml:147` | 12 | "My Challenges" tile (strings ship in `str/EventBlueprint.str`); its grid cell (col 2, rows 4-7) is now taken by the two Prop Prefab tiles | Would overlap; `GoToMyChallengesCommand` bound nowhere else |
| `A_FestivalPassScene.xaml:5914` | 3 | Hide bottom scroll shadow at end of list | Leave |
| `A_FestivalPassScene.xaml:6365` | 2 | Alternative margin | Layout |
| `A_FontTestMenu.xaml:256` | 1 | Margin | Test scene |
| `A_GiftSummary.xaml:291` | 9 | "Sender name" row in the gift summary (`BarnFindBlueprint.IDS_Popup_SenderSummary_NameHeader` ships) | Candidate, medium |
| `A_HUDOptions.xaml:27`, `:198` | 1+1 | Speedometer HUD option | Candidate (rank 7) |
| `A_InitialDriveSeasonTransition.xaml:31`, `:44` | 9+11 | Background fader / spinner / video fades | Leave |
| `A_InitialDriveSeasonTransition.xaml:61`, `:86`, `:111`, `:136` | 21 each | Title text animations (text, fade, tracking, scale) for the season title states (`PART_Volcano` and others) | Intro sequence, leave |
| `A_InitialDriveSeasonTransitionFMV.xaml:87`, `:112`, `:137`, `:162` | 21 each | Same title animations for Drive 1-4 | Intro sequence, leave |
| `A_PauseMenu.xaml:334` | 2 | Cloud-save warning icon | Candidate (rank 4) |
| `A_PauseMenu.xaml:510` | 24 | "Save and Sync" pause tile (`PART_Button_Campaign_SaveAndSync`); `SaveAndSyncCommand`/`Title`/`Description` bound nowhere else; the live `SyncAndExit` tile replaced it | Dead (inferred) |
| `A_PreRaceEncounter.xaml:121` | 8 | `PART_transition_out_back` storyboard | Leave |
| `A_PreraceCutscene_TrackName.xaml:61` | 7 | Fire "startoffevent" from two sections | Leave |
| `A_RuleTreeMenu.xaml:35`, `:101`, `:243`, `:332`, `:377`, `:427`, `:764` | 4+10+8+2+2+2+3 | EventLab rule editor: focus-on-hover, move sound, combo max height 612, selection visibility, "insert rule" side button | Leave |
| `A_TabBarTestMenu.xaml:27` | 1 | Screen background | Test scene |
| `A_ViewAuction.xaml:47` | 2 | Trigger on `Collection.Count = 3` | Leave |
| `TextblockTest.xaml:111`, `:112`, `:238` | 1+17+9 | Text wrapping test cases | Test scene |

### Commented-out attributes (29)

Comments whose body starts without `<` but is markup.

| Location | Commented text (shortened) |
|---|---|
| `Controls/DVRControls.xaml:436`, `:444` | "Not part of Anthem's design:" `Visibility="{Binding CanSkip ...}"` for rewind / fast forward |
| `Controls/HUDProximityBlindspotControl.xaml:66` | `Margin="{Binding SafeFrameMargin ...}"` |
| `Controls/HUDRewardRevealsControl.xaml:112, 132, 146, 166, 203` | `BeginTime={StaticResource A_TimeSpan_Hide_Header_Delay}` (5x) |
| `Resources/Anthem/Global_KitParts.xaml:3482` | note on `A_Int32_EnableMotionBlur` type comparison |
| `Resources/Anthem/Global_KitParts.xaml:4043` | `TrackingAdjust -0.01` |
| `Resources/Anthem/Global_KitParts.xaml:4611` | "TODO: Add motion blur effect, it looks very low res" |
| `Resources/Anthem/Global_KitParts.xaml:4951` | screen-reader passthrough setter |
| `Resources/Anthem/Shared_Carousel.xaml:941` | carousel motion blur, "Blur is broken and makes every element blurry. Removed for now" (`:940`) |
| `Resources/Anthem/Shared_CarSelect.xaml:1042` | rarity status-icon StackPanel |
| `Scenes/Anthem/A_AutovistaHome.xaml:781, 793` | footer transition timelines |
| `Scenes/Anthem/A_CampaignCollectionItemInfo.xaml:249` | A-button `SelectCommand` handler |
| `Scenes/Anthem/A_CampaignCollectionItems.xaml:157` | notification badge with hard-coded `Content="5"` |
| `Scenes/Anthem/A_ColorSelect.xaml:35, 114, 226, 412` | `A_Double_ZOffset_Selected` = -5 and three setters using it (selected swatch pops forward in Z) |
| `Scenes/Anthem/A_DebugThumbnailEditor.xaml:641` | "reset pos" button |
| `Scenes/Anthem/A_DebugThumbnailEditorPopup.xaml:76` | event target note |
| `Scenes/Anthem/A_InputOptions.xaml:54, 65, 76` | `ShouldShowRemapButton` conditions |
| `Scenes/Anthem/A_PostRaceFinishLine.xaml:303` | screen-reader note |
| `Scenes/Anthem/A_TestMenu.xaml:12` | screen background |

The remaining 1,401 prose comments are section labels and notes. Notes that matter for modding:

| Location | Note |
|---|---|
| `Resources/Anthem/Resources_Tombola.xaml:17`, `Resources_SuperTombola.xaml:19` | "These resources are referenced from the code-behind. Removing them WILL cause a crash." |
| `Resources/Anthem/Global_TextStyles.xaml:231` | outline effect used by the text-contrast tester: do not change key or colour |
| `Scenes/Anthem/A_RouteBlueprintCheckpointEditor.xaml:104` | a collapsed `HUDAnnaControl` exists so a HUD status is not removed: "Do not change visibility!" |
| `Scenes/Anthem/A_PauseMenuInitialDrive.xaml:103` | collapsed button stubs "need to be here for PauseMenuTiled.cpp" |
| `Scenes/Anthem/A_PopupNetworkInfo.xaml:378` | a permanently hidden material is only there to measure size |
| `Scenes/Anthem/A_CampaignSlotMenu.xaml:586`, `:636` | "Forte bug 4363377 requires a last minute removal of a textblock"; a 53-unit spacer keeps the layout |
| `Controls/HUDMinorNotificationControl.xaml:380` | "Specialised control template for E3" |
| `Resources/Anthem/Global_Colors.xaml:71` | colour palette sourced from a `PDLC_1` art folder |
| `Scenes/Anthem/A_DestinationMenu.xaml:131` | tab bar is checked by an automated test against an enum |
| `Scenes/Anthem/A_SkillTree.xaml:395` | `SkillPerks/EnableAnimationTesting` mode exists in code (inferred from the note) |

## Default-hidden elements never shown by XAML

Of the 401 literal Collapsed/Hidden/Opacity-0 elements, 366 have an `x:Name` that some storyboard, setter or `ElementName` in the same file targets (normal show/hide UI). These 35 are not targeted in their file:

| Location | Element | Why hidden / what it is |
|---|---|---|
| `Controls/DVRControls.xaml:432, 441, 448, 452` | `PART_RewindBtn`, `PART_FastForwardBtn`, `PART_TelemetryBtn`, `PART_MovieBtn` (Collapsed) | Replay buttons not in this UI design; `PART_` = known to code (inferred); icons missing |
| `Scenes/Anthem/A_PauseMenuInitialDrive.xaml:101-179` | Decorator with 61 empty `PART_` buttons/scopes | Code stubs; not visual |
| `Scenes/Anthem/A_PreRaceCutsceneChampionshipInfo.xaml:1` | whole `Page` Hidden | Page shown by its style (styled=True) |
| `Scenes/Anthem/A_PreRaceEncounter.xaml:168-222` | DockPanel Opacity 0, 17 children | Shown by `A_Style_Animations` |
| `Scenes/Anthem/A_RecommendedDesigns.xaml:320-339` | `InfoPanelLayerCount` (Collapsed) | Layer-count info panel for recommended designs, never shown by XAML |
| `Scenes/Anthem/A_OptionsMenu.xaml:731-744` | StackPanel (Collapsed), 4 children | Debug readout: `CategoryList` selected index, `CurrentCategory.Options.IsDirty`, the focused element, and a test `Button` with `Content="hi"` |
| `Scenes/Anthem/A_RouteBlueprintCheckpointEditor.xaml:107` | `HUDAnnaControl` | Keep-alive, see note above |
| `Scenes/Anthem/A_DebugThumbnailEditor.xaml:553` | TickerItemsControl (Hidden) | Debug scene |
| `Controls/HUDHideSeekCompassControl.xaml:442` | compass glow (Collapsed, styled) | Style-driven |
| `Controls/HUDRivalsEverywhereControl.xaml:3648` | `PanelGlow` (Opacity 0) | Additive glow, no trigger in file |
| `Controls/HUDStagedAmbientEventControl.xaml:291`, `Controls/HUDStuntPartyProgressControl.xaml:503` | `Glow` (Opacity 0, styled) | Style-driven |
| `Resources/Anthem/Global_DefaultStyles.xaml:245` | `DummyTextScaler` (Hidden) | Measuring helper |
| `Resources/Anthem/Shared_OptionsScreens.xaml:501, 542`, `Scenes/Anthem/A_TuningOptions.xaml:141, 177` | `MouseHitTestHelper` (Opacity 0) | Invisible mouse hit areas |
| `Scenes/Anthem/A_PhotoMode.xaml:514, 519, 524` | spacer rectangles (Opacity 0) | Transparent centres of the 1:1 / 4:3 / 21:9 crop guides |
| remaining 13 | glows, spacers, measuring boxes inside templates | No feature behind them |

Net: no complete, finished feature is hidden purely by a literal default visibility. The real switches are the commented blocks and the bindings below.

## Debug, test and dev scenes

None of these is reachable from the shipped menus through XAML alone (scenes are opened by game code by name; inferred).

| File (`UI.zip:`) | Lines | Class | What it is |
|---|---|---|---|
| `EditorApp.xaml` | 39 | `ForzaUI.App` | Editor application root (Window/Page base styles) |
| `UIEditorSandboxApp.xaml` | 11 | (none) | Empty sandbox application |
| `App.xaml` | 120 | `ForzaUI.App` | Editor app root; merges `SystemResources.xaml` and `Shared_FestivalPass.xaml`, which the game root `AnthemApp.xaml` does not |
| `SystemResources.xaml` | 1,728 | | WPF default styles for the editor |
| `Scenes/WPF/SceneList.xaml` | 91 | `ForzaUI.SceneList` | Red text list of scenes on black (scene picker) |
| `Scenes/WPF/CinematicsTest.xaml` | 186 | `ForzaUI.CinematicsTest` | Cinematic camera/loop state viewer |
| `Scenes/WPF/CrashUploader.xaml` | 184 | `ForzaUI.CrashUploader` | Crash upload dialog |
| `Scenes/WPF/MinimalWaitMessageBoxDebug.xaml` | 56 | `A_WaitMessageBox` | Minimal wait box |
| `Scenes/Anthem/A_DebugThumbnailEditor.xaml` (+`Popup`) | 673+78 | | Thumbnail framing editor (sizes, debug points/lines, reset roll) |
| `Scenes/Anthem/A_DebugCarRestrictionsGenerator.xaml` | 97 | | Builds car-restriction DB blobs (`DBBlobString`, `WhitelistCarIdString`) |
| `Scenes/Anthem/A_DevImages.xaml` | 51 | `A_DevImage` | Shows `DevImages/TestScreen01-05` and `BlackWhite`; none of those textures ship |
| `Scenes/Anthem/A_IconTestMap.xaml` (+`FilterPopup`) | 194+85 | | Map icon tester printing MAP PROFILE / FILTERS / SELECTION TAGS |
| `Scenes/Anthem/A_FontTestMenu.xaml`, `A_FontUpperLowerTestMenu.xaml`, `A_BitmapTestMenu.xaml`, `A_LineBreakLocTest.xaml`, `A_OutlineTest.xaml`, `TextblockTest.xaml`, `InlineMarkupTest.xaml` | 277/104/76/398/364/248/94 | | Font, casing (Greek), bitmap text, line-break, outline, wrapping and markup tests |
| `Scenes/Anthem/A_PlayerLevelTestMenu.xaml`, `A_TabBarTestMenu.xaml`, `A_TestMenu.xaml` | 91/79/15 | | Widget tests |
| `Scenes/Anthem/A_MimicControlTestScene.xaml`, `A_MimicSceneBackground.xaml` | 19/14 | | Hosts for testing single controls |
| `Scenes/Anthem/A_ConfirmCarE3.xaml` | 47 | `A_ConfirmCarE3` | E3 show-floor car confirm |
| `Scenes/Anthem/A_EffectGallery.xaml` | 130 | `ForzaUI.TestMenu` | Effect test page: a `DynamicDataSource` of effects (TextureMask, RadialBlur, Outline, Glow, DropShadow x2, Blur, CircularProgress, Glass, LinearToSRGB, MotionBlur, Saturation, Tint). Also a handy list of effect classes the runtime knows |
| `Scenes/Anthem/A_BenchmarkResults.xaml` | 761 | | The real PC benchmark results screen (not debug) |

### Map profiles

| File | Profile | Used by | Status |
|---|---|---|---|
| `MapProfileTest.xml` | `test` | `A_IconTestMap` shows the current profile (`:117`) (inferred user) | Debug: one `<Debug>` block (`:3-584`) holding 105 `<Element>` entries, tagged `area_line` (55) and `area_text` (52, labels such as "1 / 5.8K"), background `Data_Bound\Map_Hendrix\[season]\0.png` (not shipped; name of an older map), placeholder icon `DebugOnly\MapPlaceholder.png` (not shipped) |
| `MapProfileBrio.xml:58-68` | `brio` `<Debug>` | | Debug zone overlay `Data_Bound\Map_Debug\Brio\0.png` (not shipped; also named by `MapProfileEliminator.xml:64` and `MapProfileHideSeek.xml:49, 182, 243`) plus `DebugViewElements` (`:71-89`) drawing the cursor bounds |
| `MapProfileBrioHud.xml:92` | `hud` | | `placeholder` group using the unshipped `DebugOnly\MapPlaceholder.png` (`:98`; same texture in `MapProfileEliminator.xml:169`, `MapProfileHideSeek.xml:139`, `MapProfileTest.xml:649`) |
| `MapProfilePolyStats.xml` | `polystats` | `Global_KitParts.xaml` | Live: car stat polygon |
| `MapProfileBenchmark.xml` | `benchmark` | `A_BenchmarkResults.xaml` | Live: CPU sim / render / GPU dots, average-FPS line |
| `MapProfileAccelGraph.xml`, `GearGraph.xml`, `FrictionCircle.xml`, `UpgradeGraph.xml` | graphs | `A_Telemetry`, `A_TuningOptions`, `A_SelectUpgradePart` | Live |

## Dev-only namespace

Six scenes declare `xmlns:devonly="http://schemas.playground-games.com/xaml/devonly"` (`A_BatchRewardsPopup`, `A_BucketListBlueprintCarousel`, `A_CampaignBlueprintSelect`, `A_CampaignCollectionCategories`, `A_CampaignCollectionItemInfo`, `A_CampaignCollectionItems`), and all six carry `devonly:DevOnly="devonly"` on the root `Page` at line 7, right after the declaration. Since it appears on every declaring page, it reads as part of registering the prefix rather than marking a page dev-only (inferred). Only four `devonly:` elements exist, in four of the six files; `A_BatchRewardsPopup` and `A_CampaignCollectionItemInfo` declare the prefix without using it.

| Location | Element | Shows |
|---|---|---|
| `Scenes/Anthem/A_BucketListBlueprintCarousel.xaml:332` | `devonly:FZTextBlock x:Name="DebugOnly"` | `DebugChallengeDetails` at the bottom of the page |
| `Scenes/Anthem/A_CampaignBlueprintSelect.xaml:426` | `devonly:FZTextBlock x:Name="DebugOnly"` | `SelectedItemId` bottom-right |
| `Scenes/Anthem/A_CampaignCollectionCategories.xaml:96`, `A_CampaignCollectionItems.xaml:103` | `devonly:Control x:Name="debug_fail"` + `devonly:ReportDownloadFailed="True"` | Path of a texture that failed to download (template `H_Template_DebugTexturePath`) |

Whether the retail loader drops `devonly:` elements, or merely never fills their data, is unknown.

## Flag-like bindings

From 3,277 distinct live binding paths (11,854 uses; a simpler `{Binding path` regex gives 3,334 / 12,105, the difference being what counts as a path). Only the ones that gate features or debug output:

| Binding | Uses | First use | Gates |
|---|---|---|---|
| `IsE3` | 1 | `Scenes/Anthem/A_NotificationLayer.xaml:847` | 64-unit spacer under the race countdown for the E3 show floor |
| `IsE3Sled` | 1 | `Scenes/Anthem/A_InWorldCarSelect.xaml:138` | Hides the car scroll widget |
| `AreE3PrizesAvailable` | 1 | `Scenes/Anthem/Loading.xaml:130` | E3 objective text on the loading screen (`PART_E3Showfloor`, `E3Objectives.png`, minimum 8 s via `Loading.xaml:137`). The texture still ships: `db/Anthem.zip:LoadingScreensIE/E3Objectives` (and its hires twin) |
| `ShowDebugValues`, `DebugTargetOffset`, `DebugOffset` | 1 each | `Resources/Anthem/Global_KitParts.xaml:3216-3237` | "Target Offset / Actual Offset" text above tab bars |
| `DebugLabelDescription` | 1 | `Resources/Anthem/Shared_CarLabel.xaml:219` | Debug box under name tags (style unused) |
| `DebugChallengeDetails` | 2 | `A_BucketListBlueprintCarousel.xaml:335` | devonly text |
| `SelectionFilters` | 4 (2 in `A_Map`, 2 in `A_IconTestMap.xaml:123-124`) | `Scenes/Anthem/A_Map.xaml:774-783` | "Debug Only" 50 % black (`#80000000`) box with selection tags on the pause map; collapses when empty |
| `IsLightweightLabelFeatureEnabled` | 5 | `Resources/Anthem/Global_DefaultStyles.xaml:608` | Depth test on name-tag badges (off when the feature is on) |
| `IsVisibilityOptionEnabled` | 1 | `Scenes/Anthem/A_Hud.xaml:143` | HUD instruction control |
| `TestPropMode` | 3 | `Scenes/Anthem/A_BucketListChallengeCreationHud.xaml:39` | Creation HUD test mode |
| `TestPackageMessage` | 1 | `Scenes/Anthem/A_InputOptions.xaml:456` | Message on input options |
| `UnlockAllPerksCommand` | 1 | `Scenes/Anthem/A_SkillTree.xaml:741` | Y button "Unlock All" (`HelpButtons.IDS_UnlockAll`); a shipped feature |
| `Console60HzDataSource.Xbox60HzMode` | 1 | `Scenes/Anthem/A_VideoOptions.xaml:535` | Console-only video option |
| `ScreenReaderDataSource.ScreenReaderPlatformOverride` | 1 | `A_VideoOptions.xaml:517` | Screen-reader platform override |
| `IsPC` | 15 | `Global_KitParts.xaml:2348` (+8 files) | PC-specific layout |
| `IsPromoEnabled`, `IsStarsEnabled`, `IsTicketEnabled`, `IsPopularityEnabled`, `IsMapFastTravelEnabled`, `AreTokensEnabled` | 1-7 | `A_PhotoAnalysis.xaml:516`, `Shared_Map.xaml:1230/915/1848`, `Shared_CreationScreens.xaml:276`, `Global_KitParts.xaml:1760` | Server/game-side feature switches; XAML only reads them |

## Constant switches in XAML

| Key | Value | File:line | Effect of changing |
|---|---|---|---|
| `A_Int32_EnableMotionBlur` | 1 | `Global_KitParts.xaml:1022-1023` | 22 live references: tiles (`:3602`, `:4403-4516`), carousels (`Shared_Carousel.xaml:770-772, 911-912`), `H_VirtualizingWrapPanel_Default` (`:1040-1044`), `Shared_EventBlueprints.xaml:2274-2296`, `A_DestinationMenu.xaml:52`. `A_Style_OptInMotionBlur` (`:3478`) compares `MinValue.Result` to a literal `1` (`:3481`), so value 0 turns that blur off; the wrap-panel templates null their `MotionBlur` grid when `MaxValue.Result` is 0. Set to 0: no blur on menu tiles and wrap-panel lists; the 41 direct `A_MotionBlurEffect` uses elsewhere stay. |
| `A_Int32_DisableMotionBlur` | 0 | `Global_KitParts.xaml:1020-1021` | Default B input; set to 1 together with the above to force blur always on (inferred) |
| `H_UseBoldFontsForHigherContrast` | False (True in HighContrast) | `Global_Theme_Default.xaml:6` | Options-list text uses `Horizon_A`; per-theme key, see rank 5 |
| `A_Float_GuidelineOpacity` | 0.6 | `A_PhotoMode.xaml:75` | Photo-mode guides and crop bars |
| `PART_A_Double_MinimumSecondsToShowE3LoadingScreen` | 8 | `Loading.xaml` (E3 block) | E3 only |

## Notable unused resource keys

815 keys are defined and never referenced. Excluding `PART_` keys (code looks those up), the notable ones:

| Key | File:line | What it is |
|---|---|---|
| `H_Template_AmbientAccolade` + `H_AmbientAccolade_Show` / `_Hide` / `_Complete` | `Shared_Hud.xaml:587`, `:725`, `:743`, `:425` | Complete HUD accolade item (flip-in card, edge fade per challenge category incl. `AstraChallenge`, completion swoosh). Never instantiated. |
| `A_ControlTemplate_ForzaEvents_WeeklyMultiChallenge`, `_ShopTile`, `_ShopTileLoading`, `_ForzaEventPointTotal`, `A_DataTemplate_ForzaEvents_DailyChallenge` | `Shared_ForzaEvents.xaml:500, 684, 784, 811, 348` | Weekly/daily challenge and shop tiles |
| `A_ControlTemplate_EmptyTile`, `_BorderedTile`, `_BorderedEdgeOnlyTile`, `A_ContentTemplate_Button_ImageTile` | `Shared_TiledMenus.xaml:882, 997, 1041, 1086` | Alternative tile looks (bordered, edge-only) |
| `A_Template_Infographic` | `Shared_Infographics.xaml:276` | Infographic template (the 30 `Infographics/*` textures are also unreferenced) |
| `A_Template_PlayerBarAstraReputationProgressItem` | `Shared_Bars.xaml:311` | Player-bar reputation bar (Astra) |
| `A_Preset_PlayerBar_PlayerBackground_Tier10/11/12` | `Shared_Bars.xaml:177-187` | Extra player-bar tiers |
| `H_GlassRoundtangle_TopOnly_2px`, `_BottomOnly_2px`, `_4px`, `_TopOnly_3px`, `A_FZMaterialPresetGlassRoundtangle_GlassPanel_OuterTopOnly3px / OuterBottomLeft / OuterBottomRight` | `Global_Material.xaml:60, 64, 100, 124, 347, 359, 363` | Ready-made glass shapes (useful for our dark-glass panels) |
| `A_Style_FZMaterial_GlossyBlack`, `A_Style_FZMaterial_GlassPanel_Interactive`, `_HeaderPanel`, `A_Style_FZMaterial_FlatPanel_BodyPanel` | `Global_Material.xaml:854, 547, 585, 462` | Panel styles |
| `A_Style_FZTextBlock_HorizonB_tf` ... `HorizonF_tf` | `Global_TextStyles.xaml:106-122` | Tabular-figure text styles |
| 8 PostRace storyboards (`A_Storyboard_PostRace_RowIn`, `_WhooshInFromLeft`, `_WhooshInFromLeft_Slide`, `_WhooshInFromRight`, `_WhooshInFromRight_Slide`, `_WhooshOutToLeft`, `_WhooshOutToRight`, `_SkipIntro`) | `Shared_PostRaceCutscenes.xaml:1403, 1431, 1477, 1484, 1531, 1537, 1550, 1565` | Unused post-race animations (`_Show_Totals` at `:1639` is used) |
| `A_Style_Decorator_DebugCarLabelDescription`, `A_Style_Control_EventBlueprint_DebugName` | `Shared_CarLabel.xaml:216`, `Shared_EventBlueprints.xaml:88` | Debug styles (only used in comments) |
| `A_String_Gear_Digital_Redline_glow_Reverse` | `HUDSpeedometerControl.xaml:163` | Speedo string |

Unreferenced is not the same as dead for preload lists: `A_Map.xaml:978-998` (10 region header images; comment: duplicates paths from game data "to preload them") and `HUDMiniLeaderboardControl.xaml:1595-1603` (8 rich-presence icons; comment: preloads, real choice in game data) are loaded on purpose.

`Shared_FestivalPass.xaml` (18 keys) is merged by no XAML except the editor root `App.xaml:80`. Even so, `A_FestivalPassScene.xaml` uses keys that are defined only there (for example `A_BitmapImage_FPPill_CheckmarkIcon` at `:1534, 1706, 4254` and `A_MappingConverter_ProgressSliderValue_Markup` at `:6403, 6444, 6459`), so the game must load the file by some other route, probably from code with that scene (inferred). Only 2 of its keys, `A_Thickness_ScenePadding_Playlist` (`:9`) and `A_Style_Border_ScenePadding_Playlist` (`:11`), are referenced nowhere.

## Textures

### Static UI art never named by any UI file

Counts of `tex/Anthem.zip` paths (with their `hires` twins) that no XAML/XML names. Many of these are named by game data instead (car-restriction icons, tile backgrounds, character headshots, radio logos), so "unreferenced" here means "free to reuse", not "cut".

| Folder | Unreferenced / total | Notes |
|---|---|---|
| `Icons/` | 696 / 900 (a recount with a plain full-path matcher, no folder-prefix credit, gives 706) | `TiledMenus` 287/302, `XPIcon` 89/90, `PauseMenu` 78/80, `RaceMode` 43/46, `Titles` 43/63, `ReturnToGame` 21/21, `Stories` 20/23, `Weather` 13/13, `VO` 9/9, `Seasons` 8/8 |
| `CarRestrictions/` | 95 / 95 | buckets, classes, countries, decades, Horizon specials; generated by `A_DebugCarRestrictionsGenerator` or data (inferred) |
| `TileBackgrounds/` | 61 / 63 | Menu tile pictures, incl. `Rivals/*` and colour-blind variants |
| `CharacterCustomisation/CharacterHeadshots/` | 35 / 35 | Named heads |
| `Infographics/` | 30 / 30 | 275x275; 12 stat bases (BarnFinds, Championships, DangerSigns, DriftZones, Exhibitions, GameProgress, Perks, Promo, RewardBoards, Roads, SpeedTraps, SpeedZones), each with a `Rival` variant (format 20); only 6 have a `Mask` (Championships, DangerSigns, DriftZones, Roads, SpeedTraps, SpeedZones; format 19) |
| `HUD/` | 44 / 242 | incl. `Thermal`, `Seismometer`, `Parade`, `Parade2`, `DJ`, `Finish_Line`, `Finish_Line_Eliminator`, `Way_Point` (216x216); `Thermal` and `Seismometer` decoded: yellow diamond sign icons; 11 reward prize icons under `MinorNotificationIcons/Rewards/`; `LINKSkills/LINK_Skill_MiniMap_Icon` (15x15); `HUDAnnouncement/top_line_mapregion` (680x50) |
| `UpgradePresets/` | 21 / 21 | Body-kit brand logos |
| `RadioStations/Signing/` | 16 / 16 | Station logos, plain and `_signed` |
| `PaintShop/` | 14 / 48 | Livery editor tool icons |
| `SocialFeedIcons/` | 5 / 5 | |
| `XPBar/` | 4 / 4 | `bronze/silver/gold/platinum` medals, 88x85 |
| `Highlights/` | 4 / 8 | `Oval_Glow` 478x800, `DLU_Glow_Sharp`, `LineUp_Glow`, `DiagonalGradientTall` |
| `Marketplace/` | 4 / 10 | `BlizzardMountain`, `Expansion`, `ViewAllCars*` |
| `PauseMenuTileBackgrounds/` | 2 / 3 | `ForzaHub` 488x284, `PlayerListBackground` 416x208 |
| `Tombola/` | 4 / 31 | `Clothing_PH`, `Emote_PH`, `Horn_PH` (378x236 placeholders) and `Super/Prize_Backing_Clothing` (380x237) |
| root | 4 / 21 | `A_Photomode_Overlay_GoldenRatio` (1920x1080, golden spiral, white on alpha), `Brightness_Calibration_BG` (1920x1080), `Boing` (128x128), `Blank` (2x2) |
| `TextureMaskGradients/`, `Material/`, `Gradients/`, `Rivals/`, `Map/` | 3/5, 3/3, 2/4, 1/2, 2/2 | masks and 1x1 material maps |

### Data-bound archives

Data-bound textures are chosen by game data (the game database `Content/media/stripped/gamedbRC.slt` is encrypted, so data references cannot be checked). XAML-side numbers only:

| Archive | Unreferenced by UI / entries |
|---|---|
| `PropPlacement` | 3,253 / 3,271 |
| `CharacterCustomisation` | 1,577 / 1,584 |
| `Upgrade_Parts` | 902 / 902 |
| `CollectionCampaign` | 849 / 932 (17 `UnlockIcons/*` are named only inside comments) |
| `FestivalPass` | 700 / 811 |
| `Event_Blueprint` | 563 / 688 |
| `Anthem` (data-bound) | 434 / 486 |
| `OptionsPreview` + `OptionsPreviews` | 476 / 476 (settings preview images, picked by code (inferred)) |
| `Aftermarket_Logos` | 351 / 351 |
| `Map_Brio_<Season>` | 4 x 85 / 85 (minimap tiles, named by map-profile patterns) |
| `Series0`-`Series7` | 808 / 808 |
| `Badges` | 198 / 200 |
| `Horizon_Map` | 179 / 1,017 |
| `LiveryMaterials` | 69 / 69 |
| fully covered by UI references | `ControllerIcons` 66, `Spatial` 230, `Speedo_Electric` 78, `Telemetry` 19, `Currency` 16, `CreativeHub` 15, `Replay_Icons` 6 and 20 smaller archives |

Archive-name mismatch: `data_bound` has `Aftermarket_Logos`, `LiveryMaterials`, `Map_Brio_*` (4), `OptionsPreview`, `The_Island`, `VideoTiles` with no `hires/data_bound` twin (9 archives, which accounts for 85 vs 76); `UI_Symbols` has a hires twin spelled `ui_symbols`. `OptionsPreviews` exists in both folders.

### Referenced but not shipped (187 live references)

Live XAML/XML names these and no UI archive contains them. They are inherited from an earlier game's UI and only resolve when that content is active, so they are harmless as long as nothing triggers them.

| Group | Count | Example (file:line) |
|---|---|---|
| `PDLC2/...` (rally expansion art: race-mode banners, flyer backs, player-bar levels, map icons) | 83 | `Shared_EventBlueprints.xaml` many; player-bar `PDLC2/PlayerBar/*_Level` |
| `PDLC1/...` (Hot Wheels logo, flyer backs, menu tiles) | 24 | `Shared_EventBlueprints.xaml:277-283`, `PDLC1/skills_hot_wheels_logo` |
| `Horizon_Map/icons/MapIcons/...` (older stories, festival sites, 4 landmarks, `MapIconSheet`) | 19 | `MapIncludes/mapincludeatlaslocations.xml:63-92, 417-480` |
| `Series32/festival_pass/*` | 11 | `A_FestivalPassScene.xaml:3021-3721` |
| `DevImages/*` | 6 | `A_DevImages.xaml:43-48` |
| `FestivalPass/Fallbacks/*_complete` | 6 | `A_FestivalPassScene.xaml:429-433` |
| `DebugOnly/*` (MapPlaceholder, SampleBackgrounds, FontsTest) | 4 paths | `MapProfileBrioHud.xml:98`, `AnthemApp.xaml:84`, `A_FontTestMenu.xaml:251` |
| `Event_Blueprint/*` (rally season borders, free-roam point-to-point) | 4 | `Shared_EventBlueprints.xaml:275, 493-497` |
| `Replay_Icons/Icon_Rewind`, `_FastForward`, `_Telemetry`, `_Movie` | 4 | `DVRControls.xaml:435-455` |
| `AccoladesIcons/*` | 3 | `Shared_RewardPreview.xaml:673-698` |
| `Series22` (3), `Series5` (3), `Series13`, `Series14`, `Series6`, `Showcase_Flyer` (2), `OpusIsland`, `Map_Debug`, `CreativeHub` (2), `CollectionCampaign/claim_reward_background`, `InfluenceThreads`, `InWorldLeaderboard`, `PauseMenu_Images/goldenpath_locked_tile` | 19 | `mapincludeatlaslocations.xml:71-75`, `A_FestivalPassScene.xaml:387-589`, `Shared_EventBlueprints.xaml:1512-1514`, `MapProfileBrio.xml:61`, `Shared_GarageMenus.xaml:273-274`, `A_PauseMenu.xaml:22` |
| Static: `HUD/MinorNotificationIcons/notification_fallback`, `notification_speedzone_seasonal`, `Touge/hash_pattern`, `A_Photomode_CustomFlyerBackground` | 4 | `HUDMinorNotificationControl.xaml:46`, `HUDRivalsEverywhereControl.xaml:771`, `Shared_Hud.xaml:804`, `A_PhotoMode.xaml:814` |

Directory-prefix references (paths built from a folder plus a name) also exist, e.g. `Data_Bound/PDLC2/Spatial/`, `Data_Bound/Horizon_Map/Pins/`, `Data_Bound/Horizon_Map/Filters/<colour-blind mode>/`; 10 in total.

## Strings

- `{Loc}` keys only in comments (6): `InGame.IDS_HudOption_Speedometer` and `_Desc` (both ship), `EventBlueprint.IDS_EventLab_MyChallenges_Title` / `_Sub` (ship: "My Challenges"), `BarnFindBlueprint.IDS_Popup_SenderSummary_NameHeader` (ships), `Campaign.IDS_ScreenReader_Format_CampaignProgress` (does not ship).
- `str/Demo.str` has 33 keys, all E3 show-floor text (seasonal objectives, restart prompts); `str/InGame.str` has more E3 keys (`IDS_PostRace_E3_*`, `IDS_Button_to_ConfirmCarE3`). Only 2 Demo keys are used by XAML (`Loading.xaml`).
- Placeholder text that never went through localisation: `"xPrev milestone"` / `"xNext milestone"` in 3 commented blocks.

## HUD statuses without a matching control

`UI.zip:HUD/HUDPriorities.xml` lists 116 distinct status IDs (167 `<status>` elements in 32 `<priority>`, 7 `<bundle>` and 2 `<priority_group>` blocks); 44 distinct `HUDData.Type` values appear in XAML (3 of them, `HUDStatusEliminatorUpgradeChoiceBase`, `HUDStatusNetworkStatus`, `HUDStatusNotificationPopup`, are not in the priorities file). 75 IDs have no control of their own, and 73 never appear by full name in any live XAML (examples: all 13 `HUDStatusPopup*`, 16 of the 17 `HUDStatusNetwork*`, `HUDStatusDragRaceLights` `:132`, `HUDStatusAutoDriveInactivityWarning` `:48, :89`, `HUDStatusPressButtonStack` `:239`, `HUDStatusSeasonCountdown` / `_Activatable` `:71, :126-127`). Popups, network messages and notifications are most likely hosted generically by `NotificationPopupControl` and the minor/major notification controls, which are fed by code (inferred).

Typo in the stock file: `HUDStatusScheduledEventConfirmation` appears only under a misspelled tag `<statud id=.../>` (`:45`, `:84`), never under `<status>`, so it is not among the 116; a reader that matches the tag name would skip it (inferred).

## Dead ends

| Idea | Why not |
|---|---|
| Turn on `MapProfileTest` / Brio debug map layers | Background textures (`Map_Hendrix`, `Map_Debug/Brio`, `DebugOnly/MapPlaceholder`) are not shipped; profile selection is code-side |
| Restore the "Save and Sync" pause tile | Command and texts bound nowhere live; replaced by Sync & Exit |
| Seasonal playground-games shield / complete border (rank 11) by uncommenting alone | 3 of the resources the blocks use are not defined anywhere in the UI |
| Restore "My Challenges" EventLab tile | Cell now used by two prop-prefab tiles; command unknown |
| E3 notification/loading templates | Gated by code flags (`IsE3`, notification type `E3Forzathon`) |
| PDLC map pins (`Shared_Map.xaml:94`) | Folders not shipped |
| Route-end ellipse (`MapIncludeRoutes.xml:59`) | Disabled for rendering issues per its own comment |
| Extra cursor-bounds points | Removed because concave bounds broke the cursor |
| Tab-bar debug offsets | Needs `ShowDebugValues` from code; only prints numbers |

## How the counts were made

Python scripts (run with `-I`) over the extracted stock `UI.zip`, the UI texture archives (read in place) and the English string tables (extracted to a scratch folder):
- comment pass: every `<!--...-->` (non-greedy), classified as markup when it contains `<Name`;
- element pass: tag tokenizer with a tag stack, literal `Visibility`/`Opacity` attributes, name targeting via `TargetName=`/`ElementName=` in the same file;
- key pass: `x:Key="..."` definitions vs whole-word occurrences in comment-stripped XAML (string mentions count as use, so the unused list is conservative);
- texture pass: every `*.png|tga|jpg` string normalised to the part after `Textures/`, matched case-insensitively to archive entries without `.swatchbin`;
- string pass: `IDS_*` tokens in each `.str` vs `{Loc Table.IDS_*}` in XAML.
The game executable could not be read (access denied), so nothing here comes from code.

## Fact-check notes

Second pass, re-run against the extracted stock `UI.zip` (byte-identical to the archive, checked by hash on `Global_KitParts.xaml`), the texture archives read in place and `stripped/stringtables/EN.zip`. About 60 claims were re-checked; most counts and line numbers held (1,535 comments in 298 files, 105 markup blocks, 815 unused keys with the same 564/162/83/6 split, 1,660 live `{Loc}` keys, 6 comment-only `{Loc}` keys, 14,945 texture entries, 187 unshipped live references, 116 HUD status IDs / 44 types / 75 without a control, every debug-scene line count, every commented-markup location sampled, all data-bound per-archive figures except the two that depend on folder-prefix matching).

Corrected:
- `UI.zip` is dated 2026-11-03; 2026-11-05 is the exe date.
- Motion-blur switch: it does not reach "everywhere". It covers tile buttons and the wrap-panel lists; 41 direct `A_MotionBlurEffect` uses in 17 files are untouched, and carousel blur is already commented out in stock. It has 22 live references, not only the ones listed (also `Shared_EventBlueprints.xaml:2274-2296`, `A_DestinationMenu.xaml:52`).
- Cloud-save warning icon: the `SyncAndExitShowWarning` binding is not "live" in any useful sense; it exists only inside a style that only the commented element uses. Confidence lowered to medium.
- `H_RewardIdToTexture` has 21 entries (5 `brio_*`, 7 `player_house_*`, 9 `MapRegionContentGroup_*`), not 37 `brio_*` entries. The 17 textures figure was right.
- Playground-games seasonal map art: three resources the commented blocks use are defined nowhere, so uncommenting cannot work on its own; confidence lowered to low and added to Dead ends. The blocks contain no nested comments.
- `devonly:DevOnly="devonly"` is on all six declaring pages, not two.
- `MapProfileTest.xml` has one `<Debug>` block with 105 `<Element>` entries, not 105 `<Debug>` elements.
- 8 unused PostRace storyboards, not 7.
- `Shared_FestivalPass.xaml` has 18 keys, not one, and `A_FestivalPassScene.xaml` uses keys defined only there, so the "never loads in game" inference was dropped.
- Infographics: 6 of the 12 bases have a `Mask` (format 19), not all of them.
- The hires/data_bound gap includes `VideoTiles`; `OptionsPreviews` is in both folders.
- "Others" row in the unshipped-texture table is 19, not 23 (the rows now add up to 187).
- HUD statuses: 73 IDs never appear by full name in live XAML, not 5.
- The `Shared_ClubNoticeboard.xaml:24` comment only adds a scroll binding; the blur is already live at `:25`.
- `SystemResources.xaml` being editor-only is confirmed (`App.xaml:15` only), no longer inferred.

Added: `A_EffectGallery.xaml` test scene; the missing live `{Loc}` key; the `<statud>` typo in `HUDPriorities.xml`; the 8 photo-mode guide states and their spinner; the `SpeedometerOption` enum the speedo still uses; the theme-file caveat for the bold-font switch; `Tombola/` unreferenced art; `masks/map_crosshair` in `db/Horizon_Map.zip`; the `A_OptionsMenu.xaml:731-744` debug readout; the shipped `E3Objectives` texture; every map profile that names `Map_Debug/Brio` and `DebugOnly/MapPlaceholder`.

Still unverified: whether any of the commented bindings (`Speedometer`, `Rewards`, `MainReward.*`, `SyncAndExitShowWarning`, the car-source flags, gift `Name`) are still provided by code; how the retail loader treats `devonly:`; whether the replay `PART_` buttons are still wired. The small differences between the first-pass and regex recounts (x:Key totals, Visibility/Opacity literals, `Icons/` 696 vs 706, binding paths) come from tokenizer vs regex matching and are noted in place.

Edits in practice: `Global_KitParts.xaml`, `A_PhotoMode.xaml`, `A_PauseMenu.xaml`, `Global_Theme_Default.xaml` and `A_CarSelect.xaml` are whole-file loose overrides in a mediapc theme, so any of the ranked edits has to go into every theme copy that ships that file.
