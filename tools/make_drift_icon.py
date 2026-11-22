"""The Drift launcher's icon: a 32x32 pixel picture in an old console's style, a sunset with a striped sun, the
road, and a little blue coupe drifting with tyre smoke behind it. Blown up pixel-for-pixel to every icon size.

    python -I tools/make_drift_icon.py      -> tools/launcher/vibecheck_drift.ico (+ a 256 px preview png, local)

No image libraries needed: the PNGs and the ICO are written by hand.
"""
import math
import os
import struct
import sys
import zlib

N = 32
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_ICO = os.path.join(HERE, 'launcher', 'vibecheck_drift.ico')
OUT_PNG = os.path.join(HERE, 'launcher', 'vibecheck_drift_256.png')


def hexc(h):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


CLEAR = (0, 0, 0, 0)
OUTLINE = hexc('#0A0A14')
SKY = ['#2C0F58', '#43146C', '#64187A', '#8E1F7C', '#BC2E72', '#E2456A', '#F86A58', '#FC9C50']
SUN = ['#FCE4A0', '#FCD078', '#FCB858', '#FC9C48', '#FC7848', '#F85868', '#E83C84']
HORIZON = 20

CAR = [            # 15 wide, facing left
    ".....KKKKK.....",
    "....KGGHGGK..KK",
    "..KKBBBBBBBKKBK",
    ".KYBBBBBBBBBBRK",
    ".KBBKKBBBBKKBBK",
    "...KTK....KTK..",
]
CAR_COL = {'K': '#0A0A14', 'B': '#2B5BD7', 'G': '#141A33', 'H': '#8FB4FF', 'Y': '#FCF0B0', 'R': '#FF2E2E', 'T': '#1A1A20'}


def draw():
    img = [[CLEAR] * N for _ in range(N)]
    inside = lambda x, y: not ((x < 2 or x > N - 3) and (y < 2 or y > N - 3) and math.hypot(min(x - 2, N - 3 - x, 0) if False else 0, 0) > 9)  # noqa: E731
    for y in range(N):
        for x in range(N):
            # rounded square: the corner pixels stay see-through
            cx = min(x, N - 1 - x); cy = min(y, N - 1 - y)
            if cx + cy < 2:
                continue
            if y < HORIZON:
                img[y][x] = hexc(SKY[min(len(SKY) - 1, y * len(SKY) // HORIZON)])
            else:
                img[y][x] = hexc('#3E384C' if y > HORIZON else '#5C566E')
    # stars
    for (x, y) in ((5, 3), (12, 5), (24, 3), (28, 7), (19, 2)):
        img[y][x] = hexc('#FCFCFC')
    # the sun, its lower half sliced into stripes
    r = 8
    for y in range(HORIZON - r, HORIZON):
        half = int(round(math.sqrt(max(0, r * r - (HORIZON - y - 0.5) ** 2))))
        if y in (HORIZON - 4, HORIZON - 2):
            continue
        col = hexc(SUN[min(len(SUN) - 1, (y - (HORIZON - r)) * len(SUN) // r)])
        for x in range(16 - half, 16 + half):
            img[y][x] = col
    # stepped hills either side of the sun
    for x, h in ((2, 2), (3, 3), (4, 3), (5, 4), (6, 3), (7, 2), (8, 2), (24, 2), (25, 3), (26, 4), (27, 4), (28, 3), (29, 2)):
        for y in range(HORIZON - h, HORIZON):
            img[y][x] = hexc('#24093C')
    # road dashes
    for x0 in (2, 10, 18, 26):
        for x in range(x0, x0 + 4):
            if 2 <= x <= N - 3:
                img[27][x] = hexc('#E8E2F0')
    # tyre smoke trailing to the right
    for (sx, sy, sr) in ((21.5, 23.5, 2.2), (25.5, 22.5, 2.8), (29.0, 24.0, 1.8)):
        for y in range(N):
            for x in range(N):
                if math.hypot(x + 0.5 - sx, y + 0.5 - sy) <= sr and img[y][x] != CLEAR:
                    img[y][x] = hexc('#ECE6F4')
    # the car, sliding
    ox, oy = 5, 19
    for j, row in enumerate(CAR):
        for i, ch in enumerate(row):
            if ch in CAR_COL:
                img[oy + j][ox + i] = hexc(CAR_COL[ch])
    # outline round the edge
    out = [row[:] for row in img]
    for y in range(N):
        for x in range(N):
            if img[y][x] == CLEAR:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < N and 0 <= ny < N) or img[ny][nx] == CLEAR:
                    out[y][x] = OUTLINE
                    break
    return out


def scale(img, size):
    f = size / N
    return [[img[min(N - 1, int(y / f))][min(N - 1, int(x / f))] for x in range(size)] for y in range(size)]


def png(img):
    h = len(img); w = len(img[0])
    raw = b''.join(b'\x00' + b''.join(struct.pack('4B', *px) for px in row) for row in img)
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')


def main():
    base = draw()
    sizes = [16, 24, 32, 48, 64, 128, 256]
    blobs = [png(scale(base, s)) for s in sizes]
    head = struct.pack('<HHH', 0, 1, len(sizes))
    off = 6 + 16 * len(sizes)
    entries = b''
    for s, b in zip(sizes, blobs):
        entries += struct.pack('<BBBBHHII', s % 256, s % 256, 0, 0, 1, 32, len(b), off)
        off += len(b)
    with open(OUT_ICO, 'wb') as f:
        f.write(head + entries + b''.join(blobs))
    with open(OUT_PNG, 'wb') as f:
        f.write(blobs[-1])
    print('wrote', OUT_ICO, 'and', OUT_PNG)
    return 0


if __name__ == '__main__':
    sys.exit(main())
