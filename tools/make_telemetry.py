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
WIDTH = 250            # table width inside the glass
PAD = 12               # glass padding
CELL = 78              # one wheel's value box
GAP = 10               # between the L and R boxes
GLASS = '#8C000000'
MAP_W = 460            # the minimap's width in HUD units (A_Double_Map_Width in the staged HUDAnnaControl; height 660)
RESOURCES = (
    f'        <DropShadowEffect x:Key="VCCC_Effect_TeleEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/> <!-- {MARK} -->\n'
    f'        <Style x:Key="VCCC_Style_TeleBar" TargetType="{{x:Type ProgressBar}}"> <!-- {MARK}: thin white bar, the stock bar\'s setup -->\n'
    '            <Setter Property="Focusable" Value="False"/>\n'
    '            <Setter Property="Minimum" Value="0"/>\n'
    '            <Setter Property="Maximum" Value="1"/>\n'
    f'            <Setter Property="Width" Value="{CELL}"/>\n'
    '            <Setter Property="Height" Value="3"/>\n'
    '            <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="{x:Type ProgressBar}"><Grid>'
    '<Border Background="#33FFFFFF" x:Name="PART_Track"/><Border Background="#FFFFFFFF" HorizontalAlignment="Left" x:Name="PART_Indicator"/>'
    '</Grid></ControlTemplate></Setter.Value></Setter>\n'
    f'        </Style> <!-- /{MARK} -->\n')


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
    S = ' ' * 20
    I = S + ' ' * 8
    edge = 'Effect="{StaticResource VCCC_Effect_TeleEdge}"'
    lab = f'FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.08" Color="#B3FFFFFF" VerticalAlignment="Center" {edge}'
    head = f'FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.08" Color="#FFFFFFFF" VerticalAlignment="Center" {edge}'
    val = f'Style="{{StaticResource A_Style_TextBlock_TelemetryDefault}}" FontSize="15" TextAlignment="Right" FontFamily="Horizon_A" Color="#FFFFFFFF" {edge}'
    # the game's own rows put the value in Tag and show it through the template (TemplateBinding); a plain Text binding
    # only refreshed when you flipped pages, so every value here goes through the same route
    live = lambda b, box='': f'<ContentControl Tag="{{Binding {b}}}" Template="{{StaticResource VCCC_Template_TeleValue}}" {box}/>'
    l_box = f'HorizontalAlignment="Right" Width="{CELL}" Margin="0,0,{CELL + GAP},0"'
    r_box = f'HorizontalAlignment="Right" Width="{CELL}"'
    rule = f'{I}<local:FZMaterial Width="{WIDTH}" Height="1" Color="#33FFFFFF" Margin="0,5,0,5"/>\n'

    def section(name):
        # section name in white, then L / R over the two value columns
        return (f'{I}<Grid Width="{WIDTH}" Height="18">\n'
                f'{I}    <local:FZTextBlock Text="{name}" {head} HorizontalAlignment="Left"/>\n'
                f'{I}    <local:FZTextBlock Text="L" {lab} HorizontalAlignment="Right" Margin="0,0,{CELL + GAP},0"/>\n'
                f'{I}    <local:FZTextBlock Text="R" {lab} HorizontalAlignment="Right"/>\n'
                f'{I}</Grid>\n')

    def pair(name, left, rgt):
        return (f'{I}<Grid Width="{WIDTH}" Height="19">\n'
                f'{I}    <local:FZTextBlock Text="{name}" {lab} HorizontalAlignment="Left" Margin="10,0,0,0"/>\n'
                f'{I}    {live(left, l_box)}\n'
                f'{I}    {live(rgt, r_box)}\n'
                f'{I}</Grid>\n')

    def susp(name, left, rgt):
        cell = lambda b, box: (f'{I}    <Grid {box}>\n'
                               f'{I}        <local:FastTextBlock Text="{{Binding {b}.PositionString}}" {val} HorizontalAlignment="Right" Width="{CELL}" VerticalAlignment="Top"/>\n'
                               f'{I}        <ProgressBar Style="{{StaticResource VCCC_Style_TeleBar}}" Value="{{Binding {b}.Position}}" VerticalAlignment="Bottom"/>\n'
                               f'{I}    </Grid>\n')
        return (f'{I}<Grid Width="{WIDTH}" Height="32">\n'
                f'{I}    <local:FZTextBlock Text="{name}" {lab} HorizontalAlignment="Left" Margin="10,0,0,0"/>\n'
                + cell(left, l_box) + cell(rgt, r_box) +
                f'{I}</Grid>\n')

    def single(name, b):
        return (f'{I}<Grid Width="{WIDTH}" Height="19">\n'
                f'{I}    <local:FZTextBlock Text="{name}" {head} HorizontalAlignment="Left"/>\n'
                f'{I}    {live(b, r_box)}\n'
                f'{I}</Grid>\n')

    return (f'{S}<!-- {MARK}: one table on dark glass, right where the minimap sits (tools\\make_telemetry.py) -->\n'
            f'{S}<Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{left:g},0,0,{bottom:g}" IsHitTestVisible="False">\n'
            # the margins park the table in the page box's bottom-left corner; this shift carries it out to the
            # map's spot at the real screen corner (the installer bakes it per screen). It's on a wrapper with no scale, so it's plain units.
            f'{S}    <Grid.RenderTransform><TranslateTransform X="{shift_x:g}" Y="{shift_y:g}"/></Grid.RenderTransform> <!-- {MARK}: shift -->\n'
            f'{S}<Grid>\n'
            f'{S}    <Grid.LayoutTransform><ScaleTransform ScaleX="{scale:g}" ScaleY="{scale:g}"/></Grid.LayoutTransform>\n'
            f'{S}    <Grid.Resources>\n'
            f'{S}        <ControlTemplate x:Key="VCCC_Template_TeleValue" TargetType="ContentControl">\n'
            f'{S}            <local:FastTextBlock Text="{{TemplateBinding Tag}}" {val}/>\n'
            f'{S}        </ControlTemplate>\n'
            f'{S}    </Grid.Resources>\n'
            f'{S}    <local:FZMaterial Color="{GLASS}"/>\n'
            f'{S}    <StackPanel Margin="{PAD}">\n'
            + (f'{I}<Decorator Height="{top_pad:g}"/> <!-- panel reaches up to the map frame so the FPS line sits inside -->\n' if top_pad else '')
            + f'{I}<local:FZTextBlock Text="TELEMETRY" FontFamily="Horizon_A" CapHeight="10" TrackingAdjust="0.08" Color="#FFFFFFFF" HorizontalAlignment="Left" {edge}/>\n'
            f'{I}<Grid Height="146" Width="224" HorizontalAlignment="Center" Margin="0,8,0,0" x:Name="Grid_SteeringIndicatorContainer">\n'
            f'{I}    <Grid.LayoutTransform><ScaleTransform ScaleX="0.6" ScaleY="0.6"/></Grid.LayoutTransform>\n'
            f'{I}    <local:FZMaterial Height="146" Width="224" ImageSource="/ForzaUI;component/Textures/Data_Bound/Telemetry/SteeringRange.png" Color="#59FFFFFF"/>\n'
            f'{I}    <Grid Height="224" Width="224" VerticalAlignment="Top" RenderTransformOrigin="0.5,0.5">\n'
            f'{I}        <Grid.RenderTransform><RotateTransform Angle="{{Binding SteeringAngle, Converter={{StaticResource A_Converter_TelemetrySteering}}}}"/></Grid.RenderTransform>\n'
            f'{I}        <local:FZMaterial Height="36" Width="63" HorizontalAlignment="Center" VerticalAlignment="Top" ImageSource="/ForzaUI;component/Textures/Data_Bound/Telemetry/SteeringIndicator.png" Color="#FFFFFFFF"/>\n'
            f'{I}    </Grid>\n'
            f'{I}</Grid>\n'
            + rule
            + single('GEAR', 'Gear')
            + (f'{I}<Grid Width="{WIDTH}" Height="19">\n'   # the car's speed and its unit, as the stock General page shows them
               f'{I}    <local:FZTextBlock Text="SPEED" {head} HorizontalAlignment="Left"/>\n'
               f'{I}    <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">\n'
               f'{I}        {live("Speed")}\n'
               f'{I}        {live("SpeedUnit", 'Margin="5,0,0,0"')}\n'
               f'{I}    </StackPanel>\n'
               f'{I}</Grid>\n')
            + single('RPM', 'RPM')
            + single('G-FORCE', 'GForce')
            # tyre temps / pressures barely move outside a race, so the engine readouts from the stock page instead
            + rule + single('POWER', 'EnginePower') + single('TORQUE', 'EngineTorque') + single('BOOST', 'Boost')
            + rule
            + single('GAS', 'AccelMeter') + single('BRAKE', 'BrakeMeter') + single('CLUTCH', 'ClutchMeter') + single('E-BRAKE', 'HandBrakeMeter')
            + f'{S}    </StackPanel>\n'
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
    ap.add_argument('--scale', type=float, default=round(MAP_W / (WIDTH + 2 * PAD), 4), help='table size (default: as wide as the map)')
    ap.add_argument('--shift-x', type=float, default=-986.2, help='render shift left = minus (side band - 17.4) in units (installer bakes it per screen)')
    ap.add_argument('--shift-y', type=float, default=278.2, help='render shift down = bottom band in units')
    ap.add_argument('--top-pad', type=float, default=0, help='empty space above the title, table units (stretches the panel up)')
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
    t = re.sub(r'\n *<DropShadowEffect x:Key="VCCC_Effect_TeleEdge"[^\n]*', '', t)
    t = re.sub(r'\n *<Style x:Key="VCCC_Style_TeleBar".*?<!-- /' + MARK + r' -->', '', t, flags=re.S)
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
    print(f'wrote {P}: table left {a.left:g}, bottom {a.bottom:g}, scale {a.scale:g} ({(WIDTH + 2 * PAD) * a.scale:.1f} wide), shift {a.shift_x:g},{a.shift_y:g}')


if __name__ == '__main__':
    main()
