'use strict';
/* v6: location first, then Sign up (choose who you are) or Log in (no role choice: ID and password, or mobile OTP).
   Partner sign-ups for labs, clinics, medical shops and distributors; Admin pages for sign-ups, logins and the website
   (cities served, reviews and videos). */

/* ------------------------------------------------------------ shared screen frame */
function authFrame(title, sub, body, opts = {}) {
  $('#app').innerHTML = `<div class="m-wrap"><div class="m-shell" style="background:#fff"><div class="app-hero ${opts.rider ? 'rider' : ''} ${opts.small ? 'small' : ''}">${LOGO_FULL}<h1 class="${title ? '' : 'vh'}">${esc(title || BRAND().name)}</h1>${sub ? `<p>${sub}</p>` : ''}</div>
    <div class="m-body">${body}
      <p class="tiny muted center mt"><a href="/privacy">Privacy</a> · <a href="/terms">Terms</a> · <a href="/delete-account">Delete account</a>${APP ? '' : ` · <a href="/">${esc(BRAND().name)} website</a>`}</p></div></div></div>`;
}

/* ------------------------------------------------------------ location before anything else (inside the app) */
async function locationFirst() {
  if (!locNeeded() || S.locOk) return true;
  let asked = false;
  try { asked = localStorage.getItem('ggn_loc_asked') === '1'; } catch (e) { /* ignore */ }
  if (asked) return ensureLocation();
  const B = BRAND();
  authFrame('Allow location', `${esc(B.name)} uses your location to find the nearest collector, lab and medical shop, and to pin your address on the map.`,
    `<div class="card"><b>Why we ask</b><ul class="small">
       <li>Show labs and medical shops near you, with distance and delivery charge.</li>
       <li>Send the collector or rider to the right door.</li>
       <li>We use it only while you use the app.</li></ul></div>
     <button class="btn green block mt" id="locgo">Allow location</button>`, { small: true });
  return new Promise(res => {
    $('#locgo').onclick = async () => {
      try { localStorage.setItem('ggn_loc_asked', '1'); } catch (e) { /* ignore */ }
      $('#locgo').disabled = true; $('#locgo').textContent = 'Waiting for your answer…';
      res(await ensureLocation());
    };
  });
}

/* ------------------------------------------------------------ first screen: Sign up or Log in */
async function welcomeScreen() {
  const B = BRAND();
  const acc = S.cfg && S.cfg.demo ? await api('GET', '/api/demo/accounts').catch(() => []) : [];
  const demo = acc.filter(a => DEMO_PICK.includes(a.phone));
  authFrame('', `Lab tests at home and medicines from nearby shops in ${esc(B.city)}.`,
    `<a class="btn block big-btn" href="#/signup">Sign up</a>
     <a class="btn ghost block mt big-btn" href="#/login">Log in</a>
     <p class="tiny muted center mt">Patients, medical shops, labs, clinics, distributors and riders all start here.</p>
     ${demo.length ? `<details class="mt"><summary class="small muted">Demo accounts</summary>${demo.map(u => `<button class="card bcard acc" onclick="demoLogin('${u.phone}')"><div class="row"><div><b>${esc(u.name)}</b><div class="small muted">${esc(u.phone)}</div></div><span class="pill teal">Use</span></div></button>`).join('')}</details>` : ''}`);
}
const DEMO_PICK = ['9810000001', '9810000014', '9810000018', '9810000202', '9810000201', '9810000101', '9810000301', '9810000999'];

/* ------------------------------------------------------------ sign up: choose who you are */
const SIGNUP_ROLES = [
  ['patient', 'Patient', 'Lab tests at home and medicines for you and your family', '🧑'],
  ['diag', 'Diagnostic lab or clinic', 'Home-collection bookings, clinic pickups, reports', '🧪'],
  ['shop', 'Medical shop', 'Prescription orders from your area, bulk buying', '℞'],
  ['distributor', 'Distributor', 'Supply clinics, hospitals and medical shops', '📦'],
  ['rider', 'Rider or sample collector', 'Jobs in your own area, paid every week', '🛵'],
];
async function signupPage(role) {
  if (S.user) { location.hash = HOME[S.user.role]; return; }
  if (APP && !await locationFirst()) return;
  if (role === 'rider') { location.hash = '#/join'; return; }
  if (role === 'patient') return patientSignup();
  if (['diag', 'lab', 'clinic', 'shop', 'distributor'].includes(role)) return partnerSignup(role);
  authFrame('Sign up', 'Who are you signing up as?',
    `<div class="col doors">${SIGNUP_ROLES.map(([k, t, s, i]) => `<a class="card bcard door" href="#/signup/${k}"><span class="ic" aria-hidden="true">${i}</span><div class="grow"><b>${esc(t)}</b><div class="small muted">${esc(s)}</div></div><span aria-hidden="true">›</span></a>`).join('')}</div>
     <p class="small center mt">Already have an account? <a href="#/login">Log in</a></p>
     <a class="btn plain block" href="#/">Back</a>`);
}
function patientSignup() {
  authFrame('Sign up as a patient', 'Your mobile number is your login. We send a one-time code.',
    `<div id="otpbox"><label class="f" for="ph">Mobile number</label><input class="in" id="ph" inputmode="numeric" maxlength="10" placeholder="10-digit mobile number" autocomplete="tel" onkeydown="if(event.key==='Enter')reqOtp()">
      <button class="btn block mt" onclick="reqOtp()">Get OTP</button></div>
     <p class="tiny muted mt">New accounts get ${rupee(S.cfg && S.cfg.settings ? S.cfg.settings.welcome_bonus : 500)} in the wallet. ${S.cfg && S.cfg.integrations && S.cfg.integrations.dummy_otp ? 'SMS is not connected yet: the code is shown on screen.' : ''}</p>
     <p class="small center mt">Already have an account? <a href="#/login">Log in</a></p>
     <a class="btn plain block" href="#/signup">Back</a>`);
  $('#ph').focus();
}

/* ------------------------------------------------------------ partner sign-up: lab, clinic, medical shop, distributor */
const P_KIND = { lab: 'Diagnostic lab', clinic: 'Clinic or collection centre', shop: 'Medical shop', distributor: 'Distributor' };
const P_LIC = { lab: 'NABL or registration number (optional)', clinic: 'Clinic registration number (optional)', shop: 'Drug licence number', distributor: 'Drug licence or GST number' };
function partnerSignup(role) {
  const diag = role === 'diag' || role === 'lab' || role === 'clinic';
  const kind0 = diag ? (role === 'clinic' ? 'clinic' : 'lab') : role;
  S.pLoc = S.loc && S.loc.lat ? { lat: S.loc.lat, lng: S.loc.lng } : null;
  authFrame(`Sign up: ${diag ? 'diagnostic lab or clinic' : P_KIND[role].toLowerCase()}`, 'Tell us about your business. Our team checks it, calls you and sends your login ID and password.',
    `<form id="paf" onsubmit="event.preventDefault();sendPartnerSignup()">
      ${diag ? `<div class="f">Which one are you?</div><div class="row gap">${['lab', 'clinic'].map(k => `<label class="chk grow"><input type="radio" name="pkind" value="${k}" ${k === kind0 ? 'checked' : ''} onchange="$('#plic').textContent=P_LIC[this.value]"><div>${esc(P_KIND[k])}</div></label>`).join('')}</div>` : `<input type="hidden" name="pkind" value="${kind0}">`}
      <label class="f" for="porg">Business name</label><input class="in" id="porg" required maxlength="80" autocomplete="organization">
      <label class="f" for="pcon">Your name</label><input class="in" id="pcon" required maxlength="60" autocomplete="name">
      <label class="f" for="pph">Mobile number</label><input class="in" id="pph" required inputmode="numeric" maxlength="10" autocomplete="tel" placeholder="10-digit mobile number">
      <label class="f" for="pem">Email (we send your login here)</label><input class="in" id="pem" type="email" maxlength="120" autocomplete="email" placeholder="name@business.com">
      <label class="f" for="padr">Address</label><textarea class="in" id="padr" rows="2" maxlength="200" autocomplete="street-address"></textarea>
      <label class="f" for="plno" id="plic">${esc(P_LIC[kind0])}</label><input class="in" id="plno" maxlength="60">
      <div class="f">Business location</div><div id="ploc" class="card small"></div>
      <label class="f" for="pnote">Anything else (optional)</label><textarea class="in" id="pnote" rows="2" maxlength="400" placeholder="Timings, number of branches, tests or brands you deal in"></textarea>
      <label class="hp" aria-hidden="true">Website<input id="pweb" tabindex="-1" autocomplete="off"></label>
      <button class="btn green block mt" type="submit" id="pago">Send sign-up</button></form>
     <p class="small center mt">Already have a login? <a href="#/login">Log in</a></p>
     <a class="btn plain block" href="#/signup">Back</a>`);
  renderPLoc();
}
function renderPLoc() {
  const el = $('#ploc'); if (!el) return;
  el.innerHTML = S.pLoc ? `<div class="row"><div class="grow">📍 Location taken from this phone<div class="tiny muted">${S.pLoc.lat.toFixed(5)}, ${S.pLoc.lng.toFixed(5)}</div></div><button type="button" class="btn sm ghost" onclick="S.pLoc=null;renderPLoc()">Change</button></div><p class="tiny muted mb0">Sign up while you are at the business, so riders find the right place.</p>`
    : `<button type="button" class="btn sm" onclick="pUseLoc()">Use my current location</button>
       <label class="f" for="pmap">or paste a Google Maps link to the place</label><input class="in" id="pmap" placeholder="https://maps.app.goo.gl/… or 28.45, 77.06">`;
}
async function pUseLoc() {
  const r = await getLoc();
  if (!r.lat) return toast(r.err === 'denied' ? 'Location permission was not given. Paste a Google Maps link instead.' : 'Could not get your location. Paste a Google Maps link instead.', 'err');
  S.pLoc = r; renderPLoc();
}
async function sendPartnerSignup() {
  const kind = ($('input[name=pkind]:checked') || $('input[name=pkind]')).value;
  const body = { kind, org: $('#porg').value, contact: $('#pcon').value, phone: $('#pph').value, email: $('#pem').value, address: $('#padr').value,
    licence: $('#plno').value, note: $('#pnote').value, website: $('#pweb').value };
  if (S.pLoc) { body.lat = S.pLoc.lat; body.lng = S.pLoc.lng; } else if ($('#pmap') && $('#pmap').value.trim()) body.maps_link = $('#pmap').value.trim();
  else return toast('Share the business location, or paste a Google Maps link', 'err');
  $('#pago').disabled = true;
  const r = await act(() => api('POST', '/api/partner/apply', body));
  $('#pago').disabled = false;
  if (!r) return;
  $('#paf').outerHTML = `<div class="card hl"><h3>Sign-up received</h3><p class="small">Thank you. Our team will call you on <b>${esc(digitsOnly(body.phone))}</b>, check the details and send your login ID and password${body.email ? ' to ' + esc(body.email) : ''}. New partners get a free trial.</p>
    <a class="btn block mt" href="#/">Done</a></div>`;
}
const digitsOnly = s => String(s || '').replace(/\D/g, '');

/* ------------------------------------------------------------ log in: one screen, no role choice */
async function loginPage(tab) {
  if (S.user && (!APP_ROLE || S.user.role === APP_ROLE)) { location.hash = HOME[S.user.role]; return; }
  if (APP && !await locationFirst()) return;
  const t = tab || S.loginTab || 'pw';
  S.loginTab = t;
  const acc = S.cfg && S.cfg.demo ? await api('GET', '/api/demo/accounts').catch(() => []) : [];
  const demo = acc.filter(a => DEMO_PICK.includes(a.phone));
  authFrame('Log in', '', `<div class="tabs block-tabs" role="tablist">
      <button role="tab" class="${t === 'pw' ? 'on' : ''}" aria-selected="${t === 'pw'}" onclick="loginPage('pw')">User ID and password</button>
      <button role="tab" class="${t === 'otp' ? 'on' : ''}" aria-selected="${t === 'otp'}" onclick="loginPage('otp')">Mobile and OTP</button></div>
    ${t === 'pw' ? `<form id="pwf" class="mt" onsubmit="event.preventDefault();pwLogin()"><label class="f" for="pid">User ID (mobile number or email)</label><input class="in" id="pid" autocomplete="username" maxlength="120" required>
      <label class="f" for="ppw">Password</label><input class="in" id="ppw" type="password" autocomplete="current-password" required>
      <button class="btn block mt">Log in</button></form>
      <p class="tiny muted mt">Forgot the password? Log in with <a href="#/login" onclick="loginPage('otp');return false">Mobile and OTP</a> (a code to your mobile or email), then set a new one in Account → Password.</p>`
    : `<div id="otpbox" class="mt"><label class="f" for="ph">Mobile number or email</label><input class="in" id="ph" maxlength="120" placeholder="98xxxxxxxx or name@email.com" autocomplete="username" onkeydown="if(event.key==='Enter')reqOtp()">
      <button class="btn block mt" onclick="reqOtp()">Get OTP</button></div>
      <p class="tiny muted mt">${S.cfg && S.cfg.integrations && S.cfg.integrations.dummy_otp ? 'SMS is not connected yet: the code is shown on screen and sent by email. ' : ''}A new mobile number makes a patient account.</p>`}
    <p class="small center mt">New here? <a href="#/signup">Sign up</a></p>
    ${demo.length ? `<details class="mt"><summary class="small muted">Demo accounts</summary>${demo.map(u => `<button class="card bcard acc" onclick="demoLogin('${u.phone}')"><div class="row"><div><b>${esc(u.name)}</b><div class="small muted">${esc(u.phone)}</div></div><span class="pill teal">Use</span></div></button>`).join('')}</details>` : ''}
    ${APP ? '<a class="btn plain block" href="#/">Back</a>' : ''}`);
  const f = $(t === 'pw' ? '#pid' : '#ph'); if (f) f.focus();
}

/* ------------------------------------------------------------ Admin: sign-ups and logins */
async function adminSignups() {
  const d = await act(() => api('GET', '/api/admin/signups')); if (!d) return;
  S.su = d;
  const sup = isSuper();
  const opts = Object.entries(d.partners).map(([k, list]) => list.length ? `<optgroup label="${esc({ lab: 'Labs', clinic: 'Clinics', shop: 'Medical shops', distributor: 'Distributors' }[k])}">${list.map(p => `<option value="${k}:${p.id}">${esc(p.name)} · ${esc(p.sector || '')}</option>`).join('')}</optgroup>` : '').join('');
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Sign-ups and logins</h1><div class="muted">Labs, clinics, medical shops and distributors who signed up from the app or website, and logins for partners</div></div></div>
    ${d.riders_applied ? `<div class="note">${d.riders_applied} rider application(s) waiting. <a href="#/admin/riders">Open Riders</a></div>` : ''}
    <div class="panel"><div class="ph">Waiting for approval (${d.pending.length})</div>${d.pending.length ? `<div class="scroll-x"><table class="tbl"><thead><tr><th>Business</th><th>Contact</th><th>Place</th><th>Licence</th><th>Signed up</th><th></th></tr></thead><tbody>
      ${d.pending.map(a => `<tr><td><b>${esc(a.org)}</b><div class="tiny muted">${esc(a.kind_label)}</div>${a.note ? `<div class="tiny">${esc(a.note)}</div>` : ''}</td><td>${esc(a.contact)}<div class="small">${esc(a.phone)}</div><div class="tiny muted">${esc(a.email || 'no email')}</div></td>
        <td class="small">${esc(a.sector)}<div class="tiny muted">${esc(a.address || '')}</div>${a.map ? `<a class="tiny" href="${esc(a.map)}" target="_blank" rel="noopener">Open map ↗</a>` : ''}</td><td class="small">${esc(a.licence || '—')}</td><td class="small">${fmtDT(a.created)}</td>
        <td>${sup ? `<div class="row gap"><button class="btn sm green" onclick="approveSignup(${a.id})">Approve</button><button class="btn sm ghost" onclick="rejectSignup(${a.id})">Reject</button></div>` : '<span class="tiny muted">Super Admin approves</span>'}</td></tr>`).join('')}</tbody></table></div>` : '<div class="pb small muted">No sign-ups waiting.</div>'}</div>
    ${sup ? `<div class="panel mt"><div class="ph">Make a login for a business</div><div class="pb"><p class="small muted">The login ID can be the mobile number (they can also log in with an OTP) or an email. A password is made and shown once, and emailed if there is an email.</p>
      <div class="grid2"><div><label class="f" for="mlp">Business</label><select class="in" id="mlp">${opts}</select>
        <label class="f" for="mln">Name of the person or desk</label><input class="in" id="mln" maxlength="60" placeholder="e.g. Front desk"></div>
      <div><div class="f">Login ID</div><div class="row gap"><label class="chk grow"><input type="radio" name="mlby" value="phone" checked onchange="mlBy()"><div>Mobile number</div></label><label class="chk grow"><input type="radio" name="mlby" value="email" onchange="mlBy()"><div>Email</div></label></div>
        <label class="f" for="mlph" id="mlphl">Mobile number</label><input class="in" id="mlph" inputmode="numeric" maxlength="10">
        <label class="f" for="mlem" id="mleml">Email (optional: login details are sent here)</label><input class="in" id="mlem" type="email" maxlength="120"></div></div>
      <button class="btn mt" onclick="makeLogin()">Make login and password</button></div></div>` : ''}
    <div class="panel mt"><div class="ph">Recently handled</div>${d.done.length ? `<div class="scroll-x"><table class="tbl"><thead><tr><th>Business</th><th>Type</th><th>Mobile</th><th>Result</th><th>When</th></tr></thead><tbody>
      ${d.done.map(a => `<tr><td><b>${esc(a.org)}</b></td><td class="small">${esc(a.kind_label)}</td><td class="small">${esc(a.phone)}</td><td>${a.status === 'approved' ? '<span class="pill green">Approved</span>' : `<span class="pill grey">Rejected</span>${a.reason ? `<div class="tiny muted">${esc(a.reason)}</div>` : ''}`}</td><td class="small">${fmtDT(a.decided)}</td></tr>`).join('')}</tbody></table></div>` : '<div class="pb small muted">Nothing yet.</div>'}</div>`;
}
function mlBy() {
  const em = $('input[name=mlby]:checked').value === 'email';
  $('#mlphl').textContent = em ? 'Mobile number (not needed)' : 'Mobile number';
  $('#mleml').textContent = em ? 'Email (this is the login ID)' : 'Email (optional: login details are sent here)';
  $('#mlph').disabled = em;
}
async function makeLogin() {
  const [kind, id] = ($('#mlp').value || ':').split(':');
  if (!id) return toast('Choose the business', 'err');
  const r = await act(() => api('POST', '/api/admin/logins', { kind, partner_id: +id, name: $('#mln').value, login_by: $('input[name=mlby]:checked').value, phone: $('#mlph').value, email: $('#mlem').value }));
  if (r) { showLogin(r); }
}
function showLogin(r) {
  modal(`<h3>Login for ${esc(r.name)}</h3><p class="small">User ID: <b>${esc(r.ident)}</b>${r.login_by === 'phone' ? ' (they can also log in with an OTP on this number)' : ''}</p><div class="big-code" style="font-size:26px;letter-spacing:2px">${esc(r.password)}</div>
    <p class="small muted mt">Share it with them privately. It is not shown again; make a new one from Labs and partners if it is lost. They can change it after logging in.</p><button class="btn block mt" onclick="closeModal();adminSignups()">Done</button>`, { sticky: true });
}
function approveSignup(id) {
  const a = S.su.pending.find(x => x.id === id); if (!a) return;
  modal(`<h3>Approve ${esc(a.org)}</h3><p class="small muted">${esc(a.kind_label)} · ${esc(a.sector)}. This adds the business with a free trial and makes its login.</p>
    <div class="f">Login ID</div><div class="row gap"><label class="chk grow"><input type="radio" name="apby" value="phone" checked><div>Mobile ${esc(a.phone)}<div class="tiny muted">Password, or OTP on this number</div></div></label>
    <label class="chk grow"><input type="radio" name="apby" value="email"><div>Email<div class="tiny muted">Password</div></div></label></div>
    <label class="f" for="apem">Email</label><input class="in" id="apem" type="email" value="${esc(a.email || '')}" placeholder="Needed for an email login">
    <div class="row mt"><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn green" id="apgo">Approve and make login</button></div>`);
  $('#apgo').onclick = async () => {
    const r = await act(() => api('POST', `/api/admin/signups/${id}/approve`, { login_by: $('input[name=apby]:checked').value, email: $('#apem').value }));
    if (r) { closeModal(); showLogin(r); }
  };
}
async function rejectSignup(id) {
  const reason = await promptBox('Reject this sign-up?', 'Reason (sent by email if they gave one)', { placeholder: 'e.g. Outside our service area', yes: 'Reject', cls: 'red' });
  if (reason === null) return;
  if (await act(() => api('POST', `/api/admin/signups/${id}/reject`, { reason }), 'Sign-up rejected')) adminSignups();
}

/* ------------------------------------------------------------ Admin: website (cities and reviews) */
const RV_KIND = { patient: 'Patient', shop: 'Medical shop', lab: 'Lab or clinic', rider: 'Rider' };
async function adminWebsite() {
  const d = await act(() => api('GET', '/api/admin/site')); if (!d) return;
  S.site = d;
  const n = v => Number(v || 0).toLocaleString('en-IN');
  $('#adm').innerHTML = `<div class="d-head"><div><h1>Website</h1><div class="muted">Cities you serve with their figures, and reviews and videos from patients, shops, labs and riders, as shown on the home page</div></div>
      <a class="btn ghost" href="/#cities" target="_blank" rel="noopener">See the home page ↗</a></div>
    <div class="note">Rows marked <b>Sample</b> are placeholders. They show on the website only in demo mode, with a Sample tag. Enter the real figures or review, untick Sample and save.</div>
    <div class="panel"><div class="ph">Cities<button class="btn sm" onclick="cityModal()">+ Add city</button></div><div class="scroll-x"><table class="tbl"><thead><tr><th>City</th><th>Status</th><th>Since</th><th>Customers</th><th>Samples</th><th>Medicine deliveries</th><th>Partner labs and shops</th><th></th><th></th></tr></thead><tbody>
      ${d.cities.map(c => `<tr><td><b>${esc(c.name)}</b><div class="tiny muted">${esc(c.state)}</div></td><td>${c.status === 'live' ? '<span class="pill green">Now live</span>' : 'Served'}</td><td>${esc(c.since || '—')}</td><td>${n(c.customers)}</td><td>${n(c.samples)}</td><td>${n(c.deliveries)}</td><td>${n(c.partners)}</td>
        <td>${c.sample ? '<span class="pill amber">Sample</span>' : ''}${c.show ? '' : ' <span class="pill grey">Hidden</span>'}</td><td><button class="btn sm ghost" onclick="cityModal(${c.id})">Edit</button></td></tr>`).join('')}</tbody></table></div></div>
    <div class="panel mt"><div class="ph">Reviews and videos<button class="btn sm" onclick="reviewModal()">+ Add review or video</button></div><div class="scroll-x"><table class="tbl"><thead><tr><th>From</th><th>Who</th><th>What they said</th><th>Stars</th><th>Video</th><th></th><th></th></tr></thead><tbody>
      ${d.reviews.map(r => `<tr><td>${esc(RV_KIND[r.kind] || r.kind)}</td><td><b>${esc(r.name)}</b><div class="tiny muted">${esc(r.place)}</div></td><td class="small" style="max-width:380px">${esc(r.quote)}</td><td>${'★'.repeat(r.stars)}</td><td class="small">${r.video_url ? `<a href="${esc(r.video_url)}" target="_blank" rel="noopener">Video ↗</a>` : '—'}</td>
        <td>${r.sample ? '<span class="pill amber">Sample</span>' : ''}${r.show ? '' : ' <span class="pill grey">Hidden</span>'}</td><td><button class="btn sm ghost" onclick="reviewModal(${r.id})">Edit</button></td></tr>`).join('')}</tbody></table></div></div>`;
}
function cityModal(id) {
  const c = (S.site.cities.find(x => x.id === id)) || { status: 'served', show: 1, sample: 0, sort: (S.site.cities.length + 1) };
  const nf = (k, l) => `<div class="grow"><label class="f" for="c_${k}">${esc(l)}</label><input class="in" id="c_${k}" inputmode="numeric" value="${c[k] || ''}"></div>`;
  modal(`<h3>${c.id ? 'Edit ' + esc(c.name) : 'Add a city'}</h3>
    <div class="row gap"><div class="grow"><label class="f" for="c_name">City</label><input class="in" id="c_name" value="${esc(c.name || '')}"></div><div class="grow"><label class="f" for="c_state">State</label><input class="in" id="c_state" value="${esc(c.state || '')}"></div></div>
    <div class="row gap"><div class="grow"><label class="f" for="c_lat">Latitude</label><input class="in" id="c_lat" value="${c.lat ?? ''}" placeholder="13.0827"></div><div class="grow"><label class="f" for="c_lng">Longitude</label><input class="in" id="c_lng" value="${c.lng ?? ''}" placeholder="80.2707"></div></div>
    <div class="row gap"><div class="grow"><label class="f" for="c_status">Status</label><select class="in" id="c_status"><option value="served" ${c.status === 'served' ? 'selected' : ''}>Served (already done)</option><option value="live" ${c.status === 'live' ? 'selected' : ''}>Now live</option></select></div><div class="grow"><label class="f" for="c_since">Since (year)</label><input class="in" id="c_since" value="${esc(c.since || '')}" maxlength="12"></div><div style="width:90px"><label class="f" for="c_sort">Order</label><input class="in" id="c_sort" value="${c.sort || 0}" inputmode="numeric"></div></div>
    <div class="row gap">${nf('customers', 'Customers')}${nf('samples', 'Samples collected')}</div><div class="row gap">${nf('deliveries', 'Medicine deliveries')}${nf('partners', 'Partner labs and shops')}</div>
    <label class="f" for="c_note">Short note (optional)</label><input class="in" id="c_note" maxlength="140" value="${esc(c.note || '')}">
    <label class="chk mt"><input type="checkbox" id="c_sample" ${c.sample ? 'checked' : ''}><div>Sample figures (shown only in demo mode, tagged Sample)</div></label>
    <label class="chk"><input type="checkbox" id="c_show" ${c.show ? 'checked' : ''}><div>Show on the website</div></label>
    <div class="row mt">${c.id ? `<button class="btn ghost danger" onclick="delCity(${c.id})">Delete</button>` : ''}<span class="grow"></span><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="cgo">Save</button></div>`, { wide: true });
  $('#cgo').onclick = async () => {
    const b = { id: c.id }; ['name', 'state', 'lat', 'lng', 'status', 'since', 'sort', 'customers', 'samples', 'deliveries', 'partners', 'note'].forEach(k => { b[k] = $('#c_' + k).value; });
    b.sample = $('#c_sample').checked; b.show = $('#c_show').checked;
    if (await act(() => api('POST', '/api/admin/site/city', b), 'Saved')) { closeModal(); adminWebsite(); }
  };
}
async function delCity(id) { if (await confirmBox('Delete this city?', 'It disappears from the website.', 'Delete')) { if (await act(() => api('POST', `/api/admin/site/city/${id}/delete`), 'Deleted')) { closeModal(); adminWebsite(); } } }
function reviewModal(id) {
  const r = (S.site.reviews.find(x => x.id === id)) || { kind: 'patient', stars: 5, show: 1, sample: 0, sort: 0 };
  modal(`<h3>${r.id ? 'Edit review' : 'Add a review or video'}</h3>
    <div class="row gap"><div class="grow"><label class="f" for="r_kind">From</label><select class="in" id="r_kind">${Object.entries(RV_KIND).map(([k, l]) => `<option value="${k}" ${r.kind === k ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select></div><div style="width:110px"><label class="f" for="r_stars">Stars</label><select class="in" id="r_stars">${[5, 4, 3, 2, 1].map(s => `<option ${r.stars === s ? 'selected' : ''}>${s}</option>`).join('')}</select></div></div>
    <div class="row gap"><div class="grow"><label class="f" for="r_name">Name (person or shop)</label><input class="in" id="r_name" maxlength="60" value="${esc(r.name || '')}"></div><div class="grow"><label class="f" for="r_place">Place or role</label><input class="in" id="r_place" maxlength="60" value="${esc(r.place || '')}" placeholder="Velachery, Chennai"></div></div>
    <label class="f" for="r_quote">What they said</label><textarea class="in" id="r_quote" rows="3" maxlength="400">${esc(r.quote || '')}</textarea>
    <label class="f" for="r_video">Video link (optional): YouTube, or an https link to an .mp4 file</label><input class="in" id="r_video" maxlength="300" value="${esc(r.video_url || '')}" placeholder="https://youtu.be/…">
    <p class="tiny muted">Use reviews and videos only with the person's permission.</p>
    <label class="chk mt"><input type="checkbox" id="r_sample" ${r.sample ? 'checked' : ''}><div>Sample (shown only in demo mode, tagged Sample)</div></label>
    <label class="chk"><input type="checkbox" id="r_show" ${r.show ? 'checked' : ''}><div>Show on the website</div></label>
    <div class="row mt">${r.id ? `<button class="btn ghost danger" onclick="delReview(${r.id})">Delete</button>` : ''}<span class="grow"></span><button class="btn ghost" onclick="closeModal()">Cancel</button><button class="btn" id="rgo">Save</button></div>`, { wide: true });
  $('#rgo').onclick = async () => {
    const b = { id: r.id, kind: $('#r_kind').value, stars: $('#r_stars').value, name: $('#r_name').value, place: $('#r_place').value, quote: $('#r_quote').value, video_url: $('#r_video').value, sample: $('#r_sample').checked, show: $('#r_show').checked, sort: r.sort || 0 };
    if (await act(() => api('POST', '/api/admin/site/review', b), 'Saved')) { closeModal(); adminWebsite(); }
  };
}
async function delReview(id) { if (await confirmBox('Delete this review?', 'It disappears from the website.', 'Delete')) { if (await act(() => api('POST', `/api/admin/site/review/${id}/delete`), 'Deleted')) { closeModal(); adminWebsite(); } } }
