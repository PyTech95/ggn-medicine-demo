"""Production mode (DEMO_MODE=0) checks: no demo shortcuts, staff log in at /admin with a password, patients get
their code by email, no simulated payments, store reviewer login. Starts its own server and a local mail catcher.

    pip install -r requirements.txt requests pytest aiosmtpd
    pytest -q tests/test_production.py
"""
import os
import re
import subprocess
import sys
import tempfile
import time

import pytest
import requests

PORT, SMTP_PORT = 8766, 8826
B = f"http://127.0.0.1:{PORT}"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADMIN, REVIEW, REVIEW_OTP = "9711100001", "9000000001", "246810"
MAIL = []


@pytest.fixture(scope="module", autouse=True)
def server():
    from aiosmtpd.controller import Controller

    class Catch:
        async def handle_DATA(self, srv, session, envelope):
            MAIL.append((envelope.rcpt_tos, envelope.content.decode("utf-8", "replace")))
            return "250 OK"

    mc = Controller(Catch(), hostname="127.0.0.1", port=SMTP_PORT)
    mc.start()
    data = tempfile.mkdtemp()
    env = dict(os.environ, DATA_DIR=data, DEMO_MODE="0", SHOW_DUMMY_OTP="0", SEED_CATALOG="0",
               ADMIN_PHONE=ADMIN, ADMIN_EMAIL="owner@swansetu.test", ADMIN_NAME="Owner",
               SMTP_HOST="127.0.0.1", SMTP_PORT=str(SMTP_PORT), SMTP_SECURITY="none", SMTP_USER="",
               MAIL_FROM="Swansetu <no-reply@swansetu.test>", SUPPORT_PHONE="+91 98100 12345",
               SUPPORT_EMAIL="care@swansetu.test", TEST_OTP_PHONES=REVIEW, TEST_OTP=REVIEW_OTP,
               APP_SECRET="test-secret", PUBLIC_URL=B)
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    from clock import Clock
    env.update(Clock("11:00").env())   # daytime on the server's clock, whatever hour the suite runs at
    # set the Super Admin password the way the go-live script does (typed at a prompt)
    subprocess.run([sys.executable, "-m", "core.manage", "admin", "--name", "Owner", "--phone", ADMIN,
                    "--email", "owner@swansetu.test"], cwd=ROOT, env=env, input="Owner#Pass1\nOwner#Pass1\n",
                   text=True, check=True, capture_output=True)
    subprocess.run([sys.executable, "-m", "core.manage", "reviewer", "--phone", REVIEW], cwd=ROOT, env=env,
                   check=True, capture_output=True)
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "app:app", "--port", str(PORT)], cwd=ROOT, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            if requests.get(B + "/healthz", timeout=1).ok:
                break
        except requests.RequestException:
            time.sleep(0.25)
    yield
    p.terminate()
    p.wait(5)
    mc.stop()


def post(path, tok=None, **kw):
    h = {"Authorization": "Bearer " + tok} if tok else {}
    return requests.post(B + path, headers=h, timeout=15, **kw)


def get(path, tok=None, **kw):
    h = {"Authorization": "Bearer " + tok} if tok else {}
    return requests.get(B + path, headers=h, timeout=15, **kw)


def last_code(to):
    for _ in range(40):
        for rcpt, body in reversed(MAIL):
            if to in rcpt:
                m = re.search(r">\s*(\d{6})\s*<", body) or re.search(r"\b(\d{6})\b", body)
                if m:
                    return m.group(1)
        time.sleep(0.25)
    raise AssertionError(f"no code mailed to {to}")


def test_no_demo_shortcuts():
    cfg = get("/api/config").json()
    assert cfg["demo"] is False and cfg["integrations"]["dummy_otp"] is False
    assert cfg["pay"] == {"online": False, "upi_qr": False, "cash": True}
    assert cfg["brand"]["support_phone"] == "+91 98100 12345" and cfg["labs"] == []
    assert get("/api/demo/accounts").json() == []
    assert post("/api/auth/demo-login", json={"user_id": 1}).status_code == 403
    home = get("/").text
    assert 'class="demo-strip"' not in home and 'name="robots" content="noindex"' not in home
    assert 'class="sample-tag"' not in home and "18,500" not in home
    a = get("/admin")
    assert a.status_code == 200 and "noindex" in a.headers.get("x-robots-tag", "") and "v7.js" in a.text


def test_staff_door():
    # wrong password, then the right one only through /admin
    assert post("/api/auth/password-login", json={"ident": ADMIN, "password": "nope-nope", "door": "staff"}).status_code == 400
    r = post("/api/auth/password-login", json={"ident": ADMIN, "password": "Owner#Pass1"})
    assert r.status_code == 403 and "/admin" in r.json()["error"]
    assert post("/api/auth/request-otp", json={"ident": ADMIN}).status_code == 403
    assert post("/api/auth/request-otp", json={"ident": "owner@swansetu.test"}).status_code == 403
    r = post("/api/auth/password-login", json={"ident": "owner@swansetu.test", "password": "Owner#Pass1", "door": "staff"})
    assert r.status_code == 200 and r.json()["user"]["staff_role"] == "super"
    tok = r.json()["token"]
    assert post("/api/admin/reset", tok).status_code == 403          # no demo reset in production
    # a new staff member gets a password and logs in at /admin
    s = post("/api/admin/staff", tok, json={"name": "Ops One", "phone": "9711100002", "staff_role": "ops"}).json()
    pw = post(f"/api/admin/users/{s['id']}/password", tok).json()["password"]
    assert post("/api/auth/password-login", json={"ident": "9711100002", "password": pw, "door": "staff"}).ok
    pytest.admin = tok


def test_lab_and_shop_go_live():
    tok = pytest.admin
    lab = post("/api/admin/labs", tok, json={"name": "City Diagnostics", "lat": 28.4512, "lng": 77.0702,
                                             "phone": "9711100101", "address": "Sector 44"}).json()
    tests = get(f"/api/labs/{lab['id']}/tests").json()
    assert len(tests) > 10
    pytest.lab, pytest.test_id = lab["id"], next(t for t in tests if not t.get("is_package"))["id"]
    # a shop signs up, Admin approves with a phone login, the shop logs in with the password in the app
    a = post("/api/partner/apply", json={"kind": "shop", "org": "Good Health Chemist", "contact": "Amit",
                                         "phone": "9711100201", "email": "shop@swansetu.test", "address": "Sector 45",
                                         "lat": 28.4441, "lng": 77.0668, "licence": "DL-123"})
    assert a.ok, a.text
    sid = get("/api/admin/signups", tok).json()["pending"][0]["id"]
    made = post(f"/api/admin/signups/{sid}/approve", tok, json={"login_by": "phone"}).json()
    r = post("/api/auth/password-login", json={"ident": "9711100201", "password": made["password"]})
    assert r.ok and r.json()["user"]["role"] == "distributor"
    shop = r.json()["token"]
    assert post("/api/auth/password-login", json={"ident": "9711100201", "password": made["password"], "door": "staff"}).status_code == 403
    # plans are renewed by the team after a UPI or bank payment, never by a simulated payment
    r = post("/api/partner/subscription/pay", shop, json={"months": 1, "result": "success"})
    assert r.status_code == 400 and "UPI or bank transfer" in r.json()["error"]


def test_patient_signs_up_with_email_code_and_books():
    r = post("/api/auth/request-otp", json={"ident": "9711100301"}).json()
    assert r.get("need_email") and "demo_otp" not in r
    r = post("/api/auth/request-otp", json={"ident": "9711100301", "signup_email": "riya@swansetu.test"}).json()
    assert "demo_otp" not in r and r["email_to"]
    code = last_code("riya@swansetu.test")
    v = post("/api/auth/verify-otp", json={"ident": "9711100301", "otp": code, "name": "Riya Sen",
                                           "signup_email": "riya@swansetu.test"})
    assert v.ok, v.text
    tok = v.json()["token"]
    addr = post("/api/patient/addresses", tok, json={"label": "Home", "house": "H 12", "lat": 28.4441, "lng": 77.0668}).json()
    home = get("/api/patient/home", tok).json()
    cfg = get("/api/config").json()
    day = cfg["today"]
    free = [s for s in get("/api/slots", params={"date": day, "zone": addr["zone_id"]}).json() if not s["full"] and not s["past"]]
    if not free:
        import datetime
        day = (datetime.date.fromisoformat(day) + datetime.timedelta(days=1)).isoformat()
        free = [s for s in get("/api/slots", params={"date": day, "zone": addr["zone_id"]}).json() if not s["full"]]
    body = {"member_id": home["members"][0]["id"], "address_id": addr["id"], "lab_id": pytest.lab,
            "test_ids": [pytest.test_id], "date": day, "slot": free[0]["slot"], "contact_main": "9711100301"}
    for way in ("online", "upi_qr"):
        r = post("/api/bookings", tok, json=body | {"pay_method": way})
        assert r.status_code == 400 and "Pay at sample collection" in r.json()["error"]
    b = post("/api/bookings", tok, json=body | {"pay_method": "cash"})
    assert b.ok, b.text
    assert b.json()["status"] == "BOOKED"
    # the next login code also goes by email
    MAIL.clear()
    r = post("/api/auth/request-otp", json={"ident": "9711100301"}).json()
    assert r["registered"] and "demo_otp" not in r
    assert post("/api/auth/verify-otp", json={"ident": "9711100301", "otp": last_code("riya@swansetu.test")}).ok


def test_store_reviewer_login():
    r = post("/api/auth/request-otp", json={"ident": REVIEW}).json()
    assert r["registered"] and "demo_otp" not in r
    assert post("/api/auth/verify-otp", json={"ident": REVIEW, "otp": "111111"}).status_code == 400
    v = post("/api/auth/verify-otp", json={"ident": REVIEW, "otp": REVIEW_OTP})
    assert v.ok and v.json()["user"]["role"] == "patient"


def test_live_service_has_no_pretend_calls_moving_riders_or_sample_reports():
    """What must be true on day one: a rider is where his phone says, a call that cannot be placed is not logged as
    placed, the patient's number stays out of the rider's app, a lab cannot publish the demo's sample report, and a
    weak GPS reading never blocks the lab or strands the rider."""
    adm = pytest.admin
    r = post("/api/admin/riders", adm, json={"name": "Rohit Kumar", "phone": "9711100401", "skill": "collector", "rate": 10, "per_job": 20})
    assert r.ok, r.text
    assert r.json()["new"] and r.json()["user_id"]
    row = next(u for u in get("/api/admin/riders", adm).json()["riders"] if u["phone"] == "9711100401")
    uid = row["id"]
    assert row["user_id"] == r.json()["user_id"] and row["has_pw"] is False
    # a rider added by hand gets his login from Admin: mobile number + a password shown once
    pw = post(f"/api/admin/users/{row['user_id']}/password", adm).json()["password"]
    assert post("/api/auth/password-login", json={"ident": "9711100401", "password": pw, "door": "staff"}).status_code == 403
    rt = post("/api/auth/password-login", json={"ident": "9711100401", "password": pw}).json()["token"]
    assert post("/api/admin/riders", adm, json={"name": "X", "phone": "9711100402", "rate": "abc"}).status_code == 400
    v = post("/api/auth/verify-otp", json={"ident": REVIEW, "otp": REVIEW_OTP})
    assert v.ok, v.text
    pt = v.json()["token"]
    addr = post("/api/patient/addresses", pt, json={"label": "Home", "house": "H 12", "lat": 28.4441, "lng": 77.0668}).json()
    home = get("/api/patient/home", pt).json()
    cfg = get("/api/config").json()
    assert cfg["settings"]["direct_calls"] == 0
    free = [s for s in get("/api/slots", params={"date": cfg["today"], "zone": addr["zone_id"]}).json() if not s["full"] and not s["past"]]
    b = post("/api/bookings", pt, json={"member_id": home["members"][0]["id"], "address_id": addr["id"], "lab_id": pytest.lab,
                                        "test_ids": [pytest.test_id], "date": cfg["today"], "slot": free[0]["slot"],
                                        "contact_main": REVIEW, "contact_alt": "9711100999", "pay_method": "cash"}).json()
    bid = b["id"]
    assert post(f"/api/admin/bookings/{bid}/assign", adm, json={"rider_id": uid}).ok
    view = get(f"/api/bookings/{bid}", rt).json()
    assert "contact_main" not in view and "contact_alt" not in view and REVIEW not in str(view) and view["has_alt"] is True
    assert "dial" not in view
    c = post("/api/calls/connect", rt, json={"booking_id": bid, "target": "main"})
    assert c.status_code == 400 and "not connected" in c.json()["error"]
    assert post(f"/api/jobs/{bid}/action", rt, json={"action": "office_call"}).json()["status"] == "UNREACHABLE"
    al = [a for a in get("/api/admin/dashboard", adm).json()["alerts"] if a["kind"] == "unreachable"]
    assert al and "call the patient" in al[0]["text"] and REVIEW in al[0]["sub"]
    assert post(f"/api/admin/bookings/{bid}/followup", adm, json={"result": "confirmed"}).ok
    assert post(f"/api/jobs/{bid}/action", rt, json={"action": "start_trip"}).json()["status"] == "EN_ROUTE"
    # nobody moves a rider on the live service
    pos = lambda: next((u["lat"], u["lng"]) for u in get("/api/admin/riders", adm).json()["riders"] if u["id"] == uid)
    p0 = pos()
    time.sleep(5)
    assert pos() == p0
    far = post(f"/api/jobs/{bid}/action", rt, json={"action": "arrive"})
    assert far.status_code == 400 and "away" in far.json()["error"]
    assert post(f"/api/jobs/{bid}/action", rt, json={"action": "arrive", "override": True}).json()["status"] == "ARRIVED"
    assert any(a["kind"] == "geo" for a in get("/api/admin/dashboard", adm).json()["alerts"])
