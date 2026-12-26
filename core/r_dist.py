"""Distributor panel: medicine and supply deliveries through the shared rider network.

Order → nearest logistics rider (collectors nearby as backup) → pickup at the warehouse (package count, cold box
check) → live tracking → delivery with the receiver's OTP, name and photo, COD if any → or a failed attempt with a
reason, return to the warehouse and a re-attempt. Returns from pharmacies run the same flow in reverse.
"""
import csv
import io
import json
import re

from fastapi import APIRouter, Depends, HTTPException, Request

from . import geo
from . import integrations as I
from .auth import auth, digits, need
from .common import (ACTIVE, abs_url, code4, day_start, event, flags, get_b, next_code, notify_rider, num, set_flags,
                     today_ist, token, track_url, upd)
from .db import jl, now, q, setting, x
from .dispatch import check_serviceable, dispatch
from .finance import dist_statement
from .r_public import own_booking
from .views import booking_view

router = APIRouter()
FAIL_REASONS = ["Shop closed", "Receiver not available", "Refused to accept", "Wrong address", "COD not ready",
                "Asked to deliver later"]


def dist_of(u=Depends(auth)):
    need(u, "distributor")
    d = q("SELECT * FROM distributors WHERE id=?", (u["dist_id"],), one=True)
    if not d or not d["active"]:
        raise HTTPException(403, "This distributor account is not active")
    return u, d


def delivery_fee(d, lat, lng, cold, vehicle="Bike"):
    km = geo.hav(d["lat"], d["lng"], lat, lng) * 1.3     # road distance is about 1.3× the straight line
    fee = (d["fee_base"] or setting("delivery_base")) + max(0, km - 3) * (d["fee_per_km"] or setting("delivery_per_km"))
    if cold:
        fee += d["cold_fee"] or setting("delivery_cold_fee")
    if vehicle == "Van":
        fee *= 2
    return int(round(fee)), round(km, 1)


@router.get("/api/dist/home")
def dist_home(ud=Depends(dist_of)):
    u, d = ud
    t0 = day_start()
    orders = q("SELECT * FROM bookings WHERE type='delivery' AND dist_id=? AND (created>=? OR status IN "
               f"({','.join('?' * len(ACTIVE))}) OR status IN ('BOOKED','OFFERED')) ORDER BY created DESC LIMIT 120",
               (d["id"], now() - 3 * 86400, *ACTIVE))
    views = [booking_view(o, "distributor", light=True) for o in orders]
    today = [o for o in views if o["created"] >= t0]
    kpi = {"today": len(today), "in_transit": len([o for o in views if o["status"] in ("OUT_FOR_DELIVERY", "AT_DROP",
                                                                                      "EN_ROUTE", "ARRIVED", "ASSIGNED")]),
           "delivered_today": len([o for o in views if o["status"] == "DELIVERED" and (o["delivered_at"] or 0) >= t0]),
           "failed": len([o for o in views if o["status"] in ("FAILED", "RETURNING")]),
           "waiting": len([o for o in views if o["status"] in ("BOOKED", "OFFERED")])}
    st = dist_statement(d["id"])
    kpi["cod_pending"] = st["pending"]["cod"]
    return {"user": u, "distributor": d, "orders": views, "kpi": kpi,
            "recipients": q("SELECT * FROM recipients WHERE dist_id=? AND active=1 ORDER BY name", (d["id"],)),
            "products": q("SELECT * FROM products WHERE dist_id=? AND active=1 ORDER BY name", (d["id"],)),
            "fail_reasons": FAIL_REASONS, "statement": st}


def send_delivery_otp(b, d):
    """The receiver's OTP goes by SMS when SMS is connected. Whether it really went is kept on the order: when it did
    not, the distributor's screen says so and offers to send it on WhatsApp, so a delivery is never stuck at the door
    for an OTP nobody received."""
    sent = I.send_sms(b["contact_main"], "delivery_otp",
                      f"Your order from {d['name']} is on its way. Share OTP {b['pod_otp']} with the rider. "
                      f"Track: {abs_url(track_url(b))}")
    f = flags(b)
    f["otp_sms"] = bool(sent)
    set_flags(b["id"], f)
    return sent


def _create(d, body, actor="distributor"):
    rc = q("SELECT * FROM recipients WHERE id=? AND dist_id=?", (body.get("recipient_id"), d["id"]), one=True)
    if not rc:
        raise HTTPException(400, "Choose who receives this order")
    sv = check_serviceable(rc["lat"], rc["lng"])
    if not sv["ok"]:
        raise HTTPException(400, f"{rc['name']}: {sv['message']}")
    items = []
    prods = {p["name"]: p for p in q("SELECT * FROM products WHERE dist_id=?", (d["id"],))}
    for it in body.get("items") or []:
        name = str(it.get("name") or "").strip()[:80]
        qty = num(it.get("qty"))
        if not name or qty <= 0:
            continue
        p = prods.get(name)
        items.append({"name": name, "qty": qty, "batch": (it.get("batch") or "")[:20], "expiry": (it.get("expiry") or "")[:10],
                      "cold": int(p["cold_chain"]) if p else int(bool(it.get("cold")))})
    packages = num(body.get("packages"), 1, 1, 50)
    if not items and not body.get("invoice_no"):
        raise HTTPException(400, "Add at least one item or an invoice number")
    cold = int(bool(body.get("cold_chain")) or any(i["cold"] for i in items))
    vehicle = "Van" if body.get("vehicle") == "Van" else "Bike"
    value = num(body.get("invoice_value"), 0, 0) or int(sum(i["qty"] * (prods[i["name"]]["mrp"] if i["name"] in prods
                                                                           else 0) for i in items))
    cod = num(body.get("cod_amount"), 0, 0)
    within = num(body.get("within_min"), 180, 30, 24 * 60)
    subtype = "return" if body.get("subtype") == "return" else ""
    fee, km = delivery_fee(d, rc["lat"], rc["lng"], cold, vehicle)
    if subtype == "return":   # pick up at the pharmacy, bring back to the warehouse
        pick = dict(pickup_name=rc["name"], addr=rc["address"], sector=rc["sector"], lat=rc["lat"], lng=rc["lng"])
        drop = dict(drop_name=d["name"] + " (warehouse)", drop_addr=d["address"], drop_lat=d["lat"], drop_lng=d["lng"])
        cod = 0
    else:
        pick = dict(pickup_name=d["name"], addr=d["address"], sector=d["sector"], lat=d["lat"], lng=d["lng"])
        drop = dict(drop_name=rc["name"], drop_addr=rc["address"], drop_lat=rc["lat"], drop_lng=rc["lng"])
    rec = dict(code=next_code(), type="delivery", subtype=subtype, vehicle=vehicle, dist_id=d["id"],
               recipient_id=rc["id"], patient_name=rc["name"], zone_id=rc["zone_id"] or sv["zone_id"],
               items=json.dumps(items), boxes=packages, cold_chain=cold, invoice_no=(body.get("invoice_no") or "")[:40],
               invoice_value=value, cod_amount=cod, delivery_fee=fee, slot_date=today_ist().isoformat(),
               slot=f"Within {within // 60} h" if within >= 60 else f"Within {within} min", tests="[]", amount=0,
               status="BOOKED", pay_method="cod" if cod else "credit", pay_status="billed", contact_main=rc["phone"],
               pod_otp=code4(), handover_otp=code4(), track_token=token(), created=now(), updated=now(),
               sla_deadline=now() + within * 60, notes=(body.get("notes") or "")[:200], **pick, **drop)
    rec["sector"] = rc["sector"]     # the customer's area, used for zone reports and the bookings list
    bid = x(f"INSERT INTO bookings({','.join(rec.keys())}) VALUES({','.join('?' * len(rec))})", tuple(rec.values()))
    what = "Return pickup" if subtype else "Order"
    event(bid, actor, f"{what} created by {d['name']} for {rc['name']}: {len(items)} item(s), {packages} package(s)"
                      f"{', cold chain' if cold else ''}{f', COD ₹{cod:,}' if cod else ''}; fee ₹{fee} ({km} km)")
    b = get_b(bid)
    if subtype != "return":
        send_delivery_otp(b, d)
    dispatch({"id": bid})
    return get_b(bid)


@router.post("/api/dist/orders")
async def create_order(req: Request, ud=Depends(dist_of)):
    u, d = ud
    b = _create(d, await req.json())
    return booking_view(get_b(b["id"]), "distributor")


@router.post("/api/dist/orders/import")
async def import_orders(req: Request, ud=Depends(dist_of)):
    """CSV columns: recipient, invoice_no, invoice_value, cod_amount, packages, cold_chain, items (name x qty; …)."""
    u, d = ud
    text = (await req.json()).get("csv") or ""
    rows = list(csv.DictReader(io.StringIO(text.strip())))
    if not rows:
        raise HTTPException(400, "Paste CSV with a header row")
    if len(rows) > 200:
        raise HTTPException(400, "Up to 200 orders at a time")
    recs = {r["name"].lower(): r for r in q("SELECT * FROM recipients WHERE dist_id=?", (d["id"],))}
    made, errors = [], []
    for i, row in enumerate(rows, 2):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
        rc = recs.get(row.get("recipient", "").lower())
        if not rc:
            errors.append(f"Line {i}: recipient “{row.get('recipient', '')}” is not in your recipients list")
            continue
        items = []
        for part in (row.get("items") or "").split(";"):
            m = re.match(r"^(.*\S)\s*[xX×]\s*(\d+)\s*$", part.strip())
            if m:
                items.append({"name": m.group(1).strip(), "qty": int(m.group(2))})
        # a letter where a number belongs is reported for that line; the other lines still go through
        bad = [f"{label} “{row[k]}” is not a number" for k, label in
               (("invoice_value", "invoice value"), ("cod_amount", "COD amount"), ("packages", "packages"))
               if row.get(k) and num(row[k], None) is None]
        if bad:
            errors.append(f"Line {i}: " + "; ".join(bad))
            continue
        if not items and not row.get("invoice_no"):
            errors.append(f"Line {i}: add items like “Paracetamol 650 mg x 3” or an invoice number")
            continue
        try:
            b = _create(d, {"recipient_id": rc["id"], "invoice_no": row.get("invoice_no"),
                            "invoice_value": row.get("invoice_value"), "cod_amount": row.get("cod_amount"),
                            "packages": row.get("packages") or 1,
                            "cold_chain": row.get("cold_chain", "").lower() in ("1", "yes", "y", "true"), "items": items})
            made.append(b["code"])
        except HTTPException as e:
            errors.append(f"Line {i}: {e.detail}")
    return {"created": made, "errors": errors}


@router.post("/api/dist/orders/{bid}/reattempt")
def reattempt(bid: int, ud=Depends(dist_of)):
    u, d = ud
    b = own_booking(u, bid)
    if b["status"] not in ("FAILED", "RETURNED", "RETURNING"):
        raise HTTPException(400, "Only failed or returned orders can be re-attempted")
    kind = b.get("subtype") or ""
    n = (b["attempt"] or 1) + 1
    # A delivery to a customer gets a new OTP for the new attempt. A patient's medicine order keeps its one order OTP
    # (patient, shop and rider all see the same code), and a return keeps the warehouse OTP.
    otp = {"pod_otp": code4()} if kind == "" else {}
    with_rider = b["status"] in ("FAILED", "RETURNING") and b["rider_id"]
    if with_rider:
        # the rider still holds the parcel: send them back to the customer
        upd(bid, status="OUT_FOR_DELIVERY", fail_reason=None, attempt=n, **otp)
        event(bid, "distributor", f"Re-attempt {n} requested; rider asked to deliver again")
        notify_rider(b["rider_id"], "Deliver again", f"{b['code']} to {b['drop_name']}", f"#/r/j/{bid}")
    else:
        upd(bid, status="BOOKED", rider_id=None, fail_reason=None, attempt=n, declined="[]",
            sla_deadline=now() + 3 * 3600, delivered_at=None, **otp)
        event(bid, "distributor", f"Re-attempt {n} booked from {'the shop' if kind == 'patient' else 'the warehouse'}")
    if kind == "":
        send_delivery_otp(get_b(bid), d)     # the customer must have the OTP of this attempt
    if b.get("med_order_id"):
        # the patient's order follows its delivery: it is on the way again, or waiting at the shop for a rider
        from .db import update
        from .common import notify
        mo = q("SELECT * FROM med_orders WHERE id=?", (b["med_order_id"],), one=True)
        if mo:
            update("med_orders", mo["id"], status="OUT_FOR_DELIVERY" if with_rider else "CONFIRMED", updated=now())
            notify(mo["user_id"], "Your medicines are coming again",
                   f"{mo['code']}: {d['name']} is sending your order again. "
                   + ("The rider is on the way to you." if with_rider else "A rider will collect it from the shop."),
                   "#/p/meds")
    if not with_rider:
        dispatch({"id": bid})
    return {"ok": True}


@router.post("/api/dist/orders/{bid}/cancel")
def cancel_order(bid: int, ud=Depends(dist_of)):
    u, d = ud
    b = own_booking(u, bid)
    if b["status"] not in ("BOOKED", "OFFERED", "ASSIGNED", "EN_ROUTE", "ARRIVED"):
        raise HTTPException(400, "The rider already has the parcel. Ask for a return instead.")
    upd(bid, status="CANCELLED", offer_rider_id=None, delivery_fee=0)
    event(bid, "distributor", "Order cancelled before pickup")
    if b["rider_id"]:
        notify_rider(b["rider_id"], "Order cancelled", f"{b['code']} was cancelled by the distributor")
    return {"ok": True}


@router.post("/api/dist/recipients")
async def save_recipient(req: Request, ud=Depends(dist_of)):
    u, d = ud
    b = await req.json()
    name = (b.get("name") or "").strip()[:80]
    phone = digits(b.get("phone"))
    if not name or len(phone) != 10 or b.get("lat") in (None, "") or b.get("lng") in (None, ""):
        raise HTTPException(400, "Name, 10-digit phone and a map pin are required")
    try:
        lat, lng = float(b["lat"]), float(b["lng"])
    except (TypeError, ValueError):
        raise HTTPException(400, "Put the pin on the map again")
    sv = check_serviceable(lat, lng)
    vals = (name, b.get("kind") or "Pharmacy", (b.get("contact") or "")[:60], phone, (b.get("address") or "")[:160],
            sv["sector"], lat, lng, sv["zone_id"], (b.get("gst") or "")[:20])
    if b.get("id"):
        x("UPDATE recipients SET name=?, kind=?, contact=?, phone=?, address=?, sector=?, lat=?, lng=?, zone_id=?, gst=? "
          "WHERE id=? AND dist_id=?", (*vals, b["id"], d["id"]))
        rid = b["id"]
    else:
        rid = x("INSERT INTO recipients(name,kind,contact,phone,address,sector,lat,lng,zone_id,gst,dist_id) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)", (*vals, d["id"]))
    r = q("SELECT * FROM recipients WHERE id=?", (rid,), one=True)
    r["serviceable"] = sv
    return r


@router.delete("/api/dist/recipients/{rid}")
def del_recipient(rid: int, ud=Depends(dist_of)):
    u, d = ud
    x("UPDATE recipients SET active=0 WHERE id=? AND dist_id=?", (rid, d["id"]))
    return {"ok": True}


@router.post("/api/dist/products")
async def save_product(req: Request, ud=Depends(dist_of)):
    u, d = ud
    b = await req.json()
    name = (b.get("name") or "").strip()[:80]
    if not name:
        raise HTTPException(400, "Enter a product name")
    try:
        vals = (name, (b.get("pack") or "")[:60], int(bool(b.get("cold_chain"))), float(b.get("mrp") or 0),
                int(bool(b.get("active", 1))), max(0.0, float(b.get("rate") or 0)), max(0, int(b.get("stock") or 0)))
    except (TypeError, ValueError):
        raise HTTPException(400, "Check the MRP, rate and stock")
    if b.get("id"):
        x("UPDATE products SET name=?, pack=?, cold_chain=?, mrp=?, active=?, rate=?, stock=? WHERE id=? AND dist_id=?",
          (*vals, b["id"], d["id"]))
    else:
        x("INSERT INTO products(name,pack,cold_chain,mrp,active,rate,stock,dist_id) VALUES(?,?,?,?,?,?,?,?)",
          (*vals, d["id"]))
    return {"ok": True}


@router.get("/api/dist/estimate")
def estimate(recipient_id: int, cold: int = 0, vehicle: str = "Bike", ud=Depends(dist_of)):
    u, d = ud
    rc = q("SELECT * FROM recipients WHERE id=? AND dist_id=?", (recipient_id, d["id"]), one=True)
    if not rc:
        raise HTTPException(404, "Recipient not found")
    fee, km = delivery_fee(d, rc["lat"], rc["lng"], cold, vehicle)
    return {"fee": fee, "km": km}


@router.get("/api/dist/statement")
def statement(ud=Depends(dist_of)):
    u, d = ud
    return dist_statement(d["id"])
