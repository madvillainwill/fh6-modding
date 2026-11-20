"""Settings sliders and option arrows: white with a dark outline instead of the game's pink.

Edits VCCC-DarkMode's loose copies (they're the ones the game loads):
- Shared_OptionsScreens.xaml: slider fill white with a thin dark outline behind it; the
  thumb becomes a white knob in a black ring (stock: pink ring), sitting on its soft shadow.
- Global_Colors.xaml: the On/Off spinner arrows tint white (stock: pink).
Safe to rerun: does nothing once the pink is gone. Rebuild DarkMode-Dim afterwards
(tools/make_darkmode_dim.ps1).

python -I tools/make_white_sliders.py
"""
import os
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI', 'Resources', 'Anthem')
PINK = 'Color="{StaticResource H_Color_Primary_Pink}"'
WHITE = 'Color="{StaticResource H_Color_Primary_White}"'


def edit(name, fn):
    p = os.path.join(RES, name)
    raw = open(p, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    s = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in s else '\n'
    t = fn(s.replace('\r\n', '\n'))
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    if data == raw:
        print(f'{name}: already done')
        return
    xml.dom.minidom.parseString(data)
    open(p, 'wb').write(data)
    print(f'{name}: updated')


def options(t):
    fill = ('                        <local:FZMaterial x:Name="Background"\n'
            '                                          ' + PINK + '\n')
    if t.count(fill) == 2:
        outline = ('                        <!-- vibecheck: white fill (was pink) with a dark outline so it reads on bright backgrounds -->\n'
                   '                        <local:FZMaterial Color="#B3000000" Height="9" VerticalAlignment="Center" Preset="{Roundtangle CornerRadius=4.5}"/>\n')
        t = t.replace(fill, outline + fill.replace(PINK, WHITE))
    ring = ('                            <local:FZMaterial x:Name="OuterMaterial" \n'
            '                                ' + PINK + '\n')
    if t.count(ring) == 1:
        t = t.replace(ring, ring.replace(PINK, 'Color="#FF000000"'))
        knob = ('                            <local:FZMaterial x:Name="CenterMaterial"\n'
                '                                ' + WHITE + '\n'
                '                                Margin="4.5"\n')
        if t.count(knob) != 1:
            raise SystemExit('thumb centre not found')
        t = t.replace(knob, knob.replace('Margin="4.5"', 'Margin="2.5"'))
    return t


def colours(t):
    for key in ['A_Color_Spinner_ArrowUnselected', 'A_Color_Spinner_ArrowSelected']:
        old = f'<ColorAlias x:Key="{key}" Color="{{StaticResource H_Color_Primary_Pink}}"/>'
        if t.count(old) == 1:
            t = t.replace(old, f'<ColorAlias x:Key="{key}" Color="{{StaticResource H_Color_Primary_White}}"/> <!-- vibecheck: white (was pink) -->')
    return t


edit('Shared_OptionsScreens.xaml', options)
edit('Global_Colors.xaml', colours)
