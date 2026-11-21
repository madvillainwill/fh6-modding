"""Navi screen round 3 (v4.0), on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

Chip column (one width, 2 apart): GPS SIGNAL FOUND (plain, no bars, no boot lines) / COMMS: ACTIVE with its bars and a
5G badge after them / LINK in its own row, its box widened to the chips' width / ForzaLink options under LINK.
Boot: the boot text (ViBELiNK, acquiring, signal found) plays first and fades by 2.6 s, then the club logo shows on
its own (from 2.7 s), and the boot screen fades out at 4.6-5.15 s.
Idle screen (SIGNAL RECALIBRATING): first one 45 s after you stop, then every 60-90 s, each up a little longer
(window x1.15); every Recal* style is remapped together so the cursor and bar segments stay in step. A wrapper holds
it hidden for 13 s after a boot starts (HUD load or car change), so the two never stack.
Compass: the N's whole orbit sits 6 in from the map's left and bottom edges (ring 21 in, N grid margin 21,0,0,21);
the N gets a crisp black outline (8 offset black copies, like the name tags).

python -I tools/make_navi_v40.py [zip]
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
MARK = 'navi v4.0'
W = 190                        # chip content width (COMMS text + bars + 5G)
BOX = 5
CHIP_H = 13
LINK_S = 23 / 37
GPS_BOX, COMMS_BOX = 32, 57
LINK_BOX = COMMS_BOX + CHIP_H + 2 * BOX + 2          # 82
OPT_TOP = LINK_BOX + 23 + 2                          # 107
OPT_OFFSET = 46
RING_IN = 21                                         # ring left / bottom inside the map
# idle screens: first after 45 s, then these gaps (60-90 s, fixed so every build comes out the same)
GAPS = [72, 64, 88, 61, 79, 67, 85, 70, 62, 90, 66, 81, 74, 60, 77]
STRETCH = 1.15
HOLD = 13.2                                          # boot (5.15 s) + 8 s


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


def style_block(t, key):
    m = re.search(r'<Style x:Key="' + key + r'".*?</Style>', t, re.S)
    if not m:
        raise SystemExit(f'{key} not found')
    return m


def kt_parse(s):
    h, m, sec = s.split(':')
    return int(h) * 3600 + int(m) * 60 + float(sec)


def kt_fmt(x):
    m, s = divmod(round(x, 2), 60)
    return f'0:{int(m)}:{s:05.2f}'


def remap_idle(t):
    s0 = style_block(t, 'VCCC_Style_Recal').group(0)
    olds = [kt_parse(x) for x in re.findall(r'KeyTime="([^"]+)" Value="0\.35"', s0)]
    if len(olds) != 16:
        raise SystemExit(f'idle screens: {len(olds)}')
    old_end = kt_parse(re.findall(r'KeyTime="([^"]+)"', s0)[-1])
    starts = [o - 0.06 for o in olds]               # the 0.35 flicker sits 0.06 after each screen starts
    news = [45.0]
    for g in GAPS:
        news.append(news[-1] + g)
    new_end = news[-1] + 3.5 + 60
    keys = [k for k in re.findall(r'<Style x:Key="(VCCC_Style_Recal[A-Za-z0-9]*)"', t) if k != 'VCCC_Style_RecalHold']

    def m(x):
        if x == 0:
            return 0.0
        if abs(x - old_end) < 0.005:
            return new_end
        i = max(j for j in range(16) if starts[j] - 0.35 <= x)
        d = x - starts[i]
        if not -0.35 <= d <= 3.4:
            raise SystemExit(f'idle key {x} is outside screen {i}')
        return news[i] + d * STRETCH
    n = 0
    for k in keys:
        mt = style_block(t, k)
        s = re.sub(r'KeyTime="([^"]+)"', lambda g: f'KeyTime="{kt_fmt(m(kt_parse(g.group(1))))}"', mt.group(0))
        n += 1
        t = t[:mt.start()] + s + t[mt.end():]
    return t, n


def car_setters(ind):
    return (f'{ind}<Setter Property="local:BindingProxy.B" Value="{{Binding (local:BindingProxy.B), RelativeSource={{RelativeSource AncestorType=local:HUDAnnaControl}}, NotifyOnTargetUpdated=True}}"/>\n'
            f'{ind}<Setter Property="local:BindingProxy.C" Value="{{Binding (local:BindingProxy.C), RelativeSource={{RelativeSource AncestorType=local:HUDAnnaControl}}, NotifyOnTargetUpdated=True}}"/>\n')


def two_trigger_style(key, target, frames, note):
    I = '            '
    kf = ''.join(f'{I}                    <DiscreteDoubleKeyFrame KeyTime="{kt_fmt(a)}" Value="{v:g}"/>\n' if lin is False else
                 f'{I}                    <LinearDoubleKeyFrame KeyTime="{kt_fmt(a)}" Value="{v:g}"/>\n' for a, v, lin in frames)

    def sb(name):
        return (f'{I}            <local:BeginUIStoryboard x:Name="{name}">\n'
                f'{I}                <local:UIStoryboard>\n'
                f'{I}                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n' + kf +
                f'{I}                </DoubleAnimationUsingKeyFrames>\n'
                f'{I}                </local:UIStoryboard>\n'
                f'{I}            </local:BeginUIStoryboard>\n')
    return (f'{I}<!-- {MARK}: {note} -->\n'
            f'{I}<Style x:Key="{key}" TargetType="{{x:Type {target}}}">\n' + car_setters(I + '    ') +
            f'{I}    <Style.Triggers>\n'
            f'{I}        <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n' + sb(key + '_Boot') + f'{I}        </EventTrigger>\n'
            f'{I}        <EventTrigger RoutedEvent="Binding.TargetUpdated">\n' + sb(key + '_Car') + f'{I}        </EventTrigger>\n'
            f'{I}    </Style.Triggers>\n'
            f'{I}</Style>\n')


def shift_keys(t, key, mapping):
    mt = style_block(t, key)
    s = mt.group(0)
    for a, b in mapping:
        c = s.count(f'KeyTime="{a}"')
        if c != 2:
            raise SystemExit(f'{key} {a}: {c}')
        s = s.replace(f'KeyTime="{a}"', f'KeyTime="{b}"')
    return t[:mt.start()] + s + t[mt.end():]


def hud(t, ver):
    if MARK in t:
        sys.exit('make_navi_v40: already applied')
    # ---------- boot sequence: text first, then the logo alone
    t = shift_keys(t, 'VCCC_Style_BootScreen', [('0:0:3.85', '0:0:4.60'), ('0:0:4.40', '0:0:5.15')])
    t = shift_keys(t, 'VCCC_Style_BootClub', [('0:0:2.25', '0:0:2.70'), ('0:0:2.31', '0:0:2.76'), ('0:0:2.37', '0:0:2.82'),
                                              ('0:0:2.45', '0:0:2.90'), ('0:0:2.51', '0:0:2.96')])
    anchor = '            <Style x:Key="VCCC_Style_BootScreen"'
    styles = (two_trigger_style('VCCC_Style_BootText', 'StackPanel', [(0, 1, False), (2.40, 1, False), (2.60, 0, True)],
                                'boot text fades by 2.6 s so the club logo plays on its own')
              + two_trigger_style('VCCC_Style_RecalHold', 'Grid', [(0, 0, False), (HOLD, 0, False), (HOLD + 0.01, 1, False)],
                                  'idle screen held off for 13 s after a boot starts'))
    t = once(t, anchor, styles + anchor, 'boot style anchor')
    bs = t.index('<Grid x:Name="VCCC_Boot"')
    sp = t.index('<StackPanel VerticalAlignment="Center" HorizontalAlignment="Center">', bs)
    t = t[:sp] + '<StackPanel Style="{StaticResource VCCC_Style_BootText}" VerticalAlignment="Center" HorizontalAlignment="Center">' + t[sp + len('<StackPanel VerticalAlignment="Center" HorizontalAlignment="Center">'):]
    # ---------- idle screen: rarer, a touch longer, never right after a boot
    t, n = remap_idle(t)
    print(f'  idle: {n} styles remapped, first at 45 s, then every 60-90 s')
    ro = '<Grid x:Name="VCCC_Recal" Style="{StaticResource VCCC_Style_Recal}" IsHitTestVisible="False" ZPanel.ZIndex="8">'
    s = t.index(ro)
    line = t.rindex('\n', 0, s) + 1
    ind = t[line:s]
    e = close_tag(t, s, 'Grid')
    inner = t[s:e].replace(' ZPanel.ZIndex="8">', '>', 1).replace('\n', '\n    ')
    t = (t[:line] + f'{ind}<Grid Style="{{StaticResource VCCC_Style_RecalHold}}" IsHitTestVisible="False" ZPanel.ZIndex="8"> <!-- {MARK}: idle hold -->\n'
         + f'{ind}    {inner}\n{ind}</Grid>' + t[e:])
    # ---------- GPS chip: plain
    st = t.index('<Grid x:Name="VCCC_Status"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    chip = re.sub(r'Width="282" Height="13"', f'Width="{W}" Height="{CHIP_H}"', chip, count=1)
    chip, n1 = re.subn(r'\n\s*<local:FZTextBlock Style="\{StaticResource VCCC_Style_Chip(Firmware|Bluetooth)\}"[^\n]*', '', chip)
    chip, n2 = re.subn(r'<local:FZTextBlock Style="\{StaticResource VCCC_Style_ChipGps\}" ', '<local:FZTextBlock ', chip)
    rs = chip.index('<StackPanel Orientation="Horizontal" HorizontalAlignment="Right" VerticalAlignment="Center"> <!-- navi v3.9: 5G badge + bars -->')
    line = chip.rindex('\n', 0, rs)
    re_ = close_tag(chip, rs, 'StackPanel')
    chip = chip[:line] + chip[re_:]
    if n1 != 2 or n2 != 1:
        raise SystemExit(f'gps chip lines {n1} {n2}')
    t = t[:st] + chip + t[se:]
    # ---------- COMMS: bars then 5G, same width
    st = t.index('<Grid x:Name="VCCC_Comms"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    chip = once(chip, 'Width="174" Height="13"', f'Width="{W}" Height="{CHIP_H}"', 'comms width')
    bs_ = chip.index('<Grid HorizontalAlignment="Right" Width="21" Height="11" VerticalAlignment="Center">')
    be_ = close_tag(chip, bs_, 'Grid')
    bars = chip[bs_:be_].replace('<Grid HorizontalAlignment="Right" Width="21"', '<Grid Width="21"', 1)
    ind = '                    '
    chip = (chip[:bs_] + f'<StackPanel Orientation="Horizontal" HorizontalAlignment="Right" VerticalAlignment="Center"> <!-- {MARK}: bars, then 5G -->\n'
            f'{ind}    ' + bars.replace('\n', '\n    ') + '\n'
            f'{ind}    <local:FZTextBlock Text="5G" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.1" Color="#FFFFFFFF" VerticalAlignment="Center" Margin="5,0,0,0" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>\n'
            f'{ind}</StackPanel>' + chip[be_:])
    t = t[:st] + chip + t[se:]
    # ---------- LINK: own row, box as wide as the chips
    col0 = round((W + 14) / LINK_S)
    bw = int((460 - 7) / LINK_S)
    t, n = re.subn(r'<Decorator x:Name="BottomButtons" Width="\d+" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="\d+,\d+,0,0"',
                   f'<Decorator x:Name="BottomButtons" Width="{bw}" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,{LINK_BOX},0,0"', t)
    assert n == 1, 'link place'
    bs_ = t.index('<Decorator x:Name="BottomButtons"')
    be_ = close_tag(t, bs_, 'Decorator')
    blk = t[bs_:be_]
    blk, n = re.subn(r'<Grid Width="\d+">', f'<Grid Width="{bw}">', blk, count=1)
    assert n == 1
    blk = once(blk, '<ColumnDefinition Width="170"/>', f'<ColumnDefinition Width="{col0}"/> <!-- {MARK}: LINK box = chip width -->', 'link column')
    t = t[:bs_] + blk + t[be_:]
    # options and the route chip under LINK
    t, n = re.subn(r'(<Grid x:Name="VCCC_Options" Grid\.Column="0" Grid\.Row="1" Width="330" Height="216" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="-4,)\d+(,0,0")',
                   rf'\g<1>{OPT_TOP - OPT_OFFSET}\g<2>', t)
    assert n == 1, 'options'
    t, n = re.subn(r'<Setter Property="Margin" Value="14,\d+,0,0"/> <!-- navi v3\.9: under the COMMS chip -->',
                   f'<Setter Property="Margin" Value="14,{OPT_TOP + BOX},0,0"/> <!-- {MARK}: under LINK -->', t)
    assert n == 1, 'distance chip'
    # ---------- compass N: orbit inside the map, black outline
    t = once(t, 'HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="14,0,0,6" IsHitTestVisible="False" ZPanel.ZIndex="7">',
             f'HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{RING_IN},0,0,{RING_IN}" IsHitTestVisible="False" ZPanel.ZIndex="7">', 'N orbit')
    n_old = '<local:FZTextBlock Text="N" FontFamily="Horizon_A" CapHeight="14" Color="#FFC9A6FF" HorizontalAlignment="Center" VerticalAlignment="Center" Effect="{StaticResource VCCC_Effect_TextEdge}"/>'
    s = t.index(n_old)
    ind = t[t.rindex('\n', 0, s) + 1:s]
    copies = ''
    for dx, dy in ((-1.5, 0), (1.5, 0), (0, -1.5), (0, 1.5), (-1, -1), (1, -1), (-1, 1), (1, 1)):
        copies += (f'{ind}    <local:FZTextBlock Text="N" FontFamily="Horizon_A" CapHeight="14" Color="#FF000000" HorizontalAlignment="Center" VerticalAlignment="Center">'
                   f'<local:FZTextBlock.RenderTransform><TranslateTransform X="{dx:g}" Y="{dy:g}"/></local:FZTextBlock.RenderTransform></local:FZTextBlock>\n')
    new_n = (f'<Grid HorizontalAlignment="Center" VerticalAlignment="Center"> <!-- {MARK}: N with a black outline -->\n' + copies +
             f'{ind}    <local:FZTextBlock Text="N" FontFamily="Horizon_A" CapHeight="14" Color="#FFC9A6FF" HorizontalAlignment="Center" VerticalAlignment="Center"/>\n'
             f'{ind}</Grid>')
    t = t[:s] + new_n + t[s + len(n_old):]
    # ---------- brand
    a, b = t.count('Text="v3.9"'), t.count('ViBELiNK v3.9')
    if (a, b) != (3, 1):
        raise SystemExit(f'brand {a} {b}')
    t = t.replace('Text="v3.9"', f'Text="v{ver}"').replace('ViBELiNK v3.9', f'ViBELiNK v{ver}')
    return t


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    ver = open(os.path.join(ROOT, 'VERSION')).read().strip()
    raw = zipfile.ZipFile(zpath).read(HUD)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    out = hud(t.replace('\r\n', '\n'), ver)
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'navi v4.0 applied (brand v{ver})')


if __name__ == '__main__':
    main()
