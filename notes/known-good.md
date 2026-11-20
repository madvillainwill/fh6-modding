# Known-good setup

Snapshot: `snapshots/2026-11-15_125332_known-good.csv` (16,764 files; XML/XAML/INI/DLL/PNG/BMP/LUT/swatchbin hashed). `Test-ModSetup`: PASS, 0 notes. Git tag: `known-good-2026-11-15`.

| Mod | Files | Biggest file + SHA256 (first 12) |
|---|---|---|
| AtmosphereMax | 19 | `media\lensflare\LensFlares.xml` `34DFF012D9F0` |
| FastStartup | 2 | `version.dll` `8F47514B464B` |
| NoVignette | 5 | `mediapc\PostEffects\Textures\AutumnVignette.swatchbin` `F6BE4F74A90F` |
| RosySunsets | 6 | `mediapc\colourgrades\Forte_Dawn_Soft_Highlight.lut` `E2B7B9CDCA10` |
| SilentStartMenu | 1 | `media\audio\fmodbanks\GLB_RadioPressStart.assets.bank` `81BACA83D403` |
| VCCC-DarkMode | 91 | `mediapc\UI\Scenes\Anthem\A_FestivalPassScene.xaml` `A4E43190E9D0` |
| VCCC-LoadingLogo | 2 | `mediapc\UI\videos\Loading_Spinner.bk2` `7D57C95D4BC9` |
| VCCC-LoadingScreens | 12 | `mediapc\UI\videos\hires\pgc3600_loading_1.bk2` `943FC1934794` |
| VCCC-Minimap | 31 | `mediapc\UI\Textures\Anthem.zip` `8EE792676BAA` |
| VCCC-StartScreenVideo | 2 | `mediapc\UI\videos\hires\pgc3556_start_screen_01.bk2` `943FC1934794` |

## What's been tested
- One online run with every mod above installed: start screen, loading spinner, ~80 s of free roam, no crash. (Loading screens were stills, not our video.)
- The game reads our `mediapc` copies for UI, TimeOfDay, colourgrades and **PostEffects\Textures** (NoVignette works); confirmed by a Process Monitor capture.
- AtmosphereMax's replaced `media` files load (lens flares, weather, tracks, physics FX, car attributes).

## The crashes weren't the mods
- **Gaming Services crashes over and over:** 37 times in three days, always at fault offset `0x50beab` (GamingServices.DLL 10.0.26100.9656, package 39.118.30001.0). Several times FH6 died 4-6 s later, always at `forzahorizon6.exe+0xf67b`. That started before most of these mods existed.
- Start-screen deaths "when pressing Options" fit: Options and "Syncing data..." talk to Gaming Services.
- It took FH6 down with the Xbox app closed too (no FH6 crash entry, just Gaming Services at `0x50beab` again). With the Xbox app open the retry worked, and so far keeping it open looks like a workaround until Gaming Services gets updated or reinstalled. One data point, so don't bet the house on it.
- A LiveKernelEvent 141 (GPU engine timeout, recovered) showed up once too; unrelated.
- **Fix (admin):** update Gaming Services in the Microsoft Store (Library -> Get updates). If it keeps crashing, reinstall it: `Get-AppxPackage *gamingservices* -AllUsers | Remove-AppxPackage -AllUsers`, then reinstall from `ms-windows-store://pdp/?productid=9MWPM2CQNLHN` and reboot.
- **Process Monitor + online = the game closes itself** (exit code 200). Capture-Crash is offline only. `tools\watch_game.ps1` is the online-safe watcher (no driver, no process handle).
- The greyscale mods (DarkMode-Mono, MonoMenus) were installed during two crashes and are retired anyway. With Gaming Services crashing on its own, they may have been innocent.
