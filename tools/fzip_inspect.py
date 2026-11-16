"""Dump the layout of a Forza Horizon game zip: per-entry method, sizes, data
offset, 4096-byte alignment and extra fields (the game expects 0x1123). What
you reach for when a repacked zip crashes the game and stock doesn't.

Usage: python -I fzip_inspect.py <zip> [name-substring]
"""
import struct
import sys
import zlib


def read_central(buf):
    eocd = buf.rfind(b'PK\x05\x06')
    if eocd < 0:
        raise SystemExit('no end-of-central-directory record')
    _, _, _, _, count, cd_size, cd_off, clen = struct.unpack_from('<IHHHHIIH', buf, eocd)
    entries = []
    p = cd_off
    for _ in range(count):
        (sig, vmade, vneed, flags, method, mtime, mdate, crc, csize, usize,
         nlen, xlen, clen2, disk, iattr, eattr, lho) = struct.unpack_from('<IHHHHHHIIIHHHHHII', buf, p)
        assert sig == 0x02014B50, hex(sig)
        name = buf[p + 46:p + 46 + nlen].decode('utf-8', 'replace')
        cextra = buf[p + 46 + nlen:p + 46 + nlen + xlen]
        entries.append(dict(name=name, method=method, flags=flags, crc=crc, csize=csize, usize=usize,
                            lho=lho, cextra=cextra, vmade=vmade, vneed=vneed, mtime=mtime, mdate=mdate,
                            iattr=iattr, eattr=eattr))
        p += 46 + nlen + xlen + clen2
    return entries, dict(eocd=eocd, cd_off=cd_off, cd_size=cd_size, count=count)


def extras(blob):
    out = []
    i = 0
    while i + 4 <= len(blob):
        hid, ln = struct.unpack_from('<HH', blob, i)
        out.append((hid, blob[i + 4:i + 4 + ln]))
        i += 4 + ln
    return out


def main():
    path = sys.argv[1]
    want = sys.argv[2].lower() if len(sys.argv) > 2 else None
    buf = open(path, 'rb').read()
    entries, info = read_central(buf)
    entries_sorted = sorted(entries, key=lambda e: e['lho'])
    methods, misaligned, bad_crc = {}, 0, 0
    for idx, e in enumerate(entries_sorted):
        sig, vneed, flags, method, mt, md, crc, cs, us, nlen, xlen = struct.unpack_from('<IHHHHHIIIHH', buf, e['lho'])
        assert sig == 0x04034B50
        lextra = buf[e['lho'] + 30 + nlen:e['lho'] + 30 + nlen + xlen]
        data_off = e['lho'] + 30 + nlen + xlen
        e['data_off'] = data_off
        e['lextra'] = lextra
        # slot_end is where the next entry starts; 'room' below is how far the data could grow in place
        nxt = entries_sorted[idx + 1]['lho'] if idx + 1 < len(entries_sorted) else info['cd_off']
        e['slot_end'] = nxt
        methods[e['method']] = methods.get(e['method'], 0) + 1
        if data_off % 4096:
            misaligned += 1
        raw = buf[data_off:data_off + e['csize']]
        # stored or deflate only: a method 22 zip (audio enginesynth) stops here with a zlib error
        data = raw if e['method'] == 0 else zlib.decompress(raw, -15)
        if zlib.crc32(data) & 0xFFFFFFFF != e['crc']:
            bad_crc += 1
    print(f"{path}\n  entries={info['count']} central_dir@{info['cd_off']} size={len(buf)}")
    print(f"  methods={methods}  data not 4096-aligned={misaligned}  crc mismatches={bad_crc}")
    order_same = [e['name'] for e in entries] == [e['name'] for e in entries_sorted]
    print(f"  central-directory order == file order: {order_same}")
    for e in entries:
        if want and want not in e['name'].lower():
            continue
        lx = [(hex(h), d.hex()) for h, d in extras(e['lextra'])]
        cx = [(hex(h), d.hex()) for h, d in extras(e['cextra'])]
        print(f"  {e['name']}: method={e['method']} csize={e['csize']} usize={e['usize']} crc={e['crc']:08x}")
        print(f"     local@{e['lho']} data@{e['data_off']} (mod4096={e['data_off'] % 4096}) slot_end@{e['slot_end']} room={e['slot_end'] - e['data_off']}")
        print(f"     local extra={lx}  central extra={cx}  flags={e['flags']:#x} vmade={e['vmade']} vneed={e['vneed']}")


if __name__ == '__main__':
    main()
