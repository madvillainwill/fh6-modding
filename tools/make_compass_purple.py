"""Compass strip: the N marks and your heading tick in the palette purple (#9B30FF). The compass came back from an older
copy (build 616) with the old violet #C9A6FF. Value edits only. Run on the committed minimap zip, then set_brand.py.

python -I tools/make_compass_purple.py [<UI.zip>]
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402


def fix(t):
    s = t.index('<!-- vibeLiNK compass (experimental)')
    e = t.index('<!-- navi v4.9: the whole navi stack 1.25x', s)
    seg = t[s:e]
    n = seg.count('#FFC9A6FF')
    if n != 4:
        raise SystemExit(f'expected 4 violet bits in the compass, got {n}')
    return t[:s] + seg.replace('#FFC9A6FF', '#FF9B30FF') + t[e:]


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, mv.HUD, fix)
    mv.repack(z, z + '.new', {mv.HUD: data})
    os.replace(z + '.new', z)
    print('compass purple done:', z)


if __name__ == '__main__':
    main()
