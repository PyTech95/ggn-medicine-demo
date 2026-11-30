"""GGN Medicine Delivery System — working demo.

FastAPI + SQLite backend with a dispatch engine, rider job offers, chain-of-custody
tracking, lab receipt, admin alerts and a live rider-movement simulation.
Everything is demo data; no real payments, calls or messages are sent.
"""
import asyncio
import json
import math
import os
import random
import secrets
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).parent
DATA = Path(os.environ.get("DATA_DIR", str(BASE / "data")))
UPLOADS = DATA / "uploads"
DATA.mkdir(parents=True, exist_ok=True)
UPLOADS.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA / "ggn.db"
IST = timezone(timedelta(hours=5, minutes=30))

LOCK = threading.RLock()
conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
conn.row_factory = sqlite3.Row

ACTIVE_STATUSES = ("OFFERED", "ASSIGNED", "CONFIRMING", "CONFIRMED", "UNREACHABLE", "EN_ROUTE", "ARRIVED",
                   "COLLECTED", "TO_LAB")
SLOTS = ["07:00–08:00", "08:00–09:00", "09:00–10:00", "10:00–11:00", "11:00–12:00", "16:00–17:00",
         "17:00–18:00"]
RIDER_SPEED_KMH = 25.0  # used for realistic ETA shown to users


# ------------------------------------------------------------------ db helpers
def q(sql, args=(), one=False):
    with LOCK:
        rows = conn.execute(sql, args).fetchall()
    if one:
        return dict(rows[0]) if rows else None
    return [dict(r) for r in rows]


def x(sql, args=()):
    with LOCK:
        cur = conn.execute(sql, args)
        conn.commit()
        return cur.lastrowid


def now():
    return time.time()


def today_ist():
    return datetime.now(IST).date()


def hav(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, role TEXT, name TEXT, phone TEXT UNIQUE, lab_id INTEGER,
  rider_id INTEGER, title TEXT);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER, created REAL);
CREATE TABLE IF NOT EXISTS otps(phone TEXT PRIMARY KEY, otp TEXT, created REAL);
CREATE TABLE IF NOT EXISTS sectors(name TEXT PRIMARY KEY, lat REAL, lng REAL, active INTEGER);
CREATE TABLE IF NOT EXISTS labs(id INTEGER PRIMARY KEY, name TEXT, sector TEXT, address TEXT, lat REAL, lng REAL);
CREATE TABLE IF NOT EXISTS clinics(id INTEGER PRIMARY KEY, name TEXT, sector TEXT, lat REAL, lng REAL);
CREATE TABLE IF NOT EXISTS tests(id INTEGER PRIMARY KEY, lab_id INTEGER, name TEXT, price INTEGER, fasting INTEGER,
  sla_min INTEGER, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS riders(id INTEGER PRIMARY KEY, name TEXT, phone TEXT, skill TEXT, vehicle TEXT,
  pay_type TEXT, rate REAL, status TEXT, lat REAL, lng REAL, last_update REAL, km_today REAL DEFAULT 0,
  jobs_done INTEGER DEFAULT 0, rating REAL DEFAULT 4.7, stale INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS members(id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, relation TEXT, age INTEGER);
CREATE TABLE IF NOT EXISTS addresses(id INTEGER PRIMARY KEY, user_id INTEGER, label TEXT, house TEXT, floor TEXT,
  landmark TEXT, sector TEXT, lat REAL, lng REAL);
CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, code TEXT, type TEXT, vehicle TEXT, user_id INTEGER,
  member_id INTEGER, patient_name TEXT, lab_id INTEGER, tests TEXT, amount INTEGER, addr TEXT, sector TEXT,
  lat REAL, lng REAL, contact_main TEXT, contact_alt TEXT, pickup_name TEXT, boxes INTEGER, slot_date TEXT,
  slot TEXT, status TEXT, pay_method TEXT, pay_status TEXT, utr TEXT, rider_id INTEGER, offer_rider_id INTEGER,
  offer_expires REAL, declined TEXT DEFAULT '[]', verify_code TEXT, handover_otp TEXT, box_id TEXT,
  tubes INTEGER, lab_tubes INTEGER, photo TEXT, sla_deadline REAL, delivered_at REAL, report TEXT,
  rating INTEGER, feedback TEXT, created REAL, updated REAL, flags TEXT DEFAULT '{}');
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, booking_id INTEGER, ts REAL, actor TEXT, text TEXT);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, booking_id INTEGER, ts REAL, sender TEXT, name TEXT,
  text TEXT);
CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY, ts REAL, kind TEXT, text TEXT, booking_id INTEGER,
  rider_id INTEGER, resolved INTEGER DEFAULT 0);
"""

DEFAULT_SETTINGS = {"slot_capacity": "3", "offer_window": "45", "sla_minutes": "120", "sim_speed": "12",
                    "geofence_m": "150"}


def setting(key):
    r = q("SELECT value FROM settings WHERE key=?", (key,), one=True)
    return float(r["value"]) if r else float(DEFAULT_SETTINGS[key])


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
    cols = ", ".join(f"{k}=?" for k in kw)
    x(f"UPDATE bookings SET {cols} WHERE id=?", (*kw.values(), bid))


def next_code(prefix="GGN"):
    r = q("SELECT COUNT(*) AS n FROM bookings", one=True)
    return f"{prefix}-{1001 + r['n']}"


# ------------------------------------------------------------------ seed
SECTORS = [
    ("Sector 14", 28.4709, 77.0441), ("Sector 29", 28.4686, 77.0634), ("Sector 31", 28.4528, 77.0549),
    ("Sector 40", 28.4497, 77.0598), ("Sector 43", 28.4568, 77.0780), ("Sector 44", 28.4502, 77.0727),
    ("Sector 45", 28.4446, 77.0653), ("Sector 46", 28.4365, 77.0574), ("Sector 47", 28.4198, 77.0455),
    ("Sector 49", 28.4114, 77.0571), ("Sector 50", 28.4163, 77.0664), ("Sector 56", 28.4236, 77.1015),
    ("Sector 57", 28.4208, 77.0789), ("DLF Phase 1", 28.4718, 77.0950), ("DLF Phase 4", 28.4659, 77.0822),
    ("Sushant Lok 1", 28.4629, 77.0727),
]
UNCOVERED = [("Manesar", 28.3540, 76.9400), ("Sector 82", 28.3890, 76.9620)]

TEST_MENU = [  # name, base price (demo), fasting, sla minutes
    ("Complete Blood Count (CBC)", 350, 0, 240), ("Lipid Profile", 600, 1, 240),
    ("Thyroid Profile (T3, T4, TSH)", 550, 0, 240), ("HbA1c", 500, 0, 240),
    ("Liver Function Test", 700, 0, 240), ("Kidney Function Test", 650, 0, 240),
    ("Vitamin D (25-OH)", 1200, 0, 360), ("Vitamin B12", 900, 0, 360), ("Fasting Blood Sugar", 120, 1, 120),
]


def seed():
    with LOCK:
        conn.executescript(SCHEMA)
        conn.commit()
    if q("SELECT COUNT(*) AS n FROM users", one=True)["n"]:
        return
    t = now()
    for k, v in DEFAULT_SETTINGS.items():
        x("INSERT INTO settings VALUES(?,?)", (k, v))
    for n, la, ln in SECTORS:
        x("INSERT INTO sectors VALUES(?,?,?,1)", (n, la, ln))
    for n, la, ln in UNCOVERED:
        x("INSERT INTO sectors VALUES(?,?,?,0)", (n, la, ln))
    labs = [("Partner Lab A", "Sector 44", "Plot 12, Sector 44, Gurugram", 28.4512, 77.0702),
            ("Partner Lab B", "Sector 14", "Market Road, Sector 14, Gurugram", 28.4718, 77.0455),
            ("Partner Lab C", "Sector 49", "Sohna Road, Sector 49, Gurugram", 28.4127, 77.0484)]
    for i, (n, s, a, la, ln) in enumerate(labs, 1):
        x("INSERT INTO labs VALUES(?,?,?,?,?,?)", (i, n, s, a, la, ln))
        for j, (tn, p, f, sla) in enumerate(TEST_MENU):
            x("INSERT INTO tests(lab_id,name,price,fasting,sla_min) VALUES(?,?,?,?,?)",
              (i, tn, p + [0, 30, -20][i - 1] if p > 200 else p, f, sla))
    for c in [("Clinic B", "Sector 49", 28.4139, 77.0560), ("Family Care Clinic", "Sector 57", 28.4215, 77.0790),
              ("City Clinic", "DLF Phase 1", 28.4722, 77.0941)]:
        x("INSERT INTO clinics(name,sector,lat,lng) VALUES(?,?,?,?)", c)
    riders = [  # name, phone, skill, vehicle, pay, rate, status, lat, lng, stale
        ("Amit Kumar", "9810000011", "collector", "Bike", "freelancer", 10, "busy", 28.4475, 77.0790, 0),
        ("Rakesh Singh", "9810000012", "collector", "Bike", "salary", 3, "available", 28.4130, 77.0590, 1),
        ("Priya Sharma", "9810000013", "collector", "Scooter", "salary", 3, "busy", 28.4300, 77.0650, 0),
        ("Deepak Yadav", "9810000014", "collector", "Bike", "freelancer", 10, "available", 28.4430, 77.0640, 0),
        ("Sanjay Mehra", "9810000015", "collector", "Bike", "freelancer", 10, "available", 28.4680, 77.0620, 0),
        ("Sunil Kumar", "9810000016", "transport", "Bike", "freelancer", 9, "available", 28.4190, 77.0520, 0),
        ("Vikram Singh", "9810000017", "driver", "Van", "salary", 3, "available", 28.4600, 77.0500, 0),
    ]
    for i, r in enumerate(riders, 1):
        name, ph, sk, veh, pay, rate, st, la, ln, stale = r
        last = t - 7 * 60 if stale else t
        km = [14.2, 9.6, 11.8, 4.1, 6.3, 12.5, 3.0][i - 1]
        jd = [3, 2, 3, 1, 1, 2, 0][i - 1]
        x("INSERT INTO riders(id,name,phone,skill,vehicle,pay_type,rate,status,lat,lng,last_update,km_today,"
          "jobs_done,stale) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (i, name, ph, sk, veh, pay, rate, st, la, ln, last,
                                                                     km, jd, stale))
        x("INSERT INTO users(role,name,phone,rider_id,title) VALUES('rider',?,?,?,?)",
          (name, ph, i, {"collector": "Trained collector", "transport": "Transport rider", "driver": "Driver"}[sk]))
    x("INSERT INTO users(role,name,phone,title) VALUES('patient','Ankit Verma','9810000001','Patient')")
    x("INSERT INTO users(role,name,phone,lab_id,title) VALUES('lab','Partner Lab A · Front desk','9810000101',1,'Lab')")
    x("INSERT INTO users(role,name,phone,lab_id,title) VALUES('lab','Partner Lab B · Front desk','9810000102',2,'Lab')")
    x("INSERT INTO users(role,name,phone,title) VALUES('admin','GGN Operations','9810000999','Super Admin')")
    x("INSERT INTO users(role,name,phone,title) VALUES('distributor','Gurugram Med Distributors','9810000201',"
      "'Distributor')")
    # other patients for realism
    others = [("Neha Gupta", "9810000002"), ("Mohit Jain", "9810000003"), ("Kavita Rao", "9810000004"),
              ("Arjun Malhotra", "9810000005")]
    for n, ph in others:
        x("INSERT INTO users(role,name,phone,title) VALUES('patient',?,?,'Patient')", (n, ph))
    pid = q("SELECT id FROM users WHERE phone='9810000001'", one=True)["id"]
    x("INSERT INTO members(user_id,name,relation,age) VALUES(?,?,?,?)", (pid, "Ankit Verma", "Self", 34))
    x("INSERT INTO members(user_id,name,relation,age) VALUES(?,?,?,?)", (pid, "Sunita Verma", "Mother", 61))
    x("INSERT INTO addresses(user_id,label,house,floor,landmark,sector,lat,lng) VALUES(?,?,?,?,?,?,?,?)",
      (pid, "Home", "House 214", "2nd floor", "Near community park", "Sector 45", 28.4441, 77.0668))
    x("INSERT INTO addresses(user_id,label,house,floor,landmark,sector,lat,lng) VALUES(?,?,?,?,?,?,?,?)",
      (pid, "Parents", "B-17", "Ground floor", "Opposite school gate", "Sector 31", 28.4531, 77.0560))

    d0 = today_ist().isoformat()

    def tests_for(lab, names):
        rows = q("SELECT id,name,price,fasting,sla_min FROM tests WHERE lab_id=?", (lab,))
        sel = [r for r in rows if r["name"] in names]
        return sel, sum(r["price"] for r in sel)

    def mk(code, user_phone, pname, lab, tnames, addr, sector, la, ln, status, rider, pay_method, pay_status,
           created_ago, extra=None, slot="07:00–08:00"):
        uid = q("SELECT id FROM users WHERE phone=?", (user_phone,), one=True)["id"]
        sel, amt = tests_for(lab, tnames)
        b = dict(code=code, type="home", vehicle="Bike", user_id=uid, member_id=None, patient_name=pname,
                 lab_id=lab, tests=json.dumps(sel), amount=amt, addr=addr, sector=sector, lat=la, lng=ln,
                 contact_main=user_phone, contact_alt="98100" + str(random.randint(10000, 99999)),
                 slot_date=d0, slot=slot, status=status, pay_method=pay_method, pay_status=pay_status,
                 rider_id=rider, verify_code=str(random.randint(1000, 9999)),
                 handover_otp=str(random.randint(1000, 9999)), created=t - created_ago * 60, updated=t)
        b.update(extra or {})
        cols = ",".join(b.keys())
        bid = x(f"INSERT INTO bookings({cols}) VALUES({','.join('?' * len(b))})", tuple(b.values()))
        return bid

    sunita = q("SELECT id FROM members WHERE name='Sunita Verma'", one=True)["id"]
    b1 = mk("GGN-1001", "9810000001", "Sunita Verma", 1, ["Lipid Profile", "HbA1c"],
            "House 214, 2nd floor, Near community park", "Sector 45", 28.4441, 77.0668, "REPORT_READY", 1,
            "online", "paid", 300, dict(member_id=sunita, box_id="BX-2201", tubes=2, lab_tubes=2,
                                        delivered_at=t - 190 * 60, sla_deadline=t - 100 * 60, rating=5,
                                        report="sample", feedback="Very polite collector, on time."))
    for off, txt in [(300, "Booking placed and paid online"), (299, "Job offered to Amit Kumar (1.4 km away)"),
                     (298, "Amit Kumar accepted the job"), (290, "Patient confirmed availability on main number"),
                     (262, "Trip started"), (250, "Arrived at address (geo-check passed, 40 m)"),
                     (246, "Collector verified with code; box BX-2201 sealed, 2 tubes, photo saved"),
                     (215, "Received at Partner Lab A with OTP; tube count matched (2)"),
                     (120, "Report uploaded by Partner Lab A")]:
        event(b1, "system", txt, t - off * 60)
    b2 = mk("GGN-1002", "9810000004", "Kavita Rao", 2, ["Complete Blood Count (CBC)", "Vitamin D (25-OH)"],
            "C-404, Tower 3, Near clubhouse", "DLF Phase 4", 28.4655, 77.0830, "DELIVERED", 3, "cash",
            "cash_collected", 200, dict(box_id="BX-2202", tubes=2, lab_tubes=2, delivered_at=t - 95 * 60,
                                        sla_deadline=t - 20 * 60))
    for off, txt in [(200, "Booking placed; cash on collection"), (197, "Priya Sharma accepted the job"),
                     (150, "Sample collected; box BX-2202, 2 tubes; ₹1,580 cash collected"),
                     (95, "Received at Partner Lab B with OTP; tube count matched (2)")]:
        event(b2, "system", txt, t - off * 60)
    b3 = mk("GGN-1003", "9810000005", "Arjun Malhotra", 1, ["Thyroid Profile (T3, T4, TSH)", "Vitamin B12"],
            "Villa 9, Lane 2, Near temple", "Sector 46", 28.4362, 77.0580, "TO_LAB", 3, "online", "paid", 140,
            dict(box_id="BX-2203", tubes=2, sla_deadline=t + 24 * 60))
    for off, txt in [(140, "Booking placed and paid online"), (137, "Priya Sharma accepted the job"),
                     (60, "Sample collected; box BX-2203, 2 tubes, photo saved"),
                     (10, "Left for Partner Lab A")]:
        event(b3, "system", txt, t - off * 60)
    b4 = mk("GGN-1004", "9810000002", "Neha Gupta", 1, ["Complete Blood Count (CBC)", "Fasting Blood Sugar"],
            "Flat 1203, Tower B, Near main gate", "Sector 56", 28.4230, 77.1005, "EN_ROUTE", 1, "online", "paid",
            40, slot="08:00–09:00")
    for off, txt in [(40, "Booking placed and paid online"), (38, "Amit Kumar accepted the job"),
                     (30, "Patient confirmed availability in the app"), (4, "Trip started")]:
        event(b4, "system", txt, t - off * 60)
    b5 = mk("GGN-1005", "9810000003", "Mohit Jain", 3, ["Liver Function Test"],
            "H.No. 77, Block C, Near park", "Sector 47", 28.4201, 77.0462, "UNREACHABLE", 2, "cash", "cash_due",
            55, slot="09:00–10:00")
    for off, txt in [(55, "Booking placed; cash on collection"), (53, "Rakesh Singh accepted the job"),
                     (25, "App notification sent; no response"), (22, "Call to main number: no answer"),
                     (20, "Call to alternate number: no answer — booking kept pending for Admin")]:
        event(b5, "system", txt, t - off * 60)
    b6 = mk("GGN-1006", "9810000004", "Kavita Rao", 2, ["Kidney Function Test"],
            "C-404, Tower 3, Near clubhouse", "DLF Phase 4", 28.4655, 77.0830, "BOOKED", None, "upi_qr",
            "verifying", 12, dict(utr="434512980011"), slot="10:00–11:00")
    event(b6, "system", "Booking placed; UPI paid by QR, UTR 434512980011 entered by customer", t - 12 * 60)
    # transport job: clinic -> lab
    tb = dict(code="GGN-1007", type="transport", vehicle="Bike", user_id=None, patient_name="Clinic B (3 boxes)",
              lab_id=1, tests="[]", amount=0, addr="Clinic B, Sector 49", sector="Sector 49", lat=28.4139,
              lng=77.0560, pickup_name="Clinic B", boxes=3, slot_date=d0, slot="Today", status="ASSIGNED",
              pay_method="lab_billing", pay_status="billed", rider_id=6, handover_otp=str(random.randint(1000, 9999)),
              created=t - 15 * 60, updated=t, sla_deadline=t + 100 * 60)
    tid = x(f"INSERT INTO bookings({','.join(tb.keys())}) VALUES({','.join('?' * len(tb))})", tuple(tb.values()))
    event(tid, "system", "Pickup requested by Partner Lab A: 3 boxes at Clinic B", t - 15 * 60)
    event(tid, "system", "Sunil Kumar accepted the pickup", t - 13 * 60)
    x("INSERT INTO messages(booking_id,ts,sender,name,text) VALUES(?,?,?,?,?)",
      (b4, t - 3 * 60, "rider", "Amit Kumar", "Namaste, I am on my way. Please keep the prescription ready."))
    x("INSERT INTO messages(booking_id,ts,sender,name,text) VALUES(?,?,?,?,?)",
      (b4, t - 2 * 60, "patient", "Neha Gupta", "Thank you, I will be at home."))


# ------------------------------------------------------------------ auth
def current_user(authorization: str | None):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Please log in")
    tok = authorization.split(" ", 1)[1]
    s = q("SELECT user_id FROM sessions WHERE token=?", (tok,), one=True)
    if not s:
        raise HTTPException(401, "Session expired, please log in again")
    return q("SELECT * FROM users WHERE id=?", (s["user_id"],), one=True)


def need(user, *roles):
    if user["role"] not in roles:
        raise HTTPException(403, "Not allowed for this login")


def new_session(uid):
    tok = secrets.token_hex(20)
    x("INSERT INTO sessions VALUES(?,?,?)", (tok, uid, now()))
    return tok


# ------------------------------------------------------------------ dispatch
def active_jobs(rider_id):
    return q(f"SELECT COUNT(*) AS n FROM bookings WHERE rider_id=? AND status IN ({','.join('?' * len(ACTIVE_STATUSES))})",
             (rider_id, *ACTIVE_STATUSES), one=True)["n"]


def eligible_skills(b):
    if b["type"] == "home":
        return ("collector",)
    if b.get("vehicle") == "Van":
        return ("driver",)
    return ("transport", "collector")


def dispatch(b):
    b = q("SELECT * FROM bookings WHERE id=?", (b["id"],), one=True)
    if b["status"] not in ("BOOKED", "OFFERED"):
        return
    declined = json.loads(b["declined"] or "[]")
    skills = eligible_skills(b)
    cands = q(f"SELECT * FROM riders WHERE status IN ('available','busy') AND stale=0 AND skill IN "
              f"({','.join('?' * len(skills))})", skills)
    best, best_score = None, 1e9
    for r in cands:
        if r["id"] in declined:
            continue
        load = active_jobs(r["id"])
        if load >= 3:
            continue
        d = hav(r["lat"], r["lng"], b["lat"], b["lng"])
        score = d + 2.5 * load + (1.5 if r["status"] == "busy" else 0)
        if score < best_score:
            best, best_score = r, score
    f = flags(b)
    if not best and declined and now() - f.get("last_reset", 0) > 60:
        f["last_reset"] = now()
        set_flags(b["id"], f)
        upd(b["id"], declined="[]")
        event(b["id"], "dispatch", "Starting a new offer round with riders who missed it")
        return dispatch(b)
    if not best:
        upd(b["id"], status="BOOKED", offer_rider_id=None, offer_expires=None)
        if not f.get("no_rider_logged"):
            event(b["id"], "dispatch", "No eligible rider free right now; Admin can assign manually")
            f["no_rider_logged"] = True
            set_flags(b["id"], f)
        return
    d = hav(best["lat"], best["lng"], b["lat"], b["lng"])
    upd(b["id"], status="OFFERED", offer_rider_id=best["id"], offer_expires=now() + setting("offer_window"))
    f["no_rider_logged"] = False
    set_flags(b["id"], f)
    event(b["id"], "dispatch", f"Job offered to {best['name']} ({d:.1f} km away)")


def dispatch_pending():
    for b in q("SELECT * FROM bookings WHERE status='BOOKED'"):
        f = flags(b)
        if f.get("no_rider_logged") and int(now()) % 20 > 2:
            continue
        dispatch(b)


# ------------------------------------------------------------------ simulation
def tick():
    t = now()
    mult = setting("sim_speed")
    step = RIDER_SPEED_KMH * mult * 2 / 3600.0
    for b in q("SELECT * FROM bookings WHERE status IN ('EN_ROUTE','TO_LAB') AND rider_id IS NOT NULL"):
        r = q("SELECT * FROM riders WHERE id=?", (b["rider_id"],), one=True)
        if not r:
            continue
        if b["status"] == "EN_ROUTE":
            tl, tg = b["lat"], b["lng"]
        else:
            lab = q("SELECT * FROM labs WHERE id=?", (b["lab_id"],), one=True)
            tl, tg = lab["lat"], lab["lng"]
        d = hav(r["lat"], r["lng"], tl, tg)
        if d < 0.02:
            if b["status"] == "TO_LAB":
                f = flags(b)
                if not f.get("at_lab"):
                    f["at_lab"] = True
                    set_flags(b["id"], f)
                    event(b["id"], "system", "Rider reached the lab; waiting for handover")
            x("UPDATE riders SET last_update=? WHERE id=? AND stale=0", (t, r["id"]))
            continue
        frac = min(1.0, step / d)
        nl = r["lat"] + (tl - r["lat"]) * frac
        ng = r["lng"] + (tg - r["lng"]) * frac
        moved = min(step, d)
        x("UPDATE riders SET lat=?, lng=?, km_today=km_today+?, last_update=?, status='busy' WHERE id=?",
          (nl, ng, moved, t, r["id"]))
    # idle riders send heartbeats
    x("UPDATE riders SET last_update=? WHERE stale=0 AND status IN ('available','busy','break')", (t,))
    # expire offers
    for b in q("SELECT * FROM bookings WHERE status='OFFERED' AND offer_expires<?", (t,)):
        r = q("SELECT name FROM riders WHERE id=?", (b["offer_rider_id"],), one=True)
        dec = json.loads(b["declined"] or "[]") + [b["offer_rider_id"]]
        upd(b["id"], declined=json.dumps(dec), status="BOOKED", offer_rider_id=None)
        event(b["id"], "dispatch", f"No response from {r['name'] if r else 'rider'} in time; offering to next rider")
        dispatch(b)
    dispatch_pending()


async def sim_loop():
    while True:
        try:
            await asyncio.to_thread(tick)
        except Exception as e:  # keep the demo alive
            print("tick error", e)
        await asyncio.sleep(2)


# ------------------------------------------------------------------ views
def booking_view(b, role="patient"):
    b = dict(b)
    b["tests"] = json.loads(b["tests"] or "[]")
    b["flags"] = flags(b)
    b["declined"] = json.loads(b["declined"] or "[]")
    lab = q("SELECT * FROM labs WHERE id=?", (b["lab_id"],), one=True)
    b["lab"] = lab
    r = q("SELECT * FROM riders WHERE id=?", (b["rider_id"],), one=True) if b["rider_id"] else None
    if r:
        r["eta_min"] = None
        if b["status"] == "EN_ROUTE":
            dist = hav(r["lat"], r["lng"], b["lat"], b["lng"])
            r["dist_km"] = round(dist, 2)
            r["eta_min"] = max(1, round(dist / RIDER_SPEED_KMH * 60))
        elif b["status"] == "TO_LAB" and lab:
            dist = hav(r["lat"], r["lng"], lab["lat"], lab["lng"])
            r["dist_km"] = round(dist, 2)
            r["eta_min"] = max(1, round(dist / RIDER_SPEED_KMH * 60))
        else:
            r["dist_km"] = round(hav(r["lat"], r["lng"], b["lat"], b["lng"]), 2)
        r.pop("phone", None)
    b["rider"] = r
    off = q("SELECT name FROM riders WHERE id=?", (b["offer_rider_id"],), one=True) if b["offer_rider_id"] else None
    b["offer_rider"] = off["name"] if off else None
    b["events"] = q("SELECT ts, actor, text FROM events WHERE booking_id=? ORDER BY ts", (b["id"],))
    b["messages"] = q("SELECT ts, sender, name, text FROM messages WHERE booking_id=? ORDER BY ts", (b["id"],))
    if role == "patient":
        b.pop("handover_otp", None)
    elif role == "lab":
        if b["status"] == "TO_LAB":
            b["demo_otp"] = b.get("handover_otp")  # demo helper only
        b.pop("verify_code", None)
        b.pop("handover_otp", None)
    elif role == "rider":
        if b["status"] == "ARRIVED" and b["type"] == "home":
            b["demo_code"] = b.get("verify_code")  # demo helper only
        b.pop("verify_code", None)
    b["sla_left_min"] = round((b["sla_deadline"] - now()) / 60) if b.get("sla_deadline") else None
    return b


def check_serviceable(lat, lng):
    best, bd = None, 1e9
    for s in q("SELECT * FROM sectors"):
        d = hav(lat, lng, s["lat"], s["lng"])
        if d < bd:
            best, bd = s, d
    ok = bool(best and best["active"] and bd <= 2.5)
    return {"ok": ok, "sector": best["name"] if best else None, "distance_km": round(bd, 2),
            "message": (f"{best['name']} is covered" if ok else
                        f"Sorry, {best['name'] if best and bd <= 2.5 else 'this location'} is not covered yet")}


def slot_availability(date, sector):
    cap = int(setting("slot_capacity"))
    out = []
    for s in SLOTS:
        n = q("SELECT COUNT(*) AS n FROM bookings WHERE slot_date=? AND slot=? AND sector=? AND type='home' "
              "AND status!='CANCELLED'", (date, s, sector), one=True)["n"]
        past = False
        if date == today_ist().isoformat():
            start_h = int(s[:2])
            past = datetime.now(IST).hour >= start_h
        out.append({"slot": s, "booked": n, "capacity": cap, "full": n >= cap, "past": past})
    return out


# ------------------------------------------------------------------ app
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(_app):
    seed()
    task = asyncio.create_task(sim_loop())
    yield
    task.cancel()


app = FastAPI(title="GGN Medicine Delivery System — Demo", lifespan=lifespan)


@app.exception_handler(HTTPException)
async def http_err(request: Request, exc: HTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.get("/healthz")
def healthz():
    return {"ok": True}


# ---- auth
@app.get("/api/demo/accounts")
def demo_accounts():
    rows = q("SELECT u.id, u.role, u.name, u.phone, u.title, r.skill, r.status FROM users u LEFT JOIN riders r "
             "ON r.id=u.rider_id WHERE u.phone IN ('9810000001','9810000014','9810000011','9810000016',"
             "'9810000101','9810000999','9810000201') ORDER BY u.id")
    return rows


@app.post("/api/auth/demo-login")
async def demo_login(req: Request):
    body = await req.json()
    u = q("SELECT * FROM users WHERE id=?", (body.get("user_id"),), one=True)
    if not u:
        raise HTTPException(404, "Account not found")
    return {"token": new_session(u["id"]), "user": u}


@app.post("/api/auth/request-otp")
async def request_otp(req: Request):
    body = await req.json()
    phone = "".join(ch for ch in str(body.get("phone", "")) if ch.isdigit())[-10:]
    if len(phone) != 10:
        raise HTTPException(400, "Enter a 10-digit mobile number")
    otp = str(random.randint(100000, 999999))
    with LOCK:
        conn.execute("INSERT OR REPLACE INTO otps VALUES(?,?,?)", (phone, otp, now()))
        conn.commit()
    exists = q("SELECT role FROM users WHERE phone=?", (phone,), one=True)
    return {"phone": phone, "demo_otp": otp, "registered": bool(exists),
            "role": exists["role"] if exists else "patient"}


@app.post("/api/auth/verify-otp")
async def verify_otp(req: Request):
    body = await req.json()
    phone = "".join(ch for ch in str(body.get("phone", "")) if ch.isdigit())[-10:]
    o = q("SELECT * FROM otps WHERE phone=?", (phone,), one=True)
    if not o or o["otp"] != str(body.get("otp", "")).strip() or now() - o["created"] > 600:
        raise HTTPException(400, "Wrong or expired OTP")
    u = q("SELECT * FROM users WHERE phone=?", (phone,), one=True)
    if not u:
        name = (body.get("name") or "").strip() or "New patient"
        uid = x("INSERT INTO users(role,name,phone,title) VALUES('patient',?,?,'Patient')", (name, phone))
        x("INSERT INTO members(user_id,name,relation,age) VALUES(?,?,'Self',NULL)", (uid, name))
        u = q("SELECT * FROM users WHERE id=?", (uid,), one=True)
    x("DELETE FROM otps WHERE phone=?", (phone,))
    return {"token": new_session(u["id"]), "user": u}


@app.get("/api/me")
def me(authorization: str | None = Header(None)):
    return current_user(authorization)


@app.get("/api/config")
def config():
    return {"sectors": q("SELECT * FROM sectors ORDER BY active DESC, name"), "labs": q("SELECT * FROM labs"),
            "clinics": q("SELECT * FROM clinics"), "slots": SLOTS,
            "settings": {k: setting(k) for k in DEFAULT_SETTINGS}, "today": today_ist().isoformat()}


@app.get("/api/serviceable")
def serviceable(lat: float, lng: float):
    return check_serviceable(lat, lng)


@app.get("/api/slots")
def slots(date: str, sector: str):
    return slot_availability(date, sector)


@app.get("/api/labs/{lab_id}/tests")
def lab_tests(lab_id: int):
    return q("SELECT * FROM tests WHERE lab_id=? AND active=1 ORDER BY name", (lab_id,))


# ---- patient
@app.get("/api/patient/home")
def patient_home(authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "patient")
    bks = q("SELECT * FROM bookings WHERE user_id=? ORDER BY created DESC", (u["id"],))
    return {"user": u, "members": q("SELECT * FROM members WHERE user_id=?", (u["id"],)),
            "addresses": q("SELECT * FROM addresses WHERE user_id=?", (u["id"],)),
            "bookings": [booking_view(b) for b in bks]}


@app.post("/api/patient/members")
async def add_member(req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "patient")
    b = await req.json()
    if not (b.get("name") or "").strip():
        raise HTTPException(400, "Name is required")
    mid = x("INSERT INTO members(user_id,name,relation,age) VALUES(?,?,?,?)",
            (u["id"], b["name"].strip(), b.get("relation") or "Family", b.get("age") or None))
    return q("SELECT * FROM members WHERE id=?", (mid,), one=True)


@app.post("/api/patient/addresses")
async def add_address(req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "patient")
    b = await req.json()
    for k in ("house", "lat", "lng"):
        if not b.get(k):
            raise HTTPException(400, "House/flat number and map pin are required")
    sv = check_serviceable(float(b["lat"]), float(b["lng"]))
    aid = x("INSERT INTO addresses(user_id,label,house,floor,landmark,sector,lat,lng) VALUES(?,?,?,?,?,?,?,?)",
            (u["id"], b.get("label") or "Other", b["house"], b.get("floor") or "", b.get("landmark") or "",
             sv["sector"], float(b["lat"]), float(b["lng"])))
    a = q("SELECT * FROM addresses WHERE id=?", (aid,), one=True)
    a["serviceable"] = sv
    return a


@app.post("/api/bookings")
async def create_booking(req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "patient")
    b = await req.json()
    m = q("SELECT * FROM members WHERE id=? AND user_id=?", (b.get("member_id"), u["id"]), one=True)
    a = q("SELECT * FROM addresses WHERE id=? AND user_id=?", (b.get("address_id"), u["id"]), one=True)
    if not m or not a:
        raise HTTPException(400, "Choose the patient and a saved address")
    sv = check_serviceable(a["lat"], a["lng"])
    if not sv["ok"]:
        raise HTTPException(400, sv["message"])
    ids = [int(i) for i in b.get("test_ids") or []]
    if not ids:
        raise HTTPException(400, "Choose at least one test")
    tests = q(f"SELECT id,name,price,fasting,sla_min FROM tests WHERE lab_id=? AND id IN ({','.join('?' * len(ids))})",
              (int(b.get("lab_id") or 0), *ids))
    if len(tests) != len(ids):
        raise HTTPException(400, "Some tests are not available at this lab")
    av = {s["slot"]: s for s in slot_availability(b.get("date"), sv["sector"])}
    s = av.get(b.get("slot"))
    if not s or s["full"] or s["past"]:
        raise HTTPException(400, "This slot is no longer available; please pick another")
    main = "".join(ch for ch in str(b.get("contact_main") or u["phone"]) if ch.isdigit())[-10:]
    alt = "".join(ch for ch in str(b.get("contact_alt") or "") if ch.isdigit())[-10:]
    if len(main) != 10:
        raise HTTPException(400, "Enter a valid main contact number")
    method = b.get("pay_method")
    if method not in ("online", "upi_qr", "cash"):
        raise HTTPException(400, "Choose a payment method")
    amount = sum(t["price"] for t in tests)
    addr = ", ".join(p for p in [a["house"], a["floor"], a["landmark"]] if p)
    pay_status = {"online": "pending", "upi_qr": "pending", "cash": "cash_due"}[method]
    status = "PAYMENT_PENDING" if method != "cash" else "BOOKED"
    rec = dict(code=next_code(), type="home", vehicle="Bike", user_id=u["id"], member_id=m["id"],
               patient_name=m["name"], lab_id=int(b["lab_id"]), tests=json.dumps(tests), amount=amount, addr=addr,
               sector=sv["sector"], lat=a["lat"], lng=a["lng"], contact_main=main, contact_alt=alt,
               slot_date=b["date"], slot=b["slot"], status=status, pay_method=method, pay_status=pay_status,
               verify_code=str(random.randint(1000, 9999)), handover_otp=str(random.randint(1000, 9999)),
               created=now(), updated=now())
    bid = x(f"INSERT INTO bookings({','.join(rec.keys())}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))
    event(bid, "patient", f"Booking placed for {m['name']} at {sv['sector']}, {b['date']} {b['slot']}")
    if method == "cash":
        event(bid, "system", "Payment: cash on collection")
        dispatch({"id": bid})
    return booking_view(q("SELECT * FROM bookings WHERE id=?", (bid,), one=True))


def own_booking(u, bid):
    b = q("SELECT * FROM bookings WHERE id=?", (bid,), one=True)
    if not b:
        raise HTTPException(404, "Booking not found")
    if u["role"] == "patient" and b["user_id"] != u["id"]:
        raise HTTPException(403, "Not your booking")
    if u["role"] == "rider" and b["rider_id"] != u["rider_id"] and b["offer_rider_id"] != u["rider_id"]:
        raise HTTPException(403, "Not your job")
    if u["role"] == "lab" and b["lab_id"] != u["lab_id"]:
        raise HTTPException(403, "This sample belongs to another lab")
    return b


@app.post("/api/bookings/{bid}/pay")
async def pay(bid: int, req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    b = own_booking(u, bid)
    body = await req.json()
    if b["pay_status"] not in ("pending",):
        raise HTTPException(400, "Payment already recorded")
    if b["pay_method"] == "online":
        if body.get("result") != "success":
            event(bid, "patient", "Online payment failed or cancelled (demo)")
            return booking_view(b)
        upd(bid, pay_status="paid", status="BOOKED")
        event(bid, "system", f"Paid online ₹{b['amount']:,} (demo gateway); payment verified")
    else:
        utr = "".join(ch for ch in str(body.get("utr", "")) if ch.isalnum())
        if len(utr) < 10:
            raise HTTPException(400, "Enter the 12-digit UTR from your UPI app")
        upd(bid, pay_status="verifying", utr=utr, status="BOOKED")
        event(bid, "patient", f"UPI paid by QR; UTR {utr} entered — awaiting Admin bank match")
    dispatch({"id": bid})
    return booking_view(q("SELECT * FROM bookings WHERE id=?", (bid,), one=True))


@app.get("/api/bookings/{bid}")
def get_booking(bid: int, authorization: str | None = Header(None)):
    u = current_user(authorization)
    b = own_booking(u, bid)
    return booking_view(b, u["role"])


@app.post("/api/bookings/{bid}/cancel")
def cancel(bid: int, authorization: str | None = Header(None)):
    u = current_user(authorization)
    b = own_booking(u, bid)
    if b["status"] in ("EN_ROUTE", "ARRIVED", "COLLECTED", "TO_LAB", "DELIVERED", "REPORT_READY", "CANCELLED"):
        raise HTTPException(400, "This booking can no longer be cancelled")
    upd(bid, status="CANCELLED", offer_rider_id=None)
    event(bid, u["role"], "Booking cancelled" + (" — refund will be started by Admin" if b["pay_status"] == "paid"
                                                 else ""))
    return booking_view(q("SELECT * FROM bookings WHERE id=?", (bid,), one=True))


@app.post("/api/bookings/{bid}/reschedule")
async def reschedule(bid: int, req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    b = own_booking(u, bid)
    body = await req.json()
    if b["status"] in ("EN_ROUTE", "ARRIVED", "COLLECTED", "TO_LAB", "DELIVERED", "REPORT_READY", "CANCELLED"):
        raise HTTPException(400, "This booking can no longer be rescheduled")
    av = {s["slot"]: s for s in slot_availability(body.get("date"), b["sector"])}
    s = av.get(body.get("slot"))
    if not s or s["full"] or s["past"]:
        raise HTTPException(400, "This slot is not available")
    upd(bid, slot_date=body["date"], slot=body["slot"])
    event(bid, "patient", f"Rescheduled to {body['date']} {body['slot']}")
    return booking_view(q("SELECT * FROM bookings WHERE id=?", (bid,), one=True))


@app.post("/api/bookings/{bid}/confirm-availability")
def confirm_availability(bid: int, authorization: str | None = Header(None)):
    u = current_user(authorization)
    b = own_booking(u, bid)
    if b["status"] not in ("ASSIGNED", "CONFIRMING", "UNREACHABLE"):
        raise HTTPException(400, "Nothing to confirm right now")
    upd(bid, status="CONFIRMED")
    event(bid, "patient", "Patient confirmed availability in the app")
    return booking_view(q("SELECT * FROM bookings WHERE id=?", (bid,), one=True))


@app.post("/api/bookings/{bid}/rate")
async def rate(bid: int, req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    b = own_booking(u, bid)
    body = await req.json()
    stars = int(body.get("stars", 0))
    if not 1 <= stars <= 5:
        raise HTTPException(400, "Choose 1 to 5 stars")
    upd(bid, rating=stars, feedback=(body.get("feedback") or "")[:300])
    event(bid, "patient", f"Patient rated the visit {stars}/5")
    if stars <= 2:
        x("INSERT INTO alerts(ts,kind,text,booking_id,rider_id) VALUES(?,?,?,?,?)",
          (now(), "rating", f"Low rating {stars}/5 on {b['code']}", bid, b["rider_id"]))
    return booking_view(q("SELECT * FROM bookings WHERE id=?", (bid,), one=True))


@app.post("/api/bookings/{bid}/messages")
async def post_message(bid: int, req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    own_booking(u, bid)
    body = await req.json()
    text = (body.get("text") or "").strip()[:500]
    if not text:
        raise HTTPException(400, "Type a message")
    x("INSERT INTO messages(booking_id,ts,sender,name,text) VALUES(?,?,?,?,?)", (bid, now(), u["role"], u["name"], text))
    return {"ok": True}


# ---- rider
def rider_of(u):
    need(u, "rider")
    return q("SELECT * FROM riders WHERE id=?", (u["rider_id"],), one=True)


@app.get("/api/rider/home")
def rider_home(authorization: str | None = Header(None)):
    u = current_user(authorization)
    r = rider_of(u)
    offers = q("SELECT * FROM bookings WHERE status='OFFERED' AND offer_rider_id=?", (r["id"],))
    jobs = q(f"SELECT * FROM bookings WHERE rider_id=? AND status IN ({','.join('?' * len(ACTIVE_STATUSES))}) "
             "ORDER BY created", (r["id"], *ACTIVE_STATUSES))
    done = q("SELECT * FROM bookings WHERE rider_id=? AND status IN ('DELIVERED','REPORT_READY') ORDER BY updated "
             "DESC LIMIT 10", (r["id"],))
    ov = []
    for o in offers:
        v = booking_view(o, "rider")
        v["offer_left"] = max(0, round(o["offer_expires"] - now()))
        v["offer_dist_km"] = round(hav(r["lat"], r["lng"], o["lat"], o["lng"]), 1)
        ov.append(v)
    earn = r["km_today"] * r["rate"] if r["pay_type"] == "freelancer" else r["km_today"] * r["rate"]
    return {"rider": r, "offers": ov, "jobs": [booking_view(j, "rider") for j in jobs],
            "done": [booking_view(j, "rider") for j in done],
            "earnings": {"km": round(r["km_today"], 1), "rate": r["rate"], "pay_type": r["pay_type"],
                         "amount": round(earn), "jobs": r["jobs_done"]}}


@app.post("/api/rider/duty")
async def rider_duty(req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    r = rider_of(u)
    st = (await req.json()).get("status")
    if st not in ("available", "break", "offline"):
        raise HTTPException(400, "Unknown status")
    if st != "available" and active_jobs(r["id"]) and st == "offline":
        raise HTTPException(400, "Finish or hand back your active jobs before going offline")
    x("UPDATE riders SET status=?, stale=0, last_update=? WHERE id=?", (st, now(), r["id"]))
    return {"ok": True}


@app.post("/api/rider/offers/{bid}/{action}")
def rider_offer(bid: int, action: str, authorization: str | None = Header(None)):
    u = current_user(authorization)
    r = rider_of(u)
    b = q("SELECT * FROM bookings WHERE id=?", (bid,), one=True)
    if not b or b["status"] != "OFFERED" or b["offer_rider_id"] != r["id"]:
        raise HTTPException(400, "This offer has expired or moved to another rider")
    if action == "accept":
        upd(bid, status="ASSIGNED", rider_id=r["id"], offer_rider_id=None, offer_expires=None)
        event(bid, "rider", f"{r['name']} accepted the job")
        if b["type"] == "home":
            event(bid, "system", "App notification sent to patient: collector assigned, please confirm availability")
    elif action == "decline":
        dec = json.loads(b["declined"] or "[]") + [r["id"]]
        upd(bid, declined=json.dumps(dec), status="BOOKED", offer_rider_id=None)
        event(bid, "rider", f"{r['name']} declined; offering to next eligible rider")
        dispatch({"id": bid})
    else:
        raise HTTPException(400, "Unknown action")
    return {"ok": True}


@app.post("/api/rider/sos")
def rider_sos(authorization: str | None = Header(None)):
    u = current_user(authorization)
    r = rider_of(u)
    x("INSERT INTO alerts(ts,kind,text,rider_id) VALUES(?,?,?,?)",
      (now(), "sos", f"SOS from {r['name']} at {r['lat']:.4f}, {r['lng']:.4f}", r["id"]))
    return {"ok": True}


@app.post("/api/jobs/{bid}/action")
async def job_action(bid: int, req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    r = rider_of(u)
    b = q("SELECT * FROM bookings WHERE id=?", (bid,), one=True)
    if not b or b["rider_id"] != r["id"]:
        raise HTTPException(403, "Not your job")
    body = await req.json()
    a = body.get("action")
    st = b["status"]
    f = flags(b)
    if a in ("call_main", "call_alt"):
        if b["type"] != "home" or st not in ("ASSIGNED", "CONFIRMING", "UNREACHABLE"):
            raise HTTPException(400, "Confirmation is not needed now")
        res = body.get("result")
        which = "main" if a == "call_main" else "alternate"
        if res == "confirmed":
            upd(bid, status="CONFIRMED")
            event(bid, "rider", f"Masked call to {which} number: patient confirmed availability and address")
        else:
            f[a] = "no_answer"
            set_flags(bid, f)
            if a == "call_alt" or not b["contact_alt"]:
                upd(bid, status="UNREACHABLE")
                event(bid, "rider", f"Masked call to {which} number: no answer — booking kept pending for Admin")
            else:
                upd(bid, status="CONFIRMING")
                event(bid, "rider", f"Masked call to {which} number: no answer")
    elif a == "start_trip":
        if b["type"] == "home" and st != "CONFIRMED":
            raise HTTPException(400, "Confirm the patient’s availability before starting")
        if b["type"] == "transport" and st != "ASSIGNED":
            raise HTTPException(400, "Trip already started")
        upd(bid, status="EN_ROUTE")
        x("UPDATE riders SET status='busy' WHERE id=?", (r["id"],))
        event(bid, "rider", "Trip started" + (" to pickup" if b["type"] == "transport" else ""))
    elif a == "arrive":
        if st != "EN_ROUTE":
            raise HTTPException(400, "Start the trip first")
        d = hav(r["lat"], r["lng"], b["lat"], b["lng"]) * 1000
        if d > setting("geofence_m"):
            raise HTTPException(400, f"You are {d:.0f} m away. ‘Arrived’ works within {setting('geofence_m'):.0f} m "
                                     f"of the confirmed address.")
        upd(bid, status="ARRIVED")
        event(bid, "rider", f"Arrived at {'pickup' if b['type'] == 'transport' else 'address'} "
                            f"(geo-check passed, {d:.0f} m)")
    elif a == "verify":
        if st != "ARRIVED":
            raise HTTPException(400, "Mark arrival first")
        if str(body.get("code", "")).strip() != b["verify_code"]:
            event(bid, "rider", "Verification code did not match")
            raise HTTPException(400, "Code does not match. Ask the patient for the code shown in their app.")
        f["verified"] = True
        set_flags(bid, f)
        event(bid, "rider", "Collector identity verified with patient’s code")
    elif a == "collect":
        if st != "ARRIVED":
            raise HTTPException(400, "Mark arrival first")
        if b["type"] == "home" and not f.get("verified"):
            raise HTTPException(400, "Verify the patient’s code first")
        box = str(body.get("box_id", "")).strip().upper()
        tubes = int(body.get("tubes") or 0)
        if not box.startswith("BX-") or len(box) < 6:
            raise HTTPException(400, "Scan the box QR or type its ID, like BX-2210")
        if q("SELECT id FROM bookings WHERE box_id=? AND id!=?", (box, bid), one=True):
            raise HTTPException(400, f"{box} is already used on another booking")
        if tubes < 1:
            raise HTTPException(400, "Enter the tube or box count")
        extra = ""
        kw = {}
        if b["pay_method"] == "cash" and b["type"] == "home":
            if not body.get("cash_collected"):
                raise HTTPException(400, f"Collect ₹{b['amount']:,} cash and tick the box")
            kw["pay_status"] = "cash_collected"
            extra = f"; ₹{b['amount']:,} cash collected"
        tests = json.loads(b["tests"] or "[]")
        sla = min([t["sla_min"] for t in tests] or [int(setting("sla_minutes"))])
        upd(bid, status="COLLECTED", box_id=box, tubes=tubes, sla_deadline=now() + sla * 60, **kw)
        event(bid, "rider", f"Sample collected; box {box} sealed, {tubes} {'tubes' if b['type'] == 'home' else 'boxes'}"
                            f"{', photo saved' if b['photo'] else ''}{extra}. Lab deadline in {sla} min")
    elif a == "to_lab":
        if st != "COLLECTED":
            raise HTTPException(400, "Collect the sample first")
        upd(bid, status="TO_LAB")
        x("UPDATE riders SET status='busy' WHERE id=?", (r["id"],))
        lab = q("SELECT name FROM labs WHERE id=?", (b["lab_id"],), one=True)
        event(bid, "rider", f"Left for {lab['name']}")
    else:
        raise HTTPException(400, "Unknown action")
    return booking_view(q("SELECT * FROM bookings WHERE id=?", (bid,), one=True), "rider")


@app.post("/api/jobs/{bid}/photo")
async def job_photo(bid: int, file: UploadFile = File(...), authorization: str | None = Header(None)):
    u = current_user(authorization)
    r = rider_of(u)
    b = q("SELECT * FROM bookings WHERE id=?", (bid,), one=True)
    if not b or b["rider_id"] != r["id"]:
        raise HTTPException(403, "Not your job")
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(400, "Photo is too large (max 8 MB)")
    ext = (Path(file.filename or "x.jpg").suffix or ".jpg").lower()[:5]
    name = f"photo_{bid}_{secrets.token_hex(4)}{ext}"
    (UPLOADS / name).write_bytes(data)
    upd(bid, photo=name)
    event(bid, "rider", "Photo of sealed box saved")
    return {"photo": name}


# ---- lab
def lab_of(u):
    need(u, "lab")
    return q("SELECT * FROM labs WHERE id=?", (u["lab_id"],), one=True)


@app.get("/api/lab/home")
def lab_home(authorization: str | None = Header(None)):
    u = current_user(authorization)
    lab = lab_of(u)
    bks = q("SELECT * FROM bookings WHERE lab_id=? ORDER BY created DESC LIMIT 60", (lab["id"],))
    month = today_ist().strftime("%Y-%m")
    stmt = q("SELECT code, patient_name, amount, pay_method, pay_status, status, created FROM bookings WHERE lab_id=? "
             "AND type='home' AND status IN ('DELIVERED','REPORT_READY')", (lab["id"],))
    return {"lab": lab, "user": u, "bookings": [booking_view(b, "lab") for b in bks],
            "tests": q("SELECT * FROM tests WHERE lab_id=? ORDER BY name", (lab["id"],)),
            "clinics": q("SELECT * FROM clinics"), "statement": {"month": month, "rows": stmt,
                                                                   "total": sum(s["amount"] for s in stmt)}}


@app.post("/api/lab/tests")
async def lab_test_upsert(req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    lab = lab_of(u)
    b = await req.json()
    if b.get("id"):
        t = q("SELECT * FROM tests WHERE id=? AND lab_id=?", (b["id"], lab["id"]), one=True)
        if not t:
            raise HTTPException(404, "Test not found")
        x("UPDATE tests SET price=?, fasting=?, active=? WHERE id=?",
          (int(b.get("price", t["price"])), int(bool(b.get("fasting", t["fasting"]))), int(bool(b.get("active", 1))),
           t["id"]))
    else:
        if not (b.get("name") or "").strip() or int(b.get("price") or 0) <= 0:
            raise HTTPException(400, "Enter a test name and price")
        x("INSERT INTO tests(lab_id,name,price,fasting,sla_min) VALUES(?,?,?,?,240)",
          (lab["id"], b["name"].strip(), int(b["price"]), int(bool(b.get("fasting")))))
    return {"ok": True}


@app.post("/api/lab/receive")
async def lab_receive(req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    lab = lab_of(u)
    body = await req.json()
    box = str(body.get("box_id", "")).strip().upper()
    b = q("SELECT * FROM bookings WHERE box_id=?", (box,), one=True)
    if not b:
        raise HTTPException(404, f"No shipment found with box {box}")
    if b["lab_id"] != lab["id"]:
        raise HTTPException(403, f"{box} is addressed to another lab. Do not accept it.")
    if b["status"] != "TO_LAB":
        raise HTTPException(400, f"{box} is not on its way to the lab (status: {b['status']})")
    if not flags(b).get("at_lab"):
        r = q("SELECT * FROM riders WHERE id=?", (b["rider_id"],), one=True)
        d = hav(r["lat"], r["lng"], lab["lat"], lab["lng"])
        raise HTTPException(400, f"Rider is still {d:.1f} km away")
    if str(body.get("otp", "")).strip() != b["handover_otp"]:
        raise HTTPException(400, "Handover OTP does not match. Ask the rider for the OTP in their app.")
    tubes = int(body.get("tubes") or 0)
    mismatch = tubes != b["tubes"]
    t = now()
    on_time = b["sla_deadline"] is None or t <= b["sla_deadline"]
    upd(b["id"], status="DELIVERED", lab_tubes=tubes, delivered_at=t)
    unit = "tubes" if b["type"] == "home" else "boxes"
    event(b["id"], "lab", f"Received at {lab['name']} with OTP; count {'MISMATCH' if mismatch else 'matched'} "
                          f"(rider {b['tubes']}, lab {tubes} {unit}); {'on time' if on_time else 'after deadline'}")
    if mismatch:
        x("INSERT INTO alerts(ts,kind,text,booking_id,rider_id) VALUES(?,?,?,?,?)",
          (t, "mismatch", f"Count mismatch on {box} ({b['code']}): rider {b['tubes']}, lab {tubes}", b["id"],
           b["rider_id"]))
    r = q("SELECT * FROM riders WHERE id=?", (b["rider_id"],), one=True)
    left = active_jobs(r["id"])
    x("UPDATE riders SET jobs_done=jobs_done+1, status=? WHERE id=?", ("busy" if left else "available", r["id"]))
    return {"ok": True, "mismatch": mismatch, "code": b["code"], "on_time": on_time}


@app.post("/api/lab/bookings/{bid}/report")
async def lab_report(bid: int, file: UploadFile | None = File(None), sample: str = Form("0"),
                     authorization: str | None = Header(None)):
    u = current_user(authorization)
    lab_of(u)
    b = own_booking(u, bid)
    if b["status"] not in ("DELIVERED", "REPORT_READY") or b["type"] != "home":
        raise HTTPException(400, "Report can be uploaded after the sample is received")
    if file is not None and file.filename:
        data = await file.read()
        ext = (Path(file.filename).suffix or ".pdf").lower()[:5]
        name = f"report_{bid}_{secrets.token_hex(4)}{ext}"
        (UPLOADS / name).write_bytes(data)
    elif sample == "1":
        name = "sample"
    else:
        raise HTTPException(400, "Choose a file or use the sample report")
    upd(bid, status="REPORT_READY", report=name)
    event(bid, "lab", "Report uploaded; patient notified")
    return {"ok": True}


@app.post("/api/lab/pickup")
async def lab_pickup(req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    lab = lab_of(u)
    body = await req.json()
    c = q("SELECT * FROM clinics WHERE id=?", (body.get("clinic_id"),), one=True)
    if not c:
        raise HTTPException(400, "Choose a pickup point")
    boxes = max(1, int(body.get("boxes") or 1))
    vehicle = "Van" if body.get("vehicle") == "Van" else "Bike"
    deadline = max(30, int(body.get("deadline_min") or 120))
    rec = dict(code=next_code(), type="transport", vehicle=vehicle, patient_name=f"{c['name']} ({boxes} boxes)",
               lab_id=lab["id"], tests="[]", amount=0, addr=f"{c['name']}, {c['sector']}", sector=c["sector"],
               lat=c["lat"], lng=c["lng"], pickup_name=c["name"], boxes=boxes, slot_date=today_ist().isoformat(),
               slot="ASAP", status="BOOKED", pay_method="lab_billing", pay_status="billed",
               handover_otp=str(random.randint(1000, 9999)), created=now(), updated=now(),
               sla_deadline=now() + deadline * 60)
    bid = x(f"INSERT INTO bookings({','.join(rec.keys())}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))
    event(bid, "lab", f"Pickup requested by {lab['name']}: {boxes} boxes at {c['name']} ({vehicle}); "
                      f"deliver within {deadline} min")
    dispatch({"id": bid})
    return booking_view(q("SELECT * FROM bookings WHERE id=?", (bid,), one=True), "lab")


@app.get("/api/labels")
def box_labels(n: int = 12):
    used = {r["box_id"] for r in q("SELECT box_id FROM bookings WHERE box_id IS NOT NULL")}
    out, i = [], 2210
    while len(out) < min(max(n, 1), 48):
        bid = f"BX-{i}"
        if bid not in used:
            out.append(bid)
        i += 1
    return out


# ---- admin
def compute_alerts():
    t = now()
    out = []
    for r in q("SELECT * FROM riders WHERE status!='offline'"):
        mins = (t - (r["last_update"] or t)) / 60
        if mins >= 5:
            out.append({"kind": "stale", "level": "warn", "text": f"No new update from {r['name']} for "
                                                                   f"{int(mins)} min",
                        "sub": "Possible causes: network, phone restrictions or device issue", "rider_id": r["id"]})
    for b in q("SELECT * FROM bookings WHERE status IN ('COLLECTED','TO_LAB') AND sla_deadline IS NOT NULL"):
        left = (b["sla_deadline"] - t) / 60
        if left <= 30:
            out.append({"kind": "sla", "level": "warn" if left > 0 else "crit",
                        "text": (f"Box {b['box_id']}: {int(left)} min left to reach lab" if left > 0 else
                                 f"Box {b['box_id']} is {int(-left)} min past the lab deadline"),
                        "sub": f"{b['code']} · consider reassigning to a nearby rider", "booking_id": b["id"]})
    for b in q("SELECT * FROM bookings WHERE status='UNREACHABLE'"):
        out.append({"kind": "unreachable", "level": "warn", "text": f"Booking {b['code']} pending",
                    "sub": "Main and alternate numbers not reachable", "booking_id": b["id"]})
    for b in q("SELECT * FROM bookings WHERE pay_status='verifying'"):
        out.append({"kind": "payment", "level": "info", "text": f"UPI payment awaiting bank match · {b['code']}",
                    "sub": f"UTR {b['utr']} · ₹{b['amount']:,}", "booking_id": b["id"]})
    for b in q("SELECT * FROM bookings WHERE status='BOOKED'"):
        out.append({"kind": "norider", "level": "info", "text": f"{b['code']} waiting for a rider",
                    "sub": "No eligible rider free; assign manually", "booking_id": b["id"]})
    for a in q("SELECT * FROM alerts WHERE resolved=0 ORDER BY ts DESC"):
        out.insert(0, {"kind": a["kind"], "level": "crit" if a["kind"] in ("sos", "mismatch") else "warn",
                       "text": a["text"], "sub": datetime.fromtimestamp(a["ts"], IST).strftime("%I:%M %p"),
                       "alert_id": a["id"], "booking_id": a["booking_id"]})
    return out


@app.get("/api/admin/dashboard")
def admin_dash(authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "admin")
    start = datetime.combine(today_ist(), datetime.min.time(), IST).timestamp()
    bks = q("SELECT * FROM bookings WHERE created>=? OR status IN ('BOOKED','OFFERED','ASSIGNED','CONFIRMING',"
            "'CONFIRMED','UNREACHABLE','EN_ROUTE','ARRIVED','COLLECTED','TO_LAB','PAYMENT_PENDING') "
            "ORDER BY created DESC", (start,))
    home = [b for b in bks if b["type"] == "home" and b["status"] != "CANCELLED"]
    delivered = [b for b in bks if b["delivered_at"]]
    on_time = [b for b in delivered if not b["sla_deadline"] or b["delivered_at"] <= b["sla_deadline"]]
    riders = q("SELECT * FROM riders ORDER BY id")
    for r in riders:
        r["active_jobs"] = active_jobs(r["id"])
        r["mins_since"] = round((now() - (r["last_update"] or now())) / 60)
        r["earn"] = round(r["km_today"] * r["rate"])
    kpis = {"bookings_today": len(home), "completed": len([b for b in bks if b["status"] in ("DELIVERED",
                                                                                              "REPORT_READY")]),
            "in_transit": len([b for b in bks if b["status"] in ("COLLECTED", "TO_LAB")]),
            "pending_conf": len([b for b in bks if b["status"] in ("ASSIGNED", "CONFIRMING", "UNREACHABLE")]),
            "on_time_pct": round(100 * len(on_time) / len(delivered)) if delivered else 100,
            "revenue": sum(b["amount"] for b in home if b["pay_status"] in ("paid", "cash_collected")),
            "riders_on_duty": len([r for r in riders if r["status"] != "offline"])}
    return {"kpis": kpis, "alerts": compute_alerts(), "riders": riders, "labs": q("SELECT * FROM labs"),
            "bookings": [booking_view(b, "admin") for b in bks], "settings": {k: setting(k) for k in DEFAULT_SETTINGS},
            "sectors": q("SELECT * FROM sectors ORDER BY active DESC, name")}


@app.post("/api/admin/bookings/{bid}/assign")
async def admin_assign(bid: int, req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "admin")
    body = await req.json()
    b = q("SELECT * FROM bookings WHERE id=?", (bid,), one=True)
    r = q("SELECT * FROM riders WHERE id=?", (body.get("rider_id"),), one=True)
    if not b or not r:
        raise HTTPException(404, "Booking or rider not found")
    if b["status"] in ("DELIVERED", "REPORT_READY", "CANCELLED", "PAYMENT_PENDING"):
        raise HTTPException(400, "This booking cannot be reassigned now")
    if r["skill"] not in eligible_skills(b):
        raise HTTPException(400, f"{r['name']} is not eligible for this job type")
    old = b["rider_id"]
    keep = b["status"] if b["status"] in ("COLLECTED", "TO_LAB", "EN_ROUTE", "ARRIVED", "CONFIRMED") else "ASSIGNED"
    if keep == "EN_ROUTE" or keep == "ARRIVED":
        keep = "CONFIRMED" if b["type"] == "home" else "ASSIGNED"
    upd(bid, rider_id=r["id"], offer_rider_id=None, offer_expires=None, status=keep)
    if keep in ("COLLECTED", "TO_LAB"):
        # new rider picks up the box from the old rider's position
        oldr = q("SELECT * FROM riders WHERE id=?", (old,), one=True) if old else None
        if oldr:
            x("UPDATE riders SET lat=?, lng=? WHERE id=?", (oldr["lat"], oldr["lng"], r["id"]))
        upd(bid, status="TO_LAB")
        f = flags(b)
        f.pop("at_lab", None)
        set_flags(bid, f)
    event(bid, "admin", f"Admin {'re' if old else ''}assigned to {r['name']}")
    return {"ok": True}


@app.post("/api/admin/bookings/{bid}/approve-payment")
def admin_approve(bid: int, authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "admin")
    b = q("SELECT * FROM bookings WHERE id=?", (bid,), one=True)
    if not b or b["pay_status"] != "verifying":
        raise HTTPException(400, "Nothing to approve")
    upd(bid, pay_status="paid")
    event(bid, "admin", f"UPI UTR {b['utr']} matched with bank statement; marked Paid")
    return {"ok": True}


@app.post("/api/admin/bookings/{bid}/followup")
async def admin_followup(bid: int, req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "admin")
    body = await req.json()
    b = q("SELECT * FROM bookings WHERE id=?", (bid,), one=True)
    if not b or b["status"] != "UNREACHABLE":
        raise HTTPException(400, "Nothing to follow up")
    if body.get("result") == "confirmed":
        upd(bid, status="CONFIRMED")
        event(bid, "admin", "Admin reached the patient; availability confirmed")
    else:
        upd(bid, status="CANCELLED")
        event(bid, "admin", "Admin could not reach the patient; booking cancelled")
    return {"ok": True}


@app.post("/api/admin/alerts/{aid}/resolve")
def admin_resolve(aid: int, authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "admin")
    x("UPDATE alerts SET resolved=1 WHERE id=?", (aid,))
    return {"ok": True}


@app.post("/api/admin/riders/{rid}/status")
async def admin_rider_status(rid: int, req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "admin")
    st = (await req.json()).get("status")
    if st not in ("available", "break", "offline"):
        raise HTTPException(400, "Unknown status")
    x("UPDATE riders SET status=?, stale=0, last_update=? WHERE id=?", (st, now(), rid))
    return {"ok": True}


@app.post("/api/admin/settings")
async def admin_settings(req: Request, authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "admin")
    body = await req.json()
    for k, v in (body.get("settings") or {}).items():
        if k in DEFAULT_SETTINGS:
            x("INSERT OR REPLACE INTO settings VALUES(?,?)", (k, str(float(v))))
    for name, active in (body.get("sectors") or {}).items():
        x("UPDATE sectors SET active=? WHERE name=?", (1 if active else 0, name))
    return {"ok": True}


@app.get("/api/admin/summary")
def admin_summary(authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "admin")
    d = admin_dash(authorization)
    k = d["kpis"]
    lines = [f"Today so far: {k['bookings_today']} home-collection bookings, {k['completed']} samples delivered "
             f"to labs, {k['in_transit']} in transit.",
             f"On-time delivery to labs: {k['on_time_pct']}%. Collected revenue: ₹{k['revenue']:,}.",
             f"{k['riders_on_duty']} riders on duty; {k['pending_conf']} bookings waiting for patient confirmation."]
    for a in d["alerts"][:4]:
        lines.append("Needs attention: " + a["text"] + ".")
    top = sorted(d["riders"], key=lambda r: -r["jobs_done"])[:1]
    if top:
        lines.append(f"Most jobs today: {top[0]['name']} ({top[0]['jobs_done']} jobs, {top[0]['km_today']:.1f} km).")
    return {"text": " ".join(lines), "generated": datetime.now(IST).strftime("%d %b, %I:%M %p")}


@app.post("/api/admin/reset")
def admin_reset(authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "admin")
    with LOCK:
        for tname in ["settings", "users", "sessions", "otps", "sectors", "labs", "clinics", "tests", "riders",
                      "members", "addresses", "bookings", "events", "messages", "alerts"]:
            conn.execute(f"DROP TABLE IF EXISTS {tname}")
        conn.commit()
    seed()
    return {"ok": True}


# ---- distributor
@app.get("/api/distributor/home")
def dist_home(authorization: str | None = Header(None)):
    u = current_user(authorization)
    need(u, "distributor")
    rows = q("SELECT * FROM bookings WHERE type='transport' ORDER BY created DESC")
    return {"user": u, "orders": [booking_view(b, "lab") for b in rows]}


# ---- files and report
@app.get("/uploads/{name}")
def get_upload(name: str):
    p = (UPLOADS / Path(name).name)
    if not p.exists():
        raise HTTPException(404, "File not found")
    return FileResponse(p)


@app.get("/report/{code}", response_class=HTMLResponse)
def report_page(code: str):
    b = q("SELECT * FROM bookings WHERE code=?", (code,), one=True)
    if not b or not b["report"]:
        raise HTTPException(404, "Report not ready")
    if b["report"] != "sample":
        return FileResponse(UPLOADS / b["report"])
    lab = q("SELECT * FROM labs WHERE id=?", (b["lab_id"],), one=True)
    rnd = random.Random(b["id"])
    rows = ""
    ref = {"Lipid Profile": [("Total cholesterol", "mg/dL", 140, 230, "< 200"), ("HDL", "mg/dL", 38, 62, "> 40"),
                             ("LDL", "mg/dL", 80, 150, "< 130"), ("Triglycerides", "mg/dL", 90, 190, "< 150")],
           "HbA1c": [("HbA1c", "%", 5.0, 6.6, "4.0 – 5.6")],
           "Complete Blood Count (CBC)": [("Haemoglobin", "g/dL", 11.5, 15.5, "12 – 16"),
                                          ("WBC", "10³/µL", 4.5, 10.5, "4 – 11"),
                                          ("Platelets", "10³/µL", 160, 380, "150 – 410")]}
    for t in json.loads(b["tests"] or "[]"):
        for name, unit, lo, hi, rr in ref.get(t["name"], [(t["name"], "", 1, 1, "See lab note")]):
            val = round(rnd.uniform(lo, hi), 1) if hi != lo else "Normal"
            rows += f"<tr><td>{t['name']}</td><td>{name}</td><td><b>{val}</b> {unit}</td><td>{rr}</td></tr>"
    when = datetime.fromtimestamp(b["delivered_at"] or now(), IST).strftime("%d %b %Y, %I:%M %p")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Report {code}</title>
<style>body{{font-family:Inter,Arial,sans-serif;max-width:760px;margin:30px auto;color:#1C2430;padding:0 16px}}
h1{{color:#0E5E6F;margin:0}}table{{width:100%;border-collapse:collapse;margin-top:16px}}td,th{{padding:8px;
border-bottom:1px solid #D5DDE3;text-align:left;font-size:14px}}th{{background:#E8F2F4;color:#0E5E6F}}
.demo{{background:#FDEEDC;color:#9A3412;padding:8px 12px;border-radius:8px;font-size:13px;margin:14px 0}}</style>
</head><body><h1>{lab['name']}</h1><div>{lab['address']}</div>
<div class="demo">Sample report generated for the GGN demo. Values are random and not medical results.</div>
<p><b>Patient:</b> {b['patient_name']} &nbsp; <b>Booking:</b> {code} &nbsp; <b>Box:</b> {b['box_id']}<br>
<b>Sample received:</b> {when}</p>
<table><tr><th>Test</th><th>Parameter</th><th>Result</th><th>Reference</th></tr>{rows}</table>
<p style="margin-top:24px;font-size:13px;color:#5B6573">Delivered through GGN Medicine Delivery System · chain of custody
verified with box QR and handover OTP.</p><button onclick="print()">Print / Save PDF</button></body></html>"""


app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")


@app.get("/", response_class=HTMLResponse)
def index():
    return FileResponse(BASE / "static" / "index.html")
