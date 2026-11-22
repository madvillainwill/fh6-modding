"""HUD car, render-safe rebuild (refuses to run twice). In game the first car drew a thin diagonal line right across
the screen through the car: the game's renderer mangled something in that Canvas (a stroked outline Path and the
headlight beams at negative coordinates). This version has no strokes and no negative coordinates: a Grid instead of
a Canvas, the outline is a black silhouette (the body polygon, a touch bigger) drawn behind the body, and everything is
shifted into a 26 x 68 box with the car in the middle (beams on top, same padding below so the car stays centred on the
glow). Same look otherwise.

python -I tools/make_hud_car_v2.py <zip> [<zip> ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402
import make_hud_car as car  # noqa: E402

MARK = 'vibeLiNK car v2'
DX, DY = 2, 14          # shift: tyres reach x -1.6, beams reach y -13
W, H = 26, 68           # 22 + 2*2 wide; 40 + 2*14 tall, car centred
BEAMS = [[(4.6, 1.6), (8.2, 1.6), (10.4, -13), (1.4, -13)], [(13.8, 1.6), (17.4, 1.6), (20.6, -13), (11.6, -13)]]


def poly(pts, fill, extra=''):
    d = 'M' + ' L'.join(f'{x + DX:g},{y + DY:g}' for x, y in pts) + ' Z'
    return f'                        <Path Data="{d}" Fill="{fill}"/>{extra}'


def rect(x, y, w, h, r, fill):
    return (f'                        <Rectangle HorizontalAlignment="Left" VerticalAlignment="Top" Margin="{x + DX:g},{y + DY:g},0,0" '
            f'Width="{w:g}" Height="{h:g}" RadiusX="{r:g}" RadiusY="{r:g}" Fill="{fill}"/>')


def block():
    cx, cy = 11, 20
    sil = [(cx + (x - cx) * 1.075, cy + (y - cy) * 1.04) for x, y in car.BODY]    # ~0.7 unit black edge all round
    out = [f'                    <Grid Width="{W}" Height="{H}" HorizontalAlignment="Center" VerticalAlignment="Center" IsHitTestVisible="False"> <!-- {MARK}: top-down sports car, filled shapes only -->']
    out += [poly(b, '#26FFF4C8') for b in BEAMS]
    for s in car.SHAPES[:4]:                                   # tyres under the silhouette
        out.append(rect(*s[1:7]))
    out.append(poly(sil, car.EDGE))
    for s in car.SHAPES[4:]:
        out.append(rect(*s[1:7]) if s[0] == 'rect' else poly(s[1], s[2]))
    out.append('                    </Grid>')
    return '\n'.join(out) + '\n'


def fix(t):
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        raise SystemExit('already applied')
    a = t.find('<Canvas Width="22" Height="40" HorizontalAlignment="Center" VerticalAlignment="Center"> <!-- vibeLiNK car')
    if a < 0 or t.count('<Canvas Width="22" Height="40"') != 1:
        raise SystemExit('car canvas not found once')
    a = t.rindex('\n', 0, a) + 1
    b = t.index('</Canvas>\n', a) + len('</Canvas>\n')
    return (t[:a] + block() + t[b:]).replace('\n', nl)


def main():
    import zipfile
    for z in sys.argv[1:]:
        with zipfile.ZipFile(z) as f:
            hud = mv.edit(f, mv.HUD, fix)
        mv.repack(z, z, {mv.HUD: hud})
        print(f'{MARK}: {z}')


if __name__ == '__main__':
    main()
