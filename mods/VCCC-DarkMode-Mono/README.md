# VCCC-DarkMode-Mono

VCCC-DarkMode with the pause menu in greyscale: tile pictures, tile videos, the world-map tile and friend/convoy gamerpics render black and white. Option for **VCCC-DarkMode**; install one or the other. Picking this in `Install-Mods.cmd` while VCCC-DarkMode is installed offers to switch.

- **Why a DarkMode option and not its own file:** the pause-menu tiles are drawn by `UI\Resources\Anthem\Global_KitParts.xaml` (`H_Style_Tile_Background` and friends) and `UI\Scenes\Anthem\A_PauseMenu.xaml`, and DarkMode already replaces both. The first MonoMenus attempt changed `Shared_TiledMenus.xaml`, which the pause menu doesn't use, so it showed no change there.
- **How:** `Saturation=0` added to the tiles' material presets (`{Roundtangle CornerRadius=8}` → `{Roundtangle CornerRadius=8, Saturation=0}`), the same way the game greys a capture in `A_WhatsNext.xaml`. 5 lines in `Global_KitParts.xaml`, 3 in `A_PauseMenu.xaml`. Everything else is identical to VCCC-DarkMode.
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
