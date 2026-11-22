"""Minimap: no boot replay on every unpause, and a rarer idle screen.

The HUD reloads on every unpause and every return from telemetry, so anything started by FrameworkElement.Loaded
replays then: the iNiTiALiZiNG card, the loading chase round the map, the chip boot lines, the satellite refill.
The game gives the HUD no car-change signal (the rev-numbers hook fired on every reload too, v4.9h), so those
one-shots now snap straight to their end state instead of playing. Looping effects (sparks, chase lines, blink)
are untouched.

The idle screens (everything on the stopped schedule; the screen list comes from VCCC_Style_SigDrop) get spread out:
first one FIRST seconds after you stop, then one every GAP seconds, keeping each screen's own length and speed.

python -I tools/set_quiet_boot.py [zip ...] [--first 60] [--gap 180]
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'quiet boot'
ONE_SHOTS = re.compile(r'VCCC_Style_(Init|LoadChase\w*|Chip(Firmware|Bluetooth|Gps)|SatSeq\d(Col|Vio))$')
PROX_TRUE = 'BindingProxy.A), RelativeSource={RelativeSource AncestorType=local:HUDAnnaControl}}" Value="True"'


def secs(kt):
    h, m, s = kt.split(':')
    return int(h) * 3600 + int(m) * 60 + float(s)


def fmt(t):
    m, s = divmod(t, 60)
    return f'0:{int(m)}:{s:05.2f}'


def collapse(sb):
    """every keyframe animation in a storyboard -> its last value at time 0"""
    def one(m):
        body = m.group(2)
        vals = re.findall(r'<(?:Discrete|Linear|Easing|Spline)DoubleKeyFrame\b[^>]*Value="([^"]+)"', body)
        if not vals:
            return m.group(0)
        return f'{m.group(1)}\n<DiscreteDoubleKeyFrame KeyTime="0:0:0" Value="{vals[-1]}"/> <!-- {MARK}: end state, no replay on unpause -->\n{m.group(3)}'
    return re.sub(r'(<DoubleAnimationUsingKeyFrames\b[^>]*>)(.*?)(</DoubleAnimationUsingKeyFrames>)', one, sb, flags=re.S)


def quiet_one_shots(t):
    n = 0

    def style(m):
        nonlocal n
        key, body = m.group(1), m.group(0)
        if not ONE_SHOTS.match(key):
            return body

        def ev(e):
            nonlocal n
            if 'RepeatBehavior="Forever"' in e.group(0):
                return e.group(0)
            n += 1
            return collapse(e.group(0))
        return re.sub(r'<EventTrigger RoutedEvent="FrameworkElement.Loaded">.*?</EventTrigger>', ev, body, flags=re.S)
    t = re.sub(r'<Style x:Key="(\w+)".*?</Style>', style, t, flags=re.S)
    return t, n


def idle_schedule(t):
    # every idle screen dims the signal rows (VCCC_Style_SigDrop: 1 -> 0.12 at each screen's start); the online /
    # offline chip styles only follow some of the screens
    i = t.index('x:Key="VCCC_Style_SigDrop"')
    blk = t[i:t.index('</Style>', i)]
    keys = [(secs(k), float(v)) for k, v in re.findall(r'KeyTime="([\d:.]+)" Value="([\d.]+)"', blk)]
    starts = [b[0] for a, b in zip(keys, keys[1:]) if a[1] == 1 and b[1] < 1]
    return starts, keys[-1][0]


def spread_idle(t, first, gap):
    starts, cycle = idle_schedule(t)
    new = [first + i * gap for i in range(len(starts))]

    def shift(x):
        for s, ns in reversed(list(zip(starts, new))):
            if x >= s - 1.0:
                return x + ns - s
        return x
    n = 0

    def trig(m):
        nonlocal n
        blk = m.group(0)
        if PROX_TRUE not in blk or 'RepeatBehavior="Forever"' not in blk:
            return blk
        n += 1
        return re.sub(r'KeyTime="([\d:.]+)"', lambda k: f'KeyTime="{fmt(shift(secs(k.group(1))))}"', blk)
    t = re.sub(r'<DataTrigger Binding="\{Binding \(local:BindingProxy\.A\)[^>]*>.*?</DataTrigger>', trig, t, flags=re.S)
    return t, n, new, shift(cycle)


def apply(t, first, gap):
    if MARK in t:
        raise SystemExit('already applied')
    t, a = quiet_one_shots(t)
    t, b, new, cyc = spread_idle(t, first, gap)
    print(f'  {a} on-load animations now end-state only; {b} idle timelines spread: screens at {", ".join(f"{x:g}" for x in new)} s, cycle {cyc / 60:.1f} min')
    return t


def main():
    args = sys.argv[1:]
    first = gap = None
    for name in ('--first', '--gap'):
        if name in args:
            i = args.index(name)
            v = float(args[i + 1])
            del args[i:i + 2]
            if name == '--first':
                first = v
            else:
                gap = v
    first, gap = first or 60.0, gap or 180.0
    for z in args or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, lambda t: apply(t, first, gap))
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(z)


if __name__ == '__main__':
    main()
