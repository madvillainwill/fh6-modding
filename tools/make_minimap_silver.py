"""Builds mods/VCCC-Minimap-Silver: the current minimap in monochrome.

Copies mods/VCCC-Minimap (UI.zip + loose textures) and swaps every pink in
HUDAnnaControl.xaml (frame glow, ForzaLink edge glow, GPS tag, sparks) for silver,
keeping each colour's own alpha so the glows stay glows. Variant of VCCC-Minimap.
Rerun after a new minimap build is staged.

python -I tools/make_minimap_silver.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'mods', 'VCCC-Minimap')
DST = os.path.join(ROOT, 'mods', 'VCCC-Minimap-Silver')
W = os.path.join(ROOT, 'work', 'minimap-edit', 'silver')
ENTRY = 'Controls/HUDAnnaControl.xaml'
PINKS = ('FF2BD6', 'FF0088')
SILVER = 'D8DCE1'


def main():
    keep = {'README.md', 'mod.json'}
    if os.path.isdir(DST):
        for n in os.listdir(DST):
            if n not in keep:
                p = os.path.join(DST, n)
                shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    else:
        os.makedirs(DST)
    shutil.copytree(os.path.join(SRC, 'mediapc'), os.path.join(DST, 'mediapc'))
    zf = os.path.join(SRC, 'mediapc', 'UI.zip')
    raw = zipfile.ZipFile(zf).read(ENTRY)
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    n = 0
    for pink in PINKS:
        t, k = re.subn(r'#([0-9A-Fa-f]{2})' + pink, lambda m: '#' + m.group(1) + SILVER, t, flags=re.I)
        n += k
    t = t.replace('VCCC_Effect_PinkGlow', 'VCCC_Effect_SilverGlow')
    data = (b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8')
    xml.dom.minidom.parseString(data)
    os.makedirs(W, exist_ok=True)
    p = os.path.join(W, 'HUDAnnaControl.xaml')
    open(p, 'wb').write(data)
    out = os.path.join(DST, 'mediapc', 'UI.zip')
    r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'tools', 'fzip_repack.py'), zf, out, f'{ENTRY}={p}'], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)
    meta = os.path.join(DST, 'mod.json')
    if not os.path.exists(meta):
        json.dump({'order': 40, 'variantOf': 'VCCC-Minimap', 'title': 'VCCC-Minimap-Silver',
                   'summary': 'The same minimap in monochrome: silver frame glow, GPS tag and sparks.'},
                  open(meta, 'w', encoding='utf-8'), separators=(',', ':'))
    print(f'Built {DST}: {n} pink colours -> silver; {r.stdout.strip().splitlines()[-1]}')


if __name__ == '__main__':
    main()
