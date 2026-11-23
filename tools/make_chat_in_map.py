"""Minimap: ForzaLink chat cards move from above the map frame (where they ran into the convoy list) into the map,
in the spot the four LINK / CHAT options open, right under the chips. The game already fades the cards in as the
options close, so they take turns: options while you pick, then the messages. New cards stack downward.
Refuses to run twice.

python -I tools/make_chat_in_map.py [zip ...]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402
import make_sat_sequence as seq  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'chat in map'
WIDTH, SCALE = 300, 0.85        # in the 1.25x navi stack: about as wide as the map's left half


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    nl = '\r\n' if '\r\n' in t else '\n'
    h = t.index('<Grid x:Name="VCCC_History"')
    hs = t.rindex('\n', 0, h) + 1
    he = seq.close_grid(t, h)
    he = t.index('\n', he) + 1
    hist = t[hs:he]
    t = t[:hs] + t[he:]
    head_old = re.search(r'<Grid x:Name="VCCC_History"[^>]*>', hist).group(0)
    head_new = (f'<Grid x:Name="VCCC_History" Width="{WIDTH}" HorizontalAlignment="Left" VerticalAlignment="Top" Margin="7,82,0,0" '
                f'ZPanel.ZIndex="11" IsHitTestVisible="False" RenderTransformOrigin="0,0"> <!-- {MARK}: under the chips, where the options open -->')
    hist = hist.replace(head_old, head_new, 1)
    hist = re.sub(r'<ScaleTransform ScaleX="[\d.]+" ScaleY="[\d.]+"/>', f'<ScaleTransform ScaleX="{SCALE}" ScaleY="{SCALE}"/>', hist, count=1)
    hist, n = re.subn(r'(<StackPanel x:Name="HistoryItems"[^>]*?)VerticalAlignment="Bottom"', r'\1VerticalAlignment="Top"', hist, count=1)
    if n != 1:
        raise SystemExit('HistoryItems alignment not found')
    st = t.index('<Grid x:Name="VCCC_Stack"')
    se = seq.close_grid(t, st)
    close = t.rindex('</Grid>', st, se)
    ind = ' ' * (len(t[t.rindex('\n', 0, close) + 1:close]) + 4)
    hist = ''.join(ind + ln.lstrip() + nl if ln.strip() else nl for ln in hist.replace('\r\n', '\n').split('\n')[:-1])
    return t[:close] + hist + t[close:]


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: chat cards inside the map, under the chips')


if __name__ == '__main__':
    main()
