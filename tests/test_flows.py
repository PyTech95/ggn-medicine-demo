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
    env = dict(os.environ, DATA_DIR=data, DEMO_MODE="1")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
    r = requests.post(B + "/api/rider/apply", data={"name": "Test Rider", "phone": "9811122233", "skill": "collector",
                                                    "vehicle": "Bike", "area": "Sector 56"},
                      files={"dl": ("dl.jpg", b"\xff\xd8\xff fake", "image/jpeg")})
    assert r.ok, r.text
    apps = call("GET", "/api/admin/riders", ADMIN)["applications"]
    a = next(x for x in apps if x["phone"] == "9811122233")
    call("POST", f"/api/admin/rider-apps/{a['id']}/approve", ADMIN, json={"territory_id": "T5", "rate": 10})
    assert any(x["name"] == "Test Rider" and x["territory_id"] == "T5" for x in call("GET", "/api/admin/riders", ADMIN)["riders"])


def test_admin_views_and_exports():
    for path in ("/api/admin/dashboard", "/api/admin/analytics?days=30", "/api/admin/staff", "/api/admin/partners",
                 "/api/admin/coupons", "/api/admin/summary", "/api/admin/bookings?status=open"):
        call("GET", path, ADMIN)
    for kind in ("bookings", "riders", "deliveries", "payouts"):
        r = requests.get(B + f"/api/admin/export/{kind}.csv", params={"t": login(ADMIN)})
        assert r.status_code == 200 and r.text.count("\n") > 1
    assert requests.get(B + "/api/admin/dashboard").status_code == 401
    assert call("GET", "/api/admin/dashboard", PATIENT, ok=False)["error"]
