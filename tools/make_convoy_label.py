"""Convoy label + bigger HUD text (11-26).

  convoy   the head count box right of the top row goes; CONVOY n/12 runs up the left side of the list instead (turned
           90 degrees, reading bottom to top, its foot level with the bottom row), the rows step right to make room;
           names 20% bigger (CapHeight 12 -> 14.4)
  skill    the skill feed 1.15x (was 0.95x) from its top-left corner, so its left edge stays put; the info feed, the
           top-left event score slot and the XP popup step down to match

Run once on the committed themes (event score unbaked to 'game' first), then set_theme_layout.py Standard.
Refuses twice.  python -I tools/make_convoy_label.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = 'vibeLiNK convoy label'
CONVOY_THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver']
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
STEP = 26          # label column, control units
CAP = 14.4
SKILL = 1.15
FEED_FROM, FEED_TO = 302, 345        # 36 + 260 x 1.15 = 335, + the old gap
XP_FROM, XP_TO = 465, 505


def once(t, a, b, what=''):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}) {what}: {a[:100]}')
    return t.replace(a, b)


def convoy(t):
    if MARK in t:
        raise SystemExit('already applied')
    t, n = re.subn(r'<Grid HorizontalAlignment="Left" VerticalAlignment="Top" Width="35\.9375"[^\n]*?head count -->[^\n]*?/></Grid>', '', t, count=1)
    if n != 1:
        raise SystemExit('head count box not found')
    lb = '<local:CommonListBox ItemsSource="{Binding Items}" Background="{x:Null}" BorderBrush="{x:Null}" BorderThickness="0" HorizontalAlignment="Left"'
    label = (f'<StackPanel Orientation="Horizontal" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="0,0,0,0"> <!-- {MARK}: CONVOY n/12 up the left side -->'
             '<StackPanel.LayoutTransform><RotateTransform Angle="-90"/></StackPanel.LayoutTransform>'
             '<StackPanel.Style><Style TargetType="{x:Type StackPanel}"><Setter Property="Visibility" Value="Collapsed"/><Style.Triggers>'
             '<DataTrigger Binding="{Binding DisplayMode}" Value="{x:Static local:MiniLeaderboardDisplayMode.Party}"><Setter Property="Visibility" Value="Visible"/></DataTrigger>'
             '</Style.Triggers></Style></StackPanel.Style>'
             '<local:FZTextBlock Text="CONVOY " Style="{StaticResource VCCC_Style_FZTextBlock_ConvoyName}"/>'
             '<local:FZTextBlock Text="{Binding Items.Count}" Style="{StaticResource VCCC_Style_FZTextBlock_ConvoyName}"/>'
             '<local:FZTextBlock Text="/12" Style="{StaticResource VCCC_Style_FZTextBlock_ConvoyName}"/></StackPanel>')
    t = once(t, lb, label + lb.replace('HorizontalAlignment="Left"', f'HorizontalAlignment="Left" Margin="{STEP},0,0,0"'), 'list')
    t = once(t, '<Setter Property="CapHeight" Value="12" />', f'<Setter Property="CapHeight" Value="{CAP}" /> <!-- {MARK}: 20% bigger -->', 'name size')
    return t


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    t = once(t, '<Grid x:Name="HUDSkill" HorizontalAlignment="Left" VerticalAlignment="Top" Height="260" Margin="80,36,0,0" RenderTransformOrigin="0,0"> <!-- VCCC layout: skill feed box, top-left feed --><Grid.RenderTransform><ScaleTransform ScaleX="0.95" ScaleY="0.95"/>',
             f'<Grid x:Name="HUDSkill" HorizontalAlignment="Left" VerticalAlignment="Top" Height="260" Margin="80,36,0,0" RenderTransformOrigin="0,0"> <!-- VCCC layout: skill feed box, top-left feed; {MARK}: 1.15x --><Grid.RenderTransform><ScaleTransform ScaleX="{SKILL}" ScaleY="{SKILL}"/>', 'skill')
    t, n = re.subn(r'(<local:HUDInfoFeedControl HUDData\.Type="HUDStatusInfoFeed"[^>]*?Margin="7,)' + str(FEED_FROM) + r'(,0,0")', rf'\g<1>{FEED_TO}\g<2>', t)
    if n != 1:
        raise SystemExit('info feed not at 7,302 (event score baked?)')
    t = once(t, f'Margin="7,{XP_FROM},0,0" RenderTransformOrigin="0,0"><local:HUDCurrencyAwardControl.RenderTransform>',
             f'Margin="7,{XP_TO},0,0" RenderTransformOrigin="0,0"><local:HUDCurrencyAwardControl.RenderTransform>', 'xp')
    return t


def edit(path, fn):
    raw = open(path, 'rb').read()
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    out = fn(t.replace('\r\n', '\n')).replace('\n', nl)
    open(path, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + out.encode('utf-8'))


def main():
    for th in THEMES:
        base = os.path.join(ROOT, 'mods', th, 'mediapc', 'UI')
        edit(os.path.join(base, 'Scenes', 'Anthem', 'A_Hud.xaml'), hud)
        if th in CONVOY_THEMES:
            edit(os.path.join(base, 'Controls', 'HUDMiniLeaderboardControl.xaml'), convoy)
        print('theme:', th)
    p = os.path.join(ROOT, 'tools', 'set_event_score.py')
    t = open(p, encoding='utf-8').read()
    t = once(t, 'SLOT_TOP, SCALE, FEED_DROP = 284, 0.6, 50', 'SLOT_TOP, SCALE, FEED_DROP = 337, 0.6, 50', 'slot top')
    open(p, 'w', encoding='utf-8', newline='').write(t)


if __name__ == '__main__':
    main()
