"""Car select: the stats card (class / PI / power / torque...) slides out to the far left of the screen so it stops
sitting on the car tiles, with the same gap from the screen edge as the minimap (60 units since build 661; it was 24.4, level with the minimap, and read as cramped).

Menu pages live in a centred 1920x1080 box, and a margin can't push past that box, so it's a RenderTransform on the
card's Grid (same trick as the telemetry table). The card's left edge sits at box 76 (frame 116 in, card -40). The
X here is for 3840x1600 at UI scale 66%; the installer re-bakes it per screen (Mod-Menu $CarSelectX).

Done in every live theme (DarkMode, Black Ice, GlassArt, Chase). Safe to rerun. Run it after a theme rebuild.

python -I tools/set_carselect_panel.py [--x -1019.6]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
REL = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_CarSelect.xaml')
ANCHOR = 'Style="{StaticResource A_Style_FrameworkElement_CarSelectSidePanelContainer}">'
MARK = '<!-- vibeLiNK carselect: shift -->'


def main():
    x = float(sys.argv[sys.argv.index('--x') + 1]) if '--x' in sys.argv else -1019.6
    bad = 0
    for mod in THEMES:
        p = os.path.join(ROOT, 'mods', mod, REL)
        raw = open(p, 'rb').read()
        bom = raw.startswith(b'\xef\xbb\xbf')
        t = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in t else '\n'
        if MARK in t:
            continue
        if t.count(ANCHOR) != 1:
            print(f'{mod}: side panel found {t.count(ANCHOR)} times, want 1')
            bad += 1
            continue
        i = t.index(ANCHOR) + len(ANCHOR)
        line = t.rindex('\n', 0, i) + 1
        ind = ' ' * (len(t[line:i]) - len(t[line:i].lstrip()) + 4)
        t = t[:i] + f'{nl}{ind}<Grid.RenderTransform><TranslateTransform X="{x:g}"/></Grid.RenderTransform> {MARK}' + t[i:]
        open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
        print(f'{mod}: card shifted to X {x:g}')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
