# VCCC-Minimap-NorthUp

The VCCC minimap with north fixed at the top: the map stays still and your arrow turns with the car. Option for **VCCC-Minimap** (which turns the map with the car); install one or the other. Picking this in `Install-Mods.cmd` while VCCC-Minimap is installed offers to switch.

- **Same files as VCCC-Minimap** (`mediapc\UI.zip` plus the loose HUD textures). The only difference is in `UI.zip` → `Controls\HUDAnnaControl.xaml`: `IsRotatedToCarHeading="false"` on the map and its icon layer.
- **Built** alongside VCCC-Minimap by the same script (`tools\make_minimap_43.py` makes both from the north-up base), so the two only ever differ in the rotation.
- See `mods\VCCC-Minimap\README.md` for credits and the rules (they apply here too).
- **Contains no code.**

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-Minimap        # if the rotating map is installed
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-Minimap-NorthUp
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-Minimap-NorthUp
```
