"""Creative Hub rows (VCCC-DarkMode loose XAML), safe to rerun: designs / vinyls 5 rows in a taller 820 list, photos 3 rows.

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
# page -> (rows, list height in UI units). Stock: 2 rows in 664. Designs / vinyls (user 2026-11-19): 5 rows in a
# taller 820 list (the page centres it, so it grows both ways); photos stay at 3.
FILES = {'Scenes/Anthem/A_LoadSaveLivery.xaml': (5, 820), 'Scenes/Anthem/A_LoadSavePhoto.xaml': (3, 664)}
MARK = 'VCCC rows:'


def resize(t, rows, height):
    """An already patched page: set rows / height again (slot = height / rows, tile scale = slot / 332)."""
    slot = height // rows
    scale = round(slot / 332, 3)
    t, a = re.subn(r'ItemWidth="\d+"(\s+)ItemHeight="\d+"', lambda m: f'ItemWidth="{slot}"{m.group(1)}ItemHeight="{slot}"', t, count=1)
    t, b = re.subn(r'<!-- ' + MARK + r' stock tile, scaled [\d.]+ -->', f'<!-- {MARK} stock tile, scaled {scale:g} -->', t, count=1)
    t, c = re.subn(r'(<Decorator\.LayoutTransform><ScaleTransform ScaleX=")[\d.]+(" ScaleY=")[\d.]+(" />)', lambda m: f'{m.group(1)}{scale:g}{m.group(2)}{scale:g}{m.group(3)}', t, count=1)
    t = re.sub(r'(ItemHeight="\d+") Height="\d+"', r'\1', t, count=1)   # our own list height from an earlier run
    if height != 664:
        t, d = re.subn(r'(ItemHeight="\d+")', r'\1 Height="' + str(height) + '"', t, count=1)
    if not (a and b and c):
        raise SystemExit('rows patch not found for resizing')
    return t


def patch(t, rows=3, height=664):
    if MARK in t:
        return resize(t, rows, height)
    SLOT = height // rows
    SCALE = round(SLOT / 332, 3)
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


STATES = '<!-- VCCC rows: scaled tiles for the page states -->'


def states(t, scale):
    """The design page's visual states (catalog / save / vinyl groups) swap PART_ItemList's ItemTemplate to the stock
    templates, and an animated value beats our local one, so the scaled tiles never showed there. Point those states at
    scaled copies of the same templates instead (defined at the end of Page.Resources, after the stock ones)."""
    t = re.sub(r'\n *' + re.escape(STATES) + r'.*?<!-- /VCCC rows -->', '', t, flags=re.S)
    pat = re.compile(r'(<ObjectAnimationUsingKeyFrames\s+Storyboard\.TargetProperty="ItemTemplate"[^>]*>\s*<DiscreteObjectKeyFrame\s+KeyTime="0"\s+Value="\{StaticResource )(?:VCCC_Scaled_)?(\w+)(\}")')
    names = []

    def swap(m):
        if m.group(2) not in names:
            names.append(m.group(2))
        return m.group(1) + 'VCCC_Scaled_' + m.group(2) + m.group(3)
    t = pat.sub(swap, t)
    if not names:
        return t
    S = ' ' * 8
    block = ''.join(f'{S}<DataTemplate x:Key="VCCC_Scaled_{n}">\n'
                    f'{S}    <Decorator Width="332" Height="332" HorizontalAlignment="Left" VerticalAlignment="Top">\n'
                    f'{S}        <Decorator.LayoutTransform><ScaleTransform ScaleX="{scale:g}" ScaleY="{scale:g}" /></Decorator.LayoutTransform>\n'
                    f'{S}        <ContentControl Content="{{Binding}}" Focusable="False" ContentTemplate="{{StaticResource {n}}}" />\n'
                    f'{S}    </Decorator>\n'
                    f'{S}</DataTemplate>\n' for n in names)
    end = '    </Page.Resources>'
    if t.count(end) != 1:
        raise SystemExit('Page.Resources end not found')
    return t.replace(end, f'{S}{STATES}\n{block}{S}<!-- /VCCC rows -->\n{end}', 1)


def main():
    game = find_game(None)
    z = zipfile.ZipFile(os.path.join(game, 'media', 'UI.zip'))
    for rel in FILES:
        p = os.path.join(UI, *rel.split('/'))
        raw = open(p, 'rb').read() if os.path.exists(p) else z.read(rel)
        bom = raw.startswith(b'\xef\xbb\xbf')
        s = raw.decode('utf-8-sig')
        nl = '\r\n' if '\r\n' in s else '\n'
        rows, height = FILES[rel]
        out = states(patch(s.replace('\r\n', '\n'), rows, height), round((height // rows) / 332, 3))
        data = (b'\xef\xbb\xbf' if bom else b'') + out.replace('\n', nl).encode('utf-8')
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
        print(f'{rel}: {rows} rows in {height} ({height // rows}x{height // rows} slots)')


if __name__ == '__main__':
    main()
