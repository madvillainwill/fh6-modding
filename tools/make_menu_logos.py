"""ViBECHECK MOD LOADER mark in the top-right corner of four menus: car select, tuning, Creative Hub
(A_UserContentShowroom) and the pause menu. VCCC-DarkMode loose XAML, safe to rerun.

    ViBECHECK MOD LOADER
    ====================   <- thin hot-pink line, exactly as long as the name, with a white light running along it
        v4.8 (build 362)   <- small, right-aligned under it

White, slightly see-through, a black text edge, plain materials only (no textures, no effects on shared presets);
every style is inline, so the pages' own resources are untouched. Never takes input (IsHitTestVisible False).

Placement: the mark lives in the page's own full-screen grid, inside a stretched layer that uses the game's scene
scale (the same trick as the HUD and the notification layer), so its margins count in UI units from the real screen
corner on any screen: 19 down, 7 in. Those are the gaps the telemetry table keeps from the bottom-right corner and the
minimap from the bottom-left. The player bar (gamertag, credits) stays inside the centred 1920-wide box, so at UI
scale 66% it ends far left of this corner on both 21:9 and 16:9.

The light: a white bar grows across the line from the left and a pink bar grows after it a moment later, covering it,
so what you see is a short bright piece running left to right whatever the name's width is. Same scale-from-the-edge
animation as the GlassArt tile chase.

The version line is written here from VERSION and the commit count, and the installer stamps it again right before a
theme goes in (Mod-Menu.ps1 Update-MenuLogo), so it always shows the loader you installed with.

Run before make_darkmode_dim.ps1 (Dim / Silver / Glass copy DarkMode), or with --themes to patch the live theme
folders in place.
python -I tools/make_menu_logos.py [--themes]
"""
import argparse
import os
import re
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'gps'))
from make_gps_tiles import find_game  # noqa: E402

UI = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI')
THEMES = ['VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']   # the live ones
PAGES = ['Scenes/Anthem/A_CarSelect.xaml', 'Scenes/Anthem/A_TuningOptions.xaml',
         'Scenes/Anthem/A_UserContentShowroom.xaml', 'Scenes/Anthem/A_PauseMenu.xaml']
TOP, RIGHT = 19, 7     # UI units from the screen's top / right edge
MARK = 'VCCC menu logo'
VER_MARK = 'vibecheck logo: version'
PINK = '#FFFF2BD6'
EDGE = '<DropShadowEffect ShadowDepth="0" BlurRadius="3" Color="#FF000000"/>'
PERIOD, RUN, LAG = 3.0, 0.9, 0.18     # loop length, how long the light takes to cross, how far the cover trails it


def version_text():
    try:
        ver = open(os.path.join(ROOT, 'VERSION'), encoding='utf-8').readline().strip()
    except OSError:
        ver = ''
    try:
        n = subprocess.run(['git', '-C', ROOT, 'rev-list', '--count', 'HEAD'], capture_output=True, text=True).stdout.strip()
    except OSError:
        n = ''
    txt = ('v' + ver if re.fullmatch(r'[\w.]+', ver) else '') + (f' (build {n})' if n.isdigit() else '')
    return txt.strip()


def kt(s):
    return f'0:0:{s:05.2f}'


def grow(start, end):
    """ScaleX 0 -> 1 between start and end, back to 0 just after the cover lands, wait out the loop"""
    frames = ((0, 0, 'Discrete'), (start, 0, 'Discrete'), (end, 1, 'Linear'), (RUN + LAG + 0.01, 0, 'Discrete'), (PERIOD, 0, 'Discrete'))
    keys = ''.join(f'<{k}DoubleKeyFrame KeyTime="{kt(s)}" Value="{v:g}"/>' for s, v, k in frames)
    return ('<local:FZMaterial.RenderTransform><ScaleTransform ScaleX="0" ScaleY="1"/></local:FZMaterial.RenderTransform>'
            '<local:FZMaterial.Style><Style TargetType="{x:Type local:FZMaterial}"><Style.Triggers>'
            '<EventTrigger RoutedEvent="FrameworkElement.Loaded"><local:BeginUIStoryboard><local:UIStoryboard RepeatBehavior="Forever">'
            f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(ScaleTransform.ScaleX)">{keys}</DoubleAnimationUsingKeyFrames>'
            '</local:UIStoryboard></local:BeginUIStoryboard></EventTrigger></Style.Triggers></Style></local:FZMaterial.Style>')


def logo(ind, ver):
    i2, i3, i4 = ind + '    ', ind + '        ', ind + '            '
    return (f'{ind}<!-- {MARK} (tools\\make_menu_logos.py) -->\n'
            # stretched like the HUD root: the game's scene scale, margins from the screen edges
            f'{ind}<Grid IsHitTestVisible="False" Grid.RowSpan="99" Grid.ColumnSpan="99" Style="{{StaticResource A_Style_FrameworkElement_LayoutRoot}}" '
            f'Width="Auto" Height="Auto" HorizontalAlignment="Stretch" VerticalAlignment="Stretch">\n'
            f'{i2}<StackPanel HorizontalAlignment="Right" VerticalAlignment="Top" Margin="0,{TOP},{RIGHT},0" Opacity="0.85">\n'
            f'{i3}<StackPanel HorizontalAlignment="Right"> <!-- only as wide as the name, so the line is too -->\n'
            f'{i4}<local:FZTextBlock Text="ViBECHECK MOD LOADER" FontFamily="Horizon_A" CapHeight="16" TrackingAdjust="0.06" Color="#FFFFFFFF" HorizontalAlignment="Left">'
            f'<local:FZTextBlock.Effect>{EDGE}</local:FZTextBlock.Effect></local:FZTextBlock>\n'
            f'{i4}<Grid Height="2" Margin="0,6,0,0">\n'
            f'{i4}    <local:FZMaterial Color="{PINK}"/>\n'
            f'{i4}    <local:FZMaterial Color="#FFFFFFFF" RenderTransformOrigin="0,0.5">{grow(0, RUN)}</local:FZMaterial>\n'
            f'{i4}    <local:FZMaterial Color="{PINK}" RenderTransformOrigin="0,0.5">{grow(LAG, RUN + LAG)}</local:FZMaterial>\n'
            f'{i4}</Grid>\n'
            f'{i3}</StackPanel>\n'
            f'{i3}<local:FZTextBlock Text="{ver}" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.2" Color="#B3FFFFFF" HorizontalAlignment="Right" Margin="0,7,0,0">'
            f'<local:FZTextBlock.Effect>{EDGE}</local:FZTextBlock.Effect></local:FZTextBlock> <!-- {VER_MARK} -->\n'
            f'{i2}</StackPanel>\n'
            f'{ind}</Grid> <!-- /{MARK} -->\n')


def patch(t, ver):
    t = re.sub(r'\n *<!-- ' + MARK + r' \(tools.*?<!-- /' + MARK + r' -->', '', t, flags=re.S)
    root_end = t.rindex('</', 0, len(t.rstrip()) - 1)     # the page's closing tag
    g = t.rindex('</Grid>', 0, root_end)
    if t[g + len('</Grid>'):root_end].strip():
        raise SystemExit('root grid close not found')
    ind = t[t.rindex('\n', 0, g) + 1:g] + '    '
    line = t.rindex('\n', 0, g) + 1
    return t[:line] + logo(ind, ver) + t[line:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--themes', action='store_true', help='also patch the live theme folders in place')
    a = ap.parse_args()
    ver = version_text()
    z = zipfile.ZipFile(os.path.join(find_game(None), 'media', 'UI.zip'))
    roots = [UI] + ([os.path.join(ROOT, 'mods', m, 'mediapc', 'UI') for m in THEMES] if a.themes else [])
    for ui in roots:
        for rel in PAGES:
            p = os.path.join(ui, *rel.split('/'))
            raw = open(p, 'rb').read() if os.path.exists(p) else z.read(rel)
            bom = raw.startswith(b'\xef\xbb\xbf')
            s = raw.decode('utf-8-sig')
            nl = '\r\n' if '\r\n' in s else '\n'
            t = patch(s.replace('\r\n', '\n'), ver)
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
            print(f'{os.path.relpath(p, ROOT)}: logo top-right ({TOP} down, {RIGHT} in), "{ver}"')


if __name__ == '__main__':
    main()
