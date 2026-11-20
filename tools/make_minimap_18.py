"""Minimap build 18 from build 17, all four variants.

Frame: a crisp 3-unit black border outside the map instead of the 1-unit one. The
pink ForzaLink glow from 16 stays inside it.

Map art: an always-on faint art layer under the vector roads (ColourPrimary alpha
--faint), with the full-strength layer still fading in at speed as in 17. If the
game turns out to ignore a colour on tiles, the faint layer just shows at full
strength, which is the build-16 look (art always on). Worst case, no harm done.

Dots: other players +25% (5.5 -> 6.875), friends/convoy 16.5 -> 9.9 (75% of your
13.2 arrow), black borders kept thin (+1 / +1.5).

python -I tools/make_minimap_18.py [--faint 110]
"""
import argparse
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b18')
JOBS = [('UI_17_hybrid.zip', 'UI_18_border.zip'),
        ('UI_17s_hybrid_h512.zip', 'UI_18s_border_h512.zip'),
        ('UI_17n_hybrid_northup.zip', 'UI_18n_border_northup.zip'),
        ('UI_17ns_hybrid_northup_h512.zip', 'UI_18ns_border_northup_h512.zip')]
ANNA = 'Controls/HUDAnnaControl.xaml'
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
BRIO = 'MapProfiles/MapProfileBrioHud.xml'
MY_ICON = 13.2               # your arrow, as the base build has it
OTHERS, FRIENDS = round(5.5 * 1.25, 3), round(MY_ICON * 0.75, 2)


def edit(t, old, new, what):
    n = t.count(old)
    if n != 1:
        raise SystemExit(f'{what}: expected 1, found {n}')
    return t.replace(old, new)


def anna(t, a):
    """3-unit stroke preset for the frame, then the old 1-unit frame swapped for it. Margin -3
    is the full stroke width, so the border sits outside the map instead of eating into it."""
    t = edit(t, '            <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_Dot"',
             '            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_MapFrame"\n'
             '                BasedOn="{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}"\n'
             '                CornerRadius="0,0,0,0"\n'
             '                Thickness="3"/>\n'
             '            <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_Dot"', 'frame preset')
    return edit(t, '<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare3}" Color="#FF000000" Margin="-1"/>',
                '<local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#FF000000" Margin="-3"/> <!-- VCCC 18: crisp 3-unit black border (was 1) -->',
                'map frame')


def veh(t, a):
    """Dot and border sizes. Each old value is matched together with its VCCC comment, so a
    base from the wrong build can't slip through."""
    t = edit(t, '<Value value="5.5"> <!-- VCCC 13: other players -25% (was 7.33) -->',
             f'<Value value="{OTHERS}"> <!-- VCCC 18: other players +25% (13-17: 5.5) -->', 'others')
    t = edit(t, '<Value value="6.5"> <!-- VCCC 13: thin border for the smaller dot (10-12: 10.5) -->',
             f'<Value value="{OTHERS + 1}"> <!-- VCCC 18: thin border (13-17: 6.5) -->', 'others border')
    t = edit(t, '<Value value="16.5"> <!-- VCCC 08: friends/convoy 1.5x (was 11) -->',
             f'<Value value="{FRIENDS}"> <!-- VCCC 18: friends/convoy = 75% of your icon ({MY_ICON}); 08-17: 16.5 -->', 'friends')
    return edit(t, '<Value value="18"> <!-- VCCC 13: thin border (10-12: 21.5) -->',
                f'<Value value="{FRIENDS + 1.5}"> <!-- VCCC 18: thin border (13-17: 18) -->', 'friends border')


def brio(t, a):
    """A copy of the tiles symbolizer at sort_order 0 with a faint ColourPrimary, under the
    existing one (sort_order 1) that build 17 fades in at speed. The copy has no
    VisibleRange, so it's always on."""
    full = '<Group name="FogOfWar"><Symbolizer type="tiles_fow" sort_order="1"><Texture resource_key="background_textures_3_load_on_demand"/>'
    faint = ('<Group name="FogOfWar">'
             f'<Symbolizer type="tiles_fow" sort_order="0"><Texture resource_key="background_textures_3_load_on_demand"/>'
             f'<ColourPrimary r="255" g="255" b="255" a="{a.faint}"/> <!-- VCCC 18: always-on faint art under the roads -->'
             '<TransformScale resource_key="background_size" order="0"/><TransformIconPosition order="10000"/>'
             '<TransformTranslate resource_key="background_offset" order="10"/><Tiles resource_key="background_tiles_3"/>'
             '<Season resource_key="texture_season_replace_string"/></Symbolizer>\n          '
             '<Symbolizer type="tiles_fow" sort_order="1"><Texture resource_key="background_textures_3_load_on_demand"/>')
    return edit(t, full, faint, 'tiles layer')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--faint', type=int, default=110, help='alpha 0-255 of the always-on art layer')
    a = ap.parse_args()
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        z = zipfile.ZipFile(os.path.join(B, src))
        repl = []
        for entry, fn in ((ANNA, anna), (VEH, veh), (BRIO, brio)):
            raw = z.read(entry)
            bom = raw.startswith(b'\xef\xbb\xbf')
            s = raw.decode('utf-8-sig')
            nl = '\r\n' if '\r\n' in s else '\n'
            out = fn(s.replace('\r\n', '\n'), a).replace('\n', nl)
            data = (b'\xef\xbb\xbf' if bom else b'') + out.encode('utf-8')
            xml.dom.minidom.parseString(data)
            p = os.path.join(W, dst + '__' + entry.replace('/', '__'))
            open(p, 'wb').write(data)
            repl.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), os.path.join(B, src),
                            os.path.join(B, dst)] + repl, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')
    print(f'others {OTHERS}, friends {FRIENDS}, faint art alpha {a.faint}')


if __name__ == '__main__':
    main()
