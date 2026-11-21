"""Counts behind our-build.md: our minimap UI.zip and HUD files against the stock UI.

Reads everything in memory and writes nothing. Run from the repo root:

    python -I notes/knowledge/scripts/ourbuild_inventory.py [mods/VCCC-Minimap/mediapc/UI.zip] [work/stock/UI]

Prints: zip entries that differ from stock, key and named-element counts of Controls/HUDAnnaControl.xaml (added,
changed, removed; each added key with its line, type and reference lines), stock parts whose parent or layout
attributes changed, unreferenced keys, the idle-screen schedule, and the loose HUD files of every VCCC-DarkMode*
folder compared with VCCC-DarkMode.
"""
import difflib
import glob
import os
import re
import sys
import xml.parsers.expat
import zipfile

XNS = 'http://schemas.microsoft.com/winfx/2006/xaml'
ZIP = sys.argv[1] if len(sys.argv) > 1 else 'mods/VCCC-Minimap/mediapc/UI.zip'
STOCK = sys.argv[2] if len(sys.argv) > 2 else 'work/stock/UI'
ANNA = 'Controls/HUDAnnaControl.xaml'
LAYOUT = ('Grid.Row', 'Grid.Column', 'Margin', 'Width', 'Height', 'HorizontalAlignment', 'VerticalAlignment',
          'Style', 'Visibility', 'ZPanel.ZIndex', 'Opacity')


class Node:
    def __init__(self, tag, attrs, line, parent):
        self.tag, self.a, self.line, self.parent, self.kids, self.text = tag, attrs, line, parent, [], ''


def parse(data):
    p = xml.parsers.expat.ParserCreate(namespace_separator='|')
    stack, order = [], []

    def start(name, attrs):
        a = {}
        for k, v in attrs.items():
            if k.startswith(XNS + '|'):
                a['x:' + k.split('|')[1]] = v
            else:
                a[k.split('|')[-1]] = v
        n = Node(name.split('|')[-1], a, p.CurrentLineNumber, stack[-1] if stack else None)
        if stack:
            stack[-1].kids.append(n)
        stack.append(n)
        order.append(n)

    p.StartElementHandler = start
    p.EndElementHandler = lambda name: stack.pop()

    def chars(t):
        if stack:
            stack[-1].text += t.strip()

    p.CharacterDataHandler = chars
    p.Parse(data, True)
    return order


def path(n):
    out = []
    while n is not None:
        nm = n.a.get('x:Name') or n.a.get('x:Key')
        out.append(n.tag + ('#' + nm if nm else ''))
        n = n.parent
    return '/'.join(reversed(out))


def walk(n):
    yield n
    for k in n.kids:
        yield from walk(k)


def seconds(kt):
    m = re.match(r'(?:(\d+):)?(\d+):([\d.]+)$', kt)
    return None if not m else int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def refs(src_lines, key):
    pat = re.compile(r'(Static|Dynamic)Resource ' + re.escape(key) + r'[\s}]')
    return [i + 1 for i, l in enumerate(src_lines) if pat.search(l)]


def main():
    z = zipfile.ZipFile(ZIP)
    print('== zip entries that differ from stock (%d entries in zip)' % len(z.namelist()))
    for name in z.namelist():
        sp = os.path.join(STOCK, name)
        ours = z.read(name)
        if not os.path.exists(sp):
            print('  NEW', name)
        elif open(sp, 'rb').read() != ours:
            print('  %-62s %7d -> %7d bytes' % (name, os.path.getsize(sp), len(ours)))

    od = z.read(ANNA)
    sd = open(os.path.join(STOCK, ANNA), 'rb').read()
    oo, so = parse(od), parse(sd)
    ol = od.decode('utf-8', 'replace').splitlines()
    sl = sd.decode('utf-8', 'replace').splitlines()
    ko = {n.a['x:Key']: n for n in oo if 'x:Key' in n.a}
    ks = {n.a['x:Key']: n for n in so if 'x:Key' in n.a}
    print('\n== %s: %d lines ours / %d stock; %d keys ours / %d stock' % (ANNA, len(ol), len(sl), len(ko), len(ks)))
    added = [k for k in ko if k not in ks]
    print('added %d, removed %d' % (len(added), len([k for k in ks if k not in ko])))
    for k in added:
        n = ko[k]
        r = refs(ol, k)
        print('  + L%-5d %-36s %-44s refs %d %s' % (n.line, n.tag, k, len(r), r[:6]))
    def canon(n):
        return [(e.tag, tuple(sorted(e.a.items())), e.text) for e in walk(n)]
    changed = [k for k in ko if k in ks and canon(ko[k]) != canon(ks[k])]
    print('changed (any element or attribute differs; comments ignored) %d:' % len(changed))
    for k in changed:
        print('  ~ stock L%-5d ours L%-5d %s' % (ks[k].line, ko[k].line, k))

    no = {n.a['x:Name']: n for n in oo if 'x:Name' in n.a}
    ns = {n.a['x:Name']: n for n in so if 'x:Name' in n.a}
    print('\n== named elements: %d ours / %d stock; only ours:' % (len(no), len(ns)))
    for k in no:
        if k not in ns:
            print('  + L%-5d %-20s %s' % (no[k].line, no[k].tag, k))
    print('stock parts that moved or changed layout:')
    for k in ns:
        if k in no:
            d = {x: (ns[k].a.get(x), no[k].a.get(x)) for x in LAYOUT if ns[k].a.get(x) != no[k].a.get(x)}
            if d or path(ns[k].parent) != path(no[k].parent):
                print('  %s  stock L%d -> ours L%d  %s' % (k, ns[k].line, no[k].line, d))
                if path(ns[k].parent) != path(no[k].parent):
                    print('      parent %s\n          -> %s' % (path(ns[k].parent), path(no[k].parent)))

    dead = [k for k in ko if not refs(ol, k)]
    sdead = {k for k in ks if not refs(sl, k)}
    print('\n== unreferenced keys: %d (%d already unreferenced in stock)' % (len(dead), len(sdead)))
    print('  ' + ', '.join(dead))

    for key in ('VCCC_Style_Recal', 'VCCC_Style_SigOffline'):
        if key not in ko:
            continue
        frames = [(seconds(e.a['KeyTime']), float(e.a['Value'])) for e in walk(ko[key])
                  if 'KeyTime' in e.a and 'Value' in e.a and seconds(e.a['KeyTime']) is not None]
        on, prev = [], 0.0
        for t, v in frames:
            if prev < 0.5 <= v and (not on or t - on[-1] > 1):
                on.append(t)
            prev = v
        print('\n== %s: period %.0f s, screens start at %s' % (key, max(t for t, _ in frames), [round(t) for t in on]))

    ref = 'mods/VCCC-DarkMode/mediapc/UI'
    print('\n== loose HUD files per theme folder (same / diff / - = missing, against VCCC-DarkMode)')
    files = sorted(os.path.relpath(p, ref).replace(os.sep, '/') for p in glob.glob(ref + '/**/*.xaml', recursive=True)
                   if re.search(r'/(HUD|Notification|A_Hud|A_Telemetry|A_PropPlacementHud)', p.replace(os.sep, '/')))
    themes = sorted(glob.glob('mods/VCCC-DarkMode*'))
    for f in files:
        row = []
        for t in themes:
            p = os.path.join(t, 'mediapc/UI', f)
            row.append('-' if not os.path.exists(p) else
                       'same' if open(p, 'rb').read() == open(os.path.join(ref, f), 'rb').read() else 'diff')
        stock = os.path.join(STOCK, f)
        sdiff = '?'
        if os.path.exists(stock):
            a = open(stock, encoding='utf-8', errors='replace').read().splitlines()
            b = open(os.path.join(ref, f), encoding='utf-8', errors='replace').read().splitlines()
            d = [l for l in difflib.unified_diff(a, b, lineterm='', n=0) if l[:1] in '+-' and l[:3] not in ('+++', '---')]
            sdiff = '+%d -%d' % (sum(1 for l in d if l[0] == '+'), sum(1 for l in d if l[0] == '-'))
        print('  %-44s vs stock %-9s %s' % (f, sdiff, ' '.join('%s=%s' % (os.path.basename(t)[13:] or 'base', r)
                                                                   for t, r in zip(themes, row))))


if __name__ == '__main__':
    main()
