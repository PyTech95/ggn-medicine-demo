/* Swan Setu home page motion: the live zone map in the hero, the explainer video with chapters, the bridge line and
   small scroll effects. Everything on the page reads the same without this file or with reduced motion. */
(() => {
  'use strict';
  const REDUCE = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const NS = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  };
  const rnd = (a, b) => a + Math.random() * (b - a);
  const pick = arr => arr[Math.floor(Math.random() * arr.length)];

  /* ------------------------------------------------------------ hero: the city's zones, riders on the move */
  function hero() {
    const svg = document.getElementById('hx-svg');
    if (!svg) return;
    let zones = [];
    try { zones = JSON.parse(svg.dataset.zones || '[]'); } catch (e) { /* no map */ }
    if (!zones.length) return;
    const KX = 97.93, KY = 110.57;                       // km per degree at Gurugram's latitude
    const P = ([la, ln]) => [ln * KX, -la * KY];
    const polys = zones.map(z => z.c.map(P));
    const centres = polys.map(p => [p.reduce((s, q) => s + q[0], 0) / 6, p.reduce((s, q) => s + q[1], 0) / 6]);
    const R = Math.hypot(polys[0][0][0] - centres[0][0], polys[0][0][1] - centres[0][1]);
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    polys.flat().forEach(([x, y]) => { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); });
    const pad = R * 1.2;
    svg.setAttribute('viewBox', `${x0 - pad} ${y0 - pad} ${x1 - x0 + 2 * pad} ${y1 - y0 + 2 * pad}`);
    svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
    const hexPts = (cx, cy, r) => [...Array(6)].map((_, i) => {
      const a = Math.PI / 180 * (60 * i - 30);
      return `${(cx + r * Math.cos(a)).toFixed(3)},${(cy - r * Math.sin(a)).toFixed(3)}`;
    }).join(' ');

    // a faint field of the same hexagons beyond the zones we cover, then the zones themselves
    const field = el('g', { opacity: .55 }, svg);
    const [cx0, cy0] = centres[0];
    const dx = Math.sqrt(3) * R, dy = 1.5 * R;
    for (let r = -12; r <= 12; r++) for (let q = -14; q <= 14; q++) {
      const cx = cx0 + dx * (q + r / 2), cy = cy0 + dy * r;
      if (cx < x0 - 3 * R || cx > x1 + 3 * R || cy < y0 - 3 * R || cy > y1 + 3 * R) continue;
      if (centres.some(([a, b]) => Math.hypot(a - cx, b - cy) < R * .5)) continue;
      el('polygon', { points: hexPts(cx, cy, R * .96), fill: 'none', stroke: 'rgba(168,220,207,.10)', 'stroke-width': R * .02 }, field);
    }
    const mid = [(x0 + x1) / 2, (y0 + y1) / 2];
    const zg = el('g', {}, svg);
    const zoneEls = polys.map((p, i) => {
      const d = Math.hypot(centres[i][0] - mid[0], centres[i][1] - mid[1]);
      const n = el('polygon', { points: p.map(q => q.join(',')).join(' '), fill: 'rgba(255,255,255,.035)',
        stroke: 'rgba(168,220,207,.42)', 'stroke-width': R * .028, 'stroke-linejoin': 'round' }, zg);
      n.style.transition = 'opacity .7s ease, fill .9s ease';
      if (!REDUCE) { n.style.opacity = 0; n.style.transitionDelay = `${(d / R) * 0.07}s`; }
      return n;
    });

    // labs and shops: fixed places spread over the city (an illustration, not a list of partners)
    const order = centres.map((c, i) => i).sort((a, b) => centres[a][0] - centres[b][0] || centres[a][1] - centres[b][1]);
    const spread = n => [...Array(n)].map((_, k) => order[Math.floor((k + .5) * order.length / n)]);
    const labIdx = spread(3), shopIdx = spread(5).filter(i => !labIdx.includes(i)).slice(0, 4);
    const off = (i, a) => [centres[i][0] + R * .32 * Math.cos(a), centres[i][1] + R * .32 * Math.sin(a)];
    const labs = labIdx.map(i => off(i, -1)), shops = shopIdx.map(i => off(i, 2));
    const pinsG = el('g', {}, svg);
    const pin = (p, kind) => {
      const g = el('g', { transform: `translate(${p[0]},${p[1]})` }, pinsG);
      const s = R * .19;
      if (kind === 'lab') {
        el('circle', { r: s * 1.25, fill: '#0E5E6F', stroke: '#A8DCCF', 'stroke-width': s * .14 }, g);
        el('path', { d: `M${-s * .3} ${-s * .62} H${s * .3} M${-s * .2} ${-s * .62} V${-s * .1} L${-s * .62} ${s * .58} H${s * .62} L${s * .2} ${-s * .1} V${-s * .62}`,
          fill: '#fff', stroke: '#fff', 'stroke-width': s * .16, 'stroke-linejoin': 'round' }, g);
      } else {
        el('rect', { x: -s, y: -s, width: 2 * s, height: 2 * s, rx: s * .35, fill: '#fff' }, g);
        el('path', { d: `M0 ${-s * .55} V${s * .55} M${-s * .55} 0 H${s * .55}`, stroke: '#0E5E6F', 'stroke-width': s * .32 }, g);
      }
      if (!REDUCE) { g.style.opacity = 0; g.style.transition = 'opacity .5s ease'; }
      return g;
    };
    const pinEls = [...labs.map(p => pin(p, 'lab')), ...shops.map(p => pin(p, 'shop'))];
    const tripsG = el('g', {}, svg);

    // chips: short status lines next to a rider, in HTML so they stay sharp and readable
    const chipBox = svg.parentNode.querySelector('.hx-chips');
    function chip(p, text, sub, done, ms = 2600) {
      if (!chipBox || chipBox.childElementCount > 2) return;
      const m = svg.getScreenCTM(); if (!m) return;
      const pt = svg.createSVGPoint(); pt.x = p[0]; pt.y = p[1];
      const s = pt.matrixTransform(m), box = chipBox.getBoundingClientRect();
      const c = document.createElement('div');
      c.className = 'hchip' + (done ? ' done' : '');
      c.innerHTML = `${text}${sub ? `<small>${sub}</small>` : ''}`;
      chipBox.appendChild(c);
      const w = c.offsetWidth, h = c.offsetHeight;
      let x = s.x - box.left + 16, y = s.y - box.top - h - 14;
      if (x + w > box.width - 12) x = s.x - box.left - w - 16;
      c.style.left = Math.max(8, x) + 'px'; c.style.top = Math.max(8, y) + 'px';
      requestAnimationFrame(() => c.classList.add('on'));
      setTimeout(() => { c.classList.remove('on'); setTimeout(() => c.remove(), 500); }, ms);
    }

    // a home somewhere inside a zone
    const home = () => { const i = Math.floor(Math.random() * centres.length), a = rnd(0, 6.28), d = rnd(0, R * .55);
      return { i, p: [centres[i][0] + d * Math.cos(a), centres[i][1] + d * Math.sin(a)] }; };
    const near = (p, list) => list.reduce((b, q) => Math.hypot(q[0] - p[0], q[1] - p[1]) < Math.hypot(b[0] - p[0], b[1] - p[1]) ? q : b);
    const zoneAt = p => centres.reduce((b, c, i) => Math.hypot(c[0] - p[0], c[1] - p[1]) < Math.hypot(centres[b][0] - p[0], centres[b][1] - p[1]) ? i : b, 0);
    const TEST = [['Collector at the door', 'Code shared'], ['Box sealed', '3 tubes · 6 °C'], ['Lab scanned', '3 of 3 tubes']];
    const MED = [['Shop sent the price', 'Approved'], ['Medicines on the way', ''], ['Delivered', 'One-time code at the door']];
    const trips = [];

    function trip(staticAt) {
      const kind = Math.random() < .62 ? 'test' : 'med';
      const h = home();
      const a = kind === 'test' ? h.p : near(h.p, shops), b = kind === 'test' ? near(h.p, labs) : h.p;
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]); if (len < R * .6) return;
      const n = [-(b[1] - a[1]) / len, (b[0] - a[0]) / len], bend = rnd(-.35, .35) * len;
      const c = [(a[0] + b[0]) / 2 + n[0] * bend, (a[1] + b[1]) / 2 + n[1] * bend];
      const d = `M${a[0]} ${a[1]} Q${c[0]} ${c[1]} ${b[0]} ${b[1]}`;
      const g = el('g', {}, tripsG);
      const start = el('circle', { cx: a[0], cy: a[1], r: R * .07, fill: '#fff' }, g);
      const trail = el('path', { d, fill: 'none', stroke: '#F4A62A', 'stroke-width': R * .05, 'stroke-linecap': 'round', opacity: .9 }, g);
      const L = trail.getTotalLength();
      trail.style.strokeDasharray = L; trail.style.strokeDashoffset = L;
      const halo = el('circle', { r: R * .16, fill: 'rgba(244,166,42,.28)' }, g);
      const dot = el('circle', { r: R * .085, fill: '#F4A62A', stroke: '#fff', 'stroke-width': R * .025 }, g);
      const t = { g, trail, L, halo, dot, a, b, kind, t0: performance.now(), dur: rnd(4200, 6800) * (len / (R * 3)) ** .35,
        said: 0, zoneA: zoneAt(a), zoneB: zoneAt(b) };
      if (staticAt != null) { move(t, staticAt); return t; }
      trips.push(t);
      zoneEls[t.zoneA].style.fill = 'rgba(244,166,42,.10)';
      setTimeout(() => { zoneEls[t.zoneA].style.fill = 'rgba(255,255,255,.035)'; }, 1600);
      chip(a, ...(kind === 'test' ? TEST[0] : MED[0]));
      return t;
    }
    function move(t, k) {
      const e = k < .5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
      t.trail.style.strokeDashoffset = t.L * (1 - e);
      const p = t.trail.getPointAtLength(t.L * e);
      t.dot.setAttribute('cx', p.x); t.dot.setAttribute('cy', p.y);
      t.halo.setAttribute('cx', p.x); t.halo.setAttribute('cy', p.y);
      return p;
    }
    function frame(now) {
      for (let i = trips.length - 1; i >= 0; i--) {
        const t = trips[i], k = Math.min(1, (now - t.t0) / t.dur);
        const p = move(t, k);
        if (t.kind === 'test' && k > .45 && t.said === 0) { t.said = 1; chip([p.x, p.y], ...TEST[1], false, 2000); }
        if (k >= 1 && t.said < 2) {
          t.said = 2; chip(t.b, ...(t.kind === 'test' ? TEST[2] : MED[2]), true);
          zoneEls[t.zoneB].style.fill = 'rgba(21,147,107,.16)';
          setTimeout(() => { zoneEls[t.zoneB].style.fill = 'rgba(255,255,255,.035)'; }, 1800);
          t.end = now;
        }
        if (t.end && now - t.end > 900) {
          t.g.style.transition = 'opacity .9s ease'; t.g.style.opacity = 0;
          const g = t.g; setTimeout(() => g.remove(), 950);
          trips.splice(i, 1);
        }
      }
      if (trips.length < 4 && now - last > 1300) { last = now; trip(); }
      if (running) raf = requestAnimationFrame(frame);
    }
    let raf = 0, running = false, last = 0, seen = false;
    const go = () => { if (!running && seen && !document.hidden) { running = true; raf = requestAnimationFrame(frame); } };
    const stop = () => { running = false; cancelAnimationFrame(raf); };

    if (REDUCE) {   // one still moment: a few trips part-way, two status lines
      trip(.6); trip(.35); trip(.8);
      setTimeout(() => { chip(labs[0], 'Lab scanned', '3 of 3 tubes', true, 1e9); chip(shops[1], 'Medicines on the way', '', false, 1e9); }, 300);
      return;
    }
    // the opening: zones appear from the middle out, then the labs and shops, then the riders start
    requestAnimationFrame(() => zoneEls.forEach(z => { z.style.opacity = 1; }));
    setTimeout(() => pinEls.forEach((p, i) => setTimeout(() => { p.style.opacity = 1; }, i * 90)), 700);
    setTimeout(() => { seen = true; go(); trip(); setTimeout(trip, 500); setTimeout(trip, 1100); }, 1300);
    new IntersectionObserver(es => es.forEach(e => (e.isIntersecting ? go() : stop()))).observe(svg);
    document.addEventListener('visibilitychange', () => (document.hidden ? stop() : go()));
  }

  /* ------------------------------------------------------------ the explainer video and its chapters */
  function howVideo() {
    const v = document.getElementById('how-video');
    if (!v) return;
    const items = [...document.querySelectorAll('.chapters li')];
    const btn = document.querySelector('.vbtn');
    const spans = items.map(li => { const b = li.querySelector('button'); return [+b.dataset.t, +b.dataset.end]; });
    let user = false;   // the person paused it: do not start it again by scrolling
    function mark() {
      const t = v.currentTime;
      items.forEach((li, i) => {
        const [a, b] = spans[i], on = t >= a && t < b;
        li.classList.toggle('on', on);
        li.querySelector('.ch-bar i').style.height = on ? `${Math.min(100, (t - a) / (b - a) * 100)}%` : (t >= b ? '100%' : '0');
      });
      if (!v.paused) requestAnimationFrame(mark);
    }
    items.forEach((li, i) => li.querySelector('button').addEventListener('click', () => {
      v.preload = 'auto'; v.currentTime = spans[i][0] + .05; user = false; v.play().catch(() => {}); setLabel();
    }));
    const setLabel = () => { btn.textContent = v.paused ? 'Play' : 'Pause'; btn.setAttribute('aria-pressed', String(v.paused)); };
    btn.addEventListener('click', () => { if (v.paused) { user = false; v.play().catch(() => {}); } else { user = true; v.pause(); } });
    v.addEventListener('play', () => { setLabel(); requestAnimationFrame(mark); });
    v.addEventListener('pause', () => { setLabel(); mark(); });
    v.addEventListener('timeupdate', () => { if (v.paused) mark(); });
    items[0].classList.add('on');
    if (REDUCE) { btn.textContent = 'Play'; v.controls = false; return; }   // plays only when asked
    new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting && !user) { v.preload = 'auto'; v.play().catch(() => setLabel()); }
      else if (!e.isIntersecting && !v.paused) v.pause();
    }), { threshold: .45 }).observe(v);
  }

  /* ------------------------------------------------------------ the bridge line, drawn as you scroll */
  function bridge() {
    const line = document.querySelector('.bridge-line');
    if (!line) return;
    const fg = line.querySelector('.arc-fg'), bg = line.querySelector('.arc-bg');
    const nodes = [...line.querySelectorAll('.node')], list = line.querySelector('.nodes');
    const svg = line.querySelector('.arc');
    let L = 0;
    function place() {   // put each dot on the curve above its column
      if (!fg || getComputedStyle(svg).display === 'none') return;
      L = fg.getTotalLength();
      fg.style.strokeDasharray = L;
      const box = line.getBoundingClientRect(), sx = box.width / 1000;
      nodes.forEach(n => {
        const nb = n.getBoundingClientRect(), x = (nb.left - box.left + 11) / sx;
        let lo = 0, hi = L;
        for (let k = 0; k < 24; k++) { const m = (lo + hi) / 2; (fg.getPointAtLength(m).x < x ? (lo = m) : (hi = m)); }
        const p = fg.getPointAtLength(lo);
        n.style.setProperty('--y', `${p.y}px`); n.dataset.at = lo / L;
      });
    }
    function draw() {
      const r = line.getBoundingClientRect(), vh = innerHeight;
      const k = REDUCE ? 1 : Math.max(0, Math.min(1, (vh * .85 - r.top) / (vh * .6)));
      if (fg && L) fg.style.strokeDashoffset = L * (1 - k);
      list.style.setProperty('--p', k);
      nodes.forEach((n, i) => n.classList.toggle('lit', k >= (n.dataset.at ? +n.dataset.at : (i + .5) / nodes.length) - .02));
    }
    place(); draw();
    addEventListener('resize', () => { place(); draw(); });
    addEventListener('scroll', () => requestAnimationFrame(draw), { passive: true });
    if (bg) bg.style.opacity = 1;
  }

  /* ------------------------------------------------------------ app screens drift a little as you scroll */
  function phones() {
    if (REDUCE) return;
    const ps = [...document.querySelectorAll('.svc2 .phone')];
    if (!ps.length) return;
    const go = () => ps.forEach(p => {
      const r = p.getBoundingClientRect(), c = (r.top + r.height / 2 - innerHeight / 2) / innerHeight;
      p.style.setProperty('--py', `${(-c * 40).toFixed(1)}px`);
    });
    go(); addEventListener('scroll', () => requestAnimationFrame(go), { passive: true });
  }

  /* ------------------------------------------------------------ figures count up when they come into view */
  function counters() {
    const els = [...document.querySelectorAll('[data-count]')];
    if (!els.length || REDUCE) return;
    const fmt = n => n >= 100000 ? `${(n / 100000).toFixed(1)} lakh` : Math.round(n).toLocaleString('en-IN');
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return;
      io.unobserve(e.target);
      const end = +e.target.dataset.count, t0 = performance.now();
      const step = now => { const k = Math.min(1, (now - t0) / 1400), v = end * (1 - (1 - k) ** 3);
        e.target.textContent = fmt(k < 1 ? v : end); if (k < 1) requestAnimationFrame(step); };
      requestAnimationFrame(step);
    }), { threshold: .6 });
    els.forEach(x => io.observe(x));
  }

  const start = () => { hero(); howVideo(); bridge(); phones(); counters(); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
