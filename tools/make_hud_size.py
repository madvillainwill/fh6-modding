"""UI scale holders: our HUD pieces keep their 66% size and spot whatever the game's User Interface Scale is.

The game's UI scale (Settings > User Interface Scale) multiplies every HUD and menu unit. Everything we placed was
measured at 66%, so at 100% the map, convoy list and telemetry grow from their corners and run off the top / left.
This step wraps each of our pieces in a scale that tools/set_hud_size.py sets to 66 / <your UI scale>, about the
same corner the piece hangs from, so on screen it lands exactly where it does at 66%:

  A_Hud (themes)         minimap block, radar, convoy list: screen bottom-left;
                         XP award popup: screen left-middle; speedo (+ wait spinner): screen bottom-right
  A_Telemetry (themes)   the telemetry panel, about the middle of the 1920x1080 page box (pages scale from there)
  A_NotificationLayer    the convoy pop-up and the FPS line (minimap): screen bottom-left

Committed at 1 (= UI scale 66%). Every holder is a ScaleTransform written ScaleY first, which nothing else uses, so the
bake tool can find them all. Refuses to run twice.  python -I tools/make_hud_size.py
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = 'vibeLiNK UI scale'
THEMES = ['VCCC-DarkMode', 'VCCC-DarkMode-Silver', 'VCCC-DarkMode-GlassArt', 'VCCC-DarkMode-GlassArt-Chase']
ANTHEM = os.path.join('mediapc', 'UI', 'Scenes', 'Anthem')
LAYER = os.path.join(ROOT, 'mods', 'VCCC-Minimap', ANTHEM, 'A_NotificationLayer.xaml')
HOLD = '<ScaleTransform ScaleY="1" ScaleX="1"/>'


def load(p):
    raw = open(p, 'rb').read()
    t = raw.decode('utf-8-sig')
    return t.replace('\r\n', '\n'), raw.startswith(b'\xef\xbb\xbf'), '\r\n' in t


def save(p, t, bom, crlf):
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + (t.replace('\n', '\r\n') if crlf else t).encode('utf-8'))


def close_of(t, start, tag):
    """Index just past the element that opens at start (same tag name, nesting counted, self-closing skipped)."""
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


def line_start(t, i):
    return t.rindex('\n', 0, i) + 1


def wrap(t, start, end, origin, what, extra=''):
    """Put t[start:end] (whole lines) inside a holder Grid."""
    ind = re.match(r' *', t[start:]).group(0)
    head = (f'{ind}<Grid RenderTransformOrigin="{origin}"{extra}><Grid.RenderTransform>{HOLD}</Grid.RenderTransform> '
            f'<!-- {MARK} (tools/make_hud_size.py): {what} -->\n')
    tail_nl = t.index('\n', end) + 1 if '\n' in t[end:] else len(t)
    return t[:start] + head + t[start:tail_nl] + f'{ind}</Grid> <!-- {MARK} -->\n' + t[tail_nl:]


def find_once(t, s):
    if t.count(s) != 1:
        raise SystemExit(f'not found once ({t.count(s)}): {s[:90]}')
    return t.index(s)


def hud(t):
    if MARK in t:
        raise SystemExit('already applied')
    # minimap block: its 1.25x turns about the map's own corner (the control's root carries the 7/19 margin), so it
    # gets a holder like the rest, which turns about the screen corner
    i = line_start(t, find_once(t, '<local:HUDAnnaControl HUDData.Type="HUDStatusAnna"'))
    t = wrap(t, i, close_of(t, t.index('<local:HUDAnnaControl', i), 'local:HUDAnnaControl'), '0,1', 'minimap block, from the bottom-left')
    # speedo + wait spinner: the stack sits in the bottom-right corner with no margin, so its own corner is the screen's
    a = '<StackPanel x:Name="HUDSpeedometerAndHUDStatusConvertible" Orientation="Horizontal" VerticalAlignment="Bottom" HorizontalAlignment="Right">'
    i = find_once(t, a) + len(a)
    t = (t[:i - 1] + ' RenderTransformOrigin="1,1">' + f'<StackPanel.RenderTransform>{HOLD}</StackPanel.RenderTransform> <!-- {MARK}: from the bottom-right -->' + t[i:])
    # each wrap is found afresh, so the order doesn't matter
    i = line_start(t, find_once(t, '<local:HUDCurrencyAwardControl HUDData.Type="HUDStatusCurrencyAward"'))
    t = wrap(t, i, close_of(t, t.index('<local:HUDCurrencyAwardControl', i), 'local:HUDCurrencyAwardControl'), '0,0.5', 'XP popup, from the screen\'s left middle')
    i = line_start(t, find_once(t, '<local:HUDMiniLeaderboardControl HUDData.Type="HUDStatusMiniLeaderboard"'))
    t = wrap(t, i, close_of(t, t.index('<local:HUDMiniLeaderboardControl', i), 'local:HUDMiniLeaderboardControl'), '0,1', 'convoy list, from the bottom-left')
    i = line_start(t, find_once(t, '<Grid x:Name="HUDProximity"'))
    t = wrap(t, i, close_of(t, t.index('<Grid x:Name="HUDProximity"', i), 'Grid'), '0,1', 'radar, from the bottom-left')
    if t.count(HOLD) != 5:
        raise SystemExit(f'expected 5 holders, got {t.count(HOLD)}')
    return t


def tele(t):
    if MARK in t:
        raise SystemExit('already applied')
    c = find_once(t, '<!-- vibeLiNK telemetry: one panel on dark glass')
    m = re.compile(r'<Grid HorizontalAlignment="Left" VerticalAlignment="Bottom" Margin="[-\d.]+,0,0,[-\d.]+" IsHitTestVisible="False">').search(t, c)
    if not m or t.count('\n', c, m.start()) != 1:
        raise SystemExit('telemetry panel not found under its comment')
    s, e = line_start(t, m.start()), close_of(t, m.start(), 'Grid')
    # the panel lives in the stock Grid Margin="72,215,82,132": the holder reaches back out to the page box, so it turns
    # about the page's middle, and an inner grid puts the panel's box back where it was
    ind = t[s:m.start()]
    tail_nl = t.index('\n', e) + 1
    return (t[:s] + f'{ind}<Grid Margin="-72,-215,-82,-132" RenderTransformOrigin="0.5,0.5" IsHitTestVisible="False"><Grid.RenderTransform>{HOLD}</Grid.RenderTransform> '
            f'<!-- {MARK} (tools/make_hud_size.py): about the middle of the page box, where the game scales pages from -->\n'
            f'{ind}<Grid Margin="72,215,82,132">\n' + t[s:tail_nl] + f'{ind}</Grid></Grid> <!-- {MARK} -->\n' + t[tail_nl:])


def layer(t):
    if MARK in t:
        raise SystemExit('already applied')
    # FPS first (later in the file), then the toast; both keep their own lines intact (the installer and the layout
    # tool find them by those lines)
    i = line_start(t, find_once(t, '<!-- vibeLiNK fps:'))
    v = t.index('<Viewbox', i)
    t = wrap(t, i, close_of(t, v, 'Viewbox'), '0,1', 'FPS line, from the bottom-left')
    i = line_start(t, find_once(t, '<!-- vibeLiNK toast:'))
    g = t.index('<Grid', i)
    t = wrap(t, i, close_of(t, g, 'Grid'), '0,1', 'convoy pop-up, from the bottom-left')
    if t.count(HOLD) != 2:
        raise SystemExit(f'expected 2 holders, got {t.count(HOLD)}')
    return t


def main():
    jobs = []
    for th in THEMES:
        for name, fn in (('A_Hud.xaml', hud), ('A_Telemetry.xaml', tele)):
            p = os.path.join(ROOT, 'mods', th, ANTHEM, name)
            t, bom, crlf = load(p)
            jobs.append((p, fn(t), bom, crlf))
    t, bom, crlf = load(LAYER)
    jobs.append((LAYER, layer(t), bom, crlf))
    for p, t, bom, crlf in jobs:
        save(p, t, bom, crlf)
        print('done:', os.path.relpath(p, ROOT))


if __name__ == '__main__':
    main()
