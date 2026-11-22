"""GPS chip dishes, take two: a proper 3/4 satellite dish drawn as filled shapes (our own drawing): a crescent bowl
with its darker inside showing, a feed horn on a centre arm and two struts, a short neck and base. Bowl and feed tilt
toward the sky, the mount stays level. Same colours per layer as before (red / yellow / green / violet). Filled
polygons in a Grid only (no strokes, no Canvas: the stroked-path-in-Canvas route drew a stray line in game).
Run after make_sat_dish.py. Refuses to run twice.

python -I tools/make_sat_dish2.py [zip ...]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'sat dish 2'
# light (inside / feed) and main colour per layer, from the old gradient presets
COLOURS = {'Violet': ('#FFE4D6FF', '#FFA66BFF'), 'Red': ('#FFFF9A9A', '#FFFF2A2A'),
           'Yellow': ('#FFFFF3B0', '#FFFFC83D'), 'Green': ('#FFC9F7DA', '#FF3BE07A')}
RIM_Y, DEPTH, LIP, HALF = 4.6, 4.0, 1.3, 6.0     # bowl: rim height, how deep, inner curve depth, half width
FOCUS = (8.0, 1.0)


def pts(fn, n=12):
    return [(8 - HALF + 2 * HALF * i / n, fn(8 - HALF + 2 * HALF * i / n)) for i in range(n + 1)]


def curve(depth, sign=1):
    return lambda x: RIM_Y + sign * depth * (1 - ((x - 8) / HALF) ** 2)


def path(points):
    return 'M ' + ' L '.join(f'{x:.2f},{y:.2f}' for x, y in points) + ' Z'


def bar(x1, y1, x2, y2, w):
    import math
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    return path([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)])


SHAPES = {
    # crescent: the inner (top) curve left to right, then the outer (bottom) curve back
    'bowl': path(pts(curve(LIP)) + list(reversed(pts(curve(DEPTH))))),
    # the dish's inside: rim ellipse top half over the inner curve
    'inside': path(pts(curve(LIP, -1)) + list(reversed(pts(curve(LIP))))),
    'arm': bar(8, RIM_Y + LIP, FOCUS[0], FOCUS[1] + 0.8, 0.8),
    'strutL': bar(8 - HALF + 1.2, RIM_Y, FOCUS[0] - 0.4, FOCUS[1] + 0.9, 0.6),
    'strutR': bar(8 + HALF - 1.2, RIM_Y, FOCUS[0] + 0.4, FOCUS[1] + 0.9, 0.6),
    'feed': path([(FOCUS[0] - 1.1, FOCUS[1] - 0.6), (FOCUS[0] + 1.1, FOCUS[1] - 0.6), (FOCUS[0] + 0.7, FOCUS[1] + 1.1), (FOCUS[0] - 0.7, FOCUS[1] + 1.1)]),
    'neck': path([(7.3, 8.2), (8.7, 8.2), (8.7, 10.6), (7.3, 10.6)]),
    'base': path([(4.8, 10.5), (11.2, 10.5), (11.6, 11.8), (4.4, 11.8)]),
}


def dish(colour, ind):
    light, main = COLOURS[colour]
    p = lambda shape, fill, op='': f'{ind}    <Path Data="{SHAPES[shape]}" Fill="{fill}"{op} Width="16" Height="12" Stretch="None"/>\n'
    return (f'{ind}<Grid Width="16" Height="12" HorizontalAlignment="Left" VerticalAlignment="Top" RenderTransformOrigin="0.5,0.7"> <!-- {MARK} -->\n'
            f'{ind}    <Grid.RenderTransform><RotateTransform Angle="-35"/></Grid.RenderTransform>\n'
            + p('inside', main, ' Opacity="0.45"') + p('bowl', main) + p('arm', light) + p('strutL', light) + p('strutR', light) + p('feed', light)
            + f'{ind}</Grid>\n'
            + p('neck', main).replace(ind + '    ', ind) + p('base', main).replace(ind + '    ', ind))


OLD = re.compile(r'(?P<ind>[ \t]*)<Grid Width="16" Height="9" VerticalAlignment="Top" RenderTransformOrigin="0\.5,0\.75">\r?\n'
                 r'(?:.*\r?\n){5}?'
                 r'(?:[ \t]*<local:FZMaterial[^\n]*Preset_Dish(?P<c>\w+)[^\n]*\r?\n)?', re.M)


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    start = re.compile(r'([ \t]*)<Grid Width="16" Height="9" VerticalAlignment="Top" RenderTransformOrigin="0\.5,0\.75">')
    out, pos, n = [], 0, 0
    for m in start.finditer(t):
        if m.start() < pos:
            continue
        end_marker = 'Width="7" Height="1.2" Margin="0,10.8,0,0"/>'
        e = t.index(end_marker, m.start()) + len(end_marker)
        e = t.index('\n', e) + 1
        blk = t[m.start():e]
        c = re.search(r'VCCC_Preset_Dish(\w+)', blk).group(1)
        out.append(t[pos:m.start()])
        out.append(dish(c, m.group(1)).replace('\n', nl))
        pos = e
        n += 1
    out.append(t[pos:])
    if n != 15:
        raise SystemExit(f'expected 15 dish drawings (5 icons x 3 layers), found {n}')
    return ''.join(out)


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: 3/4 satellite dishes in the GPS chip row')


if __name__ == '__main__':
    main()
