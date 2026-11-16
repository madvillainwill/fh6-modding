"""Three-way rebase of loose UI overrides onto the current game.

  ours    the mod's loose file, mods/<Mod>/mediapc/UI/<rel>
  base    the OLD stock copy it was made from, out of an old full UI.zip. The VCCC
          minimap's UI.zip does nicely: it carries the pre-Drift-Attack stock copy
          of every file VCCC didn't touch.
  theirs  the current stock copy, game media/UI.zip

git merge-file does the real work. Clean merges go to --out in the same layout.
Conflicts are listed and NOT written; keep the old copy or merge those by hand. A
merge that won't parse when stock does counts as a conflict too. Results identical
to current stock get reported as unchanged: that override has nothing left to say.

--base-from-stock is for files whose copy in the old zip carries edits of its own
(with the minimap zip, the files VCCC did edit); current stock becomes their base.

python -I tools/rebase_loose.py <mod>/mediapc/UI <old UI.zip> <stock UI.zip> --out DIR [--skip rel,rel] [--base-from-stock rel,rel]
"""
import argparse
import os
import subprocess
import sys
import tempfile
import zipfile
import xml.dom.minidom


def text(raw):
    return raw.decode('utf-8-sig').replace('\r\n', '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('loose')
    ap.add_argument('old')
    ap.add_argument('stock')
    ap.add_argument('--out', required=True)
    ap.add_argument('--skip', default='')
    ap.add_argument('--base-from-stock', default='', help='rel,rel: files whose old UI.zip copy carries edits of its own; use the current stock copy as their base')
    a = ap.parse_args()
    old, stock = zipfile.ZipFile(a.old), zipfile.ZipFile(a.stock)
    on = {n.lower(): n for n in old.namelist()}
    sn = {n.lower(): n for n in stock.namelist()}
    skip = {s.strip().lower() for s in a.skip.split(',') if s.strip()}
    from_stock = {s.strip().lower() for s in a.base_from_stock.split(',') if s.strip()}
    res = {'clean': [], 'unchanged': [], 'conflict': [], 'base-is-current': [], 'no-base': [], 'skipped': []}
    tmp = tempfile.mkdtemp()
    for d, _, files in os.walk(a.loose):
        for f in files:
            if not f.lower().endswith(('.xaml', '.xml')):
                continue
            rel = os.path.relpath(os.path.join(d, f), a.loose).replace('\\', '/')
            if rel.lower() in skip:
                res['skipped'].append(rel); continue
            if rel.lower() not in on or rel.lower() not in sn:
                res['no-base'].append(rel); continue
            ours_raw = open(os.path.join(d, f), 'rb').read()
            theirs_raw = stock.read(sn[rel.lower()])
            base_raw = theirs_raw if rel.lower() in from_stock else old.read(on[rel.lower()])
            o, b, t = text(ours_raw), text(base_raw), text(theirs_raw)
            if b == t:
                res['base-is-current'].append(rel); continue        # stock never moved, so the mod's file is already current
            paths = []
            for name, s in (('o', o), ('b', b), ('t', t)):
                p = os.path.join(tmp, name)
                with open(p, 'w', encoding='utf-8', newline='\n') as fh:
                    fh.write(s)
                paths.append(p)
            r = subprocess.run(['git', 'merge-file', '-p', '-L', 'mod', '-L', 'oldstock', '-L', 'stock'] + paths,
                               capture_output=True)
            merged = r.stdout.decode('utf-8')
            if r.returncode != 0:
                res['conflict'].append((rel, r.returncode)); continue
            if merged == t:
                res['unchanged'].append(rel)
            nl = '\r\n' if b'\r\n' in theirs_raw else '\n'
            out = merged.replace('\n', nl).encode('utf-8')
            if ours_raw.startswith(b'\xef\xbb\xbf'):
                out = b'\xef\xbb\xbf' + out
            try:
                xml.dom.minidom.parseString(out)
            except Exception as e:
                try:
                    xml.dom.minidom.parseString(theirs_raw)
                    res['conflict'].append((rel, f'merge parses badly: {e}')); continue
                except Exception:
                    pass
            dst = os.path.join(a.out, *rel.split('/'))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as fh:
                fh.write(out)
            res['clean'].append(rel)
    for k, v in res.items():
        print(f'== {k} ({len(v)})')
        for x in sorted(v, key=str):
            print('   ', x)


if __name__ == '__main__':
    main()
