"""Minimap GPS chip: five little satellites in the chip's empty right end, tumbling a bit more each, light up one at a
time like an old LCD batch: red, yellow, yellow, yellow, green, then all five settle to violet. It plays when the
HUD loads, every time an idle screen ends (stopped copy of the chip, on the idle-screen schedule of
VCCC_Style_SigOnline), and when you start moving (moving copy). Replaces the orbit from make_sat_orbit.py.

python -I tools/make_sat_sequence.py [zip ...]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'sat sequence'
N = 5
STEP = 0.25            # one icon lights every quarter second
SETTLE = 1.6           # all violet after this
TUMBLE = [-30, 12, 54, 96, 138]
COLOURS = ['SatRed', 'SatYellow', 'SatYellow', 'SatYellow', 'SatGreen']
ICON_SCALE, ICON_GAP = 0.75, 13
ZONE = ICON_GAP * N + 2
ORBIT_START = '<Grid HorizontalAlignment="Right" Width="60" VerticalAlignment="Center"> <!-- sat orbit: wider right zone -->'


def kt(t):
    m, s = divmod(t, 60)
    return f'0:{int(m)}:{s:05.2f}'


def sig_schedule(t):
    """(screen start, screen end) pairs and the cycle length from VCCC_Style_SigOnline's opacity keys"""
    i = t.index('x:Key="VCCC_Style_SigOnline"')
    blk = t[i:t.index('</Style>', i)]
    keys = [(int(m) * 60 + float(s), float(v)) for m, s, v in
            re.findall(r'KeyTime="0:(\d+):([\d.]+)" Value="([\d.]+)"', blk)]
    pairs = [(a[0], b[0]) for a, b in zip(keys, keys[1:]) if a[1] == 0 and b[1] == 1]
    return pairs, keys[-1][0]


def frames(layer, k, plays, start_dark=None):
    """keyframes for one layer of icon k: plays = [(dark_from, refill_at)]"""
    out = []
    for dark, r in plays:
        out.append((dark, 0))
        if layer == 'col':
            out += [(r + STEP * (k + 1), 1), (r + SETTLE, 0)]
        else:
            out.append((r + SETTLE, 1))
    return out


def anim(fr, end=None):
    kf = ''.join(f'                                    <DiscreteDoubleKeyFrame KeyTime="{kt(a)}" Value="{v:g}"/>\n' for a, v in sorted(fr))
    if end is not None:
        kf += f'                                    <DiscreteDoubleKeyFrame KeyTime="{kt(end)}" Value="{sorted(fr)[-1][1]:g}"/>\n'
    return ('                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n' + kf +
            '                                </DoubleAnimationUsingKeyFrames>\n')


def styles(t):
    pairs, cycle = sig_schedule(t)
    out = []
    for k in range(N):
        for layer in ('col', 'vio'):
            key = f'VCCC_Style_SatSeq{k}{layer.title()}'
            base = '1' if layer == 'vio' else '0'
            boot = frames(layer, k, [(0, 0.5)])
            go = frames(layer, k, [(0, 0.1)])
            idle = frames(layer, k, [(0, 0.5)] + pairs)   # starts with the same refill as a HUD load
            prox = 'RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}'
            out.append(
                f'        <Style x:Key="{key}" TargetType="{{x:Type Grid}}"> <!-- {MARK}: icon {k + 1}, {layer} layer -->\n'
                f'            <Setter Property="Opacity" Value="{base}"/>\n'
                '            <Style.Triggers>\n'
                '                <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
                '                    <local:BeginUIStoryboard>\n'
                '                        <local:UIStoryboard>\n' + anim(boot) +
                '                        </local:UIStoryboard>\n'
                '                    </local:BeginUIStoryboard>\n'
                '                </EventTrigger>\n'
                f'                <DataTrigger Binding="{{Binding (local:BindingProxy.A), {prox}}}" Value="True">\n'
                '                    <DataTrigger.EnterActions>\n'
                f'                        <local:BeginUIStoryboard x:Name="{key}_Idle">\n'
                '                            <local:UIStoryboard RepeatBehavior="Forever">\n' + anim(idle, cycle) +
                '                            </local:UIStoryboard>\n'
                '                        </local:BeginUIStoryboard>\n'
                '                    </DataTrigger.EnterActions>\n'
                f'                    <DataTrigger.ExitActions><StopStoryboard BeginStoryboardName="{key}_Idle"/></DataTrigger.ExitActions>\n'
                '                </DataTrigger>\n'
                f'                <DataTrigger Binding="{{Binding (local:BindingProxy.A), {prox}}}" Value="False">\n'
                '                    <DataTrigger.EnterActions>\n'
                f'                        <local:BeginUIStoryboard x:Name="{key}_Go">\n'
                '                            <local:UIStoryboard>\n' + anim(go) +
                '                            </local:UIStoryboard>\n'
                '                        </local:BeginUIStoryboard>\n'
                '                    </DataTrigger.EnterActions>\n'
                f'                    <DataTrigger.ExitActions><StopStoryboard BeginStoryboardName="{key}_Go"/></DataTrigger.ExitActions>\n'
                '                </DataTrigger>\n'
                '            </Style.Triggers>\n'
                '        </Style>\n')
    out.append('        <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_SatGreen" CornerRadius="0,0,0,0" GradientAngle="90" GradientColorA="#FFFFFFFF" GradientColorB="#FF3BE07A"/>\n')
    return ''.join(out)


def sat(preset, ind):
    p = f'Preset="{{StaticResource VCCC_Preset_{preset}}}"'
    return (f'{ind}<local:FZMaterial {p} HorizontalAlignment="Left" VerticalAlignment="Center" Width="5" Height="5"/>\n'
            f'{ind}<local:FZMaterial {p} HorizontalAlignment="Left" VerticalAlignment="Center" Width="2" Height="1" Margin="5,0,0,0"/>\n'
            f'{ind}<local:FZMaterial {p} HorizontalAlignment="Center" VerticalAlignment="Center" Width="4" Height="6"/>\n'
            f'{ind}<local:FZMaterial {p} HorizontalAlignment="Center" VerticalAlignment="Top" Width="2" Height="2"/>\n'
            f'{ind}<local:FZMaterial {p} HorizontalAlignment="Right" VerticalAlignment="Center" Width="2" Height="1" Margin="0,0,5,0"/>\n'
            f'{ind}<local:FZMaterial {p} HorizontalAlignment="Right" VerticalAlignment="Center" Width="5" Height="5"/>\n')


def zone():
    I = ' ' * 40
    icons = ''
    for k in range(N):
        icons += (f'{I}    <Grid Width="16" Height="12" HorizontalAlignment="Left" VerticalAlignment="Center" Margin="{k * ICON_GAP / ICON_SCALE:g},0,0,0" RenderTransformOrigin="0.5,0.5">\n'
                  f'{I}        <Grid.RenderTransform><RotateTransform Angle="{TUMBLE[k]}"/></Grid.RenderTransform>\n'
                  f'{I}        <Grid Opacity="0.18">\n' + sat('SatViolet', I + '            ') + f'{I}        </Grid>\n'
                  f'{I}        <Grid Style="{{StaticResource VCCC_Style_SatSeq{k}Col}}">\n' + sat(COLOURS[k], I + '            ') + f'{I}        </Grid>\n'
                  f'{I}        <Grid Style="{{StaticResource VCCC_Style_SatSeq{k}Vio}}">\n' + sat('SatViolet', I + '            ') + f'{I}        </Grid>\n'
                  f'{I}    </Grid>\n')
    return (f'<Grid HorizontalAlignment="Right" Width="{ZONE}" VerticalAlignment="Center"> <!-- {MARK}: five satellites, lit one at a time -->\n'
            f'{I}<Grid HorizontalAlignment="Left" VerticalAlignment="Center">\n'
            f'{I}    <Grid.LayoutTransform><ScaleTransform ScaleX="{ICON_SCALE}" ScaleY="{ICON_SCALE}"/></Grid.LayoutTransform>\n'
            + icons + f'{I}</Grid>\n{" " * 36}</Grid>')


def close_grid(t, start):
    depth = 0
    for m in re.finditer(r'<Grid(?=[\s>/])[^>]*?(/?)>|</Grid>', t[start:]):
        if m.group(0).startswith('</'):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(1):
            depth += 1
    raise SystemExit('unclosed Grid')


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    n = t.count(ORBIT_START)
    if n != 3:
        raise SystemExit(f'expected the 3 orbit blocks from make_sat_orbit.py, found {n}')
    while ORBIT_START in t:
        s = t.index(ORBIT_START)
        t = t[:s] + zone() + t[close_grid(t, s):]
    # the orbit's own style and presets go
    t = re.sub(r'\n *<Style x:Key="VCCC_Style_SatOrbit".*?</Style>', '', t, count=1, flags=re.S)
    t = re.sub(r'\n *<local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_OrbitRing"[^\n]*', '', t, count=1)
    t = re.sub(r'\n *<local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_OrbitGlobe"[^\n]*', '', t, count=1)
    anchor = '<!-- navi v4.1: satellite fills -->'
    assert t.count(anchor) == 1
    t = t.replace(anchor, styles(t) + '        ' + anchor)
    return t


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: satellite sequence in the 3 GPS ACTiVE chips')


if __name__ == '__main__':
    main()
