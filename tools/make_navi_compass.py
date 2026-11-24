"""Experimental: a compass strip at the top centre of the screen (Layout pick "Compass").

Hidden in every other layout (set_minimap_layout.py toggle 'compass'). When it's on:
  ticks    N / NE / E ... every 45 deg, small ticks every 15, sliding with the car's heading (the map's NorthAngle,
           the same value the N on the radar ring rides). The strip covers three full turns so it never runs out.
  players  a third copy of the game's off-screen-arrow layer (hud_anchored_items, the arrows that sit on the minimap's
           edge pointing at players off the map), squeezed into the strip. Whether its ring turns into a flat oval that
           spreads the arrows along the bar, or stays a circle, is what this test is for.
  where    the strip is 520 x 56 map units (650 x 70 on screen), one grid line under the top edge, centred for a 21:9
           screen (3840x1600) at HUD 66% with the Standard map. Other screens: later, through the Screen setting.

Run on the committed minimap zip (after v7f), then set_minimap_layout.py Standard and set_brand.py. Refuses twice.
python -I tools/make_navi_compass.py <UI.zip>
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK compass (experimental)'
ENTRY = 'Controls/HUDAnnaControl.xaml'
W, H = 520.0, 56.0                    # map units (x1.25 on screen)
SPAN = 180.0                          # degrees across the window
K = W / SPAN                          # map units per degree
TURNS = 540                           # strip runs -540..+540 deg
# 21:9 at 66%: HUD 3927.3 x 1636.4; map cell top-left at HUD (7, 792.4 from the top); strip top 12 from the top
HUD_W, HUD_H = 3927.3, 1636.4
MAP_LEFT, MAP_TOP_FROM_TOP = 7.0, HUD_H - 844
DX = ((HUD_W / 2 - W * 1.25 / 2) - MAP_LEFT) / 1.25
DY = (12 - MAP_TOP_FROM_TOP) / 1.25
LABELS = {0: 'N', 45: 'NE', 90: 'E', 135: 'SE', 180: 'S', 225: 'SW', 270: 'W', 315: 'NW'}


def g(v):
    return f'{round(v, 3):g}'


def strip():
    parts = []
    for b in range(-TURNS, TURNS + 1, 15):
        x = (b + TURNS) * K
        major = b % 45 == 0
        h = 9 if major else 5
        parts.append(f'<local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="1" Height="{h}" Margin="{g(x - 0.5)},0,0,6" Color="{"#CCFFFFFF" if major else "#66FFFFFF"}"/>')
        if major:
            name = LABELS[b % 360]
            col = '#FFC9A6FF' if name == 'N' else '#FFFFFFFF'
            parts.append(f'<Grid HorizontalAlignment="Left" VerticalAlignment="Top" Width="40" Margin="{g(x - 20)},8,0,0"><local:FZTextBlock Text="{name}" '
                         f'FontFamily="Horizon_C" CapHeight="9.6" TrackingAdjust="-0.02" Color="{col}" HorizontalAlignment="Center" '
                         f'Effect="{{StaticResource VCCC_Effect_TextEdge}}"/></Grid>')
    ind = '\n' + ' ' * 32
    return ind + ind.join(parts)


def block():
    total = (2 * TURNS) * K
    add = W / 2 - TURNS * K
    return f'''
                <!-- {MARK}: top-centre strip, shown only by the Compass layout (tools/make_navi_compass.py) -->
                <Grid x:Name="VCCC_Compass" Visibility="Collapsed" Grid.Column="0" Grid.Row="1" HorizontalAlignment="Left" VerticalAlignment="Top" Width="{g(W)}" Height="{g(H)}" Margin="0,0,{g(460 - W)},0" IsHitTestVisible="False" ZPanel.ZIndex="20"> <!-- the margin keeps it from widening the map column -->
                    <Grid.RenderTransform><TranslateTransform X="{g(DX)}" Y="{g(DY)}"/></Grid.RenderTransform>
                    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_Square}}" Color="#A6050508"/>
                    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_StrokeHair}}" Color="#FF000000"/>
                    <Decorator ClipToBounds="True">
                        <Grid HorizontalAlignment="Left" Width="{g(total)}">
                            <Grid.RenderTransform><TranslateTransform X="{{Binding NorthAngle, ElementName=MiniMapView, Converter={{StaticResource VCCC_Converter_CompassX}}}}"/></Grid.RenderTransform>{strip()}
                        </Grid>
                    </Decorator>
                    <local:FZMaterial HorizontalAlignment="Center" VerticalAlignment="Bottom" Width="2" Height="14" Margin="0,0,0,3" Color="#FFC9A6FF"/> <!-- your heading -->
                    <local:FZMaterial Style="{{StaticResource A_Style_FZMaterial_MiniMapAnchoredItems}}"> <!-- the off-screen player arrows, a third copy -->
                        <Grid>
                            <local:MapViewControllerTrackingMiniMapAnchoring x:Name="VCCC_CompassView"
                                IsRotatedToCarHeading="true"
                                MinSpeed="{{StaticResource A_Double_MiniMap_MinSpeed}}"
                                MaxSpeed="{{StaticResource A_Double_MiniMap_MaxSpeed}}"
                                MinDistance="{{StaticResource A_Double_MiniMap_MinDistance}}"
                                MaxDistance="{{StaticResource A_Double_MiniMap_MaxDistance}}"
                                MinFOV="{{StaticResource A_Double_MiniMap_MinFOV}}"
                                MaxFOV="{{StaticResource A_Double_MiniMap_MaxFOV}}"
                                MinElevation="{{StaticResource A_Double_MiniMap_MinElevation}}"
                                MaxElevation="{{StaticResource A_Double_MiniMap_MaxElevation}}"
                                PositionInViewportY="{{StaticResource A_Double_MiniMap_PositionInViewportY}}"
                                PositionInViewportX="{{StaticResource A_Double_MiniMap_PositionInViewportX}}"
                                MaxiumProjectionSize="{{StaticResource A_Double_MiniMap_MaxiumProjectionSize}}"
                                ViewportExtentBottom="{{Binding (local:BindingProxy.B), RelativeSource={{RelativeSource AncestorType=local:FZMaterial}}}}"
                                ViewportExtentTop="{{Binding (local:BindingProxy.A), RelativeSource={{RelativeSource AncestorType=local:FZMaterial}}}}"
                                ElementToTrack="{{Binding ElementToTrack, RelativeSource={{RelativeSource FindAncestor, AncestorType={{x:Type local:HUDAnnaControl}}}}}}"
                                ViewContextDataSource="{{Binding MapViewContextDataSource}}"/>
                            <local:MapCustomRenderElement Alpha="1.0" MapProfile="hud_anchored_items" MapId="default" MapView="{{Binding ElementName=VCCC_CompassView}}"/>
                        </Grid>
                    </local:FZMaterial>
                </Grid>
'''


def minimap(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v7f' not in t:
        raise SystemExit('needs navi v7f first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    conv = (f'            <local:LinearTransformConverter x:Key="VCCC_Converter_CompassX" Scale="{g(-K)}" Add="{g(W / 2 - TURNS * K)}"/> '
            f'<!-- {MARK}: heading -> strip offset -->\n')
    anchor = '            <local:AnglePositionConverter x:Key="VCCC_AnglePositionConverter_RingX"'
    if t.count(anchor) != 1:
        raise SystemExit('converter anchor not found')
    t = t.replace(anchor, conv + anchor)
    a = '                <!-- navi v4.9: the whole navi stack 1.25x from its top-left corner'
    if t.count(a) != 1:
        raise SystemExit('stack anchor not found')
    t = t.replace(a, block().lstrip('\n') + a)
    return t.replace('\n', nl)


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, ENTRY, minimap)
    mv.repack(z, z + '.new', {ENTRY: data})
    os.replace(z + '.new', z)
    print(f'compass strip added (hidden): {z}; offset {g(DX)},{g(DY)} map units')


if __name__ == '__main__':
    main()
