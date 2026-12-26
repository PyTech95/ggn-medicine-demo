'use strict';
/* Patient app */

function patientNav(on) {
  const a = (h, i, l, k) => `<a href="${h}" class="${k === on ? 'on' : ''}"><span class="i" aria-hidden="true">${i}</span>${l}</a>`;
  return `<nav class="m-nav">${a('#/p', '⌂', 'Home', 'home')}${a('#/p/book', '+', 'Book', 'book')}${a('#/p/health', '♥', 'Health', 'health')}${a('#/p/meds', '℞', 'Medicines', 'meds')}${a('#/p/help', '?', 'Help', 'help')}</nav>`;
}
function bookingCard(b) {
  return `<a class="card bcard" href="#/p/b/${b.id}"><div class="row"><b>${esc(b.code)}</b>${pill(b.status)}</div>
    <div class="small muted mt">${esc(b.patient_name)} · ${b.slot_date ? fmtDate(b.slot_date) + ', ' + esc(b.slot) : 'time not chosen yet'}</div>
    <div class="small">${esc(testsText(b))}</div></a>`;
}
async function patientHome() {
  $('#app').innerHTML = mobileShell(BRAND().name, 'Hi ' + S.user.name.split(' ')[0], '<div id="ph">Loading…</div>', { nav: patientNav('home'), role: 'patient' });
  every(6000, async () => {
    const d = await api('GET', '/api/patient/home').catch(() => null);
    if (!d || !$('#ph')) return;
    S.home = d;
    const bl = $('.bell'); if (bl) { const x = $('b', bl); if (x) x.remove(); if (d.unread) bl.insertAdjacentHTML('beforeend', `<b>${d.unread}</b>`); }
    const recol = d.bookings.filter(b => b.status === 'RECOLLECT_PENDING');
    const active = d.bookings.filter(b => !['DELIVERED', 'REPORT_READY', 'CANCELLED', 'SAMPLE_REJECTED', 'RECOLLECT_PENDING'].includes(b.status));
    const reports = d.bookings.filter(b => b.status === 'REPORT_READY');
    const past = d.bookings.filter(b => ['DELIVERED', 'CANCELLED', 'SAMPLE_REJECTED'].includes(b.status));
    const covered = S.cfg ? S.cfg.zones.filter(z => z.active).length : '';
    $('#ph').innerHTML = `
      <div class="grid-2 big-tiles"><a class="card bcard tile big" href="#/p/tests"><span class="ic" aria-hidden="true">🧪</span><b>Tests</b><span class="tiny muted">${active.length ? active.length + ' active · ' : ''}Book a home collection, see every test</span></a>
        <a class="card bcard tile big" href="#/p/meds"><span class="ic" aria-hidden="true">℞</span><b>Medicines</b><span class="tiny muted">Upload a prescription, nearby shops with discounts</span></a></div>
      <a class="btn green block mt" href="#/p/book">Book a home collection</a>
      <div class="grid-2 mt"><a class="card bcard tile" href="#/p/health"><span class="ic" aria-hidden="true">♥</span><b>My health</b><span class="tiny muted">Smart reports, trends, BP and sugar</span></a>
        <a class="card bcard tile" href="#/p/wallet"><span class="ic" aria-hidden="true">₹</span><b>Wallet ${rupee(d.wallet || 0)}</b><span class="tiny muted">Refer a friend: you both get ${rupee(S.cfg.settings.referral_reward || 0)}</span></a></div>
      ${referCard(d.ref)}
      ${(d.retests || []).map(r => `<a class="card bcard warn" href="#/p/health?m=${r.member_id}"><b>${esc(r.patient_name.split(' ')[0])}’s ${esc(r.label)} ${r.days_left <= 0 ? 'is due' : 'is due in ' + r.days_left + ' days'}</b><div class="small">Last tested ${fmtDate(r.last)} · ${esc(r.reason)}. Tap to book.</div></a>`).join('')}
      ${(d.consults || []).map(c => `<a class="card bcard hl" href="${c.booking_id ? '#/p/r/' + c.booking_id : '#/p/health'}"><b>${c.status === 'scheduled' ? 'Doctor call on ' + fmtDT(c.slot_ts) : 'Doctor call requested'}</b><div class="small">${c.status === 'scheduled' ? esc(c.doctor) + ' will call ' + esc(c.phone) : 'We will confirm a time (' + esc(c.pref) + ')'} · ${esc(c.patient_name)}</div></a>`).join('')}
      ${recol.map(b => `<div class="card warn mt"><h3>Free re-collection needed</h3><p class="small">${esc(b.lab ? b.lab.name : 'The lab')} could not test the sample for ${esc(b.patient_name)} (${esc(b.recollect_reason || '')}). Choose a time and we will collect again at no cost.</p><a class="btn amber block" href="#/p/b/${b.id}">Choose a time</a></div>`).join('')}
      <div class="sec">Active bookings</div>${active.length ? active.map(bookingCard).join('') : '<div class="card small muted">No active bookings. Tap Book now to schedule a home visit.</div>'}
      <div class="sec" id="reports">Reports</div>
      ${reports.length ? reports.slice(0, 4).map(b => `<a class="card bcard" href="#/p/r/${b.id}"><div class="row"><div><b>${esc(b.patient_name)}</b><div class="small muted">${esc(testsText(b))}</div><div class="tiny muted">${esc(b.lab ? b.lab.name : '')} · ${esc(b.code)} · ${fmtDay(b.report_at)}</div></div>
        <span class="btn sm">Open</span></div></a>`).join('') + (reports.length > 4 ? '<a class="btn plain block" href="#/p/health">All reports and trends</a>' : '') : '<div class="card small muted">Reports appear here as soon as the lab uploads them.</div>'}
      ${past.length ? '<div class="sec">Past bookings</div>' + past.slice(0, 8).map(bookingCard).join('') : ''}
      <div class="sec">Family members</div>
      <div class="card">${d.members.map(m => `<span class="chip" role="button" tabindex="0" onclick="memberModal(${jsArg(m)})">${esc(m.name)}<small>${esc(m.relation)}${m.age ? ', ' + m.age : ''}${m.relation !== 'Self' && (m.phone || m.email) ? ' · reports shared' : ''}</small>${m.relation !== 'Self' ? `<button class="x" title="Remove" aria-label="Remove ${esc(m.name)}" onclick="delMember(${m.id})">×</button>` : ''}</span>`).join('')}
        <button class="chip" onclick="addMemberModal()">+ Add member</button></div>
      <div class="sec">Saved addresses</div>
      ${d.addresses.map(a => `<div class="card"><div class="row"><div><b>${esc(a.label)}</b> · ${esc(a.sector)} ${a.serviceable.ok ? `<span class="pill teal">${esc(a.zone_id)}</span>` : '<span class="pill red">Not covered</span>'}<div class="small muted">${esc([a.house, a.floor, a.landmark].filter(Boolean).join(', '))}</div></div>
        <button class="btn sm plain" onclick="delAddress(${a.id})">Remove</button></div></div>`).join('')}
      <button class="btn ghost block mt" onclick="addAddressModal()">+ Add address</button>
      <div class="tiny muted center mt2">${esc(BRAND().company || '')} · Help: ${esc(BRAND().support_phone || '')}</div>`;
    if (location.hash.endsWith('#reports') && !S.keys.scrolled) { S.keys.scrolled = 1; const r = $('#reports'); if (r) r.scrollIntoView(); }
  });
}
async function delMember(id) { if (await confirmBox('Remove family member?', 'Past bookings stay as they are.', 'Remove')) await act(() => api('DELETE', '/api/patient/members/' + id), 'Removed'); }
async function delAddress(id) { if (await confirmBox('Remove this address?', 'Past bookings keep their address.', 'Remove')) await act(() => api('DELETE', '/api/patient/addresses/' + id), 'Removed'); }
function profileModal() {
  const u = S.user;
  modal(`<div class="row"><h3>Your account</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <label class="f" for="pn">Name</label><input class="in" id="pn" value="${esc(u.name)}">
    <div class="small muted mt">Mobile: <b>${esc(u.phone)}</b></div>
    <label class="f">Email</label>
    <div class="row gap start"><div class="grow small">${u.email ? `<b>${esc(u.email)}</b><div class="tiny muted">Login codes, receipts and reports are sent here</div>` : '<span class="muted">No email yet. Add one to get login codes, receipts and reports.</span>'}</div>
      <button class="btn sm ghost" onclick="emailModal()">${u.email ? 'Change' : 'Add email'}</button></div>
    <label class="chk mt ${u.notify_email !== 0 ? 'on' : ''}"><input type="checkbox" id="pne" ${u.notify_email !== 0 ? 'checked' : ''}> Email me booking updates, reminders and reports</label>
    <div class="row mt"><button class="btn ghost" onclick="logout()">Log out</button><button class="btn" id="psave">Save</button></div>
    <div class="sec">More</div>
    <a class="btn plain block" href="#/p/health" onclick="closeModal()">My health and reports</a>
    <a class="btn plain block" href="#/p/wallet" onclick="closeModal()">Wallet and refer a friend</a>
    <a class="btn plain block" href="#/p/help" onclick="closeModal()">Help and support</a>
    <a class="btn plain block" href="/privacy" target="_blank" rel="noopener">Privacy policy</a>
    <button class="btn plain block red-t" onclick="deleteAccountModal()">Delete account</button>`);
  $('#psave').onclick = async () => { const r = await act(() => api('POST', '/api/me', { name: $('#pn').value, notify_email: $('#pne').checked }), 'Saved'); if (r) { setSession(S.token, r); closeModal(); } };
}
function emailModal() {
  modal(`<h3>${S.user.email ? 'Change email' : 'Add your email'}</h3><p class="small muted">We will send a code to confirm it is yours.</p>
    <div id="emx"><label class="f" for="ne">Email</label><input class="in" id="ne" type="email" autocomplete="email" value="">
    <div class="row mt"><button class="btn ghost" onclick="profileModal()">Back</button><button class="btn" id="neg">Send code</button></div></div>`);
  $('#neg').onclick = async () => {
    const email = $('#ne').value.trim();
    const r = await act(() => api('POST', '/api/me/email', { email }));
    if (!r) return;
    $('#emx').innerHTML = `${r.demo_otp ? `<div class="demo-help">Dummy code: <b>${esc(r.demo_otp)}</b></div>` : ''}<div class="note small">Code sent to ${esc(r.email_to)}.</div>
      <label class="f" for="neo">Code</label><input class="in big" id="neo" inputmode="numeric" maxlength="6" autocomplete="one-time-code">
      <div class="row mt"><button class="btn ghost" onclick="emailModal()">Back</button><button class="btn" id="nev">Confirm</button></div>`;
    $('#neo').focus();
    $('#nev').onclick = async () => { const u = await act(() => api('POST', '/api/me/email/verify', { email, otp: $('#neo').value }), 'Email confirmed'); if (u) { setSession(S.token, u); profileModal(); } };
  };
}
function deleteAccountModal() {
  modal(`<h3>Delete your account?</h3>
    <p class="small">This deletes your name, mobile number, email, family members and addresses, and logs you out everywhere. Upcoming bookings are cancelled and paid ones refunded.</p>
    <p class="small muted">Lab reports and invoices are kept without your personal details for the period the law requires.</p>
    <label class="f" for="dcf">Type DELETE to confirm</label><input class="in" id="dcf" autocomplete="off">
    <div class="row mt"><button class="btn ghost" onclick="profileModal()">Keep my account</button><button class="btn red" id="dgo">Delete account</button></div>`);
  $('#dgo').onclick = async () => {
    if (await act(() => api('POST', '/api/me/delete', { confirm: $('#dcf').value }), 'Your account is deleted')) {
      STORE.removeItem('ggn_token'); STORE.removeItem('ggn_user'); S.token = null; S.user = null; closeModal(); location.hash = '#/';
    }
  };
}

/* ---------------------------------------------------------------- medicines */
async function patientMeds() {
  $('#app').innerHTML = mobileShell('Medicines', 'From partner pharmacies, delivered with OTP', '<div id="pm">Loading…</div>', { nav: patientNav('meds'), role: 'patient' });
  every(8000, async () => {
    const d = await api('GET', '/api/patient/meds').catch(() => null);
    if (!d || !$('#pm') || $('#pm').dataset.busy) return;
    S.meds = d;
    if (!S.home) S.home = await api('GET', '/api/patient/home').catch(() => null);
    const DONE = ['DELIVERED', 'CANCELLED', 'REJECTED', 'RETURNED', 'EXPIRED'];
    const cards = [], pastCards = [];
    groupMeds(d.orders).forEach(grp => {
      const going = grp.find(o => !['RX_REVIEW', 'QUOTED', 'REJECTED', 'EXPIRED', 'CANCELLED'].includes(o.status));
      if (going) { (DONE.includes(going.status) ? pastCards : cards).push(medCard(going)); return; }
      if (grp.length === 1) { (DONE.includes(grp[0].status) ? pastCards : cards).push(medCard(grp[0])); return; }
      (grp.some(o => ['RX_REVIEW', 'QUOTED'].includes(o.status)) ? cards : pastCards).push(compareCard(grp));
    });
    $('#pm').innerHTML = `<div class="card hero-card"><h3>Order medicines</h3><p class="small">Upload the prescription and choose a nearby open shop: each shows its discount, rating and the delivery charge for its distance (${rupee(d.fee_base)} + ${rupee(d.fee_per_km)} a km). The shop sends its price; approve it and a rider brings your medicines.</p>
      <button class="btn block light" onclick="newMedModal()">Upload prescription</button></div>
      ${cards.length ? '<div class="sec">Current orders</div>' + cards.join('') : ''}
      ${pastCards.length ? '<div class="sec">Past orders</div>' + pastCards.join('') : ''}
      ${!d.orders.length ? '<div class="card small muted mt">No medicine orders yet.</div>' : ''}
      <p class="tiny muted center mt">Medicines are sold and billed by the partner pharmacy. Schedule H drugs need a valid prescription.</p>`;
  });
}
function medCard(o) {
  const sub = (i, k) => o.status !== 'QUOTED' ? (i.orig ? `<div class="tiny ok">Generic instead of ${esc(i.orig.name)} · saved ${rupee((i.orig.price - i.price) * i.qty)}</div>` : '')
    : i.alt ? `<label class="chk sm mt"><input type="checkbox" onchange="pickGeneric(${o.id},${k},this.checked)"><div class="tiny">Switch to <b>${esc(i.alt.name)}</b> (same salt and strength) · save ${rupee((i.price - i.alt.price) * i.qty)}</div></label>`
    : i.orig ? `<label class="chk sm on mt"><input type="checkbox" checked onchange="pickGeneric(${o.id},${k},this.checked)"><div class="tiny">Generic instead of ${esc(i.orig.name)} · saving ${rupee((i.orig.price - i.price) * i.qty)}</div></label>` : '';
  const items = o.items.length ? `<table class="mini">${o.items.map((i, k) => `<tr><td>${esc(i.name)}<div class="tiny muted">${esc(i.pack || '')} × ${i.qty}</div>${sub(i, k)}</td><td class="r">${rupee(i.qty * i.price)}</td></tr>`).join('')}
    ${o.discount ? `<tr><td class="muted">Discount</td><td class="r">−${rupee(o.discount)}</td></tr>` : ''}<tr><td class="muted">Delivery${o.km ? ` (${o.km} km)` : ''}</td><td class="r">${o.delivery_fee ? rupee(o.delivery_fee) : 'Free'}</td></tr>
    ${o.wallet_used ? `<tr><td class="muted">Wallet</td><td class="r">−${rupee(o.wallet_used)}</td></tr>` : ''}
    <tr><td><b>Total</b></td><td class="r"><b>${rupee(o.total)}</b></td></tr></table>` : `<div class="small muted mt">${esc(o.request || 'Prescription uploaded')}</div>`;
  let actn = '';
  if (o.status === 'QUOTED') actn = `${o.can_save ? `<div class="note small mt">Save ${rupee(o.can_save)} with same-salt generics from the pharmacy. Tick the ones you want.</div>` : ''}${o.saved ? `<div class="note small mt ok">You are saving ${rupee(o.saved)} with generics.</div>` : ''}<div class="row gap mt"><button class="btn ghost" onclick="cancelMed(${o.id})">Cancel</button><button class="btn grow" onclick="approveMed(${o.id})">Approve ${rupee(o.total)}</button></div>`;
  else if (o.status === 'RX_REVIEW') actn = `<div class="small muted mt">${esc(o.pharmacy ? o.pharmacy.name : 'The pharmacy')} is checking your prescription.</div><button class="btn sm plain mt" onclick="cancelMed(${o.id})">Cancel order</button>`;
  if (['CONFIRMED', 'OUT_FOR_DELIVERY'].includes(o.status)) {
    // one order OTP: the rider tells it at the shop; then the rider can be followed live
    const out = o.status === 'OUT_FOR_DELIVERY';
    actn = `${o.otp ? `<div class="otp-line mt">Order OTP <b>${esc(o.otp)}</b><span class="tiny muted">The rider tells this code at the shop to collect your medicines</span></div>` : ''}
      <div class="small mt">${out ? `<b>${esc(o.rider ? o.rider.name : 'The rider')}</b> has your medicines and is on the way.` : o.rider ? `<b>${esc(o.rider.name)}</b> is going to ${esc(o.pharmacy ? o.pharmacy.name : 'the shop')} to collect them.` : 'Finding a rider near the shop…'}</div>
      ${o.track_url && (out || o.rider) ? `<a class="btn block mt" href="${esc(o.track_url)}" target="_blank" rel="noopener">Track the rider live</a>` : ''}`;
  }
  if (['RX_REVIEW', 'QUOTED', 'CONFIRMED', 'OUT_FOR_DELIVERY'].includes(o.status)) actn += `<button class="btn sm ghost mt" onclick="medChat(${o.id})">Chat with the shop</button>${callButton(o.id, 'Talk with the shop')}`;
  else if (['REJECTED', 'EXPIRED'].includes(o.status)) actn = `<div class="note small mt">${esc(o.reject_reason)}</div>${nextShopButtons(o.id)}`;
  else if (o.status === 'FAILED') actn = `<div class="note amber small mt">The rider could not deliver${o.delivery && o.delivery.fail_reason ? ': ' + esc(o.delivery.fail_reason) : ''}. ${esc(o.pharmacy ? o.pharmacy.name : 'The shop')} will send it again or call you.</div><button class="btn sm ghost mt" onclick="medChat(${o.id})">Chat with the shop</button>${callButton(o.id, 'Talk with the shop')}`;
  else if (o.status === 'DELIVERED') actn = `${o.delivery ? `<div class="small muted mt">Delivered to ${esc(o.delivery.pod_name || '')} · ${fmtDT(o.delivered_at)}</div>` : `<div class="small muted mt">Delivered ${fmtDT(o.delivered_at)}</div>`}${o.saved ? `<div class="tiny ok">Saved ${rupee(o.saved)} with generics</div>` : ''}
    <div class="row gap mt"><button class="btn ghost grow" onclick="refillModal(${o.id},${o.refill_days || 0})">${o.refill_due ? 'Reminder ' + fmtDay(new Date(o.refill_due + 'T09:00:00+05:30').getTime() / 1000) : 'Remind me'}</button><button class="btn grow" onclick="reorderMed(${o.id})">Reorder</button></div>
    <label class="chk mt ${o.sub_active ? 'on' : ''}"><input type="checkbox" ${o.sub_active ? 'checked' : ''} onchange="medSubscribe(${o.id}, this.checked)"><div class="small"><b>Every month from this shop</b><div class="tiny muted">${o.sub_active && o.sub_next ? 'Next order around ' + fmtDay(new Date(o.sub_next + 'T09:00:00+05:30').getTime() / 1000) + '. ' : ''}The shop confirms the price and sends it; pay at delivery.</div></div></label>
    ${o.rating ? `<div class="small mt">You rated the shop ${'★'.repeat(o.rating)}${o.rider_rating ? ' · rider ' + '★'.repeat(o.rider_rating) : ''}</div>` : `<button class="btn sm ghost mt" onclick="rateMed(${o.id})">Rate the shop and rider</button>`}`;
  else if (['CANCELLED', 'REJECTED', 'RETURNED'].includes(o.status) && (o.rx_urls.length || o.rx_sample || o.items.length)) actn += `<button class="btn sm plain mt" onclick="reorderMed(${o.id})">Send again</button>`;
  return `<div class="card"><div class="row"><b>${esc(o.code)}</b>${moPill(o.status)}</div>
    <div class="small muted">${esc(o.patient_name)} · ${esc(o.pharmacy ? o.pharmacy.name : '')} · ${fmtDT(o.created)}${o.wallet_used ? ' · wallet ' + rupee(o.wallet_used) : ''}</div>
    ${items}${o.pharmacist_note ? `<div class="tiny muted mt">Pharmacist: ${esc(o.pharmacist_note)}</div>` : ''}${actn}</div>`;
}
function newMedModal() {
  const h = S.home || {};
  const mems = (h.members || []), adrs = (h.addresses || []).filter(a => a.serviceable && a.serviceable.ok);
  const go = async () => {
    const fd = new FormData();
    [...$('#mrx').files].slice(0, 4).forEach(f => fd.append('files', f));
    fd.append('request', $('#mrq').value); fd.append('member_id', $('#mmb').value); fd.append('address_id', $('#mad').value);
    const ids = $$('input[name=mshop]:checked').map(c => c.value); if (!ids.length && $('#mshops')) return toast('Choose at least one shop', 'err');
    fd.append('dist_ids', ids.join(','));
    $('#mgo').disabled = true;
    const r = await act(() => api('POST', '/api/patient/meds', undefined, fd), 'Sent. The shop will send its price shortly.');
    $('#mgo').disabled = false;
    if (r) { closeModal(); patientMeds(); }
  };
  const open = () => {
    modal(`<h3>Order medicines</h3>
      <label class="f" for="mrx">Prescription (photo or PDF, up to 4)</label><input class="in" type="file" id="mrx" accept="image/*,.pdf" multiple capture="environment">
      <label class="f" for="mrq">Or write what you need</label><textarea class="in" id="mrq" rows="3" placeholder="e.g. Telmisartan 40 mg, 2 strips"></textarea>
      <label class="f" for="mmb">For</label><select class="in" id="mmb">${mems.map(m => `<option value="${m.id}">${esc(m.name)} (${esc(m.relation)})</option>`).join('')}</select>
      <label class="f" for="mad">Deliver to</label>${adrs.length ? `<select class="in" id="mad">${adrs.map(a => `<option value="${a.id}">${esc(a.label)} · ${esc(a.sector)}</option>`).join('')}</select>` : '<div class="note small">Add a delivery address in our service area first.</div>'}
      ${adrs.length ? `<label class="f">Choose a shop near you</label><div id="mshops" class="col shop-list"><div class="small muted">Finding shops…</div></div>
      <div class="tiny muted mt">The shop sends its price within ${(S.meds && S.meds.reply_min) || 20} minutes. If it cannot, you can send it to another shop yourself or let us pick the nearest open one.</div>` : ''}
      <div class="sheet-foot"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn grow" id="mgo" ${adrs.length ? '' : 'disabled'}>Send to the shop</button></div>
      ${adrs.length ? '' : '<button class="btn plain block" onclick="addAddressModal(() => { S.home = null; newMedModal(); })">+ Add address</button>'}`);
    if ($('#mgo')) $('#mgo').onclick = go;
    const box = $('#modal .mbox'); if (box) box.classList.add('sheet', 'tall');
    // the button names the chosen shop, so nobody has to scroll to find it
    $('#modal').addEventListener('change', e => {
      if (e.target.name !== 'mshop') return;
      const row = e.target.closest('label'), nm = row && row.querySelector('b');
      if ($('#mgo')) $('#mgo').textContent = nm ? `Send to ${nm.textContent}` : 'Send to the shop';
    });
    if ($('#mad')) { $('#mad').onchange = loadShops; loadShops(); }
  };
  if (!S.home) api('GET', '/api/patient/home').then(d => { S.home = d; newMedModal(); }); else open();
}
async function loadShops() {
  const a = ((S.home || {}).addresses || []).find(x => String(x.id) === $('#mad').value);
  const box = $('#mshops'); if (!a || !box) return;
  const list = await api('GET', `/api/patient/shops?lat=${a.lat}&lng=${a.lng}`).catch(() => []);
  if ($('#mshops')) box.innerHTML = shopRows(list, (S.meds && S.meds.max_shops) || 5);
}
async function medSubscribe(id, on) {
  if (await act(() => api('POST', `/api/patient/meds/${id}/subscribe`, { on }), on ? 'Monthly medicines started' : 'Monthly medicines stopped')) patientMeds();
}
function rateMed(id) {
  let s1 = 0, s2 = 0;
  modal(`<h3>Rate this order</h3><label class="f">The shop</label><div class="stars" id="ms1">${[1, 2, 3, 4, 5].map(i => `<button aria-label="${i} star" data-i="${i}">★</button>`).join('')}</div>
    <label class="f">The delivery rider</label><div class="stars" id="ms2">${[1, 2, 3, 4, 5].map(i => `<button aria-label="${i} star" data-i="${i}">★</button>`).join('')}</div>
    <input class="in mt" id="mfb" placeholder="Anything we should know? (optional)"><div class="row mt"><button class="btn ghost" onclick="closeModal()">Later</button><button class="btn" id="mrg">Submit</button></div>`, { nofocus: true });
  $$('#ms1 button').forEach(b => b.onclick = () => { s1 = +b.dataset.i; $$('#ms1 button').forEach((x, j) => x.classList.toggle('on', j < s1)); });
  $$('#ms2 button').forEach(b => b.onclick = () => { s2 = +b.dataset.i; $$('#ms2 button').forEach((x, j) => x.classList.toggle('on', j < s2)); });
  $('#mrg').onclick = async () => { if (!s1) return toast('Rate the shop', 'err'); if (await act(() => api('POST', `/api/patient/meds/${id}/rate`, { stars: s1, rider_stars: s2 || null, feedback: $('#mfb').value }), 'Thank you')) { closeModal(); patientMeds(); } };
}
async function pickGeneric(oid, k, on) {
  const o = S.meds.orders.find(x => x.id === oid);
  const use = o.items.map((i, j) => (j === k ? on : !!i.orig) ? j : null).filter(j => j !== null);
  $('#pm').dataset.busy = 1;
  const r = await act(() => api('POST', `/api/patient/meds/${oid}/choose`, { use_alt: use }), on ? 'Switched to the generic' : 'Back to the brand');
  delete $('#pm').dataset.busy;
  if (r) patientMeds();
}
function refillModal(id, days) {
  modal(`<h3>Reorder reminder</h3><p class="small muted">We remind you by app and email a few days before the medicines run out. Reordering sends the same prescription to the pharmacy, who checks it and quotes again.</p>
    <label class="f">These medicines last about</label><div>${[15, 30, 60, 90].map(n => `<span class="chip ${n === (days || 30) ? 'on' : ''}" data-r="${n}" onclick="$$('[data-r]').forEach(c=>c.classList.remove('on'));this.classList.add('on')">${n} days</span>`).join('')}</div>
    <div class="row mt">${days ? '<button class="btn ghost" id="rfoff">Turn off</button>' : '<button class="btn ghost" onclick="closeModal()">Cancel</button>'}<button class="btn" id="rfgo">Set reminder</button></div>`, { nofocus: true });
  const save = async d => { if (await act(() => api('POST', `/api/patient/meds/${id}/refill`, { days: d }), d ? 'Reminder set' : 'Reminder off')) { closeModal(); patientMeds(); } };
  $('#rfgo').onclick = () => save(parseInt($('[data-r].on').dataset.r));
  if ($('#rfoff')) $('#rfoff').onclick = () => save(0);
}
async function reorderMed(id) {
  if (!await confirmBox('Reorder these medicines?', 'The same prescription goes to the nearest partner pharmacy. Nothing is charged until you approve their quote.', 'Send to pharmacy', 'green')) return;
  if (await act(() => api('POST', `/api/patient/meds/${id}/reorder`), 'Sent to the pharmacy')) patientMeds();
}
async function cancelMed(id) { if (await confirmBox('Cancel this order?', 'The pharmacy will stop preparing it.', 'Cancel order')) { await act(() => api('POST', `/api/patient/meds/${id}/cancel`), 'Cancelled'); patientMeds(); } }
function approveMed(id) {
  const o = S.meds.orders.find(x => x.id === id);
  modal(`<h3>Approve ${esc(o.code)}</h3><p class="small">${o.items.length} item(s) from ${esc(o.pharmacy.name)} · total <b>${rupee(o.total)}</b></p>
    <label class="f">How will you pay?</label>
    ${payOk('online') ? '<label class="chk on"><input type="radio" name="mpay" value="online" checked> Pay online now (UPI, card, net banking)</label>' : ''}
    <label class="chk ${payOk('online') ? '' : 'on'}"><input type="radio" name="mpay" value="cod" ${payOk('online') ? '' : 'checked'}> Cash or UPI to the rider at delivery</label>
    ${S.home && S.home.wallet && S.cfg.settings.wallet_on_meds && o.total >= S.cfg.settings.wallet_min_order ? `<label class="chk mt"><input type="checkbox" id="mwal"><div class="small">Use wallet credit (balance ${rupee(S.home.wallet)}, up to ${S.cfg.settings.wallet_max_pct}% of the medicines)</div></label>` : ''}
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Back</button><button class="btn" id="mapp">Confirm order</button></div>`);
  $$('input[name=mpay]').forEach(r => r.onchange = () => $$('input[name=mpay]').forEach(x => x.parentNode.classList.toggle('on', x.checked)));
  $('#mapp').onclick = async () => {
    const pm = $('input[name=mpay]:checked').value;
    let r;
    if (pm === 'online' && S.cfg.razorpay_key) {
      r = await act(() => api('POST', `/api/patient/meds/${id}/approve`, { pay_method: 'online', use_wallet: !!($('#mwal') && $('#mwal').checked) }));
      if (!r || !r.rp_order) return;
      await loadScript('https://checkout.razorpay.com/v1/checkout.js');
      new Razorpay({ key: r.rp_key, order_id: r.rp_order, amount: r.amount * 100, currency: 'INR', name: BRAND().name, description: o.code,
        prefill: { contact: S.user.phone, email: S.user.email || '' }, theme: { color: '#0E5E6F' },
        handler: async res => { if (await act(() => api('POST', `/api/patient/meds/${id}/approve`, { pay_method: 'online', ...res }), 'Paid. Your order is confirmed')) { closeModal(); patientMeds(); } } }).open();
      return;
    }
    if (pm === 'online') {   // demo gateway
      if (!await confirmBox('Demo payment', `Pay ${rupee(o.total)} with the demo gateway? No money moves.`, 'Pay')) return;
      r = await act(() => api('POST', `/api/patient/meds/${id}/approve`, { pay_method: 'online', result: 'success', use_wallet: !!($('#mwal') && $('#mwal').checked) }), 'Paid. Your order is confirmed');
    } else r = await act(() => api('POST', `/api/patient/meds/${id}/approve`, { pay_method: 'cod', use_wallet: !!($('#mwal') && $('#mwal').checked) }), 'Order confirmed');
    if (r) { closeModal(); patientMeds(); }
  };
}

/* ---------------------------------------------------------------- help */
async function patientHelp() {
  $('#app').innerHTML = mobileShell('Help', 'We reply here and by email', '<div id="ph-help">Loading…</div>', { nav: patientNav('help'), role: 'patient' });
  helpDesk('#ph-help');
}
function addMemberModal(after) {
  modal(`<h3>Add family member</h3>
    <label class="f" for="mn">Name</label><input class="in" id="mn" placeholder="Full name">
    <div class="row gap"><div class="grow"><label class="f" for="mr">Relation</label><select class="in" id="mr"><option>Mother</option><option>Father</option><option>Spouse</option><option>Son</option><option>Daughter</option><option>Grandparent</option><option>Other</option></select></div>
    <div><label class="f" for="ma">Age</label><input class="in" id="ma" inputmode="numeric" maxlength="3" style="width:90px"></div>
    <div><label class="f" for="mg">Gender</label><select class="in" id="mg"><option value="">—</option><option value="F">Female</option><option value="M">Male</option><option value="O">Other</option></select></div></div>
    <div class="row gap"><div class="grow"><label class="f" for="mph">Their mobile (WhatsApp)</label><input class="in" id="mph" inputmode="numeric" maxlength="10" placeholder="Optional"></div>
    <div class="grow"><label class="f" for="mem">Their email</label><input class="in" id="mem" type="email" placeholder="Optional"></div></div>
    <label class="chk mt on"><input type="checkbox" id="msr" checked><div class="small">Send their reports and bills to them too (WhatsApp and email)</div></label>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="msave">Save</button></div>`);
  $('#msave').onclick = async () => {
    const r = await act(() => api('POST', '/api/patient/members', { name: $('#mn').value, relation: $('#mr').value, age: parseInt($('#ma').value) || null, gender: $('#mg').value, phone: $('#mph').value, email: $('#mem').value, send_reports: $('#msr').checked }), 'Family member added');
    if (r) { closeModal(); if (after) after(r); else route(); }
  };
}
function addAddressModal(after) {
  const areas = (S.cfg ? S.cfg.areas : []);
  modal(`<h3>Add pickup address</h3>
    <p class="small muted">Tap the map to drop a pin at the door (you can drag it). The collector goes to this pin, not to your phone’s location.</p>
    <div class="row gap"><select class="in" id="asec" aria-label="Jump to an area"><option value="">Jump to an area…</option>${areas.map(s => `<option value="${s.lat},${s.lng}">${esc(s.name)}</option>`).join('')}</select>
      <button class="btn sm ghost nowrap" id="aloc">Use my location</button></div>
    <div id="mmap" class="map mt" style="height:240px"></div>
    <div id="asv" class="mt small muted">No pin yet.</div>
    <div class="row gap"><div class="grow"><label class="f" for="ah">House / flat no. *</label><input class="in" id="ah" placeholder="e.g. House 21, Tower B"></div>
      <div class="grow"><label class="f" for="af">Floor</label><input class="in" id="af" placeholder="e.g. 1st floor"></div></div>
    <label class="f" for="al">Landmark</label><input class="in" id="al" placeholder="e.g. Near park gate">
    <label class="f">Save as</label><div id="alb"><span class="chip on" data-v="Home">Home</span><span class="chip" data-v="Parents">Parents</span><span class="chip" data-v="Work">Work</span><span class="chip" data-v="Other">Other</span></div>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="asave">Save address</button></div>`, { wide: true, nofocus: true });
  let pin = null, label = 'Home', picker = null;
  $('#alb').onclick = e => { const c = e.target.closest('.chip'); if (!c) return; label = c.dataset.v; $$('#alb .chip').forEach(x => x.classList.toggle('on', x === c)); };
  setTimeout(() => {
    picker = pickLocation('mmap', null, async (lat, lng) => {
      pin = { lat, lng };
      const sv = await api('GET', `/api/serviceable?lat=${lat}&lng=${lng}`).catch(() => null);
      if (sv) $('#asv').innerHTML = sv.ok ? `<span class="pill green">Covered</span> ${esc(sv.message)} · ${esc(sv.territory || '')}` : `<span class="pill red">Not covered</span> ${esc(sv.message)}`;
      pin.ok = sv && sv.ok;
    });
    if (!picker) return;
    $('#asec').onchange = e => { if (!e.target.value) return; const [la, ln] = e.target.value.split(',').map(Number); picker.map.setView([la, ln], 16); picker.place(la + 0.0004, ln + 0.0003); };
    $('#aloc').onclick = () => {
      if (!navigator.geolocation) return toast('Location is not available on this device', 'err');
      navigator.geolocation.getCurrentPosition(p => { picker.map.setView([p.coords.latitude, p.coords.longitude], 17); picker.place(p.coords.latitude, p.coords.longitude); },
        () => toast('Location permission denied. Drop a pin on the map instead.', 'err'), { timeout: 8000 });
    };
  }, 60);
  $('#asave').onclick = async () => {
    if (!pin) return toast('Drop a pin on the map first', 'err');
    if (!$('#ah').value.trim()) return toast('Enter the house or flat number', 'err');
    const r = await act(() => api('POST', '/api/patient/addresses', { lat: pin.lat, lng: pin.lng, house: $('#ah').value, floor: $('#af').value, landmark: $('#al').value, label }), pin.ok ? 'Address saved' : 'Address saved, but this area is not covered yet');
    if (r) { closeModal(); if (after) after(r); else route(); }
  };
}

/* ---- booking wizard: who → where → tests → lab → time → pay */
const WSTEPS = 6;
function wizStep(n, title, body, canNext, nextLabel = 'Next') {
  const bar = [...Array(WSTEPS)].map((_, i) => `<div class="wb ${i + 1 <= n ? 'on' : ''}"></div>`).join('');
  return `<div class="row gap mb wbar" aria-hidden="true">${bar}</div><div class="small muted">Step ${n} of ${WSTEPS}</div><h2 class="wz-h">${esc(title)}</h2>
    ${body}<div class="row mt2 wz-foot"><button class="btn ghost" onclick="wizBack()" ${n === 1 ? 'disabled' : ''}>Back</button>
    <button class="btn green" onclick="wizNext()" ${canNext ? '' : 'disabled'}>${esc(nextLabel)}</button></div>`;
}
async function bookWizard(testId) {
  const home = await api('GET', '/api/patient/home').catch(() => null);
  if (!home) return;
  S.home = home;
  const d0 = S.cfg.today;
  S.W = S.W && S.W.uid === S.user.id && !testId ? S.W : { uid: S.user.id, step: 1, member_id: null, address_id: null, lab_id: null, names: new Set(), tests: new Set(), tab: 'pkg', search: '', date: d0, slot: null, main: S.user.phone, alt: '', pay: payOk('online') ? 'online' : payOk('upi_qr') ? 'upi_qr' : 'cash', coupon: '', disc: 0, rx: null };
  if (!S.W.names) S.W.names = new Set();
  S.W.step = 1;
  if (testId) {   // arriving from a test page on the website or a re-test reminder: pre-select that test
    const id = parseInt(testId);
    for (const l of S.cfg.labs) {
      const rows = await api('GET', `/api/labs/${l.id}/tests`).catch(() => []);
      const t = rows.find(r => r.id === id);
      if (t) { S.W.names = new Set([t.name]); S.W.tab = t.is_package ? 'pkg' : 'tst'; toast(t.name + ' added. Choose who and where.'); break; }
    }
    history.replaceState(null, '', location.pathname + location.search + '#/p/book');
  }
  $('#app').innerHTML = mobileShell('Book home collection', BRAND().name + ' · ' + BRAND().city, '<div id="wz"></div>', { nav: patientNav('book'), role: 'patient' });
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
    el.innerHTML = wizStep(2, 'Pickup address', `<div class="col">${h.addresses.map(a => { const sv = a.serviceable; return `<label class="chk ${W.address_id === a.id ? 'on' : ''}"><input type="radio" name="ad" ${W.address_id === a.id ? 'checked' : ''} onchange="S.W.address_id=${a.id};S.W.slot=null;renderWiz()">
      <div class="grow"><div class="row"><b>${esc(a.label)} · ${esc(a.sector || '')}</b>${sv.ok ? '<span class="pill green">Covered</span>' : '<span class="pill red">Not covered</span>'}</div>
      <div class="small muted">${esc([a.house, a.floor, a.landmark].filter(Boolean).join(', '))}</div>${sv.ok ? `<div class="tiny muted">Zone ${esc(sv.zone_id)} · ${esc(sv.territory || '')}</div>` : ''}</div></label>`; }).join('')}
      <button class="btn ghost" onclick="addAddressModal(async a=>{S.home=await api('GET','/api/patient/home');S.W.address_id=a.id;renderWiz()})">+ Add new address with map pin</button>
      <div class="note small">The collector comes to this confirmed address even if the person booking is somewhere else.</div></div>`,
    !!(W.address_id && (h.addresses.find(a => a.id === W.address_id) || {}).serviceable?.ok));
  } else if (W.step === 3) {
    if (!S.cat) S.cat = await api('GET', '/api/tests/catalog').catch(() => []);
    const sel = S.cat.filter(t => W.names.has(t.name));
    const from = sel.reduce((s, t) => s + t.min, 0);
    const list = S.cat.filter(t => (W.tab === 'pkg' ? t.is_package : !t.is_package) && (!W.search || t.name.toLowerCase().includes(W.search.toLowerCase())));
    el.innerHTML = wizStep(3, 'Which tests?', `<div class="tabs"><button class="${W.tab === 'pkg' ? 'on' : ''}" onclick="S.W.tab='pkg';renderWiz()">Health packages</button><button class="${W.tab === 'tst' ? 'on' : ''}" onclick="S.W.tab='tst';renderWiz()">Single tests</button></div>
      <input class="in mt" id="tsearch" placeholder="Search tests, e.g. CBC, LFT, thyroid" value="${esc(W.search)}" aria-label="Search tests">
      <div class="col mt">${list.map(t => { const on = W.names.has(t.name); const nm = jsArg(t.name); return `<label class="chk ${on ? 'on' : ''}"><input type="checkbox" ${on ? 'checked' : ''} onchange="wizToggle(${nm})">
        <div class="grow"><div class="row"><b>${esc(t.name)}</b><span class="price">${t.mrp && t.mrp > t.min ? `<s>${rupee(t.mrp)}</s> ` : ''}<b>${t.min !== t.max ? 'from ' : ''}${rupee(t.min)}</b></span></div>
        ${t.includes ? `<div class="tiny muted">${esc(t.includes)}</div>` : ''}<div>${t.fasting ? '<span class="pill amber">Fasting 10–12 h</span>' : '<span class="pill green">No fasting</span>'} <span class="tiny muted">${t.labs} lab${t.labs > 1 ? 's' : ''}</span></div></div></label>`; }).join('')}</div>
      <div class="sumbar mt"><span>${sel.length} selected</span><b>${sel.length ? 'from ' + rupee(from) : ''}</b></div>`, W.names.size > 0, 'Choose a lab');
    const s = $('#tsearch'); s.oninput = () => { W.search = s.value; clearTimeout(S.keys.st); S.keys.st = setTimeout(() => { renderWiz().then(() => { const n = $('#tsearch'); n.focus(); n.setSelectionRange(n.value.length, n.value.length); }); }, 250); };
  } else if (W.step === 4) {
    const addr = h.addresses.find(a => a.id === W.address_id);
    const key = [...W.names].sort().join('|') + '@' + W.address_id;
    if (W.labsKey !== key) { W.labs = await api('POST', '/api/labs/compare', { names: [...W.names], lat: addr.lat, lng: addr.lng }).catch(() => []); W.labsKey = key; if (!W.labs.find(l => l.id === W.lab_id)) W.lab_id = null; }
    if (!W.lab_id && W.labs.length) W.lab_id = W.labs[0].id;
    const lab = W.labs.find(l => l.id === W.lab_id);
    if (lab) { W.testRows = lab.tests; W.tests = new Set(lab.tests.map(t => t.id)); }
    el.innerHTML = wizStep(4, 'Choose a lab', W.labs.length ? `<p class="small muted">Labs that do all ${W.names.size} test${W.names.size > 1 ? 's' : ''}, with distance from ${esc(addr.label)}, rating and price.</p>
      <div class="col">${W.labs.map(l => `<label class="chk lab-pick ${W.lab_id === l.id ? 'on' : ''}"><input type="radio" name="lab" ${W.lab_id === l.id ? 'checked' : ''} onchange="S.W.lab_id=${l.id};renderWiz()">
        <div class="grow"><div class="row"><b>${esc(l.name)}</b><b>${rupee(l.total)}</b></div>
        <div class="small">${l.rating ? `<span class="stars-s">★ ${l.rating}</span> <span class="muted">(${l.ratings})</span> · ` : '<span class="muted">New · </span>'}${l.km != null ? l.km + ' km away' : esc(l.sector)}${l.accreditation ? ' · ' + esc(l.accreditation) : ''}</div>
        <div class="tiny muted">${esc(l.address || l.sector)} · report in about ${l.report_hours} h</div>${l.featured ? '<span class="pill teal mt">Recommended</span>' : ''}</div></label>`).join('')}</div>`
      : '<div class="card warn small">No single lab does all of these tests together. Go back and remove one, or book them separately.</div>', !!lab);
  } else if (W.step === 5) {
    const addr = h.addresses.find(a => a.id === W.address_id);
    const days = [...Array(5)].map((_, i) => { const d = new Date(S.cfg.today + 'T00:00:00+05:30'); d.setDate(d.getDate() + i); return d.toLocaleDateString('en-CA', TZ); });
    const sl = await api('GET', `/api/slots?date=${W.date}&zone=${encodeURIComponent(addr.zone_id)}`).catch(() => []);
    if (W.date === days[0] && !W.autoDay && sl.length && sl.every(s => s.full || s.past)) { W.autoDay = true; W.date = days[1]; return renderWiz(); }
    if (W.slot && !sl.find(s => s.slot === W.slot && !s.full && !s.past)) W.slot = null;
    const fasting = (W.testRows || []).some(t => W.tests.has(t.id) && t.fasting);
    el.innerHTML = wizStep(5, 'Date and time', `<label class="f">Date</label><div>${days.map(d => `<span class="chip ${W.date === d ? 'on' : ''}" onclick="S.W.date='${d}';S.W.slot=null;renderWiz()">${fmtDate(d)}</span>`).join('')}</div>
      <label class="f">Slot · ${esc(addr.sector)} (zone ${esc(addr.zone_id)})</label><div>${sl.map(s => {
        const off = s.full || s.past; const left = s.capacity - s.booked;
        return `<span class="chip ${W.slot === s.slot ? 'on' : ''} ${off ? 'off' : ''}" ${off ? 'aria-disabled="true"' : `onclick="S.W.slot='${s.slot}';renderWiz()"`}>${esc(s.slot)}<small>${s.past ? 'passed' : s.full ? 'full' : left + ' left'}</small></span>`;
      }).join('')}</div>
      ${fasting ? '<div class="note amber small mt">Fasting tests selected: morning slots (7–10 AM) work best.</div>' : ''}
      <div class="note small mt">Each slot holds only as many visits as the riders of this territory can serve, so a slot never gets overbooked.</div>`, !!W.slot);
  } else if (W.step === 6) {
    const m = h.members.find(x => x.id === W.member_id), a = h.addresses.find(x => x.id === W.address_id);
    const lab = (W.labs || []).find(l => l.id === W.lab_id) || {};
    const sel = (W.testRows || []).filter(t => W.tests.has(t.id));
    const total = sel.reduce((s, t) => s + t.price, 0);
    const st = S.cfg.settings;
    const fee = total >= st.free_above ? 0 : st.collection_fee;
    const before = Math.max(0, total + fee - (W.disc || 0));
    const off = W.pay !== 'cash' ? Math.min(before, st.pay_now_off || 0) : 0;
    const due = before - off;
    const eligible = Math.max(0, sel.filter(t => !t.no_wallet).reduce((s, t) => s + t.price, 0) - (W.disc || 0));
    const wal = h.wallet && due >= (st.wallet_min_order || 0) ? Math.min(h.wallet, Math.floor(eligible * (st.wallet_max_pct || 0) / 100), due) : 0;
    const pay = due - (W.useWallet && wal ? wal : 0);
    const fasting = sel.some(t => t.fasting);
    const offTxt = st.pay_now_off ? ` · ${rupee(st.pay_now_off)} off` : '';
    el.innerHTML = wizStep(6, 'Review and pay', `
      <div class="card"><div class="kv"><div>Patient</div><div><b>${esc(m.name)}</b></div><div>Address</div><div>${esc(a.label)} · ${esc(a.sector)}<div class="small muted">${esc([a.house, a.floor, a.landmark].filter(Boolean).join(', '))}</div></div>
        <div>Lab</div><div>${esc(lab.name || '')}${lab.rating ? ` <span class="small muted">★ ${lab.rating}</span>` : ''}</div><div>Slot</div><div>${fmtDate(W.date)}, ${esc(W.slot)}</div><div>Tests</div><div>${sel.map(t => esc(t.name)).join(', ')}</div></div>
        ${fasting ? '<div class="note amber small mt">Fasting needed. We will remind you the evening before.</div>' : ''}</div>
      <label class="f" for="cm">Main contact number</label><input class="in" id="cm" value="${esc(W.main)}" inputmode="numeric" maxlength="10" oninput="S.W.main=this.value">
      <label class="f" for="ca">Alternate number (called if the main one is not reachable)</label><input class="in" id="ca" value="${esc(W.alt)}" inputmode="numeric" maxlength="10" placeholder="Optional" oninput="S.W.alt=this.value">
      <label class="f" for="rx">Doctor’s prescription (optional)</label><input class="in" type="file" id="rx" accept="image/*,.pdf">
      <label class="f" for="cpn">Coupon</label><div class="row gap"><input class="in" id="cpn" value="${esc(W.coupon)}" placeholder="e.g. HEALTH10" style="text-transform:uppercase"><button class="btn ghost nowrap" onclick="applyCoupon(${total})">${W.disc ? 'Applied' : 'Apply'}</button></div>
      ${W.couponNote ? `<div class="tiny muted">${esc(W.couponNote)}</div>` : ''}
      <label class="f">Payment</label><div class="col">
        ${[['online', 'Pay now' + offTxt, 'Cards, UPI apps, net banking' + (S.cfg.integrations.payments ? ' · Razorpay' : ' · demo gateway')], ['upi_qr', 'Pay now by UPI QR' + offTxt, 'Scan, pay, then enter the UTR; verified by our team'], ['cash', 'Pay at sample collection', 'Cash or UPI to the collector at the visit']].filter(([v]) => payOk(v)).map(([v, l, s]) =>
          `<label class="chk ${W.pay === v ? 'on' : ''}"><input type="radio" name="pm" ${W.pay === v ? 'checked' : ''} onchange="S.W.pay='${v}';renderWiz()"><div><b>${l}</b><div class="small muted">${s}</div></div></label>`).join('')}</div>
      ${W.pay === 'cash' && st.door_cancel_fee ? `<div class="note amber small mt">If you cancel after the collector has set out for your address, a visit charge of ${rupee(st.door_cancel_fee)} is payable to the collector.</div>` : ''}
      <div class="card mt"><div class="row small"><span>Tests</span><span>${rupee(total)}</span></div><div class="row small"><span>Home collection</span><span>${fee ? rupee(fee) : 'Free'}</span></div>
        ${W.disc ? `<div class="row small"><span>Coupon ${esc(W.coupon)}</span><span>− ${rupee(W.disc)}</span></div>` : ''}
        ${off ? `<div class="row small"><span>Paying now</span><span>− ${rupee(off)}</span></div>` : ''}
        ${wal ? `<label class="chk mt ${W.useWallet ? 'on' : ''}"><input type="checkbox" ${W.useWallet ? 'checked' : ''} onchange="S.W.useWallet=this.checked;renderWiz()"><div>Use wallet: <b>− ${rupee(wal)}</b><div class="tiny muted">Balance ${rupee(h.wallet)} · wallet pays up to ${st.wallet_max_pct}% of an order</div></div></label>`
          : h.wallet ? `<div class="tiny muted mt">Wallet ${rupee(h.wallet)}: usable on orders of ${rupee(st.wallet_min_order)} or more, up to ${st.wallet_max_pct}% of the tests${sel.some(t => t.no_wallet) ? ' (some tests are not covered)' : ''}.</div>` : ''}
        ${W.useWallet && wal ? `<div class="row small"><span>Wallet</span><span>− ${rupee(wal)}</span></div>` : ''}
        <div class="row mt"><b>Total</b><b>${rupee(pay)}</b></div>
        <div class="tiny muted mt">${fee ? `Home collection is free above ${rupee(st.free_above)}. ` : ''}Everything is shown before you pay. Nothing is added later.</div></div>`, true, 'Confirm booking');
    const rx = $('#rx'); rx.onchange = () => { S.W.rx = rx.files[0] || null; };
  }
}
function wizToggle(name) { const W = S.W; if (W.names.has(name)) W.names.delete(name); else W.names.add(name); renderWiz(); }
async function applyCoupon(total) {
  const code = $('#cpn').value.trim().toUpperCase();
  if (!code) { S.W.coupon = ''; S.W.disc = 0; S.W.couponNote = ''; return renderWiz(); }
  const r = await act(() => api('POST', '/api/coupons/check', { code, tests_total: total }));
  if (r) { S.W.coupon = r.code; S.W.disc = r.discount; S.W.couponNote = `${r.note} · you save ${rupee(r.discount)}`; toast('Coupon applied'); }
  else { S.W.coupon = ''; S.W.disc = 0; S.W.couponNote = ''; }
  renderWiz();
}
function wizBack() { if (S.W.step > 1) { S.W.step--; renderWiz(); window.scrollTo(0, 0); } }
async function wizNext() {
  const W = S.W;
  if (W.step < WSTEPS) { W.step++; window.scrollTo(0, 0); return renderWiz(); }
  const btn = $('.wz-foot .btn.green'); if (btn) btn.disabled = true;
  const r = await act(() => api('POST', '/api/bookings', {
    member_id: W.member_id, address_id: W.address_id, lab_id: W.lab_id, test_ids: [...W.tests], date: W.date, slot: W.slot,
    contact_main: W.main, contact_alt: W.alt, pay_method: W.pay, coupon: W.coupon, use_wallet: !!W.useWallet,
  }));
  if (btn) btn.disabled = false;
  if (!r) return;
  if (W.rx) { const fd = new FormData(); fd.append('file', W.rx); await act(() => api('POST', `/api/bookings/${r.id}/prescription`, undefined, fd)); }
  S.W = null;
  if (r.pay_method === 'online') payModal(r);
  else if (r.pay_method === 'upi_qr') upiModal(r);
  else { toast('Booking confirmed: ' + r.code); location.hash = '#/p/b/' + r.id; }
}
function payModal(b) {
  if (b.rp_order || (S.cfg.integrations.payments && S.cfg.razorpay_key)) return razorpayCheckout(b);
  modal(`<h3>Complete payment</h3><div class="gw"><div class="gh"><b>Demo payment gateway</b><span>${rupee(b.amount)}</span></div>
    <div class="gb"><p class="small muted">This stands in for Razorpay checkout until the live keys are added. No real money moves.</p>
    <div class="kv"><div>Booking</div><div>${esc(b.code)}</div><div>Pay to</div><div>${esc(BRAND().company || BRAND().name)}</div></div>
    <button class="btn green block mt" id="pyes">Pay ${rupee(b.amount)}</button><button class="btn plain block" id="pno">Simulate a failed payment</button></div></div>`, { sticky: true, nofocus: true });
  $('#pyes').onclick = async () => { const r = await act(() => api('POST', `/api/bookings/${b.id}/pay`, { result: 'success' }), 'Payment received'); if (r) { closeModal(); location.hash = '#/p/b/' + b.id; } };
  $('#pno').onclick = async () => { await act(() => api('POST', `/api/bookings/${b.id}/pay`, { result: 'failed' })); toast('Payment failed. You can retry from the booking page.', 'err'); closeModal(); location.hash = '#/p/b/' + b.id; };
}
function loadScript(src) { return new Promise((res, rej) => { if ($(`script[src="${src}"]`)) return res(); const s = document.createElement('script'); s.src = src; s.onload = res; s.onerror = rej; document.head.appendChild(s); }); }
async function razorpayCheckout(b) {
  let order = b.rp_order, key = b.rp_key || S.cfg.razorpay_key;
  if (!order) { const r = await act(() => api('POST', `/api/bookings/${b.id}/pay`, { retry: true })); if (!r) return; order = r.rp_order; key = r.rp_key; }
  try { await loadScript('https://checkout.razorpay.com/v1/checkout.js'); } catch (e) { return toast('Could not open the payment page. Check the internet connection.', 'err'); }
  const rzp = new window.Razorpay({
    key, order_id: order, amount: Math.round(b.amount * 100), currency: 'INR', name: BRAND().name, description: b.code,
    prefill: { contact: S.user.phone, name: S.user.name, email: S.user.email || '' }, theme: { color: '#0E5E6F' },
    handler: async resp => { const r = await act(() => api('POST', `/api/bookings/${b.id}/pay`, resp), 'Payment received'); location.hash = '#/p/b/' + b.id; if (r) S.keys.bact = null; },
    modal: { ondismiss: () => { toast('Payment not completed. You can retry from the booking page.', 'err'); location.hash = '#/p/b/' + b.id; } },
  });
  rzp.open();
}
function upiModal(b) {
  modal(`<h3>Pay by UPI QR</h3><p class="small muted">Scan with any UPI app and pay ${rupee(b.amount)}. Then enter the 12-digit UTR (UPI reference number) from your UPI app.</p>
    <div class="qrbox" id="upiqr"></div>${b.upi_link ? `<a class="btn ghost block" href="${esc(b.upi_link)}">Open UPI app</a>` : '<div class="demo-help center">Demo QR. It is not linked to any UPI account.</div>'}
    <label class="f" for="utr">UTR / reference number</label><input class="in" id="utr" inputmode="numeric" maxlength="12" placeholder="12-digit UTR">
    ${S.cfg.demo ? `<button class="btn plain sm" onclick="$('#utr').value=String(Date.now()).slice(-12)">Fill a demo UTR</button>` : ''}
    <button class="btn green block mt" id="usub">Submit UTR</button><button class="btn plain block" onclick="closeModal();location.hash='#/p/b/${b.id}'">I will pay later</button>`, { sticky: true, nofocus: true });
  try { new QRCode($('#upiqr'), { text: b.upi_link || ('DEMO QR - NOT A PAYMENT - ' + b.code), width: 180, height: 180 }); } catch (e) { /* ignore */ }
  $('#usub').onclick = async () => { const r = await act(() => api('POST', `/api/bookings/${b.id}/pay`, { utr: $('#utr').value }), 'UTR submitted; our team will verify it'); if (r) { closeModal(); location.hash = '#/p/b/' + b.id; } };
}

/* ---- booking detail */
const P_STEPS = ['Booked', 'Collector assigned', 'Availability confirmed', 'On the way', 'Arrived', 'Sample collected', 'Delivered to lab', 'Report ready'];
const P_IDX = { PAYMENT_PENDING: 0, BOOKED: 0, OFFERED: 0, RECOLLECT_PENDING: 0, ASSIGNED: 1, CONFIRMING: 1, UNREACHABLE: 1, CONFIRMED: 2, EN_ROUTE: 3, ARRIVED: 4, COLLECTED: 5, TO_LAB: 5, DELIVERED: 6, REPORT_READY: 7, SAMPLE_REJECTED: 6 };
async function patientBooking(id) {
  $('#app').innerHTML = mobileShell('Booking', '', `<div id="bh"></div><div id="bmapw" class="mt"><div id="bmap" class="map"></div><div id="beta" class="small muted mt"></div></div>
    <div id="bact" class="mt"></div><div class="sec">Progress</div><div class="card"><ul class="steps" id="bsteps"></ul></div>
    <div id="bchatw"></div><div id="bpay"></div><div class="sec">Activity</div><div class="card log" id="blog"></div>`, { nav: patientNav(''), role: 'patient' });
  mkMap('bmap');
  every(3000, async () => {
    const b = await api('GET', '/api/bookings/' + id).catch(() => null);
    if (!b || !$('#bh')) return;
    S.cur = b;
    nativeRemind(b);
    $('.m-top .s').textContent = b.code;
    $('#bh').innerHTML = `<div class="card"><div class="row"><div><div class="small muted">${esc(b.code)}</div><h3 style="font-size:17px">${esc(b.patient_name)}</h3></div>${pill(b.status)}</div>
      <div class="small mt">${b.slot_date ? fmtDate(b.slot_date) + ', ' + esc(b.slot) : 'Time not chosen yet'} · ${esc(b.lab ? b.lab.name : '')}</div><div class="small muted">${esc(testsText(b))}</div>
      <div class="small muted">${esc(b.addr)}, ${esc(b.sector)} · zone ${esc(b.zone_id || '')}</div>
      ${b.track_url && !['CANCELLED'].includes(b.status) ? `<button class="btn sm plain mt" onclick="shareLink('${esc(b.track_url)}','Track ${esc(b.code)}')">Share live tracking with family</button>` : ''}</div>`;
    const idx = P_IDX[b.status] ?? 0;
    $('#bsteps').innerHTML = b.status === 'CANCELLED' ? '<li>Booking cancelled</li>' : b.status === 'SAMPLE_REJECTED' ? `<li class="cur"><span class="b"></span>Sample could not be tested (${esc(b.recollect_reason || '')}). A free re-collection was created.</li>`
      : P_STEPS.map((s, i) => { const done = i < idx || (i === idx && i === 7); return `<li class="${done ? 'done' : i === idx ? 'cur' : ''}"><span class="b">${done ? '✓' : ''}</span>${esc(s)}</li>`; }).join('');
    const r = b.rider;
    const items = [{ lat: b.lat, lng: b.lng, color: '#15936B', label: '⌂', pin: true, tip: 'Pickup address' }];
    if (r && ['ASSIGNED', 'CONFIRMING', 'CONFIRMED', 'EN_ROUTE', 'ARRIVED', 'COLLECTED', 'TO_LAB'].includes(b.status)) items.push({ lat: r.lat, lng: r.lng, color: '#0E5E6F', label: '🏍', tip: r.name, z: 500 });
    if (['COLLECTED', 'TO_LAB', 'DELIVERED', 'REPORT_READY'].includes(b.status) && b.lab) items.push({ lat: b.lab.lat, lng: b.lab.lng, color: '#C2410C', label: 'L', pin: true, tip: b.lab.name });
    const line = r && b.status === 'EN_ROUTE' ? [[r.lat, r.lng], [b.lat, b.lng]] : r && b.status === 'TO_LAB' ? [[r.lat, r.lng], [b.lab.lat, b.lab.lng]] : null;
    drawMap('bmap', items, line);
    $('#beta').innerHTML = r && r.eta_min && b.status === 'EN_ROUTE' ? `<b>${esc(r.name)}</b> is about <b>${r.eta_min} min</b> away (${r.dist_km} km)` : r && b.status === 'TO_LAB' ? `Sample on the way to ${esc(b.lab.name)} · about ${r.eta_min} min` : '';
    const key = [b.status, b.pay_status, b.rating, !!b.report_url, b.refund_status, r && r.id, b.verify_code].join('|');
    if (S.keys.bact !== key) { S.keys.bact = key; $('#bact').innerHTML = patientAction(b); }
    const live = $('#bcode-live'); if (live && r) live.textContent = r.eta_min && b.status === 'EN_ROUTE' ? `${r.eta_min} min away` : '';
    if (r && !['CANCELLED', 'REPORT_READY', 'DELIVERED'].includes(b.status)) {
      if (!$('#bchat')) $('#bchatw').innerHTML = `<div class="sec">Chat with your collector</div><div class="card"><div class="chat" id="bchat" aria-live="polite"></div>
        <form class="row gap mt" onsubmit="event.preventDefault();sendMsg(${b.id},'bmsg')"><input class="in" id="bmsg" placeholder="Type a message" aria-label="Message"><button class="btn sm">Send</button></form></div>`;
      renderChat('bchat', b.messages);
    } else $('#bchatw').innerHTML = '';
    $('#blog').innerHTML = b.events.slice().reverse().map(e => `<div><span>${fmtTime(e.ts)}</span><span>${esc(e.text)}</span></div>`).join('');
    $('#bpay').innerHTML = b.pay_method === 'free' ? '' : `<div class="sec">Payment</div><div class="card"><div class="row"><span>${esc(PAY_M[b.pay_method] || b.pay_method)}</span>${payPill(b.pay_status)}</div>
      <div class="row small mt"><span class="muted">Tests</span><span>${rupee(b.tests_total)}</span></div><div class="row small"><span class="muted">Home collection</span><span>${b.collection_fee ? rupee(b.collection_fee) : 'Free'}</span></div>
      ${b.discount ? `<div class="row small"><span class="muted">Coupon ${esc(b.coupon)}</span><span>− ${rupee(b.discount)}</span></div>` : ''}
      ${b.wallet_used ? `<div class="row small"><span class="muted">Wallet</span><span>− ${rupee(b.wallet_used)}</span></div>` : ''}
      <div class="row mt"><b>Total</b><b>${rupee(b.amount)}</b></div>${b.utr ? `<div class="tiny muted">UTR ${esc(b.utr)}</div>` : ''}
      ${b.refund_status ? `<div class="note small mt">Refund ${b.refund_status === 'refunded' ? 'processed' : 'requested; it is usually completed within 5–7 working days'} · ${rupee(b.refund_amount)}</div>` : ''}
      ${b.receipt_url ? `<a class="btn sm plain mt" href="${esc(b.receipt_url)}" target="_blank" rel="noopener">Receipt</a>` : ''}${b.prescription_url ? ` <a class="btn sm plain mt" href="${esc(b.prescription_url)}" target="_blank" rel="noopener">Prescription</a>` : ''}</div>`;
  });
}
function patientAction(b) {
  const r = b.rider;
  const canChange = !['EN_ROUTE', 'ARRIVED', 'COLLECTED', 'TO_LAB', 'DELIVERED', 'REPORT_READY', 'CANCELLED', 'SAMPLE_REJECTED', 'RECOLLECT_PENDING'].includes(b.status);
  let h = '';
  if (b.status === 'RECOLLECT_PENDING') h += `<div class="card warn"><h3>Choose a time for the free re-collection</h3><p class="small">${esc(b.lab ? b.lab.name : 'The lab')} could not test the earlier sample: ${esc(b.recollect_reason || '')}. There is no charge for collecting again.</p>
    <button class="btn amber block" onclick="rescheduleModal(${b.id},'${esc(b.zone_id)}',true)">Choose date and time</button></div>`;
  if (b.status === 'PAYMENT_PENDING') h += `<div class="card warn"><h3>Payment pending</h3><p class="small">Complete the payment to confirm this booking. The slot is held for you.</p><button class="btn green block" onclick='${b.pay_method === 'online' ? 'payModal' : 'upiModal'}(${JSON.stringify({ id: b.id, code: b.code, amount: b.amount })})'>Pay ${rupee(b.amount)}</button><button class="btn plain block" onclick="payLater(${b.id}, ${b.pay_now_off || 0})">Pay at sample collection instead</button></div>`;
  if (['BOOKED', 'OFFERED'].includes(b.status)) h += `<div class="card"><h3>Finding your collector</h3><p class="small muted">The rider of your territory gets the job first. If they are busy, the nearest rider from a neighbouring territory gets it.</p></div>`;
  if (['ASSIGNED', 'CONFIRMING', 'UNREACHABLE'].includes(b.status)) h += `<div class="card hl"><h3>${esc(r ? r.name : 'Collector')} will visit</h3><p class="small">Please confirm that the patient will be at the address for the slot.</p>
    <button class="btn green block" onclick="confirmAvail(${b.id})">Yes, we will be available</button>${b.status === 'UNREACHABLE' ? '<div class="note amber small mt">We could not reach you by phone. Confirm here or our team will call you.</div>' : ''}</div>`;
  if (['CONFIRMED', 'EN_ROUTE', 'ARRIVED'].includes(b.status) && r) h += `<div class="card hl"><div class="row"><div class="row start gap"><span class="mk av">${esc(initials(r.name))}</span>
      <div><b>${esc(r.name)}</b><div class="small muted">Trained collector · ★ ${r.rating} · ${esc(r.vehicle)} ${esc(r.vehicle_no || '')}</div><div class="small" id="bcode-live"></div></div></div></div>
    <div class="row mt codebox"><div class="small muted">Your 4-digit code<br><span class="tiny">Share only at the door</span></div><span class="big-code">${esc(b.verify_code)}</span></div>
    <div class="row gap mt">${S.cfg.demo || (S.cfg.integrations && S.cfg.integrations.calls) ? `<button class="btn ghost grow" onclick="maskedCall(${b.id},${jsArg(r.name)})">Call (masked)</button>` : b.dial_rider ? `<a class="btn ghost grow" href="tel:+91${esc(b.dial_rider)}">Call the collector</a>` : ''}<button class="btn ghost grow" onclick="const c=document.getElementById('bmsg');if(c){c.scrollIntoView({behavior:'smooth'});setTimeout(()=>c.focus(),300)}">Chat with the collector</button></div></div>`;
  if (['COLLECTED', 'TO_LAB'].includes(b.status)) h += `<div class="card"><h3>Sample collected</h3><p class="small">Box <b>${esc(b.box_id)}</b> with ${b.tubes} tube(s) is on its way to ${esc(b.lab.name)}. Lab deadline: ${esc(slaText(b))}.</p></div>`;
  if (b.status === 'DELIVERED') h += `<div class="card"><h3>Delivered to ${esc(b.lab.name)}</h3><p class="small muted">Your report will appear here as soon as the lab uploads it. We will also notify you.</p></div>`;
  if (b.status === 'REPORT_READY') h += `<div class="card hl"><h3>Report ready</h3><a class="btn green block" href="#/p/r/${b.id}">Open smart report</a><div class="row gap mt"><a class="btn ghost grow" href="${esc(b.report_url)}" target="_blank" rel="noopener">Lab report</a><button class="btn ghost grow" onclick="shareModal(${b.id})">Share with doctor</button></div></div>`;
  if (['DELIVERED', 'REPORT_READY'].includes(b.status)) h += b.rating ? `<div class="card small">You rated this visit ${'★'.repeat(b.rating)}${'☆'.repeat(5 - b.rating)}${b.feedback ? ' · “' + esc(b.feedback) + '”' : ''}</div>`
    : `<div class="card"><h3>How was your collector?</h3><div class="stars" id="stars" role="radiogroup" aria-label="Collector rating">${[1, 2, 3, 4, 5].map(i => `<button aria-label="${i} star" onclick="pickStar(${i})">★</button>`).join('')}</div>
      <h3 class="mt">And the lab${b.lab ? ', ' + esc(b.lab.name) : ''}?</h3><div class="stars" id="lstars" role="radiogroup" aria-label="Lab rating">${[1, 2, 3, 4, 5].map(i => `<button aria-label="${i} star" onclick="pickLabStar(${i})">★</button>`).join('')}</div>
      <input class="in mt" id="fb" placeholder="Anything we should know? (optional)"><button class="btn block mt" onclick="sendRating(${b.id})">Submit rating</button></div>`;
  if (canChange) h += `<div class="row gap mt"><button class="btn ghost grow" onclick="rescheduleModal(${b.id},'${esc(b.zone_id)}')">Reschedule</button><button class="btn ghost grow danger" onclick="cancelBooking(${b.id}, ${['paid', 'verifying'].includes(b.pay_status) ? 1 : 0})">Cancel booking</button></div>`;
  else if (['EN_ROUTE', 'ARRIVED'].includes(b.status)) h += `<button class="btn plain block danger mt" onclick="cancelBooking(${b.id}, ${['paid', 'verifying'].includes(b.pay_status) ? 1 : 0}, true)">Cancel booking</button>`;
  if (b.cancel_fee) h += `<div class="card small">Cancelled after the collector set out: visit charge ${rupee(b.cancel_fee)}${['paid', 'verifying'].includes(b.pay_status) ? ', kept from your payment' : ', payable to the collector'}.</div>`;
  return h;
}
let STAR = 0, LSTAR = 0;
function pickStar(i) { STAR = i; $$('#stars button').forEach((b, j) => b.classList.toggle('on', j < i)); }
function pickLabStar(i) { LSTAR = i; $$('#lstars button').forEach((b, j) => b.classList.toggle('on', j < i)); }
async function sendRating(id) { if (!STAR) return toast('Tap the stars to rate the collector', 'err'); await act(() => api('POST', `/api/bookings/${id}/rate`, { stars: STAR, lab_stars: LSTAR || null, feedback: $('#fb').value }), 'Thank you for the feedback'); STAR = LSTAR = 0; S.keys.bact = null; }
async function payLater(id, off) {
  if (!await confirmBox('Pay at sample collection?', `You pay the collector at the visit${off ? `; the ${rupee(off)} pay-now discount no longer applies` : ''}.`, 'Pay at collection', 'green')) return;
  if (await act(() => api('POST', `/api/bookings/${id}/pay-at-collection`), 'Booking confirmed')) S.keys.bact = null;
}
async function confirmAvail(id) { await act(() => api('POST', `/api/bookings/${id}/confirm-availability`), 'Thanks, availability confirmed'); S.keys.bact = null; }
async function cancelBooking(id, paid, atDoor) {
  const fee = atDoor ? (S.cfg.settings.door_cancel_fee || 0) : 0;
  const text = fee ? `The collector has already set out, so a visit charge of ${rupee(fee)} applies${paid ? ' and the rest is refunded' : ', payable to the collector'}.`
    : paid ? 'The slot is released and the full amount is refunded to the original payment method.' : 'The slot is released for someone else.';
  const reason = await promptBox('Cancel this booking?', 'Reason', { options: ['Plans changed', 'Booked by mistake', 'Found another time elsewhere', 'Doctor changed the tests', 'Other'], text, yes: fee ? `Cancel and pay ${rupee(fee)}` : 'Cancel booking', cls: 'red' });
  if (reason == null) return;
  if (await act(() => api('POST', `/api/bookings/${id}/cancel`, { reason }), 'Booking cancelled')) S.keys.bact = null;
}
async function rescheduleModal(id, zone, recollect) {
  const days = [...Array(5)].map((_, i) => { const d = new Date(S.cfg.today + 'T00:00:00+05:30'); d.setDate(d.getDate() + i); return d.toLocaleDateString('en-CA', TZ); });
  let date = days[0], slot = null;
  const box = modal(`<h3>${recollect ? 'Free re-collection' : 'Reschedule'}</h3><div id="rsd"></div>`, { nofocus: true });
  const draw = async () => {
    const sl = await api('GET', `/api/slots?date=${date}&zone=${encodeURIComponent(zone)}`).catch(() => []);
    $('#rsd', box).innerHTML = `<label class="f">Date</label><div>${days.map(d => `<span class="chip ${d === date ? 'on' : ''}" data-d="${d}">${fmtDate(d)}</span>`).join('')}</div>
      <label class="f">Slot</label><div>${sl.map(s => `<span class="chip ${slot === s.slot ? 'on' : ''} ${s.full || s.past ? 'off' : ''}" data-s="${s.full || s.past ? '' : s.slot}">${esc(s.slot)}<small>${s.past ? 'passed' : s.full ? 'full' : (s.capacity - s.booked) + ' left'}</small></span>`).join('')}</div>
      <div class="row mt"><button class="btn ghost" onclick="closeModal()">Close</button><button class="btn" id="rsave" ${slot ? '' : 'disabled'}>Save</button></div>`;
    $('#rsd', box).onclick = e => { const c = e.target.closest('.chip'); if (!c) return; if (c.dataset.d) { date = c.dataset.d; slot = null; draw(); } else if (c.dataset.s) { slot = c.dataset.s; draw(); } };
    const sv = $('#rsave', box); if (sv) sv.onclick = async () => { if (await act(() => api('POST', `/api/bookings/${id}/${recollect ? 'recollect' : 'reschedule'}`, { date, slot }), recollect ? 'Re-collection booked' : 'Rescheduled')) { closeModal(); S.keys.bact = null; } };
  };
  draw();
}
async function maskedCall(bid, name, target = 'main') {
  const r = await act(() => api('POST', '/api/calls/connect', { booking_id: bid, target }));
  if (!r) return;
  modal(`<div class="center"><div class="mk av big">☎</div>
    <h3>${r.live ? 'Connecting you to ' : 'Calling '}${esc(name)}…</h3><p class="small muted">${r.live ? 'Your phone will ring first. The call goes through a masked line: neither side sees the other’s number.' : 'Connected through a masked line. Neither side sees the other’s personal number.'}</p>
    ${r.live ? '' : '<div class="demo-help">Demo: no real call is placed.</div>'}<button class="btn red block mt" onclick="closeModal()">${r.live ? 'Close' : 'End call'}</button></div>`);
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
