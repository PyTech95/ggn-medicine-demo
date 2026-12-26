"""Distributor, deep: customers, location link, products and stock, a delivery end to end with the rider (OTP, COD),
failed attempt → return → deliver again, return pickup with the warehouse OTP, cancel, CSV import, bulk orders from a
shop, statement and remittance by Admin."""
import re
import time

from flows import *  # noqa: F401,F403
from lib import Actor, expect, problem, step


def run(srv, br):
    srv.api("POST", "/api/admin/settings", ADMIN, json={"settings": {"sim_speed": 150, "offer_window": 90}})
    d = Actor(srv, br, "distributor", DIST, desk=True)
    step("dist: dashboard")
    d.go("#/dist", 3800)
    expect(d.has("Orders today") and d.has("COD to be remitted"), "distributor", "dashboard KPIs are missing")
    d.check_screen()

    # ------------------------------------------------ customers
    step("dist: add a customer with a map pin")
    d.go("#/dist/recipients", 1500)
    d.click("+ Add recipient", 900)
    d.fill("#rn", "Sharma Medicos & Sons")
    d.fill("#rc", "Mr. O'Brien")
    d.fill("#rp", "9812345670")
    d.fill("#ra", "Shop 4, Vyapar Kendra, Sushant Lok 1")
    msg = d.refused(lambda: d.click("#rsave", 600))            # without a pin
    expect("pin" in msg.lower(), "distributor", f"saving without a pin should ask for one, said: {msg!r}")
    d.click("#pickmap", 1200)
    expect(d.has("Covered") or d.has("Not covered"), "distributor", "the pin did not show whether the place is covered: " + d.text("#rsv"))
    d.click("#rsave", 1500)
    expect(d.has("Sharma Medicos & Sons"), "distributor", "the new customer is not in the list")
    rc = srv.sql("SELECT * FROM recipients WHERE name='Sharma Medicos & Sons'")
    expect(len(rc) == 1 and rc[0]["zone_id"], "distributor", f"customer row wrong: {rc}")
    rid = rc[0]["id"] if rc else 0
    step("dist: edit the customer (apostrophe in the contact name)")
    d.click(f"tr:has-text(\"Sharma Medicos\") >> text=Edit", 900)
    expect(d.js("() => (document.querySelector('#rc')||{}).value") == "Mr. O'Brien", "distributor", "Edit did not open with the saved contact name")
    d.fill("#ra", "Shop 4-A, Vyapar Kendra, Sushant Lok 1")
    d.click("#rsave", 1500)
    expect(d.has("Shop 4-A"), "distributor", "edited address not shown")

    step("dist: location link → the customer opens it and shares the location")
    d.click(f"tr:has-text(\"Sharma Medicos\") >> text=Location link", 900)
    link = d.js("() => (document.querySelector('.mbox input')||{}).value") or ""
    expect("/loc/r" in link, "distributor", f"no location link shown: {link!r}")
    d.js("closeModal()")
    if link:
        cust = Actor(srv, br, "customer (link)", url=link.replace(srv.B, ""), at=(28.4721, 77.0725), login=False)
        cust.click("Share this location", 2500)
        expect("Saved" in cust.text(), "customer (link)", "the link page did not say Saved: " + cust.text()[:200])
        cust.close()
        r2 = srv.sql("SELECT lat, lng, loc_set, zone_id FROM recipients WHERE id=?", (rid,))[0]
        expect(abs(r2["lat"] - 28.4721) < 1e-4 and r2["loc_set"] == 1, "distributor", f"pin not updated from the link: {r2}")

    # ------------------------------------------------ products and stock
    step("dist: add a product whose name and pack have apostrophes, then edit rate and stock")
    d.go("#/dist/products", 1500)
    d.fill("#npn", "Dr. Reddy's ORS Orange")
    d.fill("#npp", "Box of 10's")
    d.fill("#npm", "220")
    d.click("form button:has-text(\"Add\")", 1500)
    p = srv.sql("SELECT * FROM products WHERE name LIKE 'Dr. Reddy%'")
    expect(len(p) == 1, "distributor", "product with an apostrophe was not added")
    if p:
        pid = p[0]["id"]
        d.fill(f"#pr{pid}", "180")
        d.fill(f"#ps{pid}", "40")
        d.click(f"tr:has(#pr{pid}) >> text=Save", 1200)
        p2 = srv.sql("SELECT rate, stock, name, pack FROM products WHERE id=?", (pid,))[0]
        expect(p2["rate"] == 180 and p2["stock"] == 40 and p2["pack"] == "Box of 10's", "distributor",
               f"Save on a product with an apostrophe did not store rate/stock: {p2}")
    d.check_screen()

    # ------------------------------------------------ a delivery, end to end
    step("dist: new order with COD")
    d.go("#/dist/new", 1800)
    msg = d.refused(lambda: d.click("button:has-text(\"Create order\")", 800))     # empty form
    expect("receives" in msg or "Choose" in msg, "distributor", f"empty order form should ask for the customer, said {msg!r}")
    cod0 = srv.api("GET", "/api/dist/home", DIST)["statement"]["pending"]["cod"]
    d.p.select_option("#orc", value=str(rid))
    d.wait(900)
    expect("Delivery fee" in d.text("#ofee"), "distributor", "no delivery fee estimate after choosing the customer: " + d.text("#ofee"))
    d.fill("#olines .oline input >> nth=0", "Paracetamol 650 mg")
    d.fill("#olines .oline input >> nth=1", "5")
    d.fill("#oinv", "GMD/2712/0001")
    d.fill("#opk", "2")
    d.fill("#ocod", "1500")
    d.fill("#onote", "Deliver at the counter")
    d.click("button:has-text(\"Create order\")", 2500)
    o = srv.sql("SELECT * FROM bookings WHERE invoice_no='GMD/2712/0001'")
    expect(len(o) == 1, "distributor", "order was not created")
    if not o:
        d.close()
        return
    bid, code = o[0]["id"], o[0]["code"]
    expect(d.js("location.hash") == "#/dist", "distributor", "after creating, the page should go to the dashboard")
    step("dist: the new order opens with the customer's OTP and a WhatsApp button (SMS is not connected)")
    d.wait(1800)
    dt = d.text(".mbox")
    expect(o[0]["pod_otp"] in dt and "Send OTP on WhatsApp" in dt, "distributor",
           "after creating an order the customer's OTP and the WhatsApp button are not shown: " + dt[:200])
    wa = d.js("() => (document.querySelector('.mbox a[href*=\"wa.me\"]')||{}).href") or ""
    expect("wa.me/919812345670" in wa and o[0]["pod_otp"] in wa and "%2Ft%2F" in wa, "distributor", f"WhatsApp link wrong: {wa[:200]}")
    expect("Sharma Medicos" in dt and "COD" in dt, "distributor", "details do not show customer / COD: " + dt[:200])
    d.js("closeModal()")
    d.wait(3800)
    expect(d.has(code), "distributor", f"new order {code} is not on the dashboard")
    expect(d.has(f"tr:has-text(\"{code}\") >> a:has-text(\"Send OTP\")"), "distributor", "no ‘Send OTP’ on the order row")

    r = offered_to(srv, bid)
    if not r:
        d.close()
        return
    expect(r["skill"] in ("transport", "driver"), "dispatch", f"a delivery was offered to {r['name']} ({r['skill']}) first")
    rd = rider_actor(srv, br, r)
    step("rider: sees the offer and accepts")
    rd.go("#/r", 2600)
    expect(rd.has("COD") and rd.has("Accept"), rd.name, "offer card does not show COD / Accept: " + rd.text("#rh")[:300])
    accept_offer(rd, bid)
    step("rider: start trip → arrive at the warehouse → pick up")
    open_job(rd, bid)
    expect(rd.has("Start trip"), rd.name, "no ‘Start trip’ after accepting: " + rd.text("#jstep"))
    rd.click("Start trip", 2800)
    tap_arrive(rd)
    expect(rd.has("Pick up the order"), rd.name, "no pickup step after arriving: " + rd.text("#jstep"))
    rd.fill("#pkn", "0")
    msg = rd.refused(lambda: rd.click("button:has-text(\"Picked up\")", 1200))
    expect("package" in msg.lower(), rd.name, f"zero packages should be refused, said {msg!r}")
    rd.fill("#pkn", "2")
    rd.fill("#pkid", "pk-7001")
    rd.click("button:has-text(\"Picked up\")", 3000)
    b = wait_state(srv, bid, "OUT_FOR_DELIVERY", 10, rd.name)
    step("dist + customer: live tracking after pickup")
    d.go("#/dist/orders", 4200)
    expect(d.has(code), "distributor", "order not in Deliveries")
    trk = Actor(srv, br, "customer (track link)", url=f"/t/{code}?k={b['track_token']}", login=False)
    trk.wait(2500)
    tt = trk.check_screen("tracking page")
    expect(code in tt, "customer (track link)", "tracking page does not show the order: " + tt[:200])
    expect(b["pod_otp"] not in tt, "customer (track link)", "the public tracking page shows the delivery OTP")
    trk.close()
    step("rider: arrive at the customer → wrong OTP refused → right OTP + receiver + COD")
    tap_arrive(rd)
    expect(rd.has("Hand over"), rd.name, "no hand-over step at the customer: " + rd.text("#jstep"))
    rd.fill("#podotp", "0000" if b["pod_otp"] != "0000" else "1111")
    rd.fill("#podname", "Mr. O'Brien")
    cash0 = srv.api("GET", "/api/rider/home", r["phone"])["earnings"]["cash_in_hand"]
    msg = rd.refused(lambda: rd.click("button:has-text(\"Delivered\")", 1500))
    expect("otp" in msg.lower(), rd.name, f"wrong OTP should be refused, said {msg!r}")
    rd.fill("#podotp", b["pod_otp"])
    msg = rd.refused(lambda: rd.click("button:has-text(\"Delivered\")", 1500))
    expect("collect" in msg.lower() or "₹" in msg, rd.name, f"COD not ticked should be refused, said {msg!r}")
    rd.p.check("#cod")
    rd.upload("#podph")
    rd.click("button:has-text(\"Delivered\")", 3200)
    b = wait_state(srv, bid, "DELIVERED", 10, rd.name)
    expect(b["cod_status"] == "collected" and b["cash_amount"] == 1500 and b["pod_name"] == "Mr. O'Brien" and b["pod_photo"],
           rd.name, f"delivery record wrong: cod={b['cod_status']} cash={b['cash_amount']} pod={b['pod_name']} photo={b['pod_photo']}")
    expect(rd.has("Done"), rd.name, "no ‘Done’ card after delivery: " + rd.text("#jstep"))
    rd.go("#/r", 2600)
    cash1 = srv.api("GET", "/api/rider/home", r["phone"])["earnings"]["cash_in_hand"]
    expect(cash1 - cash0 == 1500 and str(cash1) in rd.text("#rh").replace(",", ""), rd.name,
           f"rider home should show ₹{cash1:,} cash with him (was {cash0}, now {cash1}): " + rd.text("#rh")[:200])
    rd.go("#/r/earnings", 1800)
    rd.check_screen()
    step("dist: delivered order, proof and statement")
    d.go("#/dist/orders", 4200)
    d.click("button:has-text(\"Delivered\")", 800)
    d.click(f"tr:has-text(\"{code}\") >> text=Details", 1200)
    dt = d.text(".mbox")
    expect("Mr. O'Brien" in dt and "photo" in dt, "distributor", "details do not show who received it and the photo: " + dt[:300])
    d.js("closeModal()")
    d.go("#/dist/statement", 1800)
    st = d.check_screen()
    cod1 = srv.api("GET", "/api/dist/home", DIST)["statement"]["pending"]["cod"]
    expect(cod1 - cod0 == 1500 and str(cod1) in st.replace(",", ""), "distributor", f"statement should show COD ₹{cod1} (was {cod0})")

    # ------------------------------------------------ failed attempt → deliver again → fail → return
    step("dist: second order; rider cannot deliver")
    b2 = srv.api("POST", "/api/dist/orders", DIST, json={"recipient_id": rid, "items": [{"name": "Cetirizine 10 mg", "qty": 3}],
                                                         "invoice_no": "GMD/2712/0002", "packages": 1, "within_min": 180})
    bid2, code2 = b2["id"], b2["code"]
    otp2 = booking(srv, bid2)["pod_otp"]
    r2 = offered_to(srv, bid2)
    if r2 and r2["id"] != r["id"]:
        rd.close()
        rd = rider_actor(srv, br, r2)
    accept_offer(rd, bid2)
    open_job(rd, bid2)
    rd.click("Start trip", 2800)
    tap_arrive(rd)
    rd.click("button:has-text(\"Picked up\")", 3000)
    wait_state(srv, bid2, "OUT_FOR_DELIVERY", 10, rd.name)
    rd.click("Could not deliver", 900)
    rd.p.select_option("#pbv", label="Shop closed")
    rd.click("#pbyes", 3000)
    wait_state(srv, bid2, "FAILED", 10, rd.name)
    expect(rd.has("Start return to the warehouse"), rd.name, "after a failed attempt the rider has no next step: " + rd.text("#jstep"))
    step("dist: sees the failed delivery and asks to deliver again")
    d.go("#/dist", 4200)
    expect(d.has("Shop closed") and d.has("Deliver again"), "distributor", "failed delivery is not under ‘Needs your attention’: " + d.text("#datt")[:300])
    d.click(f"#datt .alert:has-text(\"{code2}\") >> button:has-text(\"Deliver again\")", 1800)
    b = wait_state(srv, bid2, "OUT_FOR_DELIVERY", 10, "distributor")
    expect(b["pod_otp"] != otp2 and b["attempt"] == 2, "distributor", "a new attempt should have a new OTP")
    rd.wait(3000)
    expect(rd.has("Out for delivery") or rd.has("Arrive"), rd.name, "rider does not see ‘deliver again’: " + rd.text("#jstep"))
    step("rider: fails again → return to the warehouse → returned")
    rd.click("Could not deliver", 900)
    rd.p.select_option("#pbv", label="Refused to accept")
    rd.click("#pbyes", 3000)
    rd.click("Start return to the warehouse", 3000)
    wait_state(srv, bid2, "RETURNING", 10, rd.name)
    tap_arrive(rd)
    b = wait_state(srv, bid2, "RETURNED", 10, rd.name)
    expect(rd.has("Returned to the warehouse") or rd.has("Done"), rd.name, "no ‘Done’ after the return: " + rd.text("#jstep"))
    step("dist: returned order can be sent out again")
    d.go("#/dist/orders", 4200)
    d.click("button:has-text(\"Failed and returned\")", 800)
    expect(d.has(code2), "distributor", "returned order not under ‘Failed and returned’")
    d.click(f"tr:has-text(\"{code2}\") >> button:has-text(\"Details\")", 1200)
    rd.expect_4xx = True      # the order leaves this rider: his open screen is told once
    d.click(".mbox button:has-text(\"Deliver again\")", 1800)
    b = booking(srv, bid2)
    expect(b["status"] in ("BOOKED", "OFFERED") and b["rider_id"] is None, "distributor", f"deliver again after a return: {b['status']} rider {b['rider_id']}")
    rd.wait(3200)
    # his open screen follows: the order left him, or it is offered to him again
    expect(rd.has("no longer with you") or rd.has("This job is offered to you"), rd.name,
           "the rider's open screen is not told that the order went out again: " + rd.text("#jstep")[:200])
    step("dist: cancel that order before pickup")
    d.go("#/dist/orders", 4200)
    d.click("button:has-text(\"Open\")", 800)
    d.click(f"tr:has-text(\"{code2}\") >> button:has-text(\"Details\")", 1200)
    d.click(".mbox button:has-text(\"Cancel order\")", 900)
    d.click("#cbyes", 1500)
    expect(booking(srv, bid2)["status"] == "CANCELLED", "distributor", "cancel before pickup did not cancel")
    rd.wait(3200)
    expect(rd.has("no longer with you") or rd.has("Cancelled"), rd.name, "after the cancel the rider's open screen still shows the job: " + rd.text("#jstep")[:200])
    rd.expect_4xx = False

    # ------------------------------------------------ return pickup from a customer (warehouse OTP)
    step("dist: return pickup from a customer")
    d.go("#/dist/new", 1800)
    d.click("#ot-r", 400)
    d.p.select_option("#orc", value=str(rid))
    d.fill("#olines .oline input >> nth=0", "Expired stock")
    d.fill("#olines .oline input >> nth=1", "1")
    d.click("button:has-text(\"Create order\")", 2500)
    o3 = srv.sql("SELECT * FROM bookings WHERE subtype='return' ORDER BY id DESC LIMIT 1")
    expect(o3 and o3[0]["recipient_id"] == rid, "distributor", "return pickup was not created")
    if o3:
        bid3, code3 = o3[0]["id"], o3[0]["code"]
        r3 = offered_to(srv, bid3)
        if r3 and r3["id"] != (r2 or r)["id"]:
            rd.close()
            rd = rider_actor(srv, br, r3)
        accept_offer(rd, bid3)
        open_job(rd, bid3)
        rd.click("Start trip", 2800)
        tap_arrive(rd)
        rd.click("button:has-text(\"Picked up\")", 3000)
        wait_state(srv, bid3, "OUT_FOR_DELIVERY", 10, rd.name)
        tap_arrive(rd)
        expect(rd.has("warehouse staff"), rd.name, "return hand-over text should ask the warehouse for the OTP: " + rd.text("#jstep")[:200])
        d.go("#/dist/orders", 4200)
        d.click("button:has-text(\"Open\")", 800)
        d.click(f"tr:has-text(\"{code3}\") >> button:has-text(\"Details\")", 1200)
        expect(d.has("Warehouse OTP") and o3[0]["pod_otp"] in d.text(".mbox"), "distributor", "the warehouse OTP is not shown for a return")
        d.js("closeModal()")
        rd.fill("#podotp", o3[0]["pod_otp"])
        rd.fill("#podname", "Warehouse desk")
        rd.click("button:has-text(\"Delivered\")", 3000)
        wait_state(srv, bid3, "DELIVERED", 10, rd.name)

    # ------------------------------------------------ CSV import
    step("dist: import orders from CSV")
    d.go("#/dist/new", 1800)
    d.fill("#ocsv", "recipient,invoice_no,invoice_value,cod_amount,packages,cold_chain,items\n"
                    "Sharma Medicos & Sons,GMD/2712/3001,900,0,1,no,Paracetamol 650 mg x 2\n"
                    "Nobody Chemist,GMD/2712/3002,100,0,1,no,ORS x 1\n"
                    "Sharma Medicos & Sons,GMD/2712/3003,abc,0,x,no,ORS x 1\n")
    d.click("Import orders", 2500)
    res = d.text("#ocsvr")
    expect("1 order(s) created" in res, "distributor", "CSV import should create the one good line: " + res[:300])
    expect("Nobody Chemist" in res, "distributor", "CSV import did not report the unknown customer: " + res[:300])
    expect("abc" in res and "not a number" in res, "distributor", "CSV import did not report the bad numbers on line 4: " + res[:300])
    d.check_screen("CSV import")
    rd.close()

    # ------------------------------------------------ bulk order from a shop
    step("shop: compare rates and order in bulk from the distributor")
    sh = Actor(srv, br, "shop", SHOP, desk=True)
    sh.go("#/dist/b2b", 2500)
    sh.fill("#bq", "Reddy")
    sh.click("Compare rates", 1500)
    expect(sh.has("Dr. Reddy's ORS Orange"), "shop", "the distributor's new product is not in the shop's search")
    pid = srv.sql("SELECT id, stock FROM products WHERE name LIKE 'Dr. Reddy%'")[0]["id"]
    sh.fill(f"#bqq{pid}", "500")          # more than the 40 in stock
    sh.click(f"tr:has(#bqq{pid}) >> button:has-text(\"Add\")", 600)
    expect("in stock" in sh.toast(), "shop", f"ordering 500 with 40 in stock should be refused on screen, said {sh.toast()!r}")
    over = srv.api("POST", "/api/b2b/orders", SHOP, ok=False, json={"dist_id": p[0]["dist_id"], "items": [{"product_id": pid, "qty": 500}]})
    expect("in stock" in str(over.get("error", "")), "shop", f"the server took a bulk order for 500 with 40 in stock: {over}")
    sh.fill(f"#bqq{pid}", "10")
    sh.click(f"tr:has(#bqq{pid}) >> button:has-text(\"Add\")", 600)
    sh.fill("#bnote", "Need by 6 PM")
    sh.click("Place order", 2000)
    po = srv.sql("SELECT * FROM b2b_orders WHERE status='REQUESTED' ORDER BY id DESC LIMIT 1")
    expect(po and '"qty": 10' in po[0]["items"], "shop", "bulk order for 10 was not placed")
    if po:
        po = po[0]
        expect(sh.has(po["code"]), "shop", "the shop does not see its bulk order")
        step("dist: accepts the bulk order; stock goes down; delivery is created")
        d.go("#/dist/b2b", 2500)
        expect(d.has(po["code"]) and d.has("Accept and dispatch"), "distributor", "bulk order not shown to the distributor")
        srv.sql("UPDATE products SET stock=4 WHERE id=?", (pid,))     # the shelf has less than was ordered
        msg = d.refused(lambda: d.click(f"tr:has-text(\"{po['code']}\") >> button:has-text(\"Accept and dispatch\")", 1500))
        expect("Not enough stock" in msg, "distributor", f"accepting 10 with 4 in stock should be refused, said {msg!r}")
        srv.sql("UPDATE products SET stock=40 WHERE id=?", (pid,))
        d.click(f"tr:has-text(\"{po['code']}\") >> button:has-text(\"Accept and dispatch\")", 2500)
        po2 = srv.sql("SELECT * FROM b2b_orders WHERE id=?", (po["id"],))[0]
        stock = srv.sql("SELECT stock FROM products WHERE id=?", (pid,))[0]["stock"]
        expect(po2["status"] == "DISPATCHED" and po2["booking_id"] and stock == 30, "distributor",
               f"after accept: status {po2['status']}, delivery {po2['booking_id']}, stock {stock} (expected 30)")
        if po2["booking_id"]:
            bk = booking(srv, po2["booking_id"])
            step("shop: sees the delivery and the OTP to give the rider")
            sh.go("#/dist/b2b", 2500)
            expect(sh.has(bk["code"]), "shop", "shop does not see the delivery code of its bulk order")
            expect(bk["pod_otp"] in sh.text(f"tr:has-text(\"{po['code']}\")"), "shop", "the shop's bulk order does not show the OTP it must tell the rider")
            expect(bk["cod_amount"] == po["total"], "dispatch", f"COD on the bulk delivery is {bk['cod_amount']}, order total {po['total']}")
            r4 = offered_to(srv, bk["id"])
            if r4:
                rd = rider_actor(srv, br, r4)
                accept_offer(rd, bk["id"])
                open_job(rd, bk["id"])
                rd.click("Start trip", 2800)
                tap_arrive(rd)
                rd.click("button:has-text(\"Picked up\")", 3000)
                tap_arrive(rd)
                rd.fill("#podotp", bk["pod_otp"])
                rd.fill("#podname", "Counter staff")
                rd.p.check("#cod")
                rd.click("button:has-text(\"Delivered\")", 3000)
                wait_state(srv, bk["id"], "DELIVERED", 10, rd.name)
                sh.go("#/dist/b2b", 2500)
                row = sh.text(f"tr:has-text(\"{po['code']}\")")
                expect("delivered" in row.lower() and bk["pod_otp"] not in row, "shop", "shop's bulk order should show delivered and no OTP: " + row[:200])
                rd.close()
    step("shop: a bulk order can be cancelled before the distributor answers; the distributor declines another")
    for note in ("to cancel", "to decline"):
        srv.api("POST", "/api/b2b/orders", SHOP, json={"dist_id": srv.sql("SELECT dist_id FROM users WHERE phone=?", (DIST,))[0]["dist_id"],
                                                       "items": [{"product_id": pid, "qty": 2}], "note": note})
    sh.go("#/dist/b2b", 2500)
    sh.click("tr:has-text(\"to cancel\") >> button:has-text(\"Cancel\")", 800)
    sh.click("#cbyes", 1500)
    expect(srv.sql("SELECT status FROM b2b_orders WHERE note='to cancel'")[0]["status"] == "CANCELLED", "shop", "bulk order cancel failed")
    d.go("#/dist/b2b", 2500)
    expect("cancelled" in d.text("tr:has-text(\"to cancel\")").lower(), "distributor", "distributor does not see the shop's cancellation")
    d.click("tr:has-text(\"to decline\") >> button:has-text(\"Decline\")", 800)
    d.p.select_option("#pbv", label="Out of stock")
    d.click("#pbyes", 1500)
    expect(srv.sql("SELECT status FROM b2b_orders WHERE note='to decline'")[0]["status"] == "REJECTED", "distributor", "decline failed")
    sh.go("#/dist/b2b", 2500)
    expect(sh.has("Out of stock"), "shop", "shop does not see why its bulk order was declined")
    sh.close()

    # ------------------------------------------------ Admin: COD remittance
    step("admin: remit the distributor's COD; the distributor sees it")
    ad = Actor(srv, br, "admin", ADMIN, desk=True)
    ad.go("#/admin/finance", 3000)
    ft = ad.check_screen()
    expect("Gurugram Med Distributors" in ft, "admin", "Finance does not list the distributor for remittance")
    if ad.click(".card:has-text(\"Gurugram Med Distributors\") >> button", 900, must=False):
        ad.fill("#pbv", "UTR-TEST-1")
        ad.click("#pbyes", 1800)
        d.go("#/dist/statement", 2000)
        expect("UTR-TEST-1" in d.text(), "distributor", "remittance reference not on the distributor's statement")
    else:
        problem("missing", "admin", "no Remit button for the distributor in Finance")
    ad.close()
    d.close()
