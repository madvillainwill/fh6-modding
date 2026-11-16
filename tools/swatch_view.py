"""Render a region of a BC7 swatchbin to PNG via ffmpeg: RGB over a grey checkerboard
on the left, alpha as greyscale on the right.

Modes bc7.py decodes properly (4-6) come out exact. Multi-subset blocks (modes 0-3
and 7) are filled with their mean endpoint colour, right for flat blocks and a rough
guess on edges. Anything else, i.e. a reserved mode-8 block, shows magenta.

It works in whole 4x4 blocks, so keep x, y, w and h multiples of 4.

python -I tools/swatch_view.py <file.swatchbin> <x> <y> <w> <h> <out.png> [--scale N]
"""
import os
import struct
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bc7  # noqa: E402


def decode_region(data, x, y, w, h):
    """(h, w, 4) RGBA for a block-aligned region of a single-level sheet whose 16-byte
    blocks run row-major after the 140-byte header."""
    W = struct.unpack_from('<I', data, 76)[0]
    px = data[140:]
    out = np.zeros((h, w, 4), np.uint8)
    bw = W // 4
    for by in range(y // 4, (y + h) // 4):
        for bx in range(x // 4, (x + w) // 4):
            o = (by * bw + bx) * 16
            blk = bc7.decode_block(px[o:o + 16])
            if blk is None:
                blk = bc7.approx_block(px[o:o + 16])
            if blk is None:                   # reserved mode: magenta, so nobody mistakes it for art
                blk = np.zeros((4, 4, 4), np.uint8)
                blk[..., 0] = 255; blk[..., 2] = 255; blk[..., 3] = 255
            out[by * 4 - y:by * 4 - y + 4, bx * 4 - x:bx * 4 - x + 4] = blk
    return out


def to_png(rgba, path, scale=1):
    """Composite over 8-px checks | 4-px white gap | alpha, scaled up nearest-neighbour."""
    h, w = rgba.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    chk = np.where(((yy // 8) + (xx // 8)) % 2, 90, 150)[..., None].astype(float)
    a = rgba[..., 3:4] / 255.0
    comp = rgba[..., :3] * a + chk * (1 - a)
    alpha = np.repeat(rgba[..., 3:4], 3, 2)
    sheet = np.concatenate([comp.astype(np.uint8), np.full((h, 4, 3), 255, np.uint8), alpha], 1)
    sh, sw = sheet.shape[:2]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{sw}x{sh}', '-i', '-',
                    '-vf', f'scale={sw * scale}:{sh * scale}:flags=neighbor', '-frames:v', '1', path],
                   input=sheet.tobytes(), check=True)


if __name__ == '__main__':
    f, x, y, w, h, out = sys.argv[1], *map(int, sys.argv[2:6]), sys.argv[6]
    scale = int(sys.argv[sys.argv.index('--scale') + 1]) if '--scale' in sys.argv else 1
    to_png(decode_region(open(f, 'rb').read(), x, y, w, h), out, scale)
    print('wrote', out)
