"""v4.9r on the staged VCCC-Minimap UI.zip (or a zip passed in): the map picture fades out when the game zooms the
minimap OUT past our free-roam view. Undoes v4.9q's zoom-in fade. Refuses to run twice.

Turns out estates zoom the map out, not in (finer picture, smaller arrow in the clip). Can't stop that zoom from the
files, so at least the blotchy picture goes: free roam (camera distance 170) keeps it, it starts fading at 220 and is
gone by 280. Estates show roads, route and arrows on dark glass.

python -I tools/make_v49r_minimap.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'MapProfiles/MapProfileBrioHud.xml'
MARK = 'v4.9r'
OLD = re.compile(r'<Resource key="vccc_tiles_visible_range" min_distance="110" min_fade_distance="140" '
                 r'max_distance="0" max_fade_distance="0" /> <!-- v4\.9q:[^>]*-->')
NEW = (f'<Resource key="vccc_tiles_visible_range" min_distance="0" min_fade_distance="0" max_distance="280" max_fade_distance="220" /> '
       f'<!-- {MARK}: the picture fades out when the game zooms out past our free-roam view (estates) -->')


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49r_minimap: already applied')
    t, n = OLD.subn(NEW, t)
    if n != 1:
        raise SystemExit(f'v4.9q tiles range found {n} times, want 1')
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapProfileBrioHud.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: map picture full up to camera distance 220, gone by 280 (free roam is 170)')


if __name__ == '__main__':
    main()
