"""More installer tunes, one per scene loader, each a seamless loop (notes ringing past the end wrap to the start):

  island   sunny steel-pan calypso: a bell-ish FM pan melody over I-vi-IV-V, bouncing bass, shaker and rim clicks (112 BPM)
  tape     lo-fi boom-bap: warm electric-piano 7th chords that wobble like an old tape, sub bass, swung hats, crackle (84 BPM)
  garage   dark night-drive phonk: a cowbell riff, sliding distorted 808s, claps and rolling hats over a low pad (140 BPM)
  pinball  bright arcade chip: 16th-note arps, a bubbly pulse lead, bumper blips and a driving noise kit (150 BPM)
  rally    90s arcade racer rock: chugging overdriven power chords, a slap bass on the 8ths, a bright synth-brass hook,
           big drums with a crash on every phrase (152 BPM, E minor)
  lounge   late-night lounge jazz: soft FM electric-piano 7ths over a ii-V-I, a walking upright bass, brushes on the
           snare and a swung ride, a muted-trumpet line with a slow vibrato (96 BPM, C major)
  nightdrive  synthwave night drive: pumping octave saw bass, a wide detuned pad, a gated snare with a long tail,
           a glassy arp and a soaring saw lead (108 BPM, A minor)

Used through tools/make_retro_tune.py --style <name> (the installer windows build their tune on first launch);
every tune comes out at about the same loudness as the others. Seeded, so a rebuild is identical.
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_retro_tune import SR, Track, crush, envelope, fm, hz, pulse, triangle4  # noqa: E402

NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}


def chord(name, base=48):
    """'Am7' -> midi notes from around C3: root, third, fifth (+ seventh)."""
    root = name[:2] if len(name) > 1 and name[1] in '#b' else name[:1]
    q = name[len(root):]
    r = base + NOTE[root]
    third = 3 if q.startswith('m') and not q.startswith('maj') else 4
    notes = [r, r + third, r + 7]
    if '7' in q:
        notes.append(r + (11 if 'maj' in q else 10))
    return notes


def steps(bpm, bars):
    step = 60 / bpm / 4
    n = int(round(bars * 16 * step * SR))
    return n, (lambda s: int(round(s * step * SR)))


def finish(mix, target_rms=0.11):
    """Same loudness for every tune: scale to a target RMS, then round off any peaks so nothing clips. The last and
    first 5 ms meet in the middle, so the loop point never clicks."""
    mix = mix - np.mean(mix)
    mix = mix * (target_rms / max(1e-9, np.sqrt(np.mean(mix ** 2))))
    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    k = int(0.005 * SR)
    mid = (mix[-1] + mix[0]) / 2
    ramp = np.linspace(0, 1, k)
    mix[-k:] += (mid - mix[-1]) * ramp
    mix[:k] += (mid - mix[0]) * ramp[::-1]
    return (np.clip(mix, -1, 1) * 32767 * 0.95).astype('<i2')


def lowpass(sig, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    out = np.empty_like(sig)
    y = 0.0
    for i in range(len(sig)):      # one pole: plenty for warmth
        y = (1 - a) * sig[i] + a * y
        out[i] = y
    return out


def melody(rng, chords, scale, steps_per_bar=16, density=0.55, start=None):
    """A singable line: chord tones on the strong beats, scale steps between, a rest now and then."""
    notes, prev = [], start or scale[len(scale) // 2]
    for b, ch in enumerate(chords):
        s = 0
        while s < steps_per_bar:
            ln = rng.choice([2, 2, 3, 4, 2, 6]) if s % 4 == 0 else rng.choice([1, 2, 2, 3])
            ln = min(ln, steps_per_bar - s)
            if rng.random() < density:
                pool = [p for p in scale if (p - ch[0]) % 12 in [(n - ch[0]) % 12 for n in ch]] if s % 4 == 0 else scale
                pool = sorted(pool, key=lambda p: abs(p - prev))[:4]
                prev = rng.choice(pool)
                notes.append((b * steps_per_bar + s, ln, prev))
            s += ln
    return notes


# ---- island ----
def render_island(seed):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    bars = 16
    n, st = steps(112, bars)
    prog = ['C', 'Am', 'F', 'G', 'C', 'Am', 'F', 'G', 'F', 'G', 'Em', 'Am', 'F', 'G', 'C', 'C']
    chords = [chord(c, 60) for c in prog]
    scale = [67, 69, 72, 74, 76, 79, 81, 84, 86, 88]          # C major pentatonic, G4 up
    pan, pluck, bass, drums = (Track(n) for _ in range(4))
    phrase = melody(rng, chords[:4], scale, density=0.6)
    answer = melody(rng, chords[8:12], scale, density=0.6)
    for bar0, line in ((0, phrase), (4, phrase), (8, answer), (12, phrase)):
        for s, ln, p in line:
            m = st(ln + 2)
            t = np.arange(m) / SR
            sig = fm(hz(p), m, 2.0, 2.6 * np.exp(-t * 7) + 0.3) * np.exp(-t * (4.5 if ln < 3 else 2.6))   # the pan: bright attack, ringing tail
            sig += 0.3 * np.sin(2 * np.pi * hz(p) * 3.01 * t) * np.exp(-t * 14)
            pan.add(st(bar0 * 16 + s), sig)
    for b, ch in enumerate(chords):                          # offbeat chord plucks, calypso strum
        for s in (2, 6, 10, 14):
            m = st(2)
            t = np.arange(m) / SR
            sig = sum(np.sin(2 * np.pi * hz(p) * t) for p in ch) * np.exp(-t * 18) / 3
            pluck.add(st(b * 16 + s), sig)
    for b, ch in enumerate(chords):                          # bass: root, fifth on the and-of-2, root, octave pickup
        r = ch[0] - 24
        for s, p in ((0, r), (6, r + 7), (8, r), (12, r + 12), (14, r + 7)):
            m = st(2) - 1
            bass.add(st(b * 16 + s), triangle4(np.full(m, hz(p))) * envelope(m, attack=0.003, decay=0.1, sustain=0.5, release=0.02))
    for b in range(bars):
        for s in range(0, 16, 2):                            # shaker on the 8ths, a little louder on the offbeats
            m = st(1)
            t = np.arange(m) / SR
            nz = np.diff(nrng.uniform(-1, 1, m), prepend=0)
            drums.add(st(b * 16 + s), nz * np.exp(-t * 60) * (0.35 if s % 4 else 0.22))
        for s in (4, 12):                                    # rim clicks
            m = st(1)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), (np.sin(2 * np.pi * 1700 * t) + 0.5 * nrng.uniform(-1, 1, m)) * np.exp(-t * 90) * 0.55)
        for s in (0, 8):                                     # a soft kick
            m = st(3)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), np.sin(2 * np.pi * np.cumsum(55 + 90 * np.exp(-t * 35)) / SR) * np.exp(-t * 10) * 0.8)
    return finish(pan.buf * 0.34 + pluck.buf * 0.16 + bass.buf * 0.3 + drums.buf * 0.32, target_rms=0.121)


# ---- tape ----
def render_tape(seed):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    bars = 8
    bpm = 84
    n, st = steps(bpm, bars)
    prog = ['Fmaj7', 'Em7', 'Dm7', 'Cmaj7', 'Fmaj7', 'Em7', 'Dm7', 'G7']
    keys, bass, drums, lead = (Track(n) for _ in range(4))
    t_all = np.arange(n) / SR
    for b, name in enumerate(prog):                          # electric piano: soft bell attack, warm body, held over the bar
        ch = chord(name, 55)
        m = st(16)
        t = np.arange(m) / SR
        sig = np.zeros(m)
        for k, p in enumerate(ch):
            f = hz(p) * (1 + 0.002 * (k - 1.5))
            sig += (fm(f, m, 1.0, 0.9 * np.exp(-t * 3) + 0.15) * 0.8 + 0.2 * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-t * 0.8)
        sig *= np.minimum(1, t / 0.01) * (1 + 0.15 * np.sin(2 * np.pi * 4.5 * t)) / len(ch)
        keys.add(st(b * 16), sig)
        for s in (10,):                                      # a little re-strike on the and-of-3
            m2 = st(6)
            t2 = np.arange(m2) / SR
            sig2 = sum(fm(hz(p), m2, 1.0, 0.6 * np.exp(-t2 * 5)) for p in ch[1:]) * np.exp(-t2 * 2.2) / 4
            keys.add(st(b * 16 + s), sig2)
    for b, name in enumerate(prog):                          # sub bass: roots, a pickup into the next bar
        r = chord(name, 36)[0]
        for s, ln, p in ((0, 6, r), (7, 3, r), (12, 3, r + 7)):
            m = st(ln)
            t = np.arange(m) / SR
            bass.add(st(b * 16 + s), np.sin(2 * np.pi * hz(p) * t) * envelope(m, attack=0.01, decay=0.2, sustain=0.7, release=0.06))
    scale = [69, 72, 74, 76, 79, 81, 84]
    for s, ln, p in melody(rng, [chord(c, 60) for c in prog], scale, density=0.32):   # a lazy little top line on a soft square
        m = st(ln)
        t = np.arange(m) / SR
        sig = pulse(np.full(m, hz(p)) * (1 + 0.004 * np.sin(2 * np.pi * 5 * t)), 0.5) * envelope(m, attack=0.02, decay=0.2, sustain=0.5, release=0.08)
        lead.add(st(s), lowpass(sig, 1800) * 0.6)
    swing = 0.16                                             # hats lean late on the offbeats
    for b in range(bars):
        for s in range(0, 16, 2):
            off = st(swing * 2) if s % 4 == 2 else 0
            m = st(1)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s) + off, np.diff(nrng.uniform(-1, 1, m), prepend=0) * np.exp(-t * 70) * (0.22 if s % 4 else 0.3))
        for s in ((0, 7, 10) if b % 2 else (0, 10)):         # boom
            m = st(4)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-t * 30)) / SR) * np.exp(-t * 6) * 1.0)
        for s in (4, 12):                                    # bap
            m = st(3)
            t = np.arange(m) / SR
            sig = (lowpass(nrng.uniform(-1, 1, m), 3500) * 1.4 + 0.5 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 16)
            drums.add(st(b * 16 + s), sig * 0.75)
    mix = keys.buf * 0.42 + bass.buf * 0.36 + lead.buf * 0.18 + drums.buf * 0.42
    wob = 1 + 0.0025 * np.sin(2 * np.pi * 0.5 * t_all) + 0.001 * np.sin(2 * np.pi * 6.3 * t_all)   # tape wow and flutter
    idx = np.clip(np.cumsum(wob) - wob[0], 0, n - 1)
    mix = np.interp(idx, np.arange(n), mix)
    mix = lowpass(mix, 5200)
    crackle = np.zeros(n)
    for k in nrng.integers(0, n, size=int(n / SR * 9)):
        crackle[k] = nrng.uniform(-1, 1)
    crackle = np.convolve(crackle, np.exp(-np.arange(40) / 6), mode='same') * 0.5 + nrng.normal(0, 0.006, n)
    return finish(mix + crackle * 0.6, target_rms=0.15)


# ---- garage ----
def render_garage(seed):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    bars = 16
    n, st = steps(140, bars)
    prog = ['Dm', 'Bb', 'Gm', 'A', 'Dm', 'Bb', 'F', 'A'] * 2
    bell, b808, drums, pad = (Track(n) for _ in range(4))
    riff = [(0, 74), (3, 77), (6, 76), (8, 74), (10, 72), (12, 69), (14, 72)]   # the cowbell hook (D minor)
    riff_b = [(0, 74), (3, 77), (6, 79), (8, 77), (10, 76), (12, 74), (14, 76)]
    for b in range(bars):
        r = riff if b % 4 < 2 else riff_b
        if b < 2:
            continue
        for s, p in r:
            m = st(2)
            t = np.arange(m) / SR
            f = hz(p)
            sig = (pulse(np.full(m, f), 0.5) + pulse(np.full(m, f * 1.48), 0.5)) * np.exp(-t * 16)   # two detuned squares: cowbell
            bell.add(st(b * 16 + s), lowpass(sig, 3200) * 0.5)
    for b, name in enumerate(prog):                          # 808s: long, distorted, sliding up into the next root
        if b < 4 and b % 2:
            continue
        r = chord(name, 26)[0]
        nxt = chord(prog[(b + 1) % len(prog)], 26)[0]
        for s, ln in ((0, 7), (8, 6), (14, 2)):
            m = st(ln)
            t = np.arange(m) / SR
            f = hz(r) * np.ones(m)
            if s == 14:
                f = hz(r) * (hz(nxt) / hz(r)) ** np.minimum(1, t / (m / SR))
            sig = np.tanh(2.6 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t * 1.8) * np.minimum(1, t / 0.004)
            b808.add(st(b * 16 + s), sig)
    for b, name in enumerate(prog):                          # low pad, a dark saw filtered right down
        ch = chord(name, 50)
        m = st(16)
        t = np.arange(m) / SR
        saw = sum(sum(np.sin(2 * np.pi * hz(p) * k * t) / k for k in range(1, 7)) for p in ch)
        pad.add(st(b * 16), lowpass(saw, 900) * np.minimum(1, t / 0.3) * np.minimum(1, (t[-1] - t) / 0.2 + 0.1) / 6)
    for b in range(bars):
        if b >= 2:
            for s in (0, 6, 10):                             # kick
                m = st(3)
                t = np.arange(m) / SR
                drums.add(st(b * 16 + s), np.sin(2 * np.pi * np.cumsum(50 + 110 * np.exp(-t * 40)) / SR) * np.exp(-t * 9))
            for s in (4, 12):                                # clap
                m = st(3)
                t = np.arange(m) / SR
                env = np.exp(-t * 18) * (1 + 0.6 * (np.exp(-((t - 0.011) * 420) ** 2) + np.exp(-((t - 0.022) * 420) ** 2)))
                drums.add(st(b * 16 + s), lowpass(nrng.uniform(-1, 1, m), 4500) * env * 0.9)
        roll = (b % 4 == 3)
        for s in range(16):                                  # hats: 16ths, rolling into triplet 32nds at the end of a phrase
            if roll and s >= 12:
                for k in range(3):
                    m = st(0.33)
                    t = np.arange(m) / SR
                    drums.add(st(b * 16 + s) + k * m, np.diff(nrng.uniform(-1, 1, m), prepend=0) * np.exp(-t * 90) * 0.28)
                continue
            m = st(1)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), np.diff(nrng.uniform(-1, 1, m), prepend=0) * np.exp(-t * 80) * (0.3 if s % 2 == 0 else 0.16))
    return finish(bell.buf * 0.26 + b808.buf * 0.32 + pad.buf * 0.2 + drums.buf * 0.34, target_rms=0.168)


# ---- pinball ----
def render_pinball(seed):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    bars = 16
    n, st = steps(150, bars)
    prog = ['A', 'E', 'F#m', 'D', 'A', 'E', 'D', 'E', 'F#m', 'D', 'A', 'E', 'D', 'E', 'A', 'A']
    chords = [chord(c, 57) for c in prog]
    arp, lead, bass, drums, blip = (Track(n) for _ in range(5))
    scale = [69, 71, 73, 76, 78, 81, 83, 85, 88]            # A major pentatonic
    for b, ch in enumerate(chords):                          # 16th arps up and down the chord, an octave up
        seq = [p + 12 for p in ch] + [ch[0] + 24, ch[2] + 12]
        for k in range(16):
            m = st(1)
            sig = pulse(np.full(m, hz(seq[[0, 1, 2, 3, 4, 3, 2, 1][k % 8]])), 0.125) * envelope(m, attack=0.001, decay=0.05, sustain=0.35, release=0.005)
            arp.add(st(b * 16 + k), sig)
    a_line = melody(rng, chords[:4], scale, density=0.7)
    b_line = melody(rng, chords[8:12], scale, density=0.7)
    for bar0, line in ((0, a_line), (4, a_line), (8, b_line), (12, a_line)):
        for s, ln, p in line:
            m = st(ln)
            t = np.arange(m) / SR
            f = np.full(m, hz(p)) * np.where(t > 0.12, 1 + 0.01 * np.sin(2 * np.pi * 6 * t), 1.0)
            lead.add(st(bar0 * 16 + s), pulse(f, 0.25) * envelope(m, attack=0.003, decay=0.12, sustain=0.55, release=0.03))
    for b, ch in enumerate(chords):                          # bass: octave-jumping 8ths
        r = ch[0] - 24
        for k in range(8):
            m = st(2) - 1
            bass.add(st(b * 16 + k * 2), triangle4(np.full(m, hz(r + (12 if k % 2 else 0)))) * envelope(m, attack=0.002, decay=0.06, sustain=0.6, release=0.01))
    for b in range(bars):
        for s in (0, 8):
            m = st(2)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), np.sin(2 * np.pi * np.cumsum(60 + 140 * np.exp(-t * 45)) / SR) * np.exp(-t * 14))
        for s in (4, 12):
            m = st(2)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), crush(nrng.uniform(-1, 1, m) * np.exp(-t * 22), keep=3, bits=4) * 0.6)
        for s in range(2, 16, 4):
            m = st(1)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), np.diff(nrng.uniform(-1, 1, m), prepend=0) * np.exp(-t * 60) * 0.25)
        for s in sorted(rng.sample(range(16), 2)):           # bumper blips: quick rising pings
            m = st(1)
            t = np.arange(m) / SR
            f = 900 * 2 ** (t * 18)
            blip.add(st(b * 16 + s), pulse(f, 0.5) * np.exp(-t * 30) * 0.5)
    return finish(arp.buf * 0.16 + lead.buf * 0.3 + bass.buf * 0.3 + drums.buf * 0.34 + blip.buf * 0.1, target_rms=0.119)


# ---- rally ----
def render_rally(seed):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    bars = 16
    n, st = steps(152, bars)
    prog = ['Em', 'C', 'D', 'Em', 'Em', 'C', 'D', 'B', 'C', 'D', 'Em', 'Em', 'C', 'D', 'B', 'B']
    gtr, bass, hook, drums = (Track(n) for _ in range(4))
    chug = [0, 2, 3, 6, 8, 10, 11, 14]                      # the palm-muted 8ths with a push before the beat
    for b, name in enumerate(prog):
        r = chord(name, 40)[0]
        for s in range(16):
            if s not in chug and not (b % 4 == 3 and s in (12, 13, 15)):
                continue
            ln = 1 if s % 2 else 2
            m = st(ln)
            t = np.arange(m) / SR
            sig = sum(sum(np.sin(2 * np.pi * hz(p) * k * t * (1 + 0.003 * j)) / k for k in range(1, 6)) for j, p in enumerate((r, r + 7, r + 12)))
            sig = np.tanh(3.2 * sig) * np.exp(-t * (14 if s % 4 else 7)) * np.minimum(1, t / 0.003)   # overdrive, muted decay
            gtr.add(st(b * 16 + s), lowpass(sig, 2600) * 0.6)
        for k in range(8):                                    # slap bass: root and octave, a ghost note before the 3
            m = st(2) - 1
            t = np.arange(m) / SR
            p = r - 12 + (12 if k in (3, 7) else 0)
            sig = (np.sin(2 * np.pi * hz(p) * t) + 0.5 * np.sin(4 * np.pi * hz(p) * t) * np.exp(-t * 30)) * np.exp(-t * 6)
            bass.add(st(b * 16 + k * 2), sig * np.minimum(1, t / 0.002))
    scale = [64, 66, 67, 69, 71, 74, 76, 78, 79]             # E minor, up an octave
    line_a = melody(rng, [chord(c, 64) for c in prog[:4]], scale, density=0.62)
    line_b = melody(rng, [chord(c, 64) for c in prog[8:12]], scale, density=0.7)
    for bar0, line in ((4, line_a), (8, line_b), (12, line_a)):
        for s, ln, p in line:
            m = st(ln)
            t = np.arange(m) / SR
            f = np.full(m, hz(p)) * np.where(t > 0.1, 1 + 0.008 * np.sin(2 * np.pi * 5.5 * t), 1.0)
            ph = 2 * np.pi * np.cumsum(f) / SR
            brass = np.sin(ph + (1.6 * np.exp(-t * 3) + 0.6) * np.sin(ph))   # FM brass: bright attack, mellows out
            hook.add(st(bar0 * 16 + s), brass * envelope(m, attack=0.01, decay=0.15, sustain=0.7, release=0.04))
    for b in range(bars):
        for s in (0, 7, 10):                                  # kick
            m = st(3)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), np.sin(2 * np.pi * np.cumsum(48 + 120 * np.exp(-t * 38)) / SR) * np.exp(-t * 10))
        for s in (4, 12):                                     # snare: tone plus noise, a fill on the last bar of a phrase
            m = st(3)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), (0.5 * np.sin(2 * np.pi * 190 * t) + lowpass(nrng.uniform(-1, 1, m), 5000)) * np.exp(-t * 16) * 0.8)
        if b % 4 == 3:
            for s in (13, 14, 15):
                m = st(1)
                t = np.arange(m) / SR
                drums.add(st(b * 16 + s), lowpass(nrng.uniform(-1, 1, m), 5000) * np.exp(-t * 20) * 0.55)
        for s in range(0, 16, 2):                             # hats on the 8ths, open on the off-beat of 4
            m = st(2 if s == 14 else 1)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), np.diff(nrng.uniform(-1, 1, m), prepend=0) * np.exp(-t * (18 if s == 14 else 70)) * 0.22)
        if b % 4 == 0:                                        # crash at the top of every phrase
            m = st(16)
            t = np.arange(m) / SR
            drums.add(st(b * 16), np.diff(nrng.uniform(-1, 1, m), prepend=0) * np.exp(-t * 2.2) * 0.2)
    return finish(gtr.buf * 0.26 + bass.buf * 0.3 + hook.buf * 0.24 + drums.buf * 0.36, target_rms=0.15)


def saw(f, t, k=8):
    return sum(np.sin(2 * np.pi * f * j * t) / j for j in range(1, k + 1))


# ---- lounge ----
def render_lounge(seed):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    bars = 16
    n, st = steps(96, bars)
    prog = ['Dm7', 'G7', 'Cmaj7', 'Am7', 'Dm7', 'G7', 'Em7', 'A7', 'Dm7', 'G7', 'Cmaj7', 'Fmaj7', 'Em7', 'A7', 'Dm7', 'G7']
    keys, bass, drums, horn = (Track(n) for _ in range(4))
    sw = 0.17                                                  # how far the swung 8ths lean

    def at(b, s):                                              # a 16th-grid step, swung on the off 8ths
        return st(b * 16 + s) + (st(sw * 2) if s % 4 == 2 else 0)
    for b, name in enumerate(prog):                            # electric piano comping: on 1 and the and-of-2
        ch = chord(name, 55)
        for s, ln in ((0, 6), (6, 9)):
            m = st(ln)
            t = np.arange(m) / SR
            sig = sum(fm(hz(p) * (1 + 0.0015 * k), m, 1.0, 0.7 * np.exp(-t * 4) + 0.1) for k, p in enumerate(ch))
            keys.add(at(b, s), sig * np.exp(-t * 1.6) * np.minimum(1, t / 0.006) / len(ch))
    for b, name in enumerate(prog):                            # walking bass: root, chord tones, a step into the next root
        ch = chord(name, 36)
        nxt = chord(prog[(b + 1) % len(prog)], 36)[0]
        walk = [ch[0], ch[1] if rng.random() < 0.5 else ch[2], ch[2] if rng.random() < 0.5 else ch[0] + 12, nxt + (1 if rng.random() < 0.5 else -1)]
        for q, p in enumerate(walk):
            m = st(4) - 1
            t = np.arange(m) / SR
            sig = (np.sin(2 * np.pi * hz(p) * t) + 0.3 * np.sin(4 * np.pi * hz(p) * t) * np.exp(-t * 12)) * np.exp(-t * 3.2) * np.minimum(1, t / 0.004)
            bass.add(st(b * 16 + q * 4), sig)
    for b in range(bars):
        for s in range(0, 16, 2):                              # ride: ding, ding-a, swung
            if s % 4 == 2 and s not in (6, 14):
                continue
            m = st(3)
            t = np.arange(m) / SR
            ride = sum(np.sin(2 * np.pi * f * t) for f in (3150, 4420, 5870, 7310)) / 4 * 0.5 + np.diff(nrng.uniform(-1, 1, m), prepend=0) * 0.5
            drums.add(at(b, s), ride * np.exp(-t * 9) * (0.22 if s % 4 == 0 else 0.15))
        for s in (4, 12):                                      # brushes: a soft swish on 2 and 4
            m = st(4)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), lowpass(nrng.uniform(-1, 1, m), 2600) * np.exp(-((t - 0.05) / 0.06) ** 2) * 0.35)
        m = st(3)
        t = np.arange(m) / SR
        drums.add(st(b * 16), np.sin(2 * np.pi * np.cumsum(55 + 40 * np.exp(-t * 30)) / SR) * np.exp(-t * 10) * 0.45)   # a feathered kick
    scale = [69, 71, 72, 74, 76, 77, 79, 81]
    for bar0 in (4, 12):                                       # the muted horn takes two four-bar turns
        line = melody(rng, [chord(c, 64) for c in prog[bar0:bar0 + 4]], scale, density=0.5)
        for s, ln, p in line:
            m = st(ln + 1)
            t = np.arange(m) / SR
            f = np.full(m, hz(p)) * (1 + 0.012 * np.sin(2 * np.pi * 5 * t) * np.minimum(1, t / 0.25))
            ph = 2 * np.pi * np.cumsum(f) / SR
            sig = np.sin(ph + (0.9 + 0.5 * np.exp(-t * 6)) * np.sin(ph)) * envelope(m, attack=0.04, decay=0.2, sustain=0.6, release=0.08)
            horn.add(st(bar0 * 16 + s) + (st(sw * 2) if s % 4 == 2 else 0), lowpass(sig, 2400))
    mix = keys.buf * 0.4 + bass.buf * 0.42 + drums.buf * 0.34 + horn.buf * 0.3
    return finish(lowpass(mix, 7000), target_rms=0.14)


# ---- nightdrive ----
def render_nightdrive(seed):
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    bars = 16
    n, st = steps(108, bars)
    prog = ['Am', 'F', 'C', 'G'] * 4
    bass, pad, arp, lead, drums = (Track(n) for _ in range(5))
    for b, name in enumerate(prog):
        r = chord(name, 33)[0]
        for k in range(8):                                     # octave-jumping 8th saw bass
            m = st(2) - 1
            t = np.arange(m) / SR
            p = r + (12 if k % 2 else 0)
            sig = lowpass(saw(hz(p), t, 10), 900) * envelope(m, attack=0.004, decay=0.1, sustain=0.7, release=0.02)
            bass.add(st(b * 16 + k * 2), sig * (0.55 if k % 2 == 0 else 1.0))
        ch = chord(name, 57)                                   # wide pad: three detuned saws a note, slow swell
        m = st(16)
        t = np.arange(m) / SR
        sig = sum(saw(hz(p) * d, t, 6) for p in ch for d in (0.996, 1.0, 1.004))
        pad.add(st(b * 16), lowpass(sig, 1500) * np.minimum(1, t / 0.4) * np.minimum(1, (t[-1] - t) / 0.3 + 0.05) / 9)
        seq = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24]  # glassy 16th arp
        for k in range(16):
            m = st(1)
            t = np.arange(m) / SR
            arp.add(st(b * 16 + k), fm(hz(seq[k % 4]), m, 3.0, 0.8 * np.exp(-t * 30)) * np.exp(-t * 14))
    scale = [69, 71, 72, 74, 76, 77, 79, 81, 84]
    hook = melody(rng, [chord(c, 64) for c in prog[:4]], scale, density=0.55)
    for bar0 in (8, 12):                                       # the lead comes in for the second half
        for s, ln, p in hook:
            m = st(ln + 1)
            t = np.arange(m) / SR
            f = hz(p) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.3))
            sig = sum(lowpass(saw(f * d, t, 10), 2600) for d in (0.997, 1.003)) / 2
            lead.add(st(bar0 * 16 + s), sig * envelope(m, attack=0.02, decay=0.25, sustain=0.65, release=0.1))
    for b in range(bars):
        for s in (0, 4, 8, 12):                                # four on the floor
            m = st(4)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), np.sin(2 * np.pi * np.cumsum(45 + 130 * np.exp(-t * 35)) / SR) * np.exp(-t * 7))
        for s in (4, 12):                                      # the big gated snare: a hard body, then a washed tail cut short
            m = st(8)
            t = np.arange(m) / SR
            body = (lowpass(nrng.uniform(-1, 1, m), 6000) + 0.6 * np.sin(2 * np.pi * 185 * t)) * np.exp(-t * 18)
            tail = lowpass(nrng.uniform(-1, 1, m), 3000) * np.exp(-t * 5) * (t < 0.32) * 0.5
            drums.add(st(b * 16 + s), (body + tail) * 0.7)
        for s in range(2, 16, 4):                              # open hats on the offbeats
            m = st(2)
            t = np.arange(m) / SR
            drums.add(st(b * 16 + s), np.diff(nrng.uniform(-1, 1, m), prepend=0) * np.exp(-t * 22) * 0.2)
    side = np.ones(n)                                          # sidechain pump: the music ducks with every kick
    for b in range(bars):
        for s in (0, 4, 8, 12):
            a = st(b * 16 + s)
            k = min(st(4), n - a)
            side[a:a + k] = np.minimum(side[a:a + k], 1 - 0.55 * np.exp(-np.arange(k) / SR * 9))
    mix = (bass.buf * 0.34 + pad.buf * 0.3 + arp.buf * 0.1 + lead.buf * 0.24) * side + drums.buf * 0.36
    return finish(mix, target_rms=0.15)


STYLES = {'island': render_island, 'tape': render_tape, 'garage': render_garage, 'pinball': render_pinball, 'rally': render_rally, 'lounge': render_lounge, 'nightdrive': render_nightdrive}
