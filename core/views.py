"""What each role is allowed to see of a booking or delivery."""
from . import config as C
from . import geo
from .common import file_url, flags, report_url, track_url
from .db import jl, now, q, setting

RIDER_SPEED_KMH = 25.0


def direct_dial():
    """Until masked calling is connected, Admin may let the rider and the customer phone each other directly
    (Settings). Off by default: then no phone number ever reaches the other side's app."""
    return bool(setting("direct_calls")) and not C.integrations()["calls"]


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
        if r and direct_dial() and b["status"] in ("CONFIRMED", "EN_ROUTE", "ARRIVED"):
            ph = q("SELECT phone FROM riders WHERE id=?", (r["id"],), one=True)
            b["dial_rider"] = ph["phone"] if ph else None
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
        # The customer's phone numbers never go to the rider's app. Only when Admin has allowed direct calls (and
        # masked calling is not connected) does the rider get the number to dial, and only while the job is open.
        b["has_alt"] = bool(b.get("contact_alt"))
        open_now = b["status"] in ("ASSIGNED", "CONFIRMING", "UNREACHABLE", "CONFIRMED", "EN_ROUTE", "ARRIVED",
                                   "OUT_FOR_DELIVERY", "AT_DROP")
        if direct_dial() and open_now and b.get("contact_main"):
            b["dial"] = {"main": b.get("contact_main"), "alt": b.get("contact_alt") or None}
        b.pop("contact_main", None)
        b.pop("contact_alt", None)
    elif role == "distributor":
        b.pop("verify_code", None)
        b.pop("handover_otp", None)
        # The sender can read the delivery OTP while the order is open. The customer gets it by SMS when SMS is
        # connected (flags.otp_sms); when it is not, or the customer cannot find the SMS, the distributor passes it on.
        # For returns the warehouse reads it to the rider. A patient's medicine order is different: there the rider
        # tells the OTP to the shop, so the shop must not see it beforehand.
        if b.get("subtype") == "patient" or b["status"] in ("DELIVERED", "CANCELLED", "RETURNED"):
            b.pop("pod_otp", None)
    elif role == "track":
        for k in ("verify_code", "handover_otp", "pod_otp", "contact_main", "contact_alt", "utr", "rp_payment",
                  "rp_order", "report", "report_token", "photo", "pod_photo", "prescription", "messages",
                  "report_url", "receipt_url", "photo_url", "pod_photo_url", "prescription_url", "events"):
            b.pop(k, None)
    if role != "admin":
        b.pop("report_token", None)
    return b
