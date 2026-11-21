"""Summarise the per-sky blocks of TimeOfDay*.ppr from _pprdec.py --dump output (read-only).
A block starts at each 'AvailableScenarios' record."""
import sys, re, collections
lines = open(sys.argv[1], encoding='utf-8', errors='replace').read().splitlines()[1:]
recs = []
for l in lines:
    m = re.match(r'^(\d+) (\S+) (.*)$', l)
    if m: recs.append((int(m.group(1)), m.group(2), m.group(3)))
blocks = []; cur = None
for off, name, v in recs:
    if name == 'AvailableScenarios':
        cur = collections.OrderedDict(); blocks.append(cur)
    if cur is not None and name not in cur:
        cur[name] = v
keys = sys.argv[2].split(',') if len(sys.argv) > 2 else ['Files.NameOverride', 'AvailableScenarios', 'DebugOnly', 'AvailableForRandomSelection', 'Files.NameOverrideHiQ']
print('blocks', len(blocks))
for b in blocks:
    print(' | '.join(b.get(k, '-').replace('strref ', '').replace('bool ', '') for k in keys))
