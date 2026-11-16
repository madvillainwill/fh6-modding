"""Boil a Process Monitor CSV export of a Forza Horizon 6 session down to the
part that matters, which is usually how it ended.

Reads the full Procmon CSV (default columns: Time of Day, Process Name, PID,
Operation, Path, Result, Detail), keeps the forzahorizon6.exe rows and saves
them as <out_prefix>_fh6.csv, then writes <out_prefix>_report.txt: how the
process ended (Process Exit status, e.g. 0xC0000005 = access violation), the
last files/DLLs it touched, which mods were installed, every installed mod
file the game opened (install records in backups\\installed) with first/last
time and result, the Bink .bk2 videos it opened in order, and the mediapc
areas it probed.

capture_crash.ps1 runs it after each session; it works fine by hand too.

Usage: python -I procmon_crash_report.py <procmon.csv> <out_prefix> <install-records dir>
"""
import csv
import glob
import json
import os
import sys

GAME = 'forzahorizon6.exe'
FILE_OPS = ('CreateFile', 'QueryOpen', 'ReadFile', 'Load Image', 'CreateFileMapping', 'QueryDirectory')
# NTSTATUS codes worth knowing on sight
STATUS = {
    0xC0000005: 'access violation (read/write of bad memory)',
    0xC0000409: 'stack buffer overrun / fail-fast (often a deliberate crash on a bad state)',
    0xC00000FD: 'stack overflow',
    0xC0000374: 'heap corruption',
    0xE06D7363: 'unhandled C++ exception',
    0x80000003: 'breakpoint',
    0x00000000: 'normal exit',
}


def norm(p):
    return p.lower().replace('/', '\\')


def main():
    src, prefix, recdir = sys.argv[1], sys.argv[2], sys.argv[3]
    owners = {}   # lower-case path suffix after Content\ -> mod name
    for f in glob.glob(os.path.join(recdir, '*.json')):
        try:
            rec = json.load(open(f, encoding='utf-8-sig'))
        except Exception:
            continue
        for e in rec.get('Files', []):
            owners[norm(e['RelPath'])] = rec['ModName']

    rows = []
    with open(src, encoding='utf-8-sig', errors='replace', newline='') as fh, \
            open(prefix + '_fh6.csv', 'w', encoding='utf-8', newline='') as out:
        r = csv.reader(fh)
        header = next(r)
        col = {h: i for i, h in enumerate(header)}
        need = ['Time of Day', 'Process Name', 'Operation', 'Path', 'Result', 'Detail']
        missing = [n for n in need if n not in col]
        if missing:
            raise SystemExit(f'unexpected Procmon CSV columns, missing {missing}: {header}')
        w = csv.writer(out)
        w.writerow(need)
        for row in r:
            if len(row) < len(header) or row[col['Process Name']].lower() != GAME:
                continue
            v = [row[col[n]] for n in need]
            w.writerow(v)
            rows.append(v)

    lines = []
    say = lines.append
    say(f'Procmon report: {len(rows)} forzahorizon6.exe events (from {os.path.basename(src)})')
    if not rows:
        say('No forzahorizon6.exe events: the game did not run while Procmon was capturing.')
        open(prefix + '_report.txt', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
        print('\n'.join(lines))
        return
    say(f'First event {rows[0][0]}, last event {rows[-1][0]}')

    # what was installed (install records) and what wasn't (mods\ folders with no record, retired ones left out)
    installed = {}
    for f in glob.glob(os.path.join(recdir, '*.json')):
        try:
            rec = json.load(open(f, encoding='utf-8-sig'))
            installed[rec['ModName']] = (len(rec.get('Files', [])), rec.get('InstalledAt', '')[:16])
        except Exception:
            pass
    say('')
    say('== Installed mods at report time (name, files, installed)')
    for m in sorted(installed):
        say(f'  {m:<26} {installed[m][0]:>4}  {installed[m][1]}')
    modsdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(recdir))), 'mods')
    others = []
    for d in sorted(os.listdir(modsdir)) if os.path.isdir(modsdir) else []:
        if d in installed or not os.path.isdir(os.path.join(modsdir, d)):
            continue
        try:
            if json.load(open(os.path.join(modsdir, d, 'mod.json'), encoding='utf-8-sig')).get('retired'):
                continue
        except Exception:
            pass
        others.append(d)
    say(f'  not installed: {", ".join(others) if others else "(none)"}')

    # path below Content\ in lower case, or None for anything outside the game folder
    def rel(path):
        p = norm(path)
        i = p.find('\\content\\')
        return p[i + 9:] if i >= 0 else None

    # how it ended
    say('')
    say('== How the game ended')
    exits = [v for v in rows if v[2] == 'Process Exit']
    if exits:
        d = exits[-1][5]
        say(f'  {exits[-1][0]}  Process Exit  {d}')
        for part in d.split(','):
            if 'Exit Status' in part:
                try:
                    # Procmon can print it signed (-1073741819 is 0xC0000005)
                    code = int(part.split(':')[1].strip()) & 0xFFFFFFFF
                    say(f'  exit code 0x{code:08X}: {STATUS.get(code, "unknown code")}')
                except ValueError:
                    pass
    else:
        say('  no Process Exit event captured (capture stopped before the game ended?)')

    # last things touched
    say('')
    say('== Last 60 file / DLL events before the end (newest last)')
    tail = [v for v in rows if v[2] in FILE_OPS or v[2] == 'Process Exit' or v[2] == 'Thread Exit'][-60:]
    for v in tail:
        p = rel(v[3]) or v[3]
        tag = f'   [{owners[rel(v[3])]}]' if rel(v[3]) in owners else ''
        say(f'  {v[0]}  {v[2]:<17} {v[4]:<18} {p}{tag}')

    # distinct files opened, newest last
    say('')
    say('== Last 25 distinct files opened successfully (newest last)')
    seen, order = set(), []
    for v in reversed(rows):
        if v[2] == 'CreateFile' and v[4] == 'SUCCESS' and v[3] not in seen:
            seen.add(v[3])
            order.append(v)
            if len(order) == 25:
                break
    for v in reversed(order):
        p = rel(v[3]) or v[3]
        tag = f'   [{owners[rel(v[3])]}]' if rel(v[3]) in owners else ''
        say(f'  {v[0]}  {p}{tag}')

    # files of installed mods
    say('')
    say('== Installed mods\' files the game opened (first / last time, result)')
    stats = {}
    for v in rows:
        k = rel(v[3])
        if k in owners and v[2] in ('CreateFile', 'QueryOpen', 'ReadFile', 'CreateFileMapping'):
            s = stats.setdefault(k, [v[0], v[0], set(), 0])
            s[1] = v[0]
            s[2].add(v[4])
            s[3] += 1
    by_mod = {}
    for k, s in stats.items():
        by_mod.setdefault(owners[k], []).append((k, s))
    for mod in sorted(by_mod):
        say(f'  {mod}:')
        for k, s in sorted(by_mod[mod], key=lambda x: x[1][0]):
            say(f'    {s[0]} .. {s[1]}  x{s[3]:<5} {"/".join(sorted(s[2]))}  {k}')
    unopened = sorted({m for m in owners.values()} - set(by_mod))
    if unopened:
        say(f'  never opened: {", ".join(unopened)}')

    # videos
    say('')
    say('== Bink videos opened (CreateFile, in order)')
    for v in rows:
        if v[2] == 'CreateFile' and norm(v[3]).endswith('.bk2'):
            p = rel(v[3]) or v[3]
            tag = f'   [{owners[rel(v[3])]}]' if rel(v[3]) in owners else ''
            say(f'  {v[0]}  {v[4]:<18} {p}{tag}')

    # mediapc probes
    say('')
    say('== mediapc folders the game looked in (any result)')
    dirs = {}
    for v in rows:
        k = rel(v[3])
        if k and k.startswith('mediapc\\'):
            d = '\\'.join(k.split('\\')[:3])
            dirs.setdefault(d, set()).add(v[4])
    for d in sorted(dirs):
        say(f'  {d}  ({"/".join(sorted(dirs[d]))})')

    text = '\n'.join(lines) + '\n'
    open(prefix + '_report.txt', 'w', encoding='utf-8').write(text)
    print(text)


if __name__ == '__main__':
    main()
