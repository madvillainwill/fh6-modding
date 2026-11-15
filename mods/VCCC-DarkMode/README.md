# VCCC-DarkMode

Dark interface theme (DARKMODE 1.4.1) as loose files, with `A_Hud.xaml` and `HUDInfoFeedControl.xaml` patched to keep the VCCC minimap layout. Also blanks the festival and discover-Forte intro/outro videos.

- **Author:** DARKMODE 1.4.1 by its Nexus author (to be credited). Minimap-layout patches from the VCCC minimap chat.
- **Source:** extracted from `VCCC_mediapc_link_left.zip` (last known good minimap build, 2026-11-14). Originals in `work\VCCC_link_left\`.
- **Installs to:** `mediapc\UI\Controls`, `mediapc\UI\Resources\Anthem`, `mediapc\UI\Scenes\Anthem` (79 XAML files) and `mediapc\UI\videos` + `hires` (12 blank 2 KB `.bk2` files). Adds files only.
- **How it overrides:** loose files in `mediapc\UI\` win over the copies inside `UI.zip`, so these apply whether or not VCCC-Minimap is installed.
- **Contains no code.**

## Known issue: built for an older game version
DARKMODE predates the game update that added Drift Attack (the game's `UI.zip` is dated 2026-11-03). Four of its files lack Drift Attack references that the current game has: `Controls\HUDMiniLeaderboardControl.xaml`, `Resources\Anthem\Global_Theme_Default.xaml`, `Scenes\Anthem\A_CarFilter.xaml`, `Scenes\Anthem\A_FestivalPassScene.xaml`. Eight of the 79 files are identical to vanilla and do nothing. Merging the current game's changes into these files is planned.

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-DarkMode
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-DarkMode
```
