"""Rebase VCCC-DarkMode's loose XAML onto the current game. tools/rebase_loose.py got
10 clean merges and 3 conflicts out of it on 2026-11-15; this does the same merge and
settles those 3 with one hand-written rule each. It writes straight over
mods/VCCC-DarkMode/mediapc/UI/..., so rebuild VCCC-DarkMode-Dim afterwards
(tools/make_darkmode_dim.ps1).

  clean merges  DarkMode's edits plus the game's 11-03/11-05 changes (git merge-file)
  conflicts     settled by the RESOLVE rules below; any conflict without a rule stops the run
  base          old stock copies from the VCCC minimap UI.zip (build 13, pre-Drift-Attack),
                except the 4 files VCCC edited itself, where current stock is the base

python -I tools/rebase_darkmode.py [--dry-run]
"""
import os
import subprocess
import sys
import tempfile
import zipfile
import xml.dom.minidom
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI')
OLD = zipfile.ZipFile(os.path.join(ROOT, 'builds', 'minimap', 'UI_13_tall.zip'))
STOCK = zipfile.ZipFile(game_path.media('UI.zip'))
BASE_FROM_STOCK = {'Controls/HUDInfoFeedControl.xaml', 'Resources/Anthem/Global_Colors.xaml',
                   'Resources/Anthem/Global_Controls.xaml', 'Scenes/Anthem/A_Hud.xaml'}


def resolve_creation(dm, base, st):
    # keep DarkMode's glass header and add the update's new IsPopularityEnabled visibility line
    vis = [l for l in st if 'IsPopularityEnabled' in l]
    assert len(dm) == 1 and len(vis) == 1, (dm, st)
    return dm + vis


def resolve_festival(dm, base, st):
    # the update deleted the chapter-state text outright. All DarkMode did there was fix a
    # duplicate attribute, so there's nothing worth saving: take stock.
    return st


def resolve_whatsnew(dm, base, st):
    # DarkMode moved this block further up the file, so to git it looks deleted. Keep it where
    # DarkMode put it; FIXUP below ports the game's change (IsHitTestVisible) into the moved copy.
    assert dm == [], dm
    return dm


RESOLVE = {'Resources/Anthem/Shared_CreationScreens.xaml': resolve_creation,
           'Scenes/Anthem/A_FestivalPassScene.xaml': resolve_festival,
           'Scenes/Anthem/A_WhatsNew.xaml': resolve_whatsnew}
FIXUP = {  # exact string -> replacement, applied after the merge; each must match exactly once
    'Scenes/Anthem/A_WhatsNew.xaml': [(
        '<ContentPresenter x:Name="PART_PageContent"  IsHitTestVisible="False" Focusable="False" Content="{Binding SelectedPage}"',
        '<ContentPresenter x:Name="PART_PageContent"  IsHitTestVisible="True" Focusable="False" Content="{Binding SelectedPage}"')],
}


def text(raw):
    return raw.decode('utf-8-sig').replace('\r\n', '\n')


def merge(rel, tmp):
    ours_raw = open(os.path.join(MOD, *rel.split('/')), 'rb').read()
    theirs_raw = STOCK.read(rel)
    base_raw = theirs_raw if rel in BASE_FROM_STOCK else OLD.read(rel)
    o, b, t = text(ours_raw), text(base_raw), text(theirs_raw)
    if b == t:
        return None, 'current'
    ps = []
    for n, s in (('o', o), ('b', b), ('t', t)):
        p = os.path.join(tmp, n)
        with open(p, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(s)
        ps.append(p)
    r = subprocess.run(['git', 'merge-file', '-p', '--diff3', '-L', 'm', '-L', 'b', '-L', 's'] + ps, capture_output=True)
    lines, out, i, n_conf = r.stdout.decode('utf-8').split('\n'), [], 0, 0
    while i < len(lines):
        if lines[i] == '<<<<<<< m':
            j = lines.index('||||||| b', i); k = lines.index('=======', j); e = lines.index('>>>>>>> s', k)
            if rel not in RESOLVE:
                raise SystemExit(f'{rel}: unexpected conflict at line {i + 1}')
            out += RESOLVE[rel](lines[i + 1:j], lines[j + 1:k], lines[k + 1:e])
            n_conf += 1
            i = e + 1
            continue
        out.append(lines[i]); i += 1
    merged = '\n'.join(out)
    for old_s, new_s in FIXUP.get(rel, []):
        if merged.count(old_s) != 1:
            raise SystemExit(f'{rel}: fix-up target found {merged.count(old_s)} times')
        merged = merged.replace(old_s, new_s)
    nl = '\r\n' if b'\r\n' in ours_raw else '\n'
    data = merged.replace('\n', nl).encode('utf-8')
    if ours_raw.startswith(b'\xef\xbb\xbf'):
        data = b'\xef\xbb\xbf' + data
    try:
        xml.dom.minidom.parseString(data)
    except Exception as ex:
        try:
            xml.dom.minidom.parseString(theirs_raw)
        except Exception:
            pass
        else:
            raise SystemExit(f'{rel}: merged file does not parse: {ex}')
    return data, f'merged ({n_conf} conflict(s) resolved)' if n_conf else 'merged'


def main():
    dry = '--dry-run' in sys.argv
    tmp = tempfile.mkdtemp()
    changed = 0
    for d, _, files in os.walk(MOD):
        for f in sorted(files):
            if not f.lower().endswith('.xaml'):
                continue
            rel = os.path.relpath(os.path.join(d, f), MOD).replace('\\', '/')
            data, what = merge(rel, tmp)
            if data is None:
                continue
            print(f'{rel:60} {what}')
            changed += 1
            if not dry:
                with open(os.path.join(MOD, *rel.split('/')), 'wb') as fh:
                    fh.write(data)
    print(f'{changed} file(s) {"would be " if dry else ""}rebased; the rest were already current')


if __name__ == '__main__':
    main()
