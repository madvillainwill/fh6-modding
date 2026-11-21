"""Start screen layout (A_Splash.xaml, shipped loose by VCCC-StartScreenVideo).

The Continue / Options list already sits bottom-left... of the game's 16:9 scene
box, which on a 21:9 screen floats a quarter of the way in and right over the
video. This lifts the list out of that box so it hugs the real screen corner,
and prints the club website small at the bottom centre (--website '' for none;
bottom-right would put it on top of the video's neon badge).

Built from the VCCC-Minimap UI.zip copy (that one already has the full-window
video), so rebuild after a minimap rebuild.

Optional Now Playing card (--now-playing "Artist - Title", VCCC-StartScreenVideo-NowPlaying): bottom-right, sitting
right above the bunny badge in the video's corner (she's baked into the video, so the card can't tuck behind her), slides
in a second after the start screen loads and stays there until you press Continue. The installer bakes it for whichever
menu song is installed (scripts/Mod-Menu.ps1, Update-NowPlaying); no song or a title without " - " = no card, and
the file comes out exactly like the plain StartScreenVideo one.

python -I tools/make_splash_xaml.py [--margin 40] [--website www.vibecheckcarclub.net]
python -I tools/make_splash_xaml.py --now-playing "Freddie Dredd - Endless Sea" --out mods/VCCC-StartScreenVideo-NowPlaying/.../A_Splash.xaml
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
    if a.now_playing and ' - ' in a.now_playing:
        artist, title = a.now_playing.split(' - ', 1)
        extra += now_playing(artist.strip(), title.strip())
    return t.replace(LAYOUT_END, LAYOUT_END + extra)


def xml_text(s):
    # attribute-safe, and non-ASCII as character references (the game's own XAML never carries raw UTF-8)
    s = s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
    return ''.join(c if ord(c) < 128 else f'&#x{ord(c):04X};' for c in s)


CARD_RIGHT = 12     # screen units (~1.48 px at 1600p): lined up with the badge's right edge
CARD_BOTTOM = 172   # clear above her ears (the badge plus ears reach ~155 units up), the sparkles drift around it


def now_playing(artist, title):
    I = ' ' * 12

    def keys(prop, start, end):
        return (f'{I}                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="{prop}">\n'
                f'{I}                            <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="{start}"/>\n'
                f'{I}                            <DiscreteDoubleKeyFrame KeyTime="0:0:01.00" Value="{start}"/>\n'
                f'{I}                            <LinearDoubleKeyFrame KeyTime="0:0:01.40" Value="{end}"/>\n'
                f'{I}                        </DoubleAnimationUsingKeyFrames>\n')
    return (f'{I}<!-- vibecheck: now playing (the menu song), above the corner badge, slides in a second after the screen loads and stays -->\n'
            f'{I}<Grid HorizontalAlignment="Right" VerticalAlignment="Bottom" Margin="0,0,{CARD_RIGHT:g},{CARD_BOTTOM:g}" IsHitTestVisible="False" Opacity="0">\n'
            f'{I}    <Grid.RenderTransform><TranslateTransform X="30"/></Grid.RenderTransform>\n'
            f'{I}    <Grid.Style>\n'
            f'{I}        <Style TargetType="{{x:Type Grid}}">\n'
            f'{I}            <Style.Triggers>\n'
            f'{I}                <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
            f'{I}                    <local:BeginUIStoryboard>\n'
            f'{I}                        <local:UIStoryboard>\n'
            + keys('Opacity', 0, 1) + keys('(UIElement.RenderTransform).(TranslateTransform.X)', 30, 0) +
            f'{I}                        </local:UIStoryboard>\n'
            f'{I}                    </local:BeginUIStoryboard>\n'
            f'{I}                </EventTrigger>\n'
            f'{I}            </Style.Triggers>\n'
            f'{I}        </Style>\n'
            f'{I}    </Grid.Style>\n'
            f'{I}    <local:FZMaterial Color="#B3000000"/>\n'
            f'{I}    <local:FZMaterial HorizontalAlignment="Right" Width="3" Color="#FFFFFFFF"/>\n'
            # two lines, both flush right against the white bar: NOW PLAYING on top, then Title  Artist
            f'{I}    <StackPanel Orientation="Vertical" Margin="16,9,16,9">\n'
            f'{I}        <local:FZTextBlock Text="NOW PLAYING" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.3" Color="#B3FFFFFF" HorizontalAlignment="Right"/>\n'
            f'{I}        <StackPanel Orientation="Horizontal" HorizontalAlignment="Right" Margin="0,6,0,0">\n'
            f'{I}            <local:FZTextBlock Text="{xml_text(title)}" FontFamily="Horizon_A" CapHeight="15" Color="#FFFFFFFF" VerticalAlignment="Center"/>\n'
            f'{I}            <local:FZTextBlock Text="{xml_text(artist)}" FontFamily="Horizon_A" CapHeight="11" TrackingAdjust="0.08" Color="#CCFFFFFF" VerticalAlignment="Center" Margin="12,0,0,0"/>\n'
            f'{I}        </StackPanel>\n'
            f'{I}    </StackPanel>\n'
            f'{I}</Grid>\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--margin', type=float, default=40, help='screen units from the corner (1 unit ~ 1.48 px at 1600p)')
    ap.add_argument('--website', default='www.vibecheckcarclub.net', help="shown bottom centre ('' = none); plain text, no & < > \"")
    ap.add_argument('--list-scale', type=float, default=0.85, help='Continue / Options list size (1 = stock)')
    ap.add_argument('--list-bottom', type=float, default=10, help='list distance from the bottom edge (default: --margin)')
    ap.add_argument('--now-playing', default='', help='"Artist - Title" for the Now Playing card (empty = no card)')
    ap.add_argument('--out', default=OUT, help='where to write A_Splash.xaml (default: VCCC-StartScreenVideo)')
    a = ap.parse_args()
    if any(c in a.website for c in '&<>"'):
        raise SystemExit('website text can\'t contain & < > "')
    raw = zipfile.ZipFile(SRC).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    s = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in s else '\n'
    data = (b'\xef\xbb\xbf' if bom else b'') + build(s.replace('\r\n', '\n'), a).replace('\n', nl).encode('utf-8')
    xml.dom.minidom.parseString(data)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    open(a.out, 'wb').write(data)
    card = f', now playing {a.now_playing}' if a.now_playing and ' - ' in a.now_playing else ''
    print(f'wrote {a.out} (menu margin {a.margin}{", website " + a.website if a.website else ""}{card})')


if __name__ == '__main__':
    main()
