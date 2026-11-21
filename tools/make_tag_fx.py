"""Minimap FX touch-up: no more embers at the map's bottom corners, the tag's round
bubbles become thin rising spark streaks, and a neon streak chases round the ViBELiNK tag
every few seconds (part of the Spark pack, so the installer's FX pick still turns it off).

Runs on the staged VCCC-Minimap UI.zip after make_fx_minimap.py. Refuses to run twice.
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
MARK = '<!-- tag chase -->'
I = '            '

PERIOD = 4.0          # one lap every four seconds
SPEED = 600.0         # units per second; the tag's width isn't known up front, so the
RUN_X = 220.0         # horizontal runs overshoot and the clip hides the rest
RUN_Y = 44.0


def kt(s):
    m, s = divmod(s, 60)
    return f'0:{int(m)}:{s:05.2f}'


def edge_style(name, prop, start, end, t0):
    t1 = t0 + abs(end - start) / SPEED
    return f'''{I}<Style x:Key="VCCC_Style_TagChase{name}" TargetType="{{x:Type Grid}}">
{I}    <Setter Property="IsHitTestVisible" Value="False"/>
{I}    <Setter Property="Opacity" Value="0"/>
{I}    <Setter Property="RenderTransform"><Setter.Value><TranslateTransform/></Setter.Value></Setter>
{I}    <Style.Triggers>
{I}        <EventTrigger RoutedEvent="FrameworkElement.Loaded">
{I}            <local:BeginUIStoryboard>
{I}                <local:UIStoryboard RepeatBehavior="Forever">
{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.{prop})">
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="{start:g}"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(t0)}" Value="{start:g}"/>
{I}                        <LinearDoubleKeyFrame KeyTime="{kt(t1)}" Value="{end:g}"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(PERIOD)}" Value="{end:g}"/>
{I}                    </DoubleAnimationUsingKeyFrames>
{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="0"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(t0)}" Value="1"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(t1)}" Value="0"/>
{I}                        <DiscreteDoubleKeyFrame KeyTime="{kt(PERIOD)}" Value="0"/>
{I}                    </DoubleAnimationUsingKeyFrames>
{I}                </local:UIStoryboard>
{I}            </local:BeginUIStoryboard>
{I}        </EventTrigger>
{I}    </Style.Triggers>
{I}</Style>
''', t1


def styles():
    out, t = [], 0.05
    for name, prop, a, b in (('Top', 'X', -40, RUN_X), ('Right', 'Y', -16, RUN_Y),
                             ('Bottom', 'X', 40, -RUN_X), ('Left', 'Y', 16, -RUN_Y)):
        s, t = edge_style(name, prop, a, b, t)
        out.append(s)
    return f'{I}<!-- tag chase: a neon streak laps the ViBELiNK tag -->\n' + ''.join(out)


HEAD = 'Effect="{StaticResource VCCC_Effect_PinkGlow}"'


def chase(ind):
    h = lambda al, extra='': (f'<Grid Style="{{StaticResource VCCC_Style_TagChase{al}}}" ' + extra)
    return f'''{ind}{MARK}
{ind}<Grid Margin="-7,-4,-7,-3" IsHitTestVisible="False">
{ind}    <Decorator ClipToBounds="True" VerticalAlignment="Top" Height="10" Margin="0,-4,0,0">
{ind}        {h('Top', 'Width="40" HorizontalAlignment="Left">')}
{ind}            <local:FZMaterial Color="#59FFFFFF" HorizontalAlignment="Left" Width="22" Height="2" VerticalAlignment="Center"/>
{ind}            <local:FZMaterial Color="#FFFFFFFF" HorizontalAlignment="Left" Width="18" Height="2" VerticalAlignment="Center" Margin="22,0,0,0" {HEAD}/>
{ind}        </Grid>
{ind}    </Decorator>
{ind}    <Decorator ClipToBounds="True" HorizontalAlignment="Right" Width="10" Margin="0,0,-4,0">
{ind}        {h('Right', 'Height="16" VerticalAlignment="Top">')}
{ind}            <local:FZMaterial Color="#59FFFFFF" VerticalAlignment="Top" Height="8" Width="2" HorizontalAlignment="Center"/>
{ind}            <local:FZMaterial Color="#FFFFFFFF" VerticalAlignment="Top" Height="8" Width="2" HorizontalAlignment="Center" Margin="0,8,0,0" {HEAD}/>
{ind}        </Grid>
{ind}    </Decorator>
{ind}    <Decorator ClipToBounds="True" VerticalAlignment="Bottom" Height="10" Margin="0,0,0,-4">
{ind}        {h('Bottom', 'Width="40" HorizontalAlignment="Right">')}
{ind}            <local:FZMaterial Color="#FFFFFFFF" HorizontalAlignment="Left" Width="18" Height="2" VerticalAlignment="Center" {HEAD}/>
{ind}            <local:FZMaterial Color="#59FFFFFF" HorizontalAlignment="Left" Width="22" Height="2" VerticalAlignment="Center" Margin="18,0,0,0"/>
{ind}        </Grid>
{ind}    </Decorator>
{ind}    <Decorator ClipToBounds="True" HorizontalAlignment="Left" Width="10" Margin="-4,0,0,0">
{ind}        {h('Left', 'Height="16" VerticalAlignment="Bottom">')}
{ind}            <local:FZMaterial Color="#FFFFFFFF" VerticalAlignment="Top" Height="8" Width="2" HorizontalAlignment="Center" {HEAD}/>
{ind}            <local:FZMaterial Color="#59FFFFFF" VerticalAlignment="Top" Height="8" Width="2" HorizontalAlignment="Center" Margin="0,8,0,0"/>
{ind}        </Grid>
{ind}    </Decorator>
{ind}</Grid>
'''


def edit(t):
    if MARK in t:
        sys.exit('make_tag_fx: already applied to the staged zip')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')

    # 1. the two corner ember blocks go
    for side in ('left', 'right'):
        m = re.search(r'\n[ ]*<!-- VCCC 43: embers rising off the %s corner of the map -->\n' % side, t)
        assert m, side
        start = m.start()
        i = t.index('<Grid', m.end())
        depth, j = 0, i
        for tok in re.finditer(r'<Grid(?=[\s/>])[^>]*?(/?)>|</Grid>', t[i:]):
            if tok.group(0).startswith('</'):
                depth -= 1
            elif not tok.group(1):
                depth += 1
            if depth == 0:
                j = i + tok.end()
                break
        t = t[:start] + t[j:]

    # 2. bubbles -> streaks: thin, taller, square
    t = t.replace('''x:Key="VCCC_Preset_Ember"
                BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}"
                CornerRadius="3,3,3,3"/>''', '''x:Key="VCCC_Preset_Ember"
                BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}"
                CornerRadius="0,0,0,0"/>''')
    assert 'CornerRadius="0,0,0,0"/>' in t[t.index('x:Key="VCCC_Preset_Ember"'):][:200]

    def spark(m):
        s = m.group(0)
        w = float(re.search(r'"Width" Value="([\d.]+)"', s).group(1))
        h = float(re.search(r'"Height" Value="([\d.]+)"', s).group(1))
        s = re.sub(r'"Width" Value="[\d.]+"', f'"Width" Value="{max(1.0, w / 2):g}"', s, count=1)
        s = re.sub(r'"Height" Value="[\d.]+"', f'"Height" Value="{min(h * 2.2, 10):g}"', s, count=1)
        return s
    t, n = re.subn(r'<Style x:Key="VCCC_Style_Spark\d+".*?</Style>', spark, t, flags=re.S)
    assert n == 18, n

    # 3. chase styles in the resources, the chase itself in the tag's Spark pack
    anchor = f'{I}<Style x:Key="VCCC_Style_Spark1"'
    assert t.count(anchor) == 1
    t = t.replace(anchor, styles() + anchor)
    lab = t.index('x:Name="VCCC_Label"')
    sp = t.index('<Grid Opacity="{StaticResource VCCC_FX_Spark}">', lab)
    line_start = t.rindex('\n', 0, sp) + 1
    ind = t[line_start:sp] + '    '
    after = t.index('\n', sp) + 1
    t = t[:after] + chase(ind) + t[after:]
    return t.replace('\n', nl)


def main():
    raw = zipfile.ZipFile(ZIP).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = edit(raw.decode('utf-8-sig'))
    tmp = tempfile.mkdtemp()
    src = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(src, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), ZIP, out,
                        f'{ENTRY}={src}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, ZIP)
    shutil.rmtree(tmp, ignore_errors=True)
    print('tag FX: corner embers gone, spark streaks, neon chase on the tag')


if __name__ == '__main__':
    main()
