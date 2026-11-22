"""Two test variants of the minimap for estate players, both built from the committed VCCC-Minimap (vanilla player file,
v4.9zb), so they only differ where named:

  VCCC-Minimap-Chevrons    vanilla player rules, but other players drawn as chevrons that point where they drive:
                           violet for friends and convoy, mint for everyone else, a bit bigger than our dots. Only the
                           look of the vanilla dot changes (texture cell, colour, size, heading); filters and the
                           show/hide reactions stay vanilla.
  VCCC-Minimap-VanillaMap  our frame, chips, compass, HUD arrow and camera, but EVERY map file (MapProfiles/*) is the
                           game's own: vanilla icon sizes, roads, colours. If players still blink in this one, our map
                           files aren't the cause.

Pick either in VML (they're versions of the Minimap row). Per-PC picks (angle, road width) are applied by VML on install.

python -I tools/make_minimap_vanilla_variants.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import game_path  # noqa: E402

BASE = os.path.join(ROOT, 'mods', 'VCCC-Minimap')
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
SIZE = '14'          # chevron size (vanilla dot is 22 at vanilla zoom; ours 7.4)
DOT_OLD = '''            <TransformScale order="100" resource_key="remote_player_plain_dynamic_size"/>
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="remote_player_plain_atlas_slots" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="remote_player_plain_pos"/>
            <ColourPrimary r="255" g="255" b="255" a="255" />
            <ColourSecondary r="255" g="255" b="255" a="255" />'''
DOT_NEW = f'''            <TransformScale order="100" value="{SIZE}" factor="1"/> <!-- chevrons test: one size for everyone -->
            <TransformIconOrientation order="150" /> <!-- points where they drive -->
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_4x4" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="pos_local_player"/> <!-- the chevron sprite -->
            <ColourPrimary resource_key="vccc_chev_tint" />
            <ColourSecondary resource_key="vccc_chev_tint" />'''
TINT = '''
        <!-- chevrons test: friends and convoy violet, everyone else mint (pause map colours) -->
        <Resource Key="vccc_chev_violet" r="166" g="107" b="255" a="255" />
        <Resource Key="vccc_chev_mint" r="120" g="255" b="200" a="255" />
        <Resource key="vccc_chev_tint">
            <DefaultValue resource_key="vccc_chev_mint" />
            <Value resource_key="vccc_chev_violet"><Filter tag="friend_state" value="friends" /></Value>
            <Value resource_key="vccc_chev_violet"><Filter tag="car_state" value="convoy" /></Value>
            <Value resource_key="vccc_chev_violet"><Filter tag="car_state" value="convoy_race_opponent" /></Value>
        </Resource>'''


def repack(src, dst, entries):
    tmp = tempfile.mkdtemp()
    args = []
    for name, data in entries.items():
        p = os.path.join(tmp, name.replace('/', '_'))
        open(p, 'wb').write(data)
        args.append(f'{name}={p}')
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), src, out] + args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, dst)
    shutil.rmtree(tmp, ignore_errors=True)


def fresh(name, mod_json):
    dst = os.path.join(ROOT, 'mods', name)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(BASE, 'mediapc'), os.path.join(dst, 'mediapc'))
    json.dump(mod_json, open(os.path.join(dst, 'mod.json'), 'w', encoding='utf-8'), ensure_ascii=True)
    # the committed zip, not the per-PC baked one in the working copy
    committed = subprocess.run(['git', '-C', ROOT, 'show', 'HEAD:mods/VCCC-Minimap/mediapc/UI.zip'], capture_output=True).stdout
    if not committed.startswith(b'PK'):
        raise SystemExit('could not read the committed minimap zip')
    open(os.path.join(dst, 'mediapc', 'UI.zip'), 'wb').write(committed)
    return os.path.join(dst, 'mediapc', 'UI.zip')


def chevrons():
    z = fresh('VCCC-Minimap-Chevrons', {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': 'Minimap - Chevrons',
                                        'summary': 'Test: vanilla player rules, other players as violet (friends, convoy) and mint chevrons.'})
    with zipfile.ZipFile(z) as f:
        raw = f.read(VEH)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    crlf = '\r\n' in t
    t = t.replace('\r\n', '\n')
    if 'v4.9zb' not in t or t.count(DOT_OLD) != 1:
        raise SystemExit(f'not the vanilla player file (dot block x{t.count(DOT_OLD)})')
    t = t.replace(DOT_OLD, DOT_NEW)
    i = t.index('<ResourceGroup')
    j = t.index('>', i) + 1
    t = t[:j] + TINT + t[j:]
    if crlf:
        t = t.replace('\n', '\r\n')
    repack(z, z, {VEH: (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')})
    print('built mods/VCCC-Minimap-Chevrons')


def vanilla_map():
    z = fresh('VCCC-Minimap-VanillaMap', {'order': 20, 'variantOf': 'VCCC-Minimap', 'title': 'Minimap - Vanilla map',
                                          'summary': 'Test: our frame and HUD arrow over the game\'s own map files (vanilla dots, roads, icons).'})
    with zipfile.ZipFile(game_path.media('UI.zip')) as s, zipfile.ZipFile(z) as f:
        ours = [n for n in f.namelist() if n.startswith('MapProfiles/')]
        stock = set(s.namelist())
        missing = [n for n in ours if n not in stock]
        if missing:
            raise SystemExit(f'map files the game does not ship: {missing[:5]}')
        entries = {n: s.read(n) for n in ours}
    # keep my arrow hidden (the HUD draws it)
    v = entries[VEH].replace(b'\r\n', b'\n')
    old = b'''            <Texture resource_key="atlas_texture" />
            <animation event="hide" animation="ghost" />'''
    if v.count(old) != 1:
        raise SystemExit('vanilla local arrow block not found once')
    v = v.replace(old, b'''            <Texture resource_key="atlas_texture" />
            <ColourPrimary r="255" g="255" b="255" a="0" /> <!-- see-through, the HUD draws my arrow -->
            <animation event="hide" animation="ghost" />''')
    entries[VEH] = v.replace(b'\n', b'\r\n') if b'\r\n' in entries[VEH] else v
    repack(z, z, entries)
    print(f'built mods/VCCC-Minimap-VanillaMap ({len(entries)} map files from the game)')


if __name__ == '__main__':
    chevrons()
    vanilla_map()
