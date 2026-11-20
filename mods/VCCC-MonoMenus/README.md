# VCCC-MonoMenus

**Retired:** no longer offered in the installer; pick it there to remove it if it's still installed. I wanted dimming, not greyscale, so use VCCC-DarkMode-Dim. This one greys the tile screens outside the pause menu: garage, upgrades, livery, auction house, Horizon Open, destinations and the featured live tiles. For the pause menu itself there was **VCCC-DarkMode-Mono** (an option for VCCC-DarkMode). Text keeps its own colours.

- **Pause menu not covered:** its tiles come from `Global_KitParts.xaml` and `A_PauseMenu.xaml`, which VCCC-DarkMode owns, so the greyscale for them lives in VCCC-DarkMode-Mono. That's also why this mod showed no change in the pause menu.
- **How:** one loose file, `mediapc\UI\Resources\Anthem\Shared_TiledMenus.xaml`. The game already greys out locked tiles by giving them a copy of their material preset with `Saturation="0"`; this file makes such a copy of every preset the tiles use (8 presets, plus the floating-icon one) and points all tile states at them. Built by `tools\make_monomenus.py` from the copy inside the minimap's `UI.zip`, which is identical to the current game's.
- **Works with any VCCC-Minimap build** (loose files override the entry inside `UI.zip`) and doesn't touch any VCCC-DarkMode file.
- **Can't be installed with VCCC-DarkMode-Dim:** both ship `Shared_TiledMenus.xaml` (Dim darkens those tiles instead of greying them). The menu refuses the second one and names the first.
- **Lower risk than the first DarkMode-Mono:** it uses the same element-form `Saturation="0"` presets the game uses for locked tiles. Still untested on those screens.
- **Untested in game.** If a menu crashes or looks wrong, remove this mod in `Install-Mods.cmd`; nothing else depends on it.
- **Contains no code.**

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-MonoMenus
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-MonoMenus
```
Rebuild after changing the source: `python -I tools\make_monomenus.py builds\minimap\UI_08_big.zip mods\VCCC-MonoMenus\mediapc\UI\Resources\Anthem\Shared_TiledMenus.xaml`
