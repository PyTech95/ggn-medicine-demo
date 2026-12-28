"""v5 (client meeting, 17 Dec 2026): password logins for partners, partner subscriptions, wallet rules and
referrals on the first completed order, pay-now discount and door-cancel charge, tests-first lab comparison with
ratings, nearby medicine shops with discounts, monthly medicine subscriptions, medicine chat, shop-to-distributor
bulk orders with stock, clinic portal with lab choice, lab drop rounds every two hours with rider handover, report
and bill sharing by WhatsApp and email (also to family members), admin analytics and staff HR."""
import hashlib
import json
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse

from . import config as C
from . import geo
from . import integrations as I
from . import mailer
from .auth import auth, digits, need, need_staff, new_session, parse_ident, user_by_email
from .common import (IST, abs_url, code4, event, file_url, flags, fmt_ts, get_b, next_code, notify, notify_role,
                     notify_rider, num, report_url, rupee, set_flags, today_ist, token, track_url, upd, user_email)
from .db import audit, jl, now, q, set_setting, setting, setting_raw, update, x
from .views import booking_view

router = APIRouter()

KINDS = {"lab": "Lab", "clinic": "Clinic", "distributor": "Distributor", "shop": "Medicine shop"}


def _first(name):
    return (name or "").split(" ")[0]


# ================================================================== passwords
def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), (C.SECRET + salt).encode(), 120_000).hex()
    return f"{salt}${h}"


def check_pw(pw, stored):
    if not stored or "$" not in stored:
        return False
    salt, _ = stored.split("$", 1)
    return secrets.compare_digest(hash_pw(pw, salt), stored)


def new_password():
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789"
    return "".join(secrets.choice(alphabet) for _ in range(10))


@router.post("/api/auth/password-login")
async def password_login(req: Request):
    b = await req.json()
    kind, val = parse_ident(b.get("ident"))
    key = "pw:" + val
    o = q("SELECT * FROM otps WHERE phone=?", (key,), one=True)
    if o and o["attempts"] >= 6 and now() - (o["window_start"] or 0) < 900:
        raise HTTPException(429, "Too many wrong passwords. Try again in 15 minutes or log in with an OTP.")
    u = q("SELECT * FROM users WHERE phone=? AND deleted=0", (val,), one=True) if kind == "phone" else user_by_email(val)
    pw_in = str(b.get("password") or "")
    if u and not check_pw(pw_in, u.get("password_hash") or ""):
        # the same person's other profiles (a shop or rider login on a patient's number) have their own passwords
        main = q("SELECT * FROM users WHERE id=?", (u["profile_of"],), one=True) if u.get("profile_of") else u
        others = [main] + q("SELECT * FROM users WHERE profile_of=? AND deleted=0", (main["id"],))
        if kind == "email":
            others += q("SELECT * FROM users WHERE lower(email)=? AND deleted=0", (val,))
        u = next((o for o in others if o and o.get("password_hash") and check_pw(pw_in, o["password_hash"])), u)
    if not u or not check_pw(pw_in, u.get("password_hash") or ""):
        n = (o["attempts"] + 1) if o and now() - (o["window_start"] or 0) < 900 else 1
        x("INSERT OR REPLACE INTO otps(phone,otp_hash,created,attempts,sends,window_start) VALUES(?,?,?,?,?,?)",
          (key, "", now(), n, 0, o["window_start"] if o and n > 1 else now()))
        if b.get("door") == "staff":
            raise HTTPException(400, "The ID or password is not right.")
        raise HTTPException(400, "The ID or password is not right. Partners get their ID and password from "
                                 f"{C.BRAND['name']}; patients log in with an OTP.")
    if not u["active"]:
        raise HTTPException(403, "This account is not active. Please contact support.")
    door = b.get("door") or ""
    if door == "staff" and u["role"] != "admin":
        raise HTTPException(403, "This page is for staff. Patients, partners and riders log in at /app.")
    if door != "staff" and u["role"] == "admin" and not C.DEMO_MODE:
        raise HTTPException(403, "Staff accounts log in at /admin.")
    x("DELETE FROM otps WHERE phone=?", (key,))
    from .auth import with_owner_contact
    return {"token": new_session(u["id"]), "user": with_owner_contact(u)}


@router.post("/api/me/password")
async def set_my_password(req: Request, u=Depends(auth)):
    b = await req.json()
    pw = str(b.get("password") or "")
    if len(pw) < 8:
        raise HTTPException(400, "Use at least 8 characters")
    if u.get("password_hash") and not check_pw(str(b.get("current") or ""), u["password_hash"]):
        raise HTTPException(400, "The current password is not right")
    x("UPDATE users SET password_hash=? WHERE id=?", (hash_pw(pw), u["id"]))
    return {"ok": True}


def superadmin(u=Depends(auth)):
    need_staff(u)
    return u


def staff_admin(u=Depends(auth)):
    need(u, "admin")
    return u


@router.post("/api/admin/users/{uid}/password")
def reset_password(uid: int, u=Depends(superadmin)):
    t = q("SELECT * FROM users WHERE id=?", (uid,), one=True)
    if not t or t["role"] == "patient":
        raise HTTPException(400, "Passwords are for partner, rider and staff logins")
    pw = new_password()
    x("UPDATE users SET password_hash=? WHERE id=?", (hash_pw(pw), uid))
    audit(u, "set_password", f"{t['name']} ({t['phone']})")
    staff = t["role"] == "admin"
    if t.get("email"):
        mailer.send(t["email"], f"Your {C.BRAND['name']} login", "Your login details",
                    mailer.para(f"Log in to {C.BRAND['name']} {'Admin' if staff else 'app'} with your registered "
                                f"mobile number <b>{mailer.esc(t['phone'])}</b> or this email, and this password:")
                    + mailer.code_box(pw) + mailer.para("Change it after you log in (Password button).", muted=True)
                    + mailer.button("Open Admin" if staff else "Open the app", "/admin" if staff else "/app"),
                    "partner_login")
    return {"ok": True, "password": pw, "phone": t["phone"], "name": t["name"], "staff": staff}


# ================================================================== partner subscriptions
def _trial(table, row):
    if row and row.get("valid_until") is None:
        new_partner_trial(table, row["id"])
        row = q(f"SELECT * FROM {table} WHERE id=?", (row["id"],), one=True)
    return row


def partner_of(user):
    """(kind, row) of the business a lab, clinic or distributor login belongs to; None for other roles."""
    role = user.get("role")
    if role == "lab" and user.get("lab_id"):
        r = _trial("labs", q("SELECT * FROM labs WHERE id=?", (user["lab_id"],), one=True))
        return ("lab", r) if r else None
    if role == "clinic" and user.get("clinic_id"):
        r = _trial("clinics", q("SELECT * FROM clinics WHERE id=?", (user["clinic_id"],), one=True))
        return ("clinic", r) if r else None
    if role == "distributor" and user.get("dist_id"):
        r = _trial("distributors", q("SELECT * FROM distributors WHERE id=?", (user["dist_id"],), one=True))
        return ("shop" if r["retail"] else "distributor", r) if r else None
    return None


TABLE = {"lab": "labs", "clinic": "clinics", "distributor": "distributors", "shop": "distributors"}


def _valid(row):
    return row.get("valid_until") is None or row["valid_until"] > now()


def sub_state(kind, row):
    vu = row.get("valid_until") or (now() + (setting("trial_days") or 7) * 86400)
    left = (vu - now()) / 86400
    paid = q("SELECT COUNT(*) AS n FROM partner_subs WHERE kind=? AND ref_id=? AND status='paid' AND amount>0",
             (kind, row["id"]), one=True)["n"]
    return {"kind": kind, "kind_label": KINDS[kind], "id": row["id"], "name": row["name"], "valid_until": vu,
            "days_left": int(left) if left > 0 else 0, "expired": vu <= now(), "trial": not paid,
            "due_soon": 0 < left <= 2, "price_month": int(setting(f"sub_{kind}")),
            "plans": plans(kind)}


def plans(kind):
    p = int(setting(f"sub_{kind}"))
    off = setting("sub_6m_off_pct") or 0
    return [{"months": 1, "amount": p}, {"months": 2, "amount": 2 * p},
            {"months": 6, "amount": int(round(6 * p * (1 - off / 100)))}]


def extend(kind, ref_id, months, amount, method, note="", actor=None):
    row = q(f"SELECT * FROM {TABLE[kind]} WHERE id=?", (ref_id,), one=True)
    if not row:
        raise HTTPException(404, "Partner not found")
    start = max(now(), row.get("valid_until") or 0)
    end = start + months * 30 * 86400
    x(f"UPDATE {TABLE[kind]} SET valid_until=? WHERE id=?", (end, ref_id))
    x("INSERT INTO partner_subs(kind,ref_id,months,amount,start,end,method,status,note,created) "
      "VALUES(?,?,?,?,?,?,?,?,?,?)", (kind, ref_id, months, amount, start, end, method, "paid", note[:200], now()))
    if actor:
        audit(actor, "partner_subscription", f"{KINDS[kind]} {row['name']}: {months} month(s), {rupee(amount)}")
    return end


def sub_blocked(user, path):
    """Partners whose plan has ended can still log in, see their plan and pay; everything else waits."""
    p = partner_of(user)
    if not p:
        return None
    kind, row = p
    if _valid(row):
        return None
    if any(path.startswith(s) for s in ("/api/partner/subscription", "/api/me", "/api/auth", "/api/notifications",
                                        "/api/config", "/api/support", "/api/tickets")):
        return None
    return f"Your {C.BRAND['name']} plan for {row['name']} has ended. Renew it to continue."


@router.get("/api/partner/subscription")
def my_subscription(u=Depends(auth)):
    p = partner_of(u)
    if not p:
        raise HTTPException(400, "Plans are for labs, clinics, distributors and medicine shops")
    kind, row = p
    st = sub_state(kind, row)
    st["history"] = q("SELECT * FROM partner_subs WHERE kind=? AND ref_id=? ORDER BY id DESC LIMIT 20",
                      (kind, row["id"]))
    return st


@router.post("/api/partner/subscription/pay")
async def pay_subscription(req: Request, u=Depends(auth)):
    p = partner_of(u)
    if not p:
        raise HTTPException(400, "Plans are for labs, clinics, distributors and medicine shops")
    kind, row = p
    b = await req.json()
    plan = next((pl for pl in plans(kind) if pl["months"] == int(b.get("months") or 0)), None)
    if not plan:
        raise HTTPException(400, "Choose a plan")
    if not C.DEMO_MODE:
        raise HTTPException(400, "Online plan payment is being set up. Please pay by UPI or bank transfer and send "
                                 "the reference to support; our team will renew the plan.")
    if b.get("result") != "success":
        raise HTTPException(400, "Payment was not completed")
    end = extend(kind, row["id"], plan["months"], plan["amount"], "online", "Paid in the app", u)
    notify(u["id"], "Plan renewed", f"{row['name']}: paid {rupee(plan['amount'])} for {plan['months']} month(s). "
                                    f"Valid till {fmt_ts(end, '%d %b %Y')}.", "")
    notify_role("admin", "Partner plan renewed", f"{KINDS[kind]} {row['name']} paid {rupee(plan['amount'])} for "
                                                 f"{plan['months']} month(s)", "#/admin/plans")
    return sub_state(kind, q(f"SELECT * FROM {TABLE[kind]} WHERE id=?", (row["id"],), one=True))


def _all_partners():
    out = []
    for kind, sql in (("lab", "SELECT * FROM labs"), ("clinic", "SELECT * FROM clinics"),
                      ("distributor", "SELECT * FROM distributors WHERE retail=0"),
                      ("shop", "SELECT * FROM distributors WHERE retail=1")):
        for r in q(sql):
            s = sub_state(kind, r)
            s.pop("plans")
            s["active"] = r["active"]
            out.append(s)
    return out


@router.get("/api/admin/plans")
def admin_plans(u=Depends(staff_admin)):
    rows = _all_partners()
    rows.sort(key=lambda s: (not s["expired"], s["valid_until"]))
    t0 = now() - 30 * 86400
    rev = q("SELECT COALESCE(SUM(amount),0) AS a FROM partner_subs WHERE created>=? AND status='paid'", (t0,), one=True)
    return {"partners": rows, "prices": {k: int(setting(f"sub_{k}")) for k in KINDS},
            "trial_days": int(setting("trial_days")), "six_month_off": setting("sub_6m_off_pct"),
            "revenue_30d": int(rev["a"]),
            "recent": q("SELECT * FROM partner_subs ORDER BY id DESC LIMIT 30")}


@router.post("/api/admin/plans/extend")
async def admin_extend(req: Request, u=Depends(superadmin)):
    b = await req.json()
    kind = b.get("kind")
    if kind not in KINDS:
        raise HTTPException(400, "Unknown partner type")
    months = int(b.get("months") or 0)
    if months not in (1, 2, 3, 6, 12):
        raise HTTPException(400, "Choose 1, 2, 3, 6 or 12 months")
    amount = max(0, int(b.get("amount") or 0))
    end = extend(kind, int(b.get("id") or 0), months, amount, b.get("method") or "admin", b.get("note") or "", u)
    return {"ok": True, "valid_until": end}


@router.post("/api/admin/plans/stop")
async def admin_stop(req: Request, u=Depends(superadmin)):
    b = await req.json()
    kind = b.get("kind")
    if kind not in KINDS:
        raise HTTPException(400, "Unknown partner type")
    x(f"UPDATE {TABLE[kind]} SET valid_until=? WHERE id=?", (now() - 1, int(b.get("id") or 0)))
    audit(u, "partner_plan_stop", f"{kind} {b.get('id')}")
    return {"ok": True}


def sub_reminders():
    """Daily from two days before a plan ends, and once when it has ended."""
    if datetime.now(IST).hour < 10:
        return
    day = today_ist().isoformat()
    for s in _all_partners():
        if not s["active"]:
            continue
        left = (s["valid_until"] - now()) / 86400
        if left > 2 or left < -1:
            continue
        key = f"sub:{s['kind']}:{s['id']}:{day}"
        if q("SELECT key FROM reminders_sent WHERE key=?", (key,), one=True):
            continue
        x("INSERT INTO reminders_sent VALUES(?,?)", (key, now()))
        col = {"lab": "lab_id", "clinic": "clinic_id", "distributor": "dist_id", "shop": "dist_id"}[s["kind"]]
        role = {"lab": "lab", "clinic": "clinic", "distributor": "distributor", "shop": "distributor"}[s["kind"]]
        if left > 0:
            title = "Your plan ends soon"
            text = (f"{s['name']}: your {C.BRAND['name']} plan ends on {fmt_ts(s['valid_until'], '%d %b')}. "
                    f"Renew it in the app to keep receiving orders.")
        else:
            title = "Your plan has ended"
            text = f"{s['name']}: the plan has ended and the service is paused. Renew it in the app to continue."
        for usr in q(f"SELECT id FROM users WHERE role=? AND {col}=? AND active=1", (role, s["id"])):
            notify(usr["id"], title, text, "#/plan", email=True)
        if left <= 0:
            notify_role("admin", "Partner plan ended", f"{s['kind_label']} {s['name']}: service paused", "#/admin/plans")


# ================================================================== wallet and referral
def welcome(uid):
    amt = int(setting("welcome_bonus") or 0)
    u = q("SELECT * FROM users WHERE id=?", (uid,), one=True)
    if amt and u and not u.get("welcome_given"):
        x("UPDATE users SET welcome_given=1 WHERE id=?", (uid,))
        from .health import wallet_add
        wallet_add(uid, amt, "welcome", f"Welcome to {C.BRAND['name']}", "welcome")
        notify(uid, f"₹{amt} added to your wallet",
               f"Welcome to {C.BRAND['name']}. Use it on tests and medicines: up to {int(setting('wallet_max_pct'))}% "
               f"of an order of {rupee(setting('wallet_min_order'))} or more.", "#/p/wallet")


def link_referral(uid, code):
    code = (code or "").strip().upper()
    if not code:
        return None
    me = q("SELECT * FROM users WHERE id=?", (uid,), one=True)
    if me["referred_by"]:
        raise HTTPException(400, "A referral code is already on your account")
    if has_completed_order(uid):
        raise HTTPException(400, "Referral codes are for new patients before their first order")
    ref = q("SELECT * FROM users WHERE ref_code=? AND active=1 AND role='patient'", (code,), one=True)
    if not ref or ref["id"] == uid:
        raise HTTPException(400, "This referral code is not valid")
    x("UPDATE users SET referred_by=? WHERE id=?", (ref["id"], uid))
    notify(ref["id"], "A friend joined with your code",
           f"{_first(me['name'])} joined. You both get ₹{int(setting('referral_reward'))} when they complete their "
           f"first order.", "#/p/wallet")
    return ref


def has_completed_order(uid):
    return bool(q("SELECT id FROM bookings WHERE user_id=? AND type='home' AND status IN "
                  "('COLLECTED','TO_LAB','DELIVERED','REPORT_READY')", (uid,), one=True)
                or q("SELECT id FROM med_orders WHERE user_id=? AND status='DELIVERED'", (uid,), one=True))


def first_order_done(uid, ref_code, what):
    """A referred patient's first order is complete (sample collected or medicines delivered): pay both, once."""
    u = q("SELECT * FROM users WHERE id=?", (uid,), one=True)
    if not u or not u["referred_by"] or u["ref_rewarded"]:
        return
    x("UPDATE users SET ref_rewarded=1 WHERE id=?", (uid,))
    from .health import wallet_add
    friend_amt, ref_amt = int(setting("referral_welcome")), int(setting("referral_reward"))
    wallet_add(uid, friend_amt, "referral", "Referral credit: your first order is complete", ref_code)
    wallet_add(u["referred_by"], ref_amt, "referral", f"{_first(u['name'])} completed their first order", ref_code)
    notify(uid, f"₹{friend_amt} referral credit added", f"Your first {what} is complete, so your referral credit is "
                                                        f"now in your wallet.", "#/p/wallet")
    notify(u["referred_by"], "You earned referral credit",
           f"{_first(u['name'])} completed their first {what}. ₹{ref_amt} is added to your wallet.", "#/p/wallet",
           email=True)


def excluded_med(name):
    words = [w.strip().lower() for w in (setting_raw("wallet_excluded_meds") or "").split(",") if w.strip()]
    n = (name or "").lower()
    return any(w in n for w in words)


def wallet_usable(uid, eligible, order_total):
    """How much wallet credit may pay for this order under the Admin's rules."""
    from .health import wallet_balance
    bal = wallet_balance(uid)
    if bal <= 0 or eligible <= 0 or order_total < (setting("wallet_min_order") or 0):
        return 0
    return max(0, min(bal, int(eligible * (setting("wallet_max_pct") or 0) / 100), order_total))


def wallet_rules():
    return {"max_pct": int(setting("wallet_max_pct")), "min_order": int(setting("wallet_min_order")),
            "on_meds": bool(setting("wallet_on_meds")), "welcome": int(setting("welcome_bonus")),
            "reward": int(setting("referral_reward")), "friend": int(setting("referral_welcome"))}


def wallet_extra(uid):
    me = q("SELECT * FROM users WHERE id=?", (uid,), one=True)
    pending_me = int(setting("referral_welcome")) if me["referred_by"] and not me["ref_rewarded"] else 0
    waiting = q("SELECT COUNT(*) AS n FROM users WHERE referred_by=? AND ref_rewarded=0", (uid,), one=True)["n"]
    return {"rules": wallet_rules(), "pending_me": pending_me, "pending_friends": waiting * int(setting("referral_reward")),
            "pending": pending_me + waiting * int(setting("referral_reward"))}


# ================================================================== tests first, then labs
def lab_rating(lab_id):
    r = q("SELECT AVG(lab_rating) AS a, COUNT(lab_rating) AS n FROM bookings WHERE lab_id=? AND lab_rating IS NOT NULL",
          (lab_id,), one=True)
    return (round(r["a"], 1) if r["a"] else None), r["n"]


def open_labs():
    return [l for l in q("SELECT * FROM labs WHERE active=1") if _valid(l)]


@router.get("/api/tests/catalog")
def catalog():
    labs = {l["id"] for l in open_labs()}
    rows = q("SELECT * FROM tests WHERE active=1")
    cat = {}
    for t in rows:
        if t["lab_id"] not in labs:
            continue
        c = cat.setdefault(t["name"], {"name": t["name"], "is_package": t["is_package"], "includes": t["includes"],
                                       "fasting": t["fasting"], "category": t["category"], "min": t["price"],
                                       "max": t["price"], "mrp": t["mrp"], "labs": 0, "sla_min": t["sla_min"]})
        c["min"], c["max"] = min(c["min"], t["price"]), max(c["max"], t["price"])
        c["mrp"] = max(c["mrp"] or 0, t["mrp"] or 0)
        c["labs"] += 1
    return sorted(cat.values(), key=lambda c: (-c["is_package"], c["name"]))


@router.post("/api/labs/compare")
async def compare(req: Request):
    b = await req.json()
    names = [str(n) for n in (b.get("names") or [])][:30]
    if not names:
        raise HTTPException(400, "Choose at least one test")
    lat, lng = b.get("lat"), b.get("lng")
    out = []
    for l in open_labs():
        tests = q(f"SELECT id, name, price, fasting, sla_min, tubes, no_wallet FROM tests WHERE lab_id=? AND active=1 "
                  f"AND name IN ({','.join('?' * len(names))})", (l["id"], *names))
        if len({t["name"] for t in tests}) != len(set(names)):
            continue
        rating, n = lab_rating(l["id"])
        d = round(geo.hav(float(lat), float(lng), l["lat"], l["lng"]), 1) if lat not in (None, "") else None
        out.append({"id": l["id"], "name": l["name"], "sector": l["sector"], "address": l["address"],
                    "accreditation": l["accreditation"], "featured": l.get("featured") or 0, "chain": l.get("chain"),
                    "rating": rating, "ratings": n, "km": d, "tests": tests, "total": sum(t["price"] for t in tests),
                    "report_hours": max(1, round(max(t["sla_min"] for t in tests) / 60))})
    out.sort(key=lambda r: (-r["featured"], r["km"] if r["km"] is not None else 0, r["total"]))
    return out


# ================================================================== nearby medicine shops
def _hm(t, default):
    try:
        h, m = (int(v) for v in str(t or default).split(":"))
        return h * 60 + m
    except ValueError:
        h, m = (int(v) for v in default.split(":"))
        return h * 60 + m


def shop_open(d, ts=None):
    """A shop takes orders when it is online and inside its hours (or open 24×7)."""
    if not d.get("online", 1):
        return False
    if d.get("always_open"):
        return True
    t = datetime.fromtimestamp(ts or now(), IST)
    cur = t.hour * 60 + t.minute
    a, z = _hm(d.get("open_time"), "09:00"), _hm(d.get("close_time"), "22:00")
    return a <= cur < z if a < z else (cur >= a or cur < z)    # hours that run past midnight


def med_fee(d, lat, lng, ts=None):
    """Delivery charge from the shop to the patient: base + per road km, with night and evening-peak extras."""
    km = round(geo.hav(d["lat"], d["lng"], lat, lng) * 1.3, 1)
    fee = max(setting("med_fee_min") or 0, (setting("med_fee_base") or 0) + (setting("med_fee_per_km") or 0) * km)
    t = datetime.fromtimestamp(ts or now(), IST)
    cur = t.hour * 60 + t.minute
    extra, why = 0, ""
    if cur >= 22 * 60 or cur < 6 * 60:
        extra, why = int(setting("med_night_extra") or 0), "night"
    elif 17 * 60 <= cur < 19 * 60 + 30:
        extra, why = int(setting("med_peak_extra") or 0), "evening rush"
    return {"fee": int(round(fee / 5) * 5) + extra, "km": km, "extra": extra, "extra_why": why,
            "eta_min": int(25 + km * 4)}


def shop_rating(dist_id):
    r = q("SELECT AVG(rating) AS a, COUNT(rating) AS n FROM med_orders WHERE dist_id=? AND rating IS NOT NULL",
          (dist_id,), one=True)
    return (round(r["a"], 1) if r["a"] else None), r["n"]


def open_shops(include_closed=False):
    return [d for d in q("SELECT * FROM distributors WHERE retail=1 AND active=1")
            if _valid(d) and (include_closed or shop_open(d))]


def hours_text(d):
    if d.get("always_open"):
        return "Open 24×7"
    return f"{d.get('open_time') or '09:00'}–{d.get('close_time') or '22:00'}"


@router.get("/api/patient/shops")
def shops(lat: float, lng: float, u=Depends(auth)):
    out = []
    for d in open_shops():
        rating, n = shop_rating(d["id"])
        f = med_fee(d, lat, lng)
        out.append({"id": d["id"], "name": d["name"], "sector": d["sector"], "address": d["address"],
                    "discount_pct": d.get("discount_pct") or 0, "featured": d.get("featured") or 0,
                    "rating": rating, "ratings": n, "km": f["km"], "delivery": f["fee"], "extra_why": f["extra_why"],
                    "eta_min": f["eta_min"], "hours": hours_text(d), "licence": bool(d.get("drug_licence"))})
    out.sort(key=lambda s: (-s["featured"], s["km"]))
    return out[:25]


@router.get("/api/dist/shop-hours")
def get_hours(u=Depends(auth)):
    d = _dist_user(u)
    return {k: d.get(k) for k in ("open_time", "close_time", "always_open", "online")} | {"open_now": shop_open(d)}


@router.post("/api/dist/shop-hours")
async def set_hours(req: Request, u=Depends(auth)):
    d = _dist_user(u)
    b = await req.json()
    vals = {}
    for k in ("open_time", "close_time"):
        if k in b:
            try:
                h, m = (int(v) for v in str(b[k]).split(":"))
                assert 0 <= h < 24 and 0 <= m < 60
            except Exception:
                raise HTTPException(400, "Enter times like 09:00 and 22:00")
            vals[k] = f"{h:02d}:{m:02d}"
    for k in ("always_open", "online"):
        if k in b:
            vals[k] = int(bool(b[k]))
    if vals:
        x(f"UPDATE distributors SET {', '.join(k + '=?' for k in vals)} WHERE id=?", (*vals.values(), d["id"]))
    d = q("SELECT * FROM distributors WHERE id=?", (d["id"],), one=True)
    return {k: d.get(k) for k in ("open_time", "close_time", "always_open", "online")} | {"open_now": shop_open(d)}


# ================================================================== asking several shops, timeouts, next shop
def group_of(mo):
    gid = mo.get("group_id") or mo["id"]
    return q("SELECT * FROM med_orders WHERE id=? OR group_id=? ORDER BY id", (gid, gid))


def close_siblings(mo):
    """The patient chose this shop: the other shops asked for the same prescription stop working on it."""
    for o in group_of(mo):
        if o["id"] != mo["id"] and o["status"] in ("RX_REVIEW", "QUOTED"):
            update("med_orders", o["id"], status="CANCELLED", reject_reason="The patient chose another shop",
                   updated=now())
            notify_role("distributor", "Patient chose another shop", f"{o['code']}: closed, no action needed",
                        "#/dist/meds", dist_id=o["dist_id"])


def _forward(mo, d, auto):
    """Send the same prescription to shop `d` as a new try in the same group."""
    r = q("SELECT MAX(id) AS n FROM med_orders", one=True)
    code = f"RX-{50001 + (r['n'] or 0)}"
    oid = x("INSERT INTO med_orders(code,user_id,member_id,patient_name,address_id,addr,sector,lat,lng,zone_id,"
            "phone,dist_id,rx,request,status,created,updated,group_id,auto_next,expires_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,'RX_REVIEW',?,?,?,?,?)",
            (code, mo["user_id"], mo["member_id"], mo["patient_name"], mo["address_id"], mo["addr"],
             mo["sector"], mo["lat"], mo["lng"], mo["zone_id"], mo["phone"], d["id"], mo["rx"],
             mo["request"], now(), now(), mo.get("group_id") or mo["id"], int(bool(auto)),
             now() + (setting("med_reply_min") or 20) * 60))
    notify_role("distributor", "New medicine order", f"{code} · {mo['patient_name']} · {mo['sector']}: check "
                                                     f"the prescription and send a quote", "#/dist/meds",
                dist_id=d["id"], email=True)
    return oid, code


def _nearest_untried(mo):
    tried = {o["dist_id"] for o in group_of(mo)}
    cands = [d for d in open_shops() if d["id"] not in tried]
    cands.sort(key=lambda d: geo.hav(mo["lat"], mo["lng"], d["lat"], d["lng"]))
    return cands[0] if cands else None


def next_shop(mo, why):
    """A shop said it does not have the medicines or did not reply in time. In auto mode the prescription goes to
    the nearest open shop not asked yet; otherwise the patient chooses: another shop by hand, or auto."""
    grp = group_of(mo)
    if any(o["status"] in ("RX_REVIEW", "QUOTED", "CONFIRMED", "OUT_FOR_DELIVERY", "DELIVERED") for o in grp):
        return None
    if mo.get("auto_next") and len(grp) < 12:
        d = _nearest_untried(mo)
        if d:
            oid, code = _forward(mo, d, True)
            notify(mo["user_id"], f"Sent to {d['name']}", f"{why}. We sent your prescription to {d['name']}, the "
                                                          f"next nearest open shop ({code}).", "#/p/meds")
            return oid
    notify(mo["user_id"], f"{mo['code']}: {why}", "Choose another shop, or let us send it to the nearest open shop.",
           "#/p/meds", email=True)
    return None


@router.post("/api/patient/meds/{oid}/auto-next")
def auto_next(oid: int, u=Depends(auth)):
    """The patient chose 'auto': send to the nearest open shop not asked yet, and keep going if it cannot fill it."""
    need(u, "patient")
    mo = q("SELECT * FROM med_orders WHERE id=? AND user_id=?", (oid, u["id"]), one=True)
    if not mo:
        raise HTTPException(404, "Order not found")
    if any(o["status"] in ("RX_REVIEW", "QUOTED", "CONFIRMED") for o in group_of(mo)):
        raise HTTPException(400, "A shop is already working on this prescription")
    d = _nearest_untried(mo)
    if not d:
        raise HTTPException(400, "No other open shop is near this address right now. Try again later.")
    oid2, code = _forward(mo, d, True)
    return {"ok": True, "shop": d["name"], "code": code, "id": oid2}


def expire_med_requests():
    for mo in q("SELECT * FROM med_orders WHERE status='RX_REVIEW' AND expires_at IS NOT NULL AND expires_at<?",
                (now(),)):
        update("med_orders", mo["id"], status="EXPIRED", reject_reason="The shop did not reply in time", updated=now())
        notify_role("distributor", "Order skipped", f"{mo['code']}: no reply in time, so it went to another shop",
                    "#/dist/meds", dist_id=mo["dist_id"])
        shop = q("SELECT name FROM distributors WHERE id=?", (mo["dist_id"],), one=True)
        next_shop(mo, f"{shop['name'] if shop else 'The shop'} did not reply in time")


@router.post("/api/patient/meds/{oid}/resend")
async def resend(oid: int, req: Request, u=Depends(auth)):
    """Send a declined, expired or cancelled request to other shops the patient picks."""
    need(u, "patient")
    mo = q("SELECT * FROM med_orders WHERE id=? AND user_id=?", (oid, u["id"]), one=True)
    if not mo:
        raise HTTPException(404, "Order not found")
    b = await req.json()
    if any(o["status"] in ("RX_REVIEW", "QUOTED", "CONFIRMED") for o in group_of(mo)):
        raise HTTPException(400, "A shop is already working on this prescription")
    ids = [int(i) for i in b.get("dist_ids") or []][:int(setting("med_max_shops") or 1)]
    shops_ = {d["id"]: d for d in open_shops()}
    ids = [i for i in ids if i in shops_]
    if not ids:
        raise HTTPException(400, "Choose at least one open shop")
    gid = mo.get("group_id") or mo["id"]
    made = []
    for did in ids:
        r = q("SELECT MAX(id) AS n FROM med_orders", one=True)
        code = f"RX-{50001 + (r['n'] or 0)}"
        made.append(x("INSERT INTO med_orders(code,user_id,member_id,patient_name,address_id,addr,sector,lat,lng,zone_id,"
                      "phone,dist_id,rx,request,status,created,updated,group_id,auto_next,expires_at) "
                      "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,'RX_REVIEW',?,?,?,?,?)",
                      (code, u["id"], mo["member_id"], mo["patient_name"], mo["address_id"], mo["addr"], mo["sector"],
                       mo["lat"], mo["lng"], mo["zone_id"], mo["phone"], did, mo["rx"], mo["request"], now(), now(),
                       gid, int(bool(b.get("auto_next"))), now() + (setting("med_reply_min") or 20) * 60)))
        notify_role("distributor", "New medicine order", f"{code} · {mo['patient_name']}: check the prescription and "
                                                         f"send a quote", "#/dist/meds", dist_id=did, email=True)
    return {"ok": True, "orders": made}


# ================================================================== ratings
@router.post("/api/patient/meds/{oid}/rate")
async def rate_med(oid: int, req: Request, u=Depends(auth)):
    need(u, "patient")
    mo = q("SELECT * FROM med_orders WHERE id=? AND user_id=?", (oid, u["id"]), one=True)
    if not mo:
        raise HTTPException(404, "Order not found")
    if mo["status"] != "DELIVERED":
        raise HTTPException(400, "You can rate after the medicines are delivered")
    b = await req.json()
    stars, rider = int(b.get("stars") or 0), int(b.get("rider_stars") or 0)
    if not 1 <= stars <= 5 or (rider and not 1 <= rider <= 5):
        raise HTTPException(400, "Choose 1 to 5 stars")
    update("med_orders", oid, rating=stars, rider_rating=rider or None, feedback=(b.get("feedback") or "")[:300])
    if rider and mo.get("booking_id"):
        bk = get_b(mo["booking_id"])
        upd(bk["id"], rating=rider)
        if bk.get("rider_id"):
            r = q("SELECT AVG(rating) AS a FROM bookings WHERE rider_id=? AND rating IS NOT NULL", (bk["rider_id"],),
                  one=True)
            x("UPDATE riders SET rating=? WHERE id=?", (round(r["a"] or 4.7, 1), bk["rider_id"]))
    if stars <= 2:
        x("INSERT INTO alerts(ts,kind,text,booking_id,rider_id) VALUES(?,?,?,?,?)",
          (now(), "rating", f"Low shop rating {stars}/5 on {mo['code']}", mo.get("booking_id"), None))
    return {"ok": True}


# ================================================================== monthly medicine subscription
@router.post("/api/patient/meds/{oid}/subscribe")
async def subscribe(oid: int, req: Request, u=Depends(auth)):
    need(u, "patient")
    mo = q("SELECT * FROM med_orders WHERE id=? AND user_id=?", (oid, u["id"]), one=True)
    if not mo:
        raise HTTPException(404, "Order not found")
    on = bool((await req.json()).get("on"))
    if on and mo["status"] != "DELIVERED":
        raise HTTPException(400, "Start a monthly plan from a delivered order")
    base = datetime.fromtimestamp(mo["delivered_at"] or now(), IST).date()
    nxt = (base + timedelta(days=30)).isoformat()
    update("med_orders", oid, sub_active=1 if on else 0, sub_next=nxt if on else "", updated=now())
    if on:
        shop = q("SELECT name FROM distributors WHERE id=?", (mo["dist_id"],), one=True)
        notify(u["id"], "Monthly medicines started", f"{shop['name'] if shop else 'The shop'} will send the same "
                                                     f"medicines around {nxt}. You can stop it any time.", "#/p/meds")
    return {"ok": True, "sub_next": nxt if on else ""}


def run_subscriptions():
    """Three days before the next monthly date, place the same order with the same shop. The shop confirms the
    price and stock; the order then goes out without waiting for the patient (cash on delivery until a payment
    gateway with auto-debit is connected)."""
    soon = (today_ist() + timedelta(days=3)).isoformat()
    for mo in q("SELECT * FROM med_orders WHERE sub_active=1 AND sub_next!='' AND sub_next<=?", (soon,)):
        nxt = (datetime.fromisoformat(mo["sub_next"]).date() + timedelta(days=30)).isoformat()
        r = q("SELECT MAX(id) AS n FROM med_orders", one=True)
        code = f"RX-{50001 + (r['n'] or 0)}"
        oid = x("INSERT INTO med_orders(code,user_id,member_id,patient_name,address_id,addr,sector,lat,lng,zone_id,"
                "phone,dist_id,rx,request,items,status,created,updated,reorder_of,sub_active) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
                (code, mo["user_id"], mo["member_id"], mo["patient_name"], mo["address_id"], mo["addr"], mo["sector"],
                 mo["lat"], mo["lng"], mo["zone_id"], mo["phone"], mo["dist_id"], mo["rx"],
                 f"Monthly order (same as {mo['code']}) [auto]", mo["items"], "RX_REVIEW", now(), now(), mo["id"]))
        update("med_orders", mo["id"], sub_active=0, sub_next="")
        update("med_orders", oid, sub_active=1, sub_next=nxt)   # the plan moves to the newest order
        notify_role("distributor", "Monthly medicine order", f"{code} · {mo['patient_name']}: same medicines as "
                                                             f"{mo['code']}. Confirm the price and stock.",
                    "#/dist/meds", dist_id=mo["dist_id"], email=True)
        notify(mo["user_id"], "Monthly medicines ordered", f"{code}: the shop is confirming your monthly medicines.",
               "#/p/meds")


def auto_approve_if_monthly(oid):
    """Called after a shop quotes: monthly orders go out at once, paid in cash on delivery."""
    mo = q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True)
    if not mo or not mo.get("reorder_of") or "[auto]" not in (mo.get("request") or ""):
        return
    update("med_orders", oid, pay_method="cod", pay_status="cod", approved_at=now(), updated=now())
    from .r_meds import _confirm
    _confirm(q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True))


# ================================================================== medicine chat and photo bill
def _med_access(u, oid):
    mo = q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True)
    if not mo:
        raise HTTPException(404, "Order not found")
    if u["role"] == "patient" and mo["user_id"] == u["id"]:
        return mo, "patient"
    if u["role"] == "distributor" and mo["dist_id"] == u.get("dist_id"):
        return mo, "shop"
    if u["role"] == "admin":
        return mo, "admin"
    raise HTTPException(404, "Order not found")


@router.get("/api/meds/{oid}/msgs")
def med_msgs(oid: int, u=Depends(auth)):
    mo, who = _med_access(u, oid)
    rows = q("SELECT * FROM med_msgs WHERE order_id=? ORDER BY id", (oid,))
    for r in rows:
        r["photo_url"] = file_url(r["photo"]) if r["photo"] else None
    return rows


@router.post("/api/meds/{oid}/msgs")
async def post_med_msg(oid: int, req: Request, u=Depends(auth)):
    mo, who = _med_access(u, oid)
    text = ((await req.json()).get("text") or "").strip()[:500]
    if not text:
        raise HTTPException(400, "Write a message")
    x("INSERT INTO med_msgs(order_id,ts,sender,name,text) VALUES(?,?,?,?,?)", (oid, now(), who, u["name"], text))
    if who == "patient":
        notify_role("distributor", f"Message on {mo['code']}", text[:120], "#/dist/meds", dist_id=mo["dist_id"])
    else:
        notify(mo["user_id"], f"Message from the shop · {mo['code']}", text[:120], "#/p/meds")
    return {"ok": True}


@router.post("/api/meds/{oid}/photo")
async def med_photo(oid: int, file: UploadFile = File(...), u=Depends(auth)):
    mo, who = _med_access(u, oid)
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(400, "The photo must be under 8 MB")
    ext = ((file.filename or "x.jpg").rsplit(".", 1)[-1] or "jpg").lower()[:4]
    if ext not in ("jpg", "jpeg", "png", "webp", "heic", "pdf"):
        raise HTTPException(400, "Send a photo or a PDF")
    name = f"mmsg_{secrets.token_hex(10)}.{ext}"
    (C.UPLOADS / name).write_bytes(data)
    label = "Bill / list photo" if who == "shop" else "Photo"
    x("INSERT INTO med_msgs(order_id,ts,sender,name,text,photo) VALUES(?,?,?,?,?,?)",
      (oid, now(), who, u["name"], label, name))
    if who == "shop":
        update("med_orders", oid, bill_photo=name)
        notify(mo["user_id"], f"The shop sent a photo · {mo['code']}", "Open the order to see it.", "#/p/meds")
    else:
        notify_role("distributor", f"Photo on {mo['code']}", "The patient sent a photo", "#/dist/meds",
                    dist_id=mo["dist_id"])
    return {"ok": True}


# ================================================================== shops order in bulk from distributors
def _dist_user(u):
    need(u, "distributor")
    d = q("SELECT * FROM distributors WHERE id=?", (u["dist_id"],), one=True)
    if not d or not d["active"]:
        raise HTTPException(403, "This account is not active")
    return d


@router.get("/api/b2b/catalog")
def b2b_catalog(s: str = "", u=Depends(auth)):
    shop = _dist_user(u)
    if not shop["retail"]:
        raise HTTPException(400, "Bulk ordering is for medicine shops")
    term = f"%{s.strip()[:40]}%"
    rows = q("SELECT p.*, d.name AS dist_name, d.sector AS dist_sector, d.lat AS dlat, d.lng AS dlng "
             "FROM products p JOIN distributors d ON d.id=p.dist_id WHERE p.active=1 AND d.active=1 AND d.retail=0 "
             "AND (d.valid_until IS NULL OR d.valid_until>?) AND p.name LIKE ? ORDER BY p.name, COALESCE(NULLIF(p.rate,0), p.mrp) LIMIT 200",
             (now(), term))
    for r in rows:
        r["price"] = r["rate"] or r["mrp"]
        r["km"] = round(geo.hav(shop["lat"], shop["lng"], r.pop("dlat"), r.pop("dlng")), 1)
    best = {}
    for r in rows:
        k = r["name"].lower()
        if k not in best or r["price"] < best[k]:
            best[k] = r["price"]
    for r in rows:
        r["cheapest"] = r["price"] == best[r["name"].lower()]
    return rows


@router.post("/api/b2b/orders")
async def b2b_new(req: Request, u=Depends(auth)):
    shop = _dist_user(u)
    if not shop["retail"]:
        raise HTTPException(400, "Bulk ordering is for medicine shops")
    b = await req.json()
    dist = q("SELECT * FROM distributors WHERE id=? AND retail=0 AND active=1", (b.get("dist_id"),), one=True)
    if not dist:
        raise HTTPException(400, "Choose a distributor")
    items = []
    for it in b.get("items") or []:
        p = q("SELECT * FROM products WHERE id=? AND dist_id=? AND active=1", (it.get("product_id"), dist["id"]), one=True)
        qty = num(it.get("qty"))
        if p and qty > 0:
            if qty > (p["stock"] or 0):
                raise HTTPException(400, f"{p['name']}: {dist['name']} has {max(0, p['stock'] or 0)} in stock. "
                                         f"Order that many or fewer.")
            items.append({"product_id": p["id"], "name": p["name"], "pack": p["pack"], "qty": qty,
                          "rate": p["rate"] or p["mrp"], "cold": p["cold_chain"]})
    if not items:
        raise HTTPException(400, "Add at least one product with a quantity")
    total = int(round(sum(i["qty"] * i["rate"] for i in items)))
    r = q("SELECT MAX(id) AS n FROM b2b_orders", one=True)
    code = f"PO-{30001 + (r['n'] or 0)}"
    oid = x("INSERT INTO b2b_orders(code,shop_id,dist_id,items,total,status,note,pay_method,created,updated) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)", (code, shop["id"], dist["id"], json.dumps(items), total, "REQUESTED",
                                             (b.get("note") or "")[:300], "cod" if b.get("pay_method") != "credit"
                                             else "credit", now(), now()))
    notify_role("distributor", "New bulk order", f"{code} from {shop['name']}: {len(items)} item(s), {rupee(total)}",
                "#/dist/b2b", dist_id=dist["id"], email=True)
    return q("SELECT * FROM b2b_orders WHERE id=?", (oid,), one=True)


def _b2b_view(o, shop_view=False):
    o = dict(o)
    o["items"] = jl(o["items"])
    o["shop"] = q("SELECT id, name, sector, phone FROM distributors WHERE id=?", (o["shop_id"],), one=True)
    o["dist"] = q("SELECT id, name, sector, phone FROM distributors WHERE id=?", (o["dist_id"],), one=True)
    if o.get("booking_id"):
        bk = get_b(o["booking_id"])
        o["delivery"] = {"code": bk["code"], "status": bk["status"], "track": track_url(bk)} if bk else None
        # the shop receiving the goods tells this OTP to the rider at the counter
        if bk and shop_view and bk["status"] not in ("DELIVERED", "CANCELLED", "RETURNED", "RETURNING"):
            o["delivery"]["otp"] = bk["pod_otp"]
    return o


@router.get("/api/b2b/orders")
def b2b_list(u=Depends(auth)):
    d = _dist_user(u)
    col = "shop_id" if d["retail"] else "dist_id"
    return [_b2b_view(o, bool(d["retail"])) for o in
            q(f"SELECT * FROM b2b_orders WHERE {col}=? ORDER BY id DESC LIMIT 80", (d["id"],))]


@router.post("/api/b2b/orders/{oid}/{action}")
async def b2b_act(oid: int, action: str, req: Request, u=Depends(auth)):
    d = _dist_user(u)
    o = q("SELECT * FROM b2b_orders WHERE id=?", (oid,), one=True)
    if not o:
        raise HTTPException(404, "Order not found")
    try:
        b = await req.json()
    except Exception:
        b = {}
    if action == "cancel":
        if o["shop_id"] != d["id"] or o["status"] != "REQUESTED":
            raise HTTPException(400, "This order can no longer be cancelled")
        update("b2b_orders", oid, status="CANCELLED", updated=now())
        notify_role("distributor", "Bulk order cancelled", f"{o['code']} was cancelled by {d['name']}", "#/dist/b2b",
                    dist_id=o["dist_id"])
        return {"ok": True}
    if o["dist_id"] != d["id"]:
        raise HTTPException(404, "Order not found")
    if o["status"] != "REQUESTED":
        raise HTTPException(400, "This order is already answered")
    shop = q("SELECT * FROM distributors WHERE id=?", (o["shop_id"],), one=True)
    if action == "reject":
        reason = (b.get("reason") or "Out of stock").strip()[:200]
        update("b2b_orders", oid, status="REJECTED", reply=reason, updated=now())
        notify_role("distributor", "Bulk order declined", f"{o['code']} from {d['name']}: {reason}", "#/dist/b2b",
                    dist_id=shop["id"])
        return {"ok": True}
    if action != "accept":
        raise HTTPException(400, "Unknown action")
    items = jl(o["items"])
    for i in items:     # accept only what is really on the shelf
        p = q("SELECT name, stock FROM products WHERE id=? AND dist_id=?", (i["product_id"], d["id"]), one=True)
        if not p or (p["stock"] or 0) < i["qty"]:
            raise HTTPException(400, f"Not enough stock for {i['name']}: {i['qty']} ordered, "
                                     f"{max(0, (p or {}).get('stock') or 0)} in stock. Update your stock in "
                                     f"Products, or decline this order.")
    rc = q("SELECT * FROM recipients WHERE dist_id=? AND name=? AND active=1", (d["id"], shop["name"]), one=True)
    if not rc:
        z = q("SELECT id FROM zones WHERE q=? AND r=?", geo.point_to_hex(shop["lat"], shop["lng"]), one=True)
        rid = x("INSERT INTO recipients(dist_id,name,kind,contact,phone,address,sector,lat,lng,zone_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?)", (d["id"], shop["name"], "Pharmacy", "", shop["phone"], shop["address"],
                                                shop["sector"], shop["lat"], shop["lng"], z["id"] if z else None))
        rc = q("SELECT * FROM recipients WHERE id=?", (rid,), one=True)
    from .r_dist import _create
    bk = _create(d, {"recipient_id": rc["id"], "items": [{"name": i["name"], "qty": i["qty"]} for i in items],
                     "invoice_no": o["code"], "invoice_value": o["total"],
                     "cod_amount": o["total"] if o["pay_method"] == "cod" else 0, "within_min": 240,
                     "notes": f"Bulk order {o['code']} for {shop['name']}"})
    for i in items:     # stock goes down only once the delivery exists
        x("UPDATE products SET stock=MAX(0,stock-?) WHERE id=? AND dist_id=?", (i["qty"], i["product_id"], d["id"]))
    update("b2b_orders", oid, status="DISPATCHED", reply=(b.get("note") or "")[:200], booking_id=bk["id"], updated=now())
    notify_role("distributor", "Bulk order on the way", f"{o['code']} from {d['name']} is dispatched ({bk['code']}). "
                                                        f"OTP for the rider: {bk['pod_otp']}", "#/dist/b2b",
                dist_id=shop["id"])
    return {"ok": True, "delivery": bk["code"]}


# ================================================================== clinic portal
def clinic_of(u=Depends(auth)):
    need(u, "clinic")
    c = q("SELECT * FROM clinics WHERE id=?", (u.get("clinic_id"),), one=True)
    if not c or not c["active"]:
        raise HTTPException(403, "This clinic account is not active")
    return u, c


def clinic_labs(c):
    labs = open_labs()
    if c.get("chain"):
        labs = [l for l in labs if (l.get("chain") or "").lower() == c["chain"].lower()]
    elif c.get("added_by_lab"):      # a lab's own clinic sends only to that lab
        labs = [l for l in labs if l["id"] == c["added_by_lab"]]
    out = []
    for l in labs:
        rating, n = lab_rating(l["id"])
        out.append({"id": l["id"], "name": l["name"], "sector": l["sector"], "chain": l.get("chain") or "",
                    "km": round(geo.hav(c["lat"], c["lng"], l["lat"], l["lng"]), 1), "rating": rating,
                    "main": l.get("main") or 0})
    out.sort(key=lambda l: (l["id"] != c.get("default_lab_id"), l["km"]))
    return out


@router.get("/api/clinic/home")
def clinic_home(uc=Depends(clinic_of)):
    u, c = uc
    rows = q("SELECT * FROM bookings WHERE type='transport' AND clinic_id=? ORDER BY id DESC LIMIT 60", (c["id"],))
    views = []
    for r in rows:
        v = booking_view(r, "lab", light=True)
        lab = q("SELECT name FROM labs WHERE id=?", (r["lab_id"],), one=True)
        v["lab_name"] = lab["name"] if lab else ""
        views.append(v)
    t0 = now() - 30 * 86400
    month = q("SELECT COUNT(*) AS n, COALESCE(SUM(boxes),0) AS boxes FROM bookings WHERE type='transport' AND "
              "clinic_id=? AND created>=?", (c["id"], t0), one=True)
    return {"user": u, "clinic": c, "labs": clinic_labs(c), "pickups": views, "month": month,
            "plan": sub_state("clinic", c), "loc_set": bool(c.get("loc_set")),
            "loc_path": loc_link("c", c).split("://", 1)[-1].split("/", 1)[-1] if not c.get("loc_set") else ""}


@router.post("/api/clinic/default-lab")
async def clinic_default(req: Request, uc=Depends(clinic_of)):
    u, c = uc
    lid = num((await req.json()).get("lab_id"))
    if lid not in [l["id"] for l in clinic_labs(c)]:
        raise HTTPException(400, "This lab is not open to your clinic")
    x("UPDATE clinics SET default_lab_id=? WHERE id=?", (lid, c["id"]))
    return {"ok": True}


@router.post("/api/clinic/pickups")
async def clinic_pickup(req: Request, uc=Depends(clinic_of)):
    """The clinic has drawn samples and asks for a rider to take them to the lab it chooses."""
    u, c = uc
    b = await req.json()
    lid = num(b.get("lab_id")) or num(c.get("default_lab_id"))
    allowed = {l["id"]: l for l in clinic_labs(c)}
    if lid not in allowed:
        raise HTTPException(400, "Choose one of the labs open to your clinic")
    lab = q("SELECT * FROM labs WHERE id=?", (lid,), one=True)
    boxes = num(b.get("boxes"), 1, 1, 40)
    samples = num(b.get("samples"), boxes, 1, 500)
    deadline = num(b.get("deadline_min"), 120, 30, 600)
    from .dispatch import dispatch
    z = q("SELECT id FROM zones WHERE q=? AND r=?", geo.point_to_hex(c["lat"], c["lng"]), one=True)
    rec = dict(code=next_code(), type="transport", vehicle="Bike", patient_name=f"{c['name']} ({samples} samples)",
               lab_id=lid, tests="[]", amount=0, addr=f"{c['name']}, {c['sector']}", sector=c["sector"],
               zone_id=z["id"] if z else None, lat=c["lat"], lng=c["lng"], pickup_name=c["name"], boxes=boxes,
               tubes=samples, samples=samples, slot_date=today_ist().isoformat(), slot="ASAP", status="BOOKED",
               pay_method="lab_billing", pay_status="billed", handover_otp=code4(), created=now(), updated=now(),
               track_token=token(), sla_deadline=now() + deadline * 60, clinic_id=c["id"], cold_chain=1,
               notes=(b.get("notes") or "")[:200], drop_name=lab["name"], drop_addr=lab["address"],
               drop_lat=lab["lat"], drop_lng=lab["lng"])
    bid = x(f"INSERT INTO bookings({','.join(rec.keys())}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))
    event(bid, "clinic", f"{c['name']} asked for a rider: {samples} sample(s) in {boxes} box(es) to {lab['name']}")
    notify_role("lab", "Samples coming from a clinic", f"{rec['code']}: {samples} sample(s) from {c['name']}",
                "#/lab", lab_id=lid)
    dispatch({"id": bid})
    v = booking_view(get_b(bid), "lab")
    v["lab_name"] = lab["name"]
    return v


@router.post("/api/clinic/pickups/{bid}/cancel")
def clinic_cancel(bid: int, uc=Depends(clinic_of)):
    u, c = uc
    b = get_b(bid)
    if not b or b.get("clinic_id") != c["id"]:
        raise HTTPException(404, "Pickup not found")
    if b["status"] not in ("BOOKED", "OFFERED", "ASSIGNED", "CONFIRMED"):
        raise HTTPException(400, "The rider has already set out; call support to change it")
    upd(bid, status="CANCELLED", offer_rider_id=None, cancel_reason="Cancelled by the clinic")
    event(bid, "clinic", "Pickup cancelled by the clinic")
    if b.get("rider_id"):
        notify_rider(b["rider_id"], "Pickup cancelled", f"{b['code']} was cancelled by {c['name']}")
    return {"ok": True}


# ================================================================== lab drop rounds and handover
def rounds():
    out = []
    for t in (setting_raw("drop_rounds") or "").split(","):
        t = t.strip()
        try:
            h, m = (int(v) for v in t.split(":"))
            out.append((h, m))
        except ValueError:
            continue
    return sorted(out) or [(h, 0) for h in range(8, 23, 2)]


def next_round(ts):
    """The first drop round at least 15 minutes after `ts` (IST), as a timestamp."""
    t = datetime.fromtimestamp(ts + 15 * 60, IST)
    for day in range(0, 3):
        d = (t + timedelta(days=day)).date()
        for h, m in rounds():
            cand = datetime(d.year, d.month, d.day, h, m, tzinfo=IST)
            if cand >= t:
                return cand.timestamp()
    return ts + 2 * 3600


def set_drop(b):
    if b and b.get("type") == "home" and not b.get("drop_by"):
        db = next_round(b.get("collected_at") or now())
        upd(b["id"], drop_by=db)
        event(b["id"], "system", f"Lab drop round: {fmt_ts(db, '%I:%M %p')}")


def overdue_drops():
    for b in q("SELECT * FROM bookings WHERE type='home' AND status IN ('COLLECTED','TO_LAB') AND drop_by IS NOT NULL "
               "AND drop_by<?", (now() - 10 * 60,)):
        key = f"drop:{b['id']}"
        if q("SELECT key FROM reminders_sent WHERE key=?", (key,), one=True):
            continue
        x("INSERT INTO reminders_sent VALUES(?,?)", (key, now()))
        x("INSERT INTO alerts(ts,kind,text,booking_id,rider_id) VALUES(?,?,?,?,?)",
          (now(), "drop", f"{b['code']}: missed the {fmt_ts(b['drop_by'], '%I:%M %p')} lab drop round", b["id"],
           b["rider_id"]))


HANDOVER_MINUTES = 30      # a handover that the other rider has not confirmed lapses after this long


def _handover(b):
    """The handover waiting on this sample, or None (lapsed ones count as none)."""
    h = flags(b).get("handover")
    if not h or b["rider_id"] != h.get("from") or now() - (h.get("ts") or 0) > HANDOVER_MINUTES * 60:
        return None
    return h


def _held(rider_id):
    """Sample boxes a rider is carrying to a lab: home collections and clinic pickups."""
    return q("SELECT * FROM bookings WHERE rider_id=? AND type IN ('home','transport') AND status IN "
             "('COLLECTED','TO_LAB') ORDER BY COALESCE(drop_by, sla_deadline)", (rider_id,))


def _incoming(rider_id):
    """Handovers other riders have started for this rider: [{from_id, from_name, lab, samples}]."""
    out = {}
    for b in q("SELECT * FROM bookings WHERE status IN ('COLLECTED','TO_LAB') AND flags LIKE '%\"handover\"%'"):
        h = _handover(b)
        if not h or h.get("to") != rider_id:
            continue
        lab = q("SELECT name FROM labs WHERE id=?", (b["lab_id"],), one=True)
        g = out.setdefault((h["from"], h["code"]), {"from_id": h["from"], "from_name": h["from_name"], "ts": h["ts"],
                                                    "labs": [], "samples": []})
        if lab and lab["name"] not in g["labs"]:
            g["labs"].append(lab["name"])
        g["samples"].append({"id": b["id"], "code": b["code"], "box": b["box_id"],
                             "count": b["tubes"], "unit": "tubes" if b["type"] == "home" else "boxes"})
    return sorted(out.values(), key=lambda g: g["ts"])


@router.get("/api/rider/bag")
def rider_bag(u=Depends(auth)):
    need(u, "rider")
    labs = {}
    for b in _held(u["rider_id"]):
        if b["type"] == "home" and not b.get("drop_by"):
            set_drop(b)
            b = get_b(b["id"])
        by = b.get("drop_by") or b.get("sla_deadline") or now() + 2 * 3600
        lab = q("SELECT id, name, sector FROM labs WHERE id=?", (b["lab_id"],), one=True) or {"id": 0, "name": "Lab"}
        h = _handover(b)
        g = labs.setdefault(lab["id"], {"lab": lab, "samples": [], "drop_by": by})
        g["samples"].append({"id": b["id"], "code": b["code"], "box": b["box_id"], "patient": b["patient_name"],
                             "drop_by": by, "kind": b["type"],
                             "handover": {"to_name": h["to_name"], "code": h["code"]} if h else None})
        g["drop_by"] = min(g["drop_by"], by)
    # only riders who are on duty now can take a box: nobody finds samples in their bag after going home
    peers = q("SELECT r.id, r.name, r.status, r.lat, r.lng FROM riders r WHERE r.active=1 AND r.kyc_status='approved' "
              "AND r.status IN ('available','busy') AND r.id!=?", (u["rider_id"],))
    me = q("SELECT lat, lng FROM riders WHERE id=?", (u["rider_id"],), one=True)
    for p in peers:
        p["km"] = round(geo.hav(me["lat"], me["lng"], p.pop("lat"), p.pop("lng")), 1) if me and me["lat"] else None
        p["status"] = "free" if p["status"] == "available" else "on a job"
    peers.sort(key=lambda p: p["km"] if p["km"] is not None else 99)
    return {"groups": sorted(labs.values(), key=lambda g: g["drop_by"]),
            "rounds": [f"{h:02d}:{m:02d}" for h, m in rounds()], "peers": peers[:8],
            "incoming": _incoming(u["rider_id"])}


def _rider_row(u):
    need(u, "rider")
    me = q("SELECT * FROM riders WHERE id=? AND active=1", (u["rider_id"],), one=True)
    if not me:
        raise HTTPException(403, "This rider account is not active")
    return me


@router.post("/api/rider/handover")
async def rider_handover(req: Request, u=Depends(auth)):
    """Step 1 of 2. The rider holding the boxes chooses who takes them and gets a 4-digit code to show. The boxes
    stay in his name until the other rider enters that code (step 2), so every box always has one named holder."""
    me = _rider_row(u)
    b = await req.json()
    to = q("SELECT * FROM riders WHERE id=? AND active=1 AND kyc_status='approved'", (num(b.get("rider_id")),), one=True)
    if not to or to["id"] == me["id"]:
        raise HTTPException(400, "Choose another rider")
    if to["status"] not in ("available", "busy"):
        raise HTTPException(400, f"{to['name']} is not on duty now. Choose a rider who is on duty.")
    ids = {num(i) for i in b.get("booking_ids") or []}
    rows = [r for r in _held(me["id"]) if r["id"] in ids]
    if not rows:
        raise HTTPException(400, "Choose the samples to hand over")
    code = code4()
    for r in rows:
        f = flags(r)
        f["handover"] = {"from": me["id"], "from_name": me["name"], "to": to["id"], "to_name": to["name"],
                         "code": code, "ts": now(), "tries": 0}
        set_flags(r["id"], f)
        event(r["id"], "rider", f"{me['name']} is handing box {r['box_id'] or ''} to {to['name']}; "
                                f"waiting for {to['name']} to confirm with the code")
    notify_rider(to["id"], "Samples for you", f"{me['name']} wants to hand you {len(rows)} sample box(es). Meet, check "
                                             f"the boxes, then enter the code on {_first(me['name'])}'s screen.", "#/r")
    return {"ok": True, "count": len(rows), "code": code, "to_name": to["name"]}


@router.post("/api/rider/handover/cancel")
async def rider_handover_cancel(req: Request, u=Depends(auth)):
    """The rider who started a handover takes it back (wrong rider chosen, or they never met)."""
    me = _rider_row(u)
    b = await req.json()
    ids = {num(i) for i in b.get("booking_ids") or []}
    told, n = set(), 0
    for r in _held(me["id"]):
        h = flags(r).get("handover")
        if not h or (ids and r["id"] not in ids):
            continue
        f = flags(r)
        f.pop("handover", None)
        set_flags(r["id"], f)
        event(r["id"], "rider", f"{me['name']} cancelled the handover to {h.get('to_name', 'the other rider')}")
        told.add(h.get("to"))
        n += 1
    for rid in told:
        if rid:
            notify_rider(rid, "Handover cancelled", f"{me['name']} is keeping the samples.", "#/r")
    return {"ok": True, "count": n}


def _pending_from(me, from_id):
    return [(r, h) for r, h in ((r, _handover(r)) for r in _held(from_id)) if h and h.get("to") == me["id"]]


@router.post("/api/rider/handover/accept")
async def rider_handover_accept(req: Request, u=Depends(auth)):
    """Step 2 of 2. The receiving rider has the boxes in his hand and enters the code the first rider shows. Only now
    do the boxes move to his name."""
    me = _rider_row(u)
    b = await req.json()
    pend = _pending_from(me, num(b.get("from_id")))
    if not pend:
        raise HTTPException(400, "Nothing is waiting from this rider. Ask them to start the handover again.")
    if me["status"] not in ("available", "busy"):
        raise HTTPException(400, "Go on duty to take the samples")
    code = str(b.get("code", "")).strip()
    match = [(r, h) for r, h in pend if h["code"] == code]
    if not match:
        for r, h in pend:           # five wrong codes end the handover; the first rider starts it again
            f = flags(r)
            f["handover"]["tries"] = (h.get("tries") or 0) + 1
            if f["handover"]["tries"] >= 5:
                f.pop("handover")
                event(r["id"], "rider", f"Handover to {me['name']} stopped after 5 wrong codes")
            set_flags(r["id"], f)
        raise HTTPException(400, f"Code does not match. Ask {_first(pend[0][1]['from_name'])} for the code on their "
                                 f"screen.")
    from .dispatch import transfer_custody
    giver = match[0][1]
    for r, h in match:
        transfer_custody(r, me, "rider", f"{h['from_name']} handed box {r['box_id'] or ''} to {me['name']}; "
                                         f"{me['name']} confirmed with the code")
    notify_rider(giver["from"], "Handover confirmed", f"{me['name']} now holds {len(match)} sample box(es). They are "
                                                      f"off your list; your visit is still paid to you.", "#/r")
    return {"ok": True, "count": len(match)}


@router.post("/api/rider/handover/decline")
async def rider_handover_decline(req: Request, u=Depends(auth)):
    me = _rider_row(u)
    b = await req.json()
    pend = _pending_from(me, num(b.get("from_id")))
    for r, h in pend:
        f = flags(r)
        f.pop("handover", None)
        set_flags(r["id"], f)
        event(r["id"], "rider", f"{me['name']} did not take the box from {h['from_name']}")
    if pend:
        notify_rider(pend[0][1]["from"], "Handover not accepted", f"{me['name']} cannot take the samples. They are "
                                                                 f"still with you: choose another rider or drop them "
                                                                 f"yourself.", "#/r")
    return {"ok": True, "count": len(pend)}


# ================================================================== reports and bills to WhatsApp and email
def bill_url(b):
    return f"/receipt/{b['code']}?k={b['track_token']}" if b.get("track_token") else None


def share_report(b):
    """Report ready: the account holder already has the app notice and email; add WhatsApp for them, and send the
    report and bill to the family member's own WhatsApp and email when they are on file."""
    rep, bill = abs_url(report_url(b) or ""), abs_url(bill_url(b) or "")
    first = _first(b["patient_name"])
    if b.get("contact_main"):
        I.send_whatsapp(b["contact_main"], "report_ready", [first, b["code"], rep, bill])
    m = q("SELECT * FROM members WHERE id=?", (b.get("member_id"),), one=True) if b.get("member_id") else None
    if not m or m["relation"] == "Self" or not m.get("send_reports"):
        return
    if m.get("phone") and m["phone"] != b.get("contact_main"):
        I.send_whatsapp(m["phone"], "report_ready", [first, b["code"], rep, bill])
    if m.get("email"):
        E = mailer
        E.send(m["email"], f"Your report · {b['code']}", f"{first}, your report is ready",
               E.para(f"Your lab report for {E.esc(b['code'])} is ready. The bill is attached as a link.")
               + E.button("Open the report", rep) + E.para(f"<a href='{E.esc(bill)}'>Bill / receipt</a>", muted=True),
               "report_member")


# ================================================================== admin analytics
def _month_bounds(n=6):
    t = datetime.now(IST).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    out = []
    for _ in range(n):
        start = t
        nxt = (t + timedelta(days=32)).replace(day=1)
        out.append((start.strftime("%b %Y"), start.timestamp(), nxt.timestamp()))
        t = (t - timedelta(days=1)).replace(day=1)
    return list(reversed(out))


@router.get("/api/admin/lab-stats")
def lab_stats(u=Depends(staff_admin)):
    months = _month_bounds(6)
    out = []
    for l in q("SELECT id, name, chain, sector FROM labs ORDER BY id"):
        series = []
        for label, a, z in months:
            home = q("SELECT COUNT(*) AS n, COUNT(DISTINCT user_id) AS p FROM bookings WHERE lab_id=? AND type='home' "
                     "AND collected_at>=? AND collected_at<?", (l["id"], a, z), one=True)
            pick = q("SELECT COUNT(*) AS n, COALESCE(SUM(COALESCE(samples,tubes,boxes)),0) AS s, COUNT(DISTINCT "
                     "COALESCE(clinic_id, pickup_name)) AS c FROM bookings WHERE lab_id=? AND type='transport' AND "
                     "status NOT IN ('CANCELLED') AND created>=? AND created<?", (l["id"], a, z), one=True)
            series.append({"month": label, "home": home["n"], "patients": home["p"], "pickups": pick["n"],
                           "clinic_samples": pick["s"], "clinics": pick["c"], "samples": home["n"] + pick["s"]})
        cur, prev = series[-1]["samples"], series[-2]["samples"]
        rating, n = lab_rating(l["id"])
        out.append({**l, "series": series, "this_month": cur, "last_month": prev,
                    "growth": round((cur - prev) * 100 / prev) if prev else None, "rating": rating, "ratings": n})
    return {"months": [m[0] for m in months], "labs": out}


@router.get("/api/admin/rider-km")
def rider_km(days: int = 30, u=Depends(staff_admin)):
    t0 = now() - max(1, min(366, days)) * 86400
    rows = q("SELECT r.id, r.name, r.territory_id, "
             "COALESCE(SUM(CASE WHEN b.type='home' THEN b.rider_km END),0) AS patient_km, "
             "COALESCE(SUM(CASE WHEN b.type='transport' THEN b.rider_km END),0) AS clinic_km, "
             "COALESCE(SUM(CASE WHEN b.type='delivery' AND b.subtype='patient' THEN b.rider_km END),0) AS med_km, "
             "COALESCE(SUM(CASE WHEN b.type='delivery' AND b.subtype!='patient' THEN b.rider_km END),0) AS dist_km, "
             "COUNT(b.id) AS jobs FROM riders r LEFT JOIN bookings b ON b.rider_id=r.id AND b.delivered_at>=? "
             "GROUP BY r.id ORDER BY r.id", (t0,))
    for r in rows:
        for k in ("patient_km", "clinic_km", "med_km", "dist_km"):
            r[k] = round(r[k], 1)
        r["total_km"] = round(r["patient_km"] + r["clinic_km"] + r["med_km"] + r["dist_km"], 1)
    return {"days": days, "riders": rows}


# ================================================================== staff HR
PF_CAP = 15000          # PF wage ceiling (₹ a month)
ESI_LIMIT = 21000       # ESI applies to gross pay up to this


def staff_view(s):
    s = dict(s)
    yr = str(today_ist().year)
    used = q("SELECT COALESCE(SUM(days),0) AS d FROM staff_leaves WHERE staff_id=? AND status='approved' AND "
             "kind!='unpaid' AND substr(start,1,4)=?", (s["id"], yr), one=True)["d"]
    s["leaves_used"] = used
    s["leaves_left"] = max(0, (s["leaves_year"] or 0) - used)
    s["login"] = bool(q("SELECT id FROM users WHERE phone=? AND role IN ('admin','rider')", (s["phone"],), one=True))
    return s


@router.get("/api/admin/hr")
def hr_list(u=Depends(superadmin)):
    staff = [staff_view(s) for s in q("SELECT * FROM staff ORDER BY active DESC, name")]
    month = today_ist().strftime("%Y-%m")
    return {"staff": staff, "month": month,
            "leaves": q("SELECT l.*, s.name FROM staff_leaves l JOIN staff s ON s.id=l.staff_id ORDER BY l.id DESC "
                        "LIMIT 60"),
            "slips": q("SELECT p.*, s.name FROM salary_slips p JOIN staff s ON s.id=p.staff_id ORDER BY p.month DESC, "
                       "s.name LIMIT 120")}


@router.post("/api/admin/hr/staff")
async def hr_save(req: Request, u=Depends(superadmin)):
    b = await req.json()
    name = (b.get("name") or "").strip()[:80]
    phone = digits(b.get("phone"))
    if not name or len(phone) != 10:
        raise HTTPException(400, "Name and a 10-digit mobile number are required")
    try:
        joined = datetime.fromisoformat(str(b.get("joined"))).date().isoformat()
    except ValueError:
        raise HTTPException(400, "Enter the joining date")
    vals = dict(name=name, phone=phone, email=(b.get("email") or "").strip().lower()[:120],
                designation=(b.get("designation") or "").strip()[:60], dept=(b.get("dept") or "").strip()[:40],
                joined=joined, salary=max(0, int(b.get("salary") or 0)),
                basic_pct=max(30, min(100, int(b.get("basic_pct") or 50))), pf=int(bool(b.get("pf"))),
                esi=int(bool(b.get("esi"))), insurance=(b.get("insurance") or "")[:120],
                leaves_year=max(0, min(60, int(b.get("leaves_year") or 18))), address=(b.get("address") or "")[:200],
                bank=(b.get("bank") or "")[:80], pan=(b.get("pan") or "").upper()[:10], uan=(b.get("uan") or "")[:12],
                active=int(bool(b.get("active", 1))), notes=(b.get("notes") or "")[:300])
    if b.get("id"):
        sets = ", ".join(f"{k}=?" for k in vals)
        x(f"UPDATE staff SET {sets} WHERE id=?", (*vals.values(), b["id"]))
        sid = int(b["id"])
    else:
        vals["created"] = now()
        sid = x(f"INSERT INTO staff({','.join(vals)}) VALUES({','.join('?' * len(vals))})", tuple(vals.values()))
    audit(u, "hr_staff", name)
    return {"ok": True, "id": sid}


@router.post("/api/admin/hr/leaves")
async def hr_leave(req: Request, u=Depends(superadmin)):
    b = await req.json()
    s = q("SELECT * FROM staff WHERE id=?", (b.get("staff_id"),), one=True)
    if not s:
        raise HTTPException(400, "Choose the staff member")
    try:
        a = datetime.fromisoformat(str(b.get("start"))).date()
        z = datetime.fromisoformat(str(b.get("end") or b.get("start"))).date()
    except ValueError:
        raise HTTPException(400, "Enter the leave dates")
    if z < a:
        raise HTTPException(400, "The last day must be on or after the first day")
    days = (z - a).days + 1
    if b.get("half"):
        days = 0.5
    kind = b.get("kind") if b.get("kind") in ("casual", "sick", "earned", "unpaid", "weekly_off") else "casual"
    x("INSERT INTO staff_leaves(staff_id,start,end,days,kind,note,status,created) VALUES(?,?,?,?,?,?,?,?)",
      (s["id"], a.isoformat(), z.isoformat(), days, kind, (b.get("note") or "")[:200], "approved", now()))
    return {"ok": True}


def compute_slip(s, month):
    y, m = (int(v) for v in month.split("-"))
    days = ((datetime(y + (m == 12), m % 12 + 1, 1) - datetime(y, m, 1)).days)
    unpaid = q("SELECT COALESCE(SUM(days),0) AS d FROM staff_leaves WHERE staff_id=? AND kind='unpaid' AND "
               "status='approved' AND substr(start,1,7)=?", (s["id"], month), one=True)["d"]
    paid_days = max(0, days - unpaid)
    gross = int(round((s["salary"] or 0) * paid_days / days))
    basic = int(round(gross * (s["basic_pct"] or 50) / 100))
    pf = int(round(min(basic, PF_CAP) * 0.12)) if s["pf"] else 0
    esi_ok = s["esi"] and (s["salary"] or 0) <= ESI_LIMIT
    esi = int(round(gross * 0.0075)) if esi_ok else 0
    return {"days": days, "paid_days": paid_days, "gross": gross, "basic": basic, "pf": pf, "esi": esi, "pt": 0,
            "other": 0, "net": gross - pf - esi, "employer_pf": pf, "employer_esi": int(round(gross * 0.0325)) if esi_ok
            else 0}


@router.post("/api/admin/hr/payroll")
async def hr_payroll(req: Request, u=Depends(superadmin)):
    b = await req.json()
    month = str(b.get("month") or today_ist().strftime("%Y-%m"))[:7]
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        raise HTTPException(400, "Choose the month")
    made = 0
    for s in q("SELECT * FROM staff WHERE active=1"):
        if s["joined"] and s["joined"][:7] > month:
            continue
        ex = q("SELECT * FROM salary_slips WHERE staff_id=? AND month=?", (s["id"], month), one=True)
        if ex and ex["status"] == "paid":
            continue
        c = compute_slip(s, month)
        x("INSERT OR REPLACE INTO salary_slips(id,staff_id,month,days,paid_days,gross,basic,pf,esi,pt,other,net,"
          "employer_pf,employer_esi,status,created) VALUES((SELECT id FROM salary_slips WHERE staff_id=? AND month=?),"
          "?,?,?,?,?,?,?,?,?,?,?,?,?,'draft',?)",
          (s["id"], month, s["id"], month, c["days"], c["paid_days"], c["gross"], c["basic"], c["pf"], c["esi"],
           c["pt"], c["other"], c["net"], c["employer_pf"], c["employer_esi"], now()))
        made += 1
    audit(u, "hr_payroll", f"{month}: {made} slip(s)")
    return {"ok": True, "slips": made}


@router.post("/api/admin/hr/slips/{sid}/paid")
def hr_paid(sid: int, u=Depends(superadmin)):
    x("UPDATE salary_slips SET status='paid', paid_at=? WHERE id=?", (now(), sid))
    return {"ok": True}


def _hr_key(kind, id_):
    from .common import sign
    return sign(f"hr:{kind}:{id_}")


@router.get("/api/admin/hr/links/{sid}")
def hr_links(sid: int, u=Depends(superadmin)):
    return {"joining": f"/hr/joining/{sid}?k={_hr_key('j', sid)}"}


HR_CSS = ("<style>body{font:15px/1.6 Georgia,serif;color:#10262B;max-width:760px;margin:40px auto;padding:0 28px}"
          "h1{font:700 22px system-ui;margin:0}.muted{color:#5B6F74}table{width:100%;border-collapse:collapse;"
          "margin:14px 0}td,th{padding:7px 4px;border-bottom:1px solid #E1E9EB;text-align:left;font:14px system-ui}"
          ".r{text-align:right}button{margin-top:22px;padding:10px 18px;font:600 14px system-ui}"
          "@media print{button{display:none}}</style>")


@router.get("/hr/joining/{sid}", response_class=HTMLResponse)
def joining_letter(sid: int, k: str = ""):
    if not secrets.compare_digest(k, _hr_key("j", sid)):
        raise HTTPException(403, "This link is not valid")
    s = q("SELECT * FROM staff WHERE id=?", (sid,), one=True)
    if not s:
        raise HTTPException(404, "Not found")
    E = mailer.esc
    B = C.BRAND
    basic = int(round((s["salary"] or 0) * (s["basic_pct"] or 50) / 100))
    benefits = []
    if s["pf"]:
        benefits.append("Provident Fund (PF) as per the EPF Act: 12% of basic pay (up to ₹15,000 a month) from you "
                        "and an equal share from the company")
    if s["esi"] and (s["salary"] or 0) <= ESI_LIMIT:
        benefits.append("Employees' State Insurance (ESI): 0.75% of gross pay from you and 3.25% from the company")
    if s["insurance"]:
        benefits.append(f"Health insurance: {E(s['insurance'])}")
    joined = datetime.fromisoformat(s["joined"]).strftime("%d %B %Y") if s["joined"] else ""
    body = f"""<!doctype html><meta charset="utf-8"><title>Joining letter · {E(s['name'])}</title>{HR_CSS}
<h1>{E(B['company'])}</h1><div class="muted">{E(B['name'])} · {E(B.get('support_phone',''))}</div>
<p style="margin-top:28px">Date: {today_ist().strftime('%d %B %Y')}</p>
<p>To,<br><b>{E(s['name'])}</b><br>{E(s['address'] or '')}</p>
<p><b>Subject: Appointment as {E(s['designation'] or 'team member')}</b></p>
<p>Dear {E(_first(s['name']))},</p>
<p>We are pleased to appoint you as <b>{E(s['designation'] or 'team member')}</b>{(' in the ' + E(s['dept']) +
' team') if s['dept'] else ''} with effect from <b>{joined}</b>.</p>
<table><tr><th>Pay</th><th class="r">Per month</th></tr><tr><td>Gross salary</td><td class="r">{rupee(s['salary'])}</td>
</tr><tr><td>of which basic pay</td><td class="r">{rupee(basic)}</td></tr></table>
<p><b>Leave:</b> {s['leaves_year']} days of paid leave a year, plus weekly offs as per the roster.</p>
{('<p><b>Benefits:</b></p><ul>' + ''.join(f'<li>{b}</li>' for b in benefits) + '</ul>') if benefits else ''}
<p>Your salary is paid by the 7th of each month to your bank account{(' (' + E(s['bank']) + ')') if s['bank'] else ''},
after deductions required by law. Please bring your PAN, Aadhaar, bank details and educational certificates on your
first day.</p>
<p>We look forward to working with you.</p>
<p style="margin-top:40px">For {E(B['company'])}<br><br><br>Authorised signatory</p>
<p class="muted" style="margin-top:30px">I accept this appointment.<br><br>Signature: ____________________ &nbsp; Date: __________</p>
<button onclick="print()">Print or save as PDF</button>"""
    return HTMLResponse(body)


# ================================================================== admin: v5 settings and partner fields
TEXT_SETTINGS = ("wallet_excluded_meds", "drop_rounds")
NUM_SETTINGS = ("welcome_bonus", "referral_reward", "referral_welcome", "wallet_max_pct", "wallet_min_order",
                "wallet_on_meds", "pay_now_off", "door_cancel_fee", "trial_days", "sub_lab", "sub_clinic",
                "sub_distributor", "sub_shop", "sub_6m_off_pct", "location_required", "med_fee_base", "med_fee_per_km",
                "med_fee_min", "med_night_extra", "med_peak_extra", "med_reply_min", "med_max_shops")


@router.get("/api/admin/v5/settings")
def v5_settings(u=Depends(staff_admin)):
    return {**{k: setting(k) for k in NUM_SETTINGS}, **{k: setting_raw(k) for k in TEXT_SETTINGS}}


@router.post("/api/admin/v5/settings")
async def save_v5_settings(req: Request, u=Depends(superadmin)):
    b = await req.json()
    for k in NUM_SETTINGS:
        if k in b:
            try:
                v = float(b[k])
            except (TypeError, ValueError):
                raise HTTPException(400, f"{k} must be a number")
            if v < 0 or (k in ("wallet_max_pct", "sub_6m_off_pct") and v > 100):
                raise HTTPException(400, f"Check {k}")
            set_setting(k, str(v))
    if "drop_rounds" in b:
        parts = [p.strip() for p in str(b["drop_rounds"]).split(",") if p.strip()]
        for p in parts:
            try:
                h, m = (int(v) for v in p.split(":"))
                assert 0 <= h < 24 and 0 <= m < 60
            except Exception:
                raise HTTPException(400, f"{p} is not a time like 12:00")
        set_setting("drop_rounds", ",".join(sorted(parts)))
    if "wallet_excluded_meds" in b:
        set_setting("wallet_excluded_meds", ",".join(w.strip() for w in str(b["wallet_excluded_meds"]).split(",")
                                                     if w.strip())[:1000])
    audit(u, "settings_v5", json.dumps(b)[:300])
    return {"ok": True}


@router.post("/api/admin/v5/lab/{lid}")
async def lab_flags(lid: int, req: Request, u=Depends(superadmin)):
    b = await req.json()
    x("UPDATE labs SET featured=?, chain=?, main=? WHERE id=?",
      (int(bool(b.get("featured"))), (b.get("chain") or "").strip()[:40], int(bool(b.get("main"))), lid))
    return {"ok": True}


@router.post("/api/admin/v5/shop/{did}")
async def shop_flags(did: int, req: Request, u=Depends(superadmin)):
    b = await req.json()
    x("UPDATE distributors SET featured=?, discount_pct=? WHERE id=?",
      (int(bool(b.get("featured"))), max(0.0, min(60.0, float(b.get("discount_pct") or 0))), did))
    return {"ok": True}


@router.post("/api/admin/v5/clinic/{cid}")
async def clinic_flags(cid: int, req: Request, u=Depends(superadmin)):
    b = await req.json()
    c = q("SELECT * FROM clinics WHERE id=?", (cid,), one=True)
    if not c:
        raise HTTPException(404, "Clinic not found")
    lab = int(b.get("default_lab_id") or 0) or None
    x("UPDATE clinics SET chain=?, default_lab_id=?, doctor=?, email=?, address=? WHERE id=?",
      ((b.get("chain") or "").strip()[:40], lab, (b.get("doctor") or "")[:60], (b.get("email") or "").strip()[:120],
       (b.get("address") or "")[:160], cid))
    out = {"ok": True}
    if b.get("login_phone"):
        phone = digits(b["login_phone"])
        if len(phone) != 10:
            raise HTTPException(400, "Enter a 10-digit mobile number for the clinic login")
        ex = q("SELECT * FROM users WHERE phone=?", (phone,), one=True)
        if ex and (ex["role"] != "clinic" or ex.get("clinic_id") != cid):
            raise HTTPException(400, f"{phone} is already used by another account")
        if not ex:
            uid = x("INSERT INTO users(role,name,phone,clinic_id,title,email,created) VALUES('clinic',?,?,?,?,?,?)",
                    (f"{c['name']} · Desk", phone, cid, "Clinic", (b.get("email") or "").strip().lower(), now()))
        else:
            uid = ex["id"]
        out.update(reset_password(uid, u))
    audit(u, "clinic_flags", c["name"])
    return out


@router.post("/api/admin/v5/test/{tid}")
async def test_flags(tid: int, req: Request, u=Depends(superadmin)):
    b = await req.json()
    x("UPDATE tests SET no_wallet=? WHERE id=?", (int(bool(b.get("no_wallet"))), tid))
    t = q("SELECT name FROM tests WHERE id=?", (tid,), one=True)
    if t and b.get("all_labs"):
        x("UPDATE tests SET no_wallet=? WHERE name=?", (int(bool(b.get("no_wallet"))), t["name"]))
    return {"ok": True}


@router.get("/api/admin/v5/partners")
def partner_extras(u=Depends(staff_admin)):
    labs = []
    for l in q("SELECT id, name, featured, chain, main, sector, valid_until FROM labs ORDER BY id"):
        l["rating"], l["ratings"] = lab_rating(l["id"])
        labs.append(l)
    shops_ = []
    for d in q("SELECT id, name, sector, retail, featured, discount_pct, valid_until FROM distributors ORDER BY id"):
        d["rating"], d["ratings"] = shop_rating(d["id"])
        d["users"] = q("SELECT id, name, phone, password_hash!='' AS has_pw FROM users WHERE role='distributor' AND "
                       "dist_id=?", (d["id"],))
        shops_.append(d)
    clinics = []
    for c in q("SELECT * FROM clinics ORDER BY id"):
        c["users"] = q("SELECT id, name, phone, password_hash!='' AS has_pw FROM users WHERE role='clinic' AND "
                       "clinic_id=?", (c["id"],))
        clinics.append(c)
    lab_users = q("SELECT id, name, phone, lab_id, password_hash!='' AS has_pw FROM users WHERE role='lab'")
    return {"labs": labs, "dists": shops_, "clinics": clinics, "lab_users": lab_users,
            "no_wallet_tests": q("SELECT DISTINCT name FROM tests WHERE no_wallet=1 ORDER BY name"),
            "test_names": [r["name"] for r in q("SELECT DISTINCT name FROM tests WHERE active=1 ORDER BY name")]}


@router.post("/api/admin/v5/no-wallet")
async def no_wallet(req: Request, u=Depends(superadmin)):
    names = [str(n) for n in ((await req.json()).get("names") or [])]
    x("UPDATE tests SET no_wallet=0")
    for n in names:
        x("UPDATE tests SET no_wallet=1 WHERE name=?", (n,))
    audit(u, "no_wallet_tests", ", ".join(names)[:300])
    return {"ok": True}


# ================================================================== startup migration and the background tick
def migrate():
    """Runs at every start. Partners without a plan date get the trial (existing ones a full month, so nobody is
    cut off by the upgrade); the client's new wallet numbers are applied once."""
    month = now() + 30 * 86400
    for t in ("labs", "clinics", "distributors"):
        x(f"UPDATE {t} SET valid_until=? WHERE valid_until IS NULL", (month,))
    if setting_raw("v5_settings") != "1":
        set_setting("v5_settings", "1")
        for k in ("referral_reward", "referral_welcome", "wallet_max_pct"):
            from .db import DEFAULT_SETTINGS
            set_setting(k, DEFAULT_SETTINGS[k])


def new_partner_trial(table, rid):
    x(f"UPDATE {table} SET valid_until=? WHERE id=? AND valid_until IS NULL",
      (now() + (setting("trial_days") or 7) * 86400, rid))


_last = {"t": 0}


def tick():
    if now() - _last["t"] < 60:
        return
    _last["t"] = now()
    for fn in (sub_reminders, run_subscriptions, overdue_drops, expire_med_requests):
        try:
            fn()
        except Exception as e:
            print("v5 tick error:", fn.__name__, repr(e))


# ================================================================== locations sent by link; labs add their clinics
import re as _re


def parse_maps_link(text):
    """Coordinates from a pasted Google Maps link or plain 'lat, lng'."""
    t = str(text or "")
    for pat in (r"@(-?\d+\.\d+),(-?\d+\.\d+)", r"[?&](?:q|ll|query|destination)=(-?\d+\.\d+),\s*(-?\d+\.\d+)",
                r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", r"^\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)\s*$"):
        m = _re.search(pat, t)
        if m:
            lat, lng = float(m.group(1)), float(m.group(2))
            if 6 < lat < 38 and 66 < lng < 98:
                return lat, lng
    return None


def loc_link(kind, row):
    tokf = "loc_token"
    tok = row.get(tokf)
    if not tok:
        tok = secrets.token_urlsafe(9)
        x(f"UPDATE {'clinics' if kind == 'c' else 'recipients'} SET loc_token=? WHERE id=?", (tok, row["id"]))
    return abs_url(f"/loc/{kind}{tok}")


def _loc_target(token):
    kind, tok = token[:1], token[1:]
    if kind == "c":
        return "clinics", q("SELECT * FROM clinics WHERE loc_token=?", (tok,), one=True)
    if kind == "r":
        return "recipients", q("SELECT * FROM recipients WHERE loc_token=?", (tok,), one=True)
    return None, None


@router.get("/loc/{token}", response_class=HTMLResponse)
def loc_page(token: str):
    table, row = _loc_target(token)
    if not row:
        raise HTTPException(404, "This link is not valid")
    B = C.BRAND
    E = mailer.esc
    done = bool(row.get("loc_set"))
    return HTMLResponse(f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Share location · {E(B['name'])}</title><style>body{{font:16px/1.5 system-ui;margin:0;background:#F3F6F7;color:#10262B}}
main{{max-width:440px;margin:0 auto;padding:28px 20px}}.card{{background:#fff;border-radius:14px;padding:22px}}
button{{width:100%;padding:15px;border:0;border-radius:12px;background:#0E5E6F;color:#fff;font:600 16px system-ui;margin-top:14px}}
.muted{{color:#5B6F74;font-size:14px}}.ok{{color:#15936B;font-weight:600}}</style><main><div class="card">
<h2 style="margin-top:0">{E(row['name'])}</h2><p>{E(B['name'])} needs the exact location of this {'clinic' if table == 'clinics' else 'address'}
so our riders find it. Tap the button while you are <b>at the {'clinic' if table == 'clinics' else 'place'}</b>.</p>
<button id="go">Share this location</button><p id="st" class="muted">{'Location already saved. Share again to correct it.' if done else ''}</p>
</div><p class="muted">{E(B['company'])} · {E(B.get('support_phone', ''))}</p></main>
<script>document.getElementById('go').onclick=function(){{var st=document.getElementById('st');st.textContent='Finding your location…';
if(!navigator.geolocation){{st.textContent='This phone cannot share a location. Call us instead.';return}}
navigator.geolocation.getCurrentPosition(function(p){{fetch(location.pathname,{{method:'POST',headers:{{'Content-Type':'application/json'}},
body:JSON.stringify({{lat:p.coords.latitude,lng:p.coords.longitude,acc:p.coords.accuracy}})}}).then(function(r){{return r.json()}})
.then(function(d){{st.className=d.ok?'ok':'muted';st.textContent=d.ok?'Saved. Thank you!':(d.error||'Could not save')}})}},
function(){{st.textContent='Location is off. Allow location for this browser and try again.'}},{{enableHighAccuracy:true,timeout:15000}})}}</script>""")


@router.post("/loc/{token}")
async def loc_save(token: str, req: Request):
    table, row = _loc_target(token)
    if not row:
        raise HTTPException(404, "This link is not valid")
    b = await req.json()
    try:
        lat, lng = float(b["lat"]), float(b["lng"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(400, "Location missing")
    from .dispatch import check_serviceable
    sv = check_serviceable(lat, lng)
    x(f"UPDATE {table} SET lat=?, lng=?, sector=?, loc_set=1 WHERE id=?", (lat, lng, sv["sector"], row["id"]))
    if table == "recipients":
        z = q("SELECT id FROM zones WHERE q=? AND r=?", geo.point_to_hex(lat, lng), one=True)
        x("UPDATE recipients SET zone_id=? WHERE id=?", (z["id"] if z else None, row["id"]))
        notify_role("distributor", "Location received", f"{row['name']} shared its location", "#/dist/recipients",
                    dist_id=row["dist_id"])
    else:
        if row.get("added_by_lab"):
            notify_role("lab", "Clinic location received", f"{row['name']} shared its location", "#/lab/clinics",
                        lab_id=row["added_by_lab"])
        notify_role("admin", "Clinic location received", f"{row['name']} ({row['sector'] or sv['sector']})",
                    "#/admin/partners")
    return {"ok": True, "serviceable": sv["ok"]}


def lab_of_user(u):
    need(u, "lab")
    lab = q("SELECT * FROM labs WHERE id=?", (u.get("lab_id"),), one=True)
    if not lab:
        raise HTTPException(403, "Lab not found")
    return lab


def _clinic_view(c):
    c = dict(c)
    c["loc_link"] = loc_link("c", c)
    c["login"] = q("SELECT phone FROM users WHERE role='clinic' AND clinic_id=?", (c["id"],), one=True)
    c["month"] = q("SELECT COUNT(*) AS n, COALESCE(SUM(COALESCE(samples,tubes,boxes)),0) AS s FROM bookings WHERE "
                   "type='transport' AND clinic_id=? AND created>=?", (c["id"], now() - 30 * 86400), one=True)
    return c


@router.get("/api/lab/clinics")
def lab_clinics(u=Depends(auth)):
    lab = lab_of_user(u)
    rows = q("SELECT * FROM clinics WHERE added_by_lab=? OR default_lab_id=? ORDER BY status DESC, name",
             (lab["id"], lab["id"]))
    return {"lab": lab, "clinics": [_clinic_view(c) for c in rows]}


def _add_clinic(lab_id, name, phone, address="", doctor="", link="", chain=""):
    name = (name or "").strip()[:80]
    phone = digits(phone)
    if not name or len(phone) != 10:
        raise HTTPException(400, f"{name or 'Clinic'}: a name and a 10-digit mobile number are needed")
    if q("SELECT id FROM clinics WHERE phone=? AND added_by_lab=?", (phone, lab_id), one=True):
        raise HTTPException(400, f"{name}: a clinic with {phone} is already on your list")
    ll = parse_maps_link(link)
    lab = q("SELECT * FROM labs WHERE id=?", (lab_id,), one=True)
    lat, lng = ll if ll else (lab["lat"], lab["lng"])
    from .dispatch import check_serviceable
    sec = check_serviceable(lat, lng)["sector"] if ll else ""
    cid = x("INSERT INTO clinics(name,sector,lat,lng,phone,active,added_by_lab,status,default_lab_id,chain,address,"
            "doctor,loc_set,valid_until) VALUES(?,?,?,?,?,0,?,?,?,?,?,?,?,?)",
            (name, sec, lat, lng, phone, lab_id, "pending", lab_id, (chain or lab.get("chain") or "")[:40],
             (address or "")[:160], (doctor or "")[:60], 1 if ll else 0,
             now() + (setting("trial_days") or 7) * 86400))
    loc_link("c", q("SELECT * FROM clinics WHERE id=?", (cid,), one=True))
    return cid


@router.post("/api/lab/clinics")
async def lab_add_clinics(req: Request, u=Depends(auth)):
    """One clinic, or many pasted as lines: name, mobile, address (optional), Google Maps link (optional)."""
    lab = lab_of_user(u)
    b = await req.json()
    made, errors, notes = [], [], []
    if b.get("bulk"):
        for line in str(b["bulk"]).splitlines()[:300]:
            m = _re.search(r"https?://\S+", line)
            link = m.group(0) if m else ""
            if m:
                line = line.replace(link, "")
            rest = [p.strip() for p in line.split(",") if p.strip()]
            if len(rest) < 2 or len(digits(rest[1])) != 10:
                if line.strip() or link:
                    notes.append((line.strip() + (" " + link if link else "")).strip())
                continue
            try:
                made.append(_add_clinic(lab["id"], rest[0], rest[1], ", ".join(rest[2:]), "", link))
            except HTTPException as e:
                errors.append(e.detail)
    else:
        made.append(_add_clinic(lab["id"], b.get("name"), b.get("phone"), b.get("address"), b.get("doctor"),
                                b.get("maps_link")))
    if made:
        notify_role("admin", "Clinics waiting for activation", f"{lab['name']} added {len(made)} clinic(s)",
                    "#/admin/partners", email=True)
    if notes:   # free text (a forwarded WhatsApp message, a location, a note): Admin reads it and adds the clinics
        text = "\n".join(notes)[:3000]
        x("INSERT INTO alerts(ts,kind,text) VALUES(?,?,?)", (now(), "lab_note", f"{lab['name']}: {text}"))
        notify_role("admin", f"Note from {lab['name']} about clinics", text[:300], "#/admin/partners", email=True)
    return {"ok": True, "added": len(made), "errors": errors, "noted": len(notes)}


@router.get("/api/admin/pending-clinics")
def pending_clinics(u=Depends(staff_admin)):
    rows = q("SELECT c.*, l.name AS lab_name FROM clinics c LEFT JOIN labs l ON l.id=c.added_by_lab WHERE "
             "c.status='pending' ORDER BY c.id DESC")
    return [_clinic_view(c) | {"lab_name": c["lab_name"]} for c in rows]


@router.post("/api/admin/clinics/{cid}/activate")
def activate_clinic(cid: int, u=Depends(superadmin)):
    c = q("SELECT * FROM clinics WHERE id=?", (cid,), one=True)
    if not c:
        raise HTTPException(404, "Clinic not found")
    ex = q("SELECT * FROM users WHERE phone=?", (c["phone"],), one=True)
    if ex and (ex["role"] != "clinic" or ex.get("clinic_id") != cid):
        raise HTTPException(400, f"{c['phone']} is already used by another account; give the clinic another number")
    x("UPDATE clinics SET status='active', active=1 WHERE id=?", (cid,))
    uid = ex["id"] if ex else x("INSERT INTO users(role,name,phone,clinic_id,title,created) VALUES('clinic',?,?,?,?,?)",
                                (f"{c['name']} · Desk", c["phone"], cid, "Clinic", now()))
    out = reset_password(uid, u)
    if c.get("added_by_lab"):
        notify_role("lab", "Clinic activated", f"{c['name']} can now log in and send samples to you", "#/lab/clinics",
                    lab_id=c["added_by_lab"])
    audit(u, "activate_clinic", c["name"])
    return out | {"loc_set": bool(c.get("loc_set"))}


@router.get("/api/dist/recipients/{rid}/loc-link")
def recipient_loc(rid: int, u=Depends(auth)):
    d = _dist_user(u)
    r = q("SELECT * FROM recipients WHERE id=? AND dist_id=?", (rid, d["id"]), one=True)
    if not r:
        raise HTTPException(404, "Not found")
    return {"link": loc_link("r", r), "name": r["name"], "phone": r["phone"]}
