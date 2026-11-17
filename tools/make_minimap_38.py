"""Minimap build 38: build 37 plus a GPS boot screen and incoming ForzaLink messages as GPS alert cards.

- Boot screen: every time the game brings the map up (after loading, picking a car, leaving menus) the map plays
  ~2.4 s: black screen + VIBECHECK GPS, "ACQUIRING SIGNAL" with a filling bar, "SIGNAL FOUND", then the live map.
  It's only timed opacity / scale on shapes and text (same kind of animation as the sparks); it starts invisible,
  so if the trigger never fires nothing covers the map.
- ROUTE SET chip (black, pink edge) for 2 s when a waypoint is set (CanShowDestination).
- ForzaLink messages: the chat history (sender gamertag + message, which the game already fades in and out per
  message) now shows whenever a message is live, not only while the chat menu is open, and each line is a sharp
  black card with a hot-pink edge and the sender's name in pink, at the top of the map like a phone notification.

python -I tools/make_minimap_38.py   (needs builds/minimap/UI_36base_wide*.zip)
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_34 as m34  # noqa: E402
import make_minimap_35 as m35  # noqa: E402
import make_minimap_37 as m37  # noqa: E402

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b38')
JOBS = [('UI_36base_wide.zip', 'UI_38_boot.zip'), ('UI_36basen_wide_northup.zip', 'UI_38n_boot_northup.zip')]
PINK = '#FFFF2BD6'
I20 = ' ' * 20


def boot_style(key, target, frames, extra_setters='', binding='IsMapVisible'):
    keys = '\n'.join(f'{" " * 36}<{k}DoubleKeyFrame KeyTime="0:0:{t:.2f}" Value="{v:g}"/>' for t, v, k in frames)
    return f'''            <Style x:Key="{key}" TargetType="{{x:Type {target}}}">
                <Setter Property="Opacity" Value="0"/>{extra_setters}
                <Style.Triggers>
                    <DataTrigger Binding="{{Binding {binding}}}" Value="True">
                        <DataTrigger.EnterActions>
                            <local:BeginUIStoryboard>
                                <local:UIStoryboard>
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.Opacity)" Storyboard.TargetName="{{x:Null}}">
{keys}
                                </DoubleAnimationUsingKeyFrames>
                                </local:UIStoryboard>
                            </local:BeginUIStoryboard>
                        </DataTrigger.EnterActions>
                    </DataTrigger>
                </Style.Triggers>
            </Style>
'''


BAR_STYLE = '''            <Style x:Key="VCCC_Style_BootBar" TargetType="{x:Type local:FZMaterial}">
                <Setter Property="RenderTransformOrigin" Value="0,0.5"/>
                <Setter Property="RenderTransform">
                    <Setter.Value>
                        <ScaleTransform ScaleX="0" ScaleY="1"/>
                    </Setter.Value>
                </Setter>
                <Style.Triggers>
                    <DataTrigger Binding="{Binding IsMapVisible}" Value="True">
                        <DataTrigger.EnterActions>
                            <local:BeginUIStoryboard>
                                <local:UIStoryboard>
                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(ScaleTransform.ScaleX)" Storyboard.TargetName="{x:Null}">
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:0" Value="0"/>
                                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.40" Value="0"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:0.90" Value="0.45"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:1.30" Value="0.62"/>
                                    <LinearDoubleKeyFrame KeyTime="0:0:1.80" Value="1"/>
                                </DoubleAnimationUsingKeyFrames>
                                </local:UIStoryboard>
                            </local:BeginUIStoryboard>
                        </DataTrigger.EnterActions>
                    </DataTrigger>
                </Style.Triggers>
            </Style>
'''

STYLES = ('\n            <!-- VCCC 38: GPS boot screen, plays each time the map comes up -->\n'
          + boot_style('VCCC_Style_BootScreen', 'Grid', [(0, 1, 'Discrete'), (1.85, 1, 'Discrete'), (2.40, 0, 'Linear')])
          + boot_style('VCCC_Style_BootSearching', 'local:FZTextBlock', [(0, 0, 'Discrete'), (0.40, 1, 'Discrete'), (1.80, 1, 'Discrete'), (1.81, 0, 'Discrete')])
          + boot_style('VCCC_Style_BootFound', 'local:FZTextBlock', [(0, 0, 'Discrete'), (1.80, 1, 'Discrete'), (2.40, 1, 'Discrete')])
          + boot_style('VCCC_Style_RouteSet', 'Grid', [(0, 1, 'Discrete'), (2.0, 1, 'Discrete'), (2.5, 0, 'Linear')], binding='CanShowDestination')
          + BAR_STYLE).rstrip('\n')

BOOT = f'''{I20}<!-- VCCC 38: GPS boot screen -->
{I20}<Grid x:Name="VCCC_Boot" Style="{{StaticResource VCCC_Style_BootScreen}}" IsHitTestVisible="False" ZPanel.ZIndex="8">
{I20}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#FF050508"/>
{I20}    <StackPanel VerticalAlignment="Center" HorizontalAlignment="Center">
{I20}        <StackPanel Orientation="Horizontal" HorizontalAlignment="Center">
{I20}            <local:FZTextBlock Text="VIBECHECK" FontFamily="Horizon_A" CapHeight="22" TrackingAdjust="0.22" Color="#FFFFFFFF" VerticalAlignment="Center"/>
{I20}            <Grid Margin="12,0,0,0" VerticalAlignment="Center">
{I20}                <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="{PINK}" Margin="-5,-5,-5,-5"/>
{I20}                <local:FZTextBlock Text="GPS" FontFamily="Horizon_A" CapHeight="18" TrackingAdjust="0.14" Color="#FF050508"/>
{I20}            </Grid>
{I20}        </StackPanel>
{I20}        <Grid Width="220" Height="3" Margin="0,22,0,0" HorizontalAlignment="Center">
{I20}            <local:FZMaterial Color="#33FFFFFF"/>
{I20}            <local:FZMaterial Style="{{StaticResource VCCC_Style_BootBar}}" Color="#FFFFFFFF"/>
{I20}        </Grid>
{I20}        <Grid Margin="0,14,0,0" HorizontalAlignment="Center">
{I20}            <local:FZTextBlock Style="{{StaticResource VCCC_Style_BootSearching}}" Text="ACQUIRING SIGNAL" FontFamily="Horizon_A" CapHeight="10" TrackingAdjust="0.3" Color="#B3FFFFFF" HorizontalAlignment="Center"/>
{I20}            <local:FZTextBlock Style="{{StaticResource VCCC_Style_BootFound}}" Text="SIGNAL FOUND" FontFamily="Horizon_A" CapHeight="10" TrackingAdjust="0.3" Color="{PINK}" HorizontalAlignment="Center"/>
{I20}        </Grid>
{I20}    </StackPanel>
{I20}</Grid>
'''

ROUTE = f'''{I20}<!-- VCCC 38: ROUTE SET chip for 2 s when a waypoint is set -->
{I20}<Grid Style="{{StaticResource VCCC_Style_RouteSet}}" HorizontalAlignment="Center" VerticalAlignment="Bottom" Margin="0,0,0,44" IsHitTestVisible="False" ZPanel.ZIndex="6">
{I20}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#EB050508" Margin="-10,-6,-10,-6"/>
{I20}    <local:FZMaterial Color="{PINK}" HorizontalAlignment="Left" Width="3" Margin="-10,-6,0,-6"/>
{I20}    <local:FZTextBlock Text="ROUTE SET" FontFamily="Horizon_A" CapHeight="11" TrackingAdjust="0.3" Color="#FFFFFFFF"/>
{I20}</Grid>
'''


OLD_HIST_BG = '''                    <FZMaterial Visibility="{StaticResource A_Visibility_ShowForHighContrastOnly}"
                                Preset="{StaticResource A_FZMaterialPresetGlass_CommandItemBackground}"
                                Color="{StaticResource A_Color_HUDAnna_CommandGlassPanel}"
                                HorizontalAlignment="Left"
                                Margin="-4,0,0,0"
                                Width="{Binding ActualWidth, ElementName=HistoryItemTextContainer, Converter={LinearTransformConverter Add=8}}"/>
'''
NEW_HIST_BG = f'''                    <!-- VCCC 38: each ForzaLink message is a GPS alert card: black, hot-pink edge -->
                    <FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}"
                                Color="#EB050508"
                                HorizontalAlignment="Left"
                                Margin="-10,-2,0,-2"
                                Width="{{Binding ActualWidth, ElementName=HistoryItemTextContainer, Converter={{LinearTransformConverter Add=20}}}}"/>
                    <FZMaterial Color="{PINK}" HorizontalAlignment="Left" Width="3" Margin="-10,-2,0,-2"/>
'''
OLD_HIST_NAME = '''                        <local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_HistoryItemPlayerID}"
                            CapHeight="{StaticResource A_Double_HistoryItem_CapHeight}"
                            Text="{Binding UserProfile.FormattedGamertag}"/>
'''
NEW_HIST_NAME = f'''                        <local:FZTextBlock Style="{{StaticResource A_Style_FZTextBlock_HistoryItemPlayerID}}"
                            CapHeight="{{StaticResource A_Double_HistoryItem_CapHeight}}"
                            Color="{PINK}"
                            Text="{{Binding UserProfile.FormattedGamertag}}"/> <!-- VCCC 38: sender in hot pink -->
'''
OLD_HIST_VIS = '''                        <StackPanel x:Name="HistoryItems" Style="{StaticResource A_Style_StackPanel_HistoryItems}" VerticalAlignment="Bottom"
                                    Visibility="{Binding IsQuickChatVisible, Converter={StaticResource A_FZBooleanToVisibilityConverter}}">'''
NEW_HIST_VIS = '''                        <StackPanel x:Name="HistoryItems" Style="{StaticResource A_Style_StackPanel_HistoryItems}" VerticalAlignment="Bottom"> <!-- VCCC 38: messages show whenever they're live, not only with the chat menu open -->'''


def hud(t):
    t = m37.hud(t)
    anchor = '                    <!-- VCCC 34: north marker as a sharp chip -->\n'
    reps = [(anchor, ROUTE + BOOT + anchor), (OLD_HIST_BG, NEW_HIST_BG), (OLD_HIST_NAME, NEW_HIST_NAME), (OLD_HIST_VIS, NEW_HIST_VIS),
            (m34.BLINK, m34.BLINK + STYLES)]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'38 edit: expected once, found {t.count(old)}: {old.strip()[:80]!r}')
        t = t.replace(old, new)
    return t


def main():
    m35.YOU, m35.FRIEND, m35.OTHER = m37.YOU, 0.4, 0.25
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in ((m34.ENTRY, hud), (m34.VEH, m37.vehicles)):
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(m34.rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
