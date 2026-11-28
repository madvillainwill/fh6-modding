"""Car select: the page title ("My Cars") and the make tabs move out to the far left, above the stats card.

The stats card already sits at the far left of the screen (tools/set_carselect_panel.py), but the title and the make
tabs stayed at the left edge of the centred 1920x1080 page box, which on a wide screen is the middle of the picture,
over the car. Both go in one Grid that carries the same shift as the card, so their left edges line up with it and the
installer's per-screen bake (Mod-Menu $CarSelectX, it rewrites every "vibeLiNK carselect: shift" line) moves all three
together.

Done in every theme that has the card shift. Safe to rerun. Run it after set_carselect_panel.py.

python -I tools/set_carselect_header.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
REL = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_CarSelect.xaml')
SHIFT = re.compile(r'<Grid\.RenderTransform><TranslateTransform X="(-?[\d.]+)"/></Grid\.RenderTransform> <!-- vibeLiNK carselect: shift -->')
MARK = '<!-- vibeLiNK carselect header -->'
TITLE = re.compile(r'([ \t]*)<Decorator HorizontalAlignment="Left"\s+VerticalAlignment="Top">\s*<ContentControl Content="\{Binding Title\}"')
TABS = '<FZButtonsSelector x:Name="PART_ManufacturerItemsSelector"'
TABS_END = '</FZButtonsSelector>'


def main():
    bad = 0
    for mod in THEMES:
        p = os.path.join(ROOT, 'mods', mod, REL)
        if not os.path.exists(p):
            continue
        raw = open(p, 'rb').read()
        bom = raw.startswith(b'\xef\xbb\xbf')
        t = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in t else '\n'
        if MARK in t:
            continue
        shifts, titles = SHIFT.findall(t), list(TITLE.finditer(t))
        if len(shifts) != 1 or len(titles) != 1 or t.count(TABS) != 1:
            print(f'{mod}: card shift x{len(shifts)}, title x{len(titles)}, make tabs x{t.count(TABS)}; want one of each')
            bad += 1
            continue
        a = titles[0].start()
        b = t.index(TABS_END, t.index(TABS)) + len(TABS_END)
        ind = titles[0][1]
        body = t[a:b].replace(nl, nl + '        ')            # two levels deeper
        # the card hangs 40 left of the frame, so the same margin here puts all three on one left edge
        head = (f'{ind}<Grid Margin="-40,0,40,0"> {MARK}{nl}'
                f'{ind}    <Grid.RenderTransform><TranslateTransform X="{shifts[0]}"/></Grid.RenderTransform> <!-- vibeLiNK carselect: shift -->{nl}'
                f'{ind}    <StackPanel>{nl}'
                f'        {body}{nl}'
                f'{ind}    </StackPanel>{nl}'
                f'{ind}</Grid>')
        t = t[:a] + head + t[b:]
        open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
        print(f'{mod}: title and make tabs follow the card ({shifts[0]})')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
