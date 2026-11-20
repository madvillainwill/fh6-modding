"""Sound banks (.bank): FMOD Studio's RIFF 'FEV ' container with an FSB5 sample bank inside.

Standard library only, and read-only. Files get mmapped, so the structural walk only touches the
chunk headers, the FSB5 header and the sample headers, never the audio itself. Every check returns
a list of (level, message), level being 'fail', 'warn' or 'info'.

    check_bank(path, stock_path=None, roundtrip=False, sibling=True) -> problems
    check_bank_bytes(buf, stock=None, roundtrip=False, meta=None, assets=None) -> problems
    parse_riff(buf) -> (root Chunk or None, problems)      container structure, pad bytes, EOF
    serialize(root, buf) -> bytearray                       rebuild: sizes recomputed, pads zero
    roundtrip_problems(buf) -> problems                     parse + serialize + byte compare
    parse_fsb5(buf, off, avail) -> (Fsb5 or None, problems)
    fsb5_content_problems(fsb5) -> problems                 per-sample sanity, no audio read
    bank_info(buf) -> (info dict, problems)                 everything inside one bank
    compare_with_stock(buf, stock_buf) -> problems          a replacement bank vs the stock file
    pair_problems(assets_buf, meta_buf) -> problems         X.assets.bank vs the X.bank next to it
    bank_guid(path) -> 16-byte GUID or None                 BNKI GUID (header read only)
    guid_problems(path, stock_guids) -> problems            new-name bank reusing a stock bank's GUID

How the game's own banks are built. All of this holds for every stock bank in media/audio/fmodbanks
(the empty language placeholders aside) and for the menu-music and Revolusound banks, so a FAIL
means the bank is broken, not just unusual:
  * RIFF 'FEV ': top level 'FMT ' (8 bytes, always 146, 146), 'LIST PROJ', and in sample banks one
    'SND ' last. Chunk ids are 4 chars of A-Z 0-9 space, sizes nest exactly, every odd-sized chunk
    is followed by one zero pad byte, and RIFF size + 8 = file size. Parse + rebuild comes out byte
    for byte the same.
  * In LIST PROJ: a LIST whose first child is LCNT holds exactly LCNT more children. HASH and SNDH
    start with a u16 written as 2n+1. HASH: n = 0 -> 2 bytes, else u16 entry size 20 + n entries.
    SNDH: size 0 (no samples) or 12 = 3, 8, then u32 FSB5 file offset + u32 FSB5 size.
  * The FSB5 sits in the 'SND ' data on a 32-byte file offset after 0-30 zero bytes and ends exactly
    where 'SND ' ends. FSB5 v1, header 0x3C; header + sample headers + names + data = the SNDH size.
    Sample headers: u64 mode word (bit 0 more chunks, bits 1-4 rate index, bits 5-6 channel code
    1/2/6/8, bits 7-33 data offset / 32, bits 34-63 frames), extra chunks u32 (bit 0 more, bits 1-24
    size, bits 25-31 type); the block is zero-padded so the sample data starts 32-aligned.
  * An assets bank's sample index: LIST WAVS of 30-byte WAV chunks (GUID, u32 12, u16 0, u32 index,
    u32 mode) or STBL = u32 1, u32 0, u16 n, n x u64 hash (ascending), u16 n, n x u24 index, u32 4.
    Either way n = the FSB5 sample count and the indices are 0..n-1, each exactly once.
"""
import mmap
import os
import struct

FAIL, WARN, INFO = 'fail', 'warn', 'info'
CONTAINERS = (b'RIFF', b'LIST')
ID_CHARS = frozenset(b'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ')
MAX_DEPTH = 64
STOCK_FMT = (146, 146)             # what every non-empty stock bank says

CODECS = {0: 'none', 1: 'PCM8', 2: 'PCM16', 3: 'PCM24', 4: 'PCM32', 5: 'PCMFLOAT', 6: 'GCADPCM', 7: 'IMAADPCM',
          8: 'VAG', 9: 'HEVAG', 10: 'XMA', 11: 'MPEG', 12: 'CELT', 13: 'AT9', 14: 'XWMA', 15: 'VORBIS',
          16: 'FADPCM', 17: 'OPUS'}
SEEN_CODECS = {15: 'stock', 2: 'stock and our menu banks', 16: 'third-party banks only (Revolusound)'}
PCM_BYTES = {1: 1, 2: 2, 3: 3, 4: 4, 5: 4}
RATES = {0: 4000, 1: 8000, 2: 11000, 3: 11025, 4: 16000, 5: 22050, 6: 24000, 7: 32000, 8: 44100, 9: 48000,
         10: 96000}
CHANNELS = {0: 1, 1: 2, 2: 6, 3: 8}


# ---------------------------------------------------------------- RIFF container

class Chunk:
    __slots__ = ('cid', 'off', 'size', 'form', 'children', 'pad')

    def __init__(self, cid, off, size, form=None):
        self.cid = cid          # 4-byte id
        self.off = off          # offset of the 8-byte chunk header
        self.size = size        # declared data size (without the pad byte)
        self.form = form        # list type for RIFF/LIST, else None
        self.children = [] if form is not None else None
        self.pad = None         # value of the pad byte after an odd-sized chunk

    @property
    def data_off(self):
        return self.off + 8

    @property
    def end(self):
        return self.off + 8 + self.size

    @property
    def label(self):
        s = self.cid.decode('latin1')
        if self.form is not None:
            s += ' ' + self.form.decode('latin1')
        return f"'{s}' @0x{self.off:X}"

    def walk(self, depth=0):
        yield depth, self
        if self.children is not None:
            for c in self.children:
                yield from c.walk(depth + 1)

    def find(self, cid, form=None):
        """Direct children with this id (and list type)."""
        return [c for c in (self.children or []) if c.cid == cid and (form is None or c.form == form)]


def _u32(buf, off):
    return struct.unpack_from('<I', buf, off)[0]


def parse_riff(buf):
    """Chunk tree. Fails on: no RIFF/'FEV ' header, a chunk id outside A-Z 0-9 space, a chunk running
    past its parent, stray bytes, a missing or non-zero pad byte after an odd-sized chunk, a nested
    RIFF, and a RIFF size that doesn't end exactly at EOF (truncated or trailing bytes)."""
    probs = []
    n = len(buf)
    if n < 12 or bytes(buf[0:4]) != b'RIFF':
        return None, [(FAIL, 'not a RIFF file (no RIFF header)')]
    size = _u32(buf, 4)
    form = bytes(buf[8:12])
    if form != b'FEV ':
        probs.append((FAIL, f"RIFF form is {form!r}; FMOD Studio banks use 'FEV '"))
    root = Chunk(b'RIFF', 0, size, form)
    if size < 4:
        return root, probs + [(FAIL, f'RIFF size {size} is too small')]
    end = 8 + size
    if end > n:
        probs.append((FAIL, f'RIFF size says {end:,} bytes but the file has {n:,}: truncated'))
    _children(buf, root, 12, min(end, n), probs, 1)
    if end < n:
        extra = n - end
        if size & 1 and extra == 1:
            root.pad = buf[end]
            if root.pad:
                probs.append((FAIL, f'pad byte after the RIFF chunk is 0x{root.pad:02X}, not 0'))
        else:
            probs.append((FAIL, f'{extra:,} bytes after the end of the RIFF chunk (RIFF size {size:,}, file {n:,})'))
    elif size & 1 and end == n:
        probs.append((FAIL, f'RIFF size {size} is odd and the file has no pad byte after it'))
    return root, probs


def _children(buf, parent, off, end, probs, depth):
    while off < end:
        if end - off < 8:
            probs.append((FAIL, f'{end - off} stray byte(s) at 0x{off:X}, too short for a chunk, inside {parent.label}'))
            return
        cid = bytes(buf[off:off + 4])
        size = _u32(buf, off + 4)
        if not set(cid) <= ID_CHARS:
            probs.append((FAIL, f'bad chunk id {cid!r} at 0x{off:X} inside {parent.label}'))
            return
        data_end = off + 8 + size
        if data_end > end:
            probs.append((FAIL, f"'{cid.decode('latin1')}' at 0x{off:X} (size {size:,}) runs past the end of "
                                f"{parent.label} at 0x{end:X}"))
            return
        if cid in CONTAINERS:
            if cid == b'RIFF':
                probs.append((FAIL, f'nested RIFF chunk at 0x{off:X}'))
            if size < 4:
                probs.append((FAIL, f'{cid.decode()} at 0x{off:X} has size {size}, too small for a list type'))
                return
            if depth >= MAX_DEPTH:
                probs.append((FAIL, f'chunks nested deeper than {MAX_DEPTH} at 0x{off:X}'))
                return
            ch = Chunk(cid, off, size, bytes(buf[off + 8:off + 12]))
            _children(buf, ch, off + 12, data_end, probs, depth + 1)
        else:
            ch = Chunk(cid, off, size)
        parent.children.append(ch)
        off = data_end
        if size & 1:
            if off >= end:
                probs.append((FAIL, f'{ch.label} has odd size {size} but no pad byte before the end of {parent.label}'))
                return
            ch.pad = buf[off]
            if ch.pad:
                probs.append((FAIL, f'pad byte after {ch.label} is 0x{ch.pad:02X}, not 0'))
            off += 1


def serialize(root, buf):
    """Rebuild the file from the tree alone: ids and list types from the tree, every size field
    recomputed from what actually gets written, pad bytes written as 0, leaf payloads copied from buf."""
    out = bytearray()
    mv = memoryview(buf)

    def emit(ch):
        start = len(out)
        out.extend(ch.cid)
        out.extend(b'\0\0\0\0')
        if ch.children is not None:
            out.extend(ch.form)
            for c in ch.children:
                emit(c)
        else:
            out.extend(mv[ch.data_off:ch.data_off + ch.size])
        size = len(out) - start - 8
        struct.pack_into('<I', out, start + 4, size)
        if size & 1:
            out.append(0)

    try:
        emit(root)
    finally:
        mv.release()          # emit() is a closure that refers to itself: free the view now or an mmap can't close
    return out


def roundtrip_problems(buf):
    """Parse, rebuild from the tree, compare byte for byte. parse_riff alone already fails every
    file this would, without touching the audio; this is the belt-and-braces version and costs a
    full read."""
    root, probs = parse_riff(buf)
    if root is None:
        return probs
    rebuilt = serialize(root, buf)
    with memoryview(rebuilt) as a, memoryview(buf) as b:     # bytes, bytearray and mmap alike
        if a != b:
            n = min(len(a), len(b))
            lo, hi = 0, n
            while hi - lo > 4096:                              # first difference by bisection
                mid = (lo + hi) // 2
                if a[lo:mid] != b[lo:mid]:
                    hi = mid
                else:
                    lo = mid
            i = next((k for k in range(lo, hi) if a[k] != b[k]), hi)
            probs.append((FAIL, f'chunk tree does not rebuild byte for byte (first difference at 0x{i:X}; '
                                f'rebuilt {len(rebuilt):,} bytes, file {len(buf):,})'))
    return probs


# ---------------------------------------------------------------- FMOD metadata in LIST PROJ

def lcnt_problems(buf, root):
    probs = []
    for _, c in root.walk():
        if c.children and c.children[0].cid == b'LCNT':
            l0 = c.children[0]
            if l0.size != 4:
                probs.append((FAIL, f'LCNT in {c.label} has size {l0.size}, expected 4'))
                continue
            n = _u32(buf, l0.data_off)
            if n != len(c.children) - 1:
                probs.append((FAIL, f'LCNT in {c.label} says {n} entries, the list holds {len(c.children) - 1}'))
    return probs


def hash_problems(buf, root):
    probs = []
    for _, h in root.walk():
        if h.cid != b'HASH':
            continue
        if h.size < 2:
            probs.append((FAIL, f'HASH chunk @0x{h.off:X} is {h.size} bytes; stock has 2 or 4 + 20 per entry'))
            continue
        code = struct.unpack_from('<H', buf, h.data_off)[0]
        n = code >> 1
        if not code & 1:
            probs.append((FAIL, f'HASH count field 0x{code:04X} lacks the low bit (stock writes 2n+1)'))
        elif n == 0 and h.size != 2:
            probs.append((FAIL, f'HASH with no entries should be 2 bytes, is {h.size}'))
        elif n:
            es = struct.unpack_from('<H', buf, h.data_off + 2)[0] if h.size >= 4 else None
            if es is None:
                probs.append((FAIL, f'HASH says {n} entries but is only {h.size} bytes (stock: 4 + 20 per entry)'))
            elif es != 20 or h.size != 4 + 20 * n:
                probs.append((FAIL, f'HASH says {n} entries of {es} bytes but holds {h.size - 4} payload bytes '
                                    f'(stock: 20 per entry)'))
    return probs


def sndh_entries(buf, root):
    """(entries [(fsb_offset, fsb_size)], problems)."""
    probs = []
    projs = root.find(b'LIST', b'PROJ')
    sndhs = [c for p in projs for c in p.children if c.cid == b'SNDH']
    if not sndhs:
        return [], [(FAIL, 'no SNDH chunk in LIST PROJ')]
    if len(sndhs) > 1:
        probs.append((FAIL, f'{len(sndhs)} SNDH chunks'))
    h = sndhs[0]
    if h.size == 0:
        return [], probs
    if h.size < 4:
        return [], probs + [(FAIL, f'SNDH size {h.size} is too small')]
    code, esize = struct.unpack_from('<HH', buf, h.data_off)
    count = code >> 1
    if not code & 1:
        probs.append((FAIL, f'SNDH count field 0x{code:04X} lacks the low bit (stock writes 2n+1)'))
    if esize != 8:
        return [], probs + [(FAIL, f'SNDH entry size {esize}, expected 8')]
    if 4 + count * 8 != h.size:
        probs.append((FAIL, f'SNDH says {count} entr(ies) of 8 bytes but holds {h.size - 4} payload bytes'))
        count = max(0, (h.size - 4) // 8)
    if count > 1:
        probs.append((WARN, f'SNDH lists {count} FSB5 blocks; every stock bank has 0 or 1'))
    return [struct.unpack_from('<II', buf, h.data_off + 4 + 8 * i) for i in range(count)], probs


def sample_index(buf, root):
    """The assets bank's own sample table: ('wav' | 'stbl' | None, keys, indices, problems).
    keys are the WAV GUIDs (16 B) or STBL hashes (8 B); indices are FSB5 subsound numbers."""
    probs = []
    projs = root.find(b'LIST', b'PROJ')
    if not projs:
        return None, [], [], probs
    wavs = [c for _, c in projs[0].walk() if c.cid == b'WAV ']
    stbls = [c for c in projs[0].children if c.cid == b'STBL']
    stbl = stbls[0] if stbls else None
    if wavs and stbl is not None and stbl.size:
        probs.append((WARN, 'bank has both WAV entries and an STBL table; stock banks use one or the other'))
    if wavs:
        keys, idx = [], []
        for w in wavs:
            if w.size != 30:
                probs.append((FAIL, f"WAV chunk @0x{w.off:X} is {w.size} bytes; stock WAV chunks are 30"))
                return 'wav', [], [], probs
            keys.append(bytes(buf[w.data_off:w.data_off + 16]))
            idx.append(_u32(buf, w.data_off + 22))
        return 'wav', keys, idx, probs
    if stbl is not None and stbl.size:
        d = bytes(buf[stbl.data_off:stbl.data_off + stbl.size])
        try:
            h1, h2, n = struct.unpack_from('<IIH', d, 0)
            q = 10 + 8 * n
            keys = [d[10 + 8 * i:18 + 8 * i] for i in range(n)]
            n2 = struct.unpack_from('<H', d, q)[0]
            q += 2
            idx = [int.from_bytes(d[q + 3 * i:q + 3 * i + 3], 'little') for i in range(n2)]
            q += 3 * n2
            tail = d[q:]
        except struct.error:
            return 'stbl', [], [], probs + [(FAIL, f'STBL ({stbl.size} B) is too short for its own counts')]
        if (h1, h2) != (1, 0) or n2 != n or tail != b'\x04\x00\x00\x00' or len(d) != q + 4:
            probs.append((FAIL, f'STBL layout differs from every stock table (head {h1},{h2}, counts {n}/{n2}, '
                                f'tail {tail.hex() or "-"}, {stbl.size} B)'))
        hv = [int.from_bytes(k, 'little') for k in keys]
        if hv != sorted(hv):
            probs.append((FAIL, 'STBL hashes are not in ascending order (all stock tables are sorted)'))
        return 'stbl', keys, idx, probs
    return None, [], [], probs


# ---------------------------------------------------------------- FSB5

class Fsb5:
    __slots__ = ('off', 'version', 'num_samples', 'sh_size', 'nt_size', 'data_size', 'mode', 'header_size',
                 'total', 'samples', 'names', 'flags', 'hash', 'sh_used')

    @property
    def codec(self):
        return CODECS.get(self.mode, f'codec {self.mode}')

    @property
    def data_off(self):
        return self.off + self.header_size + self.sh_size + self.nt_size


def parse_fsb5(buf, off, avail):
    """FSB5 at off with avail bytes. Fails on: no magic, version not 0/1, header + sample headers +
    names + data > avail, a sample-header chain that leaves its block or is followed by non-zero
    bytes, name offsets outside the name table or names without NUL, data offsets that do not start
    at 0, do not rise, or start past the data block."""
    probs = []
    if avail < 0x3C or bytes(buf[off:off + 4]) != b'FSB5':
        return None, [(FAIL, f"no 'FSB5' header at 0x{off:X}")]
    f = Fsb5()
    f.off = off
    f.version, f.num_samples, f.sh_size, f.nt_size, f.data_size, f.mode = struct.unpack_from('<6I', buf, off + 4)
    if f.version not in (0, 1):
        return None, [(FAIL, f'FSB5 version {f.version} unknown (0 or 1)')]
    f.header_size = 0x3C if f.version == 1 else 0x40
    f.flags = _u32(buf, off + 0x1C)
    f.hash = bytes(buf[off + f.header_size - 16:off + f.header_size])
    f.total = f.header_size + f.sh_size + f.nt_size + f.data_size
    f.samples, f.names, f.sh_used = [], None, None
    if f.total > avail:
        return f, [(FAIL, f'FSB5 at 0x{off:X} needs {f.total:,} bytes (header {f.header_size} + sample headers '
                          f'{f.sh_size:,} + names {f.nt_size:,} + data {f.data_size:,}), only {avail:,} available')]
    p = off + f.header_size
    shend = p + f.sh_size
    for i in range(f.num_samples):
        if p + 8 > shend:
            return f, probs + [(FAIL, f'FSB5 sample header {i} of {f.num_samples} starts past the sample-header block')]
        raw = struct.unpack_from('<Q', buf, p)[0]
        s = {'raw': raw, 'rate_idx': (raw >> 1) & 0xF, 'rate': RATES.get((raw >> 1) & 0xF),
             'channels': CHANNELS[(raw >> 5) & 3], 'data_off': ((raw >> 7) & 0x7FFFFFF) << 5,
             'frames': (raw >> 34) & 0x3FFFFFFF, 'chunks': [], 'layers': 1}
        p += 8
        more = raw & 1
        while more:
            if p + 4 > shend:
                return f, probs + [(FAIL, f'FSB5 sample {i}: extra chunk header runs past the sample-header block')]
            c = _u32(buf, p)
            more = c & 1
            csize = (c >> 1) & 0xFFFFFF
            ctype = (c >> 25) & 0x7F
            if p + 4 + csize > shend:
                return f, probs + [(FAIL, f'FSB5 sample {i}: extra chunk type {ctype} ({csize} B) runs past the '
                                          f'sample-header block')]
            s['chunks'].append((ctype, p + 4, csize))
            if ctype == 1 and csize >= 1:
                s['channels'] = buf[p + 4]
            elif ctype == 2 and csize >= 4:
                s['rate'] = _u32(buf, p + 4)
            elif ctype == 14 and csize == 4:
                s['layers'] = _u32(buf, p + 4)
            p += 4 + csize
        f.samples.append(s)
    f.sh_used = p - off - f.header_size
    if p < shend and bytes(buf[p:shend]).strip(b'\0'):
        probs.append((FAIL, f'FSB5 sample headers use {f.sh_used:,} of {f.sh_size:,} bytes and the rest is not '
                            f'zero padding'))
    if f.nt_size:
        nt = off + f.header_size + f.sh_size
        if f.nt_size < 4 * f.num_samples:
            probs.append((FAIL, f'FSB5 name table ({f.nt_size} B) too small for {f.num_samples} offsets'))
        else:
            table = bytes(buf[nt:nt + f.nt_size])
            names = []
            for i in range(f.num_samples):
                o = struct.unpack_from('<I', table, 4 * i)[0]
                z = table.find(b'\0', o) if 4 * f.num_samples <= o < f.nt_size else -1
                if z < 0:
                    probs.append((FAIL, f'FSB5 name {i}: offset {o} is outside the name table ({f.nt_size} B) '
                                        f'or the name has no NUL'))
                    break
                names.append(table[o:z].decode('latin1'))
            else:
                f.names = names
    offs = [s['data_off'] for s in f.samples]
    if offs:
        if offs[0] != 0:
            probs.append((FAIL, f'FSB5 first sample data offset is {offs[0]}, not 0'))
        bad = next((i for i in range(1, len(offs)) if offs[i] <= offs[i - 1]), None)
        if bad is not None:
            probs.append((FAIL, f'FSB5 sample data offsets do not rise (sample {bad}: {offs[bad]} after '
                                f'{offs[bad - 1]})'))
        if offs[-1] >= max(f.data_size, 1):
            probs.append((FAIL, f'FSB5 last sample starts at data offset {offs[-1]:,}, past the data '
                                f'({f.data_size:,} B)'))
    return f, probs


def fsb5_content_problems(f):
    """Per-sample sanity on a parsed FSB5 (no audio is read)."""
    probs = []
    if f.mode not in CODECS:
        return [(FAIL, f'FSB5 codec {f.mode} is not an FMOD codec')]
    if f.mode not in SEEN_CODECS:
        probs.append((WARN, f'FSB5 codec {f.codec}: no stock or tested mod bank uses it'))
    elif f.mode == 16:
        probs.append((INFO, 'FSB5 codec FADPCM: no stock bank uses it (third-party banks do)'))
    if f.version != 1:
        probs.append((WARN, f'FSB5 version {f.version}; every stock and mod bank is version 1'))
    norate = [i for i, s in enumerate(f.samples) if s['rate'] is None]
    if norate:
        probs.append((WARN, f'FSB5: {len(norate)} sample(s) use an undefined rate index '
                            f'{f.samples[norate[0]]["rate_idx"]} with no rate chunk (stock: always index 9, 48 kHz)'))
    ends = [s['data_off'] for s in f.samples[1:]] + [f.data_size]
    short, nopad, novorb = [], 0, []
    for i, s in enumerate(f.samples):
        span = ends[i] - s['data_off']
        ch = s['channels'] * s['layers']
        if f.mode in PCM_BYTES:
            need = s['frames'] * ch * PCM_BYTES[f.mode]
            if span < need:
                short.append((i, span, need))
            elif span != -(-((s['frames'] + 16) * ch * PCM_BYTES[f.mode]) // 32) * 32:
                nopad += 1
        elif f.mode == 16:
            need = -(-s['frames'] // 256) * 0x8C * ch
            if span < need:
                short.append((i, span, need))
        elif f.mode == 15 and not any(t == 11 for t, _, _ in s['chunks']):
            novorb.append(i)
    if short:
        i, span, need = short[0]
        probs.append((FAIL, f'FSB5: {len(short)} sample(s) have less data than their frame count needs '
                            f'(sample {i}: {span:,} B, needs {need:,})'))
    if novorb:
        probs.append((FAIL, f'FSB5: {len(novorb)} Vorbis sample(s) lack extra chunk 11 (setup CRC + seek table), '
                            f'which every stock Vorbis sample has (first: sample {novorb[0]})'))
    style = []
    if (f.header_size + f.sh_size + f.nt_size) % 32:
        style.append('sample data not 32-byte aligned')
    if nopad:
        style.append(f'PCM without the 16 spare frames stock adds ({nopad} sample(s))')
    if f.nt_size:
        style.append('has a name table')
    rates = sorted({s['rate'] for s in f.samples if s['rate'] not in (48000, None)})
    if rates:
        style.append('rate ' + '/'.join(str(r) for r in rates) + ' Hz (stock is 48000)')
    if style:
        probs.append((INFO, 'FSB5 differs from stock style (all seen working in game or in third-party banks): '
                            + '; '.join(style)))
    return probs


# ---------------------------------------------------------------- whole bank

def bank_info(buf):
    """Parse one bank: (info, problems). info: root, fmt, bnki, sndh, snd, fsbs, index (kind, keys, idx)."""
    root, probs = parse_riff(buf)
    info = {'root': root, 'fmt': None, 'bnki': None, 'sndh': [], 'snd': [], 'fsbs': [], 'index': (None, [], [])}
    if root is None:
        return info, probs
    top = root.children
    fmts = root.find(b'FMT ')
    if len(fmts) != 1 or fmts[0].size != 8:
        found = f'one of {fmts[0].size} bytes' if len(fmts) == 1 else len(fmts)
        probs.append((FAIL, f"expected one 8-byte 'FMT ' chunk at the top level, found {found}"))
    else:
        info['fmt'] = struct.unpack_from('<II', buf, fmts[0].data_off)
    projs = root.find(b'LIST', b'PROJ')
    if len(projs) != 1:
        return info, probs + [(FAIL, f"expected one 'LIST PROJ' at the top level, found {len(projs)}")]
    order = [c.cid + (c.form or b'') for c in top]
    if order not in ([b'FMT ', b'LISTPROJ'], [b'FMT ', b'LISTPROJ', b'SND ']):
        probs.append((WARN, 'top-level chunks are ' + ', '.join(c.label for c in top) +
                            "; stock is 'FMT ', 'LIST PROJ' and, in sample banks, 'SND ' last"))
    bnki = projs[0].find(b'BNKI')
    if bnki:
        info['bnki'] = bytes(buf[bnki[0].data_off:bnki[0].data_off + bnki[0].size])
    probs += lcnt_problems(buf, root)
    probs += hash_problems(buf, root)
    snds = root.find(b'SND ')
    info['snd'] = snds
    ents, p = sndh_entries(buf, root)
    probs += p
    info['sndh'] = ents
    if len(ents) != len(snds):
        probs.append((FAIL, f"SNDH lists {len(ents)} FSB5 block(s) but the bank has {len(snds)} 'SND ' chunk(s)"))
    for i, (foff, fsize) in enumerate(ents):
        tag = f'SNDH entry {i}: ' if len(ents) > 1 else ''
        host = next((s for s in snds if s.data_off <= foff < s.end), None)
        if host is None:
            probs.append((FAIL, f"{tag}SNDH points at 0x{foff:X}, which is not inside a 'SND ' chunk"))
            continue
        if foff % 32:
            probs.append((WARN, f'{tag}FSB5 at 0x{foff:X} is not on a 32-byte boundary (every stock and mod bank is)'))
        if bytes(buf[host.data_off:foff]).strip(b'\0'):
            probs.append((WARN, f"{tag}bytes between the 'SND ' header and the FSB5 are not zero"))
        f, p = parse_fsb5(buf, foff, host.end - foff)
        probs += [(lvl, tag + m) for lvl, m in p]
        if f is None:
            continue
        info['fsbs'].append(f)
        probs += [(lvl, tag + m) for lvl, m in fsb5_content_problems(f)]
        if f.total != fsize:
            probs.append((FAIL, f'{tag}SNDH says the FSB5 is {fsize:,} bytes; its header adds up to {f.total:,} '
                                f'(header {f.header_size} + sample headers {f.sh_size:,} + names {f.nt_size:,} + '
                                f'data {f.data_size:,})'))
        tail = host.end - (foff + f.total)
        if tail > 0:
            nz = bytes(buf[foff + f.total:host.end]).strip(b'\0')
            probs.append((WARN, f"{tag}{tail:,} {'non-zero ' if nz else ''}byte(s) after the FSB5 inside 'SND ' "
                                f"(stock: the FSB5 ends exactly at the end of 'SND ')"))
    kind, keys, idx, p = sample_index(buf, root)
    probs += p
    info['index'] = (kind, keys, idx)
    ns = sum(f.num_samples for f in info['fsbs'])
    if info['fsbs'] or kind:
        if len(keys) != ns:
            probs.append((FAIL, f"the bank's sample table ({kind or 'none'}) lists {len(keys)} waveform(s) but the "
                                f'FSB5 holds {ns} sample(s)'))
        elif sorted(idx) != list(range(len(idx))):
            probs.append((FAIL, f'sample table ({kind}) indices are not 0..{len(idx) - 1} once each'))
    return info, probs


def _pre_fsb_region(info, buf):
    """End of the metadata region compared with stock: the first FSB5 offset, or EOF for no samples."""
    return info['sndh'][0][0] if info['sndh'] else len(buf)


def _size_fields(info):
    """Byte offsets of the size fields a sample swap legitimately changes: RIFF size, SNDH FSB5 sizes,
    'SND ' size."""
    root = info['root']
    allowed = set(range(4, 8))
    for _, c in root.walk():
        if c.cid == b'SNDH' and c.size >= 12:
            for i in range((c.size - 4) // 8):
                allowed.update(range(c.data_off + 8 + 8 * i, c.data_off + 12 + 8 * i))
        if c.cid == b'SND ':
            allowed.update(range(c.off + 4, c.off + 8))
    return allowed


def compare_with_stock(buf, stock_buf, info=None, sinfo=None, has_meta_sibling=False):
    """A replacement bank vs the stock bank of the same name. A clean sample swap (the way my
    menu-music banks are built) keeps every metadata byte before the FSB5; only the RIFF size, the
    SNDH FSB5 size and the 'SND ' size change."""
    probs = []
    if info is None:
        info, _ = bank_info(buf)
    if sinfo is None:
        sinfo, _ = bank_info(stock_buf)
    if info['root'] is None or sinfo['root'] is None:
        return probs
    if info['fmt'] != sinfo['fmt']:
        probs.append((WARN, f'FMT (bank format version) {info["fmt"]} differs from the stock bank {sinfo["fmt"]}'))
    if info['bnki'] != sinfo['bnki']:
        probs.append((WARN, 'BNKI (bank GUID) differs from the stock bank; FMOD tells banks apart by it'))
    if len(buf) == len(stock_buf):
        with memoryview(buf) as a, memoryview(stock_buf) as b:
            same = a == b
        if same:
            return probs + [(INFO, 'identical to the stock bank')]
    if not (sinfo['fsbs'] or sinfo['index'][0]):
        return probs          # metadata bank: its events are the mod's content, nothing more to compare
    a_end, b_end = _pre_fsb_region(info, buf), _pre_fsb_region(sinfo, stock_buf)
    if a_end == b_end:
        allowed = _size_fields(info) | _size_fields(sinfo)
        a, b = bytes(buf[:a_end]), bytes(stock_buf[:b_end])
        short = min(len(a), len(b))      # a bank cut off before its FSB5 is shorter than that: missing bytes differ
        diff = [i for i in range(a_end) if (i >= short or a[i] != b[i]) and i not in allowed]
        if not diff:
            return probs      # only the RIFF / SNDH / 'SND ' size fields differ: a clean sample swap
        what = f'{len(diff)} metadata byte(s) before the FSB5 differ from stock (first at 0x{diff[0]:X})'
    else:
        what = f'metadata before the FSB5 is {a_end:,} bytes, stock {b_end:,}'
    ka, kb = info['index'], sinfo['index']
    if has_meta_sibling:
        return probs + [(INFO, what + '; the matching metadata bank ships alongside')]
    if ka[0] != kb[0]:
        return probs + [(WARN, what + f'; sample table is {ka[0] or "missing"}, stock uses {kb[0]}')]
    missing = set(kb[1]) - set(ka[1])
    if missing:
        return probs + [(WARN, what + f'; {len(missing)} of {len(kb[1])} stock waveform IDs are missing, and the '
                                      f'stock metadata bank still asks for them')]
    return probs + [(INFO, what + f'; keeps all {len(kb[1])} stock waveform IDs ({len(ka[1]) - len(kb[1])} added)')]


def pair_problems(assets_buf, meta_buf, assets_info=None):
    """X.assets.bank next to X.bank (a mod that ships both). With a WAV table, every WAV GUID of the
    assets bank shows up somewhere in the metadata bank, in every stock pair. STBL hashes never show
    up in the metadata bank, stock or not, so there's nothing to link for those pairs."""
    ia = assets_info if assets_info is not None else bank_info(assets_buf)[0]
    if ia['root'] is None or ia['index'][0] != 'wav':
        return []
    meta = bytes(meta_buf)
    missing = [k for k in ia['index'][1] if k not in meta]
    if missing:
        return [(WARN, f'{len(missing)} of {len(ia["index"][1])} WAV GUIDs of the assets bank do not appear in the '
                       f'metadata bank next to it (every stock pair has all of them)')]
    return []


def check_bank_bytes(buf, stock=None, roundtrip=False, meta=None, assets=None):
    """All checks on one bank's bytes. stock: bytes of the stock bank it replaces. meta / assets:
    bytes of the sibling metadata / assets bank when the mod ships the pair."""
    if len(buf) == 0:
        if stock is not None and len(stock):
            return [(FAIL, 'empty file would replace a non-empty stock bank')]
        if stock is not None:
            return [(INFO, 'empty bank, like the stock file (the game ships 1,048 empty language placeholders)')]
        return [(WARN, 'empty bank (the game ships 1,048 empty language placeholders, but this one holds nothing)')]
    info, probs = bank_info(buf)
    if info['root'] is None:
        return probs
    if info['fmt'] is not None and info['fmt'] != STOCK_FMT:
        probs.append((WARN, f'FMT {info["fmt"]}; every stock bank is {STOCK_FMT} (built with another FMOD version?)'))
    if roundtrip:
        probs += [p for p in roundtrip_problems(buf) if p not in probs]
    if stock is not None and len(stock):
        probs += compare_with_stock(buf, stock, info, has_meta_sibling=meta is not None)
    if meta is not None:
        probs += pair_problems(buf, meta, info)
    if assets is not None and len(assets):
        probs += pair_problems(assets, buf)
    for f in info['fsbs']:
        s0 = f.samples[0] if f.samples else None
        if s0 is not None:
            secs = sum(s['frames'] / (s['rate'] or 48000) for s in f.samples)
            probs.append((INFO, f'FSB5: {f.codec}, {f.num_samples} sample(s), {s0["rate"]} Hz, {s0["channels"]} ch'
                                f'{"" if f.num_samples == 1 else " (first)"}, {secs:.1f} s in total'))
    return probs


def _open(path):
    """Read-only bytes-like view of a file (mmap unless empty) and a close callback."""
    fh = open(path, 'rb')
    try:
        if os.fstat(fh.fileno()).st_size == 0:
            fh.close()
            return b'', lambda: None
        mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
    except Exception:
        fh.close()
        raise

    def close():
        mm.close()
        fh.close()
    return mm, close


def _sibling(path):
    """(kind, path) of the other half of an X.bank / X.assets.bank pair in the same folder, if present."""
    d, n = os.path.split(path)
    low = n.lower()
    if low.endswith('.assets.bank'):
        p = os.path.join(d, n[:-len('.assets.bank')] + '.bank')
        return ('meta', p) if os.path.isfile(p) else (None, None)
    if low.endswith('.bank') and not low.endswith('.strings.bank'):
        p = os.path.join(d, n[:-len('.bank')] + '.assets.bank')
        return ('assets', p) if os.path.isfile(p) else (None, None)
    return None, None


def check_bank(path, stock_path=None, roundtrip=False, sibling=True):
    """Check one .bank file. stock_path: the stock file it replaces (compared when it exists).
    sibling: also check the X.bank / X.assets.bank pair when both sit in the same folder.
    roundtrip: also rebuild the whole file and compare (full read; the default structural walk
    finds the same problems)."""
    if not os.path.isfile(path):
        return [(FAIL, f'{path}: not a file')]
    closers = []
    try:
        buf, c = _open(path)
        closers.append(c)
        stock = None
        if stock_path and os.path.isfile(stock_path):
            stock, c = _open(stock_path)
            closers.append(c)
        meta = assets = None
        if sibling:
            kind, sp = _sibling(path)
            if kind and os.path.getsize(sp) > 0:
                other, c = _open(sp)
                closers.append(c)
                if kind == 'meta':
                    meta = other
                else:
                    assets = other
        return check_bank_bytes(buf, stock, roundtrip, meta, assets)
    except OSError as e:
        return [(FAIL, f'{path}: cannot read ({e})')]
    finally:
        for c in reversed(closers):
            c()


def bank_guid(path):
    """The 16-byte BNKI GUID of a bank file, or None (empty or not a bank). Cheap: reads the header."""
    try:
        buf, close = _open(path)
    except OSError:
        return None
    try:
        root, _ = parse_riff(buf) if len(buf) else (None, None)
        if root is None:
            return None
        projs = root.find(b'LIST', b'PROJ')
        b = projs[0].find(b'BNKI') if projs else []
        return bytes(buf[b[0].data_off:b[0].data_off + 16]) if b and b[0].size >= 16 else None
    finally:
        close()


def guid_problems(path, stock_guids):
    """stock_guids: {guid: stock file name}, built with bank_guid over media/audio/fmodbanks.
    Every stock bank has a GUID of its own. A replacement keeps its namesake's GUID; a brand-new bank
    needs one no stock bank uses, because FMOD won't load two banks with the same GUID."""
    g = bank_guid(path)
    owner = stock_guids.get(g) if g else None
    name = os.path.basename(path)
    if owner and owner.lower() != name.lower():
        return [(WARN, f'BNKI GUID is the same as stock bank {owner}; FMOD will not load two banks with one GUID')]
    return []


if __name__ == '__main__':
    import sys
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        raise SystemExit('python -I tools/fh6check/banks.py <file.bank> [stock.bank] [--roundtrip]')
    for lvl, msg in check_bank(args[0], args[1] if len(args) > 1 else None, '--roundtrip' in sys.argv):
        print(f'{lvl:4s} {msg}')
