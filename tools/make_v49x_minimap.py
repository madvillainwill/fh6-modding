"""v4.9x on the staged VCCC-Minimap UI.zip (or a zip passed in): the map picture stays on at every zoom again (undoes
v4.9r's estate fade). With the HUD-drawn arrow (v4.9u) the picture no longer hides anything, and dark vector-only
estates read worse than the faint picture. Refuses to run twice.

python -I tools/make_v49x_minimap.py [zip]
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
MARK = 'v4.9x'
OLD = re.compile(r'<Resource key="vccc_tiles_visible_range" min_distance="0" min_fade_distance="0" max_distance="280" '
                 r'max_fade_distance="220" /> <!-- v4\.9r:[^>]*-->')
NEW = (f'<Resource key="vccc_tiles_visible_range" min_distance="0" min_fade_distance="0" max_distance="0" max_fade_distance="0" /> '
       f'<!-- {MARK}: map picture on at every zoom, estates included -->')


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(zpath) as z:
        raw = z.read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49x_minimap: already applied')
    t, n = OLD.subn(NEW, t)
    if n != 1:
        raise SystemExit(f'v4.9r tiles range found {n} times')
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapProfileBrioHud.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: map picture on at every zoom')


if __name__ == '__main__':
    main()
