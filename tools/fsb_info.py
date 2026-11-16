"""Peek inside an FMOD .bank: RIFF chunk tree, then the FSB5 sample bank inside it
(codec, rate, channels, sample count, data size). Read-only.

python -I tools/fsb_info.py <file.bank>
"""
import struct
import sys

CODECS = {0: 'none', 1: 'PCM8', 2: 'PCM16', 3: 'PCM24', 4: 'PCM32', 5: 'PCMFLOAT', 6: 'GCADPCM', 7: 'IMAADPCM',
          8: 'VAG', 9: 'HEVAG', 10: 'XMA', 11: 'MPEG', 12: 'CELT', 13: 'AT9', 14: 'XWMA', 15: 'VORBIS', 16: 'FADPCM', 17: 'OPUS'}
RATES = {1: 8000, 2: 11000, 3: 11025, 4: 16000, 5: 22050, 6: 24000, 7: 32000, 8: 44100, 9: 48000, 10: 96000}


def walk(d, off, end, depth, found):
    while off + 8 <= end:
        cid = d[off:off + 4]
        size = struct.unpack_from('<I', d, off + 4)[0]
        label = cid.decode('latin1')
        extra = ''
        if cid in (b'RIFF', b'LIST'):
            extra = ' ' + d[off + 8:off + 12].decode('latin1')
            print('  ' * depth + f'{label}{extra} @0x{off:X} size {size}')
            walk(d, off + 12, off + 8 + size, depth + 1, found)
        else:
            print('  ' * depth + f'{label} @0x{off:X} size {size}')
            if cid == b'SND ':
                found.append((off + 8, size))
        off += 8 + size + (size & 1)


def fsb5(d, base):
    i = d.find(b'FSB5', base)
    print(f'FSB5 at 0x{i:X} (SND data starts 0x{base:X}, padding {i - base})')
    ver, nsamp, shsize, ntsize, dsize, mode = struct.unpack_from('<6I', d, i + 4)
    hdr = 0x3C if ver == 1 else 0x40
    print(f'  version {ver}, {nsamp} sample(s), sample headers {shsize} B, names {ntsize} B, data {dsize} B, codec {CODECS.get(mode, mode)}')
    p = i + hdr
    for s in range(nsamp):
        raw = struct.unpack_from('<Q', d, p)[0]
        p += 8
        nextc = raw & 1
        rate = RATES.get((raw >> 1) & 0xF, '?')
        ch = ((raw >> 5) & 1) + 1
        doff = ((raw >> 6) & 0xFFFFFFF) * 32
        samples = (raw >> 34) & 0x3FFFFFFF
        print(f'  sample {s}: {rate} Hz, {ch} ch, data offset {doff}, {samples} frames ({samples / rate if rate != "?" else 0:.2f} s)')
        while nextc:
            c = struct.unpack_from('<I', d, p)[0]
            nextc = c & 1
            csize = (c >> 1) & 0xFFFFFF
            ctype = (c >> 25) & 0x7F
            print(f'    chunk type {ctype} size {csize}' + (f' (loop {struct.unpack_from("<II", d, p + 4)})' if ctype == 3 else ''))
            p += 4 + csize
    return i, hdr


def main():
    d = open(sys.argv[1], 'rb').read()
    print(f'{sys.argv[1]}: {len(d)} bytes')
    found = []
    walk(d, 0, len(d), 0, found)
    for base, size in found:
        fsb5(d, base)


if __name__ == '__main__':
    main()
