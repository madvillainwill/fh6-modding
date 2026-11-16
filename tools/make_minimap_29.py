"""Minimap build 29 from build 27 (base + north-up), keeping what build 28 added except its layout move.

- Map 340x720 (28: 340x480, 50% taller).
- The LINK / CHAT options and chat history are back above the map in the left column (where 27 had
  them; 28 opened them right of the map). The location banner goes back to the left column too
  (tools/make_hud_layout.py).
- Kept from 28: the hot-pink pop over the map on activation, the hot-pink LINK / CHAT outline while
  active, the region name over the top of the map.
- Neon chase: while the ForzaLink menu is open, a hot-pink comet (white-hot head, fading tail, flat
  neon halo outside the frame) runs round the map border, looping until an option is picked.
- GPS tag: "VIBECHECK" in wide caps with a cyan / pink split that twitches now and then (a sharp
  glitch, no blur), "GPS" on a hot-pink chip, pink underline; the rising spark particles are back.
- Icons: your arrow 18 -> 13; friends / convoy 13.5 -> 10.4 (80% of yours); everyone else unchanged.

python -I tools/make_minimap_29.py [--width 340 --height 720 --you 13]
"""
import argparse
import os
import re
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_28 as m28  # noqa: E402

B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b29')
JOBS = [('UI_27_sleek.zip', 'UI_29_neon.zip'), ('UI_27n_sleek_northup.zip', 'UI_29n_neon_northup.zip')]
ENTRY = 'Controls/HUDAnnaControl.xaml'
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
PINK = 'FF2BD6'

# ---------- neon chase ----------
LOOP = 2.4          # seconds per lap
COMET = 110         # comet length, HUD units
HALO = 4            # flat neon halo outside the 2-unit frame
STRIP = HALO + 2
# head -> tail pieces (length, colour)
PIECES = [(14, '#FFFFD6F5'), (46, f'#FF{PINK}'), (25, f'#B3{PINK}'), (25, f'#59{PINK}')]
HALO_COLOUR = f'#40{PINK}'
HALO_LEN = 60


def kf(pairs):
    out = []
    for t, v, kind in pairs:
        out.append(f'<{kind}DoubleKeyFrame KeyTime="0:0:{t:.3f}" Value="{v:g}"/>')
    return out


def chase_style(name, axis, frames):
    prop = f'(UIElement.RenderTransform).(TranslateTransform.{axis})'
    keys = '\n'.join(' ' * 36 + k for k in kf(frames))
    return f'''            <Style x:Key="VCCC_Style_Chase{name}" TargetType="{{x:Type Grid}}">
                <Setter Property="IsHitTestVisible" Value="False"/>
                <Setter Property="RenderTransform">
                    <Setter.Value>
                        <TranslateTransform/>
                    </Setter.Value>
                </Setter>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard RepeatBehavior="Forever">
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="{prop}">
{keys}
                                </DoubleAnimationUsingKeyFrames>
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                </Style.Triggers>
            </Style>
'''


def chase_styles(w, h):
    wt, ht = w + 2 * STRIP, h + 2 * STRIP          # strips run the full outer edge, corners included
    v = 2 * (wt + ht) / LOOP
    L = COMET
    t1, t2, t3 = wt / v, (wt + ht) / v, (2 * wt + ht) / v
    top = [(0, -L, 'Discrete'), ((wt + L) / v, wt, 'Linear'), (LOOP, wt, 'Discrete')]
    right = [(0, -L, 'Discrete'), (t1, -L, 'Discrete'), (t1 + (ht + L) / v, ht, 'Linear'), (LOOP, ht, 'Discrete')]
    bottom = [(0, wt, 'Discrete'), (t2, wt, 'Discrete'), (t2 + (wt + L) / v, -L, 'Linear'), (LOOP, -L, 'Discrete')]
    # the left run wraps past the end of the lap: finish the previous lap's tail first
    left = [(0, 0, 'Discrete'), (L / v, -L, 'Linear'), (t3, ht, 'Discrete'), (LOOP, 0, 'Linear')]
    return ('\n            <!-- VCCC 29: neon chase round the map frame while the ForzaLink menu is open (one comet, four edges) -->\n'
            + chase_style('Top', 'X', top) + chase_style('Right', 'Y', right)
            + chase_style('Bottom', 'X', bottom) + chase_style('Left', 'Y', left)).rstrip('\n')


def comet(edge, ind):
    """A comet grid for one edge. Horizontal edges: head leads to the right (top) or left (bottom).
    Vertical: head leads down (right edge) or up (left edge). Core on the inner side, halo outside."""
    I = ' ' * ind
    horiz = edge in ('Top', 'Bottom')
    head_first = edge in ('Bottom', 'Left')          # head at the start of the comet's own axis
    pieces = PIECES if head_first else list(reversed(PIECES))
    inner = {'Top': 'Bottom', 'Bottom': 'Top', 'Left': 'Right', 'Right': 'Left'}[edge]
    outer = {'Top': 'Top', 'Bottom': 'Bottom', 'Left': 'Left', 'Right': 'Right'}[edge]
    size = f'Width="{COMET}" HorizontalAlignment="Left"' if horiz else f'Height="{COMET}" VerticalAlignment="Top"'
    lines = [f'{I}<Grid Style="{{StaticResource VCCC_Style_Chase{edge}}}" {size}>']
    # halo: a flat translucent band outside the frame, behind the head end
    hpos = 0 if head_first else COMET - HALO_LEN
    if horiz:
        lines.append(f'{I}    <local:FZMaterial Color="{HALO_COLOUR}" HorizontalAlignment="Left" Width="{HALO_LEN}" '
                     f'VerticalAlignment="{outer}" Height="{HALO}" Margin="{hpos},0,0,0"/>')
    else:
        lines.append(f'{I}    <local:FZMaterial Color="{HALO_COLOUR}" VerticalAlignment="Top" Height="{HALO_LEN}" '
                     f'HorizontalAlignment="{outer}" Width="{HALO}" Margin="0,{hpos},0,0"/>')
    pos = 0
    for length, col in pieces:
        if horiz:
            lines.append(f'{I}    <local:FZMaterial Color="{col}" HorizontalAlignment="Left" Width="{length}" '
                         f'VerticalAlignment="{inner}" Height="2" Margin="{pos},0,0,0"/>')
        else:
            lines.append(f'{I}    <local:FZMaterial Color="{col}" VerticalAlignment="Top" Height="{length}" '
                         f'HorizontalAlignment="{inner}" Width="2" Margin="0,{pos},0,0"/>')
        pos += length
    lines.append(f'{I}</Grid>')
    return '\n'.join(lines)


def chase_block():
    I = ' ' * 20
    strips = {'Top': f'VerticalAlignment="Top" Height="{STRIP}"', 'Right': f'HorizontalAlignment="Right" Width="{STRIP}"',
              'Bottom': f'VerticalAlignment="Bottom" Height="{STRIP}"', 'Left': f'HorizontalAlignment="Left" Width="{STRIP}"'}
    out = [f'{I}<!-- VCCC 29: hot-pink neon chase round the frame, looping while the ForzaLink menu is open -->',
           f'{I}<Grid x:Name="VCCC_Chase" IsHitTestVisible="False" ZPanel.ZIndex="6" Margin="-{STRIP}"',
           f'{I}      Visibility="{{Binding IsAnnaVisible, Converter={{StaticResource A_FZBooleanToVisibilityConverter}}}}">']
    for edge in ('Top', 'Right', 'Bottom', 'Left'):
        out.append(f'{I}    <Decorator ClipToBounds="True" {strips[edge]}>')
        out.append(comet(edge, 24 + 4))
        out.append(f'{I}    </Decorator>')
    out.append(f'{I}</Grid>')
    return '\n'.join(out) + '\n'


# ---------- GPS tag ----------
GLITCH = '''
            <!-- VCCC 29: GPS tag glitch, a sharp sideways twitch of the cyan / pink split every few seconds -->
            <Style x:Key="VCCC_Style_Glitch{n}" TargetType="{{x:Type local:FZTextBlock}}">
                <Setter Property="RenderTransform">
                    <Setter.Value>
                        <TranslateTransform/>
                    </Setter.Value>
                </Setter>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard RepeatBehavior="Forever">
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.X)">
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:0" Value="{x0}"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:3.40" Value="{x1}"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:3.46" Value="{x2}"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:3.52" Value="{x0}"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:4.70" Value="{x1}"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:4.74" Value="{x0}"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:5.60" Value="{x0}"/>
                                </DoubleAnimationUsingKeyFrames>
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                </Style.Triggers>
            </Style>'''

OLD_LABEL = '''                    <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#E6050508" Margin="-8,-5,-12,-5"/>
                    <!-- VCCC 14: Horizon_A leaning like the HUD italics; VCCC 27: flat, no glow or sparks -->
                    <StackPanel Orientation="Horizontal" VerticalAlignment="Center" RenderTransformOrigin="0,0.5">
                        <StackPanel.RenderTransform>
                            <SkewTransform AngleX="-10"/>
                        </StackPanel.RenderTransform>
                        <local:FZTextBlock Text="vibecheck" FontFamily="Horizon_A" CapHeight="16" TrackingAdjust="0.06" Color="#FFFFFFFF" Effect="{StaticResource A_DropShadowEffect_StatusHud}"/>
                        <local:FZTextBlock Text="GPS" Margin="4,0,0,0" FontFamily="Horizon_A" CapHeight="16" TrackingAdjust="0.06" Color="#FFFF2BD6" Effect="{StaticResource A_DropShadowEffect_StatusHud}"/>
                    </StackPanel>
'''
WORD = 'FontFamily="Horizon_A" CapHeight="14" TrackingAdjust="0.22"'
NEW_LABEL = f'''                    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#F2050508" Margin="-8,-6,-8,-6"/>
                    <local:FZMaterial VerticalAlignment="Bottom" Height="2" Color="#FF{PINK}" Margin="-8,0,-8,-6"/>
                    <!-- VCCC 29: wide caps with a cyan / pink split that glitches now and then, GPS on a pink chip -->
                    <StackPanel Orientation="Horizontal" VerticalAlignment="Center" RenderTransformOrigin="0,0.5">
                        <StackPanel.RenderTransform>
                            <SkewTransform AngleX="-12"/>
                        </StackPanel.RenderTransform>
                        <Grid VerticalAlignment="Center">
                            <local:FZTextBlock Text="VIBECHECK" {WORD} Color="#E600E5FF" Margin="0,0,0,0" Style="{{StaticResource VCCC_Style_Glitch1}}"/>
                            <local:FZTextBlock Text="VIBECHECK" {WORD} Color="#E6{PINK}" Margin="0,0,0,0" Style="{{StaticResource VCCC_Style_Glitch2}}"/>
                            <local:FZTextBlock Text="VIBECHECK" {WORD} Color="#FFFFFFFF"/>
                        </Grid>
                        <Grid VerticalAlignment="Center" Margin="9,0,0,0">
                            <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#FF{PINK}" Margin="-4,-4,-4,-4"/>
                            <local:FZTextBlock Text="GPS" FontFamily="Horizon_A" CapHeight="12" TrackingAdjust="0.12" Color="#FF050508"/>
                        </Grid>
                    </StackPanel>
                    <!-- VCCC 29: the rising sparks are back -->
                    <Grid Width="190" Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom">
''' + ''.join(f'                        <local:FZMaterial Style="{{StaticResource VCCC_Style_Spark{i}}}"/>\n' for i in range(1, 19)) + '''                    </Grid>
'''


def edits(w, h):
    return [
        (f'<System:Double x:Key="A_Double_Map_Height">{h}</System:Double> <!-- VCCC 28: fits at 100% HUD (21: 720) -->',
         f'<System:Double x:Key="A_Double_Map_Height">{h}</System:Double> <!-- VCCC 29: 50% taller (28: 480) -->'),
        (f'<System:Double x:Key="A_Double_Map_Width">{w}</System:Double> <!-- VCCC 28: fits at 100% HUD (21: 470); stock 300 -->',
         f'<System:Double x:Key="A_Double_Map_Width">{w}</System:Double> <!-- VCCC 28: narrower (21: 470); stock 300 -->'),
        (OLD_LABEL, NEW_LABEL),
        ('                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#FFFF2BD6" Margin="-2"/>\n                    </Grid>\n',
         '                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_MapFrame}" Color="#FFFF2BD6" Margin="-2"/>\n                    </Grid>\n\n' + chase_block()),
        (m28.STORYBOARD,
         m28.STORYBOARD + '\n' + chase_styles(w, h)
         + GLITCH.format(n=1, x0=-1.5, x1=-4, x2=1) + GLITCH.format(n=2, x0=1.5, x1=4, x2=-1)),
    ]


def region_text(t):
    """28's step 3: the region name over the top of the map instead of a row above it."""
    old_rt = ('                <local:FZTextBlock x:Name="RegionEnteredText"\n'
              '                                   Style="{StaticResource A_Style_FZTextBlock_RegionEntered}"\n'
              '                                   Visibility="{Binding IsMapVisible, Converter={StaticResource A_FZBooleanToVisibilityConverter}}"\n'
              '                                   Grid.Column="0"\n'
              '                                   Grid.Row="0"/>\n')
    if t.count(old_rt) != 1:
        raise SystemExit('region text not found')
    t = t.replace(old_rt, '')
    anchor = '                <!-- vibecheckGPS label: inside the map, bottom-left corner'
    if t.count(anchor) != 1:
        raise SystemExit('label anchor not found')
    new_rt = ('                <!-- VCCC 28: region name over the top of the map (it used to sit above the map and shift it) -->\n'
              '                <local:FZTextBlock x:Name="RegionEnteredText"\n'
              '                                   Style="{StaticResource A_Style_FZTextBlock_RegionEntered}"\n'
              '                                   Visibility="{Binding IsMapVisible, Converter={StaticResource A_FZBooleanToVisibilityConverter}}"\n'
              '                                   Effect="{StaticResource A_DropShadowEffect_StatusHud}"\n'
              '                                   VerticalAlignment="Top"\n'
              '                                   Margin="0,14,0,0"\n'
              '                                   Grid.Column="0"\n'
              '                                   Grid.Row="1"/>\n\n')
    return t.replace(anchor, new_rt + anchor)


def anna(s, a):
    t = s
    for old, new in m28.edits(a.width, a.height):        # 28's size keys, pink outline, flash
        if t.count(old) != 1:
            raise SystemExit(f'28 edit: expected once, found {t.count(old)}: {old[:90]!r}')
        t = t.replace(old, new)
    t = region_text(t)
    for old, new in edits(a.width, a.height):
        if t.count(old) != 1:
            raise SystemExit(f'29 edit: expected once, found {t.count(old)}: {old[:90]!r}')
        t = t.replace(old, new)
    for need in ('VCCC_Style_ChaseLeft}', 'VCCC_Style_Glitch2}', 'VCCC_Style_Spark18}', 'x:Key="VCCC_Storyboard_Flash"', 'x:Name="VCCC_Options" Grid.Row="0"'):
        if need not in t:
            raise SystemExit(f'missing after edit: {need}')
    return t


def vehicles(t, you):
    friend = round(you * 0.8, 2)
    reps = [
        ('<TransformScale order="100" value="18" /> <!-- VCCC 23: bigger (13: 13.2) -->',
         f'<TransformScale order="100" value="{you:g}" /> <!-- VCCC 29: smaller (23-28: 18) --> <!-- VCCC 23: bigger (13: 13.2) -->'),
        ('<Value value="13.5"> <!-- VCCC 23 -->', f'<Value value="{friend:g}"> <!-- VCCC 29: 80% of your arrow (23-28: 13.5) -->'),
        ('<Value value="15.5"> <!-- VCCC 23 -->', f'<Value value="{friend + 2:g}"> <!-- VCCC 29: border follows the dot (23-28: 15.5) -->'),
    ]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'vehicles: expected once, found {t.count(old)}: {old[:70]!r}')
        t = t.replace(old, new)
    return t


def rewrite(zf, entry, fn):
    raw = zipfile.ZipFile(zf).read(entry)
    bom = raw.startswith(b'\xef\xbb\xbf')
    s = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in s else '\n'
    data = (b'\xef\xbb\xbf' if bom else b'') + fn(s.replace('\r\n', '\n')).replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--width', type=int, default=340)
    ap.add_argument('--height', type=int, default=720)
    ap.add_argument('--you', type=float, default=13, help='your arrow size (friends get 80%%)')
    a = ap.parse_args()
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in ((ENTRY, lambda s: anna(s, a)), (VEH, lambda s: vehicles(s, a.you))):
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
