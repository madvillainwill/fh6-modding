"""VCCC-MapIcons-Mono (menu title VCCC-MapIcons-Smoke): every map icon in greyscale, the smoky half of the look.
The darker half is a grey tint on the icons in the map XML (tools/make_map_v49.py, inside VCCC-Minimap's UI.zip).

The map's icons are BC7 textures (swatchbin format 6) in media\\UI\\Textures\\(hires\\)data_bound\\Horizon_Map.zip,
under icons/MapIcons/. Each one is rewritten block by block with bc7.grey_block(), which greys the endpoint colours
in place (no decode / re-encode for almost every block, so the icons keep their exact shapes and alpha). The files
ship loose, overriding the zip entries one by one (the same way VCCC-CarArrow overrides the icon sheet).

ForteMapIconSheet.swatchbin is left out: VCCC-Minimap ships that file (its arrow cell spliced in, the rest of the
sheet already greyed by set_minimap_arrows.py), and two mods can't ship the same file. SeeItDriveIt/CarPackCar.swatchbin is
left out too: VCCC-Minimap-CarSprite owns it (its car sprite), and two mods can't ship the same file. The payload is
built locally (~96 MB) and not kept in Git; rerun after a game update.

python -I tools/make_map_icons_mono.py
"""
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bc7  # noqa: E402
import game_path  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = game_path.media('UI', 'Textures')
MOD = os.path.join(ROOT, 'mods', 'VCCC-MapIcons-Mono')
ZIPS = [('data_bound', os.path.join(TEX, 'data_bound', 'Horizon_Map.zip')),
        (os.path.join('hires', 'data_bound'), os.path.join(TEX, 'hires', 'data_bound', 'Horizon_Map.zip'))]
SKIP = {'icons/MapIcons/ForteMapIconSheet.swatchbin',            # VCCC-Minimap's file (and CarArrow's)
        'icons/MapIcons/SeeItDriveIt/CarPackCar.swatchbin'}   # VCCC-Minimap-CarSprite's file (its car sprite)
HEADER = 140


def grey_swatchbin(d):
    if d[:4] != b'burG' or d[0x5B] != 6:
        raise ValueError('not a BC7 swatchbin')
    # every 16-byte block after the header: the main image and, where a file has them, its smaller mip levels
    # (115 of the 944 files carry mips; leaving those coloured showed up as colour in the far-zoom icons)
    if (len(d) - HEADER) % 16:
        raise ValueError('block data not a multiple of 16 bytes')
    return d[:HEADER] + b''.join(bc7.grey_block(d[i:i + 16]) for i in range(HEADER, len(d), 16))


def main():
    n = 0
    for sub, zp in ZIPS:
        z = zipfile.ZipFile(zp)
        for name in z.namelist():
            if not name.startswith('icons/MapIcons/') or not name.endswith('.swatchbin') or name in SKIP:
                continue
            out = os.path.join(MOD, 'mediapc', 'UI', 'Textures', sub, 'Horizon_Map', *name.split('/'))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'wb').write(grey_swatchbin(z.read(name)))
            n += 1
    meta = os.path.join(MOD, 'mod.json')
    if not os.path.exists(meta):
        json.dump({'order': 46, 'title': 'VCCC-MapIcons-Smoke', 'category': 'map',
                   'summary': 'Smoky map icons: every event, dealer and collectable icon in greyscale on both maps.'},
                  open(meta, 'w', encoding='utf-8'), separators=(',', ':'))
    print(f'{MOD}: {n} icon files in greyscale')


if __name__ == '__main__':
    main()
