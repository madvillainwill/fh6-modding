# VCCC-NameTags

Player name tags above cars, toned down so they stop blocking the road.

- **See-through:** 45% opacity on top of the game's own fade (`--opacity`).
- **Smaller:** drawn at 0.85 instead of the stock 1.3 (about two-thirds the size) (`--scale`).
- **Name-only in free roam:** level / prestige boxes, the right-hand box and the badge are hidden while you're free-roaming. Races and playground games keep them (positions, teams).
- **Floated up with a leader line:** the tag sits 70 units higher (`--lift`) with a thin neon-pink line and dot down to the car (`--line`).
- **Can't do:** shrink with distance. The game doesn't give the tag a distance value (only its own fade).
- **Installs to:** `mediapc\UI\Scenes\Anthem\AR_OpponentLabel.xaml` (loose). Built by `tools\make_nametags.py` from the current game's copy; rebuild after a game update.
- **Contains no code.** Cosmetic, fine online. Untested in game (2026-11-15): the leader line's end point is estimated from the pointer arrow's size, so it may need a nudge.
