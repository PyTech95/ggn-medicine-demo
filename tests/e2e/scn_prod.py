"""The live service (DEMO_MODE=0), as it will run next week: no demo logins, no simulated riders, no pretend calls,
no sample reports. Real phone locations decide the geo-checks, and nobody is stuck when a pin or GPS is off.

Accounts are made the way they will be in production: the Super Admin sets a password at the server, partners sign up
and are approved, riders get a password from Admin. The passwords here are test values for this throw-away server."""
import re

import requests

from flows import booking, geo_alerts, riders, tap_arrive, wait_state
from lib import Actor, expect, problem, step

ADMIN_P, REVIEW, REVIEW_OTP = "9711100001", "9000000001", "246810"
PW = "Owner#Pass1"
LAB_P, DIST_P, COL_P, LOG_P = "9711100101", "9711100201", "9711100401", "9711100402"
SERVER = {"demo": False, "env": {"SHOW_DUMMY_OTP": "0", "SEED_CATALOG": "0", "ADMIN_PHONE": ADMIN_P,
                                 "ADMIN_EMAIL": "owner@swansetu.test", "ADMIN_NAME": "Owner",
                                 "SUPPORT_PHONE": "+91 98100 12345", "SUPPORT_EMAIL": "care@swansetu.test",
                                 "TEST_OTP_PHONES": REVIEW, "TEST_OTP": REVIEW_OTP}}
HOME = (28.4441, 77.0668)          # the patient's house
LABLOC = (28.4512, 77.0702)
WH = (28.4390, 77.0420)            # distributor's warehouse
CUST = (28.4600, 77.0550)          # distributor's customer
DEMO_WORDS = re.compile(r"\b(demo|simulated|simulation|fast-forward|sample report|dummy)\b", re.I)


def before_start(srv):
    r = srv.manage("admin", "--name", "Owner", "--phone", ADMIN_P, "--email", "owner@swansetu.test", stdin=f"{PW}\n{PW}\n")
    if r.returncode:
        problem("setup", "server", "could not set the Super Admin password: " + (r.stderr or r.stdout)[-300:])
    srv.manage("reviewer", "--phone", REVIEW)


def pw_login(srv, ident, pw, door=None):
    body = {"ident": ident, "password": pw}
    if door:
        body["door"] = door
    r = requests.post(srv.B + "/api/auth/password-login", json=body)
    if not r.ok:
        problem("setup", ident, f"password login failed: {r.status_code} {r.text[:200]}")
        return None
    srv.toks[ident] = r.json()["token"]
    return r.json()["token"]


def no_demo_words(a, label):
    t = a.check_screen(label)
    m = DEMO_WORDS.search(t)
    if m:
        s = max(0, m.start() - 70)
        problem("demo-wording", a.name, f"{label}: the live service shows “…{t[s:m.end() + 50]}…”")
    return t


def move(a, lat, lng, wait=12500):
    """The person carries the phone here; the app reports it (at most every 10 seconds)."""
    a.c.set_geolocation({"latitude": lat, "longitude": lng, "accuracy": 9})
    a.wait(wait)


def run(srv, br):
    A = lambda m, p, **kw: srv.api(m, p, token=srv.toks[ADMIN_P], **kw)
    step("live site: home page, app and staff door open; no demo logins or sample figures")
    for path in ("/", "/app", "/admin", "/healthz"):
        r = requests.get(srv.B + path)
        expect(r.status_code == 200, "site", f"{path} → {r.status_code}")
    cfg = requests.get(srv.B + "/api/config").json()
    expect(cfg["demo"] is False and requests.get(srv.B + "/api/demo/accounts").json() == [], "site", "demo shortcuts are open on the live service")
    v = Actor(srv, br, "visitor", login=False)
    v.wait(1500)
    no_demo_words(v, "app start screen")
    v.go("#/login", 1500)
    no_demo_words(v, "login screen")
    v.close()
    w = Actor(srv, br, "visitor (site)", url="/", login=False, desk=True)
    w.wait(1500)
    no_demo_words(w, "home page")
    w.close()

    step("go-live set-up: Super Admin at /admin, lab and distributor sign up and are approved, riders get passwords")
    if not pw_login(srv, ADMIN_P, PW, "staff"):
        return
    made = {}
    for kind, org, phone, loc in (("lab", "City Diagnostics", LAB_P, LABLOC), ("distributor", "Shree Med Distributors", DIST_P, WH)):
        r = requests.post(srv.B + "/api/partner/apply", json={"kind": kind, "org": org, "contact": "Owner", "phone": phone,
                                                              "address": "Gurugram", "lat": loc[0], "lng": loc[1], "licence": "DL-1"})
        expect(r.ok, "site", f"{kind} sign-up refused: {r.text[:200]}")
        sid = next(s["id"] for s in A("GET", "/api/admin/signups")["pending"] if s["org"] == org)
        out = A("POST", f"/api/admin/signups/{sid}/approve", json={"login_by": "phone"})
        made[kind] = out
        pw_login(srv, phone, out["password"])
    lab_id = srv.sql("SELECT id FROM labs WHERE name='City Diagnostics'")[0]["id"]
    for name, phone, skill in (("Rohit Kumar", COL_P, "collector"), ("Imran Khan", LOG_P, "transport")):
        rr = A("POST", "/api/admin/riders", json={"name": name, "phone": phone, "skill": skill, "vehicle_no": "HR26 AB 1234", "rate": 10, "per_job": 20})
        uid = srv.sql("SELECT id FROM users WHERE rider_id=?", (rr["id"],))[0]["id"]
        pw = A("POST", f"/api/admin/users/{uid}/password")["password"]
        pw_login(srv, phone, pw)
    g = srv.sql("SELECT gps_mode FROM riders")
    v = requests.post(srv.B + "/api/auth/verify-otp", json={"ident": REVIEW, "otp": REVIEW_OTP})
    if not v.ok:
        requests.post(srv.B + "/api/auth/request-otp", json={"ident": REVIEW})
        v = requests.post(srv.B + "/api/auth/verify-otp", json={"ident": REVIEW, "otp": REVIEW_OTP})
    expect(v.ok, "patient", f"patient login failed: {v.text[:200]}")
    srv.toks[REVIEW] = v.json()["token"]
    P = lambda m, p, **kw: srv.api(m, p, token=srv.toks[REVIEW], **kw)
    addr = P("POST", "/api/patient/addresses", json={"label": "Home", "house": "H 12, Sector 45", "lat": HOME[0], "lng": HOME[1]})
    home = P("GET", "/api/patient/home")
    tid = next(t["id"] for t in requests.get(srv.B + f"/api/labs/{lab_id}/tests").json() if not t.get("is_package"))

    step("riders go on duty from their phones: the server uses the phone's position and never moves a rider itself")
    col = Actor(srv, br, "collector (Rohit)", COL_P, at=(28.4480, 77.0600))
    col.go("#/r", 2500)
    no_demo_words(col, "rider home")
    col.click("button:has-text(\"On duty\")", 2500)
    col.wait(11000)
    rr = srv.sql("SELECT * FROM riders WHERE phone=?", (COL_P,))[0]
    expect(rr["status"] == "available" and rr["gps_mode"] == "device" and abs(rr["lat"] - 28.4480) < 1e-4, col.name,
           f"on duty: status {rr['status']} gps {rr['gps_mode']} at {rr['lat']},{rr['lng']}")

    step("patient books (cash at the door: no online payment on day one)")
    slots = [s for s in requests.get(srv.B + "/api/slots", params={"date": cfg["today"], "zone": addr["zone_id"]}).json() if not s["full"] and not s["past"]]
    b = P("POST", "/api/bookings", json={"member_id": home["members"][0]["id"], "address_id": addr["id"], "lab_id": lab_id,
                                         "test_ids": [tid], "date": cfg["today"], "slot": slots[0]["slot"],
                                         "contact_main": REVIEW, "pay_method": "cash"})
    bid = b["id"]
    pt = Actor(srv, br, "patient", REVIEW)
    pt.go(f"#/p/b/{bid}", 3500)
    no_demo_words(pt, "patient booking")
    col.wait(3000)
    expect(col.has("Accept"), col.name, "the offer did not reach the rider: " + col.text("#rh")[:300])
    col.click(f"[onclick=\"offer({bid},'accept')\"]", 2000)
    expect(booking(srv, bid)["status"] == "ASSIGNED", col.name, f"accept: {booking(srv, bid)['status']}")

    step("confirming the visit without a call line: no pretend call; the rider asks the office, Admin confirms")
    col.go(f"#/r/j/{bid}", 3500)
    js = no_demo_words(col, "rider job")
    expect("not connected yet" in js and "Ask the office to call the patient" in js and "(masked)" not in js, col.name, "the rider is offered a call that cannot be placed: " + col.text("#jstep")[:300])
    api_view = srv.api("GET", f"/api/bookings/{bid}", token=srv.toks[COL_P])
    expect("contact_main" not in api_view and REVIEW not in str(api_view), col.name, "the patient's phone number is sent to the rider's app")
    r = requests.post(srv.B + "/api/calls/connect", headers={"Authorization": "Bearer " + srv.toks[COL_P]}, json={"booking_id": bid, "target": "main"})
    expect(r.status_code == 400 and "not connected" in r.text, col.name, f"a call that cannot be placed was accepted: {r.status_code} {r.text[:120]}")
    expect(not pt.has("Call (masked)") and pt.has("#bmsg"), "patient", "the patient is offered a masked call that does not exist, or has no chat with the collector: " + pt.text("#bact")[:200])
    col.click("Ask the office to call the patient", 2500)
    expect(col.has("office has been asked"), col.name, "the rider is not told the office was asked")
    ad = Actor(srv, br, "admin", ADMIN_P, desk=True, url="/admin")
    ad.go("#/admin", 4500)
    no_demo_words(ad, "admin live operations")
    row = ad.text(f".alert:has-text(\"{b['code']}\")")
    expect("call the patient" in row and REVIEW in row, "admin", "Admin is not asked to call the patient, with the number: " + row[:200])
    ad.click(f".alert:has-text(\"{b['code']}\") >> button:has-text(\"Reached\")", 2500)
    wait_state(srv, bid, "CONFIRMED", 8, "admin")
    col.wait(3200)

    step("rider rides: his position changes only when his phone moves; ‘Arrive’ opens at the door")
    col.click("button:has-text(\"Start trip\")", 3000)
    p0 = srv.sql("SELECT lat, lng FROM riders WHERE phone=?", (COL_P,))[0]
    col.wait(7000)
    p1 = srv.sql("SELECT lat, lng FROM riders WHERE phone=?", (COL_P,))[0]
    expect(p0 == p1, "server", f"the server moved the rider by itself on the live service: {p0} → {p1}")
    expect(col.p.locator("#arrbtn").first.is_disabled() and col.has("I am at the place, but this is locked"), col.name, "far from the house: Arrive should be locked, with a way out: " + col.text("#jstep")[:200])
    js = no_demo_words(col, "rider on the way")
    move(col, HOME[0] + 0.0003, HOME[1])
    expect(col.p.locator("#arrbtn").first.is_enabled(), col.name, "at the house the phone's position did not unlock Arrive: " + col.text("#jlive") + " | " + col.text("#jstep")[:100])
    col.click("#arrbtn", 3000)
    wait_state(srv, bid, "ARRIVED", 8, col.name)
    js = no_demo_words(col, "rider at the door")
    code = booking(srv, bid)["verify_code"]
    expect(code not in js, col.name, "the patient's code is shown to the rider on the live service")
    pt.wait(3500)
    expect(code in pt.text(".codebox"), "patient", "the door code is not on the patient's screen")
    col.fill("#vcode", code)
    col.click("button:has-text(\"Verify\")", 3000)
    expect(not col.has("Use next demo box label"), col.name, "the demo box-label button is on the live service")
    col.fill("#boxid", "bx-9001")
    col.fill("#tempc", "5.8")
    col.upload("#photo")
    col.p.check("#cash")
    col.click("button:has-text(\"Sample collected\")", 3200)
    bb = wait_state(srv, bid, "COLLECTED", 8, col.name)
    expect(bb["box_id"] == "BX-9001", col.name, f"box id stored as {bb['box_id']}")
    col.click("button:has-text(\"Start to lab\")", 3000)
    bb = wait_state(srv, bid, "TO_LAB", 8, col.name)
    no_demo_words(col, "rider to the lab")

    step("lab: receives with the OTP even though the rider's GPS still shows the patient's street; Admin is told; no sample report")
    lab = Actor(srv, br, "lab", LAB_P, desk=True)
    lab.go("#/lab/receive", 3000)
    lt = no_demo_words(lab, "lab receive")
    expect(bb["handover_otp"] not in lt, "lab", "the rider's OTP is shown to the lab on the live service")
    n = len([a for a in srv.api("GET", "/api/admin/dashboard", token=srv.toks[ADMIN_P])["alerts"] if a["kind"] == "geo"])
    lab.fill("#rbox", "BX-9001")
    lab.fill("#rotp", bb["handover_otp"])
    lab.fill("#rtubes", bb["tubes"])
    lab.fill("#rtemp", "6")
    lab.click("button:has-text(\"Confirm receipt\")", 2500)
    bb = wait_state(srv, bid, "DELIVERED", 8, "lab")
    n2 = len([a for a in srv.api("GET", "/api/admin/dashboard", token=srv.toks[ADMIN_P])["alerts"] if a["kind"] == "geo"])
    expect(n2 == n + 1, "admin", "Admin was not told that the lab received a box while the rider's phone showed him elsewhere")
    expect(bb["rider_pay"] > 0, "money", "rider pay not computed on the live service")
    lab.go("#/lab/samples", 3200)
    lab.click("button:has-text(\"Report pending\")", 700)
    lab.click(f"tr:has-text(\"{b['code']}\") >> button:has-text(\"Upload report\")", 1500)
    mt = no_demo_words(lab, "lab report dialog")
    expect(not lab.has("#rsamp") and "Fill sample values" not in mt, "lab", "the sample report or sample values are offered on the live service")
    r = requests.post(srv.B + f"/api/lab/bookings/{bid}/report", headers={"Authorization": "Bearer " + srv.toks[LAB_P]}, data={"sample": "1"})
    expect(r.status_code == 400, "lab", f"the live service accepted a sample report for a real patient: {r.status_code}")
    lab.js("() => document.querySelectorAll('.rtbl tbody tr').forEach(tr => { const f = tr.querySelectorAll('input'); f[0].value = f[2].value || 1; })")
    lab.upload("#rfile")
    lab.click("#rup", 2800)
    wait_state(srv, bid, "REPORT_READY", 8, "lab")
    pt.wait(3500)
    pt.click("Open smart report", 2500)
    no_demo_words(pt, "smart report")
    lab.close()
    pt.close()

    step("a wrong map pin: the rider at the door says so, the step opens, Admin gets an alert")
    b2 = P("POST", "/api/bookings", json={"member_id": home["members"][0]["id"], "address_id": addr["id"], "lab_id": lab_id,
                                          "test_ids": [tid], "date": cfg["today"], "slot": slots[-1]["slot"],
                                          "contact_main": REVIEW, "pay_method": "cash"})
    col.go("#/r", 4000)
    col.click(f"[onclick=\"offer({b2['id']},'accept')\"]", 2000)
    P("POST", f"/api/bookings/{b2['id']}/confirm-availability")
    col.go(f"#/r/j/{b2['id']}", 3500)
    col.click("button:has-text(\"Start trip\")", 3000)
    move(col, HOME[0] + 0.0080, HOME[1])            # about 900 m from the pin
    expect(col.p.locator("#arrbtn").first.is_disabled(), col.name, "900 m away, Arrive should be locked")
    n = len([a for a in srv.api("GET", "/api/admin/dashboard", token=srv.toks[ADMIN_P])["alerts"] if a["kind"] == "geo"])
    col.click("I am at the place, but this is locked", 900)
    expect("m from" in col.text(".mbox") or "km from" in col.text(".mbox"), col.name, "the question does not say how far the phone is: " + col.text(".mbox")[:200])
    col.click("#cbyes", 3000)
    wait_state(srv, b2["id"], "ARRIVED", 8, col.name)
    expect(col.has("Verify at the door"), col.name, "after ‘I am here’ the next step did not open: " + col.text("#jstep")[:200])
    ad.go("#/admin", 4500)
    row = ad.text(f".alert:has-text(\"{b2['code']}\")")
    expect("marked" in row and "from the place" in row, "admin", "Admin's alert for the wrong pin is missing: " + row[:200])
    P("POST", f"/api/bookings/{b2['id']}/cancel", json={"reason": "test"})
    col.close()
    srv.api("POST", "/api/rider/duty", token=srv.toks[COL_P], json={"status": "offline"})

    step("distributor on the live service: the customer's OTP is in the order with a WhatsApp button; delivery with real GPS")
    lg = Actor(srv, br, "logistics rider (Imran)", LOG_P, at=(WH[0] + 0.004, WH[1]))
    lg.go("#/r", 2500)
    lg.click("button:has-text(\"On duty\")", 2500)
    lg.wait(11000)
    d = Actor(srv, br, "distributor", DIST_P, desk=True)
    D = lambda m, p, **kw: srv.api(m, p, token=srv.toks[DIST_P], **kw)
    rc = D("POST", "/api/dist/recipients", json={"name": "Sai Medicos", "phone": "9812345670", "address": "Sector 30", "lat": CUST[0], "lng": CUST[1]})
    d.go("#/dist/new", 2500)
    nt = no_demo_words(d, "distributor new order")
    expect("send the customer its delivery OTP" in nt, "distributor", "the new-order page still promises an SMS that is not connected")
    d.p.select_option("#orc", value=str(rc["id"]))
    d.fill("#olines .oline input >> nth=0", "Paracetamol 650 mg")
    d.fill("#olines .oline input >> nth=1", "5")
    d.fill("#oinv", "SMD/1")
    d.click("button:has-text(\"Create order\")", 3200)
    o = srv.sql("SELECT * FROM bookings WHERE invoice_no='SMD/1'")[0]
    mt = no_demo_words(d, "distributor order")
    expect(o["pod_otp"] in d.text(".mbox") and "has not received this by SMS" in d.text(".mbox") and d.has(".mbox a[href*=\"wa.me\"]"), "distributor",
           "on the live service the distributor cannot pass the delivery OTP to the customer: " + d.text(".mbox")[:300])
    d.js("closeModal()")
    lg.wait(4000)
    expect(lg.has("Accept"), lg.name, "the delivery offer did not reach the logistics rider: " + lg.text("#rh")[:300])
    lg.click(f"[onclick=\"offer({o['id']},'accept')\"]", 2000)
    lg.go(f"#/r/j/{o['id']}", 3500)
    lg.click("button:has-text(\"Start trip\")", 3000)
    move(lg, WH[0], WH[1])
    lg.click("#arrbtn", 3000)
    lg.click("button:has-text(\"Picked up\")", 3000)
    wait_state(srv, o["id"], "OUT_FOR_DELIVERY", 8, lg.name)
    move(lg, CUST[0], CUST[1])
    lg.click("#arrbtn", 3000)
    jt = no_demo_words(lg, "rider at the customer")
    expect(o["pod_otp"] not in jt, lg.name, "the customer's OTP is shown to the rider on the live service")
    lg.fill("#podotp", o["pod_otp"])
    lg.fill("#podname", "Counter")
    lg.click("button:has-text(\"Delivered\")", 3200)
    wait_state(srv, o["id"], "DELIVERED", 8, lg.name)
    d.go("#/dist/orders", 4500)
    d.click("button:has-text(\"Delivered\")", 800)
    expect(d.has(o["code"]), "distributor", "the delivered order is not in the distributor's list")
    no_demo_words(d, "distributor deliveries")
    lg.close()
    d.close()

    step("admin on the live service: every tab opens clean; direct calls can be switched on in Settings")
    for tab in ("bookings", "riders", "partners", "finance", "analytics", "settings", "zones", "meds", "field", "signups", "support"):
        ad.go(f"#/admin/{tab}", 3200)
        t = ad.check_screen("admin " + tab)
        if tab != "settings":            # Settings lists which services are still simulated: that is its job
            m = DEMO_WORDS.search(t)
            if m:
                problem("demo-wording", "admin", f"{tab}: “…{t[max(0, m.start() - 60):m.end() + 40]}…”")
    ad.go("#/admin/settings", 3500)
    ad.p.check("#s_direct_calls")
    ad.click("button:has-text(\"Save settings\")", 2500)
    expect(srv.sql("SELECT value FROM settings WHERE key='direct_calls'")[0]["value"] in ("1", "1.0"), "admin", "direct calls setting not saved")
    b3 = P("POST", "/api/bookings", json={"member_id": home["members"][0]["id"], "address_id": addr["id"], "lab_id": lab_id,
                                          "test_ids": [tid], "date": cfg["today"], "slot": slots[-1]["slot"],
                                          "contact_main": REVIEW, "pay_method": "cash"})
    srv.api("POST", f"/api/admin/bookings/{b3['id']}/assign", token=srv.toks[ADMIN_P], json={"rider_id": srv.sql("SELECT id FROM riders WHERE phone=?", (COL_P,))[0]["id"]})
    col = Actor(srv, br, "collector (Rohit)", COL_P, at=HOME)
    col.go(f"#/r/j/{b3['id']}", 3500)
    href = col.js("() => (document.querySelector('#jstep a[href^=\"tel:\"]')||{}).href") or ""
    expect(REVIEW in href and col.has("Patient confirmed"), col.name, "with direct calls on, the rider has no number to dial or no way to record the result: " + col.text("#jstep")[:300])
    col.click("button:has-text(\"Patient confirmed\")", 3000)
    expect(booking(srv, b3["id"])["status"] == "CONFIRMED", col.name, "‘Patient confirmed’ after a direct call did not confirm the visit")
    ev = [e["text"] for e in srv.sql("SELECT text FROM events WHERE booking_id=?", (b3["id"],))]
    expect(any(t.startswith("Call to main number") for t in ev) and not any("Masked" in t for t in ev), "admin", f"the job log calls a direct call ‘masked’: {ev}")
    col.close()
    ad.close()
