"""Set a mod's menu hint ("too dark? try X", shown under its summary) in mod.json and every scripts/lang/<code>.json.

python -I tools/set_hint.py <ModFolder> <translations.json>
translations.json: {"en": "...", "de": "...", ...} (any code missing falls back to the English hint)
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def set_hint(mod, tr):
    p = os.path.join(ROOT, 'mods', mod, 'mod.json')
    j = json.load(open(p, encoding='utf-8'))
    j['hint'] = tr['en']
    open(p, 'w', encoding='utf-8', newline='').write(json.dumps(j, ensure_ascii=False, separators=(',', ':')))
    for code, text in tr.items():
        if code == 'en':
            continue
        lp = os.path.join(ROOT, 'scripts', 'lang', f'{code}.json')
        d = json.load(open(lp, encoding='utf-8'))
        d.setdefault('hints', {})[mod] = text
        open(lp, 'w', encoding='utf-8', newline='\n').write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
    print(f'{mod}: hint set in mod.json + {len(tr) - 1} languages')


if __name__ == '__main__':
    set_hint(sys.argv[1], json.load(open(sys.argv[2], encoding='utf-8')))
