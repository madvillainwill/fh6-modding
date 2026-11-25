"""World map picture dimmer: the big map's snow and sand were blinding under the icons.

The world map draws its picture from MapIncludeMainCommon (three tile layers, levels 0/2/3), the pause map from its own
layer in MapProfileBrioPause. Icons, roads and routes sit on top, so tinting just the picture keeps them at full strength.
Value edits only. Run on the committed minimap zip, then set_brand.py. Refuses twice.

python -I tools/make_map_dim.py [<UI.zip>]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK map dim'
TINT = (112, 112, 120)      # ~45% of white with a hint of blue: snow reads grey, icons pop
COMMON = 'MapProfiles/MapIncludes/MapIncludeMainCommon.xml'
PAUSE = 'MapProfiles/MapProfileBrioPause.xml'
COL = f'<ColourPrimary r="{TINT[0]}" g="{TINT[1]}" b="{TINT[2]}" a="255" />'


def common(t):
    if MARK in t:
        raise SystemExit('already applied')
    pat = re.compile(r'(<Symbolizer type="tiles_fow"[^>]*>\s*<Texture resource_key="background_textures_[023](?:_load_on_demand)?" />)')
    t, n = pat.subn(lambda m: m.group(1) + f' {COL} <!-- {MARK} -->', t)
    if n != 3:
        raise SystemExit(f'expected 3 world map tile layers, got {n}')
    return t


def pause(t):
    if MARK in t:
        raise SystemExit('already applied')
    old = '<ColourPrimary r="140" g="140" b="148" a="255" /> <!-- VCCC: darker map picture -->'
    if t.count(old) != 1:
        raise SystemExit('pause map tint not found once')
    return t.replace(old, f'{COL} <!-- {MARK} -->')


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = {COMMON: mv.edit(f, COMMON, common), PAUSE: mv.edit(f, PAUSE, pause)}
    mv.repack(z, z + '.new', data)
    os.replace(z + '.new', z)
    print('map dim done:', z)


if __name__ == '__main__':
    main()
