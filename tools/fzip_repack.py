"""Rebuild a Forza Horizon game zip, optionally replacing some entries,
keeping the layout the game needs:
  - entries stay in the original order, with their original names, dates and attributes
  - each entry's data starts on a 4096-byte boundary; the padding lives in a
    0x1123 extra field in the local header
  - the central directory's 0x1123 extra field holds that entry's data offset (uint32)
Unchanged entries keep their original compressed bytes. Replaced entries are
deflated fresh.

Usage:
  python -I fzip_repack.py <src.zip> <dst.zip> [entry=replacement_file ...]
  python -I fzip_repack.py --selftest <src.zip>   # repack unchanged, must be byte-identical
"""
import struct
import sys
import zlib

ALIGN = 4096
TAG = 0x1123


def parse(buf):
    eocd = buf.rfind(b'PK\x05\x06')
    if eocd < 0:
        raise SystemExit('no end-of-central-directory record')
    (_, disk, cd_disk, n_here, count, cd_size, cd_off, clen) = struct.unpack_from('<IHHHHIIH', buf, eocd)
    comment = buf[eocd + 22:eocd + 22 + clen]
    entries = []
    p = cd_off
    for _ in range(count):
        f = struct.unpack_from('<IHHHHHHIIIHHHHHII', buf, p)
        (sig, vmade, vneed, flags, method, mtime, mdate, crc, csize, usize,
         nlen, xlen, cmlen, dstart, iattr, eattr, lho) = f
        if sig != 0x02014B50:
            raise SystemExit('bad central directory')
        name_b = buf[p + 46:p + 46 + nlen]
        cextra = buf[p + 46 + nlen:p + 46 + nlen + xlen]
        ccomment = buf[p + 46 + nlen + xlen:p + 46 + nlen + xlen + cmlen]
        lsig, lvneed, lflags, lmethod, lmt, lmd, lcrc, lcs, lus, lnlen, lxlen = struct.unpack_from('<IHHHHHIIIHH', buf, lho)
        if lsig != 0x04034B50:
            raise SystemExit('bad local header')
        data_off = lho + 30 + lnlen + lxlen
        raw = buf[data_off:data_off + csize]
        entries.append(dict(name_b=name_b, vmade=vmade, vneed=vneed, flags=flags, method=method,
                            mtime=mtime, mdate=mdate, crc=crc, csize=csize, usize=usize,
                            cextra=cextra, ccomment=ccomment, dstart=dstart, iattr=iattr,
                            eattr=eattr, raw=raw, lho=lho))
        p += 46 + nlen + xlen + cmlen
    if [e['lho'] for e in entries] != sorted(e['lho'] for e in entries):
        raise SystemExit('central directory order differs from file order; not handled')
    return entries, comment


def other_extras(blob):
    """Extra fields other than 0x1123, kept as-is."""
    out = b''
    i = 0
    while i + 4 <= len(blob):
        hid, ln = struct.unpack_from('<HH', blob, i)
        if hid != TAG:
            out += blob[i:i + 4 + ln]
        i += 4 + ln
    return out


def build(entries, comment):
    out = bytearray()
    central = bytearray()
    for e in entries:
        lho = len(out)
        name = e['name_b']
        keep = other_extras(e['cextra'])  # (none in practice)
        base = lho + 30 + len(name) + len(keep) + 4
        pad = (-base) % ALIGN
        lextra = keep + struct.pack('<HH', TAG, pad) + b'\0' * pad
        data_off = lho + 30 + len(name) + len(lextra)
        assert data_off % ALIGN == 0
        out += struct.pack('<IHHHHHIIIHH', 0x04034B50, e['vneed'], e['flags'], e['method'],
                           e['mtime'], e['mdate'], e['crc'], len(e['raw']), e['usize'],
                           len(name), len(lextra))
        out += name + lextra + e['raw']
        cextra = keep + struct.pack('<HHI', TAG, 4, data_off)
        central += struct.pack('<IHHHHHHIIIHHHHHII', 0x02014B50, e['vmade'], e['vneed'], e['flags'],
                               e['method'], e['mtime'], e['mdate'], e['crc'], len(e['raw']),
                               e['usize'], len(name), len(cextra), len(e['ccomment']),
                               e['dstart'], e['iattr'], e['eattr'], lho)
        central += name + cextra + e['ccomment']
    cd_off = len(out)
    out += central
    out += struct.pack('<IHHHHIIH', 0x06054B50, 0, 0, len(entries), len(entries),
                       len(central), cd_off, len(comment)) + comment
    return bytes(out)


def replace(entries, name, data):
    for e in entries:
        if e['name_b'].decode('utf-8') == name:
            c = zlib.compressobj(9, zlib.DEFLATED, -15)
            e['raw'] = c.compress(data) + c.flush()
            e['method'] = 8
            e['crc'] = zlib.crc32(data) & 0xFFFFFFFF
            e['usize'] = len(data)
            return
    raise SystemExit(f'entry not found: {name}')


def verify(buf):
    """Every entry decompresses, CRCs match, data is 4096-aligned, offsets recorded."""
    entries, _ = parse(buf)
    for e in entries:
        lnlen, lxlen = struct.unpack_from('<HH', buf, e['lho'] + 26)
        data_off = e['lho'] + 30 + lnlen + lxlen
        assert data_off % ALIGN == 0, e['name_b']
        rec = [struct.unpack_from('<I', e['cextra'], i + 4)[0] for i in range(0, len(e['cextra']) - 3, 4)
               if struct.unpack_from('<H', e['cextra'], i)[0] == TAG][:1]
        assert rec == [data_off], (e['name_b'], rec, data_off)
        data = zlib.decompress(e['raw'], -15) if e['method'] == 8 else e['raw']
        assert len(data) == e['usize'] and zlib.crc32(data) & 0xFFFFFFFF == e['crc'], e['name_b']
    return len(entries)


def main():
    if sys.argv[1] == '--selftest':
        src = open(sys.argv[2], 'rb').read()
        entries, comment = parse(src)
        out = build(entries, comment)
        same = out == src
        print(f'selftest {sys.argv[2]}: {len(entries)} entries, rebuilt {len(out)} bytes vs {len(src)}: '
              f'{"BYTE-IDENTICAL" if same else "DIFFERENT"}')
        sys.exit(0 if same else 1)
    src, dst = sys.argv[1], sys.argv[2]
    buf = open(src, 'rb').read()
    entries, comment = parse(buf)
    for spec in sys.argv[3:]:
        name, path = spec.split('=', 1)
        replace(entries, name, open(path, 'rb').read())
        print(f'replaced {name}')
    out = build(entries, comment)
    n = verify(out)
    open(dst, 'wb').write(out)
    print(f'wrote {dst}: {n} entries, {len(out)} bytes, all aligned and CRC-checked')


if __name__ == '__main__':
    main()
