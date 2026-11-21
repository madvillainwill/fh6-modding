"""Data map of the menu scenes (stock UI): templates, bindings, named parts, visual states, mod overrides.

python -I menuscenes.py <ui_root> <mods_root> <out_dir> [<media>]

<ui_root>  = extracted media/UI.zip (work/stock/UI)
<mods_root> = the project's mods/ folder (loose mediapc/UI/... files and mediapc/UI.zip archives)
<out_dir>  = scratch folder; writes menuscenes.json, menu-scenes-bindings.tsv, menu-scenes-elements.tsv,
             menu-scenes-templates.tsv, menu-scenes-overrides.tsv, menu-scenes-textures.tsv,
             menu-scenes-themediff.tsv, menu-scenes-datatype-templates.tsv, menu-scenes-users.tsv
<media>    = optional, <game>/Content/media (read only): checks that each texture/video path is shipped

Tolerant tokenizer (some stock XAML is not strict XML). Comments are blanked with offsets kept, so line numbers
match the files. Nothing is written outside <out_dir>.
"""
import difflib
import hashlib
import json
import os
import re
import sys
import zipfile
from collections import defaultdict, OrderedDict

UI, MODS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
MEDIA = sys.argv[4] if len(sys.argv) > 4 else None   # <game>/Content/media, read only (texture/video lookup)
os.makedirs(OUT, exist_ok=True)

SCENES = OrderedDict([
    ('Car select and garage', ['A_CarSelect', 'A_CarFilter', 'A_CarSelectCarInfoLabel', 'A_InWorldCarSelect',
                               'A_InWorldCarSelectConfirm', 'A_CarDetails', 'A_GarageMenu', 'A_GarageOptions',
                               'A_GarageInfo', 'A_ViewGarage', 'A_GarageDisplayCars', 'A_ViewCar', 'A_TuningOptions',
                               'A_PopupCarAction']),
    ('Pause menu', ['A_PauseMenu', 'A_PauseMenuInitialDrive', 'A_PauseMenuEmptyScene']),
    ('Options and settings', ['A_OptionsMenu', 'A_HUDOptions', 'A_VideoOptions', 'A_InputOptions', 'A_SettingsPopup',
                              'A_OptionsPopup', 'A_OptionPreviewPopup', 'A_PopupPCVideoOptions',
                              'A_PopupPCVideoSafetyNet', 'A_StateflowOptionMenu', 'A_FileOptions']),
    ('Creative Hub and designs', ['A_UserContentShowroom', 'A_LoadSaveLivery', 'A_LiveryVinylSelect',
                                  'A_DesignSearch', 'A_RecommendedDesigns', 'A_LoadSavePhoto', 'A_LoadSaveTuning',
                                  'A_LiveryModeSelect', 'A_LiveryLayerSelect']),
    ('Loading', ['Loading']),
    ('Start screen', ['A_Splash']),
    ('Photo mode', ['A_PhotoMode', 'A_PhotoViewer', 'A_PhotoAnalysis']),
    ('Map screen', ['A_Map']),
])

COMMENT = re.compile(r'<!--.*?-->', re.S)
TAG = re.compile(r'<(/?)([A-Za-z_][\w.:-]*)((?:\s+[\w.:-]+\s*=\s*(?:"[^"]*"|\'[^\']*\'))*)\s*(/?)>', re.S)
ATTR = re.compile(r'([\w.:-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')')
REF = re.compile(r'\{(StaticResource|DynamicResource)\s+(?:ResourceKey\s*=\s*)?([^}\s,]+)')
BIND_START = re.compile(r'\{(Binding|TemplateBinding|DynamicDataBinding|HUDDataBinding)\b')
TEMPLATE_TAGS = {'Style', 'DataTemplate', 'ControlTemplate', 'ItemsPanelTemplate', 'HierarchicalDataTemplate'}


def local(n):
    return n.split(':')[-1]


class Node:
    __slots__ = ('i', 'tag', 'ltag', 'attrs', 'line', 'end', 'parent', 'kids', 'file', 'off')

    def __init__(self, i, tag, attrs, line, parent, file, off):
        self.i, self.tag, self.ltag, self.attrs, self.line = i, tag, local(tag), attrs, line
        self.end, self.parent, self.kids, self.file, self.off = line, parent, [], file, off

    def a(self, name, default=None):
        for k, (v, _) in self.attrs.items():
            if k == name:
                return v
        return default

    def key(self):
        return self.a('x:Key')

    def name(self):
        return self.a('x:Name') or self.a('Name')


def blank(t):
    return COMMENT.sub(lambda m: re.sub(r'[^\n]', ' ', m.group(0)), t)


def parse(path, rel):
    raw = open(path, 'rb').read().decode('utf-8-sig', 'replace')
    t = blank(raw)
    starts = [0] + [m.end() for m in re.finditer('\n', t)]

    def line_of(off):
        lo, hi = 0, len(starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if starts[mid] <= off:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    nodes, stack = [], []
    for m in TAG.finditer(t):
        close, name, attrs, selfc = m.group(1), m.group(2), m.group(3), m.group(4)
        if close:
            # pop to the matching open tag
            for j in range(len(stack) - 1, -1, -1):
                if stack[j].tag == name:
                    for n in stack[j:]:
                        n.end = line_of(m.start())
                    del stack[j:]
                    break
            continue
        ad = OrderedDict()
        base = m.start(3)
        for am in ATTR.finditer(attrs):
            v = am.group(2) if am.group(2) is not None else am.group(3)
            ad[am.group(1)] = (v, line_of(base + am.start()))
        n = Node(len(nodes), name, ad, line_of(m.start()), stack[-1] if stack else None, rel, m.start())
        if n.parent:
            n.parent.kids.append(n)
        nodes.append(n)
        if not selfc:
            stack.append(n)
        else:
            n.end = n.line
    for n in stack:
        n.end = len(starts)
    return nodes, raw


def ext_spans(v, start_re):
    """Balanced {...} markup extensions in an attribute value."""
    out = []
    for m in start_re.finditer(v):
        d, i = 0, m.start()
        while i < len(v):
            if v[i] == '{':
                d += 1
            elif v[i] == '}':
                d -= 1
                if d == 0:
                    break
            i += 1
        out.append((m.group(1), v[m.start():i + 1]))
    return out


def split_top(s):
    parts, d, cur = [], 0, ''
    for ch in s:
        if ch == '{':
            d += 1
        elif ch == '}':
            d -= 1
        if ch == ',' and d == 0:
            parts.append(cur.strip())
            cur = ''
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def parse_binding(kind, s):
    inner = s[1:-1][len(kind):].strip()
    b = {'kind': kind, 'path': '', 'element': '', 'relsrc': '', 'converter': '', 'source': ''}
    for i, p in enumerate(split_top(inner)):
        if '=' in p and not p.startswith('{') and re.match(r'^[\w.]+\s*=', p):
            k, val = p.split('=', 1)
            k, val = k.strip(), val.strip()
            if k == 'Path':
                b['path'] = val
            elif k == 'ElementName':
                b['element'] = val
            elif k == 'RelativeSource':
                mm = re.search(r'AncestorType\s*=\s*\{?(?:x:Type\s+)?([\w:]+)', val)
                b['relsrc'] = ('Ancestor:' + local(mm.group(1))) if mm else re.sub(r'[{}]|RelativeSource', '', val).strip()
            elif k == 'Converter':
                mm = REF.search(val)
                b['converter'] = mm.group(2) if mm else re.sub(r'^\{|\}$', '', val).split()[0]
            elif k == 'Source':
                mm = REF.search(val)
                b['source'] = mm.group(2) if mm else val
        elif i == 0:
            b['path'] = p
    return b


# ---------------------------------------------------------------- load stock tree
files = {}
for d, _, fs in os.walk(UI):
    for f in fs:
        if f.lower().endswith('.xaml'):
            p = os.path.join(d, f)
            rel = os.path.relpath(p, UI).replace('\\', '/')
            files[rel] = parse(p, rel)

# merge order of App.xaml (later wins, inferred from WPF rules)
app_nodes, _ = files['App.xaml']
merge = [n.a('Source') for n in app_nodes if n.ltag == 'ResourceDictionary' and n.a('Source')]
merge_rank = {s: i for i, s in enumerate(merge)}
merge_rank['App.xaml'] = 1000      # an application's own keys win over its merged dictionaries
merge_rank['AnthemApp.xaml'] = 999

def is_top(n):
    """A dictionary-level resource (not one nested inside a template or an element's own Resources)."""
    p = n.parent
    if p is None or not (p.ltag == 'ResourceDictionary' or p.ltag.endswith('.Resources')):
        return False
    q = p.parent
    while q is not None:
        if q.ltag in TEMPLATE_TAGS or (q.ltag.endswith('.Resources') and not q.ltag.startswith('Application')):
            return False
        q = q.parent
    return True


global_keys = defaultdict(list)   # key -> [node]
implicit = defaultdict(list)      # target type (local name) -> [node]
for rel, (nodes, _) in files.items():
    if not (rel.startswith('Resources/') or rel in ('SystemResources.xaml', 'App.xaml', 'AnthemApp.xaml')):
        continue
    for n in nodes:
        if not is_top(n):
            continue
        k = n.key()
        if k:
            global_keys[k].append(n)
        elif n.ltag == 'Style' and n.a('TargetType'):
            tt = re.sub(r'[{}]|x:Type', '', n.a('TargetType')).strip()
            implicit[local(tt)].append(n)


def resolve_global(k):
    """Definitions of a global key, winner first: App.xaml, then the last merged dictionary; dictionaries the
    application does not merge (colour-blind themes, swapped in by code, inferred) come last."""
    ns = global_keys.get(k, [])
    return sorted(ns, key=lambda n: -merge_rank.get(n.file, -1))


def subtree(n):
    st = [n]
    while st:
        x = st.pop()
        yield x
        st.extend(reversed(x.kids))


def refs_in(n):
    for x in subtree(n):
        for an, (v, ln) in x.attrs.items():
            for m in REF.finditer(v):
                yield m.group(2), an, x, ln
        if x.ltag in ('StaticResource', 'DynamicResource', 'StaticResourceExtension') and x.a('ResourceKey'):
            yield x.a('ResourceKey'), 'element', x, x.line


def enclosing_template(x, stop=None):
    p = x.parent
    while p is not None and p is not stop:
        if p.ltag in TEMPLATE_TAGS:
            return p
        p = p.parent
    return None


def owner_of_template(tpl):
    """For an inline template: the element that owns it (through a property element or a Setter)."""
    p = tpl.parent
    while p is not None:
        if '.' in p.ltag:              # property element like ListBox.ItemTemplate
            prop = p.ltag.split('.', 1)[1]
            owner = p.parent
            return owner, prop
        if p.ltag == 'Setter':
            return p, p.a('Property') or '?'
        if p.ltag in TEMPLATE_TAGS or p.key():
            return p, '?'
        p = p.parent
    return None, '?'


def describe(n):
    nm = n.name()
    return '%s%s L%d' % (n.ltag, ('#' + nm) if nm else '', n.line)


def scope_of(x, top):
    """Human description of what a binding on node x is relative to."""
    chain = []
    p = x
    while p is not None and p is not top:
        if p.ltag in TEMPLATE_TAGS and p is not x:
            k = p.key()
            if k:
                chain.append('%s %s' % (p.ltag, k))
                break
            owner, prop = owner_of_template(p)
            if owner is not None:
                src = ''
                isrc = owner.a('ItemsSource') if owner.ltag != 'Setter' else None
                if isrc:
                    bs = ext_spans(isrc, BIND_START)
                    if bs:
                        src = ' items of ' + (parse_binding(*bs[0])['path'] or '.')
                chain.append('%s in %s%s' % (prop, describe(owner), src))
                p = owner
                continue
        p = p.parent
    return ' < '.join(chain) if chain else 'page'


def dc_prefix(x, top):
    pre = []
    p = x.parent
    while p is not None and p is not top:
        if p.ltag in TEMPLATE_TAGS:
            break
        dc = p.a('DataContext')
        if dc:
            bs = ext_spans(dc, BIND_START)
            if bs:
                b = parse_binding(*bs[0])
                if b['element']:
                    pre.append('#%s.%s' % (b['element'], b['path'] or '.'))
                    break
                if b['relsrc'] and b['relsrc'] not in ('Self', 'Mode=Self'):
                    pre.append('[%s].%s' % (b['relsrc'], b['path'] or '.'))
                    break
                if not b['relsrc'] and b['path']:
                    pre.append(b['path'])
        p = p.parent
    return '.'.join(reversed(pre))


def bindings_in(n, top):
    for x in subtree(n):
        for an, (v, ln) in x.attrs.items():
            for kind, s in ext_spans(v, BIND_START):
                b = parse_binding(kind, s)
                b.update(attr=an, el=x.ltag, line=ln, file=x.file, scope=scope_of(x, top),
                         prefix=dc_prefix(x, top) if an != 'DataContext' else dc_prefix(x.parent, top) if x.parent else '')
                yield b
        if x.ltag == 'Binding':
            b = {'kind': 'Binding', 'path': x.a('Path', ''), 'element': x.a('ElementName', ''), 'relsrc': '',
                 'converter': '', 'source': '', 'attr': 'element', 'el': x.parent.ltag if x.parent else '',
                 'line': x.line, 'file': x.file, 'scope': scope_of(x, top), 'prefix': dc_prefix(x, top)}
            yield b


def size_of(n):
    """Width/Height of a template or style: on the node, a Setter, or the template's first visual child."""
    w, h = n.a('Width'), n.a('Height')
    if n.ltag == 'Style':
        for s in n.kids:
            if s.ltag == 'Setter':
                if s.a('Property') == 'Width':
                    w = s.a('Value')
                elif s.a('Property') == 'Height':
                    h = s.a('Value')
    if n.ltag in ('DataTemplate', 'ControlTemplate', 'ItemsPanelTemplate') and not (w or h):
        for c in n.kids:
            if '.' not in c.ltag:
                w, h = c.a('Width'), c.a('Height')
                if c.a('MinHeight') and not h:
                    h = 'min ' + c.a('MinHeight')
                break
    return w or '', h or ''


def is_templ(n):
    return n.ltag in TEMPLATE_TAGS or n.ltag.endswith('TemplateSelector')


# ---------------------------------------------------------------- mods: loose files and UI.zip entries
def sha(b):
    return hashlib.sha1(b).hexdigest()


stock_bytes = {}
for rel in files:
    stock_bytes[rel] = open(os.path.join(UI, rel), 'rb').read()

mod_copies = defaultdict(dict)   # rel -> {mod: bytes}
for mod in sorted(os.listdir(MODS)):
    base = os.path.join(MODS, mod, 'mediapc', 'UI')
    if os.path.isdir(base):
        for d, _, fs in os.walk(base):
            for f in fs:
                if f.lower().endswith('.xaml'):
                    p = os.path.join(d, f)
                    rel = os.path.relpath(p, base).replace('\\', '/')
                    # match stock case-insensitively
                    for sr in files:
                        if sr.lower() == rel.lower():
                            rel = sr
                            break
                    mod_copies[rel][mod + ' (loose)'] = open(p, 'rb').read()
    zp = os.path.join(MODS, mod, 'mediapc', 'UI.zip')
    if os.path.isfile(zp):
        try:
            with zipfile.ZipFile(zp) as z:
                for info in z.infolist():
                    rel = info.filename.replace('\\', '/')
                    if rel in stock_bytes:
                        b = z.read(info)
                        if sha(b) != sha(stock_bytes[rel]):
                            mod_copies[rel][mod + ' (UI.zip)'] = b
        except Exception as e:  # noqa
            print('zip read failed', zp, e, file=sys.stderr)


def diff_stats(a, b):
    al = a.decode('utf-8-sig', 'replace').splitlines()
    bl = b.decode('utf-8-sig', 'replace').splitlines()
    add = rem = 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, al, bl, autojunk=False).get_opcodes():
        if op in ('replace', 'delete'):
            rem += i2 - i1
        if op in ('replace', 'insert'):
            add += j2 - j1
    vk = sorted(set(re.findall(r'x:(?:Key|Name)="(VCCC_[^"]+)"', b.decode('utf-8', 'replace'))))
    return add, rem, vk


override_info = {}


def overrides(rel):
    if rel in override_info:
        return override_info[rel]
    res = []
    sb = stock_bytes.get(rel)
    groups = defaultdict(list)
    for mod, b in sorted(mod_copies.get(rel, {}).items()):
        groups[sha(b)].append(mod)
    for h, mods in groups.items():
        b = mod_copies[rel][mods[0]]
        if sb is not None and sha(b) == sha(sb):
            res.append({'mods': mods, 'identical_to_stock': True})
            continue
        add, rem, vk = diff_stats(sb, b) if sb is not None else (0, 0, [])
        res.append({'mods': mods, 'identical_to_stock': False, 'add': add, 'rem': rem, 'vccc': vk})
    override_info[rel] = res
    return res


# ---------------------------------------------------------------- texture and video references
TEX = re.compile(r'(/ForzaUI;component/|game:/[Mm]edia/UI/)([^"{} ]*?\.(?:png|bk2|tga|jpg|bmp))', re.I)
_zip_cache = {}
BACKSLASH = chr(92)


def zip_names(path):
    if path not in _zip_cache:
        try:
            with zipfile.ZipFile(path) as z:
                _zip_cache[path] = {n.lower().replace(BACKSLASH, '/') for n in z.namelist()}
        except Exception:  # noqa
            _zip_cache[path] = None
    return _zip_cache[path]


def resolve_tex(prefix, rest):
    """Map a XAML texture or video path to the shipped file. Returns (where, found)."""
    rest = rest.replace(BACKSLASH, '/')
    low = rest.lower()
    if low.endswith('.bk2'):
        name = low.split('videos/', 1)[-1] if 'videos/' in low else low
        where = 'media/UI/videos/' + name
        ok = None
        if MEDIA:
            ok = os.path.isfile(os.path.join(MEDIA, 'UI', 'videos', *name.split('/')))
        return where, ok
    parts = rest.split('/')
    if parts[0].lower() == 'media' and len(parts) > 1 and parts[1].lower() == 'ui':
        parts = parts[2:]
    if parts and parts[0].lower() == 'textures':
        parts = parts[1:]
    if not parts:
        return rest, None
    entry_base = None
    if parts[0].lower() == 'data_bound' and len(parts) > 2:
        zrel = 'textures/data_bound/%s.zip' % parts[1]
        entry_base = '/'.join(parts[2:])
    else:
        zrel = 'textures/%s.zip' % parts[0]
        entry_base = '/'.join(parts[1:])
    entry = re.sub(r'\.(png|tga|jpg|bmp)$', '.swatchbin', entry_base, flags=re.I)
    where = 'media/UI/%s : %s' % (zrel, entry)
    ok = None
    if MEDIA:
        names = zip_names(os.path.join(MEDIA, 'UI', *zrel.split('/')))
        ok = (entry.lower() in names) if names is not None else 'archive not shipped'
    return where, ok


def textures_in(n):
    for x in subtree(n):
        for an, (v, ln) in x.attrs.items():
            for m in TEX.finditer(v):
                yield m.group(1) + m.group(2), x.file, ln, x.ltag, an


# ---------------------------------------------------------------- per-scene analysis
out = OrderedDict()
bind_rows, el_rows, tpl_rows, ovr_rows, tex_rows = [], [], [], [], []
LAYOUT_ATTRS = ('Style', 'Template', 'ItemTemplate', 'ItemContainerStyle', 'ItemsPanel', 'ContentTemplate',
                'ItemTemplateSelector', 'ItemsSource', 'DataContext', 'Content', 'Width', 'Height', 'MinWidth',
                'MinHeight', 'MaxWidth', 'MaxHeight', 'Margin', 'HorizontalAlignment', 'VerticalAlignment',
                'Grid.Row', 'Grid.Column', 'Grid.RowSpan', 'Grid.ColumnSpan', 'Visibility', 'Opacity', 'Source',
                'Preset', 'Color', 'Text', 'Orientation', 'Canvas.Left', 'Canvas.Top')

for group, scenes in SCENES.items():
    for sc in scenes:
        rel = 'Scenes/Anthem/%s.xaml' % sc
        if rel not in files:
            print('missing', rel, file=sys.stderr)
            continue
        nodes, raw = files[rel]
        root = nodes[0]
        info = OrderedDict(group=group, file=rel, lines=len(raw.splitlines()), root=root.tag,
                           x_class=root.a('x:Class'), root_style=root.a('Style'))
        if not info['root_style']:
            for c in root.kids:
                if c.ltag.endswith('.Style'):
                    for e in c.kids:
                        if e.a('ResourceKey'):
                            info['root_style'] = '{StaticResource %s} (property element L%d)' % (e.a('ResourceKey'), e.line)
        # local resources
        local_keys = {}
        for n in nodes:
            if n.key():
                local_keys.setdefault(n.key(), n)
        info['local_keys'] = [(k, n.ltag, n.line, n.end) + size_of(n) for k, n in local_keys.items()]

        # references from the scene, resolved
        direct = OrderedDict()
        for k, an, x, ln in refs_in(root):
            if k in local_keys:
                d = local_keys[k]
                where = [(rel, d.line, d.ltag)]
            else:
                where = [(d.file, d.line, d.ltag) for d in resolve_global(k)]
            e = direct.setdefault(k, {'uses': [], 'defs': where})
            e['uses'].append((ln, an, x.ltag))
        info['refs'] = direct

        # closure through global templates/styles (and the local ones, which can reference globals)
        seen, queue, closure = set(), [], OrderedDict()
        for k in direct:
            ds = [local_keys[k]] if k in local_keys else resolve_global(k)
            for d in ds:
                queue.append((d, 0, None))
        # implicit styles for element types used in the scene
        types_used = defaultdict(int)
        for n in nodes:
            if '.' not in n.ltag:
                types_used[n.ltag] += 1
        imp = OrderedDict()
        for t, c in sorted(types_used.items()):
            if t in implicit:
                imp[t] = [(d.file, d.line) for d in implicit[t]]
                for d in implicit[t]:
                    queue.append((d, 0, 'implicit ' + t))
        info['implicit_styles'] = imp
        info['types_used'] = dict(types_used)
        while queue:
            d, depth, via = queue.pop(0)
            ident = (d.file, d.line)
            if ident in seen:
                continue
            seen.add(ident)
            if d.file != rel:
                closure[ident] = {'key': d.key() or ('(implicit %s)' % d.a('TargetType')), 'tag': d.ltag,
                                  'depth': depth, 'end': d.end, 'size': size_of(d)}
            if depth >= 8:
                continue
            for k, an, x, ln in refs_in(d):
                if d.file == rel and k in local_keys:
                    nd = [local_keys[k]]
                else:
                    nd = resolve_global(k)
                for n2 in nd:
                    if is_templ(n2) or n2.ltag in ('MappingConverter', 'MappingConverterEntry') or \
                            n2.ltag.endswith('Selector'):
                        queue.append((n2, depth + 1, None))
        info['closure'] = [(f, l, v['key'], v['tag'], v['depth'], v['end']) + v['size'] for (f, l), v in closure.items()]

        # bindings: scene + closure templates
        binds = list(bindings_in(root, None))
        for (f, l), v in closure.items():
            dn = next(n for n in files[f][0] if n.line == l and (n.key() == v['key'] or not n.key()))
            for b in bindings_in(dn, dn):
                b['scope'] = '%s %s > %s' % (v['tag'], v['key'], b['scope']) if b['scope'] != 'page' else \
                    '%s %s' % (v['tag'], v['key'])
                binds.append(b)
        info['bindings'] = binds
        texs = []
        for t, tf, tl, tel, tan in textures_in(root):
            pre, rest = (t.split('component/', 1) if 'component/' in t else ('', t.split(':/', 1)[1]))
            where, ok = resolve_tex(pre, rest)
            texs.append([t, tf, tl, tel, tan, where, ok, 'scene'])
        for (f, l), v in closure.items():
            dn = next(n for n in files[f][0] if n.line == l and (n.key() == v['key'] or not n.key()))
            for t, tf, tl, tel, tan in textures_in(dn):
                pre, rest = (t.split('component/', 1) if 'component/' in t else ('', t.split(':/', 1)[1]))
                where, ok = resolve_tex(pre, rest)
                texs.append([t, tf, tl, tel, tan, where, ok, '%s %s (depth %d)' % (v['tag'], v['key'], v['depth'])])
        info['textures'] = texs
        for t in texs:
            tex_rows.append([sc, t[1], str(t[2]), t[3], t[4], t[0], t[5], '' if t[6] is None else t[6] if isinstance(t[6], str) else ('yes' if t[6] else 'NO'), t[7]])
        for b in binds:
            bind_rows.append([sc, b['file'], str(b['line']), b['kind'], b['path'], b['prefix'], b['element'],
                              b['relsrc'], b['converter'], b['el'], b['attr'], b['scope']])

        # named parts, visual states, storyboards
        info['names'] = [(n.name(), n.ltag, n.line) for n in nodes if n.name()]
        vs = []
        for n in nodes:
            if n.ltag == 'VisualStateGroup':
                vs.append(('group', n.name() or '', n.line))
            elif n.ltag == 'VisualState':
                g = n.parent
                while g is not None and g.ltag != 'VisualStateGroup':
                    g = g.parent
                vs.append(('state', n.name() or '', n.line, g.name() if g is not None else ''))
        info['visual_states'] = vs
        info['storyboards'] = [(n.key(), n.line) for n in nodes if n.ltag == 'Storyboard' and n.key()]
        info['events'] = sorted(set((n.a('RoutedEvent') or '') for n in nodes if n.a('RoutedEvent')))

        # element rows (layout outline): every element outside resources with a layout attribute or a name
        def in_resources(n):
            p = n.parent
            while p is not None:
                if p.ltag.endswith('.Resources') or p.ltag == 'ResourceDictionary':
                    return True
                p = p.parent
            return False

        for n in nodes:
            if '.' in n.ltag:
                continue
            depth, p = 0, n.parent
            while p is not None:
                depth += 1
                p = p.parent
            attrs = ['%s=%s' % (k, v[0]) for k, v in n.attrs.items() if k in LAYOUT_ATTRS]
            if n.name() or attrs:
                el_rows.append([sc, str(n.line), str(depth), 'res' if in_resources(n) else 'tree', n.ltag,
                                n.name() or '', ' | '.join(attrs)])

        # overrides of the scene and of every file in the closure
        ofiles = [rel] + sorted(set(f for (f, l) in closure))
        info['overrides'] = OrderedDict((f, overrides(f)) for f in ofiles if mod_copies.get(f))
        for f, res in info['overrides'].items():
            for r in res:
                ovr_rows.append([sc, f, ', '.join(r['mods']), 'identical' if r['identical_to_stock'] else
                                 '+%d -%d' % (r['add'], r['rem']), ' '.join(r.get('vccc', []))])
        for (f, l), v in closure.items():
            tpl_rows.append([sc, f, str(l), str(v['end']), v['tag'], v['key'], str(v['depth']), v['size'][0], v['size'][1]])
        for k, n in local_keys.items():
            w, h = size_of(n)
            tpl_rows.append([sc, rel, str(n.line), str(n.end), n.ltag, k, 'local', w, h])
        out[sc] = info

# ---------------------------------------------------------------- theme hunks: DarkMode base vs stock, other themes vs base
def hunks(a_bytes, b_bytes):
    al = a_bytes.decode('utf-8-sig', 'replace').splitlines()
    bl = b_bytes.decode('utf-8-sig', 'replace').splitlines()
    res = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, al, bl, autojunk=False).get_opcodes():
        if op == 'equal':
            continue
        added = bl[j1:j2]
        note = ''
        for ln in added:
            m = re.search(r'<!--\s*(.*?)\s*-->', ln)
            if m and ('VCCC' in m.group(1) or 'vccc' in m.group(1)):
                note = m.group(1)[:140]
                break
        if not note:
            for ln in added:
                t = ln.strip()
                if t and not t.startswith('<!--'):
                    note = t[:140]
                    break
        if not note and al[i1:i2]:
            note = 'removed: ' + al[i1].strip()[:120]
        res.append((i1 + 1, i2, j1 + 1, j2, op, len(added), i2 - i1, note))
    return res


theme_rows = []
BASE = 'VCCC-DarkMode (loose)'
menu_files = set()
for sc, info in out.items():
    menu_files.add(info['file'])
    for f in info['overrides']:
        if '/Shared_' in f or '/Global_' in f:
            menu_files.add(f)
for f in sorted(menu_files):
    copies = mod_copies.get(f, {})
    if BASE in copies and f in stock_bytes:
        for h in hunks(stock_bytes[f], copies[BASE]):
            theme_rows.append([f, 'VCCC-DarkMode', 'stock'] + [str(x) for x in h])
    seen_h = {sha(copies[BASE])} if BASE in copies else set()
    for mod in sorted(copies):
        if not mod.startswith('VCCC-DarkMode') or mod == BASE:
            continue
        b = copies[mod]
        if sha(b) in seen_h:
            continue
        seen_h.add(sha(b))
        ref = copies.get(BASE, stock_bytes.get(f))
        if ref is None:
            continue
        same = [m.rsplit(' (', 1)[0] for m, bb in copies.items() if sha(bb) == sha(b)]
        for h in hunks(ref, b):
            theme_rows.append([f, '/'.join(sorted(same)), 'VCCC-DarkMode' if BASE in copies else 'stock'] + [str(x) for x in h])
tsv_rows_theme = theme_rows


# reverse index: which scenes (all 262 Anthem scenes) reference each key of the menu-related dictionaries
DICTS = ['Shared_CarSelect', 'Shared_GarageMenus', 'Shared_OptionsScreens', 'Shared_TextMenus', 'Shared_TiledMenus',
         'Shared_LiveryMenus', 'Shared_DesignSelection', 'Shared_LoadingScreens', 'Shared_Map', 'Shared_GridMenus',
         'Shared_Carousel', 'Shared_CarStats', 'Shared_CarInfoControls', 'Shared_LiveTile', 'Shared_FeaturedLiveTile',
         'Shared_CreationScreens', 'Shared_Popups', 'Shared_Spinners', 'Shared_Bars']
dict_keys = {}
for dname in DICTS:
    rel = 'Resources/Anthem/%s.xaml' % dname
    if rel in files:
        droot = files[rel][0][0]
        for n in files[rel][0]:
            # dictionary-level keys only: a key in a template's or style's own Resources is not reachable from a scene
            if n.key() and n.parent is droot:
                dict_keys.setdefault(n.key(), (dname, n.line, n.ltag))
users = defaultdict(set)
for rel, (nodes, _) in files.items():
    if not rel.startswith('Scenes/Anthem/') and not rel.startswith('Controls/'):
        continue
    own = {n.key() for n in nodes if n.key()}  # a file's own key of the same name wins over the dictionary's
    for k, an, x, ln in refs_in(nodes[0]):
        if k in dict_keys and k not in own:
            users[k].add(os.path.basename(rel)[:-5])
user_rows = []
for k, (dname, ln, tag) in sorted(dict_keys.items(), key=lambda kv: (kv[1][0], kv[1][1])):
    user_rows.append([dname, str(ln), tag, k, str(len(users[k])), ', '.join(sorted(users[k]))])

# all scenes merging each dictionary area: count of scenes referencing at least one key
dict_scene_count = defaultdict(set)
for k, s in users.items():
    dict_scene_count[dict_keys[k][0]].update(s)


# DataType-chosen templates (no key: the game picks them by the item's type) in the shared dictionaries
dt_rows = []
for rel, (nodes, _) in sorted(files.items()):
    if not rel.startswith('Resources/'):
        continue
    for n in nodes:
        if n.ltag == 'DataTemplate' and n.a('DataType') and not n.key():
            dt = re.sub(r'[{}]|x:Type|Type ', '', n.a('DataType')).strip()
            paths = sorted(set((b['prefix'] + '.' if b['prefix'] else '') + (b['path'] or '.')
                               for b in bindings_in(n, n) if not b['relsrc'] and not b['element']
                               and b['kind'] != 'TemplateBinding'))
            w, h = size_of(n)
            owner = ''
            p = n.parent
            while p is not None:
                if p.key():
                    owner = p.key()
                    break
                p = p.parent
            dt_rows.append([rel, str(n.line), str(n.end), local(dt), owner, w, h, ' '.join(paths)])


def tsv(name, hdr, rows):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\t'.join(hdr) + '\n')
        for r in rows:
            f.write('\t'.join(c.replace('\t', ' ').replace('\n', ' ') for c in r) + '\n')


tsv('menu-scenes-bindings.tsv', ['scene', 'file', 'line', 'kind', 'path', 'datacontext_prefix', 'element_name',
                                 'relative_source', 'converter', 'on_element', 'attribute', 'scope'], bind_rows)
tsv('menu-scenes-elements.tsv', ['scene', 'line', 'depth', 'where', 'element', 'name', 'attributes'], el_rows)
tsv('menu-scenes-templates.tsv', ['scene', 'file', 'line', 'end', 'kind', 'key', 'depth', 'width', 'height'], tpl_rows)
tsv('menu-scenes-overrides.tsv', ['scene', 'file', 'mods', 'diff_vs_stock', 'vccc_keys'], ovr_rows)
tsv('menu-scenes-textures.tsv', ['scene', 'file', 'line', 'on_element', 'attribute', 'xaml_path', 'shipped_as',
                                 'found', 'via'], tex_rows)
tsv('menu-scenes-themediff.tsv', ['file', 'theme_version', 'compared_to', 'ref_from', 'ref_to', 'new_from', 'new_to',
                                  'op', 'lines_added', 'lines_removed', 'first_added_line_or_note'], theme_rows)
tsv('menu-scenes-datatype-templates.tsv', ['file', 'line', 'end', 'data_type', 'inside_key', 'width', 'height',
                                           'binding_paths'], dt_rows)
tsv('menu-scenes-users.tsv', ['dictionary', 'line', 'kind', 'key', 'scene_count', 'scenes'], user_rows)

with open(os.path.join(OUT, 'menuscenes.json'), 'w', encoding='utf-8') as f:
    json.dump({'scenes': out, 'dict_scene_count': {k: sorted(v) for k, v in dict_scene_count.items()},
               'datatype_templates': dt_rows, 'dict_keys': {k: list(v) for k, v in dict_keys.items()},
               'users': {k: sorted(v) for k, v in users.items()},
               'merge': merge}, f, indent=1, default=list)
print('scenes', len(out), 'bindings', len(bind_rows), 'elements', len(el_rows), 'templates', len(tpl_rows),
      'overrides', len(ovr_rows), 'dict keys', len(user_rows))
