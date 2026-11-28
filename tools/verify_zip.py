"""Check a Forza Horizon game zip the way the game will see it.

For every entry: data starts on a 4096-byte boundary, the central directory
carries the 0x1123 extra field, the data decompresses and matches its CRC-32,
and every .xaml/.xml entry parses as XML. The game's own XAML is often not
strict XML (duplicate attributes and the like; its parser lets that slide), so
with --baseline a parse error only counts when the baseline zip's copy of that
entry parses and ours differs from it; without one, parse errors are only
counted. --baseline also decides which layout rules apply (uses_layout).
When the zip shadows the same archive from media in mediapc, it must keep
every stock entry. Audio and archives mounted by a mod's own loader have
separate loading rules (the callers skip mods with their own loader).
Prints one summary line (OK/FAIL) per zip plus any problems; exit code 1 on
failure.

Usage: python -I verify_zip.py [--baseline <stock.zip>] <zip> [<zip> ...]
"""
import struct
import sys
import zlib
import xml.dom.minidom
from pathlib import PureWindowsPath


def extra_ids(extra):
    ids, q = [], 0
    while q + 4 <= len(extra):
        hid, hlen = struct.unpack_from('<HH', extra, q)
        ids.append(hid)
        q += 4 + hlen
    return ids


def strict_ok(data):
    try:
        xml.dom.minidom.parseString(data)
        return True
    except Exception:
        return False


def entries(path):
    """Stock entry names and readable XML bytes, without checking the archive."""
    names, docs = [], {}
    buf = open(path, 'rb').read()
    eocd = buf.rfind(b'PK\x05\x06')
    _, _, _, _, count, _, cd_off, _ = struct.unpack_from('<IHHHHIIH', buf, eocd)
    p = cd_off
    for _ in range(count):
        f = struct.unpack_from('<IHHHHHHIIIHHHHHII', buf, p)
        method, csize, nlen, xlen, clen, lho = f[4], f[8], f[10], f[11], f[12], f[16]
        name = buf[p + 46:p + 46 + nlen].decode('utf-8', 'replace')
        p += 46 + nlen + xlen + clen
        if not name.endswith('/'):
            names.append(name)
        if not name.lower().endswith(('.xaml', '.xml')):
            continue
        lnlen, lxlen = struct.unpack_from('<HH', buf, lho + 26)
        raw = buf[lho + 30 + lnlen + lxlen:lho + 30 + lnlen + lxlen + csize]
        try:
            docs[name] = raw if method == 0 else zlib.decompress(raw, -15)
        except zlib.error:
            pass
    return names, docs


def shadows_stock(path, baseline):
    mod_path = '/' + PureWindowsPath(path).as_posix().lower()
    _, marker, relative = mod_path.rpartition('/mediapc/')
    if not marker or relative.startswith('audio/'):
        return False
    stock_path = '/' + PureWindowsPath(baseline).as_posix().lower()
    return stock_path.endswith('/media/' + relative)


def uses_layout(path):
    r"""(needs_1123, needs_align), read off the game's own copy of this zip. UI-type zips use
    both; media\audio\enginesynth\*.zip have 0x1123 fields but unaligned data (method 22), so
    holding them to the alignment rule would fail the stock files themselves."""
    buf = open(path, 'rb').read()
    eocd = buf.rfind(b'PK\x05\x06')
    _, _, _, _, count, _, cd_off, _ = struct.unpack_from('<IHHHHIIH', buf, eocd)
    p = cd_off
    has1123 = aligned = True
    for _ in range(count):
        f = struct.unpack_from('<IHHHHHHIIIHHHHHII', buf, p)
        csize, nlen, xlen, clen, lho = f[8], f[10], f[11], f[12], f[16]
        has1123 &= 0x1123 in extra_ids(buf[p + 46 + nlen:p + 46 + nlen + xlen])
        lnlen, lxlen = struct.unpack_from('<HH', buf, lho + 26)
        aligned &= not (csize and (lho + 30 + lnlen + lxlen) % 4096)
        p += 46 + nlen + xlen + clen
    return has1123, aligned


def verify(path, base=None, layout=(True, True), *, required=()):
    buf = open(path, 'rb').read()
    eocd = buf.rfind(b'PK\x05\x06')
    if eocd < 0:
        return ['no end-of-central-directory record'], 0, 0, 0
    _, _, _, _, count, cd_size, cd_off, _ = struct.unpack_from('<IHHHHIIH', buf, eocd)
    problems, xml_count, lenient = [], 0, 0
    seen = set()
    p = cd_off
    for _ in range(count):
        (sig, _vm, _vn, _fl, method, _mt, _md, crc, csize, usize,
         nlen, xlen, clen, _d, _ia, _ea, lho) = struct.unpack_from('<IHHHHHHIIIHHHHHII', buf, p)
        if sig != 0x02014B50:
            problems.append(f'bad central header at {p}')
            break
        name = buf[p + 46:p + 46 + nlen].decode('utf-8', 'replace')
        seen.add(name.lower())
        cextra = buf[p + 46 + nlen:p + 46 + nlen + xlen]
        p += 46 + nlen + xlen + clen
        lsig, = struct.unpack_from('<I', buf, lho)
        if lsig != 0x04034B50:
            problems.append(f'{name}: bad local header')
            continue
        lnlen, lxlen = struct.unpack_from('<HH', buf, lho + 26)
        extra = buf[lho + 30 + lnlen:lho + 30 + lnlen + lxlen]
        data_off = lho + 30 + lnlen + lxlen
        # The central directory's 0x1123 field (data offset) is always there. The local
        # one only holds padding, so the game leaves it out when the data already lands on a
        # 4096 boundary (stock Anthem.zip: TileBackgrounds/MyDesignsGrid.swatchbin). So only
        # the central one is checked.
        if layout[0] and 0x1123 not in extra_ids(cextra):
            problems.append(f'{name}: no 0x1123 field in the central directory')
        if layout[1] and data_off % 4096 and csize:
            problems.append(f'{name}: data at {data_off} not 4096-aligned')
        raw = buf[data_off:data_off + csize]
        if method not in (0, 8):
            continue   # the game's own compression (e.g. 22): can't check the content here
        try:
            data = raw if method == 0 else zlib.decompress(raw, -15)
        except zlib.error as e:
            problems.append(f'{name}: does not decompress ({e})')
            continue
        if len(data) != usize or (zlib.crc32(data) & 0xFFFFFFFF) != crc:
            problems.append(f'{name}: size/CRC mismatch')
            continue
        if name.lower().endswith(('.xaml', '.xml')):
            xml_count += 1
            if not strict_ok(data):
                if base is not None and name in base and base[name] != data and strict_ok(base[name]):
                    problems.append(f'{name}: XML does not parse, but the stock copy does')
                else:
                    lenient += 1
    for name in required:
        if name.lower() not in seen:
            problems.append(f'{name}: missing stock entry (this zip replaces the whole archive)')
    return problems, count, xml_count, lenient


def main():
    args, base, layout = sys.argv[1:], None, (True, True)
    stock = None
    stock_names = ()
    if args[:1] == ['--baseline']:
        # the game's copy decides whether this kind of zip needs the 4096-byte layout
        stock, *args = args[1:]
        stock_names, base = entries(stock)
        layout = uses_layout(stock)
    bad = False
    for path in args:
        try:
            required = stock_names if stock and shadows_stock(path, stock) else ()
            problems, count, xml_count, lenient = verify(path, base, layout, required=required)
        except Exception as e:  # truncated or not a zip at all: a failed check, not a crash
            problems, count, xml_count, lenient = [f'could not read it as a zip ({type(e).__name__}: {e})'], 0, 0, 0
        status = 'OK  ' if not problems else 'FAIL'
        note = f' ({lenient} not strict XML, same as {"stock" if stock else "game files often are"})' if lenient else ''
        print(f'{status} {path}: {count} entries, {xml_count} XML checked{note}, {len(problems)} problem(s)')
        for pr in problems[:20]:
            print('     ' + pr)
        bad |= bool(problems)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
