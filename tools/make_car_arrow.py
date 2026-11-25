"""VCCC-CarArrow: the minimap/pause-map player arrow, redrawn. Default: the bold chevron folded like paper (--shape chevron_fold)
that the game tints per player group; everyone's arrow uses the same sprite. The other shapes: chevron3d (the old
tall shaded one), chevron (flat), dart, arrow (wide and white) and car (top-down).

The arrow is atlas slot (5,0) of the map icon sheet (MapIncludeSharedResources:
atlas_4x4 = 8x4 slots, whatever the name says; mapincludeatlaslocations:
pos_local_player x=5 y=0). That's a 128x128 cell in the 1024x512 sheet and 256x256
in the 2048x1024 hires sheet. The sheets are BC7 (swatchbin format 6), so only that
cell's 4x4 blocks get re-encoded (tools/bc7.py, mode 5 or 6, whichever lands closer)
and every other block stays byte-identical. No round trip of the whole sheet
through a lossy encoder.

The car shape keeps the stock arrow's colour scheme: white body (the game tints it with
the arrow colour), black outline, black wheels, and see-through windows so it still
reads as a car when tinted black. The nose points up, which is
the car's heading; TransformIconOrientation does the turning.

--preview DIR writes car_<size>.png there (needs ffmpeg): the re-encoded cell decoded
again and tinted white, black and neon pink over a map-ish green.

python -I tools/make_car_arrow.py [--shape chevron_v9|chevron_wide|chevron_fold|chevron_bold|chevron3d|chevron|dart|arrow|car] [--preview work/cararrow]
"""
import os
import struct
import subprocess
import sys
import zipfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bc7  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = game_path.media('UI', 'Textures')
ENTRY = 'icons/MapIcons/ForteMapIconSheet.swatchbin'
SHEETS = [  # (stock zip, mod output path relative to the mod folder, cell size)
    (os.path.join(TEX, 'data_bound', 'Horizon_Map.zip'),
     r'mediapc\UI\Textures\data_bound\Horizon_Map\icons\MapIcons\ForteMapIconSheet.swatchbin', 128),
    (os.path.join(TEX, 'hires', 'data_bound', 'Horizon_Map.zip'),
     r'mediapc\UI\Textures\hires\data_bound\Horizon_Map\icons\MapIcons\ForteMapIconSheet.swatchbin', 256),
]
SLOT = (5, 0)
MOD = os.path.join(ROOT, 'mods', 'VCCC-Minimap')   # ships with the minimap, so the arrow always matches the map it's on
SS = 4   # supersampling per axis, then box-filtered down: cheap antialiasing for the shapes


def sd_round_rect(x, y, cx, cy, hw, hh, r):
    """Signed distance to a rounded rectangle, negative inside. Everything is in 0..1 cell units."""
    qx, qy = np.abs(x - cx) - (hw - r), np.abs(y - cy) - (hh - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def sd_trapezoid(x, y, cy, hh, top_hw, bot_hw, r):
    # same for a vertical trapezoid centred on x=0.5: half-height hh, half-width top_hw at
    # the top and bot_hw at the bottom, corners rounded by r
    t = np.clip((y - (cy - hh)) / (2 * hh), 0, 1)
    hw = top_hw + (bot_hw - top_hw) * t
    qx, qy = np.abs(x - 0.5) - hw + r, np.abs(y - cy) - hh + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def sd_polygon(x, y, pts):
    """Signed distance to a closed polygon (negative inside), cell units."""
    d = np.full(x.shape, np.inf)
    inside = np.zeros(x.shape, bool)
    n = len(pts)
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        wx, wy = x - ax, y - ay
        h = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, np.hypot(wx - ex * h, wy - ey * h))
        cross = ((ay > y) != (by > y)) & (x < ax + (y - ay) * ex / np.where(ey == 0, 1e-9, ey))
        inside ^= cross
    return np.where(inside, -d, d)


def finish(rgb, a, size):
    # box-filter down (premultiplied), then un-premultiply
    pm = rgb * a[..., None]
    pm = pm.reshape(size, SS, size, SS, 3).mean((1, 3))
    al = a.reshape(size, SS, size, SS).mean((1, 3))
    col = np.where(al[..., None] > 0, pm / np.maximum(al[..., None], 1e-6), 0)
    out = np.zeros((size, size, 4), np.uint8)
    out[..., :3] = np.clip(np.round(col), 0, 255)
    out[..., 3] = np.clip(np.round(al * 255), 0, 255)
    # Transparent pixels go black. A BC7 block fits its endpoints to all 16 pixels, so stray
    # colour hiding under alpha 0 would drag the visible edge pixels off.
    out[out[..., 3] == 0, :3] = 0
    return out


def draw_arrow(size):
    """A sharp navigation arrow, nose up: white fill (the game tints it), black outline."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    arrow = sd_polygon(x, y, [(0.5, 0.10), (0.80, 0.86), (0.5, 0.69), (0.20, 0.86)])
    rgb = np.zeros((n, n, 3))
    a = (arrow < 0.05).astype(float)                 # outline + fill
    rgb[arrow < 0] = 255                             # fill
    return finish(rgb, a, size)


def draw_chevron(size):
    """A thin ^ chevron, nose up: two slim strokes meeting in a sharp point, white at the tip fading to silver at the
    arm ends, hairline black edge. Crisp like the convoy snake line."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    tip, tail = 0.08, 0.86
    chev = sd_polygon(x, y, [(0.5, tip), (0.78, tail - 0.02), (0.70, tail + 0.03), (0.5, 0.36), (0.30, tail + 0.03), (0.22, tail - 0.02)])
    t = np.clip((y - tip) / (tail - tip), 0, 1)[..., None]
    white, silver = np.array([255.0, 255.0, 255.0]), np.array([150.0, 156.0, 164.0])
    rgb = np.zeros((n, n, 3))
    fill = chev < 0
    rgb[fill] = (white * (1 - t) + silver * t)[fill]
    a = (chev < 0.016).astype(float)                 # hairline black edge + fill
    return finish(rgb, a, size)


def draw_chevron3d(size):
    """The chevron with a bit of depth: lit left face, shaded right face, a bright spine down the middle, hairline
    black edge and a soft shadow down-right, all inside the cell. The game multiplies it by the tint, so every
    colour (white you, violet group, amber convoy, black strangers) gets the same shading."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    pts = [(0.5, 0.10), (0.78, 0.80), (0.69, 0.86), (0.5, 0.40), (0.31, 0.86), (0.22, 0.80)]
    chev = sd_polygon(x, y, pts)
    shadow = sd_polygon(x - 0.025, y - 0.04, pts)
    rgb = np.zeros((n, n, 3))
    a = np.zeros((n, n))
    sh = np.clip(1 - np.maximum(shadow, 0) / 0.035, 0, 1) * 0.45          # soft edge
    a = np.maximum(a, sh)
    edge = chev < 0.014
    a[edge] = 1.0                                                         # body + hairline edge (black)
    body = chev < 0
    left = x < 0.5
    lit, shade = 255.0, 215.0   # shaded side ~85% (~60% read grey): reads white, keeps a hint of depth
    t = np.clip((y - 0.10) / 0.76, 0, 1)                                  # a touch darker toward the tail
    rgb[body & left] = (lit - 25 * t[body & left])[:, None]
    rgb[body & ~left] = (shade - 25 * t[body & ~left])[:, None]
    spine = body & (np.abs(x - 0.5) < 0.012) & (y < 0.42)
    rgb[spine] = 255.0
    return finish(rgb, a, size)


CHEV_BOLD = [(0.5, 0.24), (0.90, 0.62), (0.78, 0.74), (0.5, 0.52), (0.22, 0.74), (0.10, 0.62)]


def draw_chevron_bold(size):
    """A proper chunky chevron: squat (half as tall as it's wide), fat arms about a quarter of the width, a notch at
    the back. Same shading trick as chevron3d (lit left face, shaded right face, bright spine, hairline black edge,
    soft drop shadow) so every tint still reads. The thin caret looked like a giant ^ at minimap size."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    chev = sd_polygon(x, y, CHEV_BOLD)
    shadow = sd_polygon(x - 0.025, y - 0.04, CHEV_BOLD)
    rgb = np.zeros((n, n, 3))
    a = np.clip(1 - np.maximum(shadow, 0) / 0.035, 0, 1) * 0.45          # soft shadow
    a[chev < 0.014] = 1.0                                                 # body + hairline edge (black)
    body = chev < 0
    left = x < 0.5
    t = np.clip((y - 0.24) / 0.50, 0, 1)                                  # a touch darker toward the back
    rgb[body & left] = (255.0 - 25 * t[body & left])[:, None]
    rgb[body & ~left] = (215.0 - 25 * t[body & ~left])[:, None]
    rgb[body & (np.abs(x - 0.5) < 0.012) & (y < 0.52)] = 255.0           # spine from the tip to the notch
    return finish(rgb, a, size)

def draw_chevron_fold(size):
    """The bold chevron folded like paper so it reads 3D at minimap size: the left arm catches the light (bright,
    fading a little toward its outer end), the right arm sits in shade, a crisp bright spine runs down the fold, plus
    the hairline black edge and soft drop shadow. The tint multiplies it, so amber / violet / grey all keep the fold."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    chev = sd_polygon(x, y, CHEV_BOLD)
    shadow = sd_polygon(x - 0.03, y - 0.05, CHEV_BOLD)
    rgb = np.zeros((n, n, 3))
    a = np.clip(1 - np.maximum(shadow, 0) / 0.04, 0, 1) * 0.55          # a slightly deeper shadow than bold
    a[chev < 0.014] = 1.0
    body = chev < 0
    left = x < 0.5
    out = np.abs(x - 0.5) / 0.5                                          # 0 at the fold, 1 at the arm tips
    rgb[body & left] = (255.0 - 40 * out[body & left])[:, None]          # lit face
    rgb[body & ~left] = (150.0 - 30 * out[body & ~left])[:, None]        # shaded face
    rgb[body & (np.abs(x - 0.5) < 0.016) & (y < 0.54)] = 255.0           # the fold line
    return finish(rgb, a, size)


CHEV_NAVI = [(0.5, 0.12), (0.91, 0.68), (0.75, 0.84), (0.5, 0.57), (0.25, 0.84), (0.09, 0.68)]
CHEV_V9 = [(0.5, 0.20), (0.88, 0.72), (0.76, 0.82), (0.5, 0.46), (0.24, 0.82), (0.12, 0.72)]   # 11-25: a touch less thin, steeper, symmetrical
CHEV_WIDE = [(0.5, 0.30), (0.96, 0.64), (0.86, 0.71), (0.5, 0.45), (0.14, 0.71), (0.04, 0.64)]


def draw_chevron_v9(size):
    """The chevron everyone shares (11-25): CHEV_V9's steeper, slightly thicker arms with the folded shading (lit left face,
    shaded right face, fold line, black hairline edge, drop shadow). The HUD marker and the radar draw the same outline."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    chev = sd_polygon(x, y, CHEV_V9)
    shadow = sd_polygon(x - 0.03, y - 0.045, CHEV_V9)
    rgb = np.zeros((n, n, 3))
    a = np.clip(1 - np.maximum(shadow, 0) / 0.04, 0, 1) * 0.55
    a[chev < 0.014] = 1.0
    body = chev < 0
    left = x < 0.5
    out = np.abs(x - 0.5) / 0.5
    rgb[body & left] = (255.0 - 40 * out[body & left])[:, None]
    rgb[body & ~left] = (150.0 - 30 * out[body & ~left])[:, None]
    rgb[body & (np.abs(x - 0.5) < 0.014) & (y < 0.47)] = 255.0
    return finish(rgb, a, size)


def draw_chevron_wide(size):
    """chevron_fold, wider and with thinner arms (11-25): a convoy in a line still reads as separate arrows when an
    estate zooms the map out. Same lit / shaded faces, fold line, black hairline edge and drop shadow."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    chev = sd_polygon(x, y, CHEV_WIDE)
    shadow = sd_polygon(x - 0.03, y - 0.045, CHEV_WIDE)
    rgb = np.zeros((n, n, 3))
    a = np.clip(1 - np.maximum(shadow, 0) / 0.04, 0, 1) * 0.55
    a[chev < 0.014] = 1.0
    body = chev < 0
    left = x < 0.5
    out = np.abs(x - 0.5) / 0.5
    rgb[body & left] = (255.0 - 40 * out[body & left])[:, None]
    rgb[body & ~left] = (150.0 - 30 * out[body & ~left])[:, None]
    rgb[body & (np.abs(x - 0.5) < 0.014) & (y < 0.46)] = 255.0
    return finish(rgb, a, size)



def draw_chevron_navi(size):
    """Bold navigation chevron for other players: a little taller than chevron_bold so it reads less flat under the
    tilted camera, a thick black outline so it holds against the map picture, the paper fold (lit left face, shaded
    right face, bright crease) and a soft drop shadow. White fill: the game tints it violet / mint."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    chev = sd_polygon(x, y, CHEV_NAVI)
    shadow = sd_polygon(x - 0.03, y - 0.05, CHEV_NAVI)
    rgb = np.zeros((n, n, 3))
    a = np.clip(1 - np.maximum(shadow, 0) / 0.045, 0, 1) * 0.6           # soft shadow
    a[chev < 0.04] = 1.0                                                 # thick black outline + body
    body = chev < 0
    left = x < 0.5
    out = np.abs(x - 0.5) / 0.5
    rgb[body & left] = (255.0 - 30 * out[body & left])[:, None]          # lit face
    rgb[body & ~left] = (175.0 - 25 * out[body & ~left])[:, None]        # shaded face
    rgb[body & (np.abs(x - 0.5) < 0.018) & (y < 0.57)] = 255.0           # crease
    rim = body & (chev > -0.025)                                         # thin bright rim just inside the outline
    rgb[rim] = np.maximum(rgb[rim], 235.0)
    return finish(rgb, a, size)


def draw_dart(size):
    """A thin dart, nose up: white at the tip fading to dark silver at the tail, thin black outline.
    Easy to read heading at a glance. The game multiplies it by the tint, so a white tint
    keeps the fade (friends) and the see-through black tint (you) stays dark."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    tip, tail = 0.06, 0.92
    dart = sd_polygon(x, y, [(0.5, tip), (0.655, tail), (0.5, 0.78), (0.345, tail)])
    t = np.clip((y - tip) / (tail - tip), 0, 1)[..., None]
    white, silver = np.array([255.0, 255.0, 255.0]), np.array([104.0, 110.0, 118.0])
    rgb = np.zeros((n, n, 3))
    fill = dart < 0
    rgb[fill] = (white * (1 - t) + silver * t)[fill]
    a = (dart < 0.024).astype(float)                 # thin black outline + fill
    return finish(rgb, a, size)


def draw(size):
    """The car as a size x size RGBA cell, nose up, drawn SS times bigger and averaged down."""
    n = size * SS
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n
    rgb = np.zeros((n, n, 3))
    a = np.zeros((n, n))

    def put(mask, colour, alpha=1.0):
        nonlocal rgb, a
        m = mask.astype(float) * alpha
        rgb = rgb * (1 - m[..., None]) + np.array(colour, float)[None, None] * m[..., None]
        a = a * (1 - m) + m

    def window(mask, alpha):
        # see-through glass: dark, and the map shows through (so it reads even when tinted black)
        nonlocal rgb, a
        m = mask.astype(float)
        rgb = rgb * (1 - m[..., None])
        a = a * (1 - m) + alpha * m

    outline = 0.024
    # sports-car plan: tapered nose, wider rear haunches, cabin in the middle
    nose = sd_trapezoid(x, y, 0.30, 0.15, 0.112, 0.150, 0.075)
    rear = sd_round_rect(x, y, 0.5, 0.61, 0.158, 0.275, 0.09)
    body = np.minimum(nose, rear)
    # painter's order: wheels first so the body covers their inner halves, then outline, body, glass
    for wy, wx_off in ((0.32, 0.150), (0.72, 0.158)):                          # wheels poking out
        for wx in (0.5 - wx_off, 0.5 + wx_off):
            put(sd_round_rect(x, y, wx, wy, 0.042, 0.072, 0.026) < 0, (0, 0, 0))
    put(body < outline, (0, 0, 0))                                             # outline
    put(body < 0, (255, 255, 255))                                             # body
    window(sd_trapezoid(x, y, 0.42, 0.058, 0.100, 0.124, 0.022) < 0, 0.30)    # windshield
    window(sd_trapezoid(x, y, 0.725, 0.036, 0.118, 0.100, 0.016) < 0, 0.30)   # rear window
    return finish(rgb, a, size)


def splice(sheet, cell, size):
    """Re-encode only the slot's blocks. The sheet has no mip chain (exactly header + W*H
    bytes) and stores 16-byte blocks row-major after the 140-byte header.
    Returns (new sheet, worst per-channel error out of 255)."""
    W, H = struct.unpack_from('<II', sheet, 76)
    if sheet[:4] != b'burG' or sheet[0x5B] != 6 or len(sheet) != 140 + W * H:
        raise SystemExit('icon sheet is not the expected 1 byte/pixel BC7 swatchbin')
    if W // 8 != size:
        raise SystemExit(f'sheet {W}x{H}: slot size {W // 8} != {size}')
    out = bytearray(sheet)
    bw = W // 4
    x0, y0 = SLOT[0] * size, SLOT[1] * size
    worst = 0
    for by in range(size // 4):
        for bx in range(size // 4):
            blk = cell[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4]
            enc = bc7.encode_best(blk)
            worst = max(worst, int(np.abs(bc7.decode_block(enc).astype(int) - blk).max()))
            o = 140 + (((y0 // 4) + by) * bw + (x0 // 4) + bx) * 16
            out[o:o + 16] = enc
    return bytes(out), worst


def main():
    prev = sys.argv[sys.argv.index('--preview') + 1] if '--preview' in sys.argv else None
    shape = sys.argv[sys.argv.index('--shape') + 1] if '--shape' in sys.argv else 'chevron_v9'
    drawer = {'chevron_v9': draw_chevron_v9, 'chevron_wide': draw_chevron_wide, 'chevron_navi': draw_chevron_navi, 'chevron_fold': draw_chevron_fold, 'chevron_bold': draw_chevron_bold, 'chevron3d': draw_chevron3d, 'chevron': draw_chevron, 'dart': draw_dart, 'arrow': draw_arrow, 'car': draw}[shape]
    for zpath, rel, size in SHEETS:
        stock = zipfile.ZipFile(zpath).read(ENTRY)
        if '--colour' not in sys.argv:
            # the rest of the sheet's icons in greyscale (VCCC-MapIcons-Mono does every other map icon file)
            stock = stock[:140] + b''.join(bc7.grey_block(stock[i:i + 16]) for i in range(140, len(stock), 16))
        cell = drawer(size)
        data, worst = splice(stock, cell, size)
        # changed blocks across the whole sheet; only the cell's can differ, so this says how many of those really moved
        changed = sum(1 for i in range(140, len(data), 16) if data[i:i + 16] != stock[i:i + 16])
        dst = os.path.join(MOD, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data)
        print(f'{rel}: {size}x{size} cell, {changed} of {(size // 4) ** 2} blocks re-encoded, max BC7 error {worst}/255')
        if prev:
            import swatch_view
            x0 = SLOT[0] * size
            dec = swatch_view.decode_region(data, x0, 0, size, size)
            # tinted previews: white (as stored), black (VCCC-Minimap), neon pink
            tiles = []
            for tint in ((255, 255, 255), (0, 0, 0), (255, 43, 214)):
                t = dec.astype(float)
                t[..., :3] = t[..., :3] * np.array(tint) / 255
                bg = np.empty_like(t[..., :3]); bg[:] = (120, 140, 110)       # map-ish green
                al = t[..., 3:4] / 255
                tiles.append((t[..., :3] * al + bg * (1 - al)).astype(np.uint8))
            img = np.concatenate(tiles, 1)
            h, w = img.shape[:2]
            png = os.path.join(prev, f'car_{size}.png')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-i', '-',
                            '-vf', f'scale={w * (512 // size)}:{h * (512 // size)}:flags=neighbor', '-frames:v', '1', png],
                           input=img.tobytes(), check=True)
            print('preview', png)


if __name__ == '__main__':
    main()
