"""Heuristic decoder for .ppr property files (read-only).
Layout seen so far: u32 version, u32 string count, then that many u8-length-prefixed strings (names and
GUIDs), then a data section of records: u8 type, u16 name index, u16 guid index, value bytes.
Records are found by scanning for (type, nameIdx, guidIdx) where nameIdx points at an identifier and guidIdx
at a GUID string. The value is whatever lies between one record header and the next.
Usage: _pprdec.py file [--types] [--grep substr] [--dump N]"""
import sys, re, struct, collections
p = sys.argv[1]
d = open(p, 'rb').read()
cnt = int.from_bytes(d[4:8], 'little')
i = 8; strs = []
for k in range(cnt):
    n = d[i]; strs.append(d[i + 1:i + 1 + n].decode('latin1')); i += 1 + n
data0 = i
G = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
isg = [bool(G.match(s)) for s in strs]
recs = []
j = data0
while j + 5 <= len(d):
    t = d[j]; a = int.from_bytes(d[j + 1:j + 3], 'little'); b = int.from_bytes(d[j + 3:j + 5], 'little')
    if t < 32 and a < cnt and b < cnt and isg[b] and not isg[a]:
        recs.append((j, t, a, b)); j += 5
        fixed = {0: 4, 1: 4, 2: 4, 3: 2, 4: 8, 7: 16}
        if t in fixed:
            j += fixed[t]
        elif t in (5, 6) and j + 4 <= len(d):
            C = int.from_bytes(d[j:j + 4], 'little'); q = j + 4; ok = 0 < C < 64
            for _ in range(C if ok else 0):
                if q + 5 > len(d): ok = False; break
                n = int.from_bytes(d[q + 1:q + 5], 'little')
                if n > 100000: ok = False; break
                q += 5 + n * (8 if t == 5 else 20)
            if ok: j = q
        continue
    j += 1
def val(k):
    j, t, a, b = recs[k]
    end = recs[k + 1][0] if k + 1 < len(recs) else len(d)
    return d[j + 5:end]
def fmt(t, v):
    if t == 0 and len(v) >= 1: return f'bool {v[0]}' + (f' +{len(v)-1}' if len(v) > 1 else '')
    if t == 1 and len(v) >= 4: return f'int {struct.unpack("<i", v[:4])[0]}' + (f' +{len(v)-4}' if len(v) > 4 else '')
    if t == 2 and len(v) >= 4: return f'float {struct.unpack("<f", v[:4])[0]:.6g}' + (f' +{len(v)-4}' if len(v) > 4 else '')
    if t == 7 and len(v) >= 16: return 'float4 ' + ' '.join(f'{x:.4g}' for x in struct.unpack('<4f', v[:16])) + (f' +{len(v)-16}' if len(v) > 16 else '')
    if t == 3 and len(v) >= 2:
        k = int.from_bytes(v[:2], 'little')
        return f'strref {strs[k] if k < cnt else k}' + (f' +{len(v)-2}' if len(v) > 2 else '')
    if t == 4 and len(v) >= 8: return 'range ' + ' '.join(f'{x:.4g}' for x in struct.unpack('<2f', v[:8])) + (f' +{len(v)-8}' if len(v) > 8 else '')
    if t in (5, 6) and len(v) >= 4:
        C = int.from_bytes(v[:4], 'little'); q = 4; w = 8 if t == 5 else 20; chans = []
        if 0 < C < 64:
            for _ in range(C):
                if q + 5 > len(v): break
                n = int.from_bytes(v[q + 1:q + 5], 'little'); q += 5
                if q + n * w > len(v): break
                pts = []
                for r in range(n):
                    f = struct.unpack('<%df' % (w // 4), v[q + r * w:q + (r + 1) * w])
                    pts.append('(' + ','.join(f'{x:.4g}' for x in f) + ')')
                q += n * w
                chans.append(' '.join(pts[:10]) + (' ...' if n > 10 else ''))
            if len(chans) == C:
                extra = len(v) - q
                return f'curve{"4" if t == 6 else ""}x{C} ' + ' || '.join(chans) + (f' +{extra}' if extra else '')
    return f'type{t} len{len(v)} ' + v[:24].hex(' ')
print(f'# {p}: version {int.from_bytes(d[0:4], "little")}, {cnt} strings, data at {data0}, {len(recs)} records')
if '--types' in sys.argv:
    c = collections.Counter(); L = collections.defaultdict(collections.Counter)
    for k, (j, t, a, b) in enumerate(recs):
        c[t] += 1; L[t][len(val(k))] += 1
    for t in sorted(c): print('type', t, c[t], 'value lengths', L[t].most_common(6))
if '--grep' in sys.argv:
    s = sys.argv[sys.argv.index('--grep') + 1].lower()
    for k, (j, t, a, b) in enumerate(recs):
        if s in strs[a].lower(): print(j, strs[a], fmt(t, val(k)))
if '--dump' in sys.argv:
    n = int(sys.argv[sys.argv.index('--dump') + 1])
    for k, (j, t, a, b) in enumerate(recs[:n]): print(j, strs[a], fmt(t, val(k)))
