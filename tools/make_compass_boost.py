"""Compass strip: bigger people markers, second go.

make_compass_size.py put the strip's 36 in a hud-only group, but the shared hud-only 12 still won in game (the dots
stayed tiny), so two restricted values for one key go to the shared file. This one doesn't fight over a key:

  shared resources   new key vccc_compass_boost = 1, in the plain group
  edge-arrow group   one more scale step that multiplies by vccc_compass_boost (x1 on the minimap: no change there)
  compass profile    vccc_compass_boost = 3 in its hud-only group; a restricted value beats a plain one, and this is
                     the only restricted one

Run once on the committed minimap zip (after make_compass_size.py), then set_brand.py.

python -I tools/make_compass_boost.py [<UI.zip>]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

SHARED = 'MapProfiles/MapIncludes/MapIncludeSharedResources.xml'
ARROWS = 'MapProfiles/MapIncludes/MapIncludeHUDAnchoredItems.xml'
PROFILE = 'MapProfiles/MapProfileHudAnchoredItems.xml'
KEY = 'vccc_compass_boost'
BOOST = 3


def once(t, pattern, repl, what):
    rx = re.compile(pattern)
    if len(rx.findall(t)) != 1:
        raise SystemExit(f'{what} not found once')
    return rx.sub(repl, t)


def shared(t):
    # in the plain group, right under our other size keys
    return once(t, r'(\r?\n)(        )(<Resource key="vccc_mode_size_4x4" value="54" /> <!-- navi v4\.5 -->)',
                lambda m: f'{m[1]}{m[2]}{m[3]}{m[1]}{m[2]}<Resource key="{KEY}" value="1" /> <!-- vibeLiNK compass boost: 1 everywhere, the compass strip raises it -->',
                'shared size keys')


def arrows(t):
    # every group that carries the smaller-edge-arrows step (players; the job arrow too in some builds)
    rx = re.compile(r'(\r?\n)( +)(<TransformScale value="0\.6" factor="1" /> <!-- smaller edge arrows -->)')
    if not rx.search(t):
        raise SystemExit('edge arrow scale step not found')
    return rx.sub(lambda m: f'{m[1]}{m[2]}{m[3]}{m[1]}{m[2]}<TransformScale resource_key="{KEY}" factor="1" /> <!-- vibeLiNK compass boost -->', t)


def profile(t):
    return once(t, r'(\r?\n)( +)(<Resource key="all_sunrise_dynamic_size_1x1" value="36" /> <!-- vibeLiNK navi v10: arrows 3x in the compass -->)',
                lambda m: f'{m[1]}{m[2]}{m[3]}{m[1]}{m[2]}<Resource key="{KEY}" value="{BOOST}" /> <!-- vibeLiNK compass boost -->',
                'compass profile size group')


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        if KEY in f.read(SHARED).decode('utf-8', 'replace'):
            raise SystemExit('compass boost step already applied')
        if 'vibeLiNK compass size' not in f.read(PROFILE).decode('utf-8', 'replace'):
            raise SystemExit('run tools/make_compass_size.py first')
        entries = {SHARED: mv.edit(f, SHARED, shared), ARROWS: mv.edit(f, ARROWS, arrows), PROFILE: mv.edit(f, PROFILE, profile)}
    mv.repack(z, z + '.new', entries)
    os.replace(z + '.new', z)
    print('compass boost done:', z)


if __name__ == '__main__':
    main()
