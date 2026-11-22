"""Installer icon: our own front-on bunny head in hot pink: one tall ear with a white inner ear, one folded over, a
star left eye, a white muzzle and pink nose. Writes tools/launcher/vibecheck_256.png (the window icon) and tools/launcher/vibecheck.ico
(16-256 px, PNG entries; VML.exe takes it when tools/launcher/build.ps1 runs).

python -I tools/make_installer_icon.py [--preview DIR]
"""
import os
import struct
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_car_arrow import sd_polygon  # noqa: E402
from make_boot_logo import sd_ellipse  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'tools', 'launcher')
PINK = np.array([255.0, 43.0, 214.0])
EDGE = np.array([60.0, 0.0, 48.0])        # deep plum hairline so it holds up on light taskbars too
SS = 8


def star(x, y, cx, cy, ro, ri, rot=-np.pi / 2):
    pts = []
    for k in range(10):
        r = ro if k % 2 == 0 else ri
        a = rot + k * np.pi / 5
        pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return sd_polygon(x, y, pts)


WHITE = np.array([255.0, 255.0, 255.0])


def draw(size):
    """Front-on bunny head: left ear tall with a white inner ear, right ear standing halfway then folding over and
    hanging out to the side (a fine crease marks the fold), round head, white muzzle with a pink nose, a star for the
    left eye and a round right eye. Reads as a bunny at 16 px."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    head = sd_ellipse(x, y, 0.50, 0.66, 0.27, 0.24)
    ear_l = sd_ellipse(x, y, 0.36, 0.28, 0.085, 0.23, -0.20)
    ear_r = sd_ellipse(x, y, 0.62, 0.36, 0.085, 0.16, 0.22)          # the standing half
    flap = sd_ellipse(x, y, 0.75, 0.27, 0.07, 0.13, 1.15)            # the folded-over half, hanging out right
    body = np.minimum(np.minimum(head, ear_l), np.minimum(ear_r, flap))
    crease = (np.abs(flap) < 0.006) & (ear_r < 0) & (y < 0.32)
    inner = sd_ellipse(x, y, 0.365, 0.30, 0.038, 0.17, -0.20) < 0
    muzzle = sd_ellipse(x, y, 0.50, 0.76, 0.13, 0.09) < 0
    nose = sd_ellipse(x, y, 0.50, 0.715, 0.035, 0.025) < 0
    eyes = np.minimum(star(x, y, 0.39, 0.61, 0.065, 0.028), sd_ellipse(x, y, 0.61, 0.62, 0.032, 0.042)) < 0
    edge = 0.008
    rgb = np.zeros((n, n, 3))
    a = (body < edge).astype(float)
    rgb[:] = EDGE
    inside = body < 0
    rgb[inside] = PINK
    rgb[inside & (inner | muzzle)] = WHITE
    rgb[inside & nose] = PINK
    rgb[inside & (eyes | crease)] = EDGE
    pm = rgb * a[..., None]
    pm = pm.reshape(size, SS, size, SS, 3).mean((1, 3))
    al = a.reshape(size, SS, size, SS).mean((1, 3))
    col = np.where(al[..., None] > 0, pm / np.maximum(al[..., None], 1e-6), 0)
    out = np.zeros((size, size, 4), np.uint8)
    out[..., :3] = np.clip(np.round(col), 0, 255)
    out[..., 3] = np.clip(np.round(al * 255), 0, 255)
    return out


def png(img):
    h, w = img.shape[:2]
    raw = b''.join(b'\x00' + img[r].tobytes() for r in range(h))

    def chunk(k, d):
        return struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def ico(images):
    head = struct.pack('<HHH', 0, 1, len(images))
    off = 6 + 16 * len(images)
    dirs, data = b'', b''
    for size, blob in images:
        dirs += struct.pack('<BBBBHHII', size % 256, size % 256, 0, 0, 1, 32, len(blob), off + len(data))
        data += blob
    return head + dirs + data


def main():
    sizes = [16, 24, 32, 48, 64, 128, 256]
    blobs = [(s, png(draw(s))) for s in sizes]
    open(os.path.join(OUT, 'vibecheck_256.png'), 'wb').write(blobs[-1][1])
    open(os.path.join(OUT, 'vibecheck.ico'), 'wb').write(ico(blobs))
    if '--preview' in sys.argv:
        d = sys.argv[sys.argv.index('--preview') + 1]
        os.makedirs(d, exist_ok=True)
        big = draw(512)
        for name, bg in (('dark', (24, 24, 28)), ('light', (235, 235, 238))):
            canvas = np.zeros((512, 512, 4), np.uint8)
            canvas[..., :3] = bg
            canvas[..., 3] = 255
            a = big[..., 3:4] / 255.0
            canvas[..., :3] = np.round(big[..., :3] * a + np.array(bg) * (1 - a)).astype(np.uint8)
            open(os.path.join(d, f'icon_{name}.png'), 'wb').write(png(canvas))
    print('wrote tools/launcher/vibecheck_256.png and vibecheck.ico (' + ', '.join(str(s) for s in sizes) + ' px)')


if __name__ == '__main__':
    main()
