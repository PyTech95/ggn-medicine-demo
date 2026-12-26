"""Opens every screen of every role, clicks every button once, and reports JavaScript errors, failed requests and
junk text. Nothing is confirmed: confirmation boxes are closed, so the data stays as seeded."""
import re
import sys
import time

from playwright.sync_api import sync_playwright

from lib import Actor, Server, launch, problem, report, step, PROBLEMS

ROLES = [  # name, phone, desktop?, home hash
    ("patient", "9810000001", False, "#/p"), ("patient2", "9810000002", False, "#/p"),
    ("collector", "9810000011", False, "#/r"), ("logistics", "9810000016", False, "#/r"), ("driver", "9810000017", False, "#/r"),
    ("lab", "9810000101", True, "#/lab"), ("clinic", "9810000301", True, "#/clinic"),
    ("shop", "9810000202", True, "#/dist"), ("distributor", "9810000201", True, "#/dist"),
    ("admin", "9810000999", True, "#/admin"), ("ops", "9810000998", True, "#/admin"),
]
SKIP = re.compile(r"log ?out|sign out|delete (my )?account|reset demo|erase|switch profile", re.I)
SKIP_OC = re.compile(r"logout|resetDemo|deleteAccount|doReset|switchTo|becomePatient|window\.print|print\(\)|startCall|scanQR")
LIST = """() => [...document.querySelectorAll('button, a.btn, [onclick], .tabs button, summary')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 4 && r.height > 4 && getComputedStyle(e).visibility !== 'hidden' && !e.disabled; })
  .map(e => ({ text: (e.innerText || e.getAttribute('aria-label') || '').trim().slice(0, 50), oc: (e.getAttribute('onclick') || '').slice(0, 120), href: e.getAttribute('href') || '', tag: e.tagName, inModal: !!e.closest('.modal, .mbox, #modal, .sheet') }))"""


def pattern(h):
    return re.sub(r"\d+", "N", h)


def sweep_role(srv, br, name, phone, desk, home, monkey=True):
    a = Actor(srv, br, name, phone, desk=desk)
    a.p.on("dialog", lambda d: None)
    seen, queue, pats = set(), [home], {}
    pages = 0
    while queue and pages < 70:
        h = queue.pop(0)
        if h in seen:
            continue
        seen.add(h)
        pt = pattern(h)
        pats[pt] = pats.get(pt, 0) + 1
        if pats[pt] > 2:
            continue
        step(f"{name} {h}")
        a.go(h, 1500)
        if a.js("location.hash") != h and not a.js("location.hash").startswith(h.split("?")[0]):
            continue      # redirected: not a page of this role
        pages += 1
        a.check_screen()
        links = a.js("() => [...document.querySelectorAll('a[href^=\"#/\"]')].map(e => e.getAttribute('href'))")
        for l in links:
            if l not in seen and l not in queue and not re.match(r"#/(login|signup|go/|join)?$", l) and "logout" not in l:
                queue.append(l)
        if not monkey:
            continue
        els = a.js(LIST)
        done = set()
        for e in els:
            if e["inModal"] or SKIP.search(e["text"]) or SKIP_OC.search(e["oc"]):
                continue
            if e["href"] and not e["oc"]:
                continue      # plain links are followed by the page walk
            key = re.sub(r"\(.*", "", e["oc"]) or e["text"]
            if key in done:
                continue
            done.add(key)
            step(f"{name} {h} → click “{e['text'][:30]}” {e['oc'][:50]}")
            try:
                loc = a.p.locator(f"[onclick={repr_js(e['oc'])}]") if e["oc"] else a.p.get_by_role("button", name=e["text"], exact=True)
                tgt = None
                for i in range(min(loc.count(), 6)):
                    if loc.nth(i).is_visible():
                        tgt = loc.nth(i)
                        break
                if not tgt:
                    continue
                tgt.click(timeout=2500, no_wait_after=True)
            except Exception as ex:
                continue
            a.wait(650)
            a.check_screen(f"{h} after “{e['text'][:30]}”")
            # buttons inside the box that opened: click the harmless ones (tabs, toggles), never the confirm
            try:
                a.js("() => { if (typeof closeModal === 'function') closeModal(); document.querySelectorAll('.sheet-back,.modal-back').forEach(x => x.click()); }")
            except Exception:
                pass
            if a.js("location.hash") != h:
                a.go(h, 900)
            else:
                a.wait(150)
    a.close()
    return pages


def repr_js(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


if __name__ == "__main__":
    nasty = "--nasty" in sys.argv
    only = {a for a in sys.argv[1:] if not a.startswith("-")}
    srv = Server(port=8812 if nasty else 8811).start()
    if nasty:
        # Real names have apostrophes, quotes and ampersands (D'Souza, 10's, "Sons", M&S). Every screen and every
        # button must survive them.
        tail = " D'Souza & \"Sons\" <b>10's</b>"
        for table, cols in (("users", ["name"]), ("riders", ["name"]), ("labs", ["name"]), ("clinics", ["name", "doctor"]),
                            ("distributors", ["name"]), ("recipients", ["name", "contact"]), ("products", ["name", "pack"]),
                            ("members", ["name"]), ("tests", ["name"]), ("territories", ["name"])):
            for c in cols:
                srv.sql(f"UPDATE {table} SET {c}=COALESCE({c},'') || ? WHERE COALESCE({c},'') NOT LIKE '%Souza%'", (tail,))
        srv.sql("UPDATE bookings SET patient_name=patient_name || ?, pickup_name=CASE WHEN pickup_name IS NULL THEN NULL ELSE pickup_name || ? END, "
                "drop_name=CASE WHEN drop_name IS NULL THEN NULL ELSE drop_name || ? END, notes=notes || ?", (tail, tail, tail, tail))
        srv.sql("UPDATE med_orders SET patient_name=patient_name || ?, request=COALESCE(request,'') || ?", (tail, tail))
    t0 = time.time()
    try:
        with sync_playwright() as pw:
            br = launch(pw)
            for name, phone, desk, home in ROLES:
                if only and name not in only:
                    continue
                n = sweep_role(srv, br, name, phone, desk, home)
                print(f"== {name}: {n} pages, {len(PROBLEMS)} problems so far, {time.time() - t0:.0f}s", flush=True)
            br.close()
    finally:
        srv.stop()
    report("sweep")
