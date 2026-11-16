# VCCC-CarArrow

The arrow that marks you on the minimap and the pause map, redrawn as a sharp navigation arrow: white fill, crisp black outline, point forward. (`--shape car` in the tool still draws the earlier top-down car.)

- **How it looks:** the fill takes the arrow colour (white with VCCC-Minimap 25+), the outline stays black so it reads on any map colour.
- **Installs to:** `mediapc\UI\Textures\data_bound\Horizon_Map\icons\MapIcons\ForteMapIconSheet.swatchbin` and the same under `...\Textures\hires\...` (loose files overriding one entry of the game's `Horizon_Map.zip`). Only the arrow's 128×128 / 256×256 cell is redrawn; every other icon in the sheet is byte-identical to the game's.
- **Built by:** `tools\make_car_arrow.py` (draws the car, BC7-encodes the cell with `tools\bc7.py`, no extra packages). `--preview work\cararrow` writes previews in white, black and pink. Change the shape in `draw()`.
- **Colour-blind modes** use other sheets (`ForteMapIconSheet_Deuteranopia` etc.) and keep the arrow.
- **Size:** set by VCCC-Minimap (`TransformScale` 13.2 in `MapIncludeHudVehicles.xml`). The car fills more of its cell than the arrow did, so it shows a bit bigger.
- **Contains no code.** Cosmetic, fine online. Untested in game (2026-11-15).
