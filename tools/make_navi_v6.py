"""Navi screen v6: the stack the way it is in the radar-top mock (work/fonts/specimens/ui_radar_top.png).

  title     VIBELINK// with the build line under it (lowercase, "v5.0, build 560"), no underline
  boxes     narrower (196 on screen, was 319), no dots, everything left-aligned: GPS// with ACTIVE on the right in
            violet, COMMS// with the bars + 5G on the right, FORZALINK with the game's key picture in front
  options   open where FORZALINK sits, same width as the boxes
  chat      ForzaLink messages leave the stack for the map's bottom-left corner (one grid line in), newest at the
            bottom, stacking up; same size, font and glass as the boxes
  radar     the ring goes to the map's top-right: that half lives in set_minimap_layout.py / set_theme_layout.py

Everything moves down 11 stack units to fit the build line. Run on the committed minimap zip, then
set_minimap_layout.py Standard and set_brand.py. Refuses to run twice.

python -I tools/make_navi_v6.py <UI.zip>
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v6'
ENTRY = 'Controls/HUDAnnaControl.xaml'
DOWN = 11                    # stack units everything drops for the build line
BOX_W = 112                  # chip content width (glass adds 7 each side = 126 stack = 196.9 on screen)
LINK_COL = 202.7             # LINK column before the button's 0.6216 = the same 126
VIOLET = '#FFC9A6FF'
ACTIVE = ('<local:FZTextBlock Text="ACTIVE" FontFamily="Horizon_C" CapHeight="6.4" TrackingAdjust="-0.02" Color="' + VIOLET +
          '" HorizontalAlignment="Right" VerticalAlignment="Center" Effect="{StaticResource VCCC_Effect_TextEdge}"/>')


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:80]}')
    return t.replace(a, b)


def chips(t):
    a = t.index('<Grid x:Name="VCCC_Status"')
    e = t.index('<Decorator x:Name="BottomButtons"', a)
    blk = t[a:e]
    for old, new in [('Margin="14,37,0,0" Width="190" Height="13"', f'Margin="14,{37 + DOWN},0,0" Width="{BOX_W}" Height="13"'),
                     ('Margin="14,62,0,0" Width="190" Height="13"', f'Margin="14,{62 + DOWN},0,0" Width="{BOX_W}" Height="13"')]:
        blk = once(blk, old, new)
    blk = blk.replace('<StackPanel Orientation="Horizontal" HorizontalAlignment="Center" VerticalAlignment="Center">',
                      '<StackPanel Orientation="Horizontal" HorizontalAlignment="Left" VerticalAlignment="Center">')
    blk, n = re.subn(r'(<local:FZMaterial [^>]*Width="6" Height="6")', r'\1 Visibility="Collapsed"', blk)   # no dots
    if n != 13:
        raise SystemExit(f'expected 13 dots, found {n}')
    blk = blk.replace(' Margin="7,0,0,0"', ' Margin="0"')
    # GPS// on the left, ACTIVE on the right (a sibling of the row, so it can sit at the far edge)
    parts = blk.split('Text="GPS // ACTIVE"')
    if len(parts) != 4:
        raise SystemExit('expected 3 GPS // ACTIVE lines')
    out = parts[0]
    for p in parts[1:]:
        k = p.index('</StackPanel>') + len('</StackPanel>')
        ind = re.search(r'\n([ \t]*)</StackPanel>', p).group(1)
        out += 'Text="GPS//"' + p[:k] + '\n' + ind + ACTIVE + p[k:]
    blk = out
    first = blk.index('Text="CONNECTING..."')
    blk = blk[:first] + 'Text="GPS// SEARCHING"' + blk[first + len('Text="CONNECTING..."'):]
    for old, new in [('Text="SIGNAL OFFLINE"', 'Text="GPS// OFFLINE"'), ('Text="GPS SIGNAL FOUND"', 'Text="GPS// FOUND"'),
                     ('Text="OFFLINE"', 'Text="GPS// OFFLINE"'), ('Text="COMMS OFFLINE"', 'Text="COMMS// OFF"'),
                     ('Text="CONNECTING..."', 'Text="COMMS// SYNC"')]:
        blk = once(blk, old, new)
    blk = blk.replace('Text="COMMS // ACTIVE"', 'Text="COMMS//"')
    return t[:a] + blk + t[e:]


def link(t):
    t = once(t, '<ColumnDefinition Width="328"/> <!-- LINK box = chip width',
             f'<ColumnDefinition Width="{LINK_COL}"/> <!-- LINK box = chip width')
    t = re.sub(r'(<Decorator x:Name="BottomButtons" [^>]*Margin="7,)82(,0,0")', rf'\g<1>{82 + DOWN}\2', t)
    i = t.index('Text="FORZALINK // ACTIVE"')
    j = t.rfind('<StackPanel', 0, i)
    k = t.index('>', j)
    tag = t[j:k]
    if 'HorizontalAlignment="Center"' not in tag or 'Margin="0"' not in tag:
        raise SystemExit('LINK row content not as expected')
    t = t[:j] + tag.replace('HorizontalAlignment="Center"', 'HorizontalAlignment="Left"').replace('Margin="0"', 'Margin="11.3,0,0,0"') + t[k:]
    return once(t, 'Text="FORZALINK // ACTIVE"', 'Text="FORZALINK"')


def options(t):
    t = once(t, '<Grid x:Name="VCCC_Options" Width="204" Height="151" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,82,0,0"',
             f'<Grid x:Name="VCCC_Options" Width="126" Height="151" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,{82 + DOWN},0,0"')
    t = once(t, '<StackPanel Style="{StaticResource A_Style_StackPanel_CommandOptions}" VerticalAlignment="Top" Width="204" Margin="0">',
             '<StackPanel Style="{StaticResource A_Style_StackPanel_CommandOptions}" VerticalAlignment="Top" Width="126" Margin="0">')
    return once(t, '<Setter Property="Margin" Value="14,112,0,0"/> <!-- navi v4.0: under LINK -->',
                f'<Setter Property="Margin" Value="14,{112 + DOWN},0,0"/> <!-- navi v4.0: under LINK -->')


def title(t):
    t = t.replace('Text="VIBELINK //"', 'Text="VIBELINK//"')
    t = once(t, '<StackPanel Orientation="Horizontal" VerticalAlignment="Top" RenderTransformOrigin="0,0.5"> <!-- navi v4.9: upright -->',
             '<StackPanel Orientation="Vertical" VerticalAlignment="Top" RenderTransformOrigin="0,0.5"> <!-- navi v6: build line under the name -->')
    t = once(t, '<Grid VerticalAlignment="Bottom" Margin="7,0,0,1" RenderTransformOrigin="0,1"> <!-- brand: terminal tag',
             '<Grid HorizontalAlignment="Left" Margin="0,2,0,0" RenderTransformOrigin="0,1"> <!-- brand: terminal tag')
    t = re.sub(r'(x:Name="VCCC_BrandText" Text=")[^"]*(" FontFamily="Horizon_C" CapHeight=")4\.622(")', r'\g<1>v5.0, build 0\g<2>5.76\3', t)
    return once(t, '<local:FZMaterial VerticalAlignment="Bottom" Height="1" Color="#8CFFFFFF" Margin="0,0,0,-1.5"/> <!-- navi v4.9',
                '<local:FZMaterial VerticalAlignment="Bottom" Height="1" Color="#8CFFFFFF" Margin="0,0,0,-1.5" Visibility="Collapsed"/> <!-- navi v4.9')


def chat(t):
    # the block: 4 rows of 25 (the box pitch), bottom row one grid line above the map's bottom edge (layout tool bakes the top)
    t = once(t, '<Grid x:Name="VCCC_History" Width="300" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,82,0,0"',
             '<Grid x:Name="VCCC_History" Width="300" Height="100" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,421.52,0,0"')
    a = t.index('<Grid x:Name="VCCC_History"')
    t = t[:a] + once(t[a:a + 2000], '<Grid.RenderTransform><ScaleTransform ScaleX="0.85" ScaleY="0.85"/></Grid.RenderTransform>',
                     '<Grid.RenderTransform><ScaleTransform ScaleX="1" ScaleY="1"/></Grid.RenderTransform>') + t[a + 2000:]
    t = t[:a] + once(t[a:a + 3000], 'Style="{StaticResource A_Style_StackPanel_HistoryItems}" VerticalAlignment="Top">',
                     'Style="{StaticResource A_Style_StackPanel_HistoryItems}" VerticalAlignment="Bottom">') + t[a + 3000:]
    t = t[:a] + once(t[a:a + 4000], 'MaxHeight="112" ClipToBounds="True">', 'MaxHeight="100" ClipToBounds="True">') + t[a + 4000:]
    t = once(t, '<System:Double x:Key="A_Double_HistoryItem_CapHeight">10.88</System:Double>',
             '<System:Double x:Key="A_Double_HistoryItem_CapHeight">6.4</System:Double>')
    t = once(t, '<System:Double x:Key="PART_A_Double_HistoryItem_Height">28</System:Double>',
             '<System:Double x:Key="PART_A_Double_HistoryItem_Height">25</System:Double>')
    # each card = a box: same glass and edge, 23 tall in its 25 row, text 7 in
    t = once(t, '''                                Color="#EB050508"
                                HorizontalAlignment="Left"
                                Margin="-10,-2,0,-2"
                                Width="{Binding ActualWidth, ElementName=HistoryItemTextContainer, Converter={LinearTransformConverter Add=20}}"/>
                    <FZMaterial Color="#FF8A2BE2" HorizontalAlignment="Left" Width="3" Margin="-10,-2,0,-2"/>''',
             '''                                Color="#E6050508"
                                HorizontalAlignment="Left"
                                Margin="0,1,0,1"
                                Width="{Binding ActualWidth, ElementName=HistoryItemTextContainer, Converter={LinearTransformConverter Add=14}}"/>
                    <FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#59FFFFFF" HorizontalAlignment="Left" Margin="0,1,0,1"
                                Width="{Binding ActualWidth, ElementName=HistoryItemTextContainer, Converter={LinearTransformConverter Add=14}}"/>''')
    # text 7 in from the card's edge, inside the block (the list clips, so no glass hanging out to the left)
    t = once(t, '<StackPanel x:Name="HistoryItemTextContainer" Orientation="Horizontal" VerticalAlignment="Center" HorizontalAlignment="Left">',
             '<StackPanel x:Name="HistoryItemTextContainer" Orientation="Horizontal" VerticalAlignment="Center" HorizontalAlignment="Left" Margin="7,0,0,0">')
    return t


def minimap(t):
    if MARK in t:
        raise SystemExit('already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = chat(title(options(link(chips(t.replace('\r\n', '\n'))))))
    t = t.replace('<Grid x:Name="VCCC_Label"', f'<!-- {MARK} -->\n                    <Grid x:Name="VCCC_Label"', 1)
    return t.replace('\n', nl)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, ENTRY, minimap)
    mv.repack(z, z + '.new', {ENTRY: data})
    os.replace(z + '.new', z)
    print('navi v6 done:', z)


if __name__ == '__main__':
    main()
