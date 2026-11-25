"""Navi v13: COMMS is the ForzaLink button again (two rows: GPS, COMMS).

The game's chat button (the one that opens the four messages) reads COMMS: with a purple ACTIVE, the signal bars + 5G
and the key at the end, in v12's 436 style. The separate COMMS row is hidden again in the full navi
(set_minimap_layout.py: STACK full 0, 'comms' hidden), so the button, the options, the comet and the distance chip go
back up a row.

Run on the committed minimap zip (after make_navi_v12.py), then set_minimap_layout.py Standard and set_brand.py.
Refuses twice.  python -I tools/make_navi_v13.py [<UI.zip>]
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v13'
ACTIVE_RIGHT = 115   # row units (the row is 0.6216x): clear of the bars + 5G (44..105) and the key


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:110]}')
    return t.replace(a, b)


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v12' not in t:
        raise SystemExit('needs make_navi_v12.py first')
    s = t.index('x:Name="ChatButton"')
    e = t.index('<Grid x:Name="VCCC_Label"', s)
    seg = t[s:e]
    seg = once(seg, 'Text="FORZALINK:" FontFamily="Horizon_A"', 'Text="COMMS:" FontFamily="Horizon_A"')
    seg = once(seg, 'Margin="0,0,60,0" IsHitTestVisible="False" Effect="{StaticResource VCCC_Effect_TextEdge}"/> <!-- vibeLiNK navi v12 -->',
               f'Margin="0,0,{ACTIVE_RIGHT},0" IsHitTestVisible="False" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/> <!-- {MARK}: clear of the bars -->')
    seg = once(seg, 'IsHitTestVisible="False" Visibility="Collapsed"> <!-- vibeLiNK navi v8: bars',
               'IsHitTestVisible="False"> <!-- vibeLiNK navi v8: bars')
    t = t[:s] + seg + t[e:]
    i = t.index('<UserControl.Resources>') + len('<UserControl.Resources>')
    return t[:i] + f'\n        <!-- {MARK} (tools/make_navi_v13.py) -->' + t[i:]


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, mv.HUD, hud)
    mv.repack(z, z + '.new', {mv.HUD: data})
    os.replace(z + '.new', z)
    print('navi v13 done:', z)


if __name__ == '__main__':
    main()
