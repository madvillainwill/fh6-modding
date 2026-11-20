"""Put our own music in the start-menu music slot (GLB_RadioPressStart.assets.bank).

The game's start-screen music is one long stereo sample in an FSB5 inside this
FMOD bank, and the game fades it out by itself when you hit Continue, which is
exactly the behaviour we want, so we don't fight it, we just swap the sample.

FMOD normally ships Vorbis here, which needs FMOD's own encoder. FSB5 also does
plain PCM16, and FMOD plays that without blinking, so: take the vanilla bank's
metadata as-is, drop in an FSB5 with our track as 48 kHz stereo PCM16, fix the
sizes (RIFF, SND chunk, the SNDH pointer). The silent-menu mod already proved the
game doesn't mind a different length/rate/hash in this bank.

The track is levelled to --rms dBFS so it doesn't blast you, then looped --loops
times so FMOD's own looping lands on our seam.

python -I tools/make_menu_bank.py <vanilla .assets.bank> <track.wav> <out .assets.bank> [--rms -15] [--fade-in 3]
"""
import argparse
import struct

import numpy as np
from scipy.io import wavfile

SND_HDR = 0x24E          # 'SND ' chunk in the vanilla bank (checked below)
FSB_PAD = 10             # FSB5 sits 32-byte aligned at 0x260, 10 bytes into the SND data
SNDH = 0x1F2             # SNDH chunk data: u32 flags, u32 FSB offset, u32 FSB size


def fsb5_pcm16(pcm, rate_index=9):
    n = pcm.shape[0]
    data = pcm.astype('<i2').tobytes()
    data += b'\0' * (-len(data) % 32)
    sample = (0 | (rate_index << 1) | (1 << 5) | (0 << 6) | (n << 34))      # no chunks, 48 kHz, stereo, offset 0
    hdr = (b'FSB5' + struct.pack('<6I', 1, 1, 8, 0, len(data), 2)            # v1, 1 sample, 8 B headers, no names, PCM16
           + struct.pack('<I', 1) + b'\0' * 12 + bytes(16))                 # same shape as the vanilla header
    assert len(hdr) == 0x3C
    return hdr + struct.pack('<Q', sample) + data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('vanilla')
    ap.add_argument('wav')
    ap.add_argument('out')
    ap.add_argument('--rms', type=float, default=-15.0)
    ap.add_argument('--loops', type=int, default=2)
    ap.add_argument('--fade-in', type=float, default=0.0, help='seconds of fade-in at the very start (equal-power curve)')
    ap.add_argument('--gain', type=float, default=1.0, help='extra level after the loudness match (0.5 = half, -6 dB)')
    a = ap.parse_args()
    v = open(a.vanilla, 'rb').read()
    if v[:4] != b'RIFF' or v[8:12] != b'FEV ' or v[SND_HDR:SND_HDR + 4] != b'SND ' or v[SND_HDR + 8 + FSB_PAD:SND_HDR + 12 + FSB_PAD] != b'FSB5':
        raise SystemExit('not the bank layout this was written for (RIFF/FEV, SND at 0x24E, FSB5 at 0x260)')
    if struct.unpack_from('<I', v, SNDH + 4)[0] != SND_HDR + 8 + FSB_PAD:
        raise SystemExit('SNDH offset is not where expected')
    sr, x = wavfile.read(a.wav)
    if sr != 48000 or x.ndim != 2 or x.shape[1] != 2:
        raise SystemExit('need a 48 kHz stereo wav')
    x = x.astype(np.float64) / 32768
    x *= 10 ** (a.rms / 20) / np.sqrt(np.mean(x ** 2))
    if np.max(np.abs(x)) > 0.98:
        x *= 0.98 / np.max(np.abs(x))
    x *= a.gain
    x = np.tile(x, (a.loops, 1))
    if a.fade_in > 0:
        # only the very start of the sample: FMOD loops the whole thing, so it only fades in again
        # after all --loops plays have gone round
        n = min(int(a.fade_in * 48000), x.shape[0])
        x[:n] *= np.sin(np.pi / 2 * np.arange(n) / n)[:, None]
    fsb = fsb5_pcm16(np.round(x * 32767))
    snd = b'SND ' + struct.pack('<I', FSB_PAD + len(fsb)) + b'\0' * FSB_PAD + fsb
    head = bytearray(v[:SND_HDR])
    struct.pack_into('<I', head, SNDH + 8, len(fsb))
    out = head + snd
    if len(out) % 2:
        out += b'\0'
    struct.pack_into('<I', out, 4, len(out) - 8)
    open(a.out, 'wb').write(out)
    print(f'wrote {a.out}: {len(out):,} bytes, {x.shape[0] / 48000:.2f} s PCM16 stereo at {20 * np.log10(np.sqrt(np.mean(x ** 2))):.1f} dBFS RMS')


if __name__ == '__main__':
    main()
