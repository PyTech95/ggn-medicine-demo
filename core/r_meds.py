"""Patient medicine orders through partner pharmacies.

1. The patient uploads a prescription (or writes what they need) and picks a delivery address.
2. The nearest partner pharmacy (a distributor marked "retail") checks it and sends a priced quote, or declines.
3. The patient approves and pays online or chooses cash on delivery.
4. A delivery job is created for the rider network; the patient gets an OTP and a live tracking link.
5. The rider picks up at the pharmacy and delivers with the OTP; the order closes as delivered.
"""
import json
import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile

from . import config as C
from . import geo
from . import integrations as I
from . import mailer
from .auth import auth, need
from .common import (code4, event, file_url, get_b, next_code, notify, notify_role, rupee, today_ist, token,
                     track_url, user_email)
from .db import audit, jl, now, q, setting, update, x
from .dispatch import check_serviceable, dispatch

router = APIRouter()
OPEN = ("RX_REVIEW", "QUOTED")
LABEL = {"RX_REVIEW": "Pharmacist checking", "QUOTED": "Quote ready", "CONFIRMED": "Packing", "REJECTED": "Declined",
         "CANCELLED": "Cancelled", "OUT_FOR_DELIVERY": "Out for delivery", "DELIVERED": "Delivered",
         "FAILED": "Delivery attempt failed", "RETURNED": "Returned to pharmacy", "EXPIRED": "No reply from the shop"}


def _next_code():
    r = q("SELECT MAX(id) AS n FROM med_orders", one=True)
    return f"RX-{50001 + (r['n'] or 0)}"


def view(mo, role="patient"):
    mo = dict(mo)
    mo["items"] = jl(mo.get("items"))
    mo["rx_urls"] = [file_url(n) for n in jl(mo.get("rx")) if n and n != "sample-rx"]
    mo["rx_sample"] = "sample-rx" in jl(mo.get("rx"))
    mo["label"] = LABEL.get(mo["status"], mo["status"])
    d = q("SELECT * FROM distributors WHERE id=?", (mo.get("dist_id"),), one=True)
    if d:
        from .v5 import hours_text, med_fee, shop_rating
        if mo["status"] in ("RX_REVIEW", "QUOTED") and mo.get("lat"):
            mo["fee_est"] = med_fee(d, mo["lat"], mo["lng"])
        rating, n = shop_rating(d["id"])
        d = {"id": d["id"], "name": d["name"], "sector": d["sector"], "phone": d["phone"],
             "drug_licence": d["drug_licence"], "discount_pct": d.get("discount_pct") or 0, "rating": rating,
             "ratings": n, "hours": hours_text(d)}
    mo["pharmacy"] = d
    if mo.get("booking_id"):
        b = get_b(mo["booking_id"])
        if b:
            mo["track_url"] = track_url(b)
            mo["delivery"] = {"code": b["code"], "status": b["status"], "pod_name": b["pod_name"],
                              "delivered_at": b["delivered_at"], "fail_reason": b["fail_reason"]}
            rider = q("SELECT name, vehicle, vehicle_no FROM riders WHERE id=?", (b["rider_id"],), one=True) \
                if b["rider_id"] else None
            mo["rider"] = rider
            if b["status"] not in ("DELIVERED", "RETURNED", "CANCELLED", "FAILED"):
                mo["otp"] = b["pod_otp"]
            mo["at_shop"] = b["status"] in ("ASSIGNED", "EN_ROUTE", "ARRIVED") and bool(b["rider_id"])
            mo["finding_rider"] = b["status"] in ("BOOKED", "OFFERED")
    if role != "patient":
        mo.pop("rp_order", None)
    mo["saved"] = int(round(sum((i["orig"]["price"] - i["price"]) * i["qty"] for i in mo["items"] if i.get("orig"))))
    mo["can_save"] = int(round(sum((i["price"] - i["alt"]["price"]) * i["qty"] for i in mo["items"]
                                   if i.get("alt") and not i.get("orig"))))
    return mo


def _nearest_pharmacy(lat, lng):
    from .v5 import open_shops
    ph = open_shops()
    if not ph:
        return None
    return min(ph, key=lambda d: geo.hav(lat, lng, d["lat"], d["lng"]))


def _own(u, oid):
    mo = q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True)
    if not mo or mo["user_id"] != u["id"]:
        raise HTTPException(404, "Order not found")
    return mo


def _save_rx(data, ext):
    name = f"mrx_{secrets.token_hex(10)}{ext}"
    (C.UPLOADS / name).write_bytes(data)
    return name


# ------------------------------------------------------------------ patient
@router.get("/api/patient/meds")
def my_orders(u=Depends(auth)):
    need(u, "patient")
    rows = q("SELECT * FROM med_orders WHERE user_id=? ORDER BY id DESC LIMIT 40", (u["id"],))
    return {"orders": [view(r) for r in rows],
            "pharmacies": q("SELECT id, name, sector FROM distributors WHERE retail=1 AND active=1"),
            "fee": setting("med_fee_min"), "free_above": setting("med_free_above"),
            "max_shops": int(setting("med_max_shops") or 1), "reply_min": int(setting("med_reply_min") or 20),
            "fee_base": setting("med_fee_base"), "fee_per_km": setting("med_fee_per_km")}


@router.get("/api/patient/meds/{oid}")
def my_order(oid: int, u=Depends(auth)):
    need(u, "patient")
    return view(_own(u, oid))


@router.post("/api/patient/meds")
async def new_order(request: str = Form(""), member_id: int = Form(0), address_id: int = Form(0),
                    dist_id: int = Form(0), dist_ids: str = Form(""), auto_next: int = Form(0),
                    files: list[UploadFile] = File(default=[]), u=Depends(auth)):
    need(u, "patient")
    request = request.strip()[:600]
    files = [f for f in files if f and f.filename]
    if not files and len(request) < 4:
        raise HTTPException(400, "Upload the prescription or write the medicines you need")
    if len(files) > 4:
        raise HTTPException(400, "Upload at most 4 files")
    m = q("SELECT * FROM members WHERE id=? AND user_id=?", (member_id, u["id"]), one=True) or \
        q("SELECT * FROM members WHERE user_id=? AND relation='Self'", (u["id"],), one=True)
    a = q("SELECT * FROM addresses WHERE id=? AND user_id=?", (address_id, u["id"]), one=True)
    if not a:
        raise HTTPException(400, "Choose a delivery address")
    sv = check_serviceable(a["lat"], a["lng"])
    if not sv["ok"]:
        raise HTTPException(400, sv["message"])
    from .v5 import open_shops
    wanted = [int(i) for i in (dist_ids or "").split(",") if i.strip().isdigit()] or ([dist_id] if dist_id else [])
    wanted = list(dict.fromkeys(wanted))[:int(setting("med_max_shops") or 1)]
    if wanted:
        openmap = {d["id"]: d for d in open_shops()}
        shops = [openmap[i] for i in wanted if i in openmap]
        if not shops:
            raise HTTPException(400, "These shops are not taking orders right now. Please choose another.")
    else:
        ph = _nearest_pharmacy(a["lat"], a["lng"])
        shops = [ph] if ph else []
    if not shops:
        raise HTTPException(400, "No partner pharmacy is taking orders right now. Please try again later.")
    ph = shops[0]
    names = []
    for f in files:
        data = await f.read()
        if len(data) > 8 * 1024 * 1024:
            raise HTTPException(400, "Each file must be under 8 MB")
        ext = (Path(f.filename or "x.jpg").suffix or ".jpg").lower()[:5]
        if ext not in (".jpg", ".jpeg", ".png", ".pdf", ".webp", ".heic"):
            raise HTTPException(400, "Upload photos or PDFs of the prescription")
        names.append(_save_rx(data, ext))
    addr = ", ".join(p for p in (a["house"], a["floor"], a["landmark"], a["sector"]) if p)
    gid = None
    expires = now() + (setting("med_reply_min") or 20) * 60
    for shop in shops:
        oid = x("INSERT INTO med_orders(code,user_id,member_id,patient_name,address_id,addr,sector,lat,lng,zone_id,"
                "phone,dist_id,rx,request,status,created,updated,group_id,auto_next,expires_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (_next_code(), u["id"], m["id"] if m else None, m["name"] if m else u["name"], a["id"], addr,
                 a["sector"], a["lat"], a["lng"], sv.get("zone_id"), u["phone"], shop["id"], json.dumps(names), request,
                 "RX_REVIEW", now(), now(), gid, int(bool(auto_next)), expires))
        gid = gid or oid
        x("UPDATE med_orders SET group_id=? WHERE id=?", (gid, oid))
        mo_ = q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True)
        notify_role("distributor", "New medicine order", f"{mo_['code']} · {mo_['patient_name']} · {mo_['sector']}: "
                                                         f"check the prescription and send a quote"
                                                         + (f" (also asked {len(shops) - 1} other shop(s))"
                                                            if len(shops) > 1 else ""), "#/dist/meds",
                    dist_id=shop["id"], email=True)
    mo = q("SELECT * FROM med_orders WHERE id=?", (gid,), one=True)
    if len(shops) > 1:
        ph = {"name": f"{len(shops)} shops"}
    to = user_email(u["id"])
    if to:
        mailer.send(to, f"Medicine order received · {mo['code']}", "We have your medicine order",
                    mailer.para(f"{mailer.esc(ph['name'])} {'are' if len(shops) > 1 else 'is'} checking your "
                                f"prescription and will send a priced quote shortly. Nothing is charged until you "
                                f"approve one.")
                    + mailer.rows([("Order", mo["code"]), ("For", mailer.esc(mo["patient_name"])),
                                   ("Deliver to", mailer.esc(addr))])
                    + mailer.button("Open order", mailer.app_link("#/p/meds")), "med_order")
    return view(mo)


@router.post("/api/patient/meds/{oid}/cancel")
def cancel_order(oid: int, u=Depends(auth)):
    need(u, "patient")
    mo = _own(u, oid)
    if mo["status"] not in OPEN:
        raise HTTPException(400, "This order can no longer be cancelled here. Please contact support.")
    update("med_orders", oid, status="CANCELLED", updated=now())
    if mo.get("wallet_used"):
        from .health import wallet_add
        wallet_add(u["id"], mo["wallet_used"], "refund", f"Returned from cancelled {mo['code']}", mo["code"])
    if mo.get("sub_active"):
        update("med_orders", oid, sub_active=0, sub_next="")
    notify_role("distributor", "Medicine order cancelled", f"{mo['code']} was cancelled by the patient", "#/dist/meds",
                dist_id=mo["dist_id"])
    return view(q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True))


@router.post("/api/patient/meds/{oid}/approve")
async def approve(oid: int, req: Request, u=Depends(auth)):
    """Approve the quote. Cash on delivery confirms at once; online payment confirms after the gateway (simulated
    in the demo)."""
    need(u, "patient")
    mo = _own(u, oid)
    b = await req.json()
    if mo["status"] != "QUOTED":
        raise HTTPException(400, "There is no quote waiting for approval")
    method = b.get("pay_method")
    if b.get("use_wallet") and not mo.get("wallet_used") and setting("wallet_on_meds"):
        from .health import wallet_add
        from .v5 import excluded_med, wallet_usable
        items = jl(mo["items"])
        eligible = int(sum(i["qty"] * i["price"] for i in items if not excluded_med(i["name"])) - (mo["discount"] or 0))
        w = wallet_usable(u["id"], eligible, mo["total"])
        if w:
            wallet_add(u["id"], -w, "used", f"Used on {mo['code']}", mo["code"])
            update("med_orders", oid, wallet_used=w, total=mo["total"] - w)
            mo = _own(u, oid)
    if method == "cod":
        update("med_orders", oid, pay_method="cod", pay_status="cod", approved_at=now(), updated=now())
        return _confirm(q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True))
    if method != "online":
        raise HTTPException(400, "Choose online payment or cash on delivery")
    if I.payments_live():
        if not b.get("razorpay_payment_id"):
            order = I.rp_create_order(mo["total"], mo["code"])
            update("med_orders", oid, rp_order=order, pay_method="online", pay_status="pending", updated=now())
            return {"rp_order": order, "rp_key": C.RAZORPAY_KEY_ID, "amount": mo["total"], "code": mo["code"]}
        oid_, pid, sig = b.get("razorpay_order_id"), b.get("razorpay_payment_id"), b.get("razorpay_signature")
        if oid_ != mo["rp_order"] or not I.rp_verify_signature(oid_, pid, sig):
            raise HTTPException(400, "Payment could not be verified. If money was deducted it will be refunded.")
        update("med_orders", oid, pay_status="paid", rp_payment=pid, approved_at=now(), updated=now())
    else:
        if not C.DEMO_MODE:
            raise HTTPException(400, "Paying in the app is not available yet. Choose cash on delivery.")
        if b.get("result") != "success":
            raise HTTPException(400, "Payment was not completed")
        update("med_orders", oid, pay_method="online", pay_status="paid", approved_at=now(), updated=now())
    return _confirm(q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True))


def _confirm(mo):
    """Create the delivery job from the pharmacy to the patient and tell everyone."""
    d = q("SELECT * FROM distributors WHERE id=?", (mo["dist_id"],), one=True)
    items = jl(mo["items"])
    cod = mo["total"] if mo["pay_method"] == "cod" else 0
    within = 120
    otp = code4()   # the order OTP: the rider tells it at the shop, the shop enters it to hand over
    rec = dict(code=next_code(), type="delivery", subtype="patient", vehicle="Bike", dist_id=d["id"],
               user_id=mo["user_id"], patient_name=mo["patient_name"], zone_id=mo["zone_id"],
               items=json.dumps([{"name": i["name"], "qty": i["qty"], "batch": "", "expiry": "",
                                  "cold": int(bool(i.get("cold")))} for i in items]),
               boxes=1, cold_chain=int(mo["cold_chain"] or any(i.get("cold") for i in items)),
               invoice_no=mo["code"], invoice_value=mo["subtotal"], cod_amount=cod,
               delivery_fee=mo["delivery_fee"] if cod else 0, slot_date=today_ist().isoformat(),
               slot="Within 2 h", tests="[]", amount=0, status="BOOKED", pay_method="cod" if cod else "prepaid",
               pay_status="billed", contact_main=mo["phone"], pod_otp=otp, handover_otp=otp,
               track_token=token(), created=now(), updated=now(), sla_deadline=now() + within * 60,
               notes=f"Patient medicine order {mo['code']}", med_order_id=mo["id"],
               pickup_name=d["name"], addr=d["address"], lat=d["lat"], lng=d["lng"],
               drop_name=mo["patient_name"], drop_addr=mo["addr"], drop_lat=mo["lat"], drop_lng=mo["lng"],
               sector=mo["sector"])
    bid = x(f"INSERT INTO bookings({','.join(rec.keys())}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))
    event(bid, "patient", f"Medicine order {mo['code']} approved: {len(items)} item(s), "
                          f"{'COD ' + rupee(cod) if cod else 'paid online'}")
    update("med_orders", mo["id"], status="CONFIRMED", booking_id=bid, updated=now())
    from .v5 import close_siblings
    close_siblings(mo)
    b = get_b(bid)
    notify_role("distributor", "Patient approved the quote", f"{mo['code']}: pack the order. Order OTP {otp}: the "
                                                             f"rider tells you this code; enter it when you hand over.",
                "#/dist/meds", dist_id=d["id"], email=True)
    msg = (f"{mo['code']} is confirmed. Order OTP {otp}: the rider uses it to collect your medicines from the shop."
           + (f" Pay {rupee(cod)} in cash or UPI to the rider." if cod else ""))
    notify(mo["user_id"], "Medicine order confirmed", msg, "#/p/meds", sms_phone=mo["phone"], kind="delivery_otp")
    to = user_email(mo["user_id"])
    if to:
        E = mailer
        rows_html = "".join(f"<tr><td style='padding:6px 0'>{E.esc(i['name'])} × {i['qty']}</td>"
                            f"<td style='padding:6px 0;text-align:right'>{E.esc(rupee(i['qty'] * i['price']))}</td></tr>"
                            for i in items)
        body = (E.para(f"Your order from <b>{E.esc(d['name'])}</b> is confirmed and a rider will bring it within about "
                       f"2 hours. This is your order OTP; the rider tells it at the shop to collect your medicines:")
                + E.code_box(otp)
                + f"<table role='presentation' width='100%' style='font-size:14px;margin:0 0 14px'>{rows_html}"
                  f"<tr><td style='padding:6px 0;color:#5B6F74'>Delivery</td><td style='text-align:right'>"
                  f"{E.esc(rupee(mo['delivery_fee']))}</td></tr><tr><td style='padding:8px 0'><b>Total</b></td>"
                  f"<td style='text-align:right'><b>{E.esc(rupee(mo['total']))}</b></td></tr></table>"
                + E.para("Cash or UPI to the rider at delivery." if cod else "Paid online. Thank you.", muted=True)
                + E.button("Track delivery", track_url(b)))
        E.send(to, f"Order confirmed · {mo['code']} · OTP {otp}", "Your medicines are on the way", body,
               "med_order")
    dispatch({"id": bid})
    return view(q("SELECT * FROM med_orders WHERE id=?", (mo["id"],), one=True))


def med_progress(b, what):
    """Called by the rider flow so the medicine order follows its delivery job."""
    if not b or not b.get("med_order_id"):
        return
    mo = q("SELECT * FROM med_orders WHERE id=?", (b["med_order_id"],), one=True)
    if not mo:
        return
    status = {"out": "OUT_FOR_DELIVERY", "delivered": "DELIVERED", "failed": "FAILED", "returned": "RETURNED"}[what]
    kw = {"status": status, "updated": now()}
    if what == "delivered":
        kw["delivered_at"] = now()
        if mo["pay_method"] == "cod":
            kw["pay_status"] = "paid"
    update("med_orders", mo["id"], **kw)
    if what == "delivered":
        try:
            from .v5 import first_order_done
            first_order_done(mo["user_id"], mo["code"], "medicine order")
        except Exception as e:
            print("referral reward error:", repr(e))
    title, text = {
        "out": ("Medicines on the way", f"{mo['code']}: the rider has your medicines and is coming to you. "
                                        f"Track the rider live in the app."),
        "delivered": ("Medicines delivered", f"{mo['code']} was delivered. Thank you for ordering with "
                                             f"{C.BRAND['name']}."),
        "failed": ("Delivery attempt failed", f"{mo['code']}: {b.get('fail_reason') or 'the rider could not deliver'}."
                                              f" The pharmacy will arrange another attempt."),
        "returned": ("Order returned to the pharmacy", f"{mo['code']} went back to the pharmacy. Our team will "
                                                       f"call you."),
    }[what]
    notify(mo["user_id"], title, text, "#/p/meds", email=what in ("delivered", "failed"))


@router.post("/api/patient/meds/{oid}/choose")
async def choose_substitutes(oid: int, req: Request, u=Depends(auth)):
    """Switch quoted brands to the pharmacy's cheaper substitutes (same salt and strength), or back."""
    need(u, "patient")
    mo = _own(u, oid)
    if mo["status"] != "QUOTED":
        raise HTTPException(400, "Substitutes can be chosen while the quote is waiting for approval")
    use = {int(i) for i in ((await req.json()).get("use_alt") or [])}
    items = jl(mo["items"])
    for i, it in enumerate(items):
        if it.get("orig") and i not in use:      # back to the brand
            it["alt"] = {"name": it["name"], "price": it["price"]}
            it["name"], it["price"] = it["orig"]["name"], it["orig"]["price"]
            it.pop("orig")
        elif it.get("alt") and not it.get("orig") and i in use:
            it["orig"] = {"name": it["name"], "price": it["price"]}
            it["name"], it["price"] = it["alt"]["name"], it["alt"]["price"]
            it.pop("alt")
    sub = int(round(sum(i["qty"] * i["price"] for i in items)))
    disc = min(sub, mo["discount"] or 0)
    # the delivery charge stays the one in the quote; only an order that reaches the free-delivery value (when Admin has
    # set one: 0 means never free) or drops back below it changes it
    free_above = setting("med_free_above") or 0
    was_free = free_above and (mo["subtotal"] or 0) - (mo["discount"] or 0) >= free_above
    if free_above and sub - disc >= free_above:
        fee = 0
    elif was_free:
        from .v5 import med_fee
        d = q("SELECT * FROM distributors WHERE id=?", (mo["dist_id"],), one=True)
        fee = med_fee(d, mo["lat"], mo["lng"])["fee"]
    else:
        fee = mo["delivery_fee"] or 0
    update("med_orders", oid, items=json.dumps(items), subtotal=sub, discount=disc, delivery_fee=fee,
           total=sub - disc + fee, updated=now())
    return view(q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True))


@router.post("/api/patient/meds/{oid}/refill")
async def refill_reminder(oid: int, req: Request, u=Depends(auth)):
    need(u, "patient")
    mo = _own(u, oid)
    if mo["status"] != "DELIVERED":
        raise HTTPException(400, "Refill reminders can be set after the order is delivered")
    try:
        days = int((await req.json()).get("days") or 0)
    except (TypeError, ValueError):
        days = 0
    if days and not 7 <= days <= 120:
        raise HTTPException(400, "Choose between 7 and 120 days")
    due = ""
    if days:
        from datetime import datetime, timedelta
        from .common import IST
        start = datetime.fromtimestamp(mo["delivered_at"] or now(), IST).date()
        due = max(today_ist(), start + timedelta(days=max(1, days - 3))).isoformat()
    update("med_orders", oid, refill_days=days, refill_due=due, refill_notified=0, updated=now())
    return view(q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True))


@router.post("/api/patient/meds/{oid}/reorder")
def reorder(oid: int, u=Depends(auth)):
    """Send the same prescription and list to the nearest pharmacy again; it checks and quotes as usual."""
    need(u, "patient")
    mo = _own(u, oid)
    if mo["status"] not in ("DELIVERED", "CANCELLED", "REJECTED", "RETURNED"):
        raise HTTPException(400, "This order is still open")
    a = q("SELECT * FROM addresses WHERE id=? AND user_id=?", (mo["address_id"], u["id"]), one=True)
    lat, lng = (a["lat"], a["lng"]) if a else (mo["lat"], mo["lng"])
    ph = _nearest_pharmacy(lat, lng)
    if not ph:
        raise HTTPException(400, "No partner pharmacy is taking orders right now. Please try again later.")
    items = jl(mo["items"])
    listing = "; ".join(f"{i['name']} × {i['qty']}" for i in items)
    req = (f"Reorder of {mo['code']}: {listing}" if listing else (mo["request"] or f"Reorder of {mo['code']}"))[:600]
    # a repeat order follows the same rule as a new one: a shop that does not answer in time is skipped
    nid = x("INSERT INTO med_orders(code,user_id,member_id,patient_name,address_id,addr,sector,lat,lng,zone_id,phone,"
            "dist_id,rx,request,status,created,updated,reorder_of,expires_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (_next_code(), u["id"], mo["member_id"], mo["patient_name"], mo["address_id"], mo["addr"], mo["sector"],
             lat, lng, mo["zone_id"], mo["phone"], ph["id"], mo["rx"], req, "RX_REVIEW", now(), now(), oid,
             now() + (setting("med_reply_min") or 20) * 60))
    x("UPDATE med_orders SET group_id=? WHERE id=?", (nid, nid))
    update("med_orders", oid, refill_notified=1, updated=now())
    new = q("SELECT * FROM med_orders WHERE id=?", (nid,), one=True)
    notify_role("distributor", "Repeat medicine order", f"{new['code']} · {new['patient_name']}: reorder of "
                                                        f"{mo['code']}; check and send a quote", "#/dist/meds",
                dist_id=ph["id"], email=True)
    return view(new)


# ------------------------------------------------------------------ pharmacy (distributor marked retail)
def _pharmacy(u=Depends(auth)):
    need(u, "distributor")
    d = q("SELECT * FROM distributors WHERE id=?", (u["dist_id"],), one=True)
    if not d or not d["active"]:
        raise HTTPException(403, "This account is not active")
    return u, d


@router.get("/api/dist/meds")
def pharmacy_orders(ud=Depends(_pharmacy)):
    u, d = ud
    rows = q("SELECT * FROM med_orders WHERE dist_id=? ORDER BY CASE status WHEN 'RX_REVIEW' THEN 0 WHEN 'CONFIRMED' "
             "THEN 1 ELSE 2 END, id DESC LIMIT 80", (d["id"],))
    prods = q("SELECT name, pack, mrp, cold_chain FROM products WHERE dist_id IN (?, (SELECT MIN(id) FROM "
              "distributors)) AND active=1 ORDER BY name", (d["id"],))
    return {"retail": bool(d["retail"]), "orders": [view(r, "pharmacy") for r in rows], "products": prods,
            "fee": setting("med_delivery_fee"), "free_above": setting("med_free_above"),
            "discount_pct": d.get("discount_pct") or 0}


def _mine(d, oid):
    mo = q("SELECT * FROM med_orders WHERE id=? AND dist_id=?", (oid, d["id"]), one=True)
    if not mo:
        raise HTTPException(404, "Order not found")
    return mo


@router.post("/api/dist/meds/{oid}/quote")
async def send_quote(oid: int, req: Request, ud=Depends(_pharmacy)):
    u, d = ud
    mo = _mine(d, oid)
    if mo["status"] not in OPEN:
        raise HTTPException(400, "This order is already confirmed or closed")
    b = await req.json()
    items = []
    for it in b.get("items") or []:
        name = (it.get("name") or "").strip()[:80]
        try:
            qty, price = int(it.get("qty") or 0), round(float(it.get("price") or 0), 2)
        except (TypeError, ValueError):
            raise HTTPException(400, "Check the quantity and price of each item")
        if not name or qty <= 0 or price <= 0:
            continue
        row = {"name": name, "pack": (it.get("pack") or "")[:40], "qty": qty, "price": price,
               "cold": int(bool(it.get("cold")))}
        alt_name = (it.get("alt_name") or "").strip()[:80]
        try:
            alt_price = round(float(it.get("alt_price") or 0), 2)
        except (TypeError, ValueError):
            raise HTTPException(400, f"Check the substitute price for {name}")
        if alt_name and alt_price > 0:
            if alt_price >= price:
                raise HTTPException(400, f"The substitute for {name} should cost less than the brand")
            row["alt"] = {"name": alt_name, "price": alt_price}
        items.append(row)
    if not items:
        raise HTTPException(400, "Add at least one medicine with quantity and price")
    sub = int(round(sum(i["qty"] * i["price"] for i in items)))
    disc = max(0, min(sub, int(b.get("discount") or 0)))
    from .v5 import med_fee
    fe = med_fee(d, mo["lat"], mo["lng"])
    free_above = setting("med_free_above") or 0
    fee = 0 if free_above and sub - disc >= free_above else fe["fee"]
    total = sub - disc + fee
    update("med_orders", oid, km=fe["km"], items=json.dumps(items), subtotal=sub, discount=disc, delivery_fee=fee,
           total=total,
           pharmacist_note=(b.get("note") or "").strip()[:300], cold_chain=int(any(i["cold"] for i in items)),
           status="QUOTED", quoted_at=now(), updated=now())
    audit(u, "med_quote", f"{mo['code']} {rupee(total)}")
    if "[auto]" in (mo.get("request") or ""):
        from .v5 import auto_approve_if_monthly
        auto_approve_if_monthly(oid)
        return {"ok": True, "auto": True}
    text = f"{mo['code']}: {rupee(total)} for {len(items)} item(s). Approve to get it delivered."
    notify(mo["user_id"], "Medicine quote ready", text, "#/p/meds", sms_phone=mo["phone"], kind="med_quote")
    to = user_email(mo["user_id"])
    if to:
        E = mailer
        lines = "".join(f"<tr><td style='padding:6px 0;border-bottom:1px solid #E1E9EB'>{E.esc(i['name'])}"
                        f"<div style='color:#5B6F74;font-size:12px'>{E.esc(i['pack'])} × {i['qty']}</div></td>"
                        f"<td style='padding:6px 0;text-align:right;border-bottom:1px solid #E1E9EB'>"
                        f"{E.esc(rupee(i['qty'] * i['price']))}</td></tr>" for i in items)
        body = (E.para(f"<b>{E.esc(d['name'])}</b> has checked the prescription for {E.esc(mo['patient_name'])}:")
                + f"<table role='presentation' width='100%' style='font-size:14px;margin:0 0 14px'>{lines}"
                  + (f"<tr><td style='padding:6px 0;color:#5B6F74'>Discount</td><td style='text-align:right'>−"
                     f"{E.esc(rupee(disc))}</td></tr>" if disc else "")
                  + f"<tr><td style='padding:6px 0;color:#5B6F74'>Delivery</td><td style='text-align:right'>"
                    f"{E.esc(rupee(fee)) if fee else 'Free'}</td></tr><tr><td style='padding:8px 0'><b>Total</b></td>"
                    f"<td style='text-align:right'><b>{E.esc(rupee(total))}</b></td></tr></table>"
                + (E.para("Pharmacist's note: " + E.esc(b.get("note")), muted=True) if b.get("note") else "")
                + E.button("Review and approve", E.app_link("#/p/meds")))
        E.send(to, f"Quote ready · {mo['code']} · {rupee(total)}", "Your medicine quote is ready", body, "med_quote")
    return view(q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True), "pharmacy")


@router.post("/api/dist/meds/{oid}/reject")
async def reject(oid: int, req: Request, ud=Depends(_pharmacy)):
    u, d = ud
    mo = _mine(d, oid)
    if mo["status"] not in OPEN:
        raise HTTPException(400, "This order is already confirmed or closed")
    reason = ((await req.json()).get("reason") or "").strip()[:200]
    if not reason:
        raise HTTPException(400, "Tell the patient why the order cannot be filled")
    update("med_orders", oid, status="REJECTED", reject_reason=reason, updated=now())
    from .v5 import next_shop
    next_shop(q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True), f"{d['name']}: {reason}")
    return view(q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True), "pharmacy")


# ------------------------------------------------------------------ admin view
@router.get("/api/admin/meds")
def admin_meds(status: str = "", u=Depends(auth)):
    need(u, "admin")
    sql, args = "SELECT * FROM med_orders", []
    if status:
        sql += " WHERE status=?"
        args.append(status)
    rows = q(sql + " ORDER BY id DESC LIMIT 150", tuple(args))
    counts = {r["status"]: r["n"] for r in q("SELECT status, COUNT(*) AS n FROM med_orders GROUP BY status")}
    return {"orders": [view(r, "admin") for r in rows], "counts": counts,
            "pharmacies": q("SELECT id, name, sector, active FROM distributors WHERE retail=1")}


@router.post("/api/admin/meds/{oid}/pharmacy")
async def admin_move(oid: int, req: Request, u=Depends(auth)):
    need(u, "admin")
    mo = q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True)
    if not mo or mo["status"] not in OPEN:
        raise HTTPException(400, "Only orders waiting for a quote can move to another pharmacy")
    did = int((await req.json()).get("dist_id") or 0)
    d = q("SELECT * FROM distributors WHERE id=? AND retail=1 AND active=1", (did,), one=True)
    if not d:
        raise HTTPException(400, "Choose an active partner pharmacy")
    update("med_orders", oid, dist_id=did, status="RX_REVIEW", updated=now())
    audit(u, "med_move", f"{mo['code']} → {d['name']}")
    notify_role("distributor", "New medicine order", f"{mo['code']} was moved to you by operations", "#/dist/meds",
                dist_id=did, email=True)
    return {"ok": True}


@router.post("/api/dist/meds/{oid}/handover")
async def shop_handover(oid: int, req: Request, u=Depends(auth)):
    """The shop hands the medicines to the rider: the rider tells the order OTP and the shop enters it. Delivery and
    live tracking start from here."""
    need(u, "distributor")
    mo = q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True)
    if not mo or mo["dist_id"] != u.get("dist_id"):
        raise HTTPException(404, "Order not found")
    b = get_b(mo["booking_id"]) if mo.get("booking_id") else None
    if not b or b["status"] in ("BOOKED", "OFFERED") or not b["rider_id"]:
        raise HTTPException(400, "No rider has taken this order yet. You will be told when one is on the way.")
    if b["status"] not in ("ASSIGNED", "EN_ROUTE", "ARRIVED"):
        raise HTTPException(400, "This order is already with the rider")
    body = await req.json()
    if str(body.get("otp", "")).strip() != (b["handover_otp"] or ""):
        event(b["id"], "distributor", "Order OTP from the rider did not match at the shop")
        raise HTTPException(400, "The OTP does not match. Ask the rider to read it from the job screen again.")
    r = q("SELECT * FROM riders WHERE id=?", (b["rider_id"],), one=True)
    from .common import upd
    upd(b["id"], status="OUT_FOR_DELIVERY", tubes=1, collected_at=now())
    x("UPDATE riders SET status='busy' WHERE id=?", (b["rider_id"],))
    event(b["id"], "distributor", f"{u['name']} checked the order OTP and handed the medicines to {r['name'] if r else 'the rider'}"
                                  f"{'; cold box packed' if b['cold_chain'] else ''}. Out for delivery")
    from .common import notify_rider
    notify_rider(b["rider_id"], "Medicines handed over", f"{b['code']}: deliver to {b['drop_name']}, {b['drop_addr'] or ''}",
                 f"#/r/j/{b['id']}")
    med_progress(get_b(b["id"]), "out")
    return view(q("SELECT * FROM med_orders WHERE id=?", (oid,), one=True), "distributor")
