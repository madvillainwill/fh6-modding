"""Minimap HUD-load flow, simplified (refuses to run twice):
- the loading chase round the frame (v4.9n) is off;
- the long boot / hold / connect sequence that replayed on every HUD load (v4.9o, unpause included) is gone (its
  Loaded triggers and the 'moving = skip to the end' seeks), so the chips just show their normal state;
- instead a quick see-through black screen reads "ViBELiNK v<ver> (build <n>)  iNiTiALiZiNG" and fades away to the map
  (full for 0.7 s, gone by 1.1 s). The version text is bound to the tag (VCCC_BrandText), so a rebrand updates it too.
The HUD can't tell an unpause from a fresh load, so this short screen shows on both.
The idle screens at 0 mph (SIGNAL RECALIBRATING and the OFFLINE / reconnecting dropouts) are untouched.

python -I tools/make_init_screen.py <zip> [<zip> ...]
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK init'
CHASE_OLD = '<Grid Style="{StaticResource VCCC_Style_LoadChase}" IsHitTestVisible="False" Margin="-2" ZPanel.ZIndex="4">'
CHASE_NEW = '<Grid Style="{StaticResource VCCC_Style_LoadChase}" IsHitTestVisible="False" Margin="-2" ZPanel.ZIndex="4" Visibility="Collapsed"> <!-- ' + MARK + ': chase off -->'
LOAD_TRIGGER = re.compile(r'[ \t]*<EventTrigger RoutedEvent="FrameworkElement\.Loaded">[^\n]*\n(?:(?!</EventTrigger>).)*?x:Name="VCCC_Style_\w+_Load"(?:(?!</EventTrigger>).)*?</EventTrigger>\n', re.S)
LOAD_SEEK = re.compile(r'[ \t]*<SeekStoryboard BeginStoryboardName="VCCC_Style_\w+_Load"[^>]*/>\n')
EMPTY = [re.compile(r'[ \t]*<DataTrigger\.EnterActions>\s*</DataTrigger\.EnterActions>\n'),
         re.compile(r'[ \t]*<DataTrigger\.ExitActions>\s*</DataTrigger\.ExitActions>\n'),
         re.compile(r'[ \t]*<DataTrigger [^>]*>[^\n]*\n\s*</DataTrigger>\n'),
         re.compile(r'[ \t]*<Style\.Triggers>\s*</Style\.Triggers>\n')]
STYLE_ANCHOR = '            <Style x:Key="VCCC_Style_RegionStrip" TargetType="{x:Type Grid}">'
STYLE = f'''            <!-- {MARK}: quick see-through black screen on HUD load, then the map -->
            <Style x:Key="VCCC_Style_Init" TargetType="{{x:Type Grid}}">
                <Setter Property="Opacity" Value="0"/>
                <Style.Triggers>
                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">
                        <local:BeginUIStoryboard>
                            <local:UIStoryboard>
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:0" Value="1"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.7" Value="1"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:1.1" Value="0"/>
                                </DoubleAnimationUsingKeyFrames>
                            </local:UIStoryboard>
                        </local:BeginUIStoryboard>
                    </EventTrigger>
                </Style.Triggers>
            </Style>
'''
REGION_TEXT_END = '''                                   Grid.Column="0"
                                   Grid.Row="1"/>
'''
OVERLAY = f'''                <!-- {MARK}: ViBELiNK v<ver> (build <n>) iNiTiALiZiNG, over the whole map, then it fades -->
                <Grid Style="{{StaticResource VCCC_Style_Init}}" Grid.Column="0" Grid.Row="1" IsHitTestVisible="False" ZPanel.ZIndex="30">
                    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#E6000000"/>
                    <StackPanel HorizontalAlignment="Center" VerticalAlignment="Center">
                        <StackPanel Orientation="Horizontal" HorizontalAlignment="Center">
                            <local:FZTextBlock Text="ViBELiNK" FontFamily="Horizon_A" CapHeight="20" TrackingAdjust="0.08" Color="#FFFFFFFF" VerticalAlignment="Bottom" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>
                            <local:FZTextBlock Text="{{Binding Text, ElementName=VCCC_BrandText}}" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.3" Color="#CCFFFFFF" VerticalAlignment="Bottom" Margin="8,0,0,1" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>
                        </StackPanel>
                        <local:FZTextBlock Text="iNiTiALiZiNG" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.34" Color="#FFFF2BD6" HorizontalAlignment="Center" Margin="0,10,0,0"/>
                    </StackPanel>
                </Grid>
'''


def fix(t):
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        raise SystemExit('already applied')
    for s, what in ((CHASE_OLD, 'chase grid'), (STYLE_ANCHOR, 'region style'), (REGION_TEXT_END, 'region text'), ('x:Name="VCCC_BrandText"', 'brand text')):
        if t.count(s) != 1:
            raise SystemExit(f'{what} found {t.count(s)} times')
    t = t.replace(CHASE_OLD, CHASE_NEW)
    t, n1 = LOAD_TRIGGER.subn('', t)
    t, n2 = LOAD_SEEK.subn('', t)
    if n1 != 19 or n2 != 19:
        raise SystemExit(f'boot triggers {n1}, seeks {n2} (want 19 / 19)')
    for _ in range(3):
        for e in EMPTY:
            t = e.sub('', t)
    if '_Load"' in t:
        raise SystemExit('a reference to a removed boot storyboard is left')
    t = t.replace(STYLE_ANCHOR, STYLE + STYLE_ANCHOR)
    t = t.replace(REGION_TEXT_END, REGION_TEXT_END + OVERLAY)
    return t.replace('\n', nl)


def main():
    import zipfile
    for z in sys.argv[1:]:
        with zipfile.ZipFile(z) as f:
            hud = mv.edit(f, mv.HUD, fix)
        mv.repack(z, z, {mv.HUD: hud})
        print(f'{MARK}: {z}')


if __name__ == '__main__':
    main()
