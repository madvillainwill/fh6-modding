"""v4.9z on the staged VCCC-Minimap UI.zip (or a zip passed in): black estate background again (undoes v4.9x): the
map picture fades out once the game zooms out past free roam (220-280). Players were easier to see on black (build 403)
than on the blotchy picture (build 405). Refuses to run twice.

python -I tools/make_v49z_minimap.py [zip]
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
MARK = 'v4.9z'
OLD = re.compile(r'<Resource key="vccc_tiles_visible_range" min_distance="0" min_fade_distance="0" max_distance="0" '
                 r'max_fade_distance="0" /> <!-- v4\.9x:[^>]*-->')
NEW = (f'<Resource key="vccc_tiles_visible_range" min_distance="0" min_fade_distance="0" max_distance="280" max_fade_distance="220" /> '
       f'<!-- {MARK}: picture fades out when the game zooms out past free roam; estates on black -->')


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(zpath) as z:
        raw = z.read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49z_minimap: already applied')
    t, n = OLD.subn(NEW, t)
    if n != 1:
        raise SystemExit(f'v4.9x tiles range found {n} times')
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapProfileBrioHud.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: estates on black again')


if __name__ == '__main__':
    main()
