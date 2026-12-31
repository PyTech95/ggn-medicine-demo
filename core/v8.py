"""v8 (client demo, 19 Dec 2026): invite links for refer-a-friend (swansetu.com/r/CODE) and in-app voice calls
between a patient and the medical shop on a medicine order ("Talk with shop"), with no phone numbers shared.

Calls use WebRTC in the browser or app; this server only passes the call set-up (offer and answer, each with its
network candidates) and the ringing state. Audio goes directly between the two phones, or through the TURN relay
when TURN_URLS and TURN_SECRET are set.
"""
import re
import base64
import hashlib
import hmac
import html
import time
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse

from . import config as C
from .auth import auth
from .common import notify
from .db import now, q, x

router = APIRouter()

SCHEMA = """
CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY, med_order_id INTEGER, caller_id INTEGER, callee_kind TEXT,
  callee_ref INTEGER, status TEXT DEFAULT 'ringing', offer TEXT DEFAULT '', answer TEXT DEFAULT '', created INTEGER,
  answered INTEGER, ended INTEGER, ended_by INTEGER, answered_by INTEGER);
"""
RING_SECONDS = 45


def migrate():
    from .db import conn, LOCK
    with LOCK:
        conn.executescript(SCHEMA)
        conn.commit()


# ------------------------------------------------------------------ refer a friend
def _ref_owner(code):
    code = (code or "").strip().upper()[:20]
    if not code:
        return None
    return q("SELECT id, name, ref_code FROM users WHERE ref_code=? AND active=1 AND role='patient'", (code,), one=True)


@router.get("/api/ref/{code}")
def check_ref(code: str):
    from .db import setting
    u = _ref_owner(code)
    if not u:
        raise HTTPException(404, "This referral code is not valid. Check it or leave it empty.")
    return {"ok": True, "code": u["ref_code"], "name": (u["name"] or "").split(" ")[0],
            "friend": int(setting("referral_welcome"))}


def store_links(code=""):
    ref = f"&referrer={quote('ref=' + code)}" if code else ""
    return (f"https://play.google.com/store/apps/details?id={C.ANDROID_PACKAGE}{ref}",
            f"https://apps.apple.com/in/app/id{C.IOS_APP_ID}")


@router.get("/r/{code}", response_class=HTMLResponse)
def invite(code: str, req: Request):
    """The page a shared invite opens: the code, then the app stores (Android passes the code to the app)."""
    from .db import setting
    from .site import page
    u = _ref_owner(code)
    B = C.BRAND
    E = html.escape
    if not u:
        body = (f'<section class="wrap narrow pad invite"><h1>Join {E(B["name"])}</h1><p class="lead">This invite link '
                f'is not valid any more. You can still sign up and get the welcome credit.</p>'
                f'<p><a class="btn" href="/signup">Sign up</a></p></section>')
        return page(req, f"Join {B['name']}", f"Lab tests at home and medicines in {B['city']}.", body, "/r", noindex=True)
    first = E((u["name"] or "").split(" ")[0])
    c = E(u["ref_code"])
    play, ios = store_links(u["ref_code"])
    ua = req.headers.get("user-agent", "")          # one store for a phone, both on a computer
    apple, droid = bool(re.search("iPhone|iPad", ua)), "Android" in ua
    stores = ("" if apple else f'<a class="btn mari" href="{E(play)}" rel="noopener">Get it on Google Play</a>\n') + (
        "" if droid else f'<a class="btn {"mari" if apple else "on-dark"}" href="{E(ios)}" rel="noopener">Download on the App Store</a>')
    friend = int(setting("referral_welcome"))
    welcome = int(setting("welcome_bonus") or 0)
    body = f"""<section class="invite"><div class="wrap narrow">
<p class="hx-where">{first} invited you</p>
<h1>Lab tests at home and medicines from nearby shops in {E(B['city'])}</h1>
<p class="lead">Sign up with {first}'s code. {f"You get ₹{welcome} in your wallet when you join, and " if welcome else "You get "}₹{friend}
more after your first order.</p>
<div class="inv-code"><span>Your code</span><b id="invc">{c}</b>
<button type="button" class="btn ghost" onclick="navigator.clipboard&&navigator.clipboard.writeText('{c}').then(()=>{{this.textContent='Copied'}})">Copy</button></div>
<div class="inv-stores">{stores}</div>
<p class="inv-web">Or <a href="/app?ref={c}#/signup/patient">sign up on the web</a>. In the iPhone app, type the code when you sign up.</p>
</div></section>"""
    return page(req, f"{(u['name'] or '').split(' ')[0]} invited you to {B['name']}",
                f"Sign up to {B['name']} with code {u['ref_code']}: lab tests at home and medicines in {B['city']}.",
                body, f"/r/{u['ref_code']}", noindex=True)


# ------------------------------------------------------------------ in-app voice calls
def ice_servers(user_id):
    out = [{"urls": C.STUN_URLS}] if C.STUN_URLS else []
    if C.TURN_URLS and C.TURN_SECRET:   # coturn "use-auth-secret": user "<expiry>:<id>", password HMAC-SHA1
        name = f"{int(time.time()) + 6 * 3600}:{user_id}"
        pw = base64.b64encode(hmac.new(C.TURN_SECRET.encode(), name.encode(), hashlib.sha1).digest()).decode()
        out.append({"urls": C.TURN_URLS, "username": name, "credential": pw})
    return out


def _order_for(u, oid):
    """The medicine order and which side this user is on: the patient who placed it, or the shop that has it."""
    mo = q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True)
    if not mo:
        raise HTTPException(404, "Order not found")
    if u["role"] == "patient" and mo["user_id"] == u["id"]:
        return mo, "patient"
    if u["role"] == "distributor" and u.get("dist_id") and mo["dist_id"] == u["dist_id"]:
        return mo, "shop"
    raise HTTPException(403, "You can call only about your own orders")


def _shop_name(mo):
    d = q("SELECT name FROM distributors WHERE id=?", (mo["dist_id"],), one=True)
    return d["name"] if d else "The shop"


def _expire():
    t = now()
    x("UPDATE calls SET status='missed', ended=? WHERE status='ringing' AND created<?", (t, t - RING_SECONDS))
    x("UPDATE calls SET status='ended', ended=? WHERE status='live' AND answered<?", (t, t - 3 * 3600))


def _mine(u, c):
    """True when this user is one of the two ends of the call."""
    if c["caller_id"] == u["id"]:
        return True
    if c["answered_by"] == u["id"]:
        return True
    if c["status"] != "ringing":
        return False
    if c["callee_kind"] == "patient":
        return u["id"] == c["callee_ref"]
    return u["role"] == "distributor" and u.get("dist_id") == c["callee_ref"]


def _view(u, c):
    mo = q("SELECT id, code, user_id, dist_id, patient_name FROM med_orders WHERE id=?", (c["med_order_id"],), one=True)
    caller = q("SELECT name, role FROM users WHERE id=?", (c["caller_id"],), one=True)
    me_caller = c["caller_id"] == u["id"]
    if me_caller:
        other = _shop_name(mo) if c["callee_kind"] == "shop" else (mo["patient_name"] or "Customer")
    else:
        other = (_shop_name(mo) if caller and caller["role"] == "distributor" else (caller["name"] if caller else ""))
    return {"id": c["id"], "status": c["status"], "order_id": c["med_order_id"], "order_code": mo["code"] if mo else "",
            "me_caller": me_caller, "other": other, "offer": c["offer"] if not me_caller else "",
            "answer": c["answer"] if me_caller else "", "created": c["created"], "answered": c["answered"]}


@router.get("/api/calls/ice")
def get_ice(u=Depends(auth)):
    return {"ice": ice_servers(u["id"])}


@router.post("/api/calls")
async def start_call(req: Request, u=Depends(auth)):
    b = await req.json()
    mo, side = _order_for(u, int(b.get("order_id") or 0))
    open_now = mo["status"] in ("RX_REVIEW", "QUOTED", "CONFIRMED", "OUT_FOR_DELIVERY")
    if not open_now and not (mo["status"] == "DELIVERED" and now() - (mo["updated"] or 0) < 86400):
        raise HTTPException(400, "Calls are for orders that are still open. Use Help for older orders.")
    offer = str(b.get("offer") or "")
    if not offer.startswith("v=0") or len(offer) > 20000:
        raise HTTPException(400, "Could not start the call")
    _expire()
    if q("SELECT id FROM calls WHERE med_order_id=? AND status IN ('ringing','live')", (mo["id"],), one=True):
        raise HTTPException(400, "A call on this order is already going on")
    kind, ref = ("shop", mo["dist_id"]) if side == "patient" else ("patient", mo["user_id"])
    cid = x("INSERT INTO calls(med_order_id,caller_id,callee_kind,callee_ref,offer,created) VALUES(?,?,?,?,?,?)",
            (mo["id"], u["id"], kind, ref, offer, now()))
    return _view(u, q("SELECT * FROM calls WHERE id=?", (cid,), one=True))


@router.get("/api/calls/incoming")
def incoming(u=Depends(auth)):
    """Polled by the app every few seconds: a call ringing for this user, if any."""
    if u["role"] not in ("patient", "distributor"):
        return {"call": None}
    _expire()
    if u["role"] == "patient":
        c = q("SELECT * FROM calls WHERE status='ringing' AND callee_kind='patient' AND callee_ref=? ORDER BY id DESC",
              (u["id"],), one=True)
    else:
        c = q("SELECT * FROM calls WHERE status='ringing' AND callee_kind='shop' AND callee_ref=? ORDER BY id DESC",
              (u.get("dist_id") or -1,), one=True) if u.get("dist_id") else None
    return {"call": _view(u, c) if c else None}


@router.get("/api/calls/{cid}")
def call_state(cid: int, u=Depends(auth)):
    _expire()
    c = q("SELECT * FROM calls WHERE id=?", (cid,), one=True)
    if not c or not _mine(u, c):
        raise HTTPException(404, "Call not found")
    return _view(u, c)


@router.post("/api/calls/{cid}/answer")
async def answer_call(cid: int, req: Request, u=Depends(auth)):
    b = await req.json()
    c = q("SELECT * FROM calls WHERE id=?", (cid,), one=True)
    if not c or not _mine(u, c) or c["caller_id"] == u["id"]:
        raise HTTPException(404, "Call not found")
    if c["status"] != "ringing":
        raise HTTPException(400, "This call has ended")
    ans = str(b.get("answer") or "")
    if not ans.startswith("v=0") or len(ans) > 20000:
        raise HTTPException(400, "Could not answer the call")
    x("UPDATE calls SET status='live', answer=?, answered=?, answered_by=? WHERE id=? AND status='ringing'",
      (ans, now(), u["id"], cid))
    return _view(u, q("SELECT * FROM calls WHERE id=?", (cid,), one=True))


@router.post("/api/calls/{cid}/end")
async def end_call(cid: int, req: Request, u=Depends(auth)):
    b = await req.json()
    c = q("SELECT * FROM calls WHERE id=?", (cid,), one=True)
    if not c or not _mine(u, c):
        raise HTTPException(404, "Call not found")
    if c["status"] in ("ringing", "live"):
        st = "declined" if c["status"] == "ringing" and c["caller_id"] != u["id"] else \
            ("cancelled" if c["status"] == "ringing" else "ended")
        if b.get("reason") == "no_answer":
            st = "missed"
        x("UPDATE calls SET status=?, ended=?, ended_by=? WHERE id=?", (st, now(), u["id"], cid))
        if st == "missed":   # tell the person who did not pick up
            mo = q("SELECT * FROM med_orders WHERE id=?", (c["med_order_id"],), one=True)
            if c["callee_kind"] == "patient":
                notify(c["callee_ref"], "Missed call from the shop", f"{_shop_name(mo)} called about {mo['code']}. "
                       "Open the order to call back or chat.", "#/p/meds")
            else:
                for su in q("SELECT id FROM users WHERE role='distributor' AND dist_id=? AND active=1", (c["callee_ref"],)):
                    notify(su["id"], "Missed call from a customer", f"{mo['patient_name'] or 'A customer'} called about "
                           f"{mo['code']}. Open the order to call back or chat.", "#/dist/meds")
    return _view(u, q("SELECT * FROM calls WHERE id=?", (cid,), one=True))


# ------------------------------------------------------------------ profiles: one mobile number, several roles
# The main account holds the mobile number; other profiles of the same person (patient, shop, rider, lab, clinic)
# point to it with users.profile_of. Logging in opens the main account (OTP) or the profile whose password matched;
# the Account menu switches between them. Staff (admin) accounts never take part.
def main_of(u):
    if u.get("profile_of"):
        m = q("SELECT * FROM users WHERE id=?", (u["profile_of"],), one=True)
        if m:
            return m
    return u


def profiles_of(u):
    m = main_of(u)
    rows = [m] + q("SELECT * FROM users WHERE profile_of=? AND deleted=0 ORDER BY id", (m["id"],))
    return [r for r in rows if r["role"] != "admin" and r["active"] and not r["deleted"]]


def profile_label(r):
    if r["role"] == "distributor" and r.get("dist_id"):
        d = q("SELECT name, retail FROM distributors WHERE id=?", (r["dist_id"],), one=True)
        if d:
            return ("Medical shop" if d["retail"] else "Distributor"), d["name"]
    if r["role"] == "lab" and r.get("lab_id"):
        lab = q("SELECT name FROM labs WHERE id=?", (r["lab_id"],), one=True)
        if lab:
            return "Lab", lab["name"]
    if r["role"] == "clinic" and r.get("clinic_id"):
        cl = q("SELECT name FROM clinics WHERE id=?", (r["clinic_id"],), one=True)
        if cl:
            return "Clinic", cl["name"]
    return {"patient": "Patient", "rider": "Rider", "lab": "Lab", "clinic": "Clinic",
            "distributor": "Distributor"}.get(r["role"], r["role"].title()), r["name"]


def link_target(phone):
    """When a business or rider login is made for a mobile number that already has a patient account, the new login
    becomes a second profile of that person instead of being refused. Returns the patient account, or None."""
    ex = q("SELECT * FROM users WHERE phone=? AND deleted=0", (phone,), one=True)
    if ex and ex["role"] == "patient" and not ex.get("profile_of"):
        return ex
    return None


@router.get("/api/me/profiles")
def my_profiles(u=Depends(auth)):
    if u["role"] == "admin":
        return {"current": u["id"], "profiles": [], "can_add_patient": False}
    ps = profiles_of(u)
    out = []
    for r in ps:
        kind, name = profile_label(r)
        out.append({"id": r["id"], "role": r["role"], "kind": kind, "name": name})
    return {"current": u["id"], "profiles": out, "can_add_patient": not any(r["role"] == "patient" for r in ps)}


@router.post("/api/me/switch")
async def switch_profile(req: Request, u=Depends(auth)):
    from .auth import new_session, with_owner_contact
    b = await req.json()
    target = int(b.get("user_id") or 0)
    if u["role"] == "admin" or target not in [r["id"] for r in profiles_of(u)]:
        raise HTTPException(403, "This profile is not yours")
    t = with_owner_contact(q("SELECT * FROM users WHERE id=?", (target,), one=True))
    return {"token": new_session(target), "user": t}


@router.post("/api/me/patient-profile")
def add_patient_profile(u=Depends(auth)):
    """Riders, shops, distributors, labs and clinics can use the app as a patient too, on the same mobile number."""
    from .auth import new_session, with_owner_contact
    if u["role"] == "admin":
        raise HTTPException(403, "Staff accounts cannot have a patient profile here")
    ps = profiles_of(u)
    have = next((r for r in ps if r["role"] == "patient"), None)
    if have:
        return {"token": new_session(have["id"]), "user": with_owner_contact(have)}
    m = main_of(u)
    name = (m["name"] or u["name"] or "").split(" · ")[0][:60] or "Patient"
    uid = x("INSERT INTO users(role,name,phone,email,title,profile_of,created) VALUES('patient',?,NULL,?,'Patient',?,?)",
            (name, m.get("email") or "", m["id"], now()))
    x("INSERT INTO members(user_id,name,relation,age) VALUES(?,?,'Self',NULL)", (uid, name))
    from . import v5
    v5.welcome(uid)
    t = with_owner_contact(q("SELECT * FROM users WHERE id=?", (uid,), one=True))
    return {"token": new_session(uid), "user": t}
