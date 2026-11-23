"""Drift radar: every car's rounded rectangle becomes a chevron.

The radar draws each car with one small picture, HUD/Radar_Rectangle_Cars (BC7, 16x26 in Anthem.zip, 32x52 in the hires
one). The game turns it to the car's heading, places it and tints it by car type (white = the tint, black stays black),
so swapping the picture is all it takes: no XAML. Same white fill + black edge as the stock box, nose at the top.

If it turns out the game treats the bottom of the picture as the car's front, rerun with --down.
Ships loose in mods/VCCC-Minimap (the radar lives in its UI.zip) and every other minimap version.

python -I tools/make_radar_chevrons.py [--down] [--preview out.png]
"""
import os
import struct
import subprocess
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import bc7  # noqa: E402
import game_path  # noqa: E402
from make_car_arrow import sd_polygon  # noqa: E402

ENTRY = 'HUD/Radar_Rectangle_Cars.swatchbin'
SIZES = [('Anthem.zip', os.path.join('Anthem', 'HUD'), 16, 26, 1.3),        # (zip, loose dir, w, h, black edge px)
         (os.path.join('hires', 'Anthem.zip'), os.path.join('HiRes', 'Anthem', 'HUD'), 32, 52, 2.5)]
MODS = ['VCCC-Minimap', 'VCCC-Minimap-NorthUp', 'VCCC-Minimap-Silver', 'VCCC-Minimap-CarSprite', 'VCCC-Minimap-Hidden',
        'VCCC-Minimap-Classic']
SS = 4
HDR = 140


def draw(w, h, edge, down=False):
    """White chevron with a black edge, nose up, filling the stock box (its aspect stays, the radar scales it)."""
    n_w, n_h = w * SS, h * SS
    y, x = np.mgrid[0:n_h, 0:n_w] + 0.5
    pts = [(0.50, 0.03), (0.97, 0.95), (0.50, 0.78), (0.03, 0.95)]          # tip, right arm, notch, left arm
    if down:
        pts = [(px, 1 - py) for px, py in pts]
    d = sd_polygon(x, y, [(px * n_w, py * n_h) for px, py in pts]) / SS   # distance in real pixels
    a = (d < 0).astype(float)
    rgb = np.zeros((n_h, n_w, 3))
    rgb[d < -edge] = 255
    pm = (rgb * a[..., None]).reshape(h, SS, w, SS, 3).mean((1, 3))
    al = a.reshape(h, SS, w, SS).mean((1, 3))
    col = np.where(al[..., None] > 0, pm / np.maximum(al[..., None], 1e-6), 0)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.clip(np.round(col), 0, 255)
    out[..., 3] = np.clip(np.round(al * 255), 0, 255)
    out[out[..., 3] == 0, :3] = 0       # nothing hiding under alpha 0 (BC7 fits all 16 pixels)
    return out


def encode(stock, img):
    w, h = struct.unpack_from('<II', stock, 76)
    if stock[:4] != b'burG' or struct.unpack_from('<I', stock, 0x74)[0] != 9:
        raise SystemExit('not the BC7 swatchbin I expected')
    bw, bh = w // 4, (h + 3) // 4
    if len(stock) != HDR + bw * bh * 16:
        raise SystemExit(f'unexpected size {len(stock)} for {w}x{h}')
    pad = np.zeros((bh * 4, bw * 4, 4), np.uint8)
    pad[:h, :w] = img
    out = bytearray(stock[:HDR])
    worst = 0
    for by in range(bh):
        for bx in range(bw):
            blk = pad[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4]
            enc = bc7.encode_best(blk)
            worst = max(worst, int(np.abs(bc7.decode_block(enc).astype(int) - blk).max()))
            out += enc
    return bytes(out), worst


def main():
    args = sys.argv[1:]
    down = '--down' in args
    preview = args[args.index('--preview') + 1] if '--preview' in args else None
    tex = game_path.media('UI', 'Textures')
    shots = []
    for zname, loose, w, h, edge in SIZES:
        stock = zipfile.ZipFile(os.path.join(tex, zname)).read(ENTRY)
        img = draw(w, h, edge, down)
        data, worst = encode(stock, img)
        for mod in MODS:
            if not os.path.isdir(os.path.join(ROOT, 'mods', mod)):
                continue
            d = os.path.join(ROOT, 'mods', mod, 'mediapc', 'UI', 'Textures', loose)
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'Radar_Rectangle_Cars.swatchbin'), 'wb').write(data)
        print(f'{w}x{h}: chevron {"down" if down else "up"}, worst BC7 error {worst}/255, written to {len(MODS)} minimap versions')
        shots.append((img, w, h))
    if preview:
        img, w, h = shots[-1]
        raw = os.path.join(os.path.dirname(preview) or '.', '_chev.rgba')
        bg = np.zeros((h, w, 3)) + (40, 44, 50)
        tint = np.array([201, 166, 255]) / 255.0
        comp = img[..., :3] / 255.0 * tint * 255 * (img[..., 3:] / 255.0) + bg * (1 - img[..., 3:] / 255.0)
        open(raw, 'wb').write(np.clip(comp, 0, 255).astype(np.uint8).tobytes())
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-i', raw,
                        '-vf', 'scale=iw*8:ih*8:flags=neighbor', preview], check=True)
        os.remove(raw)


if __name__ == '__main__':
    main()
