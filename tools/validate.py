"""Check mod and installer files before they get anywhere near the game.

Everything gets held up against how the game's own files are built: game zips rebuild byte for
byte and keep every stock entry, textures and videos keep a layout the game's own files have,
sound banks hold together, XAML still parses wherever the stock copy does and every resource it
uses exists, and the installer's JSON and scripts load clean. Each rule passes on every one of the
game's own files, so a FAIL here means the file is broken, not that the rule is picky.

    python -I tools/validate.py                  what changed since the last commit, plus payloads
                                                 rebuilt since the last clean run
    python -I tools/validate.py --staged         what's staged for a commit (the pre-commit hook)
    python -I tools/validate.py --all            every mod and installer file (minutes, not seconds)
    python -I tools/validate.py PATH [PATH ...]  just these files or folders
    -q  only problems and the summary     -v  notes too

Exit code 1 = something in here would break the game or the installer. Warnings never block.
"""
import argparse
import collections
import json
import os
import re
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8', errors='backslashreplace')   # -I ignores PYTHONIOENCODING; cp1252 pipes choke on CJK
    except (AttributeError, ValueError):
        pass
STAMP = os.path.join(ROOT, 'work', '.validate_stamp')

LEVELS = ('fail', 'warn', 'info')
BROKEN = 3   # exit code when the validator itself falls over (never a file failure)


class ValidatorError(Exception):
    pass
NOT_DEPLOYED = {'readme.md', 'mod.json', '.gitkeep'}   # Get-ModFiles skips these (and anything hidden)
# Deploy-Mod refuses these outright (the Xbox package's own files); a "packageSplash" mod may ship the two splashes
PACKAGE = ('appxmanifest.xml', 'microsoftgame.config', 'hash.manifest')
PACKAGE_PREFIX = (('layout_', '.xml'), ('splashscreen', '.png'), ('appwindowsplash', '.bmp'), ('storelogo', '.png'))


# ---- which files ----

def git(*args):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True)
    if r.returncode:
        raise ValidatorError('git ' + ' '.join(args) + ' failed: ' + r.stderr.decode('utf-8', 'replace').strip())
    return r.stdout


def rel_of(path):
    return os.path.relpath(os.path.abspath(path), ROOT).replace('\\', '/')


def covered(rel):
    """Files this checks: everything a mod ships, plus the installer's own scripts, tools and data."""
    low = rel.lower()
    name = low.rsplit('/', 1)[-1]
    if low.startswith('../') or name.endswith('.md') or name == '.gitkeep':
        return False
    if low.startswith('mods/'):
        return True
    if low.startswith('scripts/'):
        return name.endswith(('.ps1', '.psm1', '.psd1', '.json'))
    if low.startswith(('tools/', 'gps/')):
        return name.endswith(('.py', '.ps1')) and '/__pycache__/' not in low
    return low == 'fh6.config.psd1'


def walk(top):
    for d, dirs, files in os.walk(top):
        dirs[:] = [x for x in dirs if x != '__pycache__']
        for f in files:
            yield os.path.join(d, f)


def read_stamp():
    try:
        return float(open(STAMP, encoding='ascii').read().strip())
    except (OSError, ValueError):
        return None


def write_stamp(t):
    try:
        os.makedirs(os.path.dirname(STAMP), exist_ok=True)
        open(STAMP, 'w', encoding='ascii').write(f'{t:.3f}\n')
    except OSError:
        pass


def changed_files():
    """Changed or new since the last commit, plus anything under mods/ written since the last clean run
    (the music banks, splash images and the like are gitignored, so git can't see them change)."""
    out = git('status', '--porcelain=v1', '-z', '--untracked-files=all').split(b'\0')
    files, i = set(), 0
    while i < len(out):
        e = out[i]
        i += 1
        if len(e) < 4:
            continue
        xy = e[:2].decode('ascii', 'replace')
        files.add(e[3:].decode('utf-8', 'replace'))
        if 'R' in xy or 'C' in xy:
            i += 1   # a rename carries the old name as the next field
    since = read_stamp()
    if since:
        for p in walk(os.path.join(ROOT, 'mods')):
            try:
                st = os.stat(p)
                if max(st.st_mtime, st.st_ctime) > since:   # copy2/copytree keep the old mtime; ctime is creation time on Windows
                    files.add(rel_of(p))
            except OSError:
                pass
    return sorted(f for f in files if covered(f) and os.path.isfile(os.path.join(ROOT, f)))


def staged_files():
    out = git('diff', '--cached', '--name-only', '-z', '--diff-filter=ACMR').decode('utf-8', 'replace')
    staged = [p for p in out.split('\0') if p and covered(p)]
    gone = git('diff', '--cached', '--name-only', '-z', '--diff-filter=DR', '--no-renames').decode('utf-8', 'replace')
    staged_files.deleted = [p for p in gone.split('\0') if p and covered(p) and not os.path.exists(os.path.join(ROOT, p))]
    # what gets deployed is the working copy, so that's what gets checked; say so when it isn't what's staged
    unstaged = set(git('diff', '--name-only', '-z').decode('utf-8', 'replace').split('\0'))
    return staged, sorted(p for p in staged if p in unstaged)


def all_files():
    files = [rel_of(p) for top in ('mods', 'scripts', 'tools', 'gps') for p in walk(os.path.join(ROOT, top))]
    files.append('fh6.config.psd1')
    return sorted(f for f in files if covered(f) and os.path.isfile(os.path.join(ROOT, f)))


def expand(paths):
    files, missing = [], []
    for p in paths:
        if os.path.isdir(p):
            files += [rel_of(x) for x in walk(p) if covered(rel_of(x))]
        elif os.path.isfile(p):
            files.append(rel_of(p))
        else:
            missing.append(p)
    return sorted(set(files)), missing


# ---- reporting ----

class Report:
    def __init__(self, quiet, verbose):
        self.quiet, self.verbose = quiet, verbose
        self.count = collections.Counter()
        self.kinds = collections.Counter()
        self.unchecked = collections.Counter()

    def add(self, level, path, msg):
        level = level if level in LEVELS else 'info'
        self.count[level] += 1
        if level == 'info' and not self.verbose:
            return
        tag = {'fail': 'FAIL', 'warn': 'WARN', 'info': 'note'}[level]
        for i, line in enumerate(str(msg).splitlines() or ['']):
            print(f'{tag} {path}: {line}' if i == 0 else f'     {line}')

    def extend(self, path, problems):
        for level, msg in problems:
            self.add(level, path, msg)


# ---- per file ----

def mod_of(rel):
    """('VCCC-Minimap', 'mediapc/UI.zip') for a mod payload file, else None."""
    parts = rel.split('/')
    if len(parts) < 3 or parts[0] != 'mods':
        return None
    return parts[1], '/'.join(parts[2:])


_meta = {}


def mod_meta(mod):
    if mod not in _meta:
        try:
            _meta[mod] = json.load(open(os.path.join(ROOT, 'mods', mod, 'mod.json'), encoding='utf-8-sig'))
        except (OSError, ValueError):
            _meta[mod] = {}
    return _meta[mod]


def package_rule(mod, inner):
    """What Deploy-Mod would refuse or quietly skip, caught here before the installer trips over it."""
    out = []
    low = inner.lower()
    if '/' not in low:
        splash_ok = bool(mod_meta(mod).get('packageSplash')) and low in ('splashscreen.png', 'appwindowsplash.bmp')
        if not splash_ok and (low in PACKAGE or any(low.startswith(a) and low.endswith(b) for a, b in PACKAGE_PREFIX)):
            out.append(('fail', 'an Xbox package file: Deploy-Mod refuses the whole mod while it ships this'))
    try:
        import stat
        p = os.path.join(ROOT, 'mods', mod, *inner.split('/'))
        if os.stat(p).st_file_attributes & stat.FILE_ATTRIBUTE_HIDDEN:
            out.append(('warn', 'hidden file: Deploy-Mod skips it, so it never reaches the game'))
    except (OSError, AttributeError):
        pass
    return out


UI_HOLD = re.compile(r'<ScaleTransform ScaleY="([\d.]+)" ScaleX="[\d.]+"/>')
UI_RADAR = re.compile(r'Value="([\d.]+)"/> <!-- vibeLiNK UI scale: radar hold -->')
# (holders, radar entries) each live file must carry (tools/make_hud_size.py + make_hud_size_v2.py)
LIVE_THEMES = ('VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase')
HOLD_COUNT = {'A_Hud.xaml': (5, 1), 'A_Telemetry.xaml': (1, 0), 'A_NotificationLayer.xaml': (2, 0)}
SHIFTS = {   # per-PC screen bakes (Mod-Menu Update-ScreenLayout): file -> (pattern, Mod-Menu table)
    'A_Telemetry.xaml': (r'<TranslateTransform X="(-?[\d.]+)" Y="(-?[\d.]+)"/></Grid\.RenderTransform> <!-- vibeLiNK telemetry: shift -->', 'Screens'),
    'A_NotificationLayer.xaml': (r'<!-- vibeLiNK toast:[^\n]*\n\s*<Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="([\d.]+)" Margin="0,0,0,([\d.]+)"', 'ToastPos'),
    'A_CarSelect.xaml': (r'<TranslateTransform X="(-?[\d.]+)"/></Grid\.RenderTransform> <!-- vibeLiNK carselect: shift -->', 'CarSelectX'),
}


def per_pc_bakes_default(files, rep):
    """UI scale and Screen are per-PC bakes into tracked files: what gets committed must be the defaults (UI scale 66,
    Screen 3840x1600), and the UI scale holders must all be there."""
    try:
        menu = open(os.path.join(ROOT, 'scripts', 'Mod-Menu.ps1'), encoding='utf-8').read()
    except OSError:
        menu = ''
    defaults = {}
    for table in ('Screens', 'ToastPos', 'CarSelectX'):
        m = re.search(r"\$" + table + r" = \[ordered\]@\{ '3840x1600' = '([^']+)'", menu)
        if m:
            defaults[table] = tuple(m.group(1).split(','))
    for p in files:
        base = os.path.basename(p)
        if base not in HOLD_COUNT and base not in SHIFTS:
            continue
        try:
            blob = git('show', ':' + p).decode('utf-8-sig', 'replace').replace('\r\n', '\n')
        except Exception:
            continue
        mod = p.split('/')[1] if p.startswith('mods/') else ''
        fix = f'run python -I tools/set_hud_size.py mods/{mod} 66 (and Screen 3840x1600 in VML) before committing'
        if base in HOLD_COUNT:
            holds, radars = UI_HOLD.findall(blob), UI_RADAR.findall(blob)
            bad = set(holds + radars) - {'1'}
            if bad:
                rep.add('fail', p, f'UI scale baked in (holders at {", ".join(sorted(bad))}): {fix}')
            live = (mod in LIVE_THEMES and base != 'A_NotificationLayer.xaml') or (mod == 'VCCC-Minimap' and base == 'A_NotificationLayer.xaml')
            if live and (len(holds), len(radars)) != HOLD_COUNT[base]:
                want = HOLD_COUNT[base]
                rep.add('fail', p, f'UI scale holders missing ({len(holds)}/{want[0]} holders, {len(radars)}/{want[1]} radar entries): rerun tools/make_hud_size.py / make_hud_size_v2.py')
        if base in SHIFTS:
            pat, table = SHIFTS[base]
            m = re.search(pat, blob)
            if m and table in defaults and m.groups() != defaults[table]:
                rep.add('fail', p, f'per-PC screen shift baked in ({",".join(m.groups())}, committed default {",".join(defaults[table])}): {fix}')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('paths', nargs='*', help='files or folders (default: what changed since the last commit)')
    ap.add_argument('--staged', action='store_true', help="what's staged for a commit")
    ap.add_argument('--all', action='store_true', help='every mod and installer file')
    ap.add_argument('-q', '--quiet', action='store_true', help='only problems and the summary')
    ap.add_argument('-v', '--verbose', action='store_true', help='notes too')
    a = ap.parse_args()
    started = time.time()
    rep = Report(a.quiet, a.verbose)
    partial = []
    if a.paths:
        files, missing = expand(a.paths)
        for m in missing:
            rep.add('fail', m, 'no such file or folder')
    elif a.staged:
        files, partial = staged_files()
    elif a.all:
        files = all_files()
    else:
        files = changed_files()
    for p in partial:
        rep.add('warn', p, 'also has unstaged changes; checked the working copy, which is what gets deployed')
    if not files:
        if not a.quiet:
            print('validate: nothing to check')
        if not (a.paths or a.staged) and not rep.count['fail']:
            write_stamp(started)
        return 1 if rep.count['fail'] else 0

    import fh6check   # noqa: E402  (the format checks; kept apart so this file stays readable)
    # a deleted mod.json, language file or script can break the others (a profile naming it, a variant of it)
    deleted = getattr(staged_files, 'deleted', []) if a.staged else []
    fh6check.run(files, rep, ROOT, mod_of, mod_meta, package_rule, full=a.all, strict=a.all or a.staged,
                 config_everything=bool(deleted) or a.all)
    if a.staged:
        per_pc_bakes_default(files, rep)

    took = time.time() - started
    kinds = ', '.join(f'{n} {k}' for k, n in rep.kinds.most_common())
    extra = (f'; no check for {sum(rep.unchecked.values())} ('
             + ', '.join(f'{n} .{e}' for e, n in rep.unchecked.most_common()) + ')') if rep.unchecked else ''
    print(f'validate: {len(files)} file(s) ({kinds}){extra}: {rep.count["fail"]} fail, {rep.count["warn"]} warn'
          + (f', {rep.count["info"]} note(s)' if a.verbose else '') + f' in {took:.1f} s')
    if not (a.paths or a.staged) and not rep.count['fail']:
        write_stamp(started)   # payloads rebuilt after this get picked up next time
    return 1 if rep.count['fail'] else 0


if __name__ == '__main__':
    try:
        code = main()
    except SystemExit as e:
        if isinstance(e.code, str):   # something deep down quit with a message: that's me broken, not the file
            print(f'validator broken: {e.code}', file=sys.stderr)
            code = BROKEN
        else:
            code = e.code or 0
    except BaseException as e:   # a bug in here must never look like a broken mod file
        import traceback
        traceback.print_exc()
        print(f'validator broken: {type(e).__name__}: {e}', file=sys.stderr)
        code = BROKEN
    sys.exit(code)
