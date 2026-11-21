"""Thumbnail contact sheets for UI texture zips.

python -I thumbs.py <out dir> <name> <zip rel to media/UI/Textures> [--prefix P ...] [--size T] [--cols C] [--rows R]

Writes <out>/<name>_p<NN>.png pages and <out>/<name>_index.tsv (idx, entry, w, h, format, mips, page, note).
Index numbers count entries in archive order (directories skipped), after the prefix filter.
"""
import argparse
import math
import os
import sys
import zipfile

here = os.path.dirname(os.path.abspath(__file__))
def _find_root(start):
    d = start
    while not os.path.exists(os.path.join(d, 'tools', 'game_path.py')):
        p = os.path.dirname(d)
        if p == d:
            raise SystemExit('repo root (folder with tools/game_path.py) not found above ' + start)
        d = p
    return d


root = _find_root(here)
sys.path.insert(0, os.path.join(root, 'tools'))
sys.path.insert(0, here)
import numpy as np  # noqa: E402
import game_path  # noqa: E402
import imgio  # noqa: E402
import texdec  # noqa: E402


def decode_webp(data):
    """WebP via ffmpeg (the 154 OfflineThumbnails entries are WebP, not swatchbin)."""
    import subprocess, tempfile
    tf = tempfile.NamedTemporaryFile(suffix='.webp', delete=False)
    tf.write(data); tf.close()
    pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                         '-of', 'csv=p=0', tf.name], capture_output=True, text=True)
    w, h = [int(v) for v in pr.stdout.strip().split(',')[:2]]
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', tf.name, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'],
                         capture_output=True, check=True).stdout
    os.unlink(tf.name)
    return {'rgba': np.frombuffer(raw, np.uint8)[:w * h * 4].reshape(h, w, 4), 'w': w, 'h': h, 'fmt': 'WebP',
            'note': '', 'mips': ''}


def thumb(rgba, T):
    h, w = rgba.shape[:2]
    f = max(1, math.ceil(max(h, w) / T))
    t = imgio.box_down(rgba, f) if f > 1 else rgba
    h, w = t.shape[:2]
    if max(h, w) * 2 <= T and max(h, w) > 0:
        k = T // max(h, w)
        t = imgio.nearest(t, k)
    return t[:T, :T]


def run(out, name, zrel, prefixes=(), T=128, cols=12, rows=8, entries=None):
    z = zipfile.ZipFile(game_path.media('UI', 'Textures', *zrel.split('/')))
    names = [i.filename for i in z.infolist() if not i.is_dir()]
    if prefixes:
        names = [n for n in names if any(n.lower().startswith(p.lower()) for p in prefixes)]
    if entries is not None:
        names = [n for n in names if n in entries]
    CW, CH = T + 16, T + 32
    per = cols * rows
    rows_out = []
    pages = []
    for p0 in range(0, len(names), per):
        chunk = names[p0:p0 + per]
        nr = math.ceil(len(chunk) / cols)
        canvas = np.full((nr * CH, cols * CW, 3), 28, np.uint8)
        labels = []
        pg = p0 // per + 1
        for i, n in enumerate(chunk):
            idx = p0 + i
            r, c = divmod(i, cols)
            x0, y0 = c * CW + 8, r * CH + 4
            data = z.read(n)
            note = ''
            try:
                if data[:4] == b'burG':
                    d = texdec.read_swatch(data, max_dim=T)
                elif data[:4] == b'RIFF' and data[8:12] == b'WEBP':
                    d = decode_webp(data)
                else:
                    d = {'note': 'magic ' + data[:4].hex(), 'rgba': None}
            except Exception as e:                       # noqa: BLE001
                d = {'note': 'decode error %s' % e, 'rgba': None}
            note = d.get('note', '')
            if d.get('rgba') is not None:
                t = thumb(d['rgba'], T)
                th, tw = t.shape[:2]
                ox, oy = x0 + (T - tw) // 2, y0 + (T - th) // 2
                canvas[oy:oy + th, ox:ox + tw] = imgio.composite(t, cs=8)
            else:
                canvas[y0:y0 + T, x0:x0 + T] = (90, 0, 90)
            w, h, fmt = d.get('w', ''), d.get('h', ''), d.get('fmt', '')
            fn = texdec.FMT_NAME.get(fmt, str(fmt)) if fmt != '' else ''
            base = n.rsplit('/', 1)[-1].rsplit('.', 1)[0]
            maxc = (CW - 4) // 6
            labels.append((x0 - 6, y0 + T + 2, ('#%d %sx%s %s' % (idx, w, h, fn.split(' ')[0]))[:maxc], 'cyan', 10))
            labels.append((x0 - 6, y0 + T + 15, base[:maxc], 'white', 10))
            rows_out.append((idx, n, w, h, fn, d.get('mips', ''), pg, note,
                             ' '.join('%s:%d' % kv for kv in sorted((d.get('modes') or {}).items()))))
        fnm = '%s_p%02d.png' % (name, pg)
        imgio.write_png(canvas, os.path.join(out, fnm), labels)
        pages.append(fnm)
    with open(os.path.join(out, name + '_index.tsv'), 'w', encoding='utf-8') as fh:
        fh.write('idx\tentry\tw\th\tformat\tmips\tpage\tnote\tbc7_modes_sampled\n')
        for row in rows_out:
            fh.write('\t'.join(str(x) for x in row) + '\n')
    return pages, rows_out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('name'); ap.add_argument('zip')
    ap.add_argument('--prefix', action='append', default=[])
    ap.add_argument('--size', type=int, default=128)
    ap.add_argument('--cols', type=int, default=12)
    ap.add_argument('--rows', type=int, default=8)
    a = ap.parse_args()
    pages, rows = run(a.out, a.name, a.zip, a.prefix, a.size, a.cols, a.rows)
    print(a.name, len(rows), 'entries', len(pages), 'pages', sum(1 for r in rows if r[7]), 'notes')
