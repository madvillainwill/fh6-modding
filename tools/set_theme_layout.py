"""The theme half of the minimap Layout pick (tools/set_minimap_layout.py), baked into a theme's A_Hud.xaml.

Standard and Clean leave the theme as it is. Tight snaps the bottom corners to one grid line (12 units) from the screen
edges, matching the map block: the radar ring and the convoy list move with the map, and the speedo moves the same
distance into its own corner. Every change is a swap between two exact snippets, so picks switch both ways.

python -I tools/set_theme_layout.py <theme mod folder> Standard|Clean|Tight        (--show prints the current state)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from set_minimap_layout import DX, DY, PICKS  # noqa: E402

HUD = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')
PAIRS = [
    ('<Thickness x:Key="VCCC_Thickness_RadarDock">402.5,0,0,45</Thickness>',
     f'<Thickness x:Key="VCCC_Thickness_RadarDock">{402.5 + DX:g},0,0,{45 + DY:g}</Thickness>'),
    ('HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="19.7,0,0,886"',
     f'HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{19.7 + DX:g},0,0,{886 + DY:g}"'),
    ('x:Name="VCCC_Speedo" VerticalAlignment="Bottom" HorizontalAlignment="Right" Margin="0,0,-12.2,9.4"',
     f'x:Name="VCCC_Speedo" VerticalAlignment="Bottom" HorizontalAlignment="Right" Margin="0,0,{-12.2 + DX:g},{9.4 + DY:g}"'),
]


def main():
    args = [x for x in sys.argv[1:] if x != '--show']
    path = os.path.join(args[0], HUD)
    if not os.path.exists(path):
        print('no A_Hud.xaml here: nothing to do')
        return
    raw = open(path, 'rb').read()
    nl = '\r\n' if b'\r\n' in raw else '\n'
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    std = all(t.count(a) == 1 and t.count(b) == 0 for a, b in PAIRS)
    tight = all(t.count(b) == 1 and t.count(a) == 0 for a, b in PAIRS)
    now = 'standard' if std else ('tight' if tight else None)
    if '--show' in sys.argv:
        print(f'theme layout: {now or "unknown"}')
        return
    pick = args[1] if len(args) > 1 else ''
    if pick not in PICKS:
        raise SystemExit('pick one of: ' + ', '.join(PICKS))
    if now is None:
        raise SystemExit('theme layout spots match neither form (hand edited?)')
    want = 'tight' if pick == 'Tight' else 'standard'
    if now == want:
        print(f'theme layout already {want}')
        return
    for a, b in PAIRS:
        t = t.replace(a, b) if want == 'tight' else t.replace(b, a)
    open(path, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t.replace('\n', nl).encode('utf-8'))
    print(f'theme layout {now} -> {want}')


if __name__ == '__main__':
    main()
