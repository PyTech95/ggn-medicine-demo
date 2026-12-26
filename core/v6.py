"""v6 (17 Dec 2026): sign up by role and one login for everyone, partner sign-ups that Admin approves (login by
mobile or by email, password made once), and the website content Admin edits: the cities the company already serves
with their figures, and reviews and videos from patients, medical shops, labs and riders.

Sample content: the first cities' figures and the first reviews are samples (sample=1). They are shown only in demo
mode and always with a "Sample" tag; with DEMO_MODE=0 the site shows only what Admin entered as real.
"""
import re

from fastapi import APIRouter, Depends, HTTPException, Request

from . import config as C
from . import mailer
from .auth import auth, digits, need, need_staff, user_by_email
from .common import notify_role
from .db import audit, now, q, x
from .dispatch import check_serviceable

router = APIRouter()

APP_KINDS = {"lab": "Diagnostic lab", "clinic": "Clinic or collection centre", "shop": "Medical shop",
             "distributor": "Medicine distributor"}
REVIEW_KINDS = {"patient": "Patient", "shop": "Medical shop", "lab": "Lab or clinic", "rider": "Rider"}
CITY_STATUS = {"served": "Served", "live": "Now live"}


def superadmin(u=Depends(auth)):
    need_staff(u)
    return u


def staff_admin(u=Depends(auth)):
    need(u, "admin")
    return u


# ================================================================== website content
SAMPLE_CITIES = [  # name, state, lat, lng, status, since, customers, samples, deliveries, partners, sort
    ("Chennai", "Tamil Nadu", 13.0827, 80.2707, "served", "2019", 18500, 42000, 26500, 64, 1),
    ("Bengaluru", "Karnataka", 12.9716, 77.5946, "served", "2020", 22400, 51800, 31200, 78, 2),
    ("Kochi", "Kerala", 9.9312, 76.2673, "served", "2021", 9600, 21300, 12800, 35, 3),
    ("Gurugram", "Haryana", 28.4595, 77.0266, "live", "2026", 0, 0, 0, 0, 4),
]
SAMPLE_REVIEWS = [  # kind, name, place, quote, stars
    ("patient", "Priya S.", "Velachery, Chennai", "The collector came at 7 sharp, before my fasting window ended, and "
     "the report was on my phone the same evening.", 5),
    ("patient", "Arjun M.", "Indiranagar, Bengaluru", "I booked for my parents from another city and could follow the "
     "collector live. Very reassuring.", 5),
    ("patient", "Neha K.", "Kakkanad, Kochi", "Medicines came in under two hours with an OTP check at the door. The shop "
     "also offered a cheaper generic.", 4),
    ("shop", "Sri Balaji Medicals", "T. Nagar, Chennai", "We get prescription orders from our own area and the rider "
     "handles delivery and cash. No extra staff needed.", 5),
    ("shop", "Care Plus Pharmacy", "Koramangala, Bengaluru", "Sending a quote from the phone takes a minute, and bulk "
     "buying from distributors is in the same app.", 4),
    ("lab", "Partner diagnostic lab", "Bengaluru", "Samples reach us sealed, counted and on the round time, so our "
     "reporting starts on schedule.", 5),
    ("rider", "Ravi Kumar", "Rider, Chennai", "Jobs come from my own area, so less riding and more pickups. Paid every "
     "week, on time.", 5),
    ("rider", "Suresh N.", "Rider, Kochi", "The app shows the next pickup and the lab drop time. Handover with a code, "
     "no arguments.", 5),
]


def seed_site():
    """First website content, all marked as samples. Runs only while the tables are empty, so Admin's edits stay."""
    if not q("SELECT COUNT(*) AS n FROM site_cities", one=True)["n"]:
        for n, st, la, ln, status, since, cu, sa, de, pa, so in SAMPLE_CITIES:
            x("INSERT INTO site_cities(name,state,lat,lng,status,since,customers,samples,deliveries,partners,sample,"
              "sort) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (n, st, la, ln, status, since, cu, sa, de, pa,
                                                        0 if status == "live" else 1, so))
    if not q("SELECT COUNT(*) AS n FROM site_reviews", one=True)["n"]:
        for i, (k, n, p, qt, s) in enumerate(SAMPLE_REVIEWS):
            x("INSERT INTO site_reviews(kind,name,place,quote,stars,sample,sort,created) VALUES(?,?,?,?,?,1,?,?)",
              (k, n, p, qt, s, i, now()))


def migrate():
    seed_site()


def public_cities():
    """Cities for the website. Sample figures appear only in demo mode (tagged); in production only real ones."""
    out = []
    for c in q("SELECT * FROM site_cities WHERE show=1 ORDER BY sort, id"):
        has = any(c[k] for k in ("customers", "samples", "deliveries", "partners"))
        c["figures"] = has and (not c["sample"] or C.DEMO_MODE)
        c["tag_sample"] = bool(c["sample"] and C.DEMO_MODE and has)
        out.append(c)
    return out


def public_reviews():
    rows = q("SELECT * FROM site_reviews WHERE show=1 ORDER BY sort, id")
    return [r | {"tag_sample": bool(r["sample"])} for r in rows if not r["sample"] or C.DEMO_MODE]


def video_embed(url):
    """(kind, src) for a YouTube link or a direct video file; None for anything else."""
    u = (url or "").strip()
    m = re.search(r"(?:youtube\.com/(?:watch\?v=|shorts/|embed/)|youtu\.be/)([A-Za-z0-9_-]{11})", u)
    if m:
        return "youtube", f"https://www.youtube-nocookie.com/embed/{m.group(1)}"
    if re.match(r"^https://[^\s\"'<>]+\.(mp4|webm)(\?[^\s\"'<>]*)?$", u, re.I):
        return "file", u
    return None


@router.get("/api/admin/site")
def admin_site(u=Depends(staff_admin)):
    return {"cities": q("SELECT * FROM site_cities ORDER BY sort, id"),
            "reviews": q("SELECT * FROM site_reviews ORDER BY kind, sort, id"),
            "review_kinds": REVIEW_KINDS, "demo": C.DEMO_MODE}


def _int(v, hi=10 ** 9):
    if v is None or v == "" or v is False:
        return 0
    try:
        return max(0, min(hi, int(float(str(v).replace(",", "")))))
    except ValueError:
        raise HTTPException(400, "Numbers only, please")


@router.post("/api/admin/site/city")
async def save_city(req: Request, u=Depends(superadmin)):
    b = await req.json()
    name = (b.get("name") or "").strip()[:40]
    if not name:
        raise HTTPException(400, "Enter the city name")
    try:
        lat, lng = float(b.get("lat")), float(b.get("lng"))
    except (TypeError, ValueError):
        raise HTTPException(400, "Enter the city's map position (latitude and longitude)")
    if not (6 < lat < 38 and 66 < lng < 98):
        raise HTTPException(400, "That position is not in India")
    status = b.get("status") if b.get("status") in CITY_STATUS else "served"
    vals = (name, (b.get("state") or "")[:40], lat, lng, status, (b.get("since") or "")[:12], _int(b.get("customers")),
            _int(b.get("samples")), _int(b.get("deliveries")), _int(b.get("partners")), (b.get("note") or "")[:140],
            1 if b.get("sample") else 0, 1 if b.get("show", True) else 0, _int(b.get("sort"), 999))
    if b.get("id"):
        x("UPDATE site_cities SET name=?, state=?, lat=?, lng=?, status=?, since=?, customers=?, samples=?, "
          "deliveries=?, partners=?, note=?, sample=?, show=?, sort=? WHERE id=?", (*vals, int(b["id"])))
    else:
        x("INSERT INTO site_cities(name,state,lat,lng,status,since,customers,samples,deliveries,partners,note,sample,"
          "show,sort) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", vals)
    audit(u, "site_city", name)
    return {"ok": True}


@router.post("/api/admin/site/city/{cid}/delete")
def delete_city(cid: int, u=Depends(superadmin)):
    x("DELETE FROM site_cities WHERE id=?", (cid,))
    audit(u, "site_city_delete", str(cid))
    return {"ok": True}


@router.post("/api/admin/site/review")
async def save_review(req: Request, u=Depends(superadmin)):
    b = await req.json()
    kind = b.get("kind") if b.get("kind") in REVIEW_KINDS else "patient"
    name = (b.get("name") or "").strip()[:60]
    quote = (b.get("quote") or "").strip()[:400]
    video = (b.get("video_url") or "").strip()[:300]
    if not name:
        raise HTTPException(400, "Enter the person's or shop's name")
    if not quote and not video:
        raise HTTPException(400, "Enter what they said, or a video link")
    if video and not video_embed(video):
        raise HTTPException(400, "Use a YouTube link, or a link to an .mp4 or .webm file starting with https://")
    vals = (kind, name, (b.get("place") or "").strip()[:60], quote, max(1, min(5, _int(b.get("stars") or 5, 5))),
            video, 1 if b.get("sample") else 0, 1 if b.get("show", True) else 0, _int(b.get("sort"), 999))
    if b.get("id"):
        x("UPDATE site_reviews SET kind=?, name=?, place=?, quote=?, stars=?, video_url=?, sample=?, show=?, sort=? "
          "WHERE id=?", (*vals, int(b["id"])))
    else:
        x("INSERT INTO site_reviews(kind,name,place,quote,stars,video_url,sample,show,sort,created) "
          "VALUES(?,?,?,?,?,?,?,?,?,?)", (*vals, now()))
    audit(u, "site_review", name)
    return {"ok": True}


@router.post("/api/admin/site/review/{rid}/delete")
def delete_review(rid: int, u=Depends(superadmin)):
    x("DELETE FROM site_reviews WHERE id=?", (rid,))
    audit(u, "site_review_delete", str(rid))
    return {"ok": True}


# ================================================================== partner sign-ups
def place_name(lat, lng):
    """Nearest covered locality, or 'Outside Gurugram' for a place far from the service area."""
    from . import geo
    if geo.hav(lat, lng, geo.LAT0, geo.LNG0) > 40:
        return f"Outside {C.BRAND['city']}"
    return check_serviceable(lat, lng)["sector"] or C.BRAND["city"]


def _phone(v):
    p = digits(v)
    if len(p) != 10 or p[0] not in "6789":
        raise HTTPException(400, "Enter a valid 10-digit mobile number")
    return p


@router.post("/api/partner/apply")
async def partner_apply(req: Request):
    """Public sign-up for labs, clinics, medical shops and distributors. Admin checks it and makes the login."""
    b = await req.json()
    if b.get("website"):                                     # honeypot field: bots fill it, people do not see it
        return {"ok": True}
    kind = b.get("kind")
    if kind not in APP_KINDS:
        raise HTTPException(400, "Choose what kind of business you are signing up")
    org = (b.get("org") or "").strip()[:80]
    contact = (b.get("contact") or "").strip()[:60]
    if not org or not contact:
        raise HTTPException(400, "Enter the business name and your name")
    phone = _phone(b.get("phone"))
    email = (b.get("email") or "").strip().lower()[:120]
    if email and not mailer.valid(email):
        raise HTTPException(400, "Enter a valid email address, or leave it empty")
    lat = lng = None
    if b.get("lat") not in (None, "") and b.get("lng") not in (None, ""):
        try:
            lat, lng = float(b["lat"]), float(b["lng"])
        except (TypeError, ValueError):
            raise HTTPException(400, "Share the business location again")
    elif b.get("maps_link"):
        from .v5 import parse_maps_link
        ll = parse_maps_link(b["maps_link"])
        if not ll:
            raise HTTPException(400, "We could not read a location from that link. Share your current location "
                                     "instead, or paste a Google Maps link to the place.")
        lat, lng = ll
    if lat is None:
        raise HTTPException(400, "Share the business location: tap 'Use my current location' or paste a Google Maps "
                                 "link")
    if not (6 < lat < 38 and 66 < lng < 98):
        raise HTTPException(400, "The location must be in India")
    if q("SELECT COUNT(*) AS n FROM partner_apps WHERE phone=? AND status='pending'", (phone,), one=True)["n"] >= 3:
        raise HTTPException(429, "We already have your sign-up. Our team will call you soon.")
    sector = place_name(lat, lng)
    aid = x("INSERT INTO partner_apps(kind,org,contact,phone,email,address,lat,lng,sector,licence,note,created) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (kind, org, contact, phone, email, (b.get("address") or "").strip()[:200], lat, lng, sector,
             (b.get("licence") or "").strip()[:60], (b.get("note") or "").strip()[:400], now()))
    notify_role("admin", "New partner sign-up", f"{org} · {APP_KINDS[kind]} · {sector}", "#/admin/signups", email=True)
    if email:
        mailer.send(email, f"We received your sign-up · {C.BRAND['name']}", f"Thank you, {contact.split(' ')[0]}",
                    mailer.para(f"We received the sign-up for <b>{mailer.esc(org)}</b> as a "
                                f"{mailer.esc(APP_KINDS[kind].lower())}. Our team will call you on "
                                f"{mailer.esc(phone)}, check the details and send your login ID and password."),
                    "partner_apply")
    return {"ok": True, "id": aid}


def _app_view(a):
    return a | {"kind_label": APP_KINDS.get(a["kind"], a["kind"]),
                "map": f"https://www.google.com/maps?q={a['lat']},{a['lng']}" if a["lat"] else ""}


@router.get("/api/admin/signups")
def signups(u=Depends(staff_admin)):
    pending = q("SELECT * FROM partner_apps WHERE status='pending' ORDER BY id DESC")
    done = q("SELECT * FROM partner_apps WHERE status!='pending' ORDER BY decided DESC LIMIT 30")
    riders = q("SELECT COUNT(*) AS n FROM rider_apps WHERE status='pending'", one=True)["n"]
    partners = {
        "lab": q("SELECT id, name, sector FROM labs ORDER BY name"),
        "clinic": q("SELECT id, name, sector FROM clinics ORDER BY name"),
        "shop": q("SELECT id, name, sector FROM distributors WHERE retail=1 ORDER BY name"),
        "distributor": q("SELECT id, name, sector FROM distributors WHERE retail=0 ORDER BY name"),
    }
    return {"pending": [_app_view(a) for a in pending], "done": [_app_view(a) for a in done],
            "riders_applied": riders, "partners": partners, "kinds": APP_KINDS}


def _create_partner(a):
    """The lab, clinic, shop or distributor record for an approved sign-up. Returns (table, id)."""
    from .v5 import new_partner_trial
    if a["kind"] == "lab":
        from .seed import PACKAGES, TEST_MENU
        pid = x("INSERT INTO labs(name,sector,address,lat,lng,phone,commission_pct,accreditation,active,email) "
                "VALUES(?,?,?,?,?,?,15,?,1,?)", (a["org"], a["sector"], a["address"], a["lat"], a["lng"], a["phone"],
                                                  a["licence"][:40], a["email"]))
        for tn, p, f, sla, cat, tubes in TEST_MENU:
            x("INSERT INTO tests(lab_id,name,price,fasting,sla_min,category,tubes) VALUES(?,?,?,?,?,?,?)",
              (pid, tn, p, f, sla, cat, tubes))
        for pn, price, mrp, f, inc, tubes in PACKAGES:
            x("INSERT INTO tests(lab_id,name,price,fasting,sla_min,category,is_package,includes,mrp,tubes) "
              "VALUES(?,?,?,?,360,'Package',1,?,?,?)", (pid, pn, price, f, inc, mrp, tubes))
        table = "labs"
    elif a["kind"] == "clinic":
        pid = x("INSERT INTO clinics(name,sector,lat,lng,phone,email,address,status,active,loc_set) "
                "VALUES(?,?,?,?,?,?,?,'active',1,1)", (a["org"], a["sector"], a["lat"], a["lng"], a["phone"], a["email"],
                                                      a["address"]))
        table = "clinics"
    else:
        from .db import setting
        pid = x("INSERT INTO distributors(name,address,sector,lat,lng,phone,fee_base,fee_per_km,cold_fee,active,retail,"
                "email,drug_licence) VALUES(?,?,?,?,?,?,?,?,?,1,?,?,?)",
                (a["org"], a["address"], a["sector"], a["lat"], a["lng"], a["phone"], float(setting("delivery_base")),
                 float(setting("delivery_per_km")), float(setting("delivery_cold_fee")),
                 1 if a["kind"] == "shop" else 0, a["email"], a["licence"][:40]))
        table = "distributors"
    new_partner_trial(table, pid)
    return table, pid


ROLE_OF = {"lab": ("lab", "lab_id", "Lab"), "clinic": ("clinic", "clinic_id", "Clinic"),
           "shop": ("distributor", "dist_id", "Partner pharmacy"), "distributor": ("distributor", "dist_id",
                                                                                     "Distributor")}


def make_login(kind, partner_id, name, login_by, phone, email, u):
    """A partner login with ID = mobile number (OTP or password) or ID = email (password). Returns the password once."""
    from .v5 import hash_pw, new_password
    role, col, title = ROLE_OF[kind]
    email = (email or "").strip().lower()
    owner = None   # a patient account on the same mobile number, if any
    if login_by == "email":
        if not mailer.valid(email):
            raise HTTPException(400, "Enter a valid email address for the login")
        phone = None
    else:
        phone = _phone(phone)
        if email and not mailer.valid(email):
            raise HTTPException(400, "Enter a valid email address, or leave it empty")
        from .v8 import link_target
        owner = link_target(phone)
        ex = None if owner else q("SELECT * FROM users WHERE phone=?", (phone,), one=True)
        if ex:
            raise HTTPException(400, f"{phone} already has a {ex['role']} account. Use another mobile number, or make "
                                     f"the login with an email instead.")
    if email:
        other = user_by_email(email)
        if other and not (owner and other["id"] == owner["id"]):
            raise HTTPException(400, f"{email} already has an account. Use another email, or make the login with the "
                                     f"mobile number.")
    pw = new_password()
    # a patient's own number: the business login becomes the same person's second profile (Switch profile)
    uid = x(f"INSERT INTO users(role,name,phone,{col},title,email,password_hash,profile_of,created) VALUES(?,?,?,?,?,?,?,?,?)",
            (role, name[:60], None if owner else phone, partner_id, title, email, hash_pw(pw),
             owner["id"] if owner else None, now()))
    ident = phone or email
    if email:
        mailer.send(email, f"Your {C.BRAND['name']} login", "Your login details",
                    mailer.para(f"Log in to the {C.BRAND['name']} app with this ID and password.")
                    + mailer.para(f"ID: <b>{mailer.esc(ident)}</b>") + mailer.code_box(pw)
                    + mailer.para("Change the password after you log in (Account → Password)." +
                                  (" You can also log in with a one-time code sent to this mobile number."
                                   if phone else ""), muted=True)
                    + mailer.button("Open the app", "/app#/login"), "partner_login")
    audit(u, "make_login", f"{name} ({ident})")
    return {"ok": True, "user_id": uid, "password": pw, "phone": ident, "ident": ident, "name": name,
            "login_by": "email" if not phone else "phone"}


@router.post("/api/admin/signups/{aid}/approve")
async def approve_signup(aid: int, req: Request, u=Depends(superadmin)):
    b = await req.json()
    a = q("SELECT * FROM partner_apps WHERE id=?", (aid,), one=True)
    if not a or a["status"] != "pending":
        raise HTTPException(400, "This sign-up is already handled")
    login_by = "email" if b.get("login_by") == "email" else "phone"
    if login_by == "email" and not (b.get("email") or a["email"]):
        raise HTTPException(400, "This sign-up has no email. Enter one, or make the login with the mobile number.")
    # check the login can be made before creating the business, so a clash does not leave half a partner behind
    email = (b.get("email") or a["email"] or "").strip().lower()
    if login_by == "phone":
        ex = q("SELECT role FROM users WHERE phone=?", (a["phone"],), one=True)
        if ex:
            raise HTTPException(400, f"{a['phone']} already has a {ex['role']} account. Make the login with the email "
                                     f"instead.")
    if email and user_by_email(email):
        raise HTTPException(400, f"{email} already has an account. Make the login with the mobile number, or change "
                                 f"the email.")
    if email != (a["email"] or ""):
        x("UPDATE partner_apps SET email=? WHERE id=?", (email, aid))
        a["email"] = email
    table, pid = _create_partner(a)
    suffix = {"lab": "Front desk", "clinic": "Desk", "shop": "Counter", "distributor": "Dispatch"}[a["kind"]]
    out = make_login(a["kind"], pid, f"{a['org']} · {suffix}", login_by, a["phone"], email, u)
    x("UPDATE partner_apps SET status='approved', decided=?, decided_by=?, partner_id=?, user_id=? WHERE id=?",
      (now(), u["id"], pid, out["user_id"], aid))
    audit(u, "approve_signup", f"{a['org']} ({a['kind']})")
    return out


@router.post("/api/admin/signups/{aid}/reject")
async def reject_signup(aid: int, req: Request, u=Depends(superadmin)):
    b = await req.json()
    a = q("SELECT * FROM partner_apps WHERE id=?", (aid,), one=True)
    if not a or a["status"] != "pending":
        raise HTTPException(400, "This sign-up is already handled")
    reason = (b.get("reason") or "").strip()[:200]
    x("UPDATE partner_apps SET status='rejected', decided=?, decided_by=?, reason=? WHERE id=?",
      (now(), u["id"], reason, aid))
    if a["email"]:
        mailer.send(a["email"], f"Your sign-up with {C.BRAND['name']}", "About your sign-up",
                    mailer.para(f"Thank you for signing up <b>{mailer.esc(a['org'])}</b>. We cannot take it forward "
                                f"right now." + (f" Reason: {mailer.esc(reason)}" if reason else ""))
                    + mailer.para(f"Questions? Call {mailer.esc(C.BRAND['support_phone'])}.", muted=True),
                    "partner_reject")
    audit(u, "reject_signup", a["org"])
    return {"ok": True}


@router.post("/api/admin/logins")
async def create_login(req: Request, u=Depends(superadmin)):
    """Admin makes a login for an existing lab, clinic, shop or distributor, with ID = mobile or email."""
    b = await req.json()
    kind = b.get("kind")
    if kind not in ROLE_OF:
        raise HTTPException(400, "Choose the business")
    table = {"lab": "labs", "clinic": "clinics", "shop": "distributors", "distributor": "distributors"}[kind]
    p = q(f"SELECT * FROM {table} WHERE id=?", (b.get("partner_id"),), one=True)
    if not p:
        raise HTTPException(400, "Choose the business")
    name = (b.get("name") or "").strip() or f"{p['name']} · Login"
    login_by = "email" if b.get("login_by") == "email" else "phone"
    return make_login(kind, p["id"], name, login_by, b.get("phone"), b.get("email"), u)
