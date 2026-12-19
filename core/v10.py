"""v10 (client, 19 Dec 2026): visits that riders do from Monday 21 Dec.

Rider: Visits tab → "+" → one screen at the place: name and type of the place, photos (or "Photo not allowed here"),
contact person and number, voice note or text, how it went → Submit. The phone's location at that moment is saved
with the visit (a Google Maps link). Every visit is kept on the server: the rider sees his own list, and the company
keeps everything even after the person leaves (people who leave are only switched off, never deleted).

Admin: the list of all visits (by month, person, type, result) with a CSV download, the month report per person
(days on duty, km, visits, places, jobs), and the day map from v9. A copy of the database is saved every day.
"""
import csv
import io
import json
import shutil
import sqlite3
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response

from . import config as C
from . import geo
from .common import fmt_ts, today_ist
from .db import audit, jl, now, q, x
from .v5 import staff_admin
from .auth import auth
from .v9 import (KINDS, OUTCOMES, _float, _rider, _save, create_place, day_bounds, day_stats, geofence_m, place_view,
                 record_point, revisit_days, rider_dep, visit_view)

router = APIRouter()

COLS = [("visits", "photo_note", "TEXT DEFAULT ''"), ("visits", "via", "TEXT DEFAULT ''"), ("visits", "acc", "REAL")]


def migrate():
    from .db import LOCK, conn
    with LOCK:
        for table, col, decl in COLS:
            have = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
            if col not in have:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
        conn.commit()


def maps_link(lat, lng):
    return f"https://www.google.com/maps?q={lat:.6f},{lng:.6f}" if lat is not None and lng is not None else ""


def _digits(v):
    return "".join(ch for ch in str(v or "") if ch.isdigit())


def _month(m):
    try:
        d = datetime.strptime((m or "")[:7], "%Y-%m").date()
    except ValueError:
        d = today_ist().replace(day=1)
    end = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return d, end   # first day of the month, first day of the next month


# ------------------------------------------------------------------ rider: one-screen visit
@router.post("/api/rider/visits/quick")
async def quick_visit(place_id: str = Form(""), name: str = Form(""), kind: str = Form("clinic"), address: str = Form(""),
                      lat: str = Form(""), lng: str = Form(""), acc: str = Form(""), contact_name: str = Form(""),
                      contact_phone: str = Form(""), notes: str = Form(""), outcome: str = Form(""),
                      follow_up: str = Form(""), photo_not_allowed: str = Form(""), kinds: str = Form(""),
                      photos: list[UploadFile] | None = File(None), voice: UploadFile | None = File(None),
                      u=Depends(auth)):
    r = _rider(u)
    la, ln, ac = _float(lat), _float(lng), _float(acc)
    if la is None or ln is None:
        raise HTTPException(400, "Turn on location: the visit is saved with the place's location")
    cname = contact_name.strip()[:60]
    cphone = _digits(contact_phone)
    if cphone.startswith("91") and len(cphone) == 12:
        cphone = cphone[2:]
    if not cname:
        raise HTTPException(400, "Enter the name of the person you met")
    if len(cphone) not in (10, 11):
        raise HTTPException(400, "Enter their mobile number (10 digits) or the landline with 0")
    if outcome not in OUTCOMES:
        raise HTTPException(400, "Choose how the visit went")
    files = [f for f in (photos or []) if f and f.filename]
    if len(files) > 8:
        raise HTTPException(400, "Up to 8 photos per visit")
    if not files and not photo_not_allowed:
        raise HTTPException(400, "Take a photo of the place, or tick “Photo not allowed here”")

    d = today_ist().isoformat()
    if place_id.strip().isdigit():
        p = q("SELECT * FROM places WHERE id=? AND active=1", (int(place_id),), one=True)
        if not p:
            raise HTTPException(404, "Place not found")
    else:
        if not name.strip():
            raise HTTPException(400, "Enter the name of the place")
        p = create_place({"name": name, "kind": kind, "address": address, "lat": la, "lng": ln,
                          "contact_name": cname, "phone": cphone[-10:]}, u)
    planned = q("SELECT * FROM visits WHERE rider_id=? AND place_id=? AND day=? AND status NOT IN ('done','cancelled') "
                "AND kind='marketing'", (r["id"], p["id"], d), one=True)
    if not planned:
        if q("SELECT id FROM visits WHERE rider_id=? AND place_id=? AND day=? AND status='done'", (r["id"], p["id"], d), one=True):
            raise HTTPException(400, f"You have already submitted a visit to {p['name']} today")
        pv = place_view(p, me=r["name"])
        if pv["blocked"]:
            lv = pv["last_visit"]
            raise HTTPException(400, f"{p['name']} was visited on {datetime.utcfromtimestamp(lv['on'] + 19800):%d %b} by "
                                     f"{lv['by']}. The next visit is allowed after {revisit_days()} days.")
        if pv["taken_today"]:
            raise HTTPException(400, f"{pv['taken_today']} is visiting {p['name']} today.")
    dist = round(geo.hav(la, ln, p["lat"], p["lng"]) * 1000) if p["lat"] is not None else 0
    t = now()
    if planned:
        vid = planned["id"]
    else:
        seq = (q("SELECT MAX(seq) AS m FROM visits WHERE rider_id=? AND day=?", (r["id"], d), one=True)["m"] or 0) + 1
        vid = x("INSERT INTO visits(place_id,rider_id,kind,status,day,seq,created) VALUES(?,?,'marketing','planned',?,?,?)",
                (p["id"], r["id"], d, seq, t))
    saved = []
    kl = [k.strip() for k in kinds.split(",")] if kinds else []
    for i, f in enumerate(files):
        k = kl[i] if i < len(kl) and kl[i] in ("front", "meeting", "other") else ("front" if i == 0 else "other")
        saved.append({"name": await _save(f, "visit", vid), "kind": k, "ts": t})
    vname = ""
    if voice is not None and voice.filename:
        vname = await _save(voice, "voice", vid, (".webm", ".ogg", ".m4a", ".mp4", ".aac", ".mp3", ".wav", ".3gp", ".caf"))
    x("UPDATE visits SET status='done', checkin_at=COALESCE(checkin_at, ?), checkin_lat=?, checkin_lng=?, dist_m=?, "
      "done_at=?, photos=?, voice=?, notes=?, contact_name=?, contact_phone=?, outcome=?, follow_up=?, photo_note=?, "
      "via='quick', acc=? WHERE id=?",
      (t, la, ln, dist, t, json.dumps(saved), vname, notes.strip()[:2000], cname, cphone, outcome, follow_up[:10],
       "not_allowed" if photo_not_allowed and not saved else "", ac, vid))
    if not p["contact_name"]:
        x("UPDATE places SET contact_name=?, phone=CASE WHEN phone='' THEN ? ELSE phone END WHERE id=?",
          (cname, cphone[-10:], p["id"]))
    record_point(r["id"], la, ln, ac or 0)
    if dist > max(geofence_m(), (ac or 0) + 100) and not C.DEMO_MODE:
        from .common import notify_role
        notify_role("admin", "Visit far from the place", f"{r['name']} submitted {p['name']} {dist} m away from the "
                    f"saved location", "#/admin/field")
    return visit_view(q("SELECT * FROM visits WHERE id=?", (vid,), one=True))


@router.get("/api/rider/visits")
def my_visits(month: str = "", r=Depends(rider_dep)):
    """The rider's own record of every visit he submitted (his copy; the company keeps the same)."""
    m0, m1 = _month(month)
    rows = q("SELECT * FROM visits WHERE rider_id=? AND status='done' AND day>=? AND day<? ORDER BY done_at DESC",
             (r["id"], m0.isoformat(), m1.isoformat()))
    days = {}
    for v in rows:
        vv = visit_view(v, full=False)
        days.setdefault(v["day"], []).append({"id": v["id"], "place": (vv.get("place") or {}).get("name", ""),
                                              "kind": (vv.get("place") or {}).get("kind_label", ""),
                                              "contact": v["contact_name"], "outcome": vv["outcome_label"] or vv["verify_label"],
                                              "at": v["done_at"]})
    total = q("SELECT COUNT(*) AS n FROM visits WHERE rider_id=? AND status='done'", (r["id"],), one=True)["n"]
    return {"month": m0.isoformat()[:7], "count": len(rows), "total": total,
            "days": [{"day": k, "visits": v} for k, v in sorted(days.items(), reverse=True)]}


@router.post("/api/admin/places/add")
async def admin_add_place(req: Request, u=Depends(staff_admin)):
    b = await req.json()
    if _float(b.get("lat")) is None:
        from .v5 import parse_maps_link
        ll = parse_maps_link(b.get("link"))
        if not ll:
            raise HTTPException(400, "Add the location: paste the Google Maps link with the pin, or tap the place on the map")
        b["lat"], b["lng"] = ll
    p = create_place(b, u)
    audit(u, "add_place", p["name"])
    return place_view(p)


# ------------------------------------------------------------------ admin: all visits, the month report, CSV
def _visit_rows(month, rider="", kind="", outcome="", text=""):
    m0, m1 = _month(month)
    sql = ("SELECT v.*, p.name AS place_name, p.kind AS place_kind, p.sector, p.address, p.lat AS plat, p.lng AS plng, "
           "p.phone AS place_phone, r.name AS rider_name, r.active AS rider_active FROM visits v "
           "LEFT JOIN places p ON p.id=v.place_id LEFT JOIN riders r ON r.id=v.rider_id "
           "WHERE v.status='done' AND v.day>=? AND v.day<?")
    args = [m0.isoformat(), m1.isoformat()]
    if str(rider).isdigit():
        sql += " AND v.rider_id=?"
        args.append(int(rider))
    if kind in KINDS:
        sql += " AND p.kind=?"
        args.append(kind)
    if outcome in OUTCOMES:
        sql += " AND v.outcome=?"
        args.append(outcome)
    if text.strip():
        t = f"%{text.strip().lower()}%"
        sql += " AND (lower(p.name) LIKE ? OR lower(p.sector) LIKE ? OR lower(v.contact_name) LIKE ? OR v.contact_phone LIKE ?)"
        args += [t, t, t, t]
    return m0, q(sql + " ORDER BY v.done_at DESC LIMIT 5000", tuple(args))


def _row_view(v):
    la = v["checkin_lat"] if v["checkin_lat"] is not None else v["plat"]
    ln = v["checkin_lng"] if v["checkin_lng"] is not None else v["plng"]
    ph = jl(v["photos"], [])
    return {"id": v["id"], "day": v["day"], "at": v["done_at"], "place_id": v["place_id"], "place": v["place_name"] or "",
            "kind": KINDS.get(v["place_kind"] or "", v["place_kind"] or ""), "sector": v["sector"] or "",
            "address": v["address"] or "", "rider_id": v["rider_id"], "rider": v["rider_name"] or "",
            "left": not v["rider_active"], "contact": v["contact_name"], "phone": v["contact_phone"],
            "outcome": OUTCOMES.get(v["outcome"] or "", ""), "outcome_key": v["outcome"] or "",
            "check": v["kind"] == "verification", "follow_up": v["follow_up"], "notes": v["notes"],
            "photos": len(ph), "photo_note": v["photo_note"] or "", "voice": bool(v["voice"]),
            "dist_m": v["dist_m"], "map": maps_link(la, ln)}


@router.get("/api/admin/visits")
def admin_visits(month: str = "", rider: str = "", kind: str = "", outcome: str = "", text: str = "",
                 u=Depends(staff_admin)):
    m0, rows = _visit_rows(month, rider, kind, outcome, text)
    items = [_row_view(v) for v in rows]
    by = lambda key: sorted(((k, sum(1 for i in items if i[key] == k)) for k in {i[key] for i in items if i[key]}),
                            key=lambda kv: -kv[1])
    people = q("SELECT id, name, active FROM riders WHERE active=1 OR id IN (SELECT DISTINCT rider_id FROM visits) ORDER BY name")
    return {"month": m0.isoformat()[:7], "items": items, "count": len(items),
            "places": len({i["place_id"] for i in items}), "by_kind": by("kind"), "by_outcome": by("outcome"),
            "by_person": by("rider"), "people": people, "kinds": KINDS, "outcomes": OUTCOMES}


@router.get("/api/admin/visits/{vid}")
def admin_visit(vid: int, u=Depends(staff_admin)):
    v = q("SELECT * FROM visits WHERE id=?", (vid,), one=True)
    if not v:
        raise HTTPException(404, "Visit not found")
    out = visit_view(v)
    out["map"] = maps_link(v["checkin_lat"], v["checkin_lng"])
    return out


@router.get("/api/admin/visits-export.csv")
def visits_csv(month: str = "", rider: str = "", kind: str = "", outcome: str = "", text: str = "",
               u=Depends(staff_admin)):
    m0, rows = _visit_rows(month, rider, kind, outcome, text)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Date", "Time", "Person", "Place", "Type", "Sector", "Address", "Contact person", "Contact number",
                "Result", "Follow-up", "Notes", "Photos", "Voice note", "Metres from saved place", "Location (Google Maps)"])
    for v in rows:
        r = _row_view(v)
        w.writerow([r["day"], fmt_ts(r["at"], "%H:%M"), r["rider"] + (" (left)" if r["left"] else ""), r["place"],
                    r["kind"] + (" · check visit" if r["check"] else ""), r["sector"], r["address"], r["contact"],
                    r["phone"], r["outcome"] or (VERIFY_LABEL(v) if r["check"] else ""), r["follow_up"], r["notes"],
                    r["photos"] or ("not allowed" if r["photo_note"] else 0), "yes" if r["voice"] else "",
                    r["dist_m"] if r["dist_m"] is not None else "", r["map"]])
    audit(u, "export_visits", m0.isoformat()[:7])
    return Response("\ufeff" + out.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="visits-{m0:%Y-%m}.csv"'})


def VERIFY_LABEL(v):
    from .v9 import VERIFY
    return VERIFY.get(v["verify_result"] or "", "")


@router.get("/api/admin/field-month")
def field_month(month: str = "", rider: str = "", u=Depends(staff_admin)):
    """Per person for the month: days on duty, km, moving and stopped time, visits, places, jobs; with a rider id,
    that person's days one by one."""
    m0, m1 = _month(month)
    last = min(m1 - timedelta(days=1), today_ist())
    t0, _ = day_bounds(m0.isoformat())
    _, t1 = day_bounds(last.isoformat()) if last >= m0 else (0, t0)

    def active_days(rid):
        days = {r["day"] for r in q("SELECT day FROM visits WHERE rider_id=? AND day>=? AND day<?", (rid, m0.isoformat(), m1.isoformat()))}
        days |= {r["day"] for r in q("SELECT day FROM rider_days WHERE rider_id=? AND day>=? AND day<?", (rid, m0.isoformat(), m1.isoformat()))}
        for row in q("SELECT DISTINCT CAST((ts + 19800) / 86400 AS INTEGER) AS dn FROM track_points WHERE rider_id=? AND ts>=? AND ts<?",
                     (rid, t0, t1)):
            days.add((date(1970, 1, 1) + timedelta(days=row["dn"])).isoformat())
        for row in q("SELECT DISTINCT CAST((COALESCE(delivered_at, collected_at) + 19800) / 86400 AS INTEGER) AS dn FROM bookings "
                     "WHERE rider_id=? AND ((delivered_at>=? AND delivered_at<?) OR (collected_at>=? AND collected_at<?))",
                     (rid, t0, t1, t0, t1)):
            if row["dn"] is not None:
                days.add((date(1970, 1, 1) + timedelta(days=row["dn"])).isoformat())
        return sorted(dd for dd in days if m0.isoformat() <= dd <= last.isoformat())

    people = q("SELECT id, name, phone, active FROM riders ORDER BY name")
    if str(rider).isdigit():
        p = next((pp for pp in people if pp["id"] == int(rider)), None)
        if not p:
            raise HTTPException(404, "Person not found")
        rows = []
        for dd in active_days(p["id"]):
            st = day_stats(p["id"], dd)
            st.pop("stops", None)
            places = q("SELECT COUNT(DISTINCT place_id) AS n FROM visits WHERE rider_id=? AND day=? AND status='done'",
                       (p["id"], dd), one=True)["n"]
            rows.append({"day": dd, "km": st["km"], "moving_min": st["moving_min"], "idle_min": st["idle_min"],
                         "on_duty_min": st["on_duty_min"], "visits": st["visits_done"], "places": places, "jobs": st["jobs"],
                         "start": st["day"]["start_ts"] if st["day"] else None, "end": st["day"]["end_ts"] if st["day"] else None})
        return {"month": m0.isoformat()[:7], "person": p, "days": rows}
    out = []
    for p in people:
        days = active_days(p["id"])
        if not days and not p["active"]:
            continue
        tot = {"km": 0.0, "moving_min": 0, "idle_min": 0, "visits": 0, "jobs": 0}
        for dd in days:
            st = day_stats(p["id"], dd)
            tot["km"] += st["km"]
            tot["moving_min"] += st["moving_min"]
            tot["idle_min"] += st["idle_min"]
            tot["visits"] += st["visits_done"]
            tot["jobs"] += st["jobs"]
        places = q("SELECT COUNT(DISTINCT place_id) AS n FROM visits WHERE rider_id=? AND day>=? AND day<? AND status='done'",
                   (p["id"], m0.isoformat(), m1.isoformat()), one=True)["n"]
        out.append({**p, "days": len(days), "km": round(tot["km"], 1), "moving_min": tot["moving_min"],
                    "idle_min": tot["idle_min"], "visits": tot["visits"], "places": places, "jobs": tot["jobs"]})
    out.sort(key=lambda r: (-r["visits"], -r["jobs"], r["name"]))
    return {"month": m0.isoformat()[:7], "people": out}


# ------------------------------------------------------------------ a copy of the database every day
def backup_db(tag=""):
    """Saves a consistent copy of the database to DATA/backups (last 30 days are kept). Returns the file name."""
    from .db import LOCK, conn
    folder = C.DATA / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"swansetu-{today_ist().isoformat()}{'-' + tag if tag else ''}.db"
    dest = folder / name
    tmp = folder / (name + ".part")
    with LOCK:
        out = sqlite3.connect(tmp)
        try:
            conn.backup(out)
        finally:
            out.close()
    shutil.move(tmp, dest)
    daily = sorted(f for f in folder.glob("swansetu-????-??-??.db"))
    for old in daily[:-30]:
        old.unlink(missing_ok=True)
    return name


_last_backup = {"day": None}


def daily_backup():
    """Called from the app's loop; makes today's copy once."""
    d = today_ist().isoformat()
    if _last_backup["day"] == d:
        return
    if not (C.DATA / "backups" / f"swansetu-{d}.db").exists():
        try:
            backup_db()
        except Exception as e:   # a failed copy must not stop the app
            print("backup error:", repr(e))
            return
    _last_backup["day"] = d
