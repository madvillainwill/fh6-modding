"""The game's Skill Chain / XP award popup moves to the top-left column, under the skill feed and the info feed.

  theme A_Hud   HUDCurrencyAwardControl at 7,465 from the top-left, 0.75x, its UI scale holder turning about the
                top-left corner (was 594,0 = just right of the map, centred up and down)
  control       left-aligned (the reason line and the amount grow to the right from the column's edge), a softer
                pop-in (rises 12 instead of 25, smaller overshoot) and it leaves up and to the left instead of
                straight up

Run once on the committed themes and the committed minimap zip; set_theme_layout.py no longer moves it (it doesn't
follow the map any more). Refuses twice.  python -I tools/make_xp_topleft.py
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK xp top-left'
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
HUD = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')
CTRL = 'Controls/HUDCurrencyAwardControl.xaml'
TOP, SCALE = 465, 0.75


def once(t, a, b):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}): {a[:110]}')
    return t.replace(a, b)


def theme(t):
    if MARK in t:
        raise SystemExit('already applied')
    t = once(t, '<Grid RenderTransformOrigin="0,0.5"><Grid.RenderTransform><ScaleTransform ScaleY="1" ScaleX="1"/></Grid.RenderTransform> '
                '<!-- vibeLiNK UI scale (tools/make_hud_size.py): XP popup, from the screen\'s left middle -->',
             '<Grid RenderTransformOrigin="0,0"><Grid.RenderTransform><ScaleTransform ScaleY="1" ScaleX="1"/></Grid.RenderTransform> '
             '<!-- vibeLiNK UI scale (tools/make_hud_size.py): XP popup, from the screen\'s top-left -->')
    t = once(t, '<local:HUDCurrencyAwardControl HUDData.Type="HUDStatusCurrencyAward" HorizontalAlignment="Left" VerticalAlignment="Center" Margin="594,0,0,0"/> '
                '<!-- vibeLiNK skill v2: one grid line right of the map (its stock spot was the map\'s corner) -->',
             f'<local:HUDCurrencyAwardControl HUDData.Type="HUDStatusCurrencyAward" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,{TOP},0,0" '
             f'RenderTransformOrigin="0,0"><local:HUDCurrencyAwardControl.RenderTransform><ScaleTransform ScaleX="{SCALE}" ScaleY="{SCALE}"/>'
             f'</local:HUDCurrencyAwardControl.RenderTransform></local:HUDCurrencyAwardControl> <!-- {MARK}: under the skill and info feeds -->')
    return t


def control(t):
    if MARK in t:
        raise SystemExit('already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    t = once(t, '<Grid x:Name="PART_LayoutRoot" VerticalAlignment="Top" HorizontalAlignment="Center">',
             f'<Grid x:Name="PART_LayoutRoot" VerticalAlignment="Top" HorizontalAlignment="Left"> <!-- {MARK} -->')
    t = once(t, '<StackPanel x:Name="MainPanel" Orientation="Vertical" HorizontalAlignment="Right">',
             '<StackPanel x:Name="MainPanel" Orientation="Vertical" HorizontalAlignment="Left">')
    t = once(t, 'Style="{StaticResource A_Style_FZTextBlock_XPReason}" HorizontalAlignment="Right"',
             'Style="{StaticResource A_Style_FZTextBlock_XPReason}" HorizontalAlignment="Left"')
    t = once(t, '<StackPanel Orientation="Horizontal" Margin="0,11,0,0" HorizontalAlignment="Right"  >',
             '<StackPanel Orientation="Horizontal" Margin="0,11,0,0" HorizontalAlignment="Left"  >')
    # softer pop-in
    t = once(t, '<EasingDoubleKeyFrame KeyTime="0:0:0.0" Value="25" EasingFunction="{StaticResource A_EasingFunction_Circle_EaseIn}"/>\n'
                '                            <EasingDoubleKeyFrame KeyTime="0:0:0.3" Value="-5" EasingFunction="{StaticResource A_EasingFunction_Circle_EaseOut}"/>',
             '<EasingDoubleKeyFrame KeyTime="0:0:0.0" Value="12" EasingFunction="{StaticResource A_EasingFunction_Circle_EaseIn}"/>\n'
             '                            <EasingDoubleKeyFrame KeyTime="0:0:0.3" Value="-2" EasingFunction="{StaticResource A_EasingFunction_Circle_EaseOut}"/>')
    # leaves up and to the left
    hide_y = ('<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.Y)" Storyboard.TargetName="MainPanel">\n'
              '                            <EasingDoubleKeyFrame KeyTime="0:0:0.5" Value="-50" EasingFunction="{StaticResource A_EasingFunction_Circle_EaseIn}"/>\n'
              '                        </DoubleAnimationUsingKeyFrames>')
    t = once(t, hide_y, hide_y.replace('Value="-50"', 'Value="-30"') + '\n'
             '                        <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.X)" Storyboard.TargetName="MainPanel">\n'
             '                            <EasingDoubleKeyFrame KeyTime="0:0:0.5" Value="-40" EasingFunction="{StaticResource A_EasingFunction_Circle_EaseIn}"/>\n'
             f'                        </DoubleAnimationUsingKeyFrames> <!-- {MARK}: out to the top-left -->')
    return t.replace('\n', nl)


def main():
    for th in THEMES:
        p = os.path.join(ROOT, 'mods', th, HUD)
        raw = open(p, 'rb').read()
        t = raw.decode('utf-8-sig')
        open(p, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + theme(t).encode('utf-8'))
        print('theme:', th)
    z = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, CTRL, control)
    mv.repack(z, z + '.new', {CTRL: data})
    os.replace(z + '.new', z)
    print('control:', z)


if __name__ == '__main__':
    main()
