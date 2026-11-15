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
| `UI_05_combo.zip` | 01 | ✅ good: in the mod and installed; played on it from 2026-11-14 with no crashes (later notes were only cosmetic: loading-icon colour, video jitter) | `HUDAnnaControl.xaml`: map width 840→756 (−10%); zoom-out probe: Min/MaxDistance fixed 1050 (1.5× stock max) and MaxiumProjectionSize 2400→3600; speed/FOV stock. `MapIncludeHudVehicles.xml`: you = grey-dot shape (`pos_remote_player_default`, atlas 2×2) at size 11 (1.5× the 7.33 grey dots), black at 50% (a=128). `Shared_LoadingScreens.xaml`: logo 150→300. `Loading.xaml`: loading video fills the window (out of the scaled box, UniformToFill); logo moved to the real bottom-right corner. `A_Splash.xaml`: welcome video fills the window. | `minimap-05-combo`, `minimap-05-combo-good` | `920B1A6803CDD546` |
| `UI_06_tall.zip` | 05 | ⏳ built, untested (risky) | map height 342→410 (+20%). Heights above 380 crashed in the minimap chat. | — | `D4A9D2EA55102EC2` |

## Using a build
Copy it over the mod's file, then press **F** in `Install-Mods.cmd` (the menu shows `[update ready]`):
```powershell
Copy-Item .\builds\minimap\UI_06_tall.zip .\mods\VCCC-Minimap\mediapc\UI.zip -Force
```
Rolling back works the same way, using any earlier build. When a build is confirmed in game, mark it ✅ here and tag the commit `minimap-NN-name-good`.
