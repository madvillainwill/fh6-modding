#!/usr/bin/env python3
"""Layout review PDF from a JSON manifest: cover + contents, a page per layout, contact sheets.

python -I tools/make_layout_pdf.py --manifest work/layouts/x.json --out work/layouts/x.pdf

Stdlib only (no pip on this box). ffmpeg turns the PNGs into JPEGs so the PDF can carry
them as-is (DCTDecode). Text is the built-in Helvetica pair, WinAnsi only; anything
outside that shows as '?'. Relative image paths are read next to the manifest.
"""
import argparse, json, math, os, re, struct, subprocess, sys, tempfile, zlib

PW, PH = 792.0, 612.0                      # US Letter, landscape
ML, MR, MT, MB = 36.0, 36.0, 36.0, 40.0
CW = PW - ML - MR
TOP = PH - MT - 50                         # content starts under the header rule
H = TOP - MB
BG, INK, DIM = (0.11, 0.115, 0.125), (0.93, 0.94, 0.95), (0.62, 0.64, 0.67)
FAINT, ZEBRA, HEAD = (0.30, 0.31, 0.33), (0.15, 0.155, 0.165), (0.22, 0.23, 0.25)
BADGES = {'PASS': (0.16, 0.58, 0.31), 'FAIL': (0.80, 0.20, 0.20)}
GREY_BADGE = (0.42, 0.44, 0.47)
TSIZE, LEAD = 10.0, 13.5                   # body text
TBS, RH, CPAD = 8.5, 14.0, 5.0             # table
GAP, GX, GY, MIN_IMG = 10.0, 10.0, 8.0, 110.0
MAX_SIDE, THUMB_SIDE = 2400, 900           # px, longer side
TOC_LEAD = 20.0
TOC_PER = int((PH - 220 - MB - 10) / TOC_LEAD)
GRIDS = {1: (1, 1), 2: (2, 1), 3: (3, 1), 4: (2, 2), 5: (3, 2), 6: (3, 2), 7: (4, 2), 8: (4, 2)}

# AFM widths for chars 32..126; the rest (accents, dashes) count as 556, near enough for wrapping
_AFM = {
    'F1': '278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 ' + '556 ' * 10 +
          '278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 '
          '778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 '
          '556 556 278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 '
          '500 500 334 260 334 584',
    'F2': '278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 ' + '556 ' * 10 +
          '333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 '
          '778 667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 '
          '611 556 333 611 611 278 278 556 278 889 611 611 611 611 389 556 333 611 556 778 556 '
          '556 500 389 280 389 584',
}
WID = {k: [int(x) for x in v.split()] for k, v in _AFM.items()}
assert all(len(v) == 95 for v in WID.values())

def enc(s):
    """WinAnsi bytes (cp1252 is the same table); what it can't show becomes '?'."""
    return ''.join(c if c >= ' ' else ' ' for c in str(s)).encode('cp1252', 'replace')

def width(s, font, size):
    w = WID[font]
    return sum(w[b - 32] if 32 <= b <= 126 else 556 for b in enc(s)) * size / 1000.0

def fit(s, font, size, maxw):
    s = str(s)
    if width(s, font, size) <= maxw:
        return s
    while s and width(s + '...', font, size) > maxw:
        s = s[:-1]
    return s + '...' if s else ''

def pdfstr(s):
    return b'(' + enc(s).replace(b'\\', b'\\\\').replace(b'(', b'\\(').replace(b')', b'\\)') + b')'

def num(*v):
    return ' '.join(('%.2f' % x).rstrip('0').rstrip('.') for x in v)

class Page:
    def __init__(self):
        self.ops, self.imgs = [], {}
        self.rect(0, 0, PW, PH, BG)

    def add(self, s):
        self.ops.append(s.encode('ascii') if isinstance(s, str) else s)

    def rect(self, x, y, w, h, col):
        self.add('%s rg %s re f' % (num(*col), num(x, y, w, h)))

    def frame(self, x, y, w, h, col, lw=0.5):
        self.add('%s RG %s w %s re S' % (num(*col), num(lw), num(x, y, w, h)))

    def line(self, x1, y1, x2, y2, col, lw=0.6, dash='[] 0'):
        self.add('q %s RG %s w %s d %s m %s l S Q' % (num(*col), num(lw), dash, num(x1, y1), num(x2, y2)))

    def text(self, x, y, s, font='F1', size=TSIZE, col=INK, align='l'):
        if align != 'l':
            x -= width(s, font, size) * (1.0 if align == 'r' else 0.5)
        self.add(('BT /%s %s Tf %s rg %s Td ' % (font, num(size), num(*col), num(x, y))).encode()
                 + pdfstr(s) + b' Tj ET')

    def image(self, img, x, y, w, h):
        self.imgs[img.name] = img
        self.add('q %s 0 0 %s %s cm /%s Do Q' % (num(w), num(h), num(x, y), img.name))

def sof(d):
    """Width, height, components from the JPEG's SOF marker."""
    if d[:2] != b'\xff\xd8':
        raise ValueError('not a JPEG')
    i = 2
    while i + 9 < len(d):
        if d[i] != 0xFF:
            raise ValueError('lost the marker chain')
        m = d[i + 1]
        if m == 0xFF:                       # fill byte
            i += 1
            continue
        if m == 0x01 or 0xD0 <= m <= 0xD7:  # markers without a length
            i += 2
            continue
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack('>HH', d[i + 5:i + 9])
            return w, h, d[i + 9]
        i += 2 + struct.unpack('>H', d[i + 2:i + 4])[0]
    raise ValueError('no SOF marker')

class Img:
    def __init__(self, name, data):
        self.name, self.data = name, data
        self.w, self.h, self.comps = sof(data)

class Loader:
    """Any picture -> JPEG via ffmpeg, once per (file, size). Broken or missing = None."""
    def __init__(self, tmp, base):
        self.tmp, self.base, self.cache = tmp, base, {}

    def get(self, path, side):
        path = os.path.join(self.base, os.path.expanduser(str(path)))
        key = (os.path.normcase(os.path.abspath(path)), side)
        if key not in self.cache:
            self.cache[key] = self.convert(path, side, len(self.cache) + 1)
        return self.cache[key]

    def convert(self, path, side, n):
        out = os.path.join(self.tmp, 'im%d.jpg' % n)
        vf = "scale='min(%d,iw)':'min(%d,ih)':force_original_aspect_ratio=decrease,format=yuvj444p" % (side, side)
        try:
            if not os.path.isfile(path):
                raise OSError('not found')
            r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-vf', vf, '-frames:v', '1',
                                '-q:v', '3', out], stdin=subprocess.DEVNULL, capture_output=True,
                               text=True, errors='replace')
            if r.returncode or not os.path.isfile(out):
                raise OSError((r.stderr.strip().splitlines() or ['ffmpeg failed'])[-1])
            with open(out, 'rb') as f:
                return Img('Im%d' % n, f.read())
        except (OSError, ValueError) as e:
            print('warning: %s: %s (drawn as a placeholder)' % (path, e), file=sys.stderr)
            return None

def wrap(s, font, size, maxw):
    rows, cur = [], ''
    for word in s.split():
        while width(word, font, size) > maxw:          # long paths get chopped
            k = len(word) - 1
            while k > 1 and width(word[:k], font, size) > maxw:
                k -= 1
            if cur:
                rows.append(cur)
                cur = ''
            rows.append(word[:k])
            word = word[k:]
        t = cur + ' ' + word if cur else word
        if cur and width(t, font, size) > maxw:
            rows.append(cur)
            t = word
        cur = t
    return rows + [cur] if cur else rows

# flow items are (height, kind, ...): 't' text row, 'g' gap, 'h' table header, 'r' table row
def text_items(lines):
    out = []
    for raw in lines:
        s = str(raw).rstrip()
        if not s.strip():
            out.append((LEAD / 2, 'g'))
            continue
        bullet = s[:2] in ('- ', '* ')
        ind = 12.0 if bullet else 0.0
        for i, row in enumerate(wrap(s[2:] if bullet else s, 'F1', TSIZE, CW - ind)):
            out.append((LEAD, 't', ind, row, bullet and i == 0))
    return out

def table_items(t):
    head = [str(c) for c in t.get('header') or []]
    rows = [[str(c) for c in r] for r in t.get('rows') or []]
    nc = max([len(head)] + [len(r) for r in rows])
    if not nc:
        return None, []
    head += [''] * (nc - len(head))
    rows = [r + [''] * (nc - len(r)) for r in rows]
    nat = [max([width(head[i], 'F2', TBS)] + [width(r[i], 'F1', TBS) for r in rows]) + 2 * CPAD + 4
           for i in range(nc)]
    isnum = re.compile(r'[-+]?\d*\.?\d+%?')
    tab = {'head': head, 'rows': rows, 'w': [w * CW / sum(nat) for w in nat],   # always full width
           'right': [any(r[i] for r in rows) and all(isnum.fullmatch(r[i].strip()) for r in rows if r[i])
                     for i in range(nc)]}
    return tab, ([(RH, 'h')] if any(head) else []) + [(RH, 'r', i) for i in range(len(rows))]

def paginate(items, first_budget, has_head):
    pages, cur, used, budget = [], [], 0.0, first_budget
    for it in items:
        if it[1] == 'g' and not cur and pages:          # no gap at the top of a fresh page
            continue
        lead_in = has_head and it[1] == 'r' and (not cur or cur[-1][1] not in 'hr')
        need = it[0] + (RH if lead_in or it[1] == 'h' else 0)   # a header never sits alone at the bottom
        if used + need > budget and (cur or budget < H):
            pages.append(cur)
            cur, used, budget = [], 0.0, H
            if it[1] == 'g':
                continue
            lead_in = has_head and it[1] == 'r'
        if lead_in:                                     # table carries over: repeat its header
            cur.append((RH, 'h'))
            used += RH
        cur.append(it)
        used += it[0]
    return pages + [cur]

def draw_item(pg, it, y, tab):
    if it[1] == 't':
        if it[4]:
            pg.text(ML + 2, y - TSIZE, '\u2022', 'F1', TSIZE, DIM)
        pg.text(ML + it[2], y - TSIZE, it[3])
    elif it[1] in ('h', 'r'):
        head = it[1] == 'h'
        if head or it[2] % 2:
            pg.rect(ML, y - RH, CW, RH, HEAD if head else ZEBRA)
        font, x = ('F2' if head else 'F1'), ML
        for w, c, right in zip(tab['w'], tab['head'] if head else tab['rows'][it[2]], tab['right']):
            s = fit(c, font, TBS, w - 2 * CPAD)
            pg.text(x + w - CPAD if right else x + CPAD, y - RH + 4.3, s, font, TBS, INK, 'r' if right else 'l')
            x += w

def grid(pg, ims, top, cols, cw, ch, gx, gy, csize):
    """Images fitted into cw x ch boxes, captions under them; a short last row sits centred."""
    y = top
    for r in range(math.ceil(len(ims) / cols)):
        row = ims[r * cols:(r + 1) * cols]
        rh = min(ch, max(cw * i.h / i.w if i else cw * 9 / 16 for i, _ in row))   # rows hug their pictures
        y -= rh
        x = ML + (cols - len(row)) * (cw + gx) / 2
        for img, cap in row:
            if img:
                s = min(cw / img.w, rh / img.h)
                w, h = img.w * s, img.h * s
                pg.image(img, x + (cw - w) / 2, y + (rh - h) / 2, w, h)
                pg.frame(x + (cw - w) / 2, y + (rh - h) / 2, w, h, FAINT)
            else:
                pg.frame(x, y, cw, rh, FAINT)
                pg.text(x + cw / 2, y + rh / 2 - 3, 'image missing', 'F1', csize, DIM, 'c')
            if cap:
                pg.text(x + cw / 2, y - csize - 1.5, fit(cap, 'F1', csize, cw), 'F1', csize, DIM, 'c')
            x += cw + gx
        y -= csize + 5 + gy

def header(pg, title, sub, badge):
    bw = 0.0
    if badge:
        badge = fit(badge, 'F2', 9, 200)
        bw = width(badge, 'F2', 9) + 16
        pg.rect(PW - MR - bw, PH - MT - 17, bw, 18, BADGES.get(badge.strip().upper(), GREY_BADGE))
        pg.text(PW - MR - bw / 2, PH - MT - 11.5, badge, 'F2', 9, (1, 1, 1), 'c')
        bw += 12
    pg.text(ML, PH - MT - 14, fit(title, 'F2', 18, CW - bw), 'F2', 18)
    if sub:
        pg.text(ML, PH - MT - 31, fit(sub, 'F1', 10.5, CW - bw), 'F1', 10.5, DIM)
    pg.line(ML, PH - MT - 40, PW - MR, PH - MT - 40, FAINT)

def image_list(p, loader, side):
    return [(loader.get(i.get('path', ''), side), str(i.get('caption', '')))
            for i in (x if isinstance(x, dict) else {'path': x} for x in p.get('images') or [])]

def regular(p, loader):
    """Text, then table, then the image grid. Too much? Images shrink first, then text moves on."""
    t_items = text_items(p.get('text') or [])
    tab, r_items = table_items(p.get('table') or {})
    items = t_items + ([(GAP, 'g')] if t_items and r_items else []) + r_items
    ims = image_list(p, loader, MAX_SIDE)
    cols, rows = GRIDS.get(len(ims), (4, math.ceil(len(ims) / 4)))
    cw = (CW - (cols - 1) * GX) / cols
    nat = max([cw * i.h / i.w if i else cw * 9 / 16 for i, _ in ims] or [0])
    keep = rows * (min(MIN_IMG, nat) + 13) + (rows - 1) * GY + GAP if ims else 0
    out = []
    for n, chunk in enumerate(paginate(items, H - keep, bool(tab and any(tab['head'])))):
        pg = Page()
        header(pg, str(p.get('title', '')) + (' (cont.)' if n else ''), p.get('subtitle'), p.get('badge'))
        y = TOP
        for it in chunk:
            draw_item(pg, it, y, tab)
            y -= it[0]
        if n == 0 and ims:
            top = y - (GAP if chunk else 0)
            grid(pg, ims, top, cols, cw, min(nat, (top - MB - (rows - 1) * GY) / rows - 13), GX, GY, 8.0)
        out.append(pg)
    return out

def contact(p, loader):
    """Thumbnails, 40 a sheet, column count picked for the biggest total picture area."""
    ims, out = image_list(p, loader, THUMB_SIDE), []
    for k in range(0, max(len(ims), 1), 40):
        part, pg = ims[k:k + 40], Page()
        header(pg, str(p.get('title', 'Contact sheet')) + (' (cont.)' if k else ''), p.get('subtitle'), p.get('badge'))
        aspects = [i.w / i.h if i else 16 / 9 for i, _ in part]
        best = None
        for cols in range(1, len(part) + 1):
            rows = math.ceil(len(part) / cols)
            cw, ch = (CW - (cols - 1) * 6) / cols, (H - (rows - 1) * 6) / rows - 11
            if ch >= 8:
                area = sum(min(cw / a, ch) ** 2 * a for a in aspects)
                if not best or area > best[0]:
                    best = (area, cols, cw, ch)
        if best:
            grid(pg, part, TOP, best[1], best[2], best[3], 6, 6, 7.0)
        out.append(pg)
    return out

def cover(m, toc, ntoc):
    out = []
    for k in range(ntoc):
        pg, y = Page(), PH - 130
        pg.text(ML, y, fit(m.get('title', 'Layouts'), 'F2', 30, CW), 'F2', 30)
        if m.get('subtitle'):
            pg.text(ML, y - 26, fit(m['subtitle'], 'F1', 14, CW), 'F1', 14, DIM)
        pg.line(ML, y - 44, PW - MR, y - 44, FAINT)
        pg.text(ML, y - 66, 'CONTENTS' + (' (cont.)' if k else ''), 'F2', 9, DIM)
        y -= 90
        for title, badge, no in toc[k * TOC_PER:(k + 1) * TOC_PER]:
            right = PW - MR - 24                       # page number column
            pg.text(PW - MR, y, str(no), 'F1', 11, INK, 'r')
            if badge:
                b = fit(badge, 'F2', 8, 80)
                right -= width(b, 'F2', 8)
                pg.text(right, y + 1, b, 'F2', 8, BADGES.get(b.strip().upper(), DIM))
                right -= 8
            t = fit(title, 'F1', 11, right - ML - 30)
            pg.text(ML, y, t, 'F1', 11)
            pg.line(ML + width(t, 'F1', 11) + 6, y + 1, right - 6, y + 1, FAINT, 0.8, '[0.8 3] 0')
            y -= TOC_LEAD
        out.append(pg)
    return out

def write_pdf(path, pages, title):
    objs = [None, None]                                # 1 catalog, 2 page tree

    def add(b):
        objs.append(b)
        return len(objs)

    def stream(d, data):
        return b'<< %s /Length %d >>\nstream\n' % (d, len(data)) + data + b'\nendstream'

    fonts = [add(b'<< /Type /Font /Subtype /Type1 /BaseFont /%s /Encoding /WinAnsiEncoding >>' % f)
             for f in (b'Helvetica', b'Helvetica-Bold')]
    refs, kids = {}, []
    for pg in pages:
        for name, img in sorted(pg.imgs.items()):
            if name not in refs:
                cs = {1: b'/DeviceGray', 4: b'/DeviceCMYK /Decode [1 0 1 0 1 0 1 0]'}.get(img.comps, b'/DeviceRGB')
                refs[name] = add(stream(b'/Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace %s '
                                        b'/BitsPerComponent 8 /Filter /DCTDecode' % (img.w, img.h, cs), img.data))
    for pg in pages:
        c = add(stream(b'/Filter /FlateDecode', zlib.compress(b'\n'.join(pg.ops), 9)))
        xo = b''.join(b'/%s %d 0 R ' % (n.encode(), refs[n]) for n in sorted(pg.imgs))
        kids.append(add(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %s] /Resources << /Font << /F1 %d 0 R '
                        b'/F2 %d 0 R >> /XObject << %s>> >> /Contents %d 0 R >>'
                        % (num(PW, PH).encode(), fonts[0], fonts[1], xo, c)))
    objs[0] = b'<< /Type /Catalog /Pages 2 0 R >>'
    objs[1] = b'<< /Type /Pages /Kids [%s] /Count %d >>' % (b' '.join(b'%d 0 R' % k for k in kids), len(kids))
    info = add(b'<< /Title ' + pdfstr(title) + b' /Producer (make_layout_pdf.py) >>')
    out, offs = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'), []
    for i, b in enumerate(objs, 1):
        offs.append(len(out))
        out += b'%d 0 obj\n' % i + b + b'\nendobj\n'
    xref = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1)
    out += b''.join(b'%010d 00000 n \n' % o for o in offs)
    out += b'trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, info, xref)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path + '.part', 'wb') as f:
        f.write(out)
    os.replace(path + '.part', path)
    return len(out)

def verify(path, npages):
    """Re-read the file: every xref offset lands on its 'N 0 obj', stream lengths add up."""
    with open(path, 'rb') as f:
        d = f.read()
    if not d.startswith(b'%PDF-') or not d.rstrip().endswith(b'%%EOF'):
        raise SystemExit('broken PDF: header or %%EOF missing')
    sx = int(d[d.rindex(b'startxref') + 9:].split()[0])
    rows = d[sx:].split(b'\n')
    if rows[0] != b'xref':
        raise SystemExit('broken PDF: startxref does not point at the xref table')
    first, count = map(int, rows[1].split())
    seen = 0
    for i in range(1, count):
        e, obj = rows[2 + i], b'%d 0 obj\n' % (first + i)
        off = int(e[:10])
        if len(e) != 19 or not d.startswith(obj, off):
            raise SystemExit('broken PDF: xref entry %d points at the wrong place' % (first + i))
        seen += d.startswith(b'<< /Type /Page ', off + len(obj))
        m = re.match(rb'<<[^\n]*/Length (\d+) >>\nstream\n', d[off + len(obj):off + len(obj) + 400])
        if m:
            s, n = off + len(obj) + m.end(), int(m.group(1))
            if d[s + n:s + n + 10] != b'\nendstream':
                raise SystemExit('broken PDF: stream length off in object %d' % (first + i))
            if b'/FlateDecode' in m.group(0):
                zlib.decompress(d[s:s + n])
    if seen != npages:
        raise SystemExit('broken PDF: %d page objects, expected %d' % (seen, npages))
    return count - 1

def main():
    ap = argparse.ArgumentParser(description='Layout review PDF from a JSON manifest.')
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    with open(a.manifest, encoding='utf-8-sig') as f:
        m = json.load(f)
    mp = m.get('pages') or []
    ntoc = max(1, math.ceil(len(mp) / TOC_PER))
    with tempfile.TemporaryDirectory(prefix='layoutpdf_') as tmp:
        loader = Loader(tmp, os.path.dirname(os.path.abspath(a.manifest)))
        body, toc = [], []
        for p in mp:
            toc.append((p.get('title') or 'untitled', p.get('badge'), ntoc + len(body) + 1))
            body += contact(p, loader) if p.get('contact') else regular(p, loader)
    pages = cover(m, toc, ntoc) + body
    for i, pg in enumerate(pages, 1):
        if i > 1:
            pg.text(ML, 20, fit(m.get('title', ''), 'F1', 8, CW / 2), 'F1', 8, DIM)
        pg.text(PW - MR, 20, '%d / %d' % (i, len(pages)), 'F1', 8, DIM, 'r')
    size = write_pdf(a.out, pages, m.get('title', ''))
    nobj = verify(a.out, len(pages))
    print('%s: %d pages, %d objects, %.1f KB, xref ok' % (a.out, len(pages), nobj, size / 1024.0))

if __name__ == '__main__':
    main()
