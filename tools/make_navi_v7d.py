"""Navi v7d: GPS// boots like an old terminal, and no more red or yellow anywhere in the navi screen.

  boot    when the HUD comes up (and with every idle screen while you're parked) ACTIVE steps aside, a row of dots
          between GPS// and the right edge lights up one by one in violet with the leading dot white, a percent on
          the right counts 0 -> 100, then ACTIVE comes back. About 1.9 s.
  colour  the old connect states and the OFFLINE overlay drop red / yellow: lost signal is violet, hunting is white.

Run on the committed minimap zip (after v7c), then set_minimap_layout.py Standard and set_brand.py. Refuses twice.
python -I tools/make_navi_v7d.py <UI.zip>
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402
from make_navi_v7c import CYCLE, TRIGGER, kt  # noqa: E402

MARK = 'vibeLiNK navi v7d'
ENTRY = 'Controls/HUDAnnaControl.xaml'
BOOT_AT = 1.0
DOTS = 12
DOT_X0, DOT_STEP, DOT_SIZE = 34.0, 3.3, 2.0     # stack units inside the 112-wide GPS row (GPS// ends ~30 at the bigger text, ACTIVE starts ~74)
FILL = 1.35                                      # seconds to light every dot
HOLD = 0.35                                      # 100% stays up this long
PCT = [0, 9, 23, 41, 58, 74, 88, 100]
VIOLET, WHITE, DIM = '#FFC9A6FF', '#FFFFFFFF', '#33FFFFFF'


def idle_starts(t):
    blk = t[t.index('<Style x:Key="VCCC_Style_Recal"'):]
    blk = blk[:blk.index('</Style>')]
    out, prev = [], 0.0
    for k, v in re.findall(r'KeyTime="([\d:.]+)" Value="([\d.]+)"', blk):
        h, m, s = k.split(':')
        sec, v = int(h) * 3600 + int(m) * 60 + float(s), float(v)
        if prev == 0 and v == 1:
            out.append(sec)
        prev = v
    return out


def frames(windows, on=1.0, end=None):
    """Opacity keyframes: on inside each (start, stop) window, 0 outside."""
    kf = ['<DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/>']
    for a, b in windows:
        kf += [f'<DiscreteDoubleKeyFrame KeyTime="{kt(a)}" Value="{on}"/>', f'<DiscreteDoubleKeyFrame KeyTime="{kt(b)}" Value="0"/>']
    if end:
        kf.append(f'<DiscreteDoubleKeyFrame KeyTime="{kt(end)}" Value="0"/>')
    return '\n                                        '.join(kf)


def inv_frames(windows, end=None):
    """1 everywhere except inside each window (for ACTIVE stepping aside)."""
    kf = ['<DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="1"/>']
    for a, b in windows:
        kf += [f'<DiscreteDoubleKeyFrame KeyTime="{kt(a)}" Value="0"/>', f'<DiscreteDoubleKeyFrame KeyTime="{kt(b)}" Value="1"/>']
    if end:
        kf.append(f'<DiscreteDoubleKeyFrame KeyTime="{kt(end)}" Value="1"/>')
    return '\n                                        '.join(kf)


def style(key, target, base, boot_kf, idle_kf):
    return f'''            <Style x:Key="{key}" TargetType="{{x:Type {target}}}">
                <Setter Property="IsHitTestVisible" Value="False"/>
                <Setter Property="Opacity" Value="{base}"/>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard>
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
                                        {boot_kf}
                                </DoubleAnimationUsingKeyFrames>
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                    <DataTrigger Binding="{TRIGGER}" Value="True">
                        <DataTrigger.EnterActions>
                            <local:BeginUIStoryboard x:Name="{key}_Run">
                                <local:UIStoryboard RepeatBehavior="Forever">
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
                                        {idle_kf}
                                </DoubleAnimationUsingKeyFrames>
                                </local:UIStoryboard>
                            </local:BeginUIStoryboard>
                        </DataTrigger.EnterActions>
                        <DataTrigger.ExitActions>
                            <StopStoryboard BeginStoryboardName="{key}_Run"/>
                        </DataTrigger.ExitActions>
                    </DataTrigger>
                </Style.Triggers>
            </Style>
'''


def build(t):
    idle = idle_starts(t)
    if len(idle) < 4:
        raise SystemExit('idle screen schedule not found')
    run = FILL + HOLD
    styles = f'            <!-- {MARK}: GPS// terminal boot (tools/make_navi_v7d.py) -->\n'
    win = lambda starts, a, b: [(s + a, s + b) for s in starts]   # noqa: E731
    styles += style('VCCC_Style_TermBar', 'Grid', 0, frames(win([BOOT_AT], 0, run)), frames(win(idle, 0, run), end=CYCLE))
    styles += style('VCCC_Style_TermActive', 'local:FZTextBlock', 1, inv_frames(win([BOOT_AT], 0, run)), inv_frames(win(idle, 0, run), end=CYCLE))
    step = FILL / DOTS
    for i in range(DOTS):
        a = (i + 1) * step
        styles += style(f'VCCC_Style_TermDot{i}', 'Grid', 0, frames(win([BOOT_AT], a, run)), frames(win(idle, a, run), end=CYCLE))
        # the leading dot: white for one step, then the violet one takes over
        styles += style(f'VCCC_Style_TermHead{i}', 'Grid', 0, frames(win([BOOT_AT], a, a + step)), frames(win(idle, a, a + step), end=CYCLE))
    pstep = FILL / (len(PCT) - 1)
    for k, p in enumerate(PCT):
        a, b = k * pstep, (k + 1) * pstep if k < len(PCT) - 1 else run
        styles += style(f'VCCC_Style_TermPct{k}', 'local:FZTextBlock', 0, frames(win([BOOT_AT], a, b)), frames(win(idle, a, b), end=CYCLE))
    dots = ''.join(
        f'''                            <local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Center" Width="{DOT_SIZE}" Height="{DOT_SIZE}" Margin="{DOT_X0 + i * DOT_STEP:g},0,0,0" Color="{DIM}"/>
                            <Grid Style="{{StaticResource VCCC_Style_TermDot{i}}}" HorizontalAlignment="Left" VerticalAlignment="Center" Width="{DOT_SIZE}" Height="{DOT_SIZE}" Margin="{DOT_X0 + i * DOT_STEP:g},0,0,0"><local:FZMaterial Color="{VIOLET}"/></Grid>
                            <Grid Style="{{StaticResource VCCC_Style_TermHead{i}}}" HorizontalAlignment="Left" VerticalAlignment="Center" Width="{DOT_SIZE}" Height="{DOT_SIZE}" Margin="{DOT_X0 + i * DOT_STEP:g},0,0,0"><local:FZMaterial Color="{WHITE}"/></Grid>
''' for i in range(DOTS))
    pcts = ''.join(
        f'                            <local:FZTextBlock Style="{{StaticResource VCCC_Style_TermPct{k}}}" Text="{p}%" FontFamily="Horizon_C" CapHeight="6.4" TrackingAdjust="-0.02" '
        f'Color="{VIOLET if p == 100 else WHITE}" HorizontalAlignment="Right" VerticalAlignment="Center" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>\n'
        for k, p in enumerate(PCT))
    overlay = (f'                        <Grid Style="{{StaticResource VCCC_Style_TermBar}}"> <!-- {MARK}: dots fill, percent counts up -->\n'
               + dots + pcts + '                        </Grid>\n')
    return styles, overlay


def close_of(t, start, tag='Grid'):
    depth = 0
    for m in re.finditer(rf'<(/?){tag}\b[^>]*?(/?)>', t[start:]):
        if m.group(1):
            depth -= 1
            if depth == 0:
                return start + m.start()
        elif not m.group(2):
            depth += 1
    raise SystemExit('unclosed')


def minimap(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v7c' not in t:
        raise SystemExit('needs navi v7c first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    styles, overlay = build(t)
    t = t.replace('            <!-- vibeLiNK navi v7c: comets', styles + '            <!-- vibeLiNK navi v7c: comets', 1)
    if MARK not in t:
        raise SystemExit('style anchor missing')
    a = t.index('<Grid x:Name="VCCC_Status"')
    # ACTIVE (the online one, first in the box) steps aside during the boot
    i = t.index('<local:FZTextBlock Text="ACTIVE"', a)
    t = t[:i] + '<local:FZTextBlock Style="{StaticResource VCCC_Style_TermActive}" Text="ACTIVE"' + t[i + len('<local:FZTextBlock Text="ACTIVE"'):]
    e = close_of(t, a)
    t = t[:e] + overlay + '                    ' + t[e:].lstrip(' ')
    # no red / yellow in the navi screen: lost = violet, hunting = white
    t = t.replace('GradientColorA="#FFFF7070" GradientColorB="#FFFF2A2A"', 'GradientColorA="#FFFFFFFF" GradientColorB="#FFA66BFF"')
    t = t.replace('GradientColorA="#FFFFF3B0" GradientColorB="#FFFFC83D"', 'GradientColorA="#FFFFFFFF" GradientColorB="#FFE9EBEE"')
    s = t.index('<Grid x:Name="VCCC_Status"')
    e = t.index('<Decorator x:Name="BottomButtons"', s)
    blk = t[s:e].replace('#FFFF2A2A', VIOLET).replace('#FFFFC83D', WHITE)
    t = t[:s] + blk + t[e:]
    t = t.replace('<!-- vibeLiNK navi v7c: comets', f'<!-- {MARK} -->\n            <!-- vibeLiNK navi v7c: comets', 1)
    return t.replace('\n', nl)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, ENTRY, minimap)
    mv.repack(z, z + '.new', {ENTRY: data})
    os.replace(z + '.new', z)
    print('navi v7d done:', z)


if __name__ == '__main__':
    main()
