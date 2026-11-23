"""The HUD grid: one spacing unit for the whole layout, counted from the screen corners, so a layout can be said out
loud ("pad everything 1 line", "line up with row 4") and mean the same thing on every screen.

Why lines and not pixels: the HUD is laid out in game units, S = k * min(W/1920, H/1080) px per unit
(notes/knowledge/layout.md). On any 16:9-or-wider screen the HUD is always 1080/k units tall, so a spot measured in
units from the bottom-left corner lands in the same place on every such screen; only the width changes with aspect.

  LINE  = 12 units   (11.7 px at 3840x1600 / 66% HUD, 7.9 px at 1080p, 5.3 px at 720p)
  rows    R1, R2 ... counted up from the bottom edge (R1 = the first line)
  columns C1, C2 ... counted in from the left edge (right-side pieces: from the right edge, written C1r ...)
  a bold line every MAJOR lines, labelled

  python -I tools/hud_grid.py table                         # every piece we place, in lines from its corner
  python -I tools/hud_grid.py overlay shot.png out.png      # grid + labelled boxes over a screenshot
  python -I tools/hud_grid.py preview out.png               # same on a blank screen (no game needed)
  python -I tools/hud_grid.py previews <folder>             # 3840x1600, 2560x1440, 1920x1080, 1280x720
  python -I tools/hud_grid.py lines 7 19                    # units -> lines;  units 1.5 -> lines -> units

--screen WxH (default 3840x1600 or the screenshot's size), --scale k (the game's HUD scale, default 0.66),
--no-boxes (grid only). Drawing goes through ffmpeg (no Pillow here).
"""
import os
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINE = 12.0
MAJOR = 4
FONT = 'C\\:/Windows/Fonts/consola.ttf'
SCREENS = [(3840, 1600), (2560, 1440), (1920, 1080), (1280, 720)]

# Every piece we place, measured from its corner in HUD units: (name, layer, anchor, x, y, w, h, note)
# x/y = distance from the anchored side/bottom (or top) edge to the near side of the drawn box.
# layer 'hud' stretches over the screen; 'page' = the 1920x1080 page box (telemetry), with x/y from the page's corner.
# Filled from the staged files (see tools/hud_grid_inventory.json for the raw chain and file:line of each value).
ELEMENTS = [
    # bottom-left: the minimap block (HUDAnnaControl 460x660 scaled 1.25 by the theme's A_Hud) and what sits in it
    ('minimap', 'hud', 'bottom-left', 7, 19, 575, 825),
    ('ViBELiNK tag', 'hud', 'bottom-left', 15.8, 799, 296.9, 31.2),
    ('GPS', 'hud', 'bottom-left', 15.8, 759.9, 318.8, 35.9),
    ('COMMS', 'hud', 'bottom-left', 15.8, 720.9, 318.8, 35.9),
    ('LINK/CHAT', 'hud', 'bottom-left', 15.8, 681.8, 318.6, 35.9),
    ('distance chip', 'hud', 'bottom-left', 15.8, 641.2, 110, 37.5),
    ('chat cards', 'hud', 'bottom-left', 15.8, 569, 398.4, 148.8),
    ('FPS', 'hud', 'bottom-left', 264.8, 813, 65, 13),
    ('radar ring', 'hud', 'bottom-left', 33.1, 55.8, 200.9, 200.9),
    ('car marker', 'hud', 'bottom-left', 259.5, 276.5, 70, 70),
    ('convoy list', 'hud', 'bottom-left', 19.7, 886, 296.9, 162),
    ('pop-up toast', 'hud', 'bottom-left', 341.6, 736.3, 228, 64.8),
    # bottom-right
    ('speedo', 'hud', 'bottom-right', -6.2, 2.8, 345.6, 345.6),
    # top-left
    ('skill feed', 'hud', 'top-left', 80, 36, 300, 247),
    ('event score', 'hud', 'top-left', 7, 284, 192, 62.4),
    ('info feed', 'hud', 'top-left', 7, 352, 300, 105),
    # top-right
    ('car chip', 'hud', 'top-right', 7, 7, 200, 26),
    ('announcement', 'hud', 'top-right', 30, 40, 510, 75),
    ('location banner', 'hud', 'top-right', 7, 58, 400, 100),
    ('minor note', 'hud', 'top-right', 30, 120, 273, 52.5),
    ('major note', 'hud', 'top-right', 30, 200, 525, 60),
]
# shown instead of the HUD (the game hides the HUD while it's open), so not drawn with the rest
TELEMETRY = ('telemetry', 'hud', 'bottom-left', 7.2, 28.7, 575, 825)


def scale(w, h, k):
    return k * min(w / 1920, h / 1080)


def units(w, h, k):
    s = scale(w, h, k)
    return w / s, h / s


def box_px(el, w, h, k):
    """The piece's box in screen pixels (x0, y0, x1, y1), y down."""
    name, layer, anchor, x, y, bw, bh = el[:7]
    s = scale(w, h, k)
    wu, hu = units(w, h, k)
    ox = oy = 0.0
    if layer == 'page':
        ox, oy = (wu - 1920) / 2, (hu - 1080) / 2
        wu, hu = 1920, 1080
    left = x if 'left' in anchor else wu - x - bw
    top = y if 'top' in anchor else hu - y - bh
    return ((ox + left) * s, (oy + top) * s, (ox + left + bw) * s, (oy + top + bh) * s)


def png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        raise SystemExit(f'{path}: not a PNG (save the screenshot as PNG)')
    return struct.unpack('>II', head[16:24])


def esc(t):
    return t.replace('\\', '\\\\').replace(':', '\\:').replace("'", "\\'").replace('%', '\\%')


def filters(w, h, k, boxes=True):
    s = scale(w, h, k)
    step = LINE * s
    f = []
    # grid from the bottom-left corner: thin every line, bold every MAJOR lines
    oy = h % step
    f.append(f'drawgrid=x=0:y={oy:.3f}:w={step:.3f}:h={step:.3f}:t=1:c=0x00E5FF@0.18')
    big = step * MAJOR
    f.append(f'drawgrid=x=0:y={h % big:.3f}:w={big:.3f}:h={big:.3f}:t=1:c=0x00E5FF@0.55')
    fs = max(9, round(min(w, h) / 90))
    n = 1
    while n * LINE * s < h:                       # row labels up the left edge
        if n % MAJOR == 0:
            f.append(f"drawtext=fontfile='{FONT}':text='R{n}':x=3:y={h - n * step - fs - 2:.1f}:fontsize={fs}:fontcolor=0x00E5FF@0.9:"
                     f"box=1:boxcolor=0x000000@0.5")
        n += 1
    n = 1
    while n * LINE * s < w:                       # column labels along the bottom
        if n % MAJOR == 0:
            f.append(f"drawtext=fontfile='{FONT}':text='C{n}':x={n * step + 2:.1f}:y={h - fs - 4}:fontsize={fs}:fontcolor=0x00E5FF@0.9:"
                     f"box=1:boxcolor=0x000000@0.5")
        n += 1
    if boxes:
        for el in ELEMENTS:
            x0, y0, x1, y1 = box_px(el, w, h, k)
            col = '0xFF2BD6' if el[1] == 'hud' else '0xFFB000'
            f.append(f'drawbox=x={x0:.1f}:y={y0:.1f}:w={x1 - x0:.1f}:h={y1 - y0:.1f}:t=2:c={col}@0.9')
            f.append(f"drawtext=fontfile='{FONT}':text='{esc(el[0])}':x={x0 + 4:.1f}:y={y0 + 4:.1f}:fontsize={fs}:"
                     f"fontcolor=white:box=1:boxcolor={col}@0.6")
    return f


def run_ffmpeg(src_args, flt, dst):
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as t:
        t.write(',\n'.join(flt))
        script = t.name
    try:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y'] + src_args +
                           ['-/filter:v', script, '-frames:v', '1', dst], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit('ffmpeg failed:\n' + r.stderr[-2000:])
    finally:
        os.unlink(script)


def lines(u):
    return u / LINE


def table(w, h, k):
    s = scale(w, h, k)
    wu, hu = units(w, h, k)
    print(f'{w}x{h}, HUD {k:g}: 1 line = {LINE:g} units = {LINE * s:.1f} px; screen = {wu / LINE:.1f} x {hu / LINE:.1f} lines')
    print(f'{"piece":<26} {"corner":<13} {"x":>7} {"y":>7} {"w":>7} {"h":>7}   (lines)')
    for el in ELEMENTS:
        name, layer, anchor, x, y, bw, bh = el[:7]
        tag = ' page' if layer == 'page' else ''
        print(f'{name:<26} {anchor + tag:<13} {lines(x):7.2f} {lines(y):7.2f} {lines(bw):7.2f} {lines(bh):7.2f}')


def opts(argv):
    w = h = None
    k = 0.66
    boxes = True
    rest = []
    it = iter(argv)
    for a in it:
        if a == '--screen':
            w, h = (int(v) for v in next(it).lower().split('x'))
        elif a == '--scale':
            k = float(next(it))
        elif a == '--no-boxes':
            boxes = False
        else:
            rest.append(a)
    return w, h, k, boxes, rest


def main():
    w, h, k, boxes, rest = opts(sys.argv[1:])
    cmd = rest[0] if rest else 'table'
    if cmd == 'table':
        table(w or 3840, h or 1600, k)
    elif cmd == 'lines':
        for v in rest[1:]:
            print(f'{v} units = {lines(float(v)):.2f} lines')
    elif cmd == 'units':
        for v in rest[1:]:
            print(f'{v} lines = {float(v) * LINE:g} units')
    elif cmd == 'overlay':
        src, dst = rest[1], rest[2]
        sw, sh = png_size(src)
        run_ffmpeg(['-i', src], filters(w or sw, h or sh, k, boxes), dst)
        print(f'{dst}: grid over {sw}x{sh}')
    elif cmd == 'preview':
        dst = rest[1]
        w, h = w or 3840, h or 1600
        run_ffmpeg(['-f', 'lavfi', '-i', f'color=c=0x1A1D21:s={w}x{h}'], filters(w, h, k, boxes), dst)
        print(f'{dst}: {w}x{h} preview')
    elif cmd == 'previews':
        out = rest[1]
        os.makedirs(out, exist_ok=True)
        for sw, sh in SCREENS:
            dst = os.path.join(out, f'hud_{sw}x{sh}.png')
            run_ffmpeg(['-f', 'lavfi', '-i', f'color=c=0x1A1D21:s={sw}x{sh}'], filters(sw, sh, k, boxes), dst)
            print(dst)
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
