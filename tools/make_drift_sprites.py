"""Draws the Drift installer's pixel cars: a side-on R34-style coupe (our own drawing, no badges), facing left,
plus two frames of a spinning five-spoke wheel. The shapes are polygons and circles in pixel units; each pixel
takes the colour letter of whatever covers its centre, then every body pixel touching the outside becomes outline.

Prints the grids (car, wheels, banner plane, beach buggy) as C# string arrays for Install-Drift.ps1's RetroDrift class
(paste over the old ones):
    python -I tools/make_drift_sprites.py

Letters: K outline, B body, L body highlight, D body shade, G glass, H glass glint, Y headlight, R tail light,
S skirt/lip, T tyre, W rim, w spoke, h hub, '.' see-through. The paint (blue / gunmetal) is picked in C#.
"""
import math

CAR_W, CAR_H = 64, 16
WHEELS = [(13.0, 14.6), (52.0, 14.6)]   # front, rear (car faces left)
TYRE_R, RIM_R = 3.7, 2.6


def inside(poly, x, y):
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


BODY = [(0.4, 13.2), (1.0, 10.6), (3.2, 9.4), (21.0, 7.7), (29.0, 3.7), (41.5, 3.5), (50.5, 7.4), (60.5, 7.9),
        (63.6, 8.7), (63.6, 13.6), (62.0, 15.2), (1.6, 15.2)]
GLASS = [(22.8, 7.7), (29.6, 4.5), (40.8, 4.3), (48.9, 7.7)]
WING = [(51.5, 5.0), (63.4, 4.8), (63.4, 6.0), (51.5, 6.1)]
ENDPLATE = [(61.8, 3.9), (63.6, 3.9), (63.6, 6.6), (61.8, 6.6)]
STALKS = [(54.6, 6.0, 55.6, 8.0), (59.6, 6.0, 60.6, 8.2)]
MIRROR = [(21.6, 6.6), (24.2, 6.4), (24.4, 8.0), (21.8, 8.2)]


def car_grid():
    g = [['.'] * CAR_W for _ in range(CAR_H)]
    for y in range(CAR_H):
        for x in range(CAR_W):
            px, py = x + 0.5, y + 0.5
            ch = '.'
            if inside(BODY, px, py):
                ch = 'B'
                if 9.0 <= py < 10.0 and 3 < px < 58:
                    ch = 'L'                       # shoulder line catching the light
                if py >= 12.6:
                    ch = 'D'                       # lower body in shade
                if py >= 14.0 and 17.5 < px < 47.5:
                    ch = 'S'                       # side skirt
                if inside(GLASS, px, py):
                    ch = 'G'
                    if 35.0 <= px < 36.2:
                        ch = 'B'                   # B-pillar
                    elif (px - py * 1.1) % 9 < 1.2 and py < 7:
                        ch = 'H'                   # streaks across the glass
                if 21.2 <= px < 22.0 and 8 < py < 13.5 or 37.0 <= px < 37.8 and 8 < py < 13.5:
                    ch = 'K'                       # door shut lines
                if 1.9 < px < 5.2 and 10.9 <= py < 12.0:
                    ch = 'Y'                       # headlight
                if px > 61.2 and 8.8 <= py < 10.6:
                    ch = 'R'                       # tail light
                if px < 2.6 and py >= 13.6:
                    ch = 'S'                       # front lip
            if inside(WING, px, py) or inside(ENDPLATE, px, py):
                ch = 'L' if py < 5.6 else 'B'
            for (x0, y0, x1, y1) in STALKS:
                if x0 <= px < x1 and y0 <= py < y1:
                    ch = 'K'
            if inside(MIRROR, px, py):
                ch = 'B'
            # wheel arches: dark openings, the wheels themselves are separate sprites
            for (cx, cy) in WHEELS:
                d = math.hypot(px - cx, py - cy)
                if d < TYRE_R + 0.7 and ch != '.':
                    ch = 'K' if d >= TYRE_R - 0.2 else '.'
            g[y][x] = ch
    # outline: body pixels touching the outside
    body = set('BLDSGHYR')
    out = [row[:] for row in g]
    for y in range(CAR_H):
        for x in range(CAR_W):
            if g[y][x] in body:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < CAR_W and 0 <= ny < CAR_H) or g[ny][nx] == '.':
                        out[y][x] = 'K'
                        break
    return [''.join(r) for r in out]


def wheel_grid(angle):
    n = 9
    c = (n - 1) / 2
    g = []
    for y in range(n):
        row = ''
        for x in range(n):
            dx, dy = x - c, y - c
            d = math.hypot(dx, dy)
            if d > TYRE_R + 0.6:
                row += '.'
            elif d > RIM_R + 0.3:
                row += 'T'
            elif d < 0.8:
                row += 'h'
            else:
                a = (math.degrees(math.atan2(dy, dx)) - angle) % 72
                row += 'w' if a < 22 or a > 62 else 'W'
        g.append(row)
    return g


# the banner plane: a little prop plane side-on, facing right (flipped in code to fly left); Y = propeller,
# drawn every other frame so it blurs; R red, W white, C canopy glass
PLANE = [
    "KK..................",
    "KRK.................",
    "KRRK.........KKK....",
    "KRRRK.......KCCCK...",
    "KWWWWKKKKKKKWCCCWKKY",
    "KWWWWWWWWWWWWWWWWWKY",
    ".KRRRRRRRRRRRRRRRK.Y",
    "..KKKKKRRRRRRRKKK...",
    ".......KKKKKKKK.....",
]


# the beach buggy: a little baja buggy side-on, facing right; O orange body, W helmet, T tyres, H hubs
BUGGY = [
    ".....KKKKKKKK.........",
    "....K.......KK........",
    "...K...WW.....K.......",
    "..K....WW......K......",
    ".KOOOOOOOOOOOOOOK.....",
    "KOOOOOOOOOOOOOOOOKKK..",
    "KOOOOOOOOOOOOOOOOOOOK.",
    ".KKTTTKKKKKKKKTTTKKK..",
    "..TTTTT......TTTTT....",
    "..TTHTT......TTHTT....",
    "..TTTTT......TTTTT....",
    "...TTT........TTT.....",
]


def cs(name, rows):
    return 'static string[] %s = {\n%s\n};' % (name, ',\n'.join('    "%s"' % r for r in rows))


if __name__ == '__main__':
    print(cs('CarSide', car_grid()))
    print(cs('WheelA', wheel_grid(0)))
    print(cs('WheelB', wheel_grid(36)))
    print(cs('Plane', PLANE))
    print(cs('Buggy', BUGGY))
