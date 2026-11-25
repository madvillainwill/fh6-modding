"""Thin black borders everywhere, and a wider convoy list with a head count (11-25).

  navi      the GPS / COMMS boxes and the COMMS button lose 436's soft white frame for a thin black hairline
  radar     the ring is a thin black line (was a 1.5 white one)
  convoy    rows twice as wide (393.75), 1 apart instead of 3.125 (the bright gaps read as grey bezels), and the number
            of people in the convoy sits in its own small box right of the top row, riding up with the list

Run once on the committed minimap zip and the committed themes, then set_minimap_layout.py Standard and set_brand.py.
Refuses twice.  python -I tools/make_borders_convoy.py
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

MARK = 'vibeLiNK thin borders'
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
CTRL = os.path.join('mediapc', 'UI', 'Controls')
ROW_W, ROW_H, GAP = 393.75, 35.9375, 1


def once(t, a, b, what=''):
    if t.count(a) != 1:
        raise SystemExit(f'not found once ({t.count(a)}) {what}: {a[:100]}')
    return t.replace(a, b)


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    a = '<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeSquare2}" Color="#59FFFFFF" Margin="-7,-5,-7,-5"/> <!-- vibeLiNK navi v12: 436 frame -->'
    n = t.count(a)
    if n < 2:
        raise SystemExit(f'box frames: {n}')
    t = t.replace(a, f'<local:FZMaterial Preset="{{StaticResource VCCC_Preset_StrokeHair}}" Color="#FF000000" Margin="-7,-5,-7,-5"/> <!-- {MARK} -->')
    t = once(t, '<local:FZMaterial Preset="{StaticResource VCCC_Preset_StrokeLink2}" Color="#59FFFFFF"/>',
             f'<local:FZMaterial Preset="{{StaticResource VCCC_Preset_StrokeLinkHair}}" Color="#FF000000"/> <!-- {MARK} -->', 'button frame')
    i = t.index('<UserControl.Resources>') + len('<UserControl.Resources>')
    print('navi frames:', n + 1)
    return t[:i] + f'\n        <!-- {MARK} (tools/make_borders_convoy.py) -->' + t[i:]


def radar(t):
    if MARK in t:
        raise SystemExit('already applied')
    t = once(t, '<local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_RadarRing" CornerRadius="93" Thickness="1.5"/>',
             f'<local:FZMaterialPresetRoundtangleStroke x:Key="VCCC_Preset_RadarRing" CornerRadius="93" Thickness="0.8"/> <!-- {MARK} -->', 'ring')
    return once(t, '<local:FZMaterial Preset="{StaticResource VCCC_Preset_RadarRing}" Color="#8FFFFFFF"/>',
                '<local:FZMaterial Preset="{StaticResource VCCC_Preset_RadarRing}" Color="#FF000000"/>', 'ring colour')


def convoy(t):
    if MARK in t:
        raise SystemExit('already applied')
    t = once(t, '<Grid Visibility="{Binding IsVisible, Converter={StaticResource A_FZBooleanToVisibilityConverter}}" Width="196.875" Height="35.9375" Margin="0,3.125,0,0" HorizontalAlignment="Left"',
             f'<Grid Visibility="{{Binding IsVisible, Converter={{StaticResource A_FZBooleanToVisibilityConverter}}}}" Width="{ROW_W}" Height="{ROW_H}" Margin="0,{GAP},0,0" HorizontalAlignment="Left"', 'row')
    lb = '<local:CommonListBox ItemsSource="{Binding Items}" Background="{x:Null}" BorderBrush="{x:Null}" BorderThickness="0" HorizontalAlignment="Left" Style="{StaticResource A_Style_ListBox_TemplateSelectionTriggersList}" ClipToBounds="True">'
    s = t.index(lb)
    e = t.index('</local:CommonListBox>', s) + len('</local:CommonListBox>')
    count = (f'<Grid HorizontalAlignment="Left" VerticalAlignment="Top" Width="{ROW_H}" Height="{ROW_H}" Margin="{ROW_W + 4},{GAP},0,0"> <!-- {MARK}: head count -->'
             '<Grid.Style><Style TargetType="{x:Type Grid}"><Setter Property="Visibility" Value="Collapsed"/><Style.Triggers>'
             '<DataTrigger Binding="{Binding DisplayMode}" Value="{x:Static local:MiniLeaderboardDisplayMode.Party}"><Setter Property="Visibility" Value="Visible"/></DataTrigger>'
             '</Style.Triggers></Style></Grid.Style>'
             '<local:FZMaterial Preset="{StaticResource VCCC_Preset_ConvoySquare}" Color="#A6050508"/>'
             '<local:FZMaterial Preset="{StaticResource VCCC_Preset_ConvoyEdge}" Color="#FF000000"/>'
             '<local:FZTextBlock Text="{Binding Items.Count}" Style="{StaticResource VCCC_Style_FZTextBlock_ConvoyName}" HorizontalAlignment="Center" VerticalAlignment="Center"/></Grid>')
    return t[:s] + '<Grid HorizontalAlignment="Left">' + t[s:e] + count + '</Grid>' + t[e:]


def edit_file(path, fn):
    raw = open(path, 'rb').read()
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    out = fn(t.replace('\r\n', '\n')).replace('\n', nl)
    open(path, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + out.encode('utf-8'))


def main():
    for th in THEMES:
        edit_file(os.path.join(ROOT, 'mods', th, CTRL, 'HUDProximityBlindspotControl.xaml'), radar)
        if th in ('VCCC-DarkMode', 'VCCC-DarkMode-Silver'):   # the convoy boxes only ever went into these two
            edit_file(os.path.join(ROOT, 'mods', th, CTRL, 'HUDMiniLeaderboardControl.xaml'), convoy)
        print('theme:', th)
    z = os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    with zipfile.ZipFile(z) as f:
        data = mv.edit(f, mv.HUD, hud)
    mv.repack(z, z + '.new', {mv.HUD: data})
    os.replace(z + '.new', z)
    print('minimap:', z)


if __name__ == '__main__':
    main()
