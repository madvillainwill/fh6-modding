# Changelog

What changed between versions, newest first. Build number = commit count, so every commit is a build. Hours are active time going by the commit timestamps; the in-game testing between commits runs on top of that.

## Next up, becomes 7.0 (builds 578-621)
**Purple and white, a map that tells you who's who, and a pile of new switches**
44 commits so far, Nov 23-24, about 9 hours of commit time. None of it is seen in game yet except where it says so.

- Colours got a rule: white and purple (#9B30FF) only in the UI, fading between each other or to clear. The old violet, hot pink and amber accents are gone from the navi, telemetry, skill score, speedos and menus.
- Who's who on the map: friends and convoy are cyan, everyone else grey, you're the amber chevron. Everyone shares one folded chevron shape now, a bit wider and thicker, and your marker is the same size as the rest. The group route line is cyan, and friends on the radar match. The big world map and the pause map have their picture dimmed so winter snow stops drowning the icons.
- The navi corner kept evolving. VIBELINK// has a black outline (a try with the game's pixel font only drew the N: those spare fonts only have a gear display's digits and letters), and every 10 s it slides with a purple afterimage and ONLINE flashes beside it. The build line sits after it and only ducks out during the slide. GPS// boots like an old terminal (dots fill, a percent counts up, then ACTIVE) and has a little dish that fades and swings. COMMS// has its signal bars and 5G back. All boxes have thin black edges and the text is bigger and all one white. Comets run under FORZALINK, around the picked message and once around the map frame at boot.
- The radar ring is bigger and tucked in the map's top-right corner. Your car on it is the same amber chevron as on the map, and the N rides inside the ring.
- New switches:
  - **Compass strip** (experimental): a heading strip at the top centre that also points at off-screen players.
  - **Map mode**: Light (no glass), Dark (night glass all the time), Auto (clear by day, dark with your headlights on). Replaces Map at night On/Off.
  - **Game UI scale**: the map, radar, convoy list, speedo, telemetry and pop-ups keep their 66% size and spot at any in-game UI scale (the laptop test at 1080p was huge).
  - **Player arrow size**: Normal or Large (1.4x, a test for spotting people when estates zoom the map out).
  - **Wheelspins**: Vanilla or Quick.
- Every dropdown says what it does now, and the vanilla pick is labelled as such, like Vanilla (green dots) or Vanilla (full width). Mods got real names too: Remove transmission whine, Killfeed style skill scores, Nametag height, Skip intro videos and so on. The dead Arrows setting is gone.
- New mods: **Remove traffic** (no traffic or festival cars, from ItsReaperGirl's True No Traffic) and **Remove transmission whine** (from TheCordisDie's, rebuilt on the current files). Quick wheelspins started as Nelethor's mod.
- Weather and Drivatars: confirmed working in game (changed the weather in photo mode, backed out, snow turned off).
- Telemetry: one glass panel lined up on the map's spot, the same glass as the map, no corner brackets. G-FORCE is out, and a CAMBER row (front L/R, rear L/R) is in. Accents are purple.
- The game's Skill Chain / XP popup lives in the top-left column now, under the skill and info feeds: left-aligned, a bit smaller, a softer pop-in, and it drifts off to the top-left. The banked skill score fades white to purple.
- The convoy list stacks up from the JOINED CONVOY box, which sits right above the map (the game sorts names alphabetically, so new people land mid-list anyway). The FPS counter is bigger, in the bottom-left. Chat cards got the same padding as every other box.
- Black Ice pause tiles sit under 90% black (82% on the picked one): as dark as they go with the art still showing. Name tags sit 10% higher.
- Loaders: Retro is ViBECiTY now (close-up, the Supra launching past with a big backfire), plus a new NiGHTDRiVE loader and VML-Seasons (snow, leaves, rain or summer haze). Drift is retired. Every loader has a Credits card that rolls the creators our mods grew out of, straight from the README, and a done screen with ViBECHECK in big block letters. Music on/off is kept per loader.
- The navi went back to the build-436 look that worked: three boxes (GPS / COMMS / FORZALINK) with square bullets, wide-spaced labels and a purple ACTIVE on each, the soft white frames, and VIBELINK// in the same face with the build after it. The terminal boot, dish, bars, slide and comets all stayed.
- Your chevron and the radar N are the same purple as everything else now (the N bigger, with a thin black edge). Name tags lost the status / quick-chat pill ("35 Action") that sat on the name.
- New mod: **Darker map picture**. The map art itself at 60% brightness (world map, pause map, minimap), because the game ignored the tint I tried first. Roads, icons and routes stay bright.
- The world map drew every player twice (two groups both drew arrows and the game nudged them apart): one arrow each now.
- Fixes along the way: the compass strip went missing for two builds (the marker step ate it) and came back, the version line follows the build again, and the loading tip and mod descriptions say the new colours in all 12 languages.

## 6.0 (builds 510-577)
**A cleaner navi screen, the convoy as boxes, layout presets that fit every screen**
68 commits, Nov 22-23, about 7 hours of commit time (plus a lot of mock-ups and in-game looks between them).

- The minimap's corner got rebuilt from the ground up. VIBELINK// sits wide and short at the top with a thin white line under it and a comet running along it, then just two boxes: GPS// with ACTIVE in violet, and FORZALINK// with the key at the end. Press it and the four messages open right under it, centred. Everything's in the game's wide bold font, plain caps, tight, the same size, and sits the same distance in from the map frame. The radar ring moved up into the map's top-right corner.
- The convoy list is boxes now, see-through like the map, no ugly CONVOY bar. It hangs from a fixed spot above the map, and when someone joins, a darker JOINED CONVOY box shows up on top of it and their row flashes violet.
- ForzaLink chat messages sit in the map's bottom-left and stack up from there.
- The drift radar shows chevrons instead of boxes.
- Layout presets: Standard, Clean, Bare, Tight, Even, Tall and friends, each a small file, checked against the maths on eight screen sizes. Measured against a real screenshot, so the HUD lines up with the screen edge for real.
- Map tweaks: roads ranked like a sat-nav (freeways brightest), crisp road edges, no more map shake, and your car is the small amber chevron by default.
- New mod: Weather and Drivatars. Turns off the game's scripted weather (so photo mode weather sticks), with or without the free-roam AI cars. Switch off = vanilla.
- The loaders: down to VML, Retro and Drift. Settings wait for Apply now. Retro got a whole new night run over a bridge into a bright city. A bunch of other looks came and went along the way.
- Name tags sit a bit lower. The game finder also catches the Xbox app's 'Forza Horizon 6_1' style folders, which tripped up my laptop.


## 5.0 (builds 463-509)
**Four loaders, a livelier GPS chip, and a telemetry wheel glow-up**
47 commits, Nov 22, about 1.6 hours of commit time (most of the art and testing happened between commits).

- The loaders split the mod list into two groups now: base mods (plain on/off) first, then the mods with options (versions, themes, songs). A setting with only one choice hides itself.

- The installer comes in four looks now: VML, Drift (the tandem drift trainer), Retro (a night cruise into a neon city) and Throwback (the word-shaped window). Each has its own icon and can have its own song, the music fades in and out properly and actually stops when you close it. Retro's intro got a lot of love: the Supra spools up, backfires and launches, the RX-7 comes out of the city, tyres roll, dust kicks up, exhaust pops on the shifts.
- VML runs on the same engine as the other three now, so a fix lands in all four at once. Mod previews pop up as a glass card next to your mouse in every loader with the picture, the name and what it does.
- The GPS chip on the minimap does more. After every idle screen and when you pull away, a little satellite the size of the 5G badge flips through five frames from near-white to violet, then the violet one stays and turns slowly. The ViBELiNK wordmark fades white to violet, and the FPS line moved inside the map above the version text. (I tried relabelling the FPS text and it hung the start screen, so that went straight back out.)
- The minimap boot animation no longer replays every time you unpause or close telemetry. The idle screen waits a minute after you stop, then shows every 3 minutes. Other players' arrows lost the skill star and flash, friends and convoy get a soft white glow underneath, and on the radar non-friends are mint like on the map, with an amber N. The angle setting is just Vanilla now, because the game sets the tilt itself and the other picks did nothing.
- Telemetry got a proper steering wheel: the MOMO wordmark on the horn button, an H-gate beside it laid out like my 7-speed, and the pedals in their own block with amber percentages. The wheel turns further than the game's own pointer so a 540 wheel reads like 1080.
- Smaller stuff: name tags sit closer to the roof with no pointer under them, the banked skill score twinkles and the cheers sit beside it at an angle, skill text is bigger, loading themes are listed as Summer / Autumn / Winter / Spring, the launch splash is the GReddy 180SX pair, and the Now Playing card is as wide as the vibecheck badge. Code comments and notes got rewritten so they read like me.

## 4.6 - 4.9 (builds 360-462)
**New VML installer, and estates finally behave**
103 commits, Nov 21 early morning to Nov 22 afternoon, about 14 hours of commit time.

- The installer got rebuilt as VML (ViBECHECK MOD LOADER): its own confirm card, a progress bar that lights up mod by mod, a success card at the end, and hover text on every dropdown option in all 12 languages. Plus extra looks on the same engine: a trainer-style Retro window with two R34s tandem drifting across a pixel sunset, an Arcade attract screen and a big see-through Logo window.
- New minimap settings: Road width (Stock / Snug / Balanced / Thin, so roads stop looking fat up close), a Marker pick (vanilla arrow, chevron, or a little amber top-down car whose headlights come on with yours), and an opt-in Map at night switch that darkens the map when your lights are on.
- Estates were a mess: other players vanished, my own arrow shrank and blinked, the map zoomed way out. After a pile of test versions it turned out my close camera was what made the game drop players in there. Back on the vanilla camera it's fixed, and your marker is drawn by the HUD at a fixed spot so it never shrinks or blinks. Players show up in estates and stay there.
- The navi corner got bigger and busier: GPS and COMMS run a connect sequence, the LINK row reads [V] FORZALiNK: ACTiVE, OFFLINE is readable now (text used to bleed through), a quick iNiTiALiZiNG screen plays when the HUD comes up, and the recalibrating screen pops up while you're parked. The whole bottom-left block is 1.25x so it fits a 66% HUD.
- Colours and icons: friends and convoy violet, everyone else mint like the pause map, folded 3D chevrons on the map, players bigger so they don't turn into slivers, map icons smoky grey. Name tags lost the green trim.
- The telemetry page got dressed up (wheel, gear gate, pedal rows, the map's glass and brackets), the speedo sits the same distance from the edges as the minimap, the pause menu mouse works again, and the Black Ice picture tiles sit under an 80% black layer.
- Cleanup: 15 test and broken versions retired, the chevron version folded into the standard minimap so every setting reaches it, and dead options dropped (duplicate screen picks, FX packs nobody ever saw in game, the vanilla profile).

## 4.0 - 4.5 (builds 347-359)
**Navi screen cleanup, zoom fixed for real**
13 commits, one evening (Nov 20-21), about 1.5 hours of commit time.

- The chip stack on the minimap became one column: GPS on top, COMMS with signal bars and 5G under it, LINK on its own row at the same width, with the LINK / CHAT options opening right under it. The GPS chip got a little satellite icon.
- The idle "signal recalibrating" screen comes in later and less often, and while it's up the signal actually drops: GPS reads OFFLINE in blinking red and the COMMS bars fade out. It also keeps clear of the boot screen so they don't pile up.
- The map kept zooming back out when you drove. The game's own speed zoom was still opening it up to the old limit, so I capped it at the standing-still view. It holds close now, which is what you want for tandems.
- Easier to read: event, dealer and activity icons faded back so players stand out, drivatars and far-off players get their own sizes, and your arrow leaves a short fading violet trail while you move.
- Small stuff: the compass N stays inside the ring with a black outline, the tag sparks don't clip, the skill cheers are short and loud now (DAMN SON!, OHSHiT!).
- Installer: its own icon (a hot pink bunny head), and if something goes wrong (a setting didn't apply, Python missing, Forza still running) it ends on CHECK THE LOG instead of claiming success.

## 3.4 - 3.9 (builds 334-346)
**Navi screen rework and a friendlier installer**
13 commits, one evening (Nov 20), about 1.7 hours of commit time.

- The navi stack got a full pass: ViBELiNK tag up top with just an underline and the version, a wider GPS chip with a 5G badge, a new COMMS: ACTiVE chip with LiNK beside it, and the ForzaLink options inside the map. Signal bars dip now and then so it doesn't look frozen.
- Zoom locked close, player icons resized to match: you solid white, strangers and edge arrows mid grey.
- The boot screen plays on a fresh HUD load, not every unpause, and clears about a second after you drive off.
- Convoy and invite banners were landing in the wrong spot (that layer stretches across the whole screen, not the usual 16:9 box). They're small and tucked into the map's corner now, and the installer sets the spot for your screen shape. Name tags sit closer to the roof.
- The installer shows a SUCCESS! card when a job goes through, or CHECK THE LOG in red if something stopped part way. The header got laid out properly and a dead button went.

## 3.0 - 3.3 (builds 236-333)
**A proper installer window, and a lot of minimap back-and-forth**
98 commits, Nov 19-20, about 15.5 hours of commit time.

- The installer is a real window now: folding sections, an on/off switch per mod plus a dropdown for its version or loading theme, and one Apply that shows the plan before doing anything. The old text menu is still there underneath. Early on Apply quietly handed over an empty selection and did nothing; fixed. Then: resizable window, a drag bar for the log, it notices when the game opens or closes, per-PC dropdowns (screen size, minimap angle, FX, event score) and hover previews.
- Players kept popping in and out or vanishing in estates, so I rolled back to the build that had run fine all night and added only the estate rule and new colours on top. Friends and convoy violet, everyone else smaller, your arrow white, the shaded 3D chevron built in, routes in the group colours, the N on the radar ring.
- The speedo became its own mod (mono, neon and numbers-only), all held still with no shake, with a steady shift light instead of a strobe. Telemetry turned into one compact dark-glass table that reaches into the ultrawide side band and finally updates live.
- Four more menu songs at half the old volume, a Now Playing strip above the bunny badge, a spinning bunny and the stacked club logo on the boot screen. Name tags lost their bar for plain white lettering, violet for friends and convoy.
- Safety: the installer only backs up the game's own files, so mod-added files always come out on uninstall, and the install record survives a failed install. A validator now checks every mod file against the game's own before anything gets committed.

## 2.0 - 2.1 (builds 179-235)
**The ViBELiNK navi screen gets built out properly**
57 commits, Nov 17-19, about 6.5 hours of commit time.

- The minimap became a shorter see-through navi panel with a fixed close view (the speed zoom kept zooming out and staying out, so it's off). LINK / CHAT got their own row, chat cards sit inside the map in the LINK lettering, and the version shows on the map tag and boot screen.
- Arrows instead of dots: your own purple, friends light purple, non-friend convoy silver, everyone else small dark arrows. Map icons at half opacity, thinner see-through routes.
- The radar settled as a round compass in the navi's bottom-left: dark glass, bezel ticks, the north marker riding the ring, blindspot warnings white when close and red when someone's right on you.
- Telemetry's General page became a slim cluster above the speedo (the values came up blank at first, so they use the game's own text now). The banked skill score is pink with sparks and cheers, and the HUD dims at night when your headlights are on.
- I put players back on the map in estates, but they popped in and out, so that got pulled again. Same with a car-change boot replay that kept firing in estates.
- Atmosphere has bloom fully off and the extra fog back to stock, car select tiles are bigger, VIBECHECK marks show in car select, tuning, Creative Hub and the pause menu, and mods are grouped into categories in the installer.

## 1.x (builds 1-178, before version numbers)
**First three days: installer, minimap, dark menus**
178 commits, Nov 14-17, about 34 hours of commit time.

- Built the installer from scratch: a menu of every mod with its status, install one or everything, and every original backed up so uninstalling puts the game back exactly. It finds the game by itself, flags mods a game update or repair undid so one key reinstalls them, and has profiles, a known-good preset and 11 languages.
- Took the VCCC minimap through something like 40 versions into a tall dark-glass GPS-style map: crisp roads, signal and route chips, a boot screen, ForzaLink messages as alert cards, and speed zoom only above 75 mph so tandems keep a close view.
- Players kept dropping off the map, worst in estates. My custom player icons were the cause, so I went back to the stock player setup. The minimap and dark mode also got rebuilt on the current game files, because the old ones predated Drift Attack and were hiding the rivals HUD and some roads.
- Menus and HUD: dark mode with Dim, Silver and glass options, toned-down pink, see-through name tags, the score feed in the left column, a proximity radar, more rows in car select and the Creative Hub. Two Options-screen crashes only happened with my greyscale menu experiments installed, so those got pulled.
- Loading and start screen: themed loading videos made from club shots, vibecheck tips, club splash images at launch, my own start-menu tracks, and a fast-startup option. Atmosphere got a calmer rebuild without the bloom glare and lens flares.
- Side tools: vibecheckGPS (a browser map of the game fed by Data Out) and a one-click crash recorder for offline testing, which is how I found most early start-screen crashes were Gaming Services falling over, not the mods.
