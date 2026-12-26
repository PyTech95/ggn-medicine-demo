"""Admin's own work on a live day: a job no rider has taken, moving a collected box to another rider, cancelling a
paid booking and its refund, a rider application with documents, editing a rider whose name has an apostrophe,
cash deposited at the office, resolving an alert."""
import requests

from flows import *  # noqa: F401,F403
from lib import PHOTO, Actor, expect, problem, step


def run(srv, br):
    srv.api("POST", "/api/admin/settings", ADMIN, json={"settings": {"sim_speed": 150, "offer_window": 60}})
    ad = Actor(srv, br, "admin", ADMIN, desk=True)
    ad.go("#/admin", 4500)
    ad.check_screen("live operations")

    step("no collector is free: the booking waits and Admin assigns it by hand from the alert")
    cols = srv.sql("SELECT id, phone, name, status FROM riders WHERE skill='collector' AND active=1")
    srv.sql("UPDATE riders SET status='break' WHERE skill='collector'")
    b = api_book(srv)
    time.sleep(3)
    expect(booking(srv, b["id"])["status"] == "BOOKED", "dispatch", f"with nobody on duty the booking should wait, is {booking(srv, b['id'])['status']}")
    srv.sql("UPDATE riders SET status='available' WHERE phone=?", (PRIYA,))
    srv.sql("UPDATE bookings SET declined=? WHERE id=?", (str([r["id"] for r in cols]).replace(" ", ""), b["id"]))   # everyone was already tried
    ad.go("#/admin", 4500)
    row = f".alert:has-text(\"{b['code']}\")"
    expect(ad.has(row) and "waiting for a rider" in ad.text(row), "admin", "no ‘waiting for a rider’ alert: " + ad.text("#aalerts")[:300])
    pid = srv.sql("SELECT id FROM riders WHERE phone=?", (PRIYA,))[0]["id"]
    ad.p.select_option(f"{row} >> select", value=str(pid))
    ad.wait(2500)
    nb = booking(srv, b["id"])
    expect(nb["status"] == "ASSIGNED" and nb["rider_id"] == pid, "admin", f"assign from the alert: {nb['status']} rider {nb['rider_id']}")
    srv.sql("UPDATE riders SET status='available' WHERE skill='collector' AND status='break'")
    note = srv.sql("SELECT n.title FROM notifications n JOIN users u ON u.id=n.user_id WHERE u.rider_id=? ORDER BY n.id DESC LIMIT 1", (pid,))
    expect(note and "assigned" in note[0]["title"].lower(), "rider", f"the rider was not told about the job Admin gave her: {note}")
    srv.api("POST", f"/api/bookings/{b['id']}/cancel", PATIENT, json={"reason": "test"})

    step("a collected box is moved to another rider from the Bookings tab: first rider paid, cash stays with him")
    cash0 = cash_with(srv, AMIT)
    c = api_collect(srv, AMIT)
    ad.go("#/admin/bookings", 4500)
    ad.check_screen("bookings")
    sel = f"tr:has-text(\"{c['code']}\") >> select"
    expect(ad.has(sel), "admin", "the collected booking has no rider select in Bookings")
    ad.p.select_option(sel, value=str(pid))
    ad.wait(2500)
    nb = booking(srv, c["id"])
    expect(nb["rider_id"] == pid and nb["status"] == "TO_LAB", "admin", f"reassign of a collected box: {nb['status']} rider {nb['rider_id']}")
    expect(cash_with(srv, AMIT) == cash0 + c["cash_amount"], "money", "the cash moved to the new rider with the box")
    expect(srv.sql("SELECT COUNT(*) AS n FROM rider_credits WHERE booking_id=?", (c["id"],))[0]["n"] == 1, "money", "the first rider was not paid for his visit")
    ad.click(f"tr:has-text(\"{c['code']}\") >> button:has-text(\"Details\")", 1800)
    expect("moved the box" in ad.text(".mbox"), "admin", "the job log does not show who moved the box: " + ad.text(".mbox")[-300:])
    ad.check_screen("booking log")
    ad.js("closeModal()")
    api_to_lab(srv, c["id"], PRIYA)

    step("Admin cancels a paid booking; the refund waits in Finance and is approved there")
    p = api_book(srv, pay="online")
    srv.api("POST", f"/api/bookings/{p['id']}/pay", PATIENT, json={"result": "success"})
    expect(booking(srv, p["id"])["pay_status"] == "paid", "patient", "demo payment did not mark the booking paid")
    ad.go("#/admin/bookings", 4500)
    ad.click(f"tr:has-text(\"{p['code']}\") >> button:has-text(\"Details\")", 1800)
    ad.click(".mbox button[onclick*=adminCancel]", 1000)
    ad.p.select_option("#pbv", label="Patient asked to cancel")
    ad.click("#pbyes", 2500)
    nb = booking(srv, p["id"])
    expect(nb["status"] == "CANCELLED" and nb["refund_status"] == "pending" and nb["refund_amount"] == p["amount"], "admin",
           f"cancel of a paid booking: {nb['status']} refund {nb['refund_status']} {nb['refund_amount']}")
    ad.go("#/admin/finance", 4000)
    ad.click(f"tr:has-text(\"{p['code']}\") >> button:has-text(\"Approve refund\")", 900)
    ad.click("#cbyes", 2800)
    expect(booking(srv, p["id"])["refund_status"] in ("refunded", "done", "approved"), "admin", f"refund not approved: {booking(srv, p['id'])['refund_status']}")
    ad.check_screen("finance after refund")

    step("a new rider applies on the website with documents; Admin approves; he logs in with the password")
    files = {k: ("doc.jpg", open(PHOTO, "rb"), "image/jpeg") for k in ("dl", "rc")}
    r = requests.post(srv.B + "/api/rider/apply", data={"name": "Mohd. D'Souza", "phone": "9811200345", "skill": "collector",
                                                        "vehicle": "Bike", "vehicle_no": "hr26 zz 0001", "area": "Sector 45"}, files=files)
    expect(r.ok, "site", f"rider application refused: {r.status_code} {r.text[:200]}")
    r2 = requests.post(srv.B + "/api/rider/apply", data={"name": "No Docs", "phone": "9811200346", "skill": "collector"})
    expect(r2.status_code == 400, "site", "a rider application without a licence was accepted")
    ad.go("#/admin/riders", 4500)
    ad.check_screen("riders")
    card = ad.text(".alert:has-text(\"Mohd. D'Souza\")")
    expect("Mohd. D'Souza" in card and "Driving licence" in card, "admin", "the application with its documents is not on the Riders page: " + card[:300])
    ad.click(".alert:has-text(\"Mohd. D'Souza\") >> button:has-text(\"Approve\")", 1200)
    ad.fill("#ar", "12")
    ad.click("#asave", 2800)
    pw = ad.js("() => (document.querySelector('.mbox .big-code')||{}).textContent") or ""
    nr = srv.sql("SELECT * FROM riders WHERE phone='9811200345'")
    expect(nr and nr[0]["rate"] == 12 and nr[0]["kyc_status"] == "approved" and len(pw) >= 6, "admin", f"approve: rider {nr and nr[0]['name']} password shown: {bool(pw)}")
    ad.js("closeModal()")
    if pw:
        lg = requests.post(srv.B + "/api/auth/password-login", json={"ident": "9811200345", "password": pw})
        expect(lg.ok and lg.json()["user"]["role"] == "rider", "rider", f"the new rider cannot log in with the password Admin was shown: {lg.status_code} {lg.text[:120]}")

    step("Admin edits the rider (apostrophe in the name); a letter in the pay field is refused with a message")
    ad.go("#/admin/riders", 4500)
    ad.click("tr:has-text(\"Mohd. D'Souza\") >> button:has-text(\"Edit\")", 1200)
    expect(ad.js("() => (document.querySelector('#rn')||{}).value") == "Mohd. D'Souza", "admin", "Edit does not open for a rider with an apostrophe in the name")
    ad.fill("#rr", "abc")
    msg = ad.refused(lambda: ad.click("#rsave", 1500))
    expect("numbers" in msg, "admin", f"a letter in ‘₹ per km’ should be refused with a message, said {msg!r}")
    ad.fill("#rr", "11")
    ad.fill("#rvn", "HR26 ZZ 0002")
    ad.click("#rsave", 2500)
    expect(srv.sql("SELECT rate, vehicle_no FROM riders WHERE phone='9811200345'")[0] == {"rate": 11.0, "vehicle_no": "HR26 ZZ 0002"}, "admin", "rider edit not saved")
    docs = ad.has("tr:has-text(\"Mohd. D'Souza\") >> button:has-text(\"verified\")")
    if docs:
        ad.click("tr:has-text(\"Mohd. D'Souza\") >> button:has-text(\"verified\")", 1200)
        expect("Driving licence" in ad.text(".mbox"), "admin", "the documents dialog does not open for a rider with an apostrophe in the name")
        ad.js("closeModal()")
    else:
        problem("missing", "admin", "no documents button on the approved rider's row")

    step("cash a rider deposits at the office is recorded; an alert is resolved")
    held = cash_with(srv, AMIT)
    if held:
        ad.go("#/admin/finance", 4000)
        amit = srv.sql("SELECT name FROM riders WHERE phone=?", (AMIT,))[0]["name"]
        ad.click(f"tr:has-text(\"{amit}\") >> button:has-text(\"Cash deposited\")", 900)
        ad.fill("#pbv", "RCPT-77")
        ad.click("#pbyes", 2800)
        expect(cash_with(srv, AMIT) == 0, "admin", "the deposit did not clear the rider's cash")
        dep = srv.sql("SELECT amount, ref FROM cash_deposits ORDER BY id DESC LIMIT 1")[0]
        expect(dep["amount"] == held and dep["ref"] == "RCPT-77", "admin", f"deposit recorded wrongly: {dep}")
    srv.sql("INSERT INTO alerts(ts,kind,text) VALUES(strftime('%s','now'),'geo','Test alert to resolve')")
    ad.go("#/admin", 4500)
    ad.click(".alert:has-text(\"Test alert to resolve\") >> button:has-text(\"Resolve\")", 2500)
    expect(not ad.has(".alert:has-text(\"Test alert to resolve\")"), "admin", "a resolved alert is still on the board")
    ad.close()
