"""Car class badges colour-coded on a hot pink -> teal ramp (D pink ... R teal), so classes are easy to tell apart.

Edits VCCC-DarkMode's loose Resources/Anthem/Global_KitParts.xaml in place (idempotent): the class badge colour style
(H_CarClassBadge_Default / CarClassColor) gets one DataTrigger per class, keyed on the class letter the game's own
CarClassConverter gives (ConverterParameter=string), so it doesn't depend on class ID numbers. The stock colour stays
as the fallback (X class keeps it). Silver's steel-grey badge base is overridden by these triggers too.
Run before make_darkmode_dim.ps1 (Dim / Silver / Glass copy DarkMode).

python -I tools/make_class_colours.py
"""
import os
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'mods', 'VCCC-DarkMode', 'mediapc', 'UI', 'Resources', 'Anthem', 'Global_KitParts.xaml')
CLASSES = ['D', 'C', 'B', 'A', 'S1', 'S2', 'R']
PINK, TEAL = (0xFF, 0x2B, 0xD6), (0x00, 0xD1, 0xC1)
MARK = '<!-- VCCC classes: pink-teal ramp -->'
ANCHOR = ('                    <DataTrigger Binding="{Binding (BindingProxy.B), RelativeSource={RelativeSource AncestorType=Control}}" '
          'Value="{StaticResource H_InvalidCarClassRestriction}">\n'
          '                        <Setter Property="Color"\n'
          '                        Value="{StaticResource H_Color_CarClassBadge_PIRange}" />')


def ramp():
    n = len(CLASSES) - 1
    for i, c in enumerate(CLASSES):
        r, g, b = (round(PINK[k] + (TEAL[k] - PINK[k]) * i / n) for k in range(3))
        yield c, f'#FF{r:02X}{g:02X}{b:02X}'


def triggers():
    out = f'                    {MARK}\n'
    for c, col in ramp():
        out += ('                    <DataTrigger Binding="{Binding (BindingProxy.B), ConverterParameter=string, RelativeSource={RelativeSource AncestorType=Control}, '
                f'Converter={{CarClassConverter AllowInvalidClassID=True}}}}" Value="{c}">\n'
                f'                        <Setter Property="Color" Value="{col}" />\n'
                '                    </DataTrigger>\n')
    return out + '                    <!-- /VCCC classes -->\n'


def main():
    raw = open(PATH, 'rb').read()
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        s = t.index('                    ' + MARK)
        e = t.index('<!-- /VCCC classes -->\n', s) + len('<!-- /VCCC classes -->\n')
        t = t[:s] + t[e:]
    # the colour style only (the text style has the same trigger with a Text setter)
    if t.count(ANCHOR) != 1:
        raise SystemExit(f'class colour trigger: found {t.count(ANCHOR)}')
    i = t.index(ANCHOR)
    i = t.rindex('\n', 0, i) + 1
    t = t[:i] + triggers() + t[i:]
    data = (b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8')
    try:
        xml.dom.minidom.parseString(data)
    except Exception as e:
        try:
            xml.dom.minidom.parseString(raw)
        except Exception:
            print(f'(not strict XML, same as before: {e})')
        else:
            raise SystemExit(f'output no longer parses: {e}')
    open(PATH, 'wb').write(data)
    print(f'{PATH}: class colours ' + ', '.join(f'{c} {col}' for c, col in ramp()))


if __name__ == '__main__':
    main()
