"""Second pass on the HUD car (after make_hud_car.py): the round amber glow becomes an underglow that hugs the car (two
soft pills just bigger than the body), and two faint headlight beams reach out ahead so the nose reads at a glance.
A trail that bends with your turns isn't possible: the HUD gets no steering or turn data. Refuses to run twice.

python -I tools/make_hud_car_glow.py <zip> [<zip> ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK underglow'
GLOW_OLD = ('<local:FZMaterial Preset="{Roundtangle CornerRadius=28}" Width="56" Height="56" Color="#14FFB000"/>',
            '<local:FZMaterial Preset="{Roundtangle CornerRadius=20}" Width="40" Height="40" Color="#1CFFB000"/>')
GLOW_NEW = (f'<local:FZMaterial Preset="{{Roundtangle CornerRadius=17}}" Width="34" Height="52" Color="#26FFB000"/> <!-- {MARK}: hugs the car -->',
            '<local:FZMaterial Preset="{Roundtangle CornerRadius=14}" Width="28" Height="46" Color="#3DFFB000"/>')
CANVAS = '<Canvas Width="22" Height="40" HorizontalAlignment="Center" VerticalAlignment="Center"> <!-- vibeLiNK car: top-down sports car -->\n'
BEAMS = ('                        <Path Data="M4.6,1.6 L8.2,1.6 L10.4,-13 L1.4,-13 Z" Fill="#26FFF4C8"/> <!-- ' + MARK + ': headlight beams -->\n'
         '                        <Path Data="M13.8,1.6 L17.4,1.6 L20.6,-13 L11.6,-13 Z" Fill="#26FFF4C8"/>\n')


def fix(t):
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        raise SystemExit('already applied')
    for a, b in zip(GLOW_OLD, GLOW_NEW):
        if t.count(a) != 1:
            raise SystemExit(f'glow line found {t.count(a)} times')
        t = t.replace(a, b)
    if t.count(CANVAS) != 1:
        raise SystemExit('car canvas not found once')
    t = t.replace(CANVAS, CANVAS + BEAMS)
    return t.replace('\n', nl)


def main():
    import zipfile
    for z in sys.argv[1:]:
        with zipfile.ZipFile(z) as f:
            hud = mv.edit(f, mv.HUD, fix)
        mv.repack(z, z, {mv.HUD: hud})
        print(f'{MARK}: {z}')


if __name__ == '__main__':
    main()
