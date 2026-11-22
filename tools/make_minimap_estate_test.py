"""VCCC-Minimap-EstateTest ("Estate test 3"): the staged minimap with EVERY camera value put back to stock, to find
out whether our camera numbers are what breaks estates.

What we know: the stock minimap keeps the arrow and a steady view deep into an estate; ours shows blown-up map art,
a fat route line (routes are drawn in metres, so: zoomed way in) and loses my arrow, with or without the game's view
context (v4.9e unhook, v4.9p back). Earlier tests: only the distance changed (700) didn't fix it. So this one resets
the lot: speed zoom 2-50, distance 500-700, FOV 55, elevation 60, screen position -0.3, zoom cap 2400.

In game: free roam will look like the stock zoom (farther out, speed zoom back). Drive into an estate. If it behaves,
it's one of these numbers and the next test narrows it down; if not, the cause is somewhere else.

Copies mods/VCCC-Minimap/mediapc as it is right now. Payload is local only (gitignored). Rerun after every minimap change.

python -I tools/make_minimap_estate_test.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc')
DST = os.path.join(ROOT, 'mods', 'VCCC-Minimap-EstateTest', 'mediapc')
HUD = 'Controls/HUDAnnaControl.xaml'
STOCK = {'MinSpeed': '2.0', 'MaxSpeed': '50.0', 'MinDistance': '500.0', 'MaxDistance': '700.0', 'MinFOV': '55.0',
         'MaxFOV': '55.0', 'MinElevation': '60.0', 'MaxElevation': '60.0', 'PositionInViewportY': '-0.3',
         'PositionInViewportX': '0.0', 'MaxiumProjectionSize': '2400'}


def main():
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST)
    zpath = os.path.join(DST, 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(HUD)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    for k, v in STOCK.items():
        t, n = re.subn(rf'(x:Key="A_Double_MiniMap_{k}">)[^<]+(<)', rf'\g<1>{v}\g<2>', t)
        if n != 1:
            raise SystemExit(f'{k} found {n} times')
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'built {os.path.relpath(DST, ROOT)} (all camera values stock)')


if __name__ == '__main__':
    main()
