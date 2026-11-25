"""Navi v9: the round after the 11-25 01:46 video.

  title    VIBELINK// gets a proper black outline and a plain afterimage: every 10 s it slides a little right, three
           purple copies trail behind it and fade, ONLINE shows next to it for that moment, then it slides home. The old
           five-copy trail (never visible in game) and the grey glitch copy go. The build line hides only during the slide.
  build    smaller, pure white, lifted off the title line
  5G       moved right so it clears COMMS//
  white    GPS//, COMMS//, 5G and the build line all the same white
  dish     the satellite becomes a dish that slowly fades in and out and swings to face the other way
  compass  wider and shorter (650 x 44), 25% more see-through
  map      everyone who isn't a friend is mint again (minimap, main map, edge arrows)
  radar    your own car on the radar is the same amber chevron as your minimap marker (others keep the sprite)

Run on the committed minimap zip (after make_navi_v8b.py), then set_minimap_layout.py Standard, set_minimap_compass.py
off, set_minimap_marker.py Chevron and set_brand.py. Refuses twice.  python -I tools/make_navi_v9.py [<UI.zip>]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402
import make_navi_compass as mnc  # noqa: E402
import set_minimap_marker as smm  # noqa: E402

MARK = 'vibeLiNK navi v9'
PURPLE = '#FF9B30FF'
CYCLE = 10.0
SLIDE = 16                  # stack units (inside the title's 1.5x width)
COMPASS_W, COMPASS_H, COMPASS_GLASS = 650.0, 44.0, '7C'
MINT = 'r="120" g="255" b="200"'
WHITE = 'r="255" g="255" b="255"'
INC = 'MapProfiles/MapIncludes/'
RADAR = 'Controls/HUDProximityRadarControl.xaml'


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:100]}')
    return t.replace(a, b)


def kt(s):
    return f'0:0:{s:05.2f}'


def keys(prop, pts, linear=True):
    out = [f'<DiscreteDoubleKeyFrame KeyTime="{kt(pts[0][0])}" Value="{pts[0][1]}"/>']
    for t, v, *mode in pts[1:]:
        kind = 'Discrete' if (mode and mode[0] == 'd') or not linear else 'Linear'
        out.append(f'<{kind}DoubleKeyFrame KeyTime="{kt(t)}" Value="{v}"/>')
    return (f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="{prop}">' + ''.join(out)
            + '</DoubleAnimationUsingKeyFrames>')


def style(key, target, base_opacity, anims):
    return (f'            <Style x:Key="{key}" TargetType="{{x:Type {target}}}">\n'
            f'                <Setter Property="IsHitTestVisible" Value="False"/>\n'
            f'                <Setter Property="Opacity" Value="{base_opacity}"/>\n'
            '                <Style.Triggers><EventTrigger RoutedEvent="FrameworkElement.Loaded"><local:BeginUIStoryboard>'
            f'<local:UIStoryboard RepeatBehavior="Forever" Duration="{kt(CYCLE)}">' + ''.join(anims)
            + '</local:UIStoryboard></local:BeginUIStoryboard></EventTrigger></Style.Triggers>\n            </Style>\n')


X = '(UIElement.RenderTransform).(TranslateTransform.X)'
OP = 'Opacity'


def styles():
    s = f'            <!-- {MARK}: title slide + afterimage + ONLINE, every {CYCLE:g} s from load -->\n'
    s += style('VCCC_Style_TitleSlide', 'Grid', 1, [keys(X, [(0, 0), (1.0, 0, 'd'), (1.25, SLIDE), (1.6, SLIDE, 'd'), (1.85, 0), (CYCLE, 0, 'd')])])
    for k, a in ((1, 0.55), (2, 0.32), (3, 0.15)):
        s += style(f'VCCC_Style_TitleTrail{k}', 'Grid', 0, [
            keys(OP, [(0, 0), (1.0, 0, 'd'), (1.05, a), (1.25, a, 'd'), (1.6, 0), (CYCLE, 0, 'd')]),
            keys(X, [(0, 0), (1.0, 0, 'd'), (1.25, SLIDE - 6 * k), (1.6, SLIDE - 6 * k, 'd'), (1.61, 0, 'd'), (CYCLE, 0, 'd')])])
    s += style('VCCC_Style_TitleOnline', 'Grid', 0, [keys(OP, [(0, 0), (1.0, 0, 'd'), (1.1, 1), (1.7, 1, 'd'), (1.9, 0), (CYCLE, 0, 'd')])])
    s += style('VCCC_Style_BrandShow', 'local:FZTextBlock', 1, [keys(OP, [(0, 1), (0.95, 1, 'd'), (1.0, 0), (1.9, 0, 'd'), (2.05, 1), (CYCLE, 1, 'd')])])
    s += style('VCCC_Style_DishSwing', 'Grid', 1, [
        keys(OP, [(0, 1), (2.5, 0.35), (5.0, 1), (7.5, 0.35), (CYCLE, 1)]),
        keys('(UIElement.RenderTransform).(ScaleTransform.ScaleX)', [(0, 1), (4.0, 1, 'd'), (5.0, -1), (9.0, -1, 'd'), (CYCLE, 1)])])
    return s


def title(t):
    tb = 'Text="VIBELINK//" FontFamily="Horizon_C" CapHeight="8.448" TrackingAdjust="-0.02"'
    # old trail + grey glitch copy out
    t, n = re.subn(r'[ \t]*<local:FZTextBlock ' + re.escape(tb) + r' Color="#FF9B30FF" Style="\{StaticResource VCCC_Style_TitleGhost\d\}"/>[^\n]*\n', '', t)
    if n != 5:
        raise SystemExit(f'expected 5 old trail lines, got {n}')
    t, n = re.subn(r'[ \t]*<local:FZTextBlock ' + re.escape(tb) + r' Color="#59A3AAB3"[^\n]*\n', '', t)
    if n != 1:
        raise SystemExit('grey glitch copy not found once')
    main = f'<local:FZTextBlock {tb} Color="#FFFFFFFF" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>'
    i = t.index(main, t.index('<Grid x:Name="VCCC_Label"'))   # the navi title, not the boot screen's
    ind = t[t.rindex('\n', 0, i) + 1:i]
    o = 0.55
    border = ''.join(f'{ind}    <local:FZTextBlock {tb} Color="#FF000000" Margin="{dx:g},{dy:g},{-dx:g},{-dy:g}"/>\n'
                     for dx, dy in ((-o, 0), (o, 0), (0, -o), (0, o), (-o, -o), (o, -o), (-o, o), (o, o)))
    trails = ''.join(f'<Grid Style="{{StaticResource VCCC_Style_TitleTrail{k}}}"><Grid.RenderTransform><TranslateTransform/></Grid.RenderTransform>'
                     f'<local:FZTextBlock {tb} Color="{PURPLE}"/></Grid> <!-- {MARK}: afterimage -->\n{ind}' for k in (3, 2, 1))
    slide = (f'<Grid Style="{{StaticResource VCCC_Style_TitleSlide}}"> <!-- {MARK}: black outline, slides for the afterimage -->\n'
             f'{ind}    <Grid.RenderTransform><TranslateTransform/></Grid.RenderTransform>\n' + border + f'{ind}    {main}\n{ind}</Grid>')
    return t[:i] + trails + slide + t[i + len(main):]


def brand(t):
    t = once(t, f'<Grid HorizontalAlignment="Left" Margin="97,-14.8,0,0" RenderTransformOrigin="0,1"> <!-- vibeLiNK navi v8: right after VIBELINK// -->',
             f'<Grid HorizontalAlignment="Left" Margin="97,-16.8,0,0" RenderTransformOrigin="0,1"> <!-- vibeLiNK navi v8: right after VIBELINK//; {MARK}: lifted off the line -->')
    t, n = re.subn(r'(<local:FZTextBlock x:Name="VCCC_BrandText" Style="\{StaticResource VCCC_Style_BrandShow\}" Text="[^"]*" FontFamily="Horizon_C" CapHeight=")6\.336(" TrackingAdjust="-0\.02" Color=")#B3FFFFFF(")',
                   lambda m: m.group(1) + '5.4' + m.group(2) + '#FFFFFFFF' + m.group(3), t)
    if n != 1:
        raise SystemExit('brand text not found once')
    a = '<local:FZTextBlock x:Name="VCCC_BrandText"'
    i = t.index(a)
    s = t.rindex('<StackPanel Orientation="Horizontal">', 0, i)
    online = (f'<Grid Style="{{StaticResource VCCC_Style_TitleOnline}}" HorizontalAlignment="Left" VerticalAlignment="Bottom"> <!-- {MARK}: ONLINE while the title slides -->'
              f'<local:FZTextBlock Text="ONLINE" FontFamily="Horizon_C" CapHeight="5.4" TrackingAdjust="-0.02" Color="{PURPLE}" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/></Grid>\n'
              + ' ' * 32)
    return t[:s] + online + t[s:]


def bars_and_white(t):
    t = once(t, 'Margin="0,0,60,0" IsHitTestVisible="False"> <!-- vibeLiNK navi v8: bars + 5G before the key -->',
             f'Margin="0,0,44,0" IsHitTestVisible="False"> <!-- vibeLiNK navi v8: bars + 5G before the key; {MARK}: clear of COMMS// -->')
    t, n = re.subn(r'(<local:FZTextBlock Style="\{StaticResource A_Style_FZTextBlock_QuickChat\}" Text="(?:COMMS|//)" FontFamily="Horizon_C")',
                   lambda m: m.group(1) + ' Color="#FFFFFFFF"', t)
    if n != 2:
        raise SystemExit(f'expected the visible COMMS and // texts, got {n}')
    return t


SAT_OPEN = '<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Width="15" Height="15" Margin="0,0,-1,5" IsHitTestVisible="False"'


def dish(t):
    i = t.index(SAT_OPEN)
    e = t.index('>', i) + 1
    depth, end = 0, None
    for m in re.finditer(r'<(/?)Grid\b[^>]*?(/?)>', t[i:]):
        if m.group(1):
            depth -= 1
        elif not m.group(2):
            depth += 1
        if depth == 0:
            end = i + m.end()
            break
    open_tag = t[i:t.index('\n', i)]   # the tag line keeps its toggle form and comment
    body = (f'\n    <!-- {MARK}: a dish that fades in and out and swings round -->'
            f'<Grid Style="{{StaticResource VCCC_Style_DishSwing}}" RenderTransformOrigin="0.5,0.5"><Grid.RenderTransform><ScaleTransform ScaleX="1" ScaleY="1"/></Grid.RenderTransform>'
            '<Path Data="M1,4 Q6,15 14,7 Q7,10.5 1,4 Z" Fill="#FFFFFFFF"/>'
            '<Path Data="M6.8,8.6 L10.4,2.6 L11.4,3.2 L7.8,9.2 Z" Fill="#FFFFFFFF"/>'
            '<Path Data="M10,1 L13,1 L13,4 L10,4 Z" Fill="#FFFFFFFF"/>'
            '<Path Data="M5,11.5 L9,11.5 L8.2,15 L5.8,15 Z" Fill="#FFFFFFFF"/>'
            '</Grid>\n')
    return t[:i] + open_tag + body + '</Grid>' + t[end:]


def compass(t):
    mnc.W, mnc.H = COMPASS_W, COMPASS_H
    mnc.K = mnc.W / mnc.SPAN
    blk = mnc.block().replace('Color="#A6050508"', f'Color="#{COMPASS_GLASS}050508"').replace('Margin="0,0,-60,0"', f'Margin="0,0,{460 - COMPASS_W:g},0"')
    blk = re.sub(r'(<Grid HorizontalAlignment="Left" VerticalAlignment="Top" Width="40" Margin="[-\d.]+),8,0,0"', r'\1,3,0,0"', blk)
    s = t.index('<!-- vibeLiNK compass (experimental): top-centre strip')
    s = t.rindex('\n', 0, s) + 1
    g = t.index('<Grid x:Name="VCCC_Compass"', s)
    vis = 'Visibility="Collapsed"' in t[g:t.index('>', g)]
    depth, end = 0, None
    for m in re.finditer(r'<(/?)Grid\b[^>]*?(/?)>', t[g:]):
        if m.group(1):
            depth -= 1
        elif not m.group(2):
            depth += 1
        if depth == 0:
            end = g + m.end()
            break
    end = t.index('\n', end) + 1
    new = blk.lstrip('\n')
    if not vis:
        new = new.replace('<Grid x:Name="VCCC_Compass" Visibility="Collapsed"', '<Grid x:Name="VCCC_Compass"')
    t = t[:s] + new + t[end:]
    t, n = re.subn(r'<local:LinearTransformConverter x:Key="VCCC_Converter_CompassX" Scale="[-\d.]+" Add="[-\d.]+"/>',
                   f'<local:LinearTransformConverter x:Key="VCCC_Converter_CompassX" Scale="{mnc.g(-mnc.K)}" Add="{mnc.g(mnc.W / 2 - mnc.TURNS * mnc.K)}"/>', t)
    if n != 1:
        raise SystemExit('compass converter not found once')
    return t


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK navi v8b' not in t:
        raise SystemExit('needs make_navi_v8b.py first')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    # styles: the new set goes in where the old brand style was, replacing it
    bs = t.index('<Style x:Key="VCCC_Style_BrandShow"')
    bs = t.rindex('\n', 0, bs) + 1
    be = t.index('</Style>', bs) + len('</Style>\n')
    t = t[:bs] + styles() + t[be:]
    t = title(t)
    t = brand(t)
    t = bars_and_white(t)
    t = dish(t)
    t = compass(t)
    i = t.index('<UserControl.Resources>') + len('<UserControl.Resources>')
    t = t[:i] + f'\n        <!-- {MARK} (tools/make_navi_v9.py) -->' + t[i:]
    return t.replace('\n', nl)


def mint(name, pairs):
    def f(t):
        for a, b in pairs:
            if t.count(a) != 1:
                raise SystemExit(f'{name}: not found once: {a[:80]}')
            t = t.replace(a, b)
        return t
    return f


MAPS = {
    INC + 'MapIncludeHudVehicles.xml': [(f'<Resource Key="vccc_chev_mint" {WHITE} a="255" /> <!-- white now (name kept) -->', f'<Resource Key="vccc_chev_mint" {MINT} a="255" /> <!-- mint again (11-25) -->'),
                                         ('everyone else white (pause map colours)', 'everyone else mint (pause map colours)')],
    INC + 'MapIncludeMainVehicles.xml': [(f'<Resource Key="vccc_pm_mint" {WHITE} a="255" /> <!-- everyone else white (name kept) -->', f'<Resource Key="vccc_pm_mint" {MINT} a="255" /> <!-- everyone else mint -->')],
    INC + 'MapIncludeSharedResources.xml': [(f'<Resource Key="vccc_edge_grey" {WHITE} a="230" /> <!-- white now (name kept) -->', f'<Resource Key="vccc_edge_grey" {MINT} a="230" /> <!-- mint (name kept) -->'),
                                             ('<!-- edge arrows: convoy cyan, everyone else white -->', '<!-- edge arrows: convoy cyan, everyone else mint -->')],
}


def radar(t):
    if MARK in t:
        raise SystemExit('radar already applied')
    conv = (f'        <!-- {MARK}: your own car on the radar = your minimap chevron -->\n'
            '        <MappingConverter x:Key="VCCC_Converter_RadarSelf_Image" CheckEnumKey="ProximityCarTypeEnum" Default="Visible">'
            '<MappingConverterEntry Key="{x:Static ProximityCarTypeEnum.Player}" Value="Collapsed"/></MappingConverter>\n'
            '        <MappingConverter x:Key="VCCC_Converter_RadarSelf_Mark" CheckEnumKey="ProximityCarTypeEnum" Default="Collapsed">'
            '<MappingConverterEntry Key="{x:Static ProximityCarTypeEnum.Player}" Value="Visible"/></MappingConverter>\n'
            '    </UserControl.Resources>')
    t = once(t, '    </UserControl.Resources>', conv)
    img = 'Color="{Binding ProximityCarType, Converter={StaticResource A_Converter_ProximityCarType_to_Color}}"'
    t = once(t, img, img + '\n                                                              Visibility="{Binding ProximityCarType, Converter={StaticResource VCCC_Converter_RadarSelf_Image}}"')
    chev = '\n'.join(' ' * 44 + ln.strip() for ln in smm.CHEVRON.strip('\n').splitlines())
    mark = ('\n                                            <Viewbox Stretch="Uniform" Visibility="{Binding ProximityCarType, Converter={StaticResource VCCC_Converter_RadarSelf_Mark}}">\n'
            + chev + '\n                                            </Viewbox>')
    i = t.index('/>', t.index('x:Name="Image_rectangle_player"')) + 2
    return t[:i] + mark + t[i:]


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = {mv.HUD: mv.edit(f, mv.HUD, hud), RADAR: mv.edit(f, RADAR, radar)}
        for name, pairs in MAPS.items():
            data[name] = mv.edit(f, name, mint(name, pairs))
    mv.repack(z, z + '.new', data)
    os.replace(z + '.new', z)
    print('navi v9 done:', z)


if __name__ == '__main__':
    main()
