"""Build an aligned navi preview from an existing UI.zip: SRC OUTPUT."""
import argparse
from pathlib import Path
import re
from functools import partial
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_minimap_vanilla_variants as minimap


def once(text, old, new, *, reverse=False):
    if reverse:
        old, new = new, old
    if text.count(old) != 1:
        raise ValueError(f'Expected one match: {old[:100]}')
    return text.replace(old, new, 1)


def section(text, start, end, edit):
    first = text.index(start)
    last = text.index(end, first + len(start))
    return text[:first] + edit(text[first:last]) + text[last:]


def align(text, width, *, reverse=False):
    swap = partial(once, reverse=reverse)
    if width == 176 and reverse:
        text = section(text, '<Grid x:Name="VCCC_Status"', '<Grid x:Name="VCCC_Comms"',
                       lambda block: snapshot_type(block, swap, '9', '6.4'))
        text = section(text, '<Grid x:Name="ChatButton"', '<Grid x:Name="QuickChatNotificationIcon"',
                       lambda block: snapshot_type(block, swap, '14.479', '10.296'))
        text = section(text, '<Style x:Key="A_Style_FZTextBlock_AutoScrollCommandItem"', '</Style>',
                       lambda block: snapshot_command(block, swap))
    # The GPS fill adds 7 per side, and the COMMS column is scaled by 0.6216.
    text = swap(text, 'Margin="14,29,0,0" Width="178"', f'Margin="14,29,0,0" Width="{width - 14}"')
    text = swap(text, '<ColumnDefinition Width="308.88"/>', f'<ColumnDefinition Width="{width / 0.6216:.3f}"/>')
    text = swap(text, '<Grid x:Name="VCCC_Options" Width="126"', f'<Grid x:Name="VCCC_Options" Width="{width}"')
    text = swap(text, 'VerticalAlignment="Top" Width="126" Margin="0"> <!-- navi v4.5:',
                f'VerticalAlignment="Top" Width="{width}" Margin="0"> <!-- navi v4.5:')
    text = swap(text, 'Width="126" Height="4" Margin="7,', f'Width="{width}" Height="4" Margin="7,')
    text = swap(text, 'Value="-133"/><LinearDoubleKeyFrame KeyTime="0:0:03.00"',
                f'Value="{61 - width}"/><LinearDoubleKeyFrame KeyTime="0:0:03.00"')
    text = swap(text, 'Text="GPS// SEARCHING"', 'Text="GPS: SYNC"')
    text = swap(text, 'Text="GPS// FOUND"', 'Text="GPS: FOUND"')
    text = section(text, '<Grid x:Name="ChatButton"', '<Grid x:Name="QuickChatNotificationIcon"', lambda block: compact_comms(block, swap))
    text = section(text, '<Style x:Key="A_Style_FZTextBlock_AutoScrollCommandItem"', '</Style>', lambda block: command_font(block, swap))
    text = swap(text, '<DockPanel Margin="19,5,0,5">', '<DockPanel Margin="16,0,0,0">')
    text = swap(text, 'Text="{Binding Command}"\n                                    HorizontalAlignment="Center"',
                'Text="{Binding Command}"\n                                    HorizontalAlignment="Left"')
    text = swap(text, '<Grid x:Name="VCCC_DistanceChip">', f'<Grid x:Name="VCCC_DistanceChip" Width="{width - 14}" Height="13">')
    text = swap(text, 'Style="{StaticResource A_Style_FZMaterial_Destination}" Width="14" Height="14" Margin="0,0,7,0"',
                'Style="{StaticResource A_Style_FZMaterial_Destination}" Width="10" Height="10" Margin="0,0,3,0"')
    text = swap(text, '<local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_Destination}"/>',
                '<local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_Destination}" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.24"/>')
    if width == 176 and not reverse:
        text = section(text, '<Grid x:Name="VCCC_Status"', '<Grid x:Name="VCCC_Comms"',
                       lambda block: snapshot_type(block, swap, '9', '6.4'))
        text = section(text, '<Grid x:Name="ChatButton"', '<Grid x:Name="QuickChatNotificationIcon"',
                       lambda block: snapshot_type(block, swap, '14.479', '10.296'))
        text = section(text, '<Style x:Key="A_Style_FZTextBlock_AutoScrollCommandItem"', '</Style>',
                       lambda block: snapshot_command(block, swap))
    # Route distance occupies the first option's slot, so tuck it away while a command page is open.
    return section(text, '<Style x:Key="A_Style_StackPanel_Destination"', '</Style>', lambda block: hide_open_distance(block, swap))


SNAPSHOT_ROWS = '<!-- build 564 HUD rows -->'
SNAPSHOT_TEXT = 'FontFamily="Horizon_C" CapHeight="6.4" TrackingAdjust="-0.02"'
GPS_ACTIVE = (
    f'<local:FZTextBlock Text="ACTIVE" {SNAPSHOT_TEXT} Color="#FFC9A6FF" '
    'HorizontalAlignment="Right" VerticalAlignment="Center" Effect="{StaticResource VCCC_Effect_TextEdge}"/>'
)


def reference_rows(text, width, *, reverse=False):
    """Match build 564's separate status and action rows on the current controls."""
    swap = partial(once, reverse=reverse)
    current_gps = 'FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.24"'

    def gps(block):
        block = swap(block, 'Color="#E6050508" Margin="-7,-5,-7,-5"', 'Color="#B8050508" Margin="-7,-5,-7,-5"')
        if reverse:
            block = block.replace(GPS_ACTIVE + SNAPSHOT_ROWS, '')
            return block.replace('Text="GPS//"', 'Text="GPS:"').replace(SNAPSHOT_TEXT, current_gps)
        block = block.replace('Text="GPS:"', 'Text="GPS//"').replace(current_gps, SNAPSHOT_TEXT)
        return re.sub(r'(<local:FZTextBlock Text="GPS//"[^\n]+?/>\s*(?:</Grid>\s*)?</StackPanel>)',
                      lambda m: m.group(1) + GPS_ACTIVE + SNAPSHOT_ROWS, block)

    def signal(block):
        block = swap(block, 'Margin="14,54,0,0" Width="178"', f'Margin="14,54,0,0" Width="{width - 14}"')
        block = swap(block, 'Color="#E6050508" Margin="-7,-5,-7,-5"', 'Color="#B8050508" Margin="-7,-5,-7,-5"')
        mapping = (('Text="COMMS:"', 'Text="SIGNAL//"'), ('Text="COMMS// OFF"', 'Text="SIGNAL// OFF"'),
                   ('Text="COMMS// SYNC"', 'Text="SIGNAL// SYNC"'), (current_gps, SNAPSHOT_TEXT))
        for old, new in mapping:
            block = block.replace(new, old) if reverse else block.replace(old, new)
        return block

    def button(block):
        block = snapshot_type(block, swap, '14.479', '10.296')
        block = swap(block, 'Text="COMMS:"', 'Text="COMMS"')
        block = swap(block, 'HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,11.3,0" IsHitTestVisible="False">',
                     'HorizontalAlignment="Left" VerticalAlignment="Center" Margin="6,0,0,0" IsHitTestVisible="False">')
        block = swap(block, '<!-- vibeLiNK navi v12: bullet -->',
                     '<!-- vibeLiNK navi v12: bullet; reserved key space -->')
        block = swap(block, 'Width="9.653" Height="9.653" Color="#FFFFFFFF"',
                     'Width="9.653" Height="9.653" Color="#00FFFFFF"')

        block = swap(block, 'Color="#E6050508"', 'Color="#B8050508"')
        block = swap(block, '<Grid Width="27" Height="13" VerticalAlignment="Center">',
                     '<Grid Width="27" Height="13" VerticalAlignment="Center" Visibility="Collapsed">')
        block = swap(block, '<local:FZTextBlock Text="5G"', '<local:FZTextBlock Visibility="Collapsed" Text="5G"')
        return swap(block, '<local:FZTextBlock Text="V" FontFamily="Horizon_A" CapHeight="12.927" TrackingAdjust="0.24"',
                    '<local:FZTextBlock Text="V" FontFamily="Horizon_C" CapHeight="9.193" TrackingAdjust="-0.02"')

    text = section(text, '<Grid x:Name="VCCC_Status"', '<Grid x:Name="VCCC_Comms"', gps)
    text = section(text, '<Grid x:Name="VCCC_Comms"', '<Decorator x:Name="VCCC_LinkComet"', signal)
    text = section(text, '<Grid x:Name="ChatButton"', '<Grid x:Name="QuickChatNotificationIcon"', button)
    text = section(text, '<Style x:Key="A_Style_FZTextBlock_AutoScrollCommandItem"', '</Style>',
                   lambda block: snapshot_command(block, swap))
    text = section(text, '<Style x:Key="A_Style_FZMaterial_CommandItem_Background"', '</Style>',
                   lambda block: swap(block, 'Value="#E6050508"', 'Value="#B8050508"'))
    text = section(text, '<Style x:Key="A_Style_FZMaterial_CommandItem_Outline"', '</Style>',
                   lambda block: swap(block, 'Value="#FFFFFFFF"/> <!-- picked row: the edge goes white -->',
                                      'Value="#FF000000"/> <!-- picked row keeps its black edge -->'))
    text = section(text, '<Style x:Key="A_Style_FZMaterial_StatusStroke_QuickChat"', '</Style>',
                   lambda block: swap(block, '<Style.Triggers>', '<Setter Property="Opacity" Value="0"/>\n                <Style.Triggers>'))
    return text


COMBINED_MARK = '<!-- GPS satellite and COMMS signal -->'


def combine_status_rows(text, *, reverse=False):
    swap = partial(once, reverse=reverse)
    active = GPS_ACTIVE + SNAPSHOT_ROWS
    hidden = active.replace('<local:FZTextBlock ', '<local:FZTextBlock Visibility="Collapsed" ')
    source, target = (hidden, active) if reverse else (active, hidden)
    text = text.replace(source, target)

    def button(block):
        block = swap(block, 'HorizontalAlignment="Left" VerticalAlignment="Center" Margin="6,0,0,0" IsHitTestVisible="False">',
                     'HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,11.3,0" IsHitTestVisible="False">' + COMBINED_MARK)
        block = swap(block, '<Grid Width="27" Height="13" VerticalAlignment="Center" Visibility="Collapsed">',
                     '<Grid Width="27" Height="13" VerticalAlignment="Center">')
        return swap(block, '<local:FZTextBlock Visibility="Collapsed" Text="5G" FontFamily="Horizon_A" CapHeight="12.927" TrackingAdjust="0.24"',
                    '<local:FZTextBlock Text="5G" FontFamily="Horizon_C" CapHeight="9.193" TrackingAdjust="-0.02"')

    return section(text, '<Grid x:Name="ChatButton"', '<Grid x:Name="QuickChatNotificationIcon"', button)


COMPACT_KEY_MARK = '<!-- build 581 key scale -->'


def polish_comms_indicators(text, *, reverse=False):
    swap = partial(once, reverse=reverse)

    def button(block):
        # Reserve the last slot for the game's prompt, as in build 581.
        block = swap(block, 'Margin="0,0,11.3,0" IsHitTestVisible="False">' + COMBINED_MARK,
                     'Margin="0,0,34.3,0" IsHitTestVisible="False">' + COMBINED_MARK)
        block = swap(block, '<Grid Width="15" Height="15" VerticalAlignment="Center" Margin="5,0,0,0">',
                     '<Grid Width="15" Height="15" VerticalAlignment="Center" Margin="5,0,0,0" Visibility="Collapsed">')
        block = swap(block, 'ScaleX="0.772" ScaleY="0.772"/></Grid.LayoutTransform> <!-- vibeLiNK navi v8: key twice the size -->',
                     'ScaleX="0.386" ScaleY="0.386"/></Grid.LayoutTransform> ' + COMPACT_KEY_MARK)
        block = swap(block, 'x:Name="ControllerButtonControl_QuickChat" Opacity="0"',
                     'x:Name="ControllerButtonControl_QuickChat"')

        # Use the bottom edge of the signal strip for both the bars and the 5G label.
        block = swap(block, 'Text="5G" FontFamily="Horizon_C" CapHeight="9.193" TrackingAdjust="-0.02" Color="#FF9B30FF" VerticalAlignment="Center" Margin="4,0,0,0"',
                     'Text="5G" FontFamily="Horizon_C" CapHeight="9.193" TrackingAdjust="-0.02" Color="#FF9B30FF" VerticalAlignment="Bottom" Height="13" Margin="4,0,0,-3"')
        return swap(block, 'ScaleX="1.12" ScaleY="1.12"', 'ScaleX="1" ScaleY="1"')

    return section(text, '<Grid x:Name="ChatButton"', '<Grid x:Name="QuickChatNotificationIcon"', button)


TIGHT_COMMS_MARK = '<!-- COMMS indicators inline with the label -->'
STATIC_SAT_MARK = '<!-- fixed GPS satellite -->'
GPS_SWEEP_MARK = '<!-- VML GPS satellite sweep -->'
GPS_SWEEP_END = '<!-- /VML GPS satellite sweep -->'
SIGNAL_BARS_MARK = '<!-- VML even signal bars -->'
COMMS_STATUS_END = '<!-- /VML COMMS status -->'
SNAPSHOT_TITLE_MARK = '<!-- VML build 581 wordmark -->'
SNAPSHOT_TITLE_END = '<!-- /VML build 581 wordmark -->'
STATUS_CYCLE_MARK = '<!-- VML synchronized status cycle -->'
STATUS_CYCLE_END = '<!-- /VML synchronized status cycle -->'
SIGNAL_COLORS = ('#FFFFFFFF', '#FFEDDFFF', '#FFD9B8FF', '#FFC38EFF', '#FFAD63F1')


def tighten_comms(text, *, reverse=False):
    swap = partial(once, reverse=reverse)

    def button(block):
        # Bring both right-hand elements into the label's horizontal stack.
        block = swap(block, '</StackPanel>\n<Grid HorizontalAlignment="Right" VerticalAlignment="Center" '
                     'Margin="0,0,34.3,0" IsHitTestVisible="False">' + COMBINED_MARK,
                     '<Grid HorizontalAlignment="Left" VerticalAlignment="Center" '
                     'Margin="8,0,0,0" IsHitTestVisible="False">' + COMBINED_MARK + TIGHT_COMMS_MARK)
        stroke = '<local:FZMaterial Style="{StaticResource A_Style_FZMaterial_StatusStroke_QuickChat}"'
        block = swap(block, stroke, '</StackPanel>' + TIGHT_COMMS_MARK + '\n                                    ' + stroke)
        block = swap(block, '<Grid VerticalAlignment="Center" HorizontalAlignment="Right" Margin="0,0,11.3,0">',
                     '<Grid VerticalAlignment="Center" HorizontalAlignment="Left" Margin="6,0,0,0">')
        block = swap(block, '<local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" '
                     'Width="9.653" Height="9.653" Color="#00FFFFFF"',
                     '<local:FZMaterial Style="{StaticResource VCCC_Style_Blink}" '
                     'Preset="{StaticResource VCCC_Preset_Square}" Width="9.653" Height="9.653" Color="#FFFFFFFF"')
        return block

    text = section(text, '<Grid x:Name="ChatButton"', '<Grid x:Name="QuickChatNotificationIcon"', button)

    def command(template):
        template = swap(template,
                        '<Viewbox DockPanel.Dock="Right" Width="13" Height="13" Stretch="Uniform" VerticalAlignment="Center" Margin="3,0,0,0">',
                        '<Viewbox DockPanel.Dock="Left" Width="6" Height="6" Stretch="Uniform" VerticalAlignment="Center" Margin="3,0,0,0" Opacity="0.6">')
        return swap(template, '<DockPanel Margin="16,0,0,0">', '<DockPanel Margin="7,0,0,0">')

    return section(text, '<DataTemplate x:Key="A_DataTemplate_SpeechItem">', '</DataTemplate>', command)


def steady_gps_satellite(text, *, reverse=False):
    swap = partial(once, reverse=reverse)

    def gps(block):
        block = swap(block, '<Grid Style="{StaticResource VCCC_Style_SatPan}" RenderTransformOrigin="0.5,0.5">',
                     '<Grid RenderTransformOrigin="0.5,0.5">' + STATIC_SAT_MARK)
        for frame in range(1, 5):
            start = f'<Grid Style="{{StaticResource VCCC_Style_SatLoop{frame}}}"'
            block = swap(block, start + '>', start + ' Visibility="Collapsed">')

        def upright(frame):
            frame = swap(frame, '<Grid Style="{StaticResource VCCC_Style_SatLoop0}">',
                         '<Grid>' + STATIC_SAT_MARK)
            old, new = ('#FFC9A6FF', '#FFF7F3FF') if reverse else ('#FFF7F3FF', '#FFC9A6FF')
            return frame.replace(f'Fill="{old}"', f'Fill="{new}"')

        a = '<Grid>' + STATIC_SAT_MARK if reverse else '<Grid Style="{StaticResource VCCC_Style_SatLoop0}">'
        return section(block, a, '<Grid Style="{StaticResource VCCC_Style_SatLoop1}"', upright)

    return section(text, '<Grid x:Name="VCCC_Status"', '<Grid x:Name="VCCC_Comms"', gps)


def keyframes(property_name, frames, target=None):
    keys = ''.join(
        f'<{kind}DoubleKeyFrame KeyTime="0:0:{time:05.2f}" Value="{value}"/>'
        for kind, time, value in frames
    )
    target_attr = f' Storyboard.TargetName="{target}"' if target else ''
    return (f'<DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="{property_name}"{target_attr}>'
            f'{keys}</DoubleAnimationUsingKeyFrames>')


def loaded_animation(*animations):
    return ('<Grid.Style><Style TargetType="{x:Type Grid}"><Style.Triggers>'
            '<EventTrigger RoutedEvent="FrameworkElement.Loaded"><local:BeginUIStoryboard>'
            '<local:UIStoryboard>' + ''.join(animations) + '</local:UIStoryboard>'
            '</local:BeginUIStoryboard></EventTrigger></Style.Triggers></Style></Grid.Style>')


def boot_status(text, cap_height, start, finish):
    appear = loaded_animation(
        keyframes('Opacity', [('Discrete', 0, 0), ('Discrete', start, 0), ('Linear', start + 0.22, 1),
                              ('Discrete', finish - 0.22, 1), ('Linear', finish, 0)]),
    )
    return ('<Grid HorizontalAlignment="Center" VerticalAlignment="Center" IsHitTestVisible="False" Opacity="0">'
            + appear +
            f'<local:FZTextBlock Text="{text}" FontFamily="Horizon_C" CapHeight="{cap_height}" TrackingAdjust="-0.02" '
            'Color="#FFE4D3FA" VerticalAlignment="Center" Effect="{StaticResource VCCC_Effect_TextEdge}"/></Grid>')


def gps_sweep_markup():
    # The same silhouette is traced from the supplied sprite's alpha.
    path = ' '.join(Path(__file__).with_name('gps_satellite.path').read_text(encoding='ascii').split())
    frames = []
    for index, color in enumerate((*SIGNAL_COLORS[:3], SIGNAL_COLORS[-1]), 1):
        frames.append(f'<Viewbox x:Name="VmlSatellite{index}" Opacity="{int(index == 4)}" Width="19" Height="19">'
                      f'<Path Data="{path}" Fill="{color}" Width="10" Height="10" Stretch="None"/></Viewbox>')
    return (GPS_SWEEP_MARK + '\n' + boot_status('Searching', '6.4', 2.75, 5.4) +
            '<Grid Width="74" Height="21" Margin="0,0,5,0" HorizontalAlignment="Right" '
            'VerticalAlignment="Center" IsHitTestVisible="False">'
            '<Grid x:Name="VmlSatelliteTravel" Width="21" Height="21" HorizontalAlignment="Right" Margin="0,0,3,0">'
            '<Grid.RenderTransform><TranslateTransform/></Grid.RenderTransform>'
            '<Grid x:Name="VmlSatelliteTilt" RenderTransformOrigin="0.5,0.5">'
            '<Grid.RenderTransform><TransformGroup><TranslateTransform/><RotateTransform/></TransformGroup></Grid.RenderTransform>'
            + ''.join(frames) + '</Grid></Grid></Grid>\n' + GPS_SWEEP_END + '\n')


def synchronized_status_markup():
    # The GPS frames and signal indicators share one clock, including the full-strength hold.
    opacity = {
        'VmlSatellite1': [(0, 1), (1.05, 1), (1.6, 0), (7.5, 0), (8, 1)],
        'VmlSatellite2': [(0, 0), (1.05, 0), (1.6, 1), (2.75, 1), (3.3, 0), (8, 0)],
        'VmlSatellite3': [(0, 0), (2.75, 0), (3.3, 1), (4.75, 1), (5.3, 0), (8, 0)],
        'VmlSatellite4': [(0, 0), (4.75, 0), (5.3, 1), (6.7, 1), (7.4, 0), (8, 0)],
        'VmlSignal4': [(0, 1), (2.75, 1), (3.15, 0), (4, 0), (4.75, 1), (8, 1)],
        'VmlSignal5': [(0, 1), (1.8, 1), (2.2, 0), (4.6, 0), (5.3, 1), (8, 1)],
        'VmlSignalText': [(0, 1), (1.8, 1), (2.2, 0.66), (4.6, 0.66), (5.3, 1), (8, 1)],
    }
    animations = [keyframes('Opacity', [('Linear', time, value) for time, value in keys], name)
                  for name, keys in opacity.items()]
    animations.extend((
        keyframes('(UIElement.RenderTransform).(TranslateTransform.X)',
                  [('Discrete', 0, -48), ('Linear', 5.3, 0), ('Linear', 7.4, 0),
                   ('Discrete', 7.5, -48), ('Linear', 8, -48)], 'VmlSatelliteTravel'),
        keyframes('(UIElement.RenderTransform).(TransformGroup.Children)[1].(RotateTransform.Angle)',
                  [('Linear', 0, -14), ('Linear', 4.2, 12), ('Linear', 6.7, 12),
                   ('Linear', 7.5, -14), ('Linear', 8, -14)], 'VmlSatelliteTilt'),
    ))
    return (STATUS_CYCLE_MARK + '<FrameworkElement.Triggers><EventTrigger RoutedEvent="FrameworkElement.Loaded">'
            '<local:BeginUIStoryboard><local:UIStoryboard RepeatBehavior="Forever" Duration="0:0:08.00">'
            + ''.join(animations) + '</local:UIStoryboard></local:BeginUIStoryboard></EventTrigger>'
            '</FrameworkElement.Triggers>' + STATUS_CYCLE_END)


def replace_gps_satellite(text, *, reverse=False):
    flash = ('<Grid HorizontalAlignment="Right" VerticalAlignment="Center" '
             'Style="{StaticResource VCCC_Style_SatFlash}"> <!-- sat orbit:')
    found = '<Grid HorizontalAlignment="Right" Width="38" VerticalAlignment="Center">'
    hidden = ' Visibility="Collapsed"'

    def gps(block):
        # Hide the old connection-state artwork too so it can't share the new icon's slot.
        hidden_flash = flash.replace('> <!-- sat orbit:', hidden + '> <!-- sat orbit:')
        old, new = (hidden_flash, flash) if reverse else (flash, hidden_flash)
        if block.count(old) != 3:
            raise ValueError('Expected three connection-state GPS satellite decorations')
        block = block.replace(old, new)
        block = section(block, '<Grid Style="{StaticResource VCCC_Style_SeqGpsFound}">',
                        '<Grid Style="{StaticResource VCCC_Style_SeqGpsActive}">',
                        lambda state: once(state, found, found[:-1] + hidden + '>', reverse=reverse))
        if reverse:
            first = block.index(GPS_SWEEP_MARK)
            last = block.index(GPS_SWEEP_END, first) + len(GPS_SWEEP_END) + 1
            return block[:first] + block[last:]
        anchor = '<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Width="15" Height="15" Margin="0,0,-1,5"'
        return once(block, anchor, gps_sweep_markup() + anchor)

    return section(text, '<Grid x:Name="VCCC_Status"', '<Grid x:Name="VCCC_Comms"', gps)


def uniform_signal_bars(text, *, reverse=False):
    def bars(block):
        for index, (height, color) in enumerate(zip((4, 6, 8, 11, 13), SIGNAL_COLORS)):
            position = f'Margin="{index * 6},0,0,0"'
            style = 'Style="{StaticResource VCCC_Style_Bar5}" ' if index == 4 else ''
            comment = ' <!-- vibeLiNK navi v16: bar five -->' if index == 4 else ''
            old = (f'<local:FZMaterial {style}HorizontalAlignment="Left" VerticalAlignment="Bottom" '
                   f'Width="3" Height="{height}" {position} Color="#FF9B30FF"/>{comment}')
            new = compact_signal_bar(index, color)
            block = once(block, old, new + (SIGNAL_BARS_MARK if index == 0 else ''), reverse=reverse)
        label = 'Text="5G" FontFamily="Horizon_C"'
        block = once(block,
                     f'{label} CapHeight="9.193" TrackingAdjust="-0.02" Color="#FF9B30FF" VerticalAlignment="Bottom" Height="13" Margin="4,0,0,-3"',
                     f'{label} CapHeight="6.4" TrackingAdjust="-0.02" Color="{SIGNAL_COLORS[-1]}" VerticalAlignment="Center" Margin="4,0,0,0"',
                     reverse=reverse)
        block = once(block, '<Grid Width="27" Height="13" VerticalAlignment="Center">',
                     '<Grid Width="16" Height="13" VerticalAlignment="Center">', reverse=reverse)
        return place_comms_status(block, reverse=reverse)

    return section(text, '<Grid x:Name="ChatButton"', '<Grid x:Name="QuickChatNotificationIcon"', bars)


def compact_signal_bar(index, color):
    return ('<local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Center" '
            f'Width="2" Height="5" Margin="{index * 3.5:g},0,0,0" Color="{color}"/>')


def undo_fitted_caption(block):
    # Revision 20 wrapped the caption and signal in a shared column grid.
    columns = ('<Grid><!-- VML COMMS columns --><Grid.ColumnDefinitions>'
               '<ColumnDefinition Width="Auto"/><ColumnDefinition Width="*"/><ColumnDefinition Width="Auto"/>'
               '</Grid.ColumnDefinitions>')
    if columns not in block:
        return block
    body = once(block, columns, '')
    signal = '<Grid HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,28,0" IsHitTestVisible="False">' + COMBINED_MARK
    body = once(body, signal.replace('<Grid ', '<Grid Grid.Column="2" ').replace('0,0,28,0', '0,0,14,0'), signal)
    caption = boot_status('Connecting', '8', 3.08, 5.2)
    fitted = ('<Viewbox Grid.Column="1" Margin="5,0" VerticalAlignment="Center" Stretch="Uniform" '
              'StretchDirection="DownOnly">' + caption + '</Viewbox></Grid>')
    return once(body, fitted, '')


def status_controls(text, *, reverse=False):
    """Refresh the shared Classic status rows, accepting archives baked by the previous version."""
    swap = partial(once, reverse=reverse)
    square = ('<local:FZMaterial Style="{StaticResource VCCC_Style_Blink}" Preset="{StaticResource VCCC_Preset_Square}" '
              'Width="9.653" Height="9.653" Color="#FFFFFFFF" VerticalAlignment="Center" Margin="0,0,11.261,0"/>'
              ' <!-- vibeLiNK navi v12: bullet; reserved key space -->')
    key_start = '<Grid VerticalAlignment="Center" HorizontalAlignment="Left" Margin="4,0,0,0">'
    new_key_start = ('<Grid VerticalAlignment="Center" HorizontalAlignment="Left" Width="25" Height="25" '
                     'Margin="0,0,11.261,0">')
    left_end = '</StackPanel>' + TIGHT_COMMS_MARK
    key_end = '<!-- /VML leading COMMS prompt -->'

    def button(block):
        # Keep the game's current input glyph and command binding, including controller prompts.
        if reverse:
            block = undo_fitted_caption(block)
            start = block.index(new_key_start)
            end = block.index(key_end, start)
            prompt = block[start:end].replace(new_key_start, key_start, 1)
            block = block[:start] + square + block[end + len(key_end):]
            block = once(block, left_end, prompt + left_end)
        else:
            start = block.index(key_start)
            end = block.index(left_end, start)
            prompt = block[start:end].replace(key_start, new_key_start, 1)
            block = once(block[:start] + block[end:], square, prompt + key_end)
        block = swap(block, 'Text="COMMS" FontFamily="Horizon_C"', 'Text="COMMS//" FontFamily="Horizon_C"')
        inset = 28 if reverse and 'Margin="0,0,28,0" IsHitTestVisible="False">' + COMBINED_MARK in block else 14
        block = swap(block, 'Margin="0,0,18.5,0" IsHitTestVisible="False">' + COMBINED_MARK,
                     f'Margin="0,0,{inset},0" IsHitTestVisible="False">' + COMBINED_MARK)
        # Revision 13 and earlier used a 40-unit signal strip. Undo either shape on reload.
        legacy = reverse and '<Grid Width="40" Height="15" VerticalAlignment="Center">' in block
        strip_width, bar_width, bar_height, step = (40, 5, 8, 8) if legacy else (51, 6, 10, 11)
        block = swap(block, '<Grid Width="16" Height="13" VerticalAlignment="Center">',
                     f'<Grid Width="{strip_width}" Height="15" VerticalAlignment="Center">')
        for index, color in enumerate(SIGNAL_COLORS):
            name = f' x:Name="VmlSignal{index + 1}"' if index >= 3 else ''
            thin_bar = compact_signal_bar(index, color)
            old_bar = (f'<local:FZMaterial{name} HorizontalAlignment="Left" VerticalAlignment="Center" '
                       f'Width="{bar_width}" Height="{bar_height}" Margin="{index * step},0,0,0" Color="{color}"/>')
            signal_bar = (f'<local:FZMaterial{name} HorizontalAlignment="Left" VerticalAlignment="Bottom" '
                          f'Width="6" Height="{3 + index * 3}" Margin="{index * step},0,0,0" Color="{color}"/>')
            block = swap(block, thin_bar, old_bar if reverse and old_bar in block else signal_bar)
        block = swap(block, '<local:FZTextBlock Text="5G" FontFamily="Horizon_C" CapHeight="6.4"',
                     '<local:FZTextBlock x:Name="VmlSignalText" Text="5G" FontFamily="Horizon_C" CapHeight="10.296"')
        return block

    text = section(text, '<Grid x:Name="ChatButton"', '<Grid x:Name="QuickChatNotificationIcon"', button)
    destination = '<local:FZTextBlock Style="{StaticResource A_Style_FZTextBlock_Destination}" '
    text = swap(text, destination + 'FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.24"/>',
                destination + SNAPSHOT_TEXT + '/>')
    text = swap(text, 'Style="{StaticResource A_Style_FZMaterial_Destination}" Width="10" Height="10" Margin="0,0,3,0"',
                'Style="{StaticResource A_Style_FZMaterial_Destination}" Width="6" Height="6" Margin="0,0,7,0"')
    if reverse:
        start = text.index(STATUS_CYCLE_MARK)
        end = text.index(STATUS_CYCLE_END, start) + len(STATUS_CYCLE_END)
        return text[:start] + text[end:]
    anchor = '<Grid.RenderTransform>'
    return section(text, '<Grid x:Name="VCCC_Stack"', '<Grid x:Name="VCCC_Status"',
                   lambda block: once(block, anchor, synchronized_status_markup() + anchor))


def place_comms_status(block, *, reverse=False):
    # The key identifies the COMMS action; the small bars and 5G share the GPS status edge.
    inline_status = ('<Grid HorizontalAlignment="Left" VerticalAlignment="Center" '
                     'Margin="8,0,0,0" IsHitTestVisible="False">' + COMBINED_MARK + TIGHT_COMMS_MARK)
    right_status = inline_status.replace('Alignment="Left"', 'Alignment="Right"').replace('8,0,0,0', '0,0,18.5,0')
    key = '<Grid VerticalAlignment="Center" HorizontalAlignment="Left" Margin="6,0,0,0">'
    compact_key = key.replace('6,0,0,0', '4,0,0,0')
    end_of_left = '</StackPanel>' + TIGHT_COMMS_MARK
    if reverse:
        start = block.index(right_status)
        end = block.index(COMMS_STATUS_END, start)
        status = block[start:end].replace(boot_status('Connecting', '8', 3.08, 5.2), '').replace(right_status, inline_status, 1)
        block = block[:start] + block[end + len(COMMS_STATUS_END):]
        return once(block, compact_key, status + key)
    start = block.index(inline_status)
    end = block.index(key, start)
    status = block[start:end].replace(inline_status, right_status, 1)
    block = block[:start] + compact_key + block[end + len(key):]
    return once(block, end_of_left, end_of_left + status + COMMS_STATUS_END)


def inline_build_tag(block, title, *, reverse=False):
    # Keep the named version node so the boot screen binding and build stamping still work.
    tag = re.search(r'<local:FZTextBlock x:Name="VCCC_BrandText" [^>]+/>', block).group()
    home = '<!-- VML inline build tag source -->'
    travel = keyframes('(UIElement.RenderTransform).(TranslateTransform.X)',
                       [('Discrete', 0, -14), ('Linear', 1.2, 65), ('Discrete', 8, 65)])
    glint = ('<Grid ClipToBounds="True" VerticalAlignment="Bottom" Height="1" IsHitTestVisible="False">'
             '<Grid Width="14" Height="1" HorizontalAlignment="Left">'
             '<FrameworkElement.Triggers><EventTrigger RoutedEvent="FrameworkElement.Loaded">'
             '<local:BeginUIStoryboard><local:UIStoryboard RepeatBehavior="Forever" Duration="0:0:08">'
             + travel + '</local:UIStoryboard></local:BeginUIStoryboard></EventTrigger></FrameworkElement.Triggers>'
             '<Grid.RenderTransform><TranslateTransform X="-14"/></Grid.RenderTransform>'
             '<Grid.OpacityMask><LinearGradientBrush StartPoint="0,0.5" EndPoint="1,0.5">'
             '<GradientStop Color="#00FFFFFF" Offset="0"/><GradientStop Color="#FFFFFFFF" Offset="0.86"/>'
             '<GradientStop Color="#00FFFFFF" Offset="1"/></LinearGradientBrush></Grid.OpacityMask>'
             '<local:FZMaterial Color="#A0EBDFFF"/></Grid></Grid>')
    lit = once(title, '</Grid>' + SNAPSHOT_TITLE_END, glint + '</Grid>' + SNAPSHOT_TITLE_END)
    pair = ('<StackPanel Orientation="Horizontal" HorizontalAlignment="Left">' + lit
            + '<Grid VerticalAlignment="Bottom" Margin="5,0,0,1">' + tag + '</Grid></StackPanel>')
    if reverse:
        return once(once(block, pair, title), home, tag)
    return once(once(block, tag, home), title, pair)


def snapshot_wordmark(text, *, reverse=False):
    swap = partial(once, reverse=reverse)
    old_title = '<Grid HorizontalAlignment="Left"> <!-- navi v7: wide and short -->'
    title_type = 'Text="VIBELINK//" FontFamily="Horizon_C" CapHeight="7.68" TrackingAdjust="-0.02"'
    # Build 581's wide native typeface, with its softly tinted right edge.
    title = (SNAPSHOT_TITLE_MARK + '<Grid HorizontalAlignment="Left">'
             '<Grid.LayoutTransform><ScaleTransform ScaleX="1.5" ScaleY="1"/></Grid.LayoutTransform>'
             f'<local:FZTextBlock {title_type} Color="#FFFFFFFF" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>'
             '<Grid IsHitTestVisible="False"><Grid.OpacityMask>'
             '<LinearGradientBrush StartPoint="0,0.5" EndPoint="1,0.5">'
             '<GradientStop Color="#00FFFFFF" Offset="0.1"/><GradientStop Color="#FFFFFFFF" Offset="1"/>'
             '</LinearGradientBrush></Grid.OpacityMask>'
             f'<local:FZTextBlock {title_type} Color="#FFA66BFF"/>'
             '</Grid></Grid>' + SNAPSHOT_TITLE_END)

    def header(block):
        # The strip follows the same outer edges as the GPS row (including its overhanging fill).
        width = current_row_width(text)
        label_size = 'Width="222.6" Tag="vibeLiNK type pass 1"'
        row_size = f'Width="{width}" Tag="vibeLiNK type pass 1"'
        backdrop = ('<!-- VML aligned header strip -->'
                    '<local:FZMaterial Preset="{StaticResource VCCC_Preset_Square}" '
                    'Color="#BA050508" IsHitTestVisible="False"/>')
        panel = '<StackPanel Orientation="Horizontal" HorizontalAlignment="Left">' + SNAPSHOT_TITLE_MARK
        old_wrap = '<Grid VerticalAlignment="Bottom" Margin="5,0,0,1">'
        aligned_wrap = '<Grid Margin="5,0,0,0">'
        old_ink = 'CapHeight="5.76" TrackingAdjust="-0.02" Color="#B3FFFFFF" VerticalAlignment="Bottom"'
        aligned_ink = 'CapHeight="6.8" TrackingAdjust="0" Color="#FFFFFFFF" VerticalAlignment="Center"'
        if reverse and backdrop in block:
            block = once(block, backdrop + panel, panel)
            block = once(block, row_size, label_size)
            block = once(block, aligned_wrap + '<local:FZTextBlock x:Name="VCCC_BrandText"',
                         old_wrap + '<local:FZTextBlock x:Name="VCCC_BrandText"')
            block = once(block, aligned_ink, old_ink)
        if reverse and '<!-- VML inline build tag source -->' in block:
            block = inline_build_tag(block, title, reverse=True)
        block = swap(block, old_title, title + old_title.replace('Left">', 'Left" Visibility="Collapsed">'))
        block = swap(block, '<Grid HorizontalAlignment="Left" Margin="83,-16.8,0,0" RenderTransformOrigin="0,1">',
                     '<Grid HorizontalAlignment="Right" Margin="0,-13.8,0,0" RenderTransformOrigin="0,1">')
        online = '<Grid Style="{StaticResource VCCC_Style_TitleOnline}" HorizontalAlignment="Left"'
        block = swap(block, online, online + ' Visibility="Collapsed"')
        brand_style = 'x:Name="VCCC_BrandText" Style="{StaticResource VCCC_Style_BrandShow}" Text='
        block = swap(block, brand_style, 'x:Name="VCCC_BrandText" Text=')
        block = swap(block, 'FontFamily="Horizon_A" CapHeight="5.5" TrackingAdjust="0.04" Color="#FFFFFFFF"',
                     'FontFamily="Horizon_C" CapHeight="5.76" TrackingAdjust="-0.02" Color="#B3FFFFFF"')
        if reverse:
            return block
        block = inline_build_tag(block, title)
        block = once(block, label_size, row_size)
        block = once(block, panel, backdrop + panel)
        block = once(block, old_wrap + '<local:FZTextBlock x:Name="VCCC_BrandText"',
                     aligned_wrap + '<local:FZTextBlock x:Name="VCCC_BrandText"')
        return once(block, old_ink, aligned_ink)

    return section(text, 'x:Name="VCCC_Label"', '<!-- VCCC 29: the rising sparks are back -->', header)


def snapshot_type(text, swap, old_cap, new_cap):
    old = f'FontFamily="Horizon_A" CapHeight="{old_cap}" TrackingAdjust="0.24"'
    new = f'FontFamily="Horizon_C" CapHeight="{new_cap}" TrackingAdjust="-0.02"'
    if old_cap == '9':
        source, target = (new, old) if swap.keywords['reverse'] else (old, new)
        if source not in text:
            raise ValueError('GPS typography missing')
        return text.replace(source, target)
    return swap(text,
        f'FontFamily="Horizon_A" Color="#FFFFFFFF" TrackingAdjust="0.24" CapHeight="{old_cap}"',
        f'FontFamily="Horizon_C" Color="#FFFFFFFF" TrackingAdjust="-0.02" CapHeight="{new_cap}"')


def snapshot_command(text, swap):
    text = swap(text, 'Property="FontFamily" Value="Horizon_A"', 'Property="FontFamily" Value="Horizon_C"')
    text = swap(text, 'Property="CapHeight" Value="9"', 'Property="CapHeight" Value="6.4"')
    return swap(text, 'Property="TrackingAdjust" Value="0.24"', 'Property="TrackingAdjust" Value="-0.02"')


def compact_comms(text, swap):
    text = swap(text, 'Margin="0,0,1,0"', 'Margin="0"')
    text = swap(text, '<Grid.LayoutTransform><ScaleTransform ScaleX="1.6088" ScaleY="1.6088"/></Grid.LayoutTransform>',
                '<Grid.LayoutTransform><ScaleTransform ScaleX="1.12" ScaleY="1.12"/></Grid.LayoutTransform>')
    text = swap(text, 'Text="5G" FontFamily="Horizon_C" CapHeight="11" TrackingAdjust="-0.02"',
                'Text="5G" FontFamily="Horizon_A" CapHeight="12.927" TrackingAdjust="0.24"')
    return swap(text, 'Text="V" FontFamily="Horizon_C" CapHeight="8" TrackingAdjust="0"',
                'Text="V" FontFamily="Horizon_A" CapHeight="12.927" TrackingAdjust="0.24"')


def command_font(text, swap):
    text = swap(text, 'Property="FontFamily" Value="Horizon_C"', 'Property="FontFamily" Value="Horizon_A"')
    text = swap(text, 'Property="CapHeight" Value="7.68"', 'Property="CapHeight" Value="9"')
    return swap(text, 'Property="TrackingAdjust" Value="-0.02"', 'Property="TrackingAdjust" Value="0.24"')


def hide_open_distance(text, swap):
    condition = '<Condition Binding="{Binding DestinationDistance, Converter={StaticResource A_StringVisConverter}}" Value="{x:Static Visibility.Visible}"/>'
    text = swap(text, condition, condition + '\n                            <Condition Binding="{Binding HasPage}" Value="False"/>')
    return swap(text, '                </Style.Triggers>',
                '                    <DataTrigger Binding="{Binding HasPage}" Value="True">\n'
                '                        <Setter Property="Visibility" Value="Collapsed"/>\n'
                '                    </DataTrigger>\n                </Style.Triggers>')


def set_width(text, width):
    current = current_row_width(text)
    if current == width:
        return text
    if current is not None:
        text = align(text, current, reverse=True)
    return align(text, width) if width is not None else text


def current_row_width(text):
    match = re.search(r'<Grid x:Name="VCCC_Options" Width="(126|152|176)" Height="151"', text)
    if not match:
        raise ValueError('Compact navi: command panel width not found')
    return int(match.group(1)) if match.group(1) != '126' else (
        126 if 'Text="GPS: SYNC"' in text else None
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--width', type=int, choices=(126, 152, 176), default=126)
    args = parser.parse_args()
    if args.source.resolve() == args.destination.resolve():
        parser.error('Use a separate output ZIP for comparison.')
    with zipfile.ZipFile(args.source) as archive:
        def edit(text):
            newline = '\r\n' if '\r\n' in text else '\n'
            return align(text.replace('\r\n', '\n'), args.width).replace('\n', newline)

        data = minimap.edit(archive, minimap.HUD, edit)
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    minimap.repack(args.source, args.destination, {minimap.HUD: data})


if __name__ == '__main__':
    main()
