"""Skill bits, round 2.

  XP popup  the game's "Skill Chain / 96 XP" award popup (HUDCurrencyAwardControl) sat at its stock spot, 490 in and
            centred, which is the top-right corner of our bigger map. The host now pins it one grid line right of the
            map frame, still centred (set_theme_layout.py moves it with the map for the other layouts).
  score     the banked skill score goes white to violet (left to right), with its hot pink glow kept as the fx.

Refuses to run twice.  python -I tools/make_skill_v2.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = 'vibeLiNK skill v2'
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
HUD = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')
SKILL = os.path.join(ROOT, 'mods', 'VCCC-SkillHUD', 'mediapc', 'UI', 'Controls', 'HUDSkillControl.xaml')
XP_LEFT = 594      # map right (7 + 575) + one grid line

SCORE = ('<local:FZTextBlock Text="{HUDDataBinding FinalScore}" CapHeight="34" Style="{StaticResource A_Style_FZTextBlock_Score}" Color="#FFFF2BD6" '
         'Effect="{StaticResource VCCC_Effect_ScorePink}" HorizontalAlignment="Center" Margin="0,0,0,0"\n'
         '                                           RenderTransformOrigin="0.5,0.5" RenderTransform="{StaticResource A_SkewTransform_HUD_Italics}"/>')
NEW = ('<local:FZTextBlock Text="{HUDDataBinding FinalScore}" CapHeight="34" Style="{StaticResource A_Style_FZTextBlock_Score}" Color="#FFFFFFFF" '
       'Effect="{StaticResource VCCC_Effect_ScorePink}" HorizontalAlignment="Center" Margin="0,0,0,0"\n'
       '                                           RenderTransformOrigin="0.5,0.5" RenderTransform="{StaticResource A_SkewTransform_HUD_Italics}"/> <!-- ' + MARK + ': white, hot pink glow -->\n'
       '                            <Grid IsHitTestVisible="False"> <!-- ' + MARK + ': violet copy fading in left to right = white to violet -->\n'
       '                                <Grid.OpacityMask><LinearGradientBrush StartPoint="0,0.5" EndPoint="1,0.5"><GradientStop Color="#00FFFFFF" Offset="0.15"/>'
       '<GradientStop Color="#FFFFFFFF" Offset="0.9"/></LinearGradientBrush></Grid.OpacityMask>\n'
       '                                <local:FZTextBlock Text="{HUDDataBinding FinalScore}" CapHeight="34" Style="{StaticResource A_Style_FZTextBlock_Score}" Color="#FFC9A6FF" '
       'HorizontalAlignment="Center" Margin="0,0,0,0"\n'
       '                                           RenderTransformOrigin="0.5,0.5" RenderTransform="{StaticResource A_SkewTransform_HUD_Italics}"/>\n'
       '                            </Grid>')


def edit(p, fn):
    raw = open(p, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    crlf = '\r\n' in t
    t = fn(t.replace('\r\n', '\n'))
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + (t.replace('\n', '\r\n') if crlf else t).encode('utf-8'))


def hud(t):
    a = '<local:HUDCurrencyAwardControl HUDData.Type="HUDStatusCurrencyAward"/>'
    if MARK in t or t.count(a) != 1:
        raise SystemExit('XP popup host not as expected (already applied?)')
    return t.replace(a, f'<local:HUDCurrencyAwardControl HUDData.Type="HUDStatusCurrencyAward" HorizontalAlignment="Left" VerticalAlignment="Center" '
                        f'Margin="{XP_LEFT},0,0,0"/> <!-- {MARK}: one grid line right of the map (its stock spot was the map\'s corner) -->')


def skill(t):
    if MARK in t or t.count(SCORE) != 1:
        raise SystemExit('skill score not as expected (already applied?)')
    return t.replace(SCORE, NEW)


def main():
    for th in THEMES:
        p = os.path.join(ROOT, 'mods', th, HUD)
        if os.path.exists(p):
            edit(p, hud)
            print('done:', p)
    edit(SKILL, skill)
    print('done:', SKILL)


if __name__ == '__main__':
    main()
