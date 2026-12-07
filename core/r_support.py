"""Help desk: support tickets for every role, website enquiries (contact, partners, corporate), and the email
tools in Admin (test email, mail log with previews)."""
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse

from . import config as C
from . import mailer
from .auth import auth, digits, need, need_staff
from .common import notify, notify_role, user_email
from .db import audit, now, q, x

router = APIRouter()
CATEGORIES = {
    "patient": ["Booking", "Payment or refund", "Report", "Medicine order", "Collector", "App problem", "Other"],
    "rider": ["Payout", "Job or offer", "App or GPS", "Equipment", "Other"],
    "lab": ["Samples", "Reports", "Settlement", "Other"],
    "distributor": ["Delivery", "COD remittance", "Patient orders", "Other"],
}
ENQUIRY_KINDS = ["General", "Lab partner", "Pharmacy partner", "Clinic or hospital", "Corporate health camp",
                 "Join as a rider", "Media"]


def _ticket_code():
    r = q("SELECT MAX(id) AS n FROM tickets", one=True)
    return f"TK-{1001 + (r['n'] or 0)}"


def _get(tid, u):
    t = q("SELECT * FROM tickets WHERE id=?", (tid,), one=True)
    if not t or (u["role"] != "admin" and t["user_id"] != u["id"]):
        raise HTTPException(404, "Ticket not found")
    return t


def _full(t, as_staff):
    t = dict(t)
    t["messages"] = q("SELECT ts, by_staff, name, text FROM ticket_msgs WHERE ticket_id=? ORDER BY id", (t["id"],))
    if as_staff:
        x("UPDATE tickets SET unread_staff=0 WHERE id=?", (t["id"],))
        t["user"] = q("SELECT id, name, phone, email, role FROM users WHERE id=?", (t["user_id"],), one=True)
    else:
        x("UPDATE tickets SET unread_user=0 WHERE id=?", (t["id"],))
    return t


# ------------------------------------------------------------------ tickets (all roles)
@router.get("/api/tickets")
def my_tickets(u=Depends(auth)):
    rows = q("SELECT * FROM tickets WHERE user_id=? ORDER BY updated DESC LIMIT 50", (u["id"],))
    return {"tickets": rows, "categories": CATEGORIES.get(u["role"], CATEGORIES["patient"]),
            "support": {"phone": C.BRAND["support_phone"], "email": C.BRAND["support_email"]}}


@router.post("/api/tickets")
async def new_ticket(req: Request, u=Depends(auth)):
    b = await req.json()
    subject = (b.get("subject") or "").strip()[:120]
    text = (b.get("text") or "").strip()[:2000]
    if len(subject) < 4 or len(text) < 4:
        raise HTTPException(400, "Write a short subject and describe the problem")
    if q("SELECT COUNT(*) AS n FROM tickets WHERE user_id=? AND created>?", (u["id"], now() - 3600),
         one=True)["n"] >= 5:
        raise HTTPException(429, "You have opened several tickets in the last hour. We will reply to them soon.")
    cat = (b.get("category") or "Other")[:40]
    tid = x("INSERT INTO tickets(code,user_id,role,name,category,subject,ref,status,created,updated,unread_staff) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,1)", (_ticket_code(), u["id"], u["role"], u["name"], cat, subject,
                                              (b.get("ref") or "").strip()[:40], "open", now(), now()))
    x("INSERT INTO ticket_msgs(ticket_id,ts,by_staff,name,text) VALUES(?,?,?,?,?)", (tid, now(), 0, u["name"], text))
    t = q("SELECT * FROM tickets WHERE id=?", (tid,), one=True)
    notify_role("admin", "New support ticket", f"{t['code']} · {u['name']} ({u['role']}) · {subject}",
                "#/admin/support", email=True)
    to = user_email(u["id"])
    if to:
        mailer.send(to, f"We received your request · {t['code']}", "We have your request",
                    mailer.para(f"Thank you. Our team usually replies within a few working hours. Your ticket number is "
                                f"<b>{t['code']}</b>.")
                    + mailer.rows([("Subject", mailer.esc(subject)), ("Topic", mailer.esc(cat))]), "ticket")
    return _full(t, False)


@router.get("/api/tickets/{tid}")
def get_ticket(tid: int, u=Depends(auth)):
    return _full(_get(tid, u), u["role"] == "admin")


@router.post("/api/tickets/{tid}/reply")
async def reply(tid: int, req: Request, u=Depends(auth)):
    t = _get(tid, u)
    text = ((await req.json()).get("text") or "").strip()[:2000]
    if not text:
        raise HTTPException(400, "Write a message")
    staff = u["role"] == "admin"
    x("INSERT INTO ticket_msgs(ticket_id,ts,by_staff,name,text) VALUES(?,?,?,?,?)",
      (tid, now(), 1 if staff else 0, u["name"], text))
    if staff:
        x("UPDATE tickets SET status='answered', updated=?, unread_user=1 WHERE id=?", (now(), tid))
        link = {"patient": "#/p/help", "rider": "#/r/help", "lab": "#/lab/support",
                "distributor": "#/dist/support"}.get(t["role"], "")
        notify(t["user_id"], f"Reply on {t['code']}", text[:140], link)
        to = user_email(t["user_id"])
        if to:
            mailer.send(to, f"Re: {t['subject']} · {t['code']}", "We replied to your request",
                        mailer.para(f"<b>{mailer.esc(u['name'])}</b> from {mailer.esc(C.BRAND['name'])} support:")
                        + f"<div style='margin:0 0 16px;padding:12px 14px;background:#F1F5F6;border-radius:10px;" \
                          f"font-size:15px;line-height:1.55;white-space:pre-wrap'>{mailer.esc(text)}</div>"
                        + mailer.button("Open the conversation", mailer.app_link(link)), "ticket")
        audit(u, "ticket_reply", t["code"])
    else:
        x("UPDATE tickets SET status='open', updated=?, unread_staff=1 WHERE id=?", (now(), tid))
    return _full(q("SELECT * FROM tickets WHERE id=?", (tid,), one=True), staff)


@router.post("/api/tickets/{tid}/close")
def close(tid: int, u=Depends(auth)):
    t = _get(tid, u)
    x("UPDATE tickets SET status='closed', updated=? WHERE id=?", (now(), tid))
    if u["role"] == "admin":
        audit(u, "ticket_close", t["code"])
    return {"ok": True}


@router.get("/api/admin/support")
def admin_support(status: str = "", u=Depends(auth)):
    need(u, "admin")
    sql, args = "SELECT * FROM tickets", []
    if status:
        sql += " WHERE status=?"
        args.append(status)
    tickets = q(sql + " ORDER BY CASE status WHEN 'open' THEN 0 WHEN 'answered' THEN 1 ELSE 2 END, updated DESC "
                      "LIMIT 150", tuple(args))
    counts = {r["status"]: r["n"] for r in q("SELECT status, COUNT(*) AS n FROM tickets GROUP BY status")}
    return {"tickets": tickets, "counts": counts,
            "enquiries": q("SELECT * FROM enquiries ORDER BY CASE status WHEN 'new' THEN 0 ELSE 1 END, ts DESC "
                           "LIMIT 150"),
            "kinds": ENQUIRY_KINDS}


@router.post("/api/admin/enquiries/{eid}")
async def update_enquiry(eid: int, req: Request, u=Depends(auth)):
    need(u, "admin")
    b = await req.json()
    st = b.get("status") if b.get("status") in ("new", "contacted", "converted", "closed") else None
    e = q("SELECT * FROM enquiries WHERE id=?", (eid,), one=True)
    if not e:
        raise HTTPException(404, "Enquiry not found")
    x("UPDATE enquiries SET status=?, note=? WHERE id=?", (st or e["status"], (b.get("note") or e["note"] or "")[:300],
                                                          eid))
    audit(u, "enquiry", f"#{eid} → {st or e['status']}")
    return {"ok": True}


# ------------------------------------------------------------------ public enquiries (website forms)
_HITS: dict = defaultdict(deque)


def _rate_ok(ip, limit=5, window=3600):
    dq = _HITS[ip]
    t = time.time()
    while dq and t - dq[0] > window:
        dq.popleft()
    if len(dq) >= limit:
        return False
    dq.append(t)
    return True


@router.post("/api/enquiry")
async def enquiry(req: Request):
    b = await req.json()
    if b.get("website"):          # honeypot: people never fill this hidden field
        return {"ok": True}
    ip = (req.headers.get("x-forwarded-for") or (req.client.host if req.client else "")).split(",")[0].strip()
    if not _rate_ok(ip):
        raise HTTPException(429, "Thanks, we already have your message. Please call us if it is urgent.")
    name = (b.get("name") or "").strip()[:80]
    phone = digits(b.get("phone"))
    email = (b.get("email") or "").strip().lower()[:120]
    message = (b.get("message") or "").strip()[:1500]
    kind = b.get("kind") if b.get("kind") in ENQUIRY_KINDS else "General"
    if len(name) < 2:
        raise HTTPException(400, "Enter your name")
    if len(phone) != 10 or phone[0] not in "6789":
        raise HTTPException(400, "Enter a valid 10-digit mobile number")
    if email and not mailer.valid(email):
        raise HTTPException(400, "Enter a valid email address or leave it empty")
    if len(message) < 5:
        raise HTTPException(400, "Write a short message")
    org = (b.get("org") or "").strip()[:120]
    area = (b.get("area") or "").strip()[:60]
    eid = x("INSERT INTO enquiries(ts,kind,name,phone,email,org,area,message) VALUES(?,?,?,?,?,?,?,?)",
            (now(), kind, name, phone, email, org, area, message))
    E = mailer
    notify_role("admin", f"Website enquiry: {kind}", f"{name} · {phone}{' · ' + org if org else ''}",
                "#/admin/support")
    E.to_admins(f"New enquiry: {kind} · {name}", f"New {kind.lower()} enquiry",
                E.rows([("Name", E.esc(name)), ("Mobile", E.esc(phone)), ("Email", E.esc(email)),
                        ("Organisation", E.esc(org)), ("Area", E.esc(area))])
                + f"<div style='margin:0 0 16px;padding:12px 14px;background:#F1F5F6;border-radius:10px;" \
                  f"white-space:pre-wrap'>{E.esc(message)}</div>" + E.button("Open in Admin", "/app#/admin/support"),
                "enquiry")
    if email:
        E.send(email, f"Thanks for contacting {C.BRAND['name']}", "We have your message",
               E.para(f"Hello {E.esc(name.split(' ')[0])}, thank you for writing to us. Someone from our team will call "
                      f"you on {E.esc(phone)} within one working day.")
               + E.para(f"For anything urgent call {E.esc(C.BRAND['support_phone'])}.", muted=True), "enquiry")
    return {"ok": True, "id": eid}


# ------------------------------------------------------------------ email tools (Admin)
@router.post("/api/admin/email/test")
async def test_email(req: Request, u=Depends(auth)):
    need_staff(u, "ops")
    to = ((await req.json()).get("to") or u.get("email") or "").strip().lower()
    if not mailer.valid(to):
        raise HTTPException(400, "Enter the email address to send the test to")
    E = mailer
    body = (E.para("This is a test email from the admin panel. If you can read it, email is set up correctly.")
            + E.rows([("Server", E.esc(f"{C.SMTP_HOST}:{C.SMTP_PORT} ({C.SMTP_SECURITY})" if C.SMTP_HOST else
                                       "not configured")), ("From", E.esc(C.MAIL_FROM or "—")),
                      ("Sent by", E.esc(u["name"]))]))
    if not E.live():
        E.send(to, f"{C.BRAND['name']} test email", "Email test", body, "test")
        return {"ok": False, "simulated": True,
                "message": "Email is not configured on the server yet, so the test was only saved to the mail log. "
                           "Add SMTP_HOST, SMTP_USER, SMTP_PASS and MAIL_FROM in the server settings."}
    try:
        E.send(to, f"{C.BRAND['name']} test email", "Email test", body, "test", sync=True)
    except Exception as e:
        raise HTTPException(400, f"The mail server refused the email: {str(e)[:200]}")
    audit(u, "email_test", to)
    return {"ok": True, "message": f"Test email sent to {to}"}


@router.get("/api/admin/emails")
def mail_log(u=Depends(auth)):
    need(u, "admin")
    return {"live": mailer.live(), "from": C.MAIL_FROM, "host": C.SMTP_HOST,
            "emails": q("SELECT id, ts, to_addr, subject, kind, status, error FROM mail_log ORDER BY id DESC LIMIT 150")}


@router.get("/api/admin/emails/{mid}", response_class=HTMLResponse)
def mail_preview(mid: int, u=Depends(auth)):
    need(u, "admin")
    m = q("SELECT html FROM mail_log WHERE id=?", (mid,), one=True)
    if not m:
        raise HTTPException(404, "Email not found")
    return HTMLResponse(m["html"], headers={"Content-Security-Policy": "script-src 'none'"})
