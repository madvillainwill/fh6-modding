"""BC1 (DXT1) in numpy, no extra packages: decoder and a vectorised opaque encoder.

decode_bc1(payload, w, h) -> HxWx3 uint8
encode_bc1(img)           -> payload bytes (img HxWx3 uint8, H and W multiples of 4, blocks row-major, no mips)

The encoder only writes 4-colour blocks (colour0 > colour1), never the 3-colour / punch-through mode: per block a
principal-axis endpoint pair, nearest-palette indices, then one least-squares endpoint refinement kept when it lowers
the error. Flat blocks whose endpoints quantise to the same 565 colour get colour1 one step lower (or colour0 one
step higher for black) and every index on the exact colour. Deterministic. Good for map art, not a cluster fit.
"""
import numpy as np


def _565f(c):
    c = c.astype(np.uint32)
    return np.stack([((c >> 11) & 31) * (255 / 31), ((c >> 5) & 63) * (255 / 63), (c & 31) * (255 / 31)],
                    -1).astype(np.float32)


def decode_bc1(payload, w, h):
    """BC1 -> HxWx3 uint8 (punch-through alpha ignored; colour 3 is black in 3-colour blocks)."""
    bw, bh = w // 4, h // 4
    blk = np.frombuffer(payload, dtype='<u2', count=bw * bh * 4).reshape(bh * bw, 4)
    c0, c1 = blk[:, 0], blk[:, 1]
    idx = blk[:, 2].astype(np.uint32) | (blk[:, 3].astype(np.uint32) << 16)
    p0, p1 = _565f(c0), _565f(c1)
    four = (c0 > c1)[:, None]
    p2 = np.where(four, (2 * p0 + p1) / 3, (p0 + p1) / 2)
    p3 = np.where(four, (p0 + 2 * p1) / 3, 0)
    pal = np.clip(np.rint(np.stack([p0, p1, p2, p3], 1)), 0, 255).astype(np.uint8)
    sel = (idx[:, None] >> (2 * np.arange(16, dtype=np.uint32))) & 3
    px = np.take_along_axis(pal, sel[:, :, None].astype(np.int64), 1)
    return px.reshape(bh, bw, 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, 3)


def three_colour_blocks(payload):
    """Number of blocks with colour0 <= colour1 (3-colour / punch-through mode)."""
    blk = np.frombuffer(payload, dtype='<u2').reshape(-1, 4)
    return int((blk[:, 0] <= blk[:, 1]).sum())


def _q565(e):
    e = np.clip(e, 0, 255)
    r = np.rint(e[..., 0] * 31 / 255).astype(np.uint16)
    g = np.rint(e[..., 1] * 63 / 255).astype(np.uint16)
    b = np.rint(e[..., 2] * 31 / 255).astype(np.uint16)
    return (r << 11) | (g << 5) | b


def _fit(P, e0, e1):
    """Quantise endpoints, force 4-colour order (c0 > c1), pick indices. Returns c0, c1, sel, err."""
    c0, c1 = _q565(e0), _q565(e1)
    c0, c1 = np.maximum(c0, c1), np.minimum(c0, c1)
    same = c0 == c1
    black = same & (c0 == 0)
    c1 = np.where(same & ~black, c1 - 1, c1).astype(np.uint16)       # colour0 stays exact
    c0 = np.where(black, 1, c0).astype(np.uint16)                     # colour1 = black stays exact
    p0, p1 = _565f(c0), _565f(c1)
    pal = np.stack([p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3], 1)
    d = ((P[:, :, None, :] - pal[:, None, :, :]) ** 2).sum(-1)       # N x 16 x 4
    sel = d.argmin(-1)
    err = np.take_along_axis(d, sel[..., None], -1)[..., 0].sum(-1)
    return c0, c1, sel, err


def encode_bc1(img):
    h, w = img.shape[:2]
    P = img.reshape(h // 4, 4, w // 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 3).astype(np.float32)
    mu = P.mean(1, keepdims=True)
    X = P - mu
    cov = np.einsum('nki,nkj->nij', X, X)
    v = np.full((len(P), 3), 1 / np.sqrt(3), np.float32)
    for _ in range(6):                                                # power iteration: principal axis
        v = np.einsum('nij,nj->ni', cov, v)
        v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
    t = np.einsum('nki,ni->nk', X, v)
    e0 = mu[:, 0] + t.max(1)[:, None] * v
    e1 = mu[:, 0] + t.min(1)[:, None] * v
    c0, c1, sel, err = _fit(P, e0, e1)

    # least-squares endpoints for the chosen indices (weight of colour0: 1, 0, 2/3, 1/3)
    wt = np.array([1, 0, 2 / 3, 1 / 3], np.float32)[sel]
    a11 = (wt * wt).sum(1); a22 = ((1 - wt) ** 2).sum(1); a12 = (wt * (1 - wt)).sum(1)
    b1 = (wt[..., None] * P).sum(1); b2 = ((1 - wt)[..., None] * P).sum(1)
    det = a11 * a22 - a12 * a12
    ok = np.abs(det) > 1e-6
    det = np.where(ok, det, 1)
    f0 = (a22[:, None] * b1 - a12[:, None] * b2) / det[:, None]
    f1 = (a11[:, None] * b2 - a12[:, None] * b1) / det[:, None]
    r0, r1, rsel, rerr = _fit(P, np.where(ok[:, None], f0, e0), np.where(ok[:, None], f1, e1))
    better = rerr < err
    c0 = np.where(better, r0, c0); c1 = np.where(better, r1, c1)
    sel = np.where(better[:, None], rsel, sel)

    idx = (sel.astype(np.uint32) << (2 * np.arange(16, dtype=np.uint32))).sum(1).astype(np.uint32)
    out = np.empty((len(P), 4), '<u2')
    out[:, 0] = c0; out[:, 1] = c1
    out[:, 2] = idx & 0xFFFF; out[:, 3] = idx >> 16
    return out.tobytes()
