"""Minimap: a soft white underglow under friend and convoy arrows, so the violet reads on dark and light ground.

Uses the game's own soft glow sprite (pos_flash, the link-skill flash) drawn just under each player chevron
(sort 179 under the chevron's 180) in the same rules, so it shows and hides with the arrow. Everyone else gets the
same layer at alpha 0. No filter changes. Refuses to run twice.

python -I tools/make_friend_glow.py [zip ...]
"""
import os
import sys
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
MARK = 'friend glow'
GLOW_ALPHA = 150
GLOW_SIZE = 22          # chevron is 13 for friends

RES = (f'        <!-- {MARK}: white underglow for friends and convoy, nothing for everyone else -->\n'
       f'        <Resource Key="vccc_glow_on" r="255" g="255" b="255" a="{GLOW_ALPHA}" />\n'
       '        <Resource Key="vccc_glow_off" r="255" g="255" b="255" a="0" />\n'
       f'        <Resource key="vccc_glow_size_on" value="{GLOW_SIZE}" />\n'
       '        <Resource key="vccc_glow_size_off" value="1" />\n'
       '        <Resource key="vccc_glow_tint">\n'
       '            <DefaultValue resource_key="vccc_glow_off" />\n'
       '            <Value resource_key="vccc_glow_on"><Filter tag="friend_state" value="friends" /></Value>\n'
       '            <Value resource_key="vccc_glow_on"><Filter tag="car_state" value="convoy" /></Value>\n'
       '            <Value resource_key="vccc_glow_on"><Filter tag="car_state" value="convoy_race_opponent" /></Value>\n'
       '        </Resource>\n'
       '        <Resource key="vccc_glow_size">\n'
       '            <DefaultValue resource_key="vccc_glow_size_off" />\n'
       '            <Value resource_key="vccc_glow_size_on"><Filter tag="friend_state" value="friends" /></Value>\n'
       '            <Value resource_key="vccc_glow_size_on"><Filter tag="car_state" value="convoy" /></Value>\n'
       '            <Value resource_key="vccc_glow_size_on"><Filter tag="car_state" value="convoy_race_opponent" /></Value>\n'
       '        </Resource>\n')

CHEV = '<Symbolizer type="icon" sort_order="180" >\n            <TransformScale order="100" resource_key="vccc_chev_size"/>'
GLOW = ('<Symbolizer type="icon" sort_order="179" > <!-- ' + MARK + ' -->\n'
        '            <TransformScale order="100" resource_key="vccc_glow_size"/>\n'
        '            <TransformIconPosition order="10000"/>\n'
        '            <AtlasSlots resource_key="atlas_4x4" />\n'
        '            <Texture resource_key="atlas_texture" />\n'
        '            <AtlasPos resource_key="pos_flash"/>\n'
        '            <ColourPrimary resource_key="vccc_glow_tint" />\n'
        '            <ColourSecondary resource_key="vccc_glow_tint" />\n'
        '            <animation event="hide" animation="fade_out" />\n'
        '            <animation event="show" animation="fade_in" />\n'
        '        </Symbolizer>\n'
        '        ')


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    anchor = '        <Resource Key="vccc_chev_violet"'
    assert t.count(anchor) == 1
    t = t.replace(anchor, RES.replace('\n', nl) + anchor)
    pat = re.compile(r'<Symbolizer type="icon" sort_order="180" >\s*<TransformScale order="100" resource_key="vccc_chev_size"/>')
    n = len(pat.findall(t))
    if n != 1:
        raise SystemExit(f'expected the one player chevron rule, found {n}')
    return pat.sub(lambda m: GLOW.replace('\n', nl) + m.group(0), t)


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, VEH, apply)
        mv.repack(z, z + '.new', {VEH: data})
        os.replace(z + '.new', z)
        print(f'{z}: underglow under friend / convoy arrows')


if __name__ == '__main__':
    main()
