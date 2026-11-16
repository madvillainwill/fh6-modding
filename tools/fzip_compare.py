"""Compare two Forza game zips entry by entry: order, names, decompressed
content, and dates/attributes. After an fzip_repack.py edit it should list
only the entries you replaced; anything more and the repack did something you
didn't ask for.

Both zips go through fzip_repack's verify() first, so one with a broken layout
fails before any comparing happens.

Usage: python -I fzip_compare.py <a.zip> <b.zip>
"""
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fzip_repack import parse, verify  # noqa: E402


def content(e):
    return zlib.decompress(e['raw'], -15) if e['method'] == 8 else e['raw']


def main():
    a_buf, b_buf = open(sys.argv[1], 'rb').read(), open(sys.argv[2], 'rb').read()
    verify(a_buf)
    verify(b_buf)
    a, _ = parse(a_buf)
    b, _ = parse(b_buf)
    an = [e['name_b'] for e in a]
    bn = [e['name_b'] for e in b]
    print(f'entries: {len(a)} vs {len(b)}; same names in same order: {an == bn}')
    changed = [x['name_b'].decode() for x, y in zip(a, b) if content(x) != content(y)]
    meta = [x['name_b'].decode() for x, y in zip(a, b)
            if (x['mtime'], x['mdate'], x['eattr'], x['iattr']) != (y['mtime'], y['mdate'], y['eattr'], y['iattr'])]
    print(f'entries with different content: {len(changed)}')
    for n in changed:
        print(f'  {n}')
    print(f'entries with different dates/attributes: {len(meta)}')


if __name__ == '__main__':
    main()
