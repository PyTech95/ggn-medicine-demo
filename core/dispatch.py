"""Coverage, slot capacity, the dispatch engine, rider movement simulation and operations alerts.

Home collection assignment order:
  1. the rider(s) of the territory the address is in (plus the peak-hour support rider, if set),
  2. riders of the neighbouring territories, nearest first,
  3. if enabled, any other free trained collector, nearest first,
  4. otherwise the booking waits and Admin is alerted to assign it by hand.
"""
import json
from datetime import datetime, timedelta

from . import config as C
from . import geo
from . import mailer
from .common import (ACTIVE, IST, SLOTS, event, flags, get_b, notify, notify_patient, notify_rider, set_flags,
                     today_ist, upd, user_email)
from .db import now, q, setting, set_setting, setting_raw, x

RIDER_SPEED_KMH = 25.0


# ------------------------------------------------------------------ coverage
def zone_at(lat, lng):
    qq, rr = geo.point_to_hex(lat, lng)
    return q("SELECT * FROM zones WHERE q=? AND r=?", (qq, rr), one=True)


def nearest_area(lat, lng):
    best, bd = None, 1e9
    for a in q("SELECT * FROM areas"):
        d = geo.hav(lat, lng, a["lat"], a["lng"])
        if d < bd:
            best, bd = a, d
    return best["name"] if best else ""


def check_serviceable(lat, lng):
    z = zone_at(lat, lng)
    area = nearest_area(lat, lng)
    if not z or not z["active"]:
        return {"ok": False, "zone_id": z["id"] if z else None, "sector": area, "territory": None,
                "message": f"Sorry, {area or 'this location'} is outside our service area for now"}
    t = q("SELECT * FROM territories WHERE id=?", (z["territory_id"],), one=True)
    return {"ok": True, "zone_id": z["id"], "zone": z["name"], "sector": area,
            "territory": t["name"] if t else None, "territory_id": t["id"] if t else None,
            "message": f"{area} is covered · zone {z['id']}"}


def zone_ids_of(tid):
    return [r["id"] for r in q("SELECT id FROM zones WHERE territory_id=?", (tid,))]


def territory_of(zone_id):
    z = q("SELECT territory_id FROM zones WHERE id=?", (zone_id,), one=True)
    return q("SELECT * FROM territories WHERE id=?", (z["territory_id"],), one=True) if z else None


def _hm(s):
    try:
        h, m = s.split(":")
        return int(h) * 60 + int(m)
    except Exception:
        return None


def in_peak(t, slot=None, at=None):
    if not t or not t.get("second_rider_id"):
        return False
    a, b = _hm(t.get("peak_start") or ""), _hm(t.get("peak_end") or "")
    if a is None or b is None:
        return False
    if slot:
        m = _hm(slot[:5])
    else:
        d = datetime.fromtimestamp(at or now(), IST)
        m = d.hour * 60 + d.minute
    return m is not None and a <= m < b


def territory_rider_ids(t, slot=None, at=None):
    if not t:
        return []
    ids = [r["id"] for r in q("SELECT id FROM riders WHERE territory_id=? AND active=1 AND skill='collector' "
                              "AND kyc_status='approved'", (t["id"],))]
    if t.get("rider_id") and t["rider_id"] not in ids:
        ids.insert(0, t["rider_id"])
    if in_peak(t, slot, at) and t["second_rider_id"] not in ids:
        ids.append(t["second_rider_id"])
    return ids


def neighbour_territories(tid):
    mine = q("SELECT q, r FROM zones WHERE territory_id=?", (tid,))
    cells = {(z["q"], z["r"]) for z in mine}
    around = {n for c in cells for n in geo.neighbours(*c)} - cells
    out = set()
    for z in q("SELECT q, r, territory_id FROM zones WHERE active=1"):
        if (z["q"], z["r"]) in around and z["territory_id"] and z["territory_id"] != tid:
            out.add(z["territory_id"])
    return out


def slot_availability(date, zone_id):
    t = territory_of(zone_id)
    per = int(setting("slot_capacity"))
    zids = zone_ids_of(t["id"]) if t else [zone_id]
    marks = ",".join("?" * len(zids))
    out = []
    nowd = datetime.now(IST)
    for s in SLOTS:
        riders = len(territory_rider_ids(t, slot=s)) if t else 0
        cap = per * max(1, riders)        # a territory with no rider yet is covered by its neighbours
        n = q(f"SELECT COUNT(*) AS n FROM bookings WHERE slot_date=? AND slot=? AND zone_id IN ({marks}) "
              f"AND type='home' AND status NOT IN ('CANCELLED','RECOLLECT_PENDING')", (date, s, *zids),
              one=True)["n"]
        past = date == today_ist().isoformat() and nowd.hour >= int(s[:2])
        out.append({"slot": s, "booked": n, "capacity": cap, "full": n >= cap, "past": past, "riders": riders})
    return out


# ------------------------------------------------------------------ dispatch
def active_jobs(rider_id):
    return q(f"SELECT COUNT(*) AS n FROM bookings WHERE rider_id=? AND status IN ({','.join('?' * len(ACTIVE))})",
             (rider_id, *ACTIVE), one=True)["n"]


def eligible_skills(b):
    if b["type"] == "home":
        return ("collector",)
    if b.get("vehicle") == "Van":
        return ("driver",)
    return ("transport", "collector")


def _pickup_point(b):
    return b["lat"], b["lng"]


def _candidates(b):
    """Returns [(tier, score, rider)] for every rider who may take this job right now."""
    declined = set(json.loads(b["declined"] or "[]"))
    skills = eligible_skills(b)
    maxj = int(setting("max_jobs"))
    rows = q(f"SELECT * FROM riders WHERE active=1 AND kyc_status='approved' AND status IN ('available','busy') "
             f"AND stale=0 AND skill IN ({','.join('?' * len(skills))})", skills)
    plat, plng = _pickup_point(b)
    tiers = {}
    if b["type"] == "home":
        t = territory_of(b["zone_id"]) if b.get("zone_id") else None
        own = set(territory_rider_ids(t, slot=b.get("slot") if b.get("slot_date") == today_ist().isoformat()
                                      else None)) if t else set()
        nb = neighbour_territories(t["id"]) if t else set()
        for r in rows:
            if r["id"] in own:
                tiers[r["id"]] = 0
            elif r["territory_id"] in nb:
                tiers[r["id"]] = 1
            elif setting("wider_fallback"):
                tiers[r["id"]] = 2
    else:
        for r in rows:
            if b["type"] == "delivery" and r["skill"] == "collector" and not r["can_deliver"]:
                continue
            tiers[r["id"]] = 0 if r["skill"] in ("transport", "driver") else 1
    out = []
    for r in rows:
        if r["id"] in declined or r["id"] not in tiers:
            continue
        load = active_jobs(r["id"])
        if load >= maxj:
            continue
        d = geo.hav(r["lat"], r["lng"], plat, plng)
        # a territory collector helps with pickups and deliveries only when free and close by
        if b["type"] != "home" and r["skill"] == "collector" and (load or d > 4):
            continue
        out.append((tiers[r["id"]], d + 2.5 * load + (1.5 if r["status"] == "busy" else 0), d, r))
    out.sort(key=lambda c: (c[0], c[1]))
    return out


TIER_TEXT = {0: "territory rider", 1: "neighbouring territory", 2: "nearest free rider"}


def dispatch(b):
    b = get_b(b["id"])
    if not b or b["status"] not in ("BOOKED", "OFFERED"):
        return
    # jobs are offered as soon as they are booked, also for later dates, so the rider can plan the route ahead
    cands = _candidates(b)
    f = flags(b)
    declined = json.loads(b["declined"] or "[]")
    if not cands and declined and now() - f.get("last_reset", 0) > 60:
        f["last_reset"] = now()
        set_flags(b["id"], f)
        upd(b["id"], declined="[]")
        event(b["id"], "dispatch", "Starting a new offer round with riders who missed it")
        return dispatch(b)
    if not cands:
        upd(b["id"], status="BOOKED", offer_rider_id=None, offer_expires=None)
        if not f.get("no_rider_logged"):
            event(b["id"], "dispatch", "No eligible rider free right now; Admin can assign manually")
            f["no_rider_logged"] = True
            set_flags(b["id"], f)
        return
    tier, _, d, best = cands[0]
    upd(b["id"], status="OFFERED", offer_rider_id=best["id"], offer_expires=now() + setting("offer_window"),
        offer_tier=tier)
    f["no_rider_logged"] = False
    set_flags(b["id"], f)
    label = TIER_TEXT[tier] if b["type"] == "home" else ("logistics rider" if tier == 0 else "collector nearby")
    event(b["id"], "dispatch", f"Job offered to {best['name']} ({label}, {d:.1f} km away)")
    notify_rider(best["id"], "New job offer", f"{b['code']} · {b.get('sector') or ''} · respond in "
                                              f"{int(setting('offer_window'))} s", "#/r")


def dispatch_pending():
    for b in q("SELECT * FROM bookings WHERE status='BOOKED'"):
        f = flags(b)
        if f.get("no_rider_logged") and int(now()) % 20 > 2:
            continue
        dispatch(b)


def accept_offer(b, r):
    upd(b["id"], status="ASSIGNED", rider_id=r["id"], offer_rider_id=None, offer_expires=None, assigned_at=now())
    f = flags(b)
    f["km_start"] = r["km_today"]
    set_flags(b["id"], f)
    event(b["id"], "rider", f"{r['name']} accepted the job")
    if b["type"] == "home":
        event(b["id"], "system", "App notification sent to patient: collector assigned, please confirm availability")
        notify_patient(get_b(b["id"]), "assigned")


def job_km_pay(b, r):
    """Kilometres ridden for this job and what the rider earns for it. A rider who took the sample or parcel over
    from another rider is paid for the kilometres from the handover point; the per-job amount went to the first
    rider (see transfer_custody)."""
    f = flags(b)
    km = max(0.0, (r["km_today"] or 0) - f.get("km_start", r["km_today"] or 0))
    if km < 0.2:
        start = f.get("leg_from") or (b["lat"], b["lng"])
        km = round(geo.hav(start[0], start[1], *(_drop(b))) + 1.0, 1)
    pay = km * (r["rate"] or 0) + (0 if f.get("carried") else (r["per_job"] or 0))
    return round(km, 1), round(pay, 2)


def refresh_status(rider_id):
    """busy ⇄ available after jobs move between riders. Break and off duty are the rider's own choice."""
    left = active_jobs(rider_id)
    x("UPDATE riders SET status=? WHERE id=? AND status IN ('available','busy')",
      ("busy" if left else "available", rider_id))


CARRIED = ("COLLECTED", "TO_LAB", "OUT_FOR_DELIVERY", "AT_DROP", "FAILED", "RETURNING")


def transfer_custody(b, to, actor, text):
    """A collected sample or a picked-up parcel moves from one rider to another.

    The first rider did the visit, so he is credited now for his kilometres and the per-job amount, and any cash he
    took stays in his name. The second rider's kilometres count from the handover point."""
    old = q("SELECT * FROM riders WHERE id=?", (b["rider_id"],), one=True) if b.get("rider_id") else None
    f = flags(b)
    if old and old["id"] != to["id"] and b["status"] in CARRIED:
        km = max(0.0, (old["km_today"] or 0) - f.get("km_start", old["km_today"] or 0))
        if km < 0.2:
            start = f.get("leg_from") or (b["lat"], b["lng"])
            km = geo.hav(start[0], start[1], old["lat"], old["lng"]) + 1.0
        pay = km * (old["rate"] or 0) + (0 if f.get("carried") else (old["per_job"] or 0))
        x("INSERT INTO rider_credits(rider_id,booking_id,ts,km,amount,note) VALUES(?,?,?,?,?,?)",
          (old["id"], b["id"], now(), round(km, 1), round(pay, 2), f"{b['code']} handed to {to['name']}"))
        f["carried"] = True
        f["leg_from"] = [old["lat"], old["lng"]]
    f["km_start"] = to["km_today"]
    f.pop("handover", None)
    f.pop("at_lab", None)
    set_flags(b["id"], f)
    upd(b["id"], rider_id=to["id"])
    event(b["id"], actor, text)
    if old:
        refresh_status(old["id"])
    refresh_status(to["id"])


def _drop(b):
    if b["type"] == "delivery":
        return b["drop_lat"], b["drop_lng"]
    lab = q("SELECT lat, lng FROM labs WHERE id=?", (b["lab_id"],), one=True)
    return (lab["lat"], lab["lng"]) if lab else (b["lat"], b["lng"])


def finish_job(b, rider_id):
    r = q("SELECT * FROM riders WHERE id=?", (rider_id,), one=True)
    if not r:
        return
    km, pay = job_km_pay(b, r)
    upd(b["id"], rider_km=km, rider_pay=pay)
    left = active_jobs(r["id"])
    x("UPDATE riders SET jobs_done=jobs_done+1, status=? WHERE id=? AND status!='break' AND status!='offline'",
      ("busy" if left else "available", r["id"]))


# ------------------------------------------------------------------ simulation (demo) and housekeeping
def _target(b):
    st = b["status"]
    if st == "EN_ROUTE":
        return b["lat"], b["lng"]
    if st == "TO_LAB":
        lab = q("SELECT lat, lng FROM labs WHERE id=?", (b["lab_id"],), one=True)
        return (lab["lat"], lab["lng"]) if lab else None
    if st == "OUT_FOR_DELIVERY":
        return b["drop_lat"], b["drop_lng"]
    if st == "RETURNING":
        return b["lat"], b["lng"]
    return None


def reset_daily_counters():
    d = today_ist().isoformat()
    if setting_raw("counters_day") != d:
        x("UPDATE riders SET km_today=0, jobs_done=0")
        set_setting("counters_day", d)


def evening_reminders():
    """Once a day after the reminder hour (IST): remind tomorrow's patients, by app and email, about the visit and
    fasting."""
    nowi = datetime.now(IST)
    d = nowi.date().isoformat()
    if setting_raw("reminder_day") == d or nowi.hour < int(setting("reminder_hour") or 19):
        return
    set_setting("reminder_day", d)
    tomorrow = (nowi.date() + timedelta(days=1)).isoformat()
    for b in q("SELECT * FROM bookings WHERE type='home' AND slot_date=? AND status NOT IN ('CANCELLED','DELIVERED',"
               "'REPORT_READY','SAMPLE_REJECTED','RECOLLECT_PENDING','PAYMENT_PENDING')", (tomorrow,)):
        try:
            tests = json.loads(b["tests"] or "[]")
        except Exception:
            tests = []
        fasting = any(t.get("fasting") for t in tests)
        msg = (f"Your home collection {b['code']} is tomorrow, {b['slot']}. "
               + ("Fasting is needed: do not eat for 10–12 hours before the visit (water is fine)." if fasting
                  else "No fasting is needed."))
        notify(b["user_id"], "Visit tomorrow" + (" · fasting needed" if fasting else ""), msg, f"#/p/b/{b['id']}",
               sms_phone=b["contact_main"], kind="reminder")
        to = user_email(b["user_id"])
        if to:
            E = mailer
            body = (E.para(f"This is a reminder for your home sample collection <b>tomorrow, {E.esc(b['slot'])}</b> "
                           f"at {E.esc(b['addr'] or '')}.")
                    + (E.para("<b>Fasting needed.</b> Please do not eat or drink anything except water for 10–12 hours "
                              "before the visit. Take your regular medicines only if your doctor has said so.")
                       if fasting else E.para("No fasting is needed for these tests."))
                    + E.para("Keep the patient's 4-digit code ready for the collector.", muted=True, small=True)
                    + E.button("Open booking", E.app_link(f"#/p/b/{b['id']}")))
            E.send(to, f"Reminder: sample collection tomorrow · {b['code']}", "Your visit is tomorrow", body,
                   "reminder")


def tick():
    t = now()
    reset_daily_counters()
    evening_reminders()
    try:
        from .health import daily_reminders
        daily_reminders()
    except Exception as e:
        print("care reminders error:", repr(e))
    try:
        from .v5 import tick as v5_tick
        v5_tick()
    except Exception as e:
        print("v5 tick error:", repr(e))
    mult = setting("sim_speed") if C.DEMO_MODE else 1
    step = RIDER_SPEED_KMH * mult * 2 / 3600.0
    moving = set()
    # Demo only: a rider rides towards the job they acted on most recently. In production nobody is moved by the
    # server: a rider is where their phone last said, and the map never shows a made-up position.
    for b in q("SELECT * FROM bookings WHERE status IN ('EN_ROUTE','TO_LAB','OUT_FOR_DELIVERY','RETURNING') "
               "AND rider_id IS NOT NULL ORDER BY updated DESC") if C.DEMO_MODE else []:
        r = q("SELECT * FROM riders WHERE id=?", (b["rider_id"],), one=True)
        if not r or r["gps_mode"] != "sim" or r["id"] in moving:
            continue
        tgt = _target(b)
        if not tgt:
            continue
        moving.add(r["id"])
        d = geo.hav(r["lat"], r["lng"], *tgt)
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
        x("UPDATE riders SET lat=?, lng=?, km_today=km_today+?, last_update=?, status='busy' WHERE id=?",
          (r["lat"] + (tgt[0] - r["lat"]) * frac, r["lng"] + (tgt[1] - r["lng"]) * frac, min(step, d), t, r["id"]))
    # free simulated riders drift back towards their territory base
    if C.DEMO_MODE:
        for r in q("SELECT * FROM riders WHERE gps_mode='sim' AND status='available' AND base_lat IS NOT NULL"):
            if r["id"] in moving or active_jobs(r["id"]):
                continue
            d = geo.hav(r["lat"], r["lng"], r["base_lat"], r["base_lng"])
            if d > 0.25:
                frac = min(1.0, step * 0.5 / d)
                x("UPDATE riders SET lat=?, lng=?, km_today=km_today+? WHERE id=?",
                  (r["lat"] + (r["base_lat"] - r["lat"]) * frac, r["lng"] + (r["base_lng"] - r["lng"]) * frac,
                   min(step * 0.5, d), r["id"]))
        x("UPDATE riders SET last_update=? WHERE stale=0 AND gps_mode='sim' AND status IN ('available','busy','break')",
          (t,))
    for b in q("SELECT * FROM bookings WHERE status='OFFERED' AND offer_expires<?", (t,)):
        r = q("SELECT name FROM riders WHERE id=?", (b["offer_rider_id"],), one=True)
        dec = json.loads(b["declined"] or "[]") + [b["offer_rider_id"]]
        upd(b["id"], declined=json.dumps(dec), status="BOOKED", offer_rider_id=None)
        event(b["id"], "dispatch", f"No response from {r['name'] if r else 'rider'} in time; offering to next rider")
        dispatch(b)
    dispatch_pending()


# ------------------------------------------------------------------ alerts for the operations team
def compute_alerts():
    t = now()
    out = []
    for r in q("SELECT * FROM riders WHERE status!='offline' AND active=1"):
        mins = (t - (r["last_update"] or t)) / 60
        if mins >= 5:
            out.append({"kind": "stale", "level": "warn", "text": f"No new update from {r['name']} for {int(mins)} min",
                        "sub": "Possible causes: network, phone restrictions or device issue", "rider_id": r["id"]})
    for b in q("SELECT * FROM bookings WHERE status IN ('COLLECTED','TO_LAB','OUT_FOR_DELIVERY') "
               "AND sla_deadline IS NOT NULL"):
        left = (b["sla_deadline"] - t) / 60
        if left <= 30:
            what = f"Box {b['box_id']}" if b["type"] != "delivery" else f"Delivery {b['code']}"
            dest = "reach lab" if b["type"] != "delivery" else "reach the customer"
            out.append({"kind": "sla", "level": "warn" if left > 0 else "crit",
                        "text": (f"{what}: {int(left)} min left to {dest}" if left > 0 else
                                 f"{what} is {int(-left)} min past the deadline"),
                        "sub": f"{b['code']} · consider reassigning to a nearby rider", "booking_id": b["id"]})
    for b in q("SELECT * FROM bookings WHERE status='UNREACHABLE'"):
        asked = flags(b).get("office_call")
        out.append({"kind": "unreachable", "level": "warn",
                    "text": f"Booking {b['code']}: call the patient" if asked else f"Booking {b['code']} pending",
                    "sub": ("The rider asks the office to call the patient and confirm the visit" if asked else
                            "The patient did not answer the rider’s calls")
                           + f" · {b['patient_name']} · {b['contact_main'] or ''}"
                           + (f" · alternate {b['contact_alt']}" if b["contact_alt"] else ""), "booking_id": b["id"]})
    for b in q("SELECT * FROM bookings WHERE pay_status='verifying'"):
        out.append({"kind": "payment", "level": "info", "text": f"UPI payment awaiting bank match · {b['code']}",
                    "sub": f"UTR {b['utr']} · ₹{b['amount']:,}", "booking_id": b["id"]})
    today = today_ist().isoformat()
    for b in q("SELECT * FROM bookings WHERE status='BOOKED' AND (slot_date IS NULL OR slot_date<=?)", (today,)):
        out.append({"kind": "norider", "level": "info", "text": f"{b['code']} waiting for a rider",
                    "sub": "No eligible rider free; assign manually", "booking_id": b["id"]})
    for b in q("SELECT * FROM bookings WHERE status='FAILED'"):
        out.append({"kind": "failed", "level": "warn", "text": f"Delivery {b['code']} could not be completed",
                    "sub": b["fail_reason"] or "", "booking_id": b["id"]})
    n = q("SELECT COUNT(*) AS n FROM bookings WHERE refund_status='pending'", one=True)["n"]
    if n:
        out.append({"kind": "refund", "level": "info", "text": f"{n} refund{'s' if n > 1 else ''} waiting for approval",
                    "sub": "Finance → Refunds"})
    n = q("SELECT COUNT(*) AS n FROM rider_apps WHERE status='pending'", one=True)["n"]
    if n:
        out.append({"kind": "rider_app", "level": "info", "text": f"{n} new rider application{'s' if n > 1 else ''}",
                    "sub": "Riders → Applications"})
    for tr in q("SELECT * FROM territories WHERE active=1 AND rider_id IS NULL"):
        out.append({"kind": "territory", "level": "info", "text": f"{tr['id']} {tr['name']} has no rider yet",
                    "sub": "Neighbouring territories are covering it. Assign a rider in Zones."})
    for a in q("SELECT * FROM alerts WHERE resolved=0 ORDER BY ts DESC"):
        out.insert(0, {"kind": a["kind"], "level": "crit" if a["kind"] in ("sos", "mismatch") else "warn",
                       "text": a["text"], "sub": datetime.fromtimestamp(a["ts"], IST).strftime("%I:%M %p"),
                       "alert_id": a["id"], "booking_id": a["booking_id"]})
    return out
