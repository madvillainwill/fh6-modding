"""Builds the retro installer's loop: a short chiptune, written from scratch and played out from a seed.

Four old-school channels, like a home computer sound chip: a 25% pulse lead (with its own quieter echo),
a fast 12.5% pulse arpeggio, a 4-bit stepped triangle bass and noise drums. 150 BPM in A minor, 24 bars
(38.4 s), and the tails wrap round so the end runs straight back into the start.

The melody comes out of a seeded random walk over the chords, so the same seed always gives the same tune.
Output is 44.1 kHz 16-bit mono, gitignored; the installer windows build it on first launch if it's missing (unless you've dropped in your own mp3).

    python -I tools/make_retro_tune.py [--seed 1337] [--out scripts/retro_tune.wav]
"""
import argparse
import os
import random
import sys
import wave

import numpy as np

SR = 44100
BPM = 150
STEP = 60 / BPM / 4                     # one 16th = 0.1 s = 4410 samples
STEPS_PER_BAR = 16
BARS = 24

# A minor; the chord per bar, eight bars round (the E major at the end leans back into Am)
CHORDS = {
    'Am': [57, 60, 64], 'F': [53, 57, 60], 'C': [48, 52, 55], 'G': [55, 59, 62],
    'E': [52, 56, 59], 'Dm': [50, 53, 57],
}
PROG_A = ['Am', 'F', 'C', 'G', 'Am', 'F', 'G', 'E']
PROG_B = ['F', 'G', 'Am', 'Am', 'Dm', 'F', 'G', 'E']
SCALE = [57, 59, 60, 62, 64, 65, 67, 68, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84]   # A minor + G#

RHYTHMS = [
    [0, 3, 6, 8, 10, 12, 14],
    [0, 4, 6, 8, 12],
    [0, 2, 4, 7, 8, 10, 12],
    [0, 3, 6, 10, 12, 14],
    [0, 4, 8, 11, 12],
]


def hz(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def chord_for_bar(bar):
    if bar < 4 or bar >= 20:
        return PROG_A[bar % 8]
    return (PROG_A if bar < 12 else PROG_B)[(bar - 4) % 8]


# ---- the oscillators ----
def pulse(freq_curve, duty):
    ph = np.cumsum(freq_curve) / SR
    return np.where((ph % 1.0) < duty, 1.0, -1.0)


def triangle4(freq_curve):
    # 16-step staircase triangle, the classic console bass
    ph = np.cumsum(freq_curve) / SR % 1.0
    tri = np.where(ph < 0.5, ph * 4 - 1, 3 - ph * 4)
    return np.round((tri + 1) * 7.5) / 7.5 - 1


def envelope(n, attack=0.002, decay=0.08, sustain=0.65, release=0.02):
    t = np.arange(n) / SR
    env = np.ones(n) * sustain
    a = t < attack
    env[a] = t[a] / attack
    d = (t >= attack) & (t < attack + decay)
    env[d] = 1 - (1 - sustain) * (t[d] - attack) / decay
    r = int(release * SR)
    if r and n > r:
        env[-r:] *= np.linspace(1, 0, r)
    return env


class Track:
    def __init__(self, length):
        self.buf = np.zeros(length)

    def add(self, start, sig):
        # wraps past the end, so a note ringing over the loop point lands at the start
        n = len(self.buf)
        start %= n
        end = start + len(sig)
        if end <= n:
            self.buf[start:end] += sig
        else:
            k = n - start
            self.buf[start:] += sig[:k]
            self.buf[:end - n] += sig[k:]


def make_melody(rng, bars_chords, octave_up=False):
    """A phrase over the given chords: a two-bar idea, answered, repeated, then a new ending on the root."""
    notes = []   # (step offset, length in steps, midi note)
    prev = 64 + (12 if octave_up else 0)
    rhythm_a = rng.choice(RHYTHMS)
    rhythm_b = rng.choice(RHYTHMS)
    plan = [rhythm_a, rhythm_b, rhythm_a, rng.choice(RHYTHMS), rhythm_a, rhythm_b, rhythm_a, [0, 4, 8]]
    for bar, chord in enumerate(bars_chords):
        # the G# only belongs over the E chord; anywhere else it rubs
        scale = [s + (12 if octave_up else 0) for s in SCALE if chord == 'E' or s % 12 != 8]
        tones = sorted({t + 12 * k for t in CHORDS[chord] for k in (0, 1, 2)})
        tones = [t + (12 if octave_up else 0) for t in tones if 55 <= t <= 84]
        on = plan[bar]
        for i, s in enumerate(on):
            ln = (on[i + 1] if i + 1 < len(on) else 16) - s
            if s % 4 == 0:
                near = sorted(tones, key=lambda t: abs(t - prev))[:2]
                p = rng.choice(near)
            else:
                idx = min(range(len(scale)), key=lambda k: abs(scale[k] - prev))
                idx = max(0, min(len(scale) - 1, idx + rng.choice([-2, -1, 1, 1, 2])))
                p = scale[idx]
            if bar == len(bars_chords) - 1 and i == len(on) - 1:
                p = min(tones, key=lambda t: abs(t - prev)) if chord != 'E' else 68 + (12 if octave_up else 0)
            notes.append((bar * 16 + s, ln, p))
            prev = p
    return notes


def render(seed):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    total = BARS * STEPS_PER_BAR
    n = int(round(total * STEP * SR))
    st = lambda step: int(round(step * STEP * SR))   # noqa: E731
    lead, echo, arp, bass, drums = (Track(n) for _ in range(5))

    # lead: phrase A (bars 4-11) and phrase B an octave up (bars 12-19)
    phrases = [(4, make_melody(rng, [chord_for_bar(b) for b in range(4, 12)])),
               (12, make_melody(rng, [chord_for_bar(b) for b in range(12, 20)], octave_up=True))]
    for bar0, notes in phrases:
        for s, ln, p in notes:
            m = st(ln) - 1
            t = np.arange(m) / SR
            vib = np.where(t > 0.15, 1 + 0.006 * np.sin(2 * np.pi * 6 * t), 1.0)
            f = hz(p) * vib
            sig = pulse(f, 0.25) * envelope(m, decay=0.12, sustain=0.6)
            lead.add(st(bar0 * 16 + s), sig)
            echo.add(st(bar0 * 16 + s + 3), pulse(f, 0.125) * envelope(m, decay=0.12, sustain=0.6))

    # arpeggio: chord tones an octave up, a new one every 32nd; quiet under the lead, louder in the intro
    for bar in range(BARS):
        tones = [t + 12 for t in CHORDS[chord_for_bar(bar)]]
        for k in range(32):
            p = tones[k % 3] + (12 if (k // 3) % 2 and bar >= 20 else 0)
            m = st(0.5)
            gain = 0.55 if (bar < 4 or bar >= 20) else 0.32
            arp.add(st(bar * 16) + k * m, pulse(np.full(m, hz(p)), 0.125) * envelope(m, attack=0.001, decay=0.03, sustain=0.5, release=0.004) * gain)

    # bass: 8ths, root / root / octave / root, with a walk-up on the last 8th of each bar
    for bar in range(BARS):
        root = CHORDS[chord_for_bar(bar)][0]
        while root > 45:
            root -= 12
        nxt = CHORDS[chord_for_bar((bar + 1) % BARS)][0]
        while nxt > 45:
            nxt -= 12
        pattern = [root, root, root + 12, root, root, root + 12, root, nxt - 1 if nxt > root else nxt + 2]
        for k, p in enumerate(pattern):
            m = st(2) - 1
            bass.add(st(bar * 16 + k * 2), triangle4(np.full(m, hz(p))) * envelope(m, decay=0.05, sustain=0.8, release=0.015))

    # drums
    def kick():
        m = st(1.5)
        t = np.arange(m) / SR
        f = 50 + 110 * np.exp(-t * 40)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 18)

    def snare():
        m = st(1.4)
        t = np.arange(m) / SR
        noise = nrng.uniform(-1, 1, m)
        noise = np.repeat(noise[::3], 3)[:m]   # a bit grainy, like a 4-bit noise channel
        return (noise * 0.8 + 0.3 * np.sign(np.sin(2 * np.pi * 190 * t))) * np.exp(-t * 22)

    def hat(open_=False):
        m = st(1 if not open_ else 2)
        t = np.arange(m) / SR
        noise = nrng.uniform(-1, 1, m)
        noise = np.diff(noise, prepend=0)        # high end only
        return noise * np.exp(-t * (60 if not open_ else 18)) * 0.35

    for bar in range(BARS):
        full = 4 <= bar < 20 or bar == 23
        b = bar * 16
        for s in range(0, 16, 2):
            if bar >= 1:
                drums.add(st(b + s), hat(open_=(s == 14 and full)))
        if bar >= 2:
            for s in ([0, 6, 8, 11] if full else [0, 8]):
                drums.add(st(b + s), kick() * 0.9)
        if full and bar != 23:
            for s in (4, 12):
                drums.add(st(b + s), snare() * 0.7)
        if bar in (11, 19, 23):   # fill into the next part (and round the loop)
            for s in (12, 13, 14, 15):
                drums.add(st(b + s), snare() * (0.45 + 0.1 * (s - 12)))

    mix = lead.buf * 0.26 + echo.buf * 0.09 + arp.buf * 0.16 + bass.buf * 0.42 + drums.buf * 0.38
    # soften the very top a little (a tiny smoothing filter that wraps round, so the loop point stays clean)
    mix = 0.25 * np.roll(mix, 1) + 0.5 * mix + 0.25 * np.roll(mix, -1)
    mix = mix / max(1e-9, np.max(np.abs(mix))) * 0.85
    return (mix * 32767).astype('<i2')


# ---- genesis: the arcade window's driving tune ----
# 2-operator FM for the bass and the lead (that 16-bit console sound), a square-wave arpeggio on top,
# noise drums. 160 BPM in E major, 32 bars (48 s): intro, verse, chorus, verse an octave up, lead-in.
G_BPM = 160
G_CHORDS = {
    'E': [52, 56, 59], 'B': [47, 51, 54], 'C#m': [49, 52, 56], 'A': [45, 49, 52],
    'F#m': [54, 57, 61], 'G#m': [56, 59, 63], 'Bsus': [47, 52, 54],
}
G_VERSE = ['E', 'B', 'C#m', 'A', 'E', 'B', 'A', 'B']
G_CHORUS = ['C#m', 'A', 'E', 'B', 'F#m', 'A', 'B', 'Bsus']
G_SCALE = [64, 66, 68, 69, 71, 73, 75, 76, 78, 80, 81, 83, 85, 87, 88]   # E major from E4


def g_chord_for_bar(bar):
    if bar < 4 or bar >= 28:
        return G_VERSE[bar % 4] if bar < 4 else ['E', 'B', 'A', 'Bsus'][bar - 28]
    sec = (bar - 4) // 8
    return (G_VERSE if sec in (0, 2) else G_CHORUS)[(bar - 4) % 8]


def fm(freq, n, ratio, index_env, feedback=0.0):
    # carrier sine whose phase is pushed around by a modulator sine (the Mega Drive's chip works like this)
    t = np.arange(n) / SR
    mod = np.sin(2 * np.pi * freq * ratio * t)
    if feedback:
        mod = np.sin(2 * np.pi * freq * ratio * t + feedback * mod)
    return np.sin(2 * np.pi * freq * t + index_env * mod)


def g_melody(rng, chords, up=0):
    notes = []
    prev = 71 + up
    pats = [[0, 2, 4, 6, 8, 11, 12, 14], [0, 3, 6, 8, 10, 12], [0, 4, 6, 7, 8, 12, 14], [0, 2, 3, 6, 8, 10, 12]]
    ra, rb = rng.choice(pats), rng.choice(pats)
    plan = [ra, rb, ra, [0, 4, 8, 12], ra, rb, ra, [0, 6, 8]]
    scale = [s + up for s in G_SCALE]
    for bar, ch in enumerate(chords):
        tones = sorted({t + 12 * k + up for t in G_CHORDS[ch] for k in (1, 2)})
        tones = [t for t in tones if 62 + up <= t <= 90 + up]
        on = plan[bar]
        for i, s in enumerate(on):
            ln = (on[i + 1] if i + 1 < len(on) else 16) - s
            if s % 4 == 0:
                p = rng.choice(sorted(tones, key=lambda t: abs(t - prev))[:2])
            else:
                idx = min(range(len(scale)), key=lambda k: abs(scale[k] - prev))
                p = scale[max(0, min(len(scale) - 1, idx + rng.choice([-2, -1, 1, 2, 1])))]
            if bar == len(chords) - 1 and i == len(on) - 1:
                p = min(tones, key=lambda t: abs(t - prev))
            notes.append((bar * 16 + s, ln, p))
            prev = p
    return notes


def render_genesis(seed):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    step = 60 / G_BPM / 4
    bars = 32
    n = int(round(bars * 16 * step * SR))
    st = lambda s: int(round(s * step * SR))   # noqa: E731
    lead, echo, arp, bass, drums = (Track(n) for _ in range(5))

    # lead: verse, chorus, verse an octave up (bars 4-27)
    for bar0, up in ((4, 0), (12, 0), (20, 12)):
        for s, ln, p in g_melody(rng, [g_chord_for_bar(b) for b in range(bar0, bar0 + 8)], up):
            m = st(ln) - 1
            t = np.arange(m) / SR
            f = hz(p) * np.where(t > 0.12, 1 + 0.007 * np.sin(2 * np.pi * 5.5 * t), 1.0)
            idx = 1.6 + 1.2 * np.exp(-t * 9)                 # bright attack, mellower tail (brassy)
            ph = np.cumsum(f) / SR
            sig = np.sin(2 * np.pi * ph + idx * np.sin(2 * np.pi * ph * 2)) * envelope(m, attack=0.006, decay=0.15, sustain=0.7)
            lead.add(st(bar0 * 16 + s), sig)
            echo.add(st(bar0 * 16 + s + 3), sig * 0.8)

    # square arpeggio: the chord broken into 16ths, up an octave, quiet
    for bar in range(bars):
        tones = [t + 24 for t in G_CHORDS[g_chord_for_bar(bar)]]
        for k in range(16):
            p = tones[[0, 1, 2, 1][k % 4]]
            m = st(1) - 1
            gain = 0.5 if (bar < 4 or bar >= 28) else 0.3
            arp.add(st(bar * 16 + k), pulse(np.full(m, hz(p)), 0.25) * envelope(m, attack=0.001, decay=0.05, sustain=0.35, release=0.01) * gain)

    # FM slap bass: driving octave 8ths
    for bar in range(bars):
        root = G_CHORDS[g_chord_for_bar(bar)][0]
        while root > 45:
            root -= 12
        pat = [root, root + 12, root, root + 12, root, root + 12, root + 7, root + 12]
        for k, p in enumerate(pat):
            m = st(2) - 1
            t = np.arange(m) / SR
            sig = fm(hz(p), m, 1.0, 3.2 * np.exp(-t * 18) + 0.6, feedback=0.4) * envelope(m, attack=0.002, decay=0.09, sustain=0.55, release=0.02)
            bass.add(st(bar * 16 + k * 2), sig)

    def kick():
        m = st(1.6)
        t = np.arange(m) / SR
        return np.sin(2 * np.pi * np.cumsum(48 + 140 * np.exp(-t * 35)) / SR) * np.exp(-t * 14)

    def snare():
        m = st(1.6)
        t = np.arange(m) / SR
        noise = np.repeat(nrng.uniform(-1, 1, m)[::2], 2)[:m]
        return (noise * 0.85 + 0.35 * np.sin(2 * np.pi * 200 * t)) * np.exp(-t * 18)

    def hat(open_=False):
        m = st(2 if open_ else 1)
        t = np.arange(m) / SR
        return np.diff(nrng.uniform(-1, 1, m), prepend=0) * np.exp(-t * (14 if open_ else 55)) * 0.32

    for bar in range(bars):
        b = bar * 16
        full = 4 <= bar < 28 or bar >= 30
        for s in range(0, 16, 2):
            drums.add(st(b + s), hat(open_=(s % 8 == 6 and full)))
        if bar >= 2:
            for s in ([0, 4, 8, 12] if full else [0, 8]):   # four on the floor in the full parts
                drums.add(st(b + s), kick() * 0.85)
        if full:
            for s in (4, 12):
                drums.add(st(b + s), snare() * 0.65)
        if bar in (3, 11, 19, 27, 31):   # fills into each part (and round the loop)
            for s in (12, 13, 14, 15):
                drums.add(st(b + s), snare() * (0.4 + 0.12 * (s - 12)))

    mix = lead.buf * 0.24 + echo.buf * 0.07 + arp.buf * 0.13 + bass.buf * 0.40 + drums.buf * 0.36
    mix = 0.25 * np.roll(mix, 1) + 0.5 * mix + 0.25 * np.roll(mix, -1)
    mix = mix / max(1e-9, np.max(np.abs(mix))) * 0.85
    return (mix * 32767).astype('<i2')


# ---- glitch: the retro window's tune ----
# Lo-fi 8-bit with a melancholy streak: a bit-crushed pulse lead whose width slowly sweeps, with a
# dotted-8th echo; fast arps; a soft detuned pad and a square bass that duck under a four-on-the-floor
# kick; clap on 2 and 4, open hats on the off-beats. 120 BPM in F# minor, 24 bars (48 s):
# intro (pad + arps), verse, lifted verse, breakdown back into the intro.
X_BPM = 120
X_CHORDS = {
    'F#m': [54, 57, 61], 'D': [50, 54, 57], 'A': [57, 61, 64], 'E': [52, 56, 59], 'Bm': [47, 50, 54], 'C#m': [49, 52, 56],
}
X_A = ['F#m', 'D', 'A', 'E']
X_B = ['D', 'E', 'C#m', 'F#m']
X_SCALE = [66, 68, 69, 71, 73, 74, 76, 78, 80, 81, 83, 85, 86, 88]   # F# minor from F#4


def x_chord_for_bar(bar):
    if bar < 4 or bar >= 20:
        return X_A[bar % 4]
    return (X_A if bar < 12 else X_B)[(bar - 4) % 4]


def crush(sig, keep=4, bits=5):
    # sample-and-hold to a lower rate, then fewer amplitude steps: the crunchy 8-bit edge
    held = np.repeat(sig[::keep], keep)[:len(sig)]
    lv = 2 ** (bits - 1)
    return np.round(held * lv) / lv


def x_melody(rng, chords, up=0):
    # sparse and wistful: long notes on the strong beats, a few quick pickups, octave leaps now and then
    notes = []
    prev = 73 + up
    pats = [[0, 6, 8, 14], [0, 3, 6, 10, 12], [0, 8, 10, 12, 14], [0, 4, 6, 8]]
    ra, rb = rng.choice(pats), rng.choice(pats)
    plan = [ra, rb, ra, [0, 8]] * 2
    scale = [s + up for s in X_SCALE]
    for bar, ch in enumerate(chords):
        tones = sorted({t + 12 * k + up for t in X_CHORDS[ch] for k in (1, 2)})
        tones = [t for t in tones if 64 + up <= t <= 90 + up]
        on = plan[bar]
        for i, s in enumerate(on):
            ln = (on[i + 1] if i + 1 < len(on) else 16) - s
            if s % 8 == 0:
                p = rng.choice(sorted(tones, key=lambda t: abs(t - prev))[:2])
                if rng.random() < 0.18:
                    p = p + 12 if p + 12 <= 90 + up else p - 12
            else:
                idx = min(range(len(scale)), key=lambda k: abs(scale[k] - prev))
                p = scale[max(0, min(len(scale) - 1, idx + rng.choice([-1, 1, -2, 2])))]
            notes.append((bar * 16 + s, ln, p))
            prev = p
    return notes


def render_glitch(seed):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    step = 60 / X_BPM / 4
    bars = 24
    n = int(round(bars * 16 * step * SR))
    st = lambda s: int(round(s * step * SR))   # noqa: E731
    lead, echo, arp, pad, bass, drums = (Track(n) for _ in range(6))

    # lead: verse (bars 4-11), the lifted verse up an octave (12-19); the pulse width sweeps as it plays
    for bar0, up in ((4, 0), (12, 12)):
        for s, ln, p in x_melody(rng, [x_chord_for_bar(b) for b in range(bar0, bar0 + 8)], up):
            m = st(ln) - 1
            t = np.arange(m) / SR
            f = np.full(m, hz(p)) * np.where(t > 0.2, 1 + 0.008 * np.sin(2 * np.pi * 5 * t), 1.0)
            ph = np.cumsum(f) / SR
            duty = 0.18 + 0.27 * (0.5 + 0.5 * np.sin(2 * np.pi * (0.35 * t + bar0 / 7)))
            sig = np.where((ph % 1.0) < duty, 1.0, -1.0) * envelope(m, attack=0.004, decay=0.35, sustain=0.45, release=0.05)
            sig = crush(sig, keep=4, bits=4)
            lead.add(st(bar0 * 16 + s), sig)
            for k, g in ((3, 0.45), (6, 0.22), (9, 0.1)):   # dotted-8th echoes
                echo.add(st(bar0 * 16 + s + k), sig * g)

    # arps: 32nds over the chord, two octaves up, quiet; loudest in the intro and the breakdown
    for bar in range(bars):
        tones = [t + 24 for t in X_CHORDS[x_chord_for_bar(bar)]]
        seq = tones + [tones[1] + 12, tones[2], tones[1]]
        for k in range(32):
            m = st(0.5)
            gain = 1.0 if (bar < 4 or bar >= 20) else 0.33
            sig = pulse(np.full(m, hz(seq[k % len(seq)])), 0.125) * envelope(m, attack=0.001, decay=0.04, sustain=0.3, release=0.006) * gain
            arp.add(st(bar * 16) + k * m, crush(sig, keep=3, bits=5))

    # pad: two slightly detuned triangles per chord tone, swelling in and out over the bar
    for bar in range(bars):
        m = st(16)
        t = np.arange(m) / SR
        sig = np.zeros(m)
        for p in X_CHORDS[x_chord_for_bar(bar)]:
            for det in (0.997, 1.003):
                sig += triangle4(np.full(m, hz(p + 12) * det))
        swell = np.minimum(1, t / 0.25) * np.minimum(1, (t[-1] - t) / 0.25 + 0.2)
        pad.add(st(bar * 16), sig / 6 * swell * (2.2 if (bar < 4 or bar >= 20) else 1.0))   # the pad carries the intro and the breakdown

    # bass: square octaves on the 8ths (from the verse on)
    for bar in range(4, 20):
        root = X_CHORDS[x_chord_for_bar(bar)][0]
        while root > 42:
            root -= 12
        for k in range(8):
            m = st(2) - 1
            p = root + (12 if k % 2 else 0)
            bass.add(st(bar * 16 + k * 2), pulse(np.full(m, hz(p)), 0.5) * envelope(m, attack=0.002, decay=0.08, sustain=0.6, release=0.02))

    def kick():
        m = st(2)
        t = np.arange(m) / SR
        return np.sin(2 * np.pi * np.cumsum(46 + 120 * np.exp(-t * 30)) / SR) * np.exp(-t * 11)

    def clap():
        m = st(2)
        t = np.arange(m) / SR
        nz = nrng.uniform(-1, 1, m)
        env = np.exp(-t * 20) * (1 + 0.6 * (np.exp(-((t - 0.012) * 400) ** 2) + np.exp(-((t - 0.024) * 400) ** 2)))
        return crush(nz * env, keep=2, bits=5)

    def ohat():
        m = st(2)
        t = np.arange(m) / SR
        return np.diff(nrng.uniform(-1, 1, m), prepend=0) * np.exp(-t * 16) * 0.3

    kicks = []
    for bar in range(bars):
        b = bar * 16
        if bar in (2, 3, 20, 21):   # half-time kick to build in and out
            for s in (0, 8):
                drums.add(st(b + s), kick() * 0.7)
                kicks.append(st(b + s))
        if 4 <= bar < 20:
            for s in (0, 4, 8, 12):
                drums.add(st(b + s), kick() * 0.95)
                kicks.append(st(b + s))
            for s in (4, 12):
                drums.add(st(b + s), clap() * 0.5)
        if bar >= 2:
            for s in (2, 6, 10, 14):
                drums.add(st(b + s), ohat() * (0.6 if bar < 4 or bar >= 20 else 1.0))
        if bar in (11, 19):   # a little roll into the next part
            for s in (12, 13, 14, 15):
                drums.add(st(b + s), clap() * (0.25 + 0.08 * (s - 12)))

    # the pad and the bass duck under every kick (the pumping sound)
    duck = np.ones(n)
    for k0 in kicks:
        m = min(st(4), n - k0)
        t = np.arange(m) / SR
        duck[k0:k0 + m] = np.minimum(duck[k0:k0 + m], 1 - 0.75 * np.exp(-t * 9))
    mix = lead.buf * 0.24 + echo.buf * 0.1 + arp.buf * 0.13 + (pad.buf * 0.3 + bass.buf * 0.3) * duck + drums.buf * 0.4
    mix = 0.25 * np.roll(mix, 1) + 0.5 * mix + 0.25 * np.roll(mix, -1)
    mix = mix / max(1e-9, np.max(np.abs(mix))) * 0.85
    return (mix * 32767).astype('<i2')


STYLES = {'retro': render, 'genesis': render_genesis, 'glitch': render_glitch}


def main():
    # the scene loaders' tunes live next door (island, tape, garage, pinball)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from make_loader_tunes import STYLES as MORE
    STYLES.update(MORE)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--seed', type=int, default=1337)
    ap.add_argument('--style', choices=sorted(STYLES), default='retro', help="glitch = the shared lo-fi tune, genesis = FM driving tune, retro = the first trainer chiptune; island / tape / garage / pinball / rally / lounge / nightdrive = the scene loaders' (tools/make_loader_tunes.py)")
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts', 'retro_tune.wav'))
    args = ap.parse_args()
    pcm = STYLES[args.style](args.seed)
    tmp = args.out + '.tmp'
    with wave.open(tmp, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    os.replace(tmp, args.out)
    print('wrote %s (%.1f s)' % (args.out, len(pcm) / SR))
    return 0


if __name__ == '__main__':
    sys.exit(main())
