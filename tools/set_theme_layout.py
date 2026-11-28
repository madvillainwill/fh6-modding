"""The theme half of the minimap Layout preset (tools/set_minimap_layout.py, presets in tools/layouts/), baked into a
theme's A_Hud.xaml: the radar ring and the convoy list follow the map block, and the speedo gets the preset's edge
gaps in its own corner. Absolute values from the preset, so picks switch any way round and Standard gives back the
committed file.

python -I tools/set_theme_layout.py <theme mod folder> <preset>        (--show prints the current preset)
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from set_minimap_layout import (CONVOY_COMPACT_INSET, CONVOY_COUNT_GUTTER,  # noqa: E402
                               PADS, RADAR_CODE, ROW_SCREEN_SCALE, TOAST_SCALE, fmt, geometry, presets)

HUD = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')
ROSTER = os.path.join('mediapc', 'UI', 'Controls', 'HUDMiniLeaderboardControl.xaml')
POPUP = os.path.join('mediapc', 'UI', 'Controls', 'NotificationPopupControl.xaml')
RADAR = re.compile(r'(<Thickness x:Key="VCCC_Thickness_RadarDock">)(-?[\d.]+),0,0,(-?[\d.]+)(</Thickness>)')
CONVOY = re.compile(r'(<local:HUDMiniLeaderboardControl HUDData.Type="HUDStatusMiniLeaderboard" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin=")'
                    r'(-?[\d.]+),0,0,(-?[\d.]+)(")')
# the XP award popup lives in the top-left column since make_xp_topleft.py: it doesn't follow the map
SPEEDO = re.compile(r'(x:Name="VCCC_Speedo" VerticalAlignment="Bottom" HorizontalAlignment="Right" Margin="0,0,)(-?[\d.]+),(-?[\d.]+)(")')


def values(p):
    g = geometry(p)
    side, bottom = PADS[p['pad']]
    return {
        RADAR: (g['ring'][0] + RADAR_CODE[0], g['ring'][1] + RADAR_CODE[1]),   # dock = where the ring lands minus the game's shift
        # The roster control translates left 3.95 before its count gutter.
        CONVOY: (g['map_left'] + p['row_inset'] + 3.95 - CONVOY_COUNT_GUTTER
                 if 'row_inset' in p else (6 if p.get('separate_signal') else 21.7) + g['map_left'] - 9,
                 (875 if p.get('combined_status') else 886) + (g['map_top'] - 844)),
        SPEEDO: (-12.2 + (side - 7), 9.4 + (bottom - 19)),
    }


def apply(t, p):
    for rx, (a, b) in values(p).items():
        if len(rx.findall(t)) != 1:
            raise SystemExit(f'theme layout spot not found once: {rx.pattern[:60]}')
        t = rx.sub(lambda m: f'{m.group(1)}{fmt(a)}{"," if rx is SPEEDO else ",0,0,"}{fmt(b)}{m.group(4)}', t)
    return t


def convoy_rows(text, preset):
    compact = bool(preset.get('separate_signal'))
    classic = bool(preset.get('combined_status'))
    template = '<DataTemplate x:Key="VCCC_DataTemplate_ListItem_Convoy">'
    if template not in text:
        return text
    start = text.index(template)
    end = text.index('</DataTemplate>', start)
    row = text[start:end]
    width = preset['row_width'] * ROW_SCREEN_SCALE if compact else 393.75
    row = re.sub(r'Width="[\d.]+" Height="35\.9375"',
                 f'Width="{fmt(width)}" Height="35.9375"', row, count=1)
    row = re.sub(r'Color="#(?:A6|99)050508"', f'Color="#{"99" if compact else "A6"}050508"', row, count=1)
    flash = '<Grid Style="{StaticResource VCCC_Style_ConvoyJoinFlash}"'
    row = row.replace(flash + ' Visibility="Collapsed"', flash)
    if classic:
        row = row.replace(flash + '>', flash + ' Visibility="Collapsed">')
    text = text[:start] + row + text[end:]
    text = re.sub(r'(Style x:Key="VCCC_Style_FZTextBlock_ConvoyName"[^>]*>.*?Property="CapHeight" Value=")(?:14\.4|10)(")',
                  lambda m: m.group(1) + ('10' if compact else '14.4') + m.group(2), text, count=1, flags=re.S)
    label = re.compile(r'(<StackPanel Orientation="Horizontal" HorizontalAlignment="Left" VerticalAlignment=")'
                       r'(?:Top|Bottom)" Margin="[\d.,]+"> (<!-- vibeLiNK convoy label:[^>]+-->)'
                       r'(?:<StackPanel\.LayoutTransform><RotateTransform Angle="-90"/></StackPanel\.LayoutTransform>)?')
    orientation = 'Top' if compact else 'Bottom'
    # Rotate the complete count as one line beside the top roster row.
    label_margin = '7,3,0,0' if classic else '0,0,0,0'
    rotate = '<StackPanel.LayoutTransform><RotateTransform Angle="-90"/></StackPanel.LayoutTransform>'
    text = label.sub(lambda match: f'{match[1]}{orientation}" Margin="{label_margin}"> {match[2]}{rotate}',
                     text, count=1)
    caption = '<local:FZTextBlock Text="CONVOY " Style="{StaticResource VCCC_Style_FZTextBlock_ConvoyName}"/>'
    count_style = ' Style="{StaticResource VCCC_Style_FZTextBlock_ConvoyName}"'
    count = '<local:FZTextBlock Text="{Binding Items.Count}"' + count_style + '/>'
    total = '<local:FZTextBlock Text="/12"' + count_style + '/>'
    gutter_type = ' CapHeight="7.6" Color="#E6FFFFFF"'
    for label in (count, total):
        tabular = label[:-2] + ' FontFamily="Horizon_C_tf"'
        text = text.replace(tabular + '/>', label).replace(tabular + gutter_type + '/>', label)
    if compact:
        text = text.replace(caption + count, count)
    elif caption + count not in text:
        text = text.replace(count, caption + count, 1)
    if classic:
        for label in (count, total):
            text = text.replace(label, label[:-2] + ' FontFamily="Horizon_C_tf"' + gutter_type + '/>')
    list_inset = CONVOY_COUNT_GUTTER if classic else CONVOY_COMPACT_INSET if compact else 26
    return re.sub(r'(CommonListBox ItemsSource="\{Binding Items\}" Background="\{x:Null\}" BorderBrush="\{x:Null\}" '
                  r'BorderThickness="0" HorizontalAlignment="Left" Margin=")\d+(,0,0,0")',
                  lambda m: m.group(1) + str(list_inset) + m.group(2), text, count=1)


def write_control(path, edit):
    if not os.path.isfile(path):
        return
    with open(path, 'rb') as file:
        raw = file.read()
    text = raw.decode('utf-8-sig')
    updated = edit(text)
    if updated != text:
        with open(path, 'wb') as file:
            bom = b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b''
            file.write(bom + updated.encode('utf-8'))


def popup_width(text, preset):
    if 'vibeLiNK convoy pop-up: exactly one box wide' not in text:
        return text
    classic = bool(preset.get('combined_status'))
    # BottomContainer measures its horizontal children at unrestricted width.
    # Fit the complete localized prompt, including the active input glyph.
    wrapper = '<Viewbox Stretch="Uniform" StretchDirection="DownOnly" HorizontalAlignment="Left"> <!-- VML fit prompt -->'
    start = text.index('<StackPanel x:Name="BottomContainer"')
    separator = text.index('<FZMaterial x:Name="AutoDriveWarningContainer"', start)
    end = text.rindex('</StackPanel>', start, text.rindex('</StackPanel>', start, separator)) + len('</StackPanel>')
    wrapped = text[:start].endswith(wrapper)
    if classic and not wrapped:
        text = text[:start] + wrapper + text[start:end] + '</Viewbox>' + text[end:]
    elif wrapped and not classic:
        if not text.startswith('</Viewbox>', end):
            raise ValueError('notification prompt wrapper has no closing tag')
        text = text[:start-len(wrapper)] + text[start:end] + text[end+len('</Viewbox>'):]
    width = preset['row_width'] * ROW_SCREEN_SCALE / TOAST_SCALE if classic else 223.722
    text = re.sub(
        r'(<System:Double x:Key="A_Double_NotificationPopup_(?:MinWidth|MaxWidth|MaxWidthWithSideIcon)">)[\d.]+',
        lambda match: match[1] + fmt(width), text)
    text = re.sub(r'(<System:Double x:Key="A_Double_NotificationPopup_(?:MinHeight|ContentMinHeight)">)[\d.]+',
                  lambda match: match[1] + ('54' if classic else '85.227'), text)
    text = re.sub(r'(Preset="\{StaticResource VCCC_Preset_PopSquare\}" Color="#)(?:F9|B8|70)050508',
                  lambda match: match[1] + ('70' if classic else 'F9') + '050508', text)
    # Scope the smaller, left-aligned type to the two main popup lines.
    layout = ' HorizontalAlignment="Left" TextAlignment="Left" CapHeight="10.9"'
    for name in ('TopText', 'BottomText'):
        prefix = f'x:Name="{name}"'
        text = text.replace(prefix + layout, prefix, 1)
        if classic:
            text = text.replace(prefix, prefix + layout, 1)
    gap = re.compile(r'(<FrameworkElement Height=")(?:14|3)(">\s*<FrameworkElement\.Style>\s*<Style>'
                     r'\s*<Setter Property="Visibility" Value="Collapsed"/>\s*<Style\.Triggers>\s*<MultiDataTrigger>'
                     r'\s*<MultiDataTrigger\.Conditions>\s*<Condition Binding="\{Binding Visibility, ElementName=TopText\}")')
    return gap.sub(lambda match: match[1] + ('3' if classic else '14') + match[2], text, count=1)


def main():
    args = [x for x in sys.argv[1:] if x != '--show']
    path = os.path.join(args[0], HUD)
    if not os.path.exists(path):
        print('no A_Hud.xaml here: nothing to do')
        return
    allp = presets()
    raw = open(path, 'rb').read()
    nl = '\r\n' if b'\r\n' in raw else '\n'
    t = raw.decode('utf-8-sig').replace('\r\n', '\n')
    if '--show' in sys.argv:
        now = next((n for n, p in allp.items() if apply(t, p) == t), None)
        print(f'theme layout: {now or "custom (matches no preset)"}')
        return
    pick = args[1] if len(args) > 1 else ''
    if pick not in allp:
        raise SystemExit('pick one of: ' + ', '.join(allp))
    t2 = apply(t, allp[pick])
    write_control(os.path.join(args[0], ROSTER), lambda text: convoy_rows(text, allp[pick]))
    write_control(os.path.join(args[0], POPUP), lambda text: popup_width(text, allp[pick]))
    if t2 == t:
        print(f'theme layout already {pick}')
        return
    open(path, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t2.replace('\n', nl).encode('utf-8'))
    print(f'theme layout -> {pick}')


if __name__ == '__main__':
    main()
