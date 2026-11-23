"""JOINED CONVOY pop-up -> one box right above the convoy list, same width and left edge as the convoy rows and the
navi boxes (196.875 on screen), two text lines, no black heading bar.

  where   left 15.75, bottom 1090.375 = one 3.125 gap above the convoy list's top row (make_convoy_hang.py). The layer
          stretches like the HUD; set_minimap_layout.py moves it with the map top for the other layouts.
  look    one glass box #F9050508 (1.5x as dark as the rows' 65%) with a violet edge, text 10 on screen in Horizon C,
          left-aligned 10.94 in. Gamertag white, message ("Has Joined the Convoy") violet.
  heading convoy pop-ups drop the heading row when the message sits in the body (TopText); if a convoy message ever
          comes in the title instead, the heading stays (just no black bar), so nothing gets lost.
  others  invites / sync messages share this control: same box, same spot, their title on the box's first line.

The control keeps its 0.88 LayoutTransform, so template sizes are screen size / 0.88.
Refuses to run twice.  python -I tools/make_convoy_popup.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = 'vibeLiNK convoy pop-up'
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver']
TPL = os.path.join('mediapc', 'UI', 'Controls', 'NotificationPopupControl.xaml')
LAYER = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_NotificationLayer.xaml')
K = 0.88
W = 196.875
LEFT, BOTTOM = 15.75, 1090.375
BOX_H = 75.0
INSET = 10.9375


def g(v):
    return f'{round(v, 3):.10g}'


WT, HT, IN_T, EDGE_T = g(W / K), g(BOX_H / K), g(INSET / K), g(3.125 / K)

PRESETS = f'''        <!-- {MARK}: one navi-style box (tools/make_convoy_popup.py) -->
        <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_PopSquare"
            BasedOn="{{StaticResource A_FZMaterialPreset_FlatPanel_Base}}"
            CornerRadius="0,0,0,0"/>
        <local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_PopEdge"
            BasedOn="{{StaticResource A_FZMaterialPresetRoundtangle_FlatPanel_OuterAll3px}}"
            CornerRadius="0,0,0,0"
            Thickness="{EDGE_T}"/>
        <!-- no heading row on convoy pop-ups when the message is in the body -->
        <Style x:Key="VCCC_Style_PopHeader" TargetType="{{x:Type local:FZMaterial}}" BasedOn="{{StaticResource A_Style_FZMaterial_Notification_Border}}">
            <Style.Triggers>
                <MultiDataTrigger>
                    <MultiDataTrigger.Conditions>
                        <Condition Binding="{{Binding IsConvoy}}" Value="True"/>
                        <Condition Binding="{{Binding TopText, Converter={{StaticResource A_StringVisConverter}}}}" Value="{{x:Static Visibility.Visible}}"/>
                    </MultiDataTrigger.Conditions>
                    <Setter Property="Visibility" Value="Collapsed"/>
                </MultiDataTrigger>
            </Style.Triggers>
        </Style>
        <Style x:Key="VCCC_Style_PopHeaderGrid" TargetType="{{x:Type Grid}}">
            <Style.Triggers>
                <MultiDataTrigger>
                    <MultiDataTrigger.Conditions>
                        <Condition Binding="{{Binding IsConvoy}}" Value="True"/>
                        <Condition Binding="{{Binding TopText, Converter={{StaticResource A_StringVisConverter}}}}" Value="{{x:Static Visibility.Visible}}"/>
                    </MultiDataTrigger.Conditions>
                    <Setter Property="Visibility" Value="Collapsed"/>
                </MultiDataTrigger>
            </Style.Triggers>
        </Style>

'''


def load(p):
    raw = open(p, 'rb').read()
    t = raw.decode('utf-8-sig')
    return t.replace('\r\n', '\n'), raw.startswith(b'\xef\xbb\xbf'), '\r\n' in t


def save(p, t, bom, crlf):
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + (t.replace('\n', '\r\n') if crlf else t).encode('utf-8'))


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:90]}')
    return t.replace(a, b)


def template(t):
    if MARK in t:
        raise SystemExit('already applied')
    for a, b in [
        ('<System:Double x:Key="A_Double_NotificationPopup_MinWidth">380</System:Double>',
         f'<System:Double x:Key="A_Double_NotificationPopup_MinWidth">{WT}</System:Double> <!-- {MARK}: exactly one box wide -->'),
        ('<System:Double x:Key="A_Double_NotificationPopup_ContentMinHeight">74</System:Double>',
         f'<System:Double x:Key="A_Double_NotificationPopup_ContentMinHeight">{HT}</System:Double>'),
        ('<System:Double x:Key="A_Double_NotificationPopup_MaxWidth">760</System:Double>',
         f'<System:Double x:Key="A_Double_NotificationPopup_MaxWidth">{WT}</System:Double>'),
        ('<System:Double x:Key="A_Double_NotificationPopup_MaxWidthWithSideIcon">856</System:Double>',
         f'<System:Double x:Key="A_Double_NotificationPopup_MaxWidthWithSideIcon">{WT}</System:Double>'),
        # the old heading bar and body glass go clear; one box behind both does the work
        ('<Style x:Key="A_Style_FZMaterial_Notification_Border" TargetType="{x:Type local:FZMaterial}">\n            <Setter Property="Color" Value="#CC000000" />',
         '<Style x:Key="A_Style_FZMaterial_Notification_Border" TargetType="{x:Type local:FZMaterial}">\n            <Setter Property="Color" Value="#00000000" />'),
        ('<Style x:Key="A_Style_FZMaterial_Notification_Body" TargetType="{x:Type local:FZMaterial}">\n            <Setter Property="Color" Value="#26000000"/>',
         '<Style x:Key="A_Style_FZMaterial_Notification_Body" TargetType="{x:Type local:FZMaterial}">\n            <Setter Property="Color" Value="#00000000"/>'),
        # body text in the box font; the convoy message violet (the gamertag has its own white style)
        ('<Style x:Key="A_Style_FZTextBlock_Notification_TopText" TargetType="{x:Type local:FZTextBlock}" BasedOn="{StaticResource A_Style_FZTextBlock_Notification_Base}">\n            <Setter Property="FontFamily" Value="Horizon_A"/>\n        </Style>',
         '<Style x:Key="A_Style_FZTextBlock_Notification_TopText" TargetType="{x:Type local:FZTextBlock}" BasedOn="{StaticResource A_Style_FZTextBlock_Notification_Base}">\n'
         '            <Setter Property="FontFamily" Value="Horizon_C"/>\n'
         '            <Style.Triggers>\n'
         '                <DataTrigger Binding="{Binding IsConvoy}" Value="True">\n'
         '                    <Setter Property="Color" Value="#FFC9A6FF"/>\n'
         '                </DataTrigger>\n'
         '            </Style.Triggers>\n        </Style>'),
        ('                        <local:FZTextBlock x:Name="GamertagText"\n                                           Margin="0,0,0,12"',
         '                        <local:FZTextBlock x:Name="GamertagText"\n                                           Margin="0,0,0,0"'),
        ('                    <RowDefinition Height="35"/>\n', '                    <RowDefinition Height="Auto"/> <!-- only opens for the auto-drive warning -->\n'),
        ('<System:Double x:Key="A_Double_NotificationPopup_MinHeight">96</System:Double>',
         f'<System:Double x:Key="A_Double_NotificationPopup_MinHeight">{HT}</System:Double>'),
        ('                <Grid x:Name="SideIconContainer"\n',
         '                <Grid x:Name="SideIconContainer" Visibility="Collapsed"\n'),   # no side icon: every pop-up is exactly one box wide
        ('''                <local:FZMaterial Grid.Column="1"
                                  Grid.Row="1"
                                  Style="{StaticResource A_Style_FZMaterial_Notification_Body}"/>''',
         f'''                <local:FZMaterial Grid.Column="1" Grid.RowSpan="2" Preset="{{StaticResource VCCC_Preset_PopSquare}}" Color="#F9050508"/> <!-- {MARK}: the box -->
                <local:FZMaterial Grid.Column="1" Grid.RowSpan="2" Preset="{{StaticResource VCCC_Preset_PopEdge}}" Color="#FFC9A6FF"/>
                <local:FZMaterial Grid.Column="1"
                                  Grid.Row="1"
                                  Style="{{StaticResource A_Style_FZMaterial_Notification_Body}}"/>'''),
        ('''                    <StackPanel Orientation="Vertical"
                                VerticalAlignment="Center"
                                HorizontalAlignment="Center"
                                Margin="14,14">''',
         f'''                    <StackPanel Orientation="Vertical"
                                VerticalAlignment="Center"
                                HorizontalAlignment="Left"
                                Margin="{IN_T},6">'''),
        ('''                <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_Notification_Border}"
                                  HorizontalAlignment="Stretch"''',
         '''                <local:FZMaterial Style="{StaticResource VCCC_Style_PopHeader}"
                                  HorizontalAlignment="Stretch"'''),
        ('<Grid Grid.Row="0" Grid.Column="1" Height="{StaticResource A_Double_MinorNotification_HeaderHeight}">',
         '<Grid Grid.Row="0" Grid.Column="1" Height="{StaticResource A_Double_MinorNotification_HeaderHeight}" Style="{StaticResource VCCC_Style_PopHeaderGrid}">'),
        ('''                    <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_Notification_HeaderIcon}"
                                      HorizontalAlignment="Left"/>''',
         '''                    <local:FZMaterial Style="{StaticResource A_Style_FZMaterial_Notification_HeaderIcon}"
                                      HorizontalAlignment="Left" Visibility="Collapsed"/> <!-- no icon, the title starts at the box inset -->'''),
        ('''                                       Text="{Binding Title}"
                                       Margin="70,0"''',
         f'''                                       Text="{{Binding Title}}"
                                       Margin="{IN_T},0"'''),
    ]:
        t = once(t, a, b)
    t, n = re.subn(r'(<StackPanel x:Name="BottomContainer"\s+Orientation="Horizontal"\s+HorizontalAlignment=")Center(">)', lambda m: m.group(1) + 'Left' + m.group(2), t)
    if n != 1:
        raise SystemExit('BottomContainer not found once')
    return once(t, '        <Style x:Key="A_Style_FZMaterial_Notification_Body" TargetType="{x:Type local:FZMaterial}">',
                PRESETS + '        <Style x:Key="A_Style_FZMaterial_Notification_Body" TargetType="{x:Type local:FZMaterial}">')   # after the Border style it builds on


def layer(t):
    if MARK in t:
        raise SystemExit('already applied')
    t = once(t, '<!-- vibeLiNK toast: the map\'s bottom-right corner, growing up, same inset from the frame as the chips -->\n'
                '            <Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="569.6" Margin="0,0,0,31">',
             f'<!-- vibeLiNK toast: one box right above the convoy list, same edge and width as the rows ({MARK}) -->\n'
             f'            <Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="{g(LEFT + W)}" Margin="0,0,0,{g(BOTTOM)}">')
    return once(t, '                                                MaxWidth="340"\n                                                Style="{StaticResource A_Style_FrameworkElement_NotificationPopupControl}">',
                f'                                                MaxWidth="{WT}"\n                                                Style="{{StaticResource A_Style_FrameworkElement_NotificationPopupControl}}">')


def main():
    jobs = []
    for th in THEMES:
        p = os.path.join(ROOT, 'mods', th, TPL)
        t, bom, crlf = load(p)
        jobs.append((p, template(t), bom, crlf))
    t, bom, crlf = load(LAYER)
    jobs.append((LAYER, layer(t), bom, crlf))
    for p, t, bom, crlf in jobs:
        save(p, t, bom, crlf)
        print('done:', p)
    print(f'pop-up box {W} x {BOX_H} at x {LEFT}, bottom {BOTTOM} (template {WT} x {HT} under 0.88)')


if __name__ == '__main__':
    main()
