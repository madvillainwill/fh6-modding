"""Minimap build 34: build 33 (working players, stock icons + camera) dressed up like a real GPS, all monochrome.

HUDAnnaControl.xaml changes plus colour-only edits to the stock player icons (camera and filters as build 33):
- Dots: you see-through black; friends / convoy black, everyone else light grey, both with a thin white rim.
- "GPS SIGNAL FOUND" status chip top-left of the map: blinking dot, wide caps, four signal bars.
- North marker: a black square chip with a thin white outline and a white N instead of the game's round icon.
- Sharp white corner brackets on the map frame, like a viewfinder.
- Monochrome everywhere: GPS tag chip and underline white, the glitch split silver, sparks white.
- Region name moved down a little so it clears the status chip.

python -I tools/make_minimap_34.py
"""
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b34')
ENTRY = 'Controls/HUDAnnaControl.xaml'
JOBS = [('UI_33_stockcam.zip', 'UI_34_gps.zip'), ('UI_33n_stockcam_northup.zip', 'UI_34n_gps_northup.zip')]
I20 = ' ' * 20

BLINK = '''
            <!-- VCCC 34: GPS status dot, steady blink -->
            <Style x:Key="VCCC_Style_Blink" TargetType="{x:Type local:FZMaterial}">
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard RepeatBehavior="Forever">
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:0" Value="1"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.7" Value="0.15"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:1.4" Value="1"/>
                                </DoubleAnimationUsingKeyFrames>
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                </Style.Triggers>
            </Style>'''

STATUS = f'''                <!-- VCCC 34: GPS status chip, top-left of the map -->
                <Grid x:Name="VCCC_Status" Grid.Column="0" Grid.Row="1" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="10,10,0,0" IsHitTestVisible="False">
                    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#E6050508" Margin="-7,-5,-7,-5"/>
                    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_StrokeSquare2}}" Color="#59FFFFFF" Margin="-7,-5,-7,-5"/>
                    <StackPanel Orientation="Horizontal" VerticalAlignment="Center">
                        <local:FZMaterial Style="{{StaticResource VCCC_Style_Blink}}" Preset="{{StaticResource VCCC_Preset_Square}}" Width="6" Height="6" Color="#FFFFFFFF" VerticalAlignment="Center"/>
                        <local:FZTextBlock Text="GPS SIGNAL FOUND" Margin="7,0,0,0" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.24" Color="#FFFFFFFF" VerticalAlignment="Center"/>
                        <Grid Margin="9,0,0,0" Width="21" Height="11" VerticalAlignment="Center">
                            <local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="4" Margin="0,0,0,0" Color="#FFFFFFFF"/>
                            <local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="6" Margin="6,0,0,0" Color="#FFFFFFFF"/>
                            <local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="8" Margin="12,0,0,0" Color="#FFFFFFFF"/>
                            <local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="11" Margin="18,0,0,0" Color="#FFFFFFFF"/>
                        </Grid>
                    </StackPanel>
                </Grid>

'''


def corners():
    L, T = 18, 2
    out = [f'{I20}<!-- VCCC 34: sharp white corner brackets on the frame -->',
           f'{I20}<Grid IsHitTestVisible="False" Margin="-2" ZPanel.ZIndex="4">']
    for va in ('Top', 'Bottom'):
        for ha in ('Left', 'Right'):
            out.append(f'{I20}    <local:FZMaterial VerticalAlignment="{va}" HorizontalAlignment="{ha}" Width="{L}" Height="{T}" Color="#FFFFFFFF"/>')
            out.append(f'{I20}    <local:FZMaterial VerticalAlignment="{va}" HorizontalAlignment="{ha}" Width="{T}" Height="{L}" Color="#FFFFFFFF"/>')
    out.append(f'{I20}</Grid>\n')
    return '\n'.join(out) + '\n'


OLD_NORTH = '''                    <local:FZMaterial Width="32" Height="32" VerticalAlignment="Center" HorizontalAlignment="Center" ImageSource="/ForzaUI;component/Textures/Anthem/HUD/ANNA/NorthIndicator.png" RenderTransformOrigin="0.5,0.5" Margin="0,0,0,0">
                        <local:FZMaterial.RenderTransform>
                            <TranslateTransform X="{Binding NorthAngle, ElementName=MiniMapView, Converter={StaticResource A_AnglePositionConverter_NorthX}}"
                                                Y="{Binding NorthAngle, ElementName=MiniMapView, Converter={StaticResource A_AnglePositionConverter_NorthY}}"/>
                        </local:FZMaterial.RenderTransform>
                    </local:FZMaterial>
'''
NEW_NORTH = '''                    <!-- VCCC 34: north marker as a sharp chip -->
                    <Grid Width="22" Height="22" VerticalAlignment="Center" HorizontalAlignment="Center" RenderTransformOrigin="0.5,0.5" IsHitTestVisible="False">
                        <Grid.RenderTransform>
                            <TranslateTransform X="{Binding NorthAngle, ElementName=MiniMapView, Converter={StaticResource A_AnglePositionConverter_NorthX}}"
                                                Y="{Binding NorthAngle, ElementName=MiniMapView, Converter={StaticResource A_AnglePositionConverter_NorthY}}"/>
                        </Grid.RenderTransform>
                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" Color="#F2050508"/>
                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#FFFFFFFF"/>
                        <local:FZTextBlock Text="N" FontFamily="Horizon_A" CapHeight="11" Color="#FFFFFFFF" HorizontalAlignment="Center" VerticalAlignment="Center"/>
                    </Grid>
'''


def edit(t):
    i = t.index('NorthIndicator.png')
    a0 = t.rindex(chr(10), 0, t.rindex('<local:FZMaterial', 0, i)) + 1
    a1 = t.index('</local:FZMaterial>', i) + len('</local:FZMaterial>') + 1
    t = t[:a0] + corners() + NEW_NORTH + t[a1:]
    reps = [
        ('                <!-- vibecheckGPS label: inside the map, bottom-left corner', STATUS + '                <!-- vibecheckGPS label: inside the map, bottom-left corner'),
        ('                                   VerticalAlignment="Top"\n                                   Margin="0,14,0,0"\n',
         '                                   VerticalAlignment="Top"\n                                   Margin="0,40,0,0"\n'),
        ('<DropShadowEffect x:Key="VCCC_Effect_PinkGlow" ShadowDepth="0" BlurRadius="10" Color="#FFFF2BD6"/>',
         '<DropShadowEffect x:Key="VCCC_Effect_PinkGlow" ShadowDepth="0" BlurRadius="10" Color="#FFFF2BD6"/>' + BLINK),
    ]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'expected once, found {t.count(old)}: {old.strip()[:80]!r}')
        t = t.replace(old, new)
    # monochrome: glitch split silver, everything else that was pink goes white
    t = t.replace('Color="#E6FF2BD6"', 'Color="#8CFFFFFF"').replace('Color="#E600E5FF"', 'Color="#59A3AAB3"')
    t = t.replace('Value="#FFFF2BD6"', 'Value="#E6FFFFFF"').replace('Color="#FFFF2BD6" Margin', 'Color="#FFFFFFFF" Margin')
    left = [ln.strip()[:80] for ln in t.split('\n') if 'FF2BD6' in ln and 'VCCC_Effect_PinkGlow' not in ln]
    if left:
        raise SystemExit('pink left: ' + ' | '.join(left))
    return t


VEH = 'MapProfiles/MapIncludes/MapIncludeHudVehicles.xml'
S12 = ' ' * 12


def vehicles(t):
    """Stock player icons, colours only: you = see-through black, friends / convoy = black dot,
    everyone else = light grey, both with a thin white rim (a slightly bigger white dot underneath).
    No filters or groups touched (messing with those is what made players drop out)."""
    res = ('        <!-- VCCC 34: dot colours -->\n'
           '        <Resource Key="vccc_col_friend" r="12" g="12" b="14" a="255" />\n'
           '        <Resource Key="vccc_col_other" r="205" g="208" b="213" a="255" />\n'
           '        <Resource Key="vccc_col_rim" r="255" g="255" b="255" a="255" />\n'
           '        <Resource key="vccc_remote_fill">\n'
           '            <DefaultValue resource_key="vccc_col_other" />\n'
           '            <Value resource_key="vccc_col_friend">\n'
           '                <OrFilter>\n'
           '                    <Filter tag="friend_state" value="friends" />\n'
           '                    <Filter tag="car_state" value="convoy" />\n'
           '                </OrFilter>\n'
           '            </Value>\n'
           '        </Resource>\n')
    reps = [
        ('    </ResourceGroup>\n\n    <Group name="vehicle_player_local_plain">',
         res + '    </ResourceGroup>\n\n    <Group name="vehicle_player_local_plain">'),
        (f'{S12}<AtlasPos resource_key="pos_local_player" />\n{S12}<Texture resource_key="atlas_texture" />\n{S12}<animation event="hide" animation="ghost" />',
         f'{S12}<AtlasPos resource_key="pos_local_player" />\n{S12}<Texture resource_key="atlas_texture" />\n'
         f'{S12}<ColourPrimary r="0" g="0" b="0" a="150" /> <!-- VCCC 34: you, see-through black -->\n'
         f'{S12}<ColourSecondary r="0" g="0" b="0" a="150" />\n'
         f'{S12}<animation event="hide" animation="ghost" />'),
        ('    <Group name="vehicle_player_remote_plain">\n        <Symbolizer type="icon" sort_order="180" >\n'
         f'{S12}<TransformScale order="100" resource_key="remote_player_plain_dynamic_size"/>\n'
         f'{S12}<TransformViewOrientation />\n{S12}<TransformIconPosition order="10000"/>\n'
         f'{S12}<AtlasSlots resource_key="remote_player_plain_atlas_slots" />\n{S12}<Texture resource_key="atlas_texture" />\n'
         f'{S12}<AtlasPos resource_key="remote_player_plain_pos"/>\n'
         f'{S12}<ColourPrimary r="255" g="255" b="255" a="255" />\n{S12}<ColourSecondary r="255" g="255" b="255" a="255" />\n',
         '    <Group name="vehicle_player_remote_plain">\n'
         '        <Symbolizer type="icon" sort_order="179" > <!-- VCCC 34: white rim = a slightly bigger white dot underneath -->\n'
         f'{S12}<TransformScale order="100" resource_key="remote_player_plain_dynamic_size" factor="1.3"/>\n'
         f'{S12}<TransformViewOrientation />\n{S12}<TransformIconPosition order="10000"/>\n'
         f'{S12}<AtlasSlots resource_key="remote_player_plain_atlas_slots" />\n{S12}<Texture resource_key="atlas_texture" />\n'
         f'{S12}<AtlasPos resource_key="remote_player_plain_pos"/>\n'
         f'{S12}<ColourPrimary resource_key="vccc_col_rim" />\n{S12}<ColourSecondary resource_key="vccc_col_rim" />\n'
         f'{S12}<animation event="hide" animation="fade_out" />\n{S12}<animation event="show" animation="fade_in" />\n'
         '        </Symbolizer>\n'
         '        <Symbolizer type="icon" sort_order="180" >\n'
         f'{S12}<TransformScale order="100" resource_key="remote_player_plain_dynamic_size"/>\n'
         f'{S12}<TransformViewOrientation />\n{S12}<TransformIconPosition order="10000"/>\n'
         f'{S12}<AtlasSlots resource_key="remote_player_plain_atlas_slots" />\n{S12}<Texture resource_key="atlas_texture" />\n'
         f'{S12}<AtlasPos resource_key="remote_player_plain_pos"/>\n'
         f'{S12}<ColourPrimary resource_key="vccc_remote_fill" /> <!-- VCCC 34: friends black, others light grey -->\n'
         f'{S12}<ColourSecondary resource_key="vccc_remote_fill" />\n'),
    ]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'vehicles: expected once, found {t.count(old)}: {old.strip()[:70]!r}')
        t = t.replace(old, new)
    return t


def rewrite(zf, entry, fn):
    raw = zipfile.ZipFile(zf).read(entry)
    bom = raw.startswith(b'\xef\xbb\xbf')
    s = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in s else '\n'
    data = (b'\xef\xbb\xbf' if bom else b'') + fn(s.replace('\r\n', '\n')).replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    return data


def main():
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in ((ENTRY, edit), (VEH, vehicles)):
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
