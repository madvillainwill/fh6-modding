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
from set_minimap_layout import PADS, RADAR_CODE, fmt, geometry, presets  # noqa: E402

HUD = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')
RADAR = re.compile(r'(<Thickness x:Key="VCCC_Thickness_RadarDock">)(-?[\d.]+),0,0,(-?[\d.]+)(</Thickness>)')
CONVOY = re.compile(r'(<local:HUDMiniLeaderboardControl HUDData.Type="HUDStatusMiniLeaderboard" HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin=")'
                    r'(-?[\d.]+),0,0,(-?[\d.]+)(")')
XP = re.compile(r'(<local:HUDCurrencyAwardControl HUDData.Type="HUDStatusCurrencyAward" HorizontalAlignment="Left" VerticalAlignment="Center" Margin=")'
                r'(-?[\d.]+),0,0,(-?[\d.]+)(")')   # the XP award popup, one grid line right of the map
SPEEDO = re.compile(r'(x:Name="VCCC_Speedo" VerticalAlignment="Bottom" HorizontalAlignment="Right" Margin="0,0,)(-?[\d.]+),(-?[\d.]+)(")')


def values(p):
    g = geometry(p)
    side, bottom = PADS[p['pad']]
    return {
        RADAR: (g['ring'][0] + RADAR_CODE[0], g['ring'][1] + RADAR_CODE[1]),   # dock = where the ring lands minus the game's shift
        CONVOY: (19.7 + (g['map_left'] - 7), 886 + (g['map_top'] - 844)),
        SPEEDO: (-12.2 + (side - 7), 9.4 + (bottom - 19)),
        XP: (g['map_left'] + g['map_w'] + 12, 0),   # the speedo moves the same as the map does from its game spot
    }


def apply(t, p):
    for rx, (a, b) in values(p).items():
        if len(rx.findall(t)) != 1:
            raise SystemExit(f'theme layout spot not found once: {rx.pattern[:60]}')
        t = rx.sub(lambda m: f'{m.group(1)}{fmt(a)}{"," if rx is SPEEDO else ",0,0,"}{fmt(b)}{m.group(4)}', t)
    return t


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
    if t2 == t:
        print(f'theme layout already {pick}')
        return
    open(path, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t2.replace('\n', nl).encode('utf-8'))
    print(f'theme layout -> {pick}')


if __name__ == '__main__':
    main()
