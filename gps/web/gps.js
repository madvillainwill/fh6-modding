/* vibecheckGPS: the game's own map art around your car, drawn on a canvas from vibecheck_gps.py's stream.
 *
 * Map pixels below are "z6 pixels": the 16384^2 upscaled map, row 0 = north edge. World (Data Out, metres) to map:
 *   u = (x - x0 + shiftEast) * 16384 / size,   v = (z0 + size - z - shiftNorth) * 16384 / size
 * with size / x0 / z0 read from the game by make_gps_tiles.py (tiles/tiles.json).
 * Yaw: 0 = facing north, positive = clockwise. Canvas: y down, so rotate(a) turns clockwise too.
 *
 * URL options (all optional): ?bare=1 (no buttons, no frame, see-through), ?shape=circle, ?zoom=6.4, ?north=1,
 * ?season=Winter, ?speedzoom=0, ?units=mph, ?speed=0, ?trail=0, ?rotate=nose, ?anchor=0.64, ?arrow=1.2,
 * ?dpr=2 (render at 2x when a host like SimHub scales the page up), ?status=1 (status chip in bare mode), ?debug=1 (numbers panel), ?poll=1 (poll /state instead of the stream).
 */
(() => {
  'use strict';

  // ------------------------------------------------------------ knobs
  const CFG = {
    zoom: 6.4,           // start zoom: 6 = one map pixel per screen pixel (1.35 m); each +1 = twice as close
    zoomMin: 1.5,
    zoomMax: 8.5,
    speedZoom: 1.1,      // speed zoom pulls out this many steps at full speed...
    speedFrom: 40,       // ...starting at this km/h...
    speedTo: 230,        // ...fully out from this km/h
    anchor: 0.64,        // turning with the car: car's height on screen (0 = top, 1 = bottom)
    turnSmooth: 0.28,    // seconds; how softly the map turns
    zoomSmooth: 0.8,     // seconds; how softly speed zoom follows
    trailSeconds: 90,    // pink line behind the car
    recenterAfter: 15,   // seconds after a pan before the map follows the car again
    maxTiles: 480,       // decoded tiles kept in memory
    loads: 8,            // tiles downloading at once
  };
  const PINK = '#FF2BD6';
  const TAU = Math.PI * 2;

  // ------------------------------------------------------------ options: URL first, then what you used last
  const Q = new URLSearchParams(location.search);
  const qnum = (k, d) => { const v = parseFloat(Q.get(k)); return Number.isFinite(v) ? v : d; };
  const qbool = (k, d) => {
    if (!Q.has(k)) return d;
    return !['0', 'false', 'no', 'off'].includes((Q.get(k) || '1').toLowerCase());
  };
  const store = {
    get(k, d) {
      try { const v = localStorage.getItem('vcgps.' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; }
    },
    set(k, v) { try { localStorage.setItem('vcgps.' + k, JSON.stringify(v)); } catch (e) { /* private mode etc. */ } },
  };

  const BARE = qbool('bare', false);
  const CIRCLE = (Q.get('shape') || '').toLowerCase() === 'circle';
  const ARROW = Math.max(0.4, Math.min(3, qnum('arrow', 1)));
  const S = {
    season: Q.get('season') || store.get('season', 'Summer'),
    north: qbool('north', store.get('north', false)),
    zoom: clamp(qnum('zoom', store.get('zoom', CFG.zoom)), CFG.zoomMin, CFG.zoomMax),
    auto: qbool('speedzoom', store.get('auto', true)),
    units: (Q.get('units') || store.get('units', 'kmh')).toLowerCase() === 'mph' ? 'mph' : 'kmh',
    speed: qbool('speed', true),
    trail: qbool('trail', true),
    nose: (Q.get('rotate') || '').toLowerCase() === 'nose',
    anchor: clamp(qnum('anchor', CIRCLE ? 0.5 : CFG.anchor), 0.1, 0.9),
    info: qbool('debug', false),
    status: !BARE || qbool('status', false),
  };

  // ------------------------------------------------------------ small helpers
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function angDiff(a, b) { return ((((a - b + Math.PI) % TAU) + TAU) % TAU) - Math.PI; }
  function angLerp(a, b, f) { return a + angDiff(b, a) * f; }
  function smooth(dt, tau) { return tau <= 0 ? 1 : 1 - Math.exp(-dt / tau); }
  function smoothstep(a, b, v) { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
  const nowS = () => performance.now() / 1000;
  const $ = (id) => document.getElementById(id);

  // ------------------------------------------------------------ map frame (replaced by tiles.json when it loads)
  let N6 = 16384;
  let FR = { size: 22035, x0: -12548, z1: -11281 + 22035, ex: 3.77, nz: 0 };
  let manifest = null;
  let seasons = [];
  let build = '';
  let noTiles = false;
  const toMap = (x, z) => [(x - FR.x0 + FR.ex) * N6 / FR.size, (FR.z1 - z - FR.nz) * N6 / FR.size];
  const metresPerMapPx = () => FR.size / N6;

  function loadManifest() {
    fetch('tiles/tiles.json', { cache: 'no-cache' })
      .then((r) => (r.ok ? r.json() : null))
      .then((m) => {
        if (!m || !m.seasons || !Object.keys(m.seasons).length) throw new Error('no tiles');
        manifest = m;
        N6 = m.size || 16384;
        const f = m.frame || {};
        const sh = m.art_shift_m || [0, 0];
        FR = { size: f.size || 22035, x0: f.x0 ?? -12548, z1: (f.z0 ?? -11281) + (f.size || 22035), ex: sh[0] || 0, nz: sh[1] || 0 };
        seasons = Object.keys(m.seasons);
        const want = seasons.find((s) => s.toLowerCase() === String(S.season).toLowerCase());
        setSeason(want || (seasons.includes('Summer') ? 'Summer' : seasons[0]), false);
        noTiles = false;
        dirty = true;
      })
      .catch(() => { noTiles = true; dirty = true; setTimeout(loadManifest, 10000); });
  }

  // ------------------------------------------------------------ telemetry
  const T = {
    samples: [],          // {t (server clock), x, y, z, yaw, course, speed}
    offs: [],             // recent (client clock - server clock) at receipt
    offset: null,
    interval: 1 / 30,
    lastMsg: performance.now() / 1000,   // client time of the last message (heartbeats too); 3 s grace at start
    state: null,
    ever: false,
    jump: null,
    msgs: 0,
  };

  function onState(d) {
    const recv = nowS();
    T.lastMsg = recv;
    T.state = d;
    T.msgs++;
    if (typeof d.server_t === 'number') {
      T.offs.push(recv - d.server_t);
      if (T.offs.length > 90) T.offs.shift();
      T.offset = Math.min(...T.offs);
    }
    if (d.view) applyView(d.view);
    if (!d.has_data || typeof d.t !== 'number') return;
    const s = T.samples;
    const last = s[s.length - 1];
    if (d.jump !== T.jump) {                 // fast travel / rewind / restart: no sliding across the map
      T.jump = d.jump;
      s.length = 0;
      trailBreak();
      view.snap = true;
    } else if (last && d.t <= last.t) {
      return;                                // heartbeat, nothing new
    }
    if (last && d.t > last.t && s.length) T.interval = T.interval * 0.9 + Math.min(0.5, d.t - last.t) * 0.1;
    s.push({ t: d.t, x: d.x, y: d.y, z: d.z, yaw: d.yaw, course: d.course, speed: d.speed, vz: d.vz });
    while (s.length > 3 && s[1].t < d.t - 2) s.shift();
    if (!T.ever) { T.ever = true; view.snap = true; }
    trailAdd(d.x, d.z, d.t);
  }

  // car state at a moment on the server's clock, interpolated between packets (no guessing ahead)
  function sampleAt(tc) {
    const s = T.samples;
    if (!s.length) return null;
    if (tc <= s[0].t) return s[0];
    for (let i = s.length - 1; i >= 0; i--) {
      const a = s[i];
      if (a.t > tc) continue;
      const b = s[i + 1];
      if (!b) return a;
      const f = (tc - a.t) / Math.max(b.t - a.t, 1e-6);
      return {
        t: tc,
        x: a.x + (b.x - a.x) * f,
        y: a.y + (b.y - a.y) * f,
        z: a.z + (b.z - a.z) * f,
        yaw: angLerp(a.yaw, b.yaw, f),
        course: a.course == null || b.course == null ? b.course : angLerp(a.course, b.course, f),
        speed: a.speed + (b.speed - a.speed) * f,
        vz: b.vz,
      };
    }
    return s[s.length - 1];
  }

  // Served by SimHub (its web server, port 8888 by default, or ?simhub=1): no vibecheckGPS server needed,
  // the car comes from SimHub's own /api/getgamedata, the same data its built-in map page uses.
  const SIMHUB = qbool('simhub', location.port === '8888');
  let shLast = null, shJump = 0;
  function simhubPoll() {
    fetch('/api/getgamedata', { cache: 'no-store' })
      .then((r) => r.json())
      .then((g) => {
        const nd = g && g.NewData;
        const c = nd && nd.CarCoordinates;
        const t = nowS();
        if (!g || !g.GameRunning || !c || c.length < 3 || (Math.abs(c[0]) < 1 && Math.abs(c[2]) < 1)) {
          onState({ has_data: false, server_t: t });
          return;
        }
        const x = +c[0], y = +c[1], z = +c[2];
        let course = null;
        if (shLast) {
          const d = Math.hypot(x - shLast.x, z - shLast.z);
          if (d > 150) { shJump++; shLast = null; }                  // fast travel / rewind
          else if (d > 0.4) course = Math.atan2(x - shLast.x, z - shLast.z);
          else course = shLast.course;
        }
        shLast = { x, z, course: course == null ? (shLast ? shLast.course : null) : course };
        onState({ has_data: true, t, server_t: t, x, y, z, yaw: (+nd.OrientationYaw || 0) * Math.PI / 180,
                  course, speed: (+nd.SpeedKmh || 0) / 3.6, vz: 1, yaw_trusted: false, jump: shJump });
      })
      .catch(() => {})
      .finally(() => setTimeout(simhubPoll, 33));
  }

  function connect() {
    if (SIMHUB) return simhubPoll();
    if (qbool('poll', false) || !('EventSource' in window)) return poll();
    const es = new EventSource('events');
    es.onmessage = (ev) => { try { onState(JSON.parse(ev.data)); } catch (e) { /* skip a bad frame */ } };
    // on errors the browser reconnects by itself; the status chip says OFFLINE meanwhile
  }
  function poll() {
    fetch('state', { cache: 'no-store' })
      .then((r) => r.json()).then(onState).catch(() => {})
      .finally(() => setTimeout(poll, 50));
  }

  // ------------------------------------------------------------ trail
  const trail = [];   // {x, z, t, brk}
  let trailGap = true;
  function trailBreak() { trailGap = true; }
  function trailAdd(x, z, t) {
    const last = trail[trail.length - 1];
    if (last && !trailGap && Math.hypot(x - last.x, z - last.z) < 3) return;
    trail.push({ x, z, t, brk: trailGap });
    trailGap = false;
    while (trail.length && trail[0].t < t - CFG.trailSeconds) trail.shift();
    if (trail.length > 6000) trail.splice(0, trail.length - 6000);
  }

  // ------------------------------------------------------------ tiles
  const cache = new Map();   // key -> {img, ok, err, used, retry, pin}
  let loading = 0;
  let frameNo = 0;
  let dirty = true;

  function tileUrl(z, x, y) { return `tiles/${encodeURIComponent(S.season)}/${z}/${x}/${y}.jpg?v=${build}`; }
  function tileKey(z, x, y) { return `${S.season}/${z}/${x}/${y}`; }

  function getTile(z, x, y) {
    const t = cache.get(tileKey(z, x, y));
    if (!t) return null;
    t.used = frameNo;
    return t.ok ? t : null;
  }

  function loadTile(z, x, y, pin) {
    const key = tileKey(z, x, y);
    let t = cache.get(key);
    if (t) {
      if (!t.err || nowS() < t.retry) return;
      cache.delete(key);
    }
    if (loading >= CFG.loads && !pin) return;
    const img = new Image();
    t = { img, ok: false, err: false, used: frameNo, retry: 0, pin: !!pin };
    cache.set(key, t);
    loading++;
    const done = (ok) => {
      loading--;
      if (cache.get(key) !== t) return;
      t.ok = ok;
      t.err = !ok;
      if (!ok) t.retry = nowS() + 10;
      dirty = true;
    };
    img.decoding = 'async';
    img.src = tileUrl(z, x, y);
    if (img.decode) img.decode().then(() => done(true), () => done(false));
    else { img.onload = () => done(true); img.onerror = () => done(false); }
  }

  function evict() {
    if (cache.size <= CFG.maxTiles) return;
    const old = [...cache.entries()].filter(([, t]) => !t.pin && (t.ok || t.err)).sort((a, b) => a[1].used - b[1].used);
    for (let i = 0; i < old.length && cache.size > CFG.maxTiles; i++) {
      old[i][1].img.src = '';
      cache.delete(old[i][0]);
    }
  }

  function setSeason(name, persist = true) {
    if (!name) return;
    S.season = name;
    build = (manifest && manifest.seasons[name] && manifest.seasons[name].build) || '';
    if (persist) store.set('season', name);
    for (const [k, t] of cache) { if (!k.startsWith(name + '/')) { t.img.src = ''; cache.delete(k); } }
    for (let z = 0; z <= 2; z++) {             // always-there fallback for anything not loaded yet
      const n = 1 << z;
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) loadTile(z, x, y, true);
    }
    $('season').textContent = name.slice(0, 3).toUpperCase();
    $('season').title = `Season: ${name} (S)`;
    dirty = true;
  }

  // ------------------------------------------------------------ view
  const view = { cx: N6 / 2, cy: N6 / 2, rot: 0, zoom: S.zoom, ay: S.anchor, follow: true, snap: true };
  let lastPan = -1e9;
  let userZoomAt = -1e9;

  const canvas = $('map');
  const ctx = canvas.getContext('2d', { alpha: true });
  let W = 0, H = 0, DPR = 1;

  function resize() {
    DPR = Math.min(qnum('dpr', window.devicePixelRatio || 1), 4);   // ?dpr=2: render sharper when a host (SimHub) scales the page up
    W = canvas.clientWidth;
    H = canvas.clientHeight;
    const w = Math.max(1, Math.round(W * DPR)), h = Math.max(1, Math.round(H * DPR));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; dirty = true; }
  }

  function anchorPx() { return [W / 2, CIRCLE ? H / 2 : H * view.ay]; }

  function screenToMap(sx, sy, scale) {
    const [ax, ay] = anchorPx();
    const dx = (sx - ax) / scale, dy = (sy - ay) / scale;
    const c = Math.cos(view.rot), s = Math.sin(view.rot);
    return [view.cx + dx * c + dy * s, view.cy - dx * s + dy * c];
  }
  function mapToScreen(mx, my, scale) {
    const [ax, ay] = anchorPx();
    const dx = (mx - view.cx) * scale, dy = (my - view.cy) * scale;
    const c = Math.cos(view.rot), s = Math.sin(view.rot);
    return [ax + dx * c - dy * s, ay + dx * s + dy * c];
  }

  // which way the map points up: where the car travels (steady through drifts). Yaw is only used once the server
  // has checked it against the driven course (yaw_trusted); until then a slow car keeps the last good course.
  let lastHead = 0;
  function yawTrusted() { return !!(T.state && T.state.yaw_trusted); }
  function headingOf(p) {
    const trusted = yawTrusted();
    if (S.nose && trusted) return p.yaw;
    if (p.course != null && p.speed >= 4) {
      const back = typeof p.vz === 'number' && p.vz < 0;     // reversing: the nose points against the travel
      lastHead = back ? p.course + Math.PI : p.course;
      return lastHead;
    }
    if (trusted) lastHead = p.yaw;
    return lastHead;
  }

  // ------------------------------------------------------------ drawing
  function drawTiles(scale) {
    const zf = view.zoom + Math.log2(DPR);
    const z = clamp(Math.ceil(zf - 0.35), 0, manifest ? manifest.maxzoom : 6);
    const n = 1 << z, size = N6 / n;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const [sx, sy] of [[0, 0], [W, 0], [0, H], [W, H]]) {
      const [mx, my] = screenToMap(sx, sy, scale);
      x0 = Math.min(x0, mx); x1 = Math.max(x1, mx); y0 = Math.min(y0, my); y1 = Math.max(y1, my);
    }
    const pad = size * 0.25;
    const tx0 = clamp(Math.floor((x0 - pad) / size), 0, n - 1), tx1 = clamp(Math.floor((x1 + pad) / size), 0, n - 1);
    const ty0 = clamp(Math.floor((y0 - pad) / size), 0, n - 1), ty1 = clamp(Math.floor((y1 + pad) / size), 0, n - 1);
    if (x1 < 0 || y1 < 0 || x0 > N6 || y0 > N6) return z;

    const need = [];
    const ov = 1.2 / (scale * DPR);           // overlap ~1 device pixel so rotated tiles leave no hairlines
    const [mcx, mcy] = [view.cx, view.cy];
    for (let ty = ty0; ty <= ty1; ty++) {
      for (let tx = tx0; tx <= tx1; tx++) {
        const dx = tx * size, dy = ty * size;
        const t = getTile(z, tx, ty);
        if (t) {
          ctx.drawImage(t.img, dx, dy, size + ov, size + ov);
          continue;
        }
        need.push([z, tx, ty, Math.hypot(dx + size / 2 - mcx, dy + size / 2 - mcy)]);
        for (let k = 1; k <= z; k++) {          // a coarser tile, cropped, until this one arrives
          const p = getTile(z - k, tx >> k, ty >> k);
          if (!p) continue;
          const sub = 256 >> k;
          const sx = (tx - ((tx >> k) << k)) * sub, sy = (ty - ((ty >> k) << k)) * sub;
          ctx.drawImage(p.img, sx, sy, sub, sub, dx, dy, size + ov, size + ov);
          break;
        }
      }
    }
    need.sort((a, b) => a[3] - b[3]);
    for (const [zz, xx, yy] of need) { if (loading >= CFG.loads) break; loadTile(zz, xx, yy, false); }
    return z;
  }

  function drawTrail(scale, tnow) {
    if (!S.trail || trail.length < 2) return;
    const segs = [];
    let cur = [];
    for (const p of trail) {
      if (p.brk && cur.length) { segs.push(cur); cur = []; }
      cur.push(p);
    }
    if (cur.length) segs.push(cur);
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    for (const pass of [0, 1]) {
      ctx.lineWidth = (pass ? 3.2 : 6.2) / scale;
      for (const seg of segs) {
        if (seg.length < 2) continue;
        // a few chunks so the tail fades out
        const chunks = 6;
        const per = Math.ceil(seg.length / chunks);
        for (let c = 0; c < chunks; c++) {
          const a = c * per, b = Math.min(seg.length - 1, (c + 1) * per);
          if (b <= a) continue;
          const age = clamp((tnow - seg[b].t) / CFG.trailSeconds, 0, 1);
          const alpha = (1 - age) * (pass ? 0.9 : 0.45);
          if (alpha <= 0.02) continue;
          ctx.strokeStyle = pass ? `rgba(255,43,214,${alpha})` : `rgba(0,0,0,${alpha})`;
          ctx.beginPath();
          for (let i = a; i <= b; i++) {
            const [u, v] = toMap(seg[i].x, seg[i].z);
            if (i === a) ctx.moveTo(u, v); else ctx.lineTo(u, v);
          }
          ctx.stroke();
        }
      }
    }
  }

  function drawArrow(x, y, ang, alpha) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(ang);
    ctx.scale(ARROW, ARROW);
    ctx.globalAlpha = alpha;
    ctx.beginPath();
    ctx.moveTo(0, -15);
    ctx.lineTo(10.5, 12);
    ctx.lineTo(0, 6.5);
    ctx.lineTo(-10.5, 12);
    ctx.closePath();
    ctx.lineJoin = 'miter';
    ctx.miterLimit = 8;
    ctx.shadowColor = 'rgba(0,0,0,0.5)';
    ctx.shadowBlur = 6;
    ctx.lineWidth = 4;
    ctx.strokeStyle = '#000';
    ctx.stroke();
    ctx.shadowColor = 'transparent';
    ctx.fillStyle = '#fff';
    ctx.fill();
    ctx.restore();
  }

  function drawRing() {
    const r = Math.min(W, H) / 2 - 3;
    ctx.beginPath();
    ctx.arc(W / 2, H / 2, r, 0, TAU);
    ctx.lineWidth = 4;
    ctx.strokeStyle = '#000';
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(W / 2, H / 2, r - 2.5, 0, TAU);
    ctx.lineWidth = 1.2;
    ctx.strokeStyle = 'rgba(255,255,255,0.92)';
    ctx.stroke();
    // pink notch: where north is
    ctx.save();
    ctx.translate(W / 2, H / 2);
    ctx.rotate(view.rot);
    ctx.beginPath();
    ctx.moveTo(0, -r + 10);
    ctx.lineTo(5.5, -r + 1);
    ctx.lineTo(-5.5, -r + 1);
    ctx.closePath();
    ctx.fillStyle = PINK;
    ctx.fill();
    ctx.restore();
  }

  // ------------------------------------------------------------ chrome (DOM)
  const ui = {
    status: $('status'), statusText: $('status-text'), card: $('card'), spd: $('spd'), unit: $('unit'),
    speed: $('speed'), scalebar: $('scalebar'), scaletext: $('scaletext'), info: $('info'), needle: $('needle'),
    recenter: $('recenter'),
  };
  let lastStatus = '', lastCard = '', lastSpd = '', lastScale = '';

  function setStatus(text, soft) {
    const key = text + (soft ? '1' : '0');
    if (key === lastStatus) return;
    lastStatus = key;
    ui.status.hidden = !text || !S.status;
    ui.statusText.textContent = text;
    ui.status.classList.toggle('soft', !!soft);
  }

  function setCard(html) {
    if (html === lastCard) return;
    lastCard = html;
    ui.card.hidden = !html;
    ui.card.innerHTML = html;
  }

  function waitingCard(port) {
    return `<h1>WAITING FOR TELEMETRY</h1>
<p>In Forza Horizon 6: <b>Settings &rsaquo; HUD and Gameplay</b></p>
<dl><dt>Data Out</dt><dd>On</dd><dt>Data Out IP Address</dt><dd>127.0.0.1</dd><dt>Data Out IP Port</dt><dd>${port}</dd></dl>
<p>Then drive: the game only sends while you're driving, not in menus, pauses or replays.</p>`;
  }

  function niceScale(mpp) {
    const imperial = S.units === 'mph';
    const steps = imperial
      ? [[50, '50 FT', 0.3048], [100, '100 FT', 0.3048], [250, '250 FT', 0.3048], [500, '500 FT', 0.3048], [1000, '1000 FT', 0.3048],
        [0.5, '0.5 MI', 1609.344], [1, '1 MI', 1609.344], [2, '2 MI', 1609.344], [5, '5 MI', 1609.344]]
      : [[10, '10 M', 1], [20, '20 M', 1], [50, '50 M', 1], [100, '100 M', 1], [200, '200 M', 1], [500, '500 M', 1],
        [1, '1 KM', 1000], [2, '2 KM', 1000], [5, '5 KM', 1000]];
    let best = steps[0];
    for (const s of steps) if ((s[0] * s[2]) / mpp <= 96) best = s;
    return [(best[0] * best[2]) / mpp, best[1]];
  }

  function updateChrome(p, scale, z, tnow) {
    const st = T.state;
    const offline = nowS() - T.lastMsg > 3;
    if (noTiles) {
      setCard(`<h1>NO MAP TILES YET</h1><p>Build them once from the game's map art (about a minute):</p>
<p><code>python -I gps\\make_gps_tiles.py</code></p><p>This page picks them up by itself.</p>`);
    } else if (!offline && st && !T.ever) {
      setCard(BARE ? '' : waitingCard(st.udp || 8787));
    } else {
      setCard('');
    }
    if (offline) setStatus('SERVER OFFLINE', false);
    else if (!st || !T.ever) setStatus('WAITING FOR TELEMETRY', false);
    else if (!st.live) setStatus('NO SIGNAL', true);
    else if (st.demo) setStatus('DEMO DRIVE', true);
    else setStatus('', false);

    if (S.speed && !BARE) {
      const v = p ? p.speed * (S.units === 'mph' ? 2.236936 : 3.6) : 0;
      const txt = String(Math.round(v));
      if (txt !== lastSpd) { ui.spd.textContent = txt; lastSpd = txt; }
      ui.unit.textContent = S.units === 'mph' ? 'MPH' : 'KM/H';
    }
    ui.speed.hidden = !S.speed;

    const [px, label] = niceScale(metresPerMapPx() / scale);
    const sk = label + Math.round(px);
    if (sk !== lastScale) { ui.scalebar.style.width = `${Math.round(px)}px`; ui.scaletext.textContent = label; lastScale = sk; }

    ui.needle.setAttribute('transform', `rotate(${(view.rot * 180) / Math.PI} 11 11)`);
    ui.recenter.hidden = view.follow || !T.ever;

    ui.info.hidden = !S.info;
    if (S.info && frameNo % 6 === 0) {
      const f = (v, d = 1) => (v == null ? '-' : Number(v).toFixed(d));
      const deg = (r) => (r == null ? '-' : ((((r * 180) / Math.PI) % 360) + 360) % 360).toFixed(1);
      ui.info.textContent = [
        `x ${f(p && p.x)}  y ${f(p && p.y)}  z ${f(p && p.z)}`,
        `nose ${deg(p && p.yaw)}  travel ${deg(p && p.course)}  map ${deg(-view.rot)}`,
        `${st ? f(st.pps, 0) : '-'} pkt/s  delay ${(renderDelay() * 1000).toFixed(0)} ms  level z${z}  tiles ${cache.size}`,
        `${st ? st.yaw_note : ''}`,
      ].join('\n');
    }
  }

  // ------------------------------------------------------------ frame loop
  let lastFrame = nowS();
  function renderDelay() { return clamp(T.interval * 2 + 0.03, 0.05, 0.3); }

  function frame() {
    requestAnimationFrame(frame);
    frameNo++;
    resize();
    const tnow = nowS();
    const dt = clamp(tnow - lastFrame, 0, 0.1);
    lastFrame = tnow;

    const p = T.samples.length ? (T.offset == null ? T.samples[T.samples.length - 1] : sampleAt(tnow - T.offset - renderDelay())) : null;
    const live = !!(T.state && T.state.live) && tnow - T.lastMsg < 3;

    // where to look
    let targetZoom = S.zoom;
    if (p) {
      const kmh = p.speed * 3.6;
      if (S.auto) targetZoom -= CFG.speedZoom * smoothstep(CFG.speedFrom, CFG.speedTo, kmh);
      if (!view.follow && live && tnow - lastPan > CFG.recenterAfter) view.follow = true;
      if (view.follow) {
        [view.cx, view.cy] = toMap(p.x, p.z);
        const wantRot = S.north ? 0 : -headingOf(p);
        view.rot = view.snap ? wantRot : angLerp(view.rot, wantRot, smooth(dt, S.nose ? 0.1 : CFG.turnSmooth));
      }
    } else if (!T.ever) {
      // nothing yet: the whole map, north up
      view.cx = N6 / 2; view.cy = N6 / 2; view.rot = 0;
      targetZoom = Math.log2(Math.min(W, H) / N6) + 6 - 0.08;
    }
    const wantAy = S.north || CIRCLE ? 0.5 : S.anchor;
    view.ay += (wantAy - view.ay) * smooth(dt, 0.25);
    if (view.snap) { view.zoom = targetZoom; view.ay = wantAy; view.snap = false; }
    else view.zoom += (targetZoom - view.zoom) * smooth(dt, tnow - userZoomAt < 0.6 ? 0.1 : CFG.zoomSmooth);

    const busy = live || dirty || Math.abs(targetZoom - view.zoom) > 1e-3 || pointers.size > 0 || frameNo < 3 ||
      (p && Math.abs(angDiff(S.north ? 0 : -headingOf(p), view.rot)) > 1e-3 && view.follow);
    const scale = Math.pow(2, view.zoom - 6);
    if (!busy && frameNo % 15 !== 0) return;  // idle: redraw a few times a second only, for the chrome
    dirty = false;

    // draw
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'medium';
    if (BARE) ctx.clearRect(0, 0, W, H);
    else { ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); }
    ctx.save();
    if (CIRCLE) {
      ctx.beginPath();
      ctx.arc(W / 2, H / 2, Math.min(W, H) / 2 - 3, 0, TAU);
      ctx.clip();
      if (BARE) { ctx.fillStyle = '#000'; ctx.fill(); }
    }
    const [ax, ay] = anchorPx();
    ctx.save();
    ctx.translate(ax, ay);
    ctx.rotate(view.rot);
    ctx.scale(scale, scale);
    ctx.translate(-view.cx, -view.cy);
    let z = 0;
    if (manifest) z = drawTiles(scale);
    drawTrail(scale, T.samples.length ? T.samples[T.samples.length - 1].t : 0);
    ctx.restore();
    if (p) {
      const [mx, my] = toMap(p.x, p.z);
      const [sx, sy] = view.follow ? [ax, ay] : mapToScreen(mx, my, scale);
      drawArrow(sx, sy, (yawTrusted() ? p.yaw : headingOf(p)) + view.rot, live ? 1 : 0.55);
    }
    ctx.restore();
    if (CIRCLE) drawRing();
    evict();
    updateChrome(p, scale, z, tnow);
  }

  // ------------------------------------------------------------ input
  const pointers = new Map();
  let pinchDist = 0;
  let moved = 0;

  function zoomBy(d, persist = true) {
    S.zoom = clamp(S.zoom + d, CFG.zoomMin, CFG.zoomMax);
    userZoomAt = nowS();
    if (persist) store.set('zoom', Math.round(S.zoom * 100) / 100);
    if (persist) postView();
    dirty = true;
  }

  canvas.addEventListener('pointerdown', (e) => {
    canvas.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    moved = 0;
    if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      pinchDist = Math.hypot(a.x - b.x, a.y - b.y);
    }
  });
  canvas.addEventListener('pointermove', (e) => {
    const prev = pointers.get(e.pointerId);
    if (!prev) return;
    const cur = { x: e.clientX, y: e.clientY };
    pointers.set(e.pointerId, cur);
    if (pointers.size === 1) {
      const dx = cur.x - prev.x, dy = cur.y - prev.y;
      moved += Math.abs(dx) + Math.abs(dy);
      if (moved < 6 && view.follow) return;
      const scale = Math.pow(2, view.zoom - 6);
      const c = Math.cos(view.rot), s = Math.sin(view.rot);
      view.cx -= (dx * c + dy * s) / scale;
      view.cy -= (-dx * s + dy * c) / scale;
      view.follow = false;
      lastPan = nowS();
      dirty = true;
    } else if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y);
      if (pinchDist > 0 && d > 0) zoomBy(Math.log2(d / pinchDist));
      pinchDist = d;
    }
  });
  const up = (e) => { pointers.delete(e.pointerId); pinchDist = 0; };
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    const k = e.deltaMode === 1 ? 0.05 : e.deltaMode === 2 ? 1 : 0.0018;
    zoomBy(-e.deltaY * k);
  }, { passive: false });
  // double-click toggles fixed north: in a SimHub overlay the game has the keyboard, so N never arrives
  canvas.addEventListener('dblclick', () => toggleNorth());

  function toggleNorth() { S.north = !S.north; store.set('north', S.north); $('compass').classList.toggle('on', S.north); dirty = true; postView(); }

  // zoom / fixed north are shared through the server: change them in any browser tab and the OBS source and
  // the SimHub overlay (which can't take clicks) follow within a second
  let viewV = null, viewTimer = 0;
  function postView() {
    if (SIMHUB) return;
    clearTimeout(viewTimer);
    viewTimer = setTimeout(() => {
      fetch('view', { method: 'POST', headers: { 'Content-Type': 'application/json' },
                      body: JSON.stringify({ zoom: Math.round(S.zoom * 100) / 100, north: S.north }) }).catch(() => {});
    }, 250);
  }
  function applyView(v) {
    if (v.v === viewV) return;
    const first = viewV === null;
    viewV = v.v;
    if (first && !v.v) return;                         // nobody has changed it yet: keep this page's own settings
    if (typeof v.zoom === 'number' && Math.abs(v.zoom - S.zoom) > 0.01) { S.zoom = clamp(v.zoom, CFG.zoomMin, CFG.zoomMax); dirty = true; }
    if (typeof v.north === 'boolean' && v.north !== S.north) {
      S.north = v.north; $('compass').classList.toggle('on', S.north); dirty = true;
    }
  }
  function toggleAuto() { S.auto = !S.auto; store.set('auto', S.auto); $('auto').classList.toggle('on', S.auto); dirty = true; }
  function toggleUnits() { S.units = S.units === 'mph' ? 'kmh' : 'mph'; store.set('units', S.units); lastSpd = ''; lastScale = ''; dirty = true; }
  function nextSeason() {
    if (!seasons.length) return;
    setSeason(seasons[(seasons.indexOf(S.season) + 1) % seasons.length]);
  }
  function fullscreen() {
    const d = document;
    if (d.fullscreenElement) d.exitFullscreen().catch(() => {});
    else if (d.documentElement.requestFullscreen) d.documentElement.requestFullscreen().catch(() => {});
  }
  function recenter() { view.follow = true; dirty = true; }

  $('zin').addEventListener('click', () => zoomBy(0.5));
  $('zout').addEventListener('click', () => zoomBy(-0.5));
  $('compass').addEventListener('click', toggleNorth);
  $('auto').addEventListener('click', toggleAuto);
  $('season').addEventListener('click', nextSeason);
  $('full').addEventListener('click', fullscreen);
  $('recenter').addEventListener('click', recenter);
  ui.speed.addEventListener('click', toggleUnits);
  if (!document.documentElement.requestFullscreen) $('full').hidden = true;

  window.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key.toLowerCase();
    if (k === '+' || k === '=') zoomBy(0.5);
    else if (k === '-' || k === '_') zoomBy(-0.5);
    else if (k === 'n') toggleNorth();
    else if (k === 'a') toggleAuto();
    else if (k === 's') nextSeason();
    else if (k === 'f') fullscreen();
    else if (k === 'u') toggleUnits();
    else if (k === 'i') { S.info = !S.info; dirty = true; }
    else if (k === 't') { S.trail = !S.trail; dirty = true; }
    else if (k === ' ' || k === 'c') recenter();
    else return;
    e.preventDefault();
  });
  window.addEventListener('resize', () => { dirty = true; });

  // ------------------------------------------------------------ go
  if (BARE) document.body.classList.add('bare');
  if (CIRCLE) document.body.classList.add('circle');
  $('compass').classList.toggle('on', S.north);
  $('auto').classList.toggle('on', S.auto);
  loadManifest();
  connect();
  requestAnimationFrame(frame);
})();
