"""Shared helpers: booking events, flags, codes, signed file links and notifications."""
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone

from . import config as C
from . import integrations as I
from . import mailer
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


def num(v, default=0, lo=None, hi=None):
    """A whole number typed by a person or read from a pasted sheet. Anything that is not a number counts as the
    default, so a stray letter gives a clear message from the caller and never a server error."""
    try:
        n = int(float(str(v).replace(",", "").strip()))
    except (TypeError, ValueError, OverflowError):
        n = default
    if lo is not None:
        n = max(lo, n)
    if hi is not None:
        n = min(hi, n)
    return n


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


# ---- notifications: in-app inbox for every role, email where the person has one, SMS stays dummy (logged)
def user_email(user_id):
    u = q("SELECT email, notify_email, active FROM users WHERE id=?", (user_id,), one=True) if user_id else None
    return u["email"] if u and u["email"] and u["notify_email"] and u["active"] else ""


def notify(user_id, title, body, link="", sms_phone=None, kind="update", email=False):
    if user_id:
        x("INSERT INTO notifications(user_id,ts,title,body,link) VALUES(?,?,?,?,?)", (user_id, now(), title, body, link))
        if email:
            to = user_email(user_id)
            if to:
                mailer.generic(to, title, body, link)
    if sms_phone:
        I.send_sms(sms_phone, kind, f"{C.BRAND['name']}: {title}. {body}"[:300])


def notify_role(role, title, body, link="", lab_id=None, dist_id=None, email=False):
    sql, args = "SELECT id FROM users WHERE role=? AND active=1", [role]
    if lab_id:
        sql += " AND lab_id=?"
        args.append(lab_id)
    if dist_id:
        sql += " AND dist_id=?"
        args.append(dist_id)
    for u in q(sql, tuple(args)):
        notify(u["id"], title, body, link, email=email)
    if email and role == "admin":
        mailer.to_admins(f"{C.BRAND['name']} ops: {title}", title, mailer.para(mailer.esc(body))
                         + mailer.button("Open admin", mailer.app_link(link)), "admin")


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
    "report": ("Report ready", "The report for {code} is ready. Open it in the app or from the email link."),
    "recollect": ("Sample needs to be collected again", "{lab} could not test the sample for {code}. Choose a "
                                                       "time for a free re-collection."),
    "refunded": ("Refund processed", "{amount} refunded for {code}."),
    "cancelled": ("Booking cancelled", "{code} was cancelled."),
    "payment_ok": ("Payment confirmed", "Payment of {amount} received for {code}."),
}


EMAIL_KEYS = ("confirmed", "assigned", "collected", "report", "recollect", "refunded", "cancelled", "payment_ok")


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
    text = body.format(**vals)
    notify(b["user_id"], t, text, f"#/p/r/{b['id']}" if key == "report" else f"#/p/b/{b['id']}",
           sms_phone=b.get("contact_main") if key in ("assigned", "en_route", "report", "recollect") else None,
           kind=key)
    if key == "collected":
        try:
            from .v5 import first_order_done, set_drop
            set_drop(b)
            first_order_done(b["user_id"], b["code"], "test")
        except Exception as e:  # a reward problem must never break the collection flow
            print("referral reward error:", repr(e))
    if key == "report":
        try:
            from .v5 import share_report
            share_report(b)
        except Exception as e:
            print("report share error:", repr(e))
    if key in EMAIL_KEYS:
        try:
            booking_email(b, key, t, text, lab, rider)
        except Exception as e:  # an email problem must never break the booking flow
            print("booking email error:", repr(e))


def booking_email(b, key, title, text, lab=None, rider=None):
    to = user_email(b["user_id"])
    if not to:
        return
    E = mailer
    try:
        tests = json.loads(b.get("tests") or "[]")
    except Exception:
        tests = []
    names = ", ".join(t.get("name", "") for t in tests)
    fasting = any(t.get("fasting") for t in tests)
    when = ""
    if b.get("slot_date"):
        try:
            when = datetime.strptime(b["slot_date"], "%Y-%m-%d").strftime("%a %d %b %Y") + ", " + (b.get("slot") or "")
        except ValueError:
            when = f"{b['slot_date']} {b.get('slot') or ''}"
    pay = {"online": "Online", "upi_qr": "UPI", "cash": "Cash on collection", "free": "Free re-collection"}.get(
        b.get("pay_method"), b.get("pay_method") or "")
    if b.get("pay_status") == "paid":
        pay += " · paid"
    summary = E.rows([("Booking", E.esc(b["code"])), ("Patient", E.esc(b.get("patient_name"))),
                      ("Tests", E.esc(names)), ("Visit", E.esc(when)), ("Lab", E.esc(lab["name"] if lab else "")),
                      ("Address", E.esc(b.get("addr") or "")), ("Amount", E.esc(rupee(b.get("amount")))),
                      ("Payment", E.esc(pay))])
    body, cta = E.para(E.esc(text)), ("Open booking", E.app_link(f"#/p/b/{b['id']}"))
    if key == "confirmed":
        body = E.para(f"Your home sample collection is booked for <b>{E.esc(when)}</b>. We will assign a trained "
                      f"collector and send you their name before the visit.") + summary
        if fasting:
            body += E.para("<b>Fasting needed:</b> please do not eat for 10–12 hours before the visit. Water is fine.")
        if b.get("verify_code"):
            body += E.para(f"Share this code with the collector when they arrive: <b>{E.esc(b['verify_code'])}</b>")
        if track_url(b):
            cta = ("Track your booking", track_url(b))
    elif key == "assigned":
        body = E.para(f"<b>{E.esc(rider['name'] if rider else 'Our collector')}</b> will collect the sample for "
                      f"{E.esc(b['code'])} on {E.esc(when)}. Please keep the patient available at the address.") + summary
        if track_url(b):
            cta = ("Track the collector live", track_url(b))
    elif key == "collected":
        body = E.para(f"The sample was sealed in box <b>{E.esc(b.get('box_id') or '')}</b> and is on its way to "
                      f"{E.esc(lab['name'] if lab else 'the lab')}. We will email you when the report is ready.")
    elif key == "report":
        body = E.para(f"The report for <b>{E.esc(b.get('patient_name'))}</b> ({E.esc(names)}) is ready.")
        res = q("SELECT name, value, unit, flag FROM results WHERE booking_id=?", (b["id"],))
        if res:
            off = [r for r in res if r["flag"] != "normal"]
            body += E.para(f"{len(res) - len(off)} of {len(res)} results are within the lab's range."
                           + (" Outside the range: " + ", ".join(E.esc(r["name"]) for r in off[:6]) + "." if off else ""))
            body += E.para("Open the app to see each result explained and compared with earlier tests, share it with "
                           "your doctor, or ask for a free doctor call.", muted=True, small=True)
        if report_url(b):
            cta = ("View report", report_url(b))
        body += E.para("Please discuss the results with your doctor.", muted=True, small=True)
    elif key == "payment_ok":
        body = E.para(f"We received {E.esc(rupee(b.get('amount')))} for {E.esc(b['code'])}. Thank you.") + summary
        if b.get("track_token"):
            cta = ("Download receipt", f"/receipt/{b['code']}?k={b['track_token']}")
    elif key == "recollect":
        body = E.para(E.esc(text) + " The re-collection is free.")
    elif key in ("cancelled", "refunded"):
        body = E.para(E.esc(text)) + summary
        if key == "cancelled" and b.get("pay_status") == "paid":
            body += E.para("If you paid online, the refund is processed to the same account within 5–7 working days.",
                           muted=True, small=True)
    body += E.button(cta[0], cta[1])
    E.send(to, f"{title} · {b['code']}", title, body, key, preheader=text)


def log_temp(b, at, value, who):
    """Record a cool-box temperature on a booking; out-of-range readings raise an alert for Admin."""
    if value in (None, ""):
        return None
    try:
        c = round(float(value), 1)
    except (TypeError, ValueError):
        c = None
    if c is None or not -20 <= c <= 50:
        from fastapi import HTTPException
        raise HTTPException(400, "Enter the box temperature in °C, for example 6")
    from .db import setting
    lo, hi = setting("temp_min"), setting("temp_max")
    out = not lo <= c <= hi
    f = flags(get_b(b["id"]))
    f.setdefault("temps", []).append({"at": at, "c": c, "ts": now(), "out": out, "by": who})
    set_flags(b["id"], f)
    label = {"collection": "at collection", "lab": "at the lab"}.get(at, at)
    event(b["id"], who, f"Cool box {c:g} °C {label}" + (f" — outside {lo:g}–{hi:g} °C" if out else " (in range)"))
    if out:
        x("INSERT INTO alerts(ts,kind,text,booking_id,rider_id) VALUES(?,?,?,?,?)",
          (now(), "temperature", f"{b['code']}: cool box {c:g} °C {label} (allowed {lo:g}–{hi:g} °C)", b["id"],
           b.get("rider_id")))
    return out
