"""v4.9zc on the staged VCCC-Minimap UI.zip (or a zip passed in): the estate fix. Refuses to run twice.

Tested in game 2026-11-22: other players show inside estates only with the game's own camera values (Fix camera, all
vanilla); our close camera (distance 150, speed zoom off, cap 213, car at -0.5) hid them, while our map files did not
matter. So:
- camera: vanilla speed zoom 2-50, distance 500-700, FOV 55, car position -0.3, zoom cap 2400 (the tilt stays the
  installer's Minimap angle pick);
- players: vanilla rules, drawn as chevrons that point where they drive, violet for friends and convoy, mint for
  everyone else, at the vanilla dot size (22);
- map picture on at every zoom, estates included.
Your HUD arrow, frame, chips and compass stay.

python -I tools/make_v4zc_minimap.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'v4.9zc'
CAM = {k: v for k, v in mv.STOCK_CAM.items() if k not in ('MinElevation', 'MaxElevation')}


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(zpath) as z:
        veh_raw = z.read(mv.VEH)
        if MARK.encode() in z.read(mv.HUD):
            sys.exit('make_v4zc_minimap: already applied')

        def cam(t):
            for k, v in CAM.items():
                t, n = re.subn(rf'(<System:Double x:Key="A_Double_MiniMap_{k}">)[^<]+(</System:Double>)', rf'\g<1>{v}\g<2>', t)
                if n != 1:
                    raise SystemExit(f'{k} found {n} times')
            return t.replace('<System:Double x:Key="A_Double_MiniMap_MinSpeed">',
                             f'<!-- {MARK}: vanilla camera (ours hid other players in estates) -->\n        <System:Double x:Key="A_Double_MiniMap_MinSpeed">', 1)
        def arrow(t):
            # car spot -0.5 -> -0.3 lifts the car on screen: viewport half-height 330 x 0.2 = 66 up (glow centre 492 -> 426)
            old = 'Margin="0,464,0,0" Width="56" Height="56" IsHitTestVisible="False">'
            if t.count(old) != 1:
                raise SystemExit('HUD arrow glow margin not found once')
            return t.replace(old, 'Margin="0,398,0,0" Width="56" Height="56" IsHitTestVisible="False"> <!-- v4.9zc: follows the vanilla car spot -->')
        hud = mv.edit(z, mv.HUD, lambda t: arrow(cam(t)))
        prof = mv.edit(z, mv.PROFILE, mv.picture_on)
    bom = veh_raw.startswith(b'\xef\xbb\xbf')
    t = veh_raw.decode('utf-8-sig')
    crlf = '\r\n' in t
    t = t.replace('\r\n', '\n')
    if 'v4.9zb' not in t or t.count(mv.DOT_OLD) != 1:
        raise SystemExit('player file is not the vanilla one (v4.9zb)')
    t = t.replace(mv.DOT_OLD, mv.DOT_NEW)
    i = t.index('<ResourceGroup')
    j = t.index('>', i) + 1
    t = t[:j] + mv.TINT + t[j:]
    if crlf:
        t = t.replace('\n', '\r\n')
    veh = (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')
    mv.repack(zpath, zpath, {mv.HUD: hud, mv.PROFILE: prof, mv.VEH: veh})
    print(f'{MARK}: vanilla camera, chevron players (violet / mint), map picture on')


if __name__ == '__main__':
    main()
