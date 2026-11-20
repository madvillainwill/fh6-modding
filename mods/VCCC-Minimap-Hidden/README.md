# VCCC-Minimap-Hidden

**Retired** from the installer (pick it there to remove it if it's still installed). It was an option for VCCC-Minimap: the same minimap block with the map, its frame and effects, the GPS tag and the region name made invisible. Their space is kept, so the LINK / CHAT row and menu stay put and an empty hole sits bottom-left, ready for a vibecheckGPS overlay.

## Overlay setup (SimHub Dash Studio)
1. Run `gps\Start-GPS.cmd` (telemetry on UDP 5300, e.g. forwarded from Moza).
2. Dash Studio, Overlays, New: add a web page item with `http://127.0.0.1:8787/?bare=1` and place it over the hole (7 px in from the left and bottom edges at 3840x1600 with a 66% HUD).
3. FH6 in borderless windowed mode; make the overlay interactive to use the scroll wheel (zoom) and `N` (fixed north).

- Built by `tools\make_minimap_hidden.py` from the current minimap build; rebuild after a minimap rebuild.
- Contains no code. Untested in game.
