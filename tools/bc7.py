"""Minimal BC7 codec (numpy), enough to edit game icon textures without extra packages.

decode_block(b16) -> (4,4,4) uint8 RGBA, or None for modes this decoder skips
  (0, 1, 2, 3, 7: multi-subset modes need the partition tables; decode_block returns
  None and callers draw a placeholder).
encode_mode6(rgba44) -> 16 bytes: single-subset RGBA block, 7.7.7.7 endpoints +
  p-bit, 4-bit indices; plenty for a flat-colour icon. Encoder fits endpoints by
  min/max along the principal axis, then tries both p-bit pairs and keeps the best.
"""
import numpy as np


class Bits:
    def __init__(self, b):
        self.v = int.from_bytes(bytes(b), 'little')
        self.p = 0

    def get(self, n):
        r = (self.v >> self.p) & ((1 << n) - 1)
        self.p += n
        return r


W2 = [0, 21, 43, 64]
W3 = [0, 9, 18, 27, 37, 46, 55, 64]
W4 = [0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64]


def interp(e0, e1, w):
    return ((64 - w) * e0 + w * e1 + 32) >> 6


def unq(v, bits):
    v = v << (8 - bits)
    return v | (v >> bits)


def mode_of(b0):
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
        idx = [bits.get(3)] + [bits.get(4) for _ in range(15)]
        for i in range(16):
            for ch in range(4):
                out[i, ch] = interp(e[0][ch], e[1][ch], W4[idx[i]])
        return out.reshape(4, 4, 4)
    if m in (4, 5):
        rot = bits.get(2)
        isb = bits.get(1) if m == 4 else 0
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
    """Mode 7 (2 subsets, RGBA 5.5.5.5 + p-bits): the block's mean endpoint colour.
    Exact for flat blocks whatever the partition; only for viewing."""
    bits = Bits(b)
    bits.get(8)
    bits.get(6)                                  # partition
    c = [[bits.get(5) for _ in range(4)] for _ in range(4)]   # ch -> 4 endpoints
    p = [bits.get(1) for _ in range(4)]
    e = np.array([[unq((c[ch][i] << 1) | p[i], 6) for ch in range(4)] for i in range(4)])
    return np.broadcast_to(e.mean(0).round().astype(np.uint8), (4, 4, 4)).copy(), e


def approx_block(b):
    """Viewing aid for multi-subset modes 0-3 and 7: the block filled with its mean
    endpoint colour (alpha 255 for the RGB-only modes 0-3). Exact only for flat blocks."""
    m = mode_of(b[0])
    if m == 7:
        return approx_mode7(b)[0]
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
    """px: (4,4,4) uint8 RGBA -> 16 bytes."""
    p = px.reshape(16, 4).astype(np.float64)
    mean = p.mean(0)
    d = p - mean
    if np.allclose(d, 0):
        axis = np.array([1.0, 1, 1, 1])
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
    """Mode 5: RGB 7.7.7 endpoints + 2-bit indices, alpha 8.8 + its own 2-bit indices.
    Handles icon edges (transparent / black outline / white fill) that mode 6 can't."""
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
    if ci[0] >= 2:
        lo, hi = hi, lo
        ci = 3 - ci
    if ai[0] >= 2:
        a0, a1 = a1, a0
        ai = 3 - ai
    v = 1 << 5
    pos = 6 + 2                                   # rotation 0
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
    """Try mode 6 and mode 5, keep whichever decodes closer to px."""
    best = None
    for enc in (encode_mode6, encode_mode5):
        b = enc(px)
        err = ((decode_block(b).astype(int) - px.astype(int)) ** 2).sum()
        if best is None or err < best[0]:
            best = (err, b)
    return best[1]


def selftest():
    # icon-edge block: transparent / opaque black / opaque white, mode 5 must be exact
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
