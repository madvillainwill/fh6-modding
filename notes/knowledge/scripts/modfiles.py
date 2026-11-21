"""Mod x file matrix for mod-file-matrix.md: every deployable file of every folder in mods/, who else ships the
same path, what stock file it replaces, which UI.zip entries each minimap build changes, which tools name each
shared file, and which files Git ignores (rebuilt locally).

Read-only on mods/ and on the game folder (stock zips are opened for reading only). Run with python -I:

    python -I notes/knowledge/scripts/modfiles.py --out work/knowledge_x/mod-files
    python -I notes/knowledge/scripts/modfiles.py --out work/knowledge_x/mod-files \
        --template notes/knowledge/scripts/mod-file-matrix.template.md --doc work/knowledge_x/mod-files/mod-file-matrix.md

--out gets data.json, mod-files.tsv and fragments.md; with --template every double-brace placeholder is replaced by
the fragment of that name. Copy the results into notes/knowledge/ (and data/) by hand after checking them.
"Deployable" follows Get-ModFiles in scripts/FH6.Common.ps1: every file except README.md, mod.json, .gitkeep and
anything hidden (or under a hidden folder).
"""
import argparse, collections, hashlib, json, os, re, subprocess, sys, zipfile

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tools'))
import game_path  # noqa: E402

MODS = os.path.join(REPO, 'mods')
SKIP = {'README.md', 'mod.json', '.gitkeep'}
BIG = ('Revolusound', 'VCCC-MapHD', 'VCCC-MapIcons-Mono')   # listed by folder; every path is in the TSV
META_KEYS = ('title', 'variantOf', 'retired', 'experimental', 'optIn', 'category', 'order', 'packageSplash',
             'ownZipLoader', 'optionLabel')


def hidden(p):
    try:
        return bool(os.stat(p).st_file_attributes & 2)
    except AttributeError:
        return os.path.basename(p).startswith('.')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def area(rel):
    l = rel.lower()
    ext = os.path.splitext(l)[1]
    if '/' not in l:
        return 'root (code, loader, splash)'
    if l.startswith('mediapc/ui/') and ext == '.xaml':
        return 'UI loose XAML'
    if l.startswith('mediapc/ui/mapprofiles/'):
        return 'UI loose map profile'
    if ext == '.zip' and l.startswith('mediapc/ui'):
        return 'UI zip'
    if ext == '.swatchbin':
        return 'textures'
    if ext == '.bk2':
        return 'videos'
    if ext == '.bank':
        return 'audio banks'
    if '/audio/' in l or l.startswith('mediapc/audio'):
        return 'audio data (XML, EngineSynth zips)'
    if ext == '.lut':
        return 'colour grades'
    if ext in ('.xml', '.ini'):
        return 'data XML / ini'
    return 'other'


class Stock:
    """Where the stock copy of a mod path lives: loose in media/ or the Content root, or as an entry of a media zip
    (media/<X>.zip entries are overridden at mediapc/<X>/<entry>)."""
    def __init__(self):
        self.content = game_path.content()
        self.zips = {}
        # the Xbox package's own file list (as Get-PackageFiles in scripts/FH6.Common.ps1): a loose file that exists but
        # is not in it is an installed mod file or a leftover, not stock
        self.package = set()
        for fn in os.listdir(self.content):
            if fn.lower().startswith('layout_') and fn.lower().endswith('.xml'):
                with open(os.path.join(self.content, fn), encoding='utf-8', errors='replace') as fh:
                    for m in re.finditer(r'<FileGroup\s+DestinationPath="([^"]*)"[^>]*?\sInclude="([^"]*)"', fh.read()):
                        d = m.group(1).strip('\\')
                        self.package.add(((d + '\\') if d else '').lower() + m.group(2).lower())
        if len(self.package) < 100:
            self.package = None

    def shipped(self, rel):
        return self.package is None or rel.replace('/', '\\').lower() in self.package

    def entries(self, zp):
        if zp not in self.zips:
            try:
                with zipfile.ZipFile(zp) as z:
                    self.zips[zp] = {i.filename.lower(): (i.CRC, i.file_size) for i in z.infolist() if not i.is_dir()}
            except (OSError, zipfile.BadZipFile):
                self.zips[zp] = None
        return self.zips[zp]

    def target(self, rel):
        parts = rel.split('/')
        if len(parts) == 1:
            if os.path.exists(os.path.join(self.content, rel)):
                return ('content root', rel) if self.shipped(rel) else ('new', '')
            return ('new', '')
        layer, rest = parts[0].lower(), parts[1:]
        loose = os.path.join(self.content, 'media', *rest)
        lrel = 'media/' + '/'.join(rest)
        if os.path.isfile(loose):
            return ('media loose', lrel) if self.shipped(lrel) else ('new', '')
        if layer == 'mediapc':
            deepest = None
            for i in range(len(rest) - 1, 0, -1):          # deepest archive first
                zp = os.path.join(self.content, 'media', *rest[:i]) + '.zip'
                if os.path.isfile(zp):
                    ent = self.entries(zp)
                    key = '/'.join(rest[i:]).lower()
                    zrel = 'media/' + '/'.join(rest[:i]) + '.zip'
                    if ent is not None and key in ent:
                        return ('zip entry', zrel + ' : ' + '/'.join(rest[i:]))
                    deepest = deepest or zrel
            if deepest:
                return ('new entry', deepest)
        return ('new', '')


def git_lines(args, stdin_paths):
    p = subprocess.run(['git', '-C', REPO] + args, input=b'\0'.join(x.encode('utf-8') for x in stdin_paths),
                       capture_output=True)
    return p.stdout.decode('utf-8', 'replace')


def gather():
    mods = {}
    for name in sorted(os.listdir(MODS), key=str.lower):
        d = os.path.join(MODS, name)
        if not os.path.isdir(d):
            continue
        meta = {}
        if os.path.exists(os.path.join(d, 'mod.json')):
            with open(os.path.join(d, 'mod.json'), encoding='utf-8-sig') as f:
                meta = json.load(f)
        files, hid, nondeploy = [], [], []
        for root, dirs, fs in os.walk(d):
            rel_root = os.path.relpath(root, d)
            parts = [] if rel_root == '.' else rel_root.split(os.sep)
            hid_dir = any(hidden(os.path.join(d, *parts[:i + 1])) for i in range(len(parts)))
            for fn in fs:
                p = os.path.join(root, fn)
                rel = os.path.relpath(p, d).replace('\\', '/')
                if hid_dir or hidden(p):
                    hid.append(rel)
                elif fn in SKIP:
                    nondeploy.append(rel)
                else:
                    files.append({'path': rel, 'size': os.path.getsize(p)})
        files.sort(key=lambda f: f['path'].lower())
        mods[name] = {'meta': {k: meta.get(k) for k in META_KEYS}, 'files': files, 'hidden': hid,
                      'nondeploy': sorted(nondeploy)}
    return mods


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--template')
    ap.add_argument('--doc')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    mods = gather()
    inv = collections.defaultdict(list)            # lower path -> [(mod, rel)]
    for m, i in mods.items():
        for f in i['files']:
            inv[f['path'].lower()].append((m, f['path']))
    shared = {k: v for k, v in inv.items() if len(v) > 1}
    digest = {}
    for k, v in shared.items():
        for m, rel in v:
            digest[(m, k)] = sha(os.path.join(MODS, m, rel))

    # git
    allrel = [f'mods/{m}/{f["path"]}' for m, i in mods.items() for f in i['files']]
    out = git_lines(['check-ignore', '-z', '--stdin', '--no-index', '-v'], allrel)
    tok = out.split('\0')
    ignored = {}
    for j in range(0, len(tok) - 3, 4):            # source, linenum, pattern, path
        ignored[tok[j + 3]] = f'{tok[j]}:{tok[j + 1]} {tok[j + 2]}'
    tracked = set(x for x in subprocess.run(['git', '-C', REPO, 'ls-files', '-z', 'mods'], capture_output=True)
                  .stdout.decode('utf-8', 'replace').split('\0') if x)

    stock = Stock()
    target = {k: stock.target(v[0][1]) for k, v in inv.items()}

    # UI zips: per entry CRC vs stock
    zip_rows = {}
    for m, i in mods.items():
        for f in i['files']:
            if f['path'].lower().endswith('.zip') and f['path'].lower().startswith('mediapc/ui'):
                with zipfile.ZipFile(os.path.join(MODS, m, f['path'])) as z:
                    ent = {e.filename: (e.CRC, e.file_size) for e in z.infolist() if not e.is_dir()}
                zip_rows.setdefault(f['path'], {})[m] = ent
    stock_ui = {}
    for zrel in zip_rows:
        with zipfile.ZipFile(game_path.media(*zrel[len('mediapc/'):].split('/'))) as z:
            stock_ui[zrel] = {e.filename: (e.CRC, e.file_size) for e in z.infolist() if not e.is_dir()}

    # tools that name a file
    srcs = {}
    for d, exts in (('tools', ('.py', '.ps1')), ('scripts', ('.ps1',))):
        for fn in sorted(os.listdir(os.path.join(REPO, d))):
            if fn.endswith(exts):
                with open(os.path.join(REPO, d, fn), encoding='utf-8', errors='replace') as fh:
                    srcs[f'{d}/{fn}'] = fh.read()
    names_mod = {m: set(s for s, t in srcs.items() if re.search(r'(?<![\w-])' + re.escape(m) + r'(?![\w-])', t))
                 for m in mods}

    def tools_for(base, group):
        rx = re.compile(r'(?<![\w.])' + re.escape(base) + r'(?![\w])', re.I)
        stem = os.path.splitext(base)[0]
        rx2 = re.compile(r'(?<![\w])' + re.escape(stem) + r'(?![\w.])')
        near = set().union(*(names_mod[m] for m in group)) if group else set(srcs)
        full = sorted(s for s in near if rx.search(srcs[s]))
        part = sorted(s for s in near if s not in full and len(stem) >= 8 and rx2.search(srcs[s]))
        return [os.path.basename(s) for s in full] + ['~' + os.path.basename(s) for s in part]

    frag = {}
    short = lambda m: (m.replace('VCCC-DarkMode-', '').replace('VCCC-DarkMode', 'DarkMode')
                       .replace('VCCC-Minimap-', '').replace('VCCC-Minimap', 'Minimap'))

    def flags(meta):
        return ''.join(c for c, k in (('R', 'retired'), ('E', 'experimental'), ('O', 'optIn')) if meta.get(k))

    def fmt_size(n):
        for u in ('B', 'KB', 'MB', 'GB'):
            if n < 1024 or u == 'GB':
                return f'{n:.0f} {u}' if u == 'B' else f'{n:.1f} {u}'
            n /= 1024

    # ---- mod table
    groups = collections.OrderedDict()
    for m, i in mods.items():
        base = i['meta'].get('variantOf') or m
        groups.setdefault(base, [])
    for m, i in mods.items():
        groups[i['meta'].get('variantOf') or m].append(m)
    rows = ['| Mod | Title in menu | Group (variantOf) | Cat. | Order | Flags | Files | Size | Ignored | Areas |',
            '|---|---|---|---|---|---|---|---|---|---|']
    for m, i in mods.items():
        mt = i['meta']
        ar = collections.Counter(area(f['path']) for f in i['files'])
        ign = sum(1 for f in i['files'] if f'mods/{m}/{f["path"]}' in ignored)
        rows.append(f'| `{m}` | {mt.get("title") or ""} | {mt.get("variantOf") or ""} | {mt.get("category") or ""} | '
                    f'{mt.get("order") if mt.get("order") is not None else ""} | {flags(mt)} | {len(i["files"])} | '
                    f'{fmt_size(sum(f["size"] for f in i["files"]))} | {ign} | '
                    + ', '.join(f'{k} {v}' for k, v in sorted(ar.items(), key=lambda x: -x[1])) + ' |')
    frag['MOD_TABLE'] = '\n'.join(rows)
    tot_files = sum(len(i['files']) for i in mods.values())
    frag['TOTALS'] = (f'{len(mods)} mod folders, {tot_files} deployable files, {len(inv)} distinct paths '
                      f'(case-insensitive), {len(shared)} paths shipped by more than one mod, '
                      f'{len(ignored)} deployable files ignored by Git, '
                      f'{sum(len(i["hidden"]) for i in mods.values())} hidden files skipped')

    # ---- variant groups
    rows = ['| Base | Versions (mutually exclusive) | Paths in the group | Paths every version ships |', '|---|---|---|---|']
    for base, ms in groups.items():
        if len(ms) < 2:
            continue
        sets = [set(f['path'].lower() for f in mods[m]['files']) for m in ms]
        rows.append(f'| `{base}` | ' + ', '.join(f'`{m}`' + (f' ({flags(mods[m]["meta"])})' if flags(mods[m]['meta']) else '')
                                                for m in ms if m != base) +
                    f' | {len(set().union(*sets))} | {len(set.intersection(*sets))} |')
    frag['GROUPS'] = '\n'.join(rows)

    # ---- group matrices (content letters)
    def matrix(ms, title_cols=None, gen=True):
        paths = sorted(set(f['path'].lower() for m in ms for f in mods[m]['files']))
        disp = {}
        for m in ms:
            for f in mods[m]['files']:
                disp.setdefault(f['path'].lower(), f['path'])
        hdr = '| Path | ' + ' | '.join(title_cols or [short(m) for m in ms]) + ' | Stock target |' + (' Tools naming it |' if gen else '')
        out = [hdr, '|' + '---|' * (len(ms) + 2 + (1 if gen else 0))]
        for p in paths:
            letters, cells = {}, []
            for m in ms:
                rel = next((f['path'] for f in mods[m]['files'] if f['path'].lower() == p), None)
                if rel is None:
                    cells.append('-')
                    continue
                h = digest.get((m, p)) or sha(os.path.join(MODS, m, rel))
                letters.setdefault(h, chr(ord('A') + len(letters)))
                cells.append(letters[h])
            tt = 'whole archive' if p.endswith('.zip') and target[p][0] == 'media loose' else target[p][0]
            g =', '.join(tools_for(os.path.basename(disp[p]), ms)) if gen else ''
            out.append(f'| `{disp[p]}` | ' + ' | '.join(cells) + f' | {tt} |' + (f' {g} |' if gen else ''))
        return '\n'.join(out)

    frag['MATRIX_DARKMODE'] = matrix(groups['VCCC-DarkMode'] + ['VCCC-MonoMenus'], gen=False)
    frag['MATRIX_MINIMAP'] = matrix(groups['VCCC-Minimap'] + ['VCCC-CarArrow'], gen=False)
    small = []
    for base, ms in groups.items():
        if base in ('VCCC-DarkMode', 'VCCC-Minimap') or len(ms) < 2:
            continue
        small.append(f'**`{base}`** ({", ".join(short(m) for m in ms)})\n\n' + matrix(ms, [m for m in ms], gen=False))
    frag['MATRIX_SMALL'] = '\n\n'.join(small)

    # ---- standalone mods (one-member groups), excluding BIG and the two cross-group retirees
    st = []
    for base, ms in groups.items():
        if len(ms) != 1 or base in BIG or base in ('VCCC-MonoMenus', 'VCCC-CarArrow'):
            continue
        i = mods[base]
        n = len(i['files'])
        st.append(f'**`{base}`** ({n} file{"" if n == 1 else "s"}' + (f', {flags(i["meta"])}' if flags(i['meta']) else '') + ')\n')
        for f in i['files']:
            t = target[f['path'].lower()]
            tl = tools_for(os.path.basename(f['path']), [base])
            st.append(f'- `{f["path"]}` ({fmt_size(f["size"])}; {t[0]}' + (f': `{t[1]}`' if t[1] else '') + ')'
                      + (f'; tools naming it: {", ".join(tl)}' if tl else ''))
        st.append('')
    frag['STANDALONE'] = '\n'.join(st)

    # ---- big mods by folder
    bg = []
    for m in BIG:
        i = mods[m]
        bg.append(f'**`{m}`** ({len(i["files"])} files, {fmt_size(sum(f["size"] for f in i["files"]))}, flags {flags(i["meta"]) or "none"})\n')
        bg.append('| Folder | Files | Extensions | Stock target kinds | First / last name |')
        bg.append('|---|---|---|---|---|')
        by = collections.OrderedDict()
        for f in i['files']:
            # fold the hires copy into its normal-resolution folder and the per-language Loc/<XX> folders into one row
            d = re.sub(r'/hires(?=/)', '', os.path.dirname(f['path']), flags=re.I)
            d = re.sub(r'/Loc/[A-Z]{2,3}$', '/Loc/<lang>', d)
            by.setdefault(d or '(root)', []).append(f)
        for d, fs in by.items():
            ex = collections.Counter(os.path.splitext(f['path'])[1].lower() for f in fs)
            tk = collections.Counter(target[f['path'].lower()][0] for f in fs)
            names = sorted(set(os.path.basename(f['path']) for f in fs))
            nd = len(set(os.path.dirname(f['path']).lower() for f in fs))
            if any(re.search(r'/hires/', f['path'], re.I) for f in fs):
                d = d.replace('/Textures/', '/Textures/[hires/]', 1)
            bg.append(f'| `{d}`' + (f' ({nd} folders)' if nd > 1 else '') + f' | {len(fs)} | ' + ', '.join(f'{k} {v}' for k, v in ex.items()) + ' | '
                      + ', '.join(f'{k} {v}' for k, v in tk.items()) + f' | `{names[0]}` / `{names[-1]}` |')
        bg.append('')
    frag['BIG'] = '\n'.join(bg)

    # ---- inverted index by area; a mod set is written per group ("DarkMode group: all 13" or "12 of 13, not Mono")
    def compact(ms):
        parts = []
        by = collections.OrderedDict()
        for m in ms:
            by.setdefault(mods[m]['meta'].get('variantOf') or m, []).append(m)
        for base, have in by.items():
            full = groups[base]
            if len(full) == 1:
                parts.append(f'`{base}`')
            elif len(have) == len(full):
                parts.append(f'`{base}` group (all {len(full)})')
            elif len(have) * 2 >= len(full):
                parts.append(f'`{base}` group ({len(have)} of {len(full)}; not ' + ', '.join(short(m) for m in full if m not in have) + ')')
            else:
                parts.append(', '.join(f'`{m}`' for m in have))
        return '; '.join(parts)
    inv_rows = collections.defaultdict(list)
    for k, v in sorted(shared.items()):
        ms = [m for m, _ in v]
        hs = collections.Counter(digest[(m, k)] for m in ms)
        inv_rows[area(v[0][1])].append((v[0][1], ms, len(hs)))
    all_areas = sorted(set(area(f['path']) for i in mods.values() for f in i['files']))
    summ = ['| Area | Deployable files | Distinct paths | Paths shipped by 2+ mods |', '|---|---|---|---|']
    for ar in all_areas:
        nfiles = sum(1 for i in mods.values() for f in i['files'] if area(f['path']) == ar)
        npaths = sum(1 for k, v in inv.items() if area(v[0][1]) == ar)
        summ.append(f'| {ar} | {nfiles} | {npaths} | {len(inv_rows.get(ar, []))} |')
    frag['AREA_SUMMARY'] = '\n'.join(summ)
    out = []
    for ar in sorted(inv_rows):
        out.append(f'**{ar}** ({len(inv_rows[ar])} shared paths)\n')
        out.append('| Path | Shipped by | Copies | Distinct contents | Tools naming it |')
        out.append('|---|---|---|---|---|')
        for p, ms, nd in inv_rows[ar]:
            out.append(f'| `{p}` | {compact(ms)} | {len(ms)} | {nd} | {", ".join(tools_for(os.path.basename(p), ms))} |')
        out.append('')
    frag['INVERTED'] = '\n'.join(out)
    cross = []
    for k, v in sorted(shared.items()):
        bases = sorted(set(mods[m]['meta'].get('variantOf') or m for m, _ in v))
        if len(bases) > 1:
            cross.append(f'| `{v[0][1]}` | ' + ', '.join(f'`{m}`' for m, _ in v) + ' | ' + ', '.join(bases) + ' |')
    frag['CROSS'] = '| Path | Mods | Groups |\n|---|---|---|\n' + '\n'.join(cross)

    # ---- UI.zip entry matrix
    zm = []
    for zrel, per in zip_rows.items():
        ms = [m for m in mods if m in per]
        st_ = stock_ui[zrel]
        changed = sorted(set(e for m in ms for e in per[m] if per[m][e] != st_.get(e)))
        added = sorted(set(e for m in ms for e in per[m] if e not in st_))
        missing = sorted(set(e for m in ms for e in st_ if e not in per[m]))
        zm.append(f'`{zrel}`: stock has {len(st_)} entries; ' + '; '.join(
            f'{short(m)} {len(per[m])} entries, {sum(1 for e in per[m] if per[m][e] != st_.get(e))} differ'
            for m in ms) + f'. Added entries: {len(added)}. Missing entries: {len(missing)}.\n')
        zm.append('| Entry | ' + ' | '.join(short(m) for m in ms) + ' | Tools naming it (and VCCC-Minimap) |')
        zm.append('|' + '---|' * (len(ms) + 2))
        for e in changed:
            letters, cells = {}, []
            for m in ms:
                v = per[m].get(e)
                if v is None:
                    cells.append('-')
                elif v == st_.get(e):
                    cells.append('.')
                else:
                    letters.setdefault(v, chr(ord('A') + len(letters)))
                    cells.append(letters[v])
            zm.append(f'| `{e}` | ' + ' | '.join(cells) + f' | {", ".join(tools_for(os.path.basename(e), ["VCCC-Minimap"]))} |')
        zm.append('')
    frag['ZIP_MATRIX'] = '\n'.join(zm)

    # ---- shadowing: a changed UI.zip entry that another mod ships loose at mediapc/UI/<entry>
    loose_ui = collections.defaultdict(list)
    for m, i in mods.items():
        for f in i['files']:
            if f['path'].lower().startswith('mediapc/ui/'):
                loose_ui[f['path'][len('mediapc/UI/'):].lower()].append(m)
    sh = ['| UI.zip entry | Minimap builds that change it | Loose copy shipped by (wins per file when installed) |',
          '|---|---|---|']
    for zrel, per in zip_rows.items():
        st_ = stock_ui[zrel]
        ents = sorted(set(e for m in per for e in per[m] if per[m][e] != st_.get(e)))
        for e in ents:
            if e.lower() in loose_ui:
                who = [short(m) for m in per if per[m].get(e) != st_.get(e)]
                ls = loose_ui[e.lower()]
                sh.append(f'| `{e}` | {len(who)} of {len(per)} | ' + ', '.join(short(m) if m.startswith('VCCC-DarkMode') else m for m in ls) + ' |')
    frag['SHADOW'] = '\n'.join(sh)
    lay = collections.defaultdict(set)
    for m, i in mods.items():
        for f in i['files']:
            l = f['path'].lower()
            if l.startswith('media/'):
                lay[('media', l[6:])].add(m)
            elif l.startswith('mediapc/'):
                lay[('mediapc', l[8:])].add(m)
    both = sorted(r for (l, r) in lay if l == 'media' and ('mediapc', r) in lay)
    frag['LAYERS'] = (f'{len(both)} paths are shipped in both layers by different mods.' if both else
                      'No path is shipped under both `media/` and `mediapc/` by any two mods (0 pairs).')

    # ---- ignored payloads
    ig = collections.OrderedDict()
    for m, i in mods.items():
        for f in i['files']:
            r = f'mods/{m}/{f["path"]}'
            if r in ignored:
                key = (m, ignored[r])
                ig.setdefault(key, [0, 0, collections.Counter()])
                ig[key][0] += 1
                ig[key][1] += f['size']
                ig[key][2][os.path.splitext(f['path'])[1].lower()] += 1
    rows = ['| Mod | .gitignore rule (line, pattern) | Files | Size | Extensions |', '|---|---|---|---|---|']
    for (m, rule), (n, s, ex) in ig.items():
        rows.append(f'| `{m}` | `{rule}` | {n} | {fmt_size(s)} | ' + ', '.join(f'{k} {v}' for k, v in ex.items()) + ' |')
    frag['IGNORED'] = '\n'.join(rows)
    untracked = [r for r in allrel if r not in ignored and r not in tracked]
    forced = [r for r in allrel if r in ignored and r in tracked]
    frag['IGNORED_SUM'] = (f'{len(ignored)} of {len(allrel)} deployable files match an ignore rule; {len(forced)} of those are '
                           f'tracked anyway; {len(untracked)} deployable files are neither tracked nor ignored'
                           + (': ' + ', '.join(f'`{u}`' for u in untracked[:20]) if untracked else '') + '.')
    frag['TOTALS_PATHS'] = f'{len(inv)} distinct paths'
    frag['TOTALS_FILES'] = f'{tot_files:,}'
    frag['SRCS'] = str(len(srcs))
    tc = collections.Counter(target[p][0] for p in inv)
    frag['TARGETS'] = ', '.join(f'{k} {v}' for k, v in tc.most_common())

    # ---- TSV + json
    with open(os.path.join(a.out, 'mod-files.tsv'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('mod\tpath\tsize\tarea\tmods_shipping_path\tstock_target_kind\tstock_target\tgitignored\n')
        for m, i in mods.items():
            for f in i['files']:
                t = target[f['path'].lower()]
                fh.write(f'{m}\t{f["path"]}\t{f["size"]}\t{area(f["path"])}\t{len(inv[f["path"].lower()])}\t{t[0]}\t{t[1]}\t'
                         f'{1 if "mods/" + m + "/" + f["path"] in ignored else 0}\n')
    with open(os.path.join(a.out, 'data.json'), 'w', encoding='utf-8') as fh:
        json.dump({'mods': mods, 'ignored': ignored, 'targets': {k: list(v) for k, v in target.items()}}, fh, indent=1)
    with open(os.path.join(a.out, 'fragments.md'), 'w', encoding='utf-8', newline='\n') as fh:
        for k, v in frag.items():
            fh.write(f'<!-- {k} -->\n{v}\n\n')
    if a.template:
        with open(a.template, encoding='utf-8') as fh:
            t = fh.read()
        for k, v in frag.items():
            t = t.replace('{{' + k + '}}', v)
        left = re.findall(r'\{\{[A-Z_]+\}\}', t)
        if left:
            sys.exit(f'unfilled: {left}')
        with open(a.doc, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(t)
    print(frag['TOTALS'])
    print('targets:', frag['TARGETS'])
    print(frag['IGNORED_SUM'][:300])


if __name__ == '__main__':
    main()
