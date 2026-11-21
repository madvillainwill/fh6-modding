"""Texture references in XAML: stock UI.zip copy and the project's mods.

python -I xref_xaml.py <stock UI dir> <mods dir> <census.tsv> <out.json>

A reference is any quoted value (or converter entry) containing an image extension. The part after the last
'Textures/' (any case, either slash) is the key; entries of media/UI/Textures/<zip>.zip are keyed as
'<zip path without .zip>/<entry without extension>', so 'Anthem/Icons/x.png' meets 'Anthem.zip' entry
'Icons/x.swatchbin'. Matching ignores case.
"""
import collections
import io
import json
import os
import re
import sys
import zipfile

REF = re.compile(r'''[^"'<>{}=,\s]*\.(?:png|tga|jpg|jpeg|dds|bmp)\b''', re.I)


def norm_key(raw):
    s = raw.replace('\\', '/')
    m = list(re.finditer(r'textures/', s, re.I))
    if not m:
        return None
    rest = s[m[-1].end():]
    rest = re.sub(r'\.(png|tga|jpg|jpeg|dds|bmp)$', '', rest, flags=re.I)
    return rest.lower()


def scan_text(text, label, file, out):
    for ln, line in enumerate(text.splitlines(), 1):
        for mm in REF.finditer(line):
            raw = mm.group(0)
            out.append(dict(src=label, file=file, line=ln, raw=raw, key=norm_key(raw)))


def main(stock, mods, census, out_json):
    refs = []
    for d, ds, fs in os.walk(stock):
        for f in sorted(fs):
            if f.lower().endswith(('.xaml', '.xml')):
                p = os.path.join(d, f)
                rel = os.path.relpath(p, stock).replace(os.sep, '/')
                if rel.startswith('MapProfiles/'):
                    continue                      # map profiles are covered by xref_map.py
                scan_text(open(p, encoding='utf-8', errors='replace').read(), 'stock', rel, refs)
    for mod in sorted(os.listdir(mods)):
        mp = os.path.join(mods, mod)
        if not os.path.isdir(mp):
            continue
        for d, ds, fs in os.walk(mp):
            for f in sorted(fs):
                p = os.path.join(d, f)
                rel = os.path.relpath(p, mp).replace(os.sep, '/')
                if f.lower().endswith('.xaml'):
                    scan_text(open(p, encoding='utf-8', errors='replace').read(), 'mod:' + mod, rel, refs)
                elif f.lower() == 'ui.zip':
                    z = zipfile.ZipFile(p)
                    for n in z.namelist():
                        if n.lower().endswith('.xaml') and not n.startswith('MapProfiles/'):
                            scan_text(z.read(n).decode('utf-8', 'replace'), 'mod:' + mod, rel + '!' + n, refs)
    # index of shipped textures
    idx = collections.defaultdict(list)
    for line in open(census, encoding='utf-8').read().splitlines()[1:]:
        c = line.split('\t')
        if len(c) < 11 or not c[0].endswith('.zip'):
            continue
        z, e = c[0], c[1]
        hires = z.startswith('hires/')
        zk = z[len('hires/'):] if hires else z
        key = (zk[:-4] + '/' + e.rsplit('.', 1)[0]).lower()
        idx[key].append(dict(zip=z, entry=e, w=c[4], h=c[5], mips=c[8], fmt=c[10], hires=hires))
    # mod loose texture overrides
    over = collections.defaultdict(list)
    for mod in sorted(os.listdir(mods)):
        for layer in ('mediapc', 'media'):
            tp = os.path.join(mods, mod, layer, 'UI', 'Textures')
            if not os.path.isdir(tp):
                continue
            for d, ds, fs in os.walk(tp):
                for f in fs:
                    rel = os.path.relpath(os.path.join(d, f), tp).replace(os.sep, '/')
                    k = rel.rsplit('.', 1)[0].lower()
                    hires = k.startswith('hires/')
                    over[k[6:] if hires else k].append(dict(mod=mod, layer=layer, hires=hires, file=rel))
    for r in refs:
        r['hit'] = bool(r['key'] and r['key'] in idx)
    json.dump(dict(refs=refs, index={k: v for k, v in idx.items()}, overrides=over), open(out_json, 'w'))
    st = collections.Counter((r['src'] == 'stock', r['hit'], r['key'] is not None) for r in refs)
    print('refs', len(refs), st, 'index keys', len(idx), 'override keys', len(over))


if __name__ == '__main__':
    main(*sys.argv[1:5])
