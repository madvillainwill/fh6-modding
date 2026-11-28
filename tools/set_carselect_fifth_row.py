"""Car select: a fifth row of cars in the empty band above the page (test, per PC).

Menu pages live in a 1920x1080 box, and at UI scale 66% the screen is 1636 units tall: 278 spare above the box and 278
below. The page's own content starts 96 into the box, so there are about 374 empty units over the "My Cars" title.
One row is 247. On = the whole page frame (title, make tabs, car list, stats card) slides up one row and the list
grows by one row, so its bottom edge stays where it was, clear of the button hints.

Only makes sense at UI scale 66% or lower (at 100% there is no band). Not baked by the installer yet: run it by hand on
the live themes, then install from VML. Off puts the file back byte for byte.

python -I tools/set_carselect_fifth_row.py on|off
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver']   # the live ones
REL = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_CarSelect.xaml')
FRAME = re.compile(r'(<Decorator x:Name="Frame"\s+Width="1688"\s+Margin="0,96,0,0">)')
LIFT = re.compile(r'(\r?\n) *<Decorator\.RenderTransform><TranslateTransform Y="-\d+"/></Decorator\.RenderTransform> <!-- vibeLiNK carselect: fifth row -->')
LIST = re.compile(r'(ItemHeight="(\d+)"\s+Height=")(\d+)(")')


def main():
    pick = (sys.argv[1] if len(sys.argv) > 1 else '').lower()
    if pick not in ('on', 'off'):
        raise SystemExit('pick on or off')
    rows = 5 if pick == 'on' else 4
    for mod in THEMES:
        p = os.path.join(ROOT, 'mods', mod, REL)
        if not os.path.exists(p):
            continue
        raw = open(p, 'rb').read()
        bom = raw.startswith(b'\xef\xbb\xbf')
        t = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in t else '\n'
        if len(FRAME.findall(t)) != 1 or len(LIST.findall(t)) != 1:
            print(f'{mod}: page frame or car list not found once; left alone')
            continue
        row = int(LIST.search(t)[2])
        new = LIFT.sub('', t)
        new = LIST.sub(lambda m: f'{m[1]}{rows * row}{m[4]}', new)
        if pick == 'on':
            new = FRAME.sub(lambda m: f'{m[1]}{nl}                <Decorator.RenderTransform><TranslateTransform Y="-{row}"/></Decorator.RenderTransform>'
                                      ' <!-- vibeLiNK carselect: fifth row -->', new)
        if new != t:
            open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + new.encode('utf-8'))
        print(f'{mod}: {rows} rows' + ('' if new != t else ' (already)'))


if __name__ == '__main__':
    main()
