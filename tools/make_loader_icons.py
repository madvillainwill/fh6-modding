"""Icons for the ViBECiTY (Retro) and NiGHTDRiVE loaders, 32x32 pixel pictures in the same family as the Drift one
(tools/make_drift_icon.py): a black edge, blown up pixel-for-pixel to every icon size.

  Retro      a night boulevard running into a neon city: crescent moon, lit towers with a red beacon, sodium lamps,
             and a red coupe from behind, tail lights on, heading into the lights
  NiGHTDRiVE a winding mountain road at night: thin moon over dark ridges, the road snaking up to a tunnel mouth glowing
             orange, an amber middle line, reflectors at the edges, the red coupe from behind on its way up
  Throwback  the word-shaped window in one letter: a chunky V in the loader's pink-orange-teal gradient with a shine
             across it, the dark menu panel over its bottom, no tile behind it

    python -I tools/make_loader_icons.py   -> tools/launcher/vibecheck_retro.ico, vibecheck_nightdrive.ico (+ 256 px previews, local)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_drift_icon import N, CLEAR, OUTLINE, hexc, png, scale  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LAUNCHER = os.path.join(HERE, 'launcher')


def mix(a, b, f):
    f = max(0.0, min(1.0, f))
    return tuple(int(round(a[i] + (b[i] - a[i]) * f)) for i in range(3)) + (255,)


def outline(img):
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


def tile():
    """A rounded square of see-through pixels to paint into (corners stay clear)."""
    return [[CLEAR if min(x, N - 1 - x) + min(y, N - 1 - y) < 2 else None for x in range(N)] for y in range(N)]


# ---- Retro ----
HORIZON = 17
SKY = ['#05040F', '#0A0720', '#120A30', '#1D0E40', '#2C114E', '#3E135A', '#561766', '#74206E']
CAR = [            # 12 wide, from behind
    "..KKKKKKKK..",
    ".KGGHGGGGGK.",
    "KBBBBBBBBBBK",
    "KRRBBWWBBRRK",
    "KBBBBBBBBBBK",
    ".KK......KK.",
]
CAR_COL = {'K': '#0A0A14', 'B': '#C0182A', 'G': '#151A30', 'H': '#7F9AD8', 'R': '#FF3A3A', 'W': '#E8E8EE'}


def retro():
    img = tile()
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            img[y][x] = hexc(SKY[min(len(SKY) - 1, y * len(SKY) // HORIZON)]) if y < HORIZON else hexc('#0E0B1A')
    for (x, y) in ((4, 9), (13, 2), (20, 4), (27, 2), (29, 8), (16, 7)):
        img[y][x] = hexc('#FCFCFC')
    # crescent moon
    for y in range(N):
        for x in range(N):
            d1 = (x + 0.5 - 7.5) ** 2 + (y + 0.5 - 6.0) ** 2
            d2 = (x + 0.5 - 9.3) ** 2 + (y + 0.5 - 4.9) ** 2
            if d1 <= 3.4 ** 2 and d2 > 3.1 ** 2:
                img[y][x] = hexc('#F2E8FF')
    # the skyline: (left, width, height, window colours)
    lit = ['#FF6FD8', '#5EF2FF', '#FFE07A', '#C9A6FF']
    towers = [(2, 3, 5), (5, 3, 8), (8, 2, 4), (10, 4, 9), (14, 2, 6), (16, 3, 11), (19, 3, 7), (22, 2, 9), (24, 3, 5), (27, 3, 7)]
    for k, (x0, w, h) in enumerate(towers):
        for y in range(HORIZON - h, HORIZON):
            for x in range(x0, min(N - 2, x0 + w)):
                img[y][x] = hexc('#140E2C')
        for y in range(HORIZON - h + 1, HORIZON - 1, 2):
            for x in range(x0, min(N - 2, x0 + w)):
                if (x * 7 + y * 3 + k) % 3 == 0:
                    img[y][x] = hexc(lit[(x + y + k) % len(lit)])
    # the tall one: antenna and red beacon
    for y in range(HORIZON - 14, HORIZON - 11):
        img[y][17] = hexc('#140E2C')
    img[HORIZON - 15][17] = hexc('#FF2A3A')
    # pink haze on the horizon
    for x in range(2, N - 2):
        img[HORIZON - 1][x] = mix(img[HORIZON - 1][x], hexc('#FF3CAA'), 0.35)
    # the boulevard: edges converge on the middle of the horizon, dashes down the middle
    for y in range(HORIZON, N):
        t = (y - HORIZON + 1) / (N - HORIZON)
        hw = 1 + t * 15
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            dx = abs(x + 0.5 - 16)
            if dx < hw:
                img[y][x] = hexc('#211B30')
            if abs(dx - hw) < 0.75:
                img[y][x] = hexc('#C9C2E6')
        if y in (19, 23, 24, 29, 30) and img[y][15] is not CLEAR:
            img[y][15] = img[y][16] = hexc('#E8E2F6')
    # sodium lamps at the edges
    for (x, top) in ((3, 12), (28, 12)):
        for y in range(top, N - 3):
            img[y][x] = hexc('#0A0816')
        img[top][x] = hexc('#FFD68C')
        for dx in (-1, 1):
            img[top][x + dx] = mix(img[top][x + dx], hexc('#FF9A3C'), 0.6)
    # the car, left of the middle line, tail lights glowing
    ox, oy = 7, 23
    for j, row in enumerate(CAR):
        for i, ch in enumerate(row):
            if ch in CAR_COL:
                img[oy + j][ox + i] = hexc(CAR_COL[ch])
    for (gx, gy) in ((ox, oy + 4), (ox + 11, oy + 4), (ox - 1, oy + 3), (ox + 12, oy + 3)):
        if 0 <= gx < N and img[gy][gx] is not CLEAR:
            img[gy][gx] = mix(img[gy][gx], hexc('#FF3A3A'), 0.45)
    return outline([[CLEAR if p is None else p for p in row] for row in img])


# ---- NiGHTDRiVE ----
ND_SKY = ['#02030A', '#03050E', '#050813', '#070B19', '#0A0F20', '#0D1328', '#111830', '#151D38']
RIDGE_FAR = [12, 11, 11, 10, 9, 9, 10, 11, 12, 12, 11, 10, 9, 8, 8, 9, 10, 11, 11, 10, 9, 9, 10, 11, 12, 12, 11, 11, 12, 13, 13, 13]
RIDGE_NEAR = [15, 15, 14, 14, 13, 13, 14, 15, 15, 16, 16, 15, 14, 13, 13, 13, 14, 15, 15, 14, 14, 15, 16, 16, 15, 14, 14, 15, 16, 16, 16, 16]


def nightdrive():
    img = tile()
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            img[y][x] = hexc(ND_SKY[min(len(ND_SKY) - 1, y * len(ND_SKY) // 16)])
    for (x, y) in ((12, 3), (19, 2), (24, 5), (28, 3), (16, 6)):
        img[y][x] = hexc('#AEB8D8')
    for y in range(N):   # a thin moon
        for x in range(N):
            d1 = (x + 0.5 - 6.5) ** 2 + (y + 0.5 - 6.0) ** 2
            d2 = (x + 0.5 - 8.0) ** 2 + (y + 0.5 - 5.2) ** 2
            if d1 <= 3.2 ** 2 and d2 > 3.0 ** 2 and img[y][x] is not CLEAR:
                img[y][x] = hexc('#C9D4F2')
    for x in range(N):   # the ridges, the near one blacker; the drop below them
        for y in range(RIDGE_FAR[x], N):
            if img[y][x] is not CLEAR:
                img[y][x] = hexc('#0B1024')
        for y in range(RIDGE_NEAR[x], N):
            if img[y][x] is not CLEAR:
                img[y][x] = hexc('#05070F')
    # valley lights far below on the right
    for (x, y) in ((22, 18), (24, 19), (26, 18), (27, 20), (29, 19), (23, 21), (25, 22), (28, 22)):
        img[y][x] = hexc('#FFB45A' if (x + y) % 3 else '#9FD8FF')
    # the road snaking up from the bottom to the tunnel mouth at (13, 13)
    import math
    for y in range(14, N):
        t = (y - 13) / (N - 13)
        cx = 14 + 4.5 * math.sin(t * 5.2) * (0.4 + t) + 2 * t
        hw = 0.8 + t * 10.5
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            dx = abs(x + 0.5 - cx)
            if dx < hw:
                img[y][x] = hexc('#20232F')
            if abs(dx - hw) < 0.6:
                img[y][x] = hexc('#C9CEDC')
        mx = int(cx)
        if 0 < mx < N - 1 and img[y][mx] is not CLEAR and y % 2 == 0:
            img[y][mx] = hexc('#FFB040')
        if y % 4 == 0:   # reflectors on the guardrail
            for ex in (int(cx - hw - 1.2), int(cx + hw + 1.2)):
                if 1 < ex < N - 2 and img[y][ex] is not CLEAR:
                    img[y][ex] = hexc('#FFB040' if ex < cx else '#F4F4FF')
    # the tunnel mouth: an orange arch in the ridge
    for (x, y) in ((12, 12), (13, 11), (14, 11), (15, 12), (12, 13), (15, 13)):
        img[y][x] = hexc('#FF9A3C')
    img[12][13] = img[12][14] = img[13][13] = img[13][14] = hexc('#3A2412')
    # the car from behind, near the bottom, on its way up
    ox, oy = 8, 23
    for j, row in enumerate(CAR):
        for i, ch in enumerate(row):
            if ch in CAR_COL:
                img[oy + j][ox + i] = hexc(CAR_COL[ch])
    for (gx, gy) in ((ox, oy + 4), (ox + 11, oy + 4), (ox - 1, oy + 3), (ox + 12, oy + 3)):
        if 0 <= gx < N and img[gy][gx] is not CLEAR:
            img[gy][gx] = mix(img[gy][gx], hexc('#FF3A3A'), 0.45)
    return outline([[CLEAR if p is None else p for p in row] for row in img])


def write(img, name):
    sizes = [16, 24, 32, 48, 64, 128, 256]
    blobs = [png(scale(img, s)) for s in sizes]
    head = bytes([0, 0, 1, 0, len(sizes), 0])
    off = 6 + 16 * len(sizes)
    entries = b''
    import struct
    for s, b in zip(sizes, blobs):
        entries += struct.pack('<BBBBHHII', s % 256, s % 256, 0, 0, 1, 32, len(b), off)
        off += len(b)
    ico = os.path.join(LAUNCHER, 'vibecheck_%s.ico' % name)
    with open(ico, 'wb') as f:
        f.write(head + entries + b''.join(blobs))
    with open(os.path.join(LAUNCHER, 'vibecheck_%s_256.png' % name), 'wb') as f:
        f.write(blobs[-1])
    print('wrote', ico)


def main():
    write(retro(), 'retro')
    write(nightdrive(), 'nightdrive')
    return 0


if __name__ == '__main__':
    sys.exit(main())
