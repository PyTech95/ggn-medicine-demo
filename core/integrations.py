"""Payment gateway, SMS, masked calling and WhatsApp.

Each provider runs live only when its keys are set (see config.py). Without keys the same functions run in
simulated mode and record what would have been sent in the outbox, so the whole flow can be tested end to end.
Only the Python standard library is used, so there are no extra packages to install.
"""
import base64
import hashlib
import hmac
import json
import urllib.error
import urllib.parse
import urllib.request

from . import config as C
from .db import now, x


def _mask(phone):
    p = str(phone or "")
    if "@" in p:
        name, _, dom = p.partition("@")
        return (name[:2] + "***@" + dom) if name else p
    return p[:2] + "******" + p[-2:] if len(p) >= 6 else p


def log_out(channel, to_phone, kind, body, status, ref="", error=""):
    x("INSERT INTO outbox(ts,channel,to_phone,kind,body,status,provider_ref,error) VALUES(?,?,?,?,?,?,?,?)",
      (now(), channel, _mask(to_phone), kind, body[:400], status, str(ref)[:120], str(error)[:300]))


def _http(method, url, data=None, headers=None, auth=None, timeout=12):
    headers = dict(headers or {})
    body = None
    if data is not None:
        if headers.get("Content-Type") == "application/x-www-form-urlencoded":
            body = urllib.parse.urlencode(data).encode()
        else:
            headers["Content-Type"] = "application/json"
            body = json.dumps(data).encode()
    if auth:
        tok = base64.b64encode(f"{auth[0]}:{auth[1]}".encode()).decode()
        headers["Authorization"] = "Basic " + tok
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode() or "{}"
            try:
                return r.status, json.loads(raw)
            except json.JSONDecodeError:
                return r.status, {"raw": raw}
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="ignore")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, {"raw": raw}
    except Exception as e:  # network down, DNS, timeout
        return 0, {"error": str(e)}


# ------------------------------------------------------------------ SMS (MSG91)
def send_otp_sms(phone, otp):
    """Returns True when the SMS was handed to the provider (or simulated in demo mode)."""
    if not C.integrations()["sms"]:
        log_out("sms", phone, "otp", "Login OTP (dummy SMS, not sent)", "dummy")
        return False
    status, res = _http("POST", "https://control.msg91.com/api/v5/flow/", {
        "template_id": C.MSG91_OTP_TEMPLATE, "short_url": "0",
        "recipients": [{"mobiles": "91" + phone, "otp": otp}]}, headers={"authkey": C.MSG91_AUTH_KEY})
    ok = 200 <= status < 300 and str(res.get("type", "success")).lower() != "error"
    log_out("sms", phone, "otp", "OTP sent", "sent" if ok else "failed", res.get("message", ""),
            "" if ok else json.dumps(res)[:300])
    return ok


def send_sms(phone, kind, text, variables=None):
    """Status SMS. Needs a DLT-approved flow template (MSG91_FLOW_TEMPLATE); otherwise simulated."""
    if not (C.SMS_LIVE and C.MSG91_AUTH_KEY and C.MSG91_FLOW_TEMPLATE) or not phone:
        log_out("sms", phone, kind, text, "dummy")
        return False
    rec = {"mobiles": "91" + phone}
    rec.update(variables or {"var1": text[:30]})
    status, res = _http("POST", "https://control.msg91.com/api/v5/flow/",
                        {"template_id": C.MSG91_FLOW_TEMPLATE, "recipients": [rec]},
                        headers={"authkey": C.MSG91_AUTH_KEY})
    ok = 200 <= status < 300
    log_out("sms", phone, kind, text, "sent" if ok else "failed", res.get("message", ""),
            "" if ok else json.dumps(res)[:300])
    return ok


# ------------------------------------------------------------------ WhatsApp (Meta Cloud API)
def send_whatsapp(phone, kind, params):
    if not C.integrations()["whatsapp"] or not phone:
        log_out("whatsapp", phone, kind, " | ".join(str(p) for p in params), "simulated")
        return False
    url = f"https://graph.facebook.com/v20.0/{C.WHATSAPP_PHONE_ID}/messages"
    body = {"messaging_product": "whatsapp", "to": "91" + phone, "type": "template",
            "template": {"name": C.WHATSAPP_TEMPLATE, "language": {"code": "en"},
                         "components": [{"type": "body", "parameters": [{"type": "text", "text": str(p)}
                                                                        for p in params]}]}}
    status, res = _http("POST", url, body, headers={"Authorization": "Bearer " + C.WHATSAPP_TOKEN})
    ok = 200 <= status < 300
    log_out("whatsapp", phone, kind, " | ".join(str(p) for p in params), "sent" if ok else "failed",
            (res.get("messages") or [{}])[0].get("id", "") if ok else "", "" if ok else json.dumps(res)[:300])
    return ok


# ------------------------------------------------------------------ masked calls (Exotel)
def connect_call(from_phone, to_phone, ref=""):
    """Bridges two numbers through the virtual ExoPhone so neither side sees the other's number."""
    if not C.integrations()["calls"]:
        log_out("call", to_phone, "masked_call", f"Masked call {ref} (simulated)", "simulated")
        return {"live": False, "status": "simulated"}
    url = f"https://{C.EXOTEL_SUBDOMAIN}/v1/Accounts/{C.EXOTEL_SID}/Calls/connect.json"
    status, res = _http("POST", url, {"From": from_phone, "To": to_phone, "CallerId": C.EXOTEL_CALLER_ID,
                                      "CallType": "trans", "TimeLimit": "600"},
                        headers={"Content-Type": "application/x-www-form-urlencoded"},
                        auth=(C.EXOTEL_API_KEY, C.EXOTEL_API_TOKEN))
    ok = 200 <= status < 300
    sid = ((res.get("Call") or {}).get("Sid")) if ok else ""
    log_out("call", to_phone, "masked_call", f"Masked call {ref}", "placed" if ok else "failed", sid or "",
            "" if ok else json.dumps(res)[:300])
    return {"live": True, "status": "placed" if ok else "failed", "sid": sid}


# ------------------------------------------------------------------ payments (Razorpay)
def payments_live():
    return C.integrations()["payments"]


def online_pay_ok():
    """Pay online in the app: real Razorpay, or the simulated gateway in the demo. Never simulated in production."""
    return payments_live() or C.DEMO_MODE


def upi_qr_ok():
    """Pay by UPI QR needs a real UPI ID (UPI_VPA) in production."""
    return bool(C.UPI_VPA) or C.DEMO_MODE


def rp_create_order(amount_rupees, receipt):
    status, res = _http("POST", "https://api.razorpay.com/v1/orders",
                        {"amount": int(round(amount_rupees * 100)), "currency": "INR", "receipt": receipt[:40],
                         "payment_capture": 1}, auth=(C.RAZORPAY_KEY_ID, C.RAZORPAY_KEY_SECRET))
    if 200 <= status < 300 and res.get("id"):
        return res["id"]
    raise RuntimeError("Could not start the payment: " + str(res.get("error", res))[:200])


def rp_verify_signature(order_id, payment_id, signature):
    msg = f"{order_id}|{payment_id}".encode()
    expected = hmac.new(C.RAZORPAY_KEY_SECRET.encode(), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, str(signature or ""))


def rp_verify_webhook(raw_body: bytes, signature):
    if not C.RAZORPAY_WEBHOOK_SECRET:
        return False
    expected = hmac.new(C.RAZORPAY_WEBHOOK_SECRET.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, str(signature or ""))


def rp_refund(payment_id, amount_rupees):
    status, res = _http("POST", f"https://api.razorpay.com/v1/payments/{payment_id}/refund",
                        {"amount": int(round(amount_rupees * 100))}, auth=(C.RAZORPAY_KEY_ID, C.RAZORPAY_KEY_SECRET))
    if 200 <= status < 300 and res.get("id"):
        return res["id"]
    raise RuntimeError("Refund failed: " + str(res.get("error", res))[:200])


def upi_link(amount, note):
    """A standard UPI intent string; any UPI app can pay it when UPI_VPA is set."""
    if not C.UPI_VPA:
        return None
    qs = urllib.parse.urlencode({"pa": C.UPI_VPA, "pn": C.UPI_PAYEE, "am": f"{amount:.2f}", "cu": "INR",
                                 "tn": note[:40]})
    return "upi://pay?" + qs
