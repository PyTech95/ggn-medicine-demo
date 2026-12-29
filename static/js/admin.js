'use strict';
/* Super Admin panel */
const ADMIN_TABS_ALL = [['live', 'Live operations'], ['zones', 'Zones and riders plan'], ['bookings', 'Bookings'], ['meds', 'Medicine orders'], ['riders', 'Riders'], ['field', 'Field visits'], ['partners', 'Labs and partners'], ['signups', 'Sign-ups'], ['support', 'Support'], ['consults', 'Doctor calls'],
  ['finance', 'Finance'], ['plans', 'Partner plans'], ['coupons', 'Coupons'], ['analytics', 'Analytics'], ['insights', 'Insights'], ['staff', 'Staff and logs'], ['hr', 'Staff payroll'], ['website', 'Website'], ['settings', 'Settings']];
const isSuper = () => S.user && S.user.staff_role === 'super';
const adminTabs = () => ADMIN_TABS_ALL.filter(([k]) => isSuper() || !['settings', 'staff', 'hr', 'website'].includes(k));
const RCOL = r => r.mins_since >= 5 ? '#C2410C' : r.status === 'busy' ? '#0E5E6F' : r.status === 'available' ? '#15936B' : r.status === 'break' ? '#B7791F' : '#9AA5AE';
const SKILL = { collector: 'Trained collector', transport: 'Logistics rider', driver: 'Van driver' };

function eligibleRiders(b, riders) {
  const skills = b.type === 'home' ? ['collector'] : b.vehicle === 'Van' ? ['driver'] : ['transport', 'collector'];
  return riders.filter(r => skills.includes(r.skill) && r.status !== 'offline');
}
function assignSelect(b, riders) {
  if (['DELIVERED', 'REPORT_READY', 'CANCELLED', 'PAYMENT_PENDING', 'RETURNED', 'SAMPLE_REJECTED', 'RECOLLECT_PENDING'].includes(b.status)) return esc(b.rider ? b.rider.name : '—');
  const el = eligibleRiders(b, riders);
  return `<select class="in" onchange="assign(${b.id},this.value)" aria-label="Assign rider"><option value="">${esc(b.rider ? b.rider.name : b.offer_rider ? 'Offered: ' + b.offer_rider : 'Unassigned')}</option>
    ${el.filter(r => !b.rider || r.id !== b.rider.id).map(r => `<option value="${r.id}">${b.rider ? 'Reassign to ' : 'Assign '}${esc(r.name)}${r.territory_id ? ' · ' + r.territory_id : ''} (${esc(r.status)}, ${r.active_jobs} jobs)</option>`).join('')}</select>`;
}
async function assign(bid, rid) { if (!rid) return; await act(() => api('POST', `/api/admin/bookings/${bid}/assign`, { rider_id: parseInt(rid) }), 'Assigned'); }

/* ---- hexagon map helpers: territory fill, boundary lines between territories, territory labels */
const DIRS = [[1, 0], [1, -1], [0, -1], [-1, 0], [-1, 1], [0, 1]];
function zoneLayers(id, zones, opts = {}) {
  const g = S.layers[id]; if (!g) return;
  const byQR = {}; zones.forEach(z => { byQR[z.q + ',' + z.r] = z; });
  const tOf = z => (opts.assign ? opts.assign[z.id] : z.territory_id) || '';
  const color = z => opts.colorOf ? opts.colorOf(z) : (z.color || '#0E5E6F');
  zones.forEach(z => {
    const sel = opts.selected && opts.selected.has(z.id);
    const poly = L.polygon(z.corners, { stroke: true, color: sel ? '#191919' : color(z), weight: sel ? 3 : 0.6, opacity: 0.5, fillColor: z.active ? color(z) : '#9AA5AE', fillOpacity: sel ? 0.35 : z.active ? (opts.fill ?? 0.16) : 0.04 });
    poly.bindTooltip(`${z.id} · ${esc(z.name)}${tOf(z) ? ' · ' + tOf(z) : ''}${z.active ? '' : ' (switched off)'}${z.booked_today != null ? ` · ${z.booked_today} today` : ''}`, { sticky: true });
    if (opts.onZone) poly.on('click', () => opts.onZone(z));
    poly.addTo(g);
    if (!z.active) return;
    DIRS.forEach(([dq, dr], i) => {
      const n = byQR[(z.q + dq) + ',' + (z.r + dr)];
      if (n && n.active && tOf(n) === tOf(z)) return;
      if (n && n.active && i >= 3) return;  // draw shared boundaries once
      L.polyline([z.corners[i], z.corners[(i + 1) % 6]], { color: '#191919', weight: 2.2, opacity: 0.75, interactive: false }).addTo(g);
    });
  });
  if (opts.labels !== false) {
    const groups = {};
    zones.filter(z => z.active).forEach(z => { const t = tOf(z); if (!t) return; (groups[t] = groups[t] || []).push(z); });
    Object.entries(groups).forEach(([t, zs]) => {
      const top = zs.reduce((b, z) => (z.lat > b.lat + 1e-6 || (Math.abs(z.lat - b.lat) < 1e-6 && z.lng < b.lng) ? z : b), zs[0]);
      L.marker([top.lat + 0.004, top.lng], { icon: L.divIcon({ className: '', html: `<div class="tlabel">${esc(t)}</div>`, iconSize: [34, 20], iconAnchor: [17, 10] }), interactive: false }).addTo(g);
    });
  }
}

async function adminPage(tab = 'live') {
  if (!adminTabs().find(t => t[0] === tab)) tab = 'live';
  $('#app').innerHTML = deskShell('admin', { super: 'Super Admin', ops: 'Operations', finance: 'Finance' }[S.user.staff_role] || 'Admin', adminTabs(), tab, '<div id="adm">Loading…</div>');
  refreshBell();
  ({ live: adminLive, zones: adminZones, bookings: adminBookings, riders: adminRiders, partners: adminPartners, finance: adminFinance, coupons: adminCoupons,
    analytics: adminAnalytics, staff: adminStaff, settings: adminSettings, support: adminSupport, meds: adminMeds, consults: adminConsults,
    plans: adminPlans, insights: adminInsights, hr: adminHR, signups: adminSignups, website: adminWebsite, field: adminField })[tab]();
}

/* ------------------------------------------------------------ live operations */
function adminLive() {
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Live operations · ${esc(BRAND().city)}</h1><div class="muted" id="aupd">Updated every few seconds</div></div>
      <div class="row gap"><label class="row gap small"><input type="checkbox" id="showz" checked onchange="S.fitted.amap=true"> Territories on map</label><button class="btn ghost" onclick="summary()">Daily summary</button></div></div>
    <div class="kpis" id="akpi"></div><div id="asum"></div>
    <div class="grid2"><div class="panel"><div class="ph">Riders, bookings and labs<span class="tiny muted legend-inline"><i style="background:#15936B"></i>free <i style="background:#0E5E6F"></i>busy <i style="background:#B7791F"></i>break <i style="background:#C2410C"></i>no update · L lab · house: patient · W warehouse</span></div><div id="amap" class="map tall flat"></div></div>
    <div class="panel"><div class="ph">Alerts for action<span class="pill amber" id="acount">0</span></div><div id="aalerts" class="alerts"></div></div></div>
    <div class="panel mt"><div class="ph">Territories today</div><div id="aterr" class="terr-strip"></div></div>
    <div class="panel mt"><div class="ph">Active right now<a class="btn sm plain" href="#/admin/bookings">All bookings</a></div><div class="scroll-x" id="aact"></div></div>`;
  mkMap('amap', GGN, 12);
  every(3000, async () => {
    const d = await api('GET', '/api/admin/dashboard').catch(() => null);
    if (!d || !$('#akpi')) return;
    S.adm = d;
    const k = d.kpis;
    $('#akpi').innerHTML = `<div class="kpi"><div class="l">Home collections today</div><div class="v">${k.bookings_today}</div></div>
      <div class="kpi good"><div class="l">On time to lab</div><div class="v">${k.on_time_pct}%</div></div>
      <div class="kpi"><div class="l">Samples in transit</div><div class="v">${k.in_transit}</div></div>
      <div class="kpi warn"><div class="l">Waiting for patient</div><div class="v">${k.pending_conf}</div></div>
      <div class="kpi"><div class="l">Riders on duty</div><div class="v">${k.riders_on_duty}<small>/${k.riders_total}</small></div></div>
      <div class="kpi"><div class="l">Medicine deliveries</div><div class="v">${k.deliveries_today}</div></div>
      <div class="kpi good"><div class="l">Collected today</div><div class="v">${rupee(k.revenue)}</div></div>`;
    $('#aupd').textContent = 'Updated ' + new Date().toLocaleTimeString('en-IN', TZ);
    const items = d.riders.filter(r => r.status !== 'offline').map(r => ({ lat: r.lat, lng: r.lng, color: RCOL(r), label: initials(r.name), z: 600, tip: `${r.name}${r.territory_id ? ' · ' + r.territory_id : ''} · ${r.status}${r.mins_since >= 5 ? ' · no update ' + r.mins_since + ' min' : ''}` }));
    d.labs.forEach(l => items.push({ lat: l.lat, lng: l.lng, color: '#C2410C', label: 'L', pin: true, tip: l.name }));
    d.distributors.forEach(w => items.push({ lat: w.lat, lng: w.lng, color: '#4B5563', label: 'W', pin: true, tip: w.name }));
    d.bookings.filter(b => ACT_ALL.includes(b.status)).forEach(b => items.push({ lat: b.type === 'delivery' ? b.drop_lat : b.lat, lng: b.type === 'delivery' ? b.drop_lng : b.lng, color: b.type === 'home' ? '#15936B' : '#6B7280', label: b.type === 'home' ? '⌂' : b.type === 'delivery' ? '⬇' : 'C', pin: true, tip: `${b.code} · ${(stMap(b.type)[b.status] || [b.status])[0]}` }));
    drawMap('amap', items);
    if ($('#showz') && $('#showz').checked && S.cfg) zoneLayers('amap', S.cfg.zones.map(z => ({ ...z, color: (d.territories.find(t => t.id === z.territory_id) || {}).color })), { fill: 0.08 });
    $('#acount').textContent = d.alerts.length;
    setHtml($('#aalerts'), d.alerts.length ? d.alerts.map(alertRow).join('') : '<div class="pb small muted">No alerts. Everything is on track.</div>');
    setHtml($('#aterr'), d.territories.map(terrTile).join(''));
    setHtml($('#aact'), bookingTable(d.bookings.filter(b => ACT_ALL.includes(b.status) || b.status === 'BOOKED'), d.riders));
  });
}
function terrTile(t) {
  const pct = Math.min(100, t.load_pct), lvl = t.load_pct >= 90 ? 'crit' : t.load_pct >= 70 ? 'warn' : 'ok';
  return `<div class="tt"><div class="row"><b><i class="sw" style="background:${esc(t.color)}"></i>${esc(t.id)} · ${esc(t.name.split(' · ')[0])}</b><span class="tiny muted">${t.zones.length} zones</span></div>
    <div class="small">${t.rider_name ? esc(t.rider_name) + ` <span class="tiny muted">${esc(t.rider_status || '')}</span>` : '<span class="pill amber">No rider</span>'}${t.second_name && t.peak_now ? ` + ${esc(t.second_name)} <span class="tiny muted">peak</span>` : ''}</div>
    <div class="meter ${lvl}" title="${t.booked_today} of ${t.capacity_today} visits booked today"><div style="width:${pct}%"></div></div><div class="tiny muted">${t.booked_today} of ${t.capacity_today} visits booked today · ${t.active_now} active now</div></div>`;
}
function bookingTable(rows, riders, all) {
  if (!rows.length) return '<div class="pb small muted">Nothing here.</div>';
  return `<table class="tbl"><thead><tr><th>Booking</th><th>Type</th><th>Patient / customer</th><th>Area</th><th>Lab / from</th><th>Slot</th><th>Status</th><th>Payment</th><th>Rider</th><th>Deadline</th><th></th></tr></thead><tbody>
  ${rows.map(b => `<tr><td><b>${esc(b.code)}</b><div class="tiny muted">${fmtDT(b.created)}</div></td><td class="small">${esc(typeLabel(b))}${b.type !== 'home' ? ' · ' + esc(b.vehicle) : ''}${b.cold_chain ? ' · cold' : ''}</td>
    <td>${esc(b.patient_name)}</td><td class="small">${esc(b.sector || '')}<div class="tiny muted">${esc(b.zone_id || '')}</div></td><td class="small">${esc(b.type === 'delivery' ? b.pickup_name : b.lab ? b.lab.name : '')}</td><td class="small nowrap">${b.slot_date ? fmtDate(b.slot_date) : '—'}<div class="tiny muted">${esc(b.slot || '')}</div></td>
    <td>${pill(b.status, b.type)}${b.refund_status === 'pending' ? '<div class="tiny"><span class="pill amber">Refund due</span></div>' : ''}</td><td>${b.type === 'delivery' ? (b.cod_amount ? 'COD ' + rupee(b.cod_amount) : 'Credit') : payPill(b.pay_status)}<div class="tiny muted">${b.amount ? rupee(b.amount) : ''}</div></td><td style="min-width:180px">${assignSelect(b, riders)}</td>
    <td class="small nowrap">${['COLLECTED', 'TO_LAB', 'OUT_FOR_DELIVERY'].includes(b.status) ? esc(slaText(b)) : ''}</td>
    <td class="nowrap">${b.pay_status === 'verifying' ? `<button class="btn sm" onclick="approvePay(${b.id})">Approve UPI</button> <button class="btn sm ghost" onclick="rejectPay(${b.id})">Not found</button>` : ''}${b.status === 'UNREACHABLE' ? `<button class="btn sm ghost" onclick="followup(${b.id},'confirmed')">Reached</button>` : ''}
      <button class="btn sm plain" onclick="eventsModal(${b.id})">Details</button></td></tr>`).join('')}</tbody></table>`;
}
function alertRow(a) {
  const b = a.booking_id && S.adm ? S.adm.bookings.find(x => x.id === a.booking_id) : null;
  let acts = '';
  if (a.kind === 'payment') acts = `<button class="btn sm" onclick="approvePay(${a.booking_id})">Bank matched · approve</button><button class="btn sm ghost" onclick="rejectPay(${a.booking_id})">Not in statement</button>`;
  if (a.kind === 'unreachable') acts = `<button class="btn sm" onclick="followup(${a.booking_id},'confirmed')">Reached · confirmed</button><button class="btn sm ghost" onclick="followup(${a.booking_id},'cancel')">Cancel booking</button>`;
  if (['norider', 'sla'].includes(a.kind) && b) acts = `<div style="min-width:240px">${assignSelect(b, S.adm.riders)}</div>`;
  if (a.kind === 'failed') acts = `<button class="btn sm ghost" onclick="eventsModal(${a.booking_id})">Details</button>`;
  if (a.kind === 'refund') acts = `<a class="btn sm" href="#/admin/finance">Open refunds</a>`;
  if (a.kind === 'rider_app') acts = `<a class="btn sm" href="#/admin/riders">Review</a>`;
  if (a.kind === 'territory') acts = `<a class="btn sm" href="#/admin/zones">Assign a rider</a>`;
  if (a.alert_id) acts += `<button class="btn sm ghost" onclick="resolveAlert(${a.alert_id})">Resolve</button>`;
  if (a.kind === 'stale') acts = `<button class="btn sm ghost" onclick="riderStatus(${a.rider_id},'offline')">Mark off duty</button>`;
  return `<div class="alert"><span class="d ${a.level}" aria-label="${a.level}"></span><div class="grow"><b>${esc(a.text)}</b><div class="small muted">${esc(a.sub || '')}</div>${acts ? `<div class="acts">${acts}</div>` : ''}</div></div>`;
}
async function approvePay(id) { await act(() => api('POST', `/api/admin/bookings/${id}/approve-payment`), 'Payment marked as paid'); }
async function rejectPay(id) { if (await confirmBox('UTR not found?', 'The patient is asked to pay again and the booking waits for payment.', 'Mark as not received')) await act(() => api('POST', `/api/admin/bookings/${id}/reject-payment`), 'Patient asked to pay again'); }
async function followup(id, result) { await act(() => api('POST', `/api/admin/bookings/${id}/followup`, { result }), result === 'confirmed' ? 'Confirmed; rider can start' : 'Booking cancelled'); }
async function resolveAlert(id) { await act(() => api('POST', `/api/admin/alerts/${id}/resolve`), 'Resolved'); }
async function riderStatus(id, s) { await act(() => api('POST', `/api/admin/riders/${id}/status`, { status: s }), 'Rider status updated'); }
async function eventsModal(id) {
  const b = await act(() => api('GET', '/api/bookings/' + id)); if (!b) return;
  modal(`<div class="row"><h3>${esc(b.code)} · ${esc(typeLabel(b))}</h3>${pill(b.status, b.type)}</div><div class="small muted mb">${esc(b.patient_name)} · ${esc(b.type === 'delivery' ? b.drop_addr || '' : b.addr + ', ' + b.sector)} · zone ${esc(b.zone_id || '—')}</div>
    <div class="kv">${b.type === 'home' ? `<div>Tests</div><div>${esc(testsText(b))}</div><div>Contact</div><div>${esc(b.contact_main || '')}${b.contact_alt ? ' · alt ' + esc(b.contact_alt) : ''}</div>` : `<div>Items</div><div>${esc(itemsText(b) || '—')}</div>`}
    <div>Rider</div><div>${esc(b.rider ? b.rider.name : '—')}</div><div>Payment</div><div>${esc(PAY_M[b.pay_method] || b.pay_method || '')} · ${esc(b.pay_status || '')} ${b.amount ? rupee(b.amount) : ''}${b.utr ? ' · UTR ' + esc(b.utr) : ''}</div>
    ${b.box_id ? `<div>Box</div><div>${esc(b.box_id)} · rider ${b.tubes ?? '—'} / lab ${b.lab_tubes ?? '—'}</div>` : ''}${b.cancel_reason ? `<div>Cancelled</div><div>${esc(b.cancel_reason)}</div>` : ''}</div>
    <div class="sec">Activity</div><div class="log">${b.events.map(e => `<div><span>${fmtTime(e.ts)}</span><span>${esc(e.text)}</span></div>`).join('')}</div>
    <div class="row gap mt wrap">${b.photo_url ? `<a class="btn sm ghost" href="${esc(b.photo_url)}" target="_blank" rel="noopener">Box photo</a>` : ''}${b.pod_photo_url ? `<a class="btn sm ghost" href="${esc(b.pod_photo_url)}" target="_blank" rel="noopener">Delivery photo</a>` : ''}${b.prescription_url ? `<a class="btn sm ghost" href="${esc(b.prescription_url)}" target="_blank" rel="noopener">Prescription</a>` : ''}${b.report_url ? `<a class="btn sm ghost" href="${esc(b.report_url)}" target="_blank" rel="noopener">Report</a>` : ''}${b.track_url ? `<a class="btn sm ghost" href="${esc(b.track_url)}" target="_blank" rel="noopener">Tracking page</a>` : ''}
      ${!['DELIVERED', 'REPORT_READY', 'CANCELLED', 'RETURNED', 'COLLECTED', 'TO_LAB', 'OUT_FOR_DELIVERY', 'AT_DROP'].includes(b.status) ? `<button class="btn sm ghost danger" onclick="adminCancel(${b.id})">Cancel booking</button>` : ''}<button class="btn sm" onclick="closeModal()">Close</button></div>`, { wide: true, nofocus: true });
}
async function adminCancel(id) {
  const reason = await promptBox('Cancel this booking?', 'Reason (shown to the patient)', { options: ['Patient asked to cancel', 'Address not serviceable', 'Duplicate booking', 'Lab unavailable', 'Other'], yes: 'Cancel booking', cls: 'red' });
  if (reason != null) await act(() => api('POST', `/api/admin/bookings/${id}/cancel`, { reason }), 'Cancelled');
}
async function summary() {
  const s = await act(() => api('GET', '/api/admin/summary'));
  if (!s || !$('#asum')) return;
  $('#asum').innerHTML = `<div class="card mb"><div class="row"><b>Daily summary · ${esc(s.generated)}</b><button class="btn sm plain" onclick="speak()">${icon('play')} Listen</button></div><p class="small mt" id="sumtxt">${esc(s.text)}</p>
    <div class="tiny muted">Written only from recorded facts. It can also go out every evening as an SMS or WhatsApp message to the owners.</div></div>`;
}
function speak() { try { const u = new SpeechSynthesisUtterance($('#sumtxt').textContent); u.lang = 'en-IN'; speechSynthesis.cancel(); speechSynthesis.speak(u); } catch (e) { toast('Voice not supported in this browser', 'err'); } }

/* ------------------------------------------------------------ zones and the riders plan */
async function adminZones() {
  const d = await act(() => api('GET', '/api/admin/zones')); if (!d) return;
  S.zd = d; S.zmode = null; S.zsel = new Set(); S.preview = null;
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Zones and riders plan</h1><div class="muted">${d.zones.length} hexagon zones, ${d.zone_width_km} km across. A territory is a group of neighbouring zones served by one rider. Bookings go to the territory rider first, then to neighbouring territories, nearest first.</div></div></div>
    <div id="zsum"></div>
    <div class="grid2 zgrid"><div class="panel"><div class="ph"><span id="zmapt">Current territories</span><div class="row gap"><button class="btn sm ghost" id="zsplit" onclick="zMode('split')">Split: new territory</button><button class="btn sm ghost" id="zadd" onclick="zMode('add')">Add zone</button></div></div>
      <div id="zbar" class="zbar hide"></div><div id="zmap" class="map tall flat"></div></div>
      <div class="panel"><div class="ph">Coverage plans</div><div class="pb" id="zplans"></div></div></div>
    <div class="panel mt"><div class="ph">Territories</div><div class="scroll-x" id="zterr"></div></div>`;
  mkMap('zmap', GGN, 12);
  renderZones();
}
function planStats(k, zonesCount) {
  const per = S.zd.slot_capacity, slots = S.zd.slots_per_day;
  const area = zonesCount * 3 * Math.sqrt(3) / 2 * Math.pow(S.zd.zone_width_km / Math.sqrt(3), 2);
  const perRider = area / k, radius = Math.sqrt(perRider / Math.PI);
  return { area: Math.round(area), perRider: Math.round(perRider), radius: radius.toFixed(1), mins: Math.round(radius * 1.35 / 22 * 60 + 2), perSlot: k * per, perDay: k * per * slots };
}
function renderZones() {
  const d = S.zd, nT = d.territories.length, collectors = d.collectors;
  const assigned = d.territories.filter(t => t.rider_id).length;
  const st = planStats(nT, d.zones.filter(z => z.active).length);
  $('#zsum').innerHTML = `<div class="kpis"><div class="kpi"><div class="l">Territories (riders needed)</div><div class="v">${nT}</div><div class="tiny muted">${assigned} with a rider</div></div>
    <div class="kpi"><div class="l">Area covered</div><div class="v">${st.area} km²</div><div class="tiny muted">about ${st.perRider} km² per rider</div></div>
    <div class="kpi"><div class="l">Typical ride to a patient</div><div class="v">${st.mins} min</div><div class="tiny muted">from the territory centre, ${st.radius} km average</div></div>
    <div class="kpi"><div class="l">Capacity per hourly slot</div><div class="v">${st.perSlot}</div><div class="tiny muted">${d.slot_capacity} visits per rider per slot</div></div>
    <div class="kpi good"><div class="l">Capacity per day</div><div class="v">${st.perDay}</div><div class="tiny muted">${d.slots_per_day} slots a day</div></div></div>`;
  const cur = String(d.current_plan);
  $('#zplans').innerHTML = d.plans.map(p => { const s = planStats(p.k, d.zones.length); const on = cur === String(p.k);
    return `<div class="plan ${on ? 'on' : ''} ${S.preview === p.k ? 'pv' : ''}"><div class="row"><b>${p.k} riders${p.k === 5 ? ' · start' : p.k === 27 ? ' · one per zone' : ''}</b>${on ? '<span class="pill green">Current</span>' : ''}</div>
      <div class="tiny muted">${s.perRider} km² each · about ${s.mins} min ride · ${s.perDay} visits a day</div>
      <div class="row gap mt"><button class="btn sm ghost" onclick="previewPlan(${p.k})">${S.preview === p.k ? 'Previewing' : 'Preview on map'}</button>${on || !isSuper() ? '' : `<button class="btn sm" onclick="applyPlan(${p.k})">Switch to this plan</button>`}</div></div>`; }).join('') +
    `<p class="tiny muted mt">When a territory is busy above 75% of its slots for two weeks, or visits start arriving late, move to the next plan: territories split and the new riders are assigned here. Riders already working keep the territory around their base.</p>`;
  $('#zterr').innerHTML = `<table class="tbl"><thead><tr><th>Territory</th><th>Zones</th><th>Area</th><th>Rider</th><th>Peak support rider</th><th>Peak hours</th><th>Today</th><th>Neighbours</th><th></th></tr></thead><tbody>
    ${d.territories.map(t => `<tr><td><b><i class="sw" style="background:${esc(t.color)}"></i>${esc(t.id)}</b> <input class="in inl nm" value="${esc(t.name)}" onchange="terrSave('${t.id}',{name:this.value})" aria-label="Territory name" ${isSuper() ? '' : 'disabled'}></td>
      <td class="small">${t.zones.join(', ')}</td><td class="small">${t.area_km2} km²</td>
      <td><select class="in" onchange="terrSave('${t.id}',{rider_id:this.value})" aria-label="Rider" ${isSuper() ? '' : 'disabled'}><option value="">No rider (neighbours cover)</option>${collectors.map(r => `<option value="${r.id}" ${r.id === t.rider_id ? 'selected' : ''}>${esc(r.name)}${r.territory_id && r.territory_id !== t.id ? ' (now ' + r.territory_id + ')' : ''}</option>`).join('')}</select></td>
      <td><select class="in" onchange="terrSave('${t.id}',{second_rider_id:this.value})" aria-label="Peak support rider" ${isSuper() ? '' : 'disabled'}><option value="">None</option>${collectors.filter(r => r.id !== t.rider_id).map(r => `<option value="${r.id}" ${r.id === t.second_rider_id ? 'selected' : ''}>${esc(r.name)}</option>`).join('')}</select></td>
      <td class="nowrap"><input class="in inl t" type="time" value="${esc(t.peak_start)}" onchange="terrSave('${t.id}',{peak_start:this.value})" aria-label="Peak from" ${isSuper() ? '' : 'disabled'}>–<input class="in inl t" type="time" value="${esc(t.peak_end)}" onchange="terrSave('${t.id}',{peak_end:this.value})" aria-label="Peak to" ${isSuper() ? '' : 'disabled'}></td>
      <td style="min-width:140px"><div class="meter ${t.load_pct >= 90 ? 'crit' : t.load_pct >= 70 ? 'warn' : 'ok'}"><div style="width:${Math.min(100, t.load_pct)}%"></div></div><div class="tiny muted">${t.booked_today}/${t.capacity_today} visits</div></td>
      <td class="small">${t.neighbours.join(', ') || '—'}</td>
      <td>${isSuper() && nT > 1 ? `<select class="in" onchange="terrMerge('${t.id}',this.value)" aria-label="Merge"><option value="">Merge into…</option>${d.territories.filter(o => o.id !== t.id && t.neighbours.includes(o.id)).map(o => `<option>${o.id}</option>`).join('')}</select>` : ''}</td></tr>`).join('')}</tbody></table>`;
  drawZoneMap();
}
function drawZoneMap() {
  const d = S.zd;
  const items = d.collectors.length ? [] : [];
  drawMap('zmap', items, null);
  let opts = { onZone: zoneClick, selected: S.zsel };
  if (S.preview) {
    const plan = d.plans.find(p => p.k === S.preview); const asg = {}; const col = {};
    plan.territories.forEach(t => { t.zones.forEach(z => { asg[z] = t.id; col[z] = t.color; }); });
    opts = { ...opts, assign: asg, colorOf: z => col[z.id] || '#9AA5AE' };
    $('#zmapt').textContent = `Preview: ${S.preview} riders`;
  } else {
    const tc = {}; d.territories.forEach(t => { tc[t.id] = t.color; });
    opts.colorOf = z => tc[z.territory_id] || '#9AA5AE';
    $('#zmapt').textContent = S.zmode === 'split' ? 'Click zones for the new territory' : S.zmode === 'add' ? 'Click an empty spot next to a zone' : 'Current territories';
  }
  zoneLayers('zmap', d.zones, opts);
  if (!S.fitted.zmapZ) { S.maps.zmap.fitBounds(d.zones.flatMap(z => z.corners), { padding: [8, 8] }); S.fitted.zmapZ = true; }
  if (S.adm || true) api('GET', '/api/admin/dashboard').then(a => {
    if (!S.layers.zmap) return;
    a.riders.filter(r => r.skill === 'collector' && r.status !== 'offline').forEach(r => L.marker([r.lat, r.lng], { icon: dotIcon(RCOL(r), initials(r.name)), zIndexOffset: 600 }).bindTooltip(`${r.name} · ${r.territory_id || 'no territory'} · ${r.status}`).addTo(S.layers.zmap));
  }).catch(() => {});
}
function previewPlan(k) { S.preview = S.preview === k ? null : k; S.zmode = null; renderZones(); }
async function applyPlan(k) {
  if (!await confirmBox(`Switch to the ${k}-rider plan?`, `Territories are redrawn into ${k}. Riders already working keep the territory around their base; new territories show “No rider” until you assign one, and their neighbours cover them meanwhile.`, 'Switch plan', '')) return;
  const d = await act(() => api('POST', '/api/admin/coverage-plan', { k }), `Now running ${k} territories`);
  if (d) { S.zd = d; S.preview = null; S.cfg = await api('GET', '/api/config'); renderZones(); }
}
function zMode(m) {
  S.zmode = S.zmode === m ? null : m; S.zsel = new Set(); S.preview = null;
  $('#zsplit').classList.toggle('on', S.zmode === 'split'); $('#zadd').classList.toggle('on', S.zmode === 'add');
  const bar = $('#zbar');
  bar.classList.toggle('hide', !S.zmode);
  if (S.zmode === 'split') bar.innerHTML = `<span class="small">Select neighbouring zones, then create the territory.</span><select class="in" id="zsr" aria-label="Rider"><option value="">Rider (optional)</option>${S.zd.collectors.map(r => `<option value="${r.id}">${esc(r.name)}</option>`).join('')}</select><input class="in" id="zsn" placeholder="Name (optional)" aria-label="Territory name"><button class="btn sm" onclick="splitCreate()">Create territory</button><button class="btn sm plain" onclick="zMode('split')">Cancel</button>`;
  if (S.zmode === 'add') {
    bar.innerHTML = '<span class="small">Click on the map just outside the current zones (for example towards Dwarka Expressway or Sohna) to add a new zone there.</span><button class="btn sm plain" onclick="zMode(\'add\')">Done</button>';
    S.maps.zmap.once('click', async e => { if (S.zmode !== 'add') return; const r = await act(() => api('POST', '/api/admin/zones', { lat: e.latlng.lat, lng: e.latlng.lng }), 'Zone added'); if (r) { S.zd = await api('GET', '/api/admin/zones'); S.cfg = await api('GET', '/api/config'); S.zmode = null; renderZones(); } });
  }
  renderZones();
  if (S.zmode) bar.classList.remove('hide');
}
function zoneClick(z) {
  if (S.zmode === 'split') { if (S.zsel.has(z.id)) S.zsel.delete(z.id); else S.zsel.add(z.id); drawZoneMap(); return; }
  if (S.zmode === 'add') return;
  const d = S.zd;
  modal(`<h3>${esc(z.id)} · ${esc(z.name)}</h3><div class="kv"><div>Territory</div><div>${esc(z.territory_id || '—')}</div><div>Today</div><div>${z.booked_today} home visits</div><div>Last 30 days</div><div>${z.last30} home visits</div></div>
    ${isSuper() ? `<label class="f" for="zt">Move to territory</label><select class="in" id="zt">${d.territories.map(t => `<option ${t.id === z.territory_id ? 'selected' : ''} value="${t.id}">${esc(t.id)} · ${esc(t.name)}</option>`).join('')}</select>
    <label class="f" for="zn">Zone name</label><input class="in" id="zn" value="${esc(z.name)}">
    <label class="chk mt"><input type="checkbox" id="za" ${z.active ? 'checked' : ''}><div>Bookings allowed in this zone</div></label>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Close</button><button class="btn" id="zsave">Save</button></div>` : '<button class="btn block mt" onclick="closeModal()">Close</button>'}`);
  const sv = $('#zsave');
  if (sv) sv.onclick = async () => {
    if (await act(() => api('POST', '/api/admin/zones/' + z.id, { territory_id: $('#zt').value, name: $('#zn').value, active: $('#za').checked }), 'Zone saved')) { closeModal(); S.zd = await api('GET', '/api/admin/zones'); S.cfg = await api('GET', '/api/config'); renderZones(); }
  };
}
async function splitCreate() {
  if (!S.zsel.size) return toast('Click the zones for the new territory first', 'err');
  const r = await act(() => api('POST', '/api/admin/territories', { zones: [...S.zsel], rider_id: $('#zsr').value || null, name: $('#zsn').value }));
  if (r) { toast(`Territory ${r.territory_id} created`); S.zd = await api('GET', '/api/admin/zones'); S.cfg = await api('GET', '/api/config'); S.zmode = null; S.zsel = new Set(); renderZones(); $('#zbar').classList.add('hide'); }
}
async function terrSave(tid, body) {
  if (await act(() => api('POST', '/api/admin/territories/' + tid, body), 'Saved')) { S.zd = await api('GET', '/api/admin/zones'); S.cfg = await api('GET', '/api/config'); renderZones(); }
}
async function terrMerge(tid, into) {
  if (!into) return;
  if (!await confirmBox(`Merge ${tid} into ${into}?`, `All zones of ${tid} move to ${into} and its rider becomes free to assign elsewhere.`, 'Merge', '')) { renderZones(); return; }
  if (await act(() => api('POST', `/api/admin/territories/${tid}/merge`, { into }), 'Merged')) { S.zd = await api('GET', '/api/admin/zones'); S.cfg = await api('GET', '/api/config'); renderZones(); }
}

/* ------------------------------------------------------------ bookings */
function adminBookings() {
  S.bf = S.bf || { type: '', status: 'open', territory: '', days: 2, search: '' };
  const f = S.bf;
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Bookings and deliveries</h1><div class="muted">Assign or reassign any job, approve UPI payments, follow up and see the activity log</div></div>
    <a class="btn ghost" id="bexp" href="#">Export CSV</a></div>
    <div class="filters"><select class="in" id="bft" aria-label="Type"><option value="">All types</option><option value="home">Home collection</option><option value="transport">Clinic pickup</option><option value="delivery">Medicine delivery</option></select>
      <select class="in" id="bfs" aria-label="Status"><option value="open">Open</option><option value="">All statuses</option>${Object.keys(ST_D).concat(['REPORT_READY', 'SAMPLE_REJECTED', 'RECOLLECT_PENDING']).filter((v, i, a) => a.indexOf(v) === i).map(s => `<option value="${s}">${esc((ST_D[s] || ST[s])[0])}</option>`).join('')}</select>
      <select class="in" id="bfr" aria-label="Territory"><option value="">All territories</option>${(S.cfg.territories || []).map(t => `<option value="${t.id}">${esc(t.id)} · ${esc(t.name.split(' · ')[0])}</option>`).join('')}</select>
      <select class="in" id="bfd" aria-label="Period"><option value="1">Today</option><option value="2">Today and yesterday</option><option value="7">Last 7 days</option><option value="30">Last 30 days</option></select>
      <input class="in grow" id="bfq" placeholder="Search code, name, phone, box or invoice" aria-label="Search"></div>
    <div class="panel"><div class="scroll-x" id="abk">Loading…</div></div>`;
  $('#bft').value = f.type; $('#bfs').value = f.status; $('#bfr').value = f.territory; $('#bfd').value = f.days; $('#bfq').value = f.search;
  ['bft', 'bfs', 'bfr', 'bfd'].forEach(i => { $('#' + i).onchange = () => { f.type = $('#bft').value; f.status = $('#bfs').value; f.territory = $('#bfr').value; f.days = $('#bfd').value; load(); }; });
  $('#bfq').oninput = () => { clearTimeout(S.keys.bq); S.keys.bq = setTimeout(() => { f.search = $('#bfq').value; load(); }, 350); };
  $('#bexp').onclick = e => { e.preventDefault(); window.open(`/api/admin/export/bookings.csv?days=${Math.max(7, f.days)}&t=${S.token}`); };
  let riders = [];
  const load = async () => {
    const qs = new URLSearchParams({ type: f.type, status: f.status, territory: f.territory, days: f.days, search: f.search });
    const [rows, d] = await Promise.all([api('GET', '/api/admin/bookings?' + qs).catch(() => null), riders.length ? null : api('GET', '/api/admin/dashboard').catch(() => null)]);
    if (d) { riders = d.riders; S.adm = d; }
    if (rows && $('#abk')) $('#abk').innerHTML = `<div class="pb tiny muted">${rows.length} shown${rows.length >= 400 ? ' (first 400)' : ''}</div>` + bookingTable(rows, riders, true);
  };
  every(6000, load);
}

/* ------------------------------------------------------------ riders */
async function adminRiders() {
  const load = async () => { const d = await api('GET', '/api/admin/riders').catch(() => null); if (!d || !$('#adm')) return; S.rd = d; draw(d); };
  const draw = d => {
    $('#adm').innerHTML = `<div class="d-head"><div><h1>Riders</h1><div class="muted">Status, last update, territory, jobs, kilometres, earnings, cash and documents</div></div>
      <div class="row gap"><a class="btn ghost" href="#" onclick="event.preventDefault();window.open('/api/admin/export/riders.csv?t='+S.token)">Export CSV</a>${isSuper() ? '<button class="btn" onclick="riderModal()">+ Add rider</button>' : ''}</div></div>
      ${d.applications.filter(a => a.status === 'pending').length ? `<div class="panel mb"><div class="ph">New applications</div>${d.applications.filter(a => a.status === 'pending').map(a => `<div class="alert"><span class="d info"></span><div class="grow"><b>${esc(a.name)} · ${esc(SKILL[a.skill] || a.skill)}</b>
        <div class="small muted">${esc(a.phone)} · ${esc(a.vehicle)} ${esc(a.vehicle_no || '')} · lives in ${esc(a.area || '—')} · applied ${fmtDT(a.created)}</div>
        <div class="small">${Object.entries(a.docs).map(([k, v]) => v === 'sample' ? `${esc(k)} ✓ <span class="tiny muted">(sample)</span>` : `<a href="${esc(v)}" target="_blank" rel="noopener">${esc(k)}</a>`).join(' · ')}</div>
        ${isSuper() ? `<div class="acts"><button class="btn sm" onclick="approveApp(${a.id},${jsArg(a.skill)})">Approve</button><button class="btn sm ghost" onclick="rejectApp(${a.id})">Reject</button></div>` : ''}</div></div>`).join('')}</div>` : ''}
      <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Rider</th><th>Role</th><th>Territory</th><th>Pay</th><th>Status</th><th>Last update</th><th>Active</th><th>Today</th><th>Km</th><th>Earned today</th><th>Unpaid</th><th>Cash held</th><th>Rating</th><th>Documents</th><th></th></tr></thead><tbody>
        ${d.riders.map(r => `<tr><td><b>${esc(r.name)}</b><div class="tiny muted">${esc(r.phone)} · ${esc(r.vehicle)} ${esc(r.vehicle_no || '')}</div></td><td class="small">${esc(SKILL[r.skill])}</td><td>${esc(r.territory_id || '—')}</td>
          <td class="small">${r.pay_type === 'freelancer' ? `₹${r.rate}/km + ₹${r.per_job}/job` : `Salary + ₹${r.rate}/km`}</td>
          <td><select class="in" onchange="riderStatus(${r.id},this.value)" aria-label="Status">${['available', 'break', 'offline'].map(s => `<option value="${s}" ${(r.status === s || (s === 'available' && r.status === 'busy')) ? 'selected' : ''}>${s === 'available' ? (r.status === 'busy' ? 'Busy' : 'Available') : s === 'break' ? 'Break' : 'Off duty'}</option>`).join('')}</select></td>
          <td class="small">${r.mins_since >= 5 ? `<span class="pill amber">${r.mins_since} min ago</span>` : 'Just now'}<div class="tiny muted">${r.gps_mode === 'device' ? 'phone GPS' : 'simulated'}</div></td><td>${r.active_jobs}</td><td>${r.jobs_done}</td><td>${r.km_today.toFixed(1)}</td><td>${rupee(r.earn)}</td>
          <td>${rupee(r.earned)}</td><td>${r.cash_in_hand ? `<b>${rupee(r.cash_in_hand)}</b>` : '—'}</td><td>★ ${r.rating}</td>
          <td class="small">${Object.keys(r.docs || {}).length ? `<button class="btn sm plain" onclick="docsModal(${jsArg(r.name)}, ${jsArg(r.docs)})">${Object.keys(r.docs).length} verified</button>` : '—'}</td>
          <td class="nowrap">${isSuper() ? `<button class="btn sm ghost" onclick="riderModal(${jsArg({ id: r.id, name: r.name, phone: r.phone, email: r.email, skill: r.skill, vehicle: r.vehicle, vehicle_no: r.vehicle_no, pay_type: r.pay_type, rate: r.rate, per_job: r.per_job, territory_id: r.territory_id, can_deliver: r.can_deliver })})">Edit</button> ${r.user_id ? `<button class="btn sm plain" onclick="riderPw(${r.user_id})">${r.has_pw ? 'New password' : 'Make password'}</button> ` : ''}<button class="btn sm plain" onclick="riderActive(${r.id},false)">Deactivate</button>` : ''}</td></tr>`).join('')}</tbody></table></div>
        <div class="pb tiny muted">“Last update” older than 5 minutes is shown as a fact, not as negligence: network, phone battery settings or a device problem can cause it.</div></div>
      ${d.inactive.length ? `<div class="panel mt"><div class="ph">Deactivated</div><div class="pb">${d.inactive.map(r => `<span class="chip">${esc(r.name)}<small>${esc(SKILL[r.skill])}</small>${isSuper() ? `<button class="x" title="Reactivate" onclick="riderActive(${r.id},true)">${icon('refresh')}</button>` : ''}</span>`).join('')}</div></div>` : ''}`;
  };
  await load();
  every(8000, load);
}
function riderModal(r) {
  r = r || { skill: 'collector', pay_type: 'freelancer', rate: 10, per_job: 15, vehicle: 'Bike', can_deliver: 1 };
  const terr = (S.rd ? S.rd.territories : []);
  modal(`<h3>${r.id ? 'Edit rider' : 'Add rider'}</h3>
    <div class="row gap"><div class="grow"><label class="f" for="rn">Name</label><input class="in" id="rn" value="${esc(r.name || '')}"></div><div class="grow"><label class="f" for="rp">Mobile</label><input class="in" id="rp" inputmode="numeric" maxlength="10" value="${esc(r.phone || '')}"></div></div>
    <label class="f" for="re">Email (login codes are sent here)</label><input class="in" id="re" type="email" value="${esc(r.email || '')}">
    <div class="row gap"><div class="grow"><label class="f" for="rs">Role</label><select class="in" id="rs">${Object.entries(SKILL).map(([k, v]) => `<option value="${k}" ${r.skill === k ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
      <div class="grow"><label class="f" for="rt">Territory (collectors)</label><select class="in" id="rt"><option value="">None</option>${terr.map(t => `<option value="${t.id}" ${t.id === r.territory_id ? 'selected' : ''}>${esc(t.id)} · ${esc(t.name)}</option>`).join('')}</select></div></div>
    <div class="row gap"><div class="grow"><label class="f" for="rv">Vehicle</label><select class="in" id="rv">${['Bike', 'Scooter', 'Van'].map(v => `<option ${r.vehicle === v ? 'selected' : ''}>${v}</option>`).join('')}</select></div><div class="grow"><label class="f" for="rvn">Vehicle number</label><input class="in" id="rvn" value="${esc(r.vehicle_no || '')}"></div></div>
    <div class="row gap"><div class="grow"><label class="f" for="rpt">Pay</label><select class="in" id="rpt"><option value="freelancer" ${r.pay_type === 'freelancer' ? 'selected' : ''}>Freelancer: per km + per job</option><option value="salary" ${r.pay_type === 'salary' ? 'selected' : ''}>Salary + fuel per km</option></select></div>
      <div><label class="f" for="rr">₹ per km</label><input class="in" id="rr" style="width:90px" value="${r.rate}"></div><div><label class="f" for="rj">₹ per job</label><input class="in" id="rj" style="width:90px" value="${r.per_job}"></div></div>
    <label class="chk mt"><input type="checkbox" id="rcd" ${r.can_deliver ? 'checked' : ''}><div>Can also take medicine deliveries when free</div></label>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="rsave">Save</button></div>`);
  $('#rsave').onclick = async () => {
    const res = await act(() => api('POST', '/api/admin/riders', { id: r.id, name: $('#rn').value, phone: $('#rp').value, email: $('#re').value, skill: $('#rs').value, territory_id: $('#rt').value, vehicle: $('#rv').value, vehicle_no: $('#rvn').value, pay_type: $('#rpt').value, rate: $('#rr').value, per_job: $('#rj').value, can_deliver: $('#rcd').checked }), 'Saved');
    if (res) { closeModal(); route(); if (res.new && res.user_id) riderPw(res.user_id, true); }   // a new rider needs his login at once
  };
}
// a rider logs in to the app with his mobile number and this password; it is shown once
async function riderPw(uid, fresh) {
  if (!fresh && !await confirmBox('Make a new password?', 'The old password stops working at once. The new one is shown once, and emailed if the rider has an email.', 'Make password', 'green')) return;
  const r = await act(() => api('POST', `/api/admin/users/${uid}/password`)); if (r) showPassword(r);
}
function docsModal(name, docs) {
  modal(`<h3>Documents · ${esc(name)}</h3><div class="col">${Object.entries(docs).map(([k, v]) => `<div class="row"><span>${esc(k)}</span>${v === 'sample' ? '<span class="pill green">Verified · sample</span>' : `<a class="btn sm ghost" href="${esc(v)}" target="_blank" rel="noopener">Open</a>`}</div>`).join('')}</div><button class="btn block mt" onclick="closeModal()">Close</button>`, { nofocus: true });
}
async function riderActive(id, on) { if (on || await confirmBox('Deactivate this rider?', 'They can no longer log in or get jobs. Their territory shows “No rider” until you assign someone.', 'Deactivate')) { await act(() => api('POST', `/api/admin/riders/${id}/active`, { active: on }), on ? 'Reactivated' : 'Deactivated'); route(); } }
async function approveApp(id, skill) {
  const terr = (S.rd ? S.rd.territories : []);
  modal(`<h3>Approve application</h3><p class="small muted">Approve after the documents are checked and the training is done. The rider gets a login: their mobile number and a password, shown once here and emailed if they gave an email.</p>
    ${skill === 'collector' ? `<label class="f" for="at">Territory</label><select class="in" id="at"><option value="">Assign later</option>${terr.map(t => `<option value="${t.id}">${esc(t.id)} · ${esc(t.name)}</option>`).join('')}</select>` : ''}
    <div class="row gap"><div class="grow"><label class="f" for="ap">Pay</label><select class="in" id="ap"><option value="freelancer">Freelancer</option><option value="salary">Salary</option></select></div><div><label class="f" for="ar">₹ per km</label><input class="in" id="ar" style="width:90px" value="${skill === 'driver' ? 3 : 10}"></div></div>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn green" id="asave">Approve</button></div>`);
  $('#asave').onclick = async () => {
    const r = await act(() => api('POST', `/api/admin/rider-apps/${id}/approve`, { territory_id: $('#at') ? $('#at').value : '', pay_type: $('#ap').value, rate: $('#ar').value }), 'Rider approved');
    if (!r) return;
    modal(`<h3>Login for ${esc(r.name)}</h3><p class="small">User ID: <b>${esc(r.phone)}</b> · password:</p><div class="big-code" style="font-size:26px;letter-spacing:2px">${esc(r.password)}</div>
      <p class="small muted mt">Give it to the rider privately. It is not shown again; make a new one from the rider's page if it is lost.</p><button class="btn block mt" onclick="closeModal();route()">Done</button>`, { sticky: true });
  };
}
async function rejectApp(id) { const note = await promptBox('Reject application', 'Reason (kept on record)', { yes: 'Reject', cls: 'red' }); if (note != null && await act(() => api('POST', `/api/admin/rider-apps/${id}/reject`, { note }), 'Rejected')) route(); }

/* ------------------------------------------------------------ labs and partners */
async function adminPartners() {
  const d = await act(() => api('GET', '/api/admin/partners')); if (!d) return;
  S.pd = d;
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Labs and partners</h1><div class="muted">Partner labs, clinic pickup points and medicine distributors on the network</div></div></div>
    <div class="panel"><div class="ph">Partner labs${isSuper() ? '<button class="btn sm" onclick="labModal()">+ Add lab</button>' : ''}</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Lab</th><th>Area</th><th>Accreditation</th><th>Commission</th><th>Tests listed</th><th>Last 30 days</th><th>Logins</th><th>Status</th><th></th></tr></thead><tbody>
      ${d.labs.map(l => `<tr><td><b>${esc(l.name)}</b><div class="tiny muted">${esc(l.address)}</div></td><td>${esc(l.sector)}</td><td>${esc(l.accreditation || '—')}</td><td>${l.commission_pct}%</td><td>${l.tests}</td><td>${l.month}</td>
        <td class="small">${l.users.map(u => esc(u.phone)).join(', ') || '—'}</td><td>${l.active ? '<span class="pill green">Active</span>' : '<span class="pill grey">Paused</span>'}</td><td>${isSuper() ? `<button class="btn sm ghost" onclick="labModal(${jsArg(l)})">Edit</button>` : ''}</td></tr>`).join('')}</tbody></table></div></div>
    <div class="grid2 mt"><div class="panel"><div class="ph">Clinic pickup points${isSuper() ? '<button class="btn sm" onclick="clinicModal()">+ Add</button>' : ''}</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Name</th><th>Area</th><th>Phone</th><th></th></tr></thead><tbody>
      ${d.clinics.map(c => `<tr><td><b>${esc(c.name)}</b>${c.active ? '' : ' <span class="pill grey">off</span>'}</td><td>${esc(c.sector)}</td><td class="small">${esc(c.phone || '')}</td><td>${isSuper() ? `<button class="btn sm ghost" onclick="clinicModal(${jsArg(c)})">Edit</button>` : ''}</td></tr>`).join('')}</tbody></table></div></div>
    <div class="panel"><div class="ph">Distributors and pharmacies${isSuper() ? '<button class="btn sm" onclick="distModal()">+ Add</button>' : ''}</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Name</th><th>Warehouse</th><th>Fees</th><th>30 days</th><th></th></tr></thead><tbody>
      ${d.distributors.map(x => `<tr><td><b>${esc(x.name)}</b>${x.retail ? ' <span class="pill teal">Pharmacy</span>' : ''}<div class="tiny muted">${esc(x.gst || '')}${x.email ? ' · ' + esc(x.email) : ''}</div></td><td class="small">${esc(x.sector)}</td><td class="small">${rupee(x.fee_base)} + ${rupee(x.fee_per_km)}/km after 3 km · cold ${rupee(x.cold_fee)}</td><td>${x.month}</td><td>${isSuper() ? `<button class="btn sm ghost" onclick="distModal(${jsArg(x)})">Edit</button>` : ''}</td></tr>`).join('')}</tbody></table></div></div></div><div id="v5pw"></div>`;
  partnerExtras('#v5pw');
}
function placeModal(title, fields, r, url, extra = {}) {
  modal(`<h3>${esc(title)}</h3>${fields}<label class="f">Location on map</label><div id="pickmap" class="map" style="height:220px"></div><div id="plc" class="small muted mt">${r.lat ? esc(r.sector || '') : 'Tap the map to drop a pin.'}</div>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="psave">Save</button></div>`, { wide: true });
  let pin = r.lat ? { lat: r.lat, lng: r.lng } : null;
  setTimeout(() => pickLocation('pickmap', r.lat ? [r.lat, r.lng] : null, async (lat, lng) => { pin = { lat, lng }; const sv = await api('GET', `/api/serviceable?lat=${lat}&lng=${lng}`).catch(() => null); if (sv) $('#plc').textContent = sv.sector + (sv.ok ? ' · zone ' + sv.zone_id : ' · outside the zones'); }), 60);
  $('#psave').onclick = async () => {
    if (!pin) return toast('Drop a pin on the map', 'err');
    const body = { id: r.id, lat: pin.lat, lng: pin.lng }; $$('#modal [data-k]').forEach(i => { body[i.dataset.k] = i.type === 'checkbox' ? i.checked : i.value; });
    if (await act(() => api('POST', url, body), 'Saved')) { closeModal(); route(); }
  };
}
const fld = (k, label, v, attrs = '') => `<label class="f" for="f_${k}">${esc(label)}</label><input class="in" id="f_${k}" data-k="${k}" value="${esc(v ?? '')}" ${attrs}>`;
function labModal(l) { l = l || { commission_pct: 15, active: 1 }; placeModal(l.id ? 'Edit lab' : 'Add lab', fld('name', 'Lab name', l.name) + fld('address', 'Address', l.address) + `<div class="row gap"><div class="grow">${fld('phone', 'Phone', l.phone)}</div><div class="grow">${fld('accreditation', 'Accreditation', l.accreditation, 'placeholder="NABL"')}</div><div>${fld('commission_pct', 'Commission %', l.commission_pct, 'style="width:100px"')}</div></div>` + `<div class="row gap"><div class="grow">${fld('email', 'Email for login codes and alerts', l.email, 'type="email"')}</div>${l.id ? '' : `<div class="grow">${fld('user_phone', 'Front-desk login mobile', '', 'inputmode="numeric" maxlength="10"')}</div>`}</div>` + `<label class="chk mt"><input type="checkbox" data-k="active" ${l.active ? 'checked' : ''}><div>Active (shown to patients)</div></label>`, l, '/api/admin/labs'); }
function clinicModal(c) { c = c || { active: 1 }; placeModal(c.id ? 'Edit pickup point' : 'Add pickup point', fld('name', 'Name', c.name) + fld('phone', 'Phone', c.phone) + `<label class="chk mt"><input type="checkbox" data-k="active" ${c.active ? 'checked' : ''}><div>Active</div></label>`, c, '/api/admin/clinics'); }
function distModal(x) { x = x || { fee_base: 60, fee_per_km: 8, cold_fee: 40, active: 1 }; placeModal(x.id ? 'Edit distributor' : 'Add distributor', fld('name', 'Name', x.name) + fld('address', 'Warehouse address', x.address) + `<div class="row gap"><div class="grow">${fld('phone', 'Phone', x.phone)}</div><div class="grow">${fld('gst', 'GST number', x.gst)}</div></div><div class="row gap"><div>${fld('fee_base', 'Base fee ₹', x.fee_base, 'style="width:100px"')}</div><div>${fld('fee_per_km', '₹ per km after 3 km', x.fee_per_km, 'style="width:100px"')}</div><div>${fld('cold_fee', 'Cold-chain fee ₹', x.cold_fee, 'style="width:100px"')}</div></div>` + `<div class="row gap"><div class="grow">${fld('email', 'Email for login codes and alerts', x.email, 'type="email"')}</div>${x.id ? '' : `<div class="grow">${fld('user_phone', 'Login mobile', '', 'inputmode="numeric" maxlength="10"')}</div>`}</div>`
  + `<label class="chk mt"><input type="checkbox" data-k="retail" ${x.retail ? 'checked' : ''}><div>Partner pharmacy: receives patients' prescription orders</div></label>${fld('drug_licence', 'Drug licence number (pharmacies)', x.drug_licence)}`
  + `<label class="chk mt"><input type="checkbox" data-k="active" ${x.active ? 'checked' : ''}><div>Active</div></label>`, x, '/api/admin/distributors'); }

/* ------------------------------------------------------------ finance */
async function adminFinance() {
  const d = await act(() => api('GET', '/api/admin/finance')); if (!d) return;
  const pm = k => Object.entries(d.payments[k] || {});
  const tot = k => pm(k).reduce((a, [, v]) => a + v.amount, 0);
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Finance</h1><div class="muted">Payments, refunds, lab settlements, rider payouts and cash, distributor COD${d.payments_live ? '' : S.cfg.demo ? ' · payment gateway in demo mode' : ' · online payments are not connected: patients pay cash or UPI at the door'}</div></div>
    <div class="row gap"><a class="btn ghost" href="#" onclick="event.preventDefault();window.open('/api/admin/export/payouts.csv?t='+S.token)">Payouts CSV</a><a class="btn ghost" href="#" onclick="event.preventDefault();window.open('/api/admin/export/deliveries.csv?t='+S.token)">Deliveries CSV</a></div></div>
    <div class="kpis">${[['today', 'Collected today'], ['7d', 'Last 7 days'], ['30d', 'Last 30 days']].map(([k, l]) => `<div class="kpi"><div class="l">${l}</div><div class="v">${rupee(tot(k))}</div><div class="tiny muted">${pm(k).map(([m, v]) => `${esc(PAY_M[m] || m)} ${rupee(v.amount)}`).join(' · ') || '—'}</div></div>`).join('')}</div>
    <div class="panel"><div class="ph">Refunds</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Booking</th><th>Patient</th><th>Paid by</th><th>Reason</th><th class="right">Amount</th><th>Status</th><th></th></tr></thead><tbody>
      ${d.refunds.filter((r, i) => r.refund_status === 'pending' || d.refunds.filter(x => x.refund_status !== 'pending').indexOf(r) < 6).map(r => `<tr><td><b>${esc(r.code)}</b></td><td>${esc(r.patient_name)}</td><td class="small">${esc(PAY_M[r.pay_method] || r.pay_method)}${r.rp_payment ? '<div class="tiny muted">' + esc(r.rp_payment) + '</div>' : r.utr ? '<div class="tiny muted">UTR ' + esc(r.utr) + '</div>' : ''}</td><td class="small">${esc(r.cancel_reason || '')}</td><td class="right">${rupee(r.refund_amount || r.amount)}</td>
        <td>${r.refund_status === 'pending' ? '<span class="pill amber">Waiting</span>' : '<span class="pill green">Refunded</span>'}</td><td>${r.refund_status === 'pending' ? `<button class="btn sm" onclick="approveRefund(${r.id})">Approve refund</button>` : ''}</td></tr>`).join('') || '<tr><td colspan="7" class="muted">No refunds.</td></tr>'}</tbody></table></div></div>
    <div class="panel mt"><div class="ph">Rider payouts and cash<span class="tiny muted">Cash a rider holds is deducted from their payout</span></div><div class="scroll-x"><table class="tbl"><thead><tr><th>Rider</th><th>Pay</th><th>Unpaid jobs</th><th>Km</th><th class="right">Earned</th><th class="right">Cash held</th><th class="right">Net payout</th><th></th></tr></thead><tbody>
      ${d.payouts_due.map(p => `<tr><td><b>${esc(p.rider.name)}</b><div class="tiny muted">${esc(SKILL[p.rider.skill])}</div></td><td class="small">${p.rider.pay_type === 'freelancer' ? `₹${p.rider.rate}/km + ₹${p.rider.per_job}/job` : `Salary + ₹${p.rider.rate}/km`}</td><td>${p.jobs}${p.handed_over ? `<div class="tiny muted">+ ${p.handed_over} visit${p.handed_over > 1 ? 's' : ''} handed to another rider</div>` : ''}</td><td>${p.km}</td>
        <td class="right">${rupee(p.earned)}</td><td class="right">${p.cash_in_hand ? rupee(p.cash_in_hand) : '—'}</td><td class="right"><b>${p.net < 0 ? '− ' : ''}${rupee(Math.abs(p.net))}</b>${p.net < 0 ? '<div class="tiny muted">rider owes</div>' : ''}</td>
        <td class="nowrap">${p.jobs || p.cash_in_hand || p.handed_over ? `<button class="btn sm" onclick="payout(${p.rider.id},${p.net})">Settle</button>` : ''} ${p.cash_in_hand ? `<button class="btn sm ghost" onclick="deposit(${p.rider.id},${p.cash_in_hand})">Cash deposited</button>` : ''}</td></tr>`).join('')}</tbody></table></div></div>
    <div class="panel mt"><div class="ph">Lab settlements</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Month</th><th>Lab</th><th>Collections</th><th class="right">Tests billed</th><th class="right">Commission</th><th class="right">Pickup fees</th><th class="right">Payable to lab</th><th>Status</th><th></th></tr></thead><tbody>
      ${d.settlements.map(s => `<tr><td>${esc(s.month)}</td><td>${esc(s.lab.name)}</td><td>${s.collections}</td><td class="right">${rupee(s.gross)}</td><td class="right">${rupee(s.commission)} <span class="tiny muted">${s.commission_pct}%</span></td><td class="right">${rupee(s.pickup_fees)}</td><td class="right"><b>${rupee(s.net)}</b></td>
        <td>${s.status === 'paid' ? `<span class="pill green">Paid</span><div class="tiny muted">${esc(s.ref || '')}</div>` : s.status === 'due' ? '<span class="pill amber">Due</span>' : '<span class="pill teal">In progress</span>'}</td><td>${s.status === 'due' ? `<button class="btn sm" onclick="settle(${s.lab.id},'${s.month}',${s.net})">Mark paid</button>` : ''}</td></tr>`).join('')}</tbody></table></div></div>
    <div class="grid2 mt"><div class="panel"><div class="ph">Distributor COD</div><div class="pb">${d.distributors.map(x => `<div class="card"><div class="row"><b>${esc(x.name)}</b>${x.pending.orders ? `<button class="btn sm" onclick="remit(${x.id},${x.pending.net})">Remit</button>` : ''}</div>
        <div class="small">${x.pending.orders} orders not settled · COD ${rupee(x.pending.cod)} − fees ${rupee(x.pending.fees)} = <b>${rupee(x.pending.net)}</b></div>
        <div class="tiny muted mt">${x.remittances.map(r => `${fmtDay(r.ts)}: ${rupee(r.net)} (${esc(r.ref)})`).join(' · ')}</div></div>`).join('')}</div></div>
      <div class="panel"><div class="ph">Recent payouts and deposits</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Date</th><th>Rider</th><th>What</th><th class="right">Amount</th></tr></thead><tbody>
        ${d.payout_history.slice(0, 12).map(p => `<tr><td class="small">${fmtDay(p.paid_at)}</td><td>${esc(p.name)}</td><td class="small">Payout · ${p.jobs} jobs${p.cash_adjusted ? ' · cash adj. ' + rupee(p.cash_adjusted) : ''}</td><td class="right">${rupee(p.net)}</td></tr>`).join('')}
        ${d.deposits.slice(0, 6).map(p => `<tr><td class="small">${fmtDay(p.ts)}</td><td>${esc(p.name)}</td><td class="small">Cash deposit · ${esc(p.method)}</td><td class="right">${rupee(p.amount)}</td></tr>`).join('')}</tbody></table></div></div></div>`;
}
async function approveRefund(id) { if (await confirmBox('Approve this refund?', 'Online payments are refunded through the payment gateway; UPI payments are refunded to the payer’s account by the finance team.', 'Approve refund', 'green')) { if (await act(() => api('POST', `/api/admin/refunds/${id}/approve`), 'Refund approved')) adminFinance(); } }
async function payout(id, net) { const ref = await promptBox(`Settle rider · ${net < 0 ? 'rider owes ' + rupee(-net) : rupee(net)}`, 'Bank transfer reference (UTR)', { placeholder: 'e.g. NEFT1234567', yes: 'Mark as settled', cls: 'green' }); if (ref != null && await act(() => api('POST', '/api/admin/payouts', { rider_id: id, ref }), 'Settled')) adminFinance(); }
async function deposit(id, amt) { const ref = await promptBox(`Cash deposited · ${rupee(amt)}`, 'Receipt or reference', { yes: 'Record deposit', cls: 'green' }); if (ref != null && await act(() => api('POST', '/api/admin/cash-deposit', { rider_id: id, ref, method: 'Cash at office' }), 'Deposit recorded')) adminFinance(); }
async function settle(lab, month, net) { const ref = await promptBox(`Pay ${rupee(net)} for ${month}`, 'Bank transfer reference (UTR)', { yes: 'Mark as paid', cls: 'green' }); if (ref != null && await act(() => api('POST', '/api/admin/settlements', { lab_id: lab, month, ref }), 'Settlement recorded')) adminFinance(); }
async function remit(dist, net) { const ref = await promptBox(`Remit ${rupee(net)}`, 'Bank transfer reference (UTR)', { yes: 'Mark as remitted', cls: 'green' }); if (ref != null && await act(() => api('POST', '/api/admin/remit', { dist_id: dist, ref }), 'Remittance recorded')) adminFinance(); }

/* ------------------------------------------------------------ coupons */
async function adminCoupons() {
  const d = await act(() => api('GET', '/api/admin/coupons')); if (!d) return;
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Coupons</h1><div class="muted">Discounts are borne by the platform; labs are always paid their full test price</div></div></div>
    <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Code</th><th>Discount</th><th>Minimum order</th><th>Valid till</th><th>Used</th><th>Note</th><th>Status</th></tr></thead><tbody>
    ${d.map(c => `<tr><td><b>${esc(c.code)}</b></td><td>${c.kind === 'pct' ? c.value + '%' + (c.max_discount ? ' up to ' + rupee(c.max_discount) : '') : rupee(c.value)}</td><td>${c.min_order ? rupee(c.min_order) : '—'}</td><td>${esc(c.valid_till || '—')}</td><td>${c.used}${c.usage_limit ? ' / ' + c.usage_limit : ''}</td><td class="small">${esc(c.note)}</td><td>${c.active ? '<span class="pill green">Active</span>' : '<span class="pill grey">Off</span>'}</td></tr>`).join('')}</tbody></table></div></div>
    ${isSuper() ? `<div class="panel mt"><div class="ph">Add or update a coupon</div><form class="pb" onsubmit="event.preventDefault();saveCoupon()"><div class="row gap wrap">
      <div><label class="f" for="cc">Code</label><input class="in" id="cc" style="text-transform:uppercase;width:140px"></div>
      <div><label class="f" for="ck">Type</label><select class="in" id="ck"><option value="pct">Percent</option><option value="flat">Flat ₹</option></select></div>
      <div><label class="f" for="cv">Value</label><input class="in" id="cv" style="width:90px" inputmode="numeric"></div><div><label class="f" for="cm">Min order ₹</label><input class="in" id="cm" style="width:110px" inputmode="numeric"></div>
      <div><label class="f" for="cx">Max discount ₹</label><input class="in" id="cx" style="width:110px" inputmode="numeric"></div><div><label class="f" for="cd">Valid till</label><input class="in" id="cd" type="date"></div>
      <div><label class="f" for="cl">Usage limit</label><input class="in" id="cl" style="width:100px" inputmode="numeric"></div><div class="grow"><label class="f" for="cn">Note</label><input class="in" id="cn"></div></div>
      <label class="chk mt"><input type="checkbox" id="ca" checked><div>Active</div></label><button class="btn mt">Save coupon</button></form></div>` : ''}`;
}
async function saveCoupon() { if (await act(() => api('POST', '/api/admin/coupons', { code: $('#cc').value, kind: $('#ck').value, value: $('#cv').value, min_order: $('#cm').value, max_discount: $('#cx').value, valid_till: $('#cd').value, usage_limit: $('#cl').value, note: $('#cn').value, active: $('#ca').checked }), 'Coupon saved')) adminCoupons(); }

/* ------------------------------------------------------------ analytics */
async function adminAnalytics(days) {
  days = days || S.adays || 30; S.adays = days;
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Analytics</h1><div class="muted">Home collections, revenue, turnaround and the riders plan, from recorded data</div></div>
    <div class="tabs">${[7, 30, 90].map(n => `<button class="${n === days ? 'on' : ''}" onclick="adminAnalytics(${n})">Last ${n} days</button>`).join('')}</div></div><div id="anl">Loading…</div>`;
  const d = await act(() => api('GET', '/api/admin/analytics?days=' + days)); if (!d || !$('#anl')) return;
  const t = d.totals;
  const lbl = s => new Date(s.day + 'T00:00:00+05:30').toLocaleDateString('en-IN', { day: 'numeric', month: 'short', ...TZ });
  $('#anl').innerHTML = `<div class="kpis"><div class="kpi"><div class="l">Home collections</div><div class="v">${t.bookings.toLocaleString('en-IN')}</div><div class="tiny muted">${t.cancelled} cancelled</div></div>
      <div class="kpi"><div class="l">Revenue (collected)</div><div class="v">${rupee(t.revenue)}</div></div><div class="kpi good"><div class="l">On time to lab</div><div class="v">${t.on_time_pct ?? '—'}%</div></div>
      <div class="kpi"><div class="l">Average rating</div><div class="v">${t.avg_rating ?? '—'}</div></div><div class="kpi"><div class="l">Patients</div><div class="v">${t.patients}</div><div class="tiny muted">${t.repeat_patients} booked again</div></div>
      <div class="kpi"><div class="l">Medicine deliveries</div><div class="v">${t.deliveries}</div></div></div>
    <div class="grid2"><div class="panel"><div class="ph">Home collections per day<button class="btn sm plain" onclick="toggleTable('c1')">Table</button></div><div class="pb"><div id="c1" class="chart"></div><div id="c1t" class="hide"></div></div></div>
      <div class="panel"><div class="ph">Revenue per day<button class="btn sm plain" onclick="toggleTable('c2')">Table</button></div><div class="pb"><div id="c2" class="chart"></div><div id="c2t" class="hide"></div></div></div></div>
    <div class="grid2 mt"><div class="panel"><div class="ph">Bookings by territory</div><div class="pb" id="c3"></div></div>
      <div class="panel"><div class="ph">Turnaround and payment mix</div><div class="pb"><div class="kpis three"><div class="kpi"><div class="l">Booking to rider assigned</div><div class="v">${d.tat.book_to_assign ?? '—'}<small> min</small></div></div>
        <div class="kpi"><div class="l">Collection to lab</div><div class="v">${d.tat.collect_to_lab ?? '—'}<small> min</small></div></div><div class="kpi"><div class="l">Lab to report</div><div class="v">${d.tat.lab_to_report ?? '—'}<small> h</small></div></div></div>
        <div class="small muted mb">How patients paid</div><div id="c4"></div></div></div></div>
    <div class="grid2 mt"><div class="panel"><div class="ph">Riders</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Rider</th><th>Territory</th><th>Jobs</th><th>Km</th><th>On time</th><th class="right">Earned</th><th>Rating</th></tr></thead><tbody>
        ${d.riders.map(r => `<tr><td><b>${esc(r.name)}</b><div class="tiny muted">${esc(SKILL[r.skill])}</div></td><td>${esc(r.territory_id || '—')}</td><td>${r.jobs}</td><td>${Math.round(r.km)}</td><td>${r.jobs ? Math.round(100 * (r.on_time || 0) / r.jobs) + '%' : '—'}</td><td class="right">${rupee(r.pay)}</td><td>${r.rating ? '★ ' + r.rating.toFixed(1) : '—'}</td></tr>`).join('')}</tbody></table></div></div>
      <div class="panel"><div class="ph">Busiest zones</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Zone</th><th>Territory</th><th>Bookings</th></tr></thead><tbody>
        ${d.by_zone.slice(0, 12).map(z => `<tr><td><b>${esc(z.id)}</b> ${esc(z.name)}</td><td>${esc(z.territory_id || '')}</td><td>${z.bookings}</td></tr>`).join('')}</tbody></table></div>
        <div class="ph">Labs</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Lab</th><th>Samples</th><th class="right">Tests billed</th></tr></thead><tbody>${d.by_lab.map(l => `<tr><td>${esc(l.name)}</td><td>${l.bookings}</td><td class="right">${rupee(l.revenue)}</td></tr>`).join('')}</tbody></table></div></div></div>`;
  const c = d.care;
  if (c) $('#anl').insertAdjacentHTML('beforeend', `<h2 class="mt2">Care and growth</h2>
    <div class="kpis"><div class="kpi warn"><div class="l">Re-tests due (30 days)</div><div class="v">${c.retests_due}</div><div class="tiny muted">patients get app and email reminders</div></div>
      <div class="kpi"><div class="l">Doctor calls</div><div class="v">${(c.consults.requested || 0) + (c.consults.scheduled || 0)}</div><div class="tiny muted">${c.consults.requested || 0} to schedule · ${c.consults.done || 0} done</div></div>
      <div class="kpi"><div class="l">Reports shared with doctors</div><div class="v">${c.shares}</div></div><div class="kpi"><div class="l">Patients logging readings</div><div class="v">${c.vitals_users}</div></div>
      <div class="kpi good"><div class="l">Referrals</div><div class="v">${c.referrals.joined}</div><div class="tiny muted">${c.referrals.converted} took a first test</div></div>
      <div class="kpi"><div class="l">Wallet credit given</div><div class="v">${rupee(Object.entries(c.wallet).filter(([k]) => ['referral', 'welcome', 'cashback', 'admin'].includes(k)).reduce((a, [, v]) => a + v.amount, 0))}</div><div class="tiny muted">${rupee(Math.abs((c.wallet.used || {}).amount || 0))} used on bookings</div></div></div>
    <div class="grid2"><div class="panel"><div class="ph">Labs: turnaround and quality</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Lab</th><th>Samples</th><th>To lab</th><th>On time</th><th>Report</th><th>Rejected</th><th>Cool box out of range</th><th>Rating</th></tr></thead><tbody>
      ${c.labs.map(l => `<tr><td><b>${esc(l.name)}</b></td><td>${l.samples}</td><td>${l.to_lab_min ?? '—'} min</td><td>${l.on_time_pct ?? '—'}%</td><td>${l.report_h ?? '—'} h</td><td>${l.rejected_pct ?? '—'}%</td><td>${l.temp_out ? `<span class="pill amber">${l.temp_out}</span>` : '0'}</td><td>${l.rating ? '★ ' + l.rating : '—'}</td></tr>`).join('')}</tbody></table></div></div>
      <div class="panel"><div class="ph">Results most often outside the range</div><div class="pb" id="c5"></div><div class="pb tiny muted">Share of results outside the lab’s range, for tests with 3 or more results in this period. Useful for health camps and package design.</div></div></div>`);
  if (c && $('#c5')) hbarChart($('#c5'), c.common_out.map(x => ({ label: x.name, value: x.pct, sub: `${x.out} of ${x.n}` })));
  if (c && $('#c5') && c.common_out.length) $$('#c5 .hv').forEach((el, i) => { el.firstChild.textContent = c.common_out[i].pct + '%'; });
  columnChart($('#c1'), d.series.map(s => ({ label: lbl(s), value: s.bookings, tip: `<b>${lbl(s)}</b><br>${s.bookings} bookings${s.cancelled ? ` · ${s.cancelled} cancelled` : ''}<br>${s.deliveries} deliveries` })), { title: 'Home collections per day' });
  lineChart($('#c2'), d.series.map(s => ({ label: lbl(s), value: s.revenue })), { money: true, title: 'Revenue per day' });
  $('#c1t').innerHTML = `<table class="tbl"><thead><tr><th>Day</th><th>Bookings</th><th>Cancelled</th><th>Deliveries</th></tr></thead><tbody>${d.series.map(s => `<tr><td>${lbl(s)}</td><td>${s.bookings}</td><td>${s.cancelled}</td><td>${s.deliveries}</td></tr>`).join('')}</tbody></table>`;
  $('#c2t').innerHTML = `<table class="tbl"><thead><tr><th>Day</th><th class="right">Revenue</th></tr></thead><tbody>${d.series.map(s => `<tr><td>${lbl(s)}</td><td class="right">${rupee(s.revenue)}</td></tr>`).join('')}</tbody></table>`;
  const tcol = {}; (S.cfg.territories || []).forEach(x => { tcol[x.id] = x.color; });
  hbarChart($('#c3'), d.by_territory.sort((a, b) => b.bookings - a.bookings).map(x => ({ label: `${x.id} · ${(x.name || '').split(' · ')[0]}`, value: x.bookings, swatch: tcol[x.id], sub: rupee(x.revenue) })));
  const mix = d.payment_mix;
  segBar($('#c4'), [{ label: 'Online', value: mix.online || 0, color: '#257de0' }, { label: 'UPI QR', value: mix.upi_qr || 0, color: '#f47230' }, { label: 'Cash', value: mix.cash || 0, color: '#00b894' }]);
}
function toggleTable(id) { $('#' + id).classList.toggle('hide'); $('#' + id + 't').classList.toggle('hide'); }

/* ------------------------------------------------------------ staff, audit and messages */
async function adminStaff() {
  const d = await act(() => api('GET', '/api/admin/staff')); if (!d) return;
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Staff and logs</h1><div class="muted">Who can open the admin panel, what they did, and every dummy SMS, WhatsApp message and call the system logged. Emails are under Settings → Email.</div></div></div>
    <div class="grid2"><div class="panel"><div class="ph">Admin staff</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Name</th><th>Mobile</th><th>Access</th><th>Status</th><th>Password</th></tr></thead><tbody>
      ${d.staff.map(s => `<tr><td><b>${esc(s.name)}</b>${s.email ? `<div class="tiny muted">${esc(s.email)}</div>` : ''}</td><td>${esc(s.phone)}</td><td>${esc({ super: 'Super Admin', ops: 'Operations', finance: 'Finance' }[s.staff_role] || s.staff_role)}</td><td>${s.active ? '<span class="pill green">Active</span>' : '<span class="pill grey">Off</span>'}</td><td>${s.id === S.user.id ? '<span class="tiny muted">Use the Password button</span>' : `<button class="btn sm ghost" onclick="staffPassword(${s.id})">New password</button>`}</td></tr>`).join('')}</tbody></table></div>
      <form class="pb row gap wrap" onsubmit="event.preventDefault();saveStaff()"><input class="in grow" id="sn" placeholder="Name" aria-label="Name"><input class="in" id="sp" placeholder="Mobile" inputmode="numeric" maxlength="10" style="width:130px" aria-label="Mobile"><input class="in grow" id="se" type="email" placeholder="Email (for login codes)" aria-label="Email">
        <select class="in" id="sr" style="width:150px" aria-label="Access"><option value="ops">Operations</option><option value="finance">Finance</option><option value="super">Super Admin</option></select><button class="btn">Add</button></form>
      <div class="pb tiny muted">Operations: live map, bookings, riders. Finance: payouts, refunds, settlements. Super Admin: everything including zones, settings and staff.</div></div>
    <div class="panel"><div class="ph">Messages and calls sent</div><div class="scroll-x" style="max-height:420px"><table class="tbl"><thead><tr><th>Time</th><th>Channel</th><th>To</th><th>What</th><th>Status</th></tr></thead><tbody>
      ${d.outbox.map(o => `<tr><td class="small nowrap">${fmtDT(o.ts)}</td><td>${esc(o.channel)}</td><td class="small">${esc(o.to_phone)}</td><td class="small">${esc(o.body)}</td><td>${o.status === 'sent' || o.status === 'placed' ? '<span class="pill green">' + esc(o.status) + '</span>' : o.status === 'failed' ? '<span class="pill red">failed</span>' : '<span class="pill grey">simulated</span>'}</td></tr>`).join('') || '<tr><td colspan="5" class="muted">Nothing sent yet.</td></tr>'}</tbody></table></div></div></div>
    <div class="panel mt"><div class="ph">Audit log</div><div class="scroll-x" style="max-height:420px"><table class="tbl"><thead><tr><th>Time</th><th>Who</th><th>Action</th><th>Detail</th></tr></thead><tbody>
      ${d.audit.map(a => `<tr><td class="small nowrap">${fmtDT(a.ts)}</td><td>${esc(a.user_name)}</td><td>${esc(a.action)}</td><td class="small">${esc(a.detail)}</td></tr>`).join('') || '<tr><td colspan="4" class="muted">No admin actions yet.</td></tr>'}</tbody></table></div></div>`;
}
async function saveStaff() {
  const r = await act(() => api('POST', '/api/admin/staff', { name: $('#sn').value, phone: $('#sp').value, email: $('#se').value, staff_role: $('#sr').value }), 'Staff added');
  if (!r) return;
  adminStaff();
  if (r.id) staffPassword(r.id, true);
}
// staff log in at /admin with ID and password: make one and show it once
async function staffPassword(id, fresh) {
  if (!fresh && !await confirmBox('Make a new password?', 'The old password stops working at once.', 'Make password')) return;
  const r = await act(() => api('POST', `/api/admin/users/${id}/password`)); if (!r) return;
  modal(`<h3>Login for ${esc(r.name)}</h3><p class="small">Log in at <b>${esc(location.origin)}/admin</b> with User ID <b>${esc(r.phone)}</b> and this password:</p><div class="big-code" style="font-size:26px;letter-spacing:2px">${esc(r.password)}</div>
    <p class="small muted mt">Share it privately. It is not shown again${r.staff ? '' : ''}; they can change it with the Password button after logging in.</p><button class="btn block mt" onclick="closeModal()">Done</button>`, { sticky: true });
}

/* ------------------------------------------------------------ settings */
async function adminSettings() {
  const d = await act(() => api('GET', '/api/admin/dashboard')); if (!d) return;
  const s = d.settings, ig = d.integrations;
  const inp = (k, l, hint = '') => `<label class="f" for="s_${k}">${esc(l)}</label><input class="in" id="s_${k}" value="${s[k]}" inputmode="decimal">${hint ? `<div class="tiny muted">${esc(hint)}</div>` : ''}`;
  const live = (on, name, env) => `<div class="row ig"><div><b>${name}</b><div class="tiny muted">${env}</div></div>${on ? '<span class="pill green">Live</span>' : '<span class="pill grey">Simulated</span>'}</div>`;
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Settings</h1><div class="muted">Dispatch rules, slots, fees and connected services</div></div></div>
    <div class="grid3"><div class="panel"><div class="ph">Dispatch and slots</div><div class="pb">
      ${inp('offer_window', 'Job offer response window (seconds)', 'After this the offer moves to the next rider')}${inp('slot_capacity', 'Visits per rider per hourly slot', 'Slot capacity of a territory = its riders × this')}
      ${inp('max_jobs', 'Active jobs one rider may hold')}${inp('geofence_m', 'Arrival geo-fence (metres)')}${inp('sla_minutes', 'Default lab deadline (minutes)')}
      <label class="chk mt"><input type="checkbox" id="s_wider_fallback" ${s.wider_fallback ? 'checked' : ''}><div>After neighbouring territories, offer to any free collector before alerting Admin</div></label>
      <label class="chk mt"><input type="checkbox" id="s_direct_calls" ${s.direct_calls ? 'checked' : ''}><div>Until masked calling (Exotel) is connected, let the rider and the customer phone each other directly <span class="tiny muted">· they see each other’s number. When this is off, they use the in-app chat and the office calls the patient.</span></div></label>
      ${S.cfg.demo ? inp('sim_speed', 'Simulation speed (× real time, demo only)') : ''}</div></div>
    <div class="panel"><div class="ph">Fees and pay</div><div class="pb">
      ${inp('collection_fee', 'Home collection fee (₹)')}${inp('free_above', 'Free home collection above (₹)')}${inp('per_job_incentive', 'Default per-job pay for new riders (₹)')}${inp('pickup_fee', 'Clinic pickup fee charged to labs (₹)')}
      ${inp('delivery_base', 'Distributor delivery base fee (₹, first 3 km)')}${inp('delivery_per_km', 'Delivery fee per km after 3 km (₹)')}${inp('delivery_cold_fee', 'Cold-chain surcharge (₹)')}
      ${inp('med_free_above', 'Free medicine delivery above (₹, 0 = always charge)')}
      ${inp('temp_min', 'Sample cool box: lowest °C')}${inp('temp_max', 'Sample cool box: highest °C', 'Readings outside this range raise an alert')}${inp('reminder_hour', 'Evening reminder hour (0–23, IST)', 'Patients with a visit tomorrow get a fasting reminder by app and email')}</div></div>
    <div class="panel"><div class="ph">Connected services</div><div class="pb">
      ${live(ig.payments, 'Payment gateway · Razorpay', 'RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET, RAZORPAY_WEBHOOK_SECRET')}${live(ig.upi_qr, 'UPI QR to your bank', 'UPI_VPA')}
      ${live(ig.email, 'Email · any SMTP server', 'SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, MAIL_FROM')}
      <div class="row ig"><div><b>SMS · MSG91</b><div class="tiny muted">Dummy: logged only. SMS_LIVE=1 + DLT templates to switch on</div></div>${ig.sms ? '<span class="pill green">Live</span>' : '<span class="pill grey">Dummy</span>'}</div>${live(ig.calls, 'Masked calls · Exotel', 'EXOTEL_SID, EXOTEL_API_KEY, EXOTEL_API_TOKEN, EXOTEL_CALLER_ID')}
      ${live(ig.whatsapp, 'WhatsApp updates · Meta Cloud API', 'WHATSAPP_TOKEN, WHATSAPP_PHONE_ID')}${live(!ig.demo_mode, 'Production mode', 'DEMO_MODE=0 hides demo logins and on-screen OTPs')}
      <p class="tiny muted mt">Keys are added as environment variables on the server, never in the app. Each service switches from simulated to live as soon as its keys are present.</p></div></div></div>
    <div class="row gap mt"><button class="btn" onclick="saveSettings()">Save settings</button></div>
    <h2 class="mt2">Wallet, booking, medicines and partner plans</h2><div id="v5set">Loading…</div>
    <div class="panel mt" id="emailp"><div class="ph">Email</div><div class="pb muted">Loading…</div></div>
    ${S.cfg.demo ? `<div class="panel mt"><div class="ph">Demo data</div><div class="pb"><p class="small muted">Reset brings back the starting demo: the 5-rider plan, bookings, riders, labs and alerts.</p><button class="btn red" onclick="resetDemo()">Reset demo data</button></div></div>` : ''}`;
  emailPanel('#emailp');
  v5SettingsPanel('#v5set');
}
async function saveSettings() {
  const settings = {};
  ['offer_window', 'slot_capacity', 'max_jobs', 'geofence_m', 'sla_minutes', 'sim_speed', 'collection_fee', 'free_above', 'per_job_incentive', 'pickup_fee', 'delivery_base', 'delivery_per_km', 'delivery_cold_fee', 'med_free_above', 'reminder_hour', 'temp_min', 'temp_max'].forEach(k => { const el = $('#s_' + k); if (el) settings[k] = el.value; });
  settings.wider_fallback = $('#s_wider_fallback').checked ? 1 : 0;
  settings.direct_calls = $('#s_direct_calls').checked ? 1 : 0;
  if (await act(() => api('POST', '/api/admin/settings', { settings }), 'Settings saved')) S.cfg = await api('GET', '/api/config');
}
async function resetDemo() {
  if (await confirmBox('Reset demo data?', 'All bookings made during the demo are removed and everyone is logged out.', 'Reset')) {
    if (await act(() => api('POST', '/api/admin/reset'), 'Demo data reset')) { S.cfg = null; logout(); }
  }
}

/* ------------------------------------------------------------ doctor calls on reports */
async function adminConsults() {
  const rows = await act(() => api('GET', '/api/admin/consults')); if (!rows || !$('#adm')) return;
  S.cons = rows;
  const ST = { requested: ['To schedule', 'amber'], scheduled: ['Scheduled', 'teal'], done: ['Done', 'green'], cancelled: ['Cancelled', 'grey'] };
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Doctor calls</h1><div class="muted">Free report consultations patients ask for from the smart report. Assign a doctor and a time; the patient is told by app and email.</div></div></div>
    <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Request</th><th>Patient</th><th>Report</th><th>Asked</th><th>Prefers</th><th>Status</th><th></th></tr></thead><tbody>
    ${rows.map(c => `<tr><td><b>${esc(c.code)}</b><div class="tiny muted">${fmtDT(c.created)}</div></td><td>${esc(c.patient_name)}<div class="tiny muted">${esc(c.phone)}</div></td>
      <td class="small">${c.booking_code ? esc(c.booking_code) : '—'}${c.flagged && c.flagged.length ? `<div class="tiny">${c.flagged.map(esc).join('<br>')}</div>` : c.summary ? '<div class="tiny muted">all in range</div>' : ''}</td>
      <td class="small">${esc(c.question || '—')}</td><td class="small">${esc(c.pref)}</td><td><span class="pill ${ST[c.status][1]}">${ST[c.status][0]}</span>${c.status === 'scheduled' ? `<div class="tiny">${esc(c.doctor)}<br>${fmtDT(c.slot_ts)}</div>` : ''}</td>
      <td class="nowrap">${['requested', 'scheduled'].includes(c.status) ? `<button class="btn sm" onclick="consultEdit(${c.id})">${c.status === 'requested' ? 'Schedule' : 'Update'}</button>` : ''}</td></tr>`).join('') || '<tr><td colspan="7" class="muted">No requests yet.</td></tr>'}</tbody></table></div></div>`;
}
function consultEdit(id) {
  const c = S.cons.find(x => x.id === id);
  const when = c.slot_ts ? new Date(c.slot_ts * 1000 + 330 * 60000).toISOString().slice(0, 16) : '';
  modal(`<h3>${esc(c.code)} · ${esc(c.patient_name)}</h3><p class="small muted">${esc(c.question || 'No question added')} · prefers ${esc(c.pref)} · ${esc(c.phone)}</p>
    <label class="f" for="cdoc">Doctor</label><input class="in" id="cdoc" value="${esc(c.doctor || '')}" placeholder="Dr. name, qualification">
    <label class="f" for="cwhen">Call time (IST)</label><input class="in" id="cwhen" type="datetime-local" value="${when}">
    <label class="f" for="cnote">Note (shown to the patient when closed)</label><input class="in" id="cnote" value="${esc(c.notes || '')}">
    <div class="row mt"><button class="btn ghost red-t" id="ccan">Cancel request</button><div class="row gap">${c.status === 'scheduled' ? '<button class="btn ghost" id="cdone">Mark done</button>' : ''}<button class="btn" id="csave">Schedule and notify</button></div></div>`);
  const send = async st => { if (await act(() => api('POST', `/api/admin/consults/${id}`, { status: st, doctor: $('#cdoc').value, when: $('#cwhen').value, notes: $('#cnote').value }), 'Saved')) { closeModal(); adminConsults(); } };
  $('#csave').onclick = () => send('scheduled'); $('#ccan').onclick = () => send('cancelled'); if ($('#cdone')) $('#cdone').onclick = () => send('done');
}
