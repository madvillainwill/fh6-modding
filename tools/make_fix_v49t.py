"""Repair for v4.9t on the staged VCCC-Minimap UI.zip (or a zip passed in): v4.9t dropped the local-arrow group's
filter, so every car on the minimap got your amber arrow. This puts the filter back exactly as it was. Refuses to run
when the filter is already there.

python -I tools/make_fix_v49t.py [zip]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
FILTER = '''        <AndFilter>
            <Filter tag="type" value="vehicle_local_player" />
            <NotFilter tag="game_state" value="flag_rush" />
            <NotFilter tag="game_state" value="infected" />
            <NotFilter tag="game_state" value="king" />
            <NotFilter tag="game_state" value="team_flag_rush" />
            <NotFilter tag="game_state" value="team_infected" />
            <NotFilter tag="game_state" value="team_king" />
            <NotFilter tag="game_state" value="team_race" />
        </AndFilter>
'''


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    a = t.index('    <Group name="vehicle_player_local_plain">')
    b = t.index('</Group>', a)
    if '<AndFilter>' in t[a:b] or '<Filter ' in t[a:b]:
        sys.exit('make_fix_v49t: the local arrow group already has its filter')
    if 'vccc_you_far_8' not in t[a:b]:
        raise SystemExit('not the v4.9t layout')
    end = t.rindex('</Symbolizer>\n', a, b) + len('</Symbolizer>\n')
    if t[end:b].strip():
        raise SystemExit('unexpected content after the last symbolizer')
    t = t[:end] + FILTER + '    </Group>' + t[b + len('</Group>'):]
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapIncludeHudVehicles.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print('fix v4.9t: local arrow filter restored (only your car gets the amber arrow)')


if __name__ == '__main__':
    main()
