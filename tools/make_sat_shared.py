"""Minimap GPS chip: the five-satellite sequence moves into one shared row that's always visible.

It used to sit inside three copies of the chip (stopped / hold / moving) that swap visibility, and triggers in a
copy that has just been switched on never fired in game, so the satellites never animated. Now one row sits on top
of all copies, in the chip's own always-visible grid (VCCC_Status):
- after every idle screen (all of them, from VCCC_Style_SigDrop's schedule) it drops dark and refills:
  red, yellow, yellow, yellow, green, then all violet
- when you pull away from a stop it refills once
- no replay on a HUD reload (unpause / telemetry)
- during an idle screen the row goes dark, so the offline copy's flashing red satellite shows on its own

Run after make_sat_sequence.py and set_quiet_boot.py. Refuses to run twice.

python -I tools/make_sat_shared.py [zip ...]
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
MARK = 'sat shared row'
OLD_ZONE = '<!-- sat sequence: five satellites, lit one at a time -->'
OPACITY = [0.25, 0.44, 0.63, 0.81, 1.0]   # each satellite a bit more solid than the one before
PROX = 'RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}'


def secs(kt):
    h, m, s = kt.split(':')
    return int(h) * 3600 + int(m) * 60 + float(s)


def fmt(t):
    m, s = divmod(t, 60)
    return f'0:{int(m)}:{s:05.2f}'


def screens(t):
    i = t.index('x:Key="VCCC_Style_SigDrop"')
    blk = t[i:t.index('</Style>', i)]
    keys = [(secs(k), float(v)) for k, v in re.findall(r'KeyTime="([\d:.]+)" Value="([\d.]+)"', blk)]
    pairs, start = [], None
    for a, b in zip(keys, keys[1:]):
        if a[1] == 1 and b[1] < 1:
            start = b[0]
        elif a[1] < 1 and b[1] == 1 and start is not None:
            pairs.append((start, b[0]))
            start = None
    return pairs, keys[-1][0]


def anim(fr, end):
    fr = sorted(fr)
    kf = ''.join(f'                                    <DiscreteDoubleKeyFrame KeyTime="{fmt(a)}" Value="{v:g}"/>\n' for a, v in fr)
    kf += f'                                    <DiscreteDoubleKeyFrame KeyTime="{fmt(end)}" Value="{fr[-1][1]:g}"/>\n'
    return ('                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n' + kf +
            '                                </DoubleAnimationUsingKeyFrames>\n')


def style(key, base, idle, go, cycle, note):
    s = (f'        <Style x:Key="{key}" TargetType="{{x:Type Grid}}"> <!-- {MARK}: {note} -->\n'
         f'            <Setter Property="Opacity" Value="{base:g}"/>\n'
         '            <Style.Triggers>\n'
         f'                <DataTrigger Binding="{{Binding (local:BindingProxy.A), {PROX}}}" Value="True">\n'
         '                    <DataTrigger.EnterActions>\n'
         f'                        <local:BeginUIStoryboard x:Name="{key}_Idle">\n'
         '                            <local:UIStoryboard RepeatBehavior="Forever">\n' + anim(idle, cycle) +
         '                            </local:UIStoryboard>\n'
         '                        </local:BeginUIStoryboard>\n'
         '                    </DataTrigger.EnterActions>\n'
         f'                    <DataTrigger.ExitActions><StopStoryboard BeginStoryboardName="{key}_Idle"/></DataTrigger.ExitActions>\n'
         '                </DataTrigger>\n')
    if go:
        s += (f'                <DataTrigger Binding="{{Binding (local:BindingProxy.A), {PROX}}}" Value="False">\n'
              '                    <DataTrigger.EnterActions>\n'
              f'                        <local:BeginUIStoryboard x:Name="{key}_Go">\n'
              '                            <local:UIStoryboard>\n' + anim(go, go[-1][0] + 0.01) +
              '                            </local:UIStoryboard>\n'
              '                        </local:BeginUIStoryboard>\n'
              '                    </DataTrigger.EnterActions>\n'
              f'                    <DataTrigger.ExitActions><StopStoryboard BeginStoryboardName="{key}_Go"/></DataTrigger.ExitActions>\n'
              '                </DataTrigger>\n')
    return s + '            </Style.Triggers>\n        </Style>\n'


def styles(t):
    pairs, cycle = screens(t)
    out = ''
    for k in range(seq.N):
        lit = seq.STEP * (k + 1)
        col_idle, vio_idle = [(0, 0)], [(0, 1)]
        for s, e in pairs:
            col_idle += [(s, 0), (e + lit, 1), (e + seq.SETTLE, 0)]
            vio_idle += [(s, 0), (e + seq.SETTLE, 1)]
        col_go = [(0, 0), (0.1 + lit, 1), (0.1 + seq.SETTLE, 0)]
        vio_go = [(0, 0), (0.1 + seq.SETTLE, 1)]
        out += style(f'VCCC_Style_SatRow{k}Col', 0, col_idle, col_go, cycle, f'icon {k + 1}, colour')
        out += style(f'VCCC_Style_SatRow{k}Vio', 1, vio_idle, vio_go, cycle, f'icon {k + 1}, violet')
    dim = [(0, 0.18)]
    for s, e in pairs:
        dim += [(s, 0), (e, 0.18)]
    out += style('VCCC_Style_SatRowDim', 0.18, dim, None, cycle, 'faint outlines, hidden during idle screens')
    return out


def row():
    I = ' ' * 28
    icons = ''
    for k in range(seq.N):
        icons += (f'{I}    <Grid Width="16" Height="12" HorizontalAlignment="Left" VerticalAlignment="Center" Margin="{k * seq.ICON_GAP / seq.ICON_SCALE:g},0,0,0" RenderTransformOrigin="0.5,0.5" Opacity="{OPACITY[k]:g}">\n'
                  f'{I}        <Grid.RenderTransform><RotateTransform Angle="{seq.TUMBLE[k]}"/></Grid.RenderTransform>\n'
                  f'{I}        <Grid Style="{{StaticResource VCCC_Style_SatRowDim}}">\n' + seq.sat('SatViolet', I + '            ') + f'{I}        </Grid>\n'
                  f'{I}        <Grid Style="{{StaticResource VCCC_Style_SatRow{k}Col}}">\n' + seq.sat(seq.COLOURS[k], I + '            ') + f'{I}        </Grid>\n'
                  f'{I}        <Grid Style="{{StaticResource VCCC_Style_SatRow{k}Vio}}">\n' + seq.sat('SatViolet', I + '            ') + f'{I}        </Grid>\n'
                  f'{I}    </Grid>\n')
    return (f'{I}<Grid HorizontalAlignment="Right" Width="{seq.ZONE}" VerticalAlignment="Center" IsHitTestVisible="False"> <!-- {MARK}: five satellites, on top of every chip copy -->\n'
            f'{I}    <Grid HorizontalAlignment="Left" VerticalAlignment="Center">\n'
            f'{I}    <Grid.LayoutTransform><ScaleTransform ScaleX="{seq.ICON_SCALE}" ScaleY="{seq.ICON_SCALE}"/></Grid.LayoutTransform>\n'
            + icons + f'{I}    </Grid>\n{I}</Grid>\n')


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    n = t.count(OLD_ZONE)
    if n != 3:
        raise SystemExit(f'expected the 3 per-copy satellite rows from make_sat_sequence.py, found {n}')
    while OLD_ZONE in t:
        z = t.index(OLD_ZONE)
        s = t.rindex('<Grid', 0, z)
        ls = t.rindex('\n', 0, s) + 1
        e = seq.close_grid(t, s)
        le = t.index('\n', e) + 1 if t[e:e + 2] in ('\r\n', '\n') or t[e:e + 1] == '\n' else e
        t = t[:ls] + t[le:]
    t = re.sub(r'\n *<Style x:Key="VCCC_Style_SatSeq\d(Col|Vio)".*?</Style>', '', t, flags=re.S)
    st = t.index('x:Name="VCCC_Status"')
    s = t.rindex('<Grid', 0, st)
    e = seq.close_grid(t, s)
    close = t.rindex('</Grid>', s, e)
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t[:close] + row().replace('\n', nl) + ' ' * 24 + t[close:]
    anchor = '<!-- navi v4.1: satellite fills -->'
    assert t.count(anchor) == 1
    t = t.replace(anchor, styles(t).replace('\n', nl) + '        ' + anchor)
    return t


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: one shared satellite row on the GPS chip')


if __name__ == '__main__':
    main()
