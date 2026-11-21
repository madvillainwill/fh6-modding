"""Resource census of the stock UI tree (work/stock/UI). Tolerant tokenizer (23 stock files are not strict XML).
Writes census.json next to this script.
python -I census.py <ui_root>
"""
import json
import os
import re
import sys

ROOT = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'census.json')

COMMENT = re.compile(r'<!--.*?-->', re.S)
TAG = re.compile(r'<(/?)([A-Za-z_][\w.:-]*)((?:\s+[\w.:-]+\s*=\s*(?:"[^"]*"|\'[^\']*\'))*)\s*(/?)>', re.S)
ATTR = re.compile(r'([\w.:-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')')
# references
REF_EXT = re.compile(r'\{(StaticResource|DynamicResource)\s+(?:ResourceKey\s*=\s*)?([^}\s,]+)')
REF_EL = re.compile(r'<(StaticResource|DynamicResource)\s+ResourceKey\s*=\s*"([^"]+)"')


def blank_comments(t):
    # keep offsets: replace comment chars with spaces (newlines kept)
    return COMMENT.sub(lambda m: re.sub(r'[^\n]', ' ', m.group(0)), t)


def local(n):
    return n.split(':')[-1]


def files():
    for d, _, fs in os.walk(ROOT):
        for f in fs:
            if f.lower().endswith('.xaml'):
                p = os.path.join(d, f)
                yield os.path.relpath(p, ROOT).replace('\\', '/'), p


defs = []      # resource definitions
refs = []      # reference sites
file_info = {}
for rel, p in sorted(files()):
    raw = open(p, 'rb').read().decode('utf-8-sig', 'replace')
    t = blank_comments(raw)
    line_starts = [0] + [m.end() for m in re.finditer('\n', t)]

    def line_of(off):
        lo, hi = 0, len(line_starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if line_starts[mid] <= off:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    stack = []  # entries: dict(name, start, end_of_start_tag, key or None, defidx)
    root_tag = None
    keyed_spans = []  # (start, end, defidx)
    for m in TAG.finditer(t):
        close, name, attrs, selfc = m.group(1), m.group(2), m.group(3), m.group(4)
        if close:
            # pop to matching
            for i in range(len(stack) - 1, -1, -1):
                if stack[i]['name'] == name:
                    for e in stack[i:][::-1]:
                        if e['defidx'] is not None:
                            d = defs[e['defidx']]
                            d['end'] = m.end()
                            inner = t[e['tagend']:m.start()]
                            d['inner'] = inner.strip() if '<' not in inner else None
                            d['body'] = t[e['start']:m.end()]
                            keyed_spans.append((e['start'], m.end(), e['defidx']))
                    del stack[i:]
                    break
            continue
        if name.startswith('?') or name.startswith('!'):
            continue
        a = {k: (v1 if v1 is not None and v1 != '' or v2 is None else v2) for k, v1, v2 in ATTR.findall(attrs)}
        if root_tag is None:
            root_tag = local(name)
        key = a.get('x:Key')
        defidx = None
        if key is not None:
            parents = [s['name'] for s in stack]
            depth_res = sum(1 for s in parents if s.endswith('.Resources') or local(s) == 'ResourceDictionary')
            # scope
            enclosing_keyed = any(s['defidx'] is not None for s in stack)
            d = dict(key=key, type=local(name), tag=name, file=rel, line=line_of(m.start()), attrs=a,
                     parents=[local(x) for x in parents][-4:], nested_in_resource=enclosing_keyed,
                     start=m.start(), end=m.end(), inner=None, body=t[m.start():m.end()])
            defs.append(d)
            defidx = len(defs) - 1
        if selfc:
            if defidx is not None:
                keyed_spans.append((m.start(), m.end(), defidx))
            continue
        stack.append(dict(name=name, start=m.start(), tagend=m.end(), defidx=defidx))
    # unclosed keyed elements
    for e in stack:
        if e['defidx'] is not None:
            keyed_spans.append((e['start'], len(t), e['defidx']))
    file_info[rel] = dict(root=root_tag, lines=len(line_starts))
    # references
    for rx in (REF_EXT, REF_EL):
        for m in rx.finditer(t):
            kind, key = m.group(1), m.group(2)
            off = m.start()
            owner = None
            best = None
            for s, e, di in keyed_spans:
                if s <= off < e and (best is None or s > best):
                    best, owner = s, di
            # BasedOn?
            pre = t[max(0, off - 12):off]
            refs.append(dict(key=key, kind=kind, file=rel, line=line_of(off), owner=owner,
                             based_on='BasedOn' in pre))

# strip bodies for json size: keep short body for value types
for d in defs:
    b = d.pop('body')
    d['body_len'] = len(b)
    d['body_refs'] = sorted(set(k for _, k in REF_EXT.findall(b)) | set(k for _, k in REF_EL.findall(b)))
    d.pop('start'); d.pop('end')
json.dump(dict(defs=defs, refs=refs, files=file_info), open(OUT, 'w'), indent=0)
print(len(defs), 'defs', len(refs), 'refs', len(file_info), 'files')
