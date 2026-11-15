"""Build mods\\NoVignette (and NoVignette-Soft) from the game's own vignette textures.

The screen-darkening overlays are Textures/{,Spring,Summer,Autumn,Winter}Vignette.swatchbin
inside media\\postEffects.zip: 480x270 uncompressed RGBA8 (swatchbin format byte 4), 140-byte
header + w*h*4 pixels. Their middle sits at about 0x7f-0x80, so 0x80 grey is "no change"
(overlay blend). The overrides go to mediapc\\PostEffects\\Textures\\ (zip name -> mediapc folder,
the same rule as media\\UI.zip -> mediapc\\UI\\; the game probes mediapc\\PostEffects\\ at startup).

We keep each stock header byte for byte (including its texture GUID) and only replace pixels:
  NoVignette       every pixel 0x80 grey (the third-party "FH6 No Vignette" did this with new
                   random GUIDs, at mediapc\\Textures\\, a folder the game has no stock area for)
  NoVignette-Soft  every pixel halfway between stock and 0x80 (half-strength vignette)

Usage: python -I make_novignette.py <game Content folder> <mods folder>
"""
import os
import struct
import sys
import zipfile

NAMES = ['Vignette', 'SpringVignette', 'SummerVignette', 'AutumnVignette', 'WinterVignette']
HEADER = 140
REL = os.path.join('mediapc', 'PostEffects', 'Textures')


def build(stock, mode):
    w, h = struct.unpack_from('<II', stock, 76)
    if stock[:4] != b'burG' or stock[0x5B] != 4 or len(stock) != HEADER + w * h * 4:
        raise SystemExit('unexpected swatchbin layout (game update?): refusing to guess')
    px = bytearray(stock[HEADER:])
    if mode == 'off':
        px[:] = b'\x80\x80\x80\xff' * (w * h)
    else:
        for i in range(0, len(px), 4):
            for c in range(3):
                px[i + c] = (px[i + c] + 0x80 + 1) // 2
    return stock[:HEADER] + bytes(px)


def main():
    game, mods = sys.argv[1], sys.argv[2]
    z = zipfile.ZipFile(os.path.join(game, 'media', 'postEffects.zip'))
    for mod, mode in (('NoVignette', 'off'), ('NoVignette-Soft', 'soft')):
        out = os.path.join(mods, mod, REL)
        os.makedirs(out, exist_ok=True)
        for n in NAMES:
            data = build(z.read(f'Textures/{n}.swatchbin'), mode)
            with open(os.path.join(out, n + '.swatchbin'), 'wb') as f:
                f.write(data)
        print(f'{mod}: {len(NAMES)} textures -> {out}')


if __name__ == '__main__':
    main()
