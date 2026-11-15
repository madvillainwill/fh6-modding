"""HUD layout tweaks on top of VCCC-DarkMode's loose HUD files (rerun after
tools/rebase_darkmode.py, then rebuild DarkMode-Dim with tools/make_darkmode_dim.ps1).

  Player list (mini leaderboard: convoy / session / race positions) moves from the
  top-right to the LEFT edge, above the ForzaLink/minimap block: bottom-anchored so
  a longer list grows upward, rows left-aligned. The Eliminator car-grade widget it
  shared a stack with stays where it was.

  Spinners: the dot spinners' two colours (A_Color_LoadingSpinner_Default / _Dark)
  become neon pink. (The yellow-green one on loading screens is set in
  Shared_LoadingScreens.xaml: tools/make_loadinglogo_xaml.ps1 -SpinnerColor.)

python -I tools/make_hud_layout.py [--bottom 880] [--left 25] [--spinner '#FFFF2BD6']
"""
import argparse
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI')
MARK = 'VCCC layout:'


def rw(rel, fn):
    p = os.path.join(UI, *rel.split('/'))
    raw = open(p, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t2 = fn(t.replace('\r\n', '\n'))
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t2.replace('\n', nl).encode('utf-8'))


def once(t, old, new, what):
    n = t.count(old)
    if n != 1:
        raise SystemExit(f'{what}: expected 1 match, found {n}')
    return t.replace(old, new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bottom', type=int, default=880, help='HUD units above the screen bottom (map+LINK block ends ~680, activation prompt at 740)')
    ap.add_argument('--left', type=int, default=25)
    ap.add_argument('--spinner', default='#FFFF2BD6', help='colour of every dot spinner (DarkMode had white / grey)')
    a = ap.parse_args()

    def hud(t):
        if MARK in t:
            t = re.sub(r'\n[ \t]*<!-- VCCC layout: player list.*?-->\n[ \t]*<local:HUDMiniLeaderboardControl [^\n]*/>', '', t, flags=re.S)
            t = t.replace('                <StackPanel>\n                    <local:HUDEliminatorCarGradeControl HUDData.Type="HUDStatusEliminatorCarGrade" />\n                </StackPanel>',
                          '                <StackPanel>\n                    <local:HUDEliminatorCarGradeControl HUDData.Type="HUDStatusEliminatorCarGrade" />\n                    <local:HUDMiniLeaderboardControl HUDData.Type="HUDStatusMiniLeaderboard" />\n                </StackPanel>')
        old = ('                <StackPanel>\n'
               '                    <local:HUDEliminatorCarGradeControl HUDData.Type="HUDStatusEliminatorCarGrade" />\n'
               '                    <local:HUDMiniLeaderboardControl HUDData.Type="HUDStatusMiniLeaderboard" />\n'
               '                </StackPanel>')
        new = ('                <StackPanel>\n'
               '                    <local:HUDEliminatorCarGradeControl HUDData.Type="HUDStatusEliminatorCarGrade" />\n'
               '                </StackPanel>\n'
               f'                <!-- {MARK} player list on the left, above the ForzaLink/minimap block, growing upward (tools\\make_hud_layout.py) -->\n'
               f'                <local:HUDMiniLeaderboardControl HUDData.Type="HUDStatusMiniLeaderboard" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="{a.left},0,0,{a.bottom}" />')
        return once(t, old, new, 'A_Hud player list')

    def lb(t):
        s = t.index('<Grid x:Name="PART_LayoutRoot">')
        head, body = t[:s], t[s:]
        reps = [
            ('<Decorator Style="{StaticResource A_Style_FrameworkElement_HideIfSinglePlayer}" HorizontalAlignment="Right" VerticalAlignment="Top">',
             '<Decorator Style="{StaticResource A_Style_FrameworkElement_HideIfSinglePlayer}" HorizontalAlignment="Left" VerticalAlignment="Top"> <!-- VCCC layout: left-aligned (list sits on the left) -->'),
            ('<StackPanel Orientation="Vertical" IsItemsHost="True" HorizontalAlignment="Right"/>',
             '<StackPanel Orientation="Vertical" IsItemsHost="True" HorizontalAlignment="Left"/>'),
        ]
        for old, new in reps:
            if new in body:
                continue
            body = once(body, old, new, 'leaderboard ' + old[:40])
        # the rows' own container style + the stack around the list
        for old, new in (('<StackPanel HorizontalAlignment="Right" VerticalAlignment="Top">\n', '<StackPanel HorizontalAlignment="Left" VerticalAlignment="Top">\n'),):
            if body.count(old) == 1:
                body = body.replace(old, new)
            elif body.count(new) != 1:
                raise SystemExit('leaderboard list stack not found')
        i = body.index('<local:CommonListBox.ItemContainerStyle>')
        j = body.index('</local:CommonListBox.ItemContainerStyle>', i)
        seg = body[i:j].replace('<Setter Property="HorizontalAlignment" Value="Right"/>', '<Setter Property="HorizontalAlignment" Value="Left"/>', 1)
        body = body[:i] + seg + body[j:]
        return head + body

    def colours(t):
        # every dot spinner (HUD saving icon, menus, connecting...) takes these two colours
        for key in ('A_Color_LoadingSpinner_Default', 'A_Color_LoadingSpinner_Dark'):
            t, n = re.subn(r'(<Color x:Key="' + key + r'">)#[0-9A-Fa-f]{8}(</Color>)', r'\g<1>' + a.spinner + r'\g<2>', t)
            if n != 1:
                raise SystemExit(f'{key}: found {n}')
        return t

    rw('Scenes/Anthem/A_Hud.xaml', hud)
    rw('Controls/HUDMiniLeaderboardControl.xaml', lb)
    rw('Resources/Anthem/Global_Colors.xaml', colours)
    print(f'player list -> left, {a.bottom} units up; spinners {a.spinner}')


if __name__ == '__main__':
    main()
