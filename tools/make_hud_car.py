"""My minimap marker as a little top-down sports car (old-school GTA style) instead of the amber chevron. Refuses to run
twice. The marker is drawn by the HUD (v4.9u), so it never gets squashed by the map's tilt and always faces up (the
map turns with the car). Amber body like the route, darker right-hand flank for a bit of depth, tapered nose and wide rear haunches, bonnet
vents, black outline, dark windscreen and rear window, lighter roof, headlights, red tail lights, black tyres. 22 x 40 units, centred
in the existing glow.

--preview <png> also writes a picture of the car (same shapes, drawn with numpy) so it can be checked without the game.

python -I tools/make_hud_car.py <zip> [<zip> ...] [--preview out.png]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK car'
AMBER, AMBER_LIT, AMBER_SHADE = '#FFFFB000', '#FFFFC845', '#FFC98A00'
GLASS, TYRE, EDGE = '#F0101418', '#FF0A0A0A', '#E6000000'
HEAD, TAIL = '#FFFFF4C8', '#FFFF2E2E'

BODY = [(6.5, 0.8), (15.5, 0.8), (18.8, 2.8), (20.2, 7.5), (20.2, 13.5), (19.4, 18.5), (20.4, 24), (21, 30), (20.6, 35.8),
        (18.2, 39.2), (3.8, 39.2), (1.4, 35.8), (1, 30), (1.6, 24), (2.6, 18.5), (1.8, 13.5), (1.8, 7.5), (3.2, 2.8)]
# ('rect', x, y, w, h, rx, fill) or ('poly', points, fill); drawn in order
SHAPES = [
    ('rect', -1.2, 5.5, 4, 8.5, 1, TYRE), ('rect', 19.2, 5.5, 4, 8.5, 1, TYRE),      # front tyres
    ('rect', -1.6, 26, 4.4, 9.5, 1, TYRE), ('rect', 19.2, 26, 4.4, 9.5, 1, TYRE),    # rear tyres (wider haunches)
    ('poly', BODY, AMBER),                                                           # body: tapered nose, wide rear
    ('poly', [(16.5, 1), (18.8, 2.8), (20.2, 7.5), (20.2, 13.5), (19.4, 18.5), (20.4, 24), (21, 30), (20.6, 35.8),
              (18.2, 39), (16.5, 39)], AMBER_SHADE),                                # shaded right flank
    ('rect', 7.6, 4.5, 1.1, 6, 0.5, AMBER_SHADE), ('rect', 13.3, 4.5, 1.1, 6, 0.5, AMBER_SHADE),   # bonnet vents
    ('poly', [(4.6, 14), (17.4, 14), (15.9, 19.6), (6.1, 19.6)], GLASS),            # windscreen
    ('rect', 6.1, 19.6, 9.8, 6.4, 1.2, AMBER_LIT),                                   # roof
    ('poly', [(6.1, 26), (15.9, 26), (16.9, 28.8), (5.1, 28.8)], GLASS),             # rear window
    ('rect', 4.6, 1.6, 3.6, 1.6, 0.8, HEAD), ('rect', 13.8, 1.6, 3.6, 1.6, 0.8, HEAD),      # headlights
    ('rect', 3.8, 37.2, 4.4, 1.5, 0.7, TAIL), ('rect', 13.8, 37.2, 4.4, 1.5, 0.7, TAIL),    # tail lights
]
OUTLINE = ('poly', BODY)


def xaml():
    out = [f'                    <Canvas Width="22" Height="40" HorizontalAlignment="Center" VerticalAlignment="Center"> <!-- {MARK}: top-down sports car -->']
    for s in SHAPES:
        if s[0] == 'rect':
            _, x, y, w, h, r, fill = s
            out.append(f'                        <Rectangle Canvas.Left="{x:g}" Canvas.Top="{y:g}" Width="{w:g}" Height="{h:g}" RadiusX="{r:g}" RadiusY="{r:g}" Fill="{fill}"/>')
        else:
            _, pts, fill = s
            d = 'M' + ' L'.join(f'{x:g},{y:g}' for x, y in pts) + ' Z'
            out.append(f'                        <Path Data="{d}" Fill="{fill}"/>')
    d = 'M' + ' L'.join(f'{x:g},{y:g}' for x, y in OUTLINE[1]) + ' Z'
    out.append(f'                        <Path Data="{d}" Stroke="{EDGE}" StrokeThickness="1.3" StrokeLineJoin="Round"/>')
    out.append('                    </Canvas>')
    return '\n'.join(out) + '\n'


OLD = '''                    <Grid Width="34" Height="24" HorizontalAlignment="Center" VerticalAlignment="Center"> <!-- v4.9v: bigger -->
                        <Path Data="M0,24 L17,0 L17,16 Z" Fill="#FFFFC233"/>
                        <Path Data="M17,0 L34,24 L17,16 Z" Fill="#FFDB9600"/>
                        <Path Data="M0,24 L17,0 L34,24 L17,16 Z" Stroke="#B3000000" StrokeThickness="1.4" StrokeLineJoin="Round"/>
                    </Grid>
'''


def fix(t):
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        raise SystemExit('already applied')
    if t.count(OLD) != 1:
        raise SystemExit(f'HUD chevron found {t.count(OLD)} times')
    return t.replace(OLD, xaml()).replace('\n', nl)


def preview(path, scale=12):
    import subprocess
    import numpy as np
    W, H = 30, 44
    n = scale * 4
    yy, xx = (np.mgrid[0:H * n, 0:W * n] + 0.5) / n
    xx, yy = xx - 4, yy - 2                                      # 4 / 2 units of margin
    img = np.zeros((H * n, W * n, 3)) + np.array([38, 40, 48])

    def col(c):
        return np.array([int(c[3:5], 16), int(c[5:7], 16), int(c[7:9], 16)], float), int(c[1:3], 16) / 255

    def rect_mask(x, y, w, h, r):
        qx = np.abs(xx - (x + w / 2)) - (w / 2 - r)
        qy = np.abs(yy - (y + h / 2)) - (h / 2 - r)
        return (np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r)

    def poly_mask(pts):
        inside = np.zeros(xx.shape, bool)
        for i in range(len(pts)):
            (ax, ay), (bx, by) = pts[i], pts[(i + 1) % len(pts)]
            inside ^= ((ay > yy) != (by > yy)) & (xx < ax + (yy - ay) * (bx - ax) / ((by - ay) or 1e-9))
        return inside
    for s in SHAPES:
        c, a = col(s[-1])
        m = (rect_mask(*s[1:6]) < 0) if s[0] == 'rect' else poly_mask(s[1])
        img[m] = img[m] * (1 - a) + c * a
    pts = OUTLINE[1]
    d = np.full(xx.shape, np.inf)
    for i in range(len(pts)):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % len(pts)]
        ex, ey = bx - ax, by - ay
        h = np.clip(((xx - ax) * ex + (yy - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, np.hypot(xx - ax - ex * h, yy - ay - ey * h))
    c, a = col(EDGE)
    m = d < 0.65
    img[m] = img[m] * (1 - a) + c * a
    img = img.reshape(H * scale, 4, W * scale, 4, 3).mean((1, 3)).astype(np.uint8)
    h, w = img.shape[:2]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-i', '-', '-frames:v', '1', path],
                   input=img.tobytes(), check=True)
    print(f'preview: {path}')


def main():
    import zipfile
    args = sys.argv[1:]
    if '--preview' in args:
        p = args[args.index('--preview') + 1]
        del args[args.index('--preview'):args.index('--preview') + 2]
        preview(p)
    for z in args:
        with zipfile.ZipFile(z) as f:
            hud = mv.edit(f, mv.HUD, fix)
        mv.repack(z, z, {mv.HUD: hud})
        print(f'{MARK}: {z}')


if __name__ == '__main__':
    main()
