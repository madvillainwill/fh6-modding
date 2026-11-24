"""UI scale holders, round 2 (after tools/make_hud_size.py), from a review of round 1:

  radar     the radar's holder turned about the screen's bottom-left, which is only right when the radar is docked next
            to the map (game setting RightBottom, the one we move). In every other spot the game centres it or hangs it
            from the right, and the holder dragged it off its spot. Now the holder's scale comes from the radar setting:
            the baked factor when docked, 1 (the game's own size and spot) anywhere else. Same MappingConverter-into-a-
            ScaleTransform pattern the stock HUDActivationControl uses.
  top-left  the skill score, the event score box and the info feed hang from the top-left and weren't held, so at a
            bigger UI scale the feed grew down into the held convoy list. They get a holder about the screen's top-left.

Every theme A_Hud. Run in the game-default event score state (set_event_score.py <theme> game first): the event score
box then lands inside the top-left holder whenever it's moved there. Refuses to run twice.
python -I tools/make_hud_size_v2.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = 'vibeLiNK UI scale 2'
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
HUD = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem', 'A_Hud.xaml')
HOLD = '<ScaleTransform ScaleY="1" ScaleX="1"/>'
RADAR_OLD = re.compile(r'<Grid RenderTransformOrigin="0,1"><Grid\.RenderTransform><ScaleTransform ScaleY="([\d.]+)" ScaleX="\1"/></Grid\.RenderTransform> '
                       r'<!-- vibeLiNK UI scale \(tools/make_hud_size\.py\): radar, from the bottom-left -->')
BIND = '{Binding ProximityRadarPosition, Converter={StaticResource VCCC_Converter_RadarPosition_to_Hold}}'
RADAR_NEW = (f'<Grid RenderTransformOrigin="0,1"><Grid.RenderTransform><ScaleTransform ScaleX="{BIND}" ScaleY="{BIND}"/></Grid.RenderTransform> '
             f'<!-- {MARK}: radar, from the bottom-left, only while docked (VCCC_Converter_RadarPosition_to_Hold) -->')


def load(p):
    raw = open(p, 'rb').read()
    t = raw.decode('utf-8-sig')
    return t.replace('\r\n', '\n'), raw.startswith(b'\xef\xbb\xbf'), '\r\n' in t


def save(p, t, bom, crlf):
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + (t.replace('\n', '\r\n') if crlf else t).encode('utf-8'))


def line_start(t, i):
    return t.rindex('\n', 0, i) + 1


def close_of(t, start, tag):
    depth = 0
    for m in re.finditer(rf'<(/?){re.escape(tag)}(?=[\s>/])[^>]*?(/?)>', t[start:]):
        if m.group(1):
            depth -= 1
            if depth == 0:
                return start + m.end()
        elif not m.group(2):
            depth += 1
        elif depth == 0:
            return start + m.end()
    raise SystemExit(f'unclosed <{tag}>')


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    if 'vibeLiNK UI scale (tools/make_hud_size.py)' not in t:
        raise SystemExit('needs tools/make_hud_size.py first')
    if 'x:Name="VCCC_EventScore"' in t:
        raise SystemExit('event score is in the top-left slot: run set_event_score.py <theme> game first')
    # radar: scale from the radar setting
    m = list(RADAR_OLD.finditer(t))
    if len(m) != 1:
        raise SystemExit(f'radar holder not found once ({len(m)})')
    t = t[:m[0].start()] + RADAR_NEW + t[m[0].end():]
    k = t.index('x:Key="VCCC_Converter_RadarPosition_to_Margin"')
    e = t.index('</local:MappingConverter>', k) + len('</local:MappingConverter>')
    e = t.index('\n', e) + 1
    ind = t[line_start(t, k):k][:len(t[line_start(t, k):k]) - len(t[line_start(t, k):k].lstrip())]
    conv = (f'{ind}<local:MappingConverter x:Key="VCCC_Converter_RadarPosition_to_Hold" Default="1"> <!-- {MARK}: docked = the UI scale factor (set_hud_size.py), any other spot = the game\'s own -->\n'
            f'{ind}    <local:MappingConverterEntry Key="{{x:Static local:ProximityRadarPositionOptionsEnum.RightBottom}}" Value="1"/> <!-- vibeLiNK UI scale: radar hold -->\n'
            f'{ind}</local:MappingConverter>\n')
    t = t[:e] + conv + t[e:]
    # top-left column: info feed .. skill block
    f = t.index('<local:HUDInfoFeedControl HUDData.Type="HUDStatusInfoFeed"')
    s = line_start(t, f)
    sk = t.index('<Grid x:Name="HUDSkill"', f)
    end = close_of(t, sk, 'Grid')
    end = t.index('\n', end) + 1
    ind = t[s:f]
    t = (t[:s] + f'{ind}<Grid RenderTransformOrigin="0,0"><Grid.RenderTransform>{HOLD}</Grid.RenderTransform> '
         f'<!-- {MARK}: skill score, event score box and info feed, from the top-left -->\n' + t[s:end] + f'{ind}</Grid> <!-- {MARK} -->\n' + t[end:])
    if t.count(HOLD) != 5:
        raise SystemExit(f'expected 5 literal holders, got {t.count(HOLD)}')
    return t


def main():
    jobs = []
    for th in THEMES:
        p = os.path.join(ROOT, 'mods', th, HUD)
        t, bom, crlf = load(p)
        jobs.append((p, hud(t), bom, crlf))
    for p, t, bom, crlf in jobs:
        save(p, t, bom, crlf)
        print('done:', os.path.relpath(p, ROOT))


if __name__ == '__main__':
    main()
