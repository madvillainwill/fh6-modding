"""Swatchbin (burG) texture helpers: read the header, wrap the pixel data in a DDS
so ffmpeg can decode it, and write a changed pixel block back.

Header facts (from the game's files): magic 'burG', 140-byte header, width/height
u32 at +76/+80, format byte at +0x5B (4 = RGBA8; 6 = 1 byte/pixel block format).

python -I tools/swatchbin.py info <file.swatchbin>
python -I tools/swatchbin.py dds  <file.swatchbin> <out.dds> --fourcc DXT5|DX10:98
"""
import struct
import sys

HDR = 140


def info(data):
    if data[:4] != b'burG':
        raise ValueError('not a swatchbin (no burG magic)')
    w, h = struct.unpack_from('<II', data, 76)
    return {'width': w, 'height': h, 'format': data[0x5B], 'payload': len(data) - HDR}


def dds_header(w, h, fourcc, dxgi=None):
    # DDSD_CAPS|HEIGHT|WIDTH|PIXELFORMAT|LINEARSIZE
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000
    linear = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * 16
    pf = struct.pack('<II4s5I', 32, 0x4, fourcc, 0, 0, 0, 0, 0)
    hdr = struct.pack('<4sIIIIIII', b'DDS ', 124, flags, h, w, linear, 0, 1) + b'\0' * 44 + pf + struct.pack('<5I', 0x1000, 0, 0, 0, 0)
    if fourcc == b'DX10':
        hdr += struct.pack('<5I', dxgi, 3, 0, 1, 0)   # DIMENSION_TEXTURE2D, arraySize 1
    return hdr


if __name__ == '__main__':
    cmd, path = sys.argv[1], sys.argv[2]
    data = open(path, 'rb').read()
    i = info(data)
    if cmd == 'info':
        print(i)
    elif cmd == 'dds':
        fc = sys.argv[sys.argv.index('--fourcc') + 1]
        if fc.startswith('DX10:'):
            hdr = dds_header(i['width'], i['height'], b'DX10', int(fc[5:]))
        else:
            hdr = dds_header(i['width'], i['height'], fc.encode())
        open(sys.argv[3], 'wb').write(hdr + data[HDR:])
        print('wrote', sys.argv[3])
