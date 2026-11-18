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
SCALE = 1.35   # whole radar incl. car icons (user 2026-11-17: easier to see cars closing in while drifting)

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
    br = ''.join(f'{S}    <local:FZMaterial VerticalAlignment="{v}" HorizontalAlignment="{h}" Width="{w}" Height="{ht}" Color="#FFFFFFFF"/>\n'
                 for v in ('Top', 'Bottom') for h in ('Left', 'Right') for w, ht in ((12, 1.5), (1.5, 12)))   # thin like the map's (x1.35 scale = ~2)
    return (f'{S}<!-- {MARK}: square dark glass like the GPS, white corner brackets, faint rings (tools\\make_radar.py) -->\n'
            f'{S}<Grid x:Name="VCCC_RadarPanel" Width="{{StaticResource A_Radar_Size}}" Height="{{StaticResource A_Radar_Size}}"'
            f' IsHitTestVisible="False">\n'
            f'{S}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_RadarSquare}}" Color="#8A050508"/> <!-- see-through (E6 -> B8 -> 8A) -->\n'
            f'{S}    <local:FZMaterial ImageSource="/ForzaUI;component/Textures/Anthem/HUD/Full_Radar_V1.png" Stretch="Uniform" Color="#33FFFFFF" Margin="8"/>\n'
            f'{S}    <!-- {MARK}: sweep, a faint line turning round the centre every 3 s, with a dimmer trail -->\n'
            f'{S}    <Grid Style="{{StaticResource VCCC_Style_RadarSweep}}" RenderTransformOrigin="0.5,0.5">\n'
            f'{S}        <Grid.RenderTransform><RotateTransform Angle="0"/></Grid.RenderTransform>\n'
            f'{S}        <local:FZMaterial HorizontalAlignment="Center" VerticalAlignment="Top" Width="2" Height="83" Margin="0,10,0,0" Color="#80FFFFFF"/>\n'
            f'{S}        <local:FZMaterial HorizontalAlignment="Center" VerticalAlignment="Top" Width="2" Height="83" Margin="0,10,0,0" Color="#26FFFFFF" RenderTransformOrigin="0.5,1">\n'
            f'{S}            <local:FZMaterial.RenderTransform><RotateTransform Angle="-8"/></local:FZMaterial.RenderTransform>\n'
            f'{S}        </local:FZMaterial>\n'
            f'{S}    </Grid>\n'
            f'{S}    <local:FZMaterial HorizontalAlignment="Center" Width="1" Color="#1FFFFFFF" Margin="0,10,0,10"/>\n'
            f'{S}    <local:FZMaterial VerticalAlignment="Center" Height="1" Color="#1FFFFFFF" Margin="10,0,10,0"/>\n'
            f'{S}    <local:FZMaterial VerticalAlignment="Bottom" Height="2" Color="#59FFFFFF" Margin="22,0,22,0"/>\n'
            f'{S}    <Grid Margin="-1.5">\n{br.replace(S + "    <", S + "        <")}{S}    </Grid>\n'
            f'{S}    <!-- {MARK}: RADAR label, small white letters with a black edge in the top-left corner -->\n'
            f'{S}    <local:FZTextBlock Text="RADAR" FontFamily="Horizon_A" CapHeight="6" TrackingAdjust="0.2" Color="#FFFFFFFF" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="6,5,0,0" Effect="{{StaticResource VCCC_Effect_RadarEdge}}"/>\n'
            f'{S}</Grid>\n')


def blindspot(accent):
    def fn(t):
        res = ('        <!-- VCCC radar -->\n'
               '        <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_RadarSquare" BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}" CornerRadius="0,0,0,0"/>\n'
               '        <DropShadowEffect x:Key="VCCC_Effect_RadarEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/>\n'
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


def hud(left, bottom):
    def fn(t):
        t = re.sub(r'\n *<!-- VCCC radar -->.*?<!-- /VCCC radar -->\n', '', t, flags=re.S)
        t = re.sub(r'\n\s*Margin="\{Binding ProximityRadarPosition, Converter=\{StaticResource VCCC_Converter_RadarPosition_to_Margin\}\}"', '', t)
        res = ('\n        <!-- VCCC radar --> <!-- RightBottom docks the radar in the left column beside the map (tools\\make_radar.py) -->\n'
               '        <Thickness x:Key="VCCC_Thickness_Zero">0</Thickness>\n'
               f'        <Thickness x:Key="VCCC_Thickness_RadarDock">{left},0,0,{bottom}</Thickness>\n'
               '        <local:MappingConverter x:Key="VCCC_Converter_RadarPosition_to_Margin" Default="{StaticResource VCCC_Thickness_Zero}">\n'
               '            <local:MappingConverterEntry Key="{x:Static local:ProximityRadarPositionOptionsEnum.RightBottom}" Value="{StaticResource VCCC_Thickness_RadarDock}"/>\n'
               '        </local:MappingConverter> <!-- /VCCC radar -->\n')
        anchor = '        </local:MappingConverter>\n\n    </Page.Resources>'
        if t.count(anchor) != 1:
            raise SystemExit('A_Hud resources anchor not found')
        t = t.replace(anchor, '        </local:MappingConverter>\n' + res + '\n    </Page.Resources>')
        old = 'RightBottom}" Value="{x:Static HorizontalAlignment.Right}"/>'
        new = 'RightBottom}" Value="{x:Static HorizontalAlignment.Left}"/> <!-- VCCC radar: left column -->'
        if new not in t:
            if t.count(old) != 1:
                raise SystemExit('RightBottom horizontal entry not found')
            t = t.replace(old, new)
        # size: the whole radar (panel, rings, car icons, their spacing) scaled from its bottom-left corner
        t = re.sub(r'(A_Converter_RadarPositionEnum_to_VerticalAlignment\}\}")\n\s*RenderTransformOrigin="0,1"', r'\1', t)
        t = re.sub(r'\n *<Grid\.RenderTransform><ScaleTransform [^>]*/></Grid\.RenderTransform> <!-- VCCC radar scale -->', '', t)
        g = 'VerticalAlignment="{Binding ProximityRadarPosition, Converter={StaticResource A_Converter_RadarPositionEnum_to_VerticalAlignment}}"'
        if t.count(g) != 1:
            raise SystemExit('HUDProximity grid not found')
        t = t.replace(g, g + '\n                      Margin="{Binding ProximityRadarPosition, Converter={StaticResource VCCC_Converter_RadarPosition_to_Margin}}"'
                      + ('\n                      RenderTransformOrigin="0,1"' if SCALE != 1 else ''))
        if SCALE != 1:
            i = t.index('>\n', t.index('x:Name="HUDProximity"')) + 2
            t = (t[:i] + f'                    <Grid.RenderTransform><ScaleTransform ScaleX="{SCALE:g}" ScaleY="{SCALE:g}"/></Grid.RenderTransform>'
                 ' <!-- VCCC radar scale -->\n' + t[i:])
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


def apply(mod, accent=PINK, left=955, bottom=-7, stock=None):
    ui = os.path.join(mod, 'mediapc', 'UI')
    if stock is None:
        stock = zipfile.ZipFile(os.path.join(find_game(None), 'media', 'UI.zip')).read(BLIND)
    _rw(os.path.join(ui, *BLIND.split('/')), blindspot(accent), raw=stock)
    _rw(os.path.join(ui, 'Scenes', 'Anthem', 'A_Hud.xaml'), hud(left, bottom))
    _rw(os.path.join(ui, 'Resources', 'Anthem', 'Global_Theme_Default.xaml'), theme(accent))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--left", type=int, default=955, help="dock margin, HUD units. Measured: the scaled radar lands at dock + (-469, +16). 993 = radar left 524 (map 7..517 + the same 7 gap), bottom 7 like the map")
    ap.add_argument("--bottom", type=int, default=-7, help="dock margin, HUD units: -9 puts the scaled radar bottom at 7, level with the map")
    a = ap.parse_args()
    apply(DARKMODE, PINK, a.left, a.bottom)
    print(f'radar: docked at {a.left},{a.bottom}; square GPS-style panel; colours set (VCCC-DarkMode)')


if __name__ == '__main__':
    main()
