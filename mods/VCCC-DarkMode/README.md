# VCCC-DarkMode

Dark interface theme (DARKMODE 1.4.1) as loose files, with `A_Hud.xaml` and `HUDInfoFeedControl.xaml` patched to keep the VCCC minimap layout. Also blanks the festival and discover-Forte intro/outro videos.

- **Author:** DARKMODE 1.4.1 by its Nexus author (to be credited). Minimap-layout patches from the VCCC minimap chat.
- **Source:** extracted from `VCCC_mediapc_link_left.zip` (last known good minimap build, 2026-11-14). Originals in `work\VCCC_link_left\`.
- **Installs to:** `mediapc\UI\Controls`, `mediapc\UI\Resources\Anthem`, `mediapc\UI\Scenes\Anthem` (79 XAML files) and `mediapc\UI\videos` + `hires` (12 blank 2 KB `.bk2` files). Adds files only.
- **How it overrides:** loose files in `mediapc\UI\` win over the copies inside `UI.zip`, so these apply whether or not VCCC-Minimap is installed.
- **Contains no code.**

## Rebased onto the current game (2026-11-15)
DARKMODE predated the Drift Attack update (game `UI.zip` 2026-11-03). `tools\rebase_darkmode.py` 3-way merged its files onto the current game, using the old stock copies inside VCCC's minimap `UI.zip` as the base: 66 files were already current, 10 merged cleanly, 3 conflicts resolved by rule (`Shared_CreationScreens`: DarkMode glass + the new popularity binding; `A_FestivalPassScene`: the update removed that element; `A_WhatsNew`: DarkMode's moved block keeps the update's clickable page content). `tools\check_dup_keys.py` finds no new duplicate keys. Eight of the 79 files are identical to vanilla and do nothing. VCCC-DarkMode-Dim was rebuilt from it.
## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-DarkMode
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-DarkMode
```

## HUD tweaks (2026-11-15, `tools\make_hud_layout.py`)
- **Player list** (convoy / session / race positions) moved from the top-right to the left edge, above the ForzaLink/minimap block, growing upward with rows left-aligned (`--bottom 880 --left 25`). The game's own compact button still trims it; file mods can't add a new hide key.
- **Spinners** (HUD saving icon, menus, connecting): neon pink `#FF2BD6` instead of white/grey (`--spinner`).
Rerun it after `tools\rebase_darkmode.py`, then rebuild DarkMode-Dim.
