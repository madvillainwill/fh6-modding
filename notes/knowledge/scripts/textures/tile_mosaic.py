"""Level-3 map tile mosaic: tile 3-x-y of Map_Brio_<Season>.zip placed at column x, row y, 128 px each, labelled.

python -I tile_mosaic.py <out dir> [Season]
"""
import os, sys, zipfile
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from thumbs import game_path, thumb  # noqa: E402
import numpy as np  # noqa: E402
import imgio, texdec  # noqa: E402

out = sys.argv[1]; season = sys.argv[2] if len(sys.argv) > 2 else 'Summer'
z = zipfile.ZipFile(game_path.media('UI', 'Textures', 'data_bound', 'Map_Brio_%s.zip' % season))
T, N = 128, 8
canvas = np.zeros((N * T, N * T, 3), np.uint8); labels = []
for x in range(N):
    for y in range(N):
        d = texdec.read_swatch(z.read('3-%d-%d.swatchbin' % (x, y)), max_dim=T)
        canvas[y * T:(y + 1) * T, x * T:(x + 1) * T] = imgio.composite(thumb(d['rgba'], T), checker=False)
        labels.append((x * T + 2, y * T + 2, '3-%d-%d' % (x, y), 'yellow', 11))
canvas[::T, :] = (255, 0, 0); canvas[:, ::T] = (255, 0, 0)
imgio.write_png(canvas, os.path.join(out, 'Map_tiles_%s_L3_mosaic.png' % season), labels)
print('ok')
