"""Navi v8: the round after the 11-25 videos.

  title     the afterimage reads like the club site's: five purple copies stream off to the right and fade (was three
            faint white ones); the build line sits right after VIBELINK// and only shows once the trail has gone, then
            fades away again
  //        the slashes after GPS and COMMS are as tall as the S (they sat short in Horizon C)
  key       the COMMS key glyph twice the size
  5G        the signal bars and 5G are back, in the COMMS row before the key
  sat       ACTIVE and the boot percent step left so the satellite fits at the GPS row's right end again (the layout
            engine shows it)
  N         the ring (tools/set_minimap_layout.py RING_D) got bigger; the N's orbit grid matches it and the N rides
            12 units INSIDE the ring now, so it can't poke past the map edge

Run on the committed minimap zip (after make_palette_purple.py), then set_minimap_layout.py Standard and set_brand.py.
Refuses twice.  python -I tools/make_navi_v8.py [<UI.zip>]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402
import set_minimap_layout as lay  # noqa: E402

MARK = 'vibeLiNK navi v8'
PURPLE = '#FF9B30FF'
GHOSTS = {1: ('0.4', '10', '0.8', '14'), 2: ('0.25', '20', '0.55', '30'), 3: ('0.12', '30', '0.3', '50')}
EXTRA = {4: ('0.15', '72'), 5: ('0.06', '96')}
TITLE_W = 97          # stack units: VIBELINK// at its cap height and 1.5x width (measured in the 11-25 capture) + a gap
SLASH = 1.3           # how much taller the // gets
N_INSIDE = 12         # HUD units the N rides inside the ring


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:90]}')
    return t.replace(a, b)


def block(t, key):
    s = t.index(f'<Style x:Key="{key}"')
    e = t.index('</Style>', s) + len('</Style>')
    return s, e


def ghosts(t):
    for i, (op, dx, nop, ndx) in GHOSTS.items():
        s, e = block(t, f'VCCC_Style_TitleGhost{i}')
        b = t[s:e].replace(f'Value="{op}"', f'Value="{nop}"').replace(f'Value="{dx}"', f'Value="{ndx}"')
        t = t[:s] + b + t[e:]
    s, e = block(t, 'VCCC_Style_TitleGhost3')
    src = t[s:e]
    add = ''
    for i, (op, dx) in EXTRA.items():
        add += '\n            ' + src.replace('TitleGhost3', f'TitleGhost{i}').replace('Value="0.3"', f'Value="{op}"').replace('Value="50"', f'Value="{dx}"')
    t = t[:e] + add + t[e:]
    line = '<local:FZTextBlock Text="VIBELINK//" FontFamily="Horizon_C" CapHeight="8.448" TrackingAdjust="-0.02" Color="#FFFFFFFF" Style="{StaticResource VCCC_Style_TitleGhost3}"/>'
    i = t.index(line)
    ind = t[t.rindex('\n', 0, i) + 1:i]
    more = ''.join(line.replace('TitleGhost3', f'TitleGhost{k}') + f' <!-- {MARK} afterimage -->\n' + ind for k in (5, 4))
    t = t[:i] + more + t[i:]
    t, n = re.subn(r'(<local:FZTextBlock Text="VIBELINK//" FontFamily="Horizon_C" CapHeight="8.448" TrackingAdjust="-0.02" Color=")#FFFFFFFF(" Style="\{StaticResource VCCC_Style_TitleGhost\d\}"/>)',
                   lambda m: m.group(1) + PURPLE + m.group(2), t)
    if n != 5:
        raise SystemExit(f'expected 5 ghost lines, got {n}')
    return t


BRAND_STYLE = f'''            <!-- {MARK}: the build line shows once the afterimage has gone, then fades -->
            <Style x:Key="VCCC_Style_BrandShow" TargetType="{{x:Type local:FZTextBlock}}">
                <Setter Property="Opacity" Value="0"/>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard>
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:01.50" Value="0"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:01.80" Value="1"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:04.50" Value="1"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:05.20" Value="0"/>
                                </DoubleAnimationUsingKeyFrames>
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                </Style.Triggers>
            </Style>
'''


def brand(t):
    t = once(t, '<Grid HorizontalAlignment="Right" Margin="0,-14.8,0,0" RenderTransformOrigin="0,1">',
             f'<Grid HorizontalAlignment="Left" Margin="{TITLE_W},-14.8,0,0" RenderTransformOrigin="0,1"> <!-- {MARK}: right after VIBELINK// -->')
    t, n = re.subn(r'<local:FZTextBlock x:Name="VCCC_BrandText" ', '<local:FZTextBlock x:Name="VCCC_BrandText" Style="{StaticResource VCCC_Style_BrandShow}" ', t)
    if n != 1:
        raise SystemExit('brand text not found once')
    s, _ = block(t, 'VCCC_Style_TitleGhost1')
    return t[:s] + BRAND_STYLE.lstrip(' ') + '            ' + t[s:]


def slashes(t):
    def tb(head, word, attrs, extra=''):
        return f'<local:FZTextBlock {head}Text="{word}"{attrs}{extra}'

    def pair(head, word, attrs, tail=''):
        big = (f' RenderTransformOrigin="0.5,0.5"><local:FZTextBlock.RenderTransform><ScaleTransform ScaleY="{SLASH}" ScaleX="1"/>'
               '</local:FZTextBlock.RenderTransform></local:FZTextBlock>')
        return (f'<StackPanel Orientation="Horizontal" VerticalAlignment="Center"> <!-- {MARK}: // as tall as the S -->'
                + tb(head, word, attrs, tail + '/>') + tb(head, '//', attrs, big) + '</StackPanel>')
    t, n = re.subn(r'<local:FZTextBlock ((?:Margin="0" )?)Text="(GPS|COMMS)//"([^>]*?)/>', lambda m: pair(m.group(1), m.group(2), m.group(3)), t)
    # the visible COMMS row keeps a binding on a second line
    k = re.search(r'<local:FZTextBlock (Style="\{StaticResource A_Style_FZTextBlock_QuickChat\}" )Text="COMMS//"([^\n]*)\n(\s*)(local:BindingProxy\.A="[^"]*")/>', t)
    if not k:
        raise SystemExit('visible COMMS// not found')
    t = t[:k.start()] + pair(k.group(1), 'COMMS', k.group(2), '\n' + k.group(3) + k.group(4)) + t[k.end():]
    if n < 2:
        raise SystemExit(f'expected the GPS// and COMMS// texts, found {n}')
    return t, n + 1


def key_and_bars(t):
    t = once(t, '<Grid.LayoutTransform><ScaleTransform ScaleX="0.386" ScaleY="0.386"/></Grid.LayoutTransform>',
             f'<Grid.LayoutTransform><ScaleTransform ScaleX="0.772" ScaleY="0.772"/></Grid.LayoutTransform> <!-- {MARK}: key twice the size -->')
    k = t.index('<!-- navi v4.0: bars, then 5G')
    s = t.rindex('<StackPanel', 0, k)
    depth, e = 0, None
    for m in re.finditer(r'<(/?)StackPanel\b[^>]*?(/?)>', t[s:]):
        if m.group(1):
            depth -= 1
        elif not m.group(2):
            depth += 1
        if depth == 0:
            e = s + m.end()
            break
    bars = t[s:e]
    anchor = '<Grid VerticalAlignment="Center" HorizontalAlignment="Right" Margin="0,0,11.3,0"> <!-- navi v7: key at the end'
    i = t.index(anchor)
    ind = t[t.rindex('\n', 0, i) + 1:i]
    lk = 0.6216
    wrap = (f'<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,60,0" IsHitTestVisible="False"> <!-- {MARK}: bars + 5G before the key -->\n'
            f'{ind}    <Grid.LayoutTransform><ScaleTransform ScaleX="{round(1 / lk, 4)}" ScaleY="{round(1 / lk, 4)}"/></Grid.LayoutTransform>\n'
            f'{ind}    {bars}\n{ind}</Grid>\n{ind}')
    return t[:i] + wrap + t[i:]


def sat_room(t):
    t, n = re.subn(r'(<local:FZTextBlock (?:Style="\{StaticResource VCCC_Style_TermActive\}" )?Text="ACTIVE" [^>]*?HorizontalAlignment="Right")',
                   lambda m: m.group(1) + ' Margin="0,0,17,0"', t)
    if n != 3:
        raise SystemExit(f'expected 3 ACTIVE texts, got {n}')
    return once(t, '<Grid Style="{StaticResource VCCC_Style_TermBar}">', '<Grid Style="{StaticResource VCCC_Style_TermBar}" Margin="0,0,17,0">')


def north(t):
    size = round(lay.RING_D / lay.HOST_SCALE, 2)
    radius = round((lay.RING_D / 2 - N_INSIDE) / lay.HOST_SCALE, 2)
    t, n = re.subn(r'<Grid Width="160\.7" Height="160\.7" (HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="[^"]*" IsHitTestVisible="False" ZPanel\.ZIndex="7"> <!-- v4\.9l: N orbit)',
                   lambda m: f'<Grid Width="{size:g}" Height="{size:g}" ' + m.group(1), t)
    if n != 1:
        raise SystemExit('N orbit grid not found once')
    t, n = re.subn(r'(<local:AnglePositionConverter x:Key="VCCC_AnglePositionConverter_Ring[XY]" Cosine="(?:False|True)" ResultScale=")-88\.35(")',
                   lambda m: m.group(1) + f'{-radius:g}' + m.group(2), t)
    if n != 2:
        raise SystemExit('N orbit converters not found')
    return t


def minimap(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK palette: white + purple' not in t:
        raise SystemExit('needs make_palette_purple.py first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    t = ghosts(t)
    t = brand(t)
    t, n = slashes(t)
    t = key_and_bars(t)
    t = sat_room(t)
    t = north(t)
    i = t.index('<UserControl.Resources>') + len('<UserControl.Resources>')
    t = t[:i] + f'\n        <!-- {MARK} (tools/make_navi_v8.py) -->' + t[i:]
    print('slash texts split:', n)
    return t.replace('\n', nl)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, mv.HUD, minimap)
    mv.repack(z, z + '.new', {mv.HUD: data})
    os.replace(z + '.new', z)
    print('navi v8 done:', z)


if __name__ == '__main__':
    main()
