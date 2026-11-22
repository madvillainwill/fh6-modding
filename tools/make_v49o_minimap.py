"""v4.9o on the staged VCCC-Minimap UI.zip (or a zip passed in). Refuses to run twice.

- Boot screen back on every HUD load, straight after the loading chase (v4.9n): garage exit, fast travel, car change
  and unpause alike, since the HUD can't tell them apart. The 19 boot / hold / connect-sequence styles get their
  animations back exactly as they were before v4.9h, but started by FrameworkElement.Loaded with a 1 s delay (the
  chase lap) instead of the car-change hook. Moving still seeks them to the end, so the chips go straight online.
- Every idle screen (SIGNAL RECALIBRATING and the OFFLINE dropouts riding along) plays at its own random speed,
  1.0x to 2.5x (seeded, so a rebuild comes out the same). The start times and the loop stay put.

python -I tools/make_v49o_minimap.py [zip] --old <zip from before v4.9h, e.g. git show 2dfe151:mods/VCCC-Minimap/mediapc/UI.zip>
"""
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9o'
DELAY = '0:0:1'                  # the chase lap
SEED, SLOW, FAST = 49, 1.0, 2.5
IDLE = ['Recal', 'RecalCursor'] + [f'RecalSeg{i}' for i in range(10)] + ['SigOnline', 'SigOnlineComms', 'SigOffline', 'SigDrop']
KT = re.compile(r'KeyTime="(\d+):(\d+):(\d+(?:\.\d+)?)"')


def style_span(t, name):
    key = f'<Style x:Key="{name}"'
    if t.count(key) != 1:
        raise SystemExit(f'{name}: style found {t.count(key)} times')
    a = t.index(key)
    return a, t.index('</Style>', a) + len('</Style>')


def secs(h, m, s):
    return int(h) * 3600 + int(m) * 60 + float(s)


def fmt(t, like):
    dec = len(like.split('.')[1]) if '.' in like else 0
    m, s = divmod(round(t, dec), 60)
    sec = f'{s:0{3 + dec}.{dec}f}' if dec else f'{int(s):02d}'
    return f'0:{int(m)}:{sec}'


def boot(t, old):
    names = []
    for m in re.finditer(r'<Style x:Key="(VCCC_Style_\w+)"', old):
        a, b = style_span(old, m.group(1))
        if 'Binding.TargetUpdated' in old[a:b]:
            names.append(m.group(1))
    if len(names) != 19:
        raise SystemExit(f'expected 19 car-change styles in the old zip, found {len(names)}')
    for name in names:
        a, b = style_span(old, name)
        body = old[a:b]
        body = body.replace('RoutedEvent="Binding.TargetUpdated"> <!-- VCCC 43: replay on car change -->',
                            f'RoutedEvent="FrameworkElement.Loaded"> <!-- {MARK}: every HUD load, right after the chase -->')
        body = body.replace('RoutedEvent="Binding.TargetUpdated">', f'RoutedEvent="FrameworkElement.Loaded"> <!-- {MARK} -->')
        body = re.sub(r'(VCCC_Style_\w+)_Car"', r'\1_Load"', body)
        # the storyboard waits for the chase lap
        body, k = re.subn(r'(<local:BeginUIStoryboard x:Name="VCCC_Style_\w+_Load">\s*<local:UIStoryboard)(\s|>)',
                          rf'\1 BeginTime="{DELAY}"\2', body)
        if 'Binding.TargetUpdated' in body or k != 1:
            raise SystemExit(f'{name}: trigger rewrite failed ({k})')
        ca, cb = style_span(t, name)
        t = t[:ca] + body + t[cb:]
    return t, len(names)


def idle_speeds(t):
    a, b = style_span(t, 'VCCC_Style_Recal')
    frames = []
    for f in re.findall(r'<\w+KeyFrame [^>]*>', t[a:b]):
        m = KT.search(f)
        v = re.search(r'Value="([^"]+)"', f)
        if m and v:
            frames.append((secs(*m.groups()), v.group(1)))
    starts, prev = [], '0'
    for tt, v in frames:
        if prev == '0' and v != '0' and tt > 0:
            starts.append(tt)
        prev = v
    loop = max(tt for tt, _ in frames)
    rnd = random.Random(SEED)
    speed = [rnd.uniform(SLOW, FAST) for _ in starts]

    def remap(m):
        tt = secs(*m.groups())
        if tt == 0 or abs(tt - loop) < 1e-6:
            return m.group(0)
        i = max((k for k, st in enumerate(starts) if st <= tt + 1e-6), default=None)
        if i is None:
            raise SystemExit(f'idle keyframe at {tt} s before the first window')
        return f'KeyTime="{fmt(starts[i] + (tt - starts[i]) / speed[i], m.group(3))}"'

    for name in IDLE:
        a, b = style_span(t, f'VCCC_Style_{name}')
        t = t[:a] + KT.sub(remap, t[a:b]) + t[b:]
    return t, speed


def main():
    args = sys.argv[1:]
    old_path = args[args.index('--old') + 1]
    del args[args.index('--old'):args.index('--old') + 2]
    zpath = args[0] if args else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in t else '\n'
    t = t.replace('\r\n', '\n')
    if MARK in t:
        sys.exit('make_v49o_minimap: already applied')
    old = zipfile.ZipFile(old_path).read(ENTRY).decode('utf-8-sig').replace('\r\n', '\n')
    t, n = boot(t, old)
    t, speed = idle_speeds(t)
    a, _ = style_span(t, 'VCCC_Style_Recal')
    t = t[:a] + f'<!-- {MARK}: boot after the chase on every HUD load; idle screens at random speeds -->\n' + t[a:]
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.replace('\n', nl).encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: {n} boot styles on HUD load (+1 s); idle speeds ' + ', '.join(f'{s:.2f}x' for s in speed))


if __name__ == '__main__':
    main()
