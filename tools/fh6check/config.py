"""Installer config checks: every mods/*/mod.json, mods/profiles.json, scripts/lang/*.json, the menu's
$English text table and the L/T calls that use it, every scripts/*.ps1 and tools/**/*.ps1 (pure ASCII, and
it has to get through the Windows PowerShell 5.1 parser), every tools/**/*.py (compile() only, no .pyc
written) and fh6.config.psd1.

    from fh6check.config import check_config, config_paths
    check_config(['mods/VCCC-Speedo/mod.json', 'scripts/lang/de.json'])   # -> [(level, 'file: message'), ...]
    check_config(config_paths(root))                                      # everything this covers

level is 'fail' (breaks the installer or a tool it leans on), 'warn' (wrong or stale, still works) or 'info'.
Cross-file rules (a variantOf target, a profile entry, a translation) get reported when any file they involve
is in the list, so a pre-commit run on one changed file only shows what that file touches.

    check_config(paths, root=None, powershell=True, contents=None)
        contents = {rel path: bytes or None} beats the working tree (staged blobs; None = deleted)
    check_config_detailed(...)   same, as dicts: level, file, message, involved
    parse_json_bytes(b) / check_ps_ascii(b) / check_py_bytes(b, path) / ps_parse(files, menu, callers)
    english_table(text) / ps_scan(text) / text_key_calls(no_comments, 'L'|'T') / placeholders(s)

Standard library only, and read-only: it opens files, it never writes one. With .ps1/.psd1 files in the
list it starts powershell.exe once (no profile, PSModulePath cleared, script via -EncodedCommand, file list
on stdin); powershell=False skips that.
"""
import base64
import bisect
import json
import os
import re
import shutil
import subprocess
import warnings

FAIL, WARN, INFO = 'fail', 'warn', 'info'

# mod.json keys the installer reads (scripts/Mod-Menu.ps1 Get-ModList / Get-LoadingSlots / Get-LoadingThemeNow /
# Get-MenuSongTitle, scripts/FH6.Common.ps1 Assert-ModDeployable / Test-OwnZipLoader, tools/stage_theme.ps1,
# tools/make_loadingscreens_xaml.ps1) and the JSON type each one has to be.
MOD_KEYS = {
    'order': 'int', 'variantOf': 'str', 'optIn': 'bool', 'experimental': 'bool', 'retired': 'bool',
    'title': 'str', 'summary': 'str', 'hint': 'str', 'category': 'str', 'optionLabel': 'str', 'details': 'str',
    'packageSplash': 'bool', 'ownZipLoader': 'bool', 'theme': 'str', 'slots': 'object',
}
LOADING_MOD = 'VCCC-LoadingScreens'
MUSIC_BASE = 'SilentStartMenu'
SLOT_RE = re.compile(r'^pgc36\d\d_loading_\d$')                 # make_loadingscreens_xaml.ps1 / stage_theme.ps1
LANG_CODE_RE = re.compile(r'^[A-Za-z]{2,3}(-[A-Za-z]{4})?$')    # FH6.Common.ps1 Get-FH6Language
LANG_SPECIAL = ('mods', 'hints', 'tips', 'tip_label')
PROFILE_KEYS = ('name', 'summary', 'mods', 'except', 'exact')
DEFAULT_SECTIONS = ('menus', 'map', 'look', 'sound', 'startup')   # Install-Gui.ps1 Build-List $order, if I can't find it
# FH6.Common.ps1 Assert-ModDeployable: the Xbox package files Deploy-Mod refuses at a mod's root
PACKAGE_RE = re.compile(r'^(appxmanifest\.xml|MicrosoftGame\.Config|hash\.manifest|layout_.*\.xml|SplashScreen.*\.png|'
                        r'AppWindowSplash.*\.bmp|StoreLogo.*\.png|Square.*Logo.*\.png)$', re.I)
SPLASH_RE = re.compile(r'^(SplashScreen\.png|AppWindowSplash\.bmp)$', re.I)
MENU_ONLY_PARAMS = {'configpath', 'modspath', 'jsonout'}          # Mod-Menu params that aren't modes
# powershell.exe's own switches, which sit on the same command line as Mod-Menu's
PS_EXE_SWITCHES = {'noprofile', 'executionpolicy', 'file', 'sta', 'noninteractive', 'command', 'encodedcommand', 'windowstyle', 'nologo'}


# ---------------------------------------------------------------------------------------------------- helpers

class _P:
    """One problem: level, the file it's about, the message, and every file it involves (lower-case rel paths)."""
    __slots__ = ('level', 'file', 'msg', 'involved')

    def __init__(self, level, file, msg, involved=()):
        self.level, self.file, self.msg = level, file, msg
        self.involved = {file.lower()} | {i.lower() for i in involved}


def _jtype(v):
    """JSON type name of a parsed value (bool goes first: Python counts True as an int)."""
    if isinstance(v, bool):
        return 'bool'
    if isinstance(v, int):
        return 'int'
    if isinstance(v, float):
        return 'float'
    if isinstance(v, str):
        return 'str'
    if isinstance(v, list):
        return 'array'
    if isinstance(v, dict):
        return 'object'
    return 'null' if v is None else type(v).__name__


def _bad_constant(name):
    # json.loads takes NaN and Infinity unless told otherwise; ConvertFrom-Json doesn't, so I don't either
    raise ValueError(f'{name} is not JSON')


def parse_json_bytes(data):
    """Strict JSON (no NaN/Infinity, no comments, no trailing commas, double quotes only).
    Returns (obj, problems, text): problems are (level, message); obj is None when it doesn't parse."""
    probs = []
    bom = data.startswith(b'\xef\xbb\xbf')
    try:
        text = data[3:].decode('utf-8') if bom else data.decode('utf-8')
    except UnicodeDecodeError as e:
        return None, [(FAIL, f'not valid UTF-8 (byte {e.start}): {e.reason}')], None
    dups = []

    def hook(pairs):
        # PowerShell matches keys case-insensitively, so duplicates count that way too
        seen = {}
        for k, _ in pairs:
            lk = k.lower()
            if lk in seen:
                dups.append((seen[lk], k))
            seen[lk] = k
        return dict(pairs)
    try:
        obj = json.loads(text, object_pairs_hook=hook, parse_constant=_bad_constant)
    except ValueError as e:
        return None, [(FAIL, f'not strict JSON: {e}')], text
    for a, b in dups:
        if a == b:
            probs.append((WARN, f'key "{b}" appears twice; only the last value counts (PowerShell and Python agree on that)'))
        else:
            probs.append((FAIL, f'keys "{a}" and "{b}" differ only in case: ConvertFrom-Json refuses the whole file '
                                f'(PowerShell 5.1 and 7)'))
    return obj, probs, text


def _line_of(text, pos):
    return text.count('\n', 0, pos) + 1


def _nonascii_lines(text):
    return [i for i, line in enumerate(text.split('\n'), 1) if any(ord(c) > 127 for c in line)]


def _fmt_lines(lines, limit=8):
    s = ', '.join(str(x) for x in lines[:limit])
    return s + (f' (+{len(lines) - limit} more)' if len(lines) > limit else '')


def placeholders(s):
    """Item indices of a .NET composite format string ({0}, {1,5}, {2:x}; {{ and }} are literal braces).
    None when the braces don't parse (PowerShell's -f would throw)."""
    out = set()
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == '{':
            if i + 1 < n and s[i + 1] == '{':
                i += 2
                continue
            j = s.find('}', i)
            if j < 0:
                return None
            m = re.fullmatch(r'\s*(\d+)\s*(,\s*-?\d+\s*)?(:[^{}]*)?', s[i + 1:j])
            if not m:
                return None
            out.add(int(m.group(1)))
            i = j + 1
            continue
        if c == '}':
            if i + 1 < n and s[i + 1] == '}':
                i += 2
                continue
            return None
        i += 1
    return out


# ------------------------------------------------------------------------------------- PowerShell source scan

def _herestart(text, j):
    """True when only spaces/tabs sit between j and the line end: a here-string opener has to end its line."""
    n = len(text)
    while j < n and text[j] in ' \t':
        j += 1
    return j < n and text[j] in '\r\n'


_CODE_STOP = re.compile(r"[#<@'\"`()]")
_DQ_STOP = re.compile(r'[`"$\n]')
_NOT_NL = re.compile(r'[^\r\n]')


def _blank_runs(text, kind, pattern):
    """text with every run whose kind bytes match pattern turned into spaces (line breaks kept, so lines still count)."""
    out, last = [], 0
    for m in re.finditer(pattern, bytes(kind)):
        out.append(text[last:m.start()])
        out.append(_NOT_NL.sub(' ', text[m.start():m.end()]))
        last = m.end()
    out.append(text[last:])
    return ''.join(out)


def ps_scan(text):
    """A light PowerShell lexer, just enough to tell code, comments and strings apart (the real parse happens in
    powershell.exe). Returns (no_comments, code_only, sq_literals):
    no_comments: the text with comments blanked; code_only: comments and string literals blanked (code inside
    "$( )" stays); both keep length and line breaks. sq_literals: [(line, value)] of single-quoted strings in code."""
    n = len(text)
    kind = bytearray(n)            # 0 code, 1 comment, 2 string
    modes, depth = ['code'], [0]   # depth: paren depth of each code level; None for string levels
    lits = []
    nl = [m.start() for m in re.finditer('\n', text)]
    i = 0
    while i < n:
        mode = modes[-1]
        if mode == 'code':
            m = _CODE_STOP.search(text, i)
            if not m:
                break
            i = m.start()
        else:
            m = _DQ_STOP.search(text, i)
            j = m.start() if m else n
            kind[i:j] = b'\x02' * (j - i)
            if not m:
                break
            i = j
        c = text[i]
        if mode == 'code':
            # '#' only opens a comment at the start of a token: a#b is one word to PowerShell
            if c == '#' and (i == 0 or text[i - 1] in ' \t\r\n;(){}|=,&'):
                j = text.find('\n', i)
                j = n if j < 0 else j
                kind[i:j] = b'\x01' * (j - i)
                i = j
                continue
            if c == '<' and text.startswith('<#', i):
                j = text.find('#>', i + 2)
                j = n if j < 0 else j + 2
                kind[i:j] = b'\x01' * (j - i)
                i = j
                continue
            if c == '@' and i + 1 < n and text[i + 1] in '\'"' and _herestart(text, i + 2):
                if text[i + 1] == "'":
                    j = text.find("\n'@", i + 2)
                    j = n if j < 0 else j + 3
                    kind[i:j] = b'\x02' * (j - i)
                    i = j
                    continue
                kind[i:i + 2] = b'\x02\x02'
                modes.append('hdq')
                depth.append(None)
                i += 2
                continue
            if c == "'":
                j = i + 1
                while j < n:
                    if text[j] == "'":
                        if j + 1 < n and text[j + 1] == "'":
                            j += 2
                            continue
                        break
                    j += 1
                j = min(j + 1, n)
                kind[i:j] = b'\x02' * (j - i)
                lits.append((bisect.bisect_left(nl, i) + 1, text[i + 1:j - 1].replace("''", "'")))
                i = j
                continue
            if c == '"':
                kind[i] = 2
                modes.append('dq')
                depth.append(None)
                i += 1
                continue
            if c == '`':                                   # a backtick escapes whatever comes next
                i += 2
                continue
            if c == '(':
                depth[-1] += 1
            elif c == ')':
                if len(modes) > 1 and depth[-1] == 0:      # end of a "$( )" inside a string
                    kind[i] = 2
                    modes.pop()
                    depth.pop()
                    i += 1
                    continue
                depth[-1] -= 1
            i += 1
            continue
        kind[i] = 2                                        # inside "..." or @"..."@
        if c == '`':
            if i + 1 < n:
                kind[i + 1] = 2
            i += 2
            continue
        if mode == 'dq' and c == '"':
            if i + 1 < n and text[i + 1] == '"':
                kind[i + 1] = 2
                i += 2
                continue
            modes.pop()
            depth.pop()
            i += 1
            continue
        if mode == 'hdq' and c == '\n' and text.startswith('"@', i + 1):
            kind[i + 1:i + 3] = b'\x02\x02'
            modes.pop()
            depth.pop()
            i += 3
            continue
        if c == '$' and text.startswith('$(', i):
            kind[i + 1] = 2
            modes.append('code')
            depth.append(0)
            i += 2
            continue
        i += 1
    return _blank_runs(text, kind, rb'\x01+'), _blank_runs(text, kind, rb'[\x01\x02]+'), lits


def _match_close(code, pos, open_ch, close_ch):
    """Index of the bracket closing the one at pos (code must have strings/comments blanked), or -1."""
    d = 0
    for i in range(pos, len(code)):
        if code[i] == open_ch:
            d += 1
        elif code[i] == close_ch:
            d -= 1
            if d == 0:
                return i
    return -1


# L or T plus its first argument: a quoted string, a ( expression, a variable or a bareword
_CALL_RE = re.compile(r"(?<![\w$.\-\[])(?P<fn>[LT])[ \t]+(?P<arg>'(?:[^'\n]|'')*'|\"(?:[^\"`\n]|`.)*\"|\(|\$[\w.:\[\]]+|[A-Za-z_]\w*)")


def text_key_calls(nc, fn):
    """Calls of the menu text function fn ('L' or 'T') in comment-free source: [(line, key or None, raw)]
    (key None = built at run time)."""
    out = []
    for m in _CALL_RE.finditer(nc):
        if m.group('fn') != fn:
            continue
        k = m.start() - 1
        while k >= 0 and nc[k] in ' \t':
            k -= 1
        if k >= 0 and nc[k] not in '({;|=\r\n':
            continue                                       # not in command position (an argument named L, ...)
        arg = m.group('arg')
        line = _line_of(nc, m.start())
        if arg.startswith("'"):
            out.append((line, arg[1:-1].replace("''", "'"), m.group(0)))
        elif arg.startswith('"'):
            out.append((line, None if ('$' in arg or '`' in arg) else arg[1:-1], m.group(0)))
        elif arg == '(' or arg.startswith('$'):
            end = nc.find('\n', m.start())
            out.append((line, None, nc[m.start():end if end > 0 else len(nc)].strip()))
        else:
            out.append((line, arg, m.group(0)))            # a bareword is a string argument in PowerShell
    return out


def english_table(text):
    """$English = @{ key = 'text' ... } from Mod-Menu.ps1: (dict key -> text, dict key -> line, problems)."""
    m = re.search(r'^\$English\s*=\s*@\{[ \t]*\r?$(.*?)^\}[ \t]*\r?$', text, re.M | re.S)
    if not m:
        return None, {}, [(FAIL, '$English = @{ ... } table not found; every menu text key check is off')]
    start = _line_of(text, m.start(1))
    table, lines, probs, seen = {}, {}, [], {}
    # the menu keeps it to one key per line, so a line scan does it; anything fancier gets a warning, not a guess
    for off, raw in enumerate(m.group(1).split('\n')):
        s = raw.strip()
        if not s or s.startswith('#'):
            continue
        mm = re.fullmatch(r"([A-Za-z_]\w*)\s*=\s*'((?:[^']|'')*)'(\s*#.*)?", s)
        ln = start + off
        if not mm:
            probs.append((WARN, f"line {ln}: not a plain key = 'text' line, so it isn't checked: {s[:80]}"))
            continue
        k, v = mm.group(1), mm.group(2).replace("''", "'")
        if k.lower() in seen:
            probs.append((FAIL, f'line {ln}: key {k} is already on line {seen[k.lower()]} (PowerShell: "Duplicate keys '
                                f'are not allowed in hash literals", the menu won\'t start)'))
        seen[k.lower()] = ln
        table[k], lines[k] = v, ln
        if placeholders(v) is None:
            probs.append((FAIL, f"line {ln}: {k}: braces in '{v}' don't parse as a -f format (L throws)"))
    return table, lines, probs


# ------------------------------------------------------------------------------------------- the repo model

def find_root(paths):
    """The repo root (the folder with scripts\\Mod-Menu.ps1 and mods\\): walks up from each path, then from this
    file, which sits two levels below it in tools\\fh6check\\."""
    starts = [os.path.abspath(p) for p in paths] + [os.path.abspath(__file__)]
    for s in starts:
        d = s if os.path.isdir(s) else os.path.dirname(s)
        while True:
            if os.path.isfile(os.path.join(d, 'scripts', 'Mod-Menu.ps1')) and os.path.isdir(os.path.join(d, 'mods')):
                return d
            up = os.path.dirname(d)
            if up == d:
                break
            d = up
    raise FileNotFoundError('no repo root (a folder with scripts\\Mod-Menu.ps1 and mods\\) above ' + ', '.join(paths[:3]))


def classify(rel):
    """Which check a repo-relative path gets: 'modjson', 'profiles', 'lang', 'ps1', 'psd1', 'py' or None."""
    low = rel.replace('\\', '/').lower()
    parts = low.split('/')
    if len(parts) == 3 and parts[0] == 'mods' and parts[2] == 'mod.json':
        return 'modjson'
    if low == 'mods/profiles.json':
        return 'profiles'
    if len(parts) == 3 and parts[0] == 'scripts' and parts[1] == 'lang' and low.endswith('.json'):
        return 'lang'
    if low.endswith('.ps1') and ((len(parts) == 2 and parts[0] == 'scripts') or parts[0] == 'tools'):
        return 'ps1'
    if low == 'fh6.config.psd1':
        return 'psd1'
    if low.endswith('.py') and parts[0] == 'tools' and '__pycache__' not in parts:
        return 'py'
    return None


def config_paths(root):
    """Every file check_config covers (rel paths, forward slashes)."""
    out = []
    mods = os.path.join(root, 'mods')
    for name in sorted(os.listdir(mods)):
        if os.path.isfile(os.path.join(mods, name, 'mod.json')):
            out.append(f'mods/{name}/mod.json')
    if os.path.isfile(os.path.join(mods, 'profiles.json')):
        out.append('mods/profiles.json')
    lang = os.path.join(root, 'scripts', 'lang')
    if os.path.isdir(lang):
        out += [f'scripts/lang/{f}' for f in sorted(os.listdir(lang)) if f.lower().endswith('.json')]
    out += [f'scripts/{f}' for f in sorted(os.listdir(os.path.join(root, 'scripts'))) if f.lower().endswith('.ps1')]
    for dp, dn, fn in os.walk(os.path.join(root, 'tools')):
        dn[:] = sorted(d for d in dn if d != '__pycache__')
        for f in sorted(fn):
            if f.lower().endswith(('.ps1', '.py')):
                out.append(os.path.relpath(os.path.join(dp, f), root).replace('\\', '/'))
    if os.path.isfile(os.path.join(root, 'fh6.config.psd1')):
        out.append('fh6.config.psd1')
    return out


def _hidden(entry):
    """Hidden the way Deploy-Mod sees it: the Windows hidden attribute (a leading dot where there are no attributes)."""
    try:
        return bool(entry.stat(follow_symlinks=False).st_file_attributes & 2)   # FILE_ATTRIBUTE_HIDDEN
    except (AttributeError, OSError):
        return entry.name.startswith('.') and entry.name != '.gitkeep'


def _deployable(moddir, want_all=False):
    """Files Get-ModFiles would deploy (README.md, mod.json, .gitkeep and hidden files/folders skipped).
    Stops at the first one unless want_all."""
    out, stack = [], [moddir]
    while stack:
        d = stack.pop()
        try:
            it = list(os.scandir(d))
        except OSError:
            continue
        for e in it:
            if _hidden(e):
                continue
            if e.is_dir(follow_symlinks=False):
                stack.append(e.path)
            elif e.name not in ('README.md', 'mod.json', '.gitkeep'):
                out.append(os.path.relpath(e.path, moddir))
                if not want_all:
                    return out
    return out


class _Mod:
    """One mods\\<name> folder and its mod.json."""

    def __init__(self, root, name, readb):
        self.name = name
        self.dir = os.path.join(root, 'mods', name)
        self.rel = f'mods/{name}/mod.json'
        raw = readb(self.rel)
        self.has_json = raw is not None
        self.data, self.text, self.parse_probs, self.raw = {}, None, [], raw or b''
        self.ok = True
        if self.has_json:
            obj, self.parse_probs, self.text = parse_json_bytes(self.raw)
            if not isinstance(obj, dict):
                self.ok = False
                if obj is not None:
                    self.parse_probs.append((FAIL, 'top level is not a JSON object'))
            else:
                self.data = obj
        self._listed = self._files = None

    def get(self, key, typ):
        """data[key] when it has JSON type typ, else None."""
        v = self.data.get(key)
        return v if _jtype(v) == typ else None

    @property
    def variant_of(self):
        return self.get('variantOf', 'str') or None

    @property
    def retired(self):
        return self.get('retired', 'bool') is True

    @property
    def experimental(self):
        return self.get('experimental', 'bool') is True

    @property
    def opt_in(self):
        return self.get('optIn', 'bool') is True

    @property
    def title(self):
        return self.get('title', 'str') or self.name

    @property
    def listed(self):
        """Get-ModList shows a folder only when it deploys something (or has an install record)."""
        if self._listed is None:
            self._listed = bool(_deployable(self.dir))
        return self._listed

    @property
    def files(self):
        if self._files is None:
            self._files = _deployable(self.dir, want_all=True)
        return self._files

    @property
    def has_dll(self):
        return any(f.lower().endswith(('.dll', '.asi', '.exe')) for f in self.files)


class _Model:
    """What the cross-file rules need: every mod, the $English table, the window's sections, the language files,
    the English tip count and the storyboards."""

    def __init__(self, root, contents=None):
        self.root = root
        # rel path (lower case, forward slashes) -> bytes, or None for "deleted": beats the working tree (staged blobs)
        self.contents = {k.replace('\\', '/').lower(): v for k, v in (contents or {}).items()}
        self.mods = {}
        mdir = os.path.join(root, 'mods')
        names = {n for n in os.listdir(mdir) if os.path.isdir(os.path.join(mdir, n))}
        for k in self.contents:
            parts = k.split('/')
            if len(parts) == 3 and parts[0] == 'mods' and parts[2] == 'mod.json' and not any(n.lower() == parts[1] for n in names):
                names.add(parts[1])
        for name in sorted(names):
            self.mods[name] = _Mod(root, name, self.readb)
        self.menu_rel, self.gui_rel, self.common_rel = 'scripts/Mod-Menu.ps1', 'scripts/Install-Gui.ps1', 'scripts/FH6.Common.ps1'
        self.loadxaml_rel = 'tools/make_loadingscreens_xaml.ps1'
        self._scans = {}
        self.menu_text = self._read(self.menu_rel)
        self.gui_text = self._read(self.gui_rel)
        self.english, self.english_lines, self.english_probs = english_table(self.menu_text or '')
        if self.menu_text is None:
            self.english_probs = [(FAIL, 'scripts/Mod-Menu.ps1 missing')]
        self.english = self.english or {}
        self.sections = self._sections()
        self.lang = {}
        ldir = os.path.join(root, 'scripts', 'lang')
        lfiles = set(os.listdir(ldir)) if os.path.isdir(ldir) else set()
        lfiles |= {k.split('/')[2] for k in self.contents if k.startswith('scripts/lang/') and k.count('/') == 2
                   and not any(f.lower() == k.split('/')[2] for f in lfiles)}
        if lfiles:
            for f in sorted(lfiles):
                if f.lower().endswith('.json'):
                    raw = self.readb(f'scripts/lang/{f}')
                    if raw is None:
                        continue
                    obj, probs, text = parse_json_bytes(raw)
                    self.lang[f[:-5]] = {'rel': f'scripts/lang/{f}', 'raw': raw, 'data': obj if isinstance(obj, dict) else None,
                                         'probs': probs + ([(FAIL, 'top level is not a JSON object')] if obj is not None and not isinstance(obj, dict) else []),
                                         'text': text}
        self.tips_en = self._english_tips()
        self.storyboards = self._storyboards()

    def scan(self, rel):
        """ps_scan of a repo file, cached: (no_comments, code_only, sq_literals), or None when it's missing."""
        if rel not in self._scans:
            t = self._read(rel)
            self._scans[rel] = ps_scan(t) if t is not None else None
        return self._scans[rel]

    def readb(self, rel):
        """Bytes of a repo file: the override from contents if there is one, else the working tree; None = missing."""
        k = rel.replace('\\', '/').lower()
        if k in self.contents:
            return self.contents[k]
        p = os.path.join(self.root, rel)
        return open(p, 'rb').read() if os.path.isfile(p) else None

    def _read(self, rel):
        b = self.readb(rel)
        return None if b is None else b.decode('utf-8-sig', 'replace')

    def _sections(self):
        """The window's sections, in order ($order in Install-Gui.ps1)."""
        if self.gui_text:
            nc, co, lits = self.scan(self.gui_rel)
            m = re.search(r"\$order\s*=\s*((?:'[^']*'\s*,\s*)+'[^']*')", nc)
            if m:
                return tuple(x for x in re.findall(r"'([^']*)'", m.group(1)) if x)
        return DEFAULT_SECTIONS

    def _english_tips(self):
        """How many English loading tips make_loadingscreens_xaml.ps1 has (None when I can't tell)."""
        t = self._read(self.loadxaml_rel)
        if not t:
            return None
        m = re.search(r'\[string\[\]\]\$Tips\s*=\s*@\((.*?)\n\s*\)\s*,', t, re.S)
        return len(re.findall(r"'(?:[^']|'')*'", m.group(1))) if m else None

    def _storyboards(self):
        """tools/storyboards: theme name -> the slot it was made for."""
        out = {}
        d = os.path.join(self.root, 'tools', 'storyboards')
        if os.path.isdir(d):
            for f in os.listdir(d):
                if f.lower().endswith('.json'):
                    try:
                        j = json.loads(open(os.path.join(d, f), 'rb').read().decode('utf-8-sig'))
                        out[str(j.get('name'))] = str(j.get('slot'))
                    except (ValueError, OSError, AttributeError):
                        pass
        return out

    def base_of(self, m):
        return self.mods.get(m.variant_of) if m.variant_of else None


# ------------------------------------------------------------------------------------------------ mod.json

def _check_mods(M, out):
    """Every mod.json: strict JSON, key names and types, then how the menu and the window will treat the mod."""
    names_lower = {n.lower(): n for n in M.mods}
    canon = {k.lower(): k for k in MOD_KEYS}
    titles = {}
    for name, m in M.mods.items():
        rel = m.rel
        if not m.has_json:
            if m.listed:
                out.append(_P(WARN, rel, 'no mod.json, so the menu lists this folder with defaults: order 1000 ("qol + extras"), '
                                         'window section "Other", the README line as summary, and not a variant of anything'))
            continue
        for lvl, msg in m.parse_probs:
            extra = ''
            if lvl == FAIL and msg.startswith('not strict JSON'):
                extra = (' (Windows PowerShell 5.1 rejects comments and trailing commas too; when ConvertFrom-Json throws, '
                         'Get-ModList swallows it and drops every key: order 1000, not retired, not a variant, not opt-in; '
                         'set_summary.py / set_hint.py can\'t load the file at all)')
            elif lvl == FAIL and 'differ only in case' in msg:
                extra = ' -> Get-ModList swallows the error and drops every key: order 1000, not retired, not a variant, not opt-in'
            elif lvl == FAIL and msg.startswith('not valid UTF-8'):
                extra = ' (Windows PowerShell reads it as ANSI and shows mojibake; Python tools stop on it)'
            out.append(_P(lvl, rel, msg + extra))
        if not m.ok:
            continue
        raw = m.raw
        if raw.startswith(b'\xef\xbb\xbf'):
            out.append(_P(WARN, rel, 'starts with a UTF-8 BOM: PowerShell reads it fine, but tools/set_summary.py and '
                                     'set_hint.py (json.load, encoding utf-8) stop with "Unexpected UTF-8 BOM"'))
        if any(b > 0x7f for b in raw[3 if raw.startswith(b'\xef\xbb\xbf') else 0:]):
            out.append(_P(WARN, rel, f'raw non-ASCII on line(s) {_fmt_lines(_nonascii_lines(m.text))}: Windows PowerShell 5.1 '
                                     f'reads mod.json as ANSI (Get-ModList: Get-Content without -Encoding), so the menu and '
                                     f'the window show mojibake; write \\uXXXX escapes (set_summary.py writes raw UTF-8)'))
        d = m.data
        for k, v in d.items():
            want = MOD_KEYS.get(k)
            if want is None:
                if k.lower() in canon:
                    out.append(_P(WARN, rel, f'key "{k}" should be "{canon[k.lower()]}": PowerShell matches it anyway '
                                             f'(case-insensitive), Python tools reading mod.json don\'t'))
                    want = MOD_KEYS[canon[k.lower()]]
                else:
                    out.append(_P(WARN, rel, f'unknown key "{k}" (nothing reads it; a typo?)'))
                    continue
            got = _jtype(v)
            if got != want:
                why = {'bool': 'PowerShell treats any non-empty string as true ("false" included)',
                       'int': 'Get-ModList does [int]$j.order first; a value it can\'t convert throws and the catch drops '
                              'variantOf/optIn/experimental/retired too; a fraction gets rounded',
                       'str': 'it gets stringified',
                       'object': 'it must map slot -> theme'}[want]
                out.append(_P(FAIL, rel, f'"{k}" is {got}, should be {want}: {why}'))
            elif want == 'str' and not v.strip():
                out.append(_P(WARN, rel, f'"{k}" is empty: the installer treats that as if the key weren\'t there'))
        # a name or slot with raw non-ASCII in it never matches an ASCII folder, but the warning above covers that

        # variant groups
        vo = d.get('variantOf') if isinstance(d.get('variantOf'), str) and d.get('variantOf').strip() else None
        if vo:
            base = M.mods.get(vo)
            if vo == name:
                out.append(_P(FAIL, rel, 'variantOf names the mod itself'))
            elif base is None:
                hint = f' (did you mean {names_lower[vo.lower()]}? names are case-sensitive here)' if vo.lower() in names_lower else ''
                out.append(_P(FAIL, rel, f'variantOf "{vo}": no such folder in mods\\{hint}; the group has no base, so '
                                         f'"A" never installs it and it can sit next to the real base mod',
                              [f'mods/{vo}/mod.json']))
            else:
                if base.variant_of:
                    out.append(_P(FAIL, rel, f'variantOf "{vo}", which is itself a variant of "{base.variant_of}": groups '
                                             f'are one level deep, so this ends up in a separate group and both can be '
                                             f'installed over the same files', [base.rel]))
                if not base.has_json:
                    pass
                elif not base.listed:
                    out.append(_P(WARN, rel, f'base "{vo}" deploys nothing, so the menu doesn\'t list it and this variant '
                                             f'shows up as its own entry ("A" skips variants)', [base.rel]))
                if base.retired and not m.retired:
                    out.append(_P(WARN, rel, f'base "{vo}" is retired but this variant isn\'t: once the base is uninstalled '
                                             f'the group has no base entry and "A" / profile "*" never pick it', [base.rel]))
                bo, mo = base.get('order', 'int'), m.get('order', 'int')
                if bo is not None and mo is not None and bo != mo and not m.retired:
                    out.append(_P(INFO, rel, f'order {mo} differs from base {vo} ({bo}): menu placement and install order '
                                             f'follow each mod\'s own order', [base.rel]))
                cat, bcat = d.get('category'), base.get('category', 'str')
                if isinstance(cat, str) and cat and not m.retired:
                    if cat == bcat:
                        out.append(_P(INFO, rel, f'category "{cat}" on a variant is ignored (the window files the group '
                                                 f'under its base\'s category)', [base.rel]))
                    else:
                        out.append(_P(WARN, rel, f'category "{cat}" on a variant is ignored: the window files the group '
                                                 f'under its base\'s category ({bcat or "none = Other"})', [base.rel]))
        # category / section
        cat = d.get('category')
        if isinstance(cat, str) and cat and cat not in M.sections:
            out.append(_P(WARN, rel, f'category "{cat}" isn\'t a window section ({", ".join(M.sections)}): it lands in "Other"'))
        if not vo and not m.retired and m.listed and not (isinstance(cat, str) and cat):
            out.append(_P(WARN, rel, 'no "category": the window puts this mod in the "Other" section'))
        if not m.retired and m.listed and not (isinstance(d.get('summary'), str) and d['summary'].strip()):
            out.append(_P(INFO, rel, 'no "summary": the menu shows the README\'s first line, which no language file translates'))
        # loading screens: theme + slots
        if name == LOADING_MOD:
            _check_loading(M, m, out)
        else:
            for k in ('theme', 'slots'):
                if k in d:
                    out.append(_P(WARN, rel, f'"{k}" is only read for {LOADING_MOD}'))
        # menu songs: Now Playing card
        if vo == MUSIC_BASE and not m.retired:
            if not name.startswith('VCCC-MenuMusic-'):
                out.append(_P(WARN, rel, f'menu song folder should be named VCCC-MenuMusic-*: the Now Playing card looks '
                                         f'for install records named like that (Get-MenuSongTitle)'))
            t = d.get('title')
            if not (isinstance(t, str) and ' - ' in t):
                out.append(_P(WARN, rel, 'menu song without an "Artist - Title" title: the Now Playing card stays empty'))
        # package files / packageSplash (Assert-ModDeployable matches the relative path, so only the mod's root counts)
        if m.listed:
            try:
                top = [e.name for e in os.scandir(m.dir) if e.is_file() and not _hidden(e)
                       and e.name not in ('README.md', 'mod.json', '.gitkeep')]
            except OSError:
                top = []
            splash_ok = d.get('packageSplash') is True
            blocked = [f for f in top if PACKAGE_RE.match(f) and not (splash_ok and SPLASH_RE.match(f))]
            if blocked:
                out.append(_P(FAIL, rel, f'ships Xbox package file(s) {", ".join(blocked)}: Deploy-Mod refuses the mod'
                                         + ('' if splash_ok else ' (only SplashScreen.png / AppWindowSplash.bmp, and only '
                                                                 'with "packageSplash": true)')))
            if splash_ok and not any(SPLASH_RE.match(f) for f in top):
                out.append(_P(INFO, rel, '"packageSplash": true but no SplashScreen.png / AppWindowSplash.bmp at the mod\'s root'))
        elif not m.retired:
            out.append(_P(INFO, rel, 'deploys nothing yet (payload not built or not checked out), so the menu doesn\'t list it'))
        # titles: plans and the confirm dialog only show those
        if m.listed and not m.retired:
            titles.setdefault(m.title.lower(), []).append(name)
    for t, names in titles.items():
        if len(names) > 1:
            out.append(_P(WARN, M.mods[names[0]].rel, f'{", ".join(names)} share the menu title "{M.mods[names[0]].title}": '
                                                      f'plans and the confirm dialog only show titles',
                          [M.mods[n].rel for n in names]))
    _check_mentions(M, out)


def _check_loading(M, m, out):
    """VCCC-LoadingScreens' "theme" and "slots" against the slot names, the storyboards and the videos it ships."""
    rel, d = m.rel, m.data
    slots = d.get('slots') if isinstance(d.get('slots'), dict) else {}
    theme = d.get('theme')
    if isinstance(theme, str) and theme:
        if not SLOT_RE.match(theme):
            out.append(_P(FAIL, rel, f'"theme" "{theme}" isn\'t a loading video slot (pgc36NN_loading_N): '
                                     f'make_loadingscreens_xaml.ps1 throws, so Loading.xaml can\'t be rebuilt',
                          [M.loadxaml_rel]))
        elif slots and theme not in slots:
            out.append(_P(WARN, rel, f'"theme" "{theme}" has no entry in "slots": the menu falls back to the storyboard '
                                     f'whose home slot it is'))
    vids = os.path.join(m.dir, 'mediapc', 'UI', 'videos')
    for slot, nm in slots.items():
        if not SLOT_RE.match(slot):
            out.append(_P(WARN, rel, f'"slots" key "{slot}" isn\'t a loading video slot (pgc36NN_loading_N)'))
            continue
        if not isinstance(nm, str):
            continue
        if M.storyboards and nm not in M.storyboards:
            out.append(_P(WARN, rel, f'"slots": {slot} holds "{nm}", but tools/storyboards has no theme of that name'))
        elif M.storyboards and M.storyboards[nm] != slot:
            out.append(_P(WARN, rel, f'"slots": {slot} holds "{nm}", whose storyboard says its slot is {M.storyboards[nm]}'))
        missing = [p for p in (os.path.join(vids, slot + '.bk2'), os.path.join(vids, 'hires', slot + '.bk2')) if not os.path.isfile(p)]
        if missing:
            out.append(_P(INFO, rel, f'"slots": no {", ".join(os.path.relpath(p, m.dir) for p in missing)} in the mod '
                                     f'(that slot plays the game\'s own video)'))


def _check_mentions(M, out):
    """A live mod's summary or hint naming something that only exists as a retired mod (prose, so info only)."""
    live_names, retired_names = set(), {}
    for m in M.mods.values():
        if not m.has_json or not m.ok:
            continue
        cands = {m.name, m.title}
        cands |= {c[5:] for c in list(cands) if c.startswith('VCCC-')}
        base = M.base_of(m)
        if base and m.title.startswith(base.title + '-'):
            cands.add(m.title[len(base.title) + 1:])
        if m.retired:
            for c in cands:
                retired_names.setdefault(c, []).append(m.name)
        else:
            live_names |= cands
    only_retired = {c: v for c, v in retired_names.items() if c not in live_names}
    for m in M.mods.values():
        if not m.ok or m.retired or not m.listed:
            continue
        for key in ('summary', 'hint'):
            s = m.data.get(key)
            if not isinstance(s, str):
                continue
            # a name-shaped token (CarArrow, Glass-Light) anywhere, a plain word ("Glass") only right after "try"
            toks = {t for t in re.findall(r'[A-Za-z][\w-]*[A-Za-z0-9]', s) if re.search(r'[a-z][A-Z]|-', t)}
            toks |= set(re.findall(r'(?i:\btry)\s+([A-Z][\w-]*[A-Za-z0-9])', s))
            for tok in toks:
                if tok in only_retired:
                    out.append(_P(INFO, m.rel, f'{key} mentions "{tok}", which is only the name of retired '
                                               f'{", ".join(only_retired[tok])} (stale text?)',
                                  [f'mods/{n}/mod.json' for n in only_retired[tok]]))


# -------------------------------------------------------------------------------------------- profiles.json

def _check_profiles(M, out):
    """mods/profiles.json against the mods it names, plus the legend line that spells out the profile names."""
    rel = 'mods/profiles.json'
    raw = M.readb(rel)
    if raw is None:
        out.append(_P(INFO, rel, 'no profiles.json: P and K have nothing to offer'))
        return
    obj, probs, text = parse_json_bytes(raw)
    for lvl, msg in probs:
        out.append(_P(lvl, rel, msg + (' -> the menu says "profiles.json can\'t be read" and offers no profiles' if lvl == FAIL else '')))
    if obj is None:
        return
    if raw.startswith(b'\xef\xbb\xbf'):
        out.append(_P(INFO, rel, 'starts with a UTF-8 BOM (fine for the menu, which reads it as UTF-8)'))
    if not isinstance(obj, dict) or not isinstance(obj.get('profiles'), list):
        out.append(_P(FAIL, rel, 'needs a top-level object with a "profiles" array; the menu finds no profiles'))
        return
    for k in obj:
        if k != 'profiles' and not k.startswith('_'):
            out.append(_P(WARN, rel, f'unknown top-level key "{k}" (only "profiles" is read; "_..." keys are notes)'))
    names = {}
    for i, prof in enumerate(obj['profiles'], 1):
        if not isinstance(prof, dict):
            out.append(_P(FAIL, rel, f'profile #{i} is not an object'))
            continue
        pname = prof.get('name')
        label = f'profile "{pname}"' if isinstance(pname, str) and pname else f'profile #{i}'
        if not (isinstance(pname, str) and pname.strip()):
            out.append(_P(WARN, rel, f'{label} has no "name": the menu drops it'))
        else:
            if pname.lower() in names:
                out.append(_P(WARN, rel, f'{label} is listed twice (#{names[pname.lower()]} and #{i}); K and the window take the first'))
            names.setdefault(pname.lower(), i)
        for k in prof:
            if k not in PROFILE_KEYS:
                out.append(_P(WARN, rel, f'{label}: unknown key "{k}" (read: {", ".join(PROFILE_KEYS)})'))
        if 'exact' in prof and not isinstance(prof['exact'], bool):
            out.append(_P(FAIL, rel, f'{label}: "exact" is {_jtype(prof["exact"])}, should be bool (any non-empty string counts as true)'))
        if not isinstance(prof.get('summary'), str) or not prof.get('summary', '').strip():
            out.append(_P(INFO, rel, f'{label}: no "summary" (the menu and the window show it under the name)'))
        mods = prof.get('mods')
        if mods is None:
            out.append(_P(FAIL, rel, f'{label}: no "mods": it would remove every installed mod; write "mods": [] if that\'s the idea'))
            mods = []
        elif not isinstance(mods, list) or not all(isinstance(x, str) for x in mods):
            out.append(_P(FAIL, rel, f'{label}: "mods" must be an array of mod folder names (or "*")'))
            mods = [x for x in mods if isinstance(x, str)] if isinstance(mods, list) else []
        exc = prof.get('except', [])
        if not isinstance(exc, list) or not all(isinstance(x, str) for x in exc):
            out.append(_P(WARN, rel, f'{label}: "except" must be an array of names or "@dll"'))
            exc = [x for x in exc if isinstance(x, str)] if isinstance(exc, list) else []
        seen_groups = {}
        for nm in mods:
            if nm == '*':
                continue
            m = M.mods.get(nm)
            inv = [f'mods/{nm}/mod.json']
            if m is None:
                close = [n for n in M.mods if n.lower() == nm.lower()]
                out.append(_P(FAIL, rel, f'{label} names "{nm}": no such mod folder{" (case: " + close[0] + ")" if close else ""}; '
                                         f'the plan skips it ("isn\'t in mods\\")', inv))
                continue
            if m.retired:
                out.append(_P(FAIL, rel, f'{label} names retired "{nm}": retired mods never count as wanted, so the plan '
                                         f'skips it ("isn\'t in mods\\") and takes it off if it\'s installed', inv))
                continue
            if not m.listed:
                out.append(_P(WARN, rel, f'{label} names "{nm}", which deploys nothing right now (not listed), so the plan '
                                         f'skips it', inv))
            if prof.get('name') == 'known-good' and m.experimental:
                out.append(_P(WARN, rel, f'known-good names experimental "{nm}"', inv))
            g = m.variant_of or nm
            if g in seen_groups:
                out.append(_P(WARN, rel, f'{label} names "{seen_groups[g]}" and "{nm}", two versions of {g}: only one can '
                                         f'be installed (a variant beats the base, otherwise the last one wins)',
                              inv + [f'mods/{seen_groups[g]}/mod.json']))
            seen_groups[g] = nm
            if '*' in mods and not m.variant_of and not m.opt_in and not m.experimental:
                out.append(_P(INFO, rel, f'{label}: "{nm}" is already covered by "*"', inv))
        for nm in exc:
            if nm != '@dll' and nm not in M.mods:
                out.append(_P(WARN, rel, f'{label}: except "{nm}": no such mod folder', [f'mods/{nm}/mod.json']))
    if 'known-good' not in names:
        out.append(_P(WARN, rel, 'no "known-good" profile: K says there is none'))
    # legend_profiles spells the profile names out (English table + every language), so it goes stale on its own
    pnames = {n for n in names}
    legends = []
    if 'legend_profiles' in M.english:
        legends.append((M.menu_rel, M.english['legend_profiles']))
    for code, L in M.lang.items():
        if L['data'] and isinstance(L['data'].get('legend_profiles'), str):
            legends.append((L['rel'], L['data']['legend_profiles']))
    stale = {}
    for lrel, s in legends:
        m = re.search(r'[(\uff08]([^()\uff08\uff09]*)[)\uff09]', s)
        if not m:
            continue
        listed = [x.strip() for x in m.group(1).split('/') if x.strip()]
        for x in listed:
            if x.lower() not in pnames and re.fullmatch(r'[a-z][a-z0-9-]*', x):
                stale.setdefault(x, []).append(lrel)
        unmentioned = [n for n in names if n not in {y.lower() for y in listed}]
        if lrel == M.menu_rel and unmentioned:
            out.append(_P(INFO, lrel, f'legend_profiles doesn\'t mention profile(s) {", ".join(unmentioned)}', [rel]))
    for x, rels in stale.items():
        out.append(_P(WARN, rels[0], f'legend_profiles names profile "{x}", which profiles.json doesn\'t have '
                                     f'({len(rels)} of {len(legends)} texts: {", ".join(r.split("/")[-1] for r in rels)})',
                      rels + [rel]))


# ------------------------------------------------------------------------------------------- language files

def _check_lang(M, out):
    """Every scripts/lang/*.json against the $English table, the mods' summaries and hints, and the English tips."""
    eng = M.english
    eng_ph = {k: placeholders(v) for k, v in eng.items()}
    live = {n: m for n, m in M.mods.items() if m.ok and m.has_json and not m.retired}
    want_summary = {n for n, m in live.items() if isinstance(m.data.get('summary'), str) and m.data['summary'].strip()}
    want_hint = {n for n, m in live.items() if isinstance(m.data.get('hint'), str) and m.data['hint'].strip()}
    retired_summary = {n for n, m in M.mods.items() if m.ok and m.retired and isinstance(m.data.get('summary'), str) and m.data['summary'].strip()}
    missing_sum, missing_hint, missing_ret = {}, {}, {}
    for code, L in sorted(M.lang.items()):
        rel = L['rel']
        inv = [M.menu_rel]
        if not LANG_CODE_RE.match(code) or code.lower() == 'en':
            out.append(_P(WARN, rel, f'"{code}" can never be picked: Get-FH6Language only looks for a 2-3 letter code '
                                     f'(plus a 4-letter script, like zh-Hans), and en is built in'))
        raw = L['raw']
        if raw.startswith(b'\xef\xbb\xbf'):
            out.append(_P(FAIL, rel, 'starts with a UTF-8 BOM: language files must be UTF-8 without BOM (set_summary.py / '
                                     'set_hint.py stop with "Unexpected UTF-8 BOM")'))
        for lvl, msg in L['probs']:
            out.append(_P(lvl, rel, msg + (' -> Read-FH6LangFile returns nothing and the whole language falls back to English' if lvl == FAIL else '')))
        d = L['data']
        if d is None:
            continue
        if L['text'] is not None and json.dumps(d, ensure_ascii=False, indent=2) + '\n' != L['text']:
            out.append(_P(INFO, rel, 'not in the layout set_summary.py / set_hint.py write (indent 2, LF, raw UTF-8): '
                                     'their next run reformats the whole file'))
        missing = [k for k in eng if k not in d]
        if missing:
            out.append(_P(WARN, rel, f'{len(missing)} menu text key(s) missing (those lines stay English): {", ".join(missing[:12])}'
                                     + (' ...' if len(missing) > 12 else ''), inv))
        for k, v in d.items():
            if k in LANG_SPECIAL or not eng:
                continue
            if k not in eng:
                close = [e for e in eng if e.lower() == k.lower()]
                out.append(_P(WARN, rel, f'"{k}" isn\'t a menu text key{" (case: " + close[0] + ")" if close else ""}: '
                                         f'nothing reads it', inv))
                continue
            if not isinstance(v, str) or not v.strip():
                out.append(_P(WARN, rel, f'"{k}" is {"empty" if isinstance(v, str) else _jtype(v)}: the menu keeps English for it', inv))
                continue
            a, b = eng_ph.get(k), placeholders(v)
            if a is None:
                continue
            if b is None:
                out.append(_P(FAIL, rel, f'"{k}": braces don\'t parse as a -f format: the text menu falls back to English, '
                                         f'the window shows the raw text', inv))
            elif b - a:
                out.append(_P(FAIL, rel, f'"{k}" uses {{{"}, {".join(str(x) for x in sorted(b - a))}}}, which the English '
                                         f'text doesn\'t pass (-f throws: English in the text menu, raw text in the window)', inv))
            elif a - b:
                out.append(_P(WARN, rel, f'"{k}" drops {{{"}, {".join(str(x) for x in sorted(a - b))}}} that English shows', inv))
        # translated summaries ("mods") and hints ("hints")
        for mapkey, want, store in (('mods', want_summary, missing_sum), ('hints', want_hint, missing_hint)):
            mp = d.get(mapkey, {})
            if not isinstance(mp, dict):
                out.append(_P(WARN, rel, f'"{mapkey}" must be an object (mod folder -> text); the menu ignores it'))
                mp = {}
            lower_mods = {x.lower(): x for x in M.mods}
            for n, v in mp.items():
                if not isinstance(v, str) or not v.strip():
                    out.append(_P(WARN, rel, f'{mapkey}["{n}"] is not a non-empty string (ignored)'))
                folder = n if n in M.mods else lower_mods.get(n.lower())
                if folder is None:
                    out.append(_P(WARN, rel, f'{mapkey}["{n}"]: no such mod folder (stale entry)'))
                    continue
                if folder != n:
                    out.append(_P(WARN, rel, f'{mapkey}["{n}"]: the folder is "{folder}" (the menu matches anyway, '
                                             f'set_summary.py / set_hint.py write the exact name)', [M.mods[folder].rel]))
                fm = M.mods[folder]
                if mapkey == 'hints' and fm.ok and not (isinstance(fm.data.get('hint'), str) and fm.data['hint'].strip()):
                    out.append(_P(WARN, rel, f'hints["{n}"]: {folder}\'s mod.json has no "hint", yet this language still shows '
                                             f'this one (a translation beats an empty English hint)', [fm.rel]))
            have = {x.lower() for x in mp}
            for n in want:
                if n.lower() not in have:
                    store.setdefault(n, []).append(code)
            if mapkey == 'mods':
                for n in retired_summary:
                    if n.lower() not in have:
                        missing_ret.setdefault(n, []).append(code)
        # loading tips: make_loadingscreens_xaml.ps1 takes all of them or none
        tips = d.get('tips')
        if tips is None:
            out.append(_P(WARN, rel, 'no "tips": loading tips stay English'))
        elif not isinstance(tips, list) or not tips or not all(isinstance(t, str) and t.strip() for t in tips):
            out.append(_P(WARN, rel, '"tips" must be a non-empty array of non-empty strings; otherwise '
                                     'make_loadingscreens_xaml.ps1 ignores all of them (English tips)', [M.loadxaml_rel]))
        elif M.tips_en is not None and len(tips) != M.tips_en:
            out.append(_P(WARN, rel, f'{len(tips)} tips, English has {M.tips_en} (tools/make_loadingscreens_xaml.ps1 -Tips): '
                                     f'stale translation?', [M.loadxaml_rel]))
        tl = d.get('tip_label')
        if not (isinstance(tl, str) and tl.strip()):
            out.append(_P(WARN, rel, '"tip_label" missing or empty: the tip label stays English', [M.loadxaml_rel]))
    ncodes = len(M.lang)
    for store, what in ((missing_sum, 'summary'), (missing_hint, 'hint')):
        for n, codes in sorted(store.items()):
            out.append(_P(WARN, M.mods[n].rel, f'{what} has no translation in {len(codes)}/{ncodes} language file(s) '
                                               f'({", ".join(codes)}): {"mods" if what == "summary" else "hints"}["{n}"] '
                                               f'missing, so those menus show the English text',
                          [M.lang[c]['rel'] for c in codes]))
    if missing_ret:
        out.append(_P(INFO, 'scripts/lang/', f'{len(missing_ret)} retired mod(s) have English-only summaries (shown only in the '
                                             f'window\'s tooltip while installed): {", ".join(sorted(missing_ret))}',
                      [M.mods[n].rel for n in missing_ret] + [L['rel'] for L in M.lang.values()]))


# ------------------------------------------------------------------------------- menu text keys in the scripts

def _check_text_keys(M, out):
    """Every L 'key' in Mod-Menu.ps1 and T 'key' in Install-Gui.ps1 against the $English table, both ways."""
    menu, gui = M.menu_rel, M.gui_rel
    for lvl, msg in M.english_probs:
        out.append(_P(lvl, menu, msg))
    eng = M.english
    if not eng:
        return
    prefixes = {k.split('_')[0] for k in eng}
    used = set()
    common = M._read(M.common_rel) or ''
    for rel, text, fn in ((menu, M.menu_text, 'L'), (gui, M.gui_text, 'T')):
        if text is None:
            continue
        nc, co, lits = M.scan(rel)
        inv = [menu] if rel != menu else []
        for line, key, raw in text_key_calls(nc, fn):
            if key is not None:
                used.add(key)
                if key not in eng:
                    close = [k for k in eng if k.lower() == key.lower()]
                    out.append(_P(FAIL, rel, f'line {line}: {fn} \'{key}\' has no $English entry{" (case: " + close[0] + ")" if close else ""}: '
                                             f'the {"menu" if fn == "L" else "window"} shows the bare key', inv))
                continue
            m = re.match(r'[LT][ \t]+(?:"([a-z_]+)\$|\(\s*["\']([a-z_]+)["\']\s*\+)', raw)
            pre = (m.group(1) or m.group(2)) if m else None
            if pre == 'issue_':
                issues = sorted(set(re.findall(r"Issue\s*=\s*'(\w+)'", common)))
                for x in issues:
                    used.add('issue_' + x)
                    if 'issue_' + x not in eng:
                        out.append(_P(WARN, rel, f'line {line}: no issue_{x} in $English for Get-ModHealth\'s "{x}" (shows the bare word)', [M.common_rel]))
            elif pre == 'gui_cat_':
                for s in tuple(M.sections) + ('other',):
                    used.add('gui_cat_' + s)
                    if 'gui_cat_' + s not in eng:
                        out.append(_P(FAIL, rel, f'line {line}: window section "{s}" has no gui_cat_{s} in $English', inv))
            elif pre:
                out.append(_P(INFO, rel, f'line {line}: keys starting "{pre}" are built at run time; not checked: {raw[:60]}'))
        # string literals shaped like text keys: that's what $tier, $r.Err or $b[1] hold by the time they reach L/T
        for line, s in lits:
            if re.fullmatch(r'[a-z]+(?:_[a-z0-9]+)+', s) and s.split('_')[0] in prefixes:
                used.add(s)
                if s not in eng:
                    out.append(_P(WARN, rel, f"line {line}: '{s}' looks like a menu text key (it would reach L/T through a "
                                             f"variable, like $tier or $r.Err) but $English has none", inv))
    unused = [k for k in eng if k not in used and not k.startswith('gui_cat_')]
    if unused:
        out.append(_P(INFO, menu, f'{len(unused)} $English key(s) nothing uses (each still translated in every language): '
                                  f'{", ".join(unused)}', [gui]))


def _check_dispatch(M, out):
    """Mod-Menu's non-interactive block: every mode handled inside must be in the if (...) that guards it."""
    if not M.menu_text:
        return
    nc, co, _ = M.scan(M.menu_rel)
    pm = re.search(r'(?i)\bparam\s*\(', co)
    params = {}
    if pm:
        end = _match_close(co, pm.end() - 1, '(', ')')
        for v in re.finditer(r'\$(\w+)', co[pm.end():end]):
            params.setdefault(v.group(1).lower(), v.group(1))
    g = re.search(r'^[ \t]*if\s*\((?P<c>[^{}\n]*\$ListJson\b[^{}\n]*)\)\s*\{', co, re.M | re.I)
    if not g:
        out.append(_P(INFO, M.menu_rel, 'no "if ($ListJson ...)" block found; the mode guard isn\'t checked'))
        return
    guard = {v.lower() for v in re.findall(r'\$(\w+)', g.group('c'))}
    end = _match_close(co, g.end() - 1, '{', '}')
    body = co[g.end():end]
    handled = {}
    for h in re.finditer(r'\bif\s*\(\s*\$(\w+)\s*\)', body):
        handled.setdefault(h.group(1).lower(), _line_of(co, g.end() + h.start()))
    # what the window passes (Install-Gui Start-Mode "...")
    gui_modes = {}
    if M.gui_text:
        gnc, gco, _ = M.scan(M.gui_rel)
        for sm in re.finditer(r'Start-Mode\s+("(?:[^"`\n]|`.)*"|\'[^\'\n]*\')', gnc):
            line = _line_of(gnc, sm.start())
            toks = re.findall(r'(?<![\w`-])-([A-Za-z]\w*)', sm.group(1))
            for t in toks:
                gui_modes.setdefault(t.lower(), []).append(line)
                if t.lower() not in params:
                    out.append(_P(FAIL, M.gui_rel, f'line {line}: starts Mod-Menu.ps1 with -{t}, which Mod-Menu doesn\'t declare',
                                  [M.menu_rel]))
        for sm in re.finditer(r'"[^"\n]*\$Menu`"([^"\n]*)"', gnc):
            for t in re.findall(r'(?<![\w`-])-([A-Za-z]\w*)', sm.group(1)):
                if t.lower() not in params and t.lower() not in PS_EXE_SWITCHES:
                    out.append(_P(FAIL, M.gui_rel, f'line {_line_of(gnc, sm.start())}: starts Mod-Menu.ps1 with -{t}, '
                                                   f'which Mod-Menu doesn\'t declare', [M.menu_rel]))
    for p, line in sorted(handled.items(), key=lambda x: x[1]):
        if p in params and p not in guard and p not in MENU_ONLY_PARAMS:
            via = ''
            if p in gui_modes:
                via = (f'; Install-Gui.ps1 (line {", ".join(str(x) for x in gui_modes[p])}) runs Mod-Menu.ps1 -{params[p]} '
                       f'on its own, so that call falls through to the interactive menu and the setting never changes')
            out.append(_P(FAIL, M.menu_rel, f'line {line}: -{params[p]} is handled inside the non-interactive block, but '
                                            f'${params[p]} isn\'t in its guard (line {_line_of(co, g.start())}){via}',
                          [M.gui_rel]))


def _check_config_psd1(M, out):
    """fh6.config.psd1 has to set every key Get-FH6Config insists on."""
    rel = 'fh6.config.psd1'
    t = M._read(rel)
    if t is None:
        return
    nc, co, lits = ps_scan(t)
    for k in ('GamePath', 'BackupRoot', 'SnapshotDir', 'GameProcess'):
        if not re.search(r'(?im)^\s*' + k + r'\s*=', nc):
            out.append(_P(FAIL, rel, f'no {k}: Get-FH6Config throws "Config is missing \'{k}\'", so no script starts'))


# --------------------------------------------------------------------------------------- .ps1 / .py checks

def check_ps_ascii(data):
    """Pure ASCII rule for a PowerShell file's bytes: Windows PowerShell 5.1 reads a BOM-less script as ANSI, so
    anything past ASCII comes out mangled."""
    probs = []
    body = data
    if data.startswith(b'\xef\xbb\xbf'):
        probs.append((WARN, 'starts with a UTF-8 BOM: Windows PowerShell reads it fine, but the house rule is pure ASCII '
                            '(no BOM needed when every byte is ASCII)'))
        body = data[3:]
    bad = [i for i, b in enumerate(body) if b > 0x7f]
    if bad:
        text = body.decode('utf-8', 'replace')
        lines = _nonascii_lines(text)
        probs.append((FAIL, f'non-ASCII on line(s) {_fmt_lines(lines)}: Windows PowerShell 5.1 reads a BOM-less script as '
                            f'ANSI and mangles it; keep scripts pure ASCII (words go in scripts/lang)'))
    return probs


def check_py_bytes(data, path='<file>'):
    """compile() a Python source (no .pyc written). SyntaxError -> fail, SyntaxWarning -> warn."""
    probs = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        try:
            compile(data, path, 'exec', dont_inherit=True)
        except SyntaxError as e:
            probs.append((FAIL, f'line {e.lineno}: {e.msg}'))
        except ValueError as e:
            probs.append((FAIL, str(e)))
    for w in caught:
        if issubclass(w.category, SyntaxWarning):
            probs.append((WARN, f'line {w.lineno}: {w.message}'))
    return probs


_PS_SCRIPT = r"""
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'
# stdin, one line each: F|M|L|T <tab> base64(UTF-8 path) <tab> base64(UTF-8 text, empty = read the file)
# F = parse it; M = the menu script holding $English; L / T = a script calling that text function
function Get-B64([string]$s) { if ($s) { [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($s)) } else { $null } }
$items = New-Object System.Collections.ArrayList; $menu = $null; $callers = New-Object System.Collections.ArrayList
foreach ($line in ([Console]::In.ReadToEnd() -split "`n")) {
    $f = $line.TrimEnd("`r").Split("`t")
    if ($f.Count -lt 2) { continue }
    $it = @{ kind = $f[0]; path = (Get-B64 $f[1]); text = $(if ($f.Count -ge 3) { Get-B64 $f[2] } else { $null }) }
    if ($it.kind -ceq 'F') { [void]$items.Add($it) } elseif ($it.kind -ceq 'M') { $menu = $it } else { [void]$callers.Add($it) }
}
function Read-Ast($it) {
    $t = $null; $e = $null
    if ($null -ne $it.text) { $a = [System.Management.Automation.Language.Parser]::ParseInput([string]$it.text, [string]$it.path, [ref]$t, [ref]$e) }
    else { $a = [System.Management.Automation.Language.Parser]::ParseFile([string]$it.path, [ref]$t, [ref]$e) }
    @{ ast = $a; errors = @($e) }
}
$files = New-Object System.Collections.ArrayList
foreach ($it in $items) {
    try {
        $r = Read-Ast $it
        [void]$files.Add([ordered]@{ file = $it.path; errors = @($r.errors | Where-Object { $_ } | ForEach-Object { '{0}:{1}: {2}' -f $_.Extent.StartLineNumber, $_.Extent.StartColumnNumber, $_.Message }) })
    } catch { [void]$files.Add([ordered]@{ file = $it.path; errors = @('could not be parsed: ' + $_.Exception.Message) }) }
}
$calls = New-Object System.Collections.ArrayList
if ($menu) {
    $m = (Read-Ast $menu).ast
    $as = $m.Find({ param($a) $a -is [System.Management.Automation.Language.AssignmentStatementAst] -and $a.Left.Extent.Text -eq '$English' }, $true)
    $eng = @{}
    if ($as -and $as.Right.Expression -is [System.Management.Automation.Language.HashtableAst]) {
        foreach ($kv in $as.Right.Expression.KeyValuePairs) {
            $s = $kv.Item2.Find({ param($a) $a -is [System.Management.Automation.Language.StringConstantExpressionAst] }, $true)
            if ($s) { $eng[[string]$kv.Item1.Value] = $s.Value }
        }
    }
    foreach ($c in $callers) {
        $ast = (Read-Ast $c).ast
        foreach ($cmd in $ast.FindAll({ param($a) $a -is [System.Management.Automation.Language.CommandAst] -and $a.GetCommandName() -ceq $c.kind }, $true)) {
            if ($cmd.CommandElements.Count -lt 2) { continue }
            $k = $cmd.CommandElements[1]
            if ($k -isnot [System.Management.Automation.Language.StringConstantExpressionAst] -or -not $eng.ContainsKey($k.Value)) { continue }
            $need = 0
            foreach ($mm in [regex]::Matches($eng[$k.Value], '(?<!\{)\{(\d+)[^{}]*\}')) { $need = [Math]::Max($need, 1 + [int]$mm.Groups[1].Value) }
            $n = $cmd.CommandElements.Count - 2
            $splat = @($cmd.CommandElements | Where-Object { $_ -is [System.Management.Automation.Language.VariableExpressionAst] -and $_.Splatted }).Count
            if ($n -lt $need -and -not $splat) { [void]$calls.Add([ordered]@{ file = $c.path; fn = $c.kind; line = $cmd.Extent.StartLineNumber; key = $k.Value; args = $n; need = $need }) }
        }
    }
}
$json = [ordered]@{ ps = $PSVersionTable.PSVersion.ToString(); files = @($files); calls = @($calls) } | ConvertTo-Json -Depth 5 -Compress
[Console]::Out.Write([regex]::Replace($json, '[^\x00-\x7F]', { param($x) '\u{0:x4}' -f [int][char]$x.Value }))
"""


def _powershell_exe():
    """Windows PowerShell 5.1, never pwsh: the menu and the scripts run under 5.1, so its parser is the one that counts."""
    exe = shutil.which('powershell.exe')
    if exe:
        return exe
    p = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe')
    return p if os.path.isfile(p) else None


def _ps_text(data):
    """What Windows PowerShell 5.1 makes of a script's bytes: UTF-8 with a BOM, else the ANSI code page."""
    if data.startswith(b'\xef\xbb\xbf'):
        return data[3:].decode('utf-8', 'replace')
    return data.decode('mbcs' if os.name == 'nt' else 'cp1252', 'replace')


def ps_parse(files, menu=None, callers=(), timeout=300):
    """One Windows PowerShell call: the 5.1 parser on every file (+ L/T argument counts when menu is given).
    files: [(abs_path, bytes or None)], None = read it from disk; menu: (abs_path, bytes or None);
    callers: [(abs_path, bytes or None, 'L' or 'T')]. Returns (result dict or None, error string or None)."""
    exe = _powershell_exe()
    if not exe:
        return None, 'powershell.exe not found'

    def b64(s):
        return base64.b64encode(s.encode('utf-8')).decode('ascii') if s is not None else ''

    def text(d):
        return None if d is None else _ps_text(d)
    lines = [f'F\t{b64(p)}\t{b64(text(d))}' for p, d in files]
    if menu:
        lines.append(f'M\t{b64(menu[0])}\t{b64(text(menu[1]))}')
    lines += [f'{fn}\t{b64(p)}\t{b64(text(d))}' for p, d, fn in callers]
    # started from a pwsh session, 5.1 would inherit PS 7's module path and pick up the wrong (or no) built-in modules
    env = {k: v for k, v in os.environ.items() if k.upper() != 'PSMODULEPATH'}
    enc = base64.b64encode(_PS_SCRIPT.encode('utf-16-le')).decode('ascii')
    try:
        p = subprocess.run([exe, '-NoProfile', '-NonInteractive', '-EncodedCommand', enc], input='\n'.join(lines).encode('ascii'),
                           capture_output=True, timeout=timeout, env=env, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except subprocess.TimeoutExpired:
        return None, f'powershell.exe took longer than {timeout} s'
    except OSError as e:
        return None, f'powershell.exe failed to start: {e}'
    try:
        return json.loads(p.stdout.decode('ascii', 'replace')), None
    except ValueError:
        err = p.stderr.decode('utf-8', 'replace')
        err = re.sub(r'#< CLIXML.*', '', err, flags=re.S).strip()
        return None, f'powershell.exe exit {p.returncode}, no result: {err[:300] or p.stdout[:300]!r}'


# ------------------------------------------------------------------------------------------------- entry

def _expand(paths, root):
    """Files or folders (absolute or repo-relative) -> repo-relative files; a folder becomes the files in it I cover."""
    out = []
    for p in paths:
        a = p if os.path.isabs(p) else os.path.join(root, p)
        a = os.path.abspath(a)
        if os.path.isdir(a):
            rel = os.path.relpath(a, root).replace('\\', '/')
            if rel == '.':
                out += config_paths(root)
                continue
            low = rel.lower()
            if low == 'mods':
                out += [x for x in config_paths(root) if x.lower().startswith('mods/')]
            elif low.startswith('mods/') and low.count('/') == 1:
                out.append(rel + '/mod.json')
            else:
                out += [x for x in config_paths(root) if x.lower().startswith(low + '/')]
        else:
            out.append(os.path.relpath(a, root).replace('\\', '/'))
    seen, res = set(), []
    for r in out:
        if r.lower() not in seen:
            seen.add(r.lower())
            res.append(r)
    return res


def check_config_detailed(paths, root=None, powershell=True, contents=None):
    """Like check_config, but each problem as a dict: level, file, message, involved (rel paths)."""
    paths = list(paths) + [k for k in (contents or {}) if k not in paths]
    root = root or find_root(paths or ['.'])
    rels = _expand(paths, root)
    want = {r.lower() for r in rels}
    kinds = {r: classify(r) for r in rels}
    over = {k.replace('\\', '/').lower(): v for k, v in (contents or {}).items()}

    def readb(rel):
        k = rel.lower()
        if k in over:
            return over[k]
        p = os.path.join(root, rel)
        return open(p, 'rb').read() if os.path.isfile(p) else None

    def ab(rel):
        return os.path.join(root, rel)
    probs = []
    model_needed = any(k in ('modjson', 'profiles', 'lang') for k in kinds.values()) or any(
        r.lower() in ('scripts/mod-menu.ps1', 'scripts/install-gui.ps1', 'scripts/fh6.common.ps1',
                      'tools/make_loadingscreens_xaml.ps1', 'fh6.config.psd1') for r in rels)
    if model_needed:
        M = _Model(root, contents)
        for r in rels:                                    # a named mod.json / lang file that isn't there
            if kinds[r] in ('modjson', 'lang', 'profiles') and readb(r) is None:
                probs.append(_P(INFO, r, 'not there (deleted?); cross-file rules still ran'))
        _check_mods(M, probs)
        _check_profiles(M, probs)
        _check_lang(M, probs)
        _check_text_keys(M, probs)
        _check_dispatch(M, probs)
        _check_config_psd1(M, probs)
    ps_files = [r for r in rels if kinds[r] in ('ps1', 'psd1') and readb(r) is not None]
    for r in ps_files:
        for lvl, msg in check_ps_ascii(readb(r)):
            probs.append(_P(lvl, r, msg))
    if ps_files and powershell:
        menu_rel = 'scripts/Mod-Menu.ps1'
        callers = [(r, {'scripts/mod-menu.ps1': 'L', 'scripts/install-gui.ps1': 'T'}[r.lower()])
                   for r in ps_files if r.lower() in ('scripts/mod-menu.ps1', 'scripts/install-gui.ps1')]
        res, err = ps_parse([(ab(r), over.get(r.lower())) for r in ps_files],
                            (ab(menu_rel), over.get(menu_rel.lower())) if callers else None,
                            [(ab(r), over.get(r.lower()), fn) for r, fn in callers])
        if err:
            probs.append(_P(WARN, ps_files[0], f'Windows PowerShell parse check didn\'t run: {err}', ps_files))
        else:
            ver = str(res.get('ps', ''))
            if not ver.startswith('5.'):
                probs.append(_P(WARN, ps_files[0], f'parsed with PowerShell {ver}, not Windows PowerShell 5.1', ps_files))
            for f in res.get('files') or []:
                r = os.path.relpath(f['file'], root).replace('\\', '/')
                for e in f.get('errors') or []:
                    probs.append(_P(FAIL, r, f'Windows PowerShell {ver} parser: {e}'))
            for c in res.get('calls') or []:
                r = os.path.relpath(c['file'], root).replace('\\', '/')
                lvl = FAIL if c['fn'] == 'L' else WARN
                why = ('L\'s English fallback throws too ("Stopped: ..." or the menu dies)' if c['fn'] == 'L'
                       else 'T shows the raw text with {n} in it')
                probs.append(_P(lvl, r, f'line {c["line"]}: {c["fn"]} \'{c["key"]}\' gets {c["args"]} argument(s), the English '
                                        f'text needs {c["need"]}: {why}', [menu_rel]))
    for r in rels:
        if kinds[r] == 'py':
            data = readb(r)
            if data is not None:
                for lvl, msg in check_py_bytes(data, ab(r)):
                    probs.append(_P(lvl, r, msg))
    keep = [p for p in probs if p.involved & want or p.file.lower() in want]
    order = {FAIL: 0, WARN: 1, INFO: 2}
    keep.sort(key=lambda p: (order[p.level], p.file.lower()))
    return [{'level': p.level, 'file': p.file, 'message': p.msg, 'involved': sorted(p.involved)} for p in keep]


def check_config(paths, root=None, powershell=True, contents=None):
    """Problems in any mix of installer config files: [(level, 'rel/path: message')].
    paths: files or folders, absolute or relative to the repo root (found by walking up to scripts\\Mod-Menu.ps1).
    contents: optional {rel path: bytes or None} that beats the working tree (staged blobs for a pre-commit run;
    None = deleted); those paths are checked too. powershell=False skips the Windows PowerShell parse (~0.3 s start-up)."""
    return [(p['level'], f"{p['file']}: {p['message']}") for p in check_config_detailed(paths, root, powershell, contents)]
