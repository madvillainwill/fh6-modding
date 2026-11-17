"""Top-down, cel-shaded car sprite for the minimap (GTA-style, monochrome: silver body, steel stripe).

It replaces the game's small "car pack" marketing icon (icons/MapIcons/SeeItDriveIt/CarPackCar, 128x128 and
256x256 hires, BC7) as loose files, the same way VCCC-CarArrow overrides an existing entry of Horizon_Map.zip.
Trade-off: if the game ever shows a car-pack advert icon on the pause map, it shows this car instead.
Used by VCCC-Minimap-CarSprite (tools/make_minimap_40.py), which draws it over your arrow at close zoom.

python -I tools/make_car_sprite.py [--mod mods/VCCC-Minimap-CarSprite] [--preview work/carsprite]
"""
import argparse
import os
import struct
import subprocess
import sys
import zipfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import bc7  # noqa: E402
from make_car_arrow import sd_round_rect, sd_trapezoid, finish, SS  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, 'gps'))
from make_gps_tiles import find_game  # noqa: E402

ENTRY = 'icons/MapIcons/SeeItDriveIt/CarPackCar.swatchbin'
TARGETS = [('media/UI/Textures/data_bound/Horizon_Map.zip', 'mediapc/UI/Textures/data_bound/Horizon_Map/' + ENTRY),
           ('media/UI/Textures/hires/data_bound/Horizon_Map.zip', 'mediapc/UI/Textures/hires/data_bound/Horizon_Map/' + ENTRY)]
STRIPE = (78, 84, 92)      # steel (was hot pink; no permanent pink on the HUD)
TAIL = (58, 62, 68)


def draw(size):
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    rgb = np.zeros((n, n, 3))
    a = np.zeros((n, n))

    def put(mask, colour, alpha=1.0):
        nonlocal rgb, a
        m = mask.astype(float) * alpha
        rgb = rgb * (1 - m[..., None]) + np.array(colour, float)[None, None] * m[..., None]
        a = a * (1 - m) + m

    ol = 0.034                                                     # chunky outline, reads small
    body = np.minimum(sd_trapezoid(x, y, 0.28, 0.14, 0.13, 0.17, 0.08),     # nose
                      sd_round_rect(x, y, 0.5, 0.60, 0.175, 0.28, 0.10))      # rear half
    for wy in (0.30, 0.73):                                          # tyres
        for wx in (0.315, 0.685):
            put(sd_round_rect(x, y, wx, wy, 0.05, 0.08, 0.03) < 0, (10, 10, 12))
    put(body < ol, (0, 0, 0))                                        # outline
    put(body < 0, (238, 240, 243))                                   # body, lit side
    put((body < 0) & (x > 0.5), (196, 200, 206))                     # cel shade: right half one step darker
    put(sd_round_rect(x, y, 0.5, 0.53, 0.115, 0.14, 0.05) < 0, (26, 28, 32))   # cabin glass, dark
    put(sd_round_rect(x, y, 0.5, 0.55, 0.085, 0.085, 0.03) < 0, (150, 155, 162))  # roof
    put((sd_round_rect(x, y, 0.5, 0.55, 0.085, 0.085, 0.03) < 0) & (x > 0.5), (120, 125, 132))
    stripe = (np.abs(x - 0.5) < 0.026) & (body < -0.01)
    put(stripe & ~(sd_round_rect(x, y, 0.5, 0.53, 0.115, 0.14, 0.05) < 0), STRIPE)   # racing stripe
    for hx in (0.40, 0.60):                                          # headlights, tail lights
        put(sd_round_rect(x, y, hx, 0.165, 0.035, 0.016, 0.012) < 0, (255, 255, 255))
        put(sd_round_rect(x, y, hx, 0.865, 0.04, 0.014, 0.01) < 0, TAIL)
    return finish(rgb, a, size)


def encode(img, header):
    h, w = img.shape[:2]
    out = bytearray(header)
    worst = 0
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            blk = img[by:by + 4, bx:bx + 4]
            enc = bc7.encode_best(blk)
            worst = max(worst, int(np.abs(bc7.decode_block(enc).astype(int) - blk).max()))
            out += enc
    return bytes(out), worst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mod', default=os.path.join(ROOT, 'mods', 'VCCC-Minimap-CarSprite'))
    ap.add_argument('--preview', default=os.path.join(ROOT, 'work', 'carsprite'))
    a = ap.parse_args()
    game = find_game(None)
    os.makedirs(a.preview, exist_ok=True)
    for zrel, rel in TARGETS:
        stock = zipfile.ZipFile(os.path.join(game, *zrel.split('/'))).read(ENTRY)
        w, h = struct.unpack_from('<II', stock, 0x4C)
        if struct.unpack_from('<I', stock, 0x74)[0] != 9 or len(stock) != 140 + w * h:
            raise SystemExit(f'{zrel}: unexpected format (want BC7, 1 mip)')
        img = draw(w)
        data, worst = encode(img, stock[:140])
        p = os.path.join(a.mod, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(data)
        raw = os.path.join(a.preview, f'car_{w}.rgba')
        img.tofile(raw)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{w}x{h}', '-i', raw,
                        os.path.join(a.preview, f'car_{w}.png')], check=True)
        os.remove(raw)
        print(f'{rel}: {w}x{h}, worst block error {worst}')


if __name__ == '__main__':
    main()
