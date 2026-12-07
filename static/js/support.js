'use strict';
/* Help desk for every role (tickets), and the Admin screens for support, website enquiries, medicine orders and email. */

const TK_ST = { open: ['Waiting for us', 'amber'], answered: ['Replied', 'teal'], closed: ['Closed', 'grey'] };
const tkPill = s => { const [l, c] = TK_ST[s] || [s, 'grey']; return `<span class="pill ${c}">${esc(l)}</span>`; };
const MO_ST = { RX_REVIEW: ['Pharmacist checking', 'amber'], QUOTED: ['Quote ready', 'teal'], CONFIRMED: ['Packing', 'teal'], OUT_FOR_DELIVERY: ['Out for delivery', 'teal'],
  DELIVERED: ['Delivered', 'green'], REJECTED: ['Declined', 'red'], CANCELLED: ['Cancelled', 'grey'], FAILED: ['Delivery failed', 'red'], RETURNED: ['Returned', 'grey'] };
const moPill = s => { const [l, c] = MO_ST[s] || [s, 'grey']; return `<span class="pill ${c}">${esc(l)}</span>`; };

/* ------------------------------------------------------------ tickets for patients, riders, labs and distributors */
async function helpDesk(el, opts = {}) {
  const d = await act(() => api('GET', '/api/tickets'));
  if (!d || !$(el)) return;
  S.help = d;
  $(el).innerHTML = `${opts.head || ''}
    <div class="card"><h3>Talk to us</h3><p class="small muted">Call <a href="tel:${esc(d.support.phone)}">${esc(d.support.phone)}</a> (7 am–9 pm) or write below. We usually reply within a few working hours, here and by email.</p>
    <button class="btn block" onclick="newTicketModal()">Write to support</button></div>
    <div class="sec">Your requests</div>
    ${d.tickets.length ? d.tickets.map(t => `<button class="card bcard acc" onclick="ticketModal(${t.id})"><div class="row"><b>${esc(t.subject)}</b>${tkPill(t.status)}</div>
      <div class="small muted">${esc(t.code)} · ${esc(t.category)} · ${fmtDT(t.updated)}${t.unread_user ? ' · <b class="teal-t">new reply</b>' : ''}</div></button>`).join('')
      : '<div class="card small muted">No requests yet. If something went wrong with a booking or payment, write to us and we will sort it out.</div>'}`;
}
function newTicketModal(ref = '') {
  const cats = (S.help && S.help.categories) || ['Other'];
  modal(`<h3>Write to support</h3>
    <label class="f" for="tkc">Topic</label><select class="in" id="tkc">${cats.map(c => `<option>${esc(c)}</option>`).join('')}</select>
    <label class="f" for="tks">Subject</label><input class="in" id="tks" maxlength="120" placeholder="In a few words">
    <label class="f" for="tkr">Booking or order number (optional)</label><input class="in" id="tkr" value="${esc(ref)}" placeholder="e.g. GGN-10234">
    <label class="f" for="tkt">What happened?</label><textarea class="in" id="tkt" rows="4"></textarea>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="tkgo">Send</button></div>`);
  $('#tkgo').onclick = async () => {
    const t = await act(() => api('POST', '/api/tickets', { category: $('#tkc').value, subject: $('#tks').value, ref: $('#tkr').value, text: $('#tkt').value }), 'Sent. We will reply soon.');
    if (t) { closeModal(); route(); }
  };
}
function convo(t, staff) {
  return `<div class="chat tall">${t.messages.map(m => `<div class="msg ${(!!m.by_staff) === staff ? 'me' : ''}"><div class="w">${esc(m.name)}${m.by_staff && !staff ? ' · support' : ''} · ${fmtDT(m.ts)}</div>${esc(m.text).replace(/\n/g, '<br>')}</div>`).join('')}</div>`;
}
async function ticketModal(id) {
  const t = await act(() => api('GET', '/api/tickets/' + id));
  if (!t) return;
  modal(`<div class="row"><h3>${esc(t.subject)}</h3>${tkPill(t.status)}</div><div class="small muted">${esc(t.code)} · ${esc(t.category)}${t.ref ? ' · ' + esc(t.ref) : ''}</div>
    ${convo(t, false)}
    ${t.status !== 'closed' ? `<label class="f" for="tkm">Reply</label><textarea class="in" id="tkm" rows="3"></textarea>
    <div class="row mt"><button class="btn ghost" id="tkx">Mark as solved</button><button class="btn" id="tkr2">Send</button></div>` : '<p class="small muted mt">This request is closed. Write a new one if you need more help.</p><button class="btn ghost block" onclick="closeModal()">Close</button>'}`);
  if (t.status === 'closed') return;
  $('#tkr2').onclick = async () => { if (await act(() => api('POST', `/api/tickets/${id}/reply`, { text: $('#tkm').value }), 'Sent')) { closeModal(); route(); } };
  $('#tkx').onclick = async () => { if (await act(() => api('POST', `/api/tickets/${id}/close`), 'Closed')) { closeModal(); route(); } };
}

/* ------------------------------------------------------------ Admin: support tickets and website enquiries */
async function adminSupport() {
  const d = await act(() => api('GET', '/api/admin/support' + (S.tkFilter ? '?status=' + S.tkFilter : '')));
  if (!d || !$('#adm')) return;
  const f = S.tkFilter || '';
  const fb = (v, l) => `<button class="${f === v ? 'on' : ''}" onclick="S.tkFilter='${v}';adminSupport()">${l}</button>`;
  const roleName = { patient: 'Patient', rider: 'Rider', lab: 'Lab', distributor: 'Distributor' };
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Support</h1><div class="muted">Requests from patients, riders and partners, and enquiries from the website.</div></div></div>
    <div class="kpis"><div class="kpi warn"><div class="l">Waiting for us</div><div class="v">${d.counts.open || 0}</div></div><div class="kpi"><div class="l">Replied</div><div class="v">${d.counts.answered || 0}</div></div>
      <div class="kpi"><div class="l">New enquiries</div><div class="v">${d.enquiries.filter(e => e.status === 'new').length}</div></div></div>
    <div class="panel"><div class="ph">Tickets<div class="tabs sm">${fb('', 'All')}${fb('open', 'Waiting')}${fb('answered', 'Replied')}${fb('closed', 'Closed')}</div></div>
      <div class="scroll-x"><table class="tbl"><thead><tr><th>Ticket</th><th>From</th><th>Subject</th><th>Updated</th><th>Status</th><th></th></tr></thead><tbody>
      ${d.tickets.map(t => `<tr class="${t.unread_staff ? 'hl-row' : ''}"><td><b>${esc(t.code)}</b><div class="tiny muted">${esc(t.category)}</div></td><td>${esc(t.name)}<div class="tiny muted">${esc(roleName[t.role] || t.role)}</div></td>
        <td>${esc(t.subject)}${t.ref ? `<div class="tiny muted">${esc(t.ref)}</div>` : ''}</td><td class="small nowrap">${fmtDT(t.updated)}</td><td>${tkPill(t.status)}</td>
        <td><button class="btn sm" onclick="adminTicket(${t.id})">Open</button></td></tr>`).join('') || '<tr><td colspan="6" class="muted">No tickets.</td></tr>'}</tbody></table></div></div>
    <div class="panel mt"><div class="ph">Website enquiries</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Received</th><th>Topic</th><th>Name</th><th>Contact</th><th>Message</th><th>Status</th></tr></thead><tbody>
      ${d.enquiries.map(e => `<tr><td class="small nowrap">${fmtDT(e.ts)}</td><td>${esc(e.kind)}</td><td>${esc(e.name)}${e.org ? `<div class="tiny muted">${esc(e.org)}</div>` : ''}</td>
        <td class="small"><a href="tel:${esc(e.phone)}">${esc(e.phone)}</a>${e.email ? `<div><a href="mailto:${esc(e.email)}">${esc(e.email)}</a></div>` : ''}</td>
        <td class="small" style="max-width:340px">${esc(e.message)}${e.note ? `<div class="tiny muted">Note: ${esc(e.note)}</div>` : ''}</td>
        <td><select class="in sm" aria-label="Status" onchange="enquiryStatus(${e.id},this.value)">${['new', 'contacted', 'converted', 'closed'].map(s => `<option ${s === e.status ? 'selected' : ''}>${s}</option>`).join('')}</select>
        <button class="btn sm plain" onclick="enquiryNote(${e.id})">Note</button></td></tr>`).join('') || '<tr><td colspan="6" class="muted">No enquiries yet.</td></tr>'}</tbody></table></div></div>`;
}
async function enquiryStatus(id, status) { await act(() => api('POST', '/api/admin/enquiries/' + id, { status }), 'Updated'); }
async function enquiryNote(id) { const n = await promptBox('Add a note', 'Note for the team', { placeholder: 'e.g. Call fixed for Monday' }); if (n != null) { await act(() => api('POST', '/api/admin/enquiries/' + id, { note: n }), 'Saved'); adminSupport(); } }
async function adminTicket(id) {
  const t = await act(() => api('GET', '/api/tickets/' + id));
  if (!t) return;
  const u = t.user || {};
  modal(`<div class="row"><h3>${esc(t.subject)}</h3>${tkPill(t.status)}</div>
    <div class="small muted">${esc(t.code)} · ${esc(t.category)}${t.ref ? ' · ' + esc(t.ref) : ''} · ${esc(u.name || t.name)} (${esc(u.role || t.role)}) · ${esc(u.phone || '')}${u.email ? ' · ' + esc(u.email) : ''}</div>
    ${convo(t, true)}
    <label class="f" for="atr">Reply (also sent by email)</label><textarea class="in" id="atr" rows="3"></textarea>
    <div class="row mt"><button class="btn ghost" id="atx">Close ticket</button><button class="btn" id="atg">Send reply</button></div>`, { wide: true });
  $('#atg').onclick = async () => { if (await act(() => api('POST', `/api/tickets/${id}/reply`, { text: $('#atr').value }), 'Reply sent')) { closeModal(); adminSupport(); } };
  $('#atx').onclick = async () => { if (await act(() => api('POST', `/api/tickets/${id}/close`), 'Closed')) { closeModal(); adminSupport(); } };
}

/* ------------------------------------------------------------ Admin: patient medicine orders */
async function adminMeds() {
  const d = await act(() => api('GET', '/api/admin/meds' + (S.moFilter ? '?status=' + S.moFilter : '')));
  if (!d || !$('#adm')) return;
  S.admMeds = d;
  const f = S.moFilter || '';
  const fb = (v, l) => `<button class="${f === v ? 'on' : ''}" onclick="S.moFilter='${v}';adminMeds()">${l}</button>`;
  const c = d.counts;
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Medicine orders</h1><div class="muted">Patients upload a prescription, the nearest partner pharmacy quotes, the patient approves, a rider delivers with OTP.</div></div></div>
    <div class="kpis"><div class="kpi warn"><div class="l">Waiting for a quote</div><div class="v">${c.RX_REVIEW || 0}</div></div><div class="kpi"><div class="l">Waiting for the patient</div><div class="v">${c.QUOTED || 0}</div></div>
      <div class="kpi"><div class="l">Being delivered</div><div class="v">${(c.CONFIRMED || 0) + (c.OUT_FOR_DELIVERY || 0)}</div></div><div class="kpi good"><div class="l">Delivered</div><div class="v">${c.DELIVERED || 0}</div></div>
      <div class="kpi"><div class="l">Partner pharmacies</div><div class="v">${d.pharmacies.filter(p => p.active).length}</div></div></div>
    <div class="panel"><div class="ph">Orders<div class="tabs sm">${fb('', 'All')}${fb('RX_REVIEW', 'Quote pending')}${fb('QUOTED', 'Quoted')}${fb('CONFIRMED', 'Packing')}${fb('DELIVERED', 'Delivered')}</div></div>
    <div class="scroll-x"><table class="tbl"><thead><tr><th>Order</th><th>Patient</th><th>Pharmacy</th><th>Items</th><th>Total</th><th>Payment</th><th>Status</th><th></th></tr></thead><tbody>
    ${d.orders.map(o => `<tr><td><b>${esc(o.code)}</b><div class="tiny muted">${fmtDT(o.created)}</div></td><td>${esc(o.patient_name)}<div class="tiny muted">${esc(o.sector || '')}</div></td>
      <td class="small">${esc(o.pharmacy ? o.pharmacy.name : '—')}</td><td class="small" style="max-width:260px">${o.items.length ? esc(o.items.map(i => i.name + ' × ' + i.qty).join(', ')) : `<span class="muted">${esc(o.request || 'Prescription only')}</span>`}</td>
      <td class="nowrap">${o.total ? rupee(o.total) : '—'}</td><td class="small">${esc({ cod: 'Cash on delivery', online: 'Online' }[o.pay_method] || '—')}${o.pay_status === 'paid' ? ' · paid' : ''}</td>
      <td>${moPill(o.status)}${o.delivery ? `<div class="tiny muted">${esc(o.delivery.code)}</div>` : ''}</td>
      <td class="nowrap">${['RX_REVIEW', 'QUOTED'].includes(o.status) && d.pharmacies.length > 1 ? `<button class="btn sm ghost" onclick="moveMed(${o.id})">Move</button>` : ''}${o.track_url ? ` <a class="btn sm plain" href="${esc(o.track_url)}" target="_blank" rel="noopener">Track</a>` : ''}</td></tr>`).join('') || '<tr><td colspan="8" class="muted">No medicine orders yet.</td></tr>'}
    </tbody></table></div></div>`;
}
async function moveMed(id) {
  const ph = S.admMeds.pharmacies.filter(p => p.active);
  const v = await promptBox('Move to another pharmacy', 'Partner pharmacy', { options: ph.map(p => `${p.id} · ${p.name} (${p.sector})`), yes: 'Move' });
  if (v) { await act(() => api('POST', `/api/admin/meds/${id}/pharmacy`, { dist_id: parseInt(v) }), 'Moved'); adminMeds(); }
}

/* ------------------------------------------------------------ Admin → Settings: email */
async function emailPanel(sel) {
  const d = await api('GET', '/api/admin/emails').catch(() => null);
  if (!d || !$(sel)) return;
  const stc = { sent: 'green', simulated: 'grey', skipped: 'grey', failed: 'red' };
  $(sel).innerHTML = `<div class="ph">Email<span class="pill ${d.live ? 'green' : 'amber'}">${d.live ? 'Live · ' + esc(d.host) : 'Not set up: emails are saved here, not sent'}</span></div>
    <div class="pb"><p class="small muted">Login codes, booking confirmations, reports, receipts, reminders, medicine orders and support replies go by email. SMS stays dummy (logged only).
      ${d.live ? 'Sending from <b>' + esc(d.from) + '</b>.' : 'To go live, add SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS and MAIL_FROM in the server environment.'}</p>
      <div class="row gap start"><input class="in" id="tem" type="email" placeholder="Send a test to…" value="${esc(S.user.email || '')}" style="max-width:280px"><button class="btn" onclick="testEmail()">Send test email</button></div></div>
    <div class="scroll-x"><table class="tbl"><thead><tr><th>Time</th><th>To</th><th>Subject</th><th>Status</th><th></th></tr></thead><tbody>
    ${d.emails.slice(0, 40).map(m => `<tr><td class="small nowrap">${fmtDT(m.ts)}</td><td class="small">${esc(m.to_addr)}</td><td class="small">${esc(m.subject)}</td>
      <td><span class="pill ${stc[m.status] || 'grey'}">${esc(m.status)}</span>${m.error ? `<div class="tiny muted">${esc(m.error)}</div>` : ''}</td><td><button class="btn sm plain" onclick="previewEmail(${m.id})">View</button></td></tr>`).join('') || '<tr><td colspan="5" class="muted">No emails yet.</td></tr>'}
    </tbody></table></div>`;
}
async function testEmail() {
  const r = await act(() => api('POST', '/api/admin/email/test', { to: $('#tem').value }));
  if (r) { toast(r.message, r.ok ? 'ok' : 'err'); emailPanel('#emailp'); }
}
function previewEmail(id) {
  modal(`<div class="row"><h3>Email preview</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <iframe class="mail-frame" title="Email preview" sandbox="" src="/api/admin/emails/${id}?t=${encodeURIComponent(S.token)}"></iframe>`, { wide: true });
}
