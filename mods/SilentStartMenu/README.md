# SilentStartMenu

Mutes the music on the start screen (the Continue / Options menu), which ignores the in-game music slider.

- **Author:** MadMERCY. [Nexus Mods #255](https://www.nexusmods.com/forzahorizon6/mods/255) ("Silent Startup - Completely Silent Start Menu")
- **Source:** "Completely Silent Start Menu" (Nexus file `Completely Silent Start Menu-255-1-1780080343.7z`, downloaded 2026-11-14). Its original files are extracted in `work\CompletelySilentStartMenu\`.
- **What it replaces:** `media\audio\fmodbanks\GLB_RadioPressStart.assets.bank` (original: 8,357,152 bytes, 48 kHz stereo Vorbis, 254.5 s). The replacement is 4,514,688 bytes, 44.1 kHz stereo Vorbis, 254.0 s, SHA256 starting `81BACA83D4037A5C`.
- **How it's installed:** it replaces the game's file in `media\`, as the mod's readme says. `Deploy-Mod.ps1` copies the original to `backups\vanilla\` first, and `Restore-Vanilla.ps1` puts it back.
- **Why not `mediapc\`:** a Process Monitor capture on 2026-11-14 showed the game opens FMOD banks straight from `media\audio\fmodbanks\` and never checks `mediapc` for audio.
- **Compatibility:** the bank header (project/bank GUID) is identical to the game's 2026-08-24 bank; only the size fields differ. The metadata bank `GLB_RadioPressStart.bank` is not replaced.
- **Contains no code** (no DLLs or executables).

## Things to know
- A game repair or update restores the original bank, which brings the music back. Reinstall the mod from the menu afterwards. If the update changed the original, `Restore-Vanilla.ps1` skips the file with a warning instead of overwriting the new version.
- Not verified yet: whether the audio is truly silent. The data is 4.5 MB and barely compresses, so it may be very quiet noise rather than digital silence.

## Install / remove
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\SilentStartMenu -WhatIf
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\SilentStartMenu
.\scripts\Restore-Vanilla.ps1 -ModName SilentStartMenu
```
