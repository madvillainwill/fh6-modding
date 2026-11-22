"""VCCC-Minimap-EstateTest: the staged minimap with the game's map view context unhooked, to find out whether that's
what zooms the map out in estates.

Done: it was. In game the estate map kept our free-roam zoom with this, so tools/make_v49e_minimap.py made the same
two-line change in the regular minimap and the test variant is retired. Nothing to rerun here (and on a v4.9e zip it
stops anyway: the binding's gone).

Everything we set on the minimap camera is a constant (distance 170/170, speed zoom out of reach, cap 242), so the
estate zoom has to come in through the one live input left: ViewContextDataSource="{Binding MapViewContextDataSource}"
on both map views (the map and the edge-arrow layer). This copy drops that binding and nothing else. If the estate
still zooms out with it, the zoom is game code and there's nothing to lock in the files. If something else on the map
breaks without it, switch back to the regular minimap.

Copies mods/VCCC-Minimap/mediapc as it is right now (your per-PC angle/roads/arrows picks included; the installer
doesn't re-bake this variant). Payload is local only (gitignored). Rerun after every minimap change.

python -I tools/make_minimap_estate_test.py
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
OLD = 'ViewContextDataSource="{Binding MapViewContextDataSource}"/>'
NEW = '/> <!-- estate test: the game\'s view context unhooked -->'


def main():
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST)
    zpath = os.path.join(DST, 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(HUD)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if t.count(OLD) != 2:
        raise SystemExit(f'view context binding found {t.count(OLD)} times, want 2 (map + edge arrows)')
    t = t.replace(OLD, NEW)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'built {os.path.relpath(DST, ROOT)} (view context unhooked on both map views)')


if __name__ == '__main__':
    main()
