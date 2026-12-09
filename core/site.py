"""Public website: home, test rate list and test pages, areas we cover, medicine delivery, partners, about, contact,
policies, account deletion, sitemap and robots. Server-rendered for search engines; the web app lives at /app.

Every number on these pages (prices, fees, zones, slots, labs) is read from the live database, so the website and
the app never disagree.
"""
import html
import json
import math
import re

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, Response

from . import config as C
from . import geo
from .common import SLOTS, rupee, today_ist
from .db import q, setting
from .dispatch import slot_availability

router = APIRouter()
E = html.escape

# Blood-collection tube caps: what the patient will actually see the collector use.
TUBES = {"lav": ("Lavender cap", "#8E7CC3", "EDTA whole blood"), "gold": ("Gold cap", "#D9A93A", "serum"),
         "grey": ("Grey cap", "#8A9499", "fluoride plasma for sugar"), "urine": ("Urine cup", "#E4CF55",
                                                                              "sterile container")}


def tubes_for(name, includes=""):
    text = (name + " " + (includes or "")).lower()
    out = []
    if "cbc" in text or "blood count" in text or "hba1c" in text:
        out.append("lav")
    if any(k in text for k in ("lipid", "liver", "kidney", "thyroid", "vitamin", "crp", "dengue", "c-reactive")):
        out.append("gold")
    if "sugar" in text or "glucose" in text:
        out.append("grey")
    if "urine" in text:
        out.append("urine")
    return out or ["gold"]


def slug(s):
    s = re.sub(r"\(.*?\)", "", s.lower())
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def base_url(req: Request):
    return C.PUBLIC_URL or str(req.base_url).rstrip("/")


# ------------------------------------------------------------------ data
def catalog():
    """Tests and packages grouped by name across active partner labs: lowest price, labs offering it."""
    rows = q("SELECT t.*, l.name AS lab_name, l.accreditation FROM tests t JOIN labs l ON l.id=t.lab_id "
             "WHERE t.active=1 AND l.active=1 ORDER BY t.is_package DESC, t.price")
    out = {}
    for r in rows:
        k = slug(r["name"])
        it = out.setdefault(k, {"slug": k, "name": r["name"], "price": r["price"], "mrp": r["mrp"] or 0,
                                "fasting": r["fasting"], "category": r["category"], "is_package": r["is_package"],
                                "includes": r["includes"] or "", "hours": max(1, round((r["sla_min"] or 240) / 60)),
                                "labs": [], "tubes": tubes_for(r["name"], r["includes"]), "id": r["id"]})
        if r["price"] < it["price"]:
            it.update(price=r["price"], id=r["id"])
        it["mrp"] = max(it["mrp"], r["mrp"] or 0)
        it["labs"].append({"name": r["lab_name"], "price": r["price"], "acc": r["accreditation"], "id": r["lab_id"],
                           "test_id": r["id"]})
    return list(out.values())


def areas():
    rows = q("SELECT * FROM areas ORDER BY name")
    zones = {(z["q"], z["r"]): z for z in q("SELECT z.*, t.name AS tname, t.color FROM zones z LEFT JOIN territories t "
                                             "ON t.id=z.territory_id")}
    for a in rows:
        z = zones.get(geo.point_to_hex(a["lat"], a["lng"]))
        a["slug"] = slug(a["name"])
        a["zone"] = z
        a["covered"] = bool(z and z["active"])
    return rows


def hhmm(t):
    """'07:00' → '7 am', '16:00' → '4 pm'."""
    h = int(t[:2])
    return f"{h % 12 or 12} {'am' if h < 12 else 'pm'}"


def fees():
    return int(setting("collection_fee")), int(setting("free_above"))


# ------------------------------------------------------------------ hexagon coverage map (signature element)
def hex_map(highlight=None, labs=True, small=False):
    zones = q("SELECT z.*, t.color, t.name AS tname FROM zones z LEFT JOIN territories t ON t.id=z.territory_id")
    if not zones:
        return ""
    S = geo.S
    polys, xs, ys = [], [], []
    for z in zones:
        cx = S * math.sqrt(3) * (z["q"] + z["r"] / 2)
        cy = S * 1.5 * z["r"]
        pts = []
        for i in range(6):
            ang = math.radians(60 * i - 30)
            px, py = cx + S * math.cos(ang), cy - S * math.sin(ang)
            pts.append((px, py))
            xs.append(px)
            ys.append(py)
        polys.append((z, pts, cx, cy))
    pad = 0.6
    minx, maxx, miny, maxy = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    sc = 40  # svg units per km
    W, H = (maxx - minx) * sc, (maxy - miny) * sc
    parts = []
    for z, pts, cx, cy in polys:
        on = z["active"] and z["color"]
        fill = z["color"] if on else "#D5DEE0"
        d = "M" + " L".join(f"{(px - minx) * sc:.1f},{(py - miny) * sc:.1f}" for px, py in pts) + " Z"
        hl = " hl" if highlight and z["id"] == highlight else ""
        title = f"{z['id']} · {z['name']}" + (f" · {z['tname']}" if on else " · not covered yet")
        parts.append(f'<path class="hx{hl}" data-zone="{E(z["id"])}" d="{d}" fill="{fill}"><title>{E(title)}</title>'
                     f'</path>')
        if not small:
            parts.append(f'<text class="hz" x="{(cx - minx) * sc:.1f}" y="{(cy - miny) * sc + 4:.1f}">'
                         f'{E(z["id"])}</text>')
    if labs:
        for l in q("SELECT name, lat, lng FROM labs WHERE active=1"):
            lx = (l["lng"] - geo.LNG0) * geo.KLNG
            ly = -(l["lat"] - geo.LAT0) * geo.KLAT
            parts.append(f'<g class="lab"><circle cx="{(lx - minx) * sc:.1f}" cy="{(ly - miny) * sc:.1f}" r="7"/>'
                         f'<title>{E(l["name"])}</title></g>')
    proj = {"minx": minx, "miny": miny, "sc": sc, "lat0": geo.LAT0, "lng0": geo.LNG0, "klat": geo.KLAT,
            "klng": geo.KLNG}
    return (f'<svg class="hexmap" viewBox="0 0 {W:.0f} {H:.0f}" role="img" aria-label="Map of the zones we cover '
            f'in {E(C.BRAND["city"])}" data-proj=\'{json.dumps(proj)}\'>{"".join(parts)}'
            f'<g id="pin" class="pin" style="display:none"><circle r="11"/><circle r="4" class="dot"/></g></svg>')


# ------------------------------------------------------------------ layout
LOGO = ('<svg viewBox="0 0 48 48" aria-hidden="true"><rect width="48" height="48" rx="12" fill="#0E5E6F"/><path '
        'd="M24 8.5c-6.7 0-12.1 5.3-12.1 11.9 0 8.7 12.1 18.6 12.1 18.6s12.1-9.9 12.1-18.6C36.1 13.8 30.7 8.5 24 8.5z" '
        'fill="#fff"/><rect x="21.7" y="14.3" width="4.6" height="12.4" rx="1.2" fill="#15936B"/><rect x="17.8" '
        'y="18.2" width="12.4" height="4.6" rx="1.2" fill="#15936B"/></svg>')
NAV = [("/tests", "Tests & packages"), ("/medicines", "Medicines"), ("/areas", "Areas"), ("/partners", "Partners"),
       ("/contact", "Contact")]


def page(req, title, desc, body, path="/", jsonld=None, active="", noindex=False):
    B = C.BRAND
    url = base_url(req) + path
    lds = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>'
                  for j in (jsonld or []))
    nav = "".join(f'<a href="{h}"{" aria-current=page" if active == h else ""}>{E(l)}</a>' for h, l in NAV)
    demo = ('<div class="demo-strip">This is a demo with sample data. <a href="/app">Open the apps with demo logins</a>'
            '</div>') if C.DEMO_MODE else ""
    year = today_ist().year
    return HTMLResponse(f"""<!DOCTYPE html><html lang="en-IN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
<link rel="canonical" href="{E(url)}">{'<meta name="robots" content="noindex">' if noindex or C.DEMO_MODE else ''}
<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{E(url)}">
<meta property="og:image" content="{E(base_url(req))}/static/icon-512.png"><meta name="theme-color" content="#0E5E6F">
<link rel="icon" href="/static/icon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/static/icon-512.png">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/static/site.css?v=3">{lds}
<script>if(location.hash.indexOf('#/')===0)location.replace('/app'+location.search+location.hash);</script>
</head><body>{demo}
<header class="top"><div class="wrap row">
<a class="brand" href="/">{LOGO}<span>{E(B['name'])}</span></a>
<nav class="nav" id="nav">{nav}</nav>
<div class="top-cta"><a class="login" href="/app">Log in</a><a class="btn" href="/app#/p/book">Book a test</a>
<button class="menu" aria-label="Menu" aria-expanded="false" onclick="toggleNav(this)">Menu</button></div>
</div></header>
<main id="main">{body}</main>
<footer class="foot"><div class="wrap fgrid">
<div><a class="brand" href="/">{LOGO}<span>{E(B['name'])}</span></a>
<p>{E(B['company'])}<br>Home sample collection and medicine delivery in {E(B['city'])}.</p>
<p>Call <a href="tel:{E(re.sub(r'[^0-9+]', '', B['support_phone']))}">{E(B['support_phone'])}</a><br>
<a href="mailto:{E(B['support_email'])}">{E(B['support_email'])}</a><br>7 am to 9 pm, every day</p></div>
<div><h4>Book</h4><a href="/tests">Rate list</a><a href="/tests#packages">Health packages</a><a href="/medicines">Order medicines</a>
<a href="/areas">Areas we cover</a><a href="/app">Track a booking</a></div>
<div><h4>Company</h4><a href="/about">About us</a><a href="/partners">Partner with us</a><a href="/partners#rider">Become a rider</a>
<a href="/contact">Contact</a></div>
<div><h4>Policies</h4><a href="/privacy">Privacy policy</a><a href="/terms">Terms of use</a><a href="/refund-policy">Cancellation and refunds</a>
<a href="/delete-account">Delete your account</a></div>
</div><div class="wrap fine">© {year} {E(B['company'])}. Tests are done by independent partner laboratories; reports are
issued by the lab. {E(B['name'])} does not give medical advice.</div></footer>
<script src="/static/site.js?v=3" defer></script></body></html>""")


def tube_chips(keys):
    return "".join(f'<span class="tube" title="{E(TUBES[k][2])}"><i style="background:{TUBES[k][1]}"></i>'
                   f'{E(TUBES[k][0])}</span>' for k in keys)


def org_ld(req):
    B = C.BRAND
    return {"@context": "https://schema.org", "@type": "MedicalBusiness", "name": B["name"],
            "legalName": B["company"], "url": base_url(req), "logo": base_url(req) + "/static/icon-512.png",
            "telephone": B["support_phone"], "email": B["support_email"],
            "areaServed": {"@type": "City", "name": B["city"]},
            "openingHours": "Mo-Su 07:00-21:00", "priceRange": "₹₹",
            "address": {"@type": "PostalAddress", "addressLocality": B["city"], "addressRegion": "Haryana",
                        "addressCountry": "IN"}}


def not_found(req):
    r = page(req, "Page not found", "This page does not exist.", f"""<section class="wrap narrow pad">
<h1>We could not find that page</h1><p class="lead">The link may be old. These pages are a good place to start:</p>
<p><a class="btn" href="/tests">See the rate list</a> <a class="btn ghost" href="/">Go to the home page</a></p></section>""",
             noindex=True)
    r.status_code = 404
    return r


# ------------------------------------------------------------------ pages
@router.get("/", response_class=HTMLResponse)
def home(req: Request):
    if req.query_params.get("app"):              # older app builds open "/?app=patient"
        return RedirectResponse("/app?" + str(req.query_params), 302)
    B = C.BRAND
    fee, free = fees()
    cat = catalog()
    pk = [c for c in cat if c["is_package"]][:4]
    tests = [c for c in cat if not c["is_package"]]
    ar = areas()
    covered = [a for a in ar if a["covered"]]
    nz = q("SELECT COUNT(*) AS n FROM zones WHERE active=1", one=True)["n"]
    labs = q("SELECT name, sector, accreditation FROM labs WHERE active=1")
    first_slot = hhmm(SLOTS[0])
    opts = "".join(f'<option value="{a["lat"]},{a["lng"]}">{E(a["name"])}</option>' for a in ar)
    pk_html = "".join(f"""<a class="pk" href="/tests/{p['slug']}"><h3>{E(p['name'])}</h3>
<p class="inc">{E(p['includes'])}</p><div class="pk-foot"><span class="price">{rupee(p['price'])}</span>
{f"<s>{rupee(p['mrp'])}</s>" if p['mrp'] > p['price'] else ''}<span class="meta">{len(p['includes'].split(','))} tests
{' · fasting' if p['fasting'] else ''}</span></div></a>""" for p in pk)
    popular = "".join(f'<li><a href="/tests/{t["slug"]}">{E(t["name"])}</a><span>{rupee(t["price"])}</span></li>'
                      for t in tests[:8])
    faq = [
        ("How early can the collector come?", f"Visits start at {first_slot} every day. Tests that need fasting are "
         f"best booked in the first morning slots."),
        ("What does home collection cost?", f"A collection fee of {rupee(fee)} is added to the test price. It is free "
         f"when your tests add up to {rupee(free)} or more."),
        ("Who collects the sample?", "A trained phlebotomist from our own team, with a sealed single-use kit. The "
         "sample goes into a numbered, sealed box that is scanned again at the lab."),
        ("When will I get the report?", "Most routine tests are reported the same day; special tests take 24 to 48 "
         "hours. You get the report link by email and in the app."),
        ("Can I book for my parents?", "Yes. Add family members once and choose who the visit is for. You can pay "
         "online, by UPI or in cash to the collector."),
        ("Which areas do you cover?", f"{len(covered)} localities across {nz} zones of {B['city']}. Check your "
         f"sector at the top of this page."),
    ]
    faq_html = "".join(f"<details><summary>{E(qn)}</summary><p>{E(a)}</p></details>" for qn, a in faq)
    ld = [org_ld(req), {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": qn, "acceptedAnswer": {"@type": "Answer", "text": a}} for qn, a in faq]}]
    body = f"""
<section class="hero"><div class="wrap hero-grid">
<div class="hero-copy">
<h1>Blood tests at home, anywhere in {E(B['city'])}</h1>
<p class="lead">A trained collector comes to your door from {first_slot}. Your sample travels in a sealed, tracked box to a
partner lab, and the report reaches your phone.</p>
<form class="check" id="check" onsubmit="return checkArea(event)">
<label for="area">Check your area</label>
<div class="check-row"><select id="area" required><option value="">Choose your sector or locality</option>{opts}</select>
<button class="btn" type="submit">Check</button></div>
<button class="linkish" type="button" onclick="useLocation()">Use my current location</button>
<div id="check-out" class="check-out" aria-live="polite"></div>
</form>
<ul class="facts"><li><b>{rupee(fee)}</b> collection fee, free above {rupee(free)}</li>
<li><b>{len(labs)}</b> partner labs{', ' + E(', '.join(sorted({l['accreditation'] for l in labs if l['accreditation']}))) + ' accredited' if labs else ''}</li>
<li><b>{len(covered)}</b> localities covered</li></ul>
</div>
<figure class="hero-map">{hex_map()}<figcaption>Each hexagon is a 2.8 km zone. Colours show which collector's
territory it belongs to; white dots are partner labs.</figcaption></figure>
</div></section>

<section class="wrap pad steps-sec"><h2>How a home visit works</h2>
<ol class="steps">
<li><h3>Book in a minute</h3><p>Pick tests or a package, the person, your address on the map and a time slot.</p></li>
<li><h3>Collector arrives</h3><p>You get their name before the visit and can follow them live. Share your 4-digit code at the door.</p></li>
<li><h3>Sealed and scanned</h3><p>Tubes go into a numbered box. The lab scans it and confirms the tube count with a one-time code.</p></li>
<li><h3>Report on your phone</h3><p>Usually the same day, with every value explained against the lab’s range and compared with last time.</p></li>
</ol></section>

<section class="band"><div class="wrap pad"><div class="sec-head"><h2>Health packages</h2><a href="/tests#packages">All packages and tests</a></div>
<div class="pk-grid">{pk_html}</div></div></section>

<section class="wrap pad two">
<div><h2>Popular tests</h2><ul class="rate">{popular}</ul><p><a href="/tests">Full rate list</a></p></div>
<div><h2>Medicines, delivered</h2><p>Upload a prescription and a partner pharmacy sends you a priced quote. Approve it and
a rider brings the medicines, usually within two hours. You pay online or in cash at the door, and hand over a one-time
code so the parcel reaches only you.</p><p><a class="btn ghost" href="/medicines">How medicine orders work</a></p></div>
</section>

<section class="band"><div class="wrap pad two">
<div><h2>Every result, explained</h2><p>The app shows each value next to the lab’s reference range, marks what is borderline
or outside it in plain words, and compares it with your earlier tests on a simple chart. Keep your home BP, sugar and
weight readings in the same place, for every family member.</p></div>
<div><h2>What happens after the report</h2><p>Ask for a free call with a doctor about the report, or share it with your
own doctor through a private link that expires. We remind you when a re-test is due and when medicines are about to run
out, and the pharmacy can offer same-salt generics that cost less.</p></div>
</div></section>

<section class="wrap pad faq"><h2>Questions people ask</h2>{faq_html}</section>

<section class="cta-band"><div class="wrap row-split"><div><h2>Book a home visit</h2>
<p>Morning slots fill first. Book tonight for tomorrow.</p></div>
<div class="row gap"><a class="btn light" href="/app#/p/book">Book a test</a>
<a class="btn outline" href="tel:{E(re.sub(r'[^0-9+]', '', B['support_phone']))}">Call {E(B['support_phone'])}</a></div></div></section>"""
    return page(req, f"Home blood test collection in {B['city']} · {B['name']}",
                f"Book a blood test at home in {B['city']}. Trained collectors from {first_slot}, sealed sample boxes, "
                f"partner labs and reports on your phone. Collection {rupee(fee)}, free above {rupee(free)}.",
                body, "/", ld)


@router.get("/tests", response_class=HTMLResponse)
def tests_page(req: Request):
    B = C.BRAND
    fee, free = fees()
    cat = catalog()
    pk = [c for c in cat if c["is_package"]]
    ts = sorted([c for c in cat if not c["is_package"]], key=lambda c: (c["category"], c["name"]))
    cats = sorted({c["category"] for c in ts})
    pk_html = "".join(f"""<a class="pk" href="/tests/{p['slug']}"><h3>{E(p['name'])}</h3><p class="inc">{E(p['includes'])}</p>
<div class="pk-foot"><span class="price">{rupee(p['price'])}</span>{f"<s>{rupee(p['mrp'])}</s>" if p['mrp'] > p['price'] else ''}
<span class="meta">{'Fasting 10–12 h · ' if p['fasting'] else ''}report in {p['hours']} h</span></div></a>""" for p in pk)
    rows = "".join(f"""<tr data-cat="{E(t['category'])}" data-q="{E(t['name'].lower())}"><td><a href="/tests/{t['slug']}">{E(t['name'])}</a>
<div class="tubes">{tube_chips(t['tubes'])}</div></td><td>{E(t['category'])}</td><td>{'Yes' if t['fasting'] else 'No'}</td>
<td>{t['hours']} h</td><td class="num">{rupee(t['price'])}</td></tr>""" for t in ts)
    chips = '<button class="chip on" data-cat="">All</button>' + "".join(
        f'<button class="chip" data-cat="{E(c)}">{E(c)}</button>' for c in cats)
    ld = [{"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "url": base_url(req) + "/tests/" + c["slug"], "name": c["name"]}
        for i, c in enumerate(pk + ts)]}]
    body = f"""<section class="wrap pad"><h1>Tests and health packages</h1>
<p class="lead">Prices include the lab's charge. Home collection is {rupee(fee)} per visit and free when the tests add up
to {rupee(free)}. The tube colours show what the collector will draw.</p>
<h2 id="packages">Health packages</h2><div class="pk-grid">{pk_html}</div>
<h2 class="mt">Rate list</h2>
<div class="filter"><input id="tq" type="search" placeholder="Search tests, e.g. thyroid" aria-label="Search tests">
<div class="chips" id="tcat">{chips}</div></div>
<div class="table-wrap"><table class="rates" id="rates"><thead><tr><th>Test</th><th>Group</th><th>Fasting</th><th>Report</th>
<th class="num">Price</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="note">Report times are from when the sample reaches the lab. Prices are the lowest across our partner labs;
you choose the lab while booking.</p></section>"""
    return page(req, f"Blood test prices and health packages in {B['city']} · {B['name']}",
                f"Rate list for blood tests and health packages with home sample collection in {B['city']}: "
                f"CBC, thyroid, lipid, HbA1c, vitamin D and more, with fasting needs and report times.",
                body, "/tests", ld, "/tests")


@router.get("/tests/{s}", response_class=HTMLResponse)
def test_detail(s: str, req: Request):
    B = C.BRAND
    fee, free = fees()
    cat = catalog()
    t = next((c for c in cat if c["slug"] == s), None)
    if not t:
        return not_found(req)
    labs = "".join(f"<li><span>{E(l['name'])}{(' · ' + E(l['acc'])) if l['acc'] else ''}</span><b>{rupee(l['price'])}</b>"
                   f"</li>" for l in sorted(t["labs"], key=lambda l: l["price"]))
    inc = "".join(f"<li>{E(i.strip())}</li>" for i in t["includes"].split(",") if i.strip())
    related = [c for c in cat if c["slug"] != s and (c["category"] == t["category"] or c["is_package"])][:4]
    rel = "".join(f'<li><a href="/tests/{c["slug"]}">{E(c["name"])}</a><span>{rupee(c["price"])}</span></li>'
                  for c in related)
    prep = ("Do not eat or drink anything except water for 10–12 hours before the visit. Book an early morning slot."
            if t["fasting"] else "No fasting is needed. Book any slot that suits you.")
    tubes = "".join(f"<li><i style='background:{TUBES[k][1]}'></i>{E(TUBES[k][0])}: {E(TUBES[k][2])}</li>"
                    for k in t["tubes"])
    kind = "package" if t["is_package"] else "test"
    ld = [{"@context": "https://schema.org", "@type": "Product", "name": t["name"], "category": "Diagnostic test",
           "description": (t["includes"] or t["name"]) + f" with home sample collection in {B['city']}.",
           "brand": {"@type": "Brand", "name": B["name"]},
           "offers": {"@type": "AggregateOffer", "priceCurrency": "INR", "lowPrice": min(l["price"] for l in t["labs"]),
                      "highPrice": max(l["price"] for l in t["labs"]), "offerCount": len(t["labs"]),
                      "availability": "https://schema.org/InStock"}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Tests", "item": base_url(req) + "/tests"},
              {"@type": "ListItem", "position": 2, "name": t["name"], "item": base_url(req) + "/tests/" + s}]}]
    body = f"""<section class="wrap pad detail"><nav class="crumbs"><a href="/tests">Tests</a> / {E(t['name'])}</nav>
<div class="detail-grid"><div>
<h1>{E(t['name'])}</h1>
<p class="lead">{'A ' + str(len(t['includes'].split(','))) + '-test ' + kind + ' ' if t['is_package'] else ''}with home sample
collection anywhere we cover in {E(B['city'])}. Report in about {t['hours']} hours after the sample reaches the lab.</p>
{f'<h2>What is included</h2><ul class="inc-list">{inc}</ul>' if inc else ''}
<h2>Before the test</h2><p>{E(prep)}</p>
<h2>What the collector will draw</h2><ul class="tube-list">{tubes}</ul>
<h2>Price at each partner lab</h2><ul class="rate">{labs}</ul>
</div>
<aside class="buy"><div class="price-big">{rupee(t['price'])}</div>{f"<s>MRP {rupee(t['mrp'])}</s>" if t['mrp'] > t['price'] else ''}
<p>+ {rupee(fee)} home collection{f', free on orders of {rupee(free)} and more' if free else ''}</p>
<a class="btn block" href="/app#/p/book?test={t['id']}">Book this {kind}</a>
<p class="small">{'Fasting: 10–12 hours' if t['fasting'] else 'No fasting needed'}<br>Report in about {t['hours']} hours</p>
{f'<h3>Also booked</h3><ul class="rate small">{rel}</ul>' if rel else ''}</aside></div></section>"""
    return page(req, f"{t['name']} at home in {B['city']} · from {rupee(t['price'])} · {B['name']}",
                f"Book {t['name']} with home sample collection in {B['city']} from {rupee(t['price'])}. "
                f"{'Fasting needed. ' if t['fasting'] else 'No fasting. '}Report in about {t['hours']} hours.",
                body, "/tests/" + s, ld, "/tests")


@router.get("/areas", response_class=HTMLResponse)
def areas_page(req: Request):
    B = C.BRAND
    ar = areas()
    terr = q("SELECT * FROM territories ORDER BY sort")
    groups = ""
    for t in terr:
        items = [a for a in ar if a["covered"] and a["zone"]["territory_id"] == t["id"]]
        if not items:
            continue
        groups += (f'<div class="tgroup"><h3><i style="background:{E(t["color"] or "#0E5E6F")}"></i>{E(t["name"])}</h3>'
                   f'<ul>' + "".join(f'<li><a href="/areas/{a["slug"]}">{E(a["name"])}</a></li>' for a in items)
                   + "</ul></div>")
    soon = [a for a in ar if not a["covered"]]
    body = f"""<section class="wrap pad"><h1>Areas we cover in {E(B['city'])}</h1>
<p class="lead">{E(B['city'])} is split into hexagon zones of about 2.8 km. Each group of zones has its own collector,
so the person who comes to you knows the area.</p>
<div class="areas-grid"><figure class="hero-map">{hex_map()}</figure><div class="tgroups">{groups}</div></div>
{('<h2 class="mt">Coming soon</h2><p>' + ', '.join(E(a['name']) for a in soon) + '. Leave your number on the <a href="/contact">contact page</a> and we will tell you when we start.</p>') if soon else ''}
</section>"""
    return page(req, f"Home sample collection areas in {B['city']} · {B['name']}",
                f"Sectors and localities of {B['city']} where {B['name']} collects blood samples at home.",
                body, "/areas", [org_ld(req)], "/areas")


@router.get("/areas/{s}", response_class=HTMLResponse)
def area_detail(s: str, req: Request):
    B = C.BRAND
    a = next((x for x in areas() if x["slug"] == s), None)
    if not a:
        return not_found(req)
    fee, free = fees()
    cat = catalog()
    pk = [c for c in cat if c["is_package"]][:3]
    near_labs = sorted(q("SELECT name, sector, accreditation, lat, lng FROM labs WHERE active=1"),
                       key=lambda l: geo.hav(a["lat"], a["lng"], l["lat"], l["lng"]))[:3]
    if a["covered"]:
        z = a["zone"]
        slots = slot_availability(today_ist().isoformat(), z["id"])
        free_now = [x for x in slots if not x["past"] and not x["full"]]
        when = f"today, {free_now[0]['slot']}" if free_now else "tomorrow from " + hhmm(SLOTS[0])
        status = (f'<p class="ok-line">Covered · zone {E(z["id"])} · {E(z["tname"] or "")} territory. '
                  f'Next free slot: <b>{E(when)}</b>.</p><a class="btn" href="/app#/p/book">Book a home visit</a>')
    else:
        status = ('<p class="no-line">We do not collect in this area yet. Leave your number and we will tell you when '
                  'we start.</p><a class="btn ghost" href="/contact">Get notified</a>')
    labs = "".join(f"<li><span>{E(l['name'])} · {E(l['sector'])}</span><b>{geo.hav(a['lat'], a['lng'], l['lat'], l['lng']):.1f} km</b></li>"
                   for l in near_labs)
    pks = "".join(f'<li><a href="/tests/{p["slug"]}">{E(p["name"])}</a><span>{rupee(p["price"])}</span></li>' for p in pk)
    ld = [{"@context": "https://schema.org", "@type": "Service", "serviceType": "Home blood sample collection",
           "provider": org_ld(req), "areaServed": {"@type": "Place", "name": f"{a['name']}, {B['city']}"}}]
    body = f"""<section class="wrap pad"><nav class="crumbs"><a href="/areas">Areas</a> / {E(a['name'])}</nav>
<div class="detail-grid"><div><h1>Blood test at home in {E(a['name'])}, {E(B['city'])}</h1>{status}
<h2>Nearest partner labs</h2><ul class="rate">{labs}</ul>
<h2>Packages people book here</h2><ul class="rate">{pks}</ul>
<p>Home collection is {rupee(fee)}, free when your tests add up to {rupee(free)}. Visits run from
{hhmm(SLOTS[0])} to {hhmm(SLOTS[-1].split('–')[1])}.</p></div>
<figure class="hero-map small">{hex_map(highlight=a['zone']['id'] if a['zone'] else None, labs=True, small=True)}</figure></div></section>"""
    return page(req, f"Blood test at home in {a['name']}, {B['city']} · {B['name']}",
                f"Home blood sample collection in {a['name']}, {B['city']}. Trained collector, sealed sample box, "
                f"report on your phone. Collection {rupee(fee)}.", body, "/areas/" + s, ld, "/areas")


@router.get("/medicines", response_class=HTMLResponse)
def medicines(req: Request):
    B = C.BRAND
    fee, free_above = int(setting("med_delivery_fee")), int(setting("med_free_above"))
    ph = q("SELECT name, sector, drug_licence FROM distributors WHERE retail=1 AND active=1")
    phl = "".join(f"<li><span>{E(p['name'])} · {E(p['sector'])}</span><b>{E(p['drug_licence'] or '')}</b></li>"
                  for p in ph)
    body = f"""<section class="wrap pad narrow"><h1>Order medicines with a prescription</h1>
<p class="lead">A licensed partner pharmacy reads your prescription, tells you the price, and our rider brings the
medicines to your door, usually within two hours.</p>
<ol class="steps vertical">
<li><h3>Upload the prescription</h3><p>Take a photo of it in the app, or write what you need. Choose who it is for and the
delivery address.</p></li>
<li><h3>Get a priced quote</h3><p>The pharmacist checks it and sends each medicine with its price. Nothing is charged yet.</p></li>
<li><h3>Approve and pay</h3><p>Pay online, or choose cash or UPI at the door. Delivery is {rupee(fee)}, free on orders of
{rupee(free_above)} or more.</p></li>
<li><h3>Hand over a one-time code</h3><p>The rider gives you the parcel only after you share the OTP we send you, so it
reaches the right person.</p></li></ol>
<p><a class="btn" href="/app#/p/meds">Upload a prescription</a></p>
<h2>Partner pharmacies</h2><ul class="rate">{phl or '<li>Pharmacies are being added.</li>'}</ul>
<p class="note">Schedule H and H1 medicines are dispensed only against a valid prescription from a registered medical
practitioner. The pharmacy may decline an order or call you to confirm details.</p></section>"""
    return page(req, f"Medicine delivery with prescription in {B['city']} · {B['name']}",
                f"Upload a prescription, get a quote from a licensed pharmacy and get medicines delivered at home in "
                f"{B['city']} with OTP-verified delivery.", body, "/medicines", [org_ld(req)], "/medicines")


def _form(kind_default, kinds, extra=""):
    opts = "".join(f'<option{" selected" if k == kind_default else ""}>{E(k)}</option>' for k in kinds)
    return f"""<form class="eform" onsubmit="return sendEnquiry(event)">
<div class="frow"><label>Your name<input name="name" required autocomplete="name"></label>
<label>Mobile number<input name="phone" required inputmode="numeric" maxlength="10" autocomplete="tel"></label></div>
<div class="frow"><label>Email (optional)<input name="email" type="email" autocomplete="email"></label>
<label>Topic<select name="kind">{opts}</select></label></div>
{extra}<label>Message<textarea name="message" rows="4" required></textarea></label>
<label class="hp" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>
<button class="btn" type="submit">Send</button><p class="form-out" aria-live="polite"></p></form>"""


@router.get("/partners", response_class=HTMLResponse)
def partners(req: Request):
    from .r_support import ENQUIRY_KINDS
    B = C.BRAND
    body = f"""<section class="wrap pad"><h1>Work with {E(B['name'])}</h1>
<p class="lead">One rider network for home collection, lab pickups and medicine delivery across {E(B['city'])}.</p>
<div class="partner-grid">
<div><h2>Laboratories</h2><p>Get home-collection bookings with a verified chain of custody: sealed numbered boxes, tube
counts and a handover code at your counter. Monthly settlements with a clear statement.</p></div>
<div><h2>Pharmacies</h2><p>Receive prescription orders from patients near you, send a quote from your phone and let our
riders deliver with OTP and cash collection. Cold-chain boxes for insulin and vaccines.</p></div>
<div><h2>Clinics and hospitals</h2><p>Scheduled pickups of packed samples to your lab, and delivery of medicines to
patients' homes after discharge.</p></div>
<div><h2>Companies</h2><p>Health check camps at the office or at employees' homes, with one invoice and a
summary report for HR.</p></div>
<div id="rider"><h2>Riders and phlebotomists</h2><p>Steady work in your own area, paid per km and per job every week.
Apply with your licence and documents; we verify and train you.</p><p><a class="btn ghost" href="/app#/join">Apply as a rider</a></p></div>
</div>
<h2 class="mt">Tell us about you</h2>{_form("Lab partner", ENQUIRY_KINDS, '<div class="frow"><label>Organisation<input name="org"></label><label>Area<input name="area"></label></div>')}
</section>"""
    return page(req, f"Partner with {B['name']} · labs, pharmacies, clinics, riders",
                f"Labs, pharmacies, clinics, companies and riders in {B['city']}: partner with {B['name']}.",
                body, "/partners", [org_ld(req)], "/partners")


@router.get("/contact", response_class=HTMLResponse)
def contact(req: Request):
    from .r_support import ENQUIRY_KINDS
    B = C.BRAND
    tel = re.sub(r"[^0-9+]", "", B["support_phone"])
    body = f"""<section class="wrap pad two"><div><h1>Contact us</h1>
<p class="lead">For a booking already made, the fastest help is in the app under Help. For anything else, call or
write to us.</p>
<ul class="contact"><li>Phone<a href="tel:{E(tel)}">{E(B['support_phone'])}</a></li>
<li>Email<a href="mailto:{E(B['support_email'])}">{E(B['support_email'])}</a></li>
<li>Hours<span>7 am to 9 pm, every day</span></li><li>Office<span>{E(B['company'])}, {E(B['city'])}, Haryana</span></li></ul></div>
<div><h2>Send a message</h2>{_form("General", ENQUIRY_KINDS)}</div></section>"""
    return page(req, f"Contact {B['name']} · {B['city']}", f"Call or write to {B['name']} in {B['city']}.", body,
                "/contact", [org_ld(req)], "/contact")


@router.get("/about", response_class=HTMLResponse)
def about(req: Request):
    B = C.BRAND
    nz = q("SELECT COUNT(*) AS n FROM zones WHERE active=1", one=True)["n"]
    nt = q("SELECT COUNT(*) AS n FROM territories WHERE active=1", one=True)["n"]
    body = f"""<section class="wrap pad narrow"><h1>About {E(B['name'])}</h1>
<p class="lead">{E(B['name'])} connects homes, labs and pharmacies in {E(B['city'])} with one trained field team.</p>
<p>Most problems with home sample collection happen between the door and the lab: a late collector, a sample left in a
hot bag, a box nobody can trace. We built the service around that journey. Every visit is assigned to the collector who
owns that part of the city, every box is sealed and numbered, and the lab confirms what it received before the
collector leaves.</p>
<p>Today we cover {nz} zones grouped into {nt} territories, each with its own collector. As bookings grow we split
territories and add riders, so travel times stay short.</p>
<h2>What we promise</h2><ul class="plain">
<li>A trained collector with a single-use kit at every visit.</li>
<li>Your sample at the lab within the time the test needs.</li>
<li>Your reports and health details shared only with you and the lab.</li>
<li>Clear prices before you book, and refunds without arguments.</li></ul>
<p>{E(B['name'])} is operated by {E(B['company'])}. Tests are performed and reported by independent accredited partner
laboratories.</p></section>"""
    return page(req, f"About {B['name']}", f"Who we are and how {B['name']} runs home sample collection in {B['city']}.",
                body, "/about", [org_ld(req)])


def _policy(req, path, title, desc, sections):
    B = C.BRAND
    body = "".join(f"<h2>{E(h)}</h2>" + "".join(f"<p>{p}</p>" for p in ps) for h, ps in sections)
    return page(req, f"{title} · {B['name']}", desc, f"""<section class="wrap pad narrow policy"><h1>{E(title)}</h1>
<p class="muted">Last updated {today_ist().strftime('%d %B %Y')}. Applies to the {E(B['name'])} website and apps operated by
{E(B['company'])}.</p>{body}<p class="note">This page is a starting template and should be reviewed by your legal adviser
before launch.</p></section>""", path)


@router.get("/privacy", response_class=HTMLResponse)
def privacy(req: Request):
    B = C.BRAND
    e = E(B["support_email"])
    return _policy(req, "/privacy", "Privacy policy", f"How {B['name']} collects, uses and protects personal data.", [
        ("What we collect", [
            "Account details: name, mobile number, email address. Details of family members you add: name, relation, "
            "age and gender.",
            "Booking details: tests, addresses and map location, time slots, payments, prescriptions you upload, and "
            "the reports the lab issues.",
            "For riders: identity and vehicle documents, and location while on duty so jobs can be assigned and "
            "tracked."]),
        ("How we use it", [
            "To book and carry out visits and deliveries, send updates by app, email and SMS, process payments and "
            "refunds, and answer support requests.",
            "Labs and pharmacies receive only what they need to test a sample or fill an order. Riders see the "
            "address and a masked phone line for the job they are doing.",
            "We do not sell personal data and do not use health information for advertising."]),
        ("Health information", [
            "Reports and prescriptions are stored privately and opened through signed links. Lab results are kept for "
            "the period required by Indian law and medical-record rules, even if you close your account, but without "
            "your name and contact details once the account is deleted."]),
        ("Your choices and rights", [
            f"You can update your name and email in the app, turn off email updates, and delete your account from the "
            f"app (Account → Delete account) or by writing to <a href=\"mailto:{e}\">{e}</a>. See "
            f"<a href=\"/delete-account\">Delete your account</a>.",
            "Under the Digital Personal Data Protection Act, 2023 you may ask for a summary of your data, correction "
            "or erasure, and nominate another person to act for you."]),
        ("Security", [
            "Logins use one-time codes; sessions expire; files are encrypted in transit and access is logged. No "
            "system is perfectly secure, and we will tell affected users and the authorities about a breach as the "
            "law requires."]),
        ("Grievance officer", [f"Write to <a href=\"mailto:{e}\">{e}</a> or call {E(B['support_phone'])}. We reply "
                               f"within 7 days."]),
    ])


@router.get("/terms", response_class=HTMLResponse)
def terms(req: Request):
    B = C.BRAND
    return _policy(req, "/terms", "Terms of use", f"Terms for using {B['name']}.", [
        ("The service", [
            f"{E(B['name'])} arranges home sample collection, transport of samples to partner laboratories, and "
            f"delivery of medicines from partner pharmacies. Tests are performed and reported by the laboratory, and "
            f"medicines are sold by the pharmacy; each is responsible for its own work."]),
        ("Bookings", [
            "Give a correct address, contact number and patient details. Follow the fasting and preparation advice. "
            "If the patient is not available at the booked time, the visit may be cancelled or rescheduled.",
            "Collectors may refuse a collection if it is unsafe or the patient's identity cannot be confirmed."]),
        ("Medical advice", [
            "We do not give medical advice. Discuss your reports with a registered medical practitioner. In an "
            "emergency call 112 or go to the nearest hospital."]),
        ("Prices and payment", [
            "Prices shown at booking include taxes where applicable. Home collection and delivery fees are shown "
            "before you pay. See <a href=\"/refund-policy\">cancellation and refunds</a>."]),
        ("Accounts", [
            "Keep your login codes private. We may suspend accounts used for fraud, abuse of staff or false bookings."]),
        ("Liability and disputes", [
            f"Our liability for a booking is limited to the amount paid for it. These terms are governed by Indian law "
            f"and courts in {E(B['city'])}, Haryana have jurisdiction."]),
    ])


@router.get("/refund-policy", response_class=HTMLResponse)
def refunds(req: Request):
    B = C.BRAND
    return _policy(req, "/refund-policy", "Cancellation and refunds", f"How cancellations and refunds work at {B['name']}.", [
        ("Home sample collection", [
            "Cancel or reschedule free of charge until the collector starts the trip to you, from the booking screen "
            "in the app.",
            "After the collector has started, the collection fee may be kept; the test amount is refunded.",
            "If the lab cannot test a sample (for example it clotted or the quantity was too low), we collect again "
            "free of charge. If you do not want a re-collection, the full amount is refunded."]),
        ("Medicine orders", [
            "You can cancel before you approve the pharmacy's quote at no cost. After the rider has picked up the "
            "order, unopened medicines can be returned only if they were wrong or damaged; tell the rider at the door "
            "or contact support within 24 hours."]),
        ("How refunds are paid", [
            "Online payments are refunded to the same card, UPI or bank account within 5–7 working days of approval. "
            "Cash payments are refunded by UPI or bank transfer."]),
    ])


@router.get("/delete-account", response_class=HTMLResponse)
def delete_account(req: Request):
    B = C.BRAND
    e = E(B["support_email"])
    body = f"""<section class="wrap pad narrow policy"><h1>Delete your {E(B['name'])} account</h1>
<p class="lead">You can delete your account and personal details at any time.</p>
<h2>From the app</h2><ol class="plain-num"><li>Open the {E(B['name'])} app or <a href="/app">log in on the web</a>.</li>
<li>Tap <b>Account</b> at the top right.</li><li>Tap <b>Delete account</b>, type DELETE and confirm.</li></ol>
<h2>By email</h2><p>Write to <a href="mailto:{e}?subject=Delete%20my%20account">{e}</a> from the email linked to your
account, or include your registered mobile number. We confirm within 7 days.</p>
<h2>What is deleted and what is kept</h2><p>Your name, mobile number, email, family members, addresses, notifications and
login sessions are deleted. Upcoming bookings are cancelled and refunded. Lab results and invoices are kept without your
name or contact details for the period required by law (usually up to 3 years for medical records and 8 years for tax
records), then deleted.</p><p>Riders and partners can close their accounts by raising a support ticket in their app.</p></section>"""
    return page(req, f"Delete your account · {B['name']}", f"How to delete your {B['name']} account and data.", body,
                "/delete-account")


@router.get("/robots.txt", response_class=PlainTextResponse)
def robots(req: Request):
    if C.DEMO_MODE:
        return "User-agent: *\nDisallow: /\n"
    return (f"User-agent: *\nAllow: /\nDisallow: /app\nDisallow: /api/\nDisallow: /files/\nDisallow: /report/\n"
            f"Disallow: /receipt/\nDisallow: /t/\nSitemap: {base_url(req)}/sitemap.xml\n")


@router.get("/sitemap.xml")
def sitemap(req: Request):
    b = base_url(req)
    paths = ["/", "/tests", "/areas", "/medicines", "/partners", "/about", "/contact", "/privacy", "/terms",
             "/refund-policy", "/delete-account"]
    paths += ["/tests/" + c["slug"] for c in catalog()]
    paths += ["/areas/" + a["slug"] for a in areas() if a["covered"]]
    d = today_ist().isoformat()
    urls = "".join(f"<url><loc>{E(b + p)}</loc><lastmod>{d}</lastmod></url>" for p in paths)
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    f'{urls}</urlset>', media_type="application/xml")


@router.get("/app")
def web_app():
    return FileResponse(C.BASE / "static" / "index.html", headers={"Cache-Control": "no-cache"})


@router.get("/sw.js")
def service_worker():
    return FileResponse(C.BASE / "static" / "sw.js", media_type="application/javascript",
                        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/app"})


@router.get("/.well-known/assetlinks.json")
def assetlinks():
    """Android App Links: set ANDROID_SHA256 to the release signing certificate fingerprint."""
    sha = C.env("ANDROID_SHA256")
    if not sha:
        return []
    return [{"relation": ["delegate_permission/common.handle_all_urls"],
             "target": {"namespace": "android_app", "package_name": pkg, "sha256_cert_fingerprints": [sha]}}
            for pkg in ("com.pytechdigital.swansetu.patient", "com.pytechdigital.swansetu.rider")]
