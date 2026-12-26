"""Super Admin: live operations, zones and coverage plans, bookings, riders and applications, partners, finance,
coupons, analytics, exports, staff, audit, messages log and settings."""
import csv
import io
import json
from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from . import config as C
from . import mailer
from . import geo
from . import integrations as I
from .auth import auth, digits, need, need_staff
from .common import (ACTIVE, IST, SLOTS, day_start, event, file_url, flags, fmt_ts, get_b, notify, notify_patient,
                     notify_rider, num, rupee, set_flags, today_ist, upd)
from .db import DEFAULT_SETTINGS, audit, jl, now, q, set_setting, setting, setting_raw, x
from .dispatch import (CARRIED, active_jobs, check_serviceable, compute_alerts, dispatch, eligible_skills, in_peak,
                       neighbour_territories, refresh_status, territory_rider_ids, transfer_custody)
from .finance import CASH_HELD, dist_statement, lab_statement, recent_months, rider_credit, rider_unpaid
from .seed import AREAS, TEST_MENU, PACKAGES, apply_plan, seed, territory_base
from .views import booking_view

router = APIRouter()
OPEN = ("PAYMENT_PENDING", "BOOKED", "OFFERED", "RECOLLECT_PENDING") + ACTIVE


def admin(u=Depends(auth)):
    need(u, "admin")
    return u


def superadmin(u=Depends(auth)):
    need_staff(u)
    return u


def finance_staff(u=Depends(auth)):
    need_staff(u, "finance")
    return u


def _riders():
    rs = q("SELECT * FROM riders WHERE active=1 ORDER BY CASE skill WHEN 'collector' THEN 0 WHEN 'transport' THEN 1 "
           "ELSE 2 END, territory_id, id")
    t0 = day_start()
    for r in rs:
        r["active_jobs"] = active_jobs(r["id"])
        r["mins_since"] = round((now() - (r["last_update"] or now())) / 60)
        e = q("SELECT COALESCE(SUM(rider_pay),0) AS p FROM bookings WHERE rider_id=? AND delivered_at>=?", (r["id"], t0),
              one=True)
        r["earn"] = round(e["p"] + rider_credit(r["id"], since=t0, unpaid=False)["pay"])
        r["docs"] = {k: (file_url(v) if v != "sample" else "sample") for k, v in jl(r["docs"], {}).items()}
    return rs


def _territories(date=None):
    date = date or today_ist().isoformat()
    per = int(setting("slot_capacity"))
    out = q("SELECT t.*, r.name AS rider_name, r.status AS rider_status, s.name AS second_name FROM territories t "
            "LEFT JOIN riders r ON r.id=t.rider_id LEFT JOIN riders s ON s.id=t.second_rider_id ORDER BY t.sort")
    for t in out:
        zids = [z["id"] for z in q("SELECT id FROM zones WHERE territory_id=?", (t["id"],))]
        t["zones"] = zids
        marks = ",".join("?" * len(zids)) or "''"
        t["booked_today"] = q(f"SELECT COUNT(*) AS n FROM bookings WHERE type='home' AND slot_date=? AND status NOT IN "
                              f"('CANCELLED','RECOLLECT_PENDING') AND zone_id IN ({marks})", (date, *zids), one=True)["n"]
        cap = sum(per * max(1, len(territory_rider_ids(t, slot=s))) for s in SLOTS)
        t["capacity_today"] = cap
        t["load_pct"] = round(100 * t["booked_today"] / cap) if cap else 0
        t["active_now"] = q(f"SELECT COUNT(*) AS n FROM bookings WHERE status IN ({','.join('?' * len(ACTIVE))}) AND "
                            f"type='home' AND zone_id IN ({marks})", (*ACTIVE, *zids), one=True)["n"]
        t["neighbours"] = sorted(neighbour_territories(t["id"]))
        t["peak_now"] = in_peak(t)
        km2 = len(zids) * 3 * 3 ** 0.5 / 2 * geo.S ** 2
        t["area_km2"] = round(km2)
    return out


# ------------------------------------------------------------------ live operations
@router.get("/api/admin/dashboard")
def dashboard(u=Depends(admin)):
    start = day_start()
    bks = q(f"SELECT * FROM bookings WHERE created>=? OR status IN ({','.join('?' * len(OPEN))}) ORDER BY created DESC "
            f"LIMIT 300", (start, *OPEN))
    home = [b for b in bks if b["type"] == "home" and b["status"] not in ("CANCELLED",) and b["created"] >= start]
    delivered = [b for b in bks if b["delivered_at"] and b["delivered_at"] >= start and b["type"] != "delivery"]
    on_time = [b for b in delivered if not b["sla_deadline"] or b["delivered_at"] <= b["sla_deadline"]]
    riders = _riders()
    kpis = {"bookings_today": len(home),
            "completed": len([b for b in delivered if b["status"] in ("DELIVERED", "REPORT_READY")]),
            "in_transit": len([b for b in bks if b["status"] in ("COLLECTED", "TO_LAB")]),
            "pending_conf": len([b for b in bks if b["status"] in ("ASSIGNED", "CONFIRMING", "UNREACHABLE")]),
            "on_time_pct": round(100 * len(on_time) / len(delivered)) if delivered else 100,
            "revenue": sum(b["amount"] for b in home if b["pay_status"] in ("paid", "cash_collected")),
            "riders_on_duty": len([r for r in riders if r["status"] != "offline"]),
            "deliveries_today": len([b for b in bks if b["type"] == "delivery" and b["created"] >= start]),
            "riders_total": len(riders)}
    return {"kpis": kpis, "alerts": compute_alerts(), "riders": riders,
            "labs": q("SELECT * FROM labs WHERE active=1"),
            "distributors": q("SELECT id, name, lat, lng FROM distributors WHERE active=1"),
            "bookings": [booking_view(b, "admin", light=True) for b in bks], "territories": _territories(),
            "settings": {k: setting(k) for k in DEFAULT_SETTINGS if k != "counters_day"},
            "integrations": C.integrations(), "me": u}


@router.get("/api/admin/summary")
def summary(u=Depends(admin)):
    d = dashboard(u)
    k = d["kpis"]
    lines = [f"Today so far: {k['bookings_today']} home-collection bookings, {k['completed']} samples delivered to labs, "
             f"{k['in_transit']} in transit, and {k['deliveries_today']} medicine deliveries.",
             f"On-time delivery to labs: {k['on_time_pct']}%. Collected revenue: ₹{k['revenue']:,}.",
             f"{k['riders_on_duty']} of {k['riders_total']} riders on duty; {k['pending_conf']} bookings waiting for "
             f"patient confirmation."]
    busy = sorted(d["territories"], key=lambda t: -t["load_pct"])[:2]
    if busy:
        lines.append("Busiest territories: " + ", ".join(f"{t['id']} {t['name'].split(' · ')[0]} at {t['load_pct']}% "
                                                         f"of today’s slots" for t in busy) + ".")
    for a in d["alerts"][:4]:
        lines.append("Needs attention: " + a["text"] + ".")
    top = sorted(d["riders"], key=lambda r: -r["jobs_done"])[:1]
    if top and top[0]["jobs_done"]:
        lines.append(f"Most jobs today: {top[0]['name']} ({top[0]['jobs_done']} jobs, {top[0]['km_today']:.1f} km).")
    return {"text": " ".join(lines), "generated": datetime.now(IST).strftime("%d %b, %I:%M %p")}


# ------------------------------------------------------------------ bookings
@router.get("/api/admin/bookings")
def bookings(u=Depends(admin), type: str = "", status: str = "", search: str = "", days: int = 2, territory: str = ""):
    sql, args = "SELECT * FROM bookings WHERE 1=1", []
    if type:
        sql += " AND type=?"
        args.append(type)
    if status == "open":
        sql += f" AND status IN ({','.join('?' * len(OPEN))})"
        args += list(OPEN)
    elif status:
        sql += " AND status=?"
        args.append(status)
    if territory:
        zids = [z["id"] for z in q("SELECT id FROM zones WHERE territory_id=?", (territory,))] or [""]
        sql += f" AND zone_id IN ({','.join('?' * len(zids))})"
        args += zids
    if search:
        s = f"%{search.strip()}%"
        sql += " AND (code LIKE ? OR patient_name LIKE ? OR contact_main LIKE ? OR box_id LIKE ? OR invoice_no LIKE ?)"
        args += [s] * 5
    else:
        sql += f" AND (created>=? OR status IN ({','.join('?' * len(OPEN))}))"
        args += [day_start() - max(0, days - 1) * 86400, *OPEN]
    sql += " ORDER BY created DESC LIMIT 400"
    return [booking_view(b, "admin", light=True) for b in q(sql, tuple(args))]


@router.post("/api/admin/bookings/{bid}/assign")
async def assign(bid: int, req: Request, u=Depends(admin)):
    body = await req.json()
    b = get_b(bid)
    r = q("SELECT * FROM riders WHERE id=?", (body.get("rider_id"),), one=True)
    if not b or not r:
        raise HTTPException(404, "Booking or rider not found")
    if b["status"] in ("DELIVERED", "REPORT_READY", "CANCELLED", "PAYMENT_PENDING", "RETURNED", "SAMPLE_REJECTED",
                       "RECOLLECT_PENDING"):
        raise HTTPException(400, "This booking cannot be reassigned now")
    if r["skill"] not in eligible_skills(b):
        raise HTTPException(400, f"{r['name']} is not eligible for this job type")
    old = b["rider_id"]
    keep = b["status"] if b["status"] in ("COLLECTED", "TO_LAB", "EN_ROUTE", "ARRIVED", "CONFIRMED", "OUT_FOR_DELIVERY",
                                          "AT_DROP", "FAILED", "RETURNING") else "ASSIGNED"
    if keep in ("EN_ROUTE", "ARRIVED"):
        keep = "CONFIRMED" if b["type"] == "home" else "ASSIGNED"
    oldr = q("SELECT * FROM riders WHERE id=?", (old,), one=True) if old else None
    carried = keep in CARRIED and oldr and old != r["id"]
    if carried:
        # the first rider is paid for his part and keeps the cash he took; the new rider's km start here
        transfer_custody(b, r, "admin", f"Admin moved the {'parcel' if b['type'] == 'delivery' else 'box'} from "
                                        f"{oldr['name']} to {r['name']}")
    upd(bid, rider_id=r["id"], offer_rider_id=None, offer_expires=None, status=keep, assigned_at=now())
    f = flags(get_b(bid))
    if not carried:
        f["km_start"] = r["km_today"]
        f.pop("handover", None)
    if keep in CARRIED:
        if oldr and C.DEMO_MODE and r["gps_mode"] == "sim":   # demo: the new rider meets the old one at the box
            x("UPDATE riders SET lat=?, lng=? WHERE id=?", (oldr["lat"], oldr["lng"], r["id"]))
        if keep in ("COLLECTED", "TO_LAB"):
            upd(bid, status="TO_LAB")
        if keep == "AT_DROP":
            upd(bid, status="OUT_FOR_DELIVERY")
        f.pop("at_lab", None)
    set_flags(bid, f)
    x("UPDATE riders SET status='busy' WHERE id=? AND status='available'", (r["id"],))
    event(bid, "admin", f"Admin {'re' if old else ''}assigned to {r['name']}")
    notify_rider(r["id"], "Job assigned by Admin", f"{b['code']} · {b['sector'] or ''}", f"#/r/j/{bid}")
    if old and old != r["id"]:
        notify_rider(old, "Job reassigned", f"{b['code']} was moved to another rider")
        refresh_status(old)
    audit(u, "assign", f"{b['code']} → {r['name']}")
    return {"ok": True}


@router.post("/api/admin/bookings/{bid}/approve-payment")
def approve_payment(bid: int, u=Depends(admin)):
    b = get_b(bid)
    if not b or b["pay_status"] != "verifying":
        raise HTTPException(400, "Nothing to approve")
    upd(bid, pay_status="paid")
    event(bid, "admin", f"UPI UTR {b['utr']} matched with bank statement; marked Paid")
    notify_patient(get_b(bid), "payment_ok")
    audit(u, "approve_upi", f"{b['code']} UTR {b['utr']}")
    return {"ok": True}


@router.post("/api/admin/bookings/{bid}/reject-payment")
def reject_payment(bid: int, u=Depends(admin)):
    b = get_b(bid)
    if not b or b["pay_status"] != "verifying":
        raise HTTPException(400, "Nothing to reject")
    upd(bid, pay_status="pending", status="PAYMENT_PENDING", utr=None, offer_rider_id=None)
    event(bid, "admin", f"UTR {b['utr']} not found in the bank statement; patient asked to pay again")
    notify(b["user_id"], "Payment not received", f"We could not find UTR {b['utr']} for {b['code']}. Please pay again.",
           f"#/p/b/{bid}")
    audit(u, "reject_upi", b["code"])
    return {"ok": True}


@router.post("/api/admin/bookings/{bid}/followup")
async def followup(bid: int, req: Request, u=Depends(admin)):
    body = await req.json()
    b = get_b(bid)
    if not b or b["status"] != "UNREACHABLE":
        raise HTTPException(400, "Nothing to follow up")
    if body.get("result") == "confirmed":
        upd(bid, status="CONFIRMED")
        event(bid, "admin", "Admin reached the patient; availability confirmed")
        if b["rider_id"]:
            notify_rider(b["rider_id"], "Patient confirmed", f"{b['code']}: the office reached the patient. You can "
                                                             f"start the trip.", f"#/r/j/{bid}")
    else:
        paid = b["pay_status"] in ("paid", "verifying")
        upd(bid, status="CANCELLED", refund_status="pending" if paid else "", refund_amount=b["amount"] if paid else 0,
            cancel_reason="Patient not reachable")
        event(bid, "admin", "Admin could not reach the patient; booking cancelled")
        notify_patient(get_b(bid), "cancelled")
    audit(u, "followup", f"{b['code']} {body.get('result')}")
    return {"ok": True}


@router.post("/api/admin/bookings/{bid}/cancel")
async def admin_cancel(bid: int, req: Request, u=Depends(admin)):
    b = get_b(bid)
    if not b or b["status"] in ("DELIVERED", "REPORT_READY", "CANCELLED", "RETURNED"):
        raise HTTPException(400, "This booking cannot be cancelled")
    if b["status"] in ("COLLECTED", "TO_LAB", "OUT_FOR_DELIVERY", "AT_DROP"):
        raise HTTPException(400, "The rider is carrying this sample or parcel; reassign it instead")
    reason = ((await req.json()).get("reason") or "Cancelled by Admin")[:120]
    paid = b["pay_status"] in ("paid", "verifying") and b["type"] == "home"
    upd(bid, status="CANCELLED", offer_rider_id=None, cancel_reason=reason,
        refund_status="pending" if paid and b["amount"] else "", refund_amount=b["amount"] if paid else 0)
    event(bid, "admin", f"Cancelled by Admin: {reason}")
    if b["rider_id"]:
        notify_rider(b["rider_id"], "Job cancelled", f"{b['code']} was cancelled")
    notify_patient(get_b(bid), "cancelled")
    audit(u, "cancel", f"{b['code']}: {reason}")
    return {"ok": True}


@router.post("/api/admin/alerts/{aid}/resolve")
def resolve_alert(aid: int, u=Depends(admin)):
    x("UPDATE alerts SET resolved=1 WHERE id=?", (aid,))
    audit(u, "resolve_alert", str(aid))
    return {"ok": True}


# ------------------------------------------------------------------ zones and coverage plans
def recolor():
    ts = q("SELECT id FROM territories ORDER BY sort, id")
    for i, t in enumerate(ts):
        x("UPDATE territories SET color=?, sort=? WHERE id=?", (geo.terr_color(i, len(ts)), i, t["id"]))


@router.get("/api/admin/zones")
def zones(u=Depends(admin)):
    today = today_ist().isoformat()
    zs = q("SELECT * FROM zones ORDER BY id")
    for z in zs:
        z["corners"] = geo.hex_corners(z["q"], z["r"])
        z["booked_today"] = q("SELECT COUNT(*) AS n FROM bookings WHERE type='home' AND zone_id=? AND slot_date=? AND "
                              "status NOT IN ('CANCELLED')", (z["id"], today), one=True)["n"]
        z["last30"] = q("SELECT COUNT(*) AS n FROM bookings WHERE type='home' AND zone_id=? AND created>=? AND "
                        "status!='CANCELLED'", (z["id"], now() - 30 * 86400), one=True)["n"]
    plans = []
    for k in geo.PLAN_SIZES:
        terr = geo.plan_territories(k)
        plans.append({"k": k, "territories": terr})
    collectors = q("SELECT id, name, territory_id, status FROM riders WHERE skill='collector' AND active=1 ORDER BY name")
    return {"zones": zs, "territories": _territories(), "plans": plans, "collectors": collectors,
            "current_plan": setting_raw("coverage_plan") or "custom", "slot_capacity": setting("slot_capacity"),
            "zone_width_km": geo.WIDTH_KM, "slots_per_day": len(SLOTS)}


@router.post("/api/admin/coverage-plan")
async def coverage_plan(req: Request, u=Depends(superadmin)):
    k = int((await req.json()).get("k") or 0)
    if k not in geo.PLAN_SIZES:
        raise HTTPException(400, "Unknown plan")
    apply_plan(k, keep_riders=True)
    for t in q("SELECT id FROM territories"):
        bl, bg = territory_base(t["id"])
        x("UPDATE riders SET base_lat=?, base_lng=? WHERE territory_id=?", (bl, bg, t["id"]))
    set_setting("coverage_plan", str(k))
    audit(u, "coverage_plan", f"{k} territories")
    return zones(u)


@router.post("/api/admin/zones/{zid}")
async def zone_update(zid: str, req: Request, u=Depends(superadmin)):
    b = await req.json()
    z = q("SELECT * FROM zones WHERE id=?", (zid,), one=True)
    if not z:
        raise HTTPException(404, "Zone not found")
    if "active" in b:
        x("UPDATE zones SET active=? WHERE id=?", (1 if b["active"] else 0, zid))
    if b.get("territory_id"):
        if not q("SELECT id FROM territories WHERE id=?", (b["territory_id"],), one=True):
            raise HTTPException(400, "Unknown territory")
        x("UPDATE zones SET territory_id=? WHERE id=?", (b["territory_id"], zid))
        set_setting("coverage_plan", "custom")
    if b.get("name"):
        x("UPDATE zones SET name=? WHERE id=?", (b["name"][:60], zid))
    audit(u, "zone_update", f"{zid} {json.dumps(b)[:200]}")
    return {"ok": True}


@router.post("/api/admin/zones")
async def zone_add(req: Request, u=Depends(superadmin)):
    """Add a new hexagon cell where the map was clicked (for example Dwarka Expressway or Manesar)."""
    b = await req.json()
    qq, rr = geo.point_to_hex(float(b["lat"]), float(b["lng"]))
    if q("SELECT id FROM zones WHERE q=? AND r=?", (qq, rr), one=True):
        raise HTTPException(400, "There is already a zone here")
    n = q("SELECT COUNT(*) AS n FROM zones", one=True)["n"]
    zid = f"Z{n + 1:02d}"
    while q("SELECT id FROM zones WHERE id=?", (zid,), one=True):
        n += 1
        zid = f"Z{n + 1:02d}"
    la, ln = geo.hex_center(qq, rr)
    area = min(AREAS, key=lambda a: geo.hav(la, ln, a[1], a[2]))[0]
    near = [z for z in q("SELECT * FROM zones") if geo.hex_dist((z["q"], z["r"]), (qq, rr)) == 1]
    tid = b.get("territory_id") or (near[0]["territory_id"] if near else None)
    if not tid:
        raise HTTPException(400, "New zones must touch an existing zone, or choose a territory")
    x("INSERT INTO zones(id,q,r,name,lat,lng,active,territory_id,created) VALUES(?,?,?,?,?,?,1,?,?)",
      (zid, qq, rr, (b.get("name") or area)[:60], la, ln, tid, now()))
    set_setting("coverage_plan", "custom")
    audit(u, "zone_add", f"{zid} {area} → {tid}")
    return {"ok": True, "zone_id": zid}


@router.post("/api/admin/territories/{tid}")
async def territory_update(tid: str, req: Request, u=Depends(superadmin)):
    b = await req.json()
    t = q("SELECT * FROM territories WHERE id=?", (tid,), one=True)
    if not t:
        raise HTTPException(404, "Territory not found")
    if "name" in b and b["name"].strip():
        x("UPDATE territories SET name=? WHERE id=?", (b["name"].strip()[:60], tid))
    if "rider_id" in b:
        rid = int(b["rider_id"]) if b["rider_id"] else None
        if rid:
            r = q("SELECT * FROM riders WHERE id=? AND skill='collector'", (rid,), one=True)
            if not r:
                raise HTTPException(400, "Choose a trained collector")
            if r["territory_id"] and r["territory_id"] != tid:
                x("UPDATE territories SET rider_id=NULL WHERE id=? AND rider_id=?", (r["territory_id"], rid))
            bl, bg = territory_base(tid)
            x("UPDATE riders SET territory_id=?, base_lat=?, base_lng=? WHERE id=?", (tid, bl, bg, rid))
        if t["rider_id"] and t["rider_id"] != rid:
            x("UPDATE riders SET territory_id=NULL WHERE id=? AND territory_id=?", (t["rider_id"], tid))
        x("UPDATE territories SET rider_id=? WHERE id=?", (rid, tid))
    if "second_rider_id" in b:
        x("UPDATE territories SET second_rider_id=? WHERE id=?", (int(b["second_rider_id"]) if b["second_rider_id"]
                                                                   else None, tid))
    for k in ("peak_start", "peak_end"):
        if b.get(k) and len(b[k]) == 5 and b[k][2] == ":":
            x(f"UPDATE territories SET {k}=? WHERE id=?", (b[k], tid))
    audit(u, "territory_update", f"{tid} {json.dumps(b)[:200]}")
    return {"ok": True}


@router.post("/api/admin/territories")
async def territory_split(req: Request, u=Depends(superadmin)):
    """Split: move the chosen zones into a new territory (optionally with a rider)."""
    b = await req.json()
    zids = [z for z in (b.get("zones") or []) if q("SELECT id FROM zones WHERE id=?", (z,), one=True)]
    if not zids:
        raise HTTPException(400, "Choose the zones for the new territory")
    cells = [(z["q"], z["r"]) for z in q(f"SELECT q, r FROM zones WHERE id IN ({','.join('?' * len(zids))})", zids)]
    if not geo._connected(cells):
        raise HTTPException(400, "The chosen zones must touch each other")
    n = q("SELECT COUNT(*) AS n FROM territories", one=True)["n"]
    tid = f"T{n + 1}"
    while q("SELECT id FROM territories WHERE id=?", (tid,), one=True):
        n += 1
        tid = f"T{n + 1}"
    names = {z["id"]: z["name"] for z in q("SELECT id, name FROM zones")}
    name = (b.get("name") or "").strip()[:60] or names[sorted(zids)[0]].split(" · ")[0]
    x("INSERT INTO territories(id,name,color,sort,active) VALUES(?,?,?,?,1)", (tid, name, geo.MANY, n + 100))
    x(f"UPDATE zones SET territory_id=? WHERE id IN ({','.join('?' * len(zids))})", (tid, *zids))
    # territories left empty disappear
    for t in q("SELECT id, rider_id FROM territories"):
        if not q("SELECT id FROM zones WHERE territory_id=?", (t["id"],), one=True):
            x("UPDATE riders SET territory_id=NULL WHERE territory_id=?", (t["id"],))
            x("DELETE FROM territories WHERE id=?", (t["id"],))
    set_setting("coverage_plan", "custom")
    recolor()
    if b.get("rider_id"):
        rid = int(b["rider_id"])
        r = q("SELECT * FROM riders WHERE id=?", (rid,), one=True)
        if r and r["skill"] == "collector":
            if r["territory_id"]:
                x("UPDATE territories SET rider_id=NULL WHERE id=? AND rider_id=?", (r["territory_id"], rid))
            bl, bg = territory_base(tid)
            x("UPDATE riders SET territory_id=?, base_lat=?, base_lng=? WHERE id=?", (tid, bl, bg, rid))
            x("UPDATE territories SET rider_id=? WHERE id=?", (rid, tid))
    audit(u, "territory_split", f"{tid} ← {', '.join(zids)}")
    return {"ok": True, "territory_id": tid}


@router.post("/api/admin/territories/{tid}/merge")
async def territory_merge(tid: str, req: Request, u=Depends(superadmin)):
    into = (await req.json()).get("into")
    if into == tid or not q("SELECT id FROM territories WHERE id=?", (into,), one=True):
        raise HTTPException(400, "Choose another territory to merge into")
    x("UPDATE zones SET territory_id=? WHERE territory_id=?", (into, tid))
    x("UPDATE riders SET territory_id=NULL WHERE territory_id=?", (tid,))
    x("DELETE FROM territories WHERE id=?", (tid,))
    set_setting("coverage_plan", "custom")
    recolor()
    audit(u, "territory_merge", f"{tid} → {into}")
    return {"ok": True}


# ------------------------------------------------------------------ riders
@router.get("/api/admin/riders")
def riders(u=Depends(admin)):
    rs = _riders()
    for r in rs:
        r.update({k: v for k, v in rider_unpaid(r["id"]).items() if k != "rider"})
        ue = q("SELECT id, email, password_hash FROM users WHERE rider_id=?", (r["id"],), one=True)
        r["email"] = ue["email"] if ue else ""
        # a rider logs in with the mobile number and a password Admin makes here (or a code to his email)
        r["user_id"] = ue["id"] if ue else None
        r["has_pw"] = bool(ue and ue["password_hash"])
    apps = q("SELECT * FROM rider_apps ORDER BY created DESC LIMIT 50")
    for a in apps:
        a["docs"] = {k: (file_url(v) if v != "sample" else "sample") for k, v in jl(a["docs"], {}).items()}
    inactive = q("SELECT id, name, phone, skill FROM riders WHERE active=0")
    return {"riders": rs, "applications": apps, "inactive": inactive,
            "territories": q("SELECT id, name FROM territories ORDER BY sort")}


@router.post("/api/admin/riders")
async def save_rider(req: Request, u=Depends(superadmin)):
    b = await req.json()
    name = (b.get("name") or "").strip()[:60]
    phone = digits(b.get("phone"))
    skill = b.get("skill") if b.get("skill") in ("collector", "transport", "driver") else "collector"
    if not name or len(phone) != 10:
        raise HTTPException(400, "Name and a 10-digit mobile number are required")
    dup = q("SELECT id, rider_id FROM users WHERE phone=?", (phone,), one=True)
    email = _email(b)
    if email:
        other = q("SELECT rider_id FROM users WHERE lower(email)=? AND deleted=0", (email,), one=True)
        if other and other["rider_id"] != (int(b["id"]) if b.get("id") else None):
            raise HTTPException(400, "Another account already uses this email")
    try:
        rate, per_job = float(b.get("rate") or 10), float(b.get("per_job") or 0)
    except (TypeError, ValueError):
        raise HTTPException(400, "Enter the pay per km and per job as numbers")
    if rate < 0 or per_job < 0:
        raise HTTPException(400, "Pay cannot be negative")
    vals = dict(name=name, phone=phone, skill=skill, vehicle=b.get("vehicle") or ("Van" if skill == "driver" else "Bike"),
                vehicle_no=(b.get("vehicle_no") or "").upper()[:20], pay_type=b.get("pay_type") or "freelancer",
                rate=rate, per_job=per_job, can_deliver=1 if b.get("can_deliver", 1) else 0)
    if b.get("id"):
        if dup and dup["rider_id"] != int(b["id"]):
            raise HTTPException(400, "Another account already uses this number")
        x("UPDATE riders SET " + ", ".join(f"{k}=?" for k in vals) + " WHERE id=?", (*vals.values(), b["id"]))
        x("UPDATE users SET name=?, phone=?, email=? WHERE rider_id=?", (name, phone, email, b["id"]))
        rid = int(b["id"])
    else:
        if dup:
            raise HTTPException(400, "An account with this number already exists")
        la, ln = geo.LAT0, geo.LNG0
        rid = x("INSERT INTO riders(" + ",".join(vals) + ",status,lat,lng,last_update,joined,docs,kyc_status) "
                "VALUES(" + ",".join("?" * len(vals)) + ",'offline',?,?,?,?,'{}','approved')",
                (*vals.values(), la, ln, now(), now()))
        x("INSERT INTO users(role,name,phone,rider_id,title,email,created) VALUES('rider',?,?,?,?,?,?)",
          (name, phone, rid, {"collector": "Trained collector", "transport": "Logistics rider", "driver": "Van driver"}[skill],
           email, now()))
    if b.get("territory_id") and skill == "collector":
        await territory_update(b["territory_id"], _FakeReq({"rider_id": rid}), u)
    audit(u, "save_rider", f"{name} ({skill})")
    ru = q("SELECT id FROM users WHERE rider_id=?", (rid,), one=True)
    return {"ok": True, "id": rid, "user_id": ru["id"] if ru else None, "new": not b.get("id")}


class _FakeReq:
    def __init__(self, body):
        self._b = body

    async def json(self):
        return self._b


@router.post("/api/admin/riders/{rid}/status")
async def rider_status(rid: int, req: Request, u=Depends(admin)):
    st = (await req.json()).get("status")
    if st not in ("available", "break", "offline"):
        raise HTTPException(400, "Unknown status")
    if st == "offline" and active_jobs(rid):
        raise HTTPException(400, "This rider still has active jobs. Reassign them first.")
    x("UPDATE riders SET status=?, stale=0, last_update=? WHERE id=?", (st, now(), rid))
    audit(u, "rider_status", f"{rid} → {st}")
    return {"ok": True}


@router.post("/api/admin/riders/{rid}/active")
async def rider_active(rid: int, req: Request, u=Depends(superadmin)):
    on = bool((await req.json()).get("active"))
    if not on and active_jobs(rid):
        raise HTTPException(400, "This rider still has active jobs. Reassign them first.")
    x("UPDATE riders SET active=?, status=CASE WHEN ?=0 THEN 'offline' ELSE status END WHERE id=?", (int(on), int(on), rid))
    x("UPDATE users SET active=? WHERE rider_id=?", (int(on), rid))
    if not on:
        x("UPDATE territories SET rider_id=NULL WHERE rider_id=?", (rid,))
        x("UPDATE territories SET second_rider_id=NULL WHERE second_rider_id=?", (rid,))
        x("UPDATE riders SET territory_id=NULL WHERE id=?", (rid,))
    audit(u, "rider_active", f"{rid} → {on}")
    return {"ok": True}


@router.post("/api/admin/rider-apps/{aid}/{action}")
async def rider_app(aid: int, action: str, req: Request, u=Depends(superadmin)):
    a = q("SELECT * FROM rider_apps WHERE id=?", (aid,), one=True)
    if not a or a["status"] != "pending":
        raise HTTPException(400, "This application is already decided")
    if action == "reject":
        note = ((await req.json()).get("note") or "")[:200]
        x("UPDATE rider_apps SET status='rejected', note=? WHERE id=?", (note, aid))
        audit(u, "rider_app_reject", a["name"])
        return {"ok": True}
    if action != "approve":
        raise HTTPException(400, "Unknown action")
    from .v8 import link_target
    owner = link_target(a["phone"])   # the applicant is already a patient: the rider login is their second profile
    if not owner and q("SELECT id FROM users WHERE phone=?", (a["phone"],), one=True):
        raise HTTPException(400, "An account with this number already exists")
    body = await req.json()
    rate = float(body.get("rate") or (10 if a["skill"] != "driver" else 3))
    rid = x("INSERT INTO riders(name,phone,skill,vehicle,vehicle_no,pay_type,rate,per_job,status,lat,lng,last_update,"
            "docs,joined,kyc_status) VALUES(?,?,?,?,?,?,?,?,'offline',?,?,?,?,?,'approved')",
            (a["name"], a["phone"], a["skill"], a["vehicle"], a["vehicle_no"], body.get("pay_type") or "freelancer",
             rate, float(body.get("per_job") or setting("per_job_incentive")), geo.LAT0, geo.LNG0, now(), a["docs"], now()))
    from .v5 import hash_pw, new_password
    pw = new_password()
    em = (a.get("email") or "").lower()
    if em and q("SELECT id FROM users WHERE lower(email)=? AND deleted=0 AND id!=?", (em, owner["id"] if owner else 0),
                one=True):
        em = ""
    uid = x("INSERT INTO users(role,name,phone,email,rider_id,title,password_hash,profile_of,created) "
            "VALUES('rider',?,?,?,?,?,?,?,?)",
            (a["name"], None if owner else a["phone"], em, rid, {"collector": "Trained collector",
                                                                "transport": "Logistics rider",
                                                                "driver": "Van driver"}.get(a["skill"], "Rider"),
             hash_pw(pw), owner["id"] if owner else None, now()))
    x("UPDATE rider_apps SET status='approved' WHERE id=?", (aid,))
    if body.get("territory_id") and a["skill"] == "collector":
        await territory_update(body["territory_id"], _FakeReq({"rider_id": rid}), u)
    I.send_sms(a["phone"], "rider_approved", f"Welcome to {C.BRAND['name']}. Your rider account is active. "
                                             f"Log in with this number and the password our team gives you.")
    if em:
        from . import mailer
        mailer.send(em, f"Your {C.BRAND['name']} rider login", "Your rider account is active",
                    mailer.para(f"Log in to the {C.BRAND['name']} app with your mobile number "
                                f"<b>{mailer.esc(a['phone'])}</b> and this password:") + mailer.code_box(pw)
                    + mailer.para("Change it after you log in (Password button).", muted=True)
                    + mailer.button("Open the app", "/app#/login"), "rider_login")
    audit(u, "rider_app_approve", a["name"])
    return {"ok": True, "rider_id": rid, "user_id": uid, "password": pw, "phone": a["phone"], "name": a["name"]}


# ------------------------------------------------------------------ partners: labs, pickup points, distributors
@router.get("/api/admin/partners")
def partners(u=Depends(admin)):
    labs = q("SELECT * FROM labs ORDER BY id")
    for l in labs:
        l["users"] = q("SELECT id, name, phone, active FROM users WHERE role='lab' AND lab_id=?", (l["id"],))
        l["tests"] = q("SELECT COUNT(*) AS n FROM tests WHERE lab_id=? AND active=1", (l["id"],), one=True)["n"]
        l["month"] = q("SELECT COUNT(*) AS n FROM bookings WHERE lab_id=? AND type='home' AND delivered_at>=?",
                       (l["id"], now() - 30 * 86400), one=True)["n"]
    dists = q("SELECT * FROM distributors ORDER BY id")
    for d in dists:
        d["users"] = q("SELECT id, name, phone, active FROM users WHERE role='distributor' AND dist_id=?", (d["id"],))
        d["month"] = q("SELECT COUNT(*) AS n FROM bookings WHERE dist_id=? AND created>=?", (d["id"], now() - 30 * 86400),
                       one=True)["n"]
    return {"labs": labs, "clinics": q("SELECT * FROM clinics ORDER BY id"), "distributors": dists}


def _email(b, key="email"):
    e = (b.get(key) or "").strip().lower()[:120]
    if e and not mailer.valid(e):
        raise HTTPException(400, f"{e} is not a valid email address")
    return e


def _ensure_user(role, name, phone, link_col, link_id, title, email=""):
    phone = digits(phone)
    if len(phone) != 10:
        return
    if email:
        other = q("SELECT id, phone FROM users WHERE lower(email)=? AND deleted=0", (email,), one=True)
        if other and other["phone"] != phone:
            raise HTTPException(400, f"{email} is already used by another account")
    ex = q("SELECT * FROM users WHERE phone=?", (phone,), one=True)
    if ex:
        if ex["role"] != role or ex.get(link_col) != link_id:
            raise HTTPException(400, f"{phone} is already used by another account")
        if email:
            x("UPDATE users SET email=? WHERE id=?", (email, ex["id"]))
        return
    x(f"INSERT INTO users(role,name,phone,{link_col},title,email,created) VALUES(?,?,?,?,?,?,?)",
      (role, name, phone, link_id, title, email, now()))


@router.post("/api/admin/labs")
async def save_lab(req: Request, u=Depends(superadmin)):
    b = await req.json()
    name = (b.get("name") or "").strip()[:80]
    if not name or b.get("lat") in (None, "") or b.get("lng") in (None, ""):
        raise HTTPException(400, "Lab name and map location are required")
    lat, lng = float(b["lat"]), float(b["lng"])
    sec = check_serviceable(lat, lng)["sector"]
    email = _email(b)
    vals = (name, sec, (b.get("address") or "")[:160], lat, lng, digits(b.get("phone")),
            max(0.0, min(60.0, float(b.get("commission_pct") or 15))), (b.get("accreditation") or "")[:40],
            1 if b.get("active", 1) else 0, email)
    if b.get("id"):
        x("UPDATE labs SET name=?, sector=?, address=?, lat=?, lng=?, phone=?, commission_pct=?, accreditation=?, "
          "active=?, email=? WHERE id=?", (*vals, b["id"]))
        lid = int(b["id"])
    else:
        lid = x("INSERT INTO labs(name,sector,address,lat,lng,phone,commission_pct,accreditation,active,email) "
                "VALUES(?,?,?,?,?,?,?,?,?,?)", vals)
        from .v5 import new_partner_trial
        new_partner_trial("labs", lid)
        for tn, p, f, sla, cat, tubes in TEST_MENU:
            x("INSERT INTO tests(lab_id,name,price,fasting,sla_min,category,tubes) VALUES(?,?,?,?,?,?,?)",
              (lid, tn, p, f, sla, cat, tubes))
        for pn, price, mrp, f, inc, tubes in PACKAGES:
            x("INSERT INTO tests(lab_id,name,price,fasting,sla_min,category,is_package,includes,mrp,tubes) "
              "VALUES(?,?,?,?,360,'Package',1,?,?,?)", (lid, pn, price, f, inc, mrp, tubes))
    if b.get("user_phone"):
        _ensure_user("lab", f"{name} · Front desk", b["user_phone"], "lab_id", lid, "Lab", email)
    audit(u, "save_lab", name)
    return {"ok": True, "id": lid}


@router.post("/api/admin/clinics")
async def save_clinic(req: Request, u=Depends(superadmin)):
    b = await req.json()
    name = (b.get("name") or "").strip()[:80]
    if not name or b.get("lat") in (None, ""):
        raise HTTPException(400, "Name and map location are required")
    lat, lng = float(b["lat"]), float(b["lng"])
    sec = check_serviceable(lat, lng)["sector"]
    if b.get("id"):
        x("UPDATE clinics SET name=?, sector=?, lat=?, lng=?, phone=?, active=? WHERE id=?",
          (name, sec, lat, lng, digits(b.get("phone")), 1 if b.get("active", 1) else 0, b["id"]))
    else:
        cid = x("INSERT INTO clinics(name,sector,lat,lng,phone) VALUES(?,?,?,?,?)",
                (name, sec, lat, lng, digits(b.get("phone"))))
        from .v5 import new_partner_trial
        new_partner_trial("clinics", cid)
    audit(u, "save_clinic", name)
    return {"ok": True}


@router.post("/api/admin/distributors")
async def save_distributor(req: Request, u=Depends(superadmin)):
    b = await req.json()
    name = (b.get("name") or "").strip()[:80]
    if not name or b.get("lat") in (None, ""):
        raise HTTPException(400, "Name and warehouse location are required")
    lat, lng = float(b["lat"]), float(b["lng"])
    sec = check_serviceable(lat, lng)["sector"]
    email = _email(b)
    vals = (name, (b.get("address") or "")[:160], sec, lat, lng, digits(b.get("phone")), (b.get("gst") or "")[:20],
            float(b.get("fee_base") or setting("delivery_base")), float(b.get("fee_per_km") or setting("delivery_per_km")),
            float(b.get("cold_fee") or setting("delivery_cold_fee")), 1 if b.get("active", 1) else 0,
            1 if b.get("retail") else 0, email, (b.get("drug_licence") or "").strip()[:40])
    if b.get("id"):
        x("UPDATE distributors SET name=?, address=?, sector=?, lat=?, lng=?, phone=?, gst=?, fee_base=?, fee_per_km=?, "
          "cold_fee=?, active=?, retail=?, email=?, drug_licence=? WHERE id=?", (*vals, b["id"]))
        did = int(b["id"])
    else:
        did = x("INSERT INTO distributors(name,address,sector,lat,lng,phone,gst,fee_base,fee_per_km,cold_fee,active,"
                "retail,email,drug_licence) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", vals)
        from .v5 import new_partner_trial
        new_partner_trial("distributors", did)
    if b.get("user_phone"):
        _ensure_user("distributor", f"{name} · {'Counter' if b.get('retail') else 'Dispatch'}", b["user_phone"],
                     "dist_id", did, "Partner pharmacy" if b.get("retail") else "Distributor", email)
    audit(u, "save_distributor", name)
    return {"ok": True, "id": did}


# ------------------------------------------------------------------ finance
@router.get("/api/admin/finance")
def finance(u=Depends(admin)):
    t0 = day_start()
    pay = {}
    for label, since in (("today", t0), ("7d", t0 - 6 * 86400), ("30d", t0 - 29 * 86400)):
        rows = q("SELECT pay_method, COUNT(*) AS n, COALESCE(SUM(amount),0) AS amt FROM bookings WHERE type='home' AND "
                 "created>=? AND pay_status IN ('paid','cash_collected') GROUP BY pay_method", (since,))
        pay[label] = {r["pay_method"]: {"n": r["n"], "amount": r["amt"]} for r in rows}
    refunds = q("SELECT id, code, patient_name, amount, refund_amount, refund_status, pay_method, rp_payment, utr, "
                "cancel_reason, updated FROM bookings WHERE refund_status IN ('pending','refunded') "
                "ORDER BY refund_status='pending' DESC, updated DESC LIMIT 40")
    months = recent_months(3)
    labs = q("SELECT id FROM labs ORDER BY id")
    settlements = [st for st in (lab_statement(l["id"], m) for m in months for l in labs)
                   if st["collections"] or st["status"] == "paid"]
    for s in settlements:
        s.pop("rows", None)
        s["lab"] = {"id": s["lab"]["id"], "name": s["lab"]["name"]}
    payouts_due = []
    for r in q("SELECT id FROM riders WHERE active=1 ORDER BY id"):
        p = rider_unpaid(r["id"])
        p["rider"] = {k: p["rider"][k] for k in ("id", "name", "skill", "pay_type", "rate", "per_job")}
        payouts_due.append(p)
    history = q("SELECT p.*, r.name FROM payouts p JOIN riders r ON r.id=p.rider_id ORDER BY p.created DESC LIMIT 30")
    deposits = q("SELECT d.*, r.name FROM cash_deposits d JOIN riders r ON r.id=d.rider_id ORDER BY d.ts DESC LIMIT 20")
    dists = []
    for d in q("SELECT id, name FROM distributors WHERE active=1"):
        st = dist_statement(d["id"])
        dists.append({"id": d["id"], "name": d["name"], "pending": st["pending"], "remittances": st["remittances"][:6]})
    return {"payments": pay, "refunds": refunds, "settlements": settlements, "payouts_due": payouts_due,
            "payout_history": history, "deposits": deposits, "distributors": dists, "payments_live": I.payments_live()}


@router.post("/api/admin/refunds/{bid}/approve")
def approve_refund(bid: int, u=Depends(finance_staff)):
    b = get_b(bid)
    if not b or b["refund_status"] != "pending":
        raise HTTPException(400, "No refund waiting for this booking")
    ref = ""
    if b["pay_method"] == "online" and b["rp_payment"] and I.payments_live():
        ref = I.rp_refund(b["rp_payment"], b["refund_amount"] or b["amount"])
        how = f"Razorpay refund {ref}"
    elif b["pay_method"] == "upi_qr":
        how = "UPI refund to the payer’s account (manual, against UTR " + (b["utr"] or "") + ")"
    else:
        how = "Refund marked as processed (demo gateway)" if C.DEMO_MODE else "Refund marked as paid by the team"
    upd(bid, refund_status="refunded", pay_status="refunded")
    event(bid, "admin", f"Refund of {rupee(b['refund_amount'] or b['amount'])} approved · {how}")
    notify_patient(get_b(bid), "refunded", amount=rupee(b["refund_amount"] or b["amount"]))
    audit(u, "refund", f"{b['code']} {b['refund_amount']} {ref}")
    return {"ok": True}


@router.post("/api/admin/settlements")
async def mark_settlement(req: Request, u=Depends(finance_staff)):
    b = await req.json()
    st = lab_statement(int(b["lab_id"]), b["month"])
    if st["status"] == "paid":
        raise HTTPException(400, "Already settled")
    if st["status"] == "open":
        raise HTTPException(400, "This month is not over yet")
    x("INSERT INTO settlements(lab_id,month,collections,gross,commission,net,status,paid_at,ref) VALUES(?,?,?,?,?,?,?,?,?)",
      (st["lab"]["id"], st["month"], st["collections"], st["gross"], st["commission"], st["net"], "paid", now(),
       (b.get("ref") or "")[:40]))
    from .common import notify_role
    notify_role("lab", "Settlement paid", f"{st['month']}: {rupee(st['net'])} sent · ref {b.get('ref') or '—'}",
                "#/lab/statement", lab_id=st["lab"]["id"], email=True)
    audit(u, "settlement", f"lab {st['lab']['id']} {st['month']} {st['net']}")
    return {"ok": True}


@router.post("/api/admin/payouts")
async def make_payout(req: Request, u=Depends(finance_staff)):
    """Pays a rider for every finished, unpaid job. Cash the rider still holds is deducted from the payout."""
    b = await req.json()
    p = rider_unpaid(num(b.get("rider_id")))
    if not p["rider"]:
        raise HTTPException(404, "Rider not found")
    if not p["jobs"] and not p["cash_in_hand"] and not p["handed_over"]:
        raise HTTPException(400, "Nothing to settle for this rider")
    rid = p["rider"]["id"]
    pid = x("INSERT INTO payouts(rider_id,created,period_from,period_to,jobs,km,earned,cash_adjusted,net,status,paid_at,"
            "ref) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (rid, now(), p["since"] or now(), now(), p["jobs"], p["km"],
                                                     p["earned"], p["cash_in_hand"], p["net"], "paid", now(),
                                                     (b.get("ref") or "")[:40]))
    x("UPDATE bookings SET payout_id=? WHERE rider_id=? AND delivered_at IS NOT NULL AND payout_id IS NULL", (pid, rid))
    x("UPDATE rider_credits SET payout_id=? WHERE rider_id=? AND payout_id IS NULL", (pid, rid))
    if p["cash_in_hand"]:
        x(f"UPDATE bookings SET cash_settled=1 WHERE {CASH_HELD}", (rid,))
        x("INSERT INTO cash_deposits(rider_id,ts,amount,method,ref,admin) VALUES(?,?,?,?,?,?)",
          (rid, now(), p["cash_in_hand"], "Adjusted in payout", f"PAYOUT-{pid}", u["name"]))
    msg = (f"{rupee(p['net'])} paid for {p['jobs']} jobs" if p["net"] >= 0 else
           f"{rupee(-p['net'])} cash to deposit after adjusting {p['jobs']} jobs")
    notify_rider(rid, "Payout settled", msg, "#/r/earnings")
    audit(u, "payout", f"rider {rid} net {p['net']}")
    return {"ok": True, "net": p["net"]}


@router.post("/api/admin/cash-deposit")
async def cash_deposit(req: Request, u=Depends(finance_staff)):
    b = await req.json()
    p = rider_unpaid(num(b.get("rider_id")))
    if not p["rider"]:
        raise HTTPException(404, "Rider not found")
    if not p["cash_in_hand"]:
        raise HTTPException(400, "This rider holds no cash")
    rid = p["rider"]["id"]
    x(f"UPDATE bookings SET cash_settled=1 WHERE {CASH_HELD}", (rid,))
    x("INSERT INTO cash_deposits(rider_id,ts,amount,method,ref,admin) VALUES(?,?,?,?,?,?)",
      (rid, now(), p["cash_in_hand"], b.get("method") or "Cash at office", (b.get("ref") or "")[:40], u["name"]))
    notify_rider(rid, "Cash deposit recorded", f"{rupee(p['cash_in_hand'])} received", "#/r/earnings")
    audit(u, "cash_deposit", f"rider {rid} {p['cash_in_hand']}")
    return {"ok": True}


@router.post("/api/admin/remit")
async def remit(req: Request, u=Depends(finance_staff)):
    b = await req.json()
    did = int(b["dist_id"])
    st = dist_statement(did)["pending"]
    if not st["orders"]:
        raise HTTPException(400, "Nothing to remit")
    rid = x("INSERT INTO remittances(dist_id,ts,orders,cod,fees,net,ref,admin) VALUES(?,?,?,?,?,?,?,?)",
            (did, now(), st["orders"], st["cod"], st["fees"], st["net"], (b.get("ref") or "")[:40], u["name"]))
    x("UPDATE bookings SET remit_id=?, cod_status=CASE WHEN cod_amount>0 AND status='DELIVERED' THEN 'remitted' ELSE "
      "cod_status END WHERE type='delivery' AND dist_id=? AND status IN ('DELIVERED','RETURNED') AND remit_id IS NULL",
      (rid, did))
    from .common import notify_role
    notify_role("distributor", "COD remitted", f"{rupee(st['cod'])} COD − {rupee(st['fees'])} fees = {rupee(st['net'])}",
                "#/dist/statement", dist_id=did, email=True)
    audit(u, "remit", f"dist {did} net {st['net']}")
    return {"ok": True}


# ------------------------------------------------------------------ coupons
@router.get("/api/admin/coupons")
def coupons(u=Depends(admin)):
    return q("SELECT * FROM coupons ORDER BY active DESC, code")


@router.post("/api/admin/coupons")
async def save_coupon(req: Request, u=Depends(superadmin)):
    b = await req.json()
    code = "".join(ch for ch in (b.get("code") or "").upper() if ch.isalnum())[:16]
    if len(code) < 4:
        raise HTTPException(400, "Use 4–16 letters or numbers for the code")
    kind = "pct" if b.get("kind") == "pct" else "flat"
    val = float(b.get("value") or 0)
    if val <= 0 or (kind == "pct" and val > 90):
        raise HTTPException(400, "Enter a valid discount")
    x("INSERT OR REPLACE INTO coupons(code,kind,value,min_order,max_discount,valid_till,usage_limit,used,active,note) "
      "VALUES(?,?,?,?,?,?,?,COALESCE((SELECT used FROM coupons WHERE code=?),0),?,?)",
      (code, kind, val, int(b.get("min_order") or 0), int(b.get("max_discount") or 0), b.get("valid_till") or None,
       int(b.get("usage_limit") or 0), code, 1 if b.get("active", 1) else 0, (b.get("note") or "")[:80]))
    audit(u, "coupon", code)
    return {"ok": True}


# ------------------------------------------------------------------ analytics
@router.get("/api/admin/analytics")
def analytics(u=Depends(admin), days: int = 30):
    from .r_health import care_insights
    days = max(7, min(90, days))
    start = day_start() - (days - 1) * 86400
    home = q("SELECT * FROM bookings WHERE type='home' AND created>=?", (start,))
    dl = q("SELECT * FROM bookings WHERE type='delivery' AND created>=?", (start,))
    series = []
    for i in range(days):
        d0 = start + i * 86400
        d1 = d0 + 86400
        hb = [b for b in home if d0 <= b["created"] < d1]
        done = [b for b in hb if b["status"] in ("DELIVERED", "REPORT_READY", "SAMPLE_REJECTED")]
        series.append({"day": datetime.fromtimestamp(d0, IST).strftime("%Y-%m-%d"),
                       "bookings": len([b for b in hb if b["status"] != "CANCELLED"]),
                       "cancelled": len([b for b in hb if b["status"] == "CANCELLED"]),
                       "revenue": sum(b["amount"] for b in done),
                       "deliveries": len([b for b in dl if d0 <= b["created"] < d1])})
    done = [b for b in home if b["delivered_at"] and b["collected_at"]]
    on_time = [b for b in done if not b["sla_deadline"] or b["delivered_at"] <= b["sla_deadline"]]

    def avg(vals):
        vals = [v for v in vals if v is not None and v >= 0]
        return round(sum(vals) / len(vals)) if vals else None

    tat = {"collect_to_lab": avg([(b["delivered_at"] - b["collected_at"]) / 60 for b in done]),
           "lab_to_report": avg([(b["report_at"] - b["delivered_at"]) / 3600 for b in done if b["report_at"]]),
           "book_to_assign": avg([(b["assigned_at"] - b["created"]) / 60 for b in home if b["assigned_at"]])}
    zones = {z["id"]: z for z in q("SELECT id, name, territory_id FROM zones")}
    terrs = {t["id"]: t["name"] for t in q("SELECT id, name FROM territories")}
    by_terr = defaultdict(lambda: {"bookings": 0, "revenue": 0})
    by_zone = defaultdict(int)
    for b in home:
        if b["status"] == "CANCELLED":
            continue
        z = zones.get(b["zone_id"])
        tid = z["territory_id"] if z else "—"
        by_terr[tid]["bookings"] += 1
        by_terr[tid]["revenue"] += b["amount"] if b["status"] in ("DELIVERED", "REPORT_READY") else 0
        by_zone[b["zone_id"]] += 1
    labs = {l["id"]: l["name"] for l in q("SELECT id, name FROM labs")}
    by_lab = defaultdict(lambda: {"bookings": 0, "revenue": 0})
    for b in home:
        if b["status"] in ("DELIVERED", "REPORT_READY"):
            by_lab[b["lab_id"]]["bookings"] += 1
            by_lab[b["lab_id"]]["revenue"] += b["tests_total"] or 0
    pm = defaultdict(int)
    for b in home:
        if b["status"] != "CANCELLED":
            pm[b["pay_method"]] += 1
    riders = q("SELECT r.id, r.name, r.skill, r.territory_id, COUNT(b.id) AS jobs, COALESCE(SUM(b.rider_km),0) AS km, "
               "COALESCE(SUM(b.rider_pay),0) AS pay, AVG(b.rating) AS rating, SUM(CASE WHEN b.delivered_at<=b.sla_deadline "
               "THEN 1 ELSE 0 END) AS on_time FROM riders r LEFT JOIN bookings b ON b.rider_id=r.id AND b.delivered_at>=? "
               "GROUP BY r.id ORDER BY jobs DESC", (start,))
    ratings = [b["rating"] for b in home if b["rating"]]
    totals = {"bookings": sum(s["bookings"] for s in series), "revenue": sum(s["revenue"] for s in series),
              "cancelled": sum(s["cancelled"] for s in series), "deliveries": len(dl),
              "on_time_pct": round(100 * len(on_time) / len(done)) if done else None,
              "avg_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
              "patients": len({b["user_id"] for b in home}),
              "repeat_patients": len([uid for uid, n in __import__("collections").Counter(
                  b["user_id"] for b in home).items() if n > 1])}
    return {"days": days, "series": series, "totals": totals, "tat": tat,
            "by_territory": [{"id": k, "name": terrs.get(k, k), **v} for k, v in sorted(by_terr.items())],
            "by_zone": [{"id": k, "name": zones[k]["name"] if k in zones else k, "bookings": v,
                         "territory_id": zones[k]["territory_id"] if k in zones else None}
                        for k, v in sorted(by_zone.items(), key=lambda kv: -kv[1])],
            "by_lab": [{"id": k, "name": labs.get(k, k), **v} for k, v in sorted(by_lab.items())],
            "payment_mix": dict(pm), "riders": riders, "care": care_insights(start)}


# ------------------------------------------------------------------ exports (CSV)
@router.get("/api/admin/export/{kind}.csv")
def export(kind: str, u=Depends(admin), days: int = 30):
    since = day_start() - (max(1, days) - 1) * 86400
    out = io.StringIO()
    w = csv.writer(out)
    if kind == "bookings":
        w.writerow(["Code", "Type", "Created", "Patient/recipient", "Area", "Zone", "Lab", "Slot date", "Slot", "Status",
                    "Payment", "Pay status", "Tests total", "Fee", "Discount", "Amount", "Rider", "Collected", "At lab",
                    "On time"])
        riders = {r["id"]: r["name"] for r in q("SELECT id, name FROM riders")}
        labs = {l["id"]: l["name"] for l in q("SELECT id, name FROM labs")}
        for b in q("SELECT * FROM bookings WHERE created>=? ORDER BY created", (since,)):
            w.writerow([b["code"], b["type"], fmt_ts(b["created"], "%Y-%m-%d %H:%M"), b["patient_name"], b["sector"],
                        b["zone_id"], labs.get(b["lab_id"], ""), b["slot_date"], b["slot"], b["status"], b["pay_method"],
                        b["pay_status"], b["tests_total"], b["collection_fee"], b["discount"], b["amount"],
                        riders.get(b["rider_id"], ""), fmt_ts(b["collected_at"], "%Y-%m-%d %H:%M"),
                        fmt_ts(b["delivered_at"], "%Y-%m-%d %H:%M"),
                        "" if not b["delivered_at"] or not b["sla_deadline"] else
                        ("yes" if b["delivered_at"] <= b["sla_deadline"] else "no")])
    elif kind == "riders":
        w.writerow(["Rider", "Phone", "Role", "Territory", "Vehicle", "Pay", "Jobs", "Km", "Earned", "Rating"])
        for r in analytics(u, days)["riders"]:
            rr = q("SELECT * FROM riders WHERE id=?", (r["id"],), one=True)
            w.writerow([r["name"], rr["phone"], r["skill"], r["territory_id"] or "", rr["vehicle_no"],
                        f"{rr['pay_type']} ₹{rr['rate']}/km", r["jobs"], round(r["km"], 1), round(r["pay"]),
                        round(r["rating"], 1) if r["rating"] else ""])
    elif kind == "deliveries":
        w.writerow(["Code", "Created", "Distributor", "Recipient", "Invoice", "Value", "COD", "COD status", "Fee",
                    "Status", "Receiver", "Delivered", "Attempts"])
        dists = {d["id"]: d["name"] for d in q("SELECT id, name FROM distributors")}
        for b in q("SELECT * FROM bookings WHERE type='delivery' AND created>=? ORDER BY created", (since,)):
            w.writerow([b["code"], fmt_ts(b["created"], "%Y-%m-%d %H:%M"), dists.get(b["dist_id"], ""), b["drop_name"],
                        b["invoice_no"], b["invoice_value"], b["cod_amount"], b["cod_status"], b["delivery_fee"],
                        b["status"], b["pod_name"] or "", fmt_ts(b["delivered_at"], "%Y-%m-%d %H:%M"), b["attempt"]])
    elif kind == "payouts":
        w.writerow(["Rider", "Paid on", "Jobs", "Km", "Earned", "Cash adjusted", "Net", "Reference"])
        for p in q("SELECT p.*, r.name FROM payouts p JOIN riders r ON r.id=p.rider_id ORDER BY p.created DESC"):
            w.writerow([p["name"], fmt_ts(p["paid_at"], "%Y-%m-%d"), p["jobs"], round(p["km"], 1), round(p["earned"]),
                        round(p["cash_adjusted"]), round(p["net"]), p["ref"]])
    else:
        raise HTTPException(404, "Unknown export")
    audit(u, "export", kind)
    return Response(out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{C.BRAND["name"].lower()}-{kind}.csv"'})


# ------------------------------------------------------------------ staff, audit, messages
@router.get("/api/admin/staff")
def staff(u=Depends(admin)):
    return {"staff": q("SELECT id, name, phone, email, staff_role, active, created FROM users WHERE role='admin' "
                       "ORDER BY id"),
            "audit": q("SELECT * FROM audit ORDER BY ts DESC LIMIT 120"),
            "outbox": q("SELECT * FROM outbox ORDER BY ts DESC LIMIT 120"), "me": u}


@router.post("/api/admin/staff")
async def save_staff(req: Request, u=Depends(superadmin)):
    b = await req.json()
    name = (b.get("name") or "").strip()[:60]
    phone = digits(b.get("phone"))
    role = b.get("staff_role") if b.get("staff_role") in ("super", "ops", "finance") else "ops"
    email = _email(b)
    if not name or len(phone) != 10:
        raise HTTPException(400, "Name and a 10-digit mobile number are required")
    if email:
        other = q("SELECT id FROM users WHERE lower(email)=? AND deleted=0", (email,), one=True)
        if other and other["id"] != int(b.get("id") or 0):
            raise HTTPException(400, "Another account already uses this email")
    if b.get("id"):
        if int(b["id"]) == u["id"] and role != "super":
            raise HTTPException(400, "You cannot remove your own Super Admin access")
        x("UPDATE users SET name=?, phone=?, email=?, staff_role=?, active=? WHERE id=? AND role='admin'",
          (name, phone, email, role, 1 if b.get("active", 1) else 0, b["id"]))
    else:
        if q("SELECT id FROM users WHERE phone=?", (phone,), one=True):
            raise HTTPException(400, "An account with this number already exists")
        b["id"] = x("INSERT INTO users(role,name,phone,email,title,staff_role,created) VALUES('admin',?,?,?,?,?,?)",
                    (name, phone, email, {"super": "Super Admin", "ops": "Operations", "finance": "Finance"}[role],
                     role, now()))
    audit(u, "staff", f"{name} {role}")
    return {"ok": True, "id": int(b["id"])}


# ------------------------------------------------------------------ settings
EDITABLE = ["slot_capacity", "offer_window", "geofence_m", "sim_speed", "max_jobs", "collection_fee", "free_above",
            "delivery_base", "delivery_per_km", "delivery_cold_fee", "per_job_incentive", "pickup_fee", "wider_fallback",
            "direct_calls", "sla_minutes", "med_delivery_fee", "med_free_above", "reminder_hour", "referral_reward", "referral_welcome",
            "wallet_max_pct", "temp_min", "temp_max"]


@router.post("/api/admin/settings")
async def save_settings(req: Request, u=Depends(superadmin)):
    body = await req.json()
    sv = body.get("settings") or {}
    try:
        if float(sv.get("temp_min", setting("temp_min"))) >= float(sv.get("temp_max", setting("temp_max"))):
            raise HTTPException(400, "The lowest box temperature must be below the highest")
    except (TypeError, ValueError):
        raise HTTPException(400, "Box temperatures must be numbers")
    for k, v in sv.items():
        if k in EDITABLE:
            try:
                fv = float(v)
            except (TypeError, ValueError):
                raise HTTPException(400, f"{k} must be a number")
            if fv < 0:
                raise HTTPException(400, f"{k} cannot be negative")
            if k == "wallet_max_pct" and fv > 100:
                raise HTTPException(400, "Wallet share of a bill cannot be more than 100%")
            set_setting(k, str(fv))

    audit(u, "settings", json.dumps(body.get("settings") or {})[:300])
    return {"ok": True}


@router.post("/api/admin/reset")
def reset(u=Depends(superadmin)):
    if not C.DEMO_MODE:
        raise HTTPException(403, "Reset is only available in demo mode")
    from .v10 import backup_db
    backup_db("before-reset")   # whatever was entered stays recoverable
    from .db import drop_all
    drop_all()
    seed()
    return {"ok": True}
