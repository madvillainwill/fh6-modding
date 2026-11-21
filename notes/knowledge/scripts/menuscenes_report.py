"""Per-scene reference tables for menu-scenes.md, from the output of menuscenes.py.

python -I menuscenes_report.py <out_dir>      (reads <out_dir>/menuscenes.json, writes <out_dir>/menu-scenes-generated.md)
"""
import json
import os
import re
import sys
from collections import OrderedDict, defaultdict

OUT = sys.argv[1]
J = json.load(open(os.path.join(OUT, 'menuscenes.json'), encoding='utf-8'))
S = J['scenes']
TEMPLATE_TAGS = {'Style', 'DataTemplate', 'ControlTemplate', 'ItemsPanelTemplate', 'HierarchicalDataTemplate'}
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Dim', 'VCCC-DarkMode-Glass', 'VCCC-DarkMode-Glass-Light',
          'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase', 'VCCC-DarkMode-Mono', 'VCCC-DarkMode-Neon',
          'VCCC-DarkMode-Silver', 'VCCC-DarkMode-Tint', 'VCCC-DarkMode-Tint60', 'VCCC-DarkMode-Tint75',
          'VCCC-DarkMode-Tint85']
LIVE_THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']


def short(f):
    return f.replace('Resources/Anthem/', '').replace('Scenes/Anthem/', '').replace('.xaml', '')


def lines(ls, n=8):
    ls = sorted(set(ls))
    s = ', '.join('L%d' % x for x in ls[:n])
    return s + (' (+%d)' % (len(ls) - n) if len(ls) > n else '')


def theme_name(m):
    return m.replace('VCCC-DarkMode-', '').replace('VCCC-DarkMode', 'DarkMode')


MINIMAPS = ['VCCC-Minimap', 'VCCC-Minimap-CarSprite', 'VCCC-Minimap-Classic', 'VCCC-Minimap-Hidden',
            'VCCC-Minimap-NaviLink', 'VCCC-Minimap-NorthUp', 'VCCC-Minimap-Silver', 'VCCC-Minimap-Yesterday']


def describe_overrides(res):
    """res = list of {mods, identical_to_stock, add, rem, vccc} (one entry per distinct copy)."""
    parts = []
    theme_versions = []
    other = []
    for r in res:
        mods = [m.rsplit(' (', 1)[0] for m in r['mods']]
        kinds = sorted(set(m.rsplit(' (', 1)[1].rstrip(')') for m in r['mods']))
        tm = [m for m in mods if m in THEMES]
        om = [m for m in r['mods'] if m.rsplit(' (', 1)[0] not in THEMES]
        diff = 'same as stock' if r['identical_to_stock'] else '+%d/-%d lines' % (r['add'], r['rem'])
        if tm:
            theme_versions.append((tm, diff, r.get('vccc', [])))
        if om:
            other.append((om, diff, r.get('vccc', [])))
    if theme_versions:
        n = sum(len(t[0]) for t in theme_versions)
        if len(theme_versions) == 1:
            t = theme_versions[0]
            parts.append('%d theme folders, one version (%s%s)' % (n, t[1], ('; adds ' + ', '.join('`%s`' % k for k in t[2][:6]) + (' +%d' % (len(t[2]) - 6) if len(t[2]) > 6 else '')) if t[2] else ''))
        else:
            vs = []
            for tm, diff, vk in sorted(theme_versions, key=lambda t: -len(t[0])):
                vs.append('%s: %s' % ('/'.join(theme_name(m) for m in tm), diff))
            parts.append('%d theme folders, %d versions (%s)' % (n, len(theme_versions), '; '.join(vs)))
    for om, diff, vk in other:
        mm = [m for m in om if m.rsplit(' (', 1)[0] in MINIMAPS]
        if len(mm) > 1:
            om = ['%d VCCC-Minimap builds (%s)' % (len(mm), mm[0].rsplit(' (', 1)[1].rstrip(')'))] +                  [m for m in om if m not in mm]
        parts.append('%s (%s%s)' % (', '.join(om), diff, ('; adds ' + ', '.join('`%s`' % k for k in vk[:4])) if vk else ''))
    return '; '.join(parts)


def page_style(v):
    """'{StaticResource X}' or '{StaticResource X} (property element Lnn)' -> '`X`' plus the note."""
    if not v:
        return 'none in markup (set in code or by the root type, inferred)'
    v = re.sub(r'[{}]|StaticResource ', '', v).strip()
    key, _, rest = v.partition(' ')
    return '`%s`%s' % (key, (' ' + rest) if rest else '')


def scope_group(b, scene_file):
    sc = b['scope']
    rel = b['relsrc']
    if b['element']:
        return 'element'
    if rel in ('Self', 'TemplatedParent', 'Mode=Self', 'Mode=TemplatedParent') or rel.startswith('Ancestor:ListBoxItem') \
            or rel.startswith('Ancestor:') and rel != 'Ancestor:Page':
        return 'control'
    if b['kind'] == 'TemplateBinding':
        return 'control'
    if b['source']:
        return 'source'
    return sc


out = []
w = out.append
for sc, i in S.items():
    f = i['file']
    w('### %s' % sc)
    w('')
    root = '`<%s>`' % i['root']
    w('`%s`, %d lines. Root %s, `x:Class` `%s`, page style %s.' % (
        f, i['lines'], root, i['x_class'] or '-', page_style(i['root_style'])))
    ov = i['overrides'].get(f)
    w('')
    w('Scene file shipped by mods: %s.' % (describe_overrides(ov) if ov else 'none'))
    # dictionaries in the closure overridden
    dicts = [(df, r) for df, r in i['overrides'].items() if df != f and not short(df).startswith('Global_')]
    gl = [short(df) for df in i['overrides'] if short(df).startswith('Global_')]
    if gl:
        w('Global dictionaries in its template closure that mods replace (see "Mod files that replace menu files"): %s.' % ', '.join('`%s`' % g for g in gl))
    if dicts:
        w('Dictionaries this scene pulls templates from that mods replace: %s.' % '; '.join(
            '`%s` (%s)' % (short(df), describe_overrides(r)) for df, r in dicts))
    w('')

    # templates and styles used directly
    rows = []
    for k, e in i['refs'].items():
        if not e['defs']:
            continue
        df, dl, dt = e['defs'][0]
        if dt not in TEMPLATE_TAGS and not dt.endswith('TemplateSelector'):
            continue
        if df == f:
            continue
        size = ''
        for c in i['closure']:
            if c[0] == df and c[1] == dl:
                size = ('%s x %s' % (c[6] or '-', c[7] or '-')) if (c[6] or c[7]) else ''
        attrs = sorted(set(u[1] for u in e['uses']))
        alt = (' (also %s)' % ', '.join('%s:%d' % (short(d[0]), d[1]) for d in e['defs'][1:3])) if len(e['defs']) > 1 else ''
        rows.append((df, dl, k, dt, size, ', '.join(attrs), lines([u[0] for u in e['uses']], 6), alt))
    if rows:
        w('Templates and styles from shared dictionaries (winner first; size = Width x Height on the template, its setters or its first child):')
        w('')
        w('| Key | Kind | Defined at | Size | Set as | Used at |')
        w('|---|---|---|---|---|---|')
        for df, dl, k, dt, size, attrs, ul, alt in sorted(rows):
            w('| `%s` | %s | `%s:%d`%s | %s | %s | %s |' % (k, dt, short(df), dl, alt, size, attrs, ul))
        w('')
    # local templates
    loc = [x for x in i['local_keys'] if x[1] in TEMPLATE_TAGS or x[1].endswith('TemplateSelector')]
    other_loc = [x for x in i['local_keys'] if x not in loc]
    if loc:
        w('Local templates and styles (%d): %s.' % (len(loc), ', '.join(
            '`%s` (%s L%d-%d%s)' % (x[0], x[1], x[2], x[3], (', %s x %s' % (x[4] or '-', x[5] or '-')) if (x[4] or x[5]) else '')
            for x in loc)))
        w('')
    if other_loc:
        kinds = defaultdict(int)
        for x in other_loc:
            kinds[x[1]] += 1
        w('Other local resources (%d): %s.' % (len(other_loc), ', '.join('%s %d' % kv for kv in sorted(kinds.items(), key=lambda kv: -kv[1]))))
        w('')
    # implicit styles
    if i['implicit_styles']:
        w('Element types with an implicit (keyless) style: %s.' % ', '.join(
            '`%s` (%s)' % (t, ', '.join('%s:%d' % (short(a), b) for a, b in v)) for t, v in i['implicit_styles'].items()))
        w('')

    # bindings in the scene file
    own = [b for b in i['bindings'] if b['file'] == f]
    groups = OrderedDict()
    for b in own:
        g = scope_group(b, f)
        p = (b['prefix'] + '.' if b['prefix'] else '') + (b['path'] or '.')
        if b['prefix'][:1] in '#[' and b['prefix'] and g not in ('element', 'control', 'source'):
            g = 'DataContext `%s` (%s)' % (b['prefix'], 'bound to a named element' if b['prefix'][0] == '#' else 'relative source')
            p = b['path'] or '.'
        groups.setdefault(g, defaultdict(list))[p].append(b['line'])
    if own:
        w('Data paths bound in the scene file (%d bindings; DataContext prefixes joined with "."):' % len(own))
        w('')
        order = sorted(groups.keys(), key=lambda g: (g not in ('page',), g in ('element', 'control', 'source'), g))
        for g in order:
            ps = groups[g]
            if g == 'element':
                label = 'element-to-element (`ElementName`)'
                items = defaultdict(list)
                for b in own:
                    if b['element']:
                        items['%s.%s' % (b['element'], b['path'] or '.')].append(b['line'])
                ps = items
            elif g == 'control':
                label = 'control state (`Self`, `TemplatedParent`, ancestor controls, `TemplateBinding`)'
            elif g == 'source':
                label = 'explicit `Source`'
                items = defaultdict(list)
                for b in own:
                    if b['source']:
                        items['%s : %s' % (b['source'], b['path'] or '.')].append(b['line'])
                ps = items
            elif g == 'page':
                label = 'page (the scene object or its DataContext; includes `AncestorType=Page`)'
            else:
                label = g
            w('- %s: %s' % (label, ', '.join('`%s` %s' % (p, lines(ls, 3)) for p, ls in sorted(ps.items()))))
        w('')

    # paths inside directly used shared templates
    tpl_paths = OrderedDict()
    for b in i['bindings']:
        if b['file'] == f:
            continue
        m = re.match(r'(\w+) (\S+)', b['scope'])
        if not m:
            continue
        key = m.group(2)
        if key not in i['refs']:
            continue
        if scope_group(b, f) in ('control', 'element', 'source'):
            continue
        p = (b['prefix'] + '.' if b['prefix'] else '') + (b['path'] or '.')
        tpl_paths.setdefault((key, b['file']), defaultdict(list))[p].append(b['line'])
    if tpl_paths:
        w('Data paths inside the shared templates and styles above (relative to the element or item they are applied to):')
        w('')
        for (key, df), ps in tpl_paths.items():
            w('- `%s` (`%s`): %s' % (key, short(df), ', '.join('`%s` %s' % (p, lines(ls, 2)) for p, ls in sorted(ps.items()))))
        w('')

    # textures and videos
    tx = [t for t in i.get('textures', []) if t[7] == 'scene']
    if tx:
        g = OrderedDict()
        for t in tx:
            st = '' if t[6] is None else (' (%s)' % t[6] if isinstance(t[6], str) else ('' if t[6] else ' (NOT SHIPPED)'))
            g.setdefault(t[5] + st, []).append(t[2])
        w('Textures and videos named in the scene file (%d references, %d files): %s.' % (len(tx), len(g), ', '.join(
            '`%s` %s' % (k, lines(v, 3)) for k, v in g.items())))
        w('')
    shared_tx = OrderedDict()
    for t in i.get('textures', []):
        if t[7] != 'scene' and '/Shared_' in t[1]:
            shared_tx.setdefault(t[5], set()).add('%s:%d' % (short(t[1]), t[2]))
    if shared_tx:
        w('Textures named inside its shared templates (`Shared_*` only; %d files): %s.' % (len(shared_tx), ', '.join(
            '`%s` (%s)' % (k, ', '.join(sorted(v)[:2]) + (' +%d' % (len(v) - 2) if len(v) > 2 else '')) for k, v in shared_tx.items())))
        w('')

    # names
    names = i['names']
    if names:
        parts = [n for n in names if n[0].startswith('PART_')]
        rest = [n for n in names if not n[0].startswith('PART_')]
        w('Named elements (%d; `PART_` names are looked up by code, inferred from the WPF convention): %s.' % (
            len(names), ', '.join('`%s` (%s L%d)' % (n[0], n[1], n[2]) for n in parts + rest)))
        w('')
    vs = i['visual_states']
    if vs:
        g = OrderedDict()
        cur = None
        for v in vs:
            if v[0] == 'group':
                cur = '%s (L%d)' % (v[1] or '(unnamed)', v[2])
                g[cur] = []
            else:
                g.setdefault(cur or '(no group)', []).append('%s L%d' % (v[1] or '(unnamed)', v[2]))
        w('Visual states: %s.' % '; '.join('%s: %s' % (k, ', '.join(v)) for k, v in g.items()))
        w('')
    if i['storyboards']:
        w('Keyed storyboards: %s.' % ', '.join('`%s` L%d' % tuple(s) for s in i['storyboards']))
        w('')
    if i['events']:
        w('Routed events used by triggers: %s.' % ', '.join('`%s`' % e for e in i['events']))
        w('')

open(os.path.join(OUT, 'menu-scenes-generated.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print(len(out), 'lines')

# ---------------------------------------------------------------- shared tables
def write(name, lines_):
    open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines_) + '\n')


# 1. every file in any menu scene's closure that a mod replaces
out2 = []
allov = OrderedDict()
for sc, i in S.items():
    for f, r in i['overrides'].items():
        allov.setdefault(f, (r, set()))[1].add(sc)
out2.append('| File | Menu scenes (of the %d mapped) that use it | Shipped by |' % len(S))
out2.append('|---|---|---|')
for f, (r, scs) in sorted(allov.items(), key=lambda kv: (not kv[0].startswith('Resources/Anthem/Global_'), kv[0])):
    out2.append('| `%s` | %d | %s |' % (f, len(scs), describe_overrides(r)))
write('menu-scenes-overrides-table.md', out2)

# 2. DataType templates (menu-relevant dictionaries)
out3 = ['| Data type | Defined at | Inside | Size | Data paths it binds |', '|---|---|---|---|---|']
for r in J['datatype_templates']:
    f, l, e, dt, owner, ww, hh, paths = r
    if 'Spatial' in f or 'Tombola' in f or 'PostRace' in f:
        continue
    size = ('%s x %s' % (ww or '-', hh or '-')) if (ww or hh) else ''
    out3.append('| `%s` | `%s:%s-%s` | %s | %s | %s |' % (dt, short(f), l, e, ('`%s`' % owner) if owner else '-', size,
                                                      ', '.join('`%s`' % p for p in paths.split()) if paths else '-'))
write('menu-scenes-datatypes.md', out3)

# 3. dictionary usage
out4 = ['| Dictionary | Keys (dictionary level) | Keys referenced by a scene or control | Scenes and controls referencing it | Most frequent users (keys used) |',
        '|---|---|---|---|---|']
by_dict = defaultdict(list)
for k, v in J['dict_keys'].items():
    by_dict[v[0]].append(k)
for d in sorted(by_dict):
    ks = by_dict[d]
    used = [k for k in ks if J['users'].get(k)]
    cnt = defaultdict(int)
    for k in ks:
        for u in J['users'].get(k, []):
            cnt[u] += 1
    top = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:8]
    out4.append('| `%s` | %d | %d | %d | %s |' % (d, len(ks), len(used), len(cnt), ', '.join('%s (%d)' % t for t in top)))
write('menu-scenes-dictusage.md', out4)
