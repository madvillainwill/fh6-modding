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

---

## 1. Method and definitions

**Deployable file.** `Get-ModFiles` in `scripts/FH6.Common.ps1` (lines 257-273): every file in the mod folder except
`README.md`, `mod.json`, `.gitkeep` and anything hidden (a hidden file, or any file under a hidden folder). The
generator applies the same rule; a second pass ran `Get-ModFiles` itself on all 56 folders and got the same count for
every folder (section 16).

**Totals.** {{TOTALS}}.

**Stock target** (what the file replaces in the game), worked out per path from the stock files, read-only:

| Kind | Meaning |
|---|---|
| `zip entry` | `mediapc/<X>/<entry>` where `media/<X>.zip` holds `<entry>` (the zip-to-folder rule in `packaging.md`): a loose per-file override of one archive entry |
| `media loose` | the same relative path exists loose under `media/` and is in the Xbox package list (`Content/layout_*.xml`, parsed the way `Get-PackageFiles` in `FH6.Common.ps1` lines 354-379 does). For a `media/...` mod path this is the file Deploy-Mod replaces in place; for a `mediapc/...` path it is the stock copy the override shadows |
| `whole archive` | `mediapc/UI.zip`: a same-named archive replaces all of `media/UI.zip` (project notes, 2026-11-14 capture; `packaging.md`) |
| `new entry` | under the folder of an existing stock archive, but that archive has no such entry (VCCC-MapHD's level-4 map tiles) |
| `content root` | a package file in the `Content` root (VCCC-Splash's two splash images) |
| `new` | no stock counterpart: not in the package list, not an archive entry |

Counts over the {{TOTALS_PATHS}}: {{TARGETS}} (the one `mediapc/UI.zip` path is counted as `media loose` here).

**Matrix cells.** In the per-group matrices each column is one mod; a letter is the file's content (SHA-256): the
same letter in one row means byte-identical copies, `-` means that mod does not ship the path. Letters restart per
row. In the UI.zip entry matrix (section 7) `.` means the entry equals stock (CRC-32 and size).

**Flags.** R = `"retired": true` (hidden from the installer once uninstalled), E = `"experimental": true`,
O = `"optIn": true` (skipped by "install all"), all from each `mod.json`.

**Tools naming it.** Files in `tools/*.py`, `tools/*.ps1` and `scripts/*.ps1` ({{SRCS}} files) whose text contains the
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

{{MOD_TABLE}}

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

{{GROUPS}}

"Paths every version ships" is the intersection. The minimap group's intersection is 1 (`mediapc/UI.zip`) because
`VCCC-Minimap-NaviLink` ships only the archive and `VCCC-Minimap` alone ships `A_NotificationLayer.xaml`.

---

## 4. Areas

Area is decided from the path: `UI loose XAML` = `mediapc/UI/**/*.xaml`; `UI loose map profile` =
`mediapc/UI/MapProfiles/*.xml`; `UI zip` = archives under `mediapc/UI`; `textures` = `*.swatchbin`; `videos` =
`*.bk2`; `audio banks` = `*.bank`; `audio data` = other files under an `Audio` folder (car XML, EngineSynth zips);
`colour grades` = `*.lut`; `data XML / ini` = other `*.xml` / `*.ini`; `root` = files in the `Content` root (DLLs,
loader files, splash images).

{{AREA_SUMMARY}}

Nothing in the root area is shared: the only DLLs are `FastStartup/version.dll` and `Revolusound/wevtapi.dll`, each
shipped by one mod. No audio data file, colour grade or loose map profile is shared either.

---

## 5. Inverted index: every path shipped by more than one mod

One row per path (189). "Shipped by" names the variant group when most of it ships the path (all of it, or "N of M;
not X"); "Distinct contents" counts different SHA-256 values among the copies, so `13 / 1` is thirteen identical
copies and `13 / 13` is thirteen different files. An edit to a path with 1 distinct content can be copied byte for
byte to every listed mod; any other count means each copy carries its own changes and must be edited (or rebuilt)
separately. Per-mod letters are in sections 6, 7 and 9.

{{INVERTED}}

### 5.1 Paths shared across two different groups

{{CROSS}}

Both cross-group overlaps involve a retired mod: `VCCC-MonoMenus` (R, O) against the Dim-derived themes, and
`VCCC-CarArrow` (R) against `VCCC-Minimap`, whose `mod.json` summary says the arrow now ships inside the minimap
(`mods/VCCC-CarArrow/mod.json`). `tools/make_car_arrow.py` line 46 writes the sheet into `VCCC-Minimap`
(`MOD = ... 'VCCC-Minimap'`). The two `ForteMapIconSheet.swatchbin` copies differ between the two mods (2 distinct
contents each).

**Layers.** {{LAYERS}} (Deploy-Mod warns about that case, `scripts/Deploy-Mod.ps1` lines 76-84.)

---

## 6. The 13 `VCCC-DarkMode*` theme folders

The theme group is `VCCC-DarkMode` plus 12 versions; `VCCC-MonoMenus` (a retired stand-alone mod) is the last column
because it ships one theme file. Columns: DarkMode (base), Dim (R), Glass (RE), Glass-Light (RE), GlassArt (E),
GlassArt-Chase (E), Mono (R), Neon (RE), Silver, Tint (RE), Tint60 (RE), Tint75 (RE), Tint85 (RE). Only DarkMode,
Silver, GlassArt and GlassArt-Chase are not retired.

{{MATRIX_DARKMODE}}

**What every theme ships.** 91 paths are in all 13 folders; 68 of those are byte-identical in all 13. Two more
(`Controls/HUDProximityBlindspotControl.xaml`, `Scenes/Anthem/A_LoadSavePhoto.xaml`) are in every folder except Mono;
two (`Resources/Anthem/Shared_FeaturedLiveTile.xaml`, `Shared_TiledMenus.xaml`) are in the 11 folders built from Dim
and not in the base or Mono. Leaving out Mono (retired, built from an older base), the other 12 folders all ship the
same 93 paths, 86 of them byte-identical across all 12. The 7 that differ among those 12, with the number of distinct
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

{{MATRIX_MINIMAP}}

Loose textures: the 57 `HUD/ANNA` textures (28 normal, 29 `HiRes`) are identical in the seven builds that ship them;
`NaviLink` ships none, so with it installed the map would draw with the stock masks and list rows (inferred from
`tools/sync_minimap_textures.py`'s docstring, which gives that reason for copying them). `NorthIndicator.swatchbin`
(the boot-screen bunny) is in five builds, matching `tools/make_boot_logo.py` line 27 (`MODS = [...]`, Classic,
NaviLink and Yesterday not in it). `List_Item_Any.swatchbin` is shipped only in the `HiRes` folder by every build; the
stock normal-resolution entry (`media/UI/Textures/Anthem.zip` : `HUD/ANNA/List_Item_Any.swatchbin`) is left as it is.
Folder case varies (`HiRes` in most builds, `hires` in CarSprite); the index compares paths case-insensitively, as
Windows does.

### 7.1 UI.zip entries per build

Each build ships the complete archive (455 entries, same names as stock; a `mediapc` archive replaces the whole stock
one). The table lists every entry that differs from stock in at least one build.

{{ZIP_MATRIX}}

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

{{SHADOW}}

With the loose mod installed, the archive's copy of these 9 entries is never read (inferred, as above). How much of
the archive's edit the loose copy carries, measured on `VCCC-Minimap` against one representative loose copy (lines
added relative to stock in the archive copy, and how many of those lines appear verbatim in the loose copy):

| Entry | Loose copy compared | Lines the archive adds | Present in loose copy | Not carried |
|---|---|---|---|---|
| `Controls/HUDInfoFeedControl.xaml` | `VCCC-DarkMode` | 1 | 1 | |
| `Resources/Anthem/Global_Colors.xaml` | `VCCC-DarkMode` | 3 | 2 | `A_Color_Anna_Activated` = `#FFB277ED`; all 13 theme copies keep the stock alias to `H_Color_Primary_LightBlue` |
| `Resources/Anthem/Global_Controls.xaml` | `VCCC-DarkMode` | 1 | 1 | |
| `Resources/Anthem/Shared_FeaturedLiveTile.xaml` | `VCCC-DarkMode-Silver` | 35 | 32 | |
| `Scenes/Anthem/A_Hud.xaml` | `VCCC-DarkMode` | 1 | 0 | the archive moves `HUDStatusActivation` to Left/Bottom `25,0,0,740`; DarkMode places it Right/Top `0,58,7,0` (DarkMode `A_Hud.xaml` line 94) |
| `Resources/Anthem/Shared_LoadingScreens.xaml` | `VCCC-LoadingLogo` | 23 | 15 | |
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

{{MATRIX_SMALL}}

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

{{STANDALONE}}

---

## 11. Bulk mods by folder

Every path is in `data/mod-files.tsv` (section 14). Here, one row per folder; `[hires/]` folds the `HiRes` copy into
its normal-resolution folder, and `Loc/<lang>` folds the per-language folders. None of these paths is shipped by
another mod.

{{BIG}}

`Revolusound`'s 247 `new` paths are 172 EngineSynth files and 70 FMOD banks with no stock counterpart, plus its three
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
| `Update-ScreenLayout` (705-724) | every `VCCC-DarkMode` group member | `A_Telemetry.xaml`: the `TranslateTransform X` marked `vibeLiNK telemetry: shift` (values `$Screens`, line 695) | regex replace in the script |
| `Update-ScreenLayout` (705-724) | `VCCC-Minimap` | `A_NotificationLayer.xaml`: the `Margin` after the `vibeLiNK toast:` comment (`$ToastPos`, line 698) | regex replace |
| `Update-MinimapAngle` (750-766) | `VCCC-Minimap` | `mediapc/UI.zip` (`Controls/HUDAnnaControl.xaml` elevation, `MapProfiles/MapProfileBrioHud.xml` art alpha, `MapIncludes/MapIncludeHudRoads.xml` widths, `MapIncludes/MapIncludeHudVehicles.xml` scales) and both loose `ForteMapIconSheet.swatchbin` | `tools/set_minimap_angle.py`, `set_minimap_roads.py`, `set_minimap_arrows.py` (each repacks with `fzip_repack.py`) |
| `Update-Fx` (779-784; groups line 768) | `VCCC-Minimap`, `VCCC-SkillHUD`, `VCCC-Speedo`, `VCCC-DarkMode` groups | any file holding `VCCC_FX_*` keys; today only `Controls/HUDAnnaControl.xaml` inside `VCCC-Minimap`'s `UI.zip` (no loose file in `mods/` contains the key; the other seven minimap archives do not either) | `tools/set_fx.py` |
| `Update-EventScore` (794-798) | every `VCCC-DarkMode` group member | `A_Hud.xaml` | `tools/set_event_score.py` (docstring line 3: "every theme ships one") |

`tools/set_brand.py` refuses to stamp an archive that still carries an angle, road or arrow bake (its docstring),
which keeps the per-PC values out of commits.

---

## 13. Gitignored payloads (rebuilt or copied locally)

{{IGNORED_SUM}} Everything Git ignores is a payload; every other deployable file is tracked.

{{IGNORED}}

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

[data/mod-files.tsv](data/mod-files.tsv): one row per deployable file ({{TOTALS_FILES}} rows). Columns: `mod`, `path`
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
5. The group matrices leave the tool column out (it is in section 5 and 10). For `mediapc/UI.zip` the grep finds 34
   tools, because most minimap tools name the archive they patch; 7.1 has the hand-checked chain instead.
6. Section 6's statistics (91 / 68 / 93 / 86 and the 7 differing files) and section 8's line counts were recomputed
   from the files with separate one-off scripts and agree with the matrices.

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
