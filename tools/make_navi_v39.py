"""Navi screen round 2 (v3.9), on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

Stack inside the map, all 2 units apart (tag -> GPS chip -> COMMS chip -> ForzaLink options):
- ViBELiNK tag: no black box; the white underline sits under "ViBELiNK" only; "ViBELiNK v3.9" with a space
  (two text pieces, each with its own glitch layers).
- Chips are a fixed 13 tall (23 with their box). GPS chip 282 wide with a 5G badge by its bars; COMMS chip 174 wide,
  LINK right beside it (2 gap), shrunk to the chip box height (23/37), so COMMS + LINK span exactly the GPS chip.
- LINK: chip background, the chips' thin silver border (scaled up so it reads the same width), no white tag line.
- Options list top right under the COMMS chip.
- Signal bars: the top bar dips now and then, sometimes two bars, GPS and COMMS on different clocks.
Boot screen:
- Plays on a fresh HUD load (FrameworkElement.Loaded) and on a car change, no longer whenever the map re-shows
  (that was every unpause, and it stacked on the idle screen).
- Fades 0.1 s after you start moving (was 0.4).
Map block: bottom margin 7 -> 19, so it sits as far from the bottom as from the left (the HUD keeps ~12 units on
the left that the bottom doesn't get).

python -I tools/make_navi_v39.py [zip]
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
MARK = 'navi v3.9'
GAP = 2
TAG_TOP, TAG_H, LINE = 10, 18, 2            # tag text box 18 tall, underline 2 under it
CHIP_H, BOX = 13, 5                         # chip content height, box padding top/bottom
GPS_W, COMMS_W = 282, 174
LINK_H = 37                                  # A_Double_StatusContainer_Height
LINK_S = (CHIP_H + 2 * BOX) / LINK_H         # 23 / 37
OPT_OFFSET = 46                              # options list: first row sits 46 below its grid top (0.7 scale), measured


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


def bar_style(key, period, dips):
    """dips: list of (start, end) seconds where the bar drops to 0.15"""
    kf = ['<DiscreteDoubleKeyFrame KeyTime="0:0:0.00" Value="1"/>']
    for s, e in dips:
        kf.append(f'<DiscreteDoubleKeyFrame KeyTime="0:0:{s:05.2f}" Value="0.15"/>')
        kf.append(f'<DiscreteDoubleKeyFrame KeyTime="0:0:{e:05.2f}" Value="1"/>')
    kf.append(f'<DiscreteDoubleKeyFrame KeyTime="0:0:{period:05.2f}" Value="1"/>')
    I = '            '
    body = ''.join(f'{I}                    {k}\n' for k in kf)
    return (f'{I}<Style x:Key="{key}" TargetType="{{x:Type local:FZMaterial}}">\n'
            f'{I}    <Style.Triggers>\n'
            f'{I}        <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
            f'{I}            <local:BeginUIStoryboard>\n'
            f'{I}                <local:UIStoryboard RepeatBehavior="Forever">\n'
            f'{I}                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n'
            + body +
            f'{I}                </DoubleAnimationUsingKeyFrames>\n'
            f'{I}                </local:UIStoryboard>\n'
            f'{I}            </local:BeginUIStoryboard>\n'
            f'{I}        </EventTrigger>\n'
            f'{I}    </Style.Triggers>\n'
            f'{I}</Style>\n')


BAR_STYLES = (f'            <!-- {MARK}: signal bars dip now and then (GPS every 11 s, COMMS every 13 s, apart) -->\n'
              + bar_style('VCCC_Style_BarGps4', 11, [(4.0, 4.6), (8.3, 8.9)])
              + bar_style('VCCC_Style_BarGps3', 11, [(8.3, 8.9)])
              + bar_style('VCCC_Style_BarComms4', 13, [(2.2, 2.7), (9.6, 10.3)])
              + bar_style('VCCC_Style_BarComms3', 13, [(9.6, 10.3)]))


def bars(prefix, ind):
    return (f'{ind}<Grid Width="21" Height="11" VerticalAlignment="Center">\n'
            f'{ind}    <local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="4" Margin="0,0,0,0" Color="#FFFFFFFF"/>\n'
            f'{ind}    <local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="6" Margin="6,0,0,0" Color="#FFFFFFFF"/>\n'
            f'{ind}    <local:FZMaterial Style="{{StaticResource VCCC_Style_Bar{prefix}3}}" HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="8" Margin="12,0,0,0" Color="#FFFFFFFF"/>\n'
            f'{ind}    <local:FZMaterial Style="{{StaticResource VCCC_Style_Bar{prefix}4}}" HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="11" Margin="18,0,0,0" Color="#FFFFFFFF"/>\n'
            f'{ind}</Grid>')


def replace_bars(chip, new):
    s = chip.index('<Grid HorizontalAlignment="Right" Width="21" Height="11" VerticalAlignment="Center">')
    e = close_tag(chip, s, 'Grid')
    return chip[:s] + new + chip[e:]


def hud(t, ver):
    if MARK in t:
        sys.exit('make_navi_v39: already applied')
    # ---- map block: as far from the bottom as from the left
    t = once(t, '    Margin="7,0,0,7"', f'    Margin="7,0,0,19"', 'root margin')
    # ---- styles: bar dips, a thicker silver stroke for the shrunk LINK
    anchor = '            <Style x:Key="VCCC_Style_BottomButtons"'
    t = once(t, anchor, BAR_STYLES + anchor, 'bar style anchor')
    t = once(t, '<local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_StrokeSquare2"',
             f'<local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_StrokeLink" BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}" CornerRadius="0,0,0,0" Thickness="{2 / LINK_S:.2f}"/> <!-- {MARK}: the chips\' border at LINK\'s shrink -->\n'
             '            <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_StrokeSquare2"', 'stroke preset')
    # ---- boot: fresh HUD load + car change only, and it clears right away when you move
    pat = re.compile(r'<DataTrigger Binding="\{Binding IsMapVisible\}" Value="True">\s*<DataTrigger\.EnterActions>\s*'
                     r'(<local:BeginUIStoryboard x:Name="[A-Za-z_]+_Boot">.*?</local:BeginUIStoryboard>)\s*'
                     r'</DataTrigger\.EnterActions>\s*</DataTrigger>', re.S)
    t, n = pat.subn(lambda m: f'<EventTrigger RoutedEvent="FrameworkElement.Loaded"> <!-- {MARK}: boot on a fresh HUD load, not on every unpause -->\n'
                    f'                        {m.group(1)}\n                    </EventTrigger>', t)
    if n != 8:
        raise SystemExit(f'boot triggers: {n}')
    t, n = re.subn(r'<DiscreteDoubleKeyFrame KeyTime="0:0:0\.40" Value="1"/>(\s*)<LinearDoubleKeyFrame KeyTime="0:0:0\.65" Value="0"/>',
                   r'<DiscreteDoubleKeyFrame KeyTime="0:0:0.10" Value="1"/>\1<LinearDoubleKeyFrame KeyTime="0:0:0.25" Value="0"/>', t)
    assert n == 1, 'boot fade'
    t = t.replace('the boot screen fades after 0.4 s of moving', 'the boot screen fades 0.1 s after you start moving')
    # ---- tag: no box, underline under the name only, "ViBELiNK v3.x"
    ls = t.index('<Grid x:Name="VCCC_Label"')
    le = close_tag(t, ls, 'Grid')
    lab = t[ls:le]
    lab = once(lab, '\n                    <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#F2050508" Margin="-7,-4,-7,-3"/>', '', 'tag box')
    lab = once(lab, '\n                    <local:FZMaterial VerticalAlignment="Bottom" Height="2" Color="#FFFFFFFF" Margin="-7,0,-7,-3"/>', '', 'tag line')
    g = lab.index('                        <Grid VerticalAlignment="Center">\n')
    ge = close_tag(lab, g + 24, 'Grid')
    layers = lab[g:ge]
    name = layers.replace(f'ViBELiNKv{ver}', 'ViBELiNK').replace('<Grid VerticalAlignment="Center">', f'<Grid VerticalAlignment="Top" Height="{TAG_H}">', 1)
    name = name.replace('\n                        </Grid>',
                        f'\n                            <local:FZMaterial VerticalAlignment="Bottom" Height="{LINE}" Color="#FFFFFFFF" Margin="0,0,0,-{LINE}"/> <!-- {MARK}: underline under the name only -->'
                        '\n                        </Grid>')
    vers = layers.replace(f'ViBELiNKv{ver}', f'v{ver}').replace('<Grid VerticalAlignment="Center">', f'<Grid VerticalAlignment="Top" Height="{TAG_H}" Margin="5,0,0,0">', 1)
    if name.count('ViBELiNK"') != 3 or vers.count(f'v{ver}"') != 3:
        raise SystemExit('tag layers')
    lab = lab[:g] + name + '\n' + vers + lab[ge:]
    lab = lab.replace('<StackPanel Orientation="Horizontal" VerticalAlignment="Center" RenderTransformOrigin="0,0.5">',
                      '<StackPanel Orientation="Horizontal" VerticalAlignment="Top" RenderTransformOrigin="0,0.5">', 1)
    t = t[:ls] + lab + t[le:]
    # ---- the stack, top to bottom, GAP apart
    tag_bottom = TAG_TOP + TAG_H + LINE                  # 30
    gps_box = tag_bottom + GAP                           # 32
    gps_top = gps_box + BOX                              # 37
    comms_box = gps_box + CHIP_H + 2 * BOX + GAP         # 57
    comms_top = comms_box + BOX                          # 62
    opt_top = comms_box + CHIP_H + 2 * BOX + GAP         # 82
    # GPS chip
    st = t.index('<Grid x:Name="VCCC_Status"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    chip = once(chip, 'Margin="14,40,0,0" Width="222" IsHitTestVisible="False">', f'Margin="14,{gps_top},0,0" Width="{GPS_W}" Height="{CHIP_H}" IsHitTestVisible="False">', 'gps chip')
    ind = '                    '
    chip = replace_bars(chip, f'<StackPanel Orientation="Horizontal" HorizontalAlignment="Right" VerticalAlignment="Center"> <!-- {MARK}: 5G badge + bars -->\n'
                        f'{ind}    <local:FZTextBlock Text="5G" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.1" Color="#FFFFFFFF" VerticalAlignment="Center" Margin="0,0,5,0" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>\n'
                        + bars('Gps', ind + '    ') + f'\n{ind}</StackPanel>')
    t = t[:st] + chip + t[se:]
    # COMMS chip
    st = t.index('<Grid x:Name="VCCC_Comms"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    chip = once(chip, 'Margin="14,66,0,0" Width="222" IsHitTestVisible="False">', f'Margin="14,{comms_top},0,0" Width="{COMMS_W}" Height="{CHIP_H}" IsHitTestVisible="False">', 'comms chip')
    chip = replace_bars(chip, bars('Comms', ind).lstrip().replace('<Grid Width="21"', '<Grid HorizontalAlignment="Right" Width="21"', 1))
    t = t[:st] + chip + t[se:]
    # LINK
    link_left = 14 + COMMS_W + 7 + GAP                   # COMMS box right + gap
    bw = int((460 - link_left) / LINK_S)
    t, n = re.subn(r'<Decorator x:Name="BottomButtons" Width="\d+" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="\d+,\d+,0,0"',
                   f'<Decorator x:Name="BottomButtons" Width="{bw}" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="{link_left},{comms_box},0,0"', t)
    assert n == 1, 'buttons'
    t = once(t, '<Decorator.LayoutTransform><ScaleTransform ScaleX="0.56" ScaleY="0.56"/></Decorator.LayoutTransform>',
             f'<Decorator.LayoutTransform><ScaleTransform ScaleX="{LINK_S:.4f}" ScaleY="{LINK_S:.4f}"/></Decorator.LayoutTransform>', 'link scale')
    bs = t.index('<Decorator x:Name="BottomButtons"')
    be = close_tag(t, bs, 'Decorator')
    blk = t[bs:be]
    blk, n = re.subn(r'<Grid Width="\d+">', f'<Grid Width="{bw}">', blk, count=1)
    assert n == 1
    blk = blk.replace('Color="#F2050508"', 'Color="#E6050508"')
    blk, n1 = re.subn(r'\n\s*<local:FZMaterial VerticalAlignment="Bottom" Height="2" Color="#FFFFFFFF"/> <!-- VCCC 43: tag line -->', '', blk)
    blk, n2 = re.subn(r'<local:FZMaterial Preset="\{StaticResource VCCC_Preset_StrokeSquare2\}" Color="#FF000000" Margin="-2"/>',
                      '<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeLink}" Color="#59FFFFFF"/>', blk)
    if n1 != 2 or n2 != 2:
        raise SystemExit(f'link restyle: lines {n1}, borders {n2}')
    t = t[:bs] + blk + t[be:]
    # options right under COMMS
    t, n = re.subn(r'(<Grid x:Name="VCCC_Options" Grid\.Column="0" Grid\.Row="1" Width="330" Height="216" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="-4,)\d+(,0,0")',
                   rf'\g<1>{opt_top - OPT_OFFSET}\g<2>', t)
    assert n == 1, 'options'
    # distance chip (route) sits where the options open; they cover it while you pick
    t, n = re.subn(r'<Setter Property="Margin" Value="14,92,0,0"/> <!-- navi v3\.8: under the COMMS chip -->',
                   f'<Setter Property="Margin" Value="14,{opt_top + BOX},0,0"/> <!-- {MARK}: under the COMMS chip -->', t)
    assert n == 1, 'distance chip'
    # boot screen title gets the space too
    t = t.replace(f'Text="ViBELiNKv{ver}" FontFamily="Horizon_A" CapHeight="22"', f'Text="ViBELiNK v{ver}" FontFamily="Horizon_A" CapHeight="22"')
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
    print('navi v3.9 applied')


if __name__ == '__main__':
    main()
