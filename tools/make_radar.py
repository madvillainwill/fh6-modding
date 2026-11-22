"""Proximity radar as a compass in the minimap's bottom-left, restyled to match the GPS. Its own loose files in VCCC-DarkMode.

- Position: the game's "Proximity Radar Position" setting RightBottom (the default) docks the radar left-anchored inside
  the minimap's bottom-left corner (A_Hud.xaml: RightBottom -> Left + a margin). The other settings (centre
  left/right/top/bottom, right top) behave as stock, so the game menu still offers an out.
  The game also offsets the radar by code (LocationX/Y on the radar items), relative to the corner it's aligned to,
  so if the radar lands a bit off, change --right / --bottom; nothing else depends on it.
- Look (Controls/HUDProximityBlindspotControl.xaml): a dark glass disc with bezel ticks and a ring (a car inside the
  ring is in range), no sweep. The panel is always drawn while the game shows the radar (no fade with
  RadarBackgroundOpacity). The minimap puts its orbiting N just outside the ring (make_minimap_43 reads RING_* here).
- Colours (Global_Theme_Default.xaml), monochrome: you and friends white, opponents silver, traffic steel grey. The
  blindspot zones warn white when a car is close and red when it's really close. Per-car colour by distance isn't
  possible: radar cars only carry a position, and the UI's converters can't do arithmetic.

Run after tools/make_hud_layout.py (both edit A_Hud.xaml), before tools/make_darkmode_dim.ps1 and
tools/make_darkmode_silver.py and make_darkmode_neon.py call apply() again on their own copies. Safe to rerun.

python -I tools/make_radar.py [--right N] [--bottom N]   (the defaults land the ring at RING_LEFT / RING_BOTTOM)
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
# Compass in the navi screen: RightBottom docks the radar LEFT-anchored inside the minimap's bottom-left corner.
# Measured with left anchoring: the game draws the radar ~342 units left of its dock and a few units up (both x
# scale), so the dock sits 342 x SCALE to the right of where the ring should land. Thanks, Forza.
MAP_LEFT, MAP_BOTTOM = 7, 19   # the minimap block's root margin (HUDAnnaControl)
CORNER = 21    # inset for stuff in the map's bottom corners: the ring's left edge, the FPS counter, the pop-up banner
FPS_CAP, FPS_GAP = 9, 7        # the FPS counter sits in the bottom-left corner, the ring goes above it
# the ring lines up with the telemetry's E-BRAKE row: same 20 in from the map's left (HUD units; the frame adds the
# rest on screen), and its bottom sits just above the FPS counter, which takes E-BRAKE's spot
RING_LEFT = MAP_LEFT + 20                                  # 27
RING_BOTTOM = 45                                           # FPS text (bottom 26.5, cap 9) ends ~39 up, 6 under the ring
SCALE = 0.864  # ring 186 x 0.864 = ~161 units (a fifth smaller so it clears your arrow)
FADE = 0.8     # the whole panel a bit see-through (disc 8C, ring B3, ticks D9 / 73 before the fade)


def _a(alpha, rgb='FFFFFF'):
    return f'#{round(alpha * FADE):02X}{rgb}'
RIGHT = round(RING_LEFT + 342 * SCALE)    # (kept the name: apply()/Silver pass it on) left dock margin
BOTTOM = round(RING_BOTTOM - 10 * SCALE)

# car-type and blindspot colours (Global_Theme_Default.xaml), the same in every theme
THEME = {
    'A_Color_RadarCarType_Player': 'FFFFFFFF',
    'A_Color_RadarCarType_Friendly': 'FFA66BFF',            # violet, like friends on the map
    'A_Color_RadarCarType_Opponent': 'FF78FFC8',            # mint, like everyone else on the map (the radar only knows friend / not friend: convoy-only players are mint too)
    'A_Color_RadarCarType_Traffic': 'FF5A6068',
    'A_Color_RadarCarCloseness_Close': 'B3FFFFFF',          # close: soft white
    'A_Color_RadarCarCloseness_ReallyClose': 'FFC9A6FF',    # really close: light purple (the map's friend colour)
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


def panel():
    S = ' ' * 40
    ticks = ''.join(f'{S}    <Grid RenderTransformOrigin="0.5,0.5"><Grid.RenderTransform><RotateTransform Angle="{k * 30}"/></Grid.RenderTransform>'
                    f'<local:FZMaterial HorizontalAlignment="Center" VerticalAlignment="Top" Width="{2 if k % 3 == 0 else 1.5}" '
                    f'Height="{11 if k % 3 == 0 else 6}" Margin="0,4,0,0" Color="{_a(0xD9) if k % 3 == 0 else _a(0x73)}"/></Grid>\n'
                    for k in range(12))
    line = lambda col, ang: (f'{S}        <local:FZMaterial HorizontalAlignment="Center" VerticalAlignment="Top" Width="2" Height="80" Margin="0,13,0,0" '
                             f'Color="{col}" RenderTransformOrigin="0.5,1">'
                             f'<local:FZMaterial.RenderTransform><RotateTransform Angle="{ang}"/></local:FZMaterial.RenderTransform></local:FZMaterial>\n')
    return (f'{S}<!-- {MARK}: compass in the navi screen (user 2026-11-17): dark glass disc, bezel ticks, ring; no sweep (user 2026-11-17) (tools\\make_radar.py) -->\n'
            f'{S}<Grid x:Name="VCCC_RadarPanel" Width="{{StaticResource A_Radar_Size}}" Height="{{StaticResource A_Radar_Size}}" IsHitTestVisible="False">\n'
            f'{S}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_RadarDisc}}" Color="{_a(0x8C, "000000")}"/>\n'
            f'{ticks}'
            f'{S}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_RadarRing}}" Color="{_a(0xB3)}"/> <!-- {MARK}: the circle: a car inside it is in range -->\n'
            f'{S}</Grid>\n')


def blindspot():
    def fn(t):
        res = ('        <!-- VCCC radar -->\n'
               '        <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_RadarSquare" BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}" CornerRadius="0,0,0,0"/>\n'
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
        t = t[:s] + panel() + t[e:]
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


def theme():
    def fn(t):
        for k, v in THEME.items():
            t, n = re.subn(r'(x:Key="' + k + r'">#)[0-9A-Fa-f]{8}(</Color>)', r'\g<1>' + v + r'\g<2>', t)
            if n != 1:
                raise SystemExit(f'{k}: found {n}')
        return t
    return fn


def apply(mod, right=RIGHT, bottom=BOTTOM, stock=None):
    ui = os.path.join(mod, 'mediapc', 'UI')
    if stock is None:
        stock = zipfile.ZipFile(os.path.join(find_game(None), 'media', 'UI.zip')).read(BLIND)
    _rw(os.path.join(ui, *BLIND.split('/')), blindspot(), raw=stock)
    _rw(os.path.join(ui, 'Scenes', 'Anthem', 'A_Hud.xaml'), hud(right, bottom))
    _rw(os.path.join(ui, 'Resources', 'Anthem', 'Global_Theme_Default.xaml'), theme())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--right", type=int, default=RIGHT, help="LEFT dock margin (the game draws the radar ~342 x scale left of its dock)")
    ap.add_argument("--bottom", type=int, default=BOTTOM, help="dock margin from the bottom (the radar lands ~12 x scale higher)")
    a = ap.parse_args()
    apply(DARKMODE, a.right, a.bottom)
    print(f'radar: docked right {a.right}, bottom {a.bottom}, above the speedo; no box; colours set (VCCC-DarkMode)')


if __name__ == '__main__':
    main()
