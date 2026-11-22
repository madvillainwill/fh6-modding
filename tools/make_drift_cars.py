"""Cuts the two R34 rows (blue and silver: front, side, rear) out of the reference sheet the user supplied and
saves them as see-through PNGs for the retro installer's drift scene. That sheet is someone else's pixel art,
so the PNGs stay local (scripts/retro_cars/ is gitignored) and the window falls back to our own drawn cars
without them.

    python -I tools/make_retro_cars.py --sheet <path to the sheet image>

The white page is removed by flood fill from each crop's edges, so white highlights inside a car survive.
"""
import argparse
import os
import subprocess
import sys
from collections import deque

import numpy as np

# where each view sits on the 498x460 sheet: (name, x0, y0, x1, y1), ground line excluded
BOXES = [
    ('blue_front', 76, 81, 153, 130), ('blue_side', 166, 80, 347, 130), ('blue_rear', 362, 81, 437, 130),
    ('silver_front', 68, 213, 149, 263), ('silver_side', 165, 212, 347, 263), ('silver_rear', 361, 213, 442, 263),
]


def read_rgb(path):
    probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path],
                           capture_output=True, text=True, check=True).stdout.strip().split(',')
    w, h = int(probe[0]), int(probe[1])
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3)


def cut(img, x0, y0, x1, y1):
    pad = 1
    c = img[y0 - pad:y1 + pad, x0 - pad:x1 + pad].astype(int)
    h, w, _ = c.shape
    light = c.min(axis=2) > 218
    clear = np.zeros((h, w), bool)
    q = deque((y, x) for y in range(h) for x in (0, w - 1)) + deque((y, x) for x in range(w) for y in (0, h - 1))
    while q:
        y, x = q.popleft()
        if y < 0 or y >= h or x < 0 or x >= w or clear[y, x] or not light[y, x]:
            continue
        clear[y, x] = True
        q.extend(((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)))
    # soften the jpeg halo: near-white pixels touching the cleared area go half see-through
    alpha = np.where(clear, 0, 255).astype(np.uint8)
    edge = (~clear) & (c.min(axis=2) > 190)
    near = np.zeros_like(clear)
    near[1:, :] |= clear[:-1, :]; near[:-1, :] |= clear[1:, :]; near[:, 1:] |= clear[:, :-1]; near[:, :-1] |= clear[:, 1:]
    alpha[edge & near] = 90
    return np.dstack([c.astype(np.uint8), alpha])


def write_png(rgba, path):
    h, w, _ = rgba.shape
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (w, h), '-i', '-',
                    '-frames:v', '1', path], input=rgba.tobytes(), check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--sheet', required=True)
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts', 'retro_cars'))
    args = ap.parse_args()
    img = read_rgb(args.sheet)
    if img.shape[:2] != (460, 498):
        print('unexpected sheet size %dx%d (the crop boxes are for the 498x460 sheet)' % (img.shape[1], img.shape[0]))
        return 1
    os.makedirs(args.out, exist_ok=True)
    for name, x0, y0, x1, y1 in BOXES:
        write_png(cut(img, x0, y0, x1, y1), os.path.join(args.out, name + '.png'))
        print('wrote', name + '.png', '%dx%d' % (x1 - x0 + 2, y1 - y0 + 2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
