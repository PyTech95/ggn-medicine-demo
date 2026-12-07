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
