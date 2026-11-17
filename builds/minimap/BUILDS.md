# VCCC-Minimap builds

Every `UI.zip` build of `mods\VCCC-Minimap\mediapc\UI.zip`. Each changes only what's listed versus the build it's based on. All are packed with `tools\fzip_repack.py` (4096-byte layout) and checked with `tools\fzip_compare.py`; text edits go through `tools\xml_edit.ps1` (every edit must match exactly, and the result must still parse).

| Build | Based on | Status | Change | Git tag | SHA256 (first 16) |
|---|---|---|---|---|---|
| `UI_00_linkleft.zip` | — | ✅ good | original VCCC link_left build | `minimap-00-linkleft-good` | `EA728F91CCF3E4E7` |
| `UI_01_pad6.zip` | 00 | ✅ good | `HUDAnnaControl.xaml`: root margin `-126,0,0,-55` → `7,0,0,7` (6 px padding at 66% HUD, default safe area) | `minimap-01-pad6-good` | `DF87A8A9EF17C2CB` |
| `UI_02_speedzoom.zip` | 01 | ❌ no visible effect (loads fine) | MinSpeed 2→24, MaxSpeed 50→27, MinDistance 500→250, MaxDistance 700→600 | `minimap-02-speedzoom` | `9C2CFEE6D2C637BD` |
| `UI_02b_fovzoom.zip` | 02 | ❌ no visible effect (loads fine) | distance back to stock; MinFOV 55→27.5 | `minimap-02b-fovzoom` | `DB260F1B26F28F4C` |
| `UI_03_blackdot.zip` | 02 | superseded by 05 | player arrow → opaque black vehicle-atlas circle | — | `68677D6847F23FBD` |
| `UI_04_logo.zip` | 03 | superseded by 05 | logo out of the scaled box, 300×300 | — | `0C3768EF7D992834` |
| `UI_05_combo.zip` | 01 | ✅ good (rollback point): played on it from 2026-11-14 with no crashes (later notes were only cosmetic: loading-icon colour, video jitter) | `HUDAnnaControl.xaml`: map width 840→756 (−10%); zoom-out probe: Min/MaxDistance fixed 1050 (1.5× stock max) and MaxiumProjectionSize 2400→3600; speed/FOV stock. `MapIncludeHudVehicles.xml`: you = grey-dot shape (`pos_remote_player_default`, atlas 2×2) at size 11 (1.5× the 7.33 grey dots), black at 50% (a=128). `Shared_LoadingScreens.xaml`: logo 150→300. `Loading.xaml`: loading video fills the window (out of the scaled box, UniformToFill); logo moved to the real bottom-right corner. `A_Splash.xaml`: welcome video fills the window. | `minimap-05-combo`, `minimap-05-combo-good` | `920B1A6803CDD546` |
| `UI_06_tall.zip` | 05 | ⏳ built, untested (risky) | map height 342→410 (+20%). Heights above 380 crashed in the minimap chat. | — | `D4A9D2EA55102EC2` |
| `UI_07_zoomin.zip` | 05 | ✅ zoom works (installed; you asked for 50% more, so the projection size is the real lever) | map zoomed in 50% vs 05: `MaxiumProjectionSize` 3600→1800 (stock 2400) and Min/MaxDistance 1050→525. Distance and FOV alone did nothing in 02/02b, so the projection size is the likely real lever. If 07 shows no change either, the zoom isn't reachable from XAML. | `minimap-07-zoomin` | `16E7DE55D92C4831` |
| `UI_08_big.zip` | 07 | ⚠ loads and size/arrow/green friends are fine, but the map starts zoomed in, zooms out far as you speed up, then stays out | `HUDAnnaControl.xaml`: zoom in 50% more (`MaxiumProjectionSize` 1800→900, distance 525→262.5); map 756×342 → **680×410** (−10% wide, +20% tall; ⚠ above the 380 height that crashed before). `MapIncludeHudVehicles.xml`: you = the game's player arrow (triangle, `pos_local_player`, 4x4 atlas) at 33, black 50%, turns with the car (`TransformIconOrientation`); friends + convoy green (0,230,70) at 16.5 (was yellow at 11). | `minimap-08-big` | `27FDFA98205CEED5` |
| `UI_08n_northup.zip` | 08 | ⚠ same zoom-out as 08 | 08 with north fixed up: `IsRotatedToCarHeading` false on the map and its icon layer. | `minimap-08-big` | `4B46F4A9A84E47E6` |
| `UI_08s_big_h380.zip` | 08 | fallback | 08 with height 380 instead of 410, if 410 crashes. | — | `BD03114C2C243EAA` |
| `UI_08ns_northup_h380.zip` | 08n | fallback | 08n with height 380. | — | `36E21FE088B6DEB0` |
| `UI_09_steady.zip` | 08 | ✅ good (steady zoom; played 2026-11-15) | `MaxiumProjectionSize` 900→**300**. Reading of 02/07/08: the game zooms the map out with speed by itself, and this value is the furthest it may go (02's distance/speed changes did nothing; 07's lower value zoomed in; 08 started close and opened out to ~3× while driving). 300 ≈ the standing-still view, so the zoom should now hold steady. | `minimap-09-steady` | `50B1F0D31FE59F26` |
| `UI_09n_steady_northup.zip` | 08n | superseded by 11n | 09 with north up. | `minimap-09-steady` | `3EA17AAFBEB3BB23` |
| `UI_09w_gentle.zip` | 08 | alternative | `MaxiumProjectionSize` 450: allows a gentle ~1.5× zoom-out at speed. If 09 is still too far out, go lower (e.g. 200); if it's too close, 09w. | — | `E38AF56BFBFFB0F9` |
| `UI_09wn_gentle_northup.zip` | 08n | alternative | 09w with north up. | — | `2BDFD684DD6F5505` |
| `UI_10_tall.zip` | 09 | superseded by 11 (untested) | map 680×410 → **612×512** (-10% wide, +25% tall; ⚠ 512 is past the masks' 380, 410 was fine); your arrow 33 → **16.5**; other players **white**, friends/convoy **purple** (155,60,255), both with a **black border** (bigger black dot drawn underneath, sort_order 179). `tools\make_minimap_10.ps1` | — | `B9C4FAB0282A3076` |
| `UI_10n_tall_northup.zip` | 09n | superseded by 11n | 10 with north up. | — | `2C23765EC3AD1317` |
| `UI_10s_h410.zip` / `UI_10ns_northup_h410.zip` | 09 / 09n | fallback | 10 / 10n with height kept at 410. | — | `8C50CEE62B75372B` / `2A030868C25C5997` |
| `UI_11_speedzoom.zip` | 10 | superseded by 12 (untested) | speed zoom: close under ~55 mph, 25% further out over ~60. MinSpeed 2 → 24.6, MaxSpeed 50 → 26.8 (m/s assumed), MaxDistance 262.5 → 328, `MaxiumProjectionSize` 300 → 375. `tools\make_minimap_11.ps1` | — | `3C93451EE964EEBD` |
| `UI_11n_speedzoom_northup.zip` | 10n | superseded by 12n | 11 with north up. | — | `23FB87D2A4FC53FA` |
| `UI_11s_speedzoom_h410.zip` / `UI_11ns_speedzoom_northup_h410.zip` | 10s / 10ns | fallback | 11 / 11n with height 410, if 512 crashes. | — | `B3E1427B8F302E27` / `FFBECF57846B7206` |
| `UI_12_sharp.zip` | 11 | ✅ good (played 2026-11-15, no crash) | sharper map: `MapProfileBrioHud.xml` uses the pause map's tile level 3 (8×8, load on demand) instead of 2 (4×4). `tools\make_minimap_12.ps1` | — | `A45F2E0B19CBDB2D` |
| `UI_12n_sharp_northup.zip` | 11n | superseded by 13n | 12 with north up. | — | `AFF2830FDF5B0796` |
| `UI_12s_sharp_h410.zip` / `UI_12ns_sharp_northup_h410.zip` | 11s / 11ns | fallback | 12 / 12n with height 410. | — | `49B3FC485640BD30` / `E58C2C2EAB27B2EA` |
| `UI_13_tall.zip` | 12 | superseded by 14 (untested in game) | map 612×512 → **551×614**; arrow 16.5 → **13.2**; other players 7.33 → **5.5** with a thin border (10.5 → 6.5); friends keep 16.5 with a thin border (21.5 → 18). `tools\make_minimap_13.ps1` | `minimap-13-tall` | `D4EF64B5AC72840C` |
| `UI_13n_tall_northup.zip` | 12n | superseded by 14n | 13 with north up. | `minimap-13-tall` | `842683824F21A6CD` |
| `UI_13s_h512.zip` / `UI_13ns_northup_h512.zip` | 12 / 12n | fallback | 13 / 13n with height kept at 512. | — | `6FF4221B7D0E4F1C` / `85C0A9150D4B4714` |
| `UI_14_fx.zip` | 13 | superseded by 15 (untested in game) | FX pass, same size/zoom/icons as 13: GPS tag in **Horizon_A** leaning like the HUD italics, "GPS" neon pink with a breathing glow; **18** brighter, bigger pink/white/lavender sparks (was 10 faint); thin **neon-pink chase** lapping the map edge every 4.2 s (55%, full while ForzaLink/quick chat is open). `tools\make_minimap_14.py` | `minimap-14-fx` | `E6BCADF17A3DABCC` |
| `UI_14n_fx_northup.zip` | 13n | superseded by 15n | 14 with north up. | `minimap-14-fx` | `4BE820F82260BB71` |
| `UI_14s_fx_h512.zip` / `UI_14ns_fx_northup_h512.zip` | 13s / 13ns | fallback | 14 / 14n with height 512. | — | `0DC1C567B89E9B4E` / `81B2F3A6BEBF542D` |
| `UI_15_rebased.zip` | 14 | tested 2026-11-15: chase too busy -> 16 | **Rebased onto the current game** (same look as 14). Built from the stock UI.zip: our 7 rewritten files kept, 11 small edits re-applied, the other ~37 old pre-Drift-Attack copies dropped, which brings back the Drift Attack rivals HUD and the new evolving-world roads. The 28 changed `Anthem.zip` textures now ship loose (`mediapc\UI\Textures\Anthem\HUD\ANNA\`) instead of a whole stale `Anthem.zip`. `tools\make_minimap_15.py` | `minimap-15-rebased` | `9B772A520AC5B787` |
| `UI_15n_rebased_northup.zip` | 14n | superseded by 16n | 15 with north up. | `minimap-15-rebased` | `2EA8835D3E2AB2A7` |
| `UI_15s_rebased_h512.zip` / `UI_15ns_rebased_northup_h512.zip` | 14s / 14ns | fallback | 15 / 15n with height 512. | — | `697516D085822976` / `FDE07C0CB76636B4` |

| `UI_16_glow.zip` | 15 | superseded by 17 (untested) | The always-on chase is gone. A soft neon-pink inner glow (4 stroke layers, 2-14 units) fades in while ForzaLink / quick chat is open (0.25 s) and out after (0.6 s). `tools\make_minimap_16.py` | `minimap-16-glow` | `76951B6BC9D39501` |
| `UI_16n_glow_northup.zip` | 15n | superseded by 17n | 16 with north up. | `minimap-16-glow` | `14693B02A496595A` |
| `UI_16s_glow_h512.zip` / `UI_16ns_glow_northup_h512.zip` | 15s / 15ns | fallback | 16 / 16n with height 512. | — | `8F80626D79C07982` / `DE4B1917C2A43284` |
| `UI_17_hybrid.zip` | 16 | ✅ works (2026-11-15): crisp roads slow, art at speed | **Crisp roads up close, map art at speed.** The level-3 art layer (the sharpest the game ships, ~4x stretched at our zoom) gets a `VisibleRange` on the minimap camera distance: none below 295, fading in to full by 322 (camera runs 262.5 slow ... 328 fast). Slow = the game's crisp vector roads only. `tools\make_minimap_17.py --from --full` | `minimap-17-hybrid` | `813370331D9D5D88` |
| `UI_17n_hybrid_northup.zip` | 16n | superseded by 18n | 17 with north up. | `minimap-17-hybrid` | `03B13201BDED2574` |
| `UI_17s_hybrid_h512.zip` / `UI_17ns_hybrid_northup_h512.zip` | 16s / 16ns | fallback | 17 / 17n with height 512. | — | `A24F2ED4F7510304` / `51152C6B3D3C7600` |
| `UI_18_border.zip` | 17 | superseded by 19 (untested) | Crisp 3-unit black border (was 1), pink ForzaLink glow inside it; always-on **faint** map art under the roads (alpha 110) + full art at speed (17); other players +25% (5.5 -> 6.875), friends = 75% of your icon (16.5 -> 9.9), thin borders. `tools\make_minimap_18.py --faint` | `minimap-18-border` | `9981BAD5DA73D700` |
| `UI_18n_border_northup.zip` | 17n | superseded by 19n | 18 with north up. | `minimap-18-border` | `3F1D48E245E4590F` |
| `UI_18s_border_h512.zip` / `UI_18ns_border_northup_h512.zip` | 17s / 17ns | fallback | 18 / 18n with height 512. | — | `0D0876F0D863954F` / `19726BA1570789C8` |
| `UI_19_fade.zip` | 18 | superseded by 20 | Other cars fade out with distance (VisibleRange on the remote dots, borders and link rings: full to camera distance 340, gone by 440, roughly 100-250 m ahead) instead of popping off where the game stops drawing them (~50% short of the top edge; that cut-off isn't in the map files). `tools\make_minimap_19.py --fade-from --fade-to` | `minimap-19-fade` | `31DFDC3B9F8BD298` |
| `UI_19n_fade_northup.zip` | 18n | superseded by 20n | 19 with north up. | `minimap-19-fade` | `3FF99F0FA015D8BE` |
| `UI_19s_fade_h512.zip` / `UI_19ns_fade_northup_h512.zip` | 18s / 18ns | fallback | 19 / 19n with height 512. | — | `2DD0751B822A4DFB` / `8A8CAED08D9FA45E` |
| `UI_20_pausefix.zip` | 19 | superseded | Corner map survives pausing: HUD art uses the always-loaded level-3 tiles (on-demand ones could drop out); the distance fade on other cars is gone (it hid everyone while paused). `tools\make_minimap_20.py` | — | `CD0FB11D93CAACF6` |
| `UI_20n_pausefix_northup.zip` | 19n | superseded | 20 with north up. | — | `220B76C27E3B03E7` |
| `UI_21_slim.zip` | 20 | superseded | Narrower and taller: 551x614 -> 470x720. `tools\make_minimap_21.py --width --height` | — | `A0861D091F378400` |
| `UI_21n_slim_northup.zip` | 20n | superseded | 21 with north up. | — | `F03B85F5A2C1587A` |
| `UI_22_estate.zip` | 21 | superseded | Other players show in any normal game state (estates weren't on the game's list). `tools\make_minimap_22.py` | — | `0D4FA8E1B0BCE228` |
| `UI_22n_estate_northup.zip` | 21n | superseded | 22 with north up. | — | `8276D9AEEA3EF0AD` |
| `UI_23_close.zip` | 22 | superseded | Closer zoom (camera 262.5-328 -> 184-230, limit 375 -> 262); you 13.2 -> 18, friends 13.5, others 9.5; every player white (friends were purple, fallback blue). `tools\make_minimap_23.py` | — | `8C5A8B4F3E0346A5` |
| `UI_23n_close_northup.zip` | 22n | superseded | 23 with north up. | — | `5DDE98FF26C248F6` |
| `UI_24_shard.zip` | 23 | superseded | Extra group draws players in another shard / universe (vehicle_out_of_shard etc.), like the pause map does. `tools\make_minimap_24.py` | — | `4FD0EB47B66FA277` |
| `UI_24n_shard_northup.zip` | 23n | superseded | 24 with north up. | — | `AE5F4D9B32C85B53` |
| `UI_25_white.zip` | 24 | superseded | Your car icon white (was 50% black, a smudge on dark ground). `tools\make_minimap_25.py` | — | `D6C147CDF38895A9` |
| `UI_25n_white_northup.zip` | 24n | superseded | 25 with north up. | — | `D2E43B7242CC5115` |
| `UI_26_fixedzoom.zip` | 25 | superseded | Speed zoom removed: one fixed close view at any speed (it could stick zoomed out and push players off); map art always on. `tools\make_minimap_26.py` | — | `54EEB248854F3FC9` |
| `UI_26n_fixedzoom_northup.zip` | 25n | superseded | 26 with north up. | — | `E80E0F2E4F65EDC3` |
| `UI_27_sleek.zip` | 26 | superseded | Sleek: map frame a thin 2-unit black line (was 3); ForzaLink pink edge glow and the game's colour wash over the map removed; LINK/CHAT inner outline 1 unit and only in the active colour; GPS tag flat (no sparks, glow or pink bar). `tools\make_minimap_27.py` | — | `50BD9CE9A8AD4360` |
| `UI_27n_sleek_northup.zip` | 26n | superseded | 27 with north up. | — | `6480C2FBDFB80AA8` |
| `UI_28_compact.zip` | 27 | superseded | Compact 340x480; LINK/CHAT menu + chat history moved to a column right of the map (the 216-unit box above the map is gone); region name over the map; hot-pink wash + frame flash on LINK/CHAT open, region, destination; LINK/CHAT outline hot pink when active. Block is 528 units tall, fits at 100% HUD. Pair with make_hud_layout.py defaults (list 540, banner 371/290, skill box 371/410). `tools\make_minimap_28.py` | — | `048F4561CA9D78A9` |
| `UI_28n_compact_northup.zip` | 27n | superseded | 28 with north up. | — | `87B0C75FBEE3ED13` |
| `UI_29_neon.zip` | 27 (+28's flash, pink outline, region text) | superseded (tested 2026-11-16: art still blurry) | 340x720 (50% taller than 28); LINK/CHAT menu + chat history back above the map; hot-pink neon comet chases round the frame while the ForzaLink menu is open; GPS tag: wide caps with a glitching cyan/pink split, GPS on a pink chip, sparks back; your arrow 18 -> 13, friends 13.5 -> 10.4 (80%), others unchanged. Pair with make_hud_layout.py defaults (banner 0/960, list 1275, skill box 371/40): left column ~1640 units with a long list, fits 66% HUD, not 100%. `tools\make_minimap_29.py` | — | `97C79BF97409B5D6` |
| `UI_29n_neon_northup.zip` | 27n | superseded | 29 with north up. | — | `96B6C37F5587FD1A` |
| `UI_30_wide.zip` | 29 at a new size | 🧪 staged | 442x560 (room above for the ForzaLink menu and the player/convoy list); camera straight down (elevation 60 -> 89) with a narrow lens (FOV 55 -> 30) from distance 1360 (limit 1937), flat and sharp like the vibecheckGPS web map so the art is barely stretched; event icons kept hidden (HUD static_icon_visible_range 330 -> 50000); VCCC-MapHD retired; map 30% see-through; N marker kept inside the map. Banner + player list move right of the map (make_hud_layout.py defaults: skill 473/40, banner 473/330, list 469/640). `tools\make_minimap_30.py` | — | |
| `UI_30n_wide_northup.zip` | 29n | 🧪 staged | 30 with north up. | — | |
## Using a build
Copy it over the mod's file, then press **F** in `Install-Mods.cmd` (the menu shows `[update ready]`):
```powershell
Copy-Item .\builds\minimap\UI_06_tall.zip .\mods\VCCC-Minimap\mediapc\UI.zip -Force
```
Rolling back works the same way, using any earlier build. When a build is confirmed in game, mark it ✅ here and tag the commit `minimap-NN-name-good`.
| `UI_31_mono.zip` | 30 | 🧪 staged | Catch-all player icon group (every human car that is not you, any state except hide & seek / eliminator / infected / copter), so players stop popping; overlay colours (flash, chase, active LINK/CHAT outline silver-white E8EBEF, pink only on the GPS tag); camera 1360 -> 1800. `tools\make_minimap_31.py` | — | |
| `UI_31n_mono_northup.zip` | 30n | 🧪 staged | 31 with north up. | — | |
| `UI_32_vanilla_players.zip` | 31 | 🧪 staged | 31 with the STOCK MapIncludeHudVehicles.xml: vanilla shows every player on the minimap, our icon edits (builds 08-31) dropped far ones. Player dots look stock again. `tools\make_minimap_31.py` | — | |
| `UI_32n_vanilla_players_northup.zip` | 31n | 🧪 staged | 32 with north up. | — | |
| `UI_33_stockcam.zip` | 32 | ✅ works (2026-11-16): players show in free roam and estates | 32 tested 2026-11-16: stock player icons scale with camera distance, so at 1800/top-down they were huge and the map cut in half. Camera back to stock lens + tilt (FOV 55, elevation 60) at distance 700. `tools\make_minimap_31.py` | — | |
| `UI_33n_stockcam_northup.zip` | 32n | 🧪 staged | 33 with north up. | — | |
| `UI_34_gps.zip` | 33 | 🧪 staged | Real-GPS look, monochrome: GPS SIGNAL FOUND chip (blinking dot, signal bars), square N chip, white corner brackets, white GPS tag; dots: you see-through black, friends/convoy black, others light grey, both with a white rim (colour-only edits + one underlay symbolizer; no filter changes). Fallback: 33. `tools\make_minimap_34.py` | — | |
| `UI_34n_gps_northup.zip` | 33n | 🧪 staged | 34 with north up. | — | |
| `UI_35_pink.zip` | 33 recipe at 720 tall + 34 look | ✅ works (2026-11-16, no crashes) | 442x720; you half size see-through black; friends/convoy hot pink at 75% of you with a white rim; others light grey at 1/4 stock size with a white rim (per-class symbolizers inside the stock group, filters untouched). Player list bottom 960. `tools\make_minimap_35.py` | — | |
| `UI_36_notif.zip` | 33 recipe at 480x760 + 34 look + 35 colours | 🧪 staged | ForzaLink options open over the top of the map (GPS notification style), no slot above the map; signal chip top-right; you 0.35x, friends hot pink 0.4x stock remote dot, others 0.25x. HUD: convoy list 1.25x at bottom 825, skill feed top-left at 0.75x, banner 511/330. `tools\make_minimap_36.py` | — | |
