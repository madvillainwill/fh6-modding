"""Minimap build 30: build 29 rebuilt at a new size, see-through, with the north marker kept inside the map.

- Map 442x860 (29: 340x720): 30% wider and taller, leaving the top-left skills / convoy area clear at a ~66% HUD.
- Camera looks straight down (elevation 89, stock 60) through a narrow lens (FOV 30, stock 55) from further back
  (distance 1360), so the map reads flat and sharp like the vibecheckGPS web map instead of tilted and smeared.
- The map itself is 30% see-through (Opacity 0.7); frame, flash, neon chase and GPS tag stay solid.
- The "N" marker ran round the stock map's ellipse (263 x 83 units) and ended up outside the tall map;
  it now runs just inside our edges.
- Zoomed out like the vibecheckGPS web map: camera distance 184 -> 700 (near the stock 500-700), so the map art is
  barely stretched and looks sharp; zoom limit scaled to match. Event icons stay hidden (their HUD range pushed out).
  roads_only() (art hidden) is kept for a roads-only look but not used. VCCC-MapHD stays retired.
- ForzaLink / chat options: square boxes with a monochrome gradient (no curved mask), thin grey outline.
- Everything else as build 29 (the neon chase is recomputed for the new size). The location banner and
  player list move to the column right of the map (tools/make_hud_layout.py defaults).

python -I tools/make_minimap_30.py [--width 442 --height 1200 --opacity 0.7 --distance 700]
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_29 as m29  # noqa: E402

B = m29.B
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b30')
JOBS = [('UI_27_sleek.zip', 'UI_30_wide.zip'), ('UI_27n_sleek_northup.zip', 'UI_30n_wide_northup.zip')]


def edits30(t, a):
    reps = [
        (f'<System:Double x:Key="A_Double_Map_Height">{a.height}</System:Double> <!-- VCCC 29: 50% taller (28: 480) -->',
         f'<System:Double x:Key="A_Double_Map_Height">{a.height}</System:Double> <!-- VCCC 30: as tall as the left column allows at ~66% HUD (29: 720) -->'),
        (f'<System:Double x:Key="A_Double_Map_Width">{a.width}</System:Double> <!-- VCCC 28: narrower (21: 470); stock 300 -->',
         f'<System:Double x:Key="A_Double_Map_Width">{a.width}</System:Double> <!-- VCCC 30: 30% wider (28/29: 340); stock 300 -->'),
        ('                    <Grid>\n                        <DockPanel VerticalAlignment="Top" Height="{StaticResource A_Double_Map_Height}">\n',
         f'                    <Grid Opacity="{a.opacity:g}"> <!-- VCCC 30: the map is a little see-through -->\n'
         '                        <DockPanel VerticalAlignment="Top" Height="{StaticResource A_Double_Map_Height}">\n'),
        ('<local:AnglePositionConverter x:Key="A_AnglePositionConverter_NorthX" Cosine="False" ResultScale="-263" />',
         f'<local:AnglePositionConverter x:Key="A_AnglePositionConverter_NorthX" Cosine="False" ResultScale="-{a.width / 2 - 18:g}" /> <!-- VCCC 30: inside our map (stock 263) -->'),
        ('<local:AnglePositionConverter x:Key="A_AnglePositionConverter_NorthY" Cosine="True" ResultScale="-83" />',
         f'<local:AnglePositionConverter x:Key="A_AnglePositionConverter_NorthY" Cosine="True" ResultScale="-{a.height / 2 - 18:g}" /> <!-- VCCC 30: inside our map (stock 83) -->'),
    ]
    if a.distance != 184:
        proj = round(262 * a.distance / 184)
        reps += [
            ('<System:Double x:Key="A_Double_MiniMap_MinDistance">184</System:Double>',
             f'<System:Double x:Key="A_Double_MiniMap_MinDistance">{a.distance:g}</System:Double> <!-- VCCC 30: zoomed out so the map art is stretched less (23-29: 184) -->'),
            ('<System:Double x:Key="A_Double_MiniMap_MaxDistance">184</System:Double>',
             f'<System:Double x:Key="A_Double_MiniMap_MaxDistance">{a.distance:g}</System:Double> <!-- VCCC 30: same as near (23-29: 184) -->'),
            ('<System:Double x:Key="A_Double_MiniMap_MaxiumProjectionSize">262</System:Double>',
             f'<System:Double x:Key="A_Double_MiniMap_MaxiumProjectionSize">{proj}</System:Double> <!-- VCCC 30: scaled with the distance (23-29: 262) -->'),
        ]
    for key, val, why in (('MinFOV', a.fov, 'narrow lens, near-flat like a printed map'), ('MaxFOV', a.fov, 'same'),
                          ('MinElevation', a.elevation, 'looking straight down, no tilt smearing the far half'), ('MaxElevation', a.elevation, 'same')):
        stock = '55.0' if 'FOV' in key else '60.0'
        reps.append((f'<System:Double x:Key="A_Double_MiniMap_{key}">{stock}</System:Double>',
                     f'<System:Double x:Key="A_Double_MiniMap_{key}">{val:g}</System:Double> <!-- VCCC 30: {why} (stock {stock}) -->'))
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'30 edit: expected once, found {t.count(old)}: {old[:90]!r}')
        t = t.replace(old, new)
    return t


ROADS = 'MapProfiles/MapProfileBrioHud.xml'


def roads_only(t):
    """Hide the blurry map-art layers; the game's crisp vector roads stay, on the map's dark background."""
    reps = [
        ('<Symbolizer type="tiles_fow" sort_order="0"><Texture resource_key="background_textures_3"/><ColourPrimary r="255" g="255" b="255" a="110"/>',
         '<Symbolizer type="tiles_fow" sort_order="0"><Texture resource_key="background_textures_3"/><ColourPrimary r="255" g="255" b="255" a="0"/> <!-- VCCC 30: art hidden, crisp roads only (18-29: a=110) -->'),
        ('<Symbolizer type="tiles_fow" sort_order="1"><Texture resource_key="background_textures_3"/><VisibleRange resource_key="vccc_tiles_visible_range"/>',
         '<Symbolizer type="tiles_fow" sort_order="1"><Texture resource_key="background_textures_3"/><ColourPrimary r="255" g="255" b="255" a="0"/><VisibleRange resource_key="vccc_tiles_visible_range"/> <!-- VCCC 30: art hidden -->'),
    ]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'roads edit: expected once, found {t.count(old)}: {old[:80]!r}')
        t = t.replace(old, new)
    return t


SHARED = 'MapProfiles/MapIncludes/MapIncludeSharedResources.xml'


def keep_icons_hidden(t):
    """The HUD shows event / activity icons once the camera is past 330-360; the user keeps them off the minimap,
    so push that out of reach now the map sits further back."""
    old = '<Resource key="static_icon_visible_range" min_distance="330" min_fade_distance="360" max_distance="0" max_fade_distance="0" />'
    if t.count(old) != 1:
        raise SystemExit(f'icon range: expected once, found {t.count(old)}')
    return t.replace(old, '<Resource key="static_icon_visible_range" min_distance="50000" min_fade_distance="50030" max_distance="0" max_fade_distance="0" /> <!-- VCCC 30: event icons stay off the zoomed-out minimap (stock 330/360) -->')


LINK_GRAD = ('<local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_LinkGrad" CornerRadius="0,0,0,0" GradientAngle="0" '
             'GradientColorA="#E65A5E66" GradientColorB="#E6141418"/> <!-- VCCC 30: ForzaLink options, square, monochrome gradient -->')
LINK_GRAD_SEL = ('<local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_LinkGradSel" CornerRadius="0,0,0,0" GradientAngle="0" '
                 'GradientColorA="#F2D8DCE1" GradientColorB="#F24E545C"/> <!-- VCCC 30: selected option, lighter -->')


def forzalink(t):
    """ForzaLink / quick-chat options: square boxes (no curved mask) with a monochrome gradient, thin grey outline."""
    I = ' ' * 16
    reps = [
        ('<local:FZMaterialPresetGlass x:Key="A_FZMaterialPresetGlass_CommandItemBackground"\n                BlurAmount="Medium"/>',
         '<local:FZMaterialPresetGlass x:Key="A_FZMaterialPresetGlass_CommandItemBackground"\n                BlurAmount="Medium"/>\n'
         f'            {LINK_GRAD}\n            {LINK_GRAD_SEL}'),
        (f'{I}<Setter Property="Preset" Value="{{StaticResource A_FZMaterialPresetGlass_CommandItemBackground}}"/>\n'
         f'{I}<Setter Property="Color" Value="{{StaticResource A_Color_HUDAnna_CommandGlassPanel}}"/>\n'
         f'{I}<Setter Property="ImageSource" Value="{{Binding MaskImageSource}}"/>\n'
         f'{I}<Setter Property="UVMap" Value="{{StaticResource A_FZMaterialUVMap_CommandItem}}"/>\n',
         f'{I}<Setter Property="Preset" Value="{{StaticResource VCCC_Preset_LinkGrad}}"/> <!-- VCCC 30: square gradient, no curved mask -->\n'
         f'{I}<Setter Property="Color" Value="#FFFFFFFF"/>\n'),
        ('                        <Setter Property="Preset" Value="{StaticResource A_FZMaterialPreset_FlatPanel_Base}"/>\n'
         '                        <Setter Property="Color" Value="{Binding Source, Converter={StaticResource A_Converter_ANNA_MenuColour}}"/>\n',
         '                        <Setter Property="Preset" Value="{StaticResource VCCC_Preset_LinkGradSel}"/> <!-- VCCC 30: selected, lighter grey -->\n'
         '                        <Setter Property="Color" Value="#FFFFFFFF"/>\n'),
        (f'{I}<Setter Property="ImageSource" Value="{{Binding Items.Count, RelativeSource={{RelativeSource AncestorType=local:CommonListBox}}, Converter={{StaticResource A_Converter_ItemsCountToCommandTitleMaskImageSource}}, FallbackValue={{StaticResource PART_BitmapImage_CommandItem_Mask_Any}}}}"/>\n'
         f'{I}<Style.Triggers>\n'
         '                    <DataTrigger Binding="{Binding DataContext.IsMapVisible, RelativeSource={RelativeSource AncestorType=local:CommonListBox}}" Value="{StaticResource A_Boolean_False}">\n'
         '                        <Setter Property="ImageSource" Value="{StaticResource PART_BitmapImage_CommandItem_Mask_Any}"/>\n'
         '                    </DataTrigger>\n'
         f'{I}</Style.Triggers>\n',
         ''),
        (f'{I}<Setter Property="ImageSource" Value="{{Binding OutlineImageSource}}"/>\n'
         f'{I}<Setter Property="UVMap" Value="{{StaticResource A_FZMaterialUVMap_CommandItem}}"/>\n'
         f'{I}<Setter Property="Color" Value="{{Binding Source, Converter={{StaticResource A_Converter_ANNA_MenuColour}}}}"/>\n',
         f'{I}<Setter Property="Preset" Value="{{StaticResource VCCC_Preset_StrokeSquare2}}"/> <!-- VCCC 30: thin square outline -->\n'
         f'{I}<Setter Property="Color" Value="#59FFFFFF"/>\n'),
    ]
    for old, new in reps:
        if t.count(old) != 1:
            raise SystemExit(f'forzalink edit: expected once, found {t.count(old)}: {old.strip()[:80]!r}')
        t = t.replace(old, new)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--width', type=int, default=442)
    ap.add_argument('--height', type=int, default=560)
    ap.add_argument('--opacity', type=float, default=0.7)
    ap.add_argument('--you', type=float, default=13)
    ap.add_argument('--fov', type=float, default=30)
    ap.add_argument('--elevation', type=float, default=89)
    ap.add_argument('--distance', type=float, default=1360, help='minimap camera distance; bigger = zoomed out (23-29: 184)')
    a = ap.parse_args()
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        zf = os.path.join(B, src)
        args = []
        for entry, fn in ((m29.ENTRY, lambda s: forzalink(edits30(m29.anna(s, a), a))), (m29.VEH, lambda s: m29.vehicles(s, a.you)), (SHARED, keep_icons_hidden)):
            p = os.path.join(W, dst + '__' + entry.split('/')[-1])
            open(p, 'wb').write(m29.rewrite(zf, entry, fn))
            args.append(f'{entry}={p}')
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, os.path.join(B, dst)] + args,
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
