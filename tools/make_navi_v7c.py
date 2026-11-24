"""Navi v7c: the comet moves from under VIBELINK// to under FORZALINK//, the ForzaLink message you're on gets its own
comet, and a white comet laps the map frame at boot and now and then while you're parked.

  link    a thin white comet runs along FORZALINK//'s bottom edge every 4 s (same look as the old title comet)
  pick    the highlighted message gets a comet along its bottom edge, looping while it's the one picked
  frame   one lap round the outside of the map (top, right side, bottom, left side, ~2.2 s): once when the HUD comes
          up (boot), and while parked with every idle screen plus once more at a random point between them, so it
          never feels like it's on a timer
  ghost   VIBELINK// throws three fading copies of itself off to the right (an afterimage), at boot and with every
          frame lap, so the two fire together
The title keeps its fading line; its comet is switched off in every layout (set_minimap_layout.py HIDE 'streak').

Run on the committed minimap zip (v7 + the baseline nudge), then set_minimap_layout.py Standard and set_brand.py.
Refuses to run twice.  python -I tools/make_navi_v7c.py <UI.zip>
"""
import os
import random
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK navi v7c'
ENTRY = 'Controls/HUDAnnaControl.xaml'
ROW_W = 126           # box width, stack units
LINK_TOP = 70         # comet strip centre on FORZALINK//'s bottom edge (box 49..72)
SEG = 0.55            # seconds per side of the frame lap
LAP = [('T', 0.0), ('R', SEG), ('B', 2 * SEG), ('L', 3 * SEG)]
BOOT_AT = 1.0         # the boot screen starts 1 s after the HUD comes up
CYCLE = 2764.29       # the idle screens' own cycle (VCCC_Style_Recal), so laps stay in step with them
TRIGGER = '{Binding (local:BindingProxy.A), RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}}'
# where each side's comet starts and ends (map units; the side is clipped, so overshoot is fine for taller maps)
TRAVEL = {'T': ('X', -70, 470), 'R': ('Y', -70, 800), 'B': ('X', 70, -470), 'L': ('Y', 70, -800)}


def kt(s):
    m, sec = divmod(s, 60)
    h, m = divmod(int(m), 60)
    return f'{h}:{m:02d}:{sec:05.2f}'


def idle_times(t):
    """Lap starts while parked: with every idle screen, plus one at a random point between each pair."""
    blk = t[t.index('<Style x:Key="VCCC_Style_Recal"'):]
    blk = blk[:blk.index('</Style>')]
    starts, prev = [], 0.0
    for k, v in re.findall(r'KeyTime="([\d:.]+)" Value="([\d.]+)"', blk):
        h, m, s = k.split(':')
        sec, v = int(h) * 3600 + int(m) * 60 + float(s), float(v)
        if prev == 0 and v == 1:
            starts.append(sec)
        prev = v
    if len(starts) < 4:
        raise SystemExit('idle screen schedule not found')
    rnd = random.Random(1337)
    extra = [a + rnd.uniform(0.3, 0.7) * (b - a) for a, b in zip(starts, starts[1:])]
    return sorted(starts + extra)


def lap_frames(side, starts, end=None):
    axis, a, b = TRAVEL[side]
    off = dict(LAP)[side]
    op, tr = ['<DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/>'], [f'<DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="{a}"/>']
    for s in starts:
        t0 = s + off
        op += [f'<DiscreteDoubleKeyFrame KeyTime="{kt(t0)}" Value="1"/>', f'<DiscreteDoubleKeyFrame KeyTime="{kt(t0 + SEG)}" Value="0"/>']
        tr += [f'<DiscreteDoubleKeyFrame KeyTime="{kt(t0)}" Value="{a}"/>', f'<LinearDoubleKeyFrame KeyTime="{kt(t0 + SEG)}" Value="{b}"/>']
    if end:
        op.append(f'<DiscreteDoubleKeyFrame KeyTime="{kt(end)}" Value="0"/>')
        tr.append(f'<DiscreteDoubleKeyFrame KeyTime="{kt(end)}" Value="{a}"/>')
    ind = '\n' + ' ' * 36
    prop = f'(UIElement.RenderTransform).(TranslateTransform.{axis})'
    return (f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">{ind}    ' + f'{ind}    '.join(op) + f'{ind}</DoubleAnimationUsingKeyFrames>'
            f'{ind}<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="{prop}">{ind}    ' + f'{ind}    '.join(tr) + f'{ind}</DoubleAnimationUsingKeyFrames>')


GHOST = [(1, 0.4, 10), (2, 0.25, 20), (3, 0.12, 30)]   # copy, peak opacity (see-through, never solid), how far right it travels (stack units)
GHOST_T = 0.45


def ghost_frames(peak, dx, starts, end=None):
    op, tr = ['<DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/>'], ['<DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/>']
    for s in starts:
        op += [f'<DiscreteDoubleKeyFrame KeyTime="{kt(s)}" Value="{peak}"/>', f'<LinearDoubleKeyFrame KeyTime="{kt(s + GHOST_T)}" Value="0"/>']
        tr += [f'<DiscreteDoubleKeyFrame KeyTime="{kt(s)}" Value="0"/>', f'<LinearDoubleKeyFrame KeyTime="{kt(s + GHOST_T)}" Value="{dx}"/>']
    if end:
        op.append(f'<DiscreteDoubleKeyFrame KeyTime="{kt(end)}" Value="0"/>')
        tr.append(f'<DiscreteDoubleKeyFrame KeyTime="{kt(end)}" Value="0"/>')
    ind = '\n' + ' ' * 36
    return (f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">{ind}    ' + f'{ind}    '.join(op) + f'{ind}</DoubleAnimationUsingKeyFrames>'
            f'{ind}<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.X)">{ind}    ' + f'{ind}    '.join(tr) + f'{ind}</DoubleAnimationUsingKeyFrames>')


def ghost_style(i, peak, dx, idle):
    return f'''            <Style x:Key="VCCC_Style_TitleGhost{i}" TargetType="{{x:Type local:FZTextBlock}}">
                <Setter Property="IsHitTestVisible" Value="False"/>
                <Setter Property="Opacity" Value="0"/>
                <Setter Property="RenderTransform"><Setter.Value><TranslateTransform/></Setter.Value></Setter>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard>
                                    {ghost_frames(peak, dx, [BOOT_AT])}
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                    <DataTrigger Binding="{TRIGGER}" Value="True">
                        <DataTrigger.EnterActions>
                            <local:BeginUIStoryboard x:Name="VCCC_TitleGhost{i}_Run">
                                <local:UIStoryboard RepeatBehavior="Forever">
                                    {ghost_frames(peak, dx, idle, CYCLE)}
                                </local:UIStoryboard>
                            </local:BeginUIStoryboard>
                        </DataTrigger.EnterActions>
                        <DataTrigger.ExitActions>
                            <StopStoryboard BeginStoryboardName="VCCC_TitleGhost{i}_Run"/>
                        </DataTrigger.ExitActions>
                    </DataTrigger>
                </Style.Triggers>
            </Style>
'''


def frame_style(side, idle):
    return f'''            <Style x:Key="VCCC_Style_FrameLap{side}" TargetType="{{x:Type Grid}}">
                <Setter Property="IsHitTestVisible" Value="False"/>
                <Setter Property="Opacity" Value="0"/>
                <Setter Property="RenderTransform"><Setter.Value><TranslateTransform/></Setter.Value></Setter>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard>
                                    {lap_frames(side, [BOOT_AT])}
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                    <DataTrigger Binding="{TRIGGER}" Value="True">
                        <DataTrigger.EnterActions>
                            <local:BeginUIStoryboard x:Name="VCCC_FrameLap{side}_Run">
                                <local:UIStoryboard RepeatBehavior="Forever">
                                    {lap_frames(side, idle, CYCLE)}
                                </local:UIStoryboard>
                            </local:BeginUIStoryboard>
                        </DataTrigger.EnterActions>
                        <DataTrigger.ExitActions>
                            <StopStoryboard BeginStoryboardName="VCCC_FrameLap{side}_Run"/>
                        </DataTrigger.ExitActions>
                    </DataTrigger>
                </Style.Triggers>
            </Style>
'''


STYLES = f'''            <!-- {MARK}: comets (tools/make_navi_v7c.py) -->
            <Style x:Key="VCCC_Style_LinkChase" TargetType="{{x:Type Grid}}">
                <Setter Property="IsHitTestVisible" Value="False"/>
                <Setter Property="Opacity" Value="0"/>
                <Setter Property="RenderTransform"><Setter.Value><TranslateTransform/></Setter.Value></Setter>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard RepeatBehavior="Forever">
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.X)">
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="-40"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:00.05" Value="-40"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:00.85" Value="{ROW_W}"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:04.00" Value="{ROW_W}"/>
                                </DoubleAnimationUsingKeyFrames>
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:00.05" Value="1"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:00.85" Value="0"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:04.00" Value="0"/>
                                </DoubleAnimationUsingKeyFrames>
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                </Style.Triggers>
            </Style>
            <Style x:Key="VCCC_Style_PickChase" TargetType="{{x:Type Grid}}">
                <Setter Property="IsHitTestVisible" Value="False"/>
                <Setter Property="Opacity" Value="0"/>
                <Setter Property="RenderTransform"><Setter.Value><TranslateTransform/></Setter.Value></Setter>
                <Style.Triggers>
                    <DataTrigger Binding="{{Binding IsSelected}}" Value="True">
                        <DataTrigger.EnterActions>
                            <local:BeginUIStoryboard x:Name="VCCC_PickChase_Run">
                                <local:UIStoryboard RepeatBehavior="Forever">
                                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.X)">
                                        <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="-40"/>
                                        <LinearDoubleKeyFrame KeyTime="0:0:00.70" Value="{ROW_W}"/>
                                        <DiscreteDoubleKeyFrame KeyTime="0:0:01.20" Value="{ROW_W}"/>
                                    </DoubleAnimationUsingKeyFrames>
                                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
                                        <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="1"/>
                                        <DiscreteDoubleKeyFrame KeyTime="0:0:00.70" Value="0"/>
                                        <DiscreteDoubleKeyFrame KeyTime="0:0:01.20" Value="0"/>
                                    </DoubleAnimationUsingKeyFrames>
                                </local:UIStoryboard>
                            </local:BeginUIStoryboard>
                        </DataTrigger.EnterActions>
                        <DataTrigger.ExitActions>
                            <StopStoryboard BeginStoryboardName="VCCC_PickChase_Run"/>
                        </DataTrigger.ExitActions>
                    </DataTrigger>
                </Style.Triggers>
            </Style>
'''


def comet(w, h, axis, flip):
    """A white comet: bright head, tail fading the other way to the travel."""
    sp, ep = ('0,0.5', '1,0.5') if axis == 'X' else ('0.5,0', '0.5,1')
    a, b = ('#00FFFFFF', '#FFFFFFFF') if not flip else ('#FFFFFFFF', '#00FFFFFF')
    return (f'<Grid Width="{w}" Height="{h}"><Grid.OpacityMask><LinearGradientBrush StartPoint="{sp}" EndPoint="{ep}">'
            f'<GradientStop Color="{a}" Offset="0"/><GradientStop Color="{b}" Offset="1"/></LinearGradientBrush></Grid.OpacityMask>'
            f'<local:FZMaterial Color="#FFFFFFFF"/></Grid>')


FRAME = f'''
                    <!-- {MARK}: a white comet laps the frame at boot and now and then while parked -->
                    <Grid IsHitTestVisible="False" Margin="-1.5" ZPanel.ZIndex="6">
                        <Decorator ClipToBounds="True" VerticalAlignment="Top" Height="2"><Grid Style="{{StaticResource VCCC_Style_FrameLapT}}" HorizontalAlignment="Left">{comet(70, 2, 'X', False)}</Grid></Decorator>
                        <Decorator ClipToBounds="True" HorizontalAlignment="Right" Width="2"><Grid Style="{{StaticResource VCCC_Style_FrameLapR}}" VerticalAlignment="Top">{comet(2, 70, 'Y', False)}</Grid></Decorator>
                        <Decorator ClipToBounds="True" VerticalAlignment="Bottom" Height="2"><Grid Style="{{StaticResource VCCC_Style_FrameLapB}}" HorizontalAlignment="Right">{comet(70, 2, 'X', True)}</Grid></Decorator>
                        <Decorator ClipToBounds="True" HorizontalAlignment="Left" Width="2"><Grid Style="{{StaticResource VCCC_Style_FrameLapL}}" VerticalAlignment="Bottom">{comet(2, 70, 'Y', True)}</Grid></Decorator>
                    </Grid>
'''


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:90]}')
    return t.replace(a, b)


def minimap(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v7 ' not in t and 'vibeLiNK navi v7 -->' not in t:
        raise SystemExit('needs navi v7 first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    idle = idle_times(t)
    styles = STYLES + ''.join(frame_style(s, idle) for s, _ in LAP) + ''.join(ghost_style(i, pk, dx, idle) for i, pk, dx in GHOST)
    t = once(t, '            <Style x:Key="VCCC_Style_TagLineChase" TargetType="{x:Type Grid}">',
             styles + '            <Style x:Key="VCCC_Style_TagLineChase" TargetType="{x:Type Grid}">')
    # frame lap, right over the thin frame line
    t = once(t, '<local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#CCFFFFFF" Margin="-1"/> <!-- VCCC 27: thin 2-unit black line (18: 3) -->\n',
             '<local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#CCFFFFFF" Margin="-1"/> <!-- VCCC 27: thin 2-unit black line (18: 3) -->\n' + FRAME)
    # comet under FORZALINK// (in the stack, right before the LINK button)
    t = once(t, '                    <!-- navi v3.8: LINK button, chip-sized, next to COMMS -->\n',
             f'                    <Decorator x:Name="VCCC_LinkComet" ClipToBounds="True" HorizontalAlignment="Left" VerticalAlignment="Top" Width="{ROW_W}" Height="4" Margin="7,{LINK_TOP},0,0" ZPanel.ZIndex="12" IsHitTestVisible="False"> <!-- {MARK}: comet along FORZALINK//\'s bottom edge -->\n'
             f'                        <Grid Style="{{StaticResource VCCC_Style_LinkChase}}" HorizontalAlignment="Left" VerticalAlignment="Center">{comet(40, 1, "X", False)}</Grid>\n'
             '                    </Decorator>\n'
             '                    <!-- navi v3.8: LINK button, chip-sized, next to COMMS -->\n')
    # afterimage copies right behind the white title (inside the 1.5x stretch, so they shoot right with it)
    main = '<local:FZTextBlock Text="VIBELINK//" FontFamily="Horizon_C" CapHeight="7.68" TrackingAdjust="-0.02" Color="#FFFFFFFF" Effect="{StaticResource VCCC_Effect_TextEdge}"/>'
    i = t.index(main)
    ind = t[t.rindex('\n', 0, i) + 1:i]
    ghosts = ''.join(f'<local:FZTextBlock Text="VIBELINK//" FontFamily="Horizon_C" CapHeight="7.68" TrackingAdjust="-0.02" Color="#FFFFFFFF" Style="{{StaticResource VCCC_Style_TitleGhost{g}}}"/> <!-- ' + MARK + ' afterimage -->\n' + ind for g, _, _ in reversed(GHOST))
    t = t[:i] + ghosts + t[i:]
    # comet on the picked message
    a = t.index('<DataTemplate x:Key="A_DataTemplate_SpeechItem">')
    e = t.index('</DataTemplate>', a)
    blk = once(t[a:e], '                        <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_CommandItem_Outline}"/>\n',
               '                        <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_CommandItem_Outline}"/>\n'
               '                        <Decorator ClipToBounds="True" VerticalAlignment="Bottom" Height="3" Margin="0,0,0,-1.5" IsHitTestVisible="False"> <!-- ' + MARK + ': the picked one gets the comet -->\n'
               f'                            <Grid Style="{{StaticResource VCCC_Style_PickChase}}" HorizontalAlignment="Left" VerticalAlignment="Center">{comet(40, 1, "X", False)}</Grid>\n'
               '                        </Decorator>\n')
    t = t[:a] + blk + t[e:]
    return t.replace('\n', nl)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, ENTRY, minimap)
    mv.repack(z, z + '.new', {ENTRY: data})
    os.replace(z + '.new', z)
    print('navi v7c done:', z)


if __name__ == '__main__':
    main()
