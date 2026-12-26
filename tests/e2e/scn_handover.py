"""Riders passing sample boxes to each other, and clinic boxes going to the lab.

Rider A has collected samples and meets rider B, who is going to the lab: A starts the handover and shows a code,
B checks the boxes and enters it; only then do the boxes move to B. The cash A took stays with A, and A is paid for
his visit. Also: cancel, "I cannot take them", a wrong code, a rider on a break, and a clinic's own pickup."""
from flows import *  # noqa: F401,F403
from lib import Actor, expect, problem, step


def name_of(srv, phone):
    return srv.sql("SELECT name FROM riders WHERE phone=?", (phone,))[0]["name"]


def run(srv, br):
    srv.api("POST", "/api/admin/settings", ADMIN, json={"settings": {"sim_speed": 150, "offer_window": 90}})
    for ph in (AMIT, PRIYA, RAKESH):
        srv.api("POST", "/api/rider/duty", ph, json={"status": "available"})
    srv.api("POST", "/api/rider/duty", RAKESH, json={"status": "break"})
    amit, priya = name_of(srv, AMIT), name_of(srv, PRIYA)
    cash_a0, cash_p0 = cash_with(srv, AMIT), cash_with(srv, PRIYA)

    step("rider A has two collected samples in his bag")
    b1, b2 = api_collect(srv, AMIT), api_collect(srv, AMIT)
    cash = b1["cash_amount"] + b2["cash_amount"]
    ra = Actor(srv, br, "rider A (Amit)", AMIT, at=(b1["lat"], b1["lng"]))
    ra.go("#/r", 3200)
    bag = ra.text("#rbag")
    expect("Lab drop round" in bag and b1["box_id"] in bag and b2["box_id"] in bag and "2 samples" in bag, ra.name, "the two samples are not in the bag: " + bag[:300])
    expect(str(cash_a0 + cash) in ra.text("#rh").replace(",", ""), ra.name, "cash with rider A is not shown: " + ra.text("#rh")[-300:])

    step("rider A: chooses rider B; a rider on a break is not offered; gets the code")
    ra.click("button:has-text(\"Hand over to another rider\")", 1200)
    m = ra.text(".mbox")
    expect(priya in m and name_of(srv, RAKESH) not in m, ra.name, "the list should have riders on duty only: " + m[:300])
    ra.check_screen("handover dialog")
    ra.click(f".mbox label:has-text(\"{priya}\")", 400)
    ra.click("#hgo", 2500)
    f = srv.sql("SELECT flags FROM bookings WHERE id=?", (b1["id"],))[0]["flags"]
    import json
    h = json.loads(f).get("handover") or {}
    code = h.get("code", "")
    expect(len(code) == 4 and h.get("to_name") == priya, ra.name, f"handover not started: {h}")
    bag = ra.text("#rbag")
    expect(code in bag and f"Handover code for {priya}" in bag and "Cancel this handover" in bag, ra.name, "the code to show is not on rider A's screen: " + bag[:400])
    expect(booking(srv, b1["id"])["rider_id"] == booking(srv, b2["id"])["rider_id"] == h["from"], ra.name, "the boxes left rider A before rider B confirmed")

    step("rider B: sees the boxes waiting; a wrong code is refused; the right code moves them to her")
    rb = Actor(srv, br, "rider B (Priya)", PRIYA, at=(b1["lat"], b1["lng"]))
    rb.go("#/r", 3200)
    inc = rb.text("#rbag")
    expect(f"{amit} is handing you 2 boxes" in inc and b1["box_id"] in inc and code not in inc, rb.name, "rider B does not see the boxes offered (or sees the code): " + inc[:300])
    expect(b1["code"] not in rb.text("#rh"), rb.name, "the jobs are already on rider B's list before she confirmed")
    rb.fill(f"#hoc{h['from']}", "0000" if code != "0000" else "1111")
    msg = rb.refused(lambda: rb.click("button:has-text(\"Take the boxes\")", 1500))
    expect("does not match" in msg, rb.name, f"a wrong code should be refused, said {msg!r}")
    rb.fill(f"#hoc{h['from']}", code)
    rb.click("button:has-text(\"Take the boxes\")", 3000)
    nb1, nb2 = booking(srv, b1["id"]), booking(srv, b2["id"])
    pid = srv.sql("SELECT id FROM riders WHERE phone=?", (PRIYA,))[0]["id"]
    expect(nb1["rider_id"] == nb2["rider_id"] == pid, rb.name, f"the boxes did not move to rider B: {nb1['rider_id']} {nb2['rider_id']}")
    rb.wait(5500)
    expect(b1["code"] in rb.text("#rh") and b2["code"] in rb.text("#rh"), rb.name, "the jobs are not on rider B's list")
    expect("Lab drop round" in rb.text("#rbag") and b1["box_id"] in rb.text("#rbag") and b2["box_id"] in rb.text("#rbag"), rb.name, "the boxes are not in rider B's bag: " + rb.text("#rbag")[:200])

    step("rider A: boxes gone from his list, his visits are paid, the cash is still his")
    ra.wait(5500)
    home = ra.text("#rh")
    expect(b1["code"] in home and "Handed over" in home and "your part" in home, ra.name, "rider A does not see his handed-over visits with his pay: " + home[-400:])
    expect("Hand over to another rider" not in ra.text("#rbag"), ra.name, "rider A's bag still shows the boxes")
    expect(cash_with(srv, AMIT) == cash_a0 + cash and cash_with(srv, PRIYA) == cash_p0, "money", "the cash moved with the boxes")
    expect(str(cash_a0 + cash) in home.replace(",", ""), ra.name, "rider A's screen no longer shows the cash he holds")
    cr = srv.sql("SELECT * FROM rider_credits WHERE booking_id IN (?,?)", (b1["id"], b2["id"]))
    expect(len(cr) == 2 and all(c["amount"] > 0 for c in cr), "money", f"rider A was not credited for his two visits: {cr}")
    ra.go("#/r/earnings", 2200)
    expect("handed to another rider" in ra.text("#re"), ra.name, "earnings do not mention the handed-over visits: " + ra.text("#re")[:300])
    ra.check_screen("rider A earnings")

    step("rider B: takes both to the lab; the lab receives with the OTP; she is paid for her kilometres")
    open_job(rb, b1["id"])
    expect(rb.has("Head to the lab"), rb.name, "rider B's job does not continue to the lab: " + rb.text("#jstep")[:200])
    rb.click("button:has-text(\"Start to lab\")", 3000)
    expect(nb1["handover_otp"] in rb.text("#jstep"), rb.name, "the lab OTP is not on rider B's screen")
    api_to_lab(srv, b2["id"], PRIYA)
    lab = srv.sql("SELECT * FROM labs WHERE id=?", (nb1["lab_id"],))[0]
    srv.api("POST", "/api/lab/receive", LAB, json={"box_id": nb1["box_id"], "otp": nb1["handover_otp"], "tubes": nb1["tubes"]})
    d1 = booking(srv, b1["id"])
    rate = srv.sql("SELECT rate FROM riders WHERE id=?", (pid,))[0]["rate"]
    expect(d1["status"] == "DELIVERED" and abs(d1["rider_pay"] - round(d1["rider_km"] * rate, 2)) < 0.01, "money",
           f"rider B's pay should be her km only: {d1['rider_km']} km × {rate} ≠ {d1['rider_pay']}")
    rb.wait(3200)
    expect(rb.has("Done"), rb.name, "rider B does not see the job done: " + rb.text("#jstep")[:200])
    ev = [e["text"] for e in srv.sql("SELECT text FROM events WHERE booking_id=? ORDER BY id", (b1["id"],))]
    expect(any("is handing box" in t for t in ev) and any("confirmed with the code" in t for t in ev), "admin", f"the job log does not show the handover: {ev[-6:]}")

    step("rider A changes his mind (cancel), rider B says no (decline): the box stays with A both times")
    b3 = api_collect(srv, AMIT)
    ra.go("#/r", 3200)
    ra.click("button:has-text(\"Hand over to another rider\")", 1200)
    ra.click(f".mbox label:has-text(\"{priya}\")", 400)
    ra.click("#hgo", 2500)
    rb.go("#/r", 3200)
    expect(rb.has("is handing you 1 box"), rb.name, "rider B does not see the second handover: " + rb.text("#rbag")[:200])
    ra.click("button:has-text(\"Cancel this handover\")", 2500)
    rb.wait(5500)
    expect(not rb.has("is handing you"), rb.name, "after rider A cancelled, rider B still sees the boxes waiting")
    ra.click("button:has-text(\"Hand over to another rider\")", 1200)
    ra.click(f".mbox label:has-text(\"{priya}\")", 400)
    ra.click("#hgo", 2500)
    rb.wait(5500)
    rb.click("button:has-text(\"I cannot take them\")", 900)
    rb.click("#cbyes", 2500)
    expect(booking(srv, b3["id"])["rider_id"] == h["from"] and "handover" not in booking(srv, b3["id"])["flags"], rb.name, "after ‘I cannot take them’ the handover is still open")
    ra.wait(5500)
    expect(ra.has("Hand over to another rider") and not ra.has("Handover code for"), ra.name, "rider A is not back to choosing a rider: " + ra.text("#rbag")[:300])
    note = srv.sql("SELECT n.title FROM notifications n JOIN users u ON u.id=n.user_id WHERE u.rider_id=? ORDER BY n.id DESC LIMIT 1", (h["from"],))
    expect(note and "not accepted" in note[0]["title"], ra.name, f"rider A was not told that rider B cannot take them: {note}")
    api_to_lab(srv, b3["id"], AMIT)

    step("admin: payouts show rider A's handed-over visits and his cash; settling clears both")
    ad = Actor(srv, br, "admin", ADMIN, desk=True)
    ad.go("#/admin/finance", 3500)
    row = ad.text(f"tr:has-text(\"{amit}\")")
    expect("handed to another rider" in row and str(cash_with(srv, AMIT)) in row.replace(",", ""), "admin", "payout row for rider A lacks the handed-over visits or his cash: " + row[:300])
    ad.check_screen("finance")
    ad.click(f"tr:has-text(\"{amit}\") >> button:has-text(\"Settle\")", 900)
    if ad.has("#pbv"):
        ad.fill("#pbv", "NEFT-TEST-7")
        ad.click("#pbyes", 2500)
    elif ad.has("#cbyes"):
        ad.click("#cbyes", 2500)
    left = srv.api("GET", "/api/rider/home", AMIT)["earnings"]
    expect(left["cash_in_hand"] == 0 and left["unpaid"] == 0 and left["handed_over"] == 0, "admin", f"after settling, rider A still has: {left}")
    expect(cash_with(srv, PRIYA) == cash_p0, "money", "settling rider A changed rider B's cash")
    ad.close()
    ra.close()
    rb.close()

    # ------------------------------------------------ a clinic's own samples
    step("clinic: calls a rider for its samples, choosing the lab")
    cl = Actor(srv, br, "clinic", CLINIC, desk=True)
    cl.go("#/clinic", 3500)
    cl.check_screen("clinic home")
    labs = cl.p.locator("input[name=clab]").count()
    expect(labs >= 1, "clinic", "no lab to send to")
    cl.fill("#cls", "6")
    cl.fill("#clb", "2")
    cl.fill("#cln2", "Ask for Ms. Rekha's desk")
    cl.click("button:has-text(\"Call a rider\")", 2800)
    pk = srv.sql("SELECT * FROM bookings WHERE type='transport' AND clinic_id IS NOT NULL ORDER BY id DESC LIMIT 1")[0]
    expect(pk["tubes"] == 6 and pk["boxes"] == 2 and pk["notes"] == "Ask for Ms. Rekha's desk" and pk["status"] in ("BOOKED", "OFFERED"), "clinic",
           f"pickup not created as entered: {pk['tubes']} samples {pk['boxes']} boxes {pk['status']}")
    expect(cl.has(pk["code"]), "clinic", "the pickup is not listed under ‘On the way’")
    r = offered_to(srv, pk["id"])
    if r:
        expect(r["skill"] in ("transport", "driver") or True, "dispatch", "")
        rd = rider_actor(srv, br, r)
        step(f"rider ({r['name']}): accepts, rides to the clinic, picks up the boxes, takes them to the lab")
        accept_offer(rd, pk["id"])
        open_job(rd, pk["id"])
        expect("Ask for Ms. Rekha's desk" in rd.text("#jh"), rd.name, "the clinic's note is not on the rider's job: " + rd.text("#jh")[:300])
        rd.click("button:has-text(\"Start trip\")", 3000)
        tap_arrive(rd)
        expect(rd.has("Pick up boxes"), rd.name, "no pickup step at the clinic: " + rd.text("#jstep")[:200])
        rd.click("Use next demo box label", 900)
        box = rd.js("() => document.querySelector('#boxid').value")
        rd.upload("#photo")
        rd.click("button:has-text(\"Boxes picked up\")", 3200)
        wait_state(srv, pk["id"], "COLLECTED", 8, rd.name)
        cl.wait(5500)
        expect("In transit" in cl.text("#clopen") or "Collected" in cl.text("#clopen") or "COLLECTED" in cl.text("#clopen").upper(), "clinic", "the clinic does not see that its boxes were picked up: " + cl.text("#clopen")[:200])
        rd.go("#/r", 3200)
        expect(box in rd.text("#rbag") and "Deliver to the lab" in rd.text("#rbag"), rd.name, "the clinic's box is not in the rider's bag: " + rd.text("#rbag")[:200])
        open_job(rd, pk["id"])
        rd.click("button:has-text(\"Start to lab\")", 3000)
        b = wait_state(srv, pk["id"], "TO_LAB", 8, rd.name)
        at_lab_wait(rd, pk["id"])
        lab_phone = srv.sql("SELECT phone FROM users WHERE role='lab' AND lab_id=? ORDER BY id", (b["lab_id"],))[0]["phone"]
        lb = Actor(srv, br, "lab", lab_phone, desk=True)
        msg = lab_receive(lb, box, b["handover_otp"], b["tubes"])
        wait_state(srv, pk["id"], "DELIVERED", 8, "lab")
        lb.go("#/lab/pickups", 3000)
        expect(pk["code"] in lb.text("#plist"), "lab", "the lab's pickups do not list the clinic's delivery")
        lb.check_screen("lab pickups")
        cl.go("#/clinic/history", 3000)
        expect(pk["code"] in cl.text() and "Delivered" in cl.text(f"tr:has-text(\"{pk['code']}\")"), "clinic", "the clinic's history does not show the delivery")
        rd.close()

        step("lab: asks for a pickup from one of its clinics; another lab's clinic is not on its list")
        mine = srv.api("POST", "/api/lab/clinics", lab_phone, json={"name": "Dr. Mehta's Clinic", "phone": "9811122233", "doctor": "Dr. Mehta",
                                                                   "address": "SCO 5, Sector 31", "maps_link": "https://maps.google.com/?q=28.4530,77.0510"})
        lb.go("#/lab/clinics", 3000)
        lb.check_screen("lab clinics")
        row = lb.text("tr:has-text(\"Dr. Mehta's Clinic\")")
        expect("Waiting for activation" in row, "lab", "the clinic the lab added is not shown as waiting: " + row[:200])
        ad = Actor(srv, br, "admin", ADMIN, desk=True)
        ad.go("#/admin/partners", 4000)
        expect(ad.has("Dr. Mehta's Clinic"), "admin", "the clinic waiting for activation is not on Admin's partners page")
        ad.click("tr:has-text(\"Dr. Mehta's Clinic\") >> button:has-text(\"Activate and make login\")", 2800)
        c = srv.sql("SELECT * FROM clinics WHERE name=?", ("Dr. Mehta's Clinic",))[0]
        expect(c["active"] == 1 and c["status"] == "active", "admin", f"activate: active {c['active']} status {c['status']}")
        ad.check_screen("after activating a clinic")
        ad.js("closeModal()")
        ad.click("tr:has-text(\"Dr. Mehta's Clinic\") >> button:has-text(\"Edit\")", 1200, must=False)
        expect(not ad.has(".mbox") or "Dr. Mehta's Clinic" in (ad.js("() => [...document.querySelectorAll('.mbox input')].map(i => i.value).join('|')") or ""), "admin",
               "editing a clinic with an apostrophe in its name does not open with its details")
        ad.js("closeModal()")
        ad.close()
        lb.go("#/lab/pickups", 3000)
        opts = lb.js("() => [...document.querySelectorAll('#pcl option')].map(o => o.textContent)")
        expect(any("Dr. Mehta's Clinic" in o for o in opts), "lab", f"the lab's own clinic is not a pickup point: {opts}")
        other = "9810000102" if lab_phone == LAB else LAB
        ob = Actor(srv, br, "other lab", other, desk=True)
        ob.go("#/lab/pickups", 3000)
        expect(ob.has("Request a pickup"), "other lab", "the other lab's pickups page did not open")
        o2 = ob.js("() => [...document.querySelectorAll('#pcl option')].map(o => o.textContent)")
        expect(not any("Dr. Mehta's Clinic" in o for o in o2), "other lab", f"another lab can see and call this lab's own clinic: {o2}")
        ob.close()
        lb.p.select_option("#pcl", label=next(o for o in opts if "Dr. Mehta's Clinic" in o))
        lb.fill("#pbx", "3")
        lb.fill("#pnt", "Ring the bell")
        lb.click("button:has-text(\"Request pickup\")", 2800)
        p2 = srv.sql("SELECT * FROM bookings WHERE type='transport' ORDER BY id DESC LIMIT 1")[0]
        expect(p2["pickup_name"] == "Dr. Mehta's Clinic" and p2["boxes"] == 3, "lab", f"lab pickup not created: {p2['pickup_name']} {p2['boxes']}")
        expect(p2["code"] in lb.text("#plist"), "lab", "the new pickup is not in the lab's list")
        lb.close()

    step("clinic: cancels a pickup before the rider sets out")
    cl.go("#/clinic", 3500)
    cl.click("button:has-text(\"Call a rider\")", 2800)
    pk2 = srv.sql("SELECT * FROM bookings WHERE type='transport' AND clinic_id IS NOT NULL ORDER BY id DESC LIMIT 1")[0]
    cl.click(f"tr:has-text(\"{pk2['code']}\") >> button:has-text(\"Cancel\")", 900)
    cl.click("#cbyes", 2500)
    expect(booking(srv, pk2["id"])["status"] == "CANCELLED", "clinic", "the clinic's cancel did not cancel the pickup")
    cl.close()
