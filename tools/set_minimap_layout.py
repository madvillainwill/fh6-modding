"""Minimap layout, per PC (the installer's "Layout" pick), baked into a minimap UI.zip.

  Standard  the navi screen as it's been: tag sparks, flipping GPS satellite, COMMS row, corner brackets, 2-unit frame
  Clean     the same map with the extras gone: no tag sparks or streak, no satellite, no COMMS row (LINK / CHAT, the
            options, the chat cards and the distance chip move up into its slot), no corner brackets, a 1-unit frame,
            and the glass behind the map at about half strength so the world shows through (players stay full strength)

Every change is a swap between two exact snippets, so picks switch both ways and a file that matches neither is
refused (hand edited, or a step script changed the spot). Only uses things already seen working in game: hiding
pieces, moving them by margin, a thinner frame value and the glass colour. The glass alpha follows the map-at-night
switch (tools/set_minimap_night.py): Standard 85% fixed / 65% day + 95% lights on; Clean 50% / 50% + 80%.

python -I tools/set_minimap_layout.py <zip> Standard|Clean        (--show prints the current pick)
"""
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402

PICKS = ['Standard', 'Clean']
DEFAULT = 'Standard'
HID = ' Visibility="Collapsed"'
UP = 25   # the COMMS box pitch in navi-stack units (boxes at 32 / 57 / 82)

FRAME = ('x:Key="VCCC_Preset_MapFrame"\n                BasedOn="{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}"\n'
         '                CornerRadius="0,0,0,0"')
# (standard, clean) pairs; each must be in the file exactly once in one form or the other
PAIRS = [
    ('<Grid x:Name="VCCC_Comms" HorizontalAlignment', '<Grid x:Name="VCCC_Comms"' + HID + ' HorizontalAlignment'),
    ('<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Width="15" Height="15" Margin="0,0,-1,5" IsHitTestVisible="False"> <!-- sat frames',
     '<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Width="15" Height="15" Margin="0,0,-1,5" IsHitTestVisible="False"' + HID + '> <!-- sat frames'),
    ('<Grid Width="190" Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom"> <!-- navi v4.5: unclipped again',
     '<Grid Width="190" Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom"' + HID + '> <!-- navi v4.5: unclipped again'),
    ('<Decorator ClipToBounds="True" VerticalAlignment="Bottom" Height="7" Margin="0,0,0,-4.5" IsHitTestVisible="False">',
     '<Decorator ClipToBounds="True" VerticalAlignment="Bottom" Height="7" Margin="0,0,0,-4.5" IsHitTestVisible="False"' + HID + '>'),
    ('<Decorator x:Name="BottomButtons" Width="728" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,82,0,0"',
     f'<Decorator x:Name="BottomButtons" Width="728" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,{82 - UP},0,0"'),
    ('<Grid x:Name="VCCC_Options" Width="204" Height="151" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,82,0,0"',
     f'<Grid x:Name="VCCC_Options" Width="204" Height="151" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,{82 - UP},0,0"'),
    ('<Grid x:Name="VCCC_History" Width="300" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,82,0,0"',
     f'<Grid x:Name="VCCC_History" Width="300" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,{82 - UP},0,0"'),
    ('<Setter Property="Margin" Value="14,112,0,0"/> <!-- navi v4.0: under LINK -->',
     f'<Setter Property="Margin" Value="14,{112 - UP},0,0"/> <!-- navi v4.0: under LINK -->'),
    ('<Grid IsHitTestVisible="False" Margin="-2" ZPanel.ZIndex="4">', '<Grid IsHitTestVisible="False" Margin="-2" ZPanel.ZIndex="4"' + HID + '>'),
    (FRAME + '\n                Thickness="2"/>', FRAME + '\n                Thickness="1"/>'),
    ('<local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#FF000000" Margin="-2"/>',
     '<local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#FF000000" Margin="-1"/>'),
    ('<local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#FFE8EBEF" Margin="-2"/>',
     '<local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#FFE8EBEF" Margin="-1"/>'),
]
# glass under the map: (night off, night on by day, night on with lights)
GLASS = {'Standard': ('D8', 'A6', 'F2'), 'Clean': ('80', '80', 'CC')}
G_OFF = re.compile(r'(<local:FZMaterial Preset="\{StaticResource VCCC_Preset_Square\}" Color="#)([0-9A-F]{2})(050508"/> <!-- VCCC 41: dark glass under the map -->)')
G_ON = re.compile(r'(<!-- vibeLiNK night: dark glass under the map[^>]*-->.*?<Setter Property="Color" Value="#)([0-9A-F]{2})(050508"/>.*?'
                  r'<Setter Property="Color" Value="#)([0-9A-F]{2})(050508"/>)', re.S)


def current(t):
    std = all(t.count(a) == 1 and t.count(b) == 0 for a, b in PAIRS)
    cln = all(t.count(b) == 1 and t.count(a) == 0 for a, b in PAIRS)
    return 'Standard' if std else ('Clean' if cln else None)


def glass(t, pick):
    off, day, night = GLASS[pick]
    t, n = G_OFF.subn(rf'\g<1>{off}\g<3>', t)
    if n == 0:
        t, n = G_ON.subn(rf'\g<1>{day}\g<3>{night}\g<5>', t)
    if n != 1:
        raise SystemExit(f'map glass: {n} found, expected 1')
    return t


def main():
    args = [x for x in sys.argv[1:] if x != '--show']
    zpath = args[0]
    with zipfile.ZipFile(zpath) as f:
        raw = f.read(mv.HUD)
    nl = '\r\n' if b'\r\n' in raw else '\n'
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    now = current(t)
    if '--show' in sys.argv:
        print(f'layout: {now or "unknown (hand edited?)"}')
        return
    pick = args[1] if len(args) > 1 else ''
    if pick not in PICKS:
        raise SystemExit('pick one of: ' + ', '.join(PICKS))
    if now is None:
        raise SystemExit('layout spots match neither pick (hand edited, or a step script moved them)')
    t2 = t
    if now != pick:
        for a, b in PAIRS:
            t2 = t2.replace(a, b) if pick == 'Clean' else t2.replace(b, a)
    t2 = glass(t2, pick)
    if t2 == t:
        print(f'layout already {pick}')
        return
    bom = raw.startswith(b'\xef\xbb\xbf')
    mv.repack(zpath, zpath, {mv.HUD: (b'\xef\xbb\xbf' if bom else b'') + t2.replace('\n', nl).encode('utf-8')})
    print(f'layout {now} -> {pick}')


if __name__ == '__main__':
    main()
