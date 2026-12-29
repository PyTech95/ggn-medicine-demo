'use strict';
/* Swansetu · GGN — shared front-end code: helpers, API, maps, shells, router, login. No build step. */

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// Any value as an argument of an inline handler in a double-quoted attribute: onclick="fn(${jsArg(name)})".
// Names with apostrophes or quotes (Dr. Reddy's, 10's) must not break the button.
const jsArg = v => esc(JSON.stringify(v === undefined ? null : v));
const rupee = n => { const v = Math.round(Number(n || 0)); return (v < 0 ? '−₹' : '₹') + Math.abs(v).toLocaleString('en-IN'); };
const TZ = { timeZone: 'Asia/Kolkata' };
const fmtTime = ts => ts ? new Date(ts * 1000).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', ...TZ }) : '';
const fmtDT = ts => ts ? new Date(ts * 1000).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', ...TZ }) : '';
const yrOpt = dt => dt.getFullYear() !== new Date().getFullYear() ? { year: 'numeric' } : {};   // show the year only when it is not this year
const fmtDate = d => { if (!d) return ''; const dt = new Date(d + 'T00:00:00+05:30'); return dt.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', ...yrOpt(dt), ...TZ }); };
const fmtDay = ts => { if (!ts) return ''; const dt = new Date(ts * 1000); return dt.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', ...yrOpt(dt), ...TZ }); };
const initials = n => String(n || '').split(' ').map(x => x[0]).join('').slice(0, 2).toUpperCase();
const LOGO = '<img class="logo-m" src="/static/brand/mark.svg?v=1" alt="" aria-hidden="true">';   // swan and bridge, for headers
const LOGO_FULL = '<img class="logo-f" src="/static/brand/logo-full.svg?v=1" alt="Swan Setu">';   // with the name, for login screens

const APP = new URLSearchParams(location.search).get('app');  // 'all' (one app, login decides) | 'patient' | 'rider' inside the mobile apps
const APP_ROLE = APP && APP !== 'all' ? APP : null;            // the app is locked to this role
const STORE = APP ? localStorage : sessionStorage;
if (APP) document.documentElement.classList.add('in-app');
const S = {
  token: STORE.getItem('ggn_token'),
  user: JSON.parse(STORE.getItem('ggn_user') || 'null'),
  cfg: null, timers: [], maps: {}, layers: {}, fitted: {}, keys: {}, W: null, qr: null, gpsWatch: null,
  nav: 0, scr: 0,   // which screen is open, and which screen the code running now is drawing (see pageRun)
};
const HOME = { patient: '#/p', rider: '#/r', lab: '#/lab', admin: '#/admin', distributor: '#/dist', clinic: '#/clinic' };
const BRAND = () => (S.cfg && S.cfg.brand) || { name: 'Swansetu', city: 'Gurugram' };

function setSession(tok, user) {
  S.token = tok; S.user = user;
  STORE.setItem('ggn_token', tok); STORE.setItem('ggn_user', JSON.stringify(user));
}
function logout() {
  if (S.token) fetch('/api/auth/logout', { method: 'POST', headers: { Authorization: 'Bearer ' + S.token } }).catch(() => {});
  stopGps();
  STORE.removeItem('ggn_token'); STORE.removeItem('ggn_user'); S.token = null; S.user = null;
  if (location.hash === '#/' || !location.hash) route(); else location.hash = '#/';
}

/* A screen the person has left must not draw. Every navigation has a number (S.nav). While a screen is being drawn,
   or refreshed by its timer, S.scr holds that number, and a GET started then belongs to that screen. If the person
   has moved on before the answer arrives, api() never hands it over: the code waiting for it stops there, so on a
   slow connection the old tab cannot draw itself over the new one. Calls started by a tap (save, open, send) and
   the calls that keep a phone call alive are not tied to a screen and are never dropped. */
function pageRun(fn, scr = S.nav) { const was = S.scr; S.scr = scr; try { return fn(); } finally { S.scr = was; } }

async function api(method, path, body, form) {
  const scr = method === 'GET' ? S.scr : 0;
  const left = () => scr && scr !== S.nav;
  const opt = { method, headers: {} };
  if (S.token) opt.headers.Authorization = 'Bearer ' + S.token;
  if (form) opt.body = form;
  else if (body !== undefined) { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
  let r;
  try { r = await fetch(path, opt); }
  catch (e) { if (left()) return new Promise(() => {}); throw new Error('No internet connection. Please check and try again.'); }
  let data = null;
  try { data = await r.json(); } catch (e) { /* not json */ }
  if (r.status === 401 && S.token) { toast('Please log in again', 'err'); logout(); }
  if (left()) return new Promise(() => {});
  if (r.status === 402 && data && data.code === 'plan_ended' && !/\/plan$/.test(location.hash)) { location.hash = S.user && S.user.role === 'distributor' ? '#/dist/plan' : S.user && S.user.role === 'lab' ? '#/lab/plan' : '#/clinic/plan'; }
  if (!r.ok) { const e = new Error((data && data.error) || ('Something went wrong (' + r.status + ')')); e.status = r.status; throw e; }
  return data;
}
function toast(msg, kind = 'ok') {
  const d = document.createElement('div');
  d.className = 'toast ' + kind; d.setAttribute('role', 'status'); d.textContent = msg;
  $('#toast').appendChild(d); setTimeout(() => d.remove(), 4200);
}
async function act(fn, okMsg) {
  try { const r = await fn(); if (okMsg) toast(okMsg); return r || true; }
  catch (e) { toast(e.message, 'err'); return null; }
}
function modal(html, opts = {}) {
  const m = $('#modal');
  m.innerHTML = `<div class="mbg"><div class="mbox ${opts.wide ? 'wide' : ''}" role="dialog" aria-modal="true">${html}</div></div>`;
  m.classList.add('on');
  $('.mbg', m).addEventListener('click', e => { if (e.target.classList.contains('mbg') && !opts.sticky) closeModal(); });
  const f = $('input,select,textarea', m); if (f && !opts.nofocus) setTimeout(() => f.focus(), 50);
  return $('.mbox', m);
}
function closeModal() {
  if (S.qr) { try { S.qr.stop().catch(() => {}); } catch (e) { /* ignore */ } S.qr = null; }
  ['mmap', 'pickmap'].forEach(k => { if (S.maps[k]) { S.maps[k].remove(); delete S.maps[k]; delete S.layers[k]; delete S.fitted[k]; } });
  const m = $('#modal'); m.classList.remove('on'); m.innerHTML = '';
}
document.addEventListener('keydown', e => { if (e.key === 'Escape' && $('#modal').classList.contains('on')) closeModal(); });
function every(ms, fn) {
  const scr = S.scr || S.nav;   // the screen that set this timer
  pageRun(fn, scr);
  S.timers.push(setInterval(() => { if (!document.hidden) pageRun(fn, scr); }, ms));
}
// Redraw a card but keep what the person has already typed in it (box number, count, OTP, ticks). A card can be
// redrawn while its form is half filled, for example right after its photo is saved.
function keepInputs(el, html) {
  if (!el) return;
  const keep = {};
  $$('input, select, textarea', el).forEach(i => { if (i.id && i.type !== 'file') keep[i.id] = i.type === 'checkbox' ? i.checked : i.value; });
  el.innerHTML = html;
  Object.entries(keep).forEach(([id, v]) => {
    const i = el.querySelector('#' + CSS.escape(id)); if (!i) return;
    if (i.type === 'checkbox') i.checked = v; else if (v !== '') i.value = v;
  });
}
// Screens that refresh every few seconds draw only when something changed. Drawing the same HTML again would swap a
// button while a finger is still on it, and that tap (Accept, Details, Assign) would be lost.
function setHtml(el, html) {
  if (!el) return false;
  if (el.__html === html && (el.firstChild || !html)) return false;
  el.__html = html; el.innerHTML = html; return true;
}
function clearPage() {
  S.timers.forEach(clearInterval); S.timers = [];
  Object.values(S.maps).forEach(m => { try { m.remove(); } catch (e) { /* ignore */ } });
  S.maps = {}; S.layers = {}; S.fitted = {}; S.keys = {};
  closeModal();
}
const confirmBox = (title, text, yes, cls = 'red') => new Promise(res => {
  modal(`<h3>${esc(title)}</h3><p class="small muted">${esc(text)}</p><div class="row mt"><button class="btn ghost" id="cbno">Go back</button><button class="btn ${cls}" id="cbyes">${esc(yes)}</button></div>`, { nofocus: true });
  $('#cbno').onclick = () => { closeModal(); res(false); };
  $('#cbyes').onclick = () => { closeModal(); res(true); };
});
function promptBox(title, label, opts = {}) {
  return new Promise(res => {
    const sel = opts.options ? `<select class="in" id="pbv">${opts.options.map(o => `<option>${esc(o)}</option>`).join('')}</select>` : `<input class="in" id="pbv" value="${esc(opts.value || '')}" placeholder="${esc(opts.placeholder || '')}">`;
    modal(`<h3>${esc(title)}</h3>${opts.text ? `<p class="small muted">${esc(opts.text)}</p>` : ''}<label class="f" for="pbv">${esc(label)}</label>${sel}
      <div class="row mt"><button class="btn ghost" id="pbno">Go back</button><button class="btn ${opts.cls || ''}" id="pbyes">${esc(opts.yes || 'Save')}</button></div>`);
    $('#pbno').onclick = () => { closeModal(); res(null); };
    $('#pbyes').onclick = () => { const v = $('#pbv').value; closeModal(); res(v); };
  });
}
/* Inside the iPhone app: a local reminder an hour before the collector's slot (replaced if the slot changes,
   removed if the visit is cancelled). Elsewhere SwansetuNative does not exist and this does nothing. */
const REMIND_ST = ['PAYMENT_PENDING', 'BOOKED', 'OFFERED', 'ASSIGNED', 'CONFIRMING', 'CONFIRMED', 'UNREACHABLE'];
function nativeRemind(b) {
  const N = window.SwansetuNative; if (!N || !b) return;
  const id = 'collect-' + b.id;
  const live = !!(b.slot_date && b.slot && REMIND_ST.includes(b.status));
  const key = live ? b.slot_date + ' ' + b.slot : 'off';
  S.remind = S.remind || {};
  if (S.remind[id] === key) return;
  S.remind[id] = key;
  if (!live) { N.cancel(id); return; }
  const start = String(b.slot).split(/[–-]/)[0].trim();
  const at = new Date(`${b.slot_date}T${start}:00+05:30`).getTime() - 3600 * 1000;
  if (!isFinite(at)) return;
  N.remind({ id, at, route: '#/p/b/' + b.id, title: 'Sample collection in 1 hour',
    body: `${b.code}: your collector comes between ${b.slot}. Please be at the address with your ID ready.` });
}
async function shareLink(path, title) {
  const url = location.origin + path;
  try { if (navigator.share) { await navigator.share({ title, url }); return; } } catch (e) { return; }
  try { await navigator.clipboard.writeText(url); toast('Link copied'); } catch (e) { prompt('Copy this link', url); }
}

/* ------------------------------------------------------------ statuses */
const ST = {
  PAYMENT_PENDING: ['Payment pending', 'amber'], BOOKED: ['Finding a rider', 'teal'], OFFERED: ['Offered to rider', 'teal'],
  ASSIGNED: ['Collector assigned', 'teal'], CONFIRMING: ['Confirming availability', 'amber'], CONFIRMED: ['Confirmed', 'teal'],
  UNREACHABLE: ['Patient not reachable', 'red'], EN_ROUTE: ['On the way', 'teal'], ARRIVED: ['Arrived', 'teal'],
  COLLECTED: ['Sample collected', 'green'], TO_LAB: ['On the way to lab', 'green'], DELIVERED: ['Delivered to lab', 'green'],
  REPORT_READY: ['Report ready', 'green'], CANCELLED: ['Cancelled', 'grey'], SAMPLE_REJECTED: ['Sample rejected by lab', 'red'],
  RECOLLECT_PENDING: ['Re-collection: choose a time', 'amber'],
};
const ST_T = { ...ST, ASSIGNED: ['Rider assigned', 'teal'], EN_ROUTE: ['Going to pickup', 'teal'], ARRIVED: ['At pickup', 'teal'], COLLECTED: ['Picked up', 'green'] };
const ST_D = { ...ST_T, OUT_FOR_DELIVERY: ['Out for delivery', 'green'], AT_DROP: ['At delivery address', 'green'], DELIVERED: ['Delivered', 'green'],
  FAILED: ['Attempt failed', 'red'], RETURNING: ['Returning to warehouse', 'amber'], RETURNED: ['Returned', 'grey'] };
const PAY = {
  paid: ['Paid', 'green'], pending: ['Payment pending', 'amber'], verifying: ['UPI awaiting bank match', 'amber'],
  cash_due: ['Cash on collection', 'grey'], cash_collected: ['Cash collected', 'green'], billed: ['Billed', 'grey'],
  refunded: ['Refunded', 'grey'], free: ['Free', 'green'],
};
const stMap = type => type === 'delivery' ? ST_D : type === 'transport' ? ST_T : ST;
const pill = (s, type) => { const [l, c] = stMap(type)[s] || [s, 'grey']; return `<span class="pill ${c}">${esc(l)}</span>`; };
const payPill = s => { const [l, c] = PAY[s] || [s || '—', 'grey']; return `<span class="pill ${c}">${esc(l)}</span>`; };
const PAY_M = { online: 'Online payment', upi_qr: 'UPI QR', cash: 'Cash on collection', lab_billing: 'Lab billing', free: 'Free re-collection', cod: 'Cash on delivery', credit: 'Credit' };
const testsText = b => (b.tests || []).map(t => t.name).join(', ');
const itemsText = b => (b.items || []).map(i => `${i.name} × ${i.qty}`).join(', ');
const slaText = b => b.sla_left_min == null ? '' : (b.sla_left_min >= 0 ? `${b.sla_left_min} min left` : `${-b.sla_left_min} min late`);
const ACT_ALL = ['PAYMENT_PENDING', 'BOOKED', 'OFFERED', 'ASSIGNED', 'CONFIRMING', 'CONFIRMED', 'UNREACHABLE', 'EN_ROUTE', 'ARRIVED', 'COLLECTED', 'TO_LAB', 'OUT_FOR_DELIVERY', 'AT_DROP', 'FAILED', 'RETURNING'];
const typeLabel = b => b.type === 'home' ? 'Home collection' : b.type === 'transport' ? 'Clinic pickup' : (b.subtype === 'return' ? 'Return pickup' : 'Medicine delivery');

/* ------------------------------------------------------------ maps */
const GGN = [28.452, 77.062];
/* OpenStreetMap's tile servers refuse requests without a referrer ("Access blocked" tiles), so the tiles always
   send the site's origin, and use the single tile host OSM asks apps to use. */
const OSM_TILES = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
const OSM_OPTS = { maxZoom: 19, referrerPolicy: 'strict-origin-when-cross-origin',
  attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors' };
function mkMap(id, center = GGN, zoom = 12) {
  const el = document.getElementById(id);
  if (!el) return null;
  if (S.maps[id]) return S.maps[id];
  if (!window.L) { el.innerHTML = '<div class="map-off">Map could not load. Check the internet connection.</div>'; return null; }
  const m = L.map(el, { zoomControl: true, attributionControl: true, zoomSnap: 0.25 }).setView(center, zoom);
  L.tileLayer(OSM_TILES, OSM_OPTS).addTo(m);
  S.maps[id] = m; S.layers[id] = L.layerGroup().addTo(m);
  return m;
}
// labels that stand for a thing are drawn as icons, letters stay letters
const GLYPH = { '⌂': 'home', '⬇': 'package', '🏍': 'bike' };
const mkLabel = t => GLYPH[t] ? icon(GLYPH[t]) : esc(t);
const dotIcon = (color, label = '', ring) => L.divIcon({ className: '', html: `<div class="mk${ring ? ' ring' : ''}" style="background:${color}">${mkLabel(label)}</div>`, iconSize: [24, 24], iconAnchor: [12, 12] });
const pinIcon = (color, txt = '') => L.divIcon({ className: '', html: `<div class="pin" style="--c:${color}"><span>${mkLabel(txt)}</span></div>`, iconSize: [30, 40], iconAnchor: [15, 36] });
function drawMap(id, items, line, opts = {}) {
  const m = S.maps[id]; const g = S.layers[id];
  if (!m || !g) return;
  g.clearLayers();
  const pts = [];
  (opts.zones || []).forEach(z => {
    const poly = L.polygon(z.corners, { color: z.color || '#0E5E6F', weight: z.weight || 1, fillOpacity: z.fill ?? 0.08, opacity: z.opacity ?? 0.6, dashArray: z.dash || null });
    if (z.tip) poly.bindTooltip(z.tip, { sticky: true });
    if (z.onclick) poly.on('click', z.onclick);
    poly.addTo(g);
  });
  items.forEach(it => {
    if (it.lat == null) return;
    const mk = L.marker([it.lat, it.lng], { icon: it.pin ? pinIcon(it.color, it.label) : dotIcon(it.color, it.label, it.ring), zIndexOffset: it.z || 0 });
    if (it.tip) mk.bindTooltip(it.tip);
    mk.addTo(g); pts.push([it.lat, it.lng]);
  });
  if (line && line.length === 2 && line[0] && line[1] && line[1][0] != null) L.polyline(line, { color: '#0E5E6F', weight: 4, dashArray: '8 8', opacity: .8 }).addTo(g);
  // one phone reporting from another country must not zoom the city away: far-off points stay on the map, outside the first view
  if (pts.length > 3) {
    const mid = i => pts.map(p => p[i]).sort((x, y) => x - y)[pts.length >> 1], la = mid(0), ln = mid(1);
    const near = pts.filter(p => Math.abs(p[0] - la) < 1 && Math.abs(p[1] - ln) < 1);
    pts.splice(0, pts.length, ...near);
  }
  if (!S.fitted[id] && (pts.length || opts.fitZones)) {
    if (opts.fitZones && opts.zones && opts.zones.length) m.fitBounds(opts.zones.flatMap(z => z.corners), { padding: [10, 10] });
    else if (pts.length === 1) m.setView(pts[0], 15); else m.fitBounds(pts, { padding: [36, 36], maxZoom: 16 });
    S.fitted[id] = true;
  }
}
function zoneShapes(cfgZones, opts = {}) {
  return (cfgZones || []).map(z => ({ corners: z.corners, color: z.active ? (z.color || '#0E5E6F') : '#9AA5AE', fill: z.active ? (opts.fill ?? 0.07) : 0.02, weight: 1, opacity: z.active ? 0.55 : 0.4, dash: z.active ? null : '4 4',
    tip: opts.tips === false ? null : `${z.id} · ${z.name}${z.territory_id ? ' · ' + z.territory_id : ''}${z.active ? '' : ' (off)'}` }));
}
function hav(a, b, c, d) { const r = 6371, p = Math.PI / 180; const x = Math.sin((c - a) * p / 2) ** 2 + Math.cos(a * p) * Math.cos(c * p) * Math.sin((d - b) * p / 2) ** 2; return 2 * r * Math.asin(Math.sqrt(x)); }

/* location picker used by addresses, recipients, labs, pickup points */
function pickLocation(boxId, start, onPick) {
  const m = mkMap(boxId, start || GGN, start ? 16 : 12);
  if (!m) return;
  let mk = null;
  drawMap(boxId, [], null, { zones: zoneShapes(S.cfg ? S.cfg.zones : [], { tips: false, fill: 0.04 }) });
  S.fitted[boxId] = true;
  const place = (lat, lng) => {
    if (mk) mk.setLatLng([lat, lng]); else mk = L.marker([lat, lng], { icon: pinIcon('#15936B', '⌂'), draggable: true }).addTo(m);
    mk.off('dragend'); mk.on('dragend', e => { const p = e.target.getLatLng(); onPick(p.lat, p.lng); });
    onPick(lat, lng);
  };
  m.on('click', e => place(e.latlng.lat, e.latlng.lng));
  if (start) place(start[0], start[1]);
  return { place, map: m };
}

/* ------------------------------------------------------------ live GPS (rider phones) */
function startGps() {
  if (S.gpsWatch != null || !navigator.geolocation) return;
  let last = 0;
  S.gpsWatch = navigator.geolocation.watchPosition(p => {
    if (Date.now() - last < 10000) return;
    last = Date.now();
    api('POST', '/api/rider/location', { lat: p.coords.latitude, lng: p.coords.longitude, accuracy: p.coords.accuracy }).catch(() => {});
  }, () => toast('Location is off. Turn on GPS so the team can see you on the map.', 'err'), { enableHighAccuracy: true, maximumAge: 10000, timeout: 20000 });
}
function stopGps() { if (S.gpsWatch != null && navigator.geolocation) navigator.geolocation.clearWatch(S.gpsWatch); S.gpsWatch = null; }

/* ------------------------------------------------------------ notifications */
async function openInbox() {
  const d = await act(() => api('GET', '/api/notifications'));
  if (!d) return;
  modal(`<div class="row"><h3>Notifications</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <div class="inbox">${d.items.length ? d.items.map(n => `<a class="ibx ${n.read ? '' : 'new'}" href="${esc(n.link || '#')}" onclick="closeModal()"><b>${esc(n.title)}</b><span>${esc(n.body)}</span><small>${fmtDT(n.ts)}</small></a>`).join('') : '<div class="small muted pb">Nothing yet. Updates about your bookings and jobs appear here.</div>'}</div>`);
  if (d.unread) api('POST', '/api/notifications/read').catch(() => {});
  $$('.bell b').forEach(b => b.remove());
}
const bell = n => `<button class="hbtn bell" title="Notifications" aria-label="Notifications" onclick="openInbox()">${icon('bell')}${n ? `<b>${n > 9 ? '9+' : n}</b>` : ''}</button>`;

/* ------------------------------------------------------------ shells */
function sideGuide(role) {
  const tips = {
    patient: ['Book for yourself or Sunita (mother) at Home, Sector 45 (zone Z16, territory T4).', 'Try adding an address in Manesar to see the “not covered” check.',
      'Pick a slot: each one shows seats left for the territory rider.', 'Try coupon HEALTH10. Pay online, by UPI QR + UTR, or cash.',
      'Open the rider app (Deepak, T4) in another tab to accept the job and watch him move on the map.'],
    rider: ['Offers come from your own territory first, then neighbours. Accept before the timer ends.',
      'Confirm the patient by masked call, then start the trip. The map moves in fast-forward.',
      '“Arrived” unlocks only within 150 m.', 'Ask for the patient’s code, scan or type the box ID (try BX-2210) and the tube count.',
      'Medicine deliveries: pick up at the warehouse, then deliver with the receiver’s OTP.'],
  };
  const links = [['Patient · Ankit', '9810000001'], ['Rider · Deepak (T4)', '9810000014'], ['Rider · Amit (on a trip)', '9810000011'], ['Rider · Ravi (delivery)', '9810000018'],
    ['Lab · Partner Lab A', '9810000101'], ['Admin', '9810000999'], ['Distributor', '9810000201'], ['Pharmacy', '9810000202']];
  return `<div class="side-card"><h4>How to demo</h4><ol>${(tips[role] || []).map(t => `<li>${esc(t)}</li>`).join('')}</ol></div>
  <div class="side-card"><h4>Open another role in a new tab</h4>${links.map(([l, p]) => `<div><a href="#/go/${p}" target="_blank" rel="opener">${esc(l)} ↗</a></div>`).join('')}
  <p class="tiny muted mt">Each tab keeps its own login, so you can run every role side by side.</p></div>
  <div class="side-card tiny muted">Demo data only. Payments and calls are simulated; SMS is dummy; emails appear in Admin → Settings → Email.</div>`;
}
const avatarBtn = () => `<button class="ava" title="Account" aria-label="Account" onclick="accountMenu()">${esc(initials(S.user ? S.user.name : ''))}</button>`;
// a page opened from another page (a booking, a job, a report, the wallet) has a way back; the tabs do not need one
const backTo = () => { const m = location.hash.match(/^#\/(p|r)\/(b|j|r|v|tests|wallet)\b/); return m ? '#/' + m[1] : ''; };
function mobileShell(title, sub, body, opts = {}) {
  const back = backTo(), home = !back && /^#\/(p|r)$/.test(location.hash.replace(/#reports$/, ''));
  return `<div class="m-wrap"><div class="m-shell${home ? ' is-home' : ''}">
    <header class="m-top"><div class="row"><div class="brand-s">${back ? `<a class="hbtn back" href="${back}" aria-label="Back">${icon('left')}</a>` : home ? LOGO : ''}<div class="ttl"><div class="t">${esc(title)}</div><div class="s">${esc(sub || '')}</div></div></div>
    <div class="row gap hacts">${opts.right || ''}${opts.noBell ? '' : bell(opts.unread || 0)}${avatarBtn()}</div></div>${opts.extra || ''}</header>
    <main class="m-body">${body}</main>${opts.nav || ''}</div>
    ${S.cfg && S.cfg.demo && !APP ? `<aside class="m-side">${sideGuide(opts.role)}</aside>` : ''}</div>`;
}
// bottom tabs of the patient and rider apps: [href, icon, label, key]
const tabBar = (items, on) => `<nav class="m-nav" aria-label="Main">${items.map(([h, i, l, k]) => `<a href="${h}"${k === on ? ' class="on" aria-current="page"' : ''}><span class="i">${icon(i, k === on ? 'duo' : '')}</span><span class="l">${esc(l)}</span></a>`).join('')}</nav>`;
/* Panels (lab, clinic, shop, distributor, admin): a side menu on a computer; on a phone a top bar, four tabs and "More",
   which opens the same menu. Per tab: icon, and the short name used in the phone's tab bar. */
const TAB_UI = {
  lab: { quick: ['samples', 'receive', 'pickups', 'statement'], samples: ['tests', 'Samples'], receive: ['receive', 'Receive'], pickups: ['bike', 'Pickup'], tests: ['list'], statement: ['statement', 'Settlement'], labels: ['labels'], clinics: ['hospital'], plan: ['plan'], support: ['help'] },
  clinic: { quick: ['', 'history', 'plan', 'support'], '': ['send', 'Send'], history: ['history', 'Pickups'], plan: ['plan', 'Plan'], support: ['help', 'Support'] },
  dist: { quick: ['', 'meds', 'b2b', 'orders', 'new'], '': ['dash', 'Dashboard'], meds: ['meds', 'Patients'], b2b: ['cart', 'Shops'], orders: ['truck', 'Deliveries'], new: ['new', 'New order'], recipients: ['partners'], products: ['boxes'], statement: ['statement'], plan: ['plan'], support: ['help'] },
  admin: { quick: ['live', 'bookings', 'meds', 'riders'], live: ['live', 'Live'], zones: ['zones'], bookings: ['bookings', 'Bookings'], meds: ['meds', 'Medicines'], riders: ['bike', 'Riders'], field: ['field'], partners: ['partners'], signups: ['signup'], support: ['help'], consults: ['doctor'],
    finance: ['earn'], plans: ['plan'], coupons: ['coupon'], analytics: ['chart'], insights: ['idea'], staff: ['shield'], hr: ['payroll'], website: ['web'], settings: ['settings'],
    groups: [['Operations', ['live', 'zones', 'bookings', 'meds', 'riders', 'field']], ['Partners', ['partners', 'signups', 'plans']], ['Customers', ['support', 'consults', 'coupons']], ['Money and reports', ['finance', 'analytics', 'insights']], ['Company', ['staff', 'hr', 'website', 'settings']]] },
};
function sideMenu(open) {
  const w = $('.d-wrap'); if (!w) return;
  w.classList.toggle('side-open', open);
  const m = $('.d-more'); if (m) m.setAttribute('aria-expanded', String(open));
  const f = open ? $('.d-side .sclose') : m; if (f) f.focus();
}
document.addEventListener('keydown', e => { if (e.key === 'Escape' && $('.d-wrap.side-open')) sideMenu(false); });
function deskShell(base, title, tabs, active, body) {
  const ui = TAB_UI[base] || {}, by = Object.fromEntries(tabs), ic = k => (ui[k] || ['dots'])[0];
  const href = k => `#/${base}${k ? '/' + k : ''}`;
  const link = k => `<a href="${href(k)}"${k === active ? ' class="on" aria-current="page" onclick="sideMenu(false)"' : ''}>${icon(ic(k))}<span>${esc(by[k])}</span></a>`;
  const grouped = (ui.groups || []).map(([g, ks]) => [g, ks.filter(k => k in by)]).filter(([, ks]) => ks.length);
  const quick = (ui.quick || []).filter(k => k in by).slice(0, 4);
  const role = S.user.staff_role ? { super: 'Super Admin', ops: 'Operations', finance: 'Finance' }[S.user.staff_role] || '' : title;
  setTimeout(() => { const a = $('.d-side nav a.on'); if (a && innerWidth > 960) a.scrollIntoView({ block: 'nearest' }); });
  return `<div class="d-wrap"><header class="d-top"><div class="brand-s">${LOGO}<div class="ttl"><div class="t">${esc(BRAND().name)}</div><div class="s">${esc(title)}</div></div></div>
      <div class="row gap hacts">${bell(0)}${avatarBtn()}</div></header>
    <div class="d-scrim" onclick="sideMenu(false)"></div>
    <aside class="d-side"><div class="d-brand">${LOGO}<div><b>${esc(BRAND().name)}</b><span>${esc(title)}</span></div><button class="hbtn sclose" aria-label="Close menu" onclick="sideMenu(false)">${icon('x')}</button></div>
    <nav aria-label="Main">${grouped.length ? grouped.map(([g, ks]) => `<div class="ng">${esc(g)}</div>${ks.map(link).join('')}`).join('') : tabs.map(([k]) => link(k)).join('')}</nav>
    <div class="d-user"><div class="who"><span class="ava" aria-hidden="true">${esc(initials(S.user.name))}</span><div class="ttl"><b>${esc(S.user.name)}</b><span>${esc(role)}</span></div>${bell(0)}</div>
      <div class="ulinks"><button onclick="passwordModal()">${icon('key')}Password</button>${S.user.role !== 'admin' ? `<button onclick="accountMenu()">${icon('swap')}Switch profile</button>` : ''}<button onclick="logout()">${icon('logout')}Log out</button>${S.cfg && S.cfg.demo ? `<a href="#/">${icon('home')}Demo home</a>` : ''}</div></div></aside>
    <main class="d-main" id="dmain">${body}</main>
    <nav class="m-nav d-tabs" aria-label="Quick tabs">${quick.map(k => `<a href="${href(k)}"${k === active ? ' class="on" aria-current="page"' : ''}><span class="i">${icon(ic(k), k === active ? 'duo' : '')}</span><span class="l">${esc((ui[k] || [])[1] || by[k])}</span></a>`).join('')}
      <button class="d-more${quick.includes(active) ? '' : ' on'}" aria-expanded="false" onclick="sideMenu(true)"><span class="i">${icon('menu')}</span><span class="l">More</span></button></nav></div>`;
}
/* Tables become cards on a phone (style.css): each cell carries its column's name. Runs before the browser paints. */
function labelTables() {
  $$('table.tbl').forEach(t => {
    const h = [...t.querySelectorAll('thead th')].map(x => x.textContent.trim());
    if (!h.length) return;
    t.classList.add('cards');
    t.classList.toggle('none', !t.querySelector('tbody tr'));
    t.querySelectorAll('tbody tr').forEach(r => { let i = 0; [...r.children].forEach(c => { if (c.dataset.l === undefined) { c.dataset.l = c.colSpan > 1 ? '' : h[i] || ''; if (c.colSpan > 1) c.classList.add('full'); } i += c.colSpan; }); });
  });
}
new MutationObserver(labelTables).observe(document.body, { childList: true, subtree: true });
function refreshBell() {
  api('GET', '/api/notifications').then(d => { $$('.bell').forEach(b => { const x = $('b', b); if (x) x.remove(); if (d.unread) b.insertAdjacentHTML('beforeend', `<b>${d.unread > 9 ? '9+' : d.unread}</b>`); }); }).catch(() => {});
}

/* ------------------------------------------------------------ router */
// ways to pay that are switched on (production has no simulated gateway; UPI QR needs the company UPI ID)
function payOk(way) { const p = S.cfg && S.cfg.pay; return way === 'cash' || way === 'cod' || !p || !!p[way]; }
const routes = [  // functions are looked up when the route runs, so every module can load first
  [/^#?\/?$/, () => landing()], [/^#\/go\/(\d+)$/, p => goLogin(p)], [/^#\/join$/, () => joinRider()],
  [/^#\/login$/, () => loginPage()], [/^#\/signup(?:\/(\w+))?$/, r => signupPage(r)],
  [/^#\/p(?:#reports)?$/, () => patientHome(), 'patient'], [/^#\/p\/book(?:\?test=(\d+))?$/, t => bookWizard(t), 'patient'], [/^#\/p\/b\/(\d+)$/, id => patientBooking(id), 'patient'],
  [/^#\/p\/meds$/, () => patientMeds(), 'patient'], [/^#\/p\/help$/, () => patientHelp(), 'patient'], [/^#\/p\/tests$/, () => patientTests(), 'patient'],
  [/^#\/clinic(?:\/(\w+))?$/, t => clinicPage(t), 'clinic'], [/^#\/plan$/, () => planPage()],
  [/^#\/p\/health(?:\?m=(\d+))?$/, m => patientHealth(m), 'patient'], [/^#\/p\/r\/(\d+)$/, id => smartReport(id), 'patient'], [/^#\/p\/wallet$/, () => patientWallet(), 'patient'],
  [/^#\/r$/, () => riderHome(), 'rider'], [/^#\/r\/earnings$/, () => riderEarnings(), 'rider'], [/^#\/r\/j\/(\d+)$/, id => riderJob(id), 'rider'], [/^#\/r\/help$/, () => riderHelp(), 'rider'],
  [/^#\/lab(?:\/(\w+))?$/, t => labPage(t), 'lab'], [/^#\/admin(?:\/(\w+))?$/, t => adminPage(t), 'admin'], [/^#\/dist(?:\/(\w+))?$/, t => distPage(t), 'distributor'],
];
function route() { return pageRun(routeNow, 0); }   // the move itself belongs to no screen, whoever asked for it
async function routeNow() {
  const me = ++S.nav;   // a newer move makes this one stale; it then stops at its next step
  clearPage();
  const h = location.hash || '#/';
  if (!S.cfg) S.cfg = await api('GET', '/api/config').catch(() => null);
  if (me !== S.nav) return;
  if (S.cfg) document.title = `${S.cfg.brand.name} · ${S.cfg.brand.city}`;
  if (typeof STAFF_DOOR !== 'undefined' && STAFF_DOOR && await staffDoor(h) !== false) return;   // swansetu.com/admin
  if (me !== S.nav) return;
  for (const [re, fn, role] of routes) {
    const m = h.match(re);
    if (!m) continue;
    if (APP_ROLE && S.user && S.user.role !== APP_ROLE) { logout(); return; }
    if (APP && S.user && !S.locOk && !await ensureLocation()) return;
    if (me !== S.nav) return;
    if (role === 'admin' && !S.user && !(S.cfg && S.cfg.demo)) { location.href = '/admin'; return; }   // staff log in at /admin
    if (role && (!S.user || S.user.role !== role)) { location.hash = S.user ? HOME[S.user.role] : '#/'; return; }
    window.scrollTo(0, 0);
    if (S.user && S.user.role === 'rider' && S.gpsWanted) startGps();
    return pageRun(() => fn(...m.slice(1)), me);
  }
  location.hash = '#/';
}
window.addEventListener('hashchange', route);

/* ------------------------------------------------------------ landing & login */
async function landing() {
  if (APP) return appEntry();
  const B = BRAND();
  if (!S.cfg || !S.cfg.demo) return prodLogin();
  const acc = await api('GET', '/api/demo/accounts').catch(() => []);
  const by = p => acc.find(a => a.phone === p);
  const card = (p, tag, desc) => {
    const u = by(p); if (!u) return '';
    return `<div class="rcard"><div class="rtag">${esc(tag)}</div><h3>${esc(u.name)}</h3><p>${esc(desc)}</p>
      <div class="row gap start"><button class="btn" onclick="demoLogin('${u.phone}')">Open</button>
      <a class="small" href="#/go/${u.phone}" target="_blank" rel="opener">New tab ↗</a></div></div>`;
  };
  const cont = S.user ? `<div class="note mt">You are logged in as <b>${esc(S.user.name)}</b>. <a href="${HOME[S.user.role]}">Continue</a></div>` : '';
  const terr = (S.cfg.territories || []);
  $('#app').innerHTML = `<div class="land">
   <div class="hero"><div class="hero-logo">${LOGO}<div><div class="wm">${esc(B.name)}</div><div class="k">${esc(B.tagline)}</div></div></div>
     <h1>Home sample collection, lab logistics and medicine delivery on one network</h1>
     <p>Patients book a home visit; the territory rider collects with a verified chain of custody and hands the box to the lab. Distributors use the same riders for medicine deliveries. Operations watches it all live.</p>
     <div class="hero-stats"><div><b>${terr.length}</b><span>territories, one rider each</span></div><div><b>${(S.cfg.zones || []).length}</b><span>hexagon zones over ${esc(B.city)}</span></div><div><b>5</b><span>apps and panels on one system</span></div></div></div>
   ${cont}
   <h2 class="mt2">Open a role</h2>
   <div class="rgrid">
     ${card('9810000001', 'Patient app', 'Book home collection for yourself or family with tests or packages, coupon, pay, track the collector live, get reports.')}
     ${card('9810000014', 'Rider app · territory T4', 'Collector for Sector 45 and Sohna Road. Gets offers from his own territory first. Accept, confirm, collect, hand over.')}
     ${card('9810000011', 'Rider app · on a trip', 'East territory collector already riding to a patient in DLF Phase 4. Mark arrival within 150 m.')}
     ${card('9810000018', 'Rider app · medicine delivery', 'Logistics rider carrying a cold-chain order to a pharmacy. Deliver with OTP, name and photo.')}
     ${card('9810000101', 'Lab panel', 'Partner Lab A: receive with QR, OTP and count, upload reports, reject a sample for free re-collection, settlements.')}
     ${card('9810000999', 'Super Admin', 'Live map with territories, alerts, zones and the 5 → 27 rider plan, bookings, riders, finance, analytics.')}
     ${card('9810000201', 'Distributor', 'Create medicine orders, cold chain and COD, CSV import, recipients, live tracking, proof of delivery, COD statement.')}
     ${card('9810000016', 'Rider app · clinic pickup', 'Logistics rider with packed samples to bring from Clinic B to Partner Lab A.')}
     ${card('9810000202', 'Partner pharmacy', 'Swansetu Partner Pharmacy: read patients’ prescriptions, send priced quotes, hand over to the rider for OTP delivery.')}
   </div>
   <h2 class="mt2">How a home collection flows</h2>
   <ol class="flow">
     <li><b>Patient books</b><span>Map-pinned address decides the zone and territory; slots show seats left.</span></li>
     <li><b>Territory rider first</b><span>If busy or no reply in time, neighbouring territories get it, nearest first.</span></li>
     <li><b>Verified collection</b><span>Arrival within 150 m, patient’s code, box QR, tube count, photo.</span></li>
     <li><b>Lab receipt</b><span>Box QR, rider’s OTP and count match; report uploaded to the patient.</span></li>
     <li><b>Admin in control</b><span>Live alerts, reassignment, payments, payouts and settlements.</span></li>
   </ol>
   <div class="grid2 mt2"><div class="card"><h3>Log in or sign up</h3>
     <p class="small muted">One login for everyone: user ID and password, or mobile and OTP. Sign up as a patient, lab, clinic, medical shop, distributor or rider.</p>
     <div class="row gap"><a class="btn" href="#/login">Log in</a><a class="btn ghost" href="#/signup">Sign up</a></div>
     <p class="tiny muted mt">SMS is a dummy here: the code is shown on screen and sent by email.</p></div>
     <div class="card"><h3>Join as a rider</h3><p class="small muted">Trained phlebotomists and bike riders in ${esc(B.city)} can apply with their documents. The operations team verifies and activates the account.</p><a class="btn ghost" href="#/join">Apply now</a></div></div>
   <div class="foot">${esc(B.name)} · built by Pytech Digital Private Limited · demo data only; payments and calls are simulated, SMS is dummy, emails are kept in Admin → Settings → Email. · <a href="/">Public website</a></div></div>`;
}
function prodLogin() { return loginPage(); }
async function appLogin() {
  if (S.user && (!APP_ROLE || S.user.role === APP_ROLE)) { location.hash = HOME[S.user.role]; return; }
  const rider = APP_ROLE === 'rider', all = !APP_ROLE, B = BRAND();
  const acc = S.cfg && S.cfg.demo ? await api('GET', '/api/demo/accounts').catch(() => []) : [];
  const pick = ['9810000001', '9810000014', '9810000018', '9810000202', '9810000101', '9810000999'];
  const demos = all ? pick.map(p => acc.find(a => a.phone === p)).filter(Boolean)
    : rider ? acc.filter(a => a.role === 'rider') : acc.filter(a => a.role === 'patient');
  const roleLabel = u => ({ patient: 'Patient', rider: (u.title || 'Rider') + (u.territory_id ? ' · ' + u.territory_id : ''), lab: 'Lab', distributor: u.title || 'Distributor', admin: 'Admin' })[u.role] || u.role;
  $('#app').innerHTML = `<div class="m-wrap"><div class="m-shell auth">
    <div class="app-hero ${rider ? 'rider' : ''}">${LOGO_FULL}<h1 class="${rider ? '' : 'vh'}">${esc(B.name)}${rider ? ' Rider' : ''}</h1>
      <p>${rider ? 'Jobs, pickups, deliveries and handovers for the field team.' : all ? 'Home sample collection and medicines in ' + esc(B.city) + '. Patients, riders and partners log in here.' : 'Home sample collection in ' + esc(B.city) + ', booked in a minute.'}</p></div>
    <div class="m-body">
      <div id="otpbox"><label class="f" for="ph">Mobile number or email</label><input class="in" id="ph" maxlength="120" placeholder="98xxxxxxxx or name@email.com" autocomplete="username" onkeydown="if(event.key==='Enter')reqOtp()">
      <button class="btn block mt ${rider ? 'green' : ''}" onclick="reqOtp()">Get OTP</button></div>
      ${all ? '<p class="tiny muted mt">New here? Your mobile or email creates a patient account. Riders, labs and pharmacies use the number registered with us.</p>' : ''}
      ${all ? '<a class="btn plain block mt" href="#/login">Log in with user ID and password</a><a class="btn plain block" href="#/">Back</a>' : ''}
      ${rider ? '<a class="btn plain block mt" href="#/join">Want to work with us as a rider? Apply</a>' : ''}
      ${demos.length && !all ? '<div class="sec">Demo accounts</div>' + demos.map(u => `<button class="card bcard acc" onclick="demoLogin('${u.phone}')"><div class="row"><div><b>${esc(u.name)}</b><div class="small muted">${esc(roleLabel(u))} · ${esc(u.phone)}</div></div><span class="pill teal">Use</span></div></button>`).join('') : ''}
      <p class="tiny muted center mt"><a href="/privacy">Privacy</a> · <a href="/terms">Terms</a> · <a href="/delete-account">Delete account</a></p>
    </div></div></div>`;
}
async function demoLogin(phone) {
  const acc = await api('GET', '/api/demo/accounts').catch(() => []);
  const u = acc.find(a => a.phone === String(phone));
  if (!u) { toast('Demo account not found', 'err'); return; }
  const r = await act(() => api('POST', '/api/auth/demo-login', { user_id: u.id }));
  if (!r) return;
  setSession(r.token, r.user); location.hash = HOME[r.user.role];
}
function goLogin(phone) { demoLogin(phone); }
async function reqOtp(signup) {
  const ident = signup ? signup.ident : $('#ph').value.trim();
  if (!ident) return toast('Enter your mobile number or email', 'err');
  const body = { ident };
  if (signup) {
    if (!$('#nm').value.trim()) return toast('Enter your name', 'err');
    body.signup_email = $('#em').value.trim();
    if (!body.signup_email) return toast('Enter your email', 'err');
  }
  const r = await act(() => api('POST', '/api/auth/request-otp', body));
  if (!r) return;
  if (r.need_email) {   // new mobile number and SMS is dummy: the code goes to an email
    $('#otpbox').innerHTML = `<div class="note small">Welcome! ${esc(r.ident)} is new here. Tell us your name and email and we will send your login code there.</div>
      <label class="f" for="nm">Your name</label><input class="in" id="nm" placeholder="Full name" autocomplete="name">
      <label class="f" for="em">Email</label><input class="in" id="em" type="email" placeholder="name@email.com" autocomplete="email">
      <button class="btn block mt" id="sgo">Send code</button><button class="btn plain block" onclick="route()">Use another number</button>`;
    $('#sgo').onclick = () => reqOtp({ ident: r.ident });
    $('#nm').focus();
    return;
  }
  const name = signup ? $('#nm').value.trim() : '';
  const where = r.email_to ? `We sent a 6-digit code to <b>${esc(r.email_to)}</b>.` : '';
  $('#otpbox').innerHTML = `${r.demo_otp ? `<div class="demo-help">Dummy SMS · code for ${esc(r.ident)}: <b>${esc(r.demo_otp)}</b></div>` : ''}
    ${where ? `<div class="note small">${where} Check spam if you do not see it.</div>` : ''}
    ${r.registered || signup ? '' : '<label class="f" for="nm">Your name</label><input class="in" id="nm" placeholder="Full name" autocomplete="name">'}
    ${r.registered ? '' : '<label class="f" for="rfc">Referral code (optional)</label><input class="in" id="rfc" placeholder="From a friend" style="text-transform:uppercase">'}
    ${!r.registered && r.kind === 'email' ? '<label class="f" for="mb">Mobile number</label><input class="in" id="mb" inputmode="numeric" maxlength="10" placeholder="10-digit mobile number" autocomplete="tel">' : ''}
    <label class="f" for="otp">Enter the code</label><input class="in big" id="otp" inputmode="numeric" maxlength="6" autocomplete="one-time-code" onkeydown="if(event.key==='Enter')$('#vgo').click()">
    <button class="btn block mt" id="vgo">Verify and continue</button>
    <button class="btn plain block" onclick="route()">Use another number or email</button>`;
  $('#vgo').onclick = () => verifyOtp(r.ident, name, signup ? body.signup_email : '');
  $('#otp').focus();
}
async function verifyOtp(ident, name, signupEmail) {
  const nm = $('#nm'), mb = $('#mb');
  if (nm && !nm.value.trim()) return toast('Enter your name', 'err');
  const rf = $('#rfc');
  const r = await act(() => api('POST', '/api/auth/verify-otp', { ident, otp: $('#otp').value, name: nm ? nm.value : name, mobile: mb ? mb.value : '', signup_email: signupEmail || '', ref_code: rf ? rf.value.trim() : '' }));
  if (!r) return;
  if (APP_ROLE && r.user.role !== APP_ROLE) { toast(APP_ROLE === 'rider' ? 'This number is not registered as a rider' : 'Please use the rider app for this number', 'err'); return; }
  setSession(r.token, r.user); location.hash = HOME[r.user.role];
}

/* public rider application */
function joinRider() {
  const B = BRAND();
  $('#app').innerHTML = `<div class="m-wrap"><div class="m-shell auth"><div class="app-hero rider">${LOGO_FULL}<h1>Ride with ${esc(B.name)}</h1><p>Steady work in your own area of ${esc(B.city)}, paid per km and per job, every week.</p></div>
    <div class="m-body"><form id="jf" onsubmit="event.preventDefault();sendApplication()">
      <label class="f" for="jn">Full name</label><input class="in" id="jn" name="name" required autocomplete="name">
      <label class="f" for="jp">Mobile number</label><input class="in" id="jp" name="phone" inputmode="numeric" maxlength="10" required>
      <label class="f" for="js">I want to work as</label><select class="in" id="js" name="skill"><option value="collector">Trained sample collector (phlebotomist)</option><option value="transport">Bike rider for pickups and deliveries</option><option value="driver">Van driver</option></select>
      <div class="row gap"><div class="grow"><label class="f" for="jv">Vehicle</label><select class="in" id="jv" name="vehicle"><option>Bike</option><option>Scooter</option><option>Van</option></select></div>
      <div class="grow"><label class="f" for="jvn">Vehicle number</label><input class="in" id="jvn" name="vehicle_no" placeholder="HR26 AB 1234"></div></div>
      <label class="f" for="ja">Area you live in</label><select class="in" id="ja" name="area">${(S.cfg ? S.cfg.areas : []).map(a => `<option>${esc(a.name)}</option>`).join('')}</select>
      <label class="f" for="jem">Email (optional)</label><input class="in" id="jem" name="email" type="email" autocomplete="email" placeholder="For your login details">
      <div class="sec">Documents</div><p class="tiny muted">Photos or PDFs. Our team checks them before your account is switched on.</p>
      <label class="f" for="jdl">Driving licence *</label><input class="in" type="file" id="jdl" name="dl" accept="image/*,.pdf" required>
      <label class="f" for="jrc">Vehicle RC (registration certificate) *</label><input class="in" type="file" id="jrc" name="rc" accept="image/*,.pdf" required>
      <label class="f" for="jins">Vehicle insurance</label><input class="in" type="file" id="jins" name="insurance" accept="image/*,.pdf">
      <label class="f" for="jad">Aadhaar</label><input class="in" type="file" id="jad" name="aadhaar" accept="image/*,.pdf">
      <input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
      <label class="f" for="jc">Training certificate or police verification</label><input class="in" type="file" id="jc" name="cert" accept="image/*,.pdf">
      <button class="btn green block mt" type="submit">Send application</button></form>
      <a class="btn plain block" href="#/signup">Back</a></div></div></div>`;
}
async function sendApplication() {
  const fd = new FormData($('#jf'));
  if (await act(() => api('POST', '/api/rider/apply', undefined, fd))) {
    $('#jf').outerHTML = '<div class="card hl mt"><h3>Application received</h3><p class="small">Our team has your documents and will call you within 2 working days to check them and arrange a short training. Your rider login comes after that.</p></div>';
  }
}
