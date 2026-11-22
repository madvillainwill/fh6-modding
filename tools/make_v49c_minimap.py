"""v4.9c on the staged VCCC-Minimap UI.zip (or a zip passed in): convoy pops, randoms read. Refuses to run twice.

- Friends and convoy go bright violet #A66BFF (the satellite's violet) everywhere they show: minimap arrows, pause/
  world map, edge arrows, group route. The old 128,125,207 was too muted on the dark map.
- Random players go light grey (200,204,210) instead of see-through black, on the minimap and the pause map. The
  minimap keeps the see-through black dot under their arrow, so it reads as a dark outline.
- Free-roam players on the pause/world map are arrows that turn with their car, same sprite and size as yours
  (they were the game's discs). Only the symbolizer's sprite/orientation/size change; filters and groups don't.

After a rebuild run this after make_fix_v49b.py. set_minimap_arrows.py knows the new colour lines.

python -I tools/make_v49c_minimap.py [zip]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = 'MapProfiles/MapIncludes/'
MARK = 'v4.9c'
VIOLET = 'r="166" g="107" b="255"'
GREY = 'r="200" g="204" b="210"'

EDITS = {
    'MapIncludeHudVehicles.xml': [
        ('<Resource Key="vccc_col_violet" r="128" g="125" b="207" a="255" /> <!-- friends and convoy -->',
         f'<Resource Key="vccc_col_violet" {VIOLET} a="255" /> <!-- friends and convoy: bright violet ({MARK}) -->\n'
         f'        <Resource Key="vccc_col_grey" {GREY} a="230" /> <!-- everyone else: light grey -->', 1),
        ('<DefaultValue resource_key="vccc_col_smoke" />\n', '<DefaultValue resource_key="vccc_col_grey" />\n', 1),
    ],
    'MapIncludeMainVehicles.xml': [
        ('<Resource Key="vccc_pm_smoke" r="0" g="0" b="0" a="150" />', f'<Resource Key="vccc_pm_grey" {GREY} a="230" /> <!-- {MARK}: randoms light grey -->', 1),
        ('<Resource Key="vccc_pm_violet" r="128" g="125" b="207" a="255" />', f'<Resource Key="vccc_pm_violet" {VIOLET} a="255" />', 1),
        ('<DefaultValue resource_key="vccc_pm_smoke" />', '<DefaultValue resource_key="vccc_pm_grey" />', 1),
        ('violet or see-through black', 'violet or light grey', 3),
    ],
    'MapIncludeSharedResources.xml': [
        ('<Resource Key="vccc_edge_violet" r="128" g="125" b="207" a="230" />', f'<Resource Key="vccc_edge_violet" {VIOLET} a="230" /> <!-- {MARK} -->', 1),
        ('<Resource key="color_convoy" r="128" g="125" b="207" a="255" />', f'<Resource key="color_convoy" {VIOLET} a="255" />', 1),
    ],
    'MapIncludeColorblindModeDefault.xml': [
        ('<Resource key="color_group_route" r="128" g="125" b="207" a="255" />', f'<Resource key="color_group_route" {VIOLET} a="255" /> <!-- {MARK} -->', 1),
    ],
}

# pause/world map free-roam players: disc -> your arrow sprite, turning with the car, your size
DISC = '''    <Group name="vehicle_player_remote">
        <Symbolizer type="icon" sort_order="180">
            <ColourPrimary resource_key="vccc_pm_tint" /> <!-- the disc: violet or light grey -->
            <ColourSecondary resource_key="vccc_pm_tint" />
            <DynamicSnapSize resource_key="sunrise_snap_size_4x4" />
            <TransformScale order="100" resource_key="remote_player_dynamic_size" />
            <TransformScale value="~scale" factor="1" /><TransformTranslate x="~dynamic_pos_x" z="~dynamic_pos_y" />
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="remote_player_atlas_slots" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="remote_player_pos"/>'''
ARROW = '''    <Group name="vehicle_player_remote">
        <Symbolizer type="icon" sort_order="180">
            <ColourPrimary resource_key="vccc_pm_tint" /> <!-- an arrow like yours: violet or light grey -->
            <ColourSecondary resource_key="vccc_pm_tint" />
            <DynamicSnapSize resource_key="sunrise_snap_size_4x4" />
            <TransformScale order="100" resource_key="vccc_full_size_4x4" />
            <TransformScale value="~scale" factor="1" /><TransformScale value="0.5" factor="1" /><TransformTranslate x="~dynamic_pos_x" z="~dynamic_pos_y" />
            <TransformIconOrientation order="150" />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_4x4" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="pos_local_player"/>'''


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    names = {n.lower(): n for n in zf.namelist()}
    tmp = tempfile.mkdtemp()
    args = []
    for f, edits in EDITS.items():
        name = names[(P + f).lower()]
        raw = zf.read(name)
        bom = raw.startswith(b'\xef\xbb\xbf')
        t = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in t else '\n'
        t = t.replace('\r\n', '\n')
        if MARK in t:
            sys.exit(f'make_v49c_minimap: already applied ({f})')
        for old, new, n in edits:
            if t.count(old) != n:
                raise SystemExit(f'{f}: "{old[:60]}" found {t.count(old)} times, want {n}')
            t = t.replace(old, new)
        if f == 'MapIncludeMainVehicles.xml':
            if t.count(DISC) != 1:
                raise SystemExit(f'{f}: free-roam disc symbolizer found {t.count(DISC)} times')
            t = t.replace(DISC, ARROW)
        data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
        xml.dom.minidom.parseString(data)
        out = os.path.join(tmp, f)
        open(out, 'wb').write(data)
        args.append(f'{name}={out}')
    zf.close()
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o] + args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: {len(args)} map files updated in {zpath}')


if __name__ == '__main__':
    main()
