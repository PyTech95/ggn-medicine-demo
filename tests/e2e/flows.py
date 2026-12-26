"""Steps that several scenarios share: who got the offer, the rider's taps, the lab's receipt."""
import time

from lib import Actor, expect, problem, step

ADMIN, OPS = "9810000999", "9810000998"
PATIENT, PATIENT2 = "9810000001", "9810000002"
LAB, CLINIC, SHOP, DIST = "9810000101", "9810000301", "9810000202", "9810000201"
AMIT, RAKESH, PRIYA, DEEPAK, SANJAY, SUNIL, VIKRAM, RAVI = ("9810000011", "9810000012", "9810000013", "9810000014",
                                                           "9810000015", "9810000016", "9810000017", "9810000018")


def booking(srv, bid):
    return srv.sql("SELECT * FROM bookings WHERE id=?", (bid,))[0]


def riders(srv):
    return {r["id"]: r for r in srv.sql("SELECT * FROM riders")}


def wait_state(srv, bid, states, secs=40, who="system"):
    states = (states,) if isinstance(states, str) else states
    t = time.time()
    while time.time() - t < secs:
        b = booking(srv, bid)
        if b["status"] in states:
            return b
        time.sleep(0.5)
    problem("stuck", who, f"booking {bid} is {booking(srv, bid)['status']}, expected {states} within {secs}s")
    return booking(srv, bid)


def offered_to(srv, bid, secs=25):
    """The rider row the job is offered to right now (waits for the dispatcher)."""
    t = time.time()
    while time.time() - t < secs:
        b = booking(srv, bid)
        if b["offer_rider_id"]:
            return riders(srv)[b["offer_rider_id"]]
        if b["rider_id"]:
            return riders(srv)[b["rider_id"]]
        time.sleep(0.5)
    problem("stuck", "dispatch", f"booking {bid} was offered to nobody in {secs}s (status {booking(srv, bid)['status']})")
    return None


def rider_actor(srv, br, r, **kw):
    return Actor(srv, br, "rider " + r["name"].split()[0], r["phone"], at=(r["lat"], r["lng"]), **kw)


def accept_offer(a, bid):
    a.go("#/r", 2600)
    ok = a.click(f"[onclick=\"offer({bid},'accept')\"]", 1500)
    b = booking(a.srv, bid)
    expect(b["status"] == "ASSIGNED", a.name, f"after Accept the job {bid} is {b['status']}")
    return ok


def open_job(a, bid, wait=3000):
    a.go(f"#/r/j/{bid}", wait)
    a.check_screen()


def tap_arrive(a, secs=60):
    """'Arrive' unlocks near the place; the simulated rider rides there."""
    t = time.time()
    while time.time() - t < secs:
        try:
            if a.p.locator("#arrbtn").count() and a.p.locator("#arrbtn").first.is_enabled():
                a.p.locator("#arrbtn").first.click()
                a.wait(2800)
                return True
        except Exception:
            pass
        a.wait(700)
    problem("stuck", a.name, "‘Arrive’ never unlocked: " + a.text("#jlive")[:120] + " | " + a.text("#jstep")[:160])
    return False


def at_lab_wait(a, bid, secs=60):
    t = time.time()
    while time.time() - t < secs:
        b = booking(a.srv, bid)
        r = riders(a.srv).get(b["rider_id"])
        lab = a.srv.sql("SELECT lat, lng FROM labs WHERE id=?", (b["lab_id"],))[0]
        if r and abs(r["lat"] - lab["lat"]) < 0.0015 and abs(r["lng"] - lab["lng"]) < 0.0015:
            return True
        time.sleep(0.7)
    problem("stuck", a.name, f"rider never reached the lab for booking {bid}")
    return False


def lab_receive(lab, box, otp, tubes, temp="5.5", expect_ok=True):
    lab.go("#/lab/receive", 1800)
    lab.fill("#rbox", box)
    lab.fill("#rotp", otp)
    lab.fill("#rtubes", tubes)
    lab.fill("#rtemp", temp)
    lab.expect_4xx = not expect_ok
    lab.click("button:has-text(\"Confirm receipt\")", 1500)
    t = lab.toast()
    lab.expect_4xx = False
    return t


# ---------------------------------------------------------------- quick set-ups through the API (no screens)
def api_book(srv, pay="cash", patient=PATIENT, test="Lipid Profile", lab_id=1, day=0):
    """A home collection booked by the patient. Returns the booking as the patient's app receives it."""
    home = srv.api("GET", "/api/patient/home", patient)
    addr, mem = home["addresses"][0], home["members"][0]
    tests = srv.api("GET", f"/api/labs/{lab_id}/tests")
    import datetime
    d = (datetime.date.fromisoformat(srv.api("GET", "/api/config")["today"]) + datetime.timedelta(days=day)).isoformat()
    free = [s for s in srv.api("GET", "/api/slots", params={"date": d, "zone": addr["zone_id"]}) if not s["full"] and not s.get("past")]
    if not free:
        problem("setup", "patient", f"no free slot on {d}")
        return None
    return srv.api("POST", "/api/bookings", patient, json={
        "member_id": mem["id"], "address_id": addr["id"], "lab_id": lab_id,
        "test_ids": [next(t["id"] for t in tests if t["name"] == test)], "date": d, "slot": free[0]["slot"],
        "contact_main": patient, "contact_alt": "9810012345", "pay_method": pay})


def api_assign(srv, bid, phone):
    rid = srv.sql("SELECT rider_id FROM users WHERE phone=?", (phone,))[0]["rider_id"]
    srv.api("POST", f"/api/admin/bookings/{bid}/assign", ADMIN, json={"rider_id": rid})
    return rid


def api_at(srv, phone, lat, lng):
    srv.api("POST", "/api/rider/location", phone, json={"lat": lat, "lng": lng, "accuracy": 10})


def api_job(srv, bid, phone, ok=True, **body):
    return srv.api("POST", f"/api/jobs/{bid}/action", phone, ok=ok, json=body)


def api_collect(srv, phone, pay="cash", patient=PATIENT):
    """A sample collected at the patient's door by this rider (his phone reports the position). Returns the booking row."""
    b = api_book(srv, pay, patient)
    bid = b["id"]
    api_assign(srv, bid, phone)
    api_job(srv, bid, phone, action="call_main", result="confirmed")
    api_job(srv, bid, phone, action="start_trip")
    api_at(srv, phone, b["lat"], b["lng"])
    api_job(srv, bid, phone, action="arrive")
    api_job(srv, bid, phone, action="verify", code=booking(srv, bid)["verify_code"])
    box = srv.api("GET", "/api/labels", params={"n": 1})[0]
    api_job(srv, bid, phone, action="collect", box_id=box, tubes=1, cash_collected=True, temp_c="5.5")
    return booking(srv, bid)


def api_to_lab(srv, bid, phone):
    """The rider rides to the lab and the lab receives the box."""
    if booking(srv, bid)["status"] == "COLLECTED":
        api_job(srv, bid, phone, action="to_lab")
    b = booking(srv, bid)
    lab = srv.sql("SELECT * FROM labs WHERE id=?", (b["lab_id"],))[0]
    api_at(srv, phone, lab["lat"], lab["lng"])
    lab_phone = srv.sql("SELECT phone FROM users WHERE role='lab' AND lab_id=? ORDER BY id", (b["lab_id"],))[0]["phone"]
    srv.api("POST", "/api/lab/receive", lab_phone, json={"box_id": b["box_id"], "otp": b["handover_otp"], "tubes": b["tubes"]})
    return booking(srv, bid)


def cash_with(srv, phone):
    return srv.api("GET", "/api/rider/home", phone)["earnings"]["cash_in_hand"]


def geo_alerts(srv):
    return [a for a in srv.api("GET", "/api/admin/dashboard", ADMIN)["alerts"] if a["kind"] == "geo"]
