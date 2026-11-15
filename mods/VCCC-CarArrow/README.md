# VCCC-CarArrow

GTA-style: the arrow that marks you on the minimap and the pause map becomes a small top-down car, nose pointing where you drive.

- **How it looks:** same scheme as the stock arrow: the body takes the arrow colour (black with VCCC-Minimap), black outline and wheels, see-through windshield and rear window so the shape still reads when it's all black.
- **Installs to:** `mediapc\UI\Textures\data_bound\Horizon_Map\icons\MapIcons\ForteMapIconSheet.swatchbin` and the same under `...\Textures\hires\...` (loose files overriding one entry of the game's `Horizon_Map.zip`). Only the arrow's 128×128 / 256×256 cell is redrawn; every other icon in the sheet is byte-identical to the game's.
- **Built by:** `tools\make_car_arrow.py` (draws the car, BC7-encodes the cell with `tools\bc7.py`, no extra packages). `--preview work\cararrow` writes previews in white, black and pink. Change the shape in `draw()`.
- **Colour-blind modes** use other sheets (`ForteMapIconSheet_Deuteranopia` etc.) and keep the arrow.
- **Size:** set by VCCC-Minimap (`TransformScale` 13.2 in `MapIncludeHudVehicles.xml`). The car fills more of its cell than the arrow did, so it shows a bit bigger.
- **Contains no code.** Cosmetic, fine online. Untested in game (2026-11-15).
