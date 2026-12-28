"""Every point where one person gives something to another: rider → rider, rider → lab, distributor → rider →
customer, shop ⇄ distributor, and what happens to the cash and the pay when a job changes hands.

Starts its own server on a fresh demo database, at 11:00 IST on the test clock.

    pytest -q tests/test_handovers.py
"""
import os
import subprocess
import sys
import tempfile
import time

import pytest
import requests

PORT = 8767
B = f"http://127.0.0.1:{PORT}"
PATIENT, LAB_A, LAB_B, ADMIN, DIST, SHOP, CLINIC = ("9810000001", "9810000101", "9810000102", "9810000999",
                                                   "9810000201", "9810000202", "9810000301")
AMIT, RAKESH, PRIYA, SUNIL = "9810000011", "9810000012", "9810000013", "9810000016"


@pytest.fixture(scope="module", autouse=True)
def server():
    data = tempfile.mkdtemp()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(root, "tests"))
    from clock import Clock
    env = dict(os.environ, DATA_DIR=data, DEMO_MODE="1", **Clock("11:00").env())
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "app:app", "--port", str(PORT)], cwd=root, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            if requests.get(B + "/healthz", timeout=1).ok:
                break
        except requests.RequestException:
            time.sleep(0.25)
    # riders ride only when their phone says so, and offers do not expire while a test is thinking
    call("POST", "/api/admin/settings", ADMIN, json={"settings": {"offer_window": 600}})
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
    assert r.status_code < 500, f"{method} {path} → {r.status_code} {r.text[:300]}"      # never a server error
    if ok:
        assert r.status_code < 400, f"{method} {path} → {r.status_code} {r.text[:300]}"
    else:
        assert r.status_code >= 400, f"{method} {path} should have been refused, got {r.status_code} {r.text[:200]}"
    return r.json() if r.headers.get("content-type", "").startswith("application/json") else r


def rider(phone):
    return next(r for r in call("GET", "/api/admin/riders", ADMIN)["riders"] if r["phone"] == phone)


def at(phone, lat, lng):
    """The rider's phone reports this position (small steps, as a real ride does)."""
    call("POST", "/api/rider/location", phone, json={"lat": lat, "lng": lng, "accuracy": 10})


def act(bid, phone, ok=True, **body):
    return call("POST", f"/api/jobs/{bid}/action", phone, ok=ok, json=body)


def book_home(pay="cash"):
    home = call("GET", "/api/patient/home", PATIENT)
    addr, mem = home["addresses"][0], home["members"][0]
    tests = call("GET", "/api/labs/1/tests")
    cfg = call("GET", "/api/config")
    free = [s for s in call("GET", "/api/slots", params={"date": cfg["today"], "zone": addr["zone_id"]})
            if not s["full"] and not s["past"]]
    assert free, "no free slot today on the 11:00 test clock"
    b = call("POST", "/api/bookings", PATIENT, json={
        "member_id": mem["id"], "address_id": addr["id"], "lab_id": 1,
        "test_ids": [next(t["id"] for t in tests if t["name"] == "Lipid Profile")], "date": cfg["today"],
        "slot": free[0]["slot"], "contact_main": PATIENT, "pay_method": pay})
    return b


def collect(phone, pay="cash"):
    """A home sample collected by this rider, standing at the patient's door. Returns the booking as Admin sees it."""
    b = book_home(pay)
    bid = b["id"]
    call("POST", f"/api/admin/bookings/{bid}/assign", ADMIN, json={"rider_id": rider(phone)["id"]})
    act(bid, phone, action="call_main", result="confirmed")
    act(bid, phone, action="start_trip")
    at(phone, b["lat"], b["lng"])
    act(bid, phone, action="arrive")
    act(bid, phone, action="verify", code=call("GET", f"/api/bookings/{bid}", PATIENT)["verify_code"])
    box = call("GET", "/api/labels", params={"n": 1})[0]
    j = act(bid, phone, action="collect", box_id=box, tubes=1, cash_collected=True, temp_c="5.5")
    assert j["status"] == "COLLECTED"
    return call("GET", f"/api/bookings/{bid}", ADMIN)


def cash_of(phone):
    return call("GET", "/api/rider/home", phone)["earnings"]["cash_in_hand"]


def geo_alerts():
    return [a for a in call("GET", "/api/admin/dashboard", ADMIN)["alerts"] if a["kind"] == "geo"]


# ------------------------------------------------------------------ rider → rider
def test_rider_hands_samples_to_another_rider_with_a_code():
    for ph in (AMIT, PRIYA, RAKESH):
        call("POST", "/api/rider/duty", ph, json={"status": "available"})
    cash_a0, cash_p0 = cash_of(AMIT), cash_of(PRIYA)
    b = collect(AMIT)
    bid, amount = b["id"], b["cash_amount"]
    assert amount > 0 and cash_of(AMIT) == cash_a0 + amount

    # the bag: Amit sees his sample and the riders who are on duty; someone off duty is not offered and is refused
    call("POST", "/api/rider/duty", RAKESH, json={"status": "break"})
    bag = call("GET", "/api/rider/bag", AMIT)
    ids = [s["id"] for g in bag["groups"] for s in g["samples"]]
    assert bid in ids
    names = [p["name"] for p in bag["peers"]]
    assert rider(PRIYA)["name"] in names and rider(RAKESH)["name"] not in names
    no = call("POST", "/api/rider/handover", AMIT, ok=False, json={"rider_id": rider(RAKESH)["id"], "booking_ids": [bid]})
    assert "not on duty" in no["error"]
    assert "another rider" in call("POST", "/api/rider/handover", AMIT, ok=False,
                                   json={"rider_id": rider(AMIT)["id"], "booking_ids": [bid]})["error"]

    # step 1: Amit starts the handover. Nothing moves yet: the box is still his.
    h = call("POST", "/api/rider/handover", AMIT, json={"rider_id": rider(PRIYA)["id"], "booking_ids": [bid]})
    assert h["count"] == 1 and len(h["code"]) == 4
    assert call("GET", f"/api/bookings/{bid}", ADMIN)["rider"]["name"] == rider(AMIT)["name"]
    mine = next(s for g in call("GET", "/api/rider/bag", AMIT)["groups"] for s in g["samples"] if s["id"] == bid)
    assert mine["handover"] == {"to_name": rider(PRIYA)["name"], "code": h["code"]}
    inc = call("GET", "/api/rider/bag", PRIYA)["incoming"]
    assert len(inc) == 1 and inc[0]["from_name"] == rider(AMIT)["name"] and inc[0]["samples"][0]["id"] == bid
    # the receiver must hear the code from the giver: it is not in what his app is sent
    assert set(inc[0]) == {"from_id", "from_name", "ts", "labs", "samples"}
    assert set(inc[0]["samples"][0]) == {"id", "code", "box", "count", "unit"}
    assert bid not in [j["id"] for j in call("GET", "/api/rider/home", PRIYA)["jobs"]]

    # Amit can take it back; Priya can say no; in both cases the box stays with Amit
    assert call("POST", "/api/rider/handover/cancel", AMIT, json={"booking_ids": [bid]})["count"] == 1
    assert call("GET", "/api/rider/bag", PRIYA)["incoming"] == []
    h = call("POST", "/api/rider/handover", AMIT, json={"rider_id": rider(PRIYA)["id"], "booking_ids": [bid]})
    assert call("POST", "/api/rider/handover/decline", PRIYA, json={"from_id": rider(AMIT)["id"]})["count"] == 1
    assert "Nothing is waiting" in call("POST", "/api/rider/handover/accept", PRIYA, ok=False,
                                        json={"from_id": rider(AMIT)["id"], "code": h["code"]})["error"]

    # step 2: with the right code the box moves to Priya; a wrong code is refused
    h = call("POST", "/api/rider/handover", AMIT, json={"rider_id": rider(PRIYA)["id"], "booking_ids": [bid]})
    wrong = "0000" if h["code"] != "0000" else "1111"
    assert "does not match" in call("POST", "/api/rider/handover/accept", PRIYA, ok=False,
                                    json={"from_id": rider(AMIT)["id"], "code": wrong})["error"]
    assert call("POST", "/api/rider/handover/accept", PRIYA, json={"from_id": rider(AMIT)["id"], "code": h["code"]})["count"] == 1
    after = call("GET", f"/api/bookings/{bid}", ADMIN)
    assert after["rider"]["name"] == rider(PRIYA)["name"] and after["status"] == "COLLECTED"
    assert any("confirmed with the code" in e["text"] for e in after["events"])
    assert bid in [j["id"] for j in call("GET", "/api/rider/home", PRIYA)["jobs"]]
    ha = call("GET", "/api/rider/home", AMIT)
    assert bid not in [j["id"] for j in ha["jobs"]]

    # money: the cash stays in Amit's name, and Amit is paid for the visit he did
    assert cash_of(AMIT) == cash_a0 + amount and cash_of(PRIYA) == cash_p0
    a = rider(AMIT)
    credit = next(c for c in ha["handed"] if c["code"] == b["code"])
    assert credit["amount"] == round(credit["km"] * a["rate"] + a["per_job"], 2) and credit["amount"] > 0
    assert ha["earnings"]["handed_over"] >= 1

    # Priya takes it to the lab. Her phone still shows the patient's street: the lab is not blocked, Admin is told.
    n_alerts = len(geo_alerts())
    j = act(bid, PRIYA, action="to_lab")
    assert "not found" not in str(call("POST", "/api/lab/receive", LAB_A, ok=False, json={"box_id": "", "otp": j["handover_otp"], "tubes": 1}))
    assert "does not match" in call("POST", "/api/lab/receive", LAB_A, ok=False,
                                    json={"box_id": after["box_id"], "otp": "0000" if j["handover_otp"] != "0000" else "1111", "tubes": 1})["error"]
    assert "Count" in call("POST", "/api/lab/receive", LAB_A, ok=False,
                           json={"box_id": after["box_id"], "otp": j["handover_otp"], "tubes": "two"})["error"]
    r = call("POST", "/api/lab/receive", LAB_A, json={"box_id": after["box_id"], "otp": j["handover_otp"], "tubes": 1})
    assert r["ok"] and not r["mismatch"]
    done = call("GET", f"/api/bookings/{bid}", ADMIN)
    assert done["status"] == "DELIVERED" and any("phone showed" in e["text"] for e in done["events"])
    assert len(geo_alerts()) == n_alerts + 1
    p = rider(PRIYA)
    assert done["rider_pay"] == round(done["rider_km"] * p["rate"], 2)      # the carrier is paid km; the visit fee was Amit's

    # payout: Amit's handed-over visit is paid and his cash is adjusted; Priya's payout does not carry Amit's cash
    due = {x["rider"]["id"]: x for x in call("GET", "/api/admin/finance", ADMIN)["payouts_due"]}
    assert due[a["id"]]["cash_in_hand"] >= amount and due[a["id"]]["handed_over"] >= 1
    earned = due[a["id"]]["earned"]
    call("POST", "/api/admin/payouts", ADMIN, json={"rider_id": a["id"], "ref": "NEFT-HANDOVER"})
    ea = call("GET", "/api/rider/home", AMIT)["earnings"]
    assert ea["cash_in_hand"] == 0 and ea["unpaid"] == 0 and ea["handed_over"] == 0 and earned >= credit["amount"]
    assert cash_of(PRIYA) == cash_p0


def test_admin_moving_a_collected_box_pays_the_first_rider_and_leaves_his_cash():
    for ph in (AMIT, PRIYA):
        call("POST", "/api/rider/duty", ph, json={"status": "available"})
    cash_a0, cash_p0 = cash_of(AMIT), cash_of(PRIYA)
    b = collect(AMIT)
    call("POST", f"/api/admin/bookings/{b['id']}/assign", ADMIN, json={"rider_id": rider(PRIYA)["id"]})
    after = call("GET", f"/api/bookings/{b['id']}", ADMIN)
    assert after["rider"]["name"] == rider(PRIYA)["name"] and after["status"] == "TO_LAB"
    assert cash_of(AMIT) == cash_a0 + b["cash_amount"] and cash_of(PRIYA) == cash_p0
    assert any(c["code"] == b["code"] for c in call("GET", "/api/rider/home", AMIT)["handed"])
    call("POST", "/api/lab/receive", LAB_A, json={"box_id": after["box_id"], "otp": after["handover_otp"], "tubes": 1})


# ------------------------------------------------------------------ a wrong map pin must not strand the rider
def test_rider_far_from_the_pin_can_still_arrive_and_admin_is_told():
    call("POST", "/api/rider/duty", RAKESH, json={"status": "available"})
    b = book_home()
    bid = b["id"]
    call("POST", f"/api/admin/bookings/{bid}/assign", ADMIN, json={"rider_id": rider(RAKESH)["id"]})
    act(bid, RAKESH, action="call_main", result="confirmed")
    act(bid, RAKESH, action="start_trip")
    at(RAKESH, b["lat"] + 0.009, b["lng"])            # about 1 km from the pin
    no = act(bid, RAKESH, ok=False, action="arrive")
    assert "away" in no["error"] and "1.0 km" in no["error"]
    n = len(geo_alerts())
    j = act(bid, RAKESH, action="arrive", override=True)
    assert j["status"] == "ARRIVED"
    ev = call("GET", f"/api/bookings/{bid}", ADMIN)["events"]
    assert any("marked by the rider" in e["text"] and "1.0 km" in e["text"] for e in ev)
    assert len(geo_alerts()) == n + 1
    # the patient's code is still needed at the door: the override opens nothing by itself
    assert "does not match" in act(bid, RAKESH, ok=False, action="verify", code="0000" if
                                   call("GET", f"/api/bookings/{bid}", PATIENT)["verify_code"] != "0000" else "1111")["error"]
    call("POST", f"/api/bookings/{bid}/cancel", PATIENT, ok=None, json={"reason": "test"}) if False else None


# ------------------------------------------------------------------ distributor → rider → customer
def test_distributor_can_always_pass_the_delivery_otp_on():
    d = call("GET", "/api/dist/home", DIST)
    rc = d["recipients"][0]
    o = call("POST", "/api/dist/orders", DIST, json={"recipient_id": rc["id"], "items": [{"name": "Paracetamol 650 mg", "qty": 2}],
                                                     "invoice_no": "T/OTP/1", "packages": 1, "cod_amount": "0"})
    # SMS is not connected on a new server: the sender sees the OTP, and the order says the SMS did not go
    assert len(o["pod_otp"]) == 4 and o["flags"]["otp_sms"] is False and o["contact_main"] == rc["phone"]
    row = next(x for x in call("GET", "/api/dist/home", DIST)["orders"] if x["id"] == o["id"])
    assert row["pod_otp"] == o["pod_otp"]
    # the public tracking link never shows it
    tr = requests.get(B + o["track_url"].replace("/t/", "/api/track/")).json()
    assert "pod_otp" not in tr
    # rider picks up, cannot deliver; the distributor asks for another try: a new OTP, and the sender sees the new one
    sunil = rider(SUNIL)
    call("POST", "/api/rider/duty", SUNIL, json={"status": "available"})
    call("POST", f"/api/admin/bookings/{o['id']}/assign", ADMIN, json={"rider_id": sunil["id"]})
    act(o["id"], SUNIL, action="start_trip")
    at(SUNIL, d["distributor"]["lat"], d["distributor"]["lng"])
    act(o["id"], SUNIL, action="arrive")
    assert "packages" in act(o["id"], SUNIL, ok=False, action="pickup", packages="x")["error"]
    act(o["id"], SUNIL, action="pickup", packages=1)
    act(o["id"], SUNIL, action="fail", reason="Shop closed")
    call("POST", f"/api/dist/orders/{o['id']}/reattempt", DIST)
    again = call("GET", f"/api/bookings/{o['id']}", DIST)
    assert again["status"] == "OUT_FOR_DELIVERY" and again["pod_otp"] != o["pod_otp"] and again["attempt"] == 2
    at(SUNIL, rc["lat"], rc["lng"])
    act(o["id"], SUNIL, action="arrive_drop")
    assert "does not match" in act(o["id"], SUNIL, ok=False, action="deliver", otp=o["pod_otp"], receiver="Counter")["error"]
    done = act(o["id"], SUNIL, action="deliver", otp=again["pod_otp"], receiver="Counter")
    assert done["status"] == "DELIVERED"
    assert "pod_otp" not in call("GET", f"/api/bookings/{o['id']}", DIST)      # nothing to pass on once it is closed


def test_order_import_reports_bad_lines_instead_of_failing():
    d = call("GET", "/api/dist/home", DIST)
    name = d["recipients"][0]["name"]
    csv = ("recipient,invoice_no,invoice_value,cod_amount,packages,cold_chain,items\n"
           f"{name},T/IMP/1,900,0,1,no,Paracetamol 650 mg x 2\n"
           "Nobody Chemist,T/IMP/2,100,0,1,no,ORS x 1\n"
           f"{name},T/IMP/3,abc,0,x,no,ORS x 1\n"
           f"{name},,,,,,\n")
    r = call("POST", "/api/dist/orders/import", DIST, json={"csv": csv})
    assert len(r["created"]) == 1
    errs = " | ".join(r["errors"])
    assert "Nobody Chemist" in errs and "Line 4" in errs and "abc" in errs and "not a number" in errs and "Line 5" in errs
    for bad in ({"recipient_id": "x"}, {"recipient_id": d["recipients"][0]["id"], "items": [{"name": "A", "qty": "many"}]}):
        assert "error" in call("POST", "/api/dist/orders", DIST, ok=False, json=bad)


def test_names_with_apostrophes_are_kept_as_typed():
    call("POST", "/api/dist/products", DIST, json={"name": "Dr. Reddy's ORS \"Orange\"", "pack": "Box of 10's", "mrp": 220})
    p = next(x for x in call("GET", "/api/dist/home", DIST)["products"] if x["name"].startswith("Dr. Reddy"))
    call("POST", "/api/dist/products", DIST, json={"id": p["id"], "name": p["name"], "pack": p["pack"], "mrp": 220,
                                                   "rate": 180, "stock": 40})
    p = next(x for x in call("GET", "/api/dist/home", DIST)["products"] if x["id"] == p["id"])
    assert p["name"] == "Dr. Reddy's ORS \"Orange\"" and p["pack"] == "Box of 10's" and p["stock"] == 40 and p["rate"] == 180


# ------------------------------------------------------------------ shop ⇄ distributor
def test_bulk_order_never_takes_more_than_the_stock_and_the_shop_gets_the_otp():
    name = d_name = call("GET", "/api/dist/home", DIST)["distributor"]["name"]
    call("POST", "/api/dist/products", DIST, json={"name": "Bulk Test Syrup", "pack": "100 ml", "mrp": 100})
    p = next(x for x in call("GET", "/api/dist/home", DIST)["products"] if x["name"] == "Bulk Test Syrup")
    save = lambda stock: call("POST", "/api/dist/products", DIST, json={"id": p["id"], "name": p["name"], "pack": p["pack"],
                                                                        "mrp": 100, "rate": 80, "stock": stock})
    save(12)
    row = next(x for x in call("GET", "/api/b2b/catalog", SHOP, params={"s": "Bulk Test"}) if x["dist_name"] == d_name)
    over = call("POST", "/api/b2b/orders", SHOP, ok=False, json={"dist_id": row["dist_id"], "items": [{"product_id": row["id"], "qty": 13}]})
    assert "12 in stock" in over["error"]
    po = call("POST", "/api/b2b/orders", SHOP, json={"dist_id": row["dist_id"], "items": [{"product_id": row["id"], "qty": 10}],
                                                     "note": "bulk-1"})
    assert po["status"] == "REQUESTED" and po["total"] == 800
    save(4)             # sold over the counter meanwhile
    no = call("POST", f"/api/b2b/orders/{po['id']}/accept", DIST, ok=False)
    assert "Not enough stock" in no["error"] and "4 in stock" in no["error"]
    stock = lambda: next(x for x in call("GET", "/api/dist/home", DIST)["products"] if x["id"] == p["id"])["stock"]
    assert stock() == 4                 # a refused accept takes nothing off the shelf
    save(12)
    call("POST", f"/api/b2b/orders/{po['id']}/accept", DIST)
    assert stock() == 2
    mine = next(o for o in call("GET", "/api/b2b/orders", SHOP) if o["id"] == po["id"])
    theirs = next(o for o in call("GET", "/api/b2b/orders", DIST) if o["id"] == po["id"])
    assert mine["status"] == "DISPATCHED" and len(mine["delivery"]["otp"]) == 4 and "otp" not in theirs["delivery"]
    # a second order is cancelled by the shop: the distributor is told
    po2 = call("POST", "/api/b2b/orders", SHOP, json={"dist_id": row["dist_id"], "items": [{"product_id": row["id"], "qty": 1}]})
    call("POST", f"/api/b2b/orders/{po2['id']}/cancel", SHOP)
    assert any("cancelled" in n["body"] and po2["code"] in n["body"] for n in call("GET", "/api/notifications", DIST)["items"])
    assert name


# ------------------------------------------------------------------ labs and clinics
def test_a_lab_sees_and_collects_only_from_clinics_it_may_serve():
    c = call("POST", "/api/lab/clinics", LAB_A, json={"name": "Dr. Mehta's Clinic", "phone": "9811122233", "doctor": "Dr. Mehta",
                                                      "address": "SCO 5, Sector 31", "maps_link": "https://maps.google.com/?q=28.4530,77.0510"})
    pend = next(x for x in call("GET", "/api/admin/pending-clinics", ADMIN) if x["name"] == "Dr. Mehta's Clinic")
    call("POST", f"/api/admin/clinics/{pend['id']}/activate", ADMIN)
    a_ids = [x["id"] for x in call("GET", "/api/lab/home", LAB_A)["clinics"]]
    b_ids = [x["id"] for x in call("GET", "/api/lab/home", LAB_B)["clinics"]]
    assert pend["id"] in a_ids and pend["id"] not in b_ids
    assert set(call("GET", "/api/lab/home", LAB_B)["clinics"][0]) == {"id", "name", "sector", "lat", "lng"}
    assert "pickup point" in call("POST", "/api/lab/pickup", LAB_B, ok=False, json={"clinic_id": pend["id"], "boxes": 1})["error"]
    pk = call("POST", "/api/lab/pickup", LAB_A, json={"clinic_id": pend["id"], "boxes": "2", "deadline_min": "abc"})
    assert pk["type"] == "transport" and pk["boxes"] == 2
    assert c


def test_public_config_gives_no_partner_contact_details():
    cl = call("GET", "/api/config")["clinics"]
    assert cl and all(set(x) == {"id", "name", "sector", "lat", "lng"} for x in cl)


def test_clinic_pickup_goes_to_the_lab_with_the_otp_and_can_change_riders_on_the_way():
    for ph in (SUNIL, AMIT):
        call("POST", "/api/rider/duty", ph, json={"status": "available"})
    home = call("GET", "/api/clinic/home", CLINIC)
    lab = home["labs"][0]
    assert "labs open" in call("POST", "/api/clinic/pickups", CLINIC, ok=False, json={"lab_id": 9999})["error"]
    pk = call("POST", "/api/clinic/pickups", CLINIC, json={"lab_id": lab["id"], "samples": 6, "boxes": 1, "deadline_min": 120})
    bid = pk["id"]
    call("POST", f"/api/admin/bookings/{bid}/assign", ADMIN, json={"rider_id": rider(SUNIL)["id"]})
    act(bid, SUNIL, action="start_trip")
    at(SUNIL, home["clinic"]["lat"], home["clinic"]["lng"])
    act(bid, SUNIL, action="arrive")
    box = call("GET", "/api/labels", params={"n": 1})[0]
    assert "count" in act(bid, SUNIL, ok=False, action="collect", box_id=box, tubes="")["error"]
    act(bid, SUNIL, action="collect", box_id=box, tubes=1)
    # the clinic's box is in Sunil's bag and can go to a rider who is heading to that lab
    bag = call("GET", "/api/rider/bag", SUNIL)
    assert bid in [s["id"] for g in bag["groups"] for s in g["samples"]]
    h = call("POST", "/api/rider/handover", SUNIL, json={"rider_id": rider(AMIT)["id"], "booking_ids": [bid]})
    call("POST", "/api/rider/handover/accept", AMIT, json={"from_id": rider(SUNIL)["id"], "code": h["code"]})
    j = act(bid, AMIT, action="to_lab")
    lab_phone = LAB_A if lab["id"] == 1 else LAB_B
    other = LAB_B if lab_phone == LAB_A else LAB_A
    assert "another lab" in call("POST", "/api/lab/receive", other, ok=False, json={"box_id": box, "otp": j["handover_otp"], "tubes": 1})["error"]
    r = call("POST", "/api/lab/receive", lab_phone, json={"box_id": box, "otp": j["handover_otp"], "tubes": 1})
    assert r["ok"]
    hist = next(p for p in call("GET", "/api/clinic/home", CLINIC)["pickups"] if p["id"] == bid)
    assert hist["status"] == "DELIVERED"
    assert hist["samples"] == 6 and hist["tubes"] == 1      # the clinic's own count stays when the rider counts boxes
