"""Compass strip: make the 3x arrow size actually land.

The strip's own map profile set all_sunrise_dynamic_size_1x1 to 36 in a plain resource group, but the shared resources
define the same key in a group restricted to hud profiles (12), and a restricted value beats a plain one. So the strip
kept drawing 12-unit arrows (7 after the 0.6 step): the tiny dots. This moves the 36 into a hud-restricted group of the
strip's own profile. Only that profile changes; the minimap's edge arrows keep their size.

Run once on the committed minimap zip, then set_brand.py.

python -I tools/make_compass_size.py [<UI.zip>]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

PROFILE = 'MapProfiles/MapProfileHudAnchoredItems.xml'
SIZE = '<Resource key="all_sunrise_dynamic_size_1x1" value="36" /> <!-- vibeLiNK navi v10: arrows 3x in the compass -->'
# the file's line ends are mixed around here, so match them loosely and write CRLF
OLD = re.compile(r'    <ResourceGroup>\r?\n        ' + re.escape(SIZE) + r'\r?\n')
NEW = ('    <ResourceGroup profile_type_restriction="hud"> <!-- vibeLiNK compass size: restricted like the shared hud sizes, or theirs wins -->\r\n'
       '        ' + SIZE + '\r\n'
       '    </ResourceGroup>\r\n'
       '    <ResourceGroup>\r\n')


def fix(t):
    if 'vibeLiNK compass size' in t:
        raise SystemExit('compass size step already applied')
    if len(OLD.findall(t)) != 1:
        raise SystemExit('compass profile size line not found once')
    return OLD.sub(lambda m: NEW, t)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, PROFILE, fix)
    mv.repack(z, z + '.new', {PROFILE: data})
    os.replace(z + '.new', z)
    print('compass size done:', z)


if __name__ == '__main__':
    main()
