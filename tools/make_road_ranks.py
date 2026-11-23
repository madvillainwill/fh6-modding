"""Minimap: roads ranked by brightness like a proper navi map, and the map block stops shaking.

Road ranks: every road used to be the same 165 grey once discovered. Now freeways are brightest, A roads a step down,
B roads dimmer, so the big roads read at a glance. Bridges, raised roads and tunnels take the A road grey (most of
them carry the main roads). Dirt, trails and shortcuts keep the game's own colours, and evolving-world roads keep their
pink (each rank is a copy of the game's discovered_road_color switch, evolving-world line included). Undiscovered
roads stay the game's dark grey.

No shake: the root grid's Vibration transform comes out, same as the speedo (that one's been fine in game).

Refuses to run twice.

python -I tools/make_road_ranks.py [zip ...]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

ROADS = 'MapProfiles/MapIncludes/MapIncludeHudRoads.xml'
HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'vibeLiNK road ranks'
RANKS = {'freeway': 232, 'a': 196, 'b': 150}      # greys; the game used 165 for all of them
BASE = 196                                       # bridges, raised roads, tunnels
GROUPS = {'freeways': 'freeway', 'a roads': 'a', 'b roads': 'b'}
SWITCH = ('    <Resource key="discovered_road_color">\n'
          '      <DefaultValue resource_key="color_discovered_road_color" />\n')


def ranks(t):
    if MARK in t:
        raise SystemExit('road ranks already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    # base grey (bridges, raised roads, tunnels and anything else on the plain switch)
    old = '<Resource key="color_discovered_road_color" r="165" g="165" b="165" a="255" />'
    if t.count(old) != 1:
        raise SystemExit('discovered road colour not found once (game update?)')
    t = t.replace(old, f'<Resource key="color_discovered_road_color" r="{BASE}" g="{BASE}" b="{BASE}" a="255" /> <!-- {MARK} -->')
    # one plain grey + one switch (with the evolving-world line) per rank, right after the game's switch
    a = t.index(SWITCH)
    e = t.index('</Resource>', a) + len('</Resource>\n')
    sw = t[a:e]
    add = ''
    for k, v in RANKS.items():
        add += f'    <Resource key="color_vccc_road_{k}" r="{v}" g="{v}" b="{v}" a="255"/>\n'
        add += '\n' + sw.replace('key="discovered_road_color"', f'key="vccc_discovered_road_{k}"', 1) \
                        .replace('resource_key="color_discovered_road_color"', f'resource_key="color_vccc_road_{k}"', 1)
    t = t[:e] + '\n' + add + t[e:]
    # point each ranked group's coloured line at its switch
    for name, k in GROUPS.items():
        g = t.index(f'<Group name="{name}"')
        ge = t.index('</Group>', g)
        blk = t[g:ge]
        blk2, n = re.subn(r'(<Symbolizer type="line_coloured_noalpha_fow"[^>]*>(?:(?!</Symbolizer>).)*?'
                          r'<ColourSecondary resource_key=")discovered_road_color(")',
                          rf'\1vccc_discovered_road_{k}\2', blk, count=1, flags=re.S)
        if n != 1:
            raise SystemExit(f'{name}: coloured road line not found')
        t = t[:g] + blk2 + t[ge:]
    return t.replace('\n', nl)


def still(t):
    if 'Vibration.' not in t:
        raise SystemExit('minimap shake already gone')
    t2, n = re.subn(r'\r?\n *<Grid\.RenderTransform>\s*<TransformGroup>\s*<RotateTransform Angle="\{Binding Vibration\.OffsetAngle\}"/>\s*'
                    r'<TranslateTransform X="\{Binding Vibration\.OffsetX\}" Y="\{Binding Vibration\.OffsetY\}"/>\s*</TransformGroup>\s*'
                    r'</Grid\.RenderTransform>', '', t)
    if n != 1 or 'Vibration.' in t2:
        raise SystemExit(f'shake transform: {n} found, expected 1')
    return t2


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            roads = mv.edit(f, ROADS, ranks)
            hud = mv.edit(f, HUD, still)
        mv.repack(z, z + '.new', {ROADS: roads, HUD: hud})
        os.replace(z + '.new', z)
        print(f'{z}: roads ranked (freeway {RANKS["freeway"]}, A {RANKS["a"]}, B {RANKS["b"]}), map shake off')


if __name__ == '__main__':
    main()
