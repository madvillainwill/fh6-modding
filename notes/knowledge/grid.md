# The HUD grid: talking about layout in lines

One spacing unit for the whole HUD so a layout can be said out loud ("pad everything one line", "line the convoy list
up with the GPS box", "speedo two lines in") and land the same on every screen.

## The unit

- **1 line = 12 HUD units.** At 3840x1600 with the in-game HUD scale at 66% that's 11.7 px; 7.9 px at 1080p, 5.3 px
  at 720p. (Units: `S = k * min(W/1920, H/1080)` px per unit, see `layout.md`.)
- Rows **R1, R2...** count up from the bottom edge, columns **C1, C2...** in from the left edge (right-side pieces count
  in from the right: C1r...). Bold line every 4.
- On any 16:9-or-wider screen the HUD is always `1080/k` units tall (1636.4 at 66%), so anything measured from the
  bottom lands at the same height everywhere; only the width changes with the aspect ratio.
- The game keeps about **17.4 extra units on the left**, so a left margin of 7 shows as a 24.4 gap. Measured visible
  gaps today: map 24.4 side / 19 bottom, speedo the same. One open wrinkle: the map frame top was measured at 689 over
  the bottom at scale 1 where the maths says ~681, so heights may be ~8 units off until a screenshot settles it.
- Thin lines: 1 unit is 1 px at 4K-ish screens but half a pixel at 720p (it'll look faint). 1.5-2 units is the
  thinnest that stays crisp everywhere.

## Tools

| Want | Command |
|---|---|
| Where everything sits, in lines | `python -I tools/hud_grid.py table` |
| Grid over a screenshot (any size) | `python -I tools/hud_grid.py overlay shot.png out.png` (`--no-boxes` for grid only) |
| Blank-screen previews, 4 screen sizes | `python -I tools/hud_grid.py previews <folder>` |
| Render the real navi screen without the game | `powershell -NoProfile -STA -File tools\hud_sim.ps1 -Out x.png -Screen 3840x1600 -Layout Clean -Grid` (`-ShowTransient` adds options / chat cards / distance chip) |
| Units <-> lines | `python -I tools/hud_grid.py lines 7 19` / `units 1 2` |

`tools/hud_grid_inventory.json` has the raw chain (file:line, scale, origin) behind every number in the table.

## Where each piece's position lives

| Piece | Anchor | Set in | How to move it |
|---|---|---|---|
| Minimap block (map, chips, chat, marker) | bottom-left | `HUDAnnaControl.xaml` root `Margin` in the staged minimap `UI.zip`; scaled 1.25 by the theme `A_Hud` | `tools/set_minimap_layout.py` pairs (Tight = one line), or a one-shot step script |
| Chips (tag, GPS, COMMS, LINK) | top of the map | navi stack margins in `HUDAnnaControl.xaml` (stack units x1.25) | step script; Clean moves LINK etc. up 25 stack units |
| Radar ring | bottom-left | theme `A_Hud` `VCCC_Thickness_RadarDock` + the game's code offset (~-342 x, +10 y per scale unit) | `tools/set_theme_layout.py`; the minimap's N orbit has to move with it |
| Convoy list | bottom-left | theme `A_Hud` `HUDMiniLeaderboardControl` `Margin` | `tools/set_theme_layout.py` |
| Speedo | bottom-right | theme `A_Hud` `VCCC_Speedo` `Margin` (x1.2) | `tools/set_theme_layout.py` |
| FPS line, pop-up toast | bottom-left | loose `A_NotificationLayer.xaml` in VCCC-Minimap (toast width/bottom baked per screen by the installer) | `tools/set_minimap_layout.py` (FPS margin, toast translate) |
| Skill feed, event score, info feed | top-left | theme `A_Hud` | `tools/make_hud_layout.py` / `set_event_score.py` |
| Car chip, banner, notifications | top-right | theme `A_Hud` | `tools/make_hud_layout.py` |
| Telemetry | page box | theme `A_Telemetry.xaml` translate, baked per screen (`$Screens` in Mod-Menu) | `tools/make_telemetry.py` |

Per-PC picks (Layout, Marker, Night, Roads, Angle) are baked at install; committed files stay in their default form
(`set_brand.py` refuses a baked minimap zip).

## Reading voice commands

- "Pad everything one line" = every corner piece's visible gap 12 units: left margins `12 - 17.4` (so -5.4), bottom 12.
- "Line X up with Y" = same left edge (or same row) in units, after each one's scale.
- "Row 4" = bottom edge at 48 units; "two lines in" = 24 units from that edge.
- Check with `hud_sim.ps1 -Grid` before building, then one screenshot through `hud_grid.py overlay` after.
