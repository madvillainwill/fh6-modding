"""Navi v15: COMMS: ran into its ACTIVE (the 0.24 tracking doesn't fit beside the bars, 5G and key). Every row's
lettering goes to 0.12 so the rows still match, and the button's ACTIVE sits at 111 from the right (row units): from the
glyph widths in Fonts.zip, COMMS: now ends ~111, ACTIVE spans ~127-198, the bars start at 204.

Run on the committed minimap zip (after make_navi_v14.py), then set_minimap_layout.py Standard and set_brand.py.
Refuses twice.  python -I tools/make_navi_v15.py [<UI.zip>]
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v15'


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v14' not in t:
        raise SystemExit('needs make_navi_v14.py first')
    s = t.index('<Grid x:Name="VCCC_Status"')
    e = t.index('<Grid x:Name="VCCC_Label"', s)
    seg = t[s:e]
    n = seg.count('TrackingAdjust="0.24"')
    if n < 6:
        raise SystemExit(f'row texts: {n}')
    seg = seg.replace('TrackingAdjust="0.24"', 'TrackingAdjust="0.12"')
    a = 'Margin="0,0,115,0" IsHitTestVisible="False" Effect="{StaticResource VCCC_Effect_TextEdge}"/> <!-- vibeLiNK navi v13: clear of the bars -->'
    if seg.count(a) != 1:
        raise SystemExit('button ACTIVE not found once')
    seg = seg.replace(a, a.replace('0,0,115,0', '0,0,111,0').replace('clear of the bars -->', f'clear of the bars; {MARK}: and of COMMS: -->'))
    t = t[:s] + seg + t[e:]
    i = t.index('<UserControl.Resources>') + len('<UserControl.Resources>')
    print('row texts at 0.12:', n)
    return t[:i] + f'\n        <!-- {MARK} (tools/make_navi_v15.py) -->' + t[i:]


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, mv.HUD, hud)
    mv.repack(z, z + '.new', {mv.HUD: data})
    os.replace(z + '.new', z)
    print('navi v15 done:', z)


if __name__ == '__main__':
    main()
