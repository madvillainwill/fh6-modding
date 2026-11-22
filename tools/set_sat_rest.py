"""GPS chip satellites at rest: after the refill sequence settles violet, the first four fade out and only the last,
solid violet one stays, blinking slowly. The faint outlines only show while a refill runs. Run after
make_sat_shared.py. Refuses to run twice.

python -I tools/set_sat_rest.py [zip ...]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'sat rest'
FADE = 0.6             # the four go this long after the row settles violet
BLINK = 2.4            # slow blink period of the one that stays


def secs(kt):
    h, m, s = kt.split(':')
    return int(h) * 3600 + int(m) * 60 + float(s)


def fmt(t):
    m, s = divmod(t, 60)
    return f'0:{int(m)}:{s:05.2f}'


def rekey(anim_body, fn):
    keys = [(secs(k), float(v)) for k, v in re.findall(r'KeyTime="([\d:.]+)" Value="([\d.]+)"', anim_body)]
    new = sorted(fn(keys))
    ind = re.search(r'\n([ \t]*)<DiscreteDoubleKeyFrame', anim_body).group(1)
    return ''.join(f'\n{ind}<DiscreteDoubleKeyFrame KeyTime="{fmt(a)}" Value="{v:g}"/>' for a, v in new) + '\n' + ind[:-4]


def edit_style(t, key, base, fn):
    i = t.index(f'x:Key="{key}"')
    e = t.index('</Style>', i)
    blk = t[i:e]
    blk = re.sub(r'(<Setter Property="Opacity" Value=")[\d.]+(")', rf'\g<1>{base}\g<2>', blk, count=1)
    blk = re.sub(r'(<DoubleAnimationUsingKeyFrames Storyboard\.TargetProperty="Opacity">)(.*?)(</DoubleAnimationUsingKeyFrames>)',
                 lambda m: m.group(1) + rekey(m.group(2), fn) + m.group(3), blk, flags=re.S)
    return t[:i] + blk + t[e:]


def fade_after_settle(keys):
    end = keys[-1][0]
    out = []
    for a, v in keys:
        if a == 0:
            v = 0
        out.append((a, v))
        if v == 1 and a < end:
            out.append((a + FADE, 0))
    out[-1] = (out[-1][0], 0) if out[-1][0] == end else out[-1]
    return out


def dim_only_during_refill(keys):
    # original: 0.18 at rest, 0 during each screen, back to 0.18 at the screen's end -> now off at rest, on from the
    # screen's end until the row has settled and the four faded
    out = []
    for a, v in keys:
        if a == 0:
            out.append((0, 0))
        elif v == 0:
            out.append((a, 0))
        else:
            out += [(a, v), (a + 1.6 + FADE, 0)]
    return out


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    for k in range(4):
        t = edit_style(t, f'VCCC_Style_SatRow{k}Vio', 0, fade_after_settle)
    t = edit_style(t, 'VCCC_Style_SatRowDim', 0, dim_only_during_refill)
    blink = (f'        <Style x:Key="VCCC_Style_SatBlink" TargetType="{{x:Type Grid}}"> <!-- {MARK}: the satellite that stays, blinking slowly -->\n'
             '            <Style.Triggers>\n'
             '                <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
             '                    <local:BeginUIStoryboard>\n'
             '                        <local:UIStoryboard RepeatBehavior="Forever">\n'
             '                            <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n'
             '                                <LinearDoubleKeyFrame KeyTime="0:0:0" Value="1"/>\n'
             f'                                <LinearDoubleKeyFrame KeyTime="{fmt(BLINK / 2)}" Value="0.3"/>\n'
             f'                                <LinearDoubleKeyFrame KeyTime="{fmt(BLINK)}" Value="1"/>\n'
             '                            </DoubleAnimationUsingKeyFrames>\n'
             '                        </local:UIStoryboard>\n'
             '                    </local:BeginUIStoryboard>\n'
             '                </EventTrigger>\n'
             '            </Style.Triggers>\n'
             '        </Style>\n')
    anchor = '<!-- navi v4.1: satellite fills -->'
    assert t.count(anchor) == 1
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace(anchor, blink.replace('\n', nl) + '        ' + anchor)
    last = 'RenderTransformOrigin="0.5,0.5" Opacity="1">'
    i = t.index('sat shared row: five satellites')
    j = t.index(last, i)
    t = t[:j] + 'RenderTransformOrigin="0.5,0.5" Opacity="1" Style="{StaticResource VCCC_Style_SatBlink}">' + t[j + len(last):]
    return t


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: one violet satellite left at rest, blinking every {BLINK:g} s')


if __name__ == '__main__':
    main()
