"""Render the VCCC welcome / start-screen video: a slideshow of FH6
screenshots that loops without a visible join and never jitters.

Why it's smooth: every frame is resampled from the full-resolution PNG with
sub-pixel (bilinear) precision, so slow zooms glide instead of stepping a
whole pixel at a time the way ffmpeg's zoompan does. Camera moves run at
constant speed within a group, fades use smoothstep, and the loop point sits
at the darkest moment of the last-to-first group transition, where nobody is
looking for it.

Frames are piped as raw RGB into ffmpeg and come out as near-lossless H.264,
which is what RAD's Bink 2 compressor gets fed (encode_welcome.ps1). The
watermark or badge goes on later, on top of the finished frames.

Usage:
  python -I render_welcome.py <screenshot_dir> <out.mp4> [--scale 0.25] [--seconds N]
"""
import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np

W, H = 3840, 1600
FPS_NUM, FPS_DEN = 60000, 1001
BASE_SECONDS = 54.687967             # the game's own start-screen video length
SLOW = 2.0                           # v3: half speed. v2 ran at 1.0 and felt rushed; shots, fades and moves all take 2x now
TOTAL_SECONDS = BASE_SECONDS * SLOW
MIN_ZOOM = 1.05                      # crops >= 38 px off the top, which is where the FPS counter sits in the screenshots

# Storyboard: groups of screenshot indices, counted in file-name order (so adding or
# renaming screenshots reshuffles all of this). Each group is one continuous camera
# move; shots inside it crossfade quickly, groups dip through near-black.
GROUPS = [
    dict(shots=[45, 47],     zoom=(1.06, 1.15), pan=(-0.6, 0.4)),   # blue Hakosuka, snow
    dict(shots=[7, 9, 8],    zoom=(1.16, 1.06), pan=(0.5, -0.5)),   # purple Z, snow
    dict(shots=[14, 13],     zoom=(1.06, 1.14), pan=(0.4, -0.4)),   # red Mustang
    dict(shots=[22, 23, 24], zoom=(1.15, 1.06), pan=(-0.5, 0.5)),   # night run
    dict(shots=[40, 41, 42], zoom=(1.06, 1.13), pan=(-0.3, 0.6)),   # drift trio
    dict(shots=[57, 58, 56], zoom=(1.15, 1.06), pan=(0.5, -0.4)),   # red Corvette, port
    dict(shots=[33, 35],     zoom=(1.06, 1.14), pan=(-0.4, 0.5)),   # container lot
    dict(shots=[61, 62, 66], zoom=(1.15, 1.06), pan=(0.4, -0.5)),   # S-chassis trio
]
FADE_IN_GROUP = 0.75 * SLOW   # seconds, crossfade between shots of one group
FADE_BETWEEN = 1.6 * SLOW     # seconds, transition between groups (dips through dark)
DIP_DEPTH = 0.72         # brightness at the middle of a group transition = 1 - DIP_DEPTH


def smoothstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def load_png(path, out_w, out_h):
    """Decode a PNG to an RGB uint8 array with ffmpeg. Anything that isn't 3840x1600 gets
    scaled to cover the frame and centre-cropped (older shots come in all sorts of sizes),
    and preview renders are downscaled on the way in."""
    vf = ['-vf', f'scale={out_w}:{out_h}:force_original_aspect_ratio=increase:flags=lanczos,crop={out_w}:{out_h}']
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, *vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(out_h, out_w, 3)


def build_timeline():
    """Shots with [start, end) cut times on a circular timeline. t=0 is the middle
    of the last-to-first transition, i.e. the darkest frame, which is where the
    video loops."""
    n_groups = len(GROUPS)
    gdur = TOTAL_SECONDS / n_groups
    shots = []
    for gi, g in enumerate(GROUPS):
        g0 = gi * gdur
        k = len(g['shots'])
        for si, idx in enumerate(g['shots']):
            shots.append(dict(idx=idx, group=gi, start=g0 + si * gdur / k, end=g0 + (si + 1) * gdur / k,
                              last_in_group=(si == k - 1), first_in_group=(si == 0)))
    # Fades are centred on the cuts, so t=0 already lands mid-transition and the shift is 0.
    # Left in as the knob to turn if that ever stops being true.
    for s in shots:
        s['start'] += 0.0
        s['end'] += 0.0
    return shots, gdur


def camera(gi, t, gdur):
    """Zoom and horizontal pan (output pixels) for group gi at time t. Constant
    speed across the group's whole visible window, fades included, so a shot
    never lurches as it fades in or out."""
    g = GROUPS[gi]
    lo = gi * gdur - FADE_BETWEEN / 2
    hi = (gi + 1) * gdur + FADE_BETWEEN / 2
    p = (t - lo) / (hi - lo)
    z = g['zoom'][0] + (g['zoom'][1] - g['zoom'][0]) * p
    z = max(z, MIN_ZOOM)
    # pan is a fraction (-1..1) of the margin MIN_ZOOM leaves, so it can't run off the edge of the shot
    margin = (1.0 - 1.0 / MIN_ZOOM) / 2.0 * W
    pan = (g['pan'][0] + (g['pan'][1] - g['pan'][0]) * p) * margin * 0.9
    return z, pan


def sample(img, z, pan_px, out_w, out_h, scale):
    """Separable bilinear resample of img (h, w, 3 uint8) for zoom z, centred,
    shifted right by pan_px (output-scale pixels). Returns float32 (out_h, out_w, 3)."""
    ih, iw = img.shape[:2]
    vis_w, vis_h = iw / z, ih / z
    left = (iw - vis_w) / 2 + pan_px * scale
    top = (ih - vis_h) / 2
    xs = left + (np.arange(out_w) + 0.5) * (vis_w / out_w) - 0.5
    ys = top + (np.arange(out_h) + 0.5) * (vis_h / out_h) - 0.5
    x0 = np.clip(np.floor(xs).astype(np.int32), 0, iw - 2); fx = (xs - x0).astype(np.float32)[None, :, None]
    y0 = np.clip(np.floor(ys).astype(np.int32), 0, ih - 2); fy = (ys - y0).astype(np.float32)[:, None, None]
    rows = img[y0].astype(np.float32) * (1 - fy) + img[y0 + 1].astype(np.float32) * fy
    return rows[:, x0] * (1 - fx) + rows[:, x0 + 1] * fx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src_dir')
    ap.add_argument('out')
    ap.add_argument('--scale', type=float, default=1.0, help='render scale (0.25 = quick preview)')
    ap.add_argument('--seconds', type=float, default=None, help='render only the first N seconds')
    ap.add_argument('--storyboard', default=None, help='JSON storyboard (see tools/storyboards); overrides GROUPS')
    args = ap.parse_args()

    if args.storyboard:
        # {"dirs": {"W": "...", "R": "..."}, "groups": [{"shots": ["W:45", ...], "zoom": [a, b], "pan": [a, b]}]}
        # Shots are "<dir key>:<index>" into that folder's PNGs sorted by name (same numbering
        # tools/contact_sheet.py prints), so a storyboard reads like the contact sheet, or
        # "<dir key>:<file name without .png>" for a hand-picked folder. Relative dirs are
        # relative to the repo, so storyboards don't carry anyone's home folder.
        sb = json.load(open(args.storyboard, encoding='utf-8'))
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sb['dirs'] = {k: d if os.path.isabs(d) else os.path.join(repo, d) for k, d in sb['dirs'].items()}
        listing = {k: sorted(f for f in os.listdir(d) if f.lower().endswith('.png')) for k, d in sb['dirs'].items()}
        files, index = [], {}
        GROUPS.clear()
        for g in sb['groups']:
            ids = []
            for ref in g['shots']:
                if ref not in index:
                    key, num = ref.split(':')
                    index[ref] = len(files)
                    name = listing[key][int(num)] if num.isdigit() and not os.path.exists(os.path.join(sb['dirs'][key], num + '.png')) else num + '.png'
                    files.append(os.path.join(sb['dirs'][key], name))
                ids.append(index[ref])
            GROUPS.append(dict(shots=ids, zoom=tuple(g['zoom']), pan=tuple(g['pan'])))
    else:
        files = [os.path.join(args.src_dir, f) for f in sorted(f for f in os.listdir(args.src_dir) if f.lower().endswith('.png'))]
    out_w = int(round(W * args.scale / 2)) * 2
    out_h = int(round(H * args.scale / 2)) * 2
    shots, gdur = build_timeline()
    need = sorted({s['idx'] for s in shots})
    print(f'{len(files)} screenshots, using {len(need)}; output {out_w}x{out_h} @ {FPS_NUM}/{FPS_DEN}', flush=True)
    images = {i: load_png(files[i], out_w, out_h) for i in need}

    total_frames = int(round(TOTAL_SECONDS * FPS_NUM / FPS_DEN))
    if args.seconds:
        total_frames = min(total_frames, int(round(args.seconds * FPS_NUM / FPS_DEN)))
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                            '-s', f'{out_w}x{out_h}', '-r', f'{FPS_NUM}/{FPS_DEN}', '-i', '-',
                            '-c:v', 'libx264', '-preset', 'slow', '-crf', '8' if args.scale >= 1 else '18',
                            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', args.out], stdin=subprocess.PIPE)

    n = len(shots)
    for f in range(total_frames):
        # circular time; t=0 sits at the middle of the transition into group 0
        t = (f * FPS_DEN / FPS_NUM) % TOTAL_SECONDS
        frame = np.zeros((out_h, out_w, 3), np.float32)
        weight_sum = 0.0
        dip = 1.0
        for i, s in enumerate(shots):
            prev_s, next_s = shots[i - 1], shots[(i + 1) % n]
            fin = FADE_BETWEEN if s['first_in_group'] else FADE_IN_GROUP
            fout = FADE_BETWEEN if s['last_in_group'] else FADE_IN_GROUP
            a, b = s['start'], s['end']
            # also try t +/- TOTAL, or the fades that straddle the loop point get missed
            for tt in (t, t - TOTAL_SECONDS, t + TOTAL_SECONDS):
                if not (a - fin / 2 <= tt < b + fout / 2):
                    continue
                w_in = smoothstep((tt - (a - fin / 2)) / fin)
                w_out = 1.0 - smoothstep((tt - (b - fout / 2)) / fout)
                w = min(w_in, w_out)
                if w <= 0:
                    continue
                z, pan = camera(s['group'], tt, gdur)
                frame += w * sample(images[s['idx']], z, pan, out_w, out_h, args.scale)
                weight_sum += w
                # dip through dark around group transitions
                if s['first_in_group'] and tt < a + fin / 2:
                    u = (tt - (a - fin / 2)) / fin
                    dip = min(dip, 1.0 - DIP_DEPTH * math.sin(math.pi * min(max(u, 0), 1)))
                if s['last_in_group'] and tt >= b - fout / 2:
                    u = (tt - (b - fout / 2)) / fout
                    dip = min(dip, 1.0 - DIP_DEPTH * math.sin(math.pi * min(max(u, 0), 1)))
        if weight_sum > 0:
            frame *= dip / weight_sum
        enc.stdin.write(np.clip(frame + 0.5, 0, 255).astype(np.uint8).tobytes())
        if f % 120 == 0:
            print(f'frame {f}/{total_frames}', flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit('ffmpeg failed')
    print(f'done: {args.out}', flush=True)


if __name__ == '__main__':
    main()
