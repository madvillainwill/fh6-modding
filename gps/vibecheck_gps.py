"""vibecheckGPS server: FH6 Data Out in, HD map page out. Python 3 standard library only.

  python -I gps/vibecheck_gps.py [--port 8787] [--http-port 8787] [--lan] [--forward 127.0.0.1:8888 ...] [--open] [--demo]

  - Listens for the game's Data Out UDP packets (FH6: Settings > HUD and Gameplay > Data Out, IP 127.0.0.1, port 8787).
  - Optionally passes every raw packet on to other apps (--forward host:port, e.g. SimHub on 8888), since the game
    sends to one address only.
  - Serves the map page (gps/web) and the map tiles (gps/tiles, built by make_gps_tiles.py) over HTTP, with the car's
    state as Server-Sent Events on /events (up to --rate per second) and as JSON on /state.
  - --lan opens the page to the local network (tablet, phone, a SimHub dash on another device). The UDP port stays
    on 127.0.0.1 unless --udp-bind says otherwise.
  - --demo drives a made-up loop near the festival site, so the page can be checked without the game.

Settings can also live in gps/gps.config.json (same names as the options, e.g. {"forward": ["127.0.0.1:8888"]});
options on the command line win. Reads only; changes nothing on the system.
"""
import argparse
import cmath
import collections
import hashlib
import json
import math
import os
import shutil
import socket
import struct
import sys
import threading
import time
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, 'web')
TILES = os.path.join(HERE, 'tiles')
CONFIG = os.path.join(HERE, 'gps.config.json')
VERSION = '1.0'
# explicit types: Windows' registry sometimes maps .js to text/plain, which browsers may refuse to run
MIME = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
        '.json': 'application/json', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png',
        '.webp': 'image/webp', '.ico': 'image/x-icon', '.txt': 'text/plain; charset=utf-8',
        '.webmanifest': 'application/manifest+json'}

# ---------------------------------------------------------------- Data Out packet (FH4 / FH5 / FH6 "dash" layout)
# 324 bytes, little-endian. Offsets from the official FH6 Data Out documentation; the Horizon games have 12 extra
# bytes (CarGroup, SmashableVelDiff, SmashableMass) at 232..243, so the dash block starts at 244, not 232 as in
# Forza Motorsport.
PACKET_SIZE = 324
F_RACE = struct.Struct('<iI')        # 0: IsRaceOn, TimestampMS
F_VEL = struct.Struct('<3f')         # 32: VelocityX/Y/Z, car space (X right, Z forward), m/s
F_ROT = struct.Struct('<3f')         # 56: Yaw, Pitch, Roll (rad)
F_ORD = struct.Struct('<iii')        # 212: CarOrdinal, CarClass, CarPerformanceIndex
F_POS = struct.Struct('<4f')         # 244: PositionX/Y/Z (world m: X east, Y up, Z north), 256: Speed (m/s)
F_LAP = struct.Struct('<HB')         # 312: LapNumber, RacePosition
F_GEAR = struct.Struct('<B')         # 319: Gear


def parse(p):
    """Raw datagram -> dict, or None if it isn't a usable FH6 Data Out packet."""
    if len(p) != PACKET_SIZE:
        return None
    on, ts = F_RACE.unpack_from(p, 0)
    vx, vy, vz = F_VEL.unpack_from(p, 32)
    yaw, pitch, roll = F_ROT.unpack_from(p, 56)
    ordinal, cls, pi = F_ORD.unpack_from(p, 212)
    x, y, z, speed = F_POS.unpack_from(p, 244)
    lap, racepos = F_LAP.unpack_from(p, 312)
    gear = F_GEAR.unpack_from(p, 319)[0]
    if not all(math.isfinite(v) for v in (x, y, z, yaw, speed, vx, vz)):
        return None
    return {'race_on': on, 'ts': ts, 'x': x, 'y': y, 'z': z, 'yaw': yaw, 'speed': speed, 'vx': vx, 'vz': vz,
            'ordinal': ordinal, 'class': cls, 'pi': pi, 'lap': lap, 'racepos': racepos, 'gear': gear}


def angdiff(a, b):
    """Signed smallest difference a - b, in radians."""
    return (a - b + math.pi) % (2 * math.pi) - math.pi


class YawCheck:
    """Checks Data Out yaw against the direction the car actually travels (from its positions).

    Expected: yaw 0 = facing north (+Z), positive = clockwise towards east (+X), so yaw ~ course when driving
    straight. That was confirmed on FH5 packets; FH6 uses the same packet. If, after enough varied driving, a mirrored
    or quarter-turned yaw fits clearly better, the correction is applied (and reported) so the arrow stays right.
    """

    def __init__(self, enabled=True):
        self.enabled = enabled
        self.sum = {1: 0j, -1: 0j}
        self.heading = 0j
        self.n = 0
        self.last_t = 0.0
        self.sign, self.offset = 1, 0.0
        self.trusted = False            # the page only turns the map by yaw once this is set
        self.note = 'checking yaw (drive a bit)'

    def apply(self, yaw):
        return (self.sign * yaw + self.offset + math.pi) % (2 * math.pi) - math.pi

    def add(self, t, yaw, course, speed):
        if course is None or speed < 8 or t - self.last_t < 0.1:
            return
        self.last_t = t
        for s in (1, -1):
            self.sum[s] += cmath.exp(1j * (course - s * yaw))
        self.heading += cmath.exp(1j * course)
        self.n += 1
        if self.n >= 300 and self.n % 50 == 0:
            self._decide()

    def _decide(self):
        if abs(self.heading) / self.n > 0.7:          # not enough different headings yet
            return
        r = {s: abs(v) / self.n for s, v in self.sum.items()}
        best = max(r, key=r.get)
        if r[best] < 0.8 or r[best] - r[-best] < 0.3:
            self.note = f'yaw unclear (fit {r[1]:.2f} / mirrored {r[-1]:.2f})'
            return
        off = cmath.phase(self.sum[best])
        quarter = round(off / (math.pi / 2)) * (math.pi / 2)
        resid = math.degrees(off - quarter)
        if abs(resid) > 25:                           # a long slide, not a clean quarter turn: keep what we have
            self.note = f'yaw unclear (off by {math.degrees(off):+.0f} deg)'
            return
        if best == 1 and abs(quarter) < 1e-9:
            self.sign, self.offset = 1, 0.0               # undo an earlier (wrong) correction
            self.trusted = True
            self.note = f'yaw ok ({resid:+.1f} deg)'
        elif self.enabled:
            self.sign, self.offset = best, quarter
            self.trusted = True
            self.note = f'yaw corrected: sign {best:+d}, offset {math.degrees(quarter):+.0f} deg'
        else:
            self.trusted = False
            self.note = f'yaw looks off (sign {best:+d}, offset {math.degrees(quarter):+.0f} deg); --no-yaw-fix set'


class Hub:
    """Latest car state, shared between the UDP thread, the HTTP threads and the console."""

    def __init__(self, udp_port, yaw_fix=True, demo=False):
        self.cond = threading.Condition()
        self.seq = 0
        self.view = {'v': 0}      # zoom / fixed north shared by every open page (POST /view)
        self.state = None
        self.last_valid = 0.0
        self.jump = 0
        self.hist = collections.deque()
        self.yaw = YawCheck(yaw_fix)
        self.udp_port = udp_port
        self.demo = demo
        self.clients = 0
        # counters
        self.rx = self.valid = self.bad = 0
        self.bad_sizes = collections.Counter()
        self._rate_t, self._rate_n, self.pps = time.monotonic(), 0, 0.0

    def packet(self, data, now):
        self.rx += 1
        self._rate_n += 1
        d = parse(data)
        if d is None:
            self.bad += 1
            if len(data) != PACKET_SIZE:
                self.bad_sizes[len(data)] += 1
            return
        # the game sends (0, 0) while a world loads, and zeros outside driving
        if not d['race_on'] or (abs(d['x']) < 1 and abs(d['z']) < 1):
            return
        self.valid += 1
        x, z, speed = d['x'], d['z'], d['speed']
        prev = self.state
        if prev is not None:
            dist = math.hypot(x - prev['x'], z - prev['z'])
            # capped: the game sends nothing while paused / in menus, so a long gap can't be driven across
            dt = min(max(now - prev['t'], 0.0), 0.5)
            if dist > 25 + dt * 1.5 * max(speed, prev['speed'], 20):   # fast travel, rewind, restart
                self.jump += 1
                self.hist.clear()
        # travel direction from positions ~0.2 s apart (steady through drifts, unlike the nose)
        self.hist.append((now, x, z))
        while self.hist and now - self.hist[0][0] > 0.6:
            self.hist.popleft()
        course = None
        if speed > 2:
            for t0, x0, z0 in self.hist:
                if now - t0 <= 0.25:
                    if math.hypot(x - x0, z - z0) > 0.6:
                        course = math.atan2(x - x0, z - z0)
                    break
        self.yaw.add(now, d['yaw'], course, speed)
        st = {
            't': round(now, 4), 'x': round(x, 2), 'y': round(d['y'], 2), 'z': round(z, 2),
            'yaw': round(self.yaw.apply(d['yaw']), 4), 'yaw_raw': round(d['yaw'], 4), 'vz': round(d['vz'], 2),
            'course': None if course is None else round(course, 4),
            'speed': round(speed, 3), 'gear': d['gear'], 'ordinal': d['ordinal'], 'lap': d['lap'],
            'racepos': d['racepos'], 'jump': self.jump,
        }
        with self.cond:
            self.state = st
            self.last_valid = now
            self.seq += 1
            self.cond.notify_all()

    def tick_rate(self):
        t = time.monotonic()
        if t - self._rate_t >= 1.0:
            self.pps = self._rate_n / (t - self._rate_t)
            self._rate_t, self._rate_n = t, 0

    def snapshot(self):
        now = time.time()
        with self.cond:
            st = dict(self.state) if self.state else {}
            age = now - self.last_valid if self.state else None
        st.update({
            'server_t': round(now, 4), 'seq': self.seq,
            'live': age is not None and age < 0.6, 'age': None if age is None else round(age, 2),
            'has_data': bool(st), 'pps': round(self.pps, 1), 'udp': self.udp_port, 'demo': self.demo,
            'yaw_note': self.yaw.note, 'yaw_trusted': self.yaw.trusted, 'version': VERSION,
            'view': dict(self.view),
        })
        return st


# ---------------------------------------------------------------- UDP

def bind_exclusive(sock):
    if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):          # Windows: nobody else can grab the same port
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)


def port_taken(kind, port):
    """True when another program already holds <port> on any address. On Windows a 127.0.0.1 bind succeeds even
    when someone has 0.0.0.0:<port>, and then silently takes their loopback traffic (e.g. SimHub on 8888)."""
    probe = socket.socket(socket.AF_INET, kind)
    try:
        bind_exclusive(probe)
        probe.bind(('0.0.0.0', port))
        return False
    except OSError:
        return True
    finally:
        probe.close()


def resolve_forwards(forwards):
    """host:port -> numeric (ip, port) once at startup, so a slow or unknown name can't stall every packet."""
    out = []
    for h, p in forwards:
        try:
            ip = socket.getaddrinfo(h, p, socket.AF_INET, socket.SOCK_DGRAM)[0][4][0]
        except OSError:
            sys.exit(f'--forward {h}:{p}: cannot find a computer called {h!r}. Check the name or use its IP address.')
        out.append((ip, p))
    return out


def udp_loop(hub, sock, forwards, stop):
    out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM) if forwards else None
    while not stop.is_set():
        try:
            data, _ = sock.recvfrom(4096)
        except socket.timeout:
            continue
        except (ConnectionResetError, OSError):      # Windows reports ICMP "port unreachable" here; harmless
            if stop.is_set():
                break
            continue
        now = time.time()
        for f in forwards:
            try:
                out.sendto(data, f)
            except OSError:
                pass
        try:
            hub.packet(data, now)
        except Exception as e:                        # never let one odd packet stop the map
            hub.bad += 1
            if hub.bad < 5:
                print(f'\n[packet error] {e!r}')


def demo_loop(target, stop):
    """A made-up drive near the festival site: a rounded loop, slower in the bends, sliding a little in them."""
    cx, cz, a, b, rot = -1700.0, -900.0, 720.0, 420.0, math.radians(25)
    n = 2400
    pts = []
    for i in range(n):
        th = 2 * math.pi * i / n
        c, s = math.cos(th), math.sin(th)
        ex = a * math.copysign(abs(c) ** 0.6, c)          # superellipse: long straights, tighter ends
        ez = b * math.copysign(abs(s) ** 0.6, s) + 90 * math.sin(3 * th)
        pts.append((cx + ex * math.cos(rot) - ez * math.sin(rot), cz + ex * math.sin(rot) + ez * math.cos(rot)))
    seg = [math.dist(pts[i], pts[(i + 1) % n]) for i in range(n)]
    cum = [0.0]
    for d in seg:
        cum.append(cum[-1] + d)
    total = cum[-1]
    head = [math.atan2(pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]) for i in range(n)]
    curv = [angdiff(head[(i + 1) % n], head[i]) / max(seg[i], 1e-6) for i in range(n)]   # signed 1/m
    k = 40                                                                             # smooth curvature
    curv = [sum(curv[(i + j) % n] for j in range(-k, k + 1)) / (2 * k + 1) for i in range(n)]
    vmax = [min(62.0, math.sqrt(9.0 / max(abs(c), 1e-5))) for c in curv]
    for _ in range(3):                                                                 # gentle braking zones
        vmax = [min(vmax[i], vmax[(i + 1) % n] + 2.5, vmax[(i - 1) % n] + 2.5) for i in range(n)]
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s, v, t0, last = 0.0, 0.0, time.time(), time.time()
    yaw_prev = None
    while not stop.is_set():
        now = time.time()
        dt, last = min(now - last, 0.1), now
        el = now - t0
        if el % 50 > 47:                     # every 50 s, a 3 s pause: the page should say NO SIGNAL
            time.sleep(1 / 60)
            continue
        i = int(s / total * n) % n
        v += max(min(vmax[i] - v, 8.0 * dt), -12.0 * dt)
        s = (s + v * dt) % total
        i = int(s / total * n) % n
        f = (s - cum[i]) / max(seg[i], 1e-6)
        p0, p1 = pts[i], pts[(i + 1) % n]
        x, z = p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f
        course = head[i]
        drift = max(-0.5, min(0.5, curv[i] * 45))           # nose turned into the bend, up to ~29 deg
        yaw = angdiff(course + drift, 0)
        yr = 0.0 if yaw_prev is None else angdiff(yaw, yaw_prev) / max(dt, 1e-3)
        yaw_prev = yaw
        vx, vz = v * math.sin(course - yaw), v * math.cos(course - yaw)
        gear = 1 + min(5, int(v / 11))
        p = bytearray(PACKET_SIZE)
        F_RACE.pack_into(p, 0, 1, int(el * 1000) & 0xFFFFFFFF)
        struct.pack_into('<3f', p, 8, 8000.0, 900.0, 1500 + 5500 * ((v % 11) / 11))
        F_VEL.pack_into(p, 32, vx, 0.0, vz)
        struct.pack_into('<3f', p, 44, 0.0, yr, 0.0)
        F_ROT.pack_into(p, 56, yaw, 0.0, 0.0)
        F_ORD.pack_into(p, 212, 1, 5, 800)
        F_POS.pack_into(p, 244, x, 40 + 6 * math.sin(s / 300), z, v)
        F_GEAR.pack_into(p, 319, gear)
        try:
            sock.sendto(bytes(p), target)
        except OSError:
            pass
        time.sleep(1 / 60)


# ---------------------------------------------------------------- HTTP

class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != 'nt'     # on Windows SO_REUSEADDR would let two servers share the port

    def server_bind(self):
        bind_exclusive(self.socket)
        super().server_bind()


def etag_of(st):
    return '"%x-%x"' % (st.st_size, st.st_mtime_ns)


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version = 'vibecheckGPS/' + VERSION
    hub = None
    rate = 30.0

    def log_message(self, fmt, *args):           # keep the console for the status line
        pass

    def _send(self, code, body=b'', ctype='text/plain; charset=utf-8', headers=None, head=False):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if not head and body:
            self.wfile.write(body)

    def do_POST(self):
        # a page changed zoom / fixed north: share it with every other page (OBS, SimHub overlay, tablet)
        if urllib.parse.urlsplit(self.path).path != '/view':
            return self._send(404, b'not found')
        try:
            n = min(int(self.headers.get('Content-Length') or 0), 1024)
            d = json.loads(self.rfile.read(n) or b'{}')
            upd = {}
            if isinstance(d.get('zoom'), (int, float)) and 0 <= d['zoom'] <= 12:
                upd['zoom'] = round(float(d['zoom']), 2)
            if isinstance(d.get('north'), bool):
                upd['north'] = d['north']
        except (ValueError, TypeError, AttributeError):
            return self._send(400, b'bad view')
        if upd:
            with self.hub.cond:
                self.hub.view.update(upd)
                self.hub.view['v'] += 1
        return self._send(204, b'', 'text/plain', {'Access-Control-Allow-Origin': '*'})

    def do_HEAD(self):
        self.do_GET(head=True)

    def do_GET(self, head=False):
        url = urllib.parse.urlsplit(self.path)
        path = urllib.parse.unquote(url.path)
        try:
            if path == '/state':
                body = json.dumps(self.hub.snapshot(), separators=(',', ':')).encode()
                return self._send(200, body, 'application/json',
                                  {'Cache-Control': 'no-store', 'Access-Control-Allow-Origin': '*'}, head)
            if path == '/events':
                return self._events()
            if path == '/view':
                # Stream Deck / hotkey links: /view?zoom=in|out|<level>  /view?north=toggle|on|off
                q = urllib.parse.parse_qs(url.query)
                with self.hub.cond:
                    v = self.hub.view
                    z = (q.get('zoom') or [''])[0]
                    cur = v.get('zoom', 6.4)
                    if z in ('in', 'out'):
                        v['zoom'] = round(min(12.0, max(0.0, cur + (0.5 if z == 'in' else -0.5))), 2)
                    elif z:
                        try:
                            v['zoom'] = round(min(12.0, max(0.0, float(z))), 2)
                        except ValueError:
                            pass
                    nq = (q.get('north') or [''])[0]
                    if nq in ('toggle', 'on', 'off'):
                        v['north'] = (not v.get('north', False)) if nq == 'toggle' else nq == 'on'
                    if z or nq:
                        v['v'] += 1
                    body = json.dumps(v).encode()
                return self._send(200, body, 'application/json', {'Cache-Control': 'no-store'}, head)
            if path.startswith('/tiles/'):
                return self._file(TILES, path[len('/tiles/'):], head, tiles=True)
            if path in ('/', ''):
                path = '/index.html'
            return self._file(WEB, path.lstrip('/'), head)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def _file(self, root, rel, head, tiles=False):
        root = os.path.abspath(root)
        full = os.path.abspath(os.path.join(root, *[p for p in rel.split('/') if p not in ('', '.')]))
        if '..' in rel.split('/') or os.path.commonpath([full, root]) != root or not os.path.isfile(full):
            if tiles and rel == 'tiles.json':
                return self._send(404, b'{"error":"no tiles"}', 'application/json', {'Cache-Control': 'no-store'}, head)
            return self._send(404, b'not found', head=head)
        st = os.stat(full)
        tag = etag_of(st)
        cache = 'no-cache'
        if tiles and not rel.endswith('.json'):
            cache = 'public, max-age=604800'          # tile URLs carry ?v=<build>, so a rebuild busts this
        if self.headers.get('If-None-Match') == tag:
            self.send_response(304)
            self.send_header('ETag', tag)
            self.send_header('Cache-Control', cache)
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        ctype = MIME.get(os.path.splitext(full)[1].lower(), 'application/octet-stream')
        with open(full, 'rb') as f:
            body = f.read()
        self._send(200, body, ctype, {'ETag': tag, 'Cache-Control': cache}, head)

    def _events(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('X-Accel-Buffering', 'no')
        self.send_header('Transfer-Encoding', 'chunked')
        self.end_headers()
        hub = self.hub
        gap = 1.0 / self.rate

        def chunk(data):
            self.wfile.write(b'%X\r\n%s\r\n' % (len(data), data))
            self.wfile.flush()

        with hub.cond:
            hub.clients += 1
        try:
            chunk(b'retry: 1000\n\n')
            sent_seq, sent_t = -1, 0.0
            while True:
                with hub.cond:
                    if hub.seq == sent_seq:
                        hub.cond.wait(timeout=1.0)
                    seq = hub.seq
                wait = sent_t + gap - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                if seq == sent_seq and time.monotonic() - sent_t < 1.0:
                    continue
                snap = hub.snapshot()                 # latest, even if more packets came in while we slept
                chunk(b'data: ' + json.dumps(snap, separators=(',', ':')).encode() + b'\n\n')
                sent_seq, sent_t = snap['seq'], time.monotonic()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            with hub.cond:
                hub.clients -= 1
            self.close_connection = True


# ---------------------------------------------------------------- startup

def parse_hostport(s):
    host, _, port = s.rpartition(':')
    if not host or not port.isdigit():
        raise argparse.ArgumentTypeError(f'expected host:port, got {s!r}')
    return host, int(port)


def lan_ips():
    ips = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    return sorted(i for i in ips if not i.startswith(('127.', '169.254.')))


def check_tiles():
    """Warn when the tiles are missing or the game's map art changed since they were built."""
    man = os.path.join(TILES, 'tiles.json')
    try:
        with open(man, encoding='utf-8') as f:
            m = json.load(f)
    except (OSError, ValueError):
        print('\n[tiles] No map tiles yet. Build them once:  python -I gps\\make_gps_tiles.py')
        return
    game = m.get('game') or ''
    for season, info in m.get('seasons', {}).items():
        src = os.path.join(game, info.get('source', ''))
        if not os.path.isfile(src):
            continue
        try:
            if os.path.getsize(src) != info.get('source_bytes'):
                changed = True
            else:
                h = hashlib.sha256()
                with open(src, 'rb') as f:
                    for b in iter(lambda: f.read(1 << 20), b''):
                        h.update(b)
                changed = h.hexdigest() != info.get('source_sha256')
        except OSError:
            continue
        if changed:
            print(f'\n[tiles] The game\'s {season} map art changed since the tiles were built. '
                  'Rebuild:  python -I gps\\make_gps_tiles.py')
            return


def load_config():
    try:
        with open(CONFIG, encoding='utf-8-sig') as f:
            cfg = json.load(f)
        return cfg if isinstance(cfg, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        print(f'Ignoring {CONFIG}: {e}')
        return {}


def main():
    cfg = load_config()
    ap = argparse.ArgumentParser(description='vibecheckGPS: FH6 Data Out to an HD map in your browser.')
    ap.add_argument('--port', type=int, default=cfg.get('port', 8787), help='UDP port the game sends to (8787)')
    ap.add_argument('--http-port', type=int, default=cfg.get('http_port', 8787), help='web page port (8787)')
    ap.add_argument('--lan', action='store_true', default=bool(cfg.get('lan', False)),
                    help='open the map page to the local network (tablet, phone, other PC)')
    ap.add_argument('--udp-bind', default=cfg.get('udp_bind'),
                    help='address to receive game packets on (127.0.0.1; 0.0.0.0 = from the whole network)')
    ap.add_argument('--forward', type=parse_hostport, nargs='*', default=None, metavar='HOST:PORT',
                    help='also pass every raw packet on to these (e.g. 127.0.0.1:8888 for SimHub)')
    ap.add_argument('--rate', type=float, default=cfg.get('rate', 30.0), help='max updates per second to the page')
    ap.add_argument('--open', action='store_true', help='open the map in the default browser')
    ap.add_argument('--demo', action='store_true', help='fake a drive near the festival (no game needed)')
    ap.add_argument('--no-yaw-fix', action='store_true', help='report, but never correct, an unexpected yaw')
    a = ap.parse_args()
    forwards = a.forward if a.forward is not None else [parse_hostport(s) for s in cfg.get('forward', [])]
    a.rate = max(1.0, min(a.rate, 120.0))

    udp_host = a.udp_bind or '127.0.0.1'               # --lan opens only the page; UDP needs --udp-bind
    http_host = '0.0.0.0' if a.lan else '127.0.0.1'
    named = forwards
    forwards = resolve_forwards(forwards)
    for (h, p), (ip, _) in zip(named, forwards):
        if p == a.port and (ip.startswith('127.') or ip in ('0.0.0.0', udp_host) or ip in lan_ips()):
            sys.exit(f'--forward {h}:{p} would send packets back to vibecheckGPS itself.')

    if port_taken(socket.SOCK_DGRAM, a.port):
        sys.exit(f'UDP port {a.port} is already used by another program (SimHub uses 8888; or is vibecheckGPS '
                 'already running?). Pick another with --port and set the same port in the game.')
    if port_taken(socket.SOCK_STREAM, a.http_port):
        sys.exit(f'TCP port {a.http_port} is already used by another program (SimHub uses 8888; or is vibecheckGPS '
                 'already running?). Pick another with --http-port.')

    hub = Hub(a.port, yaw_fix=not a.no_yaw_fix, demo=a.demo)
    stop = threading.Event()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    bind_exclusive(sock)
    try:
        sock.bind((udp_host, a.port))
    except OSError as e:
        sys.exit(f'Cannot listen on UDP {udp_host}:{a.port} ({e}). Something else uses it; pick another with --port.')
    sock.settimeout(0.5)

    Handler.hub, Handler.rate = hub, a.rate
    try:
        httpd = Server((http_host, a.http_port), Handler)
    except OSError as e:
        sys.exit(f'Cannot serve on {http_host}:{a.http_port} ({e}). Is vibecheckGPS already running? '
                 'Or pick another port with --http-port.')

    threading.Thread(target=udp_loop, args=(hub, sock, forwards, stop), daemon=True).start()
    threading.Thread(target=httpd.serve_forever, kwargs={'poll_interval': 0.5}, daemon=True).start()
    threading.Thread(target=check_tiles, daemon=True).start()
    if a.demo:
        target = ('127.0.0.1' if udp_host in ('0.0.0.0', '') else udp_host, a.port)
        threading.Thread(target=demo_loop, args=(target, stop), daemon=True).start()

    url = f'http://127.0.0.1:{a.http_port}/'
    print(f'vibecheckGPS {VERSION}')
    print(f'  map   {url}')
    if a.lan:
        for ip in lan_ips():
            print(f'        http://{ip}:{a.http_port}/   (tablet / phone / SimHub dash on another device)')
    src = 'demo drive' if a.demo else f'UDP {udp_host}:{a.port}'
    print(f'  data  {src}   (FH6: Settings > HUD and Gameplay > Data Out On, IP 127.0.0.1, port {a.port})')
    for (h, p), (ip, _) in zip(named, forwards):
        print(f'  fwd   {h}:{p}' + (f'  ({ip})' if ip != h else ''))
    print('  Ctrl+C to stop.\n')
    if a.open:
        threading.Timer(0.3, webbrowser.open, args=(url,)).start()

    tty = sys.stdout.isatty()
    last_print = 0.0
    try:
        while True:
            time.sleep(0.5)
            hub.tick_rate()
            s = hub.snapshot()
            if s['has_data']:
                kmh = s['speed'] * 3.6
                pos = (f"x {s['x']:9.1f}  z {s['z']:9.1f}  hdg {math.degrees(s['yaw']) % 360:5.1f}  "
                       f"{kmh:5.0f} km/h  {'live' if s['live'] else 'no signal %.0fs' % s['age']}")
            else:
                pos = 'waiting for Data Out packets...'
            extra = ''
            if hub.bad_sizes:
                size, cnt = hub.bad_sizes.most_common(1)[0]
                extra = f'  [{cnt} packets of {size} bytes ignored: not FH6 Data Out]'
            line = f'{hub.pps:5.0f} pkt/s  {pos}  pages {hub.clients}  {hub.yaw.note}{extra}'
            if tty:
                w = max(20, shutil.get_terminal_size((100, 20)).columns - 1)   # never wrap: \r can't go up a row
                sys.stdout.write('\r' + line[:w].ljust(w))
                sys.stdout.flush()
            elif time.time() - last_print > 10:
                print(line, flush=True)
                last_print = time.time()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        httpd.shutdown()
        sock.close()
        print('\nstopped.')


if __name__ == '__main__':
    main()
