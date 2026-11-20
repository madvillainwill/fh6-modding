"""The format checks behind tools/validate.py, one module per kind of file.

run() takes the list of repo-relative files validate.py picked and sends each one to the right check:
the installer's own files (mod.json, presets, language files, scripts, tools) to config, and every file
a mod ships to the check for its type, together with the game's own original of it when there is one.
"""
import glob
import io
import os
import struct
import zipfile

LABEL = {'.zip': 'zip', '.swatchbin': 'texture', '.bk2': 'video', '.bank': 'bank', '.xaml': 'xaml',
         '.xml': 'xml', '.png': 'image', '.bmp': 'image', '.dll': 'dll'}


def _read(path):
    with open(path, 'rb') as f:
        return f.read()


def _image(inner, data, stock):
    """Launch splash images: the package only names the file, so a wrong size or format just looks broken.
    Deploy-Mod wants them the same size and kind as the originals."""
    def dims(b):
        if b[:8] == b'\x89PNG\r\n\x1a\n' and b[12:16] == b'IHDR':
            w, h = struct.unpack('>II', b[16:24])
            return 'PNG', w, h, b[24]
        if b[:2] == b'BM' and len(b) >= 30:
            w, h = struct.unpack('<ii', b[18:26])
            return 'BMP', w, abs(h), struct.unpack('<H', b[28:30])[0]
        return None
    me = dims(data)
    if not me:
        return [('fail', 'not a PNG or BMP the way its name says')]
    want = 'PNG' if inner.lower().endswith('.png') else 'BMP'
    if me[0] != want:
        return [('fail', f'a {me[0]} file named .{want.lower()}')]
    if stock:
        st = dims(stock)
        if st and st[1:] != me[1:]:
            return [('warn', f'{me[1]}x{me[2]} ({me[3]}-bit) where the original is {st[1]}x{st[2]} ({st[3]}-bit)')]
    return []


def _dll(data):
    """A proxy DLL next to forzahorizon6.exe has to be a 64-bit Windows DLL, or the game won't start."""
    if data[:2] != b'MZ' or len(data) < 64:
        return [('fail', 'not a Windows DLL (no MZ header)')]
    pe = struct.unpack_from('<I', data, 60)[0]
    if data[pe:pe + 4] != b'PE\0\0' or len(data) < pe + 26:
        return [('fail', 'not a Windows DLL (no PE header)')]
    machine, _, _, _, _, _, chars = struct.unpack_from('<HHIIIHH', data, pe + 4)
    out = []
    if machine != 0x8664:
        out.append(('fail', f'built for machine 0x{machine:04X}, not 64-bit x86 (0x8664): the game is 64-bit'))
    if not chars & 0x2000:
        out.append(('fail', 'a program, not a DLL (the DLL flag is off)'))
    if struct.unpack_from('<H', data, pe + 24)[0] != 0x20B:
        out.append(('fail', 'not a PE32+ (64-bit) image'))
    return out


def _xaml_module():
    try:
        from . import xaml
        return xaml
    except ImportError:
        return None


def run(files, rep, root, mod_of, mod_meta, package_rule, full=False, strict=False, config_everything=False):
    from . import config, stock, zips, textures, videos, banks
    xaml = _xaml_module()
    if xaml is None:
        rep.add('fail' if strict else 'warn', 'tools/fh6check/xaml.py', 'the XAML checks did not load, so no menu file gets checked')

    # no game folder (the laptop, an unplugged drive): structure checks still run, comparisons don't
    try:
        game_ok = bool(stock.content_path())
    except BaseException:   # game_path quits with a message when it can't find the game
        game_ok = False
    mod_files = [f for f in files if mod_of(f) and os.path.basename(f).lower() not in ('readme.md', 'mod.json', '.gitkeep')]
    if mod_files and not game_ok:
        rep.add('warn', 'game folder', "not found, so nothing is compared with the game's own files (structure checks still run)")

    # the installer's own files: one call, since half of these rules look across files
    cfg = [f for f in files if config.classify(f)]
    if cfg or config_everything:
        for p in config.check_config_detailed(config.config_paths(root) if config_everything else cfg, root=root, powershell=True):
            rep.add(p['level'], p['file'], p['message'])
        for f in cfg:
            rep.kinds[config.classify(f)] += 1

    ui_changed, loader_mods = [], set()
    for rel in mod_files:
        mod, inner = mod_of(rel)
        path = os.path.join(root, *rel.split('/'))
        mod_root = os.path.join(root, 'mods', mod)
        meta = mod_meta(mod)
        ext = os.path.splitext(inner)[1].lower()
        if meta.get('ownZipLoader'):
            loader_mods.add(mod)
        try:
            rep.extend(rel, package_rule(mod, inner))
            ref, on_disk = None, None
            if game_ok:
                rep.extend(rel, stock.check_stocklookup(mod_root, inner))
                ref = stock.lookup(mod_root, inner).stock
                on_disk = ref.path if ref is not None and ref.kind in ('loose', 'backup') else None

            def stock_bytes():
                return stock.find_stock(mod_root, inner)[0] if ref is not None else None

            if ext == '.zip':
                base = on_disk or stock_bytes()
                # with the XAML module around, it does the XML entries (stricter), so the zip check skips them
                zp = zips.check_zip(path, base, own_loader=bool(meta.get('ownZipLoader')), xml=xaml is None or not game_ok, roundtrip=True)
                rep.extend(rel, zp)
                # a zip that's already broken can't stand in for the game's UI in the resource check
                if xaml and game_ok and not any(level == 'fail' for level, _ in zp):
                    rep.extend(rel, _zip_xaml(xaml, path, base, inner))
                    if inner.lower().endswith('ui.zip'):
                        ui_changed.append(rel)
            elif ext == '.swatchbin':
                rep.extend(rel, textures.check_swatchbin(_read(path), stock_bytes()))
            elif ext == '.bk2':
                rep.extend(rel, videos.check_bink(path, on_disk or stock_bytes()))
            elif ext == '.bank':
                rep.extend(rel, banks.check_bank(path, stock_path=on_disk, roundtrip=full, sibling=True))
            elif ext in ('.xaml', '.xml'):
                if not xaml:
                    rep.unchecked[ext.lstrip('.')] += 1
                    continue
                found = _xaml_file(xaml, inner, _read(path), stock_bytes())
                if not game_ok:
                    # without the game's copy I can't tell its own quirks from new mistakes, so nothing fails on that
                    found = [('warn' if lv == 'fail' else lv, m + ' (no game folder to compare with)') for lv, m in found
                             if not m.startswith('the game has no UI file')]
                rep.extend(rel, found)
                if ext == '.xaml' and '/ui/' in '/' + inner.lower():
                    ui_changed.append(rel)
            elif ext in ('.png', '.bmp'):
                rep.extend(rel, _image(inner, _read(path), stock_bytes()))
            elif ext == '.dll':
                rep.extend(rel, _dll(_read(path)))
            else:
                rep.unchecked[ext.lstrip('.') or '(none)'] += 1
                continue
        except Exception as e:   # a check that falls over on a file is a broken file until proven otherwise
            rep.add('fail', rel, f'could not check it: {type(e).__name__}: {e}')
        rep.kinds[LABEL.get(ext, ext)] += 1

    # mods with their own zip loader: its manifest has to match the zips byte for byte
    for mod in sorted(loader_mods):
        mod_root = os.path.join(root, 'mods', mod)
        for man in glob.glob(os.path.join(mod_root, '**', 'zipmanifest*.xml'), recursive=True):
            rep.extend(os.path.relpath(man, root).replace('\\', '/'), zips.check_loader_manifest(man, mod_root))

    # every resource a changed menu file uses has to exist in the UI the game would build from it:
    # the usual install set for a quick check, and every set it can end up in (alone, each minimap,
    # each profile) before a commit or in --all
    if xaml and ui_changed and game_ok:
        try:
            _ui_refs(xaml, rep, ui_changed, mod_of, strict, full)
        except Exception as e:
            rep.add('fail', 'UI resources', f'could not build the UI to check against: {type(e).__name__}: {e}')


def _ui_refs(xaml, rep, ui_changed, mod_of, strict, full):
    if not strict:
        rep.extend('UI resources', [p for p in xaml.check_ui_refs(changed=ui_changed) if p[0] != 'info' or rep.verbose])
        return
    changed_mods = sorted({mod_of(r)[0] for r in ui_changed})
    seen = set()
    for label, mods in xaml.sets_for_changed(changed_mods, profiles=True, cross=full):
        for level, msg in xaml.check_ui_refs(changed=ui_changed, mods=mods):
            if level == 'info' or (level, msg) in seen:
                continue
            seen.add((level, msg))
            rep.add(level, 'UI resources', f'{msg}  [set: {label}]')


def _xaml_file(xaml, inner, data, stock):
    # the stock lookup already notes a file that's identical to the game's, so don't say it twice
    return [p for p in xaml.check_xaml(inner, data, stock) if not p[1].startswith('byte-identical to the game copy')]


def _zip_xaml(xaml, path, base, inner):
    """XAML inside a menu zip: the entries we changed get the full XAML check (no new kind of XML error,
    even where the stock file already has some). Unchanged entries are the game's own bytes."""
    out = []
    try:
        ours = zipfile.ZipFile(path)
        theirs = zipfile.ZipFile(base if isinstance(base, str) else io.BytesIO(base)) if base else None
    except (OSError, zipfile.BadZipFile):
        return out   # the zip check has already said what's wrong
    names = {n.lower(): n for n in theirs.namelist()} if theirs else {}
    for n in ours.namelist():
        if not n.lower().endswith(('.xaml', '.xml')):
            continue
        try:
            data = ours.read(n)
        except Exception:
            continue   # unreadable entries are the zip check's business
        st = theirs.read(names[n.lower()]) if n.lower() in names else None
        if st == data:
            continue
        for level, msg in _xaml_file(xaml, f'{inner}!{n}', data, st):
            out.append((level, f'{n}: {msg}'))
    return out
