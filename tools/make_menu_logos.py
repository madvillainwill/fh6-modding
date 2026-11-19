"""VIBECHECK logo with a few rising sparks in the corner of four menus (user 2026-11-19): car select, tuning,
Creative Hub (A_UserContentShowroom) and the pause menu. VCCC-DarkMode loose XAML, safe to rerun.

A small stacked, slanted VIBECHECK / CAR CLUB mark (white, see-through), a thin hot-pink underline as the one bit
of colour, and eight tiny sparks (mostly white, two pink) drifting up off it on a loop. Text and plain materials
only (no textures, no effects on shared presets); every style is inline, so the pages' own resources are untouched.
It sits in the bottom-right corner above the button-hint row (per-page margins below), never takes input
(IsHitTestVisible False) and spans every row / column of the page's root grid.

Run before make_darkmode_dim.ps1 (Dim / Silver / Glass / Tint copy DarkMode).
python -I tools/make_menu_logos.py
"""
import os
import re
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'gps'))
from make_gps_tiles import find_game  # noqa: E402

UI = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI')
PAGES = {   # scene -> (right, bottom) margin of the mark, in UI units
    'Scenes/Anthem/A_CarSelect.xaml': (70, 120),
    'Scenes/Anthem/A_TuningOptions.xaml': (70, 120),
    'Scenes/Anthem/A_UserContentShowroom.xaml': (70, 120),
    'Scenes/Anthem/A_PauseMenu.xaml': (70, 120),
}
MARK = 'VCCC menu logo'
PINK = '#FFFF2BD6'
SPARKS = [(6, 0.00, 'W'), (26, 0.45, 'W'), (48, 0.20, 'P'), (70, 0.70, 'W'), (92, 0.10, 'W'), (114, 0.55, 'P'), (136, 0.30, 'W'), (158, 0.85, 'W')]
PERIOD = 1.8


def kt(s):
    return f'0:0:{s:05.2f}'


def spark(x, start, col, ind):
    end = start + 1.1
    c = PINK if col == 'P' else '#E6FFFFFF'
    op = ''.join(f'<{k}DoubleKeyFrame KeyTime="{kt(s)}" Value="{v:g}"/>' for s, v, k in
                 ((0, 0, 'Discrete'), (start, 0, 'Discrete'), (start + 0.08, 1, 'Discrete'), (end, 0, 'Linear'), (PERIOD + 1.1, 0, 'Discrete')))
    ty = ''.join(f'<{k}DoubleKeyFrame KeyTime="{kt(s)}" Value="{v:g}"/>' for s, v, k in
                 ((0, 0, 'Discrete'), (start, 0, 'Discrete'), (end, -34, 'Linear'), (PERIOD + 1.1, 0, 'Discrete')))
    return (f'{ind}<local:FZMaterial Width="3" Height="3" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{x},0,0,4" Color="{c}" Opacity="0">\n'
            f'{ind}    <local:FZMaterial.RenderTransform><TranslateTransform/></local:FZMaterial.RenderTransform>\n'
            f'{ind}    <local:FZMaterial.Style><Style TargetType="{{x:Type local:FZMaterial}}"><Style.Triggers>'
            f'<EventTrigger RoutedEvent="FrameworkElement.Loaded"><local:BeginUIStoryboard><local:UIStoryboard RepeatBehavior="Forever">'
            f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">{op}</DoubleAnimationUsingKeyFrames>'
            f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.Y)">{ty}</DoubleAnimationUsingKeyFrames>'
            f'</local:UIStoryboard></local:BeginUIStoryboard></EventTrigger></Style.Triggers></Style></local:FZMaterial.Style>\n'
            f'{ind}</local:FZMaterial>\n')


def logo(right, bottom, ind):
    edge = '<DropShadowEffect ShadowDepth="0" BlurRadius="3" Color="#FF000000"/>'
    return (f'{ind}<!-- {MARK} (tools\\make_menu_logos.py) -->\n'
            f'{ind}<Grid IsHitTestVisible="False" Grid.RowSpan="99" Grid.ColumnSpan="99" HorizontalAlignment="Right" VerticalAlignment="Bottom" '
            f'Margin="0,0,{right},{bottom}" Opacity="0.8">\n'
            f'{ind}    <StackPanel RenderTransformOrigin="0.5,0.5">\n'
            f'{ind}        <StackPanel.RenderTransform><SkewTransform AngleX="-10"/></StackPanel.RenderTransform>\n'
            f'{ind}        <local:FZTextBlock Text="VIBECHECK" FontFamily="Horizon_A" CapHeight="26" TrackingAdjust="-0.02" Color="#FFFFFFFF" HorizontalAlignment="Left">'
            f'<local:FZTextBlock.Effect>{edge}</local:FZTextBlock.Effect></local:FZTextBlock>\n'
            f'{ind}        <local:FZTextBlock Text="CAR CLUB" FontFamily="Horizon_A" CapHeight="11" TrackingAdjust="0.52" Color="#B3FFFFFF" HorizontalAlignment="Left" Margin="1,6,0,0">'
            f'<local:FZTextBlock.Effect>{edge}</local:FZTextBlock.Effect></local:FZTextBlock>\n'
            f'{ind}        <local:FZMaterial Height="2" Color="{PINK}" Margin="0,8,0,0"/>\n'
            f'{ind}    </StackPanel>\n'
            + ''.join(spark(x, s, c, ind + '    ') for x, s, c in SPARKS) +
            f'{ind}</Grid> <!-- /{MARK} -->\n')


def patch(t, right, bottom):
    t = re.sub(r'\n *<!-- ' + MARK + r' \(tools.*?<!-- /' + MARK + r' -->', '', t, flags=re.S)
    root_end = t.rindex('</', 0, len(t.rstrip()) - 1)     # the page's closing tag
    g = t.rindex('</Grid>', 0, root_end)
    if t[g + len('</Grid>'):root_end].strip():
        raise SystemExit('root grid close not found')
    ind = t[t.rindex('\n', 0, g) + 1:g] + '    '
    line = t.rindex('\n', 0, g) + 1
    return t[:line] + logo(right, bottom, ind) + t[line:]


def main():
    z = zipfile.ZipFile(os.path.join(find_game(None), 'media', 'UI.zip'))
    for rel, (right, bottom) in PAGES.items():
        p = os.path.join(UI, *rel.split('/'))
        raw = open(p, 'rb').read() if os.path.exists(p) else z.read(rel)
        bom = raw.startswith(b'\xef\xbb\xbf')
        s = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in s else '\n'
        t = patch(s.replace('\r\n', '\n'), right, bottom)
        data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
        try:
            xml.dom.minidom.parseString(data)
        except Exception as e:
            try:
                xml.dom.minidom.parseString(raw)
            except Exception:
                print(f'  ({rel}: not strict XML, same as stock)')
            else:
                raise SystemExit(f'{rel}: output no longer parses: {e}')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(data)
        print(f'{rel}: logo at right {right}, bottom {bottom}')


if __name__ == '__main__':
    main()
