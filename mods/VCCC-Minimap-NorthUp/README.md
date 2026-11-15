# VCCC-Minimap-NorthUp

The VCCC minimap with north fixed at the top: the map stays still and your arrow turns with the car. Option for **VCCC-Minimap** (which turns the map with the car); install one or the other. Picking this in `Install-Mods.cmd` while VCCC-Minimap is installed offers to switch.

- **Same files as VCCC-Minimap** (`mediapc\UI.zip`, `mediapc\UI\Textures\Anthem.zip`, 29 HiRes ANNA textures). The only difference is in `UI.zip` → `Controls\HUDAnnaControl.xaml`: `IsRotatedToCarHeading="false"` on the map and its icon layer (2 lines).
- **Current build:** `builds\minimap\UI_11n_speedzoom_northup.zip` (build 11 with north up). Height-410 fallback: `UI_11ns_speedzoom_northup_h410.zip`.
- When VCCC-Minimap changes, rebuild this one from the same sources so the two stay identical apart from the rotation.
- See `mods\VCCC-Minimap\README.md` for credits, rules and the known Drift Attack issue (they apply here too).
- **Contains no code.**

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-Minimap        # if the rotating map is installed
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-Minimap-NorthUp
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-Minimap-NorthUp
```
