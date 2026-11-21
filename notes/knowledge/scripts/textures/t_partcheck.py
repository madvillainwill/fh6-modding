"""Empirical partition-table check: per (mode, partition) the mean colour jump across block edges.
A wrong table row would put pixels on the wrong endpoints and show up as a much larger jump."""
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
acc = collections.defaultdict(lambda: [0.0, 0.0, 0])
for zn in ['Anthem.zip', 'data_bound/Anthem.zip', 'data_bound/Horizon_Map.zip']:
    z = zipfile.ZipFile(game_path.media('UI', 'Textures', *zn.split('/')))
    for n in z.namelist():
        d = z.read(n); h = texdec.header(d)
        if not h or h.get('fmt') != 9 or h['w'] < 16 or h['h'] < 16 or h['w'] % 4 or h['h'] % 4: continue
        bw, bh = h['w'] // 4, h['h'] // 4
        px = np.frombuffer(d, np.uint8, offset=h['H'])[:bw * bh * 16].reshape(-1, 16)
        dec, modes = texdec.decode_bc7(px)
        part = np.zeros(len(px), np.int64)
        for m, pb in ((0, 4), (1, 6), (2, 6), (3, 6), (7, 6)):
            sel = modes == m
            if sel.any():
                bits = np.unpackbits(px[sel], axis=1, bitorder='little').astype(np.int64)
                part[sel] = (bits[:, m + 1:m + 1 + pb] << np.arange(pb)).sum(1)
        img = dec.reshape(bh, bw, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, 4).astype(float)
        img[..., :3] *= img[..., 3:4] / 255
        # per block: intra horizontal diffs and right-edge diffs
        dx = np.abs(np.diff(img, axis=1)).sum(-1)            # (H, W-1)
        dx = np.concatenate([dx, np.zeros((dx.shape[0], 1))], 1).reshape(bh, 4, bw, 4)
        intra = dx[:, :, :, :3].mean((1, 3)); edge = dx[:, :, :, 3].mean(1)
        dy = np.abs(np.diff(img, axis=0)).sum(-1)
        dy = np.concatenate([dy, np.zeros((1, dy.shape[1]))], 0).reshape(bh, 4, bw, 4)
        intra = (intra + dy[:, :3].mean((1, 3))) / 2; edge = (edge + dy[:, 3].mean(-1)) / 2
        valid = np.ones((bh, bw), bool); valid[:, -1] = False; valid[-1, :] = False
        md = modes.reshape(bh, bw); pt = part.reshape(bh, bw)
        for m in range(8):
            for p in np.unique(pt[(md == m) & valid]):
                s = (md == m) & (pt == p) & valid
                a = acc[(m, int(p))]; a[0] += intra[s].sum(); a[1] += edge[s].sum(); a[2] += s.sum()
rows = []
for (m, p), (i, e, c) in sorted(acc.items()):
    rows.append((m, p, c, i / c, e / c))
for m in range(8):
    r = [x for x in rows if x[0] == m and x[2] >= 50]
    if not r: continue
    med = np.median([x[4] for x in r])
    worst = sorted(r, key=lambda x: -x[4] / med)[:4]
    print('mode', m, 'partitions', len(r), 'median edge', round(med, 2), 'median intra', round(np.median([x[3] for x in r]), 2),
          'worst', [(x[1], x[2], round(x[4] / med, 2)) for x in worst])
