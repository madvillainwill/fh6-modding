"""GPS chip dishes: the row sits level (no wobble), and the violet dish that stays at rest sweeps its bowl slowly back
and forth like it's scanning for signal, instead of blinking. Run after make_sat_dish2.py. Refuses to run twice.

python -I tools/set_dish_sweep.py [zip ...]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402
import make_sat_sequence as seq  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'dish sweep'
BASE, SWING, PERIOD = -35, 25, 6.0


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    i = t.index('sat shared row: five satellites')
    s = t.rindex('<Grid', 0, i)
    e = seq.close_grid(t, s)
    row = t[s:e]
    # icon wrappers level
    wrap = re.compile(r'(<Grid Width="16" Height="12" HorizontalAlignment="Left" VerticalAlignment="Center" Margin="[\d.]+,0,0,0" RenderTransformOrigin="0\.5,0\.5"[^>]*>\r?\n[ \t]*<Grid\.RenderTransform><RotateTransform Angle=")-?\d+("/>)')
    row, n = wrap.subn(r'\g<1>0\g<2>', row)
    if n != 5:
        raise SystemExit(f'expected 5 icon wrappers, found {n}')
    # the last icon: no blink, its bowls sweep
    blink = ' Style="{StaticResource VCCC_Style_SatBlink}"'
    if row.count(blink) != 1:
        raise SystemExit('resting dish not found')
    b = row.index(blink)
    row = row[:b] + row[b + len(blink):]
    last_start = row.rindex('<Grid Width="16" Height="12" HorizontalAlignment="Left" VerticalAlignment="Center"', 0, b + 10)
    last_end = seq.close_grid(row, last_start)
    last = row[last_start:last_end]
    bowl = '<Grid Width="16" Height="12" HorizontalAlignment="Left" VerticalAlignment="Top" RenderTransformOrigin="0.5,0.7">'
    if last.count(bowl) != 3:
        raise SystemExit(f'expected 3 bowls in the resting dish, found {last.count(bowl)}')
    last = last.replace(bowl, bowl[:-1] + ' Style="{StaticResource VCCC_Style_DishSweep}">')
    row = row[:last_start] + last + row[last_end:]
    t = t[:s] + row + t[e:]
    q = PERIOD / 4
    style = (f'        <Style x:Key="VCCC_Style_DishSweep" TargetType="{{x:Type Grid}}"> <!-- {MARK}: scanning for signal -->\n'
             '            <Style.Triggers>\n'
             '                <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
             '                    <local:BeginUIStoryboard>\n'
             '                        <local:UIStoryboard RepeatBehavior="Forever">\n'
             '                            <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(RotateTransform.Angle)">\n'
             f'                                <LinearDoubleKeyFrame KeyTime="0:0:0" Value="{BASE}"/>\n'
             f'                                <LinearDoubleKeyFrame KeyTime="0:0:{q:04.1f}" Value="{BASE - SWING}"/>\n'
             f'                                <LinearDoubleKeyFrame KeyTime="0:0:{2 * q:04.1f}" Value="{BASE}"/>\n'
             f'                                <LinearDoubleKeyFrame KeyTime="0:0:{3 * q:04.1f}" Value="{BASE + SWING}"/>\n'
             f'                                <LinearDoubleKeyFrame KeyTime="0:0:{4 * q:04.1f}" Value="{BASE}"/>\n'
             '                            </DoubleAnimationUsingKeyFrames>\n'
             '                        </local:UIStoryboard>\n'
             '                    </local:BeginUIStoryboard>\n'
             '                </EventTrigger>\n'
             '            </Style.Triggers>\n'
             '        </Style>\n')
    anchor = '<!-- navi v4.1: satellite fills -->'
    assert t.count(anchor) == 1
    return t.replace(anchor, style.replace('\n', nl) + '        ' + anchor)


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: dishes level, the resting one sweeps +-{SWING} every {PERIOD:g} s')


if __name__ == '__main__':
    main()
