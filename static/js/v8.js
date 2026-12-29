'use strict';
/* v8 (client demo, 19 Dec 2026): patient sign-up with name and referral code first; refer a friend on the home screen
   with an invite link; the Account menu as a sheet with Switch profile in every role; Talk with shop (in-app voice
   calls on a medicine order, no phone numbers shared). */

/* ------------------------------------------------------------ invite code from a shared link (/app?ref=CODE) */
(function keepRef() {
  try {
    const r = new URLSearchParams(location.search).get('ref');
    if (r && /^[A-Za-z0-9]{3,20}$/.test(r)) localStorage.setItem('ggn_ref', r.toUpperCase());
  } catch (e) { /* storage blocked */ }
})();
const savedRef = () => { try { return localStorage.getItem('ggn_ref') || ''; } catch (e) { return ''; } };
const dropRef = () => { try { localStorage.removeItem('ggn_ref'); } catch (e) { /* ignore */ } };

/* ------------------------------------------------------------ patient sign-up: name, mobile, code, then OTP */
function patientSignup() {
  S.ps = { step: 'start' };
  const st = (S.cfg && S.cfg.settings) || {};
  authFrame('Sign up as a patient', 'Your mobile number is your login.',
    `<form id="psf" onsubmit="event.preventDefault();psGo()" novalidate>
       <label class="f" for="psn">Your name</label><input class="in" id="psn" autocomplete="name" maxlength="60" placeholder="Full name">
       <label class="f" for="psp">Mobile number</label><input class="in" id="psp" inputmode="numeric" maxlength="10" autocomplete="tel" placeholder="10-digit mobile number">
       <label class="f" for="psr">Referral code <span class="muted">(optional)</span></label><input class="in" id="psr" value="${esc(savedRef())}" maxlength="20" placeholder="From a friend" style="text-transform:uppercase" autocomplete="off">
       <div id="psx"></div>
       <button class="btn block mt" id="psgo">Get OTP</button></form>
     <p class="tiny muted mt">New accounts get ${rupee(st.welcome_bonus || 0)} in the wallet. ${otpHow()}</p>
     <p class="small center mt">Already have an account? <a href="#/login">Log in</a></p>
     <a class="btn plain block" href="#/signup">Back</a>`);
  $('#psn').focus();
}
async function psGo() {
  const P = S.ps || (S.ps = { step: 'start' });
  const btn = $('#psgo');
  const name = $('#psn').value.trim(), phone = $('#psp').value.replace(/\D/g, ''), ref = $('#psr').value.trim().toUpperCase();
  if (P.step === 'start') {
    if (!name) { $('#psn').focus(); return toast('Enter your name', 'err'); }
    if (!/^[6-9]\d{9}$/.test(phone)) { $('#psp').focus(); return toast('Enter a valid 10-digit mobile number', 'err'); }
    if (ref) {
      const ok = await api('GET', '/api/ref/' + encodeURIComponent(ref)).catch(e => { toast(e.message, 'err'); return null; });
      if (!ok) { $('#psr').focus(); return; }
    }
    btn.disabled = true;
    const r = await act(() => api('POST', '/api/auth/request-otp', { ident: phone }));
    btn.disabled = false;
    if (!r) return;
    Object.assign(P, { ident: r.ident, name, ref, registered: r.registered });
    ['#psn', '#psp', '#psr'].forEach(k => { $(k).readOnly = true; });
    if (r.need_email) {
      P.step = 'email';
      $('#psx').innerHTML = `<div class="note small mt">We send the code to your email for now (SMS is coming soon).</div>
        <label class="f" for="pse">Email</label><input class="in" id="pse" type="email" autocomplete="email" placeholder="name@email.com">`;
      btn.textContent = 'Send code'; $('#pse').focus();
      return;
    }
    return psCodeStep(r);
  }
  if (P.step === 'email') {
    const em = $('#pse').value.trim();
    if (!em) return toast('Enter your email', 'err');
    btn.disabled = true;
    const r = await act(() => api('POST', '/api/auth/request-otp', { ident: P.ident, signup_email: em }));
    btn.disabled = false;
    if (!r) return;
    P.email = em; $('#pse').readOnly = true;
    return psCodeStep(r);
  }
  // step: code
  const otp = ($('#psc').value || '').trim();
  if (!/^\d{4,6}$/.test(otp)) return toast('Enter the code', 'err');
  btn.disabled = true;
  const v = await act(() => api('POST', '/api/auth/verify-otp', { ident: P.ident, otp, name: P.name, signup_email: P.email || '', ref_code: P.registered ? '' : P.ref }));
  btn.disabled = false;
  if (!v) return;
  setSession(v.token, v.user);
  if (v.user.role !== 'patient' && v.user.role !== 'admin') {   // a shop or rider on this number: open their patient side
    const p = await act(() => api('POST', '/api/me/patient-profile'));
    if (p) setSession(p.token, p.user);
  }
  dropRef();
  S.ps = null;
  location.hash = HOME[S.user.role];
}
function psCodeStep(r) {
  const P = S.ps; P.step = 'code';
  const where = r.email_to ? `We sent a 6-digit code to <b>${esc(r.email_to)}</b>. Check spam if you do not see it.` : (r.sms ? 'We sent a 6-digit code by SMS.' : '');
  $('#psx').insertAdjacentHTML('beforeend', `${P.registered ? '<div class="note small mt">This number already has an account. Enter the code to log in.</div>' : ''}
    ${r.demo_otp ? `<div class="demo-help mt">Dummy SMS · code: <b>${esc(r.demo_otp)}</b></div>` : ''}${where ? `<div class="note small mt">${where}</div>` : ''}
    <label class="f" for="psc">Enter the code</label><input class="in big" id="psc" inputmode="numeric" maxlength="6" autocomplete="one-time-code">
    <button type="button" class="btn plain block" onclick="patientSignup()">Use another number</button>`);
  $('#psgo').textContent = 'Verify and continue';
  $('#psc').focus();
}

/* ------------------------------------------------------------ refer a friend */
function refLink(code) { return `${location.origin}/r/${encodeURIComponent(code)}`; }
function refMessage(code, friend) {
  return `Join me on ${BRAND().name} for lab tests at home and medicines from nearby shops. Use my code ${code} when you sign up${friend ? `: you get ₹${friend} after your first order` : ''}. ${refLink(code)}`;
}
function referCard(ref) {
  if (!ref || !ref.code) return '';
  return `<div class="card refer mt"><div class="row"><div class="grow"><b>Refer a friend: you both get ${rupee(ref.reward || 0)}</b>
      <div class="tiny muted">When they finish their first test or medicine order</div></div><span class="ref-code">${esc(ref.code)}</span></div>
    <div class="row gap mt"><a class="btn green grow" href="https://wa.me/?text=${encodeURIComponent(refMessage(ref.code, ref.friend))}" target="_blank" rel="noopener">Share on WhatsApp</a>
    <button class="btn ghost" onclick="shareRef('${esc(ref.code)}', ${+ref.friend || 0})">Share</button></div></div>`;
}
async function shareRef(code, friend) {
  const text = refMessage(code, friend);
  if (navigator.share) { try { await navigator.share({ text }); return; } catch (e) { if (e && e.name === 'AbortError') return; } }
  try { await navigator.clipboard.writeText(text); toast('Invite copied. Paste it in any chat.'); } catch (e) { toast(`Your code is ${code}`); }
}

/* ------------------------------------------------------------ Account menu (every role) with Switch profile */
async function accountMenu() {
  const u = S.user; if (!u) return;
  const box = modal(`<div class="row"><h3>Account</h3><button class="btn sm plain" onclick="closeModal()">Close</button></div><div id="acm" class="small muted">Loading…</div>`, { nofocus: true });
  box.classList.add('sheet');
  const pr = u.role === 'admin' ? null : await api('GET', '/api/me/profiles').catch(() => null);
  const el = $('#acm'); if (!el) return;
  const others = pr ? pr.profiles.filter(p => p.id !== u.id) : [];
  const me = pr ? pr.profiles.find(p => p.id === u.id) : null;
  const patient = u.role === 'patient';
  el.classList.remove('small', 'muted');
  el.innerHTML = `<div class="acc-who"><b>${esc(u.name)}</b><span>${esc(me ? me.kind + (me.name && me.name !== u.name ? ' · ' + me.name : '') : (u.title || ''))} · ${esc(u.phone || u.email || '')}</span></div>
    ${patient ? `<nav class="acc-list">
      <a href="#/p/wallet" onclick="closeModal()">${icon('wallet')}<b>Wallet and refer a friend</b><span>Your code, invite on WhatsApp, credit history</span></a>
      <a href="#/p/health" onclick="closeModal()">${icon('health')}<b>My health and reports</b><span>Reports, trends, family members</span></a>
      <a href="#/p/meds" onclick="closeModal()">${icon('meds')}<b>Medicine orders</b><span>Prices from shops, chat and call the shop</span></a>
      <a href="#/p/help" onclick="closeModal()">${icon('help')}<b>Help and support</b><span>Questions, tickets, call us</span></a></nav>` : ''}
    ${pr && (others.length || pr.can_add_patient) ? `<div class="sec">Switch profile</div><nav class="acc-list">
      ${others.map(p => `<button type="button" onclick="switchTo(${p.id})">${icon('swap')}<b>${esc(p.kind)}</b><span>${esc(p.name)}</span></button>`).join('')}
      ${pr.can_add_patient ? `<button type="button" onclick="becomePatient()">${icon('user')}<b>Use as a patient</b><span>Book tests and order medicines for yourself and family, on this number</span></button>` : ''}</nav>` : ''}
    <div class="sec">Your account</div><nav class="acc-list">
      ${patient ? `<button type="button" onclick="profileModal()">${icon('user')}<b>Name and email</b><span>Login codes and reports go to your email</span></button>` : `<button type="button" onclick="passwordModal()">${icon('key')}<b>Password</b><span>Change the password you log in with</span></button>`}
      <a href="/privacy" target="_blank" rel="noopener">${icon('lock')}<b>Privacy policy</b><span>How we use your data</span></a></nav>
    <div class="row gap mt"><button class="btn ghost grow" onclick="logout()">Log out</button>${patient ? '<button class="btn plain red-t" onclick="deleteAccountModal()">Delete account</button>' : ''}</div>`;
}
async function switchTo(id) {
  const r = await act(() => api('POST', '/api/me/switch', { user_id: id }));
  if (!r) return;
  closeModal(); stopCalls(); setSession(r.token, r.user); S.home = null; S.meds = null;
  location.hash = HOME[r.user.role]; route();
  toast(`Switched to ${r.user.role === 'patient' ? 'your patient profile' : r.user.name}`);
}
async function becomePatient() {
  const r = await act(() => api('POST', '/api/me/patient-profile'));
  if (!r) return;
  closeModal(); stopCalls(); setSession(r.token, r.user); S.home = null; S.meds = null;
  location.hash = '#/p'; route();
  toast('Your patient profile is ready');
}

/* ------------------------------------------------------------ Talk with shop: in-app voice calls */
// Calls work in this browser and in app builds that allow the microphone ("calls/1" in the user agent).
function canCall() {
  const ua = navigator.userAgent;
  if (/SwansetuApp/.test(ua) && !/calls\/1/.test(ua)) return false;
  return !!(window.RTCPeerConnection && navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
}
function callButton(orderId, label) {
  if (!canCall()) return /SwansetuApp/.test(navigator.userAgent) ? `<button class="btn sm ghost mt" onclick="toast('Update the ${esc(BRAND().name)} app from the store to talk in the app', 'err')">${esc(label)}</button>` : '';
  return `<button class="btn sm ghost mt call-btn" onclick="startCall(${orderId})">${esc(label)}</button>`;
}
const CALL = {};
function callUi(state, who, sub, actions) {
  let el = $('#callui');
  if (!state) { if (el) el.remove(); return; }
  if (!el) {
    el = document.createElement('div'); el.id = 'callui'; el.className = 'callui'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true');
    el.innerHTML = '<audio id="call-audio" autoplay playsinline></audio><div class="cu-in"><div class="cu-av" aria-hidden="true"></div><h2 class="cu-who"></h2><p class="cu-state" aria-live="polite"></p><p class="cu-sub"></p><div class="cu-acts"></div></div>';
    document.body.appendChild(el);
  }
  $('.cu-who', el).textContent = who || ''; $('.cu-state', el).textContent = state; $('.cu-sub', el).textContent = sub || '';
  $('.cu-av', el).textContent = (who || '?').trim().charAt(0).toUpperCase();
  $('.cu-acts', el).innerHTML = actions || '';
}
function micError(e) {
  if (e && (e.name === 'NotAllowedError' || e.name === 'SecurityError')) return 'Allow the microphone for this app in your phone settings to talk.';
  if (e && e.name === 'NotFoundError') return 'No microphone found on this device.';
  return (e && e.message) || 'Could not use the microphone.';
}
async function getMic() {
  return navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }, video: false });
}
function iceDone(pc) {
  return new Promise(res => {
    if (pc.iceGatheringState === 'complete') return res();
    const t = setTimeout(res, 3500);
    pc.addEventListener('icegatheringstatechange', () => { if (pc.iceGatheringState === 'complete') { clearTimeout(t); res(); } });
  });
}
async function newPc() {
  const ice = await api('GET', '/api/calls/ice').then(r => r.ice).catch(() => [{ urls: ['stun:stun.l.google.com:19302'] }]);
  const pc = new RTCPeerConnection({ iceServers: ice });
  pc.ontrack = e => { const a = $('#call-audio'); if (a && a.srcObject !== e.streams[0]) { a.srcObject = e.streams[0]; a.play().catch(() => {}); } };
  pc.onconnectionstatechange = () => {
    if (pc !== CALL.pc) return;
    if (pc.connectionState === 'connected') { CALL.connected = true; callLive(); }
    if (pc.connectionState === 'failed') hangup('The call could not connect. Try again, or use chat.');
  };
  return pc;
}
function tone(on, pattern) {   // ringing sounds made in the page (no audio files)
  if (CALL.toneT) { clearInterval(CALL.toneT); CALL.toneT = null; }
  if (navigator.vibrate) navigator.vibrate(0);
  if (!on) return;
  try {
    CALL.ac = CALL.ac || new (window.AudioContext || window.webkitAudioContext)();
    const beep = () => {
      const ac = CALL.ac; if (ac.state === 'suspended') ac.resume().catch(() => {});
      const o = ac.createOscillator(), g = ac.createGain();
      o.frequency.value = pattern === 'ring' ? 880 : 440; g.gain.value = 0.0001;
      o.connect(g); g.connect(ac.destination); o.start();
      g.gain.exponentialRampToValueAtTime(pattern === 'ring' ? 0.25 : 0.12, ac.currentTime + 0.05);
      g.gain.exponentialRampToValueAtTime(0.0001, ac.currentTime + (pattern === 'ring' ? 0.9 : 1.2));
      o.stop(ac.currentTime + 1.3);
    };
    beep(); CALL.toneT = setInterval(beep, pattern === 'ring' ? 1600 : 3000);
  } catch (e) { /* no sound: the screen still shows the call */ }
  if (pattern === 'ring' && navigator.vibrate) navigator.vibrate([600, 400, 600, 400, 600, 400, 600]);
}
function cleanCall() {
  tone(false);
  ['poll', 'timer', 'noAnswer'].forEach(k => { if (CALL[k]) { clearInterval(CALL[k]); clearTimeout(CALL[k]); CALL[k] = null; } });
  if (CALL.pc) { try { CALL.pc.close(); } catch (e) { /* ignore */ } }
  if (CALL.stream) CALL.stream.getTracks().forEach(t => t.stop());
  Object.assign(CALL, { pc: null, stream: null, id: null, connected: false, live: false, who: '' });
}
async function startCall(orderId) {
  if (CALL.pc || CALL.id) return toast('A call is already going on', 'err');
  callUi('Starting the call…', 'Medicine order', '', '<button class="cbtn end" onclick="hangup()">Cancel</button>');
  try { CALL.stream = await getMic(); } catch (e) { cleanCall(); callUi(null); return toast(micError(e), 'err'); }
  const pc = CALL.pc = await newPc();
  CALL.stream.getTracks().forEach(t => pc.addTrack(t, CALL.stream));
  await pc.setLocalDescription(await pc.createOffer({ offerToReceiveAudio: true }));
  await iceDone(pc);
  if (pc !== CALL.pc) return;   // cancelled meanwhile
  const r = await api('POST', '/api/calls', { order_id: orderId, offer: pc.localDescription.sdp }).catch(e => { toast(e.message, 'err'); return null; });
  if (!r) { cleanCall(); callUi(null); return; }
  CALL.id = r.id; CALL.who = r.other;
  callUi('Ringing…', r.other, `Order ${r.order_code}`, '<button class="cbtn end" onclick="hangup()">End</button>');
  tone(true, 'back');
  CALL.poll = setInterval(async () => {
    if (!CALL.id) return;
    const st = await api('GET', `/api/calls/${CALL.id}`).catch(() => null);
    if (!st || !CALL.pc) return;
    if (st.status === 'live' && st.answer && !CALL.pc.currentRemoteDescription) {
      tone(false); callUi('Connecting…', CALL.who, '', '<button class="cbtn end" onclick="hangup()">End</button>');
      await CALL.pc.setRemoteDescription({ type: 'answer', sdp: st.answer }).catch(() => hangup('The call could not connect.'));
    } else if (['declined', 'missed', 'cancelled', 'ended'].includes(st.status)) {
      hangup({ declined: 'Busy right now. Try chat, or call again later.', missed: 'No answer. They will see a missed call.', cancelled: 'Call ended', ended: 'Call ended' }[st.status], true);
    }
  }, 1500);
  CALL.noAnswer = setTimeout(() => { if (CALL.id && !CALL.connected) { api('POST', `/api/calls/${CALL.id}/end`, { reason: 'no_answer' }).catch(() => {}); hangup('No answer. They will see a missed call.', true); } }, 42000);
}
async function answerCall() {
  const c = CALL.incoming; if (!c) return;
  CALL.incoming = null; tone(false);
  callUi('Connecting…', c.other, `Order ${c.order_code}`, '<button class="cbtn end" onclick="hangup()">End</button>');
  try { CALL.stream = await getMic(); } catch (e) { api('POST', `/api/calls/${c.id}/end`, {}).catch(() => {}); cleanCall(); callUi(null); return toast(micError(e), 'err'); }
  const pc = CALL.pc = await newPc(); CALL.id = c.id; CALL.who = c.other;
  CALL.stream.getTracks().forEach(t => pc.addTrack(t, CALL.stream));
  try {
    await pc.setRemoteDescription({ type: 'offer', sdp: c.offer });
    await pc.setLocalDescription(await pc.createAnswer());
  } catch (e) { return hangup('The call could not connect.'); }
  await iceDone(pc);
  const r = await api('POST', `/api/calls/${c.id}/answer`, { answer: pc.localDescription.sdp }).catch(e => { toast(e.message, 'err'); return null; });
  if (!r) { cleanCall(); callUi(null); return; }
  CALL.poll = setInterval(async () => {
    const st = await api('GET', `/api/calls/${CALL.id}`).catch(() => null);
    if (st && ['ended', 'cancelled', 'missed', 'declined'].includes(st.status)) hangup('Call ended', true);
  }, 2500);
}
function declineCall() {
  const c = CALL.incoming; CALL.incoming = null; tone(false); callUi(null);
  if (c) api('POST', `/api/calls/${c.id}/end`, {}).catch(() => {});
}
function callLive() {
  if (CALL.live) return;
  CALL.live = true; const t0 = Date.now();
  callUi('00:00', CALL.who, 'On call', '<button class="cbtn mute" onclick="muteCall()" aria-pressed="false">Mute</button><button class="cbtn end" onclick="hangup()">End</button>');
  CALL.timer = setInterval(() => {   // only the clock changes, so the buttons stay put under a finger
    const s = Math.floor((Date.now() - t0) / 1000), el = $('#callui .cu-state');
    if (el) el.textContent = `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
  }, 1000);
}
function muteCall() {
  CALL.muted = !CALL.muted;
  if (CALL.stream) CALL.stream.getAudioTracks().forEach(t => { t.enabled = !CALL.muted; });
  const b = $('#callui .cbtn.mute');
  if (b) { b.textContent = CALL.muted ? 'Unmute' : 'Mute'; b.classList.toggle('on', CALL.muted); b.setAttribute('aria-pressed', String(CALL.muted)); }
}
function hangup(msg, remote) {
  const id = CALL.id;
  if (id && !remote) api('POST', `/api/calls/${id}/end`, {}).catch(() => {});
  cleanCall(); CALL.muted = false;
  if (msg && typeof msg === 'string') { callUi(msg, '', '', '<button class="cbtn" onclick="callUi(null)">OK</button>'); setTimeout(() => { if (!CALL.id) callUi(null); }, 3500); }
  else callUi(null);
}
// incoming calls: patients and shops check every few seconds while the app is open
async function checkIncoming() {
  if (!S.user || !['patient', 'distributor'].includes(S.user.role) || document.hidden || CALL.id || CALL.pc) return;
  const r = await api('GET', '/api/calls/incoming').catch(() => null);
  const c = r && r.call;
  if (!c || !c.offer) { if (CALL.incoming && !c) { CALL.incoming = null; tone(false); callUi(null); } return; }
  if (CALL.incoming && CALL.incoming.id === c.id) return;
  if (!canCall()) return;   // an old app build: the caller sees "no answer" and the missed call is notified
  CALL.incoming = c;
  callUi('Incoming call', c.other, `About order ${c.order_code}`, '<button class="cbtn end" onclick="declineCall()">Decline</button><button class="cbtn ok" onclick="answerCall()">Answer</button>');
  tone(true, 'ring');
}
function stopCalls() { if (CALL.id || CALL.pc) hangup(); if (CALL.incoming) declineCall(); }
setInterval(checkIncoming, 3500);
document.addEventListener('visibilitychange', () => { if (!document.hidden) checkIncoming(); });
