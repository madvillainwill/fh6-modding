# Mod x file matrix: which mod ships which game file, and which copies one edit has to touch

Every deployable file of every folder in `mods/`, listed per mod and then inverted: for each game path shipped by
more than one mod, which mods ship it, whether the copies are identical, and which tools in `tools/` (and
`scripts/`) name the file. Paths are relative to the game's `Content` folder (`<game>/Content`), the same way
`scripts/Deploy-Mod.ps1` lays them out. All numbers come from [scripts/modfiles.py](scripts/modfiles.py) reading every file (section 15);
nothing is sampled. "(inferred)" marks anything not proven by a file.

State covered: the `mods/` working tree on 2026-11-21 (after commit `2763354`, `VERSION` 4.8), stock UI archive
`media/UI.zip` dated 2026-11-03 (455 entries). Six deployable files in that working tree carried uncommitted
install-time bakes (section 12): `A_Hud.xaml` in `VCCC-DarkMode`, `-Silver`, `-GlassArt`, `-GlassArt-Chase` (event
score moved, `tools/set_event_score.py` marker present in exactly those four), `VCCC-LoadingScreens` `Loading.xaml`
and `VCCC-Minimap` `mediapc/UI.zip` (its `MapProfileBrioHud.xml` art alpha is `a="90"`, the value
`tools/set_minimap_angle.py` writes for its `--roads` pick, `FAINT = '90'`). Content letters below reflect that
state; rerun after a commit for the committed state.

---

## Contents

1. Method and definitions
2. Mods at a glance
3. Variant groups (mutually exclusive versions)
4. Areas
5. Inverted index: every path shipped by more than one mod
6. The 13 `VCCC-DarkMode*` theme folders
7. The 8 minimap builds, and the entries inside their `UI.zip`
8. Shadowing: archive entries that a loose file in another mod replaces
9. Small variant groups
10. Standalone mods (full file lists)
11. Bulk mods by folder (`Revolusound`, `VCCC-MapHD`, `VCCC-MapIcons-Mono`)
12. Files the installer rewrites at install time
13. Gitignored payloads (rebuilt or copied locally)
14. Data file
15. Regenerating
16. Fact-check notes and open questions
17. Fact-check notes (third pass)

---

## 1. Method and definitions

**Deployable file.** `Get-ModFiles` in `scripts/FH6.Common.ps1` (lines 257-273): every file in the mod folder except
`README.md`, `mod.json`, `.gitkeep` and anything hidden (a hidden file, or any file under a hidden folder). The
generator applies the same rule; a second pass ran `Get-ModFiles` itself on all 56 folders and got the same count for
every folder (section 16).

**Totals.** 56 mod folders, 5978 deployable files, 4427 distinct paths (case-insensitive), 189 paths shipped by more than one mod, 4285 deployable files ignored by Git, 0 hidden files skipped.

**Stock target** (what the file replaces in the game), worked out per path from the stock files, read-only:

| Kind | Meaning |
|---|---|
| `zip entry` | `mediapc/<X>/<entry>` where `media/<X>.zip` holds `<entry>` (the zip-to-folder rule in `packaging.md`): a loose per-file override of one archive entry |
| `media loose` | the same relative path exists loose under `media/` and is in the Xbox package list (`Content/layout_*.xml`, parsed the way `Get-PackageFiles` in `FH6.Common.ps1` lines 354-379 does). For a `media/...` mod path this is the file Deploy-Mod replaces in place; for a `mediapc/...` path it is the stock copy the override shadows |
| `whole archive` | `mediapc/UI.zip`: a same-named archive replaces all of `media/UI.zip` (project notes, 2026-11-14 capture; `packaging.md`) |
| `new entry` | under the folder of an existing stock archive, but that archive has no such entry (VCCC-MapHD's level-4 map tiles) |
| `content root` | a package file in the `Content` root (VCCC-Splash's two splash images) |
| `new` | no stock counterpart: not in the package list, not an archive entry |

Counts over the 4427 distinct paths: media loose 2049, zip entry 1105, new entry 1024, new 247, content root 2 (the one `mediapc/UI.zip` path is counted as `media loose` here).

**Matrix cells.** In the per-group matrices each column is one mod; a letter is the file's content (SHA-256): the
same letter in one row means byte-identical copies, `-` means that mod does not ship the path. Letters restart per
row. In the UI.zip entry matrix (section 7) `.` means the entry equals stock (CRC-32 and size).

**Flags.** R = `"retired": true` (hidden from the installer once uninstalled), E = `"experimental": true`,
O = `"optIn": true` (skipped by "install all"), all from each `mod.json`.

**Tools naming it.** Files in `tools/*.py`, `tools/*.ps1` and `scripts/*.ps1` (141 files) whose text contains the
file's name as a whole word **and** also names at least one mod that ships it (so a tool that edits the `UI.zip` copy
of `Global_Colors.xaml` is not listed against the loose theme copy unless it also names a theme folder). A `~` prefix
means only the name without extension matched (usually the element or type name, for example
`HUDAnnouncementControl` inside `A_Hud.xaml`, not the control file). This is a text search, not a call graph: section
6.1, 7.1 and 12 give the hand-checked build chains.

---

## 2. Mods at a glance

Columns: folder name; `title` from `mod.json` (the installer shows it instead of the folder name; folder names stay
because install records are keyed by them); `variantOf`; `category`; `order`; flags; deployable file count; total
size; how many of those files Git ignores; files per area (section 4).

| Mod | Title in menu | Group (variantOf) | Cat. | Order | Flags | Files | Size | Ignored | Areas |
|---|---|---|---|---|---|---|---|---|---|
| `AM-DynamicPost` |  |  |  | 75 | RO | 1 | 8.1 KB | 1 | data XML / ini 1 |
| `AtmosphereMax` | VCCC-Atmosphere |  | look | 40 |  | 18 | 692.1 KB | 18 | data XML / ini 18 |
| `AtmosphereMax-BloomOff` |  | AtmosphereMax |  | 70 | RO | 19 | 867.1 KB | 19 | data XML / ini 19 |
| `AtmosphereMax-Lite` | VCCC-Atmosphere-Lite | AtmosphereMax |  | 40 |  | 18 | 692.1 KB | 18 | data XML / ini 18 |
| `BrakeHeat` |  |  |  | 80 | RO | 1 | 67.1 KB | 1 | data XML / ini 1 |
| `FastStartup` | VCCC-FastBoot |  | startup | 70 |  | 2 | 296.2 KB | 0 | root (code, loader, splash) 2 |
| `NoVignette` | VCCC-NoVignette |  | look | 60 |  | 5 | 2.5 MB | 0 | textures 5 |
| `NoVignette-Soft` |  | NoVignette |  | 65 | RO | 5 | 2.5 MB | 0 | textures 5 |
| `Revolusound` | VCCC-CarAudio |  | sound | 30 |  | 2240 | 190.4 MB | 2240 | audio data (XML, EngineSynth zips) 1968, audio banks 269, root (code, loader, splash) 3 |
| `RosySunsets` | VCCC-Sunsets |  | look | 50 |  | 6 | 1.1 MB | 0 | colour grades 3, data XML / ini 3 |
| `SilentStartMenu` | VCCC-MenuMusic |  | sound | 80 |  | 1 | 4.3 MB | 0 | audio banks 1 |
| `VCCC-CarArrow` |  |  | map | 25 | R | 2 | 2.5 MB | 0 | textures 2 |
| `VCCC-DarkMode` |  |  | menus | 10 |  | 93 | 4.3 MB | 0 | UI loose XAML 81, videos 12 |
| `VCCC-DarkMode-Dim` |  | VCCC-DarkMode |  | 10 | R | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-DarkMode-Glass` | VCCC-DarkMode-Glass | VCCC-DarkMode |  | 10 | RE | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-DarkMode-Glass-Light` | VCCC-DarkMode-Glass-Light | VCCC-DarkMode |  | 10 | RE | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-DarkMode-GlassArt` | VCCC-DarkMode-GlassArt | VCCC-DarkMode |  | 10 | E | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-DarkMode-GlassArt-Chase` | VCCC-DarkMode-GlassArt-Chase | VCCC-DarkMode |  | 10 | E | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-DarkMode-Mono` |  | VCCC-DarkMode |  | 30 | R | 91 | 4.2 MB | 0 | UI loose XAML 79, videos 12 |
| `VCCC-DarkMode-Neon` | VCCC-DarkMode-Neon | VCCC-DarkMode |  | 10 | RE | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-DarkMode-Silver` | VCCC-DarkMode-Silver | VCCC-DarkMode |  | 10 |  | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-DarkMode-Tint` | VCCC-DarkMode-Tint | VCCC-DarkMode |  | 10 | RE | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-DarkMode-Tint60` | VCCC-DarkMode-Tint60 | VCCC-DarkMode |  | 10 | RE | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-DarkMode-Tint75` | VCCC-DarkMode-Tint75 | VCCC-DarkMode |  | 10 | RE | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-DarkMode-Tint85` | VCCC-DarkMode-Tint85 | VCCC-DarkMode |  | 10 | RE | 95 | 4.4 MB | 0 | UI loose XAML 83, videos 12 |
| `VCCC-LoadingLogo` |  |  | startup | 110 |  | 3 | 1.0 MB | 0 | videos 2, UI loose XAML 1 |
| `VCCC-LoadingLogo-Silver` | VCCC-LoadingLogo-Silver | VCCC-LoadingLogo |  | 110 |  | 3 | 1.0 MB | 0 | videos 2, UI loose XAML 1 |
| `VCCC-LoadingScreens` |  |  | startup | 100 |  | 13 | 4.4 GB | 12 | videos 12, UI loose XAML 1 |
| `VCCC-MapHD` | VCCC-MapHD |  | map | 45 | REO | 1025 | 512.1 MB | 1024 | textures 1024, UI loose map profile 1 |
| `VCCC-MapIcons-Mono` | VCCC-MapIcons-Mono |  | map | 46 | RE | 940 | 89.2 MB | 940 | textures 940 |
| `VCCC-MenuMusic-DeadBat` | $uicideboy$ - Dead Batteries | SilentStartMenu |  | 80 |  | 1 | 52.4 MB | 1 | audio banks 1 |
| `VCCC-MenuMusic-EndlessSea` | Freddie Dredd - Endless Sea | SilentStartMenu |  | 80 |  | 1 | 41.5 MB | 1 | audio banks 1 |
| `VCCC-MenuMusic-EvilFantasy` | Freddie Dredd - Evil Fantasy | SilentStartMenu |  | 80 |  | 1 | 29.3 MB | 1 | audio banks 1 |
| `VCCC-MenuMusic-Opana` | $uicideboy$ - O Pana! | SilentStartMenu |  | 80 |  | 1 | 47.0 MB | 1 | audio banks 1 |
| `VCCC-MenuMusic-Phonk` |  | SilentStartMenu |  | 80 | R | 1 | 40.2 MB | 1 | audio banks 1 |
| `VCCC-MenuMusic-Trance` |  | SilentStartMenu |  | 80 | R | 1 | 40.0 MB | 1 | audio banks 1 |
| `VCCC-Minimap` |  |  | map | 20 |  | 63 | 10.5 MB | 0 | textures 61, UI zip 1, UI loose XAML 1 |
| `VCCC-Minimap-CarSprite` |  | VCCC-Minimap |  | 20 | RE | 62 | 8.0 MB | 0 | textures 61, UI zip 1 |
| `VCCC-Minimap-Classic` |  | VCCC-Minimap |  | 20 | R | 58 | 7.9 MB | 0 | textures 57, UI zip 1 |
| `VCCC-Minimap-Hidden` |  | VCCC-Minimap |  | 20 | R | 60 | 7.9 MB | 0 | textures 59, UI zip 1 |
| `VCCC-Minimap-NaviLink` | VCCC-Minimap-NaviLink | VCCC-Minimap |  | 20 | R | 1 | 2.4 MB | 0 | UI zip 1 |
| `VCCC-Minimap-NorthUp` |  | VCCC-Minimap |  | 20 | R | 60 | 7.9 MB | 0 | textures 59, UI zip 1 |
| `VCCC-Minimap-Silver` | VCCC-Minimap-Silver | VCCC-Minimap |  | 20 | R | 60 | 7.9 MB | 0 | textures 59, UI zip 1 |
| `VCCC-Minimap-Yesterday` | VCCC-Minimap-Yesterday | VCCC-Minimap | map | 40 | R | 58 | 7.9 MB | 0 | textures 57, UI zip 1 |
| `VCCC-MonoMenus` |  |  |  | 45 | RO | 1 | 89.4 KB | 0 | UI loose XAML 1 |
| `VCCC-NameTags` |  |  | map | 87 |  | 1 | 42.3 KB | 0 | UI loose XAML 1 |
| `VCCC-NameTags-Box` | VCCC-NameTags-Box | VCCC-NameTags |  | 87 | R | 1 | 42.7 KB | 0 | UI loose XAML 1 |
| `VCCC-NameTags-Silver` | VCCC-NameTags-Silver | VCCC-NameTags |  | 87 | R | 1 | 41.8 KB | 0 | UI loose XAML 1 |
| `VCCC-QuickMenus` |  |  | menus | 75 | REO | 1 | 48.9 KB | 0 | UI loose XAML 1 |
| `VCCC-SkillHUD` |  |  | map | 85 |  | 3 | 220.8 KB | 0 | UI loose XAML 3 |
| `VCCC-Speedo` | VCCC-Speedo |  | map | 45 |  | 1 | 254.5 KB | 0 | UI loose XAML 1 |
| `VCCC-Speedo-Minimal` | VCCC-Speedo-Minimal | VCCC-Speedo |  | 45 |  | 1 | 253.0 KB | 0 | UI loose XAML 1 |
| `VCCC-Speedo-Neon` | VCCC-Speedo-Neon | VCCC-Speedo |  | 45 |  | 1 | 254.7 KB | 0 | UI loose XAML 1 |
| `VCCC-Splash` | VCCC-Splash |  | startup | 95 |  | 2 | 2.6 MB | 2 | root (code, loader, splash) 2 |
| `VCCC-StartScreenVideo` |  |  | startup | 90 |  | 3 | 751.0 MB | 2 | videos 2, UI loose XAML 1 |
| `VCCC-StartScreenVideo-NowPlaying` | VCCC-StartScreenVideo-NowPlaying | VCCC-StartScreenVideo |  | 90 |  | 3 | 751.0 MB | 2 | videos 2, UI loose XAML 1 |

Hidden files skipped: none of the 56 folders contains a hidden deployable-looking file today.
Non-deployable files present: every folder has `mod.json`; 35 also have `README.md`. The 21 without one are generated
versions: the ten `VCCC-DarkMode-*` folders other than Dim and Mono, `VCCC-LoadingLogo-Silver`, the four song mods,
`VCCC-Minimap-NaviLink`, `-Silver`, `-Yesterday`, `VCCC-NameTags-Box`, `-Silver` and
`VCCC-StartScreenVideo-NowPlaying`.

---

## 3. Variant groups (mutually exclusive versions)

A mod with `"variantOf": "<base>"` belongs to the base's group (`scripts/Mod-Menu.ps1` lines 267-317 set
`Group = variantOf`); only one version of a group can be installed because they ship the same paths. Separately,
`scripts/Deploy-Mod.ps1` lines 73-74 refuse any install that changes a file another installed mod already changed,
unless `-Force`, so overlaps across groups (section 5.1) cannot both be installed in normal use.

| Base | Versions (mutually exclusive) | Paths in the group | Paths every version ships |
|---|---|---|---|
| `AtmosphereMax` | `AtmosphereMax-BloomOff` (RO), `AtmosphereMax-Lite` | 19 | 18 |
| `NoVignette` | `NoVignette-Soft` (RO) | 5 | 5 |
| `SilentStartMenu` | `VCCC-MenuMusic-DeadBat`, `VCCC-MenuMusic-EndlessSea`, `VCCC-MenuMusic-EvilFantasy`, `VCCC-MenuMusic-Opana`, `VCCC-MenuMusic-Phonk` (R), `VCCC-MenuMusic-Trance` (R) | 1 | 1 |
| `VCCC-DarkMode` | `VCCC-DarkMode-Dim` (R), `VCCC-DarkMode-Glass` (RE), `VCCC-DarkMode-Glass-Light` (RE), `VCCC-DarkMode-GlassArt` (E), `VCCC-DarkMode-GlassArt-Chase` (E), `VCCC-DarkMode-Mono` (R), `VCCC-DarkMode-Neon` (RE), `VCCC-DarkMode-Silver`, `VCCC-DarkMode-Tint` (RE), `VCCC-DarkMode-Tint60` (RE), `VCCC-DarkMode-Tint75` (RE), `VCCC-DarkMode-Tint85` (RE) | 95 | 91 |
| `VCCC-LoadingLogo` | `VCCC-LoadingLogo-Silver` | 3 | 3 |
| `VCCC-Minimap` | `VCCC-Minimap-CarSprite` (RE), `VCCC-Minimap-Classic` (R), `VCCC-Minimap-Hidden` (R), `VCCC-Minimap-NaviLink` (R), `VCCC-Minimap-NorthUp` (R), `VCCC-Minimap-Silver` (R), `VCCC-Minimap-Yesterday` (R) | 65 | 1 |
| `VCCC-NameTags` | `VCCC-NameTags-Box` (R), `VCCC-NameTags-Silver` (R) | 1 | 1 |
| `VCCC-Speedo` | `VCCC-Speedo-Minimal`, `VCCC-Speedo-Neon` | 1 | 1 |
| `VCCC-StartScreenVideo` | `VCCC-StartScreenVideo-NowPlaying` | 3 | 3 |

"Paths every version ships" is the intersection. The minimap group's intersection is 1 (`mediapc/UI.zip`) because
`VCCC-Minimap-NaviLink` ships only the archive and `VCCC-Minimap` alone ships `A_NotificationLayer.xaml`.

---

## 4. Areas

Area is decided from the path: `UI loose XAML` = `mediapc/UI/**/*.xaml`; `UI loose map profile` =
`mediapc/UI/MapProfiles/*.xml`; `UI zip` = archives under `mediapc/UI`; `textures` = `*.swatchbin`; `videos` =
`*.bk2`; `audio banks` = `*.bank`; `audio data` = other files under an `Audio` folder (car XML, EngineSynth zips);
`colour grades` = `*.lut`; `data XML / ini` = other `*.xml` / `*.ini`; `root` = files in the `Content` root (DLLs,
loader files, splash images).

| Area | Deployable files | Distinct paths | Paths shipped by 2+ mods |
|---|---|---|---|
| UI loose XAML | 1090 | 93 | 87 |
| UI loose map profile | 1 | 1 | 0 |
| UI zip | 8 | 1 | 1 |
| audio banks | 276 | 270 | 1 |
| audio data (XML, EngineSynth zips) | 1968 | 1968 | 0 |
| colour grades | 3 | 3 | 0 |
| data XML / ini | 60 | 24 | 18 |
| root (code, loader, splash) | 7 | 7 | 0 |
| textures | 2389 | 2032 | 66 |
| videos | 176 | 28 | 16 |

Nothing in the root area is shared: the only DLLs are `FastStartup/version.dll` and `Revolusound/wevtapi.dll`, each
shipped by one mod. No audio data file, colour grade or loose map profile is shared either.

---

## 5. Inverted index: every path shipped by more than one mod

One row per path (189). "Shipped by" names the variant group when most of it ships the path (all of it, or "N of M;
not X"); "Distinct contents" counts different SHA-256 values among the copies, so `13 / 1` is thirteen identical
copies and `13 / 13` is thirteen different files. An edit to a path with 1 distinct content can be copied byte for
byte to every listed mod; any other count means each copy carries its own changes and must be edited (or rebuilt)
separately. Per-mod letters are in sections 6, 7 and 9.

**UI loose XAML** (87 shared paths)

| Path | Shipped by | Copies | Distinct contents | Tools naming it |
|---|---|---|---|---|
| `mediapc/UI/Controls/HUDAnnouncementControl.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 | ~make_hud_layout.py |
| `mediapc/UI/Controls/HUDFullscreenTitleControl.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Controls/HUDInfoFeedControl.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 | rebase_darkmode.py, ~make_hud_layout.py |
| `mediapc/UI/Controls/HUDInstructionControl.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Controls/HUDMajorNotificationControl.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 | ~make_hud_layout.py |
| `mediapc/UI/Controls/HUDMiniLeaderboardControl.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 | make_hud_layout.py |
| `mediapc/UI/Controls/HUDMinorNotificationControl.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 | ~make_hud_layout.py |
| `mediapc/UI/Controls/HUDProximityBlindspotControl.xaml` | `VCCC-DarkMode` group (12 of 13; not Mono) | 12 | 1 | make_radar.py |
| `mediapc/UI/Controls/HUDSpeedometerControl.xaml` | `VCCC-Speedo` group (all 3) | 3 | 3 | make_speedo.py |
| `mediapc/UI/Controls/NotificationPopupControl.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 |  |
| `mediapc/UI/Resources/Anthem/Global_Colors.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 6 | make_darkmode_blackwhite.py, make_darkmode_dim.ps1, make_darkmode_glassart.py, make_darkmode_neon.py, make_darkmode_silver.py, make_hud_layout.py, make_white_sliders.py, rebase_darkmode.py |
| `mediapc/UI/Resources/Anthem/Global_Controls.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 | rebase_darkmode.py |
| `mediapc/UI/Resources/Anthem/Global_Converters.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Global_KitParts.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 13 | make_class_colours.py, make_darkmode_dim.ps1, make_darkmode_glass.py, make_darkmode_glassart.py, make_darkmode_mono.ps1, make_darkmode_silver.py |
| `mediapc/UI/Resources/Anthem/Global_Material.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Global_Theme_Default.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 4 | make_darkmode_blackwhite.py, make_darkmode_neon.py, make_darkmode_silver.py, make_radar.py, ~make_darkmode_glassart.py |
| `mediapc/UI/Resources/Anthem/Resources_SuperTombola.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Resources_Tombola.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Shared_Bars.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Shared_Carousel.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Shared_CarSelect.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Shared_CreationScreens.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 | rebase_darkmode.py |
| `mediapc/UI/Resources/Anthem/Shared_DriverList.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Shared_EventBlueprints.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 |  |
| `mediapc/UI/Resources/Anthem/Shared_FeaturedLiveTile.xaml` | `VCCC-DarkMode` group (11 of 13; not DarkMode, Mono) | 11 | 9 | make_darkmode_dim.ps1, make_darkmode_glass.py, make_darkmode_glassart.py |
| `mediapc/UI/Resources/Anthem/Shared_GarageMenus.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Shared_GridMenus.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Shared_Leaderboard.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Shared_LoadingScreens.xaml` | `VCCC-LoadingLogo` group (all 2) | 2 | 2 | make_loadinglogo_xaml.ps1, make_silver_extras.ps1 |
| `mediapc/UI/Resources/Anthem/Shared_Map.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 |  |
| `mediapc/UI/Resources/Anthem/Shared_MultiplayerLobby.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Resources/Anthem/Shared_OptionsScreens.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 3 | make_darkmode_glassart.py, make_white_sliders.py |
| `mediapc/UI/Resources/Anthem/Shared_TextMenus.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 | make_darkmode_glassart.py, make_menu_nudge.py |
| `mediapc/UI/Resources/Anthem/Shared_TiledMenus.xaml` | `VCCC-DarkMode` group (11 of 13; not DarkMode, Mono); `VCCC-MonoMenus` | 12 | 10 | make_darkmode_dim.ps1, make_darkmode_glass.py, make_darkmode_glassart.py, make_monomenus.py |
| `mediapc/UI/Resources/Anthem/Shared_Tombola.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_ActiveDeviceContentionPopup.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_AuctionListings.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_CampaignCollectionCategories.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_CampaignCollectionItemInfo.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_CampaignCollectionItems.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_CampaignCollectionRoot.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_CarFilter.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 |  |
| `mediapc/UI/Scenes/Anthem/A_CarSelect.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 | make_carselect_rows.py, make_menu_logos.py |
| `mediapc/UI/Scenes/Anthem/A_CharacterCustomisation.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 |  |
| `mediapc/UI/Scenes/Anthem/A_ColorSelect.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_ColorSelectSliders.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_CreateEventlabMenu.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_DifficultyBoot.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_EstateMenu.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_FestivalPassScene.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 | rebase_darkmode.py |
| `mediapc/UI/Scenes/Anthem/A_GarageDisplayCars.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_Hud.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 3 | make_hud_layout.py, make_radar.py, rebase_darkmode.py |
| `mediapc/UI/Scenes/Anthem/A_LiveryLayerSelect.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_LiveryPaintSelect.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_LoadSaveEstate.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_LoadSaveLivery.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 | make_hub_rows.py |
| `mediapc/UI/Scenes/Anthem/A_LoadSavePhoto.xaml` | `VCCC-DarkMode` group (12 of 13; not Mono) | 12 | 1 | make_hub_rows.py |
| `mediapc/UI/Scenes/Anthem/A_MessageBox.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_OnlineAdventureFlyerView.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_PauseMenu.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 7 | make_darkmode_dim.ps1, make_darkmode_glass.py, make_darkmode_glassart.py, make_darkmode_mono.ps1, make_menu_logos.py |
| `mediapc/UI/Scenes/Anthem/A_PhotoAnalysis.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_PhotoMode.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_PlayerNameSelect.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_PopupAccountMismatch.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_PopupCarAction.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_PopupGridMenuOptions.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_PopupNetworkInfo.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_PopupSaveConflict.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_PropPlacementHud.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_QuickChatPhraseSelectPopup.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_RecommendedDesigns.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 |  |
| `mediapc/UI/Scenes/Anthem/A_RivalsMenu.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_SelectUpgradeArea.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_SelectUpgradePart.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_SkillTree.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_SocialFeed.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 |  |
| `mediapc/UI/Scenes/Anthem/A_Splash.xaml` | `VCCC-StartScreenVideo` group (all 2) | 2 | 2 | Mod-Menu.ps1, make_splash_xaml.py |
| `mediapc/UI/Scenes/Anthem/A_SuperTombola.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_Telemetry.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 | Mod-Menu.ps1, make_telemetry.py |
| `mediapc/UI/Scenes/Anthem/A_Tombola.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_TreasureCarMenu.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_TuningOptions.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 | make_menu_logos.py |
| `mediapc/UI/Scenes/Anthem/A_UpgradeBasket.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/Scenes/Anthem/A_UserContentShowroom.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 | make_menu_logos.py |
| `mediapc/UI/Scenes/Anthem/A_WhatsNew.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 2 | rebase_darkmode.py |
| `mediapc/UI/Scenes/Anthem/A_WhatsNext.xaml` | `VCCC-DarkMode` group (all 13) | 13 | 1 | make_darkmode_mono.ps1 |
| `mediapc/UI/Scenes/Anthem/AR_OpponentLabel.xaml` | `VCCC-NameTags` group (all 3) | 3 | 3 | make_nametags.py, make_silver_extras.ps1 |

**UI zip** (1 shared paths)

| Path | Shipped by | Copies | Distinct contents | Tools naming it |
|---|---|---|---|---|
| `mediapc/UI.zip` | `VCCC-Minimap` group (all 8) | 8 | 8 | Mod-Menu.ps1, check_resources.py, make_boot_hold.py, make_convoy_toast.py, make_darkmode_dim.ps1, make_fx_minimap.py, make_loadinglogo_xaml.ps1, make_loadingscreens_xaml.ps1, make_map_hd.py, make_minimap_15.py, make_minimap_40.py, make_minimap_42.py, make_minimap_43.py, make_minimap_hidden.py, make_minimap_silver.py, make_navi_v38.py, make_navi_v39.py, make_navi_v40.py, make_navi_v41.py, make_navi_v42.py, make_navi_v43.py, make_navi_v44.py, make_navi_v45.py, make_navi_v46.py, make_skill_left.py, make_splash_xaml.py, make_tag_fx.py, set_brand.py, set_minimap_angle.py, set_minimap_arrows.py, set_minimap_roads.py, sync_minimap_textures.py, validate.py |

**audio banks** (1 shared paths)

| Path | Shipped by | Copies | Distinct contents | Tools naming it |
|---|---|---|---|---|
| `media/audio/fmodbanks/GLB_RadioPressStart.assets.bank` | `SilentStartMenu` group (all 7) | 7 | 7 | make_menu_tracks.py |

**data XML / ini** (18 shared paths)

| Path | Shipped by | Copies | Distinct contents | Tools naming it |
|---|---|---|---|---|
| `media/cars/_library/GlobalCarAttributes.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/cars/_library/SecondaryMotionSystem.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/cars/_library/ShakeBones.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/PhotoModeEffectPresets.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/physics/BreakEffects.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/physics/RaceEffectsPresence.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/physics/TireEffectsDefinitions.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/stripped/gs/instancebudget.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/tracks/brio/brio_ambience.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/tracks/brio/distanttrees/autumn_distant_tree_templates.xml` | `AtmosphereMax` group (all 3) | 3 | 2 | make_atmospheremax.py |
| `media/tracks/brio/distanttrees/spring_distant_tree_templates.xml` | `AtmosphereMax` group (all 3) | 3 | 2 | make_atmospheremax.py |
| `media/tracks/brio/distanttrees/summer_distant_tree_templates.xml` | `AtmosphereMax` group (all 3) | 3 | 2 | make_atmospheremax.py |
| `media/tracks/brio/distanttrees/winter_distant_tree_templates.xml` | `AtmosphereMax` group (all 3) | 3 | 2 | make_atmospheremax.py |
| `media/tracks/DefaultTrackSettings.xml` | `AtmosphereMax` group (all 3) | 3 | 3 | make_atmosphere_calm.py, make_atmosphere_clean.py, make_atmospheremax.py, make_atmospheremax_lite.py |
| `media/weather/Presets.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/weather/Presets_Island.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/weather/SkyZonesEffectsDefinitions.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |
| `media/weather/StormEffects.xml` | `AtmosphereMax` group (all 3) | 3 | 1 | make_atmospheremax.py |

**textures** (66 shared paths)

| Path | Shipped by | Copies | Distinct contents | Tools naming it |
|---|---|---|---|---|
| `mediapc/PostEffects/Textures/AutumnVignette.swatchbin` | `NoVignette` group (all 2) | 2 | 2 | ~make_novignette.py |
| `mediapc/PostEffects/Textures/SpringVignette.swatchbin` | `NoVignette` group (all 2) | 2 | 2 | ~make_novignette.py |
| `mediapc/PostEffects/Textures/SummerVignette.swatchbin` | `NoVignette` group (all 2) | 2 | 2 | ~make_novignette.py |
| `mediapc/PostEffects/Textures/Vignette.swatchbin` | `NoVignette` group (all 2) | 2 | 2 | make_novignette.py |
| `mediapc/PostEffects/Textures/WinterVignette.swatchbin` | `NoVignette` group (all 2) | 2 | 2 | ~make_novignette.py |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_1of1.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_1of2.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_1of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_1of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_2of2.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_2of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_2of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_3of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_3of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_4of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_1of1.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_1of2.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_1of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_1of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_2of2.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_2of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_2of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_3of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_3of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_4of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_Any.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Mini-Map_Border_Full.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_AutoDrive_NoDestination.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_AutoDrive_WithDestination.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_MapOnly.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_MapOnly_WithDestination.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_WithDestination.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/NorthIndicator.swatchbin` | `VCCC-Minimap` group (5 of 8; not Classic, NaviLink, Yesterday) | 5 | 1 | make_boot_logo.py, sync_minimap_textures.py, ~make_minimap_43.py |
| `mediapc/UI/Textures/data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin` | `VCCC-CarArrow`; `VCCC-Minimap` | 2 | 2 | make_car_arrow.py, make_map_icons_mono.py, set_minimap_arrows.py |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_1of1.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_1of2.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_1of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_1of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_2of2.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_2of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_2of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_3of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_3of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_4of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Any.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_1of1.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_1of2.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_1of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_1of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_2of2.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_2of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_2of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_3of3.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_3of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_4of4.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_Any.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Mini-Map_Border_Full.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask_AutoDrive_NoDestination.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask_AutoDrive_WithDestination.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask_MapOnly.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask_MapOnly_WithDestination.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask_WithDestination.swatchbin` | `VCCC-Minimap` group (7 of 8; not NaviLink) | 7 | 1 |  |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/NorthIndicator.swatchbin` | `VCCC-Minimap` group (5 of 8; not Classic, NaviLink, Yesterday) | 5 | 1 | make_boot_logo.py, sync_minimap_textures.py, ~make_minimap_43.py |
| `mediapc/UI/Textures/hires/data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin` | `VCCC-CarArrow`; `VCCC-Minimap` | 2 | 2 | make_car_arrow.py, make_map_icons_mono.py, set_minimap_arrows.py |

**videos** (16 shared paths)

| Path | Shipped by | Copies | Distinct contents | Tools naming it |
|---|---|---|---|---|
| `mediapc/UI/videos/discover_forte_intro.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/discover_forte_loop.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/discover_forte_outro.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/hires/discover_forte_intro.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/hires/discover_forte_loop.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/hires/discover_forte_outro.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/hires/horizon_festival_intro.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/hires/horizon_festival_loop.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/hires/horizon_festival_outro.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/hires/Loading_Spinner.bk2` | `VCCC-LoadingLogo` group (all 2) | 2 | 1 | make_loadinglogo_xaml.ps1, make_silver_extras.ps1 |
| `mediapc/UI/videos/hires/pgc3556_start_screen_01.bk2` | `VCCC-StartScreenVideo` group (all 2) | 2 | 1 | Mod-Menu.ps1 |
| `mediapc/UI/videos/horizon_festival_intro.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/horizon_festival_loop.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/horizon_festival_outro.bk2` | `VCCC-DarkMode` group (all 13) | 13 | 1 |  |
| `mediapc/UI/videos/Loading_Spinner.bk2` | `VCCC-LoadingLogo` group (all 2) | 2 | 1 | make_loadinglogo_xaml.ps1, make_silver_extras.ps1 |
| `mediapc/UI/videos/pgc3556_start_screen_01.bk2` | `VCCC-StartScreenVideo` group (all 2) | 2 | 1 | Mod-Menu.ps1 |


### 5.1 Paths shared across two different groups

| Path | Mods | Groups |
|---|---|---|
| `mediapc/UI/Resources/Anthem/Shared_TiledMenus.xaml` | `VCCC-DarkMode-Dim`, `VCCC-DarkMode-Glass`, `VCCC-DarkMode-Glass-Light`, `VCCC-DarkMode-GlassArt`, `VCCC-DarkMode-GlassArt-Chase`, `VCCC-DarkMode-Neon`, `VCCC-DarkMode-Silver`, `VCCC-DarkMode-Tint`, `VCCC-DarkMode-Tint60`, `VCCC-DarkMode-Tint75`, `VCCC-DarkMode-Tint85`, `VCCC-MonoMenus` | VCCC-DarkMode, VCCC-MonoMenus |
| `mediapc/UI/Textures/data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin` | `VCCC-CarArrow`, `VCCC-Minimap` | VCCC-CarArrow, VCCC-Minimap |
| `mediapc/UI/Textures/hires/data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin` | `VCCC-CarArrow`, `VCCC-Minimap` | VCCC-CarArrow, VCCC-Minimap |

Both cross-group overlaps involve a retired mod: `VCCC-MonoMenus` (R, O) against the Dim-derived themes, and
`VCCC-CarArrow` (R) against `VCCC-Minimap`, whose `mod.json` summary says the arrow now ships inside the minimap
(`mods/VCCC-CarArrow/mod.json`). `tools/make_car_arrow.py` line 46 writes the sheet into `VCCC-Minimap`
(`MOD = ... 'VCCC-Minimap'`). The two `ForteMapIconSheet.swatchbin` copies differ between the two mods (2 distinct
contents each).

**Layers.** No path is shipped under both `media/` and `mediapc/` by any two mods (0 pairs). (Deploy-Mod warns about that case, `scripts/Deploy-Mod.ps1` lines 76-84.)

---

## 6. The 13 `VCCC-DarkMode*` theme folders

The theme group is `VCCC-DarkMode` plus 12 versions; `VCCC-MonoMenus` (a retired stand-alone mod) is the last column
because it ships one theme file. Columns: DarkMode (base), Dim (R), Glass (RE), Glass-Light (RE), GlassArt (E),
GlassArt-Chase (E), Mono (R), Neon (RE), Silver, Tint (RE), Tint60 (RE), Tint75 (RE), Tint85 (RE). Only DarkMode,
Silver, GlassArt and GlassArt-Chase are not retired.

| Path | DarkMode | Dim | Glass | Glass-Light | GlassArt | GlassArt-Chase | Mono | Neon | Silver | Tint | Tint60 | Tint75 | Tint85 | VCCC-MonoMenus | Stock target |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `mediapc/UI/Controls/HUDAnnouncementControl.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Controls/HUDFullscreenTitleControl.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Controls/HUDInfoFeedControl.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Controls/HUDInstructionControl.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Controls/HUDMajorNotificationControl.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Controls/HUDMiniLeaderboardControl.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Controls/HUDMinorNotificationControl.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Controls/HUDProximityBlindspotControl.xaml` | A | A | A | A | A | A | - | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Controls/NotificationPopupControl.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Global_Colors.xaml` | A | B | C | C | C | D | E | F | C | C | C | C | C | - | zip entry |
| `mediapc/UI/Resources/Anthem/Global_Controls.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Global_Converters.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Global_KitParts.xaml` | A | B | C | D | E | F | G | H | I | J | K | L | M | - | zip entry |
| `mediapc/UI/Resources/Anthem/Global_Material.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Global_Theme_Default.xaml` | A | A | B | B | B | B | C | D | B | B | B | B | B | - | zip entry |
| `mediapc/UI/Resources/Anthem/Resources_SuperTombola.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Resources_Tombola.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_Bars.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_Carousel.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_CarSelect.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_CreationScreens.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_DriverList.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_EventBlueprints.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_FeaturedLiveTile.xaml` | - | A | B | C | D | D | - | E | A | F | G | H | I | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_GarageMenus.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_GridMenus.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_Leaderboard.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_Map.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_MultiplayerLobby.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_OptionsScreens.xaml` | A | A | A | A | B | B | C | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_TextMenus.xaml` | A | A | A | A | B | B | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_TiledMenus.xaml` | - | A | B | C | D | D | - | E | A | F | G | H | I | J | zip entry |
| `mediapc/UI/Resources/Anthem/Shared_Tombola.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_ActiveDeviceContentionPopup.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_AuctionListings.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_CampaignCollectionCategories.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_CampaignCollectionItemInfo.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_CampaignCollectionItems.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_CampaignCollectionRoot.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_CarFilter.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_CarSelect.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_CharacterCustomisation.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_ColorSelect.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_ColorSelectSliders.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_CreateEventlabMenu.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_DifficultyBoot.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_EstateMenu.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_FestivalPassScene.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_GarageDisplayCars.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_Hud.xaml` | A | B | B | B | A | A | C | B | A | B | B | B | B | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_LiveryLayerSelect.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_LiveryPaintSelect.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_LoadSaveEstate.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_LoadSaveLivery.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_LoadSavePhoto.xaml` | A | A | A | A | A | A | - | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_MessageBox.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_OnlineAdventureFlyerView.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_PauseMenu.xaml` | A | B | C | D | E | E | F | G | B | G | G | G | G | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_PhotoAnalysis.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_PhotoMode.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_PlayerNameSelect.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_PopupAccountMismatch.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_PopupCarAction.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_PopupGridMenuOptions.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_PopupNetworkInfo.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_PopupSaveConflict.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_PropPlacementHud.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_QuickChatPhraseSelectPopup.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_RecommendedDesigns.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_RivalsMenu.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_SelectUpgradeArea.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_SelectUpgradePart.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_SkillTree.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_SocialFeed.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_SuperTombola.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_Telemetry.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_Tombola.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_TreasureCarMenu.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_TuningOptions.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_UpgradeBasket.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_UserContentShowroom.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_WhatsNew.xaml` | A | A | A | A | A | A | B | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/Scenes/Anthem/A_WhatsNext.xaml` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | zip entry |
| `mediapc/UI/videos/discover_forte_intro.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/discover_forte_loop.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/discover_forte_outro.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/hires/discover_forte_intro.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/hires/discover_forte_loop.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/hires/discover_forte_outro.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/hires/horizon_festival_intro.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/hires/horizon_festival_loop.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/hires/horizon_festival_outro.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/horizon_festival_intro.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/horizon_festival_loop.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |
| `mediapc/UI/videos/horizon_festival_outro.bk2` | A | A | A | A | A | A | A | A | A | A | A | A | A | - | media loose |

**What every theme ships.** 91 paths are in all 13 folders; 68 of those are byte-identical in all 13. Two more
(`Controls/HUDProximityBlindspotControl.xaml`, `Scenes/Anthem/A_LoadSavePhoto.xaml`) are in every folder except Mono;
two (`Resources/Anthem/Shared_FeaturedLiveTile.xaml`, `Shared_TiledMenus.xaml`) are in the 11 folders built from Dim
and not in the base or Mono. Leaving out Mono (retired, built from an older base), the other 12 folders have the
same 93 paths in common (the base ships exactly those 93; the 11 Dim-derived folders add the two files above, 95
each), 86 of them byte-identical across all 12. The 7 that differ among those 12, with the number of distinct
versions: `Global_KitParts.xaml` 12, `A_PauseMenu.xaml` 6, `Global_Colors.xaml` 5, `Global_Theme_Default.xaml` 3,
`A_Hud.xaml` 2, `Shared_OptionsScreens.xaml` 2, `Shared_TextMenus.xaml` 2 (the last two only in GlassArt and
GlassArt-Chase). `A_Hud.xaml`'s two versions split exactly by the event-score bake (section 12). Mono differs from the
base in 22 files and lacks the two files every other theme has, so it is a copy of an older base (inferred).

**Practical rule.** A change to any of the 86 identical files is one edit in `VCCC-DarkMode` followed by a rebuild of
the chain (6.1), or the same bytes copied into the 11 other non-Mono folders. A change to one of the 7 differing files
has to go into the base and then be re-derived, because each version is a patched copy.

### 6.1 How the theme folders are built (hand-checked)

| Step | Tool | Source -> destination | Evidence |
|---|---|---|---|
| Rebase onto the current game | `tools/rebase_darkmode.py` | edits every `*.xaml` under `mods/VCCC-DarkMode/mediapc/UI` in place (3-way merge) | lines 24, 111-128 (`os.walk(MOD)`) |
| Patches on the base | `make_hud_layout.py` (L27), `make_radar.py` (L31), `make_telemetry.py` (L38, `A_Telemetry.xaml`), `make_class_colours.py` (L15, `Global_KitParts.xaml`), `make_menu_logos.py` (L23), `make_white_sliders.py` (L16), `make_darkmode_blackwhite.py` (L21), `make_carselect_rows.py` (L18, `A_CarSelect.xaml`), `make_hub_rows.py` (L19) | write into `mods/VCCC-DarkMode` only | the line numbers given |
| Dim | `tools/make_darkmode_dim.ps1` | copies `VCCC-DarkMode/mediapc` whole, then patches; pulls stock entries out of `media/UI.zip` (`Copy-StockEntry`) for the two Dim-only files | lines 26-31, 51-61 |
| Silver | `tools/make_darkmode_silver.py` | copies `VCCC-DarkMode-Dim/mediapc` | lines 27-28 |
| Neon | `tools/make_darkmode_neon.py` | copies `VCCC-DarkMode-Dim/mediapc` | lines 23-24 |
| Glass, Glass-Light, Tint, Tint60/75/85 | `tools/make_darkmode_glass.py` (`--light`, `--tinted`, `--out`) | copies `VCCC-DarkMode-Silver/mediapc` | lines 27-28, 96-117 |
| GlassArt, GlassArt-Chase | `tools/make_darkmode_glassart.py` (`--chase`) | copies `VCCC-DarkMode-Glass/mediapc` | lines 37, 270-282 |
| Mono | `tools/make_darkmode_mono.ps1` | copies `VCCC-DarkMode/mediapc` | lines 20-21, 30 |
| All theme folders at once | `tools/make_menu_nudge.py` | `glob('mods/VCCC-DarkMode*/' + Shared_TextMenus.xaml)` | lines 11, 60 |
| At install | `tools/set_event_score.py`, `Update-ScreenLayout` | the installed theme's `A_Hud.xaml` / `A_Telemetry.xaml` | section 12 |

So the order after a base change is: base patches -> Dim -> Silver and Neon -> Glass (and its `--light` / `--tinted`
runs) -> GlassArt (`--chase` too), matching the rebuild order in the project notes (hud_layout -> radar -> dim ->
silver -> glass). Files not named by any tool (for example `A_EstateMenu.xaml`, `Global_Converters.xaml`, the 12
blank festival/discover videos) reach the variants only through these whole-folder copies.

---

## 7. The 8 minimap builds, and the entries inside their `UI.zip`

Columns: Minimap (base), CarSprite (RE), Classic (R), Hidden (R), NaviLink (R), NorthUp (R), Silver (R),
Yesterday (R), and the retired stand-alone `VCCC-CarArrow`. Only `VCCC-Minimap` is not retired.

| Path | Minimap | CarSprite | Classic | Hidden | NaviLink | NorthUp | Silver | Yesterday | VCCC-CarArrow | Stock target |
|---|---|---|---|---|---|---|---|---|---|---|
| `mediapc/UI.zip` | A | B | C | D | E | F | G | H | - | whole archive |
| `mediapc/UI/Scenes/Anthem/A_NotificationLayer.xaml` | A | - | - | - | - | - | - | - | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_1of1.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_1of2.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_1of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_1of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_2of2.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_2of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_2of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_3of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_3of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_4of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_1of1.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_1of2.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_1of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_1of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_2of2.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_2of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_2of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_3of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_3of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_4of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/List_Item_Mask_Any.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Mini-Map_Border_Full.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_AutoDrive_NoDestination.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_AutoDrive_WithDestination.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_MapOnly.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_MapOnly_WithDestination.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/Minimap_OpacityMask_WithDestination.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/Anthem/HUD/ANNA/NorthIndicator.swatchbin` | A | A | - | A | - | A | A | - | - | zip entry |
| `mediapc/UI/Textures/data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin` | A | - | - | - | - | - | - | - | B | zip entry |
| `mediapc/UI/Textures/data_bound/Horizon_Map/icons/MapIcons/SeeItDriveIt/CarPackCar.swatchbin` | - | A | - | - | - | - | - | - | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_1of1.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_1of2.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_1of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_1of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_2of2.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_2of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_2of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_3of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_3of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_4of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Any.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_1of1.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_1of2.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_1of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_1of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_2of2.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_2of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_2of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_3of3.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_3of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_4of4.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/List_Item_Mask_Any.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Mini-Map_Border_Full.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask_AutoDrive_NoDestination.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask_AutoDrive_WithDestination.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask_MapOnly.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask_MapOnly_WithDestination.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/Minimap_OpacityMask_WithDestination.swatchbin` | A | A | A | A | - | A | A | A | - | zip entry |
| `mediapc/UI/Textures/HiRes/Anthem/HUD/ANNA/NorthIndicator.swatchbin` | A | A | - | A | - | A | A | - | - | zip entry |
| `mediapc/UI/Textures/HiRes/data_bound/Horizon_Map/icons/MapIcons/ForteMapIconSheet.swatchbin` | A | - | - | - | - | - | - | - | B | zip entry |
| `mediapc/UI/Textures/hires/data_bound/Horizon_Map/icons/MapIcons/SeeItDriveIt/CarPackCar.swatchbin` | - | A | - | - | - | - | - | - | - | zip entry |

Loose textures: the 57 `HUD/ANNA` textures (28 normal, 29 `HiRes`) are identical in the seven builds that ship them;
`NaviLink` ships none, so with it installed the map would draw with the stock masks and list rows (inferred from
`tools/sync_minimap_textures.py`'s docstring, which gives that reason for copying them). `NorthIndicator.swatchbin`
(the boot-screen bunny) is in five builds, matching `tools/make_boot_logo.py` line 27 (`MODS = [...]`, Classic,
NaviLink and Yesterday not in it). `List_Item_Any.swatchbin` is shipped only in the `HiRes` folder by every build; the
stock normal-resolution entry (`media/UI/Textures/Anthem.zip` : `HUD/ANNA/List_Item_Any.swatchbin`) is left as it is.
Folder case varies (`HiRes` in most builds, `hires` in CarSprite and in `VCCC-CarArrow`); the index compares paths case-insensitively, as
Windows does.

### 7.1 UI.zip entries per build

Each build ships the complete archive (455 entries, same names as stock; a `mediapc` archive replaces the whole stock
one). The table lists every entry that differs from stock in at least one build.

`mediapc/UI.zip`: stock has 455 entries; Minimap 455 entries, 22 differ; CarSprite 455 entries, 28 differ; Classic 455 entries, 18 differ; Hidden 455 entries, 28 differ; NaviLink 455 entries, 18 differ; NorthUp 455 entries, 28 differ; Silver 455 entries, 28 differ; Yesterday 455 entries, 19 differ. Added entries: 0. Missing entries: 0.

| Entry | Minimap | CarSprite | Classic | Hidden | NaviLink | NorthUp | Silver | Yesterday | Tools naming it (and VCCC-Minimap) |
|---|---|---|---|---|---|---|---|---|---|
| `Controls/HUDAnnaControl.xaml` | A | B | C | D | E | F | G | H | make_boot_hold.py, make_fx_minimap.py, make_minimap_15.py, make_minimap_silver.py, make_navi_v38.py, make_navi_v39.py, make_navi_v40.py, make_navi_v41.py, make_navi_v42.py, make_navi_v44.py, make_navi_v45.py, make_navi_v46.py, make_tag_fx.py, set_brand.py, set_minimap_angle.py, ~make_minimap_43.py |
| `Controls/HUDInfoFeedControl.xaml` | A | A | A | A | A | A | A | A | make_minimap_15.py |
| `Controls/HUDRadioControl.xaml` | A | A | A | A | A | A | A | A | make_minimap_15.py |
| `MapProfiles/MapIncludes/MapIncludeColorblindModeDefault.xml` | A | B | C | D | C | B | D | C | make_minimap_15.py, make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeHUDAnchoredItems.xml` | A | B | . | C | . | B | C | . | make_navi_v38.py, make_navi_v45.py, ~make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeHideSeek.xml` | A | . | . | . | . | . | . | . | make_navi_v45.py |
| `MapProfiles/MapIncludes/MapIncludeHudPlaygroundGames.xml` | . | A | . | A | . | A | A | . | ~make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeHudRoads.xml` | A | A | A | A | A | A | A | A | make_minimap_15.py, set_minimap_roads.py |
| `MapProfiles/MapIncludes/MapIncludeHudVehicles.xml` | A | B | C | D | E | F | D | G | make_minimap_15.py, make_navi_v38.py, make_navi_v43.py, make_navi_v45.py, set_minimap_arrows.py, ~make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeMainAmbientGameplay.xml` | . | A | . | A | . | A | A | . | ~make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeMainBucketList.xml` | . | A | . | A | . | A | A | . | ~make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeMainCampaign.xml` | . | A | . | A | . | A | A | . | ~make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeMainGenericTags.xml` | . | A | . | A | . | A | A | . | ~make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeMainRewardBoards.xml` | . | A | . | A | . | A | A | . | ~make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeMainRoads.xml` | A | A | A | A | A | A | A | A | make_minimap_15.py |
| `MapProfiles/MapIncludes/MapIncludeMainVehicles.xml` | A | B | . | B | . | B | B | B | make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeMiscActivations.xml` | . | A | . | A | . | A | A | . | ~make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeRoutes.xml` | . | A | . | A | . | A | A | . | ~make_minimap_43.py |
| `MapProfiles/MapIncludes/MapIncludeSharedResources.xml` | A | B | B | B | B | B | B | B | make_minimap_15.py, make_navi_v43.py, make_navi_v45.py, ~make_car_arrow.py |
| `MapProfiles/MapIncludes/MapIncludeTreasureHunt.xml` | . | A | . | A | . | A | A | . | ~make_minimap_43.py |
| `MapProfiles/MapProfileBrioHud.xml` | A | B | C | B | B | B | B | B | make_map_hd.py, make_minimap_15.py, set_brand.py, set_minimap_angle.py |
| `MapProfiles/MapProfileBrioPause.xml` | A | . | . | . | . | . | . | . |  |
| `Resources/Anthem/Global_Colors.xaml` | A | A | A | A | A | A | A | A | make_darkmode_dim.ps1, make_darkmode_neon.py, make_minimap_15.py |
| `Resources/Anthem/Global_Controls.xaml` | A | A | A | A | A | A | A | A | make_minimap_15.py |
| `Resources/Anthem/Shared_FeaturedLiveTile.xaml` | A | A | A | A | A | A | A | A | make_darkmode_dim.ps1, make_minimap_15.py |
| `Resources/Anthem/Shared_LoadingScreens.xaml` | A | A | A | A | A | A | A | A | make_loadinglogo_xaml.ps1, make_loadingscreens_xaml.ps1, make_minimap_15.py |
| `Resources/Anthem/Shared_RewardPreview.xaml` | A | A | A | A | A | A | A | A | make_minimap_15.py |
| `Scenes/Anthem/A_Hud.xaml` | A | A | A | A | A | A | A | A | make_minimap_15.py |
| `Scenes/Anthem/A_LiveryVinylSelect.xaml` | A | . | A | . | A | . | . | A | make_minimap_15.py, make_minimap_43.py |
| `Scenes/Anthem/A_Splash.xaml` | A | A | A | A | A | A | A | A | Mod-Menu.ps1, make_minimap_15.py, make_splash_xaml.py |
| `Scenes/Anthem/Loading.xaml` | A | A | A | A | A | A | A | A | Mod-Menu.ps1, make_loadingscreens_xaml.ps1, make_minimap_15.py |


How the base archive is produced (hand-checked): `tools/make_minimap_43.py` builds it and the later
`tools/make_navi_v38.py` ... `make_navi_v46.py`, `make_fx_minimap.py`, `make_tag_fx.py`, `make_boot_hold.py` patch the
staged `mods/VCCC-Minimap/mediapc/UI.zip` in place (for example `make_navi_v46.py` line 159 defaults to that path);
`tools/set_brand.py` writes the version tag. At install the installer rewrites it again (section 12). Variants:
`tools/make_minimap_silver.py` copies the whole `VCCC-Minimap` folder (lines 20-21); `make_minimap_hidden.py` writes
`VCCC-Minimap-Hidden/mediapc/UI.zip` (line 22); `make_car_sprite.py` targets `VCCC-Minimap-CarSprite` (line 80);
`sync_minimap_textures.py` copies the ANNA textures to NorthUp, Silver, CarSprite, Hidden, Classic (line 19). No tool
names `VCCC-Minimap-NaviLink` or `VCCC-Minimap-Yesterday` (both frozen archives). The 22 entries the base changes
include `Scenes/Anthem/A_LiveryVinylSelect.xaml`, which differs from stock by one added line
(`ItemsSource="{Binding VinylItems}"`); no file in `tools/` contains `VinylItems` (open question 2).

---

## 8. Shadowing: archive entries that a loose file in another mod replaces

The game opens a loose file under `mediapc/UI/...` instead of the matching archive entry (project notes, Process Monitor
capture of 2026-11-14; that capture had the stock `media/UI.zip`, so loose-over-`mediapc/UI.zip` is inferred to work
the same way). Every build's archive changes these entries, and another mod ships the same entry loose:

| UI.zip entry | Minimap builds that change it | Loose copy shipped by (wins per file when installed) |
|---|---|---|
| `Controls/HUDInfoFeedControl.xaml` | 8 of 8 | DarkMode, Dim, Glass, Glass-Light, GlassArt, GlassArt-Chase, Mono, Neon, Silver, Tint, Tint60, Tint75, Tint85 |
| `MapProfiles/MapProfileBrioHud.xml` | 8 of 8 | VCCC-MapHD |
| `Resources/Anthem/Global_Colors.xaml` | 8 of 8 | DarkMode, Dim, Glass, Glass-Light, GlassArt, GlassArt-Chase, Mono, Neon, Silver, Tint, Tint60, Tint75, Tint85 |
| `Resources/Anthem/Global_Controls.xaml` | 8 of 8 | DarkMode, Dim, Glass, Glass-Light, GlassArt, GlassArt-Chase, Mono, Neon, Silver, Tint, Tint60, Tint75, Tint85 |
| `Resources/Anthem/Shared_FeaturedLiveTile.xaml` | 8 of 8 | Dim, Glass, Glass-Light, GlassArt, GlassArt-Chase, Neon, Silver, Tint, Tint60, Tint75, Tint85 |
| `Resources/Anthem/Shared_LoadingScreens.xaml` | 8 of 8 | VCCC-LoadingLogo, VCCC-LoadingLogo-Silver |
| `Scenes/Anthem/A_Hud.xaml` | 8 of 8 | DarkMode, Dim, Glass, Glass-Light, GlassArt, GlassArt-Chase, Mono, Neon, Silver, Tint, Tint60, Tint75, Tint85 |
| `Scenes/Anthem/A_Splash.xaml` | 8 of 8 | VCCC-StartScreenVideo, VCCC-StartScreenVideo-NowPlaying |
| `Scenes/Anthem/Loading.xaml` | 8 of 8 | VCCC-LoadingScreens |

With the loose mod installed, the archive's copy of these 9 entries is never read (inferred, as above). How much of
the archive's edit the loose copy carries, measured on `VCCC-Minimap` against one representative loose copy (lines
added relative to stock in the archive copy, and how many of those lines appear verbatim in the loose copy):

| Entry | Loose copy compared | Lines the archive adds | Present in loose copy | Not carried |
|---|---|---|---|---|
| `Controls/HUDInfoFeedControl.xaml` | `VCCC-DarkMode` | 1 | 1 | |
| `Resources/Anthem/Global_Colors.xaml` | `VCCC-DarkMode` | 3 | 2 | `A_Color_Anna_Activated` = `#FFB277ED`; all 13 theme copies keep the stock alias to `H_Color_Primary_LightBlue` |
| `Resources/Anthem/Global_Controls.xaml` | `VCCC-DarkMode` | 1 | 1 | |
| `Resources/Anthem/Shared_FeaturedLiveTile.xaml` | `VCCC-DarkMode-Silver` | 35 | 32 | the `FeaturedLayerGroupLiveTileItem` DataTemplate line, `Margin="20,20,20,100"` and the `IDS_TileTitle_FeaturedVinylGroup` text line (Silver's copy has its own versions) |
| `Scenes/Anthem/A_Hud.xaml` | `VCCC-DarkMode` | 1 | 0 | the archive moves `HUDStatusActivation` to Left/Bottom `25,0,0,740`; DarkMode places it Right/Top `0,58,7,0` (DarkMode `A_Hud.xaml` line 94) |
| `Resources/Anthem/Shared_LoadingScreens.xaml` | `VCCC-LoadingLogo` | 24 | 16 | the archive's spinner `MediaElement` attributes (`Width`/`Height` 300, `Stretch`, `StretchDirection`, `Source`), its two opacity-mask stops and a `Margin` `10,10` setter (8 lines; LoadingLogo has its own spinner block) |
| `Scenes/Anthem/A_Splash.xaml` | `VCCC-StartScreenVideo` | 2 | 2 | |
| `Scenes/Anthem/Loading.xaml` | `VCCC-LoadingScreens` | 6 | 5 | `A_CyclingLoadingBackgrounds` decorator line |
| `MapProfiles/MapProfileBrioHud.xml` | `VCCC-MapHD` | 4 | 3 | the art layer line (alpha 90 in the working-tree archive, an install bake) |

No file in `tools/` contains `B277ED`, so the `A_Color_Anna_Activated` value comes from an older build carried in
the archive (inferred). Three loose files are generated **from** the archive copy, so an edit to that archive entry
needs these rebuilds afterwards: `Loading.xaml` (`tools/make_loadingscreens_xaml.ps1` lines 158-159, reads
`VCCC-Minimap/mediapc/UI.zip`), `Shared_LoadingScreens.xaml` (`tools/make_loadinglogo_xaml.ps1` lines 30-31) and
`A_Splash.xaml` (`tools/make_splash_xaml.py` lines 27-29). `tools/make_map_hd.py` line 46 likewise reads the minimap
archive for its `MapProfileBrioHud.xml`.

---

## 9. Small variant groups

Columns are the full folder names. Rows are every path in the group.

**`AtmosphereMax`** (AtmosphereMax, AtmosphereMax-BloomOff, AtmosphereMax-Lite)

| Path | AtmosphereMax | AtmosphereMax-BloomOff | AtmosphereMax-Lite | Stock target |
|---|---|---|---|---|
| `media/cars/_library/GlobalCarAttributes.xml` | A | A | A | media loose |
| `media/cars/_library/SecondaryMotionSystem.xml` | A | A | A | media loose |
| `media/cars/_library/ShakeBones.xml` | A | A | A | media loose |
| `media/lensflare/LensFlares.xml` | - | A | - | media loose |
| `media/PhotoModeEffectPresets.xml` | A | A | A | media loose |
| `media/physics/BreakEffects.xml` | A | A | A | media loose |
| `media/physics/RaceEffectsPresence.xml` | A | A | A | media loose |
| `media/physics/TireEffectsDefinitions.xml` | A | A | A | media loose |
| `media/stripped/gs/instancebudget.xml` | A | A | A | media loose |
| `media/tracks/brio/brio_ambience.xml` | A | A | A | media loose |
| `media/tracks/brio/distanttrees/autumn_distant_tree_templates.xml` | A | A | B | media loose |
| `media/tracks/brio/distanttrees/spring_distant_tree_templates.xml` | A | A | B | media loose |
| `media/tracks/brio/distanttrees/summer_distant_tree_templates.xml` | A | A | B | media loose |
| `media/tracks/brio/distanttrees/winter_distant_tree_templates.xml` | A | A | B | media loose |
| `media/tracks/DefaultTrackSettings.xml` | A | B | C | media loose |
| `media/weather/Presets.xml` | A | A | A | media loose |
| `media/weather/Presets_Island.xml` | A | A | A | media loose |
| `media/weather/SkyZonesEffectsDefinitions.xml` | A | A | A | media loose |
| `media/weather/StormEffects.xml` | A | A | A | media loose |

**`NoVignette`** (NoVignette, NoVignette-Soft)

| Path | NoVignette | NoVignette-Soft | Stock target |
|---|---|---|---|
| `mediapc/PostEffects/Textures/AutumnVignette.swatchbin` | A | B | zip entry |
| `mediapc/PostEffects/Textures/SpringVignette.swatchbin` | A | B | zip entry |
| `mediapc/PostEffects/Textures/SummerVignette.swatchbin` | A | B | zip entry |
| `mediapc/PostEffects/Textures/Vignette.swatchbin` | A | B | zip entry |
| `mediapc/PostEffects/Textures/WinterVignette.swatchbin` | A | B | zip entry |

**`SilentStartMenu`** (SilentStartMenu, VCCC-MenuMusic-DeadBat, VCCC-MenuMusic-EndlessSea, VCCC-MenuMusic-EvilFantasy, VCCC-MenuMusic-Opana, VCCC-MenuMusic-Phonk, VCCC-MenuMusic-Trance)

| Path | SilentStartMenu | VCCC-MenuMusic-DeadBat | VCCC-MenuMusic-EndlessSea | VCCC-MenuMusic-EvilFantasy | VCCC-MenuMusic-Opana | VCCC-MenuMusic-Phonk | VCCC-MenuMusic-Trance | Stock target |
|---|---|---|---|---|---|---|---|---|
| `media/audio/fmodbanks/GLB_RadioPressStart.assets.bank` | A | B | C | D | E | F | G | media loose |

**`VCCC-LoadingLogo`** (VCCC-LoadingLogo, VCCC-LoadingLogo-Silver)

| Path | VCCC-LoadingLogo | VCCC-LoadingLogo-Silver | Stock target |
|---|---|---|---|
| `mediapc/UI/Resources/Anthem/Shared_LoadingScreens.xaml` | A | B | zip entry |
| `mediapc/UI/videos/hires/Loading_Spinner.bk2` | A | A | media loose |
| `mediapc/UI/videos/Loading_Spinner.bk2` | A | A | media loose |

**`VCCC-NameTags`** (VCCC-NameTags, VCCC-NameTags-Box, VCCC-NameTags-Silver)

| Path | VCCC-NameTags | VCCC-NameTags-Box | VCCC-NameTags-Silver | Stock target |
|---|---|---|---|---|
| `mediapc/UI/Scenes/Anthem/AR_OpponentLabel.xaml` | A | B | C | zip entry |

**`VCCC-Speedo`** (VCCC-Speedo, VCCC-Speedo-Minimal, VCCC-Speedo-Neon)

| Path | VCCC-Speedo | VCCC-Speedo-Minimal | VCCC-Speedo-Neon | Stock target |
|---|---|---|---|---|
| `mediapc/UI/Controls/HUDSpeedometerControl.xaml` | A | B | C | zip entry |

**`VCCC-StartScreenVideo`** (VCCC-StartScreenVideo, VCCC-StartScreenVideo-NowPlaying)

| Path | VCCC-StartScreenVideo | VCCC-StartScreenVideo-NowPlaying | Stock target |
|---|---|---|---|
| `mediapc/UI/Scenes/Anthem/A_Splash.xaml` | A | B | zip entry |
| `mediapc/UI/videos/hires/pgc3556_start_screen_01.bk2` | A | A | media loose |
| `mediapc/UI/videos/pgc3556_start_screen_01.bk2` | A | A | media loose |

Notes: `AtmosphereMax-Lite` is a copy of `AtmosphereMax` with the distant-tree templates and
`DefaultTrackSettings.xml` changed (`tools/make_atmospheremax_lite.py` lines 27-28: `SRC` AtmosphereMax, `DST`
AtmosphereMax-Lite); `AtmosphereMax-BloomOff` (R, O) adds `LensFlares.xml`. The seven start-menu banks are all
different (7 distinct contents); the four song mods are built by `tools/make_menu_tracks.py` through
`tools/make_menu_bank.py` (which names the bank but no mod folder, so the grep column lists only `make_menu_tracks.py`).
`VCCC-LoadingLogo-Silver` shares both spinner videos byte for byte with `VCCC-LoadingLogo` and differs only in
`Shared_LoadingScreens.xaml`; `tools/make_silver_extras.ps1` builds it and `VCCC-NameTags-Silver` (lines 15-41).
`VCCC-StartScreenVideo-NowPlaying`'s two videos are byte-identical to `VCCC-StartScreenVideo`'s; the installer
hard-links them across (`Sync-NowPlayingVideos`, `scripts/Mod-Menu.ps1` lines 641-655).

---

## 10. Standalone mods (full file lists)

Mods that are the only member of their group (bulk mods in section 11; `VCCC-MonoMenus` and `VCCC-CarArrow` are in
the matrices of sections 6 and 7). Each line: path, size, stock target.

**`AM-DynamicPost`** (1 file, RO)

- `media/dynamicpost/Presets.xml` (8.1 KB; media loose: `media/dynamicpost/Presets.xml`); tools naming it: make_atmospheremax.py

**`BrakeHeat`** (1 file, RO)

- `mediapc/Physics/PhysicsSettings.ini` (67.1 KB; media loose: `media/Physics/PhysicsSettings.ini`)

**`FastStartup`** (2 files)

- `fastboot.ini` (1.2 KB; new)
- `version.dll` (295.0 KB; new); tools naming it: FH6.Common.ps1, Test-ModSetup.ps1

**`RosySunsets`** (6 files)

- `mediapc/colourgrades/Forte_Dawn_Soft_Highlight.lut` (256.0 KB; zip entry: `media/colourgrades.zip : Forte_Dawn_Soft_Highlight.lut`)
- `mediapc/colourgrades/Forte_Dusk_Soft_Highlight.lut` (256.0 KB; zip entry: `media/colourgrades.zip : Forte_Dusk_Soft_Highlight.lut`)
- `mediapc/colourgrades/Forte_Sunset_Soft_Highlight.lut` (256.0 KB; zip entry: `media/colourgrades.zip : Forte_Sunset_Soft_Highlight.lut`)
- `mediapc/TimeOfDay/TimeOfDay.xml` (1.7 KB; media loose: `media/TimeOfDay/TimeOfDay.xml`); tools naming it: make_atmospheremax.py, ~make_atmosphere_clean.py
- `mediapc/TimeOfDay/TimeOfDayA.xml` (207.1 KB; media loose: `media/TimeOfDay/TimeOfDayA.xml`)
- `mediapc/TimeOfDay/TimeOfDayB.xml` (171.4 KB; media loose: `media/TimeOfDay/TimeOfDayB.xml`)

**`VCCC-LoadingScreens`** (13 files)

- `mediapc/UI/Scenes/Anthem/Loading.xaml` (63.4 KB; zip entry: `media/UI.zip : Scenes/Anthem/Loading.xaml`); tools naming it: Mod-Menu.ps1, make_loadingscreens_xaml.ps1
- `mediapc/UI/videos/hires/pgc3600_loading_1.bk2` (600.8 MB; media loose: `media/UI/videos/hires/pgc3600_loading_1.bk2`); tools naming it: make_loadingscreens_xaml.ps1, ~Mod-Menu.ps1
- `mediapc/UI/videos/hires/pgc3601_loading_2.bk2` (600.8 MB; media loose: `media/UI/videos/hires/pgc3601_loading_2.bk2`)
- `mediapc/UI/videos/hires/pgc3602_loading_3.bk2` (600.8 MB; media loose: `media/UI/videos/hires/pgc3602_loading_3.bk2`)
- `mediapc/UI/videos/hires/pgc3604_loading_5.bk2` (600.8 MB; media loose: `media/UI/videos/hires/pgc3604_loading_5.bk2`)
- `mediapc/UI/videos/hires/pgc3605_loading_6.bk2` (600.7 MB; media loose: `media/UI/videos/hires/pgc3605_loading_6.bk2`)
- `mediapc/UI/videos/hires/pgc3606_loading_7.bk2` (600.8 MB; media loose: `media/UI/videos/hires/pgc3606_loading_7.bk2`)
- `mediapc/UI/videos/pgc3600_loading_1.bk2` (150.2 MB; media loose: `media/UI/videos/pgc3600_loading_1.bk2`); tools naming it: make_loadingscreens_xaml.ps1, ~Mod-Menu.ps1
- `mediapc/UI/videos/pgc3601_loading_2.bk2` (150.2 MB; media loose: `media/UI/videos/pgc3601_loading_2.bk2`)
- `mediapc/UI/videos/pgc3602_loading_3.bk2` (150.2 MB; media loose: `media/UI/videos/pgc3602_loading_3.bk2`)
- `mediapc/UI/videos/pgc3604_loading_5.bk2` (150.2 MB; media loose: `media/UI/videos/pgc3604_loading_5.bk2`)
- `mediapc/UI/videos/pgc3605_loading_6.bk2` (150.2 MB; media loose: `media/UI/videos/pgc3605_loading_6.bk2`)
- `mediapc/UI/videos/pgc3606_loading_7.bk2` (150.2 MB; media loose: `media/UI/videos/pgc3606_loading_7.bk2`)

**`VCCC-QuickMenus`** (1 file, REO)

- `mediapc/UI/Resources/Anthem/Global_Transitions.xaml` (48.9 KB; zip entry: `media/UI.zip : Resources/Anthem/Global_Transitions.xaml`); tools naming it: make_quickmenus.py

**`VCCC-SkillHUD`** (3 files)

- `mediapc/UI/Controls/HUDSkillControl.xaml` (151.4 KB; zip entry: `media/UI.zip : Controls/HUDSkillControl.xaml`); tools naming it: make_skill_left.py, make_skill_pink.py, make_skillhud.py
- `mediapc/UI/Controls/HUDSkillSongControl.xaml` (14.9 KB; zip entry: `media/UI.zip : Controls/HUDSkillSongControl.xaml`); tools naming it: ~make_skill_left.py
- `mediapc/UI/Controls/HUDSkillTokenControl.xaml` (54.6 KB; zip entry: `media/UI.zip : Controls/HUDSkillTokenControl.xaml`); tools naming it: ~make_skill_left.py

**`VCCC-Splash`** (2 files)

- `AppWindowSplash.bmp` (545.0 KB; content root: `AppWindowSplash.bmp`); tools naming it: make_splash_images.py
- `SplashScreen.png` (2.1 MB; content root: `SplashScreen.png`); tools naming it: make_splash_images.py


---

## 11. Bulk mods by folder

Every path is in `data/mod-files.tsv` (section 14). Here, one row per folder; `[hires/]` folds the `HiRes` copy into
its normal-resolution folder, and `Loc/<lang>` folds the per-language folders. None of these paths is shipped by
another mod.

**`Revolusound`** (2240 files, 190.4 MB, flags none)

| Folder | Files | Extensions | Stock target kinds | First / last name |
|---|---|---|---|---|
| `mediapc/Audio/Cars` | 1 | .xml 1 | media loose 1 | `ModularCarConfig.xml` / `ModularCarConfig.xml` |
| `mediapc/Audio` | 2 | .xml 2 | media loose 2 | `DistanceModel.xml` / `Reverb_Templates.xml` |
| `mediapc/Audio/EngineSynth` | 1255 | .xml 1163, .zip 92 | media loose 1083, new 172 | `D_I4NC_European_Truck_1_Eng.xml` / `Turbo_Turbine_SportsCar_Tbo.xml` |
| `mediapc/Audio/FMODBanks` | 269 | .bank 269 | media loose 199, new 70 | `BOV_Buggy_Large.assets.bank` / `Limiter_Vintage.bank` |
| `mediapc/Audio/ModularCars` | 710 | .xml 710 | media loose 710 | `343_Warthog_15-Engine.xml` / `ZEN_TSRS_19-Engine.xml` |
| `(root)` | 3 | .fmod-banks 1, .dll 1, .xml 1 | new 3 | `revolusound.fmod-banks` / `zipmanifest.user.xml` |

**`VCCC-MapHD`** (1025 files, 512.1 MB, flags REO)

| Folder | Files | Extensions | Stock target kinds | First / last name |
|---|---|---|---|---|
| `mediapc/UI/MapProfiles` | 1 | .xml 1 | zip entry 1 | `MapProfileBrioHud.xml` / `MapProfileBrioHud.xml` |
| `mediapc/UI/Textures/Data_Bound/Map_Brio_Autumn` | 256 | .swatchbin 256 | new entry 256 | `4-0-0.swatchbin` / `4-9-9.swatchbin` |
| `mediapc/UI/Textures/Data_Bound/Map_Brio_Spring` | 256 | .swatchbin 256 | new entry 256 | `4-0-0.swatchbin` / `4-9-9.swatchbin` |
| `mediapc/UI/Textures/Data_Bound/Map_Brio_Summer` | 256 | .swatchbin 256 | new entry 256 | `4-0-0.swatchbin` / `4-9-9.swatchbin` |
| `mediapc/UI/Textures/Data_Bound/Map_Brio_Winter` | 256 | .swatchbin 256 | new entry 256 | `4-0-0.swatchbin` / `4-9-9.swatchbin` |

**`VCCC-MapIcons-Mono`** (940 files, 89.2 MB, flags RE)

| Folder | Files | Extensions | Stock target kinds | First / last name |
|---|---|---|---|---|
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons` (2 folders) | 78 | .swatchbin 78 | zip entry 78 | `Appendage_EventLab.swatchbin` / `wristband_objective.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/CampaignObjective` (2 folders) | 18 | .swatchbin 18 | zip entry 18 | `asphalt_finish.swatchbin` / `touge_finish.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/CommunityGiftEvents` (2 folders) | 4 | .swatchbin 4 | zip entry 4 | `Icon_Gift_SecretSanta.swatchbin` / `Icon_Market_SecretSanta.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/FestivalSites` (2 folders) | 4 | .swatchbin 4 | zip entry 4 | `Icon_HorizonFestival_LegendIsland.swatchbin` / `Icon_HorizonFestival_Main.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/Finales` (2 folders) | 36 | .swatchbin 36 | zip entry 36 | `Icon_Finale_Astra.swatchbin` / `Icon_Finale_Titan_Tritanopia.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/HideSeek` (2 folders) | 8 | .swatchbin 8 | zip entry 8 | `event_brand.swatchbin` / `seeker_icon.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/HorizonLife` (2 folders) | 24 | .swatchbin 24 | zip entry 24 | `Icon_DragEvent.swatchbin` / `Icon_Time_Attack_Seasonal.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/HorizonStories` (2 folders) | 32 | .swatchbin 32 | zip entry 32 | `Advertising_Job.swatchbin` / `job_dropoff.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/HorizonStories/Choices` (2 folders) | 6 | .swatchbin 6 | zip entry 6 | `Appendage_Choice1_Icon.swatchbin` / `Appendage_Choice_Background.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/Landmarks` (2 folders) | 136 | .swatchbin 136 | zip entry 136 | `landmark_biome_akihabara.swatchbin` / `landmark_town_yoshinoyama.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/Loc/<lang>` (50 folders) | 350 | .swatchbin 350 | zip entry 350 | `Icon_Air_Loc.swatchbin` / `Icon_Wreckage_Loc.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/Milestones` (2 folders) | 18 | .swatchbin 18 | zip entry 18 | `Icon_Milestone_InitialDrive.swatchbin` / `Icon_Milestone_Legend_Seasonal.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/PhotoChallenges` (2 folders) | 4 | .swatchbin 4 | zip entry 4 | `Photo_Radius_Icon.swatchbin` / `Photo_Radius_Mask.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/PlayerHouse` (2 folders) | 12 | .swatchbin 12 | zip entry 12 | `Icon_Estate_Default.swatchbin` / `Icon_PlayerHouse_Owned.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/PlaygroundGames` (2 folders) | 6 | .swatchbin 6 | zip entry 6 | `Icon_PlaygroundGames_Seasonal.swatchbin` / `Icon_PlaygroundGames_default.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/PRStunts` (2 folders) | 54 | .swatchbin 54 | zip entry 54 | `Icon_PRStunt_DangerSign_EvolvingWorld.swatchbin` / `Icon_PRStunt_Trailblazer_Seasonal.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/RaceEvents` (2 folders) | 72 | .swatchbin 72 | zip entry 72 | `Icon_RaceEvents_Asphalt_Circuit_EvolvingWorld.swatchbin` / `Icon_RaceEvents_Trial_Inactive.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/Rush` (2 folders) | 30 | .swatchbin 30 | zip entry 30 | `Icon_Rush_Docks.swatchbin` / `Icon_Rush_Ski_Seasonal.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/SeeItDriveIt` (2 folders) | 12 | .swatchbin 12 | zip entry 12 | `AftermarketCar.swatchbin` / `UpsellCar.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/Showcases` (2 folders) | 20 | .swatchbin 20 | zip entry 20 | `Icon_Showcase_Mech.swatchbin` / `Icon_Showcase_Planes_Seasonal.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/Super7` (2 folders) | 8 | .swatchbin 8 | zip entry 8 | `Community_Challenge_Radius_Mask.swatchbin` / `Icon_Super7_ChallengeCard.swatchbin` |
| `mediapc/UI/Textures/[hires/]data_bound/Horizon_Map/icons/MapIcons/TreasureHunt` (2 folders) | 8 | .swatchbin 8 | zip entry 8 | `Icon_Treasure_Collected.swatchbin` / `Icon_Treasure_Radius_Mask.swatchbin` |


`Revolusound`'s 245 `new` paths (of the 247 in section 1; the other 2 are `FastStartup`'s) are 172 EngineSynth files and 70 FMOD banks with no stock counterpart, plus its three
root files (`wevtapi.dll`, `zipmanifest.user.xml`, `revolusound.fmod-banks`). Its audio sits under `mediapc/Audio`,
a layer the game does not read for car audio on its own; the pack's loader DLL mounts it (`mod.json`
`"ownZipLoader": true`; `cut-content-data.md` "What the game actually reads"). `VCCC-MapHD` adds 1,024 entries that no stock archive
has (`new entry` in `media/UI/Textures/Data_Bound/Map_Brio_<Season>.zip`, level 4 = 16 x 16 tiles per season) and
replaces `MapProfiles/MapProfileBrioHud.xml` loose (section 8). `VCCC-MapIcons-Mono` replaces 470 icon entries twice
(normal and `HiRes`); `ForteMapIconSheet.swatchbin` and `SeeItDriveIt/CarPackCar.swatchbin` are not among them (the
first belongs to `VCCC-Minimap`, the second to `VCCC-Minimap-CarSprite`).

---

## 12. Files the installer rewrites at install time

`scripts/Mod-Menu.ps1` bakes per-PC settings into files inside `mods/` right before a mod is installed
(`Update-AllBakes`, lines 668-675), and only for the repository's own `mods` folder. These files therefore differ
between PCs and between the committed and the installed state.

| Function (line) | Mods | File(s) rewritten | How |
|---|---|---|---|
| `Update-LoadingXaml` / `Update-LoadingTips` (625-629, 799-803) | `VCCC-LoadingScreens` | `mediapc/UI/Scenes/Anthem/Loading.xaml` | `tools/make_loadingscreens_xaml.ps1 -Lang <code>` (tips in the menu language) |
| `Step-LoadingTheme` (841-) | `VCCC-LoadingScreens` | the six `pgc36xx_loading_*.bk2` pairs (hard links) and `mod.json` `slots` / `theme` | `tools/stage_theme.ps1` |
| `Update-NowPlaying` (676-682), `Sync-NowPlayingVideos` (641-655) | `VCCC-StartScreenVideo-NowPlaying` | `A_Splash.xaml`; both start-screen videos linked from `VCCC-StartScreenVideo` | `tools/make_splash_xaml.py --now-playing` |
| `Update-ScreenLayout` (705-722) | every `VCCC-DarkMode` group member | `A_Telemetry.xaml`: the `TranslateTransform X` marked `vibeLiNK telemetry: shift` (values `$Screens`, line 695) | regex replace in the script |
| `Update-ScreenLayout` (705-722) | `VCCC-Minimap` | `A_NotificationLayer.xaml`: the `Margin` after the `vibeLiNK toast:` comment (`$ToastPos`, line 698) | regex replace |
| `Update-MinimapAngle` (750-764) | `VCCC-Minimap` | `mediapc/UI.zip` (`Controls/HUDAnnaControl.xaml` elevation, `MapProfiles/MapProfileBrioHud.xml` art alpha, `MapIncludes/MapIncludeHudRoads.xml` widths, `MapIncludes/MapIncludeHudVehicles.xml` scales) and both loose `ForteMapIconSheet.swatchbin` | `tools/set_minimap_angle.py`, `set_minimap_roads.py`, `set_minimap_arrows.py` (each repacks with `fzip_repack.py`) |
| `Update-Fx` (779-784; groups line 768) | `VCCC-Minimap`, `VCCC-SkillHUD`, `VCCC-Speedo`, `VCCC-DarkMode` groups | any file holding `VCCC_FX_*` keys; today only `Controls/HUDAnnaControl.xaml` inside `VCCC-Minimap`'s `UI.zip` (no loose file in `mods/` contains the key; the other seven minimap archives do not either) | `tools/set_fx.py` |
| `Update-EventScore` (794-798) | every `VCCC-DarkMode` group member | `A_Hud.xaml` | `tools/set_event_score.py` (docstring, file line 4: "every theme ships one") |

`tools/set_brand.py` refuses to stamp an archive that still carries an angle, road or arrow bake (its docstring),
which keeps the per-PC values out of commits.

---

## 13. Gitignored payloads (rebuilt or copied locally)

4285 of 5978 deployable files match an ignore rule; 0 of those are tracked anyway; 0 deployable files are neither tracked nor ignored. Everything Git ignores is a payload; every other deployable file is tracked.

| Mod | .gitignore rule (line, pattern) | Files | Size | Extensions |
|---|---|---|---|---|
| `AM-DynamicPost` | `.gitignore:25 mods/AM-DynamicPost/media/` | 1 | 8.1 KB | .xml 1 |
| `AtmosphereMax` | `.gitignore:23 mods/AtmosphereMax/media/` | 18 | 692.1 KB | .xml 18 |
| `AtmosphereMax-BloomOff` | `.gitignore:24 mods/AtmosphereMax-BloomOff/media/` | 19 | 867.1 KB | .xml 19 |
| `AtmosphereMax-Lite` | `.gitignore:29 mods/AtmosphereMax-Lite/media/` | 18 | 692.1 KB | .xml 18 |
| `BrakeHeat` | `.gitignore:22 mods/BrakeHeat/mediapc/` | 1 | 67.1 KB | .ini 1 |
| `Revolusound` | `.gitignore:26 mods/Revolusound*/*` | 2240 | 190.4 MB | .xml 1877, .zip 92, .bank 269, .fmod-banks 1, .dll 1 |
| `VCCC-LoadingScreens` | `.gitignore:19 mods/VCCC-LoadingScreens/**/*.bk2` | 12 | 4.4 GB | .bk2 12 |
| `VCCC-MapHD` | `.gitignore:42 mods/VCCC-MapHD/**/*.swatchbin` | 1024 | 512.1 MB | .swatchbin 1024 |
| `VCCC-MapIcons-Mono` | `.gitignore:47 mods/VCCC-MapIcons-Mono/mediapc/` | 940 | 89.2 MB | .swatchbin 940 |
| `VCCC-MenuMusic-DeadBat` | `.gitignore:48 mods/VCCC-MenuMusic-*/media/` | 1 | 52.4 MB | .bank 1 |
| `VCCC-MenuMusic-EndlessSea` | `.gitignore:48 mods/VCCC-MenuMusic-*/media/` | 1 | 41.5 MB | .bank 1 |
| `VCCC-MenuMusic-EvilFantasy` | `.gitignore:48 mods/VCCC-MenuMusic-*/media/` | 1 | 29.3 MB | .bank 1 |
| `VCCC-MenuMusic-Opana` | `.gitignore:48 mods/VCCC-MenuMusic-*/media/` | 1 | 47.0 MB | .bank 1 |
| `VCCC-MenuMusic-Phonk` | `.gitignore:48 mods/VCCC-MenuMusic-*/media/` | 1 | 40.2 MB | .bank 1 |
| `VCCC-MenuMusic-Trance` | `.gitignore:48 mods/VCCC-MenuMusic-*/media/` | 1 | 40.0 MB | .bank 1 |
| `VCCC-Splash` | `.gitignore:35 mods/VCCC-Splash/*.bmp` | 1 | 545.0 KB | .bmp 1 |
| `VCCC-Splash` | `.gitignore:34 mods/VCCC-Splash/*.png` | 1 | 2.1 MB | .png 1 |
| `VCCC-StartScreenVideo` | `.gitignore:17 mods/VCCC-StartScreenVideo/**/*.bk2` | 2 | 751.0 MB | .bk2 2 |
| `VCCC-StartScreenVideo-NowPlaying` | `.gitignore:18 mods/VCCC-StartScreenVideo-NowPlaying/**/*.bk2` | 2 | 751.0 MB | .bk2 2 |

Where each ignored payload comes from:

| Payload | Built or copied by | Notes |
|---|---|---|
| `AtmosphereMax/media`, `AtmosphereMax-BloomOff/media`, `AM-DynamicPost/media` | `tools/make_atmospheremax.py` (outputs dict, lines 700-753) | rebased from the third-party archive onto current stock |
| `AtmosphereMax-Lite/media` | `tools/make_atmospheremax_lite.py` (copies AtmosphereMax, lines 27-28) | `make_atmosphere_calm.py` and `make_atmosphere_clean.py` then patch both AtmosphereMax and Lite |
| `BrakeHeat/mediapc` | none (third-party file; mod retired) | |
| `Revolusound/*` | none (third-party pack copied in as shipped) | `.gitignore` line 21 keeps third-party payloads out of Git; the pack's licence also forbids redistribution (project notes) |
| `VCCC-LoadingScreens/**/*.bk2` | `tools/stage_theme.ps1` (hard links from rendered theme output; renders by `tools/render_theme.ps1`) | 12 files, 4.4 GB |
| `VCCC-StartScreenVideo/**/*.bk2` | `tools/encode_welcome.ps1` writes to an output folder; placed in the mod by hand (inferred) | |
| `VCCC-StartScreenVideo-NowPlaying/**/*.bk2` | installer `Sync-NowPlayingVideos` (hard links from StartScreenVideo) | byte-identical copies |
| `VCCC-MapHD/**/*.swatchbin` | `tools/make_map_hd.py` (lines 43-44) | mod retired |
| `VCCC-MapIcons-Mono/mediapc` | `tools/make_map_icons_mono.py` (line 26) | mod retired |
| `VCCC-MenuMusic-DeadBat`, `-EndlessSea`, `-EvilFantasy`, `-Opana` | `tools/make_menu_tracks.py` -> `tools/make_menu_bank.py` from local audio files | one bank per song |
| `VCCC-MenuMusic-Phonk`, `-Trance` | `tools/make_phonk.py` / `tools/make_synth.py` -> `make_menu_bank.py` | retired |
| `VCCC-Splash/*.png`, `*.bmp` | `tools/make_splash_images.py` (line 19) | |

Tracked even though large or derived: `SilentStartMenu`'s bank (4.3 MB), every minimap `UI.zip`, all theme XAML and
the 12 blank videos in each theme folder.

---

## 14. Data file

[data/mod-files.tsv](data/mod-files.tsv): one row per deployable file (5,978 rows). Columns: `mod`, `path`
(relative to `Content`), `size` (bytes), `area` (section 4), `mods_shipping_path` (how many mods ship the same path,
case-insensitive), `stock_target_kind` and `stock_target` (section 1; for `zip entry` the archive and entry name),
`gitignored` (1 when an ignore rule matches).

---

## 15. Regenerating

```
python -I notes/knowledge/scripts/modfiles.py --out work/knowledge_x/mod-files ^
    --template notes/knowledge/scripts/mod-file-matrix.template.md --doc work/knowledge_x/mod-files/mod-file-matrix.md
```

The script reads `mods/` and the stock archives (read-only), writes `data.json`, `mod-files.tsv` and
`fragments.md` into `--out`, and fills every double-brace placeholder in the template. Copy `mod-file-matrix.md` and
`mod-files.tsv` into `notes/knowledge/` and `notes/knowledge/data/` after checking the diff. Hand-written parts that
quote numbers (sections 6, 7, 8, 11, 12 and 13 prose) need a re-read when the counts move. The numbers in section 8's
second table come from a line diff (stock vs archive copy vs loose copy) that is not part of the script.

---

## 16. Fact-check notes and open questions

Second pass, done after the tables were generated:

1. Deployable counts: `Get-ModFiles` (PowerShell, `scripts/FH6.Common.ps1`) run on all 56 folders gave the same
   count per folder as the script, 5,978 in total.
2. Git: `git ls-files mods` lists 1,693 deployable files (excluding `README.md`, `mod.json`, `profiles.json`,
   `.gitkeep`) = 5,978 - 4,285 ignored. No ignored file is tracked and no deployable file is untracked-but-not-ignored.
3. `VCCC-Minimap`'s archive vs stock with `tools/fzip_compare.py`: 455 vs 455 entries, same order, 22 with different
   content, the same 22 names as section 7.1.
4. Corrected during the pass: the first run fed paths to `git check-ignore` with Windows line endings and matched
   almost nothing; the script now uses `-z`. The stock-target lookup first stopped at `media/UI.zip` for HiRes and
   `Data_Bound` textures; it now tries the deepest archive first (so `HiRes/Anthem/...` maps to
   `media/UI/Textures/HiRes/Anthem.zip`). Root files that exist in the game folder but are not in the package list
   (installed mod files) are counted as `new`, not stock.
5. The group matrices leave the tool column out (it is in section 5 and 10). For `mediapc/UI.zip` the grep finds 33
   tools (corrected from 34 in the third pass; the section 5 row lists 33), because most minimap tools name the archive they patch; 7.1 has the hand-checked chain instead.
6. Section 6's statistics (91 / 68 / 93 / 86 and the 7 differing files) and section 8's line counts were recomputed
   from the files with separate one-off scripts and agree with the matrices (except the `Shared_LoadingScreens.xaml`
   row, corrected in the third pass, section 17).

Open questions:

1. Loose `mediapc/UI/...` over a `mediapc/UI.zip` entry: the per-file override was captured with the stock archive;
   with both a `mediapc` archive and a loose file present it is inferred, not captured. If it did not hold, the
   minimap's 9 shadowed entries (section 8) would win over DarkMode, LoadingLogo, LoadingScreens, StartScreenVideo and
   MapHD.
2. `A_LiveryVinylSelect.xaml` in `VCCC-Minimap`'s archive has one line more than stock
   (`ItemsSource="{Binding VinylItems}"`); no tool in `tools/` writes it, and `make_minimap_43.py` line 1063 lists the
   file in `STOCK_AGAIN` (meant to restore stock). Which step added the line is unknown.
3. `A_Color_Anna_Activated` (`#FFB277ED`) in the minimap archive is overridden by every theme's `Global_Colors.xaml`
   when a theme is installed (section 8); whether the minimap relies on that colour is not checked here.
4. `VCCC-Minimap-NaviLink` ships no ANNA textures; whether that build was meant to rely on another build's loose
   textures is unknown (it is retired).

---

## 17. Fact-check notes (third pass)

A skeptical re-check on 2026-11-21 against the same working tree (`VERSION` 4.8, the same uncommitted files as in
the header), with scripts written separately from `modfiles.py` (walk of `mods/` with the `Get-ModFiles` rule,
SHA-256 per file, CRC-32 and size per archive entry, `git check-ignore -z`, `difflib` / `git diff --no-index` line
diffs), plus `Get-ModFiles` itself in PowerShell. 37 claims checked.

Confirmed as written: the section 1 totals (56 folders, 5,978 files, 4,427 distinct paths, 189 shared, 4,285
ignored, 0 hidden; `Get-ModFiles` in PowerShell also gives 5,978), the stock-target counts (2,049 / 1,105 / 1,024 /
247 / 2), the section 4 area table, the 35 / 21 README split, all 56 rows of section 2 (title, group, category,
order, flags, file count, size from each `mod.json` and the files), all 189 rows of section 5 (copies and distinct
contents), all 95 letter rows of section 6, all 31 rows of the 7.1 entry matrix (CRC-32 and size against stock
`media/UI.zip`: 455 entries, file date 2026-11-03, same entry order in all eight builds, per-build differ counts 22 /
28 / 18 / 28 / 18 / 28 / 28 / 19), the theme statistics (91 / 68 / 93 / 86, the seven differing files and their
version counts, Mono differing from the base in 22 files and lacking the two named files), the event-score marker in
exactly the four named `A_Hud.xaml` copies, `a="90"` on line 106 of the archive's `MapProfileBrioHud.xml`, the
one-line `A_LiveryVinylSelect.xaml` difference (331 vs 332 lines), no `B277ED` and no `VinylItems` in `tools/`, the
stock `H_Color_Primary_LightBlue` alias in all 13 theme `Global_Colors.xaml`, DarkMode `A_Hud.xaml` line 94, every
tool and script line reference in sections 1, 3, 6.1, 7, 8, 9 and 13, the `.gitignore` line numbers (as reported by
`git check-ignore -v`; for Phonk and Trance lines 30-31 also match, line 48 is the deciding one), 141 tool and
script files, 470 MapIcons entries per resolution in `VCCC-MapIcons-Mono` (the stock `Horizon_Map.zip` has 472 per
resolution; `ForteMapIconSheet` and `SeeItDriveIt/CarPackCar` are the two left out), the 16 x 16 level-4 tiles of
`VCCC-MapHD` (indices 0-15), `VCCC_FX_` keys only in `VCCC-Minimap`'s `Controls/HUDAnnaControl.xaml`, 0 media /
mediapc layer pairs, and 1,693 tracked deployable files.

Corrected in place:

1. Section 11: `Revolusound` has 245 `new` paths (172 + 70 + 3), not 247; 247 is the all-mod total, which also
   counts `FastStartup`'s two root files.
2. Section 8: `Shared_LoadingScreens.xaml` adds 24 lines over stock in the archive, 16 of them present in the
   `VCCC-LoadingLogo` copy (was 23 / 15; `difflib` and all four `git diff` algorithms give 24). The "Not carried"
   cells for that row and for `Shared_FeaturedLiveTile.xaml` were empty and now name the missing lines.
3. Section 12: `Update-ScreenLayout` ends at line 722 (was 724) and `Update-MinimapAngle` at 764 (was 766) in
   `scripts/Mod-Menu.ps1`; the `set_event_score.py` quote is on file line 4 (was "docstring line 3").
4. Section 16 item 5: the `mediapc/UI.zip` text search matches 33 tools, not 34 (the section 5 row lists 33).
5. Section 6: the 12 non-Mono theme folders share 93 paths; only the base ships exactly those 93, the 11 Dim-derived
   folders ship 95 (wording fixed).
6. Section 7: `hires` lower case is used by `VCCC-CarArrow` as well as `VCCC-Minimap-CarSprite`.

Not re-checked: that the loose-over-`mediapc/UI.zip` override works in game (open question 1, unverified), and the
source of the `VCCC-StartScreenVideo` videos (marked inferred in section 13).
