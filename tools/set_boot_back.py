"""Minimap: the boot is back on every HUD load (unpause included, the user's call), 30% faster.

Takes the on-load boot styles as they were just before set_quiet_boot.py turned them into end states (the
iNiTiALiZiNG card, the loading chase round the map, the chip boot lines), scales their timing by 1/SPEED and puts
them back. The idle schedule and the satellite are left alone. Refuses to run twice.

python -I tools/set_boot_back.py [zip ...]
"""
import os
import re
import subprocess
import sys
import zipfile
import io

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import make_minimap_vanilla_variants as mv  # noqa: E402

HUD = 'Controls/HUDAnnaControl.xaml'
MARK = 'boot back'
SPEED = 1.3
BEFORE = '023b9d8~1'     # the commit before "no boot replay on unpause"
KEYS = ['VCCC_Style_Init', 'VCCC_Style_LoadChase', 'VCCC_Style_LoadChaseTop', 'VCCC_Style_LoadChaseRight',
        'VCCC_Style_LoadChaseBottom', 'VCCC_Style_LoadChaseLeft', 'VCCC_Style_ChipFirmware', 'VCCC_Style_ChipBluetooth',
        'VCCC_Style_ChipGps']


def secs(kt):
    h, m, s = kt.split(':')
    return int(h) * 3600 + int(m) * 60 + float(s)


def fmt(t):
    m, s = divmod(t, 60)
    return f'0:{int(m)}:{s:05.2f}'


def block(t, key):
    i = t.index(f'<Style x:Key="{key}"')
    return i, t.index('</Style>', i) + len('</Style>')


def old_hud():
    raw = subprocess.run(['git', '-C', ROOT, 'show', f'{BEFORE}:mods/VCCC-Minimap/mediapc/UI.zip'], capture_output=True).stdout
    if not raw.startswith(b'PK'):
        raise SystemExit(f'could not read the minimap zip at {BEFORE}')
    return zipfile.ZipFile(io.BytesIO(raw)).read(HUD).decode('utf-8-sig')


def faster(blk):
    # every key time in the on-load storyboards; the skip-to-end seek offset (30 s) stays
    def ev(m):
        return re.sub(r'KeyTime="([\d:.]+)"', lambda k: f'KeyTime="{fmt(secs(k.group(1)) / SPEED)}"', m.group(0))
    return re.sub(r'<EventTrigger RoutedEvent="FrameworkElement.Loaded">.*?</EventTrigger>', ev, blk, flags=re.S)


def apply(t):
    if MARK in t:
        raise SystemExit('already applied')
    old = old_hud()
    for key in KEYS:
        oi, oe = block(old, key)
        ci, ce = block(t, key)
        new = faster(old[oi:oe])
        new = new.replace(f'<Style x:Key="{key}"', f'<Style x:Key="{key}" Tag="{MARK}"', 1)
        t = t[:ci] + new + t[ce:]
    return t


def main():
    for z in sys.argv[1:] or [os.path.join(ROOT, 'mods', 'VCCC-Minimap', 'mediapc', 'UI.zip')]:
        with zipfile.ZipFile(z) as f:
            data = mv.edit(f, HUD, apply)
        mv.repack(z, z + '.new', {HUD: data})
        os.replace(z + '.new', z)
        print(f'{z}: boot back on HUD load, {SPEED:g}x faster ({len(KEYS)} styles)')


if __name__ == '__main__':
    main()
