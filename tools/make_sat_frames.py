"""GPS chip: one satellite slot the size of the 5G badge. On each refill (after every idle screen, and when you pull
away) it flips through five frames in place, near-white to full violet, each tumbled a bit further, and the violet one
stays, turning slowly. Our own drawing of a classic satellite: body, two grid solar panels, a small dish and an
antenna, all filled shapes in a Grid (no strokes, no Canvas). Replaces the dish row (make_sat_shared / set_sat_rest /
make_sat_dish / make_sat_dish2 / set_dish_sweep). Refuses to run twice.

python -I tools/make_sat_frames.py [zip ...]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402
import make_sat_sequence as seq  # noqa: E402
import make_sat_shared as shared  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'sat frames'
FRAMES = ['#FFF7F3FF', '#FFE2D3FF', '#FFCDB3FF', '#FFB892FF', '#FFA66BFF']    # near-white to the satellite violet
TUMBLE = [-80, -55, -30, -5, 20]
STEP = 0.2             # seconds per frame
SLOT = 15              # slot size in chip units (the 5G badge is 9 tall, ~15 wide)
SPIN = 12.0            # seconds per turn for the one that stays


def rect(x, y, w, h):
    return f'M {x:g},{y:g} L {x + w:g},{y:g} L {x + w:g},{y + h:g} L {x:g},{y + h:g} Z'


def satellite_paths():
    """drawn in a 20 x 20 box, axis horizontal (panels left and right)"""
    shapes = [rect(8, 6.6, 4, 6.8)]                                   # body
    for x0 in (1, 13):                                                # solar panels, 3 x 2 cells each
        for cx in range(3):
            for cy in range(2):
                shapes.append(rect(x0 + cx * 2.1, 7.4 + cy * 2.7, 1.6, 2.2))
    shapes += [rect(7, 9.6, 1, 0.8), rect(12, 9.6, 1, 0.8)]           # panel arms
    bowl = [(7.4, 4.3), (12.6, 4.3)] + [(12.6 - i * 0.65, 4.3 + 2.0 * (1 - ((12.6 - i * 0.65 - 10) / 2.6) ** 2)) for i in range(1, 8)]
    shapes.append('M ' + ' L '.join(f'{x:.2f},{y:.2f}' for x, y in bowl) + ' Z')   # dish on top
    shapes += [rect(9.6, 2.2, 0.8, 2.3), rect(9.1, 1.4, 1.8, 1.2)]   # feed
    shapes += [rect(9.6, 13.4, 0.8, 3.6), rect(9.2, 16.8, 1.6, 1.6)]  # antenna
    return shapes


def frame_xaml(k, ind):
    paths = ''.join(f'{ind}            <Path Data="{d}" Fill="{FRAMES[k]}" Width="20" Height="20" Stretch="None"/>\n' for d in satellite_paths())
    spin = ' Style="{StaticResource VCCC_Style_SatSpin}"' if k == len(FRAMES) - 1 else ''
    return (f'{ind}<Grid Style="{{StaticResource VCCC_Style_SatFrame{k}}}">\n'
            f'{ind}    <Grid Width="20" Height="20" RenderTransformOrigin="0.5,0.5"{spin}>\n'
            f'{ind}        <Grid.RenderTransform><RotateTransform Angle="0"/></Grid.RenderTransform>\n'
            f'{ind}        <Grid Width="20" Height="20" RenderTransformOrigin="0.5,0.5">\n'
            f'{ind}            <Grid.RenderTransform><RotateTransform Angle="{TUMBLE[k]}"/></Grid.RenderTransform>\n'
            + paths +
            f'{ind}        </Grid>\n'
            f'{ind}    </Grid>\n'
            f'{ind}</Grid>\n')


def slot(ind):
    return (f'{ind}<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Width="{SLOT}" Height="{SLOT}" Margin="0,0,-1,0" IsHitTestVisible="False"> <!-- {MARK}: one satellite, five frames, the violet one stays and turns -->\n'
            f'{ind}    <Grid.LayoutTransform><ScaleTransform ScaleX="{SLOT / 20:g}" ScaleY="{SLOT / 20:g}"/></Grid.LayoutTransform>\n'
            + ''.join(frame_xaml(k, ind + '    ') for k in range(len(FRAMES))) +
            f'{ind}</Grid>\n')


def styles(t):
    pairs, cycle = shared.screens(t)
    last = len(FRAMES) - 1
    out = ''
    for k in range(len(FRAMES)):
        on, off = STEP * k, STEP * (k + 1)
        if k < last:
            idle = [(0, 0)] + [p for s, e in pairs for p in ((s, 0), (e + on, 1), (e + off, 0))]
            go = [(0, 0), (0.1 + on, 1), (0.1 + off, 0)]
            base = 0
        else:
            idle = [(0, 1)] + [p for s, e in pairs for p in ((s, 0), (e + on, 1))]
            go = [(0, 0), (0.1 + on, 1)]
            base = 1
        out += shared.style(f'VCCC_Style_SatFrame{k}', base, idle, go, cycle, f'frame {k + 1}')
    out += (f'        <Style x:Key="VCCC_Style_SatSpin" TargetType="{{x:Type Grid}}"> <!-- {MARK}: slow turn -->\n'
            '            <Style.Triggers>\n'
            '                <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
            '                    <local:BeginUIStoryboard>\n'
            '                        <local:UIStoryboard RepeatBehavior="Forever">\n'
            '                            <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(RotateTransform.Angle)">\n'
            '                                <LinearDoubleKeyFrame KeyTime="0:0:0" Value="0"/>\n'
            f'                                <LinearDoubleKeyFrame KeyTime="0:0:{SPIN:04.1f}" Value="360"/>\n'
            '                            </DoubleAnimationUsingKeyFrames>\n'
            '                        </local:UIStoryboard>\n'
            '                    </local:BeginUIStoryboard>\n'
            '                </EventTrigger>\n'
            '            </Style.Triggers>\n'
            '        </Style>\n')
    return out


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    i = t.index('sat shared row: five satellites')
    s = t.rindex('<Grid', 0, i)
    ls = t.rindex('\n', 0, s) + 1
    e = seq.close_grid(t, s)
    ind = t[ls:s]
    t = t[:ls] + slot(ind).replace('\n', nl) + t[t.index('\n', e) + 1:]
    # the dish row's styles and presets go
    for pat in (r'<Style x:Key="VCCC_Style_SatRow\d?(Col|Vio|Dim)?".*?</Style>', r'<Style x:Key="VCCC_Style_(DishSweep|SatBlink)".*?</Style>'):
        t = re.sub(r'\r?\n *' + pat, '', t, flags=re.S)
    t = re.sub(r'\r?\n *<local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_Dish\w+"[^\n]*', '', t)
    anchor = '<!-- navi v4.1: satellite fills -->'
    assert t.count(anchor) == 1
    return t.replace(anchor, styles(t).replace('\n', nl) + '        ' + anchor)


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: one satellite slot, {len(FRAMES)} frames white to violet, the violet one turns every {SPIN:g} s')


if __name__ == '__main__':
    main()
