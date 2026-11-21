"""Navi screen round (v3.8), on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

HUDAnnaControl.xaml:
- COMMS: ACTIVE chip under GPS SIGNAL FOUND, same chip; both chips 222 wide with the signal bars at the right.
- LINK button moves into the map, right of the COMMS chip, shrunk to the chip's height (LayoutTransform 0.56:
  the button row's own slide animation keeps its TranslateTransform).
- ForzaLink option list moves into the map under the stack (same 0.7 size), left edge on the chips' edge.
- Route distance chip steps down to make room (14,92).
- Chat cards: left edge on the map frame's line, straight on top of the map (no LINK row under them any more).
- Fixed zoom: camera distance 170 near and far (was 225 / 450 with a speed zoom). Map icons are sized in world
  units, so they'd grow ~1.32x with the closer camera; every player icon size is scaled by 170/225 to match.
- Boot screen fades after 0.4 s of moving (was 1.2 s).
Map files (values only):
- You: solid white. Everyone not a friend or convoy: mid grey that shows on the dark map (was near-black).
- Edge arrows (players off the minimap): white / light purple -> the same mid grey, 60% size.

python -I tools/make_navi_v38.py [zip]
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
VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
ANCH = 'MapProfiles/MapIncludes/MapIncludeHUDAnchoredItems.xml'
MARK = 'navi v3.8'
GREY = (120, 125, 132, 230)
DIST_OLD, DIST_NEW = 225.0, 170.0
CHIP_W = 222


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


def cut_block(t, opener, tag):
    """remove the element starting with opener (plus the comment line right above, if any); return (t, block)"""
    s = t.index(opener)
    line = t.rindex('\n', 0, s) + 1
    e = close_tag(t, s, tag)
    block = t[s:e]
    prev = t.rindex('\n', 0, line - 1) + 1
    if t[prev:line].strip().startswith('<!--'):
        line = prev
    end_line = t.index('\n', e) + 1 if t[e:t.index('\n', e)].strip() == '' else e
    return t[:line] + t[end_line:], block


def hud(t):
    if MARK in t:
        sys.exit('make_navi_v38: already applied')
    # --- fixed zoom
    t, n = re.subn(r'(<System:Double x:Key="A_Double_MiniMap_MinDistance">)225(</System:Double>)', rf'\g<1>{DIST_NEW:g}\g<2> <!-- {MARK}: fixed close zoom -->', t)
    assert n == 1, 'MinDistance'
    t, n = re.subn(r'(<System:Double x:Key="A_Double_MiniMap_MaxDistance">)450(</System:Double>)', rf'\g<1>{DIST_NEW:g}\g<2> <!-- {MARK}: same as near, no speed zoom -->', t)
    assert n == 1, 'MaxDistance'
    # --- boot fade 1.2 s -> 0.4 s
    t, n = re.subn(r'<DiscreteDoubleKeyFrame KeyTime="0:0:1\.20" Value="1"/>(\s*)<LinearDoubleKeyFrame KeyTime="0:0:1\.45" Value="0"/>',
                   r'<DiscreteDoubleKeyFrame KeyTime="0:0:0.40" Value="1"/>\1<LinearDoubleKeyFrame KeyTime="0:0:0.65" Value="0"/>', t)
    assert n == 1, f'boot fade {n}'
    t = t.replace('the boot screen fades only after 1.2 s of moving', 'the boot screen fades after 0.4 s of moving')
    # --- distance chip down a row
    t = once(t, '<Setter Property="Margin" Value="14,70,0,0"/>', f'<Setter Property="Margin" Value="14,92,0,0"/> <!-- {MARK}: under the COMMS chip -->', 'distance chip')
    # --- GPS chip: fixed width, bars to the right
    st = t.index('<Grid x:Name="VCCC_Status"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    chip = once(chip, 'Margin="14,40,0,0" IsHitTestVisible="False">', f'Margin="14,40,0,0" Width="{CHIP_W}" IsHitTestVisible="False">', 'chip width')
    bars_s = chip.index('<Grid Margin="9,0,0,0" Width="21" Height="11" VerticalAlignment="Center">')
    bars_e = close_tag(chip, bars_s, 'Grid')
    bars = chip[bars_s:bars_e]
    line = chip.rindex('\n', 0, bars_s) + 1
    chip = chip[:line] + chip[chip.index('\n', bars_e) + 1:]
    bars_r = bars.replace('<Grid Margin="9,0,0,0" Width="21" Height="11" VerticalAlignment="Center">',
                          '<Grid HorizontalAlignment="Right" Width="21" Height="11" VerticalAlignment="Center">')
    sp_end = chip.rindex('</StackPanel>')
    sp_end = chip.index('\n', sp_end) + 1
    ind = '                    '
    chip = chip[:sp_end] + ind + bars_r.replace('\n                        ', '\n                    ') + '\n' + chip[sp_end:]
    # --- COMMS chip, same build
    comms = (f'\n\n                <!-- {MARK}: COMMS chip under the GPS chip, LINK sits to its right -->\n'
             f'                <Grid x:Name="VCCC_Comms" Grid.Column="0" Grid.Row="1" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="14,66,0,0" Width="{CHIP_W}" IsHitTestVisible="False">\n'
             '                    <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#E6050508" Margin="-7,-5,-7,-5"/>\n'
             '                    <local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#59FFFFFF" Margin="-7,-5,-7,-5"/>\n'
             '                    <StackPanel Orientation="Horizontal" VerticalAlignment="Center">\n'
             '                        <local:FZMaterial Style="{StaticResource VCCC_Style_Blink}" Preset="{StaticResource VCCC_Preset_Square}" Width="6" Height="6" Color="#FFFFFFFF" VerticalAlignment="Center"/>\n'
             '                        <local:FZTextBlock Margin="7,0,0,0" Text="COMMS: ACTIVE" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.24" Color="#FFFFFFFF" HorizontalAlignment="Left" VerticalAlignment="Center" Effect="{StaticResource VCCC_Effect_TextEdge}"/>\n'
             '                    </StackPanel>\n'
             f'                    {bars_r.strip()}\n'
             '                </Grid>')
    t = t[:st] + chip + comms + t[se:]
    # --- LINK row and option list move into the map
    t, buttons = cut_block(t, '<Decorator x:Name="BottomButtons"', 'Decorator')
    buttons = once(buttons, 'HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,4" Grid.Row="0"',
                   f'HorizontalAlignment="Left" VerticalAlignment="Top" Margin="{14 + CHIP_W + 7 + 6},61,0,0" Grid.Column="0" Grid.Row="1" ZPanel.ZIndex="11"', 'buttons place')
    # layout width after the shrink must end at the map edge, or the map's Auto column grows and the frame stretches
    bw = int((460 - (14 + CHIP_W + 7 + 6)) / 0.56)
    buttons = once(buttons, '<Decorator x:Name="BottomButtons" Width="{StaticResource A_Double_Map_Width}"', f'<Decorator x:Name="BottomButtons" Width="{bw}"', 'buttons width')
    buttons = once(buttons, '<Grid Width="{StaticResource A_Double_Map_Width}">', f'<Grid Width="{bw}">', 'buttons grid width')
    buttons = buttons.replace('Style="{StaticResource VCCC_Style_BottomButtons}">',
                              'Style="{StaticResource VCCC_Style_BottomButtons}">\n                <Decorator.LayoutTransform><ScaleTransform ScaleX="0.56" ScaleY="0.56"/></Decorator.LayoutTransform>', 1)
    t, options = cut_block(t, '<Grid x:Name="VCCC_Options"', 'Grid')
    options = once(options, 'Grid.Row="0" Width="330" Height="216" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,49" ZPanel.ZIndex="7" RenderTransformOrigin="0,1">',
                   'Grid.Column="0" Grid.Row="1" Width="330" Height="216" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="-4,118,0,0" ZPanel.ZIndex="12" RenderTransformOrigin="0,0">', 'options place')
    anchor = f'\n\n                <!-- {MARK}: COMMS chip under the GPS chip, LINK sits to its right -->'
    i = t.index(anchor)
    j = close_tag(t, t.index('<Grid x:Name="VCCC_Comms"'), 'Grid')
    t = (t[:j] + f'\n\n                <!-- {MARK}: LINK button, chip-sized, next to COMMS -->\n                ' + buttons
         + f'\n\n                <!-- {MARK}: ForzaLink options open inside the map, under the stack -->\n                ' + options + t[j:])
    # --- chat cards: on the map frame line, right on top of the map
    t = once(t, '<Grid x:Name="VCCC_History" Grid.Row="0" Width="440" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="10,0,0,49"',
             '<Grid x:Name="VCCC_History" Grid.Row="0" Width="440" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="-2,0,0,6"', 'history')
    return t


def scale_sizes(t):
    k = DIST_NEW / DIST_OLD

    def f(m):
        return f'{m.group(1)}{float(m.group(2)) * k:.6g}{m.group(3)}'
    t, n = re.subn(r'(<TransformScale order="101" value=")([\d.]+)(" factor="1" ?/>)', f, t)
    if n < 4:
        raise SystemExit(f'player sizes: {n}')
    return t, n


def vehicles(t):
    t = once(t, '<ColourPrimary r="255" g="255" b="255" a="185" /> <!-- you: white -->', '<ColourPrimary r="255" g="255" b="255" a="255" /> <!-- you: solid white -->', 'you')
    t = once(t, '<ColourSecondary r="255" g="255" b="255" a="185" />', '<ColourSecondary r="255" g="255" b="255" a="255" />', 'you 2')
    t = once(t, '<Resource Key="vccc_col_grey" r="18" g="18" b="22" a="170" />',
             '<Resource Key="vccc_col_grey" r="%d" g="%d" b="%d" a="%d" />' % GREY, 'strangers')
    t = t.replace('<!-- VCCC 43: everyone else almost black -->', '<!-- everyone else: mid grey, shows on the dark map -->')
    t, n = scale_sizes(t)
    return t, n


def anchored(t):
    g = 'r="%d" g="%d" b="%d" a="%d"' % GREY
    for name, col in (('vehicle_player_remote', 'r="255" g="255" b="255" a="255"'), ('vehicle_player_out_of_universe', 'r="201" g="166" b="255" a="255"')):
        s = t.index(f'<Group name="{name}"')
        e = t.index('</Group>', s)
        blk = t[s:e]
        blk = once(blk, f'<ColourPrimary {col} />', f'<ColourPrimary {g} />', name)
        blk = once(blk, f'<ColourSecondary {col} />', f'<ColourSecondary {g} />', name + ' 2')
        blk = once(blk, '<TransformScale resource_key="all_sunrise_dynamic_size_1x1" factor="1" />',
                   '<TransformScale resource_key="all_sunrise_dynamic_size_1x1" factor="1" />\n'
                   '            <TransformScale value="0.6" factor="1" /> <!-- smaller edge arrows -->', name + ' size')
        t = t[:s] + blk + t[e:]
    return t


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    tmp = tempfile.mkdtemp()
    reps = []
    for entry, fn in ((HUD, hud), (VEH, vehicles), (ANCH, anchored)):
        raw = zf.read(entry)
        bom = raw.startswith(b'\xef\xbb\xbf')
        t = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in t else '\n'
        out = fn(t.replace('\r\n', '\n'))
        if isinstance(out, tuple):
            out, n = out
            print(f'{entry}: {n} player sizes x{DIST_NEW / DIST_OLD:.3f}')
        p = os.path.join(tmp, entry.split('/')[-1])
        open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8'))
        reps.append(f'{entry}={p}')
    zf.close()
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o] + reps, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print('navi v3.8 applied')


if __name__ == '__main__':
    main()
