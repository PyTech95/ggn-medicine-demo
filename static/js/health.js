'use strict';
/* Patient health: smart reports, trends, readings, re-tests, sharing with a doctor, doctor calls, checkup finder,
   wallet and referral. Values are explained against the lab's own range; nothing here is a diagnosis. */

const FLAG = { normal: ['In range', 'green'], borderline: ['Borderline', 'amber'], high: ['High', 'red'], low: ['Low', 'red'], na: ['—', 'grey'] };
const flagPill = f => { const [l, c] = FLAG[f] || FLAG.na; return `<span class="pill ${c}">${l}</span>`; };
const fmtV = (v, dp = 1) => v == null ? '—' : Number(v).toLocaleString('en-IN', { minimumFractionDigits: dp, maximumFractionDigits: dp });
const ago = ts => { const d = Math.round((Date.now() / 1000 - ts) / 86400); return d < 1 ? 'today' : d === 1 ? 'yesterday' : d < 45 ? d + ' days ago' : d < 365 ? Math.round(d / 30) + ' months ago' : (d / 365).toFixed(d < 730 ? 0 : 1) + ' year' + (d >= 548 ? 's' : '') + ' ago'; };
const FCOL = { normal: '#0E5E6F', borderline: '#B7791F', high: '#C2410C', low: '#C2410C', na: '#9AA5AE' };

/* where the value sits against the lab's range */
function rangeBar(v, lo, hi) {
  if (v == null || hi == null) return '';
  const top = Math.max(hi * 1.35, v * 1.08, (lo || 0) + 1), bot = lo ? Math.max(0, Math.min(lo * 0.6, v * 0.92)) : 0;
  const p = x => Math.max(0, Math.min(100, ((x - bot) / (top - bot)) * 100));
  return `<div class="rbar" aria-hidden="true"><div class="band" style="left:${p(lo || bot)}%;width:${p(hi) - p(lo || bot)}%"></div><i style="left:${p(v)}%"></i></div>`;
}

/* one or two lines over time with the reference band shaded; status shows on each point and in the list below */
function trendChart(host, pts, opts = {}) {
  if (!pts.length) { host.innerHTML = '<div class="small muted">No readings yet.</div>'; return; }
  const W = Math.max(300, host.clientWidth || 340), H = opts.height || 190, L = 40, R = 14, T = 14, B = 26;
  const pw = W - L - R, ph = H - T - B, n = pts.length;
  const vals = pts.flatMap(p => [p.value, p.value2].filter(v => v != null));
  const bands = [[opts.low, opts.high]].filter(b => b[1] != null);   // the main series' range only; a second band would muddy it
  let lo = Math.min(...vals, ...bands.map(b => b[0] || b[1])), hi = Math.max(...vals, ...bands.map(b => b[1]));
  const pad = (hi - lo) * 0.15 || 1; lo = Math.max(0, lo - pad); hi += pad;
  const y = v => T + ph - ((v - lo) / (hi - lo)) * ph, x = i => L + (n === 1 ? pw / 2 : (pw * i) / (n - 1));
  let s = `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="${esc(opts.title || 'Trend')}">`;
  bands.forEach(([a, b]) => { const y1 = y(Math.min(b, hi)), y2 = y(Math.max(a || lo, lo)); s += `<rect x="${L}" y="${y1}" width="${pw}" height="${Math.max(0, y2 - y1)}" fill="#15936B" fill-opacity="0.09"/>`; });
  [lo, (lo + hi) / 2, hi].forEach(t => { s += `<line x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}" stroke="#e7e7e7"/><text x="${L - 6}" y="${y(t) + 4}" text-anchor="end" font-size="11" fill="#666">${fmtV(t, t < 10 ? 1 : 0)}</text>`; });
  const line = (key, dash) => { const p = pts.map((d, i) => d[key] == null ? null : [x(i), y(d[key])]).filter(Boolean); if (p.length > 1) s += `<polyline points="${p.map(q => q.join(',')).join(' ')}" fill="none" stroke="#0E5E6F" stroke-width="2" ${dash ? 'stroke-dasharray="5 4"' : ''} stroke-linejoin="round" stroke-linecap="round"/>`; };
  line('value'); if (pts.some(p => p.value2 != null)) line('value2', true);
  pts.forEach((d, i) => {
    s += `<circle cx="${x(i)}" cy="${y(d.value)}" r="5" fill="${FCOL[d.flag] || FCOL.normal}" stroke="#fff" stroke-width="2"><title>${esc(d.label)}: ${fmtV(d.value, opts.dp)}${d.value2 != null ? '/' + fmtV(d.value2, opts.dp) : ''} ${esc(opts.unit || '')}</title></circle>`;
    if (d.value2 != null) s += `<circle cx="${x(i)}" cy="${y(d.value2)}" r="4" fill="#fff" stroke="#0E5E6F" stroke-width="2"/>`;
    const every = Math.ceil(n / 5);
    if ((i % every === 0 && n - 1 - i >= every) || i === n - 1) s += `<text x="${x(i)}" y="${H - 8}" text-anchor="${n === 1 ? 'middle' : i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle'}" font-size="11" fill="#666">${esc(d.label)}</text>`;
  });
  const last = pts[n - 1];
  s += `<text x="${x(n - 1) - 8}" y="${y(last.value) - 9}" text-anchor="end" font-size="12" font-weight="600" fill="#191919">${fmtV(last.value, opts.dp)}${last.value2 != null ? '/' + fmtV(last.value2, opts.dp) : ''}</text></svg>`;
  host.innerHTML = s;
}
const dLabel = (ts, long) => new Date(ts * 1000).toLocaleDateString('en-IN', long ? { month: 'short', year: '2-digit', ...TZ } : { day: 'numeric', month: 'short', ...TZ });
const spanLong = rows => rows.length > 1 && (rows[rows.length - 1].ts - rows[0].ts) > 200 * 86400;

/* ---------------------------------------------------------------- health hub */
async function patientHealth(mid) {
  $('#app').innerHTML = mobileShell('My health', 'Reports, trends and readings', '<div id="hh">Loading…</div>', { nav: patientNav('health'), role: 'patient' });
  const d = await act(() => api('GET', '/api/patient/health' + (mid ? '?member_id=' + mid : '')));
  if (!d || !$('#hh')) return;
  S.health = d;
  const m = d.member;
  if (!m) { $('#hh').innerHTML = '<div class="card small muted">Add a family member to start.</div>'; return; }
  const rts = d.retests.filter(r => r.member_id === m.id);
  const others = d.retests.filter(r => r.member_id !== m.id);
  const out = d.latest.filter(r => r.flag !== 'normal'), ok = d.latest.filter(r => r.flag === 'normal');
  const row = r => `<button class="card bcard res-row" onclick="trendModal('${r.key}',${m.id})"><div class="row"><div class="grow"><b>${esc(r.name)}</b><div class="tiny muted">${esc(ago(r.ts))}${r.count > 1 ? ` · ${r.count} results, see trend` : ''}</div></div>
      <div class="right"><b class="num">${fmtV(r.value, r.dp)}</b> <span class="tiny muted">${esc(r.unit)}</span><div>${flagPill(r.flag)}</div></div></div>${rangeBar(r.value, r.low, r.high)}</button>`;
  $('#hh').innerHTML = `
    <div class="mchips">${d.members.map(x => `<a class="chip ${x.id === m.id ? 'on' : ''}" href="#/p/health?m=${x.id}">${esc(x.name.split(' ')[0])}<small>${esc(x.relation)}</small></a>`).join('')}</div>
    ${rts.map(r => `<div class="card warn"><div class="row"><div><b>${esc(r.label)} ${r.days_left <= 0 ? 'is due' : 'due in ' + r.days_left + ' days'}</b><div class="small">Last tested ${fmtDate(r.last)} · ${esc(r.reason)}</div></div></div>
      ${r.test_id ? `<a class="btn amber block mt" href="#/p/book?test=${r.test_id}">Book ${esc(r.test)} at home</a>` : ''}</div>`).join('')}
    ${others.length ? `<div class="card small">Also due: ${others.map(r => `<a href="#/p/health?m=${r.member_id}">${esc(r.patient_name.split(' ')[0])}’s ${esc(r.label)}</a>`).join(', ')}</div>` : ''}
    <div class="sec">Latest results · ${esc(m.name)}</div>
    ${d.latest.length ? `<div class="sumchips"><span class="pill green">${ok.length} in range</span>${out.length ? `<span class="pill amber">${out.length} to discuss with a doctor</span>` : ''}</div>
      ${out.map(row).join('')}${ok.length ? `<details class="mt"><summary class="small">Show ${ok.length} results in range</summary>${ok.map(row).join('')}</details>` : ''}`
      : '<div class="card small muted">Results appear here when a lab enters values with the report. Book a test to get started.</div>'}
    <div class="sec">Reports</div>
    ${d.reports.length ? d.reports.map(b => `<a class="card bcard" href="#/p/r/${b.id}"><div class="row"><b>${esc(b.tests.join(', '))}</b><span class="tiny muted">${fmtDay(b.report_at)}</span></div>
      <div class="small muted">${esc(b.code)}</div>${b.summary.total ? `<div class="mt">${b.summary.normal ? `<span class="pill green">${b.summary.normal} in range</span> ` : ''}${b.summary.borderline ? `<span class="pill amber">${b.summary.borderline} borderline</span> ` : ''}${b.summary.out ? `<span class="pill red">${b.summary.out} outside range</span>` : ''}</div>` : '<div class="tiny muted mt">Report document</div>'}</a>`).join('')
      : '<div class="card small muted">No reports yet for ' + esc(m.name.split(' ')[0]) + '.</div>'}
    <div class="sec">My readings</div>
    <div class="card"><div class="tabs sm" id="vtabs">${Object.entries(d.vital_kinds).map(([k, v]) => `<button data-k="${k}" class="${(S.vk || 'bp') === k ? 'on' : ''}" onclick="S.vk='${k}';drawVitals()">${esc(v.name)}</button>`).join('')}</div>
      <div id="vchart" class="mt"></div><div id="vlist"></div><button class="btn ghost block mt" onclick="vitalModal(${m.id})">+ Add a reading</button>
      <p class="tiny muted mt">Readings you take at home with a BP machine, glucometer or scale. Share them with your doctor along with your reports.</p></div>
    <div class="card hero-card mt"><h3>Not sure which test you need?</h3><p class="small">Answer four quick questions and we suggest a checkup.</p><button class="btn light block" onclick="finderModal()">Find the right checkup</button></div>
    <p class="tiny muted center mt">Colours show where a value sits against the lab’s reference range. They are not a diagnosis. Please talk to your doctor about your results.</p>`;
  drawVitals();
}
function drawVitals() {
  const d = S.health; if (!d || !$('#vchart')) return;
  const k = S.vk || 'bp', meta = d.vital_kinds[k], rows = d.vitals[k] || [];
  $$('#vtabs button').forEach(b => b.classList.toggle('on', b.dataset.k === k));
  const fl = r => { if (meta.high == null) return 'normal';
    if (meta.warn_high != null && (r.v1 >= meta.warn_high || (meta.two && r.v2 >= meta.warn_high2))) return 'high';
    if (r.v1 > meta.high || (meta.two && r.v2 > meta.high2)) return meta.warn_high != null ? 'borderline' : 'high';
    if (r.v1 < meta.low || (meta.two && r.v2 < meta.low2)) return 'low'; return 'normal'; };
  trendChart($('#vchart'), rows.map(r => ({ value: r.v1, value2: meta.two ? r.v2 : null, flag: fl(r), label: dLabel(r.ts, spanLong(rows)) })), { low: meta.low, high: meta.high, low2: meta.low2, high2: meta.high2, unit: meta.unit, dp: k === 'weight' ? 1 : 0, title: meta.name });
  $('#vlist').innerHTML = rows.length ? `<table class="mini mt">${rows.slice(-5).reverse().map(r => `<tr><td>${fmtDT(r.ts)}${r.note ? `<div class="tiny muted">${esc(r.note)}</div>` : ''}</td><td class="r"><b>${fmtV(r.v1, k === 'weight' ? 1 : 0)}${meta.two ? '/' + fmtV(r.v2, 0) : ''}</b> <span class="tiny muted">${esc(meta.unit)}</span> ${flagPill(fl(r))}</td><td class="r"><button class="btn sm plain" aria-label="Delete reading" onclick="delVital(${r.id})">✕</button></td></tr>`).join('')}</table>`
    + (meta.two ? '<div class="tiny muted">Solid line: top number (systolic). Dashed: bottom number (diastolic).</div>' : '') : '';
}
function vitalModal(mid) {
  const kinds = S.health.vital_kinds;
  const k0 = S.vk || 'bp';
  modal(`<h3>Add a reading</h3><label class="f" for="vk">What did you measure?</label><select class="in" id="vk">${Object.entries(kinds).map(([k, v]) => `<option value="${k}" ${k === k0 ? 'selected' : ''}>${esc(v.name)} (${esc(v.unit)})</option>`).join('')}</select>
    <div class="row gap"><div class="grow"><label class="f" for="v1" id="v1l">Reading</label><input class="in big" id="v1" inputmode="decimal"></div><div class="grow" id="v2w"><label class="f" for="v2">Bottom number</label><input class="in big" id="v2" inputmode="decimal"></div></div>
    <label class="f" for="vn">Note (optional)</label><input class="in" id="vn" maxlength="60" placeholder="e.g. Fasting, after lunch, morning">
    <label class="f" for="vd">When</label><input class="in" id="vd" type="datetime-local">
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="vgo">Save</button></div>`);
  const sync = () => { const two = kinds[$('#vk').value].two; $('#v2w').style.display = two ? '' : 'none'; $('#v1l').textContent = two ? 'Top number' : 'Reading'; };
  $('#vk').onchange = sync; sync();
  const n = new Date(Date.now() + 330 * 60000); $('#vd').value = n.toISOString().slice(0, 16);
  $('#vgo').onclick = async () => {
    const k = $('#vk').value;
    if (await act(() => api('POST', '/api/patient/vitals', { member_id: mid, kind: k, v1: $('#v1').value, v2: $('#v2').value, note: $('#vn').value, date: $('#vd').value }), 'Reading saved')) { S.vk = k; closeModal(); patientHealth(mid); }
  };
}
async function delVital(id) { if (await act(() => api('DELETE', '/api/patient/vitals/' + id), 'Removed')) patientHealth(S.health.member.id); }

async function trendModal(key, mid) {
  const d = await act(() => api('GET', `/api/patient/trend?key=${key}&member_id=${mid}`)); if (!d) return;
  modal(`<div class="row"><h3>${esc(d.name)} · ${esc(d.member.split(' ')[0])}</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <p class="small muted">${esc(d.what)}</p><div id="tch" class="mt"></div>
    <table class="mini mt">${d.points.slice().reverse().map(p => `<tr><td>${fmtDay(p.ts)} ${new Date(p.ts * 1000).getFullYear()}<div class="tiny muted">${esc(p.code || '')}</div></td><td class="r"><b>${fmtV(p.value, d.dp)}</b> <span class="tiny muted">${esc(d.unit)}</span></td><td class="r">${flagPill(p.flag)}</td></tr>`).join('')}</table>
    <p class="tiny muted mt">Shaded band: the lab’s reference range. Talk to your doctor before changing any medicine.</p>`, { nofocus: true });
  setTimeout(() => trendChart($('#tch'), d.points.map(p => ({ value: p.value, flag: p.flag, label: dLabel(p.ts, spanLong(d.points)) })), { low: d.points.length ? d.points[d.points.length - 1].low : d.low, high: d.points.length ? d.points[d.points.length - 1].high : d.high, unit: d.unit, dp: d.dp, title: d.name }), 30);
}

/* ---------------------------------------------------------------- smart report */
async function smartReport(id) {
  $('#app').innerHTML = mobileShell('Smart report', '', '<div id="sr">Loading…</div>', { nav: patientNav('health'), role: 'patient' });
  const d = await act(() => api('GET', `/api/patient/bookings/${id}/results`)); if (!d || !$('#sr')) return;
  S.sr = d;
  const b = d.booking, s = d.summary;
  $('.m-top .s').textContent = b.code;
  const card = r => `<div class="card res"><div class="row"><div class="grow"><b>${esc(r.name)}</b></div>${flagPill(r.flag)}</div>
    <div class="row mt"><div><span class="big-num">${fmtV(r.value, r.dp)}</span> <span class="small muted">${esc(r.unit)}</span></div>
      ${r.prev ? `<div class="right small">${r.change > 0 ? '▲' : r.change < 0 ? '▼' : '='} ${fmtV(Math.abs(r.change), r.dp)}<div class="tiny muted">from ${fmtV(r.prev.value, r.dp)} · ${fmtDay(r.prev.ts)} ${new Date(r.prev.ts * 1000).getFullYear()}</div></div>` : '<div class="tiny muted">First result on record</div>'}</div>
    ${rangeBar(r.value, r.low, r.high)}<div class="tiny muted">Lab range: ${esc(r.range)} ${esc(r.unit)}</div>
    <p class="small mt">${esc(r.what)}</p>${r.flag !== 'normal' ? `<p class="small note ${r.flag === 'borderline' ? 'amber' : ''}">${esc(r.note)}</p>` : ''}
    ${r.prev ? `<button class="btn sm plain" onclick="trendModal('${r.key}',${b.member_id || 0})">See trend</button>` : ''}</div>`;
  const out = d.results.filter(r => r.flag !== 'normal'), ok = d.results.filter(r => r.flag === 'normal');
  const c = d.consult;
  const temps = b.temps || [];
  $('#sr').innerHTML = `<div class="card"><div class="small muted">${esc(b.code)} · ${esc(b.lab ? b.lab.name : '')}${b.lab && b.lab.accreditation ? ' · ' + esc(b.lab.accreditation) : ''}</div>
      <h3 style="font-size:17px">${esc(b.patient_name)}</h3><div class="small">${esc(b.tests.join(', '))}</div><div class="tiny muted">Reported ${fmtDT(b.report_at)}</div>
      ${s.total ? `<div class="sumchips mt"><span class="pill green">${s.normal} in range</span>${s.borderline ? `<span class="pill amber">${s.borderline} borderline</span>` : ''}${s.out ? `<span class="pill red">${s.out} outside range</span>` : ''}</div>` : ''}</div>
    <div class="row gap mt">${b.report_url ? `<a class="btn ghost grow" href="${esc(b.report_url)}" target="_blank" rel="noopener">Lab report</a>` : ''}<button class="btn grow" onclick="shareModal(${b.id})">Share with doctor</button></div>
    ${c && ['requested', 'scheduled'].includes(c.status) ? `<div class="card hl mt"><h3>${c.status === 'scheduled' ? 'Doctor call booked' : 'Doctor call requested'}</h3><p class="small">${c.status === 'scheduled' ? `<b>${esc(c.doctor)}</b> will call on <b>${fmtDT(c.slot_ts)}</b> at ${esc(c.phone)}.` : `We will confirm a time with you (${esc(c.pref)}).`}</p></div>`
      : s.total ? `<div class="card hl mt"><h3>Free call with a doctor</h3><p class="small">A doctor goes through this report with you on a phone call. ${out.length ? 'Recommended: some results are outside the range.' : ''}</p><button class="btn green block" onclick="consultModal(${b.id})">Request a call</button></div>` : ''}
    ${s.total ? (out.length ? `<div class="sec">To discuss with your doctor (${out.length})</div>${out.map(card).join('')}` : '') + (ok.length ? `<div class="sec">In range (${ok.length})</div>${ok.map(card).join('')}` : '')
      : '<div class="card small mt">The lab shared this report as a document. Open the lab report above to read it.</div>'}
    ${d.retests.length ? `<div class="sec">Next tests</div>${d.retests.map(r => `<div class="card small"><b>${esc(r.label)}</b>: ${r.days_left <= 0 ? 'due now' : 'around ' + fmtDate(r.due)} · ${esc(r.reason)}</div>`).join('')}` : ''}
    ${temps.length ? `<div class="sec">Sample journey</div><div class="card"><ul class="steps">${b.collected_at ? `<li class="done"><span class="b">✓</span>Collected ${fmtDT(b.collected_at)}</li>` : ''}
      ${temps.map(t => `<li class="done"><span class="b">✓</span>Cool box ${t.c} °C ${t.at === 'lab' ? 'on arrival at the lab' : 'at collection'} ${t.out ? '<span class="pill amber">outside 2–8 °C</span>' : '<span class="pill green">in range</span>'}</li>`).join('')}
      <li class="done"><span class="b">✓</span>Report ${fmtDT(b.report_at)}</li></ul></div>` : ''}
    <p class="tiny muted center mt">This summary shows where each value sits against the lab’s reference range. It is not a diagnosis. Please discuss your results with a doctor.</p>`;
}

async function shareModal(bid) {
  const d = S.sr && S.sr.booking.id === bid ? S.sr : await api('GET', `/api/patient/bookings/${bid}/results`).catch(() => null);
  const list = (d && d.shares) || [];
  modal(`<div class="row"><h3>Share with your doctor</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <p class="small muted">Creates a private link to this report with each result, the lab range and earlier values. Anyone with the link can open it until it expires. You can stop it at any time.</p>
    <label class="f">Link works for</label><div>${[[1, '1 day'], [7, '7 days'], [30, '30 days']].map(([n, l]) => `<span class="chip ${n === 7 ? 'on' : ''}" data-d="${n}" onclick="$$('[data-d]').forEach(c=>c.classList.remove('on'));this.classList.add('on')">${l}</span>`).join('')}</div>
    <button class="btn block mt" id="shgo">Create link</button><div id="shout"></div>
    ${list.length ? `<div class="sec">Active links</div>${list.map(s => `<div class="row small card"><span>Expires ${fmtDay(s.expires)} · opened ${s.views} time${s.views === 1 ? '' : 's'}</span><button class="btn sm plain red-t" onclick="stopShare('${s.token}',${bid})">Stop</button></div>`).join('')}` : ''}`, { nofocus: true });
  $('#shgo').onclick = async () => {
    const days = parseInt(($('[data-d].on') || {}).dataset?.d || 7);
    const r = await act(() => api('POST', `/api/patient/bookings/${bid}/share`, { days })); if (!r) return;
    const url = location.origin + r.url;
    const msg = `My lab report from ${BRAND().name} (link works for ${r.days} day${r.days > 1 ? 's' : ''}): ${url}`;
    $('#shout').innerHTML = `<div class="note small mt" style="word-break:break-all">${esc(url)}</div>
      <div class="row gap mt"><a class="btn green grow" href="https://wa.me/?text=${encodeURIComponent(msg)}" target="_blank" rel="noopener">WhatsApp</a><button class="btn ghost grow" id="shcp">Copy link</button></div>`;
    $('#shcp').onclick = async () => { try { await navigator.clipboard.writeText(url); toast('Link copied'); } catch (e) { prompt('Copy this link', url); } };
    if (S.sr) S.sr.shares = [{ token: r.token, expires: r.expires, views: 0 }, ...(S.sr.shares || [])];
  };
}
async function stopShare(tok, bid) { if (await act(() => api('POST', `/api/patient/shares/${tok}/revoke`), 'Link stopped')) { if (S.sr) S.sr.shares = S.sr.shares.filter(s => s.token !== tok); shareModal(bid); } }

function consultModal(bid) {
  modal(`<h3>Free call with a doctor</h3><p class="small muted">A registered doctor calls you to explain the report and answer questions. Prescriptions are not given on this call.</p>
    <label class="f">Best time to call</label><div>${['Morning (9–12)', 'Afternoon (12–4)', 'Evening (4–8)', 'Any time'].map((p, i) => `<span class="chip ${i === 3 ? 'on' : ''}" data-p="${esc(p)}" onclick="$$('[data-p]').forEach(c=>c.classList.remove('on'));this.classList.add('on')">${esc(p)}</span>`).join('')}</div>
    <label class="f" for="cph">Number to call</label><input class="in" id="cph" inputmode="numeric" maxlength="10" value="${esc(S.user.phone)}">
    <label class="f" for="cq">Your question (optional)</label><textarea class="in" id="cq" rows="3" maxlength="400" placeholder="e.g. Is my sugar level a concern? Should I repeat the test?"></textarea>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn green" id="cgo">Request call</button></div>`, { nofocus: true });
  $('#cgo').onclick = async () => {
    if (await act(() => api('POST', '/api/patient/consults', { booking_id: bid, pref: $('[data-p].on').dataset.p, phone: $('#cph').value, question: $('#cq').value }), 'Request sent. We will confirm the time.')) { closeModal(); smartReport(bid); }
  };
}

/* ---------------------------------------------------------------- checkup finder */
function finderModal() {
  const cz = [['sugar', 'Diabetes in the family or high sugar'], ['heart', 'High BP, cholesterol or heart'], ['tired', 'Tiredness, body ache or hair fall'], ['thyroid', 'Weight change or thyroid'], ['liver', 'Alcohol, fatty liver or long-term medicines'], ['fever', 'Fever right now']];
  modal(`<div class="row"><h3>Find the right checkup</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <div class="row gap"><div class="grow"><label class="f" for="fa">Age</label><input class="in" id="fa" inputmode="numeric" maxlength="3" placeholder="e.g. 45"></div>
      <div class="grow"><label class="f" for="fg">Gender</label><select class="in" id="fg"><option value="">Prefer not to say</option><option value="female">Female</option><option value="male">Male</option></select></div></div>
    <label class="f">Anything on your mind? (choose any)</label><div>${cz.map(([k, l]) => `<span class="chip" data-c="${k}" onclick="this.classList.toggle('on')">${esc(l)}</span>`).join('')}</div>
    <button class="btn block mt" id="fgo">Suggest tests</button><div id="fout"></div>`, { nofocus: true });
  $('#fgo').onclick = async () => {
    const r = await act(() => api('POST', '/api/patient/finder', { age: $('#fa').value, gender: $('#fg').value, concerns: $$('[data-c].on').map(c => c.dataset.c) })); if (!r) return;
    $('#fout').innerHTML = `<div class="sec">Suggested for you</div>${r.picks.map(p => `<div class="card"><div class="row"><b>${esc(p.name)}</b><span class="price">${p.mrp > p.price ? `<s>${rupee(p.mrp)}</s> ` : ''}<b>${rupee(p.price)}</b></span></div>
      <div class="small">${esc(p.why)}</div>${p.includes ? `<div class="tiny muted">${esc(p.includes)}</div>` : ''}<div class="row mt">${p.fasting ? '<span class="pill amber">Fasting 10–12 h</span>' : '<span class="pill green">No fasting</span>'}<a class="btn sm" href="#/p/book?test=${p.id}" onclick="closeModal()">Book</a></div></div>`).join('')}
      <p class="tiny muted">${esc(r.note)}</p>`;
  };
}

/* ---------------------------------------------------------------- wallet and referral */
async function patientWallet() {
  $('#app').innerHTML = mobileShell('Wallet', 'Credit and refer a friend', '<div id="pw">Loading…</div>', { nav: patientNav(''), role: 'patient' });
  const d = await act(() => api('GET', '/api/patient/wallet')); if (!d || !$('#pw')) return;
  const R = d.rules || { max_pct: d.max_pct, min_order: 0, welcome: 0, reward: d.reward, friend: d.welcome };
  const msg = `I book lab tests and order medicines with ${BRAND().name}. Sign up with my code ${d.ref_code}: we both get ₹${R.friend} when you complete your first order. ${location.origin}/app`;
  const KIND = { referral: 'Referral reward', welcome: 'Welcome credit', used: 'Used on a booking', refund: 'Returned', cashback: 'Cashback', admin: 'Added by support' };
  $('#pw').innerHTML = `<div class="card hero-card"><div class="small">Wallet balance</div><div class="big-num light">${rupee(d.balance)}</div>
      <p class="small">Use it on tests${R.on_meds ? ' and medicines' : ''}: up to ${R.max_pct}% of an order of ${rupee(R.min_order)} or more. Tick “Use wallet” when you pay.</p>
      ${d.pending ? `<div class="note small mt">${rupee(d.pending)} on the way: ${d.pending_me ? `${rupee(d.pending_me)} for you when your first order is complete` : ''}${d.pending_me && d.pending_friends ? '; ' : ''}${d.pending_friends ? `${rupee(d.pending_friends)} when your friends complete their first order` : ''}.</div>` : ''}
      <a class="btn light block mt" href="#/p/book">Book a test</a></div>
    <div class="sec">Refer a friend</div><div class="card"><p class="small">When a friend joins with your code and completes their first order (a test or medicines), <b>you get ₹${R.reward}</b> and <b>they get ₹${R.friend}</b>.</p>
      <div class="codebox row mt"><span class="small muted">Your code</span><span class="big-code">${esc(d.ref_code)}</span></div>
      <div class="row gap mt"><a class="btn green grow" href="https://wa.me/?text=${encodeURIComponent(msg)}" target="_blank" rel="noopener">WhatsApp</a><button class="btn ghost grow" onclick="navigator.clipboard.writeText('${esc(d.ref_code)}').then(()=>toast('Code copied')).catch(()=>{})">Copy code</button></div>
      ${d.friends.length ? `<div class="tiny muted mt">Friends who joined: ${d.friends.map(f => `${esc(f.name)}${f.rewarded ? ' ✓' : ' (first order pending)'}`).join(', ')}</div>` : ''}</div>
    ${d.can_apply ? `<div class="card"><h3>Got a code from a friend?</h3><div class="row gap mt"><input class="in" id="rcode" placeholder="e.g. ANKIT250" style="text-transform:uppercase" aria-label="Referral code"><button class="btn nowrap" onclick="applyRef()">Apply</button></div></div>` : ''}
    <div class="sec">History</div><div class="card">${d.tx.length ? `<table class="mini">${d.tx.map(t => `<tr><td>${esc(KIND[t.kind] || t.kind)}<div class="tiny muted">${esc(t.note)} · ${fmtDay(t.ts)}</div></td><td class="r ${t.amount < 0 ? '' : 'ok'}"><b>${t.amount < 0 ? '−' : '+'} ${rupee(Math.abs(t.amount))}</b></td></tr>`).join('')}</table>` : '<div class="small muted">No wallet activity yet.</div>'}</div>
    <p class="tiny muted center mt">Wallet credit cannot be withdrawn as cash. Credit from cancelled bookings comes back here straight away.</p>`;
}
async function applyRef() { const r = await act(() => api('POST', '/api/patient/wallet/apply-code', { code: $('#rcode').value })); if (r) { toast(`Code applied: ₹${r.pending} comes to you with your first completed order`); patientWallet(); } }
