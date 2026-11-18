"""Banked skill score in hot pink. Run after tools/make_skill_left.py (both edit VCCC-SkillHUD's HUDSkillControl.xaml).

When a skill chain banks, the game flashes the final total (FinalScore) with a big additive glow behind it
(FinalScoreGlow) for about a second, then the chain fades. That final number goes hot pink with a pink glow, and the
flash behind it is tinted pink too. Everything else (running chain score, multiplier, skill names) stays as it is.
Pink only for that moment, in line with the monochrome rule. Value-only: colours and an effect, no new triggers.

python -I tools/make_skill_pink.py
"""
import os
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'mods', 'VCCC-SkillHUD', 'mediapc', 'UI', 'Controls', 'HUDSkillControl.xaml')
PINK = '#FFFF2BD6'
EDITS = [
    ('        <ResourceDictionary>\n',
     '        <ResourceDictionary>\n'
     f'            <DropShadowEffect x:Key="VCCC_Effect_ScorePink" ShadowDepth="0" BlurRadius="14" Color="{PINK}"/> <!-- VCCC: banked score glow -->\n'),
    ('<local:FZTextBlock Text="{HUDDataBinding FinalScore}" CapHeight="34" Style="{StaticResource A_Style_FZTextBlock_Score}"  Effect="{StaticResource A_DropShadowEffect_SkillsHud}"',
     f'<local:FZTextBlock Text="{{HUDDataBinding FinalScore}}" CapHeight="34" Style="{{StaticResource A_Style_FZTextBlock_Score}}" Color="{PINK}" Effect="{{StaticResource VCCC_Effect_ScorePink}}"'),
    ('                        Color="{StaticResource A_Color_HUD_GlowTint}"\n                        Preset="{StaticResource A_FZMaterialPresetAdditive}"',
     f'                        Color="{PINK}"\n                        Preset="{{StaticResource A_FZMaterialPresetAdditive}}"'),
]


def main():
    raw = open(P, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    done = 0
    for old, new in EDITS:
        if new in t:
            continue
        if t.count(old) != 1:
            raise SystemExit(f'expected once, found {t.count(old)}: {old.strip()[:70]}')
        t = t.replace(old, new)
        done += 1
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    try:
        xml.dom.minidom.parseString(data)
    except Exception as e:
        print(f'(not strict XML: {e}; the stock file is not either)')
    open(P, 'wb').write(data)
    print(f'{P}: banked score pink ({done} edits, {len(EDITS) - done} already in)')


if __name__ == '__main__':
    main()
