"""SQLite storage. One file, WAL mode, a single process lock — enough for one city at this scale.

To move to PostgreSQL later, only q()/x()/many() and the schema here need changing.
"""
import json
import sqlite3
import threading
import time

from .config import DB_PATH

LOCK = threading.RLock()
conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
conn.row_factory = sqlite3.Row
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("PRAGMA synchronous=NORMAL")
conn.execute("PRAGMA foreign_keys=OFF")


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


def many(sql, rows):
    with LOCK:
        conn.executemany(sql, rows)
        conn.commit()


def insert(table, rec):
    cols = ",".join(rec.keys())
    return x(f"INSERT INTO {table}({cols}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))


def update(table, rid, **kw):
    if not kw:
        return
    cols = ", ".join(f"{k}=?" for k in kw)
    x(f"UPDATE {table} SET {cols} WHERE id=?", (*kw.values(), rid))


def now():
    return time.time()


def jl(s, default=None):
    try:
        return json.loads(s) if s else (default if default is not None else [])
    except Exception:
        return default if default is not None else []


SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, role TEXT, name TEXT, phone TEXT UNIQUE, lab_id INTEGER,
  rider_id INTEGER, dist_id INTEGER, title TEXT, staff_role TEXT DEFAULT '', email TEXT DEFAULT '',
  active INTEGER DEFAULT 1, lang TEXT DEFAULT 'en', created REAL, notify_email INTEGER DEFAULT 1,
  deleted INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER, created REAL, last_seen REAL);
CREATE TABLE IF NOT EXISTS otps(phone TEXT PRIMARY KEY, otp_hash TEXT, created REAL, attempts INTEGER DEFAULT 0,
  sends INTEGER DEFAULT 0, window_start REAL);
CREATE TABLE IF NOT EXISTS areas(name TEXT PRIMARY KEY, lat REAL, lng REAL);
CREATE TABLE IF NOT EXISTS territories(id TEXT PRIMARY KEY, name TEXT, color TEXT, rider_id INTEGER,
  second_rider_id INTEGER, peak_start TEXT DEFAULT '07:00', peak_end TEXT DEFAULT '10:00', active INTEGER DEFAULT 1,
  sort INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS zones(id TEXT PRIMARY KEY, q INTEGER, r INTEGER, name TEXT, lat REAL, lng REAL,
  active INTEGER DEFAULT 1, territory_id TEXT, created REAL);
CREATE TABLE IF NOT EXISTS labs(id INTEGER PRIMARY KEY, name TEXT, sector TEXT, address TEXT, lat REAL, lng REAL,
  phone TEXT DEFAULT '', commission_pct REAL DEFAULT 15, accreditation TEXT DEFAULT '', active INTEGER DEFAULT 1,
  email TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS clinics(id INTEGER PRIMARY KEY, name TEXT, sector TEXT, lat REAL, lng REAL,
  phone TEXT DEFAULT '', active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS tests(id INTEGER PRIMARY KEY, lab_id INTEGER, name TEXT, price INTEGER, fasting INTEGER,
  sla_min INTEGER, active INTEGER DEFAULT 1, category TEXT DEFAULT 'Test', is_package INTEGER DEFAULT 0,
  includes TEXT DEFAULT '', mrp INTEGER DEFAULT 0, tubes INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS riders(id INTEGER PRIMARY KEY, name TEXT, phone TEXT, skill TEXT, vehicle TEXT,
  vehicle_no TEXT DEFAULT '', pay_type TEXT, rate REAL, per_job REAL DEFAULT 0, status TEXT, lat REAL, lng REAL,
  last_update REAL, km_today REAL DEFAULT 0, jobs_done INTEGER DEFAULT 0, rating REAL DEFAULT 4.7,
  stale INTEGER DEFAULT 0, territory_id TEXT, kyc_status TEXT DEFAULT 'approved', docs TEXT DEFAULT '{}',
  joined REAL, active INTEGER DEFAULT 1, gps_mode TEXT DEFAULT 'sim', base_lat REAL, base_lng REAL,
  can_deliver INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS rider_apps(id INTEGER PRIMARY KEY, name TEXT, phone TEXT, skill TEXT, vehicle TEXT,
  vehicle_no TEXT, area TEXT, docs TEXT DEFAULT '{}', status TEXT DEFAULT 'pending', note TEXT DEFAULT '',
  created REAL);
CREATE TABLE IF NOT EXISTS members(id INTEGER PRIMARY KEY, user_id INTEGER, name TEXT, relation TEXT, age INTEGER,
  gender TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS addresses(id INTEGER PRIMARY KEY, user_id INTEGER, label TEXT, house TEXT, floor TEXT,
  landmark TEXT, sector TEXT, lat REAL, lng REAL, zone_id TEXT);
CREATE TABLE IF NOT EXISTS distributors(id INTEGER PRIMARY KEY, name TEXT, address TEXT, sector TEXT, lat REAL,
  lng REAL, phone TEXT DEFAULT '', gst TEXT DEFAULT '', active INTEGER DEFAULT 1, fee_base REAL DEFAULT 60,
  fee_per_km REAL DEFAULT 8, cold_fee REAL DEFAULT 40, retail INTEGER DEFAULT 0, email TEXT DEFAULT '',
  drug_licence TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS recipients(id INTEGER PRIMARY KEY, dist_id INTEGER, name TEXT, kind TEXT, contact TEXT,
  phone TEXT, address TEXT, sector TEXT, lat REAL, lng REAL, zone_id TEXT, gst TEXT DEFAULT '',
  active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, dist_id INTEGER, name TEXT, pack TEXT,
  cold_chain INTEGER DEFAULT 0, mrp REAL DEFAULT 0, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, code TEXT UNIQUE, type TEXT, vehicle TEXT,
  user_id INTEGER, member_id INTEGER, patient_name TEXT, lab_id INTEGER, tests TEXT, amount INTEGER,
  tests_total INTEGER DEFAULT 0, collection_fee INTEGER DEFAULT 0, discount INTEGER DEFAULT 0, coupon TEXT,
  addr TEXT, sector TEXT, zone_id TEXT, lat REAL, lng REAL, drop_name TEXT, drop_addr TEXT, drop_lat REAL,
  drop_lng REAL, contact_main TEXT, contact_alt TEXT, pickup_name TEXT, boxes INTEGER, slot_date TEXT, slot TEXT,
  status TEXT, pay_method TEXT, pay_status TEXT, utr TEXT, rp_order TEXT, rp_payment TEXT, rider_id INTEGER,
  offer_rider_id INTEGER, offer_expires REAL, offer_tier INTEGER, declined TEXT DEFAULT '[]', verify_code TEXT,
  handover_otp TEXT, pod_otp TEXT, box_id TEXT, tubes INTEGER, lab_tubes INTEGER, photo TEXT, pod_photo TEXT,
  pod_name TEXT, sla_deadline REAL, assigned_at REAL, collected_at REAL, delivered_at REAL, report TEXT,
  report_at REAL, rating INTEGER, feedback TEXT, created REAL, updated REAL, flags TEXT DEFAULT '{}',
  dist_id INTEGER, recipient_id INTEGER, subtype TEXT DEFAULT '', items TEXT DEFAULT '[]',
  cold_chain INTEGER DEFAULT 0, cod_amount INTEGER DEFAULT 0, cod_status TEXT DEFAULT '', invoice_no TEXT,
  invoice_value INTEGER DEFAULT 0, attempt INTEGER DEFAULT 1, fail_reason TEXT, delivery_fee INTEGER DEFAULT 0,
  prescription TEXT, parent_id INTEGER, recollect_reason TEXT, refund_status TEXT DEFAULT '',
  refund_amount INTEGER DEFAULT 0, report_token TEXT, track_token TEXT, rider_km REAL DEFAULT 0,
  rider_pay REAL DEFAULT 0, payout_id INTEGER, cash_amount INTEGER DEFAULT 0, cash_settled INTEGER DEFAULT 0,
  remit_id INTEGER, notes TEXT DEFAULT '', cancel_reason TEXT DEFAULT '', med_order_id INTEGER);
CREATE INDEX IF NOT EXISTS ix_b_status ON bookings(status);
CREATE INDEX IF NOT EXISTS ix_b_user ON bookings(user_id);
CREATE INDEX IF NOT EXISTS ix_b_rider ON bookings(rider_id);
CREATE INDEX IF NOT EXISTS ix_b_lab ON bookings(lab_id);
CREATE INDEX IF NOT EXISTS ix_b_dist ON bookings(dist_id);
CREATE INDEX IF NOT EXISTS ix_b_created ON bookings(created);
CREATE INDEX IF NOT EXISTS ix_b_slot ON bookings(slot_date, slot, zone_id);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, booking_id INTEGER, ts REAL, actor TEXT, text TEXT);
CREATE INDEX IF NOT EXISTS ix_e_b ON events(booking_id);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, booking_id INTEGER, ts REAL, sender TEXT, name TEXT,
  text TEXT);
CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY, ts REAL, kind TEXT, text TEXT, booking_id INTEGER,
  rider_id INTEGER, resolved INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, user_id INTEGER, ts REAL, title TEXT, body TEXT,
  link TEXT, read INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_n_u ON notifications(user_id, read);
CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY, ts REAL, channel TEXT, to_phone TEXT, kind TEXT,
  body TEXT, status TEXT, provider_ref TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS coupons(code TEXT PRIMARY KEY, kind TEXT, value REAL, min_order INTEGER DEFAULT 0,
  max_discount INTEGER DEFAULT 0, valid_till TEXT, usage_limit INTEGER DEFAULT 0, used INTEGER DEFAULT 0,
  active INTEGER DEFAULT 1, note TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS payouts(id INTEGER PRIMARY KEY, rider_id INTEGER, created REAL, period_from REAL,
  period_to REAL, jobs INTEGER, km REAL, earned REAL, cash_adjusted REAL, net REAL, status TEXT, paid_at REAL,
  ref TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS cash_deposits(id INTEGER PRIMARY KEY, rider_id INTEGER, ts REAL, amount REAL,
  method TEXT, ref TEXT, admin TEXT);
CREATE TABLE IF NOT EXISTS settlements(id INTEGER PRIMARY KEY, lab_id INTEGER, month TEXT, collections INTEGER,
  gross REAL, commission REAL, net REAL, status TEXT, paid_at REAL, ref TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS remittances(id INTEGER PRIMARY KEY, dist_id INTEGER, ts REAL, orders INTEGER,
  cod REAL, fees REAL, net REAL, ref TEXT, admin TEXT);
CREATE TABLE IF NOT EXISTS mail_log(id INTEGER PRIMARY KEY, ts REAL, to_addr TEXT, subject TEXT, kind TEXT,
  html TEXT, status TEXT, error TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS med_orders(id INTEGER PRIMARY KEY, code TEXT UNIQUE, user_id INTEGER, member_id INTEGER,
  patient_name TEXT, address_id INTEGER, addr TEXT, sector TEXT, lat REAL, lng REAL, zone_id TEXT, phone TEXT,
  dist_id INTEGER, rx TEXT DEFAULT '[]', request TEXT DEFAULT '', items TEXT DEFAULT '[]', subtotal INTEGER DEFAULT 0,
  discount INTEGER DEFAULT 0, delivery_fee INTEGER DEFAULT 0, total INTEGER DEFAULT 0, status TEXT,
  pharmacist_note TEXT DEFAULT '', reject_reason TEXT DEFAULT '', pay_method TEXT DEFAULT '',
  pay_status TEXT DEFAULT '', utr TEXT DEFAULT '', rp_order TEXT DEFAULT '', rp_payment TEXT DEFAULT '',
  booking_id INTEGER, cold_chain INTEGER DEFAULT 0, created REAL, quoted_at REAL, approved_at REAL,
  delivered_at REAL, updated REAL);
CREATE INDEX IF NOT EXISTS ix_mo_user ON med_orders(user_id);
CREATE INDEX IF NOT EXISTS ix_mo_dist ON med_orders(dist_id, status);
CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, code TEXT UNIQUE, user_id INTEGER, role TEXT,
  name TEXT, category TEXT, subject TEXT, ref TEXT DEFAULT '', status TEXT DEFAULT 'open', priority TEXT DEFAULT
  'normal', created REAL, updated REAL, unread_user INTEGER DEFAULT 0, unread_staff INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS ticket_msgs(id INTEGER PRIMARY KEY, ticket_id INTEGER, ts REAL, by_staff INTEGER,
  name TEXT, text TEXT, file TEXT DEFAULT '');
CREATE INDEX IF NOT EXISTS ix_tm_t ON ticket_msgs(ticket_id);
CREATE TABLE IF NOT EXISTS enquiries(id INTEGER PRIMARY KEY, ts REAL, kind TEXT, name TEXT, phone TEXT,
  email TEXT, org TEXT DEFAULT '', area TEXT DEFAULT '', message TEXT, status TEXT DEFAULT 'new', note TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts REAL, user_id INTEGER, user_name TEXT, action TEXT,
  detail TEXT);
CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY, booking_id INTEGER, user_id INTEGER, member_id INTEGER,
  patient_name TEXT, key TEXT, name TEXT, value REAL, unit TEXT, low REAL, high REAL, flag TEXT, ts REAL);
CREATE INDEX IF NOT EXISTS ix_res_person ON results(user_id, member_id, key, ts);
CREATE INDEX IF NOT EXISTS ix_res_b ON results(booking_id);
CREATE TABLE IF NOT EXISTS vitals(id INTEGER PRIMARY KEY, user_id INTEGER, member_id INTEGER, kind TEXT, v1 REAL,
  v2 REAL, note TEXT DEFAULT '', ts REAL);
CREATE INDEX IF NOT EXISTS ix_vit ON vitals(user_id, member_id, kind, ts);
CREATE TABLE IF NOT EXISTS shares(token TEXT PRIMARY KEY, booking_id INTEGER, user_id INTEGER, created REAL,
  expires REAL, views INTEGER DEFAULT 0, revoked INTEGER DEFAULT 0, last_view REAL);
CREATE TABLE IF NOT EXISTS consults(id INTEGER PRIMARY KEY, code TEXT UNIQUE, user_id INTEGER, booking_id INTEGER,
  member_id INTEGER, patient_name TEXT, phone TEXT, pref TEXT, question TEXT, status TEXT DEFAULT 'requested',
  doctor TEXT DEFAULT '', slot_ts REAL, notes TEXT DEFAULT '', created REAL, updated REAL);
CREATE TABLE IF NOT EXISTS wallet_tx(id INTEGER PRIMARY KEY, user_id INTEGER, ts REAL, amount INTEGER, kind TEXT,
  note TEXT, ref TEXT DEFAULT '');
CREATE INDEX IF NOT EXISTS ix_wal ON wallet_tx(user_id);
CREATE TABLE IF NOT EXISTS reminders_sent(key TEXT PRIMARY KEY, ts REAL);
CREATE TABLE IF NOT EXISTS partner_subs(id INTEGER PRIMARY KEY, kind TEXT, ref_id INTEGER, months INTEGER,
  amount INTEGER, start REAL, end REAL, method TEXT DEFAULT '', status TEXT DEFAULT 'paid', note TEXT DEFAULT '',
  created REAL);
CREATE TABLE IF NOT EXISTS b2b_orders(id INTEGER PRIMARY KEY, code TEXT UNIQUE, shop_id INTEGER, dist_id INTEGER,
  items TEXT DEFAULT '[]', total INTEGER DEFAULT 0, status TEXT, note TEXT DEFAULT '', reply TEXT DEFAULT '',
  pay_method TEXT DEFAULT 'cod', booking_id INTEGER, created REAL, updated REAL);
CREATE TABLE IF NOT EXISTS med_msgs(id INTEGER PRIMARY KEY, order_id INTEGER, ts REAL, sender TEXT, name TEXT,
  text TEXT, photo TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS staff(id INTEGER PRIMARY KEY, name TEXT, phone TEXT, email TEXT DEFAULT '',
  designation TEXT, dept TEXT DEFAULT '', joined TEXT, salary INTEGER DEFAULT 0, basic_pct INTEGER DEFAULT 50,
  pf INTEGER DEFAULT 1, esi INTEGER DEFAULT 1, insurance TEXT DEFAULT '', leaves_year INTEGER DEFAULT 18,
  user_id INTEGER, address TEXT DEFAULT '', bank TEXT DEFAULT '', pan TEXT DEFAULT '', uan TEXT DEFAULT '',
  active INTEGER DEFAULT 1, notes TEXT DEFAULT '', created REAL);
CREATE TABLE IF NOT EXISTS staff_leaves(id INTEGER PRIMARY KEY, staff_id INTEGER, start TEXT, end TEXT, days REAL,
  kind TEXT, note TEXT DEFAULT '', status TEXT DEFAULT 'approved', created REAL);
CREATE TABLE IF NOT EXISTS salary_slips(id INTEGER PRIMARY KEY, staff_id INTEGER, month TEXT, days INTEGER,
  paid_days REAL, gross INTEGER, basic INTEGER, pf INTEGER, esi INTEGER, pt INTEGER DEFAULT 0, other INTEGER DEFAULT 0,
  net INTEGER, employer_pf INTEGER DEFAULT 0, employer_esi INTEGER DEFAULT 0, status TEXT DEFAULT 'draft',
  paid_at REAL, created REAL, UNIQUE(staff_id, month));
CREATE TABLE IF NOT EXISTS partner_apps(id INTEGER PRIMARY KEY, kind TEXT, org TEXT, contact TEXT, phone TEXT,
  email TEXT DEFAULT '', address TEXT DEFAULT '', lat REAL, lng REAL, sector TEXT DEFAULT '', licence TEXT DEFAULT '',
  note TEXT DEFAULT '', status TEXT DEFAULT 'pending', created REAL, decided REAL, decided_by INTEGER,
  partner_id INTEGER, user_id INTEGER, reason TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS rider_credits(id INTEGER PRIMARY KEY, rider_id INTEGER, booking_id INTEGER, ts REAL,
  km REAL DEFAULT 0, amount REAL DEFAULT 0, note TEXT DEFAULT '', payout_id INTEGER);
CREATE TABLE IF NOT EXISTS site_cities(id INTEGER PRIMARY KEY, name TEXT, state TEXT DEFAULT '', lat REAL, lng REAL,
  status TEXT DEFAULT 'served', since TEXT DEFAULT '', customers INTEGER DEFAULT 0, samples INTEGER DEFAULT 0,
  deliveries INTEGER DEFAULT 0, partners INTEGER DEFAULT 0, note TEXT DEFAULT '', sample INTEGER DEFAULT 0,
  show INTEGER DEFAULT 1, sort INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS site_reviews(id INTEGER PRIMARY KEY, kind TEXT, name TEXT, place TEXT DEFAULT '',
  quote TEXT DEFAULT '', stars INTEGER DEFAULT 5, video_url TEXT DEFAULT '', sample INTEGER DEFAULT 0,
  show INTEGER DEFAULT 1, sort INTEGER DEFAULT 0, created REAL);
"""

TABLES = ["settings", "users", "sessions", "otps", "areas", "territories", "zones", "labs", "clinics", "tests",
          "riders", "rider_apps", "members", "addresses", "distributors", "recipients", "products", "bookings",
          "events", "messages", "alerts", "notifications", "outbox", "coupons", "payouts", "cash_deposits",
          "settlements", "remittances", "audit", "mail_log", "med_orders", "tickets", "ticket_msgs", "enquiries",
          "results", "vitals", "shares", "consults", "wallet_tx", "reminders_sent", "partner_subs", "b2b_orders",
          "med_msgs", "staff", "staff_leaves", "salary_slips", "partner_apps", "rider_credits"]
# site_cities and site_reviews are left out on purpose: a demo reset keeps the figures and reviews Admin entered.

# Columns added after the first release. migrate() adds any that an older database is missing.
MIGRATIONS = [("rider_apps", "email", "TEXT DEFAULT ''"), ("users", "profile_of", "INTEGER"), ("users", "notify_email", "INTEGER DEFAULT 1"), ("users", "deleted", "INTEGER DEFAULT 0"),
              ("labs", "email", "TEXT DEFAULT ''"), ("distributors", "retail", "INTEGER DEFAULT 0"),
              ("distributors", "email", "TEXT DEFAULT ''"), ("distributors", "drug_licence", "TEXT DEFAULT ''"),
              ("bookings", "med_order_id", "INTEGER"), ("users", "ref_code", "TEXT"),
              ("users", "referred_by", "INTEGER"), ("users", "ref_rewarded", "INTEGER DEFAULT 0"),
              ("bookings", "wallet_used", "INTEGER DEFAULT 0"), ("med_orders", "refill_days", "INTEGER DEFAULT 0"),
              ("med_orders", "refill_due", "TEXT DEFAULT ''"), ("med_orders", "refill_notified", "INTEGER DEFAULT 0"),
              ("med_orders", "reorder_of", "INTEGER"),
              # v5
              ("users", "password_hash", "TEXT DEFAULT ''"), ("users", "clinic_id", "INTEGER"),
              ("users", "welcome_given", "INTEGER DEFAULT 0"),
              ("labs", "featured", "INTEGER DEFAULT 0"), ("labs", "chain", "TEXT DEFAULT ''"),
              ("labs", "valid_until", "REAL"), ("labs", "main", "INTEGER DEFAULT 0"),
              ("clinics", "default_lab_id", "INTEGER"), ("clinics", "chain", "TEXT DEFAULT ''"),
              ("clinics", "email", "TEXT DEFAULT ''"), ("clinics", "address", "TEXT DEFAULT ''"),
              ("clinics", "valid_until", "REAL"), ("clinics", "doctor", "TEXT DEFAULT ''"),
              ("distributors", "discount_pct", "REAL DEFAULT 0"), ("distributors", "featured", "INTEGER DEFAULT 0"),
              ("distributors", "valid_until", "REAL"),
              ("products", "rate", "REAL DEFAULT 0"), ("products", "stock", "INTEGER DEFAULT 0"),
              ("tests", "no_wallet", "INTEGER DEFAULT 0"),
              ("bookings", "lab_rating", "INTEGER"), ("bookings", "pay_now_off", "INTEGER DEFAULT 0"),
              ("bookings", "cancel_fee", "INTEGER DEFAULT 0"), ("bookings", "drop_by", "REAL"),
              ("bookings", "clinic_id", "INTEGER"),
              ("med_orders", "rating", "INTEGER"), ("med_orders", "rider_rating", "INTEGER"),
              ("med_orders", "feedback", "TEXT DEFAULT ''"), ("med_orders", "wallet_used", "INTEGER DEFAULT 0"),
              ("med_orders", "sub_active", "INTEGER DEFAULT 0"), ("med_orders", "sub_next", "TEXT DEFAULT ''"),
              ("med_orders", "bill_photo", "TEXT DEFAULT ''"),
              ("members", "phone", "TEXT DEFAULT ''"), ("members", "email", "TEXT DEFAULT ''"),
              ("members", "send_reports", "INTEGER DEFAULT 1"),
              ("med_orders", "group_id", "INTEGER"), ("med_orders", "auto_next", "INTEGER DEFAULT 0"),
              ("med_orders", "expires_at", "REAL"), ("med_orders", "km", "REAL"),
              ("distributors", "open_time", "TEXT DEFAULT '09:00'"), ("distributors", "close_time", "TEXT DEFAULT '22:00'"),
              ("distributors", "always_open", "INTEGER DEFAULT 0"), ("distributors", "online", "INTEGER DEFAULT 1"),
              ("clinics", "added_by_lab", "INTEGER"), ("clinics", "status", "TEXT DEFAULT 'active'"),
              ("clinics", "loc_token", "TEXT"), ("clinics", "loc_set", "INTEGER DEFAULT 1"),
              ("recipients", "loc_token", "TEXT"), ("recipients", "loc_set", "INTEGER DEFAULT 1"),
              # cash stays with the rider who took it, even when the sample or parcel moves to another rider
              ("bookings", "cash_rider_id", "INTEGER"),
              # samples a clinic said it is sending; `tubes` becomes the box count when the rider picks them up
              ("bookings", "samples", "INTEGER")]

DEFAULT_SETTINGS = {
    "slot_capacity": "2",        # visits per rider per slot (territory capacity = riders × this)
    "offer_window": "45",        # seconds a rider has to accept an offer
    "sla_minutes": "120",
    "sim_speed": "12",
    "geofence_m": "150",
    "max_jobs": "3",             # active jobs one rider may hold
    "collection_fee": "49",
    "free_above": "999",
    "delivery_base": "60",
    "delivery_per_km": "8",
    "delivery_cold_fee": "40",
    "per_job_incentive": "15",
    "pickup_fee": "150",         # charged to a lab for each clinic-to-lab pickup
    "wider_fallback": "1",       # after neighbouring territories, try every other free rider before alerting Admin
    "direct_calls": "0",         # until masked calling is connected: rider and customer may phone each other directly
    "med_delivery_fee": "40",    # patient medicine orders: flat delivery fee
    "med_free_above": "0",       # ... free above this order value (0 = always charged)
    "med_fee_base": "20",        # medicine delivery: base charge
    "med_fee_per_km": "10",      # ... plus this per road km from the shop
    "med_fee_min": "30",         # ... never less than this
    "med_night_extra": "50",     # extra after 22:00 and before 06:00
    "med_peak_extra": "20",      # extra 17:00–19:30 (evening traffic)
    "med_reply_min": "20",       # a shop that does not answer in this many minutes is skipped
    "med_max_shops": "1",        # shops a patient asks at a time (one, then auto or manual if it cannot fill it)
    "reminder_hour": "19",       # IST hour for the evening-before fasting reminder
    "welcome_bonus": "500",      # wallet credit for every new patient account (used only under the wallet rules)
    "referral_reward": "500",    # credit to the referrer when the friend completes a first order
    "referral_welcome": "500",   # credit to the friend (with a referral code) on that first completed order
    "wallet_max_pct": "10",      # share of an order that wallet credit can pay
    "wallet_min_order": "500",   # wallet credit works only on orders of at least this value
    "wallet_on_meds": "1",       # wallet credit can pay for medicine orders
    "wallet_excluded_meds": "",  # comma-separated medicine names (or parts) the wallet never pays for
    "pay_now_off": "50",         # discount for paying online when booking a home collection
    "door_cancel_fee": "100",    # visit charge when a booking is cancelled after the collector has set out
    "drop_rounds": "08:00,10:00,12:00,14:00,16:00,18:00,20:00,22:00",  # lab drop times (IST)
    "trial_days": "7",           # free days for a new partner (lab, clinic, distributor, shop)
    "sub_lab": "2999",           # partner subscription, ₹ per month, by kind
    "sub_clinic": "999",
    "sub_distributor": "1999",
    "sub_shop": "799",
    "sub_6m_off_pct": "10",      # discount on 6-month plans
    "location_required": "1",    # the app asks for location before anything else
    "temp_min": "2",             # sample cool-box range (°C); readings outside it raise an alert
    "temp_max": "8",
    "counters_day": "",
}


def setting(key):
    r = q("SELECT value FROM settings WHERE key=?", (key,), one=True)
    v = r["value"] if r else DEFAULT_SETTINGS.get(key, "0")
    try:
        return float(v)
    except (TypeError, ValueError):
        return v


def setting_raw(key):
    r = q("SELECT value FROM settings WHERE key=?", (key,), one=True)
    return r["value"] if r else DEFAULT_SETTINGS.get(key, "")


def set_setting(key, value):
    x("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, str(value)))


def create_schema():
    with LOCK:
        conn.executescript(SCHEMA)
        for table, col, decl in MIGRATIONS:
            have = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
            if col not in have:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
        conn.execute("UPDATE bookings SET cash_rider_id=rider_id WHERE cash_amount>0 AND cash_rider_id IS NULL")
        conn.commit()


def drop_all():
    with LOCK:
        for t in TABLES:
            conn.execute(f"DROP TABLE IF EXISTS {t}")
        conn.commit()


def audit(user, action, detail=""):
    x("INSERT INTO audit(ts,user_id,user_name,action,detail) VALUES(?,?,?,?,?)",
      (now(), user["id"] if user else None, user["name"] if user else "system", action, detail[:500]))
