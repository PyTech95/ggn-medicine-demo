'use strict';
/* v7 (production launch): the staff door at /admin (ID and password only), and wording that matches what is
   switched on in production (OTP by email until SMS is live, no demo shortcuts). */

const STAFF_DOOR = location.pathname.replace(/\/+$/, '') === '/admin';

// how the one-time code reaches people right now
function otpHow() {
  const i = (S.cfg && S.cfg.integrations) || {};
  if (i.dummy_otp) return 'SMS is not connected yet: the code is shown on screen.';
  if (i.sms) return 'We send the code by SMS.';
  return 'We send the code to your email for now; SMS is coming soon.';
}

/* ------------------------------------------------------------ staff door: swansetu.com/admin */
async function staffDoor(h) {
  if (!S.user) return staffLogin();
  if (S.user.role !== 'admin') return staffWrong();
  if (!/^#\/admin(\/|$)/.test(h)) { location.hash = '#/admin'; return true; }
  return false;   // carry on to the Admin pages
}
function staffLogin() {
  const B = BRAND();
  authFrame('Staff log in', `${esc(B.name)} Admin`,
    `<form id="sf" onsubmit="event.preventDefault();staffGo()">
       <label class="f" for="sid">User ID (mobile number or email)</label><input class="in" id="sid" autocomplete="username" maxlength="120" required>
       <label class="f" for="spw">Password</label><input class="in" id="spw" type="password" autocomplete="current-password" required>
       <button class="btn block mt" id="sgo">Log in</button></form>
     <p class="tiny muted mt">Forgot the password? Ask the Super Admin to set a new one (Admin → Staff).</p>
     <p class="tiny muted center mt">Patients, partners and riders: <a href="/app">log in here</a>.</p>`, { small: true });
  $('#sid').focus();
}
async function staffGo() {
  $('#sgo').disabled = true;
  const r = await act(() => api('POST', '/api/auth/password-login', { ident: $('#sid').value, password: $('#spw').value, door: 'staff' }));
  if ($('#sgo')) $('#sgo').disabled = false;
  if (!r) return;
  setSession(r.token, r.user);
  location.hash = '#/admin';
  if (location.hash === '#/admin') route();
}
function staffWrong() {
  authFrame('Staff log in', '',
    `<div class="note amber">You are logged in as <b>${esc(S.user.name)}</b>, which is not a staff account.</div>
     <a class="btn block mt" href="/app">Open the app</a>
     <button class="btn ghost block mt" onclick="logout()">Log out</button>`, { small: true });
}
