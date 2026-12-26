"""Medicines, deep: the patient sends a prescription to a shop, the shop quotes with a cheaper generic, the patient
approves with cash on delivery, the rider collects from the shop with the one order OTP, a failed attempt and a second
try, delivery, rating; then a shop that declines, a shop that does not answer in time, and the shop at night."""
from flows import *  # noqa: F401,F403
from lib import Actor, expect, problem, step


def med(srv, oid):
    return srv.sql("SELECT * FROM med_orders WHERE id=?", (oid,))[0]


def last_med(srv):
    return srv.sql("SELECT * FROM med_orders ORDER BY id DESC LIMIT 1")[0]


def run(srv, br):
    srv.api("POST", "/api/admin/settings", ADMIN, json={"settings": {"sim_speed": 150, "offer_window": 90}})
    pt = Actor(srv, br, "patient", PATIENT)
    sh = Actor(srv, br, "shop", SHOP, desk=True)
    n0 = last_med(srv)["id"]

    step("patient: writes the medicines, attaches the prescription and chooses the shop")
    pt.go("#/p/meds", 3200)
    pt.check_screen("medicines")
    pt.click("Upload prescription", 2200)
    expect(pt.has("Swansetu Partner Pharmacy"), "patient", "the partner pharmacy is not offered: " + pt.text("#mshops")[:200])
    pt.check_screen("order medicines dialog")
    pt.js("() => document.querySelectorAll('input[name=mshop]').forEach(c => { const on = c.closest('label').textContent.includes('Swansetu Partner Pharmacy'); if (c.checked !== on) c.click(); })")
    msg = pt.refused(lambda: pt.click("#mgo", 1200))
    expect("prescription" in msg.lower(), "patient", f"an empty order should ask for the prescription or the medicines, said {msg!r}")
    pt.fill("#mrq", "Telmisartan 40 mg, 2 strips; Dolo 650, 1 strip")
    pt.upload("#mrx")
    pt.click("#mgo", 2800)
    mo = last_med(srv)
    expect(mo["id"] > n0 and mo["status"] == "RX_REVIEW" and "Telmisartan" in mo["request"] and len(mo["rx"]) > 4, "patient",
           f"order not created as sent: {mo['status']} rx {mo['rx']}")
    oid, code = mo["id"], mo["code"]
    expect(pt.has(code) and pt.has("is checking your prescription"), "patient", "the new order is not on the patient's screen: " + pt.text("#pm")[:300])

    step("shop: opens the request and the prescription, sends a quote with a cheaper generic")
    sh.go("#/dist/meds", 3500)
    sh.check_screen("shop patient orders")
    row = sh.text(f"tr:has-text(\"{code}\")")
    expect("Prescription 1" in row and "Reply by" in row, "shop", "the request row does not show the prescription and the reply time: " + row[:200])
    sh.click(f"tr:has-text(\"{code}\") >> button:has-text(\"Send quote\")", 1500)
    expect("Telmisartan" in sh.text(".mbox"), "shop", "the quote dialog does not show what the patient wrote")
    q = "#qlines .qrow >> nth=%d >> input >> nth=%d"
    sh.fill(q % (0, 0), "Telma 40")
    sh.fill(q % (0, 1), "Strip of 15")
    sh.fill(q % (0, 2), "2")
    sh.fill(q % (0, 3), "0")
    msg = sh.refused(lambda: sh.click("#qgo", 1200))
    expect("price" in msg.lower(), "shop", f"a quote with price 0 should be refused, said {msg!r}")
    sh.fill(q % (0, 3), "120")
    sh.fill(q % (0, 5), "Telmisartan 40 mg (generic)")
    sh.fill(q % (0, 6), "70")
    sh.click("#qadd", 500)
    sh.fill(q % (1, 0), "Dolo 650")
    sh.fill(q % (1, 1), "Strip of 15")
    sh.fill(q % (1, 2), "1")
    sh.fill(q % (1, 3), "32")
    sh.click("#qgo", 2500)
    mo = med(srv, oid)
    expect(mo["status"] == "QUOTED" and mo["subtotal"] == 272 and mo["total"] >= 272, "shop", f"quote not saved: {mo['status']} subtotal {mo['subtotal']} total {mo['total']}")

    step("patient: sees the price, switches to the generic, approves with cash on delivery")
    pt.go("#/p/meds", 3200)
    card = pt.text(f".card:has-text(\"{code}\")")
    expect("Telma 40" in card and "Approve" in card and "Save ₹100" in card.replace(",", ""), "patient", "the quote card does not show the items, Approve and the saving: " + card[:300])
    pt.click(f".card:has-text(\"{code}\") >> input[type=checkbox] >> nth=0", 2500)
    mo2 = med(srv, oid)
    expect(mo2["subtotal"] == 172, "patient", f"after choosing the generic the subtotal should be 172, is {mo2['subtotal']}")
    pt.wait(1200)
    pt.click(f".card:has-text(\"{code}\") >> button:has-text(\"Approve\")", 1200)
    pt.check_screen("approve dialog")
    pt.p.check("input[name=mpay][value=cod]")
    pt.click("#mapp", 2800)
    mo = med(srv, oid)
    expect(mo["status"] == "CONFIRMED" and mo["booking_id"] and mo["pay_method"] == "cod", "patient", f"approve: {mo['status']} booking {mo['booking_id']}")
    if not mo["booking_id"]:
        pt.close(); sh.close()
        return
    bid = mo["booking_id"]
    b = booking(srv, bid)
    otp = b["handover_otp"]
    expect(b["subtype"] == "patient" and b["cod_amount"] == mo["total"] and b["pod_otp"] == otp, "dispatch", f"delivery job wrong: {b['subtype']} cod {b['cod_amount']}")
    pt.wait(1500)
    expect(otp in pt.text(f".card:has-text(\"{code}\")"), "patient", "the order OTP is not on the patient's order")

    step("shop: cannot hand over before a rider has taken it; rider accepts and comes to the shop")
    sh.go("#/dist/meds", 3500)
    row = sh.text(f"tr:has-text(\"{code}\")")
    expect(otp in row, "shop", "the order OTP is not on the shop's order: " + row[:200])
    r = offered_to(srv, bid)
    if not r:
        pt.close(); sh.close()
        return
    if booking(srv, bid)["status"] == "OFFERED":
        expect(not sh.has(f"tr:has-text(\"{code}\") >> button:has-text(\"Rider is here\")"), "shop", "‘Rider is here’ is offered before any rider accepted")
    rd = rider_actor(srv, br, r)
    rd.go("#/r", 2800)
    card = rd.text(".offer")
    expect("COD" in card, rd.name, "the offer does not show the cash to collect: " + card[:200])
    accept_offer(rd, bid)
    open_job(rd, bid)
    js = rd.text("#jstep")
    expect(otp in js and "Tell this OTP to the shop" in js and "Start trip" not in js, rd.name, "the rider's first step should show the order OTP for the shop: " + js[:300])
    rd.click("Share my location", 2800)
    expect(booking(srv, bid)["status"] == "EN_ROUTE", rd.name, "‘Share my location’ did not start the ride to the shop")
    pt.go("#/p/meds", 3200)
    expect("is going to" in pt.text(f".card:has-text(\"{code}\")"), "patient", "patient is not told the rider is going to the shop")

    step("shop: wrong OTP refused; the right OTP hands the medicines over and the delivery starts by itself")
    sh.go("#/dist/meds", 3500)
    sh.click(f"tr:has-text(\"{code}\") >> button:has-text(\"Rider is here\")", 1200)
    sh.fill("#hootp", "0000" if otp != "0000" else "1111")
    msg = sh.refused(lambda: sh.click("#hogo", 1500))
    expect("does not match" in msg, "shop", f"a wrong OTP should be refused, said {msg!r}")
    sh.fill("#hootp", otp)
    sh.click("#hogo", 2800)
    wait_state(srv, bid, "OUT_FOR_DELIVERY", 8, "shop")
    expect(med(srv, oid)["status"] == "OUT_FOR_DELIVERY", "shop", "the patient's order did not follow the handover")
    rd.wait(3200)
    js = rd.text("#jstep")
    expect("Deliver to" in js and "Delivered" in js, rd.name, "the rider's screen did not move to the delivery by itself: " + js[:300])
    pt.go("#/p/meds", 3200)
    card = pt.text(f".card:has-text(\"{code}\")")
    expect("has your medicines" in card and "Track the rider live" in card, "patient", "patient cannot follow the rider: " + card[:300])
    trk = Actor(srv, br, "patient (track link)", url=booking(srv, bid)["code"] and f"/t/{b['code']}?k={b['track_token']}", login=False)
    trk.wait(2500)
    tt = trk.check_screen("tracking page")
    expect(b["code"] in tt and otp not in tt, "patient (track link)", "tracking page wrong or shows the OTP: " + tt[:200])
    trk.close()

    step("rider: nobody at home → failed attempt; the shop sends it again; the patient is told")
    cash0 = cash_with(srv, r["phone"])
    rd.click("Could not deliver", 900)
    rd.p.select_option("#pbv", label="Receiver not available")
    rd.click("#pbyes", 3000)
    wait_state(srv, bid, "FAILED", 8, rd.name)
    expect(med(srv, oid)["status"] == "FAILED", "dispatch", "the patient's order did not follow the failed attempt")
    expect("the shop" in rd.text("#jstep") and "warehouse" not in rd.text("#jstep"), rd.name, "a medicine order should go back to the shop, not ‘the warehouse’: " + rd.text("#jstep")[:200])
    pt.go("#/p/meds", 3200)
    card = pt.text(f".card:has-text(\"{code}\")")
    expect("could not deliver" in card and "Receiver not available" in card, "patient", "patient's order does not explain the failed attempt: " + card[:300])
    sh.go("#/dist/meds", 3500)
    row = sh.text(f"tr:has-text(\"{code}\")")
    expect("Not delivered: Receiver not available" in row and "Deliver again" in row, "shop", "the shop cannot see why it failed or send it again: " + row[:300])
    sh.click(f"tr:has-text(\"{code}\") >> button:has-text(\"Deliver again\")", 2800)
    b = wait_state(srv, bid, "OUT_FOR_DELIVERY", 8, "shop")
    expect(b["pod_otp"] == otp and b["handover_otp"] == otp and med(srv, oid)["status"] == "OUT_FOR_DELIVERY", "shop",
           f"a second try must keep the one order OTP and put the order back on the way: otp {b['pod_otp']}/{b['handover_otp']} order {med(srv, oid)['status']}")
    note = srv.sql("SELECT title FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 1", (mo["user_id"],))
    expect(note and "coming again" in note[0]["title"], "patient", f"patient not told about the second try: {note}")

    step("rider: delivers; cash must be ticked; the order closes for everyone")
    rd.wait(3200)
    rd.fill("#podname", "Ankit (self)")
    msg = rd.refused(lambda: rd.click("button:has-text(\"Delivered\")", 1500))
    expect("Collect" in msg, rd.name, f"delivery without ticking the cash should be refused, said {msg!r}")
    expect(rd.js("() => document.querySelector('#podname').value") == "Ankit (self)", rd.name, "the name typed was wiped after the refusal")
    rd.upload("#podph")
    rd.p.check("#cod")
    rd.click("button:has-text(\"Delivered\")", 3200)
    b = wait_state(srv, bid, "DELIVERED", 8, rd.name)
    mo = med(srv, oid)
    expect(mo["status"] == "DELIVERED" and mo["pay_status"] == "paid" and b["cash_amount"] == mo["total"] and b["pod_photo"], rd.name,
           f"delivery record: order {mo['status']}/{mo['pay_status']} cash {b['cash_amount']} photo {b['pod_photo']}")
    expect(cash_with(srv, r["phone"]) - cash0 == mo["total"], rd.name, "the cash is not in the rider's account")
    rd.close()
    sh.go("#/dist/meds", 3500)
    expect("Delivered" in sh.text(f"tr:has-text(\"{code}\")"), "shop", "shop's order is not shown as delivered")
    sh.go("#/dist/statement", 2200)
    sh.check_screen("shop statement")

    step("patient: delivered order → rates the shop and rider → orders the same again")
    pt.go("#/p/meds", 3200)
    card = pt.text(f".card:has-text(\"{code}\")")
    expect("Delivered to Ankit (self)" in card, "patient", "the delivered order does not say who received it: " + card[:300])
    pt.click(f".card:has-text(\"{code}\") >> button:has-text(\"Rate the shop and rider\")", 1000)
    pt.click("#ms1 button >> nth=4", 200)
    pt.click("#ms2 button >> nth=3", 200)
    pt.fill("#mfb", "Quick delivery")
    pt.click("#mrg", 2500)
    mo = med(srv, oid)
    expect(mo["rating"] == 5 and mo["rider_rating"] == 4, "patient", f"medicine rating not saved: {mo['rating']}/{mo['rider_rating']}")
    pt.click(f".card:has-text(\"{code}\") >> button:has-text(\"Reorder\")", 1000)
    pt.click("#cbyes", 2800)
    mo3 = last_med(srv)
    expect(mo3["id"] > oid and mo3["status"] == "RX_REVIEW" and mo3["reorder_of"] == oid and mo3["expires_at"], "patient",
           f"reorder: {mo3['status']} of {mo3['reorder_of']} reply deadline {mo3['expires_at']}")

    step("shop: declines the new request; the patient sees why and can send it to another shop")
    sh.go("#/dist/meds", 3500)
    sh.click(f"tr:has-text(\"{mo3['code']}\") >> button:has-text(\"Send quote\")", 1500)
    sh.click("#qrej", 900)
    sh.p.select_option("#pbv", label="These medicines are out of stock.")
    sh.click("#pbyes", 2500)
    expect(med(srv, mo3["id"])["status"] == "REJECTED", "shop", "decline did not reject the order")
    pt.go("#/p/meds", 3200)
    card = pt.text(f".card:has-text(\"{mo3['code']}\")")
    expect("out of stock" in card and "Auto: nearest open shop" in card and "Manual: I will choose" in card, "patient",
           "after a decline the patient is not offered another shop: " + card[:300])
    others = srv.sql("SELECT COUNT(*) AS n FROM distributors WHERE retail=1 AND active=1 AND id!=?", (mo3["dist_id"],))[0]["n"]
    pt.expect_4xx = True
    pt.click(f".card:has-text(\"{mo3['code']}\") >> button:has-text(\"Auto: nearest open shop\")", 2800)
    pt.expect_4xx = False
    nxt = last_med(srv)
    if others:
        expect(nxt["id"] > mo3["id"] and nxt["dist_id"] != mo3["dist_id"] and nxt["status"] == "RX_REVIEW", "patient",
               f"auto-next should send the request to another shop: {nxt['status']} shop {nxt['dist_id']}")
    else:
        expect(pt.toast() != "", "patient", "with no other shop, auto-next should say so")
    pt.check_screen("after auto next")

    step("a shop that does not answer in time: the request lapses and the patient is told")
    srv.api("POST", f"/api/patient/meds/{nxt['id']}/cancel", PATIENT, ok=False)
    pt.go("#/p/meds", 3000)
    pt.click("Upload prescription", 2200)
    pt.js("() => document.querySelectorAll('input[name=mshop]').forEach(c => { const on = c.closest('label').textContent.includes('Swansetu Partner Pharmacy'); if (c.checked !== on) c.click(); })")
    pt.fill("#mrq", "ORS sachets x 4")
    pt.click("#mgo", 2800)
    mo4 = last_med(srv)
    expect(mo4["status"] == "RX_REVIEW" and mo4["expires_at"], "patient", f"request without a reply deadline: {mo4['status']} {mo4['expires_at']}")
    srv.advance(minutes=22, settle=5)
    time.sleep(3)
    mo4 = med(srv, mo4["id"])
    expect(mo4["status"] == "EXPIRED", "system", f"after 22 minutes without a quote the request is {mo4['status']}")
    pt.go("#/p/meds", 3200)
    card = pt.text(f".card:has-text(\"{mo4['code']}\")")
    expect("Auto: nearest open shop" in card, "patient", "after the shop let the request lapse, the patient has no next step: " + card[:300])
    sh.go("#/dist/meds", 3500)
    expect(not sh.has(f"tr:has-text(\"{mo4['code']}\") >> button:has-text(\"Send quote\")"), "shop", "the shop can still quote a request that lapsed")

    step("at night the shop is closed: the patient is told before sending")
    srv.clock.set("23:10")
    for a in srv.actors:
        a.sync_clock()
    time.sleep(3)
    pt.go("#/p/meds", 3000)
    pt.click("Upload prescription", 2500)
    shops = pt.text("#mshops")
    expect("Swansetu Partner Pharmacy" not in shops or "open" in shops.lower() or "closed" in shops.lower(), "patient", "at 23:10 the closed shop is offered as if open: " + shops[:300])
    pt.fill("#mrq", "Night order")
    msg = pt.refused(lambda: pt.click("#mgo", 2000))
    after = last_med(srv)
    if after["id"] > mo4["id"]:
        d = srv.sql("SELECT name, open_time, close_time, always_open FROM distributors WHERE id=?", (after["dist_id"],))[0]
        expect(d["always_open"] or not (d["close_time"] <= "23:10"), "patient", f"an order was taken at 23:10 by a shop that closes at {d['close_time']}: {d['name']}")
    else:
        expect(msg != "", "patient", "at night an order could not be sent but nothing was said")
    pt.close()
    sh.close()
