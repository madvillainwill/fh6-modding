"""Telemetry panel, round 3 (11-25): no white corner brackets (the panel is just the see-through glass, like the
map), and the G-FORCE row goes. Every live theme. Refuses twice.

python -I tools/make_telemetry_v3.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
REL = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Telemetry.xaml')
MARK = 'vibeLiNK telemetry v3'


def fix(t):
    if MARK in t:
        raise SystemExit('already applied')
    a = '<Grid Margin="-1.19"> <!-- the map frame\'s white corner brackets -->'
    if t.count(a) != 1:
        raise SystemExit('brackets not found once')
    t = t.replace(a, f'<Grid Margin="-1.19" Visibility="Collapsed"> <!-- the map frame\'s white corner brackets; {MARK}: off -->')
    t, n = re.subn(r'[ \t]*<Grid Height="21\.5">\s*<local:FZTextBlock Text="G-FORCE"[^\n]*\n[^\n]*Binding GForce[^\n]*\n\s*</Grid>\n', '', t)
    if n != 1:
        raise SystemExit('G-FORCE row not found once')
    return t


def main():
    for th in THEMES:
        p = os.path.join(ROOT, 'mods', th, REL)
        raw = open(p, 'rb').read()
        t = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in t else '\n'
        t2 = fix(t.replace('\r\n', '\n')).replace('\n', nl)
        open(p, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t2.encode('utf-8'))
        print('done:', th)


if __name__ == '__main__':
    main()
