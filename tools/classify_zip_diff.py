"""Which entries of a modded game zip are real edits and which are just stale copies?

For every entry whose content differs from the current stock zip, count the lines
only the mod has ("ours") and the lines only stock has ("theirs"), and flag:
  stale      - the mod has nothing of its own; stock just moved on (take stock)
  edit       - the mod adds lines and stock added nothing the mod lacks (safe to keep the mod's copy)
  mixed      - both sides have lines the other lacks: needs a merge (mod edit on an old base)
  mod-only / stock-only - entry exists on one side only

python -I tools/classify_zip_diff.py <mod.zip> <stock.zip> [--show NAME]
"""
import difflib
import sys
import zipfile


def lines(z, n):
    return z.read(n).decode('utf-8-sig', 'replace').replace('\r\n', '\n').split('\n')


def norm(ls):
    return [l.strip() for l in ls if l.strip()]


def main():
    mod, stock = zipfile.ZipFile(sys.argv[1]), zipfile.ZipFile(sys.argv[2])
    show = sys.argv[sys.argv.index('--show') + 1] if '--show' in sys.argv else None
    mn, sn = set(mod.namelist()), set(stock.namelist())
    rows = []
    for n in sorted(mn | sn):
        if n not in sn:
            rows.append(('mod-only', n, 0, 0)); continue
        if n not in mn:
            rows.append(('stock-only', n, 0, 0)); continue
        a, b = mod.read(n), stock.read(n)
        if a == b:
            continue
        if not n.lower().endswith(('.xaml', '.xml', '.txt', '.ini', '.json')):
            rows.append(('binary', n, len(a), len(b))); continue
        la, lb = norm(lines(mod, n)), norm(lines(stock, n))
        if la == lb:
            rows.append(('whitespace', n, 0, 0)); continue
        ours = theirs = 0
        for op in difflib.SequenceMatcher(None, lb, la, autojunk=False).get_opcodes():
            tag, i1, i2, j1, j2 = op
            if tag in ('replace', 'delete'):
                theirs += i2 - i1
            if tag in ('replace', 'insert'):
                ours += j2 - j1
        kind = 'stale' if ours == 0 else ('edit' if theirs == 0 else 'mixed')
        rows.append((kind, n, ours, theirs))
        if show and n == show:
            print('\n'.join(difflib.unified_diff(lb, la, 'stock', 'mod', n=1, lineterm='')))
    if show:
        return
    for kind in ('edit', 'mixed', 'stale', 'whitespace', 'binary', 'mod-only', 'stock-only'):
        sel = [r for r in rows if r[0] == kind]
        if sel:
            print(f'== {kind} ({len(sel)})')
            for _, n, o, t in sel:
                print(f'   {n:70} mod-only lines {o:5}  stock-only lines {t:5}')


if __name__ == '__main__':
    main()
