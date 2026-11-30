'use strict';
/* GGN Medicine Delivery System — demo front end (no build step). */

const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const rupee = n => '₹' + Number(n || 0).toLocaleString('en-IN');
const fmtTime = ts => ts ? new Date(ts * 1000).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', timeZone: 'Asia/Kolkata' }) : '';
const fmtDate = d => d ? new Date(d + 'T00:00:00+05:30').toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'Asia/Kolkata' }) : '';
const LOGO = '<svg viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg"><rect width="48" height="48" rx="12" fill="#0E5E6F"/><path d="M24 8.5c-6.7 0-12.1 5.3-12.1 11.9 0 8.7 12.1 18.6 12.1 18.6s12.1-9.9 12.1-18.6C36.1 13.8 30.7 8.5 24 8.5z" fill="#fff"/><rect x="21.7" y="14.3" width="4.6" height="12.4" rx="1.2" fill="#15936B"/><rect x="17.8" y="18.2" width="12.4" height="4.6" rx="1.2" fill="#15936B"/></svg>';

const APP = new URLSearchParams(location.search).get('app');  // 'patient' | 'rider' inside the Android apps
const STORE = APP ? localStorage : sessionStorage;
if (APP) document.documentElement.classList.add('in-app');
const S = {
  token: STORE.getItem('ggn_token'),
  user: JSON.parse(STORE.getItem('ggn_user') || 'null'),
  cfg: null, timers: [], maps: {}, layers: {}, fitted: {}, keys: {}, W: null, qr: null,
};
const HOME = { patient: '#/p', rider: '#/r', lab: '#/lab', admin: '#/admin', distributor: '#/dist' };

function setSession(tok, user) {
  S.token = tok; S.user = user;
  STORE.setItem('ggn_token', tok); STORE.setItem('ggn_user', JSON.stringify(user));
}
function logout() { STORE.removeItem('ggn_token'); STORE.removeItem('ggn_user'); S.token = null; S.user = null; if (location.hash === '#/' || !location.hash) route(); else location.hash = '#/'; }

async function api(method, path, body, form) {
  const opt = { method, headers: {} };
  if (S.token) opt.headers.Authorization = 'Bearer ' + S.token;
  if (form) opt.body = form;
  else if (body !== undefined) { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
  const r = await fetch(path, opt);
  let data = null;
  try { data = await r.json(); } catch (e) { /* not json */ }
  if (r.status === 401 && S.token) { toast('Please log in again', 'err'); logout(); }
  if (!r.ok) throw new Error((data && data.error) || ('Something went wrong (' + r.status + ')'));
  return data;
}
function toast(msg, kind = 'ok') {
  const d = document.createElement('div');
  d.className = 'toast ' + kind; d.textContent = msg;
  $('#toast').appendChild(d); setTimeout(() => d.remove(), 4200);
}
async function act(fn, okMsg) {
  try { const r = await fn(); if (okMsg) toast(okMsg); return r || true; }
  catch (e) { toast(e.message, 'err'); return null; }
}
function modal(html, opts = {}) {
  const m = $('#modal');
  m.innerHTML = `<div class="mbg"><div class="mbox ${opts.wide ? 'wide' : ''}">${html}</div></div>`;
  m.classList.add('on');
  $('.mbg', m).addEventListener('click', e => { if (e.target.classList.contains('mbg') && !opts.sticky) closeModal(); });
  return $('.mbox', m);
}
function closeModal() {
  if (S.qr) { try { S.qr.stop().catch(() => {}); } catch (e) { /* ignore */ } S.qr = null; }
  if (S.maps.mmap) { S.maps.mmap.remove(); delete S.maps.mmap; delete S.layers.mmap; }
  const m = $('#modal'); m.classList.remove('on'); m.innerHTML = '';
}
function every(ms, fn) { fn(); S.timers.push(setInterval(fn, ms)); }
function clearPage() {
  S.timers.forEach(clearInterval); S.timers = [];
  Object.values(S.maps).forEach(m => { try { m.remove(); } catch (e) { /* ignore */ } });
  S.maps = {}; S.layers = {}; S.fitted = {}; S.keys = {};
  closeModal();
}

/* ------------------------------------------------------------ status helpers */
const ST = {
  PAYMENT_PENDING: ['Payment pending', 'amber'], BOOKED: ['Finding a rider', 'teal'], OFFERED: ['Offered to rider', 'teal'],
  ASSIGNED: ['Collector assigned', 'teal'], CONFIRMING: ['Confirming availability', 'amber'], CONFIRMED: ['Confirmed', 'teal'],
  UNREACHABLE: ['Patient not reachable', 'red'], EN_ROUTE: ['On the way', 'teal'], ARRIVED: ['Arrived', 'teal'],
  COLLECTED: ['Sample collected', 'green'], TO_LAB: ['On the way to lab', 'green'], DELIVERED: ['Delivered to lab', 'green'],
  REPORT_READY: ['Report ready', 'green'], CANCELLED: ['Cancelled', 'grey'],
};
const ST_T = { ...ST, ASSIGNED: ['Rider assigned', 'teal'], EN_ROUTE: ['Going to pickup', 'teal'], ARRIVED: ['At pickup', 'teal'], COLLECTED: ['Picked up', 'green'] };
const PAY = {
  paid: ['Paid', 'green'], pending: ['Payment pending', 'amber'], verifying: ['UPI awaiting bank match', 'amber'],
  cash_due: ['Cash on collection', 'grey'], cash_collected: ['Cash collected', 'green'], billed: ['Lab billing', 'grey'],
};
const pill = (s, type) => { const [l, c] = (type === 'transport' ? ST_T : ST)[s] || [s, 'grey']; return `<span class="pill ${c}">${esc(l)}</span>`; };
const payPill = s => { const [l, c] = PAY[s] || [s, 'grey']; return `<span class="pill ${c}">${esc(l)}</span>`; };
const PAY_M = { online: 'Online payment', upi_qr: 'UPI QR', cash: 'Cash on collection', lab_billing: 'Lab billing' };
const testsText = b => (b.tests || []).map(t => t.name).join(', ');
const slaText = b => b.sla_left_min == null ? '' : (b.sla_left_min >= 0 ? `${b.sla_left_min} min left` : `${-b.sla_left_min} min late`);

/* ------------------------------------------------------------ maps */
const GGN = [28.448, 77.068];
function mkMap(id, center = GGN, zoom = 13) {
  const el = document.getElementById(id);
  if (!el) return null;
  if (S.maps[id]) return S.maps[id];
  if (!window.L) { el.innerHTML = '<div class="map-off">Map could not load</div>'; return null; }
  const m = L.map(el, { zoomControl: true }).setView(center, zoom);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '© OpenStreetMap contributors' }).addTo(m);
  S.maps[id] = m; S.layers[id] = L.layerGroup().addTo(m);
  return m;
}
const dotIcon = (color, label = '') => L.divIcon({ className: '', html: `<div class="mk" style="background:${color}">${esc(label)}</div>`, iconSize: [22, 22], iconAnchor: [11, 11] });
const pinIcon = (color, txt = '') => L.divIcon({ className: '', html: `<div class="pin" style="--c:${color}"><span>${esc(txt)}</span></div>`, iconSize: [30, 40], iconAnchor: [15, 36] });
function drawMap(id, items, line) {
  const m = S.maps[id]; const g = S.layers[id];
  if (!m || !g) return;
  g.clearLayers();
  const pts = [];
  items.forEach(it => {
    if (it.lat == null) return;
    const mk = L.marker([it.lat, it.lng], { icon: it.pin ? pinIcon(it.color, it.label) : dotIcon(it.color, it.label) });
    if (it.tip) mk.bindTooltip(it.tip);
    mk.addTo(g); pts.push([it.lat, it.lng]);
  });
  if (line && line.length === 2 && line[0] && line[1]) L.polyline(line, { color: '#0E5E6F', weight: 4, dashArray: '8 8', opacity: .8 }).addTo(g);
  if (!S.fitted[id] && pts.length) {
    if (pts.length === 1) m.setView(pts[0], 15); else m.fitBounds(pts, { padding: [36, 36], maxZoom: 16 });
    S.fitted[id] = true;
  }
}

/* ------------------------------------------------------------ shells */
function patientNav(on) {
  const a = (h, i, l, k) => `<a href="${h}" class="${k === on ? 'on' : ''}"><span class="i">${i}</span>${l}</a>`;
  return `<nav class="m-nav">${a('#/p', '⌂', 'Home', 'home')}${a('#/p/book', '+', 'Book', 'book')}${a('#/p#reports', '▤', 'Reports', 'rep')}${APP ? '' : '<a href="#/" ><span class="i">⇄</span>Demo</a>'}</nav>`;
}
function sideGuide(role) {
  const tips = {
    patient: ['Book a home collection for yourself or Sunita (mother).', 'Pick Home in Sector 45. Try adding a new address in Manesar to see the “not covered” check.',
      'Choose a slot. Full slots are struck through.', 'Pay online (demo gateway), by UPI QR + UTR, or cash.',
      'Open the rider app (Deepak) in another tab to accept the job and watch the collector move on the map.'],
    rider: ['New job offers appear with a countdown. Accept before it runs out or it moves to the next rider.',
      'Confirm the patient by masked call, then start the trip. The map moves in fast-forward.',
      '“Arrived” unlocks only within 150 m of the confirmed address.', 'Ask the patient for the verification code, scan or type the box ID (try BX-2210) and the tube count.',
      'Head to the lab and show the handover OTP to lab staff.'],
  };
  const links = [['Patient · Ankit', '9810000001'], ['Rider · Deepak', '9810000014'], ['Rider · Amit', '9810000011'],
    ['Lab · Partner Lab A', '9810000101'], ['Admin', '9810000999']];
  return `<div class="side-card"><h4>How to demo</h4><ol>${(tips[role] || []).map(t => `<li>${esc(t)}</li>`).join('')}</ol></div>
  <div class="side-card"><h4>Open another role in a new tab</h4>${links.map(([l, p]) => `<div><a href="#/go/${p}" target="_blank" rel="opener">${esc(l)} ↗</a></div>`).join('')}
  <p class="tiny muted mt">Each tab keeps its own login, so you can run patient, rider, lab and admin side by side.</p></div>
  <div class="side-card tiny muted">Demo data only. No real payments, calls or SMS are made. Rider movement is simulated.</div>`;
}
function mobileShell(title, sub, body, opts = {}) {
  return `<div class="m-wrap"><div class="m-shell">
    <header class="m-top"><div class="row"><div class="brand-s">${LOGO}<div><div class="t">${esc(title)}</div><div class="s">${esc(sub || '')}</div></div></div>
    <div class="row gap">${opts.right || ''}<button class="icon-btn" title="Log out" onclick="logout()">Log out</button></div></div>${opts.extra || ''}</header>
    <main class="m-body">${body}</main>${opts.nav || ''}</div>
    <aside class="m-side">${sideGuide(opts.role)}</aside></div>`;
}
function deskShell(base, title, tabs, active, body) {
  return `<div class="d-wrap"><aside class="d-side"><div class="d-brand">${LOGO}<div><b>GGN</b><span>${esc(title)}</span></div></div>
    <nav>${tabs.map(([k, l]) => `<a href="#/${base}${k ? '/' + k : ''}" class="${k === active ? 'on' : ''}">${esc(l)}</a>`).join('')}</nav>
    <div class="d-user"><div><b>${esc(S.user.name)}</b></div><button class="btn sm ghost" onclick="logout()">Log out</button><a href="#/">Demo home</a></div></aside>
    <main class="d-main">${body}</main></div>`;
}

/* ------------------------------------------------------------ router */
const routes = [
  [/^#?\/?$/, landing], [/^#\/go\/(\d+)$/, goLogin],
  [/^#\/p(?:#reports)?$/, patientHome, 'patient'], [/^#\/p\/book$/, bookWizard, 'patient'], [/^#\/p\/b\/(\d+)$/, patientBooking, 'patient'],
  [/^#\/r$/, riderHome, 'rider'], [/^#\/r\/j\/(\d+)$/, riderJob, 'rider'],
  [/^#\/lab(?:\/(\w+))?$/, labPage, 'lab'], [/^#\/admin(?:\/(\w+))?$/, adminPage, 'admin'], [/^#\/dist$/, distPage, 'distributor'],
];
async function route() {
  clearPage();
  const h = location.hash || '#/';
  for (const [re, fn, role] of routes) {
    const m = h.match(re);
    if (!m) continue;
    if (APP && S.user && S.user.role !== APP) { logout(); return; }
    if (role && (!S.user || S.user.role !== role)) { location.hash = S.user ? HOME[S.user.role] : '#/'; return; }
    if (!S.cfg) S.cfg = await api('GET', '/api/config').catch(() => null);
    window.scrollTo(0, 0);
    return fn(...m.slice(1));
  }
  location.hash = '#/';
}
window.addEventListener('hashchange', route);

/* ------------------------------------------------------------ landing & login */
async function landing() {
  if (APP) return appLogin();
  const acc = await api('GET', '/api/demo/accounts').catch(() => []);
  const by = p => acc.find(a => a.phone === p);
  const card = (p, tag, desc) => {
    const u = by(p); if (!u) return '';
    return `<div class="rcard"><div class="rtag">${esc(tag)}</div><h3>${esc(u.name)}</h3><p>${esc(desc)}</p>
      <button class="btn" onclick="demoLogin('${u.phone}')">Open</button>
      <a class="small" href="#/go/${u.phone}" target="_blank" rel="opener">Open in a new tab ↗</a></div>`;
  };
  const cont = S.user ? `<div class="note mt">You are logged in as <b>${esc(S.user.name)}</b>. <a href="${HOME[S.user.role]}">Continue →</a></div>` : '';
  $('#app').innerHTML = `<div class="land">
   <div class="hero"><div class="hero-logo">${LOGO}<div><div class="k">Live demo · Gurugram</div></div></div>
     <h1>GGN Medicine Delivery System</h1>
     <p>One shared network of trained sample collectors, riders and vehicles for many labs and clinics: patient booking with a confirmed address, smart dispatch, verified sample handover, and live control for the operations team.</p>
     <span class="badge">Patient app · Rider app · Lab panel · Admin panel · Distributor</span></div>
   ${cont}
   <h2 class="mt2">Open a role</h2>
   <div class="rgrid">
     ${card('9810000001', 'Patient app', 'Book home sample collection for yourself or family, pay, track the collector live and download reports.')}
     ${card('9810000014', 'Rider app · collector', 'Trained collector near Sector 45 who receives new job offers. Accept, confirm, collect and hand over.')}
     ${card('9810000011', 'Rider app · on a trip', 'Collector already driving to a patient in Sector 56. Mark arrival when within 150 m.')}
     ${card('9810000016', 'Rider app · transport', 'Transport rider with a clinic-to-lab pickup of packed samples.')}
     ${card('9810000101', 'Lab panel', 'Partner Lab A: receive samples with QR and OTP, upload reports, request pickups, edit tests and prices.')}
     ${card('9810000999', 'Super Admin', 'Live map, alerts, manual assignment, UPI verification, riders, settings and daily summary.')}
     ${card('9810000201', 'Distributor', 'Basic dashboard to track pickups and deliveries.')}
   </div>
   <h2 class="mt2">Try the full flow</h2>
   <div class="flow">
     <div class="st"><b>1</b><div><b>Patient books</b></div><div class="small muted">Ankit books for his mother at Home, Sector 45 and pays.</div></div>
     <div class="st"><b>2</b><div><b>Rider accepts</b></div><div class="small muted">Deepak gets the offer, confirms by masked call and starts the trip.</div></div>
     <div class="st"><b>3</b><div><b>Collection</b></div><div class="small muted">Geo-checked arrival, patient’s code, box QR, tube count and photo.</div></div>
     <div class="st"><b>4</b><div><b>Lab receipt</b></div><div class="small muted">Lab scans the box, enters the OTP and count, then uploads the report.</div></div>
     <div class="st"><b>5</b><div><b>Admin watches</b></div><div class="small muted">Live map, alerts for delays and pending payments, reassignment.</div></div>
   </div>
   <div class="card mt2" style="max-width:460px"><h3>Or log in with a mobile number</h3>
     <div id="otpbox"><label class="f">Mobile number</label><input class="in" id="ph" inputmode="numeric" maxlength="10" placeholder="10-digit mobile number">
     <button class="btn block mt" onclick="reqOtp()">Get OTP</button></div>
     <p class="tiny muted mt">New numbers are registered as patients. The OTP is shown on screen in this demo instead of SMS.</p></div>
   <div class="foot">Demo by Pytech Digital Private Limited · demo data only; no real payments, calls or messages.</div></div>`;
}
async function appLogin() {
  if (S.user && S.user.role === APP) { location.hash = HOME[APP]; return; }
  const rider = APP === 'rider';
  const acc = await api('GET', '/api/demo/accounts').catch(() => []);
  const demos = rider ? acc.filter(a => a.role === 'rider') : acc.filter(a => a.role === 'patient');
  $('#app').innerHTML = `<div class="m-wrap"><div class="m-shell" style="background:#fff">
    <div class="app-hero ${rider ? 'rider' : ''}">${LOGO}<h1>GGN ${rider ? 'Rider' : 'Patient'}</h1>
      <p>${rider ? 'Jobs, pickups and handovers for the GGN field team in Gurugram.' : 'Home sample collection in Gurugram, booked in a minute.'}</p></div>
    <div class="m-body">
      <div id="otpbox"><label class="f">Mobile number</label><input class="in" id="ph" inputmode="numeric" maxlength="10" placeholder="10-digit mobile number">
      <button class="btn block mt ${rider ? 'green' : ''}" onclick="reqOtp()">Get OTP</button></div>
      <div class="sec">Demo accounts</div>
      ${demos.map(u => `<button class="card bcard" style="width:100%;text-align:left;cursor:pointer" onclick="demoLogin('${u.phone}')"><div class="row"><div><b>${esc(u.name)}</b><div class="small muted">${esc(rider ? (u.title || 'Rider') : 'Patient')} · ${esc(u.phone)}</div></div><span class="pill teal">Use</span></div></button>`).join('')}
      <p class="tiny muted mt">Demo app by Pytech Digital. OTPs are shown on screen; no real payments, calls or SMS.</p>
    </div></div></div>`;
}
async function demoLogin(phone) {
  const acc = await api('GET', '/api/demo/accounts').catch(() => []);
  const u = acc.find(a => a.phone === String(phone)) || acc.find(a => String(a.id) === String(phone));
  if (!u) { toast('Demo account not found', 'err'); return; }
  const r = await act(() => api('POST', '/api/auth/demo-login', { user_id: u.id }));
  if (!r) return;
  setSession(r.token, r.user); location.hash = HOME[r.user.role];
}
function goLogin(phone) { demoLogin(phone); }
async function reqOtp() {
  const phone = $('#ph').value.trim();
  const r = await act(() => api('POST', '/api/auth/request-otp', { phone }));
  if (!r) return;
  $('#otpbox').innerHTML = `<div class="demo-help">Demo OTP for ${esc(r.phone)}: <b>${esc(r.demo_otp)}</b> (sent by SMS in the real app)</div>
    ${r.registered ? '' : '<label class="f">Your name</label><input class="in" id="nm" placeholder="Full name">'}
    <label class="f">Enter OTP</label><input class="in big" id="otp" inputmode="numeric" maxlength="6">
    <button class="btn block mt" onclick="verifyOtp('${esc(r.phone)}')">Verify and continue</button>`;
}
async function verifyOtp(phone) {
  const nm = $('#nm');
  const r = await act(() => api('POST', '/api/auth/verify-otp', { phone, otp: $('#otp').value, name: nm ? nm.value : '' }));
  if (!r) return;
  if (APP && r.user.role !== APP) { toast(APP === 'rider' ? 'This number is not registered as a rider' : 'Please use the GGN Rider app for this number', 'err'); return; }
  setSession(r.token, r.user); location.hash = HOME[r.user.role];
}

/* ------------------------------------------------------------ patient */
function bookingCard(b) {
  return `<a class="card bcard" href="#/p/b/${b.id}"><div class="row"><b>${esc(b.code)}</b>${pill(b.status)}</div>
    <div class="small muted mt">${esc(b.patient_name)} · ${fmtDate(b.slot_date)}, ${esc(b.slot)}</div>
    <div class="small">${esc(testsText(b))}</div></a>`;
}
async function patientHome() {
  $('#app').innerHTML = mobileShell('GGN', 'Hi ' + S.user.name.split(' ')[0], '<div id="ph">Loading…</div>', { nav: patientNav('home'), role: 'patient' });
  every(5000, async () => {
    const d = await api('GET', '/api/patient/home').catch(() => null);
    if (!d || !$('#ph')) return;
    S.home = d;
    const active = d.bookings.filter(b => !['DELIVERED', 'REPORT_READY', 'CANCELLED'].includes(b.status));
    const reports = d.bookings.filter(b => b.status === 'REPORT_READY');
    const past = d.bookings.filter(b => ['DELIVERED', 'CANCELLED'].includes(b.status));
    $('#ph').innerHTML = `
      <div class="card" style="background:linear-gradient(135deg,#0E5E6F,#15936B);color:#fff;border:0">
        <h3 style="font-size:18px">Home sample collection</h3>
        <p class="small" style="opacity:.9;margin:4px 0 12px">Trained collector at your door. Covered across ${S.cfg ? S.cfg.sectors.filter(s => s.active).length : ''} Gurugram areas.</p>
        <a class="btn block" style="background:#fff;color:#0E5E6F;border-color:#fff" href="#/p/book">Book now</a></div>
      <div class="sec">Active bookings</div>${active.length ? active.map(bookingCard).join('') : '<div class="card small muted">No active bookings.</div>'}
      <div class="sec" id="reports">Reports</div>
      ${reports.length ? reports.map(b => `<div class="card"><div class="row"><div><b>${esc(b.patient_name)}</b><div class="small muted">${esc(testsText(b))}</div><div class="tiny muted">${esc(b.lab ? b.lab.name : '')} · ${esc(b.code)}</div></div>
        <a class="btn sm" href="/report/${esc(b.code)}" target="_blank">View</a></div></div>`).join('') : '<div class="card small muted">Reports appear here when the lab uploads them.</div>'}
      ${past.length ? '<div class="sec">Past bookings</div>' + past.map(bookingCard).join('') : ''}
      <div class="sec">Family members</div>
      <div class="card">${d.members.map(m => `<span class="chip">${esc(m.name)}<small>${esc(m.relation)}${m.age ? ', ' + m.age : ''}</small></span>`).join('')}
        <button class="chip" onclick="addMemberModal()">+ Add member</button></div>
      <div class="sec">Saved addresses</div>
      ${d.addresses.map(a => `<div class="card"><b>${esc(a.label)}</b> · ${esc(a.sector)}<div class="small muted">${esc([a.house, a.floor, a.landmark].filter(Boolean).join(', '))}</div></div>`).join('')}
      <button class="btn ghost block mt" onclick="addAddressModal()">+ Add address</button>`;
    if (location.hash.endsWith('#reports') && !S.keys.scrolled) { S.keys.scrolled = 1; const r = $('#reports'); if (r) r.scrollIntoView(); }
  });
}
function addMemberModal(after) {
  modal(`<h3>Add family member</h3>
    <label class="f">Name</label><input class="in" id="mn" placeholder="Full name">
    <label class="f">Relation</label><select class="in" id="mr"><option>Mother</option><option>Father</option><option>Spouse</option><option>Son</option><option>Daughter</option><option>Other</option></select>
    <label class="f">Age</label><input class="in" id="ma" inputmode="numeric" maxlength="3">
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="msave">Save</button></div>`);
  $('#msave').onclick = async () => {
    const r = await act(() => api('POST', '/api/patient/members', { name: $('#mn').value, relation: $('#mr').value, age: parseInt($('#ma').value) || null }), 'Family member added');
    if (r) { closeModal(); if (after) after(r); else route(); }
  };
}
function addAddressModal(after) {
  const secs = (S.cfg ? S.cfg.sectors : []);
  modal(`<h3>Add pickup address</h3>
    <p class="small muted">Tap the map to drop a pin at the door. The collector goes to this pin, not to the phone’s location.</p>
    <div class="row gap"><select class="in" id="asec"><option value="">Jump to an area…</option>${secs.map(s => `<option value="${s.lat},${s.lng}">${esc(s.name)}${s.active ? '' : ' (not covered)'}</option>`).join('')}</select>
      <button class="btn sm ghost nowrap" id="aloc">Use my location</button></div>
    <div id="mmap" class="map mt" style="height:230px"></div>
    <div id="asv" class="mt small muted">No pin yet.</div>
    <div class="row gap"><div class="grow"><label class="f">House / flat no. *</label><input class="in" id="ah" placeholder="e.g. House 21"></div>
      <div class="grow"><label class="f">Floor</label><input class="in" id="af" placeholder="e.g. 1st floor"></div></div>
    <label class="f">Landmark</label><input class="in" id="al" placeholder="e.g. Near park gate">
    <label class="f">Save as</label><div id="alb"><span class="chip on" data-v="Home">Home</span><span class="chip" data-v="Parents">Parents</span><span class="chip" data-v="Work">Work</span><span class="chip" data-v="Other">Other</span></div>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="asave">Save address</button></div>`, { wide: true });
  let pin = null, mk = null, label = 'Home';
  $('#alb').onclick = e => { const c = e.target.closest('.chip'); if (!c) return; label = c.dataset.v; [...$('#alb').children].forEach(x => x.classList.toggle('on', x === c)); };
  setTimeout(() => {
    const m = mkMap('mmap', GGN, 13);
    if (!m) return;
    const place = async (lat, lng) => {
      pin = { lat, lng };
      if (mk) mk.setLatLng([lat, lng]); else mk = L.marker([lat, lng], { icon: pinIcon('#15936B', '⌂') }).addTo(m);
      const sv = await api('GET', `/api/serviceable?lat=${lat}&lng=${lng}`).catch(() => null);
      if (sv) $('#asv').innerHTML = sv.ok ? `<span class="pill green">Covered</span> ${esc(sv.message)}` : `<span class="pill red">Not covered</span> ${esc(sv.message)}`;
      pin.ok = sv && sv.ok;
    };
    m.on('click', e => place(e.latlng.lat, e.latlng.lng));
    $('#asec').onchange = e => { if (!e.target.value) return; const [la, ln] = e.target.value.split(',').map(Number); m.setView([la, ln], 16); place(la + 0.0004, ln + 0.0003); };
    $('#aloc').onclick = () => {
      if (!navigator.geolocation) return toast('Location is not available on this device', 'err');
      navigator.geolocation.getCurrentPosition(p => { m.setView([p.coords.latitude, p.coords.longitude], 16); place(p.coords.latitude, p.coords.longitude); },
        () => toast('Location permission denied. Drop a pin on the map instead.', 'err'), { timeout: 8000 });
    };
  }, 50);
  $('#asave').onclick = async () => {
    if (!pin) return toast('Drop a pin on the map first', 'err');
    const r = await act(() => api('POST', '/api/patient/addresses', { lat: pin.lat, lng: pin.lng, house: $('#ah').value, floor: $('#af').value, landmark: $('#al').value, label }), 'Address saved');
    if (r) { closeModal(); if (after) after(r); else route(); }
  };
}

/* ---- booking wizard */
function wizStep(n, title, body, canNext, nextLabel = 'Next') {
  const bar = [1, 2, 3, 4, 5].map(i => `<div style="flex:1;height:4px;border-radius:4px;background:${i <= n ? '#15936B' : '#D5DDE3'}"></div>`).join('');
  return `<div class="row gap mb">${bar}</div><div class="small muted">Step ${n} of 5</div><h2 style="font-size:19px;margin:4px 0 12px">${esc(title)}</h2>
    ${body}<div class="row mt2"><button class="btn ghost" onclick="wizBack()" ${n === 1 ? 'disabled' : ''}>Back</button>
    <button class="btn green" onclick="wizNext()" ${canNext ? '' : 'disabled'}>${esc(nextLabel)}</button></div>`;
}
async function bookWizard() {
  const home = await api('GET', '/api/patient/home').catch(() => null);
  if (!home) return;
  S.home = home;
  const d0 = S.cfg.today;
  S.W = S.W && S.W.uid === S.user.id ? S.W : { uid: S.user.id, step: 1, member_id: null, address_id: null, lab_id: null, tests: new Set(), date: d0, slot: null, main: S.user.phone, alt: '', pay: 'online' };
  S.W.step = 1;
  $('#app').innerHTML = mobileShell('Book home collection', 'GGN · Gurugram', '<div id="wz"></div>', { nav: patientNav('book'), role: 'patient' });
  renderWiz();
}
async function renderWiz() {
  const W = S.W, h = S.home, el = $('#wz');
  if (!el) return;
  if (W.step === 1) {
    el.innerHTML = wizStep(1, 'Who is this for?', `<div class="col">${h.members.map(m => `<label class="chk ${W.member_id === m.id ? 'on' : ''}"><input type="radio" name="mem" ${W.member_id === m.id ? 'checked' : ''} onchange="S.W.member_id=${m.id};renderWiz()">
      <div><b>${esc(m.name)}</b><div class="small muted">${esc(m.relation)}${m.age ? ' · ' + m.age + ' yrs' : ''}</div></div></label>`).join('')}
      <button class="btn ghost" onclick="addMemberModal(async m=>{S.home=await api('GET','/api/patient/home');S.W.member_id=m.id;renderWiz()})">+ Add family member</button></div>`, !!W.member_id);
  } else if (W.step === 2) {
    el.innerHTML = wizStep(2, 'Pickup address', '<div id="addrs" class="col">Checking coverage…</div>', false);
    const rows = await Promise.all(h.addresses.map(async a => ({ a, sv: await api('GET', `/api/serviceable?lat=${a.lat}&lng=${a.lng}`).catch(() => ({ ok: false })) })));
    W.addrOk = {};
    rows.forEach(({ a, sv }) => { W.addrOk[a.id] = sv.ok; });
    el.innerHTML = wizStep(2, 'Pickup address', `<div class="col">${rows.map(({ a, sv }) => `<label class="chk ${W.address_id === a.id ? 'on' : ''}"><input type="radio" name="ad" ${W.address_id === a.id ? 'checked' : ''} onchange="S.W.address_id=${a.id};renderWiz()">
      <div class="grow"><div class="row"><b>${esc(a.label)} · ${esc(a.sector || '')}</b>${sv.ok ? '<span class="pill green">Covered</span>' : '<span class="pill red">Not covered</span>'}</div>
      <div class="small muted">${esc([a.house, a.floor, a.landmark].filter(Boolean).join(', '))}</div></div></label>`).join('')}
      <button class="btn ghost" onclick="addAddressModal(async a=>{S.home=await api('GET','/api/patient/home');S.W.address_id=a.id;renderWiz()})">+ Add new address with map pin</button>
      <div class="note small">The collector goes to this confirmed address even if the person booking is somewhere else.</div></div>`, !!(W.address_id && W.addrOk[W.address_id]));
  } else if (W.step === 3) {
    const addr = h.addresses.find(a => a.id === W.address_id);
    const labs = S.cfg.labs.map(l => ({ ...l, d: addr ? hav(addr.lat, addr.lng, l.lat, l.lng) : 0 })).sort((a, b) => a.d - b.d);
    if (!W.lab_id) W.lab_id = labs[0].id;
    const tests = await api('GET', `/api/labs/${W.lab_id}/tests`).catch(() => []);
    W.testRows = tests;
    const total = tests.filter(t => W.tests.has(t.id)).reduce((s, t) => s + t.price, 0);
    el.innerHTML = wizStep(3, 'Lab and tests', `<label class="f">Partner lab</label><div>${labs.map(l => `<span class="chip ${W.lab_id === l.id ? 'on' : ''}" onclick="S.W.lab_id=${l.id};S.W.tests=new Set();renderWiz()">${esc(l.name)}<small>${esc(l.sector)} · ${l.d.toFixed(1)} km</small></span>`).join('')}</div>
      <label class="f">Tests (demo prices)</label><div class="col">${tests.map(t => `<label class="chk ${W.tests.has(t.id) ? 'on' : ''}"><input type="checkbox" ${W.tests.has(t.id) ? 'checked' : ''} onchange="S.W.tests.has(${t.id})?S.W.tests.delete(${t.id}):S.W.tests.add(${t.id});renderWiz()">
        <div class="grow row"><div><b>${esc(t.name)}</b><div>${t.fasting ? '<span class="pill amber">Fasting needed</span>' : '<span class="pill green">No fasting</span>'}</div></div><b>${rupee(t.price)}</b></div></label>`).join('')}</div>
      <div class="row mt"><span class="muted">Tests total</span><b>${rupee(total)}</b></div>`, W.tests.size > 0);
  } else if (W.step === 4) {
    const addr = h.addresses.find(a => a.id === W.address_id);
    const days = [...Array(5)].map((_, i) => { const d = new Date(S.cfg.today + 'T00:00:00+05:30'); d.setDate(d.getDate() + i); return d.toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' }); });
    const sl = await api('GET', `/api/slots?date=${W.date}&sector=${encodeURIComponent(addr.sector)}`).catch(() => []);
    if (W.date === days[0] && !W.autoDay && sl.length && sl.every(s => s.full || s.past)) { W.autoDay = true; W.date = days[1]; return renderWiz(); }
    if (W.slot && !sl.find(s => s.slot === W.slot && !s.full && !s.past)) W.slot = null;
    el.innerHTML = wizStep(4, 'Date and time slot', `<label class="f">Date</label><div>${days.map(d => `<span class="chip ${W.date === d ? 'on' : ''}" onclick="S.W.date='${d}';renderWiz()">${i18nDay(d)}</span>`).join('')}</div>
      <label class="f">Slot · ${esc(addr.sector)}</label><div>${sl.map(s => {
        const off = s.full || s.past; const left = s.capacity - s.booked;
        return `<span class="chip ${W.slot === s.slot ? 'on' : ''} ${off ? 'off' : ''}" ${off ? '' : `onclick="S.W.slot='${s.slot}';renderWiz()"`}>${esc(s.slot)}<small>${s.past ? 'passed' : s.full ? 'full' : left + ' left'}</small></span>`;
      }).join('')}</div>
      <div class="note small mt">Each slot holds only as many visits as riders in the area can serve, so slots never get overbooked.</div>`, !!W.slot);
  } else if (W.step === 5) {
    const m = h.members.find(x => x.id === W.member_id), a = h.addresses.find(x => x.id === W.address_id);
    const lab = S.cfg.labs.find(l => l.id === W.lab_id);
    const sel = (W.testRows || []).filter(t => W.tests.has(t.id));
    const total = sel.reduce((s, t) => s + t.price, 0);
    const fasting = sel.some(t => t.fasting);
    el.innerHTML = wizStep(5, 'Contacts and payment', `
      <div class="card"><div class="kv"><div>Patient</div><div><b>${esc(m.name)}</b></div><div>Address</div><div>${esc(a.label)} · ${esc(a.sector)}<div class="small muted">${esc([a.house, a.floor, a.landmark].filter(Boolean).join(', '))}</div></div>
        <div>Lab</div><div>${esc(lab.name)}</div><div>Slot</div><div>${fmtDate(W.date)}, ${esc(W.slot)}</div><div>Tests</div><div>${sel.map(t => esc(t.name)).join(', ')}</div></div>
        ${fasting ? '<div class="note amber small mt">Fasting needed. We will remind you the evening before.</div>' : ''}</div>
      <label class="f">Main contact number</label><input class="in" id="cm" value="${esc(W.main)}" inputmode="numeric" maxlength="10" oninput="S.W.main=this.value">
      <label class="f">Alternate number (called if main is not reachable)</label><input class="in" id="ca" value="${esc(W.alt)}" inputmode="numeric" maxlength="10" placeholder="Optional" oninput="S.W.alt=this.value">
      <label class="f">Payment</label><div class="col">
        ${[['online', 'Pay online', 'Cards, UPI, net banking (demo gateway)'], ['upi_qr', 'UPI QR', 'Scan, pay, then enter the UTR; verified by Admin'], ['cash', 'Cash on collection', 'Pay the collector at your door']].map(([v, l, s]) =>
          `<label class="chk ${W.pay === v ? 'on' : ''}"><input type="radio" name="pm" ${W.pay === v ? 'checked' : ''} onchange="S.W.pay='${v}';renderWiz()"><div><b>${l}</b><div class="small muted">${s}</div></div></label>`).join('')}</div>
      <div class="card mt"><div class="row small"><span>Tests</span><span>${rupee(total)}</span></div><div class="row small"><span>Home collection</span><span>Free</span></div>
        <div class="row small"><span>Convenience fee</span><span>₹0</span></div><div class="row mt"><b>Total</b><b>${rupee(total)}</b></div>
        <div class="tiny muted mt">All fees are shown before you pay. Nothing is added later.</div></div>`, true, 'Confirm booking');
  }
}
function i18nDay(d) { return fmtDate(d); }
function hav(a, b, c, d) { const r = 6371, p = Math.PI / 180; const x = Math.sin((c - a) * p / 2) ** 2 + Math.cos(a * p) * Math.cos(c * p) * Math.sin((d - b) * p / 2) ** 2; return 2 * r * Math.asin(Math.sqrt(x)); }
function wizBack() { if (S.W.step > 1) { S.W.step--; renderWiz(); } }
async function wizNext() {
  const W = S.W;
  if (W.step < 5) { W.step++; return renderWiz(); }
  const r = await act(() => api('POST', '/api/bookings', {
    member_id: W.member_id, address_id: W.address_id, lab_id: W.lab_id, test_ids: [...W.tests], date: W.date, slot: W.slot,
    contact_main: W.main, contact_alt: W.alt, pay_method: W.pay,
  }));
  if (!r) return;
  S.W = null;
  if (r.pay_method === 'online') payModal(r);
  else if (r.pay_method === 'upi_qr') upiModal(r);
  else { toast('Booking confirmed: ' + r.code); location.hash = '#/p/b/' + r.id; }
}
function payModal(b) {
  modal(`<h3>Complete payment</h3><div class="gw"><div class="gh"><b>Demo payment gateway</b><span>${rupee(b.amount)}</span></div>
    <div class="gb"><p class="small muted">This stands in for Razorpay checkout. No real money moves.</p>
    <div class="kv"><div>Booking</div><div>${esc(b.code)}</div><div>Pay to</div><div>GGN Medicine Delivery System</div></div>
    <button class="btn green block mt" id="pyes">Pay ${rupee(b.amount)}</button><button class="btn plain block" id="pno">Simulate a failed payment</button></div></div>`, { sticky: true });
  $('#pyes').onclick = async () => { const r = await act(() => api('POST', `/api/bookings/${b.id}/pay`, { result: 'success' }), 'Payment verified'); if (r) { closeModal(); location.hash = '#/p/b/' + b.id; } };
  $('#pno').onclick = async () => { await act(() => api('POST', `/api/bookings/${b.id}/pay`, { result: 'failed' })); toast('Payment failed. You can retry from the booking page.', 'err'); closeModal(); location.hash = '#/p/b/' + b.id; };
}
function upiModal(b) {
  modal(`<h3>Pay by UPI QR</h3><p class="small muted">Scan with any UPI app and pay ${rupee(b.amount)}. Then enter the 12-digit UTR from your UPI app.</p>
    <div class="qrbox" id="upiqr"></div><div class="demo-help center">Demo QR. It is not linked to any UPI account.</div>
    <label class="f">UTR / reference number</label><input class="in" id="utr" inputmode="numeric" maxlength="12" placeholder="12-digit UTR">
    <button class="btn plain sm" onclick="$('#utr').value=String(Date.now()).slice(-12)">Fill a demo UTR</button>
    <button class="btn green block mt" id="usub">Submit UTR</button>`, { sticky: true });
  try { new QRCode($('#upiqr'), { text: 'GGN DEMO QR - NOT A PAYMENT - ' + b.code, width: 170, height: 170 }); } catch (e) { /* ignore */ }
  $('#usub').onclick = async () => { const r = await act(() => api('POST', `/api/bookings/${b.id}/pay`, { utr: $('#utr').value }), 'UTR submitted; Admin will verify'); if (r) { closeModal(); location.hash = '#/p/b/' + b.id; } };
}

/* ---- patient booking detail */
const P_STEPS = ['Booked', 'Collector assigned', 'Availability confirmed', 'On the way', 'Arrived', 'Sample collected', 'Delivered to lab', 'Report ready'];
const P_IDX = { PAYMENT_PENDING: 0, BOOKED: 0, OFFERED: 0, ASSIGNED: 1, CONFIRMING: 1, UNREACHABLE: 1, CONFIRMED: 2, EN_ROUTE: 3, ARRIVED: 4, COLLECTED: 5, TO_LAB: 5, DELIVERED: 6, REPORT_READY: 7 };
async function patientBooking(id) {
  $('#app').innerHTML = mobileShell('Booking', '', `<div id="bh"></div><div id="bmapw" class="mt"><div id="bmap" class="map"></div><div id="beta" class="small muted mt"></div></div>
    <div id="bact" class="mt"></div><div class="sec">Progress</div><div class="card"><ul class="steps" id="bsteps"></ul></div>
    <div id="bchatw"></div><div class="sec">Activity</div><div class="card log" id="blog"></div><div id="bpay"></div>`, { nav: patientNav(''), role: 'patient' });
  mkMap('bmap');
  every(3000, async () => {
    const b = await api('GET', '/api/bookings/' + id).catch(() => null);
    if (!b || !$('#bh')) return;
    $('.m-top .s').textContent = b.code;
    $('#bh').innerHTML = `<div class="card"><div class="row"><div><div class="small muted">${esc(b.code)}</div><h3 style="font-size:17px">${esc(b.patient_name)}</h3></div>${pill(b.status)}</div>
      <div class="small mt">${fmtDate(b.slot_date)}, ${esc(b.slot)} · ${esc(b.lab ? b.lab.name : '')}</div><div class="small muted">${esc(testsText(b))}</div>
      <div class="small muted">${esc(b.addr)}, ${esc(b.sector)}</div></div>`;
    const idx = P_IDX[b.status] ?? 0;
    $('#bsteps').innerHTML = b.status === 'CANCELLED' ? '<li>Booking cancelled</li>' : P_STEPS.map((s, i) => `<li class="${i < idx || (i === idx && i === 7) ? 'done' : i === idx ? 'cur' : ''}"><span class="b">${i < idx || (i === idx && i === 7) ? '✓' : ''}</span>${esc(s)}</li>`).join('');
    const r = b.rider;
    const items = [{ lat: b.lat, lng: b.lng, color: '#15936B', label: '⌂', pin: true, tip: 'Pickup address' }];
    if (r && ['ASSIGNED', 'CONFIRMING', 'CONFIRMED', 'EN_ROUTE', 'ARRIVED', 'COLLECTED', 'TO_LAB'].includes(b.status)) items.push({ lat: r.lat, lng: r.lng, color: '#0E5E6F', label: '🏍', tip: r.name });
    if (['COLLECTED', 'TO_LAB', 'DELIVERED', 'REPORT_READY'].includes(b.status) && b.lab) items.push({ lat: b.lab.lat, lng: b.lab.lng, color: '#C2410C', label: 'L', pin: true, tip: b.lab.name });
    const line = r && b.status === 'EN_ROUTE' ? [[r.lat, r.lng], [b.lat, b.lng]] : r && b.status === 'TO_LAB' ? [[r.lat, r.lng], [b.lab.lat, b.lab.lng]] : null;
    drawMap('bmap', items, line);
    $('#beta').innerHTML = r && r.eta_min && b.status === 'EN_ROUTE' ? `<b>${esc(r.name)}</b> is about <b>${r.eta_min} min</b> away (${r.dist_km} km)` : r && b.status === 'TO_LAB' ? `Sample on the way to ${esc(b.lab.name)} · about ${r.eta_min} min` : '';
    const key = [b.status, b.pay_status, b.rating, !!b.report].join('|');
    if (S.keys.bact !== key) { S.keys.bact = key; $('#bact').innerHTML = patientAction(b); }
    const live = $('#bcode-live'); if (live && r) live.textContent = r.eta_min ? `${r.eta_min} min away` : '';
    if (r && !['CANCELLED'].includes(b.status)) {
      if (!$('#bchat')) $('#bchatw').innerHTML = `<div class="sec">Chat with collector</div><div class="card"><div class="chat" id="bchat"></div>
        <div class="row gap mt"><input class="in" id="bmsg" placeholder="Type a message"><button class="btn sm" onclick="sendMsg(${b.id},'bmsg')">Send</button></div></div>`;
      renderChat('bchat', b.messages);
    }
    $('#blog').innerHTML = b.events.slice().reverse().map(e => `<div><span>${fmtTime(e.ts)}</span><span>${esc(e.text)}</span></div>`).join('');
    $('#bpay').innerHTML = `<div class="sec">Payment</div><div class="card"><div class="row"><span>${esc(PAY_M[b.pay_method] || b.pay_method)}</span>${payPill(b.pay_status)}</div>
      <div class="row mt"><span class="muted">Total</span><b>${rupee(b.amount)}</b></div>${b.utr ? `<div class="tiny muted">UTR ${esc(b.utr)}</div>` : ''}</div>`;
  });
}
function patientAction(b) {
  const r = b.rider;
  const canChange = !['EN_ROUTE', 'ARRIVED', 'COLLECTED', 'TO_LAB', 'DELIVERED', 'REPORT_READY', 'CANCELLED'].includes(b.status);
  let h = '';
  if (b.status === 'PAYMENT_PENDING') h += `<div class="card warn"><h3>Payment pending</h3><p class="small">Complete the payment to confirm this booking.</p><button class="btn green block" onclick='${b.pay_method === 'online' ? 'payModal' : 'upiModal'}(${JSON.stringify({ id: b.id, code: b.code, amount: b.amount })})'>Pay ${rupee(b.amount)}</button></div>`;
  if (['BOOKED', 'OFFERED'].includes(b.status)) h += `<div class="card"><h3>Finding the nearest trained collector</h3><p class="small muted">We offer the job to the best eligible collector. If they don’t respond in time it moves to the next one.</p></div>`;
  if (['ASSIGNED', 'CONFIRMING', 'UNREACHABLE'].includes(b.status)) h += `<div class="card hl"><h3>${esc(r ? r.name : 'Collector')} will visit</h3><p class="small">Please confirm that the patient will be available at the confirmed address.</p>
    <button class="btn green block" onclick="confirmAvail(${b.id})">Yes, we will be available</button>${b.status === 'UNREACHABLE' ? '<div class="note amber small mt">We could not reach you by phone. Confirm here or our team will call you.</div>' : ''}</div>`;
  if (['CONFIRMED', 'EN_ROUTE', 'ARRIVED'].includes(b.status) && r) h += `<div class="card hl"><div class="row"><div class="row start gap"><span class="mk" style="width:38px;height:38px;background:#0E5E6F;font-size:13px">${esc(r.name.split(' ').map(x => x[0]).join(''))}</span>
      <div><b>${esc(r.name)}</b><div class="small muted">Trained collector · ★ ${r.rating} · ${esc(r.vehicle)}</div><div class="small" id="bcode-live"></div></div></div></div>
    <div class="row mt" style="background:#F3F7F8;border-radius:10px;padding:10px"><div class="small muted">Verification code<br><span class="tiny">Share only at the door</span></div><span class="big-code">${esc(b.verify_code)}</span></div>
    <div class="row gap mt"><button class="btn ghost grow" onclick="maskedCall('${esc(r.name)}')">Call (masked)</button><button class="btn ghost grow" onclick="const c=document.getElementById('bchat');if(c){c.scrollIntoView({behavior:'smooth'});setTimeout(()=>$('#bmsg').focus(),300)}">Chat</button></div></div>`;
  if (['COLLECTED', 'TO_LAB'].includes(b.status)) h += `<div class="card"><h3>Sample collected</h3><p class="small">Box <b>${esc(b.box_id)}</b> with ${b.tubes} tube(s) is on its way to ${esc(b.lab.name)}. Lab deadline: ${esc(slaText(b))}.</p></div>`;
  if (b.status === 'DELIVERED') h += `<div class="card"><h3>Delivered to ${esc(b.lab.name)}</h3><p class="small muted">Your report will appear here as soon as the lab uploads it.</p></div>`;
  if (b.status === 'REPORT_READY') h += `<div class="card hl"><h3>Report ready</h3><a class="btn green block" href="/report/${esc(b.code)}" target="_blank">View report</a></div>`;
  if (['DELIVERED', 'REPORT_READY'].includes(b.status)) h += b.rating ? `<div class="card small">You rated this visit ${'★'.repeat(b.rating)}${'☆'.repeat(5 - b.rating)}${b.feedback ? ' · “' + esc(b.feedback) + '”' : ''}</div>`
    : `<div class="card"><h3>Rate your collector</h3><div class="stars" id="stars">${[1, 2, 3, 4, 5].map(i => `<button onclick="pickStar(${i})">★</button>`).join('')}</div>
      <input class="in mt" id="fb" placeholder="Anything we should know? (optional)"><button class="btn block mt" onclick="sendRating(${b.id})">Submit rating</button></div>`;
  if (canChange) h += `<div class="row gap mt"><button class="btn ghost grow" onclick="rescheduleModal(${b.id},'${esc(b.sector)}')">Reschedule</button><button class="btn ghost grow" style="color:#B42318;border-color:#B42318" onclick="cancelBooking(${b.id})">Cancel booking</button></div>`;
  return h;
}
let STAR = 0;
function pickStar(i) { STAR = i; [...$('#stars').children].forEach((b, j) => b.classList.toggle('on', j < i)); }
async function sendRating(id) { if (!STAR) return toast('Tap the stars to rate', 'err'); await act(() => api('POST', `/api/bookings/${id}/rate`, { stars: STAR, feedback: $('#fb').value }), 'Thank you for the feedback'); S.keys.bact = null; }
async function confirmAvail(id) { await act(() => api('POST', `/api/bookings/${id}/confirm-availability`), 'Thanks, availability confirmed'); S.keys.bact = null; }
async function cancelBooking(id) {
  modal(`<h3>Cancel this booking?</h3><p class="small muted">The slot will be released. If you paid online, the refund is started by our team.</p>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Keep booking</button><button class="btn red" id="cyes">Cancel booking</button></div>`);
  $('#cyes').onclick = async () => { if (await act(() => api('POST', `/api/bookings/${id}/cancel`), 'Booking cancelled')) { closeModal(); S.keys.bact = null; } };
}
async function rescheduleModal(id, sector) {
  const days = [...Array(5)].map((_, i) => { const d = new Date(S.cfg.today + 'T00:00:00+05:30'); d.setDate(d.getDate() + i); return d.toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' }); });
  let date = days[0], slot = null;
  const box = modal('<h3>Reschedule</h3><div id="rsd"></div>');
  const draw = async () => {
    const sl = await api('GET', `/api/slots?date=${date}&sector=${encodeURIComponent(sector)}`).catch(() => []);
    $('#rsd', box).innerHTML = `<label class="f">Date</label><div>${days.map(d => `<span class="chip ${d === date ? 'on' : ''}" data-d="${d}">${fmtDate(d)}</span>`).join('')}</div>
      <label class="f">Slot</label><div>${sl.map(s => `<span class="chip ${slot === s.slot ? 'on' : ''} ${s.full || s.past ? 'off' : ''}" data-s="${s.full || s.past ? '' : s.slot}">${esc(s.slot)}</span>`).join('')}</div>
      <div class="row mt"><button class="btn ghost" onclick="closeModal()">Close</button><button class="btn" id="rsave" ${slot ? '' : 'disabled'}>Save</button></div>`;
    $('#rsd', box).onclick = e => { const c = e.target.closest('.chip'); if (!c) return; if (c.dataset.d) { date = c.dataset.d; slot = null; draw(); } else if (c.dataset.s) { slot = c.dataset.s; draw(); } };
    const sv = $('#rsave', box); if (sv) sv.onclick = async () => { if (await act(() => api('POST', `/api/bookings/${id}/reschedule`, { date, slot }), 'Rescheduled')) closeModal(); };
  };
  draw();
}
function maskedCall(name) {
  modal(`<div class="center"><div class="mk" style="width:64px;height:64px;margin:6px auto;background:#0E5E6F;font-size:20px">☎</div>
    <h3>Calling ${esc(name)}…</h3><p class="small muted">Connected through a GGN masked line. Neither side sees the other’s personal number.</p>
    <div class="demo-help">Demo: no real call is placed.</div><button class="btn red block mt" onclick="closeModal()">End call</button></div>`);
}
function renderChat(id, msgs) {
  const el = document.getElementById(id); if (!el) return;
  const atBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 30;
  el.innerHTML = msgs.length ? msgs.map(m => `<div class="msg ${m.sender === S.user.role ? 'me' : ''}"><div class="w">${esc(m.name)} · ${fmtTime(m.ts)}</div>${esc(m.text)}</div>`).join('') : '<div class="small muted">No messages yet.</div>';
  if (atBottom) el.scrollTop = el.scrollHeight;
}
async function sendMsg(id, inputId) {
  const i = document.getElementById(inputId); const text = i.value.trim(); if (!text) return;
  if (await act(() => api('POST', `/api/bookings/${id}/messages`, { text }))) i.value = '';
}

/* ------------------------------------------------------------ rider */
async function riderHome() {
  $('#app').innerHTML = mobileShell('Rider app', S.user.name, '<div id="rh">Loading…</div>', { role: 'rider', right: '<button class="sos" onclick="sos()">SOS</button>' });
  every(2000, async () => {
    const d = await api('GET', '/api/rider/home').catch(() => null);
    if (!d || !$('#rh')) return;
    const r = d.rider;
    const seg = ['available', 'break', 'offline'].map(s => `<button class="${(r.status === s || (s === 'available' && r.status === 'busy')) ? 'on' : ''}" onclick="setDuty('${s}')">${s === 'available' ? 'On duty' : s === 'break' ? 'Break' : 'Off duty'}</button>`).join('');
    $('#rh').innerHTML = `<div class="card" style="background:#0E5E6F;color:#fff;border:0"><div class="row"><div><b>${esc(r.name)}</b><div class="small" style="opacity:.85">${esc(S.user.title)} · ${esc(r.vehicle)} · ${r.pay_type === 'freelancer' ? 'Freelancer ₹' + r.rate + '/km' : 'Salary + ₹' + r.rate + '/km'}</div></div></div>
       <div class="seg mt">${seg}</div>${r.stale ? '<div class="small mt">⚠ No location update sent recently. Toggle duty to refresh.</div>' : ''}</div>
      <div class="stats3 mt"><div><span class="small muted">Jobs done</span><b>${d.earnings.jobs}</b></div><div><span class="small muted">Km today</span><b>${d.earnings.km}</b></div>
        <div><span class="small muted">${r.pay_type === 'freelancer' ? 'Earnings' : 'Km reimb.'}</span><b>${rupee(d.earnings.amount)}</b></div></div>
      <div class="sec">New job offers</div>${d.offers.length ? d.offers.map(o => `<div class="card hl"><div class="row"><span class="pill ${o.type === 'home' ? 'green' : 'teal'}">${o.type === 'home' ? 'Home collection' : 'Sample pickup' + (o.vehicle === 'Van' ? ' · Van' : '')}</span>
          <span class="pill amber">Respond in <span class="count">${o.offer_left}s</span></span></div>
          <div class="mt"><b>${esc(o.type === 'home' ? o.sector : o.pickup_name + ' → ' + o.lab.name)}</b> · ${o.offer_dist_km} km away</div>
          <div class="small muted">${esc(o.type === 'home' ? (o.tests.length + ' test(s) · for ' + o.lab.name) : o.boxes + ' boxes')} · ${fmtDate(o.slot_date)} ${esc(o.slot)}</div>
          <div class="row gap mt"><button class="btn ghost grow" onclick="offer(${o.id},'decline')">Decline</button><button class="btn green grow" onclick="offer(${o.id},'accept')">Accept</button></div></div>`).join('')
        : `<div class="card small muted">${r.status === 'available' || r.status === 'busy' ? 'Waiting for offers. New jobs near you appear here.' : 'You are not on duty, so no offers will arrive.'}</div>`}
      <div class="sec">My jobs</div>${d.jobs.length ? d.jobs.map(j => `<a class="card bcard" href="#/r/j/${j.id}"><div class="row"><b>${esc(j.code)}</b>${pill(j.status, j.type)}</div>
          <div class="small mt">${esc(j.type === 'home' ? j.patient_name + ' · ' + j.sector : j.pickup_name + ' → ' + j.lab.name)}</div>
          <div class="small muted">${fmtDate(j.slot_date)} ${esc(j.slot)}${j.sla_left_min != null && ['COLLECTED', 'TO_LAB'].includes(j.status) ? ' · lab deadline ' + slaText(j) : ''}</div></a>`).join('')
        : '<div class="card small muted">No active jobs.</div>'}
      ${d.done.length ? '<div class="sec">Completed</div>' + d.done.map(j => `<div class="card small"><div class="row"><b>${esc(j.code)}</b>${pill(j.status, j.type)}</div><div class="muted">${esc(j.type === 'home' ? j.patient_name : j.pickup_name)} · ${esc(j.lab.name)}</div></div>`).join('') : ''}`;
  });
}
async function setDuty(s) { await act(() => api('POST', '/api/rider/duty', { status: s }), s === 'available' ? 'You are on duty' : s === 'break' ? 'On break' : 'Off duty'); }
async function offer(id, a) { const r = await act(() => api('POST', `/api/rider/offers/${id}/${a}`), a === 'accept' ? 'Job accepted' : 'Offer declined'); if (r && a === 'accept') location.hash = '#/r/j/' + id; }
async function sos() {
  modal(`<h3>Send SOS?</h3><p class="small muted">Your live location goes to the GGN operations team immediately.</p>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn red" id="sosy">Send SOS</button></div>`);
  $('#sosy').onclick = async () => { if (await act(() => api('POST', '/api/rider/sos'), 'SOS sent to operations')) closeModal(); };
}
async function riderJob(id) {
  $('#app').innerHTML = mobileShell('Job', '', `<div id="jh"></div><div id="jmap" class="map mt"></div><div id="jlive" class="small mt"></div>
    <div id="jstep" class="mt"></div><div id="jchatw"></div><div class="sec">Activity</div><div class="card log" id="jlog"></div>
    <a class="btn ghost block mt" href="#/r">← All jobs</a>`, { role: 'rider', right: '<button class="sos" onclick="sos()">SOS</button>' });
  mkMap('jmap');
  every(2500, async () => {
    const b = await api('GET', '/api/bookings/' + id).catch(() => null);
    if (!b || !$('#jh')) return;
    S.job = b;
    $('.m-top .s').textContent = b.code;
    const home = b.type === 'home';
    $('#jh').innerHTML = `<div class="card"><div class="row"><span class="pill ${home ? 'green' : 'teal'}">${home ? 'Home collection' : 'Sample pickup'}</span>${pill(b.status, b.type)}</div>
      <h3 class="mt" style="font-size:17px">${esc(home ? b.patient_name : b.pickup_name)}</h3>
      <div class="small">${esc(b.addr)}, ${esc(b.sector)}</div>
      <div class="small muted">${home ? esc(testsText(b)) + ' · ' : esc(b.boxes + ' boxes · ')}for ${esc(b.lab.name)} · ${fmtDate(b.slot_date)} ${esc(b.slot)}</div>
      ${home && b.pay_method === 'cash' ? `<div class="note amber small mt">Collect ${rupee(b.amount)} cash</div>` : ''}</div>`;
    const r = b.rider;
    const items = [{ lat: b.lat, lng: b.lng, color: '#15936B', label: home ? '⌂' : 'C', pin: true, tip: home ? 'Patient address' : b.pickup_name },
      { lat: b.lab.lat, lng: b.lab.lng, color: '#C2410C', label: 'L', pin: true, tip: b.lab.name }];
    if (r) items.push({ lat: r.lat, lng: r.lng, color: '#0E5E6F', label: '🏍', tip: 'You' });
    drawMap('jmap', items, r && b.status === 'EN_ROUTE' ? [[r.lat, r.lng], [b.lat, b.lng]] : r && b.status === 'TO_LAB' ? [[r.lat, r.lng], [b.lab.lat, b.lab.lng]] : null);
    const geof = S.cfg ? S.cfg.settings.geofence_m : 150;
    if (r && b.status === 'EN_ROUTE') {
      const m = Math.round(r.dist_km * 1000);
      $('#jlive').innerHTML = `<b>${m < 1000 ? m + ' m' : r.dist_km + ' km'}</b> to ${home ? 'the patient' : 'pickup'} · about ${r.eta_min} min · <span class="muted">fast-forward simulation</span>`;
      const btn = $('#arrbtn'); if (btn) { btn.disabled = m > geof; btn.textContent = m > geof ? `Arrive (within ${geof} m)` : 'Mark arrived'; }
    } else if (r && b.status === 'TO_LAB') {
      $('#jlive').innerHTML = b.flags.at_lab ? '<b>At the lab.</b> Show the OTP to lab staff.' : `<b>${r.dist_km} km</b> to ${esc(b.lab.name)} · about ${r.eta_min} min`;
    } else $('#jlive').innerHTML = '';
    const key = [b.status, b.flags.verified, b.flags.call_main, b.flags.at_lab, b.photo, b.demo_code].join('|');
    if (S.keys.jstep !== key) { S.keys.jstep = key; $('#jstep').innerHTML = riderStep(b); }
    if (home) {
      if (!$('#jchat')) $('#jchatw').innerHTML = `<div class="sec">Chat with patient</div><div class="card"><div class="chat" id="jchat"></div>
        <div class="row gap mt"><input class="in" id="jmsg" placeholder="Type a message"><button class="btn sm" onclick="sendMsg(${b.id},'jmsg')">Send</button></div></div>`;
      renderChat('jchat', b.messages);
    }
    $('#jlog').innerHTML = b.events.slice().reverse().map(e => `<div><span>${fmtTime(e.ts)}</span><span>${esc(e.text)}</span></div>`).join('');
  });
}
function riderStep(b) {
  const home = b.type === 'home', st = b.status, f = b.flags;
  const nav = `<a class="btn ghost grow" target="_blank" href="https://www.google.com/maps/dir/?api=1&destination=${st === 'TO_LAB' || st === 'COLLECTED' ? b.lab.lat + ',' + b.lab.lng : b.lat + ',' + b.lng}">Navigate</a>`;
  if (home && ['ASSIGNED', 'CONFIRMING', 'UNREACHABLE'].includes(st)) {
    return `<div class="card hl"><h3>1 · Confirm before you leave</h3><ul class="steps"><li class="done"><span class="b">✓</span>App notification sent to patient</li></ul>
      <div class="col mt"><button class="btn ghost" onclick="callPatient(${b.id},'call_main')">Call main number (masked)</button>
      <button class="btn ghost" ${f.call_main ? '' : 'disabled'} onclick="callPatient(${b.id},'call_alt')">Call alternate number (masked)</button></div>
      ${st === 'UNREACHABLE' ? '<div class="note amber small mt">Patient not reachable. The booking is pending with Admin; you can still try again.</div>' : '<p class="tiny muted mt">The patient can also confirm in their app.</p>'}</div>`;
  }
  if ((home && st === 'CONFIRMED') || (!home && st === 'ASSIGNED')) {
    return `<div class="card hl"><h3>${home ? '2 · Patient confirmed' : '1 · Go to pickup'}</h3><p class="small">${home ? 'Head to the confirmed address.' : 'Collect the packed boxes from ' + esc(b.pickup_name) + '.'}</p>
      <div class="row gap"><button class="btn green grow" onclick="jobAct(${b.id},{action:'start_trip'})">Start trip</button>${nav}</div></div>`;
  }
  if (st === 'EN_ROUTE') {
    return `<div class="card hl"><h3>${home ? '3' : '2'} · On the way</h3><p class="small">“Arrived” unlocks only near the confirmed ${home ? 'address' : 'pickup point'}.</p>
      <div class="row gap"><button class="btn green grow" id="arrbtn" disabled onclick="jobAct(${b.id},{action:'arrive'})">Arrive</button>${nav}</div></div>`;
  }
  if (st === 'ARRIVED') {
    if (home && !f.verified) {
      return `<div class="card hl"><h3>4 · Verify at the door</h3><p class="small">Ask the patient for the 4-digit code shown in their app.</p>
        <input class="in big" id="vcode" inputmode="numeric" maxlength="4" placeholder="••••"><button class="btn green block mt" onclick="jobAct(${b.id},{action:'verify',code:$('#vcode').value})">Verify</button>
        ${b.demo_code ? `<div class="demo-help mt">Demo helper: the patient’s code is <b>${esc(b.demo_code)}</b></div>` : ''}</div>`;
    }
    return `<div class="card hl"><h3>${home ? '5 · Collect and seal' : '3 · Pick up boxes'}</h3>
      <label class="f">${home ? 'Box' : 'Shipment'} QR / ID</label><div class="row gap"><input class="in" id="boxid" placeholder="e.g. BX-2210" style="text-transform:uppercase"><button class="btn ghost nowrap" onclick="scanQR('boxid')">Scan QR</button></div>
      <button class="btn plain sm" onclick="fillNextBox()">Use next demo box label</button>
      <label class="f">${home ? 'Tube count' : 'Box count'}</label><input class="in" id="tubes" inputmode="numeric" value="${home ? (b.tests.length || 1) : (b.boxes || 1)}">
      <label class="f">Photo of sealed ${home ? 'box' : 'boxes'}</label><input class="in" id="photo" type="file" accept="image/*" capture="environment">
      ${home && b.pay_method === 'cash' ? `<label class="chk mt"><input type="checkbox" id="cash"><div>I collected <b>${rupee(b.amount)}</b> cash</div></label>` : ''}
      <button class="btn green block mt" onclick="collect(${b.id})">${home ? 'Sample collected' : 'Boxes picked up'}</button></div>`;
  }
  if (st === 'COLLECTED') return `<div class="card hl"><h3>Head to the lab</h3><p class="small">Deliver to <b>${esc(b.lab.name)}</b>. Lab deadline: ${esc(slaText(b))}.</p>
      <div class="row gap"><button class="btn green grow" onclick="jobAct(${b.id},{action:'to_lab'})">Start to lab</button>${nav}</div></div>`;
  if (st === 'TO_LAB') return `<div class="card hl center"><h3>Handover at ${esc(b.lab.name)}</h3><p class="small muted">Show this OTP to lab staff. They scan box ${esc(b.box_id)} and match the count (${b.tubes}).</p>
      <div class="big-code">${esc(b.handover_otp || '')}</div><p class="tiny muted">Lab deadline: ${esc(slaText(b))}</p></div>`;
  if (['DELIVERED', 'REPORT_READY'].includes(st)) return '<div class="card"><h3>Done</h3><p class="small muted">Delivered and confirmed by the lab.</p><a class="btn block" href="#/r">Back to jobs</a></div>';
  if (st === 'CANCELLED') return '<div class="card"><h3>Cancelled</h3><p class="small muted">This booking was cancelled.</p></div>';
  return '';
}
async function jobAct(id, body) { const r = await act(() => api('POST', `/api/jobs/${id}/action`, body)); if (r) S.keys.jstep = null; return r; }
function callPatient(id, which) {
  modal(`<div class="center"><div class="mk" style="width:64px;height:64px;margin:6px auto;background:#0E5E6F;font-size:20px">☎</div>
    <h3>Calling ${which === 'call_main' ? 'main' : 'alternate'} number…</h3><p class="small muted">Masked call; numbers stay private. Demo: pick the result.</p>
    <div class="col mt"><button class="btn green" id="cy">Patient confirmed availability</button><button class="btn ghost" id="cn">No answer</button></div></div>`);
  $('#cy').onclick = async () => { closeModal(); await jobAct(id, { action: which, result: 'confirmed' }); };
  $('#cn').onclick = async () => { closeModal(); await jobAct(id, { action: which, result: 'no_answer' }); };
}
async function fillNextBox() { const l = await api('GET', '/api/labels?n=1').catch(() => []); if (l[0]) $('#boxid').value = l[0]; }
async function collect(id) {
  const ph = $('#photo');
  if (ph && ph.files && ph.files[0]) {
    const fd = new FormData(); fd.append('file', ph.files[0]);
    if (!await act(() => api('POST', `/api/jobs/${id}/photo`, undefined, fd))) return;
  }
  const c = $('#cash');
  const r = await jobAct(id, { action: 'collect', box_id: $('#boxid').value, tubes: parseInt($('#tubes').value) || 0, cash_collected: c ? c.checked : false });
  if (r) toast('Collected. Lab deadline timer started.');
}
function scanQR(targetId) {
  if (!window.Html5Qrcode) return toast('QR scanner not available. Type the ID instead.', 'err');
  modal(`<h3>Scan box QR</h3><div id="qrv"></div><p class="small muted mt">Point the camera at the box label.</p><button class="btn ghost block" onclick="closeModal()">Close</button>`);
  try {
    S.qr = new Html5Qrcode('qrv');
    S.qr.start({ facingMode: 'environment' }, { fps: 10, qrbox: 220 }, txt => { const i = document.getElementById(targetId); if (i) i.value = txt.trim(); toast('Scanned ' + txt); closeModal(); }, () => {})
      .catch(() => { toast('Camera not available. Type the ID instead.', 'err'); closeModal(); });
  } catch (e) { toast('Camera not available. Type the ID instead.', 'err'); closeModal(); }
}

/* ------------------------------------------------------------ lab */
const LAB_TABS = [['samples', 'Samples'], ['receive', 'Receive sample'], ['pickups', 'Request pickup'], ['tests', 'Tests and prices'], ['statement', 'Statement'], ['labels', 'Box labels']];
async function labPage(tab = 'samples') {
  $('#app').innerHTML = deskShell('lab', S.user.name, LAB_TABS, tab, '<div id="lab">Loading…</div>');
  const load = async () => { const d = await api('GET', '/api/lab/home').catch(() => null); if (d) S.lab = d; return d; };
  if (tab === 'samples') every(4000, async () => { const d = await load(); if (d && $('#lab')) $('#lab').innerHTML = labSamples(d); });
  else if (tab === 'receive') { await load(); $('#lab').innerHTML = labReceive(); every(3000, async () => { const d = await load(); if (d && $('#incoming')) $('#incoming').innerHTML = labIncoming(d); }); }
  else if (tab === 'pickups') { await load(); $('#lab').innerHTML = labPickups(S.lab); every(4000, async () => { const d = await load(); if (d && $('#plist')) $('#plist').innerHTML = pickupRows(d); }); }
  else if (tab === 'tests') { await load(); $('#lab').innerHTML = labTests(S.lab); }
  else if (tab === 'statement') { await load(); $('#lab').innerHTML = labStatement(S.lab); }
  else if (tab === 'labels') { $('#lab').innerHTML = '<div class="d-head no-print"><div><h1>Box labels</h1><div class="muted">Print and stick one on each sample box. Riders scan these at pickup.</div></div><button class="btn" onclick="print()">Print labels</button></div><div class="labels" id="lbls"></div>'; drawLabels(); }
}
function labSamples(d) {
  const rows = d.bookings;
  const k = { incoming: rows.filter(b => ['COLLECTED', 'TO_LAB'].includes(b.status)).length, received: rows.filter(b => b.status === 'DELIVERED').length,
    reports: rows.filter(b => b.status === 'REPORT_READY').length, booked: rows.filter(b => ACT_LAB.includes(b.status)).length };
  return `<div class="d-head"><div><h1>${esc(d.lab.name)}</h1><div class="muted">${esc(d.lab.address)} · you see only this lab’s samples</div></div><a class="btn" href="#/lab/receive">Receive a sample</a></div>
   <div class="kpis"><div class="kpi"><div class="l">Upcoming visits</div><div class="v">${k.booked}</div></div><div class="kpi warn"><div class="l">On the way to lab</div><div class="v">${k.incoming}</div></div>
     <div class="kpi"><div class="l">Received, report pending</div><div class="v">${k.received}</div></div><div class="kpi good"><div class="l">Reports uploaded</div><div class="v">${k.reports}</div></div></div>
   <div class="panel"><div class="ph">Samples and bookings</div><div class="scroll-x"><table class="tbl"><tr><th>Booking</th><th>Patient / pickup</th><th>Tests</th><th>Slot</th><th>Status</th><th>Box</th><th>Rider</th><th>Deadline</th><th></th></tr>
   ${rows.map(b => `<tr><td><b>${esc(b.code)}</b></td><td>${esc(b.patient_name)}<div class="tiny muted">${esc(b.sector)}</div></td><td class="small">${b.type === 'home' ? esc(testsText(b)) : esc(b.boxes + ' boxes')}</td>
     <td class="small nowrap">${fmtDate(b.slot_date)}<div class="tiny muted">${esc(b.slot)}</div></td><td>${pill(b.status, b.type)}</td><td>${esc(b.box_id || '—')}</td><td class="small">${esc(b.rider ? b.rider.name : b.offer_rider ? 'Offered: ' + b.offer_rider : '—')}</td>
     <td class="small nowrap">${['COLLECTED', 'TO_LAB'].includes(b.status) ? esc(slaText(b)) : ''}</td>
     <td>${b.status === 'DELIVERED' && b.type === 'home' ? `<button class="btn sm" onclick="reportModal(${b.id},'${esc(b.code)}')">Upload report</button>` : b.status === 'REPORT_READY' ? `<a class="btn sm ghost" target="_blank" href="/report/${esc(b.code)}">View</a>` : ''}</td></tr>`).join('')}</table></div></div>`;
}
const ACT_LAB = ['BOOKED', 'OFFERED', 'ASSIGNED', 'CONFIRMING', 'CONFIRMED', 'UNREACHABLE', 'EN_ROUTE', 'ARRIVED', 'PAYMENT_PENDING'];
function labReceive() {
  return `<div class="d-head"><div><h1>Receive a sample</h1><div class="muted">Scan the box, enter the rider’s handover OTP and count the tubes or boxes.</div></div></div>
  <div class="grid2"><div class="panel"><div class="ph">Receipt</div><div class="pb">
    <label class="f">Box QR / ID</label><div class="row gap"><input class="in" id="rbox" placeholder="e.g. BX-2203" style="text-transform:uppercase"><button class="btn ghost nowrap" onclick="scanQR('rbox')">Scan QR</button></div>
    <label class="f">Handover OTP (shown in rider app)</label><input class="in big" id="rotp" inputmode="numeric" maxlength="4" placeholder="••••">
    <label class="f">Tubes / boxes counted at the lab</label><input class="in" id="rtubes" inputmode="numeric">
    <button class="btn green block mt" onclick="receive()">Confirm receipt</button>
    <p class="tiny muted mt">A count that does not match what the rider recorded raises an alert for Admin.</p></div></div>
  <div class="panel"><div class="ph">Coming to this lab now</div><div id="incoming" class="pb">Loading…</div></div></div>`;
}
function labIncoming(d) {
  const inc = d.bookings.filter(b => ['COLLECTED', 'TO_LAB'].includes(b.status));
  if (!inc.length) return '<div class="small muted">Nothing on the way right now.</div>';
  return inc.map(b => `<div class="card"><div class="row"><b>${esc(b.box_id)}</b>${pill(b.status, b.type)}</div>
    <div class="small">${esc(b.code)} · ${esc(b.patient_name)} · ${esc(b.rider ? b.rider.name : '')}</div>
    <div class="small muted">${b.flags.at_lab ? '<b style="color:#0F6B4F">Rider is at the lab</b>' : b.rider && b.rider.eta_min ? 'About ' + b.rider.eta_min + ' min away' : 'Not left yet'} · deadline ${esc(slaText(b))}</div>
    ${b.demo_otp ? `<div class="demo-help mt">Demo helper: OTP <b>${esc(b.demo_otp)}</b>, count ${b.tubes} · <a href="#" onclick="event.preventDefault();$('#rbox').value='${esc(b.box_id)}';$('#rotp').value='${esc(b.demo_otp)}';$('#rtubes').value='${b.tubes}'">fill the form</a></div>` : ''}</div>`).join('');
}
async function receive() {
  const r = await act(() => api('POST', '/api/lab/receive', { box_id: $('#rbox').value, otp: $('#rotp').value, tubes: parseInt($('#rtubes').value) || 0 }));
  if (!r) return;
  if (r.mismatch) toast(`Received ${r.code}, but the count did not match. Admin has been alerted.`, 'err');
  else toast(`Received ${r.code}${r.on_time ? ' on time' : ' after the deadline'}. Count matched.`);
  ['rbox', 'rotp', 'rtubes'].forEach(i => { $('#' + i).value = ''; });
}
function reportModal(id, code) {
  modal(`<h3>Upload report · ${esc(code)}</h3><p class="small muted">The patient is notified and sees the report in their app.</p>
    <label class="f">Report file (PDF or image)</label><input class="in" type="file" id="rfile" accept=".pdf,image/*">
    <div class="row mt"><button class="btn ghost" id="rsamp">Use a sample report</button><button class="btn green" id="rup">Upload</button></div>`);
  const send = async sample => {
    const fd = new FormData();
    const f = $('#rfile').files[0];
    if (!sample && !f) return toast('Choose a file or use the sample report', 'err');
    if (f && !sample) fd.append('file', f); fd.append('sample', sample ? '1' : '0');
    if (await act(() => api('POST', `/api/lab/bookings/${id}/report`, undefined, fd), 'Report uploaded; patient notified')) { closeModal(); route(); }
  };
  $('#rup').onclick = () => send(false); $('#rsamp').onclick = () => send(true);
}
function labPickups(d) {
  return `<div class="d-head"><div><h1>Request a pickup</h1><div class="muted">Packed samples from a clinic or collection point, brought to your lab by the shared network.</div></div></div>
  <div class="grid2"><div class="panel"><div class="ph">New pickup</div><div class="pb">
    <label class="f">Pickup point</label><select class="in" id="pcl">${d.clinics.map(c => `<option value="${c.id}">${esc(c.name)} · ${esc(c.sector)}</option>`).join('')}</select>
    <div class="row gap"><div class="grow"><label class="f">Boxes</label><input class="in" id="pbx" value="2" inputmode="numeric"></div>
      <div class="grow"><label class="f">Deliver within (min)</label><input class="in" id="pdl" value="120" inputmode="numeric"></div></div>
    <label class="f">Vehicle</label><select class="in" id="pvh"><option value="Bike">Bike rider (packed samples)</option><option value="Van">Van with driver</option></select>
    <p class="tiny muted mt">A pickup request never books a test, and a test booking never books a vehicle.</p>
    <button class="btn green block mt" onclick="reqPickup()">Request pickup</button></div></div>
    <div class="panel"><div class="ph">This lab’s pickups</div><div class="pb" id="plist">${pickupRows(d)}</div></div></div>`;
}
function pickupRows(d) {
  const p = d.bookings.filter(b => b.type === 'transport');
  return p.length ? p.map(b => `<div class="card"><div class="row"><b>${esc(b.code)}</b>${pill(b.status, b.type)}</div><div class="small">${esc(b.pickup_name)} → ${esc(d.lab.name)} · ${b.boxes} boxes · ${esc(b.vehicle)}</div>
    <div class="small muted">${esc(b.rider ? b.rider.name : b.offer_rider ? 'Offered to ' + b.offer_rider : 'Finding a rider')}${b.sla_left_min != null ? ' · deadline ' + slaText(b) : ''}</div></div>`).join('') : '<div class="small muted">No pickups yet.</div>';
}
async function reqPickup() {
  const r = await act(() => api('POST', '/api/lab/pickup', { clinic_id: parseInt($('#pcl').value), boxes: parseInt($('#pbx').value), deadline_min: parseInt($('#pdl').value), vehicle: $('#pvh').value }), 'Pickup requested');
  if (r) { const d = await api('GET', '/api/lab/home'); $('#plist').innerHTML = pickupRows(d); }
}
function labTests(d) {
  return `<div class="d-head"><div><h1>Tests and prices</h1><div class="muted">Changes show in the patient app straight away. Prices are demo values.</div></div></div>
  <div class="panel"><div class="scroll-x"><table class="tbl"><tr><th>Test</th><th>Price (₹)</th><th>Fasting</th><th>Lab deadline</th><th>Listed</th><th></th></tr>
  ${d.tests.map(t => `<tr><td><b>${esc(t.name)}</b></td><td><input class="in" style="width:100px" id="tp${t.id}" value="${t.price}" inputmode="numeric"></td>
    <td><input type="checkbox" id="tf${t.id}" ${t.fasting ? 'checked' : ''}></td><td class="small">${t.sla_min} min</td><td><input type="checkbox" id="ta${t.id}" ${t.active ? 'checked' : ''}></td>
    <td><button class="btn sm ghost" onclick="saveTest(${t.id})">Save</button></td></tr>`).join('')}</table></div></div>
  <div class="panel mt"><div class="ph">Add a test</div><div class="pb row gap wrap"><input class="in grow" id="ntn" placeholder="Test name"><input class="in" style="width:120px" id="ntp" placeholder="Price" inputmode="numeric">
    <label class="row gap small"><input type="checkbox" id="ntf"> Fasting</label><button class="btn" onclick="addTest()">Add</button></div></div>`;
}
async function saveTest(id) { await act(() => api('POST', '/api/lab/tests', { id, price: parseInt($('#tp' + id).value), fasting: $('#tf' + id).checked, active: $('#ta' + id).checked }), 'Saved'); }
async function addTest() { if (await act(() => api('POST', '/api/lab/tests', { name: $('#ntn').value, price: parseInt($('#ntp').value), fasting: $('#ntf').checked }), 'Test added')) route(); }
function labStatement(d) {
  const s = d.statement;
  return `<div class="d-head"><div><h1>Monthly statement</h1><div class="muted">${esc(s.month)} · home collections delivered to ${esc(d.lab.name)}</div></div><button class="btn ghost no-print" onclick="print()">Print</button></div>
  <div class="kpis"><div class="kpi"><div class="l">Collections</div><div class="v">${s.rows.length}</div></div><div class="kpi good"><div class="l">Billed value</div><div class="v">${rupee(s.total)}</div></div></div>
  <div class="panel"><table class="tbl"><tr><th>Booking</th><th>Patient</th><th>Payment</th><th>Status</th><th class="right">Amount</th></tr>
  ${s.rows.map(r => `<tr><td>${esc(r.code)}</td><td>${esc(r.patient_name)}</td><td>${esc(PAY_M[r.pay_method] || r.pay_method)} ${payPill(r.pay_status)}</td><td>${pill(r.status)}</td><td class="right">${rupee(r.amount)}</td></tr>`).join('')}
  <tr><td colspan="4"><b>Total</b></td><td class="right"><b>${rupee(s.total)}</b></td></tr></table></div>`;
}
async function drawLabels() {
  const ids = await api('GET', '/api/labels?n=12').catch(() => []);
  $('#lbls').innerHTML = ids.map(i => `<div class="lbl"><div class="q" id="q-${i}"></div><b>${i}</b><div class="tiny muted">GGN sample box</div></div>`).join('');
  ids.forEach(i => { try { new QRCode(document.getElementById('q-' + i), { text: i, width: 110, height: 110 }); } catch (e) { /* ignore */ } });
}

/* ------------------------------------------------------------ admin */
const ADMIN_TABS = [['live', 'Live operations'], ['bookings', 'Bookings'], ['riders', 'Riders'], ['settings', 'Settings']];
function eligibleRiders(b, riders) {
  const skills = b.type === 'home' ? ['collector'] : b.vehicle === 'Van' ? ['driver'] : ['transport', 'collector'];
  return riders.filter(r => skills.includes(r.skill) && r.status !== 'offline');
}
function assignSelect(b, riders) {
  if (['DELIVERED', 'REPORT_READY', 'CANCELLED', 'PAYMENT_PENDING'].includes(b.status)) return esc(b.rider ? b.rider.name : '—');
  const el = eligibleRiders(b, riders);
  return `<select class="in" onchange="assign(${b.id},this.value)"><option value="">${esc(b.rider ? b.rider.name : b.offer_rider ? 'Offered: ' + b.offer_rider : 'Unassigned')}</option>
    ${el.filter(r => !b.rider || r.id !== b.rider.id).map(r => `<option value="${r.id}">${b.rider ? 'Reassign to ' : 'Assign '}${esc(r.name)} (${esc(r.status)})</option>`).join('')}</select>`;
}
async function assign(bid, rid) { if (!rid) return; await act(() => api('POST', `/api/admin/bookings/${bid}/assign`, { rider_id: parseInt(rid) }), 'Assigned'); }
async function adminPage(tab = 'live') {
  $('#app').innerHTML = deskShell('admin', 'Super Admin', ADMIN_TABS, tab, '<div id="adm">Loading…</div>');
  if (tab === 'live') {
    $('#adm').innerHTML = `<div class="d-head"><div><h1>Live operations · Gurugram</h1><div class="muted" id="aupd">Updated every few seconds</div></div>
      <div class="row gap"><button class="btn ghost" onclick="summary()">Daily summary</button></div></div>
      <div class="kpis" id="akpi"></div><div id="asum"></div>
      <div class="grid2"><div class="panel"><div class="ph">Riders, bookings and labs<span class="tiny muted"><span style="color:#15936B">●</span> available <span style="color:#0E5E6F">●</span> busy <span style="color:#C2410C">●</span> no update · L lab · ⌂ patient</span></div><div id="amap" class="map tall" style="border:0;border-radius:0"></div></div>
      <div class="panel"><div class="ph">Alerts for action<span class="pill amber" id="acount">0</span></div><div id="aalerts" style="max-height:420px;overflow-y:auto"></div></div></div>
      <div class="panel mt"><div class="ph">Active right now</div><div class="scroll-x" id="aact"></div></div>`;
    mkMap('amap', GGN, 13);
    every(3000, async () => {
      const d = await api('GET', '/api/admin/dashboard').catch(() => null);
      if (!d || !$('#akpi')) return;
      S.adm = d;
      const k = d.kpis;
      $('#akpi').innerHTML = `<div class="kpi"><div class="l">Bookings today</div><div class="v">${k.bookings_today}</div></div>
        <div class="kpi good"><div class="l">On-time to lab</div><div class="v">${k.on_time_pct}%</div></div>
        <div class="kpi"><div class="l">Samples in transit</div><div class="v">${k.in_transit}</div></div>
        <div class="kpi warn"><div class="l">Pending confirmations</div><div class="v">${k.pending_conf}</div></div>
        <div class="kpi"><div class="l">Riders on duty</div><div class="v">${k.riders_on_duty}</div></div>
        <div class="kpi good"><div class="l">Collected today</div><div class="v">${rupee(k.revenue)}</div></div>`;
      $('#aupd').textContent = 'Updated ' + new Date().toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata' });
      const col = r => r.mins_since >= 5 ? '#C2410C' : r.status === 'busy' ? '#0E5E6F' : r.status === 'available' ? '#15936B' : r.status === 'break' ? '#D9A400' : '#9AA5AE';
      const items = d.riders.filter(r => r.status !== 'offline').map(r => ({ lat: r.lat, lng: r.lng, color: col(r), label: r.name.split(' ').map(x => x[0]).join(''), tip: `${r.name} · ${r.status}${r.mins_since >= 5 ? ' · no update ' + r.mins_since + ' min' : ''}` }));
      d.labs.forEach(l => items.push({ lat: l.lat, lng: l.lng, color: '#C2410C', label: 'L', pin: true, tip: l.name }));
      d.bookings.filter(b => ACT_ALL.includes(b.status)).forEach(b => items.push({ lat: b.lat, lng: b.lng, color: b.type === 'home' ? '#15936B' : '#6B7280', label: b.type === 'home' ? '⌂' : 'C', pin: true, tip: `${b.code} · ${ST[b.status] ? ST[b.status][0] : b.status}` }));
      drawMap('amap', items);
      $('#acount').textContent = d.alerts.length;
      $('#aalerts').innerHTML = d.alerts.length ? d.alerts.map(alertRow).join('') : '<div class="pb small muted">No alerts. Everything is on track.</div>';
      const act = d.bookings.filter(b => ACT_ALL.includes(b.status));
      $('#aact').innerHTML = bookingTable(act, d.riders);
    });
  } else if (tab === 'bookings') {
    $('#adm').innerHTML = `<div class="d-head"><div><h1>Bookings</h1><div class="muted">Today and everything still open</div></div></div><div class="panel"><div class="scroll-x" id="abk"></div></div>`;
    every(4000, async () => { const d = await api('GET', '/api/admin/dashboard').catch(() => null); if (d && $('#abk')) $('#abk').innerHTML = bookingTable(d.bookings, d.riders, true); });
  } else if (tab === 'riders') {
    $('#adm').innerHTML = `<div class="d-head"><div><h1>Riders</h1><div class="muted">Attendance, status, last update, kilometres and earnings</div></div></div><div class="panel"><div class="scroll-x" id="ard"></div></div>`;
    every(4000, async () => {
      const d = await api('GET', '/api/admin/dashboard').catch(() => null); if (!d || !$('#ard')) return;
      $('#ard').innerHTML = `<table class="tbl"><tr><th>Rider</th><th>Role</th><th>Pay</th><th>Status</th><th>Last update</th><th>Active jobs</th><th>Jobs done</th><th>Km today</th><th>${'Payable today'}</th><th>Rating</th></tr>
        ${d.riders.map(r => `<tr><td><b>${esc(r.name)}</b><div class="tiny muted">${esc(r.vehicle)}</div></td><td>${esc({ collector: 'Trained collector', transport: 'Transport rider', driver: 'Driver' }[r.skill])}</td>
          <td class="small">${r.pay_type === 'freelancer' ? 'Freelancer ₹' + r.rate + '/km' : 'Salary + ₹' + r.rate + '/km'}</td>
          <td><select class="in" onchange="riderStatus(${r.id},this.value)">${['available', 'break', 'offline'].map(s => `<option value="${s}" ${(r.status === s || (s === 'available' && r.status === 'busy')) ? 'selected' : ''}>${s === 'available' ? (r.status === 'busy' ? 'Busy' : 'Available') : s === 'break' ? 'Break' : 'Offline'}</option>`).join('')}</select></td>
          <td class="small">${r.mins_since >= 5 ? `<span class="pill amber">${r.mins_since} min ago</span>` : 'Just now'}</td><td>${r.active_jobs}</td><td>${r.jobs_done}</td><td>${r.km_today.toFixed(1)}</td><td>${rupee(r.earn)}</td><td>★ ${r.rating}</td></tr>`).join('')}</table>
        <div class="pb tiny muted">“Last update” older than 5 minutes is shown as a fact, not as negligence: network, phone restrictions or device problems can cause it.</div>`;
    });
  } else if (tab === 'settings') {
    const d = await api('GET', '/api/admin/dashboard'); const s = d.settings;
    $('#adm').innerHTML = `<div class="d-head"><div><h1>Settings</h1><div class="muted">Dispatch rules, slots and service areas</div></div></div>
      <div class="grid2"><div class="panel"><div class="ph">Dispatch and slots</div><div class="pb">
        <label class="f">Job offer response window (seconds)</label><input class="in" id="s_offer_window" value="${s.offer_window}">
        <label class="f">Visits per slot per area</label><input class="in" id="s_slot_capacity" value="${s.slot_capacity}">
        <label class="f">Arrival geo-fence (metres)</label><input class="in" id="s_geofence_m" value="${s.geofence_m}">
        <label class="f">Simulation speed (× real time, demo only)</label><input class="in" id="s_sim_speed" value="${s.sim_speed}">
        <button class="btn mt" onclick="saveSettings()">Save settings</button></div></div>
      <div class="panel"><div class="ph">Service areas</div><div class="pb">${d.sectors.map(x => `<label class="chk" style="margin-bottom:6px"><input type="checkbox" class="sec-t" data-n="${esc(x.name)}" ${x.active ? 'checked' : ''}><div>${esc(x.name)}</div></label>`).join('')}
        <button class="btn mt" onclick="saveSettings()">Save areas</button></div></div></div>
      <div class="panel mt"><div class="ph">Demo data</div><div class="pb"><p class="small muted">Reset brings back the starting demo data: bookings, riders, labs and alerts.</p><button class="btn red" onclick="resetDemo()">Reset demo data</button></div></div>`;
  }
}
const ACT_ALL = ['PAYMENT_PENDING', 'BOOKED', 'OFFERED', 'ASSIGNED', 'CONFIRMING', 'CONFIRMED', 'UNREACHABLE', 'EN_ROUTE', 'ARRIVED', 'COLLECTED', 'TO_LAB'];
function bookingTable(rows, riders, all) {
  if (!rows.length) return '<div class="pb small muted">Nothing here.</div>';
  return `<table class="tbl"><tr><th>Booking</th><th>Type</th><th>Patient / pickup</th><th>Area</th><th>Lab</th><th>Slot</th><th>Status</th><th>Payment</th><th>Rider</th><th>Deadline</th><th></th></tr>
  ${rows.map(b => `<tr><td><b>${esc(b.code)}</b><div class="tiny muted">${fmtTime(b.created)}</div></td><td class="small">${b.type === 'home' ? 'Home collection' : 'Pickup · ' + esc(b.vehicle)}</td>
    <td>${esc(b.patient_name)}</td><td class="small">${esc(b.sector)}</td><td class="small">${esc(b.lab ? b.lab.name : '')}</td><td class="small nowrap">${fmtDate(b.slot_date)}<div class="tiny muted">${esc(b.slot)}</div></td>
    <td>${pill(b.status, b.type)}</td><td>${payPill(b.pay_status)}<div class="tiny muted">${b.amount ? rupee(b.amount) : ''}</div></td><td style="min-width:170px">${assignSelect(b, riders)}</td>
    <td class="small nowrap">${['COLLECTED', 'TO_LAB'].includes(b.status) ? esc(slaText(b)) : ''}</td>
    <td>${b.pay_status === 'verifying' ? `<button class="btn sm" onclick="approvePay(${b.id})">Approve UPI</button>` : ''}${b.status === 'UNREACHABLE' ? `<button class="btn sm ghost" onclick="followup(${b.id},'confirmed')">Reached</button>` : ''}
      <button class="btn sm plain" onclick="eventsModal(${b.id})">Log</button></td></tr>`).join('')}</table>`;
}
function alertRow(a) {
  const b = a.booking_id && S.adm ? S.adm.bookings.find(x => x.id === a.booking_id) : null;
  let acts = '';
  if (a.kind === 'payment') acts = `<button class="btn sm" onclick="approvePay(${a.booking_id})">Bank matched · approve</button>`;
  if (a.kind === 'unreachable') acts = `<button class="btn sm" onclick="followup(${a.booking_id},'confirmed')">Reached · confirmed</button><button class="btn sm ghost" onclick="followup(${a.booking_id},'cancel')">Cancel booking</button>`;
  if (['norider', 'sla'].includes(a.kind) && b) acts = `<div style="min-width:220px">${assignSelect(b, S.adm.riders)}</div>`;
  if (a.alert_id) acts += `<button class="btn sm ghost" onclick="resolveAlert(${a.alert_id})">Resolve</button>`;
  if (a.kind === 'stale') acts = `<button class="btn sm ghost" onclick="riderStatus(${a.rider_id},'offline')">Mark off duty</button>`;
  return `<div class="alert"><span class="d ${a.level}"></span><div class="grow"><b>${esc(a.text)}</b><div class="small muted">${esc(a.sub || '')}</div>${acts ? `<div class="acts">${acts}</div>` : ''}</div></div>`;
}
async function approvePay(id) { await act(() => api('POST', `/api/admin/bookings/${id}/approve-payment`), 'Payment marked as paid'); }
async function followup(id, result) { await act(() => api('POST', `/api/admin/bookings/${id}/followup`, { result }), result === 'confirmed' ? 'Confirmed; rider can start' : 'Booking cancelled'); }
async function resolveAlert(id) { await act(() => api('POST', `/api/admin/alerts/${id}/resolve`), 'Resolved'); }
async function riderStatus(id, s) { await act(() => api('POST', `/api/admin/riders/${id}/status`, { status: s }), 'Rider status updated'); }
async function eventsModal(id) {
  const b = await api('GET', '/api/bookings/' + id).catch(() => null); if (!b) return;
  modal(`<h3>${esc(b.code)} · activity</h3><div class="small muted mb">${esc(b.patient_name)} · ${esc(b.addr)}, ${esc(b.sector)}</div>
    <div class="log">${b.events.map(e => `<div><span>${fmtTime(e.ts)}</span><span>${esc(e.text)}</span></div>`).join('')}</div>
    ${b.photo ? `<div class="mt"><a href="/uploads/${esc(b.photo)}" target="_blank">View box photo</a></div>` : ''}<button class="btn block mt" onclick="closeModal()">Close</button>`, { wide: true });
}
async function summary() {
  const s = await act(() => api('GET', '/api/admin/summary'));
  if (!s) return;
  $('#asum').innerHTML = `<div class="card mb"><div class="row"><b>Daily summary · ${esc(s.generated)}</b><button class="btn sm plain" onclick="speak()">▶ Listen</button></div><p class="small mt" id="sumtxt">${esc(s.text)}</p>
    <div class="tiny muted">Generated from recorded facts only. In production this is written by the AI service and can be sent as text or voice.</div></div>`;
}
function speak() { try { const u = new SpeechSynthesisUtterance($('#sumtxt').textContent); u.lang = 'en-IN'; speechSynthesis.cancel(); speechSynthesis.speak(u); } catch (e) { toast('Voice not supported in this browser', 'err'); } }
async function saveSettings() {
  const settings = {}; ['offer_window', 'slot_capacity', 'geofence_m', 'sim_speed'].forEach(k => { const el = $('#s_' + k); if (el) settings[k] = el.value; });
  const sectors = {}; document.querySelectorAll('.sec-t').forEach(c => { sectors[c.dataset.n] = c.checked; });
  if (await act(() => api('POST', '/api/admin/settings', { settings, sectors }), 'Settings saved')) S.cfg = await api('GET', '/api/config');
}
async function resetDemo() {
  modal(`<h3>Reset demo data?</h3><p class="small muted">All bookings made during the demo are removed and everyone is logged out.</p>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn red" id="ry">Reset</button></div>`);
  $('#ry').onclick = async () => { if (await act(() => api('POST', '/api/admin/reset'), 'Demo data reset')) { closeModal(); logout(); } };
}

/* ------------------------------------------------------------ distributor */
async function distPage() {
  $('#app').innerHTML = deskShell('dist', 'Distributor', [['', 'Orders']], '', '<div id="dst">Loading…</div>');
  every(4000, async () => {
    const d = await api('GET', '/api/distributor/home').catch(() => null); if (!d || !$('#dst')) return;
    $('#dst').innerHTML = `<div class="d-head"><div><h1>${esc(d.user.name)}</h1><div class="muted">Basic dashboard: pickups and deliveries in the network. The full distributor workflow will be confirmed with the client.</div></div></div>
      <div class="panel"><table class="tbl"><tr><th>Order</th><th>From</th><th>To</th><th>Boxes</th><th>Vehicle</th><th>Status</th><th>Rider</th><th>Deadline</th></tr>
      ${d.orders.map(b => `<tr><td><b>${esc(b.code)}</b></td><td>${esc(b.pickup_name)}<div class="tiny muted">${esc(b.sector)}</div></td><td>${esc(b.lab.name)}</td><td>${b.boxes}</td><td>${esc(b.vehicle)}</td>
        <td>${pill(b.status, b.type)}</td><td>${esc(b.rider ? b.rider.name : '—')}</td><td class="small">${b.sla_left_min != null && !['DELIVERED'].includes(b.status) ? esc(slaText(b)) : ''}</td></tr>`).join('')}</table></div>`;
  });
}

route();
