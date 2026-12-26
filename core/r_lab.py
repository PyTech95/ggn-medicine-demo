"""Lab panel: only this lab's samples, receipt with box QR + OTP + count, reports, sample rejection with free
re-collection, clinic pickups, tests and packages, monthly settlement."""
import json
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile

from . import config as C
from . import geo
from .auth import auth, need
from .common import (code4, event, flags, get_b, log_temp, next_code, notify, notify_patient, notify_role, num,
                     today_ist, token, upd)
from .db import now, q, x
from .dispatch import dispatch, finish_job
from .finance import lab_statement, recent_months
from .r_public import own_booking
from .views import booking_view

router = APIRouter()
REJECT_REASONS = ["Sample clotted", "Haemolysed sample", "Insufficient quantity", "Wrong tube used", "Tube leaked",
                  "Label missing or unclear"]


def lab_serves(lab, c):
    """May this lab collect from this clinic? The same rule the clinic's own screen uses for which labs it can send
    to: a chain's clinic belongs to that chain's labs, a clinic a lab added belongs to that lab, and an independent
    clinic may use any lab. A lab never sees another lab's clinics."""
    if c.get("chain"):
        return (lab.get("chain") or "").lower() == c["chain"].lower()
    if c.get("added_by_lab"):
        return c["added_by_lab"] == lab["id"]
    return True


def lab_clinic_points(lab):
    return [{k: c.get(k) for k in ("id", "name", "sector", "lat", "lng")}
            for c in q("SELECT * FROM clinics WHERE active=1 ORDER BY name") if lab_serves(lab, c)]


def lab_of(u=Depends(auth)):
    need(u, "lab")
    lab = q("SELECT * FROM labs WHERE id=?", (u["lab_id"],), one=True)
    if not lab or not lab["active"]:
        raise HTTPException(403, "This lab is not active")
    return u, lab


@router.get("/api/lab/home")
def lab_home(ul=Depends(lab_of), month: str = ""):
    u, lab = ul
    bks = q("SELECT * FROM bookings WHERE lab_id=? AND type IN ('home','transport') AND (created>=? OR status NOT IN "
            "('REPORT_READY','CANCELLED','DELIVERED')) ORDER BY created DESC LIMIT 150", (lab["id"], now() - 3 * 86400))
    months = recent_months(4)
    month = month if month in months else months[0]
    return {"lab": lab, "user": u, "bookings": [booking_view(b, "lab", light=True) for b in bks],
            "tests": q("SELECT * FROM tests WHERE lab_id=? ORDER BY is_package DESC, name", (lab["id"],)),
            "clinics": lab_clinic_points(lab), "statement": lab_statement(lab["id"], month),
            "months": months, "reject_reasons": REJECT_REASONS}


@router.post("/api/lab/tests")
async def lab_test_upsert(req: Request, ul=Depends(lab_of)):
    u, lab = ul
    b = await req.json()
    if b.get("id"):
        t = q("SELECT * FROM tests WHERE id=? AND lab_id=?", (b["id"], lab["id"]), one=True)
        if not t:
            raise HTTPException(404, "Test not found")
        price = num(b.get("price", t["price"]))
        if price <= 0:
            raise HTTPException(400, "Enter a price above zero")
        x("UPDATE tests SET price=?, fasting=?, active=?, sla_min=? WHERE id=?",
          (price, int(bool(b.get("fasting", t["fasting"]))), int(bool(b.get("active", 1))),
           max(30, num(b.get("sla_min"), t["sla_min"]) or t["sla_min"]), t["id"]))
    else:
        name = (b.get("name") or "").strip()[:80]
        price = num(b.get("price"))
        if not name or price <= 0:
            raise HTTPException(400, "Enter a name and price")
        pkg = 1 if b.get("is_package") else 0
        x("INSERT INTO tests(lab_id,name,price,fasting,sla_min,category,is_package,includes,mrp,tubes) "
          "VALUES(?,?,?,?,?,?,?,?,?,?)", (lab["id"], name, price, int(bool(b.get("fasting"))),
                                           360 if pkg else 240, "Package" if pkg else (b.get("category") or "Test"),
                                           pkg, (b.get("includes") or "")[:300], num(b.get("mrp")),
                                           3 if pkg else 1))
    return {"ok": True}


@router.post("/api/lab/receive")
async def lab_receive(req: Request, ul=Depends(lab_of)):
    u, lab = ul
    body = await req.json()
    box = str(body.get("box_id", "")).strip().upper()
    if not box:
        raise HTTPException(400, "Scan the box QR or type the box ID printed on it")
    b = q("SELECT * FROM bookings WHERE box_id=? AND status='TO_LAB'", (box,), one=True) or \
        q("SELECT * FROM bookings WHERE box_id=? ORDER BY id DESC", (box,), one=True)
    if not b:
        raise HTTPException(400, f"No shipment found with box {box}. Check the ID on the box.")
    if b["lab_id"] != lab["id"]:
        raise HTTPException(403, f"{box} is addressed to another lab. Do not accept it.")
    if b["status"] != "TO_LAB":
        raise HTTPException(400, f"{box} is not on its way to the lab (status: {b['status']})")
    if str(body.get("otp", "")).strip() != b["handover_otp"]:
        raise HTTPException(400, "Handover OTP does not match. Ask the rider for the OTP in their app.")
    tubes = num(body.get("tubes"))
    if tubes < 1:
        raise HTTPException(400, "Count the tubes or boxes received")
    # The OTP is the proof that the rider is at the counter with the box. If the rider's phone last reported a place
    # away from the lab (weak GPS indoors, location switched off), the receipt still goes through: a sample must
    # never be refused at the lab door because of a map reading. It is written in the log and Admin is told.
    far = ""
    r = q("SELECT * FROM riders WHERE id=?", (b["rider_id"],), one=True)
    if r and not flags(b).get("at_lab"):
        d = geo.hav(r["lat"], r["lng"], lab["lat"], lab["lng"])
        if d > 0.3:
            far = f"; the rider’s phone showed {d:.1f} km from the lab"
            x("INSERT INTO alerts(ts,kind,text,booking_id,rider_id) VALUES(?,?,?,?,?)",
              (now(), "geo", f"{b['code']}: {lab['name']} received box {box} with the OTP while {r['name']}’s phone "
                             f"showed {d:.1f} km from the lab. Check the rider’s location sharing.", b["id"], r["id"]))
    if body.get("temp_c") not in (None, "") and b["type"] == "home":
        log_temp(b, "lab", body.get("temp_c"), "lab")
    mismatch = tubes != b["tubes"]
    t = now()
    on_time = b["sla_deadline"] is None or t <= b["sla_deadline"]
    upd(b["id"], status="DELIVERED", lab_tubes=tubes, delivered_at=t)
    unit = "tubes" if b["type"] == "home" else "boxes"
    event(b["id"], "lab", f"Received at {lab['name']} with OTP; count {'MISMATCH' if mismatch else 'matched'} "
                          f"(rider {b['tubes']}, lab {tubes} {unit}); {'on time' if on_time else 'after deadline'}{far}")
    if mismatch:
        x("INSERT INTO alerts(ts,kind,text,booking_id,rider_id) VALUES(?,?,?,?,?)",
          (t, "mismatch", f"Count mismatch on {box} ({b['code']}): rider {b['tubes']}, lab {tubes}", b["id"],
           b["rider_id"]))
    finish_job(get_b(b["id"]), b["rider_id"])
    notify_patient(get_b(b["id"]), "delivered")
    return {"ok": True, "mismatch": mismatch, "code": b["code"], "on_time": on_time}


@router.post("/api/lab/bookings/{bid}/report")
async def lab_report(bid: int, file: UploadFile | None = File(None), sample: str = Form("0"), ul=Depends(lab_of)):
    u, lab = ul
    b = own_booking(u, bid)
    if b["status"] not in ("DELIVERED", "REPORT_READY") or b["type"] != "home":
        raise HTTPException(400, "A report can be uploaded after the sample is received")
    if file is not None and file.filename:
        data = await file.read()
        if len(data) > 15 * 1024 * 1024:
            raise HTTPException(400, "File is too large (max 15 MB)")
        ext = (Path(file.filename).suffix or ".pdf").lower()[:5]
        if ext not in (".pdf", ".jpg", ".jpeg", ".png"):
            raise HTTPException(400, "Upload a PDF or an image")
        name = f"report_{bid}_{secrets.token_hex(8)}{ext}"
        (C.UPLOADS / name).write_bytes(data)
    elif sample == "1" and C.DEMO_MODE:      # the made-up sample report exists only in the demo
        name = "sample"
    else:
        raise HTTPException(400, "Choose the signed report file (PDF or image)")
    upd(bid, status="REPORT_READY", report=name, report_at=now(), report_token=b["report_token"] or token())
    event(bid, "lab", "Report uploaded; patient notified")
    notify_patient(get_b(bid), "report")
    return {"ok": True}


@router.post("/api/lab/bookings/{bid}/reject")
async def lab_reject(bid: int, req: Request, ul=Depends(lab_of)):
    """The sample cannot be tested: close it and open a free re-collection for the patient."""
    u, lab = ul
    b = own_booking(u, bid)
    if b["type"] != "home" or b["status"] != "DELIVERED":
        raise HTTPException(400, "Only received samples without a report can be rejected")
    reason = ((await req.json()).get("reason") or "").strip()[:80]
    if not reason:
        raise HTTPException(400, "Choose a reason")
    upd(bid, status="SAMPLE_REJECTED", recollect_reason=reason)
    event(bid, "lab", f"Lab marked the sample unusable: {reason}. Free re-collection created")
    rec = {k: b[k] for k in ("type", "vehicle", "user_id", "member_id", "patient_name", "lab_id", "tests", "addr",
                             "sector", "zone_id", "lat", "lng", "contact_main", "contact_alt")}
    rec.update(code=next_code(), amount=0, tests_total=0, collection_fee=0, status="RECOLLECT_PENDING",
               pay_method="free", pay_status="free", parent_id=bid, recollect_reason=reason, verify_code=code4(),
               handover_otp=code4(), track_token=token(), created=now(), updated=now())
    nid = x(f"INSERT INTO bookings({','.join(rec.keys())}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))
    event(nid, "system", f"Free re-collection for {b['code']} ({reason}); waiting for the patient to choose a time")
    notify_patient(get_b(nid), "recollect")
    notify_role("admin", "Sample rejected by lab", f"{b['code']} · {reason} · re-collection {rec['code']} created",
                "#/admin/bookings", email=True)
    return {"ok": True, "recollection": rec["code"]}


@router.post("/api/lab/pickup")
async def lab_pickup(req: Request, ul=Depends(lab_of)):
    u, lab = ul
    body = await req.json()
    c = q("SELECT * FROM clinics WHERE id=? AND active=1", (num(body.get("clinic_id")),), one=True)
    if not c or not lab_serves(lab, c):
        raise HTTPException(400, "Choose a pickup point")
    boxes = num(body.get("boxes"), 1, 1, 40)
    vehicle = "Van" if body.get("vehicle") == "Van" else "Bike"
    deadline = num(body.get("deadline_min"), 120, 30, 600)
    z = q("SELECT id FROM zones WHERE q=? AND r=?", geo.point_to_hex(c["lat"], c["lng"]), one=True)
    rec = dict(code=next_code(), type="transport", vehicle=vehicle, patient_name=f"{c['name']} ({boxes} boxes)",
               lab_id=lab["id"], tests="[]", amount=0, addr=f"{c['name']}, {c['sector']}", sector=c["sector"],
               zone_id=z["id"] if z else None, lat=c["lat"], lng=c["lng"], pickup_name=c["name"], boxes=boxes,
               slot_date=today_ist().isoformat(), slot="ASAP", status="BOOKED", pay_method="lab_billing",
               pay_status="billed", handover_otp=code4(), created=now(), updated=now(), track_token=token(),
               sla_deadline=now() + deadline * 60, notes=(body.get("notes") or "")[:200])
    bid = x(f"INSERT INTO bookings({','.join(rec.keys())}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))
    event(bid, "lab", f"Pickup requested by {lab['name']}: {boxes} boxes at {c['name']} ({vehicle}); "
                      f"deliver within {deadline} min")
    dispatch({"id": bid})
    return booking_view(get_b(bid), "lab")


@router.get("/api/lab/statement")
def lab_stmt(month: str, ul=Depends(lab_of)):
    u, lab = ul
    return lab_statement(lab["id"], month)
