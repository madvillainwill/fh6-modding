"""Navi v14.

  GPS      the dots-and-percent terminal boot goes (ACTIVE just stays up); the icon at the row's end is the five-frame
           satellite again (from before navi v9, white -> purple), flashing 1-2-3-4-5, holding on the purple one, then
           fading out and starting over (3 s loop)
  COMMS    the button's signal bars and 5G are purple
  drone    the compass strip and the radar's N hide when the minimap tracks the drone (A_CopterHud sets ElementToTrack
           to copter_local_player); the radar ring itself isn't in that HUD, so the N was floating on its own

Run on the committed minimap zip (after make_navi_v13.py), then set_minimap_layout.py Standard and set_brand.py.
Refuses twice. Reads the old satellite from git (adf0da3~1, the last build before the dish).
python -I tools/make_navi_v14.py [<UI.zip>]
"""
import io
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v14'
PURPLE = '#FF9B30FF'
SAT_OPEN = ('<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Width="15" Height="15" Margin="0,0,-1,5" IsHitTestVisible="False"> '
            '<!-- sat frames')
STEP, HOLD_TO, OUT_BY, LOOP = 0.3, 2.2, 2.6, 3.0
COPTER = ('<Style.Triggers><DataTrigger Binding="{Binding ElementToTrack, RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}}" '
          'Value="copter_local_player"><Setter Property="Visibility" Value="Collapsed"/></DataTrigger></Style.Triggers>')


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:110]}')
    return t.replace(a, b)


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


def old_satellite():
    raw = subprocess.run(['git', 'show', 'adf0da3~1:mods/VCCC-Minimap/mediapc/UI.zip'], cwd=ROOT, capture_output=True, check=True).stdout
    t = zipfile.ZipFile(io.BytesIO(raw)).read(mv.HUD).decode('utf-8-sig').replace('\r\n', '\n')
    s = t.index(SAT_OPEN)
    blk = t[s:grid_end(t, s)]
    for i in range(5):
        if blk.count(f'Style="{{StaticResource VCCC_Style_SatFrame{i}}}"') != 1:
            raise SystemExit(f'old satellite frame {i} not found once')
        blk = blk.replace(f'Style="{{StaticResource VCCC_Style_SatFrame{i}}}"', f'Style="{{StaticResource VCCC_Style_SatLoop{i}}}"')
    blk = blk.replace('Style="{StaticResource VCCC_Style_SatSpin}"', '')   # no turning: it just flashes
    return blk


def k(sec):
    return f'0:0:{sec:05.2f}'


def loop_style(i):
    a = i * STEP
    keys = [(0, 0), (a, 0), (a + 0.08, 1)]
    if i < 4:
        keys += [(a + STEP, 1), (a + STEP + 0.08, 0)]
    else:
        keys += [(HOLD_TO, 1), (OUT_BY, 0)]
    keys.append((LOOP, 0))
    frames = ''.join(f'<{"DiscreteDoubleKeyFrame" if n == 0 else "LinearDoubleKeyFrame"} KeyTime="{k(s)}" Value="{v}"/>' for n, (s, v) in enumerate(keys))
    return (f'            <Style x:Key="VCCC_Style_SatLoop{i}" TargetType="{{x:Type Grid}}"> <!-- {MARK}: satellite frame {i + 1} of 5 -->\n'
            '                <Setter Property="Opacity" Value="0"/>\n'
            f'                <Style.Triggers><EventTrigger RoutedEvent="FrameworkElement.Loaded"><local:BeginUIStoryboard><local:UIStoryboard RepeatBehavior="Forever" Duration="{k(LOOP)}">'
            f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">{frames}</DoubleAnimationUsingKeyFrames>'
            '</local:UIStoryboard></local:BeginUIStoryboard></EventTrigger></Style.Triggers>\n'
            '            </Style>\n')


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v13' not in t:
        raise SystemExit('needs make_navi_v13.py first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')

    # styles: the satellite loop + hide-in-drone
    anchor = '            <Style x:Key="VCCC_Style_DishSwing"'
    styles = ''.join(loop_style(i) for i in range(5))
    styles += (f'            <Style x:Key="VCCC_Style_HideInCopter" TargetType="{{x:Type Grid}}"> <!-- {MARK}: gone while the minimap follows the drone -->\n'
               f'                {COPTER}\n            </Style>\n')
    t = once(t, anchor, styles + anchor)

    # GPS: the satellite back in place of the dish (first sat-frames grid = the online GPS row)
    s = t.index(SAT_OPEN)
    e = grid_end(t, s)
    if 'VCCC_Style_DishSwing' not in t[s:e]:
        raise SystemExit('the dish is not where the satellite goes')
    t = t[:s] + old_satellite() + t[e:]
    # GPS: no terminal boot; ACTIVE always up
    nb = t.count('<Grid Style="{StaticResource VCCC_Style_TermBar}" Margin="0,0,17,0">')
    t = t.replace('<Grid Style="{StaticResource VCCC_Style_TermBar}" Margin="0,0,17,0">',
                  '<Grid Style="{StaticResource VCCC_Style_TermBar}" Margin="0,0,17,0" Visibility="Collapsed">')
    na = t.count('<local:FZTextBlock Style="{StaticResource VCCC_Style_TermActive}" Text="ACTIVE"')
    t = t.replace('<local:FZTextBlock Style="{StaticResource VCCC_Style_TermActive}" Text="ACTIVE"', '<local:FZTextBlock Text="ACTIVE"')
    if nb < 1 or na < 1:
        raise SystemExit(f'terminal boot pieces: bar {nb}, active {na}')

    # COMMS button: bars and 5G purple
    s = t.index('x:Name="ChatButton"')
    e = t.index('<Grid x:Name="VCCC_Label"', s)
    seg = t[s:e]
    b0 = seg.index('<!-- vibeLiNK navi v8: bars')
    b1 = seg.index('</Grid>', seg.index('Text="5G"', b0))
    bars = seg[b0:b1]
    nbars = bars.count('Color="#FFFFFFFF"')
    if nbars != 5:
        raise SystemExit(f'expected 4 bars + 5G, got {nbars}')
    seg = seg[:b0] + bars.replace('Color="#FFFFFFFF"', f'Color="{PURPLE}"') + seg[b1:]
    t = t[:s] + seg + t[e:]

    # drone: compass and the radar N
    t = once(t, '<Grid x:Name="VCCC_Compass" Grid.Column="0"', '<Grid x:Name="VCCC_Compass" Style="{StaticResource VCCC_Style_HideInCopter}" Grid.Column="0"') \
        if '<Grid x:Name="VCCC_Compass" Grid.Column="0"' in t else \
        once(t, '<Grid x:Name="VCCC_Compass" Visibility="Collapsed" Grid.Column="0"',
             '<Grid x:Name="VCCC_Compass" Visibility="Collapsed" Style="{StaticResource VCCC_Style_HideInCopter}" Grid.Column="0"')
    t = once(t, '<Grid Width="22" Height="22" HorizontalAlignment="Center" VerticalAlignment="Center">',
             '<Grid Width="22" Height="22" HorizontalAlignment="Center" VerticalAlignment="Center" Style="{StaticResource VCCC_Style_HideInCopter}">')

    # build line: small and tight (set_brand.py writes "V6.0 / 630")
    t, nbr = re.subn(r'(x:Name="VCCC_BrandText" Style="[^"]*" Text="[^"]*" )FontFamily="Horizon_A" CapHeight="6\.5" TrackingAdjust="0\.3"',
                     r'\1FontFamily="Horizon_A" CapHeight="5.5" TrackingAdjust="0.04"', t)
    if nbr != 1:
        raise SystemExit('build text not found once')
    i = t.index('<UserControl.Resources>') + len('<UserControl.Resources>')
    t = t[:i] + f'\n        <!-- {MARK} (tools/make_navi_v14.py) -->' + t[i:]
    print(f'terminal boot off: bars {nb}, active {na}')
    return t.replace('\n', nl)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, mv.HUD, hud)
    mv.repack(z, z + '.new', {mv.HUD: data})
    os.replace(z + '.new', z)
    print('navi v14 done:', z)


if __name__ == '__main__':
    main()
