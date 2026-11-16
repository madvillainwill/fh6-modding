# VCCC-Minimap-Hidden

Option for VCCC-Minimap: the same minimap block (build 30) with the map, its frame and effects, the GPS tag and the region name made invisible. Their space is kept, so the LINK / CHAT row and menu stay put and an empty 442x860-unit hole sits bottom-left, ready for a vibecheckGPS overlay.

## Overlay setup (SimHub Dash Studio)
1. Run `gps\Start-GPS.cmd` (telemetry on UDP 5300, e.g. forwarded from Moza).
2. Dash Studio, Overlays, New: add a web page item with `http://127.0.0.1:8787/?bare=1` and place it over the hole. At 3840x1600 with 66% HUD that is about 433x843 px, 7 px in from the left and bottom edges.
3. FH6 in borderless windowed mode; make the overlay interactive to use the scroll wheel (zoom) and `N` (fixed north).

- Built by `tools\make_minimap_hidden.py` from `builds\minimap\UI_30_wide.zip`; rebuild after a minimap rebuild.
- Contains no code. Untested in game.
