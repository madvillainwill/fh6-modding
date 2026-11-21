# Cut, disabled and tunable visual data (outside the UI)

What the game's non-UI data files hold for visuals: switches that are off, settings that are commented out, slots nothing fills, quality tiers, limits, platform sections, duplicates, and leftovers from earlier games. Everything below was read from the stock files; every number comes from a script run over all files of a kind, not a sample. Anything not seen directly is marked **(inferred)**.

Paths are relative to the game's `Content` folder (`media/...`, `mediapc/...`). Game files as installed on 2026-11-21 (exe dated 2026-11-05). Of the 19 loose files in this survey that no mod replaces, 9 carry a 2026-11-19 modified time (`cars/_library/DefaultLightControllers.xml`, `IKAnchorBones.xml`, `InterVehicleEmissiveBalancing.xml`, both HomeSpace02 track settings, `tracks/brio/*.txt`, `oceanbounds.xml`, `DensityValues_Default.xml`); the other 10 date from 2026-08-10 to 2026-11-16. Whether 2026-11-19 was an update or a repair is not recorded (unverified).

## Contents
- [Sources and method](#sources-and-method)
- [Key findings](#key-findings)
- [What the game actually reads, and from which layer](#what-the-game-actually-reads-and-from-which-layer)
- [File inventory](#file-inventory)
- [Per-file notes](#per-file-notes)
  - [tracks/DefaultTrackSettings.xml and HomeSpace02](#tracksdefaulttracksettingsxml-and-homespace02)
  - [timeofday: XML (not read) and .ppr (read)](#timeofday-xml-not-read-and-ppr-read)
  - [The .ppr property format](#the-ppr-property-format)
  - [weather](#weather)
  - [lensflare/LensFlares.xml](#lensflarelensflaresxml)
  - [dynamicpost/Presets.xml](#dynamicpostpresetsxml)
  - [hdrskies](#hdrskies)
  - [colourgrades.zip, displaymappers.zip, postEffects.zip](#colourgradeszip-displaymapperszip-posteffectszip)
  - [Encrypted archives (method 22)](#encrypted-archives-method-22)
  - [Sky.zip](#skyzip)
  - [Particles.zip and PopcornFX.zip](#particleszip-and-popcornfxzip)
  - [Water.zip](#waterzip)
  - [cars/_library](#cars_library)
  - [PhotoModeEffectPresets, ThumbnailCamSettings, DefaultOverlaysHierarchy](#photomodeeffectpresets-thumbnailcamsettings-defaultoverlayshierarchy)
  - [THPConfig and TargetHardwareProfiler](#thpconfig-and-targethardwareprofiler)
  - [stripped/gs budgets and distant trees](#strippedgs-budgets-and-distant-trees)
- [Every commented-out setting](#every-commented-out-setting)
- [Switches that are off](#switches-that-are-off)
- [The 4s and 5s](#the-4s-and-5s)
- [Quality tiers](#quality-tiers)
- [Limits that look conservative](#limits-that-look-conservative)
- [PC versus console](#pc-versus-console)
- [Duplicated settings with different values](#duplicated-settings-with-different-values)
- [Leftovers from earlier games](#leftovers-from-earlier-games)
- [Open questions](#open-questions)
- [Regenerating](#regenerating)

## Sources and method

- **Stock copies.** `scripts/cutdata_gather.py` copies 33 loose files, the readable entries of 9 archives and the 33 `hdrskies/*.zip` `FrameData.xml` files to `work/knowledge_x/cut-data/stock/`. For the 14 of those 33 that a deployed mod currently replaces in `media`, it takes the Deploy-Mod vanilla backup instead; their sizes match the 2026-11-14 baseline snapshot (for example `media/tracks/DefaultTrackSettings.xml` 52,849 bytes, `media/weather/StormEffects.xml` 1,177 bytes, `media/PhotoModeEffectPresets.xml` 13,859 bytes).
- **Census.** `scripts/cutdata_census.py` counts per file: comments, comments that contain markup or `name=value` (commented-out settings), numeric literals equal to 4 or 5 outside comments, sibling duplicates, 0/1 switches, platform words. Output: `work/knowledge_x/cut-data/_analysis.json`.
- **Runtime reads.** The one full Process Monitor capture in the workspace, `work/procmon/session_2026-11-15_124044_fh6.csv` (2,143,214 game events, 12:40:45 to 12:43:17, through world loading: `media/tracks/brio/*` chunks, `media/timeofday/TimeOfDay_Brio.ppr` and `media/tracks/homespace02/*` were opened). Every `CreateFile` under `Content` was listed (8,232 paths) and the events right before each config open were checked for `mediapc` probes.
- **.ppr decoding.** `scripts/cutdata_pprdec.py` (format notes [below](#the-ppr-property-format)).
- Archives were opened read-only with Python's `zipfile`; nothing was extracted into the game folder.

## Key findings

1. **The time-of-day XMLs are not read.** At startup the game listed `mediapc/TimeOfDay` (`TimeOfDay.xml`, `TimeOfDayA.xml`, `TimeOfDayB.xml`, procmon 12:40:52.843) but never opened any `TimeOfDay*.xml` from `media` or `mediapc`; it read `media/timeofday/TimeOfDay.ppr`, `TimeOfDay_Brio.ppr` and `Homespace.ppr` instead (12:42:52 to 12:42:54). A TimeOfDay XML mod therefore most likely does nothing (inferred: the capture ends during world loading, so a later read is not ruled out). The `.ppr` files are the real time-of-day, sky, fog, bloom, exposure, light-ray and grading data.
2. **The runtime sky data has cut features.** In `TimeOfDay_Brio.ppr` (203 sky definitions) and `TimeOfDay.ppr` (145): aurora (`Weather.Aurora.Mesh` empty, intensities 0 in all 348), the high-quality sky file slot `Files.NameOverrideHiQ` (empty in all 203 Brio skies; 4 legacy skies point at `IE_Section1_4k`..`IE_Section4_4k`, which are not on disk), 9 `Debug.Visualize*` switches (all 0), 48 of 203 Brio skies flagged `DebugOnly`.
3. **The vignette overlay is already off in the sky data.** `PostProcess.VignetteOverlayIntensity` is 0 at every key in 206 of 207 Brio blocks (one block uses 0.1) and in all 145 legacy blocks. The vignette that NoVignette removes comes from a texture path the game did open from `mediapc` (`mediapc/PostEffects/Textures/Vignette.swatchbin`, 12:41:35.76).
4. **Which colour grades matter.** Of the 42 LUTs in `media/colourgrades.zip`, the non-debug open-world (Brio) skies give a non-zero weight to 16; the most used are `Forte_BaseFilmStock_Corrected` (40 skies), `Forte_NightFilmStock` (18), `Forte_DuskFilmStock` (17), `Forte_SunsetFilmStock` (16), `Forte_BaseFilmStock` (15), `Flat` (14), `Forte_Dawn_Soft_Highlight` (13). Four LUT names referenced by the skies do not exist anywhere (`BlueNight`, `SummerRain`, `BrightSummer`, `vibrantsummer01_sunset`), but every slot that names them has weight 0, so they have no effect.
5. **Most visual configs are read only from `media`.** No `mediapc` probe precedes the reads of `DefaultTrackSettings.xml`, `LensFlares.xml`, `weather/*.xml`, `dynamicpost/Presets.xml`, `cars/_library/*.xml`, `THPConfig.xml` or `ThumbnailCamSettings.xml`. Probes were seen for `colourgrades`, `displaymappers`, `HDRSkies`, `PostEffects/ColourGradingMaps`, `PostEffects/Textures` and `tracks/Brio/` (three probes right before the distant-tree templates load).
6. **Five archives are unreadable**: `Rendering.zip` (67 XML), `RenderScenarios.zip` (48 XML in `PC/` and `XboxOne/`), `GameTunableSettings.zip` (122), `Camera.zip` (244) and `stateflow.zip` (129) use compression method 22 and are not plain data (`Rendering.zip/Cockpit.xml` is 346 bytes of XML stored as 564 bytes). Same for the loose `media/cars/_library/InterVehicleEmissiveBalancing.xml` (binary from byte 0). Names are listed below; contents are out of reach.
7. **The 4s and 5s are not quality levels.** 370 literal 4s (365 lines) and 382 literal 5s (376 lines) in 45 readable configs; 131 of each are noise tables in `Water.zip`, most of the rest are format `Version="4"` numbers, atlas indices and ordinary tuning values. Quality tiers are named, not numbered ([details](#the-4s-and-5s)).
8. **Real bugs in stock data**: a duplicated `bloomPersist` (0.0, then 4.0) in `DefaultTrackSettings.xml`; duplicate attributes in `GlobalCarAttributes.xml` line 23 and `timeofday/TimeOfDay.xml` line 3 (strict XML parsers reject both files); a typo'd setting name `DetailBluIntensityAmount2`; the debug fill value `-431602080.0` (bit pattern 0xCDCDCDCD) saved as `WindDirection z`; 7 light-controller instructions use the input `DaytimeRL` where the documented name is `DayTimeRL`.

## What the game actually reads, and from which layer

From `work/procmon/session_2026-11-15_124044_fh6.csv`. "Probe" = a `CreateFile` on a `mediapc` (or loose `media`) path that failed with NAME/PATH NOT FOUND, which is how the game checks for an override. At 12:40:52.84 the game also listed the whole `mediapc` tree once (`QueryDirectory` on `mediapc/*`, `mediapc/colourgrades`, `mediapc/PostEffects/Textures`, `mediapc/TimeOfDay`), so it may keep an index of overrides and not probe per file (inferred).

| File | Opened from | First open | Override check seen | Notes |
|---|---|---|---|---|
| `colourgrades.zip` | media | 12:41:35.05 | `media/colourgrades` (NOT FOUND), `mediapc/colourgrades/*.lut` listed | the three `mediapc/colourgrades/Forte_*_Soft_Highlight.lut` files were opened (12:41:35.06-.09) |
| `displaymappers.zip` | media | 12:41:35.70 | `media/displaymappers`, `mediapc/displaymappers` (both NOT FOUND) | a loose `displaymappers` folder is checked in both layers |
| `postEffects.zip` | media | 12:41:35.04 | `media/PostEffects/ColourGradingMaps/`, `mediapc/PostEffects/ColourGradingMaps` (NOT FOUND) | `mediapc/PostEffects/Textures/Vignette.swatchbin` opened 12:41:35.76 |
| `hdrskies/*.zip` (33) | media | 12:41:42.64 | `mediapc/HDRSkies` (NOT FOUND) | all 33 opened |
| `timeofday/TimeOfDay.ppr`, `TimeOfDay_Brio.ppr`, `Homespace.ppr` | media | 12:42:52.04 | `media/timeofday/x64`, `mediapc/TimeOfDay/x64` (NOT FOUND) | no `TimeOfDay*.xml` opened from either layer |
| `tracks/DefaultTrackSettings.xml` | media | 12:42:55.25 | none | |
| `tracks/HomeSpace02TrackSettings.xml` | media | 12:43:10.43 | none | `tracks/homespace02/TrackSettings.xml` (identical bytes) not opened |
| `tracks/brio/distanttrees/autumn_distant_tree_templates.xml` | media | 12:42:56.39 | `mediapc/tracks/Brio/` x3 right before | only the season in use (autumn) was opened |
| `lensflare/LensFlares.xml` | media | 12:40:55.51 | none | |
| `weather/Presets.xml` | media | 12:42:51.48 | none | |
| `weather/SkyZonesEffectsDefinitions.xml`, `StormEffects.xml` | media | 12:42:57.61 | none | `Presets_Island.xml` not opened |
| `weather/WeatherManager.ppr`, `WindField.bin` | media | 12:42:55.16 | none | |
| `dynamicpost/Presets.xml` | media | 12:42:51.54 | none | read, although its content looks legacy |
| `water/Water.ppr`, `Water.zip` | media | 12:42:54.92 | none | |
| `Sky.zip`, `Particles.zip`, `PopcornFX.zip` | media | 12:41:36 | none | |
| `Rendering.zip`, `RenderScenarios.zip`, `Camera.zip`, `GameTunableSettings.zip` | media | 12:40:47.29 | none | method-22 archives |
| `cars/_library/DefaultLightControllers.xml`, `ShakeBones.xml`, `SecondaryMotionSystem.xml` | media | 12:41:36.59 | `mediapc/cars/_library/` (PATH NOT FOUND, 12:41:42.96) | the probe is a directory check, not tied to one file |
| `cars/_library/GlobalCarAttributes.xml` | media | 12:42:55.01 | none | |
| `cars/_library/IKAnchorBones.xml` | media | 12:43:03.27 | none | |
| `cars/_library/InterVehicleEmissiveBalancing.xml` | media | 12:40:47.29 | none | encrypted |
| `THPConfig.xml`, `TargetHardwareProfiler.xml` | media | 12:41:03-04 | none | |
| `ThumbnailCamSettings.xml` | media | 12:41:36.57 | none | |
| `stripped/gs/instancebudget.xml`, `routebudget.xml` | media | 12:40:58.8 | `mediapc/stripped/gs/` (PATH NOT FOUND) | |
| `PhotoModeEffectPresets.xml` | not opened | | | photo mode was not entered |
| `DefaultOverlaysHierarchy.xml` | not opened | | | developer overlay menu |

Combined with the earlier 2026-11-14 startup capture (UI, `colourgrades`, `Animation`, `Cars/_library/scene`, `Physics/suspension`, `Stripped/StringTables`, `StateFlow`, `crowds`, `HDRSkies`, `displaymappers`, `InputMappingProfiles`, `Cinematic_Assets` checked; global and car audio not), this capture adds: **`mediapc/PostEffects/Textures` is honoured** (Vignette.swatchbin opened from it), **`mediapc/TimeOfDay` XMLs are listed but never used**, and **no override check was seen for the track settings XMLs, lensflare, weather, dynamicpost, water, sky, particles or the root-level XMLs**. (Folder-level `mediapc` probes do occur for track and world data: `mediapc/tracks/Brio/TriggerZones/...`, `trackroutes`, `grass`, `Ribbon_00/InstanceTemplates`, `mediapc/stripped/gs/<Season>/instancetemplates`, `mediapc/openworld/Brio/aitracks`, 57 non-UI, non-audio `mediapc` paths in all.) At the time of the capture `mediapc` held only `colourgrades`, `PostEffects`, `TimeOfDay`, `UI` and `UI.zip` (QueryDirectory at 12:40:52.84), so the absence of a probe for an area may only mean that nothing for it was in the startup listing (inferred).

## File inventory

Counts from `_analysis.json`. cmt = comments, out = comments holding markup or `name=value`, 4s/5s = numeric literals equal to 4 or 5 outside comments (occurrences / lines), parse = Python ElementTree strict parse.

| File | Format | Bytes | cmt | out | 4s | 5s | parse |
|---|---|---:|---:|---:|---|---|---|
| `media/tracks/DefaultTrackSettings.xml` | XML, flat settings (`Version="93"`) | 52,849 | 3 | 1 | 8/8 | 6/6 | ok |
| `media/tracks/HomeSpace02TrackSettings.xml` | same schema (`Version="84"`) | 51,525 | 0 | 0 | 5/5 | 5/5 | ok |
| `media/tracks/homespace02/TrackSettings.xml` | byte-identical copy of the above | 51,525 | 0 | 0 | 5/5 | 5/5 | ok |
| `media/tracks/brio/distanttrees/*_distant_tree_templates.xml` (4) | XML sprite atlas | 124,742-124,797 | 5 each | 1 each | 30-37 | 29 | ok |
| `media/tracks/brio/oceanbounds.xml` | XML | 1,212 | 15 | 1 | 0 | 0 | ok |
| `media/tracks/brio/CropLayouts.txt` | XML in a .txt | 4,471 | 0 | 0 | 0 | 20/20 | ok |
| `media/weather/Presets.xml` | XML | 2,371 | 5 | 0 | 0 | 0 | ok |
| `media/weather/Presets_Island.xml` | XML | 3,261 | 4 | 0 | 0 | 0 | ok |
| `media/weather/SkyZonesEffectsDefinitions.xml` | XML | 9,270 | 23 | 5 | 0 | 0 | ok |
| `media/weather/StormEffects.xml` | XML | 1,177 | 0 | 0 | 0 | 0 | ok |
| `media/weather/WeatherManager.ppr` | .ppr v3, 264 strings, 386 records | 24,517 | | | | | |
| `media/timeofday/TimeOfDay.xml` | XML | 1,790 | 0 | 0 | 2/2 | 0 | **fails** (duplicate attribute, line 3) |
| `media/timeofday/TimeOfDayA.xml` | XML key tracks (110) | 230,564 | 0 | 0 | 3/3 | 3/3 | ok |
| `media/timeofday/TimeOfDayB.xml` | XML key tracks (88) | 190,622 | 0 | 0 | 0 | 6/6 | ok |
| `media/timeofday/TimeOfDay.ppr` | .ppr v2, 1,962 strings, 33,502 records | 1,086,259 | | | | | |
| `media/timeofday/TimeOfDay_Brio.ppr` | .ppr v3, 2,954 strings, 54,063 records (current `cutdata_pprdec.py`; an earlier decoder build reported 54,207) | 1,714,176 | | | | | |
| `media/timeofday/Homespace.ppr` | .ppr v2, 1 string, empty | 24 | | | | | |
| `media/lensflare/LensFlares.xml` | XML, 10 flares, 127 layers | 179,274 | 0 | 0 | 0 | 9/7 | ok |
| `media/dynamicpost/Presets.xml` | XML | 8,243 | 6 | 0 | 4/4 | 0 | ok |
| `media/cars/_library/DefaultLightControllers.xml` | XML register programs | 30,273 | 65 | 3 | 0 | 0 | ok |
| `media/cars/_library/GlobalCarAttributes.xml` | XML | 15,762 | 0 | 0 | 11/10 | 13/13 | **fails** (duplicate attribute, line 23) |
| `media/cars/_library/SecondaryMotionSystem.xml` | XML, 34 layers | 29,629 | 0 | 0 | 9/9 | 7/7 | ok |
| `media/cars/_library/ShakeBones.xml` | XML | 5,925 | 0 | 0 | 3/3 | 1/1 | ok |
| `media/cars/_library/IKAnchorBones.xml` | XML | 1,301 | 0 | 0 | 1/1 | 0 | ok |
| `media/cars/_library/InterVehicleEmissiveBalancing.xml` | **encrypted** (binary from byte 0) | 110,388 | | | | | fails |
| `media/PhotoModeEffectPresets.xml` | XML, 16 presets x 24 keys | 13,859 | 0 | 0 | 0 | 0 | ok |
| `media/ThumbnailCamSettings.xml` | XML, 19 cameras | 3,307 | 0 | 0 | 0 | 0 | ok |
| `media/DefaultOverlaysHierarchy.xml` | XML, 41 categories, 367 overlay mappings (355 by `Name`, 12 by `Contains` prefix) | 23,186 | 0 | 0 | 0 | 0 | **fails** (raw `&`, line 51) |
| `media/THPConfig.xml` | XML rules, 84 GPU profiles | 37,459 | 103 | 0 | 0 | 0 | ok |
| `media/TargetHardwareProfiler.xml` | XML, GPU name mappings | 16,890 | 206 | 2 | 0 | 0 | ok |
| `media/stripped/gs/instancebudget.xml` | XML | 1,535 | 9 | 0 | 1/1 | 0 | ok |
| `media/stripped/gs/routebudget.xml` | XML | 3,424 | 7 | 2 | 0 | 0 | ok |
| `media/openworld/brio/aidensities/DensityValues_Default.xml` | XML | 1,371 | 0 | 0 | 2/2 | 2/2 | ok |
| `Sky.zip/CloudDefinitions.xml` | XML | 3,276 | 3 | 0 | 0 | 0 | ok |
| `Particles.zip/DefaultTrack.xml` | XML effect list | 6,254 | 0 | 0 | 0 | 0 | ok |
| `PopcornFX.zip/EffectsPresence.xml` | XML | 6,364 | 18 | 5 | 0 | 0 | ok |
| `PopcornFX.zip/InstanceProperties.XML` | XML | 7,143 | 23 | 10 | 3/3 | 3/3 | ok |
| `PopcornFX.zip/PopcornBanks.xml` | XML, 6 banks, 663 effects | 203,015 | 0 | 0 | 0 | 0 | ok |
| `PopcornFX.zip/AudioEventsList.xml` | XML | 2,322 | 0 | 0 | 1/1 | 1/1 | **fails** (missing space, line 12) |
| `PopcornFX.zip` other XML (4) | XML | 202-6,016 | 0 | 0 | 0 | 0 | ok |
| `Water.zip/OceanSettings.xml` | XML, 30 season sets | 91,035 | 0 | 0 | 54/54 | 54/54 | ok |
| `Water.zip/CrashRaw.xml`, `HeightRaw.xml`, `NoiseRaw.xml` | XML number tables | 314,416 / 6,189 / 6,270 | 0 | 0 | 131/131 | 131/131 | ok |
| `colourgrades.zip` (42), `displaymappers.zip` (2) | `.lut`: 12-byte header + 32x32x32 x 8 bytes (all 44 headers are `0, 32, 100.0`) | 262,156 each | | | | | |

Totals for the 45 readable configs above (excluding the encrypted file and three 15-byte `TCInit.txt`): 370 fours on 365 lines, 382 fives on 376 lines, 722 live lines contain a 4 or a 5, plus 22 more 4/5 values inside comments.

## Per-file notes

### tracks/DefaultTrackSettings.xml and HomeSpace02

`media/tracks/DefaultTrackSettings.xml` (1,062 lines) is one flat list of rendering settings; `HomeSpace02TrackSettings.xml` is the same schema for the HomeSpace02 interior (garage/estate). 25 settings differ between them (bloom, exposure, filmic curve, sun size, cubemap distances); Default has 11 settings Home lacks (`SaturateAmount`, `WetMaterialParams`, `SpecAOStepValues`, `WaterOnLens`, 4 RTAO values, `DXRAnimatedModelDistance`, `SurfelCellDataSettings`, `WetifyParams`), Home has `DesaturateAmount` and `CubemapEmissiveScale`.

Switches and disabled blocks (Default, line numbers):

| Line | Setting | Value | Meaning |
|---|---|---|---|
| 19-31 | `Fog/Settings0/Enabled` | 1 | the only fog bank on |
| 32-122 | `Fog/Settings1..7/Enabled` | 0 x7 | seven more fog banks (each with angle, colour, near/far, height fog) defined but off |
| 123 | `Fog/PatchyFog/Enabled` | 0 | patchy fog off; `TapsPerSheet 3`, `DistanceBetweenSheets 5`, `FogEndDistance 1000` |
| 132-911 | `PatchyFog/CircleSettings_World`, `_0`..`_63` `Enabled` | 0 x65 | 65 fog circles, all default (radius 100) and off |
| 933 | `motionBlurAmount` | 0 | |
| 935-936 | `dofFocalLength`, `dofFocalMaxBlur` | 0, 0 | depth of field off at track level |
| 931 | `bloomCutoffScale` | 0.0000 | |
| 960 | `skyGain` | 0 | |
| 990 | `LODGroups StartFade0..7` | 50000 each | 8 LOD fade groups that start fading at 50 km, i.e. never (inferred) |
| 1003 | `Performance` | `DynamicCubemap=1 NonFocusCarProjectedShadows=1 FocusCarProjectedShadows=1 DetailBlur=1 Lightmap=1 CrowdSize=1024` | |
| 1005 | `CommandBufferRecording` | all 0 | |
| 1011 | `homespaceCamLightDirOffset Enabled` | 0 | |
| 1015 | `imageBasedLighting Enable` | 0 | IBL block with tuned values (ambient 1.1, saturation 0.65, direct 0.31) but off |
| 1029 | `lightRays/params enabled` | 1 | |
| 947, 950, 955 | `TonemapEnabled`, `bloomEnable`, `cockpitBloomEnable` | 1 | |

Other values worth knowing: `GrassFadeStartDistance 75`, `GrassFadeEndDistance 100`, `GrassLODDist 4`, `GrassMinNumShells 2`, `GrassMaxNumShells 16` (lines 940-962); `Crowds` `VisibleDistance 250`, `VisibleDistanceForModel 100`, `SpriteDistance 60`, `VisibleDistanceForShadow 20` (992); `ShadowEnds` `ShadowNear 25`, `InGameShadowEnd 85`, `TrackSegCamShadowEnd 200`, `ShadowMipBias -0.75` (1004); `Cubemap` `FarDistance 350` (Home 250), `MeshLimit 150`, `FacesPerFrame 6` (963); `Mirror VisibilityThreshold 32` (967); `screenAreaDistances mainScene 200 cubeMap 70 mirror 5 depth 60 shadow 100 cinematic 130 groundreflection 23` (1035); `LensFlareIntensity 0.4`, `CockpitLensFlareIntensity 0.4` (987-988); `DXRAnimatedModelDistance 100`, `RTAODistance 2.0` (1039-1043); `CameraExposureRange -2..6` (999).

Defects: `bloomPersist` appears twice (line 932 `0.000000`, line 953 `4.000000` with the comment `Bloom_LargeBlurCutoff`; Home has both at 0.0). Line 926 is `DetailBluIntensityAmount2` (missing `r`; its neighbours are `DetailBlurIntensityAmount1/3`), the same typo in Home; if the game looks the name up exactly, this value is never read (inferred; the value is 1.0, the same as its neighbours). Line 11 `WindDirection z="-431602080.000000"` is the float value of the bytes CD CD CD CD (an uninitialised-memory fill pattern), also in Home. `ToneMapeDelay`/`CockpitToneMapeDelay` (997-998) are spelled that way in both files, so they are probably the real names.

### timeofday: XML (not read) and .ppr (read)

The XMLs (`TOD version="2"`): `TimeOfDayA.xml` has 110 key tracks, `TimeOfDayB.xml` 88 (all 88 also in A); 22 tracks exist only in A, including `VignetteAmount`, `DayColorGradeAmount`, `NightColorGradeAmount`, `DayNightPostProcess`, `BloomUpper/LowerGradientMultiplier`, `IBL*`, `CubeAtmosphere*`, `FarCloudBack*`. Keys run over minutes 0-1439; `numKeys` matches the key count in every track; 3 tracks per file are empty (`SunRot`, `SunObjectRot`, `HazeObjectRot`); 37 (A) and 36 (B) tracks hold a constant. A's `VignetteAmount` (line 3528) rises from 0 at night to 0.9997 by day; `TimeSpeed` (line 3516) is 220 at night, 40 at dawn, 28 by day, 24 in the evening. `TimeOfDay.xml` is a `posteffects` block (bloom, motion blur 0.5, DOF, desat 0.9, filmic, vignette power 3 with colour 0, light rays `enabled="1" reducedRes="1" debug="0"`). None of this is read in the capture (see [above](#what-the-game-actually-reads-and-from-which-layer)), so these files describe an older pipeline (inferred).

The `.ppr` files carry the live values. `TimeOfDay_Brio.ppr` (the open world; skies named `Forte_*`) and `TimeOfDay.ppr` (sky names that match no file on disk: `Woodstock_Sky_01..04`, `Expedition_*`, `DustStorm_01/02`; most likely carried over from the previous game, inferred) are both opened. Global header values in both: `NewBloomActivate = 1`, `NewBloomFireflyReduction = 20`, `StarIntensityMax = 500000`, `MipToStartCubeClamp = 2`, `MipToEndCubeClamp = 4`, plus exposure-dependent curves for bloom, streaks, flares, race line, barrier, gauge and emissive intensity.

Per-sky blocks (counted on the `DebugOnly` record, one per sky):

| Setting | TimeOfDay_Brio.ppr (203 skies) | TimeOfDay.ppr (145 skies) |
|---|---|---|
| `DebugOnly` = 1 | 48 | 13 |
| `AvailableForRandomSelection` = 1 | 46 | (not present) |
| `Files.NameOverride` naming a file in `media/hdrskies` | 52 | 0 |
| `Files.NameOverride` naming a missing file | 65 (`BeautifulArea_Midday/Night/Sunrise` 60, `Woodstock_Sky_01` 4, `Debug_Grey` 1) | 73 (24 different names) |
| `Files.NameOverride` empty | 86 | 72 |
| `Files.NameOverrideHiQ` set | 0 | 4 (`IE_Section1_4k` .. `IE_Section4_4k`, none on disk) |
| `Weather.Aurora.Mesh` set / aurora intensities non-zero | 0 / 0 | 0 / 0 |
| `Weather.MinRainbowIntensity` non-zero | 0 | 0 |
| `Debug.Visualize*` (9 switches) on | 0 | 0 |
| `PostProcess.VignetteOverlayIntensity` non-zero | 1 of 207 records (0.1) | 0 |
| `PostProcess.TonemapOpacity` = 0 | 1 | 1 (plus 1 curve dipping to 0.9) |
| `LightRays.Enabled` = 1 | 106 | 49 |
| `PhysicalLightUnits.Enabled` = 1 | 202 | 144 |
| `CanBeUsedForLocalVolumes` = 1 | 20 of 270 records | 24 of 222 |
| `Time.UseActualGameTime` = 1 | 10 | |
| `Time.EnableSkySpecificTimeScale` = 1 | 42 | |
| `Files.CloudTexturesAreErosionMasks` = 1 | 56 | |

`PostProcess.Bloom.LensFlareIntensity` in Brio: constant 0 (63 skies), a day curve that ramps 0 -> 75 -> 0 (56), constant 2 (45), constant 75 (28), constant 130 (8), 1 (2), 30 (1). Split by `DebugOnly`: of the 155 non-debug skies, 83 peak at 75 and 4 at 130; 40 of the 45 constant-2 skies are debug skies. `PostProcess.Bloom.BloomIntensityScale`: 1 in 168 skies, other curves in 35. `PostProcess.AdaptiveExposure.ExposureBias`: 0 in 102 of 255 records, 0.4 in 33, 0.5 in 21.

Grading: each sky names five LUTs (`PostProcess.Grading.LutA..E`) and a 5-channel weight curve (`PostProcess.Grading.Scales`). LUTs with a non-zero weight in non-debug Brio skies: `Forte_BaseFilmStock_Corrected` 40, `Forte_NightFilmStock` 18, `Forte_DuskFilmStock` 17, `Forte_SunsetFilmStock` 16, `Forte_BaseFilmStock` 15, `Flat` 14, `Forte_Dawn_Soft_Highlight` 13, `Forte_Dusk_Soft_Highlight` 10, `Forte_Sunset_Soft_Highlight` 8, `Default` 5, `Forte_DaylightSoftToe` 5, `barnfindings` 2, `Forte_NightFilmStock_City` 1, `Forte_Winter_DaylightSoftHL` 1, `Forte_IDSection1` 1, `Forte_Autoshow_LUT` 1 (16 LUTs; counted per sky with full, untruncated curves; 3 Brio skies carry more than one grading block). Debug skies add only `Flat` (2) and `Default` (1). In `TimeOfDay.ppr` the weighted LUTs are `Default` 22, `Homespace` 22, `Flat` 5, `IESection4` 4 and 12 others once each. Names referenced but absent from `colourgrades.zip`: `BlueNight` (52 Brio slots), `SummerRain` (52), `BrightSummer` (43), `vibrantsummer01_sunset` (46); all of them carry weight 0 in every sky of both files. LUTs in the zip that neither `.ppr` references: `70s`, `BlackAndWhite`, `Deuteranopia`, `Protanopia`, `Tritanopia`, `Sepia`, `SummerBlockbuster`, `VintageBleached`, `Whitespace`, `IESection1End` (colour-blind and filter LUTs, presumably picked by code; inferred).

### The .ppr property format

Seen in all six `media/**/*.ppr` files (decoder: `scripts/cutdata_pprdec.py`):

- `u32 version` (2 or 3), `u32 count`, then `count` strings, each a `u8` length plus bytes. Names and 36-character GUIDs alternate (each property has a GUID).
- Then a data section of records: `u8 type`, `u16 name index`, `u16 GUID index`, value. Types seen: 0 bool (4 bytes), 1 int32, 2 float, 3 string reference (`u16` index into the table), 4 float range (2 floats), 5 curve, 6 colour curve, 7 float4; 9, 12, 15, 16, 22, 25 are rare container/array types not decoded.
- Curves: `u32 channels`, then per channel `u8 flag`, `u32 point count`, then points of (x, y) floats (type 5) or (x, r, g, b, a) (type 6). x runs 0..1. Most per-sky values are 2-point constant curves.
- Record detection is heuristic (a name index pointing at a name and a GUID index pointing at a GUID), skipping known value sizes; 54,063 records decode in `TimeOfDay_Brio.ppr` with the current script. Its `--dump` output cuts each curve channel after 10 points (`...`), so counts that depend on curve values must be made from an untruncated decode. `water/Water.ppr` (version 2, 10 records) uses a different curve encoding that this decoder does not handle.
- Values are fixed-size, so a value-only patch keeps the file size and layout (inferred: not tested in game; no `mediapc` path for `.ppr` files was seen, only a probe of an `x64` subfolder next to them).

`weather/WeatherManager.ppr`: four season blocks (the string table names `Summer`, then a `WeatherGeneralSeasonOverride` with `Autumn`, `Winter`, `Spring`; matching blocks to names by order is inferred). `Chances.Clear/Cloudy/Threatening/Storm` = 90/0/10/0, 89/7/4/0, 90/0/10/0, 90/8/2/0: **storm chance is 0 in all four blocks**, lightning chances 0 in the first block, `EnvironmentWetness.ForceWetness` 0 in all four, `PostProcess.DryWetBlend` 0. Actual weather sequences come from `GameTunableSettings.zip/WeatherScript/*.bin`, which is encrypted (inferred).

`deformableterrain/DeformableTerrain.ppr`: 37 records, tyre and body deformation profile (`UseWrappedDirectionalUVs 1`, `ApplyBodyExtraDeform 1`, `ApplyWheelExtraDeform 1`, `VertexDeformScale 0.5`).

### weather

- `media/weather/Presets.xml`: 9 presets (Clear, CloudyA/B, four Threatening, StormBCloudyA/B) and 11 `AllowedTransition` lines (lines 5-25), all `chance="1.0"`; no transition leaves the two Storm presets and none leads back to Clear. `RainDefinition` uses `WATER_Rain_Impact_Single` for both rain and snow, `TorrentialRainThreshold 1.0`.
- `media/weather/Presets_Island.xml` (not opened): adds fog and tropical presets whose `cloudScape` names `CloudyFog` and `StormBCloudyFog` do not exist in `Sky.zip/CloudDefinitions.xml`.
- `media/weather/SkyZonesEffectsDefinitions.xml`: camera-attached ambient effect bundles per zone (Desert, Jungle, Farmland, Canyon, Urban, DustStorm, TropicalStorm 1/2, DLC1 CityDome/Desert/IceVolcano/TreeTops); 5 commented-out items ([list](#every-commented-out-setting)); `CityDome_Effects` holds only a commented-out effect. The surface name `pectrum_ConnectorNeon` (missing `S`) appears twice.
- `media/weather/StormEffects.xml`: 4 bundles restricted to tracks 800, 806 and 808 and to Autumn/Spring (`WTHR_TropicalStorm_*`, `WTHR_DustStorm_*`); the track numbers belong to the previous game's maps (inferred).

### lensflare/LensFlares.xml

10 flare definitions, 127 layers (Glow 44, Iris 47, Ring 19, Hoop 7, LensTexture 5, LensOrbs 5), 8 textures in `postEffects.zip/Textures` (`Dust1/2`, `IrisTestDec1`, `Hex1/2`, `Oct1`, `Pent1`, `Sept1`).

| Flare | Global brightness | Layers | Dynamic-trigger layers on |
|---|---:|---:|---:|
| Anamorphic | 0.175 | 17 | 12 |
| Anamorphic_2 | 1 | 6 | 4 (layer `SmallPurple_Streak` at brightness 0) |
| Anamorphic_3 | 1 | 8 | 0 |
| Broadcast | 1 | 7 | 4 |
| DSLR | 1 | 13 | 13 |
| DSLRDirty | 2 | 24 | 22 |
| Default | 8 | 18 | 16 |
| F22 | 1 | 12 | 11 |
| GoPro | 1 | 19 | 7 |
| streaks | 1 | 3 | 1 |

`DynamicTriggerEnabled` is 0 on 37 layers, `BrightnessInvert` 1 on 41. Which flare the game uses is not stated in readable data; `Default` is the obvious candidate (inferred). The open-world sky data scales flares per sky (`PostProcess.Bloom.LensFlareIntensity`, up to 130).

### dynamicpost/Presets.xml

Read at runtime (12:42:51.54) but looks inherited: presets `default`, `frenchcoast`, `italiancoast`, `provence`, `tuscany` (place names that match no location in this game; inferred to be carried over from an earlier game), colour grades `DryDay`, `Wet`, `NightGeneric` that are not in `colourgrades.zip`, 6 vignettes (four identical default ones, `speedZoneVignette`, `cutSceneVignette` with dark colours 0.1/0.1/0.15 and 0/0/0), 4 tonemaps, 8 collections, 2 gameplay entries (`speedZone`, `cutScene`). The Cockpit filmic `white` is 5.5 here and 11.0 in `DefaultTrackSettings.xml`. Whether any of it is applied is unknown.

### hdrskies

33 archives; each frame is 5 textures (`Fog`, `Lighting`, `Motion`, `Shadows`, `SphericalFrames`) plus one `GroundLighting/base.swatchbin` and a `FrameData.xml`. In 32 archives `numFrames` in `FrameData.xml` is the frame count + 1 (frames are numbered from `0001`). `StarScape` is the exception: frames `0000` and `0001` (with `DomeTop`/`DomeBottom` in place of `SphericalFrames`) and `numFrames` 2. Sizes below were read from the swatchbin header (width/height at +76/+80).

| Sky | Frames | Spherical size | Archive |
|---|---:|---:|---:|
| Forte_Overcast_01 | 493 | 2048 | 2,092 MB |
| Forte_Summer_01 / _02 | 489 / 487 | 2048 | 2,021 / 2,008 MB |
| Forte_Autumn_01 | 392 | 2048 | 1,705 MB |
| Forte_Spring_01 | 363 | 2048 | 1,526 MB |
| Forte_Winter_01 / _02 | 332 / 330 | 2048 | 1,349 / 1,245 MB |
| Forte_Night_01 / _02 | 101 / 101 | 2048 | 419 / 428 MB |
| Forte_Autoshow_01 | 50 | 1024 | 1 MB |
| InitialExperience_City | 26 | 2048 | 94 MB |
| Rush_Docks / Rush_Apline / Rush_Spaceport | 20 / 16 / 12 | 2048 | 77 / 63 / 44 MB |
| Showcase_Plane / Showcase_Mech | 12 / 9 | 2048 | 58 / 36 MB |
| InitialExperience_Road | 10 | 2048 | 40 MB |
| InitialDrive_Section_1..4 | 6 each | 4096 (S1), 2048 | 81, 22, 21, 24 MB |
| InitialExperience_Invitational_A / Job / Touge | 5 each | 2048 | 18-21 MB |
| DiscoverJapanMidday / Sunset / Night | 1 | 8192 / 8192 / 4096 | 48 / 47 / 12 MB |
| Forte_Garage_01 | 1 | 8192 x 4096 | 16 MB (also 6 empty folder entries) |
| Forte_Barnfind_01, HorizonFestivalMidday/Sunset/Night | 1 | 2048 | 3-4 MB |
| StarScape | 2 | dome: 2048 x 256 top, 256 x 32 bottom | <1 MB |

The time-lapse skies of the open world run at 2048 spherical resolution, the single-frame showcase skies at up to 8192.

### colourgrades.zip, displaymappers.zip, postEffects.zip

- `.lut` (42 in `colourgrades.zip`, `DefaultHDR`/`DefaultSDR` in `displaymappers.zip`): header `u32 0`, `u32 32`, `float 100.0`, then 262,144 bytes = 32 x 32 x 32 texels x 8 bytes (four 16-bit channels). Read as little-endian half floats, `colourgrades.zip/Default.lut` decodes cleanly as an identity table: index order is red fastest, then green, then blue; output R depends only on the red index, G on green, B on blue; the fourth channel is 0; values run from 0 to exactly 100.0 (the header float) with non-linear spacing (index 1 = 0.0002, 2 = 0.0011, 16 = 1.083, 31 = 100.0). So the half-float reading is well supported; what the input encoding is (log or PQ-like) is still inferred.
- `postEffects.zip`: 20 swatchbins: 5 vignettes (`Vignette`, `Spring/Summer/Autumn/WinterVignette`), `Bokeh_Circle`, `Bokeh_Hexagon`, `Dust1/2`, 6 `IrisTest*`, `fog_NOISE`, `NEW_NOISECOMP`, `worldMap_NOISE`, `GR_SmokeVolume_DIFF/GRAD`. Only `Vignette.swatchbin` was opened in the capture (from `mediapc`). Photo mode offers `BokehShape Pentagon` (preset `Abstract`), but the only bokeh textures are `Bokeh_Circle` and `Bokeh_Hexagon`; a pentagon shape exists only as the lens-flare iris texture `IrisTestPent1.swatchbin` (how Pentagon is drawn is unknown; inferred: generated another way, or mapped to that iris texture). The archive also holds `TCInit.txt` (21 entries in all).

### Encrypted archives (method 22)

Entries in these archives use compression method 22 (all 610 entries of the five archives); every stored size is 528 x n + 36 bytes and 61 of them exceed the plain size, so the payload is not readable with standard tools (inferred: encrypted). Only names and plain sizes are visible:

- `Rendering.zip` (67): `CarRendering`, `Cubemap`, `DepthOfField`, `DistantTrees`, `DXR_HOLLAND`, `DXR_T10`, `DynamicRenderModes`, `FilmGrain` (711 bytes), `Frame` (40,722), `GI`, `HighContrastMode`, `IndirectLight`, `LensEffects`, `LightGlow`, `Megatexture`, `MotionBlur`, `PostEffects`, `Presentation` (18,596), `ScreenSpaceIndirectLight`, `ShaderSwitches` (13,965), `ShadowMask`, `Shadows` (37,847), `SmoothLOD`, `SSR_FullScreen`, `SSS`, `TextureDebug`, `VolumetricFog` and more.
- `RenderScenarios.zip` (48): 24 scenarios each under `PC/` and `XboxOne/` ([sizes](#pc-versus-console)).
- `GameTunableSettings.zip` (122): includes `UserConfigOptions.xml` (39,290) and `UserConfigOptionsXbox.xml` (12,934), `GameTunableSettings.ini`, `WeatherTypes.xml`, `WeatherScript/*` (8 pairs), `LiveryStressOptions/*`, `DataManager/Memory.xml`.
- `Camera.zip` (244, of which 215 under `Test/`): `CameraLenses.xml`, `LensEffectTypes.xml`, `CameraSettings.ini`, `ShowroomPhotomode.ini`, `WalkaroundCamera.ini`.
- `stateflow.zip` (129).
- Loose: `media/cars/_library/InterVehicleEmissiveBalancing.xml`, and `media/physics/PhysicsSettings.ini` (already known).

### Sky.zip

9 entries: `CloudDefinitions.xml`, `Clouds/Cloud6/CloudShadow.swatchbin`, 3 `LightningMasks`, `Moons/Moon0`, `StarCatalogue.bin` (145,536), `StarCatalogue2.bin` (932,704), `TCInit.txt`. `CloudDefinitions.xml` defines 4 layers (Cirrus 0.2, Summer 0.3, Threatening 1, Stormy 0.7) and 9 cloudscapes using texture sets `Cloud5`, `Cloud6`, `Cirrus1/2`, `StormCloud`, `StormCloud1/2`, of which only `Cloud6`'s shadow is in the archive (inferred: legacy layer system; the open world draws clouds from the HDR sky frames).

### Particles.zip and PopcornFX.zip

- `Particles.zip/DefaultTrack.xml`: a list of system effects named after locations not in this game (inferred: inherited) (`AMB_Alps_*`, `AMB_Bathurst_*`, `AMB_Dust_Laguna01`, `AMB_Dust_Particles_Prague`, `AMB_Camera_Flash_Yas`).
- `PopcornFX.zip/PopcornBanks.xml`: 6 banks, 663 effects with 663 distinct paths, every one of which exists among the archive's 718 `.pkfx` files (so 55 `.pkfx` files are in no bank). Banks: `Global` 301, `Hendrix` 116, `Debug` 107 (`T000_SimpleEmitter` .. `T103_GameSeasonClock`, feature tests), `TestA` 64 (prototypes such as `05_Jetski_VM`, `11_LavaGeysers_VM`, `18_Paragliders`, `02_Photo_Drone_VM`, `03_Bats_Flock_VM`, `Prot_Pedestrians_*`), `TestB` 57, **`Experimental` 18** (`Prot_Air_Freshener`, `Prot_Banner`, `Prot_Curtain`, `Prot_Excavator`, `Prot_Grass`, `Prot_Lily_Pads`, `Prot_Rabbits`, `Prot_Waving_Tube_Man`, `Prot_VolFog_Field`, `Prop_Rope_Flags_02`, ...). `AcquireRange` is 100 for 660 effects, 30 for 2 (`Surface_Dust_Trail`, `Surface_Sand_Trail`), 200 for 1 (`T075_InstancesCount`, a Debug-bank test); 9 are `Precacheable`.
- `EffectsPresence.xml`: quality exclusions. `Low` (line 8) drops 51 effect entries (48 distinct) (birds, Unkai clouds, cherry blossom, leaves, planes, lasers, festival stage effects; `Unkai_Clouds_Layer`, `Unkai_Clouds_Vista_Customizable_01` and `Mist_Clouds_Customizable_01` are listed twice), `Medium` (69) drops nothing (only empty section comments), `High` (78) drops 2 (`DLC1_Circling_Birds_NoPhysics_SmallCircle_01`, `_WideCircle_01`), `Ultra` (83) drops nothing. `QualityLevelPerf` (88) cuts precipitation and impacts and scales emission to 0.7 or 0.8 on 13 route IDs at Medium. `HighContrastModeExclusion` (112) removes `cam_screen_dust_01`.
- `InstanceProperties.XML`: time windows and seasons for effects (fireworks 21:00-00:00 and 1:00-4:00, lasers 17:00-5:00, stage light shafts 19:00-5:00, Unkai clouds 6:30-9:00 in Summer/Autumn, mist 5:30-10:00 in Autumn, kites in Summer, koinobori in Spring).
- `DiscardMip0List.xml`: 7 particle textures whose top mip is discarded (2 smoke flipbook pairs, thick cloud diffuse/normal, `WATER_Falling_01`). `FogTexturesList.xml`: 2 volume fog textures, one named `Test_VolFog_Texture_01`.

### Water.zip

`OceanSettings.xml`: `GlobalSettings` (`SimpleOpticsDistance 250`, `FFTPerlinBlendDistance 500`, `CarReflectionDistance 5`, `SimpleUnderwaterDistance 500`) and 30 `SeasonSettings` sets: `Forte_Spring/Summer/Autumn/Winter` and a `_Backup` of each, plus 22 sets with names that match no current location (inferred: earlier games') (`woodstock_0_east_*`, `woodstock_0_west_*`, `woodstock_volcano_*`, `Sunrise_*`, `Opus`, `RED_summer`, `spring/summer/autumn/winter`). Only the 8 Forte sets carry a `GlobalSettingsOverride` (lines 2670-3577) with `tags="Config.ShaderQuality.Extreme OR Config.ShaderQuality.Ultra OR Config.Anaconda30Hz"` raising `SimpleOpticsDistance` to 750 and `FFTPerlinBlendDistance` to 1000 (so on Ultra/Extreme shader quality the PC already runs 750/1000; the 250/500 base applies below that). The live Forte sets differ from their backups in calmer FFT waves (`WindSpeed 2.5` vs 3-5, `PhysicalSize 40` vs 70-100, `FoamDissipation 0.5` vs 1-3) and no height octave (`Perlin HeightOctaveHeight` 0 vs 1-2). `Water.zip` holds 18 entries (4 XML, 13 swatchbin, `TCInit.txt`). Tessellation: `MaxTessellation 12`, `TessellationDistance 50`. `CrashRaw.xml`, `HeightRaw.xml`, `NoiseRaw.xml` are number tables.

### cars/_library

- `DefaultLightControllers.xml`: a register-machine language documented in the file's own header comment (lines 2-76: 21 instruction forms, i.e. 20 opcodes with `add` listed twice for register and constant; inputs such as `Brake`, `Headlight`, `Hazard`, `DayTimeRL`, sequence outputs `seq0..3`, temps `t0..t7`, and `slew`: "0.0 is instant, like an LED", "0.1 ... like a filament bulb"). 50 controllers are defined and **all 50 use `slew="0.0"`**. 12 output slots have a header comment but no controller: `Offset_DoorOpen`, `Offset_ShiftLightAmount`, `Offset_RemoteUnlock`, `Offset_SequentialBrakeLight`, `Offset_OpenHood`, `Offset_OpenTrunk`, `Offset_RainDriving`, `Offset_Position1/2/3`, `Offset_Differentiator`, `Offset_ConvenienceLightAmount`. Lines 265, 275, 563, 578, 595, 612 and 628 read the input `DaytimeRL`; the header (line 42) and line 120 use `DayTimeRL`. The 7 instructions sit in 7 controllers (`Offset_DayTimeRLAmountDay`, `Offset_DayTimeRLDim`, `Offset_DRLBrake`, `Offset_DRLBrakeIndicatorLeft/Right`, `Offset_DRLIndicatorLeft/Right`). If register names are case-sensitive, those 7 DRL programs read nothing (inferred). Opcodes actually used by the 50 controllers: `max` 36, `mul` 33, `mulc` 19, `lerp` 16, `mov` 12, `sgc` 2, `movc` 1, `slc` 1. Timing constants: indicator on 0.36 s, off 0.33 s, sequential steps 0.12/0.24 and 0.3/0.6 s.
- `GlobalCarAttributes.xml`: rain/snow drop tuning for 18 views (exterior, interior, side window, hood, bumper, cockpit lens, third person), water/snow-on-lens parameters, name tag fade (`FadeStart 48`), drop shadow, damage denting/scraping tables. Line 23 (`Interior_RainDropTuningData`) has `BigRainDropPercent` twice (0.3, 0.1) and `RainDropLife` twice (2.0, 3.0). The line has 5 `Puddle*` attributes (`PuddleRainDropParticlesPerSecond`, `PuddleRainDropMin/MaxSize`, `PuddleBigRainDropMin/MaxSize`) and many with no twin (`EdgeSpawn*`, `AccelerationScalar`, ...). A `PuddleBigRainDropPercent` attribute exists elsewhere in the file (lines 31 and 32), so the second `BigRainDropPercent` may be meant as that (inferred); no `PuddleRainDropLife` attribute exists anywhere in the file, so the second `RainDropLife` has no obvious intended name. Which copy the game keeps is unknown; strict parsers reject the file.
- `SecondaryMotionSystem.xml`: 34 noise layers (`NumLayers="34"` matches) driving driver body motion and shake bones from speed, lateral G, longitudinal and vertical acceleration and RPM; 2 layers are `Enabled="0"` (`SpeedMPH -> ShakeBoneNoiseYPR_6`, `VerticalAcceleration -> ShakeBoneNoiseYPR_7`).
- `ShakeBones.xml`: bone wobble limits under two cameras, `SpectateCam` (one bone, `boneNet_l` translateY +-5) and `Base` (antennas +-4, shifter +-4, exhausts +-2 or +-3, vents +-3, mirrors +-1, `boneMirrorC_001` 0, wings and wipers +-0.5, side nets translateX +-0.2).
- `IKAnchorBones.xml`: `SteeringWheelMaxDegrees 90`, `SteeringFamily 4`, `ShiftingFamily 2`.

### PhotoModeEffectPresets, ThumbnailCamSettings, DefaultOverlaysHierarchy

- `PhotoModeEffectPresets.xml`: 16 presets (`IDS_Photo_PresetNames_Soft` .. `_Abstract`), 24 keys each; values 0-1 for ShutterSpeed, Focus, Aperture, Exposure, Contrast, Color, Brightness, Sepia, Vignette, HueShift, Temperature. Never varied: `HueShift 0` and `Temperature 0.5` in all 16, `FocusMode Tracking`, `SamplingMode Fast`, `CarLights/Drivers/Crowds/Creatures Enabled`, `DriverPositions Hidden`, `TimeOfDay/Weather Existing`, `Guidelines Off`, `SelectedEmote 0`. `BokehShape` is `Circle` in 15, `Pentagon` in 1. Two presets are already monochrome: `IDS_Photo_PresetNames_BlackAndWhite` (Color 0, Contrast 0.65, Exposure 0.4, Brightness 0.5, Vignette 0) and `IDS_Photo_PresetNames_MonoHigh` (Color 0, Contrast 0.9, Exposure 0.63, Brightness 0.53, Vignette 0). Order in the file: Soft, HighContrast, LowContrast, BlackAndWhite, MonoHigh, Natural, Pinhole, Sepia, SepiaHigh, Vintage, HighSaturation, TiltShift, Macro, LightSide, DarkSide, Abstract.
- `ThumbnailCamSettings.xml`: 19 camera poses (`ordinal` -6..-1, 1200, 2986..4211; sizes small/big/aux).
- `DefaultOverlaysHierarchy.xml`: the developer debug-overlay menu, 41 categories and 367 `OverlayMapping` entries: 355 by `Name` (353 distinct; `Car&Track_Info` and `RigidBodyPhysicsPerf` appear twice) and 12 by `Contains` prefix (`AI_`, `Audio_`, `EngineSynth`, ...) (`Render_Timers`, `DebugLighting`, `DynamicPost`, `Tonemapping`, `NewRealtimeSky`, `WeatherPresets`, `ShadowsTextureDebugOverlay`, `TrackLOD`, ...). Not opened in the capture; not valid XML (raw `&` in `Car&Track_Info`).

### THPConfig and TargetHardwareProfiler

`TargetHardwareProfiler.xml` maps GPU names (substring search, order matters, per its own comments) with 89 live mappings to 84 `THP ...` profile names; two handheld mappings are commented out (line 19 `/1002/15c8` "THP AMD Phoenix2", line 20 `/1002/1638` "THP AMD Cezanne"). `THPConfig.xml` gives each of the 84 live profiles a default preset, frame rate, resolution and upscaler by monitor height: 198 results, presets `High` 71, `Extreme` 40, `Low` 38, `Medium` 33, `Ultra` 14, `VeryLow` 2; FPS 60 (185) or 30 (13, handhelds); TSR modes `TAA` 143, `DLSS_Auto` 32, `DLAA` 18, `FSR4_AA` 2, `TAA_UltraQuality` 2, `FSR4_Quality` 1. These are first-run defaults only (inferred: the options menu can override them). Oddities: `THP RX 7800 XT` defaults to `Medium` at 2160 while `THP RX 6950 XT` gets `Extreme`; `THP INTEL B580` gets `Extreme` at 1080 but `High` at 1440.

### stripped/gs budgets and distant trees

- `instancebudget.xml`: three tiers (lines 19-23): `Quality="high"` (comment: Anaconda and PC) `ProceduralSize="4"`, `medium` (Scorpio and Lockhart) 1.6, `low` (Durango) 1.3; `UnknownSize 1.3` everywhere.
- `routebudget.xml`: memory budgets per route range, "baselined as Durango values"; `Barnfind Interior Routes` is the only entry with a `SizeHQ` (440,401,920 vs 283,115,520 bytes); two `Dev Routes` lines are commented out.
- `distanttrees/*_templates.xml` (4 seasons, 118 sprite templates, 740 material parameters each): impostors use `ImpostorInputsFramesXY_Colour 4` and `_Depth 6`; the 6 `Leaf*DurangoScale` parameters are 1 and all leaf wind amplitudes 0 (distant trees do not sway); `DistantColourBlend`, `NormalDistanceFader`, `TransmDistanceFader` start and end at 5000.

## Every commented-out setting

| File | Line | Commented-out content |
|---|---|---|
| `media/TargetHardwareProfiler.xml` | 19 | `GpuNameMapping SearchSpec="/1002/15c8" DeviceName="THP AMD Phoenix2"` |
| `media/TargetHardwareProfiler.xml` | 20 | `GpuNameMapping SearchSpec="/1002/1638" DeviceName="THP AMD Cezanne"` |
| `media/stripped/gs/routebudget.xml` | 9 | `Budget Size="0" Name="Dev Routes" ... RouteRange="1-40"` |
| `media/stripped/gs/routebudget.xml` | 11 | `Budget Size="0" Name="Dev Routes" ... RouteRange="500-999"` |
| `media/tracks/brio/oceanbounds.xml` | 30 | `Box X_Min="-11624" Z_Min="-5586" X_Max="-6184" Z_Max="-2038"` |
| `media/weather/SkyZonesEffectsDefinitions.xml` | 54 | whole bundle `VolcanoEffectsWinter` (`AMB_Cam_Volcano_BlownSnow_01` with 8 stop surfaces) |
| `media/weather/SkyZonesEffectsDefinitions.xml` | 94, 101, 108 | `Effect Name="AMB_Cam_Farmland_BlownDust_01"` in TropicalStormEffects1, TropicalStormEffects2, CityDome_Effects |
| `media/weather/SkyZonesEffectsDefinitions.xml` | 219 | whole bundle `DLC2_Tropical_Storm_Effects` (`WTHR_TropicalStorm_Falcon_CamAttached`) |
| `PopcornFX.zip/EffectsPresence.xml` | 4 | `Effect Name="FestMain_Fireworks_Show_01"` (scenario race inclusion) |
| `PopcornFX.zip/EffectsPresence.xml` | 9, 79, 84 | placeholders `effectsNotOnLow`, `effectsNotOnHighAndBelow`, `effectsNotOnUltraAndBelow` |
| `media/cars/_library/DefaultLightControllers.xml` | 99-199 | 12 empty controller slots ([list](#cars_library)) |

The other comments are labels (section names, the light-controller manual, GPU sample counts in `TargetHardwareProfiler.xml`, history lines in `THPConfig.xml`, leaf-type legends in `InstanceProperties.XML`, the `bloomWeights` component legend at `DefaultTrackSettings.xml` line 954).

## Switches that are off

0/1 or true/false values in readable XML whose name or element contains Enable, Use, Is, Allow, Show or Visible:

| File | Switch | On | Off |
|---|---|---:|---:|
| `DefaultTrackSettings.xml` (and both HomeSpace02 copies) | `Fog/Settings*/Enabled` | 1 | 7 |
| | `PatchyFog/Enabled`, `CircleSettings_*/Enabled` | 0 | 66 |
| | `imageBasedLighting Enable`, `homespaceCamLightDirOffset Enabled` | 0 | 2 |
| | `TonemapEnabled`, `bloomEnable`, `cockpitBloomEnable`, `lightRays enabled` | 4 | 0 |
| `LensFlares.xml` | `DynamicTriggerEnabled` | 90 | 37 |
| `SecondaryMotionSystem.xml` | `Layer Enabled` | 32 | 2 |
| `timeofday/TimeOfDay.xml` (not read) | `lightrays enabled / reducedRes / debug` | 2 | 1 (`debug`) |

In the `.ppr` sky data: `DebugOnly` (Brio 48 on), `LightRays.Enabled` (Brio 106 on / 97 off), `Debug.Visualize*` (all 9 off in all 348 skies), `Clouds.SunShadowUseDirectOffset` (off in all), `Time.UseSkyFrameTimeScale` (off in all 203 Brio skies), `EnvironmentWetness.ForceWetness` (off in all 4 weather seasons).

## The 4s and 5s

Count: numeric literals whose value is exactly 4 or 5 (`4`, `4.0`, `4.000000`, `5.00`, ...) outside comments, in the 45 readable configs of the [inventory](#file-inventory). **370 fours on 365 lines and 382 fives on 376 lines; 722 lines hold at least one.** Comments hold 22 more. Names whose index is 4 or 5 (`Settings4`, `CircleSettings_5`, `StartFade4`, `InputToParamCurveOutput4`) are not counted; there are 8 such names per TrackSettings file and 52 in `SecondaryMotionSystem.xml`.

Where they are and what they mean:

| Group | 4s | 5s | What the value is |
|---|---:|---:|---|
| `Water.zip` `CrashRaw/HeightRaw/NoiseRaw.xml` | 131 | 131 | entries of number tables (wave/crash curves); the counts are a property of the data, not settings |
| `Water.zip/OceanSettings.xml` | 54 | 54 | per-season tuning repeated over 30 sets: `VertexNoiseSpeed 4/5`, `SidewaysDepthScale 5`, `NormalDepthScale 5`, `HeightOctaveHeight 4`, FFT `WindSpeed 4/5`, `FoamDissipation 4`, `FoamHeightScale 4`, `CausticIntensityGreen 4`, `CarReflectionDistance 5` (global) |
| `distanttrees/*_templates.xml` (4 files) | 127 | 116 | 96 + 96 are `DebugAtlasCell` indices (debug atlas positions, 24 each per file); `ImpostorInputsFramesXY_Colour 4` (impostor captured from 4x4 views), `MediumDOPower 5`, `UberFoliageTexturesParamTransmissiveScale 5`, `AtlasTexture type 4` (= "World Tint" per the file's legend), one `atlas_index` of each |
| `CropLayouts.txt` | 0 | 20 | crop field layouts: `Rows 5`, `RowClimb 5` |
| TrackSettings (3 files) | 18 | 16 | `Fog Version 4`, `Cubemap Version 4`, `Crowds Version 4` (format versions); `GrassLODDist 4`; `dofFocalDistance 4`; `bloomPersist 4` and `cockpitBloomPersist 4` (Default only); `bloomWeights z 4` ("LargeCap"); `GlobalSpecularLevel 5`; `PatchyFog DistanceBetweenSheets 5`; `cockpitBloomWeights z 5`; `Crowds lod0 5`; `lightRays length 5`; `screenAreaDistances mirror 5` (Default); `SunSpecularScale 5` (Home) |
| `GlobalCarAttributes.xml` | 11 | 13 | 9 x `Version="4"` on rain tuning blocks (lines 22-25, 32, 35-37, 42); `RainDropLife 4/5` (seconds); 8 x `DryingDelay 5`; `CollObjMinSpeedChangeToDamage 5`; `SnowDynamic RainDropParticlesPerSecond 5` |
| `SecondaryMotionSystem.xml` | 9 | 7 | speed curve inputs (mph) `InputToParamCurveInput2 4`, `InputToParamCurveInput0 5` |
| `ShakeBones.xml` | 3 | 1 | bone wobble limits: `maxVal 4` on the two antenna bones and `boneShifter_001` (rotation, units not stated), `5` on `boneNet_l` `translateY` under `Camera name="SpectateCam"` (a translation) |
| `dynamicpost/Presets.xml` | 4 | 0 | vignette `Bottom ScaleY 4.0` in the four default vignettes |
| `LensFlares.xml` | 0 | 9 | `Ring DetailSeed 5`, `Iris OutlineIntensity 5`, `LensTexture IlluminationRadius 5` and `Falloff 5` |
| `timeofday/*.xml` (not read) | 5 | 9 | key values and `numKeys="5"` on 3 tracks; `dofFocalDistance 4`, `key_dark 4` |
| `instancebudget.xml` | 1 | 0 | `ProceduralSize="4"` for the `high` tier (Anaconda and PC): instance memory multiplier |
| `IKAnchorBones.xml` | 1 | 0 | `SteeringFamily="4"` (an enum) |
| `DensityValues_Default.xml` | 2 | 2 | traffic density `id` 4 and 5 (`dirt`, `freeway`) |
| `PopcornFX.zip` `AudioEventsList`, `InstanceProperties` | 4 | 4 | event IDs 4 and 5; TOD window hours (`End="4:00"`, `Start="5:30"`); `Leaves_Type 4`... |

So: no readable config uses 4 or 5 as a quality level, tier count or shadow-cascade count. The binary `.ppr` data has `MipToEndCubeClamp = 4` (cubemap mip clamp). Tier counts are elsewhere and named: 6 presets in `THPConfig.xml`, 4 levels in `EffectsPresence.xml`, 3 tiers in `instancebudget.xml` ([next section](#quality-tiers)).

## Quality tiers

| Where | Tiers | How selected |
|---|---|---|
| `media/THPConfig.xml` | 6 named presets: `VeryLow`, `Low`, `Medium`, `High`, `Ultra`, `Extreme` | first-run default per GPU profile and monitor height |
| `PopcornFX.zip/EffectsPresence.xml` | 4 levels: `Low`, `Medium`, `High`, `Ultra` (exclusion lists; `Extreme` and `VeryLow` not listed) | particle quality setting (inferred) |
| `Water.zip/OceanSettings.xml` | tags `Config.ShaderQuality.Ultra`, `Config.ShaderQuality.Extreme`, `Config.Anaconda30Hz` | shader quality setting; Ultra/Extreme get 3x the simple-optics distance |
| `media/stripped/gs/instancebudget.xml` | `high` (Anaconda, PC), `medium` (Scorpio, Lockhart), `low` (Durango) | platform |
| `media/tracks/DefaultTrackSettings.xml` `SurfelCellDataSettings` | `HighQuality` / `LowQuality` per platform (`PC`, `Durango`, `Scarlett`) | GI quality (inferred) |
| `media/stripped/gs/routebudget.xml` | `Size` / `SizeHQ` (barn-find interiors only) | high-quality memory mode (inferred) |
| `TimeOfDay*.ppr` | `Files.NameOverride` / `Files.NameOverrideHiQ` (HiQ unused in FH6 skies) | |

## Limits that look conservative

Not proof that raising them works; these are the numbers a visual mod would try first.

| File | Setting | Value | Note |
|---|---|---|---|
| `DefaultTrackSettings.xml` 944-945, 962 | `GrassFadeStartDistance` / `GrassFadeEndDistance` / `GrassMaxNumShells` | 75 / 100 / 16 | grass ends 100 m out |
| `DefaultTrackSettings.xml` 992 | `Crowds VisibleDistance` / `VisibleDistanceForModel` / `SpriteDistance` | 250 / 100 / 60 | |
| `DefaultTrackSettings.xml` 1004 | `ShadowEnds InGameShadowEnd` | 85 | probably overridden by the shadow quality setting (inferred) |
| `DefaultTrackSettings.xml` 963 | `Cubemap FarDistance` / `MeshLimit` | 350 / 150 | Home: 250 |
| `DefaultTrackSettings.xml` 1035 | `screenAreaDistances mirror` | 5 | |
| `DefaultTrackSettings.xml` 1043 | `DXRAnimatedModelDistance` | 100 | |
| `Water.zip/OceanSettings.xml` 4, 10 | `SimpleOpticsDistance` / `FFTPerlinBlendDistance` | 250 / 500 (750 / 1000 on Ultra and Extreme) | |
| `Water.zip/OceanSettings.xml` | `MaxTessellation` / `TessellationDistance` | 12 / 50 | |
| `PopcornFX.zip/PopcornBanks.xml` | `AcquireRange` | 100 for 660 of 663 effects | |
| `hdrskies/Forte_*` | spherical frame size | 2048 | showcase skies use up to 8192 |
| `distanttrees/*` | `NormalDistanceFader` / `TransmDistanceFader` | 5000 / 5000 | |

## PC versus console

| Where | PC | Console |
|---|---|---|
| `DefaultTrackSettings.xml` 1044 `SurfelCellDataSettings` | High: `MaxSupportedLODs 1`, `BounceLODOffset 0`; Low: 1 / 1 | Durango: same as PC; Scarlett Low: `BounceLODOffset 0` (better than PC Low) |
| `instancebudget.xml` | `high` tier, `ProceduralSize 4` (shared with Anaconda) | Scorpio/Lockhart 1.6, Durango 1.3 |
| `OceanSettings.xml` | Ultra/Extreme shader quality: 750 / 1000 | `Config.Anaconda30Hz` also gets 750 / 1000 |
| `distanttrees/*` | | 6 `Leaf*DurangoScale` parameters, all 1 (no difference) |
| `routebudget.xml` | | budgets "baselined as Durango values" |
| `RenderScenarios.zip` (sizes only, encrypted) | `PC/Global.xml` 7,459 bytes | `XboxOne/Global.xml` 3,882 |
| `GameTunableSettings.zip` (encrypted) | `UserConfigOptions.xml` 39,290 bytes | `UserConfigOptionsXbox.xml` 12,934 |

`RenderScenarios.zip` plain sizes, PC vs XboxOne (bytes): Global 7,459 / 3,882; PlayerHouse and PlayerHouseCharacterCustomizer 1,694 / 1,384; Mainstage 1,906 / 1,627; Homespace 2,223 / 1,946; PlayerHousePhotoMode 1,851 / 1,622; AutoVistaPhotoMode 1,745 / 1,541; Race and RaceReplay 1,228 / 1,071; PostRace 1,177 / 1,053; WhitespacePause 2,871 / 2,748; WhitespaceSingleCar 2,466 / 2,362; PreRace_321 866 / 778; HomespaceCharacterCustomizer 1,930 / 1,807; Freeroam and FreeroamReplay 360 / 336; PlayerLOD0 257 / 237; Barnfind 832 / 832; 6 others within 6 bytes (InWorldCarSelect, Map, PhotoMode, RenderDisable, WhitespaceMultiCar, WhitespaceWheelSpin; three of them are slightly larger on XboxOne).

## Duplicated settings with different values

| Where | Duplicate | Values |
|---|---|---|
| `DefaultTrackSettings.xml` lines 932 and 953 | `bloomPersist` | 0.000000, then 4.000000 (comment `Bloom_LargeBlurCutoff`) |
| `HomeSpace02TrackSettings.xml` | `bloomPersist` | 0.000000 twice |
| `GlobalCarAttributes.xml` line 23 | `BigRainDropPercent`, `RainDropLife` (same element) | 0.3 / 0.1; 2.0 / 3.0 |
| `timeofday/TimeOfDay.xml` line 3 | `bloomWeights3` | 1.000 twice |
| `EffectsPresence.xml` Low list | 3 effects listed twice | same |
| `DefaultTrackSettings.xml` vs `dynamicpost/Presets.xml` | cockpit filmic `white` | 11.0 vs 5.5 (main: 11.0 vs 10.999998) |
| `DefaultTrackSettings.xml` vs `HomeSpace02TrackSettings.xml` | 25 settings | e.g. `SunSpecularScale` 1000 vs 5, `bloomCutoff` 0.9 vs 0.32, filmic `white` 11 vs 1.5 |
| `OceanSettings.xml` `Forte_*` vs `Forte_*_Backup` | FFT and Perlin blocks | calmer live values ([above](#waterzip)) |
| `tracks/HomeSpace02TrackSettings.xml` and `tracks/homespace02/TrackSettings.xml` | whole file | identical (MD5 `d69c2990e88adf157c0ef81105872303`); only the first was opened |

## Leftovers from earlier games

Identified by names that match nothing on disk or in this game's map; the attribution to earlier games is inferred.

| File | Leftover |
|---|---|
| `dynamicpost/Presets.xml` | presets `frenchcoast`, `italiancoast`, `provence`, `tuscany`; grades `DryDay`, `Wet`, `NightGeneric` (not on disk) |
| `timeofday/TimeOfDay.ppr` | 24 sky names not on disk (`Woodstock_Sky_01..04`, `Woodstock_Night_*`, `Expedition_*`, `DustStorm_01/02`, `Storm_01/02`, `Sunset_01/02`, `PG_CarParkSunny_360_02`, ...) and the 4 `IE_Section1..4_4k` HiQ skies |
| `timeofday/TimeOfDay_Brio.ppr` | `BeautifulArea_Midday/Night/Sunrise` (60 skies) and `Woodstock_Sky_01` (4) name sky files that are not on disk |
| `Water.zip/OceanSettings.xml` | 22 season sets named `woodstock_*`, `Sunrise_*`, `Opus`, `RED_summer` |
| `Particles.zip/DefaultTrack.xml` | Alps, Bathurst, Laguna, Prague, Yas effects |
| `weather/StormEffects.xml` | tracks 800, 806, 808 |
| `weather/Presets_Island.xml` | cloudscapes missing from `CloudDefinitions.xml` |
| `Sky.zip/CloudDefinitions.xml` | 6 of its 7 texture sets (`Cloud5`, `Cirrus1/2`, `StormCloud`, `StormCloud1/2`) have no file in `Sky.zip`; only `Cloud6` has one (its `CloudShadow`) |
| `SkyZonesEffectsDefinitions.xml` | DLC1/DLC2 bundles, Spectrum track surfaces |

## Open questions

- Are the `TimeOfDay*.xml` files read anywhere (photo mode, Homespace, a later load)? The capture ends during world loading.
- Does the game honour `mediapc` overrides for `tracks/*.xml`, `lensflare`, `weather`, `dynamicpost`, `cars/_library` and `.ppr` files? No probe was seen; the startup listing of `mediapc` means a test needs a real file in place plus a capture.
- What is the `x64` folder probed next to `timeofday` (both layers) for?
- Which `TimeOfDay*.ppr` drives the open world? Both are opened; the Brio file has the `Forte` skies (inferred: Brio).
- Is `dynamicpost/Presets.xml` applied, given its legacy names?
- Which of two duplicates wins (`bloomPersist`; the line-23 rain attributes), and does the game use the `DetailBluIntensityAmount2` value?
- Are light-controller register names case-sensitive (`DaytimeRL` vs `DayTimeRL`)?
- Do per-car light controllers replace `DefaultLightControllers.xml`, or only fill what a car lacks?
- Does a `.ppr` value patch load (no checksum seen, untested)?
- How do the old bloom settings in `DefaultTrackSettings.xml` combine with the `.ppr` "new bloom" (`NewBloomActivate = 1`)?
- What do the method-22 archives contain (`Rendering.zip/FilmGrain.xml`, `UserConfigOptions.xml`)?

## Regenerating

From the repo root, with Python run as `python -I`:

1. `notes/knowledge/scripts/cutdata_gather.py`: stock copies into `work/knowledge_x/cut-data/stock/` (read-only on the game).
2. `notes/knowledge/scripts/cutdata_census.py`: the per-file table and `_analysis.json` (4s/5s, comments, switches, duplicates).
3. `notes/knowledge/scripts/cutdata_pprdec.py <file.ppr> --types --dump 100000 > dump.txt`: decode a `.ppr`; `--grep <name>` for one setting.
4. `notes/knowledge/scripts/cutdata_pprsky.py dump.txt [comma-separated keys]`: one line per sky block.
5. The procmon queries (`_opens.py`, `_around.py`, `_qdir.py`) and one-off checks live in `work/knowledge_x/cut-data/` and read `work/procmon/session_2026-11-15_124044_fh6.csv`.

## Fact-check notes

Second pass over this page on 2026-11-21, re-reading the stock copies in `work/knowledge_x/cut-data/stock/` (the 14 mod-replaced files were confirmed byte-identical to the Deploy-Mod vanilla backups; the other 19 to the live game files), the live archives, a fresh full-curve decode of both `TimeOfDay*.ppr` files, and a fresh scan of `work/procmon/session_2026-11-15_124044_fh6.csv` (2,143,214 events, 8,232 `CreateFile` paths under `Content`, both confirmed). About 60 claims were checked. Confirmed as written, among others: all `DefaultTrackSettings.xml` line numbers and values cited, the 25/11/2 setting differences against HomeSpace02, the HomeSpace02 MD5, `bloomPersist` 0/4, `DetailBluIntensityAmount2`, the 0xCDCDCDCD `WindDirection z`, the lens-flare layer, trigger and brightness counts, all 50 `slew="0.0"`, the 7 `DaytimeRL` lines and 12 empty controller slots, the strict-parse failures (`GlobalCarAttributes.xml` 23, `TimeOfDay.xml` 3, `DefaultOverlaysHierarchy.xml` 51, `AudioEventsList.xml` 12), the THPConfig/TargetHardwareProfiler counts (84 profiles, 89 mappings, 198 results, preset/FPS/TSR tallies and the three oddities), the photo-preset constants, the PopcornFX bank and quality-list counts, the OceanSettings sets and override lines, the hdrskies frame counts and sizes (except below), the method-22 entry counts and plain sizes, the `.ppr` sky counts (203/145, 48/13 debug, NameOverride splits, lens-flare distribution, vignette, aurora, debug switches, exposure bias), the weather chances, the 4s/5s counts for 19 of the 45 files (recounted independently, identical), and every procmon time in the reads table.

Corrected in place:
- Header: "most loose configs rewritten by the 2026-11-19 update" -> 9 of the 19 unmodded loose files carry a 2026-11-19 modified time; update vs repair not recorded.
- `TimeOfDay.ppr` `Files.NameOverrideHiQ`: 4 skies (`IE_Section1..4_4k`), not 3.
- Brio LUTs with a non-zero weight in non-debug skies: 16, not 15; `Forte_DaylightSoftToe` is in 5 skies (not 2) and `Forte_NightFilmStock_City` (1) was missing. The decoder's `--dump` truncates curves after 10 points, which is the likely cause; the note now says so.
- `TimeOfDay_Brio.ppr` record count with the current decoder: 54,063 (54,207 came from an earlier build).
- Light-controller manual: 21 instruction forms / 20 opcodes, not 22.
- `GlobalCarAttributes.xml` line 23: the claim that every other attribute has a `Puddle` twin was false (5 do); `PuddleRainDropLife` exists nowhere in the file. The 4s table had 7 `Version="4"` blocks; there are 9.
- `weather/Presets.xml`: 11 `AllowedTransition` lines, not 15.
- hdrskies: `numFrames` = frames + 1 holds for 32 archives, not `StarScape` (2 frames numbered from 0000, `numFrames` 2); `Forte_Garage_01` spherical frame is 8192 x 4096, not 4096.
- `Sky.zip`: 7 texture sets are named, 6 have no file (was "7 of 8"); `TCInit.txt` added to the entry list.
- `DefaultOverlaysHierarchy.xml`: 367 mappings (355 named, 353 distinct, 12 prefix), not 355 overlays.
- `RenderScenarios.zip` size list was missing `HomespaceCharacterCustomizer` (1,930 / 1,807) and `PlayerLOD0` (257 / 237).
- Method-22 stored sizes are 528 x n + 36 for all 610 entries (61 larger than plain), rather than "steps of 528".
- `ShakeBones.xml`: the 5 is a translation on `boneNet_l` under `SpectateCam`; a third `maxVal 4` is `boneShifter_001`.
- PopcornFX: 663 bank paths all exist; 55 of the 718 `.pkfx` are in no bank (the old wording implied all 718 were referenced).
- "No override check for tracks": narrowed to the track settings XMLs; folder-level `mediapc/tracks/...` probes do exist, and the startup listing showed only `colourgrades`, `PostEffects`, `TimeOfDay`, `UI`, `UI.zip` in `mediapc` at the time.

Gaps filled: the half-float reading of `.lut` files (`Default.lut` decodes as an identity table, 0..100, red fastest); the stock `BlackAndWhite` and `MonoHigh` photo presets; `IrisTestPent1` as the only pentagon texture; `IKAnchorBones.xml` read at 12:43:03.27; the opcodes the controllers actually use; the 7 controllers behind the `DaytimeRL` lines; lens-flare peaks split by `DebugOnly`; Ultra/Extreme already using the 750/1000 water distances.

Opportunities (proposed separately for this topic), checked against the same data:
- LUT colour-grade mod: supported. The 40/18/17/16 sky counts are right, the header and size are right, the half-float reading is now well supported, and per-file `mediapc/colourgrades/*.lut` overrides were opened in the capture. 16 LUTs carry weight in non-debug Brio skies, so a complete grade should cover the 16, not 4.
- Trim RosySunsets to its LUTs: supported by the capture (the three `mediapc/TimeOfDay` XMLs were listed at 12:40:52.84 and never opened; they differ from stock, so they were meant to change something). The capture ends at 12:43:17, a few seconds after the HomeSpace02 data was opened (12:43:10-11), so a later read is still possible (unverified).
- Lower `.ppr` lens-flare intensity: the "75 or 130 in 92 skies, plus a day curve in 56 more" wording double-counts. Correct figures: constant 75 in 28, constant 130 in 8, the 0 -> 75 -> 0 day curve in 56 (92 skies in total peak at 75 or more; 87 of them are non-debug). The XML values cited (`LensFlareIntensity 0.4`, `Default` `Brightness 8`) are right.
- Filament-bulb `slew`: values right (all 50 at 0.0; header documents 0.1). Whether per-car controllers override the defaults: (unverified).
- Longer detailed water: values right, but on Ultra/Extreme shader quality the game already uses 750/1000, so raising the base only helps lower shader settings unless the override values are raised too. No `mediapc` probe touching `Water` was seen.
- One offline capture to settle `mediapc` coverage: sound. The test files must be in place before launch, since the game lists `mediapc` once at startup.
- Monochrome photo preset: largely exists already. `BlackAndWhite` is Color 0, Contrast 0.65, Vignette 0, close to the proposed values; `MonoHigh` is Color 0, Contrast 0.9. A mod would only be needed for a darker variant.
