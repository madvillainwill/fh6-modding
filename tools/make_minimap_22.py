"""Minimap build 22 from build 21 (base + north-up): other players show in estates.

The corner map draws other players only for a fixed list of game states (free roam,
copter, rivals, race, eliminator, building, plus race-encounter / hide-and-seek rules).
An estate is none of those, so everyone vanished there while the pause map still showed
them. Build 22 adds one more branch: any other state that isn't a special mode (hide &
seek, race encounter, the playground-games modes, which keep their own rules).

python -I tools/make_minimap_22.py
"""
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b22')
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
JOBS = [('UI_21_slim.zip', 'UI_22_estate.zip'), ('UI_21n_slim_northup.zip', 'UI_22n_estate_northup.zip')]
ANCHOR = '                <Filter tag="game_state" value="multiplayer_building" />\n'
SPECIAL = ['hide_seek', 'race_encounter', 'flag_rush', 'infected', 'king', 'team_flag_rush', 'team_infected', 'team_king', 'team_race']


def build(t):
    s = t.index('<Group name="vehicle_player_remote_plain">')
    e = t.index('</Group>', s)
    seg = t[s:e]
    if seg.count(ANCHOR) != 1:
        raise SystemExit('remote_plain filter layout changed')
    branch = ('                <!-- VCCC 22: any other state (estates...) that isn\'t a special mode -->\n'
              '                <AndFilter>\n' +
              ''.join(f'                    <NotFilter tag="game_state" value="{g}" />\n' for g in SPECIAL) +
              '                </AndFilter>\n')
    seg = seg.replace(ANCHOR, ANCHOR + branch)
    return t[:s] + seg + t[e:]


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
