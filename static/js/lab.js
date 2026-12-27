'use strict';
/* Lab panel */
const LAB_TABS = [['samples', 'Samples'], ['receive', 'Receive sample'], ['pickups', 'Request pickup'], ['tests', 'Tests and packages'], ['statement', 'Settlement'], ['labels', 'Box labels'], ['clinics', 'My clinics'], ['plan', 'Plan'], ['support', 'Support']];
const ACT_LAB = ['BOOKED', 'OFFERED', 'ASSIGNED', 'CONFIRMING', 'CONFIRMED', 'UNREACHABLE', 'EN_ROUTE', 'ARRIVED', 'PAYMENT_PENDING'];

async function labPage(tab = 'samples') {
  $('#app').innerHTML = deskShell('lab', S.user.name, LAB_TABS, tab, '<div id="lab">Loading…</div>');
  refreshBell();
  const load = async (month) => { const d = await api('GET', '/api/lab/home' + (month ? '?month=' + month : '')).catch(() => null); if (d) S.lab = d; return d; };
  if (tab === 'samples') { S.labFilter = S.labFilter || 'all'; every(5000, async () => { const d = await load(); if (d && $('#lab')) setHtml($('#lab'), labSamples(d)); }); }
  else if (tab === 'receive') { await load(); $('#lab').innerHTML = labReceive(); every(3000, async () => { const d = await load(); if (d && $('#incoming')) setHtml($('#incoming'), labIncoming(d)); }); }
  else if (tab === 'pickups') { await load(); $('#lab').innerHTML = labPickups(S.lab); every(4000, async () => { const d = await load(); if (d && $('#plist')) setHtml($('#plist'), pickupRows(d)); }); }
  else if (tab === 'tests') { await load(); $('#lab').innerHTML = labTests(S.lab); }
  else if (tab === 'plan') { planPanel('#lab'); }
  else if (tab === 'clinics') { labClinics(); }
  else if (tab === 'statement') { await load(); $('#lab').innerHTML = labStatement(S.lab); }
  else if (tab === 'support') { $('#lab').innerHTML = '<div class="d-head"><div><h1>Support</h1><div class="muted">Write to the operations team about samples, reports or settlements.</div></div></div><div class="narrow-col" id="labhelp"></div>'; helpDesk('#labhelp'); }
  else if (tab === 'labels') { $('#lab').innerHTML = '<div class="d-head no-print"><div><h1>Box labels</h1><div class="muted">Print and stick one on each sample box. Riders scan these at pickup.</div></div><button class="btn" onclick="print()">Print labels</button></div><div class="labels" id="lbls"></div>'; drawLabels(); }
}
function labSamples(d) {
  const rows = d.bookings, f = S.labFilter;
  const k = { incoming: rows.filter(b => ['COLLECTED', 'TO_LAB'].includes(b.status)).length, received: rows.filter(b => b.status === 'DELIVERED' && b.type === 'home').length,
    reports: rows.filter(b => b.status === 'REPORT_READY').length, booked: rows.filter(b => ACT_LAB.includes(b.status)).length };
  const show = rows.filter(b => f === 'all' || (f === 'pending' && b.status === 'DELIVERED' && b.type === 'home') || (f === 'incoming' && ['COLLECTED', 'TO_LAB'].includes(b.status)) || (f === 'upcoming' && ACT_LAB.includes(b.status)));
  const fb = (v, l) => `<button class="${f === v ? 'on' : ''}" onclick="S.labFilter='${v}';$('#lab').innerHTML=labSamples(S.lab)">${l}</button>`;
  return `<div class="d-head"><div><h1>${esc(d.lab.name)}</h1><div class="muted">${esc(d.lab.address)} · you see only this lab’s samples</div></div><a class="btn" href="#/lab/receive">Receive a sample</a></div>
   <div class="kpis"><div class="kpi"><div class="l">Upcoming visits</div><div class="v">${k.booked}</div></div><div class="kpi warn"><div class="l">On the way to lab</div><div class="v">${k.incoming}</div></div>
     <div class="kpi"><div class="l">Received, report pending</div><div class="v">${k.received}</div></div><div class="kpi good"><div class="l">Reports uploaded (3 days)</div><div class="v">${k.reports}</div></div></div>
   <div class="panel"><div class="ph">Samples and bookings<div class="tabs sm">${fb('all', 'All')}${fb('pending', 'Report pending')}${fb('incoming', 'On the way')}${fb('upcoming', 'Upcoming')}</div></div><div class="scroll-x"><table class="tbl"><thead><tr><th>Booking</th><th>Patient / pickup</th><th>Tests</th><th>Slot</th><th>Status</th><th>Box</th><th>Rider</th><th>Deadline</th><th></th></tr></thead><tbody>
   ${show.map(b => `<tr><td><b>${esc(b.code)}</b>${b.parent_id ? '<div class="tiny muted">re-collection</div>' : ''}</td><td>${esc(b.patient_name)}<div class="tiny muted">${esc(b.sector)}${b.prescription_url ? ` · <a href="${esc(b.prescription_url)}" target="_blank" rel="noopener">prescription</a>` : ''}</div></td><td class="small">${b.type === 'home' ? esc(testsText(b)) : esc(b.boxes + ' boxes')}</td>
     <td class="small nowrap">${b.slot_date ? fmtDate(b.slot_date) : '—'}<div class="tiny muted">${esc(b.slot || '')}</div></td><td>${pill(b.status, b.type)}</td><td>${esc(b.box_id || '—')}</td><td class="small">${esc(b.rider ? b.rider.name : b.offer_rider ? 'Offered: ' + b.offer_rider : '—')}</td>
     <td class="small nowrap">${['COLLECTED', 'TO_LAB'].includes(b.status) ? esc(slaText(b)) : ''}</td>
     <td class="nowrap">${b.status === 'DELIVERED' && b.type === 'home' ? `<button class="btn sm" onclick="reportModal(${b.id},'${esc(b.code)}')">Upload report</button> <button class="btn sm ghost" onclick="rejectModal(${b.id},'${esc(b.code)}')">Reject sample</button>` : b.status === 'REPORT_READY' && b.report_url ? `<a class="btn sm ghost" target="_blank" rel="noopener" href="${esc(b.report_url)}">View</a> <button class="btn sm plain" onclick="resultsModal(${b.id},'${esc(b.code)}')">Edit values</button>` : ''}</td></tr>`).join('') || '<tr><td colspan="9" class="muted">Nothing here.</td></tr>'}</tbody></table></div></div>`;
}
function labReceive() {
  return `<div class="d-head"><div><h1>Receive a sample</h1><div class="muted">Scan the box, enter the rider’s handover OTP and count the tubes or boxes.</div></div></div>
  <div class="grid2"><div class="panel"><div class="ph">Receipt</div><form class="pb" onsubmit="event.preventDefault();receive()">
    <label class="f" for="rbox">Box QR / ID</label><div class="row gap"><input class="in" id="rbox" placeholder="e.g. BX-2203" style="text-transform:uppercase"><button type="button" class="btn ghost nowrap" onclick="scanQR('rbox')">Scan QR</button></div>
    <label class="f" for="rotp">Handover OTP (shown in the rider app)</label><input class="in big" id="rotp" inputmode="numeric" maxlength="4" placeholder="••••">
    <label class="f" for="rtubes">Tubes or boxes counted at the lab</label><input class="in" id="rtubes" inputmode="numeric">
    <label class="f" for="rtemp">Cool-box temperature on arrival (°C, home samples)</label><input class="in" id="rtemp" inputmode="decimal" placeholder="e.g. 6">
    <button class="btn green block mt">Confirm receipt</button>
    <p class="tiny muted mt">A count that does not match what the rider recorded raises an alert for Admin.</p></form></div>
  <div class="panel"><div class="ph">Coming to this lab now</div><div id="incoming" class="pb">Loading…</div></div></div>`;
}
function labIncoming(d) {
  const inc = d.bookings.filter(b => ['COLLECTED', 'TO_LAB'].includes(b.status));
  if (!inc.length) return '<div class="small muted">Nothing on the way right now.</div>';
  return inc.map(b => `<div class="card"><div class="row"><b>${esc(b.box_id)}</b>${pill(b.status, b.type)}</div>
    <div class="small">${esc(b.code)} · ${esc(b.patient_name)} · ${esc(b.rider ? b.rider.name : '')}</div>
    <div class="small muted">${b.flags.at_lab ? '<b class="ok">Rider is at the lab</b>' : b.rider && b.rider.eta_min ? 'About ' + b.rider.eta_min + ' min away' : 'Not left yet'} · deadline ${esc(slaText(b))}</div>
    ${b.demo_otp ? `<div class="demo-help mt">Demo helper: OTP <b>${esc(b.demo_otp)}</b>, count ${b.tubes} · <a href="#" onclick="event.preventDefault();$('#rbox').value='${esc(b.box_id)}';$('#rotp').value='${esc(b.demo_otp)}';$('#rtubes').value='${b.tubes}';$('#rtemp').value='6.2'">fill the form</a></div>` : ''}</div>`).join('');
}
async function receive() {
  const r = await act(() => api('POST', '/api/lab/receive', { box_id: $('#rbox').value, otp: $('#rotp').value, tubes: parseInt($('#rtubes').value) || 0, temp_c: $('#rtemp').value }));
  if (!r) return;
  if (r.mismatch) toast(`Received ${r.code}, but the count did not match. Admin has been alerted.`, 'err');
  else toast(`Received ${r.code}${r.on_time ? ' on time' : ' after the deadline'}. Count matched.`);
  ['rbox', 'rotp', 'rtubes', 'rtemp'].forEach(i => { $('#' + i).value = ''; });
}
async function reportModal(id, code) {
  const p = await act(() => api('GET', `/api/lab/bookings/${id}/params`)); if (!p) return;
  modal(`<div class="row"><h3>Report · ${esc(code)}</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <p class="small muted">${esc(p.patient_name)}${p.age ? ' · ' + p.age + ' yrs' : ''}${p.gender ? ' · ' + esc(p.gender) : ''}. The patient is notified and sees the report through a private link.</p>
    ${p.params.length ? `<div class="sec">Result values <span class="tiny muted">for the smart report and trends</span></div>${resultRows(p)}${p.demo ? '<button class="btn sm plain" onclick="fillDemoValues()">Fill sample values (demo)</button>' : ''}` : ''}
    <label class="f" for="rfile">Signed report file (PDF or image)</label><input class="in" type="file" id="rfile" accept=".pdf,image/*">
    <div class="row mt">${p.demo ? '<button class="btn ghost" id="rsamp">Use a sample report</button>' : '<button class="btn ghost" onclick="closeModal()">Cancel</button>'}<button class="btn green" id="rup">Upload and notify</button></div>`, { wide: true, nofocus: true });
  const send = async sample => {
    const fd = new FormData();
    const f = $('#rfile').files[0];
    if (!sample && !f) return toast(p.demo ? 'Choose a file or use the sample report' : 'Choose the signed report file (PDF or image)', 'err');
    if (p.params.length && !await saveResults(id, true)) return;
    if (f && !sample) fd.append('file', f); fd.append('sample', sample ? '1' : '0');
    if (await act(() => api('POST', `/api/lab/bookings/${id}/report`, undefined, fd), 'Report uploaded; patient notified')) { closeModal(); route(); }
  };
  $('#rup').onclick = () => send(false); if ($('#rsamp')) $('#rsamp').onclick = () => send(true);
}
function resultRows(p) {
  return `<div class="scroll-x"><table class="tbl rtbl"><thead><tr><th>Parameter</th><th>Value</th><th>Unit</th><th>Range low</th><th>Range high</th></tr></thead><tbody>
    ${p.params.map(r => `<tr data-k="${r.key}"><td><b>${esc(r.name)}</b></td><td><input class="in" style="width:96px" inputmode="decimal" value="${r.value ?? ''}" aria-label="${esc(r.name)} value"></td><td class="small">${esc(r.unit)}</td>
      <td><input class="in" style="width:80px" inputmode="decimal" value="${r.low ?? ''}" aria-label="${esc(r.name)} range low"></td><td><input class="in" style="width:80px" inputmode="decimal" value="${r.high ?? ''}" aria-label="${esc(r.name)} range high"></td></tr>`).join('')}</tbody></table></div>
    <p class="tiny muted">Ranges come filled with common adult ranges. Change them to your lab’s own range for this patient; the patient sees your range.</p>`;
}
async function saveResults(id, quiet) {
  const results = $$('.rtbl tbody tr').map(tr => { const f = $$('input', tr); return { key: tr.dataset.k, value: f[0].value, low: f[1].value, high: f[2].value }; });
  return act(() => api('POST', `/api/lab/bookings/${id}/results`, { results }), quiet ? '' : 'Values saved');
}
function fillDemoValues() {
  $$('.rtbl tbody tr').forEach(tr => { const f = $$('input', tr); const lo = parseFloat(f[1].value) || 0, hi = parseFloat(f[2].value) || 1; const out = Math.random() < 0.25;
    const v = out ? hi * (1.05 + Math.random() * 0.25) : lo + (hi - lo) * (0.2 + Math.random() * 0.6); f[0].value = hi < 10 ? v.toFixed(1) : Math.round(v); });
}
async function resultsModal(id, code) {
  const p = await act(() => api('GET', `/api/lab/bookings/${id}/params`)); if (!p) return;
  if (!p.params.length) return toast('These tests have no numeric values to enter', 'err');
  modal(`<div class="row"><h3>Result values · ${esc(code)}</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>${resultRows(p)}
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn green" id="rsv">Save values</button></div>`, { wide: true, nofocus: true });
  $('#rsv').onclick = async () => { if (await saveResults(id)) closeModal(); };
}
async function rejectModal(id, code) {
  const reason = await promptBox(`Reject sample · ${code}`, 'Reason', { options: S.lab.reject_reasons, text: 'The sample is closed without a report and the patient gets a free re-collection. They choose the time in their app.', yes: 'Reject and arrange re-collection', cls: 'red' });
  if (!reason) return;
  const r = await act(() => api('POST', `/api/lab/bookings/${id}/reject`, { reason }));
  if (r) { toast(`Re-collection ${r.recollection} created; patient notified`); route(); }
}
function labPickups(d) {
  return `<div class="d-head"><div><h1>Request a pickup</h1><div class="muted">Packed samples from a clinic or collection point, brought to your lab by the shared network.</div></div></div>
  <div class="grid2"><div class="panel"><div class="ph">New pickup</div><form class="pb" onsubmit="event.preventDefault();reqPickup()">
    <label class="f" for="pcl">Pickup point</label><select class="in" id="pcl">${d.clinics.map(c => `<option value="${c.id}">${esc(c.name)} · ${esc(c.sector)}</option>`).join('')}</select>
    <div class="row gap"><div class="grow"><label class="f" for="pbx">Boxes</label><input class="in" id="pbx" value="2" inputmode="numeric"></div>
      <div class="grow"><label class="f" for="pdl">Deliver within (min)</label><input class="in" id="pdl" value="120" inputmode="numeric"></div></div>
    <label class="f" for="pvh">Vehicle</label><select class="in" id="pvh"><option value="Bike">Bike rider (packed samples)</option><option value="Van">Van with driver</option></select>
    <label class="f" for="pnt">Note for the rider</label><input class="in" id="pnt" placeholder="e.g. Ask for Ms. Rekha at the reception">
    <p class="tiny muted mt">Each pickup is billed at ${rupee(S.cfg.settings.pickup_fee || 150)} in your monthly settlement.</p>
    <button class="btn green block mt">Request pickup</button></form></div>
    <div class="panel"><div class="ph">This lab’s pickups</div><div class="pb" id="plist">${pickupRows(d)}</div></div></div>`;
}
function pickupRows(d) {
  const p = d.bookings.filter(b => b.type === 'transport');
  return p.length ? p.map(b => `<div class="card"><div class="row"><b>${esc(b.code)}</b>${pill(b.status, b.type)}</div><div class="small">${esc(b.pickup_name)} → ${esc(d.lab.name)} · ${b.boxes} boxes · ${esc(b.vehicle)}</div>
    <div class="small muted">${esc(b.rider ? b.rider.name : b.offer_rider ? 'Offered to ' + b.offer_rider : 'Finding a rider')}${b.sla_left_min != null && b.status !== 'DELIVERED' ? ' · deadline ' + slaText(b) : ''}</div></div>`).join('') : '<div class="small muted">No pickups yet.</div>';
}
async function reqPickup() {
  const r = await act(() => api('POST', '/api/lab/pickup', { clinic_id: parseInt($('#pcl').value), boxes: parseInt($('#pbx').value), deadline_min: parseInt($('#pdl').value), vehicle: $('#pvh').value, notes: $('#pnt').value }), 'Pickup requested');
  if (r) { const d = await api('GET', '/api/lab/home'); $('#plist').innerHTML = pickupRows(d); }
}
function labTests(d) {
  const row = t => `<tr><td><b>${esc(t.name)}</b>${t.includes ? `<div class="tiny muted">${esc(t.includes)}</div>` : ''}</td><td><input class="in" style="width:100px" id="tp${t.id}" value="${t.price}" inputmode="numeric" aria-label="Price"></td>
    <td><input type="checkbox" id="tf${t.id}" ${t.fasting ? 'checked' : ''} aria-label="Fasting"></td><td><input class="in" style="width:80px" id="ts${t.id}" value="${t.sla_min}" inputmode="numeric" aria-label="Deadline minutes"></td><td><input type="checkbox" id="ta${t.id}" ${t.active ? 'checked' : ''} aria-label="Listed"></td>
    <td><button class="btn sm ghost" onclick="saveTest(${t.id})">Save</button></td></tr>`;
  const head = '<thead><tr><th>Name</th><th>Price (₹)</th><th>Fasting</th><th>Lab deadline (min)</th><th>Listed</th><th></th></tr></thead>';
  return `<div class="d-head"><div><h1>Tests and packages</h1><div class="muted">Your own prices. Changes show in the patient app straight away.</div></div></div>
  <div class="panel"><div class="ph">Health packages</div><div class="scroll-x"><table class="tbl">${head}<tbody>${d.tests.filter(t => t.is_package).map(row).join('')}</tbody></table></div></div>
  <div class="panel mt"><div class="ph">Single tests</div><div class="scroll-x"><table class="tbl">${head}<tbody>${d.tests.filter(t => !t.is_package).map(row).join('')}</tbody></table></div></div>
  <div class="panel mt"><div class="ph">Add a test or package</div><form class="pb row gap wrap" onsubmit="event.preventDefault();addTest()"><input class="in grow" id="ntn" placeholder="Name" aria-label="Name"><input class="in" style="width:120px" id="ntp" placeholder="Price" inputmode="numeric" aria-label="Price">
    <label class="row gap small"><input type="checkbox" id="ntf"> Fasting</label><label class="row gap small"><input type="checkbox" id="ntk" onchange="$('#nti').classList.toggle('hide',!this.checked)"> Package</label>
    <input class="in grow hide" id="nti" placeholder="Includes, e.g. CBC, Lipid, Thyroid" aria-label="Package includes"><button class="btn">Add</button></form></div>`;
}
async function saveTest(id) { await act(() => api('POST', '/api/lab/tests', { id, price: parseInt($('#tp' + id).value), fasting: $('#tf' + id).checked, active: $('#ta' + id).checked, sla_min: parseInt($('#ts' + id).value) }), 'Saved'); }
async function addTest() { if (await act(() => api('POST', '/api/lab/tests', { name: $('#ntn').value, price: parseInt($('#ntp').value), fasting: $('#ntf').checked, is_package: $('#ntk').checked, includes: $('#nti').value }), 'Added')) route(); }
function labStatement(d) {
  const s = d.statement;
  const stl = { paid: ['Paid', 'green'], due: ['Due', 'amber'], open: ['Month in progress', 'teal'] }[s.status] || [s.status, 'grey'];
  return `<div class="d-head"><div><h1>Settlement</h1><div class="muted">Home collections received by ${esc(d.lab.name)}, billed at your own prices</div></div>
    <div class="row gap no-print"><select class="in" onchange="labMonth(this.value)" aria-label="Month">${d.months.map(m => `<option ${m === s.month ? 'selected' : ''}>${m}</option>`).join('')}</select><button class="btn ghost" onclick="print()">Print</button></div></div>
  <div class="kpis"><div class="kpi"><div class="l">Collections</div><div class="v">${s.collections}</div></div><div class="kpi"><div class="l">Tests billed</div><div class="v">${rupee(s.gross)}</div></div>
    <div class="kpi"><div class="l">Platform commission (${s.commission_pct}%)</div><div class="v">− ${rupee(s.commission)}</div></div><div class="kpi"><div class="l">Pickups (${s.pickups})</div><div class="v">− ${rupee(s.pickup_fees)}</div></div>
    <div class="kpi good"><div class="l">Payable to lab</div><div class="v">${rupee(s.net)}</div><div class="tiny"><span class="pill ${stl[1]}">${stl[0]}</span>${s.ref ? ' ref ' + esc(s.ref) : ''}</div></div></div>
  <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Booking</th><th>Received</th><th>Patient</th><th>Payment</th><th>Status</th><th class="right">Tests</th></tr></thead><tbody>
  ${s.rows.map(r => `<tr><td>${esc(r.code)}</td><td class="small">${fmtDay(r.delivered_at)}</td><td>${esc(r.patient_name)}</td><td>${esc(PAY_M[r.pay_method] || r.pay_method)}</td><td>${pill(r.status)}</td><td class="right">${rupee(r.tests_total)}</td></tr>`).join('') || '<tr><td colspan="6" class="muted">No collections in this month yet.</td></tr>'}
  <tr><td colspan="5"><b>Total tests billed</b></td><td class="right"><b>${rupee(s.gross)}</b></td></tr></tbody></table></div></div>
  <p class="tiny muted">Patients pay ${esc(BRAND().name)}; the platform keeps its commission, pickup fees, home-collection fees and bears coupon discounts. Rejected samples are not billed.</p>`;
}
// Another month on the Settlement tab: the answer belongs to this screen, so it is dropped if the person has left it.
async function labMonth(m) { const d = await pageRun(() => act(() => api('GET', '/api/lab/home?month=' + m))); if (d) { S.lab = d; $('#lab').innerHTML = labStatement(d); } }
async function drawLabels() {
  const ids = await api('GET', '/api/labels?n=12').catch(() => []);
  const el = $('#lbls'); if (!el) return;
  el.innerHTML = ids.map(i => `<div class="lbl"><div class="q" id="q-${i}"></div><b>${i}</b><div class="tiny muted">${esc(BRAND().name)} sample box</div></div>`).join('');
  ids.forEach(i => { try { new QRCode(document.getElementById('q-' + i), { text: i, width: 110, height: 110 }); } catch (e) { /* ignore */ } });
}
