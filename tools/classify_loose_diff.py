"""classify_zip_diff for loose override files: mods/<Mod>/mediapc/UI/** vs the stock UI.zip.

python -I tools/classify_loose_diff.py <mod folder>/mediapc/UI <stock UI.zip> [--show REL]
"""
import difflib
import os
import sys
import zipfile


def norm(raw):
    return [l.strip() for l in raw.decode('utf-8-sig', 'replace').replace('\r\n', '\n').split('\n') if l.strip()]


def main():
    root, stock = sys.argv[1], zipfile.ZipFile(sys.argv[2])
    show = sys.argv[sys.argv.index('--show') + 1] if '--show' in sys.argv else None
    names = {n.lower(): n for n in stock.namelist()}
    rows = []
    for d, _, files in os.walk(root):
        for f in files:
            if not f.lower().endswith(('.xaml', '.xml')):
                continue
            rel = os.path.relpath(os.path.join(d, f), root).replace('\\', '/')
            sn = names.get(rel.lower())
            if not sn:
                rows.append(('no-stock', rel, 0, 0)); continue
            a, b = norm(stock.read(sn)), norm(open(os.path.join(d, f), 'rb').read())
            if a == b:
                rows.append(('identical', rel, 0, 0)); continue
            ours = theirs = 0
            for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
                if tag in ('replace', 'delete'):
                    theirs += i2 - i1
                if tag in ('replace', 'insert'):
                    ours += j2 - j1
            rows.append(('stale' if ours == 0 else 'edit' if theirs == 0 else 'mixed', rel, ours, theirs))
            if show and rel.lower() == show.lower():
                print('\n'.join(difflib.unified_diff(a, b, 'stock', 'mod', n=1, lineterm='')))
    if show:
        return
    for kind in ('edit', 'mixed', 'stale', 'identical', 'no-stock'):
        sel = sorted(r for r in rows if r[0] == kind)
        if sel:
            print(f'== {kind} ({len(sel)})')
            for _, n, o, t in sel:
                print(f'   {n:66} mod-only {o:5}  stock-only {t:5}')


if __name__ == '__main__':
    main()
