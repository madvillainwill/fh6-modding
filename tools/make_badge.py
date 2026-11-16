"""Static corner badge for the welcome video: the club mascot lounging on a
little smoked-glass plaque with a neon "vibecheck" sign on it (hot-pink
script, white-hot tube core, soft glow).

The plaque is exactly as wide as she is and sits over her lower body, so she
looks tucked in behind it. Everything is drawn at 4x and scaled down once at
the end (premultiplied lanczos); at badge size that's the difference between
smooth script and a staircase.

Output is a straight-alpha RGBA PNG sized for a 3840x1600 frame. --layers also
writes the base and the sign as separate PNGs on the same canvas, which is
what badge_fx.py animates.

Usage: python -I make_badge.py <mascot.png> <out.png> [--crop w:h:x:y] [--box 200]
                               [--font C:/Windows/Fonts/segoescb.ttf] [--text vibecheck]
"""
import argparse
import subprocess

import numpy as np
from scipy import ndimage

S = 4                                     # supersampling: draw at 4x, scale down once at the end
PINK = np.array([255, 40, 150]) / 255.0
HOT = np.array([255, 120, 200]) / 255.0
CORE = np.array([255, 236, 248]) / 255.0
CYAN = np.array([40, 230, 255]) / 255.0


def run(args, data=None):
    return subprocess.run(args, input=data, check=True, capture_output=True).stdout


def load_rgba(path, vf):
    # size after crop/scale: ffprobe a lavfi movie= source, which wants / slashes and escaped colons
    dims = run(['ffprobe', '-v', 'error', '-f', 'lavfi', '-i',
                f"movie='{path.replace(chr(92), '/').replace(':', chr(92) + ':')}',{vf}",
                '-show_entries', 'stream=width,height', '-of', 'csv=p=0']).decode().strip().split(',')
    w, h = int(dims[0]), int(dims[1])
    raw = run(['ffmpeg', '-v', 'error', '-i', path, '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'])
    return np.frombuffer(raw, np.uint8).reshape(h, w, 4).astype(np.float32) / 255.0


def text_mask(font, text, target_w, max_h):
    """Text as an alpha mask, trimmed tight and scaled to target_w wide (no taller
    than max_h). drawtext renders it huge first so the trim and the scale stay clean."""
    big_w, big_h, fs = 4000, 900, 520
    ff = font.replace('\\', '/').replace(':', '\\:')
    raw = run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'color=c=black:s={big_w}x{big_h}', '-frames:v', '1',
               '-vf', f"drawtext=fontfile='{ff}':text='{text}':fontsize={fs}:fontcolor=white:x=(w-tw)/2:y=(h-th)/2",
               '-f', 'rawvideo', '-pix_fmt', 'gray', '-'])
    m = np.frombuffer(raw, np.uint8).reshape(big_h, big_w).astype(np.float32) / 255.0
    ys, xs = np.nonzero(m > 0.02)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    scale = min(target_w / m.shape[1], max_h / m.shape[0])
    return np.clip(ndimage.zoom(m, scale, order=1), 0, 1)


def over(dst, rgb, a, x, y):
    """Straight-alpha src-over with the top-left at (x, y). rgb is (h,w,3) or (3,), a is (h,w)."""
    h, w = a.shape
    d = dst[y:y + h, x:x + w]
    sa = a[..., None]
    da = d[..., 3:4]
    oa = sa + da * (1 - sa)
    src = np.broadcast_to(rgb, (h, w, 3))
    out = (src * sa + d[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    dst[y:y + h, x:x + w] = np.concatenate([np.where(oa > 0, out, 0), oa], axis=-1)


def rounded_rect(w, h, r):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    cx = np.clip(xx, r, w - r)
    cy = np.clip(yy, r, h - r)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    return np.clip(r - d + 0.5, 0, 1), d           # coverage, distance to the inner rounded core


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mascot')
    ap.add_argument('out')
    ap.add_argument('--crop', default='')
    ap.add_argument('--box', type=int, default=200)
    ap.add_argument('--font', default='C:/Windows/Fonts/segoescb.ttf')
    ap.add_argument('--text', default='vibecheck')
    ap.add_argument('--layers', default='', help='also write <prefix>_base.png and <prefix>_neon.png (same canvas) for animation')
    ap.add_argument('--glow', type=float, default=0.55, help='neon glow strength (lower = less bleed into the letters)')
    ap.add_argument('--text-width', type=float, default=0.86, help='sign width as a fraction of the plaque')
    args = ap.parse_args()

    vf = (f'crop={args.crop},' if args.crop else '') + \
         f'scale={args.box * S}:{args.box * S}:force_original_aspect_ratio=decrease:flags=lanczos'
    girl = load_rgba(args.mascot, vf)
    gh, gw = girl.shape[:2]

    pad = 14 * S                      # room for glow around the plaque
    bw, bh = gw, 38 * S               # plaque as long as she is wide
    tuck = 20 * S                     # how much of her hides behind the plaque (4x px)
    cw = bw + 2 * pad
    ch = pad + gh + bh - tuck + pad // 2
    canvas = np.zeros((ch, cw, 4), np.float32)
    bx, by = pad, pad + gh - tuck

    # soft contact shadow where she rests
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    d = ((xx - (bx + bw * 0.5)) / (bw * 0.48)) ** 2 + ((yy - by) / (5.0 * S)) ** 2
    over(canvas, np.zeros(3), np.clip(1 - d, 0, 1) ** 1.6 * 0.5, 0, 0)

    # mascot
    over(canvas, girl[..., :3], girl[..., 3], bx, pad)

    # plaque: smoked glass, rounded, with an outer glow
    cov, dist = rounded_rect(bw, bh, 9.0 * S)
    glow_src = np.zeros((ch, cw), np.float32)
    glow_src[by:by + bh, bx:bx + bw] = cov
    glow = ndimage.gaussian_filter(glow_src, 6 * S) * 0.55
    grad = np.clip((xx - bx) / bw, 0, 1)[..., None]
    over(canvas, PINK * (1 - grad) + CYAN * grad, np.clip(glow - glow_src, 0, 1), 0, 0)
    t = (np.mgrid[0:bh, 0:bw][0] / (bh - 1)).astype(np.float32)[..., None]
    glass = np.array([28, 18, 40]) / 255.0 * (1 - t) + np.array([10, 6, 16]) / 255.0 * t
    over(canvas, glass, cov * 0.94, bx, by)
    # thin neon outline (pink -> cyan)
    edge = np.clip(1.6 * S - np.abs(dist - (9.0 * S - 1.0 * S)), 0, 1) * cov
    eg = np.clip(np.mgrid[0:bh, 0:bw][1] / (bw - 1), 0, 1)[..., None]
    over(canvas, PINK * (1 - eg) + CYAN * eg, edge * 0.95, bx, by)

    base = canvas.copy()   # snapshot before the sign goes on, so badge_fx.py can flicker it separately

    # neon "vibecheck" sign inside the plaque
    m = text_mask(args.font, args.text, bw * args.text_width, bh * 0.80)
    mh, mw = m.shape
    tx, ty = bx + (bw - mw) // 2, by + (bh - mh) // 2 + int(1 * S)
    layer = np.zeros((ch, cw), np.float32)
    layer[ty:ty + mh, tx:tx + mw] = m
    # keep the glow off the strokes or it washes the letters out: haze and halo, masked by the letters
    haze = ndimage.gaussian_filter(layer, 3.5 * S)
    halo = ndimage.gaussian_filter(layer, 1.0 * S)
    outside = np.clip(1 - layer * 1.5, 0, 1)
    g = args.glow
    # tube: pink rim with a white-hot centre line
    core = ndimage.grey_erosion(layer, size=(int(0.5 * S) * 2 + 1,) * 2)
    neon = np.zeros_like(canvas)
    for target in (canvas, neon):
        over(target, PINK, np.clip(haze * 2.2 * g, 0, 0.7 * g + 0.15) * outside, 0, 0)
        over(target, HOT, np.clip(halo * 2.0 * g, 0, 0.9) * outside, 0, 0)
        over(target, PINK, layer, 0, 0)
        over(target, CORE, np.clip(core * 1.25, 0, 1), 0, 0)

    def save(img, path):
        big = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{cw}x{ch}', '-i', '-',
             '-vf', f'premultiply=inplace=1,scale={cw // S}:{ch // S}:flags=lanczos,unpremultiply=inplace=1',
             '-frames:v', '1', path], big.tobytes())

    save(canvas, args.out)
    if args.layers:
        save(base, args.layers + '_base.png')
        save(neon, args.layers + '_neon.png')
    # plaque geometry at 1x; this is what badge_fx.py --plaque wants
    print(f'badge {cw // S}x{ch // S} -> {args.out} (mascot {gw // S}x{gh // S}, plaque {bw // S}x{bh // S} '
          f'at {bx // S},{by // S}; mascot top {pad // S})')


if __name__ == '__main__':
    main()
