"""Builds VCCC-Splash: two club shots as the launch splash images.

SplashScreen.png    1920x1080 PNG, the big image while the game starts
AppWindowSplash.bmp 620x300 24-bit BMP, the small window splash

Both sit in the Content root and belong to the Xbox package, so Deploy-Mod only takes them from a mod
whose mod.json says "packageSplash": true. A Verify/Repair puts the stock ones back; F reinstalls.
Sources are 3840x1600 shots from work/club_shots (local only), so the output is gitignored too.

    python -I tools/make_splash_images.py [--big c0702 --big-x 300] [--small c0175]
"""
import argparse
import os
import struct
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'work', 'club_shots')
OUT = os.path.join(ROOT, 'mods', 'VCCC-Splash')


def ffmpeg(args):
    subprocess.run(['ffmpeg', '-v', 'error', '-y'] + args, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--big', default='c0702', help='shot for SplashScreen.png')
    ap.add_argument('--big-x', type=int, default=300, help='left edge of the 16:9 crop in the 3840-wide shot')
    ap.add_argument('--small', default='c0175', help='shot for AppWindowSplash.bmp')
    a = ap.parse_args()

    big = os.path.join(OUT, 'SplashScreen.png')
    # 21:9 -> 16:9: a 2844x1600 window, then down to 1920x1080
    ffmpeg(['-i', os.path.join(SHOTS, a.big + '.png'),
            '-vf', f'crop=2844:1600:{a.big_x}:0,scale=1920:1080:flags=lanczos', '-frames:v', '1', big])
    small = os.path.join(OUT, 'AppWindowSplash.bmp')
    # whole frame (minus the top 40 px, where a perf overlay can sit), letterboxed in black
    ffmpeg(['-i', os.path.join(SHOTS, a.small + '.png'),
            '-vf', 'crop=3840:1560:0:40,scale=620:252:flags=lanczos,pad=620:300:0:24:black',
            '-pix_fmt', 'bgr24', '-frames:v', '1', small])

    w, h = struct.unpack('>II', open(big, 'rb').read(24)[16:24])
    d = open(small, 'rb').read(30)
    bw, bh = struct.unpack('<ii', d[18:26])
    bpp = struct.unpack('<H', d[28:30])[0]
    assert (w, h) == (1920, 1080), (w, h)
    assert (bw, abs(bh), bpp) == (620, 300, 24), (bw, bh, bpp)
    print(f'{big}  {w}x{h}\n{small}  {bw}x{abs(bh)} {bpp}-bit')


if __name__ == '__main__':
    main()
