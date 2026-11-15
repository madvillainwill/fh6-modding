# VCCC-Minimap builds

Every `UI.zip` build of `mods\VCCC-Minimap\mediapc\UI.zip`, in order. Each builds on the one before and changes only what's listed. All are packed with `tools\fzip_repack.py` (4096-byte layout) and checked with `tools\fzip_compare.py`.

| Build | Status | Change vs previous | Git tag | SHA256 (first 16) |
|---|---|---|---|---|
| `UI_00_linkleft.zip` | ✅ good | original VCCC link_left build | `minimap-00-linkleft-good` | `EA728F91CCF3E4E7` |
| `UI_01_pad6.zip` | ✅ good | `HUDAnnaControl.xaml`: root margin `-126,0,0,-55` → `7,0,0,7` (6 px padding at 66% HUD, default safe area) | `minimap-01-pad6-good` | `DF87A8A9EF17C2CB` |
| `UI_02_speedzoom.zip` | 🧪 testing (in the mod now) | `HUDAnnaControl.xaml`: MinSpeed 2→24, MaxSpeed 50→27, MinDistance 500→250, MaxDistance 700→600 (2× zoom below ~54 mph, stock-level from ~60) | `minimap-02-speedzoom` | `9C2CFEE6D2C637BD` |
| `UI_03_blackdot.zip` | ⏳ built, untested | `MapIncludeHudVehicles.xml`: free-roam player arrow → black circle (vehicle-atlas circle at 1,0, `ColourPrimary` r0 g0 b0 a255, standard player-marker size) | — | `68677D6847F23FBD` |
| `UI_04_logo.zip` | ⏳ built, untested | `Loading.xaml`: `A_Spinner` moved out of the HUD-scaled scene box to the screen root (real bottom-right corner, 10-unit margin). `Shared_LoadingScreens.xaml`: logo video 150×150 → 300×300 | — | `0C3768EF7D992834` |

## Using a build
Copy it over the mod's file, then press **F** in `Install-Mods.cmd` (the menu shows `[update ready]`):
```powershell
Copy-Item .\builds\minimap\UI_03_blackdot.zip .\mods\VCCC-Minimap\mediapc\UI.zip -Force
```
Rolling back works the same way, using any earlier build. When a build is confirmed in game, mark it ✅ here and tag the commit `minimap-NN-name-good`.
