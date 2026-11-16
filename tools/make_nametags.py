"""VCCC-NameTags: calmer player name tags above cars (AR_OpponentLabel.xaml).

  * see-through: the whole tag at --opacity (stock fades it itself; this multiplies)
  * smaller: tag drawn at --scale (stock 1.3)
  * name-only in free roam: the level / prestige boxes, the right-hand box and the
    badge are hidden while CarLabelSessionMode is Freeroam (races and playground
    games keep them: they can show positions / teams)
  * floated up by --lift units with a thin neon-pink leader line from the stock
    pointer arrow down to where it used to point (the car), ending in a small dot

Built from the current game's UI.zip copy, so it stays current; no other mod
ships this file.

python -I tools/make_nametags.py [--opacity 0.45] [--scale 0.85] [--lift 70] [--line '#FFFF2BD6']
"""
import argparse
import os
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOCK = r'E:\XBOX\Forza Horizon 6\Content\media\UI.zip'
ENTRY = 'Scenes/Anthem/AR_OpponentLabel.xaml'
OUT = os.path.join(ROOT, 'mods', 'VCCC-NameTags', 'mediapc', 'UI', 'Scenes', 'Anthem', 'AR_OpponentLabel.xaml')
ARROW_TIP = -60   # approx. y of the stock pointer arrow's tip below the label grid (its image spans -80..+84)


def once(t, old, new, what):
    n = t.count(old)
    if n != 1:
        raise SystemExit(f'{what}: expected 1 match, found {n}')
    return t.replace(old, new)


def freeroam_hidden(kind, indent):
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

    # see-through + lifted: the content grid (its Style only collapses it in Rivals)
    t = once(t, '        <Grid>\n            <FrameworkElement.Style>\n                <Style TargetType="Grid">',
             f'        <Grid Opacity="{a.opacity}"> <!-- VCCC-NameTags: see-through, floated {a.lift} up -->\n'
             f'            <Grid.RenderTransform>\n'
             f'                <TranslateTransform Y="-{a.lift}" />\n'
             f'            </Grid.RenderTransform>\n'
             f'            <FrameworkElement.Style>\n                <Style TargetType="Grid">', 'content grid')

    # name-only in free roam
    t = once(t, '                            <StackPanel Orientation="Horizontal"\n                                x:Name="LeftBoxes">\n',
             '                            <StackPanel Orientation="Horizontal"\n                                x:Name="LeftBoxes">\n'
             + freeroam_hidden('StackPanel', '                                '), 'left boxes')
    t = once(t, '                            <Control Template="{StaticResource A_ControlTemplate_CarLabel_RightBox}"\n                                     x:Name="RightBox" />',
             '                            <Control Template="{StaticResource A_ControlTemplate_CarLabel_RightBox}"\n                                     x:Name="RightBox">\n'
             + freeroam_hidden('Control', '                                ') + '                            </Control>', 'right box')
    # the badge's own Decorator sets Visibility locally (which would beat a style trigger): wrap it instead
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
    t = once(t, arrow, arrow + line, 'arrow')
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--opacity', type=float, default=0.45)
    ap.add_argument('--scale', type=float, default=0.85)
    ap.add_argument('--lift', type=int, default=70)
    ap.add_argument('--line', default='#FFFF2BD6')
    a = ap.parse_args()
    raw = zipfile.ZipFile(STOCK).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    src = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in src else '\n'
    out = build(src.replace('\r\n', '\n'), a).replace('\n', nl)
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
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'wb').write(data)
    print(f'wrote {OUT}: opacity {a.opacity}, scale {a.scale}, lift {a.lift}, line {a.line}')


if __name__ == '__main__':
    main()
