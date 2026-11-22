"""Move the event score box (open drift, PR stunts, drift/speed zones, stunt-party progress) between the game's
spot, bottom centre right under the car, and the top-left column with the rest of the scores, smaller.

It's the installer's "Event score" pick, baked into DarkMode's A_Hud.xaml (every theme ships one) right before
install. The three score controls keep their HUD types and bindings; only where they sit changes, and the info
feed steps down to make room. Running it again with the other mode puts everything back exactly.

python -I tools/set_event_score.py <mod folder> game|topleft
"""
import os
import re
import sys

LINES = ('<local:HUDStuntPartyProgressControl HUDData.Type="HUDStatusStuntPartyProgress" />',
         '<local:HUDRivalsEverywhereControl HUDData.Type="HUDStatusRivalsEverywhere"/>',
         '<local:HUDStagedAmbientEventControl HUDData.Type="HUDStatusStagedAmbientEvent"/>')
MARK = '<!-- VCCC event score: moved to the top-left column (installer setting) -->'
SLOT_TOP, SCALE, FEED_DROP = 284, 0.6, 50   # under the skill block (0.95x: 36 + 260 x 0.95 = 283); the feed moves down by the box's height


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


def to_game(t, nl):
    if MARK not in t:
        return t
    m = re.search(r'[ \t]*<Grid x:Name="VCCC_EventScore"[^>]*Tag="feed (\d+),(\d+)">[^\n]*\n(?:.*\n)*?[ \t]*</Grid>' + re.escape(nl), t)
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
    if mode not in ('game', 'topleft'):
        raise SystemExit('mode is game or topleft')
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
            new = to_topleft(t, nl) if mode == 'topleft' else to_game(t, nl)
            if new is None:
                print(f'skipped {p}: layout not recognised')
                continue
            if new != t:
                open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + new.encode('utf-8'))
                done += 1
    print(f'event score {mode}: {done} file(s) changed in {folder}')


if __name__ == '__main__':
    main()
