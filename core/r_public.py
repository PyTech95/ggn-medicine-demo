"""Login, configuration, shared booking endpoints, notifications, private files, reports, receipts and the public
tracking page."""
import html
import json
import random
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse

from . import config as C
from . import geo
from . import integrations as I
from . import mailer
from .auth import (auth, confirm_email_change, digits, new_session, request_email_change, request_otp, user_by_email,
                   verify_otp)
from .common import SLOTS, fmt_ts, get_b, notify_patient, rupee, sign, today_ist, upd, event
from .db import audit, jl, now, q, setting, x
from .dispatch import check_serviceable, dispatch, slot_availability
from .views import booking_view

router = APIRouter()
DEMO_PHONES = ["9810000001", "9810000014", "9810000011", "9810000016", "9810000018", "9810000101", "9810000999",
               "9810000998", "9810000201", "9810000202", "9810000002", "9810000301"]


@router.get("/healthz")
def healthz():
    return {"ok": True}


@router.get("/api/config")
def config():
    zones = q("SELECT z.*, t.color, t.name AS territory_name FROM zones z LEFT JOIN territories t "
              "ON t.id=z.territory_id ORDER BY z.id")
    for z in zones:
        z["corners"] = geo.hex_corners(z["q"], z["r"])
    return {"brand": C.BRAND, "demo": C.DEMO_MODE, "integrations": C.integrations(),
            "razorpay_key": C.RAZORPAY_KEY_ID if I.payments_live() else None,
            "pay": {"online": I.online_pay_ok(), "upi_qr": I.upi_qr_ok(), "cash": True},
            "areas": q("SELECT * FROM areas ORDER BY name"), "zones": zones,
            "territories": q("SELECT * FROM territories ORDER BY sort"),
            "labs": q("SELECT id, name, sector, address, lat, lng, accreditation FROM labs WHERE active=1"),
            "clinics": q("SELECT id, name, sector, lat, lng FROM clinics WHERE active=1"), "slots": SLOTS,
            "today": today_ist().isoformat(),
            "settings": {k: setting(k) for k in ("slot_capacity", "offer_window", "geofence_m", "collection_fee",
                                                 "free_above", "sla_minutes", "sim_speed", "max_jobs", "pickup_fee",
                                                 "pay_now_off", "door_cancel_fee", "location_required", "direct_calls",
                                                 "wallet_max_pct", "wallet_min_order", "welcome_bonus",
                                                 "referral_reward", "referral_welcome", "wallet_on_meds")}}


@router.get("/api/demo/accounts")
def demo_accounts():
    if not C.DEMO_MODE:
        return []
    marks = ",".join("?" * len(DEMO_PHONES))
    return q(f"SELECT u.id, u.role, u.name, u.phone, u.title, u.staff_role, r.skill, r.status, r.territory_id "
             f"FROM users u LEFT JOIN riders r ON r.id=u.rider_id WHERE u.phone IN ({marks}) OR u.role='rider' "
             f"ORDER BY u.id", tuple(DEMO_PHONES))


@router.post("/api/auth/demo-login")
async def demo_login(req: Request):
    if not C.DEMO_MODE:
        raise HTTPException(403, "Demo logins are switched off")
    body = await req.json()
    u = q("SELECT * FROM users WHERE id=?", (body.get("user_id"),), one=True)
    if not u:
        raise HTTPException(404, "Account not found")
    return {"token": new_session(u["id"]), "user": u}


@router.post("/api/auth/request-otp")
async def r_request_otp(req: Request):
    b = await req.json()
    return request_otp(b.get("ident") or b.get("phone") or b.get("email"), b.get("signup_email") or "")


@router.post("/api/auth/verify-otp")
async def r_verify_otp(req: Request):
    body = await req.json()
    ident = body.get("ident") or body.get("phone") or body.get("email")
    signup_email = (body.get("signup_email") or "").strip().lower()
    kind, val = verify_otp(ident, body.get("otp"), signup_email)
    u = q("SELECT * FROM users WHERE phone=?", (val,), one=True) if kind == "phone" else user_by_email(val)
    if not u:
        name = (body.get("name") or "").strip()[:60]
        if not name:
            raise HTTPException(400, "Enter your name")
        if kind == "phone":
            phone, email = val, signup_email
        else:
            phone, email = digits(body.get("mobile")), val
            if len(phone) != 10 or phone[0] not in "6789":
                raise HTTPException(400, "Enter a valid 10-digit mobile number")
            if q("SELECT id FROM users WHERE phone=?", (phone,), one=True):
                raise HTTPException(400, "This mobile number already has an account. Log in with the mobile number.")
        ref = (body.get("ref_code") or "").strip()
        if ref:     # check the code before creating the account, so a typo does not leave a half sign-up
            if not q("SELECT id FROM users WHERE ref_code=? AND active=1 AND role='patient'", (ref.upper(),), one=True):
                raise HTTPException(400, "This referral code is not valid. Check it or leave it empty.")
        uid = x("INSERT INTO users(role,name,phone,email,title,created) VALUES('patient',?,?,?,'Patient',?)",
                (name, phone, email, now()))
        x("INSERT INTO members(user_id,name,relation,age) VALUES(?,?,'Self',NULL)", (uid, name))
        from . import v5
        v5.welcome(uid)
        if ref:
            v5.link_referral(uid, ref)
        u = q("SELECT * FROM users WHERE id=?", (uid,), one=True)
        if email:
            mailer.send(email, f"Welcome to {C.BRAND['name']}", f"Welcome, {name.split(' ')[0]}",
                        mailer.para(f"Your account is ready. Book a home sample collection anywhere in "
                                    f"{html.escape(C.BRAND['city'])}, order medicines from partner pharmacies and get "
                                    f"reports on your phone.")
                        + mailer.button("Book a test", "/app#/p/book"), "welcome")
    if not u["active"]:
        raise HTTPException(403, "This account is not active. Please contact support.")
    if u["role"] == "admin" and not C.DEMO_MODE:
        raise HTTPException(403, "Staff accounts log in at /admin with their ID and password.")
    return {"token": new_session(u["id"]), "user": u}


@router.post("/api/auth/logout")
def logout(req: Request, u=Depends(auth)):
    tok = (req.headers.get("authorization") or "").split(" ", 1)[-1]
    x("DELETE FROM sessions WHERE token=?", (tok,))
    return {"ok": True}


@router.get("/api/me")
def me(u=Depends(auth)):
    return u


@router.post("/api/me")
async def update_me(req: Request, u=Depends(auth)):
    b = await req.json()
    name = (b.get("name") or "").strip()[:60]
    if name:
        x("UPDATE users SET name=? WHERE id=?", (name, u["id"]))
        if u["role"] == "patient":
            x("UPDATE members SET name=? WHERE user_id=? AND relation='Self'", (name, u["id"]))
    if b.get("lang") in ("en", "hi"):
        x("UPDATE users SET lang=? WHERE id=?", (b["lang"], u["id"]))
    if "notify_email" in b:
        x("UPDATE users SET notify_email=? WHERE id=?", (1 if b.get("notify_email") else 0, u["id"]))
    return q("SELECT * FROM users WHERE id=?", (u["id"],), one=True)


@router.post("/api/me/email")
async def me_email(req: Request, u=Depends(auth)):
    return request_email_change(u, (await req.json()).get("email"))


@router.post("/api/me/email/verify")
async def me_email_verify(req: Request, u=Depends(auth)):
    b = await req.json()
    confirm_email_change(u, b.get("email"), b.get("otp"))
    return q("SELECT * FROM users WHERE id=?", (u["id"],), one=True)


@router.post("/api/me/delete")
async def delete_me(req: Request, u=Depends(auth)):
    """Patients can delete their account themselves (Play Store / App Store requirement). Medical records are kept
    without personal details for the period the law requires; everything that identifies the person is removed."""
    b = await req.json()
    if str(b.get("confirm") or "").strip().upper() != "DELETE":
        raise HTTPException(400, "Type DELETE to confirm")
    if u["role"] != "patient":
        raise HTTPException(400, "Staff, rider and partner accounts are closed by the operations team. Please raise "
                                 "a support ticket.")
    live = q("SELECT id, status FROM bookings WHERE user_id=? AND type='home' AND status IN "
             "('EN_ROUTE','ARRIVED','COLLECTED','TO_LAB')", (u["id"],))
    if live:
        raise HTTPException(400, "A collector is handling one of your bookings right now. You can delete the account "
                                 "once it reaches the lab.")
    for bk in q("SELECT * FROM bookings WHERE user_id=? AND type='home' AND status IN "
                "('BOOKED','PAYMENT_PENDING','OFFERED','ASSIGNED','RECOLLECT_PENDING')", (u["id"],)):
        upd(bk["id"], status="CANCELLED", cancel_reason="Account deleted",
            refund_status="pending" if bk.get("pay_status") == "paid" else bk.get("refund_status") or "")
        event(bk["id"], "system", "Cancelled because the patient deleted the account")
    x("UPDATE med_orders SET status='CANCELLED', updated=? WHERE user_id=? AND status IN ('RX_REVIEW','QUOTED')",
      (now(), u["id"]))
    tag = f"deleted-{u['id']}-{random.randint(1000, 9999)}"
    x("UPDATE users SET name='Deleted user', phone=?, email='', active=0, deleted=1 WHERE id=?", (tag, u["id"]))
    x("UPDATE members SET name='Deleted', age=NULL WHERE user_id=?", (u["id"],))
    x("UPDATE addresses SET house='', floor='', landmark='', label='Deleted' WHERE user_id=?", (u["id"],))
    x("UPDATE bookings SET contact_main='', contact_alt='', addr='(deleted)' WHERE user_id=?", (u["id"],))
    x("DELETE FROM sessions WHERE user_id=?", (u["id"],))
    x("DELETE FROM notifications WHERE user_id=?", (u["id"],))
    audit(None, "account_deleted", f"user {u['id']}")
    if u.get("email"):
        mailer.send(u["email"], f"Your {C.BRAND['name']} account is deleted", "Your account is deleted",
                    mailer.para("We have deleted your account and the personal details linked to it. Lab records are "
                                "kept without your name or contact details for the period the law requires.")
                    + mailer.para("Thank you for using " + html.escape(C.BRAND["name"]) + ".", muted=True), "account")
    return {"ok": True}


@router.get("/api/serviceable")
def serviceable(lat: float, lng: float):
    return check_serviceable(lat, lng)


@router.get("/api/slots")
def slots(date: str, zone: str):
    return slot_availability(date, zone)


@router.get("/api/labs/{lab_id}/tests")
def lab_tests(lab_id: int):
    return q("SELECT * FROM tests WHERE lab_id=? AND active=1 ORDER BY is_package DESC, name", (lab_id,))


# ---- shared booking access
def own_booking(u, bid):
    b = get_b(bid)
    if not b:
        raise HTTPException(404, "Booking not found")
    role = u["role"]
    if role == "patient" and b["user_id"] != u["id"]:
        raise HTTPException(403, "Not your booking")
    if role == "rider" and b["rider_id"] != u["rider_id"] and b["offer_rider_id"] != u["rider_id"]:
        raise HTTPException(403, "Not your job")
    if role == "lab" and b["lab_id"] != u["lab_id"]:
        raise HTTPException(403, "This sample belongs to another lab")
    if role == "distributor" and b["dist_id"] != u["dist_id"]:
        raise HTTPException(403, "This order belongs to another distributor")
    return b


@router.get("/api/bookings/{bid}")
def get_booking(bid: int, u=Depends(auth)):
    return booking_view(own_booking(u, bid), u["role"])


@router.post("/api/bookings/{bid}/messages")
async def post_message(bid: int, req: Request, u=Depends(auth)):
    b = own_booking(u, bid)
    text = ((await req.json()).get("text") or "").strip()[:500]
    if not text:
        raise HTTPException(400, "Type a message")
    x("INSERT INTO messages(booking_id,ts,sender,name,text) VALUES(?,?,?,?,?)", (bid, now(), u["role"], u["name"], text))
    if u["role"] == "rider" and b.get("user_id"):
        x("INSERT INTO notifications(user_id,ts,title,body,link) VALUES(?,?,?,?,?)",
          (b["user_id"], now(), "New message from your collector", text[:120], f"#/p/b/{bid}"))
    return {"ok": True}


@router.post("/api/calls/connect")
async def call_connect(req: Request, u=Depends(auth)):
    """Masked call between rider and patient (or recipient). Numbers never reach the other side's screen."""
    body = await req.json()
    b = own_booking(u, int(body.get("booking_id") or 0))
    rider = q("SELECT phone, name FROM riders WHERE id=?", (b["rider_id"],), one=True) if b["rider_id"] else None
    target = body.get("target", "main")
    if u["role"] == "rider":
        frm = rider["phone"] if rider else ""
        to = b["contact_alt"] if target == "alt" else b["contact_main"]
    else:
        frm = b["contact_main"] if u["role"] == "patient" else u["phone"]
        to = rider["phone"] if rider else ""
    if not to:
        raise HTTPException(400, "No number to call")
    if not C.integrations()["calls"] and not C.DEMO_MODE:
        # no pretend calls on the live service: nothing is logged as a call that was never placed
        raise HTTPException(400, "Phone calls from the app are not connected yet. Use the chat, or ask the office to call.")
    res = I.connect_call(frm, to, b["code"])
    event(b["id"], u["role"], f"Masked call placed to {'alternate' if target == 'alt' else 'main'} number"
          if u["role"] == "rider" else "Patient called the collector through the masked line")
    return res


# ---- notifications inbox (every role)
@router.get("/api/notifications")
def notifications(u=Depends(auth)):
    rows = q("SELECT * FROM notifications WHERE user_id=? ORDER BY ts DESC LIMIT 40", (u["id"],))
    unread = q("SELECT COUNT(*) AS n FROM notifications WHERE user_id=? AND read=0", (u["id"],), one=True)["n"]
    return {"items": rows, "unread": unread}


@router.post("/api/notifications/read")
def notifications_read(u=Depends(auth)):
    x("UPDATE notifications SET read=1 WHERE user_id=?", (u["id"],))
    return {"ok": True}


# ---- private files and documents
@router.get("/files/{name}")
def get_file(name: str, k: str = ""):
    name = Path(name).name
    if k != sign(name):
        raise HTTPException(403, "This link is not valid")
    p = C.UPLOADS / name
    if not p.exists():
        raise HTTPException(404, "File not found")
    return FileResponse(p)


def _shell(title, body):
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,
initial-scale=1"><title>{html.escape(title)}</title><style>body{{font-family:Inter,Arial,sans-serif;max-width:760px;
margin:28px auto;color:#1C2430;padding:0 16px;font-size:14px}}h1{{color:#0E5E6F;margin:0;font-size:24px}}
table{{width:100%;border-collapse:collapse;margin-top:16px}}td,th{{padding:8px;border-bottom:1px solid #D5DDE3;
text-align:left}}th{{background:#E8F2F4;color:#0E5E6F}}.demo{{background:#FDEEDC;color:#9A3412;padding:8px 12px;
border-radius:8px;font-size:13px;margin:14px 0}}.muted{{color:#5B6573}}.r{{text-align:right}}
button{{margin-top:18px;padding:9px 16px;border:0;background:#0E5E6F;color:#fff;border-radius:8px;font-weight:600}}
@media print{{button{{display:none}}}}</style></head><body>{body}</body></html>"""


@router.get("/report/{code}", response_class=HTMLResponse)
def report_page(code: str, k: str = ""):
    b = q("SELECT * FROM bookings WHERE code=?", (code,), one=True)
    if not b or not b["report"]:
        raise HTTPException(404, "Report not ready")
    if not b["report_token"] or k != b["report_token"]:
        raise HTTPException(403, "This report link is not valid. Open the report from the app.")
    if b["report"] != "sample":
        return FileResponse(C.UPLOADS / b["report"])
    lab = q("SELECT * FROM labs WHERE id=?", (b["lab_id"],), one=True)
    rnd = random.Random(b["id"])
    ref = {"Lipid Profile": [("Total cholesterol", "mg/dL", 140, 230, "< 200"), ("HDL", "mg/dL", 38, 62, "> 40"),
                             ("LDL", "mg/dL", 80, 150, "< 130"), ("Triglycerides", "mg/dL", 90, 190, "< 150")],
           "HbA1c": [("HbA1c", "%", 5.0, 6.6, "4.0 – 5.6")],
           "Complete Blood Count (CBC)": [("Haemoglobin", "g/dL", 11.5, 15.5, "12 – 16"),
                                          ("WBC", "10³/µL", 4.5, 10.5, "4 – 11"),
                                          ("Platelets", "10³/µL", 160, 380, "150 – 410")],
           "Fasting Blood Sugar": [("Glucose, fasting", "mg/dL", 78, 118, "70 – 100")],
           "Thyroid Profile (T3, T4, TSH)": [("T3", "ng/dL", 80, 190, "80 – 200"), ("T4", "µg/dL", 5, 12, "5 – 12"),
                                             ("TSH", "µIU/mL", 0.6, 5.2, "0.4 – 4.5")],
           "Vitamin D (25-OH)": [("25-OH Vitamin D", "ng/mL", 12, 45, "30 – 100")],
           "Vitamin B12": [("Vitamin B12", "pg/mL", 180, 700, "200 – 900")]}
    rows = ""
    from . import health as H
    saved = q("SELECT * FROM results WHERE booking_id=? ORDER BY id", (b["id"],))
    for r in saved:
        mark = "" if r["flag"] == "normal" else f" <b style='color:#A8261B'>{r['flag'].upper()}</b>"
        rows += (f"<tr><td>{html.escape(H.PARAMS.get(r['key'], {}).get('group', '').upper())}</td><td>{html.escape(r['name'])}"
                 f"</td><td><b>{H.fmt(r['key'], r['value'])}</b> {html.escape(r['unit'])}{mark}</td>"
                 f"<td>{html.escape(H.range_text(r['key'], r['low'], r['high']))}</td></tr>")
    for t in ([] if saved else jl(b["tests"])):
        for name, unit, lo, hi, rr in ref.get(t["name"], [(t["name"], "", 1, 1, "See lab note")]):
            val = round(rnd.uniform(lo, hi), 1) if hi != lo else "Normal"
            rows += (f"<tr><td>{html.escape(t['name'])}</td><td>{name}</td><td><b>{val}</b> {unit}</td>"
                     f"<td>{rr}</td></tr>")
    when = fmt_ts(b["delivered_at"] or now(), "%d %b %Y, %I:%M %p")
    body = f"""<h1>{html.escape(lab['name'])}</h1><div class="muted">{html.escape(lab['address'])} ·
{html.escape(lab['accreditation'] or '')}</div><div class="demo">Sample report for the {html.escape(C.BRAND['name'])}
demo. Values are random and are not medical results.</div><p><b>Patient:</b> {html.escape(b['patient_name'])} &nbsp;
<b>Booking:</b> {code} &nbsp; <b>Box:</b> {html.escape(b['box_id'] or '')}<br><b>Sample received:</b> {when}</p>
<table><tr><th>Test</th><th>Parameter</th><th>Result</th><th>Reference</th></tr>{rows}</table>
<p class="muted" style="margin-top:24px;font-size:13px">Delivered through {html.escape(C.BRAND['name'])}: chain of
custody verified with box QR and handover OTP.</p><button onclick="print()">Print or save as PDF</button>"""
    return _shell(f"Report {code}", body)


@router.get("/receipt/{code}", response_class=HTMLResponse)
def receipt(code: str, k: str = ""):
    b = q("SELECT * FROM bookings WHERE code=?", (code,), one=True)
    if not b or k != b["track_token"] or b["type"] != "home":
        raise HTTPException(403, "This receipt link is not valid")
    lab = q("SELECT name FROM labs WHERE id=?", (b["lab_id"],), one=True)
    rows = "".join(f"<tr><td>{html.escape(t['name'])}</td><td class='r'>{rupee(t['price'])}</td></tr>"
                   for t in jl(b["tests"]))
    pm = {"online": "Paid online", "upi_qr": "UPI", "cash": "Cash on collection", "free": "Free re-collection"}
    body = f"""<h1>{html.escape(C.BRAND['name'])}</h1><div class="muted">{html.escape(C.BRAND['company'])} ·
{html.escape(C.BRAND['support_phone'])}</div><h2 style="font-size:18px;margin-top:22px">Receipt · {code}</h2>
<p><b>Patient:</b> {html.escape(b['patient_name'])}<br><b>Booked on:</b> {fmt_ts(b['created'], '%d %b %Y')}<br>
<b>Collection:</b> {html.escape(b['slot_date'] or '')} {html.escape(b['slot'] or '')}<br><b>Lab:</b>
{html.escape(lab['name'] if lab else '')}</p><table><tr><th>Item</th><th class="r">Amount</th></tr>{rows}
<tr><td>Home collection</td><td class="r">{rupee(b['collection_fee'])}</td></tr>
{f"<tr><td>Discount {html.escape(b['coupon'] or '')}</td><td class='r'>−{rupee(b['discount'])}</td></tr>" if b['discount'] else ''}
{f"<tr><td>Paid-now discount</td><td class='r'>−{rupee(b['pay_now_off'])}</td></tr>" if b.get('pay_now_off') else ''}
{f"<tr><td>Wallet</td><td class='r'>−{rupee(b['wallet_used'])}</td></tr>" if b.get('wallet_used') else ''}
{f"<tr><td>Visit charge (cancelled at the door)</td><td class='r'>{rupee(b['cancel_fee'])}</td></tr>" if b.get('cancel_fee') else ''}
<tr><th>Total</th><th class="r">{rupee(b['amount'])}</th></tr></table>
<p><b>Payment:</b> {pm.get(b['pay_method'], b['pay_method'])} · {html.escape(b['pay_status'] or '')}
{(' · refund ' + html.escape(b['refund_status'])) if b['refund_status'] else ''}</p>
<p class="muted" style="font-size:12px">Diagnostic services are exempt from GST. This is a computer-generated receipt.</p>
<button onclick="print()">Print or save as PDF</button>"""
    return _shell(f"Receipt {code}", body)


# ---- public tracking link (no login) for family members and delivery recipients
@router.get("/api/track/{code}")
def track_api(code: str, k: str = ""):
    b = q("SELECT * FROM bookings WHERE code=?", (code,), one=True)
    if not b or not b["track_token"] or k != b["track_token"]:
        raise HTTPException(403, "This tracking link is not valid")
    v = booking_view(b, "track", light=True)
    if v.get("rider"):
        v["rider"] = {kk: v["rider"].get(kk) for kk in ("name", "vehicle", "lat", "lng", "eta_min", "dist_km", "rating")}
        v["rider"]["name"] = (v["rider"]["name"] or "").split(" ")[0]
    keep = ("code", "type", "status", "patient_name", "sector", "lat", "lng", "drop_lat", "drop_lng", "drop_name",
            "slot_date", "slot", "rider", "lab", "distributor", "subtype", "sla_left_min", "cold_chain", "boxes")
    out = {kk: v.get(kk) for kk in keep}
    if out["patient_name"] and b["type"] == "home":
        out["patient_name"] = out["patient_name"].split(" ")[0]
    out["brand"] = C.BRAND["name"]
    return out


@router.get("/t/{code}", response_class=HTMLResponse)
def track_page(code: str):
    return FileResponse(C.BASE / "static" / "track.html")


# ---- payment gateway webhook (Razorpay) — a safety net if the app closes right after paying
@router.post("/api/webhooks/razorpay")
async def rp_webhook(req: Request):
    raw = await req.body()
    if not I.rp_verify_webhook(raw, req.headers.get("x-razorpay-signature")):
        raise HTTPException(400, "Bad signature")
    ev = json.loads(raw or b"{}")
    if ev.get("event") in ("payment.captured", "order.paid"):
        pay = ((ev.get("payload") or {}).get("payment") or {}).get("entity") or {}
        b = q("SELECT * FROM bookings WHERE rp_order=?", (pay.get("order_id"),), one=True)
        if b and b["pay_status"] == "pending":
            upd(b["id"], pay_status="paid", rp_payment=pay.get("id"), status="BOOKED")
            event(b["id"], "system", f"Payment confirmed by gateway webhook ({pay.get('id')})")
            notify_patient(get_b(b["id"]), "payment_ok")
            dispatch({"id": b["id"]})
    return {"ok": True}


@router.get("/api/labels")
def box_labels(n: int = 12, prefix: str = "BX"):
    prefix = "PK" if prefix == "PK" else "BX"
    used = {r["box_id"] for r in q("SELECT box_id FROM bookings WHERE box_id IS NOT NULL")}
    out, i = [], 2210
    while len(out) < min(max(n, 1), 48):
        bid = f"{prefix}-{i}"
        if bid not in used:
            out.append(bid)
        i += 1
    return out
