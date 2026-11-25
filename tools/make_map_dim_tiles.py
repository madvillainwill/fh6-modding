"""Builds VCCC-MapDim: the world map / pause map / minimap picture darker, so snow and sand stop drowning the icons.

The game ignores a ColourPrimary tint on the map's tile layers (tried in build 619: no change), so this darkens the
art itself. Every tile of media/ui/textures/data_bound/Map_Brio_<Season>.zip (levels 0-3, 85 tiles, 1024^2 BC1 each,
140-byte 'burG' header) gets both colour endpoints of every BC1 block scaled by FACTOR, in the compressed data: the
four colours of a block are blends of its two endpoints, so the whole block darkens evenly and nothing gets
re-encoded. Block modes are kept (a 4-colour block stays one; an endpoint pair that would collapse is nudged apart).
Loose overrides per tile, the same layout the game already reads for VCCC-MapHD: mediapc/UI/Textures/Data_Bound/
Map_Brio_<Season>/<tile>.swatchbin. Roads, icons and routes are drawn on top, so they keep their brightness.

python -I tools/make_map_dim_tiles.py [--factor 0.6] [--season Winter ...]
Reads the game, never writes it. Payload ~175 MB, gitignored. Rerun after a game update that touches the map art.
"""
import argparse
import os
import sys
import zipfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import game_path  # noqa: E402

SEASONS = ['Autumn', 'Spring', 'Summer', 'Winter']
HEADER = 140
DST = os.path.join(ROOT, 'mods', 'VCCC-MapDim', 'mediapc', 'UI', 'Textures', 'Data_Bound')


def darken(payload, factor):
    b = np.frombuffer(payload, dtype='<u2').reshape(-1, 4).copy()   # per block: c0, c1, idx lo, idx hi
    c0, c1 = b[:, 0].astype(np.int32), b[:, 1].astype(np.int32)
    four = c0 > c1

    def scale(c):
        r, g, bl = (c >> 11) & 31, (c >> 5) & 63, c & 31
        r = np.rint(r * factor).astype(np.int32)
        g = np.rint(g * factor).astype(np.int32)
        bl = np.rint(bl * factor).astype(np.int32)
        return (r << 11) | (g << 5) | bl

    n0, n1 = scale(c0), scale(c1)
    # keep each block's mode: 4-colour needs c0 > c1, the 3-colour/punch-through mode needs c0 <= c1
    clash = four & (n0 <= n1)
    up = clash & (n0 < 0xFFFF)
    n0 = np.where(up, n1 + 1, n0)
    down = clash & ~up
    n1 = np.where(down, n0 - 1, n1)
    flip = ~four & (n0 > n1)
    n0 = np.where(flip, n1, n0)
    b[:, 0], b[:, 1] = n0.astype(np.uint16), n1.astype(np.uint16)
    return b.tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--factor', type=float, default=0.6)
    ap.add_argument('--season', nargs='*', default=SEASONS)
    ap.add_argument('--game', default=None)
    a = ap.parse_args()
    game = a.game or game_path.content()
    src_dir = os.path.join(game, 'media', 'ui', 'textures', 'data_bound')
    total = 0
    for season in a.season:
        out = os.path.join(DST, f'Map_Brio_{season}')
        os.makedirs(out, exist_ok=True)
        with zipfile.ZipFile(os.path.join(src_dir, f'Map_Brio_{season}.zip')) as z:
            for n in z.namelist():
                raw = z.read(n)
                if raw[:4] != b'burG' or (len(raw) - HEADER) % 8:
                    raise SystemExit(f'{season}/{n}: not a plain BC1 tile')
                with open(os.path.join(out, n), 'wb') as f:
                    f.write(raw[:HEADER] + darken(raw[HEADER:], a.factor))
                total += len(raw)
        print(f'{season}: {len(os.listdir(out))} tiles')
    print(f'done: {total / 1e6:.0f} MB, factor {a.factor}')


if __name__ == '__main__':
    main()
