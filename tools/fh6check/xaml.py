"""XAML and XML: one file held up against the game's own copy of it, and every resource a set of menu
mods leaves the game to look up.

    check_xaml(rel_path, data, stock_data=None)    -> [(level, message)], level 'fail' | 'warn' | 'info'
    strict_parse(data)                             -> None, or (message, line, col)
    lenient_scan(data, max_errors=200)             -> ([(signature, line, col), ...], None or (message, line, col))
    check_ui_refs(changed=(), mods=None, minimap='auto', mods_dir=MODS, stock_zip=None, scope='all')
                                                   -> [(level, message)]
    default_set(changed_mods=(), mods_dir=MODS)    -> the UI mods 'A' would install, changed ones swapped in
    sets_for_changed(changed_mods, ...)            -> [(label, mods)], the install sets worth checking

Strict XML means expat with namespaces on, which agrees with .NET's XmlDocument (what Test-ModSetup uses)
and with minidom (verify_zip). The trouble is that the game's own UI files break strict XML in five ways:
duplicate attributes, end tags with the wrong name, undeclared prefixes (X:Name), no space between two
attributes, and '--' inside a comment. The game shrugs all of those off, so lenient_scan() patches them one
at a time and keeps a position-free signature of each, and I only count the ones the stock copy doesn't
already have. That way a file whose game copy is already broken still gets checked.

Game UI XAML also never has a BOM, an <?xml ...?> declaration or raw non-ASCII bytes (credits.xml is the
only entry with raw UTF-8), so a mod file that does stands out.

Read-only: the only thing this opens in the game folder is media/UI.zip.
"""
import collections
import functools
import json
import os
import re
import sys
import zipfile
import xml.parsers.expat as E

HERE = os.path.dirname(os.path.abspath(__file__))      # tools/fh6check
REPO = os.path.dirname(os.path.dirname(HERE))
MODS = os.path.join(REPO, 'mods')

FAIL, WARN, INFO = 'fail', 'warn', 'info'
BOM8 = b'\xef\xbb\xbf'


def _game_media(*parts):
    """A path under the game's media folder, found by tools/game_path.py."""
    tools = os.path.dirname(HERE)
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import game_path  # noqa: E402  (the workspace's own game finder)
    return game_path.media(*parts)


# ---------------------------------------------------------------- strict + lenient parsing

_NAME = re.compile(rb'[A-Za-z_][\w.\-]*(?::[A-Za-z_][\w.\-]*)?')
_ATTR = re.compile(rb'\s+([A-Za-z_][\w.\-]*(?::[A-Za-z_][\w.\-]*)?)\s*=\s*(?:"[^"]*"|\'[^\']*\')')
_C = E.errors.codes
_DUP = _C[E.errors.XML_ERROR_DUPLICATE_ATTRIBUTE]
_MISMATCH = _C[E.errors.XML_ERROR_TAG_MISMATCH]
_UNBOUND = _C[E.errors.XML_ERROR_UNBOUND_PREFIX]
_INVALID = _C[E.errors.XML_ERROR_INVALID_TOKEN]


def strict_parse(data):
    """None if data is well-formed namespace-aware XML, else (message, line, col)."""
    p = E.ParserCreate(namespace_separator=' ')
    try:
        p.Parse(data, True)
        return None
    except E.ExpatError as e:
        return E.errors.messages[e.code], e.lineno, e.offset


def _qname(n):
    parts = n.split(' ')
    return f'{parts[2]}:{parts[1]}' if len(parts) == 3 else parts[-1]


def _attempt(b):
    """None if b parses, else what lenient_scan needs to patch the error: (code, byte index, line, col,
    open elements, prefixes in scope)."""
    p = E.ParserCreate(namespace_separator=' ')
    p.namespace_prefixes = True
    stack, scope = [], {}
    p.StartElementHandler = lambda n, a: stack.append(_qname(n))
    p.EndElementHandler = lambda n: stack.pop()

    def ns_start(prefix, uri):
        scope[prefix] = scope.get(prefix, 0) + 1

    def ns_end(prefix):
        scope[prefix] -= 1
    p.StartNamespaceDeclHandler = ns_start
    p.EndNamespaceDeclHandler = ns_end
    try:
        p.Parse(b, True)
        return None
    except E.ExpatError as e:
        return e.code, p.ErrorByteIndex, e.lineno, e.offset, stack, {k for k, v in scope.items() if v > 0}


def _tag_end(b, i):
    q = None
    for j in range(i + 1, len(b)):
        c = b[j:j + 1]
        if q:
            if c == q:
                q = None
        elif c in (b'"', b"'"):
            q = c
        elif c == b'>':
            return j + 1
    return len(b)


def _patch(b, err):
    """(patched bytes, signature) for the kinds of error the game's own files contain, else (None, None)."""
    code, i, _line, _col, stack, scope = err
    if code == _DUP:                      # expat points at the second attribute's name
        m = _NAME.match(b, i)
        if not m:
            return None, None
        em = _NAME.match(b, b.rfind(b'<', 0, i) + 1)
        return (b[:m.end()] + b'__dup' + str(i).encode() + b[m.end():],
                ('duplicate attribute', em.group().decode() if em else '?', m.group().decode()))
    if code == _MISMATCH:                 # expat points at the name after '</'
        if b[i:i + 2] == b'</':
            i += 2
        m = _NAME.match(b, i)
        if b[i - 2:i] != b'</' or not stack or not m:
            return None, None
        # a wrong end tag just closes whatever is open; read that way, every stock file comes out whole
        return b[:m.start()] + stack[-1].encode() + b[m.end():], ('mismatched end tag', stack[-1], m.group().decode())
    if code == _UNBOUND:                  # expat points at the '<' of the start tag
        em = _NAME.match(b, i + 1)
        if b[i:i + 1] != b'<' or not em:
            return None, None
        tag = b[i:_tag_end(b, i)]
        names = [em.group()] + _ATTR.findall(tag[em.end() - i:])
        declared = {a.split(b':', 1)[1] for a in names if a.startswith(b'xmlns:')}
        used = {n.split(b':', 1)[0] for n in names if b':' in n and not n.startswith(b'xmlns')}
        unbound = sorted(p for p in used - declared - {b'xml'} if p.decode() not in scope)
        if not unbound:
            return None, None
        ins = b''.join(b' xmlns:' + p + b'="urn:x-unbound:' + p + b'"' for p in unbound)
        return b[:em.end()] + ins + b[em.end():], ('unbound prefix', ','.join(p.decode() for p in unbound))
    if code == _INVALID:
        # '--' inside a comment: from the first '<!--' after the last '-->' to the next '-->'. A nested
        # '<!--' counts as part of the comment too (stock audio/IRMappings.xml has one).
        last_end = b.rfind(b'-->', 0, i)
        s = b.find(b'<!--', last_end + 3 if last_end >= 0 else 0, i + 1)
        if s >= 0:
            e = b.find(b'-->', max(i - 2, s + 4))
            if e >= 0:
                inner = b[s + 4:e]
                if b'--' in inner or inner.endswith(b'-'):
                    label = re.sub(rb'[\s-]+', b' ', inner).strip()[:40].decode('utf-8', 'replace')
                    return b[:s + 4] + inner.replace(b'-', b'=') + b[e:], ('double hyphen in comment', label)
        if i > 0 and b[i - 1:i] in (b'"', b"'") and _NAME.match(b, i):    # ..."a"Name="b"
            lt = b.rfind(b'<', 0, i)
            if lt >= 0 and b.rfind(b'>', lt, i) < 0:
                em = _NAME.match(b, lt + 1)
                return (b[:i] + b' ' + b[i:],
                        ('missing space between attributes', em.group().decode() if em else '?', _NAME.match(b, i).group().decode()))
    return None, None


def lenient_scan(data, max_errors=200):
    """([(signature, line, col), ...], unpatched), where unpatched is None or (message, line, col) for the
    first error that isn't one of the kinds the game tolerates. Line/col are in the partly patched text:
    exact for the first error, close enough for the rest."""
    b, found = data, []
    for _ in range(max_errors):
        err = _attempt(b)
        if err is None:
            return found, None
        nb, sig = _patch(b, err)
        if nb is None:
            return found, (E.errors.messages[err[0]], err[2], err[3])
        found.append((sig, err[2], err[3]))
        b = nb
    return found, (f'more than {max_errors} XML errors', 0, 0)


def _describe(sig):
    k = sig[0]
    if k == 'duplicate attribute':
        return f'duplicate attribute {sig[2]} on <{sig[1]}>'
    if k == 'mismatched end tag':
        return f'</{sig[2]}> closes <{sig[1]}>'
    if k == 'unbound prefix':
        return f'undeclared namespace prefix {sig[1]}:'
    if k == 'missing space between attributes':
        return f'no space before attribute {sig[2]} on <{sig[1]}>'
    return f"'--' inside a comment ({sig[1]!r})"


# ---------------------------------------------------------------- byte-level facts

_DECL = re.compile(rb'^(?:\xef\xbb\xbf)?<\?xml\b[^>]*?\?>')
_DECL_ENC = re.compile(rb'encoding\s*=\s*["\']([^"\']+)["\']', re.I)
_COMMENT = re.compile(rb'<!--.*?-->', re.S)
_ROOT = re.compile(rb'<([A-Za-z_][\w.\-:]*)')
_KEY = re.compile(rb'x:Key="([^"]+)"')
_ATTRV = re.compile(rb'\s[\w:.\-]+\s*=\s*"([^"]*)"')
_HIGH = re.compile(rb'[\x80-\xff]')


def _is_binary(data):
    """Encrypted or binary 'XML' (physics/suspension, zipmanifest.xml, PI.xml ...): NUL bytes, or something
    other than '<' up front."""
    if data is None:
        return False
    head = data[3:4099] if data.startswith(BOM8) else data[:4096]
    s = head.lstrip()
    return b'\x00' in head or (bool(s) and not s.startswith(b'<'))


def _line_of(data, idx):
    return data.count(b'\n', 0, idx) + 1


def _root(data):
    t = _COMMENT.sub(b'', data)
    t = _DECL.sub(b'', t.lstrip(BOM8))
    for m in _ROOT.finditer(t):
        if not t[m.start() + 1:m.start() + 2] in (b'?', b'!'):
            return m.group(1).decode()
    return None


def _unbalanced(data):
    """Attribute values that open a markup extension ({...}) and don't close it."""
    out = []
    for m in _ATTRV.finditer(_COMMENT.sub(b'', data)):
        v = m.group(1).strip()
        if not v.startswith(b'{') or v.startswith(b'{}'):
            continue
        depth = 0
        for c in v:
            depth += (c == 0x7B) - (c == 0x7D)
            if depth < 0:
                break
        if depth != 0 or not v.endswith(b'}'):
            out.append(v[:80].decode('utf-8', 'replace'))
    return out


def _is_ui(rel):
    r = '/' + rel.replace('\\', '/').lower()
    return '/mediapc/ui/' in r or 'ui.zip!' in r or r.endswith('.xaml')


# ---------------------------------------------------------------- the per-file check

def check_xaml(rel_path, data, stock_data=None):
    """Problems with one XAML/XML file. rel_path is game- or mod-relative ('mediapc/UI/Controls/X.xaml',
    'mediapc/UI.zip!Controls/X.xaml', 'media/tracks/DefaultTrackSettings.xml'); stock_data is the game's
    own copy (None = the game has no such file)."""
    out = []
    ui = _is_ui(rel_path)
    xaml = rel_path.lower().endswith('.xaml')
    if stock_data is not None and data == stock_data:
        # a zip entry is supposed to match (a mediapc zip has to be a complete copy); a loose file isn't
        if '!' not in rel_path:
            out.append((WARN if ui else INFO, 'byte-identical to the game copy: overrides nothing now, and would keep '
                        'serving this old copy after a game update changes the original'))
        return out
    if stock_data is None and ui:
        out.append((WARN, 'the game has no UI file by this name, so it overrides nothing (typo in the path?)'))
    if not data.strip():
        if stock_data is not None and not stock_data.strip():
            return out
        return [(FAIL, 'empty file')]
    if data[:2] in (b'\xff\xfe', b'\xfe\xff'):
        # expat reads it fine, but the game never ships UTF-16 XAML or XML
        out.append((FAIL if ui else WARN, 'UTF-16 text: the game has no UTF-16 XAML/XML; save it as UTF-8'))
        try:
            data = data.decode('utf-16').encode('utf-8')     # and keep checking what it says
        except UnicodeDecodeError:
            return out + [(FAIL, 'UTF-16 BOM but the text does not decode as UTF-16')]
        data = re.sub(rb'^(<\?xml[^>]*?encoding\s*=\s*["\'])utf-16(["\'])', rb'\1utf-8\2', data, flags=re.I)
    if _is_binary(stock_data):
        if _is_binary(data):
            return [(INFO, 'the game ships this file encrypted/binary: compare it by hash, it can\'t be parsed')]
        out.append((WARN, 'the game ships this file encrypted; whether it reads a plain-text copy is unverified'))
    elif _is_binary(data):
        return [(FAIL, 'binary data (NUL bytes or no markup at the start) where the game copy is text')]

    # encoding and bytes
    bom, sbom = data.startswith(BOM8), (stock_data.startswith(BOM8) if stock_data is not None else None)
    if bom and (sbom is False or (sbom is None and ui)):
        out.append((WARN if ui else INFO, 'UTF-8 BOM; the game copy has none' + (' (no UI.zip entry has one)' if ui else '')))
    body = data[3:] if bom else data
    try:
        body.decode('utf-8')
        utf8 = True
    except UnicodeDecodeError as e:
        utf8 = False
        enc = _DECL_ENC.search(data[:200])
        if not enc or enc.group(1).lower() in (b'utf-8', b'utf8'):
            out.append((FAIL, f'not valid UTF-8 (line {_line_of(body, e.start)})'))
    if utf8:
        m_hi = _HIGH.search(body)
        hi = m_hi.start() if m_hi else None
        if hi is not None:
            s_hi = stock_data is not None and bool(_HIGH.search(stock_data[3:] if sbom else stock_data))
            if ui and not s_hi:
                out.append((WARN, f'raw non-ASCII text (first at line {_line_of(body, hi)}); game UI XAML spells it as &#xNNNN; character references'))
            elif not s_hi:
                out.append((INFO, f'raw non-ASCII text (first at line {_line_of(body, hi)}); the game copy is plain ASCII'))
    decl = _DECL.match(data)
    sdecl = _DECL.match(stock_data) if stock_data is not None else None
    if decl:
        enc = _DECL_ENC.search(decl.group())
        if enc and enc.group(1).lower() not in (b'utf-8', b'utf8'):
            out.append((WARN, f'XML declaration says encoding="{enc.group(1).decode('latin-1')}"'))
        if ui and stock_data is not None and not sdecl:
            out.append((WARN, '<?xml ...?> declaration; the game copy (like every UI.zip entry) has none'))
    crlf = data.count(b'\r\n')
    lf = data.count(b'\n') - crlf
    if crlf and lf:
        out.append((INFO, f'mixed line endings ({crlf} CRLF, {lf} LF)'))

    # well-formedness, measured against the game's copy: only what the stock file doesn't already do counts
    err = strict_parse(data)
    if err:
        sigs, rest = lenient_scan(data)
        stock_text = stock_data is not None and not _is_binary(stock_data) and stock_data.strip()
        ssigs, srest = lenient_scan(stock_data) if stock_text else ([], None)
        mine = collections.Counter(s for s, _, _ in sigs)
        theirs = collections.Counter(s for s, _, _ in ssigs)
        for sig, n in (mine - theirs).items():
            lines = sorted({ln for s, ln, _ in sigs if s == sig})
            where = ', '.join(map(str, lines[:5])) + (' ...' if len(lines) > 5 else '')
            if stock_text:
                out.append((FAIL, f'{_describe(sig)} at line {where}: new (the game copy has {theirs[sig]}); the game tolerates this kind, but it is an edit mistake'))
            else:
                out.append((WARN, f'{_describe(sig)} at line {where} (the game tolerates this kind in its own files)'))
        if rest:
            if srest and srest[0] == rest[0]:
                out.append((WARN, f'XML error {rest[0]} at line {rest[1]}, col {rest[2]}; the game copy fails the same way (line {srest[1]})'))
            else:
                out.append((FAIL, f'XML error {rest[0]} at line {rest[1]}, col {rest[2]}' +
                            (' (the game copy parses)' if stock_text and not strict_parse(stock_data) else '')))
        carried = sum((mine & theirs).values())
        if carried:
            out.append((INFO, f'{carried} XML quirk(s) carried over from the game copy (strict parsers reject them, the game does not)'))

    # XAML checks that need no other file
    if xaml:
        t = _COMMENT.sub(b'', data)
        st = _COMMENT.sub(b'', stock_data) if stock_text_ok(stock_data) else b''
        kc, sc = collections.Counter(_KEY.findall(t)), collections.Counter(_KEY.findall(st))
        dups = sorted(k.decode() for k, v in kc.items() if v > 1 and v > sc.get(k, 0))
        if dups:
            out.append((FAIL, f'x:Key repeated more often than in the game copy: {", ".join(dups[:6])}' + (' ...' if len(dups) > 6 else '')))
        ub = collections.Counter(_unbalanced(data)) - collections.Counter(_unbalanced(stock_data) if stock_text_ok(stock_data) else [])
        for v in list(ub)[:5]:
            out.append((FAIL, f'unbalanced braces in markup extension: {v}'))
    if stock_text_ok(stock_data):
        r, sr = _root(data), _root(stock_data)
        if r and sr and r != sr:
            out.append((WARN, f'root element <{r}> but the game copy has <{sr}>'))
    return out


def stock_text_ok(stock_data):
    return stock_data is not None and not _is_binary(stock_data) and bool(stock_data.strip())


# ---------------------------------------------------------------- resources over an install set

_KEY_T = re.compile(r'x:Key="([^"]+)"')
_NAME_T = re.compile(r'(?:x:Name|\bName)="([^"]+)"')
_RES_T = re.compile(r'\{(?:StaticResource|DynamicResource)\s+([^}\s]+)\s*\}')
_TGT_T = re.compile(r'(?:Storyboard\.TargetName|TargetName|ElementName)\s*=\s*"?([A-Za-z_][\w.]*)')
_SBREF_T = re.compile(r'BeginStoryboardName="([^"]+)"')
_SBDEF_T = re.compile(r'<(?:local:)?Begin(?:UI)?Storyboard[^>]*x:Name="([^"]+)"|<(?:local:)?Begin(?:UI)?Storyboard[^>]*\bName="([^"]+)"')
_COMMENT_T = re.compile(r'<!--.*?-->', re.S)


def _text(b):
    return _COMMENT_T.sub('', b.decode('utf-8-sig', 'replace'))


class _Facts:
    """What one XAML file defines and uses: keys, resource references, names, storyboard names."""
    __slots__ = ('keys', 'keycount', 'refs', 'names', 'targets', 'sbrefs', 'sbdefs')

    def __init__(self, b):
        t = _text(b)
        kl = _KEY_T.findall(t)
        self.keys = set(kl)
        self.keycount = collections.Counter(kl)
        self.refs = {k for k in _RES_T.findall(t) if not k.startswith('{')}
        self.names = set(_NAME_T.findall(t))
        self.targets = {x for x in _TGT_T.findall(t) if '.' not in x}
        self.sbrefs = set(_SBREF_T.findall(t))
        self.sbdefs = {a or b for a, b in _SBDEF_T.findall(t)}


@functools.lru_cache(maxsize=4096)
def _facts_cached(b):
    return _Facts(b)


@functools.lru_cache(None)
def _zip_xaml(path, mtime):
    with zipfile.ZipFile(path) as z:
        return {n.lower(): (n, z.read(n)) for n in z.namelist() if n.lower().endswith('.xaml')}


def _zip(path):
    return _zip_xaml(os.path.abspath(path), os.path.getmtime(path))


def _mod_json(mod, mods_dir):
    p = os.path.join(mods_dir, mod, 'mod.json')
    try:
        with open(p, encoding='utf-8-sig') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _read(path):
    with open(path, 'rb') as f:
        return f.read()


def _loose_ui(mod, mods_dir):
    base = os.path.join(mods_dir, mod, 'mediapc', 'UI')
    for d, _, fs in os.walk(base):
        for f in fs:
            if f.lower().endswith('.xaml'):
                p = os.path.join(d, f)
                yield os.path.relpath(p, base).replace('\\', '/'), p


def ui_mods(mods_dir=MODS):
    """Mods that ship UI XAML (loose under mediapc/UI, or a mediapc/UI.zip)."""
    out = []
    for m in sorted(os.listdir(mods_dir)):
        if os.path.isfile(os.path.join(mods_dir, m, 'mediapc', 'UI.zip')) or any(True for _ in _loose_ui(m, mods_dir)):
            out.append(m)
    return out


def default_set(changed_mods=(), mods_dir=MODS):
    """What 'A' installs (no variants, retired, optIn or experimental mods), cut down to the UI mods, with
    each changed mod swapped in for its group's member."""
    meta = {m: _mod_json(m, mods_dir) for m in ui_mods(mods_dir)}
    group = {m: (j.get('variantOf') or m) for m, j in meta.items()}
    chosen = {}
    for m, j in sorted(meta.items(), key=lambda kv: (kv[1].get('order', 999), kv[0])):
        if j.get('variantOf') or j.get('retired') or j.get('optIn') or j.get('experimental'):
            continue
        chosen[group[m]] = m
    for m in changed_mods:
        chosen[group.get(m, m)] = m
    return list(chosen.values())


def _mod_of(path, mods_dir):
    """(mod folder, path inside it) for a changed file, or (None, None) when it isn't under mods_dir.
    Takes absolute paths, repo-relative ones (mods/<Mod>/...) and mods_dir-relative ones (<Mod>/...)."""
    p = path
    if not os.path.isabs(p):
        head, _, rest = os.path.normpath(p).replace('\\', '/').partition('/')
        # validate.py hands me repo-relative paths, so drop the mods/ (unless there's a mod called that)
        if head.lower() == 'mods' and rest and not os.path.isdir(os.path.join(mods_dir, head)):
            p = rest
        p = os.path.join(mods_dir, p)
    try:
        rel = os.path.relpath(os.path.abspath(p), os.path.abspath(mods_dir)).replace('\\', '/')
    except ValueError:              # another drive: can't be one of ours
        return None, None
    return (rel.split('/')[0], rel.split('/', 1)[1] if '/' in rel else '') if not rel.startswith('..') else (None, None)


def check_ui_refs(changed=(), mods=None, minimap='auto', mods_dir=MODS, stock_zip=None, scope='all'):
    """Resource checks over the UI the game would load with `mods` installed.

    changed: paths of changed files: repo-relative ('mods/VCCC-Speedo/mediapc/UI/Controls/HUDSpeedometerControl.xaml',
             'mods/VCCC-Minimap/mediapc/UI.zip'), relative to mods_dir ('VCCC-Speedo/mediapc/UI/...') or absolute.
             Only used to pick the default set and to label the output.
    mods:    install set (mod folder names). None = default_set(the mods in `changed`).
    minimap: the mod whose mediapc/UI.zip replaces media/UI.zip ('auto' = the one in `mods`, None = stock).
    scope:   'all' checks every XAML file of the UI the game ends up with, since an override can break a
             stock screen it never touches by dropping a key; 'mods' only checks files that differ from stock.

    fail: StaticResource/DynamicResource/BasedOn key defined nowhere; BeginStoryboardName with no named
          Begin(UI)Storyboard in the file; x:Key repeated more often than in the stock copy; two mods in the
          set shipping the same loose file. warn: TargetName/ElementName not declared in the file (templates
          make this fuzzy). Anything the stock copy of a file already does gets a pass.
    """
    out = []
    cmods = sorted({m for m, _ in (_mod_of(c, mods_dir) for c in changed) if m})
    if mods is None:
        mods = default_set(cmods, mods_dir)
    mods = list(mods)
    stock_zip = stock_zip or _game_media('UI.zip')
    stock = _zip(stock_zip)
    if minimap == 'auto':
        mm = [m for m in mods if os.path.isfile(os.path.join(mods_dir, m, 'mediapc', 'UI.zip'))]
        if len(mm) > 1:
            out.append((FAIL, f'more than one mediapc/UI.zip in the set: {", ".join(mm)}'))
        minimap = mm[-1] if mm else None
    # the game reads mediapc/UI.zip INSTEAD of media/UI.zip, then loose mediapc/UI files on top of it
    if minimap:
        base = _zip(os.path.join(mods_dir, minimap, 'mediapc', 'UI.zip'))
        for low in stock.keys() - base.keys():
            out.append((FAIL, f'{minimap}: mediapc/UI.zip lacks {stock[low][0]} (the game reads that zip instead of media/UI.zip)'))
    else:
        base = stock
    eff = {low: (n, b, minimap if minimap and stock.get(low, (0, None))[1] != b else None) for low, (n, b) in base.items()}
    owner = {}
    for m in mods:
        for rel, p in _loose_ui(m, mods_dir):
            low = rel.lower()
            if low in owner:
                out.append((FAIL, f'{rel} is shipped by both {owner[low]} and {m} (Deploy-Mod refuses that without -Force)'))
            owner[low] = m
            eff[low] = (rel, _read(p), m)

    facts = {low: _facts_cached(b) for low, (_, b, _) in eff.items()}
    all_keys = set().union(*(f.keys for f in facts.values()))
    sfacts = {low: _facts_cached(b) for low, (_, b) in stock.items()}
    stock_keys = set().union(*(f.keys for f in sfacts.values()))

    checked = 0
    for low in sorted(eff):
        rel, b, src = eff[low]
        f = facts[low]
        sf = sfacts.get(low)
        if scope == 'mods' and src is None:
            continue
        checked += 1
        label = f'{src}: {rel}' if src else f'stock {rel}'
        # keys the stock copy uses without defining anywhere resolve through code I can't see: let them be
        exempt = {k for k in sf.refs if k not in stock_keys} if sf else set()
        missing = sorted(k for k in f.refs if k not in all_keys and k not in exempt)
        if missing:
            why = '' if src else ' (a mod override dropped it)'
            out.append((FAIL, f'{label}: missing resource {", ".join(missing[:8])}{" ..." if len(missing) > 8 else ""}{why}'))
        if src is None:
            continue
        sb = sorted(x for x in f.sbrefs if x not in f.sbdefs and not (sf and x in sf.sbrefs))
        if sb:
            out.append((FAIL, f'{label}: BeginStoryboardName without a matching storyboard: {", ".join(sb)}'))
        stock_tgt_missing = {x for x in sf.targets if x not in sf.names} if sf else set()
        tgt = sorted(x for x in f.targets if x not in f.names and x not in stock_tgt_missing)
        if tgt:
            out.append((WARN, f'{label}: names referenced but not declared in this file: {", ".join(tgt[:8])}'))
        dups = sorted(k for k, v in f.keycount.items() if v > 1 and v > (sf.keycount.get(k, 0) if sf else 0))
        if dups:
            out.append((FAIL, f'{label}: x:Key repeated more often than in the stock copy: {", ".join(dups[:6])}'))
    out.append((INFO, f'{checked} XAML file(s) checked against {len(all_keys)} keys; set: {", ".join(mods) or "(none)"}; base: {minimap or "media/UI.zip"}'))
    return out


def _profiles(mods_dir):
    try:
        with open(os.path.join(mods_dir, 'profiles.json'), encoding='utf-8-sig') as f:
            return json.load(f).get('profiles', [])
    except (OSError, ValueError):
        return []


def sets_for_changed(changed_mods, mods_dir=MODS, profiles=True, cross=False):
    """[(label, mods)]: the install sets worth running check_ui_refs on when files of `changed_mods`
    changed. The mod alone (every mod can be installed on its own), the 'A' set with it swapped in, every
    profile that names it or its group (with it swapped in), and with cross=True every DarkMode-group x
    Minimap-group pair."""
    meta = {m: _mod_json(m, mods_dir) for m in ui_mods(mods_dir)}
    group = {m: (j.get('variantOf') or m) for m, j in meta.items()}
    regular = default_set((), mods_dir)
    out, seen = [], set()

    def add(label, s):
        k = frozenset(s)
        if k not in seen:
            seen.add(k)
            out.append((label, list(s)))
    for m in changed_mods:
        if m not in meta:
            continue
        add(f'{m} alone', [m])
        add(f'default set with {m}', default_set([m], mods_dir))
        if profiles:
            for p in _profiles(mods_dir):
                names = []
                for x in p.get('mods', []):
                    names += regular if x == '*' else [x]
                names = [n for n in names if n not in set(p.get('except', []))]
                ui = [n for n in names if n in meta]
                if group[m] in {group[n] for n in ui}:
                    add(f'profile {p.get("name")} with {m}', [n for n in ui if group[n] != group[m]] + [m])
        if cross and group[m] in ('VCCC-DarkMode', 'VCCC-Minimap'):
            other = 'VCCC-Minimap' if group[m] == 'VCCC-DarkMode' else 'VCCC-DarkMode'
            rest = [n for n in regular if group[n] not in ('VCCC-DarkMode', 'VCCC-Minimap')]
            for o in [n for n in meta if group[n] == other] + [None]:
                add(f'{m} + {o or "no " + other}', rest + [m] + ([o] if o else []))
    return out
