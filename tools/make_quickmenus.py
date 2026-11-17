"""VCCC-QuickMenus: snappier menu transitions (our own take; the idea of a quick-menus mod is common on Nexus).

Shortens the shared transition timings in the game's Resources/Anthem/Global_Transitions.xaml (element in/out,
tile spread and the delays before menus build). Nothing is set to zero, so every animation and its completion
still runs, just faster. Built from the current game's copy; rebuild after a game update.

python -I tools/make_quickmenus.py [--factor 0.4]
"""
import argparse
import os
import re
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'gps'))
from make_gps_tiles import find_game  # noqa: E402

ENTRY = 'Resources/Anthem/Global_Transitions.xaml'
OUT = os.path.join(ROOT, 'mods', 'VCCC-QuickMenus', 'mediapc', 'UI', *ENTRY.split('/'))
KEYS = ['A_Duration_Transition_ElementIn', 'A_Duration_Transition_ElementOut', 'A_Duration_Transition_Delay',
        'A_Duration_Transition_TiledMenu_Spread', 'A_Duration_Transition_TiledMenu_FastSpread',
        'A_Duration_Transition_TiledMenu_Delay', 'A_Duration_Transition_TiledMenu_FastDelay',
        'A_Duration_Transition_TiledMenu_ElementRootMenu', 'A_Duration_Transition_TiledMenu_RootDelay',
        'A_Duration_Transition_Spread_PostRace_InOnly', 'A_Duration_Transition_Delay_PostRace_InOnly']
MIN = 0.04   # never zero


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--factor', type=float, default=0.4, help='new time = stock time x factor (0.4 = 60%% faster)')
    a = ap.parse_args()
    raw = zipfile.ZipFile(os.path.join(find_game(None), 'media', 'UI.zip')).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    done = []
    for k in KEYS:
        def sub(m):
            h, mi, s = m.group(2).split(':')
            v = float(s)
            if v == 0:
                return m.group(0)
            nv = max(MIN, round(v * a.factor, 3))
            done.append(f'{k} {v:g}->{nv:g}')
            return f'{m.group(1)}0:0:{nv:g}{m.group(3)} <!-- VCCC-QuickMenus: stock {m.group(2)} -->'
        t, n = re.subn(r'(<Duration x:Key="' + k + r'">)([0-9:.]+)(</Duration>)', sub, t)
        if n == 0:
            raise SystemExit(f'{k} not found')
    data = (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')
    try:
        xml.dom.minidom.parseString(data)
    except Exception as e:
        try:
            xml.dom.minidom.parseString(raw)
        except Exception:
            print(f'(stock copy is not strict XML either: {e})')
        else:
            raise SystemExit(f'output no longer parses: {e}')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'wb').write(data)
    print(f'wrote {OUT}\n  ' + '\n  '.join(done))


if __name__ == '__main__':
    main()
