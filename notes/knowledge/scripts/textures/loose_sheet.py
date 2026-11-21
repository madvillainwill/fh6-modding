"""Thumbnail sheet of loose .swatchbin files under a folder (our mods' texture overrides).

python -I loose_sheet.py <out dir> <name> <folder> [--size T] [--skip-hires]
"""
import argparse
import math
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import numpy as np  # noqa: E402
import imgio  # noqa: E402
import texdec  # noqa: E402
from thumbs import thumb  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('name'); ap.add_argument('folder')
ap.add_argument('--size', type=int, default=160); ap.add_argument('--cols', type=int, default=8)
ap.add_argument('--skip-hires', action='store_true')
a = ap.parse_args()
files = []
for d, ds, fs in os.walk(a.folder):
    for f in sorted(fs):
        rel = os.path.relpath(os.path.join(d, f), a.folder).replace(os.sep, '/')
        if f.lower().endswith('.swatchbin') and not (a.skip_hires and rel.lower().startswith('hires/')):
            files.append(rel)
files.sort(key=str.lower)
T, cols = a.size, a.cols
CW, CH = T + 16, T + 32
nr = math.ceil(len(files) / cols)
canvas = np.full((nr * CH, cols * CW, 3), 28, np.uint8)
labels, rows = [], []
for i, rel in enumerate(files):
    r, c = divmod(i, cols)
    x0, y0 = c * CW + 8, r * CH + 4
    d = texdec.read_swatch(open(os.path.join(a.folder, rel), 'rb').read(), max_dim=T)
    if d.get('rgba') is not None:
        t = thumb(d['rgba'], T)
        th, tw = t.shape[:2]
        canvas[y0 + (T - th) // 2:y0 + (T - th) // 2 + th, x0 + (T - tw) // 2:x0 + (T - tw) // 2 + tw] = imgio.composite(t)
    maxc = (CW - 4) // 6
    fn = texdec.FMT_NAME.get(d.get('fmt'), str(d.get('fmt')))
    labels.append((x0 - 6, y0 + T + 2, ('#%d %sx%s %s' % (i, d.get('w'), d.get('h'), fn.split(' ')[0]))[:maxc], 'cyan', 10))
    labels.append((x0 - 6, y0 + T + 15, rel.rsplit('/', 1)[-1].rsplit('.', 1)[0][:maxc], 'white', 10))
    rows.append('%d\t%s\t%s\t%s\t%s\t%s' % (i, rel, d.get('w'), d.get('h'), fn, d.get('note', '')))
imgio.write_png(canvas, os.path.join(a.out, a.name + '.png'), labels)
open(os.path.join(a.out, a.name + '_index.tsv'), 'w', encoding='utf-8').write(
    'idx\tfile\tw\th\tformat\tnote\n' + '\n'.join(rows) + '\n')
print(a.name, len(files))
