"""Set the minimap camera angle inside a minimap UI.zip (the installer's "Minimap angle" pick).

Only A_Double_MiniMap_MinElevation / MaxElevation in Controls/HUDAnnaControl.xaml change; the zip is rebuilt with
fzip_repack.py so everything else stays byte for byte. Does nothing when the angle is already right.

python -I tools/set_minimap_angle.py mods/VCCC-Minimap/mediapc/UI.zip 89
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ENTRY = 'Controls/HUDAnnaControl.xaml'


def main():
    zpath, angle = sys.argv[1], float(sys.argv[2])
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    keys = ('MinElevation', 'MaxElevation')
    now = [float(re.search(r'<System:Double x:Key="A_Double_MiniMap_' + k + r'">([^<]+)<', t).group(1)) for k in keys]
    if all(abs(v - angle) < 1e-6 for v in now):
        print(f'minimap angle already {angle:g}')
        return
    for k in keys:
        t, n = re.subn(r'(<System:Double x:Key="A_Double_MiniMap_' + k + r'">)[^<]+(</System:Double>)', rf'\g<1>{angle:g}\g<2>', t)
        if n != 1:
            raise SystemExit(f'{k} not found')
    tmp = tempfile.mkdtemp()
    xaml = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(xaml, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fzip_repack.py')
    r = subprocess.run([sys.executable, '-I', tool, zpath, out, f'{ENTRY}={xaml}'], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('repack failed:\n' + r.stdout + r.stderr)
    shutil.move(out, zpath)   # temp is often on C: and the repo on D:, so not os.replace
    print(f'minimap angle {now[0]:g} -> {angle:g}')


if __name__ == '__main__':
    main()
