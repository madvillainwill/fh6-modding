"""The Retro look's two cars, from the line drawings I dropped in: a Supra seen from behind (going into the city) and an
RX-7 head-on (coming out). Each gets a see-through background, its factory colour painted in under the line work
(Supra Renaissance Red, RX-7 Competition Yellow), and the bits a drawing doesn't have: the Supra loses its badge
and the Japanese text and gets a chrome exhaust tip, the RX-7 gets dark glass, a chrome intercooler and its pop-up
headlights flipped up and lit.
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
TRAFFIC_SUPRA = [(36, 46, 118), (232, 232, 238), (18, 150, 140), (92, 34, 128)]   # midnight blue, white, teal, purple
TRAFFIC_RX7 = [(28, 28, 34), (196, 26, 40), (38, 88, 200), (178, 182, 192)]      # black, red, blue, silver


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


def chrome(y, top, bottom):
    """A chrome ramp for the rows y (bright sky on top, a dark band, a cool glint low down), as colours."""
    f = np.clip((y - top) / float(bottom - top), 0, 1)[:, None]
    hi, mid, lo = np.array([244, 246, 252.0]), np.array([150, 158, 174.0]), np.array([206, 216, 232.0])
    return np.where(f < 0.55, hi + (mid - hi) * (f / 0.55), mid + (lo - mid) * ((f - 0.55) / 0.45))


def supra(path, colour=SUPRA_RED, name='supra_rear.png'):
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
    cmap[...] = colour
    cmap[440 - oy:506 - oy, 262:494] = (232, 232, 236)   # the number plate
    yy, xx = np.mgrid[0:h, 0:w]
    # chrome on the exhaust tip only (the round tip and its slash-cut lip), the bumper around it stays body colour
    tip = (((xx - 142) / 27.0) ** 2 + ((yy - (595 - oy)) / 27.0) ** 2 <= 1) | (((xx - 179) / 21.0) ** 2 + ((yy - (600 - oy)) / 22.0) ** 2 <= 1)
    cmap[tip] = chrome(yy[tip], 568 - oy, 622 - oy)
    # the tyres stay rubber, not body colour: both bottom corners
    tyres = ((xx < 70) & (yy > 390)) | ((xx < 28) & (yy > 290)) | ((xx > w - 70) & (yy > 390)) | ((xx > w - 28) & (yy > 290))
    cmap[tyres] = (34, 34, 38)
    cmap[yy > 462] = (34, 34, 38)   # and everything under the bumper (inner tyres, the gap to the road)
    out = paint(img, cmap)
    out[red] = np.clip(img[red] * 1.08 + np.array([28, 6, 6]), 0, 255)   # the tail lights keep their red, a touch hotter
    alpha = np.where(bg, 0, 255)
    save(out, alpha, os.path.join(OUT, name), 320)


def rx7(path, colour=RX7_YELLOW, name='rx7_front.png'):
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
    cmap[...] = colour
    cmap[glass] = GLASS
    yy, xx = np.mgrid[0:h, 0:w]
    cmap[(xx >= 135) & (xx <= 200) & (yy >= 72) & (yy <= 100) & ~glass] = (40, 42, 54)   # the steering wheel is inside the car, not paint
    cmap[(xx >= 221) & (xx <= 279) & (yy >= 38) & (yy <= 62) & ~glass] = (40, 42, 54)    # so is the rear-view mirror
    # the front-mount intercooler in the bumper opening: chrome core and end tanks (the fins' black lines stay black)
    fmic = (xx >= 186 - ox) & (xx <= 379 - ox) & (yy >= 332 - oy) & (yy <= 381 - oy)
    cmap[fmic] = chrome(yy[fmic], 332 - oy, 381 - oy)
    out = paint(img, cmap)
    out[glass] = np.maximum(out[glass], 18)
    # someone behind the wheel (right-hand drive: the seat on our left), only just showing through the tint
    head = 1 - np.clip(np.hypot((xx - (172 - ox + 30)) / 13.0, (yy - (162 - oy)) / 16.0) - 0.75, 0, 0.25) / 0.25
    body = 1 - np.clip(np.hypot((xx - (172 - ox + 30)) / 36.0, (yy - (202 - oy)) / 24.0) - 0.75, 0, 0.25) / 0.25
    inside = (glass | (lum < 70)) & (yy > 140 - oy) & (yy < 200 - oy) & (xx > 140 - ox) & (xx < 420 - ox)
    fig = np.maximum(head, body) * inside * 0.62
    for c in range(3):
        out[..., c] = out[..., c] * (1 - fig) + (64, 68, 94)[c] * fig
    # the pop-up headlights, flipped up: a yellow pod on each hood corner with a lit lens facing us
    cx = 280 - ox
    for (x0, x1) in ((92 - ox, 166 - ox), (2 * cx - (166 - ox), 2 * cx - (92 - ox))):
        top, bot = 206 - oy, 262 - oy
        out[top:bot, x0:x1] = (12, 12, 16)                                   # outline
        out[top + 4:bot - 2, x0 + 4:x1 - 4] = colour                         # pod
        out[top + 4:top + 9, x0 + 4:x1 - 4] = (255, 222, 90)                 # light catching its top
        lx0, lx1, ly0, ly1 = x0 + 10, x1 - 10, top + 13, bot - 9
        out[ly0 - 2:ly1 + 2, lx0 - 2:lx1 + 2] = (40, 40, 46)                 # lens rim
        out[ly0:ly1, lx0:lx1] = (255, 248, 214)                              # the lamp, on
        out[ly0 + 2:ly0 + 5, lx0 + 3:lx1 - 3] = (255, 255, 255)              # a glint
        bg[top:bot, x0:x1] = False
    alpha = np.where(bg, 0, 255)
    save(out, alpha, os.path.join(OUT, name), 290)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--supra', required=True)
    ap.add_argument('--rx7', required=True)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    supra(a.supra)
    rx7(a.rx7)
    # the Retro window's "Black and white" version: a gunmetal-black Supra and a white RX-7
    supra(a.supra, (66, 68, 80), 'supra_rear_black.png')
    rx7(a.rx7, (236, 236, 242), 'rx7_front_white.png')
    # traffic on the bridge: the same two cars in other paints (Supras going our way, RX-7s coming at us)
    for k, col in enumerate(TRAFFIC_SUPRA):
        supra(a.supra, col, 'supra_rear_t%d.png' % k)
    for k, col in enumerate(TRAFFIC_RX7):
        rx7(a.rx7, col, 'rx7_front_t%d.png' % k)
    return 0


if __name__ == '__main__':
    sys.exit(main())
