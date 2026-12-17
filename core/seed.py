"""Starting data: Gurugram zones and the 5-rider plan, labs, tests, riders, a distributor, 30 days of history and
a live 'today' so every screen has something real to show. All names, numbers and results are samples."""
import json
import math
import random
from datetime import datetime, timedelta

from . import geo
from .common import IST, SLOTS, code4, day_start, today_ist, token
from .db import DEFAULT_SETTINGS, LOCK, conn, create_schema, jl, now, q, x

AREAS = [("Sector 14", 28.4709, 77.0441), ("Sector 29", 28.4686, 77.0634), ("Sector 31", 28.4528, 77.0549),
         ("Sector 40", 28.4497, 77.0598), ("Sector 43", 28.4568, 77.0780), ("Sector 44", 28.4502, 77.0727),
         ("Sector 45", 28.4446, 77.0653), ("Sector 46", 28.4365, 77.0574), ("Sector 47", 28.4198, 77.0455),
         ("Sector 49", 28.4114, 77.0571), ("Sector 50", 28.4163, 77.0664), ("Sector 56", 28.4236, 77.1015),
         ("Sector 57", 28.4208, 77.0789), ("DLF Phase 1", 28.4718, 77.0950), ("DLF Phase 2", 28.4870, 77.0910),
         ("DLF Phase 4", 28.4659, 77.0822), ("DLF Phase 5", 28.4500, 77.1000), ("Sushant Lok 1", 28.4629, 77.0727),
         ("Cyber City", 28.4950, 77.0890), ("Udyog Vihar", 28.5020, 77.0830), ("Palam Vihar", 28.5094, 77.0360),
         ("Sector 23", 28.5100, 77.0530), ("Sector 17", 28.4810, 77.0480), ("Sector 18", 28.4850, 77.0700),
         ("Old Gurugram", 28.4668, 77.0293), ("Sector 4", 28.4744, 77.0170), ("Sector 9", 28.4500, 77.0050),
         ("Sector 38", 28.4390, 77.0420), ("Hero Honda Chowk", 28.4300, 77.0150), ("Golf Course Road", 28.4400, 77.1000),
         ("Sector 65", 28.4000, 77.0700), ("Sector 63", 28.4000, 77.0900), ("Sector 69", 28.3970, 77.0450),
         ("Badshahpur", 28.3950, 77.0560), ("Nirvana Country", 28.4163, 77.0664), ("Ardee City", 28.4370, 77.0850),
         ("Wazirabad", 28.4400, 77.1150), ("Nathupur", 28.4960, 77.1050),
         # outside the service area today (shown as not covered)
         ("Manesar", 28.3540, 76.9400), ("Sector 82 · New Gurugram", 28.3890, 76.9620),
         ("Dwarka Expressway · Sector 106", 28.4900, 76.9900)]

TEST_MENU = [  # name, price, fasting, sla minutes, category, tubes
    ("Complete Blood Count (CBC)", 350, 0, 240, "Blood", 1), ("Lipid Profile", 600, 1, 240, "Heart", 1),
    ("Thyroid Profile (T3, T4, TSH)", 550, 0, 240, "Hormones", 1), ("HbA1c", 500, 0, 240, "Diabetes", 1),
    ("Liver Function Test", 700, 0, 240, "Liver", 1), ("Kidney Function Test", 650, 0, 240, "Kidney", 1),
    ("Vitamin D (25-OH)", 1200, 0, 360, "Vitamins", 1), ("Vitamin B12", 900, 0, 360, "Vitamins", 1),
    ("Fasting Blood Sugar", 120, 1, 120, "Diabetes", 1), ("Urine Routine", 200, 0, 240, "Urine", 1),
    ("C-Reactive Protein (CRP)", 450, 0, 240, "Infection", 1), ("Dengue NS1 Antigen", 600, 0, 180, "Infection", 1),
]
PACKAGES = [  # name, price, mrp, fasting, includes, tubes
    ("Basic Health Check", 1299, 1920, 1, "CBC, Fasting Blood Sugar, Lipid Profile, Kidney Function Test", 3),
    ("Full Body Check", 2999, 5670, 1, "CBC, Lipid, Liver, Kidney, Thyroid, HbA1c, Vitamin D, Vitamin B12, Urine", 4),
    ("Diabetes Care", 999, 1470, 1, "Fasting Blood Sugar, HbA1c, Kidney Function Test, Urine Routine", 3),
    ("Senior Citizen Check", 2199, 3950, 1, "CBC, Lipid, Liver, Kidney, Thyroid, Vitamin D", 3),
]
LABS = [("Partner Lab A", "Sector 44", "Plot 12, Sector 44, Gurugram", 28.4512, 77.0702, 15, "NABL"),
        ("Partner Lab B", "Sector 14", "Market Road, Sector 14, Gurugram", 28.4718, 77.0455, 15, "NABL"),
        ("Partner Lab C", "Sector 49", "Sohna Road, Sector 49, Gurugram", 28.4127, 77.0484, 12, "ISO 15189")]
CLINICS = [("Clinic B", "Sector 49", 28.4139, 77.0560), ("Family Care Clinic", "Sector 57", 28.4215, 77.0790),
           ("City Clinic", "DLF Phase 1", 28.4722, 77.0941), ("Palam Vihar Polyclinic", "Palam Vihar", 28.5080, 77.0390)]

# five territory riders (phase 1) + logistics fleet
RIDERS = [  # name, phone, skill, vehicle, vehicle_no, pay, rate, per_job, territory, status, stale
    ("Rakesh Singh", "9810000012", "collector", "Bike", "HR26 DK 4471", "salary", 3, 0, "T1", "available", 1),
    ("Amit Kumar", "9810000011", "collector", "Bike", "HR26 EF 1203", "freelancer", 10, 15, "T2", "busy", 0),
    ("Sanjay Mehra", "9810000015", "collector", "Bike", "HR26 BX 9087", "freelancer", 10, 15, "T3", "available", 0),
    ("Deepak Yadav", "9810000014", "collector", "Bike", "HR26 CA 5521", "freelancer", 10, 15, "T4", "available", 0),
    ("Priya Sharma", "9810000013", "collector", "Scooter", "HR26 DS 7310", "salary", 3, 0, "T5", "busy", 0),
    ("Sunil Kumar", "9810000016", "transport", "Bike", "HR26 GH 2290", "freelancer", 9, 10, None, "available", 0),
    ("Ravi Chauhan", "9810000018", "transport", "Bike", "HR26 JK 6614", "freelancer", 9, 10, None, "busy", 0),
    ("Vikram Singh", "9810000017", "driver", "Van", "HR26 VN 0442", "salary", 3, 0, None, "available", 0),
]
FIRST = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Rohan", "Kabir", "Arjun", "Rahul", "Nikhil", "Varun", "Saurabh",
         "Ananya", "Diya", "Isha", "Kavya", "Meera", "Neha", "Pooja", "Ritu", "Sneha", "Tanvi", "Shalini", "Gaurav",
         "Manish", "Deepika", "Swati", "Harsh", "Kunal", "Aditi", "Priyanka"]
LAST = ["Sharma", "Verma", "Gupta", "Malhotra", "Kapoor", "Mehta", "Jain", "Agarwal", "Singh", "Yadav", "Arora",
        "Bansal", "Chopra", "Khanna", "Saxena", "Bhatia", "Rao", "Nair", "Iyer", "Sethi"]
DIST = ("Gurugram Med Distributors", "Plot 88, Sector 34 Industrial Area, Gurugram", "Hero Honda Chowk",
        28.4310, 77.0185, "9810000201", "06AABCG1234F1Z5")
PHARMACY = ("Swansetu Partner Pharmacy", "SCO 18, Sector 45 Market, Gurugram", "Sector 45", 28.4452, 77.0661,
            "9810000202", "06AAKCS5521J1Z2", "RLF20HR2024000123")
RECIPIENTS = [  # name, kind, contact, phone, address, area, lat, lng
    ("Sai Medicos", "Pharmacy", "Ramesh Gupta", "9810000301", "Shop 4, Sector 14 Market", "Sector 14", 28.4702, 77.0450),
    ("Wellness Pharmacy", "Pharmacy", "Anil Kapoor", "9810000302", "SCO 21, Sector 56", "Sector 56", 28.4230, 77.1010),
    ("CarePlus Chemists", "Pharmacy", "Sunita Arora", "9810000303", "Galleria Market, DLF Phase 4", "DLF Phase 4",
     28.4668, 77.0830),
    ("Family Care Clinic", "Clinic", "Dr. Mehta", "9810000304", "Sector 57 Main Road", "Sector 57", 28.4215, 77.0790),
    ("Sohna Road Hospital", "Hospital", "Store in-charge", "9810000305", "Sector 47, Sohna Road", "Sector 47",
     28.4190, 77.0470),
    ("Palam Vihar Medicos", "Pharmacy", "Vinod Jain", "9810000306", "Block C Market, Palam Vihar", "Palam Vihar",
     28.5090, 77.0380),
    ("Cyber Health Store", "Pharmacy", "Farhan Ali", "9810000307", "Cyber Hub, DLF Phase 2", "Cyber City",
     28.4950, 77.0885),
    ("Golf Course Clinic", "Clinic", "Dr. Bhatia", "9810000308", "Sector 54, Golf Course Road", "Golf Course Road",
     28.4390, 77.1000),
    ("Old City Chemist", "Pharmacy", "Mahesh Saini", "9810000309", "Sadar Bazar, Old Gurugram", "Old Gurugram",
     28.4660, 77.0300),
    ("Partner Lab C", "Lab", "Front desk", "9810000103", "Sohna Road, Sector 49", "Sector 49", 28.4127, 77.0484),
]
PRODUCTS = [  # name, pack, cold, mrp
    ("Paracetamol 650 mg", "Box of 10 x 15 tabs", 0, 320), ("Amoxicillin + Clavulanate 625", "Box of 10 x 6 tabs", 0, 2240),
    ("Azithromycin 500 mg", "Box of 10 x 3 tabs", 0, 1180), ("Pantoprazole 40 mg", "Box of 10 x 15 tabs", 0, 1650),
    ("Metformin 500 mg SR", "Box of 10 x 15 tabs", 0, 540), ("Atorvastatin 10 mg", "Box of 10 x 15 tabs", 0, 1320),
    ("Telmisartan 40 mg", "Box of 10 x 15 tabs", 0, 1450), ("ORS sachets", "Carton of 50", 0, 1100),
    ("Insulin Glargine 100 IU/ml", "Pack of 5 pens", 1, 3900), ("Human Insulin 40 IU/ml", "Pack of 10 vials", 1, 1650),
    ("Hepatitis B vaccine", "Pack of 10 vials", 1, 2850), ("Tetanus toxoid", "Pack of 10 ampoules", 1, 450),
    ("Cough syrup 100 ml", "Carton of 24", 0, 2280), ("Cetirizine 10 mg", "Box of 10 x 10 tabs", 0, 260),
    ("Vitamin D3 60K", "Box of 10 x 4 caps", 0, 960), ("Surgical gloves", "Box of 100", 0, 650),
]


def _ins(table, rec):
    cols = ",".join(rec.keys())
    cur = conn.execute(f"INSERT INTO {table}({cols}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))
    return cur.lastrowid


def rand_in_zone(rng, zone):
    la, ln = geo.hex_center(zone["q"], zone["r"])
    ang, d = rng.uniform(0, 2 * math.pi), rng.uniform(0.1, 1.15)
    return la + d * math.sin(ang) / geo.KLAT, ln + d * math.cos(ang) / geo.KLNG


def apply_plan(k, keep_riders=True):
    """Rebuild territories for a coverage plan (5, 9, 14 or 27 riders). Riders keep their territory if their base
    falls inside one of the new territories."""
    terrs = geo.plan_territories(k)
    old_riders = q("SELECT id, base_lat, base_lng, territory_id FROM riders WHERE skill='collector' AND active=1")
    with LOCK:
        conn.execute("DELETE FROM territories")
        conn.execute("UPDATE riders SET territory_id=NULL WHERE skill='collector'")
        for i, t in enumerate(terrs):
            conn.execute("INSERT INTO territories(id,name,color,sort,active) VALUES(?,?,?,?,1)",
                         (t["id"], t["name"], t["color"], i))
            for zid in t["zones"]:
                conn.execute("UPDATE zones SET territory_id=? WHERE id=?", (t["id"], zid))
        conn.commit()
    if keep_riders:
        taken = set()
        for r in old_riders:
            if r["base_lat"] is None:
                continue
            qq, rr = geo.point_to_hex(r["base_lat"], r["base_lng"])
            z = q("SELECT territory_id FROM zones WHERE q=? AND r=?", (qq, rr), one=True)
            if z and z["territory_id"] and z["territory_id"] not in taken:
                taken.add(z["territory_id"])
                x("UPDATE riders SET territory_id=? WHERE id=?", (z["territory_id"], r["id"]))
                x("UPDATE territories SET rider_id=? WHERE id=?", (r["id"], z["territory_id"]))
    return terrs


def territory_base(tid):
    """The zone in a territory closest to all its other zones — where its rider waits between jobs."""
    zs = q("SELECT * FROM zones WHERE territory_id=?", (tid,))
    best = min(zs, key=lambda z: max(geo.hex_dist((z["q"], z["r"]), (o["q"], o["r"])) for o in zs) * 10
               + sum(geo.hex_dist((z["q"], z["r"]), (o["q"], o["r"])) for o in zs))
    return geo.hex_center(best["q"], best["r"])


def ensure_admin():
    """Production bootstrap: the first Super Admin comes from ADMIN_PHONE / ADMIN_EMAIL / ADMIN_NAME."""
    from . import config as C
    if not C.ADMIN_PHONE:
        return
    ph = "".join(ch for ch in C.ADMIN_PHONE if ch.isdigit())[-10:]
    u = q("SELECT * FROM users WHERE phone=?", (ph,), one=True)
    if u:
        if C.ADMIN_EMAIL and not u["email"]:
            x("UPDATE users SET email=? WHERE id=?", (C.ADMIN_EMAIL, u["id"]))
        return
    x("INSERT INTO users(role,name,phone,email,title,staff_role,created) VALUES('admin',?,?,?,'Super Admin','super',?)",
      (C.ADMIN_NAME, ph, C.ADMIN_EMAIL, now()))


def _base(t, today):
    with LOCK:
        for k, v in DEFAULT_SETTINGS.items():
            conn.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (k, v))
        conn.execute("INSERT OR REPLACE INTO settings VALUES('counters_day',?)", (today.isoformat(),))
        conn.execute("INSERT OR REPLACE INTO settings VALUES('coverage_plan','5')")
        for n, la, ln in AREAS:
            conn.execute("INSERT OR IGNORE INTO areas VALUES(?,?,?)", (n, la, ln))
        for zid, qq, rr, name in geo.ZONE_DEFS:
            la, ln = geo.hex_center(qq, rr)
            conn.execute("INSERT OR IGNORE INTO zones(id,q,r,name,lat,lng,active,created) VALUES(?,?,?,?,?,?,1,?)",
                         (zid, qq, rr, name, la, ln, t))
        conn.commit()
    apply_plan(5, keep_riders=False)


def _catalog(rng):
    with LOCK:
        for i, (n, s_, a, la, ln, com, acc) in enumerate(LABS, 1):
            _ins("labs", dict(id=i, name=n, sector=s_, address=a, lat=la, lng=ln, phone=f"981000010{i}",
                              commission_pct=com, accreditation=acc))
            for tn, p, f, sla, cat, tubes in TEST_MENU:
                price = p + [0, 30, -20][i - 1] if p > 200 else p
                _ins("tests", dict(lab_id=i, name=tn, price=price, fasting=f, sla_min=sla, category=cat,
                                   mrp=round(price * 1.25 / 10) * 10, tubes=tubes))
            for pn, price, mrp, f, inc, tubes in PACKAGES:
                _ins("tests", dict(lab_id=i, name=pn, price=price + [0, 50, -100][i - 1], fasting=f, sla_min=360,
                                   category="Package", is_package=1, includes=inc, mrp=mrp, tubes=tubes))
        for c in CLINICS:
            _ins("clinics", dict(name=c[0], sector=c[1], lat=c[2], lng=c[3], phone="98100004" + str(rng.randint(10, 99))))
        conn.commit()


def seed(force=False):
    from . import config as C
    from .v6 import seed_site
    create_schema()
    seed_site()
    if q("SELECT COUNT(*) AS n FROM zones", one=True)["n"] and not force:
        ensure_admin()
        if C.DEMO_MODE:
            seed_v4()
            seed_v5()
        return
    rng = random.Random(42)
    t = now()
    today = today_ist()
    _base(t, today)
    if not C.DEMO_MODE and not force:
        # production: coverage, zones and (optionally) the sample catalogue; no demo people, riders or history
        if C.SEED_CATALOG:
            _catalog(rng)
        ensure_admin()
        return
    _catalog(rng)

    # riders: territory riders wait at the most central zone of their territory
    with LOCK:
        for i, r in enumerate(RIDERS, 1):
            name, ph, sk, veh, vno, pay, rate, pj, terr, st, stale = r
            if terr:
                bl, bg = territory_base(terr)
            else:
                bl, bg = (DIST[3], DIST[4]) if sk != "driver" else (28.4600, 77.0500)
            la, ln = bl + rng.uniform(-0.004, 0.004), bg + rng.uniform(-0.004, 0.004)
            docs = {"Driving licence": "sample", "Aadhaar": "sample", "Vehicle RC": "sample",
                    "Phlebotomy training certificate" if sk == "collector" else "Police verification": "sample"}
            _ins("riders", dict(id=i, name=name, phone=ph, skill=sk, vehicle=veh, vehicle_no=vno, pay_type=pay,
                                rate=rate, per_job=pj, status=st, lat=la, lng=ln,
                                last_update=t - 7 * 60 if stale else t, stale=stale, territory_id=terr,
                                docs=json.dumps(docs), joined=t - rng.randint(40, 200) * 86400, base_lat=bl,
                                base_lng=bg, rating=round(rng.uniform(4.5, 4.9), 1)))
            _ins("users", dict(role="rider", name=name, phone=ph, rider_id=i, created=t,
                               title={"collector": "Trained collector", "transport": "Logistics rider",
                                      "driver": "Van driver"}[sk]))
            if terr:
                conn.execute("UPDATE territories SET rider_id=? WHERE id=?", (i, terr))
        conn.commit()

    with LOCK:
        _ins("users", dict(role="patient", name="Ankit Verma", phone="9810000001", title="Patient",
                           email="ankit.verma@example.com", created=t - 90 * 86400))
        for i, lab in enumerate(LABS, 1):
            _ins("users", dict(role="lab", name=f"{lab[0]} · Front desk", phone=f"981000010{i}", lab_id=i, title="Lab"))
        _ins("users", dict(role="admin", name="Operations Head", phone="9810000999", title="Super Admin",
                           staff_role="super", email="ops.head@example.com"))
        _ins("users", dict(role="admin", name="Dispatch Desk", phone="9810000998", title="Operations",
                           staff_role="ops"))
        did = _ins("distributors", dict(name=DIST[0], address=DIST[1], sector=DIST[2], lat=DIST[3], lng=DIST[4],
                                        phone=DIST[5], gst=DIST[6], email="dispatch@example.com"))
        # a retail partner pharmacy that fills patients' medicine orders
        _ins("distributors", dict(name=PHARMACY[0], address=PHARMACY[1], sector=PHARMACY[2], lat=PHARMACY[3],
                                  lng=PHARMACY[4], phone=PHARMACY[5], gst=PHARMACY[6], retail=1,
                                  drug_licence=PHARMACY[7], fee_base=40, email="orders.pharmacy@example.com"))
        _ins("users", dict(role="distributor", name="Gurugram Med Distributors · Dispatch", phone="9810000201",
                           dist_id=did, title="Distributor"))
        _ins("users", dict(role="distributor", name="Swansetu Pharmacy · Counter", phone="9810000202",
                           dist_id=did + 1, title="Partner pharmacy"))
        for rc in RECIPIENTS:
            z = geo.point_to_hex(rc[6], rc[7])
            zr = q("SELECT id FROM zones WHERE q=? AND r=?", z, one=True)
            _ins("recipients", dict(dist_id=did, name=rc[0], kind=rc[1], contact=rc[2], phone=rc[3], address=rc[4],
                                    sector=rc[5], lat=rc[6], lng=rc[7], zone_id=zr["id"] if zr else None))
        for p in PRODUCTS:
            _ins("products", dict(dist_id=did, name=p[0], pack=p[1], cold_chain=p[2], mrp=p[3]))
        for c in [("FIRST100", "flat", 100, 500, 0, "First booking: ₹100 off on ₹500+"),
                  ("HEALTH10", "pct", 10, 0, 200, "10% off, up to ₹200"),
                  ("SENIOR15", "pct", 15, 1000, 400, "Senior citizens: 15% off on ₹1,000+")]:
            _ins("coupons", dict(code=c[0], kind=c[1], value=c[2], min_order=c[3], max_discount=c[4],
                                 valid_till=(today + timedelta(days=90)).isoformat(), usage_limit=1000, note=c[5]))
        conn.commit()

    patients = []
    with LOCK:
        for i in range(36):
            nm = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            ph = f"98111{i:05d}"
            uid = _ins("users", dict(role="patient", name=nm, phone=ph, title="Patient",
                                     created=t - rng.randint(5, 200) * 86400))
            _ins("members", dict(user_id=uid, name=nm, relation="Self", age=rng.randint(22, 70)))
            patients.append((uid, nm, ph))
        conn.commit()
    for nm, ph in [("Neha Gupta", "9810000002"), ("Mohit Jain", "9810000003"), ("Kavita Rao", "9810000004"),
                   ("Arjun Malhotra", "9810000005")]:
        uid = x("INSERT INTO users(role,name,phone,title,created) VALUES('patient',?,?,'Patient',?)", (nm, ph, t))
        x("INSERT INTO members(user_id,name,relation,age) VALUES(?,?,'Self',?)", (uid, nm, rng.randint(25, 60)))
    pid = q("SELECT id FROM users WHERE phone='9810000001'", one=True)["id"]
    x("INSERT INTO members(user_id,name,relation,age,gender) VALUES(?,?,?,?,?)", (pid, "Ankit Verma", "Self", 34, "M"))
    x("INSERT INTO members(user_id,name,relation,age,gender) VALUES(?,?,?,?,?)", (pid, "Sunita Verma", "Mother", 61, "F"))
    for label, house, floor, lm, la, ln in [("Home", "House 214", "2nd floor", "Near community park", 28.4441, 77.0668),
                                            ("Parents", "B-17", "Ground floor", "Opposite school gate", 28.4531, 77.0560)]:
        z = q("SELECT id FROM zones WHERE q=? AND r=?", geo.point_to_hex(la, ln), one=True)
        area = min(AREAS, key=lambda a: geo.hav(la, ln, a[1], a[2]))[0]
        x("INSERT INTO addresses(user_id,label,house,floor,landmark,sector,lat,lng,zone_id) VALUES(?,?,?,?,?,?,?,?,?)",
          (pid, label, house, floor, lm, area, la, ln, z["id"]))

    _history(rng, patients, did)
    _today(rng, did)
    _extras(t, did + 1)
    seed_v4()
    seed_v5()


def _area_name(la, ln):
    return min(AREAS[:-3], key=lambda a: geo.hav(la, ln, a[1], a[2]))[0]


def _history(rng, patients, did):
    """30 days of completed work so analytics, statements and payouts have real numbers."""
    zones = q("SELECT * FROM zones")
    weight = {z["id"]: (3 if z["territory_id"] in ("T2", "T5") else 2 if z["territory_id"] in ("T4", "T1") else 1.4)
              for z in zones}
    terr_rider = {r["id"]: r["rider_id"] for r in q("SELECT id, rider_id FROM territories")}
    riders = {r["id"]: r for r in q("SELECT * FROM riders")}
    tests = {lid: q("SELECT * FROM tests WHERE lab_id=?", (lid,)) for lid in (1, 2, 3)}
    labs = q("SELECT * FROM labs")
    recips = q("SELECT * FROM recipients")
    prods = q("SELECT * FROM products")
    clinics = q("SELECT * FROM clinics")
    today = today_ist()
    ev_rows = []
    coll_riders = [r for r in riders.values() if r["skill"] == "collector"]

    def ins_b(rec):
        rec.setdefault("track_token", token())
        rec.setdefault("flags", "{}")
        rec.setdefault("declined", "[]")
        rec.setdefault("updated", rec.get("created"))
        cur = conn.execute(f"INSERT INTO bookings({','.join(rec.keys())}) VALUES({','.join('?' * len(rec))})",
                           tuple(rec.values()))
        bid = cur.lastrowid
        conn.execute("UPDATE bookings SET code=? WHERE id=?", (f"GGN-{10000 + bid}", bid))
        return bid

    with LOCK:
        for back in range(30, 0, -1):
            d = today - timedelta(days=back)
            d0 = day_start(d)
            wk = d.weekday()
            n = rng.randint(22, 34) + (6 if wk in (5, 6) else 0) + (30 - back) // 6
            for _ in range(n):
                z = rng.choices(zones, weights=[weight[z["id"]] for z in zones])[0]
                la, ln = rand_in_zone(rng, z)
                uid, nm, ph = rng.choice(patients)
                lab = min(labs, key=lambda l: geo.hav(la, ln, l["lat"], l["lng"]) + rng.uniform(0, 3))
                if rng.random() < 0.28:
                    sel = [rng.choice([tt for tt in tests[lab["id"]] if tt["is_package"]])]
                else:
                    sel = rng.sample([tt for tt in tests[lab["id"]] if not tt["is_package"]], rng.randint(1, 3))
                tot = sum(tt["price"] for tt in sel)
                fee = 49 if tot < 999 else 0
                disc = 0
                coupon = None
                if rng.random() < 0.1:
                    coupon, disc = "HEALTH10", min(200, round(tot * 0.1))
                amount = tot + fee - disc
                slot = rng.choices(SLOTS, weights=[9, 9, 7, 4, 3, 2, 2, 1])[0]
                sh = int(slot[:2])
                pm = rng.choices(["online", "upi_qr", "cash"], weights=[55, 15, 30])[0]
                roll = rng.random()
                status = "REPORT_READY" if roll < 0.9 else "CANCELLED" if roll < 0.96 else "DELIVERED"
                rid = terr_rider.get(z["territory_id"]) if rng.random() < 0.82 else rng.choice(coll_riders)["id"]
                r = riders[rid]
                created = d0 - rng.randint(2, 20) * 3600
                collected = d0 + sh * 3600 + rng.randint(4, 40) * 60
                sla = min(tt["sla_min"] for tt in sel)
                delivered = collected + rng.randint(25, 95 if rng.random() < 0.92 else sla + 30) * 60
                km = round(rng.uniform(4, 14), 1)
                rec = dict(type="home", vehicle="Bike", user_id=uid, patient_name=nm, lab_id=lab["id"],
                           tests=json.dumps([{k: tt[k] for k in ("id", "name", "price", "fasting", "sla_min",
                                                                  "is_package", "tubes")} for tt in sel]),
                           amount=amount, tests_total=tot, collection_fee=fee, discount=disc, coupon=coupon,
                           addr=f"House {rng.randint(1, 600)}", sector=_area_name(la, ln), zone_id=z["id"],
                           lat=la, lng=ln, contact_main=ph, slot_date=d.isoformat(), slot=slot, status=status,
                           pay_method=pm, created=created, verify_code=code4(), handover_otp=code4())
                if status == "CANCELLED":
                    rec.update(pay_status="refunded" if pm != "cash" else "cash_due",
                               refund_status="refunded" if pm != "cash" else "", refund_amount=amount if pm != "cash" else 0,
                               cancel_reason=rng.choice(["Patient not at home", "Booked by mistake", "Rescheduled elsewhere"]))
                else:
                    rec.update(pay_status="paid" if pm != "cash" else "cash_collected", rider_id=rid,
                               assigned_at=created + 300, box_id=f"BX-{rng.randint(10000, 99999)}",
                               tubes=sum(tt.get("tubes") or 1 for tt in sel), collected_at=collected,
                               delivered_at=delivered, sla_deadline=collected + sla * 60, rider_km=km,
                               rider_pay=round(km * r["rate"] + r["per_job"], 2),
                               cash_amount=amount if pm == "cash" else 0, cash_settled=1)
                    rec["lab_tubes"] = rec["tubes"]
                    if status == "REPORT_READY":
                        rec.update(report="sample", report_at=delivered + rng.randint(3, 9) * 3600,
                                   report_token=token())
                    if rng.random() < 0.6:
                        rec["rating"] = rng.choices([5, 4, 3, 2], weights=[70, 24, 4, 2])[0]
                bid = ins_b(rec)
                ev_rows.append((bid, created, "patient", "Booking placed"))
                if status != "CANCELLED":
                    ev_rows.append((bid, collected, "rider", f"Sample collected by {r['name']}"))
                    ev_rows.append((bid, delivered, "lab", f"Received at {lab['name']}; count matched"))
            # clinic pickups
            for _ in range(rng.randint(1, 3)):
                c = rng.choice(clinics)
                lab = rng.choice(labs)
                ts = d0 + rng.randint(9, 17) * 3600
                bid = ins_b(dict(type="transport", vehicle="Bike", patient_name=f"{c['name']} ({rng.randint(1, 4)} boxes)",
                                 lab_id=lab["id"], tests="[]", amount=0, addr=f"{c['name']}, {c['sector']}",
                                 sector=c["sector"], lat=c["lat"], lng=c["lng"], pickup_name=c["name"],
                                 boxes=rng.randint(1, 4), slot_date=d.isoformat(), slot="ASAP", status="DELIVERED",
                                 pay_method="lab_billing", pay_status="billed", rider_id=6, created=ts,
                                 assigned_at=ts + 120, collected_at=ts + 1500, delivered_at=ts + 3600,
                                 sla_deadline=ts + 7200, rider_km=round(rng.uniform(5, 12), 1), handover_otp=code4()))
                conn.execute("UPDATE bookings SET rider_pay=rider_km*9+10 WHERE id=?", (bid,))
            # medicine deliveries for the distributor
            for _ in range(rng.randint(5, 11)):
                rc = rng.choice(recips)
                items = [{"name": p["name"], "qty": rng.randint(1, 6), "cold": p["cold_chain"]}
                         for p in rng.sample(prods, rng.randint(1, 4))]
                cold = int(any(i["cold"] for i in items))
                val = sum(i["qty"] * next(p["mrp"] for p in prods if p["name"] == i["name"]) for i in items)
                cod = val if rng.random() < 0.4 else 0
                dist_km = geo.hav(DIST[3], DIST[4], rc["lat"], rc["lng"])
                fee = round(60 + max(0, dist_km - 3) * 8 + (40 if cold else 0))
                ts = d0 + rng.randint(10, 18) * 3600
                ok = rng.random() > 0.05
                rid = rng.choice([6, 7]) if rng.random() < 0.8 else rng.choice(coll_riders)["id"]
                bid = ins_b(dict(type="delivery", vehicle="Bike", dist_id=did, recipient_id=rc["id"],
                                 patient_name=rc["name"], pickup_name=DIST[0], addr=DIST[1], sector=rc["sector"],
                                 lat=DIST[3], lng=DIST[4], drop_name=rc["name"], drop_addr=rc["address"],
                                 drop_lat=rc["lat"], drop_lng=rc["lng"], zone_id=rc["zone_id"], items=json.dumps(items),
                                 boxes=rng.randint(1, 3), cold_chain=cold, invoice_no=f"GMD/{d.strftime('%y%m')}/{rng.randint(1000, 9999)}",
                                 invoice_value=val, cod_amount=cod, cod_status="remitted" if cod and ok else "",
                                 delivery_fee=fee, slot_date=d.isoformat(), slot="Same day", tests="[]", amount=0,
                                 status="DELIVERED" if ok else "RETURNED", pay_method="cod" if cod else "credit",
                                 pay_status="billed", rider_id=rid, created=ts, assigned_at=ts + 180,
                                 collected_at=ts + 1200, delivered_at=ts + 3000, sla_deadline=ts + 4 * 3600,
                                 pod_name=rc["contact"] if ok else None, fail_reason=None if ok else "Shop closed",
                                 rider_km=round(dist_km * 1.3 + 1, 1), cash_amount=cod if ok else 0, cash_settled=1,
                                 pod_otp=code4()))
                conn.execute("UPDATE bookings SET rider_pay=rider_km*9+10 WHERE id=?", (bid,))
        conn.executemany("INSERT INTO events(booking_id,ts,actor,text) VALUES(?,?,?,?)", ev_rows)
        conn.commit()

    # weekly rider payouts and COD remittances for every finished week
    week_start = today - timedelta(days=today.weekday())
    with LOCK:
        for wk in range(5, 0, -1):
            a = day_start(week_start - timedelta(days=7 * wk))
            b = a + 7 * 86400
            for r in riders.values():
                rows = conn.execute("SELECT COUNT(*), COALESCE(SUM(rider_km),0), COALESCE(SUM(rider_pay),0) FROM bookings "
                                    "WHERE rider_id=? AND delivered_at>=? AND delivered_at<? AND payout_id IS NULL",
                                    (r["id"], a, b)).fetchone()
                if not rows[0]:
                    continue
                earned = rows[2] + (0 if r["pay_type"] == "freelancer" else 0)
                cur = conn.execute("INSERT INTO payouts(rider_id,created,period_from,period_to,jobs,km,earned,"
                                   "cash_adjusted,net,status,paid_at,ref) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                                   (r["id"], b, a, b, rows[0], rows[1], earned, 0, earned, "paid", b + 86400,
                                    f"NEFT{rng.randint(100000, 999999)}"))
                conn.execute("UPDATE bookings SET payout_id=? WHERE rider_id=? AND delivered_at>=? AND delivered_at<?",
                             (cur.lastrowid, r["id"], a, b))
                cash = conn.execute("SELECT COALESCE(SUM(cash_amount),0) FROM bookings WHERE rider_id=? AND "
                                    "delivered_at>=? AND delivered_at<?", (r["id"], a, b)).fetchone()[0]
                if cash:
                    conn.execute("INSERT INTO cash_deposits(rider_id,ts,amount,method,ref,admin) VALUES(?,?,?,?,?,?)",
                                 (r["id"], b - 3600, cash, "Bank deposit", f"DEP{rng.randint(1000, 9999)}", "Operations Head"))
            row = conn.execute("SELECT COUNT(*), COALESCE(SUM(cod_amount),0), COALESCE(SUM(delivery_fee),0) FROM bookings "
                               "WHERE type='delivery' AND dist_id=? AND delivered_at>=? AND delivered_at<? AND "
                               "remit_id IS NULL", (did, a, b)).fetchone()
            if row[0]:
                cur = conn.execute("INSERT INTO remittances(dist_id,ts,orders,cod,fees,net,ref,admin) VALUES(?,?,?,?,?,?,?,?)",
                                   (did, b + 86400, row[0], row[1], row[2], row[1] - row[2],
                                    f"UTR{rng.randint(10 ** 9, 10 ** 10)}", "Operations Head"))
                conn.execute("UPDATE bookings SET remit_id=? WHERE type='delivery' AND dist_id=? AND delivered_at>=? "
                             "AND delivered_at<?", (cur.lastrowid, did, a, b))
        # riders deposit cash every evening this week; only today's cash is still with them
        for back in range((today - week_start).days, 0, -1):
            a = day_start(today - timedelta(days=back))
            for r in riders.values():
                cash = conn.execute("SELECT COALESCE(SUM(cash_amount),0) FROM bookings WHERE rider_id=? AND "
                                    "delivered_at>=? AND delivered_at<? AND cash_amount>0", (r["id"], a, a + 86400)).fetchone()[0]
                if cash:
                    conn.execute("INSERT INTO cash_deposits(rider_id,ts,amount,method,ref,admin) VALUES(?,?,?,?,?,?)",
                                 (r["id"], a + 20 * 3600, cash, "Cash at office", f"RCPT{rng.randint(1000, 9999)}",
                                  "Dispatch Desk"))
        conn.execute("UPDATE bookings SET cash_settled=0 WHERE delivered_at>=? AND cash_amount>0", (day_start(today),))
        conn.execute("UPDATE bookings SET cod_status='collected' WHERE type='delivery' AND remit_id IS NULL AND "
                     "cod_amount>0 AND status='DELIVERED'")
        conn.commit()


def _today(rng, did):
    t = now()
    d0 = today_ist().isoformat()

    def tests_for(lab, names):
        rows = q("SELECT id,name,price,fasting,sla_min,is_package,tubes FROM tests WHERE lab_id=?", (lab,))
        sel = [r for r in rows if r["name"] in names]
        return sel, sum(r["price"] for r in sel)

    def zone_of(la, ln):
        z = q("SELECT id FROM zones WHERE q=? AND r=?", geo.point_to_hex(la, ln), one=True)
        return z["id"] if z else None

    def mk(user_phone, pname, lab, tnames, addr, la, ln, status, rider, pay_method, pay_status, created_ago,
           extra=None, slot="07:00–08:00"):
        uid = q("SELECT id FROM users WHERE phone=?", (user_phone,), one=True)["id"]
        sel, tot = tests_for(lab, tnames)
        fee = 49 if tot < 999 else 0
        b = dict(type="home", vehicle="Bike", user_id=uid, patient_name=pname, lab_id=lab, tests=json.dumps(sel),
                 amount=tot + fee, tests_total=tot, collection_fee=fee, addr=addr, sector=_area_name(la, ln),
                 zone_id=zone_of(la, ln), lat=la, lng=ln, contact_main=user_phone,
                 contact_alt="98100" + str(rng.randint(10000, 99999)), slot_date=d0, slot=slot, status=status,
                 pay_method=pay_method, pay_status=pay_status, rider_id=rider, verify_code=code4(),
                 handover_otp=code4(), created=t - created_ago * 60, updated=t, track_token=token(),
                 assigned_at=(t - created_ago * 60 + 120) if rider else None)
        b.update(extra or {})
        bid = x(f"INSERT INTO bookings({','.join(b.keys())}) VALUES({','.join('?' * len(b))})", tuple(b.values()))
        x("UPDATE bookings SET code=? WHERE id=?", (f"GGN-{10000 + bid}", bid))
        return bid

    def ev(bid, items):
        for off, txt in items:
            x("INSERT INTO events(booking_id,ts,actor,text) VALUES(?,?,?,?)", (bid, t - off * 60, "system", txt))

    ankit = q("SELECT id FROM users WHERE phone='9810000001'", one=True)["id"]
    sunita = q("SELECT id FROM members WHERE name='Sunita Verma'", one=True)["id"]
    b1 = mk("9810000001", "Sunita Verma", 1, ["Lipid Profile", "HbA1c"], "House 214, 2nd floor, Near community park",
            28.4441, 77.0668, "REPORT_READY", 4, "online", "paid", 300,
            dict(member_id=sunita, box_id="BX-2201", tubes=2, lab_tubes=2, collected_at=t - 246 * 60,
                 delivered_at=t - 215 * 60, sla_deadline=t - 100 * 60, rating=5, report="sample", report_at=t - 120 * 60,
                 report_token=token(), feedback="Very polite collector, on time.", rider_km=6.2, rider_pay=77))
    ev(b1, [(300, "Booking placed and paid online"), (299, "Job offered to Deepak Yadav (territory rider, 0.6 km away)"),
            (298, "Deepak Yadav accepted the job"), (290, "Patient confirmed availability on main number"),
            (262, "Trip started"), (250, "Arrived at address (geo-check passed, 40 m)"),
            (246, "Collector verified with code; box BX-2201 sealed, 2 tubes, photo saved"),
            (215, "Received at Partner Lab A with OTP; tube count matched (2)"), (120, "Report uploaded by Partner Lab A")])
    b2 = mk("9810000004", "Kavita Rao", 2, ["Complete Blood Count (CBC)", "Vitamin D (25-OH)"],
            "C-404, Tower 3, Near clubhouse", 28.4655, 77.0830, "DELIVERED", 2, "cash", "cash_collected", 200,
            dict(box_id="BX-2202", tubes=2, lab_tubes=2, collected_at=t - 150 * 60, delivered_at=t - 95 * 60,
                 sla_deadline=t - 20 * 60, cash_amount=1580, rider_km=7.4, rider_pay=89))
    ev(b2, [(200, "Booking placed; cash on collection"), (197, "Amit Kumar accepted the job"),
            (150, "Sample collected; box BX-2202, 2 tubes; ₹1,580 cash collected"),
            (95, "Received at Partner Lab B with OTP; tube count matched (2)")])
    b3 = mk("9810000005", "Arjun Malhotra", 1, ["Thyroid Profile (T3, T4, TSH)", "Vitamin B12"],
            "Villa 9, Lane 2, Near temple", 28.4232, 77.0812, "TO_LAB", 5, "online", "paid", 140,
            dict(box_id="BX-2203", tubes=2, collected_at=t - 60 * 60, sla_deadline=t + 24 * 60,
                 flags=json.dumps({"km_start": 3.0, "verified": True})))
    ev(b3, [(140, "Booking placed and paid online"), (137, "Priya Sharma accepted the job"),
            (60, "Sample collected; box BX-2203, 2 tubes, photo saved"), (10, "Left for Partner Lab A")])
    x("UPDATE riders SET lat=28.4300, lng=77.0760 WHERE id=5")
    b4 = mk("9810000002", "Neha Gupta", 1, ["Complete Blood Count (CBC)", "Fasting Blood Sugar"],
            "Flat 1203, Tower B, Near main gate", 28.4688, 77.0858, "EN_ROUTE", 2, "online", "paid", 40,
            dict(flags=json.dumps({"km_start": 7.4})), slot="08:00–09:00")
    ev(b4, [(40, "Booking placed and paid online"), (38, "Amit Kumar accepted the job"),
            (30, "Patient confirmed availability in the app"), (4, "Trip started")])
    x("UPDATE riders SET lat=28.4790, lng=77.1010 WHERE id=2")
    b5 = mk("9810000003", "Mohit Jain", 2, ["Liver Function Test"], "H.No. 77, Block C, Near park",
            28.5075, 77.0402, "UNREACHABLE", 1, "cash", "cash_due", 55, slot="09:00–10:00")
    ev(b5, [(55, "Booking placed; cash on collection"), (53, "Rakesh Singh accepted the job"),
            (25, "App notification sent; no response"), (22, "Call to main number: no answer"),
            (20, "Call to alternate number: no answer — booking kept pending for Admin")])
    b6 = mk("9810000004", "Kavita Rao", 2, ["Kidney Function Test"], "C-404, Tower 3, Near clubhouse",
            28.4655, 77.0830, "BOOKED", None, "upi_qr", "verifying", 12, dict(utr="434512980011"),
            slot="10:00–11:00")
    ev(b6, [(12, "Booking placed; UPI paid by QR, UTR 434512980011 entered by customer")])
    # a sample the lab could not test, and its free re-collection waiting for the patient to pick a time
    b7 = mk("9810000002", "Neha Gupta", 3, ["HbA1c"], "Flat 1203, Tower B, Near main gate", 28.4688, 77.0858,
            "SAMPLE_REJECTED", 2, "online", "paid", 26 * 60,
            dict(box_id="BX-2196", tubes=1, lab_tubes=1, collected_at=t - 25 * 3600, delivered_at=t - 24 * 3600,
                 recollect_reason="Sample clotted", slot_date=(today_ist() - timedelta(days=1)).isoformat()))
    ev(b7, [(26 * 60, "Booking placed and paid online"), (25 * 60, "Sample collected; box BX-2196, 1 tube"),
            (24 * 60, "Received at Partner Lab C with OTP; tube count matched (1)"),
            (23 * 60, "Lab marked the sample unusable: Sample clotted. Free re-collection created")])
    b7r = mk("9810000002", "Neha Gupta", 3, ["HbA1c"], "Flat 1203, Tower B, Near main gate", 28.4688, 77.0858,
             "RECOLLECT_PENDING", None, "free", "free", 23 * 60, dict(parent_id=b7, amount=0, collection_fee=0,
                                                                      tests_total=0, recollect_reason="Sample clotted",
                                                                      slot_date=None, slot=None))
    ev(b7r, [(23 * 60, "Free re-collection created after the lab rejected the sample; waiting for the patient to choose a time")])
    # a cancelled paid booking with a refund waiting for Admin
    b8 = mk("9810000005", "Arjun Malhotra", 2, ["Vitamin D (25-OH)"], "Villa 9, Lane 2, Near temple", 28.4232, 77.0812,
            "CANCELLED", None, "online", "paid", 90, dict(refund_status="pending", cancel_reason="Booked by mistake"),
            slot="17:00–18:00")
    x("UPDATE bookings SET refund_amount=amount WHERE id=?", (b8,))
    ev(b8, [(90, "Booking placed and paid online"), (70, "Booking cancelled by patient — refund waiting for Admin")])

    # clinic to lab pickup
    tb = dict(type="transport", vehicle="Bike", patient_name="Clinic B (3 boxes)", lab_id=1, tests="[]", amount=0,
              addr="Clinic B, Sector 49", sector="Sector 49", lat=28.4139, lng=77.0560, pickup_name="Clinic B", boxes=3,
              slot_date=d0, slot="ASAP", status="ASSIGNED", pay_method="lab_billing", pay_status="billed", rider_id=6,
              handover_otp=code4(), created=t - 15 * 60, updated=t, sla_deadline=t + 100 * 60, track_token=token(),
              assigned_at=t - 13 * 60, zone_id=zone_of(28.4139, 77.0560))
    tid = x(f"INSERT INTO bookings({','.join(tb.keys())}) VALUES({','.join('?' * len(tb))})", tuple(tb.values()))
    x("UPDATE bookings SET code=? WHERE id=?", (f"GGN-{10000 + tid}", tid))
    ev(tid, [(15, "Pickup requested by Partner Lab A: 3 boxes at Clinic B"), (13, "Sunil Kumar accepted the pickup")])

    # medicine deliveries
    rec = {r["name"]: r for r in q("SELECT * FROM recipients")}
    dist = q("SELECT * FROM distributors WHERE id=?", (did,), one=True)

    def dl(rname, items, status, rider, created_ago, cod=0, extra=None, subtype=""):
        rc = rec[rname]
        prods = {p["name"]: p for p in q("SELECT * FROM products")}
        its = [{"name": n, "qty": qn, "batch": f"B{rng.randint(1000, 9999)}", "expiry": "2027-0" + str(rng.randint(3, 9)),
                "cold": prods[n]["cold_chain"]} for n, qn in items]
        cold = int(any(i["cold"] for i in its))
        val = sum(qn * prods[n]["mrp"] for n, qn in items)
        dkm = geo.hav(dist["lat"], dist["lng"], rc["lat"], rc["lng"])
        fee = round(60 + max(0, dkm - 3) * 8 + (40 if cold else 0))
        b = dict(type="delivery", subtype=subtype, vehicle="Bike", dist_id=did, recipient_id=rc["id"],
                 patient_name=rc["name"], pickup_name=dist["name"], addr=dist["address"], sector=rc["sector"],
                 lat=dist["lat"], lng=dist["lng"], drop_name=rc["name"], drop_addr=rc["address"], drop_lat=rc["lat"],
                 drop_lng=rc["lng"], zone_id=rc["zone_id"], items=json.dumps(its), boxes=max(1, len(its) // 2),
                 cold_chain=cold, invoice_no=f"GMD/2612/{rng.randint(1000, 9999)}", invoice_value=val,
                 cod_amount=cod, delivery_fee=fee, slot_date=d0, slot="Within 3 hours", tests="[]", amount=0,
                 status=status, pay_method="cod" if cod else "credit", pay_status="billed", rider_id=rider,
                 created=t - created_ago * 60, updated=t, sla_deadline=t - created_ago * 60 + 3 * 3600,
                 pod_otp=code4(), contact_main=rc["phone"], track_token=token(), handover_otp=code4(),
                 assigned_at=(t - created_ago * 60 + 120) if rider else None)
        b.update(extra or {})
        bid = x(f"INSERT INTO bookings({','.join(b.keys())}) VALUES({','.join('?' * len(b))})", tuple(b.values()))
        x("UPDATE bookings SET code=? WHERE id=?", (f"GGN-{10000 + bid}", bid))
        return bid

    d1 = dl("Wellness Pharmacy", [("Insulin Glargine 100 IU/ml", 2), ("Metformin 500 mg SR", 4)], "OUT_FOR_DELIVERY",
            7, 50, extra=dict(collected_at=t - 30 * 60, flags=json.dumps({"km_start": 2.0})))
    ev(d1, [(50, "Order created by Gurugram Med Distributors · cold chain"), (48, "Ravi Chauhan accepted the delivery"),
            (30, "Picked up 1 box from the warehouse; cold box sealed"), (28, "Out for delivery")])
    x("UPDATE riders SET lat=28.4268, lng=77.0560 WHERE id=7")
    d2 = dl("Sai Medicos", [("Paracetamol 650 mg", 3), ("Azithromycin 500 mg", 2), ("Cetirizine 10 mg", 2)], "ASSIGNED",
            6, 6, cod=3800, extra=dict(flags=json.dumps({"km_start": 9.5})))
    ev(d2, [(6, "Order created by Gurugram Med Distributors · COD ₹3,800"), (5, "Sunil Kumar accepted the delivery")])
    d3 = dl("CarePlus Chemists", [("Pantoprazole 40 mg", 2), ("Atorvastatin 10 mg", 1)], "DELIVERED", 6, 180, cod=4620,
            extra=dict(collected_at=t - 160 * 60, delivered_at=t - 120 * 60, pod_name="Sunita Arora", cod_status="collected",
                       cash_amount=4620, rider_km=9.5, rider_pay=95.5))
    ev(d3, [(180, "Order created · COD ₹4,620"), (176, "Sunil Kumar accepted the delivery"), (160, "Picked up 1 box"),
            (120, "Delivered to Sunita Arora with OTP; ₹4,620 COD collected; photo saved")])
    d4 = dl("Old City Chemist", [("ORS sachets", 2), ("Cough syrup 100 ml", 1)], "FAILED", 7, 140,
            extra=dict(collected_at=t - 120 * 60, fail_reason="Shop closed; owner not reachable"))
    ev(d4, [(140, "Order created"), (137, "Ravi Chauhan accepted the delivery"), (120, "Picked up 1 box"),
            (75, "Delivery attempt failed: Shop closed; owner not reachable")])

    x("INSERT INTO messages(booking_id,ts,sender,name,text) VALUES(?,?,?,?,?)",
      (b4, t - 3 * 60, "rider", "Amit Kumar", "Namaste, I am on my way. Please keep the prescription ready."))
    x("INSERT INTO messages(booking_id,ts,sender,name,text) VALUES(?,?,?,?,?)",
      (b4, t - 2 * 60, "patient", "Neha Gupta", "Thank you, I will be at home."))
    x("INSERT INTO notifications(user_id,ts,title,body,link) VALUES(?,?,?,?,?)",
      (ankit, t - 120 * 60, "Report ready", f"The report for GGN-{10000 + b1} is ready to view in the app.", f"#/p/b/{b1}"))
    x("INSERT INTO rider_apps(name,phone,skill,vehicle,vehicle_no,area,docs,status,created) VALUES(?,?,?,?,?,?,?,?,?)",
      ("Manoj Tiwari", "9810000420", "collector", "Bike", "HR26 MT 3321", "Sector 56", json.dumps(
          {"Driving licence": "sample", "Aadhaar": "sample", "Phlebotomy training certificate": "sample"}),
       "pending", t - 5 * 3600))
    x("INSERT INTO alerts(ts,kind,text,booking_id,rider_id) VALUES(?,?,?,?,?)",
      (t - 40 * 60, "rating", f"Low rating 2/5 on an earlier visit in T3 West", None, 3))


def _extras(t, pharmacy_id):
    """Medicine orders, a support ticket and a partner enquiry so the new screens have something to show."""
    ankit = q("SELECT * FROM users WHERE phone='9810000001'", one=True)
    neha = q("SELECT * FROM users WHERE phone='9810000002'", one=True)
    home = q("SELECT * FROM addresses WHERE user_id=? ORDER BY id LIMIT 1", (ankit["id"],), one=True)
    items = [{"name": "Telmisartan 40 mg", "pack": "Strip of 15", "qty": 2, "price": 145},
             {"name": "Atorvastatin 10 mg", "pack": "Strip of 15", "qty": 2, "price": 132},
             {"name": "Vitamin D3 60K", "pack": "Strip of 4", "qty": 1, "price": 96}]
    sub = sum(i["qty"] * i["price"] for i in items)
    _ins("med_orders", dict(code="RX-50001", user_id=ankit["id"], patient_name="Sunita Verma", address_id=home["id"],
                            addr=f"{home['house']}, {home['floor']}, {home['landmark']}, {home['sector']}",
                            sector=home["sector"], lat=home["lat"], lng=home["lng"], zone_id=home["zone_id"],
                            phone=ankit["phone"], dist_id=pharmacy_id, rx=json.dumps(["sample-rx"]),
                            request="Monthly BP and cholesterol medicines for my mother", items=json.dumps(items),
                            subtotal=sub, delivery_fee=0, total=sub, status="QUOTED",
                            pharmacist_note="All items in stock. Generic equivalents available on request.",
                            created=t - 50 * 60, quoted_at=t - 20 * 60, updated=t - 20 * 60))
    x("INSERT INTO notifications(user_id,ts,title,body,link) VALUES(?,?,?,?,?)",
      (ankit["id"], t - 20 * 60, "Medicine quote ready", "RX-50001: ₹" + f"{sub:,} for 3 items. Approve to get it "
                                                           "delivered today.", "#/p/meds"))
    _ins("med_orders", dict(code="RX-50002", user_id=neha["id"], patient_name=neha["name"], address_id=None,
                            addr="Flat 1203, Tower B, Sector 43", sector="Sector 43", lat=28.4566, lng=77.0790,
                            zone_id=None, phone=neha["phone"], dist_id=pharmacy_id, rx=json.dumps(["sample-rx"]),
                            request="Antibiotic course as per prescription, and paracetamol", status="RX_REVIEW",
                            created=t - 12 * 60, updated=t - 12 * 60))
    z = q("SELECT id FROM zones WHERE q=? AND r=?", geo.point_to_hex(28.4566, 77.0790), one=True)
    x("UPDATE med_orders SET zone_id=? WHERE code='RX-50002'", (z["id"] if z else None,))
    tid = _ins("tickets", dict(code="TK-1001", user_id=ankit["id"], role="patient", name=ankit["name"],
                               category="Report", subject="Vitamin D value looks different from last time",
                               ref="", status="answered", created=t - 26 * 3600, updated=t - 25 * 3600,
                               unread_user=1, unread_staff=0))
    x("INSERT INTO ticket_msgs(ticket_id,ts,by_staff,name,text) VALUES(?,?,?,?,?)",
      (tid, t - 26 * 3600, 0, ankit["name"], "My Vitamin D came 18 this time and 31 in March. Is the sample okay?"))
    x("INSERT INTO ticket_msgs(ticket_id,ts,by_staff,name,text) VALUES(?,?,?,?,?)",
      (tid, t - 25 * 3600, 1, "Operations Head", "We checked with the lab: the sample was received within 40 minutes "
                                                 "and in good condition. Values can drop in winter. Please share the "
                                                 "report with your doctor; a free re-test is available if they advise."))
    tid2 = _ins("tickets", dict(code="TK-1002", user_id=q("SELECT id FROM users WHERE phone='9810000014'",
                                                          one=True)["id"], role="rider", name="Deepak Yadav",
                                category="Payout", subject="Last week's payout shows 2 jobs less", status="open",
                                created=t - 3 * 3600, updated=t - 3 * 3600, unread_staff=1))
    x("INSERT INTO ticket_msgs(ticket_id,ts,by_staff,name,text) VALUES(?,?,?,?,?)",
      (tid2, t - 3 * 3600, 0, "Deepak Yadav", "I did 34 jobs last week but the payout shows 32. Please check."))
    _ins("enquiries", dict(ts=t - 5 * 3600, kind="Lab partner", name="Dr. R. Khanna", phone="9810000555",
                           email="khanna.diagnostics@example.com", org="Khanna Diagnostics, Sector 56",
                           area="Sector 56", message="NABL lab, 40 tests a day. Interested in home collection riders.",
                           status="new"))
    _ins("enquiries", dict(ts=t - 28 * 3600, kind="Corporate health camp", name="Meera Iyer", phone="9810000556",
                           email="hr@example.com", org="Example Tech Pvt Ltd, Cyber City", area="Cyber City",
                           message="Annual health check for 120 employees in January.", status="contacted",
                           note="Call fixed for Monday"))


# ---------------------------------------------------------------- v4 demo: smart reports, trends, care and growth
def seed_v4():
    """Health history, readings, wallet, referral, doctor calls, medicine substitutes and cool-box temperatures so the
    v4 screens have something real to show. Safe to run once on an existing demo database."""
    from . import health as H
    from .db import set_setting, setting_raw
    if setting_raw("seed_v4") == "1":
        return
    set_setting("seed_v4", "1")
    rng = random.Random(404)
    t = now()
    ankit = q("SELECT * FROM users WHERE phone='9810000001'", one=True)
    if not ankit:
        return
    me = q("SELECT * FROM members WHERE user_id=? AND relation='Self'", (ankit["id"],), one=True)
    mom = q("SELECT * FROM members WHERE user_id=? AND name='Sunita Verma'", (ankit["id"],), one=True)
    home = q("SELECT * FROM addresses WHERE user_id=? ORDER BY id LIMIT 1", (ankit["id"],), one=True)
    lab_tests = {r["name"]: r for r in q("SELECT * FROM tests WHERE lab_id=1")}

    def past(member, names, days_ago, values, rating=5):
        sel = [{k: lab_tests[n][k] for k in ("id", "name", "price", "fasting", "sla_min", "is_package", "tubes",
                                                "includes")} for n in names]
        tot = sum(s_["price"] for s_ in sel)
        ts = t - days_ago * 86400
        d0 = datetime.fromtimestamp(ts, IST).date().isoformat()
        rec = dict(type="home", vehicle="Bike", user_id=ankit["id"], member_id=member["id"], patient_name=member["name"],
                   lab_id=1, tests=json.dumps(sel), amount=tot, tests_total=tot, collection_fee=0, addr=home["house"],
                   sector=home["sector"], zone_id=home["zone_id"], lat=home["lat"], lng=home["lng"],
                   contact_main=ankit["phone"], slot_date=d0, slot="07:00–08:00", status="REPORT_READY",
                   pay_method="online", pay_status="paid", rider_id=4, verify_code=code4(), handover_otp=code4(),
                   created=ts - 86400, updated=ts, track_token=token(), box_id=f"BX-1{rng.randint(100, 999)}",
                   tubes=len(sel), lab_tubes=len(sel), collected_at=ts - 5 * 3600, delivered_at=ts - 4 * 3600,
                   sla_deadline=ts - 3 * 3600, report="sample", report_at=ts, report_token=token(), rating=rating,
                   flags=json.dumps({"temps": [{"at": "collection", "c": round(rng.uniform(4.5, 6.5), 1),
                                                "ts": ts - 5 * 3600, "out": False, "by": "rider"},
                                               {"at": "lab", "c": round(rng.uniform(5.0, 7.0), 1),
                                                "ts": ts - 4 * 3600, "out": False, "by": "lab"}]}))
        bid = x(f"INSERT INTO bookings({','.join(rec)}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))
        x("UPDATE bookings SET code=? WHERE id=?", (f"GGN-{10000 + bid}", bid))
        for off, txt in [(26, "Booking placed and paid online"), (5, "Sample collected; cool box sealed"),
                         (4, "Received at Partner Lab A with OTP; tube count matched"), (0, "Report uploaded")]:
            x("INSERT INTO events(booking_id,ts,actor,text) VALUES(?,?,?,?)", (bid, ts - off * 3600, "system", txt))
        H.save_results(q("SELECT * FROM bookings WHERE id=?", (bid,), one=True),
                       [{"key": k, "value": v} for k, v in values.items()])
        return bid

    if mom:
        past(mom, ["Diabetes Care"], 370, {"fbs": 138, "hba1c": 6.9, "creat": 0.9, "urea": 31, "uric": 6.1})
        past(mom, ["Lipid Profile", "HbA1c"], 185, {"hba1c": 6.6, "tchol": 238, "ldl": 162, "hdl": 41, "tg": 210})
        b1 = q("SELECT * FROM bookings WHERE user_id=? AND member_id=? AND status='REPORT_READY' AND report_at>?",
               (ankit["id"], mom["id"], t - 3 * 86400), one=True)
        if b1:
            H.save_results(b1, [{"key": k, "value": v} for k, v in
                                {"hba1c": 6.2, "tchol": 214, "ldl": 141, "hdl": 44, "tg": 172}.items()])
            f = json.loads(b1["flags"] or "{}")
            f["temps"] = [{"at": "collection", "c": 5.8, "ts": b1["collected_at"] or t, "out": False, "by": "rider"},
                          {"at": "lab", "c": 6.4, "ts": b1["delivered_at"] or t, "out": False, "by": "lab"}]
            x("UPDATE bookings SET flags=? WHERE id=?", (json.dumps(f), b1["id"]))
            x("INSERT INTO consults(code,user_id,booking_id,member_id,patient_name,phone,pref,question,status,doctor,"
              "slot_ts,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
              ("DC-2001", ankit["id"], b1["id"], mom["id"], mom["name"], ankit["phone"], "Morning (9–12)",
               "Her HbA1c came down from 6.6 to 6.2. Should she continue the same medicine?", "scheduled",
               "Dr. Meera Kapoor, MD (demo)", (datetime.combine(today_ist() + timedelta(days=1),
                                                                datetime.min.time(), IST) + timedelta(hours=11,
                                                                                                      minutes=30)).timestamp(),
               t - 90 * 60, t - 60 * 60))
        for i, (s1, s2) in enumerate([(148, 94), (146, 92), (142, 90), (139, 88), (136, 86), (134, 86), (131, 84),
                                      (129, 82), (128, 82), (126, 80)]):
            x("INSERT INTO vitals(user_id,member_id,kind,v1,v2,note,ts) VALUES(?,?,?,?,?,?,?)",
              (ankit["id"], mom["id"], "bp", s1, s2, "Morning", t - (27 - i * 3) * 86400))
        for i, v in enumerate([132, 128, 124, 121, 118, 116, 112]):
            x("INSERT INTO vitals(user_id,member_id,kind,v1,v2,note,ts) VALUES(?,?,?,?,?,?,?)",
              (ankit["id"], mom["id"], "sugar", v, None, "Fasting", t - (26 - i * 4) * 86400))
    if me:
        past(me, ["Full Body Check"], 250, {"hb": 14.6, "wbc": 7.2, "plt": 248, "rbc": 5.1, "tchol": 188, "ldl": 118,
                                            "hdl": 46, "tg": 142, "alt": 34, "ast": 29, "bili": 0.8, "alb": 4.4,
                                            "creat": 1.0, "urea": 27, "uric": 6.4, "tsh": 3.1, "t3": 122, "t4": 8.4,
                                            "hba1c": 5.5, "vitd": 17.4, "b12": 246}, rating=4)
        for i, w in enumerate([82.4, 81.9, 81.6, 81.0, 80.7, 80.2]):
            x("INSERT INTO vitals(user_id,member_id,kind,v1,v2,note,ts) VALUES(?,?,?,?,?,?,?)",
              (ankit["id"], me["id"], "weight", w, None, "", t - (50 - i * 10) * 86400))

    # results for every other finished report in the demo history, about a quarter outside the range
    for b in q("SELECT * FROM bookings WHERE type='home' AND status='REPORT_READY' AND id NOT IN "
               "(SELECT DISTINCT booking_id FROM results)"):
        rows = []
        for k in H.params_for_tests(jl(b["tests"]) or []):
            p = H.PARAMS[k]
            lo, hi = p["low"], p["high"]
            span = (hi - lo) or hi
            v = rng.uniform(lo + span * 0.15, hi - span * 0.1) if rng.random() > 0.25 else \
                (hi + span * rng.uniform(0.05, 0.4) if rng.random() > 0.35 or lo == 0 else max(0.1, lo - span * rng.uniform(0.05, 0.3)))
            rows.append({"key": k, "value": round(v, p.get("dp", 1))})
        if rows:
            H.save_results(b, rows)
    b3 = q("SELECT * FROM bookings WHERE box_id='BX-2203'", one=True)
    if b3:
        f = json.loads(b3["flags"] or "{}")
        f["temps"] = [{"at": "collection", "c": 6.1, "ts": b3["collected_at"] or t, "out": False, "by": "rider"}]
        x("UPDATE bookings SET flags=? WHERE id=?", (json.dumps(f), b3["id"]))
    b2 = q("SELECT * FROM bookings WHERE box_id='BX-2202'", one=True)
    if b2:
        f = json.loads(b2["flags"] or "{}")
        f["temps"] = [{"at": "collection", "c": 6.8, "ts": b2["collected_at"] or t, "out": False, "by": "rider"},
                      {"at": "lab", "c": 9.6, "ts": b2["delivered_at"] or t, "out": True, "by": "lab"}]
        x("UPDATE bookings SET flags=? WHERE id=?", (json.dumps(f), b2["id"]))
        x("INSERT INTO alerts(ts,kind,text,booking_id,rider_id) VALUES(?,?,?,?,?)",
          (b2["delivered_at"] or t, "temperature", f"{b2['code']}: cool box 9.6 °C at the lab (allowed 2–8 °C)",
           b2["id"], b2["rider_id"]))

    # wallet and referral: Neha joined with Ankit's code and has had her first test; Mohit has joined, test pending
    x("UPDATE users SET ref_code='ANKIT250' WHERE id=?", (ankit["id"],))
    neha = q("SELECT * FROM users WHERE phone='9810000002'", one=True)
    mohit = q("SELECT * FROM users WHERE phone='9810000003'", one=True)
    if neha:
        x("UPDATE users SET referred_by=?, ref_rewarded=1 WHERE id=?", (ankit["id"], neha["id"]))
        x("INSERT INTO wallet_tx(user_id,ts,amount,kind,note,ref) VALUES(?,?,?,?,?,?)",
          (neha["id"], t - 20 * 86400, 100, "welcome", "Welcome credit from Ankit's invite", "ANKIT250"))
        x("INSERT INTO wallet_tx(user_id,ts,amount,kind,note,ref) VALUES(?,?,?,?,?,?)",
          (ankit["id"], t - 18 * 86400, 100, "referral", "Neha took their first test with us", ""))
    if mohit:
        x("UPDATE users SET referred_by=? WHERE id=?", (ankit["id"], mohit["id"]))
        x("INSERT INTO wallet_tx(user_id,ts,amount,kind,note,ref) VALUES(?,?,?,?,?,?)",
          (mohit["id"], t - 2 * 86400, 100, "welcome", "Welcome credit from Ankit's invite", "ANKIT250"))
    x("INSERT INTO wallet_tx(user_id,ts,amount,kind,note,ref) VALUES(?,?,?,?,?,?)",
      (ankit["id"], t - 240 * 86400, 150, "cashback", "Cashback on Full Body Check", ""))
    x("INSERT INTO consults(code,user_id,booking_id,member_id,patient_name,phone,pref,question,status,created,updated) "
      "VALUES(?,?,?,?,?,?,?,?,?,?,?)", ("DC-2002", neha["id"] if neha else ankit["id"], None, None,
                                        neha["name"] if neha else "Neha Gupta", "9810000002", "Evening (4–8)",
                                        "My HbA1c sample was rejected last time. Which tests should I repeat?",
                                        "requested", t - 30 * 60, t - 30 * 60))

    # medicine substitutes on the open quote, and a delivered order with a refill reminder
    mo = q("SELECT * FROM med_orders WHERE code='RX-50001'", one=True)
    if mo:
        items = jl(mo["items"])
        alts = {"Telmisartan 40 mg": ("Telmisartan 40 mg · generic", 58), "Atorvastatin 10 mg": ("Atorvastatin 10 mg · generic", 49)}
        for it in items:
            if it["name"] in alts:
                it["alt"] = {"name": alts[it["name"]][0], "price": alts[it["name"]][1]}
        x("UPDATE med_orders SET items=?, pharmacist_note=? WHERE id=?",
          (json.dumps(items), "All items in stock. Same-salt generics can save you money; choose them before approving.",
           mo["id"]))
    if home and mom:
        items = [{"name": "Metformin 500 mg SR", "pack": "Strip of 15", "qty": 4, "price": 36},
                 {"name": "Telmisartan 40 mg · generic", "pack": "Strip of 15", "qty": 2, "price": 58,
                  "orig": {"name": "Telmisartan 40 mg", "price": 145}}]
        sub = sum(i["qty"] * i["price"] for i in items)
        dl = t - 27 * 86400
        ph = q("SELECT id FROM distributors WHERE retail=1 ORDER BY id LIMIT 1", one=True)
        x("INSERT INTO med_orders(code,user_id,member_id,patient_name,address_id,addr,sector,lat,lng,zone_id,phone,"
          "dist_id,rx,request,items,subtotal,delivery_fee,total,status,pay_method,pay_status,created,quoted_at,"
          "approved_at,delivered_at,updated,refill_days,refill_due) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
          ("RX-49990", ankit["id"], mom["id"], mom["name"], home["id"], f"{home['house']}, {home['sector']}",
           home["sector"], home["lat"], home["lng"], home["zone_id"], ankit["phone"], ph["id"] if ph else None,
           json.dumps(["sample-rx"]), "Monthly diabetes and BP medicines", json.dumps(items), sub, 40, sub + 40,
           "DELIVERED", "online", "paid", dl - 3 * 3600, dl - 2 * 3600, dl - 1.5 * 3600, dl, dl, 30,
           (today_ist() + timedelta(days=1)).isoformat()))


SHOPS = [  # fictional neighbourhood pharmacies: name, area, discount %
    ("Sehat Medicos", "Sector 45", 12), ("Apna Chemist", "Sector 46", 8), ("Care Plus Pharmacy", "Sector 47", 15),
    ("Jeevan Medical Store", "Sector 49", 10), ("Wellness Chemists", "Sector 50", 18), ("Raj Medicos", "Sector 56", 5),
    ("Sanjeevani Pharmacy", "Sector 57", 20), ("Healthline Chemist", "DLF Phase 1", 10), ("Shree Ram Medicos", "DLF Phase 2", 7),
    ("Kumar Medical Hall", "DLF Phase 4", 12), ("MedPoint", "Sushant Lok 1", 15), ("Gupta Pharmacy", "Sector 31", 10),
    ("Arogya Medicos", "Sector 40", 25), ("Lifeline Chemist", "Sector 43", 9), ("New Delhi Medical Store", "Old Gurugram", 6),
    ("Palam Pharmacy", "Palam Vihar", 10), ("Sohna Road Medicos", "Badshahpur", 12), ("Golf Course Chemist", "Golf Course Road", 8),
    ("Cyber Hub Pharmacy", "Cyber City", 5), ("Ardee Medicos", "Ardee City", 14)]
DISTS_V5 = [("Haryana Pharma Wholesale", "Udyog Vihar", 0.66), ("Aravali Medicine Traders", "Sector 38", 0.70)]
STAFF_V5 = [("Pooja Malhotra", "9810000401", "Operations executive", "Operations", 32000, "2025-04-01"),
            ("Rahul Yadav", "9810000402", "Dispatch coordinator", "Operations", 22000, "2025-09-15"),
            ("Meena Joshi", "9810000403", "Accounts assistant", "Finance", 18000, "2026-02-01"),
            ("Imran Khan", "9810000404", "Customer support", "Support", 16500, "2026-06-10")]


def seed_v5():
    """Demo data for v5: lab chains and featured labs, a clinic login, twenty nearby medicine shops with discounts,
    two more distributors with trade rates and stock, ratings, plans (one ending soon), a bulk order and staff."""
    from .db import set_setting, setting, setting_raw
    if setting_raw("seed_v5") == "1":
        return
    set_setting("seed_v5", "1")
    rng = random.Random(505)
    t = now()
    area = {a[0]: (a[1], a[2]) for a in AREAS}

    def zone_of(la, ln):
        z = q("SELECT id FROM zones WHERE q=? AND r=?", geo.point_to_hex(la, ln), one=True)
        return z["id"] if z else None

    # labs: the first is the main lab and featured; two fictional chains with their own labs and tests
    labs = q("SELECT * FROM labs ORDER BY id")
    if labs:
        x("UPDATE labs SET featured=1, main=1 WHERE id=?", (labs[0]["id"],))
    chains = [("Medicor Labs · Sector 14", "Sector 17", "Medicor"), ("Medicor Labs · Golf Course Road", "Golf Course Road",
              "Medicor"), ("Trucare Path Lab · Sohna Road", "Sector 47", "Trucare")]
    for name, ar, chain in chains:
        if q("SELECT id FROM labs WHERE name=?", (name,), one=True):
            continue
        la, ln = area[ar]
        lid = x("INSERT INTO labs(name,sector,address,lat,lng,phone,commission_pct,accreditation,active,chain,"
                "valid_until) VALUES(?,?,?,?,?,?,?,?,1,?,?)", (name, ar, f"Main road, {ar}, Gurugram", la + 0.002,
                                                               ln + 0.002, "9810000" + str(500 + len(name)), 14, "NABL",
                                                               chain, t + 40 * 86400))
        bump = rng.choice([0.9, 0.95, 1.05, 1.1])
        for tn, p, f, sla, cat, tubes in TEST_MENU:
            x("INSERT INTO tests(lab_id,name,price,fasting,sla_min,category,tubes) VALUES(?,?,?,?,?,?,?)",
              (lid, tn, int(round(p * bump / 10) * 10), f, sla, cat, tubes))
        for pn, price, mrp, f, inc, tubes in PACKAGES:
            x("INSERT INTO tests(lab_id,name,price,fasting,sla_min,category,is_package,includes,mrp,tubes) "
              "VALUES(?,?,?,?,360,'Package',1,?,?,?)", (lid, pn, int(round(price * bump / 10) * 10 - 1), f, inc, mrp, tubes))
    # lab ratings on finished home visits
    for b in q("SELECT id FROM bookings WHERE type='home' AND status='REPORT_READY' ORDER BY id DESC LIMIT 60"):
        x("UPDATE bookings SET lab_rating=? WHERE id=?", (rng.choice([3, 4, 4, 5, 5, 5]), b["id"]))
    # clinics: Clinic B belongs to the Medicor chain; the others send to any lab, with a default
    clinics = q("SELECT * FROM clinics ORDER BY id")
    medicor = q("SELECT id FROM labs WHERE chain='Medicor' ORDER BY id LIMIT 1", one=True)
    for i, c in enumerate(clinics):
        if i == 0 and medicor:
            x("UPDATE clinics SET chain='Medicor', default_lab_id=?, doctor='Dr. Neeraj Arora (demo)' WHERE id=?",
              (medicor["id"], c["id"]))
        elif labs:
            x("UPDATE clinics SET default_lab_id=? WHERE id=?", (labs[i % len(labs)]["id"], c["id"]))
    if clinics and not q("SELECT id FROM users WHERE phone='9810000301'", one=True):
        x("INSERT INTO users(role,name,phone,clinic_id,title,created) VALUES('clinic',?,?,?,?,?)",
          (f"{clinics[1]['name']} · Desk", "9810000301", clinics[1]["id"], "Clinic", t))
    # medicine shops
    for name, ar, disc in SHOPS:
        if q("SELECT id FROM distributors WHERE name=?", (name,), one=True):
            continue
        la, ln = area[ar]
        la, ln = la + rng.uniform(-0.004, 0.004), ln + rng.uniform(-0.004, 0.004)
        did = x("INSERT INTO distributors(name,address,sector,lat,lng,phone,active,retail,drug_licence,discount_pct,"
                "featured,valid_until) VALUES(?,?,?,?,?,?,1,1,?,?,?,?)",
                (name, f"Shop {rng.randint(2, 60)}, {ar} market, Gurugram", ar, la, ln,
                 f"98{rng.randint(10000000, 99999999)}", f"HR-GGN-{rng.randint(1000, 9999)}", disc,
                 1 if name in ("Sanjeevani Pharmacy", "Wellness Chemists") else 0, t + rng.randint(5, 60) * 86400))
    x("UPDATE distributors SET discount_pct=10, featured=1 WHERE retail=1 AND name='Swansetu Partner Pharmacy'")
    # distributors with trade rates and stock
    base = q("SELECT * FROM products ORDER BY id")
    main = q("SELECT * FROM distributors WHERE retail=0 ORDER BY id LIMIT 1", one=True)
    if main:
        for p in base:
            if p["dist_id"] == main["id"]:
                x("UPDATE products SET rate=?, stock=? WHERE id=?", (round((p["mrp"] or 100) * 0.68, 2),
                                                                     rng.randint(20, 400), p["id"]))
    for name, ar, ratio in DISTS_V5:
        if q("SELECT id FROM distributors WHERE name=?", (name,), one=True):
            continue
        la, ln = area[ar]
        did = x("INSERT INTO distributors(name,address,sector,lat,lng,phone,active,retail,gst,valid_until) "
                "VALUES(?,?,?,?,?,?,1,0,?,?)", (name, f"Warehouse, {ar}, Gurugram", ar, la, ln,
                                                f"98{rng.randint(10000000, 99999999)}", f"06AAB{rng.randint(1000, 9999)}Z",
                                                t + 25 * 86400))
        for p in base[:12]:
            x("INSERT INTO products(dist_id,name,pack,cold_chain,mrp,rate,stock,active) VALUES(?,?,?,?,?,?,?,1)",
              (did, p["name"], p["pack"], p["cold_chain"], p["mrp"], round((p["mrp"] or 100) * ratio, 2),
               rng.randint(0, 300)))
    # shop ratings on delivered medicine orders
    for mo in q("SELECT id FROM med_orders WHERE status='DELIVERED'"):
        x("UPDATE med_orders SET rating=?, rider_rating=? WHERE id=?", (rng.choice([4, 4, 5, 5]), rng.choice([4, 5]),
                                                                         mo["id"]))
    # plans: the partner pharmacy ends tomorrow (shows the reminder); history for the main distributor
    x("UPDATE distributors SET valid_until=? WHERE retail=1 AND name='Swansetu Partner Pharmacy'", (t + 20 * 86400,))
    x("UPDATE distributors SET valid_until=? WHERE retail=1 AND name='Raj Medicos'", (t + 1.2 * 86400,))
    if main:
        x("UPDATE distributors SET valid_until=? WHERE id=?", (t + 52 * 86400, main["id"]))
        x("INSERT INTO partner_subs(kind,ref_id,months,amount,start,end,method,status,note,created) "
          "VALUES('distributor',?,2,?,?,?,'upi','paid','Demo payment',?)",
          (main["id"], 2 * int(setting("sub_distributor")), t - 8 * 86400, t + 52 * 86400, t - 8 * 86400))
    # a bulk order from the partner pharmacy to the main distributor
    shop = q("SELECT * FROM distributors WHERE retail=1 AND name='Swansetu Partner Pharmacy'", one=True)
    if shop and main and not q("SELECT id FROM b2b_orders", one=True):
        ps = [p for p in base if p["dist_id"] == main["id"]][:3]
        items = [{"product_id": p["id"], "name": p["name"], "pack": p["pack"], "qty": rng.choice([10, 20, 50]),
                  "rate": round((p["mrp"] or 100) * 0.68, 2), "cold": p["cold_chain"]} for p in ps]
        x("INSERT INTO b2b_orders(code,shop_id,dist_id,items,total,status,note,pay_method,created,updated) "
          "VALUES(?,?,?,?,?,?,?,?,?,?)", ("PO-30001", shop["id"], main["id"], json.dumps(items),
                                           int(sum(i["qty"] * i["rate"] for i in items)), "REQUESTED",
                                           "Need by evening", "cod", t - 1800, t - 1800))
    # staff
    for name, phone, desig, dept, sal, joined in STAFF_V5:
        if q("SELECT id FROM staff WHERE phone=?", (phone,), one=True):
            continue
        x("INSERT INTO staff(name,phone,designation,dept,joined,salary,basic_pct,pf,esi,insurance,leaves_year,active,"
          "created) VALUES(?,?,?,?,?,?,50,1,?,?,18,1,?)", (name, phone, desig, dept, joined, sal, 1 if sal <= 21000 else 0,
                                                           "Group health cover ₹3 lakh" if sal > 21000 else "", t))
    pooja = q("SELECT id FROM staff WHERE phone='9810000401'", one=True)
    if pooja:
        x("INSERT INTO staff_leaves(staff_id,start,end,days,kind,note,status,created) VALUES(?,?,?,?,?,?,?,?)",
          (pooja["id"], "2026-11-12", "2026-11-13", 2, "casual", "Family function", "approved", t))
