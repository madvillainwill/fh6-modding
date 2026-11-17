"""Creative Hub: 3 rows instead of 2 in the designs and photos browsers (VCCC-DarkMode loose XAML), safe to rerun.

H_Style_FullScreenCarousel_TwoRows fits 664 / 332 = 2 rows. Slots go to 221 and the stock tile template is wrapped
in a Decorator with a LayoutTransform scale (0.666), same trick as tools/make_carselect_rows.py. A_LoadSavePhoto.xaml
isn't in DarkMode yet, so it's copied from the current game's UI.zip first. Rebuild DarkMode-Dim and -Silver after.

python -I tools/make_hub_rows.py
"""
import os
import re
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'gps'))
from make_gps_tiles import find_game  # noqa: E402

UI = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI')
FILES = ['Scenes/Anthem/A_LoadSaveLivery.xaml', 'Scenes/Anthem/A_LoadSavePhoto.xaml']
SCALE = 0.666
SLOT = 221
MARK = 'VCCC rows:'


def patch(t):
    if MARK in t:
        return t    # already patched
    m = re.search(r'<local:WrapListBox(\s+)Style="\{StaticResource H_Style_FullScreenCarousel_TwoRows\}"(.*?)(/?)>', t, re.S)
    if not m:
        raise SystemExit('two-row carousel not found')
    attrs = m.group(2)
    tm = re.search(r'\s*ItemTemplate="\{StaticResource (\w+)\}"', attrs)
    if not tm:
        if f'ItemWidth="{SLOT}"' in attrs:
            return t    # already done
        raise SystemExit('carousel ItemTemplate not found')
    tmpl = tm.group(1)
    attrs = attrs.replace(tm.group(0), f'{m.group(1)}ItemWidth="{SLOT}"{m.group(1)}ItemHeight="{SLOT}"')
    lead = t[t.rindex('\n', 0, m.start()) + 1:m.start()]
    inner = (f'{lead}    <local:WrapListBox.ItemTemplate><DataTemplate> <!-- {MARK} stock tile, scaled {SCALE:g} -->\n'
             f'{lead}        <Decorator Width="332" Height="332" HorizontalAlignment="Left" VerticalAlignment="Top">\n'
             f'{lead}            <Decorator.LayoutTransform><ScaleTransform ScaleX="{SCALE:g}" ScaleY="{SCALE:g}" /></Decorator.LayoutTransform>\n'
             f'{lead}            <ContentControl Content="{{Binding}}" Focusable="False" ContentTemplate="{{StaticResource {tmpl}}}" />\n'
             f'{lead}        </Decorator></DataTemplate></local:WrapListBox.ItemTemplate>\n')
    start = f'<local:WrapListBox{m.group(1)}Style="{{StaticResource H_Style_FullScreenCarousel_TwoRows}}"{attrs}>'
    if m.group(3):   # self-closing: open it up
        return t[:m.start()] + start + '\n' + inner + lead + '</local:WrapListBox>' + t[m.end():]
    return t[:m.start()] + start + '\n' + inner.rstrip('\n') + t[m.end():]


def main():
    game = find_game(None)
    z = zipfile.ZipFile(os.path.join(game, 'media', 'UI.zip'))
    for rel in FILES:
        p = os.path.join(UI, *rel.split('/'))
        raw = open(p, 'rb').read() if os.path.exists(p) else z.read(rel)
        bom = raw.startswith(b'\xef\xbb\xbf')
        s = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in s else '\n'
        data = (b'\xef\xbb\xbf' if bom else b'') + patch(s.replace('\r\n', '\n')).replace('\n', nl).encode('utf-8')
        try:
            xml.dom.minidom.parseString(data)
        except Exception as e:
            try:
                xml.dom.minidom.parseString(raw)
            except Exception:
                print(f'{rel}: stock copy not strict XML either ({e}); kept')
            else:
                raise SystemExit(f'{rel}: no longer parses: {e}')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(data)
        print(f'{rel}: 3 rows ({SLOT}x{SLOT} slots)')


if __name__ == '__main__':
    main()
