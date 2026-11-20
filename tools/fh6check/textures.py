"""Checks for .swatchbin textures: a ForzaTech 'burG' bundle holding one texture blob.

check_swatchbin(data, stock_data=None, file_size=None) -> [(level, message)], level 'fail' / 'warn' / 'info'.
check_swatchbin_path(path, stock_path=None, header_only=False) does the same straight from files.
parse_swatchbin(data) -> dict of the header fields.
Nothing in here goes looking for the game: hand it the stock bytes and it compares, leave them out and it only
checks the file's own structure.

Layout (all little-endian). Every full-layout header the game ships rebuilds byte for byte from the free fields
marked *, so that's the yardstick: a header that doesn't rebuild is one the game has never seen.

  bundle            0x00 'burG'   0x04 01 01 00 00 (version 1.1)   0x08 u32 H = header size = data offset
                    0x0C u32 file size   0x10 u32 blob count = 1
  blob entry        0x14 'BCXT'   0x18 u8 blob version (0; 2 = compact layout)  0x19 u8 0   0x1A u16 metadata count = 1
                    0x1C u32 metadata offset = 0x2C   0x20 u32 data offset = H
                    0x24 u32 data size   0x28 u32 data size again
  metadata entry    0x2C 'HCXT'   0x30 u16 (H - 0x34) << 4 (size << 4 | version 0)   0x32 u16 8 (data at 0x2C + 8)
  texture header    0x34 u32 0x38   0x38 u32 0x44 + 12*S   0x3C *GUID[16] (15 zero bytes + 01, or a v4 GUID)
                    0x4C *u32 width   0x50 *u32 height   0x54 *u32 depth   0x58 *u16 S = slices (6 for cubemaps)
                    0x5A *u8 mip count   0x5B *u8 kind (0/1/4/5/6; NOT the format)   0x5C u32 0
                    0x60 *u32 flag   0x64 u32 same flag (0/1)   0x68 u32 0   0x6C u32 0x40   0x70 u32 0x44
  slice table       0x74: S x {u32 *format, u32 0x40 + 12*S + 12*mips*i, u32 0x50 + 12*i (last: 0xFFFFFFFF)}
  mip table         0x74 + 12*S: S*mips x {u32 size, u32 offset into data (running sum), u32 next (last: 0xFFFFFFFF)}
                    one chain over all slices; next = 0x44 + 12*S + 12*(k + 1)
  H = 116 + 12*S*(mips + 1)        (140 for one slice, one mip)
  mip size j = ceil(max(1, w>>j) / b) * ceil(max(1, h>>j) / b) * B * depth   (depth does not halve per mip)
  data size  = S * sum of mip sizes;  file size = H + data size
Format codes (b x b px per B bytes): 0 4x4/8 (BC1), 3 and 4 4x4/8, 2 5 6 7 4x4/16, 9 4x4/16 (BC7),
  10 16 B/px, 11 and 12 8 B/px, 13 4 B/px (RGBA8), 19 and 20 1 B/px.
Next-pointers and the 0x38 pointer count from 0x30, mip list heads from 0x34. No idea why; that's just what
the files hold.
Blob version 2 is a compact layout that stock only uses in WeatherTextures.zip. I haven't mapped it, so those
get their bundle fields checked and nothing more.
The kind byte isn't the format: every kind 1/5 file is a 6-slice cubemap, every kind 6 file a UI texture (UI
zips, cars/*/ui/, stripped thumbnails), and bit 2 just flips between archives of the same content (the sky zips
are all 0/1 or all 4/5). My minimap textures use kind 0 and draw fine in game, so a kind that differs from stock
is only a note.
"""
import os
import struct

HDR_MIN = 140
PLACEHOLDER_GUID = bytes(15) + b'\x01'                 # what the GUID field holds when it isn't a real v4 GUID
# format code -> (block edge in px, bytes per block); edge 1 = uncompressed, so that's bytes per pixel
FORMATS = {0: (4, 8), 2: (4, 16), 3: (4, 8), 4: (4, 8), 5: (4, 16), 6: (4, 16), 7: (4, 16), 9: (4, 16),
           10: (1, 16), 11: (1, 8), 12: (1, 8), 13: (1, 4), 19: (1, 1), 20: (1, 1)}
FORMAT_NAMES = {0: 'BC1', 9: 'BC7', 13: 'RGBA8'}      # only the ones my own decoders and edits back up
KINDS = {0, 1, 4, 5, 6}                                # every value byte 0x5B takes in stock
BC7 = 9
END = 0xFFFFFFFF

_FIELDS = [(0x00, 4, 'magic'), (0x04, 4, 'version'), (0x08, 4, 'header size'), (0x0C, 4, 'file size'),
           (0x10, 4, 'blob count'), (0x14, 4, 'blob tag'), (0x18, 4, 'blob version/metadata count'),
           (0x1C, 4, 'metadata offset'), (0x20, 4, 'data offset'), (0x24, 4, 'data size'), (0x28, 4, 'data size copy'),
           (0x2C, 4, 'metadata tag'), (0x30, 2, 'metadata size'), (0x32, 2, 'metadata data offset'),
           (0x34, 4, 'pointer @0x34'), (0x38, 4, 'mip table pointer'), (0x3C, 16, 'GUID'), (0x4C, 4, 'width'),
           (0x50, 4, 'height'), (0x54, 4, 'depth'), (0x58, 2, 'slices'), (0x5A, 1, 'mip count'), (0x5B, 1, 'kind'),
           (0x5C, 4, 'zero @0x5C'), (0x60, 4, 'flag'), (0x64, 4, 'flag copy'), (0x68, 4, 'zero @0x68'),
           (0x6C, 4, 'pointer @0x6C'), (0x70, 4, 'pointer @0x70')]


def _u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def _u16(b, o):
    return struct.unpack_from('<H', b, o)[0]


def _field_at(off, hdr_size, slices=1, mips=1):
    """Name of the header field at byte off, so a mismatch says where it is instead of just an offset."""
    for o, n, name in _FIELDS:
        if o <= off < o + n:
            return name
    if off >= hdr_size:
        return 'past header'
    rel = off - 0x74
    if rel < 12 * slices:
        return f'slice {rel // 12} ' + ('format', 'mip list head', 'next slice')[rel % 12 // 4]
    k = (rel - 12 * slices) // 12
    return f'slice {k // mips} mip {k % mips} ' + ('size', 'offset', 'next')[(rel - 12 * slices) % 12 // 4]


def mip_bytes(w, h, mip, fmt):
    """Bytes of one mip level of one slice at depth 1."""
    blk, bpb = FORMATS[fmt]
    mw, mh = max(1, w >> mip), max(1, h >> mip)
    return -(-mw // blk) * -(-mh // blk) * bpb


def expected_sizes(w, h, depth, slices, mips, fmt):
    """(header size, [per-mip size incl. depth], data size) for the full (v0) layout."""
    hdr = 116 + 12 * slices * (mips + 1)
    sizes = [mip_bytes(w, h, j, fmt) * depth for j in range(mips)]
    return hdr, sizes, sum(sizes) * slices


def build_header(w, h, depth, slices, mips, kind, flag, fmt, guid):
    """The canonical v0 header for these free fields, the way every stock file has it. Raises struct.error when
    the sizes it works out don't fit the header's fields (a garbage width or slice count does that)."""
    hdr, sizes, data = expected_sizes(w, h, depth, slices, mips, fmt)
    mip_area = 0x44 + 12 * slices
    b = bytearray(b'burG\x01\x01\x00\x00')
    b += struct.pack('<III', hdr, hdr + data, 1)
    b += b'BCXT\x00\x00' + struct.pack('<H', 1) + struct.pack('<IIII', 0x2C, hdr, data, data)
    b += b'HCXT' + struct.pack('<HH', (hdr - 0x34) << 4, 8) + struct.pack('<II', 0x38, mip_area)
    b += guid + struct.pack('<IIIHBB', w, h, depth, slices, mips, kind)
    b += struct.pack('<IIIIII', 0, flag, flag, 0, 0x40, 0x44)
    for i in range(slices):
        b += struct.pack('<III', fmt, mip_area - 4 + 12 * mips * i, 0x50 + 12 * i if i < slices - 1 else END)
    off, n = 0, slices * mips
    for k in range(n):
        b += struct.pack('<III', sizes[k % mips], off, mip_area + 12 * (k + 1) if k < n - 1 else END)
        off += sizes[k % mips]
    return bytes(b)


def parse_swatchbin(data):
    """Header fields as a dict (raises ValueError when there isn't even a bundle header). The texture fields
    (guid, width, height, depth, slices, mips, kind, flag, format) are only there for a v0 blob long enough
    to hold them."""
    if len(data) < 0x34 or bytes(data[:4]) != b'burG':
        raise ValueError('not a swatchbin')
    d = {'header_size': _u32(data, 8), 'file_size_field': _u32(data, 12), 'blob_version': data[0x18],
         'data_size': _u32(data, 0x24)}
    if data[0x18] == 0 and len(data) >= 0x78:
        d.update(guid=bytes(data[0x3C:0x4C]), width=_u32(data, 0x4C), height=_u32(data, 0x50), depth=_u32(data, 0x54),
                 slices=_u16(data, 0x58), mips=data[0x5A], kind=data[0x5B], flag=_u32(data, 0x60),
                 format=_u32(data, 0x74))
    return d


def _desc(p):
    f = p['format']
    return (f"{p['width']}x{p['height']} {FORMAT_NAMES.get(f, 'format %d' % f)} mips {p['mips']}"
            + (f" slices {p['slices']}" if p['slices'] != 1 else '')
            + (f" depth {p['depth']}" if p['depth'] != 1 else ''))


def _self_checks(data, size, full, out):
    """Structure of one file. Returns the parsed fields when the v0 texture header could be read, else None."""
    fail = lambda m: out.append(('fail', m))
    if len(data) < 0x34:
        fail(f'only {len(data)} bytes: too short for a swatchbin header')
        return None
    if bytes(data[:4]) != b'burG':
        fail("no 'burG' magic")
        return None
    if bytes(data[4:8]) != b'\x01\x01\x00\x00':
        fail(f'bundle version bytes {bytes(data[4:8]).hex(" ")}, expected 01 01 00 00')
    hdr = _u32(data, 8)
    if _u32(data, 12) != size:
        fail(f'file size field {_u32(data, 12)} but the file is {size} bytes'
             + (' (truncated?)' if size < _u32(data, 12) else ''))
    if _u32(data, 0x10) != 1:
        fail(f'blob count {_u32(data, 0x10)}, expected 1')
    if bytes(data[0x14:0x18]) != b'BCXT':
        fail(f"blob tag {bytes(data[0x14:0x18])!r}, expected b'BCXT'")
    ver = data[0x18]
    if ver not in (0, 2) or data[0x19] != 0 or _u16(data, 0x1A) != 1:
        fail(f'blob version/metadata count bytes {bytes(data[0x18:0x1C]).hex(" ")}, expected 00 00 01 00')
    if _u32(data, 0x1C) != 0x2C:
        fail(f'metadata offset {_u32(data, 0x1C):#x}, expected 0x2c')
    if _u32(data, 0x20) != hdr:
        fail(f'data offset {_u32(data, 0x20)} differs from header size {hdr}')
    if not 0x34 <= hdr <= size:
        fail(f'header size {hdr} outside 0x34..{size}')
        return None
    ds = _u32(data, 0x24)
    if ds != _u32(data, 12) - hdr or _u32(data, 0x28) != ds:
        fail(f'data size fields {ds}/{_u32(data, 0x28)}, expected {_u32(data, 12) - hdr} '
             f'(file size field - header size)')
    if bytes(data[0x2C:0x30]) != b'HCXT':
        fail(f"metadata tag {bytes(data[0x2C:0x30])!r}, expected b'HCXT'")
    if _u16(data, 0x30) != (hdr - 0x34) << 4 or _u16(data, 0x32) != 8:
        fail(f'metadata entry {bytes(data[0x30:0x34]).hex(" ")}, expected size {hdr - 0x34} << 4 and offset 8')
    if ver == 2:
        out.append(('info', 'compact (blob version 2) texture header, a layout stock only uses in '
                            'WeatherTextures.zip: bundle fields checked, texture fields not'))
        return None
    if ver != 0:
        return None
    if len(data) < hdr or hdr < HDR_MIN:
        fail(f'header size {hdr}: shorter than {HDR_MIN} or not fully present ({len(data)} bytes given)')
        return None
    p = parse_swatchbin(data)
    w, h, depth, s, mips, kind, fmt = (p[k] for k in ('width', 'height', 'depth', 'slices', 'mips', 'kind', 'format'))
    bad = False
    if not (w and h and depth and s and mips):
        fail(f'zero dimension: {w}x{h} depth {depth} slices {s} mips {mips}')
        return None
    full_chain = max(w, h).bit_length()
    if mips > full_chain:
        fail(f'{mips} mips for {w}x{h}: more than the full chain ({full_chain})')
        bad = True
    if fmt not in FORMATS:
        fail(f'format code {fmt} (u32 @0x74) not used by any stock file; size cannot be checked')
        return None
    if kind not in KINDS:
        out.append(('warn', f'kind byte (0x5B) {kind}: stock files only use {sorted(KINDS)}'))
    if _u32(data, 0x60) != _u32(data, 0x64) or _u32(data, 0x60) > 1:
        fail(f'flag fields @0x60/@0x64 = {_u32(data, 0x60)}/{_u32(data, 0x64)}: stock always has two equal 0/1 values')
        bad = True
    exp_hdr, sizes, exp_data = expected_sizes(w, h, depth, s, mips, fmt)
    if hdr != exp_hdr:
        fail(f'header size {hdr}, expected {exp_hdr} = 116 + 12 x {s} slice(s) x ({mips} mips + 1): '
             f'slice/mip count and tables disagree')
        return p
    for i in range(1, s):
        if _u32(data, 0x74 + 12 * i) != fmt:
            fail(f'slice {i} format {_u32(data, 0x74 + 12 * i)} differs from slice 0 format {fmt}')
            bad = True
    if size - hdr != exp_data:
        fail(f'pixel data {size - hdr} bytes, expected {exp_data} for {_desc(p)} '
             f'(file should be {exp_hdr + exp_data} bytes)')
        bad = True
    try:
        canon = build_header(w, h, depth, s, mips, kind, _u32(data, 0x60), fmt, bytes(data[0x3C:0x4C]))
    except struct.error:
        # numbers too big for the header's own fields (a garbage width, say); the size and metadata
        # fails above already say so, and a byte-by-byte diff would only repeat them
        canon = None
    if canon is not None and bytes(data[:hdr]) != canon:
        diff = [i for i in range(hdr) if data[i] != canon[i]]
        # only worth listing fields when nothing above already explains the mismatch
        if not bad and not any(lv == 'fail' for lv, _ in out):
            where = sorted({_field_at(i, hdr, s, mips) for i in diff})
            fail(f'header differs from the canonical layout at {len(diff)} byte(s): {", ".join(where)} '
                 f'(first at {diff[0]:#x})')
    if full and fmt == BC7 and size == hdr + exp_data:
        # every block is 16 bytes and a zero first byte is BC7's reserved mode, which draws as nothing
        reserved = bytes(data[hdr::16]).count(0)
        if reserved:
            out.append(('warn', f'{reserved} BC7 block(s) with the reserved mode (first byte 0), which the D3D BC7 '
                                f'spec decodes as all zeros (transparent black); stock UI and postEffects BC7 '
                                f'textures never have one'))
    return p


def check_swatchbin(data, stock_data=None, file_size=None):
    """Problems in one .swatchbin, as [(level, message)].

    data       whole file (bytes-like). Or only its first bytes (at least the header) with file_size set to the
               real size: then everything but the BC7 block scan still runs.
    stock_data the stock file this one overrides (whole file or at least its header), or None for structure only.
    """
    out = []
    size = len(data) if file_size is None else file_size
    p = _self_checks(data, size, file_size is None, out)
    if stock_data is None:
        return out
    if p is None:
        return out
    try:
        sp = parse_swatchbin(stock_data)
    except ValueError:
        out.append(('info', 'stock copy is not a swatchbin; not compared'))
        return out
    if sp['blob_version'] != 0 or 'format' not in sp:
        if sp['blob_version'] != 0:
            out.append(('warn', f"stock copy uses blob version {sp['blob_version']}, this file 0"))
        else:
            out.append(('warn', f'stock copy is only {len(stock_data)} bytes, too short for its texture header; '
                                f'not compared'))
        return out
    if file_size is None and bytes(data) == bytes(stock_data):
        out.append(('info', 'byte-identical to the stock file: changes nothing, and would hide a game update '
                            'of this texture'))
        return out
    for key, level, what in (('slices', 'warn', 'slice count (cubemap/array shape)'), ('depth', 'warn', 'depth'),
                             ('format', 'warn', 'format code')):
        if p[key] != sp[key]:
            out.append((level, f'{what} {p[key]}, stock {sp[key]}'))
    if (p['width'], p['height']) != (sp['width'], sp['height']):
        out.append(('info', f"size {p['width']}x{p['height']}, stock {sp['width']}x{sp['height']}"))
    if p['mips'] != sp['mips']:
        out.append(('info', f"mip count {p['mips']}, stock {sp['mips']}"))
    if p['kind'] != sp['kind']:
        out.append(('info', f"kind byte (0x5B) {p['kind']}, stock {sp['kind']}"))
    if p['flag'] != sp['flag']:
        out.append(('info', f"flag @0x60 {p['flag']}, stock {sp['flag']}"))
    if p['guid'] != sp['guid']:
        out.append(('info', 'GUID differs from stock'))
    return out


def check_swatchbin_path(path, stock_path=None, header_only=False):
    """check_swatchbin on files. header_only reads just the header (plus the size from the file system), which
    skips only the BC7 block scan; stock_path may also be bytes already read (e.g. a zip entry)."""
    if header_only:
        with open(path, 'rb') as fh:
            size = os.fstat(fh.fileno()).st_size
            data = fh.read(4096)
            hs = _u32(data, 8) if len(data) >= 12 else 0
            if hs > len(data):
                fh.seek(0)
                # capped at the file size: read(n) sets aside n bytes up front, and a garbage header size
                # would have it grab gigabytes to read a few kilobytes
                data = fh.read(min(hs, size))
    else:
        with open(path, 'rb') as fh:
            data = fh.read()
        size = None
    stock = stock_path
    if isinstance(stock_path, str):
        with open(stock_path, 'rb') as fh:
            stock = fh.read()
    return check_swatchbin(data, stock, file_size=size)
