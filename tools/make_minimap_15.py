"""Minimap build 15: build 14 rebased onto the CURRENT game files.

The VCCC UI.zip was cut from a pre-Drift-Attack UI.zip and shipped whole, so every
other file in it was an old copy. With it installed, the Drift Attack rivals HUD
(chevrons, clipping-zone multiplier), the new evolving-world roads on the maps and
the rest of the 11-03/11-05 changes were simply missing. tools/classify_zip_diff.py
sorted the 52 differing entries, and this keeps only our real edits:

  KEEP   our whole copy (stock didn't change these, or we rewrote them):
         HUDAnnaControl, MapIncludeHudVehicles, Shared_LoadingScreens, Loading.xaml,
         Global_Controls, Shared_FeaturedLiveTile, A_LiveryVinylSelect
  PATCH  current stock plus only our hunks: HUD margins (InfoFeed, Radio, A_Hud),
         purple ForzaLink/chat colours, red GPS route, pink evolving-world roads,
         level-3 map tiles (BrioHud FogOfWar + SharedResources hud), full-window
         welcome video (A_Splash), reward preview thumbnail
  STOCK  everything else (the old copies go)

The stock UI.zip is the layout source for fzip_repack, so entry order, dates and
4096-byte alignment are the current game's, not whatever the old build had.

--loose-textures also writes the minimap's 28 changed Anthem.zip textures into both
minimap mods as loose files. A mediapc zip replaces the stock one outright, so this
is what lets the mods drop their whole (stale) Anthem.zip.

python -I tools/make_minimap_15.py [--stock <game>/media/UI.zip] [--loose-textures]
"""
import argparse
import difflib
import os
import subprocess
import sys
import zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b15')
GAME = game_path.content()
JOBS = [('UI_14_fx.zip', 'UI_15_rebased.zip'),
        ('UI_14s_fx_h512.zip', 'UI_15s_rebased_h512.zip'),
        ('UI_14n_fx_northup.zip', 'UI_15n_rebased_northup.zip'),
        ('UI_14ns_fx_northup_h512.zip', 'UI_15ns_rebased_northup_h512.zip')]

KEEP = ['Controls/HUDAnnaControl.xaml',
        'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml',
        'Resources/Anthem/Shared_LoadingScreens.xaml',
        'Scenes/Anthem/Loading.xaml',
        'Resources/Anthem/Global_Controls.xaml',
        'Resources/Anthem/Shared_FeaturedLiveTile.xaml',
        'Scenes/Anthem/A_LiveryVinylSelect.xaml']

# entry -> keep(stock_lines, mod_lines), asked once per differing hunk. ALL: every
# difference in that file is ours. The others pick our hunks out by a marker, because
# the old copy also differs from stock wherever the game changed things since.
ALL = lambda s, m: True
PATCH = {
    'Controls/HUDInfoFeedControl.xaml': ALL,
    'Controls/HUDRadioControl.xaml': ALL,
    'Scenes/Anthem/A_Hud.xaml': ALL,
    'MapProfiles/MapIncludes/MapIncludeColorblindModeDefault.xml': ALL,
    'MapProfiles/MapIncludes/MapIncludeSharedResources.xml': ALL,
    'Resources/Anthem/Global_Colors.xaml': ALL,
    'Scenes/Anthem/A_Splash.xaml': ALL,
    'Resources/Anthem/Shared_RewardPreview.xaml': ALL,
    'MapProfiles/MapProfileBrioHud.xml': lambda s, m: any('VCCC' in l for l in m),
    'MapProfiles/MapIncludes/MapIncludeHudRoads.xml': lambda s, m: any('color_evolving_world' in l for l in s),
    'MapProfiles/MapIncludes/MapIncludeMainRoads.xml': lambda s, m: any('color_evolving_world' in l for l in s),
}
# Exact hunk counts where we know them. If the game reshuffles one of these files again
# the count drifts and the build stops, instead of quietly dropping one of our edits.
EXPECT = {'MapProfiles/MapIncludes/MapIncludeColorblindModeDefault.xml': 1, 'Resources/Anthem/Global_Colors.xaml': 1,
          'Resources/Anthem/Shared_RewardPreview.xaml': 2, 'MapProfiles/MapProfileBrioHud.xml': 1,
          'MapProfiles/MapIncludes/MapIncludeHudRoads.xml': 1, 'MapProfiles/MapIncludes/MapIncludeMainRoads.xml': 1}


def split(raw):
    """bytes -> (had BOM, newline, lines), so the result can be written back the way stock had it."""
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in text else '\n'
    return bom, nl, text.replace('\r\n', '\n').split('\n')


def patch(stock_raw, mod_raw, keep):
    """Current stock with only our hunks laid over it, from a line diff of stock against
    our old copy. A hunk goes in only if keep() says it's ours; whitespace-only differences
    stay stock. Returns (bytes, hunks used)."""
    bom, nl, s = split(stock_raw)
    _, _, m = split(mod_raw)
    out, used = [], 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, s, m, autojunk=False).get_opcodes():
        if tag == 'equal':
            out += s[i1:i2]
        elif [l.strip() for l in s[i1:i2] if l.strip()] == [l.strip() for l in m[j1:j2] if l.strip()]:
            out += s[i1:i2]                                  # whitespace-only difference: keep stock
        elif keep(s[i1:i2], m[j1:j2]):
            out += m[j1:j2]
            used += 1
        else:
            out += s[i1:i2]
    return (b'\xef\xbb\xbf' if bom else b'') + nl.join(out).encode('utf-8'), used


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stock', default=os.path.join(GAME, 'media', 'UI.zip'))
    ap.add_argument('--loose-textures', action='store_true',
                    help='write the 28 changed Anthem.zip textures into both minimap mods as loose files')
    a = ap.parse_args()
    os.makedirs(W, exist_ok=True)
    stock = zipfile.ZipFile(a.stock)
    import xml.dom.minidom
    for src, dst in JOBS:
        mod = zipfile.ZipFile(os.path.join(B, src))
        repl = []
        for n in KEEP:
            p = os.path.join(W, dst + '__' + n.replace('/', '__'))
            with open(p, 'wb') as f:
                f.write(mod.read(n))
            repl.append(f'{n}={p}')
        for n, keep in PATCH.items():
            data, used = patch(stock.read(n), mod.read(n), keep)
            if used == 0 or (n in EXPECT and used != EXPECT[n]):
                raise SystemExit(f'{dst}: {n}: applied {used} hunk(s), expected {EXPECT.get(n, ">=1")}')
            try:
                xml.dom.minidom.parseString(data)
            except Exception as e:
                try:
                    xml.dom.minidom.parseString(stock.read(n))
                    raise SystemExit(f'{dst}: {n} no longer parses: {e}')
                except SystemExit:
                    raise
                except Exception:
                    pass                                     # stock doesn't strict-parse either, so we can't hold ours to it
            p = os.path.join(W, dst + '__' + n.replace('/', '__'))
            with open(p, 'wb') as f:
                f.write(data)
            repl.append(f'{n}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), a.stock,
                            os.path.join(B, dst)] + repl, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed for {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: {len(KEEP)} kept, {len(PATCH)} patched, rest stock. {r.stdout.strip().splitlines()[-1]}')

    if a.loose_textures:
        for modname in ('VCCC-Minimap', 'VCCC-Minimap-NorthUp'):
            az = os.path.join(ROOT, 'mods', modname, 'mediapc', 'UI', 'Textures', 'Anthem.zip')
            ref = zipfile.ZipFile(os.path.join(GAME, 'media', 'UI', 'Textures', 'Anthem.zip'))
            z = zipfile.ZipFile(az)
            n_out = 0
            for i in z.infolist():
                # only textures that differ from current stock go out loose
                if i.filename in ref.namelist() and z.read(i) == ref.read(i.filename):
                    continue
                if i.filename not in ref.namelist():
                    raise SystemExit(f'{modname}: {i.filename} is not in the stock Anthem.zip')
                out = os.path.join(ROOT, 'mods', modname, 'mediapc', 'UI', 'Textures', 'Anthem', *i.filename.split('/'))
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with open(out, 'wb') as f:
                    f.write(z.read(i))
                n_out += 1
            z.close()
            print(f'{modname}: {n_out} changed Anthem.zip textures written loose')


if __name__ == '__main__':
    main()
