"""Minimap build 21 from build 20, all four variants: narrower and taller.

Only the two size resources change; the LINK row, the options panel, the frame and the
glow all follow A_Double_Map_Width / A_Double_Map_Height. Tall maps run fine (build 13
went to 614); the old 380 crash limit came from the masks VCCC replaced long ago.

python -I tools/make_minimap_21.py [--width 470] [--height 720]
"""
import argparse
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b21')
ENTRY = 'Controls/HUDAnnaControl.xaml'
JOBS = [('UI_20_pausefix.zip', 'UI_21_slim.zip'),
        ('UI_20s_pausefix_h512.zip', 'UI_21s_slim_h512.zip'),
        ('UI_20n_pausefix_northup.zip', 'UI_21n_slim_northup.zip'),
        ('UI_20ns_pausefix_northup_h512.zip', 'UI_21ns_slim_northup_h512.zip')]


def build(t, a):
    rw = '<System:Double x:Key="A_Double_Map_Width">551</System:Double> <!-- VCCC 13: -10% (612 -> 551); stock 300 -->'
    rh = '<System:Double x:Key="A_Double_Map_Height">614</System:Double> <!-- VCCC 13: +20% (512 -> 614); 512 ran fine -->'
    if t.count(rw) != 1 or t.count(rh) != 1:
        raise SystemExit('size resources not found (the s/h512 variants may differ)')
    t = t.replace(rw, f'<System:Double x:Key="A_Double_Map_Width">{a.width:g}</System:Double> <!-- VCCC 21: narrower (13: 551); stock 300 -->')
    return t.replace(rh, f'<System:Double x:Key="A_Double_Map_Height">{a.height:g}</System:Double> <!-- VCCC 21: taller (13: 614) -->')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--width', type=float, default=470)
    ap.add_argument('--height', type=float, default=720)
    a = ap.parse_args()
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        raw = zipfile.ZipFile(zf).read(ENTRY)
        bom = raw.startswith(b'\xef\xbb\xbf')
        s = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in s else '\n'
        try:
            body = build(s.replace('\r\n', '\n'), a)
        except SystemExit as e:
            print(f'{dst}: skipped ({e})')
            continue
        data = (b'\xef\xbb\xbf' if bom else b'') + body.replace('\n', nl).encode('utf-8')
        xml.dom.minidom.parseString(data)
        p = os.path.join(W, dst + '__HUDAnnaControl.xaml')
        open(p, 'wb').write(data)
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst), f'{ENTRY}={p}'],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
