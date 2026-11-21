"""Join census, thumbnail indexes, map cells and XAML references into data TSVs and markdown fragments.

python -I aggregate.py <work dir with census.tsv/cells.json/xaml_xref.json/map_xref.json> <sheets dir> <data out dir> <md out>
"""
import collections
import json
import os
import re
import sys


def short(f):
    return f.replace('MapIncludes/', '')


def content(st):
    if not st:
        return 'out of range'
    if st.get('alpha_max', 0) < 8:
        return 'empty'
    s = 'rgb %s cov %.2f' % (','.join(str(v) for v in st['mean_rgb']), st['cover']) if 'mean_rgb' in st else \
        'faint (alpha max %d)' % st['alpha_max']
    return s


MP_DIR = None


def main(wd, sheets, data_out, md_out):
    census = [l.split('\t') for l in open(os.path.join(wd, 'census.tsv'), encoding='utf-8').read().splitlines()]
    hdr, census = census[0], census[1:]
    X = json.load(open(os.path.join(wd, 'xaml_xref.json')))
    C = json.load(open(os.path.join(wd, 'cells.json')))
    M = json.load(open(os.path.join(wd, 'map_xref.json')))
    zs = json.load(open(os.path.join(sheets, 'zip_sheets.json')))
    # thumbnail page per (zip, entry)
    page = {}
    for z, info in zs.items():
        p = os.path.join(sheets, info['name'] + '_index.tsv')
        if not os.path.exists(p):
            continue
        for l in open(p, encoding='utf-8').read().splitlines()[1:]:
            c = l.split('\t')
            page[(z, c[1])] = (info['name'] + '_p%02d.png' % int(c[6]), int(c[0]), c[7], c[2], c[3])
    idx = X['index']
    # references per key
    stock_refs = collections.defaultdict(list)
    mod_refs = collections.defaultdict(collections.Counter)
    for r in X['refs']:
        if not r['key']:
            continue
        if r['src'] == 'stock':
            stock_refs[r['key']].append('%s:%d' % (r['file'], r['line']))
        else:
            mod_refs[r['key']][r['src'][4:]] += 1
    # map references (single-file icons + Texture values) per key
    map_refs = collections.defaultdict(list)
    def mkey(v):
        v = v.replace('\\', '/')
        v = re.sub(r'\.(png|tga|jpg)$', '', v, flags=re.I)
        return v.lower()
    for k, us in C['single'].items():
        for u in us:
            map_refs[mkey(k)].append('%s:%d' % (short(u['file']), u['line']))
    # every quoted .png/.tga in the map XML, line by line ({active_season}/[season] expanded; a tile-set base
    # 'Map_Brio_<season>/<n>.png' stands for the level-n tiles '<n>-x-y' of that zip)
    mp_dir = MP_DIR
    for d0, ds, fs in os.walk(mp_dir):
        for f in fs:
            if not f.lower().endswith('.xml'):
                continue
            rel = os.path.relpath(os.path.join(d0, f), mp_dir).replace(os.sep, '/')
            for ln, line in enumerate(open(os.path.join(d0, f), encoding='utf-8', errors='replace'), 1):
                for mm in re.finditer(r'"([^"]+\.(?:png|tga))"', line, re.I):
                    v = mm.group(1)
                    for season in ('Spring', 'Summer', 'Autumn', 'Winter'):
                        vv = v.replace('[season]', season).replace('{active_season}', season)
                        k = mkey(vv)
                        tm = re.match(r'(data_bound/map_brio_[a-z]+)/(\d)$', k)
                        tag = '%s:%d' % (short(rel), ln)
                        if tm:
                            for ik in idx:
                                if ik.startswith(tm.group(1) + '/' + tm.group(2) + '-'):
                                    map_refs[ik].append(tag)
                        else:
                            map_refs[k].append(tag)
                        if vv == v:
                            break
    for k in map_refs:
        map_refs[k] = sorted(set(map_refs[k]))
    over = X['overrides']
    os.makedirs(data_out, exist_ok=True)
    # ---- data/texture-index.tsv (every low-res texture, hires size joined) ----
    hi = {}
    for c in census:
        if c[0].startswith('hires/') and len(c) > 10:
            hi[(c[0][6:].lower(), c[1].lower())] = (c[4], c[5])
    FMT = {'magic:52494646': 'WebP', '9': 'BC7', '0': 'BC1', '13': 'RGBA8', '19': 'R8(19)', '20': 'R8(20)', '7': 'code7'}
    rows = []
    for c in census:
        if c[0].startswith('hires/') or len(c) < 11 or not c[0].endswith('.zip'):
            continue
        key = (c[0][:-4] + '/' + c[1].rsplit('.', 1)[0]).lower()
        h = hi.get((c[0].lower(), c[1].lower()), ('', ''))
        pg = page.get((c[0], c[1]), ('', '', '', '', ''))
        if not c[4] and pg[3]:
            c = c[:4] + [pg[3], pg[4]] + c[6:]
        ov = sorted({'%s%s' % (o['mod'], ' (hires)' if o['hires'] else '') for o in over.get(key, [])})
        rows.append([c[0], c[1], c[4], c[5], FMT.get(c[10], c[10] or c[11] if len(c) > 11 else c[10]), c[8],
                     '%sx%s' % h if h[0] else '', pg[0], str(pg[1]), str(len(stock_refs.get(key, []))),
                     str(len(map_refs.get(key, []))), str(sum(mod_refs.get(key, {}).values())), ' '.join(ov), pg[2]])
    with open(os.path.join(data_out, 'texture-index.tsv'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('zip\tentry\tw\th\tformat\tmips\thires_size\tsheet\tsheet_idx\tstock_xaml_refs\tmap_refs\tmod_xaml_refs\t'
                 'mod_overrides\tdecode_note\n')
        for r in rows:
            fh.write('\t'.join(r) + '\n')
    # ---- data/texture-xaml-refs.tsv (every stock reference + mod references to keys stock doesn't use) ----
    with open(os.path.join(data_out, 'texture-xaml-refs.tsv'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('source\tfile\tline\treference\tresolved_zip\tresolved_entry\tsize\tformat\n')
        seen_mod = set()
        for r in X['refs']:
            if r['src'] != 'stock':
                k = (r['src'], r['key'])
                if r['key'] in stock_refs or k in seen_mod:
                    continue
                seen_mod.add(k)
            hit = idx.get(r['key'] or '', [])
            lo = [h for h in hit if not h['hires']]
            h0 = lo[0] if lo else (hit[0] if hit else None)
            fh.write('\t'.join([r['src'], r['file'], str(r['line']), r['raw'],
                                h0['zip'] if h0 else '', h0['entry'] if h0 else '',
                                '%sx%s' % (h0['w'], h0['h']) if h0 else '', FMT.get(h0['fmt'], h0['fmt']) if h0 else '']) + '\n')
    # ---- data/atlas-cells.tsv ----
    with open(os.path.join(data_out, 'atlas-cells.tsv'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('sheet\tgrid\tcell_x\tcell_y\tpx_lowres\tposition\tfile\tline\tgroup\tsymbolizer\ttype\tsort_order\tvia\t'
                 'switch_pairing\tin_range\tcontent_lowres\n')
        for c in C['cells']:
            px = c['stats'].get('px')
            for u in c['uses']:
                fh.write('\t'.join([c['sheet'], c['slots'], str(c['x']), str(c['y']),
                                    '%d,%d %dx%d' % tuple(px) if px else '', u['pos'], short(u['file']), str(u['line']),
                                    u['group'], u['name'], u['type'], u['sort'], u['via'], str(u['switch']),
                                    str(u['in_range']), content(c['stats'])]) + '\n')
    # ---- markdown fragments ----
    md = []
    def cell_table(sheet):
        out = ['| Grid | Cell | Pixels (low-res) | Position name(s) | Drawn by (file:line, group) | Content (low-res decode) |',
               '|---|---|---|---|---|---|']
        for c in sorted([c for c in C['cells'] if c['sheet'] == sheet], key=lambda c: (c['xs'] * c['ys'], c['y'], c['x'])):
            if not any(u['in_range'] for u in c['uses']):
                continue
            px = c['stats'].get('px')
            us = sorted({'%s:%d %s' % (short(u['file']), u['line'], u['group']) for u in c['uses']})
            sw = all(u['switch'] for u in c['uses'])
            ustr = '; '.join(us[:5]) + ('; +%d more' % (len(us) - 5) if len(us) > 5 else '')
            out.append('| %s | (%d,%d) | %s | %s | %s%s | %s |' % (
                c['slots'], c['x'], c['y'], '%d-%d / %d-%d' % (px[0], px[0] + px[2] - 1, px[1], px[1] + px[3] - 1) if px else '',
                ', '.join('`%s`' % p for p in c['pos']), ustr, ' (switch pairing only)' if sw else '', content(c['stats'])))
        return out
    for sh in ('ForteMapIconSheet', 'EliminatorMapIconSheet', 'HideSeekMapIconSheet', 'MiniMapVehicleSheet',
               'private_adventure_radius'):
        md.append('\n#### CELLS %s\n' % sh)
        md += cell_table(sh)
    # out-of-range combos
    oor = [(c['sheet'], c['slots'], c['x'], c['y'], c['pos']) for c in C['cells'] if not any(u['in_range'] for u in c['uses'])]
    md.append('\n#### OUT OF RANGE (%d)\n' % len(oor))
    for o in oor:
        md.append('- %s %s (%d,%d) %s' % o)
    # positions defined but never drawn from a sheet / single file
    used_pos = {u['pos'] for c in C['cells'] for u in c['uses']} | {u['key'] for us in C['single'].values() for u in us}
    defined = [k for k, d in M['resources'].items() if k.startswith('pos_')]
    unused = sorted(k for k in defined if k not in used_pos)
    md.append('\n#### UNUSED POS (%d of %d)\n' % (len(unused), len(defined)))
    md.append(', '.join('`%s`' % k for k in unused))
    # single-file map icons
    md.append('\n#### SINGLE FILE ICONS\n')
    shipped = 0
    miss = []
    for k in sorted(C['single']):
        kk = mkey(k)
        if kk in idx:
            shipped += 1
        else:
            miss.append(k)
    md.append('single %d shipped %d missing %d: %s' % (len(C['single']), shipped, len(miss), '; '.join(miss)))
    # referenced textures table, focus folders
    def tex_rows(pred, title):
        out = ['\n#### REFS %s\n' % title,
               '| Texture (zip!entry) | Size low / hires | Format | Stock references (file:line) | Our mods (refs) | Sheet |',
               '|---|---|---|---|---|---|']
        for r in rows:
            key = (r[0][:-4] + '/' + r[1].rsplit('.', 1)[0]).lower()
            if not pred(r, key):
                continue
            sr = stock_refs.get(key, []) + map_refs.get(key, [])
            mr = mod_refs.get(key, {})
            mrs = ('XAML in %d mods' % len(mr)) if mr else ''
            if r[12]:
                mrs += (' ' if mrs else '') + '[override: %s]' % r[12]
            out.append('| `%s!%s` | %sx%s / %s | %s | %s | %s | %s #%s |' % (
                r[0], r[1], r[2], r[3], r[6] or '-', r[4],
                ', '.join(sr[:6]) + (' +%d' % (len(sr) - 6) if len(sr) > 6 else '') if sr else '**none**', mrs or '-',
                r[7], r[8]))
        return out
    md += tex_rows(lambda r, k: r[0] == 'Anthem.zip' and r[1].startswith('HUD/'), 'Anthem.zip HUD/')
    md += tex_rows(lambda r, k: r[0] == 'Anthem.zip' and r[1].startswith('Icons/Spatial/'), 'Anthem.zip Icons/Spatial/')
    md += tex_rows(lambda r, k: r[0] in ('data_bound/HUD.zip', 'data_bound/Telemetry.zip'), 'HUD and Telemetry zips')
    md += tex_rows(lambda r, k: r[0] == 'data_bound/Eliminator.zip' and r[1].startswith('HUD_Label/'), 'Eliminator HUD_Label')
    md += tex_rows(lambda r, k: r[0].startswith('data_bound/Speedo_'), 'Speedo zips')
    md += tex_rows(lambda r, k: r[0] == 'data_bound/Horizon_Map.zip' and (stock_refs.get(k) or map_refs.get(k) or mod_refs.get(k) or r[12])
                   and 'MapIcons/' not in r[1][:6], 'Horizon_Map referenced')
    # per-zip summary
    zsum = collections.OrderedDict()
    for r in rows:
        key = (r[0][:-4] + '/' + r[1].rsplit('.', 1)[0]).lower()
        s = zsum.setdefault(r[0], [0, 0, 0, 0, collections.Counter(), 0])
        s[0] += 1
        s[1] += bool(stock_refs.get(key))
        s[2] += bool(map_refs.get(key))
        s[3] += bool(r[12])
        s[4][r[4]] += 1
        s[5] += 1 if r[13] else 0
    md.append('\n#### ZIPS\n')
    md.append('| Zip (low-res) | Entries | Formats | Referenced by stock XAML | by map XML | overridden by our mods (loose file) | Sheets | Undecoded |')
    md.append('|---|---|---|---|---|---|---|---|')
    for z, s in zsum.items():
        info = zs.get(z, {})
        pages = info.get('pages', [])
        sheet = ('`%s_p01..p%02d`' % (info['name'], len(pages))) if len(pages) > 1 else ('`%s`' % pages[0] if pages else '')
        md.append('| `%s` | %d | %s | %d | %d | %d | %s | %d |' % (z, s[0], ', '.join('%s %d' % kv for kv in s[4].most_common()),
                                                              s[1], s[2], s[3], sheet, s[5]))
    # unresolved stock refs
    miss_stock = collections.Counter(r['raw'] for r in X['refs'] if r['src'] == 'stock' and not r['hit'])
    md.append('\n#### STOCK MISSES %d refs, %d distinct\n' % (sum(miss_stock.values()), len(miss_stock)))
    stats = collections.Counter()
    for r in X['refs']:
        stats[(r['src'] == 'stock', 'hit' if r['hit'] else ('nokey' if not r['key'] else 'miss'))] += 1
    md.append(str(stats))
    md.append('stock distinct keys hit: %d' % len({r['key'] for r in X['refs'] if r['src'] == 'stock' and r['hit']}))
    open(md_out, 'w', encoding='utf-8').write('\n'.join(md))
    print('rows', len(rows))


if __name__ == '__main__':
    MP_DIR = sys.argv[5]
    main(*sys.argv[1:5])
