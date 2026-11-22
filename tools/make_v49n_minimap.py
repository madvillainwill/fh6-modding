"""v4.9n on the staged VCCC-Minimap UI.zip (or a zip passed in): a quick "loading" chase around the minimap frame each
time the HUD comes up (garage exit, fast travel, car change... and unpause too: the HUD can't tell them apart). A
thin white line runs top -> right -> bottom -> left in a second, then fades. Same scale-the-edges trick as the
GlassArt tile chase, which works in game. Refuses to run twice.

python -I tools/make_v49n_minimap.py [zip]
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9n'
LEG = 0.25           # seconds per side
FADE_AT, FADE_END = 1.05, 1.45
COLOUR = '#E6FFFFFF'

RES_ANCHOR = '            <Style x:Key="VCCC_Style_Blink" TargetType="{x:Type local:FZMaterial}">'
FRAME_ANCHOR = ('                        <local:FZMaterial VerticalAlignment="Bottom" HorizontalAlignment="Right" Width="2" Height="18" Color="#FFFFFFFF"/>\n'
                '                    </Grid>\n')


def kt(t):
    return f'0:0:{t:05.2f}'


def leg_style(name, axis, i):
    return f'''            <Style x:Key="VCCC_Style_LoadChase{name}" TargetType="{{x:Type local:FZMaterial}}">
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard>
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(ScaleTransform.Scale{axis})">
                                    <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="0"/>
                                    <DiscreteDoubleKeyFrame KeyTime="{kt(LEG * i)}" Value="0"/>
                                    <LinearDoubleKeyFrame KeyTime="{kt(LEG * (i + 1))}" Value="1"/>
                                </DoubleAnimationUsingKeyFrames>
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                </Style.Triggers>
            </Style>
'''


STYLES = (f'            <!-- {MARK}: loading chase around the frame each time the HUD comes up -->\n'
          f'''            <Style x:Key="VCCC_Style_LoadChase" TargetType="{{x:Type Grid}}">
                <Setter Property="Opacity" Value="0"/>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard>
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
                                    <DiscreteDoubleKeyFrame KeyTime="{kt(0)}" Value="1"/>
                                    <DiscreteDoubleKeyFrame KeyTime="{kt(FADE_AT)}" Value="1"/>
                                    <LinearDoubleKeyFrame KeyTime="{kt(FADE_END)}" Value="0"/>
                                </DoubleAnimationUsingKeyFrames>
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                </Style.Triggers>
            </Style>
''' + leg_style('Top', 'X', 0) + leg_style('Right', 'Y', 1) + leg_style('Bottom', 'X', 2) + leg_style('Left', 'Y', 3))

CHASE = f'''                    <!-- {MARK}: loading chase, top -> right -> bottom -> left, then it fades -->
                    <Grid Style="{{StaticResource VCCC_Style_LoadChase}}" IsHitTestVisible="False" Margin="-2" ZPanel.ZIndex="4">
                        <local:FZMaterial Style="{{StaticResource VCCC_Style_LoadChaseTop}}" VerticalAlignment="Top" Height="2" Color="{COLOUR}" RenderTransformOrigin="0,0.5"><local:FZMaterial.RenderTransform><ScaleTransform ScaleX="0" ScaleY="1"/></local:FZMaterial.RenderTransform></local:FZMaterial>
                        <local:FZMaterial Style="{{StaticResource VCCC_Style_LoadChaseRight}}" HorizontalAlignment="Right" Width="2" Color="{COLOUR}" RenderTransformOrigin="0.5,0"><local:FZMaterial.RenderTransform><ScaleTransform ScaleX="1" ScaleY="0"/></local:FZMaterial.RenderTransform></local:FZMaterial>
                        <local:FZMaterial Style="{{StaticResource VCCC_Style_LoadChaseBottom}}" VerticalAlignment="Bottom" Height="2" Color="{COLOUR}" RenderTransformOrigin="1,0.5"><local:FZMaterial.RenderTransform><ScaleTransform ScaleX="0" ScaleY="1"/></local:FZMaterial.RenderTransform></local:FZMaterial>
                        <local:FZMaterial Style="{{StaticResource VCCC_Style_LoadChaseLeft}}" HorizontalAlignment="Left" Width="2" Color="{COLOUR}" RenderTransformOrigin="0.5,1"><local:FZMaterial.RenderTransform><ScaleTransform ScaleX="1" ScaleY="0"/></local:FZMaterial.RenderTransform></local:FZMaterial>
                    </Grid>
'''


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        sys.exit('make_v49n_minimap: already applied')
    for a, what in ((RES_ANCHOR, 'style anchor'), (FRAME_ANCHOR, 'corner bracket block')):
        if t.count(a) != 1:
            raise SystemExit(f'{what} found {t.count(a)} times')
    t = t.replace(RES_ANCHOR, STYLES + RES_ANCHOR)
    t = t.replace(FRAME_ANCHOR, FRAME_ANCHOR + CHASE)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: loading chase added ({LEG * 4:g} s lap, fades by {FADE_END:g} s)')


if __name__ == '__main__':
    main()
