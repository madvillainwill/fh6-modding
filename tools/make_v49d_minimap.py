"""v4.9d on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

- ForzaLink option rows look exactly like the GPS / COMMS chips above them: same black box, same grey edge, same
  23-unit height, same lettering (Horizon A, cap 9, tracking 0.24, white, text edge), left-aligned, 2 apart. The key
  (number / pad button) moves to the left, into a 13-unit square where the chips have their little white square
  (the 6-unit marker is too small to read a digit in). The game draws that key itself: a white keycap with a dark
  digit on keyboard, the pad glyph on a controller. Picked row = the edge goes white, nothing else. No 0.7x scale
  any more: the rows sit in the stack at chip size.
- Minimap players: no more see-through dot under the randoms' arrows, arrow only (friends never had one).
- Pause / world map: everybody else's arrow half the size of yours (free roam and event players), and the far
  players (other session, were discs) get the same turning arrow. If the game sends no heading for those, they
  point north.
- Pause / world map icons (not players) another quarter smaller: same keys and groups make_map_v49.py scaled.
- Minimap routes (yours and the group's) a quarter thinner: a hud-only route_line_size after the stock ones.
  The game really draws 7 m (the second stock group has a typo'd restriction, so it applies everywhere), so 5.25.

After a rebuild run this after make_v49c_minimap.py. set_minimap_arrows.py still finds every line it reads.

python -I tools/make_v49d_minimap.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_map_v49 as mv  # noqa: E402

P = 'MapProfiles/MapIncludes/'
ANNA = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9d'
CHIP_BG = '#E6050508'       # the GPS / COMMS chip box
CHIP_EDGE = '#59FFFFFF'     # their grey edge
ICONS = 0.75                # pause / world map icons, on top of the x0.5 they already have
ROUTE = 7 * 0.75            # minimap route width in metres


def style_span(t, key):
    s = t.find(f'<Style x:Key="{key}"')
    if s < 0 or t.count(f'<Style x:Key="{key}"') != 1:
        raise SystemExit(f'{ANNA}: style {key} found {t.count(chr(34) + key + chr(34))} times')
    s = t.rfind('\n', 0, s) + 1
    e = t.index('</Style>', s) + len('</Style>')
    return s, e


def swap_style(t, key, new):
    s, e = style_span(t, key)
    return t[:s] + new + t[e:]


BG = f'''            <Style x:Key="A_Style_FZMaterial_CommandItem_Background"
                TargetType="{{x:Type local:FZMaterial}}">
                <Setter Property="Preset" Value="{{StaticResource VCCC_Preset_Square}}"/> <!-- {MARK}: the chips' black box -->
                <Setter Property="Color" Value="{CHIP_BG}"/>
            </Style>'''

EDGE = f'''            <Style x:Key="A_Style_FZMaterial_CommandItem_Outline"
                TargetType="{{x:Type local:FZMaterial}}">
                <Setter Property="Preset" Value="{{StaticResource VCCC_Preset_StrokeSquare2}}"/> <!-- {MARK}: the chips' grey edge -->
                <Setter Property="Color" Value="{CHIP_EDGE}"/>
                <Style.Triggers>
                    <DataTrigger Binding="{{Binding IsLocked}}" Value="True">
                        <Setter Property="Color" Value="{{StaticResource A_Color_HUDAnnaControl_Locked}}"/>
                    </DataTrigger>
                    <DataTrigger Binding="{{Binding IsSelected}}" Value="True">
                        <Setter Property="Color" Value="#FFFFFFFF"/> <!-- picked row: the edge goes white -->
                    </DataTrigger>
                </Style.Triggers>
            </Style>'''

TEXT = f'''            <Style x:Key="A_Style_FZTextBlock_AutoScrollCommandItem"
                TargetType="{{x:Type local:FZTextBlock}}"
                BasedOn="{{StaticResource A_Style_FZTextBlock_HudMedium}}"> <!-- {MARK}: chip lettering -->
                <Setter Property="FontFamily" Value="Horizon_A" />
                <Setter Property="CapHeight" Value="9"/>
                <Setter Property="TrackingAdjust" Value="0.24"/>
                <Setter Property="Color" Value="#FFFFFFFF"/>
                <Setter Property="Effect" Value="{{StaticResource VCCC_Effect_TextEdge}}"/>
                <Setter Property="TextWrapping" Value="NoWrap"/>
                <Setter Property="VerticalAlignment" Value="Center"/>
                <Setter Property="HorizontalAlignment" Value="Left"/>
                <Setter Property="TextAlignment" Value="Left"/>
                <Setter Property="ClipToBounds" Value="False" />
                <Setter Property="AutoScroll" Value="{{StaticResource A_AutoScrollSettings_AnnaSpeechItems}}" />
                <Setter Property="AutoScroll.AllowScrolling" Value="True"/>
                <Setter Property="Stretch" Value="None" />
                <Setter Property="MaxWidth" Value="177"/>
                <Style.Triggers>
                    <DataTrigger Binding="{{Binding IsLocked}}" Value="True">
                        <Setter Property="Color" Value="{{StaticResource A_Color_HUDAnnaControl_Locked}}"/>
                    </DataTrigger>
                </Style.Triggers>
            </Style>'''

KEY_OLD = '''                            <local:ControllerButtonControl x:Name="ControllerButton"
                                DockPanel.Dock="Right"
                                Style="{StaticResource A_Style_ControllerButtonControl_CommandItem}"
                                Margin="8,0,0,0"
                                Command="{Binding AnnaItemActivationCommand}"
                                SupportsControllerInput="True"
                                Visibility="Visible"
                                VerticalAlignment="Center"/>
'''
KEY_NEW = f'''                            <Viewbox DockPanel.Dock="Left" Width="13" Height="13" Stretch="Uniform" VerticalAlignment="Center" Margin="0,0,3,0"> <!-- {MARK}: the key sits where the chips have their square -->
                                <local:ControllerButtonControl x:Name="ControllerButton"
                                    Style="{{StaticResource A_Style_ControllerButtonControl_CommandItem}}"
                                    Command="{{Binding AnnaItemActivationCommand}}"
                                    SupportsControllerInput="True"
                                    Visibility="Visible"
                                    VerticalAlignment="Center"/>
                            </Viewbox>
'''

ANNA_EDITS = [
    # the row: chip height, 2 apart, no quick-chat icon column, box edge to edge
    ('<Grid x:Name="RootContainer" Height="41" MinWidth="0"', f'<Grid x:Name="RootContainer" Height="23" Margin="0,0,0,2" MinWidth="0"', 1),
    ('''                        <ColumnDefinition Width="*"/>
                        <ColumnDefinition Width="38"/>
                    </Grid.ColumnDefinitions>

                    <Grid x:Name="RightIcon" Grid.Column="1" Margin="-10,-10,0,-10"
                          Visibility="{Binding Source, Converter={StaticResource A_Converter_CommunicationCommandSourceToVisibility}}">''',
     '''                        <ColumnDefinition Width="*"/>
                        <ColumnDefinition Width="0"/>
                    </Grid.ColumnDefinitions>

                    <Grid x:Name="RightIcon" Grid.Column="1" Margin="-10,-10,0,-10"
                          Visibility="Collapsed"> <!-- the chips have no icon on the right -->''', 1),
    ('<Grid Grid.Column="0" Margin="18,0,0,0">', '<Grid Grid.Column="0" Margin="0">', 1),
    ('<local:FZMaterial Style="{StaticResource A_Style_FZMaterial_CommandItem_Background}" Margin="0,0,1,0"/>',
     '<local:FZMaterial Style="{StaticResource A_Style_FZMaterial_CommandItem_Background}"/>', 1),
    (KEY_OLD, KEY_NEW, 1),
    ('''                                            Width="13"
                                            Height="16"
                                            Margin="0,0,8,0"''', '''                                            Width="10"
                                            Height="12"
                                            Margin="0,0,4,0"''', 1),
    # key 4 in from the box (centred on the chips' square), text 20 in like theirs, 7 clear on the right
    ('<Setter Property="HorizontalAlignment" Value="Right"/>\n                <Setter Property="VerticalAlignment" Value="Center"/>\n                <Setter Property="Margin" Value="13,0,11,0"/> <!-- navi v4.6: was 73 -->',
     '<Setter Property="HorizontalAlignment" Value="Stretch"/>\n                <Setter Property="VerticalAlignment" Value="Center"/>\n                <Setter Property="Margin" Value="4,0,7,0"/>', 1),
    ('<Setter Property="Margin" Value="13,0,11,0"/>', '<Setter Property="Margin" Value="4,0,7,0"/>', 2),
    # the list: no black frame round it, chip width, no 0.7x
    ('\n                                                    <local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#FF000000" Margin="16,-2,36,-2"/>', '', 1),
    ('''<Grid x:Name="VCCC_Options" Width="347" Height="216" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,82,0,0" ZPanel.ZIndex="12" RenderTransformOrigin="0,0"> <!-- navi v4.9: 0.7x, in LINK's slot (2 under COMMS) -->
                        <Grid.RenderTransform><ScaleTransform ScaleX="0.7" ScaleY="0.7"/></Grid.RenderTransform>
''', f'''<Grid x:Name="VCCC_Options" Width="204" Height="151" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,82,0,0" ZPanel.ZIndex="12" RenderTransformOrigin="0,0"> <!-- {MARK}: rows are chips, 2 under COMMS -->
''', 1),
    ('<StackPanel Style="{StaticResource A_Style_StackPanel_CommandOptions}" VerticalAlignment="Top" Width="347">',
     '<StackPanel Style="{StaticResource A_Style_StackPanel_CommandOptions}" VerticalAlignment="Top" Width="204" Margin="0">', 1),
]

DISC = '''            <ColourPrimary resource_key="vccc_pm_tint" /> <!-- the disc: violet or light grey -->
            <ColourSecondary resource_key="vccc_pm_tint" />
            <DynamicSnapSize resource_key="sunrise_snap_size_4x4" />
            <TransformScale order="100" resource_key="remote_player_dynamic_size" />
            <TransformScale value="~scale" factor="1" />
            <TransformTranslate x="~dynamic_pos_x" z="~dynamic_pos_y" />
            <TransformViewOrientation />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="remote_player_atlas_slots" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="remote_player_pos"/>'''
FAR_ARROW = f'''            <ColourPrimary resource_key="vccc_pm_tint" /> <!-- {MARK}: same arrow as everyone else (no heading sent = points north) -->
            <ColourSecondary resource_key="vccc_pm_tint" />
            <DynamicSnapSize resource_key="sunrise_snap_size_4x4" />
            <TransformScale order="100" resource_key="vccc_full_size_4x4" />
            <TransformScale value="~scale" factor="1" /><TransformScale value="0.25" factor="1" />
            <TransformTranslate x="~dynamic_pos_x" z="~dynamic_pos_y" />
            <TransformIconOrientation order="150" />
            <TransformIconPosition order="10000"/>
            <AtlasSlots resource_key="atlas_4x4" />
            <Texture resource_key="atlas_texture" />
            <AtlasPos resource_key="pos_local_player"/>'''

MAP_EDITS = {
    'MapIncludeHudVehicles.xml': [
        ('<DefaultValue resource_key="vccc_col_smoke" /> <!-- the dot under their arrow, same see-through black -->',
         f'<DefaultValue resource_key="vccc_col_none" /> <!-- {MARK}: no dot under their arrow, just the arrow -->', 1),
    ],
    'MapIncludeMainVehicles.xml': [
        ('''            <TransformScale order="100" resource_key="minimap_vehicle_dynamic_size_4x4" />
            <TransformScale value="~scale" factor="1" /><TransformScale value="0.6" factor="1" /> <!-- VCCC 43: arrow size -->''',
         f'''            <TransformScale order="100" resource_key="vccc_full_size_4x4" />
            <TransformScale value="~scale" factor="1" /><TransformScale value="0.25" factor="1" /> <!-- {MARK}: half your size -->''', 1),
        ('<TransformScale value="~scale" factor="1" /><TransformScale value="0.5" factor="1" /><TransformTranslate x="~dynamic_pos_x" z="~dynamic_pos_y" />',
         '<TransformScale value="~scale" factor="1" /><TransformScale value="0.25" factor="1" /><TransformTranslate x="~dynamic_pos_x" z="~dynamic_pos_y" /> <!-- half your size -->', 1),
        (DISC, FAR_ARROW, 1),
        ('<!-- friends and convoy violet, everyone else see-through black -->', '<!-- friends and convoy violet, everyone else light grey -->', 1),
    ],
    'MapIncludeRoutes.xml': [
        ('''    <ResourceGroup profile_track_restruction="expansion_two">
        <Resource key="route_line_size" value="7" />
    </ResourceGroup>
''', f'''    <ResourceGroup profile_track_restruction="expansion_two">
        <Resource key="route_line_size" value="7" />
    </ResourceGroup>
    <ResourceGroup profile_type_restriction="hud"> <!-- {MARK}: minimap routes a quarter thinner (the 7 above is the one the game uses) -->
        <Resource key="route_line_size" value="{ROUTE:g}" />
    </ResourceGroup>
''', 1),
    ],
}


def icons(t):
    """Pause / world map icon sizes x0.75: the same groups and keys make_map_v49.py scaled by 0.5."""
    base = '<ResourceGroup>\n        <Resource key="vccc_full_size_1x1" value="14.5"'
    main = '<ResourceGroup profile_type_restriction="main">'
    pause = '<ResourceGroup profile_type_restriction="pause">'
    brio = '<ResourceGroup profile_type_restriction="pause" profile_track_restriction="brio">'
    t, n1 = mv.scale_keys(t, base, mv.SIZES + mv.DECOR, ICONS, mv.SIZES)
    t, n2 = mv.scale_keys(t, main, mv.DECOR, ICONS, ['milestone_icon_size_default'])
    t, n3 = mv.scale_keys(t, pause, mv.SIZES + mv.DECOR, ICONS, mv.SIZES)
    t, n4 = mv.scale_keys(t, brio, ['shadow_offset'], ICONS, ['shadow_offset'])
    t = mv.add_after_open(t, pause, [f'<!-- {MARK}: world + pause map icons x{ICONS:g} again (base, main, pause groups) -->'])
    return t, (n1, n2, n3, n4)


def load(zf, names, f):
    name = names[f.lower()]
    raw = zf.read(name)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    return name, bom, nl, t.replace('\r\n', '\n')


def apply(t, edits, f):
    for old, new, n in edits:
        if t.count(old) != n:
            raise SystemExit(f'{f}: "{old.strip()[:70]}" found {t.count(old)} times, want {n}')
        t = t.replace(old, new)
    return t


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    names = {n.lower(): n for n in zf.namelist()}
    jobs = [(ANNA, None)] + [(P + f, e) for f, e in MAP_EDITS.items()] + [(P + 'MapIncludeSharedResources.xml', 'icons')]
    tmp = tempfile.mkdtemp()
    args, notes = [], []
    for f, edits in jobs:
        name, bom, nl, t = load(zf, names, f)
        if MARK in t:
            sys.exit(f'make_v49d_minimap: already applied ({f})')
        if f == ANNA:
            t = swap_style(t, 'A_Style_FZMaterial_CommandItem_Background', BG)
            t = swap_style(t, 'A_Style_FZMaterial_CommandItem_Outline', EDGE)
            t = swap_style(t, 'A_Style_FZTextBlock_AutoScrollCommandItem', TEXT)
            t = apply(t, ANNA_EDITS, f)
        elif edits == 'icons':
            t, n = icons(t)
            notes.append(f'icon keys scaled base/main/pause/pause-brio {n}')
        else:
            t = apply(t, edits, f)
        data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
        xml.dom.minidom.parseString(data)
        out = os.path.join(tmp, os.path.basename(f))
        open(out, 'wb').write(data)
        args.append(f'{name}={out}')
    zf.close()
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o] + args, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: {len(args)} files updated in {zpath}; ' + '; '.join(notes))


if __name__ == '__main__':
    main()
