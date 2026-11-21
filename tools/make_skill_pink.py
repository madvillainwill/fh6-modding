"""Banked skill score in hot pink. Run after tools/make_skill_left.py (both edit VCCC-SkillHUD's HUDSkillControl.xaml).

When a skill chain banks, the game flashes the final total (FinalScore) with a big additive glow behind it
(FinalScoreGlow) for about a second, then the chain fades. That final number goes hot pink with a pink glow, and the
flash behind it is tinted pink too. Everything else (running chain score, multiplier, skill names) stays as it is.
Pink only for that moment, in line with the monochrome rule. Value-only: colours and an effect, no new triggers.

python -I tools/make_skill_pink.py
"""
import os
import re
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'mods', 'VCCC-SkillHUD', 'mediapc', 'UI', 'Controls', 'HUDSkillControl.xaml')
PINK = '#FFFF2BD6'
EDITS = [
    ('        <ResourceDictionary>\n',
     '        <ResourceDictionary>\n'
     f'            <DropShadowEffect x:Key="VCCC_Effect_ScorePink" ShadowDepth="0" BlurRadius="24" Color="{PINK}"/> <!-- VCCC: banked score glow (stronger, user 2026-11-17) -->\n'),
    ('<local:FZTextBlock Text="{HUDDataBinding FinalScore}" CapHeight="34" Style="{StaticResource A_Style_FZTextBlock_Score}"  Effect="{StaticResource A_DropShadowEffect_SkillsHud}"',
     f'<local:FZTextBlock Text="{{HUDDataBinding FinalScore}}" CapHeight="34" Style="{{StaticResource A_Style_FZTextBlock_Score}}" Color="{PINK}" Effect="{{StaticResource VCCC_Effect_ScorePink}}"'),
    ('                        Color="{StaticResource A_Color_HUD_GlowTint}"\n                        Preset="{StaticResource A_FZMaterialPresetAdditive}"',
     f'                        Color="{PINK}"\n                        Preset="{{StaticResource A_FZMaterialPresetAdditive}}"'),
]


# cheers under the banked score: small white, one at a time, cycling all the time behind the
# hidden score panel, so whichever is up when a chain banks shows with it
LINES = ['YEAH!', 'DAMN SON!', 'MATHEMATICAL!', 'SPLENDID!', 'SWEET!', 'OHSHiT!']   # short and loud (user 2026-11-21)
LINE_SECS = 2.2
SPARKS = [(-34, 0.00), (-18, 0.36), (-4, 0.72), (12, 0.18), (28, 0.54), (44, 0.90), (60, 0.27), (76, 0.63), (92, 0.99), (108, 0.45)]
SPARK_PERIOD = 1.2
MARK = '<!-- VCCC skill extras -->'


def kt(s):
    return f'0:0:{s:05.2f}'


def loop(key, target, anims):
    body = ''.join(anims)
    return (f'            <Style x:Key="{key}" TargetType="{{x:Type {target}}}">\n'
            '                <Setter Property="Opacity" Value="0"/>\n'
            '                <Style.Triggers>\n'
            '                    <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
            '                        <local:BeginUIStoryboard>\n'
            '                            <local:UIStoryboard RepeatBehavior="Forever">\n'
            f'{body}'
            '                            </local:UIStoryboard>\n'
            '                        </local:BeginUIStoryboard>\n'
            '                    </EventTrigger>\n'
            '                </Style.Triggers>\n'
            '            </Style>\n')


def anim(prop, frames):
    keys = ''.join(f'                                    <{k}DoubleKeyFrame KeyTime="{kt(s)}" Value="{v:g}"/>\n' for s, v, k in frames)
    return (f'                                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="{prop}">\n{keys}'
            '                                </DoubleAnimationUsingKeyFrames>\n')


def extras(t):
    if MARK in t:
        # already patched: the cheers/sparks are baked in, so new LINES or SPARKS only land on a fresh stock copy
        stale = [x for x in LINES if 'Text="' + x.replace("'", '&apos;') + '"' not in t]
        if stale or t.count('VCCC_Style_ScoreSpark') < len(SPARKS):
            print('warning: cheers/sparks are already in this file and differ from LINES/SPARKS; they were NOT updated '
                  '(start from the stock HUDSkillControl.xaml to change them)')
        return t, 0
    period = len(LINES) * LINE_SECS
    styles = f'            {MARK}\n'
    for i in range(len(LINES)):
        a, b = i * LINE_SECS, (i + 1) * LINE_SECS
        fr = [(0, 0, 'Discrete'), (a, 1, 'Discrete'), (b, 0, 'Discrete'), (period, 0, 'Discrete')] if i else \
             [(0, 1, 'Discrete'), (b, 0, 'Discrete'), (period, 0, 'Discrete')]
        styles += loop(f'VCCC_Style_ScoreLine{i}', 'local:FZTextBlock', [anim('Opacity', fr)])
    for i, (x, start) in enumerate(SPARKS):
        end = start + 0.8
        op = [(0, 0, 'Discrete'), (start, 0, 'Discrete'), (start + 0.06, 1, 'Discrete'), (end, 0, 'Linear'), (SPARK_PERIOD + 0.8, 0, 'Discrete')]
        ty = [(0, 0, 'Discrete'), (start, 0, 'Discrete'), (end, -30 - (i % 3) * 8, 'Linear'), (SPARK_PERIOD + 0.8, 0, 'Discrete')]
        styles += loop(f'VCCC_Style_ScoreSpark{i}', 'local:FZMaterial',
                       [anim('Opacity', op), anim('(UIElement.RenderTransform).(TranslateTransform.Y)', ty)])
    t = t.replace('        <ResourceDictionary>\n', '        <ResourceDictionary>\n' + styles, 1)
    score = '<local:FZTextBlock Text="{HUDDataBinding FinalScore}" CapHeight="34"'
    i = t.index(score)
    s = t.rindex('\n', 0, i) + 1
    e = t.index('/>', i) + 2
    ind = t[s:i]
    sparks = ''.join(f'{ind}    <local:FZMaterial Style="{{StaticResource VCCC_Style_ScoreSpark{k}}}" Width="{4 if k % 2 else 3}" Height="{4 if k % 2 else 3}" '
                     f'HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{x + 40},0,0,6" '
                     f'Color="{"#FFFFFFFF" if k % 3 == 0 else PINK}" Preset="{{StaticResource A_FZMaterialPresetAdditive}}">'
                     f'<local:FZMaterial.RenderTransform><TranslateTransform/></local:FZMaterial.RenderTransform></local:FZMaterial>\n'
                     for k, (x, _) in enumerate(SPARKS))
    lines = ''.join(f'{ind}    <local:FZTextBlock Style="{{StaticResource VCCC_Style_ScoreLine{k}}}" Text="{w}" FontFamily="Horizon_A" CapHeight="11" '
                    f'TrackingAdjust="0.06" Color="#FFFFFFFF" HorizontalAlignment="Center" Effect="{{StaticResource VCCC_Effect_ScoreEdge}}"/>\n'
                    for k, w in enumerate(x.replace("'", '&apos;') for x in LINES))
    block = (f'{ind}<Grid> {MARK} <!-- score with sparks rising off it -->\n'
             f'{ind}    ' + t[i:e] + '\n'
             f'{ind}    <Grid IsHitTestVisible="False" Margin="-40,-30,-40,0">\n'
             + sparks.replace(ind + '    <', ind + '        <') +
             f'{ind}    </Grid>\n'
             f'{ind}</Grid>\n'
             f'{ind}<Grid Margin="0,6,0,0"> <!-- corny cheers, one at a time -->\n'
             + lines +
             f'{ind}</Grid>')
    t = t[:s] + block + t[e:]
    t = t.replace('        <ResourceDictionary>\n',
                  '        <ResourceDictionary>\n            <DropShadowEffect x:Key="VCCC_Effect_ScoreEdge" ShadowDepth="0" BlurRadius="3" Color="#FF000000"/>\n', 1)
    return t, 1


def main():
    raw = open(P, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    done = 0
    # the glow effect line: drop any earlier copy (older blur value) so a rerun replaces it instead of adding a duplicate key
    t = re.sub(r'\n *<DropShadowEffect x:Key="VCCC_Effect_ScorePink"[^\n]*', '', t)
    for old, new in EDITS:
        if new in t:
            continue
        if t.count(old) != 1:
            raise SystemExit(f'expected once, found {t.count(old)}: {old.strip()[:70]}')
        t = t.replace(old, new)
        done += 1
    t, x = extras(t)
    done += x
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    try:
        xml.dom.minidom.parseString(data)
    except Exception as e:
        print(f'(not strict XML: {e}; the stock file is not either)')
    open(P, 'wb').write(data)
    print(f'{P}: banked score pink ({done} edits, {len(EDITS) - done} already in)')


if __name__ == '__main__':
    main()
