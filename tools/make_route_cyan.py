"""The group / convoy route line on the minimap and the main map: violet -> cyan, to match the friend and convoy arrows
(tools/make_player_cyan.py; the user's pick, 2026-11-24). Your own route stays amber. Value edits only.

Run on the committed minimap zip (after make_player_cyan.py), then set_minimap_layout.py Standard and set_brand.py.
Refuses twice.  python -I tools/make_route_cyan.py [<UI.zip>]
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

INC = 'MapProfiles/MapIncludes/'
EDITS = {
    INC + 'MapIncludeColorblindModeDefault.xml': [
        ('<Resource key="color_group_route" r="166" g="107" b="255" a="255" /> <!-- v4.9c -->',
         '<Resource key="color_group_route" r="95" g="246" b="255" a="255" /> <!-- group / convoy route: cyan like the friend arrows -->'),
    ],
    INC + 'MapIncludeSharedResources.xml': [
        ('<Resource key="color_convoy" r="166" g="107" b="255" a="255" /> <!-- nothing reads this one, the violet lives in the route and player colours -->',
         '<Resource key="color_convoy" r="95" g="246" b="255" a="255" /> <!-- nothing reads this one; the convoy colour lives in the route and player colours -->'),
    ],
}


def fix(name):
    def f(t):
        for a, b in EDITS[name]:
            if t.count(a) != 1:
                raise SystemExit(f'{name}: not found once ({t.count(a)}): {a[:70]}  (already applied?)')
            t = t.replace(a, b)
        return t
    return f


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as zf:
        data = {n: mv.edit(zf, n, fix(n)) for n in EDITS}
    mv.repack(z, z + '.new', data)
    os.replace(z + '.new', z)
    print('group route cyan:', z)


if __name__ == '__main__':
    main()
