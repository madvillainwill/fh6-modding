"""VCCC-NameTags: calmer player name tags above cars (AR_OpponentLabel.xaml).

See-through: the whole tag at --opacity. Stock already fades tags on its own; this
multiplies on top. Smaller: drawn at --scale (stock 1.3).

Name only in free roam: the level/prestige boxes, the right-hand box and the badge
hide while CarLabelSessionMode is Freeroam. Races and playground games keep them,
since there they can show positions and teams.

Floated up by --lift units, with a thin neon-pink leader line from the stock pointer
arrow down to where it used to point (the car), ending in a small dot.

Built from the game's own copy in UI.zip, so a rerun after an update picks up
whatever changed. No other mod ships this file.

python -I tools/make_nametags.py [--opacity 0.45] [--scale 0.64] [--lift 70] [--line '#FFFF2BD6']
"""
import argparse
import re
import os
import zipfile
import xml.dom.minidom
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOCK = game_path.media('UI.zip')
ENTRY = 'Scenes/Anthem/AR_OpponentLabel.xaml'
OUT = os.path.join(ROOT, 'mods', 'VCCC-NameTags', 'mediapc', 'UI', 'Scenes', 'Anthem', 'AR_OpponentLabel.xaml')
CONVOY = ''                     # name colour for convoy members ('' = off: tags stay monochrome, user 2026-11-17)
CONVOY_STRANGER = '#FFA3AAB3'   # in your convoy but not a friend (only with CONVOY)
STRANGER_OPACITY = 1.0          # non-friends' names as solid as friends' (0.57 = ~40% was too hard to read on stream, 2026-11-19)
TRACK = 0.12           # letter spacing, like the LINK / vibeLiNK lettering (both Horizon A)
BOX_FILL = '#2E000000'  # box style: nearly clear dark fill
BOX_EDGE = 4           # box style: black edge, label units (x0.64 on screen)
OUTLINE = 2.5     # name outline thickness, label units (x0.64 on screen)
ARROW_TIP = -60   # roughly where the stock pointer arrow's tip sits below the label grid (its 164-unit image spans -80..+84)
ARROW_SIZE = 72   # the pointer arrow (stock 164; it's also what far-away players shrink to): small, tip kept on the same spot
ARROW_GREY = '#99000000'     # everyone else: see-through black, so the far-off crowd doesn't shout
ARROW_FRIEND = '#FFC9A6FF'   # friends and convoy: pastel purple, the map's friend arrow colour, so they stand out


def once(t, old, new, what):
    """Replace exactly one occurrence, or stop: a changed stock file should fail loudly."""
    n = t.count(old)
    if n != 1:
        raise SystemExit(f'{what}: expected 1 match, found {n}')
    return t.replace(old, new)


def freeroam_hidden(kind, indent):
    """A <kind.Style> that collapses the element in free roam. Style triggers lose to local
    values, so this only works where nothing sets Visibility on the element itself."""
    return (f'{indent}<{kind}.Style>\n'
            f'{indent}    <Style TargetType="{{x:Type {kind.split(":")[-1] if ":" not in kind else kind}}}">\n'
            f'{indent}        <Style.Triggers>\n'
            f'{indent}            <DataTrigger Binding="{{Binding CarLabelSessionMode}}" Value="{{x:Static local:CarLabelSessionMode.Freeroam}}">\n'
            f'{indent}                <Setter Property="Visibility" Value="Collapsed" />\n'
            f'{indent}            </DataTrigger>\n'
            f'{indent}        </Style.Triggers>\n'
            f'{indent}    </Style>\n'
            f'{indent}</{kind}.Style>\n')


def build(t, a):
    t = once(t, '            <ScaleTransform ScaleX="1.3"\n                            ScaleY="1.3" />',
             f'            <ScaleTransform ScaleX="{a.scale}"\n                            ScaleY="{a.scale}" /> <!-- VCCC-NameTags: smaller (stock 1.3) -->', 'scale')

    # see-through + lifted, on the content grid (its own Style only collapses it in Rivals, so no conflict)
    t = once(t, '        <Grid>\n            <FrameworkElement.Style>\n                <Style TargetType="Grid">',
             f'        <Grid Opacity="{a.opacity}"> <!-- VCCC-NameTags: see-through, floated {a.lift} up -->\n'
             f'            <Grid.RenderTransform>\n'
             f'                <TranslateTransform Y="{-a.lift}" />\n'
             f'            </Grid.RenderTransform>\n'
             f'            <FrameworkElement.Style>\n                <Style TargetType="Grid">', 'content grid')

    # name-only in free roam
    t = once(t, '                            <StackPanel Orientation="Horizontal"\n                                x:Name="LeftBoxes">\n',
             '                            <StackPanel Orientation="Horizontal"\n                                x:Name="LeftBoxes">\n'
             + freeroam_hidden('StackPanel', '                                '), 'left boxes')
    t = once(t, '                            <Control Template="{StaticResource A_ControlTemplate_CarLabel_RightBox}"\n                                     x:Name="RightBox" />',
             '                            <Control Template="{StaticResource A_ControlTemplate_CarLabel_RightBox}"\n                                     x:Name="RightBox">\n'
             + freeroam_hidden('Control', '                                ') + '                            </Control>', 'right box')
    # The badge's own Decorator sets Visibility locally, which beats any style trigger,
    # so wrap the badge in a fresh Decorator and hide that instead.
    badge = ('                                        <local:PlayerAdornmentControl Margin="4,0,0,0" \n'
             '                                                                      Style="{StaticResource A_Style_PlayerAdornmentControl_CarLabel}"\n'
             '                                                                      BadgeId="{Binding UserProfile.BadgeId}"/>')
    t = once(t, badge, '                                        <Decorator>\n'
             + freeroam_hidden('Decorator', '                                            ')
             + badge.replace('\n                                        ', '\n                                            ').replace('                                        <local:', '                                            <local:', 1)
             + '\n                                        </Decorator>', 'badge')

    # leader line: from the lifted arrow tip down to where it pointed before
    arrow = ('                    <local:FZMaterial VerticalAlignment="Bottom"\n'
             '                                      Width="164"\n'
             '                                      Height="164"\n'
             '                                      Margin="0,0,0,-80"\n'
             '                                      ImageSource="/ForzaUI;component/Textures/Anthem/Icons/Spatial/Driverlabel/Arrow.png" />')
    line = (f'\n                    <!-- VCCC-NameTags: leader line + dot down to the car -->\n'
            f'                    <local:FZMaterial VerticalAlignment="Bottom" HorizontalAlignment="Center" Width="3" Height="{a.lift}"\n'
            f'                                      Margin="0,0,0,{ARROW_TIP - a.lift}" Color="{a.line}" />\n'
            f'                    <local:FZMaterial VerticalAlignment="Bottom" HorizontalAlignment="Center" Width="9" Height="9"\n'
            f'                                      Margin="0,0,0,{ARROW_TIP - a.lift - 4}" Color="{a.line}"\n'
            f'                                      Preset="{{Roundtangle CornerRadius=4.5}}" />')
    if a.line:
        t = once(t, arrow, arrow + line, 'arrow')
    # long gamertags shrink to fit the width a ~10-letter name takes, instead of running wide
    if a.fit:
        head = ('<Grid Visibility="{Binding HideSeekShowIconOnly, Converter={StaticResource A_FZBooleanToVisibilityConverter_Inverse}}">\n')
        i = t.index('Text="{Binding UserProfile.FormattedGamertag}"')
        s0 = t.rindex(head, 0, i)
        ind = t[t.rindex('\n', 0, s0) + 1:s0]
        e0 = t.index(ind + '</Grid>\n', i) + len(ind + '</Grid>\n')
        inner = t[s0 + len(head):e0 - len(ind + '</Grid>\n')]
        if inner.count('A_Style_CarLabel_OpponentTag') != 2:
            raise SystemExit('gamertag block not found')
        # name: pure white with a black outline made the way the stock tag makes its shadow: copies of the name in
        # black behind it, here 8 of them nudged OUTLINE units round it (no effects: those are untried on these labels)
        shadow_s = inner.index('<local:FZTextBlock Style="{StaticResource A_Style_CarLabel_OpponentTag}"')
        shadow_e = inner.index('</local:FZTextBlock>', shadow_s) + len('</local:FZTextBlock>')
        shadow = inner[shadow_s:shadow_e]
        if 'Margin="7,7,0,0"' not in shadow or 'A_Color_DropShadow' not in shadow:
            raise SystemExit('name shadow copy not found')
        # the vibeLiNK / LINK lettering: same Horizon A, with its wider letter spacing (copies too, so they line up)
        track = f'Style="{{StaticResource A_Style_CarLabel_OpponentTag}}" TrackingAdjust="{TRACK:g}"'
        shadow = shadow.replace('Style="{StaticResource A_Style_CarLabel_OpponentTag}"', track, 1)
        o = OUTLINE
        copies = []
        for dx, dy in ((-o, 0), (o, 0), (0, -o), (0, o), (-o, -o), (o, -o), (-o, o), (o, o)):
            copies.append(shadow.replace('Margin="7,7,0,0"', f'Margin="{dx:g},{dy:g},{-dx:g},{-dy:g}"')
                                .replace('Color="{StaticResource A_Color_DropShadow}"', 'Color="#FF000000"'))
        sep = '\n' + ind + '        '
        if a.style in ('box', 'plain'):
            # box: the box behind the name carries the black edge; plain: just white letters, nothing round them
            inner = inner[:shadow_s] + '<!-- VCCC-NameTags: no text outline (box style) -->' + inner[shadow_e:]
        else:
            inner = (inner[:shadow_s] + '<!-- VCCC-NameTags: black outline (8 offset copies) -->' + sep
                     + sep.join(copies) + inner[shadow_e:])
        main_s = inner.index('Text="{Binding UserProfile.FormattedGamertag}">')
        main_s = inner.rindex('<local:FZTextBlock', 0, main_s)
        inner = inner[:main_s] + inner[main_s:].replace('Style="{StaticResource A_Style_CarLabel_OpponentTag}"', track, 1)
        main_txt = 'Text="{Binding UserProfile.FormattedGamertag}">'
        if inner.count(main_txt) != 1:
            raise SystemExit('name text not found')
        inner = inner.replace(main_txt, 'Text="{Binding UserProfile.FormattedGamertag}" Color="#FFFFFFFF"> <!-- VCCC-NameTags: bright white -->', 1)
        t = (t[:s0]
             + f'<Viewbox StretchDirection="DownOnly" MaxWidth="{a.fit}" '
             + 'Visibility="{Binding HideSeekShowIconOnly, Converter={StaticResource A_FZBooleanToVisibilityConverter_Inverse}}"> <!-- VCCC-NameTags: long names shrink to fit -->\n'
             + f'{ind}<Grid>\n{inner}{ind}</Grid>\n{ind}</Viewbox>\n' + t[e0:])
    # the bar behind the name (the lightweight label background): gone in both styles
    lw = '<local:FZMaterial x:Name="LightweightBackground" '
    t = once(t, lw, lw + 'Visibility="Collapsed" ', 'name bar')
    if a.style == 'box':
        end = 'Style="{StaticResource A_Style_FZMaterial_LightweightBackground}"/>'
        k = t.index(end, t.index('x:Name="LightweightBackground"')) + len(end)
        ind2 = ' ' * 48
        t = (t[:k] + f'\n{ind2}<!-- VCCC-NameTags (box): nearly clear dark box, black edge round it -->'
             f'\n{ind2}<local:FZMaterial Preset="{{Roundtangle CornerRadius=0}}" Color="{BOX_FILL}" />'
             f'\n{ind2}<local:FZMaterial Preset="{{RoundtangleStroke CornerRadius=0, Thickness={BOX_EDGE:g}}}" Color="#E6000000" />' + t[k:])
    # name colour by relation (the label data has IsInConvoy / IsFriend, as the stock convoy icon uses):
    # everyone white; in your convoy light purple; in your convoy but not a friend silver (user 2026-11-17).
    # Moved into a Style so the triggers can win (a local Color would beat them).
    # non-friends fainter: an Opacity style on the name's Viewbox (name + its outline)
    vb = '<Viewbox StretchDirection="DownOnly" MaxWidth="'
    v = t.index(vb)
    ve = t.index('\n', v) + 1
    vind = ' ' * 40
    t = (t[:ve] + f'{vind}<Viewbox.Style>\n'
         f'{vind}    <Style TargetType="{{x:Type Viewbox}}">\n'
         f'{vind}        <Setter Property="Opacity" Value="{STRANGER_OPACITY:g}"/> <!-- VCCC-NameTags: non-friends (as solid as friends now) -->\n'
         f'{vind}        <Style.Triggers>\n'
         f'{vind}            <DataTrigger Binding="{{Binding IsFriend}}" Value="True">\n'
         f'{vind}                <Setter Property="Opacity" Value="1"/>\n'
         f'{vind}            </DataTrigger>\n'
         f'{vind}        </Style.Triggers>\n'
         f'{vind}    </Style>\n'
         f'{vind}</Viewbox.Style>\n' + t[ve:])
    if not CONVOY:
        return t
    m = t.index('<!-- VCCC-NameTags: bright white -->')
    s0 = t.rindex('<local:FZTextBlock', 0, m)
    tag = t[s0:m]
    for old in (' Style="{StaticResource A_Style_CarLabel_OpponentTag}"', ' Color="#FFFFFFFF"'):
        if tag.count(old) != 1:
            raise SystemExit(f'name text: {old}')
        tag = tag.replace(old, '')
    eol = t.index('\n', m) + 1
    ind = ' ' * 52
    style = (f'{ind}<local:FZTextBlock.Style>\n'
             f'{ind}    <Style TargetType="{{x:Type local:FZTextBlock}}" BasedOn="{{StaticResource A_Style_CarLabel_OpponentTag}}">\n'
             f'{ind}        <Setter Property="Color" Value="#FFFFFFFF"/>\n'
             f'{ind}        <Style.Triggers>\n'
             f'{ind}            <DataTrigger Binding="{{Binding IsInConvoy}}" Value="True">\n'
             f'{ind}                <Setter Property="Color" Value="{CONVOY}"/>\n'
             f'{ind}            </DataTrigger>\n'
             f'{ind}            <MultiDataTrigger>\n'
             f'{ind}                <MultiDataTrigger.Conditions>\n'
             f'{ind}                    <Condition Binding="{{Binding IsInConvoy}}" Value="True"/>\n'
             f'{ind}                    <Condition Binding="{{Binding IsFriend}}" Value="False"/>\n'
             f'{ind}                </MultiDataTrigger.Conditions>\n'
             f'{ind}                <Setter Property="Color" Value="{CONVOY_STRANGER}"/>\n'
             f'{ind}            </MultiDataTrigger>\n'
             f'{ind}        </Style.Triggers>\n'
             f'{ind}    </Style>\n'
             f'{ind}</local:FZTextBlock.Style>\n')
    t = (t[:s0] + tag + '<!-- VCCC-NameTags: white; convoy light purple; convoy non-friends silver -->'
         + t[m + len('<!-- VCCC-NameTags: bright white -->'):eol] + style + t[eol:])
    return t


GROUP_POINTER = '#FF8A2BE2'   # friends and convoy: violet, the group colour on the map


def arrow_tint(t):
    """Plain style: the game's own pointer arrow (size and colour), violet for friends and convoy."""
    old = ('                    <local:FZMaterial VerticalAlignment="Bottom"\n'
           '                                      Width="164"\n'
           '                                      Height="164"\n'
           '                                      Margin="0,0,0,-80"\n'
           '                                      ImageSource="/ForzaUI;component/Textures/Anthem/Icons/Spatial/Driverlabel/Arrow.png" />\n')
    if t.count(old) != 1:
        raise SystemExit(f'pointer arrow: found {t.count(old)}')
    I = ' ' * 20
    new = (old[:-4] + '> <!-- VCCC-NameTags: violet for friends and convoy -->\n'
           f'{I}    <local:FZMaterial.Style>\n'
           f'{I}        <Style TargetType="{{x:Type local:FZMaterial}}">\n'
           f'{I}            <Style.Triggers>\n'
           f'{I}                <DataTrigger Binding="{{Binding IsInConvoy}}" Value="True"><Setter Property="Color" Value="{GROUP_POINTER}"/></DataTrigger>\n'
           f'{I}                <DataTrigger Binding="{{Binding IsFriend}}" Value="True"><Setter Property="Color" Value="{GROUP_POINTER}"/></DataTrigger>\n'
           f'{I}            </Style.Triggers>\n'
           f'{I}        </Style>\n'
           f'{I}    </local:FZMaterial.Style>\n'
           f'{I}</local:FZMaterial>\n')
    return t.replace(old, new)


def arrow(t):
    """The pointer arrow under every label (all a far-away player shows): small, see-through black, pastel purple for friends and convoy."""
    old = ('                    <local:FZMaterial VerticalAlignment="Bottom"\n'
           '                                      Width="164"\n'
           '                                      Height="164"\n'
           '                                      Margin="0,0,0,-80"\n'
           '                                      ImageSource="/ForzaUI;component/Textures/Anthem/Icons/Spatial/Driverlabel/Arrow.png" />\n')
    if t.count(old) != 1:
        raise SystemExit(f'pointer arrow: found {t.count(old)}')
    m = round(ARROW_TIP - (ARROW_TIP + 80) * ARROW_SIZE / 164, 1)   # same tip height at the new size
    I = ' ' * 20
    new = (f'{I}<local:FZMaterial VerticalAlignment="Bottom" Width="{ARROW_SIZE}" Height="{ARROW_SIZE}" Margin="0,0,0,{m:g}"\n'
           f'{I}                  ImageSource="/ForzaUI;component/Textures/Anthem/Icons/Spatial/Driverlabel/Arrow.png"> <!-- VCCC-NameTags: small, see-through black / pastel purple -->\n'
           f'{I}    <local:FZMaterial.Style>\n'
           f'{I}        <Style TargetType="{{x:Type local:FZMaterial}}">\n'
           f'{I}            <Setter Property="Color" Value="{ARROW_GREY}"/>\n'
           f'{I}            <Style.Triggers>\n'
           f'{I}                <DataTrigger Binding="{{Binding IsInConvoy}}" Value="True"><Setter Property="Color" Value="{ARROW_FRIEND}"/></DataTrigger>\n'
           f'{I}                <DataTrigger Binding="{{Binding IsFriend}}" Value="True"><Setter Property="Color" Value="{ARROW_FRIEND}"/></DataTrigger>\n'
           f'{I}            </Style.Triggers>\n'
           f'{I}        </Style>\n'
           f'{I}    </local:FZMaterial.Style>\n'
           f'{I}</local:FZMaterial>\n')
    return t.replace(old, new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--opacity', type=float, default=1.0)   # 0.45 read grey, 0.9 too strong (user 2026-11-17)
    ap.add_argument('--scale', type=float, default=0.8)
    ap.add_argument('--lift', type=int, default=-90, help='float the tag up (negative = down, closer to the car roof; 0 = stock height)')
    ap.add_argument('--line', default='', help="leader line colour when lifted ('' = none)")
    ap.add_argument('--fit', type=int, default=520, help='max name width in label units; longer names shrink (0 = off)')
    ap.add_argument('--style', choices=('plain', 'text', 'box'), default='plain',
                    help='text = no bar, white name with a black outline (VCCC-NameTags); box = nearly clear box with a black edge (VCCC-NameTags-Box)')
    a = ap.parse_args()
    raw = zipfile.ZipFile(STOCK).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    src = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in src else '\n'
    out = build(src.replace('\r\n', '\n'), a)
    # plain keeps the game's own pointer (the small see-through one vanished on stream), just violet for the group
    out = arrow_tint(out) if a.style == 'plain' else arrow(out)
    out = out.replace('\n', nl)
    data = (b'\xef\xbb\xbf' if bom else b'') + out.encode('utf-8')
    try:
        xml.dom.minidom.parseString(data)
    except Exception as e:
        try:
            xml.dom.minidom.parseString(raw)
        except Exception:
            print(f'(stock copy is not strict XML either: {e})')
        else:
            raise SystemExit(f'output no longer parses: {e}')
    out_path = OUT if a.style in ('plain', 'text') else OUT.replace(os.sep + 'VCCC-NameTags' + os.sep, os.sep + 'VCCC-NameTags-Box' + os.sep)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    open(out_path, 'wb').write(data)
    if a.style == 'box':
        meta = os.path.join(ROOT, 'mods', 'VCCC-NameTags-Box', 'mod.json')
        if not os.path.exists(meta):
            open(meta, 'w', encoding='utf-8').write('{"order":87,"variantOf":"VCCC-NameTags","title":"VCCC-NameTags-Box",'
                                                   '"summary":"Name tags in a nearly clear box with a black edge, white name, no bar."}')
    print(f'wrote {out_path} ({a.style}): opacity {a.opacity}, scale {a.scale}, lift {a.lift}, line {a.line or "none"}, fit {a.fit}')


if __name__ == '__main__':
    main()
