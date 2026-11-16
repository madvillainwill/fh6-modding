"""Minimap build 17 from build 16, all four variants: crisp roads up close, map art at speed.

The map art (level-3 tiles, the most detailed the game ships) is stretched about 4x
at our close zoom, so it looks soft. The game's own HUD map skips the art and draws
vector roads only. Build 17 does both: the art layer gets a VisibleRange on the
minimap camera distance, so at low speed you get crisp roads only and the art
fades in as the speed zoom pulls the camera out.

That distance is on the same scale as A_Double_MiniMap_MinDistance/MaxDistance in
HUDAnnaControl (262.5 slow ... 328 fast since build 11), which is why the defaults
sit between the two: art starts at 295 and is full by 322.

python -I tools/make_minimap_17.py [--from 295] [--full 322]
"""
import argparse
import os
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'builds', 'minimap')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'b17')
ENTRY = 'MapProfiles/MapProfileBrioHud.xml'
JOBS = [('UI_16_glow.zip', 'UI_17_hybrid.zip'),
        ('UI_16s_glow_h512.zip', 'UI_17s_hybrid_h512.zip'),
        ('UI_16n_glow_northup.zip', 'UI_17n_hybrid_northup.zip'),
        ('UI_16ns_glow_northup_h512.zip', 'UI_17ns_hybrid_northup_h512.zip')]
TEX = '<Texture resource_key="background_textures_3_load_on_demand"/>'
RES_ANCHOR = '            <Resource Key="symbolizer_track_route" type="line_coloured" sort_order="164">'


def build(src, a):
    """Hang a VisibleRange off the level-3 tiles texture and define it next to the
    track-route resource. Fades in between min_distance and min_fade_distance; the
    zeros on the far side mean no far cut-off."""
    nl = '\r\n' if '\r\n' in src else '\n'
    t = src.replace('\r\n', '\n')
    if t.count(TEX) != 1 or t.count(RES_ANCHOR) != 1:
        raise SystemExit('BrioHud layout not as expected')
    t = t.replace(TEX, TEX + '<VisibleRange resource_key="vccc_tiles_visible_range"/>')
    t = t.replace(RES_ANCHOR,
                  f'            <!-- VCCC 17: map art only when the speed zoom pulls out (camera distance {a.start}+, full by {a.full}); slower = crisp vector roads -->\n'
                  f'            <Resource key="vccc_tiles_visible_range" min_distance="{a.start}" min_fade_distance="{a.full}" max_distance="0" max_fade_distance="0" />\n'
                  + RES_ANCHOR)
    return t.replace('\n', nl)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='start', type=float, default=295)
    ap.add_argument('--full', type=float, default=322)
    a = ap.parse_args()
    os.makedirs(W, exist_ok=True)
    for src, dst in JOBS:
        raw = zipfile.ZipFile(os.path.join(B, src)).read(ENTRY)
        bom = raw.startswith(b'\xef\xbb\xbf')
        data = (b'\xef\xbb\xbf' if bom else b'') + build(raw.decode('utf-8-sig'), a).encode('utf-8')
        xml.dom.minidom.parseString(data)
        p = os.path.join(W, dst + '__MapProfileBrioHud.xml')
        open(p, 'wb').write(data)
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), os.path.join(B, src),
                            os.path.join(B, dst), f'{ENTRY}={p}'], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'repack failed {dst}:\n{r.stdout}\n{r.stderr}')
        print(f'{dst}: parse OK, {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
