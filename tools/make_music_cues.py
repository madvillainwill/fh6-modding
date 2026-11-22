"""Beat cues for an installer song, so the Retro window's ViBECHECK can dance to it: every synth note bounces one
letter (low notes on the left, high on the right, like a keyboard) and every kick drum makes the whole logo jump.
Also stores where the song should start (the window fades it in from there).

    python -I tools/make_music_cues.py scripts/music_retro.mp3 --start 43.8 [--out scripts/music_retro.json]

The song and its cues are local (gitignored). Needs ffmpeg + numpy.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

SR = 22050
N = 1024
HOP = 256


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def spectrogram(x):
    frames = 1 + (len(x) - N) // HOP
    idx = np.arange(N)[None, :] + HOP * np.arange(frames)[:, None]
    out = np.empty((frames, N // 2 + 1), np.float32)
    w = np.hanning(N).astype(np.float32)
    for a in range(0, frames, 4096):          # in chunks, so a 5-minute song doesn't need gigabytes
        out[a:a + 4096] = np.abs(np.fft.rfft(x[idx[a:a + 4096]] * w, axis=1))
    return out


def peaks(curve, min_gap, k):
    """Local maxima above a running median + k * running spread (about a second either side)."""
    win = int(SR / HOP)
    pad = np.pad(curve, win, mode='edge')
    med = np.array([np.median(pad[i:i + 2 * win]) for i in range(len(curve))])
    spread = np.array([np.median(np.abs(pad[i:i + 2 * win] - med[i])) for i in range(len(curve))]) + 1e-6
    gap = max(1, int(min_gap * SR / HOP))
    out, last = [], -gap
    for i in range(1, len(curve) - 1):
        if curve[i] >= curve[i - 1] and curve[i] > curve[i + 1] and curve[i] > med[i] + k * spread[i] and i - last >= gap:
            out.append(i)
            last = i
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('song')
    ap.add_argument('--start', type=float, default=0.0, help='seconds into the song where the window starts it (fading in)')
    ap.add_argument('--letters', type=int, default=9)
    ap.add_argument('--out')
    a = ap.parse_args()
    out = a.out or os.path.splitext(a.song)[0] + '.json'
    x = load(a.song)
    S = spectrogram(x)
    f = np.fft.rfftfreq(N, 1 / SR)
    t = lambda i: round(float(i * HOP / SR + N / 2 / SR), 3)
    logS = np.log1p(S * 10)
    flux = np.maximum(0, np.diff(logS, axis=0, prepend=logS[:1]))
    low = (f >= 35) & (f <= 130)
    mid = (f >= 400) & (f <= 4000)
    kick_i = peaks(flux[:, low].sum(axis=1), 0.28, 6)
    note_i = peaks(flux[:, mid].sum(axis=1), 0.09, 5)
    kick_set = set()
    for i in kick_i:
        kick_set.update(range(i - 3, i + 4))
    note_i = [i for i in note_i if i not in kick_set]
    # a kick only counts inside a steady beat: another kick one beat before or after it (the beat = the most
    # common gap between kicks); stray thumps in the breakdowns are dropped
    if len(kick_i) > 8:
        gaps = np.diff(kick_i)
        hist = np.bincount(gaps[gaps < SR / HOP])
        beat = int(np.argmax(hist[5:])) + 5
        ok = lambda g: abs(g - beat) <= max(2, beat * 0.12)
        kick_i = [k for j, k in enumerate(kick_i)
                  if (j > 0 and ok(k - kick_i[j - 1])) or (j + 1 < len(kick_i) and ok(kick_i[j + 1] - k))]
    # each note's pitch: the strongest bin 200-2000 Hz just after it starts; spread by rank over the letters
    band = (f >= 200) & (f <= 2000)
    pitch = np.array([f[band][np.argmax(S[min(i + 3, len(S) - 1), band])] for i in note_i])
    if len(pitch):
        ranks = np.argsort(np.argsort(pitch)) / max(1, len(pitch) - 1)
        letters = np.minimum(a.letters - 1, (ranks * a.letters).astype(int))
    else:
        letters = []
    notes = [(t(i), int(l)) for i, l in zip(note_i, letters)]
    kicks = [t(i) for i in kick_i]
    # the beat grid: the song's tempo from the kicks' usual gap, the phase that puts the most kicks within 30 ms of a
    # beat. Then everything snaps to it: kicks to the nearest beat (within 70 ms, else they were claps or off-beat
    # bass), notes to the nearest eighth (within 50 ms, else they were vocals or pads); the window adds a steady pulse
    # on every beat, so the logo keeps time even where the drums drop out
    beat = None
    if len(kicks) > 16:
        d = np.diff(kicks)
        p0 = float(np.median(d[(d > 0.25) & (d < 1.0)]))
        k = np.array(kicks)
        # tempo and phase together: a tiny tempo error drifts by a beat over a whole song, so search both
        best, period, hits = 0.0, p0, -1
        for p in np.arange(p0 * 0.99, p0 * 1.01, 0.00002):
            for ph in np.arange(0, p, 0.004):
                h = int(np.sum(np.abs(((k - ph + p / 2) % p) - p / 2) < 0.025))
                if h > hits:
                    best, period, hits = ph, p, h
        beat = {'period': round(float(period), 6), 'phase': round(float(best), 4)}

        def snap(x, step, tol):
            m = round((x - best) / step)
            y = best + m * step
            return round(y, 3) if abs(x - y) <= tol else None
        kicks = sorted({s for s in (snap(x, period, 0.07) for x in kicks) if s is not None})
        seen, snapped = set(), []
        for (x, l) in notes:
            s = snap(x, period / 2, 0.05)
            if s is not None and (s, l) not in seen:
                seen.add((s, l)); snapped.append((s, l))
        notes = sorted(snapped)
    cues = {'start': a.start, 'beat': beat, 'notes': [[x, l] for x, l in notes], 'kicks': kicks}
    with open(out, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(cues, fh, separators=(',', ':'))
    print('wrote %s: %d notes, %d kicks, start %.1f s, beat %s' % (out, len(cues['notes']), len(cues['kicks']), a.start, beat))
    return 0


if __name__ == '__main__':
    sys.exit(main())
