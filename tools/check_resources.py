"""Catch the stuff that crashes a menu on open before the game does.

Builds the UI the game would actually load (stock media/UI.zip, then the minimap
UI.zip on top, then every loose mediapc/UI file from the mods you list) and, for
every XAML file a mod ships or changes, checks:

  * {StaticResource X} / {DynamicResource X} / BasedOn / Storyboard="{...}" keys:
    X has to be defined somewhere in that UI (same file, a global dictionary,
    anywhere). Missing everywhere = it will throw when that screen loads.
  * Storyboard.TargetName / ElementName / TargetName="..." have to match an
    x:Name in the same file (templates make this fuzzy, so it's a warning).
  * BeginStoryboardName has to match a named Begin(UI)Storyboard in the file.

Only flags what the stock copy of the same file doesn't already get away with:
the game's own XAML has a few references that resolve through code we can't see.

python -I tools/check_resources.py [mod names...]   (default: every mod in profiles' "everything" set + options)
"""
import os
import re
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOCK = game_path.media('UI.zip')
MINIMAP = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')

KEY_DEF = re.compile(r'x:Key="([^"]+)"')
NAME_DEF = re.compile(r'(?:x:Name|\bName)="([^"]+)"')
RES_REF = re.compile(r'\{(?:StaticResource|DynamicResource)\s+([^}\s]+)\s*\}')
TARGET_REF = re.compile(r'(?:Storyboard\.TargetName|TargetName|ElementName)\s*=\s*"?([A-Za-z_][\w.]*)')
SB_NAME_REF = re.compile(r'BeginStoryboardName="([^"]+)"')
SB_NAME_DEF = re.compile(r'<(?:local:)?Begin(?:UI)?Storyboard[^>]*x:Name="([^"]+)"|<(?:local:)?Begin(?:UI)?Storyboard[^>]*\bName="([^"]+)"')
COMMENT = re.compile(r'<!--.*?-->', re.S)


def text(b):
    return COMMENT.sub('', b.decode('utf-8-sig', 'replace'))


def loose_files(mod):
    base = os.path.join(ROOT, 'mods', mod, 'mediapc', 'UI')
    for d, _, fs in os.walk(base):
        for f in fs:
            if f.lower().endswith('.xaml'):
                p = os.path.join(d, f)
                yield os.path.relpath(p, base).replace('\\', '/'), p


def main():
    mods = sys.argv[1:] or ['VCCC-DarkMode', 'VCCC-LoadingScreens', 'VCCC-LoadingLogo', 'VCCC-SkillHUD', 'VCCC-NameTags']
    stock = zipfile.ZipFile(STOCK)
    effective = {n.lower(): (n, stock.read(n)) for n in stock.namelist() if n.endswith('.xaml')}
    stock_text = {k: text(v[1]) for k, v in effective.items()}
    changed = {}
    if os.path.exists(MINIMAP):
        mz = zipfile.ZipFile(MINIMAP)
        for n in mz.namelist():
            if n.endswith('.xaml'):
                b = mz.read(n)
                if effective.get(n.lower(), (None, None))[1] != b:
                    changed[n.lower()] = ('VCCC-Minimap', n)
                effective[n.lower()] = (n, b)
    for mod in mods:
        for rel, p in loose_files(mod):
            b = open(p, 'rb').read()
            effective[rel.lower()] = (rel, b)
            changed[rel.lower()] = (mod, rel)

    all_keys = set()
    for n, b in effective.values():
        all_keys.update(KEY_DEF.findall(text(b)))

    problems = warnings = 0
    for low, (mod, rel) in sorted(changed.items()):
        t = text(effective[low][1])
        st = stock_text.get(low, '')
        stock_missing = {k for k in RES_REF.findall(st) if k not in all_keys} if st else set()
        missing = sorted({k for k in RES_REF.findall(t) if k not in all_keys and not k.startswith('{') and k not in stock_missing})
        names = set(NAME_DEF.findall(t))
        stock_names = set(NAME_DEF.findall(st))
        tgt = sorted({x for x in TARGET_REF.findall(t) if x not in names and '.' not in x
                      and x not in {y for y in TARGET_REF.findall(st) if y not in stock_names}})
        sbdefs = {a or b for a, b in SB_NAME_DEF.findall(t)}
        sb = sorted({x for x in SB_NAME_REF.findall(t) if x not in sbdefs and x not in SB_NAME_REF.findall(st)})
        if missing or sb:
            problems += 1
            print(f'FAIL {mod}: {rel}')
            for k in missing:
                print(f'       missing resource: {k}')
            for k in sb:
                print(f'       BeginStoryboardName without a matching storyboard: {k}')
        if tgt:
            warnings += 1
            print(f'warn {mod}: {rel}: names referenced but not declared in this file: {", ".join(tgt[:8])}')
    print(f'{len(changed)} changed XAML file(s) checked against {len(all_keys)} keys; {problems} with problems, {warnings} with warnings')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
