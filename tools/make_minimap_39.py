"""Minimap build 39: build 38 plus a "NOW ENTERING" GPS strip when you drive into a new region.

The game shows the region name over the map for ~2.9 s (its own storyboard, which also tells the game when it's
done). A black strip with a hot-pink edge and a small NOW ENTERING label now fades in behind the name on the same
timing, using a COPY of the game's timing (without the "done" event, so the game's own handshake is untouched).
The strip starts invisible, so if the trigger never fires nothing covers the map.
Undiscovered roads are hot pink (minimap a little see-through, pause map solid), so missing roads pop.

python -I tools/make_minimap_39.py   (needs builds/minimap/UI_36base_wide*.zip)
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_34 as m34  # noqa: E402
import make_minimap_35 as m35  # noqa: E402
import make_minimap_37 as m37  # noqa: E402
import make_minimap_38 as m38  # noqa: E402

B = m34.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b39')
JOBS = [('UI_36base_wide.zip', 'UI_39_region.zip'), ('UI_36basen_wide_northup.zip', 'UI_39n_region_northup.zip')]
PINK = '#FFFF2BD6'
I16 = ' ' * 16

STRIP_STYLE = '''
            <!-- VCCC 39: NOW ENTERING strip, same timing as the game's region name (copy, no completion event) -->
            <local:UIStoryboard x:Key="VCCC_Storyboard_RegionStrip">
                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.Opacity)" Storyboard.TargetName="{x:Null}">
                    <DiscreteDoubleKeyFrame KeyTime="{StaticResource A_KeyTime_ReginEntered_Start}" Value="0"/>
                    <EasingDoubleKeyFrame KeyTime="{StaticResource A_KeyTime_RegionEntered_FadeIn}" Value="1" EasingFunction="{local:ExponentialEasing EasingMode=EaseIn}"/>
                    <DiscreteDoubleKeyFrame KeyTime="{StaticResource A_KeyTime_RegionEntered_Hold}" Value="1"/>
                    <EasingDoubleKeyFrame KeyTime="{StaticResource A_KeyTime_RegionEntered_FadeOut}" Value="0" EasingFunction="{local:ExponentialEasing EasingMode=EaseOut}"/>
                </DoubleAnimationUsingKeyFrames>
            </local:UIStoryboard>
            <Style x:Key="VCCC_Style_RegionStrip" TargetType="{x:Type Grid}">
                <Setter Property="Opacity" Value="0"/>
                <Style.Triggers>
                    <DataTrigger Binding="{Binding IsEnteredNewRegion}" Value="True">
                        <DataTrigger.EnterActions>
                            <local:BeginUIStoryboard Storyboard="{StaticResource VCCC_Storyboard_RegionStrip}"/>
                        </DataTrigger.EnterActions>
                    </DataTrigger>
                </Style.Triggers>
            </Style>'''

STRIP = f'''{I16}<!-- VCCC 39: NOW ENTERING strip behind the region name -->
{I16}<Grid Style="{{StaticResource VCCC_Style_RegionStrip}}" Grid.Column="0" Grid.Row="1" VerticalAlignment="Top" Height="58" Margin="6,34,6,0" IsHitTestVisible="False">
{I16}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#EB050508"/>
{I16}    <local:FZMaterial Color="{PINK}" HorizontalAlignment="Left" Width="3"/>
{I16}    <local:FZTextBlock Text="NOW ENTERING" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.34" Color="{PINK}" HorizontalAlignment="Center" VerticalAlignment="Top" Margin="0,8,0,0"/>
{I16}</Grid>
'''


def hud(t):
    t = m38.hud(t)
    anchor = '                <!-- VCCC 28: region name over the top of the map'
    old_m = ('                                   VerticalAlignment="Top"\n                                   Margin="0,40,0,0"\n')
    reps = [(anchor, STRIP + anchor),
            (old_m, '                                   VerticalAlignment="Top"\n                                   Margin="0,62,0,0"\n'),
            (m38.BAR_STYLE, m38.BAR_STYLE + STRIP_STYLE)]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'39 edit: expected once, found {t.count(old)}: {old.strip()[:80]!r}')
        t = t.replace(old, new)
    return t


ROADS = [('MapProfiles/MapIncludes/MapIncludeHudRoads.xml', '<Resource key="color_undiscovered_road_color" r="80" g="80" b="80" a="255" />', 200),
         ('MapProfiles/MapIncludes/MapIncludeMainRoads.xml', '<Resource key="color_undiscovered_road_color" r="128" g="128" b="128" a="255" />', 255)]


def roads_fn(old, alpha):
    def fn(t):
        if t.count(old) != 1:
            raise SystemExit(f'undiscovered road colour not found: {old[:60]}')
        return t.replace(old, f'<Resource key="color_undiscovered_road_color" r="255" g="43" b="214" a="{alpha}" /> <!-- VCCC 39: undiscovered roads in hot pink (stock grey) -->')
    return fn


def main():
    m35.YOU, m35.FRIEND, m35.OTHER = m37.YOU, 0.4, 0.25
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in [(m34.ENTRY, hud), (m34.VEH, m37.vehicles)] + [(e, roads_fn(o, al)) for e, o, al in ROADS]:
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
