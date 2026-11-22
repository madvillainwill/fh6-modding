"""Telemetry, General page: one neat table on a dark glass panel, sitting exactly where the minimap is.

    TELEMETRY
    [steering: the game's range arc + pointer, white]
    GEAR / SPEED / RPM / G-FORCE
    POWER / TORQUE / BOOST
    GAS                  100%
    BRAKE                  0%
    CLUTCH                 0%
    E-BRAKE                0%

The game hides the HUD while telemetry is open, so the map's spot is free: same left and bottom edges as the map
(7 / 19 HUD units from the screen corner, HUD and pages share one unit), scaled so it's exactly as wide as the map
(460). It comes out roughly 640 tall, a bit under the map's 660, so width is the limit.

Same look as the rest of the HUD: lettered like the ViBELiNK wordmark (Horizon A, tracking 0.08, black text edge;
values are FastTextBlocks, which have no tracking, so they just get the font, white and the edge), #8C dark glass,
thin rules.
The other telemetry pages are stock.

It lives inside the game's own GeneralPanel, so it shows whenever the telemetry overlay is on that page. My first
go sat outside that panel with auto-sized text and only the steering ever showed up, so this one copies how the
game's panel does it: same data context, same text style, fixed-width value boxes.

The pedal values are the game's finished text (strings, not numbers), so they stay numbers. Suspension travel is a
real 0-1 number (the stock suspension page draws its bars from it), so that one gets bars, same progress-bar setup
as the game's, just thin and white.

Edits VCCC-DarkMode's loose Scenes/Anthem/A_Telemetry.xaml in place (safe to rerun). --themes does the same edit
on the other live theme folders (they all ship the same A_Telemetry), so nothing has to be rebuilt after.

python -I tools/make_telemetry.py [--left -65] [--bottom -113] [--scale 1.6788] [--shift-x -986.2] [--themes]
"""
import argparse
import os
import re
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Telemetry.xaml')
P = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', REL)
THEMES = ['VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']   # the live ones
MARK = 'vibeLiNK telemetry'
PANEL_W = 274          # panel width in table units: x 2.0985 = 575, the map frame's width (460 x 1.25)
MAP_H_UNITS = 825      # the map frame's height in HUD units (660 x 1.25): the panel matches it, so its top meets the frame line
TAG_IN_X = 10.9375     # the ViBELiNK tag / GPS chips sit 7 x 1.25 x 1.25 in from the map's left edge (HUD units)...
TAG_IN_Y = 9.375       # ...and 6 x 1.25 x 1.25 down from its top: the title and rows use the same insets
BRACKET_LEN = 22.5     # the map's white corner brackets: 18 x 2 map units, x 1.25
BRACKET_TH = 2.5
WHEEL = 132            # steering wheel diameter (table units)
HERO_TOP = 8           # gap under the title
HERO_H = 196           # wheel + four meters
HERO_GAP = 10          # wheel to meters (meter text needs ~88 for 'E-BRAKE 100.0%'; this leaves ~98)
METER_H = 49           # one pedal meter row
METER_PAD = 8
ICON = 18              # pedal icon box
ICON_GAP = 5
ROW_H = 22             # SPEED / RPM / ... rows
MAP_W = 460            # the minimap's width in HUD units (A_Double_Map_Width in the staged HUDAnnaControl; height 660)
P_ = 'local:FZMaterialPresetRoundtangle'
PS_ = 'local:FZMaterialPresetRoundtangleStroke'


def _bar_style(key, fill):
    return (f'        <Style x:Key="{key}" TargetType="{{x:Type ProgressBar}}">\n'
            '            <Setter Property="Focusable" Value="False"/>\n'
            '            <Setter Property="Minimum" Value="0"/>\n'
            '            <Setter Property="Maximum" Value="100"/>\n'
            '            <Setter Property="Height" Value="6"/>\n'
            '            <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="{x:Type ProgressBar}"><Grid>'
            '<Border Background="{TemplateBinding Background}" x:Name="PART_Track"/>'
            f'<Grid HorizontalAlignment="Left" x:Name="PART_Indicator" ClipToBounds="True"><local:FZMaterial Preset="{{StaticResource {fill}}}" Color="#FFFFFFFF" HorizontalAlignment="Left" Width="{{Binding ActualWidth, ElementName=PART_Track}}"/></Grid>'
            '</Grid></ControlTemplate></Setter.Value></Setter>\n'
            '        </Style>\n')


def _pct_chains():
    # "45.0%" -> 45. Stock never does this exact thing, so four chains: the % swapped for nothing or for a space (in
    # case an empty Replace counts as null), times TargetType on its own entry after the strip or on the strip entry
    # itself (stock doesn't settle whether TargetType converts an entry's input or its output).
    out = []
    for key, rep in (('Strip', ''), ('StripSp', ' ')):
        out.append(f'        <local:StringSubstitutionConverter x:Key="VCCC_Converter_{key}"><local:StringSubstitution Find="%" Replace="{rep}"/></local:StringSubstitutionConverter>\n')
    for n, (key, after) in enumerate((('Strip', True), ('Strip', False), ('StripSp', True), ('StripSp', False))):
        first = f'<MultiConverterEntry Converter="{{StaticResource VCCC_Converter_{key}}}"' + ('/>' if after else ' TargetType="Double"/>')
        mid = '<MultiConverterEntry Converter="{LinearTransformConverter Scale=1}" TargetType="Double"/>' if after else ''
        out.append(f'        <MultiConverter x:Key="VCCC_Converter_Pct{n}">{first}{mid}<MultiConverterEntry Converter="{{Clamp Min=0, Max=100}}"/></MultiConverter>\n')
    return out


RESOURCES = (
    f'        <DropShadowEffect x:Key="VCCC_Effect_TeleEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/> <!-- {MARK} resources -->\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleGlass" CornerRadius="0" GradientAngle="-90" GradientColorA="#B3000000" GradientColorB="#66000000"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleSquare" CornerRadius="0"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleRule" CornerRadius="0" GradientAngle="0" GradientColorA="#80FFFFFF" GradientColorB="#00FFFFFF"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleSpoke" CornerRadius="2" GradientAngle="-90" GradientColorA="#FFB9BEC5" GradientColorB="#FF6B7178"/>\n'
    f'        <{PS_} x:Key="VCCC_Preset_TeleRim" CornerRadius="{WHEEL / 2:g}" Thickness="{round(WHEEL * 0.093, 2):g}" GradientAngle="-90" GradientColorA="#FFF2F4F6" GradientColorB="#FF6B7178"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleHub" CornerRadius="{round(WHEEL * 0.18, 2):g}"/>\n'
    f'        <{PS_} x:Key="VCCC_Preset_TeleHubRing" CornerRadius="{round(WHEEL * 0.18, 2):g}" Thickness="1.5"/>\n'
    f'        <{PS_} x:Key="VCCC_Preset_TeleIconRing" CornerRadius="{ICON / 2:g}" Thickness="1.6"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleIconDisc" CornerRadius="4"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleIconDot" CornerRadius="1.5"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleFillLight" CornerRadius="0" GradientAngle="0" GradientColorA="#FF6B7178" GradientColorB="#FFFFFFFF"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleFillRed" CornerRadius="0" GradientAngle="0" GradientColorA="#FF7A1414" GradientColorB="#FFFF3B3B"/>\n'
    + _bar_style('VCCC_Style_TeleMeterLight', 'VCCC_Preset_TeleFillLight')
    + _bar_style('VCCC_Style_TeleMeterRed', 'VCCC_Preset_TeleFillRed')
    # pedal text "45.0%" -> 45: drop the %, then to a number. Two chains (see meter() in table()).
    + ''.join(_pct_chains())
    + f'        <!-- /{MARK} -->\n')


def close_of(t, start):
    """index just past the </Grid> that closes the <Grid at start"""
    depth = 0
    for m in re.finditer(r'<Grid(?=[\s>/])[^>]*?(/?)>|</Grid>', t[start:]):
        if m.group(0).startswith('</'):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(1):
            depth += 1
    raise SystemExit('unclosed Grid')


def table(left, bottom, scale, shift_x, shift_y, top_pad=0):
    """The panel, in table units (x scale = HUD units). Same box as the map frame (575 x 825 HUD units at 1.25), same
    white corner brackets, insets that line the title up with the ViBELiNK tag (10.94 in / 9.38 down)."""
    S = ' ' * 20
    I = S + ' ' * 8
    J = I + ' ' * 4
    K = J + ' ' * 4
    f = lambda v: f'{round(v, 2):g}'
    pw, ph = PANEL_W, round(MAP_H_UNITS / scale, 2)
    ix, iy = TAG_IN_X / scale, TAG_IN_Y / scale
    w = pw - 2 * ix                                  # inner width
    br_len, br_th = BRACKET_LEN / scale, BRACKET_TH / scale
    edge = 'Effect="{StaticResource VCCC_Effect_TeleEdge}"'
    lab = f'FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.08" Color="#B3FFFFFF" VerticalAlignment="Center" {edge}'
    head = f'FontFamily="Horizon_A" CapHeight="10" TrackingAdjust="0.08" Color="#FFFFFFFF" {edge}'
    val = f'Style="{{StaticResource A_Style_TextBlock_TelemetryDefault}}" FontSize="15" TextAlignment="Right" FontFamily="Horizon_A" Color="#FFFFFFFF" {edge}'
    gear = f'Style="{{StaticResource A_Style_TextBlock_TelemetryDefault}}" FontSize="27" TextAlignment="Center" FontFamily="Horizon_A" Color="#FFFFFFFF" {edge}'
    # the game's own rows put the value in Tag and show it through the template (TemplateBinding); a plain Text binding
    # only refreshed when you flipped pages, so every value here goes through the same route
    live = lambda b, extra='', tpl='VCCC_Template_TeleValue': f'<ContentControl Tag="{{Binding {b}}}" Template="{{StaticResource {tpl}}}" {extra}/>'

    def rule(top=6, bot=6):
        return f'{I}<local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleRule}}" Color="#FFFFFFFF" Height="1" Margin="0,{top},0,{bot}"/>\n'

    def row(name, b, unit=None):
        if unit:
            gap = 'Margin="5,0,0,0"'
            v = f'<StackPanel Orientation="Horizontal" HorizontalAlignment="Right">{live(b)}{live(unit, gap)}</StackPanel>'
        else:
            v = live(b, 'HorizontalAlignment="Right"')
        return (f'{I}<Grid Height="{ROW_H}">\n'
                f'{I}    <local:FZTextBlock Text="{name}" {lab} HorizontalAlignment="Left"/>\n'
                f'{I}    {v}\n'
                f'{I}</Grid>\n')

    # ---- the wheel: rim (stroke ring with a top-lit gradient), three spokes, hub, amber 12 o'clock stripe.
    # It turns with SteeringAngle through the game's own converter (the old pointer's route: proven). Gear sits on the
    # hub and doesn't turn.
    D = WHEEL
    rim = D * 0.093
    centred = 'HorizontalAlignment="Center" VerticalAlignment="Center"'
    top_right = 'HorizontalAlignment="Right" VerticalAlignment="Top"'
    wheel = (f'{J}<Grid Width="{D}" Height="{D}" HorizontalAlignment="Left" VerticalAlignment="Center" x:Name="Grid_SteeringIndicatorContainer">\n'   # the stock name: the page's code may look it up
             f'{J}    <Grid RenderTransformOrigin="0.5,0.5">\n'
             f'{J}        <Grid.RenderTransform><RotateTransform Angle="{{Binding SteeringAngle, Converter={{StaticResource A_Converter_TelemetrySteering}}}}"/></Grid.RenderTransform>\n'
             f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleSpoke}}" Color="#FFFFFFFF" Width="{f(D - 2 * rim + 2)}" Height="{f(D * 0.085)}" HorizontalAlignment="Center" VerticalAlignment="Center"/>\n'
             f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleSpoke}}" Color="#FFFFFFFF" Width="{f(D * 0.1)}" Height="{f(D / 2 - rim + 1)}" HorizontalAlignment="Center" VerticalAlignment="Bottom" Margin="0,0,0,{f(rim - 1)}"/>\n'
             f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleRim}}" Color="#FFFFFFFF"/>\n'
             f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleSquare}}" Color="#FFFFB000" Width="{f(D * 0.06)}" Height="{f(rim)}" HorizontalAlignment="Center" VerticalAlignment="Top"/>\n'
             f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleHub}}" Color="#FF16181B" Width="{f(D * 0.36)}" Height="{f(D * 0.36)}" HorizontalAlignment="Center" VerticalAlignment="Center"/>\n'
             f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleHubRing}}" Color="#66FFFFFF" Width="{f(D * 0.36)}" Height="{f(D * 0.36)}" HorizontalAlignment="Center" VerticalAlignment="Center"/>\n'
             f'{J}    </Grid>\n'
             f'{J}    {live("Gear", centred, "VCCC_Template_TeleGear")}\n'
             f'{J}</Grid>\n')

    # ---- pedal meters: little icon, name + value, a bar under them. The pedal values come from the game as finished
    # text ("45.0%"), so each bar is drawn four times, through the four chains in _pct_chains(). The bars are opaque and
    # identical, so if several work you just see one; if none does, the bar stays empty and the number still shows.
    def ring(inner):
        return (f'<Grid Width="{ICON}" Height="{ICON}">'
                f'<local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleIconRing}}" Color="#E6FFFFFF"/>{inner}</Grid>')

    letter = lambda ch: (f'<local:FZTextBlock Text="{ch}" FontFamily="Horizon_A" CapHeight="8" Color="#E6FFFFFF" '
                         f'HorizontalAlignment="Center" VerticalAlignment="Center"/>')
    sq = 'Preset="{StaticResource VCCC_Preset_TeleSquare}"'
    icons = {
        # fuel pump: body, dark window, hose up the right side, nozzle hook
        'gas': (f'<Grid Width="{ICON}" Height="{ICON}">'
                f'<local:FZMaterial {sq} Color="#E6FFFFFF" Width="9" Height="14" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="2,0,0,1"/>'
                f'<local:FZMaterial {sq} Color="#FF16181B" Width="5" Height="4" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="4,0,0,9"/>'
                f'<local:FZMaterial {sq} Color="#E6FFFFFF" Width="1.6" Height="9" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="13.5,0,0,4"/>'
                f'<local:FZMaterial {sq} Color="#E6FFFFFF" Width="3.6" Height="1.6" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="11.5,0,0,12.4"/>'
                f'<local:FZMaterial {sq} Color="#E6FFFFFF" Width="3" Height="1.6" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="11,0,0,4"/>'
                f'</Grid>'),
        'brake': ring(letter('!')),                     # brake warning (!)
        # clutch plate: ring, inner disc, dark centre
        'clutch': ring(f'<local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleIconDisc}}" Color="#E6FFFFFF" Width="8" Height="8" HorizontalAlignment="Center" VerticalAlignment="Center"/>'
                       f'<local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleIconDot}}" Color="#FF16181B" Width="3" Height="3" HorizontalAlignment="Center" VerticalAlignment="Center"/>'),
        'ebrake': ring(letter('P')),                    # parking brake (P)
    }

    def meter(name, b, icon, style):
        bar = lambda conv, bg: (f'<ProgressBar Style="{{StaticResource {style}}}" Background="{bg}" '
                                f'Value="{{Binding {b}, Converter={{StaticResource {conv}}}}}" VerticalAlignment="Bottom"/>')
        return (f'{K}<Grid Height="{METER_H}">\n'
                f'{K}    <Grid.ColumnDefinitions><ColumnDefinition Width="{ICON + ICON_GAP}"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>\n'
                f'{K}    <Grid VerticalAlignment="Center" HorizontalAlignment="Left">{icons[icon]}</Grid>\n'
                f'{K}    <Grid Grid.Column="1" Margin="0,{METER_PAD},0,{METER_PAD}">\n'
                f'{K}        <local:FZTextBlock Text="{name}" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.08" Color="#B3FFFFFF" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="0,3,0,0" {edge}/>\n'
                f'{K}        {live(b, top_right)}\n'
                + ''.join(f'{K}        {bar("VCCC_Converter_Pct" + str(n), "#26FFFFFF" if n == 0 else "Transparent")}\n' for n in range(4)) +
                f'{K}    </Grid>\n'
                f'{K}</Grid>\n')

    meters = (f'{J}<StackPanel Grid.Column="2" VerticalAlignment="Center">\n'
              + meter('GAS', 'AccelMeter', 'gas', 'VCCC_Style_TeleMeterLight')
              + meter('BRAKE', 'BrakeMeter', 'brake', 'VCCC_Style_TeleMeterRed')
              + meter('CLUTCH', 'ClutchMeter', 'clutch', 'VCCC_Style_TeleMeterLight')
              + meter('E-BRAKE', 'HandBrakeMeter', 'ebrake', 'VCCC_Style_TeleMeterRed')
              + f'{J}</StackPanel>\n')

    bracket = lambda h, v: (f'{I}<local:FZMaterial {sq} Color="#FFFFFFFF" Width="{f(br_len)}" Height="{f(br_th)}" HorizontalAlignment="{h}" VerticalAlignment="{v}"/>\n'
                            f'{I}<local:FZMaterial {sq} Color="#FFFFFFFF" Width="{f(br_th)}" Height="{f(br_len)}" HorizontalAlignment="{h}" VerticalAlignment="{v}"/>\n')

    return (f'{S}<!-- {MARK}: one panel on dark glass, right where the minimap sits (tools\\make_telemetry.py) -->\n'
            f'{S}<Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{left:g},0,0,{bottom:g}" IsHitTestVisible="False">\n'
            # the margins park the table in the page box's bottom-left corner; this shift carries it out to the
            # map's spot at the real screen corner (the installer bakes it per screen). It's on a wrapper with no scale, so it's plain units.
            f'{S}    <Grid.RenderTransform><TranslateTransform X="{shift_x:g}" Y="{shift_y:g}"/></Grid.RenderTransform> <!-- {MARK}: shift -->\n'
            f'{S}<Grid Width="{f(pw)}" Height="{f(ph)}">\n'
            f'{S}    <Grid.LayoutTransform><ScaleTransform ScaleX="{scale:g}" ScaleY="{scale:g}"/></Grid.LayoutTransform>\n'
            f'{S}    <Grid.Resources>\n'
            f'{S}        <ControlTemplate x:Key="VCCC_Template_TeleValue" TargetType="ContentControl">\n'
            f'{S}            <local:FastTextBlock Text="{{TemplateBinding Tag}}" {val}/>\n'
            f'{S}        </ControlTemplate>\n'
            f'{S}        <ControlTemplate x:Key="VCCC_Template_TeleGear" TargetType="ContentControl">\n'
            f'{S}            <local:FastTextBlock Text="{{TemplateBinding Tag}}" {gear}/>\n'
            f'{S}        </ControlTemplate>\n'
            f'{S}    </Grid.Resources>\n'
            f'{S}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleGlass}}" Color="#FFFFFFFF"/> <!-- dark glass, a touch darker at one end -->\n'
            f'{S}    <Grid Margin="{f(-br_th)}"> <!-- the map frame\'s white corner brackets -->\n'
            + bracket('Left', 'Top') + bracket('Right', 'Top') + bracket('Left', 'Bottom') + bracket('Right', 'Bottom')
            + f'{S}    </Grid>\n'
            f'{S}    <Grid Margin="{f(ix)},{f(iy)},{f(ix)},{f(iy)}">\n'
            f'{S}        <Grid.RowDefinitions><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/><RowDefinition Height="*"/><RowDefinition Height="Auto"/></Grid.RowDefinitions>\n'
            f'{S}        <local:FZTextBlock Text="TELEMETRY" {head} HorizontalAlignment="Left" VerticalAlignment="Top"/>\n'
            f'{S}        <Grid Grid.Row="1" Height="{HERO_H}" Margin="0,{HERO_TOP},0,0">\n'
            f'{S}            <Grid.ColumnDefinitions><ColumnDefinition Width="{WHEEL}"/><ColumnDefinition Width="{HERO_GAP}"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>\n'
            + wheel + meters
            + f'{S}        </Grid>\n'
            f'{S}        <StackPanel Grid.Row="3">\n'
            + rule(0, 4) + row('SPEED', 'Speed', unit='SpeedUnit') + row('RPM', 'RPM') + row('G-FORCE', 'GForce')
            # tyre temps / pressures barely move outside a race, so the engine readouts from the stock page instead
            + rule() + row('POWER', 'EnginePower') + row('TORQUE', 'EngineTorque') + row('BOOST', 'Boost')
            + f'{S}        </StackPanel>\n'
            f'{S}    </Grid>\n'
            f'{S}</Grid>\n'
            f'{S}</Grid> <!-- /{MARK} -->\n')


def quiet_page_one(t):
    """Page 1 shows nothing but the table: in every page state / transition that brings the General page in, the
    page-name pill (Menu, with its arrows) and the button hints (BottomBar) go to opacity 0 instead of 1. The other
    pages still bring them back. Opacity only, so the buttons keep working. The pill's backing follows Menu."""
    def anim(block, name):
        return re.search(r'<DoubleAnimationUsingKeyFrames Storyboard\.TargetName="' + name + r'"[^>]*>.*?</DoubleAnimationUsingKeyFrames>', block, re.S)

    n = 0

    def fix(m):
        nonlocal n
        sb = m.group(0)
        g = anim(sb, 'GeneralPanel')
        if not g or re.findall(r'Value="([0-9.]+)"', g.group(0))[-1] != '1':
            return sb
        for name in ('Menu', 'BottomBar'):
            a = anim(sb, name)
            if a:
                sb = sb[:a.start()] + re.sub(r'Value="[0-9.]+"', 'Value="0"', a.group(0)) + sb[a.end():]
        n += 1
        return sb

    t = re.sub(r'<Storyboard x:Key="A_Storyboard_[A-Za-z_]+">.*?</Storyboard>', fix, t, flags=re.S)
    if n < 2:
        raise SystemExit(f'page states bringing in General: found {n}')
    pill = 'Style="{StaticResource A_Style_FZMaterial_FlatPanel_HeaderPill}"'
    if 'Opacity="{Binding Opacity, ElementName=Menu}"' not in t:
        if t.count(pill) != 1:
            raise SystemExit('header pill not found')
        t = t.replace(pill, pill + '\n                                  Opacity="{Binding Opacity, ElementName=Menu}"', 1)
    print(f'  page 1 clean: pill + button hints hidden in {n} state(s)')
    return t


def main():
    ap = argparse.ArgumentParser()
    # The telemetry page is a 1920x1080 box in the middle of the screen, scaled like everything else by the UI
    # scale (66% here). The margins below put the table's corner 7 in / 19 up from the box's bottom-left corner
    # (the stock grid keeps 72 / 132), the same gaps the minimap keeps from its corner. The render shift then moves
    # it left / down across the empty band between the box and the screen edge, so it lands on the map's spot.
    # Bands at UI scale 66%: 3840x1600 = 1003.6 / 278.2, 16:9 = 494.5 / 278.2. The side shift is 17.4 less than the
    # band: in game the HUD keeps a bit more room on the left than the map's 7, so the map frame really sits ~25 px in
    # and the table lined up 17 px left of it. So -986.2 (the default here) and -477.1 on 16:9. Mod-Menu's $Screens
    # bakes them (x negative = left).
    ap.add_argument('--left', type=float, default=-65, help='left margin inside the page grid (grid keeps 72: -65 = 7 from the box edge)')
    ap.add_argument('--bottom', type=float, default=-113, help='bottom margin inside the page grid (grid keeps 132: -113 = 19 from the box edge)')
    ap.add_argument('--scale', type=float, default=round(MAP_W * 1.25 / PANEL_W, 4), help='panel size (default: as wide as the 1.25x map)')
    ap.add_argument('--shift-x', type=float, default=-986.2, help='render shift left = minus (side band - 17.4) in units (installer bakes it per screen)')
    ap.add_argument('--shift-y', type=float, default=278.2, help='render shift down = bottom band in units')
    ap.add_argument('--top-pad', type=float, default=0, help='ignored now: the panel is as tall as the map frame')
    ap.add_argument('--themes', action='store_true', help='also edit the other live theme folders in place')
    a = ap.parse_args()
    for path in [P] + ([os.path.join(ROOT, 'mods', m, REL) for m in THEMES] if a.themes else []):
        build(path, a)


def build(P, a):
    raw = open(P, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\r\n' if '\r\r\n' in t else ('\r\n' if '\r\n' in t else '\n')
    t = t.replace('\r\r\n', '\n').replace('\r\n', '\n')
    # my first version: a separate cluster at the end of the page, stock panel hidden
    t = re.sub(r'\n *<!-- ' + MARK + r': slim white cluster.*?<!-- /' + MARK + r' -->', '', t, flags=re.S)
    t = t.replace('x:Name="GeneralPanel" Visibility="Collapsed">', 'x:Name="GeneralPanel">')
    # resources (fresh each run)
    t = re.sub(r'\n *<DropShadowEffect x:Key="VCCC_Effect_TeleEdge".*?<!-- /' + MARK + r' -->', '', t, flags=re.S)
    if t.count('    <Page.Resources>\n') != 1:
        raise SystemExit('Page.Resources not found')
    t = t.replace('    <Page.Resources>\n', '    <Page.Resources>\n' + RESOURCES, 1)
    # the General panel: full height of the page (stock: a centred 614-tall box), my table instead of its two columns
    k = t.index('x:Name="GeneralPanel"')
    g = t.rindex('<Grid', 0, k)
    head_end = t.index('>', k) + 1
    head = re.sub(r'\s*Height="614"', '', t[g:head_end])
    end = close_of(t, g)
    t = t[:g] + head + '\n' + table(a.left, a.bottom, a.scale, a.shift_x, a.shift_y, a.top_pad) + ' ' * 16 + '</Grid>' + t[end:]
    t = quiet_page_one(t)
    if t.count('x:Name="Grid_SteeringIndicatorContainer"') != 1 or t.count('<!-- /' + MARK + ' -->') != 2:
        raise SystemExit('telemetry edit failed')
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    try:
        xml.dom.minidom.parseString(data)
    except Exception as e:
        try:
            xml.dom.minidom.parseString(raw)
        except Exception:
            print(f'(not strict XML, same as before: {e})')
        else:
            raise SystemExit(f'output no longer parses: {e}')
    open(P, 'wb').write(data)
    print(f'wrote {P}: panel left {a.left:g}, bottom {a.bottom:g}, scale {a.scale:g} ({PANEL_W * a.scale:.1f} x {MAP_H_UNITS:g}), shift {a.shift_x:g},{a.shift_y:g}')


if __name__ == '__main__':
    main()
