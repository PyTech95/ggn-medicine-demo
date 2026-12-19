"""Patient app: family, addresses, booking with slot capacity, coupons, payment, changes, rating, re-collection."""
import json
import secrets
from datetime import date as Date
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile

from . import config as C
from . import integrations as I
from .auth import auth, digits, need
from .common import code4, event, get_b, next_code, notify_patient, today_ist, token, upd
from .db import now, q, setting, x
from .dispatch import check_serviceable, dispatch, slot_availability
from .r_public import own_booking
from .views import booking_view

router = APIRouter()
LOCKED = ("COLLECTED", "TO_LAB", "DELIVERED", "REPORT_READY", "CANCELLED", "SAMPLE_REJECTED")
AT_DOOR = ("EN_ROUTE", "ARRIVED")      # cancelling now costs the visit charge


def patient(u=Depends(auth)):
    need(u, "patient")
    return u


@router.get("/api/patient/home")
def home(u=Depends(patient)):
    bks = q("SELECT * FROM bookings WHERE user_id=? ORDER BY created DESC LIMIT 60", (u["id"],))
    addrs = q("SELECT * FROM addresses WHERE user_id=? ORDER BY id", (u["id"],))
    for a in addrs:
        a["serviceable"] = check_serviceable(a["lat"], a["lng"])
    unread = q("SELECT COUNT(*) AS n FROM notifications WHERE user_id=? AND read=0", (u["id"],), one=True)["n"]
    from .health import ref_code, retests, wallet_balance
    me = q("SELECT * FROM users WHERE id=?", (u["id"],), one=True)
    return {"user": u, "members": q("SELECT * FROM members WHERE user_id=? ORDER BY id", (u["id"],)),
            "ref": {"code": ref_code(me), "reward": int(setting("referral_reward")),
                    "friend": int(setting("referral_welcome"))},
            "addresses": addrs, "bookings": [booking_view(b, "patient", light=True) for b in bks], "unread": unread,
            "wallet": wallet_balance(u["id"]), "wallet_max_pct": int(setting("wallet_max_pct")),
            "retests": retests(u["id"], within_days=14)[:3],
            "consults": q("SELECT * FROM consults WHERE user_id=? AND status IN ('requested','scheduled') "
                          "ORDER BY id DESC", (u["id"],))}


@router.post("/api/patient/members")
async def add_member(req: Request, u=Depends(patient)):
    b = await req.json()
    name = (b.get("name") or "").strip()[:60]
    if not name:
        raise HTTPException(400, "Name is required")
    age = b.get("age")
    if age not in (None, "") and not (0 < int(age) < 120):
        raise HTTPException(400, "Enter a valid age")
    if q("SELECT COUNT(*) AS n FROM members WHERE user_id=?", (u["id"],), one=True)["n"] >= 10:
        raise HTTPException(400, "You can save up to 10 family members")
    phone, email = _member_contact(b)
    mid = x("INSERT INTO members(user_id,name,relation,age,gender,phone,email,send_reports) VALUES(?,?,?,?,?,?,?,?)",
            (u["id"], name, b.get("relation") or "Family", int(age) if age else None, b.get("gender") or "", phone,
             email, 0 if b.get("send_reports") is False else 1))
    return q("SELECT * FROM members WHERE id=?", (mid,), one=True)


def _member_contact(b):
    from . import mailer
    phone = digits(b.get("phone") or "")
    if phone and (len(phone) != 10 or phone[0] not in "6789"):
        raise HTTPException(400, "Enter a valid 10-digit mobile number for the member, or leave it empty")
    email = (b.get("email") or "").strip().lower()[:120]
    if email and not mailer.valid(email):
        raise HTTPException(400, "Enter a valid email for the member, or leave it empty")
    return phone, email


@router.put("/api/patient/members/{mid}")
async def edit_member(mid: int, req: Request, u=Depends(patient)):
    m = q("SELECT * FROM members WHERE id=? AND user_id=?", (mid, u["id"]), one=True)
    if not m:
        raise HTTPException(404, "Member not found")
    b = await req.json()
    name = (b.get("name") or m["name"]).strip()[:60]
    age = b.get("age", m["age"])
    if age not in (None, "") and not (0 < int(age) < 120):
        raise HTTPException(400, "Enter a valid age")
    phone, email = _member_contact(b)
    x("UPDATE members SET name=?, age=?, gender=?, phone=?, email=?, send_reports=? WHERE id=?",
      (name, int(age) if age not in (None, "") else None, b.get("gender", m["gender"]) or "", phone, email,
       0 if b.get("send_reports") is False else 1, mid))
    return q("SELECT * FROM members WHERE id=?", (mid,), one=True)


@router.delete("/api/patient/members/{mid}")
def del_member(mid: int, u=Depends(patient)):
    m = q("SELECT * FROM members WHERE id=? AND user_id=?", (mid, u["id"]), one=True)
    if not m or m["relation"] == "Self":
        raise HTTPException(400, "This member cannot be removed")
    x("DELETE FROM members WHERE id=?", (mid,))
    return {"ok": True}


@router.post("/api/patient/addresses")
async def add_address(req: Request, u=Depends(patient)):
    b = await req.json()
    if not (b.get("house") or "").strip() or b.get("lat") in (None, "") or b.get("lng") in (None, ""):
        raise HTTPException(400, "House/flat number and map pin are required")
    sv = check_serviceable(float(b["lat"]), float(b["lng"]))
    aid = x("INSERT INTO addresses(user_id,label,house,floor,landmark,sector,lat,lng,zone_id) VALUES(?,?,?,?,?,?,?,?,?)",
            (u["id"], (b.get("label") or "Other")[:20], b["house"].strip()[:80], (b.get("floor") or "")[:40],
             (b.get("landmark") or "")[:80], sv["sector"], float(b["lat"]), float(b["lng"]), sv["zone_id"]))
    a = q("SELECT * FROM addresses WHERE id=?", (aid,), one=True)
    a["serviceable"] = sv
    return a


@router.delete("/api/patient/addresses/{aid}")
def del_address(aid: int, u=Depends(patient)):
    x("DELETE FROM addresses WHERE id=? AND user_id=?", (aid, u["id"]))
    return {"ok": True}


def coupon_discount(code, tests_total, user_id=None):
    code = (code or "").strip().upper()
    if not code:
        return None, 0
    c = q("SELECT * FROM coupons WHERE code=?", (code,), one=True)
    if not c or not c["active"]:
        raise HTTPException(400, "This coupon code is not valid")
    if c["valid_till"] and c["valid_till"] < today_ist().isoformat():
        raise HTTPException(400, "This coupon has expired")
    if c["usage_limit"] and c["used"] >= c["usage_limit"]:
        raise HTTPException(400, "This coupon has been fully used")
    if tests_total < (c["min_order"] or 0):
        raise HTTPException(400, f"Add tests worth ₹{c['min_order']:,} or more to use {code}")
    if code == "FIRST100" and user_id and q("SELECT id FROM bookings WHERE user_id=? AND status!='CANCELLED' "
                                             "AND type='home'", (user_id,), one=True):
        raise HTTPException(400, "FIRST100 is only for the first booking")
    d = c["value"] if c["kind"] == "flat" else tests_total * c["value"] / 100
    if c["max_discount"]:
        d = min(d, c["max_discount"])
    return code, int(round(min(d, tests_total)))


def fees_for(tests_total):
    return 0 if tests_total >= setting("free_above") else int(setting("collection_fee"))


@router.post("/api/coupons/check")
async def coupon_check(req: Request, u=Depends(patient)):
    b = await req.json()
    code, d = coupon_discount(b.get("code"), int(b.get("tests_total") or 0), u["id"])
    c = q("SELECT note FROM coupons WHERE code=?", (code,), one=True)
    return {"code": code, "discount": d, "note": c["note"] if c else ""}


@router.post("/api/bookings")
async def create_booking(req: Request, u=Depends(patient)):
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
        raise HTTPException(400, "Choose at least one test or package")
    tests = q(f"SELECT id,name,price,fasting,sla_min,is_package,tubes,no_wallet FROM tests WHERE lab_id=? AND active=1 AND id IN "
              f"({','.join('?' * len(ids))})", (int(b.get("lab_id") or 0), *ids))
    if len(tests) != len(set(ids)):
        raise HTTPException(400, "Some tests are not available at this lab")
    try:
        d = Date.fromisoformat(str(b.get("date")))
    except ValueError:
        raise HTTPException(400, "Choose a date")
    if d < today_ist() or (d - today_ist()).days > 7:
        raise HTTPException(400, "Choose a date within the next 7 days")
    av = {s["slot"]: s for s in slot_availability(d.isoformat(), sv["zone_id"])}
    s = av.get(b.get("slot"))
    if not s or s["full"] or s["past"]:
        raise HTTPException(400, "This slot is no longer available; please pick another")
    main = digits(b.get("contact_main") or u["phone"])
    alt = digits(b.get("contact_alt") or "")
    if len(main) != 10:
        raise HTTPException(400, "Enter a valid main contact number")
    if alt and (len(alt) != 10 or alt == main):
        raise HTTPException(400, "The alternate number must be a different 10-digit number")
    method = b.get("pay_method")
    if method not in ("online", "upi_qr", "cash"):
        raise HTTPException(400, "Choose a payment method")
    if (method == "online" and not I.online_pay_ok()) or (method == "upi_qr" and not I.upi_qr_ok()):
        raise HTTPException(400, "Paying in the app is not available yet. Choose Pay at sample collection.")
    tests_total = sum(t["price"] for t in tests)
    coupon, disc = coupon_discount(b.get("coupon"), tests_total, u["id"])
    fee = fees_for(tests_total)
    amount = max(0, tests_total + fee - disc)
    pay_now_off = min(amount, int(setting("pay_now_off") or 0)) if method in ("online", "upi_qr") else 0
    amount -= pay_now_off
    wallet_used = 0
    if b.get("use_wallet"):
        from .v5 import wallet_usable
        eligible = max(0, sum(t["price"] for t in tests if not t.get("no_wallet")) - disc)
        wallet_used = wallet_usable(u["id"], eligible, amount)
        amount -= wallet_used
    addr = ", ".join(p for p in [a["house"], a["floor"], a["landmark"]] if p)
    rec = dict(code=next_code(), type="home", vehicle="Bike", user_id=u["id"], member_id=m["id"], patient_name=m["name"],
               lab_id=int(b["lab_id"]), tests=json.dumps(tests), amount=amount, tests_total=tests_total,
               collection_fee=fee, discount=disc, coupon=coupon, addr=addr, sector=sv["sector"], zone_id=sv["zone_id"],
               lat=a["lat"], lng=a["lng"], contact_main=main, contact_alt=alt, slot_date=d.isoformat(), slot=b["slot"],
               status="PAYMENT_PENDING" if method != "cash" else "BOOKED", pay_method=method,
               pay_status={"online": "pending", "upi_qr": "pending", "cash": "cash_due"}[method],
               verify_code=code4(), handover_otp=code4(), track_token=token(), created=now(), updated=now(),
               notes=(b.get("notes") or "")[:300], wallet_used=wallet_used, pay_now_off=pay_now_off)
    bid = x(f"INSERT INTO bookings({','.join(rec.keys())}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))
    if coupon:
        x("UPDATE coupons SET used=used+1 WHERE code=?", (coupon,))
    if wallet_used:
        from .health import wallet_add
        wallet_add(u["id"], -wallet_used, "used", f"Used on {rec['code']}", rec["code"])
        event(bid, "patient", f"₹{wallet_used:,} paid from the Swansetu wallet")
    event(bid, "patient", f"Booking placed for {m['name']} at {sv['sector']} (zone {sv['zone_id']}, "
                          f"{sv['territory'] or 'territory'}), {d.isoformat()} {b['slot']}")
    if pay_now_off:
        event(bid, "patient", f"₹{pay_now_off} off for paying now")
    from .common import notify_role
    notify_role("lab", "New home collection booked", f"{rec['code']}: {m['name']}, {', '.join(t['name'] for t in tests)}"
                                                     f" · {d.isoformat()} {b['slot']}", "#/lab", lab_id=int(b["lab_id"]))
    out = {}
    if method == "cash":
        event(bid, "system", "Payment: cash on collection")
        notify_patient(get_b(bid), "confirmed")
        dispatch({"id": bid})
    elif method == "online" and I.payments_live():
        order = I.rp_create_order(amount, rec["code"])
        upd(bid, rp_order=order)
        out = {"rp_order": order, "rp_key": C.RAZORPAY_KEY_ID}
    v = booking_view(get_b(bid))
    v.update(out)
    if method == "upi_qr":
        v["upi_link"] = I.upi_link(amount, rec["code"])
    return v


@router.post("/api/bookings/{bid}/prescription")
async def upload_prescription(bid: int, file: UploadFile = File(...), u=Depends(auth)):
    b = own_booking(u, bid)
    if u["role"] != "patient":
        raise HTTPException(403, "Only the patient can add a prescription")
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(400, "File is too large (max 8 MB)")
    ext = (Path(file.filename or "x.jpg").suffix or ".jpg").lower()[:5]
    if ext not in (".jpg", ".jpeg", ".png", ".pdf", ".webp", ".heic"):
        raise HTTPException(400, "Upload a photo or PDF")
    name = f"rx_{bid}_{secrets.token_hex(8)}{ext}"
    (C.UPLOADS / name).write_bytes(data)
    upd(bid, prescription=name)
    event(bid, "patient", "Prescription added")
    return {"ok": True}


@router.post("/api/bookings/{bid}/pay")
async def pay(bid: int, req: Request, u=Depends(auth)):
    b = own_booking(u, bid)
    body = await req.json()
    if b["pay_status"] != "pending":
        raise HTTPException(400, "Payment already recorded")
    if b["pay_method"] == "online":
        if I.payments_live():
            if body.get("retry"):
                order = I.rp_create_order(b["amount"], b["code"])
                upd(bid, rp_order=order)
                return {"rp_order": order, "rp_key": C.RAZORPAY_KEY_ID, "amount": b["amount"], "code": b["code"]}
            oid, pid, sig = body.get("razorpay_order_id"), body.get("razorpay_payment_id"), body.get("razorpay_signature")
            if oid != b["rp_order"] or not I.rp_verify_signature(oid, pid, sig):
                event(bid, "system", "Payment could not be verified")
                raise HTTPException(400, "Payment could not be verified. If money was deducted it will be refunded.")
            upd(bid, pay_status="paid", rp_payment=pid, status="BOOKED")
            event(bid, "system", f"Paid online ₹{b['amount']:,} · Razorpay {pid}; signature verified")
        else:
            if not C.DEMO_MODE:
                raise HTTPException(400, "Paying in the app is not available yet. Choose Pay at sample collection.")
            if body.get("result") != "success":
                event(bid, "patient", "Online payment failed or cancelled (demo)")
                return booking_view(b)
            upd(bid, pay_status="paid", status="BOOKED")
            event(bid, "system", f"Paid online ₹{b['amount']:,} (demo gateway); payment verified")
        notify_patient(get_b(bid), "payment_ok")
    else:
        if not I.upi_qr_ok():
            raise HTTPException(400, "UPI QR payment is not available yet. Choose Pay at sample collection.")
        utr = "".join(ch for ch in str(body.get("utr", "")) if ch.isalnum())
        if len(utr) < 10:
            raise HTTPException(400, "Enter the 12-digit UTR from your UPI app")
        if q("SELECT id FROM bookings WHERE utr=? AND id!=?", (utr, bid), one=True):
            raise HTTPException(400, "This UTR is already used on another booking")
        upd(bid, pay_status="verifying", utr=utr, status="BOOKED")
        event(bid, "patient", f"UPI paid by QR; UTR {utr} entered — awaiting Admin bank match")
    notify_patient(get_b(bid), "confirmed")
    dispatch({"id": bid})
    return booking_view(get_b(bid))


@router.post("/api/bookings/{bid}/pay-at-collection")
def pay_at_collection(bid: int, u=Depends(patient)):
    """Online payment did not go through: switch to paying the collector (the pay-now discount goes away)."""
    b = own_booking(u, bid)
    if b["status"] != "PAYMENT_PENDING":
        raise HTTPException(400, "This booking is not waiting for payment")
    upd(bid, pay_method="cash", pay_status="cash_due", status="BOOKED", amount=b["amount"] + (b.get("pay_now_off") or 0),
        pay_now_off=0)
    event(bid, "patient", "Will pay the collector at the visit" +
          (f" (the ₹{b['pay_now_off']} pay-now discount no longer applies)" if b.get("pay_now_off") else ""))
    notify_patient(get_b(bid), "confirmed")
    dispatch({"id": bid})
    return booking_view(get_b(bid))


@router.post("/api/bookings/{bid}/cancel")
async def cancel(bid: int, req: Request, u=Depends(auth)):
    b = own_booking(u, bid)
    if u["role"] not in ("patient", "admin"):
        raise HTTPException(403, "Not allowed")
    if b["type"] != "home" or b["status"] in LOCKED:
        raise HTTPException(400, "This booking can no longer be cancelled")
    try:
        reason = ((await req.json()).get("reason") or "")[:120]
    except Exception:
        reason = ""
    paid = b["pay_status"] in ("paid", "verifying")
    fee = int(setting("door_cancel_fee") or 0) if b["status"] in AT_DOOR and u["role"] == "patient" else 0
    refund = max(0, b["amount"] - fee) if paid else 0
    upd(bid, status="CANCELLED", offer_rider_id=None, cancel_reason=reason, cancel_fee=fee,
        refund_status="pending" if refund else "", refund_amount=refund,
        cash_amount=fee if fee and not paid else b.get("cash_amount") or 0)
    event(bid, u["role"], "Booking cancelled" + (f" ({reason})" if reason else "") +
          (f" after the collector set out: visit charge ₹{fee}" + (" kept from the payment" if paid else
                                                                    " to be paid to the collector") if fee else "") +
          (" — refund waiting for Admin approval" if refund else ""))
    if b["coupon"]:
        x("UPDATE coupons SET used=MAX(0,used-1) WHERE code=?", (b["coupon"],))
    if b.get("wallet_used"):
        from .health import wallet_add
        wallet_add(b["user_id"], b["wallet_used"], "refund", f"Returned from cancelled {b['code']}", b["code"])
        event(bid, "system", f"₹{b['wallet_used']:,} returned to the wallet")
    if b["rider_id"]:
        from .common import notify_rider
        notify_rider(b["rider_id"], "Job cancelled", f"{b['code']} was cancelled by the patient" +
                     (f". Collect the visit charge of ₹{fee} in cash or UPI." if fee and not paid else ""))
    notify_patient(get_b(bid), "cancelled")
    return booking_view(get_b(bid))


@router.post("/api/bookings/{bid}/reschedule")
async def reschedule(bid: int, req: Request, u=Depends(auth)):
    b = own_booking(u, bid)
    body = await req.json()
    if b["type"] != "home" or b["status"] in LOCKED:
        raise HTTPException(400, "This booking can no longer be rescheduled")
    av = {s["slot"]: s for s in slot_availability(body.get("date"), b["zone_id"])}
    s = av.get(body.get("slot"))
    if not s or s["full"] or s["past"]:
        raise HTTPException(400, "This slot is not available")
    upd(bid, slot_date=body["date"], slot=body["slot"])
    event(bid, u["role"], f"Rescheduled to {body['date']} {body['slot']}")
    if b["rider_id"]:
        from .common import notify_rider
        notify_rider(b["rider_id"], "Visit rescheduled", f"{b['code']} moved to {body['date']} {body['slot']}")
    return booking_view(get_b(bid))


@router.post("/api/bookings/{bid}/recollect")
async def recollect_slot(bid: int, req: Request, u=Depends(patient)):
    """The patient picks a time for a free re-collection after the lab rejected a sample."""
    b = own_booking(u, bid)
    if b["status"] != "RECOLLECT_PENDING":
        raise HTTPException(400, "Nothing to schedule")
    body = await req.json()
    av = {s["slot"]: s for s in slot_availability(body.get("date"), b["zone_id"])}
    s = av.get(body.get("slot"))
    if not s or s["full"] or s["past"]:
        raise HTTPException(400, "This slot is not available")
    upd(bid, slot_date=body["date"], slot=body["slot"], status="BOOKED", verify_code=code4(), handover_otp=code4())
    event(bid, "patient", f"Re-collection scheduled for {body['date']} {body['slot']} (free)")
    dispatch({"id": bid})
    return booking_view(get_b(bid))


@router.post("/api/bookings/{bid}/confirm-availability")
def confirm_availability(bid: int, u=Depends(auth)):
    b = own_booking(u, bid)
    if b["status"] not in ("ASSIGNED", "CONFIRMING", "UNREACHABLE"):
        raise HTTPException(400, "Nothing to confirm right now")
    upd(bid, status="CONFIRMED")
    event(bid, "patient", "Patient confirmed availability in the app")
    return booking_view(get_b(bid))


@router.post("/api/bookings/{bid}/rate")
async def rate(bid: int, req: Request, u=Depends(patient)):
    b = own_booking(u, bid)
    body = await req.json()
    stars = int(body.get("stars", 0))
    if not 1 <= stars <= 5:
        raise HTTPException(400, "Choose 1 to 5 stars")
    if b["status"] not in ("DELIVERED", "REPORT_READY"):
        raise HTTPException(400, "You can rate after the sample is collected")
    lab_stars = int(body.get("lab_stars") or 0)
    if lab_stars and not 1 <= lab_stars <= 5:
        raise HTTPException(400, "Choose 1 to 5 stars for the lab")
    upd(bid, rating=stars, feedback=(body.get("feedback") or "")[:300], lab_rating=lab_stars or b.get("lab_rating"))
    event(bid, "patient", f"Patient rated the collector {stars}/5" + (f" and the lab {lab_stars}/5" if lab_stars else ""))
    if b["rider_id"]:
        r = q("SELECT AVG(rating) AS a FROM bookings WHERE rider_id=? AND rating IS NOT NULL", (b["rider_id"],), one=True)
        x("UPDATE riders SET rating=? WHERE id=?", (round(r["a"] or 4.7, 1), b["rider_id"]))
    if stars <= 2:
        x("INSERT INTO alerts(ts,kind,text,booking_id,rider_id) VALUES(?,?,?,?,?)",
          (now(), "rating", f"Low rating {stars}/5 on {b['code']}", bid, b["rider_id"]))
    return booking_view(get_b(bid))
