"""v4.3 on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

Map icons on the minimap at 45% (events, dealers, activities...): the HUD profile's shared icon sizes in
MapIncludeSharedResources.xml (2x2 22, 4x4 40, 4x8/8x8 80, milestones 65) are scaled by SCALE. Player arrows also used
the 4x4 size, so MapIncludeHudVehicles now reads its own vccc_player_size_4x4 (= the old 40): players stay exactly as
they were. 1x1 (the edge arrows and other tiny marks) stays too. Values only, HUD profile only (pause map untouched).

python -I tools/make_navi_v43.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARED = 'MapProfiles/MapIncludes/MapIncludeSharedResources.xml'
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
MARK = 'navi v4.3'
SCALE = 0.45


def shared(t):
    if MARK in t:
        sys.exit('make_navi_v43: already applied')
    g = t.index('<ResourceGroup profile_type_restriction="hud">')
    e = t.index('</ResourceGroup>', g)
    blk = t[g:e]
    n = 0
    for key, old in (('all_sunrise_dynamic_size_2x2', 22), ('all_sunrise_dynamic_size_4x4', 40), ('all_sunrise_dynamic_size_4x8', 80),
                     ('all_sunrise_dynamic_size_8x8', 80), ('milestone_icon_size_default', 65)):
        a = f'<Resource key="{key}" value="{old}" />'
        if blk.count(a) != 1:
            raise SystemExit(f'{key}: {blk.count(a)}')
        blk = blk.replace(a, f'<Resource key="{key}" value="{old * SCALE:g}" /> <!-- {MARK}: map icons at {SCALE:.0%} (was {old}) -->')
        n += 1
    a = '<Resource key="all_sunrise_dynamic_size_4x4"'
    blk = blk.replace(a, f'<Resource key="vccc_player_size_4x4" value="40" /> <!-- {MARK}: players keep the old 4x4 size -->\n        ' + a, 1)
    return t[:g] + blk + t[e:], n


def vehicles(t):
    t, n = re.subn(r'resource_key="all_sunrise_dynamic_size_4x4"', 'resource_key="vccc_player_size_4x4"', t)
    if n < 4:
        raise SystemExit(f'player sizes: {n}')
    return t, n


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    tmp = tempfile.mkdtemp()
    reps = []
    for entry, fn in ((SHARED, shared), (VEH, vehicles)):
        raw = zf.read(entry)
        bom = raw.startswith(b'\xef\xbb\xbf')
        t = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in t else '\n'
        out, n = fn(t.replace('\r\n', '\n'))
        print(f'  {entry.split("/")[-1]}: {n} edits')
        p = os.path.join(tmp, entry.split('/')[-1])
        open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8'))
        reps.append(f'{entry}={p}')
    zf.close()
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o] + reps, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'navi v4.3 applied: minimap icons at {SCALE:.0%}, players unchanged')


if __name__ == '__main__':
    main()
