"""No transmission whine: the 12 transmission synth files whose whine channel gets silenced (from "No Transmission
Whine", Nexus #97: it sets one volume curve per file to 0; the curves multiply, so that channel goes quiet).

Rebuilt as edits, not copies: for each file the tool reads which curve points the published mod set to 0 (its
BACKUP FILES vs media copies), then writes those same zeros into
  mods/VCCC-NoTransmissionWhine/media/Audio/EngineSynth/   current stock with the zeros (car audio loads from media)
  mods/Revolusound/mediapc/Audio/EngineSynth/              RevoluSound's own copies, which its loader makes the game
                                                           read instead of media (--revo; that folder isn't in Git)
A curve key RevoluSound doesn't have gets its whole curve zeroed. Safe to rerun (zeros stay zeros).

python -I tools/make_no_whine.py <extracted mod folder> [--revo]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STOCK = r'E:\XBOX\Forza Horizon 6\Content\media\audio\enginesynth'
OUT = os.path.join(ROOT, 'mods', 'VCCC-NoTransmissionWhine', 'media', 'Audio', 'EngineSynth')
REVO = os.path.join(ROOT, 'mods', 'Revolusound', 'mediapc', 'Audio', 'EngineSynth')
CURVE = re.compile(r'(<VolumeCurve InputType="([^"]+)">)(.*?)(</VolumeCurve>)', re.S)
POINT = re.compile(r'(<Point Key=")([^"]+)(" Value=")([^"]+)(" />)')


def zeros(orig, mod):
    """{curve InputType: set of point keys} the published mod set to 0."""
    a = {m.group(2): dict((p.group(2), p.group(4)) for p in POINT.finditer(m.group(3))) for m in CURVE.finditer(orig)}
    out = {}
    for m in CURVE.finditer(mod):
        for p in POINT.finditer(m.group(3)):
            if float(p.group(4)) == 0 and float(a.get(m.group(2), {}).get(p.group(2), '0')) != 0:
                out.setdefault(m.group(2), set()).add(p.group(2))
    return out


def apply(text, z):
    def curve(m):
        keys = z.get(m.group(2))
        if not keys:
            return m.group(0)
        have = {p.group(2) for p in POINT.finditer(m.group(3))}
        body = POINT.sub(lambda p: p.group(1) + p.group(2) + p.group(3) + ('0' if (p.group(2) in keys or not keys & have) and float(p.group(4)) != 0 else p.group(4)) + p.group(5), m.group(3))
        return m.group(1) + body + m.group(4)
    return CURVE.sub(curve, text)


def read(p):
    raw = open(p, 'rb').read()
    return raw.decode('utf-8-sig'), raw.startswith(b'\xef\xbb\xbf')


def write(p, t, bom):
    open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + t.encode('utf-8'))


def main():
    src = sys.argv[1]
    revo = '--revo' in sys.argv
    os.makedirs(OUT, exist_ok=True)
    stock_names = {n.lower(): n for n in os.listdir(STOCK)}
    done = 0
    for n in sorted(os.listdir(os.path.join(src, 'media', 'Audio', 'EngineSynth'))):
        orig, _ = read(os.path.join(src, 'BACKUP FILES', n))
        mod, _ = read(os.path.join(src, 'media', 'Audio', 'EngineSynth', n))
        z = zeros(orig, mod)
        if not z:
            raise SystemExit(f'{n}: no zeroed points found')
        st, bom = read(os.path.join(STOCK, stock_names[n.lower()]))
        new = apply(st, z)
        if new == st:
            raise SystemExit(f'{n}: nothing changed in stock')
        write(os.path.join(OUT, n), new, bom)
        if revo:
            rp = os.path.join(REVO, n)
            if os.path.exists(rp):
                rt, rbom = read(rp)
                write(rp, apply(rt, z), rbom)
        done += 1
        print(n, {k: sorted(v) for k, v in z.items()})
    print(f'{done} files' + (' (RevoluSound copies too)' if revo else ''))


if __name__ == '__main__':
    main()
