# SilentStartMenu

Mutes the music on the start screen (the Continue / Options menu), which ignores the in-game music slider.

- **Source:** "Completely Silent Start Menu" (Nexus file `Completely Silent Start Menu-255-1-1780080343.7z`, downloaded 2026-11-14). Its original files are extracted in `work\CompletelySilentStartMenu\`.
- **What it replaces:** `media\audio\fmodbanks\GLB_RadioPressStart.assets.bank` (8,357,152 bytes, 48 kHz stereo Vorbis, 254.5 s). The replacement is 4,514,688 bytes, 44.1 kHz stereo Vorbis, 254.0 s, SHA256 starting `81BACA83D4037A5C`.
- **How it's installed:** the mod's readme says to overwrite the file in `media\`. This package puts it in the `mediapc\` override folder instead, so the original stays untouched.
- **Compatibility:** the bank header (project/bank GUID) is identical to the game's 2026-08-24 bank; only the size fields differ. The metadata bank `GLB_RadioPressStart.bank` is not replaced.
- **Contains no code** (no DLLs or executables).

## Not verified yet
- Whether the audio is truly silent. The data is 4.5 MB and barely compresses, so it may be very quiet noise rather than digital silence.
- Whether the game reads FMOD banks from `mediapc\Audio\FMODBanks\` in the current version. A September 2026 backup (`mediapc.rar`) used that path for car sounds. If the music still plays, move the file to `media\Audio\FMODBanks\` in this package and deploy again (Deploy-Mod backs up the original).

## Install / remove
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\SilentStartMenu -WhatIf
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\SilentStartMenu
.\scripts\Restore-Vanilla.ps1 -ModName SilentStartMenu
```
