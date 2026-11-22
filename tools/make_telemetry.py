"""Telemetry, General page: one dark glass panel where the minimap sits: MOMO-style wheel (gear on the horn button), pedal text rows, H-pattern gear gate, readouts.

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
WHEEL = 112            # steering wheel diameter (table units)
WHEEL_CELL = 112       # the wheel's column
RIM = 11               # rim thickness
HUB = 38               # horn button diameter
HERO_TOP = 8           # gap under the title
HERO_H = 112           # wheel, gear gate beside it
HERO_GAP = 10          # wheel to gate area
GATE_H = 56            # H-pattern gate (drawn at GATE_SCALE)
GATE_SCALE = 1.3
ROW_H = 21.5           # THROTTLE / SPEED / POWER ... rows (title 24 + wheel 112 + 3 rules 31 + 10 rows 215 = 382 of 384)
MAP_W = 460            # the minimap's width in HUD units (A_Double_Map_Width in the staged HUDAnnaControl; height 660)
P_ = 'local:FZMaterialPresetRoundtangle'
PS_ = 'local:FZMaterialPresetRoundtangleStroke'


GATE_X0, GATE_DX = 8, 26
GATE_TOP, GATE_MID, GATE_BOT = 8, 26, 44
GATE_COLS = 4          # my 7-speed: 1 3 5 7 over 2 4 6 R


def _gate_spots():
    # no N: the game's gear text only shows N for a blink mid-shift, never while you sit in neutral
    spots = {'R': (GATE_X0 + 3 * GATE_DX, GATE_BOT)}
    for g in range(1, 8):
        spots[str(g)] = (GATE_X0 + (g - 1) // 2 * GATE_DX, GATE_TOP if g % 2 else GATE_BOT)
    return spots


def _gate_style():
    # the amber ring sits on whichever gate spot matches the gear text (plain string compares; hidden for anything else)
    trig = ''.join(f'                <DataTrigger Binding="{{Binding Gear}}" Value="{g}"><Setter Property="Opacity" Value="1"/>'
                   f'<Setter Property="Margin" Value="{x - 7.5:g},{y - 7.5:g},0,0"/></DataTrigger>\n' for g, (x, y) in _gate_spots().items())
    return ('        <Style x:Key="VCCC_Style_TeleGateKnob" TargetType="{x:Type Grid}"> <!-- gear gate: ring on the current gear -->\n'
            '            <Setter Property="Opacity" Value="0"/>\n'
            '            <Style.Triggers>\n' + trig +
            '            </Style.Triggers>\n'
            '        </Style>\n')


RESOURCES = (
    f'        <DropShadowEffect x:Key="VCCC_Effect_TeleEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/> <!-- {MARK} resources -->\n'
    # the wheel turns 4x the game's own pointer (Scale 91): at 2x it still matched a 540-degree wheel, 4x reads like 1080
    f'        <local:LinearTransformConverter x:Key="VCCC_Converter_TeleWheel" Scale="364"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleGlass" CornerRadius="0" GradientAngle="-90" GradientColorA="#B3000000" GradientColorB="#66000000"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleSquare" CornerRadius="0"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleRule" CornerRadius="0" GradientAngle="0" GradientColorA="#80FFFFFF" GradientColorB="#00FFFFFF"/>\n'
    # the wheel, MOMO style: black leather rim with a stitch line, brushed silver spokes with drilled holes, black horn button
    f'        <{PS_} x:Key="VCCC_Preset_TeleRim" CornerRadius="{WHEEL / 2:g}" Thickness="{RIM}" GradientAngle="-90" GradientColorA="#FF3A3C41" GradientColorB="#FF0B0C0E"/>\n'
    f'        <{PS_} x:Key="VCCC_Preset_TeleStitch" CornerRadius="{WHEEL / 2 - RIM + 1.6:g}" Thickness="0.7"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleSpoke" CornerRadius="1.5" GradientAngle="-90" GradientColorA="#FFE6E9ED" GradientColorB="#FF878D94"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleHole" CornerRadius="1.7"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleHub" CornerRadius="{HUB / 2:g}" GradientAngle="-90" GradientColorA="#FF26282C" GradientColorB="#FF0B0C0E"/>\n'
    f'        <{PS_} x:Key="VCCC_Preset_TeleHubRing" CornerRadius="{HUB / 2:g}" Thickness="1.5"/>\n'
    f'        <{P_} x:Key="VCCC_Preset_TeleGateDot" CornerRadius="6.5"/>\n'
    f'        <{PS_} x:Key="VCCC_Preset_TeleGateRing" CornerRadius="7.5" Thickness="1.6"/>\n'
    + _gate_style()
    + f'        <!-- /{MARK} -->\n')


# The MOMO block wordmark, measured off the game's own badge mask (cars/_library/Textures.zip,
# mfr_partsbrands/swatches/momo_005_alpha): 475 x 96 px, M O M O, all straight blocks, so plain rectangles draw it.
MOMO_W, MOMO_H = 475, 96


def _momo_rects():
    rects = []
    for ox, letter in ((0, 'M'), (138, 'O'), (241, 'M'), (378, 'O')):
        if letter == 'M':   # top bar + three legs (two slots open at the bottom)
            rects += [(ox, 0, 131, 36), (ox, 0, 35, 96), (ox + 48, 0, 35, 96), (ox + 96, 0, 35, 96)]
        else:               # a block with a square hole (28-67 across, 30-65 down)
            rects += [(ox, 0, 97, 30), (ox, 66, 97, 30), (ox, 0, 28, 96), (ox + 67, 0, 30, 96)]
    return rects


def momo_logo(ind, width, color='#FFF2F4F6'):
    s = width / MOMO_W
    body = ''.join(f'{ind}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleSquare}}" Color="{color}" Width="{w}" Height="{h}" '
                   f'HorizontalAlignment="Left" VerticalAlignment="Top" Margin="{x},{y},0,0"/>\n' for x, y, w, h in _momo_rects())
    return (f'{ind}<Grid Width="{MOMO_W}" Height="{MOMO_H}" HorizontalAlignment="Center" VerticalAlignment="Center"> <!-- MOMO wordmark -->\n'
            f'{ind}    <Grid.LayoutTransform><ScaleTransform ScaleX="{s:.5f}" ScaleY="{s:.5f}"/></Grid.LayoutTransform>\n'
            + body + f'{ind}</Grid>\n')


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
    head = f'FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.08" Color="#FFFFFFFF" {edge}'   # ends before the FPS line (x ~146 px)
    val = f'Style="{{StaticResource A_Style_TextBlock_TelemetryDefault}}" FontSize="15" TextAlignment="Right" FontFamily="Horizon_A" Color="#FFFFFFFF" {edge}'
    # the game's own rows put the value in Tag and show it through the template (TemplateBinding); a plain Text binding
    # only refreshed when you flipped pages, so every value here goes through the same route
    live = lambda b, extra='', tpl='VCCC_Template_TeleValue': f'<ContentControl Tag="{{Binding {b}}}" Template="{{StaticResource {tpl}}}" {extra}/>'

    def rule(top=6, bot=6):
        return f'{I}<local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleRule}}" Color="#FFFFFFFF" Height="1" Margin="0,{top},0,{bot}"/>\n'

    def row(name, b, unit=None, tpl='VCCC_Template_TeleValue'):
        if unit:
            gap = 'Margin="5,0,0,0"'
            v = f'<StackPanel Orientation="Horizontal" HorizontalAlignment="Right">{live(b)}{live(unit, gap)}</StackPanel>'
        else:
            v = live(b, 'HorizontalAlignment="Right"', tpl)
        return (f'{I}<Grid Height="{ROW_H}">\n'
                f'{I}    <local:FZTextBlock Text="{name}" {lab} HorizontalAlignment="Left"/>\n'
                f'{I}    {v}\n'
                f'{I}</Grid>\n')

    # ---- the wheel, JDM MOMO style, with MOMO lettering on the horn button. It all turns with SteeringAngle through
    # the game's own converter (the old pointer's route: proven). The gear shows on the gate beside it.
    D, C = WHEEL, WHEEL_CELL
    mid = C / 2
    centred = 'HorizontalAlignment="Center" VerticalAlignment="Center"'
    sq = 'Preset="{StaticResource VCCC_Preset_TeleSquare}"'
    at = lambda x, y, w_, h_: f'Width="{f(w_)}" Height="{f(h_)}" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="{f(x)},{f(y)},0,0"'

    r_in = D / 2 - RIM                       # spokes run from the hub to the rim's inner edge
    sw, bw = D * 0.075, D * 0.09             # side spoke height, bottom spoke width
    holes = ''
    for r in (HUB / 2 + 6.5, HUB / 2 + 13, HUB / 2 + 19.5):
        if r + 2 < r_in:
            for (x, y) in ((mid - r, mid), (mid + r, mid), (mid, mid + r)):
                holes += f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleHole}}" Color="#FF0B0C0E" {at(x - 1.7, y - 1.7, 3.4, 3.4)}/>\n'
    wheel = (f'{J}<Grid Width="{C}" Height="{C}" HorizontalAlignment="Left" VerticalAlignment="Center" x:Name="Grid_SteeringIndicatorContainer">\n'   # the stock name: the page's code may look it up
             f'{J}    <Grid RenderTransformOrigin="0.5,0.5">\n'
             f'{J}        <Grid.RenderTransform><RotateTransform Angle="{{Binding SteeringAngle, Converter={{StaticResource VCCC_Converter_TeleWheel}}}}"/></Grid.RenderTransform>\n'
             + f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleSpoke}}" Color="#FFFFFFFF" {at(mid - r_in - 0.5, mid - sw / 2, 2 * r_in + 1, sw)}/>\n'
             f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleSpoke}}" Color="#FFFFFFFF" {at(mid - bw / 2, mid, bw, r_in + 0.5)}/>\n'
             + holes
             + f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleRim}}" Color="#FFFFFFFF" {at(mid - D / 2, mid - D / 2, D, D)}/>\n'
             f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleStitch}}" Color="#59FFFFFF" {at(mid - r_in - 1.6, mid - r_in - 1.6, 2 * r_in + 3.2, 2 * r_in + 3.2)}/>\n'
             f'{J}        <local:FZMaterial {sq} Color="#FFFFB000" {at(mid - 3, mid - D / 2, 6, RIM)}/>\n'
             f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleHub}}" Color="#FFFFFFFF" {at(mid - HUB / 2, mid - HUB / 2, HUB, HUB)}/>\n'
             f'{J}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleHubRing}}" Color="#99C9CED4" {at(mid - HUB / 2, mid - HUB / 2, HUB, HUB)}/>\n'
             + momo_logo(f'{J}        ', HUB * 0.74)
             + f'{J}    </Grid>\n'
             f'{J}</Grid>\n')

    # ---- H-pattern gate: 1 3 5 7 over 2 4 6 R; an amber ring marks the gear (8+ gears: no ring)
    gate_w = GATE_X0 * 2 + (GATE_COLS - 1) * GATE_DX
    line = lambda x, y, w_, h_: f'{K}    <local:FZMaterial {sq} Color="#59FFFFFF" {at(x, y, w_, h_)}/>\n'
    gate = (f'{J}<Grid Grid.Column="2" Width="{gate_w:g}" Height="{GATE_H}" HorizontalAlignment="Center" VerticalAlignment="Center">\n'
            f'{K}    <Grid.LayoutTransform><ScaleTransform ScaleX="{GATE_SCALE:g}" ScaleY="{GATE_SCALE:g}"/></Grid.LayoutTransform>\n'
            + line(GATE_X0, GATE_MID - 0.7, (GATE_COLS - 1) * GATE_DX, 1.4)
            + ''.join(line(GATE_X0 + c * GATE_DX - 0.7, GATE_TOP, 1.4, GATE_BOT - GATE_TOP) for c in range(GATE_COLS)))
    for g, (x, y) in _gate_spots().items():
        gate += (f'{K}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleGateDot}}" Color="#FF141517" {at(x - 6.5, y - 6.5, 13, 13)}/>\n'
                 f'{K}    <Grid {at(x - 6.5, y - 6.5, 13, 13)}><local:FZTextBlock Text="{g}" FontFamily="Horizon_A" CapHeight="{5.5 if len(g) > 1 else 6.5}" Color="#CCFFFFFF" HorizontalAlignment="Center" VerticalAlignment="Center"/></Grid>\n')
    gate += (f'{K}    <Grid Width="15" Height="15" HorizontalAlignment="Left" VerticalAlignment="Top" Style="{{StaticResource VCCC_Style_TeleGateKnob}}">\n'
             f'{K}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleGateRing}}" Color="#FFFFB000"/>\n'
             f'{K}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleGateRing}}" Color="#40FFB000" Margin="2"/>\n'
             f'{K}    </Grid>\n'
             f'{J}</Grid>\n')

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
            f'{S}        <ControlTemplate x:Key="VCCC_Template_TeleValueAmber" TargetType="ContentControl">\n'   # the pedal percentages, amber like the other highlights
            f'{S}            <local:FastTextBlock Text="{{TemplateBinding Tag}}" {val.replace('Color="#FFFFFFFF"', 'Color="#FFFFB000"')}/>\n'
            f'{S}        </ControlTemplate>\n'
            f'{S}        <ControlTemplate x:Key="VCCC_Template_TeleValue" TargetType="ContentControl">\n'
            f'{S}            <local:FastTextBlock Text="{{TemplateBinding Tag}}" {val}/>\n'
            f'{S}        </ControlTemplate>\n'

            f'{S}    </Grid.Resources>\n'
            f'{S}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_TeleGlass}}" Color="#FFFFFFFF"/> <!-- dark glass, a touch darker at one end -->\n'
            f'{S}    <Grid Margin="{f(-br_th)}"> <!-- the map frame\'s white corner brackets -->\n'
            + bracket('Left', 'Top') + bracket('Right', 'Top') + bracket('Left', 'Bottom') + bracket('Right', 'Bottom')
            + f'{S}    </Grid>\n'
            f'{S}    <Grid Margin="{f(ix)},{f(iy)},{f(ix)},{f(iy)}">\n'
            f'{S}        <Grid.RowDefinitions><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/><RowDefinition Height="*"/><RowDefinition Height="Auto"/></Grid.RowDefinitions>\n'
            f'{S}        <local:FZTextBlock Text="REAL TiME MEASUREMENTS" {head} HorizontalAlignment="Right" VerticalAlignment="Top"/>\n'
            f'{S}        <Grid Grid.Row="1" Height="{HERO_H}" Margin="0,{HERO_TOP},0,0">\n'
            f'{S}            <Grid.ColumnDefinitions><ColumnDefinition Width="{WHEEL_CELL}"/><ColumnDefinition Width="{HERO_GAP}"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>\n'
            + wheel + gate
            + f'{S}        </Grid>\n'
            f'{S}        <StackPanel Grid.Row="3">\n'
            + rule(0, 4) + ''.join(row(n, b, tpl='VCCC_Template_TeleValueAmber') for n, b in (('THROTTLE', 'AccelMeter'), ('BRAKE FORCE', 'BrakeMeter'), ('CLUTCH', 'ClutchMeter'), ('E-BRAKE', 'HandBrakeMeter')))
            + rule() + row('SPEED', 'Speed', unit='SpeedUnit') + row('RPM', 'RPM') + row('G-FORCE', 'GForce')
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
