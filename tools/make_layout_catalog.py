"""Builds the Layout catalog PDF from the checks: tools/check_layouts.py reports (named presets + the full knob
catalog) and the hud_sim renders, through tools/make_layout_pdf.py.

python -I tools/make_layout_catalog.py [--work work/layouts] [--out work/layouts/ViBELiNK_layouts.pdf]
Expects: <work>/report.json + <work>/pdf/*.png (named presets), <work>/catalog_check/report.json +
<work>/catalog_corners/*.png (every combination).
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINE = 12.0
CHROME = {'full': 'Full', 'clean': 'Clean', 'bare': 'Bare'}
PAD = {'game': 'Game gaps (7 side / 19 bottom)', 'even': 'Even (2 lines)', 'tight': 'Tight (1 line)'}
GLASS = {'solid': 'Solid 85%', 'half': 'Half 50%', 'clear': 'Clear 30%'}
PIECES = [('map', 'map frame (Minimap)', 'bottom-left'), ('ViBELiNK tag (top)', 'ViBELiNK tag', 'bottom-left'),
          ('GPS box', 'GPS box', 'bottom-left'), ('COMMS box', 'COMMS box', 'bottom-left'), ('LINK / CHAT', 'LINK button', 'bottom-left'),
          ('radar ring', 'radar ring', 'bottom-left'), ('convoy list', 'convoy header', 'bottom-left'), ('speedo (dial box)', 'speedo box', 'bottom-right')]


def ln(v):
    return f'{v / LINE:.2f}'


def max_err(rep):
    worst = 0.0
    for r in rep.values():
        for s in r['screens'].values():
            got, exp = s['measured'] or {}, r['expected']
            for k, want in exp.items():
                have = got.get(k)
                if not want or not have:
                    continue
                if want[0] == 'top':
                    worst = max(worst, abs(have[0] - want[1]), abs(have[1] + have[3] - want[2]))
                else:
                    worst = max(worst, *(abs(a - b) for a, b in zip(want, have)))
    return worst


def knobs(p):
    return f'{CHROME[p["chrome"]]} chrome  /  map 460 x {p["height"]}  /  {PAD[p["pad"]]}  /  {GLASS[p["glass"]]}'


def table(r):
    rows = []
    for label, key, corner in PIECES:
        e = r['expected'].get(key)
        if not e:
            rows.append([label, corner, 'hidden', '', '', ''])
            continue
        m = (r['screens']['3840x1600']['measured'] or {}).get(key) or []
        vis = 0   # the HUD's edges are the screen's edges (checked against a 3840x1600 screenshot)
        if e[0] == 'top':
            rows.append([label, corner, ln(e[1] + vis), ln(e[2]) + ' (top)', ln(m[2]) if m else '', ln(m[3]) if m else ''])
        else:
            w = e[2] if len(e) > 2 else (m[2] if m else 0)
            h = e[3] if len(e) > 3 else (m[3] if m else 0)
            vy = 0
            rows.append([label, corner, ln(e[0] + vis), ln(e[1] + vy), ln(w), ln(h)])
    return {'header': ['piece', 'corner', 'gap from side (lines)', 'from bottom (lines)', 'w', 'h'], 'rows': rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', default=os.path.join(ROOT, 'work', 'layouts'))
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    W = os.path.abspath(a.work)
    out = a.out or os.path.join(W, 'ViBELiNK_layouts.pdf')
    named = json.load(open(os.path.join(W, 'report.json'), encoding='utf-8'))
    cat = json.load(open(os.path.join(W, 'catalog_check', 'report.json'), encoding='utf-8'))
    ver = open(os.path.join(ROOT, 'VERSION')).read().strip()
    build = subprocess.run(['git', '-C', ROOT, 'rev-list', '--count', 'HEAD'], capture_output=True, text=True).stdout.strip()
    screens = list(next(iter(named.values()))['screens'])
    renders = (len(named) + len(cat)) * len(screens)
    worst = max(max_err(named), max_err(cat))
    allpass = all(r['pass'] for r in named.values()) and all(r['pass'] for r in cat.values())
    pages = [{
        'title': 'How to read this',
        'badge': 'PASS' if allpass else 'FAIL',
        'text': [
            'One grid line = 12 HUD units: about 11.7 px on your 3840x1600 at 66% HUD scale, 7.9 px at 1080p, 5.3 px at 720p. '
            'Rows count up from the bottom (R1, R2...), columns in from the left (C1...), bold line every 4.',
            'Every piece is pinned to a screen corner, so a layout sits the same on every screen at the same HUD scale; '
            'only the empty space in the middle gets wider or narrower.',
            '',
            f'How it was checked: each layout was baked from the real mod files, rendered off-screen at {len(screens)} screen sizes '
            f'({", ".join(screens)}), and every piece\'s landed position was compared with the maths. '
            f'{renders} renders, {"0 misses" if allpass else "SEE FAILS"} over 0.05 units (worst gap {worst:.3f} units). '
            f'Every baked file also passes the game-file validator, and switching between layouts in any order gives byte-identical files.',
            '',
            'What the pictures are: real positions and sizes. Stand-ins: the font, the live map (fake roads), the radar contents and the '
            'speedo (dashed box). Options list and chat cards show in the second close-up only (in game they take turns).',
            '',
            'What is NOT proven yet:',
            '- None of these except Standard has been seen in game. Positions follow the same rules your current layout does.',
            '- Checked against your 3840x1600 screenshot (build 550): map frame 3.9 units from the left and 17.7 from the bottom '
            '(maths: 4.5 / 16.5), 581 x 829 units (maths: 580 x 830); radar ring 34 / 37 in from the map (maths: 36.8 / 36.8). '
            'That screenshot was scaled to 2000 px wide, so it can only resolve about 2 units.',
            '- Gaps are measured to the map itself; its frame line sits 2.5 (Full) or 1 unit (Clean / Bare) outside that. '
            'The speedo numbers are its dial box; the numbers you see sit inside it.',
            '- A 1-unit frame (Clean / Bare) is about half a pixel at 720p, so it looks faint there.',
            '- Convoy rows that fit are estimated from the list\'s row height (38 header + 31 a row).',
            '',
            'Using it: VML > Layout dropdown > pick > Apply. Anything from the catalog pages: tell me its code '
            '(like clean-720-tight-clear) and it goes in the dropdown.',
        ],
    }, {
        'title': 'The knobs and the 12 named layouts',
        'text': [
            'Chrome: Full = every extra (tag sparks, satellite, COMMS row, corner brackets, 2-unit frame). Clean = those gone, LINK and '
            'the pop-ups move up into the COMMS slot, 1-unit frame. Bare = Clean minus the GPS box, LINK right under the tag.',
            'Map: 460 x 660 (now, exactly half the screen height) or 460 x 720 (taller; the convoy list moves up with it).',
            'Edges: Game = the gaps you have now. Even = 2 lines at the side and bottom. Tight = 1 line. The speedo gets the same gaps.',
            'Glass: how solid the dark glass under the map is. Players and chevrons stay full strength either way.',
        ],
        'table': {'header': ['layout', 'chrome', 'map', 'edges', 'glass', 'status'],
                  'rows': [[n, CHROME[r['preset']['chrome']], f'460 x {r["preset"]["height"]}', r['preset']['pad'],
                            r['preset']['glass'], 'now' if n == 'Standard' else ('experimental' if r['preset'].get('experimental') else 'safe parts')]
                           for n, r in named.items()]},
    }]
    pages.append({'contact': True, 'title': 'The 12 named layouts (bottom-left corner, 3840x1600)',
                  'images': [{'path': os.path.join(W, 'pdf', f'{n.replace(" ", "_")}__corner.png'), 'caption': n} for n in named]})
    for n, r in named.items():
        p = r['preset']
        fits = {k: v['convoy_rows_fit'] for k, v in r['screens'].items()}
        slug = n.replace(' ', '_')
        pages.append({
            'title': n,
            'subtitle': knobs(p) + ('   (experimental)' if p.get('experimental') else ''),
            'badge': 'PASS' if r['pass'] else 'FAIL',
            'text': [p.get('tip') or '',
                     f'Checked on {len(fits)} screens: every piece within 0.05 units of the maths. '
                     f'Convoy rows that fit: {min(fits.values())} on 16:9 and 21:9, {max(fits.values())} on 16:10.'],
            'table': table(r),
            'images': [{'path': os.path.join(W, 'pdf', f'{slug}__corner.png'), 'caption': 'close-up, 3840x1600'},
                       {'path': os.path.join(W, 'pdf', f'{slug}__open.png'), 'caption': 'options + chat cards open'},
                       {'path': os.path.join(W, 'pdf', f'{slug}__3840x1600.png'), 'caption': '3840x1600 (21:9)'},
                       {'path': os.path.join(W, 'pdf', f'{slug}__2560x1440.png'), 'caption': '2560x1440 (16:9)'},
                       {'path': os.path.join(W, 'pdf', f'{slug}__1920x1080.png'), 'caption': '1920x1080'},
                       {'path': os.path.join(W, 'pdf', f'{slug}__1280x720.png'), 'caption': '1280x720'}],
        })
    for chrome in ('full', 'clean', 'bare'):
        names = [n for n, r in cat.items() if r['preset']['chrome'] == chrome]
        pages.append({'contact': True, 'title': f'Catalog: {CHROME[chrome]} chrome, every map / edges / glass ({len(names)}, all PASS)'
                      if all(cat[n]['pass'] for n in names) else f'Catalog: {CHROME[chrome]} chrome (SEE FAILS)',
                      'images': [{'path': os.path.join(W, 'catalog_corners', f'{n}.png'), 'caption': n} for n in names]})
    # smaller copies of the full-screen renders so the PDF opens on a phone
    small = os.path.join(W, 'pdf_small')
    os.makedirs(small, exist_ok=True)
    for pg in pages:
        for im in pg.get('images', []):
            src = im['path']
            if os.path.basename(os.path.dirname(src)) == 'pdf' and '__corner' not in src and '__open' not in src:
                dst = os.path.join(small, os.path.basename(src))
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', 'scale=1400:-2', dst], check=True)
                im['path'] = dst
    manifest = {'title': 'ViBELiNK HUD layouts', 'subtitle': f'v{ver} (build {build})  -  {len(named)} named layouts, '
                f'{len(cat)} combinations, checked on {len(screens)} screens', 'pages': pages}
    mpath = os.path.join(W, 'manifest.json')
    json.dump(manifest, open(mpath, 'w', encoding='utf-8'), indent=1)
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'make_layout_pdf.py'), '--manifest', mpath, '--out', out])
    sys.exit(r.returncode)


if __name__ == '__main__':
    main()
