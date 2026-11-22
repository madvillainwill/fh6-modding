"""v4.9p on the staged VCCC-Minimap UI.zip (or a zip passed in): both map views take the game's view context and
tracking target again (undoes v4.9e and v4.9i). Refuses to run twice.

The stock-minimap estate test settled it: stock keeps the arrow, the art and a steady zoom all the way into an estate.
Without the view context our map lost the car in estates (arrow gone, art blown up). The context is how the game hands
the minimap its estate view; it asks for about stock zoom there, which is why our closer map seemed to zoom out. That
zoom can't be overridden from the files, so estates show the game's zoom and free roam keeps ours.

python -I tools/make_v49p_minimap.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9p'
TRACK_OLD = 'Tag="always follow my car (v4.9i: the host\'s ElementToTrack is ignored)"'
TRACK_NEW = 'ElementToTrack="{Binding ElementToTrack, RelativeSource={RelativeSource FindAncestor, AncestorType={x:Type local:HUDAnnaControl}}}"'
CTX_OLD = re.compile(r'/> <!-- v4\.9e: no game view context, so estates keep our zoom -->')
CTX_NEW = f'ViewContextDataSource="{{Binding MapViewContextDataSource}}"/> <!-- {MARK}: the game\'s view context is back (estates need it) -->'


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49p_minimap: already applied')
    if t.count(TRACK_OLD) != 2:
        raise SystemExit(f'tracking placeholder found {t.count(TRACK_OLD)} times, want 2')
    t = t.replace(TRACK_OLD, TRACK_NEW)
    t, n = CTX_OLD.subn(CTX_NEW, t)
    if n != 2:
        raise SystemExit(f'view context marker found {n} times, want 2')
    if t.count('ViewContextDataSource="{Binding MapViewContextDataSource}"') != 2 or t.count(TRACK_NEW) != 2:
        raise SystemExit('bindings not back exactly twice')
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: view context and tracking target restored on both map views')


if __name__ == '__main__':
    main()
