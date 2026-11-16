"""Swatchbin (burG) texture helpers: read the header, and wrap the pixel data in a
DDS header so ffmpeg can decode it.

What we know of the header, all worked out from the game's own files: magic 'burG',
140 bytes long, width/height as u32 at +76/+80, format byte at +0x5B. Format 4 is
RGBA8; 6 is a 1-byte-per-pixel block format, and the map icon sheets decode as BC7.
DXT5 is 1 byte/pixel too, hence the choice of fourcc below: try one, look, try the other.

python -I tools/swatchbin.py info <file.swatchbin>
python -I tools/swatchbin.py dds  <file.swatchbin> <out.dds> --fourcc DXT5|DX10:98
  (DX10:98 = DXGI_FORMAT_BC7_UNORM)
"""
import struct
import sys

HDR = 140


def info(data):
    """Header fields as a dict; payload is everything after the 140-byte header."""
    if data[:4] != b'burG':
        raise ValueError('not a swatchbin (no burG magic)')
    w, h = struct.unpack_from('<II', data, 76)
    return {'width': w, 'height': h, 'format': data[0x5B], 'payload': len(data) - HDR}


def dds_header(w, h, fourcc, dxgi=None):
    """Bare-minimum DDS header for one 2D mip level. The linear size assumes 16 bytes per
    4x4 block (DXT5/BC7); pass fourcc b'DX10' plus a DXGI format number for anything
    the old fourccs can't name."""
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
