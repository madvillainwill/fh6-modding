# AM-DynamicPost

AtmosphereMax Color Grade's dynamic post presets only: stronger default vignettes and AM's tonemap (rebased onto the current game file). Works against NoVignette; pick one or the other. Opt-in.

- **Credit:** the Color Grade add-on of AtmosphereMax 2.3.x by its Nexus author (mod 432).
- **What:** `media\dynamicpost\Presets.xml`, current stock with Color Grade's 56 value changes: the 4 default vignettes get Top Power 1.5 -> 1.59, ScaleY 2.958 -> 3.076, Bottom Power 1.8 -> 1.48 and a slightly yellow bottom tint; the 4 default tonemaps get adaptive keys 20/95 and filmic exposure 0.195 (the same tonemap AtmosphereMax already sets in the track settings).
- **Adds vignetting and tonemap changes**, which is the opposite of what NoVignette aims for. Install either this or NoVignette, not both.
- **Not shipped:** Color Grade's `TimeOfDay\TimeOfDay{,A,B}.xml`, because RosySunsets owns TimeOfDay.
- **Built by** `tools\make_atmospheremax.py` (see the AtmosphereMax README). Independent of AtmosphereMax (can be installed alone). Layer `media\`. Offline only. Untested in game.
