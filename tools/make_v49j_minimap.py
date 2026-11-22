"""v4.9j on the staged VCCC-Minimap UI.zip (or a zip passed in): the orbiting N follows the compass ring, which moved
1 left and 2 down so its padding matches the telemetry's E-BRAKE row (tools/make_radar.py RING_LEFT 27 / RING_BOTTOM
55; the N box sits 7 in from the ring and 19 under its bottom). Refuses to run twice.

python -I tools/make_v49j_minimap.py [zip]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_radar import RING_LEFT, RING_BOTTOM  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9j'
OLD = 'Margin="21,0,0,38" IsHitTestVisible="False" ZPanel.ZIndex="7"> <!-- v4.9e: up with the ring, FPS lives under it -->'


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    new = (f'Margin="{RING_LEFT - 7},0,0,{RING_BOTTOM - 19}" IsHitTestVisible="False" ZPanel.ZIndex="7"> '
           f'<!-- {MARK}: N orbit follows the ring (make_radar RING_LEFT/RING_BOTTOM) -->')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49j_minimap: already applied')
    if t.count(OLD) != 1:
        raise SystemExit(f'N orbit box found {t.count(OLD)} times')
    t = t.replace(OLD, new)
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
