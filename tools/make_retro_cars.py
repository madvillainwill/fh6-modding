"""The Retro look's two cars, from the line drawings I dropped in: a Supra seen from behind (going into the city) and an
RX-7 head-on (coming out). Each gets a see-through background, its factory colour painted in under the line work
(Supra Renaissance Red, RX-7 Competition Yellow), and the bits a drawing doesn't have: the Supra loses its badge
and the Japanese text, the RX-7 gets dark glass and its pop-up headlights flipped up and lit.
The drawings are someone else's art, so the PNGs stay local (scripts/retro_cars/ is gitignored); without them the
Retro window falls back to its own drawn cars.

    python -I tools/make_retro_cars.py --supra <supra rear drawing> --rx7 <rx-7 front drawing>
"""
import argparse
import os
import subprocess
import sys
from collections import deque

import numpy as np

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts', 'retro_cars')
SUPRA_RED = (176, 18, 30)
RX7_YELLOW = (246, 196, 18)
GLASS = (22, 26, 40)


def load(path):
    w, h = [int(v) for v in subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path],
                                           capture_output=True, text=True, check=True).stdout.strip().split(',')[:2]]
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float64)


def flood(light, seeds):
    h, w = light.shape
    seen = np.zeros((h, w), bool)
    q = deque(seeds)
    while q:
        y, x = q.popleft()
        if y < 0 or y >= h or x < 0 or x >= w or seen[y, x] or not light[y, x]:
            continue
        seen[y, x] = True
        q.extend(((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)))
    return seen


def border_seeds(h, w):
    return [(y, x) for y in range(h) for x in (0, w - 1)] + [(y, x) for x in range(w) for y in (0, h - 1)]


def paint(rgb, colour_map):
    """Multiply each pixel's brightness into its region's colour: white paper -> paint, black lines stay black."""
    lum = rgb.mean(axis=2) / 255.0
    out = np.zeros_like(rgb)
    for c in range(3):
        out[..., c] = colour_map[..., c] * lum
    return out


def save(rgb, alpha, path, width):
    h, w = alpha.shape
    rgba = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), alpha.astype(np.uint8)])
    height = int(round(h * width / w))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (w, h), '-i', '-',
                    '-vf', 'scale=%d:%d:flags=lanczos' % (width, height), '-frames:v', '1', path], input=rgba.tobytes(), check=True)
    print('wrote', path, '%dx%d' % (width, height))


def supra(path):
    img = load(path)
    if img.shape[:2] != (1000, 750):
        raise SystemExit('unexpected Supra drawing size %dx%d (the boxes are for 750x1000)' % (img.shape[1], img.shape[0]))
    img = img[178:686, :, :].copy()                   # the car only (the Japanese text sits below 690)
    oy = 178
    img[351 - oy:380 - oy, 355:401, :] = 255          # the badge goes: plain boot lid there
    h, w, _ = img.shape
    lum = img.mean(axis=2)
    bg = flood(lum > 200, border_seeds(h, w))
    red = (img[..., 0] > 140) & (img[..., 1] < 100) & (img[..., 2] < 100)   # the tail lights keep their own red
    cmap = np.zeros_like(img)
    cmap[...] = SUPRA_RED
    cmap[440 - oy:506 - oy, 262:494] = (232, 232, 236)   # the number plate
    cmap[535 - oy:626 - oy, 100:192] = (200, 204, 212)   # the exhaust tip
    out = paint(img, cmap)
    out[red] = img[red]
    alpha = np.where(bg, 0, 255)
    save(out, alpha, os.path.join(OUT, 'supra_rear.png'), 320)


def rx7(path):
    img = load(path)
    if img.shape[:2] != (554, 554):
        raise SystemExit('unexpected RX-7 drawing size %dx%d (the boxes are for 554x554)' % (img.shape[1], img.shape[0]))
    img = img[100:430, 30:530, :].copy()
    oy, ox = 100, 30
    h, w, _ = img.shape
    lum = img.mean(axis=2)
    bg = flood(lum > 200, border_seeds(h, w))
    # the windscreen: light areas inside the frame, reached from a few points between the seats
    glass = flood(lum > 180, [(y - oy, x - ox) for (x, y) in ((300, 160), (250, 200), (165, 190), (380, 195), (215, 155), (345, 150))])
    glass &= ~bg
    cmap = np.zeros_like(img)
    cmap[...] = RX7_YELLOW
    cmap[glass] = GLASS
    out = paint(img, cmap)
    out[glass] = np.maximum(out[glass], 18)
    # the pop-up headlights, flipped up: a yellow pod on each hood corner with a lit lens facing us
    cx = 280 - ox
    for (x0, x1) in ((92 - ox, 166 - ox), (2 * cx - (166 - ox), 2 * cx - (92 - ox))):
        top, bot = 206 - oy, 262 - oy
        out[top:bot, x0:x1] = (12, 12, 16)                                   # outline
        out[top + 4:bot - 2, x0 + 4:x1 - 4] = RX7_YELLOW                     # pod
        out[top + 4:top + 9, x0 + 4:x1 - 4] = (255, 222, 90)                 # light catching its top
        lx0, lx1, ly0, ly1 = x0 + 10, x1 - 10, top + 13, bot - 9
        out[ly0 - 2:ly1 + 2, lx0 - 2:lx1 + 2] = (40, 40, 46)                 # lens rim
        out[ly0:ly1, lx0:lx1] = (255, 248, 214)                              # the lamp, on
        out[ly0 + 2:ly0 + 5, lx0 + 3:lx1 - 3] = (255, 255, 255)              # a glint
        bg[top:bot, x0:x1] = False
    alpha = np.where(bg, 0, 255)
    save(out, alpha, os.path.join(OUT, 'rx7_front.png'), 290)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--supra', required=True)
    ap.add_argument('--rx7', required=True)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    supra(a.supra)
    rx7(a.rx7)
    return 0


if __name__ == '__main__':
    sys.exit(main())
