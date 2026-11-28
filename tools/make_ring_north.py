"""Radar ring: the N goes amber and grows when north is dead ahead.

The N rides the ring with the map's NorthAngle. There's no way to bind its size to the angle, so it's two copies under
fixed fades (same trick as the compass letters): the normal one shows everywhere except the top of the ring, a bigger
one shows only at the top, and one fades into the other on the way up. Top of the ring = straight ahead of my chevron.

Run once on the committed minimap zip, then set_brand.py.

python -I tools/make_ring_north.py [<UI.zip>]
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK ring north'
ORBIT = 'v4.9l: N orbit'
PURPLE, AMBER = 'CapHeight="13.44" Color="#FF9B30FF"', 'CapHeight="13.44" Color="#FFFF8A00"'
BIG = 19
# the N's centre sits 5% down the orbit square at the top of the ring, 11% down at 30 degrees off, 18% at 45
NEAR, FAR = 0.11, 0.21


def fade(top, rest):
    return ('<Grid.OpacityMask><LinearGradientBrush StartPoint="0,0" EndPoint="0,1">'
            f'<GradientStop Offset="0" Color="#{top}FFFFFF"/><GradientStop Offset="{NEAR}" Color="#{top}FFFFFF"/>'
            f'<GradientStop Offset="{FAR}" Color="#{rest}FFFFFF"/><GradientStop Offset="1" Color="#{rest}FFFFFF"/>'
            '</LinearGradientBrush></Grid.OpacityMask>')


def fix(t):
    if MARK in t:
        raise SystemExit('ring north step already applied')
    if t.count(ORBIT) != 1:
        raise SystemExit('N orbit grid not found once')
    nl = '\r\n' if '\r\n' in t else '\n'
    a = t.index(nl, t.index(ORBIT)) + len(nl)                 # after the orbit grid's opening line
    ind = t[a:a + len(t[a:]) - len(t[a:].lstrip(' '))]        # the mover's indent
    close = nl + ind + '</Grid>'
    b = t.index(close, a) + len(close)                        # end of the mover grid
    mover = t[a:b]
    if mover.count(PURPLE) != 1 or mover.count('Color="#FF000000"') != 8:
        raise SystemExit('ring N is not the purple letter with its 8-copy edge')
    small = mover.replace(PURPLE, AMBER)
    big = (mover.replace(PURPLE, AMBER).replace('CapHeight="13.44"', f'CapHeight="{BIG}"')
           .replace('"-0.75"', '"-1"').replace('"0.75"', '"1"'))
    layers = (f'{ind}<Grid> <!-- {MARK}: normal size, everywhere but the top -->{nl}{ind}    {fade("00", "FF")}{nl}{small}{nl}{ind}</Grid>{nl}'
              f'{ind}<Grid> <!-- {MARK}: bigger, only when north is ahead -->{nl}{ind}    {fade("FF", "00")}{nl}{big}{nl}{ind}</Grid>')
    return t[:a] + layers + t[b:]


def main():
    z = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, mv.HUD, fix)
    mv.repack(z, z + '.new', {mv.HUD: data})
    os.replace(z + '.new', z)
    print('ring north done:', z)


if __name__ == '__main__':
    main()
