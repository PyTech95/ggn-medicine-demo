"""v9 (client, 19 Dec 2026): field visits. Riders also visit labs, diagnostic centres, clinics and shops for marketing
and checks. They start the day with a selfie, find or add the place, ride there, check in, take the front photo (and
any letterhead or card), record what was said (voice or text) with the contact person, and submit.

Admin sees each person's day on a map: the GPS route, where they stopped and for how long, every visit with its
photos and notes, km, moving and idle time, visits and jobs. Admin assigns visits, and assigns a verifier to recheck
a person's day in the same order. A place visited in the last few days (5 by default) by anyone shows
"Visited on <date> by <name>" and cannot be visited again for marketing until then.
"""
import json
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse

from . import config as C
from . import geo
from .auth import auth, need
from .common import file_url, notify, today_ist
from .db import audit, jl, now, q, setting_raw, x
from .v5 import staff_admin

router = APIRouter()

SCHEMA = """
CREATE TABLE IF NOT EXISTS places(id INTEGER PRIMARY KEY, name TEXT, kind TEXT, sector TEXT DEFAULT '',
  address TEXT DEFAULT '', lat REAL, lng REAL, phone TEXT DEFAULT '', contact_name TEXT DEFAULT '', created_by INTEGER,
  created REAL, active INTEGER DEFAULT 1, sample INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS visits(id INTEGER PRIMARY KEY, place_id INTEGER, rider_id INTEGER, kind TEXT DEFAULT 'marketing',
  status TEXT DEFAULT 'planned', assigned_by INTEGER, day TEXT, seq INTEGER DEFAULT 0, verifies_id INTEGER,
  started_at REAL, checkin_at REAL, checkin_lat REAL, checkin_lng REAL, dist_m REAL, done_at REAL,
  photos TEXT DEFAULT '[]', voice TEXT DEFAULT '', notes TEXT DEFAULT '', contact_name TEXT DEFAULT '',
  contact_phone TEXT DEFAULT '', outcome TEXT DEFAULT '', follow_up TEXT DEFAULT '', verify_result TEXT DEFAULT '',
  created REAL, sample INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_visits_place ON visits(place_id, status);
CREATE INDEX IF NOT EXISTS ix_visits_rider ON visits(rider_id, day);
CREATE TABLE IF NOT EXISTS track_points(id INTEGER PRIMARY KEY, rider_id INTEGER, ts REAL, lat REAL, lng REAL, acc REAL);
CREATE INDEX IF NOT EXISTS ix_track ON track_points(rider_id, ts);
CREATE TABLE IF NOT EXISTS rider_days(id INTEGER PRIMARY KEY, rider_id INTEGER, day TEXT, start_ts REAL, start_lat REAL,
  start_lng REAL, selfie TEXT DEFAULT '', end_ts REAL, end_lat REAL, end_lng REAL, UNIQUE(rider_id, day));
"""
KINDS = {"lab": "Lab", "diagnostic": "Diagnostic centre", "clinic": "Clinic", "hospital": "Hospital",
         "shop": "Medical shop", "distributor": "Distributor", "other": "Other"}
OUTCOMES = {"wants_join": "Wants to join", "interested": "Interested", "follow_up": "Follow up", "signed_up": "Joined",
            "partner": "Already a partner", "not_interested": "Not interested", "closed": "Closed / not found"}
VERIFY = {"confirmed": "Visit confirmed", "not_met": "They say nobody came", "details_wrong": "Details do not match",
          "closed": "Place closed or not found"}


def migrate():
    from .db import LOCK, conn
    with LOCK:
        conn.executescript(SCHEMA)
        conn.commit()
    if C.DEMO_MODE:
        seed_demo()


def revisit_days():
    try:
        return max(0, int(setting_raw("revisit_days") or 5))
    except ValueError:
        return 5


def geofence_m():
    try:
        return max(50, int(setting_raw("visit_geofence_m") or 300))
    except ValueError:
        return 300


def _rider(u):
    need(u, "rider")
    r = q("SELECT * FROM riders WHERE id=?", (u["rider_id"],), one=True)
    if not r or not r["active"]:
        raise HTTPException(403, "This rider account is not active")
    return r


def rider_dep(u=Depends(auth)):
    return _rider(u)


def day_bounds(day):
    d = datetime.fromisoformat(day)
    start = datetime(d.year, d.month, d.day) - timedelta(hours=5, minutes=30)   # IST midnight in UTC
    t0 = (start - datetime(1970, 1, 1)).total_seconds()
    return t0, t0 + 86400


def _day(v):
    try:
        return datetime.fromisoformat(v).date().isoformat()
    except (TypeError, ValueError):
        return today_ist().isoformat()


# ------------------------------------------------------------------ GPS trail and the day's numbers
def record_point(rider_id, lat, lng, acc=0.0):
    """Called with every location from the rider's phone; keeps a point every ~25 s or ~20 m."""
    last = q("SELECT ts, lat, lng FROM track_points WHERE rider_id=? ORDER BY ts DESC LIMIT 1", (rider_id,), one=True)
    t = now()
    if last and t - last["ts"] < 25 and geo.hav(last["lat"], last["lng"], lat, lng) * 1000 < 20:
        return
    x("INSERT INTO track_points(rider_id,ts,lat,lng,acc) VALUES(?,?,?,?,?)", (rider_id, t, lat, lng, acc))


def day_stats(rider_id, day):
    t0, t1 = day_bounds(day)
    pts = [p for p in q("SELECT ts, lat, lng, acc FROM track_points WHERE rider_id=? AND ts>=? AND ts<? ORDER BY ts",
                        (rider_id, t0, t1)) if (p["acc"] or 0) <= 100]
    km = moving = 0.0
    for a, b in zip(pts, pts[1:]):
        d = geo.hav(a["lat"], a["lng"], b["lat"], b["lng"])
        dt = b["ts"] - a["ts"]
        if dt <= 0:
            continue
        kmh = d / (dt / 3600)
        if dt > 1800:   # the app was closed on the way: count the straight distance between the two points, no moving time
            if d >= 0.05 and kmh < 80:
                km += d
            continue
        if d * 1000 >= 15 and kmh < 120:
            km += d
            if kmh >= 3:
                moving += dt
    # stops: stayed within 120 m for 10 minutes or more
    stops, i = [], 0
    while i < len(pts):
        j = i
        while j + 1 < len(pts) and geo.hav(pts[i]["lat"], pts[i]["lng"], pts[j + 1]["lat"], pts[j + 1]["lng"]) * 1000 <= 120:
            j += 1
        dur = pts[j]["ts"] - pts[i]["ts"]
        if dur >= 600:
            seg = pts[i:j + 1]
            stops.append({"lat": sum(p["lat"] for p in seg) / len(seg), "lng": sum(p["lng"] for p in seg) / len(seg),
                          "from": pts[i]["ts"], "to": pts[j]["ts"], "minutes": round(dur / 60)})
        i = j + 1
    vis = q("SELECT status FROM visits WHERE rider_id=? AND day=?", (rider_id, day))
    jobs = q("SELECT COUNT(*) AS n FROM bookings WHERE rider_id=? AND ((delivered_at>=? AND delivered_at<?) OR "
             "(collected_at>=? AND collected_at<? AND type='home'))", (rider_id, t0, t1, t0, t1), one=True)["n"]
    dayrow = q("SELECT * FROM rider_days WHERE rider_id=? AND day=?", (rider_id, day), one=True)
    span = 0
    if dayrow and dayrow["start_ts"]:
        span = (dayrow["end_ts"] or min(now(), t1)) - dayrow["start_ts"]
    elif pts:
        span = pts[-1]["ts"] - pts[0]["ts"]
    if not pts and day == today_ist().isoformat():   # demo riders move by simulation, without a trail
        r = q("SELECT km_today FROM riders WHERE id=?", (rider_id,), one=True)
        km = r["km_today"] if r else 0
    return {"km": round(km, 1), "moving_min": round(moving / 60), "idle_min": sum(s["minutes"] for s in stops),
            "on_duty_min": round(max(0, span) / 60), "stops": stops, "points": len(pts),
            "visits_done": sum(1 for v in vis if v["status"] == "done"), "visits_planned": len(vis), "jobs": jobs,
            "day": dict(dayrow) if dayrow else None}


def trail(rider_id, day, max_points=600):
    t0, t1 = day_bounds(day)
    pts = q("SELECT ts, lat, lng FROM track_points WHERE rider_id=? AND ts>=? AND ts<? ORDER BY ts", (rider_id, t0, t1))
    step = max(1, len(pts) // max_points)
    return [[p["lat"], p["lng"], p["ts"]] for p in pts[::step]] + ([[pts[-1]["lat"], pts[-1]["lng"], pts[-1]["ts"]]] if pts and step > 1 else [])


# ------------------------------------------------------------------ places and the "visited recently" rule
def last_done(place_id):
    return q("SELECT v.*, r.name AS rider_name FROM visits v LEFT JOIN riders r ON r.id=v.rider_id WHERE v.place_id=? "
             "AND v.status='done' AND v.kind='marketing' ORDER BY v.done_at DESC LIMIT 1", (place_id,), one=True)


def place_view(p, lat=None, lng=None, me=None):
    p = dict(p)
    p["kind_label"] = KINDS.get(p["kind"], p["kind"])
    lv = last_done(p["id"])
    p["last_visit"] = None
    p["blocked"] = False
    if lv:
        days = (now() - lv["done_at"]) / 86400
        p["last_visit"] = {"on": lv["done_at"], "by": lv["rider_name"] or "", "outcome": OUTCOMES.get(lv["outcome"], ""),
                           "days_ago": int(days)}
        p["blocked"] = days < revisit_days()
    busy = q("SELECT v.id, r.name FROM visits v JOIN riders r ON r.id=v.rider_id WHERE v.place_id=? AND v.status IN "
             "('planned','on_way','checked_in') AND v.kind='marketing' AND v.day=?", (p["id"], today_ist().isoformat()), one=True)
    p["taken_today"] = busy["name"] if busy and (me is None or busy["name"] != me) else ""
    if lat is not None and p["lat"] is not None:
        p["km"] = round(geo.hav(lat, lng, p["lat"], p["lng"]), 1)
    return p


def search_places(text="", lat=None, lng=None, limit=30):
    t = f"%{(text or '').strip().lower()}%"
    rows = q("SELECT * FROM places WHERE active=1 AND (lower(name) LIKE ? OR lower(sector) LIKE ? OR lower(address) LIKE ?)"
             " ORDER BY name LIMIT 400", (t, t, t))
    if lat is not None:
        rows.sort(key=lambda p: geo.hav(lat, lng, p["lat"], p["lng"]) if p["lat"] is not None else 999)
    return rows[:limit]


def _float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


async def _save(file: UploadFile, prefix, ref, kinds=(".jpg", ".jpeg", ".png", ".webp", ".heic")):
    data = await file.read()
    if len(data) > 12 * 1024 * 1024:
        raise HTTPException(400, "The file is too large (max 12 MB)")
    ext = (Path(file.filename or "x.jpg").suffix or ".jpg").lower()[:6]
    if ext not in kinds:
        raise HTTPException(400, "This file type is not allowed here")
    name = f"{prefix}_{ref}_{secrets.token_hex(8)}{ext}"
    (C.UPLOADS / name).write_bytes(data)
    return name


def create_place(b, user):
    name = (b.get("name") or "").strip()[:80]
    lat, lng = _float(b.get("lat")), _float(b.get("lng"))
    if not name:
        raise HTTPException(400, "Enter the name of the place")
    if lat is None or lng is None:
        raise HTTPException(400, "Add the location: use your current location at the place")
    kind = b.get("kind") if b.get("kind") in KINDS else "other"
    for p in q("SELECT * FROM places WHERE active=1 AND lower(name)=?", (name.lower(),)):
        if p["lat"] is not None and geo.hav(lat, lng, p["lat"], p["lng"]) * 1000 < 200:
            return p   # already in the list
    sector = (b.get("sector") or "").strip()[:60]
    if not sector:
        try:
            from .dispatch import check_serviceable
            sector = check_serviceable(lat, lng).get("sector") or ""
        except Exception:
            sector = ""
    pid = x("INSERT INTO places(name,kind,sector,address,lat,lng,phone,contact_name,created_by,created) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (name, kind, sector, (b.get("address") or "").strip()[:200], lat, lng,
             "".join(ch for ch in str(b.get("phone") or "") if ch.isdigit())[-10:],
             (b.get("contact_name") or "").strip()[:60], user["id"], now()))
    return q("SELECT * FROM places WHERE id=?", (pid,), one=True)


def visit_view(v, full=True):
    v = dict(v)
    p = q("SELECT * FROM places WHERE id=?", (v["place_id"],), one=True)
    v["place"] = dict(p) if p else None
    if p:
        v["place"]["kind_label"] = KINDS.get(p["kind"], p["kind"])
    v["photos"] = [{"url": file_url(n) if n != "sample" else None, "kind": k} for k, n in
                   ((ph.get("kind", "other"), ph.get("name")) for ph in jl(v.get("photos"), []))]
    v["voice_url"] = file_url(v["voice"]) if v.get("voice") and v["voice"] != "sample" else None
    v["outcome_label"] = OUTCOMES.get(v.get("outcome") or "", "")
    v["verify_label"] = VERIFY.get(v.get("verify_result") or "", "")
    r = q("SELECT name FROM riders WHERE id=?", (v["rider_id"],), one=True)
    v["rider_name"] = r["name"] if r else ""
    if v.get("verifies_id"):
        o = q("SELECT v.*, r.name AS rider_name FROM visits v LEFT JOIN riders r ON r.id=v.rider_id WHERE v.id=?",
              (v["verifies_id"],), one=True)
        v["verifies"] = {"id": o["id"], "by": o["rider_name"], "on": o["done_at"], "contact_name": o["contact_name"],
                         "contact_phone": o["contact_phone"], "notes": o["notes"],
                         "outcome": OUTCOMES.get(o["outcome"], "")} if o else None
    if p and not full:
        v.pop("photos", None)
    return v


def best_order(start, pts):
    """Visiting order with the shortest ride: nearest place first, then 2-opt swaps. pts: [(key, lat, lng)]."""
    pts = [p for p in pts if p[1] is not None]
    if len(pts) < 2:
        return [p[0] for p in pts]
    d = lambda a, b: geo.hav(a[1], a[2], b[1], b[2])
    cur = (None, start[0], start[1]) if start and start[0] is not None else pts[0]
    left, path = list(pts), []
    while left:
        nxt = min(left, key=lambda p: d(cur, p))
        path.append(nxt)
        left.remove(nxt)
        cur = nxt
    origin = (None, start[0], start[1]) if start and start[0] is not None else None
    def length(seq):
        tot = d(origin, seq[0]) if origin else 0
        return tot + sum(d(a, b) for a, b in zip(seq, seq[1:]))
    better = True
    while better:
        better = False
        for i in range(len(path) - 1):
            for j in range(i + 1, len(path)):
                cand = path[:i] + path[i:j + 1][::-1] + path[j + 1:]
                if length(cand) + 1e-9 < length(path):
                    path, better = cand, True
    return [p[0] for p in path]


def reorder_day(rider_id, day):
    """Numbers the person's open visits of a day in the shortest-route order from where they are now."""
    r = q("SELECT lat, lng FROM riders WHERE id=?", (rider_id,), one=True)
    start = (r["lat"], r["lng"]) if r and r["lat"] is not None else None
    if not start:
        dr = q("SELECT start_lat, start_lng FROM rider_days WHERE rider_id=? AND day=?", (rider_id, day), one=True)
        start = (dr["start_lat"], dr["start_lng"]) if dr and dr["start_lat"] is not None else None
    vs = q("SELECT v.id, p.lat, p.lng FROM visits v JOIN places p ON p.id=v.place_id WHERE v.rider_id=? AND v.day=? "
           "AND v.status IN ('planned','on_way') ORDER BY v.seq", (rider_id, day))
    base = q("SELECT COALESCE(MAX(seq),0) AS m FROM visits WHERE rider_id=? AND day=? AND status NOT IN ('planned','on_way')",
             (rider_id, day), one=True)["m"]
    for k, vid in enumerate(best_order(start, [(v["id"], v["lat"], v["lng"]) for v in vs]), 1):
        x("UPDATE visits SET seq=? WHERE id=?", (base + k, vid))


def route_url(stops, origin=None):
    """A Google Maps link that rides through the stops in order (up to 9 waypoints in one link)."""
    pts = [f"{s['lat']},{s['lng']}" for s in stops if s.get("lat") is not None]
    if not pts:
        return None
    url = "https://www.google.com/maps/dir/?api=1&travelmode=two-wheeler"
    if origin:
        url += f"&origin={origin[0]},{origin[1]}"
    url += f"&destination={pts[-1]}"
    if len(pts) > 1:
        url += "&waypoints=" + quote("|".join(pts[:-1][:9]))
    return url


# ------------------------------------------------------------------ rider: the day, places and visits
@router.get("/api/rider/field")
def rider_field(day: str = "", r=Depends(rider_dep)):
    d = _day(day) if day else today_ist().isoformat()
    vs = q("SELECT * FROM visits WHERE rider_id=? AND day=? ORDER BY CASE status WHEN 'done' THEN 2 ELSE 1 END, seq, id",
           (r["id"], d))
    views = [visit_view(v, full=False) for v in vs]
    left = [v["place"] for v in views if v["status"] != "done" and v.get("place")]
    st = day_stats(r["id"], d)
    st.pop("stops", None)
    hist = q("SELECT day, COUNT(*) AS n, SUM(status='done') AS done FROM visits WHERE rider_id=? GROUP BY day ORDER BY day DESC LIMIT 14",
             (r["id"],))
    return {"day": d, "stats": st, "visits": views, "route_url": route_url(left, (r["lat"], r["lng"]) if r["lat"] else None),
            "history": hist, "revisit_days": revisit_days(), "outcomes": OUTCOMES, "verify": VERIFY, "kinds": KINDS}


@router.post("/api/rider/day/start")
async def day_start(lat: str = Form(""), lng: str = Form(""), selfie: UploadFile | None = File(None), r=Depends(rider_dep)):
    d = today_ist().isoformat()
    ex = q("SELECT * FROM rider_days WHERE rider_id=? AND day=?", (r["id"], d), one=True)
    if ex:
        return {"ok": True, "already": True}
    if selfie is None or not selfie.filename:
        raise HTTPException(400, "Take a selfie to start your day")
    name = await _save(selfie, "selfie", r["id"])
    la, ln = _float(lat), _float(lng)
    x("INSERT INTO rider_days(rider_id,day,start_ts,start_lat,start_lng,selfie) VALUES(?,?,?,?,?,?)",
      (r["id"], d, now(), la, ln, name))
    if la is not None:
        record_point(r["id"], la, ln)
    if r["status"] == "offline":
        x("UPDATE riders SET status='available' WHERE id=?", (r["id"],))
    return {"ok": True}


@router.post("/api/rider/day/end")
async def day_end(req: Request, r=Depends(rider_dep)):
    b = await req.json()
    d = today_ist().isoformat()
    if not q("SELECT id FROM rider_days WHERE rider_id=? AND day=?", (r["id"], d), one=True):
        raise HTTPException(400, "Start your day first")
    x("UPDATE rider_days SET end_ts=?, end_lat=?, end_lng=? WHERE rider_id=? AND day=?",
      (now(), _float(b.get("lat")), _float(b.get("lng")), r["id"], d))
    return {"ok": True}


@router.get("/api/places")
def places(text: str = "", lat: str = "", lng: str = "", u=Depends(auth)):
    if u["role"] not in ("rider", "admin"):
        raise HTTPException(403, "Not allowed")
    la, ln = _float(lat), _float(lng)
    me = None
    if u["role"] == "rider":
        r = q("SELECT name FROM riders WHERE id=?", (u["rider_id"],), one=True)
        me = r["name"] if r else None
    return {"places": [place_view(p, la, ln, me) for p in search_places(text, la, ln)], "kinds": KINDS,
            "revisit_days": revisit_days()}


@router.post("/api/places")
async def add_place(req: Request, u=Depends(auth)):
    if u["role"] not in ("rider", "admin"):
        raise HTTPException(403, "Not allowed")
    return place_view(create_place(await req.json(), u))


@router.post("/api/rider/visits")
async def new_visit(req: Request, r=Depends(rider_dep)):
    """A visit the rider starts himself (a marketing visit), today, at a place from the list."""
    b = await req.json()
    p = q("SELECT * FROM places WHERE id=? AND active=1", (int(b.get("place_id") or 0),), one=True)
    if not p:
        raise HTTPException(404, "Place not found")
    d = today_ist().isoformat()
    mine = q("SELECT * FROM visits WHERE rider_id=? AND place_id=? AND day=? AND status!='cancelled'", (r["id"], p["id"], d), one=True)
    if mine:
        return visit_view(mine)
    pv = place_view(p, me=r["name"])
    if pv["blocked"]:
        lv = pv["last_visit"]
        raise HTTPException(400, f"{p['name']} was visited on {datetime.utcfromtimestamp(lv['on'] + 19800):%d %b} by "
                                 f"{lv['by']}. The next visit is allowed after {revisit_days()} days.")
    if pv["taken_today"]:
        raise HTTPException(400, f"{pv['taken_today']} is visiting {p['name']} today.")
    seq = (q("SELECT MAX(seq) AS m FROM visits WHERE rider_id=? AND day=?", (r["id"], d), one=True)["m"] or 0) + 1
    vid = x("INSERT INTO visits(place_id,rider_id,kind,status,day,seq,created) VALUES(?,?,'marketing','planned',?,?,?)",
            (p["id"], r["id"], d, seq, now()))
    return visit_view(q("SELECT * FROM visits WHERE id=?", (vid,), one=True))


def _my_visit(vid, r):
    v = q("SELECT * FROM visits WHERE id=?", (vid,), one=True)
    if not v or v["rider_id"] != r["id"]:
        raise HTTPException(404, "Visit not found")
    return v


@router.get("/api/rider/visits/{vid}")
def get_visit(vid: int, r=Depends(rider_dep)):
    v = visit_view(_my_visit(vid, r))
    if v.get("place"):
        pv = place_view(q("SELECT * FROM places WHERE id=?", (v["place_id"],), one=True), me=r["name"])
        v["place"]["last_visit"] = pv["last_visit"] if not (pv["last_visit"] and v["done_at"] and abs(pv["last_visit"]["on"] - v["done_at"]) < 1) else None
    v["geofence_m"] = geofence_m()
    v["outcomes"], v["verify"] = OUTCOMES, VERIFY
    return v


@router.post("/api/rider/visits/{vid}/start")
def start_ride(vid: int, r=Depends(rider_dep)):
    v = _my_visit(vid, r)
    if v["status"] in ("done", "cancelled"):
        raise HTTPException(400, "This visit is closed")
    x("UPDATE visits SET status=CASE WHEN status='planned' THEN 'on_way' ELSE status END, started_at=COALESCE(started_at, ?) "
      "WHERE id=?", (now(), vid))
    return get_visit(vid, r)


@router.post("/api/rider/visits/{vid}/checkin")
async def check_in(vid: int, req: Request, r=Depends(rider_dep)):
    v = _my_visit(vid, r)
    if v["status"] in ("done", "cancelled"):
        raise HTTPException(400, "This visit is closed")
    b = await req.json()
    la, ln = _float(b.get("lat")), _float(b.get("lng"))
    if la is None:
        raise HTTPException(400, "Turn on location to check in")
    p = q("SELECT * FROM places WHERE id=?", (v["place_id"],), one=True)
    dist = geo.hav(la, ln, p["lat"], p["lng"]) * 1000 if p and p["lat"] is not None else 0
    if dist > geofence_m() and not C.DEMO_MODE:
        raise HTTPException(400, f"You are {dist:.0f} m from {p['name']}. Check in works within {geofence_m()} m.")
    x("UPDATE visits SET status='checked_in', checkin_at=?, checkin_lat=?, checkin_lng=?, dist_m=? WHERE id=?",
      (now(), la, ln, round(dist), vid))
    record_point(r["id"], la, ln)
    return get_visit(vid, r)


@router.post("/api/rider/visits/{vid}/photo")
async def visit_photo(vid: int, kind: str = Form("other"), file: UploadFile = File(...), r=Depends(rider_dep)):
    v = _my_visit(vid, r)
    if v["status"] == "done":
        raise HTTPException(400, "This visit is already submitted")
    if not v["checkin_at"]:
        raise HTTPException(400, "Check in at the place first")
    photos = jl(v["photos"], [])
    if len(photos) >= 8:
        raise HTTPException(400, "Up to 8 photos per visit")
    name = await _save(file, "visit", vid)
    photos.append({"name": name, "kind": "front" if kind == "front" else "other", "ts": now()})
    x("UPDATE visits SET photos=? WHERE id=?", (json.dumps(photos), vid))
    return get_visit(vid, r)


@router.post("/api/rider/visits/{vid}/voice")
async def visit_voice(vid: int, file: UploadFile = File(...), r=Depends(rider_dep)):
    v = _my_visit(vid, r)
    if v["status"] == "done":
        raise HTTPException(400, "This visit is already submitted")
    name = await _save(file, "voice", vid, (".webm", ".ogg", ".m4a", ".mp4", ".aac", ".mp3", ".wav", ".3gp", ".caf"))
    x("UPDATE visits SET voice=? WHERE id=?", (name, vid))
    return get_visit(vid, r)


@router.post("/api/rider/visits/{vid}/done")
async def visit_done(vid: int, req: Request, r=Depends(rider_dep)):
    v = _my_visit(vid, r)
    if v["status"] == "done":
        raise HTTPException(400, "Already submitted")
    if not v["checkin_at"]:
        raise HTTPException(400, "Check in at the place first")
    b = await req.json()
    photo_note = "not_allowed" if b.get("photo_not_allowed") else ""
    if not jl(v["photos"], []) and not photo_note:
        raise HTTPException(400, "Take a photo of the place, or tick “Photo not allowed here”")
    cname = (b.get("contact_name") or "").strip()[:60]
    cphone = "".join(ch for ch in str(b.get("contact_phone") or "") if ch.isdigit())[-10:]
    notes = (b.get("notes") or "").strip()[:2000]
    if not cname:
        raise HTTPException(400, "Enter the name of the person you met")
    if cphone and len(cphone) != 10:
        raise HTTPException(400, "Enter a 10-digit mobile number for the contact, or leave it empty")
    if not notes and not v["voice"]:
        raise HTTPException(400, "Write what was discussed, or record a voice note")
    outcome = b.get("outcome") if b.get("outcome") in OUTCOMES else ""
    vr = b.get("verify_result") if b.get("verify_result") in VERIFY else ""
    if v["kind"] == "verification" and not vr:
        raise HTTPException(400, "Choose what you found about the earlier visit")
    if v["kind"] == "marketing" and not outcome:
        raise HTTPException(400, "Choose how the visit went")
    fu = (b.get("follow_up") or "")[:10]
    x("UPDATE visits SET status='done', done_at=?, notes=?, contact_name=?, contact_phone=?, outcome=?, follow_up=?, "
      "verify_result=?, photo_note=? WHERE id=?", (now(), notes, cname, cphone, outcome, fu, vr, photo_note, vid))
    p = q("SELECT * FROM places WHERE id=?", (v["place_id"],), one=True)
    if p and cname and not p["contact_name"]:
        x("UPDATE places SET contact_name=?, phone=CASE WHEN phone='' THEN ? ELSE phone END WHERE id=?", (cname, cphone, p["id"]))
    if vr in ("not_met", "details_wrong", "closed") and v.get("verifies_id"):
        o = q("SELECT v.*, r.name AS rider_name FROM visits v LEFT JOIN riders r ON r.id=v.rider_id WHERE v.id=?",
              (v["verifies_id"],), one=True)
        from .common import notify_role
        notify_role("admin", "Visit check: problem found", f"{p['name'] if p else 'A place'}: {VERIFY[vr]} "
                    f"(visit by {o['rider_name'] if o else '?'})", "#/admin/field", email=True)
    return get_visit(vid, r)


@router.post("/api/rider/visits/{vid}/cancel")
def cancel_visit(vid: int, r=Depends(rider_dep)):
    v = _my_visit(vid, r)
    if v["status"] == "done":
        raise HTTPException(400, "A submitted visit cannot be cancelled")
    if v["assigned_by"]:
        raise HTTPException(400, "Assigned visits can be moved only by Admin. Add a note on the visit instead.")
    x("UPDATE visits SET status='cancelled' WHERE id=?", (vid,))
    return {"ok": True}


# ------------------------------------------------------------------ admin: the map of a day, assigning and checking
@router.get("/api/admin/field")
def admin_field(day: str = "", u=Depends(staff_admin)):
    d = _day(day) if day else today_ist().isoformat()
    t0, t1 = day_bounds(d)
    ids = {r["id"] for r in q("SELECT rider_id AS id FROM visits WHERE day=?", (d,))}
    ids |= {r["id"] for r in q("SELECT DISTINCT rider_id AS id FROM track_points WHERE ts>=? AND ts<?", (t0, t1))}
    ids |= {r["id"] for r in q("SELECT rider_id AS id FROM rider_days WHERE day=?", (d,))}
    out = []
    for r in q("SELECT id, name, phone, skill, status, lat, lng, last_update, active FROM riders ORDER BY name"):
        if not r["active"] and r["id"] not in ids:
            continue   # someone who has left shows only on the days they worked
        st = day_stats(r["id"], d) if r["id"] in ids else None
        if st:
            st.pop("stops", None)
        out.append({**r, "stats": st})
    out.sort(key=lambda r: (r["stats"] is None, -(r["stats"]["visits_done"] if r["stats"] else 0), r["name"]))
    return {"day": d, "riders": out, "revisit_days": revisit_days(), "kinds": KINDS}


@router.get("/api/admin/field/{rid}")
def admin_field_rider(rid: int, day: str = "", u=Depends(staff_admin)):
    d = _day(day) if day else today_ist().isoformat()
    r = q("SELECT id, name, phone, skill, status, lat, lng, active FROM riders WHERE id=?", (rid,), one=True)
    if not r:
        raise HTTPException(404, "Rider not found")
    t0, t1 = day_bounds(d)
    st = day_stats(rid, d)
    if st["day"] and st["day"].get("selfie"):
        st["day"]["selfie_url"] = file_url(st["day"]["selfie"]) if st["day"]["selfie"] != "sample" else None
    vs = [visit_view(v) for v in q("SELECT * FROM visits WHERE rider_id=? AND day=? ORDER BY COALESCE(done_at, 9e12), seq, id", (rid, d))]
    jobs = q("SELECT id, code, type, status, drop_name, patient_name, drop_lat, drop_lng, lat, lng, delivered_at, collected_at "
             "FROM bookings WHERE rider_id=? AND ((delivered_at>=? AND delivered_at<?) OR (collected_at>=? AND collected_at<?))",
             (rid, t0, t1, t0, t1))
    done_stops = [v["place"] for v in vs if v["status"] == "done" and v.get("place")]
    return {"rider": r, "day": d, "stats": st, "trail": trail(rid, d), "visits": vs, "jobs": jobs,
            "route_url": route_url(done_stops)}


@router.get("/api/admin/places")
def admin_places(text: str = "", u=Depends(staff_admin)):
    rows = search_places(text, limit=300)
    out = []
    for p in rows:
        pv = place_view(p)
        pv["visits"] = q("SELECT COUNT(*) AS n FROM visits WHERE place_id=? AND status='done'", (p["id"],), one=True)["n"]
        out.append(pv)
    return {"places": out, "kinds": KINDS}


@router.post("/api/admin/field/assign")
async def assign(req: Request, u=Depends(staff_admin)):
    b = await req.json()
    rid = int(b.get("rider_id") or 0)
    r = q("SELECT * FROM riders WHERE id=? AND active=1", (rid,), one=True)
    if not r:
        raise HTTPException(400, "Choose a person")
    d = _day(b.get("day"))
    seq0 = q("SELECT MAX(seq) AS m FROM visits WHERE rider_id=? AND day=?", (rid, d), one=True)["m"] or 0
    made = 0
    if b.get("verify_rider_id"):   # recheck another person's visits of a day, in the same order
        vd = _day(b.get("verify_day"))
        src = q("SELECT * FROM visits WHERE rider_id=? AND day=? AND status='done' AND kind='marketing' ORDER BY done_at",
                (int(b["verify_rider_id"]), vd))
        if not src:
            raise HTTPException(400, "That person has no submitted visits on that day")
        if int(b["verify_rider_id"]) == rid:
            raise HTTPException(400, "Choose someone else to check these visits")
        for v in src:
            if q("SELECT id FROM visits WHERE verifies_id=? AND status!='cancelled'", (v["id"],), one=True):
                continue
            made += 1
            x("INSERT INTO visits(place_id,rider_id,kind,status,assigned_by,day,seq,verifies_id,created) "
              "VALUES(?,?,'verification','planned',?,?,?,?,?)", (v["place_id"], rid, u["id"], d, seq0 + made, v["id"], now()))
    else:
        ids = [int(i) for i in (b.get("place_ids") or []) if str(i).isdigit()]
        if not ids:
            raise HTTPException(400, "Choose the places")
        for pid in ids:
            p = q("SELECT * FROM places WHERE id=? AND active=1", (pid,), one=True)
            if not p or q("SELECT id FROM visits WHERE place_id=? AND rider_id=? AND day=? AND status!='cancelled'", (pid, rid, d), one=True):
                continue
            made += 1
            x("INSERT INTO visits(place_id,rider_id,kind,status,assigned_by,day,seq,created) VALUES(?,?,'marketing','planned',?,?,?,?)",
              (pid, rid, u["id"], d, seq0 + made, now()))
    if not made:
        raise HTTPException(400, "Nothing new to assign: these visits are already on the list")
    if b.get("auto_order", True) and not b.get("verify_rider_id"):
        reorder_day(rid, d)
    ru = q("SELECT id FROM users WHERE rider_id=? AND role='rider'", (rid,), one=True)
    if ru:
        notify(ru["id"], "New visits for you", f"{made} place{'s' if made > 1 else ''} to visit on {d}, numbered in route "
               "order. Open Visits and tap Route.", "#/r/visits")
    audit(u, "assign_visits", f"{r['name']} {d} {made}")
    return {"ok": True, "made": made}


@router.post("/api/admin/visits/{vid}/cancel")
def admin_cancel(vid: int, u=Depends(staff_admin)):
    v = q("SELECT * FROM visits WHERE id=?", (vid,), one=True)
    if not v or v["status"] == "done":
        raise HTTPException(400, "Only open visits can be removed")
    x("UPDATE visits SET status='cancelled' WHERE id=?", (vid,))
    return {"ok": True}


# ------------------------------------------------------------------ demo: a few places and one worked day
DEMO_PLACES = [
    ("Modern Diagnostics", "diagnostic", "Sector 45", 28.4442, 77.0637), ("City Path Lab", "lab", "Sector 46", 28.4385, 77.0591),
    ("Care Clinic", "clinic", "Sector 47", 28.4290, 77.0510), ("Sohna Road Imaging", "diagnostic", "Sector 48", 28.4196, 77.0398),
    ("Aravali Medicos", "shop", "Sector 49", 28.4134, 77.0563), ("Sunrise Hospital", "hospital", "Sector 51", 28.4325, 77.0712),
    ("Health First Clinic", "clinic", "Sector 52", 28.4383, 77.0787), ("Wellness Chemists", "shop", "Sector 56", 28.4237, 77.1013),
    ("Golf Course Path Lab", "lab", "Sector 54", 28.4335, 77.1057), ("Galleria Medical Hall", "shop", "DLF Phase 4", 28.4677, 77.0817),
]


def seed_demo():
    """Sample places and one worked day for a demo rider, so the Admin map shows something. Demo only."""
    if q("SELECT id FROM places LIMIT 1", one=True):
        return
    rider = q("SELECT * FROM riders WHERE active=1 ORDER BY id LIMIT 1", one=True)
    if not rider:
        return
    t = now()
    pids = []
    for name, kind, sector, la, ln in DEMO_PLACES:
        pids.append(x("INSERT INTO places(name,kind,sector,address,lat,lng,created_by,created,sample) VALUES(?,?,?,?,?,?,?,?,1)",
                      (name, kind, sector, f"{sector}, Gurugram", la, ln, None, t)))
    d = today_ist().isoformat()
    t0, _ = day_bounds(d)
    start = t0 + 9 * 3600 + 30 * 60   # 9:30 am
    x("INSERT OR IGNORE INTO rider_days(rider_id,day,start_ts,start_lat,start_lng,selfie) VALUES(?,?,?,?,?,'sample')",
      (rider["id"], d, start, 28.4446, 77.0653))
    ts, la0, ln0 = start, 28.4446, 77.0653
    plan = [(0, "interested", "Met the lab manager; wants rates for home collection in Sector 45.", "Rahul Mehta"),
            (1, "follow_up", "Owner was out. Left our card; call back on Monday.", "Front desk"),
            (2, "signed_up", "Doctor agreed to send samples on our two-hour rounds.", "Dr. Kapoor"),
            (3, "not_interested", "They have their own collection team.", "Manager")]
    for k, (i, outcome, notes, cname) in enumerate(plan):
        _, _, _, la, ln = DEMO_PLACES[i]
        for s in range(1, 13):   # ride there in 12 points
            ts += 90
            x("INSERT INTO track_points(rider_id,ts,lat,lng,acc) VALUES(?,?,?,?,10)",
              (rider["id"], ts, la0 + (la - la0) * s / 12, ln0 + (ln - ln0) * s / 12))
        arrive = ts
        for s in range(5):   # stay about 20 minutes
            ts += 240
            x("INSERT INTO track_points(rider_id,ts,lat,lng,acc) VALUES(?,?,?,?,8)", (rider["id"], ts, la + 0.00005 * s, ln))
        x("INSERT INTO visits(place_id,rider_id,kind,status,day,seq,started_at,checkin_at,checkin_lat,checkin_lng,dist_m,"
          "done_at,photos,notes,contact_name,contact_phone,outcome,created,sample) VALUES(?,?,'marketing','done',?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
          (pids[i], rider["id"], d, k + 1, arrive - 1080, arrive, la, ln, 18, ts, json.dumps([{"name": "sample", "kind": "front"}]),
           notes, cname, "98100" + str(10000 + k * 1111)[-5:], outcome, t))
        la0, ln0 = la, ln
    for k, i in enumerate((5, 6)):   # still to do today
        x("INSERT INTO visits(place_id,rider_id,kind,status,day,seq,created,sample) VALUES(?,?,'marketing','planned',?,?,?,1)",
          (pids[i], rider["id"], d, 10 + k, t))


# ------------------------------------------------------------------ clinics joining through their lab
def lab_join_token(lab_id):
    from .common import sign
    return f"{lab_id}.{sign(f'labjoin:{lab_id}')[:12]}"


def _lab_from_token(tok):
    try:
        lid = int(str(tok).split(".", 1)[0])
    except ValueError:
        return None
    if tok != lab_join_token(lid):
        return None
    return q("SELECT * FROM labs WHERE id=?", (lid,), one=True)


@router.get("/api/lab/join-link")
def lab_join_link(u=Depends(auth)):
    from .v5 import lab_of_user
    from .common import abs_url
    lab = lab_of_user(u)
    return {"link": abs_url(f"/join/clinic/{lab_join_token(lab['id'])}"), "lab": lab["name"]}


@router.get("/join/clinic/{tok}", response_class=HTMLResponse)
def clinic_join_page(tok: str, req: Request):
    """A form a lab shares on WhatsApp with its clinics: the clinic fills it in at the clinic, with its location."""
    from .site import page
    lab = _lab_from_token(tok)
    B = C.BRAND
    E = __import__("html").escape
    if not lab:
        return page(req, "Link not valid", "This link is not valid.", '<section class="wrap narrow pad"><h1>This link is not '
                    'valid</h1><p>Ask your lab for a new link, or <a href="/signup">sign up here</a>.</p></section>', "/join", noindex=True)
    body = f"""<section class="wrap narrow pad join"><h1>Join {E(B['name'])} with {E(lab['name'])}</h1>
<p class="lead">Fill this in <b>at your clinic</b>, so riders can find you to pick up samples for {E(lab['name'])}. Our team
checks it and sends your login ID and password.</p>
<form id="jcf" class="jform" onsubmit="return joinClinic(event)">
<label for="jn">Clinic name</label><input id="jn" required maxlength="80">
<label for="jd">Doctor</label><input id="jd" maxlength="60">
<label for="jp">Mobile number (becomes your login)</label><input id="jp" required inputmode="numeric" maxlength="10" pattern="[6-9][0-9]{{9}}">
<label for="ja">Address</label><input id="ja" maxlength="160" placeholder="Shop number, market, sector">
<label>Location</label><button type="button" class="btn ghost" id="jl" onclick="joinLoc()">Use my current location</button>
<label for="jm">or paste a Google Maps / WhatsApp location link</label><input id="jm" placeholder="https://maps.google.com/?q=...">
<p id="jls" class="small muted"></p>
<button class="btn" type="submit">Send</button><p id="jout" class="small" aria-live="polite"></p></form></section>
<script>
var JL=null;
function joinLoc(){{var s=document.getElementById('jls');s.textContent='Finding your location…';
if(!navigator.geolocation){{s.textContent='This phone cannot share a location; paste a maps link instead.';return}}
navigator.geolocation.getCurrentPosition(function(p){{JL={{lat:p.coords.latitude,lng:p.coords.longitude}};s.textContent='Location added ('+JL.lat.toFixed(5)+', '+JL.lng.toFixed(5)+').'}},
function(){{s.textContent='Location is off. Allow location for this browser, or paste a maps link.'}},{{enableHighAccuracy:true,timeout:15000}})}}
function joinClinic(e){{e.preventDefault();var o=document.getElementById('jout');o.textContent='Sending…';
var b={{name:jn.value,doctor:jd.value,phone:jp.value,address:ja.value,maps_link:jm.value}};if(JL){{b.lat=JL.lat;b.lng=JL.lng}}
fetch(location.pathname,{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(b)}}).then(function(r){{return r.json()}})
.then(function(d){{if(d.ok){{document.getElementById('jcf').innerHTML='<h2>Thank you</h2><p>We have your clinic. Our team will call you and send your login ID and password.</p>'}}else{{o.textContent=d.error||'Could not send'}}}})
.catch(function(){{o.textContent='Could not send. Check the internet and try again.'}});return false}}
</script>"""
    return page(req, f"Join {B['name']} with {lab['name']}", f"Clinic sign-up for {lab['name']} on {B['name']}.", body,
                f"/join/clinic/{tok}", noindex=True)


@router.post("/join/clinic/{tok}")
async def clinic_join(tok: str, req: Request):
    from .common import notify_role
    from .v5 import _add_clinic
    lab = _lab_from_token(tok)
    if not lab:
        raise HTTPException(404, "This link is not valid")
    b = await req.json()
    link = b.get("maps_link") or ""
    la, ln = _float(b.get("lat")), _float(b.get("lng"))
    if la is not None and ln is not None and not link:
        link = f"{la},{ln}"
    cid = _add_clinic(lab["id"], b.get("name"), b.get("phone"), b.get("address"), b.get("doctor"), link)
    notify_role("admin", "Clinic sign-up through a lab", f"{(b.get('name') or '').strip()} via {lab['name']}"
                f"{' (location shared)' if link else ' (no location yet)'}", "#/admin/partners", email=True)
    notify_role("lab", "A clinic filled in your form", f"{(b.get('name') or '').strip()} is waiting for activation",
                "#/lab/clinics", lab_id=lab["id"])
    return {"ok": True, "clinic_id": cid}
