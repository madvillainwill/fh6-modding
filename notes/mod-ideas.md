# Mod ideas

Rated honestly: **doable** = file/XAML changes with known-working techniques; **check first** = needs one cheap look at what data the game gives that screen before building; **no** = would need a code mod (DLL) or data the game doesn't expose, so not worth trying.

## Map / GPS (submenu of the vibecheckGPS minimap)
| Idea | Verdict | How |
|---|---|---|
| GTA-style top-down car sprite at close zoom, arrows/dots when zoomed out at speed | doable | draw a chunky cel-shaded car into a spare atlas cell (like CarArrow); show it only within a camera-distance range (VisibleRange), keep the always-visible dots as the base layer so nobody can vanish |
| "Now entering TOKYO" GPS card on region change | doable | restyle `RegionEnteredText` (already over the map) as a black card with a pink edge, same animation timing the game uses |
| "ROUTE SET" chip when you drop a waypoint | doable | `CanShowDestination` already drives our flash; add a small chip that shows for 2 s |
| Big, clean distance-to-waypoint readout | check first | find the HUD element that shows the countdown and restyle it (monochrome, bigger digits) |
| Pause map in the same monochrome/pink style | doable | colour values in `MapProfileBrioPause.xml` and its includes (roads, water, icons) |
| Map dims at night | check first | needs a time-of-day value bound in the HUD; if there is none, skip |
| Convoy leader marked on the map (crown) | check first | the convoy list knows the leader; the map icons may not |

## HUD
| Idea | Verdict | How |
|---|---|---|
| Monochrome speedometer with a pink needle/redline | doable | the speedometer is HUD XAML; colours and a thin-line style |
| Skill feed as a proper kill feed (pink accent per chain, fades) | doable | restyle VCCC-SkillHUD's two slots; the game only binds two skills, so no long history |
| Name tags: friends' names in pink, others white | check first | depends on whether the name tag data says "friend" (the map icons do) |
| Start screen: rolling creator credits line | doable | same spot as the website line; after creator approvals |

## Menus
| Idea | Verdict | How |
|---|---|---|
| Narrower make tabs in car select (~10 visible instead of 6) | doable | local copy of the scrolling tab style in A_CarSelect with ItemWidth ~160 |
| 5 rows of cars (smaller tiles) | doable | `tools/make_carselect_rows.py --scale 0.6` (text gets small) |
| Event Lab / tunes browsers with more rows | check first | tunes is a single row under a details panel; needs a layout change, not a value |

## Not worth trying (honest no)
- Rear-view mirror outside the cockpit camera, or a "digital mirror" on the HUD: the game only renders the mirror in cockpit view; a HUD copy would need a DLL that renders a second camera.
- Your own car's brand logo / model name on the HUD: the HUD isn't given your car's make or model.
- A 5th/6th ForzaLink message or custom message text: messages go through the game's network code; other players' games only know the built-in ones.
- Type-to-filter in car select: the car list is native with no text filter hook (use sort by manufacturer + make tabs).

## Horizontal build (2026-11-24)
My notes:
- Horizontal compass bar up top
- Explore other ideas for a horizontal build so it scales reliably across resolutions and HUD %
  - Anchor to top-center and size relative to screen, one reference resolution (1920x1080)
  - Scale from screen height so ultrawide doesn't stretch it; cap bar length by width
  - Safe-area margin from the edges for TVs and odd aspect ratios
  - HUD % as a single root multiplier, clamped so text stays readable
  - The bar as a repeating strip of heading ticks scrolled under a clip

What the files say:
- Heading: the minimap exposes NorthAngle (MiniMapView); the N on the radar ring already rides it. A tick strip
  (two full turns of N / NE / E ... so no wrap maths is needed) can slide by it through a LinearTransformConverter,
  clipped to a window. Same proven pieces as the N orbit and the comets.
- Where: NorthAngle only lives inside the minimap control, which is anchored bottom-left and doesn't know the screen
  width. A bar along the map's top edge is straightforward. A bar at the screen's top-centre means a big offset baked
  per screen (like telemetry / the pop-up: 3840x1600 and 16:9 via the Screen setting).
- Scaling: the HUD already scales from screen height (S = HUD% x min(W/1920, H/1080)), so ultrawide doesn't stretch it.
  HUD % itself is the game's multiplier; XAML can't read or clamp it. The minimap block follows the safe area
  (AdjustableSafeFrame); the notification layer (pop-up, FPS) doesn't.

## Research 2026-11-24: drivatar ghost glitch, rules file, sound and wheel blur

- **Drivatar ghost glitch (user's find):** start a drag race, drive a second, pause, fast travel. The game never closes the drag event session, so free-roam TRAFFIC stays ghosted (see-through, no collision) while everything else works (user: traffic, not drivatars). Nothing about it online (Steam FH6 discussions, Nexus, forums: no hits as of 11-24). Takeaway: the "ghost other cars" state belongs to the event session (Race / EventSession / DragEvents rules or code), not to the HorizonLife feature switches. Rules.zip entries are encrypted (method 22), so those rules can't be read or edited; our readable HorizonLife.rulebot.xml only has EnableFeatureOutcome switches (~70 features; AutoGhost / AutoGhostStunt exist, both on in stock).
- **Rules weather/drivatar fix:** no public mention anywhere of HorizonLife.rulebot.xml, ScriptedWeather or FreeroamDrivatars (searched Nexus, Steam, forums, GitHub). It seems to be passed around privately. Nexus has Traffic Off (#462, solo only, leaves drivatars) and True No Traffic (#541, drivatars stay in solo); neither removes drivatars, so ours is unusual. User-confirmed working (photo mode weather sticks; traffic / roaming AI gone). The user calls it traffic: in FH6 the FreeroamDrivatars switch may cover the roaming AI cars they see as traffic; Traffic Off (#462) / True No Traffic (#541) do traffic through XML instead and could be compared.
- **Sound:** our VCCC-CarAudio = RevoluSound Team Pack (#56), which already does backfires (289 profiles), BOVs, turbo spool rebalance and gear cracks. Add-ons that sit on top of it: Better Turbo Induction Spools (#542, Low/Medium/Loud), Turbo and Supercharger sounds FIXED (#78, RevoluSound-compatible), Enhanced Sports Turbo (#502), STO Sound Mod (#718, supercar spools + V10/V12 backfires). Licences/permissions unchecked; RevoluSound's own licence forbids redistribution.
- **Wheel blur:** not in our pack (AtmosphereMax's GlobalCarAttributes keeps stock BlurRim 0.5/0.5/350). No Wheel Blur (#52, twinflame33) edits GlobalCarAttributes.xml (strobing wheels possible); Horizon Overhaul (#906) smooths the rim blur instead. Ours would have to be a value edit merged into AtmosphereMax's GlobalCarAttributes (same file).

## In-car screen stamp (parked 2026-11-24)
Stamp VIBELINK// (white + purple) onto a car's infotainment screen texture: it's a flat texture in the car's own archive
under `media\cars\`, no live data, one car at a time. First car: 1992 Nissan Skyline GT-R (the screen in the user's
screenshot reads Uconnect-style: All Apps / Phone / FM, "No Device Connected", 12:00). Open questions: which texture in
the car zip holds the screen, and whether the game reads car archives from `mediapc` (else a backed-up swap in
`media`). Packing: tools/fzip_repack.py. ETA ~1 h for the first car.
