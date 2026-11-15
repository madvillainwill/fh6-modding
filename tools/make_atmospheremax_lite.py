"""AtmosphereMax-Lite: AtmosphereMax's look without its biggest FPS costs.

Built from the finished mods/AtmosphereMax (tools/make_atmospheremax.py) by putting
the stock value back on the expensive lines only:
  DefaultTrackSettings.xml
    Grass LOD / shell count / fade distances  (AM: 36 shells out to 320 m; stock 16 to 100 m)
    Cubemap                                   (AM: 12 faces per frame, 380 m; stock 6, 350 m)
    ShadowEnds                                (AM: in-game shadows to 95 m; stock 85 m)
  distant tree templates (4 seasons)
    animation / AO fade distances             (AM: trees animate and get AO ~1.5-2.7x further out)
Kept: fog, god rays, flares, bloom, colours, grass height, rain, dust, everything else.

Stock values come from the install's vanilla backup when AtmosphereMax is installed
(the game file is then AM's), else from the game folder.

python -I tools/make_atmospheremax_lite.py
"""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = r'E:\XBOX\Forza Horizon 6\Content'
SRC = os.path.join(ROOT, 'mods', 'AtmosphereMax')
DST = os.path.join(ROOT, 'mods', 'AtmosphereMax-Lite')

TRACK_TAGS = {'GrassLODDist', 'GrassLODFadeRange', 'GrassMinNumShells', 'GrassMaxNumShells', 'GrassLOD',
              'GrassFadeStartDistance', 'GrassFadeEndDistance', 'Cubemap', 'ShadowEnds'}
TREE_PARAM = re.compile(r'name="(AnimEndFadeDistance|AnimStartFadeDistance|DistanceFader_\w*Fade)\w*"')
EXPECT = {'DefaultTrackSettings.xml': 9}   # lines reverted (game update guard); trees: >0 each


def stock_path(rel):
    b = os.path.join(ROOT, 'backups', 'vanilla', rel)
    if os.path.exists(b):
        return b
    for cand in (os.path.join(GAME, rel),):
        if os.path.exists(cand):
            return cand
    # case-insensitive lookup
    cur = GAME
    for part in rel.split(os.sep):
        hit = [e for e in os.listdir(cur) if e.lower() == part.lower()]
        if not hit:
            raise SystemExit(f'stock file not found: {rel}')
        cur = os.path.join(cur, hit[0])
    return cur


def tag(line):
    m = re.match(r'\s*<(\w+)', line)
    return m.group(1) if m else None


def revert(rel, pick):
    mod_file = os.path.join(DST, rel)
    raw_mod = open(mod_file, 'rb').read()
    raw_stock = open(stock_path(rel), 'rb').read()
    nl = b'\r\n' if b'\r\n' in raw_mod else b'\n'
    bom = raw_mod.startswith(b'\xef\xbb\xbf')
    m = raw_mod.decode('utf-8-sig').replace('\r\n', '\n').split('\n')
    s = raw_stock.decode('utf-8-sig').replace('\r\n', '\n').split('\n')
    if len(m) != len(s):
        raise SystemExit(f'{rel}: line counts differ ({len(m)} vs {len(s)}); AM rebase changed shape')
    n = 0
    for i, (a, b) in enumerate(zip(m, s)):
        if a != b and pick(a) and tag(a) == tag(b):
            m[i] = b
            n += 1
    out = (b'\xef\xbb\xbf' if bom else b'') + '\n'.join(m).encode('utf-8').replace(b'\n', nl)
    open(mod_file, 'wb').write(out)
    return n


def main():
    if not os.path.isdir(os.path.join(SRC, 'media')):
        raise SystemExit('build mods/AtmosphereMax first (tools/make_atmospheremax.py)')
    if os.path.isdir(os.path.join(DST, 'media')):
        shutil.rmtree(os.path.join(DST, 'media'))
    shutil.copytree(os.path.join(SRC, 'media'), os.path.join(DST, 'media'))
    report = []
    for d, _, fs in os.walk(os.path.join(DST, 'media')):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), DST)
            low = f.lower()
            if low == 'defaulttracksettings.xml':
                n = revert(rel, lambda l: tag(l) in TRACK_TAGS)
                if n != EXPECT['DefaultTrackSettings.xml']:
                    raise SystemExit(f'{rel}: reverted {n} lines, expected {EXPECT["DefaultTrackSettings.xml"]}')
                report.append((rel, n))
            elif low.endswith('_distant_tree_templates.xml'):
                n = revert(rel, lambda l: bool(TREE_PARAM.search(l)))
                if n == 0:
                    raise SystemExit(f'{rel}: nothing reverted')
                report.append((rel, n))
    for rel, n in report:
        print(f'{rel:70} {n:3} line(s) back to stock')
    os.makedirs(DST, exist_ok=True)


if __name__ == '__main__':
    main()
