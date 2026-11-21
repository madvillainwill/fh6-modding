"""Analyse census.json -> analysis.json + tsv tables. python -I analyze.py <ui_root> <tsv_out_dir>"""
import collections
import json
import os
import re
import sys

UI = sys.argv[1]
TSV = sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
c = json.load(open(os.path.join(HERE, 'census.json')))
D, R = c['defs'], c['refs']

app = open(os.path.join(UI, 'App.xaml'), encoding='utf-8-sig').read()
app = re.sub(r'<!--.*?-->', '', app, flags=re.S)
MERGE = [s for s in re.findall(r'<ResourceDictionary\s+Source="([^"]+)"', app)]
ORDER = {s: i for i, s in enumerate(MERGE)}
ORDER['App.xaml'] = len(MERGE)  # App.xaml's own dictionary is searched before its merged ones (WPF rule)

HUD_FILES = set()
for f in c['files']:
    b = f.split('/')[-1]
    if (f.startswith('Controls/') and b not in ('TestControl.xaml', 'DVRControls.xaml', 'ControllerButtonControl.xaml')) \
            or f in ('Scenes/Anthem/A_Hud.xaml', 'Scenes/Anthem/A_NotificationLayer.xaml', 'Scenes/Anthem/A_Telemetry.xaml',
                     'Resources/Anthem/Shared_Hud.xaml', 'Resources/Anthem/Shared_CarLabel.xaml') \
            or b.startswith('AR_'):
        HUD_FILES.add(f)


def is_top_global(d):
    if d['file'] not in ORDER:
        return False
    if d['nested_in_resource']:
        return False
    p = d['parents']
    return bool(p) and p[-1] == 'ResourceDictionary' and sum(1 for x in p if x == 'ResourceDictionary') == 1


for i, d in enumerate(D):
    d['i'] = i
    d['global'] = is_top_global(d)

# global defs per key, ordered by merge order (winner = last merged; App.xaml own dict highest)
gdefs = collections.defaultdict(list)
for d in D:
    if d['global']:
        gdefs[d['key']].append(d)
for k in gdefs:
    gdefs[k].sort(key=lambda d: (ORDER[d['file']], d['line']))
winner = {k: v[-1] for k, v in gdefs.items()}
# Within one dictionary a duplicate key is an error in WPF; record them separately
# local defs per (file,key), excluding global
ldefs = collections.defaultdict(list)
for d in D:
    if not d['global']:
        ldefs[(d['file'], d['key'])].append(d)


def resolve(ref):
    loc = ldefs.get((ref['file'], ref['key']))
    if loc:
        return loc[0]['i']
    w = winner.get(ref['key'])
    return w['i'] if w else None


res_sites = collections.defaultdict(list)  # def idx -> site idxs
unresolved = collections.Counter()
for si, r in enumerate(R):
    di = resolve(r)
    r['res'] = di
    if di is None:
        unresolved[r['key']] += 1
    else:
        res_sites[di].append(si)

sys.setrecursionlimit(100000)
memo = {}


def reach(di, stack=()):
    if di in memo:
        return memo[di]
    if di in stack:
        return frozenset()
    s = set(res_sites.get(di, ()))
    for si in list(s):
        o = R[si]['owner']
        if o is not None and o != di:
            s |= reach(o, stack + (di,))
    fs = frozenset(s)
    memo[di] = fs
    return fs


def val(d):
    a = d['attrs']
    t = d['type']
    if d.get('inner'):
        v = d['inner']
    elif 'Color' in a and t in ('ColorAlias', 'SolidColorBrush'):
        v = a['Color']
        if 'Opacity' in a:
            v += ' op=' + a['Opacity']
    elif t == 'OffsetKeyTime':
        v = 'KeyTime=%s Offset=%s' % (a.get('KeyTime'), a.get('Offset'))
    elif t in ('Margin', 'CornerRadiusAlias'):
        v = ' '.join('%s=%s' % (k, x) for k, x in a.items() if k != 'x:Key')
    elif t.startswith('FZMaterialPreset'):
        v = ' '.join('%s=%s' % (k, x) for k, x in a.items() if k != 'x:Key')
    elif t == 'Style':
        v = 'TargetType=%s%s' % (a.get('TargetType'), (' BasedOn=' + a['BasedOn']) if 'BasedOn' in a else '')
    else:
        v = ' '.join('%s=%s' % (k, x) for k, x in a.items() if k != 'x:Key')
    v = re.sub(r'\s+', ' ', v or '')
    return v


def final_color(d, seen=()):
    """follow ColorAlias / {StaticResource} chains to a literal"""
    v = val(d)
    m = re.match(r'\{StaticResource\s+([^}\s]+)\}', v)
    if m and m.group(1) not in seen:
        w = winner.get(m.group(1))
        if w:
            return final_color(w, seen + (m.group(1),))
    return v


VALUE_TYPES = {'Double', 'Thickness', 'CornerRadius', 'Color', 'ColorAlias', 'SolidColorBrush', 'LinearGradientBrush',
               'Duration', 'KeyTime', 'OffsetKeyTime', 'TimeSpan', 'GridLength', 'Int32', 'Boolean', 'Size', 'Margin',
               'CornerRadiusAlias', 'Visibility', 'DropShadowEffect', 'OutlineEffect', 'TintEffect', 'FontFamily',
               'TextAlignment', 'HorizontalAlignment', 'VerticalAlignment', 'Dock', 'String', 'KeySpline'}

rows = []
for d in D:
    if not d['global']:
        continue
    rs = reach(d['i'])
    direct = res_sites.get(d['i'], [])
    tfiles = {R[s]['file'] for s in rs}
    row = dict(key=d['key'], type=d['type'], value=val(d), file=d['file'], line=d['line'],
               direct=len(direct), direct_files=len({R[s]['file'] for s in direct}),
               static=sum(1 for s in direct if R[s]['kind'] == 'StaticResource'),
               dynamic=sum(1 for s in direct if R[s]['kind'] == 'DynamicResource'),
               based_on=sum(1 for s in direct if R[s]['based_on']),
               trans=len(rs), trans_files=len(tfiles), hud_files=len(tfiles & HUD_FILES),
               hud_direct=sum(1 for s in direct if R[s]['file'] in HUD_FILES),
               final=final_color(d) if d['type'] in ('ColorAlias', 'SolidColorBrush', 'Color') else '',
               shadowed=len(gdefs[d['key']]) > 1 and winner[d['key']] is not d,
               value_type=d['type'] in VALUE_TYPES or d['type'].startswith('FZMaterialPreset'),
               body_refs=d['body_refs'])
    rows.append(row)

# all refs counts per key regardless of resolution (for keys used in files)
refcount_key = collections.Counter(r['key'] for r in R)

dups = {k: [(d['file'], d['line'], val(d)) for d in v] for k, v in gdefs.items() if len(v) > 1}
local_shadow = collections.defaultdict(list)
for (f, k), v in ldefs.items():
    if k in winner:
        local_shadow[k].append((f, v[0]['line'], val(v[0]), val(winner[k])))

# theme files (not merged): keys and value diff vs Default
themes = {}
for t in ('Deuteranopia', 'HighContrast', 'Protanopia', 'Tritanopia'):
    fn = 'Resources/Anthem/Global_Theme_%s.xaml' % t
    tk = {d['key']: val(d) for d in D if d['file'] == fn and not d['nested_in_resource']}
    dk = {d['key']: val(d) for d in D if d['file'] == 'Resources/Anthem/Global_Theme_Default.xaml' and not d['nested_in_resource']}
    themes[t] = dict(keys=len(tk), default_keys=len(dk), only_default=sorted(set(dk) - set(tk)), only_theme=sorted(set(tk) - set(dk)),
                     changed=sorted(k for k in tk if k in dk and tk[k] != dk[k]))

dyn = collections.Counter(r['key'] for r in R if r['kind'] == 'DynamicResource')
dyn_files = collections.defaultdict(set)
for r in R:
    if r['kind'] == 'DynamicResource':
        dyn_files[r['key']].add(r['file'])

per_file = collections.defaultdict(collections.Counter)
for d in D:
    if d['global']:
        per_file[d['file']][d['type']] += 1

out = dict(merge=MERGE, hud_files=sorted(HUD_FILES), rows=rows, dups=dups, local_shadow=local_shadow,
           themes=themes, unresolved=unresolved.most_common(), dyn={k: [n, sorted(dyn_files[k])] for k, n in dyn.items()},
           per_file={f: dict(v) for f, v in per_file.items()},
           totals=dict(defs=len(D), refs=len(R), global_defs=sum(1 for d in D if d['global']),
                       nested=sum(1 for d in D if d['nested_in_resource']),
                       local_defs=sum(1 for d in D if not d['global']),
                       resolved=sum(1 for r in R if r['res'] is not None),
                       unresolved_sites=sum(unresolved.values()), unresolved_keys=len(unresolved),
                       global_unref=sum(1 for r in rows if r['direct'] == 0),
                       global_unref_by_type=collections.Counter(r['type'] for r in rows if r['direct'] == 0).most_common()))
json.dump(out, open(os.path.join(HERE, 'analysis.json'), 'w'), indent=0)

os.makedirs(TSV, exist_ok=True)
cols = ['key', 'type', 'value', 'final', 'file', 'line', 'direct', 'direct_files', 'dynamic', 'based_on', 'trans', 'trans_files', 'hud_direct', 'hud_files', 'shadowed']
with open(os.path.join(TSV, 'global-knobs-all.tsv'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\t'.join(cols) + '\n')
    for r in sorted(rows, key=lambda r: (-r['trans_files'], -r['trans'], r['key'])):
        f.write('\t'.join(str(r[c_]).replace('\t', ' ') for c_ in cols) + '\n')
print(out['totals'])
print('dups', len(dups), 'local_shadow', len(local_shadow), 'unresolved keys', len(unresolved))
