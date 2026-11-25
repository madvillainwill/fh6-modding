# AtmosphereMax

Visual overhaul, rebased onto the current game files: farther and denser grass, deeper fog, rain, dust and debris. Bloom, god rays and lens flare are all switched off (I found the glare awful), and the extra fog banks are back to stock. Heavy on FPS; Lite is the same look without the FPS hogs.

- **Credit:** see Credits in the main README.
- **Built by** `tools\make_atmospheremax.py` from the current stock files plus only AM's intended edits, so line endings, key spellings and everything AM didn't mean to change stay as the game ships them. Don't edit these files by hand; change the script and rebuild.
- **Layer:** `media\` (in-place replacement; Deploy-Mod backs up the originals). Whether the game reads these folders from `mediapc\` is unverified.
- **FPS warning:** the author's own changelog calls it an aggressive preset ("FPS drop possible on weak PCs") and 2.3.1 is a hotfix for an FPS collapse and rare hard freeze when breaking many trees in one forest. Expect a real cost: 36 grass shells drawn to 320 m, all 65 PatchyFog circles, 12 cubemap faces per frame, RT/surfel LODs raised, debris counts up to about x12. Measure FPS before and after in free roam (forests, rain).
- **Calm + clean pass** (`tools\make_atmosphere_calm.py`, then `tools\make_atmosphere_clean.py`, both run after the build): bloom fully off (7 lines, cockpit too), light rays off, lens flare 0 (cockpit too), no `LensFlares.xml` shipped, and fog Settings1-7 + PatchyFog back to the stock blocks (they made a hard half-screen edge). The numbers below are AM's own edits; these lines win over them.

## What it changes (concrete numbers)
- `tracks\DefaultTrackSettings.xml` (377 values): grass LOD 0 -> 2, LOD distance 4 -> 9, fade 75/100 -> 195/320 m, shells 2/16 -> 5/36, height x1.09, collidable drop distance 450 -> 620; fog Settings1-7 and PatchyFog (65 circles) enabled, density 1 -> 1.68, height fog 0.0013 -> 0.0045, warmer fog colour; image-based lighting on (ambient 1.10 -> 1.48, direct 0.31 -> 0.43); light rays 1 -> 6.2 intensity, 5 -> 19.5 length; sky 1.4 -> 2.05; sun specular 1000 -> 1590; global specular 5 -> 7.5; lens flare 0.4 -> 1.0 (cockpit 0.9); bloom scale 0.6 -> 1.42, weights (1.7, 0.7, 4, 1) -> (3.45, 1.42, 12.5, 1.75), cockpit bloom 0.3 -> 0.85; filmic exposure 0 -> 0.19, adaptive keys 18/85 -> 20/95; shadow end 85 -> 95; cubemap faces per frame 6 -> 12; RTAO 2.0 -> 2.6; DXR animated model distance 100 -> 180; surfel LODs 1 -> 3; wet roads (puddle range 0.2 -> 0.58, gloss 0.9 -> 0.995); wind (amplitude 0.2 -> 0.98, gusts on, speed 1.45 -> 3.65); crowds (distance 250 -> 320, size 1024 -> 1536); streaming chunk 1 -> 2 MB.
- `tracks\brio\distanttrees\*_distant_tree_templates.xml` (48/38/38/40 values): distant-tree fades 100/200 -> 145/310, wind sway on, brighter translucency, wet gloss 0 -> 0.65, cherry trees pinker.
- `tracks\brio\brio_ambience.xml`: 15 emitters `EMT_Tree_Large_Coniferous` -> `Corniferous` (the spelling the game's audio event registry uses).
- `physics\BreakEffects.xml` (27 values): prop debris up (concrete/stone 30-50 -> 370, sparks 150 -> 355, glass 50 -> 120), foliage dust 30 -> 16 and splinters 50 -> 26.
- `physics\TireEffectsDefinitions.xml` (rebased by hand onto the 11-05 file): PG's commented-out dust trails back on 15 dirt/gravel/sand surfaces (range 600 -> 720), Sand_Wet dust/water/Sand_Permawet, Leaf_Road leaves, cherry-blossom debris, grass debris on the 4 main grass surfaces, water spray on 5 water surfaces; dust alpha about x6 (capped at 0.88), debris amounts about x2-4, mud 80 -> 108, tyre smoke threshold 0.02 -> 0.0018, water spray threshold 0.55 -> 0.18 (0.207 on two gravel roads). 153 values plus those blocks. (Leaf_Road and Sand_Permawet name effects this game doesn't have; see below.)
- `physics\RaceEffectsPresence.xml`: festival fireworks uncommented, plus tropical-storm rain, volcano blown snow and farmland blown dust camera effects. **None of these 4 effects exists in this game** (see below), so this file is expected to do nothing.
- `weather\SkyZonesEffectsDefinitions.xml`: VolcanoEffectsWinter and DLC2 tropical-storm bundles uncommented; blown dust in 10 bundles, storm rain in TropicalStorm1/2. Every effect this newly turns on is missing from the game, so it's expected to do nothing.
- `weather\StormEffects.xml`: the 4 season/track `<Conditions>` removed (storm camera effects everywhere, all seasons). Its 4 storm effects are also missing from the game, so this too is expected to do nothing.
- `weather\Presets.xml`: torrential rain threshold 1.0 -> 0.48; `weather\Presets_Island.xml`: the same RainDefinition added.
- `cars\_library\GlobalCarAttributes.xml` (100 values on 21 lines): rain light 12 -> 44; rain/snow drops about x1.57 bigger, far more particles (e.g. 180 -> 605/s), lens water and blur up.
- `cars\_library\SecondaryMotionSystem.xml` (7) and `ShakeBones.xml` (38): more body/part shake (antenna, mirrors, wings, wipers, shifter).
- `lensflare\LensFlares.xml`: AM made flares about x1.95 brighter, anamorphic up to x4.7 (its changelog said "+15%"). Not shipped anymore: flares are off.
- `PhotoModeEffectPresets.xml` (13): Soft/Natural/Vintage/Macro presets slightly darker, vignette 0.91 -> 0.80.
- `stripped\gs\instancebudget.xml` (2): PC high-quality route overhead 1.3 -> 1.45 and 4 -> 5.5.

## Deliberately NOT shipped / kept stock
- `physics\NatalSurfaceTypes.xml`: AM's copy is corrupt (7 off-road surfaces lost their opening tag and friction lines). Never ship it.
- `tracks\HomeSpace02TrackSettings.xml` and `tracks\homespace02\TrackSettings.xml`: they force open-world lighting onto the garage/menu (sun specular 5 -> 1420, filmic white 1.5 -> 11.8). Stock kept.
- `tracks\homespace02\HomeSpace02_ambience.xml`: byte-identical to stock (no-op).
- Any `TimeOfDay` file: RosySunsets owns TimeOfDay. The changelogs/readmes (`.txt`) are docs.
- In DefaultTrackSettings: AM's speed-blur boost (DetailBlurAmount1-3 0.06/0.12/0.18 -> 0.1/0.2/0.3, IntensityAmountFinal 1.8 -> 3.1, MPHForMaxBlur 60 -> 50, DetailBlurScale 0.25 -> 0.6) is reverted to stock (not advertised), and stock's key spelling `DetailBluIntensityAmount2` is kept (AM renamed it).
- In TireEffects: stock's `Surface_Sand_Master_Thick` on Astra_Sand_Deformable_White and the ground-cover GrassAmountSize values (1, 1.25 / 1, 0.75) are kept; AM's older base predates them.

## Effects this game doesn't have (checked 2026-11-15)
The game spawns particle effects by name from `media\PopcornFX.zip` (`PopcornBanks.xml` maps each name to a `.pkfx` in the archive). Of the names AM turns on, only `Surface_Dust_Trail` is there. `Surface_Leaf_Road`, `Surface_Sand_Permawet`, `AMB_Cam_Farmland_BlownDust_01`, `AMB_Cam_Volcano_BlownSnow_01`, `WTHR_TropicalStorm_Rain_CamAttached`, `WTHR_TropicalStorm_Falcon_CamAttached` and `FestMain_Fireworks_Show_01` have no registry entry and no `.pkfx` in any game archive (they look like older Horizon names). Stock already references names like these (9 of 11 camera effects in SkyZones, all 4 in StormEffects, `surface_dirt` in TireEffects), so the game evidently ignores an unknown name. Expect those edits, and so RaceEffectsPresence, SkyZones and StormEffects as a whole, to do nothing. They're shipped because the plan lists them. RaceEffectsPresence is the one place where stock has no such reference, so if the game crashes when an event or race starts, remove that file first. `--report` reprints this check on every build.

## Caveat: GlobalCarAttributes base
The game rewrote `cars\_library\GlobalCarAttributes.xml` on 2026-11-14 (same size, 15,762 bytes, as the 2026-09-08 copy in the baseline snapshot; no hash was recorded then). The build uses that file, and every line except the rain/snow/lens ones matches AM's base, so it's very likely stock. Still, Deploy-Mod's backup of it is whatever is on disk when you install. If a game repair rewrites it again, the build stops on the SHA256 pin until you review it.

## Rebuild (after a game update)
```powershell
python -I tools\make_atmospheremax.py "E:\XBOX\Forza Horizon 6\Content" work\incoming mods --report work\incoming\_scratch\AtmosphereMax-rebase\diffs
```
It refuses to build if a stock file changed since it was verified; review the change, then add `--allow-stock-change`. Then press `F` in the menu (or `Deploy-Mod -Reinstall`).

## Install / remove
Use `Install-Mods.cmd` (pick it by number; `A` skips opt-in mods), or `.\scripts\Deploy-Mod.ps1 -ModPath .\mods\AtmosphereMax` / `.\scripts\Restore-Vanilla.ps1 -ModName AtmosphereMax`. Untested in game.
