"""Telemetry overlay, General page, as a slim white vibeLiNK cluster above the speedometer. Edits VCCC-DarkMode's loose
Scenes/Anthem/A_Telemetry.xaml in place (safe to rerun). Run after tools/rebase_darkmode.py; rebuild Dim / Silver /
Glass after.

What the game gives this page: Boost, throttle / brake / clutch / handbrake, power and torque as finished text, and
the steering angle as a number. So:
- boost as big white digits (the game's own text, unit included); an analog needle isn't possible from text;
- the steering indicator: the game's range arc and pointer, both white, turning with the wheel (its own converter);
- throttle / brake / clutch / handbrake as small values with one-letter keys (T B C H).
White on nothing (no panel, no brackets), black-edged text. Shows exactly when the game's
General telemetry page does (it follows that panel's opacity), bottom right above the speedo. The stock General
panel is hidden; the other telemetry pages (friction, suspension, tyres...) are untouched.

python -I tools/make_telemetry.py [--right 30] [--bottom 330]
"""
import argparse
import os
import re
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_Telemetry.xaml')
MARK = 'vibeLiNK telemetry'


def cluster(right, bottom):
    S = ' ' * 8
    br = ''.join(f'{S}        <local:FZMaterial VerticalAlignment="{v}" HorizontalAlignment="{h}" Width="{w}" Height="{ht}" Color="#FFFFFFFF"/>\n'
                 for v in ('Top', 'Bottom') for h in ('Left', 'Right') for w, ht in ((14, 2), (2, 14)))
    # values: the game's own FastTextBlock + telemetry text style, as the stock panel shows them (an FZTextBlock
    # bound to these showed nothing in game, 2026-11-17)
    val = 'Style="{StaticResource A_Style_TextBlock_TelemetryDefault}"'
    key = 'FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.2" Color="#B3FFFFFF" VerticalAlignment="Center" Effect="{StaticResource VCCC_Effect_TeleEdge}"'
    pedals = ''.join(f'{S}            <local:FZTextBlock Text="{k}" {key} Margin="{"0" if i == 0 else "14"},0,5,0"/>\n'
                     f'{S}            <local:FastTextBlock Text="{{Binding {b}}}" {val} FontSize="18" VerticalAlignment="Center"/>\n'
                     for i, (k, b) in enumerate((('T', 'AccelMeter'), ('B', 'BrakeMeter'), ('C', 'ClutchMeter'), ('H', 'HandBrakeMeter'))))
    return (f'{S}<!-- {MARK}: slim white cluster above the speedo, shown with the General telemetry page (tools\\make_telemetry.py) -->\n'
            f'{S}<Grid x:Name="VCCC_TeleCluster" HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,{right},{bottom}" '
            f'IsHitTestVisible="False" Opacity="{{Binding Opacity, ElementName=GeneralPanel}}">\n'
            f'{S}    <StackPanel Margin="6">\n'
            f'{S}        <Grid HorizontalAlignment="Center">\n'
            f'{S}            <Grid.LayoutTransform><ScaleTransform ScaleX="0.6" ScaleY="0.6"/></Grid.LayoutTransform>\n'
            f'{S}            <local:FZMaterial Height="146" Width="224" VerticalAlignment="Top" ImageSource="/ForzaUI;component/Textures/Data_Bound/Telemetry/SteeringRange.png" Color="#59FFFFFF"/>\n'
            f'{S}            <Grid Height="224" Width="224" VerticalAlignment="Top" RenderTransformOrigin="0.5,0.5">\n'
            f'{S}                <Grid.RenderTransform><RotateTransform Angle="{{Binding SteeringAngle, Converter={{StaticResource A_Converter_TelemetrySteering}}}}"/></Grid.RenderTransform>\n'
            f'{S}                <local:FZMaterial Height="36" Width="63" HorizontalAlignment="Center" VerticalAlignment="Top" ImageSource="/ForzaUI;component/Textures/Data_Bound/Telemetry/SteeringIndicator.png" Color="#FFFFFFFF"/>\n'
            f'{S}            </Grid>\n'
            f'{S}        </Grid>\n'
            f'{S}        <local:FastTextBlock Text="{{Binding Boost}}" {val} FontSize="30" HorizontalAlignment="Center" Margin="0,-40,0,0"/>\n'
            f'{S}        <StackPanel Orientation="Horizontal" HorizontalAlignment="Center" Margin="0,10,0,0">\n'
            f'{pedals}'
            f'{S}        </StackPanel>\n'
            f'{S}    </StackPanel>\n'
            f'{S}</Grid> <!-- /{MARK} -->\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--right', type=int, default=30, help='units from the right edge')
    ap.add_argument('--bottom', type=int, default=330, help='units from the bottom (the speedo sits under it)')
    a = ap.parse_args()
    raw = open(P, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\r\n' if '\r\r\n' in t else ('\r\n' if '\r\n' in t else '\n')
    t = t.replace('\r\r\n', '\n').replace('\r\n', '\n')
    # undo a previous run
    t = re.sub(r'\n *<!-- ' + MARK + r': slim white cluster.*?<!-- /' + MARK + r' -->', '', t, flags=re.S)
    t = re.sub(r'\n *<DropShadowEffect x:Key="VCCC_Effect_TeleEdge"[^\n]*', '', t)
    t = t.replace('x:Name="GeneralPanel" Visibility="Collapsed">', 'x:Name="GeneralPanel">')
    # edge effect, stock General panel hidden (its opacity still animates, the cluster follows it), cluster at the end
    if t.count('    <Page.Resources>\n') != 1:
        raise SystemExit('Page.Resources not found')
    t = t.replace('    <Page.Resources>\n', '    <Page.Resources>\n'
                  '        <DropShadowEffect x:Key="VCCC_Effect_TeleEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/> <!-- ' + MARK + ' -->\n', 1)
    if t.count('x:Name="GeneralPanel">') != 1:
        raise SystemExit('GeneralPanel not found')
    t = t.replace('x:Name="GeneralPanel">', 'x:Name="GeneralPanel" Visibility="Collapsed">')
    end = t.rindex('    </Grid>\n</TelemetryScene>')
    t = t[:end] + cluster(a.right, a.bottom) + t[end:]
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    try:
        xml.dom.minidom.parseString(data)
    except Exception as e:
        print(f'(not strict XML: {e})')
    open(P, 'wb').write(data)
    print(f'{P}: telemetry cluster at right {a.right}, bottom {a.bottom}')


if __name__ == '__main__':
    main()
