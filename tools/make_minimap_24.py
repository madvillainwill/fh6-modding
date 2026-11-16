"""Minimap build 24 from build 23 (base + north-up): players in other shards show too.

The pause map draws other players of type "vehicle_out_of_shard" (in free roam), the
corner map only plain "vehicle". In an estate the others are probably in another shard,
so they were on the pause map but never on the corner map. Build 24 adds a group that
draws vehicle_out_of_shard / vehicle_out_of_universe / vehicle_player_remote as the same
white dot with a black border as everyone else.

python -I tools/make_minimap_24.py
"""
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b24')
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
JOBS = [('UI_23_close.zip', 'UI_24_shard.zip'), ('UI_23n_close_northup.zip', 'UI_24n_shard_northup.zip')]


def build(t):
    s = t.index('<Group name="vehicle_player_remote_plain">')
    e = t.index('</Group>', s) + len('</Group>')
    grp = t[s:e]
    # keep the two symbolizers that draw the border and the dot, drop link rings and filters
    syms = []
    pos = 0
    while True:
        a = grp.find('<Symbolizer', pos)
        if a < 0:
            break
        b = grp.index('</Symbolizer>', a) + len('</Symbolizer>')
        syms.append(grp[a:b])
        pos = b
    keep = [x for x in syms if 'vccc_remote_border_colour' in x or 'colour_player_remote_plain"' in x]
    if len(keep) != 2:
        raise SystemExit(f'expected border + dot symbolizers, found {len(keep)}')
    new = ('\n    <!-- VCCC 24: players in another shard / universe (estates...), drawn like everyone else -->\n'
           '    <Group name="vccc_vehicle_player_other_shard">\n        ' + '\n        '.join(keep) + '\n'
           '        <AndFilter>\n'
           '            <Filter tag="car_controller_state" value="human" />\n'
           '            <OrFilter>\n'
           '                <Filter tag="type" value="vehicle_out_of_shard" />\n'
           '                <Filter tag="type" value="vehicle_out_of_universe" />\n'
           '                <Filter tag="type" value="vehicle_player_remote" />\n'
           '            </OrFilter>\n'
           '        </AndFilter>\n'
           '    </Group>')
    return t[:e] + new + t[e:]


def main():
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        raw = zipfile.ZipFile(zf).read(VEH)
        bom = raw.startswith(b'\xef\xbb\xbf')
        s = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in s else '\n'
        data = (b'\xef\xbb\xbf' if bom else b'') + build(s.replace('\r\n', '\n')).replace('\n', nl).encode('utf-8')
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
