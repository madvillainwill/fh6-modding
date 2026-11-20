"""Minimap build 26 from build 25 (base + north-up): no speed zoom, one fixed close view.

The speed zoom pulled the map out with speed and sometimes liked it out there so much it
stayed, and with the map zoomed out other players dropped off it. So it goes: the speed
band moves to 999-1000 m/s (never reached) and the far distance equals the near
one, so the map holds the close standing-still view at any speed. The map art waited for
the zoom-out (build 17's VisibleRange); with no zoom-out it's simply always on.

python -I tools/make_minimap_26.py
"""
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b26')
JOBS = [('UI_25_white.zip', 'UI_26_fixedzoom.zip'), ('UI_25n_white_northup.zip', 'UI_26n_fixedzoom_northup.zip')]
EDITS = {
    'Controls/HUDAnnaControl.xaml': [
        ('<System:Double x:Key="A_Double_MiniMap_MinSpeed">24.6</System:Double>', '<System:Double x:Key="A_Double_MiniMap_MinSpeed">999</System:Double> <!-- VCCC 26: speed zoom off (never reached) -->'),
        ('<System:Double x:Key="A_Double_MiniMap_MaxSpeed">26.8</System:Double>', '<System:Double x:Key="A_Double_MiniMap_MaxSpeed">1000</System:Double> <!-- VCCC 26: speed zoom off -->'),
        ('<System:Double x:Key="A_Double_MiniMap_MaxDistance">230</System:Double>', '<System:Double x:Key="A_Double_MiniMap_MaxDistance">184</System:Double> <!-- VCCC 26: same as near, no zoom-out -->'),
    ],
    'MapProfiles/MapProfileBrioHud.xml': [
        ('min_distance="207" min_fade_distance="225"', 'min_distance="0" min_fade_distance="0"'),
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
