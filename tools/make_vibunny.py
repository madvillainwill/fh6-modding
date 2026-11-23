"""VIBUNNY, the club mascot, as 16-bit sprites for the installer windows: each of the user's poses is cut out,
shrunk to sprite size, held to a limited palette snapped to the Mega Drive's 9-bit colours (8 levels a channel),
lightly ordered-dithered and given a hard dark outline so she reads on any background. Animations are made from the
pictures themselves before the shrink (ears turned about their base, eyelids closed), so every frame is the same
art through the same palette: no redrawing, no flicker.

The poses are the user's own mascot art: the outputs stay local (scripts/vibunny/ is gitignored).
Where each pose's eyes and ears are lives in tools/vibunny_poses.json (sprite-pixel coordinates).

    python -I tools/make_vibunny.py --src <folder with the poses> [--only kneel sit] [--preview work/vibunny]
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'scripts', 'vibunny')
OUTLINE = (12, 8, 20)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.5


def load_rgba(path):
    w, h = [int(v) for v in subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path],
                                           capture_output=True, text=True, check=True).stdout.strip().split(',')[:2]]
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 4).astype(np.float64)


def save_rgba(a, path):
    h, w = a.shape[:2]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (w, h), '-i', '-', '-frames:v', '1', path],
                   input=np.clip(a, 0, 255).astype(np.uint8).tobytes(), check=True)


def trim(a, pad=2):
    ys, xs = np.where(a[..., 3] > 24)
    y0, y1 = max(0, ys.min() - pad), min(a.shape[0], ys.max() + pad + 1)
    x0, x1 = max(0, xs.min() - pad), min(a.shape[1], xs.max() + pad + 1)
    return a[y0:y1, x0:x1].copy()


def shrink(a, h):
    """Area-average down to h rows (premultiplied, so the edges don't go grey): exact box sums from an integral image."""
    H, W = a.shape[:2]
    w = max(1, int(round(W * h / H)))
    al = a[..., 3:4] / 255.0
    pm = np.concatenate([a[..., :3] * al, al], axis=2)
    I = np.zeros((H + 1, W + 1, 4)); I[1:, 1:] = pm.cumsum(0).cumsum(1)
    yi = np.round(np.arange(h + 1) * H / h).astype(int)
    xi = np.round(np.arange(w + 1) * W / w).astype(int)
    y0, y1 = yi[:-1], np.maximum(yi[1:], yi[:-1] + 1).clip(0, H)
    x0, x1 = xi[:-1], np.maximum(xi[1:], xi[:-1] + 1).clip(0, W)
    s = I[y1][:, x1] - I[y0][:, x1] - I[y1][:, x0] + I[y0][:, x0]
    out = s / ((y1 - y0)[:, None] * (x1 - x0)[None, :])[..., None]
    al = out[..., 3:4]
    rgb = np.where(al > 1e-6, out[..., :3] / np.maximum(al, 1e-6), 0)
    return np.concatenate([rgb, al * 255], axis=2)


def palette_of(a, n):
    """Median cut over the opaque pixels, each colour snapped to the 9-bit grid (8 levels a channel)."""
    px = a[a[..., 3] > 128][:, :3]
    boxes = [px]
    while len(boxes) < n:
        i = max(range(len(boxes)), key=lambda k: (boxes[k].max(0) - boxes[k].min(0)).max() * len(boxes[k]) ** 0.5 if len(boxes[k]) > 1 else -1)
        b = boxes.pop(i)
        if len(b) < 2:
            boxes.append(b)
            break
        ch = (b.max(0) - b.min(0)).argmax()
        b = b[b[:, ch].argsort()]
        boxes += [b[:len(b) // 2], b[len(b) // 2:]]
    pal = np.array([np.round(b.mean(0) / 255 * 7) * 255 / 7 for b in boxes if len(b)])
    return np.unique(pal.round(), axis=0)


def quantize(a, pal, dither=10.0):
    h, w = a.shape[:2]
    rgb = a[..., :3] + BAYER[np.arange(h)[:, None] % 4, np.arange(w)[None, :] % 4][..., None] * dither
    d = ((rgb[:, :, None, :] - pal[None, None]) ** 2).sum(-1)
    out = pal[d.argmin(-1)]
    alpha = np.where(a[..., 3] > 110, 255.0, 0.0)
    return np.concatenate([out, alpha[..., None]], axis=2)


def outline(a, col=OUTLINE):
    """A 1-pixel hard outline outside the silhouette (8-neighbour); the sprite grows a pixel each side for it."""
    h, w = a.shape[:2]
    out = np.zeros((h + 2, w + 2, 4)); out[1:-1, 1:-1] = a
    solid = out[..., 3] > 0
    grow = np.zeros_like(solid)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            grow |= np.roll(np.roll(solid, dy, 0), dx, 1)
    out[grow & ~solid] = list(col) + [255]
    return out


def rotate_full(a, mask, pivot, deg):
    """Turn the masked pixels about the pivot (x, y) by deg (positive = clockwise on screen); what they leave
    behind goes see-through and the turned part lands over the rest. Inverse mapping, bilinear."""
    h, w = mask.shape
    src = a.copy(); src[~mask] = 0
    base = a.copy(); base[mask] = 0
    t = np.deg2rad(deg); c, s = np.cos(t), np.sin(t)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    dx, dy = xx - pivot[0], yy - pivot[1]
    sx = c * dx + s * dy + pivot[0]; sy = -s * dx + c * dy + pivot[1]
    x0 = np.floor(sx).astype(int); y0 = np.floor(sy).astype(int); fx = sx - x0; fy = sy - y0
    ok = (x0 >= 0) & (y0 >= 0) & (x0 < w - 1) & (y0 < h - 1)
    x0c = x0.clip(0, w - 2); y0c = y0.clip(0, h - 2)
    al = src[..., 3:4] / 255.0
    pm = np.concatenate([src[..., :3] * al, al], axis=2)
    samp = (pm[y0c, x0c] * ((1 - fx) * (1 - fy))[..., None] + pm[y0c, x0c + 1] * (fx * (1 - fy))[..., None] +
            pm[y0c + 1, x0c] * ((1 - fx) * fy)[..., None] + pm[y0c + 1, x0c + 1] * (fx * fy)[..., None])
    samp[~ok] = 0
    sa = samp[..., 3:4]
    rgb = np.where(sa > 1e-6, samp[..., :3] / np.maximum(sa, 1e-6), 0)
    ba = base[..., 3:4] / 255.0
    outa = sa + ba * (1 - sa)
    outc = np.where(outa > 1e-6, (rgb * sa + base[..., :3] * ba * (1 - sa)) / np.maximum(outa, 1e-6), 0)
    return np.concatenate([outc, outa * 255], axis=2)


def rotate_region(a, mask, pivot, deg):
    """rotate_full on a window round the pivot only (an ear is a small part of a big picture)."""
    if abs(deg) < 1e-3 or not mask.any():
        return a
    ys, xs = np.where(mask)
    r = int(np.ceil(np.sqrt(((xs - pivot[0]) ** 2 + (ys - pivot[1]) ** 2).max()))) + 3
    h, w = mask.shape
    x0, x1 = max(0, int(pivot[0]) - r), min(w, int(pivot[0]) + r + 1)
    y0, y1 = max(0, int(pivot[1]) - r), min(h, int(pivot[1]) + r + 1)
    out = a.copy()
    out[y0:y1, x0:x1] = rotate_full(a[y0:y1, x0:x1], mask[y0:y1, x0:x1], (pivot[0] - x0, pivot[1] - y0), deg)
    return out


def _flood(free, seeds):
    """Pixels of `free` reachable from the seeds (4-neighbour)."""
    h, w = free.shape
    seen = np.zeros((h, w), bool)
    stack = [(y, x) for (y, x) in seeds if 0 <= y < h and 0 <= x < w and free[y, x]]
    for y, x in stack:
        seen[y, x] = True
    while stack:
        y, x = stack.pop()
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < h and 0 <= nx < w and free[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                stack.append((ny, nx))
    return seen


def ear_mask(a, box):
    """The ear inside its box: the biggest connected patch of dark satin (not teal hair, not skin), with the
    light sheen it encloses filled in and a pixel of edge grown on, so the whole ear moves and nothing else does."""
    h, w = a.shape[:2]
    x0, y0 = max(0, int(round(box[0]))), max(0, int(round(box[1])))
    x1, y1 = min(w, int(round(box[2]))), min(h, int(round(box[3])))
    sub = a[y0:y1, x0:x1]
    r, g, b, al = sub[..., 0], sub[..., 1], sub[..., 2], sub[..., 3]
    teal = (g > r + 25) & (b > r + 25)
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    dark = (al > 60) & ~teal & (lum < 120)
    # the biggest dark patch
    lab = np.zeros(dark.shape, int); best, best_n = 0, 0; k = 0
    for y, x in zip(*np.where(dark)):
        if lab[y, x]:
            continue
        k += 1
        comp = _flood(dark & (lab == 0), [(y, x)])
        lab[comp] = k
        n = comp.sum()
        if n > best_n:
            best, best_n = k, n
    ear = lab == best
    # grow it through everything satin-coloured it touches (the sheen runs right out to the edge on some ears):
    # drawn, not teal, not skin (skin is much redder than it is blue; the satin's highlights are grey-pink)
    earish = (al > 8) & ~teal & ~((r - b > 45) & (r > 150))
    ys, xs = np.where(ear)
    ear = _flood(earish, list(zip(ys.tolist(), xs.tolist()))) | ear
    # fill what it encloses, then grow a couple of pixels for the soft edge
    outside = _flood(~ear, [(0, i) for i in range(ear.shape[1])] + [(ear.shape[0] - 1, i) for i in range(ear.shape[1])] +
                     [(i, 0) for i in range(ear.shape[0])] + [(i, ear.shape[1] - 1) for i in range(ear.shape[0])])
    ear = ear | (~outside & (al > 8) & ~teal)
    for _ in range(2):
        g2 = ear.copy()
        g2[1:] |= ear[:-1]; g2[:-1] |= ear[1:]; g2[:, 1:] |= ear[:, :-1]; g2[:, :-1] |= ear[:, 1:]
        ear = g2 & (al > 8) & ~teal
    m = np.zeros((h, w), bool)
    m[y0:y1, x0:x1] = ear
    return m


def close_eye(a, cx, cy, rx, ry):
    """Shut an eye at full size: the eye goes skin (shaded from the cheek just under it, column by column) and a
    dark curved lash line with a little flick at the outer corner sits where the lids meet."""
    h, w = a.shape[:2]
    pad = int(max(rx, ry) * 3)
    X0, X1, Y0, Y1 = max(0, int(cx) - pad), min(w, int(cx) + pad), max(0, int(cy) - pad), min(h, int(cy) + pad)
    out = a.copy()
    sub = out[Y0:Y1, X0:X1]
    yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float64)
    inside = ((xx - cx) / (rx * 1.2)) ** 2 + ((yy - cy) / (ry * 1.28)) ** 2 <= 1
    yb0, yb1 = int(min(h - 1, cy + ry * 1.7)), int(min(h, cy + ry * 2.5))
    band = a[yb0:yb1, X0:X1, :3]
    skin = np.median(band.reshape(-1, 3), axis=0) if band.size else np.array([235, 180, 150.0])
    col = band.mean(0) if band.size else np.tile(skin, (X1 - X0, 1))
    for c in range(3):
        fill = np.where(np.abs(col[:, c] - skin[c]) < 40, col[:, c], skin[c])[None, :].repeat(Y1 - Y0, 0)
        sub[..., c] = np.where(inside, fill * (0.97 + 0.03 * (yy - cy) / max(ry, 1)), sub[..., c])
    sub[..., 3] = np.where(inside, 255, sub[..., 3])
    t = np.linspace(0.06, 0.94, 160) * np.pi
    px = cx - rx * 1.05 * np.cos(t); py = cy + ry * 0.12 + ry * 0.42 * np.sin(t)
    thick = ry * (0.18 + 0.14 * np.sin(t))
    lash = np.zeros(inside.shape, bool)
    for x, y, th in zip(px, py, thick):
        lash |= (xx - x) ** 2 + (yy - y) ** 2 <= th ** 2
    for f in np.linspace(0, 1, 30):   # the flick at the outer corner
        x = cx + rx * (1.05 + 0.32 * f); y = cy + ry * 0.12 - ry * 0.34 * f
        lash |= (xx - x) ** 2 + (yy - y) ** 2 <= (ry * 0.13) ** 2
    sub[lash, 0] = 38; sub[lash, 1] = 18; sub[lash, 2] = 26; sub[lash, 3] = 255
    out[Y0:Y1, X0:X1] = sub
    return out


def sprite(a, height, pal=None, colours=40, art=False):
    s = shrink(a, height)
    if art:   # smooth, like the car pictures: just the shrink, soft edges kept
        return s, np.zeros((1, 3))
    if pal is None:
        pal = palette_of(s, colours)
    return outline(quantize(s, pal)), pal


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def timeline(t):
    """What a pose does at t (seconds) in its 4 s loop: (sway, flop, wink, blink). A little ear sway all the time,
    a wink, the floppy ear flopping over and springing back, a quick blink before it all starts again."""
    sway = 3.0 * np.sin(2 * np.pi * t / 2.0)
    flop = 0.0
    if 2.2 <= t < 2.5:
        flop = 32 * ease((t - 2.2) / 0.3)
    elif 2.5 <= t < 2.95:
        flop = 32 + 4 * np.sin(2 * np.pi * (t - 2.5) / 0.45)
    elif 2.95 <= t < 3.6:
        k = (t - 2.95) / 0.65
        flop = 32 * (1 - ease(k)) - 8 * np.sin(np.pi * k) * (1 - k)
    wink = 1 if 1.25 <= t < 1.85 else 0
    blink = 1 if 3.75 <= t < 3.87 else 0
    return sway, flop, wink, blink


def build(pose, spec, src, fps, loop, preview):
    img = trim(load_rgba(os.path.join(src, spec['file'])))
    H0 = img.shape[0]
    # room round her so a swinging ear never runs off the canvas; every frame is cropped to the same box at the end
    P = int(0.18 * max(img.shape[:2]))
    img = np.pad(img, ((P, P), (P, P), (0, 0)))
    H, W = img.shape[:2]
    h = int(round(spec['height'] * H / H0)); w = max(1, int(round(W * h / H)))
    kx, ky = W / w, H / h
    sp = P / ky   # the padding, in sprite pixels: the pose file's coordinates are on the unpadded sprite

    def full(sx, sy):   # sprite pixel (with its 1-px outline, unpadded) -> full-size padded picture
        return (sx + sp - 1 + 0.5) * kx - 0.5, (sy + sp - 1 + 0.5) * ky - 0.5
    ears = []
    for e in spec.get('ears', []):
        x0, y0 = full(e['box'][0], e['box'][1]); x1, y1 = full(e['box'][2], e['box'][3])
        ears.append((ear_mask(img, (x0, y0, x1 + kx, y1 + ky)), full(*e['pivot']), e.get('flop', 0)))
    eyes = [(full(e[0], e[1]), e[2] * kx, e[3] * ky) for e in spec.get('eyes', [])]
    art = bool(spec.get('art'))
    base, pal = sprite(img, h, art=art)
    d = os.path.join(OUT, pose)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    n = int(round(loop * fps))
    frames = []
    for i in range(n):
        t = i / fps
        sway, flop, wink, blink = timeline(t)
        a = img
        for k, (m, pv, fl) in enumerate(ears):
            a = rotate_region(a, m, pv, flop * fl + sway * (1 if k % 2 == 0 else -0.7))
        for j, ((cx, cy), rx, ry) in enumerate(eyes):
            if blink or (wink and j == spec.get('wink', 0)):
                a = close_eye(a, cx, cy, rx, ry)
        fr, _ = sprite(a, h, pal, art=art)
        frames.append(fr)
    # one box round every frame (and the still), so they all line up
    solid = base[..., 3] > 0
    for fr in frames:
        solid |= fr[..., 3] > 0
    ys, xs = np.where(solid)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    base = base[y0:y1, x0:x1]
    for i, fr in enumerate(frames):
        save_rgba(fr[y0:y1, x0:x1], os.path.join(d, '%03d.png' % i))
    save_rgba(base, os.path.join(OUT, '%s.png' % pose))
    json.dump({'frames': n, 'fps': fps, 'w': int(base.shape[1]), 'h': int(base.shape[0])}, open(os.path.join(d, 'meta.json'), 'w'))
    if preview:
        os.makedirs(preview, exist_ok=True)
        fc = ('color=c=0x08060E:s=%dx%d[bg];[bg][0]overlay=shortest=1,scale=iw*3:ih*3:flags=neighbor,split[a][b];'
              '[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none') % (base.shape[1], base.shape[0])
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(fps), '-i', os.path.join(d, '%03d.png'),
                        '-filter_complex', fc, '-loop', '0', os.path.join(preview, '%s.gif' % pose)], check=True)
    print('built', pose, n, 'frames', base.shape[1], 'x', base.shape[0], len(pal), 'colours')


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--src', required=True)
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--fps', type=int, default=12)
    ap.add_argument('--loop', type=float, default=4.0)
    ap.add_argument('--preview', help='also write a looping GIF of each pose here (on black, 3x)')
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    poses = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vibunny_poses.json'), encoding='utf-8'))
    for name, p in poses.items():
        if name.startswith('_') or (a.only and name not in a.only):
            continue
        if 'base' in p:   # the same pose at another size: its coordinates scale with it
            b = poses[p['base']]; k = p['height'] / b['height']
            p = dict(b, height=p['height'], art=p.get('art', False),
                     eyes=[[v * k for v in e] for e in b.get('eyes', [])],
                     ears=[dict(e, box=[v * k for v in e['box']], pivot=[v * k for v in e['pivot']]) for e in b.get('ears', [])])
        build(name, p, a.src, a.fps, a.loop, a.preview)
    return 0


if __name__ == '__main__':
    sys.exit(main())
