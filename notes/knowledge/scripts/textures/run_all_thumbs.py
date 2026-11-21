import os, sys, time, json
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import thumbs
out = sys.argv[1]
zips = []
for line in open(os.path.join(here, 'census.tsv'), encoding='utf-8').read().splitlines()[1:]:
    z = line.split('\t')[0]
    if z.endswith('.zip') and not z.startswith('hires/') and z not in zips:
        zips.append(z)
res = {}
for z in zips:
    t = time.time()
    name = 'zip_' + z[:-4].replace('/', '__')
    try:
        pages, rows = thumbs.run(out, name, z)
        res[z] = dict(name=name, pages=pages, entries=len(rows), notes=sum(1 for r in rows if r[7]))
    except Exception as e:
        res[z] = dict(name=name, error=str(e))
    print(z, res[z].get('entries'), res[z].get('error', ''), round(time.time() - t, 1), flush=True)
json.dump(res, open(os.path.join(out, 'zip_sheets.json'), 'w'), indent=1)
