'use strict';
/* v5: app entry with location, partner logins, patient tests list, family contacts, medicine chat, clinic portal,
   partner plans, rider lab-drop rounds, bulk orders between shops and distributors, and the Admin pages for plans,
   insights (labs, rider km), staff HR and the new wallet and referral settings. */

/* ------------------------------------------------------------ location first (inside the app) */
function locNeeded() { return APP && S.cfg && S.cfg.settings && S.cfg.settings.location_required; }
function getLoc(timeout = 12000) {
  return new Promise(res => {
    if (!navigator.geolocation) return res({ err: 'none' });
    navigator.geolocation.getCurrentPosition(p => res({ lat: p.coords.latitude, lng: p.coords.longitude }),
      e => res({ err: e.code === 1 ? 'denied' : 'unavailable' }), { enableHighAccuracy: true, timeout, maximumAge: 120000 });
  });
}
const IOS = /iPhone|iPad|SwansetuApp\S* iOS/.test(navigator.userAgent);
function skipLocation() { try { localStorage.setItem('ggn_loc_skip', '1'); } catch (e) { /* ignore */ } S.locOk = true; route(); }
async function ensureLocation() {
  if (!locNeeded() || S.locOk) return true;
  const r = await getLoc();
  if (r.lat) { S.locOk = true; S.loc = r; try { localStorage.setItem('ggn_loc', JSON.stringify(r)); } catch (e) { /* ignore */ } return true; }
  if (IOS) { let skip = false; try { skip = localStorage.getItem('ggn_loc_skip') === '1'; } catch (e) { /* ignore */ } if (skip) { S.locOk = true; return true; } }
  if (r.err === 'unavailable' || r.err === 'none') { S.locOk = true; return true; }   // no GPS fix right now: do not lock anyone out
  const B = BRAND();
  if (IOS) {   // Apple: respect the answer. Say what location is for, link to Settings, and let the person go on
    authFrame('Location is off', `You can use ${esc(B.name)} without it.`,
      `<div class="card"><b>What location adds</b><ul class="small"><li>Labs and medical shops sorted by distance.</li><li>Your address pinned on the map for the collector or rider.</li></ul>
        <p class="small muted">Without it, type your address and place the pin yourself. You can change this at any time in Settings.</p></div>
       <button class="btn green block mt" onclick="skipLocation()">Continue without location</button>
       <a class="btn ghost block mt" href="app-settings:">Open Settings</a>`, { small: true });
    return false;
  }
  $('#app').innerHTML = `<div class="m-wrap"><div class="m-shell" style="background:#fff"><div class="app-hero">${LOGO_FULL}<h1>Turn on location</h1>
    <p>${esc(B.name)} needs your location to find the nearest collector, lab and medicine shop and to pin your address.</p></div>
    <div class="m-body"><div class="card"><b>How to allow it</b><ol class="small">
      <li>Open your phone’s <b>Settings</b>.</li><li>Find <b>${esc(B.name)}</b> (under Apps → ${esc(B.name)} → Permissions).</li>
      <li>Set Location to <b>Allow while using the app</b>, then come back here.</li></ol></div>
      <button class="btn green block mt" onclick="route()">I have turned it on</button>
      <p class="tiny muted center mt">We use your location only while you use the app. <a href="/privacy">Privacy</a></p></div></div></div>`;
  return false;
}

/* ------------------------------------------------------------ app entry: location first, then Sign up or Log in (v6.js) */
async function appEntry() {
  if (S.user && (!APP_ROLE || S.user.role === APP_ROLE)) { location.hash = HOME[S.user.role]; return; }
  if (APP_ROLE) return appLogin();
  if (!await locationFirst()) return;
  return welcomeScreen();
}
function doorLogin() { location.hash = '#/login'; }
async function pwLogin() {
  const r = await act(() => api('POST', '/api/auth/password-login', { ident: $('#pid').value, password: $('#ppw').value }));
  if (!r) return;
  setSession(r.token, r.user); location.hash = HOME[r.user.role];
}
function passwordModal() {
  modal(`<h3>Password</h3><p class="small muted">Set a password to log in with your ID and password instead of a one-time code.</p>
    ${S.user.password_hash ? '<label class="f" for="pwc">Current password</label><input class="in" id="pwc" type="password" autocomplete="current-password">' : ''}
    <label class="f" for="pwn">New password (8 or more characters)</label><input class="in" id="pwn" type="password" autocomplete="new-password">
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="pwgo">Save password</button></div>`);
  $('#pwgo').onclick = async () => { if (await act(() => api('POST', '/api/me/password', { password: $('#pwn').value, current: $('#pwc') ? $('#pwc').value : '' }), 'Password saved')) { S.user.password_hash = 'set'; closeModal(); } };
}

/* ------------------------------------------------------------ patient: all tests, family contacts */
async function patientTests() {
  $('#app').innerHTML = mobileShell('Tests', 'Every home collection and report', '<div id="pt">Loading…</div>', { nav: patientNav('book'), role: 'patient' });
  const d = await api('GET', '/api/patient/home').catch(() => null);
  if (!d || !$('#pt')) return;
  S.home = d;
  const open = d.bookings.filter(b => !['DELIVERED', 'REPORT_READY', 'CANCELLED', 'SAMPLE_REJECTED'].includes(b.status));
  const rep = d.bookings.filter(b => b.status === 'REPORT_READY'), other = d.bookings.filter(b => ['DELIVERED', 'CANCELLED', 'SAMPLE_REJECTED'].includes(b.status));
  $('#pt').innerHTML = `<a class="btn green block" href="#/p/book">Book a home collection</a>
    <div class="sec">In progress</div>${open.length ? open.map(bookingCard).join('') : '<div class="card small muted">Nothing in progress.</div>'}
    <div class="sec">Reports</div>${rep.length ? rep.map(b => `<a class="card bcard" href="#/p/r/${b.id}"><div class="row"><b>${esc(b.patient_name)}</b><span class="btn sm">Open</span></div><div class="small muted">${esc(testsText(b))}</div><div class="tiny muted">${esc(b.lab ? b.lab.name : '')} · ${esc(b.code)} · ${fmtDay(b.report_at)}</div></a>`).join('') : '<div class="card small muted">Reports appear here as soon as the lab releases them.</div>'}
    ${other.length ? '<div class="sec">Other</div>' + other.map(bookingCard).join('') : ''}`;
}
function memberModal(m) {
  modal(`<div class="row"><h3>${esc(m.name)}</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <div class="row gap"><div class="grow"><label class="f" for="emn">Name</label><input class="in" id="emn" value="${esc(m.name)}"></div><div><label class="f" for="ema">Age</label><input class="in" id="ema" inputmode="numeric" maxlength="3" style="width:90px" value="${m.age || ''}"></div></div>
    ${m.relation === 'Self' ? '' : `<div class="row gap"><div class="grow"><label class="f" for="emp">Their mobile (WhatsApp)</label><input class="in" id="emp" inputmode="numeric" maxlength="10" value="${esc(m.phone || '')}" placeholder="Optional"></div>
    <div class="grow"><label class="f" for="eme">Their email</label><input class="in" id="eme" type="email" value="${esc(m.email || '')}" placeholder="Optional"></div></div>
    <label class="chk mt ${m.send_reports !== 0 ? 'on' : ''}"><input type="checkbox" id="ems" ${m.send_reports !== 0 ? 'checked' : ''}><div class="small">Send their reports and bills to them too</div></label>`}
    <div class="row mt">${m.relation === 'Self' ? '<span></span>' : `<button class="btn ghost red-t" onclick="closeModal();delMember(${m.id})">Remove</button>`}<button class="btn" id="emgo">Save</button></div>`);
  $('#emgo').onclick = async () => {
    const body = { name: $('#emn').value, age: parseInt($('#ema').value) || null };
    if ($('#emp')) Object.assign(body, { phone: $('#emp').value, email: $('#eme').value, send_reports: $('#ems').checked });
    if (await act(() => api('PUT', '/api/patient/members/' + m.id, body), 'Saved')) closeModal();
  };
}

/* ------------------------------------------------------------ medicine chat (patient and shop) */
async function medChat(id) {
  const box = modal(`<div class="row"><h3>Chat</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div><div id="mcl" class="chat-list">Loading…</div>
    <form class="row gap mt" onsubmit="event.preventDefault();medSend(${id})"><input class="in grow" id="mct" placeholder="Write a message" maxlength="500" aria-label="Message"><button class="btn">Send</button></form>
    <label class="btn sm ghost mt">Send a photo<input type="file" accept="image/*,.pdf" class="hide" onchange="medPhoto(${id}, this)"></label>`, { wide: true });
  const load = async () => {
    const rows = await api('GET', `/api/meds/${id}/msgs`).catch(() => null);
    const el = $('#mcl'); if (!rows || !el) return;
    const me = S.user.role === 'patient' ? 'patient' : 'shop';
    el.innerHTML = rows.length ? rows.map(r => `<div class="msg ${r.sender === me ? 'me' : ''}"><div class="tiny muted">${esc(r.name)} · ${fmtDT(r.ts)}</div>${r.photo_url ? `<a href="${esc(r.photo_url)}" target="_blank" rel="noopener">${esc(r.text)} ↗</a>` : esc(r.text)}</div>`).join('')
      : '<div class="small muted">No messages yet. Ask about stock, substitutes or the delivery.</div>';
    el.scrollTop = el.scrollHeight;
  };
  await load();
  const t = setInterval(() => { if (!$('#mcl')) clearInterval(t); else load(); }, 4000);
  return box;
}
async function medSend(id) {
  const v = $('#mct').value.trim(); if (!v) return;
  if (await act(() => api('POST', `/api/meds/${id}/msgs`, { text: v }))) { $('#mct').value = ''; medChat(id); }
}
async function medPhoto(id, input) {
  const f = input.files[0]; if (!f) return;
  const fd = new FormData(); fd.append('file', f);
  if (await act(() => api('POST', `/api/meds/${id}/photo`, undefined, fd), 'Photo sent')) { if ($('#mcl')) medChat(id); }
}

/* ------------------------------------------------------------ partner plan (lab, clinic, distributor, shop) */
async function planPanel(sel) {
  const d = await api('GET', '/api/partner/subscription').catch(e => { toast(e.message, 'err'); return null; });
  const el = $(sel); if (!d || !el) return;
  el.innerHTML = `<div class="d-head"><div><h1>Your ${esc(BRAND().name)} plan</h1><div class="muted">${esc(d.kind_label)} · ${esc(d.name)}</div></div></div>
    <div class="kpis"><div class="kpi ${d.expired ? 'warn' : d.due_soon ? 'warn' : 'good'}"><div class="l">${d.expired ? 'Plan ended' : d.trial ? 'Free trial until' : 'Paid until'}</div><div class="v" style="font-size:20px">${fmtDay(d.valid_until)}</div><div class="tiny muted">${d.expired ? 'Service is paused' : d.days_left + ' days left'}</div></div>
      <div class="kpi"><div class="l">Price</div><div class="v" style="font-size:20px">${rupee(d.price_month)}</div><div class="tiny muted">per month</div></div></div>
    ${d.expired ? `<div class="note amber">Your plan has ended, so new orders and pickups are paused. Renew below to continue at once.</div>` : d.due_soon ? '<div class="note amber">Your plan ends in less than 2 days. Renew now so orders keep coming.</div>' : ''}
    <div class="panel"><div class="ph">Renew or extend</div><div class="pb"><div class="grid3">${d.plans.map(p => `<div class="card center"><b>${p.months} month${p.months > 1 ? 's' : ''}</b><div class="v" style="font-size:22px;margin:6px 0">${rupee(p.amount)}</div>${p.months === 6 && p.amount < 6 * d.price_month ? `<div class="tiny ok">Save ${rupee(6 * d.price_month - p.amount)}</div>` : ''}<button class="btn block mt" onclick="payPlan(${p.months}, ${p.amount})">Pay ${rupee(p.amount)}</button></div>`).join('')}</div>
      <p class="tiny muted mt">Plans are paid in advance. We remind you every day from two days before the end date.</p></div></div>
    ${d.history.length ? `<div class="panel mt"><div class="ph">Payments</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Paid on</th><th>Months</th><th>Amount</th><th>Valid</th><th>Method</th></tr></thead><tbody>${d.history.map(h => `<tr><td>${fmtDay(h.created)}</td><td>${h.months}</td><td>${rupee(h.amount)}</td><td class="small">${fmtDay(h.start)} – ${fmtDay(h.end)}</td><td class="small">${esc(h.method)}</td></tr>`).join('')}</tbody></table></div></div>` : ''}`;
}
async function payPlan(months, amount) {
  if (!S.cfg.demo) {   // production: paid by UPI or bank transfer, the team renews the plan
    const B = BRAND();
    modal(`<h3>Renew: ${months} month${months > 1 ? 's' : ''}, ${rupee(amount)}</h3><p class="small">Pay ${rupee(amount)} by UPI or bank transfer and send the payment reference to our team. We renew your plan as soon as the payment is matched.</p>
      <div class="card small"><div>Phone: <b>${esc(B.support_phone)}</b></div><div>Email: <b>${esc(B.support_email)}</b></div></div>
      <div class="row mt"><button class="btn" onclick="closeModal()">OK</button></div>`);
    return;
  }
  if (!await confirmBox(`Pay ${rupee(amount)}?`, S.cfg.demo ? 'Demo payment: no money moves.' : 'You will be taken to the payment page.', 'Pay', 'green')) return;
  if (await act(() => api('POST', '/api/partner/subscription/pay', { months, result: 'success' }), 'Plan renewed')) route();
}
function planPage() {
  if (!S.user) { location.hash = '#/'; return; }
  const shell = S.user.role === 'clinic' ? 'clinic' : S.user.role === 'lab' ? 'lab' : 'dist';
  if (shell === 'dist') { location.hash = '#/dist/plan'; return; }
  if (shell === 'lab') { location.hash = '#/lab/plan'; return; }
  location.hash = '#/clinic/plan';
}

/* ------------------------------------------------------------ clinic portal */
const CLINIC_TABS = [['', 'Send samples'], ['history', 'Pickups'], ['plan', 'Plan'], ['support', 'Support']];
async function clinicPage(tab = '') {
  $('#app').innerHTML = deskShell('clinic', 'Clinic', CLINIC_TABS, tab || '', '<div id="cln">Loading…</div>');
  refreshBell();
  if (tab === 'plan') return planPanel('#cln');
  if (tab === 'support') { $('#cln').innerHTML = '<div class="d-head"><div><h1>Support</h1><div class="muted">Write to the operations team about pickups, labs or your plan.</div></div></div><div id="supp"></div>'; helpDesk('#supp'); return; }
  every(5000, async () => {
    if ($('#modal').classList.contains('on')) return;
    const d = await api('GET', '/api/clinic/home').catch(() => null);
    if (!d || !$('#cln')) return;
    S.cl = d;
    const c = d.clinic, open = d.pickups.filter(p => !['DELIVERED', 'CANCELLED'].includes(p.status));
    const rows = list => `<div class="scroll-x"><table class="tbl"><thead><tr><th>Pickup</th><th>Samples</th><th>Lab</th><th>Status</th><th>Rider</th><th></th></tr></thead><tbody>${list.map(p => `<tr><td><b>${esc(p.code)}</b><div class="tiny muted">${fmtDT(p.created)}</div></td><td>${p.samples || p.tubes || p.boxes}</td><td>${esc(p.lab_name)}</td><td>${pill(p.status)}</td><td class="small">${esc(p.rider ? p.rider.name : '—')}</td>
      <td class="nowrap">${p.track_url ? `<a class="btn sm plain" href="${esc(p.track_url)}" target="_blank" rel="noopener">Track</a>` : ''}${['BOOKED', 'OFFERED', 'ASSIGNED', 'CONFIRMED'].includes(p.status) ? ` <button class="btn sm ghost" onclick="clinicCancel(${p.id})">Cancel</button>` : ''}</td></tr>`).join('') || '<tr><td colspan="6" class="muted">None yet.</td></tr>'}</tbody></table></div>`;
    if (tab === 'history') { $('#cln').innerHTML = `<div class="d-head"><div><h1>Pickups</h1><div class="muted">${d.month.n} pickups and ${d.month.boxes} boxes in the last 30 days</div></div></div><div class="panel">${rows(d.pickups)}</div>`; return; }
    if ($('#clform')) { setHtml($('#clopen'), rows(open)); return; }
    $('#cln').innerHTML = `${d.loc_set ? '' : `<div class="note amber loc-ask"><b>Share your clinic's location.</b> Riders use it to find you. Tap this while you are at the clinic. <button class="btn sm" onclick="clinicShareLoc('${esc(d.loc_path)}')">Share this location</button></div>`}<div class="d-head"><div><h1>${esc(c.name)}</h1><div class="muted">${esc(c.sector)}${c.chain ? ' · ' + esc(c.chain) + ' network' : ''}${d.plan.expired ? ' · plan ended' : d.plan.due_soon ? ' · plan ends soon' : ''}</div></div></div>
      <div class="grid2"><div class="panel"><div class="ph">Samples ready? Call a rider</div><form class="pb" id="clform" onsubmit="event.preventDefault();clinicPickup()">
        <label class="f">Send to</label><div class="col">${d.labs.map(l => `<label class="chk ${l.id === c.default_lab_id ? 'on' : ''}"><input type="radio" name="clab" value="${l.id}" ${l.id === (c.default_lab_id || d.labs[0].id) ? 'checked' : ''} onchange="$$('#clform .chk').forEach(x=>x.classList.toggle('on', x.contains(this)))">
          <div class="grow"><div class="row"><b>${esc(l.name)}</b>${l.id === c.default_lab_id ? '<span class="pill teal">Usual lab</span>' : ''}</div><div class="tiny muted">${l.km} km${l.rating ? ' · ★ ' + l.rating : ''}${l.chain ? ' · ' + esc(l.chain) : ''}</div></div></label>`).join('') || '<div class="note small">No lab is open to your clinic yet. Call support.</div>'}</div>
        <div class="row gap wrap"><div><label class="f" for="cls">Samples</label><input class="in" id="cls" type="number" min="1" value="1" style="width:110px"></div><div><label class="f" for="clb">Boxes</label><input class="in" id="clb" type="number" min="1" value="1" style="width:110px"></div>
          <div class="grow" style="min-width:132px"><label class="f" for="cld">Deliver within</label><select class="in" id="cld"><option value="60">1 hour</option><option value="120" selected>2 hours</option><option value="240">4 hours</option></select></div></div>
        <label class="f" for="cln2">Note for the rider (optional)</label><input class="in" id="cln2" placeholder="e.g. Ask for the front desk">
        <div class="row gap mt"><button class="btn green grow">Call a rider</button><button type="button" class="btn ghost" onclick="clinicDefault()">Make the chosen lab my usual lab</button></div></form></div>
      <div class="panel"><div class="ph">On the way</div><div id="clopen">${rows(open)}</div></div></div>`;
  });
}
async function clinicPickup() {
  const lab = $('input[name=clab]:checked'); if (!lab) return toast('Choose the lab', 'err');
  const r = await act(() => api('POST', '/api/clinic/pickups', { lab_id: +lab.value, samples: +$('#cls').value, boxes: +$('#clb').value, deadline_min: +$('#cld').value, notes: $('#cln2').value }), 'Rider requested');
  if (r) clinicPage('');
}
async function clinicDefault() { const lab = $('input[name=clab]:checked'); if (lab && await act(() => api('POST', '/api/clinic/default-lab', { lab_id: +lab.value }), 'Usual lab saved')) clinicPage(''); }
async function clinicCancel(id) { if (await confirmBox('Cancel this pickup?', 'The rider is told at once.', 'Cancel pickup')) await act(() => api('POST', `/api/clinic/pickups/${id}/cancel`), 'Pickup cancelled'); }

/* ------------------------------------------------------------ rider: lab drop rounds and handover */
async function riderBag() {
  const el = $('#rbag'); if (!el) return;
  const d = await api('GET', '/api/rider/bag').catch(() => null);
  if (!d || !$('#rbag')) return;
  S.bag = d;
  const t = nowS(), box = n => `${n} box${n > 1 ? 'es' : ''}`;
  // boxes another rider wants to give me: I take them only by entering the code on his screen
  const inc = (d.incoming || []).map(g => `<div class="card hl"><div class="row"><div><div class="tiny muted">Samples for you</div><b>${esc(g.from_name)} is handing you ${box(g.samples.length)}</b></div><span class="pill amber">Waiting for you</span></div>
    <div class="tiny muted mt">${g.samples.map(s => esc(s.box || s.code) + (s.count ? ` · ${s.count} ${esc(s.unit)}` : '')).join(' · ')}${g.labs.length ? ' · for ' + esc(g.labs.join(', ')) : ''}</div>
    <p class="small mt">Check the sealed boxes, then enter the 4-digit code on ${esc(g.from_name.split(' ')[0])}’s screen. The boxes move to your name only then.</p>
    <div class="row gap"><input class="in big grow" id="hoc${g.from_id}" inputmode="numeric" maxlength="4" placeholder="••••" aria-label="Handover code"><button class="btn green nowrap" onclick="acceptHandover(${g.from_id})">Take the boxes</button></div>
    <button class="btn plain block sm" onclick="declineHandover(${g.from_id})">I cannot take them</button></div>`).join('');
  const mine = d.groups.map(g => {
    const late = g.drop_by < t, soon = g.drop_by - t < 1800;
    const free = g.samples.filter(s => !s.handover), wait = {};
    g.samples.filter(s => s.handover).forEach(s => { const k = s.handover.code + '|' + s.handover.to_name; (wait[k] = wait[k] || { h: s.handover, ids: [] }).ids.push(s.id); });
    return `<div class="card ${late ? 'warn' : soon ? 'hl' : ''}"><div class="row"><div><div class="tiny muted">${g.samples.some(s => s.kind === 'home') ? 'Lab drop round' : 'Deliver to the lab'}</div><b>${esc(g.lab.name)} by ${fmtTime(g.drop_by)}</b></div><span class="pill ${late ? 'red' : 'teal'}">${g.samples.length} sample${g.samples.length > 1 ? 's' : ''}</span></div>
    <div class="tiny muted mt">${g.samples.map(s => esc(s.code) + (s.box ? ' · box ' + esc(s.box) : '')).join(' · ')}</div>
    ${late ? '<div class="small mt">This round has passed. Drop now or hand the samples to a rider who is closer.</div>' : ''}
    ${Object.values(wait).map(w => `<div class="otp-box mt"><span>Handover code for ${esc(w.h.to_name)}</span><b>${esc(w.h.code)}</b></div>
      <p class="tiny muted">Show this code to ${esc(w.h.to_name.split(' ')[0])} when you give ${box(w.ids.length)}. They stay in your name until the code is entered in ${esc(w.h.to_name.split(' ')[0])}’s app.</p>
      <button class="btn sm plain" onclick="cancelHandover(${jsArg(w.ids)})">Cancel this handover</button>`).join('')}
    ${free.length ? `<button class="btn sm ghost mt" onclick="handoverModal(${jsArg(free.map(s => s.id))}, ${jsArg(g.lab.name)})">Hand over to another rider</button>` : ''}</div>`; }).join('');
  // drawn only when something changed, so a code being typed is not wiped by the refresh
  setHtml(el, inc + mine);
}
const nowS = () => Date.now() / 1000;
function handoverModal(ids, lab) {
  const peers = (S.bag && S.bag.peers) || [];
  modal(`<h3>Hand over for the ${esc(lab)} drop</h3><p class="small muted">Choose the rider you are meeting. You get a 4-digit code to show them; when they enter it in their app, the boxes move to their name. Your visit is still paid to you, and cash you collected stays in your account.</p>
    <div class="col">${peers.map((p, i) => `<label class="chk ${i === 0 ? 'on' : ''}"><input type="radio" name="hp" value="${p.id}" ${i === 0 ? 'checked' : ''} onchange="$$('.mbox .chk').forEach(x=>x.classList.toggle('on', x.contains(this)))"><div><b>${esc(p.name)}</b><div class="tiny muted">${p.km != null ? p.km + ' km away · ' : ''}${esc(p.status)}</div></div></label>`).join('') || '<div class="note small">No other rider is on duty right now. Drop the samples yourself, or call the team.</div>'}</div>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="hgo" ${peers.length ? '' : 'disabled'}>Get the code</button></div>`);
  if ($('#hgo')) $('#hgo').onclick = async () => {
    const p = $('input[name=hp]:checked'); if (!p) return;
    const r = await act(() => api('POST', '/api/rider/handover', { rider_id: +p.value, booking_ids: ids }));
    if (r) { closeModal(); await riderBag(); toast(`Show the code ${r.code} to ${r.to_name}`); }
  };
}
async function acceptHandover(from) {
  const c = (($('#hoc' + from) || {}).value || '').trim();
  if (c.length !== 4) return toast('Enter the 4-digit code the other rider shows you', 'err');
  if (await act(() => api('POST', '/api/rider/handover/accept', { from_id: from, code: c }), 'The boxes are now with you')) riderBag();
}
async function declineHandover(from) {
  if (!await confirmBox('Not taking these boxes?', 'They stay with the other rider, who is told at once.', 'I cannot take them')) return;
  if (await act(() => api('POST', '/api/rider/handover/decline', { from_id: from }), 'The other rider has been told')) riderBag();
}
async function cancelHandover(ids) { if (await act(() => api('POST', '/api/rider/handover/cancel', { booking_ids: ids }), 'Handover cancelled; the boxes stay with you')) riderBag(); }

/* ------------------------------------------------------------ bulk orders: shop ⇄ distributor */
async function distB2B() {
  const el = $('#dst'); if (!el) return;
  const orders = await api('GET', '/api/b2b/orders').catch(() => []);
  const shop = isPharmacy();
  const st = s => ({ REQUESTED: 'amber', DISPATCHED: 'teal', REJECTED: 'red', CANCELLED: 'grey' })[s] || 'teal';
  const table = `<div class="scroll-x"><table class="tbl"><thead><tr><th>Order</th><th>${shop ? 'Distributor' : 'Shop'}</th><th>Items</th><th>Total</th><th>Status</th><th></th></tr></thead><tbody>
    ${orders.map(o => `<tr><td><b>${esc(o.code)}</b><div class="tiny muted">${fmtDT(o.created)}</div></td><td>${esc((shop ? o.dist : o.shop).name)}<div class="tiny muted">${esc((shop ? o.dist : o.shop).sector)}</div></td>
      <td class="small" style="max-width:320px">${esc(o.items.map(i => `${i.name} × ${i.qty}`).join(', '))}${o.note ? `<div class="tiny muted">Note: ${esc(o.note)}</div>` : ''}${o.reply ? `<div class="tiny muted">Reply: ${esc(o.reply)}</div>` : ''}</td>
      <td class="nowrap">${rupee(o.total)}<div class="tiny muted">${o.pay_method === 'cod' ? 'Pay on delivery' : 'On credit'}</div></td><td><span class="pill ${st(o.status)}">${esc(o.status.toLowerCase())}</span>${o.delivery ? `<div class="tiny muted">${esc(o.delivery.code)} · ${esc(o.delivery.status.replace(/_/g, ' ').toLowerCase())}</div>` : ''}${o.delivery && o.delivery.otp ? `<div class="small mt">OTP for the rider <b class="big-code sm">${esc(o.delivery.otp)}</b><div class="tiny muted">Tell it to the rider when you have the goods.</div></div>` : ''}</td>
      <td class="nowrap">${!shop && o.status === 'REQUESTED' ? `<button class="btn sm green" onclick="b2bAct(${o.id},'accept')">Accept and dispatch</button> <button class="btn sm ghost" onclick="b2bAct(${o.id},'reject')">Decline</button>` : ''}${shop && o.status === 'REQUESTED' ? `<button class="btn sm ghost" onclick="b2bAct(${o.id},'cancel')">Cancel</button>` : ''}${o.delivery && o.delivery.track ? ` <a class="btn sm plain" href="${esc(o.delivery.track)}" target="_blank" rel="noopener">Track</a>` : ''}</td></tr>`).join('') || '<tr><td colspan="6" class="muted">No bulk orders yet.</td></tr>'}</tbody></table></div>`;
  el.innerHTML = `<div class="d-head"><div><h1>${shop ? 'Bulk order from distributors' : 'Orders from shops'}</h1><div class="muted">${shop ? 'Compare distributors’ rates, order in bulk; our rider brings it and you pay the distributor.' : 'Medicine shops order from your stock. Accept to dispatch with our rider; stock goes down automatically.'}</div></div></div>
    ${shop ? `<div class="panel"><div class="ph">Find a medicine</div><div class="pb"><form class="row gap" onsubmit="event.preventDefault();b2bSearch()"><input class="in grow" id="bq" placeholder="e.g. cough syrup, amoxicillin, insulin" aria-label="Search"><button class="btn">Compare rates</button></form><div id="bres" class="mt"></div><div id="bcart" class="mt"></div></div></div>` : ''}
    <div class="panel mt"><div class="ph">${shop ? 'Your bulk orders' : 'Incoming and past orders'}</div>${table}</div>`;
  if (shop) { S.cart = S.cart || { dist: null, items: {} }; b2bSearch(); renderCart(); }
}
async function b2bSearch() {
  const rows = await api('GET', '/api/b2b/catalog?s=' + encodeURIComponent(($('#bq') || {}).value || '')).catch(() => []);
  S.b2bRows = rows;
  const el = $('#bres'); if (!el) return;
  el.innerHTML = rows.length ? `<div class="scroll-x"><table class="tbl"><thead><tr><th>Medicine</th><th>Distributor</th><th>Rate</th><th>MRP</th><th>Stock</th><th>Qty</th></tr></thead><tbody>${rows.slice(0, 60).map(r => `<tr class="${r.cheapest ? 'hl-row' : ''}"><td><b>${esc(r.name)}</b><div class="tiny muted">${esc(r.pack)}</div></td><td class="small">${esc(r.dist_name)}<div class="tiny muted">${r.km} km</div></td>
    <td class="nowrap"><b>${rupee(r.price)}</b>${r.cheapest ? ' <span class="pill green">Lowest</span>' : ''}</td><td class="small">${rupee(r.mrp)}</td><td>${r.stock > 0 ? r.stock : '<span class="pill red">Out</span>'}</td>
    <td class="nowrap"><input class="in" type="number" min="1" style="width:80px" id="bqq${r.id}" placeholder="Qty" aria-label="Quantity"> <button class="btn sm" onclick="addCart(${r.id})" ${r.stock > 0 ? '' : 'disabled'}>Add</button></td></tr>`).join('')}</tbody></table></div>`
    : '<div class="small muted">No distributor lists this medicine yet.</div>';
}
function addCart(pid) {
  const r = S.b2bRows.find(x => x.id === pid), q = parseInt($('#bqq' + pid).value) || 0;
  if (q <= 0) return toast('Enter a quantity', 'err');
  if (q > r.stock) return toast(`${r.dist_name} has ${r.stock} in stock. Order that many or fewer.`, 'err');
  if (S.cart.dist && S.cart.dist !== r.dist_id && Object.keys(S.cart.items).length) return toast('One order goes to one distributor. Place this order first, or clear it.', 'err');
  S.cart.dist = r.dist_id; S.cart.distName = r.dist_name; S.cart.items[pid] = { ...r, qty: q }; renderCart();
}
function renderCart() {
  const el = $('#bcart'); if (!el) return;
  const items = Object.values(S.cart.items);
  if (!items.length) { el.innerHTML = ''; return; }
  const total = items.reduce((s, i) => s + i.qty * i.price, 0);
  el.innerHTML = `<div class="card hl"><div class="row"><b>Order to ${esc(S.cart.distName)}</b><button class="btn sm plain" onclick="S.cart={dist:null,items:{}};renderCart()">Clear</button></div>
    <table class="mini">${items.map(i => `<tr><td>${esc(i.name)} × ${i.qty}</td><td class="r">${rupee(i.qty * i.price)}</td></tr>`).join('')}<tr><td><b>Total</b></td><td class="r"><b>${rupee(total)}</b></td></tr></table>
    <div class="row gap mt"><input class="in grow" id="bnote" placeholder="Note, e.g. need by 6 PM"><select class="in" id="bpay"><option value="cod">Pay on delivery</option><option value="credit">On credit</option></select><button class="btn green" onclick="placeB2B()">Place order</button></div></div>`;
}
async function placeB2B() {
  const items = Object.values(S.cart.items).map(i => ({ product_id: i.id, qty: i.qty }));
  if (await act(() => api('POST', '/api/b2b/orders', { dist_id: S.cart.dist, items, note: $('#bnote').value, pay_method: $('#bpay').value }), 'Order sent to the distributor')) { S.cart = { dist: null, items: {} }; distB2B(); }
}
async function b2bAct(id, action) {
  let body = {};
  if (action === 'reject') { const r = await promptBox('Decline this order', 'Reason the shop will see', { options: ['Out of stock', 'Rate has changed, please reorder', 'Cannot deliver today', 'Other'], yes: 'Decline', cls: 'red' }); if (r == null) return; body.reason = r; }
  if (action === 'cancel' && !await confirmBox('Cancel this order?', 'The distributor is told at once.', 'Cancel order')) return;
  if (await act(() => api('POST', `/api/b2b/orders/${id}/${action}`, body), { accept: 'Dispatched with a rider', reject: 'Declined', cancel: 'Cancelled' }[action])) distB2B();
}

/* ------------------------------------------------------------ Admin: plans, insights, staff HR, v5 settings */
async function adminPlans() {
  const d = await act(() => api('GET', '/api/admin/plans')); if (!d) return;
  const st = p => p.expired ? '<span class="pill red">Ended</span>' : p.due_soon ? '<span class="pill amber">Ends soon</span>' : p.trial ? '<span class="pill teal">Trial</span>' : '<span class="pill green">Paid</span>';
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Partner plans</h1><div class="muted">Labs, clinics, distributors and medicine shops pay in advance. ${d.trial_days}-day free trial for new partners. Prices and trial are in Settings.</div></div></div>
    <div class="kpis"><div class="kpi warn"><div class="l">Ended</div><div class="v">${d.partners.filter(p => p.expired).length}</div></div><div class="kpi"><div class="l">Ending within 2 days</div><div class="v">${d.partners.filter(p => p.due_soon).length}</div></div>
      <div class="kpi"><div class="l">On trial</div><div class="v">${d.partners.filter(p => p.trial && !p.expired).length}</div></div><div class="kpi good"><div class="l">Collected, 30 days</div><div class="v">${rupee(d.revenue_30d)}</div></div></div>
    <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Partner</th><th>Type</th><th>Valid until</th><th>Status</th><th>Price</th><th></th></tr></thead><tbody>
      ${d.partners.map(p => `<tr><td><b>${esc(p.name)}</b>${p.active ? '' : ' <span class="pill grey">inactive</span>'}</td><td>${esc(p.kind_label)}</td><td>${fmtDay(p.valid_until)}<div class="tiny muted">${p.expired ? 'ended' : p.days_left + ' days left'}</div></td><td>${st(p)}</td><td>${rupee(p.price_month)}/mo</td>
        <td class="nowrap">${isSuper() ? `<button class="btn sm" onclick="planExtend(${jsArg(p.kind)},${p.id},${p.price_month},${jsArg(p.name)})">Record payment</button>${p.expired ? '' : ` <button class="btn sm plain" onclick="planStop('${p.kind}',${p.id})">Stop</button>`}` : ''}</td></tr>`).join('')}</tbody></table></div></div>`;
}
function planExtend(kind, id, price, name) {
  modal(`<h3>Record payment · ${esc(name)}</h3><label class="f" for="pxm">Months</label><select class="in" id="pxm">${[1, 2, 3, 6, 12].map(m => `<option value="${m}">${m}</option>`).join('')}</select>
    <label class="f" for="pxa">Amount received (₹)</label><input class="in" id="pxa" inputmode="numeric" value="${price}">
    <label class="f" for="pxw">How</label><select class="in" id="pxw"><option value="upi">UPI</option><option value="bank">Bank transfer</option><option value="cash">Cash</option><option value="free">Free extension</option></select>
    <label class="f" for="pxn">Reference or note</label><input class="in" id="pxn">
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="pxgo">Extend plan</button></div>`);
  $('#pxm').onchange = () => { $('#pxa').value = price * +$('#pxm').value; };
  $('#pxgo').onclick = async () => { if (await act(() => api('POST', '/api/admin/plans/extend', { kind, id, months: +$('#pxm').value, amount: +$('#pxa').value, method: $('#pxw').value, note: $('#pxn').value }), 'Plan extended')) { closeModal(); adminPlans(); } };
}
async function planStop(kind, id) { if (await confirmBox('Stop this plan now?', 'The partner’s service pauses at once until they renew.', 'Stop plan')) { if (await act(() => api('POST', '/api/admin/plans/stop', { kind, id }), 'Plan stopped')) adminPlans(); } }

async function adminInsights() {
  const [ls, km] = await Promise.all([api('GET', '/api/admin/lab-stats').catch(() => null), api('GET', '/api/admin/rider-km?days=30').catch(() => null)]);
  if (!ls || !km) return;
  const gr = g => g == null ? '<span class="muted">—</span>' : `<span class="${g >= 0 ? 'ok' : 'red-t'}">${g >= 0 ? '▲' : '▼'} ${Math.abs(g)}%</span>`;
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Insights</h1><div class="muted">Only Admin sees this page: samples each lab gets and where from, and how far each rider rides for each kind of job</div></div></div>
    <div class="panel"><div class="ph">Samples per lab, last 6 months</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Lab</th>${ls.months.map(m => `<th class="r">${esc(m)}</th>`).join('')}<th class="r">Change</th><th class="r">Clinics this month</th><th class="r">Home patients this month</th><th>Rating</th></tr></thead><tbody>
      ${ls.labs.map(l => { const c = l.series[l.series.length - 1]; return `<tr><td><b>${esc(l.name)}</b>${l.chain ? `<div class="tiny muted">${esc(l.chain)}</div>` : ''}</td>${l.series.map(s => `<td class="r" title="${s.home} home · ${s.clinic_samples} from clinics">${s.samples}</td>`).join('')}<td class="r">${gr(l.growth)}</td><td class="r">${c.clinics}</td><td class="r">${c.patients}</td><td>${l.rating ? '★ ' + l.rating + ` <span class="tiny muted">(${l.ratings})</span>` : '—'}</td></tr>`; }).join('')}</tbody></table></div>
      <p class="tiny muted pb">Samples = home collections + samples brought from clinics. Use the growth to review each lab’s rates and commission.</p></div>
    <div class="panel mt"><div class="ph">Rider km by job type, last 30 days</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Rider</th><th class="r">Patient samples</th><th class="r">Clinic pickups</th><th class="r">Patient medicines</th><th class="r">Distributor deliveries</th><th class="r">Total km</th><th class="r">Jobs</th></tr></thead><tbody>
      ${km.riders.map(r => `<tr><td><b>${esc(r.name)}</b>${r.territory_id ? ` <span class="tiny muted">${esc(r.territory_id)}</span>` : ''}</td><td class="r">${r.patient_km}</td><td class="r">${r.clinic_km}</td><td class="r">${r.med_km}</td><td class="r">${r.dist_km}</td><td class="r"><b>${r.total_km}</b></td><td class="r">${r.jobs}</td></tr>`).join('')}</tbody></table></div></div>`;
}

async function adminHR() {
  const d = await act(() => api('GET', '/api/admin/hr')); if (!d) return;
  S.hr = d;
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Staff and payroll</h1><div class="muted">Salaries, joining letters, leave, PF, ESI and health insurance for the office and operations team</div></div><button class="btn" onclick="hrModal()">+ Add staff</button></div>
    <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Name</th><th>Role</th><th>Joined</th><th class="r">Salary</th><th>PF / ESI</th><th>Insurance</th><th>Leave left</th><th>App login</th><th></th></tr></thead><tbody>
      ${d.staff.map(s => `<tr><td><b>${esc(s.name)}</b>${s.active ? '' : ' <span class="pill grey">left</span>'}<div class="tiny muted">${esc(s.phone)}</div></td><td class="small">${esc(s.designation)}<div class="tiny muted">${esc(s.dept)}</div></td><td>${fmtDate(s.joined)}</td><td class="r">${rupee(s.salary)}</td>
        <td class="small">${s.pf ? 'PF' : '—'} · ${s.esi && s.salary <= 21000 ? 'ESI' : '—'}</td><td class="small">${esc(s.insurance || '—')}</td><td>${s.leaves_left} / ${s.leaves_year}</td><td>${s.login ? '<span class="pill green">Yes</span>' : '<span class="tiny muted">Add under Staff and logs</span>'}</td>
        <td class="nowrap"><button class="btn sm ghost" onclick="hrModal(${jsArg(s)})">Edit</button> <button class="btn sm ghost" onclick="hrLeave(${s.id})">Leave</button> <button class="btn sm plain" onclick="hrLetter(${s.id})">Joining letter</button></td></tr>`).join('') || '<tr><td colspan="9" class="muted">No staff yet.</td></tr>'}</tbody></table></div></div>
    <div class="grid2 mt"><div class="panel"><div class="ph">Payroll<div class="row gap"><input class="in" type="month" id="hrm" value="${d.month}" aria-label="Month"><button class="btn sm" onclick="hrPayroll()">Make salary slips</button></div></div><div class="scroll-x"><table class="tbl"><thead><tr><th>Month</th><th>Name</th><th class="r">Paid days</th><th class="r">Gross</th><th class="r">PF</th><th class="r">ESI</th><th class="r">Net pay</th><th></th></tr></thead><tbody>
      ${d.slips.map(p => `<tr><td>${esc(p.month)}</td><td>${esc(p.name)}</td><td class="r">${p.paid_days}/${p.days}</td><td class="r">${rupee(p.gross)}</td><td class="r">${rupee(p.pf)}</td><td class="r">${rupee(p.esi)}</td><td class="r"><b>${rupee(p.net)}</b></td><td>${p.status === 'paid' ? '<span class="pill green">Paid</span>' : `<button class="btn sm" onclick="hrPaid(${p.id})">Mark paid</button>`}</td></tr>`).join('') || '<tr><td colspan="8" class="muted">Choose a month and make the salary slips.</td></tr>'}</tbody></table></div>
      <p class="tiny muted pb">PF: 12% of basic pay up to ₹15,000 (the company adds the same). ESI: 0.75% of gross for salaries up to ₹21,000 (the company adds 3.25%). Unpaid leave reduces the paid days. Check figures with your accountant before paying.</p></div>
    <div class="panel"><div class="ph">Leave</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Name</th><th>From</th><th>To</th><th class="r">Days</th><th>Type</th><th>Note</th></tr></thead><tbody>
      ${d.leaves.map(l => `<tr><td>${esc(l.name)}</td><td>${fmtDate(l.start)}</td><td>${fmtDate(l.end)}</td><td class="r">${l.days}</td><td class="small">${esc(l.kind.replace('_', ' '))}</td><td class="small">${esc(l.note)}</td></tr>`).join('') || '<tr><td colspan="6" class="muted">No leave recorded.</td></tr>'}</tbody></table></div></div></div>`;
}
function hrModal(s) {
  s = s || { pf: 1, esi: 1, basic_pct: 50, leaves_year: 18, active: 1, joined: S.cfg.today };
  const f = (k, l, v, extra = '') => `<label class="f" for="h_${k}">${esc(l)}</label><input class="in" id="h_${k}" value="${esc(v == null ? '' : String(v))}" ${extra}>`;
  modal(`<div class="row"><h3>${s.id ? 'Edit staff' : 'Add staff'}</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <div class="row gap"><div class="grow">${f('name', 'Full name', s.name)}</div><div class="grow">${f('phone', 'Mobile', s.phone, 'inputmode="numeric" maxlength="10"')}</div></div>
    <div class="row gap"><div class="grow">${f('designation', 'Designation', s.designation)}</div><div class="grow">${f('dept', 'Department', s.dept)}</div><div>${f('joined', 'Joining date', s.joined, 'type="date"')}</div></div>
    <div class="row gap"><div class="grow">${f('salary', 'Gross salary per month (₹)', s.salary, 'inputmode="numeric"')}</div><div>${f('basic_pct', 'Basic % of gross', s.basic_pct, 'inputmode="numeric" style="width:110px"')}</div><div>${f('leaves_year', 'Paid leave / year', s.leaves_year, 'inputmode="numeric" style="width:110px"')}</div></div>
    <div class="row gap"><label class="chk grow ${s.pf ? 'on' : ''}"><input type="checkbox" id="h_pf" ${s.pf ? 'checked' : ''}><div>Provident Fund (PF)</div></label><label class="chk grow ${s.esi ? 'on' : ''}"><input type="checkbox" id="h_esi" ${s.esi ? 'checked' : ''}><div>ESI (salary up to ₹21,000)</div></label></div>
    ${f('insurance', 'Health insurance', s.insurance, 'placeholder="e.g. Group health cover ₹3 lakh"')}
    <div class="row gap"><div class="grow">${f('email', 'Email', s.email, 'type="email"')}</div><div class="grow">${f('pan', 'PAN', s.pan)}</div><div class="grow">${f('uan', 'UAN (PF)', s.uan)}</div></div>
    <div class="row gap"><div class="grow">${f('bank', 'Bank account (for salary)', s.bank, 'placeholder="Bank name, last 4 digits"')}</div></div>
    ${f('address', 'Address (for the joining letter)', s.address)}
    ${s.id ? `<label class="chk mt ${s.active ? 'on' : ''}"><input type="checkbox" id="h_active" ${s.active ? 'checked' : ''}><div>Currently working</div></label>` : ''}
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="hgo2">Save</button></div>`, { wide: true });
  $('#hgo2').onclick = async () => {
    const b = { id: s.id }; ['name', 'phone', 'designation', 'dept', 'joined', 'salary', 'basic_pct', 'leaves_year', 'insurance', 'email', 'pan', 'uan', 'bank', 'address'].forEach(k => b[k] = $('#h_' + k).value);
    b.pf = $('#h_pf').checked; b.esi = $('#h_esi').checked; b.active = $('#h_active') ? $('#h_active').checked : 1;
    if (await act(() => api('POST', '/api/admin/hr/staff', b), 'Saved')) { closeModal(); adminHR(); }
  };
}
function hrLeave(id) {
  const s = S.hr.staff.find(x => x.id === id);
  modal(`<h3>Leave · ${esc(s.name)}</h3><div class="small muted">${s.leaves_left} of ${s.leaves_year} paid days left this year</div>
    <div class="row gap"><div class="grow"><label class="f" for="lva">From</label><input class="in" type="date" id="lva" value="${S.cfg.today}"></div><div class="grow"><label class="f" for="lvz">To</label><input class="in" type="date" id="lvz" value="${S.cfg.today}"></div></div>
    <label class="f" for="lvk">Type</label><select class="in" id="lvk"><option value="casual">Casual</option><option value="sick">Sick</option><option value="earned">Earned</option><option value="unpaid">Unpaid (cuts salary)</option><option value="weekly_off">Weekly off</option></select>
    <label class="chk mt"><input type="checkbox" id="lvh"><div>Half day</div></label><label class="f" for="lvn">Note</label><input class="in" id="lvn">
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="lvgo">Save</button></div>`);
  $('#lvgo').onclick = async () => { if (await act(() => api('POST', '/api/admin/hr/leaves', { staff_id: id, start: $('#lva').value, end: $('#lvz').value, kind: $('#lvk').value, half: $('#lvh').checked, note: $('#lvn').value }), 'Leave recorded')) { closeModal(); adminHR(); } };
}
async function hrLetter(id) { const r = await act(() => api('GET', '/api/admin/hr/links/' + id)); if (r) window.open(r.joining, '_blank', 'noopener'); }
async function hrPayroll() { const r = await act(() => api('POST', '/api/admin/hr/payroll', { month: $('#hrm').value })); if (r) { toast(`${r.slips} salary slip(s) ready`); adminHR(); } }
async function hrPaid(id) { if (await act(() => api('POST', `/api/admin/hr/slips/${id}/paid`), 'Marked as paid')) adminHR(); }

async function v5SettingsPanel(sel) {
  const s = await api('GET', '/api/admin/v5/settings').catch(() => null);
  const el = $(sel); if (!s || !el) return;
  const inp = (k, l, hint = '') => `<label class="f" for="v_${k}">${esc(l)}</label><input class="in" id="v_${k}" value="${esc(String(s[k]))}" inputmode="decimal">${hint ? `<div class="tiny muted">${esc(hint)}</div>` : ''}`;
  el.innerHTML = `<div class="grid2"><div class="panel"><div class="ph">Wallet and referral</div><div class="pb">
      ${inp('welcome_bonus', 'Welcome credit for every new patient (₹)')}${inp('referral_reward', 'Referrer gets (₹)', 'Paid when the friend completes a first order')}${inp('referral_welcome', 'Friend gets (₹)', 'Also paid on that first completed order')}
      ${inp('wallet_max_pct', 'Wallet pays up to (% of an order)')}${inp('wallet_min_order', 'Wallet works on orders from (₹)')}
      <label class="chk mt"><input type="checkbox" id="v_wallet_on_meds" ${s.wallet_on_meds ? 'checked' : ''}><div>Wallet can pay for medicines</div></label>
      <label class="f" for="v_wallet_excluded_meds">Medicines the wallet never pays for</label><textarea class="in" id="v_wallet_excluded_meds" rows="2" placeholder="Comma-separated names or parts, e.g. insulin, Dolo">${esc(s.wallet_excluded_meds || '')}</textarea>
      <div class="tiny muted mt">Tests the wallet never pays for: <a href="#/admin/partners" onclick="setTimeout(()=>{const e=document.getElementById('v5p');if(e)e.scrollIntoView()},600)">Labs and partners → Wallet exclusions</a></div></div></div>
    <div class="panel"><div class="ph">Booking and pickups</div><div class="pb">
      ${inp('pay_now_off', 'Discount for paying now (₹)')}${inp('door_cancel_fee', 'Visit charge if cancelled at the door (₹)')}
      <label class="f" for="v_drop_rounds">Lab drop rounds (IST)</label><input class="in" id="v_drop_rounds" value="${esc(s.drop_rounds)}"><div class="tiny muted">Riders deliver bagged samples to the lab by these times</div>
      <label class="chk mt"><input type="checkbox" id="v_location_required" ${s.location_required ? 'checked' : ''}><div>The app asks for location before anything else</div></label></div></div>
    <div class="panel"><div class="ph">Medicine delivery and shops</div><div class="pb">
      ${inp('med_fee_base', 'Delivery: base charge (₹)')}${inp('med_fee_per_km', 'Delivery: per road km from the shop (₹)')}${inp('med_fee_min', 'Delivery: never less than (₹)')}
      ${inp('med_night_extra', 'Extra after 10 PM, before 6 AM (₹)')}${inp('med_peak_extra', 'Extra 5–7:30 PM (₹)')}
      ${inp('med_max_shops', 'Shops a patient can ask at once')}${inp('med_reply_min', 'Skip a shop that has not replied in (minutes)')}</div></div>
    <div class="panel"><div class="ph">Partner plans (₹ per month)</div><div class="pb">
      ${inp('sub_lab', 'Lab')}${inp('sub_clinic', 'Clinic')}${inp('sub_distributor', 'Distributor')}${inp('sub_shop', 'Medicine shop')}${inp('sub_6m_off_pct', 'Discount on 6-month plans (%)')}${inp('trial_days', 'Free trial for new partners (days)')}</div></div></div>
    <div class="row gap mt"><button class="btn" onclick="saveV5Settings()">Save these settings</button></div>`;
}
async function saveV5Settings() {
  const b = {};
  ['welcome_bonus', 'referral_reward', 'referral_welcome', 'wallet_max_pct', 'wallet_min_order', 'pay_now_off', 'door_cancel_fee', 'sub_lab', 'sub_clinic', 'sub_distributor', 'sub_shop', 'sub_6m_off_pct', 'trial_days',
    'med_fee_base', 'med_fee_per_km', 'med_fee_min', 'med_night_extra', 'med_peak_extra', 'med_max_shops', 'med_reply_min'].forEach(k => b[k] = $('#v_' + k).value);
  b.wallet_on_meds = $('#v_wallet_on_meds').checked ? 1 : 0; b.location_required = $('#v_location_required').checked ? 1 : 0;
  b.drop_rounds = $('#v_drop_rounds').value; b.wallet_excluded_meds = $('#v_wallet_excluded_meds').value;
  if (await act(() => api('POST', '/api/admin/v5/settings', b), 'Settings saved')) S.cfg = await api('GET', '/api/config');
}

async function partnerExtras(sel) {
  const d = await api('GET', '/api/admin/v5/partners').catch(() => null);
  const el = $(sel); if (!d || !el) return;
  S.v5p = d;
  const sup = isSuper();
  const labName = id => (d.labs.find(l => l.id === id) || {}).name || '—';
  el.innerHTML = `<div id="v5pc"></div><div class="panel mt" id="v5p"><div class="ph">Labs: order shown to patients, chains, main lab</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Lab</th><th>Rating</th><th>Chain</th><th>Recommended (shown first)</th><th>Main lab (drop rounds)</th><th>Logins</th><th></th></tr></thead><tbody>
      ${d.labs.map(l => `<tr><td><b>${esc(l.name)}</b><div class="tiny muted">${esc(l.sector)}</div></td><td>${l.rating ? '★ ' + l.rating + ` (${l.ratings})` : '—'}</td><td><input class="in" style="width:130px" id="lc${l.id}" value="${esc(l.chain || '')}" placeholder="e.g. Medicor" ${sup ? '' : 'disabled'}></td>
        <td><input type="checkbox" id="lf${l.id}" ${l.featured ? 'checked' : ''} ${sup ? '' : 'disabled'} aria-label="Recommended"></td><td><input type="checkbox" id="lm${l.id}" ${l.main ? 'checked' : ''} ${sup ? '' : 'disabled'} aria-label="Main lab"></td>
        <td class="small">${d.lab_users.filter(u => u.lab_id === l.id).map(u => `${esc(u.phone)} ${sup ? `<button class="btn sm plain" onclick="setPw(${u.id})">${u.has_pw ? 'New password' : 'Make password'}</button>` : ''}`).join('<br>') || '—'}</td>
        <td>${sup ? `<button class="btn sm ghost" onclick="saveLabFlags(${l.id})">Save</button>` : ''}</td></tr>`).join('')}</tbody></table></div></div>
    <div class="panel mt"><div class="ph">Clinics: chain, usual lab and login</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Clinic</th><th>Chain (only its labs)</th><th>Usual lab</th><th>Doctor</th><th>Login</th><th></th></tr></thead><tbody>
      ${d.clinics.map(c => `<tr><td><b>${esc(c.name)}</b><div class="tiny muted">${esc(c.sector)}</div></td><td><input class="in" style="width:120px" id="cc${c.id}" value="${esc(c.chain || '')}" placeholder="Any lab" ${sup ? '' : 'disabled'}></td>
        <td><select class="in" id="cd${c.id}" ${sup ? '' : 'disabled'}><option value="">—</option>${d.labs.map(l => `<option value="${l.id}" ${l.id === c.default_lab_id ? 'selected' : ''}>${esc(l.name)}</option>`).join('')}</select></td>
        <td><input class="in" style="width:150px" id="cdr${c.id}" value="${esc(c.doctor || '')}" ${sup ? '' : 'disabled'}></td>
        <td class="small">${c.users.map(u => `${esc(u.phone)} ${sup ? `<button class="btn sm plain" onclick="setPw(${u.id})">${u.has_pw ? 'New password' : 'Make password'}</button>` : ''}`).join('<br>') || (sup ? `<input class="in" style="width:120px" id="cl${c.id}" placeholder="Login mobile" inputmode="numeric" maxlength="10">` : '—')}</td>
        <td>${sup ? `<button class="btn sm ghost" onclick="saveClinicFlags(${c.id})">Save</button>` : ''}</td></tr>`).join('')}</tbody></table></div></div>
    <div class="panel mt"><div class="ph">Medicine shops and distributors: discount, recommended, logins</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Name</th><th>Type</th><th>Rating</th><th>Discount %</th><th>Recommended</th><th>Logins</th><th></th></tr></thead><tbody>
      ${d.dists.map(x => `<tr><td><b>${esc(x.name)}</b><div class="tiny muted">${esc(x.sector)}</div></td><td>${x.retail ? 'Shop' : 'Distributor'}</td><td>${x.rating ? '★ ' + x.rating + ` (${x.ratings})` : '—'}</td>
        <td>${x.retail ? `<input class="in" style="width:80px" id="sd${x.id}" value="${x.discount_pct || 0}" inputmode="decimal" ${sup ? '' : 'disabled'}>` : '—'}</td><td>${x.retail ? `<input type="checkbox" id="sf${x.id}" ${x.featured ? 'checked' : ''} ${sup ? '' : 'disabled'}>` : '—'}</td>
        <td class="small">${x.users.map(u => `${esc(u.phone)} ${sup ? `<button class="btn sm plain" onclick="setPw(${u.id})">${u.has_pw ? 'New password' : 'Make password'}</button>` : ''}`).join('<br>') || '<span class="tiny muted">Add with Edit above</span>'}</td>
        <td>${sup && x.retail ? `<button class="btn sm ghost" onclick="saveShopFlags(${x.id})">Save</button>` : ''}</td></tr>`).join('')}</tbody></table></div></div>
    <div class="panel mt"><div class="ph">Wallet exclusions: tests the wallet never pays for</div><div class="pb"><div class="wrapchips">${d.test_names.map(n => `<label class="chip ${d.no_wallet_tests.find(t => t.name === n) ? 'on' : ''}"><input type="checkbox" class="hide nwt" value="${esc(n)}" ${d.no_wallet_tests.find(t => t.name === n) ? 'checked' : ''} onchange="this.parentNode.classList.toggle('on', this.checked)" ${sup ? '' : 'disabled'}>${esc(n)}</label>`).join('')}</div>
      ${sup ? '<button class="btn sm mt" onclick="saveNoWallet()">Save exclusions</button>' : ''}</div></div>`;
  void labName;
  pendingClinics('#v5pc');
}
async function saveLabFlags(id) { await act(() => api('POST', '/api/admin/v5/lab/' + id, { chain: $('#lc' + id).value, featured: $('#lf' + id).checked, main: $('#lm' + id).checked }), 'Saved'); }
async function saveShopFlags(id) { await act(() => api('POST', '/api/admin/v5/shop/' + id, { discount_pct: $('#sd' + id).value, featured: $('#sf' + id).checked }), 'Saved'); }
async function saveClinicFlags(id) {
  const r = await act(() => api('POST', '/api/admin/v5/clinic/' + id, { chain: $('#cc' + id).value, default_lab_id: $('#cd' + id).value, doctor: $('#cdr' + id).value, login_phone: $('#cl' + id) ? $('#cl' + id).value : '' }), 'Saved');
  if (r && r.password) showPassword(r);
  if (r) partnerExtras('#v5pw');
}
async function setPw(uid) {
  if (!await confirmBox('Make a new password?', 'The old password stops working. The new one is shown once and emailed if the account has an email.', 'Make password', 'green')) return;
  const r = await act(() => api('POST', `/api/admin/users/${uid}/password`)); if (r) { showPassword(r); partnerExtras('#v5pw'); }
}
function showPassword(r) {
  modal(`<h3>Login for ${esc(r.name)}</h3><p class="small">ID: <b>${esc(r.phone)}</b> (or their email)</p><div class="big-code" style="font-size:26px;letter-spacing:2px">${esc(r.password)}</div>
    <p class="small muted mt">Share it with them privately. It is not shown again; make a new one if it is lost. They can change it after logging in.</p><button class="btn block mt" onclick="closeModal()">Done</button>`, { sticky: true });
}
async function saveNoWallet() { await act(() => api('POST', '/api/admin/v5/no-wallet', { names: $$('.nwt').filter(c => c.checked).map(c => c.value) }), 'Exclusions saved'); }

/* ------------------------------------------------------------ shop: online / offline and hours */
function shopBar() {
  const h = S.shopHours; if (!h) return '';
  return `<div class="row gap shopbar"><span class="pill ${h.open_now ? 'green' : 'grey'}">${h.open_now ? 'Taking orders' : 'Closed now'}</span>
    <button class="btn sm ${h.online ? 'ghost' : 'green'}" onclick="shopOnline(${h.online ? 0 : 1})">${h.online ? 'Go offline' : 'Go online'}</button>
    <button class="btn sm plain" onclick="shopHoursModal()">${h.always_open ? 'Open 24×7' : esc(h.open_time + '–' + h.close_time)} · change</button></div>`;
}
async function shopOnline(on) { const r = await act(() => api('POST', '/api/dist/shop-hours', { online: on }), on ? 'You are online' : 'You are offline: patients will not see your shop'); if (r) { S.shopHours = r; pharmacyOrders(); } }
function shopHoursModal() {
  const h = S.shopHours;
  modal(`<h3>Shop hours</h3><p class="small muted">Patients see your shop only while it is open and online.</p>
    <label class="chk ${h.always_open ? 'on' : ''}"><input type="checkbox" id="sh24" ${h.always_open ? 'checked' : ''}><div>Open 24×7</div></label>
    <div class="row gap"><div class="grow"><label class="f" for="sho">Opens</label><input class="in" type="time" id="sho" value="${esc(h.open_time || '09:00')}"></div><div class="grow"><label class="f" for="shc">Closes</label><input class="in" type="time" id="shc" value="${esc(h.close_time || '22:00')}"></div></div>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="shgo">Save</button></div>`);
  $('#shgo').onclick = async () => { const r = await act(() => api('POST', '/api/dist/shop-hours', { always_open: $('#sh24').checked, open_time: $('#sho').value, close_time: $('#shc').value }), 'Hours saved'); if (r) { S.shopHours = r; closeModal(); pharmacyOrders(); } };
}

/* ------------------------------------------------------------ patient: ask several shops, compare, resend */
function shopRows(list, max) {
  return list.length ? list.map((x, i) => `<label class="chk ${i === 0 ? 'on' : ''}"><input type="${max > 1 ? 'checkbox' : 'radio'}" name="mshop" value="${x.id}" ${i === 0 ? 'checked' : ''} onchange="shopPick(this, ${max})">
    <div class="grow"><div class="row"><b>${esc(x.name)}</b>${x.discount_pct ? `<span class="pill green">${x.discount_pct}% off</span>` : ''}</div>
    <div class="tiny muted">${x.km} km · delivery ${rupee(x.delivery)}${x.extra_why ? ' (' + esc(x.extra_why) + ')' : ''} · about ${x.eta_min} min${x.rating ? ` · ★ ${x.rating} (${x.ratings})` : ' · new'}${x.featured ? ' · recommended' : ''}</div><div class="tiny muted">${esc(x.hours)}</div></div></label>`).join('')
    : '<div class="note small">No shop near this address is open right now.</div>';
}
function shopPick(el, max) {
  const on = $$('input[name=mshop]:checked');
  if (on.length > max) { el.checked = false; toast(`You can ask up to ${max} shops at once`, 'err'); }
  $$('input[name=mshop]').forEach(c => c.closest('.chk').classList.toggle('on', c.checked));
}
function groupMeds(orders) {
  const g = {};
  orders.forEach(o => { const k = o.group_id || o.id; (g[k] = g[k] || []).push(o); });
  return Object.values(g).sort((a, b) => Math.max(...b.map(o => o.created)) - Math.max(...a.map(o => o.created)));
}
function compareCard(grp) {
  const base = grp[0];
  const quoted = grp.filter(o => o.status === 'QUOTED').sort((a, b) => a.total - b.total);
  const waiting = grp.filter(o => o.status === 'RX_REVIEW'), closed = grp.filter(o => ['REJECTED', 'EXPIRED', 'CANCELLED'].includes(o.status));
  const row = o => `<div class="qcmp ${o.status === 'QUOTED' && o === quoted[0] ? 'best' : ''}"><div class="row"><div><b>${esc(o.pharmacy ? o.pharmacy.name : '')}</b>${o.pharmacy && o.pharmacy.rating ? ` <span class="small">★ ${o.pharmacy.rating}</span>` : ''}
      <div class="tiny muted">${o.status === 'QUOTED' ? `Medicines ${rupee(o.subtotal - o.discount)}${o.discount ? ` (after ${rupee(o.discount)} off)` : ''} + delivery ${o.delivery_fee ? rupee(o.delivery_fee) + (o.km ? ` · ${o.km} km` : '') : 'free'}` : esc(o.label)}${o.status === 'RX_REVIEW' && o.expires_at ? ` · reply by ${fmtTime(o.expires_at)}` : ''}</div></div>
      ${o.status === 'QUOTED' ? `<div class="right"><b>${rupee(o.total)}</b>${o === quoted[0] && quoted.length > 1 ? '<div class="tiny ok">Lowest</div>' : ''}</div>` : moPill(o.status)}</div>
      ${o.status === 'QUOTED' ? `<details class="mt"><summary class="tiny">See items</summary><table class="mini">${o.items.map(i => `<tr><td>${esc(i.name)} × ${i.qty}</td><td class="r">${rupee(i.qty * i.price)}</td></tr>`).join('')}</table>${o.pharmacist_note ? `<div class="tiny muted">${esc(o.pharmacist_note)}</div>` : ''}</details>
        <div class="row gap mt"><button class="btn sm ghost" onclick="medChat(${o.id})">Chat</button><button class="btn sm grow" onclick="approveMed(${o.id})">Choose this shop · ${rupee(o.total)}</button></div>` : ''}</div>`;
  const last = grp[grp.length - 1];
  return `<div class="card"><div class="row"><b>Your prescription</b><span class="tiny muted">${fmtDT(base.created)}</span></div>
    <div class="small muted">${esc(base.patient_name)} · ${grp.length} shop${grp.length > 1 ? 's' : ''} tried${last.auto_next ? ' · next shop chosen automatically' : ''}</div>
    ${[...quoted, ...waiting, ...closed].map(row).join('')}
    ${waiting.length || quoted.length ? `<div class="row gap mt"><button class="btn sm plain" onclick="cancelGroup(${JSON.stringify([...waiting, ...quoted].map(o => o.id))})">Cancel</button></div>` : nextShopButtons(last.id)}</div>`;
}
async function cancelGroup(ids) {
  if (!await confirmBox('Cancel this request?', 'All the shops you asked stop working on it.', 'Cancel request')) return;
  for (const id of ids) await api('POST', `/api/patient/meds/${id}/cancel`).catch(() => null);
  toast('Request cancelled'); patientMeds();
}
async function resendModal(id) {
  const o = S.meds.orders.find(x => x.id === id);
  const grp = S.meds.orders.filter(x => (x.group_id || x.id) === (o.group_id || o.id));
  const asked = new Set(grp.map(x => x.pharmacy && x.pharmacy.id));
  const list = (await api('GET', `/api/patient/shops?lat=${o.lat}&lng=${o.lng}`).catch(() => [])).filter(x => !asked.has(x.id));
  const max = S.meds.max_shops || 5;
  modal(`<h3>Choose another shop</h3><p class="small muted">Your prescription goes to the shop you choose. It sends its price within ${S.meds.reply_min || 20} minutes, or says it does not have the medicines.</p>
    <div class="col shop-list">${shopRows(list, max)}</div>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="rsgo" ${list.length ? '' : 'disabled'}>Send</button></div>`, { wide: true });
  if ($('#rsgo')) $('#rsgo').onclick = async () => {
    const ids = $$('input[name=mshop]:checked').map(c => +c.value);
    if (await act(() => api('POST', `/api/patient/meds/${id}/resend`, { dist_ids: ids }), 'Sent to the shop')) { closeModal(); patientMeds(); }
  };
}


/* ------------------------------------------------------------ lab: my clinics, location links */
function waLink(phone, text) { return `https://wa.me/91${encodeURIComponent(phone)}?text=${encodeURIComponent(text)}`; }
async function labClinics() {
  const el = $('#lab'); if (!el) return;
  const d = await api('GET', '/api/lab/clinics').catch(e => { toast(e.message, 'err'); return null; });
  if (!d || !$('#lab')) return;
  const B = BRAND();
  const jl = await api('GET', '/api/lab/join-link').catch(() => null);
  if (jl && jl.link.startsWith('/')) jl.link = location.origin + jl.link;
  el.innerHTML = `${jl ? `<div class="panel mb join-card"><div class="pb"><b>Form for your clinics</b><p class="small muted">Send this link to your clinics on WhatsApp. They fill it in at the clinic with their location; we activate them and send their login.</p>
      <div class="row gap"><input class="in grow" value="${esc(jl.link)}" readonly onclick="this.select()" aria-label="Form link"><a class="btn green" href="https://wa.me/?text=${encodeURIComponent(`Please join ${B.name} with ${jl.lab} for sample pickups. Open this at your clinic and fill it in: ${jl.link}`)}" target="_blank" rel="noopener">Share on WhatsApp</a></div></div></div>` : ''}<div class="d-head"><div><h1>My clinics</h1><div class="muted">Clinics that send their samples to ${esc(d.lab.name)}. Add them here; ${esc(B.name)} activates each one and gives it a login.</div></div></div>
    <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Clinic</th><th>Status</th><th>Location</th><th>Last 30 days</th><th></th></tr></thead><tbody>
      ${d.clinics.map(c => `<tr><td><b>${esc(c.name)}</b><div class="tiny muted">${esc(c.phone || '')}${c.doctor ? ' · ' + esc(c.doctor) : ''}</div></td>
        <td>${c.status === 'pending' ? '<span class="pill amber">Waiting for activation</span>' : '<span class="pill green">Active</span>'}${c.login ? `<div class="tiny muted">Login ${esc(c.login.phone)}</div>` : ''}</td>
        <td>${c.loc_set ? `<span class="pill teal">Saved</span><div class="tiny muted">${esc(c.sector || '')}</div>` : '<span class="pill grey">Not shared yet</span>'}</td>
        <td class="small">${c.month.n} pickups · ${c.month.s} samples</td>
        <td class="nowrap"><a class="btn sm ghost" href="${waLink(c.phone, `Please open this link at ${c.name} and tap “Share this location” so our riders can find you: ${c.loc_link}`)}" target="_blank" rel="noopener">Send location link</a></td></tr>`).join('') || '<tr><td colspan="5" class="muted">No clinics yet. Add them below.</td></tr>'}</tbody></table></div></div>
    <div class="grid2 mt"><div class="panel"><div class="ph">Add a clinic</div><form class="pb" onsubmit="event.preventDefault();labAddClinic()">
      <label class="f" for="lcn">Clinic name</label><input class="in" id="lcn" required>
      <div class="row gap"><div class="grow"><label class="f" for="lcp">Mobile (becomes its login)</label><input class="in" id="lcp" inputmode="numeric" maxlength="10" required></div><div class="grow"><label class="f" for="lcd">Doctor</label><input class="in" id="lcd"></div></div>
      <label class="f" for="lca">Address</label><input class="in" id="lca">
      <label class="f" for="lcm">Google Maps link (optional)</label><input class="in" id="lcm" placeholder="Paste a maps link, or send the location link later">
      <button class="btn mt">Add clinic</button></form></div>
    <div class="panel"><div class="ph">Add many at once</div><form class="pb" onsubmit="event.preventDefault();labAddBulk()">
      <label class="f" for="lcb">One clinic per line: name, mobile, address, maps link. You can also paste a WhatsApp message or location: anything else reaches our team as a note.</label>
      <textarea class="in" id="lcb" rows="7" placeholder="Arora Clinic, 9811111111, SCO 12 Sector 31&#10;City Care, 9822222222, DLF Phase 3, https://maps.google.com/?q=28.49,77.09"></textarea>
      <button class="btn mt">Add all</button><div id="lcbr" class="small mt"></div></form></div></div>`;
}
async function labAddClinic() {
  if (await act(() => api('POST', '/api/lab/clinics', { name: $('#lcn').value, phone: $('#lcp').value, doctor: $('#lcd').value, address: $('#lca').value, maps_link: $('#lcm').value }), 'Clinic added; waiting for activation')) labClinics();
}
async function labAddBulk() {
  const r = await act(() => api('POST', '/api/lab/clinics', { bulk: $('#lcb').value }));
  if (!r) return;
  toast(`${r.added} clinic(s) added${r.noted ? `; ${r.noted} line(s) sent to our team as a note` : ''}`);
  await labClinics();
  if (r.errors.length && $('#lcbr')) $('#lcbr').innerHTML = '<b>Not added:</b><br>' + r.errors.map(esc).join('<br>');
  if (r.noted && $('#lcbr')) $('#lcbr').insertAdjacentHTML('beforeend', `<div class="note small mt">${r.noted} line(s) did not look like “name, mobile”, so our team got them as a note and will add those clinics.</div>`);
}
async function recipientLoc(id) {
  const r = await act(() => api('GET', `/api/dist/recipients/${id}/loc-link`)); if (!r) return;
  modal(`<h3>Location link · ${esc(r.name)}</h3><p class="small muted">Send this to the place. They open it there and tap “Share this location”; the map pin updates here.</p>
    <input class="in" value="${esc(r.link)}" readonly onclick="this.select()"><div class="row gap mt">${r.phone ? `<a class="btn grow" href="${waLink(r.phone, `Please open this link at ${r.name} and tap “Share this location” so our riders can find you: ${r.link}`)}" target="_blank" rel="noopener">Send on WhatsApp</a>` : ''}<button class="btn ghost" onclick="closeModal()">Close</button></div>`);
}

/* ------------------------------------------------------------ admin: clinics waiting for activation */
async function pendingClinics(sel) {
  const rows = await api('GET', '/api/admin/pending-clinics').catch(() => []);
  const el = $(sel); if (!el) return;
  el.innerHTML = rows.length ? `<div class="panel mt"><div class="ph">Clinics waiting for activation (${rows.length})</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Clinic</th><th>Added by</th><th>Location</th><th></th></tr></thead><tbody>
    ${rows.map(c => `<tr><td><b>${esc(c.name)}</b><div class="tiny muted">${esc(c.phone)}${c.doctor ? ' · ' + esc(c.doctor) : ''}${c.address ? ' · ' + esc(c.address) : ''}</div></td><td>${esc(c.lab_name || '—')}</td>
      <td>${c.loc_set ? `<span class="pill teal">Saved</span> <span class="tiny muted">${esc(c.sector || '')}</span>` : `<span class="pill grey">Not shared</span> <a class="small" href="${waLink(c.phone, `Please open this link at ${c.name} and tap “Share this location”: ${c.loc_link}`)}" target="_blank" rel="noopener">Send link</a>`}</td>
      <td>${isSuper() ? `<button class="btn sm green" onclick="activateClinic(${c.id})">Activate and make login</button>` : ''}</td></tr>`).join('')}</tbody></table></div></div>` : '';
}
async function activateClinic(id) {
  const r = await act(() => api('POST', `/api/admin/clinics/${id}/activate`)); if (!r) return;
  showPassword(r); pendingClinics('#v5pc'); partnerExtras('#v5pw');
}

function nextShopButtons(id) {
  return `<div class="note small mt">This shop could not fill it. How should we find another?</div>
    <div class="row gap mt"><button class="btn sm grow" onclick="autoNext(${id})">Auto: nearest open shop</button><button class="btn sm ghost grow" onclick="resendModal(${id})">Manual: I will choose</button></div>`;
}
async function autoNext(id) {
  const r = await act(() => api('POST', `/api/patient/meds/${id}/auto-next`));
  if (r) { toast(`Sent to ${r.shop}`); patientMeds(); }
}

// a clinic shares its own location from the app (the same as the location link)
function clinicShareLoc(path) {
  if (!navigator.geolocation) return toast('This phone cannot share a location', 'err');
  toast('Finding your location…');
  navigator.geolocation.getCurrentPosition(async p => {
    const r = await act(() => api('POST', '/' + path.replace(/^\/+/, ''), { lat: p.coords.latitude, lng: p.coords.longitude, acc: p.coords.accuracy }), 'Location saved. Thank you!');
    if (r) route();
  }, () => toast('Location is off. Allow location and try again.', 'err'), { enableHighAccuracy: true, timeout: 15000 });
}
