"""FX packs on the minimap: the bits that move behind the GPS tag and off the map's bottom corners.

Three packs sit in the same spots and the installer's FX pick (tools/set_fx.py) decides which one shows:
  Spark   the rising sparks and corner embers it's always had (the default, so nothing changes until you pick)
  Signal  radar pings off the GPS tag and a little data ticker along the bottom edge
  Glint   a quiet shine across the tag now and then, nothing at the corners
Each pack is a Grid whose Opacity is its VCCC_FX_<pack> switch (1 or 0), inside a Grid at VCCC_FX_Intensity.
Edits the staged minimap zip in place (fzip_repack keeps the game's layout) and refuses to run twice.
Also brings the brand on the tag up to date with VERSION.

python -I tools/make_fx_minimap.py
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
ENTRY = 'Controls/HUDAnnaControl.xaml'
I = '            '   # resource indent

RESOURCES = f'''{I}<!-- FX packs: the installer's FX pick lands in these four values (tools/set_fx.py) -->
{I}<System:Double x:Key="VCCC_FX_Intensity">1</System:Double>
{I}<System:Double x:Key="VCCC_FX_Spark">1</System:Double>
{I}<System:Double x:Key="VCCC_FX_Signal">0</System:Double>
{I}<System:Double x:Key="VCCC_FX_Glint">0</System:Double>
{I}<local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_PingRing"
{I}    BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}"
{I}    CornerRadius="9,9,9,9"
{I}    Thickness="1.5"/>
'''


def kt(s):
    return f'0:0:{s:05.2f}'


def ping_style(i, delay, cycle=3.6, life=1.8):
    """One ring: grows out of the GPS end of the tag and fades, staggered with the others."""
    a, b = delay, delay + life
    return f'''{I}<Style x:Key="VCCC_Style_Ping{i}" TargetType="{{x:Type local:FZMaterial}}">
{I}    <Setter Property="Width" Value="18"/>
{I}    <Setter Property="Height" Value="18"/>
{I}    <Setter Property="HorizontalAlignment" Value="Left"/>
{I}    <Setter Property="VerticalAlignment" Value="Center"/>
{I}    <Setter Property="Preset" Value="{{StaticResource VCCC_Preset_PingRing}}"/>
{I}    <Setter Property="Color" Value="#FFFFFFFF"/>
{I}    <Setter Property="Opacity" Value="0"/>
{I}    <Setter Property="RenderTransformOrigin" Value="0.5,0.5"/>
{I}    <Setter Property="RenderTransform">
{I}        <Setter.Value>
{I}            <ScaleTransform ScaleX="0.2" ScaleY="0.2"/>
{I}        </Setter.Value>
{I}    </Setter>
{I}    <Style.Triggers>
{I}        <EventTrigger RoutedEvent="FrameworkElement.Loaded">
{I}            <local:BeginUIStoryboard>
{I}                <local:UIStoryboard RepeatBehavior="Forever">
{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(ScaleTransform.ScaleX)">
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="0.2"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(a)}" Value="0.2"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(b)}" Value="2.2"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(cycle)}" Value="2.2"/>
{I}                    </DoubleAnimationUsingKeyFrames>
{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(ScaleTransform.ScaleY)">
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="0.2"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(a)}" Value="0.2"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(b)}" Value="2.2"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(cycle)}" Value="2.2"/>
{I}                    </DoubleAnimationUsingKeyFrames>
{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="0"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(a)}" Value="0.85"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(b)}" Value="0"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(cycle)}" Value="0"/>
{I}                    </DoubleAnimationUsingKeyFrames>
{I}                </local:UIStoryboard>
{I}            </local:BeginUIStoryboard>
{I}        </EventTrigger>
{I}    </Style.Triggers>
{I}</Style>
'''


def tick_style(i, delay, cycle=2.4, travel=190):
    """A short dash sliding along the bottom edge, like a network activity light."""
    a, b = delay, delay + 1.2
    return f'''{I}<Style x:Key="VCCC_Style_Tick{i}" TargetType="{{x:Type local:FZMaterial}}">
{I}    <Setter Property="Width" Value="7"/>
{I}    <Setter Property="Height" Value="2"/>
{I}    <Setter Property="HorizontalAlignment" Value="Left"/>
{I}    <Setter Property="VerticalAlignment" Value="Bottom"/>
{I}    <Setter Property="Margin" Value="0,0,0,1"/>
{I}    <Setter Property="Preset" Value="{{StaticResource VCCC_Preset_Square}}"/>
{I}    <Setter Property="Color" Value="#E6FFFFFF"/>
{I}    <Setter Property="Opacity" Value="0"/>
{I}    <Setter Property="RenderTransform">
{I}        <Setter.Value>
{I}            <TranslateTransform/>
{I}        </Setter.Value>
{I}    </Setter>
{I}    <Style.Triggers>
{I}        <EventTrigger RoutedEvent="FrameworkElement.Loaded">
{I}            <local:BeginUIStoryboard>
{I}                <local:UIStoryboard RepeatBehavior="Forever">
{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.X)">
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="0"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(a)}" Value="0"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(b)}" Value="{travel}"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(cycle)}" Value="{travel}"/>
{I}                    </DoubleAnimationUsingKeyFrames>
{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="0"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(a)}" Value="0"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(a + 0.2)}" Value="1"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(b)}" Value="0"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(cycle)}" Value="0"/>
{I}                    </DoubleAnimationUsingKeyFrames>
{I}                </local:UIStoryboard>
{I}            </local:BeginUIStoryboard>
{I}        </EventTrigger>
{I}    </Style.Triggers>
{I}</Style>
'''


GLINT = f'''{I}<!-- Glint pack: a soft bar wipes across the tag every six seconds -->
{I}<Style x:Key="VCCC_Style_Glint" TargetType="{{x:Type local:FZMaterial}}">
{I}    <Setter Property="Width" Value="10"/>
{I}    <Setter Property="HorizontalAlignment" Value="Left"/>
{I}    <Setter Property="Preset" Value="{{StaticResource VCCC_Preset_Square}}"/>
{I}    <Setter Property="Color" Value="#59FFFFFF"/>
{I}    <Setter Property="Opacity" Value="0"/>
{I}    <Setter Property="RenderTransform">
{I}        <Setter.Value>
{I}            <TransformGroup>
{I}                <SkewTransform AngleX="-20"/>
{I}                <TranslateTransform/>
{I}            </TransformGroup>
{I}        </Setter.Value>
{I}    </Setter>
{I}    <Style.Triggers>
{I}        <EventTrigger RoutedEvent="FrameworkElement.Loaded">
{I}            <local:BeginUIStoryboard>
{I}                <local:UIStoryboard RepeatBehavior="Forever">
{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TransformGroup.Children)[1].(TranslateTransform.X)">
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="-12"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(5.0)}" Value="-12"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(5.6)}" Value="132"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(6.0)}" Value="132"/>
{I}                    </DoubleAnimationUsingKeyFrames>
{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="0"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(5.0)}" Value="0"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(5.1)}" Value="1"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(5.5)}" Value="1"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(5.6)}" Value="0"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(6.0)}" Value="0"/>
{I}                    </DoubleAnimationUsingKeyFrames>
{I}                </local:UIStoryboard>
{I}            </local:BeginUIStoryboard>
{I}        </EventTrigger>
{I}    </Style.Triggers>
{I}</Style>
'''

SPARKS = ''.join(f'<local:FZMaterial Style="{{StaticResource VCCC_Style_Spark{n}}}"/>' for n in range(1, 19))


def packs(ind, spark, signal, glint):
    """The three pack layers for one spot, already indented."""
    def layer(key, body):
        if not body:
            return ''
        inner = ''.join(f'{ind}        {b}\n' for b in body)
        return f'{ind}    <Grid Opacity="{{StaticResource VCCC_FX_{key}}}">\n{inner}{ind}    </Grid>\n'
    return (f'{ind}<Grid Opacity="{{StaticResource VCCC_FX_Intensity}}"> <!-- FX packs -->\n'
            + layer('Spark', spark) + layer('Signal', signal) + layer('Glint', glint)
            + f'{ind}</Grid>\n')


def main():
    z = zipfile.ZipFile(ZIP)
    raw = z.read(ENTRY)
    z.close()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if 'VCCC_FX_Intensity' in t:
        raise SystemExit('FX packs are already in the staged minimap')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')

    # resources: switches up top, styles at the end of the dictionary
    head = '    <UserControl.Resources>\n        <ResourceDictionary>\n'
    assert t.count(head) == 1
    t = t.replace(head, head + RESOURCES)
    styles = ''.join(ping_style(i, d) for i, d in enumerate((0.0, 0.6, 1.2), 1))
    styles += ''.join(tick_style(i, d) for i, d in enumerate((0.0, 0.4, 0.8, 1.2, 1.6, 2.0), 1))
    styles += GLINT
    tail = '        </ResourceDictionary>\n    </UserControl.Resources>'
    assert t.count(tail) == 1
    t = t.replace(tail, styles + tail)

    sparks = [f'<local:FZMaterial Style="{{StaticResource VCCC_Style_Spark{n}}}"/>' for n in range(1, 19)]
    ticks = [f'<local:FZMaterial Style="{{StaticResource VCCC_Style_Tick{n}}}"/>' for n in range(1, 7)]
    pings = [f'<local:FZMaterial Style="{{StaticResource VCCC_Style_Ping{n}}}"/>' for n in range(1, 4)]

    # the two corner ember grids: Spark keeps the embers, Signal gets the ticker, Glint stays quiet there
    n = 0
    for m in list(re.finditer(r'(\n( *)<Grid Width="190" Height="20" HorizontalAlignment="(?:Left|Right)" VerticalAlignment="Bottom" Margin="8,0,8,4" IsHitTestVisible="False" ZPanel.ZIndex="5"[^\n]*\n)((?: *<local:FZMaterial Style="\{StaticResource VCCC_Style_Spark\d+\}"/>\n){18})', t))[::-1]:
        ind = m.group(2) + '    '
        t = t[:m.start(3)] + packs(ind, sparks, ticks, None) + t[m.end(3):]
        n += 1
    assert n == 2, f'corner grids: {n}'

    # behind the tag: Spark = the sparks, Signal = pings off the GPS end + ticker, Glint = the shine (over the text)
    tag = re.search(r'(\n( *)<!-- VCCC 29: the rising sparks are back -->\n *<Grid Width="190" Height="20" HorizontalAlignment="Left" VerticalAlignment="Bottom">\n)((?: *<local:FZMaterial Style="\{StaticResource VCCC_Style_Spark\d+\}"/>\n){18})', t)
    assert tag, 'tag sparks not found'
    ind = tag.group(2) + '    '
    t = t[:tag.start(3)] + packs(ind, sparks, pings + ticks, ['<local:FZMaterial Style="{StaticResource VCCC_Style_Glint}" Height="20" VerticalAlignment="Bottom"/>']) + t[tag.end(3):]

    # brand on the tag follows VERSION
    ver = open(os.path.join(ROOT, 'VERSION'), encoding='ascii').read().strip()
    t = re.sub(r'vibeLiNKv\d+(?:\.\d+)?', f'ViBELiNKv{ver}', t)

    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    tmp = tempfile.mkdtemp()
    x = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(x, 'wb').write(data)
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), ZIP, out, f'{ENTRY}={x}'],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('repack failed:\n' + r.stdout + r.stderr)
    shutil.move(out, ZIP)   # temp is often on C: and the repo on D:, so not os.replace
    print('FX packs added to the staged minimap (Spark default, Signal, Glint); brand ViBELiNKv' + ver)


if __name__ == '__main__':
    main()
