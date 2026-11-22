"""Banked skill score: sparkles and a glint on the pink number, and the cheers stuck on beside it at an angle.
Run after make_skill_pink.py (edits VCCC-SkillHUD's HUDSkillControl.xaml). Refuses to run twice.

- six four-point twinkles pop around the number, one after another
- a thin white streak sweeps across the digits every GLINT_PERIOD seconds (clipped to the number)
- the cheers (YEAH! / DAMN SON! ...) move from under the score to its right side, tilted CHEER_ANGLE like a sticker;
  they take no layout width, so the score stays where it was

python -I tools/make_skill_sparkle.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'mods', 'VCCC-SkillHUD', 'mediapc', 'UI', 'Controls', 'HUDSkillControl.xaml')
MARK = 'VCCC skill sparkle'
PINK = '#FFFF2BD6'
TWINKLES = [(-62, -14, 0.00), (58, -20, 0.22), (-38, 18, 0.44), (66, 12, 0.66), (4, -30, 0.88), (-74, 4, 1.10)]
TWINKLE_PERIOD = 1.4
GLINT_PERIOD = 1.6
CHEER_ANGLE = -45


def kt(s):
    return f'0:0:{s:05.2f}'


def loop(key, target, anims, base_opacity='0'):
    return (f'            <Style x:Key="{key}" TargetType="{{x:Type {target}}}"> <!-- {MARK} -->\n'
            f'                <Setter Property="Opacity" Value="{base_opacity}"/>\n'
            '                <Style.Triggers>\n'
            '                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
            '                        <local:BeginUIStoryboard>\n'
            '                            <local:UIStoryboard RepeatBehavior="Forever">\n'
            + ''.join(anims) +
            '                            </local:UIStoryboard>\n'
            '                        </local:BeginUIStoryboard>\n'
            '                    </EventTrigger>\n'
            '                </Style.Triggers>\n'
            '            </Style>\n')


def anim(prop, frames):
    keys = ''.join(f'                                    <{k}DoubleKeyFrame KeyTime="{kt(s)}" Value="{v:g}"/>\n' for s, v, k in frames)
    return f'                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="{prop}">\n{keys}                                </DoubleAnimationUsingKeyFrames>\n'


def styles():
    out = ''
    sc = '(UIElement.RenderTransform).(TransformGroup.Children)[0].(ScaleTransform.Scale{})'
    for i, (_, _, s) in enumerate(TWINKLES):
        f = [(0, 0, 'Discrete'), (s, 0, 'Discrete'), (s + 0.15, 1, 'Linear'), (s + 0.42, 0, 'Linear'), (TWINKLE_PERIOD, 0, 'Discrete')]
        o = [(0, 0, 'Discrete'), (s, 1, 'Discrete'), (s + 0.42, 0, 'Linear'), (TWINKLE_PERIOD, 0, 'Discrete')]
        out += loop(f'VCCC_Style_ScoreTwinkle{i}', 'Grid', [anim(sc.format('X'), f), anim(sc.format('Y'), f), anim('Opacity', o)])
    g = [(0, -80, 'Discrete'), (0.32, 80, 'Linear'), (GLINT_PERIOD, 80, 'Discrete')]
    go = [(0, 0.85, 'Discrete'), (0.32, 0.85, 'Discrete'), (0.33, 0, 'Discrete'), (GLINT_PERIOD, 0, 'Discrete')]
    out += loop('VCCC_Style_ScoreGlint', 'local:FZMaterial',
                [anim('(UIElement.RenderTransform).(TransformGroup.Children)[1].(TranslateTransform.X)', g), anim('Opacity', go)])
    return out


def twinkle(i, x, y, ind):
    col = '#FFFFFFFF' if i % 2 == 0 else PINK
    add = 'Preset="{StaticResource A_FZMaterialPresetAdditive}"'
    return (f'{ind}<Grid Width="14" Height="14" HorizontalAlignment="Center" VerticalAlignment="Center" Margin="{2 * x},{2 * y},0,0" '
            f'RenderTransformOrigin="0.5,0.5" Style="{{StaticResource VCCC_Style_ScoreTwinkle{i}}}" IsHitTestVisible="False">\n'
            f'{ind}    <Grid.RenderTransform><TransformGroup><ScaleTransform/><RotateTransform Angle="{(i % 3) * 15}"/></TransformGroup></Grid.RenderTransform>\n'
            f'{ind}    <local:FZMaterial {add} Color="{col}" Width="14" Height="1.6" HorizontalAlignment="Center" VerticalAlignment="Center"/>\n'
            f'{ind}    <local:FZMaterial {add} Color="{col}" Width="1.6" Height="14" HorizontalAlignment="Center" VerticalAlignment="Center"/>\n'
            f'{ind}    <local:FZMaterial {add} Color="#FFFFFFFF" Width="3" Height="3" HorizontalAlignment="Center" VerticalAlignment="Center"/>\n'
            f'{ind}</Grid>\n')


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    anchor = '            <!-- VCCC skill extras -->\n'
    assert t.count(anchor) == 1
    t = t.replace(anchor, anchor + styles(), 1)
    # score row: the pink number + its sparks grid
    head = '<Grid> <!-- VCCC skill extras --> <!-- score with sparks rising off it -->\n'
    i = t.index(head)
    s = t.rindex('\n', 0, i) + 1
    ind = t[s:i]
    score_end = t.index('</Grid>\n', t.index('<Grid IsHitTestVisible="False" Margin="-40,-30,-40,0">', i))
    score_end = t.index('</Grid>\n', score_end + 1) + len('</Grid>\n')       # closes the score row grid
    m = re.compile(r'<Grid Margin="0,6,0,0">[^\n]*\n').search(t, score_end)   # the cheers grid right under the score
    c, cheers_head = m.start(), m.group(0)
    cs = t.rindex('\n', 0, c) + 1
    ce = t.index('</Grid>\n', c) + len('</Grid>\n')
    lines = t[c + len(cheers_head):t.index('</Grid>\n', c)]
    lines = lines.replace('HorizontalAlignment="Center"', 'HorizontalAlignment="Left"')
    row = t[s:score_end]
    # glint (clipped to the number) and twinkles go inside the score row, after the number
    num_end = row.index('/>', row.index('Text="{HUDDataBinding FinalScore}"')) + 2
    num_end = row.index('\n', num_end) + 1
    inner = ind + '    '
    glint = (f'{inner}<Grid ClipToBounds="True" IsHitTestVisible="False"> <!-- {MARK}: glint across the digits -->\n'
             f'{inner}    <local:FZMaterial Style="{{StaticResource VCCC_Style_ScoreGlint}}" Preset="{{StaticResource A_FZMaterialPresetAdditive}}" Color="#CCFFFFFF" '
             f'Width="7" Height="70" HorizontalAlignment="Center" VerticalAlignment="Center" RenderTransformOrigin="0.5,0.5">\n'
             f'{inner}        <local:FZMaterial.RenderTransform><TransformGroup><RotateTransform Angle="22"/><TranslateTransform/></TransformGroup></local:FZMaterial.RenderTransform>\n'
             f'{inner}    </local:FZMaterial>\n'
             f'{inner}</Grid>\n'
             + ''.join(twinkle(k, x, y, inner) for k, (x, y, _) in enumerate(TWINKLES)))
    row = row[:num_end] + glint + row[num_end:]
    new = (f'{ind}<StackPanel Orientation="Horizontal" HorizontalAlignment="Center"> <!-- {MARK}: score, cheers stuck on beside it -->\n'
           + ''.join('    ' + ln + '\n' if ln else '\n' for ln in row.rstrip('\n').split('\n'))
           + f'{ind}    <Grid Width="150" Margin="6,0,-156,0" VerticalAlignment="Center" RenderTransformOrigin="0,0.5" IsHitTestVisible="False"> <!-- {MARK}: cheers at an angle -->\n'
           f'{ind}        <Grid.RenderTransform><RotateTransform Angle="{CHEER_ANGLE}"/></Grid.RenderTransform>\n'
           + ''.join('    ' + ln + '\n' for ln in lines.rstrip('\n').split('\n'))
           + f'{ind}    </Grid>\n'
           f'{ind}</StackPanel>\n')
    return t[:s] + new + t[score_end:cs] + t[ce:]


def main():
    raw = open(P, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = apply(t.replace('\r\n', '\n'))
    open(P, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
    print(f'{P}: sparkles + glint on the banked score, cheers at {CHEER_ANGLE} degrees beside it')


if __name__ == '__main__':
    main()
