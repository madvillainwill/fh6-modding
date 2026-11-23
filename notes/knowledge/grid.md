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
- **The HUD's edges are the screen's edges.** Checked against a 3840x1600 screenshot (2026-11-23, build 550): map frame
  3.9 units from the left and 17.7 from the bottom (maths 4.5 / 16.5), 581 x 829 (maths 580 x 830). An older note said the
  game keeps 17.4 extra on the left; that's the telemetry page box, not the HUD. Radar ring measured 34 / 37 in from the
  map (maths 36.8 / 36.8): the game's own radar offset is right to within the screenshot's ~2 units.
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

- "Pad everything one line" = every corner piece 12 units from its screen edges (map margin 12,0,0,12).
- "Line X up with Y" = same left edge (or same row) in units, after each one's scale.
- "Row 4" = bottom edge at 48 units; "two lines in" = 24 units from that edge.
- Check with `hud_sim.ps1 -Grid` before building, then one screenshot through `hud_grid.py overlay` after.
