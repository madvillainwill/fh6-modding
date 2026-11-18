# VCCC-NameTags

Player name tags above cars, toned down so they stop blocking the road.

- **Bright name with a black edge:** 70% opacity on top of the game's own fade (`--opacity`), the name pure white with a black outline (8 black copies of the name nudged 2.5 units round it, the same trick the stock shadow uses) instead of the offset grey shadow.
- **Smaller:** drawn at 0.64 instead of the stock 1.3 (about half the size) (`--scale`).
- **Name-only in free roam:** level / prestige boxes, the right-hand box and the badge are hidden while you're free-roaming. Races and playground games keep them (positions, teams).
- **Name colours:** white; players in your convoy light purple (#C9A6FF); convoy members who aren't your friends silver (#A3AAB3). Uses the label's own IsInConvoy / IsFriend flags (the same ones the stock convoy icon uses).
- **Down on the roof:** pulled 90 units lower than stock (`--lift -90`), no leader line (`--lift`, `--line` bring them back). Long gamertags shrink to fit the width of a ~10-letter name (`--fit 520`).
- **Can't do:** shrink with distance. The game doesn't give the tag a distance value (only its own fade).
- **Installs to:** `mediapc\UI\Scenes\Anthem\AR_OpponentLabel.xaml` (loose). Built by `tools\make_nametags.py` from the current game's copy; rebuild after a game update.
- **Contains no code.** Cosmetic, fine online. Untested in game (2026-11-15): the leader line's end point is estimated from the pointer arrow's size, so it may need a nudge.
