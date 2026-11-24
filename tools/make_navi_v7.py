"""Navi screen v7: one row fewer and everything one inset (8.75 on screen) in from the map frame.

  title     VIBELINK// 12 tall on screen and 1.5x wide, build line at the right end of the same row, a thin white line
            under it that fades out to the right, with a white comet running along it
  rows      GPS//  ...  ACTIVE
            FORZALINK//  ...  [key]      (the COMMS box is gone, the LINK button takes its row)
  options   the 4 ForzaLink messages open UNDER FORZALINK (the button stays up), one column, same boxes, text centred,
            each message's key at its right end
  sizes     FORZALINK// and the distance chip at 10 on screen like everything else
  radar     ring one inset in from the right, top level with GPS// (set_minimap_layout.py RING_IN / RING_TOP)

Stack drops: GPS 48 -> 29, LINK 93 -> 49, options 93 -> 74, distance 123 -> 79, title 14 -> 6.8, title row 18 -> 12 tall (stack units).
Run on the committed (v6) minimap zip, then set_minimap_layout.py Standard and set_brand.py. Refuses to run twice.

python -I tools/make_navi_v7.py <UI.zip>
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v7'
ENTRY = 'Controls/HUDAnnaControl.xaml'
TITLE_CAP = 7.68            # 12 on screen (x1.5625)
TITLE_W = 1.5
ROW_W = 222.6               # title row: box edge to one inset short of the radar ring (stack units)
LINK_CAP = 10.296           # 10 on screen inside the button's 0.6216


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:90]}')
    return t.replace(a, b)


def close_of(t, start, tag='Grid'):
    """Index just past the element that opens at start (same-tag depth count)."""
    depth = 0
    for m in re.finditer(rf'<(/?){tag}\b[^>]*?(/?)>', t[start:]):
        if m.group(1):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(2):
            depth += 1
    raise SystemExit(f'unclosed {tag}')


def rows(t):
    for a, b in [('Margin="14,48,0,0" Width="112" Height="13"', 'Margin="14,29,0,0" Width="112" Height="13"'),
                 ('Margin="14,73,0,0" Width="112" Height="13"', 'Margin="14,54,0,0" Width="112" Height="13"')]:
        t = once(t, a, b)
    t = re.sub(r'(<Decorator x:Name="BottomButtons" [^>]*Margin="7,)93(,0,0")', r'\g<1>49\2', t)
    t = once(t, ' ZPanel.ZIndex="11" Style="{StaticResource VCCC_Style_BottomButtons}">',
             ' ZPanel.ZIndex="11"> <!-- navi v7: stays up while the messages are open -->')
    t = once(t, '<Grid x:Name="VCCC_Options" Width="126" Height="151" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,93,0,0"',
             '<Grid x:Name="VCCC_Options" Width="126" Height="151" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,74,0,0"')
    return once(t, '<Setter Property="Margin" Value="14,123,0,0"/> <!-- navi v4.0: under LINK -->',
                '<Setter Property="Margin" Value="14,79,0,0"/> <!-- navi v4.0: under LINK -->')


def link(t):
    """FORZALINK// on the left, the key picture at the right end of the box."""
    k = t.index('<Grid VerticalAlignment="Center"> <!-- vibeLiNK forzalink: key glyph')
    e = close_of(t, k)
    glyph = t[k:e]
    rest = t[e:]
    dec = re.match(r'\s*<Decorator Width="11\.3"/>', rest)
    if not dec:
        raise SystemExit('gap after the key not found')
    t = t[:k] + rest[dec.end():].lstrip('\n')
    t = once(t, '<local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_QuickChat}" Text="FORZALINK"',
             f'<local:FZTextBlock Style="{{StaticResource A_Style_FZTextBlock_QuickChat}}" Text="FORZALINK//" CapHeight="{LINK_CAP}"')
    i = t.index('Text="FORZALINK//"')
    j = t.index('</StackPanel>', i) + len('</StackPanel>')
    moved = glyph.replace('<Grid VerticalAlignment="Center"> <!-- vibeLiNK forzalink: key glyph',
                          '<Grid VerticalAlignment="Center" HorizontalAlignment="Right" Margin="0,0,11.3,0"> <!-- navi v7: key at the end; vibeLiNK forzalink: key glyph', 1)
    return t[:j] + '\n' + moved + t[j:]


def options(t):
    """Message rows: text centred, key at the right end."""
    a = t.index('<DataTemplate x:Key="A_DataTemplate_SpeechItem">')
    e = t.index('</DataTemplate>', a)
    blk = t[a:e]
    blk = once(blk, '<Viewbox DockPanel.Dock="Left" Width="13" Height="13" Stretch="Uniform" VerticalAlignment="Center" Margin="0,0,3,0">',
               '<Viewbox DockPanel.Dock="Right" Width="13" Height="13" Stretch="Uniform" VerticalAlignment="Center" Margin="3,0,0,0">')
    blk = once(blk, '<DockPanel Margin="0,5" >', '<DockPanel Margin="19,5,0,5"> <!-- navi v7: 16 for the key + its gap, 3 more for the row 4 vs 7 side margins: dead centre -->')
    blk = once(blk, '''                                <local:FZTextBlock
                                    Text="{Binding Command}"
                                    Style="{StaticResource A_Style_FZTextBlock_AutoScrollCommandItem}"/>''',
               '''                                <local:FZTextBlock
                                    Text="{Binding Command}"
                                    HorizontalAlignment="Center"
                                    Style="{StaticResource A_Style_FZTextBlock_AutoScrollCommandItem}"/>''')
    t = t[:a] + blk + t[e:]
    return once(t, '<Setter Property="Text" Value="{Binding DestinationDistance}"/>\n                <Setter Property="CapHeight" Value="8.533"/>',
                '<Setter Property="Text" Value="{Binding DestinationDistance}"/>\n                <Setter Property="CapHeight" Value="6.4"/>')


def title(t):
    t = once(t, 'Margin="7,14,0,0" Tag="vibeLiNK type pass 1">', f'Margin="7,6.8,0,0" Width="{ROW_W}" Tag="vibeLiNK type pass 1">')
    t = t.replace('Text="VIBELINK//" FontFamily="Horizon_C" CapHeight="8.96"', f'Text="VIBELINK//" FontFamily="Horizon_C" CapHeight="{TITLE_CAP}"')
    # the four title layers get stretched together; the line + comet under them keep the full row width
    a = t.index('<local:FZTextBlock Text="VIBELINK//"', t.index('<Grid x:Name="VCCC_Label"'))   # not the init screen's
    s = t.index('<Grid IsHitTestVisible="False"> <!-- sat dish', a)
    e = close_of(t, s)
    ind = re.search(r'\n([ \t]*)<local:FZTextBlock Text="VIBELINK//"', t[a - 200:a + 40]).group(1)
    t = (t[:a] + f'<Grid HorizontalAlignment="Left"> <!-- navi v7: wide and short -->\n{ind}    '
         f'<Grid.LayoutTransform><ScaleTransform ScaleX="{TITLE_W}" ScaleY="1"/></Grid.LayoutTransform>\n{ind}    '
         + t[a:e].replace('\n', '\n    ') + f'\n{ind}</Grid>' + t[e:])
    t = once(t, '<Grid VerticalAlignment="Top" Height="18">', '<Grid VerticalAlignment="Top" Height="12"> <!-- navi v7: tight to the title -->')
    t = once(t, '<local:FZMaterial VerticalAlignment="Bottom" Height="1" Color="#8CFFFFFF" Margin="0,0,0,-1.5" Visibility="Collapsed"/> <!-- navi v4.9: half as thick, dimmer so the streak reads -->',
             '<Grid VerticalAlignment="Bottom" Height="1" Margin="0,0,0,-1.5" IsHitTestVisible="False"> <!-- navi v7: the line fades out to the right -->'
             '<Grid.OpacityMask><LinearGradientBrush StartPoint="0,0.5" EndPoint="1,0.5"><GradientStop Color="#FFFFFFFF" Offset="0"/>'
             '<GradientStop Color="#00FFFFFF" Offset="1"/></LinearGradientBrush></Grid.OpacityMask><local:FZMaterial Color="#99FFFFFF"/></Grid>')
    t = once(t, '<Grid Style="{StaticResource VCCC_Style_TagLineChase}" Width="24" HorizontalAlignment="Left">',
             '<Grid Style="{StaticResource VCCC_Style_TagLineChase}" Width="40" HorizontalAlignment="Left"> <!-- navi v7: white comet -->')
    t = once(t, '<local:FZMaterial Color="#59FFFFFF" HorizontalAlignment="Left" VerticalAlignment="Center" Width="14" Height="1"/>\n'
                '                                        <local:FZMaterial Color="#FFFFFFFF" HorizontalAlignment="Left" VerticalAlignment="Center" Width="10" Height="1" Margin="14,0,0,0" Effect="{StaticResource VCCC_Effect_PinkGlow}"/>',
             '<Grid HorizontalAlignment="Left" Width="30" Height="1"><Grid.OpacityMask><LinearGradientBrush StartPoint="0,0.5" EndPoint="1,0.5">'
             '<GradientStop Color="#00FFFFFF" Offset="0"/><GradientStop Color="#FFFFFFFF" Offset="1"/></LinearGradientBrush></Grid.OpacityMask>'
             '<local:FZMaterial Color="#CCFFFFFF"/></Grid>\n'
             '                                        <local:FZMaterial Color="#FFFFFFFF" HorizontalAlignment="Left" VerticalAlignment="Center" Width="10" Height="1" Margin="30,0,0,0"/>')
    # the comet runs the whole row (was the old 110)
    a = t.index('<Style x:Key="VCCC_Style_TagLineChase"')
    e = t.index('</Style>', a)
    blk = t[a:e]
    blk = once(blk, '<DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="-24"/>\n                                    <DiscreteDoubleKeyFrame KeyTime="0:0:00.05" Value="-24"/>\n'
                    '                                    <LinearDoubleKeyFrame KeyTime="0:0:01.10" Value="110"/>\n                                    <DiscreteDoubleKeyFrame KeyTime="0:0:03.00" Value="110"/>',
               f'<DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="-40"/>\n                                    <DiscreteDoubleKeyFrame KeyTime="0:0:00.05" Value="-40"/>\n'
               f'                                    <LinearDoubleKeyFrame KeyTime="0:0:01.10" Value="{ROW_W}"/>\n                                    <DiscreteDoubleKeyFrame KeyTime="0:0:03.00" Value="{ROW_W}"/>')
    t = t[:a] + blk + t[e:]
    # build line: right end of the title row, sitting on the title's baseline
    t = once(t, '<Grid HorizontalAlignment="Left" Margin="0,2,0,0" RenderTransformOrigin="0,1"> <!-- brand: terminal tag',
             '<Grid HorizontalAlignment="Right" Margin="0,-13.8,0,0" RenderTransformOrigin="0,1"> <!-- navi v7: right end of the title row; brand: terminal tag')
    return t


def minimap(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v6' not in t:
        raise SystemExit('needs navi v6 first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = title(options(link(rows(t.replace('\r\n', '\n')))))
    t = t.replace('<Grid x:Name="VCCC_Label"', f'<!-- {MARK} -->\n                    <Grid x:Name="VCCC_Label"', 1)
    return t.replace('\n', nl)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, ENTRY, minimap)
    mv.repack(z, z + '.new', {ENTRY: data})
    os.replace(z + '.new', z)
    print('navi v7 done:', z)


if __name__ == '__main__':
    main()
