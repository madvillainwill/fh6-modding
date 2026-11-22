"""v4.9s on the staged VCCC-Minimap UI.zip (or a zip passed in): your arrow keeps its size when the game zooms the
minimap out (estates). Refuses to run twice.

Map icons are sized in world units, so when an estate pulls the camera out (free roam sits at distance 170) our small
amber arrow shrinks to a speck and then vanishes; the stock arrow is ~7x bigger and survives. The map can't tell us
the distance, but VisibleRange can switch layers by it: the normal arrow now fades out past 220-260 (same as the map
picture, v4.9r) and four bigger copies take over in steps, each sized for the middle of its range and cross-fading into
the next, so the arrow stays roughly the same size on screen out to any zoom. Only symbolizers are added to the
local-player group; its filter is untouched.

python -I tools/make_v49s_minimap.py [zip]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
MARK = 'v4.9s'
FREE = 170.0                    # free-roam camera distance
BASE = 0.18326                  # the arrow's second scale step
# (min, min_fade, max_fade, max): visible from min, full at min_fade, starts fading at max_fade, gone at max (0 = no limit)
RANGES = [(0, 0, 220, 260), (220, 260, 380, 420), (380, 420, 650, 700), (650, 700, 1100, 1200), (1100, 1200, 0, 0)]
MID = [FREE, 320, 540, 900, 1500]   # size each layer for this distance

ANCHOR_RES = '<Resource Key="vccc_col_violet" r="166" g="107" b="255" a="255" /> <!-- friends and convoy: bright violet (v4.9c) -->'
SYM_HEAD = '''    <Group name="vehicle_player_local_plain">
        <Symbolizer name="main_foreground" type="icon" sort_order="600">
            <TransformScale order="100" resource_key="vccc_player_size_4x4" />
            <TransformScale order="101" value="0.18326" factor="1" /> <!-- VCCC 35: half size (second scale step) -->
'''
SYM_REST = '''            <TransformIconOrientation order="150" />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_4x4" />
            <AtlasPos resource_key="pos_local_player" />
            <Texture resource_key="atlas_texture" />
            <ColourPrimary r="255" g="176" b="0" a="255" /> <!-- you: amber -->
            <ColourSecondary r="255" g="176" b="0" a="255" />
            <animation event="hide" animation="ghost" />
            <animation event="show" animation="unghost" />
        </Symbolizer>
'''


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        sys.exit('make_v49s_minimap: already applied')
    for s in (ANCHOR_RES, SYM_HEAD + SYM_REST):
        if t.count(s) != 1:
            raise SystemExit(f'anchor found {t.count(s)} times: {s[:60]!r}')
    res = ''.join(f'\n        <Resource key="vccc_you_range_{i}" min_distance="{a}" min_fade_distance="{b}" max_distance="{d}" max_fade_distance="{c}" />'
                  for i, (a, b, c, d) in enumerate(RANGES))
    t = t.replace(ANCHOR_RES, ANCHOR_RES + f' <!-- {MARK}: your arrow layers by camera distance -->' + res)
    out = ''
    for i, mid in enumerate(MID):
        if i == 0:
            out += SYM_HEAD + f'            <VisibleRange resource_key="vccc_you_range_0"/> <!-- {MARK}: fades out when the game zooms out -->\n' + SYM_REST
        else:
            out += (f'        <Symbolizer name="vccc_you_far_{i}" type="icon" sort_order="600"> <!-- {MARK}: bigger copy for distance ~{mid} -->\n'
                    f'            <TransformScale order="100" resource_key="vccc_player_size_4x4" />\n'
                    f'            <TransformScale order="101" value="{BASE * mid / FREE:.5f}" factor="1" />\n'
                    f'            <VisibleRange resource_key="vccc_you_range_{i}"/>\n' + SYM_REST)
    t = t.replace(SYM_HEAD + SYM_REST, out)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'MapIncludeHudVehicles.xml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: your arrow in 5 distance layers (x' + ', x'.join(f'{m / FREE:.1f}' for m in MID) + ')')


if __name__ == '__main__':
    main()
