'use strict';
/* Distributor panel: medicine and supply deliveries through the shared rider network */
const isPharmacy = () => S.user && (S.user.title === 'Partner pharmacy' || (S.dist && S.dist.distributor && S.dist.distributor.retail));
const DIST_TABS = () => [['', 'Dashboard'], ...(isPharmacy() ? [['meds', 'Patient orders']] : []), ['b2b', isPharmacy() ? 'Bulk order from distributors' : 'Orders from shops'], ['orders', 'Deliveries'], ['new', 'New order'], ['recipients', 'Clinics, hospitals, pharmacies'], ['products', isPharmacy() ? 'Products' : 'Products and stock'],
  ['statement', 'COD and statement'], ['plan', 'Plan'], ['support', 'Support']];

async function distPage(tab = '') {
  if (!tab && isPharmacy() && !S.pharmacySeen) { S.pharmacySeen = 1; location.hash = '#/dist/meds'; return; }
  $('#app').innerHTML = deskShell('dist', isPharmacy() ? 'Partner pharmacy' : 'Distributor', DIST_TABS(), tab || '', '<div id="dst">Loading…</div>');
  refreshBell();
  const load = async () => { const d = await api('GET', '/api/dist/home').catch(() => null); if (d) S.dist = d; return d; };
  if (!tab) {
    $('#dst').innerHTML = `<div id="dkpi"></div><div class="grid2"><div class="panel"><div class="ph">Live deliveries<span class="tiny muted">W warehouse · box: customer · rider dots move live</span></div><div id="dmap" class="map tall flat"></div></div>
      <div class="panel"><div class="ph">Needs your attention</div><div id="datt" class="pb"></div></div></div><div class="panel mt"><div class="ph">Today’s orders<a class="btn sm" href="#/dist/new">New order</a></div><div class="scroll-x" id="dtoday"></div></div>`;
    mkMap('dmap');
    every(3500, async () => {
      const d = await load(); if (!d || !$('#dkpi')) return;
      const k = d.kpi;
      setHtml($('#dkpi'), `<div class="d-head"><div><h1>${esc(d.distributor.name)}</h1><div class="muted">${esc(d.distributor.address)}</div></div></div>
        <div class="kpis"><div class="kpi"><div class="l">Orders today</div><div class="v">${k.today}</div></div><div class="kpi"><div class="l">Waiting for a rider</div><div class="v">${k.waiting}</div></div>
        <div class="kpi"><div class="l">On the way</div><div class="v">${k.in_transit}</div></div><div class="kpi good"><div class="l">Delivered today</div><div class="v">${k.delivered_today}</div></div>
        <div class="kpi warn"><div class="l">Failed / returning</div><div class="v">${k.failed}</div></div><div class="kpi"><div class="l">COD to be remitted</div><div class="v">${rupee(k.cod_pending)}</div></div></div>`);
      const act = d.orders.filter(o => ACT_ALL.includes(o.status));
      const items = [{ lat: d.distributor.lat, lng: d.distributor.lng, color: '#0E5E6F', label: 'W', pin: true, tip: 'Warehouse' }];
      act.forEach(o => { items.push({ lat: o.drop_lat, lng: o.drop_lng, color: o.status === 'FAILED' ? '#B42318' : '#C2410C', label: '⬇', pin: true, tip: `${o.code} · ${o.drop_name}` }); if (o.rider) items.push({ lat: o.rider.lat, lng: o.rider.lng, color: '#15936B', label: initials(o.rider.name), tip: `${o.rider.name} · ${o.code}`, z: 500 }); });
      drawMap('dmap', items);
      const t0a = new Date(S.cfg.today + 'T00:00:00+05:30').getTime() / 1000;
      const att = d.orders.filter(o => ['FAILED', 'RETURNING'].includes(o.status) || (o.status === 'RETURNED' && o.updated >= t0a) || (o.status === 'BOOKED' && o.flags && o.flags.no_rider_logged) || (o.sla_left_min != null && o.sla_left_min < 30 && ['OUT_FOR_DELIVERY', 'ASSIGNED', 'EN_ROUTE', 'ARRIVED'].includes(o.status)));
      setHtml($('#datt'), att.length ? att.map(o => `<div class="alert"><span class="d ${o.status === 'FAILED' ? 'crit' : 'warn'}"></span><div class="grow"><b>${esc(o.code)} · ${esc(o.drop_name)}</b><div class="small muted">${pill(o.status, 'delivery')} ${esc(o.fail_reason || (o.sla_left_min != null ? slaText(o) : ''))}</div>
        <div class="acts">${['FAILED', 'RETURNED'].includes(o.status) ? `<button class="btn sm" onclick="reattempt(${o.id})">Deliver again</button>` : ''}<button class="btn sm ghost" onclick="orderModal(${o.id})">Details</button></div></div></div>`).join('') : '<div class="small muted">Nothing needs attention. All orders are on track.</div>');
      const t0 = new Date(S.cfg.today + 'T00:00:00+05:30').getTime() / 1000;
      setHtml($('#dtoday'), orderTable(d.orders.filter(o => o.created >= t0)));
    });
  } else if (tab === 'orders') {
    S.dFilter = S.dFilter || 'open';
    every(4000, async () => { const d = await load(); if (!d || !$('#dst')) return; setHtml($('#dst'), ordersView(d)); });
  } else if (tab === 'new') { await load(); $('#dst').innerHTML = newOrderView(S.dist); initOrderForm(); }
  else if (tab === 'recipients') { await load(); $('#dst').innerHTML = recipientsView(S.dist); }
  else if (tab === 'products') { await load(); $('#dst').innerHTML = productsView(S.dist); }
  else if (tab === 'statement') { await load(); $('#dst').innerHTML = distStatementView(S.dist); }
  else if (tab === 'support') { $('#dst').innerHTML = '<div class="d-head"><div><h1>Support</h1><div class="muted">Write to the operations team about deliveries, COD or patient orders.</div></div></div><div class="narrow-col" id="dsthelp"></div>'; helpDesk('#dsthelp'); }
  else if (tab === 'meds') { every(6000, () => { if (!$('#modal').classList.contains('on')) pharmacyOrders(); }); }
  else if (tab === 'b2b') { await load(); distB2B(); }
  else if (tab === 'plan') { planPanel('#dst'); }
}
function orderTable(rows) {
  if (!rows.length) return '<div class="pb small muted">No orders here.</div>';
  return `<table class="tbl"><thead><tr><th>Order</th><th>Created</th><th>Deliver to</th><th>Items</th><th>Invoice</th><th>COD</th><th>Status</th><th>Rider</th><th>Deadline</th><th></th></tr></thead><tbody>
  ${rows.map(o => `<tr><td><b>${esc(o.code)}</b>${o.subtype === 'return' ? '<div class="tiny muted">return pickup</div>' : ''}${o.attempt > 1 ? `<div class="tiny muted">attempt ${o.attempt}</div>` : ''}</td><td class="small nowrap">${fmtTime(o.created)}<div class="tiny muted">${fmtDay(o.created)}</div></td>
    <td>${esc(o.drop_name)}<div class="tiny muted">${esc(o.sector || '')}</div></td><td class="small">${esc(itemsText(o) || '—')}${o.cold_chain ? ' <span class="pill teal">cold</span>' : ''}</td><td class="small">${esc(o.invoice_no || '—')}<div class="tiny muted">${o.invoice_value ? rupee(o.invoice_value) : ''}</div></td>
    <td class="small">${o.cod_amount ? rupee(o.cod_amount) : '—'}</td><td>${pill(o.status, 'delivery')}</td><td class="small">${esc(o.rider ? o.rider.name : o.offer_rider ? 'Offered: ' + o.offer_rider : '—')}</td>
    <td class="small nowrap">${o.sla_left_min != null && ACT_ALL.includes(o.status) ? esc(slaText(o)) : ''}</td>
    <td class="nowrap"><button class="btn sm plain" onclick="orderModal(${o.id})">Details</button>${needsOtp(o) && !otpBySms(o) && o.contact_main ? ` <a class="btn sm plain" href="${otpWa(o)}" target="_blank" rel="noopener" title="The customer has not received the OTP by SMS">Send OTP</a>` : ''}</td></tr>`).join('')}</tbody></table>`;
}
function ordersView(d) {
  const f = S.dFilter;
  const rows = d.orders.filter(o => f === 'all' || (f === 'open' && (ACT_ALL.includes(o.status) || o.status === 'BOOKED')) || (f === 'done' && o.status === 'DELIVERED') || (f === 'issues' && ['FAILED', 'RETURNING', 'RETURNED', 'CANCELLED'].includes(o.status)));
  const fb = (v, l) => `<button class="${f === v ? 'on' : ''}" onclick="S.dFilter='${v}';$('#dst').innerHTML=ordersView(S.dist)">${l}</button>`;
  return `<div class="d-head"><div><h1>Orders</h1><div class="muted">Last 3 days and everything still open</div></div><a class="btn" href="#/dist/new">New order</a></div>
    <div class="panel"><div class="ph"><div class="tabs sm">${fb('open', 'Open')}${fb('done', 'Delivered')}${fb('issues', 'Failed and returned')}${fb('all', 'All')}</div></div><div class="scroll-x">${orderTable(rows)}</div></div>`;
}
async function orderModal(id) {
  const o = await act(() => api('GET', '/api/bookings/' + id)); if (!o) return;
  modal(`<div class="row"><h3>${esc(o.code)} · ${esc(o.drop_name)}</h3>${pill(o.status, 'delivery')}</div>
    <div class="kv mt"><div>From</div><div>${esc(o.pickup_name)}</div><div>To</div><div>${esc(o.drop_name)}<div class="tiny muted">${esc(o.drop_addr || '')}</div></div>
    <div>Items</div><div>${(o.items || []).map(i => `${esc(i.name)} × ${i.qty}${i.batch ? ` <span class="tiny muted">batch ${esc(i.batch)}${i.expiry ? ', exp ' + esc(i.expiry) : ''}</span>` : ''}`).join('<br>') || '—'}</div>
    <div>Packages</div><div>${o.boxes}${o.cold_chain ? ' · cold chain 2–8 °C' : ''}</div><div>Invoice</div><div>${esc(o.invoice_no || '—')} ${o.invoice_value ? '· ' + rupee(o.invoice_value) : ''}</div>
    <div>Payment</div><div>${o.cod_amount ? 'COD ' + rupee(o.cod_amount) + (o.cod_status ? ' · ' + esc(o.cod_status) : '') : 'Credit / prepaid'}</div><div>Delivery fee</div><div>${rupee(o.delivery_fee)}</div>
    <div>Rider</div><div>${esc(o.rider ? o.rider.name + ' · ' + (o.rider.vehicle_no || '') : '—')}</div>
    ${o.pod_name ? `<div>Received by</div><div>${esc(o.pod_name)}${o.pod_photo_url ? ` · <a href="${esc(o.pod_photo_url)}" target="_blank" rel="noopener">photo</a>` : ''}</div>` : ''}
    ${o.fail_reason ? `<div>Failed</div><div>${esc(o.fail_reason)}</div>` : ''}
    ${o.subtype === 'return' && o.pod_otp && !['DELIVERED', 'CANCELLED'].includes(o.status) ? `<div>Warehouse OTP</div><div><b class="big-code sm">${esc(o.pod_otp)}</b><div class="tiny muted">Give this to the rider when the return reaches you.</div></div>` : ''}
    ${needsOtp(o) ? `<div>Customer OTP</div><div><b class="big-code sm">${esc(o.pod_otp)}</b>
      <div class="tiny muted">${otpBySms(o) ? 'Sent to the customer by SMS. If they cannot find it, read it out or send it again here.' : 'The customer has not received this by SMS. Send it now: the rider needs it at the door to hand over.'}</div>
      ${o.contact_main ? `<a class="btn sm green mt" href="${otpWa(o)}" target="_blank" rel="noopener">Send OTP on WhatsApp</a>` : ''}</div>` : ''}</div>
    <div class="sec">Activity</div><div class="log">${o.events.map(e => `<div><span>${fmtTime(e.ts)}</span><span>${esc(e.text)}</span></div>`).join('')}</div>
    <div class="row gap mt wrap">${o.track_url ? `<button class="btn sm ghost" onclick="shareLink('${esc(o.track_url)}','Track ${esc(o.code)}')">Share tracking link</button>` : ''}
      ${['FAILED', 'RETURNED', 'RETURNING'].includes(o.status) ? `<button class="btn sm" onclick="reattempt(${o.id})">Deliver again</button>` : ''}
      ${['BOOKED', 'OFFERED', 'ASSIGNED', 'EN_ROUTE', 'ARRIVED'].includes(o.status) ? `<button class="btn sm ghost danger" onclick="cancelOrder(${o.id})">Cancel order</button>` : ''}
      <button class="btn sm" onclick="closeModal()">Close</button></div>`, { wide: true, nofocus: true });
}
// The delivery OTP: who must get it and how. SMS carries it when SMS is connected; otherwise the sender passes it on.
const needsOtp = o => !!o.pod_otp && o.subtype !== 'return' && o.subtype !== 'patient' && !['DELIVERED', 'CANCELLED', 'RETURNED'].includes(o.status);
const otpBySms = o => !!(o.flags && o.flags.otp_sms);
function otpWa(o) {
  return waLink(o.contact_main, `Your order ${o.code} from ${o.pickup_name} is on its way. Delivery OTP: ${o.pod_otp}. Tell it to the rider only when you receive the parcel.${o.track_url ? ' Track: ' + location.origin + o.track_url : ''}`);
}
async function reattempt(id) { if (await act(() => api('POST', `/api/dist/orders/${id}/reattempt`), 'Re-attempt booked')) closeModal(); }
async function cancelOrder(id) { if (await confirmBox('Cancel this order?', 'The rider is told immediately. No delivery fee is charged.', 'Cancel order')) await act(() => api('POST', `/api/dist/orders/${id}/cancel`), 'Order cancelled'); }

function newOrderView(d) {
  return `<div class="d-head"><div><h1>New order</h1><div class="muted">The nearest free logistics rider is assigned automatically. ${S.cfg.integrations && S.cfg.integrations.sms ? 'The customer gets the delivery OTP and a tracking link by SMS; you can also see the OTP in the order.' : 'After you create the order, send the customer its delivery OTP from the order (WhatsApp button): the rider needs it at the door.'}</div></div></div>
  <div class="grid2"><div class="panel"><div class="ph">Order details</div><form class="pb" id="of" onsubmit="event.preventDefault();submitOrder()">
    <div class="tabs"><button type="button" class="on" id="ot-d" onclick="setOrderType('')">Delivery</button><button type="button" id="ot-r" onclick="setOrderType('return')">Return pickup from a customer</button></div>
    <label class="f" for="orc">Customer</label><div class="row gap"><select class="in" id="orc" onchange="estimateFee()"><option value="">Choose…</option>${d.recipients.map(r => `<option value="${r.id}">${esc(r.name)} · ${esc(r.sector)}</option>`).join('')}</select><button type="button" class="btn ghost nowrap" onclick="recipientModal(null, r=>{S.dist.recipients.push(r);$('#orc').insertAdjacentHTML('beforeend','<option value='+r.id+' selected>'+esc(r.name)+'</option>');estimateFee()})">+ New</button></div>
    <label class="f">Items</label><datalist id="plist">${d.products.map(p => `<option value="${esc(p.name)}">${esc(p.pack)}${p.cold_chain ? ' · cold chain' : ''}</option>`).join('')}</datalist>
    <div id="olines"></div><button type="button" class="btn sm plain" onclick="addLine()">+ Add item</button>
    <div class="row gap"><div class="grow"><label class="f" for="oinv">Invoice number</label><input class="in" id="oinv" placeholder="e.g. GMD/2612/1045"></div><div class="grow"><label class="f" for="oval">Invoice value (₹)</label><input class="in" id="oval" inputmode="numeric" placeholder="auto from MRP"></div></div>
    <div class="row gap"><div class="grow"><label class="f" for="opk">Packages</label><input class="in" id="opk" value="1" inputmode="numeric"></div><div class="grow" id="codw"><label class="f" for="ocod">Cash on delivery (₹)</label><input class="in" id="ocod" value="0" inputmode="numeric"></div></div>
    <div class="row gap"><div class="grow"><label class="f" for="owin">Deliver within</label><select class="in" id="owin"><option value="90">90 minutes</option><option value="180" selected>3 hours</option><option value="360">6 hours</option><option value="720">Today</option></select></div>
      <div class="grow"><label class="f" for="oveh">Vehicle</label><select class="in" id="oveh" onchange="estimateFee()"><option>Bike</option><option>Van</option></select></div></div>
    <label class="chk mt"><input type="checkbox" id="ocold" onchange="estimateFee()"><div>Cold chain (2–8 °C) <span class="tiny muted">· ticked automatically for cold-chain products</span></div></label>
    <label class="f" for="onote">Note for the rider</label><input class="in" id="onote" placeholder="e.g. Deliver at the back door">
    <div class="sumbar mt"><span id="ofee">Choose a customer to see the delivery fee</span></div>
    <button class="btn green block mt">Create order</button></form></div>
    <div class="panel"><div class="ph">Import many orders (CSV)</div><div class="pb"><p class="small muted">Columns: recipient, invoice_no, invoice_value, cod_amount, packages, cold_chain, items. Items like “Paracetamol 650 mg x 3; ORS sachets x 2”. Recipients must already be in your list.</p>
      <textarea class="in" id="ocsv" rows="8" placeholder="recipient,invoice_no,invoice_value,cod_amount,packages,cold_chain,items">recipient,invoice_no,invoice_value,cod_amount,packages,cold_chain,items
CarePlus Chemists,GMD/2612/2001,2400,2400,1,no,Paracetamol 650 mg x 4; Cetirizine 10 mg x 2
Golf Course Clinic,GMD/2612/2002,7800,0,1,yes,Hepatitis B vaccine x 2</textarea>
      <button class="btn ghost block mt" onclick="importCsv()">Import orders</button><div id="ocsvr" class="small mt"></div></div></div></div>`;
}
function setOrderType(t) { S.oType = t; $('#ot-d').classList.toggle('on', !t); $('#ot-r').classList.toggle('on', !!t); $('#codw').classList.toggle('hide', !!t); }
function initOrderForm() { S.oType = ''; addLine(); }
function addLine() {
  const i = $$('#olines .oline').length;
  $('#olines').insertAdjacentHTML('beforeend', `<div class="oline row gap"><input class="in grow" list="plist" placeholder="Product" aria-label="Product ${i + 1}" onchange="lineChanged()"><input class="in" style="width:70px" placeholder="Qty" inputmode="numeric" aria-label="Quantity"><input class="in" style="width:100px" placeholder="Batch" aria-label="Batch"><input class="in" style="width:110px" type="month" aria-label="Expiry"></div>`);
}
function lineChanged() {
  const cold = $$('#olines .oline').some(l => { const p = S.dist.products.find(x => x.name === $('input', l).value); return p && p.cold_chain; });
  if (cold) $('#ocold').checked = true;
  estimateFee();
}
async function estimateFee() {
  const rid = $('#orc').value; if (!rid) return;
  const r = await api('GET', `/api/dist/estimate?recipient_id=${rid}&cold=${$('#ocold').checked ? 1 : 0}&vehicle=${$('#oveh').value}`).catch(() => null);
  if (r) $('#ofee').innerHTML = `Delivery fee <b>${rupee(r.fee)}</b> · about ${r.km} km by road`;
}
async function submitOrder() {
  const items = $$('#olines .oline').map(l => { const f = $$('input', l); return { name: f[0].value, qty: parseInt(f[1].value) || 0, batch: f[2].value, expiry: f[3].value }; }).filter(i => i.name && i.qty);
  const body = { recipient_id: parseInt($('#orc').value), items, invoice_no: $('#oinv').value, invoice_value: parseInt($('#oval').value) || 0, packages: parseInt($('#opk').value) || 1,
    cod_amount: S.oType ? 0 : parseInt($('#ocod').value) || 0, within_min: parseInt($('#owin').value), vehicle: $('#oveh').value, cold_chain: $('#ocold').checked, notes: $('#onote').value, subtype: S.oType };
  const r = await act(() => api('POST', '/api/dist/orders', body));
  if (r) {
    toast(`Order ${r.code} created; finding a rider`); location.hash = '#/dist';
    if (needsOtp(r) && !otpBySms(r)) setTimeout(() => orderModal(r.id), 900);   // show the OTP to send to the customer
  }
}
async function importCsv() {
  const r = await act(() => api('POST', '/api/dist/orders/import', { csv: $('#ocsv').value }));
  if (r) $('#ocsvr').innerHTML = `<b>${r.created.length} order(s) created</b> ${esc(r.created.join(', '))}${r.errors.length ? `<div class="err">${r.errors.map(esc).join('<br>')}</div>` : ''}${r.created.length && !(S.cfg.integrations && S.cfg.integrations.sms) ? '<div class="note amber small mt">Send each customer their delivery OTP: open Deliveries and use “Send OTP”.</div>' : ''}`;
}
function recipientsView(d) {
  return `<div class="d-head"><div><h1>Clinics, hospitals and pharmacies</h1><div class="muted">The places you supply. Patients never order from a distributor directly.</div></div><button class="btn" onclick="recipientModal()">+ Add recipient</button></div>
  <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Name</th><th>Type</th><th>Contact</th><th>Address</th><th>Zone</th><th></th></tr></thead><tbody>
  ${d.recipients.map(r => `<tr><td><b>${esc(r.name)}</b></td><td>${esc(r.kind)}</td><td class="small">${esc(r.contact)}<div class="tiny muted">${esc(r.phone)}</div></td><td class="small">${esc(r.address)}<div class="tiny muted">${esc(r.sector)}</div></td><td>${esc(r.zone_id || '—')}</td>
    <td class="nowrap"><button class="btn sm ghost" onclick="recipientModal(${jsArg(r)})">Edit</button> <button class="btn sm plain" onclick="recipientLoc(${r.id})">Location link</button> <button class="btn sm plain" onclick="delRecipient(${r.id})">Remove</button></td></tr>`).join('')}</tbody></table></div></div>
  <p class="tiny muted">Not sure of a place’s exact location? Send it the location link: they open it at the place and tap one button, and the map pin updates here.</p>`;
}
function recipientModal(r, after) {
  r = r || {};
  modal(`<h3>${r.id ? 'Edit' : 'Add'} recipient</h3>
    <div class="row gap"><div class="grow"><label class="f" for="rn">Name</label><input class="in" id="rn" value="${esc(r.name || '')}"></div><div><label class="f" for="rk">Type</label><select class="in" id="rk">${['Pharmacy', 'Clinic', 'Hospital', 'Lab'].map(k => `<option ${r.kind === k ? 'selected' : ''}>${k}</option>`).join('')}</select></div></div>
    <div class="row gap"><div class="grow"><label class="f" for="rc">Contact person</label><input class="in" id="rc" value="${esc(r.contact || '')}"></div><div class="grow"><label class="f" for="rp">Mobile (gets the OTP)</label><input class="in" id="rp" inputmode="numeric" maxlength="10" value="${esc(r.phone || '')}"></div></div>
    <label class="f" for="ra">Address</label><input class="in" id="ra" value="${esc(r.address || '')}"><label class="f" for="rg">GST number (optional)</label><input class="in" id="rg" value="${esc(r.gst || '')}">
    <label class="f">Map pin</label><div id="pickmap" class="map" style="height:220px"></div><div id="rsv" class="small muted mt">${r.id ? esc(r.sector) : 'Tap the map to drop a pin.'}</div>
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="rsave">Save</button></div>`, { wide: true });
  let pin = r.lat ? { lat: r.lat, lng: r.lng } : null;
  setTimeout(() => pickLocation('pickmap', r.lat ? [r.lat, r.lng] : null, async (lat, lng) => {
    pin = { lat, lng };
    const sv = await api('GET', `/api/serviceable?lat=${lat}&lng=${lng}`).catch(() => null);
    if (sv) $('#rsv').innerHTML = sv.ok ? `<span class="pill green">Covered</span> ${esc(sv.message)}` : `<span class="pill red">Not covered</span> ${esc(sv.message)}`;
  }), 60);
  $('#rsave').onclick = async () => {
    if (!pin) return toast('Drop a pin on the map', 'err');
    const res = await act(() => api('POST', '/api/dist/recipients', { id: r.id, name: $('#rn').value, kind: $('#rk').value, contact: $('#rc').value, phone: $('#rp').value, address: $('#ra').value, gst: $('#rg').value, lat: pin.lat, lng: pin.lng }), 'Saved');
    if (res) { closeModal(); if (after) after(res); else route(); }
  };
}
async function delRecipient(id) { if (await confirmBox('Remove this recipient?', 'Past orders keep their details.', 'Remove')) { await act(() => api('DELETE', '/api/dist/recipients/' + id), 'Removed'); route(); } }
function productsView(d) {
  return `<div class="d-head"><div><h1>Products</h1><div class="muted">Used to fill orders quickly; cold-chain products switch on cold-box handling</div></div></div>
  <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Product</th><th>Pack</th><th>MRP (₹)</th><th>Your rate to shops (₹)</th><th>Stock</th><th>Cold chain</th><th></th></tr></thead><tbody>
  ${d.products.map(p => `<tr><td><b>${esc(p.name)}</b>${p.stock <= 0 && !isPharmacy() ? ' <span class="pill red">Out of stock</span>' : ''}</td><td class="small">${esc(p.pack)}</td><td><input class="in" style="width:100px" id="pm${p.id}" value="${p.mrp}" inputmode="numeric" aria-label="MRP"></td>
    <td><input class="in" style="width:100px" id="pr${p.id}" value="${p.rate || ''}" inputmode="decimal" aria-label="Rate to shops" placeholder="${p.mrp}"></td><td><input class="in" style="width:90px" id="ps${p.id}" value="${p.stock || 0}" inputmode="numeric" aria-label="Stock"></td><td><input type="checkbox" id="pc${p.id}" ${p.cold_chain ? 'checked' : ''} aria-label="Cold chain"></td>
    <td><button class="btn sm ghost" onclick="saveProduct(${p.id},${jsArg(p.name)},${jsArg(p.pack)})">Save</button></td></tr>`).join('')}</tbody></table></div></div>
  <div class="panel mt"><div class="ph">Add a product</div><form class="pb row gap wrap" onsubmit="event.preventDefault();addProduct()"><input class="in grow" id="npn" placeholder="Name" aria-label="Name"><input class="in grow" id="npp" placeholder="Pack, e.g. Box of 10 x 10" aria-label="Pack"><input class="in" style="width:110px" id="npm" placeholder="MRP" inputmode="numeric" aria-label="MRP"><label class="row gap small"><input type="checkbox" id="npc"> Cold chain</label><button class="btn">Add</button></form></div>`;
}
async function saveProduct(id, name, pack) { await act(() => api('POST', '/api/dist/products', { id, name, pack, mrp: parseFloat($('#pm' + id).value) || 0, rate: parseFloat($('#pr' + id).value) || 0, stock: parseInt($('#ps' + id).value) || 0, cold_chain: $('#pc' + id).checked }), 'Saved'); }
async function addProduct() { if (await act(() => api('POST', '/api/dist/products', { name: $('#npn').value, pack: $('#npp').value, mrp: parseFloat($('#npm').value) || 0, cold_chain: $('#npc').checked }), 'Added')) route(); }
function distStatementView(d) {
  const s = d.statement, p = s.pending;
  return `<div class="d-head"><div><h1>COD and statement</h1><div class="muted">Riders collect cash on delivery for you. Each week the platform pays it to you after deducting delivery fees.</div></div><button class="btn ghost no-print" onclick="print()">Print</button></div>
  <div class="kpis"><div class="kpi"><div class="l">Orders not yet settled</div><div class="v">${p.orders}</div></div><div class="kpi"><div class="l">COD collected</div><div class="v">${rupee(p.cod)}</div></div>
    <div class="kpi"><div class="l">Delivery fees</div><div class="v">− ${rupee(p.fees)}</div></div><div class="kpi ${p.net >= 0 ? 'good' : 'warn'}"><div class="l">${p.net >= 0 ? 'To be paid to you' : 'Fees due from you'}</div><div class="v">${rupee(Math.abs(p.net))}</div></div></div>
  <div class="grid2"><div class="panel"><div class="ph">Remittances</div><div class="scroll-x"><table class="tbl"><thead><tr><th>Date</th><th>Orders</th><th>COD</th><th>Fees</th><th>Net</th><th>Reference</th></tr></thead><tbody>
    ${s.remittances.map(r => `<tr><td>${fmtDay(r.ts)}</td><td>${r.orders}</td><td>${rupee(r.cod)}</td><td>${rupee(r.fees)}</td><td><b>${rupee(r.net)}</b></td><td class="small">${esc(r.ref)}</td></tr>`).join('') || '<tr><td colspan="6" class="muted">None yet.</td></tr>'}</tbody></table></div></div>
  <div class="panel"><div class="ph">Last 30 days</div><div class="pb"><div class="row"><span>Orders</span><b>${s.rows.length}</b></div><div class="row"><span>Delivered</span><b>${s.rows.filter(r => r.status === 'DELIVERED').length}</b></div>
    <div class="row"><span>Returned</span><b>${s.rows.filter(r => r.status === 'RETURNED').length}</b></div><div class="row"><span>Cold-chain orders</span><b>${s.rows.filter(r => r.cold_chain).length}</b></div>
    <div class="row"><span>Delivery fees</span><b>${rupee(s.rows.reduce((a, r) => a + (r.delivery_fee || 0), 0))}</b></div></div></div></div>`;
}


/* ---------------------------------------------------------------- partner pharmacy: patient medicine orders */
async function pharmacyOrders() {
  const d = await api('GET', '/api/dist/meds').catch(() => null);
  if (!S.shopHours) S.shopHours = await api('GET', '/api/dist/shop-hours').catch(() => null);
  if (!d || !$('#dst')) return;
  S.pmo = d;
  const waiting = d.orders.filter(o => o.status === 'RX_REVIEW'), quoted = d.orders.filter(o => o.status === 'QUOTED');
  const packing = d.orders.filter(o => ['CONFIRMED', 'OUT_FOR_DELIVERY', 'FAILED'].includes(o.status));
  const done = d.orders.filter(o => ['DELIVERED', 'REJECTED', 'CANCELLED', 'RETURNED'].includes(o.status));
  const row = o => `<tr class="${o.status === 'RX_REVIEW' ? 'hl-row' : ''}"><td><b>${esc(o.code)}</b><div class="tiny muted">${fmtDT(o.created)}</div></td><td>${esc(o.patient_name)}<div class="tiny muted">${esc(o.sector || '')}</div></td>
    <td class="small" style="max-width:300px">${o.items.length ? esc(o.items.map(i => i.name + ' × ' + i.qty).join(', ')) : esc(o.request || '')}${o.rx_urls.length ? `<div>${o.rx_urls.map((u, i) => `<a href="${esc(u)}" target="_blank" rel="noopener">Prescription ${i + 1}</a>`).join(' · ')}</div>` : o.rx_sample ? '<div class="tiny muted">Sample prescription (demo)</div>' : ''}</td>
    <td class="nowrap">${o.total ? rupee(o.total) : '—'}${o.pay_method ? `<div class="tiny muted">${o.pay_method === 'cod' ? 'Cash on delivery' : 'Paid online'}</div>` : ''}</td>
    <td>${moPill(o.status)}${o.status === 'RX_REVIEW' && o.expires_at ? `<div class="tiny muted">Reply by ${fmtTime(o.expires_at)}</div>` : ''}${o.delivery ? `<div class="tiny muted">${esc(o.delivery.code)}${o.rider ? ' · ' + esc(o.rider.name) + (o.rider.vehicle_no ? ' (' + esc(o.rider.vehicle_no) + ')' : '') : ''}</div>` : ''}${o.status === 'CONFIRMED' && o.otp ? `<div class="otp-chip">OTP <b>${esc(o.otp)}</b></div>${o.finding_rider ? '<div class="tiny muted">Finding a rider…</div>' : ''}` : ''}${['FAILED', 'RETURNED'].includes(o.status) && o.delivery && o.delivery.fail_reason ? `<div class="tiny muted">Not delivered: ${esc(o.delivery.fail_reason)}</div>` : ''}</td>
    <td class="nowrap">${['RX_REVIEW', 'QUOTED'].includes(o.status) ? `<button class="btn sm" onclick="quoteModal(${o.id})">${o.status === 'QUOTED' ? 'Edit quote' : 'Send quote'}</button>` : ''}${o.at_shop ? `<button class="btn sm green" onclick="shopHandover(${o.id})">Rider is here: hand over</button>` : ''}${['FAILED', 'RETURNED'].includes(o.status) && o.booking_id ? `<button class="btn sm" onclick="reattempt(${o.booking_id}).then(pharmacyOrders)">Deliver again</button>` : ''}${o.track_url && o.status === 'OUT_FOR_DELIVERY' ? ` <a class="btn sm" href="${esc(o.track_url)}" target="_blank" rel="noopener">Track rider</a>` : o.track_url ? ` <a class="btn sm plain" href="${esc(o.track_url)}" target="_blank" rel="noopener">Track</a>` : ''}</td></tr>`;
  const table = (rows, empty) => `<div class="scroll-x"><table class="tbl"><thead><tr><th>Order</th><th>Patient</th><th>Prescription / items</th><th>Total</th><th>Status</th><th></th></tr></thead><tbody>${rows.map(row).join('') || `<tr><td colspan="6" class="muted">${empty}</td></tr>`}</tbody></table></div>`;
  $('#dst').innerHTML = `<div class="d-head"><div><h1>Patient orders</h1><div class="muted">Read the prescription, send a priced quote. When the patient approves, pack it; a rider collects it from you and delivers with OTP.</div></div>${shopBar()}</div>
    ${d.retail ? '' : '<div class="note">This account is not set up to receive patient orders. Ask operations to mark it as a partner pharmacy.</div>'}
    <div class="kpis"><div class="kpi warn"><div class="l">Need a quote</div><div class="v">${waiting.length}</div></div><div class="kpi"><div class="l">Waiting for patient</div><div class="v">${quoted.length}</div></div>
      <div class="kpi"><div class="l">Pack and hand over</div><div class="v">${packing.length}</div></div><div class="kpi good"><div class="l">Delivered</div><div class="v">${done.filter(o => o.status === 'DELIVERED').length}</div></div></div>
    <div class="panel"><div class="ph">To do</div>${table([...waiting, ...packing], 'Nothing to do right now.')}</div>
    <div class="panel mt"><div class="ph">Quoted, waiting for the patient</div>${table(quoted, 'No open quotes.')}</div>
    <div class="panel mt"><div class="ph">Closed</div>${table(done.slice(0, 30), 'No closed orders yet.')}</div>`;
}
function quoteModal(id) {
  const o = S.pmo.orders.find(x => x.id === id), prods = S.pmo.products || [];
  S.qfee = o.fee_est ? o.fee_est.fee : null; S.qkm = o.fee_est ? o.fee_est.km : null;
  const items = o.items.length ? o.items : [{ name: '', pack: '', qty: 1, price: '' }];
  const line = (i, k) => `<div class="qrow" data-k="${k}"><input class="in" list="qprods" placeholder="Medicine" value="${esc(i.orig ? i.orig.name : i.name)}" aria-label="Medicine">
    <input class="in" placeholder="Pack" value="${esc(i.pack || '')}" aria-label="Pack"><input class="in" type="number" min="1" value="${i.qty}" aria-label="Quantity">
    <input class="in" type="number" min="0" step="0.5" placeholder="₹ each" value="${i.orig ? i.orig.price : i.price}" aria-label="Price each"><label class="tiny"><input type="checkbox" ${i.cold ? 'checked' : ''}> Cold</label>
    <button class="btn sm plain" onclick="this.parentNode.remove();quoteTotal()" aria-label="Remove">${icon('x')}</button>
    <div class="qalt"><span class="tiny muted">Cheaper same-salt substitute (optional)</span><input class="in" placeholder="e.g. Telmisartan 40 mg · generic" value="${esc(i.alt ? i.alt.name : i.orig ? i.name : '')}" aria-label="Substitute name"><input class="in" type="number" min="0" step="0.5" placeholder="₹ each" value="${i.alt ? i.alt.price : i.orig ? i.price : ''}" aria-label="Substitute price each"></div></div>`;
  modal(`<div class="row"><h3>Quote for ${esc(o.code)}</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div>
    <div class="small">${esc(o.patient_name)} · ${esc(o.addr || o.sector || '')}</div>
    ${o.request ? `<div class="note small mt">Patient wrote: ${esc(o.request)}</div>` : ''}
    <div class="small mt">${o.rx_urls.map((u, i) => `<a class="btn sm ghost" href="${esc(u)}" target="_blank" rel="noopener">Open prescription ${i + 1}</a>`).join(' ') || (o.rx_sample ? '<span class="muted">Sample prescription (demo data)</span>' : '<span class="muted">No prescription uploaded</span>')}</div>
    <datalist id="qprods">${prods.map(p => `<option value="${esc(p.name)}">`).join('')}</datalist>
    <div class="sec">Medicines</div><div id="qlines">${items.map(line).join('')}</div>
    <button class="btn sm ghost" id="qadd">+ Add medicine</button>
    <div class="row gap mt"><div class="grow"><label class="f" for="qdisc">Discount ₹${S.pmo.discount_pct ? ` <button type="button" class="btn sm plain" onclick="shopDiscount()">Apply your ${S.pmo.discount_pct}%</button>` : ''}</label><input class="in" id="qdisc" type="number" min="0" value="${o.discount || 0}"></div>
      <div class="grow"><label class="f" for="qnote">Note to the patient</label><input class="in" id="qnote" value="${esc(o.pharmacist_note || '')}" placeholder="e.g. Generics offered below can save you money"></div></div>
    <div class="sumbar mt" id="qsum"></div>
    <div class="row gap mt"><button class="btn sm ghost" onclick="medChat(${o.id})">Chat with the patient</button>${callButton(o.id, 'Talk with the patient').replace(' mt call-btn', ' call-btn')}<label class="btn sm ghost">Send a photo of the bill or list<input type="file" accept="image/*,.pdf" class="hide" onchange="medPhoto(${o.id}, this)"></label></div>
    <div class="row mt"><button class="btn ghost red-t" id="qrej">Decline order</button><button class="btn" id="qgo">Send quote</button></div>`, { wide: true });
  $('#qadd').onclick = () => { $('#qlines').insertAdjacentHTML('beforeend', line({ name: '', pack: '', qty: 1, price: '' }, Date.now())); quoteTotal(); };
  $('#qlines').addEventListener('input', quoteTotal); $('#qdisc').addEventListener('input', quoteTotal);
  $('#qlines').addEventListener('change', e => {   // fill pack from the product list
    const r = e.target.closest('.qrow'); if (!r || e.target !== $$('input', r)[0]) return;
    const p = prods.find(p => p.name === e.target.value); if (p) { if (!$$('input', r)[1].value) $$('input', r)[1].value = p.pack; $$('input', r)[4].checked = !!p.cold_chain; }
  });
  quoteTotal();
  $('#qgo').onclick = async () => {
    const items = $$('#qlines .qrow').map(r => { const f = $$('input', r); return { name: f[0].value, pack: f[1].value, qty: f[2].value, price: f[3].value, cold: f[4].checked, alt_name: f[5].value, alt_price: f[6].value }; });
    if (await act(() => api('POST', `/api/dist/meds/${id}/quote`, { items, discount: $('#qdisc').value, note: $('#qnote').value }), 'Quote sent to the patient')) { closeModal(); pharmacyOrders(); }
  };
  $('#qrej').onclick = async () => {
    const r = await promptBox('Decline this order', 'Reason the patient will see', { options: ['The prescription is not clear. Please upload a clearer photo.', 'A valid prescription is needed for these medicines.', 'These medicines are out of stock.', 'The prescription has expired.'], yes: 'Decline', cls: 'red' });
    if (r && await act(() => api('POST', `/api/dist/meds/${id}/reject`, { reason: r }), 'Declined')) pharmacyOrders();
  };
}
function shopDiscount() {
  const sub = $$('#qlines .qrow').reduce((t, r) => { const f = $$('input', r); return t + (parseFloat(f[2].value) || 0) * (parseFloat(f[3].value) || 0); }, 0);
  $('#qdisc').value = Math.round(sub * S.pmo.discount_pct / 100); quoteTotal();
}
function quoteTotal() {
  const sub = $$('#qlines .qrow').reduce((t, r) => { const f = $$('input', r); return t + (parseFloat(f[2].value) || 0) * (parseFloat(f[3].value) || 0); }, 0);
  const disc = Math.min(sub, parseFloat($('#qdisc').value) || 0), fee = S.pmo.free_above && sub - disc >= S.pmo.free_above ? 0 : (S.qfee != null ? S.qfee : S.pmo.fee);
  $('#qsum').innerHTML = `<span>Medicines ${rupee(sub)}${disc ? ' − ' + rupee(disc) : ''} + delivery ${fee ? rupee(fee) + (S.qkm ? ` (${S.qkm} km, set by ${esc(BRAND().name)})` : '') : 'free'}</span><b>${rupee(sub - disc + fee)}</b>`;
}

// the rider tells the order OTP at the counter; entering it hands the medicines over and starts the delivery
function shopHandover(id) {
  const o = S.pmo.orders.find(x => x.id === id); if (!o) return;
  modal(`<h3>Hand over ${esc(o.code)}</h3>
    <p class="small">Rider: <b>${esc(o.rider ? o.rider.name : '')}</b>${o.rider && o.rider.vehicle_no ? ' · ' + esc(o.rider.vehicle_no) : ''}. Ask the rider for the order OTP and type it here.</p>
    <label class="f" for="hootp">Order OTP from the rider</label><input class="in big" id="hootp" inputmode="numeric" maxlength="6" autocomplete="off" placeholder="••••">
    <p class="tiny muted mt">It should match the OTP on this order (${esc(o.otp || '')}). After this the patient, you and Admin can follow the rider live.</p>
    <div class="sheet-foot"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn green grow" id="hogo">Hand over to the rider</button></div>`);
  $('#hogo').onclick = async () => {
    const r = await act(() => api('POST', `/api/dist/meds/${id}/handover`, { otp: $('#hootp').value }), 'Handed over. The delivery has started.');
    if (r) { closeModal(); pharmacyOrders(); }
  };
}
