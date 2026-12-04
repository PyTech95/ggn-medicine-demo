'use strict';
/* Distributor panel: medicine and supply deliveries through the shared rider network */
const DIST_TABS = [['', 'Dashboard'], ['orders', 'Orders'], ['new', 'New order'], ['recipients', 'Recipients'], ['products', 'Products'], ['statement', 'COD and statement']];

async function distPage(tab = '') {
  $('#app').innerHTML = deskShell('dist', 'Distributor', DIST_TABS, tab || '', '<div id="dst">Loading…</div>');
  refreshBell();
  const load = async () => { const d = await api('GET', '/api/dist/home').catch(() => null); if (d) S.dist = d; return d; };
  if (!tab) {
    $('#dst').innerHTML = `<div id="dkpi"></div><div class="grid2"><div class="panel"><div class="ph">Live deliveries<span class="tiny muted">W warehouse · ⬇ customer · rider dots move live</span></div><div id="dmap" class="map tall flat"></div></div>
      <div class="panel"><div class="ph">Needs your attention</div><div id="datt" class="pb"></div></div></div><div class="panel mt"><div class="ph">Today’s orders<a class="btn sm" href="#/dist/new">New order</a></div><div class="scroll-x" id="dtoday"></div></div>`;
    mkMap('dmap');
    every(3500, async () => {
      const d = await load(); if (!d || !$('#dkpi')) return;
      const k = d.kpi;
      $('#dkpi').innerHTML = `<div class="d-head"><div><h1>${esc(d.distributor.name)}</h1><div class="muted">${esc(d.distributor.address)}</div></div></div>
        <div class="kpis"><div class="kpi"><div class="l">Orders today</div><div class="v">${k.today}</div></div><div class="kpi"><div class="l">Waiting for a rider</div><div class="v">${k.waiting}</div></div>
        <div class="kpi"><div class="l">On the way</div><div class="v">${k.in_transit}</div></div><div class="kpi good"><div class="l">Delivered today</div><div class="v">${k.delivered_today}</div></div>
        <div class="kpi warn"><div class="l">Failed / returning</div><div class="v">${k.failed}</div></div><div class="kpi"><div class="l">COD to be remitted</div><div class="v">${rupee(k.cod_pending)}</div></div></div>`;
      const act = d.orders.filter(o => ACT_ALL.includes(o.status));
      const items = [{ lat: d.distributor.lat, lng: d.distributor.lng, color: '#0E5E6F', label: 'W', pin: true, tip: 'Warehouse' }];
      act.forEach(o => { items.push({ lat: o.drop_lat, lng: o.drop_lng, color: o.status === 'FAILED' ? '#B42318' : '#C2410C', label: '⬇', pin: true, tip: `${o.code} · ${o.drop_name}` }); if (o.rider) items.push({ lat: o.rider.lat, lng: o.rider.lng, color: '#15936B', label: initials(o.rider.name), tip: `${o.rider.name} · ${o.code}`, z: 500 }); });
      drawMap('dmap', items);
      const t0a = new Date(S.cfg.today + 'T00:00:00+05:30').getTime() / 1000;
      const att = d.orders.filter(o => ['FAILED', 'RETURNING'].includes(o.status) || (o.status === 'RETURNED' && o.updated >= t0a) || (o.status === 'BOOKED' && o.flags && o.flags.no_rider_logged) || (o.sla_left_min != null && o.sla_left_min < 30 && ['OUT_FOR_DELIVERY', 'ASSIGNED', 'EN_ROUTE', 'ARRIVED'].includes(o.status)));
      $('#datt').innerHTML = att.length ? att.map(o => `<div class="alert"><span class="d ${o.status === 'FAILED' ? 'crit' : 'warn'}"></span><div class="grow"><b>${esc(o.code)} · ${esc(o.drop_name)}</b><div class="small muted">${pill(o.status, 'delivery')} ${esc(o.fail_reason || (o.sla_left_min != null ? slaText(o) : ''))}</div>
        <div class="acts">${['FAILED', 'RETURNED'].includes(o.status) ? `<button class="btn sm" onclick="reattempt(${o.id})">Deliver again</button>` : ''}<button class="btn sm ghost" onclick="orderModal(${o.id})">Details</button></div></div></div>`).join('') : '<div class="small muted">Nothing needs attention. All orders are on track.</div>';
      const t0 = new Date(S.cfg.today + 'T00:00:00+05:30').getTime() / 1000;
      $('#dtoday').innerHTML = orderTable(d.orders.filter(o => o.created >= t0));
    });
  } else if (tab === 'orders') {
    S.dFilter = S.dFilter || 'open';
    every(4000, async () => { const d = await load(); if (!d || !$('#dst')) return; $('#dst').innerHTML = ordersView(d); });
  } else if (tab === 'new') { await load(); $('#dst').innerHTML = newOrderView(S.dist); initOrderForm(); }
  else if (tab === 'recipients') { await load(); $('#dst').innerHTML = recipientsView(S.dist); }
  else if (tab === 'products') { await load(); $('#dst').innerHTML = productsView(S.dist); }
  else if (tab === 'statement') { await load(); $('#dst').innerHTML = distStatementView(S.dist); }
}
function orderTable(rows) {
  if (!rows.length) return '<div class="pb small muted">No orders here.</div>';
  return `<table class="tbl"><thead><tr><th>Order</th><th>Created</th><th>Deliver to</th><th>Items</th><th>Invoice</th><th>COD</th><th>Status</th><th>Rider</th><th>Deadline</th><th></th></tr></thead><tbody>
  ${rows.map(o => `<tr><td><b>${esc(o.code)}</b>${o.subtype === 'return' ? '<div class="tiny muted">return pickup</div>' : ''}${o.attempt > 1 ? `<div class="tiny muted">attempt ${o.attempt}</div>` : ''}</td><td class="small nowrap">${fmtTime(o.created)}<div class="tiny muted">${fmtDay(o.created)}</div></td>
    <td>${esc(o.drop_name)}<div class="tiny muted">${esc(o.sector || '')}</div></td><td class="small">${esc(itemsText(o) || '—')}${o.cold_chain ? ' <span class="pill teal">cold</span>' : ''}</td><td class="small">${esc(o.invoice_no || '—')}<div class="tiny muted">${o.invoice_value ? rupee(o.invoice_value) : ''}</div></td>
    <td class="small">${o.cod_amount ? rupee(o.cod_amount) : '—'}</td><td>${pill(o.status, 'delivery')}</td><td class="small">${esc(o.rider ? o.rider.name : o.offer_rider ? 'Offered: ' + o.offer_rider : '—')}</td>
    <td class="small nowrap">${o.sla_left_min != null && ACT_ALL.includes(o.status) ? esc(slaText(o)) : ''}</td>
    <td class="nowrap"><button class="btn sm plain" onclick="orderModal(${o.id})">Details</button></td></tr>`).join('')}</tbody></table>`;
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
    ${o.pod_otp && S.cfg.demo && o.subtype !== 'return' && !['DELIVERED', 'CANCELLED', 'RETURNED'].includes(o.status) ? `<div>Customer OTP</div><div><span class="demo-help">Demo: ${esc(o.pod_otp)} (sent to the customer by SMS)</span></div>` : ''}</div>
    <div class="sec">Activity</div><div class="log">${o.events.map(e => `<div><span>${fmtTime(e.ts)}</span><span>${esc(e.text)}</span></div>`).join('')}</div>
    <div class="row gap mt wrap">${o.track_url ? `<button class="btn sm ghost" onclick="shareLink('${esc(o.track_url)}','Track ${esc(o.code)}')">Share tracking link</button>` : ''}
      ${['FAILED', 'RETURNED', 'RETURNING'].includes(o.status) ? `<button class="btn sm" onclick="reattempt(${o.id})">Deliver again</button>` : ''}
      ${['BOOKED', 'OFFERED', 'ASSIGNED', 'EN_ROUTE', 'ARRIVED'].includes(o.status) ? `<button class="btn sm ghost danger" onclick="cancelOrder(${o.id})">Cancel order</button>` : ''}
      <button class="btn sm" onclick="closeModal()">Close</button></div>`, { wide: true, nofocus: true });
}
async function reattempt(id) { if (await act(() => api('POST', `/api/dist/orders/${id}/reattempt`), 'Re-attempt booked')) closeModal(); }
async function cancelOrder(id) { if (await confirmBox('Cancel this order?', 'The rider is told immediately. No delivery fee is charged.', 'Cancel order')) await act(() => api('POST', `/api/dist/orders/${id}/cancel`), 'Order cancelled'); }

function newOrderView(d) {
  return `<div class="d-head"><div><h1>New order</h1><div class="muted">The nearest free logistics rider is assigned automatically. The customer gets an SMS with the delivery OTP and a tracking link.</div></div></div>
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
  if (r) { toast(`Order ${r.code} created; finding a rider`); location.hash = '#/dist'; }
}
async function importCsv() {
  const r = await act(() => api('POST', '/api/dist/orders/import', { csv: $('#ocsv').value }));
  if (r) $('#ocsvr').innerHTML = `<b>${r.created.length} order(s) created</b> ${esc(r.created.join(', '))}${r.errors.length ? `<div class="err">${r.errors.map(esc).join('<br>')}</div>` : ''}`;
}
function recipientsView(d) {
  return `<div class="d-head"><div><h1>Recipients</h1><div class="muted">Pharmacies, clinics, hospitals and labs you deliver to</div></div><button class="btn" onclick="recipientModal()">+ Add recipient</button></div>
  <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Name</th><th>Type</th><th>Contact</th><th>Address</th><th>Zone</th><th></th></tr></thead><tbody>
  ${d.recipients.map(r => `<tr><td><b>${esc(r.name)}</b></td><td>${esc(r.kind)}</td><td class="small">${esc(r.contact)}<div class="tiny muted">${esc(r.phone)}</div></td><td class="small">${esc(r.address)}<div class="tiny muted">${esc(r.sector)}</div></td><td>${esc(r.zone_id || '—')}</td>
    <td class="nowrap"><button class="btn sm ghost" onclick='recipientModal(${JSON.stringify(r).replace(/'/g, '&#39;')})'>Edit</button> <button class="btn sm plain" onclick="delRecipient(${r.id})">Remove</button></td></tr>`).join('')}</tbody></table></div></div>`;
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
  <div class="panel"><div class="scroll-x"><table class="tbl"><thead><tr><th>Product</th><th>Pack</th><th>MRP (₹)</th><th>Cold chain</th><th></th></tr></thead><tbody>
  ${d.products.map(p => `<tr><td><b>${esc(p.name)}</b></td><td class="small">${esc(p.pack)}</td><td><input class="in" style="width:100px" id="pm${p.id}" value="${p.mrp}" inputmode="numeric" aria-label="MRP"></td><td><input type="checkbox" id="pc${p.id}" ${p.cold_chain ? 'checked' : ''} aria-label="Cold chain"></td>
    <td><button class="btn sm ghost" onclick="saveProduct(${p.id},'${esc(p.name)}','${esc(p.pack)}')">Save</button></td></tr>`).join('')}</tbody></table></div></div>
  <div class="panel mt"><div class="ph">Add a product</div><form class="pb row gap wrap" onsubmit="event.preventDefault();addProduct()"><input class="in grow" id="npn" placeholder="Name" aria-label="Name"><input class="in grow" id="npp" placeholder="Pack, e.g. Box of 10 x 10" aria-label="Pack"><input class="in" style="width:110px" id="npm" placeholder="MRP" inputmode="numeric" aria-label="MRP"><label class="row gap small"><input type="checkbox" id="npc"> Cold chain</label><button class="btn">Add</button></form></div>`;
}
async function saveProduct(id, name, pack) { await act(() => api('POST', '/api/dist/products', { id, name, pack, mrp: parseFloat($('#pm' + id).value) || 0, cold_chain: $('#pc' + id).checked }), 'Saved'); }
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
