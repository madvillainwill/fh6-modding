# TBD

Ideas and requests that aren't built yet. The feasibility notes come from reading the game files; nothing here has been tried in game unless it says so.

## Minimap
- **Second, permanently zoomed-in minimap** next to the ForzaLink options. *Experimental, roughly 50/50.* Duplicate the minimap's camera (`MapViewControllerTrackingMiniMap`), renderer (`MapCustomRenderElement`) and icon camera (`...MiniMapAnchoring`) in `HUDAnnaControl.xaml` with a fixed close distance. Main risk: the engine may only allow one live minimap (render target / shared resources), so test in steps: bare map picture first (about 250×250, no icons), then icons, then frame and label.

## Loading screens
- **Full-screen splash and loading videos at 66% HUD:** take the video `MediaElement` out of the HUD-scaled layer in `A_Splash.xaml` and `Loading.xaml`, with `Stretch="UniformToFill"`, shipped as a loose-file mod (`VCCC-FullscreenVideo`, order 45).

## Not doable with file mods
- Hotkey or mouse-wheel minimap zoom, or a runtime north-up toggle: needs code injected into the game (input hook + memory patch).
