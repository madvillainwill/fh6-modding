# VCCC-DarkMode

Dark glass interface theme as loose files, with `A_Hud.xaml` and `HUDInfoFeedControl.xaml` patched to keep the VCCC minimap layout. Also blanks the festival and discover-Forte intro/outro videos.

- **Credit:** see Credits in the main README.
- **Source:** extracted from `VCCC_mediapc_link_left.zip` (my last known-good minimap build before the rebase). Originals in `work\VCCC_link_left\`.
- **Installs to:** `mediapc\UI\Controls`, `mediapc\UI\Resources\Anthem`, `mediapc\UI\Scenes\Anthem` (79 XAML files) and `mediapc\UI\videos` + `hires` (12 blank 2 KB `.bk2` files). Adds files only.
- **How it overrides:** loose files in `mediapc\UI\` win over the copies inside `UI.zip`, so these apply whether or not VCCC-Minimap is installed.
- **Contains no code.**

## Rebased onto the current game
The original theme predated the Drift Attack update. `tools\rebase_darkmode.py` 3-way merges its files onto the current game, using the old stock copies inside VCCC's minimap `UI.zip` as the base: most files were already current, a few merged cleanly, and the 3 conflicts are resolved by rule (`Shared_CreationScreens`: DarkMode glass + the new popularity binding; `A_FestivalPassScene`: the update removed that element; `A_WhatsNew`: DarkMode's moved block keeps the update's clickable page content). `tools\check_dup_keys.py` finds no new duplicate keys. Eight of the 79 files are identical to vanilla and do nothing. Rebuild DarkMode-Dim after it.

## HUD tweaks (`tools\make_hud_layout.py`)
- **Player list** (convoy / session / race positions) moved from the top-right to the left edge, above the ForzaLink/minimap block, growing upward with rows left-aligned. The game's own compact button still trims it; file mods can't add a new hide key.
- **Spinners** (HUD saving icon, menus, connecting): neon pink `#FF2BD6` instead of white/grey (`--spinner`).
Rerun it after `tools\rebase_darkmode.py`, then rebuild DarkMode-Dim.

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-DarkMode
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-DarkMode
```
