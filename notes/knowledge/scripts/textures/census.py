"""Header census of every .swatchbin (and other entry) in media/UI/Textures zips."""
import sys, os, struct, zipfile, collections
here = os.path.dirname(os.path.abspath(__file__))
def _find_root(start):
    d = start
    while not os.path.exists(os.path.join(d, 'tools', 'game_path.py')):
        p = os.path.dirname(d)
        if p == d:
            raise SystemExit('repo root (folder with tools/game_path.py) not found above ' + start)
        d = p
    return d


sys.path.insert(0, os.path.join(_find_root(here), 'tools'))
import game_path  # noqa: E402
root = game_path.media('UI', 'Textures')
out = open(sys.argv[1], 'w', encoding='utf-8')
out.write('zip\tentry\tcomp\tsize\tw\th\tdepth\tslices\tmips\tkind\tformat\tblobver\n')
fmtc = collections.Counter(); n = 0
for d, ds, fs in os.walk(root):
    for f in sorted(fs):
        p = os.path.join(d, f)
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        if not f.lower().endswith('.zip'):
            out.write(f'{rel}\t-\t-\t{os.path.getsize(p)}\t\t\t\t\t\t\t\t\n'); continue
        try:
            z = zipfile.ZipFile(p)
        except Exception as e:
            out.write(f'{rel}\tERROR {e}\n'); continue
        for zi in z.infolist():
            if zi.is_dir(): continue
            row = [rel, zi.filename, str(zi.compress_type), str(zi.file_size)]
            try:
                with z.open(zi) as fh: hd = fh.read(0x80)
            except Exception as e:
                out.write('\t'.join(row) + f'\tERR {e}\n'); continue
            if hd[:4] == b'burG' and len(hd) >= 0x78 and hd[0x18] == 0:
                w, h, dep = struct.unpack_from('<III', hd, 0x4C); sl = struct.unpack_from('<H', hd, 0x58)[0]
                mips, kind = hd[0x5A], hd[0x5B]; fmt = struct.unpack_from('<I', hd, 0x74)[0]
                row += [str(w), str(h), str(dep), str(sl), str(mips), str(kind), str(fmt), '0']
                fmtc[fmt] += 1
            elif hd[:4] == b'burG':
                row += [''] * 7 + [str(hd[0x18])]; fmtc['v%d' % hd[0x18]] += 1
            else:
                row += [''] * 6 + ['magic:' + hd[:4].hex(), '']; fmtc['other'] += 1
            out.write('\t'.join(row) + '\n'); n += 1
print(n, fmtc)
