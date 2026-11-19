"""Telemetry, General page: a slim white column on the right, stacked up above the speedo.

Top to bottom: steering (the game's range arc + pointer, white), tyre temps (FL FR / RL RR), then gas, brake,
clutch and e-brake. Everything else on that page (power, torque, boost, rpm, gear, speed) is gone; the speedo
already does speed and gear. The other telemetry pages are left alone.

It lives inside the game's own GeneralPanel, so it shows whenever the telemetry overlay is on that page and stays
up while you drive. My first go sat outside that panel with auto-sized text and only the steering ever showed up,
so this one copies how the game's panel does it: same data context, same text style, fixed-width value boxes.

The pedal values are the game's finished text (it hands out strings, not numbers), so they're numbers, not bars.

Edits VCCC-DarkMode's loose Scenes/Anthem/A_Telemetry.xaml in place (safe to rerun). Rebuild Dim / Silver / Glass /
Neon after.

python -I tools/make_telemetry.py [--right -60] [--bottom 250]
"""
import argparse
import os
import re
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_Telemetry.xaml')
MARK = 'vibeLiNK telemetry'
WIDTH = 230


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


def column(right, bottom):
    S = ' ' * 20
    label = ('FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.2" Color="#B3FFFFFF" VerticalAlignment="Center" '
             'Effect="{StaticResource VCCC_Effect_TeleEdge}"')
    value = 'Style="{StaticResource A_Style_TextBlock_TelemetryDefault}" FontSize="20" TextAlignment="Right" HorizontalAlignment="Right"'

    def row(name, binding):
        return (f'{S}        <Grid Width="{WIDTH}" Height="26">\n'
                f'{S}            <local:FZTextBlock Text="{name}" {label} HorizontalAlignment="Left"/>\n'
                f'{S}            <local:FastTextBlock Text="{{Binding {binding}}}" {value} Width="120"/>\n'
                f'{S}        </Grid>\n')

    def tyres(a, ab, b, bb):
        half = WIDTH // 2
        return (f'{S}        <Grid Width="{WIDTH}" Height="26">\n'
                f'{S}            <local:FZTextBlock Text="{a}" {label} HorizontalAlignment="Left"/>\n'
                f'{S}            <local:FastTextBlock Text="{{Binding {ab}}}" {value} Width="80" Margin="0,0,{half + 8},0"/>\n'
                f'{S}            <local:FZTextBlock Text="{b}" {label} HorizontalAlignment="Left" Margin="{half + 8},0,0,0"/>\n'
                f'{S}            <local:FastTextBlock Text="{{Binding {bb}}}" {value} Width="80"/>\n'
                f'{S}        </Grid>\n')

    rule = f'{S}        <local:FZMaterial Width="{WIDTH}" Height="1" Color="#40FFFFFF" Margin="0,6,0,6"/>\n'
    return (f'{S}<!-- {MARK}: right-hand column above the speedo (tools\\make_telemetry.py) -->\n'
            f'{S}<StackPanel HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,{right},{bottom}" IsHitTestVisible="False">\n'
            f'{S}        <Grid Height="146" Width="224" HorizontalAlignment="Center" x:Name="Grid_SteeringIndicatorContainer">\n'
            f'{S}            <Grid.LayoutTransform><ScaleTransform ScaleX="0.6" ScaleY="0.6"/></Grid.LayoutTransform>\n'
            f'{S}            <local:FZMaterial Height="146" Width="224" ImageSource="/ForzaUI;component/Textures/Data_Bound/Telemetry/SteeringRange.png" Color="#59FFFFFF"/>\n'
            f'{S}            <Grid Height="224" Width="224" VerticalAlignment="Top" RenderTransformOrigin="0.5,0.5">\n'
            f'{S}                <Grid.RenderTransform><RotateTransform Angle="{{Binding SteeringAngle, Converter={{StaticResource A_Converter_TelemetrySteering}}}}"/></Grid.RenderTransform>\n'
            f'{S}                <local:FZMaterial Height="36" Width="63" HorizontalAlignment="Center" VerticalAlignment="Top" ImageSource="/ForzaUI;component/Textures/Data_Bound/Telemetry/SteeringIndicator.png" Color="#FFFFFFFF"/>\n'
            f'{S}            </Grid>\n'
            f'{S}        </Grid>\n'
            + rule
            + tyres('FL', 'TireFrontLeft.Temperature', 'FR', 'TireFrontRight.Temperature')
            + tyres('RL', 'TireRearLeft.Temperature', 'RR', 'TireRearRight.Temperature')
            + rule
            + row('GAS', 'AccelMeter') + row('BRAKE', 'BrakeMeter') + row('CLUTCH', 'ClutchMeter') + row('E-BRAKE', 'HandBrakeMeter')
            + f'{S}</StackPanel> <!-- /{MARK} -->\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--right', type=int, default=-60, help='units in from the page edge (the page keeps 82 on the right)')
    ap.add_argument('--bottom', type=int, default=250, help='units above the page bottom (the page keeps 132; the speedo is under it)')
    a = ap.parse_args()
    raw = open(P, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\r\n' if '\r\r\n' in t else ('\r\n' if '\r\n' in t else '\n')
    t = t.replace('\r\r\n', '\n').replace('\r\n', '\n')
    # my first version: a separate cluster at the end of the page, stock panel hidden
    t = re.sub(r'\n *<!-- ' + MARK + r': slim white cluster.*?<!-- /' + MARK + r' -->', '', t, flags=re.S)
    t = t.replace('x:Name="GeneralPanel" Visibility="Collapsed">', 'x:Name="GeneralPanel">')
    if 'x:Key="VCCC_Effect_TeleEdge"' not in t:
        if t.count('    <Page.Resources>\n') != 1:
            raise SystemExit('Page.Resources not found')
        t = t.replace('    <Page.Resources>\n', '    <Page.Resources>\n'
                      '        <DropShadowEffect x:Key="VCCC_Effect_TeleEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/> <!-- ' + MARK + ' -->\n', 1)
    # the General panel: full height of the page (was a centred 614-tall box), my column instead of its two columns
    k = t.index('x:Name="GeneralPanel"')
    g = t.rindex('<Grid', 0, k)
    head_end = t.index('>', k) + 1
    head = re.sub(r'\s*Height="614"', '', t[g:head_end])
    end = close_of(t, g)
    t = t[:g] + head + '\n' + column(a.right, a.bottom) + ' ' * 16 + '</Grid>' + t[end:]
    if t.count('x:Name="Grid_SteeringIndicatorContainer"') != 1 or t.count('<!-- /' + MARK + ' -->') != 1:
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
    print(f'wrote {P}: column right {a.right}, bottom {a.bottom}')


if __name__ == '__main__':
    main()
