"""VCCC-Minimap-EstateTest: the staged minimap with the camera put back at the stock distance (700, ours is 170), to
test the estate fix before it goes in the regular minimap.

Round 1 of this test (the game's view context unhooked) is in the regular minimap since v4.9e; it stopped the estate
zooming OUT, but driving deeper into an estate still made the map blow up (zoom IN). MaxiumProjectionSize (242) is
what really sets the zoom, as long as the camera's own view is bigger than it. At distance 170 the camera's view only
just reaches 242, so anywhere the camera ends up closer to the map (lower ground, estates) the view drops under the
cap and the map magnifies. At 700 the view is far bigger than the cap everywhere, so the cap holds the zoom.

What to check in game: free roam should look the same (you already see the cap there), and an estate shouldn't blow
up. The risk: map icons are said to scale with camera distance, so arrows and icons may come out bigger. If they do,
this doesn't go in as is.

Copies mods/VCCC-Minimap/mediapc as it is right now (your per-PC angle/roads/arrows picks included; the installer
doesn't re-bake this variant). Payload is local only (gitignored). Rerun after every minimap change.

python -I tools/make_minimap_estate_test.py [--distance 700]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc')
DST = os.path.join(ROOT, 'mods', 'VCCC-Minimap-EstateTest', 'mediapc')
HUD = 'Controls/HUDAnnaControl.xaml'
KEYS = ('A_Double_MiniMap_MinDistance', 'A_Double_MiniMap_MaxDistance')


def main():
    dist = float(sys.argv[sys.argv.index('--distance') + 1]) if '--distance' in sys.argv else 700.0
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST)
    zpath = os.path.join(DST, 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(HUD)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    for k in KEYS:
        a = f'<System:Double x:Key="{k}">170</System:Double>'
        if t.count(a) != 1:
            raise SystemExit(f'{k} = 170 found {t.count(a)} times')
        t = t.replace(a, f'<System:Double x:Key="{k}">{dist:g}</System:Double> <!-- estate test: stock distance, the cap holds the zoom -->')
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'built {os.path.relpath(DST, ROOT)} (camera distance {dist:g})')


if __name__ == '__main__':
    main()
