"""v4.4 on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

A fake trail behind your arrow. The minimap keeps you at a fixed spot (centre, PositionInViewportY -0.5 = 3/4 of the
way down, 495 of 660) and turns the map with your heading, so "behind you" is always straight down: four short violet
segments under the arrow, each thinner and fainter than the one above, fade in once you've been moving for a moment
and fade out when you stop (the same parked/moving signal the boot and idle screens use). It can't bend through
corners - the game keeps no position history for the map - but at speed it reads like an afterimage.

python -I tools/make_navi_v44.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'navi v4.4'
TOP = 515            # just under the arrow's tail (arrow centre 495, ~20 down to the tail)
SEGS = [(5, 22, 0.55), (4, 22, 0.36), (3, 22, 0.2), (2, 22, 0.09)]   # width, height, opacity
VIOLET = '#FFA66BFF'
I = '            '


def once(t, a, b, what):
    if t.count(a) != 1:
        raise SystemExit(f'{what}: found {t.count(a)}')
    return t.replace(a, b)


STYLE = (f'{I}<!-- {MARK}: trail fades in while you move, out when you stop -->\n'
         f'{I}<Style x:Key="VCCC_Style_Trail" TargetType="{{x:Type StackPanel}}">\n'
         f'{I}    <Setter Property="Opacity" Value="0"/>\n'
         f'{I}    <Style.Triggers>\n'
         f'{I}        <DataTrigger Binding="{{Binding (local:BindingProxy.A), RelativeSource={{RelativeSource AncestorType=local:HUDAnnaControl}}}}" Value="False">\n'
         f'{I}            <DataTrigger.EnterActions>\n'
         f'{I}                <local:BeginUIStoryboard x:Name="VCCC_Style_Trail_In">\n'
         f'{I}                    <local:UIStoryboard>\n'
         f'{I}                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n'
         f'{I}                            <DiscreteDoubleKeyFrame KeyTime="0:0:0.00" Value="0"/>\n'
         f'{I}                            <DiscreteDoubleKeyFrame KeyTime="0:0:0.40" Value="0"/>\n'
         f'{I}                            <LinearDoubleKeyFrame KeyTime="0:0:0.90" Value="1"/>\n'
         f'{I}                        </DoubleAnimationUsingKeyFrames>\n'
         f'{I}                    </local:UIStoryboard>\n'
         f'{I}                </local:BeginUIStoryboard>\n'
         f'{I}            </DataTrigger.EnterActions>\n'
         f'{I}            <DataTrigger.ExitActions>\n'
         f'{I}                <StopStoryboard BeginStoryboardName="VCCC_Style_Trail_In"/>\n'
         f'{I}            </DataTrigger.ExitActions>\n'
         f'{I}        </DataTrigger>\n'
         f'{I}    </Style.Triggers>\n'
         f'{I}</Style>\n')


def hud(t):
    if MARK in t:
        sys.exit('make_navi_v44: already applied')
    anchor = f'{I}<Style x:Key="VCCC_Style_BottomButtons"'
    t = once(t, anchor, STYLE + anchor, 'style anchor')
    ind = '                '
    segs = ''.join(f'{ind}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Width="{w}" Height="{h}" Color="{VIOLET}" Opacity="{o:g}" HorizontalAlignment="Center"/>\n'
                   for w, h, o in SEGS)
    trail = (f'{ind}<!-- {MARK}: fake trail straight down behind your arrow (the map turns, you don\'t) -->\n'
             f'{ind}<StackPanel Style="{{StaticResource VCCC_Style_Trail}}" Grid.Column="0" Grid.Row="1" HorizontalAlignment="Center" VerticalAlignment="Top" '
             f'Margin="0,{TOP},0,0" IsHitTestVisible="False">\n' + segs + f'{ind}</StackPanel>\n\n')
    anchor = '                <Grid x:Name="VCCC_Status"'
    t = once(t, anchor, trail + anchor, 'trail anchor')
    return t


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(HUD)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    out = hud(t.replace('\r\n', '\n'))
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print('navi v4.4 applied: trail behind your arrow')


if __name__ == '__main__':
    main()
