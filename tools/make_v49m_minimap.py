"""v4.9m on the staged VCCC-Minimap UI.zip (or a zip passed in): the parked-only idle screen (SIGNAL RECALIBRATING and
the OFFLINE dropouts that ride along on every other one) comes round more often. First screen after 10 s parked
(was 45), and the gaps between screens 6.5x shorter (a random 9-14 s instead of 60-90). Each screen plays exactly as
before; only when they start moves. Moving still resets the clock, and nothing fires on an unpause unless you then sit
still for 10 s. Refuses to run twice.

python -I tools/make_v49m_minimap.py [zip]
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY = 'Controls/HUDAnnaControl.xaml'
MARK = 'v4.9m'
FIRST = 10.0
GAP_DIV = 6.5
STYLES = ['Recal', 'RecalCursor'] + [f'RecalSeg{i}' for i in range(10)] + ['SigOnline', 'SigOnlineComms', 'SigOffline', 'SigDrop']
KT = re.compile(r'KeyTime="(\d+):(\d+):(\d+(?:\.\d+)?)"')


def secs(h, m, s):
    return int(h) * 3600 + int(m) * 60 + float(s)


def fmt(t, like):
    dec = len(like.split('.')[1]) if '.' in like else 0
    m, s = divmod(round(t, dec), 60)
    sec = f'{s:0{3 + dec if dec else 2}.{dec}f}' if dec else f'{int(s):02d}'
    return f'0:{int(m)}:{sec}'


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49m_minimap: already applied')
    # window starts = where the main screen's opacity steps from 0 to 1
    s = t.index('<Style x:Key="VCCC_Style_Recal"')
    body = t[s:t.index('</Style>', s)]
    frames = [(secs(*m.groups()[:3]), v) for m, v in
              ((KT.search(f), re.search(r'Value="([^"]+)"', f).group(1)) for f in re.findall(r'<\w+KeyFrame [^>]*>', body)) if m]
    starts, prev = [], '0'
    for tt, v in frames:
        if prev == '0' and v != '0' and tt > 0:
            starts.append(tt)
        prev = v
    loop = max(tt for tt, _ in frames)
    if len(starts) < 8:
        raise SystemExit(f'only {len(starts)} idle windows found')
    new = [FIRST]
    for a, b in zip(starts, starts[1:]):
        new.append(new[-1] + (b - a) / GAP_DIV)
    new_loop = new[-1] + (loop - starts[-1]) / GAP_DIV

    def remap(m):
        tt = secs(*m.groups())
        if tt == 0:
            return m.group(0)
        if abs(tt - loop) < 1e-6:
            return f'KeyTime="{fmt(new_loop, m.group(3))}"'
        i = max((k for k, st in enumerate(starts) if st <= tt + 1e-6), default=None)
        if i is None:
            raise SystemExit(f'keyframe at {tt} s before the first window')
        return f'KeyTime="{fmt(new[i] + (tt - starts[i]), m.group(3))}"'

    n = 0
    for name in STYLES:
        key = f'<Style x:Key="VCCC_Style_{name}"'
        if t.count(key) != 1:
            raise SystemExit(f'{name}: style found {t.count(key)} times')
        a = t.index(key)
        b = t.index('</Style>', a)
        seg, k = KT.subn(remap, t[a:b])
        n += k
        t = t[:a] + seg + t[b:]
    a = t.index('<Style x:Key="VCCC_Style_Recal"')
    t = t[:a] + f'<!-- {MARK}: idle screen sooner and more often (tools/make_v49m_minimap.py) -->\n' + t[a:]
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: {len(starts)} windows, first {new[0]:g} s, loop {loop:g} -> {new_loop:.1f} s, {n} keyframes moved')


if __name__ == '__main__':
    main()
