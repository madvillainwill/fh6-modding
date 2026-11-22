# Where I'm at

## Confirmed working (in game, with friends in an estate)

- **Commit d869906** (the tag `snapshot/2026-11-22-estate-fix-working` sits one commit later, on ea736d6, which only adds the name tag change).
- Minimap version: **VCCC-Minimap-Chevrons20**. That's build 416 (b4b0e01) plus 2x player chevrons (3f2d7d8) plus the bold "navi" chevron sprite (d869906).
- Settings: angle **Vanilla** (60), roads **Snug**, HUD scale **66%**, MapIcons-Smoke **off**.
- What fixed it: the **vanilla camera** (speed zoom 2-50, distance 500-700, FOV 55, car spot -0.3, zoom cap 2400). My close camera (distance 150-170, speed zoom off, cap 213-242, car -0.5) made the game drop other players from the minimap inside estates. I ruled things out one change at a time: map files, player filters, sizes and hide/show reactions weren't it.
- On top of that: vanilla player rules drawn as chevrons (violet for friends and convoy, mint for everyone else), my arrow drawn by the HUD (amber chevron and glow), map picture on.

## Built after that, only partly checked

| Commit | What | Status |
|---|---|---|
| ea736d6 | Name tags 75 units closer to the roof, green trim and interaction outline hidden | not checked |
| 7bf66dc | Bottom-left corner 1.25x (map, chips, chat, radar, FPS, pop-up); convoy list as wide as the GPS boxes, header in the chip style; skill score moved right (left 80); map picture 65% see-through at every angle; telemetry re-fit to the bigger map | one screenshot: corner scale looks right |
| 551670a | FPS counter moved right of the compass ring (the N marker ran through it) | not installed yet |

## Open issues

1. **Player chevrons too big in free roam** at 2x (they cover my own arrow up close). Try **Chevrons 1.5x**; a 1.25x version takes minutes. Size never mattered for the estate fix.
2. **Map looks flat with an empty dark band at the top** at the Vanilla tilt. A lower angle (Google 50 / Google 40) should fix both, but tilt is the one camera value I haven't tested in estates yet. Test with friends; back to Vanilla if they vanish.
3. **Close free-roam zoom is gone** (vanilla zoom sits farther out and has speed zoom). Test versions to see what can come back: **Fix camera (close zoom)**, **(our cap)**, **(our car spot)**. Each puts back one of my values over the vanilla camera. No camera change ships without an estate test first.
4. **HUD arrow position** is calculated for the vanilla car spot (glow top 398), not measured. Check it sits right on the car.
5. **Telemetry at 1.25x**: calculated (left -63.25, bottom -108.25, scale 2.0985). Check it lines up with the map frame.
6. **Convoy list**: narrower rows might squeeze long gamertags. The new header (CONVOY + count, black box, white outline) needs a look.
7. **Version tag reads build 416** on Chevrons15/20 because they were cut from 416. Cosmetic; rebrand once I pick the final version.
8. **Installer clutter**: a dozen minimap test versions in the Minimap dropdown (VanillaMap, VanillaControl, VanillaPlus, FixSize, FixCamera, FixCameraAll/Close/Cap/Pos, Chevrons, Chevrons15/20). Once the final setup is picked, fold it into the standard minimap and retire the rest.
9. **Per-PC bake on Chevrons20**: its UI.zip carries my local angle bake (60 plus faint picture). Don't commit that file as is.
10. **Retro loader header** shows my gamertag ("... presents"). Committed, not pushed; make up my mind before anything goes public.

## Tools for this round

- Estate/camera test versions: `tools/make_minimap_vanilla_variants.py`. Bigger chevrons: `tools/make_minimap_bigger_chevrons.py`. Chevron sprite: `tools/set_player_chevron.py chevron_navi <mods>`.
- Corner layout: `tools/set_corner_scale.py` (S = 1.25, refuses a second run). For the theme A_Hud files: `set_event_score.py <theme> game` before committing, `topleft` after.
