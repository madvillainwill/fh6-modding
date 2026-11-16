"""vibecheck menu theme: an original synth-trance loop, generated from scratch.

No samples, no borrowed melodies: every sound is synthesized here (supersaw pads,
a plucky arp, rolling offbeat bass, a soft four-on-the-floor kick, hats, claps,
a short lead hook) and arranged so the loop is exactly as long as the start-screen
video. Loop it with the picture and nobody can find the seam: the outro filters
down into the intro, and every reverb/delay tail is rendered "around the corner"
(we render two passes and keep the second, so the end's tail lands on the start).

Key A minor, i-VI-III-VII (Am F C G), 56 bars. Tempo falls out of the length:
56 bars * 4 beats in 6555 video frames at 59.94 fps = ~122.9 BPM.

python -I tools/make_synth.py <out.wav> [--seconds 109.359] [--seed 7]
"""
import argparse

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
BARS = 56
PROG = [('A', 'm'), ('F', ''), ('C', ''), ('G', '')]           # one chord per bar, 4-bar loop
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def chord(root, kind, octave=4):
    r = 12 * (octave + 1) + NOTE[root]
    return [r, r + (3 if kind == 'm' else 4), r + 7]


def saw(f, t, phase=0.0):
    x = (f * t + phase) % 1.0
    return 2 * x - 1


def supersaw(f, t, voices=7, detune=0.18, rng=None):
    out = np.zeros_like(t)
    for v in range(voices):
        cents = (v - (voices - 1) / 2) / ((voices - 1) / 2) * detune * 100
        out += saw(f * 2 ** (cents / 1200), t, rng.random() if rng is not None else v / voices)
    return out / voices


def lowpass(x, hz, order=2):
    return sosfilt(butter(order, min(hz, SR * 0.45), 'low', fs=SR, output='sos'), x)


def highpass(x, hz, order=2):
    return sosfilt(butter(order, hz, 'high', fs=SR, output='sos'), x)


def env_adsr(n, a, d, s, r, sustain_len):
    """Simple ADSR in samples; sustain_len = samples held before release."""
    e = np.zeros(n)
    a, d, r = max(int(a * SR), 1), max(int(d * SR), 1), max(int(r * SR), 1)
    hold = max(sustain_len, a + d)
    e[:a] = np.linspace(0, 1, a)
    e[a:a + d] = np.linspace(1, s, d)
    e[a + d:hold] = s
    rel = min(r, n - hold)
    if rel > 0:
        e[hold:hold + rel] = np.linspace(s, 0, rel)
    return e


def place(buf, sig, start):
    """Add sig into buf at start, wrapping around the end (the buffer is two loops long anyway)."""
    n = len(buf)
    s = start % n
    end = s + len(sig)
    if end <= n:
        buf[s:end] += sig
    else:
        buf[s:] += sig[:n - s]
        buf[:end - n] += sig[n - s:]


def reverb_ir(seconds, decay, rng, stereo_seed):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * decay)
    ir = lowpass(ir, 7000)
    ir[:int(0.012 * SR)] = 0                          # small pre-delay
    return ir / np.sqrt(np.sum(ir ** 2)) * 0.9


def section_curves(n_samples, bar_len):
    """Per-sample automation lanes driven by the arrangement."""
    bars = np.arange(n_samples) / bar_len
    b = bars % BARS
    kick = ((b >= 8) & (b < 24)) | ((b >= 32) & (b < 52))
    full = (b >= 32) & (b < 52)
    breakdown = (b >= 24) & (b < 32)
    # pad filter: closed in the intro, opens through the build, wide in the drop, closes in the outro
    cutoff = np.interp(b, [0, 8, 24, 28, 32, 52, 56], [700, 1400, 3600, 1800, 6500, 6500, 700])
    return kick, full, breakdown, cutoff, b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--seconds', type=float, default=6555 / (60000 / 1001))   # the start-screen video, frame-exact
    ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)

    L = int(round(a.seconds * SR))
    bar = L / BARS
    beat = bar / 4
    six = beat / 4
    N = 2 * L                                          # two passes; keep the second so tails wrap
    t = np.arange(N) / SR
    kick_on, full, breakdown, cutoff, bpos = section_curves(N, bar)
    left, right = np.zeros(N), np.zeros(N)

    # sidechain: duck to 35% on every beat while the kick plays, recover over ~a beat
    duck = np.ones(N)
    for k in range(int(N / beat) + 1):
        s = int(k * beat)
        if s < N and kick_on[s]:
            seg = int(beat)
            curve = 1 - 0.65 * np.exp(-np.arange(seg) / (0.11 * SR))
            duck[s:s + seg] = np.minimum(duck[s:s + seg], curve[:max(0, min(seg, N - s))])

    # --- pad: supersaw chords, slow attack, cutoff automation (filtered per bar)
    pad = np.zeros(N)
    for bi in range(2 * BARS):
        root, kind = PROG[bi % 4]
        s0, s1 = int(bi * bar), int((bi + 1) * bar)
        n = int(bar * 1.6)                             # let it ring into the next bar
        tt = np.arange(n) / SR
        v = sum(supersaw(midi_hz(m), tt, rng=rng) for m in chord(root, kind, 3) + [chord(root, kind, 4)[0]])
        v *= env_adsr(n, 0.35, 0.4, 0.8, 0.9, int(bar))
        fc = float(cutoff[min(s0 + int(bar / 2), N - 1)])
        place(pad, lowpass(v, fc) * 0.22, s0)
    pad *= duck
    # --- arp: 16ths over the chord tones, two octaves, pluck envelope
    arp = np.zeros(N)
    pattern = [0, 1, 2, 3, 2, 1, 0, 2, 1, 3, 2, 0, 1, 2, 3, 2]
    for si in range(int(2 * BARS * 16)):
        bi = si // 16
        root, kind = PROG[bi % 4]
        tones = chord(root, kind, 4) + [chord(root, kind, 5)[0]]
        m = tones[pattern[si % 16]] + (12 if (si // 64) % 2 and pattern[si % 16] == 3 else 0)
        n = int(six * 2.2)
        tt = np.arange(n) / SR
        f = midi_hz(m)
        v = 0.6 * saw(f, tt) + 0.4 * np.sign(np.sin(2 * np.pi * f * tt))
        e = np.exp(-tt / 0.09)
        b_here = (si / 16) % BARS
        vel = 0.55 + 0.45 * (1 if 8 <= b_here < 52 else 0.4)
        place(arp, lowpass(v * e, 2600 + 2400 * (b_here >= 32)) * 0.11 * vel, int(si * six))
    # ping-pong dotted-eighth delay
    d = int(beat * 0.75)
    arp_l, arp_r = arp.copy(), arp.copy()
    for k, g in enumerate([0.45, 0.32, 0.22, 0.15]):
        if k % 2 == 0:
            arp_r += np.roll(arp, d * (k + 1)) * g
        else:
            arp_l += np.roll(arp, d * (k + 1)) * g
    # --- bass: offbeat 8ths on the root, in the kick sections
    bass = np.zeros(N)
    for ei in range(int(2 * BARS * 8)):
        if ei % 2 == 0:
            continue                                   # offbeats only
        s = int(ei * beat / 2)
        if not kick_on[min(s, N - 1)]:
            continue
        root, kind = PROG[(ei // 8) % 4]
        m = chord(root, kind, 2)[0]
        n = int(beat / 2 * 0.9)
        tt = np.arange(n) / SR
        f = midi_hz(m)
        v = (np.sin(2 * np.pi * f * tt) * 0.7 + saw(f, tt) * 0.3) * env_adsr(n, 0.004, 0.08, 0.6, 0.05, int(n * 0.7))
        place(bass, lowpass(v, 700) * 0.35, s)
    # --- drums
    drums = np.zeros(N)
    kn = int(0.32 * SR)
    kt = np.arange(kn) / SR
    kick = np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-kt / 0.035)) / SR) * np.exp(-kt / 0.16)
    kick += 0.15 * rng.standard_normal(kn) * np.exp(-kt / 0.004)       # click
    hn = int(0.09 * SR)
    hat = highpass(rng.standard_normal(hn), 7500) * np.exp(-np.arange(hn) / SR / 0.025)
    cn = int(0.2 * SR)
    clap = highpass(lowpass(rng.standard_normal(cn), 6000), 900) * np.exp(-np.arange(cn) / SR / 0.06)
    for k in range(int(N / beat)):
        s = int(k * beat)
        if s < N and kick_on[s]:
            place(drums, kick * 0.55, s)
            place(drums, hat * 0.12, int(s + beat / 2))
            if full[s] and k % 2 == 1:
                place(drums, clap * 0.18, s)
    # --- lead hook in the drop: simple, singable, over 4 bars (scale degrees of A minor)
    lead = np.zeros(N)
    hook = [(0, 76, 2), (2, 74, 1), (3, 72, 1), (4, 74, 3), (8, 77, 2), (10, 76, 1), (11, 74, 1), (12, 76, 4),
            (16, 72, 2), (18, 74, 1), (19, 76, 1), (20, 79, 3), (24, 74, 2), (26, 72, 2), (28, 71, 4)]  # (8th index, midi, length in 8ths)
    for bstart in list(range(32, 52, 4)) + list(range(32 + BARS, 52 + BARS, 4)):
        for i8, m, ln in hook:
            n = int(ln * beat / 2 * 1.05)
            tt = np.arange(n) / SR
            v = supersaw(midi_hz(m), tt, voices=5, detune=0.12, rng=rng)
            v *= env_adsr(n, 0.01, 0.15, 0.7, 0.12, int(n * 0.85))
            place(lead, lowpass(v, 5200) * 0.075, int(bstart * bar + i8 * beat / 2))
    # --- riser in the breakdown (noise sweep up, bars 28-32)
    riser = np.zeros(N)
    for rep in (0, 1):
        s0 = int((28 + rep * BARS) * bar)
        n = int(4 * bar)
        tt = np.linspace(0, 1, n)
        nz = rng.standard_normal(n)
        sweep = np.concatenate([highpass(nz[i:i + SR // 2], 300 + 7000 * tt[i]) for i in range(0, n, SR // 2)])[:n]
        place(riser, sweep * tt ** 2 * 0.06, s0)

    # --- mix: stereo spread, reverb bus, glue
    ir_l, ir_r = reverb_ir(3.2, 1.9, rng, 1), reverb_ir(3.2, 1.9, rng, 2)
    wet_src = pad * 0.8 + arp * 0.5 + lead * 0.7 + drums * 0.08
    rev_l = fftconvolve(wet_src, ir_l)[:N]
    rev_r = fftconvolve(wet_src, ir_r)[:N]
    rev_l[:len(rev_l) - N] = 0
    left = pad * 0.95 + arp_l + bass + drums + lead * 0.9 + riser + rev_l * 0.35
    right = pad * 1.05 + arp_r + bass + drums + lead * 1.1 + riser + rev_r * 0.35
    # keep the second pass: its start already carries the end's tails
    out = np.stack([left[L:2 * L], right[L:2 * L]], axis=1)
    out = highpass(out.T, 28).T
    out = np.tanh(out * 1.6) / np.tanh(1.6)            # gentle glue / soft clip
    out *= 10 ** (-1.0 / 20) / np.max(np.abs(out))    # peak -1 dBFS
    wavfile.write(a.out, SR, (out * 32767).astype(np.int16))
    rms = 20 * np.log10(np.sqrt(np.mean(out ** 2)))
    print(f'wrote {a.out}: {L / SR:.3f} s, {BARS} bars at {BARS * 4 * 60 / (L / SR):.2f} BPM, RMS {rms:.1f} dBFS')


if __name__ == '__main__':
    main()
