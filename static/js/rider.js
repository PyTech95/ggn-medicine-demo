'use strict';
/* Rider app: territory collectors, logistics riders and van drivers */

function riderNav(on) {
  const a = (h, i, l, k) => `<a href="${h}" class="${k === on ? 'on' : ''}"><span class="i" aria-hidden="true">${i}</span>${l}</a>`;
  return `<nav class="m-nav">${a('#/r', '☰', 'Jobs', 'jobs')}${a('#/r/visits', '⌖', 'Visits', 'visits')}${a('#/r/earnings', '₹', 'Earnings', 'earn')}${a('#/r/help', '?', 'Help', 'help')}${APP || !(S.cfg && S.cfg.demo) ? '' : '<a href="#/"><span class="i">⇄</span>Demo</a>'}</nav>`;
}
const sosBtn = '<button class="sos" onclick="sos()">SOS</button>';
function jobLine(j) {
  if (j.type === 'home') return `${esc(j.patient_name)} · ${esc(j.sector)}`;
  if (j.type === 'transport') return `${esc(j.pickup_name)} → ${esc(j.lab ? j.lab.name : '')}`;
  return `${esc(j.pickup_name)} → ${esc(j.drop_name)}`;
}
async function riderHome() {
  $('#app').innerHTML = mobileShell('Rider app', S.user.name, '<div id="rbag"></div><div id="rh">Loading…</div>', { role: 'rider', right: sosBtn, nav: riderNav('jobs') });
  every(5000, riderBag);
  every(2000, async () => {
    const d = await api('GET', '/api/rider/home').catch(() => null);
    if (!d || !$('#rh')) return;
    const r = d.rider, t = d.territory, e = d.earnings;
    S.gpsWanted = r.gps_mode === 'device' || !d.demo;
    if (S.gpsWanted) startGps(); else stopGps();
    const onDuty = ['available', 'busy'].includes(r.status);
    const seg = ['available', 'break', 'offline'].map(s => `<button class="${(r.status === s || (s === 'available' && r.status === 'busy')) ? 'on' : ''}" onclick="setDuty('${s}')">${s === 'available' ? 'On duty' : s === 'break' ? 'Break' : 'Off duty'}</button>`).join('');
    const bl = $('.bell'); if (bl) { const x = $('b', bl); if (x) x.remove(); if (d.unread) bl.insertAdjacentHTML('beforeend', `<b>${d.unread}</b>`); }
    setHtml($('#rh'), `<div class="card rider-card"><div class="row"><div><b>${esc(r.name)}</b><div class="small">${esc(S.user.title)} · ${esc(r.vehicle)} ${esc(r.vehicle_no || '')}</div>
        <div class="small">${r.pay_type === 'freelancer' ? `₹${r.rate}/km + ₹${r.per_job}/job` : `Salary + ₹${r.rate}/km`}</div></div><span class="rate">★ ${r.rating}</span></div>
       <div class="seg mt" role="group" aria-label="Duty status">${seg}</div>${r.stale ? '<div class="small mt">⚠ No location update sent recently. Toggle duty to refresh.</div>' : ''}</div>
      ${t ? `<div class="card terr" style="--tc:${esc(t.color)}"><div class="row"><div><div class="tiny muted">Your territory</div><b>${esc(t.id)} · ${esc(t.name)}</b></div><span class="pill teal">${t.zones.length} zones</span></div>
        <div class="zchips">${t.zones.map(z => `<span>${esc(z.id)} ${esc(z.name.split(' · ')[0])}</span>`).join('')}</div>
        <div class="tiny muted mt">Jobs in your territory come to you first. When you are busy they go to ${t.neighbours.length ? 'the neighbouring territories ' + esc(t.neighbours.join(', ')) : 'nearby riders'}.</div></div>` : ''}
      <div class="stats3 mt"><div><span class="small muted">Jobs today</span><b>${e.jobs}</b></div><div><span class="small muted">Km today</span><b>${e.km}</b></div>
        <div><span class="small muted">Earned today</span><b>${rupee(e.today)}</b></div></div>
      ${e.cash_in_hand ? `<div class="note amber small mt">Cash with you: <b>${rupee(e.cash_in_hand)}</b>. Deposit it at the office or it is adjusted in your next payout.</div>` : ''}
      ${d.demo ? `<div class="gps small mt"><span>Location: <b>${r.gps_mode === 'device' ? 'phone GPS' : 'simulated (demo)'}</b></span><button class="btn sm plain" onclick="gpsMode('${r.gps_mode === 'device' ? 'sim' : 'device'}')">${r.gps_mode === 'device' ? 'Use simulation' : 'Use my phone GPS'}</button></div>` : ''}
      ${d.jobs.length ? `<button class="card bcard route-card" onclick="routeModal()"><div class="row"><div><b>Today’s route</b><div class="small muted">${d.jobs.length} stop${d.jobs.length > 1 ? 's' : ''} in visit order, shortest way between them</div></div><span class="pill teal">Open</span></div></button>` : ''}
      <div class="sec">New job offers</div>${d.offers.length ? d.offers.map(o => `<div class="card hl offer"><div class="row"><span class="pill ${o.type === 'home' ? 'green' : 'teal'}">${esc(typeLabel(o))}${o.vehicle === 'Van' ? ' · Van' : ''}</span>
          <span class="pill amber">Respond in <span class="count" id="oc${o.id}"></span></span></div>
          ${o.offer_tier === 1 && o.type === 'home' ? '<div class="tiny muted mt">From a neighbouring territory: its rider is busy.</div>' : ''}
          <div class="mt"><b>${jobLine(o)}</b> · ${o.offer_dist_km} km away</div>
          <div class="small muted">${o.type === 'home' ? esc(o.tests.length + ' test(s) · for ' + (o.lab ? o.lab.name : '')) : o.type === 'transport' ? esc(o.boxes + ' boxes') : esc((o.items || []).length + ' item(s) · ' + o.boxes + ' package(s)')}
            ${o.cold_chain ? ' · <b>cold chain</b>' : ''}${o.cod_amount ? ' · COD ' + rupee(o.cod_amount) : ''}${o.pay_method === 'cash' && o.type === 'home' ? ' · collect ' + rupee(o.amount) + ' cash' : ''}</div>
          <div class="small muted">${o.slot_date ? fmtDate(o.slot_date) : ''} ${esc(o.slot || '')}</div>
          <div class="row gap mt"><button class="btn ghost grow" onclick="offer(${o.id},'decline')">Decline</button><button class="btn green grow" onclick="offer(${o.id},'accept')">Accept</button></div></div>`).join('')
        : `<div class="card small muted">${onDuty ? 'Waiting for offers. New jobs in your territory appear here.' : 'You are not on duty, so no offers will arrive.'}</div>`}
      <div class="sec">My jobs</div>${d.jobs.length ? d.jobs.map(j => `<a class="card bcard" href="#/r/j/${j.id}"><div class="row"><b>${esc(j.code)}</b>${pill(j.status, j.type)}</div>
          <div class="small mt">${esc(typeLabel(j))} · ${jobLine(j)}</div>
          <div class="small muted">${j.slot_date ? fmtDate(j.slot_date) : ''} ${esc(j.slot || '')}${j.sla_left_min != null && ['COLLECTED', 'TO_LAB', 'OUT_FOR_DELIVERY'].includes(j.status) ? ' · deadline ' + slaText(j) : ''}</div></a>`).join('')
        : '<div class="card small muted">No active jobs.</div>'}
      ${d.done.length || (d.handed || []).length ? '<div class="sec">Completed today</div>' + d.done.map(j => `<div class="card small"><div class="row"><b>${esc(j.code)}</b>${pill(j.status, j.type)}</div><div class="muted">${jobLine(j)} · ${j.rider_km} km · ${rupee(j.rider_pay)}</div></div>`).join('')
        + (d.handed || []).map(c => `<div class="card small"><div class="row"><b>${esc(c.code)}</b><span class="pill teal">Handed over</span></div><div class="muted">${esc(c.note)} · your part: ${c.km} km · ${rupee(c.amount)}</div></div>`).join('') : ''}`);
    d.offers.forEach(o => { const c = $('#oc' + o.id); if (c) c.textContent = o.offer_left + 's'; });
  });
}
async function setDuty(s) { await act(() => api('POST', '/api/rider/duty', { status: s }), s === 'available' ? 'You are on duty' : s === 'break' ? 'On break' : 'Off duty'); }
async function gpsMode(m) {
  if (await act(() => api('POST', '/api/rider/gps-mode', { mode: m }), m === 'device' ? 'Using your phone GPS' : 'Using simulated movement')) {
    S.gpsWanted = m === 'device'; if (S.gpsWanted) startGps(); else stopGps();
  }
}
async function offer(id, a) { const r = await act(() => api('POST', `/api/rider/offers/${id}/${a}`), a === 'accept' ? 'Job accepted' : 'Offer declined'); if (r && a === 'accept') location.hash = '#/r/j/' + id; }
async function sos() {
  if (await confirmBox('Send SOS?', 'Your live location goes to the operations team immediately.', 'Send SOS')) await act(() => api('POST', '/api/rider/sos'), 'SOS sent to operations');
}

async function riderEarnings() {
  $('#app').innerHTML = mobileShell('Earnings', S.user.name, '<div id="re">Loading…</div>', { role: 'rider', right: sosBtn, nav: riderNav('earn') });
  const d = await api('GET', '/api/rider/home').catch(() => null);
  if (!d) return;
  const e = d.earnings, r = d.rider;
  $('#re').innerHTML = `<div class="stats3"><div><span class="small muted">Today</span><b>${rupee(e.today)}</b></div><div><span class="small muted">Not yet paid</span><b>${rupee(e.unpaid)}</b></div><div><span class="small muted">Cash with you</span><b>${rupee(e.cash_in_hand)}</b></div></div>
    <div class="card mt"><h3>How you are paid</h3><p class="small">${r.pay_type === 'freelancer' ? `₹${r.rate} for every km on a job, plus ₹${r.per_job} for every completed job.` : `Monthly salary, plus ₹${r.rate} per km for fuel.`} Payouts are made every week to your bank account. Cash you collect from patients or for COD is adjusted in the payout unless you deposit it first.</p>
      <div class="row small mt"><span class="muted">Unpaid jobs</span><b>${e.unpaid_jobs}</b></div>${e.handed_over ? `<div class="row small"><span class="muted">Visits you handed to another rider (paid to you)</span><b>${e.handed_over}</b></div>` : ''}<div class="row small"><span class="muted">Next payout (after cash adjustment)</span><b>${rupee(e.unpaid - e.cash_in_hand)}</b></div></div>
    <div class="sec">Payout history</div>${d.payouts.length ? d.payouts.map(p => `<div class="card small"><div class="row"><b>${fmtDay(p.paid_at)}</b><b>${rupee(p.net)}</b></div><div class="muted">${p.jobs} jobs · ${Math.round(p.km)} km · earned ${rupee(p.earned)}${p.cash_adjusted ? ' · cash adjusted ' + rupee(p.cash_adjusted) : ''} · ref ${esc(p.ref || '—')}</div></div>`).join('') : '<div class="card small muted">No payouts yet.</div>'}`;
}

async function riderJob(id) {
  $('#app').innerHTML = mobileShell('Job', '', `<div id="jh"></div><div id="jmap" class="map mt"></div><div id="jlive" class="small mt" aria-live="polite"></div>
    <div id="jstep" class="mt"></div><div id="jchatw"></div><div class="sec">Activity</div><div class="card log" id="jlog"></div>
    <a class="btn ghost block mt" href="#/r">All jobs</a>`, { role: 'rider', right: sosBtn, nav: riderNav('jobs') });
  mkMap('jmap');
  let gone = false;
  every(2500, async () => {
    if (gone) return;
    const b = await api('GET', '/api/bookings/' + id).catch(e => { gone = e.status === 403 || e.status === 404; return null; });
    if (gone && $('#jstep')) {
      // the job moved to another rider or went back for a new attempt while this screen was open: say so, do not freeze
      $('#jstep').innerHTML = '<div class="card"><h3>This job is no longer with you</h3><p class="small muted">It was moved to another rider or sent out again. Nothing more to do here.</p><a class="btn block" href="#/r">Back to jobs</a></div>';
      ['#jlive', '#jchatw'].forEach(s => { if ($(s)) $(s).innerHTML = ''; });
      return;
    }
    if (!b || !$('#jh')) return;
    S.job = b;
    $('.m-top .s').textContent = b.code;
    const home = b.type === 'home', dl = b.type === 'delivery';
    $('#jh').innerHTML = `<div class="card"><div class="row"><span class="pill ${home ? 'green' : 'teal'}">${esc(typeLabel(b))}</span>${pill(b.status, b.type)}</div>
      <h3 class="mt" style="font-size:17px">${esc(home ? b.patient_name : dl ? b.drop_name : b.pickup_name)}</h3>
      ${dl ? `<div class="small"><b>Pickup:</b> ${esc(b.pickup_name)}, ${esc(b.addr)}</div><div class="small"><b>Deliver to:</b> ${esc(b.drop_addr || '')}</div>
        <div class="small muted">${esc(itemsText(b))} · ${b.boxes} package(s)${b.invoice_no ? ' · invoice ' + esc(b.invoice_no) : ''}</div>`
      : `<div class="small">${esc(b.addr)}, ${esc(b.sector)}</div><div class="small muted">${home ? esc(testsText(b)) + ' · ' : esc(b.boxes + ' boxes · ')}for ${esc(b.lab ? b.lab.name : '')} · ${b.slot_date ? fmtDate(b.slot_date) : ''} ${esc(b.slot || '')}</div>`}
      ${home && b.pay_method === 'cash' ? `<div class="note amber small mt">Collect ${rupee(b.amount)} cash</div>` : ''}${dl && b.cod_amount ? `<div class="note amber small mt">Collect ${rupee(b.cod_amount)} cash on delivery</div>` : ''}
      ${b.cold_chain ? '<div class="note small mt">Cold chain: keep in the cold box at 2–8 °C.</div>' : ''}${b.notes ? `<div class="small mt">Note: ${esc(b.notes)}</div>` : ''}</div>`;
    const r = b.rider;
    const items = [{ lat: b.lat, lng: b.lng, color: '#15936B', label: home ? '⌂' : dl ? 'W' : 'C', pin: true, tip: home ? 'Patient address' : b.pickup_name }];
    if (dl) items.push({ lat: b.drop_lat, lng: b.drop_lng, color: '#C2410C', label: '⬇', pin: true, tip: b.drop_name });
    else if (b.lab) items.push({ lat: b.lab.lat, lng: b.lab.lng, color: '#C2410C', label: 'L', pin: true, tip: b.lab.name });
    if (r) items.push({ lat: r.lat, lng: r.lng, color: '#0E5E6F', label: '🏍', tip: 'You', z: 500 });
    const tgt = b.status === 'EN_ROUTE' || b.status === 'RETURNING' ? [b.lat, b.lng] : b.status === 'TO_LAB' ? [b.lab.lat, b.lab.lng] : b.status === 'OUT_FOR_DELIVERY' ? [b.drop_lat, b.drop_lng] : null;
    drawMap('jmap', items, r && tgt ? [[r.lat, r.lng], tgt] : null);
    const geof = S.cfg ? S.cfg.settings.geofence_m : 150;
    const live = $('#jlive');
    if (r && tgt && r.dist_km != null) {
      const m = Math.round(r.dist_km * 1000);
      const what = b.status === 'TO_LAB' ? b.lab.name : b.status === 'OUT_FOR_DELIVERY' ? b.drop_name : b.status === 'RETURNING' ? 'the warehouse' : home ? 'the patient' : 'pickup';
      live.innerHTML = b.flags.at_lab ? '<b>At the lab.</b> Show the OTP to lab staff.' : `<b>${m < 1000 ? m + ' m' : r.dist_km + ' km'}</b> to ${esc(what)} · about ${r.eta_min} min${S.cfg && S.cfg.demo ? ' · <span class="muted">fast-forward in demo</span>' : ''}`;
      const btn = $('#arrbtn'); if (btn) { btn.disabled = m > geof; btn.textContent = m > geof ? `${btn.dataset.l || 'Arrive'} (within ${geof} m)` : btn.dataset.ok || 'Mark arrived'; }
      // The map pin can be wrong and GPS can be weak indoors. The rider at the door must never be stuck: he can say
      // he is there; the distance goes in the job log and the team is told.
      S.jdist = m;
      setHtml($('#arrfar'), m > geof ? `<button class="btn plain block sm" onclick="arriveAnyway(${b.id})">I am at the place, but this is locked</button>` : '');
    } else live.innerHTML = '';
    const key = [b.status, b.flags.verified, b.flags.call_main, b.flags.office_call, b.flags.at_lab, b.photo, b.pod_photo, b.demo_code, b.demo_pod, !!b.dial].join('|');
    if (S.keys.jstep !== key) { S.keys.jstep = key; keepInputs($('#jstep'), riderStep(b)); }
    if (home && !['DELIVERED', 'REPORT_READY', 'CANCELLED'].includes(b.status)) {
      if (!$('#jchat')) $('#jchatw').innerHTML = `<div class="sec">Chat with patient</div><div class="card"><div class="chat" id="jchat"></div>
        <form class="row gap mt" onsubmit="event.preventDefault();sendMsg(${b.id},'jmsg')"><input class="in" id="jmsg" placeholder="Type a message" aria-label="Message"><button class="btn sm">Send</button></form></div>`;
      renderChat('jchat', b.messages);
    }
    $('#jlog').innerHTML = b.events.slice().reverse().map(e => `<div><span>${fmtTime(e.ts)}</span><span>${esc(e.text)}</span></div>`).join('');
  });
}
function navBtn(lat, lng) { return `<a class="btn ghost grow" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&destination=${lat},${lng}&travelmode=two-wheeler">Navigate</a>`; }
function riderStep(b) {
  const home = b.type === 'home', dl = b.type === 'delivery', st = b.status, f = b.flags;
  const release = ['ASSIGNED', 'CONFIRMING', 'CONFIRMED', 'UNREACHABLE'].includes(st) ? `<button class="btn plain block" onclick="releaseJob(${b.id})">I can’t do this job</button>` : '';
  // patient medicine orders: one order OTP; the shop enters it to hand over, then deliver to the patient
  if (dl && b.subtype === 'patient') {
    if (['ASSIGNED', 'EN_ROUTE', 'ARRIVED'].includes(st)) {
      return `<div class="card hl"><h3>1 · Collect from ${esc(b.pickup_name)}</h3><p class="small">${esc(b.addr || '')}</p>
        <div class="otp-box mt"><span>Order OTP</span><b>${esc(b.order_otp || '')}</b></div>
        <p class="small mt">Tell this OTP to the shop. They enter it in their app, hand you the medicines, and your delivery starts here by itself.</p>
        <div class="row gap mt">${navBtn(b.lat, b.lng)}${st === 'ASSIGNED' ? `<button class="btn ghost grow" onclick="jobAct(${b.id},{action:'start_trip'})">Share my location</button>` : ''}</div>
        <div class="tiny muted mt center">Waiting for the shop to confirm…</div>${release}</div>`;
    }
    if (['OUT_FOR_DELIVERY', 'AT_DROP'].includes(st)) {
      return `<div class="card hl"><h3>2 · Deliver to ${esc(b.drop_name)}</h3><p class="small">${esc(b.drop_addr || '')}</p>
        <div class="row gap mt">${navBtn(b.drop_lat, b.drop_lng)}</div>
        ${b.dial ? `<a class="btn ghost block mt" href="tel:+91${esc(b.dial.main)}">Call the customer</a>` : ''}
        <label class="f" for="podname">Received by</label><input class="in" id="podname" placeholder="Name of the person" value="${esc(b.drop_name || '')}">
        <label class="f" for="podph">Photo of the handover (optional)</label><input class="in" id="podph" type="file" accept="image/*" capture="environment">
        ${b.cod_amount ? `<label class="chk mt"><input type="checkbox" id="cod"><div>I collected <b>${rupee(b.cod_amount)}</b> cash or UPI</div></label>` : ''}
        <button class="btn green block mt" onclick="deliver(${b.id})">Delivered</button><button class="btn plain block" onclick="failDelivery(${b.id})">Could not deliver</button></div>`;
    }
  }
  if (home && ['ASSIGNED', 'CONFIRMING', 'UNREACHABLE'].includes(st)) {
    const masked = S.cfg && (S.cfg.demo || (S.cfg.integrations && S.cfg.integrations.calls));
    const done = '<ul class="steps"><li class="done"><span class="b">✓</span>App notification sent to the patient</li></ul>';
    const outcome = which => `<div class="row gap"><button class="btn green grow sm" onclick="jobAct(${b.id},{action:'${which}',result:'confirmed'})">Patient confirmed</button><button class="btn ghost grow sm" onclick="jobAct(${b.id},{action:'${which}',result:'no_answer'})">No answer</button></div>`;
    let how;
    if (masked) how = `<div class="col mt"><button class="btn ghost" onclick="callPatient(${b.id},'call_main')">Call main number (masked)</button>
      ${b.has_alt ? `<button class="btn ghost" ${f.call_main ? '' : 'disabled'} onclick="callPatient(${b.id},'call_alt')">Call alternate number (masked)</button>` : ''}</div>`;
    // masked calling is not connected: Admin may allow a direct call; the rider then records how the call went
    else if (b.dial) how = `<div class="col mt"><a class="btn ghost" href="tel:+91${esc(b.dial.main)}">Call the patient</a>${outcome('call_main')}
      ${b.dial.alt && f.call_main ? `<a class="btn ghost" href="tel:+91${esc(b.dial.alt)}">Call the alternate number</a>${outcome('call_alt')}` : ''}</div>`;
    else how = '<p class="small mt">Phone calls from the app are not connected yet. The patient can confirm in their app, and you can message them in the chat below.</p>';
    // what happens next: the office is calling, or the rider can ask the office, or he simply waits for the patient
    const ask = `<button class="btn ghost block mt" onclick="jobAct(${b.id},{action:'office_call'})">Ask the office to call the patient</button>`;
    const next = f.office_call ? '<div class="note small mt">The office has been asked to call the patient. You get a notice as soon as the visit is confirmed.</div>'
      : st === 'UNREACHABLE' ? `<div class="note amber small mt">Patient not reachable. You can try again, or ask the office to call.</div>${ask}`
      : masked || b.dial ? '<p class="tiny muted mt">You can start the trip once the patient has confirmed, in their app or on a call.</p>' : ask;
    return `<div class="card hl"><h3>1 · Confirm before you leave</h3>${done}${how}${next}${release}</div>`;
  }
  if ((home && st === 'CONFIRMED') || (!home && st === 'ASSIGNED')) {
    return `<div class="card hl"><h3>${home ? '2 · Patient confirmed' : '1 · Go to pickup'}</h3><p class="small">${home ? 'Head to the confirmed address.' : dl ? 'Collect the order from ' + esc(b.pickup_name) + '.' : 'Collect the packed boxes from ' + esc(b.pickup_name) + '.'}</p>
      <div class="row gap"><button class="btn green grow" onclick="jobAct(${b.id},{action:'start_trip'})">Start trip</button>${navBtn(b.lat, b.lng)}</div>${release}</div>`;
  }
  if (st === 'EN_ROUTE') {
    return `<div class="card hl"><h3>${home ? '3' : '2'} · On the way</h3><p class="small">“Arrived” unlocks near the ${home ? 'confirmed address' : 'pickup point'}.</p>
      <div class="row gap"><button class="btn green grow" id="arrbtn" disabled onclick="jobAct(${b.id},{action:'arrive'})">Arrive</button>${navBtn(b.lat, b.lng)}</div><div id="arrfar" data-a="arrive" data-w="${home ? 'the address' : esc(b.pickup_name || 'the pickup point')}"></div></div>`;
  }
  if (st === 'ARRIVED' && dl) {
    return `<div class="card hl"><h3>3 · Pick up the order</h3><p class="small">Check the packages against the invoice ${esc(b.invoice_no || '')}.</p>
      <label class="f" for="pkid">Package label (optional)</label><div class="row gap"><input class="in" id="pkid" placeholder="e.g. PK-2210" style="text-transform:uppercase"><button class="btn ghost nowrap" onclick="scanQR('pkid')">Scan</button></div>
      <label class="f" for="pkn">Packages picked up</label><input class="in" id="pkn" inputmode="numeric" value="${b.boxes || 1}">
      ${b.cold_chain ? '<label class="chk mt"><input type="checkbox" id="cold"><div>Cold box packed with ice packs (2–8 °C)</div></label>' : ''}
      <button class="btn green block mt" onclick="jobAct(${b.id},{action:'pickup',packages:parseInt($('#pkn').value)||0,package_id:$('#pkid').value,cold_ok:$('#cold')?$('#cold').checked:false})">Picked up · start delivery</button></div>`;
  }
  if (st === 'ARRIVED') {
    if (home && !f.verified) {
      return `<div class="card hl"><h3>4 · Verify at the door</h3><p class="small">Ask the patient for the 4-digit code shown in their app.</p>
        <input class="in big" id="vcode" inputmode="numeric" maxlength="4" placeholder="••••" aria-label="Patient code"><button class="btn green block mt" onclick="jobAct(${b.id},{action:'verify',code:$('#vcode').value})">Verify</button>
        ${b.demo_code ? `<div class="demo-help mt">Demo helper: the patient’s code is <b>${esc(b.demo_code)}</b></div>` : ''}</div>`;
    }
    return `<div class="card hl"><h3>${home ? '5 · Collect and seal' : '3 · Pick up boxes'}</h3>
      <label class="f" for="boxid">${home ? 'Box' : 'Shipment'} QR / ID</label><div class="row gap"><input class="in" id="boxid" placeholder="e.g. BX-2210" style="text-transform:uppercase"><button class="btn ghost nowrap" onclick="scanQR('boxid')">Scan QR</button></div>
      ${S.cfg && S.cfg.demo ? '<button class="btn plain sm" onclick="fillNextBox()">Use next demo box label</button>' : ''}
      <label class="f" for="tubes">${home ? 'Tube count' : 'Box count'}</label><input class="in" id="tubes" inputmode="numeric" value="${home ? ((b.tests || []).reduce((s, t) => s + (t.tubes || 1), 0) || 1) : (b.boxes || 1)}">
      ${home ? '<label class="f" for="tempc">Cool-box temperature (°C)</label><input class="in" id="tempc" inputmode="decimal" placeholder="Read the box thermometer, e.g. 6">' : ''}
      <label class="f" for="photo">Photo of the sealed ${home ? 'box' : 'boxes'}</label><input class="in" id="photo" type="file" accept="image/*" capture="environment">
      ${home && b.pay_method === 'cash' ? `<label class="chk mt"><input type="checkbox" id="cash"><div>I collected <b>${rupee(b.amount)}</b> cash</div></label>` : ''}
      <button class="btn green block mt" onclick="collect(${b.id})">${home ? 'Sample collected' : 'Boxes picked up'}</button></div>`;
  }
  if (st === 'COLLECTED') return `<div class="card hl"><h3>Head to the lab</h3><p class="small">Deliver to <b>${esc(b.lab.name)}</b>. Lab deadline: ${esc(slaText(b))}.</p>
      <div class="row gap"><button class="btn green grow" onclick="jobAct(${b.id},{action:'to_lab'})">Start to lab</button>${navBtn(b.lab.lat, b.lab.lng)}</div></div>`;
  if (st === 'TO_LAB') return `<div class="card hl center"><h3>Handover at ${esc(b.lab.name)}</h3><p class="small muted">Show this OTP to lab staff. They scan box ${esc(b.box_id)} and match the count (${b.tubes}).</p>
      <div class="big-code">${esc(b.handover_otp || '')}</div><p class="tiny muted">Lab deadline: ${esc(slaText(b))}</p>${navBtn(b.lab.lat, b.lab.lng)}</div>`;
  if (st === 'OUT_FOR_DELIVERY') return `<div class="card hl"><h3>4 · Out for delivery</h3><p class="small">To <b>${esc(b.drop_name)}</b>. Deadline: ${esc(slaText(b))}.</p>
      <div class="row gap"><button class="btn green grow" id="arrbtn" disabled onclick="jobAct(${b.id},{action:'arrive_drop'})">Arrive</button>${navBtn(b.drop_lat, b.drop_lng)}</div><div id="arrfar" data-a="arrive_drop" data-w="${esc(b.drop_name || 'the delivery address')}"></div>
      <button class="btn plain block" onclick="failDelivery(${b.id})">Could not deliver</button></div>`;
  if (st === 'AT_DROP') return `<div class="card hl"><h3>5 · Hand over</h3><p class="small">${b.subtype === 'return' ? 'Ask the warehouse staff for the OTP shown in their panel.' : 'Ask the receiver for the 4-digit OTP sent to their phone.'}</p>
      <label class="f" for="podotp">OTP</label><input class="in big" id="podotp" inputmode="numeric" maxlength="4" placeholder="••••">
      ${b.demo_pod ? `<div class="demo-help mt">Demo helper: the OTP is <b>${esc(b.demo_pod)}</b></div>` : ''}
      <label class="f" for="podname">Received by</label><input class="in" id="podname" placeholder="Name of the person">
      <label class="f" for="podph">Photo of the handover (optional)</label><input class="in" id="podph" type="file" accept="image/*" capture="environment">
      ${b.cod_amount ? `<label class="chk mt"><input type="checkbox" id="cod"><div>I collected <b>${rupee(b.cod_amount)}</b> cash on delivery</div></label>` : ''}
      <button class="btn green block mt" onclick="deliver(${b.id})">Delivered</button><button class="btn plain block" onclick="failDelivery(${b.id})">Could not deliver</button></div>`;
  const back = b.subtype === 'patient' ? 'the shop' : 'the warehouse';
  if (st === 'FAILED') return `<div class="card warn"><h3>Delivery not completed</h3><p class="small">${esc(b.fail_reason || '')}. Bring the parcel back to ${esc(b.pickup_name || back)} unless ${b.subtype === 'patient' ? 'the shop' : 'the distributor'} asks you to try again.</p>
      <button class="btn amber block" onclick="jobAct(${b.id},{action:'return_start'})">Start return to ${back}</button></div>`;
  if (st === 'RETURNING') return `<div class="card hl"><h3>Returning to ${back}</h3><p class="small">${esc(b.pickup_name)}</p>
      <div class="row gap"><button class="btn green grow" id="arrbtn" data-l="Returned" data-ok="Returned" disabled onclick="jobAct(${b.id},{action:'returned'})">Returned</button>${navBtn(b.lat, b.lng)}</div><div id="arrfar" data-a="returned" data-w="${esc(b.pickup_name || back)}"></div></div>`;
  if (['DELIVERED', 'REPORT_READY', 'RETURNED'].includes(st)) return `<div class="card"><h3>Done</h3><p class="small muted">${dl ? (st === 'RETURNED' ? 'Returned to the warehouse.' : 'Delivered with proof of delivery.') : 'Delivered and confirmed by the lab.'} ${b.rider_km ? `${b.rider_km} km · ${rupee(b.rider_pay)} earned.` : ''}</p><a class="btn block" href="#/r">Back to jobs</a></div>`;
  if (st === 'CANCELLED') return '<div class="card"><h3>Cancelled</h3><p class="small muted">This job was cancelled. Nothing more to do.</p><a class="btn block" href="#/r">Back to jobs</a></div>';
  if (st === 'SAMPLE_REJECTED') return '<div class="card"><h3>Closed by the lab</h3><p class="small muted">The lab could not test this sample. A free re-collection has been booked for the patient; it will come as a new job.</p><a class="btn block" href="#/r">Back to jobs</a></div>';
  if (st === 'OFFERED') return `<div class="card hl"><h3>This job is offered to you</h3><p class="small">${dl ? 'Delivery' : home ? 'Home collection' : 'Pickup'} · respond before the offer moves to the next rider.</p>
      <div class="row gap mt"><button class="btn ghost grow" onclick="offer(${b.id},'decline')">Decline</button><button class="btn green grow" onclick="offer(${b.id},'accept')">Accept</button></div></div>`;
  // any other state: never leave the rider on an empty card
  return `<div class="card"><h3>Nothing to do on this job right now</h3><p class="small muted">Status: ${esc(String(st || '').replace(/_/g, ' ').toLowerCase())}. If you are stuck, tap Help below or call the team.</p><a class="btn block" href="#/r">Back to jobs</a></div>`;
}
async function arriveAnyway(id) {
  const el = $('#arrfar'); if (!el) return;
  const m = S.jdist || 0, far = m < 1000 ? m + ' m' : (m / 1000).toFixed(1) + ' km';
  if (!await confirmBox('Are you at the place?', `Your phone shows you ${far} from ${el.dataset.w}. Continue only if you are really there. The team is told, so they can correct the map pin.`, 'Yes, I am here', 'green')) return;
  await jobAct(id, { action: el.dataset.a, override: true });
}
async function jobAct(id, body) { const r = await act(() => api('POST', `/api/jobs/${id}/action`, body)); if (r) S.keys.jstep = null; return r; }
async function releaseJob(id) {
  if (!await confirmBox('Hand this job back?', 'It goes to the next rider straight away. Use this only if you really cannot do it.', 'Hand back')) return;
  if (await jobAct(id, { action: 'release' })) { toast('Job handed back'); location.hash = '#/r'; }
}
async function failDelivery(id) {
  const reason = await promptBox('Could not deliver', 'Reason', { options: ['Shop closed', 'Receiver not available', 'Refused to accept', 'Wrong address', 'COD not ready', 'Asked to deliver later'], yes: 'Record failed attempt', cls: 'amber' });
  if (reason) await jobAct(id, { action: 'fail', reason });
}
async function deliver(id) {
  const ph = $('#podph');
  if (ph && ph.files && ph.files[0]) {
    const fd = new FormData(); fd.append('file', ph.files[0]); fd.append('kind', 'pod');
    if (!await act(() => api('POST', `/api/jobs/${id}/photo`, undefined, fd))) return;
  }
  const r = await jobAct(id, { action: 'deliver', otp: $('#podotp') ? $('#podotp').value : '', receiver: $('#podname').value, cod_collected: $('#cod') ? $('#cod').checked : false });
  if (r) toast('Delivered. Well done!');
}
async function callPatient(id, which) {
  const r = await act(() => api('POST', '/api/calls/connect', { booking_id: id, target: which === 'call_alt' ? 'alt' : 'main' }));
  if (!r) return;
  modal(`<div class="center"><div class="mk av big">☎</div>
    <h3>Calling the ${which === 'call_main' ? 'main' : 'alternate'} number…</h3><p class="small muted">Masked call; numbers stay private.${r.live ? ' Your phone rings first.' : ' Demo: pick the result.'}</p>
    <div class="col mt"><button class="btn green" id="cy">Patient confirmed availability</button><button class="btn ghost" id="cn">No answer</button></div></div>`);
  $('#cy').onclick = async () => { closeModal(); await jobAct(id, { action: which, result: 'confirmed' }); };
  $('#cn').onclick = async () => { closeModal(); await jobAct(id, { action: which, result: 'no_answer' }); };
}
async function fillNextBox() { const l = await api('GET', '/api/labels?n=1').catch(() => []); if (l[0]) $('#boxid').value = l[0]; }
async function collect(id) {
  const ph = $('#photo');
  if (ph && ph.files && ph.files[0]) {
    const fd = new FormData(); fd.append('file', ph.files[0]); fd.append('kind', 'box');
    if (!await act(() => api('POST', `/api/jobs/${id}/photo`, undefined, fd))) return;
  }
  const c = $('#cash');
  const t = $('#tempc');
  const r = await jobAct(id, { action: 'collect', box_id: $('#boxid').value, tubes: parseInt($('#tubes').value) || 0, cash_collected: c ? c.checked : false, temp_c: t ? t.value : '' });
  if (r) toast('Collected. Lab deadline timer started.');
}
function scanQR(targetId) {
  if (!window.Html5Qrcode) return toast('QR scanner not available. Type the ID instead.', 'err');
  modal(`<h3>Scan QR</h3><div id="qrv"></div><p class="small muted mt">Point the camera at the label.</p><button class="btn ghost block" onclick="closeModal()">Close</button>`, { nofocus: true });
  try {
    S.qr = new Html5Qrcode('qrv');
    S.qr.start({ facingMode: 'environment' }, { fps: 10, qrbox: 220 }, txt => { const i = document.getElementById(targetId); if (i) i.value = txt.trim(); toast('Scanned ' + txt); closeModal(); }, () => {})
      .catch(() => { toast('Camera not available. Type the ID instead.', 'err'); closeModal(); });
  } catch (e) { toast('Camera not available. Type the ID instead.', 'err'); closeModal(); }
}

async function riderHelp() {
  $('#app').innerHTML = mobileShell('Help', 'Payouts, jobs, app problems', '<div id="rh">Loading…</div>', { nav: riderNav('help'), role: 'rider' });
  helpDesk('#rh', { head: '<div class="card warn"><b>Emergency on a job?</b><p class="small">Use the SOS button on the Jobs screen. Operations is alerted at once with your location.</p></div>' });
}

async function routeModal() {
  const d = await act(() => api('GET', '/api/rider/route')); if (!d) return;
  const K = { visit: ['Home visit', 'green'], lab: ['Lab handover', 'amber'], pickup: ['Pickup', 'teal'], drop: ['Delivery', 'teal'] };
  modal(`<div class="row"><h3>Today’s route</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <p class="small muted">${d.stops.length} stop${d.stops.length === 1 ? '' : 's'} · about ${d.total_km} km and ${d.minutes} min of riding. Samples and parcels on board go first, then visits by slot, nearest next.</p>
    <ol class="route">${d.stops.map((s, i) => `<li><a href="#/r/j/${s.id}" onclick="closeModal()"><span class="n">${i + 1}</span><div class="grow"><div class="row"><b>${esc(s.name || '')}</b><span class="pill ${K[s.kind][1]}">${K[s.kind][0]}</span></div>
      <div class="tiny muted">${esc(s.code)} · ${esc(s.when || '')} · ${esc(s.detail || '')}</div><div class="tiny">${s.km >= 0.1 ? s.km + ' km from the ' + (i ? 'previous stop' : 'where you are') : 'You are here'}</div></div></a></li>`).join('') || '<li class="muted">No stops left today.</li>'}</ol>
    ${d.maps_url ? `<a class="btn green block mt" href="${esc(d.maps_url)}" target="_blank" rel="noopener">Open the whole route in Google Maps</a>` : ''}`, { nofocus: true });
}
