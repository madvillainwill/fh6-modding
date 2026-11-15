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

## Look and position (2026-11-15)
The loading-screen logo sits in the **top-right** corner (~4 px in at 3840×1600), **225** UI units (25% smaller), on a **solid black disc** with a sharp **neon pink** ring (`#FF2BD6`, ~4 px). A loose `mediapc\UI\Resources\Anthem\Shared_LoadingScreens.xaml`, built by `tools\make_loadinglogo_xaml.ps1` from VCCC-Minimap's copy: `-MarginPx`, `-Size`, `-RingColor`, `-RingPx` to change it. If VCCC-Minimap's copy changes, rebuild. Untested in game.

- **Loading-message spinner (2026-11-15):** the small dot spinner next to loading messages is neon pink instead of the yellow-green accent (`-SpinnerColor`).

- **Top-left, smaller, tighter (2026-11-15 evening):** moved to the top-left corner, 25% smaller (video 225 -> 169 units), and the black disc + ring now hug the artwork: the video is cropped round to 82% of its frame (`-DiscScale 0.82`) instead of showing its whole black square. The ring sits ~4 px from the corner; the loading text goes to its right. `-Corner TopRight` puts it back. The loading tips moved to the bottom-left to make room.
