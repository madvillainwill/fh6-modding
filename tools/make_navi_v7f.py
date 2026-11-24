"""Navi v7f: chat cards a touch lighter, the same 65% black as the convoy rows (was 90%).
Their spot (same 8.75 padding as every other box) is set_minimap_layout.py's chat_top.
Run on the committed minimap zip (after v7e). Refuses twice.  python -I tools/make_navi_v7f.py <UI.zip>
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v7f'
ENTRY = 'Controls/HUDAnnaControl.xaml'
OLD = '''                                Color="#E6050508"
                                HorizontalAlignment="Left"
                                Margin="0,1,0,1"'''
NEW = '''                                Color="#A6050508"
                                HorizontalAlignment="Left"
                                Margin="0,1,0,1"'''


def minimap(t):
    if MARK in t or 'vibeLiNK navi v7e' not in t:
        raise SystemExit('already applied, or navi v7e missing')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if t.count(OLD) != 1:
        raise SystemExit(f'chat card glass not found once ({t.count(OLD)})')
    t = t.replace(OLD, NEW).replace('<!-- vibeLiNK navi v7e -->', f'<!-- vibeLiNK navi v7e -->\n            <!-- {MARK} -->', 1)
    return t.replace('\n', nl)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, ENTRY, minimap)
    mv.repack(z, z + '.new', {ENTRY: data})
    os.replace(z + '.new', z)
    print('navi v7f done:', z)


if __name__ == '__main__':
    main()
