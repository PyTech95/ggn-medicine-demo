"""Login with a mobile number or email + one-time code, sessions and role checks."""
import hashlib
import secrets

from fastapi import Header, HTTPException, Query

from . import config as C
from . import integrations as I
from . import mailer
from .db import now, q, x

OTP_TTL = 300          # seconds
MAX_ATTEMPTS = 5
MAX_SENDS = 4          # per 10 minutes


def digits(s, n=10):
    return "".join(ch for ch in str(s or "") if ch.isdigit())[-n:]


def _hash(key, otp):
    return hashlib.sha256(f"{C.SECRET}:{key}:{otp}".encode()).hexdigest()


def mask_email(e):
    if not e or "@" not in e:
        return ""
    name, _, dom = e.partition("@")
    return (name[:2] if len(name) > 2 else name[:1]) + "•••@" + dom


def parse_ident(s):
    """A login id is either a 10-digit Indian mobile number or an email address."""
    s = str(s or "").strip()
    if "@" in s:
        e = s.lower()
        if not mailer.valid(e):
            raise HTTPException(400, "Enter a valid email address")
        return "email", e
    p = digits(s)
    if len(p) != 10 or p[0] not in "6789":
        raise HTTPException(400, "Enter a valid 10-digit mobile number or your email address")
    return "phone", p


def user_by_email(e):
    return q("SELECT * FROM users WHERE lower(email)=? AND deleted=0 ORDER BY active DESC, id LIMIT 1",
             ((e or "").lower(),), one=True) if e else None


def _issue(key, bind=""):
    """Rate-limit and store a new OTP for `key`; `bind` ties it to an email given at sign-up."""
    o = q("SELECT * FROM otps WHERE phone=?", (key,), one=True)
    t = now()
    sends, window = (o["sends"], o["window_start"]) if o else (0, t)
    if t - (window or t) > 600:
        sends, window = 0, t
    if sends >= MAX_SENDS:
        raise HTTPException(429, "Too many OTP requests. Please try again in 10 minutes.")
    otp = f"{secrets.randbelow(900000) + 100000}"
    x("INSERT OR REPLACE INTO otps(phone,otp_hash,created,attempts,sends,window_start) VALUES(?,?,?,?,?,?)",
      (key, _hash(key + "|" + bind, otp), t, 0, sends + 1, window))
    return otp


def _check(key, otp, bind=""):
    o = q("SELECT * FROM otps WHERE phone=?", (key,), one=True)
    if not o or now() - o["created"] > OTP_TTL:
        raise HTTPException(400, "OTP expired. Please request a new one.")
    if o["attempts"] >= MAX_ATTEMPTS:
        raise HTTPException(429, "Too many wrong attempts. Please request a new OTP.")
    if o["otp_hash"] != _hash(key + "|" + bind, str(otp or "").strip()):
        x("UPDATE otps SET attempts=attempts+1 WHERE phone=?", (key,))
        raise HTTPException(400, "Wrong OTP. Please check and try again.")
    x("DELETE FROM otps WHERE phone=?", (key,))


def request_otp(ident, signup_email=""):
    """Send a login code. SMS is a dummy (logged only), so the code goes to the account's email; with
    SHOW_DUMMY_OTP on (demo and testing) it is also shown on screen."""
    kind, val = parse_ident(ident)
    signup_email = (signup_email or "").strip().lower()
    if kind == "phone":
        key = val
        u = q("SELECT * FROM users WHERE phone=?", (val,), one=True)
        to_email = (u["email"] or "").lower() if u else ""
        if not u and signup_email:
            if not mailer.valid(signup_email):
                raise HTTPException(400, "Enter a valid email address")
            if user_by_email(signup_email):
                raise HTTPException(400, "This email already has an account. Log in with the email instead.")
            to_email = signup_email
    else:
        key = "e:" + val
        u = user_by_email(val)
        to_email = val
        signup_email = ""
    test = kind == "phone" and val in C.TEST_OTP_PHONES and bool(C.TEST_OTP)
    if u and u["role"] == "admin" and not C.DEMO_MODE:
        raise HTTPException(403, "Staff accounts log in at /admin with their ID and password.")
    if u and not u["active"]:
        raise HTTPException(403, "This account is not active. Please contact support.")
    if not to_email and not C.SHOW_DUMMY_OTP and not test:
        if u:
            raise HTTPException(400, "No email is linked to this mobile number yet. Log in with your email, or ask "
                                     "support to add your email to the account.")
        return {"ident": val, "kind": kind, "registered": False, "need_email": True}
    otp = _issue(key, signup_email if kind == "phone" and not u else "")
    sms = I.send_otp_sms(val, otp) if kind == "phone" else False
    if to_email:
        mailer.otp(to_email, otp, u["name"] if u else None, "login" if u else "signup")
    res = {"ident": val, "kind": kind, "registered": bool(u), "role": u["role"] if u else "patient", "sms": sms,
           "email_to": mask_email(to_email), "email_live": mailer.live()}
    if C.SHOW_DUMMY_OTP:
        res["demo_otp"] = otp
    return res


def verify_otp(ident, otp, signup_email=""):
    kind, val = parse_ident(ident)
    if kind == "phone" and val in C.TEST_OTP_PHONES and C.TEST_OTP and str(otp or "").strip() == C.TEST_OTP:
        x("DELETE FROM otps WHERE phone=?", (val,))
        return kind, val
    if kind == "phone":
        u = q("SELECT id FROM users WHERE phone=?", (val,), one=True)
        _check(val, otp, "" if u else (signup_email or "").strip().lower())
    else:
        _check("e:" + val, otp)
    return kind, val


def request_email_change(user, email):
    email = (email or "").strip().lower()
    if not mailer.valid(email):
        raise HTTPException(400, "Enter a valid email address")
    other = user_by_email(email)
    if other and other["id"] != user["id"]:
        raise HTTPException(400, "This email is already used by another account")
    otp = _issue(f"v:{user['id']}", email)
    mailer.otp(email, otp, user["name"], "verify")
    res = {"email_to": mask_email(email), "email_live": mailer.live()}
    if C.SHOW_DUMMY_OTP:
        res["demo_otp"] = otp
    return res


def confirm_email_change(user, email, otp):
    email = (email or "").strip().lower()
    _check(f"v:{user['id']}", otp, email)
    x("UPDATE users SET email=? WHERE id=?", (email, user["id"]))


def new_session(uid):
    tok = secrets.token_hex(24)
    x("INSERT INTO sessions VALUES(?,?,?,?)", (tok, uid, now(), now()))
    return tok


def user_from_token(tok):
    if not tok:
        raise HTTPException(401, "Please log in")
    s = q("SELECT * FROM sessions WHERE token=?", (tok,), one=True)
    if not s or now() - s["created"] > C.SESSION_DAYS * 86400:
        raise HTTPException(401, "Session expired, please log in again")
    u = q("SELECT * FROM users WHERE id=?", (s["user_id"],), one=True)
    if not u or not u["active"]:
        raise HTTPException(401, "This account is not active")
    if now() - (s["last_seen"] or 0) > 300:
        x("UPDATE sessions SET last_seen=? WHERE token=?", (now(), tok))
    return with_owner_contact(u)


def with_owner_contact(u):
    """A second profile of the same person (say the patient side of a shop owner) has no mobile of its own: the
    mobile number belongs to the main account. Fill it in so bookings, deliveries and messages reach the person."""
    if u and u.get("profile_of") and not u.get("phone"):
        m = q("SELECT phone, email FROM users WHERE id=?", (u["profile_of"],), one=True)
        if m:
            u = dict(u)
            u["phone"] = m["phone"]
            if not u.get("email"):
                u["email"] = m["email"] or ""
    return u


def auth(authorization: str | None = Header(None), t: str | None = Query(None)):
    """Bearer token in the header; `?t=` is accepted for file downloads (CSV exports, prints)."""
    tok = authorization.split(" ", 1)[1] if authorization and authorization.startswith("Bearer ") else t
    return user_from_token(tok)


def need(user, *roles):
    if user["role"] not in roles:
        raise HTTPException(403, "Not allowed for this login")


def need_staff(user, *staff_roles):
    need(user, "admin")
    if user.get("staff_role") not in ("super", *staff_roles):
        raise HTTPException(403, "Only the Super Admin can do this" if not staff_roles else
                            "Your staff access does not include this")
