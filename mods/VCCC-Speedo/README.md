# VCCC-Speedo

My take on the analog speedo. Three versions, pick one in the installer:

- **Standard (mono):** dark glass disc, thin white ring, white needle with a soft halo, rev numbers / gear / speed in the LINK lettering. At the shift point the gear and the ring flash hot pink and the needle tip goes pink, then it's back to plain white.
- **Neon (`VCCC-Speedo-Neon`):** black disc, hot pink ring with a glow, white needle with a pink halo, redline numbers pink. Shift point flashes the gear pink and the ring white.
- **Minimal (`VCCC-Speedo-Minimal`):** just the numbers. Rev numbers, gear and speed, no dial, no needle.

All three sit dead still. The stock speedo wobbles with the car; that's gone.

- **What I couldn't change:** Forza draws its own arc, ticks and needle in code, so those can't be recoloured. The dial versions hide them and draw their own ring and needle; the needle follows the game's own needle angle, so it reads the same. Rev numbers go where the game puts them for each car. Digital and electric speedos are stock.
- **Installs to:** `mediapc\UI\Controls\HUDSpeedometerControl.xaml` (loose). This used to ship inside DarkMode; DarkMode doesn't carry it anymore, so update DarkMode (Fix) before or with this.
- **Built by:** `tools\make_speedo.py` (all three, from the game's current `media\UI.zip`). Rerun after a game update.
- **Contains no code.** Cosmetic, fine online.
