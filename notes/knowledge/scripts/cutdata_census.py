"""Per-file stats for the cut-data note. Read-only; inputs = stock copies under stock/."""
import os, re, sys, json, collections
import xml.etree.ElementTree as ET
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "work", "knowledge_x", "cut-data", "stock") + "/"
NUM = re.compile(r'(?<![\w.#-])-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?(?![\w.])')
COMMENT = re.compile(r'<!--(.*?)-->', re.S)
PLAT = re.compile(r'(Durango|Scarlett|Lockhart|Anaconda|XboxOne|XboxSeries|Xbox|Console|\bPC\b|PC[A-Z_]|_PC\b|Steam|Gaming|Win32|Win64|Desktop|Handheld|SteamDeck|Deck)', re.I)
def iter_files():
    for d, _, fs in os.walk(ROOT):
        for f in fs:
            if f.lower().endswith(('.xml', '.txt', '.ini', '.json')) and 'Benchmark' not in d and 'hdrskies' not in d:
                yield os.path.join(d, f).replace(chr(92), '/')
def is45(tok):
    try: v = float(tok)
    except: return None
    if v == 4: return 4
    if v == 5: return 5
    return None
out = {}
for p in sorted(iter_files()):
    rel = p[len(ROOT):]
    raw = open(p, 'rb').read()
    txt = raw.decode('utf-8', 'replace')
    lines = txt.splitlines()
    r = {'bytes': len(raw), 'lines': len(lines)}
    comments = [(txt[:m.start()].count('\n') + 1, m.group(1).strip()) for m in COMMENT.finditer(txt)]
    r['comments'] = len(comments)
    r['commented_markup'] = [(ln, c[:200]) for ln, c in comments if '<' in c or '=' in c]
    r['comment_text'] = [(ln, c[:120]) for ln, c in comments if not ('<' in c or '=' in c)]
    # strip comments for the number count of live data
    live = COMMENT.sub(lambda m: '\n' * m.group(0).count('\n'), txt)
    c4 = c5 = 0; l4 = set(); l5 = set(); ctx = collections.Counter()
    for i, line in enumerate(live.splitlines(), 1):
        for m in NUM.finditer(line):
            k = is45(m.group(0))
            if k is None: continue
            # attribute or element name before the number
            pre = line[:m.start()]
            am = re.search(r'([\w:.-]+)\s*=\s*"[^"]*$', pre)
            name = am.group(1) if am else (re.findall(r'<([\w:.-]+)', pre) or ['?'])[-1]
            tm = re.findall(r'<([\w:.-]+)', pre)
            tag = tm[-1] if tm else (re.findall(r'<([\w:.-]+)', '\n'.join(live.splitlines()[max(0,i-3):i])) or ['?'])[-1]
            ctx[(k, tag, name)] += 1
            if k == 4: c4 += 1; l4.add(i)
            else: c5 += 1; l5.add(i)
    r['n4'] = c4; r['n5'] = c5; r['lines4'] = len(l4); r['lines5'] = len(l5)
    r['ctx45'] = [[k, t, n, c] for (k, t, n), c in ctx.most_common()]
    # parse
    try:
        root = ET.fromstring(raw)
        r['parse'] = 'ok'
    except Exception as e:
        r['parse'] = f'ERR {e}'; root = None
    if root is not None:
        dups = []; switches = collections.Counter(); off = []
        tags = collections.Counter()
        def walk(e, path):
            tags[e.tag] += 1
            kids = collections.defaultdict(list)
            for c in e: kids[c.tag].append(c)
            for t, cs in kids.items():
                if len(cs) > 1 and not any(k in c.attrib for c in cs for k in ('name','Name','id','ID','Id','key','Key','preset1','type','Type')):
                    vals = [tuple(sorted(c.attrib.items())) for c in cs]
                    if len(set(vals)) > 1 and len(cs) <= 4:
                        dups.append((path + '/' + e.tag + '/' + t, [dict(v) for v in vals]))
            for k, v in e.attrib.items():
                kl = (k if k not in ('value', 'val') else e.tag)
                if re.search(r'enable|disable|^use|^is|^has|^allow|show|visible|^b[A-Z]', kl, re.I) and v.strip() in ('0', '1', 'true', 'false', 'True', 'False'):
                    switches[(kl, v.strip())] += 1
                    if v.strip() in ('0', 'false', 'False'): off.append(path + '/' + e.tag + '@' + k)
            for c in e: walk(c, path + '/' + e.tag)
        walk(root, '')
        r['root'] = root.tag
        r['elements'] = sum(tags.values())
        r['dups'] = dups[:40]; r['ndups'] = len(dups)
        r['switches'] = [[k, v, c] for (k, v), c in sorted(switches.items())]
        r['off'] = off[:200]; r['noff'] = len(off)
    r['platform'] = sorted(collections.Counter(m.group(0) for m in PLAT.finditer(live)).items())
    out[rel] = r
json.dump(out, open(os.path.join(ROOT, '..', '_analysis.json'), 'w'), indent=1)
tot4 = sum(v['n4'] for v in out.values()); tot5 = sum(v['n5'] for v in out.values())
print(f"{'file':70s} {'bytes':>9} {'cmt':>4} {'cmk':>4} {'n4':>5} {'L4':>5} {'n5':>5} {'L5':>5} {'dups':>4} {'off':>5} parse")
for k, v in out.items():
    print(f"{k:70s} {v['bytes']:9d} {v['comments']:4d} {len(v['commented_markup']):4d} {v['n4']:5d} {v['lines4']:5d} {v['n5']:5d} {v['lines5']:5d} {v.get('ndups',0):4d} {v.get('noff',0):5d} {v['parse'][:30]}")
print('TOTAL n4', tot4, 'n5', tot5, 'lines4', sum(v['lines4'] for v in out.values()), 'lines5', sum(v['lines5'] for v in out.values()))
