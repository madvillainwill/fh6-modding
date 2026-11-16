"""Minimap build 25 from build 24 (base + north-up): your own car icon in white.

Since build 08 the local-player icon was tinted 50% black, so on dark ground (or with the
art on) it read as a smudge. White fill like everyone else; the car icon's black outline
stays black (the icon sheet keeps black as black).

python -I tools/make_minimap_25.py
"""
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b25')
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
JOBS = [('UI_24_shard.zip', 'UI_25_white.zip'), ('UI_24n_shard_northup.zip', 'UI_25n_white_northup.zip')]
OLD = '<Resource Key="vccc_local_player_dot_colour" r="0" g="0" b="0" a="128" />'
NEW = '<Resource Key="vccc_local_player_dot_colour" r="255" g="255" b="255" a="255" /> <!-- VCCC 25: white (08-24 black 50%) -->'


def main():
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        raw = zipfile.ZipFile(zf).read(VEH)
        bom = raw.startswith(b'\xef\xbb\xbf')
        s = raw.decode('utf-8-sig')
        if s.count(OLD) != 1:
            raise SystemExit('local icon colour not found')
        data = (b'\xef\xbb\xbf' if bom else b'') + s.replace(OLD, NEW).encode('utf-8')
        xml.dom.minidom.parseString(data)
        p = os.path.join(W, dst + '__MapIncludeHudVehicles.xml')
        open(p, 'wb').write(data)
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst), f'{VEH}={p}'],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
