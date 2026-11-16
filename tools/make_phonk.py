"""vibecheck drift phonk: an original phonk loop for the start-screen music slot.

Everything's synthesized (same toolbox as make_synth.py): the cowbell riff is two
detuned square waves through a band-pass, the 808 is a sine that dives an octave on
every hit and gets driven into a tanh until it growls, snare/clap on the 3 for that
half-time drag, 16th hats with triplet rolls at the turnarounds, a dark bell pad
underneath and a little vinyl dust on top. F minor, i-VI-VII-V (Fm Db Eb C).

64 bars at ~140 BPM; the intro is cowbell + dust only, so the track eases in every
time it starts, and the outro filters back down into that intro, so it loops clean.
--loops writes the loop N times back to back (the FMOD bank wants one long sample).

python -I tools/make_phonk.py <out.wav> [--bpm 140] [--loops 2] [--seed 3]
"""
import argparse
import os
import sys

import numpy as np
from scipy.io import wavfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_synth import SR, midi_hz, saw, lowpass, highpass, env_adsr, place, reverb_ir  # noqa: E402
from scipy.signal import fftconvolve, butter, sosfilt  # noqa: E402

BARS = 64
PROG = [41, 37, 39, 36]                     # roots: F, Db, Eb, C (midi, octave 2)
MINOR = [0, 3, 5, 7, 10]                    # F minor pentatonic for the cowbell


def bandpass(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)


def square(f, t):
    return np.sign(np.sin(2 * np.pi * f * t))


def cowbell(f, n, rng):
    t = np.arange(n) / SR
    v = square(f, t) + 0.7 * square(f * 1.4836, t)            # the classic 808 cowbell interval
    v = bandpass(v, 650, 4200)
    return v * (np.exp(-t / 0.07) * 0.75 + np.exp(-t / 0.3) * 0.25)


def eight08(f, n, drive=3.5):
    t = np.arange(n) / SR
    glide = f * (1 + 1.0 * np.exp(-t / 0.045))                # starts an octave up, dives into the note
    v = np.sin(2 * np.pi * np.cumsum(glide) / SR) * np.exp(-t / 0.55)
    v = np.tanh(v * drive) / np.tanh(drive)
    return lowpass(v, 1800)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--bpm', type=float, default=140.0)
    ap.add_argument('--loops', type=int, default=1)
    ap.add_argument('--seed', type=int, default=3)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)

    beat = SR * 60 / a.bpm
    bar = beat * 4
    six = beat / 4
    L = int(round(BARS * bar))
    N = 2 * L                                      # two passes, keep the second (tails wrap)
    bpos = (np.arange(N) / bar) % BARS
    drums_on = ((bpos >= 8) & (bpos < 32)) | ((bpos >= 40) & (bpos < 60))
    kick_on = ((bpos >= 16) & (bpos < 32)) | ((bpos >= 40) & (bpos < 60))
    cut = np.interp(bpos, [0, 8, 16, 32, 36, 40, 60, 64], [900, 1800, 6000, 6000, 2200, 6500, 6500, 900])

    def section(s):
        return bpos[min(int(s), N - 1)]

    # --- cowbell riff: 2-bar call/answer in 16ths, octave lift in the second drop
    riff = [(0, 3), (3, 2), (6, 3), (8, 4), (10, 2), (12, 1), (14, 0),
            (16, 3), (19, 2), (22, 1), (24, 2), (26, 3), (28, 4), (30, 2)]
    bells = np.zeros(N)
    for rep in range(int(2 * BARS / 2)):
        for i16, deg in riff:
            s = int(rep * 2 * bar + i16 * six)
            b = section(s)
            root = 77 + (12 if b >= 40 else 0)                   # F5, F6 in drop two
            f = midi_hz(root + MINOR[deg] - 12 * (deg > 3))
            v = cowbell(f, int(six * 3), rng)
            fc = float(cut[min(s, N - 1)])
            place(bells, lowpass(v, max(fc, 1200)) * 0.16, s)
    # --- 808: root on 1, a syncopated hit on the 'and' of 2, pickup into the next bar
    bass = np.zeros(N)
    for bi in range(2 * BARS):
        root = PROG[bi % 4]
        for off, mult in ((0, 1.0), (1.5, 0.9), (3.25, 0.7)):
            s = int(bi * bar + off * beat)
            if not drums_on[min(s, N - 1)]:
                continue
            note = root + (12 if off == 3.25 else 0)
            place(bass, eight08(midi_hz(note), int(beat * 1.6)) * 0.42 * mult, s)
    # --- drums
    drums = np.zeros(N)
    kt = np.arange(int(0.3 * SR)) / SR
    kick = np.sin(2 * np.pi * np.cumsum(48 + 140 * np.exp(-kt / 0.03)) / SR) * np.exp(-kt / 0.13)
    kick = np.tanh(kick * 2.2) / np.tanh(2.2)
    sn = int(0.28 * SR)
    snare = (highpass(lowpass(rng.standard_normal(sn), 9000), 1500) * np.exp(-np.arange(sn) / SR / 0.09)
             + 0.5 * np.sin(2 * np.pi * 190 * np.arange(sn) / SR) * np.exp(-np.arange(sn) / SR / 0.05))
    hn = int(0.06 * SR)
    hat = highpass(rng.standard_normal(hn), 8000) * np.exp(-np.arange(hn) / SR / 0.018)
    ohn = int(0.25 * SR)
    ohat = highpass(rng.standard_normal(ohn), 7000) * np.exp(-np.arange(ohn) / SR / 0.09)
    for bi in range(2 * BARS):
        s0 = int(bi * bar)
        if not drums_on[min(s0, N - 1)]:
            continue
        if kick_on[min(s0, N - 1)]:
            for off in (0, 2.75, 3.5 if bi % 2 else None):
                if off is not None:
                    place(drums, kick * 0.6, int(s0 + off * beat))
        place(drums, snare * 0.32, int(s0 + 2 * beat))                  # half-time snare on 3
        for k in range(16):                                             # 16th hats, accent on the offbeats
            place(drums, hat * (0.1 if k % 2 else 0.06), int(s0 + k * six))
        place(drums, ohat * 0.07, int(s0 + 1.5 * beat))
        if bi % 4 == 3:                                                 # triplet roll into the next phrase
            for k in range(6):
                place(drums, hat * 0.09, int(s0 + 3 * beat + k * beat / 6))
    # --- dark bell pad (detuned saws, slow), sits under everything
    pad = np.zeros(N)
    for bi in range(2 * BARS):
        root = PROG[bi % 4] + 24
        n = int(bar * 1.5)
        tt = np.arange(n) / SR
        v = sum(saw(midi_hz(root + iv) * d, tt) for iv in (0, 3, 7) for d in (0.997, 1.003))
        v *= env_adsr(n, 0.5, 0.5, 0.7, 0.8, int(bar))
        place(pad, lowpass(v, 900) * 0.05, int(bi * bar))
    # --- vinyl dust
    dust = highpass(rng.standard_normal(N) * (rng.random(N) > 0.9995) * 0.6, 2000) + highpass(rng.standard_normal(N), 3000) * 0.004

    ir = reverb_ir(2.2, 2.6, rng, 1)
    wet = fftconvolve(bells * 0.6 + pad + drums * 0.05, ir)[:N]
    left = bells * 0.9 + bass + drums + pad * 1.1 + dust + wet * 0.3 + np.roll(bells, int(beat * 0.75)) * 0.18
    right = bells * 1.1 + bass + drums + pad * 0.9 + dust + wet * 0.3 + np.roll(bells, int(beat * 0.5)) * 0.18
    out = np.stack([left[L:], right[L:]], axis=1)
    out = highpass(out.T, 30).T
    out = np.tanh(out * 1.8) / np.tanh(1.8)
    out *= 10 ** (-1.0 / 20) / np.max(np.abs(out))
    out = np.tile(out, (a.loops, 1))
    wavfile.write(a.out, SR, (out * 32767).astype(np.int16))
    rms = 20 * np.log10(np.sqrt(np.mean(out ** 2)))
    print(f'wrote {a.out}: {len(out) / SR:.2f} s ({a.loops} x {L / SR:.2f} s), {BARS} bars at {a.bpm} BPM, RMS {rms:.1f} dBFS')


if __name__ == '__main__':
    main()
