# Known-good setup (2026-11-15)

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
- 12:32 run, online: start screen, loading spinner, ~80 s of free roam, no crash. (Loading screens were stills, not our video.) Every mod above installed.
- The game reads our `mediapc` copies for UI, TimeOfDay, colourgrades and **PostEffects\Textures** (NoVignette works); confirmed by a Process Monitor capture.
- AtmosphereMax's replaced `media` files load (lens flares, weather, tracks, physics FX, car attributes).

## The crashes weren't the mods
- **Gaming Services crashes over and over:** 37 times since 11-12, always at fault offset `0x50beab` (GamingServices.DLL 10.0.26100.9656, package 39.118.30001.0). Several times FH6 died 4-6 s later, always at `forzahorizon6.exe+0xf67b`. That started before most of these mods existed.
- Start-screen deaths "when pressing Options" fit: Options and "Syncing data..." talk to Gaming Services.
- **Fix (your PC, admin):** update Gaming Services in the Microsoft Store (Library -> Get updates). If it keeps crashing, reinstall it: `Get-AppxPackage *gamingservices* -AllUsers | Remove-AppxPackage -AllUsers`, then reinstall from `ms-windows-store://pdp/?productid=9MWPM2CQNLHN` and reboot.
- **Process Monitor + online = the game closes itself** (exit code 200). Capture-Crash is offline only. `tools\watch_game.ps1` is the online-safe watcher (no driver, no process handle).
- The greyscale mods (DarkMode-Mono, MonoMenus) were installed during two crashes and are retired anyway. With Gaming Services crashing on its own, they may have been innocent.

## 2026-11-15 evening
- 17:31 crash with the Xbox app closed: GamingServices.exe crashed at `0x50beab` again (32nd since 11-12, package still 39.118.30001.0) and FH6 went with it (no FH6 crash entry). Mods at the time: the 17:28-17:29 updates (DarkMode, Minimap 17, LoadingScreens, LoadingLogo); SkillHUD/NameTags/CarArrow not installed.
- 17:32 retry with the Xbox app open: worked. One data point (an earlier run without the app also worked); if it holds, keeping the Xbox app open is a workaround until Gaming Services is updated/reinstalled.
- 17:06: a LiveKernelEvent 141 (GPU engine timeout, recovered) was logged; separate from the above.
