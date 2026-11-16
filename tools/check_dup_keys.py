"""Hunt for duplicate x:Key values in loose XAML. One repeated resource key can break
the whole resource dictionary it sits in, and a merge or a copy-paste makes one
very easily.

Nested resource scopes are allowed to reuse a key and stock does exactly that in
places, so a key only gets flagged when our copy repeats it more often than the
stock copy of the same file does. Exits 1 if any file has a new duplicate.

python -I tools/check_dup_keys.py <mod>/mediapc/UI <stock UI.zip>
"""
import collections
import os
import re
import sys
import zipfile


def keys(t):
    return collections.Counter(re.findall(r'x:Key="([^"]+)"', t))


def main():
    root, stock = sys.argv[1], zipfile.ZipFile(sys.argv[2])
    names = {n.lower(): n for n in stock.namelist()}
    bad = 0
    for d, _, fs in os.walk(root):
        for f in fs:
            if not f.lower().endswith('.xaml'):
                continue
            rel = os.path.relpath(os.path.join(d, f), root).replace('\\', '/')
            c = keys(open(os.path.join(d, f), 'rb').read().decode('utf-8-sig', 'replace'))
            s = keys(stock.read(names[rel.lower()]).decode('utf-8-sig', 'replace')) if rel.lower() in names else collections.Counter()
            dup = [k for k, v in c.items() if v > 1 and v > s.get(k, 0)]
            if dup:
                bad += 1
                print(f'{rel}: {dup[:6]}')
    print(f'files with new duplicate keys: {bad}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
