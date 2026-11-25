"""Map step 11-25: you purple on the world / pause map too (and the pause menu's live map tile, which draws the same
icons), non-friends half size on the minimap. Value edits only.

  MapIncludeMainVehicles   your arrow and your off-screen arrow 255,176,0 (amber) -> 155,48,255 (#9B30FF)
  MapIncludeHudVehicles    vccc_chev_size_other 12.48 -> 6.24 (set_minimap_arrow_size.py's normal size follows)

Run on the committed minimap zip, then set_brand.py. Refuses twice.  python -I tools/make_map_v15.py [<UI.zip>]
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK map v15'
MAIN = 'MapProfiles/MapIncludes/MapIncludeMainVehicles.xml'
HUDV = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
AMBER = '<ColourPrimary r="255" g="176" b="0" a="255" /><ColourSecondary r="255" g="176" b="0" a="255" /> <!-- you: amber -->'
PURPLE = f'<ColourPrimary r="155" g="48" b="255" a="255" /><ColourSecondary r="155" g="48" b="255" a="255" /> <!-- you: purple ({MARK}) -->'


def main_fix(t):
    if MARK in t:
        raise SystemExit('already applied')
    if t.count(AMBER) != 2:
        raise SystemExit(f'expected your 2 amber arrows, got {t.count(AMBER)}')
    return t.replace(AMBER, PURPLE)


def hud_fix(t):
    a = '<Resource key="vccc_chev_size_other" value="12.48"'
    if t.count(a) != 1:
        raise SystemExit('non-friend size not found once at 12.48')
    return t.replace(a, '<Resource key="vccc_chev_size_other" value="6.24"')


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = {MAIN: mv.edit(f, MAIN, main_fix), HUDV: mv.edit(f, HUDV, hud_fix)}
    mv.repack(z, z + '.new', data)
    os.replace(z + '.new', z)
    print('map v15 done:', z)


if __name__ == '__main__':
    main()
