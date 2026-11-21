"""Atlas cells: which map symbolizer draws which cell of which icon sheet, plus labelled contact sheets.

python -I cells.py <map_xref.json> <sheets out dir> <cells.json out>
"""
import collections
import json
import os
import re
import sys
import zipfile

here = os.path.dirname(os.path.abspath(__file__))
def _find_root(start):
    d = start
    while not os.path.exists(os.path.join(d, 'tools', 'game_path.py')):
        p = os.path.dirname(d)
        if p == d:
            raise SystemExit('repo root (folder with tools/game_path.py) not found above ' + start)
        d = p
    return d


root = _find_root(here)
sys.path.insert(0, os.path.join(root, 'tools'))
sys.path.insert(0, here)
import numpy as np  # noqa: E402
import game_path  # noqa: E402
import imgio  # noqa: E402
import texdec  # noqa: E402

VARIANTS = ('', '_Deuteranopia', '_Protanopia', '_Tritanopia')
FAMILY_OF = {'ForteMapIconSheet': 'Forte', 'EliminatorMapIconSheet': 'Eliminator', 'HideSeekMapIconSheet': 'HideSeek'}


def sheet_name(value):
    b = re.split(r'[\\/]', value)[-1]
    return os.path.splitext(b)[0]


def base_of(name):
    for v in VARIANTS[1:]:
        if name.endswith(v):
            return name[:-len(v)]
    return name


def main(xref_path, out_dir, out_json):
    X = json.load(open(xref_path))
    hm_lo = zipfile.ZipFile(game_path.media('UI', 'Textures', 'data_bound', 'Horizon_Map.zip'))
    hm_hi = zipfile.ZipFile(game_path.media('UI', 'Textures', 'hires', 'data_bound', 'Horizon_Map.zip'))
    names_lo = {n.lower(): n for n in hm_lo.namelist()}
    uses = collections.defaultdict(list)       # (sheetbase, slotkey, xs, ys, x, y) -> [use]
    single = collections.defaultdict(list)     # filepath -> [use]
    unresolved = []
    for s in X['symbolizers']:
        tex = []
        for l in s.get('Texture', {}).get('leaves', []):
            v = l.get('attrs', {}).get('value') or l.get('attrs', {}).get('filepath')
            if v:
                tex.append((v, l.get('key'), l.get('file'), l.get('line')))
        slots = []
        for l in s.get('AtlasSlots', {}).get('leaves', []):
            a = l.get('attrs', {})
            if 'x_slots' in a:
                slots.append((l.get('key') or 'inline', int(a['x_slots']), int(a['y_slots']), len(l.get('chain', []))))
        pos = []
        for t in ('AtlasPos', 'TextureAtlas'):
            for l in s.get(t, {}).get('leaves', []):
                a = l.get('attrs', {})
                if a.get('filepath'):
                    single[a['filepath']].append(dict(sym=s, key=l.get('key'), via=t))
                elif 'x' in a:
                    pos.append((l.get('key') or 'inline x=%s y=%s' % (a['x'], a['y']), int(a['x']), int(a['y']),
                                len(l.get('chain', [])), a.get('x_slots'), a.get('y_slots'), t, l.get('chain', [])))
        if not pos:
            continue
        fams = set(s['families'])
        sheets = set()
        for v, k, f, ln in tex:
            nm = sheet_name(v)
            fb = FAMILY_OF.get(base_of(nm))
            if fb and fb not in fams:
                continue
            sheets.add(base_of(nm))
        if not sheets:
            unresolved.append((s['file'], s['line'], s['name'], [p[0] for p in pos]))
            continue
        for sh in sheets:
            for pk, x, y, pch, pxs, pys, via, chain in pos:
                sl = slots or ([('pos x_slots', int(pxs), int(pys), 0)] if pxs else [])
                if not sl:
                    unresolved.append((s['file'], s['line'], s['name'], [pk], 'no slots'))
                for sk, xs, ys, sch in sl:
                    in_range = x < xs and y < ys
                    uses[(sh, sk, xs, ys, x, y)].append(dict(
                        pos=pk, file=s['file'], line=s['line'], group=s['group'], name=s['name'], type=s['type'],
                        sort=s['sort_order'], via=via, chain=chain, switch=bool(pch) and bool(sch),
                        in_range=in_range, families=sorted(fams)))
    # decode the sheets
    decoded = {}
    for base in sorted({k[0] for k in uses}):
        for v in VARIANTS if base in FAMILY_OF else ('',):
            for tag, z in (('lo', hm_lo), ('hi', hm_hi)):
                ent = 'icons/MapIcons/%s%s.swatchbin' % (base, v)
                try:
                    data = z.read(ent)
                except KeyError:
                    continue
                r = texdec.read_swatch(data)
                decoded[(base + v, tag)] = r
    os.makedirs(out_dir, exist_ok=True)
    # cell stats from the low-res sheet
    cells = []
    for (sh, sk, xs, ys, x, y), us in sorted(uses.items()):
        r = decoded.get((sh, 'lo'))
        st = {}
        if r is not None and r['rgba'] is not None and x < xs and y < ys:
            W, H = r['w'], r['h']
            cw, ch = W // xs, H // ys
            c = r['rgba'][y * ch:(y + 1) * ch, x * cw:(x + 1) * cw].astype(float)
            a = c[..., 3]
            op = a > 128
            st = dict(px=[x * cw, y * ch, cw, ch], alpha_max=int(a.max()), cover=round(float(op.mean()), 3))
            if op.any():
                st['mean_rgb'] = [int(round(v)) for v in c[op][:, :3].mean(0)]
        cells.append(dict(sheet=sh, slots=sk, xs=xs, ys=ys, x=x, y=y, stats=st,
                          pos=sorted({u['pos'] for u in us}),
                          uses=[{k: u[k] for k in ('pos', 'file', 'line', 'group', 'name', 'type', 'sort', 'via',
                                                   'switch', 'in_range', 'families')} for u in us]))
    json.dump(dict(cells=cells, unresolved=unresolved,
                   single={k: [dict(key=u['key'], via=u['via'], file=u['sym']['file'], line=u['sym']['line'],
                                    group=u['sym']['group'], name=u['sym']['name']) for u in v]
                           for k, v in single.items()},
                   sheets={'%s|%s' % k: dict(w=v['w'], h=v['h'], fmt=v['fmt'],
                                            modes={str(a): b for a, b in (v['modes'] or {}).items()})
                           for k, v in decoded.items()}),
              open(out_json, 'w'), indent=1)
    # ---- labelled sheets ----
    made = []
    grids_used = collections.defaultdict(set)
    for c in cells:
        if all(u['in_range'] for u in c['uses']):
            grids_used[c['sheet']].add((c['slots'], c['xs'], c['ys']))
    GRID_COL = {}
    for base, grids in sorted(grids_used.items()):
        for v in VARIANTS if base in FAMILY_OF else ('',):
            r = decoded.get((base + v, 'hi')) or decoded.get((base + v, 'lo'))
            if r is None or r['rgba'] is None:
                continue
            for (sk, xs, ys) in sorted(grids, key=lambda g: -g[1]):
                img = r['rgba']
                Hh, Ww = img.shape[:2]
                scale = 1
                while (Ww * scale) // xs < 128:
                    scale += 1
                big = imgio.nearest(img, scale) if scale > 1 else img
                rgb = imgio.composite(big, cs=16).copy()
                cw, ch = big.shape[1] // xs, big.shape[0] // ys
                for i in range(xs + 1):
                    rgb[:, min(i * cw, rgb.shape[1] - 1)] = (0, 170, 255)
                for j in range(ys + 1):
                    rgb[min(j * ch, rgb.shape[0] - 1), :] = (0, 170, 255)
                labels = []
                named = collections.defaultdict(set)
                firm = set()
                for c in cells:
                    if c['sheet'] == base and c['slots'] == sk and c['xs'] == xs and c['x'] < xs and c['y'] < ys:
                        named[(c['x'], c['y'])] |= set(c['pos'])
                        if any(not u['switch'] for u in c['uses']):
                            firm.add((c['x'], c['y']))
                for yy in range(ys):
                    for xx in range(xs):
                        labels.append((xx * cw + 3, yy * ch + 3, '%d,%d' % (xx, yy), 'cyan', 13))
                        ks = sorted(named.get((xx, yy), ()))
                        if ks:
                            # outline the named cell in yellow
                            x0, y0 = xx * cw, yy * ch
                            oc = (255, 220, 0) if (xx, yy) in firm else (255, 120, 0)
                            tc = 'yellow' if (xx, yy) in firm else 'orange'
                            rgb[y0:y0 + 2, x0:x0 + cw] = oc
                            rgb[y0 + ch - 2:y0 + ch, x0:x0 + cw] = oc
                            rgb[y0:y0 + ch, x0:x0 + 2] = oc
                            rgb[y0:y0 + ch, x0 + cw - 2:x0 + cw] = oc
                            maxc = max(8, cw // 7)
                            show = ks[:6]
                            for li, k in enumerate(show):
                                t = k[4:] if k.startswith('pos_') else k
                                if len(t) > maxc:
                                    t = t[:maxc - 1] + '~'
                                labels.append((x0 + 3, y0 + ch - 4 - 13 * (len(show) - li) - (13 if len(ks) > 6 else 0),
                                               t, tc, 11))
                            if len(ks) > 6:
                                labels.append((x0 + 3, y0 + ch - 17, '+%d more' % (len(ks) - 6), tc, 11))
                fn = '%s%s_%s.png' % (base, v, sk)
                imgio.write_png(rgb, os.path.join(out_dir, fn), labels)
                made.append((fn, base + v, sk, xs, ys, rgb.shape[1], rgb.shape[0], 'hi' if (base + v, 'hi') in decoded else 'lo'))
    json.dump(made, open(os.path.join(out_dir, 'atlas_sheets.json'), 'w'), indent=1)
    print('cells', len(cells), 'unresolved', len(unresolved), 'single-file icons', len(single), 'sheets', len(made))


if __name__ == '__main__':
    main(*sys.argv[1:4])
