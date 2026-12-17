'use strict';
/* Public website: menu, coverage check with the hexagon map, rate-list filter and enquiry forms. */
function toggleNav(btn) {
  const n = document.getElementById('nav');
  const open = n.classList.toggle('open');
  btn.setAttribute('aria-expanded', open ? 'true' : 'false');
}
const istDate = (plus = 0) => new Date(Date.now() + 5.5 * 3600e3 + plus * 864e5).toISOString().slice(0, 10);
const escH = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function placePin(lat, lng, zone) {
  if (window.ggMap && window.L) {           // home page: real map of the city
    if (window.ggPin) window.ggPin.remove();
    window.ggPin = L.marker([lat, lng], { icon: L.divIcon({ className: '', html: '<div class="cmark"></div>', iconSize: [18, 18], iconAnchor: [9, 9] }) }).addTo(window.ggMap);
    window.ggMap.setView([lat, lng], 13);
    return;
  }
  const svg = document.querySelector('.hexmap');
  if (!svg) return;
  const p = JSON.parse(svg.dataset.proj);
  const x = ((lng - p.lng0) * p.klng - p.minx) * p.sc, y = (-(lat - p.lat0) * p.klat - p.miny) * p.sc;
  const pin = document.getElementById('pin');
  pin.setAttribute('transform', `translate(${x.toFixed(1)},${y.toFixed(1)})`);
  pin.style.display = '';
  svg.querySelectorAll('.hx.hl').forEach(h => h.classList.remove('hl'));
  if (zone) { const h = svg.querySelector(`.hx[data-zone="${zone}"]`); if (h) { h.classList.add('hl'); h.parentNode.insertBefore(h, svg.querySelector('.hz, .lab, #pin')); } }
}

async function checkAt(lat, lng, label) {
  const out = document.getElementById('check-out');
  out.className = 'check-out'; out.textContent = 'Checking…';
  try {
    const sv = await (await fetch(`/api/serviceable?lat=${lat}&lng=${lng}`)).json();
    placePin(lat, lng, sv.zone_id);
    if (!sv.ok) {
      out.className = 'check-out no';
      out.innerHTML = `${escH(sv.message)}. <a href="/contact">Tell me when you start here</a>`;
      return;
    }
    let when = '';
    for (const [d, name] of [[istDate(0), 'Today'], [istDate(1), 'Tomorrow']]) {
      const slots = await (await fetch(`/api/slots?date=${d}&zone=${encodeURIComponent(sv.zone_id)}`)).json();
      const free = (slots.slots || slots).find(s => !s.past && !s.full);
      if (free) { when = `${name}, ${free.slot}`; break; }
    }
    out.className = 'check-out ok';
    out.innerHTML = `<b>${escH(label || sv.sector)} is covered.</b> Zone ${escH(sv.zone_id)} · ${escH(sv.territory || '')}.` +
      (when ? ` Next free slot: <b>${escH(when)}</b>.` : '') + `<br><a class="btn" href="/app#/p/book">Book a home visit</a>`;
  } catch (e) {
    out.className = 'check-out no'; out.textContent = 'Could not check right now. Please try again.';
  }
}
function checkArea(ev) {
  ev.preventDefault();
  const sel = document.getElementById('area');
  if (!sel.value) return false;
  const [lat, lng] = sel.value.split(',').map(Number);
  checkAt(lat, lng, sel.options[sel.selectedIndex].text);
  return false;
}
function useLocation() {
  const out = document.getElementById('check-out');
  if (!navigator.geolocation) { out.className = 'check-out no'; out.textContent = 'Location is not available on this device. Choose your sector instead.'; return; }
  out.className = 'check-out'; out.textContent = 'Finding your location…';
  navigator.geolocation.getCurrentPosition(p => checkAt(p.coords.latitude, p.coords.longitude, 'Your location'),
    () => { out.className = 'check-out no'; out.textContent = 'Location permission was not given. Choose your sector instead.'; },
    { enableHighAccuracy: true, timeout: 10000 });
}

/* rate list filter */
(function () {
  const q = document.getElementById('tq'), chips = document.getElementById('tcat'), table = document.getElementById('rates');
  if (!q || !table) return;
  let cat = '';
  const apply = () => {
    const s = q.value.trim().toLowerCase();
    table.querySelectorAll('tbody tr').forEach(r => {
      r.hidden = !((!cat || r.dataset.cat === cat) && (!s || r.dataset.q.includes(s)));
    });
  };
  q.addEventListener('input', apply);
  chips.addEventListener('click', e => {
    const b = e.target.closest('.chip'); if (!b) return;
    cat = b.dataset.cat; chips.querySelectorAll('.chip').forEach(c => c.classList.toggle('on', c === b)); apply();
  });
})();

/* enquiry forms */
async function sendEnquiry(ev) {
  ev.preventDefault();
  const f = ev.target, out = f.querySelector('.form-out'), btn = f.querySelector('button[type=submit]');
  const data = Object.fromEntries(new FormData(f).entries());
  btn.disabled = true; out.className = 'form-out'; out.textContent = 'Sending…';
  try {
    const r = await fetch('/api/enquiry', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || 'Could not send');
    f.reset(); out.textContent = 'Thank you. We will call you within one working day.';
  } catch (e) { out.className = 'form-out err'; out.textContent = e.message; }
  btn.disabled = false;
  return false;
}

/* ---------------------------------------------------------------- home: slider */
(function () {
  const root = document.querySelector('.slider');
  if (!root) return;
  const slides = [...root.querySelectorAll('.slide')], dots = [...root.querySelectorAll('.dot')];
  const pauseBtn = root.querySelector('.pause');
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let i = 0, timer = null, paused = still, hover = false;
  const show = n => {
    i = (n + slides.length) % slides.length;
    slides.forEach((s, k) => { s.hidden = k !== i; });
    dots.forEach((d, k) => { if (k === i) d.setAttribute('aria-current', 'true'); else d.removeAttribute('aria-current'); });
    root.classList.toggle('on-paper', slides[i].classList.contains('s-paper'));
  };
  const tick = () => { if (!paused && !hover && !document.hidden) show(i + 1); };
  const start = () => { clearInterval(timer); timer = setInterval(tick, 7000); };
  root.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.go) { show(+b.dataset.go); start(); }
    else if (b.dataset.step) { show(i + +b.dataset.step); start(); }
    else if (b === pauseBtn) { paused = !paused; pauseBtn.textContent = paused ? 'Play' : 'Pause'; pauseBtn.setAttribute('aria-pressed', paused ? 'true' : 'false'); pauseBtn.setAttribute('aria-label', paused ? 'Play the slides' : 'Pause the slides'); }
  });
  root.addEventListener('mouseenter', () => { hover = true; });
  root.addEventListener('mouseleave', () => { hover = false; });
  root.addEventListener('focusin', () => { hover = true; });
  root.addEventListener('focusout', () => { hover = false; });
  root.addEventListener('keydown', e => { if (e.key === 'ArrowLeft') { show(i - 1); start(); } if (e.key === 'ArrowRight') { show(i + 1); start(); } });
  let x0 = null;
  root.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; }, { passive: true });
  root.addEventListener('touchend', e => { if (x0 === null) return; const dx = e.changedTouches[0].clientX - x0; if (Math.abs(dx) > 50) { show(i + (dx < 0 ? 1 : -1)); start(); } x0 = null; });
  if (still) { pauseBtn.textContent = 'Play'; pauseBtn.setAttribute('aria-pressed', 'true'); pauseBtn.setAttribute('aria-label', 'Play the slides'); }
  show(0); start();
})();

/* ---------------------------------------------------------------- home: maps (India cities, city zones) */
window.addEventListener('load', function () {
  if (!window.L) return;
  const tiles = m => L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 18, referrerPolicy: 'strict-origin-when-cross-origin', attribution: '© OpenStreetMap' }).addTo(m);
  const quiet = { scrollWheelZoom: false, zoomControl: true, attributionControl: true };
  const im = document.getElementById('india-map');
  if (im) {
    const pts = JSON.parse(im.dataset.cities || '[]');
    const m = L.map(im, quiet);
    tiles(m);
    const ll = pts.map(p => [p.lat, p.lng]);
    if (ll.length) m.fitBounds(ll, { padding: [50, 50], maxZoom: 6 }); else m.setView([21, 78], 4);
    pts.forEach(p => {
      // a city with a neighbour close by on its right gets its label on the left, so the names do not overlap
      const left = pts.some(o => o !== p && o.lng > p.lng && o.lng - p.lng < 4 && Math.abs(o.lat - p.lat) < 1.5);
      L.marker([p.lat, p.lng], { title: p.name, icon: L.divIcon({ className: '', html: `<div class="cmark${p.live ? ' live' : ''}"></div>`, iconSize: [18, 18], iconAnchor: [9, 9] }) }).addTo(m);
      L.marker([p.lat, p.lng], { interactive: false, icon: L.divIcon({ className: '', html: `<div class="clabel${left ? ' left' : ''}">${escH(p.name)}${p.live ? ' · now live' : ''}</div>`, iconSize: [0, 0], iconAnchor: left ? [14, 10] : [-14, 10] }) }).addTo(m);
    });
  }
  const gm = document.getElementById('gg-map');
  if (gm) {
    const zones = JSON.parse(gm.dataset.zones || '[]'), labs = JSON.parse(gm.dataset.labs || '[]');
    const m = L.map(gm, quiet);
    tiles(m);
    const all = zones.flatMap(z => z.c);           // set the view first: shapes need a view before they are drawn
    if (all.length) m.fitBounds(L.latLngBounds(all), { padding: [10, 10] }); else m.setView([28.4595, 77.0266], 11);
    zones.forEach(z => L.polygon(z.c, { color: z.color, weight: 1, opacity: .7, fillColor: z.color, fillOpacity: .22 }).bindTooltip(`${escH(z.id)} · ${escH(z.name)}`, { sticky: true }).addTo(m));
    labs.forEach(l => L.circleMarker([l.lat, l.lng], { radius: 7, color: '#0F2A30', weight: 2.5, fillColor: '#fff', fillOpacity: 1 }).bindTooltip(escH(l.name)).addTo(m));
    window.ggMap = m;
  }
});

/* ---------------------------------------------------------------- home: review filter */
(function () {
  const tabs = document.querySelector('.rev-tabs');
  if (!tabs) return;
  tabs.addEventListener('click', e => {
    const b = e.target.closest('.chip'); if (!b) return;
    tabs.querySelectorAll('.chip').forEach(c => c.classList.toggle('on', c === b));
    document.querySelectorAll('.rev').forEach(r => { r.hidden = !!b.dataset.kind && r.dataset.kind !== b.dataset.kind; });
  });
})();
