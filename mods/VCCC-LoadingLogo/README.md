# VCCC-LoadingLogo

The spinning vibecheck logo in place of the stock loading spinner.

- **Look and position:** top-left corner, ring ~4 px from the corner, 169 UI units, on a solid black disc with a sharp neon-pink ring (`#FF2BD6`, ~4 px). The video is cropped round to 82% of its frame (`-DiscScale 0.82`) so the disc and ring hug the artwork instead of showing its whole black square. The loading text sits to its right and the tips go bottom-left to make room. `-Corner TopRight` puts it in the other corner.
- **Loading-message spinner:** the small dot spinner next to loading messages is neon pink instead of the yellow-green accent (`-SpinnerColor`).
- **Files:** `mediapc\UI\videos\Loading_Spinner.bk2` and `mediapc\UI\videos\hires\Loading_Spinner.bk2` (520,700 bytes each, identical), plus a loose `mediapc\UI\Resources\Anthem\Shared_LoadingScreens.xaml` built by `tools\make_loadinglogo_xaml.ps1` from VCCC-Minimap's copy (`-MarginPx`, `-Size`, `-RingColor`, `-RingPx` and friends to change it). Adds files only.
- **Source:** the logo video comes from `VCCC_mediapc_link_left.zip`. Originals in `work\VCCC_link_left\`.
- **Rebuild** the XAML when VCCC-Minimap's copy changes. Without VCCC-Minimap the logo plays at the stock spinner size.
- **Contains no code.** Untested in game.

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-LoadingLogo
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-LoadingLogo
```
