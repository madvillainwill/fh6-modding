# RosySunsets

Warmer, pinker sunrises and sunsets. Also shifts daytime cloud and fog colours, brightens the sun, and makes light rays pink-magenta at all times of day.

- **Author:** TheBlackHand666. [Nexus Mods #1682](https://www.nexusmods.com/forzahorizon6/mods/1682)
- **Source:** "Rosy Sunsets And Sunrises" (Nexus file `Rosy Sunsets And Sunrises 1682 1 2026-10-05T01-13Z 2k4iF2xnL.zip`, downloaded 2026-11-14). The originals are in `work\RosySunsets\`; copies of the game files it overrides are in `work\RosySunsets-orig\`.
- **Contains no code.** Six data files, all added to the `mediapc\` override folder. No game files are replaced.

| File (under `mediapc\`) | Overrides | Change |
|---|---|---|
| `colourgrades\Forte_Dawn_Soft_Highlight.lut` | entry in `media\colourgrades.zip` | new dawn colour grade (same 32³ LUT format) |
| `colourgrades\Forte_Sunset_Soft_Highlight.lut` | entry in `media\colourgrades.zip` | new sunset colour grade |
| `colourgrades\Forte_Dusk_Soft_Highlight.lut` | entry in `media\colourgrades.zip` | new dusk colour grade |
| `TimeOfDay\TimeOfDayA.xml` | `media\TimeOfDay\TimeOfDayA.xml` | 1,479 of 11,057 values |
| `TimeOfDay\TimeOfDayB.xml` | `media\TimeOfDay\TimeOfDayB.xml` | 979 of 9,189 values |
| `TimeOfDay\TimeOfDay.xml` | `media\TimeOfDay\TimeOfDay.xml` | `lightraysColour` 0.9/0.7/0.0 → 1.0/0.05/0.45 |

## Compatibility (checked 2026-11-14)
- The XMLs have the same structure as the game's 2026-08-24 files: same elements, keyframe counts and key times. Only colour and intensity values differ.
- The mod's XMLs use LF line endings with blank lines between elements (the originals use CRLF). The game's own `TimeOfDay.xml` already starts with a blank line and repeats `bloomWeights3`, and the mod keeps both.
- Changes cluster around 07:00 and 19:00, but roughly 15% of midday keyframes change by more than 25% (cloud colours, `FogSunScatterColour`, `SunColorMult`, capped at 1.45).
- No overlap with the other mods or with the current `mediapc\` contents.

## Not verified yet
- Whether a loose `mediapc\colourgrades\*.lut` overrides an entry inside `media\colourgrades.zip`. The mod was built for this layout, and other loose `mediapc\UI` overrides work.
- After a game update, check `Compare-Snapshot.ps1` for changes under `media\TimeOfDay\`. This mod would hide them.

## Install / remove
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\RosySunsets -WhatIf
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\RosySunsets
.\scripts\Restore-Vanilla.ps1 -ModName RosySunsets
```
