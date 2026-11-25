# Feature status (2026-11-24, build 621)

What's in, where it stands, and what needs a look in game. "Seen" = I've seen it work in game; everything else is built and validated but not looked at yet.

## Confirmed in game, changed since (re-check these)
| Feature | Seen | What changed after |
|---|---|---|
| Estate players on the minimap | build 416 (vanilla camera) | chevron shape, sizes and colours (593, 608, 614, 618) |
| Telemetry live values | 11-19 | full redesign up to 621 (camber row, no G-force) |
| Standard layout edges | screenshot at 550 | UI scale holders (589/592); should be identical at 66% |
| Radar spot | 11-25 capture | nudged 7.2 right (614), self icon = amber chevron |
| FPS line doesn't hang the game | 487 | moved (581/583), still a plain binding |
| Weather (photo mode weather sticks) | 11-24 | nothing |

## Not seen yet
| Feature | Where it lives | Notes |
|---|---|---|
| Navi v10 title (pixel font, outline, slide + ONLINE) | minimap zip, make_navi_v8..v10 | the old five-copy trail never showed in game; v9 replaced it |
| GPS// terminal boot + swinging dish | minimap zip | boot seen ~605/608, dish is 614 |
| COMMS// bars + 5G, FORZALINK comets | minimap zip | |
| Compass strip (experimental, On here) | set_minimap_compass.py | dots 3x since 618, purple marks since 621 |
| Player colours: cyan friends, mint others, amber you | make_player_cyan.py, make_navi_v9 | |
| Marker same size as others | set_minimap_marker.py SMALL 1.06 | |
| Player arrow size (Normal here) | set_minimap_arrow_size.py | |
| Map mode Light / Dark / Auto (Auto here) | set_minimap_night.py | telemetry glass follows (Auto = dark) |
| World + pause map picture dimmed | make_map_dim.py | tint 112,112,120 |
| Game UI scale (66 here) | set_hud_size.py | holders are 1 at 66 |
| XP / Skill Chain popup right of the map | theme A_Hud, left 594 | |
| Event score in the top-left column (here) | set_event_score.py | |
| Convoy list + JOINED CONVOY box | theme A_Hud, minimap notif layer | |
| Telemetry v4 (camber, no brackets, map glass) | make_telemetry_v3/v4.py | camber is the game's own string per tyre |
| Radar friends cyan | Global_Theme_Default (themes) | |
| Black Ice tiles 90% / 82% | make_darkmode_silver.py --tiles-only | |
| Name tags 10% higher (Y 270) | VCCC-NameTags AR_OpponentLabel | |
| Wheelspins Quick (here) | set_wheelspin.py | |
| Remove traffic | VCCC-NoTraffic | mediapc\GameTunableSettings isn't on the Procmon-checked list |
| Remove transmission whine | VCCC-NoTransmissionWhine | Revolusound copies fixed locally too |
| Speedo Minimal, night HUD dim, location banner | themes / VCCC-Speedo | long in use, never formally checked |

## Loose ends
- `backups/angle.json` still says Google 30; it's read as Vanilla (60), harmless.
- The `best` profile names AtmosphereMax-Lite, MenuMusic-Opana and plain LoadingLogo; I run full Atmosphere, Endless Sea and LoadingLogo-Silver. Applying `best` would swap those back.
- Which end of the radar chevrons is the front was never checked.
- VERSION is still 6.0; this batch becomes 7.0 when I call it.
