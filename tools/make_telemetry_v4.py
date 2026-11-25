"""Telemetry panel, round 4 (11-25): a CAMBER row under BOOST in the space G-FORCE left, live from the four tyres
(front left / right, then rear left / right, the game's own camber strings). One row so the panel keeps its size.
Also the last bit of amber in the gear knob goes purple. Every theme that has the panel. Refuses twice.

python -I tools/make_telemetry_v4.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
REL = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Telemetry.xaml')
MARK = 'vibeLiNK telemetry v4'
LABEL = 'FontFamily="Horizon_C" CapHeight="6.4" TrackingAdjust="-0.02" Color="#B3FFFFFF" VerticalAlignment="Center" Effect="{StaticResource VCCC_Effect_TeleEdge}"'


def tag(text, left=0):
    return f'<local:FZTextBlock Text="{text}" {LABEL} Margin="{left},0,3,0"/>'


def val(path):
    return f'<ContentControl Tag="{{Binding {path}.Camber}}" Template="{{StaticResource VCCC_Template_TeleValue}}"/>'


ROW = ('                            <Grid Height="21.5"> <!-- ' + MARK + ': camber, F = front L / R, R = rear L / R -->\n'
       '                                <local:FZTextBlock Text="CAMBER" ' + LABEL + ' HorizontalAlignment="Left"/>\n'
       '                                <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">'
       + tag('F') + val('TireFrontLeft') + tag('/', 3) + val('TireFrontRight')
       + tag('R', 10) + val('TireRearLeft') + tag('/', 3) + val('TireRearRight') + '</StackPanel>\n'
       '                            </Grid>\n')
BOOST_END = '<ContentControl Tag="{Binding Boost}" Template="{StaticResource VCCC_Template_TeleValue}" HorizontalAlignment="Right"/>\n                            </Grid>\n'
KNOB_OLD = '<local:FZMaterial Preset="{StaticResource VCCC_Preset_TeleGateRing}" Color="#40FFB000" Margin="2"/>'
KNOB_NEW = '<local:FZMaterial Preset="{StaticResource VCCC_Preset_TeleGateRing}" Color="#409B30FF" Margin="2"/>'


def fix(t):
    if MARK in t:
        raise SystemExit('already applied')
    for a in (BOOST_END, KNOB_OLD):
        if t.count(a) != 1:
            raise SystemExit(f'not found once: {a[:80]}')
    return t.replace(BOOST_END, BOOST_END + ROW).replace(KNOB_OLD, KNOB_NEW)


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
