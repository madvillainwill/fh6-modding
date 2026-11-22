"""GPS chip: the shared satellite row draws little satellite dishes instead of satellites (bowl, feed arm, stand,
base), the one that stays at rest upright. Also gives the ViBELiNK wordmark a white-to-violet gradient (a violet
copy over the white one, faded in left to right with a gradient mask). Run after set_sat_rest.py. Refuses to run
twice.

python -I tools/make_sat_dish.py [zip ...]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402
import make_sat_sequence as seq  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'sat dish'
ROW = 'sat shared row: five satellites'
ANGLES = [-50, -25, 0, 25, 0]          # a little wobble along the row, the one that stays sits upright
GRADS = {'Violet': ('#FFFFFFFF', '#FFA66BFF'), 'Red': ('#FFFF7070', '#FFFF2A2A'),
         'Yellow': ('#FFFFF3B0', '#FFFFC83D'), 'Green': ('#FFFFFFFF', '#FF3BE07A')}


def presets():
    return ''.join(f'        <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_Dish{c}" CornerRadius="0,0,6,6" GradientAngle="90" '
                   f'GradientColorA="{a}" GradientColorB="{b}"/> <!-- {MARK}: the bowl -->\n' for c, (a, b) in GRADS.items())


def dish(colour, ind):
    """bowl + feed arm tilted toward the sky on a level stand and base (an upright bowl read as a trophy)"""
    sq = f'Preset="{{StaticResource VCCC_Preset_Sat{colour}}}"'
    bowl = f'Preset="{{StaticResource VCCC_Preset_Dish{colour}}}"'
    pos = 'HorizontalAlignment="Center" VerticalAlignment="Top"'
    return (f'{ind}<Grid Width="16" Height="9" VerticalAlignment="Top" RenderTransformOrigin="0.5,0.75">\n'
            f'{ind}    <Grid.RenderTransform><RotateTransform Angle="-35"/></Grid.RenderTransform>\n'
            f'{ind}    <local:FZMaterial {bowl} {pos} Width="12" Height="6" Margin="0,1,0,0"/>\n'
            f'{ind}    <local:FZMaterial {sq} {pos} Width="0.9" Height="6" Margin="0,-2,0,0"/>\n'
            f'{ind}    <local:FZMaterial {sq} {pos} Width="2.4" Height="2.4" Margin="0,-3.2,0,0"/>\n'
            f'{ind}</Grid>\n'
            f'{ind}<local:FZMaterial {sq} {pos} Width="1.4" Height="4" Margin="0,7,0,0"/>\n'
            f'{ind}<local:FZMaterial {sq} {pos} Width="7" Height="1.2" Margin="0,10.8,0,0"/>\n')


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    i = t.index(ROW)
    s = t.rindex('<Grid', 0, i)
    e = seq.close_grid(t, s)
    row = t[s:e]
    # each layer's six satellite parts -> one dish
    grp = re.compile(r'((?:[ \t]*<local:FZMaterial Preset="\{StaticResource VCCC_Preset_Sat(\w+)\}"[^\n]*/>\r?\n){6})')
    n = len(grp.findall(row))
    if n != 15:
        raise SystemExit(f'expected 15 satellite drawings in the row (5 icons x 3 layers), found {n}')
    k = iter(ANGLES)       # the icons' own angles first, before the dishes bring their tilted bowls in
    row, a = re.subn(r'<RotateTransform Angle="-?\d+"/>', lambda m: f'<RotateTransform Angle="{next(k)}"/>', row)
    if a != 5:
        raise SystemExit(f'expected 5 icon angles, found {a}')
    row = grp.sub(lambda m: dish(m.group(2), re.match(r'[ \t]*', m.group(1)).group(0)).replace('\n', nl), row)
    t = t[:s] + row + t[e:]
    anchor = '<!-- navi v4.1: satellite fills -->'
    assert t.count(anchor) == 1
    t = t.replace(anchor, presets().replace('\n', nl) + '        ' + anchor)
    # ViBELiNK: white to violet
    white = '<local:FZTextBlock Text="ViBELiNK" FontFamily="Horizon_A" CapHeight="14" TrackingAdjust="0.08" Color="#FFFFFFFF" Effect="{StaticResource VCCC_Effect_TextEdge}"/>'
    if t.count(white) != 1:
        raise SystemExit(f'ViBELiNK wordmark found {t.count(white)} times')
    w = t.index(white)
    ind = t[t.rindex('\n', 0, w) + 1:w]
    grad = (f'{nl}{ind}<Grid IsHitTestVisible="False"> <!-- {MARK}: ViBELiNK white to violet -->{nl}'
            f'{ind}    <Grid.OpacityMask><LinearGradientBrush StartPoint="0,0.5" EndPoint="1,0.5">'
            f'<GradientStop Color="#00FFFFFF" Offset="0.1"/><GradientStop Color="#FFFFFFFF" Offset="1"/></LinearGradientBrush></Grid.OpacityMask>{nl}'
            f'{ind}    <local:FZTextBlock Text="ViBELiNK" FontFamily="Horizon_A" CapHeight="14" TrackingAdjust="0.08" Color="#FFA66BFF"/>{nl}'
            f'{ind}</Grid>')
    t = t[:w + len(white)] + grad + t[w + len(white):]
    return t


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: dishes in the satellite row, ViBELiNK white to violet')


if __name__ == '__main__':
    main()
