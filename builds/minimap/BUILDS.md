# VCCC-Minimap builds

Every `UI.zip` build of `mods\VCCC-Minimap\mediapc\UI.zip`, in order. Each builds on the one before and changes only what's listed. All are packed with `tools\fzip_repack.py` (4096-byte layout) and checked with `tools\fzip_compare.py`.

| Build | Status | Change vs previous | Git tag | SHA256 (first 16) |
|---|---|---|---|---|
| `UI_00_linkleft.zip` | âœ… good | original VCCC link_left build | `minimap-00-linkleft-good` | `EA728F91CCF3E4E7` |
| `UI_01_pad6.zip` | âœ… good | `HUDAnnaControl.xaml`: root margin `-126,0,0,-55` â†’ `7,0,0,7` (6 px padding at 66% HUD, default safe area) | `minimap-01-pad6-good` | `DF87A8A9EF17C2CB` |
| `UI_02_speedzoom.zip` | âŒ no visible effect (in the mod now; loads fine) | `HUDAnnaControl.xaml`: MinSpeed 2â†’24, MaxSpeed 50â†’27, MinDistance 500â†’250, MaxDistance 700â†’600. The minimap camera seems to ignore or override Min/MaxDistance (the pause-map camera honours them). | `minimap-02-speedzoom` | `9C2CFEE6D2C637BD` |
| `UI_02b_fovzoom.zip` | â³ built, untested (probe) | vs 02: distance back to stock 500/700; `MinFOV` 55â†’27.5, so the lens narrows to ~2Ã— zoom below ~54 mph and returns to 55Â° by ~60 mph (speed band 24â†’27 kept) | â€” | `DB260F1B26F28F4C` |
| `UI_03_blackdot.zip` | â³ built, untested | `MapIncludeHudVehicles.xml`: free-roam player arrow â†’ black circle (vehicle-atlas circle at 1,0, `ColourPrimary` r0 g0 b0 a255, standard player-marker size). Built on 02; rebuild on whichever zoom build works. | â€” | `68677D6847F23FBD` |
| `UI_04_logo.zip` | â³ built, untested | `Loading.xaml`: `A_Spinner` moved out of the HUD-scaled scene box to the screen root (real bottom-right corner, 10-unit margin). `Shared_LoadingScreens.xaml`: logo video 150Ã—150 â†’ 300Ã—300. Built on 03. | â€” | `0C3768EF7D992834` |

## Using a build
Copy it over the mod's file, then press **F** in `Install-Mods.cmd` (the menu shows `[update ready]`):
```powershell
Copy-Item .\builds\minimap\UI_03_blackdot.zip .\mods\VCCC-Minimap\mediapc\UI.zip -Force
```
Rolling back works the same way, using any earlier build. When a build is confirmed in game, mark it âœ… here and tag the commit `minimap-NN-name-good`.
