"""Navi chips, v4.1 (staged VCCC-Minimap UI.zip or a zip passed in). Refuses to run twice.

- GPS chip: a little satellite at its right end (panels + body, tilted), white -> violet gradient.
- Both chips share one right-hand zone (38 wide), so the satellite and the 5G end on the same edge and the text
  starts at the same spot in both.
- During every idle screen (SIGNAL RECALIBRATING) the signal "drops": GPS SIGNAL FOUND becomes OFFLINE in red with a
  red satellite, and the COMMS bars + 5G fade right down. Same windows as the idle screen (read from
  VCCC_Style_Recal), started and stopped by the same parked signal, so the two always line up.

python -I tools/make_navi_v41.py [zip]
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
MARK = 'navi v4.1'
RED = '#FFFF2A2A'
I = '            '


def close_tag(t, start, tag):
    depth = 0
    for m in re.finditer(r'<' + tag + r'(?=[\s/>])[^>]*?(/?)>|</' + tag + r'>', t[start:]):
        if m.group(0).startswith('</'):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(1):
            depth += 1
    raise SystemExit(f'unclosed {tag}')


def once(t, a, b, what):
    if t.count(a) != 1:
        raise SystemExit(f'{what}: found {t.count(a)}')
    return t.replace(a, b)


def kt_parse(s):
    h, m, sec = s.split(':')
    return int(h) * 3600 + int(m) * 60 + float(sec)


def kt_fmt(x):
    m, s = divmod(round(x, 2), 60)
    return f'0:{int(m)}:{s:05.2f}'


def idle_windows(t):
    s = re.search(r'<Style x:Key="VCCC_Style_Recal".*?</Style>', t, re.S).group(0)
    kf = [(kt_parse(a), float(v)) for a, v in re.findall(r'KeyTime="([^"]+)" Value="([^"]+)"', s)]
    wins, start = [], None
    for x, v in kf:
        if start is None and v > 0:
            start = x
        elif start is not None and v == 0:
            wins.append((start, x))
            start = None
    if len(wins) != 16:
        raise SystemExit(f'idle windows: {len(wins)}')
    return wins, kf[-1][0]


def sched_style(key, target, wins, end, base, during, note):
    kf = [(0.0, base)]
    for s, e in wins:
        kf += [(s, during), (e, base)]
    kf.append((end, base))
    body = ''.join(f'{I}                                <DiscreteDoubleKeyFrame KeyTime="{kt_fmt(x)}" Value="{v:g}"/>\n' for x, v in kf)
    setter = f'{I}    <Setter Property="Opacity" Value="{base:g}"/>\n'
    return (f'{I}<!-- {MARK}: {note} -->\n'
            f'{I}<Style x:Key="{key}" TargetType="{{x:Type {target}}}">\n' + setter +
            f'{I}    <Style.Triggers>\n'
            f'{I}        <DataTrigger Binding="{{Binding (local:BindingProxy.A), RelativeSource={{RelativeSource AncestorType=local:HUDAnnaControl}}}}" Value="True">\n'
            f'{I}            <DataTrigger.EnterActions>\n'
            f'{I}                <local:BeginUIStoryboard x:Name="{key}_Run">\n'
            f'{I}                    <local:UIStoryboard RepeatBehavior="Forever">\n'
            f'{I}                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n' + body +
            f'{I}                        </DoubleAnimationUsingKeyFrames>\n'
            f'{I}                    </local:UIStoryboard>\n'
            f'{I}                </local:BeginUIStoryboard>\n'
            f'{I}            </DataTrigger.EnterActions>\n'
            f'{I}            <DataTrigger.ExitActions>\n'
            f'{I}                <StopStoryboard BeginStoryboardName="{key}_Run"/>\n'
            f'{I}            </DataTrigger.ExitActions>\n'
            f'{I}        </DataTrigger>\n'
            f'{I}    </Style.Triggers>\n'
            f'{I}</Style>\n')


def satellite(preset, ind, style):
    """16 x 12 icon: two panels with struts and a body with a small dish, tilted -30 degrees"""
    p = f'Preset="{{StaticResource {preset}}}"'
    return (f'{ind}<Grid Width="16" Height="12" Style="{{StaticResource {style}}}" RenderTransformOrigin="0.5,0.5">\n'
            f'{ind}    <Grid.RenderTransform><RotateTransform Angle="-30"/></Grid.RenderTransform>\n'
            f'{ind}    <local:FZMaterial {p} HorizontalAlignment="Left" VerticalAlignment="Center" Width="5" Height="5"/>\n'
            f'{ind}    <local:FZMaterial {p} HorizontalAlignment="Left" VerticalAlignment="Center" Width="2" Height="1" Margin="5,0,0,0"/>\n'
            f'{ind}    <local:FZMaterial {p} HorizontalAlignment="Center" VerticalAlignment="Center" Width="4" Height="6"/>\n'
            f'{ind}    <local:FZMaterial {p} HorizontalAlignment="Center" VerticalAlignment="Top" Width="2" Height="2" Margin="0,0,0,0"/>\n'
            f'{ind}    <local:FZMaterial {p} HorizontalAlignment="Right" VerticalAlignment="Center" Width="2" Height="1" Margin="0,0,5,0"/>\n'
            f'{ind}    <local:FZMaterial {p} HorizontalAlignment="Right" VerticalAlignment="Center" Width="5" Height="5"/>\n'
            f'{ind}</Grid>\n')


def hud(t, ver, old):
    if MARK in t:
        sys.exit('make_navi_v41: already applied')
    wins, end = idle_windows(t)
    presets = (f'{I}<!-- {MARK}: satellite fills -->\n'
               f'{I}<local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_SatViolet" CornerRadius="0,0,0,0" GradientAngle="90" GradientColorA="#FFFFFFFF" GradientColorB="#FFA66BFF"/>\n'
               f'{I}<local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_SatRed" CornerRadius="0,0,0,0" GradientAngle="90" GradientColorA="#FFFF7070" GradientColorB="{RED}"/>\n')
    styles = (sched_style('VCCC_Style_SigOnline', 'FrameworkElement', wins, end, 1, 0, 'online pieces step aside during each idle screen')
              + sched_style('VCCC_Style_SigOffline', 'FrameworkElement', wins, end, 0, 1, 'OFFLINE (red) shows during each idle screen')
              + sched_style('VCCC_Style_SigDrop', 'FrameworkElement', wins, end, 1, 0.12, 'COMMS bars + 5G drop out during each idle screen'))
    anchor = f'{I}<Style x:Key="VCCC_Style_BottomButtons"'
    t = once(t, anchor, presets + styles + anchor, 'style anchor')
    # GPS chip: text pair + satellite pair
    st = t.index('<Grid x:Name="VCCC_Status"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    m = re.search(r'(\s*)<local:FZTextBlock Text="GPS SIGNAL FOUND"([^\n]*)/>', chip)
    if not m:
        raise SystemExit('gps text')
    ind = m.group(1).lstrip('\n')
    attrs = m.group(2)
    on = f'<local:FZTextBlock Text="GPS SIGNAL FOUND"{attrs} Style="{{StaticResource VCCC_Style_SigOnline}}"/>'
    off = (f'<local:FZTextBlock Text="OFFLINE"{attrs.replace(" Color=\"#FFFFFFFF\"", f" Color=\"{RED}\"")} '
           f'Style="{{StaticResource VCCC_Style_SigOffline}}"/>')
    chip = chip[:m.start()] + f'\n{ind}{on}\n{ind}{off}' + chip[m.end():]
    sp_close = chip.rindex('</StackPanel>')
    sp_close = chip.index('\n', sp_close) + 1
    z = '                    '
    zone = (f'{z}<Grid HorizontalAlignment="Right" Width="38" VerticalAlignment="Center"> <!-- {MARK}: right zone, same as COMMS -->\n'
            f'{z}    <Grid HorizontalAlignment="Right" VerticalAlignment="Center">\n'
            + satellite('VCCC_Preset_SatViolet', z + '        ', 'VCCC_Style_SigOnline')
            + satellite('VCCC_Preset_SatRed', z + '        ', 'VCCC_Style_SigOffline') +
            f'{z}    </Grid>\n'
            f'{z}</Grid>\n')
    chip = chip[:sp_close] + zone + chip[sp_close:]
    t = t[:st] + chip + t[se:]
    # COMMS: right group in the same 38 zone, drops during idle
    st = t.index('<Grid x:Name="VCCC_Comms"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    chip = once(chip, '<StackPanel Orientation="Horizontal" HorizontalAlignment="Right" VerticalAlignment="Center"> <!-- navi v4.0: bars, then 5G -->',
                f'<StackPanel Orientation="Horizontal" HorizontalAlignment="Right" VerticalAlignment="Center" Style="{{StaticResource VCCC_Style_SigDrop}}"> <!-- navi v4.0: bars, then 5G; {MARK}: drops out during idle -->', 'comms group')
    chip = once(chip, 'VerticalAlignment="Center" Margin="5,0,0,0" Effect=', 'VerticalAlignment="Center" Margin="4,0,0,0" Effect=', '5G gap')
    t = t[:st] + chip + t[se:]
    # brand
    a, b = t.count(f'Text="v{old}"'), t.count(f'ViBELiNK v{old}')
    if (a, b) != (3, 1):
        raise SystemExit(f'brand {a} {b}')
    t = t.replace(f'Text="v{old}"', f'Text="v{ver}"').replace(f'ViBELiNK v{old}', f'ViBELiNK v{ver}')
    print(f'  {len(wins)} idle windows, first {wins[0][0]:.2f}-{wins[0][1]:.2f} s')
    return t


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--old=')]
    old = next((a[6:] for a in sys.argv[1:] if a.startswith('--old=')), '4.0')
    zpath = args[0] if args else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    ver = open(os.path.join(ROOT, 'VERSION')).read().strip()
    raw = zipfile.ZipFile(zpath).read(HUD)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    out = hud(t.replace('\r\n', '\n'), ver, old)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'navi v4.1 applied (brand v{ver})')


if __name__ == '__main__':
    main()
