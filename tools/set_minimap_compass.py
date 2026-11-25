"""Compass (the installer's on/off pick, experimental), baked into a minimap UI.zip.

The strip itself is tools/make_navi_compass.py: heading ticks sliding with the car and a third copy of the off-screen
player arrows, 650 x 70 on screen, one grid line under the top edge, centred. It lives inside the minimap block, so its
offset depends on where the layout puts the map and on how wide the screen is; this works it out from the layout pick
(tools/set_minimap_layout.py geometry) and the screen pick, at UI scale 66% (the UI scale holders take care of the rest).

  on   shown, placed for that layout and screen
  off  hidden, back at the committed offset (so off is the committed file byte for byte)

python -I tools/set_minimap_compass.py <zip> on|off [--layout Standard] [--screen 3840x1600|16:9] [--aspect 2560:1080]
  --aspect (the monitor's own pixel size) beats --screen: the HUD's size in units follows the real shape, and a 16:10 or
  2560x1080 screen isn't quite either preset.                                                      (--show: current state)
"""
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402
import set_minimap_layout as lay  # noqa: E402

HID = ' Visibility="Collapsed"'
OPEN = re.compile(r'<Grid x:Name="VCCC_Compass"( Visibility="Collapsed")? Grid\.Column="0"')
MOVE = re.compile(r'(<Grid x:Name="VCCC_Compass"[^>]*>(?:\s*<!--[^>]*-->)?\s*<Grid\.RenderTransform><TranslateTransform X=")(-?[\d.]+)(" Y=")(-?[\d.]+)("/>)')
W = 650.0                                               # the strip, map units (x1.25 on screen); navi v9: wider
HUD_W = {'3840x1600': 3927.3, '16:9': 2909.1}           # HUD width in units at UI scale 66% (1600 / 0.9778, 1080 / 0.66)
HUD_H = 1636.4
TOP = 12.0                                              # one grid line under the top edge


def g(v):
    return f'{round(v, 3):g}'


def hud_size(screen, aspect=None):
    """HUD width and height in units at UI scale 66%: S = 0.66 * min(W/1920, H/1080) px per unit."""
    if aspect:
        w, h = aspect
        s = 0.66 * min(w / 1920, h / 1080)
        return w / s, h / s
    return HUD_W[screen], HUD_H


def offset(layout, screen, aspect=None):
    p = lay.presets()[layout]
    geo = lay.geometry(p)
    hud_w, hud_h = hud_size(screen, aspect)
    dx = ((hud_w / 2 - W * lay.HOST_SCALE / 2) - geo['map_left']) / lay.HOST_SCALE
    dy = (TOP - (hud_h - geo['map_top'])) / lay.HOST_SCALE
    return dx, dy


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def main():
    zpath = sys.argv[1]
    with zipfile.ZipFile(zpath) as f:
        raw = f.read(mv.HUD)
    t = raw.decode('utf-8-sig')
    o, m = list(OPEN.finditer(t)), list(MOVE.finditer(t))
    if len(o) != 1 or len(m) != 1:
        raise SystemExit('compass strip not found once (needs tools/make_navi_compass.py)')
    now = 'off' if o[0].group(1) else 'on'
    if '--show' in sys.argv:
        print(f'compass: {now}')
        return
    pick = (sys.argv[2] if len(sys.argv) > 2 else '').lower()
    if pick not in ('on', 'off'):
        raise SystemExit('pick on or off')
    layout, screen = arg('--layout', 'Standard'), arg('--screen', '3840x1600')
    if screen not in HUD_W:
        raise SystemExit('screen must be one of: ' + ', '.join(HUD_W))
    if layout not in lay.presets():
        raise SystemExit('unknown layout: ' + layout)
    aspect = None
    if '--aspect' in sys.argv:
        try:
            aw, ah = (float(x) for x in arg('--aspect', '').split(':'))
            aspect = (aw, ah) if aw > 0 and ah > 0 else None
        except ValueError:
            raise SystemExit('--aspect wants W:H, e.g. 2560:1080')
    dx, dy = offset(layout, screen, aspect) if pick == 'on' else offset('Standard', '3840x1600')
    t2 = OPEN.sub(lambda _: '<Grid x:Name="VCCC_Compass"' + (HID if pick == 'off' else '') + ' Grid.Column="0"', t)
    t2 = MOVE.sub(lambda mm: mm.group(1) + g(dx) + mm.group(3) + g(dy) + mm.group(5), t2)
    if t2 == t:
        print(f'compass already {pick}')
        return
    bom = raw.startswith(b'\xef\xbb\xbf')
    mv.repack(zpath, zpath, {mv.HUD: (b'\xef\xbb\xbf' if bom else b'') + t2.encode('utf-8')})
    print(f'compass {now} -> {pick}' + (f' ({layout}, {screen}: {g(dx)},{g(dy)})' if pick == 'on' else ''))


if __name__ == '__main__':
    main()
