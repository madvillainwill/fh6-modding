"""Minimap build 14 from build 13, all four variants: the FX pass.

GPS tag: Horizon_A (the game's bold heading face) leaning like the HUD's italics,
"GPS" in neon pink with a breathing glow, and a pink accent stripe.

Sparks: the 10 faint ones become 18 brighter, bigger, faster pink/white/lavender
embers that rise higher. They're generated fresh with clean, ordered keyframes;
a few of the old ones had theirs out of order.

Chase border: a thin neon-pink comet laps the map edge clockwise every 4.2 s, a
head plus two fading tail segments. Always on at 55%, full brightness while
ForzaLink or quick chat is open. (Build 16 swaps it for a glow.)

python -I tools/make_minimap_14.py
"""
import os
import random
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b14')
ANNA = 'Controls/HUDAnnaControl.xaml'
JOBS = [('UI_13_tall.zip', 'UI_14_fx.zip'),
        ('UI_13s_h512.zip', 'UI_14s_fx_h512.zip'),
        ('UI_13n_tall_northup.zip', 'UI_14n_fx_northup.zip'),
        ('UI_13ns_northup_h512.zip', 'UI_14ns_fx_northup_h512.zip')]

PINK = '#FFFF2BD6'
PINK_HOT = '#FFFF9CEE'
SPARK_COLOURS = [PINK, '#FFFFFFFF', '#FFFF8AEA', '#FFC9A6FF']

LABEL_OLD = '''                    <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#D9090910" Margin="-8,-5,-10,-5"/>
                    <local:FZMaterial HorizontalAlignment="Left" Width="3" Color="#FF9D6BFF" Margin="-8,-5,0,-5"/>
                    <StackPanel Orientation="Horizontal" VerticalAlignment="Center">
                        <local:FZTextBlock Text="vibecheck" FontFamily="Horizon_D" CapHeight="16" TrackingAdjust="0.1" Color="#FFFFFFFF"/>
                        <local:FZTextBlock Text="GPS" FontFamily="Horizon_D" CapHeight="16" TrackingAdjust="0.1" Color="#FF9D6BFF" Style="{StaticResource VCCC_Style_LabelPulse}"/>
                    </StackPanel>'''

LABEL_NEW = f'''                    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#E6050508" Margin="-8,-5,-12,-5"/>
                    <local:FZMaterial HorizontalAlignment="Left" Width="3" Color="{PINK}" Margin="-8,-5,0,-5"/>
                    <!-- VCCC 14: Horizon_A (bold heading face) leaning like the HUD's italics; GPS in neon pink with a breathing glow -->
                    <StackPanel Orientation="Horizontal" VerticalAlignment="Center" RenderTransformOrigin="0,0.5">
                        <StackPanel.RenderTransform>
                            <SkewTransform AngleX="-10"/>
                        </StackPanel.RenderTransform>
                        <local:FZTextBlock Text="vibecheck" FontFamily="Horizon_A" CapHeight="16" TrackingAdjust="0.06" Color="#FFFFFFFF" Effect="{{StaticResource A_DropShadowEffect_StatusHud}}"/>
                        <Grid Margin="4,0,0,0">
                            <local:FZTextBlock Text="GPS" FontFamily="Horizon_A" CapHeight="16" TrackingAdjust="0.06" Color="{PINK}" Style="{{StaticResource VCCC_Style_LabelPulse}}" Effect="{{StaticResource VCCC_Effect_PinkGlow}}"/>
                            <local:FZTextBlock Text="GPS" FontFamily="Horizon_A" CapHeight="16" TrackingAdjust="0.06" Color="{PINK_HOT}"/>
                        </Grid>
                    </StackPanel>'''

PULSE_OLD = '''                                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.0" Value="1"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:1.2" Value="0.55"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:2.4" Value="1"/>'''
PULSE_NEW = '''                                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.0" Value="1"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:0.9" Value="0.25"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:1.8" Value="1"/>'''

SPARK_PRESET = '''            <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_Dot"
                BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}"
                CornerRadius="2,2,2,2"/>'''
SPARK_PRESET_NEW = SPARK_PRESET + '''
            <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_Ember"
                BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}"
                CornerRadius="3,3,3,3"/>
            <DropShadowEffect x:Key="VCCC_Effect_PinkGlow" ShadowDepth="0" BlurRadius="10" Color="''' + PINK + '''"/>'''


def t(s):
    """Seconds -> KeyTime. Only good under a minute, which every animation here is."""
    return f'0:0:{s:.2f}'


def spark_style(i, rng):
    """Style for ember i: random size, rise, drift and delay, colours taken in turn."""
    size = rng.choice([3, 4, 4, 5, 6, 7])
    x = round(4 + (i - 1) * 9.5 + rng.uniform(-3, 3))     # spread along the 190-unit strip, a little jitter
    colour = SPARK_COLOURS[(i - 1) % len(SPARK_COLOURS)]
    delay = rng.uniform(0, 2.2)
    rise = rng.uniform(1.3, 2.1)
    gap = rng.uniform(0.15, 0.5)                          # rest before it goes again
    up = -round(rng.uniform(28, 46))
    drift = round(rng.uniform(-6, 6))
    peak = delay + rise * 0.3                             # brightest 30% of the way up, fading after
    end, period = delay + rise, delay + rise + gap

    def anim(prop, frames):
        k = '\n'.join(f'                                    <{kind}DoubleKeyFrame KeyTime="{t(tm)}" Value="{v}"/>' for kind, tm, v in frames)
        return (f'                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="{prop}">\n{k}\n'
                f'                                </DoubleAnimationUsingKeyFrames>')
    y = anim('(UIElement.RenderTransform).(TranslateTransform.Y)',
             [('Discrete', 0, 0), ('Discrete', delay, 0), ('Linear', end, up), ('Discrete', period, up)])
    xx = anim('(UIElement.RenderTransform).(TranslateTransform.X)',
              [('Discrete', 0, 0), ('Discrete', delay, 0), ('Linear', end, drift), ('Discrete', period, drift)])
    op = anim('Opacity', [('Discrete', 0, 0), ('Discrete', delay, 0), ('Linear', peak, 1), ('Linear', end, 0), ('Discrete', period, 0)])
    return f'''            <Style x:Key="VCCC_Style_Spark{i}" TargetType="{{x:Type local:FZMaterial}}">
                <Setter Property="Width" Value="{size}"/>
                <Setter Property="Height" Value="{size}"/>
                <Setter Property="HorizontalAlignment" Value="Left"/>
                <Setter Property="VerticalAlignment" Value="Bottom"/>
                <Setter Property="Margin" Value="{x},0,0,4"/>
                <Setter Property="Preset" Value="{{StaticResource VCCC_Preset_Ember}}"/>
                <Setter Property="Color" Value="{colour}"/>
                <Setter Property="Opacity" Value="0"/>
                <Setter Property="RenderTransform">
                    <Setter.Value>
                        <TranslateTransform/>
                    </Setter.Value>
                </Setter>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard RepeatBehavior="Forever">
{y}
{xx}
{op}
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                </Style.Triggers>
            </Style>'''


def lap_frames(start, travel, tail, period, a, b):
    """Keyframes for one edge's comet over a lap of `period` seconds. It slides a -> b
    in a straight line from `start` to start+travel+tail and sits parked at a the rest
    of the time, clipped out of view at both ends."""
    end = start + travel + tail
    if end <= period:
        f = [('Discrete', 0, a)]
        if start > 0:
            f.append(('Discrete', start, a))
        f += [('Linear', end, b), ('Discrete', end + 0.01, a), ('Discrete', period, a)]
        return f
    # Runs past the end of the lap: split the line at the boundary. The lap opens with the
    # tail end of the run and closes with its start, so there's no jump when it repeats.
    frac = (period - start) / (end - start)
    mid = a + (b - a) * frac
    over = end - period
    return [('Discrete', 0, round(mid, 1)), ('Linear', over, b), ('Discrete', over + 0.01, a),
            ('Discrete', start, a), ('Linear', period, round(mid, 1))]


def chase(w, h):
    """The comet border for a w x h map: one StackPanel per edge, each carrying the head
    and two tail segments. Each edge's time is proportional to its length, so the comet
    keeps one speed as it hands over from edge to edge."""
    lap, head, tails = 4.2, 34, (44, 52)
    clen = head + sum(tails)
    per = 2 * (w + h)
    tw, th, tc = lap * w / per, lap * h / per, lap * clen / per
    edges = [  # name, alignment, start, travel time, from, to, axis, head first (bottom/left run backwards)
        ('Top', 'HorizontalAlignment="Left" VerticalAlignment="Top"', 0, tw, -clen, w - clen + clen, 'X', False),
        ('Right', 'HorizontalAlignment="Right" VerticalAlignment="Top"', tw, th, -clen, h, 'Y', False),
        ('Bottom', 'HorizontalAlignment="Left" VerticalAlignment="Bottom"', tw + th, tw, w, -clen, 'X', True),
        ('Left', 'HorizontalAlignment="Left" VerticalAlignment="Top"', 2 * tw + th, th, h, -clen, 'Y', True),
    ]
    parts = []
    for name, align, start, travel, a, b, axis, head_first in edges:
        segs = [(tails[1], 0.22, PINK), (tails[0], 0.55, PINK), (head, 1, PINK_HOT)]   # faintest tail first, hot head last
        if head_first:
            segs.reverse()
        horiz = axis == 'X'
        frames = lap_frames(start, travel, tc, lap, a, b)
        k = '\n'.join(f'                                        <{kind}DoubleKeyFrame KeyTime="{t(tm)}" Value="{v}"/>' for kind, tm, v in frames)
        seg_xml = '\n'.join(
            f'                        <local:FZMaterial {"Width" if horiz else "Height"}="{n}" {"Height" if horiz else "Width"}="2" Color="{c}" Opacity="{o}"/>'
            for n, o, c in segs)
        parts.append(f'''                    <StackPanel x:Name="VCCC_Chase{name}" Orientation="{"Horizontal" if horiz else "Vertical"}" {align}>
                        <StackPanel.RenderTransform>
                            <TranslateTransform {axis}="{a}"/>
                        </StackPanel.RenderTransform>
                        <StackPanel.Style>
                            <Style TargetType="{{x:Type StackPanel}}">
                                <Style.Triggers>
                                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                                        <local:BeginUIStoryboard>
                                            <local:UIStoryboard RepeatBehavior="Forever">
                                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.{axis})">
{k}
                                    </DoubleAnimationUsingKeyFrames>
                                            </local:UIStoryboard>
                                        </local:BeginUIStoryboard>
                                    </EventTrigger>
                                </Style.Triggers>
                            </Style>
                        </StackPanel.Style>
{seg_xml}
                    </StackPanel>''')
    body = '\n'.join(parts)
    return f'''
                    <!-- VCCC 14: neon-pink chase around the map edge; brighter while ForzaLink / quick chat is open -->
                    <Grid x:Name="VCCC_Chase" ClipToBounds="True" ZPanel.ZIndex="5">
                        <Grid.Style>
                            <Style TargetType="{{x:Type Grid}}">
                                <Setter Property="Opacity" Value="0.55"/>
                                <Style.Triggers>
                                    <DataTrigger Binding="{{Binding IsAnnaVisible}}" Value="True">
                                        <Setter Property="Opacity" Value="1"/>
                                    </DataTrigger>
                                    <DataTrigger Binding="{{Binding IsQuickChatVisible}}" Value="True">
                                        <Setter Property="Opacity" Value="1"/>
                                    </DataTrigger>
                                </Style.Triggers>
                            </Style>
                        </Grid.Style>
{body}
                    </Grid>
'''


def edit(text, old, new, what):
    """Replace exactly one occurrence or stop. A base that has drifted should fail here,
    not ship a half-edited minimap."""
    n = text.count(old)
    if n != 1:
        raise SystemExit(f'{what}: expected 1 match, found {n}')
    return text.replace(old, new)


def build(src):
    nl = '\r\n' if '\r\n' in src else '\n'
    text = src.replace('\r\n', '\n')
    w = int(re.search(r'x:Key="A_Double_Map_Width">(\d+)<', text).group(1))
    h = int(re.search(r'x:Key="A_Double_Map_Height">(\d+)<', text).group(1))

    text = edit(text, LABEL_OLD, LABEL_NEW, 'GPS label')
    text = edit(text, PULSE_OLD, PULSE_NEW, 'label pulse')
    text = edit(text, SPARK_PRESET, SPARK_PRESET_NEW, 'ember preset')

    # sparks: swap the 10 old styles for 18 new ones, and refuse if anything else has crept in between them
    styles = list(re.finditer(r'[ \t]*<Style x:Key="VCCC_Style_Spark(\d+)".*?</Style>\n', text, re.S))
    if [int(m.group(1)) for m in styles] != list(range(1, 11)):
        raise SystemExit('spark styles not as expected')
    if text[styles[0].start():styles[-1].end()].count('<Style ') != 10:
        raise SystemExit('something else sits between the spark styles')
    rng = random.Random(14)      # fixed seed: same sparks every rebuild, so the output only changes when the code does
    new_styles = '\n'.join(spark_style(i, rng) for i in range(1, 19)) + '\n'
    text = text[:styles[0].start()] + new_styles + text[styles[-1].end():]
    old_list = ''.join(f'                        <local:FZMaterial Style="{{StaticResource VCCC_Style_Spark{i}}}"/>\n' for i in range(1, 11))
    new_list = ''.join(f'                        <local:FZMaterial Style="{{StaticResource VCCC_Style_Spark{i}}}"/>\n' for i in range(1, 19))
    text = edit(text, '<Grid Width="160" Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom">\n' + old_list,
                '<Grid Width="190" Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom">\n' + new_list, 'spark list')

    # the chase goes in right after the map's black frame
    frame = '                    <local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare3}" Color="#FF000000" Margin="-1"/>\n'
    text = edit(text, frame, frame + chase(w, h), 'map frame')
    return text.replace('\n', nl), (w, h)


def main():
    os.makedirs(W, exist_ok=True)
    import xml.dom.minidom
    for src_zip, dst_zip in JOBS:
        raw = zipfile.ZipFile(os.path.join(B, src_zip)).read(ANNA)
        bom = raw.startswith(b'\xef\xbb\xbf')
        out, (w, h) = build(raw.decode('utf-8-sig'))
        xml.dom.minidom.parseString(out.encode('utf-8'))  # strict parse; stock HUDAnnaControl passes, so a failure here is ours
        path = os.path.join(W, dst_zip.replace('.zip', '_HUDAnnaControl.xaml'))
        with open(path, 'wb') as f:
            f.write((b'\xef\xbb\xbf' if bom else b'') + out.encode('utf-8'))
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'),
                            os.path.join(B, src_zip), os.path.join(B, dst_zip), f'{ANNA}={path}'],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed for {dst_zip}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst_zip}: map {w}x{h}, parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
