# VCCC-MapIcons-Mono

Every map icon in greyscale (minimap and the world map).

- **How:** each icon texture (BC7) is greyed block by block by setting every endpoint colour to its luminance, so shapes and transparency stay exactly as they were. Built by `tools\make_map_icons_mono.py` from the current game's copies.
- **Main icon sheet:** `ForteMapIconSheet` belongs to VCCC-CarArrow, which now greys the whole sheet around its arrow. Install CarArrow as well, or the main sheet keeps its colours.
- **Installs to:** `mediapc\UI\Textures\(hires\)data_bound\Horizon_Map\icons\MapIcons\` (loose, ~96 MB). The payload is generated and not kept in Git; rebuild after a game update.
- **Contains no code.** Cosmetic. Untested in game.
