# NoVignette

Removes the darkened screen corners (the vignette overlay) in every season. Opt-in; try it with the game closed and compare before/after at dawn, noon and night, especially in winter (the strongest stock overlay).

- **What:** the five overlay textures `Textures/{,Spring,Summer,Autumn,Winter}Vignette.swatchbin` from `media\postEffects.zip`, every pixel set to neutral 0x80 grey (the stock textures sit at about 0x7f-0x80 in the middle, so 0x80 means "no change"). The stock header (texture ID included) is kept byte for byte.
- **Where:** `mediapc\PostEffects\Textures\` (zip name → mediapc folder, like `media\UI.zip` → `mediapc\UI\`; the game probes `mediapc\PostEffects\` at startup). **Path not yet confirmed in game:** if nothing changes, a Process Monitor capture (Path contains `Vignette`) will show where the game looks.
- **Learned from an earlier no-vignette mod (see Credits):** same idea, but it used `mediapc\Textures\` (the game has no stock `Textures` area, so most likely ignored) and gave each texture a new random ID. This is rebuilt from the game's own files instead.
- **Also darkens the screen, untouched here:** the parametric vignettes in TimeOfDay (RosySunsets owns those) and `media\DynamicPost\Presets.xml` (AM-DynamicPost makes those stronger, so don't combine).
- **Half-strength option:** VCCC's **NoVignette-Soft**.
- Rebuild: `python -I tools\make_novignette.py "E:\XBOX\Forza Horizon 6\Content" mods`
- **Contains no code.**
