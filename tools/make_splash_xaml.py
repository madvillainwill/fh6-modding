"""Start screen layout (A_Splash.xaml, shipped loose by VCCC-StartScreenVideo).

The Continue / Options list already sits bottom-left... of the game's 16:9 scene
box, which on a 21:9 screen floats a quarter of the way in and right over the
video. This lifts the list out of that box so it hugs the real screen corner,
and prints the club website small at the bottom centre (--website '' for none; in the
bottom-right it sat on top of the video's neon badge).

Built from the VCCC-Minimap UI.zip copy (that one already has the full-window
video), so rebuild after a minimap rebuild.

python -I tools/make_splash_xaml.py [--margin 40] [--website www.vibecheckcarclub.net]
"""
import argparse
import os
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
ENTRY = 'Scenes/Anthem/A_Splash.xaml'
OUT = os.path.join(ROOT, 'mods', 'VCCC-StartScreenVideo', 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_Splash.xaml')

LIST = ('                <local:CommonListBox Style="{StaticResource A_Style_ListBox_TextMenu_Default}"\n'
        '                                     x:Name="PART_List"\n'
        '                                     Width="396"\n'
        '                                     VerticalAlignment="Bottom"\n'
        '                                     HorizontalAlignment="Left"\n'
        '                                     ItemContainerStyle="{StaticResource A_Style_ListBoxItem_TextMenu_Default}"\n'
        '                                     ItemsSource="{Binding BootOptions}"\n'
        '                                     Margin="50,82"\n'
        '                                     SelectedIndex="{Binding SelectedIndex, Mode=OneWayToSource}"/>\n')
LAYOUT_END = ('                <local:FZMaterial x:Name="Fader" Color="Black" Opacity="0" IsHitTestVisible="False"/>\n'
              '                <local:EventFire x:Name="EventFire" />\n'
              '            </Grid>\n')


def build(t, a):
    if t.count(LIST) != 1 or t.count(LAYOUT_END) != 1:
        raise SystemExit('A_Splash.xaml layout changed: menu list / layout end not found')
    t = t.replace('\n' + LIST, '\n')
    bottom = a.margin if a.list_bottom is None else a.list_bottom
    moved = LIST.replace('Margin="50,82"', f'Margin="{a.margin:g},0,0,{bottom:g}"').replace('                <local:CommonListBox', '            <local:CommonListBox', 1)
    moved = '\n'.join(('    ' + l[4:]) if l.startswith('        ') and not l.startswith('            <local:') else l for l in moved.split('\n'))
    note = ''
    if a.list_scale != 1:
        # smaller and down on the bottom edge, so the Settings page (it opens on top of this one) clears it
        pct = round(a.list_scale * 100)
        note = f' ({pct}%, on the bottom edge)'
        moved = moved.replace('\n                                     SelectedIndex="{Binding SelectedIndex, Mode=OneWayToSource}"/>\n',
                              '\n                                     RenderTransformOrigin="0,1"\n'
                              '                                     SelectedIndex="{Binding SelectedIndex, Mode=OneWayToSource}">\n'
                              "                <!-- vibecheck: a bit smaller and down on the bottom edge, so Settings' left column (it opens on top of this page) clears it -->\n"
                              f'                <local:CommonListBox.RenderTransform><ScaleTransform ScaleX="{a.list_scale:g}" ScaleY="{a.list_scale:g}"/></local:CommonListBox.RenderTransform>\n'
                              '            </local:CommonListBox>\n')
    extra = (f'            <!-- vibecheck: Continue / Options out of the 16:9 scene box, into the real bottom-left corner{note} -->\n' + moved)
    if a.website:
        extra += (f'            <!-- vibecheck: club website, small, bottom centre, clear of the video corner badge -->\n'
                  f'            <local:FZTextBlock Text="{a.website}" FontFamily="Horizon_D" CapHeight="13" TrackingAdjust="0.08"\n'
                  f'                               Color="#B3FFFFFF" HorizontalAlignment="Center" VerticalAlignment="Bottom"\n'
                  f'                               Margin="0,0,0,{a.margin}" />\n')
    return t.replace(LAYOUT_END, LAYOUT_END + extra)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--margin', type=float, default=40, help='screen units from the corner (1 unit ~ 1.48 px at 1600p)')
    ap.add_argument('--website', default='www.vibecheckcarclub.net', help="shown bottom centre ('' = none); plain text, no & < > \"")
    ap.add_argument('--list-scale', type=float, default=0.85, help='Continue / Options list size (1 = stock)')
    ap.add_argument('--list-bottom', type=float, default=10, help='list distance from the bottom edge (default: --margin)')
    a = ap.parse_args()
    if any(c in a.website for c in '&<>"'):
        raise SystemExit('website text can\'t contain & < > "')
    raw = zipfile.ZipFile(SRC).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    s = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in s else '\n'
    data = (b'\xef\xbb\xbf' if bom else b'') + build(s.replace('\r\n', '\n'), a).replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'wb').write(data)
    print(f'wrote {OUT} (menu margin {a.margin}{", website " + a.website if a.website else ""})')


if __name__ == '__main__':
    main()
