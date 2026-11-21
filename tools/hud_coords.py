"""Screenshot pixels <-> UI units, so a screenshot can be turned straight into margins (notes/knowledge/layout.md).

S = k * min(W/1920, H/1080) px per unit (k = the game's User Interface Scale, 0.66 here). The HUD spans the whole
screen (origin = screen corner, default safe area); menu pages are a 1920x1080-unit box centred on screen.

  python -I tools/hud_coords.py px2u 120 1480                 # where is this pixel, in HUD units, from each corner
  python -I tools/hud_coords.py px2u 120 1480 --boxed          # same, inside a centred menu page box
  python -I tools/hud_coords.py box 14 1180 470 1580           # a box drawn in a screenshot -> HUD margins for it
  python -I tools/hud_coords.py u2px 7 0 0 19                  # HUD margin L,T,R,B -> where it lands in px
  python -I tools/hud_coords.py grid shot.png out.png          # unit grid over a screenshot (100 u lines, 500 u bold)

--screen WxH (default 3840x1600), --scale k (default 0.66). A RenderTransform scale s about origin o draws a box at
o + s*(box - o); undo that by hand for scaled elements.
"""
import subprocess
import sys


def opts(argv):
    w, h, k = 3840, 1600, 0.66
    rest = []
    it = iter(argv)
    for a in it:
        if a == '--screen':
            w, h = (int(v) for v in next(it).lower().split('x'))
        elif a == '--scale':
            k = float(next(it))
        else:
            rest.append(a)
    return w, h, k, rest


def scale(w, h, k):
    return k * min(w / 1920, h / 1080)


def bands(w, h, s):
    return (w / s - 1920) / 2, (h / s - 1080) / 2


def main():
    w, h, k, a = opts(sys.argv[1:])
    s = scale(w, h, k)
    boxed = '--boxed' in a
    a = [x for x in a if x != '--boxed']
    if not a:
        print(__doc__)
        return
    cmd, nums = a[0], a[1:]
    bx, by = bands(w, h, s) if boxed else (0, 0)
    wu, hu = w / s, h / s
    print(f'screen {w}x{h}, UI scale {k:g}: 1 unit = {s:.4f} px, screen = {wu:.1f} x {hu:.1f} units'
          + (f', page box band {bx:.1f} / {by:.1f} units' if boxed else ''))
    if cmd == 'px2u':
        x, y = float(nums[0]), float(nums[1])
        ux, uy = x / s - bx, y / s - by
        rx, ry = (w - x) / s - bx, (h - y) / s - by
        print(f'  from left {ux:.1f}, top {uy:.1f}, right {rx:.1f}, bottom {ry:.1f} units')
        print(f'  from centre {(x - w / 2) / s:+.1f} x, {(y - h / 2) / s:+.1f} y units (centred element: Margin = 2x that)')
    elif cmd == 'box':
        x0, y0, x1, y1 = (float(v) for v in nums[:4])
        L, T = x0 / s - bx, y0 / s - by
        R, B = (w - x1) / s - bx, (h - y1) / s - by
        print(f'  size {(x1 - x0) / s:.1f} x {(y1 - y0) / s:.1f} units')
        print(f'  Left/Top anchored:     Margin="{L:.1f},{T:.1f},0,0"')
        print(f'  Left/Bottom anchored:  Margin="{L:.1f},0,0,{B:.1f}"')
        print(f'  Right/Top anchored:    Margin="0,{T:.1f},{R:.1f},0"')
        print(f'  Right/Bottom anchored: Margin="0,0,{R:.1f},{B:.1f}"')
    elif cmd == 'u2px':
        L, T, R, B = (float(v) for v in (nums + ['0'] * 4)[:4])
        print(f'  left {(L + bx) * s:.1f} px, top {(T + by) * s:.1f} px, right edge at x={w - (R + bx) * s:.1f}, '
              f'bottom edge at y={h - (B + by) * s:.1f}')
    elif cmd == 'grid':
        src, dst = nums[0], nums[1]
        step = 100 * s
        ox, oy = (bx * s, by * s) if boxed else (0, 0)
        vf = (f"drawgrid=x={ox % step:.2f}:y={oy % step:.2f}:w={step:.3f}:h={step:.3f}:t=1:c=0x00FFFF@0.35,"
              f"drawgrid=x={ox % (5 * step):.2f}:y={oy % (5 * step):.2f}:w={5 * step:.3f}:h={5 * step:.3f}:t=2:c=0xFF2BD6@0.6")
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', vf, '-frames:v', '1', dst], check=True)
        print(f'  wrote {dst}: thin cyan line every 100 units, pink every 500 units, counted from the '
              + ('page box corner' if boxed else 'top-left screen corner'))
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
