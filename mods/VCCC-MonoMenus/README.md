# VCCC-MonoMenus

Greyscale tiled menus: the pause menu (Campaign / Cars / My Horizon / Online / Creative Hub / Store), car menus and every other tile screen render in black and white, tile art included. Text keeps its own colours. The world and your car behind the menu stay in colour.

- **How:** one loose file, `mediapc\UI\Resources\Anthem\Shared_TiledMenus.xaml`. The game already greys out locked tiles by giving them a copy of their material preset with `Saturation="0"`; this file makes such a copy of every preset the tiles use (8 presets, plus the floating-icon one) and points all tile states at them. Built by `tools\make_monomenus.py` from the copy inside the minimap's `UI.zip`, which is identical to the current game's.
- **Works with any VCCC-Minimap build** (loose files override the entry inside `UI.zip`) and doesn't touch any VCCC-DarkMode file.
- **Not mono yet:** the tab bar and screen header (drawn by `A_PauseMenu.xaml`, which VCCC-DarkMode already overrides), and the yellow notification badges (image textures). Ask for a DarkMode-patched version if those should go grey too.
- **Untested in game.** If a menu crashes or looks wrong, remove this mod in `Install-Mods.cmd`; nothing else depends on it.
- **Contains no code.**

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-MonoMenus
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-MonoMenus
```
Rebuild after changing the source: `python -I tools\make_monomenus.py builds\minimap\UI_08_big.zip mods\VCCC-MonoMenus\mediapc\UI\Resources\Anthem\Shared_TiledMenus.xaml`
