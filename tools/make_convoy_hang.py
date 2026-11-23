"""Convoy rows, round 2 (after make_convoy_rows.py): the list hangs under the JOINED CONVOY pop-up.

  width   one box wide like GPS// / FORZALINK// (196.875 on screen)
  glass   as see-through as the map by day (#A6 = 65%)
  hang    in convoy mode only, the list's grid gets a minimum height (room for 6 rows); the control's Decorator is
          top-aligned and the host stays bottom-anchored, so up to 6 rows hang from a fixed top and grow DOWN toward
          the map, with the pop-up one gap above that top (A_NotificationLayer). A 7th member pushes the top up;
          race / player lists keep growing up like before.
  join    a new member's row flashes violet for ~3 s when it shows up (the row's Loaded event). Every row also flashes
          when the HUD reloads (after unpausing etc.), like the boot screen.

Refuses to run twice.  python -I tools/make_convoy_hang.py <theme mod folder> [...]
"""
import os
import sys

MARK = 'vibeLiNK convoy hang'
CONTROL = os.path.join('mediapc', 'UI', 'Controls', 'HUDMiniLeaderboardControl.xaml')
ROW_W = 196.875
ROWS = 6
PITCH = 39.0625
GAP = 3.125
BOTTOM = 852                 # host bottom after the rows tool's nudge (bottom row glass at map top + 12 = 856)
HEIGHT = 4 + ROWS * PITCH    # Row 3's 4 pad + 6 rows = 238.375; list top (first row's gap) at 1090.375

FLASH = '''            <!-- {mark}: a new member's row lights up violet for a few seconds -->
            <Style x:Key="VCCC_Style_ConvoyJoinFlash" TargetType="{{x:Type Grid}}">
                <Setter Property="IsHitTestVisible" Value="False"/>
                <Setter Property="Opacity" Value="0"/>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard>
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:00.15" Value="1"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:02.60" Value="1"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:03.20" Value="0"/>
                                </DoubleAnimationUsingKeyFrames>
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                </Style.Triggers>
            </Style>
'''


def load(p):
    raw = open(p, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    return t.replace('\r\n', '\n'), bom, '\r\n' in t


def save(p, t, bom, crlf):
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + (t.replace('\n', '\r\n') if crlf else t).encode('utf-8'))


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:90]}')
    return t.replace(a, b)


def control(t):
    if 'vibeLiNK convoy rows' not in t:
        raise SystemExit('run make_convoy_rows.py first')
    t = once(t, 'Width="172.37" Height="35.9375" Margin="0,3.125,0,0" HorizontalAlignment="Left">',
             f'Width="{ROW_W}" Height="35.9375" Margin="0,3.125,0,0" HorizontalAlignment="Left">')
    t = once(t, '<local:FZMaterial x:Name="MainMaterial" Preset="{StaticResource VCCC_Preset_ConvoySquare}" Color="#E6050508"/>\n'
                '                    <local:FZMaterial Preset="{StaticResource VCCC_Preset_ConvoyEdge}" Color="#59FFFFFF"/>',
             '<local:FZMaterial x:Name="MainMaterial" Preset="{StaticResource VCCC_Preset_ConvoySquare}" Color="#A6050508"/> <!-- map glass by day -->\n'
             '                    <local:FZMaterial Preset="{StaticResource VCCC_Preset_ConvoyEdge}" Color="#59FFFFFF"/>\n'
             '                    <Grid Style="{StaticResource VCCC_Style_ConvoyJoinFlash}"> <!-- join flash -->\n'
             '                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_ConvoySquare}" Color="#38C9A6FF"/>\n'
             '                        <local:FZMaterial Preset="{StaticResource VCCC_Preset_ConvoyEdge}" Color="#FFC9A6FF"/>\n'
             '                    </Grid>')
    t = once(t, '        <Decorator Style="{StaticResource A_Style_FrameworkElement_HideIfSinglePlayer}" HorizontalAlignment="Left" VerticalAlignment="Top">',
             '        <Decorator Style="{StaticResource A_Style_FrameworkElement_HideIfSinglePlayer}" HorizontalAlignment="Left" VerticalAlignment="Top">'
             '<!-- ' + MARK + ': convoy hangs from a fixed top -->')
    i = t.index('<!-- ' + MARK + ': convoy hangs from a fixed top -->')
    j = t.index('<Grid>', i)
    t = t[:j] + ('<Grid><Grid.Style><Style TargetType="{x:Type Grid}"><Style.Triggers>'
                 '<DataTrigger Binding="{Binding DisplayMode}" Value="{x:Static local:MiniLeaderboardDisplayMode.Party}">'
                 f'<Setter Property="MinHeight" Value="{HEIGHT:g}"/></DataTrigger></Style.Triggers></Style></Grid.Style>') + t[j + len('<Grid>'):]
    return once(t, '            <DataTemplate x:Key="VCCC_DataTemplate_ListItem_Convoy">',
                FLASH.format(mark=MARK) + '            <DataTemplate x:Key="VCCC_DataTemplate_ListItem_Convoy">')




def main():
    folders = sys.argv[1:]
    if not folders:
        raise SystemExit(__doc__)
    jobs = []
    for f in folders:
        for rel, fn in ((CONTROL, control),):
            p = os.path.join(f, rel)
            t, bom, crlf = load(p)
            if MARK in t:
                raise SystemExit(f'{p}: already done')
            jobs.append((p, fn(t), bom, crlf))
    for p, t, bom, crlf in jobs:
        save(p, t, bom, crlf)
        print('done:', p)
    print(f'rows {ROW_W} wide, host {HEIGHT:g} tall from y {BOTTOM}: list top {BOTTOM + HEIGHT:g}, pop-up above it')


if __name__ == '__main__':
    main()
