"""Bink videos (.bk2): does the file hold together the way the game's own videos do?

The rules follow FFmpeg's Bink demuxer (libavformat/bink.c, read_header and read_packet), tightened to
what the game's own videos actually look like. Every stock .bk2 passes all of them.

    check_bink(data, stock_data=None) -> [(level, message), ...]     level: 'fail' | 'warn' | 'info'
    bink_info(data) -> dict of header fields, or None when it isn't a Bink file
    summary(info) -> one line: KB2n 1920x1080, 3 frames, 30.00 fps, no audio

data / stock_data: bytes-like, or a path. A path gets read in bits: the header, the frame index and, for
files with audio, 8 bytes per audio packet. A 630 MB 4K video without audio costs about 30 KB of reads.

File layout (little-endian u32 unless noted):
  +0   'KB2' + revision byte (Bink 1: 'BIK' + revision). The game ships KB2j and KB2n.
  +4   file size - 8
  +8   frame count
  +12  largest frame size in bytes (stock videos store exactly the biggest frame)
  +16  frame count again
  +20  width        +24 height
  +28  fps numerator  +32 fps denominator
  +36  video flags (0x100000 = alpha plane: the see-through overlays have it, i.e. sign language, stamps,
       wristbands, festival/discover intros and outros, Stars_Particles)
  +40  audio track count
  +44  one extra u32 for KB2 revisions i/j/k/n and BIK k. FFmpeg 9.0.2 only skips it for KB2 i/j/k and
       BIK k: it doesn't know KB2n at all, so its probe ignores those files and a forced -f bink reads the
       extra u32 as frame 0 ("invalid frame index table"). Every video in my mods is KB2n, so ffprobe is
       no help with them and this does the checking instead.
  then per track a u32 max decoded size; per track u16 sample rate + u16 flags; per track a u32 id
  then the frame index: frames + 1 u32 offsets, low bit = keyframe; the extra last entry is the file size
  each frame: per audio track a u32 packet size + packet (u32 decoded bytes, then data), then video data

Holding a video up against its stock copy only ever gives notes. Every video I ship differs from stock
somewhere (size, frame rate, length, audio or alpha), and that's fine: a Process Monitor capture shows
the game opening my 1080x1080 60 fps KB2n loading spinner over the 200x200 30 fps KB2j stock one, and
streaming a 3840x1600 KB2n start screen in place of the 16:9 stock one.
"""
import os
import struct
import sys

FAIL, WARN, INFO = 'fail', 'warn', 'info'

GAME_REVISIONS = ('KB2j', 'KB2n')            # what the game itself ships
_EXTRA = {b'KB2': set('ijkn'), b'BIK': set('k')}       # extra u32 after the track count
_NO_EXTRA = {b'KB2': set('adfgh'), b'BIK': set('bfghi')}  # FFmpeg's other known revisions
MAX_FRAMES = 1000000                         # FFmpeg read_header
MAX_TRACKS = 256                             # FFmpeg BINK_MAX_AUDIO_TRACKS
MAX_W, MAX_H = 7680, 4800                    # FFmpeg probe limits
ALPHA = 0x100000                             # RAD's alpha-plane video flag
AUD_16BIT, AUD_STEREO, AUD_DCT = 0x4000, 0x2000, 0x1000   # FFmpeg BinkAudFlags
WALK_BUDGET = 2000000                        # frames x tracks; stock videos top out around 2000 x 8


class _Src:
    """Random access over bytes or a file, without loading a whole file."""

    def __init__(self, data):
        self.f = None
        if isinstance(data, (bytes, bytearray, memoryview)):
            self.buf = memoryview(data).cast('B')
            self.size = len(self.buf)
        else:
            self.f = open(os.fspath(data), 'rb')
            self.size = os.fstat(self.f.fileno()).st_size

    def read(self, off, n):
        if n <= 0 or off >= self.size:
            return b''
        if self.f is None:
            return bytes(self.buf[off:off + n])
        self.f.seek(off)
        return self.f.read(n)

    def close(self):
        if self.f is not None:
            self.f.close()


def _u32(b, o=0):
    return struct.unpack_from('<I', b, o)[0]


def _fps(i):
    return i['fps_num'] / i['fps_den'] if i['fps_den'] else 0.0


def _parse(src, walk=True):
    """-> (info or None, problems)."""
    P = []
    size = src.size
    head = src.read(0, 44)
    if len(head) < 44:
        return None, [(FAIL, 'only %d bytes: too short for a Bink header (44 bytes minimum)' % size)]
    magic, rev = head[:3], chr(head[3])
    if magic not in (b'KB2', b'BIK'):
        return None, [(FAIL, 'not a Bink video: starts with %r, expected KB2' % head[:4])]
    sig = magic.decode('ascii') + rev
    (size_m8, frames, largest, frames2, w, h, fnum, fden, vflags, ntr) = struct.unpack_from('<10I', head, 4)
    info = dict(sig=sig, bink=2 if magic == b'KB2' else 1, revision=rev, size=size, frames=frames,
                frames2=frames2, largest=largest, width=w, height=h, fps_num=fnum, fps_den=fden,
                flags=vflags, alpha=bool(vflags & ALPHA), tracks=ntr, audio=[])

    known = 4 if rev in _EXTRA[magic] else 0 if rev in _NO_EXTRA[magic] else None
    if magic == b'BIK':
        P.append((FAIL, '%r is Bink 1: every stock video is Bink 2 (KB2j/KB2n); Bink 1 playback in this game is untested' % sig))
    elif sig not in GAME_REVISIONS and known is not None:
        P.append((WARN, 'revision %r: the game only ships %s, so its Bink SDK is only known to play those' % (sig, '/'.join(GAME_REVISIONS))))
    if size_m8 + 8 != size:
        P.append((FAIL, 'header says %d bytes (field at +4: %d), file is %d: truncated or padded' % (size_m8 + 8, size_m8, size)))
    if frames == 0 or frames > MAX_FRAMES:
        P.append((FAIL, 'frame count %d (must be 1..%d)' % (frames, MAX_FRAMES)))
    elif frames2 != frames:
        P.append((WARN, 'second frame count at +16 is %d, frame count is %d (equal in every stock video)' % (frames2, frames)))
    if w == 0 or h == 0:
        P.append((FAIL, 'size %dx%d' % (w, h)))
    elif w > MAX_W or h > MAX_H:
        P.append((WARN, 'size %dx%d is beyond FFmpeg\'s Bink limits (%dx%d)' % (w, h, MAX_W, MAX_H)))
    if fnum == 0 or fden == 0:
        P.append((FAIL, 'frame rate %d/%d' % (fnum, fden)))
    if largest > size:
        P.append((FAIL, 'largest-frame field %d is bigger than the file (%d)' % (largest, size)))
    if ntr > MAX_TRACKS:
        P.append((FAIL, '%d audio tracks (max %d)' % (ntr, MAX_TRACKS)))
        return info, P
    if frames == 0 or frames > MAX_FRAMES:
        return info, P

    # Where the frame index starts depends on the extra u32 after the track count.
    def fits(extra):
        at = 44 + extra + 12 * ntr
        b = src.read(at, 4)
        return len(b) == 4 and (_u32(b) & ~1) == at + 4 * (frames + 1)

    if known is not None:
        extra = known
    else:
        good = [e for e in (4, 0) if fits(e)]
        extra = good[0] if good else 4
        P.append((WARN, 'unknown revision %r (the game only ships %s): header layout guessed as %s the extra u32 after the track count'
                  % (sig, '/'.join(GAME_REVISIONS), 'with' if extra else 'without')))
    info['extra_field'] = extra == 4

    tab = 44 + extra
    idx_at = tab + 12 * ntr
    data_at = idx_at + 4 * (frames + 1)
    if data_at > size:
        P.append((FAIL, 'header, audio tables and %d-entry frame index need %d bytes, file has %d' % (frames + 1, data_at, size)))
        return info, P
    tb = src.read(tab, data_at - tab)
    maxdec = struct.unpack_from('<%dI' % ntr, tb, 0)
    rf = struct.unpack_from('<%dH' % (2 * ntr), tb, 4 * ntr)
    rates, aflags = rf[0::2], rf[1::2]
    ids = struct.unpack_from('<%dI' % ntr, tb, 8 * ntr)
    raw = struct.unpack_from('<%dI' % (frames + 1), tb, 12 * ntr)
    info['audio'] = [dict(id=ids[t], rate=rates[t], flags=aflags[t], stereo=bool(aflags[t] & AUD_STEREO),
                          max_decoded=maxdec[t]) for t in range(ntr)]
    for t in range(ntr):
        if rates[t] == 0:
            P.append((FAIL, 'audio track %d: sample rate 0' % t))
    if len(set(ids)) != ntr:
        P.append((WARN, 'duplicate audio track ids %s' % list(ids)))

    # Frame index: frames + 1 offsets, strictly increasing, from the end of the index to the file size.
    offs = [x & ~1 for x in raw]
    if offs[0] != data_at:
        other = 0 if extra else 4
        hint = ''
        if fits(other):
            hint = '; it does line up %s the extra u32 after the track count (revision byte wrong?)' % ('without' if extra else 'with')
        P.append((FAIL, 'frame index does not line up: frame 0 at %d, expected %d (right after the %d-entry index)%s'
                  % (offs[0], data_at, frames + 1, hint)))
        return info, P
    bad = next((i for i in range(frames) if offs[i + 1] <= offs[i]), None)
    if bad is not None:
        P.append((FAIL, 'frame index not strictly increasing: frame %d at %d, next entry %d' % (bad, offs[bad], offs[bad + 1])))
        return info, P
    if offs[-1] != size:
        P.append((FAIL, 'frame index ends at %d, file is %d bytes (the last entry must be the file size)' % (offs[-1], size)))
    elif raw[-1] & 1:
        P.append((WARN, 'end entry of the frame index has the keyframe bit set (clear in every stock video)'))
    if not raw[0] & 1:
        P.append((WARN, 'frame 0 is not flagged as a keyframe (flagged in every stock video)'))
    unal = [i for i, o in enumerate(offs) if o % 4]
    if unal:
        P.append((WARN, '%d frame offset(s) not 4-byte aligned, first at frame %d (aligned in every stock video)' % (len(unal), unal[0])))
    sizes = [b - a for a, b in zip(offs, offs[1:])]
    mx = max(sizes)
    if largest < mx:
        P.append((FAIL, 'largest-frame field %d is smaller than frame %d (%d bytes); stock videos store the exact maximum'
                  % (largest, sizes.index(mx), mx)))
    elif mx < largest <= size:  # bigger than the file is already a fail above
        P.append((WARN, 'largest-frame field %d, biggest frame is %d bytes (exactly equal in every stock video)' % (largest, mx)))
    info['keyframes'] = sum(x & 1 for x in raw[:-1])

    # Audio packets (FFmpeg read_packet): per track a u32 size that fits in what is left of the frame.
    if walk and ntr and offs[-1] == size:
        if frames * ntr > WALK_BUDGET:
            P.append((INFO, 'audio packets not walked (%d frames x %d tracks)' % (frames, ntr)))
            return info, P
        seen = [0] * ntr
        odd = 0
        for i in range(frames):
            pos, end = offs[i], offs[i + 1]
            for t in range(ntr):
                b = src.read(pos, 8)
                left = end - pos
                a = _u32(b) if len(b) >= 4 else None
                if a is None or left < 4 or a > left - 4:
                    P.append((FAIL, 'frame %d, audio track %d: packet size %s runs past the frame (%d bytes left)' % (i, t, a, left)))
                    return info, P
                if a >= 4 and len(b) == 8:
                    seen[t] = max(seen[t], _u32(b, 4))
                if a % 4:
                    odd += 1
                pos += 4 + a
        if odd:
            P.append((WARN, '%d audio packet(s) with a size that is not a multiple of 4 (stock packets always are)' % odd))
        for t in range(ntr):
            if maxdec[t] < seen[t]:
                P.append((FAIL, 'audio track %d: max decoded size %d is smaller than a packet that decodes to %d bytes' % (t, maxdec[t], seen[t])))
            elif maxdec[t] != seen[t]:
                P.append((WARN, 'audio track %d: max decoded size %d, biggest packet decodes to %d bytes (equal in stock videos)' % (t, maxdec[t], seen[t])))
    return info, P


def _desc_audio(i):
    if not i['tracks']:
        return 'no audio'
    a = i['audio']
    kinds = sorted({'%d Hz %s' % (x['rate'], 'stereo' if x['stereo'] else 'mono') for x in a})
    return '%d audio track(s), %s' % (i['tracks'], ', '.join(kinds))


def _compare(a, s):
    """Mod video vs its stock counterpart: notes only."""
    P = []
    if (a['width'], a['height']) != (s['width'], s['height']):
        aspect = '' if a['width'] * s['height'] == s['width'] * a['height'] else ', other aspect ratio'
        P.append((INFO, '%dx%d, stock is %dx%d%s' % (a['width'], a['height'], s['width'], s['height'], aspect)))
    if a['fps_num'] * s['fps_den'] != s['fps_num'] * a['fps_den']:
        P.append((INFO, '%.3f fps, stock is %.3f fps' % (_fps(a), _fps(s))))
    if a['frames'] != s['frames']:
        P.append((INFO, '%d frames (%.1f s), stock has %d (%.1f s)' % (
            a['frames'], a['frames'] / (_fps(a) or 1), s['frames'], s['frames'] / (_fps(s) or 1))))
    if a['tracks'] != s['tracks']:
        P.append((INFO, '%s, stock has %s' % (_desc_audio(a), _desc_audio(s))))
    else:
        for t, (x, y) in enumerate(zip(a['audio'], s['audio'])):
            if (x['rate'], x['flags'], x['id']) != (y['rate'], y['flags'], y['id']):
                P.append((INFO, 'audio track %d: id %d, %d Hz, flags 0x%x; stock id %d, %d Hz, flags 0x%x' % (
                    t, x['id'], x['rate'], x['flags'], y['id'], y['rate'], y['flags'])))
    if a['alpha'] != s['alpha']:
        if s['alpha']:
            P.append((INFO, 'no alpha plane, stock has one (video flag 0x100000): draws opaque where the stock is see-through'))
        else:
            P.append((INFO, 'has an alpha plane (video flag 0x100000), stock has none'))
    return P


def _run(data, walk):
    try:
        src = _Src(data)
    except OSError as e:
        return None, [(FAIL, 'cannot read: %s' % e)]
    try:
        return _parse(src, walk)
    finally:
        src.close()


def bink_info(data):
    """Header fields of a Bink file (dict), or None when it isn't one. Skips the audio packet walk.

    Keys: sig, bink (1 or 2), revision, size, frames, frames2, largest, width, height, fps_num, fps_den,
    flags, alpha, tracks, audio (per track: id, rate, flags, stereo, max_decoded; empty until the audio
    tables are read). extra_field shows up once the header layout is settled, keyframes once the frame
    index lines up and runs in order."""
    return _run(data, False)[0]


def check_bink(data, stock_data=None):
    """Structural problems of a .bk2 (bytes or path); with stock_data, notes on how it differs from stock."""
    info, P = _run(data, True)
    if stock_data is not None and info is not None:
        sinfo, sp = _run(stock_data, False)
        if sinfo is None or any(l == FAIL for l, _ in sp):
            P.append((WARN, 'stock counterpart is not a readable Bink file, nothing compared'))
        else:
            P += _compare(info, sinfo)
    return P


def summary(info):
    """One line like Test-ModSetup's: KB2n 1920x1080, 3 frames, 30.00 fps, no audio."""
    if not info:
        return 'not a Bink file'
    return '%s %dx%d, %d frames, %.2f fps, %s%s' % (
        info['sig'], info['width'], info['height'], info['frames'], _fps(info), _desc_audio(info),
        ', alpha' if info['alpha'] else '')


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        print('usage: python -I tools/fh6check/videos.py file.bk2 [stock.bk2]')
        sys.exit(2)
    probs = check_bink(args[0], args[1] if len(args) > 1 else None)
    print(summary(bink_info(args[0])))
    for lvl, msg in probs:
        print('%-4s %s' % (lvl.upper(), msg))
    sys.exit(1 if any(l == FAIL for l, _ in probs) else 0)
