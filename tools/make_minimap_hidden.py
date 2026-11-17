"""VCCC-Minimap-Hidden: the minimap block with the map itself invisible, for a vibecheckGPS overlay on top.

Built from the current minimap build (default builds/minimap/UI_30_wide.zip). The map, its frame / flash / neon
chase, the GPS tag and the region name get Opacity 0 but keep their space, so the LINK / CHAT row and menu stay
exactly where they are and the empty 442x860-unit hole is where a SimHub Dash Studio overlay showing
http://127.0.0.1:8787/?bare=1 goes. (The map's own open-bounce only animates scale, so Opacity 0 sticks.)

python -I tools/make_minimap_hidden.py [--src UI_30_wide.zip]
"""
import argparse
import os
import shutil
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'hidden')
ENTRY = 'Controls/HUDAnnaControl.xaml'
OUT = os.path.join(ROOT, 'mods', 'VCCC-Minimap-Hidden', 'mediapc', 'UI.zip')
# map (with its frame, flash and chase), region name and GPS tag: invisible, space kept
EDITS = [
    ('                <Grid x:Name="Minimap" Width="{StaticResource A_Double_Map_Width}"\n',
     '                <Grid x:Name="Minimap" Opacity="0" Width="{StaticResource A_Double_Map_Width}"\n'),
    ('                <local:FZTextBlock x:Name="RegionEnteredText"\n',
     '                <local:FZTextBlock x:Name="RegionEnteredText" Opacity="0"\n'),
    ('                <Grid x:Name="VCCC_Label"\n',
     '                <Grid x:Name="VCCC_Label" Opacity="0"\n'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='UI_32_vanilla_players.zip')
    a = ap.parse_args()
    os.makedirs(W, exist_ok=True)
    zf = os.path.join(B, a.src)
    raw = zipfile.ZipFile(zf).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    s = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in s else '\n'
    t = s.replace('\r\n', '\n')
    for old, new in EDITS:
        if t.count(old) != 1:
            raise SystemExit(f'expected once, found {t.count(old)}: {old.strip()[:70]!r}')
        t = t.replace(old, new)
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    p = os.path.join(W, 'HUDAnnaControl.xaml')
    open(p, 'wb').write(data)
    dst = os.path.join(B, a.src.replace('.zip', '_hidden.zip'))
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, dst, f'{ENTRY}={p}'],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'repack failed:\n{r.stdout}\n{r.stderr}')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shutil.copyfile(dst, OUT)
    print(f'{r.stdout.strip().splitlines()[-1]}\nstaged {OUT}')


if __name__ == '__main__':
    main()
