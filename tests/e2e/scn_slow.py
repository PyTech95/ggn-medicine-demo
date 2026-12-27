"""A slow connection and a quick finger. Someone opens a tab, its data takes a second or two, and before it arrives
they open another tab. The first tab's answer must not draw over the second one, must not leave its refresh timer
running there, and must not throw an error. A screen the person stays on must still draw, however slow the answer.

Found on the live site (27 Dec): Lab → Settlement, then Box labels on a slow line showed Settlement under the Box
labels tab. The fix is in core.js (pageRun, api, every, route)."""
from lib import Actor, expect, step

# Answers to these paths are held back by this many milliseconds, inside the browser: a slow network for that call.
SLOW_JS = """() => { if (window.__slow) return; window.__slow = {}; window.__seen = [];
  const f = window.fetch.bind(window);
  window.fetch = (u, o) => { const p = String(u).replace(location.origin, ''); window.__seen.push([Date.now(), p.split('?')[0]]);
    const k = Object.keys(window.__slow).find(k => p.startsWith(k));
    return k ? new Promise(r => setTimeout(r, window.__slow[k])).then(() => f(u, o)) : f(u, o); }; }"""


def slow(a, paths):
    a.js(SLOW_JS)
    a.js("p => { window.__slow = p; }", paths)


def h1(a, box):
    return a.js("s => { const e = document.querySelector(s + ' h1'); return e ? e.innerText.trim() : ''; }", box)


def hop(a, first, then, box, want, label, gap=250, settle=2300):
    """Open `first` (slow), move to `then` before its data arrives, and check that `then` is what stays on screen."""
    step(label)
    a.go(first, gap)
    a.go(then, settle)
    got = h1(a, box)
    expect(want in got, a.name, f"{label}: after leaving {first} for {then} the screen should say “{want}”, it says “{got}”")


def run(srv, br):
    # ---- lab desk
    lab = Actor(srv, br, "lab", "9810000101", desk=True)
    slow(lab, {"/api/lab/home": 1300})
    hop(lab, "#/lab/statement", "#/lab/labels", "#lab", "Box labels", "lab: Settlement is slow, Box labels opened meanwhile")
    expect(lab.js("() => document.querySelectorAll('.lbl').length") == 12, "lab", "the 12 box labels stay on screen")
    hop(lab, "#/lab/tests", "#/lab/support", "#lab", "Support", "lab: Tests is slow, Support opened meanwhile")
    hop(lab, "#/lab", "#/lab/plan", "#lab", "plan", "lab: Samples is slow, Plan opened meanwhile")

    step("lab: a slow Receive tab must not leave its refresh timer running on Box labels")
    lab.go("#/lab/receive", 250)
    lab.go("#/lab/labels", 2300)
    lab.js("() => { window.__seen = []; }")
    lab.wait(4200)
    late = lab.js("() => window.__seen.filter(s => s[1] === '/api/lab/home').length")
    expect(late == 0, "lab", f"Box labels makes no calls for sample data; saw {late} in 4 seconds (a timer of the tab that was left)")
    expect("Box labels" in h1(lab, "#lab"), "lab", "Box labels is still on screen after the Receive answer arrived")

    step("lab: Box labels is slow, Tests opened meanwhile (the late labels have nowhere to go)")
    slow(lab, {"/api/labels": 1300})
    lab.go("#/lab/labels", 250)
    lab.go("#/lab/tests", 2300)
    expect("Tests" in h1(lab, "#lab"), "lab", f"Tests and packages stays on screen, it says “{h1(lab, '#lab')}”")

    step("lab: a tab the person stays on still draws, however slow")
    slow(lab, {"/api/lab/home": 1800})
    lab.go("#/lab/statement", 2900)
    expect("Settlement" in h1(lab, "#lab"), "lab", f"Settlement draws when its slow answer arrives, it says “{h1(lab, '#lab')}”")
    step("lab: tapping the same tab again while it loads draws it once, correctly")
    lab.go("#/lab/tests", 300)
    lab.go("#/lab/tests", 2900)
    expect("Tests" in h1(lab, "#lab"), "lab", f"Tests and packages draws after a second tap, it says “{h1(lab, '#lab')}”")
    step("lab: another month on Settlement is dropped if the person has left the tab")
    slow(lab, {})
    lab.go("#/lab/statement", 1200)
    slow(lab, {"/api/lab/home": 1300})
    lab.js("() => { const s = document.querySelector('#lab select'); labMonth(s.options[s.options.length - 1].value); }")
    lab.go("#/lab/labels", 2300)
    expect("Box labels" in h1(lab, "#lab"), "lab", f"Box labels stays after a month was picked on Settlement, it says “{h1(lab, '#lab')}”")
    step("lab: the samples list keeps refreshing after all this")
    slow(lab, {})
    lab.go("#/lab", 1200)
    lab.js("() => { window.__seen = []; }")
    lab.wait(5600)
    polls = lab.js("() => window.__seen.filter(s => s[1] === '/api/lab/home').length")
    expect(polls >= 1, "lab", f"the Samples tab refreshes itself every 5 seconds; saw {polls} calls in 5.6 seconds")
    lab.close()

    # ---- admin
    adm = Actor(srv, br, "admin", "9810000999", desk=True)
    slow(adm, {"/api/admin/finance": 1300, "/api/admin/riders": 1300, "/api/admin/dashboard": 1300})
    hop(adm, "#/admin/finance", "#/admin/coupons", "#adm", "Coupons", "admin: Finance is slow, Coupons opened meanwhile")
    hop(adm, "#/admin/riders", "#/admin/staff", "#adm", "Staff", "admin: Riders is slow, Staff opened meanwhile")
    hop(adm, "#/admin", "#/admin/coupons", "#adm", "Coupons", "admin: Live operations is slow, Coupons opened meanwhile")
    step("admin: Finance still draws when the person waits for it")
    adm.go("#/admin/finance", 2600)
    expect("Finance" in h1(adm, "#adm"), "admin", f"Finance draws when its slow answer arrives, it says “{h1(adm, '#adm')}”")
    step("admin: an answer asked for by a tap still arrives (taps are never dropped)")
    slow(adm, {})
    adm.go("#/admin", 1500)
    slow(adm, {"/api/admin/summary": 900})
    adm.click("Daily summary", wait=1800)
    expect("Daily summary" in adm.text("#asum"), "admin", "the daily summary appears after its slow answer")
    adm.close()

    # ---- clinic and distributor
    cl = Actor(srv, br, "clinic", "9810000301", desk=True)
    slow(cl, {"/api/clinic/home": 1300})
    hop(cl, "#/clinic", "#/clinic/plan", "#cln", "plan", "clinic: Send samples is slow, Plan opened meanwhile")
    hop(cl, "#/clinic/history", "#/clinic/support", "#cln", "Support", "clinic: Pickups is slow, Support opened meanwhile")
    cl.close()

    ds = Actor(srv, br, "distributor", "9810000201", desk=True)
    slow(ds, {"/api/dist/home": 1300})
    hop(ds, "#/dist/statement", "#/dist/support", "#dst", "Support", "distributor: Statement is slow, Support opened meanwhile")
    hop(ds, "#/dist/products", "#/dist/plan", "#dst", "plan", "distributor: Products is slow, Plan opened meanwhile")
    step("distributor: the dashboard still draws and refreshes")
    slow(ds, {})
    ds.go("#/dist", 1600)
    expect(ds.has("#dkpi .kpi"), "distributor", "the dashboard numbers are on screen")
    ds.close()

    # ---- rider phone: a slow Earnings answer after going back to Jobs
    rd = Actor(srv, br, "rider", "9810000016")
    slow(rd, {"/api/rider/home": 1300})
    step("rider: Earnings is slow, Jobs opened meanwhile")
    rd.go("#/r/earnings", 250)
    rd.go("#/r", 2600)
    expect(rd.has("#rh") and not rd.has("#re"), "rider", "the Jobs screen stays; Earnings does not come back over it")
    expect("On duty" in rd.text("#rh"), "rider", "the Jobs screen has drawn itself")
    rd.close()

    # ---- nobody logged in: the first screen is slow and the person taps Log in
    g = Actor(srv, br, "visitor", desk=True, login=False)
    slow(g, {"/api/demo/accounts": 1300})
    step("visitor: the home screen is slow, Log in opened meanwhile")
    g.go("#/", 200)
    g.js("() => { window.__slow = {}; }")
    g.go("#/login", 2300)
    expect(g.has("#pwf") or g.has("#otpbox"), "visitor", "the Log in screen stays on screen")
    expect(g.js("() => !document.querySelector('.land')"), "visitor", "the home screen has not drawn itself over Log in")
    g.close()
