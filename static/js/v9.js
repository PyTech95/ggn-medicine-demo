'use strict';
/* v9 (19 Dec 2026): field visits. Riders: start the day with a selfie, find or add a place, ride there, check in,
   front photo, voice note or text, contact person, outcome. Admin: a person's day on the map with route, stops,
   visits, km, moving and idle time; assign visits and rechecks. */

routes.unshift([/^#\/r\/visits$/, () => riderVisits(), 'rider'], [/^#\/r\/visits\/new$/, () => visitFind(), 'rider'],
  [/^#\/r\/v\/(\d+)$/, id => riderVisitPage(id), 'rider']);

const fmtMin = m => m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m || 0} min`;
const dayLabel = d => new Date(d + 'T12:00:00+05:30').toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' });
const hereNow = () => new Promise(res => {
  if (!navigator.geolocation) return res(S.loc && S.loc.lat ? S.loc : null);
  navigator.geolocation.getCurrentPosition(p => res({ lat: p.coords.latitude, lng: p.coords.longitude, acc: p.coords.accuracy }),
    () => res(S.loc && S.loc.lat ? S.loc : null), { enableHighAccuracy: true, timeout: 12000, maximumAge: 20000 });
});
const VST = { planned: ['To do', 'grey'], on_way: ['On the way', 'teal'], checked_in: ['At the place', 'amber'], done: ['Done', 'green'], cancelled: ['Removed', 'grey'] };
const vPill = s => `<span class="pill ${(VST[s] || ['', 'grey'])[1]}">${esc((VST[s] || [s])[0])}</span>`;

/* ------------------------------------------------------------ rider: Visits tab */
async function riderVisits() {
  $('#app').innerHTML = mobileShell('Visits', 'Labs, clinics and shops', '<div id="rv">Loading…</div>', { role: 'rider', nav: riderNav('visits') });
  const d = await api('GET', '/api/rider/field').catch(e => { toast(e.message, 'err'); return null; });
  if (!d || !$('#rv')) return;
  S.rv = d;
  const st = d.stats, day = st.day;
  if (day && !day.end_ts) appLock(10);   // on duty: the phone asks for the rider's face or fingerprint after 10 minutes
  const open = d.visits.filter(v => !['done', 'cancelled'].includes(v.status)), done = d.visits.filter(v => v.status === 'done');
  const card = v => `<a class="card bcard visit" href="#/r/v/${v.id}"><div class="row"><div class="grow"><b>${esc(v.place ? v.place.name : 'Place')}</b>
      <div class="tiny muted">${esc(v.place ? v.place.kind_label + ' · ' + (v.place.sector || '') : '')}${v.kind === 'verification' ? ' · <b>Check visit</b>' : ''}${v.assigned_by ? ' · Assigned' : ''}</div></div>${vPill(v.status)}</div>
      ${v.status === 'done' ? `<div class="tiny muted mt">${esc(v.contact_name || '')}${v.outcome_label ? ' · ' + esc(v.outcome_label) : ''}${v.verify_label ? ' · ' + esc(v.verify_label) : ''}</div>` : ''}</a>`;
  $('#rv').innerHTML = `
    ${day ? `<div class="card day-card"><div class="row"><div class="grow"><b>Day started ${fmtTime(day.start_ts)}</b><div class="tiny muted">${day.end_ts ? 'Ended ' + fmtTime(day.end_ts) : 'On duty'}</div></div>${day.end_ts ? '' : '<button class="btn sm ghost" onclick="endDay()">End day</button>'}</div>
      <div class="stat-row mt"><div><b>${st.km}</b><span>km</span></div><div><b>${st.visits_done}/${st.visits_planned}</b><span>visits</span></div><div><b>${st.jobs}</b><span>jobs</span></div><div><b>${fmtMin(st.moving_min)}</b><span>moving</span></div></div></div>`
    : `<div class="card hl"><h3>Start your day</h3><p class="small">Take a selfie to mark attendance. Your route is shared with the team while you are on duty.</p><button class="btn green block" onclick="startDay()">Start my day</button></div>`}
    <div class="row gap mt"><a class="btn grow" href="#/r/visits/new">+ New visit</a>${d.route_url ? `<a class="btn ghost grow" href="${esc(d.route_url)}" target="_blank" rel="noopener">Route for all</a>` : ''}</div>
    <div class="sec">Today ${open.length ? `· ${open.length} to do` : ''}</div>${open.map(card).join('') || '<div class="card small muted">No visits waiting. Tap New visit, or Admin will assign some.</div>'}
    ${done.length ? `<div class="sec">Done today</div>${done.map(card).join('')}` : ''}
    ${d.history.length > 1 ? `<div class="sec">Last days</div><div class="card"><table class="mini">${d.history.filter(h => h.day !== d.day).map(h => `<tr><td>${esc(dayLabel(h.day))}</td><td class="r">${h.done || 0} of ${h.n} visits</td></tr>`).join('')}</table></div>` : ''}
    <p class="tiny muted center mt">A place visited by anyone in the last ${d.revisit_days} days shows who went and when, and is not visited again until then.</p>`;
}
function startDay() {
  modal(`<h3>Start my day</h3><p class="small">Take a selfie with the front camera. It marks your attendance for today.</p>
    <label class="btn block big-btn" for="sfy">Take selfie</label><input class="hide" id="sfy" type="file" accept="image/*" capture="user">
    <div id="sfp" class="mt center"></div>
    <div class="sheet-foot"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn green grow" id="sfgo" disabled>Start</button></div>`, { nofocus: true });
  $('#sfy').onchange = () => {
    const f = $('#sfy').files[0]; if (!f) return;
    $('#sfp').innerHTML = `<img src="${URL.createObjectURL(f)}" alt="Your selfie" style="max-width:160px;border-radius:14px">`;
    $('#sfgo').disabled = false;
  };
  $('#sfgo').onclick = async () => {
    $('#sfgo').disabled = true; $('#sfgo').textContent = 'Starting…';
    const at = await hereNow();
    const fd = new FormData(); fd.append('selfie', $('#sfy').files[0]);
    if (at) { fd.append('lat', at.lat); fd.append('lng', at.lng); }
    if (await act(() => api('POST', '/api/rider/day/start', undefined, fd), 'Have a good day!')) {
      closeModal(); S.gpsWanted = true; startGps(); appLock(10); riderVisits();
    } else { $('#sfgo').disabled = false; $('#sfgo').textContent = 'Start'; }
  };
}
async function endDay() {
  if (!await confirmBox('End your day?', 'Your attendance and route for today are saved.', 'End day')) return;
  const at = await hereNow();
  if (await act(() => api('POST', '/api/rider/day/end', at || {}), 'Day ended. See you tomorrow.')) { appLock(0); riderVisits(); }
}
// the phone's own lock (face or fingerprint) after some minutes away: only in app builds that have it
function appLock(minutes) { try { if (window.SwansetuNative && window.SwansetuNative.setLock) window.SwansetuNative.setLock(minutes); } catch (e) { /* older app builds have no lock */ } }
(function activityPings() {   // touches inside the page keep the work lock from closing while the rider uses the app
  let last = 0;
  const ping = () => { const t = Date.now(); if (t - last < 30000) return; last = t; try { if (window.SwansetuNative && window.SwansetuNative.active) window.SwansetuNative.active(); } catch (e) { /* ignore */ } };
  ['touchstart', 'keydown', 'pointerdown'].forEach(k => document.addEventListener(k, ping, { passive: true }));
})();

/* ------------------------------------------------------------ find or add a place */
async function visitFind() {
  $('#app').innerHTML = mobileShell('New visit', 'Find the place', `<div class="card"><label class="f" for="vfq">Name, sector or area</label>
      <input class="in" id="vfq" placeholder="e.g. Modern Sector 45" autocomplete="off"></div><div id="vfr" class="mt"></div>
      <button class="btn ghost block mt" onclick="placeAdd()">+ Add a new place</button><a class="btn plain block" href="#/r/visits">Back</a>`,
    { role: 'rider', nav: riderNav('visits') });
  S.here = await hereNow();
  const run = async () => {
    const t = $('#vfq') ? $('#vfq').value.trim() : '';
    const qs = new URLSearchParams({ text: t }); if (S.here) { qs.set('lat', S.here.lat); qs.set('lng', S.here.lng); }
    const d = await api('GET', '/api/places?' + qs).catch(() => null);
    if (!d || !$('#vfr')) return;
    S.places = d;
    $('#vfr').innerHTML = d.places.map(p => `<div class="card place ${p.blocked || p.taken_today ? 'off' : ''}"><div class="row"><div class="grow"><b>${esc(p.name)}</b>
        <div class="tiny muted">${esc(p.kind_label)} · ${esc(p.sector || p.address || '')}${p.km != null ? ` · ${p.km} km` : ''}</div></div>
        ${p.blocked || p.taken_today ? '' : `<button class="btn sm" onclick="visitStart(${p.id})">Visit</button>`}</div>
        ${p.last_visit ? `<div class="tiny ${p.blocked ? 'warn-t' : 'muted'} mt">Visited on ${fmtDay(p.last_visit.on)} by ${esc(p.last_visit.by)}${p.last_visit.outcome ? ' · ' + esc(p.last_visit.outcome) : ''}${p.blocked ? ` · next visit after ${d.revisit_days} days` : ''}</div>` : ''}
        ${p.taken_today ? `<div class="tiny warn-t mt">${esc(p.taken_today)} is visiting it today</div>` : ''}</div>`).join('')
      || `<div class="card small muted">No place found${t ? ` for “${esc(t)}”` : ''}. Add it as a new place.</div>`;
  };
  let tm; $('#vfq').addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(run, 250); });
  $('#vfq').focus(); run();
}
async function visitStart(placeId) {
  const v = await act(() => api('POST', '/api/rider/visits', { place_id: placeId }));
  if (v) location.hash = '#/r/v/' + v.id;
}
function placeAdd() {
  const K = (S.places && S.places.kinds) || { lab: 'Lab', diagnostic: 'Diagnostic centre', clinic: 'Clinic', hospital: 'Hospital', shop: 'Medical shop', other: 'Other' };
  modal(`<h3>Add a new place</h3><p class="small muted">Add it while you are at the place: its location is taken from your phone.</p>
    <label class="f" for="pan">Name</label><input class="in" id="pan" maxlength="80" placeholder="e.g. Modern Diagnostics">
    <label class="f" for="pak">Type</label><select class="in" id="pak">${Object.entries(K).map(([k, l]) => `<option value="${k}">${esc(l)}</option>`).join('')}</select>
    <label class="f" for="paa">Address</label><input class="in" id="paa" placeholder="Shop number, market, sector">
    <div class="row gap"><div class="grow"><label class="f" for="pac">Contact person</label><input class="in" id="pac"></div><div class="grow"><label class="f" for="pap">Mobile</label><input class="in" id="pap" inputmode="numeric" maxlength="10"></div></div>
    <div id="paloc" class="tiny muted mt">Getting your location…</div>
    <div class="sheet-foot"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn grow" id="pago">Add and start the visit</button></div>`);
  hereNow().then(at => { S.here = at || S.here; const el = $('#paloc'); if (el) el.textContent = S.here ? `Location: ${S.here.lat.toFixed(5)}, ${S.here.lng.toFixed(5)}${S.here.acc ? ` (±${Math.round(S.here.acc)} m)` : ''}` : 'Location is off: turn on GPS to add a place.'; });
  $('#pago').onclick = async () => {
    if (!S.here) return toast('Turn on location to add the place', 'err');
    const p = await act(() => api('POST', '/api/places', { name: $('#pan').value, kind: $('#pak').value, address: $('#paa').value, contact_name: $('#pac').value, phone: $('#pap').value, lat: S.here.lat, lng: S.here.lng }));
    if (!p) return;
    closeModal();
    if (p.blocked || p.taken_today) { toast(p.blocked ? `Already visited on ${fmtDay(p.last_visit.on)} by ${p.last_visit.by}` : `${p.taken_today} is visiting it today`, 'err'); return visitFind(); }
    visitStart(p.id);
  };
}

/* ------------------------------------------------------------ one visit: ride, check in, photos, what was said */
async function riderVisitPage(id) {
  $('#app').innerHTML = mobileShell('Visit', '', '<div id="vp">Loading…</div>', { role: 'rider', nav: riderNav('visits') });
  const v = await api('GET', '/api/rider/visits/' + id).catch(e => { toast(e.message, 'err'); return null; });
  if (!v || !$('#vp')) return;
  S.visit = v;
  const p = v.place || {}, done = v.status === 'done', here = !!v.checkin_at;
  const nav = p.lat != null ? `https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lng}&travelmode=two-wheeler` : '';
  const front = v.photos.filter(x => x.kind === 'front'), more = v.photos.filter(x => x.kind !== 'front');
  const outs = Object.entries(v.kind === 'verification' ? v.verify : v.outcomes);
  $('.m-top .s').textContent = p.name || '';
  $('#vp').innerHTML = `<div class="card"><div class="row"><div class="grow"><h3 style="margin:0">${esc(p.name || '')}</h3><div class="small muted">${esc(p.kind_label || '')} · ${esc(p.address || p.sector || '')}</div></div>${vPill(v.status)}</div>
      ${p.contact_name || p.phone ? `<div class="small mt">${esc(p.contact_name || '')}${p.phone ? ' · ' + esc(p.phone) : ''}</div>` : ''}
      ${p.last_visit ? `<div class="tiny muted mt">Last visit ${fmtDay(p.last_visit.on)} by ${esc(p.last_visit.by)}${p.last_visit.outcome ? ' · ' + esc(p.last_visit.outcome) : ''}</div>` : ''}
      ${v.verifies ? `<div class="note small mt"><b>Check this visit:</b> ${esc(v.verifies.by)} on ${fmtDay(v.verifies.on)} met ${esc(v.verifies.contact_name || '')}${v.verifies.contact_phone ? ' (' + esc(v.verifies.contact_phone) + ')' : ''}. ${esc(v.verifies.outcome || '')}${v.verifies.notes ? `<div class="tiny mt">“${esc(v.verifies.notes)}”</div>` : ''}</div>` : ''}</div>
    ${done ? '' : `<div class="card hl"><h3>${here ? '2 · At the place' : '1 · Go there'}</h3>
      ${here ? `<p class="small">Checked in ${fmtTime(v.checkin_at)}${v.dist_m != null ? ` · ${v.dist_m} m from the saved location` : ''}.</p>` : `<p class="small">Check in when you reach; it works within ${v.geofence_m} m of the place.</p>
      <div class="row gap">${nav ? `<a class="btn ghost grow" href="${nav}" target="_blank" rel="noopener" onclick="api('POST','/api/rider/visits/${v.id}/start').catch(()=>{})">Start ride</a>` : ''}<button class="btn green grow" onclick="visitCheckin(${v.id})">I have reached</button></div>`}</div>`}
    ${here || done ? `<div class="card"><h3>Photos</h3>
      <div class="thumbs">${v.photos.map(x => x.url ? `<a href="${esc(x.url)}" target="_blank" rel="noopener"><img src="${esc(x.url)}" alt="${x.kind === 'front' ? 'Front of the place' : 'Photo'}"></a>` : '<span class="thumb-ph">Sample photo</span>').join('')}</div>
      ${done ? '' : `<div class="row gap mt"><label class="btn ${front.length ? 'ghost' : ''} grow">${front.length ? 'Retake front' : 'Front photo'}<input class="hide" type="file" accept="image/*" capture="environment" onchange="visitPhoto(${v.id}, this, 'front')"></label>
        <label class="btn ghost grow">More photos<input class="hide" type="file" accept="image/*" capture="environment" onchange="visitPhoto(${v.id}, this, 'other')"></label></div>
        <label class="chk mt"><input type="checkbox" id="vnp" ${v.photo_note ? 'checked' : ''}><div>Photo not allowed here</div></label>
        <p class="tiny muted mt">Front of the place, then anything useful: letterhead, visiting card, rate list.</p>`}</div>
      <div class="card"><h3>What was discussed</h3>
        ${v.voice_url ? `<audio controls src="${esc(v.voice_url)}" style="width:100%"></audio>` : v.voice === 'sample' ? '<div class="tiny muted">Sample voice note</div>' : ''}
        ${done ? `<p class="small">${esc(v.notes || '')}</p><div class="small"><b>${esc(v.contact_name)}</b>${v.contact_phone ? ' · ' + esc(v.contact_phone) : ''}</div><div class="small mt">${esc(v.outcome_label || v.verify_label || '')}${v.follow_up ? ' · follow up ' + esc(v.follow_up) : ''}</div>`
        : `<div class="row gap">${typeof canRecord === 'function' && canRecord() ? `<button class="btn ghost grow" id="vrec" onclick="voiceRec(${v.id})">${v.voice_url ? 'Record again' : 'Record voice note'}</button>` : ''}<label class="btn ghost grow">Voice file<input class="hide" type="file" accept="audio/*" capture onchange="voiceFile(${v.id}, this)"></label></div>
        <label class="f" for="vnt">Notes</label><textarea class="in" id="vnt" rows="3" placeholder="Who you met, what they said, what they need">${esc(v.notes || '')}</textarea>
        <div class="row gap"><div class="grow"><label class="f" for="vcn">Contact person *</label><input class="in" id="vcn" value="${esc(v.contact_name || p.contact_name || '')}"></div><div class="grow"><label class="f" for="vcp">Mobile</label><input class="in" id="vcp" inputmode="numeric" maxlength="10" value="${esc(v.contact_phone || p.phone || '')}"></div></div>
        <label class="f" for="vout">${v.kind === 'verification' ? 'What did you find? *' : 'How did it go? *'}</label><select class="in" id="vout"><option value="">Choose</option>${outs.map(([k, l]) => `<option value="${k}">${esc(l)}</option>`).join('')}</select>
        ${v.kind === 'verification' ? '' : '<label class="f" for="vfu">Follow-up date (optional)</label><input class="in" id="vfu" type="date">'}
        <button class="btn green block mt" onclick="visitSubmit(${v.id})">Submit visit</button>`}</div>` : ''}
    ${!done && !v.assigned_by ? `<button class="btn plain block" onclick="visitCancel(${v.id})">Remove this visit</button>` : ''}
    <a class="btn ghost block mt" href="#/r/visits">All visits</a>`;
}
async function visitCheckin(id) {
  const at = await hereNow();
  if (!at) return toast('Turn on location to check in', 'err');
  if (await act(() => api('POST', `/api/rider/visits/${id}/checkin`, at), 'Checked in')) riderVisitPage(id);
}
async function visitPhoto(id, input, kind) {
  const f = input.files[0]; if (!f) return;
  const fd = new FormData(); fd.append('file', f); fd.append('kind', kind);
  if (await act(() => api('POST', `/api/rider/visits/${id}/photo`, undefined, fd), kind === 'front' ? 'Front photo saved' : 'Photo saved')) keepDraft(id);
}
function keepDraft(id) {   // keep what was typed while the page reloads with the new photo or voice note
  const keep = { n: $('#vnt') && $('#vnt').value, c: $('#vcn') && $('#vcn').value, p: $('#vcp') && $('#vcp').value, o: $('#vout') && $('#vout').value };
  riderVisitPage(id).then(() => { if ($('#vnt') && keep.n) $('#vnt').value = keep.n; if ($('#vcn') && keep.c) $('#vcn').value = keep.c; if ($('#vcp') && keep.p) $('#vcp').value = keep.p; if ($('#vout') && keep.o) $('#vout').value = keep.o; });
}
async function voiceFile(id, input) {
  const f = input.files[0]; if (!f) return;
  const fd = new FormData(); fd.append('file', f);
  if (await act(() => api('POST', `/api/rider/visits/${id}/voice`, undefined, fd), 'Voice note saved')) keepDraft(id);
}
async function voiceRec(id) {
  const b = $('#vrec');
  if (S.rec) { S.rec.stop(); return; }
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch (e) { return toast(micError(e), 'err'); }
  const type = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg'].find(t => window.MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(t)) || '';
  const rec = S.rec = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
  const parts = []; const t0 = Date.now();
  rec.ondataavailable = e => { if (e.data.size) parts.push(e.data); };
  rec.onstop = async () => {
    stream.getTracks().forEach(t => t.stop()); clearInterval(S.recT); S.rec = null;
    const blob = new Blob(parts, { type: rec.mimeType || 'audio/webm' });
    const ext = (rec.mimeType || '').includes('mp4') ? 'm4a' : (rec.mimeType || '').includes('ogg') ? 'ogg' : 'webm';
    const fd = new FormData(); fd.append('file', blob, `voice.${ext}`);
    if (await act(() => api('POST', `/api/rider/visits/${id}/voice`, undefined, fd), 'Voice note saved')) keepDraft(id);
  };
  rec.start();
  b.classList.add('red');
  S.recT = setInterval(() => { const s = Math.round((Date.now() - t0) / 1000); if ($('#vrec')) $('#vrec').textContent = `Stop · ${s}s`; if (s >= 180) rec.stop(); }, 500);
}
async function visitSubmit(id) {
  const body = { notes: $('#vnt').value, contact_name: $('#vcn').value, contact_phone: $('#vcp').value, follow_up: $('#vfu') ? $('#vfu').value : '', photo_not_allowed: !!($('#vnp') && $('#vnp').checked) };
  body[S.visit.kind === 'verification' ? 'verify_result' : 'outcome'] = $('#vout').value;
  if (await act(() => api('POST', `/api/rider/visits/${id}/done`, body), 'Visit submitted')) location.hash = '#/r/visits';
}
async function visitCancel(id) {
  if (!await confirmBox('Remove this visit?', 'It will not count for today.', 'Remove')) return;
  if (await act(() => api('POST', `/api/rider/visits/${id}/cancel`), 'Removed')) location.hash = '#/r/visits';
}

/* ------------------------------------------------------------ Admin: field visits */
async function adminField() {
  S.fd = S.fd || { day: S.cfg && S.cfg.today ? S.cfg.today : new Date().toISOString().slice(0, 10), rid: null };
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Field visits</h1><div class="muted">Each person's day: route, stops, visits with photos and notes, km and time.</div></div>
    <div class="row gap"><input class="in" type="date" id="fdd" value="${esc(S.fd.day)}" style="width:170px" aria-label="Day"><button class="btn ghost" onclick="assignVisits()">Assign visits</button><button class="btn ghost" onclick="fieldPlaces()">Places</button></div></div>
    <div class="field-grid"><div class="panel"><div class="ph">People</div><div id="fdl" class="pb small muted">Loading…</div></div>
    <div><div class="panel"><div id="fdmap" class="map tall"></div></div><div id="fdx" class="mt"></div></div></div>`;
  $('#fdd').onchange = () => { S.fd.day = $('#fdd').value; S.fd.rid = null; adminField(); };
  mkMap('fdmap');
  const d = await api('GET', '/api/admin/field?day=' + S.fd.day).catch(e => { toast(e.message, 'err'); return null; });
  if (!d || !$('#fdl')) return;
  S.fdl = d;
  const act_ = d.riders.filter(r => r.stats), idle = d.riders.filter(r => !r.stats);
  $('#fdl').classList.remove('small', 'muted');
  $('#fdl').innerHTML = act_.map(r => `<button type="button" class="fperson ${S.fd.rid === r.id ? 'on' : ''}" onclick="fieldPerson(${r.id})"><b>${esc(r.name)}</b>
      <span>${r.stats.km} km · ${r.stats.visits_done}/${r.stats.visits_planned} visits · ${r.stats.jobs} jobs</span><span>moving ${fmtMin(r.stats.moving_min)} · stopped ${fmtMin(r.stats.idle_min)}${r.stats.day ? ' · in ' + fmtTime(r.stats.day.start_ts) : ''}</span></button>`).join('')
    + (idle.length ? `<div class="tiny muted mt">No activity: ${idle.map(r => esc(r.name)).join(', ')}</div>` : '')
    || '<div class="small muted">Nobody was out on this day.</div>';
  if (!S.fd.rid && act_.length) fieldPerson(act_[0].id); else if (S.fd.rid) fieldPerson(S.fd.rid);
}
async function fieldPerson(rid) {
  S.fd.rid = rid;
  $$('.fperson').forEach(b => b.classList.toggle('on', b.getAttribute('onclick') === `fieldPerson(${rid})`));
  const d = await api('GET', `/api/admin/field/${rid}?day=${S.fd.day}`).catch(e => { toast(e.message, 'err'); return null; });
  if (!d) return;
  S.fdp = d;
  const m = S.maps.fdmap, g = S.layers.fdmap;
  if (m && g) {
    g.clearLayers();
    const all = [];
    if (d.trail.length > 1) { const ll = d.trail.map(p => [p[0], p[1]]); L.polyline(ll, { color: '#0E5E6F', weight: 4, opacity: .8 }).addTo(g); all.push(...ll);
      L.marker(ll[0], { icon: dotIcon('#15936B', 'S') }).bindTooltip('Start ' + fmtTime(d.trail[0][2])).addTo(g);
      L.marker(ll[ll.length - 1], { icon: dotIcon('#0F3562', 'E') }).bindTooltip('Last point ' + fmtTime(d.trail[d.trail.length - 1][2])).addTo(g); }
    d.stats.stops.forEach(s => { L.circleMarker([s.lat, s.lng], { radius: 9, color: '#B7791F', weight: 2, fillOpacity: .35 }).bindTooltip(`Stopped ${s.minutes} min · ${fmtTime(s.from)}–${fmtTime(s.to)}`).addTo(g); all.push([s.lat, s.lng]); });
    d.visits.forEach((v, i) => { if (!v.place || v.place.lat == null) return;
      const col = v.status === 'done' ? (v.kind === 'verification' ? '#7C3AED' : '#15936B') : '#C2410C';
      L.marker([v.place.lat, v.place.lng], { icon: pinIcon(col, String(i + 1)), zIndexOffset: 500 }).on('click', () => fieldVisit(v.id)).bindTooltip(v.place.name).addTo(g); all.push([v.place.lat, v.place.lng]); });
    d.jobs.forEach(j => { const la = j.drop_lat || j.lat, ln = j.drop_lng || j.lng; if (la != null) { L.marker([la, ln], { icon: dotIcon('#0E5E6F', 'J') }).bindTooltip(`${j.code} · ${j.drop_name || j.patient_name || ''}`).addTo(g); all.push([la, ln]); } });
    if (all.length) m.fitBounds(all, { padding: [30, 30], maxZoom: 16 });
  }
  const st = d.stats, day = st.day;
  $('#fdx').innerHTML = `<div class="kpis"><div class="kpi"><div class="l">Distance</div><div class="v">${st.km} km</div></div><div class="kpi"><div class="l">Moving</div><div class="v">${fmtMin(st.moving_min)}</div></div>
      <div class="kpi"><div class="l">Stopped</div><div class="v">${fmtMin(st.idle_min)}</div><div class="tiny muted">${st.stops.length} stops of 10+ min</div></div><div class="kpi good"><div class="l">Visits</div><div class="v">${st.visits_done}/${st.visits_planned}</div></div><div class="kpi"><div class="l">Jobs</div><div class="v">${st.jobs}</div></div></div>
    <div class="panel mt"><div class="ph">${esc(d.rider.name)} · ${esc(dayLabel(d.day))}${day ? ` · started ${fmtTime(day.start_ts)}${day.end_ts ? ', ended ' + fmtTime(day.end_ts) : ''}` : ' · day not started in the app'}
      ${d.route_url ? `<a class="btn sm ghost" style="margin-left:auto" href="${esc(d.route_url)}" target="_blank" rel="noopener">Ride this route</a>` : ''}<button class="btn sm ghost" onclick="verifyDay(${d.rider.id})">Assign a check</button></div>
      ${day && day.selfie_url ? `<div class="pb"><a href="${esc(day.selfie_url)}" target="_blank" rel="noopener"><img class="selfie" src="${esc(day.selfie_url)}" alt="Start-of-day selfie"></a></div>` : ''}
      <div class="scroll-x"><table class="tbl"><thead><tr><th>#</th><th>Place</th><th>Time</th><th>Met</th><th>Result</th><th></th></tr></thead><tbody>
      ${d.visits.map((v, i) => `<tr><td>${i + 1}</td><td><b>${esc(v.place ? v.place.name : '')}</b><div class="tiny muted">${esc(v.place ? v.place.kind_label + ' · ' + (v.place.sector || '') : '')}${v.kind === 'verification' ? ' · check visit' : ''}</div></td>
        <td class="small nowrap">${v.checkin_at ? fmtTime(v.checkin_at) : '—'}${v.done_at ? '–' + fmtTime(v.done_at) : ''}${v.dist_m != null ? `<div class="tiny muted">${v.dist_m} m from pin</div>` : ''}</td>
        <td class="small">${esc(v.contact_name || '')}${v.contact_phone ? `<div class="tiny muted">${esc(v.contact_phone)}</div>` : ''}</td><td>${v.status === 'done' ? esc(v.outcome_label || v.verify_label) : vPill(v.status)}</td>
        <td class="nowrap"><button class="btn sm ghost" onclick="fieldVisit(${v.id})">Open</button>${v.status !== 'done' ? ` <button class="btn sm plain" onclick="fieldRemove(${v.id})">Remove</button>` : ''}</td></tr>`).join('') || '<tr><td colspan="6" class="muted">No visits on this day.</td></tr>'}</tbody></table></div></div>`;
}
function fieldVisit(id) {
  const v = (S.fdp.visits || []).find(x => x.id === id); if (!v) return;
  const p = v.place || {};
  modal(`<div class="row"><h3>${esc(p.name || '')}</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <div class="small muted">${esc(p.kind_label || '')} · ${esc(p.address || p.sector || '')}</div>
    <div class="small mt">${esc(v.rider_name)} · ${v.checkin_at ? 'checked in ' + fmtDT(v.checkin_at) : 'not checked in'}${v.dist_m != null ? ` · ${v.dist_m} m from the saved pin` : ''}${v.done_at ? ' · submitted ' + fmtTime(v.done_at) : ''}</div>
    ${v.photos.length ? `<div class="thumbs mt">${v.photos.map(x => x.url ? `<a href="${esc(x.url)}" target="_blank" rel="noopener"><img src="${esc(x.url)}" alt="${x.kind === 'front' ? 'Front' : 'Photo'}"></a>` : '<span class="thumb-ph">Sample photo</span>').join('')}</div>` : ''}
    ${v.voice_url ? `<audio controls src="${esc(v.voice_url)}" style="width:100%" class="mt"></audio>` : ''}
    ${v.notes ? `<p class="mt">${esc(v.notes)}</p>` : ''}
    <div class="small"><b>${esc(v.contact_name || '')}</b>${v.contact_phone ? ` · <a href="tel:${esc(v.contact_phone)}">${esc(v.contact_phone)}</a>` : ''}</div>
    <div class="small mt">${esc(v.outcome_label || v.verify_label || '')}${v.follow_up ? ' · follow up ' + esc(v.follow_up) : ''}</div>
    ${v.verifies ? `<div class="note small mt">Checks the visit by ${esc(v.verifies.by)} on ${fmtDay(v.verifies.on)} (met ${esc(v.verifies.contact_name || '')}).</div>` : ''}
    ${p.lat != null ? `<a class="btn ghost block mt" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lng}">Directions to the place</a>` : ''}`, { wide: true });
}
async function fieldRemove(id) { if (await confirmBox('Remove this visit?', 'It comes off the person’s list.', 'Remove') && await act(() => api('POST', `/api/admin/visits/${id}/cancel`), 'Removed')) fieldPerson(S.fd.rid); }
function personOptions(sel) { return (S.fdl ? S.fdl.riders : []).map(r => `<option value="${r.id}" ${r.id === sel ? 'selected' : ''}>${esc(r.name)}</option>`).join(''); }
async function assignVisits() {
  const pl = await api('GET', '/api/admin/places').catch(() => ({ places: [] }));
  S.fpl = pl.places;
  modal(`<h3>Assign visits</h3><div class="row gap"><div class="grow"><label class="f" for="avr">Person</label><select class="in" id="avr">${personOptions(S.fd.rid)}</select></div>
      <div><label class="f" for="avd">Day</label><input class="in" type="date" id="avd" value="${esc(S.fd.day)}"></div></div>
    <label class="f" for="avq">Places (tick in the order to visit)</label><input class="in" id="avq" placeholder="Search name or sector">
    <div id="avl" class="pick-list"></div>
    <div class="sheet-foot"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn grow" id="avgo">Assign</button></div>`, { wide: true });
  const picked = [];
  const draw = () => {
    const t = ($('#avq').value || '').toLowerCase();
    $('#avl').innerHTML = S.fpl.filter(p => !t || (p.name + ' ' + p.sector).toLowerCase().includes(t)).slice(0, 80).map(p => `<label class="chk ${picked.includes(p.id) ? 'on' : ''}"><input type="checkbox" value="${p.id}" ${picked.includes(p.id) ? 'checked' : ''}>
      <div><b>${esc(p.name)}</b>${picked.includes(p.id) ? ` <span class="pill teal">${picked.indexOf(p.id) + 1}</span>` : ''}<div class="tiny muted">${esc(p.kind_label)} · ${esc(p.sector || '')}${p.last_visit ? ` · last ${fmtDay(p.last_visit.on)} by ${esc(p.last_visit.by)}` : ''}</div></div></label>`).join('') || '<div class="small muted">No places. Riders add places when they visit; you can add them from Places.</div>';
  };
  $('#avq').oninput = draw; draw();
  $('#avl').addEventListener('change', e => { const id = +e.target.value; const i = picked.indexOf(id); if (e.target.checked && i < 0) picked.push(id); if (!e.target.checked && i >= 0) picked.splice(i, 1); draw(); });
  $('#avgo').onclick = async () => {
    const r = await act(() => api('POST', '/api/admin/field/assign', { rider_id: +$('#avr').value, day: $('#avd').value, place_ids: picked }));
    if (r) { toast(`${r.made} visit${r.made > 1 ? 's' : ''} assigned`); closeModal(); S.fd.day = $('#avd') ? $('#avd').value : S.fd.day; adminField(); }
  };
}
function verifyDay(rid) {
  const who = (S.fdl.riders.find(r => r.id === rid) || {}).name || '';
  modal(`<h3>Check ${esc(who)}'s visits</h3><p class="small muted">Every submitted visit of ${esc(dayLabel(S.fd.day))} goes to the checker in the same order, with the route, the person met and what was said.</p>
    <div class="row gap"><div class="grow"><label class="f" for="vfr">Checker</label><select class="in" id="vfr">${(S.fdl ? S.fdl.riders : []).filter(r => r.id !== rid).map(r => `<option value="${r.id}">${esc(r.name)}</option>`).join('')}</select></div>
    <div><label class="f" for="vfd">On</label><input class="in" type="date" id="vfd" value="${esc(S.cfg && S.cfg.today ? S.cfg.today : S.fd.day)}"></div></div>
    <div class="sheet-foot"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn grow" id="vfgo">Assign the check</button></div>`);
  $('#vfgo').onclick = async () => {
    const r = await act(() => api('POST', '/api/admin/field/assign', { rider_id: +$('#vfr').value, day: $('#vfd').value, verify_rider_id: rid, verify_day: S.fd.day }));
    if (r) { toast(`${r.made} check visit${r.made > 1 ? 's' : ''} assigned`); closeModal(); }
  };
}
async function fieldPlaces() {
  const d = await act(() => api('GET', '/api/admin/places')); if (!d) return;
  modal(`<div class="row"><h3>Places</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <div class="scroll-x"><table class="tbl"><thead><tr><th>Place</th><th>Type</th><th>Last visit</th><th>Visits</th></tr></thead><tbody>
    ${d.places.map(p => `<tr><td><b>${esc(p.name)}</b><div class="tiny muted">${esc(p.sector || p.address || '')}${p.contact_name ? ' · ' + esc(p.contact_name) : ''}${p.phone ? ' · ' + esc(p.phone) : ''}</div></td><td class="small">${esc(p.kind_label)}</td>
      <td class="small">${p.last_visit ? `${fmtDay(p.last_visit.on)} · ${esc(p.last_visit.by)}${p.last_visit.outcome ? '<div class="tiny muted">' + esc(p.last_visit.outcome) + '</div>' : ''}` : '—'}</td><td>${p.visits}</td></tr>`).join('') || '<tr><td colspan="4" class="muted">No places yet.</td></tr>'}</tbody></table></div>`, { wide: true });
}

// the work lock belongs to the person on duty: logging out switches it off on this phone
(function () { const out = window.logout; if (typeof out === 'function') window.logout = function () { appLock(0); return out.apply(this, arguments); }; })();
