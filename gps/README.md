# vibecheckGPS

A clean HD GPS map of FH6 in any browser: a second screen, a tablet or phone on your Wi-Fi, or a SimHub dash / overlay on top of the game. It's the game's **own map art** (no third-party map tiles), upscaled 2x so the roads stay sharp up close, and it turns with your car like a real satnav. Sharp black frame, hot-pink accents, a white arrow with a black outline, a pink trail behind you.

No SimHub needed. It reads the game's built-in **Data Out** telemetry, which is a normal game setting, so it's fine online too: nothing touches the game.

> **Status:** works end to end with the built-in demo drive. **Untested with the real game yet**, see [First drive](#first-drive-check) for the one-minute check.

## Setup (once)
1. **Build the map tiles** from your game files (read-only, about 40 s, ~340 MB in `gps\tiles\`, kept out of Git):
   ```
   python -I gps\make_gps_tiles.py
   ```
   It finds the game the same way the installer does (`GamePath` in `fh6.config.psd1`, or auto). Wrong one? Add `--game "<folder with forzahorizon6.exe>"`.
2. **In the game:** Settings > HUD and Gameplay:
   - Data Out: **On**
   - Data Out IP Address: **127.0.0.1**
   - Data Out IP Port: **8787**
3. Double-click **`gps\Start-GPS.cmd`**. It starts the server and opens the map. Close the window to stop it.

The game only sends while you're actually driving: menus, pauses, replays and rewinds show **NO SIGNAL** and the map waits where you were.

Needs Python 3 (standard library only for the server; the tile builder also uses numpy and ffmpeg).

## Using it
| Do | How |
|---|---|
| zoom | `+` / `-`, mouse wheel, pinch, double-click |
| north up / turn with the car | compass button or `N` |
| speed zoom (pulls out as you go faster) | `AUTO` or `A` |
| season (the map art changes with it) | season button or `S` |
| look around | drag; it follows the car again after 15 s, or hit `RECENTER` / `Space` |
| km/h / mph | tap the speed, or `U` |
| trail on / off | `T` |
| numbers (position, heading, packets) | `I` |
| full screen | button or `F` |

In turn-with-the-car mode the map follows where the car is **going**, not where its nose points, so it stays steady through a drift; the arrow shows your nose, so you see the angle. Use `?rotate=nose` if you'd rather the map follows the nose.

Your last zoom, season and toggles are remembered per browser.

## On a tablet or phone
Start it with `--lan` (`Start-GPS.cmd --lan`). The window lists the address to open, like `http://192.168.x.x:8787/`. The first time, Windows asks whether Python may use the network: allow **Private networks** only. That's your call; nothing here changes firewall settings by itself.

With `--lan`, anyone on your network can open the map and watch where you're driving, live. Use it on your home network only. `--lan` opens just the page; the game's telemetry port stays on 127.0.0.1 unless you also add `--udp-bind 0.0.0.0` (then any device on the network can send it positions too).

## SimHub at the same time
The game sends to one address only. Two ways to keep SimHub working:
- **vibecheckGPS first:** game -> 8787 (as above), and vibecheckGPS passes every packet on unchanged: `Start-GPS.cmd --forward 127.0.0.1:8888` (8888 is SimHub's FH6 port; add more targets after it). Upside: the map works with SimHub closed.
- **SimHub first:** leave the game pointed at SimHub and add a UDP forward to `127.0.0.1:8787` in SimHub's FH6 game settings (forwarding section). The map then only works while SimHub runs.

To not type options every time, copy `gps.config.example.json` to `gps.config.json` and edit it (`port`, `http_port`, `lan`, `udp_bind`, `forward`, `rate`). Command-line options win. Keep away from UDP ports 5200-5300: the game uses that range itself.

## As a dash or overlay
- **SimHub Dash Studio:** add a Website (web view) element with the map URL. On a dash that runs on another device, use the PC's LAN address (start with `--lan`), not 127.0.0.1.
- **Over the game:** a SimHub overlay with that element, with the game in borderless window. Any Chromium app window works too, e.g. `msedge --app=http://127.0.0.1:8787/?bare=1`, kept on top with your favourite always-on-top tool.

URL options (stack them with `&`):
| Option | What it does |
|---|---|
| `?bare=1` | no buttons, no frame, see-through background: just map and arrow |
| `?shape=circle` | round minimap with a thin ring and a pink north notch |
| `?zoom=6.4` | start zoom (6 = 1.35 m per pixel; each +1 is twice as close; 1.5 to 8.5) |
| `?north=1` | north up |
| `?season=Winter` | Autumn, Spring, Summer or Winter |
| `?speedzoom=0` | no speed zoom |
| `?units=mph`, `?speed=0` | speed in mph / hide the speed |
| `?trail=0` | no pink trail |
| `?anchor=0.64` | how far down the screen the car sits when the map turns with it |
| `?arrow=1.3` | arrow size |
| `?status=1` | show NO SIGNAL / WAITING even with `bare=1` |
| `?debug=1` | numbers panel on |
| `?poll=1` | poll `/state` instead of the live stream (for picky embedded browsers) |

A round overlay: `http://127.0.0.1:8787/?bare=1&shape=circle&zoom=6`.

## If no data arrives
- Check the three Data Out settings and that you're driving, not in a menu.
- The server window shows packets per second. `0 pkt/s` while driving means nothing reaches it.
- FH6 from the Xbox app is a full-trust desktop app, so sending to 127.0.0.1 should just work. If it doesn't, two things you can try yourself:
  - point the game at the PC's own LAN address instead and start with `--udp-bind 0.0.0.0`;
  - or, from an admin command prompt, allow the game to reach localhost:
    `CheckNetIsolation LoopbackExempt -a -n=Microsoft.ForteBaseGame_8wekyb3d8bbwe`
    (undo with `-d` instead of `-a`). That's a Windows setting, so it's your decision; nothing here runs it.
- `[... packets of N bytes ignored]` in the window means something else is sending to that port (FH6 Data Out is always 324 bytes).
- Another program already on 8787? The server says so and stops. Use `--port` / `--http-port` (and match the port in the game).
- A `--forward` name that can't be found stops the server at start; use the IP address instead.

## After a game update
If an update touches the map art, the server says so when it starts. Rebuild: `python -I gps\make_gps_tiles.py` and reload the page.

## First drive check
1. Press `I` for the numbers.
2. Drive north (towards the snowy mountains): `z` goes up. Drive east (towards the sea): `x` goes up.
3. The arrow should sit on the drawn roads, within a few metres.
4. The last line of the numbers (and the server window) says how the game's heading compares with the direction you actually drive. After half a minute of normal driving with some turns it should say `yaw ok`. If FH6 turned out to count heading differently from FH5, it corrects itself and says `yaw corrected`. Until it says one of those, the map and arrow follow only the direction you drive (and hold it when you stop), so a wrong heading can't spin the map.
5. Known spots: the festival car meet is around x -1982, z -864; the Daikoku meet around x -409, z -6541.

## How it works
- `make_gps_tiles.py` decodes level 3 of `media\ui\textures\data_bound\Map_Brio_<Season>.zip` (8 x 8 BC1 textures of 1024 px = 8192 px for the whole map, 2.69 m per pixel), upscales it 2x (light denoise, lanczos, sharpen; each piece filtered with a margin from its neighbours so there are no seams) and cuts a standard 256 px tile pyramid, zoom 0 to 6 (`tiles\<season>\<z>\<x>\<y>.jpg`, zoom 6 = 16384 px, 1.35 m per pixel). Same game files in, same bytes out.
- Where things sit comes from the game's own map profile (`MapIncludeSharedResources.xml` in `media\UI.zip`): the art covers a 22035 m square starting at x -12548, z -11281. A position maps to `u = (x + 12548) / 22035`, `v = (10754 - z) / 22035` of the map (z is north, so it's flipped for the screen). The art sits about 3.8 m east of that frame (fitted on 130 speed-trap and drift-zone gates from the track files), which the page corrects.
- `vibecheck_gps.py` reads the 324-byte Data Out packets (position at byte 244, yaw at 56, speed at 256), works out the travel direction from the last fraction of a second of positions, and streams the car to the page at up to 30 updates a second (`/events`, `/state` for polling). The page plays it back about 0.1 s behind, smoothly interpolated, so motion is fluid at any frame rate.
- `web\` is a small canvas renderer: no libraries, no web fonts, nothing loaded from the internet.

## Credit
Inspired by TagForce's **Forza Horizon GPS Maps for SimHub**, the FH5 map I loved driving with. This one is rebuilt from scratch for FH6 around the game's own map art.

## Run it inside SimHub instead (no extra window)
Like the FH5 SimHub map, SimHub can serve the page and feed it the car itself:
1. Double-click `gps\Install-SimHub.cmd` (asks for admin once, copies the page and tiles into SimHub's `Web\vibecheckgps`).
2. Use `http://127.0.0.1:8888/vibecheckgps/?bare=1` in your Dash Studio overlay (or open it in a browser).
No `Start-GPS.cmd` and no extra forwarding: it reads SimHub's own game data (`/api/getgamedata`), so SimHub just needs FH6 telemetry as usual. Rerun the installer after rebuilding tiles or updating the page.

**Overlay controls:** scroll wheel = zoom, drag = pan, **double-click = fixed north on/off** (in an overlay the game has the keyboard, so `N` only works in a normal browser window).

## One zoom for every screen (and Stream Deck buttons)
Zoom and fixed north are shared: change them in any browser tab and the OBS source and SimHub overlay follow within a second (they can't take clicks themselves). For buttons (Stream Deck "Website"/web request actions, hotkey tools), open these links in the background:
- `http://127.0.0.1:8787/view?zoom=in` / `?zoom=out` / `?zoom=7` (a level, about 3-9)
- `http://127.0.0.1:8787/view?north=toggle` / `?north=on` / `?north=off`
These need `Start-GPS.cmd` running (the SimHub-served copy has no shared settings).
