"""Minimap build 43: the navi screen. Build 42, wider, closer, with a top-left status stack and edged text.

- Map 540 wide (36-42: 480), same height. Base: python -I tools/make_minimap_31.py --height 760 --width 540
  --tag 43base_wider (the 480 base's recipe). The projection cap scales with the width.
- Zoom: 520 at anything up to 75 mph (the close view for tandems), then out to 760 by ~125 mph (42 sat at
  950 -> 1150 from 18 mph, so the zoom barely showed). Closer means the faint map picture is stretched ~1.35x again
  at low speed; the vector roads stay sharp. Icon sizes back to build 39's (no camera compensation at 700).
- Top-left navi stack, all in the same wide Horizon_A caps on dark glass chips:
  VIBECHECK GPS tag (was bottom-left) -> GPS chip -> route distance ("4.7 M." + waypoint icon, a size up, 12 vs 9;
  was top centre). The game's dark cut-out behind the old centred distance is off.
- GPS chip runs a short device boot once the boot screen is done: VIBEPLAY FIRMWARE V1.3 -> BLUETOOTH ACTIVE ->
  GPS SIGNAL FOUND, then stays there. Same trigger as the boot screen (IsMapVisible); the last line is visible by
  default, so if the trigger never fires you still get it.
- White text gets a thin black edge (a tight black drop shadow, the effect the game's HUD uses; its outline effect
  only appears in debug screens). LINK / CHAT lettering in the navi caps with the same edge.
- Brand: the tag and the boot screen say vibeLiNKv<VERSION> (repo VERSION file; bump it with every installer update);
  the GPS chips next to them are gone.
- LINK / CHAT option list: 60% size, narrow rows, under the GPS chip, rows as dark-glass chips (steel when selected), edged text.
- Experimental option VCCC-Minimap-NaviLink: the same, plus the LINK / CHAT bar moved from above the map into its
  bottom edge (LINK_INSIDE). The game's button row and its menu animations were tuned for the old spot.

python -I tools/make_minimap_43.py   (needs builds/minimap/UI_43base_wider*.zip); then make_minimap_40.py (CarSprite),
make_minimap_silver.py and make_minimap_hidden.py
"""
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_34 as m34  # noqa: E402
import make_minimap_35 as m35  # noqa: E402
import make_minimap_37 as m37  # noqa: E402
import make_minimap_38 as m38  # noqa: E402
import make_minimap_41 as m41  # noqa: E402
import make_minimap_42 as m42  # noqa: E402

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b43')
JOBS = [('UI_43base_wider.zip', 'UI_43_zoom.zip', 'VCCC-Minimap'),
        ('UI_43basen_wider_northup.zip', 'UI_43n_zoom_northup.zip', 'VCCC-Minimap-NorthUp')]
BASE_CMD = 'python -I tools/make_minimap_31.py --height 760 --width 540 --tag 43base_wider'
WIDTH = 540            # map width (36-42: 480)
LINK_INSIDE = False    # True for the experimental option: LINK / CHAT bar inside the bottom of the map
NAVILINK = ('UI_43base_wider.zip', 'UI_43_navilink.zip', 'VCCC-Minimap-NaviLink')
DIST = (520, 760)    # closer (user 2026-11-17: 700 still looked far out; the 75 mph zoom never kicked in at drift speeds)
SPEED = (33.5, 56)    # m/s: stays at the close view up to 75 mph (tandems), fully out by ~125 mph
COMP = 700 / 520     # player icons shrink with a closer camera; scale them back to build 39 size
BOOT_END = 2.40       # the boot screen is gone by then (make_minimap_38.py)
LINES = [('VCCC_Style_ChipFirmware', 'VIBEPLAY FIRMWARE V1.3'), ('VCCC_Style_ChipBluetooth', 'BLUETOOTH ACTIVE'),
         ('VCCC_Style_ChipGps', 'GPS SIGNAL FOUND')]
STEP = 1.15           # seconds each boot line stays up
OPTIONS_SCALE = 0.6   # LINK / CHAT option list size
VERSION = open(os.path.join(ROOT, 'VERSION'), encoding='utf-8').read().strip()   # bump with every installer update
BRAND = f'vibeLiNKv{VERSION}'   # the tag top-left and the boot screen (was VIBECHECK + a GPS chip)
OPTIONS_WIDTH = 330   # unscaled; ~198 on screen, so the rows hug the text instead of running far left
OPTIONS_TOP = 66      # right under the GPS chip (the LINK menu's title row sits ~29 above, over the chip, while it's open)
OPTIONS_LEFT = 4      # lines up with the chips' glass


def configure():
    """Point build 41's camera numbers and icon compensation at build 43's (used by m41.hud and by make_minimap_40)."""
    m41.DIST = DIST
    m41.COMP = COMP
    m37.SPEED = SPEED


def _once(t, old, new, what):
    if t.count(old) != 1:
        raise SystemExit(f'43 edit ({what}): expected once, found {t.count(old)}')
    return t.replace(old, new)


def _in_style(t, key, old, new):
    i = t.index(f'<Style x:Key="{key}"')
    j = t.index('</Style>', i)
    seg = t[i:j]
    if seg.count(old) != 1:
        raise SystemExit(f'{key}: expected once, found {seg.count(old)}: {old}')
    return t[:i] + seg.replace(old, new) + t[j:]


def _close(t, start, tag):
    """index just past the element of type tag that opens at start (counts nested ones)"""
    depth, i = 0, start
    while True:
        o = t.find('<' + tag, i)
        c = t.find('</' + tag + '>', i)
        if c == -1:
            raise SystemExit(f'_close: no </{tag}> after {start}')
        if o != -1 and o < c:
            end = t.index('>', o)
            if t[o + len(tag) + 1] in ' >\n\r\t' and t[end - 1] != '/':   # a real opening tag, not <TagX or <Tag/>
                depth += 1
            i = end + 1
        else:
            depth -= 1
            i = c + len(tag) + 3
            if depth == 0:
                return i


def chip_styles():
    t0, t1, t2 = BOOT_END, BOOT_END + STEP, BOOT_END + 2 * STEP
    fw = m38.boot_style(LINES[0][0], 'local:FZTextBlock', [(0, 0, 'Discrete'), (t0, 1, 'Discrete'), (t0 + 0.08, 0.2, 'Discrete'),
                                                           (t0 + 0.16, 1, 'Discrete'), (t1, 1, 'Discrete'), (t1 + 0.01, 0, 'Discrete')])
    bt = m38.boot_style(LINES[1][0], 'local:FZTextBlock', [(0, 0, 'Discrete'), (t1 + 0.01, 1, 'Discrete'), (t2, 1, 'Discrete'),
                                                           (t2 + 0.01, 0, 'Discrete')])
    gps = m38.boot_style(LINES[2][0], 'local:FZTextBlock', [(0, 0, 'Discrete'), (t2 + 0.01, 1, 'Discrete'), (t2 + 0.09, 0.2, 'Discrete'),
                                                            (t2 + 0.17, 1, 'Discrete')])
    gps = _once(gps, '<Setter Property="Opacity" Value="0"/>', '<Setter Property="Opacity" Value="1"/>', 'gps default')
    return '            <!-- VCCC 43: GPS chip boot line -->\n' + fw + bt + gps


def hud(t):
    t = m41.hud(t)
    # route distance: a second chip right under the GPS chip (top-right), same look, so the two read as one stack
    old_dest = (
        '                    <StackPanel x:Name="DestinationContainer" Style="{StaticResource A_Style_StackPanel_Destination}" ZPanel.ZIndex="10">\n'
        '                        <Grid Margin="0,0,10,0">\n'
        '                            <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_Destination}" Margin="0,0,-3,-3" Color="{StaticResource A_Color_DarkenedBar_Background}"/> <!-- Shadow -->\n'
        '                            <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_Destination}" />\n'
        '                        </Grid>\n'
        '                        <local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_Destination}"/>\n'
        '                    </StackPanel>\n')
    t = _once(t, old_dest, '                    <!-- VCCC 43: route distance moved under the GPS chip (see VCCC_DistanceChip) -->\n', 'distance out')
    chip = (
        '                <!-- VCCC 43: route distance as a second chip under the GPS chip -->\n'
        '                <StackPanel x:Name="DestinationContainer" Style="{StaticResource A_Style_StackPanel_Destination}" Grid.Column="0" Grid.Row="1" IsHitTestVisible="False" ZPanel.ZIndex="10">\n'
        '                    <Grid x:Name="VCCC_DistanceChip">\n'
        '                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#E6050508" Margin="-7,-5,-7,-5"/>\n'
        '                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#59FFFFFF" Margin="-7,-5,-7,-5"/>\n'
        '                        <StackPanel Orientation="Horizontal" VerticalAlignment="Center">\n'
        '                            <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_Destination}" Width="14" Height="14" Margin="0,0,7,0"/>\n'
        '                            <local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_Destination}"/>\n'
        '                        </StackPanel>\n'
        '                    </Grid>\n'
        '                </StackPanel>\n\n')
    t = _once(t, '                <!-- VCCC 36: LINK / CHAT options open over the top of the map', chip + '                <!-- VCCC 36: LINK / CHAT options open over the top of the map', 'distance in')
    t = _in_style(t, 'A_Style_StackPanel_Destination', '<Setter Property="HorizontalAlignment" Value="Center"/>',
                  '<Setter Property="HorizontalAlignment" Value="Left"/> <!-- VCCC 43: top-left navi stack, under the GPS chip -->')
    t = _in_style(t, 'A_Style_StackPanel_Destination', '<Setter Property="Margin" Value="0,8,0,0"/>',
                  '<Setter Property="Margin" Value="10,70,0,0"/>')
    t = _in_style(t, 'A_Style_StackPanel_Destination', '<Setter Property="MinHeight" Value="24"/>', '<Setter Property="MinHeight" Value="14"/>')
    # GPS-chip lettering, a size up from the chip's 9
    t = _in_style(t, 'A_Style_FZTextBlock_Destination', '<Setter Property="CapHeight" Value="19"/>',
                  '<Setter Property="CapHeight" Value="12"/>\n                <Setter Property="TrackingAdjust" Value="0.18"/>')
    t = _in_style(t, 'A_Style_FZTextBlock_Destination', '<Setter Property="FontFamily" Value="Horizon_A_tf"/>',
                  '<Setter Property="FontFamily" Value="Horizon_A"/>\n                <Setter Property="Effect" Value="{StaticResource VCCC_Effect_TextEdge}"/>')
    # the game's dark cut-out behind the old centred distance: the chip has its own glass now
    t = _in_style(t, 'A_Style_FZMaterial_MiniMapDestinationCutout', '<Setter Property="Height" Value="150"/>',
                  '<Setter Property="Height" Value="150"/>\n                <Setter Property="Visibility" Value="Collapsed"/> <!-- VCCC 43: the distance chip has its own glass -->')
    # GPS chip: firmware -> bluetooth -> GPS SIGNAL FOUND
    t = _once(t, '            <Style x:Key="VCCC_Style_BootScreen"', chip_styles() + '            <Style x:Key="VCCC_Style_BootScreen"', 'styles')
    old = ('<local:FZTextBlock Text="GPS SIGNAL FOUND" Margin="7,0,0,0" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.24" '
           'Color="#FFFFFFFF" VerticalAlignment="Center"/>')
    S = ' ' * 24
    tb = ''.join(f'{S}    <local:FZTextBlock Style="{{StaticResource {k}}}" Text="{txt}" FontFamily="Horizon_A" CapHeight="9" '
                 f'TrackingAdjust="0.24" Color="#FFFFFFFF" HorizontalAlignment="Left" VerticalAlignment="Center"/>\n' for k, txt in LINES)
    new = (f'<Grid Margin="7,0,0,0" VerticalAlignment="Center"> <!-- VCCC 43: boot line, ends on GPS SIGNAL FOUND -->\n'
           f'{tb}{S}</Grid>')
    t = _once(t, old, new, 'chip text')

    # brand: vibeLiNKv<version> (VERSION file) on the tag and the boot screen; the GPS chips next to it are gone.
    # Horizon_A is Helvetica Now Display Cn Bold (the game's font test menu), so mixed case renders.
    t, k = re.subn(r'Text="VIBECHECK" FontFamily="Horizon_A" CapHeight="(14|22)" TrackingAdjust="0.22"',
                   lambda m: f'Text="{BRAND}" FontFamily="Horizon_A" CapHeight="{m.group(1)}" TrackingAdjust="0.08"', t)
    if k != 4:
        raise SystemExit(f'brand texts: found {k}, expected 4')
    for margin in ('Margin="9,0,0,0"', 'Margin="12,0,0,0"'):
        pat = (r'\n[ \t]*<Grid (?:VerticalAlignment="Center" ' + margin + r'|' + margin + r' VerticalAlignment="Center")>\s*'
               r'<local:FZMaterial [^>]*/>\s*<local:FZTextBlock Text="GPS"[^>]*/>\s*</Grid>')
        t, k = re.subn(pat, '', t)
        if k != 1:
            raise SystemExit(f'GPS chip ({margin}): found {k}')

    # LINK / CHAT options: smaller, tucked under the GPS chip, rows as the same dark-glass chips (was a grey gradient)
    t = _once(t, 'GradientColorA="#E65A5E66" GradientColorB="#E6141418"/> <!-- VCCC 30: ForzaLink options, square, monochrome gradient -->',
              'GradientColorA="#E6050508" GradientColorB="#E6050508"/> <!-- VCCC 43: options as dark-glass chips -->', 'option rows')
    t = _once(t, 'GradientColorA="#F2D8DCE1" GradientColorB="#F24E545C"/> <!-- VCCC 30: selected option, lighter -->',
              'GradientColorA="#F24E545C" GradientColorB="#F24E545C"/> <!-- VCCC 43: selected option, steel -->', 'selected row')
    t = _in_style(t, 'A_Style_FZTextBlock_CommandItemText', '<Setter Property="FontSize" Value="24"/>',
                  '<Setter Property="FontSize" Value="24"/>\n                <Setter Property="Effect" Value="{StaticResource VCCC_Effect_TextEdge}"/> <!-- VCCC 43 -->')
    t = _once(t, '<Grid x:Name="VCCC_Options" Grid.Column="0" Grid.Row="1" Width="{StaticResource A_Double_Map_Width}" Height="216" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="0,40,0,0" ZPanel.ZIndex="7">',
              f'<Grid x:Name="VCCC_Options" Grid.Column="0" Grid.Row="1" Width="{OPTIONS_WIDTH}" Height="216" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="{OPTIONS_LEFT},{OPTIONS_TOP},0,0" ZPanel.ZIndex="7"'
              f' RenderTransformOrigin="0,0"> <!-- VCCC 43: {OPTIONS_SCALE:g}x, under the GPS chip -->\n'
              f'                    <Grid.RenderTransform><ScaleTransform ScaleX="{OPTIONS_SCALE:g}" ScaleY="{OPTIONS_SCALE:g}"/></Grid.RenderTransform>', 'options box')

    # ---- the navi screen: everything inside the map ----
    # projection cap scaled with the wider map, so the camera numbers keep their meaning
    t, k = re.subn(r'(A_Double_MiniMap_MaxiumProjectionSize">)(\d+)(<)', lambda m: f'{m.group(1)}{round(int(m.group(2)) * WIDTH / 480)}{m.group(3)}', t)
    if k != 1:
        raise SystemExit('projection size not found')
    # top-left stack: VIBECHECK GPS tag, GPS chip, distance chip
    t = _once(t, '                      HorizontalAlignment="Left"\n                      VerticalAlignment="Bottom"\n                      Margin="8,0,0,5">',
              '                      HorizontalAlignment="Left"\n                      VerticalAlignment="Top"\n                      Margin="10,10,0,0"> <!-- VCCC 43: top of the navi stack -->', 'label')
    t = _once(t, 'HorizontalAlignment="Right" VerticalAlignment="Top" Margin="0,10,10,0" IsHitTestVisible="False"> <!-- VCCC 36: top-right, clear of the waypoint distance -->',
              'HorizontalAlignment="Left" VerticalAlignment="Top" Margin="10,40,0,0" IsHitTestVisible="False"> <!-- VCCC 43: navi stack, under the tag -->', 'status chip')
    # LINK / CHAT bar into the map: only for the experimental option VCCC-Minimap-NaviLink (LINK_INSIDE)
    if LINK_INSIDE:
        # LINK / CHAT bar: from above the map into its bottom edge
        s = t.index('            <Decorator x:Name="BottomButtons"')
        i = _close(t, s, 'Decorator')
        block = t[s:i]
        t = t[:s] + '            <!-- VCCC 43: LINK / CHAT bar moved into the bottom of the map (see below) -->' + t[i:]
        bar = (block.replace('Width="{StaticResource A_Double_Map_Width}" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,4" Grid.Row="0"',
                             f'Width="{WIDTH - 16}" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="8,0,0,8" Grid.Row="1"', 1)
                  .replace('<Grid Width="{StaticResource A_Double_Map_Width}">', f'<Grid Width="{WIDTH - 16}">', 1))
        if 'Grid.Row="1"' not in bar.split('\n')[0]:
            raise SystemExit('LINK bar attributes not found')
        # last child of the outer grid, so it draws over the map
        j = t.index('\n            <Grid Grid.Row="1">\n') + 1
        k2 = _close(t, j, 'Grid')
        t = t[:k2] + '\n            <!-- VCCC 43: LINK / CHAT bar inside the bottom of the navi screen -->\n' + bar + t[k2:]
    # LINK / CHAT lettering: the navi caps, a touch bigger than the chips, with the black edge
    t = _in_style(t, 'A_Style_FZTextBlock_StatusBase', '<Setter Property="CapHeight" Value="16"/>',
                  '<Setter Property="CapHeight" Value="11"/> <!-- VCCC 43: navi caps -->\n                <Setter Property="TrackingAdjust" Value="0.24"/>')
    t = _in_style(t, 'A_Style_FZTextBlock_StatusBase', '<Setter Property="Effect" Value="{StaticResource A_DropShadowEffect_StatusHud}" />',
                  '<Setter Property="Effect" Value="{StaticResource VCCC_Effect_TextEdge}" />')
    # thin black edge on every white text we draw, so it reads on any background (a tight black halo: the game's own
    # outline effect only appears in its debug screens, drop shadows are what its HUD uses)
    t = _once(t, '<DropShadowEffect x:Key="VCCC_Effect_PinkGlow"',
              '<DropShadowEffect x:Key="VCCC_Effect_TextEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/> <!-- VCCC 43 -->' + chr(10) +
              '            <DropShadowEffect x:Key="VCCC_Effect_PinkGlow"', 'text edge')
    n = 0

    def edge(m):
        nonlocal n
        if 'Effect=' in m.group(0):
            return m.group(0)
        n += 1
        return m.group(0)[:-2].rstrip() + ' Effect="{StaticResource VCCC_Effect_TextEdge}"/>'
    t = re.sub(r'<local:FZTextBlock [^>]*Color="#[0-9A-F]{2}FFFFFF"[^>]*/>', edge, t)
    if n < 5:
        raise SystemExit(f'text edge: only {n} white texts found')
    print(f'  {n} white texts edged')
    return t


OTHER_RIM = '<Resource key="vccc_other_rim">' + chr(10) + '            <DefaultValue resource_key="vccc_col_white" />'


def vehicles(t):
    """42's player icons, minus the white rim under everyone else's grey dot: the dot sprite's own thin black
    outline is the only border left (user, 2026-11-17)."""
    t = m42.vehicles(t)
    t = _once(t, OTHER_RIM, OTHER_RIM.replace('vccc_col_white', 'vccc_col_none') + ' <!-- VCCC 43: no white rim on other players -->',
              'other rim')
    # traffic as tiny black dots: the game tags open-world AI cars is_in_world_car and stock hides them on purpose
    # (vehicle_festival_ai_local has NotFilter is_in_world_car). This group draws exactly those, under the players.
    # Whether that covers civilian traffic or only roaming drivatars only shows in game; if nothing is sent, nothing draws.
    group = (TRAFFIC_GROUP.replace('{SIZE}', f'{TRAFFIC_SIZE * COMP:g}')
             .replace('{RIM}', f'{TRAFFIC_SIZE * TRAFFIC_RIM * COMP:g}'))
    return _once(t, '    <Group name="vehicle_player_remote_plain">', group + '    <Group name="vehicle_player_remote_plain">', 'traffic group')


TRAFFIC_SIZE = 0.14    # black core vs the stock 2x2 dot; with its rim ~0.19, still under other players' 0.25
TRAFFIC_RIM = 1.35     # thin white edge: a white dot this much bigger, drawn just underneath
TRAFFIC_GROUP = '''    <Group name="vehicle_vccc_traffic"> <!-- VCCC 43: traffic / open-world AI as tiny black dots with a thin white edge -->
        <Symbolizer type="icon" sort_order="149" sort_group="vehicle"> <!-- VCCC 43: thin white edge -->
            <TransformScale order="100" resource_key="all_sunrise_dynamic_size_2x2" />
            <TransformScale order="101" value="{RIM}" factor="1" />
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_2x2" />
            <AtlasPos resource_key="pos_remote_player_default" />
            <Texture resource_key="atlas_texture" />
            <ColourPrimary r="255" g="255" b="255" a="230" />
            <ColourSecondary r="255" g="255" b="255" a="230" />
        </Symbolizer>
        <Symbolizer type="icon" sort_order="150" sort_group="vehicle"> <!-- VCCC 43: black core -->
            <TransformScale order="100" resource_key="all_sunrise_dynamic_size_2x2" />
            <TransformScale order="101" value="{SIZE}" factor="1" />
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_2x2" />
            <AtlasPos resource_key="pos_remote_player_default" />
            <Texture resource_key="atlas_texture" />
            <ColourPrimary r="0" g="0" b="0" a="255" />
            <ColourSecondary r="0" g="0" b="0" a="255" />
        </Symbolizer>
        <AndFilter>
            <Filter tag="type" value="vehicle" />
            <Filter tag="game_state" value="free_roam" />
            <Filter tag="is_in_world_car" value="true" />
            <Filter tag="car_controller_state" value="ai" />
            <NotFilter tag="car_state" value="showcase" />
        </AndFilter>
    </Group>

'''


def main():
    global LINK_INSIDE
    configure()
    m35.YOU, m35.FRIEND, m35.OTHER = m37.YOU * COMP, 0.4 * COMP, 0.25 * COMP
    m37.YOU = m37.YOU * COMP
    m37.FRIEND_ARROW = m37.YOU * 0.75
    os.makedirs(W, exist_ok=True)
    for src, dst, mod in JOBS + [NAVILINK]:
        LINK_INSIDE = mod == NAVILINK[2]
        os.makedirs(os.path.join(ROOT, 'mods', mod, 'mediapc'), exist_ok=True)
        zf = os.path.join(B, src)
        args = []
        for entry, fn in [(m34.ENTRY, hud), (m34.VEH, vehicles), (m41.BRIO, m41.brio)]:
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(m34.rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        shutil.copyfile(os.path.join(B, dst), os.path.join(ROOT, 'mods', mod, 'mediapc', 'UI.zip'))
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}; staged in {mod}')


if __name__ == '__main__':
    main()
