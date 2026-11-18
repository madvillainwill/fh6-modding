"""Proximity radar: docked beside the minimap and restyled to match the GPS. Its own loose files in VCCC-DarkMode.

- Position: the game's "Proximity Radar Position" setting RightBottom (the default) now means "left column, beside the
  bottom of the map" (A_Hud.xaml: RightBottom -> Left + a margin). The other settings (centre left/right/top/bottom,
  right top) behave as stock, so the game menu still offers an out.
  The game also offsets the radar by code (LocationX/Y on the radar items). For RightBottom that offset is relative to
  the corner it is aligned to, so if the radar lands a bit off, change --left / --bottom; nothing else depends on it.
- Look (Controls/HUDProximityBlindspotControl.xaml): the round grey disc becomes a square of dark glass with the
  GPS's sharp white corner brackets, faint range rings and a crosshair, and a small skewed RADAR chip like the GPS tag.
  The panel is always drawn while the game shows the radar (no fade with RadarBackgroundOpacity).
- Colours (Global_Theme_Default.xaml), monochrome: you and friends white, opponents silver, traffic steel grey. The
  blindspot zones warn white when a car is close and red when it's really close. Per-car colour by distance isn't
  possible: radar cars only carry a position, and the UI's converters can't do arithmetic.
- Measured in game (2026-11-17, twice): for RightBottom the game shifts the radar ~347 units left and ~7 up. Dock
  930 / 107 puts it right of the map, left edge lined up with the house banner text (~583), top just under the banner
  (~300; the banner's bottom is at 330). 696 / 7 was inside the map's bottom-right corner.

Run after tools/make_hud_layout.py (both edit A_Hud.xaml), before tools/make_darkmode_dim.ps1 and
tools/make_darkmode_silver.py (Silver calls apply() again with its silver accent). Safe to rerun.

python -I tools/make_radar.py [--left 1051] [--bottom 40]   (dock = wanted spot + 1.35 x the game's offset)
"""
import argparse
import os
import re
import sys
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'gps'))
from make_gps_tiles import find_game  # noqa: E402

DARKMODE = os.path.join(ROOT, 'mods', 'VCCC-DarkMode')
BLIND = 'Controls/HUDProximityBlindspotControl.xaml'
PINK = 'FF2BD6'
MARK = 'VCCC radar'
# Dock above the speedo (1.5x, bottom right; tools/make_hud_layout.py --speedo-scale). Measured: the game draws the
# RightBottom radar ~347 units left of its grid and ~12 up, both times SCALE; scaled from the grid's bottom-right corner
# the radar's right edge lands 587 left of the grid's right edge. Speedo 288 x 1.5 = 432 wide / tall, centre 221 from
# the right edge -> radar right edge 64 from the edge: margin -523. Bottom: speedo top ~427 + 10 gap - 20 -> 417.
# Compass in the navi screen (user 2026-11-17): RightBottom now docks the radar LEFT-anchored inside the minimap's
# bottom-left corner. Measured earlier with left anchoring: the game draws the radar ~342 units left of its dock and a
# few units up (both x scale), so the dock sits 342 x SCALE to the right of where the ring should land.
RING_LEFT, RING_BOTTOM = 17, 17   # where the ring should land: 10 inside the map frame (map block at 7, 7)
SCALE = 0.9    # ring 186 x 0.9 = ~167 units
RIGHT = round(RING_LEFT + 342 * SCALE)    # (kept the name: apply()/Silver pass it on) left dock margin
BOTTOM = round(RING_BOTTOM - 10 * SCALE)

# car-type and blindspot colours (Global_Theme_Default.xaml); {A} = the accent
THEME = {
    'A_Color_RadarCarType_Player': 'FFFFFFFF',
    'A_Color_RadarCarType_Friendly': 'FFFFFFFF',
    'A_Color_RadarCarType_Opponent': 'FFA3AAB3',
    'A_Color_RadarCarType_Traffic': 'FF5A6068',
    'A_Color_RadarCarCloseness_Close': 'B3FFFFFF',          # close: soft white
    'A_Color_RadarCarCloseness_ReallyClose': 'FFFF2A2A',    # really close: red (user, 2026-11-17)
}


def _rw(path, fn, raw=None):
    raw = open(path, 'rb').read() if raw is None else raw
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t2 = fn(t.replace('\r\n', '\n')).replace('\n', nl)
    data = (b'\xef\xbb\xbf' if bom else b'') + t2.encode('utf-8')
    xml.dom.minidom.parseString(data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(data)


def panel(accent):
    S = ' ' * 40
    ticks = ''.join(f'{S}    <Grid RenderTransformOrigin="0.5,0.5"><Grid.RenderTransform><RotateTransform Angle="{k * 30}"/></Grid.RenderTransform>'
                    f'<local:FZMaterial HorizontalAlignment="Center" VerticalAlignment="Top" Width="{2 if k % 3 == 0 else 1.5}" '
                    f'Height="{11 if k % 3 == 0 else 6}" Margin="0,4,0,0" Color="{"#D9FFFFFF" if k % 3 == 0 else "#73FFFFFF"}"/></Grid>\n'
                    for k in range(12))
    line = lambda col, ang: (f'{S}        <local:FZMaterial HorizontalAlignment="Center" VerticalAlignment="Top" Width="2" Height="80" Margin="0,13,0,0" '
                             f'Color="{col}" RenderTransformOrigin="0.5,1">'
                             f'<local:FZMaterial.RenderTransform><RotateTransform Angle="{ang}"/></local:FZMaterial.RenderTransform></local:FZMaterial>\n')
    return (f'{S}<!-- {MARK}: compass in the navi screen (user 2026-11-17): dark glass disc, bezel ticks, sweep with after-images, ring (tools\\make_radar.py) -->\n'
            f'{S}<Grid x:Name="VCCC_RadarPanel" Width="{{StaticResource A_Radar_Size}}" Height="{{StaticResource A_Radar_Size}}" IsHitTestVisible="False">\n'
            f'{S}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_RadarDisc}}" Color="#8C050508"/>\n'
            f'{ticks}'
            f'{S}    <Grid Style="{{StaticResource VCCC_Style_RadarSweep}}" RenderTransformOrigin="0.5,0.5">\n'
            f'{S}        <Grid.RenderTransform><RotateTransform Angle="0"/></Grid.RenderTransform>\n'
            + line('#1FFFFFFF', -14) + line('#4DFFFFFF', -7) +
            f'{S}        <local:FZMaterial HorizontalAlignment="Center" VerticalAlignment="Top" Width="2" Height="80" Margin="0,13,0,0" Color="#CCFFFFFF"/>\n'
            f'{S}    </Grid>\n'
            f'{S}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_RadarRing}}" Color="#B3FFFFFF"/> <!-- {MARK}: the circle: a car inside it is in range -->\n'
            f'{S}</Grid>\n')


def blindspot(accent):
    def fn(t):
        res = ('        <!-- VCCC radar -->\n'
               '        <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_RadarSquare" BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}" CornerRadius="0,0,0,0"/>\n'
               '        <DropShadowEffect x:Key="VCCC_Effect_RadarEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/>\n'
               '        <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_RadarRing" CornerRadius="93" Thickness="1.5"/>\n'
               '        <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_RadarDisc" BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}" CornerRadius="93,93,93,93"/>\n'
               '        <Style x:Key="VCCC_Style_RadarSweep" TargetType="{x:Type Grid}">\n'
               '            <Style.Triggers>\n'
               '                <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
               '                    <local:BeginUIStoryboard>\n'
               '                        <local:UIStoryboard RepeatBehavior="Forever">\n'
               '                            <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(RotateTransform.Angle)">\n'
               '                                <LinearDoubleKeyFrame KeyTime="0:0:0" Value="0"/>\n'
               '                                <LinearDoubleKeyFrame KeyTime="0:0:3" Value="360"/>\n'
               '                            </DoubleAnimationUsingKeyFrames>\n'
               '                        </local:UIStoryboard>\n'
               '                    </local:BeginUIStoryboard>\n'
               '                </EventTrigger>\n'
               '            </Style.Triggers>\n'
               '        </Style>\n')
        t = t.replace('        <Thickness x:Key="A_Radar_Thickness">2</Thickness>\n',
                      '        <Thickness x:Key="A_Radar_Thickness">2</Thickness>\n' + res, 1)
        s = t.index('<FZMaterial x:Name="RadarBackground"')
        s = t.rindex('\n', 0, s) + 1
        e = t.index('</FZMaterial>', t.index('x:Name="RadarBorder"')) + len('</FZMaterial>\n')
        t = t[:s] + panel(accent) + t[e:]
        if t.count('VCCC_RadarPanel') != 1 or 'VCCC_Preset_RadarSquare" BasedOn' not in t:
            raise SystemExit('blindspot edit failed')
        return t
    return fn


def _grid_end(t, start):
    """Index just past the </Grid> closing the <Grid ...> at start."""
    depth = 0
    for m in re.finditer(r'<Grid(?=[\s>/])[^>]*?(/?)>|</Grid>', t[start:]):   # not <Grid.RenderTransform>
        if m.group(0).startswith('</'):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(1):
            depth += 1
    raise SystemExit('unclosed Grid')


def hud(right, bottom):
    def fn(t):
        t = re.sub(r'\n *<!-- VCCC radar -->.*?<!-- /VCCC radar -->\n', '', t, flags=re.S)
        t = re.sub(r'\n\s*Margin="\{Binding ProximityRadarPosition, Converter=\{StaticResource VCCC_Converter_RadarPosition_to_Margin\}\}"', '', t)
        res = ('\n        <!-- VCCC radar --> <!-- RightBottom docks the radar as a compass in the minimap\'s bottom-left (tools\\make_radar.py) -->\n'
               '        <Thickness x:Key="VCCC_Thickness_Zero">0</Thickness>\n'
               f'        <Thickness x:Key="VCCC_Thickness_RadarDock">{right},0,0,{bottom}</Thickness>\n'
               '        <local:MappingConverter x:Key="VCCC_Converter_RadarPosition_to_Margin" Default="{StaticResource VCCC_Thickness_Zero}">\n'
               '            <local:MappingConverterEntry Key="{x:Static local:ProximityRadarPositionOptionsEnum.RightBottom}" Value="{StaticResource VCCC_Thickness_RadarDock}"/>\n'
               '        </local:MappingConverter> <!-- /VCCC radar -->\n')
        anchor = '        </local:MappingConverter>\n\n    </Page.Resources>'
        if t.count(anchor) != 1:
            raise SystemExit('A_Hud resources anchor not found')
        t = t.replace(anchor, '        </local:MappingConverter>\n' + res + '\n    </Page.Resources>')
        # left-anchored (compass in the minimap's bottom-left)
        t = t.replace('RightBottom}" Value="{x:Static HorizontalAlignment.Right}"/>',
                      'RightBottom}" Value="{x:Static HorizontalAlignment.Left}"/> <!-- VCCC radar: left column -->', 1)
        if t.count('RightBottom}" Value="{x:Static HorizontalAlignment.Left}"/> <!-- VCCC radar: left column -->') != 1:
            raise SystemExit('RightBottom horizontal entry not found')
        # size: the whole radar (panel, rings, car icons, their spacing) scaled from its bottom-left corner
        t = re.sub(r'(A_Converter_RadarPositionEnum_to_VerticalAlignment\}\}")\n\s*RenderTransformOrigin="[01],1"', r'\1', t)
        t = re.sub(r'\n *<Grid\.RenderTransform><ScaleTransform [^>]*/></Grid\.RenderTransform> <!-- VCCC radar scale -->', '', t)
        g = 'VerticalAlignment="{Binding ProximityRadarPosition, Converter={StaticResource A_Converter_RadarPositionEnum_to_VerticalAlignment}}"'
        if t.count(g) != 1:
            raise SystemExit('HUDProximity grid not found')
        t = t.replace(g, g + '\n                      Margin="{Binding ProximityRadarPosition, Converter={StaticResource VCCC_Converter_RadarPosition_to_Margin}}"'
                      + ('\n                      RenderTransformOrigin="0,1"' if SCALE != 1 else ''))   # scale from the bottom-left corner
        if SCALE != 1:
            i = t.index('>\n', t.index('x:Name="HUDProximity"')) + 2
            t = (t[:i] + f'                    <Grid.RenderTransform><ScaleTransform ScaleX="{SCALE:g}" ScaleY="{SCALE:g}"/></Grid.RenderTransform>'
                 ' <!-- VCCC radar scale -->\n' + t[i:])
        # drawn after the minimap so the map doesn't cover it
        anna = '<Grid x:Name="HUDAnnaAndSpeedometerAndConvertibleAndLoadingSpinner">'
        if t.index('x:Name="HUDProximity"') < t.index(anna):
            s = t.rindex('\n', 0, t.index('<Grid x:Name="HUDProximity"')) + 1
            e = _grid_end(t, t.index('<Grid x:Name="HUDProximity"'))
            e = t.index('\n', e) + 1
            block = t[s:e]
            t = t[:s] + t[e:]
            a0 = t.index(anna)
            a1 = t.index('\n', _grid_end(t, a0)) + 1
            t = t[:a1] + '\n' + block + t[a1:]
        return t
    return fn


def theme(accent):
    def fn(t):
        for k, v in THEME.items():
            t, n = re.subn(r'(x:Key="' + k + r'">#)[0-9A-Fa-f]{8}(</Color>)', r'\g<1>' + v.format(A=accent) + r'\g<2>', t)
            if n != 1:
                raise SystemExit(f'{k}: found {n}')
        return t
    return fn


def apply(mod, accent=PINK, right=RIGHT, bottom=BOTTOM, stock=None):
    ui = os.path.join(mod, 'mediapc', 'UI')
    if stock is None:
        stock = zipfile.ZipFile(os.path.join(find_game(None), 'media', 'UI.zip')).read(BLIND)
    _rw(os.path.join(ui, *BLIND.split('/')), blindspot(accent), raw=stock)
    _rw(os.path.join(ui, 'Scenes', 'Anthem', 'A_Hud.xaml'), hud(right, bottom))
    _rw(os.path.join(ui, 'Resources', 'Anthem', 'Global_Theme_Default.xaml'), theme(accent))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--right", type=int, default=RIGHT, help="LEFT dock margin (the game draws the radar ~342 x scale left of its dock)")
    ap.add_argument("--bottom", type=int, default=BOTTOM, help="dock margin from the bottom (the radar lands ~12 x scale higher)")
    a = ap.parse_args()
    apply(DARKMODE, PINK, a.right, a.bottom)
    print(f'radar: docked right {a.right}, bottom {a.bottom}, above the speedo; no box; colours set (VCCC-DarkMode)')


if __name__ == '__main__':
    main()
