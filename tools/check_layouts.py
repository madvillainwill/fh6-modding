"""Proves every Layout preset lands where the maths says, on every screen shape.

For each preset in tools/layouts and each screen below, it renders the real baked files with tools/hud_sim.ps1
(off-screen, nothing in the repo or game touched), reads back where each piece actually landed, and compares it with
the position worked out from the preset alone (tools/set_minimap_layout.py geometry + the committed Standard spots).
Any gap over 0.05 units fails. It also checks that the units come out the same on every screen (everything is pinned
to a corner, so they must), that nothing runs off screen, and how many convoy rows fit before the list reaches the
top-left feeds.

python -I tools/check_layouts.py [--out work/layouts] [--presets "Clean,Tall"] [--jobs 4]
Writes <out>/renders/<preset>__<WxH>.png (grid on) and <out>/report.json; exit 1 if anything failed.
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from set_minimap_layout import CONVOY_COUNT_GUTTER, PADS, STACK, convoy_column_shift, geometry, presets, ring  # noqa: E402

SCREENS = [(3840, 1600), (3440, 1440), (2560, 1080), (3840, 2160), (2560, 1440), (1920, 1080), (1920, 1200), (1280, 720)]
K = 0.66
TOL = 0.05
STACK_SCALE = 1.25 * 1.25          # the navi stack's own 1.25x inside the minimap's 1.25x
# where the pieces sit with the committed Standard layout (simulator, matches the 8-reader inventory)
# navi v7: title one inset under the frame, GPS// / FORZALINK// rows, messages under FORZALINK; chat cards in the map's bottom-left
STD = {'tag_top': 835.25, 'gps': 772.4375, 'comms': None, 'link': 733.375, 'dist': 692.75, 'options': 494.3125,
       'chat_in': (0.0, 7.1875), 'chip_x': 15.75, 'radar': (33.14 + 10.66, 55.8), 'speedo': (-6.2, 2.8), 'convoy': (19.7, 886.0)}
FEEDS_FROM_TOP = 457               # bottom of the top-left info feed (352 + 105), the lowest thing up there
CONVOY_HEAD, CONVOY_ROW = 38, 31   # convoy list header and one row, units


def expected(p):
    g = geometry(p)
    side, bottom = PADS[p['pad']]
    dl, dtop, db = g['map_left'] - 7, g['map_top'] - 844, g['map_bottom'] - 19
    up = STACK[p['chrome']] * STACK_SCALE
    x = STD['chip_x'] + dl + convoy_column_shift(p)   # a preset can pull the rows in closer to the frame
    # compact rows: the roster hugs the row edge and its count gutter, and the distance chip is a fixed 13 tall
    inset = 'row_inset' in p
    convoy = ((g['map_left'] + p['row_inset'] + 3.95 - CONVOY_COUNT_GUTTER, (875 if p.get('combined_status') else 886) + dtop)
              if inset else (STD['convoy'][0] + dl, STD['convoy'][1] + dtop))
    chip_trim = 0.5 * STACK_SCALE if inset else 0
    e = {
        'map frame (Minimap)': (g['map_left'], g['map_bottom'], g['map_w'], g['map_h']),
        'ViBELiNK tag': ('top', x, STD['tag_top'] + dtop),
        'GPS box': None if p['chrome'] == 'bare' else (x, STD['gps'] + dtop),
        'COMMS box': None,   # navi v13: the button reads COMMS, its own row stays hidden
        'LINK button': (x, STD['link'] + dtop + up),
        'distance chip': (x, STD['dist'] + dtop + up + chip_trim),
        'options list': (x, STD['options'] + dtop + up),
        'chat cards': (x + STD['chat_in'][0], g['map_bottom'] + STD['chat_in'][1]),   # left edge = the rows' left edge
        'radar ring': g['ring'],
        'speedo box': (STD['speedo'][0] + (side - 7), STD['speedo'][1] + (bottom - 19)),
        'convoy header': convoy,
    }
    return e


ROW = re.compile(r'^(\S.{0,21}?)\s{2,}(hidden|-?[\d.]+)\s*(-?[\d.]+)?\s*(-?[\d.]+)?\s*(-?[\d.]+)?')


def render(name, w, h, out):
    png = os.path.join(out, 'renders', f'{name.replace(" ", "_")}__{w}x{h}.png')
    cmd = ['powershell', '-NoProfile', '-STA', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(ROOT, 'tools', 'hud_sim.ps1'),
           '-Out', png, '-Screen', f'{w}x{h}', '-Scale', str(K), '-Layout', name, '-Grid', '-ShowTransient']
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    if r.returncode:
        return name, (w, h), png, None, r.stdout[-800:] + r.stderr[-800:]
    got, on = {}, False
    for line in r.stdout.splitlines():
        if line.startswith('piece'):
            on = True
            continue
        if on and line.startswith('converted'):
            break
        m = ROW.match(line) if on else None
        if m:
            key = m.group(1).strip()
            got[key] = None if m.group(2) == 'hidden' else tuple(float(v) for v in m.groups()[1:] if v is not None)
    return name, (w, h), png, got, ''


def compare(exp, got):
    errs = []
    for key, want in exp.items():
        have = got.get(key, 'missing')
        if have == 'missing':
            errs.append(f'{key}: not measured')
        elif want is None or have is None:
            if want is not None or have is not None:
                errs.append(f'{key}: want {"hidden" if want is None else "shown"}, got {"hidden" if have is None else "shown"}')
        elif want[0] == 'top':
            top = have[1] + have[3]
            if abs(have[0] - want[1]) > TOL or abs(top - want[2]) > TOL:
                errs.append(f'{key}: want x {want[1]:.3f} top {want[2]:.3f}, got x {have[0]:.3f} top {top:.3f}')
        else:
            for i, (a, b) in enumerate(zip(want, have)):
                if abs(a - b) > TOL:
                    errs.append(f'{key}[{"x,bottom,w,h".split(",")[i]}]: want {a:.3f}, got {b:.3f}')
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'work', 'layouts'))
    ap.add_argument('--presets', default='')
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    os.makedirs(os.path.join(a.out, 'renders'), exist_ok=True)
    allp = presets()
    names = [n.strip() for n in a.presets.split(',') if n.strip()] or list(allp)
    jobs = [(n, w, h) for n in names for (w, h) in SCREENS]
    results = {}
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for name, scr, png, got, err in ex.map(lambda j: render(j[0], j[1], j[2], a.out), jobs):
            results.setdefault(name, {})[f'{scr[0]}x{scr[1]}'] = {'png': png, 'got': got, 'err': err}
    report, failed = {}, 0
    for name in names:
        p = allp[name]
        exp = expected(p)
        g = geometry(p)
        rows = {}
        ref = None
        for (w, h) in SCREENS:
            r = results[name][f'{w}x{h}']
            errs = [r['err']] if r['err'] else compare(exp, r['got'])
            if not r['err']:
                ref = ref or r['got']
                same = all((ref[k] is None) == (v is None) and (v is None or all(abs(x - y) <= TOL for x, y in zip(ref[k], v)))
                           for k, v in r['got'].items())
                if not same:
                    errs.append('units differ from the other screens')
            s = K * min(w / 1920, h / 1080)
            hu, wu = h / s, w / s
            convoy_bottom = exp['convoy header'][1]
            fit = int((hu - FEEDS_FROM_TOP - 12 - convoy_bottom - CONVOY_HEAD) // CONVOY_ROW)
            on_screen = g['map_left'] - 2.5 >= 0 and g['map_top'] < hu and exp['speedo box'][0] >= -40
            if not on_screen:
                errs.append('something runs off the screen')
            if fit < 4:
                errs.append(f'only {fit} convoy rows fit under the top-left feeds')
            rows[f'{w}x{h}'] = {'px_per_unit': round(s, 4), 'hud_units': [round(wu, 1), round(hu, 1)], 'convoy_rows_fit': fit,
                                'errors': errs, 'png': r['png'], 'measured': r['got']}
            failed += bool(errs)
        report[name] = {'preset': p, 'geometry': g, 'expected': {k: v for k, v in exp.items()}, 'screens': rows,
                        'pass': all(not v['errors'] for v in rows.values())}
        print(f'{name:<12} {"PASS" if report[name]["pass"] else "FAIL"}  '
              + '  '.join(f'{k}:{v["convoy_rows_fit"]}' for k, v in rows.items()))
        for k, v in rows.items():
            for e in v['errors']:
                print(f'    {k}: {e}')
    json.dump(report, open(os.path.join(a.out, 'report.json'), 'w', encoding='utf-8'), indent=1, default=list)
    print(f'{len(names)} presets x {len(SCREENS)} screens: {failed} failing screen(s)')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
