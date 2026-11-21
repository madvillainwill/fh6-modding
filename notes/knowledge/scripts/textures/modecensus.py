import sys, os, zipfile, collections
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
import numpy as np, texdec, game_path
tot = collections.Counter()
for zr in sys.argv[1:]:
    z = zipfile.ZipFile(game_path.media('UI', 'Textures', *zr.split('/')))
    c = collections.Counter(); n = 0
    for nm in z.namelist():
        d = z.read(nm); h = texdec.header(d)
        if not h or h.get('fmt') != 9: continue
        nb = ((h['w'] + 3) // 4) * ((h['h'] + 3) // 4); n += 1
        b = np.frombuffer(d, np.uint8, offset=h['H'])[:nb * 16].reshape(-1, 16)
        c.update(texdec.block_modes(b).tolist())
    tot.update(c); s = sum(c.values())
    print(zr, n, 'textures', s, 'blocks', ' '.join('m%d %.1f%%' % (k, 100 * v / s) for k, v in sorted(c.items())))
s = sum(tot.values()); print('total', s, ' '.join('m%d %.1f%%' % (k, 100 * v / s) for k, v in sorted(tot.items())))
