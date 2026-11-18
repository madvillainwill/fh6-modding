"""Build VCCC-MapHD: a level-4 (16 x 16 tiles, 16384^2) map art layer for the HUD minimap. Reads the game, never writes it.

  python -I tools/make_map_hd.py [--game "<Content folder>"] [--season Summer ...] [--jobs 16] [--xml-only]

Per season (Autumn, Spring, Summer, Winter):
  1. Decodes level 3 of media/ui/textures/data_bound/Map_Brio_<Season>.zip (8 x 8 tiles '3-<row>-<col>.swatchbin',
     1024^2 BC1 each, 140-byte 'burG' header).
  2. Upscales each level-3 tile 2x with the vibecheckGPS recipe (light denoise, lanczos, unsharp on brightness), using
     32 texels of its neighbours as margin so there are no seams.
  3. Cuts the 2048^2 result into four 1024^2 quadrants, BC1-encodes them (tools/bc1.py, 4-colour blocks only) and
     writes them with the level-3 header as '4-<row>-<col>.swatchbin': 4-r-c is quadrant (r % 2, c % 2) of
     3-(r // 2)-(c // 2). Output: mods/VCCC-MapHD/mediapc/UI/Textures/Data_Bound/Map_Brio_<Season>/.

Then writes mods/VCCC-MapHD/mediapc/UI/MapProfiles/MapProfileBrioHud.xml: VCCC-Minimap's copy (from its UI.zip) plus
background_tiles_4 / background_textures_4_load_on_demand and a level-4 tiles_fow symbolizer drawn above the level-3
ones (level 3 stays underneath until the level-4 tiles have loaded).

Rerun after a game update that touches the map art, and after every minimap rebuild (the profile is a copy).
Deterministic. Needs numpy and ffmpeg on PATH.
"""
import argparse
import os
import shutil
import struct
import subprocess
import sys
import time
import zipfile
import xml.etree.ElementTree as ET
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(REPO, 'gps'))
from bc1 import decode_bc1, encode_bc1                        # noqa: E402
from make_gps_tiles import find_game                          # noqa: E402

SEASONS = ('Autumn', 'Spring', 'Summer', 'Winter')
MAPZIP = os.path.join('media', 'ui', 'textures', 'data_bound', 'Map_Brio_{}.zip')
MOD = os.path.join(REPO, 'mods', 'VCCC-MapHD')
OUT = os.path.join(MOD, 'mediapc', 'UI', 'Textures', 'Data_Bound', 'Map_Brio_{}')
XML_OUT = os.path.join(MOD, 'mediapc', 'UI', 'MapProfiles', 'MapProfileBrioHud.xml')
MINIMAP_ZIP = os.path.join(REPO, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
PROFILE = 'MapProfiles/MapProfileBrioHud.xml'
TMP = os.path.join(REPO, 'work', '_maphd')

HDR, SRC, GRID, MARGIN = 140, 1024, 8, 32
UPSCALE = ('format=yuv444p,hqdn3d=1.5:1.5:0:0,scale=iw*2:ih*2:flags=lanczos+accurate_rnd,'
           'unsharp=5:5:0.8:5:5:0.0,format=rgb24')                # same as gps/make_gps_tiles.py
FF = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin']


def read_tile(zf, name):
    d = zf.read(name)
    w, h = struct.unpack_from('<II', d, 0x4C)
    fmt = struct.unpack_from('<I', d, 0x74)[0]
    if d[:4] != b'burG' or fmt != 0 or (w, h) != (SRC, SRC) or len(d) != HDR + SRC * SRC // 2:
        raise ValueError(f'{name}: expected a 1024x1024 BC1 swatchbin')
    return d[:HDR], decode_bc1(d[HDR:], w, h)


def _decode_job(a):
    zpath, mm, r, c = a
    with zipfile.ZipFile(zpath) as z:
        hdr, t = read_tile(z, f'3-{r}-{c}.swatchbin')
    m = np.memmap(mm, np.uint8, 'r+', shape=(GRID * SRC, GRID * SRC, 3))
    m[r * SRC:(r + 1) * SRC, c * SRC:(c + 1) * SRC] = t
    m.flush()
    del m
    return hdr


def _tile_job(a):
    mm, out, hdr, r, c = a
    n = GRID * SRC
    m = np.memmap(mm, np.uint8, 'r', shape=(n, n, 3))
    y0, y1, x0, x1 = r * SRC - MARGIN, (r + 1) * SRC + MARGIN, c * SRC - MARGIN, (c + 1) * SRC + MARGIN
    reg = np.array(m[max(y0, 0):min(y1, n), max(x0, 0):min(x1, n)])
    del m
    reg = np.pad(reg, ((max(-y0, 0), max(y1 - n, 0)), (max(-x0, 0), max(x1 - n, 0)), (0, 0)), mode='edge')
    side = SRC + 2 * MARGIN
    res = subprocess.run(FF + ['-filter_threads', '1', '-threads', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                               '-s', f'{side}x{side}', '-i', '-', '-vf', UPSCALE,
                               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         input=reg.tobytes(), capture_output=True, check=True)
    up = np.frombuffer(res.stdout, np.uint8).reshape(side * 2, side * 2, 3)
    img = up[MARGIN * 2:MARGIN * 2 + SRC * 2, MARGIN * 2:MARGIN * 2 + SRC * 2]
    for qr in (0, 1):
        for qc in (0, 1):
            q = np.ascontiguousarray(img[qr * SRC:(qr + 1) * SRC, qc * SRC:(qc + 1) * SRC])
            with open(os.path.join(out, f'4-{2 * r + qr}-{2 * c + qc}.swatchbin'), 'wb') as f:
                f.write(hdr + encode_bc1(q))
    return r, c


def build_season(pool, game, season):
    zpath = os.path.join(game, MAPZIP.format(season))
    out = OUT.format(season)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith('.swatchbin'):
            os.remove(os.path.join(out, f))
    os.makedirs(TMP, exist_ok=True)
    mm = os.path.join(TMP, 'level3.u8')
    np.memmap(mm, np.uint8, 'w+', shape=(GRID * SRC, GRID * SRC, 3)).flush()
    t0 = time.perf_counter()
    hdrs = set(pool.imap_unordered(_decode_job, [(zpath, mm, r, c) for r in range(GRID) for c in range(GRID)]))
    if len(hdrs) != 1:
        raise SystemExit(f'{season}: level-3 headers differ ({len(hdrs)} kinds); not safe to reuse one')
    hdr = hdrs.pop()
    t1 = time.perf_counter()
    for _ in pool.imap_unordered(_tile_job, [(mm, out, hdr, r, c) for r in range(GRID) for c in range(GRID)]):
        pass
    print(f'{season:<7} decode {t1 - t0:5.1f} s, upscale+encode {time.perf_counter() - t1:6.1f} s, '
          f'{len(os.listdir(out))} tiles')


# ---------------------------------------------------------------- profile

RESOURCES = (
    '            <!-- VCCC-MapHD: level 4 = 16x16 tiles, the level-3 art upscaled 2x (tools/make_map_hd.py) -->\r\n'
    '            <Resource key="background_tiles_4" horizontal="16" vertical="16"/>\r\n'
    '            <Resource key="background_textures_4_load_on_demand" value="Data_Bound\\Map_Brio_[season]\\4.png"'
    ' load_on_demand="True" />\r\n')
SYMBOLIZER = (
    '          <Symbolizer type="tiles_fow" sort_order="2" wait_for_load="false"><Texture resource_key="background_textures_4_load_on_demand"/>'
    '<TexturePriority value="low" load_in_background="true" /><ColourPrimary r="255" g="255" b="255" a="140"/>'
    '<VisibleRange resource_key="vccc_tiles_visible_range"/>'
    ' <!-- VCCC-MapHD: level 4 (16x16) over the level-3 layers, which stay as the fallback while it loads;'
    ' dimmed like level 3 (minimap 41+), so the dark glass look stays -->'
    '<TransformScale resource_key="background_size" order="0"/><TransformIconPosition order="10000"/>'
    '<TransformTranslate resource_key="background_offset" order="10"/><Tiles resource_key="background_tiles_4"/>'
    '<Season resource_key="texture_season_replace_string"/></Symbolizer>\r\n')


def build_xml():
    with zipfile.ZipFile(MINIMAP_ZIP) as z:
        src = z.read(PROFILE)
    bom = src.startswith(b'\xef\xbb\xbf')
    text = src.decode('utf-8-sig')
    crlf = '\r\n' in text
    t = text.replace('\r\n', '\n')
    res, sym = RESOURCES.replace('\r\n', '\n'), SYMBOLIZER.replace('\r\n', '\n')
    if 'background_tiles_4' in t:
        raise SystemExit('minimap profile already has level 4')
    anchor = '        </ResourceGroup>\n'
    assert t.count(anchor) == 1, 'ResourceGroup end not found once'
    t = t.replace(anchor, res + anchor)
    anchor = '          <Symbolizer type="fog_of_war" sort_order="9">\n'
    assert t.count(anchor) == 1, 'fog_of_war symbolizer not found once'
    t = t.replace(anchor, sym + anchor)
    if crlf:
        t = t.replace('\n', '\r\n')
    data = (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')
    ET.fromstring(data)                                         # strict parse
    os.makedirs(os.path.dirname(XML_OUT), exist_ok=True)
    with open(XML_OUT, 'wb') as f:
        f.write(data)
    print(f'profile {XML_OUT} ({len(data)} bytes, {"CRLF" if crlf else "LF"}, {"BOM" if bom else "no BOM"})')


def main():
    ap = argparse.ArgumentParser(description='Build VCCC-MapHD (level-4 minimap art).')
    ap.add_argument('--game', help='folder holding forzahorizon6.exe (default: fh6.config.psd1, else auto)')
    ap.add_argument('--season', nargs='+', choices=SEASONS, default=list(SEASONS))
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 4)
    ap.add_argument('--xml-only', action='store_true')
    a = ap.parse_args()
    t0 = time.perf_counter()
    build_xml()
    if a.xml_only:
        return
    if not shutil.which('ffmpeg'):
        sys.exit('ffmpeg is not on PATH.')
    game = find_game(a.game)
    print(f'game    {game}')
    with Pool(max(1, a.jobs)) as pool:
        for season in a.season:
            build_season(pool, game, season)
    shutil.rmtree(TMP, ignore_errors=True)
    print(f'done in {time.perf_counter() - t0:.1f} s')


if __name__ == '__main__':
    main()
