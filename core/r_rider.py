"""Rider app: duty, offers, live location, home collection, clinic pickups, medicine deliveries, earnings, SOS,
and the public 'join as a rider' application."""
import json
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile

from . import config as C
from . import geo
from .auth import auth, digits, need
from .common import (ACTIVE, day_start, event, flags, get_b, log_temp, notify, notify_patient, notify_role, num,
                     rupee, set_flags, today_ist, upd)
from .db import now, q, setting, x
from .dispatch import accept_offer, active_jobs, dispatch, finish_job, neighbour_territories
from .finance import CASH_HELD, rider_credit
from .r_meds import med_progress
from .views import booking_view

router = APIRouter()


def rider_of(u=Depends(auth)):
    need(u, "rider")
    r = q("SELECT * FROM riders WHERE id=?", (u["rider_id"],), one=True)
    if not r or not r["active"]:
        raise HTTPException(403, "This rider account is not active")
    return r


def _earnings(r):
    t0 = day_start()
    today = q("SELECT COUNT(*) AS jobs, COALESCE(SUM(rider_pay),0) AS pay FROM bookings WHERE rider_id=? AND "
              "delivered_at>=?", (r["id"], t0), one=True)
    unpaid = q("SELECT COUNT(*) AS jobs, COALESCE(SUM(rider_pay),0) AS pay, COALESCE(SUM(rider_km),0) AS km FROM "
               "bookings WHERE rider_id=? AND delivered_at IS NOT NULL AND payout_id IS NULL", (r["id"],), one=True)
    cash = q(f"SELECT COALESCE(SUM(cash_amount),0) AS c FROM bookings WHERE {CASH_HELD}", (r["id"],), one=True)["c"]
    # visits he did and then handed to another rider for the lab drop are paid too
    cr_today, cr_unpaid = rider_credit(r["id"], since=t0, unpaid=False), rider_credit(r["id"])
    return {"km": round(r["km_today"], 1), "rate": r["rate"], "per_job": r["per_job"], "pay_type": r["pay_type"],
            "jobs": today["jobs"], "today": round(today["pay"] + cr_today["pay"]),
            "unpaid": round(unpaid["pay"] + cr_unpaid["pay"]), "unpaid_jobs": unpaid["jobs"],
            "handed_over": cr_unpaid["n"], "cash_in_hand": round(cash)}


@router.get("/api/rider/home")
def rider_home(r=Depends(rider_of)):
    offers = q("SELECT * FROM bookings WHERE status='OFFERED' AND offer_rider_id=?", (r["id"],))
    jobs = q(f"SELECT * FROM bookings WHERE rider_id=? AND status IN ({','.join('?' * len(ACTIVE))}) ORDER BY "
             f"slot_date, assigned_at", (r["id"], *ACTIVE))
    done = q("SELECT * FROM bookings WHERE rider_id=? AND delivered_at>=? ORDER BY delivered_at DESC LIMIT 15",
             (r["id"], day_start()))
    ov = []
    for o in offers:
        v = booking_view(o, "rider", light=True)
        v["offer_left"] = max(0, round(o["offer_expires"] - now()))
        v["offer_dist_km"] = round(geo.hav(r["lat"], r["lng"], o["lat"], o["lng"]), 1)
        ov.append(v)
    terr = q("SELECT * FROM territories WHERE id=?", (r["territory_id"],), one=True) if r["territory_id"] else None
    if terr:
        terr["zones"] = q("SELECT id, name FROM zones WHERE territory_id=? ORDER BY id", (terr["id"],))
        terr["neighbours"] = sorted(neighbour_territories(terr["id"]))
    payouts = q("SELECT * FROM payouts WHERE rider_id=? ORDER BY created DESC LIMIT 6", (r["id"],))
    unread = q("SELECT COUNT(*) AS n FROM notifications n JOIN users u ON u.id=n.user_id WHERE u.rider_id=? AND "
               "n.read=0", (r["id"],), one=True)["n"]
    handed = q("SELECT c.km, c.amount, c.note, c.ts, b.code FROM rider_credits c JOIN bookings b ON b.id=c.booking_id "
               "WHERE c.rider_id=? AND c.ts>=? ORDER BY c.ts DESC LIMIT 15", (r["id"], day_start()))
    return {"rider": r, "territory": terr, "offers": ov, "jobs": [booking_view(j, "rider", light=True) for j in jobs],
            "done": [booking_view(j, "rider", light=True) for j in done], "handed": handed,
            "earnings": _earnings(r), "payouts": payouts, "unread": unread, "demo": C.DEMO_MODE}


@router.post("/api/rider/duty")
async def rider_duty(req: Request, r=Depends(rider_of)):
    st = (await req.json()).get("status")
    if st not in ("available", "break", "offline"):
        raise HTTPException(400, "Unknown status")
    if st == "offline" and active_jobs(r["id"]):
        raise HTTPException(400, "Finish or hand back your active jobs before going off duty")
    if st == "available" and active_jobs(r["id"]):
        st = "busy"
    x("UPDATE riders SET status=?, stale=0, last_update=? WHERE id=?", (st, now(), r["id"]))
    return {"ok": True}


@router.post("/api/rider/location")
async def rider_location(req: Request, r=Depends(rider_of)):
    """Live GPS from the rider's phone (production). Small jitters are ignored; big jumps are not counted as km."""
    b = await req.json()
    try:
        lat, lng = float(b["lat"]), float(b["lng"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(400, "Location missing")
    acc = float(b.get("accuracy") or 0)
    d = geo.hav(r["lat"], r["lng"], lat, lng) if r["lat"] is not None else 0
    add = d if 0.015 < d < 2.0 and acc < 80 else 0
    x("UPDATE riders SET lat=?, lng=?, km_today=km_today+?, last_update=?, stale=0, gps_mode='device' WHERE id=?",
      (lat, lng, add, now(), r["id"]))
    if acc < 100:
        from .v9 import record_point   # the day's route for Admin (field visits)
        record_point(r["id"], lat, lng, acc)
    return {"ok": True, "km_added": round(add, 3)}


@router.post("/api/rider/gps-mode")
async def rider_gps_mode(req: Request, r=Depends(rider_of)):
    mode = (await req.json()).get("mode")
    if mode not in ("sim", "device"):
        raise HTTPException(400, "Unknown mode")
    if mode == "sim" and not C.DEMO_MODE:
        raise HTTPException(400, "Simulation is only available in demo mode")
    x("UPDATE riders SET gps_mode=? WHERE id=?", (mode, r["id"]))
    return {"ok": True}


@router.post("/api/rider/offers/{bid}/{action}")
def rider_offer(bid: int, action: str, r=Depends(rider_of)):
    b = get_b(bid)
    if not b or b["status"] != "OFFERED" or b["offer_rider_id"] != r["id"]:
        raise HTTPException(400, "This offer has expired or moved to another rider")
    if action == "accept":
        if r["status"] in ("break", "offline"):
            raise HTTPException(400, "Go on duty to accept jobs")
        accept_offer(b, r)
        if b["type"] == "delivery":
            patient_order = b.get("subtype") == "patient"
            notify_role("distributor", "Rider assigned",
                        f"{r['name']} ({r['vehicle_no'] or r['vehicle']}) is coming for {b['code']}. "
                        + ("Ask for the order OTP and enter it when you hand over." if patient_order
                           else f"Deliver to {b['drop_name']}."),
                        "#/dist/meds" if patient_order else "#/dist/orders", dist_id=b["dist_id"])
            if patient_order and b["user_id"]:
                notify(b["user_id"], "Rider assigned", f"{r['name']} is going to the shop to collect your medicines.",
                       "#/p/meds")
        if r["status"] == "available":
            x("UPDATE riders SET status='busy' WHERE id=?", (r["id"],))
    elif action == "decline":
        dec = json.loads(b["declined"] or "[]") + [r["id"]]
        upd(bid, declined=json.dumps(dec), status="BOOKED", offer_rider_id=None)
        event(bid, "rider", f"{r['name']} declined; offering to the next eligible rider")
        dispatch({"id": bid})
    else:
        raise HTTPException(400, "Unknown action")
    return {"ok": True}


@router.post("/api/rider/sos")
def rider_sos(r=Depends(rider_of)):
    x("INSERT INTO alerts(ts,kind,text,rider_id) VALUES(?,?,?,?)",
      (now(), "sos", f"SOS from {r['name']} at {r['lat']:.4f}, {r['lng']:.4f}", r["id"]))
    notify_role("admin", "SOS from a rider", f"{r['name']} needs help · open Live operations", "#/admin", email=True)
    return {"ok": True}


def _near(r, lat, lng, b=None, body=None, where="arrived"):
    """The step unlocks near the place. A wrong map pin or weak GPS must not strand the rider at the door: when the
    rider confirms he is there (`override`), the step goes ahead, the distance is written in the job log and Admin gets
    an alert. The codes at the door, the lab and the customer still decide every real handover.
    Returns the words for the job log."""
    d = geo.hav(r["lat"], r["lng"], lat, lng) * 1000
    g = setting("geofence_m")
    if d <= g:
        return f"geo-check passed, {d:.0f} m"
    far = f"{d:.0f} m" if d < 1000 else f"{d / 1000:.1f} km"
    if b and body and body.get("override"):
        x("INSERT INTO alerts(ts,kind,text,rider_id,booking_id) VALUES(?,?,?,?,?)",
          (now(), "geo", f"{b['code']}: {r['name']} marked ‘{where}’ while the phone showed {far} from the place. "
                         f"Check the map pin or the rider’s location.", r["id"], b["id"]))
        return f"marked by the rider; the phone showed {far} from the place"
    raise HTTPException(400, f"You are {far} away. This works within {g:.0f} m of the location.")


@router.post("/api/jobs/{bid}/action")
async def job_action(bid: int, req: Request, r=Depends(rider_of)):
    b = get_b(bid)
    if not b or b["rider_id"] != r["id"]:
        raise HTTPException(403, "Not your job")
    body = await req.json()
    a = body.get("action")
    st = b["status"]
    f = flags(b)
    home, dl = b["type"] == "home", b["type"] == "delivery"
    if a == "release":
        if st not in ("ASSIGNED", "CONFIRMING", "CONFIRMED", "UNREACHABLE"):
            raise HTTPException(400, "A job can be handed back only before the trip starts")
        dec = json.loads(b["declined"] or "[]") + [r["id"]]
        upd(bid, status="BOOKED", rider_id=None, declined=json.dumps(dec))
        event(bid, "rider", f"{r['name']} handed the job back; offering to the next rider")
        if not active_jobs(r["id"]) and r["status"] == "busy":
            x("UPDATE riders SET status='available' WHERE id=?", (r["id"],))
        dispatch({"id": bid})
        return {"ok": True, "released": True}
    if a == "office_call":
        # the rider cannot reach the patient himself (no call line, or nobody answers): the office calls and confirms
        if not home or st not in ("ASSIGNED", "CONFIRMING", "UNREACHABLE"):
            raise HTTPException(400, "Confirmation is not needed now")
        f["office_call"] = True
        set_flags(bid, f)
        upd(bid, status="UNREACHABLE")
        event(bid, "rider", f"{r['name']} asked the office to call the patient and confirm the visit")
        notify_role("admin", "Call the patient", f"{b['code']}: {r['name']} asks the office to call "
                                                 f"{b['patient_name']} and confirm the visit", "#/admin", email=True)
    elif a in ("call_main", "call_alt"):
        if not home or st not in ("ASSIGNED", "CONFIRMING", "UNREACHABLE"):
            raise HTTPException(400, "Confirmation is not needed now")
        if a == "call_alt" and not b["contact_alt"]:
            raise HTTPException(400, "This patient gave no alternate number")
        which = "main" if a == "call_main" else "alternate"
        call = "Masked call" if C.integrations()["calls"] or C.DEMO_MODE else "Call"
        if body.get("result") == "confirmed":
            upd(bid, status="CONFIRMED")
            event(bid, "rider", f"{call} to {which} number: patient confirmed availability and address")
        else:
            f[a] = "no_answer"
            set_flags(bid, f)
            if a == "call_alt" or not b["contact_alt"]:
                upd(bid, status="UNREACHABLE")
                event(bid, "rider", f"{call} to {which} number: no answer — booking kept pending for Admin")
            else:
                upd(bid, status="CONFIRMING")
                event(bid, "rider", f"{call} to {which} number: no answer")
    elif a == "start_trip":
        if home and st != "CONFIRMED":
            raise HTTPException(400, "Confirm the patient’s availability before starting")
        if not home and st != "ASSIGNED":
            raise HTTPException(400, "Trip already started")
        upd(bid, status="EN_ROUTE")
        x("UPDATE riders SET status='busy' WHERE id=?", (r["id"],))
        event(bid, "rider", "Trip started" + ("" if home else " to pickup"))
        if home:
            notify_patient(get_b(bid), "en_route")
    elif a == "arrive":
        if st != "EN_ROUTE":
            raise HTTPException(400, "Start the trip first")
        how = _near(r, b["lat"], b["lng"], b, body, "arrived at the address" if home else "arrived at pickup")
        upd(bid, status="ARRIVED")
        event(bid, "rider", f"Arrived at {'address' if home else 'pickup'} ({how})")
        if home:
            notify_patient(get_b(bid), "arrived")
    elif a == "verify":
        if st != "ARRIVED" or not home:
            raise HTTPException(400, "Mark arrival first")
        if str(body.get("code", "")).strip() != b["verify_code"]:
            event(bid, "rider", "Verification code did not match")
            raise HTTPException(400, "Code does not match. Ask the patient for the code shown in their app.")
        f["verified"] = True
        set_flags(bid, f)
        event(bid, "rider", "Collector identity verified with patient’s code")
    elif a == "collect" and not dl:
        if st != "ARRIVED":
            raise HTTPException(400, "Mark arrival first")
        if home and not f.get("verified"):
            raise HTTPException(400, "Verify the patient’s code first")
        box = str(body.get("box_id", "")).strip().upper()
        count = num(body.get("tubes"))
        if not box.startswith("BX-") or len(box) < 6:
            raise HTTPException(400, "Scan the box QR or type its ID, like BX-2210")
        if q("SELECT id FROM bookings WHERE box_id=? AND id!=? AND status NOT IN ('REPORT_READY','DELIVERED',"
             "'CANCELLED','SAMPLE_REJECTED')", (box, bid), one=True):
            raise HTTPException(400, f"{box} is already in use on another active booking")
        if count < 1 or count > 30:
            raise HTTPException(400, "Enter the tube or box count")
        kw, extra = {}, ""
        if b["pay_method"] == "cash" and home:
            if not body.get("cash_collected"):
                raise HTTPException(400, f"Collect ₹{b['amount']:,} cash and tick the box")
            kw.update(pay_status="cash_collected", cash_amount=b["amount"], cash_settled=0, cash_rider_id=r["id"])
            extra = f"; ₹{b['amount']:,} cash collected"
        if body.get("temp_c") not in (None, ""):
            try:
                if not -20 <= float(body["temp_c"]) <= 50:
                    raise ValueError
            except (TypeError, ValueError):
                raise HTTPException(400, "Enter the box temperature in °C, for example 6")
        tests = json.loads(b["tests"] or "[]")
        sla = min([t["sla_min"] for t in tests] or [int(setting("sla_minutes"))]) if home else \
            max(30, round(((b["sla_deadline"] or now() + 7200) - now()) / 60))
        upd(bid, status="COLLECTED", box_id=box, tubes=count, sla_deadline=now() + sla * 60, collected_at=now(), **kw)
        event(bid, "rider", f"{'Sample collected' if home else 'Picked up'}; box {box} sealed, {count} "
                            f"{'tubes' if home else 'boxes'}{', photo saved' if b['photo'] else ''}{extra}. "
                            f"Lab deadline in {sla} min")
        if home and body.get("temp_c") not in (None, ""):
            log_temp(b, "collection", body.get("temp_c"), "rider")
        if home:
            notify_patient(get_b(bid), "collected")
        notify_role("lab", "Sample on the way", f"{box} ({b['code']}) collected; deadline in {sla} min",
                    "#/lab/receive", lab_id=b["lab_id"])
    elif a == "to_lab":
        if st != "COLLECTED":
            raise HTTPException(400, "Collect the sample first")
        upd(bid, status="TO_LAB")
        x("UPDATE riders SET status='busy' WHERE id=?", (r["id"],))
        lab = q("SELECT name FROM labs WHERE id=?", (b["lab_id"],), one=True)
        event(bid, "rider", f"Left for {lab['name']}")
    # ---------------- medicine delivery steps
    elif dl and a == "pickup":
        if b.get("subtype") == "patient":
            raise HTTPException(400, "The shop confirms the pickup: tell them the order OTP shown here.")
        if st != "ARRIVED":
            raise HTTPException(400, "Mark arrival at the pickup first")
        count = num(body.get("packages"))
        if count < 1:
            raise HTTPException(400, "Enter the number of packages picked up")
        if b["cold_chain"] and not body.get("cold_ok"):
            raise HTTPException(400, "Confirm the cold box is packed with ice packs (2–8 °C)")
        upd(bid, status="OUT_FOR_DELIVERY", tubes=count, collected_at=now(),
            box_id=(str(body.get("package_id") or "").strip().upper() or None))
        event(bid, "rider", f"Picked up {count} package{'s' if count > 1 else ''}"
                            f"{'; cold box sealed' if b['cold_chain'] else ''}. Out for delivery")
        notify_role("distributor", "Out for delivery", f"{b['code']} picked up by {r['name']}", "#/dist/orders",
                    dist_id=b["dist_id"])
        med_progress(get_b(bid), "out")
    elif dl and a == "arrive_drop":
        if st != "OUT_FOR_DELIVERY":
            raise HTTPException(400, "Pick up the order first")
        how = _near(r, b["drop_lat"], b["drop_lng"], b, body, "arrived at the delivery address")
        upd(bid, status="AT_DROP")
        event(bid, "rider", f"Arrived at {b['drop_name']} ({how})")
    elif dl and a == "deliver":
        patient_order = b.get("subtype") == "patient"
        if st != "AT_DROP" and not (patient_order and st == "OUT_FOR_DELIVERY"):
            raise HTTPException(400, "Mark arrival at the delivery address first")
        if patient_order:
            # one order OTP is used at the shop; at the door the rider records who received it, where he was and a photo
            far = geo.hav(r["lat"], r["lng"], b["drop_lat"], b["drop_lng"]) * 1000 if b.get("drop_lat") else 0
            if far > 1500 and not C.DEMO_MODE:
                x("INSERT INTO alerts(ts,kind,text,rider_id,booking_id) VALUES(?,?,?,?,?)",
                  (now(), "pod_far", f"{b['code']} marked delivered {far / 1000:.1f} km from the address", r["id"], bid))
        elif str(body.get("otp", "")).strip() != b["pod_otp"]:
            event(bid, "rider", "Delivery OTP did not match")
            raise HTTPException(400, "OTP does not match. Ask the receiver for the OTP sent to their phone.")
        name = (body.get("receiver") or "").strip()[:60]
        if not name:
            raise HTTPException(400, "Enter the name of the person who received it")
        kw, extra = {}, ""
        if b["cod_amount"]:
            if not body.get("cod_collected"):
                raise HTTPException(400, f"Collect ₹{b['cod_amount']:,} and tick the box")
            kw.update(cod_status="collected", cash_amount=b["cod_amount"], cash_settled=0, cash_rider_id=r["id"])
            extra = f"; ₹{b['cod_amount']:,} COD collected"
        upd(bid, status="DELIVERED", pod_name=name, delivered_at=now(), **kw)
        event(bid, "rider", f"Delivered to {name}{'' if b.get('subtype') == 'patient' else ' with OTP'}{extra}"
                            f"{'; photo saved' if b['pod_photo'] else ''}")
        finish_job(get_b(bid), r["id"])
        med_progress(get_b(bid), "delivered")
        notify_role("distributor", "Delivered", f"{b['code']} delivered to {b['drop_name']} ({name}){extra}",
                    "#/dist/orders", dist_id=b["dist_id"])
    elif dl and a == "fail":
        if st not in ("AT_DROP", "OUT_FOR_DELIVERY"):
            raise HTTPException(400, "This step is not available now")
        reason = (body.get("reason") or "").strip()[:140]
        if not reason:
            raise HTTPException(400, "Choose why the delivery could not be completed")
        upd(bid, status="FAILED", fail_reason=reason)
        event(bid, "rider", f"Delivery attempt failed: {reason}")
        med_progress(get_b(bid), "failed")
        notify_role("distributor", "Delivery attempt failed", f"{b['code']} · {reason}", "#/dist/orders",
                    dist_id=b["dist_id"], email=True)
    elif dl and a == "return_start":
        if st != "FAILED":
            raise HTTPException(400, "This step is not available now")
        upd(bid, status="RETURNING")
        event(bid, "rider", f"Returning the order to {b['pickup_name'] or 'the warehouse'}")
    elif dl and a == "returned":
        if st != "RETURNING":
            raise HTTPException(400, "Start the return first")
        how = _near(r, b["lat"], b["lng"], b, body, "returned")
        upd(bid, status="RETURNED", delivered_at=now())
        event(bid, "rider", f"Order returned to {b['pickup_name'] or 'the warehouse'} ({how})")
        med_progress(get_b(bid), "returned")
        finish_job(get_b(bid), r["id"])
        notify_role("distributor", "Order returned",
                    f"{b['code']} is back with you" + ("" if how.startswith("geo") else
                                                      ". The rider’s phone was not at your address: please check that "
                                                      "you have the parcel and tell us if you do not."),
                    "#/dist/orders", dist_id=b["dist_id"], email=True)
    else:
        raise HTTPException(400, "Unknown action")
    return booking_view(get_b(bid), "rider")


async def _save_upload(file, prefix, bid):
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(400, "Photo is too large (max 8 MB)")
    ext = (Path(file.filename or "x.jpg").suffix or ".jpg").lower()[:5]
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".heic", ".pdf"):
        raise HTTPException(400, "Upload a photo")
    name = f"{prefix}_{bid}_{secrets.token_hex(8)}{ext}"
    (C.UPLOADS / name).write_bytes(data)
    return name


@router.post("/api/jobs/{bid}/photo")
async def job_photo(bid: int, file: UploadFile = File(...), kind: str = Form("box"), r=Depends(rider_of)):
    b = get_b(bid)
    if not b or b["rider_id"] != r["id"]:
        raise HTTPException(403, "Not your job")
    name = await _save_upload(file, "pod" if kind == "pod" else "photo", bid)
    if kind == "pod":
        upd(bid, pod_photo=name)
        event(bid, "rider", "Proof-of-delivery photo saved")
    else:
        upd(bid, photo=name)
        event(bid, "rider", "Photo of sealed box saved")
    return {"photo": name}


@router.post("/api/rider/apply")
async def rider_apply(name: str = Form(...), phone: str = Form(...), skill: str = Form("collector"),
                      vehicle: str = Form("Bike"), vehicle_no: str = Form(""), area: str = Form(""),
                      email: str = Form(""), website: str = Form(""),
                      dl: UploadFile | None = File(None), rc: UploadFile | None = File(None),
                      insurance: UploadFile | None = File(None), aadhaar: UploadFile | None = File(None),
                      cert: UploadFile | None = File(None)):
    """Public form: anyone can apply to join as a collector or logistics rider, with the licence and the vehicle's RC.
    Nobody becomes a rider by applying: Admin checks the documents and approves."""
    if website:   # a field people never see; forms filled by bots fill it
        return {"ok": True}
    phone = digits(phone)
    if len(phone) != 10 or phone[0] not in "6789" or not name.strip():
        raise HTTPException(400, "Enter your name and a 10-digit mobile number")
    email = (email or "").strip().lower()[:120]
    if email and ("@" not in email or "." not in email.rsplit("@", 1)[-1]):
        raise HTTPException(400, "Enter a valid email address or leave it empty")
    if (dl is None or not dl.filename) or (rc is None or not rc.filename):
        raise HTTPException(400, "Upload your driving licence and your vehicle's RC")
    if q("SELECT id FROM riders WHERE phone=?", (phone,), one=True) or \
            q("SELECT id FROM rider_apps WHERE phone=? AND status='pending'", (phone,), one=True):
        raise HTTPException(400, "An application or account with this number already exists")
    docs = {}
    for label, f in (("Driving licence", dl), ("Vehicle RC", rc), ("Vehicle insurance", insurance), ("Aadhaar", aadhaar),
                     ("Phlebotomy training certificate" if skill == "collector" else "Police verification", cert)):
        if f is not None and f.filename:
            docs[label] = await _save_upload(f, "kyc", phone)
    if not docs:
        raise HTTPException(400, "Upload at least your driving licence")
    x("INSERT INTO rider_apps(name,phone,skill,vehicle,vehicle_no,area,docs,status,created,email) VALUES(?,?,?,?,?,?,?,?,?,?)",
      (name.strip()[:60], phone, skill if skill in ("collector", "transport", "driver") else "collector",
       vehicle[:20], vehicle_no.strip().upper()[:20], area[:60], json.dumps(docs), "pending", now(), email))
    notify_role("admin", "New rider application", f"{name.strip()} · {skill} · {area} · {len(docs)} documents",
                "#/admin/riders", email=True)
    return {"ok": True}
