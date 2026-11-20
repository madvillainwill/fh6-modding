# VCCC-Minimap-CarSprite

**Retired** from the installer (pick it there to remove it if it's still installed). It was an option for VCCC-Minimap (try-it version, A/B): the standard minimap plus a GTA-style top-down car for you when the map is zoomed in (lower speeds). The car is cel-shaded, monochrome with a hot-pink stripe and tail lights. When speed zoom pulls the map out (~70 mph and up) it fades away and your normal arrow is left. Your arrow is always underneath, so you never disappear even if the fade reads differently than expected.

- **Files:** `mediapc\UI.zip` (minimap build 40) and the car image, which replaces the game's small car-pack advert icon (`Horizon_Map\icons\MapIcons\SeeItDriveIt\CarPackCar.swatchbin`, 128 and 256 px). If the game ever shows a car-pack advert on the pause map, it'll show this car.
- **Built by:** `tools\make_car_sprite.py` (the drawing) and `tools\make_minimap_40.py`.
- **Untested in game.** If the car never shows or never goes away, it's one number in `make_minimap_40.py`.
- Contains no code.
