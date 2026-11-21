# Packaging: how the game's files are stored, and how to write one it accepts

Reference for every container under `Content/media/` and for the conventions the shipped files follow, so a
replacement file can be made to look exactly like the stock one. All counts come from scripts run over the whole
install (not samples) unless a row says "sampled". "(inferred)" marks anything that is a reading of the evidence
rather than something a file shows directly.

Sources and scripts (all read-only; they live in `work/knowledge_x/packaging/`, which Git ignores):

| Script | What it measured | Output |
|---|---|---|
| `inv.py` | every file under `media/`: extension, size, mtime | `files.json` |
| `zipscan.py` | central directory + every local header of all 9,177 `.zip` files (no data read) | `zipscan.jsonl` |
| `agg.py` | totals over `zipscan.jsonl` | `agg.txt` |
| `order2.py`, `order3.py`, `order4.py` | entry-order rules in every multi-entry zip | `order2.txt`, `order3.txt`, `order4.txt` |
| `padrule.py` | the 0x1123 padding rule on every game-layout entry | console |
| `m22.py`, `env.py`, `env2.py` | method-22 entries and loose encrypted files | console |
| `magic.py`, `innermagic.py` | magic bytes of loose files (all) and of zip entries (40 per extension, sampled) | `magic.txt`, console |
| `deflate_id.py` | re-deflating 326 sampled entries with zlib to identify the packer | console |
| `textscan.py` | BOM, encoding, line endings, indentation, XML declaration, signatures | `textscan_loose.json` (3,003 + 166 encrypted loose text files), `textscan_stockUI.json` (455 files of the extracted `media/UI.zip`), `textscan_zips.json` (19,285 text entries inside stored/deflate zips) |
| `carbuild.py` | `BuildNumber.txt` / `CarBuildTime.txt` in all 691 car zips | console |
| `snapdates.py` | file dates per area from the project's first snapshot | console |

Dates: the live install was rewritten by an Xbox app repair on 2026-11-19 (9,665 files under `media/` plus
`appxmanifest.xml` carry 2026-11-19/20 UTC times; 9,651 of those 9,665 have the same size as in the baseline; exe
unchanged; recorded with `snapshots/2026-11-20_125101_after-2026-11-19-rewrite.csv`). File mtimes on disk are therefore useless
for most areas, and every build-date table below uses `snapshots/2026-11-14_130320_baseline.csv` (taken before
that) instead. Snapshot times are UTC: the "2026-11-06" group is the 2026-11-05 evening update in local time.

Mod caveat: 19 files under `media/` are currently replaced by installed mods. The text survey reads their originals
from `backups/vanilla/media/...` instead, so the stats describe stock files. The baseline snapshot also lists 4 stray
`media/media/*.xml` files (dated 2026-06-29) that were a mod unpacked one folder too deep; they are not game files.

---

## 1. The short version

- `media/` holds 16,466 files, 159.15 GB decimal = 148.2 GiB (`files.json`). 9,177 are `.zip` (49.2 GB), 6 are `.minizip` world-geometry
  packs (97.5 GB), and the rest are loose: 2,909 `.xml`, 2,853 `.bank`, 479 `.bk2`, and about 30 other types.
- There is no `mediapc/` in the shipped package: `Content/layout_*.xml` (68 `<Chunk>`, 16,518 `<FileGroup>`) never
  mentions it (0 matches for "mediapc"). The override layer exists only because mods create it.
- Game zips come in four layouts (section 4.1). The common one ("game layout", 8,045 archives) aligns every
  entry's data to 4096 bytes with a zero-filled local extra field `0x1123`, and repeats the data offset in a central
  `0x1123` field. 1,102 archives (all 1,094 engine-audio zips plus 8 config zips: 7 in the media root and
  `stripped/EntityModel.zip`) use compression method 22, which is an encrypted envelope, and only carry the central
  `0x1123`.
- Every entry in every zip has flags 0 and internal attributes 0; DOS time/date 0, version 1.0 and external
  attributes 0 hold everywhere except in some of the 7 "plain" zips (only 4 of them carry real dates, section 5.1).
  Zip dates reveal nothing; build dates come from file mtimes and build-number text files.
- Stock UI XAML: no BOM, no `<?xml?>` declaration, pure ASCII, CRLF, 4-space indent. Tool-written XML (engine
  and modular-car audio, trigger zones): UTF-8 BOM, `<?xml version="1.0" encoding="utf-8"?>`, CRLF, 2-space
  indent, `" />"` self-closing, no final newline. Car `.avpins` (46) are the same except that they have no
  declaration.
- `media/zipmanifest.xml` is encrypted, but its size matches a plain-text list of every media zip with its central
  directory offset almost exactly (section 6.1). Files in `mediapc/` cannot be in it, which is consistent with the
  game reading override zips' own central directories (inferred).

---

## 2. What is in `media/`

### 2.1 By extension (all 16,466 files)

| Ext | Files | Bytes | Where | Container (section 3) |
|---|---:|---:|---|---|
| `.minizip` | 6 | 97,476,698,112 | `tracks/brio/GeoChunk0-3`, `tracks/homespace02/GeoChunk0-1` | `PGZP` pack |
| `.zip` | 9,177 | 49,222,834,609 | everywhere (table 2.2) | zip, 4 layouts |
| `.bk2` | 479 | 6,952,726,220 | `ui/videos` (51), `ui/videos/hires` (50), `ui/videos/signlanguage` (378) | Bink 2 |
| `.bank` | 2,853 | 4,798,698,324 | `audio/fmodbanks` only | FMOD RIFF `FEV ` |
| `.txt` | 16 | 145,362,425 | build info, chunk lists, shader variant lists | text (1 encrypted) |
| `.xml` | 2,909 | 127,721,767 | `audio` 2,579, `physics` 257, `tracks` 29, root 10, others | text (163 encrypted) |
| (none) | 1 | 78,521,748 | `sfsdata` | encrypted (different envelope) |
| `.jpg` | 88 | 76,245,594 | `physics/suspension/legacy` | JFIF |
| `.bin` | 4 | 65,663,577 | PVS sample points, distant tree sprites, wind field | raw |
| `.pvs` | 3 | 43,252,089 | `SVPF` | raw |
| `.dat` | 46 | 34,291,007 | `tracks/*`, `graphicscache` (`cOSP`) | raw |
| `.owt` / `.nav` / `.owbs` / `.oww` / `.owcp` | 172 / 173 / 1 / 1 / 1 | | `openworld/brio` | `FTWO` / `WVAN` / `FBWO` / `FWWO` / `PCWO` |
| `.plib` | 74 | 29,013,078 | instance templates | raw |
| `.slt` | 1 | 16,254,948 | `stripped/gamedbRC.slt` | encrypted (different envelope) |
| `.manifest` | 1 | 10,202,629 | `stripped/gs/generalsceneassets.manifest` | XML, BOM |
| `.avpins` | 46 | 4,030,898 | `cars/_library` | XML, BOM |
| `.nt` | 43 | 3,839,359 | `tracks/brio/trackroutes` | XML, no BOM |
| `.tz` | 31 | 2,839,830 | `tracks/brio/triggerzones` | XML, BOM |
| `.lightdb` / `.lightrtudb` / `.animlightdb` | 12 / 5 / 2 | | `tracks/*` | `PVSL` / `PVSL` / `ANLP` |
| `.ppr` | 6 | 2,831,969 | `timeofday`, `weather`, `water`, `deformableterrain` | raw (u32 version 2 or 3 first) |
| `.soundscape` | 121 | 1,088,160 | `stripped/gs/brio/routedefinitions` | XML |
| `.particlebin` | 176 | 650,686 | `stripped/gs/brio/routedefinitions` (174), `stripped` (2) | `burG` bundle, blob `BLCP` |
| `.ini` | 3 | 69,211 | `ControllerFFB.ini`, `ControllerRec.ini` (plain), `physics/PhysicsSettings.ini` (encrypted) | text |
| `.dds` | 2 | 175,072 | `tracks/*/smoke.dds` | DDS |
| `.sublist`, `.sql`, `.json`, `.cub`, `.hex`, `.deform_ban`, `.tnnl` | 4, 1, 1, 2, 2, 2, 1 | | | XML / SQL / encrypted JSON / XML / `HEXY` / raw / raw |

Not loose anywhere in `media/`: `.swatchbin`, `.xaml`, `.modelbin`, `.materialbin`. They exist only inside zips
(126,883 `.swatchbin`, 879 `.xaml` = 386 in `UI.zip` + 493 in car zips, 83,905 `.modelbin`, 9,718 `.materialbin`
entries; recounted with Python `zipfile` over all 9,154 non-empty zips. `agg.txt` "ext" lists only 386 `.xaml`, so
that table undercounts and should not be quoted for per-extension totals).

### 2.2 Zip archives by area (from `zipscan.jsonl`)

| Area | Zips | Notes |
|---|---:|---|
| `cinematic_assets` (incl. `characters/`) | 5,068 | game layout |
| `cars` (691 car zips + `_library`) | 1,450 | game layout |
| `stripped` (`gs/` instance zips, `RC0-7`, `stringtables`) | 1,301 | 23 zero-byte string tables, 1 zip64 |
| `audio/enginesynth` | 1,094 | method 22, central-only layout |
| `ui` | 168 | `Effects.zip`, `Fonts.zip`, `Textures.zip`, `textures/**` |
| `hdrskies` | 33 | game layout (one plain) |
| media root | 28 | `UI.zip`, `postEffects.zip`, `Camera.zip`, ... |
| `_library` | 15 | game layout |
| `tracks` | 7 | `bin.zip` x2 and `animation.zip` are plain |
| `brakes` 6, `livery` 4, `particles` 2, `crowds` 1 | 13 | game layout |

### 2.3 Zero-byte files (language placeholders)

| What | Count | Evidence |
|---|---:|---|
| `.bank` | 1,048 (524 `.bank` + 524 `.assets.bank`) | suffixes `_br _cn _de _jp _ko _it _tw` 116 each, `_es _mx` 118 each; only the 116 `_en` banks have data (`env.py`, bank count script) |
| `.zip` | 23 | `stripped/stringtables/*.zip`; only `EN.zip` (2,972,469 bytes) has data |
| `.xml` | 9 | `audio/RadioInfo_<lang>.xml` |

These belong to `OffDisc` language chunks in `layout_*.xml` (65 chunks are tagged `OffDisc`, but only 23 of them carry
a `Languages=` attribute, e.g. Chunk 1 `Languages="fr-BE;fr-CA;fr-CH;fr-FR"` -> `media\stripped\stringtables\FR.zip`;
the other `OffDisc` chunks hold ordinary game data, see 6.3). The install keeps a 0-byte stand-in
for every language that is not downloaded.

---

## 3. Container formats

### 3.1 Loose containers (magic = first 4 bytes, every file checked; `magic.txt`)

| Container | Magic | Files | Notes |
|---|---|---:|---|
| Zip | `PK\x03\x04` | 9,154 (+23 empty) | section 4 |
| World pack `.minizip` | `PGZP`, then u32 `0x65`, u32 `0x20`, two counts, u32 `0x200` | 6 | `GeoChunk0.minizip` alone is 39.7 GB. Contents listed by `tracks/brio/ChunkContentsMiniZip0-3.txt` (411,013 / 3,065 / 79,840 / 1,476 lines; 396,972 + 3,065 + 79,840 + 1,476 lines start with `<PREZIPPED>`). The first count in each brio `GeoChunkN.minizip` header equals that list's line count (411,013 / 3,065 / 79,840 / 1,476); the second is 81,657 for GeoChunk0 and equal to the first for 1-3 (homespace02: 942/265 and 7/7) |
| FMOD bank | `RIFF` .... `FEV FMT ` | 1,805 non-empty | 1,426 `.bank` + 1,426 `.assets.bank` + 1 `.strings.bank` names; layout rules in `tools/fh6check/banks.py` docstring (FSB5 v1 inside `SND `, 32-byte aligned) |
| Bink 2 | `KB2j` 430, `KB2n` 49 | 479 | 378 sign-language clips 500x500; 31 at 1920x1080 and 31 at 3840x2160; the other 39: 1350x800 (7), 1600x750 (7), 2700x1600 (7, hires), 3200x1500 (7, hires), 860x284 (4), 1720x568 (4, hires), 100x100, 1920x810, 200x200 (1 each); 415 have the alpha flag `0x100000`; 428 at 29.97 fps, 51 at 30; audio tracks 0 (431), 6 (20), 8 (28). Header layout: `tools/fh6check/videos.py` docstring |
| ForzaTech bundle | `burG` + `01 01 00 00` | 176 `.particlebin` | blob tag `BLCP` in all 176; bundle size field = file size, 1 blob |
| Encrypted envelope A | none (random) | 166 | size = 36 + 528*k for all 166 (163 `.xml`, 1 `.txt`, 1 `.json`, 1 `.ini`); section 4.7 |
| Encrypted, other | none (random) | `sfsdata`, `stripped/gamedbRC.slt` | size does not fit 36 + 528*k (remainders 192 and 432) |
| Not encrypted, but high entropy | bytes `00 01 02 ...` | 2 | `tracks/brio/Compensation.dat`, `tracks/homespace02/Compensation.dat`: 65,536 bytes each, start with the byte sequence 0x00, 0x01, 0x02, ... (a lookup table, inferred) |
| XML / text | `<`, BOM, or text | ~3,000 | section 7 |
| JPEG / DDS | `FFD8FFE0` / `DDS ` | 88 / 2 | |
| Other binary | `WVAN`, `FTWO`, `FBWO`, `FWWO`, `PCWO`, `SVPF`, `PVSL`, `ANLP`, `HEXY`, `cOSP` | see 2.1 | world, traffic-route, PVS and light data; not touched by UI mods |

### 3.2 Entry types inside zips (`innermagic.py`, up to 40 entries per extension)

| Entry ext | Magic / blob tag | Where seen |
|---|---|---|
| `.swatchbin`, `.pb` | `burG` / `BCXT` (texture) | everywhere; `.pb` = the 22,570 entries of `stripped/gs/swatchbins.zip`. Header layout: `tools/fh6check/textures.py` docstring |
| `.modelbin` | `burG` / `lekS` | cars, characters, scene |
| `.materialbin` | `burG` / `LTAM` | `_library`, cars |
| `.shaderbin` | `burG` / `SRAV` | shader zips |
| `.crowdbin` | `burG` / `slkS` | `Crowds_*.zip` |
| `.bin` (some) | `burG` / `LCNM`, or `TVOA`, `LDFB`, `DEADBEEF`-style | car zips |
| `.pso .vso .lso .cshader .pshader .vshader .hshader .dshader .gshader .rtshader`, UI `*.bin.dx11/.dx12` | `DXBC` | compiled shaders |
| `.om.xml` | `BXML` (binary XML), 7,516 entries | `ObjectModelGame.zip` (7,517 entries = `source/manifest.xml` + 7,516 `source/ScribbleData/*.om.xml`) |
| `.xaml` | text `<Page` / `<...` | `UI.zip` (386), and `UI/<car>.xaml` in 493 of the 691 car zips (the other 198 have no XAML) |
| `.html` | UTF-16LE BOM + `<?xml version="1.0" encoding="UTF-16"?>` | car zips: `carscene_<car>_build_report.html` (691) |
| `.webp` | `RIFF....WEBPVP8L` (lossless WebP) | 155 entries: `ui/textures/OfflineThumbnails.zip` holds 154 (143 stored, 11 deflated, all named `<n>_<hex>bm0_Big.webp`), plus `livery/EntitlementLiveries.zip!se_supra/bigThumb.webp` (deflated) |
| `.skeld .clipd .clipset .fdp .netd .cmaskd .debugstringtable` | `cc14a4b1` | animation data |
| `.wav` (engine audio) | encrypted (method 22) | `audio/enginesynth/*.zip`, 23,705 entries |
| `.str` | binary string table | `stripped/stringtables/EN.zip` |
| `.vfont`, `.vfont0`-`.vfont15` | text header (`Horizon_...`) / binary pages | `ui/Fonts.zip` |

---

## 4. Zip internals (all 9,177 archives, 398,347 entries)

### 4.1 Layouts

| Layout | Archives | Entries | Rule | Where |
|---|---:|---:|---|---|
| game | 8,045 | 338,458 with a local `0x1123`; 69 more (outside the zip64 archive) need no field, section 4.3 | every non-empty entry's data at a multiple of 4096; local extra = one zero-filled `0x1123` pad; central `0x1123` = data offset | everything below except the next three rows |
| central-only | 1,102 | 29,728 | method 22 only; central `0x1123` = data offset; no local extra; data not aligned | `audio/enginesynth` 1,094; root `Camera.zip`, `GameTunableSettings.zip`, `ProfileSchema.zip`, `RenderScenarios.zip`, `Rendering.zip`, `Rules.zip`, `stateflow.zip`; `stripped/EntityModel.zip` |
| plain | 7 | 30,087 | no `0x1123` anywhere | `ShadersDXIL.zip`, `WeatherTextures.zip`, `hdrskies/Forte_Garage_01.zip`, `stripped/gs/brio/routedefinitions.zip`, `tracks/brio/animation.zip`, `tracks/brio/bin.zip`, `tracks/homespace02/bin.zip` |
| empty | 23 | 0 | 0-byte file | `stripped/stringtables/` |
| zip64 (game layout) | 1 of the 8,045 | 22,570 | as game, plus zip64 records | `stripped/gs/swatchbins.zip` (6,069,524,403 bytes). Not to be confused with `tracks/brio/distanttrees/swatchbins.zip` (20 entries, ordinary game layout) |

The set of method-22 archives and the set of central-only archives are identical (1,102 each; `agg.txt`
"method sets per archive" `('22',): 1102`). No archive mixes method 22 with 0 or 8.

### 4.2 Compression methods

| Method | Entries | Uncompressed bytes | Compressed bytes | Where |
|---|---:|---:|---:|---|
| 8 deflate | 367,085 | 107,007,183,699 | 47,066,605,514 | everything except below |
| 22 (encrypted envelope) | 29,728 | 2,301,449,171 | 1,292,118,912 | `audio/enginesynth` 28,081; media root 1,052; `stripped` 595 |
| 0 stored | 1,534 | 12,655,712 | same | `.txt` 1,375 (car `BuildNumber.txt` / `CarBuildTime.txt`, `TCInit.txt`), `.webp` 143, `.xml` 6 (45-byte cinematic stubs), directory entries 8, `.rsetting` 1, `_library/Textures.zip` `swatches/bluenoise.swatchbin` 1 (262,284 bytes) |

Stored is used only when deflate would not shrink the entry (inferred): none of the 344,515 deflated entries outside
the zip64 archive has compressed size >= uncompressed size, and the stored ones are tiny text (median 29 bytes),
already-compressed WebP, or a noise texture.

Archives per method set: 7,347 deflate only, 705 deflate + stored, 1,102 method 22 only.

Deflate implementation (sampled, `deflate_id.py`): of 326 entries re-deflated with zlib (levels 1-9, memLevel 8/9),
56 came out byte-identical (all at level 9, memLevel 8), but only 14 of the 274 entries of 4 KB or more did. The
game's packer is not stock zlib (inferred). It does not matter for loading: `tools/fzip_repack.py` writes zlib level 9
and its rebuilt `UI.zip` loads in game (project notes).

### 4.3 Alignment and the `0x1123` extra field

| Rule | Count | Evidence |
|---|---:|---|
| Central `0x1123` present | 368,260 entries in 9,147 archives (every archive except the 7 plain ones) | `agg.txt` `c1123` |
| Central `0x1123` value = the entry's data offset | 368,260 of 368,260 | `c1123_eq_dataoff` |
| Central `0x1123` length 4 | 360,277 | `c1123_len` |
| Central `0x1123` length 8 | 7,983, exactly the entries of `swatchbins.zip` whose data offset is >= 4 GiB (14,587 below 4 GiB all use 4 bytes) | zip64 check script |
| Local `0x1123` present | 338,458 entries, all in game-layout archives | `l1123` |
| Local `0x1123` payload all zero bytes | 338,458 of 338,458 | `l1123_allzero` |
| Local `0x1123` length = `(-(lho + 30 + name_len + 4)) mod 4096` (smallest pad that lands the data on a boundary) | 315,821 + 67 zero-length fields (all game-layout archives except the zip64 one, which `padrule.py` skips) | `padrule.py` |
| No local extra because `lho + 30 + name_len` is already a multiple of 4096 | 69 (same scope) | `padrule.py` |
| Exception: pad would be 0 but a full 4096-byte field was written | 5, all in `stripped/gs/bin.zip` | `padrule.py` |
| Any other local extra id | 0 | `other_lx` = {} |
| Other central extra ids | `0x0001` zip64 (7,983, `swatchbins.zip`), `0x000A` NTFS times (26, the two 7-Zip-style plain zips) | `other_cx` |

The padding lives inside each local header's extra field; the next local header starts right after the previous
entry's data (all 398,347 gaps are 0 bytes; `agg.txt` `gaps`). The first local header is at offset 0 in all 9,154
non-empty archives, so the first entry's data sits at 4096. The central directory starts right after the last
entry's data and is not aligned (only 2 of 9,154 happen to start on a 4096 boundary). No archive has trailing bytes
or an archive comment.

### 4.4 Header fields

| Field | Value in game-layout and central-only zips | Exceptions |
|---|---|---|
| version made by / needed | 10 / 10 (398,134 entries) | 7-Zip-style plain zips: made-by 63, needed 20 (26 entries); `routedefinitions.zip` and `tracks/brio/animation.zip`: 20 / 20 (187 entries) |
| general purpose flags | 0 (all 398,347; never the UTF-8 bit, never a data descriptor) | none |
| DOS time and date | 0 and 0 (398,134 entries) | only 4 of the 7 plain zips carry dates (213 entries; section 5.1) |
| CRC-32 | set in both local and central headers; local fields equal central ones for every entry (0 mismatches in method, time, date, CRC, sizes, name) | none |
| internal attributes | 0 (all) | none |
| external attributes | 0 (398,309) | plain zips: 0x10 directory, 0x20 archive, 0x80 normal (38 entries) |
| file comment | none (0 entries) | none |
| disk numbers | single-disk | none |

### 4.5 Entry names

| Property | Count |
|---|---|
| Separator `/` (entries with a folder) | 327,627 entries in 1,529 archives; `\` in 0 |
| Leading `/` | 0 |
| Directory entries (`name/`) | 8, only in `WeatherTextures.zip` (2) and `hdrskies/Forte_Garage_01.zip` (6) |
| Non-ASCII bytes | 0 |
| Duplicate names, exact or case-insensitive | 0 |
| Mixed case kept as authored | 310,130 entries contain upper case (7,786 archives); 88,217 all lower case |

The same folder can be spelled differently between archives and even inside one (`LiveryMasks/Back.swatchbin` vs
`LiveryMasks/back.swatchbin` across car zips; `Textures/AO/Swatches` vs `Textures/AO/swatches` in wheel zips). The
game's lookups are case-insensitive (inferred: stock data references the same files as `game:\media\UI`,
`Game:\Media\UI`, `game:/Media/UI` and `game:\media\u...`, 520 references in the extracted `UI.zip`, section 7.5).

### 4.6 Entry order

Central directory order equals file order in every archive (5,668 multi-entry archives). The order itself follows one
of two sort rules, or neither (`order4.txt`):

| Rule | Archives (of 5,668 multi-entry) |
|---|---:|
| Full path, upper-cased, compared with `\` as the separator (ordinal) | 4,913 (4,642 of them also satisfy the files-first rule) |
| Files of a folder first, then subfolders, names upper-cased (car zips) | 695 that satisfy only this rule (691 car zips, 3 `_library`, 1 `crowds`) |
| Other rule combinations (upper only; upper + lower-backslash; upper + files-first; lower-backslash + files-first; 1 each) | 4 |
| Unsorted under every rule | 56 (32 `hdrskies`, 6 `_library`, 5 root, 4 `stripped`, 3 `ui`, 2 `cars`, 2 `particles`, 2 `tracks`) |

The backslash detail is visible in `ui/textures/data_bound/Horizon_Map.zip`, where `icons/MapIcons/Loc/DEV/` comes
before `icons/MapIcons/Loc/DE/` (with `/` the order would be the reverse). Unsorted examples: `hdrskies/*.zip` store
frames interleaved by frame number (`Fog/0001`, `Lighting/0001`, ..., `Fog/0002`, ...); `UI.zip` is three sorted runs
appended in order: 386 `.xaml` + root files (entries 0-385, `AnthemApp.xaml` ... `UIEditorSandboxApp.xaml`), 67
`MapProfiles/**.xml` (386-452), then `credits.xml` (453) and `HUD/HUDPriorities.xml` (454).

Since `UI.zip` itself is not in any single sorted order, the game cannot rely on sorted names (inferred: lookups go
through a table, not a binary search). Keeping stock order is still what `tools/fzip_repack.py` does.

### 4.7 Method 22: an encrypted envelope

Every one of the 29,728 method-22 entries has compressed size `36 + 528*k` (k >= 1; 29,728 of 29,728, `env2.py`).
The data starts with 16 random-looking bytes, then a little-endian u32 that is 1..512 in 29,672 entries. The same
envelope is used by 166 loose files (rechecked over every loose file: entropy >= 7.5 bits/byte on the first 4 KB and size
`36 + 528*k`; `env.py` had reported 165): 159 `physics/suspension` files, `surfaceTypes.xml`, `PI.xml`,
`PhysicsSettings.ini`, `zipmanifest.xml`, `InterVehicleEmissiveBalancing.xml`, `AnimResourceConfig.txt`, `NerdData.json`.

| Loose encrypted file | Size | `(size-36)/528` |
|---|---:|---|
| `media/zipmanifest.xml` | 1,612,020 | 3,053 exactly |
| `physics/PhysicsSettings.ini` | 68,676 | 130 exactly |
| `physics/surfaceTypes.xml`, `physics/PI.xml` | 4,003,860 / 2,676 | exact |
| `physics/suspension/*.xml` (128) and `physics/suspension/t10/*.xml` (31) | 2,676 ... 14,820 | exact |
| `cars/_library/InterVehicleEmissiveBalancing.xml` | 110,388 | exact |
| `cars/AnimResourceConfig.txt`, `nerddata/NerdData.json` | 135,204 / 564 | exact |

Reading (inferred): 512-byte plaintext blocks, each stored with 16 extra bytes, after a 36-byte header; the u32 at
offset 16 is probably the length of the last block. Method-22 payloads are usually smaller than the entry's
uncompressed size (29,151 of the 29,672 entries whose u32 is in 1..512, by that reading), so the content is compressed before it is encrypted. These
files cannot be edited or rebuilt; mods leave them alone. `sfsdata` and `gamedbRC.slt` are also high-entropy but do not
fit this size rule.

---

## 5. Build dates and update history

### 5.1 Dates inside zips

398,134 of 398,347 entries have DOS date and time 0. The only real dates are in 4 of the 7 plain zips (13 + 13 + 12 +
175 = 213 entries):

| Archive | Entry dates | Made by |
|---|---|---|
| `WeatherTextures.zip` | 1980-01-01 (11), 2017-12-20 08:45 (2) | made-by 63 + NTFS extra (7-Zip style, inferred) |
| `hdrskies/Forte_Garage_01.zip` | 2025-09-24 (1), 2025-09-29 (12) | same |
| `tracks/brio/animation.zip` | 2026-03-27 05:28 | made-by 20 |
| `stripped/gs/brio/routedefinitions.zip` | 2026-10-30 21:05-21:06 (175 entries) | made-by 20, rebuilt for the 2026-11-03 update |
| `ShadersDXIL.zip`, `tracks/brio/bin.zip`, `tracks/homespace02/bin.zip` | 0 | made-by 10 |

### 5.2 Build stamps in text files

| File | Content |
|---|---|
| `tracks/brio/buildNumber.txt` | `track=440771_7583212 shader=code.331664_asset.438107` |
| `tracks/brio/BuildSettingsInfo.txt` | `buildtype=full`, `buildtoolstype=rl`, `buildtoolsversion=328100` |
| `tracks/homespace02/buildNumber.txt` | `track=89158_2886798 shader=303811` |
| `stripped/gs/buildNumber.txt` | `555550` |
| car zips `BuildNumber.txt` (691) | `Local.<car name>.<build machine>`; 6 distinct build machines |
| car zips `CarBuildTime.txt` (686 of 691; missing in `AUD_RS4Avant_18`, `DOD_ViperACR_16`, `HOL_530_MalooFD_16`, `JAG_XJ220S_93`, `NIS_SilviaKs_94`) | `YYYY/MM/DD hh:mm:ss.mmm`; earliest 2026/01/27 18:30 (`DEL_DMC12_82.zip`), latest 2026/11/03 09:24 (`SAL_S7_04.zip`) |

Car build times by month (the 686 car zips that have `CarBuildTime.txt`): 2026/01 5, /02 127, /03 91, /04 227, /05 79, /06 37, /07 44, /08 40,
/09 28, /10 7, /11 1.

### 5.3 What each update rebuilt (file mtimes, baseline snapshot, `media/` only)

| Date (UTC) | Files | GB | Main areas |
|---|---:|---:|---|
| 2026-07-03 | 7 | 0.00 | `audio/enginesynth` xml |
| 2026-08-10 (release build) | 7,447 | 45.12 | `cinematic_assets/characters` 3,897 zips, `stripped/gs` 1,391, cars 599, fmodbanks 508, physics 177, `tracks/brio` 175, openworld 159, `ui/textures` 72 zips, `hdrskies` 33, media-root 14 files |
| 2026-08-24 | 2,252 | 48.65 | fmodbanks 890, `cars/_library` 765, `ui/videos` 440 bk2, `ui/textures` 65, tracks 68 (incl. 3 `.minizip`), `weather` 6, `timeofday` 4, `lensflare` 1, `dynamicpost` 1; `ui/Textures.zip`, `Localized.zip` |
| 2026-08-25 | 16 | 0.04 | `ui/videos` 12, tracks 3, timeofday 1 |
| 2026-09-08 | 1,445 | 2.15 | characters 727, fmodbanks 348, openworld 192 (`.nav` 170), `audio/modularcars` 77; `ui/textures` `Anthem.zip`, `CollectionCampaign.zip`, `Horizon_Map.zip`, `Series5.zip`; `inputmappingprofiles.zip` |
| 2026-10-05 | 1,011 | 0.91 | `audio/modularcars` 804; `ui/textures` `Aftermarket_Logos.zip`, `OnlineAdventurePreview.zip`, `SeeItDriveIt.zip`, `Series6.zip`; media root `THPConfig.xml`, `TargetHardwareProfiler.xml`, `ThumbnailCamSettings.xml`, `ziphashseeds.xml` |
| 2026-11-03 | 776 | 59.69 | `audio/modularcars` 541, characters 76, cars 41; media root `UI.zip`, `Cinematics.zip`, `ObjectModelGame.zip`, `Particles.zip`, `PopcornFX.zip`, `animation.zip`; `ui/textures` `Badges.zip`, `CharacterCustomisation.zip`, `Event_Blueprint.zip`, `FestivalPass.zip`, `PropPlacement.zip`, `Series7.zip` |
| 2026-11-06 (= 11-05 local) | 3,519 | 2.55 | `audio/enginesynth` 1,094 zips + 1,093 xml, fmodbanks 1,048 (the language placeholders), physics 164, string tables 23; media root `Camera.zip`, `GameTunableSettings.zip`, `ProfileSchema.zip`, `RenderScenarios.zip`, `Rendering.zip`, `Rules.zip`, `ShadersDXIL.zip`, `Sky.zip`, `Water.zip`, `displaymappers.zip`, `postEffects.zip`, `stateflow.zip`, `zipmanifest.xml`; `ui/Fonts.zip`, `ui/textures/OfflineThumbnails.zip` |

Two baseline groups are not game builds: 2026-08-19/20 (79 loose XAML in `media/ui`, an old hand install, since gone
from the folder) and 2026-11-13 (1 `audio/enginesynth` xml from a mod).

For UI work: `UI.zip` was last rebuilt 2026-11-03, `Fonts.zip` 2026-11-05, and 73 of the 91 non-hires `ui` zips
still date from 2026-08-10. A mod built against copies older than those dates is a rebase candidate.

---

## 6. Manifests and package files

### 6.1 `media/zipmanifest.xml` (encrypted)

- 1,612,020 bytes, dated with the 2026-11-05 update, encrypted with the envelope of section 4.7 (3,053 blocks, last
  block length 95). It is listed in the package (`layout_*.xml`: `<FileGroup DestinationPath="\media" ...
  Include="zipmanifest.xml" />`).
- A third-party sound mod's loader ships a plain-text sibling, `Content/zipmanifest.user.xml` (14,715 bytes, 92
  entries). Its schema, lines 1-3:
  `<?xml version="1.0" encoding="utf-8"?>` / `<ZipFiles version="1">` /
  `<Zip version="1" path="game:\mediapc\audio\enginesynth\....zip" priority="80" dirstart="1644752" dirsize="3141" direntries="42" />`
  (priority 80 in 86 entries, 81 in 6; `dirstart`/`dirsize`/`direntries` = central directory offset, size, count).
- Size test (inferred): writing that schema for all 9,177 media zips, with each zip's real `cd_off`/`cd_size`/`count`
  from `zipscan.jsonl` and CRLF line ends, gives 1,549,638 (priority "0") to 1,567,992 (priority "100") bytes. The
  manifest's payload by the block reading is 1,562,719 bytes. So `zipmanifest.xml` is very likely one `<Zip>` line
  per shipped media zip, uncompressed, with its central directory location.
- Implications (inferred):
  - `mediapc/` never existed when it was built, so override zips are not in it. The game demonstrably opens
    `mediapc/UI.zip` and `mediapc/UI/Textures/Anthem.zip` (Process Monitor, project notes), so it must read an
    override zip's own end record and central directory.
  - Replacing a zip in `media/` in place changes its central directory offset while the manifest still holds the old
    one. Whether the game trusts the manifest there is untested. Keep whole-zip replacements in `mediapc/`.
  - `priority` suggests layered lookup with numbered priorities; the stock value is unknown.

### 6.2 `media/ziphashseeds.xml`

225 bytes, UTF-8 BOM, CRLF, 5 lines:

```
<?xml version="1.0" encoding="utf-8"?>
<ZipHashSeeds version="3">
  <Zip ZipFile="game:\media\tracks\hendrix\bin\" HashSeed="200679" />
  <Zip ZipFile="game:\media\tracks\brio\bin\" HashSeed="200679" />
</ZipHashSeeds>
```

`tracks/hendrix` does not exist in this install (`media/tracks` holds only `brio` and `homespace02`), and a stock map
profile comment says it "is being used by Hendrix and Brio" (`MapProfiles/MapProfileHudAnchoredItems.xml:6`), so
the file carries an entry from an earlier map (inferred). The `bin` zips hold index-named assets
(`tracks/brio/bin.zip`: 27,543 of 27,544 names contain `_0x%08X`, plus `AssetManifest.xml`), which is presumably
what the seed is for (inferred). Not relevant to UI mods.

### 6.3 Package files in `Content/` (read only; never edit or replace these)

| File | Facts |
|---|---|
| `layout_*.xml` | `encoding="us-ascii"`; 68 chunks: 65 tagged `OffDisc` (this includes `Registration`, 12 FileGroups; 23 language chunks with a `Languages=` attribute; ordinary data chunks such as Id 9, which lists `zipmanifest.xml` and `ziphashseeds.xml`, and Id 109, the largest with 5,068 FileGroups; and Id 1073741823 with `Marker="Launch"`), plus `OnDisc` (Id 149), `ASL` (Id 2), `BSL` (Id 10); 16,518 `<FileGroup>` lines; no `mediapc` |
| `hash.manifest` | 217,824 bytes = 18,152 records of 12 bytes: 8 bytes (a hash, inferred) + a u32 chunk Id. 12 records have `FFFFFFFF` (= the 12 FileGroups of `Registration`); for every other chunk the record count equals its `<FileGroup>` count in `layout_*.xml` (e.g. Id 109: 5,068, Id 59: 2,188, Id 279: 1,689), except chunk 64910 (2 FileGroups, 0 records); 1,636 records carry Id 0, which no layout chunk uses. Dated 2026-11-03 |
| `Game.ChunkMeta` | 2,072 bytes, binary |
| `Update.AlignmentChunk` | 1 byte, ASCII `0` (0x30) |
| `MicrosoftGame.Config` | UTF-8 BOM, XML declaration, CRLF |
| `networkmanifest.xml` | XML declaration, no BOM, 4-space indent |

---

## 7. Text file conventions

### 7.1 Families

| Family | Files | BOM | Declaration | EOL | Indent | Final newline | Self-closing | Source |
|---|---:|---|---|---|---|---|---|---|
| UI XAML/XML in `media/UI.zip` | 455 | none (455) | none (455) | CRLF (455) | spaces 360, both 93, tabs 2; width 4 for most | yes 323, no 132 | `/>` 21,152, ` />` 24,115 | `textscan_stockUI.json` |
| Car dashboard XAML `cars/*.zip!UI/<car>.xaml` | 493 | none | none | CRLF | mixed tabs+spaces (493) | no 489 | | `textscan_zips.json`; root `<Page` in all 493; `x:Class="ForzaUI.<car>"` 292, `"DigitalGauge.<car>"` 201; 1 file has non-ASCII bytes; 2,718 to 255,332 bytes |
| `audio/enginesynth/*.xml` | 1,094 | UTF-8 | `<?xml version="1.0" encoding="utf-8"?>` | CRLF | 2 spaces | no | ` />` only | `textscan_loose.json` |
| `audio/modularcars/*.xml` | 1,422 | UTF-8 | same | CRLF | 2 spaces | no | ` />` only | same |
| `cars/_library/*.avpins` | 46 | UTF-8 | none | CRLF | 2 spaces | no | ` />` only | same |
| `tracks/brio/triggerzones/*.tz` | 31 | UTF-8 | full | CRLF | 2 spaces | no | | same |
| `stripped/gs/generalsceneassets.manifest` | 1 | UTF-8 | full | CRLF | 2 spaces | no | ` />` only | same |
| `*.soundscape` (loose) | 121 | none | full | CRLF | 2 spaces | no | `/>` only | same |
| `tracks/brio/trackroutes/*.nt` | 43 | none | none | CRLF | 2 spaces | yes | | same |
| `*.sublist` | 4 | none | none | CRLF | tabs | no | | same |
| `charactercustomisation/*.xml` | 5 | none | full | CRLF | tabs | yes | `/>` only | same |
| `hdrskies/*.zip` xml | 33 | none | none | CRLF | tabs | yes | | `textscan_zips.json` |
| `weather/*.xml` | 4 | none | `<?xml version="1.0"?>` in 2 | CRLF | 4 spaces | no | | same, vanilla copies |
| Other hand-edited XML (physics, tracks, lensflare, dynamicpost, root) | ~140 | mostly none | mostly none; 3 variants seen | CRLF (2 mixed in `timeofday`) | 2 or 4 spaces, some tabs | mostly no | | same |
| Car `Scene/animations/Mojo/MojoConfig.xml` | 691 | none | `<?xml version="1.0" encoding="utf-8"?>` | CRLF | 2 spaces | no (691) | | comment: generated by a "MojoConfigGenerator" tool |
| Car `LiveryMasks/Masks.xml` | 691 | none | `<?xml version="1.0" ?>` (all 691; these are the 691 car-zip uses of that declaration) | CRLF | tabs | yes (691) | | direct read of every car zip |
| Car build reports `.html` | 691 | UTF-16LE | `encoding="UTF-16"` | CRLF | spaces | no | | XHTML, "carscene Export Report" |
| `ObjectModelGame.zip` `.om.xml` | 7,517 | | | | | | | binary XML (`BXML`), not text |
| `.ini` | 2 loose + 47 in zips | none | | CRLF | | | | `Key value` pairs separated by one space (`ControllerFFB.ini`) |

Totals: loose text files (3,003 readable, vanilla copies) are CRLF in 2,999 (2 single-line; 2 "mixed":
`timeofday/TimeOfDayA.xml` and `TimeOfDayB.xml` contain `\r\r\n` sequences, 7,750 CRs for 3,875 LFs in A); 2,641 carry
a UTF-8 BOM; 2,982 are pure ASCII apart from the BOM (the 21 others include `audio/DialogueScript.xml` and the
`audio/Dialogue_*.xml` files). No loose or zipped text file uses LF-only line ends except one zip entry (`textscan_zips.json`: `lf` 1; its
7,489 "mixed" entries in root zips are binary `BXML` `.om.xml` files from `ObjectModelGame.zip` scanned as text, not
real text files).
Attribute quotes are double quotes almost everywhere; a grep finds 40 single-quoted attributes in 4 legacy suspension
files (`physics/suspension/legacy/FiveLink.xml`, `FWD_FiveLink.xml`, `TrailingLateral.xml`, `FWD_TrailingLateral.xml`,
10 each). The earlier figure of 48 in 5 files is unverified.

XML declaration variants seen (loose + zips): `<?xml version="1.0" encoding="utf-8"?>` (3,945), `<?xml version="1.0"
encoding="UTF-16"?>` (691), `<?xml version="1.0" ?>` (694), `<?xml version="1.0" encoding="utf-8" ?>` (10),
`<?xml version="1.0"?>` (3). UI XAML never has one.

Raw non-ASCII in UI files: only `credits.xml` (1 of 455). Other non-ASCII UI text is written as character references
(project notes; `tools/fh6check/xaml.py` docstring).

### 7.2 Signs of the authoring tools

| Signature | Where | Count |
|---|---|---:|
| `Auto-generated by DialogueScriptWriter.cs in DialogueScriptBuilder Tool` / `...DialogueLengthWriter...` comments | `audio/Dialogue*.xml` | 27 files |
| `This file is generated by the MojoConfigGenerator tool. It's hand editable ...` | car zips `MojoConfig.xml` | 691 |
| `carscene Export Report` (UTF-16 XHTML) with source paths | car zips `*_build_report.html` | 691 |
| Build-cache paths `d:\scratch\p4\forte_main\zipcache\pc\...` after `<PREZIPPED>` | `tracks/brio/ChunkContentsMiniZip0-3.txt` | 481,353 lines |
| Source paths `D:\scratch\p4\forte_main\forza2\main\media\src\...` | `tracks/brio/AssetManifest.xml` (line 4 on) | 1 file |
| Depot references `"\\depot\main\Design\Suspension..."` in comments | `physics/suspension/legacy/*.xml` | 19 of the 89 files |
| `validate using validate_thp.py!` comment | `media/THPConfig.xml` | 1 |
| `This gets processed into brio_ambience.xml` | `media/audio/Ambience_Templates.xml` | 1 |
| Perforce keywords (`$Id$`, `$Change$`, `$DateTime$`, `$Author$`, `$Header$`) | nowhere | 0 in 22,743 text files/entries scanned |
| Blend/VS namespaces `xmlns:d="http://schemas.microsoft.com/expression/blend/2008"` + `xmlns:mc=...markup-compatibility/2006` + `mc:Ignorable="d"` | stock UI | 277 / 281 / 265 files; no `d:` attribute is ever used (0 matches) |
| `xmlns:devonly="http://schemas.playground-games.com/xaml/devonly"` | 6 stock scenes (`A_BatchRewardsPopup.xaml`, `A_Campaign*.xaml`, `A_BucketListBlueprintCarousel.xaml`) | 6 |
| `xmlns:local="clr-namespace:ForzaUI"` / `"clr-namespace:ForzaUI;assembly="` | stock UI | 241 / 113 |

Readings (inferred): the tool-written XML (BOM, full declaration, 2-space indent, `" />"`, no final newline, CRLF)
matches what .NET's `XDocument.Save` / `XmlWriter` with default settings produces; the UI XAML (no declaration, mixed
`/>` styles, trailing spaces on 6,752 lines, 4-space indent with stray tabs in 95 files) is hand-edited in Visual
Studio/Blend; the asset pipeline builds from a Perforce workspace called `forte_main` ("Forte" is also the prefix of
stock content such as `hdrskies/Forte_*.zip` and `Cinematics.zip` `CarRecordings/Forte/...`).

### 7.3 XAML root and attribute order (stock UI, `textscan_stockUI.json` + attribute script)

Root element of a scene (e.g. `Scenes/Anthem/A_Hud.xaml` lines 1-10): default WPF namespace, `xmlns:x`,
`xmlns:System`, `xmlns:local`, then `x:Class="ForzaUI.<Name>"`, `x:Name`, `WindowTitle`, `FlowDirection`, `Style`,
`DataContext`, one attribute per line, continuation lines indented 6 spaces.

| Attribute | Position when present (0 = first) |
|---|---|
| `x:Key` | first in 11,228 of 11,614 |
| `x:Name` | first in 4,333 elements; second in 332, third in 154 |
| `Style` element | `x:Key, TargetType` 1,501; `x:Key, TargetType, BasedOn` 1,141; `x:Key, BasedOn, TargetType` 342; `TargetType, x:Key` 160 |
| `Setter` | `Property, Value` 11,325; `TargetName, Property` 1,269 |

21,329 of 68,829 attribute-bearing elements spread their attributes over several lines.

### 7.4 Comment style

UI comments are short section labels (`<!-- Background Blur -->` in 49 files, `<!-- Bars -->` 44, `<!-- Row Templates -->`
7, `<!-- Help Button Bar -->` 17; one occurrence per file; grep over the extracted `UI.zip`) and
warnings for editors: "Do not change key of A_Duration_Warning; it is referred to by key in code", "These resources
are referenced from the code-behind. Removing them WILL cause a ..." (2 each). 1,535 comments in 298 of 455 UI files.
Commented-out markup is common (for example `<KeyTime x:Key="A_KeyTime_Bar_FadeInStart">0:0:0.0</KeyTime>`). Some
comments contain `--`, which strict XML forbids (`tools/fh6check/xaml.py` docstring lists the five ways stock UI
breaks strict XML).

### 7.5 Data paths written inside files

| Form | Count in extracted `UI.zip` |
|---|---:|
| `game:\media\UI...` | 223 |
| `game:\Media\UI...` | 191 |
| `game:/Media/UI...` | 49 |
| `game:\media\ui...` | 31 |
| `Game:\Media\UI...` | 25 |
| `game:/media/ui...` | 1 |

By extension: `.png` 317 (4 of them sit inside a `{...}` markup extension, so a naive `\.png"` match finds 313),
`.xml` 177 (map includes), `.bk2` 25, `.tga` 1; total 520. Texture references name `.png`, but the
archive holds `.swatchbin`: `game:\media\UI\Textures\Data_Bound\Generated\R8G8B8A8\Horizon_C_x0031.png` is entry
`R8G8B8A8/Horizon_C_x0031.swatchbin` of `media/ui/textures/data_bound/Generated.zip` (checked with
`tools/fzip_inspect.py`). So paths are written as if the zip were a folder, the extension is swapped for the cooked
one, and case and slash direction do not matter (inferred from the mixed forms).

Car dashboards follow the same rule inside car zips: `cars/HON_CivicTypeR_07.zip!UI/HON_CivicTypeR_07.xaml` has 24
references such as `game:/media/cars/HON_CivicTypeR_07/UI/Textures/HON_CivicTypeR_07_Temp_Graphics.png`, and the zip
holds `UI/Textures/HON_CivicTypeR_07_*.swatchbin` entries (all 3,277 non-XAML `UI/` entries across car zips are
`.swatchbin`). So `media/cars/<car>.zip` is addressed as the folder `media/cars/<car>/`.

### 7.6 `ui/Fonts.zip` and `fontsettings.xml`

`media/ui/Fonts.zip` (16,194,192 bytes, baseline date 2026-11-06 UTC) has 83 entries: `fontsettings.xml` plus 20
`.vfont` and 62 `.vfont0`-`.vfont15` pages. `fontsettings.xml` (13,082 bytes, 136 CRLF line ends, no final newline, no BOM,
no declaration, 2-space indent) is `<FontSettings><FontIncludes>` with 9 `<Include lang="...">` blocks and 104 `<FontName>` elements.
The only attributes used are `name`, `fileName`, `fallback`, `baselineadjust`, `defaulttrackingadjust`, `default`,
`preload`, `lang` (example: `<FontName name="Horizon_A" fileName="Horizon_A.vfont" fallback="Horizon_RU_A"
default="true" preload="true" defaulttrackingadjust="0.03" />`). There is no size or scale attribute.

---

## 8. Checklist: writing a file the game accepts

Zip archives (whole-archive override in `mediapc/`, or a rebuilt stock archive):

1. Start from the stock archive and replace entries; never add a zip made by a normal tool (a normally packed menu
   zip crashed the game when the menus loaded; project notes).
2. Keep every stock entry: a same-named zip in `mediapc/` replaces the whole archive.
3. Game layout: first local header at 0; each local extra is exactly one `0x1123` field of zero bytes, length
   `(-(lho + 30 + name_len + 4)) mod 4096`; omit the field when `lho + 30 + name_len` is already a multiple of 4096.
   The data then starts on a 4096 boundary, and the next local header follows the data directly. Tooling note:
   `tools/fh6check/zips.py` `rebuild()` follows this rule exactly (docstring and lines 158-167), while
   `tools/fzip_repack.py` `build()` always writes the field (a 4,092-byte pad where stock writes none; its docstring
   names this as the reason `Anthem.zip` comes back 4096 bytes different). Stock itself has 5 such full-size fields,
   all in `stripped/gs/bin.zip` (4.3), so the variant is tolerated by the format (inferred).
4. Central `0x1123` = 4-byte data offset (8 bytes only past 4 GiB) in every entry. No other extra fields.
5. Version made-by and needed 10, flags 0, DOS time and date 0, internal and external attributes 0, no comments,
   CRC and sizes in both headers, no data descriptor.
6. Method 8 for anything deflate shrinks, method 0 otherwise. Any deflate level loads (inferred; zlib level 9 is
   in use by the project's tools). `tools/fzip_repack.py` `replace()` always writes method 8 for a replaced entry,
   even one that was stored.
7. Names: `/` separators, no leading slash, no directory entries, ASCII, unique ignoring case. Keep the stock
   spelling and case of each name.
8. Keep stock entry order (not required, see 4.6, but it keeps diffs and byte-identical rebuilds possible).
9. Central directory right after the last data, then the end record; no archive comment, nothing after it.
10. Leave method-22 archives and encrypted loose files alone (section 4.7).
11. Verify: `tools/fzip_compare.py stock new` lists only the changed entries; `python -I tools/validate.py <file>`
    passes.

Loose UI XAML (per-file override at `mediapc/UI/...`):

1. No BOM, no `<?xml?>` declaration, ASCII only (write non-ASCII as `&#xNNNN;`), CRLF line ends, double quotes.
2. Keep the root element's `x:Class` and namespaces exactly as stock.
3. Match the stock file's indentation (4 spaces in most files) so diffs stay readable; the game does not care
   (inferred: stock mixes tabs and spaces in 95 files).
4. Strict-parse what you add; stock already breaks strict XML in places, so compare against stock rather than
   requiring a clean parse (`tools/fh6check/xaml.py`).

Other XML data (map profiles, track settings, audio XML):

1. Copy the stock file's own envelope: BOM or not, declaration or not, CRLF. Tool-written families (table 7.1)
   use BOM + `<?xml version="1.0" encoding="utf-8"?>` + 2 spaces + `" />"` + no final newline (car `.avpins`:
   same, but no declaration).
2. Rebase on the current stock copy (dates in 5.3) rather than shipping an old whole file.

Textures, videos, banks: follow the layout rules in the docstrings of `tools/fh6check/textures.py`,
`tools/fh6check/videos.py` and `tools/fh6check/banks.py`; all three were checked against every stock file.

---

## 9. Open questions

- Does the game trust `zipmanifest.xml` for zips in `media/` (so an in-place replacement with a moved central
  directory fails), or does it always read the archive? Untested; one Process Monitor run with a rebuilt
  `media/` zip would show it, but the safe route (`mediapc/`) already works.
- What `priority` do stock manifest entries have, and does a `mediapc` zip win because it is opened first or because
  of a priority? Unknown.
- What `ziphashseeds.xml`'s seed is used for. Unknown; not needed for UI.
- The u32 at offset 16 of the encrypted envelope: last-block length is the best fit (all values 1..512 in 29,672 of
  29,728 entries) but unproven.
- Whether texture references can name a real `.png`/`.webp` in `mediapc/` instead of a `.swatchbin`
  (`OfflineThumbnails.zip` shows the game can decode WebP from inside a zip, but no stock XAML names a `.webp` or
  that zip, so those thumbnails are loaded by code (inferred); a XAML-referenced or loose WebP was never tried).

---

## Fact-check notes

Re-verified on 2026-11-21 directly against `<game>/Content` (read-only Python `zipfile`/`struct`
scans and greps; scripts in `work/knowledge_x/packaging_fc/`), the extracted `work/stock/UI`, the baseline snapshot and
`backups/vanilla`. Confirmed as written (sample): file totals and per-extension counts in 2.1; zip area table 2.2;
zero-byte placeholders 2.3 (1,048 banks, 23 zips, 9 `RadioInfo_*.xml`); layout counts 8,045 / 1,102 / 7 / 23;
method totals 367,085 / 29,728 / 1,534 and the stored-entry breakdown; no deflated entry larger than its source
(344,495 outside both `swatchbins.zip` files); pad rule 315,888 minimal pads incl. 67 zero-length, 5 full-size
exceptions in `stripped/gs/bin.zip`; every method-22 entry is `36 + 528*k`; plain-zip versions and dates; Bink
header stats; `.particlebin` header; entry-order rule totals; `UI.zip` entry runs (386 / 67 / 2); `Horizon_Map.zip`
`DEV` (entries 360-366) before `DE` (367-373); `Generated.zip!R8G8B8A8/Horizon_C_x0031.swatchbin`; `zipmanifest.xml`
size and envelope (3,053 blocks, last 95); the size-test range 1,549,638 / 1,567,992; `zipmanifest.user.xml` (92
entries, priority 80 x86, 81 x6); `ziphashseeds.xml` bytes; `MapProfileHudAnchoredItems.xml:6` comment; update-date
table 5.3 and "73 of 91"; 19 vanilla backups; stock UI envelope stats (455 CRLF, 0 BOM, 323 final newline, 95 files
with tab indents, 6,752 trailing-space lines, Blend namespaces 277/281/265, `devonly` 6, `local` 241/113, 1,535
comments in 298 files, `/>` 21,152 vs ` />` 24,115, path-form counts); attribute-order figures in 7.3; tool-family
envelopes for enginesynth, modularcars, avpins, `.tz`, `.soundscape`, `.nt`, `charactercustomisation`, `weather`.

Corrected in place:

1. Repair rewrite: 9,665 `media/` files (+ `appxmanifest.xml`), not 9,668; 9,651 kept their size.
2. Method-22 archives: 1,094 engine-audio + 8 config zips (7 root + `stripped/EntityModel.zip`), not "+ 7".
3. Zip dates: only 4 of the 7 plain zips have non-zero dates (213 entries); the other three are 0 too.
4. Car `.avpins` have no XML declaration (section 1 grouped them with declared tool XML).
5. `.xaml` entry total is 879; `agg.txt` "ext" (cited as source) only shows 386.
6. `.om.xml` entries: 7,516 (the 7,517th entry is `source/manifest.xml`).
7. Car XAML exists in 493 of 691 car zips, not "every car zip".
8. `.webp`: 155 entries, 154 in `OfflineThumbnails.zip` (143 stored + 11 deflated, lossless VP8L) and 1 in
   `livery/EntitlementLiveries.zip`.
9. Loose encrypted envelope files: 166, not 165; the 2 `Compensation.dat` files are high-entropy but not encrypted.
10. "29,151 of 29,728" payload comparison is out of the 29,672 entries with a valid u32.
11. `CarBuildTime.txt` is in 686 car zips (5 lack it); monthly counts sum to 686.
12. `layout_*.xml`: `Registration` is itself one of the 65 `OffDisc` chunks, only 23 chunks have `Languages=`, and
    `OffDisc` chunks also hold ordinary data (e.g. Id 9 with `zipmanifest.xml`), plus a `Marker="Launch"` chunk.
13. `hash.manifest` records are 8 bytes + u32 chunk Id (counts match each chunk's FileGroups); `FFFFFFFF` appears in
    only 12 records.
14. `Update.AlignmentChunk` is ASCII `0` (0x30).
15. `MojoConfig.xml` declares `encoding="utf-8"`; the 691 bare `<?xml version="1.0" ?>` declarations in car zips are
    `LiveryMasks/Masks.xml` (row added).
16. Depot-path comments: 19 legacy suspension files, not 29. Single-quoted attributes: 40 in 4 files (48/5 unverified).
17. Comment label counts: 49 / 44 / 7 / 17 files, not 35 / 25 / 7 / 3.
18. Path references by extension: `.png` 317, not 313 (the four sum to 520).
19. "2 mixed" loose files explained (`\r\r\n` in `TimeOfDayA/B.xml`); a stale "section 7.6" reference fixed to 7.5.
20. Added: Bink resolutions beyond the three listed, `.minizip` header counts vs chunk lists, the second
    `swatchbins.zip`, car-zip folder addressing, `fontsettings.xml` schema (7.6), and the `fzip_repack.py` vs
    `fh6check/zips.py` difference in checklist items 3 and 6.

Opportunities proposed alongside this note (sanity check):

- Car dashboard restyle: plausible. The folder rule is confirmed for car zips (7.5), so a loose override would sit at
  `mediapc/cars/<car>/UI/<car>.xaml`. Only 493 of 691 cars have one. Whether the game probes `mediapc/cars/<car>/` is
  unverified (only `Cars\_library\scene` was seen in the startup capture), so low confidence is right.
- WebP instead of swatchbin: no stock XAML (0 of 455 files) mentions `.webp` or `OfflineThumbnails`, so those thumbnails
  are loaded by code, not by a XAML path. That makes a XAML-referenced WebP an untested long shot; low confidence is
  right, if anything generous.
- Update-date rebase check: dates confirmed (UI.zip 2026-11-03 08:50 UTC, Fonts.zip 2026-11-06 01:44 UTC, Anthem /
  Horizon_Map / CollectionCampaign / Series5 2026-09-08). `tools/fh6check/stock.py` exists. Sound.
- Shared zip writer: the claim that `tools/fzip_repack.py` "already follows" the rules is wrong. It always writes the
  local field (never omits it) and always deflates replaced entries. `tools/fh6check/zips.py` `rebuild()` is the code
  that matches the stock rule; an add-entry writer should build on that.
- `fontsettings.xml` tweaks: the fields are now known (7.6). Only `baselineadjust`, `defaulttrackingadjust`, `fallback`,
  `default` and `preload` exist; there is no per-font scale. A `mediapc/UI/Fonts.zip` copy must carry all 83 entries.
  Untested in game.
