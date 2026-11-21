"""Emit markdown table fragments from analysis.json / magic.json into tables.md (assembled by hand into the doc)."""
import collections
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
a = json.load(open(os.path.join(HERE, 'analysis.json')))
mg = json.load(open(os.path.join(HERE, 'magic.json')))
rows = a['rows']
P = 'Resources/Anthem/'
THEMES = {P + 'Global_Theme_%s.xaml' % t for t in ('Deuteranopia', 'HighContrast', 'Protanopia', 'Tritanopia')}
out = []
w = out.append


def short(f):
    return f.replace(P, '')


def cell(s, n=70):
    s = str(s).replace('|', '\\|').replace('\n', ' ')
    s = s.replace('{StaticResource ', '{SR ')
    return s if len(s) <= n else s[:n - 1] + '…'


def table(hdr, data):
    w('| ' + ' | '.join(hdr) + ' |')
    w('|' + '|'.join('---' for _ in hdr) + '|')
    for r in data:
        w('| ' + ' | '.join(cell(x) for x in r) + ' |')
    w('')


def vshow(r):
    v = r['value']
    if r['final'] and r['final'] != v:
        v = '%s → %s' % (v, r['final'])
    return v


def rank(rs, n):
    return sorted(rs, key=lambda r: (-r['trans_files'], -r['trans'], -r['direct'], r['key']))[:n]


COLOR_T = {'Color', 'ColorAlias', 'SolidColorBrush', 'LinearGradientBrush'}
SIZE_T = {'Double', 'Thickness', 'CornerRadius', 'GridLength', 'Margin', 'CornerRadiusAlias', 'Size', 'Int32'}
TIME_T = {'Duration', 'KeyTime', 'OffsetKeyTime', 'TimeSpan', 'KeySpline'}
EFFECT_T = {'DropShadowEffect', 'OutlineEffect', 'TintEffect', 'MotionBlurEffect'}
STD = ['Key', 'Type', 'Value', 'Defined at', 'Direct refs (files)', 'Reach files', 'Reach sites', 'HUD files']


def std(r):
    return ['`%s`' % r['key'], r['type'], vshow(r), '%s:%d' % (short(r['file']), r['line']),
            '%d (%d)' % (r['direct'], r['direct_files']), r['trans_files'], r['trans'], r['hud_files']]


w('<!-- merge order -->')
pf = a['per_file']
mrows = []
for i, src in enumerate(a['merge']):
    c = pf.get(src, {})
    tot = sum(c.values())
    top = ', '.join('%s %d' % (k, v) for k, v in sorted(c.items(), key=lambda x: -x[1])[:4])
    mrows.append([i + 1, short(src), tot, top])
c = pf.get('App.xaml', {})
mrows.append(['(own)', 'App.xaml (inline keys)', sum(c.values()), ', '.join('%s %d' % kv for kv in c.items())])
table(['#', 'Dictionary (App.xaml MergedDictionaries order)', 'Top-level keys', 'Main types'], mrows)

vt = [r for r in rows if r['value_type']]
w('<!-- top value knobs -->')
table(STD, [std(r) for r in rank([r for r in vt if not r['type'].startswith('FZMaterial')], 60)])
w('<!-- colours -->')
table(STD, [std(r) for r in rank([r for r in rows if r['type'] in COLOR_T], 80)])
w('<!-- sizes -->')
table(STD, [std(r) for r in rank([r for r in rows if r['type'] in SIZE_T], 70)])
w('<!-- times -->')
table(STD, [std(r) for r in rank([r for r in rows if r['type'] in TIME_T], 40)])
w('<!-- effects -->')
table(STD, [std(r) for r in rank([r for r in rows if r['type'] in EFFECT_T], 25)])
w('<!-- materials -->')
table(STD, [std(r) for r in rank([r for r in rows if r['type'].startswith('FZMaterial')], 45)])
w('<!-- HUD value knobs -->')
hv = sorted([r for r in vt if r['hud_files'] > 0], key=lambda r: (-r['hud_files'], -r['hud_direct'], r['key']))[:90]
table(['Key', 'Type', 'Value', 'Defined at', 'HUD direct refs', 'HUD files reached', 'All files reached'],
      [['`%s`' % r['key'], r['type'], vshow(r), '%s:%d' % (short(r['file']), r['line']), r['hud_direct'], r['hud_files'], r['trans_files']] for r in hv])
w('<!-- Shared_Hud keys -->')
sh = [r for r in rows if r['file'] == P + 'Shared_Hud.xaml']
table(['Key', 'Type', 'Value', 'Line', 'Direct refs (files)', 'HUD files reached'],
      [['`%s`' % r['key'], r['type'], vshow(r), r['line'], '%d (%d)' % (r['direct'], r['direct_files']), r['hud_files']] for r in sorted(sh, key=lambda r: r['line'])])
w('<!-- A_Style by refs -->')
st = [r for r in rows if r['type'] == 'Style' and r['key'].startswith('A_Style_')]
st.sort(key=lambda r: (-r['direct'], -r['trans_files'], r['key']))
table(['Style', 'TargetType / BasedOn', 'Defined at', 'Direct refs', 'Files', 'of which BasedOn', 'Reach files', 'HUD files'],
      [['`%s`' % r['key'], r['value'].replace('TargetType=', ''), '%s:%d' % (short(r['file']), r['line']), r['direct'], r['direct_files'], r['based_on'], r['trans_files'], r['hud_files']] for r in st[:100]])
w('<!-- H_Style by refs -->')
hs = [r for r in rows if r['type'] == 'Style' and r['key'].startswith('H_Style_')]
hs.sort(key=lambda r: (-r['direct'], r['key']))
table(['Style', 'TargetType / BasedOn', 'Defined at', 'Direct refs', 'Files', 'BasedOn', 'Reach files'],
      [['`%s`' % r['key'], r['value'].replace('TargetType=', ''), '%s:%d' % (short(r['file']), r['line']), r['direct'], r['direct_files'], r['based_on'], r['trans_files']] for r in hs[:30]])
w('<!-- HUD styles -->')
hst = sorted([r for r in rows if r['type'] == 'Style' and r['hud_files'] > 0], key=lambda r: (-r['hud_files'], -r['direct'], r['key']))[:40]
table(['Style', 'Defined at', 'HUD direct refs', 'HUD files reached', 'All files reached'],
      [['`%s`' % r['key'], '%s:%d' % (short(r['file']), r['line']), r['hud_direct'], r['hud_files'], r['trans_files']] for r in hst])

w('<!-- style stats -->')
allst = [r for r in rows if r['type'] == 'Style']
pref = collections.Counter(r['key'].split('_')[0] + '_' + (r['key'].split('_')[1] if '_' in r['key'] else '') for r in allst)
w('global styles: %d; A_Style_ %d; H_Style_ %d; unreferenced styles %d; total style refs %d' % (
    len(allst), len(st), len(hs), sum(1 for r in allst if r['direct'] == 0), sum(r['direct'] for r in allst)))
w('')

w('<!-- type census global -->')
tc = collections.Counter(r['type'] for r in rows)
tref = collections.Counter()
for r in rows:
    tref[r['type']] += r['direct']
table(['Type', 'Global keys', 'Direct refs to them', 'Unreferenced'],
      [[t, n, tref[t], sum(1 for r in rows if r['type'] == t and r['direct'] == 0)] for t, n in tc.most_common(45)])

w('<!-- naming prefixes -->')
tok = collections.Counter()
for r in rows:
    parts = r['key'].split('_')
    if len(parts) >= 2 and parts[0] in ('A', 'H', 'PART'):
        tok['%s_%s_' % (parts[0], parts[1])] += 1
table(['Prefix', 'Global keys'], tok.most_common(40))

w('<!-- dups -->')
dr = []
for k, v in a['dups'].items():
    for i, (f, l, val) in enumerate(v):
        dr.append(['`%s`' % k, '%s:%d' % (short(f), l), val, 'wins (inferred)' if i == len(v) - 1 else 'shadowed'])
table(['Key', 'Defined at', 'Value', 'Status'], dr)

w('<!-- dynamic -->')
dy = sorted(((k, v) for k, v in a['dyn'].items() if not k.startswith('{')), key=lambda x: (-x[1][0], x[0]))
table(['Key', 'DynamicResource refs', 'Referencing files'], [['`%s`' % k, n, ', '.join(short(f) for f in fs)] for k, (n, fs) in dy])

w('<!-- themes -->')
th = a['themes']
table(['Theme file (not merged by App.xaml)', 'Keys', 'Keys missing vs Default', 'Values different from Default'],
      [['Global_Theme_%s.xaml' % t, v['keys'], len(v['only_default']), len(v['changed'])] for t, v in th.items()])
allchg = collections.Counter()
for v in th.values():
    allchg.update(v['changed'])
w('Keys changed by all four alternative themes: %d' % sum(1 for k, n in allchg.items() if n == 4))
w('')
w('Keys changed by HighContrast (first 60): ' + ', '.join('`%s`' % k for k in th['HighContrast']['changed'][:60]))
w('')

w('<!-- local shadows (scene / control level, themes excluded) -->')
ls = a['local_shadow']
lsr = []
for k, v in ls.items():
    for f, l, lv, gv in v:
        if f in THEMES:
            continue
        lsr.append((k, f, l, lv, gv))
w('local redefinitions of global keys (themes excluded): %d sites, %d keys, %d files, %d with a different value' % (
    len(lsr), len({x[0] for x in lsr}), len({x[1] for x in lsr}), sum(1 for x in lsr if x[3] != x[4])))
w('')
fcnt = collections.Counter(x[1] for x in lsr)
table(['File', 'Global keys redefined locally'], [[short(f), n] for f, n in fcnt.most_common(20)])
dif = [x for x in lsr if x[3] != x[4]]
table(['Key', 'Local definition', 'Local value', 'Global value'],
      [['`%s`' % k, '%s:%d' % (short(f), l), lv, gv] for k, f, l, lv, gv in sorted(dif, key=lambda x: x[0])[:60]])

w('<!-- unresolved -->')
un = [(k, n) for k, n in a['unresolved'] if not k.startswith('{')]
table(['Key referenced but defined nowhere in UI.zip XAML', 'Sites'], [['`%s`' % k, n] for k, n in un])

w('<!-- unreferenced by type -->')
table(['Type', 'Global keys with 0 XAML references'], a['totals']['global_unref_by_type'][:20])

w('<!-- hex census -->')
hexes = collections.Counter()
hexkeys = collections.defaultdict(list)
for r in rows:
    if r['type'] in ('Color', 'ColorAlias') and r['file'] in (P + 'Global_Colors.xaml', P + 'Global_Theme_Default.xaml'):
        f = (r['final'] or '').upper()
        if re.match(r'^#[0-9A-F]{6,8}$', f):
            if len(f) == 7:
                f = '#FF' + f[1:]
            hexes[f] += 1
            hexkeys[f].append(r['key'])
w('distinct final colours in Global_Colors + Global_Theme_Default: %d' % len(hexes))
w('')
table(['ARGB', 'Keys resolving to it', 'Example keys'], [[h, n, ', '.join(hexkeys[h][:4])] for h, n in hexes.most_common(30)])

w('<!-- magic -->')
sp = mg['specific']
table(['Number', 'Attribute occurrences', 'Files', 'Example files'], [[k, v[0], v[1], ', '.join(short(x) for x in v[2][:5])] for k, v in sp.items()])
table(['Attribute', 'Numeric values (total)'], mg['attr_totals'][:30])
for an in ('Margin', 'Width', 'Height', 'CapHeight', 'Opacity', 'CornerRadius', 'Canvas.Top', 'FontSize'):
    if an in mg['by_attr']:
        w('**%s** top values: ' % an + ', '.join('`%s`×%d (%d files)' % (v, n, f) for v, n, f in mg['by_attr'][an][:15]))
        w('')
table(['Root element', 'Width', 'Height', 'Files', 'Examples'],
      [[k[0], k[1], k[2], n, ', '.join(e.split('/')[-1] for e in ex[:4])] for k, n, ex in mg['roots'][:12]])

open(os.path.join(HERE, 'tables.md'), 'w', encoding='utf-8').write('\n'.join(out))
print(len(out), 'lines')

# ---- HUD-local keys (defined inside HUD controls / scenes)
c = json.load(open(os.path.join(HERE, 'census.json')))
hud = set(a['hud_files'])
VT = {'Double', 'Thickness', 'CornerRadius', 'Color', 'ColorAlias', 'SolidColorBrush', 'Duration', 'KeyTime', 'OffsetKeyTime',
      'TimeSpan', 'GridLength', 'Int32', 'Boolean', 'Size', 'Margin', 'Visibility', 'DropShadowEffect'}
rc = collections.Counter((r['file'], r['key']) for r in c['refs'])
loc = []
for d in c['defs']:
    if d['file'] in hud and not d['file'].startswith('Resources') and d['type'] in VT:
        v = d.get('inner') or ' '.join('%s=%s' % (k, x) for k, x in d['attrs'].items() if k != 'x:Key')
        loc.append((d['file'], d['line'], d['key'], d['type'], re.sub(r'\s+', ' ', v), rc[(d['file'], d['key'])]))
tsvdir = os.environ.get('KNOBS_TSV')
if tsvdir:
    with open(os.path.join(tsvdir, 'global-knobs-hud-local.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('file\tline\tkey\ttype\tvalue\trefs_in_file\n')
        for x in sorted(loc):
            f.write('\t'.join(str(y).replace('\t', ' ') for y in x) + '\n')
more = []
out2 = []
w = out2.append
w('<!-- HUD local per file -->')
cnt = collections.Counter(x[0] for x in loc)
table(['HUD file', 'Local value keys'], [[k, n] for k, n in cnt.most_common()])
for fn in ('Controls/HUDAnnaControl.xaml', 'Controls/HUDSpeedometerControl.xaml', 'Controls/HUDMiniLeaderboardControl.xaml',
           'Controls/HUDProximityBlindspotControl.xaml', 'Controls/NotificationPopupControl.xaml', 'Scenes/Anthem/A_Telemetry.xaml',
           'Controls/HUDSkillControl.xaml'):
    w('**%s**' % fn)
    w('')
    table(['Line', 'Key', 'Type', 'Value', 'Refs in file'], [[x[1], '`%s`' % x[2], x[3], x[4], x[5]] for x in sorted(loc) if x[0] == fn])
open(os.path.join(HERE, 'tables_hud_local.md'), 'w', encoding='utf-8').write('\n'.join(out2))
print(len(loc), 'hud local keys')
