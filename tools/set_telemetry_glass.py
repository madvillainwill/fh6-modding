"""Telemetry glass = the map's glass: same flat colour, same strength, so the two panels match when you flip between them.

The strength follows the map mode and the layout's glass (tools/set_minimap_layout.py GLASS / CLEAR): Dark mode = the
layout's dark glass, Light and Auto = no glass (Auto's daytime look; the telemetry page can't see the headlights).
Committed state = Dark mode, solid glass (F2).

python -I tools/set_telemetry_glass.py <theme mod folder> <alpha hex, e.g. F2>      (--show prints the current one)
"""
import os
import re
import sys

PRESET = re.compile(r'(<local:FZMaterialPresetRoundtangle x:Key="VCCC_Preset_TeleGlass" CornerRadius="0" GradientAngle="-90" GradientColorA="#)([0-9A-F]{2})([0-9A-F]{6})(" GradientColorB="#)([0-9A-F]{2})([0-9A-F]{6})("/>)')
GLASS_RGB = '050508'   # the map glass colour


def main():
    p = os.path.join(sys.argv[1], 'mediapc', 'UI', 'Scenes', 'Anthem', 'A_Telemetry.xaml')
    if not os.path.exists(p):
        print('no telemetry page here: nothing to do')
        return
    raw = open(p, 'rb').read()
    t = raw.decode('utf-8-sig')
    m = list(PRESET.finditer(t))
    if len(m) != 1:
        raise SystemExit('telemetry glass preset not found once')
    m = m[0]
    if sys.argv[2] == '--show':
        print(f'telemetry glass: #{m.group(2)}{m.group(3)} -> #{m.group(5)}{m.group(6)}')
        return
    a = sys.argv[2].upper()
    if not re.fullmatch(r'[0-9A-F]{2}', a):
        raise SystemExit('alpha must be two hex digits')
    t2 = t[:m.start()] + m.group(1) + a + GLASS_RGB + m.group(4) + a + GLASS_RGB + m.group(7) + t[m.end():]
    if t2 != t:
        open(p, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t2.encode('utf-8'))
    print(f'telemetry glass #{a}{GLASS_RGB}')


if __name__ == '__main__':
    main()
