"""Writes a chevron design into the loose map icon sheets (ForteMapIconSheet, slot 5,0) of the given minimap mod
folders. That one sprite is every player arrow on the minimap and pause map (other players' chevrons since v4.9zc;
your own map arrow is see-through, the HUD draws it). Only the sheet's chevron cell changes.

python -I tools/set_player_chevron.py <shape> <mod folder> [<mod folder> ...]     (shape: chevron_navi, chevron_fold, ...)
"""
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_car_arrow as m  # noqa: E402


def main():
    shape, mods = sys.argv[1], sys.argv[2:]
    drawer = getattr(m, f'draw_{shape}')
    for zpath, rel, size in m.SHEETS:
        stock = zipfile.ZipFile(zpath).read(m.ENTRY)
        stock = stock[:140] + b''.join(m.bc7.grey_block(stock[i:i + 16]) for i in range(140, len(stock), 16))
        data, worst = m.splice(stock, drawer(size), size)
        for mod in mods:
            dst = os.path.join(mod, rel)
            if not os.path.isdir(os.path.dirname(dst)):
                raise SystemExit(f'{mod}: no icon sheet folder ({rel})')
            open(dst, 'wb').write(data)
        print(f'{shape} {size}px: {len(mods)} mod(s), max BC7 error {worst}/255')


if __name__ == '__main__':
    main()
