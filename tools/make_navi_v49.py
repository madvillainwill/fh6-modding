"""v4.9: the top-left navi stack gets bigger and the connect sequence gets real beats. Runs on the staged VCCC-Minimap
UI.zip (or a zip passed in) and keeps whatever per-PC bakes are in it. Refuses to run twice.

HUDAnnaControl.xaml
- Whole stack (tag + version, GPS, COMMS, LINK row, LINK/CHAT options, distance chip) 1.25x from its top-left
  corner (7,6), in one wrapper with a render transform, so layout and the map column width don't move. The NOW
  ENTERING strip and the region name shift right to keep their 7-unit gap to the bigger chips.
- ViBELiNK stands upright (no italic skew), its underline is half as thick and a short bright streak runs along it.
- LINK/CHAT options open in LINK's own slot (2 under COMMS, same as GPS -> COMMS) and fade in while LINK fades
  out. Rows: grey -> violet (the satellite's A66BFF).
- Chips read GPS: ACTiVE / COMMS: ACTiVE.
- After a car change the chips play a connect sequence during the 13.2 s hold: GPS SIGNAL OFFLINE (slow red
  flash) -> CONNECTiNG... (yellow satellite) -> GPS SIGNAL FOUND (violet) -> GPS: ACTiVE; COMMS runs the same
  beats on its own clock (~1.3 s later, different lengths, yellow 5G while it's down).
- The moment the car moves, the boot screen, the sequence and the hold all seek to their end (online).
- Boot + sequence play on car change only (Binding.TargetUpdated on B/C); the Loaded triggers are gone, since the
  game reloads the HUD on every unpause. The idle SIGNAL RECALIBRATING screen is untouched.

python -I tools/make_navi_v49.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'navi v4.9'

STILL = '{Binding (local:BindingProxy.A), RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}}'
ANC = 'RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}, NotifyOnTargetUpdated=True'
RED, YELLOW, VIOLET, LILAC, WHITE = '#FFFF2A2A', '#FFFFC83D', '#FFA66BFF', '#FFC9A6FF', '#FFFFFFFF'
SCALE = 1.25
ORIGIN = (7, 6)            # stack's top-left: chip boxes' left edge, tag chase box top
STRIP_LEFT = 269           # 7 + (211 - 7) * 1.25 = bigger chips' right edge, + the old 7 gap
BOOT_STYLES = ('VCCC_Style_BootClub', 'VCCC_Style_BootText', 'VCCC_Style_RecalHold', 'VCCC_Style_RecalHoldInv',
               'VCCC_Style_BootScreen', 'VCCC_Style_BootSearching', 'VCCC_Style_BootFound', 'VCCC_Style_BootBar')

# connect sequence: (style, [(time, opacity, Discrete|Linear)])
def flash(t0, t1, period, low):
    k, t, hi = [(0, 1, 'D')], 0, True
    while t + period / 2 < t1 - 0.3:
        t = round(t + period / 2, 2)
        hi = not hi
        k.append((t, 1 if hi else low, 'L'))
    return k + [(t1, 0, 'D')]


def pulse(t0, t1, period, low):
    k, t, hi = [(0, 0, 'D'), (t0, 1, 'D')], t0, True
    while t + period / 2 < t1 - 0.2:
        t = round(t + period / 2, 2)
        hi = not hi
        k.append((t, 1 if hi else low, 'L'))
    return k + [(t1, 0, 'D')]


SEQ = {
    'VCCC_Style_SeqGpsOff': flash(0, 4.0, 1.2, 0.25),
    'VCCC_Style_SeqGpsConn': pulse(4.0, 8.0, 0.8, 0.45),
    'VCCC_Style_SeqGpsFound': [(0, 0, 'D'), (8.0, 1, 'D'), (8.08, 0.3, 'D'), (8.16, 1, 'D'), (10.0, 0, 'D')],
    'VCCC_Style_SeqGpsActive': [(0, 0, 'D'), (10.0, 1, 'D')],
    'VCCC_Style_SeqCommsOff': flash(0, 5.3, 1.5, 0.25),
    'VCCC_Style_SeqCommsConn': pulse(5.3, 9.9, 0.9, 0.45),
    'VCCC_Style_SeqCommsUp': [(0, 0, 'D'), (9.9, 1, 'D'), (9.98, 0.3, 'D'), (10.06, 1, 'D'), (11.6, 0, 'D')],
    'VCCC_Style_SeqCommsActive': [(0, 0, 'D'), (11.6, 1, 'D')],
}


def close_tag(t, start, tag):
    depth = 0
    for m in re.finditer(r'<' + tag + r'(?=[\s/>])[^>]*?(/?)>|</' + tag + r'>', t[start:]):
        if m.group(0).startswith('</'):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(1):
            depth += 1
    raise SystemExit(f'unclosed {tag}')


def once(t, a, b, what):
    if t.count(a) != 1:
        raise SystemExit(f'{what}: found {t.count(a)}')
    return t.replace(a, b)


def line_start(t, i):
    return t.rindex('\n', 0, i) + 1


def indent(block, n):
    return '\n'.join((' ' * n + ln) if ln.strip() else ln for ln in block.split('\n'))


def kt(s):
    return f'0:0:{s:05.2f}'


def seek_trigger(name, I):
    return (f'{I}    <DataTrigger Binding="{STILL}" Value="False"> <!-- {MARK}: moving = straight to the end, online -->\n'
            f'{I}        <DataTrigger.EnterActions>\n'
            f'{I}            <SeekStoryboard BeginStoryboardName="{name}" Offset="0:0:30" Origin="{{x:Static TimeSeekOrigin.BeginTime}}"/>\n'
            f'{I}        </DataTrigger.EnterActions>\n'
            f'{I}    </DataTrigger>\n')


def seq_style(key, keys, I):
    frames = ''.join(f'{I}                    <{"Discrete" if m == "D" else "Linear"}DoubleKeyFrame KeyTime="{kt(s)}" Value="{v:g}"/>\n'
                     for s, v, m in keys)
    return (f'{I}<Style x:Key="{key}" TargetType="{{x:Type Grid}}">\n'
            f'{I}    <Setter Property="Opacity" Value="0"/>\n'
            f'{I}    <Setter Property="local:BindingProxy.B" Value="{{Binding (local:BindingProxy.B), {ANC}}}"/>\n'
            f'{I}    <Setter Property="local:BindingProxy.C" Value="{{Binding (local:BindingProxy.C), {ANC}}}"/>\n'
            f'{I}    <Style.Triggers>\n'
            f'{I}        <EventTrigger RoutedEvent="Binding.TargetUpdated">\n'
            f'{I}            <local:BeginUIStoryboard x:Name="{key}_Car">\n'
            f'{I}                <local:UIStoryboard>\n'
            f'{I}                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n'
            f'{frames}'
            f'{I}                </DoubleAnimationUsingKeyFrames>\n'
            f'{I}                </local:UIStoryboard>\n'
            f'{I}            </local:BeginUIStoryboard>\n'
            f'{I}        </EventTrigger>\n'
            + seek_trigger(f'{key}_Car', I + '    ') +
            f'{I}    </Style.Triggers>\n'
            f'{I}</Style>\n')


def line_chase_style(I):
    # same moves as the tag chase, one streak along the underline
    return (f'{I}<!-- {MARK}: a short streak runs along the ViBELiNK underline -->\n'
            f'{I}<Style x:Key="VCCC_Style_TagLineChase" TargetType="{{x:Type Grid}}">\n'
            f'{I}    <Setter Property="IsHitTestVisible" Value="False"/>\n'
            f'{I}    <Setter Property="Opacity" Value="0"/>\n'
            f'{I}    <Setter Property="RenderTransform"><Setter.Value><TranslateTransform/></Setter.Value></Setter>\n'
            f'{I}    <Style.Triggers>\n'
            f'{I}        <EventTrigger RoutedEvent="FrameworkElement.Loaded">\n'
            f'{I}            <local:BeginUIStoryboard>\n'
            f'{I}                <local:UIStoryboard RepeatBehavior="Forever">\n'
            f'{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.X)">\n'
            f'{I}                        <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="-24"/>\n'
            f'{I}                        <DiscreteDoubleKeyFrame KeyTime="0:0:00.05" Value="-24"/>\n'
            f'{I}                        <LinearDoubleKeyFrame KeyTime="0:0:01.10" Value="110"/>\n'
            f'{I}                        <DiscreteDoubleKeyFrame KeyTime="0:0:03.00" Value="110"/>\n'
            f'{I}                    </DoubleAnimationUsingKeyFrames>\n'
            f'{I}                    <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity">\n'
            f'{I}                        <DiscreteDoubleKeyFrame KeyTime="0:0:00.00" Value="0"/>\n'
            f'{I}                        <DiscreteDoubleKeyFrame KeyTime="0:0:00.05" Value="1"/>\n'
            f'{I}                        <DiscreteDoubleKeyFrame KeyTime="0:0:01.10" Value="0"/>\n'
            f'{I}                        <DiscreteDoubleKeyFrame KeyTime="0:0:03.00" Value="0"/>\n'
            f'{I}                    </DoubleAnimationUsingKeyFrames>\n'
            f'{I}                </local:UIStoryboard>\n'
            f'{I}            </local:BeginUIStoryboard>\n'
            f'{I}        </EventTrigger>\n'
            f'{I}    </Style.Triggers>\n'
            f'{I}</Style>\n')


# ---- chip pieces
def chip_line(dot, blink, text, colour):
    st = 'Style="{StaticResource VCCC_Style_Blink}" ' if blink else ''
    return ('<StackPanel Orientation="Horizontal" VerticalAlignment="Center">\n'
            f'    <local:FZMaterial {st}Preset="{{StaticResource VCCC_Preset_Square}}" Width="6" Height="6" Color="{dot}" VerticalAlignment="Center"/>\n'
            f'    <local:FZTextBlock Text="{text}" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.24" Color="{colour}" HorizontalAlignment="Left" '
            'VerticalAlignment="Center" Effect="{StaticResource VCCC_Effect_TextEdge}" Margin="7,0,0,0"/>\n'
            '</StackPanel>')


def satellite(preset):
    parts = [('Left', 'Center', 5, 5, ''), ('Left', 'Center', 2, 1, ' Margin="5,0,0,0"'), ('Center', 'Center', 4, 6, ''),
             ('Center', 'Top', 2, 2, ' Margin="0,0,0,0"'), ('Right', 'Center', 2, 1, ' Margin="0,0,5,0"'), ('Right', 'Center', 5, 5, '')]
    body = ''.join(f'            <local:FZMaterial Preset="{{StaticResource {preset}}}" HorizontalAlignment="{h}" VerticalAlignment="{v}" Width="{w}" Height="{hh}"{m}/>\n'
                   for h, v, w, hh, m in parts)
    return ('<Grid HorizontalAlignment="Right" Width="38" VerticalAlignment="Center">\n'
            '    <Grid HorizontalAlignment="Right" VerticalAlignment="Center">\n'
            '        <Grid Width="16" Height="12" RenderTransformOrigin="0.5,0.5">\n'
            '            <Grid.RenderTransform><RotateTransform Angle="-30"/></Grid.RenderTransform>\n'
            + body +
            '        </Grid>\n'
            '    </Grid>\n'
            '</Grid>')


def bars(colour, g5, dips=False, opacity=None):
    s3 = 'Style="{StaticResource VCCC_Style_BarComms3}" ' if dips else ''
    s4 = 'Style="{StaticResource VCCC_Style_BarComms4}" ' if dips else ''
    op = f' Opacity="{opacity}"' if opacity is not None else ''
    return ('<StackPanel Orientation="Horizontal" HorizontalAlignment="Right" VerticalAlignment="Center">\n'
            f'    <Grid Width="21" Height="11" VerticalAlignment="Center"{op}>\n'
            f'        <local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="4" Margin="0,0,0,0" Color="{colour}"/>\n'
            f'        <local:FZMaterial HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="6" Margin="6,0,0,0" Color="{colour}"/>\n'
            f'        <local:FZMaterial {s3}HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="8" Margin="12,0,0,0" Color="{colour}"/>\n'
            f'        <local:FZMaterial {s4}HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="3" Height="11" Margin="18,0,0,0" Color="{colour}"/>\n'
            '    </Grid>\n'
            f'    <local:FZTextBlock Text="5G" FontFamily="Horizon_A" CapHeight="9" TrackingAdjust="0.1" Color="{g5}" VerticalAlignment="Center" Margin="4,0,0,0" Effect="{{StaticResource VCCC_Effect_TextEdge}}"/>\n'
            '</StackPanel>')


def beat(style, note, *pieces):
    inner = '\n'.join(indent(p, 4) for p in pieces)
    return f'<Grid Style="{{StaticResource {style}}}"> <!-- {note} -->\n{inner}\n</Grid>'


def seq_block(ind, beats, what):
    body = '\n'.join(indent(b, 4) for b in beats)
    return indent(f'<Grid Style="{{StaticResource VCCC_Style_RecalHoldInv}}"> <!-- {MARK}: {what} connect sequence, up for the 13 s hold after a car change -->\n'
                  f'{body}\n</Grid>', ind)


GPS_SEQ = [
    beat('VCCC_Style_SeqGpsOff', 'lost: slow red flash', chip_line(RED, False, 'SIGNAL OFFLINE', RED), satellite('VCCC_Preset_SatRed')),
    beat('VCCC_Style_SeqGpsConn', 'yellow satellite while it hunts', chip_line(YELLOW, True, 'CONNECTiNG...', WHITE), satellite('VCCC_Preset_SatYellow')),
    beat('VCCC_Style_SeqGpsFound', 'found, in violet', chip_line(VIOLET, False, 'GPS SIGNAL FOUND', LILAC), satellite('VCCC_Preset_SatViolet')),
    beat('VCCC_Style_SeqGpsActive', 'same as the normal chip', chip_line(WHITE, True, 'GPS: ACTiVE', WHITE), satellite('VCCC_Preset_SatViolet')),
]
COMMS_SEQ = [
    beat('VCCC_Style_SeqCommsOff', 'lost: slow red flash, 5G stays yellow', chip_line(RED, False, 'COMMS OFFLINE', RED), bars(RED, YELLOW)),
    beat('VCCC_Style_SeqCommsConn', 'hunting', chip_line(YELLOW, True, 'CONNECTiNG...', WHITE), bars(WHITE, YELLOW, opacity=0.35)),
    beat('VCCC_Style_SeqCommsUp', 'back up, in violet', chip_line(VIOLET, False, 'COMMS: ACTiVE', LILAC), bars(LILAC, WHITE)),
    beat('VCCC_Style_SeqCommsActive', 'same as the normal chip', chip_line(WHITE, True, 'COMMS: ACTiVE', WHITE), bars(WHITE, WHITE, dips=True)),
]


def hud(t):
    if MARK in t:
        sys.exit('make_navi_v49: already applied')

    # ---- presets: yellow satellite, grey -> violet option rows
    t = once(t, '<local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_SatRed" CornerRadius="0,0,0,0" GradientAngle="90" GradientColorA="#FFFF7070" GradientColorB="#FFFF2A2A"/>',
             '<local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_SatRed" CornerRadius="0,0,0,0" GradientAngle="90" GradientColorA="#FFFF7070" GradientColorB="#FFFF2A2A"/>\n'
             f'            <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_SatYellow" CornerRadius="0,0,0,0" GradientAngle="90" GradientColorA="#FFFFF3B0" GradientColorB="{YELLOW}"/> <!-- {MARK}: connecting -->',
             'sat presets')
    t = once(t, 'x:Key="VCCC_Preset_LinkGrad" CornerRadius="0,0,0,0" GradientAngle="0" GradientColorA="#E6050508" GradientColorB="#E6050508"/> <!-- VCCC 43: options as dark-glass chips -->',
             f'x:Key="VCCC_Preset_LinkGrad" CornerRadius="0,0,0,0" GradientAngle="0" GradientColorA="#E64E545C" GradientColorB="#E6A66BFF"/> <!-- {MARK}: grey into the satellite violet -->',
             'row gradient')
    t = once(t, 'x:Key="VCCC_Preset_LinkGradSel" CornerRadius="0,0,0,0" GradientAngle="0" GradientColorA="#F24E545C" GradientColorB="#F24E545C"/> <!-- VCCC 43: selected option, steel -->',
             f'x:Key="VCCC_Preset_LinkGradSel" CornerRadius="0,0,0,0" GradientAngle="0" GradientColorA="#F27A818A" GradientColorB="#F2C9A6FF"/> <!-- {MARK}: selected = the same, lighter -->',
             'selected row gradient')

    # ---- boot + hold styles: car change only, and moving seeks them to the end
    for key in BOOT_STYLES:
        s = t.index(f'<Style x:Key="{key}" ')
        e = close_tag(t, s, 'Style')
        st = t[s:e]
        st, n = re.subn(r'\n[ \t]*<EventTrigger RoutedEvent="FrameworkElement\.Loaded">.*?</EventTrigger>', '', st, count=0, flags=re.S)
        if n != 1:
            raise SystemExit(f'{key}: Loaded triggers {n}')
        if f'x:Name="{key}_Car"' not in st or 'Binding.TargetUpdated' not in st:
            raise SystemExit(f'{key}: no car-change storyboard')
        k = st.rindex('</Style.Triggers>')
        ind = st[line_start(st, k):k]
        st = st[:line_start(st, k)] + seek_trigger(f'{key}_Car', ind) + st[line_start(st, k):]
        t = t[:s] + st + t[e:]

    # ---- sequence styles + underline chase, right after the hold styles
    s = t.index('<Style x:Key="VCCC_Style_BootScreen" ')
    ls = line_start(t, s)
    I = t[ls:s]
    new = f'{I}<!-- {MARK}: connect sequence beats (GPS 0-4-8-10 s, COMMS 0-5.3-9.9-11.6 s) -->\n'
    new += ''.join(seq_style(k, v, I) for k, v in SEQ.items())
    new += line_chase_style(I)
    t = t[:ls] + new + t[ls:]

    # ---- LINK fades out while the options fade in over it (no drop, no wait)
    t = once(t, '''            <local:UIStoryboard x:Key="VCCC_Storyboard_Buttons_Out">
                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity" Storyboard.TargetName="{x:Null}">
                    <EasingDoubleKeyFrame KeyTime="0:0:0.08" Value="0" EasingFunction="{local:ExponentialEasing EasingMode=EaseIn}"/>
                </DoubleAnimationUsingKeyFrames>
                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.Y)" Storyboard.TargetName="{x:Null}">
                    <EasingDoubleKeyFrame KeyTime="0:0:0.18" Value="14" EasingFunction="{local:ExponentialEasing EasingMode=EaseIn}"/>
                </DoubleAnimationUsingKeyFrames>
            </local:UIStoryboard>
            <local:UIStoryboard x:Key="VCCC_Storyboard_Buttons_In">
                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity" Storyboard.TargetName="{x:Null}">
                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.0" Value="0"/>
                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.22" Value="0"/>
                    <EasingDoubleKeyFrame KeyTime="0:0:0.5" Value="1" EasingFunction="{local:ExponentialEasing EasingMode=EaseOut}"/>
                </DoubleAnimationUsingKeyFrames>
                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.Y)" Storyboard.TargetName="{x:Null}">
                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.0" Value="14"/>
                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.22" Value="14"/>
                    <EasingDoubleKeyFrame KeyTime="0:0:0.5" Value="0" EasingFunction="{local:ExponentialEasing EasingMode=EaseOut}"/>
                </DoubleAnimationUsingKeyFrames>
            </local:UIStoryboard>''', f'''            <!-- {MARK}: LINK crossfades with the options that open in its slot -->
            <local:UIStoryboard x:Key="VCCC_Storyboard_Buttons_Out">
                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity" Storyboard.TargetName="{{x:Null}}">
                    <EasingDoubleKeyFrame KeyTime="0:0:0.25" Value="0" EasingFunction="{{local:ExponentialEasing EasingMode=EaseInOut}}"/>
                </DoubleAnimationUsingKeyFrames>
                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.Y)" Storyboard.TargetName="{{x:Null}}">
                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.0" Value="0"/>
                </DoubleAnimationUsingKeyFrames>
            </local:UIStoryboard>
            <local:UIStoryboard x:Key="VCCC_Storyboard_Buttons_In">
                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="Opacity" Storyboard.TargetName="{{x:Null}}">
                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.0" Value="0"/>
                    <EasingDoubleKeyFrame KeyTime="0:0:0.25" Value="1" EasingFunction="{{local:ExponentialEasing EasingMode=EaseInOut}}"/>
                </DoubleAnimationUsingKeyFrames>
                <DoubleAnimationUsingKeyFrames Storyboard.TargetProperty="(UIElement.RenderTransform).(TranslateTransform.Y)" Storyboard.TargetName="{{x:Null}}">
                    <DiscreteDoubleKeyFrame KeyTime="0:0:0.0" Value="0"/>
                </DoubleAnimationUsingKeyFrames>
            </local:UIStoryboard>''', 'link storyboards')

    # ---- GPS chip: ACTiVE, and the sequence instead of the held copy
    st = t.index('<Grid x:Name="VCCC_Status"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    chip = once(chip, '<!-- VCCC 43: boot line, ends on GPS SIGNAL FOUND -->\n                                    <local:FZTextBlock Text="GPS SIGNAL FOUND"',
                f'<!-- {MARK}: ACTiVE once it\'s connected -->\n                                    <local:FZTextBlock Text="GPS: ACTiVE"', 'gps online text')
    hs = chip.index('<Grid Style="{StaticResource VCCC_Style_RecalHoldInv}">')
    he = close_tag(chip, hs, 'Grid')
    if 'GPS SIGNAL FOUND' not in chip[hs:he]:
        raise SystemExit('gps held copy')
    hl = line_start(chip, hs)
    chip = chip[:hl] + seq_block(len(chip[hl:hs]), GPS_SEQ, 'GPS') + chip[he:]
    t = t[:st] + chip + t[se:]

    # ---- COMMS chip: text goes under the hold too (the sequence has its own), ACTiVE, sequence
    st = t.index('<Grid x:Name="VCCC_Comms"')
    se = close_tag(t, st, 'Grid')
    chip = t[st:se]
    ts = chip.index('<StackPanel Orientation="Horizontal" VerticalAlignment="Center">')
    te = close_tag(chip, ts, 'StackPanel')
    if 'Text="COMMS: ACTIVE"' not in chip[ts:te]:
        raise SystemExit('comms text')
    tl = line_start(chip, ts)
    ind = chip[tl:ts]
    body = indent(chip[tl:te].replace('Text="COMMS: ACTIVE"', 'Text="COMMS: ACTiVE"'), 4)
    chip = (chip[:tl] + f'{ind}<Grid Style="{{StaticResource VCCC_Style_RecalHold}}"> <!-- {MARK}: COMMS: ACTiVE after the hold (the sequence covers the hold) -->\n'
            + body + f'\n{ind}</Grid>' + chip[te:])
    hs = chip.index('<Grid Style="{StaticResource VCCC_Style_RecalHoldInv}">')
    he = close_tag(chip, hs, 'Grid')
    if '5G' not in chip[hs:he]:
        raise SystemExit('comms held copy')
    hl = line_start(chip, hs)
    chip = chip[:hl] + seq_block(len(chip[hl:hs]), COMMS_SEQ, 'COMMS') + chip[he:]
    t = t[:st] + chip + t[se:]

    # ---- options open in LINK's slot
    t = once(t, 'HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,107,0,0" ZPanel.ZIndex="12" RenderTransformOrigin="0,0"> <!-- VCCC 43: 0.7x, under the GPS chip -->',
             f'HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,82,0,0" ZPanel.ZIndex="12" RenderTransformOrigin="0,0"> <!-- {MARK}: 0.7x, in LINK\'s slot (2 under COMMS) -->',
             'options slot')

    # ---- tag: upright, thin underline with a streak
    t = once(t, '''                    <StackPanel Orientation="Horizontal" VerticalAlignment="Top" RenderTransformOrigin="0,0.5">
                        <StackPanel.RenderTransform>
                            <SkewTransform AngleX="-12"/>
                        </StackPanel.RenderTransform>
''', f'''                    <StackPanel Orientation="Horizontal" VerticalAlignment="Top" RenderTransformOrigin="0,0.5"> <!-- {MARK}: upright -->
''', 'tag skew')
    t = once(t, '                            <Grid.RenderTransform><SkewTransform AngleX="12"/></Grid.RenderTransform> <!-- undoes the tag\'s italic slant: upright like a terminal -->\n',
             '', 'brand unskew')
    t = once(t, '                            <local:FZMaterial VerticalAlignment="Bottom" Height="2" Color="#FFFFFFFF" Margin="0,0,0,-2"/> <!-- navi v3.9: underline under the name only -->',
             f'''                            <local:FZMaterial VerticalAlignment="Bottom" Height="1" Color="#8CFFFFFF" Margin="0,0,0,-1.5"/> <!-- {MARK}: half as thick, dimmer so the streak reads -->
                            <Decorator ClipToBounds="True" VerticalAlignment="Bottom" Height="7" Margin="0,0,0,-4.5" IsHitTestVisible="False">
                                <Grid Style="{{StaticResource VCCC_Style_TagLineChase}}" Width="24" HorizontalAlignment="Left">
                                    <local:FZMaterial Color="#59FFFFFF" HorizontalAlignment="Left" VerticalAlignment="Center" Width="14" Height="1"/>
                                    <local:FZMaterial Color="#FFFFFFFF" HorizontalAlignment="Left" VerticalAlignment="Center" Width="10" Height="1" Margin="14,0,0,0" Effect="{{StaticResource VCCC_Effect_PinkGlow}}"/>
                                </Grid>
                            </Decorator>''', 'underline')

    # ---- region strip + name step right of the bigger chips
    t = once(t, 'VerticalAlignment="Top" Height="58" Margin="218,34,6,0" IsHitTestVisible="False"> <!-- navi v4.5: right of the chips -->',
             f'VerticalAlignment="Top" Height="58" Margin="{STRIP_LEFT},34,6,0" IsHitTestVisible="False"> <!-- {MARK}: right of the 1.25x chips -->', 'region strip')
    t = once(t, '                                   Margin="218,62,6,0"\n', f'                                   Margin="{STRIP_LEFT},62,6,0"\n', 'region text')

    # ---- the whole stack in one 1.25x wrapper
    a = t.index('<Grid x:Name="VCCC_Status"')
    b = t.index('<Grid x:Name="VCCC_Label"')
    b = close_tag(t, b, 'Grid')
    la = line_start(t, a)
    ind = t[la:a]
    block = t[la:b]
    for name in ('VCCC_Status', 'VCCC_Comms', 'BottomButtons', 'VCCC_Options', 'DestinationContainer', 'VCCC_Label'):
        if f'x:Name="{name}"' not in block:
            raise SystemExit(f'stack: {name} missing')
    if 'x:Name="Messages"' in block or 'RegionEnteredText' in block:
        raise SystemExit('stack block too big')
    block, n = re.subn(r'(<(?:Grid|Decorator|StackPanel) x:Name="(?:VCCC_Status|VCCC_Comms|BottomButtons|VCCC_Options|DestinationContainer)"[^>]*?) Grid\.Column="0" Grid\.Row="1"',
                       r'\1', block)
    if n != 5:
        raise SystemExit(f'stack cell attrs: {n}')
    block, n = re.subn(r'(<Grid x:Name="VCCC_Label"\n)\s*Grid\.Column="0"\n\s*Grid\.Row="1"\n', r'\1', block)
    if n != 1:
        raise SystemExit('label cell attrs')
    tx, ty = -ORIGIN[0] * (SCALE - 1), -ORIGIN[1] * (SCALE - 1)
    wrap = (f'{ind}<!-- {MARK}: the whole navi stack 1.25x from its top-left corner ({ORIGIN[0]},{ORIGIN[1]}); render transform, so the map column keeps its width -->\n'
            f'{ind}<Grid x:Name="VCCC_Stack" Grid.Column="0" Grid.Row="1" HorizontalAlignment="Left" VerticalAlignment="Top" ZPanel.ZIndex="12" RenderTransformOrigin="0,0">\n'
            f'{ind}    <Grid.RenderTransform>\n'
            f'{ind}        <TransformGroup>\n'
            f'{ind}            <ScaleTransform ScaleX="{SCALE:g}" ScaleY="{SCALE:g}"/>\n'
            f'{ind}            <TranslateTransform X="{tx:g}" Y="{ty:g}"/>\n'
            f'{ind}        </TransformGroup>\n'
            f'{ind}    </Grid.RenderTransform>\n'
            + indent(block, 4) + f'\n{ind}</Grid>')
    t = t[:la] + wrap + t[b:]

    # leftovers that would mean a half-applied edit
    for bad in ('Text="COMMS: ACTIVE"', 'Margin="7,107,0,0"', 'SkewTransform AngleX="-12"'):
        if bad in t:
            raise SystemExit(f'left over: {bad}')
    return t


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    zf = zipfile.ZipFile(zpath)
    raw = zf.read(HUD)
    zf.close()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    out = hud(t.replace('\r\n', '\n'))
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8'))
    o = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, o, f'{HUD}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(o, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print('navi v4.9 applied')


if __name__ == '__main__':
    main()
