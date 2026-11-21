"""Opaque pixels in the map icon sheets that no in-range position name covers (stock map profiles).

python -I unnamed.py <cells.json>   -> prints per sheet the 32-px (atlas_1x1) cells holding >= 16 opaque
pixels outside every named cell, with their atlas_2x2 / atlas_4x4 parents.
"""
import json, os, sys, zipfile
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from thumbs import game_path  # noqa: E402  (thumbs puts tools/ on sys.path)
import numpy as np  # noqa: E402
import texdec  # noqa: E402

C = json.load(open(sys.argv[1]))
z = zipfile.ZipFile(game_path.media('UI', 'Textures', 'data_bound', 'Horizon_Map.zip'))
for sheet in ('ForteMapIconSheet', 'EliminatorMapIconSheet', 'HideSeekMapIconSheet', 'MiniMapVehicleSheet'):
    r = texdec.read_swatch(z.read('icons/MapIcons/%s.swatchbin' % sheet))
    img = r['rgba']; H, W = img.shape[:2]
    named = np.zeros((H, W), bool)
    for c in C['cells']:
        if c['sheet'] != sheet or not any(u['in_range'] for u in c['uses']):
            continue
        cw, ch = W // c['xs'], H // c['ys']
        named[c['y'] * ch:(c['y'] + 1) * ch, c['x'] * cw:(c['x'] + 1) * cw] = True
    op = img[..., 3] > 128
    left = op & ~named
    cs = 32
    hits = []
    for y in range(0, H, cs):
        for x in range(0, W, cs):
            n = int(left[y:y + cs, x:x + cs].sum())
            if n >= 16:
                hits.append((x // cs, y // cs, n, x // 64, y // 64, x // 128, y // 128,
                             [int(v) for v in img[y:y + cs, x:x + cs][left[y:y + cs, x:x + cs]][:, :3].mean(0)]))
    print(sheet, '%dx%d' % (W, H), 'opaque px', int(op.sum()), 'unnamed opaque px', int(left.sum()),
          'cells', len(hits))
    par = {}
    for h in hits:
        par.setdefault((h[5], h[6]), []).append(h)
    for (px, py), hs in sorted(par.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        print('  4x4 (%d,%d): 2x2 %s  px %d  mean rgb %s' % (px, py, sorted({(h[3], h[4]) for h in hs}),
              sum(h[2] for h in hs), [int(np.mean([h[7][i] for h in hs])) for i in range(3)]))
