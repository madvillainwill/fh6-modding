"""Navi v16.

  ACTIVE   gone from both rows (GPS and the COMMS button); the rows go back to the 436 tracking (0.24) v15 tightened
  COMMS    four steady bars and a fifth that flickers on and off at random, then 5G (the old dips on bars 3 and 4 go)
  GPS      the five-frame satellite pans along the row from left to right while it flashes, spins once at the end, holds,
           and starts over (4.5 s loop; the frame styles from navi v14 are rebuilt on the same clock)
  key      5G as tall as the bars; the game's key icon can't be tinted, so it goes see-through (it still takes the key)
           and a small purple V keycap sits after the 5G

Run on the committed minimap zip (after make_navi_v15.py), then set_minimap_layout.py Standard and set_brand.py.
Refuses twice.  python -I tools/make_navi_v16.py [<UI.zip>]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v16'
PURPLE = '#FF9B30FF'
SAT_OPEN = ('<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Width="15" Height="15" Margin="0,0,-1,5" IsHitTestVisible="False"> '
            '<!-- sat frames')
PAN_FROM = -133          # local units inside the satellite's 0.75 scale: ~100 stack units, from just past "GPS:" to the row's end
LOOP, PAN_END, SPIN_END = 4.5, 3.0, 4.0
# the fifth bar: on most of the time, drops out at uneven moments (an 11.3 s pattern so it never feels like a loop)
BAR5 = [(0.0, 1), (1.7, 0), (2.1, 1), (4.6, 0), (5.5, 1), (6.2, 0), (6.4, 1), (8.9, 0), (10.0, 1), (11.3, 1)]


def grid_end(t, s):
    depth = 0
    for m in re.finditer(r'<Grid(?=[\s>/])[^>]*?(/?)>|</Grid>', t[s:]):
        if m.group(0).startswith('</'):
            depth -= 1
        elif m.group(1) != '/':
            depth += 1
        if depth == 0:
            return s + m.end()
    raise SystemExit('unbalanced grid')


def k(sec):
    return f'0:0:{sec:05.2f}'


def styles():
    bar = ''.join(f'<DiscreteDoubleKeyFrame KeyTime="{k(s)}" Value="{v}"/>' for s, v in BAR5)
    return (f'            <Style x:Key="VCCC_Style_Bar5" TargetType="{{x:Type local:FZMaterial}}"> <!-- {MARK}: the fifth bar comes and goes -->\n'
            f'                <Style.Triggers><EventTrigger RoutedEvent="FrameworkElement.Loaded"><local:BeginUIStoryboard><local:UIStoryboard RepeatBehavior="Forever" Duration="{k(BAR5[-1][0])}">'
            f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">{bar}</DoubleAnimationUsingKeyFrames>'
            '</local:UIStoryboard></local:BeginUIStoryboard></EventTrigger></Style.Triggers>\n            </Style>\n'
            f'            <Style x:Key="VCCC_Style_SatPan" TargetType="{{x:Type Grid}}"> <!-- {MARK}: the satellite crosses the GPS row -->\n'
            f'                <Style.Triggers><EventTrigger RoutedEvent="FrameworkElement.Loaded"><local:BeginUIStoryboard><local:UIStoryboard RepeatBehavior="Forever" Duration="{k(LOOP)}">'
            f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.X)">'
            f'<DiscreteDoubleKeyFrame KeyTime="{k(0)}" Value="{PAN_FROM}"/><LinearDoubleKeyFrame KeyTime="{k(PAN_END)}" Value="0"/>'
            f'<DiscreteDoubleKeyFrame KeyTime="{k(LOOP)}" Value="0"/></DoubleAnimationUsingKeyFrames>'
            f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TransformGroup.Children)[1].(RotateTransform.Angle)">'
            f'<DiscreteDoubleKeyFrame KeyTime="{k(0)}" Value="0"/><DiscreteDoubleKeyFrame KeyTime="{k(PAN_END)}" Value="0"/>'
            f'<EasingDoubleKeyFrame KeyTime="{k(SPIN_END)}" Value="360" EasingFunction="{{local:CubicEase EasingMode=EaseInOut}}"/>'
            f'<DiscreteDoubleKeyFrame KeyTime="{k(LOOP)}" Value="360"/></DoubleAnimationUsingKeyFrames>'
            '</local:UIStoryboard></local:BeginUIStoryboard></EventTrigger></Style.Triggers>\n            </Style>\n')


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v15' not in t:
        raise SystemExit('needs make_navi_v15.py first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    t = t.replace('            <Style x:Key="VCCC_Style_DishSwing"', styles() + '            <Style x:Key="VCCC_Style_DishSwing"', 1)

    s = t.index('<Grid x:Name="VCCC_Status"')
    e = t.index('<Grid x:Name="VCCC_Label"', s)
    seg = t[s:e]
    seg, na = re.subn(r'[ \t]*<local:FZTextBlock Text="ACTIVE"[^\n]*\n', '', seg)
    nt = seg.count('TrackingAdjust="0.12"')
    seg = seg.replace('TrackingAdjust="0.12"', 'TrackingAdjust="0.24"')

    # COMMS button bars: 4 steady + a random fifth
    b0 = seg.index('<!-- vibeLiNK navi v8: bars')
    b1 = seg.index('</Grid>', seg.index('Height="11" Margin="18,0,0,0"', b0)) + len('</Grid>')
    bars = seg[b0:b1]
    bars = bars.replace('<Grid Width="21" Height="11" VerticalAlignment="Center">', '<Grid Width="27" Height="13" VerticalAlignment="Center">')
    bars = bars.replace('Style="{StaticResource VCCC_Style_BarComms3}" ', '').replace('Style="{StaticResource VCCC_Style_BarComms4}" ', '')
    last = f'<local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="11" Margin="18,0,0,0" Color="{PURPLE}"/>'
    if bars.count(last) != 1:
        raise SystemExit('fourth bar not found once')
    bars = bars.replace(last, last + f'\n                                        <local:FZMaterial Style="{{StaticResource VCCC_Style_Bar5}}" HorizontalAlignment="Left" '
                        f'VerticalAlignment="Bottom" Width="3" Height="13" Margin="24,0,0,0" Color="{PURPLE}"/> <!-- {MARK}: bar five -->')
    seg = seg[:b0] + bars + seg[b1:]
    t = t[:s] + seg + t[e:]

    # GPS satellite: pan wrapper inside the (toggle-matched) satellite grid
    s = t.index(SAT_OPEN)
    e = grid_end(t, s)
    blk = t[s:e]
    lt = '<Grid.LayoutTransform><ScaleTransform ScaleX="0.75" ScaleY="0.75"/></Grid.LayoutTransform>'
    if blk.count(lt) != 1 or 'VCCC_Style_SatLoop0' not in blk:
        raise SystemExit('satellite block not as expected')
    i = blk.index(lt) + len(lt)
    blk = (blk[:i] + f'\n<Grid Style="{{StaticResource VCCC_Style_SatPan}}" RenderTransformOrigin="0.5,0.5"><Grid.RenderTransform><TransformGroup><TranslateTransform/>'
           f'<RotateTransform/></TransformGroup></Grid.RenderTransform> <!-- {MARK} -->'
           + blk[i:blk.rindex('</Grid>')] + '</Grid>\n' + blk[blk.rindex('</Grid>'):])
    t = t[:s] + blk + t[e:]

    # frame styles on the new clock
    import make_navi_v14 as v14
    v14.HOLD_TO, v14.OUT_BY, v14.LOOP = SPIN_END, SPIN_END + 0.4, LOOP
    for n in range(5):
        a0 = t.index(f'            <Style x:Key="VCCC_Style_SatLoop{n}"')
        a1 = t.index('</Style>\n', a0) + len('</Style>\n')
        t = t[:a0] + v14.loop_style(n).replace('navi v14', 'navi v14/v16') + t[a1:]

    # 5G as tall as the bars, the game's key see-through, our purple V keycap after the 5G
    s = t.index('x:Name="ChatButton"')
    e = t.index('<Grid x:Name="VCCC_Label"', s)
    seg = t[s:e]
    five = '<local:FZTextBlock Text="5G" FontFamily="Horizon_C" CapHeight="7.68" TrackingAdjust="-0.02" Color="#FF9B30FF" VerticalAlignment="Center" Margin="4,0,0,0"'
    if seg.count(five) != 1:
        raise SystemExit('5G not found once')
    j = seg.index('/>', seg.index(five)) + 2
    cap = (f'\n                                    <Grid Width="15" Height="15" VerticalAlignment="Center" Margin="5,0,0,0"> <!-- {MARK}: our V keycap -->'
           f'<local:FZMaterial Preset="{{StaticResource VCCC_Preset_StrokeSquare2}}" Color="{PURPLE}"/>'
           f'<local:FZTextBlock Text="V" FontFamily="Horizon_C" CapHeight="8" TrackingAdjust="0" Color="{PURPLE}" HorizontalAlignment="Center" VerticalAlignment="Center"/></Grid>')
    seg = seg[:j] + cap + seg[j:]
    seg = seg.replace(five, five.replace('CapHeight="7.68"', 'CapHeight="11"'))
    bars_open = '<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,44,0" IsHitTestVisible="False"> <!-- vibeLiNK navi v8: bars'
    if seg.count(bars_open) != 1:
        raise SystemExit('bars spot not found once')
    seg = seg.replace(bars_open, bars_open.replace('0,0,44,0', '0,0,11.3,0'))
    key = '<local:ControllerButtonControl x:Name="ControllerButtonControl_QuickChat"'
    if seg.count(key) != 1:
        raise SystemExit('key control not found once')
    seg = seg.replace(key, key + ' Opacity="0"')
    t = t[:s] + seg + t[e:]

    i = t.index('<UserControl.Resources>') + len('<UserControl.Resources>')
    t = t[:i] + f'\n        <!-- {MARK} (tools/make_navi_v16.py) -->' + t[i:]
    print(f'ACTIVE removed: {na}, rows back to 0.24: {nt}')
    if na < 2:
        raise SystemExit('expected the ACTIVE texts in both rows')
    return t.replace('\n', nl)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, mv.HUD, hud)
    mv.repack(z, z + '.new', {mv.HUD: data})
    os.replace(z + '.new', z)
    print('navi v16 done:', z)


if __name__ == '__main__':
    main()
