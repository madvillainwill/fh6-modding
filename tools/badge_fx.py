"""Animated corner layer for the welcome video: the static badge plus
particle effects, composited onto the 4K master by ffmpeg.

Layers, back to front:
  0. aura         - soft pink glow hugging her silhouette, breathing (v4)
  1. neon embers  - soft pink/cyan glows drifting up from the plaque, behind her
  2. badge base   - mascot + plaque + outline (static)
  3. neon sign    - the "vibecheck" sign, with an occasional real-tube flicker
  4. glitter      - four-point star glints twinkling around the plaque

Everything is a pure function of time on the loop (t mod TOTAL), and every
particle repeats a whole number of times per loop, so the effect loops as
seamlessly as the video. Seeded, so renders are reproducible.

Usage:
  python -I badge_fx.py <master.mp4> <out.mp4> --base base.png --neon neon.png
         [--plaque x,y,w,h] [--preview-seconds N] [--crf 10]
"""
import argparse
import math
import subprocess

import numpy as np

W, H = 3840, 1600
FPS_NUM, FPS_DEN = 60000, 1001
BASE = 54.687967
SLOW = 2                            # must match render_welcome.py's SLOW (loop length = BASE * SLOW)
TOTAL = BASE * SLOW                 # particles and flickers keep the same rate per second at any SLOW
MARGIN_R, MARGIN_B = 10, 4          # badge offset from the frame corner (same as the static encode)
# Animated layer, flush with the frame's bottom-right corner. It must reach the frame edges:
# a layer that stops short (old 330x360 box) slices glints with a hard line inside the picture.
LAYER_W, LAYER_H = 340, 364

PINK = np.array([255, 40, 150], np.float32) / 255
HOT = np.array([255, 120, 200], np.float32) / 255
CYAN = np.array([60, 232, 255], np.float32) / 255
WHITE = np.array([255, 250, 255], np.float32) / 255

# v4 ("more intense"): v3 values in comments
N_EMBERS, N_GLINTS = 30, 30           # 14, 16
EMBER_ALPHA, EMBER_R = 1.0, (2.4, 2.6)  # 0.85, (1.8, 1.6): radius = a + b * seed
EMBER_RISE = (80, 170)                # (60, 120): rise = a + b * seed
GLINT_SIZE = (7.0, 8.0)               # (5.0, 5.0)
AURA_SIGMA, AURA_LO, AURA_HI = 7.0, 0.30, 0.80   # new: glow around her, opacity breathes LO..HI
AURA_CYCLES = 55 * SLOW // 2          # whole number per loop -> ~0.5 Hz at any SLOW


def blur(a, sigma):
    """Separable gaussian blur of a 2-D array (numpy only)."""
    r = int(3 * sigma)
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma * sigma)).astype(np.float32)
    k /= k.sum()
    a = np.pad(a, r)
    a = np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 1, a)
    return np.apply_along_axis(lambda v: np.convolve(v, k, 'valid'), 0, a)


def load_rgba(path):
    dims = subprocess.run(['ffprobe', '-v', 'error', '-i', path, '-show_entries', 'stream=width,height', '-of', 'csv=p=0'],
                          check=True, capture_output=True, text=True).stdout.strip().split(',')
    w, h = int(dims[0]), int(dims[1])
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 4).astype(np.float32) / 255


def over(dst, rgb, a):
    """Straight-alpha src-over into dst (whole layer). rgb (h,w,3) or (3,), a (h,w)."""
    sa = np.clip(a, 0, 1)[..., None]
    da = dst[..., 3:4]
    oa = sa + da * (1 - sa)
    src = np.broadcast_to(rgb, dst[..., :3].shape)
    dst[..., :3] = np.where(oa > 0, (src * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6), 0)
    dst[..., 3:4] = oa


def add_glow(acc_rgb, acc_a, cx, cy, radius, color, alpha, yy, xx):
    """Additive soft dot into accumulators (used for embers)."""
    x0, x1 = int(max(cx - 4 * radius, 0)), int(min(cx + 4 * radius + 1, acc_a.shape[1]))
    y0, y1 = int(max(cy - 4 * radius, 0)), int(min(cy + 4 * radius + 1, acc_a.shape[0]))
    if x0 >= x1 or y0 >= y1:
        return
    d2 = (xx[y0:y1, x0:x1] - cx) ** 2 + (yy[y0:y1, x0:x1] - cy) ** 2
    g = np.exp(-d2 / (2 * radius * radius)) * alpha
    acc_rgb[y0:y1, x0:x1] += g[..., None] * color
    acc_a[y0:y1, x0:x1] += g


def add_star(acc_rgb, acc_a, cx, cy, size, color, alpha, yy, xx):
    """Four-point glint: a bright core plus thin horizontal and vertical rays."""
    r = int(size * 1.1) + 2
    x0, x1 = int(max(cx - r, 0)), int(min(cx + r + 1, acc_a.shape[1]))
    y0, y1 = int(max(cy - r, 0)), int(min(cy + r + 1, acc_a.shape[0]))
    if x0 >= x1 or y0 >= y1:
        return
    dx = xx[y0:y1, x0:x1] - cx
    dy = yy[y0:y1, x0:x1] - cy
    core = np.exp(-(dx * dx + dy * dy) / (2 * (0.9 ** 2)))
    ray_h = np.exp(-(dy * dy) / (2 * 0.45 ** 2)) * np.clip(1 - np.abs(dx) / size, 0, 1) ** 2
    ray_v = np.exp(-(dx * dx) / (2 * 0.45 ** 2)) * np.clip(1 - np.abs(dy) / size, 0, 1) ** 2
    halo = np.exp(-(dx * dx + dy * dy) / (2 * (size * 0.35) ** 2)) * 0.35
    g = np.clip(core + 0.85 * (ray_h + ray_v) + halo, 0, 1.5) * alpha
    white_mix = np.clip(core, 0, 1)[..., None]
    acc_rgb[y0:y1, x0:x1] += g[..., None] * (color * (1 - white_mix) + WHITE * white_mix)
    acc_a[y0:y1, x0:x1] += g


def flicker(t):
    """Neon sign intensity: steady with a faint hum, plus two real-tube stutters per loop."""
    v = 1.0 + 0.02 * math.sin(2 * math.pi * 7.0 * t) * math.sin(2 * math.pi * 0.37 * t)
    for t0 in [s + BASE * i for i in range(SLOW) for s in (12.30, 39.70)]:
        u = t - t0
        if 0 <= u < 0.62:
            # (start, end, level) steps: dim, flash, dim, catch, settle
            for a, b, lvl in ((0.00, 0.06, 0.25), (0.06, 0.11, 0.95), (0.11, 0.22, 0.12),
                              (0.22, 0.27, 0.80), (0.27, 0.33, 0.30), (0.33, 0.62, None)):
                if a <= u < b:
                    if lvl is None:                     # ease back up to full
                        return 0.30 + 0.70 * (u - a) / (b - a)
                    return lvl
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('master')
    ap.add_argument('out')
    ap.add_argument('--base', required=True)
    ap.add_argument('--neon', required=True)
    ap.add_argument('--plaque', default='14,121,200,38', help='plaque x,y,w,h inside the badge (1x), as printed by make_badge.py')
    ap.add_argument('--preview-seconds', type=float, default=None)
    ap.add_argument('--start-seconds', type=float, default=0.0, help='preview only: loop time of the first frame')
    ap.add_argument('--crf', default='10')
    args = ap.parse_args()

    base = load_rgba(args.base)
    neon = load_rgba(args.neon)
    bh_, bw_ = base.shape[:2]
    # place the badge at the bottom-right of the animated layer
    ox, oy = LAYER_W - MARGIN_R - bw_, LAYER_H - MARGIN_B - bh_
    px, py, pw, ph = (int(v) for v in args.plaque.split(','))
    px, py = px + ox, py + oy                       # plaque in layer coordinates
    yy, xx = np.mgrid[0:LAYER_H, 0:LAYER_W].astype(np.float32)

    rng = np.random.default_rng(20261114)
    # embers: each repeats k times per loop (whole number -> seamless); visible for part of each cycle
    embers = []
    for i in range(N_EMBERS):
        k = int(rng.integers(9, 15)) * SLOW
        embers.append(dict(k=k, phase=rng.random(), life=rng.uniform(0.6, 0.9),
                           seeds=rng.random((k, 6))))
    # glints: short twinkles around the plaque and along its neon edge
    glints = []
    for i in range(N_GLINTS):
        k = int(rng.integers(14, 24)) * SLOW
        glints.append(dict(k=k, phase=rng.random(), life=rng.uniform(0.22, 0.36),
                           seeds=rng.random((k, 5))))
    colors = [PINK, HOT, CYAN]

    # aura: her silhouette (badge alpha above the plaque), blurred, in layer coordinates
    sil = base[..., 3].copy()
    sil[py - oy:, :] = 0                            # not the plaque: it has its own neon edge
    aura_full = np.zeros((LAYER_H, LAYER_W), np.float32)
    aura_full[oy:oy + bh_, ox:ox + bw_] = sil
    aura_a = np.clip(blur(aura_full, AURA_SIGMA) * 2.2, 0, 1)
    aura_rgb = np.broadcast_to(PINK * 0.6 + HOT * 0.4, (LAYER_H, LAYER_W, 3))

    total_frames = int(round(TOTAL * FPS_NUM / FPS_DEN))
    if args.preview_seconds:
        total_frames = min(total_frames, int(round(args.preview_seconds * FPS_NUM / FPS_DEN)))
    x_pos = W - LAYER_W
    y_pos = H - LAYER_H
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-i', args.master,
                            '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{LAYER_W}x{LAYER_H}', '-r', f'{FPS_NUM}/{FPS_DEN}', '-i', '-',
                            '-filter_complex', f'[0:v][1:v]overlay={x_pos}:{y_pos}:format=auto,format=yuv420p[v]',
                            '-map', '[v]', '-frames:v', str(total_frames),
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', args.crf, '-r', f'{FPS_NUM}/{FPS_DEN}', args.out],
                           stdin=subprocess.PIPE)

    for f in range(total_frames):
        t = (args.start_seconds + f * FPS_DEN / FPS_NUM) % TOTAL
        layer = np.zeros((LAYER_H, LAYER_W, 4), np.float32)

        # 0. aura (behind everything): breathes, and flares with the sign's flicker
        breath = 0.5 - 0.5 * math.cos(2 * math.pi * AURA_CYCLES * t / TOTAL)
        over(layer, aura_rgb, aura_a * (AURA_LO + (AURA_HI - AURA_LO) * breath) * min(flicker(t), 1.0))

        # 1. embers (behind her): rise from the plaque top, sway, fade in and out
        acc = np.zeros((LAYER_H, LAYER_W, 3), np.float32)
        acc_a = np.zeros((LAYER_H, LAYER_W), np.float32)
        for e in embers:
            period = TOTAL / e['k']
            c = (t / period + e['phase']) % e['k']
            cycle, u = int(c), c - int(c)
            if u > e['life']:
                continue
            s = e['seeds'][cycle]
            p = u / e['life']                                   # 0..1 through this ember's life
            x0 = px + 8 + s[0] * (pw - 16)
            rise = EMBER_RISE[0] + s[1] * EMBER_RISE[1]
            cx = x0 + math.sin(p * math.pi * (1.2 + s[2]) + s[3] * 6.28) * (6 + 8 * s[4])
            cy = py - 2 - p * rise
            fade = math.sin(math.pi * p) ** 1.5
            add_glow(acc, acc_a, cx, cy, EMBER_R[0] + EMBER_R[1] * s[5], colors[int(s[2] * 3) % 3], EMBER_ALPHA * fade, yy, xx)
        a = np.clip(acc_a, 0, 1)
        over(layer, np.where(acc_a[..., None] > 0, acc / np.maximum(acc_a[..., None], 1e-6), 0), a)

        # 2. badge base, 3. flickering neon sign
        sub = layer[oy:oy + bh_, ox:ox + bw_]
        over(sub, base[..., :3], base[..., 3])
        over(sub, neon[..., :3], neon[..., 3] * min(flicker(t), 1.0))

        # 4. glitter glints (in front): around the plaque and on its outline
        acc = np.zeros((LAYER_H, LAYER_W, 3), np.float32)
        acc_a = np.zeros((LAYER_H, LAYER_W), np.float32)
        for g in glints:
            period = TOTAL / g['k']
            c = (t / period + g['phase']) % g['k']
            cycle, u = int(c), c - int(c)
            if u > g['life']:
                continue
            s = g['seeds'][cycle]
            p = u / g['life']
            env = math.sin(math.pi * p) ** 2
            # spot: on the plaque outline (60%) or floating just around it (40%)
            if s[0] < 0.6:
                side = s[1] * (2 * pw + 2 * ph)
                if side < pw:
                    cx, cy = px + side, py
                elif side < pw + ph:
                    cx, cy = px + pw, py + (side - pw)
                elif side < 2 * pw + ph:
                    cx, cy = px + (side - pw - ph), py + ph
                else:
                    cx, cy = px, py + (side - 2 * pw - ph)
            else:
                cx = px - 10 + s[1] * (pw + 20)
                cy = py - 34 + s[2] * (ph + 40)    # lowest centre stays ~5 px inside the frame
            size = GLINT_SIZE[0] + GLINT_SIZE[1] * s[3]
            add_star(acc, acc_a, cx, cy, size, colors[int(s[4] * 3) % 3], env, yy, xx)
        a = np.clip(acc_a, 0, 1)
        over(layer, np.where(acc_a[..., None] > 0, acc / np.maximum(acc_a[..., None], 1e-6), 0), a)

        enc.stdin.write((np.clip(layer, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        if f % 300 == 0:
            print(f'fx frame {f}/{total_frames}', flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit('ffmpeg failed')
    print(f'done: {args.out}')


if __name__ == '__main__':
    main()
