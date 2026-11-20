"""Bake the installer's FX pick (pack + intensity) into a mod's files.

The HUD effects all read two kinds of resources, so one pick reaches every file by plain text replacement:
    <System:Double x:Key="VCCC_FX_Intensity">0.7</System:Double>          how strong (0 to 1)
    <Visibility x:Key="VCCC_FX_Signal">Visible</Visibility>              one per pack: the picked one Visible,
                                                                        the rest (and all of them on Off) Collapsed
Loose XAML gets edited in place; a mediapc UI.zip gets the changed entries swapped with fzip_repack (same layout,
every other byte untouched). Files without those keys are left alone, so running it on any mod is safe.

python -I tools/set_fx.py <mod folder> <pack|Off> <intensity 0-100>
"""
import os
import re
import subprocess
import sys
import tempfile
import zipfile

PACKS = ('Signal', 'Spark', 'Glint')
INTENSITY = re.compile(r'(<System:Double x:Key="VCCC_FX_Intensity">)[^<]*(</System:Double>)')
PACK = re.compile(r'(<Visibility x:Key="VCCC_FX_(' + '|'.join(PACKS) + r')">)[^<]*(</Visibility>)')


def bake(text, pack, level):
    t = INTENSITY.sub(lambda m: m.group(1) + f'{level:g}' + m.group(2), text)
    return PACK.sub(lambda m: m.group(1) + ('Visible' if m.group(2) == pack else 'Collapsed') + m.group(3), t)


def edit(raw, pack, level):
    """New bytes, or None when nothing in it changes (BOM kept as it was)."""
    bom = raw.startswith(b'\xef\xbb\xbf')
    t = raw.decode('utf-8-sig')
    if 'VCCC_FX_' not in t:
        return None
    new = bake(t, pack, level)
    if new == t:
        return None
    return (b'\xef\xbb\xbf' if bom else b'') + new.encode('utf-8')


def main():
    folder, pack, pct = sys.argv[1], sys.argv[2], float(sys.argv[3])
    if pack != 'Off' and pack not in PACKS:
        raise SystemExit(f'unknown FX pack {pack} (Off, {", ".join(PACKS)})')
    level = round(max(0.0, min(100.0, pct)) / 100, 2)
    changed = 0
    for d, _, files in os.walk(folder):
        for f in files:
            p = os.path.join(d, f)
            low = f.lower()
            if low.endswith('.xaml'):
                new = edit(open(p, 'rb').read(), pack, level)
                if new is not None:
                    open(p, 'wb').write(new)
                    changed += 1
            elif low.endswith('.zip') and os.sep + 'mediapc' + os.sep in os.sep + os.path.relpath(p, folder):
                try:
                    z = zipfile.ZipFile(p)
                except zipfile.BadZipFile:
                    continue
                swaps, tmp = [], tempfile.mkdtemp()
                for n in z.namelist():
                    if n.lower().endswith('.xaml'):
                        new = edit(z.read(n), pack, level)
                        if new is not None:
                            q = os.path.join(tmp, str(len(swaps)) + '.xaml')
                            open(q, 'wb').write(new)
                            swaps.append(f'{n}={q}')
                z.close()
                if swaps:
                    out = os.path.join(tmp, 'out.zip')
                    tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fzip_repack.py')
                    r = subprocess.run([sys.executable, '-I', tool, p, out] + swaps, capture_output=True, text=True)
                    if r.returncode:
                        raise SystemExit('repack failed:\n' + r.stdout + r.stderr)
                    os.replace(out, p)
                    changed += len(swaps)
    print(f'FX {pack} at {level:g}: {changed} file(s) changed in {folder}')


if __name__ == '__main__':
    main()
