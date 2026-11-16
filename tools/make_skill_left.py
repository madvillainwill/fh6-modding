"""Skill chain on the left, feed-style. Run after tools/make_skillhud.py.

Stock puts the skill chain top-centre. On a 21:9 screen that's dead centre of the view,
and the left third (map, player list, ForzaLink) is where your eye already goes. This
moves the whole score block there, just right of the map/list column, and left-aligns
everything in it so entries read like a kill feed: chain score + multiplier on top,
the skill line under it, the final score and PB banner in the same column.

Only alignment and position change; storyboards, bindings and timings stay as they are.

python -I tools/make_skill_left.py [--left 520] [--top 470]
"""
import argparse
import os
import re
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'mods', 'VCCC-SkillHUD', 'mediapc', 'UI', 'Controls', 'HUDSkillControl.xaml')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--left', type=int, default=520, help='HUD units from the left (map column is 7 + 470)')
    ap.add_argument('--top', type=int, default=470, help='HUD units from the top')
    a = ap.parse_args()
    raw = open(P, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')

    # root: wherever it is now (stock top-centre, or an earlier run), put it at --left/--top
    root = re.compile(r'(x:Class="ForzaUI\.HUDSkillControl"\s*\n\s*)Margin="[^"]*"(\s*\n\s*)VerticalAlignment="Top"(\s*\n\s*)HorizontalAlignment="(?:Center|Left)"')
    t, n = root.subn(rf'\g<1>Margin="{a.left}, {a.top}, 0, 0"\g<2>VerticalAlignment="Top"\g<3>HorizontalAlignment="Left"', t)
    if n != 1:
        raise SystemExit(f'root layout not found ({n})')
    reps = [
        ('<Decorator HorizontalAlignment="Center" VerticalAlignment="Center">\n                <StackPanel x:Name="FinalScore" HorizontalAlignment="Center"',
         '<Decorator HorizontalAlignment="Left" VerticalAlignment="Center">\n                <StackPanel x:Name="FinalScore" HorizontalAlignment="Left"'),
        ('<StackPanel HorizontalAlignment="Center" VerticalAlignment="Center">\n            <Grid x:Name="TopBounds"',
         '<StackPanel HorizontalAlignment="Left" VerticalAlignment="Center"> <!-- vibecheck: left column, feed-style -->\n            <Grid x:Name="TopBounds"'),
        ('<StackPanel x:Name="ChainPanel" Orientation="Horizontal" HorizontalAlignment="Center"',
         '<StackPanel x:Name="ChainPanel" Orientation="Horizontal" HorizontalAlignment="Left"'),
        ('<Setter Property="Orientation" Value="Horizontal"/>\n                <Setter Property="HorizontalAlignment" Value="Center"/>\n                <Setter Property="Margin" Value="8,3"/>',
         '<Setter Property="Orientation" Value="Horizontal"/>\n                <Setter Property="HorizontalAlignment" Value="Left"/>\n                <Setter Property="Margin" Value="8,3"/>'),
    ]
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    for old, new in reps:
        if t.count(new.split(' <!--')[0]) and not t.count(old):
            continue                      # already done
        if t.count(old) != 1:
            raise SystemExit(f'expected once: {old[:70]!r}')
        t = t.replace(old, new)
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    open(P, 'wb').write(data)
    print(f'skill chain -> left column at {a.left},{a.top}; left-aligned')

    # the skill tokens and the skill-song banner sit in the same HUD group, top-centre in
    # stock; ship loose copies (from the UI.zip we install) moved into the same column
    import zipfile
    ui = zipfile.ZipFile(os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip'))
    for name, off in (('HUDSkillTokenControl', 37), ('HUDSkillSongControl', -6)):
        raw = ui.read(f'Controls/{name}.xaml')
        bom = raw.startswith(b'\xef\xbb\xbf')
        s = raw.decode('utf-8-sig')
        pat = re.compile(r'(x:Class="ForzaUI\.' + name + r'"[^>]*?)Margin="[^"]*"(\s*)VerticalAlignment="Top"(\s*)HorizontalAlignment="Center"', re.S)
        s, n = pat.subn(rf'\g<1>Margin="{a.left},{a.top + off},0,0"\g<2>VerticalAlignment="Top"\g<3>HorizontalAlignment="Left"', s)
        if n != 1:
            raise SystemExit(f'{name}: root layout not found')
        out = (b'\xef\xbb\xbf' if bom else b'') + s.encode('utf-8')
        xml.dom.minidom.parseString(out)
        dst = os.path.join(os.path.dirname(P), f'{name}.xaml')
        open(dst, 'wb').write(out)
        print(f'{name} -> left column')


if __name__ == '__main__':
    main()
