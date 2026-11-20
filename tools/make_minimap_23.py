"""Minimap build 23 from build 22 (base + north-up): closer zoom, bigger icons, all white.

- Zoom ~30% closer: camera distance 262.5-328 -> 184-230, zoom-out limit 375 -> 262.
  The art fade-in (build 17) is on the same scale, so it moves with it (295/322 -> 207/225).
- Your arrow 13.2 -> 18; friends/convoy 9.9 -> 13.5 (still 75% of yours); everyone else
  6.875 -> 9.5. Black borders grow with them.
- Friends/convoy go from purple to white like everyone else, and so does the game's
  fallback colour (stock blue), so no player shows up purple, brown or blue.

python -I tools/make_minimap_23.py
"""
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b23')
JOBS = [('UI_22_estate.zip', 'UI_23_close.zip'), ('UI_22n_estate_northup.zip', 'UI_23n_close_northup.zip')]
EDITS = {
    'Controls/HUDAnnaControl.xaml': [
        ('<System:Double x:Key="A_Double_MiniMap_MinDistance">262.5</System:Double>', '<System:Double x:Key="A_Double_MiniMap_MinDistance">184</System:Double> <!-- VCCC 23: ~30% closer -->'),
        ('<System:Double x:Key="A_Double_MiniMap_MaxDistance">328</System:Double>', '<System:Double x:Key="A_Double_MiniMap_MaxDistance">230</System:Double> <!-- VCCC 23: ~30% closer -->'),
        ('<System:Double x:Key="A_Double_MiniMap_MaxiumProjectionSize">375</System:Double>', '<System:Double x:Key="A_Double_MiniMap_MaxiumProjectionSize">262</System:Double> <!-- VCCC 23: ~30% closer -->'),
    ],
    'MapProfiles/MapProfileBrioHud.xml': [
        ('min_distance="295" min_fade_distance="322"', 'min_distance="207" min_fade_distance="225"'),
    ],
    'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml': [
        ('<TransformScale order="100" value="13.2" />', '<TransformScale order="100" value="18" /> <!-- VCCC 23: bigger (13: 13.2) -->'),
        ('<Value value="9.9">', '<Value value="13.5"> <!-- VCCC 23 -->'),
        ('<Value value="6.875">', '<Value value="9.5"> <!-- VCCC 23 -->'),
        ('<Value value="11.4">', '<Value value="15.5"> <!-- VCCC 23 -->'),
        ('<Value value="7.875">', '<Value value="10.75"> <!-- VCCC 23 -->'),
        ('<Resource Key="colour_player_remote_plain_friend" r="155" g="60" b="255" a="255" />', '<Resource Key="colour_player_remote_plain_friend" r="255" g="255" b="255" a="255" /> <!-- VCCC 23: white (10-22 purple) -->'),
        ('<Resource Key="colour_player_remote_plain_original" r="0" g="81" b="255" a="255" />', '<Resource Key="colour_player_remote_plain_original" r="255" g="255" b="255" a="255" /> <!-- VCCC 23: white (stock blue) -->'),
    ],
}


def apply(t, edits):
    for old, new in edits:
        if t.count(old) != 1:
            raise SystemExit(f'expected once, found {t.count(old)}: {old[:80]}')
        t = t.replace(old, new)
    return t


def main():
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, edits in EDITS.items():
            raw = zipfile.ZipFile(zf).read(entry)
            bom = raw.startswith(b'\xef\xbb\xbf')
            s = raw.decode('utf-8-sig')
            nl = '\r\n' if '\r\n' in s else '\n'
            data = (b'\xef\xbb\xbf' if bom else b'') + apply(s.replace('\r\n', '\n'), edits).replace('\n', nl).encode('utf-8')
            xml.dom.minidom.parseString(data)
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(data)
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
