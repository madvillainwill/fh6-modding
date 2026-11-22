"""GPS chip satellite, round two: the frame flip also plays when the HUD loads and each time you stop (not only after
idle screens and when you pull away), and the violet one turns on its own upright axis (narrows to edge-on, flips,
comes back round) instead of spinning flat. Run after make_sat_frames.py. Refuses to run twice.

python -I tools/set_sat_frames2.py [zip ...]
"""
import math
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402
import make_sat_frames as fr  # noqa: E402
import make_sat_shared as shared  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'sat frames 2'
START = 0.3            # first flip this long after the HUD loads / you stop
TURN = 5.0             # seconds per turn round the upright axis


def styles(t):
    pairs, cycle = shared.screens(t)
    last = len(fr.FRAMES) - 1
    out = ''
    for k in range(len(fr.FRAMES)):
        on, off = fr.STEP * k, fr.STEP * (k + 1)
        starts = [(0, START)] + pairs                      # (dark from, flip at): the opening flip, then one per idle screen
        if k < last:
            idle = [p for s, e in starts for p in ((s, 0), (e + on, 1), (e + off, 0))]
            go = [(0, 0), (0.1 + on, 1), (0.1 + off, 0)]
        else:
            idle = [p for s, e in starts for p in ((s, 0), (e + on, 1))]
            go = [(0, 0), (0.1 + on, 1)]
        out += shared.style(f'VCCC_Style_SatFrame{k}', 1 if k == last else 0, idle, go, cycle, f'frame {k + 1} ({MARK})')
    keys = ''.join(f'                                <LinearDoubleKeyFrame KeyTime="0:0:{TURN * i / 16:05.2f}" Value="{math.cos(2 * math.pi * i / 16):.3f}"/>\n' for i in range(17))
    out += (f'        <Style x:Key="VCCC_Style_SatSpin" TargetType="{{x:Type Grid}}"> <!-- {MARK}: turns on its upright axis -->\n'
            '            <Style.Triggers>\n'
            '                <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
            '                    <local:BeginUIStoryboard>\n'
            '                        <local:UIStoryboard RepeatBehavior="Forever">\n'
            '                            <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(ScaleTransform.ScaleX)">\n'
            + keys +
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
    n0 = len(re.findall(r'<Style x:Key="VCCC_Style_SatFrame\d"', t)) + len(re.findall(r'<Style x:Key="VCCC_Style_SatSpin"', t))
    if n0 != len(fr.FRAMES) + 1:
        raise SystemExit(f'expected the satellite frame styles from make_sat_frames.py, found {n0}')
    t = re.sub(r'\r?\n *<Style x:Key="VCCC_Style_(SatFrame\d|SatSpin)".*?</Style>', '', t, flags=re.S)
    spin = re.compile(r'(Style="\{StaticResource VCCC_Style_SatSpin\}">\r?\n[ \t]*<Grid\.RenderTransform>)<RotateTransform Angle="0"/>(</Grid\.RenderTransform>)')
    t, n = spin.subn(r'\g<1><ScaleTransform/>\g<2>', t)
    if n != 1:
        raise SystemExit(f'turning satellite not found ({n})')
    anchor = '<!-- navi v4.1: satellite fills -->'
    assert t.count(anchor) == 1
    return t.replace(anchor, styles(t).replace('\n', nl) + '        ' + anchor)


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: satellite flips on load / stop too, turns on its axis every {TURN:g} s')


if __name__ == '__main__':
    main()
