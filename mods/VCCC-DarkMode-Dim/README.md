# VCCC-DarkMode-Dim

VCCC-DarkMode with the bright picture tiles toned down to match its dark glass: a 45% black layer over every picture tile (20% on the selected one, so it still stands out) and white text on them. Option for **VCCC-DarkMode**; picking it in `Install-Mods.cmd` while DarkMode is installed offers to switch.

- **Why:** DarkMode already makes the text tiles dark glass with white text, but the picture tiles (tile art, tile videos, festival pass, convoy/friends, sync & exit, world map) kept full-brightness art with dark text. Those are the bright patches left in the pause menu and tile screens.
- **How:** one shared style, `VCCC_Style_TileDim` in `Global_KitParts.xaml`: a plain black roundtangle with no picture and no effects, the same kind of material DarkMode's glass tiles use. It goes over the picture and under the text and lock icon in `H_Template_ImageTile` and `H_Template_VideoTile` (`Global_KitParts.xaml`), and in the world-map, social, festival-pass and sync-and-exit tiles (`A_PauseMenu.xaml`). Those tiles' text uses two white text styles defined right before first use. Everything else is identical to VCCC-DarkMode.
- **Not a greyscale effect:** the first DarkMode-Mono (`Saturation=0`, including materials with no picture) crashed on Options. This uses none of that.
- **Stronger or lighter:** `powershell -File tools\make_darkmode_dim.ps1 -Dim 140 -DimFocused 60` (black opacity 0-255; default 115 = 45%, selected 51 = 20%), then press F in the menu.
- **Not covered yet:** featured live tiles (`Shared_FeaturedLiveTile.xaml`) and the garage/upgrade/livery tile screens (`Shared_TiledMenus.xaml`).
- **Untested in game.** If a menu crashes or looks off, pick VCCC-DarkMode in the menu to switch back.
- **Contains no code.**
