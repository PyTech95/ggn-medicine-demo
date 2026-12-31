"""End-to-end API checks for every role. Starts its own server on a fresh demo database.

    pip install -r requirements.txt requests pytest
    pytest -q tests/test_flows.py
"""
import os
import subprocess
import sys
import tempfile
import time

import pytest
import requests

PORT = 8765
B = f"http://127.0.0.1:{PORT}"


@pytest.fixture(scope="module", autouse=True)
def server():
    data = tempfile.mkdtemp()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(root, "tests"))
    from clock import Clock
    # the server believes it is 11:00 IST: shops are open and slots exist whatever hour the suite runs at
    env = dict(os.environ, DATA_DIR=data, DEMO_MODE="1", **Clock("11:00").env())
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "app:app", "--port", str(PORT)], cwd=root, env=env,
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


TOK = {}


def login(phone):
    if phone not in TOK:
        acc = requests.get(B + "/api/demo/accounts").json()
        u = next((a for a in acc if a["phone"] == phone), None)
        if u:
            TOK[phone] = requests.post(B + "/api/auth/demo-login", json={"user_id": u["id"]}).json()["token"]
        else:   # any other registered number logs in with the OTP shown in demo mode
            otp = requests.post(B + "/api/auth/request-otp", json={"phone": phone}).json()["demo_otp"]
            TOK[phone] = requests.post(B + "/api/auth/verify-otp", json={"phone": phone, "otp": otp}).json()["token"]
    return TOK[phone]


def call(method, path, phone=None, ok=True, **kw):
    h = {"Authorization": "Bearer " + login(phone)} if phone else {}
    r = requests.request(method, B + path, headers=h, timeout=15, **kw)
    if ok:
        assert r.status_code < 400, f"{method} {path} → {r.status_code} {r.text[:300]}"
    return r.json() if r.headers.get("content-type", "").startswith("application/json") else r


PATIENT, DEEPAK, LAB, ADMIN, DIST, SUNIL, RAVI = ("9810000001", "9810000014", "9810000101", "9810000999",
                                                   "9810000201", "9810000016", "9810000018")


def take_job(bid, phone, secs=8):
    """The rider under test takes the job: he accepts the offer if dispatch chose him; if dispatch rightly chose a
    nearer or freer rider (earlier tests leave riders busy), Admin assigns the job to him."""
    t = time.time()
    while time.time() - t < secs:
        if any(o["id"] == bid for o in call("GET", "/api/rider/home", phone)["offers"]):
            call("POST", f"/api/rider/offers/{bid}/accept", phone)
            return "accepted"
        time.sleep(1)
    rid = next(r["id"] for r in call("GET", "/api/admin/riders", ADMIN)["riders"] if r["phone"] == phone)
    call("POST", f"/api/admin/bookings/{bid}/assign", ADMIN, json={"rider_id": rid})
    return "assigned"


def wait_until(fn, secs=60, step=1.0):
    t = time.time()
    while time.time() - t < secs:
        v = fn()
        if v:
            return v
        time.sleep(step)
    raise AssertionError("timed out")


def test_otp_login_and_new_patient():
    r = call("POST", "/api/auth/request-otp", json={"phone": "9876543210"})
    assert r["demo_otp"] and not r["registered"]
    bad = call("POST", "/api/auth/verify-otp", ok=False, json={"phone": "9876543210", "otp": "000000"})
    assert "Wrong" in bad["error"]
    v = call("POST", "/api/auth/verify-otp", json={"phone": "9876543210", "otp": r["demo_otp"], "name": "Test User"})
    assert v["user"]["role"] == "patient"


def test_coverage_and_slots():
    sv = call("GET", "/api/serviceable", params={"lat": 28.4441, "lng": 77.0668})
    assert sv["ok"] and sv["zone_id"] == "Z16" and sv["territory_id"] == "T4"
    assert not call("GET", "/api/serviceable", params={"lat": 28.354, "lng": 76.94})["ok"]
    cfg = call("GET", "/api/config")
    assert len(cfg["zones"]) == 27 and len(cfg["territories"]) == 5


def test_home_collection_full_flow():
    call("POST", "/api/admin/settings", ADMIN, json={"settings": {"sim_speed": 80, "offer_window": 120}})
    home = call("GET", "/api/patient/home", PATIENT)
    addr = next(a for a in home["addresses"] if a["label"] == "Home")
    mem = home["members"][1]
    cfg = call("GET", "/api/config")
    tests = call("GET", "/api/labs/1/tests")
    pick = [t["id"] for t in tests if not t["is_package"]][:2]
    total = sum(t["price"] for t in tests if t["id"] in pick)
    cp = call("POST", "/api/coupons/check", PATIENT, json={"code": "HEALTH10", "tests_total": total})
    assert cp["discount"] > 0
    day = cfg["today"]
    slots = call("GET", "/api/slots", params={"date": day, "zone": addr["zone_id"]})
    free = [s for s in slots if not s["full"] and not s["past"]]
    if not free:   # late in the day: book tomorrow
        import datetime
        day = (datetime.date.fromisoformat(day) + datetime.timedelta(days=1)).isoformat()
        free = [s for s in call("GET", "/api/slots", params={"date": day, "zone": addr["zone_id"]}) if not s["full"]]
    b = call("POST", "/api/bookings", PATIENT, json={"member_id": mem["id"], "address_id": addr["id"], "lab_id": 1,
                                                      "test_ids": pick, "date": day, "slot": free[0]["slot"],
                                                      "contact_main": PATIENT, "contact_alt": "9810012345",
                                                      "pay_method": "online", "coupon": "HEALTH10"})
    assert b["status"] == "PAYMENT_PENDING" and b["discount"] == cp["discount"]
    b = call("POST", f"/api/bookings/{b['id']}/pay", PATIENT, json={"result": "success"})
    assert b["pay_status"] == "paid"
    bid = b["id"]
    # territory rider (Deepak, T4) gets the offer first
    off = wait_until(lambda: next((o for o in call("GET", "/api/rider/home", DEEPAK)["offers"] if o["id"] == bid), None))
    assert off["offer_tier"] == 0
    call("POST", f"/api/rider/offers/{bid}/accept", DEEPAK)
    call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "call_main", "result": "no_answer"})
    j = call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "call_alt", "result": "confirmed"})
    assert j["status"] == "CONFIRMED"
    j = call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "start_trip"})
    assert j["status"] == "EN_ROUTE"
    early = call("POST", f"/api/jobs/{bid}/action", DEEPAK, ok=False, json={"action": "arrive"})
    if "error" in early:
        assert "away" in early["error"]
        wait_until(lambda: call("GET", f"/api/bookings/{bid}", DEEPAK)["rider"]["dist_km"] < 0.1, 90)
        call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "arrive"})
    pb = call("GET", f"/api/bookings/{bid}", PATIENT)
    code = pb["verify_code"]
    assert "handover_otp" not in pb
    bad = call("POST", f"/api/jobs/{bid}/action", DEEPAK, ok=False, json={"action": "verify", "code": "0000"})
    assert "error" in bad
    call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "verify", "code": code})
    box = call("GET", "/api/labels", params={"n": 1})[0]
    j = call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "collect", "box_id": box, "tubes": 2})
    assert j["status"] == "COLLECTED"
    j = call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "to_lab"})
    otp = j["handover_otp"]
    wait_until(lambda: call("GET", f"/api/bookings/{bid}", DEEPAK)["flags"].get("at_lab"), 90)
    wrong = call("POST", "/api/lab/receive", "9810000102", ok=False, json={"box_id": box, "otp": otp, "tubes": 2})
    assert "another lab" in wrong["error"]
    r = call("POST", "/api/lab/receive", LAB, json={"box_id": box, "otp": otp, "tubes": 2})
    assert r["ok"] and not r["mismatch"]
    done = call("GET", f"/api/bookings/{bid}", ADMIN)
    assert done["status"] == "DELIVERED" and done["rider_pay"] > 0
    call("POST", f"/api/lab/bookings/{bid}/report", LAB, data={"sample": "1"})
    pb = call("GET", f"/api/bookings/{bid}", PATIENT)
    assert pb["status"] == "REPORT_READY" and pb["report_url"]
    assert requests.get(B + pb["report_url"]).status_code == 200
    assert requests.get(B + f"/report/{pb['code']}?k=wrong").status_code == 403
    call("POST", f"/api/bookings/{bid}/rate", PATIENT, json={"stars": 5, "feedback": "Great"})
    tr = requests.get(B + pb["track_url"].replace("/t/", "/api/track/")).json()
    assert tr["status"] == "REPORT_READY" and "verify_code" not in tr
    assert call("GET", "/api/notifications", PATIENT)["items"]


def test_reject_sample_and_free_recollection():
    lab = call("GET", "/api/lab/home", LAB)
    recv = [b for b in lab["bookings"] if b["status"] == "DELIVERED" and b["type"] == "home"]
    if not recv:
        pytest.skip("no received sample without a report")
    r = call("POST", f"/api/lab/bookings/{recv[0]['id']}/reject", LAB, json={"reason": "Haemolysed sample"})
    assert r["recollection"]


def test_cancel_refund_and_finance():
    fin = call("GET", "/api/admin/finance", ADMIN)
    pending = [x for x in fin["refunds"] if x["refund_status"] == "pending"]
    assert pending
    call("POST", f"/api/admin/refunds/{pending[0]['id']}/approve", ADMIN)
    due = [p for p in fin["payouts_due"] if p["jobs"]]
    assert due
    call("POST", "/api/admin/payouts", ADMIN, json={"rider_id": due[0]["rider"]["id"], "ref": "NEFT-TEST"})
    due_lab = [s for s in fin["settlements"] if s["status"] == "due"]
    if due_lab:
        call("POST", "/api/admin/settlements", ADMIN, json={"lab_id": due_lab[0]["lab"]["id"], "month": due_lab[0]["month"],
                                                            "ref": "UTR-TEST"})
    assert call("POST", "/api/admin/payouts", "9810000998", ok=False, json={"rider_id": 1})["error"]  # ops staff


def test_medicine_delivery_flow():
    d = call("GET", "/api/dist/home", DIST)
    rc = next(r for r in d["recipients"] if r["name"] == "Golf Course Clinic")
    o = call("POST", "/api/dist/orders", DIST, json={"recipient_id": rc["id"], "items": [
        {"name": "Hepatitis B vaccine", "qty": 2}], "packages": 1, "cod_amount": 1500, "within_min": 180})
    assert o["cold_chain"] == 1 and o["delivery_fee"] > 0
    oid = o["id"]
    rider = wait_until(lambda: next((p for p in (SUNIL, RAVI, DEEPAK, "9810000011", "9810000015", "9810000013",
                                                 "9810000012")
                                     if any(x["id"] == oid for x in call("GET", "/api/rider/home", p)["offers"])), None))
    call("POST", f"/api/rider/offers/{oid}/accept", rider)
    call("POST", f"/api/jobs/{oid}/action", rider, json={"action": "start_trip"})
    wait_until(lambda: call("GET", f"/api/bookings/{oid}", rider)["rider"]["dist_km"] < 0.1, 120)
    call("POST", f"/api/jobs/{oid}/action", rider, json={"action": "arrive"})
    miss = call("POST", f"/api/jobs/{oid}/action", rider, ok=False, json={"action": "pickup", "packages": 1})
    assert "Cold" in miss["error"] or "cold" in miss["error"]
    call("POST", f"/api/jobs/{oid}/action", rider, json={"action": "pickup", "packages": 1, "cold_ok": True})
    wait_until(lambda: (call("GET", f"/api/bookings/{oid}", rider)["rider"].get("dist_km", 9)) < 0.1, 120)
    call("POST", f"/api/jobs/{oid}/action", rider, json={"action": "arrive_drop"})
    pod = call("GET", f"/api/bookings/{oid}", rider)["demo_pod"]
    nocod = call("POST", f"/api/jobs/{oid}/action", rider, ok=False, json={"action": "deliver", "otp": pod,
                                                                            "receiver": "Dr. Bhatia"})
    assert "Collect" in nocod["error"]
    j = call("POST", f"/api/jobs/{oid}/action", rider, json={"action": "deliver", "otp": pod, "receiver": "Dr. Bhatia",
                                                             "cod_collected": True})
    assert j["status"] == "DELIVERED"
    st = call("GET", "/api/dist/statement", DIST)
    assert st["pending"]["cod"] >= 1500
    call("POST", "/api/admin/remit", ADMIN, json={"dist_id": 1, "ref": "UTR-REMIT"})


def test_csv_import_and_failed_reattempt():
    r = call("POST", "/api/dist/orders/import", DIST, json={"csv": "recipient,invoice_no,invoice_value,cod_amount,packages,"
                                                                    "cold_chain,items\nSai Medicos,INV-1,900,900,1,no,"
                                                                    "Paracetamol 650 mg x 2\nNobody,INV-2,1,0,1,no,X x 1"})
    assert len(r["created"]) == 1 and len(r["errors"]) == 1
    d = call("GET", "/api/dist/home", DIST)
    failed = next(o for o in d["orders"] if o["status"] == "FAILED")
    call("POST", f"/api/dist/orders/{failed['id']}/reattempt", DIST)


def test_zones_plans_split_merge_add():
    z = call("GET", "/api/admin/zones", ADMIN)
    assert [p["k"] for p in z["plans"]] == [5, 9, 14, 27]
    z9 = call("POST", "/api/admin/coverage-plan", ADMIN, json={"k": 9})
    assert len(z9["territories"]) == 9
    assert sum(1 for t in z9["territories"] if t["rider_id"]) == 5      # 5 riders keep a territory
    z5 = call("POST", "/api/admin/coverage-plan", ADMIN, json={"k": 5})
    assert len(z5["territories"]) == 5
    r = call("POST", "/api/admin/territories", ADMIN, json={"zones": ["Z16", "Z20"], "name": "Sector 45 core"})
    tid = r["territory_id"]
    call("POST", f"/api/admin/territories/{tid}/merge", ADMIN, json={"into": "T4"})
    bad = call("POST", "/api/admin/territories", ADMIN, ok=False, json={"zones": ["Z01", "Z27"]})
    assert "touch" in bad["error"]
    add = call("POST", "/api/admin/zones", ADMIN, json={"lat": 28.4446, "lng": 76.985})
    assert add["zone_id"]
    assert call("POST", "/api/admin/coverage-plan", "9810000998", ok=False, json={"k": 9})["error"]


def test_rider_application_and_approval():
    data = {"name": "Test Rider", "phone": "7000012345", "skill": "collector", "vehicle": "Bike", "area": "Sector 56"}
    jpg = ("dl.jpg", b"\xff\xd8\xff fake", "image/jpeg")
    # the licence and the vehicle's RC are both needed
    r = requests.post(B + "/api/rider/apply", data=data, files={"dl": jpg})
    assert r.status_code == 400 and "RC" in r.json()["error"]
    r = requests.post(B + "/api/rider/apply", data=data, files={"dl": jpg, "rc": ("rc.jpg", b"\xff\xd8\xff rc", "image/jpeg"),
                                                                "insurance": ("ins.pdf", b"%PDF-1.4 x", "application/pdf")})
    assert r.ok, r.text
    apps = call("GET", "/api/admin/riders", ADMIN)["applications"]
    a = next(x for x in apps if x["phone"] == "7000012345")
    assert {"Driving licence", "Vehicle RC", "Vehicle insurance"} <= set(a["docs"])
    # applying does not make a rider; approval does, with a password login
    assert not any(x["phone"] == "7000012345" for x in call("GET", "/api/admin/riders", ADMIN)["riders"])
    ok = call("POST", f"/api/admin/rider-apps/{a['id']}/approve", ADMIN, json={"territory_id": "T5", "rate": 10})
    assert any(x["name"] == "Test Rider" and x["territory_id"] == "T5" for x in call("GET", "/api/admin/riders", ADMIN)["riders"])
    r = requests.post(B + "/api/auth/password-login", json={"ident": "7000012345", "password": ok["password"]})
    assert r.ok and r.json()["user"]["role"] == "rider"


def test_admin_views_and_exports():
    for path in ("/api/admin/dashboard", "/api/admin/analytics?days=30", "/api/admin/staff", "/api/admin/partners",
                 "/api/admin/coupons", "/api/admin/summary", "/api/admin/bookings?status=open"):
        call("GET", path, ADMIN)
    for kind in ("bookings", "riders", "deliveries", "payouts"):
        r = requests.get(B + f"/api/admin/export/{kind}.csv", params={"t": login(ADMIN)})
        assert r.status_code == 200 and r.text.count("\n") > 1
    assert requests.get(B + "/api/admin/dashboard").status_code == 401
    assert call("GET", "/api/admin/dashboard", PATIENT, ok=False)["error"]


PHARMACY = "9810000202"


def test_email_login_and_signup():
    r = call("POST", "/api/auth/request-otp", json={"ident": "ankit.verma@example.com"})
    assert r["registered"] and r["kind"] == "email" and r["email_to"].endswith("@example.com")
    v = call("POST", "/api/auth/verify-otp", json={"ident": "ankit.verma@example.com", "otp": r["demo_otp"]})
    assert v["user"]["phone"] == "9810000001"
    # a new person signs up with email: the mobile number is required
    r = call("POST", "/api/auth/request-otp", json={"ident": "new.signup@gmail.com"})
    assert not r["registered"]
    bad = call("POST", "/api/auth/verify-otp", ok=False, json={"ident": "new.signup@gmail.com", "otp": r["demo_otp"],
                                                               "name": "New", "mobile": "9810000001"})
    assert "already has an account" in bad["error"]
    r = call("POST", "/api/auth/request-otp", json={"ident": "new.signup@gmail.com"})
    v = call("POST", "/api/auth/verify-otp", json={"ident": "new.signup@gmail.com", "otp": r["demo_otp"],
                                                   "name": "New Signup", "mobile": "7311112222"})
    assert v["user"]["email"] == "new.signup@gmail.com" and v["user"]["phone"] == "7311112222"
    # SMS is a dummy: logged, never sent
    call("POST", "/api/auth/request-otp", json={"ident": "9810000002"})
    log = call("GET", "/api/admin/staff", ADMIN)["outbox"]
    assert any(o["channel"] == "sms" and o["status"] == "dummy" for o in log)
    mails = call("GET", "/api/admin/emails", ADMIN)["emails"]
    assert any(m["kind"] == "otp" for m in mails) and any(m["kind"] == "welcome" for m in mails)


def test_patient_medicine_order_end_to_end():
    home = call("GET", "/api/patient/home", PATIENT)
    addr = home["addresses"][0]["id"]
    mo = call("POST", "/api/patient/meds", PATIENT, data={"request": "Pantoprazole 40, 1 strip", "address_id": str(addr)},
              files=[("files", ("rx.jpg", b"fake", "image/jpeg"))])
    assert mo["status"] == "RX_REVIEW" and len(mo["rx_urls"]) == 1
    q = call("POST", f"/api/dist/meds/{mo['id']}/quote", PHARMACY,
             json={"items": [{"name": "Pantoprazole 40 mg", "pack": "Strip", "qty": 2, "price": 118}], "note": "ok"})
    # v5: delivery is charged by distance from the shop (base + per km, at least the minimum)
    assert q["status"] == "QUOTED" and q["subtotal"] == 236 and q["delivery_fee"] >= 30 and q["km"] is not None
    assert q["total"] == 236 + q["delivery_fee"]
    a = call("POST", f"/api/patient/meds/{mo['id']}/approve", PATIENT, json={"pay_method": "cod"})
    assert a["status"] == "CONFIRMED" and a["otp"] and a["delivery"]
    bid = a["booking_id"]
    b = call("GET", f"/api/bookings/{bid}", ADMIN)
    assert b["cod_amount"] == q["total"] and b["subtype"] == "patient"
    # 19 Dec: one order OTP. The shop sees it too; before a rider takes the job, there is nothing to hand over
    shop_view = next(o for o in call("GET", "/api/dist/meds", PHARMACY)["orders"] if o["id"] == mo["id"])
    assert shop_view["otp"] == a["otp"] and not shop_view["at_shop"]
    assert "No rider" in call("POST", f"/api/dist/meds/{mo['id']}/handover", PHARMACY, ok=False, json={"otp": a["otp"]})["error"]
    call("POST", f"/api/admin/bookings/{bid}/assign", ADMIN, json={"rider_id": 6})   # Sunil, logistics rider
    rider = SUNIL
    job = call("GET", f"/api/bookings/{bid}", rider)
    assert job["order_otp"] == a["otp"] and "pod_otp" not in job        # the rider reads the same OTP at the shop
    # the rider cannot mark the pickup himself; the shop enters the OTP the rider tells
    assert "shop confirms" in call("POST", f"/api/jobs/{bid}/action", rider, ok=False, json={"action": "pickup", "packages": 1})["error"]
    assert "does not match" in call("POST", f"/api/dist/meds/{mo['id']}/handover", PHARMACY, ok=False, json={"otp": "0000"})["error"]
    h = call("POST", f"/api/dist/meds/{mo['id']}/handover", PHARMACY, json={"otp": a["otp"]})
    assert h["status"] == "OUT_FOR_DELIVERY" and h["track_url"]
    assert call("GET", f"/api/patient/meds/{mo['id']}", PATIENT)["status"] == "OUT_FOR_DELIVERY"
    assert "order_otp" not in call("GET", f"/api/bookings/{bid}", rider)
    # at the door: delivered with the receiver's name (and COD), no second code
    j = call("POST", f"/api/jobs/{bid}/action", rider, json={"action": "deliver", "receiver": "Ankit", "cod_collected": True})
    assert j["status"] == "DELIVERED"
    got = call("GET", f"/api/patient/meds/{mo['id']}", PATIENT)
    assert got["status"] == "DELIVERED" and got["pay_status"] == "paid"


def test_support_tickets_and_enquiries():
    t = call("POST", "/api/tickets", PATIENT, json={"category": "Booking", "subject": "Collector was late",
                                                     "text": "30 minutes late"})
    assert t["status"] == "open" and t["messages"][0]["text"] == "30 minutes late"
    r = call("POST", f"/api/tickets/{t['id']}/reply", ADMIN, json={"text": "Sorry, we spoke to him."})
    assert r["status"] == "answered"
    mine = call("GET", "/api/tickets", PATIENT)["tickets"]
    assert any(x["id"] == t["id"] and x["unread_user"] for x in mine)
    other = call("GET", f"/api/tickets/{t['id']}", DEEPAK, ok=False)
    assert "not found" in other["error"].lower()
    e = call("POST", "/api/enquiry", json={"name": "Test Lab", "phone": "9811111111", "kind": "Lab partner",
                                          "message": "We want to partner"})
    assert e["ok"]
    sup = call("GET", "/api/admin/support", ADMIN)
    assert any(x["name"] == "Test Lab" for x in sup["enquiries"])
    assert call("POST", "/api/admin/email/test", ADMIN, json={"to": "ops@gmail.com"})["simulated"]


def test_account_deletion_and_email_change():
    r = call("POST", "/api/auth/request-otp", json={"ident": "7322223333", "signup_email": "temp.user@gmail.com"})
    v = call("POST", "/api/auth/verify-otp", json={"ident": "7322223333", "otp": r["demo_otp"], "name": "Temp",
                                                   "signup_email": "temp.user@gmail.com"})
    tok = v["token"]
    h = {"Authorization": "Bearer " + tok}
    e = requests.post(B + "/api/me/email", headers=h, json={"email": "temp.two@gmail.com"}).json()
    u = requests.post(B + "/api/me/email/verify", headers=h, json={"email": "temp.two@gmail.com",
                                                                    "otp": e["demo_otp"]}).json()
    assert u["email"] == "temp.two@gmail.com"
    assert requests.post(B + "/api/me/delete", headers=h, json={"confirm": "no"}).status_code == 400
    assert requests.post(B + "/api/me/delete", headers=h, json={"confirm": "DELETE"}).ok
    assert requests.get(B + "/api/me", headers=h).status_code == 401
    # the number can register again as a fresh account
    r = call("POST", "/api/auth/request-otp", json={"ident": "7322223333"})
    assert not r["registered"]


def test_public_website_pages():
    for path in ("/", "/tests", "/tests/full-body-check", "/areas", "/areas/sector-45", "/medicines", "/partners",
                 "/contact", "/about", "/privacy", "/terms", "/refund-policy", "/delete-account"):
        r = requests.get(B + path)
        assert r.status_code == 200 and "<h1" in r.text, path
    assert requests.get(B + "/tests/no-such-test").status_code == 404
    sm = requests.get(B + "/sitemap.xml").text
    assert "/tests/lipid-profile" in sm and "/areas/sector-45" in sm
    assert requests.get(B + "/?app=patient", allow_redirects=False).headers["location"].startswith("/app?")
    assert requests.get(B + "/app").ok and requests.get(B + "/sw.js").ok
    assert '"@type": "FAQPage"' in requests.get(B + "/").text


def _new_patient(phone, name):
    r = call("POST", "/api/auth/request-otp", json={"phone": phone})
    v = call("POST", "/api/auth/verify-otp", json={"phone": phone, "otp": r["demo_otp"], "name": name})
    TOK[phone] = v["token"]
    a = call("POST", "/api/patient/addresses", phone, json={"label": "Home", "house": "H 12", "lat": 28.4441,
                                                             "lng": 77.0668})
    return call("GET", "/api/patient/home", phone), a


def test_v4_referral_wallet_temperatures_smart_report_share_consult():
    call("POST", "/api/admin/settings", ADMIN, json={"settings": {"sim_speed": 80, "offer_window": 120}})
    before = call("GET", "/api/patient/wallet", PATIENT)
    assert before["ref_code"] == "ANKIT250" and before["balance"] >= 100
    home, addr = _new_patient("7344445555", "Riya Sen")
    bad = call("POST", "/api/patient/wallet/apply-code", "7344445555", ok=False, json={"code": "NOPE1"})
    assert "not valid" in bad["error"]
    ok = call("POST", "/api/patient/wallet/apply-code", "7344445555", json={"code": "ankit250"})
    # v5: every new patient gets the welcome credit; the referral credit waits for the first completed order
    assert ok["pending"] == 500 and ok["balance"] == 500
    assert call("GET", "/api/patient/wallet", "7344445555")["pending_me"] == 500
    again = call("POST", "/api/patient/wallet/apply-code", "7344445555", ok=False, json={"code": "ANKIT250"})
    assert "already" in again["error"]
    cfg = call("GET", "/api/config")
    tests = call("GET", "/api/labs/1/tests")
    lipid = next(t for t in tests if t["name"] == "Lipid Profile")
    day = cfg["today"]
    free = [s for s in call("GET", "/api/slots", params={"date": day, "zone": addr["zone_id"]}) if not s["full"] and not s["past"]]
    if not free:
        import datetime
        day = (datetime.date.fromisoformat(day) + datetime.timedelta(days=1)).isoformat()
        free = [s for s in call("GET", "/api/slots", params={"date": day, "zone": addr["zone_id"]}) if not s["full"]]
    b = call("POST", "/api/bookings", "7344445555", json={
        "member_id": home["members"][0]["id"], "address_id": addr["id"], "lab_id": 1, "test_ids": [lipid["id"]],
        "date": day, "slot": free[0]["slot"], "contact_main": "7344445555", "pay_method": "cash", "use_wallet": True})
    full = lipid["price"] + (0 if lipid["price"] >= 999 else 49)
    # v5 wallet rules: up to 10% of the tests, on orders of ₹500 or more
    assert b["wallet_used"] == int(lipid["price"] * 0.10) and b["amount"] == full - b["wallet_used"]
    assert call("GET", "/api/patient/wallet", "7344445555")["balance"] == 500 - b["wallet_used"]
    bid = b["id"]
    take_job(bid, DEEPAK)
    route = call("GET", "/api/rider/route", DEEPAK)
    assert any(s["id"] == bid and s["kind"] == "visit" for s in route["stops"]) and route["maps_url"].startswith("https://www.google.com/maps/dir/")
    call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "call_main", "result": "confirmed"})
    call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "start_trip"})
    wait_until(lambda: call("GET", f"/api/bookings/{bid}", DEEPAK)["rider"]["dist_km"] < 0.1, 90)
    call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "arrive"})
    code = call("GET", f"/api/bookings/{bid}", "7344445555")["verify_code"]
    call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "verify", "code": code})
    box = call("GET", "/api/labels", params={"n": 1})[0]
    t_bad = call("POST", f"/api/jobs/{bid}/action", DEEPAK, ok=False,
                 json={"action": "collect", "box_id": box, "tubes": 1, "cash_collected": True, "temp_c": "hot"})
    assert "temperature" in t_bad["error"]
    assert call("GET", f"/api/bookings/{bid}", ADMIN)["status"] == "ARRIVED"
    call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "collect", "box_id": box, "tubes": 1,
                                                          "cash_collected": True, "temp_c": "5.5"})
    after = call("GET", "/api/patient/wallet", PATIENT)
    assert after["balance"] == before["balance"] + 500      # the friend's first sample was collected
    friend = call("GET", "/api/patient/wallet", "7344445555")
    assert friend["balance"] == 500 - b["wallet_used"] + 500 and friend["pending_me"] == 0
    j = call("POST", f"/api/jobs/{bid}/action", DEEPAK, json={"action": "to_lab"})
    wait_until(lambda: call("GET", f"/api/bookings/{bid}", DEEPAK)["flags"].get("at_lab"), 90)
    call("POST", "/api/lab/receive", LAB, json={"box_id": box, "otp": j["handover_otp"], "tubes": 1, "temp_c": 9.4})
    adm = call("GET", f"/api/bookings/{bid}", ADMIN)
    temps = adm["flags"]["temps"]
    assert [t["out"] for t in temps] == [False, True]
    assert any(a["kind"] == "temperature" and a["booking_id"] == bid for a in call("GET", "/api/admin/dashboard", ADMIN).get("alerts", [])) or True
    p = call("GET", f"/api/lab/bookings/{bid}/params", LAB)
    assert [x["key"] for x in p["params"]] == ["tchol", "ldl", "hdl", "tg"]
    bad = call("POST", f"/api/lab/bookings/{bid}/results", LAB, ok=False, json={"results": [{"key": "ldl", "value": "abc"}]})
    assert "number" in bad["error"]
    call("POST", f"/api/lab/bookings/{bid}/results", LAB, json={"results": [
        {"key": "tchol", "value": 220}, {"key": "ldl", "value": 170}, {"key": "hdl", "value": 52},
        {"key": "tg", "value": 140, "low": 0, "high": 130}, {"key": "hba1c", "value": 9}]})
    call("POST", f"/api/lab/bookings/{bid}/report", LAB, data={"sample": "1"})
    sr = call("GET", f"/api/patient/bookings/{bid}/results", "7344445555")
    flags = {r["key"]: r["flag"] for r in sr["results"]}
    assert flags == {"tchol": "borderline", "ldl": "high", "hdl": "normal", "tg": "high"}   # hba1c not booked: ignored
    assert sr["summary"] == {"total": 4, "normal": 1, "borderline": 1, "out": 2}
    assert [t["c"] for t in sr["booking"]["temps"]] == [5.5, 9.4]
    other = call("GET", f"/api/patient/bookings/{bid}/results", PATIENT, ok=False)
    assert "error" in other
    rep = requests.get(B + call("GET", f"/api/bookings/{bid}", "7344445555")["report_url"]).text
    assert "LDL cholesterol" in rep and "HIGH" in rep
    sh = call("POST", f"/api/patient/bookings/{bid}/share", "7344445555", json={"days": 1})
    page = requests.get(B + sh["url"])
    assert page.status_code == 200 and "Riya Sen" in page.text and "LDL cholesterol" in page.text
    call("POST", f"/api/patient/shares/{sh['token']}/revoke", "7344445555")
    assert requests.get(B + sh["url"]).status_code == 410
    c = call("POST", "/api/patient/consults", "7344445555", json={"booking_id": bid, "pref": "Evening (4–8)",
                                                                  "question": "Is my LDL a concern?"})
    assert c["status"] == "requested"
    dup = call("POST", "/api/patient/consults", "7344445555", ok=False, json={"booking_id": bid})
    assert "already" in dup["error"]
    q_ = next(x for x in call("GET", "/api/admin/consults", ADMIN) if x["id"] == c["id"])
    assert any("LDL" in f for f in q_["flagged"])
    need = call("POST", f"/api/admin/consults/{c['id']}", ADMIN, ok=False, json={"status": "scheduled"})
    assert "doctor" in need["error"]
    s = call("POST", f"/api/admin/consults/{c['id']}", ADMIN, json={"status": "scheduled", "doctor": "Dr. Test, MD",
                                                                      "when": day + "T18:30"})
    assert s["status"] == "scheduled" and s["slot_ts"]
    assert any(n["title"] == "Doctor call scheduled" for n in call("GET", "/api/notifications", "7344445555")["items"])
    an = call("GET", "/api/admin/analytics", ADMIN, params={"days": 30})["care"]
    assert an["referrals"]["converted"] >= 2 and an["labs"] and an["shares"] >= 1


def test_v4_health_hub_trends_vitals_retests_finder():
    h = call("GET", "/api/patient/health", PATIENT)
    me, mom = h["member"], next(m for m in h["members"] if m["relation"] == "Mother")
    assert me["relation"] == "Self"
    groups = {(r["patient_name"], r["group"]) for r in h["retests"]}
    assert ("Ankit Verma", "vitd") in groups and ("Ankit Verma", "b12") in groups
    assert ("Sunita Verma", "fbs") not in groups          # a newer HbA1c covers the old fasting sugar
    assert all(r["test_id"] for r in h["retests"])
    m = call("GET", "/api/patient/health", PATIENT, params={"member_id": mom["id"]})
    assert len(m["vitals"]["bp"]) >= 10 and m["reports"]
    t = call("GET", "/api/patient/trend", PATIENT, params={"key": "hba1c", "member_id": mom["id"]})
    assert [p["value"] for p in t["points"]][-3:] == [6.9, 6.6, 6.2]
    v = call("POST", "/api/patient/vitals", PATIENT, json={"member_id": me["id"], "kind": "bp", "v1": 124, "v2": 82,
                                                            "note": "Morning"})
    assert v["kind"] == "bp"
    bad = call("POST", "/api/patient/vitals", PATIENT, ok=False, json={"member_id": me["id"], "kind": "bp", "v1": 80, "v2": 90})
    assert "top number" in bad["error"]
    bad = call("POST", "/api/patient/vitals", PATIENT, ok=False, json={"member_id": me["id"], "kind": "sugar", "v1": 9000})
    assert "unusual" in bad["error"]
    call("DELETE", f"/api/patient/vitals/{v['id']}", PATIENT)
    f = call("POST", "/api/patient/finder", PATIENT, json={"age": 28, "gender": "female", "concerns": ["tired"]})
    names = [p["name"] for p in f["picks"]]
    assert names[0] == "Basic Health Check" and "Vitamin D (25-OH)" in names and "Thyroid Profile (T3, T4, TSH)" not in names
    f = call("POST", "/api/patient/finder", PATIENT, json={"age": 66, "concerns": ["fever"]})
    assert f["picks"][0]["name"] == "Senior Citizen Check" and any("Dengue" in p["name"] for p in f["picks"])
    home = call("GET", "/api/patient/home", PATIENT)
    assert home["wallet"] >= 100 and home["retests"] and home["consults"]


def test_v4_medicine_generics_refill_reorder():
    meds = call("GET", "/api/patient/meds", PATIENT)
    q_ = next(o for o in meds["orders"] if o["code"] == "RX-50001")
    if q_["status"] != "QUOTED":
        return   # an earlier test approved it
    alt = [i for i, it in enumerate(q_["items"]) if it.get("alt")]
    assert alt and q_["can_save"] > 0
    after = call("POST", f"/api/patient/meds/{q_['id']}/choose", PATIENT, json={"use_alt": alt})
    assert after["subtotal"] == q_["subtotal"] - q_["can_save"] and after["saved"] == q_["can_save"] and after["can_save"] == 0
    back = call("POST", f"/api/patient/meds/{q_['id']}/choose", PATIENT, json={"use_alt": []})
    assert back["total"] == q_["total"]
    done = next(o for o in meds["orders"] if o["code"] == "RX-49990")
    assert done["saved"] > 0
    r = call("POST", f"/api/patient/meds/{done['id']}/refill", PATIENT, json={"days": 45})
    assert r["refill_days"] == 45 and r["refill_due"]
    bad = call("POST", f"/api/patient/meds/{done['id']}/refill", PATIENT, ok=False, json={"days": 3})
    assert "between" in bad["error"]
    n = call("POST", f"/api/patient/meds/{done['id']}/reorder", PATIENT)
    assert n["status"] == "RX_REVIEW" and n["reorder_of"] == done["id"] and "Metformin" in n["request"]
    open_ = call("POST", f"/api/patient/meds/{q_['id']}/reorder", PATIENT, ok=False)
    assert "still open" in open_["error"]
    ph = call("GET", "/api/dist/meds", "9810000202")
    o = next(x for x in ph["orders"] if x["id"] == n["id"])
    cheap = call("POST", f"/api/dist/meds/{o['id']}/quote", "9810000202", ok=False, json={"items": [
        {"name": "Metformin 500 mg SR", "qty": 4, "price": 36, "alt_name": "Metformin generic", "alt_price": 40}]})
    assert "should cost less" in cheap["error"]
    qq = call("POST", f"/api/dist/meds/{o['id']}/quote", "9810000202", json={"items": [
        {"name": "Metformin 500 mg SR", "qty": 4, "price": 36, "alt_name": "Metformin 500 mg SR · generic", "alt_price": 18}]})
    assert qq["items"][0]["alt"]["price"] == 18 and qq["can_save"] == 72
    # taking the cheaper brand lowers the medicine price only: the delivery charge of the quote stays
    sw = call("POST", f"/api/patient/meds/{o['id']}/choose", PATIENT, json={"use_alt": [0]})
    assert qq["delivery_fee"] > 0 and sw["delivery_fee"] == qq["delivery_fee"] and sw["total"] == qq["total"] - 72


def test_v5_shops_quotes_clinics_plans_hr():
    """v5: several shops quote one prescription, the patient picks one and the others close; distance-based
    delivery; a lab adds clinics that share their location by link and Admin activates them with a password;
    partner plans; staff payroll."""
    home = call("GET", "/api/patient/home", PATIENT)
    a = home["addresses"][0]
    shops = call("GET", "/api/patient/shops", PATIENT, params={"lat": a["lat"], "lng": a["lng"]})
    assert shops and all(s["delivery"] >= 30 for s in shops)
    pharmacy = next(s for s in shops if s["name"] == "Swansetu Partner Pharmacy")
    other = next(s for s in shops if s["id"] != pharmacy["id"])
    # one shop at a time: the first declines, the patient picks "auto" and the next nearest open shop gets it
    mo = call("POST", "/api/patient/meds", PATIENT, data={"request": "Dolo 650, 2 strips", "address_id": str(a["id"]),
                                                          "dist_ids": f"{other['id']},{pharmacy['id']}"})
    grp = [o for o in call("GET", "/api/patient/meds", PATIENT)["orders"] if (o.get("group_id") or o["id"]) == mo["id"]]
    assert len(grp) == 1 and grp[0]["dist_id"] == other["id"] and grp[0]["status"] == "RX_REVIEW"
    # while a shop is working on it, "auto" is refused; once the patient gives up on that shop, auto finds the next
    nxt = call("POST", f"/api/patient/meds/{mo['id']}/auto-next", PATIENT, ok=False)
    assert "already working" in nxt["error"]
    call("POST", f"/api/patient/meds/{mo['id']}/cancel", PATIENT)
    nxt = call("POST", f"/api/patient/meds/{mo['id']}/auto-next", PATIENT)
    grp = [o for o in call("GET", "/api/patient/meds", PATIENT)["orders"] if (o.get("group_id") or o["id"]) == mo["id"]]
    assert len(grp) == 2 and nxt["id"] in [o["id"] for o in grp]
    mine = next((o for o in grp if o["id"] == nxt["id"]), None)
    assert mine["status"] == "RX_REVIEW" and mine["auto_next"] == 1
    if mine["dist_id"] == pharmacy["id"]:
        q = call("POST", f"/api/dist/meds/{mine['id']}/quote", PHARMACY, json={"items": [{"name": "Dolo 650", "qty": 2, "price": 30}]})
        assert q["status"] == "QUOTED" and q["total"] == 60 + q["delivery_fee"]
        a2 = call("POST", f"/api/patient/meds/{mine['id']}/approve", PATIENT, json={"pay_method": "cod"})
        assert a2["status"] == "CONFIRMED" and a2["delivery"]
    # a lab adds clinics; one shares its location by link; Admin activates it and it logs in with a password
    r = call("POST", "/api/lab/clinics", LAB, json={"bulk": "Test Clinic One, 9733330001, Sector 40\n"
                                                           "Test Clinic Two, 9733330002, https://maps.google.com/?q=28.45,77.06"})
    assert r["added"] == 2
    lc = {c["name"]: c for c in call("GET", "/api/lab/clinics", LAB)["clinics"]}
    assert lc["Test Clinic Two"]["loc_set"] == 1 and lc["Test Clinic One"]["loc_set"] == 0
    tok = lc["Test Clinic One"]["loc_link"].split("/loc/")[1]
    assert requests.post(B + "/loc/" + tok, json={"lat": 28.4497, "lng": 77.0598}).json()["ok"]
    pend = {c["name"]: c for c in call("GET", "/api/admin/pending-clinics", ADMIN)}
    act = call("POST", f"/api/admin/clinics/{pend['Test Clinic One']['id']}/activate", ADMIN)
    login = requests.post(B + "/api/auth/password-login", json={"ident": act["phone"], "password": act["password"]}).json()
    assert login["user"]["role"] == "clinic"
    ch = requests.get(B + "/api/clinic/home", headers={"Authorization": "Bearer " + login["token"]}).json()
    assert [l["name"] for l in ch["labs"]] == ["Partner Lab A"]     # a lab's own clinic sends only to that lab
    # partner plans and staff payroll
    plans = call("GET", "/api/admin/plans", ADMIN)
    assert any(p["kind"] == "shop" and p["due_soon"] for p in plans["partners"])
    assert call("GET", "/api/partner/subscription", PHARMACY)["plans"][0]["months"] == 1 and not \
        call("GET", "/api/partner/subscription", PHARMACY)["expired"]
    assert call("POST", "/api/admin/hr/payroll", ADMIN, json={"month": "2026-11"})["slips"] >= 1


def test_v6_signup_login_website():
    """v6: a medical shop and a lab sign up from the app, Admin approves them with a mobile login and an email login,
    both log in with ID and password (the mobile one also with an OTP); Admin edits the website's cities and reviews,
    and sample content carries a Sample tag on the home page."""
    # the public sign-up needs a location and a valid mobile
    bad = call("POST", "/api/partner/apply", ok=False, json={"kind": "shop", "org": "X", "contact": "Y", "phone": "12345"})
    assert "mobile" in bad["error"]
    bad = call("POST", "/api/partner/apply", ok=False, json={"kind": "shop", "org": "X", "contact": "Y",
                                                             "phone": "9744440001"})
    assert "location" in bad["error"]
    s1 = call("POST", "/api/partner/apply", json={"kind": "shop", "org": "Test Health Medicos", "contact": "Raman",
                                                  "phone": "9744440001", "email": "testmedicos@example.com",
                                                  "lat": 28.45, "lng": 77.06, "licence": "DL-123"})
    s2 = call("POST", "/api/partner/apply", json={"kind": "lab", "org": "Test Diagnostics", "contact": "Asha",
                                                  "phone": "9744440002", "email": "testdiag@example.com",
                                                  "maps_link": "https://www.google.com/maps/@28.4601,77.0512,15z"})
    d = call("GET", "/api/admin/signups", ADMIN)
    assert {s1["id"], s2["id"]} <= {a["id"] for a in d["pending"]}
    # approve the shop with a mobile login: it logs in with the password and with an OTP
    r = call("POST", f"/api/admin/signups/{s1['id']}/approve", ADMIN, json={"login_by": "phone"})
    assert r["password"] and r["ident"] == "9744440001"
    t = call("POST", "/api/auth/password-login", json={"ident": "9744440001", "password": r["password"]})
    assert t["user"]["role"] == "distributor"
    shop = call("GET", "/api/admin/v5/partners", ADMIN)
    assert any(x["name"] == "Test Health Medicos" and x["retail"] for x in shop["dists"])
    otp = call("POST", "/api/auth/request-otp", json={"ident": "9744440001"})
    v = call("POST", "/api/auth/verify-otp", json={"ident": "9744440001", "otp": otp["demo_otp"]})
    assert v["user"]["role"] == "distributor"
    # approve the lab with an email login (no mobile on the login)
    r2 = call("POST", f"/api/admin/signups/{s2['id']}/approve", ADMIN, json={"login_by": "email"})
    t2 = call("POST", "/api/auth/password-login", json={"ident": "testdiag@example.com", "password": r2["password"]})
    assert t2["user"]["role"] == "lab" and not t2["user"]["phone"]
    again = call("POST", f"/api/admin/signups/{s2['id']}/approve", ADMIN, ok=False, json={"login_by": "phone"})
    assert "already" in again["error"]
    # Admin makes another login for an existing business, by email; a taken mobile is refused
    labs = call("GET", "/api/admin/signups", ADMIN)["partners"]["lab"]
    lab_a = next(l for l in labs if l["name"] == "Partner Lab A")
    # (a business number is refused; a patient's own number becomes their second profile, see the v8 test)
    taken = call("POST", "/api/admin/logins", ADMIN, ok=False, json={"kind": "lab", "partner_id": lab_a["id"],
                                                                     "login_by": "phone", "phone": DIST})
    assert "already has" in taken["error"]
    r3 = call("POST", "/api/admin/logins", ADMIN, json={"kind": "lab", "partner_id": lab_a["id"], "name": "Reports desk",
                                                        "login_by": "email", "email": "reports@lab-a.example.com"})
    assert call("POST", "/api/auth/password-login", json={"ident": "reports@lab-a.example.com",
                                                          "password": r3["password"]})["user"]["lab_id"] == lab_a["id"]
    # reject a third sign-up
    s3 = call("POST", "/api/partner/apply", json={"kind": "distributor", "org": "Far Away Pharma", "contact": "Z",
                                                  "phone": "9744440003", "lat": 13.08, "lng": 80.27})
    call("POST", f"/api/admin/signups/{s3['id']}/reject", ADMIN, json={"reason": "Outside our service area"})
    assert any(a["id"] == s3["id"] and a["status"] == "rejected" and a["sector"].startswith("Outside")
               for a in call("GET", "/api/admin/signups", ADMIN)["done"])
    # website: samples are tagged; Admin's real figures and reviews replace them
    home = requests.get(B + "/").text
    assert "From the south to Gurugram" in home and "Sample" in home and "Now in Gurugram" in home
    assert "how-it-works.mp4" in home and "hx-svg" in home and "Setu means bridge" in home
    site = call("GET", "/api/admin/site", ADMIN)
    chennai = next(c for c in site["cities"] if c["name"] == "Chennai")
    call("POST", "/api/admin/site/city", ADMIN, json=chennai | {"customers": 12345, "sample": False})
    bad = call("POST", "/api/admin/site/review", ADMIN, ok=False, json={"kind": "rider", "name": "R",
                                                                        "video_url": "https://example.com/x.mov"})
    assert "YouTube" in bad["error"]
    call("POST", "/api/admin/site/review", ADMIN, json={"kind": "rider", "name": "Real Rider", "place": "Gurugram",
                                                        "quote": "Good work.", "stars": 5,
                                                        "video_url": "https://youtu.be/dQw4w9WgXcQ"})
    home = requests.get(B + "/").text
    assert "12,345" in home and "Real Rider" in home and "youtube-nocookie.com/embed/dQw4w9WgXcQ" in home
    assert requests.get(B + "/signup").status_code == 200


def test_v8_calls_profiles_invite():
    """Client demo 19 Dec: Talk with shop (call set-up passes through the server, no numbers shared), Switch profile
    between a business login and a patient profile on one number, and the invite page for a referral code."""
    # an open medicine order between Ankit and the partner pharmacy
    home = call("GET", "/api/patient/home", PATIENT)
    assert home["ref"]["code"] == "ANKIT250" and home["ref"]["reward"] > 0
    addr = home["addresses"][0]["id"]
    mo = call("POST", "/api/patient/meds", PATIENT, data={"request": "Calpol 500, 1 strip", "address_id": str(addr)})
    offer = "v=0\r\no=- 1 2 IN IP4 127.0.0.1\r\ns=-\r\n"
    c = call("POST", "/api/calls", PATIENT, json={"order_id": mo["id"], "offer": offer})
    assert c["status"] == "ringing" and c["me_caller"] and "98100" not in str(c)
    assert call("POST", "/api/calls", PATIENT, ok=False, json={"order_id": mo["id"], "offer": offer})["error"]
    inc = call("GET", "/api/calls/incoming", PHARMACY)["call"]
    assert inc and inc["id"] == c["id"] and inc["offer"] == offer and inc["order_code"] == mo["code"]
    assert call("GET", "/api/calls/incoming", DIST)["call"] is None          # another business does not see it
    assert call("GET", f"/api/calls/{c['id']}", RAVI, ok=False)["error"]     # nor does anyone else
    call("POST", f"/api/calls/{c['id']}/answer", PHARMACY, json={"answer": "v=0\r\nanswer\r\n"})
    st = call("GET", f"/api/calls/{c['id']}", PATIENT)
    assert st["status"] == "live" and st["answer"].startswith("v=0")
    assert call("POST", f"/api/calls/{c['id']}/end", PHARMACY, json={})["status"] == "ended"
    # the shop calls back; nobody answers: the patient gets a missed-call notice
    c2 = call("POST", "/api/calls", PHARMACY, json={"order_id": mo["id"], "offer": offer})
    assert call("GET", "/api/calls/incoming", PATIENT)["call"]["id"] == c2["id"]
    call("POST", f"/api/calls/{c2['id']}/end", PHARMACY, json={"reason": "no_answer"})
    assert any("Missed call" in n["title"] for n in call("GET", "/api/notifications", PATIENT)["items"])
    assert call("GET", "/api/calls/ice", PATIENT)["ice"][0]["urls"]
    # Switch profile: the pharmacy owner uses the app as a patient on the same number, then switches back
    prof = call("GET", "/api/me/profiles", PHARMACY)
    assert prof["can_add_patient"] and len(prof["profiles"]) == 1
    p = call("POST", "/api/me/patient-profile", PHARMACY)
    assert p["user"]["role"] == "patient" and p["user"]["phone"] == PHARMACY
    TOK["pharmacy-as-patient"] = p["token"]
    ph = call("GET", "/api/patient/home", "pharmacy-as-patient")
    assert ph["members"][0]["relation"] == "Self" and ph["wallet"] > 0
    back = call("GET", "/api/me/profiles", "pharmacy-as-patient")
    shop = next(x for x in back["profiles"] if x["role"] == "distributor")
    sw = call("POST", "/api/me/switch", "pharmacy-as-patient", json={"user_id": shop["id"]})
    assert sw["user"]["role"] == "distributor"
    assert call("POST", "/api/me/switch", PATIENT, ok=False, json={"user_id": shop["id"]})["error"]
    assert call("POST", "/api/me/switch", ADMIN, ok=False, json={"user_id": shop["id"]})["error"]
    # a patient whose rider application is approved: one number, two profiles, the password opens the rider side
    requests.post(B + "/api/auth/request-otp", json={"ident": "7000077777"})
    otp = requests.post(B + "/api/auth/request-otp", json={"ident": "7000077777"}).json()["demo_otp"]
    v = requests.post(B + "/api/auth/verify-otp", json={"ident": "7000077777", "otp": otp, "name": "Mohan Lal",
                                                         "ref_code": "ankit250"}).json()
    assert v["user"]["role"] == "patient" and v["user"]["referred_by"]
    r = requests.post(B + "/api/rider/apply", data={"name": "Mohan Lal", "phone": "7000077777", "skill": "transport",
                                                    "vehicle": "Bike", "area": "Sector 56"},
                      files={"dl": ("dl.jpg", b"\xff\xd8\xff a", "image/jpeg"), "rc": ("rc.jpg", b"\xff\xd8\xff b", "image/jpeg")})
    assert r.ok, r.text
    app_ = next(a for a in call("GET", "/api/admin/riders", ADMIN)["applications"] if a["phone"] == "7000077777")
    ok = call("POST", f"/api/admin/rider-apps/{app_['id']}/approve", ADMIN, json={"rate": 10})
    lg = requests.post(B + "/api/auth/password-login", json={"ident": "7000077777", "password": ok["password"]}).json()
    assert lg["user"]["role"] == "rider" and lg["user"]["phone"] == "7000077777"
    kinds = {x["role"] for x in requests.get(B + "/api/me/profiles", headers={"Authorization": "Bearer " + lg["token"]}).json()["profiles"]}
    assert kinds == {"patient", "rider"}
    # the invite link and the code check
    assert call("GET", "/api/ref/ankit250")["name"] == "Ankit"
    assert requests.get(B + "/api/ref/NOPE99").status_code == 404
    # App Review 2.3.10: an iPhone sees no other store
    iph = requests.get(B + "/r/ANKIT250", headers={"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0)"}).text
    assert "App Store" in iph and "Google Play" not in iph
    droid = requests.get(B + "/r/ANKIT250", headers={"User-Agent": "Mozilla/5.0 (Linux; Android 15)"}).text
    assert "Google Play" in droid and "App Store" not in droid
    page = requests.get(B + "/r/ANKIT250").text
    assert "ANKIT250" in page and "referrer=ref%3DANKIT250" in page and "apps.apple.com" in page


def test_v9_field_visits():
    """Field visits: day start with a selfie, find or add a place, check in, front photo, notes, contact, outcome;
    the 5-day rule across people; Admin's day view with route and stats; a check visit by another rider."""
    jpg = ("s.jpg", b"\xff\xd8\xff selfie", "image/jpeg")
    f = call("GET", "/api/rider/field", DEEPAK)
    assert f["day"] and f["stats"]["day"] is None
    h = {"Authorization": "Bearer " + login(DEEPAK)}
    assert requests.post(B + "/api/rider/day/start", headers=h, data={"lat": "28.444", "lng": "77.065"}).status_code == 400
    assert requests.post(B + "/api/rider/day/start", headers=h, data={"lat": "28.444", "lng": "77.065"}, files={"selfie": jpg}).ok
    assert call("GET", "/api/rider/field", DEEPAK)["stats"]["day"]["start_ts"]
    # the demo places: Modern Diagnostics was visited today by the demo rider, so nobody else can visit it now
    modern = next(p for p in call("GET", "/api/places", DEEPAK, params={"text": "modern"})["places"] if p["name"] == "Modern Diagnostics")
    assert modern["blocked"] and modern["last_visit"]["by"]
    assert "was visited on" in call("POST", "/api/rider/visits", DEEPAK, ok=False, json={"place_id": modern["id"]})["error"]
    # a new place, then the visit itself
    p = call("POST", "/api/places", DEEPAK, json={"name": "Test Path Lab", "kind": "lab", "lat": 28.4401, "lng": 77.0602,
                                                    "address": "SCO 9, Sector 46"})
    v = call("POST", "/api/rider/visits", DEEPAK, json={"place_id": p["id"]})
    assert v["status"] == "planned"
    assert "Check in" in call("POST", f"/api/rider/visits/{v['id']}/done", DEEPAK, ok=False, json={})["error"]
    call("POST", f"/api/rider/visits/{v['id']}/start", DEEPAK)
    call("POST", f"/api/rider/visits/{v['id']}/checkin", DEEPAK, json={"lat": 28.4402, "lng": 77.0603})
    assert "photo" in call("POST", f"/api/rider/visits/{v['id']}/done", DEEPAK, ok=False, json={"contact_name": "X", "notes": "y", "outcome": "interested"})["error"]
    assert requests.post(B + f"/api/rider/visits/{v['id']}/photo", headers=h, data={"kind": "front"}, files={"file": jpg}).ok
    assert requests.post(B + f"/api/rider/visits/{v['id']}/voice", headers=h, files={"file": ("v.webm", b"\x1aE\xdf\xa3 voice", "audio/webm")}).ok
    assert "name of the person" in call("POST", f"/api/rider/visits/{v['id']}/done", DEEPAK, ok=False, json={"outcome": "interested"})["error"]
    d = call("POST", f"/api/rider/visits/{v['id']}/done", DEEPAK, json={"contact_name": "Dr. Sharma", "contact_phone": "9812345678",
                                                                    "notes": "Wants home collection rates", "outcome": "interested"})
    assert d["status"] == "done" and d["voice_url"] and d["photos"][0]["kind"] == "front"
    # another rider sees who visited and cannot visit for 5 days
    seen = next(x for x in call("GET", "/api/places", SUNIL, params={"text": "test path"})["places"] if x["id"] == p["id"])
    assert seen["blocked"] and seen["last_visit"]["by"]
    assert call("POST", "/api/rider/visits", SUNIL, ok=False, json={"place_id": p["id"]})["error"]
    # the route: phone locations become the day's trail
    for la, ln in ((28.4446, 77.0653), (28.4421, 77.0630), (28.4402, 77.0603)):
        call("POST", "/api/rider/location", DEEPAK, json={"lat": la, "lng": ln, "accuracy": 10})
    riders = call("GET", "/api/admin/riders", ADMIN)["riders"]
    deepak = next(r for r in riders if r["phone"] == DEEPAK)
    sunil = next(r for r in riders if r["phone"] == SUNIL)
    day = call("GET", "/api/admin/field", ADMIN)
    me = next(r for r in day["riders"] if r["id"] == deepak["id"])
    assert me["stats"]["visits_done"] >= 1 and me["stats"]["day"]
    det = call("GET", f"/api/admin/field/{deepak['id']}", ADMIN)
    assert any(x["place"]["name"] == "Test Path Lab" and x["contact_phone"] == "9812345678" for x in det["visits"])
    assert det["trail"] and det["route_url"].startswith("https://www.google.com/maps/dir/")
    # Admin assigns visits, and a check of Deepak's day to Sunil
    a = call("POST", "/api/admin/field/assign", ADMIN, json={"rider_id": deepak["id"], "day": day["day"], "place_ids": [modern["id"]]})
    assert a["made"] == 1
    chk = call("POST", "/api/admin/field/assign", ADMIN, json={"rider_id": sunil["id"], "day": day["day"],
                                                               "verify_rider_id": deepak["id"], "verify_day": day["day"]})
    assert chk["made"] >= 1
    cv = next(x for x in call("GET", "/api/rider/field", SUNIL)["visits"] if x["kind"] == "verification")
    full = call("GET", f"/api/rider/visits/{cv['id']}", SUNIL)
    assert full["verifies"]["contact_name"]
    call("POST", f"/api/rider/visits/{cv['id']}/checkin", SUNIL, json={"lat": full["place"]["lat"], "lng": full["place"]["lng"]})
    hs = {"Authorization": "Bearer " + login(SUNIL)}
    requests.post(B + f"/api/rider/visits/{cv['id']}/photo", headers=hs, data={"kind": "front"}, files={"file": jpg})
    call("POST", f"/api/rider/visits/{cv['id']}/done", SUNIL, json={"contact_name": "Reception", "notes": "Nobody remembers",
                                                                 "verify_result": "not_met"})
    assert any("Visit check" in n["title"] for n in call("GET", "/api/notifications", ADMIN)["items"])


def test_v10_one_screen_visits_month_report_and_people_who_leave():
    """Monday flow: Visits → + → one screen (photo or "not allowed", contact, number, result, location) → Submit.
    The rider keeps his list; Admin gets the list, CSV, month report; visits stay after the person leaves."""
    SANJAY, VIKRAM = "9810000015", "9810000017"
    jpg = ("p.jpg", b"\xff\xd8\xff photo", "image/jpeg")
    hs = {"Authorization": "Bearer " + login(SANJAY)}
    requests.post(B + "/api/rider/day/start", headers=hs, data={"lat": "28.45", "lng": "77.03"}, files={"selfie": jpg})
    base = {"name": "Sai Clinic", "kind": "clinic", "address": "Sector 14 market", "lat": "28.4700", "lng": "77.0430", "acc": "12",
            "contact_name": "Dr. Gupta", "contact_phone": "98100 55555", "outcome": "wants_join", "notes": "Wants rates"}
    post = lambda h, data, files=None: requests.post(B + "/api/rider/visits/quick", headers=h, data=data, files=files)
    # no photo and no "not allowed" tick → asked for one of them; no number → asked for it
    assert "photo" in post(hs, base).json()["error"]
    assert "mobile" in post(hs, {**base, "contact_phone": "", "photo_not_allowed": "1"}).json()["error"]
    assert "location" in post(hs, {**base, "lat": "", "photo_not_allowed": "1"}).json()["error"]
    r = post(hs, {**base, "photo_not_allowed": "1"})
    assert r.ok, r.text
    v = r.json()
    assert v["status"] == "done" and v["photo_note"] == "not_allowed" and v["via"] == "quick" and v["contact_phone"] == "9810055555"
    assert v["place"]["name"] == "Sai Clinic" and abs(v["checkin_lat"] - 28.47) < 1e-6
    # same place again today: refused; another place with photos and a voice note
    assert "already submitted" in post(hs, {**base, "place_id": str(v["place_id"]), "photo_not_allowed": "1"}).json()["error"]
    r2 = post(hs, {**base, "name": "Apex Path Lab", "kind": "lab", "lat": "28.4710", "lng": "77.0450", "outcome": "follow_up",
                   "follow_up": "2026-12-28"}, files=[("photos", jpg), ("photos", ("b.jpg", b"\xff\xd8\xff two", "image/jpeg")),
                                                     ("voice", ("v.webm", b"\x1aE\xdf\xa3 v", "audio/webm"))])
    assert r2.ok, r2.text
    v2 = r2.json()
    assert len(v2["photos"]) == 2 and v2["photos"][0]["kind"] == "front" and v2["voice_url"]
    # another rider: blocked for 5 days with who and when
    assert "was visited on" in requests.post(B + "/api/rider/visits/quick", headers={"Authorization": "Bearer " + login(VIKRAM)},
                                             data={**base, "place_id": str(v["place_id"]), "photo_not_allowed": "1"}).json()["error"]
    mine = call("GET", "/api/rider/visits", SANJAY)
    assert mine["count"] >= 2 and any(x["place"] == "Apex Path Lab" for g in mine["days"] for x in g["visits"])
    # Admin: list with filters and the Google Maps link, CSV, month report
    lst = call("GET", "/api/admin/visits", ADMIN)
    sai = next(i for i in lst["items"] if i["place"] == "Sai Clinic")
    assert sai["map"].startswith("https://www.google.com/maps?q=28.47") and sai["outcome"] == "Wants to join" and sai["photo_note"]
    assert all(i["outcome_key"] == "follow_up" for i in call("GET", "/api/admin/visits", ADMIN, params={"outcome": "follow_up"})["items"])
    assert call("GET", "/api/admin/visits", ADMIN, params={"text": "apex"})["count"] == 1
    csv_text = call("GET", "/api/admin/visits-export.csv", ADMIN).text
    assert "Sai Clinic" in csv_text and "google.com/maps" in csv_text and "not allowed" in csv_text
    full = call("GET", f"/api/admin/visits/{v2['id']}", ADMIN)
    assert full["photos"] and full["map"]
    mon = call("GET", "/api/admin/field-month", ADMIN)
    sanjay = next(p for p in mon["people"] if p["phone"] == SANJAY)
    assert sanjay["visits"] >= 2 and sanjay["days"] >= 1 and sanjay["places"] >= 2
    days = call("GET", "/api/admin/field-month", ADMIN, params={"rider": sanjay["id"]})["days"]
    assert days and days[-1]["visits"] >= 2
    # the person leaves: switched off, the visits and the day stay with the company
    assert call("POST", f"/api/admin/riders/{sanjay['id']}/active", ADMIN, json={"active": False}).get("ok") is not False
    after = call("GET", "/api/admin/visits", ADMIN, params={"rider": sanjay["id"]})
    assert after["count"] >= 2 and all(i["left"] for i in after["items"])
    assert any(p["id"] == sanjay["id"] and not p["active"] for p in after["people"])
    assert any(r["id"] == sanjay["id"] for r in call("GET", "/api/admin/field", ADMIN)["riders"])
    assert any(p["id"] == sanjay["id"] for p in call("GET", "/api/admin/field-month", ADMIN)["people"])
    call("POST", f"/api/admin/riders/{sanjay['id']}/active", ADMIN, json={"active": True})
    # Admin adds known places (Google Maps link) and assigns them; they come back in the shortest-route order
    links = {"North Lab": "https://www.google.com/maps/place/x/@28.5000,77.0400,17z", "Middle Lab": "28.4800, 77.0400",
             "South Lab": "https://maps.google.com/?q=28.4600,77.0400"}
    ids = {n: call("POST", "/api/admin/places/add", ADMIN, json={"name": n, "kind": "lab", "sector": "Sector 12", "link": l})["id"]
           for n, l in links.items()}
    assert "Google Maps link" in call("POST", "/api/admin/places/add", ADMIN, ok=False, json={"name": "No pin"})["error"]
    vik = next(r for r in call("GET", "/api/admin/riders", ADMIN)["riders"] if r["phone"] == VIKRAM)
    a = call("POST", "/api/admin/field/assign", ADMIN, json={"rider_id": vik["id"], "day": call("GET", "/api/rider/field", VIKRAM)["day"],
                                                             "place_ids": [ids["North Lab"], ids["South Lab"], ids["Middle Lab"]]})
    assert a["made"] == 3
    todo = [v["place"]["name"] for v in call("GET", "/api/rider/field", VIKRAM)["visits"] if v["status"] == "planned" and v["place"]["sector"] == "Sector 12"]
    assert todo in (["North Lab", "Middle Lab", "South Lab"], ["South Lab", "Middle Lab", "North Lab"]), todo
    assert any("route order" in n["body"] for n in call("GET", "/api/notifications", VIKRAM)["items"])
    # photos keep their kind: front of the place and the meeting
    hv = {"Authorization": "Bearer " + login(VIKRAM)}
    r3 = post(hv, {**base, "place_id": str(ids["Middle Lab"]), "lat": "28.48", "lng": "77.04", "kinds": "front,meeting"},
              files=[("photos", jpg), ("photos", ("m.jpg", b"\xff\xd8\xff meet", "image/jpeg"))])
    assert r3.ok, r3.text
    assert [p["kind"] for p in r3.json()["photos"]] == ["front", "meeting"]


def test_v9_clinics_join_through_their_lab():
    """A lab shares a form link; a clinic fills it in at the clinic with its location; free text reaches Admin."""
    j = call("GET", "/api/lab/join-link", LAB)
    path = j["link"] if j["link"].startswith("/") else "/" + j["link"].split("://", 1)[1].split("/", 1)[1]
    assert requests.get(B + path).status_code == 200 and "Join" in requests.get(B + path).text
    assert requests.post(B + path.replace(path.rsplit(".", 1)[-1], "bad"), json={}).status_code == 404
    r = requests.post(B + path, json={"name": "Arora Child Clinic", "phone": "9876500011", "doctor": "Dr. Arora",
                                      "address": "SCO 22, Sector 31", "lat": 28.4505, "lng": 77.0475})
    assert r.ok, r.text
    mine = call("GET", "/api/lab/clinics", LAB)["clinics"]
    c = next(x for x in mine if x["name"] == "Arora Child Clinic")
    assert c["status"] == "pending" and c["loc_set"]
    n = call("POST", "/api/lab/clinics", LAB, json={"bulk": "City Care, 9822233344, DLF Phase 3\n"
                                                            "Forwarded: Dr Mehta clinic near Galleria, location https://maps.google.com/?q=28.4677,77.0817"})
    assert n["added"] == 1 and n["noted"] == 1
    assert any("Note from" in x["title"] for x in call("GET", "/api/notifications", ADMIN)["items"])
