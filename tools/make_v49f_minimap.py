"""v4.9f on the staged VCCC-Minimap UI.zip (or a zip passed in): the boot (ACQUIRING SIGNAL screen, club logo, the
reconnection hold and the GPS/COMMS connect sequence that plays inside it) runs 1.25x quicker. Every KeyTime /
BeginTime / Duration in those styles is divided by 1.25, so the pieces stay in step with each other. The idle
recalibrating screen isn't touched (v4.9e already sped that one up). Refuses to run twice.

python -I tools/make_v49f_minimap.py [zip]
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
MARK = 'v4.9f: boot 1.25x'
SPEED = 1.25
STYLES = ['BootClub', 'BootHide', 'BootText', 'BootScreen', 'BootSearching', 'BootFound', 'BootBar',
          'RecalHold', 'RecalHoldInv',
          'SeqGpsOff', 'SeqGpsConn', 'SeqGpsFound', 'SeqGpsActive',
          'SeqCommsOff', 'SeqCommsConn', 'SeqCommsUp', 'SeqCommsActive']
TIME = re.compile(r'((?:KeyTime|BeginTime|Duration)=")0:0:(\d+)(?:\.(\d+))?(")')


def faster(m):
    whole, frac = m.group(2), m.group(3) or ''
    v = float(f'{whole}.{frac or 0}') / SPEED
    dec = max(2, len(frac)) if frac else 0
    s = f'{v:.{dec}f}' if dec else (f'{v:g}' if v == int(v) else f'{v:.2f}')
    if len(whole) == 2:          # keep the file's zero-padded seconds where it had them
        s = s.zfill(len(s) + max(0, 2 - len(s.split('.')[0])))
    return f'{m.group(1)}0:0:{s}{m.group(4)}'


def main():
    zpath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zpath).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if MARK in t:
        sys.exit('make_v49f_minimap: already applied')
    n = 0
    for name in STYLES:
        key = f'<Style x:Key="VCCC_Style_{name}"'
        if t.count(key) != 1:
            raise SystemExit(f'{name}: style found {t.count(key)} times')
        s = t.index(key)
        e = t.index('</Style>', s)
        body, k = TIME.subn(faster, t[s:e])
        if not k:
            raise SystemExit(f'{name}: no times found')
        n += k
        t = t[:s] + body + t[e:]
    first = t.index('<Style x:Key="VCCC_Style_BootScreen"')
    t = t[:first] + f'<!-- {MARK} (tools/make_v49f_minimap.py) -->\n' + t[first:]
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, 'HUDAnnaControl.xaml')
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))
    out = os.path.join(tmp, 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zpath, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    shutil.move(out, zpath)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'{MARK}: {n} times scaled in {len(STYLES)} styles')


if __name__ == '__main__':
    main()
