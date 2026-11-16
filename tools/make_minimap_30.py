"""Minimap build 30: build 29 rebuilt at a new size, see-through, with the north marker kept inside the map.

- Map 442x1200 (29: 340x720): 30% wider, and as tall as the left column allows at a ~66% HUD
  (7 margin + 1200 map + 220 LINK row / menu = 1427 of the 1636-unit screen, leaving the top-left race info clear).
- The map itself is 30% see-through (Opacity 0.7); frame, flash, neon chase and GPS tag stay solid.
- The "N" marker ran round the stock map's ellipse (263 x 83 units) and ended up outside the tall map;
  it now runs just inside our edges.
- Everything else as build 29 (the neon chase is recomputed for the new size). The location banner and
  player list move to the column right of the map (tools/make_hud_layout.py defaults).

python -I tools/make_minimap_30.py [--width 442 --height 1200 --opacity 0.7]
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_29 as m29  # noqa: E402

B = m29.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b30')
JOBS = [('UI_27_sleek.zip', 'UI_30_wide.zip'), ('UI_27n_sleek_northup.zip', 'UI_30n_wide_northup.zip')]


def edits30(t, a):
    reps = [
        (f'<System:Double x:Key="A_Double_Map_Height">{a.height}</System:Double> <!-- VCCC 29: 50% taller (28: 480) -->',
         f'<System:Double x:Key="A_Double_Map_Height">{a.height}</System:Double> <!-- VCCC 30: as tall as the left column allows at ~66% HUD (29: 720) -->'),
        (f'<System:Double x:Key="A_Double_Map_Width">{a.width}</System:Double> <!-- VCCC 28: narrower (21: 470); stock 300 -->',
         f'<System:Double x:Key="A_Double_Map_Width">{a.width}</System:Double> <!-- VCCC 30: 30% wider (28/29: 340); stock 300 -->'),
        ('                    <Grid>\n                        <DockPanel VerticalAlignment="Top" Height="{StaticResource A_Double_Map_Height}">\n',
         f'                    <Grid Opacity="{a.opacity:g}"> <!-- VCCC 30: the map is a little see-through -->\n'
         '                        <DockPanel VerticalAlignment="Top" Height="{StaticResource A_Double_Map_Height}">\n'),
        ('<local:AnglePositionConverter x:Key="A_AnglePositionConverter_NorthX" Cosine="False" ResultScale="-263" />',
         f'<local:AnglePositionConverter x:Key="A_AnglePositionConverter_NorthX" Cosine="False" ResultScale="-{a.width / 2 - 18:g}" /> <!-- VCCC 30: inside our map (stock 263) -->'),
        ('<local:AnglePositionConverter x:Key="A_AnglePositionConverter_NorthY" Cosine="True" ResultScale="-83" />',
         f'<local:AnglePositionConverter x:Key="A_AnglePositionConverter_NorthY" Cosine="True" ResultScale="-{a.height / 2 - 18:g}" /> <!-- VCCC 30: inside our map (stock 83) -->'),
    ]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'30 edit: expected once, found {t.count(old)}: {old[:90]!r}')
        t = t.replace(old, new)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--width', type=int, default=442)
    ap.add_argument('--height', type=int, default=1200)
    ap.add_argument('--opacity', type=float, default=0.7)
    ap.add_argument('--you', type=float, default=13)
    a = ap.parse_args()
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in ((m29.ENTRY, lambda s: edits30(m29.anna(s, a), a)), (m29.VEH, lambda s: m29.vehicles(s, a.you))):
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(m29.rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
