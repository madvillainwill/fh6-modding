"""Minimap build 19 from build 18 (all four variants): other cars fade out with distance.

The game stops drawing other cars on the minimap well before the (tall, tilted)
map's top edge, and they just pop off. Nothing in the map files sets that cut-off,
so instead the remote-player dots (and their black borders and link-skill rings)
get a VisibleRange that fades them out with distance from the minimap camera
(same distance scale as build 17's art switch; the camera sits ~262-328 back from
your car at 60 degrees, so a car ~100 m ahead is ~330 away, ~250 m ahead ~470).
Visible fully up to --fade-from, gone by --fade-to.

python -I tools/make_minimap_19.py [--fade-from 340] [--fade-to 440]
"""
import argparse
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b19')
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
JOBS = [('UI_18_border.zip', 'UI_19_fade.zip'),
        ('UI_18s_border_h512.zip', 'UI_19s_fade_h512.zip'),
        ('UI_18n_border_northup.zip', 'UI_19n_fade_northup.zip'),
        ('UI_18ns_border_northup_h512.zip', 'UI_19ns_fade_northup_h512.zip')]
VR = '<VisibleRange resource_key="vccc_remote_visible_range" />'


def build(t, a):
    anchor = '        <Resource Key="vccc_local_player_dot_colour" r="0" g="0" b="0" a="128" />\n'
    if t.count(anchor) != 1:
        raise SystemExit('resource anchor not found')
    t = t.replace(anchor, anchor +
                  f'        <!-- VCCC 19: other cars fade out with distance from the minimap camera (full to {a.fade_from}, gone by {a.fade_to}) -->\n'
                  f'        <Resource key="vccc_remote_visible_range" min_distance="0" min_fade_distance="0" max_distance="{a.fade_to}" max_fade_distance="{a.fade_from}" />\n')
    s = t.index('<Group name="vehicle_player_remote_plain">')
    e = t.index('<Symbolizer type="icon" sort_order="182">', s)
    seg = t[s:e]
    n = seg.count('            <TransformIconPosition order="10000"/>\n')
    if n != 3:
        raise SystemExit(f'expected 3 remote symbolizers, found {n}')
    seg = seg.replace('            <TransformIconPosition order="10000"/>\n',
                      '            <TransformIconPosition order="10000"/>\n            ' + VR + '\n')
    return t[:s] + seg + t[e:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fade-from', type=float, default=340)
    ap.add_argument('--fade-to', type=float, default=440)
    a = ap.parse_args()
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        raw = zipfile.ZipFile(os.path.join(B, src)).read(VEH)
        bom = raw.startswith(b'\xef\xbb\xbf')
        s = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in s else '\n'
        data = (b'\xef\xbb\xbf' if bom else b'') + build(s.replace('\r\n', '\n'), a).replace('\n', nl).encode('utf-8')
        xml.dom.minidom.parseString(data)
        p = os.path.join(W, dst + '__MapIncludeHudVehicles.xml')
        open(p, 'wb').write(data)
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), os.path.join(B, src),
                            os.path.join(B, dst), f'{VEH}={p}'], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
