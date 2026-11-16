"""Set a mod's menu summary in mod.json and in every scripts/lang/<code>.json at once.

python -I tools/set_summary.py <ModFolder> <translations.json>
translations.json: {"en": "...", "de": "...", ...} (any code missing keeps its old text)
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mod, tr = sys.argv[1], json.load(open(sys.argv[2], encoding='utf-8'))
p = os.path.join(ROOT, 'mods', mod, 'mod.json')
j = json.load(open(p, encoding='utf-8'))
j['summary'] = tr['en']
open(p, 'w', encoding='utf-8', newline='').write(json.dumps(j, ensure_ascii=False, separators=(',', ':')))
for code, text in tr.items():
    if code == 'en':
        continue
    lp = os.path.join(ROOT, 'scripts', 'lang', f'{code}.json')
    d = json.load(open(lp, encoding='utf-8'))
    d.setdefault('mods', {})[mod] = text
    open(lp, 'w', encoding='utf-8', newline='\n').write(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
print(f'{mod}: summary set in mod.json + {len(tr) - 1} languages')
