"""Fill the generated tables of texture-index.md from the work files of this folder.

python -I texdoc.py <work dir> <sheets dir> <MapProfiles dir> <template.md> <out.md>

Work dir holds census.tsv, cells.json, map_xref.json, xaml_xref.json and data_out/texture-index.tsv (made by
census.py, xref_map.py, cells.py, xref_xaml.py, aggregate.py). A template line that is exactly {{NAME}} is replaced
by the block NAME below. Visual descriptions (DESC_*) were written by looking at the decoded sheets; every other
cell of every table comes from the files.
"""
import collections
import json
import os
import re
import sys
import zipfile

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)

# ---- descriptions written from the decoded sheets (hires) ---------------------------------------------------
DESC_FORTE = {
    ('atlas_4x4', 0, 0): 'speed camera sign: white disc, red ring, camera glyph',
    ('atlas_4x4', 1, 0): 'danger sign: white triangle, red edge, "!"',
    ('atlas_4x4', 2, 0): 'drift zone: white diamond, red edge, drifting car',
    ('atlas_4x4', 3, 0): 'speed zone: red octagon, camera glyph',
    ('atlas_4x4', 4, 0): 'drone: white quad-rotor glyph, black outline',
    ('atlas_4x4', 5, 0): 'white arrow with black outline and grey right half (your car)',
    ('atlas_4x4', 0, 1): 'trailblazer start: red-framed white square, map pin',
    ('atlas_4x4', 1, 1): 'trailblazer end: red-framed white square, chequered flag',
    ('atlas_4x4', 2, 1): '',
    ('atlas_4x4', 3, 1): 'white ring with four ticks, black edge',
    ('atlas_4x4', 5, 1): '',
    ('atlas_4x4', 6, 1): 'small gold disc with a black tick (top of the cell only)',
    ('atlas_4x4', 0, 2): 'soft black blurred blob (shadow)',
    ('atlas_4x4', 1, 2): 'yellow rounded tab with darker rim',
    ('atlas_4x4', 2, 2): 'metallic gold disc',
    ('atlas_4x4', 3, 2): 'faint grey ring',
    ('atlas_4x4', 4, 2): 'touge: teal disc, two drifting cars',
    ('atlas_4x4', 5, 2): 'soft white glow',
    ('atlas_4x4', 0, 3): 'green disc, tree and road (cross country sprint)',
    ('atlas_4x4', 1, 3): 'green disc, tree and loop (cross country circuit)',
    ('atlas_4x4', 2, 3): 'blue disc, chequered flag and road (road sprint)',
    ('atlas_4x4', 3, 3): 'blue disc, chequered flag and loop (road circuit)',
    ('atlas_4x4', 4, 3): 'orange disc, kite and road (dirt sprint)',
    ('atlas_4x4', 5, 3): 'orange disc, kite and loop (dirt circuit)',
    ('atlas_4x4', 6, 3): 'magenta disc, two cars side by side (drag)',
    ('atlas_4x4', 7, 3): 'purple disc, two cars (street race)',
    ('atlas_4x2', 6, 0): 'gold laurel wreath around a trophy disc',
    ('atlas_4x2', 6, 1): 'three gold stars',
    ('atlas_4x2', 6, 2): 'gold disc with black tick',
    ('atlas_2x2', 4, 0): 'top-left quarter of the drift-zone sign (artefact of the switch pairing)',
    ('atlas_2x2', 15, 0): 'white disc with black ring and a dark stylised glyph',
    ('atlas_2x2', 5, 1): 'lower-right quarter of the drift-zone sign (artefact of the switch pairing)',
    ('atlas_2x2', 14, 1): 'red stopwatch face with yellow rim',
    ('atlas_2x2', 15, 1): 'small yellow clock hand',
    ('atlas_2x2', 8, 2): '',
    ('atlas_2x2', 9, 2): '',
    ('atlas_2x2', 15, 2): 'cyan disc, white ring, person glyph',
    ('atlas_2x2', 8, 3): 'purple "H" tag',
    ('atlas_2x2', 9, 3): 'grey "H" tag',
    ('atlas_2x2', 14, 3): 'lime disc in a white ring',
    ('atlas_2x2', 15, 3): 'lime disc, white ring, person glyph',
    ('atlas_2x2', 12, 4): 'dark disc with lime ring and lime star',
    ('atlas_2x2', 14, 4): 'white target (ring and dot)',
    ('atlas_2x2', 15, 4): 'white ring, grey centre',
    ('atlas_2x2', 14, 5): 'white horizontal bar',
    ('atlas_2x2', 15, 5): '',
    ('atlas_1x1', 28, 0): 'dark (grey) star',
    ('atlas_1x1', 29, 0): 'gold star',
    ('atlas_1x1', 28, 1): 'white up-pointing triangle',
    ('atlas_1x1', 29, 1): 'white down-pointing triangle',
}
DESC_ELIM = {
    ('atlas_4x4', 4, 0): 'white arrow, cyan right half, dark teal glow',
    ('atlas_4x4', 5, 0): 'white arrow, lilac right half, dark purple outline',
    ('atlas_4x4', 3, 1): 'white ring with four ticks, dark purple edge',
    ('atlas_4x4', 5, 1): 'cyan target / crosshair badge',
    ('atlas_4x4', 6, 1): 'navy disc, cyan ring, chequered flag',
    ('atlas_4x4', 3, 2): 'faint grey ring',
    ('atlas_4x4', 5, 2): 'soft white glow',
    ('atlas_4x2', 6, 0): 'upper half of a white teardrop pin',
    ('atlas_4x2', 6, 1): 'lower half of the white teardrop pin',
    ('atlas_4x2', 6, 2): 'top of the navy flag disc',
    ('atlas_2x2', 14, 4): 'white target (ring and dot)',
    ('atlas_2x2', 15, 3): 'dark disc with a lime ring and a lime arrow (partly hidden by labels on the sheet)',
    ('atlas_2x2', 15, 4): 'pink disc in a white ring',
    ('atlas_2x2', 14, 5): 'white horizontal bar',
    ('atlas_2x2', 15, 5): 'magenta "no entry" disc',
    ('atlas_1x1', 28, 1): 'white up-pointing triangle',
    ('atlas_1x1', 29, 1): 'white down-pointing triangle',
}
DESC_HS = {
    ('atlas_4x4', 5, 0): 'white arrow, grey right half, black outline',
    ('atlas_4x4', 3, 1): 'white ring with four ticks, black edge',
    ('atlas_4x4', 6, 1): 'orange disc, black centre, chequered flag',
    ('atlas_4x4', 5, 2): 'soft white glow',
    ('atlas_2x2', 15, 2): 'orange disc with white car, white ring',
    ('atlas_2x2', 15, 3): 'magenta disc in a white ring',
    ('atlas_2x2', 12, 4): 'dark disc with lime ring and lime star',
    ('atlas_2x2', 15, 4): 'magenta disc, white and black rings',
    ('atlas_1x1', 28, 1): 'white up-pointing triangle',
}
DESC_MINI = {
    (0, 0): 'white disc in a black ring with a small arrow cap on top',
    (1, 0): 'small white dot',
    (2, 0): 'large white flag on a pole (diagonal)',
    (3, 0): 'smaller white flag on a pole',
    (0, 1): 'white disc',
    (1, 1): 'white double ring',
    (2, 1): 'white flag, upright',
    (3, 1): 'small white flag, upright',
    (0, 2): 'white shield with cross, soft shadow',
    (1, 2): 'white skull, soft shadow',
    (2, 2): 'white plus in a ring, soft shadow',
    (3, 2): 'white crown, soft shadow',
    (0, 3): 'small shield with cross',
    (1, 3): 'small skull',
    (2, 3): 'small plus in a ring',
    (3, 3): 'small crown',
    (0, 4): 'white shattered-crown glyph, soft shadow',
    (1, 4): 'small shattered-crown glyph',
}
DESC_ANNA = {
    'AutoDrive_Icon': 'steering wheel, dark on white square',
    'Cool_Down_Icon': 'dark disc with a faint ring',
    'D-PAD_Up_Disabled': 'grey D-pad cross, up arm highlighted, crossed out',
    'D_PAD_Down_Disabled': 'grey D-pad cross, down arm highlighted, crossed out',
    'List_Item_Any': 'white outlined rectangle (row frame)',
    'Mini-Map_Border_Full': 'thin white circle (map frame)',
    'Minimap_OpacityMask': 'white disc with feathered edge, flat bottom (map mask)',
    'Minimap_OpacityMask_AutoDrive_NoDestination': 'feathered disc, flat bottom',
    'Minimap_OpacityMask_AutoDrive_WithDestination': 'feathered disc, flat bottom, higher cut',
    'Minimap_OpacityMask_MapOnly': 'full feathered disc',
    'Minimap_OpacityMask_MapOnly_WithDestination': 'feathered disc, slightly flattened bottom',
    'Minimap_OpacityMask_WithDestination': 'feathered disc, flat top and bottom',
    'NorthIndicator': 'white "N"',
    'QuickChat_Event_Icon': 'white chequered flag on a pole',
    'QuickChat_Kudos_Icon': 'pink disc with white thumbs-up, white ring',
    'QuickChat_NewMessage_Icon': 'two speech bubbles (filled and outlined)',
    'Way_Point_Icon': 'map pin with ring, dark on white square',
}
for n in ('1of1', '1of2', '1of3', '1of4', '2of2', '2of3', '2of4', '3of3', '3of4', '4of4'):
    DESC_ANNA['List_Item_' + n] = 'white outlined row segment, slanted edge (segment %s of a list)' % n.replace('of', ' of ')
    DESC_ANNA['List_Item_Mask_' + n] = 'solid white fill of the same segment (mask)'
DESC_ANNA['List_Item_Mask_Any'] = 'solid white rectangle (mask)'
for k in range(1, 5):
    DESC_ANNA['List_Item_Title_%d_Item%s' % (k, 's' if k > 1 else '')] = \
        'solid white title segment with curved left edge (%d-item list)' % k
DESC_DRIVER = {
    'Arrow': 'white down-pointing triangle', 'Away': 'clock face', 'BurdenedKing_DriverLabel': 'shattered crown',
    'ChatPill': 'white speech bubble pill', 'ConvoyIcon': 'two cars', 'Convoy_Leader': 'star', 'Drone': 'drone',
    'EventSetup': 'gear wheel', 'Flag_DriverLabel': 'flag on a pole', 'Friend': 'person glyph',
    'Infected_DriverLabel': 'plus in a ring', 'King_DriverLabel': 'crown', 'Map': 'map pin',
    'Building_DriverLabel': 'hammer and screwdriver',
    'CreatingChallenge_DriverLabel': 'plus in a ring under pink text "creating challenge placeholder"',
    'RouteCreator_DriverLabel': 'route between two pins', 'TestDrive_DriverLabel': 'car front',
    'Pause': 'pause bars', 'Photo': 'camera', 'StatusPill': 'grey rounded pill', 'Survivor_DriverLabel': 'shield with cross',
    'Upgrading': 'wrench', 'Zombie_DriverLabel': 'skull', 'FlagZone_Icon': 'white double ring (target)',
    'Flag_Icon': 'flag on a pole',
}


def short(f):
    return f.replace('MapIncludes/', '')


def stat_text(st):
    if not st or 'px' not in st:
        return 'out of range'
    if st.get('alpha_max', 0) < 8:
        return '**empty**'
    if 'mean_rgb' not in st:
        return 'faint (alpha max %d)' % st['alpha_max']
    return 'mean %s, cover %.2f' % (','.join(str(v) for v in st['mean_rgb']), st['cover'])


def uses_text(uses, n=4):
    us = sorted({'%s L%d `%s`' % (short(u['file']), u['line'], u['group'] or '-') for u in uses})
    t = '; '.join(us[:n])
    if len(us) > n:
        t += '; +%d more' % (len(us) - n)
    return t


def main(wd, sheets, mp_dir, template, out):
    census = [l.split('\t') for l in open(os.path.join(wd, 'census.tsv'), encoding='utf-8').read().splitlines()[1:]]
    C = json.load(open(os.path.join(wd, 'cells.json')))
    M = json.load(open(os.path.join(wd, 'map_xref.json')))
    X = json.load(open(os.path.join(wd, 'xaml_xref.json')))
    TI = [l.split('\t') for l in open(os.path.join(wd, 'data_out', 'texture-index.tsv'), encoding='utf-8').read().splitlines()]
    TI_h, TI = TI[0], TI[1:]
    ZS = json.load(open(os.path.join(sheets, 'zip_sheets.json')))
    B = {}

    # stock refs per texture key
    srefs = collections.defaultdict(list)
    for r in X['refs']:
        if r['src'] == 'stock' and r['key']:
            srefs[r['key']].append('%s L%d' % (r['file'], r['line']))

    def key(z, e):
        return (z[:-4] + '/' + e.rsplit('.', 1)[0]).lower()

    def refs_text(z, e, n=3):
        rs = srefs.get(key(z, e), [])
        if not rs:
            return '**none**'
        t = ', '.join(rs[:n])
        return t + (' +%d' % (len(rs) - n) if len(rs) > n else '')

    # ---- sheet inventory ----
    files = sorted(f for f in os.listdir(sheets) if f.endswith('.png'))
    groups = collections.OrderedDict([('atlas', []), ('zip', []), ('focus', []), ('mod', []), ('other', [])])
    for f in files:
        if f.startswith('zip_'):
            groups['zip'].append(f)
        elif f.startswith('mod_'):
            groups['mod'].append(f)
        elif re.search(r'MapIconSheet|MiniMapVehicleSheet|private_adventure', f):
            groups['atlas'].append(f)
        elif f.startswith(('HUD_ANNA', 'Driverlabel', 'Map_tiles')):
            groups['focus'].append(f)
        else:
            groups['other'].append(f)
    B['SHEET_COUNTS'] = '\n'.join('- %s: %d PNG files' % (k, len(v)) for k, v in groups.items() if v) + \
        '\n- total: %d PNG files, %d index TSVs' % (len(files), len([f for f in os.listdir(sheets) if f.endswith('_index.tsv')]))
    atl = json.load(open(os.path.join(sheets, 'atlas_sheets.json')))
    rows = ['| File | Sheet | Grid (slots x by y) | Image px | Decoded from |', '|---|---|---|---|---|']
    for fn, sh, sk, xs, ys, w, h, src in atl:
        rows.append('| `%s` | %s | `%s` (%d x %d) | %dx%d | %s |' % (fn, sh, sk, xs, ys, w, h, 'hires' if src == 'hi' else 'low-res'))
    B['ATLAS_SHEET_FILES'] = '\n'.join(rows)
    rows = ['| Zip (`media/UI/Textures/...`) | Entries | Pages | Formats | Stock XAML refs | Map XML refs | Entries our mods override (loose) |',
            '|---|---|---|---|---|---|---|']
    zsum = collections.OrderedDict()
    for r in TI:
        s = zsum.setdefault(r[0], [0, 0, 0, 0, collections.Counter()])
        s[0] += 1; s[1] += int(r[9]) > 0; s[2] += int(r[10]) > 0; s[3] += bool(r[12]); s[4][r[4]] += 1
    for z, s in zsum.items():
        info = ZS.get(z, {})
        pg = info.get('pages', [])
        pages = ('`%s_p01` .. `p%02d`' % (info['name'], len(pg))) if len(pg) > 1 else ('`%s`' % pg[0][:-4] if pg else '')
        rows.append('| `%s` | %d | %s | %s | %d | %d | %d |' % (z, s[0], pages, ', '.join('%s %d' % kv for kv in s[4].most_common()),
                                                         s[1], s[2], s[3]))
    B['ZIP_TABLE'] = '\n'.join(rows)

    # ---- census ----
    lo = [r for r in census if not r[0].startswith('hires/')]
    hi = [r for r in census if r[0].startswith('hires/')]
    NAMES = {'9': 'BC7 (16 B per 4x4 block)', '0': 'BC1 (8 B per 4x4 block)', '13': 'RGBA8 (4 B/px, R,G,B,A)',
             '19': 'code 19, 1 B/px', '20': 'code 20, 1 B/px', '7': 'code 7, 16 B per 4x4 block', 'magic:52494646': 'WebP (not a swatchbin)'}
    cl = collections.Counter(r[10] for r in lo); chh = collections.Counter(r[10] for r in hi)
    rows = ['| Format (u32 @0x74) | Low-res entries | Hires entries | Decoded here |', '|---|---|---|---|']
    DEC = {'9': 'yes, all eight BC7 modes', '0': 'yes', '13': 'yes', '19': 'shown as grey (one channel)', '20': 'shown as grey (one channel)',
           '7': '**no** (left magenta on the sheet)', 'magic:52494646': 'yes, through ffmpeg'}
    for k in sorted(set(cl) | set(chh), key=lambda k: -(cl[k] + chh[k])):
        rows.append('| %s | %d | %d | %s |' % (NAMES.get(k, k), cl[k], chh[k], DEC.get(k, '?')))
    rows.append('| total | %d | %d | |' % (len(lo), len(hi)))
    B['CENSUS'] = '\n'.join(rows)

    # ---- atlas textures ----
    rows = ['| Sheet | Low-res | Hires | Format | Colour-blind variants decoded |', '|---|---|---|---|---|']
    for base in ('ForteMapIconSheet', 'EliminatorMapIconSheet', 'HideSeekMapIconSheet', 'MiniMapVehicleSheet', 'private_adventure_radius'):
        l = C['sheets'].get(base + '|lo'); h = C['sheets'].get(base + '|hi')
        var = [v for v in ('_Deuteranopia', '_Protanopia', '_Tritanopia') if base + v + '|lo' in C['sheets']]
        rows.append('| `%s` | %dx%d | %dx%d | %s | %s |' % (base, l['w'], l['h'], h['w'], h['h'], 'BC7' if l['fmt'] == 9 else l['fmt'],
                                                       ', '.join(v[1:] for v in var) or '-'))
    B['ATLAS_TEX'] = '\n'.join(rows)

    def cells_of(sheet):
        cs = [c for c in C['cells'] if c['sheet'] == sheet and any(u['in_range'] for u in c['uses'])]
        order = {'atlas_4x4': 0, 'atlas_4x2': 1, 'atlas_2x2': 2, 'atlas_1x1': 3}
        return sorted(cs, key=lambda c: (order.get(c['slots'], 9), c['y'], c['x']))

    def px_text(c):
        p = c['stats'].get('px')
        return '%d-%d / %d-%d' % (p[0], p[0] + p[2] - 1, p[1], p[1] + p[3] - 1) if p else ''

    rows = ['| Grid | Cell | Pixels x / y (low-res) | Position name(s) | Drawn by (file, symbolizer line, group) | Decoded content | Looks like |',
            '|---|---|---|---|---|---|---|']
    for c in cells_of('ForteMapIconSheet'):
        sw = all(u['switch'] for u in c['uses'])
        rows.append('| `%s` | (%d,%d) | %s | %s | %s%s | %s | %s |' % (
            c['slots'], c['x'], c['y'], px_text(c), ', '.join('`%s`' % p for p in c['pos']), uses_text(c['uses']),
            ' (switch pairing only)' if sw else '', stat_text(c['stats']), DESC_FORTE.get((c['slots'], c['x'], c['y']), '')))
    B['FORTE_CELLS'] = '\n'.join(rows)

    # Eliminator / Hide & Seek next to Forte
    allk = collections.OrderedDict()
    for sh in ('EliminatorMapIconSheet', 'HideSeekMapIconSheet'):
        for c in cells_of(sh):
            allk.setdefault((c['slots'], c['x'], c['y']), {})[sh] = c
    order = {'atlas_4x4': 0, 'atlas_4x2': 1, 'atlas_2x2': 2, 'atlas_1x1': 3}
    fc = {(c['slots'], c['x'], c['y']): c for c in cells_of('ForteMapIconSheet')}
    rows = ['| Grid | Cell | Position name(s) | Eliminator sheet | Hide & Seek sheet |', '|---|---|---|---|---|']
    for k in sorted(allk, key=lambda k: (order.get(k[0], 9), k[2], k[1])):
        d = allk[k]
        pos = sorted(set().union(*[set(c['pos']) for c in d.values()]))

        def col(sh, desc):
            c = d.get(sh)
            if not c:
                return 'not drawn (no in-range use in this family)'
            s = stat_text(c['stats'])
            return s + (' - ' + desc[k] if desc.get(k) else '')
        rows.append('| `%s` | (%d,%d) | %s | %s | %s |' % (k[0], k[1], k[2], ', '.join('`%s`' % p for p in pos),
                                                     col('EliminatorMapIconSheet', DESC_ELIM), col('HideSeekMapIconSheet', DESC_HS)))
    B['ELIM_HS_CELLS'] = '\n'.join(rows)

    rows = ['| Cell | Pixels x / y (low-res) | Position name(s) | Drawn by | Decoded content | Looks like |', '|---|---|---|---|---|---|']
    for c in cells_of('MiniMapVehicleSheet'):
        rows.append('| (%d,%d) | %s | %s | %s | %s | %s |' % (c['x'], c['y'], px_text(c), ', '.join('`%s`' % p for p in c['pos']),
                                                     uses_text(c['uses'], 3), stat_text(c['stats']), DESC_MINI.get((c['x'], c['y']), '')))
    B['MINI_CELLS'] = '\n'.join(rows)

    # out of range, unused, single files
    oor = [c for c in C['cells'] if not any(u['in_range'] for u in c['uses'])]
    B['OOR'] = '\n'.join('- `%s` `%s` (%d,%d): %s' % (c['sheet'], c['slots'], c['x'], c['y'], ', '.join('`%s`' % p for p in c['pos']))
                         for c in sorted(oor, key=lambda c: (c['sheet'], c['y'], c['x'])))
    used = {u['pos'] for c in C['cells'] for u in c['uses']} | {u['key'] for us in C['single'].values() for u in us}
    defined = sorted(k for k in M['resources'] if k.startswith('pos_'))
    unused = [k for k in defined if k not in used]
    B['UNUSED_COUNT'] = '%d of the %d `pos_*` keys' % (len(unused), len(defined))
    B['UNUSED'] = ', '.join('`%s`' % k for k in unused)
    idx_keys = set(X['index'])

    def mkey(v):
        return re.sub(r'\.(png|tga|jpg)$', '', v.replace('\\', '/'), flags=re.I).lower()
    folders = collections.OrderedDict()
    missing = []
    for fp in sorted(C['single'], key=str.lower):
        parts = re.split(r'[\\/]', fp)
        fo = '/'.join(parts[1:-1])
        s = folders.setdefault(fo, [0, 0, set()])
        s[0] += 1
        if mkey(fp) in idx_keys:
            s[1] += 1
        else:
            missing.append(fp.replace('\\', '/'))
        for u in C['single'][fp]:
            s[2].add(short(u['file']))
    rows = ['| Folder (under `Data_Bound/`) | Icons named | Shipped in `data_bound/Horizon_Map.zip` | Drawn from |', '|---|---|---|---|']
    for fo, s in sorted(folders.items()):
        rows.append('| `%s` | %d | %d | %s |' % (fo, s[0], s[1], ', '.join(sorted(s[2]))))
    B['SINGLE_TABLE'] = '\n'.join(rows)
    B['SINGLE_COUNTS'] = '%d distinct `filepath=` icons drawn by stock symbolizers, %d shipped, %d not shipped' % (
        len(C['single']), len(C['single']) - len(missing), len(missing))
    B['SINGLE_MISSING'] = '\n'.join('- `%s`' % m for m in missing)

    # ---- texture tables ----
    tir = {(r[0], r[1]): r for r in TI}

    def tex_table(pred, desc=None, base_of=lambda e: e.rsplit('/', 1)[-1].rsplit('.', 1)[0]):
        rows = ['| # | Entry | Low / hires px | Format | Stock XAML references | Our mods | Looks like |' if desc else
                '| # | Entry | Low / hires px | Format | Stock XAML references | Our mods |',
                '|---|---|---|---|---|---|---|' if desc else '|---|---|---|---|---|---|']
        for r in TI:
            if not pred(r):
                continue
            mods = []
            if int(r[11]):
                mods.append('%d XAML refs' % int(r[11]))
            if r[12]:
                names = sorted(set(re.findall(r'(VCCC-[\w-]+)', r[12])))
                mods.append('loose override: %d mods (%s)' % (len(names), ', '.join(n[5:] for n in names)))
            line = '| %s | `%s` | %sx%s / %s | %s | %s | %s |' % (r[8], r[1], r[2], r[3], r[6] or '-', r[4], refs_text(r[0], r[1]),
                                                             '; '.join(mods) or '-')
            if desc:
                line += ' %s |' % desc.get(base_of(r[1]), '')
            rows.append(line)
        return '\n'.join(rows)
    B['ANNA_TABLE'] = tex_table(lambda r: r[0] == 'Anthem.zip' and r[1].startswith('HUD/ANNA/'), DESC_ANNA)
    B['DRIVER_TABLE'] = tex_table(lambda r: r[0] == 'Anthem.zip' and r[1].startswith('Icons/Spatial/'), DESC_DRIVER)
    B['HUD_TABLE'] = tex_table(lambda r: r[0] == 'Anthem.zip' and r[1].startswith('HUD/') and not r[1].startswith('HUD/ANNA/'))
    B['HUDZIP_TABLE'] = tex_table(lambda r: r[0] in ('data_bound/HUD.zip', 'data_bound/Telemetry.zip'))
    B['ELIM_LABEL_TABLE'] = tex_table(lambda r: r[0] == 'data_bound/Eliminator.zip' and r[1].startswith('HUD_Label/'))

    # Anthem.zip folder summary
    rows = ['| Folder | Entries | Formats | With a literal stock XAML reference | Thumbnail pages (`zip_Anthem_pNN`) |', '|---|---|---|---|---|']
    fs = collections.OrderedDict()
    for r in TI:
        if r[0] != 'Anthem.zip':
            continue
        p = r[1].split('/')
        k = '/'.join(p[:2]) + '/' if len(p) > 2 else (p[0] + '/' if len(p) > 1 else '(root)')
        s = fs.setdefault(k, [0, collections.Counter(), 0, set()])
        s[0] += 1; s[1][r[4]] += 1; s[2] += int(r[9]) > 0; s[3].add(int(r[7][-6:-4]))
    for k, s in fs.items():
        pg = sorted(s[3])
        rows.append('| `%s` | %d | %s | %d | %s |' % (k, s[0], ', '.join('%s %d' % kv for kv in s[1].most_common()), s[2],
                                                   ('%02d' % pg[0]) + ('-%02d' % pg[-1] if pg[-1] != pg[0] else '')))
    B['ANTHEM_FOLDERS'] = '\n'.join(rows)

    # Speedo zips summary
    rows = ['| Zip | Entries | Sizes (low-res, count) | Entries with a literal stock reference | Referencing files (refs) |', '|---|---|---|---|---|']
    for z in ('data_bound/Speedo_Analogue.zip', 'data_bound/Speedo_Digital.zip', 'data_bound/Speedo_Electric.zip'):
        rs = [r for r in TI if r[0] == z]
        sizes = collections.Counter('%sx%s' % (r[2], r[3]) for r in rs)
        files = collections.Counter()
        for r in rs:
            for x in srefs.get(key(r[0], r[1]), []):
                files[x.rsplit(' L', 1)[0]] += 1
        rows.append('| `%s` | %d | %s | %d | %s |' % (z, len(rs), ', '.join('%s (%d)' % kv for kv in sizes.most_common(6)) +
                                                  (' ...' if len(sizes) > 6 else ''), sum(1 for r in rs if int(r[9])),
                                                  ', '.join('%s (%d)' % kv for kv in files.most_common())))
    B['SPEEDO_TABLE'] = '\n'.join(rows)

    # Horizon_Map folders
    rows = ['| Folder in `data_bound/Horizon_Map.zip` | Entries | Literal stock XAML refs | Map XML refs | Overridden by our mods (loose) |', '|---|---|---|---|---|']
    hs = collections.OrderedDict()
    for r in TI:
        if r[0] != 'data_bound/Horizon_Map.zip':
            continue
        p = r[1].split('/')
        k = '/'.join(p[:3]) + '/' if len(p) > 3 else ('/'.join(p[:-1]) + '/' if len(p) > 1 else '(root)')
        s = hs.setdefault(k, [0, 0, 0, 0])
        s[0] += 1; s[1] += int(r[9]) > 0; s[2] += int(r[10]) > 0; s[3] += bool(r[12])
    for k, s in sorted(hs.items()):
        rows.append('| `%s` | %d | %d | %d | %d |' % (k, *s))
    B['HMAP_TABLE'] = '\n'.join(rows)

    # stock reference statistics
    st = [r for r in X['refs'] if r['src'] == 'stock']
    hit = [r for r in st if r['hit']]
    miss = [r for r in st if not r['hit'] and r['key']]
    nok = [r for r in st if not r['key']]
    B['REF_STATS'] = '\n'.join([
        '- texture-looking strings in stock XAML/XML outside `MapProfiles/`: {:,} in {:,} files'.format(len(st), len({r['file'] for r in st})),
        '- resolved to a shipped entry: {:,} ({:,} distinct textures)'.format(len(hit), len({r['key'] for r in hit})),
        '- full path that names no shipped entry: {:,} ({:,} distinct)'.format(len(miss), len({r['raw'] for r in miss})),
        '- fragment without a `Textures/` folder (suffix, file name or comment): {:,}'.format(len(nok))])
    mc = collections.Counter()
    for r in miss:
        p = r['key'].split('/')
        mc['/'.join(p[:2])] += 1
    B['MISS_TABLE'] = '\n'.join(['| Folder named (case folded) | References |', '|---|---|'] +
                                ['| `%s` | %d |' % kv for kv in mc.most_common()])
    tex_used = {key(r[0], r[1]) for r in TI if int(r[9]) or int(r[10])}
    B['UNREF_COUNT'] = '{:,} of {:,} low-res entries have no literal stock XAML or map XML reference'.format(len(TI) - len(tex_used), len(TI))

    # mods: overrides
    ov = collections.defaultdict(lambda: [0, 0])
    for k, lst in X['overrides'].items():
        for o in lst:
            ov[o['mod']][1 if o['hires'] else 0] += 1
    rows = ['| Mod | Loose low-res textures | Loose hires textures |', '|---|---|---|']
    for m in sorted(ov):
        rows.append('| `%s` | %d | %d |' % (m, ov[m][0], ov[m][1]))
    B['MOD_OVERRIDES'] = '\n'.join(rows)
    sk = {r['key'] for r in st}
    modonly = {r['key'] for r in X['refs'] if r['src'] != 'stock' and r['key'] and r['key'] not in sk}
    B['MOD_NEW_REFS'] = str(len(modonly))
    B['MOD_REF_MODS'] = str(len({r['src'] for r in X['refs'] if r['src'] != 'stock'}))

    # fill
    outl = []
    for line in open(template, encoding='utf-8').read().split('\n'):
        m = re.fullmatch(r'\{\{(\w+)\}\}', line.strip())
        if m:
            outl.append(B[m.group(1)])
        else:
            outl.append(re.sub(r'\{\{(\w+)\}\}', lambda mm: B[mm.group(1)], line))
    open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(outl))
    print('blocks', len(B), 'lines', len(outl))


if __name__ == '__main__':
    main(*sys.argv[1:6])
