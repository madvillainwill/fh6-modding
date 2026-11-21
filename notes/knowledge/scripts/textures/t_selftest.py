import sys, os, zipfile, random
here = os.path.dirname(os.path.abspath(__file__))
def _find_root(start):
    d = start
    while not os.path.exists(os.path.join(d, 'tools', 'game_path.py')):
        p = os.path.dirname(d)
        if p == d:
            raise SystemExit('repo root (folder with tools/game_path.py) not found above ' + start)
        d = p
    return d


root = _find_root(here)
sys.path.insert(0, os.path.join(root, 'tools')); sys.path.insert(0, here)
import numpy as np, texdec, bc7, game_path
print('table problems:', texdec.table_selfcheck())
z = zipfile.ZipFile(game_path.media('UI', 'Textures', 'Anthem.zip'))
blocks = []
for n in z.namelist()[:400]:
    d = z.read(n); h = texdec.header(d)
    if h and h.get('fmt') == 9:
        px = np.frombuffer(d, np.uint8, offset=h['H'])
        nb = ((h['w'] + 3) // 4) * ((h['h'] + 3) // 4)
        blocks.append(px[:nb * 16].reshape(-1, 16))
B = np.concatenate(blocks); print('blocks', len(B))
dec, modes = texdec.decode_bc7(B)
import collections; print('modes', collections.Counter(modes.tolist()))
mism = 0; checked = 0
for i in range(0, len(B), max(1, len(B)//20000)):
    ref = bc7.decode_block(B[i])
    if ref is not None:
        checked += 1
        if not np.array_equal(ref, dec[i]): mism += 1
print('modes4-6 checked', checked, 'mismatch', mism)
# flat-block check for multi-subset: when approx says flat (all endpoints equal) compare
