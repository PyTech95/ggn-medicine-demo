"""What each role is allowed to see of a booking or delivery."""
from . import config as C
from . import geo
from .common import file_url, flags, report_url, track_url
from .db import jl, now, q

RIDER_SPEED_KMH = 25.0


def booking_view(b, role="patient", light=False):
    b = dict(b)
    b["tests"] = jl(b.get("tests"))
    b["items"] = jl(b.get("items"))
    b["flags"] = flags(b)
    b["declined"] = jl(b.get("declined"))
    lab = q("SELECT id, name, sector, address, lat, lng, phone FROM labs WHERE id=?", (b["lab_id"],), one=True) \
        if b.get("lab_id") else None
    b["lab"] = lab
    if b.get("dist_id"):
        b["distributor"] = q("SELECT id, name, address, lat, lng, phone FROM distributors WHERE id=?",
                             (b["dist_id"],), one=True)
    r = q("SELECT id, name, skill, vehicle, vehicle_no, status, lat, lng, last_update, rating, territory_id "
          "FROM riders WHERE id=?", (b["rider_id"],), one=True) if b.get("rider_id") else None
    if r:
        tgt = None
        st = b["status"]
        if st == "EN_ROUTE":
            tgt = (b["lat"], b["lng"])
        elif st == "TO_LAB" and lab:
            tgt = (lab["lat"], lab["lng"])
        elif st in ("OUT_FOR_DELIVERY",):
            tgt = (b["drop_lat"], b["drop_lng"])
        elif st == "RETURNING":
            tgt = (b["lat"], b["lng"])
        if tgt and tgt[0] is not None:
            dist = geo.hav(r["lat"], r["lng"], *tgt)
            r["dist_km"] = round(dist, 2)
            r["eta_min"] = max(1, round(dist / RIDER_SPEED_KMH * 60))
        else:
            r["dist_km"] = round(geo.hav(r["lat"], r["lng"], b["lat"], b["lng"]), 2)
            r["eta_min"] = None
        if b["type"] == "delivery" and st in ("ARRIVED", "AT_DROP") and b.get("drop_lat") is not None:
            r["drop_km"] = round(geo.hav(r["lat"], r["lng"], b["drop_lat"], b["drop_lng"]), 3)
    b["rider"] = r
    off = q("SELECT name FROM riders WHERE id=?", (b["offer_rider_id"],), one=True) if b.get("offer_rider_id") else None
    b["offer_rider"] = off["name"] if off else None
    if not light:
        b["events"] = q("SELECT ts, actor, text FROM events WHERE booking_id=? ORDER BY ts, id", (b["id"],))
        b["messages"] = q("SELECT ts, sender, name, text FROM messages WHERE booking_id=? ORDER BY ts", (b["id"],))
    b["photo_url"] = file_url(b.get("photo"))
    b["pod_photo_url"] = file_url(b.get("pod_photo"))
    b["prescription_url"] = file_url(b.get("prescription"))
    b["report_url"] = report_url(b)
    b["track_url"] = track_url(b)
    b["receipt_url"] = f"/receipt/{b['code']}?k={b['track_token']}" if b.get("track_token") and b["type"] == "home" \
        else None
    b["sla_left_min"] = round((b["sla_deadline"] - now()) / 60) if b.get("sla_deadline") else None
    # secrets: each code is shown only to the person who must read it out
    demo = C.DEMO_MODE
    if role == "patient":
        b.pop("handover_otp", None)
        b.pop("pod_otp", None)
    elif role == "lab":
        if b["status"] == "TO_LAB" and demo:
            b["demo_otp"] = b.get("handover_otp")
        b.pop("verify_code", None)
        b.pop("handover_otp", None)
        b.pop("pod_otp", None)
    elif role == "rider":
        # patient medicine orders have one order OTP: the rider tells it at the shop to collect the medicines
        if b["type"] == "delivery" and b.get("subtype") == "patient" and b["status"] in ("ASSIGNED", "EN_ROUTE", "ARRIVED"):
            b["order_otp"] = b.get("handover_otp")
        if b["status"] == "ARRIVED" and b["type"] == "home" and demo:
            b["demo_code"] = b.get("verify_code")
        if b["type"] == "delivery" and b["status"] == "AT_DROP" and demo:
            b["demo_pod"] = b.get("pod_otp")
        b.pop("verify_code", None)
        b.pop("pod_otp", None)
        if b["type"] == "delivery":
            b.pop("handover_otp", None)
    elif role == "distributor":
        b.pop("verify_code", None)
        b.pop("handover_otp", None)
        # the warehouse reads the OTP to the rider for returns; the recipient gets it by SMS for deliveries
        if b.get("subtype") != "return" and not demo:
            b.pop("pod_otp", None)
    elif role == "track":
        for k in ("verify_code", "handover_otp", "pod_otp", "contact_main", "contact_alt", "utr", "rp_payment",
                  "rp_order", "report", "report_token", "photo", "pod_photo", "prescription", "messages",
                  "report_url", "receipt_url", "photo_url", "pod_photo_url", "prescription_url", "events"):
            b.pop(k, None)
    if role != "admin":
        b.pop("report_token", None)
    return b
