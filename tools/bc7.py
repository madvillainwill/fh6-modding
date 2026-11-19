"""Small BC7 codec in numpy: enough to edit the game's icon textures without dragging
in a texture toolchain.

BC7 packs each 4x4 block into 16 bytes. The lowest set bit of the first byte gives
the mode (0-7), and the modes trade subsets against endpoint precision and index bits.

decode_block(b16) -> (4,4,4) uint8 RGBA for modes 4, 5 and 6, None for the rest.
  Modes 0-3 and 7 have two or three subsets and need the partition tables, which
  this file doesn't carry; approx_block() fills those with the block's mean
  endpoint colour for viewing (exact only for flat blocks).
encode_mode6(rgba44) -> 16 bytes: one subset, RGBA 7.7.7.7 endpoints + p-bits and
  4-bit indices. Plenty for a flat-colour icon. Endpoints come from min/max along
  the principal axis, then all four p-bit combinations are tried and the best kept.
encode_mode5(rgba44) -> 16 bytes: separate colour and alpha indices, for icon edges.
encode_best(rgba44) tries both and keeps whichever decodes closer.

python -I tools/bc7.py runs the self-test.
"""
import numpy as np


class Bits:
    """Bit reader over a block, LSB first, which is how BC7 packs its fields."""
    def __init__(self, b):
        self.v = int.from_bytes(bytes(b), 'little')
        self.p = 0

    def get(self, n):
        r = (self.v >> self.p) & ((1 << n) - 1)
        self.p += n
        return r


# BC7's fixed interpolation weights (out of 64) for 2-, 3- and 4-bit indices
W2 = [0, 21, 43, 64]
W3 = [0, 9, 18, 27, 37, 46, 55, 64]
W4 = [0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64]


def interp(e0, e1, w):
    return ((64 - w) * e0 + w * e1 + 32) >> 6


def unq(v, bits):
    """Widen an n-bit endpoint to 8 bits by copying its top bits into the bottom."""
    v = v << (8 - bits)
    return v | (v >> bits)


def mode_of(b0):
    """Mode = position of the lowest set bit of byte 0; 8 means none is set (reserved block)."""
    for k in range(8):
        if b0 >> k & 1:
            return k
    return 8


def decode_block(b):
    m = mode_of(b[0])
    bits = Bits(b)
    bits.get(m + 1)
    out = np.zeros((16, 4), np.uint8)
    if m == 6:
        c = [[bits.get(7) for _ in range(2)] for _ in range(4)]   # R0 R1 G0 G1 B0 B1 A0 A1
        p0, p1 = bits.get(1), bits.get(1)
        e = np.array([[(c[ch][i] << 1) | (p0 if i == 0 else p1) for ch in range(4)] for i in range(2)])
        idx = [bits.get(3)] + [bits.get(4) for _ in range(15)]   # the anchor index's top bit is implied 0
        for i in range(16):
            for ch in range(4):
                out[i, ch] = interp(e[0][ch], e[1][ch], W4[idx[i]])
        return out.reshape(4, 4, 4)
    if m in (4, 5):
        rot = bits.get(2)                         # after decoding, swap alpha with R, G or B
        isb = bits.get(1) if m == 4 else 0        # mode 4: which index set (2- or 3-bit) drives colour
        cb, ab = (5, 6) if m == 4 else (7, 8)
        col = [[bits.get(cb) for _ in range(2)] for _ in range(3)]
        al = [bits.get(ab) for _ in range(2)]
        e = [[unq(col[ch][i], cb) for ch in range(3)] + [unq(al[i], ab)] for i in range(2)]
        if m == 4:
            n1, n2 = (2, 3)
        else:
            n1, n2 = (2, 2)
        i1 = [bits.get(n1 - 1)] + [bits.get(n1) for _ in range(15)]
        i2 = [bits.get(n2 - 1)] + [bits.get(n2) for _ in range(15)]
        if isb:
            i1, i2 = i2, i1
            n1, n2 = n2, n1
        wc = {2: W2, 3: W3}[n1]
        wa = {2: W2, 3: W3}[n2]
        for i in range(16):
            for ch in range(3):
                out[i, ch] = interp(e[0][ch], e[1][ch], wc[i1[i]])
            out[i, 3] = interp(e[0][3], e[1][3], wa[i2[i]])
        if rot:
            out[:, [rot - 1, 3]] = out[:, [3, rot - 1]]
        return out.reshape(4, 4, 4)
    return None


def approx_mode7(b):
    """Mode 7 (2 subsets, RGBA 5.5.5.5 + a p-bit per endpoint): the block filled with its
    mean endpoint colour, plus the four endpoints. Exact for flat blocks whatever the
    partition; for viewing only."""
    bits = Bits(b)
    bits.get(8)                                  # mode bits
    bits.get(6)                                  # partition
    c = [[bits.get(5) for _ in range(4)] for _ in range(4)]   # ch -> 4 endpoints
    p = [bits.get(1) for _ in range(4)]
    e = np.array([[unq((c[ch][i] << 1) | p[i], 6) for ch in range(4)] for i in range(4)])
    return np.broadcast_to(e.mean(0).round().astype(np.uint8), (4, 4, 4)).copy(), e


def approx_block(b):
    """Viewing aid for the multi-subset modes 0-3 and 7: the block filled with its mean
    endpoint colour (alpha 255 for the RGB-only modes 0-3). Exact only for flat blocks;
    anything with an edge in it comes out as a rough average."""
    m = mode_of(b[0])
    if m == 7:
        return approx_mode7(b)[0]
    # mode: (partition bits, endpoints, colour bits, p-bits: 'ep' one per endpoint, 'sp' one per subset, None)
    spec = {0: (4, 6, 4, 'ep'), 1: (6, 4, 6, 'sp'), 2: (6, 6, 5, None), 3: (6, 4, 7, 'ep')}
    if m not in spec:
        return None
    pbits, n, cb, pk = spec[m]
    bits = Bits(b)
    bits.get(m + 1)
    bits.get(pbits)
    c = [[bits.get(cb) for _ in range(n)] for _ in range(3)]
    if pk == 'ep':
        p = [bits.get(1) for _ in range(n)]
        e = [[unq((c[ch][i] << 1) | p[i], cb + 1) for ch in range(3)] for i in range(n)]
    elif pk == 'sp':
        p = [bits.get(1) for _ in range(n // 2)]
        e = [[unq((c[ch][i] << 1) | p[i // 2], cb + 1) for ch in range(3)] for i in range(n)]
    else:
        e = [[unq(c[ch][i], cb) for ch in range(3)] for i in range(n)]
    mean = np.array(e).mean(0).round().astype(np.uint8)
    out = np.empty((4, 4, 4), np.uint8)
    out[..., :3] = mean
    out[..., 3] = 255
    return out


def encode_mode6(px):
    """(4,4,4) uint8 RGBA -> one mode-6 block, 16 bytes."""
    p = px.reshape(16, 4).astype(np.float64)
    mean = p.mean(0)
    d = p - mean
    if np.allclose(d, 0):
        axis = np.array([1.0, 1, 1, 1])          # flat block: any axis will do
    else:
        _, _, vt = np.linalg.svd(d, full_matrices=False)
        axis = vt[0]
    t = d @ axis
    lo, hi = mean + axis * t.min(), mean + axis * t.max()
    best = None
    for pb0 in (0, 1):
        for pb1 in (0, 1):
            e = []
            for end, pb in ((lo, pb0), (hi, pb1)):
                # the 7-bit value that lands nearest the endpoint once this p-bit is appended
                q = np.clip(np.round((np.clip(end, 0, 255) - pb) / 2), 0, 127).astype(int)
                e.append((q, pb))
            v0 = np.array([(q << 1) | pb for q, pb in [e[0]]][0], float)
            v1 = np.array([(q << 1) | pb for q, pb in [e[1]]][0], float)
            pal = np.array([((64 - w) * v0 + w * v1 + 32) // 64 for w in W4])
            err = ((p[:, None, :] - pal[None]) ** 2).sum(2)
            idx = err.argmin(1)
            tot = err[np.arange(16), idx].sum()
            if best is None or tot < best[0]:
                best = (tot, e, idx)
    _, e, idx = best
    if idx[0] >= 8:                      # anchor index must have its top bit clear: swap endpoints
        e = [e[1], e[0]]
        idx = 15 - idx
    v = 1 << 6                           # mode 6 bit
    pos = 7
    for ch in range(4):
        for i in range(2):
            v |= int(e[i][0][ch]) << pos
            pos += 7
    v |= e[0][1] << pos; pos += 1
    v |= e[1][1] << pos; pos += 1
    v |= int(idx[0]) << pos; pos += 3
    for i in range(1, 16):
        v |= int(idx[i]) << pos
        pos += 4
    assert pos == 128
    return v.to_bytes(16, 'little')


def encode_mode5(px):
    """Mode 5: RGB 7.7.7 endpoints with 2-bit indices, plus alpha 8.8 with its own 2-bit
    indices. Icon edges (transparent / black outline / white fill) need colour and alpha
    to change independently, and mode 6, with one index per pixel for all four channels,
    can't do that."""
    p = px.reshape(16, 4).astype(np.float64)
    rgb = p[:, :3]
    mean = rgb.mean(0)
    d = rgb - mean
    axis = np.array([1.0, 1, 1]) / np.sqrt(3) if np.allclose(d, 0) else np.linalg.svd(d, full_matrices=False)[2][0]
    t = d @ axis
    lo = np.clip(np.round((mean + axis * t.min()) / 255 * 127), 0, 127).astype(int)
    hi = np.clip(np.round((mean + axis * t.max()) / 255 * 127), 0, 127).astype(int)
    e0, e1 = np.array([unq(v, 7) for v in lo], float), np.array([unq(v, 7) for v in hi], float)
    pal = np.array([((64 - w) * e0 + w * e1 + 32) // 64 for w in W2])
    ci = ((rgb[:, None] - pal[None]) ** 2).sum(2).argmin(1)
    a = p[:, 3]
    a0, a1 = int(a.min()), int(a.max())
    apal = np.array([((64 - w) * a0 + w * a1 + 32) // 64 for w in W2])
    ai = np.abs(a[:, None] - apal[None]).argmin(1)
    if ci[0] >= 2:                                # anchors need their top bit clear here too
        lo, hi = hi, lo
        ci = 3 - ci
    if ai[0] >= 2:
        a0, a1 = a1, a0
        ai = 3 - ai
    v = 1 << 5
    pos = 6 + 2                                   # 6 mode bits, then rotation 0 (no channel swap)
    for ch in range(3):
        for e in (lo, hi):
            v |= int(e[ch]) << pos
            pos += 7
    for av in (a0, a1):
        v |= av << pos
        pos += 8
    for idx in (ci, ai):
        v |= int(idx[0]) << pos
        pos += 1
        for i in range(1, 16):
            v |= int(idx[i]) << pos
            pos += 2
    assert pos == 128
    return v.to_bytes(16, 'little')


def encode_best(px):
    """Encode px as mode 6 and as mode 5, keep whichever decodes closer."""
    best = None
    for enc in (encode_mode6, encode_mode5):
        b = enc(px)
        err = ((decode_block(b).astype(int) - px.astype(int)) ** 2).sum()
        if best is None or err < best[0]:
            best = (err, b)
    return best[1]


# Field layout per mode, after the mode bits: (extra header bits, endpoints, colour bits, alpha bits, p-bits)
#   p-bits: 'ep' one per endpoint, 'sp' one per subset (pairs of endpoints), None
# Header extras: partition index (modes 0-3, 7); rotation + index-set bit (mode 4), rotation (mode 5).
LAYOUT = {0: (4, 6, 4, 0, 'ep'), 1: (6, 4, 6, 0, 'sp'), 2: (6, 6, 5, 0, None), 3: (6, 4, 7, 0, 'ep'),
          4: (3, 2, 5, 6, None), 5: (2, 2, 7, 8, None), 6: (0, 2, 7, 7, 'ep'), 7: (6, 4, 5, 5, 'ep')}


def grey_block(b):
    """The block in greyscale, without decoding it: every BC7 colour is a blend of two endpoint colours with one
    weight shared by R, G and B, so setting each endpoint's R = G = B = its luminance makes every pixel grey (the
    blend of two greys) whatever the partition or indices. Alpha, indices and p-bits stay as they are. Modes 4 / 5
    with a channel rotation keep one colour channel in the alpha slot (other indices), so those are decoded and
    re-encoded instead (both modes decode exactly here)."""
    b = bytes(b)
    m = mode_of(b[0])
    if m == 8:
        return b
    extra, n, cb, ab, pk = LAYOUT[m]
    v = int.from_bytes(b, 'little')
    if m in (4, 5) and (v >> (m + 1)) & 3:
        px = decode_block(b).astype(np.float64)
        y = np.clip(np.rint(px[..., 0] * 0.299 + px[..., 1] * 0.587 + px[..., 2] * 0.114), 0, 255)
        g = px.copy()
        g[..., 0] = g[..., 1] = g[..., 2] = y
        return encode_best(g.astype(np.uint8))
    start = m + 1 + extra
    pstart = start + 3 * n * cb + n * ab
    top = (1 << cb) - 1

    def field(pos, k):
        return (v >> pos) & ((1 << k) - 1)

    for i in range(n):
        p = None
        if pk == 'ep':
            p = field(pstart + i, 1)
        elif pk == 'sp':
            p = field(pstart + i // 2, 1)
        c = [field(start + (ch * n + i) * cb, cb) for ch in range(3)]
        if p is None:
            y = round(0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2])
            q = min(top, max(0, y))
        else:
            full = [(x << 1) | p for x in c]
            y = 0.299 * full[0] + 0.587 * full[1] + 0.114 * full[2]
            q = min(top, max(0, int(round((y - p) / 2))))
        for ch in range(3):
            pos = start + (ch * n + i) * cb
            v = (v & ~(top << pos)) | (q << pos)
    return v.to_bytes(16, 'little')


def grey_test():
    """grey_block on exactly-decodable modes (4/5/6): output decodes to R = G = B, alpha unchanged, luminance close."""
    rng = np.random.default_rng(7)
    worst = 0
    for k in range(400):
        px = rng.integers(0, 256, (4, 4, 4), dtype=np.uint8)
        b = (encode_mode6 if k % 2 else encode_mode5)(px)
        g = decode_block(grey_block(b))
        o = decode_block(b).astype(int)
        assert (g[..., 0] == g[..., 1]).all() and (g[..., 1] == g[..., 2]).all(), k
        assert (g[..., 3] == o[..., 3]).all(), k
        lum = o[..., 0] * 0.299 + o[..., 1] * 0.587 + o[..., 2] * 0.114
        worst = max(worst, np.abs(g[..., 0] - lum).max())
    print('grey_block ok on modes 5/6, worst luminance error:', round(float(worst), 1))


def selftest():
    """Round trips: an icon-edge block within 1, random blocks must at least decode, flat
    black and white exact."""
    # icon-edge block: transparent / opaque black / opaque white; encode_best has to nail it
    edge = np.zeros((4, 4, 4), np.uint8)
    edge[1:, :, 3] = 255
    edge[2:, :, :3] = 255
    dec = decode_block(encode_best(edge))
    assert np.abs(dec.astype(int) - edge).max() <= 1, dec
    rng = np.random.default_rng(1)
    worst = 0
    for _ in range(300):
        px = rng.integers(0, 256, (4, 4, 4), dtype=np.uint8)
        if _ % 3 == 0:                   # flat-ish icon blocks
            px[:] = rng.integers(0, 256, 4)
            px[..., 3] = rng.choice([0, 255], (4, 4))
        dec = decode_block(encode_mode6(px))
        assert dec is not None
        worst = max(worst, np.abs(dec.astype(int) - px).max() if _ % 3 == 0 else 0)
    flat = np.zeros((4, 4, 4), np.uint8)
    assert (decode_block(encode_mode6(flat)) == 0).all()
    white = np.full((4, 4, 4), 255, np.uint8)
    assert (decode_block(encode_mode6(white)) == 255).all()
    print('bc7 selftest ok, worst error on two-level blocks:', worst)


if __name__ == '__main__':
    selftest()
    grey_test()
