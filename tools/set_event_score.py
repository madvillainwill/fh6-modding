"""Move the event score box (open drift, PR stunts, drift/speed zones, stunt-party progress) between the game's
spot, bottom centre right under the car, and the top-left column with the rest of the scores, smaller.

It's the installer's "Event score" pick, baked into DarkMode's A_Hud.xaml (every theme ships one) right before
install. The three score controls keep their HUD types and bindings; only where they sit changes, and the info
feed steps down to make room. Running it again with the other mode puts everything back exactly.

python -I tools/set_event_score.py <mod folder> game|topleft|mapcorner
  mapcorner: small, inside the minimap's bottom-right corner (the top-left box clipped behind a long convoy list)
"""
import os
import re
import sys

LINES = ('<local:HUDStuntPartyProgressControl HUDData.Type="HUDStatusStuntPartyProgress" />',
         '<local:HUDRivalsEverywhereControl HUDData.Type="HUDStatusRivalsEverywhere"/>',
         '<local:HUDStagedAmbientEventControl HUDData.Type="HUDStatusStagedAmbientEvent"/>')
MARK = '<!-- VCCC event score: moved to the top-left column (installer setting) -->'
SLOT_TOP, SCALE, FEED_DROP = 337, 0.6, 50   # under the skill block (1.15x: 36 + 260 x 1.15 = 335); the feed moves down by the box's height


def to_topleft(t, nl):
    if MARK in t:
        # already baked: make sure the feed still sits under the box (a layout rebuild can move it back)
        tag = re.search(r'<Grid x:Name="VCCC_EventScore"[^>]*Tag="feed (\d+),(\d+)"', t)
        if tag:
            x, y = int(tag.group(1)), int(tag.group(2))
            t = re.sub(r'(<local:HUDInfoFeedControl HUDData\.Type="HUDStatusInfoFeed"[^>]*?Margin=")\d+,\d+,0,0(")', rf'\g<1>{x},{y + FEED_DROP},0,0\g<2>', t, count=1)
        return t
    m = re.search(r'([ \t]*)' + re.escape(LINES[0]) + re.escape(nl) + r'[ \t]*' + re.escape(LINES[1])
                  + re.escape(nl) + r'[ \t]*' + re.escape(LINES[2]) + re.escape(nl), t)
    feed = re.search(r'(<local:HUDInfoFeedControl HUDData\.Type="HUDStatusInfoFeed"[^>]*?Margin=")(\d+),(\d+),0,0(")', t)
    if not m or not feed:
        return None
    ind = m.group(1)
    t = t[:m.start()] + ind + MARK + nl + t[m.end():]
    x, y = int(feed.group(2)), int(feed.group(3))
    feed = re.search(r'(<local:HUDInfoFeedControl HUDData\.Type="HUDStatusInfoFeed"[^>]*?Margin=")(\d+),(\d+),0,0(")', t)
    t = t[:feed.start()] + feed.group(1) + f'{x},{y + FEED_DROP},0,0' + feed.group(4) + t[feed.end():]
    line_start = t.rindex(nl, 0, feed.start()) + len(nl)
    fi = re.match(r'[ \t]*', t[line_start:]).group(0)
    slot = (f'{fi}<Grid x:Name="VCCC_EventScore" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="{x},{SLOT_TOP},0,0" '
            f'RenderTransformOrigin="0,0" Tag="feed {x},{y}"> <!-- VCCC event score: top-left, small (installer setting) -->{nl}'
            f'{fi}    <Grid.RenderTransform><ScaleTransform ScaleX="{SCALE}" ScaleY="{SCALE}"/></Grid.RenderTransform>{nl}'
            + ''.join(f'{fi}    {ln[:-2].rstrip()} VerticalAlignment="Top"/>{nl}' for ln in LINES)
            + f'{fi}</Grid>{nl}')
    return t[:line_start] + slot + t[line_start:]


CORNER_W = 400                                   # the slot's width; the box hugs its right edge
CORNER_IN = 8                                    # in from the map's right and bottom edges
CORNER_NOTE = 'in the map corner (installer setting)'
TOPLEFT_NOTE = 'top-left, small (installer setting)'


def to_corner(t, nl):
    """From the game form: the three controls into a slot inside the map's bottom-right corner (Standard layout)."""
    if MARK in t:
        return t
    import set_minimap_layout as lay
    g = lay.geometry(lay.presets()['Standard'])
    right, bottom = g['map_left'] + g['map_w'] - CORNER_IN, g['map_bottom'] + CORNER_IN
    m = re.search(r'([ \t]*)' + re.escape(LINES[0]) + re.escape(nl) + r'[ \t]*' + re.escape(LINES[1])
                  + re.escape(nl) + r'[ \t]*' + re.escape(LINES[2]) + re.escape(nl), t)
    feed = re.search(r'(<local:HUDInfoFeedControl HUDData\.Type="HUDStatusInfoFeed"[^>]*?Margin=")(\d+),(\d+),0,0(")', t)
    if not m or not feed:
        return None
    t = t[:m.start()] + m.group(1) + MARK + nl + t[m.end():]
    feed = re.search(r'(<local:HUDInfoFeedControl HUDData\.Type="HUDStatusInfoFeed"[^>]*?Margin=")(\d+),(\d+),0,0(")', t)
    x, y = feed.group(2), feed.group(3)
    line_start = t.rindex(nl, 0, feed.start()) + len(nl)
    fi = re.match(r'[ \t]*', t[line_start:]).group(0)
    slot = (f'{fi}<Grid x:Name="VCCC_EventScore" HorizontalAlignment="Left" VerticalAlignment="Bottom" Width="{CORNER_W}" '
            f'Margin="{round(right - CORNER_W, 3):g},0,0,{round(bottom, 3):g}" Tag="feed {x},{y}"> <!-- VCCC event score: {CORNER_NOTE} -->{nl}'
            f'{fi}    <Grid HorizontalAlignment="Right" VerticalAlignment="Bottom" RenderTransformOrigin="1,1">{nl}'
            f'{fi}        <Grid.RenderTransform><ScaleTransform ScaleX="{SCALE}" ScaleY="{SCALE}"/></Grid.RenderTransform>{nl}'
            + ''.join(f'{fi}        {ln[:-2].rstrip()} HorizontalAlignment="Right" VerticalAlignment="Bottom"/>{nl}' for ln in LINES)
            + f'{fi}    </Grid>{nl}{fi}</Grid>{nl}')
    return t[:line_start] + slot + t[line_start:]


def to_game(t, nl):
    if MARK not in t:
        return t
    tail = r'(?:.*\n)*?[ \t]*</Grid>\r?\n[ \t]*</Grid>' if CORNER_NOTE in t else r'(?:.*\n)*?[ \t]*</Grid>'
    m = re.search(r'[ \t]*<Grid x:Name="VCCC_EventScore"[^>]*Tag="feed (\d+),(\d+)">[^\n]*\n' + tail + re.escape(nl), t)
    if not m:
        return None
    x, y = m.group(1), m.group(2)
    t = t[:m.start()] + t[m.end():]
    t = re.sub(r'(<local:HUDInfoFeedControl HUDData\.Type="HUDStatusInfoFeed"[^>]*?Margin=")\d+,\d+,0,0(")', rf'\g<1>{x},{y},0,0\g<2>', t, count=1)
    i = t.index(MARK)
    ind = t[t.rindex(nl, 0, i) + len(nl):i]
    return t[:i] + (nl + ind).join(LINES) + t[i + len(MARK):]


def main():
    folder, mode = sys.argv[1], sys.argv[2]
    if mode not in ('game', 'topleft', 'mapcorner'):
        raise SystemExit('mode is game, topleft or mapcorner')
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    done = 0
    for d, _, files in os.walk(folder):
        for f in files:
            if f.lower() != 'a_hud.xaml':
                continue
            p = os.path.join(d, f)
            raw = open(p, 'rb').read()
            bom = raw.startswith(b'\xef\xbb\xbf')
            t = raw.decode('utf-8-sig')
            nl = '\r\n' if '\r\n' in t else '\n'
            if mode == 'game':
                new = to_game(t, nl)
            else:   # through the game form, so switching between the two spots is clean
                want = CORNER_NOTE if mode == 'mapcorner' else TOPLEFT_NOTE
                base = t if want in t else to_game(t, nl)
                new = None if base is None else (base if want in base else (to_corner(base, nl) if mode == 'mapcorner' else to_topleft(base, nl)))
            if new is None:
                print(f'skipped {p}: layout not recognised')
                continue
            if new != t:
                open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + new.encode('utf-8'))
                done += 1
    print(f'event score {mode}: {done} file(s) changed in {folder}')


if __name__ == '__main__':
    main()
