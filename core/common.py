"""Shared helpers: booking events, flags, codes, signed file links and notifications."""
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone

from . import config as C
from . import integrations as I
from .db import now, q, x, update

IST = timezone(timedelta(hours=5, minutes=30))
ACTIVE = ("OFFERED", "ASSIGNED", "CONFIRMING", "CONFIRMED", "UNREACHABLE", "EN_ROUTE", "ARRIVED", "COLLECTED",
          "TO_LAB", "OUT_FOR_DELIVERY", "AT_DROP", "FAILED", "RETURNING")
DONE = ("DELIVERED", "REPORT_READY", "RETURNED", "SAMPLE_REJECTED")
SLOTS = ["07:00–08:00", "08:00–09:00", "09:00–10:00", "10:00–11:00", "11:00–12:00", "16:00–17:00",
         "17:00–18:00", "18:00–19:00"]


def today_ist():
    return datetime.now(IST).date()


def day_start(d=None):
    d = d or today_ist()
    return datetime.combine(d, datetime.min.time(), IST).timestamp()


def fmt_ts(ts, f="%d %b, %I:%M %p"):
    return datetime.fromtimestamp(ts, IST).strftime(f) if ts else ""


def rupee(n):
    return "₹" + f"{int(round(n or 0)):,}"


def event(booking_id, actor, text, ts=None):
    x("INSERT INTO events(booking_id, ts, actor, text) VALUES(?,?,?,?)", (booking_id, ts or now(), actor, text))


def flags(b):
    try:
        return json.loads(b.get("flags") or "{}")
    except Exception:
        return {}


def set_flags(bid, f):
    x("UPDATE bookings SET flags=? WHERE id=?", (json.dumps(f), bid))


def upd(bid, **kw):
    kw["updated"] = now()
    update("bookings", bid, **kw)


def get_b(bid):
    return q("SELECT * FROM bookings WHERE id=?", (bid,), one=True)


def next_code():
    r = q("SELECT MAX(id) AS n FROM bookings", one=True)
    return f"{C.BRAND['code_prefix']}-{10001 + (r['n'] or 0)}"


def code4():
    return str(secrets.randbelow(9000) + 1000)


def token():
    return secrets.token_urlsafe(12)


# ---- signed links for private files (photos, reports, prescriptions)
def sign(name):
    return hmac.new(C.SECRET.encode(), str(name).encode(), hashlib.sha256).hexdigest()[:24]


def file_url(name):
    return f"/files/{name}?k={sign(name)}" if name else None


def report_url(b):
    if not b.get("report") or not b.get("report_token"):
        return None
    return f"/report/{b['code']}?k={b['report_token']}"


def track_url(b):
    return f"/t/{b['code']}?k={b['track_token']}" if b.get("track_token") else None


def abs_url(path):
    return (C.PUBLIC_URL + path) if (C.PUBLIC_URL and path) else path


# ---- notifications: in-app inbox for every role, plus SMS / WhatsApp to phones when those are live
def notify(user_id, title, body, link="", sms_phone=None, kind="update"):
    if user_id:
        x("INSERT INTO notifications(user_id,ts,title,body,link) VALUES(?,?,?,?,?)", (user_id, now(), title, body, link))
    if sms_phone:
        I.send_sms(sms_phone, kind, f"{C.BRAND['name']}: {title}. {body}"[:300])


def notify_role(role, title, body, link="", lab_id=None, dist_id=None):
    sql, args = "SELECT id FROM users WHERE role=? AND active=1", [role]
    if lab_id:
        sql += " AND lab_id=?"
        args.append(lab_id)
    if dist_id:
        sql += " AND dist_id=?"
        args.append(dist_id)
    for u in q(sql, tuple(args)):
        notify(u["id"], title, body, link)


def notify_rider(rider_id, title, body, link=""):
    u = q("SELECT id FROM users WHERE rider_id=?", (rider_id,), one=True)
    if u:
        notify(u["id"], title, body, link)


PATIENT_MSG = {
    "confirmed": ("Booking confirmed", "{code}: {when}. We will assign a trained collector shortly."),
    "assigned": ("Collector assigned", "{rider} will collect the sample for {code}. Please confirm availability."),
    "en_route": ("Collector on the way", "{rider} has started for your address. Keep your 4-digit code ready."),
    "arrived": ("Collector has arrived", "{rider} is at your address for {code}."),
    "collected": ("Sample collected", "Box {box} sealed for {code}; on its way to {lab}."),
    "delivered": ("Sample reached the lab", "{lab} received the sample for {code}."),
    "report": ("Report ready", "The report for {code} is ready to view in the app."),
    "recollect": ("Sample needs to be collected again", "{lab} could not test the sample for {code}. Choose a "
                                                       "time for a free re-collection."),
    "refunded": ("Refund processed", "{amount} refunded for {code}."),
    "cancelled": ("Booking cancelled", "{code} was cancelled."),
    "payment_ok": ("Payment confirmed", "Payment of {amount} received for {code}."),
}


def notify_patient(b, key, **extra):
    if not b or b.get("type") != "home" or not b.get("user_id"):
        return
    t, body = PATIENT_MSG[key]
    lab = q("SELECT name FROM labs WHERE id=?", (b.get("lab_id"),), one=True) if b.get("lab_id") else None
    rider = q("SELECT name FROM riders WHERE id=?", (b.get("rider_id"),), one=True) if b.get("rider_id") else None
    vals = {"code": b["code"], "when": f"{b.get('slot_date')} {b.get('slot')}", "rider": rider["name"] if rider else
            "Our collector", "box": b.get("box_id") or "", "lab": lab["name"] if lab else "the lab",
            "amount": rupee(b.get("amount"))}
    vals.update(extra)
    notify(b["user_id"], t, body.format(**vals), f"#/p/b/{b['id']}",
           sms_phone=b.get("contact_main") if key in ("assigned", "en_route", "report", "recollect") else None,
           kind=key)
