"""Minimap layout, per PC (the installer's "Layout" pick), baked into a minimap UI.zip (and its loose notification layer).

  Standard  the navi screen as it's been: tag sparks, flipping GPS satellite, COMMS row, corner brackets, 2-unit frame
  Clean     the same map with the extras gone: no tag sparks or streak, no satellite, no COMMS row (LINK / CHAT, the
            options, the chat cards and the distance chip move up into its slot), no corner brackets, a 1-unit frame,
            and the glass behind the map at about half strength so the world shows through (players stay full strength)
  Tight     Clean, with the map block snapped to one grid line (12 units, tools/hud_grid.py) from the left and bottom
            screen edges (the game keeps ~17.4 extra units on the left, so the margin goes negative). The FPS line and
            the pop-up toast move with it here; the radar, convoy list and speedo move in the theme
            (tools/set_theme_layout.py). Experimental: placement rests on the measured 24.4 / 19 gaps.

Every change is a swap between two exact snippets, so picks switch both ways and a file that matches neither is
refused (hand edited, or a step script changed the spot). Only uses things already seen working in game: hiding
pieces, moving them by margin or translate, a thinner frame value and the glass colour. The glass alpha follows the
map-at-night switch (tools/set_minimap_night.py, which runs first): Standard 85% fixed / 65% day + 95% lights on;
Clean and Tight 50% / 50% + 80%.

python -I tools/set_minimap_layout.py <zip> Standard|Clean|Tight        (--show prints the current pick)
"""
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402

PICKS = ['Standard', 'Clean', 'Tight']
DEFAULT = 'Standard'
HID = ' Visibility="Collapsed"'
UP = 25   # the COMMS box pitch in navi-stack units (boxes at 32 / 57 / 82)
FRAME = ('x:Key="VCCC_Preset_MapFrame"\n                BasedOn="{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}"\n'
         '                CornerRadius="0,0,0,0"')

# Clean and Tight: (standard, clean) pairs; each must be in the file exactly once in one form or the other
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

# Tight only: one grid line from the left and bottom edges
LINE = 12.0
DX = -(24.4 - LINE)     # measured visible side gap 24.4 -> 12
DY = -(19.0 - LINE)     # measured visible bottom gap 19 -> 12
TIGHT = [('Margin="7,0,0,19"\n    >', f'Margin="{7 + DX:g},0,0,{19 + DY:g}"\n    >')]
NOTE = 'UI/Scenes/Anthem/A_NotificationLayer.xaml'
TIGHT_NOTE = [('<Viewbox HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="264.8,0,0,813"',
               f'<Viewbox HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{264.8 + DX:g},0,0,{813 + DY:g}"')]
# the toast's width and bottom are baked per screen by the installer, so Tight shifts it with a translate instead
TOAST = re.compile(r'(<!-- vibeLiNK toast:[^\n]*\n\s*<Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="[\d.]+" Margin="0,0,0,[\d.]+">)'
                   r'(<Grid\.RenderTransform><TranslateTransform X="[-\d.]+" Y="[-\d.]+"/></Grid\.RenderTransform> <!-- vibeLiNK layout -->)?')
TOAST_TAIL = f'<Grid.RenderTransform><TranslateTransform X="{DX:g}" Y="{-DY:g}"/></Grid.RenderTransform> <!-- vibeLiNK layout -->'

# glass under the map: (night off, night on by day, night on with lights)
GLASS = {'Standard': ('D8', 'A6', 'F2'), 'Clean': ('80', '80', 'CC'), 'Tight': ('80', '80', 'CC')}
G_OFF = re.compile(r'(<local:FZMaterial Preset="\{StaticResource VCCC_Preset_Square\}" Color="#)([0-9A-F]{2})(050508"/> <!-- VCCC 41: dark glass under the map -->)')
G_ON = re.compile(r'(<!-- vibeLiNK night: dark glass under the map[^>]*-->.*?<Setter Property="Color" Value="#)([0-9A-F]{2})(050508"/>.*?'
                  r'<Setter Property="Color" Value="#)([0-9A-F]{2})(050508"/>)', re.S)


def state(t, pairs):
    if all(t.count(a) == 1 and t.count(b) == 0 for a, b in pairs):
        return 'a'
    if all(t.count(b) == 1 and t.count(a) == 0 for a, b in pairs):
        return 'b'
    return None


def current(t, note):
    c, k, n = state(t, PAIRS), state(t, TIGHT), state(note, TIGHT_NOTE)
    return {('a', 'a', 'a'): 'Standard', ('b', 'a', 'a'): 'Clean', ('b', 'b', 'b'): 'Tight'}.get((c, k, n))


def swap(t, pairs, on):
    for a, b in pairs:
        t = t.replace(a, b) if on else t.replace(b, a)
    return t


def glass(t, pick):
    off, day, night = GLASS[pick]
    t, n = G_OFF.subn(rf'\g<1>{off}\g<3>', t)
    if n == 0:
        t, n = G_ON.subn(rf'\g<1>{day}\g<3>{night}\g<5>', t)
    if n != 1:
        raise SystemExit(f'map glass: {n} found, expected 1')
    return t


def toast(note, pick):
    m = TOAST.search(note)
    if not m:
        raise SystemExit('toast line not found in the notification layer')
    return note[:m.start()] + m.group(1) + (TOAST_TAIL if pick == 'Tight' else '') + note[m.end():]


def read_text(raw):
    return raw.decode('utf-8-sig').replace('\r\n', '\n'), ('\r\n' if b'\r\n' in raw else '\n'), raw.startswith(b'\xef\xbb\xbf')


def main():
    args = [x for x in sys.argv[1:] if x != '--show']
    zpath = args[0]
    with zipfile.ZipFile(zpath) as f:
        t, nl, bom = read_text(f.read(mv.HUD))
    npath = os.path.join(os.path.dirname(os.path.abspath(zpath)), *NOTE.split('/'))
    note, nnl, nbom = read_text(open(npath, 'rb').read())
    now = current(t, note)
    if '--show' in sys.argv:
        print(f'layout: {now or "unknown (hand edited?)"}')
        return
    pick = args[1] if len(args) > 1 else ''
    if pick not in PICKS:
        raise SystemExit('pick one of: ' + ', '.join(PICKS))
    if now is None:
        raise SystemExit('layout spots match no pick (hand edited, or a step script moved them)')
    t2 = glass(swap(swap(t, PAIRS, pick != 'Standard'), TIGHT, pick == 'Tight'), pick)
    note2 = toast(swap(note, TIGHT_NOTE, pick == 'Tight'), pick)
    if t2 == t and note2 == note:
        print(f'layout already {pick}')
        return
    if note2 != note:
        open(npath, 'wb').write((b'\xef\xbb\xbf' if nbom else b'') + note2.replace('\n', nnl).encode('utf-8'))
    if t2 != t:
        mv.repack(zpath, zpath, {mv.HUD: (b'\xef\xbb\xbf' if bom else b'') + t2.replace('\n', nl).encode('utf-8')})
    print(f'layout {now} -> {pick}')


if __name__ == '__main__':
    main()
