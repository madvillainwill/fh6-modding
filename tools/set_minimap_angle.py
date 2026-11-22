"""Set the minimap camera angle inside a minimap UI.zip (the installer's "Minimap angle" pick).

A_Double_MiniMap_MinElevation / MaxElevation in Controls/HUDAnnaControl.xaml change, and with --roads the map
picture under the vector roads drops to a faint layer (MapProfileBrioHud.xml alpha FAINT; 0 would be roads only,
like minimap 30), so the game's crisp roads lead: the "Google" pick is 50 degrees plus that. Without --roads the picture
comes back. The zip is rebuilt with fzip_repack.py so everything else stays byte for byte. Does nothing when
both are already right.

python -I tools/set_minimap_angle.py mods/VCCC-Minimap/mediapc/UI.zip 89
python -I tools/set_minimap_angle.py mods/VCCC-Minimap/mediapc/UI.zip 50 --roads
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ENTRY = 'Controls/HUDAnnaControl.xaml'
FAINT = '90'   # Google: the map picture stays, faint, under the crisp roads (0 = roads only)
PROFILE = 'MapProfiles/MapProfileBrioHud.xml'
# the dimmed map picture under the roads; its alpha is the only thing --roads touches
ART = re.compile(r'(<Symbolizer type="tiles_fow" sort_order="1"><Texture resource_key="background_textures_3"/>'
                 r'<ColourPrimary r="\d+" g="\d+" b="\d+" a=")(\d+)("/>)')


def read(zf, name):
    raw = zf.read(name)
    return raw.startswith(b'\xef\xbb\xbf'), raw.decode('utf-8-sig')


def main():
    args = [a for a in sys.argv[1:] if a != '--roads']
    roads = '--roads' in sys.argv[1:]
    zpath, angle = args[0], float(args[1])
    zf = zipfile.ZipFile(zpath)
    bom, t = read(zf, ENTRY)
    pbom, p = read(zf, PROFILE)
    zf.close()
    keys = ('MinElevation', 'MaxElevation')
    now = [float(re.search(r'<System:Double x:Key="A_Double_MiniMap_' + k + r'">([^<]+)<', t).group(1)) for k in keys]
    art = ART.findall(p)
    if len(art) > 1:
        raise SystemExit(f'map picture line found {len(art)} times')
    want_alpha = FAINT if roads else '255'
    angle_ok = all(abs(v - angle) < 1e-6 for v in now)
    art_ok = not art or art[0][1] == want_alpha   # no line = the game's own map profile (VanillaMap): angle only
    if angle_ok and art_ok:
        print(f'minimap angle already {angle:g}, roads only {"on" if roads else "off"}')
        return
    tmp = tempfile.mkdtemp()
    reps = []
    if not angle_ok:
        for k in keys:
            t, n = re.subn(r'(<System:Double x:Key="A_Double_MiniMap_' + k + r'">)[^<]+(</System:Double>)', rf'\g<1>{angle:g}\g<2>', t)
            if n != 1:
                raise SystemExit(f'{k} not found')
        xaml = os.path.join(tmp, 'HUDAnnaControl.xaml')
        open(xaml, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
        reps.append(f'{ENTRY}={xaml}')
    if not art_ok:
        p = ART.sub(rf'\g<1>{want_alpha}\g<3>', p)
        prof = os.path.join(tmp, 'MapProfileBrioHud.xml')
        open(prof, 'wb').write((b'\xef\xbb\xbf' if pbom else b'') + p.encode('utf-8'))
        reps.append(f'{PROFILE}={prof}')
    out = os.path.join(tmp, 'UI.zip')
    tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fzip_repack.py')
    r = subprocess.run([sys.executable, '-I', tool, zpath, out] + reps, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('repack failed:\n' + r.stdout + r.stderr)
    shutil.move(out, zpath)   # temp is often on C: and the repo on D:, so not os.replace
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'minimap angle {now[0]:g} -> {angle:g}, roads only {"on" if roads else "off"}')


if __name__ == '__main__':
    main()
