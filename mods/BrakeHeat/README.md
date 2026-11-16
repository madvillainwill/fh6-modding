# BrakeHeat

Realistic brake heat and cooling (third-party "Realistic Brake Heat & Cooling", Nexus 1598). Opt-in, offline only. The file is encrypted, so what it changes can't be reviewed; it was built 2026-09-22, before the 11-05 game update.

- **File:** `mediapc\Physics\PhysicsSettings.ini` (68,676 bytes, SHA256 `5799B932…1D018B6A`), as shipped by the author. The stock `media\Physics\PhysicsSettings.ini` is the same size but dated 2026-11-05, so this copy predates the current physics settings.
- **Encrypted on PC:** 16-byte header then 16-byte blocks; it can only be compared by hash. Whatever the 11-05 update changed in physics is replaced by this older file while it's installed (if the game reads it from `mediapc` at all).
- **Unconfirmed:** whether the game reads `PhysicsSettings.ini` from `mediapc` (the startup capture only confirmed `Physics\suspension`). If brakes feel unchanged, it's probably inert; a Process Monitor capture (Path contains `PhysicsSettings`) while loading free roam settles it.
- **Physics/handling change:** offline only. Remove it in the menu if anything feels off or the game won't load.
- **Contains no code.**
