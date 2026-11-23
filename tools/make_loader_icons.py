"""Icons for the Retro and Throwback loaders, 32x32 pixel pictures in the same family as the Drift one
(tools/make_drift_icon.py): a black edge, blown up pixel-for-pixel to every icon size.

  Retro      a night boulevard running into a neon city: crescent moon, lit towers with a red beacon, sodium lamps,
             and a red coupe from behind, tail lights on, heading into the lights
  Throwback  the word-shaped window in one letter: a chunky V in the loader's pink-orange-teal gradient with a shine
             across it, the dark menu panel over its bottom, no tile behind it

    python -I tools/make_loader_icons.py   -> tools/launcher/vibecheck_retro.ico, vibecheck_throwback.ico, vibecheck_bunny.ico, vibecheck_island.ico, vibecheck_tape.ico, vibecheck_rally.ico, vibecheck_downtown.ico, vibecheck_quest.ico, vibecheck_moto.ico, vibecheck_runner.ico, vibecheck_meet.ico (+ 256 px previews, local)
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


# ---- Throwback ----
def inside(px, py, pts):
    hit = False
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % len(pts)]
        if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def throwback():
    img = [[CLEAR] * N for _ in range(N)]
    vee = [(2, 2), (12.5, 2), (16, 16), (19.5, 2), (30, 2), (21.5, 28), (10.5, 28)]
    stops = [hexc('#FF2BD6'), hexc('#FFB347'), hexc('#00D1C1')]
    for y in range(N):
        for x in range(N):
            if not inside(x + 0.5, y + 0.5, vee):
                continue
            f = (x + y * 0.25) / (N * 1.05)
            col = mix(stops[0], stops[1], f * 2) if f < 0.5 else mix(stops[1], stops[2], f * 2 - 1)
            s = x - y * 0.55                        # the shine: a slanted band across the letter
            if 6 <= s < 7.2:
                col = mix(col, hexc('#FFFFFF'), 0.65)
            elif 5 <= s < 8.2:
                col = mix(col, hexc('#FFFFFF'), 0.22)
            if y < 4:
                col = mix(col, hexc('#FFFFFF'), 0.25 if y == 3 else 0.4)
            img[y][x] = col
    img = outline(img)
    # the menu panel over the bottom of the letter: dark glass, teal top edge, two little rows (a ticked one, an empty one)
    for y in range(22, 31):
        for x in range(1, 31):
            if min(x - 1, 30 - x) + min(y - 22, 30 - y) < 1:
                continue
            img[y][x] = hexc('#0A0A14') if y in (22, 30) or x in (1, 30) else hexc('#16131F')
    for x in range(2, 30):
        img[23][x] = hexc('#00D1C1')
    for (yy, ticked) in ((25, True), (28, False)):
        for x in (4, 5):
            for y in (yy, yy + 1):
                img[y][x] = hexc('#FF2BD6') if ticked else hexc('#4A4558')
        for x in range(8, 26 if ticked else 21):
            img[yy][x] = hexc('#E9EBEE') if ticked else hexc('#8A8598')
    return img


# ---- Bunny ----
BUNNY = [            # the scene's sprite, mid-hop (16 x 20)
    "...KK....KK.....", "..KPPK..KPPK....", "..KPRK..KPRK....", "..KPRK..KPRK....", "..KPRK..KPRK....", "..KPPK..KPPK....",
    "...KPPKKPPK.....", "..KPPPPPPPPK....", ".KPPPPPPPPPPK...", ".KPPPPPPPEWPPK..", ".KPPPPPPPEEPPK..", ".KDPPPPWWWWPNK..",
    "..KDPPWWWWWPK...", "...KKPPPPPKK....", "..KPPWWWWPPK....", ".KPPWWWWWWPPKK..", "WKPPWWWWWWPPKPK.", "..KPPWWWWPPKKK..",
    "...KKPPPPKK.....", "....KKK.KKK.....",
]
BUNNY_COL = {'K': '#2A1650', 'P': '#FF6CCB', 'D': '#E0479F', 'W': '#FFFFFF', 'E': '#1A1026', 'R': '#FFB3E6', 'N': '#FF2E7A'}


def bunny():
    """The VIP lounge: a pair of bunny ears on a band over a velvet booth, a pink neon glow behind."""
    img = tile()
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            img[y][x] = mix(hexc('#0E0418'), hexc('#2A0B3A'), y / N)
            d = ((x + 0.5 - 16) ** 2 / 1.6 + (y + 0.5 - 14) ** 2) ** 0.5
            if d < 13:
                img[y][x] = mix(img[y][x], hexc('#FF2BD6'), 0.35 * (1 - d / 13))         # neon glow
    for y in range(22, 30):                                                             # the booth's velvet front with gold piping
        for x in range(3, 29):
            img[y][x] = hexc('#6A1030') if y > 22 else hexc('#C9A24A')
    for x in (6, 10, 14, 18, 22, 26):
        img[25][x] = hexc('#FFE08A')                                                    # gold letters, tiny
    import math
    for (x0, lean) in ((12.0, -1), (20.0, 1)):                                          # the ears: tall, rounded, leaning out
        for y in range(3, 19):
            f = (y - 2.5) / 16.0
            half = 2.9 * math.sin(math.pi * min(1.0, f * 1.15)) if f < 0.87 else 1.6
            xc = x0 + lean * (18 - y) * 0.22
            for x in range(N):
                dx = abs(x + 0.5 - xc)
                if dx <= half:
                    img[y][x] = hexc('#0B0710')
                    if dx <= half - 1.3 and 4 <= y <= 15:
                        img[y][x] = hexc('#FF9AD5')
    for x in range(8, 25):                                                              # the band, curving over a head we don't see
        y = int(round(18 + ((x + 0.5 - 16) / 8.5) ** 2 * 2.5))
        img[y][x] = hexc('#0B0710'); img[y + 1][x] = hexc('#0B0710')
    return outline([[CLEAR if p is None else p for p in row] for row in img])


# ---- Island ----
def island():
    img = tile()
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            img[y][x] = mix(hexc('#1C9FD0'), hexc('#2EC4D6'), y / N)
            if (x * 7 + y * 13) % 23 == 0 and y % 5 == 1:
                img[y][x] = hexc('#BDF4FF')                              # wave glints
    def ell(cx, cy, rx, ry, x, y):
        return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            e = ell(16, 17, 13.5, 9.5, x, y)
            if e <= 1.0:
                img[y][x] = hexc('#F4D79E')                              # sand
            if e <= 0.72:
                img[y][x] = hexc('#5AD06E')                              # grass
            r = ell(16, 17, 9.5, 5.6, x, y)
            if 0.62 <= r <= 1.0:
                img[y][x] = hexc('#5A5470')                              # the road loop
            if r <= 0.22:
                img[y][x] = hexc('#3FC7DD')                              # the pond
    for (x, y) in ((8, 11), (9, 11), (8, 12), (9, 12)):                 # a palm on the left
        img[y][x] = hexc('#2F9E57')
    img[11][7] = img[13][9] = hexc('#3FBF6A'); img[12][8] = hexc('#8A5A2B')
    for y in range(20, 24):                                              # the little pink car on the road, bottom
        for x in range(18, 23):
            img[y][x] = hexc('#FF6CCB') if 0 < y - 20 < 3 else hexc('#2A1650')
    img[21][22] = img[22][22] = hexc('#FFF6C8')
    for (x, y) in ((6, 4), (10, 3), (14, 4)):                            # three letters floating up: V, i, B as candy dots
        img[y][x] = hexc('#FF6CCB'); img[y + 1][x] = hexc('#7CF4FF')
    return outline([[CLEAR if p is None else p for p in row] for row in img])


# ---- Tape ----
def tape():
    img = tile()
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            img[y][x] = mix(hexc('#07070F'), hexc('#1A1426'), y / N)
    for y in range(6, 27):                                              # the cassette
        for x in range(3, 29):
            img[y][x] = hexc('#1E1B24')
    for y in range(8, 17):                                              # the label, pink and teal stripes, marker scrawl
        for x in range(5, 27):
            img[y][x] = hexc('#EDE6D6')
    for x in range(5, 27):
        img[8][x] = hexc('#FF5FD2'); img[9][x] = hexc('#00D1C1')
    for (x, y) in ((7, 12), (8, 13), (9, 12), (11, 12), (11, 13), (13, 12), (14, 13), (15, 12), (17, 13), (18, 12), (19, 13), (21, 12), (22, 13), (23, 12)):
        img[y][x] = hexc('#1A1026')
    for y in range(18, 25):                                             # the tape window with two reels
        for x in range(8, 24):
            img[y][x] = hexc('#0D0C12')
    for (cx, cy) in ((11.5, 21.5), (20.5, 21.5)):
        for y in range(18, 25):
            for x in range(8, 24):
                d = ((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2) ** 0.5
                if d <= 2.9:
                    img[y][x] = hexc('#2B1E19')
                if d <= 1.9:
                    img[y][x] = hexc('#E9E4DA')
                if d <= 0.7:
                    img[y][x] = hexc('#1A1820')
    for x in range(3, 29):                                              # a neon glow on the top edge
        img[5][x] = mix(hexc('#FF5FD2'), hexc('#07070F'), 0.3)
    return outline([[CLEAR if p is None else p for p in row] for row in img])


# ---- Rally ----
RALLY_CAR = [      # 14 wide, from behind: white hatch, roof wing, pink and teal stripes, black tyres
    "...KKKKKKKK...",
    "...KGGGGGGK...",
    "..KWGGPPGGWK..",
    ".KWWWWWWWWWWK.",
    "KRRWWWWWWWWRRK",
    "KPPPPPPPPPPPPK",
    "KTTTTTTTTTTTTK",
    "KWWWWWLLWWWWWK",
    "KKK........KKK",
]
RALLY_COL = {'K': '#0B0B10', 'G': '#1A1F33', 'W': '#F2F2F6', 'P': '#FF2BD6', 'T': '#00D1C1', 'R': '#FF2E3A', 'L': '#C9CCD8'}


def rally():
    img = tile()
    sky = ['#1B0B3A', '#2E0F4A', '#4A1454', '#6E1C58', '#9A2C52', '#C8484A', '#E8703E', '#F7A04A']
    hz_ = 13
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            if y < hz_:
                img[y][x] = hexc(sky[min(len(sky) - 1, y * len(sky) // hz_)])
            else:
                img[y][x] = hexc('#3E6B2E' if (y // 2) % 2 else '#365F28')
    for y in range(4, hz_):                                             # the sun, setting behind the hills
        for x in range(N):
            if img[y][x] is not CLEAR and ((x + 0.5 - 16) ** 2 + (y + 0.5 - 12) ** 2) ** 0.5 <= 6.5:
                img[y][x] = hexc('#FFE08A' if y < 9 else '#FF9A4A')
    for x in range(N):                                                  # hills
        h = int(2 + 2 * abs(((x * 7) % 11) / 11 - 0.5) * 2)
        for y in range(hz_ - h, hz_):
            if img[y][x] is not CLEAR:
                img[y][x] = hexc('#4A2452')
    for y in range(hz_, N):                                             # the dirt road, bending off to the left
        f = (y - hz_) / (N - hz_)
        half = 1 + f * 11
        c = 16 - 4 * (1 - f) ** 2
        for x in range(N):
            if img[y][x] is not CLEAR and abs(x + 0.5 - c) <= half:
                img[y][x] = hexc('#8A6A4A' if (y // 2) % 2 else '#7E6044')
    for y in range(14, 19):                                             # a chevron board on the right
        for x in range(24, 30):
            img[y][x] = hexc('#FFD23F')
    for (x, y) in ((25, 14), (26, 15), (27, 16), (26, 17), (25, 18), (26, 14), (27, 15), (28, 16), (27, 17), (26, 18)):
        img[y][x] = hexc('#1A1A20')
    for y in range(19, 22):
        img[y][26] = hexc('#1A1A20')
    for dy, row in enumerate(RALLY_CAR):                                # the car, sat low at the bottom
        for dx, ch in enumerate(row):
            if ch != '.':
                img[21 + dy][9 + dx] = hexc(RALLY_COL[ch])
    for (x, y) in ((6, 28), (7, 27), (25, 28), (24, 27), (5, 29), (26, 29)):   # dust off the rear wheels
        if img[y][x] is not CLEAR:
            img[y][x] = hexc('#C8A878')
    return outline([[CLEAR if p is None else p for p in row] for row in img])


# ---- Downtown ----
def downtown():
    img = tile()
    roads_x, roads_y = (9, 23), (8, 22)
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            road = any(abs(x + 0.5 - r) <= 2.5 for r in roads_x) or any(abs(y + 0.5 - r) <= 2.5 for r in roads_y)
            img[y][x] = hexc('#07060C') if road else hexc('#3A3450' if (x // 5 + y // 5) % 2 else '#2E2940')
    for r in roads_y:                                                   # dashed centre lines
        for x in range(0, N, 4):
            if img[r][x] is not CLEAR and not any(abs(x - q) <= 3 for q in roads_x):
                img[r][x] = hexc('#4A4560')
    for x in range(12, 21):                                             # the rooftop neon between the roads
        img[14][x] = hexc('#FF2BD6'); img[16][x] = hexc('#FF9BEA')
    for x in (12, 14, 16, 18, 20):
        img[15][x] = hexc('#FF2BD6')
    car = [".KKKKKK.", "KPPPWWPK", "KPPPPPPK", "KPPPWWPK", ".KKKKKK."]   # the pink coupe on the bottom road
    for dy, row in enumerate(car):
        for dx, ch in enumerate(row):
            if ch != '.':
                img[20 + dy][17 + dx] = hexc({'K': '#0A0A10', 'P': '#FF2BD6', 'W': '#FFFFFF'}[ch])
    for (x, y) in ((25, 21), (26, 21), (25, 22), (26, 22), (27, 22), (25, 23), (26, 23)):   # headlight beam
        img[y][x] = hexc('#FFF0C8')
    for (x, y) in ((16, 21), (15, 22), (14, 21), (15, 23), (13, 22), (14, 23)):   # tyre smoke
        img[y][x] = hexc('#B8B4C8')
    for (x, y) in ((8, 8), (9, 7), (10, 8), (9, 9)):                    # a letter waiting at the junction
        img[y][x] = hexc('#FF9BEA')
    return outline([[CLEAR if p is None else p for p in row] for row in img])


# ---- Quest ----
def quest():
    img = tile()
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            img[y][x] = hexc('#E9E6F2') if y < 4 else (hexc('#05040A') if y >= 27 else (hexc('#3A3446') if y >= 23 else hexc('#3A1E35' if (x + (y // 2) * 3) % 6 else '#45233F')))
    for x in range(3, 13):                                              # the menu bar's title
        if x % 2:
            img[2][x] = hexc('#12061F')
    for y in range(6, 10):                                              # the neon sign
        for x in range(5, 27):
            img[y][x] = hexc('#120814')
    for x in range(6, 26):
        if x % 3:
            img[7][x] = hexc('#FF6FE0'); img[8][x] = hexc('#FF2BD6')
    for y in range(12, 23):                                             # the doorway full of warm light
        for x in range(18, 25):
            img[y][x] = hexc('#FFB86A')
    for x in range(17, 26):
        img[11][x] = hexc('#7A1B4E')
    hero = ["..HH..", "..SS..", ".PWWP.", ".PWWP.", ".PWWP.", "..WW..", "..WW..", ".K..K."]
    for dy, row in enumerate(hero):                                     # our hero in the pink blazer
        for dx, ch in enumerate(row):
            if ch != '.':
                img[15 + dy][9 + dx] = hexc({'H': '#3A2416', 'S': '#E8B48C', 'P': '#FF5FC8', 'W': '#F4F1FF', 'K': '#1A1A20'}[ch])
    for (x, y) in ((3, 29), (4, 30), (3, 31)):                          # the parser prompt
        img[y][x] = hexc('#E9E6F2')
    for x in range(6, 9):
        img[30][x] = hexc('#E9E6F2')
    return outline([[CLEAR if p is None else p for p in row] for row in img])


# ---- Moto ----
def moto():
    img = tile()
    sky = ['#07041A', '#0C0624', '#130830', '#1B0B3A', '#260E46', '#341150', '#46145A', '#5C1A62']
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            img[y][x] = hexc(sky[min(7, y * 8 // 24)]) if y < 24 else (hexc('#8A8AA0') if y == 24 else hexc('#120E1C'))
    for y in range(2, 10):                                              # the moon
        for x in range(20, 30):
            if ((x + 0.5 - 25) ** 2 + (y + 0.5 - 6) ** 2) ** 0.5 <= 3.8:
                img[y][x] = hexc('#F4E9FF')
    for (x0, w, h, col) in ((1, 5, 12, '#140C24'), (6, 4, 8, '#1C1236'), (10, 6, 15, '#140C24'), (24, 7, 11, '#140C24'), (17, 4, 7, '#1C1236')):
        for y in range(24 - h, 24):                                     # the towers
            for x in range(x0, x0 + w):
                if img[y][x] is not CLEAR:
                    img[y][x] = hexc(col)
        for y in range(25 - h, 23, 3):
            if img[y][x0 + 1] is not CLEAR:
                img[y][x0 + 1] = hexc('#FFD27A')
    bike = ["......HH..", "....PPHH..", "..KPPPP...", ".KKKKKKKK.", "WW.KKK..WW", "WW......WW"]
    for dy, row in enumerate(bike):                                     # the rider on the bike, two pixels a dot
        for dx, ch in enumerate(row):
            if ch != '.':
                for q in range(4):
                    img[12 + dy * 2 + q // 2][7 + dx * 2 + q % 2] = hexc({'H': '#F4F1FF', 'P': '#FF5FC8', 'K': '#16161E', 'W': '#6A6A80'}[ch])
    img[19][6] = hexc('#FF2030'); img[19][5] = hexc('#A0102A')
    return outline([[CLEAR if p is None else p for p in row] for row in img])


# ---- Runner ----
def runner():
    img = tile()
    sky = ['#08051C', '#0E0828', '#160B34', '#200E40', '#2C114C', '#3C1458', '#521862', '#6A1E6A']
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            img[y][x] = hexc(sky[min(7, y * 8 // 26)])
    for y in range(2, 10):                                              # the moon
        for x in range(21, 31):
            if ((x + 0.5 - 26) ** 2 + (y + 0.5 - 6) ** 2) ** 0.5 <= 3.6:
                img[y][x] = hexc('#FFE6F6')
    for (x0, x1, top) in ((0, 13, 24), (18, 32, 22)):                   # two rooftops and the gap between
        for y in range(top, N):
            for x in range(x0, x1):
                if img[y][x] is not CLEAR:
                    img[y][x] = hexc('#8A76C0') if y == top else hexc('#30224F' if (x + y) % 4 else '#FFD27A' if (x * 7 + y) % 5 == 0 else '#30224F')
    bunny = ["..W.W...", "..W.W...", "..WWWW..", "..WKKW..", "..WWW...", ".PPTPP..", ".PPTP...", "..KK.K..", ".K....K.", "WW....WW"]
    for dy, row in enumerate(bunny):                                    # our rabbit mid-leap over the gap
        for dx, ch in enumerate(row):
            if ch != '.':
                img[6 + dy][10 + dx] = hexc({'W': '#F4F1FF', 'K': '#0B0B14', 'P': '#FF2BD6', 'T': '#00D1C1'}[ch])
    for y in range(9, 14):                                              # a gold letter coin ahead of him
        for x in range(21, 26):
            if ((x + 0.5 - 23.5) ** 2 + (y + 0.5 - 11.5) ** 2) ** 0.5 <= 2.6:
                img[y][x] = hexc('#FFD23F')
    img[11][23] = hexc('#5A2A00')
    for x in range(1, 9):                                               # speed lines behind
        img[9][x] = hexc('#6A5A9A') if x % 2 else img[9][x]
        img[13][x + 1] = hexc('#6A5A9A') if x % 3 else img[13][x + 1]
    return outline([[CLEAR if p is None else p for p in row] for row in img])


# ---- Meet ----
def meet():
    img = tile()
    for y in range(N):
        for x in range(N):
            if img[y][x] is CLEAR:
                continue
            img[y][x] = hexc('#0C0824') if y < 5 else (hexc('#2A2438') if y < 9 else (hexc('#160F2A') if y < 21 else (hexc('#3A3446') if y == 21 else hexc('#1A1724'))))
    for x in range(N):                                                  # red and blue washing in from the sides
        for y in range(9, 21):
            if img[y][x] is CLEAR:
                continue
            if x < 6:
                img[y][x] = mix(hexc('#FF1A2E'), hexc('#160F2A'), x / 6)
            elif x > 25:
                img[y][x] = mix(hexc('#1A5AFF'), hexc('#160F2A'), (31 - x) / 6)
    car = ["....KKKKKK....", "...KGGPGGGK...", "KPPPPPPPPPPPPK", "KSSSSSSSSSSSSR", "KKWWKKKKKKWWKK", "..WW......WW.."]
    for dy, row in enumerate(car):                                      # the club coupe, side on
        for dx, ch in enumerate(row):
            if ch != '.':
                img[17 + dy][4 + dx] = hexc({'K': '#0B0B10', 'G': '#1A1F33', 'P': '#F4F1FF', 'S': '#FF2BD6', 'R': '#FF2030', 'W': '#8A8AA0'}[ch])
    for (x, y, r) in ((21, 19, 2.6), (24, 17, 3.2), (27, 15, 3.0)):    # burnout smoke off the back
        for yy in range(N):
            for xx in range(N):
                if img[yy][xx] is not CLEAR and ((xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2) ** 0.5 <= r:
                    img[yy][xx] = hexc('#C8C4D8')
    for (x, y) in ((7, 12), (12, 13), (17, 12)):                        # phones flashing in the crowd
        img[y][x] = hexc('#FFFFFF')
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
    write(throwback(), 'throwback')
    write(bunny(), 'bunny')
    write(island(), 'island')
    write(tape(), 'tape')
    write(rally(), 'rally')
    write(downtown(), 'downtown')
    write(quest(), 'quest')
    write(moto(), 'moto')
    write(runner(), 'runner')
    write(meet(), 'meet')
    return 0


if __name__ == '__main__':
    sys.exit(main())
