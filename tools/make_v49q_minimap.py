"""v4.9q on the staged VCCC-Minimap UI.zip (or a zip passed in): the map picture fades out when the game zooms the
minimap in closer than our free-roam view. Refuses to run twice.

The game zooms every minimap way in deep inside estates (the stock map too: its route turns into a short fat stub; it
just has no map picture to blow up). Our faint map picture then shows as blurry blobs. Its VisibleRange works in
minimap camera distance (ours is 170 in free roam), so the picture now starts fading below 140 and is gone below 110:
estates show roads, route and arrows on dark glass, free roam keeps the picture.

python -I tools/make_v49q_minimap.py [zip]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'MapProfiles/MapProfileBrioHud.xml'
MARK = 'v4.9q'
OLD = '<Resource key="vccc_tiles_visible_range" min_distance="0" min_fade_distance="0" max_distance="0" max_fade_distance="0" />'
NEW = (f'<Resource key="vccc_tiles_visible_range" min_distance="110" min_fade_distance="140" max_distance="0" max_fade_distance="0" /> '
       f'<!-- {MARK}: the picture fades out when the game zooms in closer than our free-roam view (estates) -->')


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49q_minimap: already applied')
    if t.count(OLD) != 1:
        raise SystemExit(f'tiles visible range found {t.count(OLD)} times')
    t = t.replace(OLD, NEW)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapProfileBrioHud.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: map picture fades out below camera distance 140, gone below 110')


if __name__ == '__main__':
    main()
