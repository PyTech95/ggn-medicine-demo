'use strict';
/* v10 (19 Dec 2026, for Monday): Visits tab → "+" → one screen at the place → Submit. Photo optional ("Photo not
   allowed here"). The rider keeps his own list; Admin gets every visit in a list with a download, a month report per
   person and the day map. */

routes.unshift([/^#\/r\/visits\/new(?:\/(\d+))?$/, id => newVisit(id), 'rider'], [/^#\/r\/visits\/mine$/, () => myVisits(), 'rider']);

const QV_KINDS = { clinic: 'Clinic', lab: 'Lab', diagnostic: 'Diagnostic centre', hospital: 'Hospital', shop: 'Medical shop', other: 'Other' };
const QV_OUT = { wants_join: 'Wants to join', interested: 'Interested', follow_up: 'Follow up', signed_up: 'Joined', partner: 'Already a partner', not_interested: 'Not interested', closed: 'Closed / not found' };
const monthOf = d => (d || (S.cfg && S.cfg.today) || new Date().toISOString().slice(0, 10)).slice(0, 7);
const monthLabel = m => new Date(m + '-15T12:00:00+05:30').toLocaleDateString('en-IN', { month: 'long', year: 'numeric' });
const shiftMonth = (m, n) => { const d = new Date(m + '-15T12:00:00Z'); d.setUTCMonth(d.getUTCMonth() + n); return d.toISOString().slice(0, 7); };
// app builds before Android 3.2 / iPhone 1.1 have no microphone permission (on iPhone asking would close the app)
const canRecord = () => !!window.MediaRecorder && !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia) && !(/SwansetuApp/.test(navigator.userAgent) && !/calls\/1/.test(navigator.userAgent));
const recHint = () => /SwansetuApp/.test(navigator.userAgent) && !/calls\/1/.test(navigator.userAgent) ? '<div class="tiny muted">To record here, update the app. You can write notes instead.</div>' : '';
const mapsAt = (la, ln) => `https://www.google.com/maps?q=${(+la).toFixed(6)},${(+ln).toFixed(6)}`;

/* ------------------------------------------------------------ rider: the Visits tab */
riderVisits = async function () {
  $('#app').innerHTML = mobileShell('Visits', 'Labs, clinics and shops', '<div id="rv">Loading…</div>', { role: 'rider', nav: riderNav('visits') });
  const d = await api('GET', '/api/rider/field').catch(e => { toast(e.message, 'err'); return null; });
  if (!d || !$('#rv')) return;
  S.rv = d;
  if (S.afterDay) { const go = S.afterDay; S.afterDay = null; if (d.stats.day) return go(); }   // right after the selfie
  const st = d.stats, day = st.day;
  if (day && !day.end_ts) { appLock(10); S.gpsWanted = true; startGps(); }
  const open = d.visits.filter(v => !['done', 'cancelled'].includes(v.status)), done = d.visits.filter(v => v.status === 'done');
  const todo = (v, i) => `<a class="card bcard visit" href="${v.kind === 'verification' ? '#/r/v/' + v.id : '#/r/visits/new/' + v.place_id}"><div class="row"><span class="vnum">${i + 1}</span><div class="grow"><b>${esc(v.place ? v.place.name : 'Place')}</b>
      <div class="tiny muted">${esc(v.place ? v.place.kind_label + (v.place.sector ? ' · ' + v.place.sector : '') : '')}${v.kind === 'verification' ? ' · <b>Check visit</b>' : ' · Assigned'}</div></div><span class="pill amber">To visit</span></div></a>`;
  const sent = v => `<a class="card bcard visit" href="#/r/v/${v.id}"><div class="row"><div class="grow"><b>${esc(v.place ? v.place.name : 'Place')}</b>
      <div class="tiny muted">${fmtTime(v.done_at)} · ${esc(v.contact_name || '')}${v.outcome_label || v.verify_label ? ' · ' + esc(v.outcome_label || v.verify_label) : ''}</div></div><span class="pill green">Sent</span></div></a>`;
  $('#rv').innerHTML = `
    ${day ? `<div class="card day-card"><div class="row"><div class="grow"><b>On duty since ${fmtTime(day.start_ts)}</b><div class="tiny muted">${day.end_ts ? 'Day ended ' + fmtTime(day.end_ts) : 'Keep the app open while you ride: your route is saved'}</div></div>${day.end_ts ? '' : '<button class="btn sm ghost" onclick="endDay()">End day</button>'}</div>
      <div class="stat-row mt"><div><b>${st.visits_done}</b><span>visits</span></div><div><b>${st.jobs}</b><span>jobs</span></div><div><b>${st.km}</b><span>km</span></div><div><b>${fmtMin(st.moving_min)}</b><span>moving</span></div></div></div>`
    : `<div class="card hl"><h3>Start your day</h3><p class="small">A selfie marks your attendance. Then tap + at every place you visit.</p><button class="btn green block" onclick="startDay()">Start my day</button></div>`}
    <button class="btn block big-btn qv-new" onclick="plusVisit()">+ New visit</button>
    ${open.length ? `<div class="sec">To visit today · ${open.length} · in route order</div>${d.route_url ? `<a class="btn ghost block mb" href="${esc(d.route_url)}" target="_blank" rel="noopener">Route in Google Maps (1 → ${open.length})</a>` : ''}${open.map(todo).join('')}` : ''}
    <div class="sec">Sent today · ${done.length}</div>${done.map(sent).join('') || '<div class="card small muted">No visits yet today. At the place, tap + and fill in one screen.</div>'}
    <a class="btn ghost block mt" href="#/r/visits/mine">My visits (all days)</a>
    <p class="tiny muted center mt">A place visited by anyone in the last ${d.revisit_days} days shows who went and when, and is not visited again until then.</p>
    <div class="fab-wrap"><button class="fab" onclick="plusVisit()" aria-label="New visit">+</button></div>`;
};
function plusVisit(placeId) {
  const go = () => { location.hash = '#/r/visits/new' + (placeId ? '/' + placeId : ''); };
  if (S.rv && S.rv.stats && S.rv.stats.day) return go();
  S.afterDay = go;   // the day starts with the selfie, then the visit form opens
  startDay();
}

/* ------------------------------------------------------------ one screen at the place */
async function newVisit(placeId) {
  if (!S.rv || !S.rv.stats || !S.rv.stats.day) { const d = await api('GET', '/api/rider/field').catch(() => null); if (d) S.rv = d; }
  if (S.rv && S.rv.stats && !S.rv.stats.day) { S.afterDay = () => { location.hash = '#/r/visits/new' + (placeId ? '/' + placeId : ''); newVisit(placeId); }; location.hash = '#/r/visits'; return startDay(); }
  S.qv = { photos: [], voice: null, place: null, at: null, out: '' };
  const kinds = Object.entries(QV_KINDS).map(([k, l]) => `<button type="button" class="chip ${k === 'clinic' ? 'on' : ''}" data-k="${k}">${esc(l)}</button>`).join('');
  const outs = Object.entries(QV_OUT).map(([k, l]) => `<button type="button" class="chip" data-o="${k}">${esc(l)}</button>`).join('');
  $('#app').innerHTML = mobileShell('New visit', 'Fill in at the place', `<form id="qvf" onsubmit="event.preventDefault();sendVisit()">
    <div class="card"><label class="f" for="qn">Name of the place *</label><input class="in" id="qn" placeholder="e.g. Modern Diagnostics" autocomplete="off" maxlength="80">
      <div id="qsug" class="qsug"></div><div id="qpick"></div>
      <div id="qnewf"><label class="f">Type</label><div class="wrapchips" id="qk">${kinds}</div>
      <label class="f" for="qa">Address or sector</label><input class="in" id="qa" placeholder="Shop number, market, sector" maxlength="200"></div>
      <div id="qloc" class="qloc tiny muted mt">Getting your location…</div></div>
    <div class="card" id="qph"><h3>Photos</h3><div class="thumbs" id="qth"></div>
      <div class="qph-btns mt"><label class="btn">Front of the place<input class="hide" type="file" accept="image/*" capture="environment" onchange="addVisitPhoto(this,'front')"></label>
      <label class="btn ghost">Photo of the meeting<input class="hide" type="file" accept="image/*" capture="environment" onchange="addVisitPhoto(this,'meeting')"></label>
      <label class="btn ghost">More: card, letterhead<input class="hide" type="file" accept="image/*" capture="environment" onchange="addVisitPhoto(this,'other')"></label></div>
      <label class="chk mt"><input type="checkbox" id="qnp"><div>Photo not allowed here</div></label></div>
    <div class="card"><h3>Who you met</h3><div class="row gap"><div class="grow"><label class="f" for="qc">Name *</label><input class="in" id="qc" maxlength="60" autocomplete="off"></div>
      <div class="grow"><label class="f" for="qp">Mobile *</label><input class="in" id="qp" inputmode="tel" maxlength="13" autocomplete="off"></div></div></div>
    <div class="card"><h3>What was discussed</h3>
      <div id="qvoice">${canRecord() ? '<button type="button" class="btn ghost block" id="qrec" onclick="qvRecord()">Record voice note</button>' : recHint()}
      <label class="btn ghost block mt">Add a voice file<input class="hide" type="file" accept="audio/*" capture onchange="qvVoiceFile(this)"></label></div>
      <label class="f" for="qt">Notes</label><textarea class="in" id="qt" rows="3" placeholder="What they said, what they need, rates asked" maxlength="2000"></textarea></div>
    <div class="card"><h3>How did it go? *</h3><div class="wrapchips" id="qo">${outs}</div>
      <div id="qfu" class="hide"><label class="f" for="qfd">Follow-up date</label><input class="in" id="qfd" type="date"></div></div>
    <button class="btn green block big-btn" id="qgo" type="submit">Submit visit</button>
    <a class="btn plain block" href="#/r/visits">Cancel</a></form>`, { role: 'rider', nav: riderNav('visits') });
  $('#qk').onclick = e => { const b = e.target.closest('[data-k]'); if (!b) return; $$('#qk .chip').forEach(c => c.classList.toggle('on', c === b)); };
  $('#qo').onclick = e => { const b = e.target.closest('[data-o]'); if (!b) return; S.qv.out = b.dataset.o; $$('#qo .chip').forEach(c => c.classList.toggle('on', c === b)); $('#qfu').classList.toggle('hide', !['follow_up', 'interested', 'wants_join'].includes(S.qv.out)); };
  let tm; $('#qn').addEventListener('input', () => { if (S.qv.place && $('#qn').value.trim() !== S.qv.place.name) qvUnpick(); clearTimeout(tm); tm = setTimeout(qvSuggest, 250); });
  qvLocate();
  if (placeId) {
    const d = await api('GET', '/api/places?text=').catch(() => null);
    const p = d && d.places.find(x => x.id === +placeId);
    if (p) qvPick(p, true);
  }
}
async function qvLocate() {
  const el = $('#qloc'); if (el) el.innerHTML = 'Getting your location…';
  const at = await hereNow();
  if (!$('#qloc')) return;
  S.qv.at = at;
  if (!at) { $('#qloc').innerHTML = '<span class="warn-t">Location is off. Turn on GPS, then</span> <button type="button" class="btn sm ghost" onclick="qvLocate()">Try again</button>'; return; }
  const rough = at.acc && at.acc > 100;
  $('#qloc').innerHTML = `<span class="${rough ? 'warn-t' : ''}">Location saved${at.acc ? ` (±${Math.round(at.acc)} m)` : ''}${rough ? '. It is rough: step outside and refresh.' : ''}</span>
    <a href="${mapsAt(at.lat, at.lng)}" target="_blank" rel="noopener">Map</a> · <button type="button" class="linkbtn" onclick="qvLocate()">Refresh</button>`;
  if (!$('#qn').value.trim() && !S.qv.place) qvSuggest();
}
async function qvSuggest() {
  const t = ($('#qn') ? $('#qn').value : '').trim();
  const qs = new URLSearchParams({ text: t }); if (S.qv.at) { qs.set('lat', S.qv.at.lat); qs.set('lng', S.qv.at.lng); }
  const d = await api('GET', '/api/places?' + qs).catch(() => null);
  if (!d || !$('#qsug') || S.qv.place) return;
  const list = d.places.filter(p => t || (p.km != null && p.km <= 0.5)).slice(0, 5);
  S.qv.sug = list;
  $('#qsug').innerHTML = list.length ? `<div class="tiny muted">${t ? 'Saved places' : 'Saved places near you'}: tap if it is one of these</div>` + list.map((p, i) => {
    const off = p.blocked || p.taken_today;
    return `<button type="button" class="qsug-i ${off ? 'off' : ''}" ${off ? 'disabled' : ''} onclick="qvPick(S.qv.sug[${i}])"><b>${esc(p.name)}</b><span>${esc(p.kind_label)}${p.sector ? ' · ' + esc(p.sector) : ''}${p.km != null ? ' · ' + p.km + ' km' : ''}</span>
      ${p.last_visit ? `<span class="${p.blocked ? 'warn-t' : ''}">Visited on ${fmtDay(p.last_visit.on)} by ${esc(p.last_visit.by)}${p.blocked ? ` · next visit after ${d.revisit_days} days` : ''}</span>` : ''}${p.taken_today ? `<span class="warn-t">${esc(p.taken_today)} is visiting it today</span>` : ''}</button>`;
  }).join('') : '';
}
function qvPick(p, assigned) {
  if (!p) return;
  if ((p.blocked || p.taken_today) && !assigned) return toast(p.blocked ? `Visited on ${fmtDay(p.last_visit.on)} by ${p.last_visit.by}` : `${p.taken_today} is visiting it today`, 'err');
  S.qv.place = p;
  $('#qn').value = p.name; $('#qsug').innerHTML = '';
  $('#qnewf').classList.add('hide');
  $('#qpick').innerHTML = `<div class="note small mt"><b>Saved place</b> · ${esc(p.kind_label)}${p.sector ? ' · ' + esc(p.sector) : ''}${p.last_visit ? `<div class="tiny">Last visit ${fmtDay(p.last_visit.on)} by ${esc(p.last_visit.by)}${p.last_visit.outcome ? ' · ' + esc(p.last_visit.outcome) : ''}</div>` : ''}
    ${assigned ? '' : '<button type="button" class="linkbtn" onclick="qvUnpick(true)">Not this place</button>'}</div>`;
  if (!$('#qc').value && p.contact_name) $('#qc').value = p.contact_name;
  if (!$('#qp').value && p.phone) $('#qp').value = p.phone;
}
function qvUnpick(clear) {
  S.qv.place = null; $('#qpick').innerHTML = ''; $('#qnewf').classList.remove('hide');
  if (clear) { $('#qn').value = ''; $('#qn').focus(); qvSuggest(); }
}
// photos are made smaller on the phone (long side 1600 px) so they go quickly on mobile data
function shrinkPhoto(file) {
  return new Promise(res => {
    if (!window.createImageBitmap || !/^image\//.test(file.type)) return res(file);
    createImageBitmap(file).then(img => {
      const k = Math.min(1, 1600 / Math.max(img.width, img.height));
      const c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k);
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      c.toBlob(b => res(b && b.size < file.size ? b : file), 'image/jpeg', 0.82);
    }).catch(() => res(file));
  });
}
const PH_KIND = { front: 'Front', meeting: 'Meeting', other: 'More' };
async function addVisitPhoto(input, kind) {
  const f = input.files[0]; input.value = '';
  if (!f) return;
  if (S.qv.photos.length >= 8) return toast('Up to 8 photos per visit', 'err');
  const b = await shrinkPhoto(f);
  S.qv.photos.push({ b, kind });
  S.qv.photos.sort((x, y) => ['front', 'meeting', 'other'].indexOf(x.kind) - ['front', 'meeting', 'other'].indexOf(y.kind));
  $('#qnp').checked = false;
  qvThumbs();
}
function qvThumbs() {
  $('#qth').innerHTML = S.qv.photos.map((p, i) => `<div class="qth"><img src="${URL.createObjectURL(p.b)}" alt="${PH_KIND[p.kind]} photo"><span>${PH_KIND[p.kind]}</span><button type="button" aria-label="Remove photo" onclick="S.qv.photos.splice(${i},1);qvThumbs()">×</button></div>`).join('');
}
async function qvRecord() {
  const b = $('#qrec');
  if (S.rec) { S.rec.stop(); return; }
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch (e) { return toast(micError(e), 'err'); }
  const type = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/ogg'].find(t => MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(t)) || '';
  const rec = S.rec = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
  const parts = [], t0 = Date.now();
  rec.ondataavailable = e => { if (e.data.size) parts.push(e.data); };
  rec.onstop = () => {
    stream.getTracks().forEach(t => t.stop()); clearInterval(S.recT); S.rec = null;
    const mt = rec.mimeType || 'audio/webm';
    S.qv.voice = { blob: new Blob(parts, { type: mt }), ext: mt.includes('mp4') ? 'm4a' : mt.includes('ogg') ? 'ogg' : 'webm' };
    qvVoiceShow();
  };
  rec.start(); b.classList.add('red');
  S.recT = setInterval(() => { const s = Math.round((Date.now() - t0) / 1000); if ($('#qrec')) $('#qrec').textContent = `Stop recording · ${s}s`; if (s >= 300) rec.stop(); }, 500);
}
function qvVoiceFile(input) {
  const f = input.files[0]; if (!f) return;
  S.qv.voice = { blob: f, ext: (f.name.split('.').pop() || 'm4a').toLowerCase(), name: f.name };
  qvVoiceShow();
}
function qvVoiceShow() {
  $('#qvoice').innerHTML = `<audio controls src="${URL.createObjectURL(S.qv.voice.blob)}" style="width:100%"></audio>
    <button type="button" class="btn sm plain" onclick="S.qv.voice=null;newVoiceButtons()">Delete and record again</button>`;
}
function newVoiceButtons() {
  $('#qvoice').innerHTML = `${canRecord() ? '<button type="button" class="btn ghost block" id="qrec" onclick="qvRecord()">Record voice note</button>' : recHint()}
    <label class="btn ghost block mt">Add a voice file<input class="hide" type="file" accept="audio/*" capture onchange="qvVoiceFile(this)"></label>`;
}
async function sendVisit() {
  if (S.rec) S.rec.stop();
  const name = $('#qn').value.trim(), c = $('#qc').value.trim(), ph = $('#qp').value.replace(/\D/g, '');
  const bad = (sel, msg) => { toast(msg, 'err'); const el = $(sel); if (el) { el.scrollIntoView({ block: 'center' }); if (el.focus) el.focus(); } return false; };
  if (!S.qv.place && !name) return bad('#qn', 'Enter the name of the place');
  if (!S.qv.photos.length && !$('#qnp').checked) return bad('#qph', 'Take a photo of the place, or tick “Photo not allowed here”');
  if (!c) return bad('#qc', 'Enter the name of the person you met');
  if (![10, 11, 12].includes(ph.length)) return bad('#qp', 'Enter their mobile number');
  if (!S.qv.out) return bad('#qo', 'Choose how the visit went');
  if (!S.qv.at) { await qvLocate(); if (!S.qv.at) return bad('#qloc', 'Turn on location: the visit is saved with the place’s location'); }
  const fd = new FormData();
  if (S.qv.place) fd.append('place_id', S.qv.place.id);
  else { fd.append('name', name); fd.append('kind', ($('#qk .chip.on') || {}).dataset ? $('#qk .chip.on').dataset.k : 'clinic'); fd.append('address', $('#qa').value); }
  fd.append('lat', S.qv.at.lat); fd.append('lng', S.qv.at.lng); if (S.qv.at.acc) fd.append('acc', S.qv.at.acc);
  fd.append('contact_name', c); fd.append('contact_phone', ph); fd.append('notes', $('#qt').value);
  fd.append('outcome', S.qv.out); fd.append('follow_up', $('#qfu').classList.contains('hide') ? '' : $('#qfd').value);
  if ($('#qnp').checked && !S.qv.photos.length) fd.append('photo_not_allowed', '1');
  S.qv.photos.forEach((p, i) => fd.append('photos', p.b, `${p.kind}${i + 1}.jpg`));
  if (S.qv.photos.length) fd.append('kinds', S.qv.photos.map(p => p.kind).join(','));
  if (S.qv.voice) fd.append('voice', S.qv.voice.blob, `voice.${S.qv.voice.ext}`);
  const btn = $('#qgo'); btn.disabled = true; btn.textContent = 'Sending…';
  const v = await act(() => api('POST', '/api/rider/visits/quick', undefined, fd), 'Visit submitted');
  if (v) { S.rv = null; location.hash = '#/r/visits'; } else if ($('#qgo')) { btn.disabled = false; btn.textContent = 'Submit visit'; }
}

/* ------------------------------------------------------------ rider: his own record */
async function myVisits(month) {
  S.mvm = month || S.mvm || monthOf();
  $('#app').innerHTML = mobileShell('My visits', monthLabel(S.mvm), '<div id="mv">Loading…</div>', { role: 'rider', nav: riderNav('visits') });
  const d = await api('GET', '/api/rider/visits?month=' + S.mvm).catch(e => { toast(e.message, 'err'); return null; });
  if (!d || !$('#mv')) return;
  $('#mv').innerHTML = `<div class="row gap"><button class="btn sm ghost" onclick="myVisits('${shiftMonth(S.mvm, -1)}')">‹ Earlier</button><div class="grow center"><b>${d.count}</b> visits in ${esc(monthLabel(S.mvm))}<div class="tiny muted">${d.total} in all</div></div>
      <button class="btn sm ghost" onclick="myVisits('${shiftMonth(S.mvm, 1)}')" ${S.mvm >= monthOf() ? 'disabled' : ''}>Later ›</button></div>
    ${d.days.map(g => `<div class="sec">${esc(dayLabel(g.day))} · ${g.visits.length}</div>${g.visits.map(v => `<a class="card bcard visit" href="#/r/v/${v.id}"><div class="row"><div class="grow"><b>${esc(v.place)}</b><div class="tiny muted">${fmtTime(v.at)} · ${esc(v.kind)} · ${esc(v.contact || '')}</div></div><span class="tiny">${esc(v.outcome || '')}</span></div></a>`).join('')}`).join('')
    || '<div class="card small muted mt">No visits in this month.</div>'}
    <a class="btn ghost block mt" href="#/r/visits">Back to Visits</a>`;
}

/* ------------------------------------------------------------ Admin: assigning in route order, places */
async function fieldPeople() {
  if (!S.fdl) S.fdl = await api('GET', '/api/admin/field').catch(() => ({ riders: [] }));
  return S.fdl.riders.filter(r => r.active !== 0);
}
personOptions = function (sel) { return ((S.fdl && S.fdl.riders) || []).filter(r => r.active !== 0).map(r => `<option value="${r.id}" ${r.id === sel ? 'selected' : ''}>${esc(r.name)}</option>`).join(''); };
assignVisits = async function (rid) {
  await fieldPeople();
  const pl = await api('GET', '/api/admin/places').catch(() => ({ places: [] }));
  S.fpl = pl.places;
  const day = (S.cfg && S.cfg.today) || new Date().toISOString().slice(0, 10);
  modal(`<h3>Assign visits</h3><div class="row gap"><div class="grow"><label class="f" for="avr">Person</label><select class="in" id="avr">${personOptions(rid || (S.fd && S.fd.rid))}</select></div>
      <div><label class="f" for="avd">Day</label><input class="in" type="date" id="avd" value="${esc(S.fd && S.fd.day > day ? S.fd.day : day)}"></div></div>
    <label class="f" for="avq">Places</label><input class="in" id="avq" placeholder="Search name or sector, e.g. Sector 12">
    <div id="avl" class="pick-list"></div>
    <label class="chk mt"><input type="checkbox" id="avo" checked><div>Put them in the shortest route order (from where the person is)<div class="tiny muted">Untick to keep the order you ticked them in.</div></div></label>
    <p class="tiny muted">A place that is not in the list yet: add it from Places, or tell the person the area; they add it when they get there.</p>
    <div class="sheet-foot"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn grow" id="avgo">Assign</button></div>`, { wide: true });
  const picked = [];
  const draw = () => {
    const t = ($('#avq').value || '').toLowerCase();
    $('#avl').innerHTML = S.fpl.filter(p => !t || (p.name + ' ' + p.sector + ' ' + (p.address || '')).toLowerCase().includes(t)).slice(0, 120).map(p => `<label class="chk ${picked.includes(p.id) ? 'on' : ''}"><input type="checkbox" value="${p.id}" ${picked.includes(p.id) ? 'checked' : ''}>
      <div><b>${esc(p.name)}</b>${picked.includes(p.id) ? ` <span class="pill teal">${picked.indexOf(p.id) + 1}</span>` : ''}<div class="tiny muted">${esc(p.kind_label)} · ${esc(p.sector || p.address || '')}${p.last_visit ? ` · last ${fmtDay(p.last_visit.on)} by ${esc(p.last_visit.by)}` : ''}${p.blocked ? ' · <span class="warn-t">visited in the last days</span>' : ''}</div></div></label>`).join('') || '<div class="small muted">No places found. Add them from Places.</div>';
  };
  $('#avq').oninput = draw; draw();
  $('#avl').addEventListener('change', e => { const id = +e.target.value; const i = picked.indexOf(id); if (e.target.checked && i < 0) picked.push(id); if (!e.target.checked && i >= 0) picked.splice(i, 1); draw(); });
  $('#avgo').onclick = async () => {
    if (!picked.length) return toast('Tick the places to visit', 'err');
    const r = await act(() => api('POST', '/api/admin/field/assign', { rider_id: +$('#avr').value, day: $('#avd').value, place_ids: picked, auto_order: $('#avo').checked }));
    if (r) { toast(`${r.made} visit${r.made > 1 ? 's' : ''} assigned${$('#avo').checked ? ' in route order' : ''}. The person gets a notification.`); const d = $('#avd').value, who = +$('#avr').value; closeModal(); S.fd = { day: d, rid: who }; S.fdTab = 'day'; adminField(); }
  };
};
fieldPlaces = async function () {
  const d = await act(() => api('GET', '/api/admin/places')); if (!d) return;
  S.fpl = d.places;
  modal(`<div class="row"><h3>Places · ${d.places.length}</h3><div class="row gap"><button class="btn sm" onclick="placeNew()">+ Add a place</button><button class="btn sm plain" onclick="closeModal()">Close</button></div></div>
    <input class="in mt" id="fpq" placeholder="Search name or sector">
    <div class="scroll-x"><table class="tbl"><thead><tr><th>Place</th><th>Type</th><th>Last visit</th><th>Visits</th><th>Map</th></tr></thead><tbody id="fpb"></tbody></table></div>`, { wide: true });
  const draw = () => {
    const t = ($('#fpq').value || '').toLowerCase();
    $('#fpb').innerHTML = S.fpl.filter(p => !t || (p.name + ' ' + p.sector + ' ' + (p.address || '')).toLowerCase().includes(t)).map(p => `<tr><td><b>${esc(p.name)}</b><div class="tiny muted">${esc(p.sector || p.address || '')}${p.contact_name ? ' · ' + esc(p.contact_name) : ''}${p.phone ? ' · ' + esc(p.phone) : ''}</div></td><td class="small">${esc(p.kind_label)}</td>
      <td class="small">${p.last_visit ? `${fmtDay(p.last_visit.on)} · ${esc(p.last_visit.by)}${p.last_visit.outcome ? '<div class="tiny muted">' + esc(p.last_visit.outcome) + '</div>' : ''}` : '—'}</td><td>${p.visits}</td>
      <td>${p.lat != null ? `<a class="small" target="_blank" rel="noopener" href="${mapsAt(p.lat, p.lng)}">Google Maps</a>` : '—'}</td></tr>`).join('') || '<tr><td colspan="5" class="muted">No places yet.</td></tr>';
  };
  $('#fpq').oninput = draw; draw();
};
function placeNew() {
  modal(`<h3>Add a place</h3>
    <label class="f" for="npn">Name</label><input class="in" id="npn" maxlength="80" placeholder="e.g. City Path Lab">
    <div class="row gap"><div class="grow"><label class="f" for="npk">Type</label><select class="in" id="npk">${Object.entries(QV_KINDS).map(([k, l]) => `<option value="${k}">${esc(l)}</option>`).join('')}</select></div>
      <div class="grow"><label class="f" for="nps">Sector</label><input class="in" id="nps" placeholder="Sector 12"></div></div>
    <label class="f" for="npa">Address</label><input class="in" id="npa" placeholder="Shop number, market">
    <div class="row gap"><div class="grow"><label class="f" for="npc">Contact person</label><input class="in" id="npc"></div><div class="grow"><label class="f" for="npp">Mobile</label><input class="in" id="npp" inputmode="tel" maxlength="13"></div></div>
    <label class="f" for="npl">Location: paste the Google Maps link, or tap the place on the map</label><input class="in" id="npl" placeholder="https://www.google.com/maps/…@28.47,77.04">
    <div id="npmap" class="map mt" style="height:240px"></div><div id="npll" class="tiny muted mt"></div>
    <div class="sheet-foot"><button class="btn ghost" onclick="fieldPlaces()">Back</button><button class="btn grow" id="npgo">Add the place</button></div>`, { wide: true });
  S.npll = null;
  pickLocation('npmap', null, (la, ln) => { S.npll = [la, ln]; $('#npll').textContent = `Pin: ${la.toFixed(5)}, ${ln.toFixed(5)}`; });
  $('#npgo').onclick = async () => {
    const b = { name: $('#npn').value, kind: $('#npk').value, sector: $('#nps').value, address: $('#npa').value, contact_name: $('#npc').value, phone: $('#npp').value, link: $('#npl').value };
    if (S.npll && !b.link.trim()) { b.lat = S.npll[0]; b.lng = S.npll[1]; }
    const p = await act(() => api('POST', '/api/admin/places/add', b), 'Place added');
    if (p) fieldPlaces();
  };
}

/* ------------------------------------------------------------ Admin: list, month report, day map */
const fieldDay = adminField;
adminField = async function () {
  S.fdTab = S.fdTab || 'list';
  if (S.fdTab === 'day') { const p = fieldDay(); fieldTabs(); return p; }
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Field visits</h1><div class="muted">Every visit is kept here, also after a person leaves.</div></div>
    <div class="row gap"><button class="btn" onclick="assignVisits()">Assign visits</button><button class="btn ghost" onclick="fieldPlaces()">Places</button></div></div><div id="fdtabs"></div><div id="fdb" class="mt">Loading…</div>`;
  fieldTabs();
  if (S.fdTab === 'month') return fieldMonth();
  return fieldList();
};
function fieldTabs() {
  const host = $('#fdtabs') || (() => { const d = document.createElement('div'); d.id = 'fdtabs'; const h = $('#adm .d-head'); if (h) h.after(d); return d; })();
  const t = (k, l) => `<button class="${S.fdTab === k ? 'on' : ''}" onclick="S.fdTab='${k}';adminField()">${l}</button>`;
  host.innerHTML = `<div class="tabs mb">${t('list', 'All visits')}${t('month', 'Month report')}${t('day', 'Day map')}</div>`;
}
async function fieldList() {
  S.fv = S.fv || { month: monthOf(), rider: '', kind: '', outcome: '', text: '' };
  const f = S.fv, qs = new URLSearchParams(f);
  const d = await api('GET', '/api/admin/visits?' + qs).catch(e => { toast(e.message, 'err'); return null; });
  if (!d || !$('#fdb')) return;
  S.fvl = d;
  const opt = (obj, sel, all) => `<option value="">${all}</option>` + obj.map(([k, l]) => `<option value="${esc(k)}" ${String(k) === String(sel) ? 'selected' : ''}>${esc(l)}</option>`).join('');
  const shown = d.items.slice(0, 500);
  $('#fdb').innerHTML = `<div class="row gap wrap fbar">
      <input class="in" type="month" id="fvm" value="${esc(f.month)}" aria-label="Month" style="width:170px">
      <select class="in" id="fvr" aria-label="Person" style="width:auto">${opt(d.people.map(p => [p.id, p.name + (p.active ? '' : ' (left)')]), f.rider, 'Everyone')}</select>
      <select class="in" id="fvk" aria-label="Type" style="width:auto">${opt(Object.entries(d.kinds), f.kind, 'All types')}</select>
      <select class="in" id="fvo" aria-label="Result" style="width:auto">${opt(Object.entries(d.outcomes), f.outcome, 'All results')}</select>
      <input class="in" id="fvt" placeholder="Search place, sector, contact" value="${esc(f.text)}" style="width:220px">
      <button class="btn ghost" onclick="window.open('/api/admin/visits-export.csv?${qs}&t='+encodeURIComponent(S.token))">Download (Excel)</button></div>
    <div class="kpis mt"><div class="kpi good"><div class="l">Visits</div><div class="v">${d.count}</div><div class="tiny muted">${esc(monthLabel(d.month))}</div></div>
      <div class="kpi"><div class="l">Places</div><div class="v">${d.places}</div></div>
      ${d.by_kind.slice(0, 3).map(([k, n]) => `<div class="kpi"><div class="l">${esc(k)}</div><div class="v">${n}</div></div>`).join('')}</div>
    ${d.by_outcome.length ? `<div class="wrapchips">${d.by_outcome.map(([k, n]) => { const key = (Object.entries(d.outcomes).find(([, l]) => l === k) || [''])[0]; return `<button class="chip ${f.outcome === key ? 'on' : ''}" onclick="S.fv.outcome='${S.fv.outcome === key ? '' : key}';fieldList()">${esc(k)}<small>${n}</small></button>`; }).join('')}</div>` : ''}
    <div class="panel mt"><div class="scroll-x"><table class="tbl"><thead><tr><th>When</th><th>Place</th><th>Person</th><th>Met</th><th>Result</th><th>Proof</th><th>Location</th><th></th></tr></thead><tbody>
    ${shown.map(v => `<tr><td class="small nowrap">${esc(fmtDay(v.at))}<div class="tiny muted">${fmtTime(v.at)}</div></td>
      <td><b>${esc(v.place)}</b><div class="tiny muted">${esc(v.kind)}${v.sector ? ' · ' + esc(v.sector) : ''}${v.check ? ' · check visit' : ''}</div></td>
      <td class="small">${esc(v.rider)}${v.left ? ' <span class="pill grey">left</span>' : ''}</td>
      <td class="small">${esc(v.contact || '')}${v.phone ? `<div class="tiny"><a href="tel:${esc(v.phone)}">${esc(v.phone)}</a></div>` : ''}</td>
      <td class="small">${esc(v.outcome || '')}${v.follow_up ? `<div class="tiny muted">follow up ${esc(v.follow_up)}</div>` : ''}</td>
      <td class="small nowrap">${v.photos ? v.photos + ' photo' + (v.photos > 1 ? 's' : '') : v.photo_note ? '<span class="muted">photo not allowed</span>' : '—'}${v.voice ? '<div class="tiny">voice note</div>' : ''}</td>
      <td class="small nowrap">${v.map ? `<a href="${esc(v.map)}" target="_blank" rel="noopener">Google Maps</a>` : '—'}${v.dist_m != null && v.dist_m > 300 ? `<div class="tiny warn-t">${v.dist_m} m from saved place</div>` : ''}</td>
      <td><button class="btn sm ghost" onclick="fieldVisitOpen(${v.id})">Open</button></td></tr>`).join('') || '<tr><td colspan="8" class="muted">No visits for these filters.</td></tr>'}</tbody></table></div>
    ${d.items.length > shown.length ? `<div class="pb tiny muted">Showing the latest 500 of ${d.items.length}. Download for all of them.</div>` : ''}</div>`;
  const upd = (k, el) => { S.fv[k] = el.value; fieldList(); };
  $('#fvm').onchange = e => upd('month', e.target); $('#fvr').onchange = e => upd('rider', e.target);
  $('#fvk').onchange = e => upd('kind', e.target); $('#fvo').onchange = e => upd('outcome', e.target);
  let tm; $('#fvt').oninput = e => { clearTimeout(tm); tm = setTimeout(() => { S.fv.text = e.target.value; fieldList().then(() => { const el = $('#fvt'); if (el) { el.focus(); el.setSelectionRange(el.value.length, el.value.length); } }); }, 400); };
}
async function fieldVisitOpen(id) {
  const v = await act(() => api('GET', '/api/admin/visits/' + id)); if (!v) return;
  const p = v.place || {};
  modal(`<div class="row"><h3>${esc(p.name || '')}</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <div class="small muted">${esc(p.kind_label || '')}${p.sector ? ' · ' + esc(p.sector) : ''}${p.address ? ' · ' + esc(p.address) : ''}</div>
    <div class="small mt">${esc(v.rider_name)} · ${v.done_at ? fmtDT(v.done_at) : ''}${v.dist_m != null ? ` · ${v.dist_m} m from the saved place` : ''}</div>
    ${v.photos.length ? `<div class="thumbs mt">${v.photos.map(x => x.url ? `<a href="${esc(x.url)}" target="_blank" rel="noopener"><img src="${esc(x.url)}" alt="${x.kind === 'front' ? 'Front of the place' : 'Photo'}"></a>` : '<span class="thumb-ph">Sample photo</span>').join('')}</div>` : `<div class="small muted mt">${v.photo_note ? 'Photo not allowed at this place' : 'No photo'}</div>`}
    ${v.voice_url ? `<audio controls src="${esc(v.voice_url)}" style="width:100%" class="mt"></audio>` : ''}
    ${v.notes ? `<p class="mt">${esc(v.notes)}</p>` : ''}
    <div class="small mt"><b>${esc(v.contact_name || '')}</b>${v.contact_phone ? ` · <a href="tel:${esc(v.contact_phone)}">${esc(v.contact_phone)}</a>` : ''}</div>
    <div class="small mt">${esc(v.outcome_label || v.verify_label || '')}${v.follow_up ? ' · follow up ' + esc(v.follow_up) : ''}</div>
    <div class="row gap mt">${v.map ? `<a class="btn ghost grow" target="_blank" rel="noopener" href="${esc(v.map)}">Where it was submitted</a>` : ''}${p.lat != null ? `<a class="btn ghost grow" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lng}">Directions to the place</a>` : ''}</div>
    <button class="btn plain block mt" onclick="closeModal();S.fd={day:'${esc(v.day)}',rid:${v.rider_id}};S.fdTab='day';adminField()">See this day on the map</button>`, { wide: true });
}
async function fieldMonth(rid) {
  S.fmm = S.fmm || monthOf();
  const d = await api('GET', `/api/admin/field-month?month=${S.fmm}${rid ? '&rider=' + rid : ''}`).catch(e => { toast(e.message, 'err'); return null; });
  if (!d || !$('#fdb')) return;
  const head = `<div class="row gap wrap fbar"><input class="in" type="month" id="fmm" value="${esc(S.fmm)}" aria-label="Month" style="width:170px">${rid ? '<button class="btn ghost" onclick="fieldMonth()">All people</button>' : ''}</div>`;
  if (rid) {
    const t = d.days.reduce((a, r) => ({ km: a.km + r.km, v: a.v + r.visits, j: a.j + r.jobs }), { km: 0, v: 0, j: 0 });
    $('#fdb').innerHTML = `${head}<div class="kpis mt"><div class="kpi"><div class="l">${esc(d.person.name)}${d.person.active ? '' : ' (left)'}</div><div class="v">${d.days.length} days</div></div><div class="kpi"><div class="l">Distance</div><div class="v">${Math.round(t.km * 10) / 10} km</div></div><div class="kpi good"><div class="l">Visits</div><div class="v">${t.v}</div></div><div class="kpi"><div class="l">Jobs</div><div class="v">${t.j}</div></div></div>
      <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Day</th><th>In – out</th><th>Km</th><th>Moving</th><th>Stopped</th><th>Visits</th><th>Places</th><th>Jobs</th><th></th></tr></thead><tbody>
      ${d.days.map(r => `<tr><td class="nowrap">${esc(dayLabel(r.day))}</td><td class="small nowrap">${r.start ? fmtTime(r.start) : '—'}${r.end ? ' – ' + fmtTime(r.end) : ''}</td><td>${r.km}</td><td class="small">${fmtMin(r.moving_min)}</td><td class="small">${fmtMin(r.idle_min)}</td><td>${r.visits}</td><td>${r.places}</td><td>${r.jobs}</td>
        <td class="nowrap"><button class="btn sm ghost" onclick="S.fd={day:'${r.day}',rid:${d.person.id}};S.fdTab='day';adminField()">Map</button> <button class="btn sm plain" onclick="S.fv={month:'${S.fmm}',rider:'${d.person.id}',kind:'',outcome:'',text:''};S.fdTab='list';adminField()">Visits</button></td></tr>`).join('') || '<tr><td colspan="9" class="muted">No working days in this month.</td></tr>'}</tbody></table></div></div>`;
  } else {
    $('#fdb').innerHTML = `${head}<div class="panel mt"><div class="scroll-x"><table class="tbl"><thead><tr><th>Person</th><th>Days</th><th>Km</th><th>Moving</th><th>Stopped</th><th>Visits</th><th>Places</th><th>Jobs</th><th></th></tr></thead><tbody>
      ${d.people.map(p => `<tr><td><b>${esc(p.name)}</b>${p.active ? '' : ' <span class="pill grey">left</span>'}<div class="tiny muted">${esc(p.phone || '')}</div></td><td>${p.days}</td><td>${p.km}</td><td class="small">${fmtMin(p.moving_min)}</td><td class="small">${fmtMin(p.idle_min)}</td><td><b>${p.visits}</b></td><td>${p.places}</td><td>${p.jobs}</td>
        <td class="nowrap"><button class="btn sm ghost" onclick="fieldMonth(${p.id})">Day by day</button>${p.active ? ` <button class="btn sm plain" onclick="assignVisits(${p.id})">Assign</button>` : ''}</td></tr>`).join('') || '<tr><td colspan="9" class="muted">Nobody yet.</td></tr>'}</tbody></table></div>
      <div class="pb tiny muted">Km is counted from the phone's location while the app is open; when the app was closed on the way, the straight distance between the two places is counted.</div></div>`;
  }
  $('#fmm').onchange = e => { S.fmm = e.target.value; fieldMonth(rid); };
}
