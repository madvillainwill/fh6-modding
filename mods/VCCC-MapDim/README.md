# VCCC-MapDim

The map picture at 60% brightness: world map, pause map and the minimap's art, all four seasons. Winter's snow was so bright the icons got lost in it.

- **How:** both colour endpoints of every BC1 block in every tile get scaled by 0.6, right in the compressed data, so each block darkens evenly and nothing gets re-encoded.
- **Why not a tint:** a ColourPrimary on the map's tile layers does nothing in game (tried in build 619).
- **Files:** loose tiles under `mediapc/UI/Textures/Data_Bound/Map_Brio_<Season>/` (85 per season, ~178 MB in all), built by `tools/make_map_dim_tiles.py` from your game. Not in Git. Rerun it after a game update that touches the map art.
