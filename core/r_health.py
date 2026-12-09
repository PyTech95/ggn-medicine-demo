"""Smart reports, trends, health tracker, retests, report sharing, doctor consults, wallet and referral, the checkup
finder, the rider's day route and the lab's result entry."""
import html
import json
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse

from . import config as C
from . import geo
from . import health as H
from .auth import auth, digits, need
from .common import IST, ACTIVE, fmt_ts, get_b, notify, notify_role, report_url, today_ist
from .db import audit, jl, now, q, setting, x
from .r_public import own_booking

router = APIRouter()


def patient(u=Depends(auth)):
    need(u, "patient")
    return u


def _member(u, member_id):
    m = H.member_of(u["id"], member_id)
    if not m:
        raise HTTPException(404, "Family member not found")
    return m


def _report_row(b):
    res = q("SELECT flag FROM results WHERE booking_id=?", (b["id"],))
    return {"id": b["id"], "code": b["code"], "patient_name": b["patient_name"], "member_id": b["member_id"],
            "tests": [t.get("name") for t in jl(b["tests"]) or []], "report_at": b["report_at"] or b["delivered_at"],
            "slot_date": b["slot_date"], "lab_id": b["lab_id"],
            "summary": {"total": len(res), "normal": sum(1 for r in res if r["flag"] == "normal"),
                        "borderline": sum(1 for r in res if r["flag"] == "borderline"),
                        "out": sum(1 for r in res if r["flag"] in ("high", "low"))}}


# ------------------------------------------------------------------ patient: health hub
@router.get("/api/patient/health")
def health_home(member_id: int = 0, u=Depends(patient)):
    members = q("SELECT * FROM members WHERE user_id=? ORDER BY CASE relation WHEN 'Self' THEN 0 ELSE 1 END, id",
                (u["id"],))
    m = _member(u, member_id) if member_id else (members[0] if members else None)
    if not m:
        return {"members": [], "member": None, "latest": [], "retests": [], "reports": [], "vitals": {}}
    reports = q("SELECT * FROM bookings WHERE user_id=? AND type='home' AND status='REPORT_READY' AND "
                "(member_id=? OR (member_id IS NULL AND patient_name=?)) ORDER BY COALESCE(report_at, created) DESC "
                "LIMIT 40", (u["id"], m["id"], m["name"]))
    vit = {}
    for k in H.VITALS:
        vit[k] = q("SELECT * FROM vitals WHERE user_id=? AND member_id=? AND kind=? ORDER BY ts DESC LIMIT 60",
                   (u["id"], m["id"], k))[::-1]
    rts = H.retests(u["id"], within_days=30)
    last_lab = q("SELECT lab_id FROM bookings WHERE user_id=? AND type='home' ORDER BY id DESC LIMIT 1", (u["id"],),
                 one=True)
    for r in rts:
        t = H.test_id_for(r["test"], last_lab["lab_id"] if last_lab else None)
        r["test_id"] = t["id"] if t else None
    return {"members": members, "member": m, "latest": H.latest_by_member(u["id"], m["id"]), "retests": rts,
            "reports": [_report_row(b) for b in reports], "vitals": vit, "vital_kinds": H.VITALS,
            "wallet": H.wallet_balance(u["id"])}


@router.get("/api/patient/bookings/{bid}/results")
def smart_report(bid: int, u=Depends(patient)):
    b = own_booking(u, bid)
    res = H.booking_results(bid)
    shares = q("SELECT token, created, expires, views FROM shares WHERE booking_id=? AND revoked=0 AND expires>? "
               "ORDER BY created DESC", (bid, now()))
    consult = q("SELECT * FROM consults WHERE booking_id=? ORDER BY id DESC LIMIT 1", (bid,), one=True)
    lab = q("SELECT name, accreditation FROM labs WHERE id=?", (b["lab_id"],), one=True)
    rts = [r for r in H.retests(u["id"], b["member_id"], within_days=400)
           if any(H.PARAMS[x_["key"]]["group"] == r["group"] for x_ in res)] if res else []
    return {"booking": {"id": b["id"], "code": b["code"], "patient_name": b["patient_name"], "status": b["status"],
                        "member_id": b["member_id"], "tests": [t.get("name") for t in jl(b["tests"]) or []],
                        "report_at": b["report_at"], "collected_at": b["collected_at"], "lab": lab,
                        "report_url": report_url(b), "temps": H.temps(b)},
            "results": res, "summary": H.summary(res), "shares": shares, "consult": consult, "retests": rts}


@router.get("/api/patient/trend")
def trend(key: str, member_id: int = 0, u=Depends(patient)):
    m = _member(u, member_id)
    if key not in H.PARAMS:
        raise HTTPException(404, "Unknown parameter")
    p = H.PARAMS[key]
    return {"key": key, "name": p["name"], "unit": p["unit"], "what": p["what"], "dp": p.get("dp", 1),
            "low": p["low"], "high": p["high"], "member": m["name"], "points": H.trend(u["id"], m["id"], key)}


@router.post("/api/patient/vitals")
async def add_vital(req: Request, u=Depends(patient)):
    b = await req.json()
    m = _member(u, b.get("member_id"))
    kind = b.get("kind")
    if kind not in H.VITALS:
        raise HTTPException(400, "Choose what you measured")
    try:
        v1 = float(b.get("v1"))
        v2 = float(b["v2"]) if H.VITALS[kind].get("two") else None
    except (TypeError, ValueError, KeyError):
        raise HTTPException(400, "Enter the reading as a number" + (" (top and bottom)" if kind == "bp" else ""))
    limits = {"bp": (50, 260), "sugar": (20, 600), "weight": (2, 300), "pulse": (25, 220), "spo2": (50, 100)}[kind]
    if not limits[0] <= v1 <= limits[1] or (v2 is not None and not 30 <= v2 <= 180):
        raise HTTPException(400, "This reading looks unusual. Please check the number")
    if kind == "bp" and v2 >= v1:
        raise HTTPException(400, "The top number (systolic) is usually higher than the bottom number")
    ts = now()
    if b.get("date"):
        try:
            ts = datetime.fromisoformat(str(b["date"])).replace(tzinfo=IST).timestamp()
        except ValueError:
            raise HTTPException(400, "Check the date")
        if ts > now() + 600:
            raise HTTPException(400, "The date cannot be in the future")
    vid = x("INSERT INTO vitals(user_id,member_id,kind,v1,v2,note,ts) VALUES(?,?,?,?,?,?,?)",
            (u["id"], m["id"], kind, v1, v2, (b.get("note") or "")[:60], ts))
    return q("SELECT * FROM vitals WHERE id=?", (vid,), one=True)


@router.delete("/api/patient/vitals/{vid}")
def del_vital(vid: int, u=Depends(patient)):
    x("DELETE FROM vitals WHERE id=? AND user_id=?", (vid, u["id"]))
    return {"ok": True}


# ------------------------------------------------------------------ share with doctor
@router.post("/api/patient/bookings/{bid}/share")
async def share(bid: int, req: Request, u=Depends(patient)):
    b = own_booking(u, bid)
    if b["status"] != "REPORT_READY":
        raise HTTPException(400, "The report is not ready yet")
    try:
        days = int((await req.json()).get("days") or 7)
    except Exception:
        days = 7
    days = max(1, min(30, days))
    if q("SELECT COUNT(*) AS n FROM shares WHERE booking_id=? AND revoked=0 AND expires>?", (bid, now()),
         one=True)["n"] >= 5:
        raise HTTPException(400, "You already have 5 active links for this report. Stop one first.")
    tok = secrets.token_urlsafe(9)
    x("INSERT INTO shares(token,booking_id,user_id,created,expires) VALUES(?,?,?,?,?)",
      (tok, bid, u["id"], now(), now() + days * 86400))
    return {"token": tok, "url": f"/s/{tok}", "expires": now() + days * 86400, "days": days}


@router.post("/api/patient/shares/{tok}/revoke")
def revoke(tok: str, u=Depends(patient)):
    x("UPDATE shares SET revoked=1 WHERE token=? AND user_id=?", (tok, u["id"]))
    return {"ok": True}


def _page(title, body):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,
initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{html.escape(title)}</title><style>
body{{font-family:Inter,Arial,sans-serif;max-width:820px;margin:24px auto;color:#1C2430;padding:0 16px;font-size:14px;line-height:1.45}}
h1{{color:#0E5E6F;margin:0 0 4px;font-size:22px}}h2{{font-size:16px;margin:22px 0 8px}}.muted{{color:#5B6573}}
.box{{border:1px solid #D5DDE3;border-radius:10px;padding:12px 14px;margin:12px 0}}table{{width:100%;border-collapse:collapse}}
td,th{{padding:8px 6px;border-bottom:1px solid #E3E9ED;text-align:left;vertical-align:top}}th{{color:#0E5E6F;font-size:12px}}
.f{{display:inline-block;padding:1px 8px;border-radius:99px;font-size:12px;font-weight:600}}.normal{{background:#E3F4EC;color:#0F6B47}}
.borderline{{background:#FDF1DC;color:#8A5A00}}.high,.low{{background:#FCE4E1;color:#A8261B}}.r{{text-align:right}}
.warn{{background:#FDEEDC;color:#9A3412;padding:8px 12px;border-radius:8px;font-size:13px}}
a.btn,button{{display:inline-block;margin-top:14px;padding:9px 16px;border:0;background:#0E5E6F;color:#fff;border-radius:8px;
font-weight:600;text-decoration:none;font-size:14px}}@media print{{a.btn,button{{display:none}}}}</style></head><body>{body}</body></html>"""


@router.get("/s/{tok}", response_class=HTMLResponse)
def shared_report(tok: str):
    s = q("SELECT * FROM shares WHERE token=?", (tok,), one=True)
    if not s or s["revoked"] or s["expires"] < now():
        return HTMLResponse(_page("Link expired", "<h1>This link has expired</h1><p class='muted'>Ask the patient to "
                                                  "share a new link from the Swansetu app.</p>"), status_code=410)
    b = get_b(s["booking_id"])
    x("UPDATE shares SET views=views+1, last_view=? WHERE token=?", (now(), tok))
    lab = q("SELECT * FROM labs WHERE id=?", (b["lab_id"],), one=True) or {}
    m = q("SELECT * FROM members WHERE id=?", (b["member_id"],), one=True) if b["member_id"] else None
    res = H.booking_results(b["id"])
    e = html.escape
    who = e(b["patient_name"]) + (f" · {m['age']} yrs" if m and m["age"] else "") + \
        (f" · {e(m['gender'])}" if m and m["gender"] else "")
    rows = ""
    for r in res:
        prev = (f"{H.fmt(r['key'], r['prev']['value'])} on {fmt_ts(r['prev']['ts'], '%d %b %Y')}"
                if r["prev"] else "—")
        rows += (f"<tr><td><b>{e(r['name'])}</b></td><td><b>{H.fmt(r['key'], r['value'])}</b> {e(r['unit'])}</td>"
                 f"<td>{e(r['range'])}</td><td><span class='f {r['flag']}'>{r['flag'].title()}</span></td>"
                 f"<td class='muted'>{prev}</td></tr>")
    table = (f"<table><tr><th>Test</th><th>Result</th><th>Lab range</th><th>Flag</th><th>Previous</th></tr>{rows}</table>"
             if res else "<p class='muted'>The lab shared this report as a document only.</p>")
    sm = H.summary(res)
    rurl = report_url(b)
    body = f"""<h1>Lab report · {e(b['code'])}</h1><div class="muted">Shared by the patient through {e(C.BRAND['name'])}.
This link stops working on {fmt_ts(s['expires'], '%d %b %Y')}.</div>
<div class="box"><b>Patient:</b> {who}<br><b>Tests:</b> {e(', '.join(t.get('name') for t in jl(b['tests']) or []))}<br>
<b>Lab:</b> {e(lab.get('name', ''))} {('· ' + e(lab['accreditation'])) if lab.get('accreditation') else ''}<br>
<b>Sample collected:</b> {fmt_ts(b['collected_at'], '%d %b %Y, %I:%M %p') or '—'} · <b>Reported:</b>
{fmt_ts(b['report_at'], '%d %b %Y, %I:%M %p') or '—'}</div>
{f"<p><b>{sm['normal']}</b> of {sm['total']} results in range · <b>{sm['borderline']}</b> borderline · <b>{sm['out']}</b> outside the range</p>" if res else ''}
{table}{f'<a class="btn" href="{e(rurl)}">Open the lab’s report</a> ' if rurl else ''}<button onclick="print()">Print</button>
{'<p class="warn">Demo data: these values are samples, not real results.</p>' if C.DEMO_MODE else ''}"""
    return _page(f"Report {b['code']}", body)


# ------------------------------------------------------------------ doctor consult on a report
@router.post("/api/patient/consults")
async def ask_consult(req: Request, u=Depends(patient)):
    b_ = await req.json()
    bid = int(b_.get("booking_id") or 0)
    bk = own_booking(u, bid) if bid else None
    if bk and bk["status"] != "REPORT_READY":
        raise HTTPException(400, "A free consult is available once the report is ready")
    if bk and q("SELECT id FROM consults WHERE booking_id=? AND status IN ('requested','scheduled')", (bid,), one=True):
        raise HTTPException(400, "A doctor call is already arranged for this report")
    pref = b_.get("pref") or "Any time"
    if pref not in ("Morning (9–12)", "Afternoon (12–4)", "Evening (4–8)", "Any time"):
        pref = "Any time"
    phone = digits(b_.get("phone") or u["phone"])
    if len(phone) != 10:
        raise HTTPException(400, "Enter a 10-digit number the doctor can call")
    n = q("SELECT COUNT(*) AS n FROM consults", one=True)["n"]
    cid = x("INSERT INTO consults(code,user_id,booking_id,member_id,patient_name,phone,pref,question,status,created,"
            "updated) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (f"DC-{2001 + n}", u["id"], bid or None, bk["member_id"] if bk else None,
             bk["patient_name"] if bk else u["name"], phone, pref, (b_.get("question") or "")[:400], "requested",
             now(), now()))
    c = q("SELECT * FROM consults WHERE id=?", (cid,), one=True)
    notify_role("admin", "Doctor call requested", f"{c['code']} · {c['patient_name']}{' · ' + bk['code'] if bk else ''}"
                                                  f" · {pref}", "#/admin/consults", email=True)
    notify(u["id"], "Doctor call requested", f"{c['code']}: we will confirm a time with you shortly ({pref}).",
           f"#/p/r/{bid}" if bid else "#/p/health")
    return c


@router.get("/api/patient/consults")
def my_consults(u=Depends(patient)):
    return q("SELECT * FROM consults WHERE user_id=? ORDER BY id DESC LIMIT 30", (u["id"],))


@router.post("/api/patient/consults/{cid}/cancel")
def cancel_consult(cid: int, u=Depends(patient)):
    c = q("SELECT * FROM consults WHERE id=? AND user_id=?", (cid, u["id"]), one=True)
    if not c or c["status"] not in ("requested", "scheduled"):
        raise HTTPException(400, "This call cannot be cancelled now")
    x("UPDATE consults SET status='cancelled', updated=? WHERE id=?", (now(), cid))
    return {"ok": True}


@router.get("/api/admin/consults")
def admin_consults(u=Depends(auth)):
    need(u, "admin")
    rows = q("SELECT c.*, b.code AS booking_code FROM consults c LEFT JOIN bookings b ON b.id=c.booking_id "
             "ORDER BY CASE c.status WHEN 'requested' THEN 0 WHEN 'scheduled' THEN 1 ELSE 2 END, c.id DESC LIMIT 200")
    for r in rows:
        if r["booking_id"]:
            r["summary"] = H.summary(H.booking_results(r["booking_id"]))
            r["flagged"] = [f"{x_['name']} {H.fmt(x_['key'], x_['value'])} {x_['unit']} ({x_['flag']})"
                            for x_ in H.booking_results(r["booking_id"]) if x_["flag"] != "normal"]
    return rows


@router.post("/api/admin/consults/{cid}")
async def admin_consult_update(cid: int, req: Request, u=Depends(auth)):
    need(u, "admin")
    c = q("SELECT * FROM consults WHERE id=?", (cid,), one=True)
    if not c:
        raise HTTPException(404, "Not found")
    b = await req.json()
    st = b.get("status") or c["status"]
    if st not in ("requested", "scheduled", "done", "cancelled"):
        raise HTTPException(400, "Unknown status")
    doctor = (b.get("doctor") if b.get("doctor") is not None else c["doctor"] or "").strip()[:80]
    slot_ts = c["slot_ts"]
    if b.get("when"):
        try:
            slot_ts = datetime.fromisoformat(str(b["when"])).replace(tzinfo=IST).timestamp()
        except ValueError:
            raise HTTPException(400, "Check the date and time")
    if st == "scheduled" and (not doctor or not slot_ts):
        raise HTTPException(400, "Add the doctor's name and the call time")
    x("UPDATE consults SET status=?, doctor=?, slot_ts=?, notes=?, updated=? WHERE id=?",
      (st, doctor, slot_ts, (b.get("notes") if b.get("notes") is not None else c["notes"] or "")[:400], now(), cid))
    audit(u, "consult", f"{c['code']} → {st}")
    link = f"#/p/r/{c['booking_id']}" if c["booking_id"] else "#/p/health"
    if st == "scheduled" and (st != c["status"] or slot_ts != c["slot_ts"]):
        notify(c["user_id"], "Doctor call scheduled", f"{doctor} will call {c['patient_name']} on "
                                                      f"{fmt_ts(slot_ts, '%d %b at %I:%M %p')} about the report.",
               link, email=True)
    elif st == "done" and c["status"] != "done":
        notify(c["user_id"], "Doctor call completed", f"{c['code']} is closed. "
                                                      f"{('Note: ' + b.get('notes')) if b.get('notes') else ''}", link)
    return q("SELECT * FROM consults WHERE id=?", (cid,), one=True)


# ------------------------------------------------------------------ wallet and referral
@router.get("/api/patient/wallet")
def wallet(u=Depends(patient)):
    me = q("SELECT * FROM users WHERE id=?", (u["id"],), one=True)
    code = H.ref_code(me)
    friends = q("SELECT name, ref_rewarded, created FROM users WHERE referred_by=? ORDER BY id DESC", (u["id"],))
    has_done = q("SELECT id FROM bookings WHERE user_id=? AND type='home' AND status NOT IN ('CANCELLED',"
                 "'PAYMENT_PENDING')", (u["id"],), one=True)
    return {"balance": H.wallet_balance(u["id"]),
            "tx": q("SELECT * FROM wallet_tx WHERE user_id=? ORDER BY ts DESC LIMIT 50", (u["id"],)),
            "ref_code": code, "reward": int(setting("referral_reward")), "welcome": int(setting("referral_welcome")),
            "max_pct": int(setting("wallet_max_pct")),
            "friends": [{"name": f["name"].split(" ")[0], "rewarded": bool(f["ref_rewarded"])} for f in friends],
            "can_apply": not me["referred_by"] and not has_done}


@router.post("/api/patient/wallet/apply-code")
async def apply_code(req: Request, u=Depends(patient)):
    code = ((await req.json()).get("code") or "").strip().upper()
    me = q("SELECT * FROM users WHERE id=?", (u["id"],), one=True)
    if me["referred_by"]:
        raise HTTPException(400, "A referral code is already on your account")
    if q("SELECT id FROM bookings WHERE user_id=? AND type='home' AND status NOT IN ('CANCELLED','PAYMENT_PENDING')",
         (u["id"],), one=True):
        raise HTTPException(400, "Referral codes are for new patients before their first test")
    ref = q("SELECT * FROM users WHERE ref_code=? AND active=1", (code,), one=True)
    if not ref or ref["id"] == u["id"]:
        raise HTTPException(400, "This referral code is not valid")
    x("UPDATE users SET referred_by=? WHERE id=?", (ref["id"], u["id"]))
    amt = int(setting("referral_welcome"))
    H.wallet_add(u["id"], amt, "welcome", f"Welcome credit from {ref['name'].split(' ')[0]}'s invite", code)
    notify(ref["id"], "A friend joined with your code", f"{me['name'].split(' ')[0]} joined. You get "
                                                         f"₹{int(setting('referral_reward'))} when their first sample "
                                                         f"is collected.", "#/p/wallet")
    return {"ok": True, "credit": amt, "balance": H.wallet_balance(u["id"])}


# ------------------------------------------------------------------ checkup finder
@router.post("/api/patient/finder")
async def finder(req: Request, u=Depends(auth)):
    b = await req.json()
    try:
        age = int(b.get("age") or 0)
    except (TypeError, ValueError):
        age = 0
    gender = (b.get("gender") or "").lower()
    cz = set(b.get("concerns") or [])
    lab_id = int(b.get("lab_id") or 0) or (q("SELECT id FROM labs WHERE active=1 ORDER BY id LIMIT 1", one=True) or {}).get("id")
    tests = {t["name"]: t for t in q("SELECT * FROM tests WHERE lab_id=? AND active=1", (lab_id,))}
    picks = []

    def add(name, why):
        t = tests.get(name)
        if t and name not in [p["name"] for p in picks]:
            picks.append({"id": t["id"], "name": name, "price": t["price"], "mrp": t["mrp"], "why": why,
                          "is_package": t["is_package"], "includes": t["includes"], "fasting": t["fasting"]})

    if age >= 60:
        add("Senior Citizen Check", "Covers the checks doctors suggest every year after 60.")
    elif age >= 35 or len(cz) >= 3:
        add("Full Body Check", "A broad yearly check: blood count, sugar, cholesterol, liver, kidney, thyroid and vitamins.")
    else:
        add("Basic Health Check", "A good yearly baseline: blood count, fasting sugar, cholesterol and kidney.")
    if "sugar" in cz:
        add("Diabetes Care", "Family history of diabetes or high sugar: HbA1c shows the 3-month average.")
    if "heart" in cz:
        add("Lipid Profile", "Cholesterol and triglycerides for heart health and blood pressure.")
    if "tired" in cz:
        add("Vitamin D (25-OH)", "Low vitamin D is common and can cause tiredness and body aches.")
        add("Vitamin B12", "Low B12 can cause tiredness and tingling, more often in vegetarians.")
        add("Complete Blood Count (CBC)", "Checks for anaemia, a common cause of tiredness.")
    if "thyroid" in cz or (gender == "female" and age >= 30):
        add("Thyroid Profile (T3, T4, TSH)", "Thyroid problems are common, especially in women.")
    if "liver" in cz:
        add("Liver Function Test", "Alcohol, fatty liver or medicines that affect the liver.")
    if "fever" in cz:
        add("Complete Blood Count (CBC)", "Fever: a blood count is the first test doctors usually ask for.")
        add("C-Reactive Protein (CRP)", "Shows inflammation or infection.")
        add("Dengue NS1 Antigen", "During the monsoon, fever with body ache: an early dengue test.")
    return {"lab_id": lab_id, "picks": picks[:5],
            "note": "This is general guidance to help you choose, not medical advice. Your doctor may suggest "
                    "different tests."}


# ------------------------------------------------------------------ lab: enter result values
def _lab(u=Depends(auth)):
    need(u, "lab")
    return u


@router.get("/api/lab/bookings/{bid}/params")
def lab_params(bid: int, u=Depends(_lab)):
    b = own_booking(u, bid)
    keys = H.params_for_tests(jl(b["tests"]) or [])
    have = {r["key"]: r for r in q("SELECT * FROM results WHERE booking_id=?", (bid,))}
    m = q("SELECT age, gender FROM members WHERE id=?", (b["member_id"],), one=True) if b["member_id"] else None
    return {"code": b["code"], "patient_name": b["patient_name"], "age": m["age"] if m else None,
            "gender": m["gender"] if m else "", "demo": C.DEMO_MODE,
            "params": [{"key": k, "name": H.PARAMS[k]["name"], "unit": H.PARAMS[k]["unit"],
                        "low": have[k]["low"] if k in have else H.PARAMS[k]["low"],
                        "high": have[k]["high"] if k in have else H.PARAMS[k]["high"],
                        "value": have[k]["value"] if k in have else None, "dp": H.PARAMS[k].get("dp", 1)}
                       for k in keys]}


@router.post("/api/lab/bookings/{bid}/results")
async def lab_results(bid: int, req: Request, u=Depends(_lab)):
    b = own_booking(u, bid)
    if b["status"] not in ("DELIVERED", "REPORT_READY") or b["type"] != "home":
        raise HTTPException(400, "Results can be entered after the sample is received")
    rows = (await req.json()).get("results") or []
    allowed = set(H.params_for_tests(jl(b["tests"]) or []))
    rows = [r for r in rows if r.get("key") in allowed]
    for r in rows:
        if r.get("value") in (None, ""):
            continue
        try:
            v = float(r["value"])
        except (TypeError, ValueError):
            raise HTTPException(400, f"{H.PARAMS[r['key']]['name']}: enter a number")
        if v < 0 or v > 100000:
            raise HTTPException(400, f"{H.PARAMS[r['key']]['name']}: check the value")
    n = H.save_results(b, rows)
    if b["status"] == "REPORT_READY" and n:
        notify(b["user_id"], "Report updated", f"The lab updated the results for {b['code']}.", f"#/p/r/{bid}")
    return {"ok": True, "saved": n}


# ------------------------------------------------------------------ rider: the day's route
def _rider(u=Depends(auth)):
    need(u, "rider")
    r = q("SELECT * FROM riders WHERE id=?", (u["rider_id"],), one=True)
    if not r:
        raise HTTPException(403, "Rider profile not found")
    return r


def _slot_start(b):
    s = (b.get("slot") or "").split("–")[0]
    return s if ":" in s else "00:00"


@router.get("/api/rider/route")
def rider_route(r=Depends(_rider)):
    jobs = q(f"SELECT * FROM bookings WHERE rider_id=? AND status IN ({','.join('?' * len(ACTIVE))})",
             (r["id"], *ACTIVE))
    today = today_ist().isoformat()
    stops = []
    for b in jobs:
        if b["slot_date"] and b["slot_date"] > today:
            continue
        lab = q("SELECT name, lat, lng FROM labs WHERE id=?", (b["lab_id"],), one=True) if b["lab_id"] else None
        if b["status"] in ("COLLECTED", "TO_LAB") and lab and b["type"] in ("home", "transport"):
            stops.append(dict(id=b["id"], code=b["code"], kind="lab", name=lab["name"], lat=lab["lat"], lng=lab["lng"],
                              when="Deadline " + fmt_ts(b["sla_deadline"], "%I:%M %p") if b["sla_deadline"] else "",
                              order="00:00", detail=f"Hand over box {b['box_id'] or ''}"))
        elif b["type"] == "delivery" and b["status"] in ("COLLECTED", "OUT_FOR_DELIVERY", "AT_DROP", "FAILED"):
            stops.append(dict(id=b["id"], code=b["code"], kind="drop", name=b["drop_name"], lat=b["drop_lat"],
                              lng=b["drop_lng"], when=b["slot"] or "", order="00:00",
                              detail=(b["drop_addr"] or "")[:60]))
        else:
            stops.append(dict(id=b["id"], code=b["code"], kind="visit" if b["type"] == "home" else "pickup",
                              name=b["patient_name"] if b["type"] == "home" else b["pickup_name"], lat=b["lat"],
                              lng=b["lng"], when=b["slot"] or "", order=_slot_start(b),
                              detail=f"{b['sector'] or ''} · {len(jl(b['tests']) or [])} test(s)" if b["type"] == "home"
                              else (b["addr"] or "")[:60]))
    # urgent drops first (they carry samples or parcels), then visits by slot; nearest-next inside each slot
    pos = (r["lat"], r["lng"])
    ordered, total = [], 0.0
    for key in sorted({s["order"] for s in stops}):
        group = [s for s in stops if s["order"] == key and s["lat"] is not None]
        while group:
            nxt = min(group, key=lambda s: geo.hav(pos[0], pos[1], s["lat"], s["lng"]))
            d = geo.hav(pos[0], pos[1], nxt["lat"], nxt["lng"]) * 1.3   # road factor
            nxt["km"] = round(d, 1)
            total += d
            ordered.append(nxt)
            pos = (nxt["lat"], nxt["lng"])
            group.remove(nxt)
    url = None
    if ordered:
        pts = [f"{s['lat']:.5f},{s['lng']:.5f}" for s in ordered[:10]]
        url = (f"https://www.google.com/maps/dir/?api=1&origin={r['lat']:.5f},{r['lng']:.5f}&destination={pts[-1]}"
               + (f"&waypoints={'|'.join(pts[:-1])}" if len(pts) > 1 else "") + "&travelmode=driving")
    return {"stops": ordered, "total_km": round(total, 1), "minutes": round(total / 22 * 60), "maps_url": url}


# ------------------------------------------------------------------ admin insights for care and growth
def care_insights(start):
    res = q("SELECT key, name, flag FROM results WHERE ts>=?", (start,))
    by = {}
    for r in res:
        d = by.setdefault(r["key"], {"key": r["key"], "name": r["name"], "n": 0, "out": 0})
        d["n"] += 1
        d["out"] += r["flag"] != "normal"
    common = sorted([d for d in by.values() if d["n"] >= 3], key=lambda d: -d["out"] / d["n"])[:8]
    for d in common:
        d["pct"] = round(100 * d["out"] / d["n"])
    due = 0
    for u in q("SELECT DISTINCT user_id FROM results WHERE user_id IS NOT NULL"):
        due += len(H.retests(u["user_id"], within_days=30))
    cons = {r["status"]: r["n"] for r in q("SELECT status, COUNT(*) AS n FROM consults GROUP BY status")}
    labs = []
    for l in q("SELECT id, name FROM labs"):
        bs = q("SELECT * FROM bookings WHERE type='home' AND lab_id=? AND created>=? AND status!='CANCELLED'",
               (l["id"], start))
        recv = [b for b in bs if b["delivered_at"] and b["collected_at"]]
        rep = [b for b in recv if b["report_at"]]
        rej = [b for b in bs if b["status"] == "SAMPLE_REJECTED"]
        rated = [b["rating"] for b in bs if b["rating"]]
        temps = [t for b in bs for t in H.temps(b)]
        labs.append({"name": l["name"], "samples": len(recv),
                     "to_lab_min": round(sum((b["delivered_at"] - b["collected_at"]) / 60 for b in recv) / len(recv))
                     if recv else None,
                     "report_h": round(sum(max(0, b["report_at"] - b["delivered_at"]) / 3600 for b in rep) / len(rep), 1)
                     if rep else None,
                     "on_time_pct": round(100 * sum(1 for b in recv if not b["sla_deadline"] or
                                                    b["delivered_at"] <= b["sla_deadline"]) / len(recv)) if recv else None,
                     "rejected_pct": round(100 * len(rej) / len(bs)) if bs else None,
                     "rating": round(sum(rated) / len(rated), 1) if rated else None,
                     "temp_out": sum(1 for t in temps if t.get("out"))})
    wal = q("SELECT kind, COALESCE(SUM(amount),0) AS a, COUNT(*) AS n FROM wallet_tx WHERE ts>=? GROUP BY kind", (start,))
    return {"common_out": common, "retests_due": due, "consults": cons, "labs": labs,
            "shares": q("SELECT COUNT(*) AS n FROM shares WHERE created>=?", (start,), one=True)["n"],
            "vitals_users": q("SELECT COUNT(DISTINCT user_id) AS n FROM vitals WHERE ts>=?", (start,), one=True)["n"],
            "referrals": {"joined": q("SELECT COUNT(*) AS n FROM users WHERE referred_by IS NOT NULL", one=True)["n"],
                          "converted": q("SELECT COUNT(*) AS n FROM users WHERE ref_rewarded=1", one=True)["n"]},
            "wallet": {w["kind"]: {"amount": w["a"], "n": w["n"]} for w in wal}}
