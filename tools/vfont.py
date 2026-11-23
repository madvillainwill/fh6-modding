"""Reads the game's .vfont fonts (media/UI/Fonts.zip) and draws text with the real glyph geometry.

    python -I tools/vfont.py info --font Horizon_A
    python -I tools/vfont.py render --font Horizon_A --text "GPS: ACTiVE" --cap 9 --tracking 0.24 --scale 2 --out x.png
    python -I tools/vfont.py dump --font Horizon_A --char I

Sizes are in UI units like the XAML: --cap is CapHeight, --scale is screen pixels per UI unit
(3840x1600 at HUD 66% = 0.978, 1920x1080 at 66% = 0.66, 1280x720 at 66% = 0.44).

The format, as far as I got it:

.vfont (all little endian)
  0x00  name, zero padded to 0x70
  0x70  u32 0, 0, 2, 4                     (version-ish, same in every file)
  0x80  u16 glyph count, u16 kern pair count
  0x84  u32 0x00010001
  0x88  f32 space advance (em), u32 0, f32 ascent (em), u32 fallback glyph codepoint (1 or 31)
  0x98  i32 x12 font metrics in font units: winAscent, winDescent, lineGap, typoAscender, typoDescender,
        typoLineGap, hheaAscender, hheaDescender, hheaLineGap, unitsPerEm, capHeight, xHeight
  0xc8  glyph records, 36 bytes each, sorted by codepoint:
          u32 codepoint, f32 advance, f32 top (ymax), f32 descent (-ymin), u16 vertex count,
          u16 index count, u32 byte offset into the page, i32 -1, u32 0, u16 page, u8 1, u8 (junk)
  then  kern pairs, 12 bytes each: u32 left, u32 right, f32 adjust (em, added to the left advance)
  then  u32 glyph count, then per page: u32 page file size, u32 glyphs in that page

.vfont<N> pages: per glyph u32 codepoint, u32 vertex count, u32 index count, then vertices
  (4 x float16: x, y, a, b) and u16 triangle indices (a plain triangle list).
  - x is stored +0.5 em (so it's never 0) and its sign is a flag; y is the real y, baseline 0, up positive.
  - Inside test per pixel: f = b - a*a, interpolated a/b across the triangle (Loop-Blinn style quadratic);
    a negative x flips the sign (the concave side of a curve). Ink where f > 0.
  - Fill triangles have a=0, b=1. Straight edges are quads with a=0, b=+-k across a band of +-0.0283 em
    around the edge, so the edge itself is the b=0 line. Curves are quads with a/b set so a*a=b on the curve.
    The game turns f into an anti-aliased edge in the pixel shader; here I just supersample it.
"""
import argparse
import math
import os
import struct
import sys
import zipfile
import zlib
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
SS = 4  # samples per pixel each way

SCREENS = [('3840x1600', 0.978), ('1920x1080', 0.66), ('1280x720', 0.44)]


# ---------- finding the files ----------

def fonts_zip():
    env = os.environ.get('FH6_FONTS')
    if env:
        return env
    sys.path.insert(0, HERE)
    import game_path
    return game_path.media('UI', 'Fonts.zip')


class Source:
    """Fonts.zip, or a folder with the .vfont files pulled out of it."""

    def __init__(self, path=None):
        self.path = path or fonts_zip()
        self.zip = None if os.path.isdir(self.path) else zipfile.ZipFile(self.path)

    def read(self, name):
        if self.zip:
            return self.zip.read(name)
        with open(os.path.join(self.path, name), 'rb') as f:
            return f.read()

    def settings(self):
        """name -> (file, fallback, default tracking) from fontsettings.xml (the '*' and default blocks)."""
        root = ET.fromstring(self.read('fontsettings.xml'))
        out = {}
        for inc in root.iter('Include'):
            if inc.get('lang') not in ('*', 'default'):
                continue
            for fn in inc.iter('FontName'):
                out[fn.get('name')] = (fn.get('fileName'), fn.get('fallback'),
                                       float(fn.get('defaulttrackingadjust') or 0))
        return out


# ---------- the font ----------

class Glyph:
    __slots__ = ('cp', 'adv', 'top', 'desc', 'page', 'off', 'nv', 'ni', 'tris')


class VFont:
    def __init__(self, src, filename, name=None):
        d = src.read(filename)
        self.name = name or d[:0x70].split(b'\0')[0].decode('ascii', 'replace')
        ng, nk = struct.unpack_from('<HH', d, 0x80)
        self.space, _, self.ascent, self.missing = struct.unpack_from('<fIfI', d, 0x88)
        m = struct.unpack_from('<12i', d, 0x98)
        self.metrics = dict(zip(('winAscent', 'winDescent', 'lineGap', 'typoAscender', 'typoDescender',
                                 'typoLineGap', 'hheaAscender', 'hheaDescender', 'hheaLineGap',
                                 'unitsPerEm', 'capHeight', 'xHeight'), m))
        self.cap = m[10] / m[9]
        self.xh = m[11] / m[9]
        self.glyphs = {}
        for i in range(ng):
            g = Glyph()
            (g.cp, g.adv, g.top, g.desc, g.nv, g.ni, g.off, _, _, g.page) = struct.unpack_from(
                '<IfffHHIiIH', d, 0xc8 + 36 * i)
            g.tris = None
            self.glyphs[g.cp] = g
        ko = 0xc8 + 36 * ng
        self.kern = {}
        for i in range(nk):
            l, r, k = struct.unpack_from('<IIf', d, ko + 12 * i)
            self.kern[(l, r)] = k
        po = ko + 12 * nk
        self.npages = (len(d) - po - 4) // 8
        self.src, self.base = src, filename
        self.pages = {}

    def page(self, n):
        if n not in self.pages:
            self.pages[n] = self.src.read('%s%d' % (self.base, n))
        return self.pages[n]

    def triangles(self, g):
        """List of triangles, each ((x,y,a,b) x3, flip). x is real em (bias taken off)."""
        if g.tris is None:
            p = self.page(g.page)
            cp, nv, ni = struct.unpack_from('<III', p, g.off)
            if cp != g.cp or nv != g.nv or ni != g.ni:
                raise ValueError('%s: page entry for U+%04X does not match its record' % (self.name, g.cp))
            vs = [struct.unpack_from('<4e', p, g.off + 12 + 8 * j) for j in range(nv)]
            ix = struct.unpack_from('<%dH' % ni, p, g.off + 12 + 8 * nv)
            tris = []
            for t in range(0, ni, 3):
                tv = [vs[q] for q in ix[t:t + 3]]
                flip = tv[0][0] < 0
                tris.append(([(abs(x) - 0.5, y, a, b) for x, y, a, b in tv], flip))
            g.tris = tris
        return g.tris


class Family:
    """A font name as the XAML uses it, with the fontsettings fallback chain behind it."""
    _cache = {}

    def __init__(self, name, src=None):
        src = src or Source()
        st = src.settings()
        self.name = name
        self.chain = []
        n = name
        while n and n in st and len(self.chain) < 12:
            fn, fb, tr = st[n]
            key = (src.path, fn)
            if key not in Family._cache:
                Family._cache[key] = VFont(src, fn, n)
            self.chain.append(Family._cache[key])
            if len(self.chain) == 1:
                self.tracking = tr
            n = fb
        if not self.chain:
            # not in fontsettings: try the file name directly
            fn = name if name.endswith('.vfont') else name + '.vfont'
            self.chain.append(VFont(src, fn))
            self.tracking = 0.0
        self.main = self.chain[0]

    def lookup(self, cp):
        for f in self.chain:
            if cp in f.glyphs:
                return f, f.glyphs[cp]
        f = self.main
        return f, f.glyphs.get(f.missing) or f.glyphs.get(0xFFFD)


# ---------- rasterising ----------

_gcache = {}


def raster_glyph(font, g, em, qx):
    """Coverage of one glyph: (x0, y0, w, h, bytes 0..SS*SS). em = pixels per em, pen at qx/SS px,
    baseline at y=0 (pixel rows above it are negative)."""
    key = (id(font), g.cp, em, qx)
    hit = _gcache.get(key)
    if hit is not None:
        return hit
    tris = font.triangles(g)
    if not tris:
        _gcache[key] = None
        return None
    S = em * SS
    ox = qx
    pts = [(ox + v[0] * S, -v[1] * S) for t, _ in tris for v in t]
    sx0 = int(math.floor(min(p[0] for p in pts) / SS)) * SS
    sy0 = int(math.floor(min(p[1] for p in pts) / SS)) * SS
    sx1 = int(math.ceil(max(p[0] for p in pts) / SS)) * SS
    sy1 = int(math.ceil(max(p[1] for p in pts) / SS)) * SS
    W, H = sx1 - sx0, sy1 - sy0
    mask = bytearray(W * H)
    for tv, flip in tris:
        P = [(ox + v[0] * S - sx0, -v[1] * S - sy0, v[2], v[3]) for v in tv]
        (x0, y0, a0, b0), (x1, y1, a1, b1), (x2, y2, a2, b2) = P
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-9:
            continue
        solid = a0 == a1 == a2 == 0 and b0 > 0 and b1 > 0 and b2 > 0 and not flip
        if not solid:
            # plane fits for a and b: v = v0 + vx*(x-x0) + vy*(y-y0)
            def plane(v0, v1, v2):
                vx = ((v1 - v0) * (y2 - y0) - (v2 - v0) * (y1 - y0)) / det
                vy = ((v2 - v0) * (x1 - x0) - (v1 - v0) * (x2 - x0)) / det
                return v0, vx, vy
            A = plane(a0, a1, a2)
            B = plane(b0, b1, b2)
            sg = -1.0 if flip else 1.0
        ys = (y0, y1, y2)
        r0 = max(0, int(math.ceil(min(ys) - 0.5)))
        r1 = min(H - 1, int(math.floor(max(ys) - 0.5)))
        edges = ((x0, y0, x1, y1), (x1, y1, x2, y2), (x2, y2, x0, y0))
        for r in range(r0, r1 + 1):
            yc = r + 0.5
            xs = []
            for ex0, ey0, ex1, ey1 in edges:
                if (ey0 <= yc < ey1) or (ey1 <= yc < ey0):
                    xs.append(ex0 + (yc - ey0) * (ex1 - ex0) / (ey1 - ey0))
            if len(xs) < 2:
                continue
            xl, xr = min(xs), max(xs)
            c0 = max(0, int(math.ceil(xl - 0.5 - 1e-7)))
            c1 = min(W - 1, int(math.floor(xr - 0.5 + 1e-7)))
            if c1 < c0:
                continue
            row = r * W
            if solid:
                mask[row + c0:row + c1 + 1] = b'\1' * (c1 - c0 + 1)
                continue
            dy = yc - y0
            for c in range(c0, c1 + 1):
                dx = c + 0.5 - x0
                a = A[0] + A[1] * dx + A[2] * dy
                b = B[0] + B[1] * dx + B[2] * dy
                if sg * (b - a * a) > 0:
                    mask[row + c] = 1
    # box down to pixels
    pw, ph = W // SS, H // SS
    cov = bytearray(pw * ph)
    for py in range(ph):
        rows = [mask[(py * SS + k) * W:(py * SS + k + 1) * W] for k in range(SS)]
        for px in range(pw):
            s = px * SS
            n = 0
            for rw in rows:
                n += sum(rw[s:s + SS])
            cov[py * pw + px] = n
    res = (sx0 // SS, sy0 // SS, pw, ph, cov)
    _gcache[key] = res
    return res


class Mask:
    """Float alpha image."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = [0.0] * (w * h)


def layout(fam, text, em, tracking):
    """Pen positions in px: list of (font, glyph, x)."""
    out = []
    x = 0.0
    prev = None
    for ch in text:
        cp = ord(ch)
        f, g = fam.lookup(cp)
        if g is None:
            continue
        if prev is not None:
            pf, pcp = prev
            if pf is f:
                x += f.kern.get((pcp, cp), 0.0) * em
        out.append((f, g, x))
        x += (g.adv + tracking) * em
        prev = (f, cp)
    return out, x


def text_mask(fam, text, cap_px, tracking=None, pad=2):
    """Render text, cap height cap_px pixels. Returns (Mask, baseline_y, advance_px)."""
    if tracking is None:
        tracking = fam.tracking
    em = cap_px / fam.main.cap
    items, adv = layout(fam, text, em, tracking)
    top = max([fam.main.cap] + [g.top for f, g, x in items])
    bot = max([0.0] + [g.desc for f, g, x in items])
    base = pad + int(math.ceil(top * em + 1))
    h = base + int(math.ceil(bot * em + 1)) + pad
    w = int(math.ceil(adv + em * 0.2)) + 2 * pad
    m = Mask(w, h)
    full = float(SS * SS)
    for f, g, x in items:
        px = pad + x
        ix = int(math.floor(px))
        qx = int(round((px - ix) * SS))
        if qx == SS:
            ix, qx = ix + 1, 0
        r = raster_glyph(f, g, em, qx)
        if r is None:
            continue
        gx0, gy0, gw, gh, cov = r
        for yy in range(gh):
            ty = base + gy0 + yy
            if not 0 <= ty < h:
                continue
            for xx in range(gw):
                c = cov[yy * gw + xx]
                if c:
                    tx = ix + gx0 + xx
                    if 0 <= tx < w:
                        k = ty * w + tx
                        v = m.a[k] + c / full
                        m.a[k] = v if v < 1.0 else 1.0
    return m, base, adv


# ---------- images ----------

class Image:
    def __init__(self, w, h, bg=(0x1A, 0x1D, 0x21)):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def fill(self, x0, y0, x1, y1, col):
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(self.w, x1), min(self.h, y1)
        if x1 <= x0:
            return
        line = bytes(col) * (x1 - x0)
        for y in range(y0, y1):
            o = (y * self.w + x0) * 3
            self.px[o:o + len(line)] = line

    def blend(self, m, ox, oy, col, opacity=1.0):
        """Paint mask m at (ox, oy) in colour col."""
        cr, cg, cb = col
        p = self.px
        for y in range(m.h):
            ty = oy + y
            if not 0 <= ty < self.h:
                continue
            row = m.a[y * m.w:(y + 1) * m.w]
            for x, a in enumerate(row):
                if a <= 0:
                    continue
                tx = ox + x
                if not 0 <= tx < self.w:
                    continue
                a *= opacity
                o = (ty * self.w + tx) * 3
                p[o] = int(p[o] + (cr - p[o]) * a + 0.5)
                p[o + 1] = int(p[o + 1] + (cg - p[o + 1]) * a + 0.5)
                p[o + 2] = int(p[o + 2] + (cb - p[o + 2]) * a + 0.5)

    def paste(self, other, ox, oy):
        for y in range(other.h):
            ty = oy + y
            if not 0 <= ty < self.h:
                continue
            x0 = max(0, ox)
            x1 = min(self.w, ox + other.w)
            if x1 <= x0:
                continue
            src = other.px[(y * other.w + x0 - ox) * 3:(y * other.w + x1 - ox) * 3]
            o = (ty * self.w + x0) * 3
            self.px[o:o + len(src)] = src

    def scaled(self, k):
        """Nearest-neighbour blow-up by an integer factor."""
        out = Image(self.w * k, self.h * k)
        for y in range(self.h):
            row = self.px[y * self.w * 3:(y + 1) * self.w * 3]
            big = bytearray()
            for x in range(self.w):
                big += row[x * 3:x * 3 + 3] * k
            for j in range(k):
                o = (y * k + j) * out.w * 3
                out.px[o:o + len(big)] = big
        return out

    def crop(self, x0, y0, x1, y1):
        out = Image(x1 - x0, y1 - y0)
        for y in range(y0, y1):
            src = self.px[(y * self.w + x0) * 3:(y * self.w + x1) * 3]
            o = (y - y0) * out.w * 3
            out.px[o:o + len(src)] = src
        return out

    def save(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(t, data):
            c = struct.pack('>I', len(data)) + t + data
            return c + struct.pack('>I', zlib.crc32(t + data) & 0xffffffff)
        png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b'')
        d = os.path.dirname(os.path.abspath(path))
        os.makedirs(d, exist_ok=True)
        with open(path, 'wb') as f:
            f.write(png)


def load_png(path):
    """8-bit, non-interlaced PNG (grey/RGB/RGBA) -> Image. Enough for screenshots."""
    with open(path, 'rb') as f:
        d = f.read()
    pos = 8
    idat = b''
    while pos < len(d):
        n, t = struct.unpack_from('>I4s', d, pos)
        body = d[pos + 8:pos + 8 + n]
        if t == b'IHDR':
            w, h, depth, ctype, _, _, inter = struct.unpack('>IIBBBBB', body)
        elif t == b'IDAT':
            idat += body
        pos += 12 + n
    if depth != 8 or inter or ctype not in (0, 2, 6):
        raise ValueError('only 8-bit grey/RGB/RGBA non-interlaced PNGs')
    bpp = {0: 1, 2: 3, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = w * bpp
    prev = bytearray(stride)
    img = Image(w, h)
    pos = 0
    for y in range(h):
        ft = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        if ft == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        prev = line
        o = y * w * 3
        if bpp == 3:
            img.px[o:o + w * 3] = line
        else:
            for x in range(w):
                s = line[x * bpp:x * bpp + bpp]
                img.px[o + x * 3:o + x * 3 + 3] = bytes(s[:3]) if bpp == 4 else bytes(s[:1]) * 3
    return img


# ---------- effects ----------

def blur(m, sigma):
    """Gaussian blur of a mask (separable), grows the mask so nothing gets cut."""
    if sigma <= 0:
        return m, 0
    r = max(1, int(math.ceil(sigma * 3)))
    k = [math.exp(-(i * i) / (2 * sigma * sigma)) for i in range(-r, r + 1)]
    s = sum(k)
    k = [v / s for v in k]
    w, h = m.w + 2 * r, m.h + 2 * r
    src = [0.0] * (w * h)
    for y in range(m.h):
        src[(y + r) * w + r:(y + r) * w + r + m.w] = m.a[y * m.w:(y + 1) * m.w]
    tmp = [0.0] * (w * h)
    for y in range(h):
        row = src[y * w:(y + 1) * w]
        if not any(row):
            continue
        o = y * w
        for x in range(w):
            acc = 0.0
            for i, kv in enumerate(k):
                xx = x + i - r
                if 0 <= xx < w:
                    acc += row[xx] * kv
            tmp[o + x] = acc
    out = Mask(w, h)
    for x in range(w):
        col = tmp[x::w]
        if not any(col):
            continue
        for y in range(h):
            acc = 0.0
            for i, kv in enumerate(k):
                yy = y + i - r
                if 0 <= yy < h:
                    acc += col[yy] * kv
            out.a[y * w + x] = acc if acc < 1.0 else 1.0
    return out, r


def draw_text(img, fam, text, x, base_y, cap_units, scale, colour=(255, 255, 255), tracking=None,
              edge=0.0, edge_opacity=1.0, shadow=None):
    """Draw text onto img with its baseline at base_y. Sizes in UI units, scale = px per unit.
    edge = DropShadowEffect ShadowDepth 0 BlurRadius (units); shadow = (dx, dy, blur, opacity) in units."""
    m, base, adv = text_mask(fam, text, cap_units * scale, tracking)
    ox, oy = x, base_y - base
    if shadow:
        dx, dy, br, op = shadow
        b, r = blur(m, br * scale / 3.0)
        img.blend(b, ox - r + int(round(dx * scale)), oy - r + int(round(dy * scale)), (0, 0, 0), op)
    if edge:
        b, r = blur(m, edge * scale / 3.0)
        img.blend(b, ox - r, oy - r, (0, 0, 0), edge_opacity)
    img.blend(m, ox, oy, colour)
    return adv


def hexcol(s):
    s = s.lstrip('#')
    if len(s) == 8:
        s = s[2:]
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


# ---------- commands ----------

def cmd_render(args):
    fam = Family(args.font, Source(args.fonts))
    cap_px = args.cap * args.scale
    m, base, adv = text_mask(fam, args.text, cap_px, args.tracking)
    pad = int(math.ceil((max(args.edge, args.shadow_blur if args.shadow else 0) + 3) * args.scale))
    img = Image(m.w + 2 * pad, m.h + 2 * pad, hexcol(args.bg))
    shadow = (args.shadow_dx, args.shadow_dy, args.shadow_blur, args.shadow_opacity) if args.shadow else None
    draw_text(img, fam, args.text, pad, pad + base, args.cap, args.scale, hexcol(args.colour), args.tracking,
              args.edge, 1.0, shadow)
    if args.zoom > 1:
        img = img.scaled(args.zoom)
    img.save(args.out)
    tr = fam.tracking if args.tracking is None else args.tracking
    print('%s: cap %.3g units x %.4g px/unit = %.2f px cap, em %.2f px, tracking %.3g, width %.1f px -> %s'
          % (fam.name, args.cap, args.scale, cap_px, cap_px / fam.main.cap, tr, adv, args.out))


def cmd_info(args):
    fam = Family(args.font, Source(args.fonts))
    f = fam.main
    print('%s  glyphs %d  kern pairs %d  pages %d' % (f.name, len(f.glyphs), len(f.kern), f.npages))
    print('  cap %.4f em, x-height %.4f em, ascent %.4f em, space %.4f em, missing glyph U+%04X'
          % (f.cap, f.xh, f.ascent, f.space, f.missing))
    print('  metrics', f.metrics)
    print('  default tracking %.4g, fallback chain: %s' % (fam.tracking, ' -> '.join(x.name for x in fam.chain)))
    cps = sorted(f.glyphs)
    print('  chars:', ''.join(chr(c) if 32 < c < 127 else '' for c in cps), '(+%d non-ASCII)' % sum(c >= 127 for c in cps))


def cmd_dump(args):
    fam = Family(args.font, Source(args.fonts))
    f = fam.main
    g = f.glyphs[ord(args.char)]
    print('U+%04X adv %.4f top %.4f desc %.4f verts %d idx %d page %d off %d' % (g.cp, g.adv, g.top, g.desc, g.nv, g.ni, g.page, g.off))
    for tv, flip in f.triangles(g):
        print(' flip' if flip else '     ', ' '.join('(%.4f %.4f %.3f %.3f)' % v for v in tv))


def main(argv=None):
    ap = argparse.ArgumentParser(description='FH6 .vfont reader / text renderer')
    ap.add_argument('--fonts', help='Fonts.zip or a folder of extracted .vfont files (default: the game)')
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('render')
    r.add_argument('--font', default='Horizon_A')
    r.add_argument('--text', required=True)
    r.add_argument('--cap', type=float, default=18, help='CapHeight in UI units')
    r.add_argument('--tracking', type=float, default=None, help='TrackingAdjust (em); default = fontsettings')
    r.add_argument('--scale', type=float, default=1.0, help='screen px per UI unit')
    r.add_argument('--colour', default='FFFFFF')
    r.add_argument('--bg', default='1A1D21')
    r.add_argument('--edge', type=float, default=0.0, help='dark edge: BlurRadius in units (DropShadowEffect depth 0)')
    r.add_argument('--shadow', action='store_true', help='drop shadow')
    r.add_argument('--shadow-dx', type=float, default=1.5)
    r.add_argument('--shadow-dy', type=float, default=1.5)
    r.add_argument('--shadow-blur', type=float, default=3.0)
    r.add_argument('--shadow-opacity', type=float, default=0.7)
    r.add_argument('--zoom', type=int, default=1, help='nearest-neighbour blow-up of the result')
    r.add_argument('--out', required=True)
    i = sub.add_parser('info')
    i.add_argument('--font', default='Horizon_A')
    dmp = sub.add_parser('dump')
    dmp.add_argument('--font', default='Horizon_A')
    dmp.add_argument('--char', required=True)
    args = ap.parse_args(argv)
    {'render': cmd_render, 'info': cmd_info, 'dump': cmd_dump}[args.cmd](args)


if __name__ == '__main__':
    main()
