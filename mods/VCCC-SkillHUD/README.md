# VCCC-SkillHUD

The skill-chain popup, calmed down. Same info, one fixed spot.

- **What changes:** new skills cross-fade in place (the one that's no longer active fades out in 0.15 s) instead of sliding up and bouncing. The chain score and multiplier appear in their slot when you start scoring instead of flying in from below, and the score block no longer shakes. The pulse when points land, the cancel "fall" and the final-score pop are stock.
- **Installs to:** `mediapc\UI\Controls\HUDSkillControl.xaml` (loose file, overrides the copy inside `UI.zip`). Works with or without VCCC-Minimap.
- **Built by:** `tools\make_skillhud.py` from the current game's `media\UI.zip`. It only touches the slide animations, so after a game update just rebuild:
  ```powershell
  python -I tools\make_skillhud.py "<game>\media\UI.zip" mods\VCCC-SkillHUD\mediapc\UI\Controls\HUDSkillControl.xaml
  ```
  The script stops if the file's layout changed, rather than guessing.
- **Contains no code.** Cosmetic, fine online.
- **Status:** untested in game (2026-11-15).

## Install / remove
Use `Install-Mods.cmd`, or:
```powershell
.\scripts\Deploy-Mod.ps1 -ModPath .\mods\VCCC-SkillHUD
.\scripts\Restore-Vanilla.ps1 -ModName VCCC-SkillHUD
```
