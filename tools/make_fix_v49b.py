"""Small follow-up to make_v49b_minimap.py on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

MapIncludeHudVehicles.xml: the "everyone else" layers (vccc_other_fill = the black arrow, vccc_other_rim = the black
dot under it) skipped friends and convoy, but not convoy race opponents. Those already get the violet arrow from
vccc_friend_fill, and since v4.9b turned the dot on, a non-friend convoy racer would have shown a black ring around
the violet arrow. Both now go see-through for convoy_race_opponent too. Only the two resources' Value filters change;
groups, group filters and visibility stay as they are. Keeps the per-PC bakes (angle, roads, arrows).

python -I tools/make_fix_v49b.py [zip]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
MARK = 'fix v4.9b'

OLD = '''            <Value resource_key="vccc_col_none">
                <OrFilter>
                    <Filter tag="friend_state" value="friends" />
                    <Filter tag="car_state" value="convoy" />
                </OrFilter>
            </Value>'''
NEW = '''            <Value resource_key="vccc_col_none"> <!-- fix v4.9b: convoy racers too, they've got the violet arrow -->
                <OrFilter>
                    <Filter tag="friend_state" value="friends" />
                    <Filter tag="car_state" value="convoy" />
                    <Filter tag="car_state" value="convoy_race_opponent" />
                </OrFilter>
            </Value>'''


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    names = {n.lower(): n for n in zf.namelist()}
    name = names[ENTRY.lower()]
    raw = zf.read(name)
    zf.close()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        sys.exit('make_fix_v49b: already applied')
    if 'vccc_col_smoke' not in t:
        sys.exit('make_fix_v49b: run make_v49b_minimap.py first')

    for key in ('vccc_other_fill', 'vccc_other_rim'):
        s = t.index(f'<Resource key="{key}">')
        e = t.index('</Resource>', s)
        if t[s:e].count(OLD) != 1:
            raise SystemExit(f'{key}: found {t[s:e].count(OLD)} friend/convoy values, want 1')
        t = t[:s] + t[s:e].replace(OLD, NEW) + t[e:]
    if t.count(NEW) != 2:
        raise SystemExit(f'want 2 edits, made {t.count(NEW)}')

    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapIncludeHudVehicles.xml')
    open(p, 'wb').write(data)
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{name}={p}'],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print('fix v4.9b applied: convoy racers skip the black arrow and dot layers')


if __name__ == '__main__':
    main()
