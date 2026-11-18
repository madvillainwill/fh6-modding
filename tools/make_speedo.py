"""Analog speedometer in the vibeLiNK style (bottom right stays bottom right). Loose override in VCCC-DarkMode:
Controls/HUDSpeedometerControl.xaml, built from the current stock file.

The dial's arc, ticks and needle come from the game's own gauge / needle renderers (FZMaterialPresetAnalogGauge /
AnalogNeedle: drawn in code), so those keep their shape. Around and on them:
- a square of dark glass behind the dial with the radar's white corner brackets and a flat SPEED tag flush in the
  top-left corner (the same look as the radar and the map chips);
- the dial itself a little see-through (Opacity 0.85);
- redline numbers silver instead of pink, and pink only while the needle lights them (the game's "lit" state),
  in line with the pink-only-when-it-moves rule.
Digital and electric speedometer options are left as they are. Rebuild DarkMode-Dim / -Silver / -Glass after.

python -I tools/make_speedo.py
"""
import os
import sys
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'gps'))
from make_gps_tiles import find_game  # noqa: E402

ENTRY = 'Controls/HUDSpeedometerControl.xaml'
OUT = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI', *ENTRY.split('/'))
GLASS = '#B8050508'      # same as the radar
DIAL_OPACITY = 0.85


def panel():
    S = ' ' * 20
    br = ''.join(f'{S}        <local:FZMaterial VerticalAlignment="{v}" HorizontalAlignment="{h}" Width="{w}" Height="{ht}" Color="#FFFFFFFF"/>\n'
                 for v in ('Top', 'Bottom') for h in ('Left', 'Right') for w, ht in ((16, 2), (2, 16)))
    return (f'{S}<!-- vibeLiNK speedo: dark glass, white corner brackets, flat SPEED tag (tools\\make_speedo.py) -->\n'
            f'{S}<Grid IsHitTestVisible="False" Margin="-6,-6,-6,-3">\n'
            f'{S}    <local:FZMaterial Preset="{{StaticResource VCCC_Preset_SpeedoSquare}}" Color="{GLASS}"/>\n'
            f'{S}    <Grid Margin="-2">\n{br}{S}    </Grid>\n'
            f'{S}    <Grid HorizontalAlignment="Left" VerticalAlignment="Top">\n'
            f'{S}        <local:FZMaterial Preset="{{StaticResource VCCC_Preset_SpeedoSquare}}" Color="#FFFFFFFF"/>\n'
            f'{S}        <local:FZTextBlock Text="SPEED" FontFamily="Horizon_A" CapHeight="8" TrackingAdjust="0.16" Color="#FF050508" Margin="5,3,5,2"/>\n'
            f'{S}    </Grid>\n'
            f'{S}</Grid>\n')


EDITS = [
    ('            <System:Double x:Key="A_Double_Speedo_Analog_Width">288</System:Double>\n',
     '            <local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_SpeedoSquare" BasedOn="{StaticResource A_FZMaterialPreset_FlatPanel_Base}" CornerRadius="0,0,0,0"/> <!-- vibeLiNK speedo -->\n'
     '            <System:Double x:Key="A_Double_Speedo_Analog_Width">288</System:Double>\n'),
    ('<Color x:Key="A_Color_GaugeNumber_Redline">#FFFF0088</Color>',
     '<Color x:Key="A_Color_GaugeNumber_Redline">#FFA3AAB3</Color> <!-- vibeLiNK: silver (was pink) -->'),
    ('<Color x:Key="A_Color_GaugeNumber_LitRedline">#CDFF0088</Color>',
     '<Color x:Key="A_Color_GaugeNumber_LitRedline">#FFFF2BD6</Color> <!-- vibeLiNK: pink only while the needle is there -->'),
    ('                    Margin="0,0,5,-5.5">\n                    <local:FZMaterial x:Name="Gauge"\n',
     '                    Margin="0,0,5,-5.5">\n' + panel() + '                    <local:FZMaterial x:Name="Gauge"\n'),
]


def main():
    raw = zipfile.ZipFile(os.path.join(find_game(None), 'media', 'UI.zip')).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    for old, new in EDITS:
        if t.count(old) != 1:
            raise SystemExit(f'expected once, found {t.count(old)}: {old.strip()[:70]}')
        t = t.replace(old, new)
    # the analog dial a little see-through (only the analog template's Gauge)
    a = t.index('<ControlTemplate x:Key="A_ControlTemplate_AnalogSpeedometer">')
    g = t.index('<local:FZMaterial x:Name="Gauge"', a)
    t = t[:g] + f'<local:FZMaterial x:Name="Gauge" Opacity="{DIAL_OPACITY:g}"' + t[g + len('<local:FZMaterial x:Name="Gauge"'):]
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    try:
        xml.dom.minidom.parseString(data)
    except Exception as e:
        try:
            xml.dom.minidom.parseString(raw)
        except Exception:
            print(f'(not strict XML, same as stock: {e})')
        else:
            raise SystemExit(f'output no longer parses: {e}')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'wb').write(data)
    print(f'wrote {OUT}')


if __name__ == '__main__':
    main()
