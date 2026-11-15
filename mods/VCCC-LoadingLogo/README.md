# VCCC-LoadingLogo

Custom spinning vibecheck logo in place of the stock loading spinner.

- **Author:** made in the VCCC chats.
- **Source:** extracted from `VCCC_mediapc_link_left.zip` (2026-11-14). Originals in `work\VCCC_link_left\`.
- **Installs to:** `mediapc\UI\videos\Loading_Spinner.bk2` and `mediapc\UI\videos\hires\Loading_Spinner.bk2` (520,700 bytes each, identical). Adds files only.
- **Note:** the spinner's size and fade are set in `Shared_LoadingScreens.xaml`, which lives inside VCCC-Minimap's `UI.zip`. Without VCCC-Minimap, the logo plays at the stock spinner size.
- **Contains no code.**

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-LoadingLogo
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-LoadingLogo
```

## Position (2026-11-15)
The loading-screen logo sits in the **top-right** corner, ~10 px from the top and right at 3840×1600: a loose `mediapc\UI\Resources\Anthem\Shared_LoadingScreens.xaml` (built by `tools\make_loadinglogo_xaml.ps1` from VCCC-Minimap's copy; `-MarginPx` / `-ScreenHeight` to change it). If VCCC-Minimap's copy changes, rebuild. Untested in game.
