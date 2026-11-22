"""v4.9l on the staged VCCC-Minimap UI.zip (or a zip passed in): the orbiting N follows the compass ring again
(make_radar RING_BOTTOM 45: the FPS counter moved up off the map's bottom frame line). Refuses to run twice.

python -I tools/make_v49l_minimap.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_radar import RING_LEFT, RING_BOTTOM  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9l'
OLD = re.compile(r'Margin="\d+,0,0,\d+" IsHitTestVisible="False" ZPanel.ZIndex="7"> <!-- v4\.9[jk]: N orbit follows the ring[^>]*-->')


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49l_minimap: already applied')
    new = (f'Margin="{RING_LEFT - 7},0,0,{RING_BOTTOM - 19}" IsHitTestVisible="False" ZPanel.ZIndex="7"> '
           f'<!-- {MARK}: N orbit follows the ring (make_radar RING_LEFT/RING_BOTTOM) -->')
    t, n = OLD.subn(new, t)
    if n != 1:
        raise SystemExit(f'N orbit box found {n} times')
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: N orbit at {RING_LEFT - 7},{RING_BOTTOM - 19}')


if __name__ == '__main__':
    main()
