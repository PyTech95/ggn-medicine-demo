"""Mobile-number + OTP login, sessions and role checks."""
import hashlib
import secrets

from fastapi import Header, HTTPException, Query

from . import config as C
from . import integrations as I
from .db import now, q, x

OTP_TTL = 300          # seconds
MAX_ATTEMPTS = 5
MAX_SENDS = 4          # per 10 minutes


def digits(s, n=10):
    return "".join(ch for ch in str(s or "") if ch.isdigit())[-n:]


def _hash(phone, otp):
    return hashlib.sha256(f"{C.SECRET}:{phone}:{otp}".encode()).hexdigest()


def request_otp(phone):
    phone = digits(phone)
    if len(phone) != 10 or phone[0] not in "6789":
        raise HTTPException(400, "Enter a valid 10-digit mobile number")
    o = q("SELECT * FROM otps WHERE phone=?", (phone,), one=True)
    t = now()
    sends, window = (o["sends"], o["window_start"]) if o else (0, t)
    if t - (window or t) > 600:
        sends, window = 0, t
    if sends >= MAX_SENDS:
        raise HTTPException(429, "Too many OTP requests. Please try again in 10 minutes.")
    otp = f"{secrets.randbelow(900000) + 100000}"
    x("INSERT OR REPLACE INTO otps(phone,otp_hash,created,attempts,sends,window_start) VALUES(?,?,?,?,?,?)",
      (phone, _hash(phone, otp), t, 0, sends + 1, window))
    sent = I.send_otp_sms(phone, otp)
    u = q("SELECT role, active FROM users WHERE phone=?", (phone,), one=True)
    res = {"phone": phone, "registered": bool(u), "role": u["role"] if u else "patient", "sms": sent}
    if C.DEMO_MODE:
        res["demo_otp"] = otp
    elif not sent and not (phone in C.TEST_OTP_PHONES and C.TEST_OTP):
        raise HTTPException(503, "SMS service is not configured yet. Please contact support.")
    return res


def verify_otp(phone, otp):
    phone = digits(phone)
    otp = str(otp or "").strip()
    if phone in C.TEST_OTP_PHONES and C.TEST_OTP and otp == C.TEST_OTP:
        x("DELETE FROM otps WHERE phone=?", (phone,))
        return phone
    o = q("SELECT * FROM otps WHERE phone=?", (phone,), one=True)
    if not o or now() - o["created"] > OTP_TTL:
        raise HTTPException(400, "OTP expired. Please request a new one.")
    if o["attempts"] >= MAX_ATTEMPTS:
        raise HTTPException(429, "Too many wrong attempts. Please request a new OTP.")
    if o["otp_hash"] != _hash(phone, otp):
        x("UPDATE otps SET attempts=attempts+1 WHERE phone=?", (phone,))
        raise HTTPException(400, "Wrong OTP. Please check and try again.")
    x("DELETE FROM otps WHERE phone=?", (phone,))
    return phone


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
