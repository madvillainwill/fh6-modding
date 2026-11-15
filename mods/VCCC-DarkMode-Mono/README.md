# VCCC-DarkMode-Mono

RETIRED (2026-11-15): no longer offered in the installer; pick it there to remove it if it's still installed. The goal is dimming, not greyscale: use VCCC-DarkMode-Dim. VCCC-DarkMode with the pause menu in greyscale: tile pictures, tile videos, the world-map tile and friend/convoy gamerpics render black and white. Option for **VCCC-DarkMode**; install one or the other. Picking this in `Install-Mods.cmd` while VCCC-DarkMode is installed offers to switch.

- **Why a DarkMode option and not its own file:** the pause-menu tiles are drawn by `UI\Resources\Anthem\Global_KitParts.xaml` (`H_Style_Tile_Background` and friends) and `UI\Scenes\Anthem\A_PauseMenu.xaml`, and DarkMode already replaces both. The first MonoMenus attempt changed `Shared_TiledMenus.xaml`, which the pause menu doesn't use, so it showed no change there.
- **How:** `Saturation=0` added to the presets of materials that show a picture (`{Roundtangle CornerRadius=8}` → `{Roundtangle CornerRadius=8, Saturation=0}`), the same way the game greys a capture in `A_WhatsNext.xaml`. In `Global_KitParts.xaml`: `H_Style_Tile_Background` (tile art; tile videos bind to it) and `A_Style_ImageTile_LockBackground`. In `A_PauseMenu.xaml`: the world-map tile, its vignette and the gamerpic. Everything else is identical to VCCC-DarkMode.
- **v1 crashed (2026-11-15):** it also greyed three materials with no picture (the carousel tile, `H_Style_Tile_Background_NoTexture`, and `H_Template_TileishButton`, the plain list button the game's code uses). The game crashed on opening Options from the start screen. v2 leaves those alone. The game itself only ever desaturates textured materials. Not yet confirmed that v1's extra lines were the cause; see the test order in the commit and chat.
- **Stays as before:** text colours, the black glass tiles (already colourless), the tab bar and header, car class badges, the world and your car behind the menu.
- **Garage, upgrades, livery, auction house and other tile screens:** those use `Shared_TiledMenus.xaml`; install **VCCC-MonoMenus** alongside this for them.
- **Rebuild** after VCCC-DarkMode changes: `powershell -File tools\make_darkmode_mono.ps1`
- **Untested in game.** If the pause menu crashes or looks wrong, switch back to VCCC-DarkMode in the menu.
- **Contains no code.**

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-DarkMode
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-DarkMode-Mono
```
