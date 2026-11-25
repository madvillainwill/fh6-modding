"""Wheelspins: vanilla (the full spin) or quick (lands straight away). Baked into a theme's three wheelspin pages.

quick zeroes 32 timings (wind-up, landing, lock-in, skip, flashes, glows); the list and the game's own values live
in quick_wheelspin_keys.json, so vanilla puts the exact stock numbers back. Value edits only, the theme's look stays.
Idea from Quick Wheelspins (see README credits).

python -I tools/set_wheelspin.py <theme mod folder> vanilla|quick      (--show prints which one is baked)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = json.load(open(os.path.join(HERE, 'quick_wheelspin_keys.json'), encoding='utf-8'))
ANTHEM = os.path.join('mediapc', 'UI', 'Resources', 'Anthem')
QUICK = '0:0:0'


def pattern(key):
    return re.compile(r'(<(KeyTime|System:TimeSpan) x:Key="' + re.escape(key) + r'">)([^<]*)(</\2>)')


def main():
    mod = sys.argv[1]
    pick = (sys.argv[2] if len(sys.argv) > 2 else '').lower()
    files = [(f, os.path.join(mod, ANTHEM, f)) for f in KEYS if os.path.exists(os.path.join(mod, ANTHEM, f))]
    if not files:
        print('no wheelspin pages here: nothing to do')
        return
    states, jobs = set(), []
    for f, p in files:
        raw = open(p, 'rb').read()
        t = raw.decode('utf-8-sig')
        for key, stock in KEYS[f].items():
            m = pattern(key).findall(t)
            if len(m) != 1:
                raise SystemExit(f'{f}: {key} not found once')
            v = m[0][2]
            states.add('quick' if v == QUICK else ('vanilla' if v == stock else 'custom'))
        jobs.append((f, p, raw, t))
    now = states.pop() if len(states) == 1 else 'mixed'
    if pick in ('', '--show'):
        print(f'wheelspins: {now}')
        return
    if pick not in ('vanilla', 'quick'):
        raise SystemExit('pick vanilla or quick')
    for f, p, raw, t in jobs:
        for key, stock in KEYS[f].items():
            t = pattern(key).sub(lambda m: m.group(1) + (QUICK if pick == 'quick' else stock) + m.group(4), t)
        open(p, 'wb').write((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + t.encode('utf-8'))
    print(f'wheelspins {now} -> {pick} ({len(jobs)} pages)')


if __name__ == '__main__':
    main()
