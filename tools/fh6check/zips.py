"""Game zips a mod ships: the layout the game needs, every stock entry still there, and a rebuild that
comes out byte for byte, so a repack only ever changes the entries I meant to change.

    check_zip(path, stock_path=None, *, own_loader=False, xml=True, roundtrip=True) -> [(level, message)]
    check_loader_manifest(manifest_path, mod_root) -> [(level, message)]
    stock_counterpart(mod_zip, content_dir) -> path or None
    read_zip(buf) -> dict with the parsed layout (never raises on a bad zip; problems go in ['errors'])
    rebuild(info) -> bytes, the archive written again the way the game's packer writes it

Levels: 'fail' = the game (or the mod's own loader) would most likely break on it; 'warn' = something
the game's own zips never do, effect unknown; 'info' = worth knowing, harmless as far as I know.
Path arguments can be bytes objects instead, and nothing in here writes anywhere.

The game's zips come in a few layouts:
  game     every entry's data starts on a 4096-byte boundary; the central 0x1123 extra holds the data
           offset (uint32) and the local extra is one 0x1123 padding field (zero bytes), or nothing at
           all when header + name already end on a boundary. Methods 0/8. UI.zip, Anthem.zip and
           nearly everything else.
  central  central 0x1123 = data offset, but no local extra and no alignment; method 22, which I can't
           inflate here. audio/enginesynth/*.zip and a few root zips such as StateFlow.zip.
  plain    a normal zip, no 0x1123 anywhere: ShadersDXIL.zip, WeatherTextures.zip and a few more.
  empty    zero-byte stand-ins (stripped/stringtables/<lang>.zip).
  zip64    only stripped/gs/swatchbins.zip (game layout, 8-byte 0x1123 past 4 GB); not checked here.
"""
import glob
import os
import struct
import zlib
import xml.etree.ElementTree as ET
import xml.parsers.expat

ALIGN = 4096
TAG = 0x1123
MAX_NAMES = 3          # example names per aggregated message


# ---- parsing ----

def _load(x):
    if isinstance(x, (bytes, bytearray, memoryview)):
        return bytes(x), '<bytes>'
    with open(x, 'rb') as f:
        return f.read(), str(x)


def split_extras(blob):
    """[(id, payload)], and whether the fields exactly cover the blob."""
    out, i = [], 0
    while i + 4 <= len(blob):
        hid, ln = struct.unpack_from('<HH', blob, i)
        out.append((hid, blob[i + 4:i + 4 + ln]))
        i += 4 + ln
    return out, i == len(blob)


def read_zip(buf):
    """Parse a zip without trusting it. Returns dict(kind, entries, errors, ...); kind is one of
    'empty', 'zip64', 'unreadable', 'zip'. Each entry has the central and local fields, the local and
    central extras, data_off and raw (the compressed bytes)."""
    info = dict(kind='zip', size=len(buf), entries=[], errors=[], comment=b'', trailing=0)
    if not buf:
        info['kind'] = 'empty'
        return info
    eocd = buf.rfind(b'PK\x05\x06', max(0, len(buf) - 65557))
    if eocd < 0 or eocd + 22 > len(buf):
        info.update(kind='unreadable', errors=['no end-of-central-directory record'])
        return info
    (_, disk, cd_disk, n_here, count, cd_size, cd_off, clen) = struct.unpack_from('<IHHHHIIH', buf, eocd)
    if count == 0xFFFF or cd_off == 0xFFFFFFFF or cd_size == 0xFFFFFFFF or \
            (eocd >= 20 and buf[eocd - 20:eocd - 16] == b'PK\x06\x07'):
        info['kind'] = 'zip64'
        return info
    info.update(eocd=eocd, cd_off=cd_off, cd_size=cd_size, count=count,
                comment=buf[eocd + 22:eocd + 22 + clen], trailing=len(buf) - (eocd + 22 + clen),
                multi_disk=(disk, cd_disk) != (0, 0) or n_here != count)
    if cd_off + cd_size > eocd:
        info.update(kind='unreadable', errors=[f'central directory ({cd_off}+{cd_size}) runs past the end record ({eocd})'])
        return info
    p = cd_off
    for i in range(count):
        if p + 46 > eocd or buf[p:p + 4] != b'PK\x01\x02':
            info['errors'].append(f'central directory entry {i} is broken (offset {p})')
            info['kind'] = 'unreadable'
            return info
        (sig, vmade, vneed, flags, method, mtime, mdate, crc, csize, usize,
         nlen, xlen, cmlen, dstart, iattr, eattr, lho) = struct.unpack_from('<IHHHHHHIIIHHHHHII', buf, p)
        name_b = buf[p + 46:p + 46 + nlen]
        cextra = buf[p + 46 + nlen:p + 46 + nlen + xlen]
        ccomment = buf[p + 46 + nlen + xlen:p + 46 + nlen + xlen + cmlen]
        p += 46 + nlen + xlen + cmlen
        e = dict(i=i, name_b=name_b, name=name_b.decode('utf-8', 'replace'), vmade=vmade, vneed=vneed,
                 flags=flags, method=method, mtime=mtime, mdate=mdate, crc=crc, csize=csize, usize=usize,
                 cextra=cextra, ccomment=ccomment, dstart=dstart, iattr=iattr, eattr=eattr, lho=lho)
        if lho + 30 > cd_off or buf[lho:lho + 4] != b'PK\x03\x04':
            e['bad_local'] = True
            info['entries'].append(e)
            continue
        (lsig, lvneed, lflags, lmethod, lmt, lmd, lcrc, lcs, lus, lnlen, lxlen) = \
            struct.unpack_from('<IHHHHHIIIHH', buf, lho)
        e.update(local=(lvneed, lflags, lmethod, lmt, lmd, lcrc, lcs, lus), lname=buf[lho + 30:lho + 30 + lnlen],
                 lextra=buf[lho + 30 + lnlen:lho + 30 + lnlen + lxlen])
        e['data_off'] = lho + 30 + lnlen + lxlen
        e['data_end'] = e['data_off'] + csize
        if e['data_end'] > cd_off:
            e['bad_bounds'] = True
        e['raw'] = buf[e['data_off']:min(e['data_end'], cd_off)]
        cf, _ = split_extras(cextra)
        e['c1123'] = [d for h, d in cf if h == TAG]
        info['entries'].append(e)
    return info


def layout_of(info):
    """'game' | 'central' | 'plain' | 'empty' | 'zip64' | 'unreadable' | 'mixed'."""
    if info['kind'] != 'zip':
        return info['kind']
    es = [e for e in info['entries'] if 'data_off' in e]
    if not es:
        return 'plain'
    has = [bool(e['c1123']) for e in es]
    if not any(has):
        return 'plain'
    if not all(has):
        return 'mixed'
    if all(e['data_off'] % ALIGN == 0 for e in es if e['csize']):
        return 'game'
    return 'central'


def content(e):
    """Decompressed bytes for stored/deflate entries, None for other methods; raises zlib.error."""
    if e['method'] == 0:
        return e['raw']
    if e['method'] == 8:
        return zlib.decompress(e['raw'], -15)
    return None


# ---- rebuild ----

def _other_extras(blob):
    fields, _ = split_extras(blob)
    return b''.join(struct.pack('<HH', h, len(d)) + d for h, d in fields if h != TAG)


def rebuild(info, layout=None):
    """Write the archive again from its parsed entries the way the game's packer does. Game layout:
    an entry keeps its local extra as long as that still lands the data on a boundary, otherwise it
    gets the smallest 0x1123 pad, or no field at all when header + name already end on a boundary
    (the packer leaves it out there, so I do too). Central and plain zips keep their extras as they
    are, and the central 0x1123 field always gets worked out again. Game zips come back byte for byte."""
    layout = layout or layout_of(info)
    out, central = bytearray(), bytearray()
    for e in info['entries']:
        lho = len(out)
        name = e['name_b']
        lextra = e.get('lextra', b'')
        if layout == 'game':
            base = lho + 30 + len(name)
            if (base + len(lextra)) % ALIGN:            # the original local extra doesn't align here any more
                keep = _other_extras(lextra)
                b = base + len(keep)
                if b % ALIGN == 0:
                    lextra = keep                       # already on a boundary: the packer leaves the field out
                else:
                    pad = (-(b + 4)) % ALIGN
                    lextra = keep + struct.pack('<HH', TAG, pad) + b'\0' * pad
        data_off = lho + 30 + len(name) + len(lextra)
        out += struct.pack('<IHHHHHIIIHH', 0x04034B50, e['vneed'], e['flags'], e['method'], e['mtime'], e['mdate'],
                           e['crc'], len(e['raw']), e['usize'], len(name), len(lextra)) + name + lextra + e['raw']
        cextra = e['cextra']
        if layout in ('game', 'central'):
            cextra = _other_extras(cextra) + struct.pack('<HHI', TAG, 4, data_off)
        central += struct.pack('<IHHHHHHIIIHHHHHII', 0x02014B50, e['vmade'], e['vneed'], e['flags'], e['method'],
                               e['mtime'], e['mdate'], e['crc'], len(e['raw']), e['usize'], len(name), len(cextra),
                               len(e['ccomment']), e['dstart'], e['iattr'], e['eattr'], lho) + name + cextra + e['ccomment']
    cd_off = len(out)
    out += central
    out += struct.pack('<IHHHHIIH', 0x06054B50, 0, 0, len(info['entries']), len(info['entries']), len(central), cd_off,
                       len(info['comment'])) + info['comment']
    return bytes(out)


# ---- checks ----

class _Report:
    def __init__(self):
        self.items = []
        self.groups = {}

    def add(self, level, msg):
        self.items.append((level, msg))

    def entry(self, level, rule, name):
        """Collect per-entry findings; they come out as one aggregated message per (level, rule)."""
        self.groups.setdefault((level, rule), []).append(name)

    def result(self):
        out = list(self.items)
        for (level, rule), names in self.groups.items():
            n = len(names)
            ex = ', '.join(names[:MAX_NAMES]) + (' ...' if n > MAX_NAMES else '')
            out.append((level, f'{n} entr{"y" if n == 1 else "ies"}: {rule} (e.g. {ex})'))
        order = {'fail': 0, 'warn': 1, 'info': 2}
        return sorted(out, key=lambda x: order[x[0]])


def _strict_xml(data):
    # namespace-aware expat accepts and rejects exactly what verify_zip's minidom does, just a lot faster
    p = xml.parsers.expat.ParserCreate(namespace_separator=' ')
    try:
        p.Parse(data, True)
        return True
    except Exception:
        return False


def _is_engine_index(name):
    return name.lower().endswith('.txt')


def _engine_index_refs(text):
    """File names an EngineSynth .txt index refers to (lines 'Granular,<dat>,<wav>' and
    'Loop,<rpm>,<wav>,<n>'; the first line is 'ThrottleLevel,<Acc|Dec>')."""
    refs = []
    for line in text.splitlines():
        parts = [x.strip() for x in line.split(',')]
        if parts and parts[0] in ('Granular', 'Loop'):
            refs += [x for x in parts[1:] if '.' in x and not x.replace('.', '').isdigit()]
    return refs


def check_zip(path, stock_path=None, *, own_loader=False, xml=True, roundtrip=True):
    """Problems with a game zip a mod ships, as [(level, message)].
    stock_path: the game's own copy this zip replaces (mediapc/X.zip -> media/X.zip), if there is one.
    own_loader: the mod mounts this zip with its own loader (mod.json "ownZipLoader": true), so the
    game's layout rules don't apply, but the bytes have to stay exactly as shipped."""
    R = _Report()
    try:
        buf, label = _load(path)
    except OSError as ex:
        return [('fail', f'cannot read the file: {ex}')]
    info = read_zip(buf)
    stock_buf = sinfo = None
    if stock_path is not None:
        try:
            stock_buf, _ = _load(stock_path)
            sinfo = read_zip(stock_buf)
        except OSError as ex:
            R.add('warn', f'the game\'s copy could not be read ({ex}); checked without it')
    lay = layout_of(info)
    slay = layout_of(sinfo) if sinfo else None

    # --- readable at all
    if info['kind'] == 'empty':
        if sinfo is not None and sinfo['kind'] == 'empty':
            R.add('info', 'zero-byte zip, same as the game\'s copy')
        else:
            R.add('fail', 'zero-byte file: not a zip')
        return R.result()
    if info['kind'] == 'zip64':
        R.add('warn', 'zip64 archive: not checked (only stock stripped/gs/swatchbins.zip is zip64)')
        return R.result()
    if info['kind'] == 'unreadable':
        for err in info['errors']:
            R.add('fail', f'not a readable zip: {err}')
        return R.result()

    entries = info['entries']
    if not entries:
        R.add('warn', 'zip has no entries')
    # --- archive level: game zips have no comment, nothing after the end record, one disk, and the
    # central directory right after the data
    if info['trailing']:
        R.add('warn', f'{info["trailing"]} byte(s) after the end-of-central-directory record')
    if info['comment']:
        R.add('info', f'archive comment ({len(info["comment"])} bytes); no game zip has one')
    if info['multi_disk']:
        R.add('fail', 'multi-disk fields set in the end record')
    if info['eocd'] != info['cd_off'] + info['cd_size']:
        R.add('warn', f'{info["eocd"] - info["cd_off"] - info["cd_size"]} byte(s) between the central directory and the end record')

    # --- per-entry structure
    names = [e['name'] for e in entries]
    seen, lower = set(), {}
    for e in entries:
        n = e['name']
        if n in seen:
            R.entry('fail', 'duplicate entry name', n)
        seen.add(n)
        lower.setdefault(n.lower(), set()).add(n)
        if e.get('bad_local'):
            R.entry('fail', 'local header missing or broken', n)
            continue
        if e.get('bad_bounds'):
            R.entry('fail', 'data runs past the central directory', n)
        if e['flags'] & 0x1:
            R.entry('fail', 'encrypted', n)
        if e['flags'] & 0x8:
            R.entry('fail' if lay != 'plain' else 'warn', 'uses a data descriptor (flag bit 3); no game zip does', n)
        elif e['local'][1:] != (e['flags'], e['method'], e['mtime'], e['mdate'], e['crc'], e['csize'], e['usize']) \
                or e['lname'] != e['name_b']:
            R.entry('fail', 'local header disagrees with the central directory (name/method/CRC/sizes/date)', n)
        nb = e['name_b']
        if b'\\' in nb or nb.startswith(b'/') or b'..' in nb.split(b'/') or any(c > 127 for c in nb):
            R.entry('warn', "name with '\\', a leading '/', '..' or non-ASCII (the game's own zips never have names like that)", n)
        if e['ccomment']:
            R.entry('info', 'entry comment', n)
    for k, v in lower.items():
        if len(v) > 1:
            R.entry('warn', 'names that differ only by case', ' / '.join(sorted(v)))
    good = [e for e in entries if 'data_off' in e and not e.get('bad_bounds')]
    if [e['lho'] for e in entries] != sorted(e['lho'] for e in entries):
        R.add('warn', 'central directory order differs from file order (never in game zips; fzip_repack refuses it)')
    srt = sorted(good, key=lambda e: e['lho'])
    if srt and srt[0]['lho'] != 0:
        R.add('warn', f'{srt[0]["lho"]} byte(s) before the first entry')
    for a, b in zip(srt, srt[1:]):
        if b['lho'] < a['data_end']:
            R.entry('fail', 'overlaps the previous entry', b['name'])
        elif b['lho'] > a['data_end']:
            R.entry('warn', 'gap before this entry (game zips have none)', b['name'])
    if srt and srt[-1]['data_end'] < info['cd_off']:
        R.add('warn', f'{info["cd_off"] - srt[-1]["data_end"]} byte(s) between the last entry and the central directory')

    # --- content: inflate + size + CRC for stored/deflate; other methods can't be checked here
    data = {}
    odd_methods = {}
    for e in good:
        if e['method'] in (0, 8):
            try:
                if e['method'] == 8:
                    o = zlib.decompressobj(-15)
                    d = o.decompress(e['raw'])
                    if not o.eof:
                        R.entry('fail', 'deflate stream is truncated', e['name'])
                        continue
                    if o.unused_data:
                        R.entry('warn', 'bytes left over after the deflate stream (compressed size too big)', e['name'])
                else:
                    d = e['raw']
            except zlib.error as ex:
                R.entry('fail', f'does not decompress ({ex})', e['name'])
                continue
            if len(d) != e['usize'] or zlib.crc32(d) & 0xFFFFFFFF != e['crc']:
                R.entry('fail', 'size/CRC-32 mismatch', e['name'])
                continue
            data[e['name']] = d
        else:
            odd_methods.setdefault(e['method'], []).append(e['name'])
    for m, ns in odd_methods.items():
        level = 'info' if (m == 22 and (slay == 'central' or lay == 'central')) else 'warn'
        R.add(level, f'{len(ns)} entr{"y" if len(ns) == 1 else "ies"} use compression method {m}: content and CRC not checkable here'
                     + ('' if m == 22 else ' (game zips use only 0, 8 and 22)'))

    # --- layout
    expected = slay if slay in ('game', 'central', 'plain') else None
    if expected is None:
        expected = lay if lay in ('game', 'central') else ('plain' if own_loader else 'game')
    if own_loader:
        if lay != 'plain':
            R.add('info', f'own-loader zip uses the {lay} layout')
        else:
            R.add('info', 'plain zip mounted by the mod\'s own loader: game layout rules skipped; bytes must stay as shipped (loader manifest offsets)')
    elif expected == 'game':
        omitted = 0
        for e in good:
            n = e['name']
            if e['csize'] and e['data_off'] % ALIGN:
                R.entry('fail', 'data not on a 4096-byte boundary', n)
            if not e['c1123']:
                R.entry('fail', 'no 0x1123 field in the central directory', n)
            elif len(e['c1123'][0]) != 4 or struct.unpack('<I', e['c1123'][0])[0] != e['data_off']:
                R.entry('fail', 'central 0x1123 field is not the data offset', n)
            lf, exact = split_extras(e['lextra'])
            if not e['lextra']:
                omitted += e['data_off'] % ALIGN == 0
            elif not (exact and len(lf) == 1 and lf[0][0] == TAG):
                R.entry('warn', 'local extra is not a single 0x1123 padding field', n)
            elif lf[0][1].count(0) != len(lf[0][1]):
                R.entry('warn', 'local 0x1123 padding is not all zero bytes (always zero in stock)', n)
            if (e['vmade'], e['vneed'], e['flags']) != (10, 10, 0):
                R.entry('info', 'version made/needed or flags differ from the game\'s 10/10/0', n)
            if e['method'] not in (0, 8):
                R.entry('warn', f'method {e["method"]} in a 4096-aligned zip (game ones use 0/8 only)', n)
        if lay == 'plain':
            R.add('fail', 'no game layout at all (no 0x1123 fields, data not aligned): a normal zip tool\'s output; '
                          'the game crashes on these in UI zips. Repack with tools/fzip_repack.py')
        if omitted and lay == 'game':
            R.add('info', f'{omitted} entr{"y has" if omitted == 1 else "ies have"} no local 0x1123 field (data already aligned; '
                          'the game does this too). tools/fzip_repack.py would add 4096 bytes each; use the patched round trip')
    elif expected == 'central':
        for e in good:
            if not e['c1123']:
                R.entry('fail', 'no 0x1123 field in the central directory (the game\'s copy has one per entry)', e['name'])
            elif len(e['c1123'][0]) != 4 or struct.unpack('<I', e['c1123'][0])[0] != e['data_off']:
                R.entry('fail', 'central 0x1123 field is not the data offset', e['name'])
        if slay is None:
            R.add('warn', 'unaligned zip with 0x1123 fields and no stock copy to compare: only audio/enginesynth and a few root zips look like this')
    # expected == 'plain': the game's own copy is a plain zip too, so there's nothing to hold it to

    if slay and lay != slay and not own_loader and lay in ('game', 'central', 'plain') and slay in ('game', 'central', 'plain') \
            and not (lay == 'plain' and slay == 'game'):      # that one is already a fail above
        R.add('fail' if slay == 'game' else 'warn', f'layout is {lay}, the game\'s copy is {slay}')

    # --- XML strictness: only counts where the stock copy parses and ours differs, same as verify_zip
    if xml:
        sdata = None
        lenient = 0
        for n, d in data.items():
            if not n.lower().endswith(('.xml', '.xaml')) or _strict_xml(d):
                continue
            if sdata is None:
                sdata = {}
                if sinfo is not None and sinfo['kind'] == 'zip':
                    for se in sinfo['entries']:
                        if se['name'].lower().endswith(('.xml', '.xaml')) and 'data_off' in se:
                            try:
                                c = content(se)
                            except zlib.error:
                                c = None
                            if c is not None:
                                sdata[se['name']] = c
            s = sdata.get(n)
            if s is not None and s != d and _strict_xml(s):
                R.entry('fail', 'XML does not parse, but the game\'s copy does', n)
            else:
                lenient += 1
        if lenient:
            same_as = "the game's copy" if sinfo is not None else 'game files often are'
            R.add('info', f'{lenient} XAML/XML entr{"y" if lenient == 1 else "ies"} not strict XML, same as {same_as}')

    # --- EngineSynth sample index: every file the zip's own .txt index names has to be in the zip
    idx_refs, idx_files = set(), 0
    for n, d in data.items():
        if _is_engine_index(n):
            refs = _engine_index_refs(d.decode('utf-8', 'replace'))
            if refs:
                idx_files += 1
                idx_refs.update(refs)
    if idx_files:
        missing = sorted(r for r in idx_refs if r not in seen)
        for r in missing:
            R.entry('fail', 'named in the zip\'s EngineSynth .txt index but not in the zip', r)
        unref = sorted(n for n in seen if n not in idx_refs and not _is_engine_index(n))
        if unref:
            R.add('info', f'{len(unref)} entr{"y" if len(unref) == 1 else "ies"} not named in the EngineSynth index (e.g. {", ".join(unref[:MAX_NAMES])})')

    # --- byte-identical rebuild: can my tools write this exact file again?
    if roundtrip and not any(lv == 'fail' for lv, _ in R.items) and not any(k[0] == 'fail' for k in R.groups) \
            and layout_of(info) in ('game', 'central', 'plain') and not info['trailing'] \
            and [e['lho'] for e in entries] == sorted(e['lho'] for e in entries):
        if rebuild(info) != buf:
            R.add('warn', 'cannot be rebuilt byte-identically from its own entries (unusual layout); '
                          'fzip_repack edits would change more than the replaced entries')

    # --- completeness against the game's copy (a mediapc zip replaces the whole archive)
    if sinfo is not None:
        if sinfo['kind'] == 'empty':
            R.add('info', 'the game\'s copy is a zero-byte file (e.g. an uninstalled language pack)')
        elif sinfo['kind'] == 'zip':
            snames = [e['name'] for e in sinfo['entries']]
            sset = set(snames)
            lowset = {n.lower() for n in names}
            missing = [n for n in snames if n not in seen]
            ci = [n for n in missing if n.lower() in lowset]
            hard = [n for n in missing if n.lower() not in lowset]
            # an EngineSynth zip that names its own samples consistently may rename the game's ones
            soft = own_loader or (idx_files and not any(r not in seen for r in idx_refs))
            for n in hard:
                R.entry('info' if soft else 'fail', 'in the game\'s copy but missing here (this zip replaces the whole archive)', n)
            for n in ci:
                R.entry('warn', 'in the game\'s copy with different letter case here', n)
            added = [n for n in names if n not in sset]
            if added:
                R.add('info', f'{len(added)} entr{"y" if len(added) == 1 else "ies"} not in the game\'s copy (e.g. {", ".join(added[:MAX_NAMES])})')
            byname = {e['name']: e for e in good}
            changed, recompressed, meta, method_changed = [], [], 0, []
            for se in sinfo['entries']:
                me = byname.get(se['name'])
                if me is None or 'data_off' not in se:
                    continue
                if me['method'] != se['method']:
                    method_changed.append(se['name'])
                if me['method'] == se['method'] and me['raw'] == se.get('raw'):
                    same = True
                elif me['method'] in (0, 8) and se['method'] in (0, 8):
                    try:
                        same = data.get(me['name']) == content(se)
                    except zlib.error:
                        same = False
                    if same:
                        recompressed.append(se['name'])
                else:
                    same = (me['crc'], me['usize']) == (se['crc'], se['usize'])
                if not same:
                    changed.append(se['name'])
                if (me['mtime'], me['mdate'], me['iattr'], me['eattr']) != (se['mtime'], se['mdate'], se['iattr'], se['eattr']):
                    meta += 1
            if changed:
                R.add('info', f'{len(changed)} of {len(snames)} entries differ from the game\'s copy (e.g. {", ".join(changed[:MAX_NAMES])})')
            if recompressed:
                R.add('info', f'{len(recompressed)} entr{"y" if len(recompressed) == 1 else "ies"} re-compressed with the same content as the game\'s copy (e.g. {", ".join(recompressed[:MAX_NAMES])})')
            if method_changed:
                R.add('info' if own_loader else 'warn',
                      f'{len(method_changed)} entr{"y" if len(method_changed) == 1 else "ies"} use a different compression method than the game\'s copy (e.g. {", ".join(method_changed[:MAX_NAMES])})')
            if meta:
                R.add('info', f'{meta} entr{"y" if meta == 1 else "ies"} with different dates/attributes than the game\'s copy')
            common_mod = [n for n in names if n in sset]
            common_stock = [n for n in snames if n in seen]
            if common_mod != common_stock:
                R.add('info', 'entries are in a different order than in the game\'s copy')
        elif sinfo['kind'] == 'unreadable':
            R.add('warn', 'the game\'s copy is not a readable zip; completeness not checked')
    return R.result()


def check_loader_manifest(manifest_path, mod_root):
    """Revolusound-style zipmanifest.user.xml: <Zip path="game:\\mediapc\\..." dirstart dirsize direntries .../>.
    The loader reads each zip's central directory straight from these numbers, so they have to match
    the zip as shipped: dirstart = central directory offset, dirsize = central directory + end record
    (= file size - dirstart), direntries = entry count."""
    out = []
    try:
        root = ET.parse(manifest_path).getroot()
    except Exception as ex:
        return [('fail', f'loader manifest does not parse: {ex}')]
    zips = {os.path.normcase(p): p for p in glob.glob(os.path.join(mod_root, '**', '*.zip'), recursive=True)}
    listed = set()
    for z in root.iter('Zip'):
        path = z.get('path') or ''
        rel = path.split(':\\', 1)[1] if ':\\' in path else path
        local = os.path.normcase(os.path.join(mod_root, rel))
        listed.add(local)
        if local not in zips:
            out.append(('fail', f'manifest lists {path}, which the mod does not ship'))
            continue
        with open(zips[local], 'rb') as f:
            buf = f.read()
        info = read_zip(buf)
        if info['kind'] != 'zip':
            out.append(('fail', f'{os.path.basename(zips[local])}: not a readable zip ({info["kind"]})'))
            continue
        try:
            want = (int(z.get('dirstart')), int(z.get('dirsize')), int(z.get('direntries')))
        except (TypeError, ValueError):
            out.append(('fail', f'{path}: dirstart/dirsize/direntries missing or not numbers'))
            continue
        have = (info['cd_off'], len(buf) - info['cd_off'], info['count'])
        if want != have:
            out.append(('fail', f'{os.path.basename(zips[local])}: manifest says dirstart/dirsize/direntries {want}, '
                                f'the zip has {have}; the loader would read garbage'))
    # zips sitting next to listed ones that the manifest leaves out won't be mounted by the loader
    dirs = {os.path.dirname(k) for k in listed}
    for k, v in zips.items():
        if k not in listed and os.path.dirname(k) in dirs:
            out.append(('warn', f'{os.path.relpath(v, mod_root)} is not in the loader manifest'))
    return out


def stock_counterpart(mod_zip, content_dir):
    """mods/<Name>/mediapc/<rest> -> <Content>/media/<rest> (also mods/<Name>/media/<rest>); None if absent.
    Windows paths are case-insensitive, so the name as shipped is fine."""
    parts = os.path.normpath(mod_zip).split(os.sep)
    low = [p.lower() for p in parts]
    for layer in ('mediapc', 'media'):
        if layer in low:
            i = len(low) - 1 - low[::-1].index(layer)
            cand = os.path.join(content_dir, 'media', *parts[i + 1:])
            return cand if os.path.isfile(cand) else None
    return None


if __name__ == '__main__':
    import sys
    args = sys.argv[1:]
    stock = None
    if args[:1] == ['--stock']:
        stock, args = args[1], args[2:]
    for a in args:
        for level, msg in check_zip(a, stock):
            print(f'{level:4} {a}: {msg}')
