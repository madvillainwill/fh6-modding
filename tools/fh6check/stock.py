"""Where the game's own original of any mod file lives.

Mods are laid out like Content: mods/<Mod>/mediapc/..., mods/<Mod>/media/..., plus root files
(version.dll, SplashScreen.png). Every "compare against stock" check needs the stock copy, so this finds it.

    find_stock(mod_root, rel_path)        -> (bytes | None, description)
    lookup(mod_root, rel_path)            -> StockResult: chosen StockRef (path/entry/size/crc), every
                                             candidate, status, notes. Use .stock.path to open a big
                                             stock zip yourself instead of pulling its bytes.
    check_stocklookup(mod_root, rel_path) -> [(level, message)], level 'fail' | 'warn' | 'info'
    iter_mod_files(mod_root)              -> mod-relative paths Deploy-Mod would copy (Get-ModFiles rules)
    reset()                               -> drop the cached index (zip handles, listings, records)

The rules:
  mediapc/<p>  override layer for media/. Candidates, matched case-insensitively:
                 - loose media/<p>, when the Xbox package ships it (Content/layout_*.xml), and
                 - the zip rule: media/<prefix>.zip holding entry <rest>, for every split of <p>
                   (mediapc/UI/Scenes/X.xaml -> media/UI.zip!Scenes/X.xaml).
               A whole mediapc/<X>.zip is the loose case: stock media/<X>.zip.
               The game never ships one path both loose and in an archive, or in two archives. If that
               ever changes, the result gets flagged ambiguous and the loose copy wins.
  media/<p>    direct replacement. The game copy may be a mod's installed copy, so the install records
               (<BackupRoot>/installed/*.json) decide: Replaced -> <BackupRoot>/vanilla/<p>, unless the
               game has put its own version back since (hash != DeployedSHA256, Restore-Vanilla's rule);
               Added -> the game never shipped it. No record -> the game copy, if the package ships it.
               No loose original (missing, stray or mod-added) -> the zip rule as a fallback, with a
               warning, because I haven't verified that a loose media/ file beats the archive.
  root files   same as media/<p> (SplashScreen.png -> backup; version.dll -> new).
  A file in the game folder that the package doesn't list (old hand install, leftover) is never stock.
  A 0-byte stock file in an OffDisc language chunk is a placeholder (that language isn't installed).

Read-only, always. A StockIndex caches case-insensitive directory listings, the package list, install
records, open zip handles with lower-case entry indexes, and file hashes. It never notices later changes,
so anything long-running calls reset() after a deploy, a restore or a game update.
"""
import binascii
import hashlib
import json
import os
import re
import stat
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))     # tools/fh6check
REPO = os.path.dirname(os.path.dirname(HERE))
CONFIG = os.path.join(REPO, 'fh6.config.psd1')
# Where game_path.py found the game last time. Finding it again means importing numpy and scanning the
# drives on every run, so I keep the answer in work/ (Git ignores it) and only trust it while
# forzahorizon6.exe is still there.
GAMEPATH_CACHE = os.path.join(REPO, 'work', '.gamepath_cache.json')
SKIP_NAMES = {'readme.md', 'mod.json', '.gitkeep'}   # what Get-ModFiles leaves out (its -notin ignores case)
ROOT_LAYERS = ('mediapc', 'media')


# ------------------------------------------------------------------ config / game path

def _config_value(key, default=None):
    try:
        with open(CONFIG, encoding='utf-8-sig') as f:
            m = re.search(r"^\s*%s\s*=\s*'([^']*)'" % re.escape(key), f.read(), re.M)
        return m.group(1) if m else default
    except OSError:
        return default


def _has_exe(p):
    return bool(p) and os.path.isfile(os.path.join(p, 'forzahorizon6.exe'))


def content_path():
    """Content folder (holds forzahorizon6.exe): FH6_GAME, then an explicit GamePath in the config that
    has the game, then the remembered path, else tools/game_path.py (and remember what it found)."""
    env = os.environ.get('FH6_GAME')
    if env:
        for p in (env, os.path.join(env, 'Content')):
            if _has_exe(p):
                return os.path.abspath(p)
    gp = (_config_value('GamePath', 'auto') or '').strip().strip('"')
    if gp and gp.lower() != 'auto':
        for p in (gp, os.path.join(gp, 'Content')):
            if _has_exe(p):
                return os.path.abspath(p)
    try:
        with open(GAMEPATH_CACHE, encoding='utf-8') as f:
            p = json.load(f).get('content')
        if _has_exe(p):
            return p
    except (OSError, ValueError, AttributeError, TypeError):    # missing or mangled: just look again
        pass
    tools = os.path.join(REPO, 'tools')
    if sys.path[:1] != [tools]:
        sys.path.insert(0, tools)
    import game_path  # noqa: E402  (the workspace's own game finder)
    p = game_path.content()
    try:
        os.makedirs(os.path.dirname(GAMEPATH_CACHE), exist_ok=True)
        with open(GAMEPATH_CACHE, 'w', encoding='utf-8') as f:
            json.dump({'content': p}, f)
    except OSError:
        pass
    return p


def backup_root():
    br = _config_value('BackupRoot', 'backups')
    return br if os.path.isabs(br) else os.path.join(REPO, br)


# ------------------------------------------------------------------ data types

class StockRef:
    """One stock copy. kind: 'zip-entry' | 'loose' | 'backup'. path: the real file to read (the archive
    for 'zip-entry'); entry: exact entry name; size: uncompressed size; crc: CRC32 when known without
    reading (zip entries); via: why this copy; method: zip compression (8, 0; 22 = unreadable here)."""
    __slots__ = ('kind', 'path', 'entry', 'size', 'crc', 'via', 'method')

    def __init__(self, kind, path, entry=None, size=0, crc=None, via='', method=None):
        self.kind, self.path, self.entry, self.size = kind, path, entry, size
        self.crc, self.via, self.method = crc, via, method

    def __repr__(self):
        return 'StockRef(%r, %r, entry=%r, size=%r)' % (self.kind, self.path, self.entry, self.size)


class StockResult:
    """rel: mod-relative (backslashes); target: Content-relative path Deploy-Mod writes (= rel);
    logical: media-relative path for mediapc/media files, else rel; stock: chosen StockRef or None;
    status: zip-entry | loose | backup | new | added | lost | stray | placeholder; candidates: every
    StockRef found; notes: [(level, message)]; ambiguous: candidates with different bytes;
    area: for 'new'/'placeholder', where the game keeps that kind of file, if anywhere."""
    __slots__ = ('mod_root', 'rel', 'target', 'logical', 'stock', 'status', 'candidates', 'notes', 'ambiguous', 'area')

    def __init__(self, mod_root, rel, target, logical):
        self.mod_root, self.rel, self.target, self.logical = mod_root, rel, target, logical
        self.stock, self.status, self.candidates, self.notes = None, '', [], []
        self.ambiguous, self.area = False, ''


# ------------------------------------------------------------------ the index

class _Zip:
    __slots__ = ('path', 'zf', 'by_lower', 'dups')

    def __init__(self, path):
        self.path = path
        self.zf = zipfile.ZipFile(path)
        self.by_lower = {}
        self.dups = []
        for zi in self.zf.infolist():
            if zi.is_dir():
                continue
            k = zi.filename.replace('\\', '/').lower()
            if k in self.by_lower:
                self.dups.append(zi.filename)
            else:
                self.by_lower[k] = zi


# layout_*.xml: Chunk tags (to tell the language chunks apart) and every FileGroup's folder + file name
_TAG = re.compile(r'<Chunk\b([^>]*)>|<FileGroup\s+DestinationPath="([^"]*)"[^>]*?\sInclude="([^"]*)"')


def _files_like(folder, prefix, suffix):
    """Files in folder named prefix*suffix (case-insensitive), sorted. Lighter than importing glob."""
    try:
        with os.scandir(folder) as it:
            return sorted(e.path for e in it if e.is_file() and e.name.lower().startswith(prefix)
                          and e.name.lower().endswith(suffix))
    except OSError:
        return []


_TICKS_1970 = 621355968000000000     # .NET DateTime ticks at the Unix epoch
HASHCACHE_MIN = 16 << 20             # only bother with the menu's hash cache for files this big


class StockIndex:
    def __init__(self, content=None, backups=None, use_hashcache=True):
        self.content = os.path.normpath(content or content_path())
        self.backups = os.path.normpath(backups or backup_root())
        self.vanilla = os.path.join(self.backups, 'vanilla')
        self.use_hashcache = use_hashcache
        self._dirs = {}
        self._zips = {}
        self._pkg = Ellipsis
        self._lang = set()
        self._records = None
        self._record_notes = []
        self._record_notes_said = False
        self._sha = {}
        self._crc = {}
        self._menu_hashes = None

    def close(self):
        for z in self._zips.values():
            if isinstance(z, _Zip):
                z.zf.close()
        self._zips.clear()

    # -- case-insensitive file system

    def _listdir(self, real_dir):
        key = os.path.normcase(real_dir)
        d = self._dirs.get(key)
        if d is None:
            d = {}
            try:
                with os.scandir(real_dir) as it:
                    for e in it:
                        d.setdefault(e.name.lower(), (e.name, e.is_dir()))
            except OSError:
                pass
            self._dirs[key] = d
        return d

    def resolve(self, base, parts, want_dir=False):
        """Real path of base/parts, matched case-insensitively, or None."""
        cur = base
        for i, p in enumerate(parts):
            hit = self._listdir(cur).get(p.lower())
            if not hit:
                return None
            last = i == len(parts) - 1
            if (not last and not hit[1]) or (last and hit[1] != want_dir):
                return None
            cur = os.path.join(cur, hit[0])
        return cur

    # -- the Xbox package's own file list

    def package(self):
        """Lower-case Content-relative paths the game ships (Content/layout_*.xml, as Get-PackageFiles
        reads it), or None without a layout we understand (then every file there counts as the game's)."""
        if self._pkg is Ellipsis:
            s, lang = set(), set()
            for lay in _files_like(self.content, 'layout_', '.xml'):
                try:
                    with open(lay, encoding='utf-8', errors='replace') as fh:
                        txt = fh.read()
                except OSError:
                    continue
                in_lang = False
                for m in _TAG.finditer(txt):
                    if m.group(1) is not None:
                        in_lang = 'Languages=' in m.group(1)
                        continue
                    d = m.group(2).strip('\\')
                    p = ((d + '\\' + m.group(3)) if d else m.group(3)).lower()
                    s.add(p)
                    if in_lang:
                        lang.add(p)
            self._pkg = s if len(s) >= 100 else None
            self._lang = lang if self._pkg is not None else set()
        return self._pkg

    # -- install records

    def records(self):
        """lower RelPath -> [(mod, action, deployed sha256)]"""
        if self._records is None:
            own = {}
            for f in _files_like(os.path.join(self.backups, 'installed'), '', '.json'):
                try:
                    with open(f, 'rb') as fh:
                        r = json.loads(fh.read().decode('utf-8-sig'))
                    files = r.get('Files') or []
                    if isinstance(files, dict):     # ConvertTo-Json flattens a one-item list into an object
                        files = [files]
                    for x in files:
                        own.setdefault(x['RelPath'].replace('/', '\\').lower(), []).append(
                            (r.get('ModName') or os.path.splitext(os.path.basename(f))[0],
                             x.get('Action'), (x.get('DeployedSHA256') or '').upper()))
                except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
                    self._record_notes.append(('warn', 'install record %s unreadable: %s' % (os.path.basename(f), e)))
            self._records = own
        return self._records

    # -- hashing (cached per path + size + mtime)

    def _digest(self, path, cache, fn, init):
        st = os.stat(path)
        key = (os.path.normcase(path), st.st_size, st.st_mtime_ns)
        v = cache.get(key)
        if v is None:
            v = init()
            with open(path, 'rb') as f:
                for b in iter(lambda: f.read(1 << 20), b''):
                    v = fn(v, b)
            cache[key] = v
        return v

    def sha256(self, path):
        """Upper-case SHA256 (Get-FileSha256's format). Big files first try the menu's own cache
        (<BackupRoot>/hashcache.json, Get-FileSha256Cached): its stamp is size|write ticks|creation
        ticks, so a hit means the file hasn't moved since the menu hashed it."""
        st = os.stat(path)
        key = (os.path.normcase(path), st.st_size, st.st_mtime_ns)
        h = self._sha.get(key)
        if h is None and self.use_hashcache and st.st_size >= HASHCACHE_MIN:
            h = self._menu_hash(path, st)
        if h is None:
            d = hashlib.sha256()
            with open(path, 'rb') as f:
                for b in iter(lambda: f.read(1 << 20), b''):
                    d.update(b)
            h = d.hexdigest().upper()
        self._sha[key] = h
        return h

    def _menu_hash(self, path, st):
        if self._menu_hashes is None:
            try:
                with open(os.path.join(self.backups, 'hashcache.json'), 'rb') as fh:
                    self._menu_hashes = json.loads(fh.read().decode('utf-8-sig'))
            except (OSError, ValueError):
                self._menu_hashes = {}
            if not isinstance(self._menu_hashes, dict):     # not the menu's format: hash for real
                self._menu_hashes = {}
        e = self._menu_hashes.get(os.path.abspath(path).lower())
        birth = getattr(st, 'st_birthtime_ns', None)
        if not isinstance(e, dict) or birth is None:
            return None
        stamp = '%d|%d|%d' % (st.st_size, _TICKS_1970 + st.st_mtime_ns // 100, _TICKS_1970 + birth // 100)
        return str(e.get('Hash')).upper() if e.get('Stamp') == stamp and e.get('Hash') else None

    def crc32(self, path):
        return self._digest(path, self._crc, lambda c, b: binascii.crc32(b, c), int)

    def ref_crc(self, ref):
        return ref.crc if ref.crc is not None else self.crc32(ref.path)

    # -- archives

    def zip(self, path):
        key = os.path.normcase(path)
        z = self._zips.get(key)
        if z is None:
            try:
                z = _Zip(path)
            except (OSError, zipfile.BadZipFile, ValueError) as e:
                z = e
            self._zips[key] = z
        return z

    def read(self, ref):
        if ref.kind == 'zip-entry':
            z = self.zip(ref.path)
            return z.zf.read(z.by_lower[ref.entry.replace('\\', '/').lower()])
        with open(ref.path, 'rb') as f:
            return f.read()

    # -- naming for messages

    def show(self, path):
        for base, label in ((self.content, ''), (self.backups, 'backups\\')):
            b = base.rstrip('\\') + '\\'
            if path.lower().startswith(b.lower()):
                return label + path[len(b):]
        return path

    def describe(self, ref):
        if ref is None:
            return 'none'
        if ref.kind == 'zip-entry':
            s = 'zip entry %s!%s' % (self.show(ref.path), ref.entry)
        elif ref.kind == 'backup':
            s = 'vanilla backup %s' % self.show(ref.path)
        else:
            s = 'loose %s' % self.show(ref.path)
        return s + (' (%s)' % ref.via if ref.via else '')

    # -- what the game itself ships at one Content-relative path

    def game_original(self, rel):
        """(StockRef | None, status, notes) for a Content-relative path (backslashes).
        status: loose | backup | missing | added | lost | stray"""
        parts = rel.split('\\')
        real = self.resolve(self.content, parts)
        pkg = self.package()
        shipped = None if pkg is None else rel.lower() in pkg
        owners = self.records().get(rel.lower(), [])
        notes = []
        if len(owners) > 1:
            notes.append(('warn', '%s is in %d install records (%s)' % (rel, len(owners), ', '.join(o[0] for o in owners))))
        for mod, action, sha in owners:
            # hashed only when the answer matters: a shipped path whose game copy may be the game's again
            def game_changed():
                return bool(real) and bool(sha) and self.sha256(real) != sha
            if action == 'Replaced':
                if shipped is not False and game_changed():
                    return (StockRef('loose', real, size=os.path.getsize(real),
                                     via='no longer what %s deployed: the game\'s own version again (Restore-Vanilla\'s rule); '
                                         'the backup is older' % mod), 'loose', notes)
                bk = self.resolve(self.vanilla, parts)
                if bk:
                    return StockRef('backup', bk, size=os.path.getsize(bk), via='game copy is %s\'s' % mod), 'backup', notes
                notes.append(('fail', '%s: %s\'s install record says Replaced but backups\\vanilla has no original' % (rel, mod)))
                return None, 'lost', notes
            if action == 'Added':
                if shipped and game_changed():
                    return (StockRef('loose', real, size=os.path.getsize(real),
                                     via='no longer what %s added: the game\'s own version' % mod), 'loose', notes)
                if shipped:
                    notes.append(('warn', '%s: %s\'s install record says Added, but the game ships this path; '
                                          'no original was kept' % (rel, mod)))
                    return None, 'lost', notes
                notes.append(('info', '%s: no stock original; the game does not ship it (the installed copy was added '
                                      'by %s)' % (rel, mod)))
                return None, 'added', notes
            notes.append(('warn', '%s: %s\'s install record has an unknown Action %r' % (rel, mod, action)))
        if real is None:
            return None, 'missing', notes
        if shipped is False:
            notes.append(('info', '%s is in the game folder but neither the Xbox package nor any install record lists it '
                                  '(hand install or leftover): not stock, ignored' % self.show(real)))
            return None, 'stray', notes
        return StockRef('loose', real, size=os.path.getsize(real)), 'loose', notes

    def zip_candidates(self, logical_parts):
        """Zip rule: media/<prefix>.zip holding <rest>, for every split. -> (refs, notes)"""
        refs, notes = [], []
        for k in range(1, len(logical_parts)):
            zrel = 'media\\' + '\\'.join(logical_parts[:k]) + '.zip'
            zref, zstatus, znotes = self.game_original(zrel)
            if zstatus in ('lost', 'stray') or any(lv != 'info' for lv, _ in znotes):
                notes += znotes
            if zref is None:
                continue
            if zref.size == 0:
                notes.append(('info', '%s is a 0-byte placeholder%s: its entries cannot be looked up' % (
                    self.show(zref.path), self._placeholder_why(zrel))))
                continue
            z = self.zip(zref.path)
            if isinstance(z, Exception):
                notes.append(('warn', 'cannot open %s: %s' % (self.show(zref.path), z)))
                continue
            zi = z.by_lower.get('/'.join(logical_parts[k:]).lower())
            if zi is None:
                continue
            refs.append(StockRef('zip-entry', zref.path, entry=zi.filename, size=zi.file_size, crc=zi.CRC,
                                 via=zref.via, method=zi.compress_type))
        return refs, notes

    def _placeholder_why(self, rel):
        self.package()
        return ' (OffDisc language chunk not installed on this PC)' if rel.lower() in self._lang else ''

    def area(self, logical_parts):
        """For a file with no stock copy: (level, text) on whether the game keeps anything there."""
        name = logical_parts[-1].lower()
        archives = []                                          # deepest archive first
        for k in range(len(logical_parts) - 1, 0, -1):
            zrel = 'media\\' + '\\'.join(logical_parts[:k]) + '.zip'
            zref, _, _ = self.game_original(zrel)
            if zref is None:
                continue
            if zref.size == 0:
                return ('info', 'unknown: %s is a 0-byte placeholder%s, so whether it holds %s cannot be checked' % (
                    self.show(zref.path), self._placeholder_why(zrel), '/'.join(logical_parts[k:])))
            z = self.zip(zref.path)
            if isinstance(z, Exception):
                continue
            want = '/'.join(logical_parts[k:]).lower()
            sub = want.rpartition('/')[0]
            has_sub = not sub or any(key.startswith(sub + '/') for key in z.by_lower)
            same = [zi.filename for key, zi in z.by_lower.items() if key.rsplit('/', 1)[-1] == name and key != want]
            archives.append((zref, want, sub, has_sub, same))

        def in_archive(a, extra=''):
            zref, want, sub, has_sub, same = a
            hint = ('; same file name inside it at %s' % ', '.join(same[:3])) if same else ''
            return ('warn' if same else 'info', 'new entry for %s (the archive exists, the entry %s does not%s)%s' % (
                self.show(zref.path), want, extra, hint))
        for a in archives:                                     # an archive that already has this folder
            if a[3]:
                return in_archive(a)
        cur, depth = os.path.join(self.content, 'media'), 0   # then a loose folder that exists all the way
        for p in logical_parts[:-1]:
            nxt = self.resolve(cur, [p], want_dir=True)
            if not nxt:
                break
            cur, depth = nxt, depth + 1
        if depth and depth == len(logical_parts) - 1:
            return ('info', 'new file in %s' % self.show(cur))
        if archives:                                           # an archive, but a folder it doesn't have yet
            return in_archive(archives[0], ', nor any %s/ folder' % archives[0][2])
        if depth:
            return ('warn', 'new file in %s (no %s folder under it)' % (self.show(cur), '\\'.join(logical_parts[depth:-1])))
        return ('warn', 'nothing at media\\%s: no stock archive or folder there, so the game most likely never reads '
                        'this path' % '\\'.join(logical_parts[:-1] or logical_parts))

    # -- the lookup

    def lookup(self, mod_root, rel_path):
        if os.path.isabs(rel_path):
            rel_path = os.path.relpath(rel_path, mod_root)
        parts = [p for p in rel_path.replace('/', '\\').split('\\') if p and p != '.']
        rel = '\\'.join(parts)
        layer = parts[0].lower() if len(parts) > 1 else ''
        res = StockResult(str(mod_root), rel, target=rel, logical=rel)
        cands = []
        if layer in ROOT_LAYERS:
            logical = parts[1:]
            res.logical = '\\'.join(logical)
            ref, status, notes = self.game_original('media\\' + res.logical)
            res.notes += notes
            if ref:
                cands.append(ref)
            elif status in ('added', 'lost', 'stray'):
                res.status = status
            # media/: the zip rule only when the game has no loose original there (a lost backup stays lost)
            if layer == 'mediapc' or status in ('missing', 'stray', 'added'):
                zrefs, znotes = self.zip_candidates(logical)
                res.notes += znotes
                if layer == 'media' and zrefs:
                    res.notes.append(('warn', '%s: the game ships this inside %s, not loose; whether a loose media\\ copy '
                                              'overrides the archive is unverified (mediapc\\ is the known override layer)'
                                      % (rel, self.show(zrefs[0].path))))
                cands += zrefs
        else:
            ref, status, notes = self.game_original(rel)
            res.notes += notes
            if ref:
                cands.append(ref)
            elif status in ('added', 'lost', 'stray'):
                res.status = status
        if self._record_notes and not self._record_notes_said:     # broken install records: say it once
            res.notes = self._record_notes + res.notes
            self._record_notes_said = True
        res.candidates = cands
        if not cands:
            res.status = res.status or 'new'
            if res.status == 'new':
                if layer in ROOT_LAYERS:
                    lv, res.area = self.area(parts[1:])
                    if res.area.startswith('unknown:'):
                        res.status = 'placeholder'
                        res.notes = [n for n in res.notes if 'placeholder' not in n[1]]
                    res.notes.append((lv, '%s: no stock original found; %s' % (rel, res.area)))
                elif len(parts) == 1:
                    res.area = 'game root'
                    res.notes.append(('info', '%s: no stock original (the game does not ship it)' % rel))
                elif self.resolve(self.content, parts[:1], want_dir=True):
                    res.area = 'Content\\%s' % parts[0]
                    res.notes.append(('info', '%s: no stock original (the game does not ship it)' % rel))
                else:
                    res.area = 'no %s folder in Content' % parts[0]
                    res.notes.append(('warn', '%s: Content has no %s folder, so nothing in the game reads this '
                                              '(wrong layout? mods mirror Content: media\\, mediapc\\ or root files)' % (rel, parts[0])))
            return res
        if len(cands) > 1:
            sig = {(c.size, self.ref_crc(c)) for c in cands}
            if len(sig) > 1:
                res.ambiguous = True
                res.notes.append(('warn', '%s: %d different stock copies, using the first: %s' % (rel, len(cands), '; '.join(
                    '%s [%d bytes]' % (self.describe(c), c.size) for c in _ordered(cands)))))
        res.stock = _ordered(cands)[0]
        res.status = res.stock.kind
        if res.stock.kind == 'zip-entry' and res.stock.method not in (0, 8):
            res.notes.append(('warn', '%s: the stock entry uses compression method %s, which Python\'s zipfile cannot '
                                      'decompress; compare by size/CRC only' % (rel, res.stock.method)))
        if res.stock.size == 0:
            res.notes.append(('info', '%s: the stock copy is a 0-byte placeholder%s; nothing to compare against' % (
                rel, self._placeholder_why(self.show(res.stock.path)))))
        return res


def _ordered(cands):
    """Loose/backup first (a game-shipped loose file is the more specific copy, the same way loose beats
    archive in mediapc), then deeper archives before shallower ones."""
    return sorted(cands, key=lambda c: (0, 0) if c.kind != 'zip-entry' else (1, c.entry.count('/')))


# ------------------------------------------------------------------ module-level API (one cached index)

_INDEX = None


def index():
    global _INDEX
    if _INDEX is None:
        _INDEX = StockIndex()
    return _INDEX


def reset():
    global _INDEX
    if _INDEX is not None:
        _INDEX.close()
    _INDEX = None


def lookup(mod_root, rel_path):
    return index().lookup(mod_root, rel_path)


_WHY = {'added': 'none: the game does not ship it (the installed copy was added by a mod)',
        'lost': 'none: the original was not kept (see notes)',
        'stray': 'none: only a copy the package does not list is in the game folder'}


def find_stock(mod_root, rel_path):
    """(bytes | None, source description) of the game's own original of mods/<Mod>/<rel_path>."""
    ix = index()
    r = ix.lookup(mod_root, rel_path)
    if r.stock is None:
        if r.status == 'new':
            return None, 'new: ' + r.area
        if r.status == 'placeholder':
            return None, r.area
        return None, _WHY.get(r.status, r.status)
    try:
        data = ix.read(r.stock)
    except (NotImplementedError, RuntimeError, OSError, zipfile.BadZipFile, KeyError, zlib.error, EOFError) as e:
        return None, '%s (unreadable: %s)' % (ix.describe(r.stock), e)
    return data, ix.describe(r.stock) + (' [ambiguous]' if r.ambiguous else '')


def check_stocklookup(mod_root, rel_path, compare=True):
    """[(level, message)] about this file's stock original. compare=True (size first, CRC32 only on a size
    match) also says when the mod file is byte-identical to stock: a no-op override, or, for a media\\ or
    root game copy no install record owns, possibly a hand install (then the real original is unknown)."""
    ix = index()
    r = ix.lookup(mod_root, rel_path)
    out = list(r.notes)
    if compare and r.stock is not None:
        own = os.path.join(str(mod_root), r.rel)
        try:
            same = os.path.getsize(own) == r.stock.size and ix.crc32(own) == ix.ref_crc(r.stock)
        except OSError:
            same = False
        if same:
            if r.stock.kind == 'loose' and not r.stock.via and r.rel.split('\\')[0].lower() != 'mediapc':
                out.append(('warn', '%s: byte-identical to the game copy %s, which no install record owns: either the '
                                    'mod changes nothing, or it was hand-installed and the real original is unknown'
                            % (r.rel, ix.show(r.stock.path))))
            else:
                out.append(('info', '%s: byte-identical to stock (%s): a no-op override' % (r.rel, ix.describe(r.stock))))
    return out


def iter_mod_files(mod_root):
    """Mod-relative paths (backslashes) Deploy-Mod would copy: everything except README.md, mod.json,
    .gitkeep (any case) and hidden files or anything under a hidden folder."""
    out = []
    hidden_attr = getattr(stat, 'FILE_ATTRIBUTE_HIDDEN', 2)

    def hidden(p):
        try:
            return bool(os.stat(p).st_file_attributes & hidden_attr)
        except (OSError, AttributeError):
            return False
    for root, dirs, files in os.walk(mod_root):
        dirs[:] = [d for d in dirs if not hidden(os.path.join(root, d))]
        for f in files:
            p = os.path.join(root, f)
            if f.lower() not in SKIP_NAMES and not hidden(p):
                out.append(os.path.relpath(p, mod_root))
    return sorted(out)


if __name__ == '__main__':
    # python -I tools/fh6check/stock.py <mod folder> <file in it> [...]: where each file's original lives
    if len(sys.argv) < 3:
        sys.exit('usage: stock.py <mod folder> <mod-relative file> [...]')
    mod = sys.argv[1]
    for rel in sys.argv[2:]:
        data, desc = find_stock(mod, rel)
        print('%s -> %s | %s bytes' % (rel, desc, None if data is None else len(data)))
        for lv, msg in check_stocklookup(mod, rel):
            print('  %s: %s' % (lv, msg))
