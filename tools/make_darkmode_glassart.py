"""Test versions of the Glass pause screen with the tile pictures showing (VCCC-DarkMode-GlassArt), and the same with
a light chasing round the highlighted tile (VCCC-DarkMode-GlassArt-Chase).

Why Glass tiles go black: glass blurs whatever the last glass capture saw, and on the pause screen that's the world
behind the menu, not the tile's own picture. So laying glass over a picture swaps the picture for the blurred world.
Here the order flips: the glass goes in first (the same dark glass the text tiles use), and the picture sits on top
of it at ART_OPACITY (a bit more on the highlighted tile). The picture and the glass both come from parts that already
work; nothing new is captured. The picture draws with the tile from the first frame; the glass fills in under it when
the game's tile intro finishes.

Tiles drawn by code (garage / upgrade screens, Shared_TiledMenus) keep a flat tint instead: their content can't be
split into picture and text.

--chase: when a tile gets highlighted, four thin lines draw round its edge one after another (top, right, bottom,
left; CHASE_STEP each), then fade into a thin border that stays while it's highlighted. Size-independent (each line
scales from 0 to full length, like the map's boot bar). The game's own focus ring is made invisible (kept in place).
Colours are two keys in Global_Colors.xaml (VCCC_Color_TileChase, VCCC_Color_TileChaseSettle): --chase-colour /
--settle-colour, hex AARRGGBB.

Built from VCCC-DarkMode-Glass, so rerun after tools/make_darkmode_glass.py.

python -I tools/make_darkmode_glassart.py
python -I tools/make_darkmode_glassart.py --chase [--chase-colour FFFFFFFF] [--settle-colour CCFFFFFF]
"""
import argparse
import json
import os
import re
import shutil
import sys
import xml.dom.minidom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_darkmode_glass as glass  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'mods', 'VCCC-DarkMode-Glass', 'mediapc')
UI = os.path.join('mediapc', 'UI')
ART_OPACITY, ART_FOCUSED = 0.35, 0.5
TILED_TINT, TILED_FOCUSED = 'BF', 'A6'      # flat tint for the code-built tiles
CHASE_STEP = 0.03                            # seconds per edge (0.1 felt sluggish, 0.06 still lagged)
GLASS_TINT, GLASS_FOCUSED = 'D0', 'A8'       # pause tile glass, a good bit darker than Glass's 8C / 66
MENU_SCALE = 1.4                             # menu rows / headers 40% darker than Glass (0.75 read too bright)
LINE = 2                                     # chase line thickness
LAYERS = {   # file -> layer styles whose picture goes on top of the glass
    os.path.join('Resources', 'Anthem', 'Global_KitParts.xaml'): ['VCCC_Style_TileDim'],
    os.path.join('Scenes', 'Anthem', 'A_PauseMenu.xaml'): ['VCCC_Style_TileDim'],
    os.path.join('Resources', 'Anthem', 'Shared_FeaturedLiveTile.xaml'): ['VCCC_Style_FeaturedDim', 'VCCC_Style_FeaturedItemDim'],
}
STYLE_HOME = {'VCCC_Style_TileDim': os.path.join('Resources', 'Anthem', 'Global_KitParts.xaml'),
              'VCCC_Style_FeaturedDim': os.path.join('Resources', 'Anthem', 'Shared_FeaturedLiveTile.xaml'),
              'VCCC_Style_FeaturedItemDim': os.path.join('Resources', 'Anthem', 'Shared_FeaturedLiveTile.xaml')}


def read(dst, rel):
    raw = open(os.path.join(dst, UI, rel), 'rb').read()
    return raw, raw.decode('utf-8-sig').replace('\r\n', '\n')   # edited with plain newlines, written back as they were


def write(dst, rel, raw, t):
    if b'\r\n' in raw:
        t = t.replace('\n', '\r\n')
    data =(b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t.encode('utf-8')
    try:
        xml.dom.minidom.parseString(data)
    except Exception:
        try:
            xml.dom.minidom.parseString(raw)
        except Exception:
            pass    # the stock copy isn't strict XML either
        else:
            raise
    open(os.path.join(dst, UI, rel), 'wb').write(data)


def art_style(t, layer):
    """A Grid style for the picture group: ART_OPACITY, ART_FOCUSED while highlighted (same focus binding as the layer's
    own style), defined right after that layer style."""
    m = re.search(r'<Style x:Key="' + layer + r'" TargetType="([^"]+)">.*?</Style>', t, re.S)
    if not m:
        raise SystemExit(f'{layer} not found')
    b = re.search(r'<DataTrigger Binding="([^"]+)" Value="True">', m.group(0))
    target = m.group(1).replace('FZMaterial', 'Grid').replace('local:Grid', 'Grid')
    key = layer.replace('VCCC_Style_', 'VCCC_Style_Art_')
    style = (f'\n    <Style x:Key="{key}" TargetType="{target}"> <!-- VCCC GlassArt: the picture over the glass -->\n'
             f'        <Setter Property="Opacity" Value="{ART_OPACITY:g}" />\n'
             f'        <Setter Property="IsHitTestVisible" Value="False" />\n'
             f'        <Style.Triggers>\n'
             f'            <DataTrigger Binding="{b.group(1)}" Value="True">\n'
             f'                <Setter Property="Opacity" Value="{ART_FOCUSED:g}" />\n'
             f'            </DataTrigger>\n'
             f'        </Style.Triggers>\n'
             f'    </Style>')
    return t[:m.end()] + style + t[m.end():], key


def flip(t, layer, key):
    """Every '<pictures...> <layer/>' inside a Grid becomes '<layer/> <Grid art style><pictures...></Grid>'."""
    n = 0
    pat = re.compile(r'^([ \t]*)<(?:local:)?FZMaterial Style="\{StaticResource ' + layer + r'\}" />\n', re.M)
    pos = 0
    while True:
        m = pat.search(t, pos)
        if not m:
            break
        # the Grid this layer sits in: walk back over Grid tags (siblings are balanced, so their Grids cancel out)
        depth, start = 0, None
        for g in reversed(list(re.finditer(r'<Grid(?=[\s>/])[^>]*?(/?)>|</Grid>', t[:m.start()]))):
            if g.group(0) == '</Grid>':
                depth += 1
            elif g.group(1):
                continue
            elif depth == 0:
                start = g.end()
                break
            else:
                depth -= 1
        if start is None:
            raise SystemExit(f'{layer}: no parent Grid')
        art = t[start:m.start()]
        if art.count('<') == 0:
            raise SystemExit(f'{layer}: nothing before the layer')
        ind = m.group(1)
        body = ''.join(ind + '    ' + line[len(ind):] + '\n' if line.strip() else '\n' for line in art.strip('\n').split('\n'))
        new = (f'\n{m.group(0).rstrip(chr(10))}\n'
               f'{ind}<Grid Style="{{StaticResource {key}}}" IsHitTestVisible="False"> <!-- VCCC GlassArt: picture over the glass (mouse clicks pass through to the tile) -->\n'
               f'{body}'
               f'{ind}</Grid>\n')
        t = t[:start] + new + t[m.end():]
        pos = start + len(new)
        n += 1
    if not n:
        raise SystemExit(f'{layer}: no layers found')
    return t, n


def chase_styles():
    """Four edge lines (each scales from 0 to full length in turn) and the border they settle into, all started when
    the tile gets keyboard focus and stopped when it loses it (DataTrigger in / StopStoryboard out, the construct the map's parked screen uses in game)."""
    focus = '{Binding IsKeyboardFocused, RelativeSource={RelativeSource AncestorType={Type ContentControl}}}'
    s, fade_at, fade_end = CHASE_STEP, CHASE_STEP * 4 + 0.08, CHASE_STEP * 4 + 0.3

    def kt(x):
        return f'0:0:{x:05.2f}'
    edges = {   # name: (alignment setters, origin, axis, edge index)
        'Top': ('<Setter Property="VerticalAlignment" Value="Top" /><Setter Property="Height" Value="%d" />' % LINE, '0,0.5', 'X', 0),
        'Right': ('<Setter Property="HorizontalAlignment" Value="Right" /><Setter Property="Width" Value="%d" />' % LINE, '0.5,0', 'Y', 1),
        'Bottom': ('<Setter Property="VerticalAlignment" Value="Bottom" /><Setter Property="Height" Value="%d" />' % LINE, '1,0.5', 'X', 2),
        'Left': ('<Setter Property="HorizontalAlignment" Value="Left" /><Setter Property="Width" Value="%d" />' % LINE, '0.5,1', 'Y', 3),
    }
    out = '    <!-- VCCC GlassArt chase: a line runs round the highlighted tile, then settles into a thin border -->\n'
    for name, (align, origin, axis, i) in edges.items():
        key = f'VCCC_Style_TileChase{name}'
        sc = '<ScaleTransform ScaleX="0" ScaleY="1" />' if axis == 'X' else '<ScaleTransform ScaleX="1" ScaleY="0" />'
        out += (f'    <Style x:Key="{key}" TargetType="{{Type FZMaterial}}">\n'
                f'        <Setter Property="Color" Value="{{StaticResource VCCC_Color_TileChase}}" />\n'
                f'        <Setter Property="IsHitTestVisible" Value="False" />\n'
                f'        {align}\n'
                f'        <Setter Property="RenderTransformOrigin" Value="{origin}" />\n'
                f'        <Setter Property="RenderTransform"><Setter.Value>{sc}</Setter.Value></Setter>\n'
                f'        <Style.Triggers>\n'
                f'            <DataTrigger Binding="{focus}" Value="True">\n'
                f'                <DataTrigger.EnterActions>\n'
                f'                    <BeginUIStoryboard x:Name="{key}_Run"><UIStoryboard>\n'
                f'                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(ScaleTransform.Scale{axis})">\n'
                f'                            <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0" />\n'
                f'                            <DiscreteDoubleKeyFrame KeyTime="{kt(s * i)}" Value="0" />\n'
                f'                            <LinearDoubleKeyFrame KeyTime="{kt(s * (i + 1))}" Value="1" />\n'
                f'                        </DoubleAnimationUsingKeyFrames>\n'
                f'                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n'
                f'                            <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="1" />\n'
                f'                            <DiscreteDoubleKeyFrame KeyTime="{kt(fade_at)}" Value="1" />\n'
                f'                            <LinearDoubleKeyFrame KeyTime="{kt(fade_end)}" Value="0" />\n'
                f'                        </DoubleAnimationUsingKeyFrames>\n'
                f'                    </UIStoryboard></BeginUIStoryboard>\n'
                f'                </DataTrigger.EnterActions>\n'
                f'                <DataTrigger.ExitActions><StopStoryboard BeginStoryboardName="{key}_Run" /></DataTrigger.ExitActions>\n'
                f'            </DataTrigger>\n'
                f'        </Style.Triggers>\n'
                f'    </Style>\n')
    out += ('    <Style x:Key="VCCC_Style_TileChaseSettle" TargetType="{Type FZMaterial}">\n'
            '        <Setter Property="Preset" Value="{RoundtangleStroke CornerRadius=8, Thickness=1.5}" />\n'
            '        <Setter Property="Color" Value="{StaticResource VCCC_Color_TileChaseSettle}" />\n'
            '        <Setter Property="IsHitTestVisible" Value="False" />\n'
            '        <Setter Property="Opacity" Value="0" />\n'
            '        <Style.Triggers>\n'
            f'            <DataTrigger Binding="{focus}" Value="True">\n'
            '                <DataTrigger.EnterActions>\n'
            '                    <BeginUIStoryboard x:Name="VCCC_Style_TileChaseSettle_Run"><UIStoryboard>\n'
            '                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n'
            '                            <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0" />\n'
            f'                            <DiscreteDoubleKeyFrame KeyTime="{kt(fade_at)}" Value="0" />\n'
            f'                            <LinearDoubleKeyFrame KeyTime="{kt(fade_end)}" Value="1" />\n'
            '                        </DoubleAnimationUsingKeyFrames>\n'
            '                    </UIStoryboard></BeginUIStoryboard>\n'
            '                </DataTrigger.EnterActions>\n'
            '                <DataTrigger.ExitActions><StopStoryboard BeginStoryboardName="VCCC_Style_TileChaseSettle_Run" /></DataTrigger.ExitActions>\n'
            '            </DataTrigger>\n'
            '        </Style.Triggers>\n'
            '    </Style>\n')
    return out


def add_chase(dst, chase, settle):
    # colours (Global_Colors: the colourblind theme files don't carry our keys, so not Global_Theme_Default)
    rel = os.path.join('Resources', 'Anthem', 'Global_Colors.xaml')
    raw, t = read(dst, rel)
    t = re.sub(r'\n *<Color x:Key="VCCC_Color_TileChase(Settle)?">[^<]*</Color>[^\n]*', '', t)
    m = re.search(r'\n([ \t]*)<Color x:Key="A_Color_LoadingSpinner_Default">', t)
    if not m:
        raise SystemExit('Global_Colors anchor not found')
    t = (t[:m.start()] + f'\n{m.group(1)}<Color x:Key="VCCC_Color_TileChase">#{chase}</Color> <!-- VCCC GlassArt chase line -->'
         f'\n{m.group(1)}<Color x:Key="VCCC_Color_TileChaseSettle">#{settle}</Color> <!-- the border it settles into -->' + t[m.start():])
    write(dst, rel, raw, t)
    # styles before the tile button template, the lines and border inside it, the game's own ring invisible
    rel = os.path.join('Resources', 'Anthem', 'Global_KitParts.xaml')
    raw, t = read(dst, rel)
    k = t.index('x:Key="H_Template_TileButton"')
    k = t.rindex('<ControlTemplate', 0, k)
    k = t.rindex('\n', 0, k) + 1
    t = t[:k] + chase_styles() + t[k:]
    e = t.index('x:Key="H_Template_TileButton"')
    end = t.index('</ControlTemplate>', e)
    body = t[e:end]
    for a, b in (('InnerColor="{StaticResource H_Color_StrokeHighlight_DefaultInner}"', 'InnerColor="#00000000"'),
                 ('OuterColor="{StaticResource H_Color_StrokeHighlight_DefaultOuter}"', 'OuterColor="#00000000"')):
        if body.count(a) != 1:
            raise SystemExit(f'focus ring: {a}')
        body = body.replace(a, b)
    cp = '                <ContentPresenter />\n'
    if body.count(cp) != 1:
        raise SystemExit('tile button ContentPresenter not found')
    I = ' ' * 16
    overlay = (f'{I}<Grid IsHitTestVisible="False"> <!-- VCCC GlassArt chase -->\n'
               + ''.join(f'{I}    <FZMaterial Style="{{StaticResource VCCC_Style_TileChase{n}}}" />\n' for n in ('Top', 'Right', 'Bottom', 'Left'))
               + f'{I}    <FZMaterial Style="{{StaticResource VCCC_Style_TileChaseSettle}}" />\n'
               f'{I}</Grid>\n')
    body = body.replace(cp, cp + overlay)
    t = t[:e] + body + t[end:]
    write(dst, rel, raw, t)


def menus_lighter(dst):
    """Text menus (settings, lists) scaled by MENU_SCALE: the row glass (#66 / the 40% and 20% glass keys used
    by the row triggers) and the section headers (#CC). Only these two files, so the pause tiles keep their own levels."""
    def scaled(alpha):
        return '%02X' % min(0xF2, round(int(alpha, 16) * MENU_SCALE))   # never quite solid
    rel = os.path.join('Resources', 'Anthem', 'Shared_TextMenus.xaml')
    raw, t = read(dst, rel)
    n = t.count('Color="#66000000" />')
    t = t.replace('Color="#66000000" />', f'Color="#{scaled("66")}000000" />')
    t = t.replace('Value="{StaticResource H_Color_Glass_Purple_40pc}"', f'Value="#{scaled("66")}000000"')
    t = t.replace('Value="{StaticResource H_Color_Glass_Purple_20pc}"', f'Value="#{scaled("33")}000000"')
    if n < 2:
        raise SystemExit(f'menu rows: found {n}')
    write(dst, rel, raw, t)
    rel = os.path.join('Resources', 'Anthem', 'Shared_OptionsScreens.xaml')
    raw, t = read(dst, rel)
    if t.count('Color="#CC000000"') < 1:
        raise SystemExit('options header not found')
    t = t.replace('Color="#CC000000"', f'Color="#{scaled("CC")}000000"')
    write(dst, rel, raw, t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chase', action='store_true', help='build VCCC-DarkMode-GlassArt-Chase: plus the border chase')
    ap.add_argument('--chase-colour', default='FFFFFFFF', help='chase line colour, AARRGGBB')
    ap.add_argument('--settle-colour', default='CCFFFFFF', help='the border it settles into, AARRGGBB')
    ap.add_argument('--out', help='mod folder name (default VCCC-DarkMode-GlassArt[-Chase])')
    a = ap.parse_args()
    name = a.out or ('VCCC-DarkMode-GlassArt-Chase' if a.chase else 'VCCC-DarkMode-GlassArt')
    dst = os.path.join(ROOT, 'mods', name)
    keep = {'README.md', 'mod.json'}
    if os.path.isdir(dst):
        for n in os.listdir(dst):
            if n not in keep:
                p = os.path.join(dst, n)
                shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    else:
        os.makedirs(dst)
    shutil.copytree(SRC, os.path.join(dst, 'mediapc'))
    keys = {}
    for layer, home in STYLE_HOME.items():   # the picture styles first, next to the layer styles they mirror
        raw, t = read(dst, home)
        t, keys[layer] = art_style(t, layer)
        write(dst, home, raw, t)
    total = 0
    for rel, layers in LAYERS.items():
        raw, t = read(dst, rel)
        for layer in layers:
            t, n = flip(t, layer, keys[layer])
            total += n
        write(dst, rel, raw, t)
    rel = os.path.join('Resources', 'Anthem', 'Shared_TiledMenus.xaml')
    raw, t = read(dst, rel)
    t = glass.glass(t, 'VCCC_Style_TiledDim', TILED_TINT, TILED_FOCUSED, keep_preset=True)
    write(dst, rel, raw, t)
    # pause tile glass darker (only the colours: the glass preset stays)
    for layer, home in STYLE_HOME.items():
        raw, t = read(dst, home)
        t = glass.glass(t, layer, GLASS_TINT, GLASS_FOCUSED, keep_preset=True)
        write(dst, home, raw, t)
    menus_lighter(dst)
    rel = os.path.join('Resources', 'Anthem', 'Shared_TiledMenus.xaml')
    raw, t = read(dst, rel)
    write(dst, rel, raw, t)
    if a.chase:
        add_chase(dst, a.chase_colour, a.settle_colour)
    meta = os.path.join(dst, 'mod.json')
    if not os.path.exists(meta):
        summary = ('Glass pause screen with the tile pictures showing through, and a light that runs round the highlighted tile.'
                   if a.chase else 'Glass pause screen with the tile pictures showing through the dark glass, there from the first frame.')
        json.dump({'order': 10, 'variantOf': 'VCCC-DarkMode', 'title': name, 'experimental': True, 'summary': summary},
                  open(meta, 'w', encoding='utf-8'), separators=(',', ':'))
    print(f'Built {dst}: {total} tile picture group(s) moved over the glass (opacity {ART_OPACITY:g} / {ART_FOCUSED:g})'
          + (f'; chase #{a.chase_colour}, settles #{a.settle_colour}' if a.chase else ''))


if __name__ == '__main__':
    main()
