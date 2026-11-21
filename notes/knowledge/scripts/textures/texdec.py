"""Vectorised texture decoding for the game's .swatchbin files (numpy only).

decode_bc7(blocks (N,16) uint8) -> (N,4,4,4) RGBA, all eight modes exact (partition and anchor tables below),
                                   reserved mode-8 blocks come out magenta.
decode_bc1(blocks (N,8) uint8)   -> (N,4,4,4) RGBA.
read_swatch(data, max_dim=None)  -> dict(w, h, fmt, mips, rgba (h', w', 4) or None, note, modes Counter)
   max_dim: decode only a strided subset of 4x4 blocks so the result is at most ~2*max_dim px on its long side
   (for thumbnails); None decodes every block of mip 0 / slice 0.
Formats handled (u32 @0x74): 9 BC7, 0 BC1, 13 RGBA8 (byte order R,G,B,A), 19/20 one byte per pixel (shown grey,
alpha 255). Anything else returns rgba None with a note.
"""
import collections
import struct

import numpy as np

# ---- BC7 tables -----------------------------------------------------------------------------------------------
P2_MASKS = [0xCCCC, 0x8888, 0xEEEE, 0xECC8, 0xC880, 0xFEEC, 0xFEC8, 0xEC80, 0xC800, 0xFFEC, 0xFE80, 0xE800, 0xFFE8,
            0xFF00, 0xFFF0, 0xF000, 0xF710, 0x008E, 0x7100, 0x08CE, 0x008C, 0x7310, 0x3100, 0x8CCE, 0x088C, 0x3110,
            0x6666, 0x366C, 0x17E8, 0x0FF0, 0x718E, 0x399C, 0xAAAA, 0xF0F0, 0x5A5A, 0x33CC, 0x3C3C, 0x55AA, 0x9696,
            0xA55A, 0x73CE, 0x13C8, 0x324C, 0x3BDC, 0x6996, 0xC33C, 0x9966, 0x0660, 0x0272, 0x04E4, 0x4E40, 0x2720,
            0xC936, 0x936C, 0x39C6, 0x639C, 0x9336, 0x9CC6, 0x817E, 0xE718, 0xCCF0, 0x0FCC, 0x7744, 0xEE22]
P2 = np.array([[(m >> i) & 1 for i in range(16)] for m in P2_MASKS], np.int64)
P3 = np.array([[int(c) for c in s] for s in (
    "0011001102212222", "0001001122112221", "0000200122112211", "0222002200110111", "0000000011221122",
    "0011001100220022", "0022002211111111", "0011001122112211", "0000000011112222", "0000111111112222",
    "0000111122222222", "0012001200120012", "0112011201120112", "0122012201220122", "0011011211221222",
    "0011200122002220", "0001001101121122", "0111001120012200", "0000112211221122", "0022002200221111",
    "0111011102220222", "0001000122212221", "0000001101220122", "0000110022102210", "0122012200110000",
    "0012001211222222", "0110122112210110", "0000011012211221", "0022110211020022", "0110011020022222",
    "0011012201220011", "0000200022112221", "0000000211221222", "0222002200120011", "0011001200220222",
    "0120012001200120", "0000111122220000", "0120120120120120", "0120201212010120", "0011220011220011",
    "0011112222000011", "0101010122222222", "0000000021212121", "0022112200221122", "0022001100220011",
    "0220122102201221", "0101222222220101", "0000212121212121", "0101010101012222", "0222011102220111",
    "0002111200021112", "0000211221122112", "0222011101110222", "0002111211120002", "0110011001102222",
    "0000000021122112", "0110011022222222", "0022001100110022", "0022112211220022", "0000000000002112",
    "0002000100020001", "0222122202221222", "0101222222222222", "0111201122012220")], np.int64)
A2 = np.array([15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15,
               15, 2, 8, 2, 2, 8, 8, 15, 2, 8, 2, 2, 8, 8, 2, 2,
               15, 15, 6, 8, 2, 8, 15, 15, 2, 8, 2, 2, 2, 15, 15, 6,
               6, 2, 6, 8, 15, 15, 2, 2, 15, 15, 15, 15, 15, 2, 2, 15], np.int64)
A3a = np.array([3, 3, 15, 15, 8, 3, 15, 15, 8, 8, 6, 6, 6, 5, 3, 3,
                3, 3, 8, 15, 3, 3, 6, 10, 5, 8, 8, 6, 8, 5, 15, 15,
                8, 15, 3, 5, 6, 10, 8, 15, 15, 3, 15, 5, 15, 15, 15, 15,
                3, 15, 5, 5, 5, 8, 5, 10, 5, 10, 8, 13, 15, 12, 3, 3], np.int64)
A3b = np.array([15, 8, 8, 3, 15, 15, 3, 8, 15, 15, 15, 15, 15, 15, 15, 8,
                15, 8, 15, 3, 15, 8, 15, 8, 3, 15, 6, 10, 15, 15, 10, 8,
                15, 3, 15, 10, 10, 8, 9, 10, 6, 15, 8, 15, 3, 6, 6, 8,
                15, 3, 15, 15, 15, 15, 15, 15, 15, 15, 15, 15, 3, 15, 15, 8], np.int64)
W = {2: np.array([0, 21, 43, 64]), 3: np.array([0, 9, 18, 27, 37, 46, 55, 64]),
     4: np.array([0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64])}
# mode: subsets, partition bits, rotation bits, index-select bit, colour bits, alpha bits, endpoint p, shared p, ib, ib2
MODES = {0: (3, 4, 0, 0, 4, 0, 1, 0, 3, 0), 1: (2, 6, 0, 0, 6, 0, 0, 1, 3, 0), 2: (3, 6, 0, 0, 5, 0, 0, 0, 2, 0),
         3: (2, 6, 0, 0, 7, 0, 1, 0, 2, 0), 4: (1, 0, 2, 1, 5, 6, 0, 0, 2, 3), 5: (1, 0, 2, 0, 7, 8, 0, 0, 2, 2),
         6: (1, 0, 0, 0, 7, 7, 1, 0, 4, 0), 7: (2, 6, 0, 0, 5, 5, 1, 0, 2, 0)}


def table_selfcheck():
    """Anchor tables must point into their subset; pixel 0 is always subset 0. Returns list of problems."""
    bad = []
    for p in range(64):
        if P2[p, 0] != 0: bad.append(('P2 pixel0', p))
        if P2[p, A2[p]] != 1: bad.append(('A2', p))
        if P3[p, 0] != 0: bad.append(('P3 pixel0', p))
        if P3[p, A3a[p]] != 1: bad.append(('A3a', p))
        if P3[p, A3b[p]] != 2: bad.append(('A3b', p))
        for s in (1, 2):
            if not (P3[p] == s).any(): bad.append(('P3 empty subset', p, s))
        # spec rule (inferred from the tables): the anchor is the first pixel of its subset in a fixed scan order
    return bad


def _bits(blocks):
    return np.unpackbits(blocks, axis=1, bitorder='little').astype(np.int64)   # (N,128)


def _field(bits, pos, n):
    """Fixed-position field for all rows."""
    if n == 0:
        return np.zeros(bits.shape[0], np.int64)
    return (bits[:, pos:pos + n] << np.arange(n)).sum(1)


def _unq(v, n):
    v = v << (8 - n)
    return v | (v >> n)


def _decode_mode(bits, m):
    ns, pb, rb, isb, cb, ab, epb, spb, ib, ib2 = MODES[m]
    N = bits.shape[0]
    pos = m + 1
    part = _field(bits, pos, pb); pos += pb
    rot = _field(bits, pos, rb); pos += rb
    sel = _field(bits, pos, isb); pos += isb
    ne = 2 * ns
    ep = np.zeros((N, ne, 4), np.int64)
    for ch in range(3):
        for e in range(ne):
            ep[:, e, ch] = _field(bits, pos, cb); pos += cb
    if ab:
        for e in range(ne):
            ep[:, e, 3] = _field(bits, pos, ab); pos += ab
    if epb:
        for e in range(ne):
            p = _field(bits, pos, 1); pos += 1
            ep[:, e, :] = (ep[:, e, :] << 1) | p[:, None]
        cbits, abits = cb + 1, (ab + 1 if ab else 0)
    elif spb:
        for s in range(ns):
            p = _field(bits, pos, 1); pos += 1
            for e in (2 * s, 2 * s + 1):
                ep[:, e, :] = (ep[:, e, :] << 1) | p[:, None]
        cbits, abits = cb + 1, (ab + 1 if ab else 0)
    else:
        cbits, abits = cb, ab
    ep[:, :, :3] = _unq(ep[:, :, :3], cbits)
    if ab:
        ep[:, :, 3] = _unq(ep[:, :, 3], abits)
    else:
        ep[:, :, 3] = 255
    # subset of each pixel and anchors
    if ns == 1:
        sub = np.zeros((N, 16), np.int64)
        anchor = np.zeros((N, 16), bool); anchor[:, 0] = True
    elif ns == 2:
        sub = P2[part]
        anchor = np.zeros((N, 16), bool); anchor[:, 0] = True
        anchor[np.arange(N), A2[part]] = True
    else:
        sub = P3[part]
        anchor = np.zeros((N, 16), bool); anchor[:, 0] = True
        anchor[np.arange(N), A3a[part]] = True
        anchor[np.arange(N), A3b[part]] = True
    widths = np.where(anchor, ib - 1, ib)
    starts = pos + np.concatenate([np.zeros((N, 1), np.int64), np.cumsum(widths, 1)[:, :-1]], 1)
    idx1 = np.zeros((N, 16), np.int64)
    for k in range(ib):
        take = np.take_along_axis(bits, np.minimum(starts + k, 127), 1)
        idx1 += np.where(k < widths, take, 0) << k
    pos2 = pos + 16 * ib - ns
    idx2 = None
    if ib2:
        w2 = np.full((N, 16), ib2); w2[:, 0] = ib2 - 1
        st2 = pos2 + np.concatenate([np.zeros((N, 1), np.int64), np.cumsum(w2, 1)[:, :-1]], 1)
        idx2 = np.zeros((N, 16), np.int64)
        for k in range(ib2):
            take = np.take_along_axis(bits, np.minimum(st2 + k, 127), 1)
            idx2 += np.where(k < w2, take, 0) << k
    e0 = np.take_along_axis(ep, (2 * sub)[:, :, None].repeat(4, 2), 1)       # (N,16,4)
    e1 = np.take_along_axis(ep, (2 * sub + 1)[:, :, None].repeat(4, 2), 1)
    out = np.zeros((N, 16, 4), np.int64)
    if ib2:
        cw = np.where(sel[:, None] == 1, W[ib2][idx2], W[ib][idx1])
        aw = np.where(sel[:, None] == 1, W[ib][idx1], W[ib2][idx2])
        out[:, :, :3] = ((64 - cw[:, :, None]) * e0[:, :, :3] + cw[:, :, None] * e1[:, :, :3] + 32) >> 6
        out[:, :, 3] = ((64 - aw) * e0[:, :, 3] + aw * e1[:, :, 3] + 32) >> 6
    else:
        w = W[ib][idx1]
        out = ((64 - w[:, :, None]) * e0 + w[:, :, None] * e1 + 32) >> 6
    if rb:
        for r in (1, 2, 3):
            sel_r = rot == r
            if sel_r.any():
                tmp = out[sel_r, :, r - 1].copy()
                out[sel_r, :, r - 1] = out[sel_r, :, 3]
                out[sel_r, :, 3] = tmp
    return out.astype(np.uint8)


def block_modes(blocks):
    b0 = blocks[:, 0].astype(np.int64)
    m = np.full(len(b0), 8, np.int64)
    for k in range(7, -1, -1):
        m = np.where((b0 >> k) & 1 == 1, k, m)
    return m


def decode_bc7(blocks, chunk=65536):
    blocks = np.ascontiguousarray(blocks, np.uint8).reshape(-1, 16)
    N = len(blocks)
    out = np.zeros((N, 16, 4), np.uint8)
    out[:] = (255, 0, 255, 255)
    modes = block_modes(blocks)
    for s in range(0, N, chunk):
        bl = blocks[s:s + chunk]; md = modes[s:s + chunk]
        bits = _bits(bl)
        for m in range(8):
            sel = np.nonzero(md == m)[0]
            if len(sel):
                out[s + sel] = _decode_mode(bits[sel], m)
    return out.reshape(N, 4, 4, 4), modes


def decode_bc1(blocks):
    blocks = np.ascontiguousarray(blocks, np.uint8).reshape(-1, 8)
    N = len(blocks)
    c0 = blocks[:, 0].astype(np.int64) | (blocks[:, 1].astype(np.int64) << 8)
    c1 = blocks[:, 2].astype(np.int64) | (blocks[:, 3].astype(np.int64) << 8)
    def rgb(c):
        r = (c >> 11) & 31; g = (c >> 5) & 63; b = c & 31
        return np.stack([(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)], 1)
    a, b = rgb(c0), rgb(c1)
    four = (c0 > c1)[:, None]
    pal = np.zeros((N, 4, 4), np.int64)
    pal[:, 0, :3] = a; pal[:, 1, :3] = b; pal[:, :, 3] = 255
    pal[:, 2, :3] = np.where(four, (2 * a + b) // 3, (a + b) // 2)
    pal[:, 3, :3] = np.where(four, (a + 2 * b) // 3, 0)
    pal[:, 3, 3] = np.where(four[:, 0], 255, 0)
    idx = blocks[:, 4:8].astype(np.int64)
    sel = np.stack([(idx[:, i // 4] >> (2 * (i % 4))) & 3 for i in range(16)], 1)
    out = np.take_along_axis(pal, sel[:, :, None].repeat(4, 2), 1)
    return out.reshape(N, 4, 4, 4).astype(np.uint8)


FMT_BLOCK = {0: 8, 3: 8, 4: 8, 2: 16, 5: 16, 6: 16, 7: 16, 9: 16}
FMT_NAME = {0: 'BC1', 9: 'BC7', 13: 'RGBA8', 19: 'R8 (1 B/px, code 19)', 20: 'R8 (1 B/px, code 20)',
            7: 'code 7 (16 B/block, undecoded)'}


def header(data):
    if data[:4] != b'burG':
        return None
    if data[0x18] != 0:
        return dict(blobver=data[0x18])
    H = struct.unpack_from('<I', data, 8)[0]
    w, h, d = struct.unpack_from('<III', data, 0x4C)
    sl = struct.unpack_from('<H', data, 0x58)[0]
    return dict(H=H, w=w, h=h, depth=d, slices=sl, mips=data[0x5A], kind=data[0x5B],
                fmt=struct.unpack_from('<I', data, 0x74)[0], blobver=0)


def read_swatch(data, max_dim=None):
    hd = header(data)
    r = dict(rgba=None, note='', modes=None)
    if hd is None:
        r['note'] = 'not a swatchbin (magic %s)' % data[:4].hex(); return r
    r.update(hd)
    if hd['blobver'] != 0:
        r['note'] = 'blob version %d (compact layout, not decoded)' % hd['blobver']; return r
    w, h, fmt, H = hd['w'], hd['h'], hd['fmt'], hd['H']
    px = np.frombuffer(data, np.uint8, offset=H)
    if fmt in (13, 19, 20):
        bpp = 4 if fmt == 13 else 1
        need = w * h * bpp
        if len(px) < need:
            r['note'] = 'short data'; return r
        img = px[:need].reshape(h, w, bpp)
        step = 1
        if max_dim and max(w, h) > 2 * max_dim:
            step = max(w, h) // (2 * max_dim)
            img = img[::step, ::step]
        if bpp == 1:
            g = img[..., 0]
            img = np.stack([g, g, g, np.full_like(g, 255)], -1)
        r['rgba'] = np.ascontiguousarray(img); r['step'] = step
        return r
    if fmt not in (0, 9):
        r['note'] = 'format %d not decoded' % fmt; return r
    B = FMT_BLOCK[fmt]
    bw, bh = (w + 3) // 4, (h + 3) // 4
    need = bw * bh * B
    if len(px) < need:
        r['note'] = 'short data'; return r
    blocks = px[:need].reshape(bh, bw, B)
    step = 1
    if max_dim and max(w, h) > 2 * max_dim:
        # keep about 2*max_dim px: sample whole blocks
        step = max(1, max(bw, bh) * 4 // (2 * max_dim))
        blocks = blocks[::step, ::step]
    nbh, nbw = blocks.shape[:2]
    flat = blocks.reshape(-1, B)
    if fmt == 9:
        dec, modes = decode_bc7(flat)
        r['modes'] = collections.Counter(modes.tolist())
    else:
        dec = decode_bc1(flat)
    img = dec.reshape(nbh, nbw, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(nbh * 4, nbw * 4, 4)
    if step == 1:
        img = img[:h, :w]
    r['rgba'] = np.ascontiguousarray(img); r['step'] = step
    return r
