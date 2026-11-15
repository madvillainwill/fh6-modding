# TBD

Ideas and requests that aren't built yet. Feasibility notes are from read-only analysis; nothing here has been tried in game unless it says so.

## Minimap
- **Second, permanently zoomed-in minimap** next to the ForzaLink options. *Experimental, roughly 50/50.* Duplicate the minimap's camera (`MapViewControllerTrackingMiniMap`), renderer (`MapCustomRenderElement`) and icon camera (`...MiniMapAnchoring`) in `HUDAnnaControl.xaml` with a fixed close distance. Main risk: the engine may allow only one live minimap (render target / shared resources), so test in steps: bare map picture first (about 250×250, no icons), then icons, then frame and label.
- **Speed-dependent zoom:** 2× zoom under 60 mph, stock zoom above. *Feasible.* `A_Double_MiniMap_Min/MaxSpeed` and `Min/MaxDistance` in `HUDAnnaControl.xaml`, e.g. MinSpeed 24 / MaxSpeed 27 (m/s, assumed), MinDistance 250 / MaxDistance 600. The game blends between the two, so it's a short ramp (about 54 to 60 mph), not a hard switch. Units to confirm in the first test.
- **Always north-up:** *Feasible as a fixed setting.* `IsRotatedToCarHeading="false"` on both minimap view controllers. No hotkey toggle possible without a DLL.
- **Player arrow → black dot.** See feasibility notes in the chat, 2026-11-14.

## Loading screens
- **Custom spinning logo:** move it toward the bottom-right corner and make it 2× bigger (it shrank with the 66% HUD).
- **Full-screen splash and loading videos at 66% HUD:** take the video `MediaElement` out of the HUD-scaled layer in `A_Splash.xaml` and `Loading.xaml`, with `Stretch="UniformToFill"`, shipped as a loose-file mod (`VCCC-FullscreenVideo`, order 45).

## Not feasible with file mods
- Hotkey or mouse-wheel minimap zoom, or a runtime north-up toggle: needs code injected into the game (input hook + memory patch).
