"""Spinning bunny on the GPS boot screen, like the game's own loading spinner.

The minimap's NorthIndicator texture (HUD/ANNA/NorthIndicator, 32x32 and 64x64 hires, BC7) is only used by the stock
north marker, and our minimap draws its own N, so nothing else ever shows it. This redraws it as a bunny head (an
original one: round head, two tall ears, little notch eyes) and writes it loose for every 43-based minimap version.
make_minimap_43.py puts it on the boot screen and spins it.

python -I tools/make_boot_logo.py
"""
import os
import sys
import zipfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bc7  # noqa: E402
from make_car_arrow import sd_round_rect, finish, SS  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = game_path.media('UI', 'Textures')
ENTRY = 'HUD/ANNA/NorthIndicator.swatchbin'
SHEETS = [(os.path.join(TEX, 'Anthem.zip'), os.path.join('Anthem', 'HUD', 'ANNA', 'NorthIndicator.swatchbin')),
          (os.path.join(TEX, 'HiRes', 'Anthem.zip'), os.path.join('HiRes', 'Anthem', 'HUD', 'ANNA', 'NorthIndicator.swatchbin'))]
MODS = ['VCCC-Minimap', 'VCCC-Minimap-NorthUp', 'VCCC-Minimap-Silver', 'VCCC-Minimap-CarSprite', 'VCCC-Minimap-Hidden']


def sd_ellipse(x, y, cx, cy, rx, ry, rot=0.0):
    c, s = np.cos(rot), np.sin(rot)
    u = ((x - cx) * c + (y - cy) * s) / rx
    v = (-(x - cx) * s + (y - cy) * c) / ry
    return (np.hypot(u, v) - 1) * min(rx, ry)


def draw_bunny(size):
    """White bunny head with a hairline black edge; eyes cut out."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    head = sd_ellipse(x, y, 0.5, 0.66, 0.27, 0.24)
    ear_l = sd_ellipse(x, y, 0.36, 0.30, 0.085, 0.25, -0.22)
    ear_r = sd_ellipse(x, y, 0.62, 0.28, 0.085, 0.25, 0.32)
    body = np.minimum(head, np.minimum(ear_l, ear_r))
    eyes = np.minimum(sd_ellipse(x, y, 0.41, 0.63, 0.035, 0.05), sd_ellipse(x, y, 0.59, 0.63, 0.035, 0.05))
    shape = np.maximum(body, -eyes)                  # head and ears, minus the eyes
    rgb = np.zeros((n, n, 3))
    a = (shape < 0.022).astype(float)                # thin black edge around it
    rgb[shape < 0] = 255
    return finish(rgb, a, size)


def encode(stock, img):
    w = int.from_bytes(stock[76:80], 'little')
    h = int.from_bytes(stock[80:84], 'little')
    if stock[:4] != b'burG' or stock[0x5B] != 6 or len(stock) != 140 + w * h or img.shape[:2] != (h, w):
        raise SystemExit('unexpected NorthIndicator layout')
    out = bytearray(stock)
    o = 140
    for by in range(h // 4):
        for bx in range(w // 4):
            out[o:o + 16] = bc7.encode_best(img[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4])
            o += 16
    return bytes(out)


def main():
    for zpath, rel in SHEETS:
        stock = zipfile.ZipFile(zpath).read(ENTRY)
        size = int.from_bytes(stock[76:80], 'little')
        data = encode(stock, draw_bunny(size))
        for mod in MODS:
            dst = os.path.join(ROOT, 'mods', mod, 'mediapc', 'UI', 'Textures', rel)
            if not os.path.isdir(os.path.join(ROOT, 'mods', mod)):
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(data)
        print(f'{rel}: {size}x{size} bunny')


if __name__ == '__main__':
    main()
