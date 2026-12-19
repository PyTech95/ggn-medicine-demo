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
LEAFLET_CSS = '<link rel="stylesheet" href="/static/vendor/leaflet/leaflet.css">'
LEAFLET_JS = '<script src="/static/vendor/leaflet/leaflet.js" defer></script>'
LOGO = ('<img class="logo-full" src="/static/brand/logo-full.svg?v=1" width="92" height="54" alt="Swan Setu logo">')
NAV = [("/tests", "Tests & packages"), ("/medicines", "Medicines"), ("/areas", "Areas"), ("/partners", "Partners"),
       ("/contact", "Contact")]


def page(req, title, desc, body, path="/", jsonld=None, active="", noindex=False, leaflet=False):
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
<link rel="stylesheet" href="/static/site.css?v=5">{lds}{LEAFLET_CSS if leaflet else ''}
<script>if(location.hash.indexOf('#/')===0)location.replace('/app'+location.search+location.hash);</script>
</head><body>{demo}
<header class="top"><div class="wrap row">
<a class="brand" href="/" aria-label="{E(B['name'])} home">{LOGO}<span class="vh">{E(B['name'])}</span></a>
<nav class="nav" id="nav">{nav}<a class="nav-login" href="/app#/login">Log in</a></nav>
<div class="top-cta"><a class="login" href="/app#/login">Log in</a><a class="btn ghost su-btn" href="/signup">Sign up</a><a class="btn book-btn" href="/app#/p/book">Book a test</a>
<button class="menu" aria-label="Menu" aria-expanded="false" onclick="toggleNav(this)">Menu</button></div>
</div></header>
<main id="main">{body}</main>
<footer class="foot"><div class="wrap fgrid">
<div><a class="brand" href="/" aria-label="{E(B['name'])} home">{LOGO}<span class="vh">{E(B['name'])}</span></a>
<p>{E(B['company'])}<br>Home sample collection and medicine delivery in {E(B['city'])}.</p>
<p>Call <a href="tel:{E(re.sub(r'[^0-9+]', '', B['support_phone']))}">{E(B['support_phone'])}</a><br>
<a href="mailto:{E(B['support_email'])}">{E(B['support_email'])}</a><br>7 am to 9 pm, every day</p></div>
<div><h4>Book</h4><a href="/tests">Rate list</a><a href="/tests#packages">Health packages</a><a href="/medicines">Order medicines</a>
<a href="/areas">Areas we cover</a><a href="/app">Track a booking</a></div>
<div><h4>Company</h4><a href="/about">About us</a><a href="/signup">Sign up</a><a href="/partners">Partner with us</a><a href="/partners#rider">Become a rider</a>
<a href="/contact">Contact</a></div>
<div><h4>Policies</h4><a href="/privacy">Privacy policy</a><a href="/terms">Terms of use</a><a href="/refund-policy">Cancellation and refunds</a>
<a href="/delete-account">Delete your account</a></div>
</div><div class="wrap fine">© {year} {E(B['company'])}. Tests are done by independent partner laboratories; reports are
issued by the lab. {E(B['name'])} does not give medical advice.</div></footer>
{LEAFLET_JS if leaflet else ''}<script src="/static/site.js?v=5" defer></script></body></html>""")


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
    from .v6 import REVIEW_KINDS, public_cities, public_reviews, video_embed
    B = C.BRAND
    fee, free = fees()
    cat = catalog()
    pk = [c for c in cat if c["is_package"]][:4]
    ar = areas()
    covered = [a for a in ar if a["covered"]]
    nz = q("SELECT COUNT(*) AS n FROM zones WHERE active=1", one=True)["n"]
    labs = q("SELECT name, sector, lat, lng, accreditation FROM labs WHERE active=1")
    shops = q("SELECT COUNT(*) AS n FROM distributors WHERE active=1 AND retail=1", one=True)["n"]
    first_slot = hhmm(SLOTS[0])
    reply = int(setting("med_reply_min") or 20)
    city = E(B["city"])
    opts = "".join(f'<option value="{a["lat"]},{a["lng"]}">{E(a["name"])}</option>' for a in ar)

    # ---- slider: what the company does, in four slides
    def slide(i, cls, head, text, ctas, visual, label):
        tag = "h1" if i == 0 else "h2"
        btns = "".join(f'<a class="btn{" " + k if k else ""}" href="{h}">{E(t)}</a>' for t, h, k in ctas)
        return (f'<article class="slide {cls}" role="group" aria-roledescription="slide" aria-label="{i + 1} of 4: '
                f'{E(label)}"{"" if i == 0 else " hidden"}><div class="wrap slide-grid"><div class="slide-copy">'
                f'<{tag}>{head}</{tag}><p>{text}</p><div class="row gap">{btns}</div></div>{visual}</div></article>')

    def phone(src, alt):
        return (f'<figure class="phone" aria-hidden="false"><img src="/static/site/{src}?v=1" alt="{E(alt)}" '
                f'width="390" height="844" loading="{"eager" if src.startswith("slide-1") else "lazy"}"></figure>')

    cities = public_cities()
    route = "".join(f'<li class="{"live" if c["status"] == "live" else ""}"><b>{E(c["name"])}</b>'
                    f'<span>{"Now live" if c["status"] == "live" else ("Since " + E(c["since"]) if c["since"] else "Served")}'
                    f'</span></li>' for c in cities)
    slides = "".join([
        slide(0, "s-navy", f"Lab tests at home, now in {city}",
              f"A trained collector comes to your door from {first_slot}. Your sample travels sealed and tracked to a "
              f"partner lab, and the report reaches your phone.",
              [("Book a test", "/app#/p/book", "light"), ("Sign up free", "/signup", "outline")],
              phone("slide-1.jpg", "The Swan Setu patient app home screen with Tests and Medicines"), "Lab tests at home"),
        slide(1, "s-teal", "Medicines from a shop near you",
              f"Upload the prescription and pick an open shop nearby. The shop sends its price within {reply} minutes; "
              f"approve it and a rider brings the medicines, with a one-time code at your door.",
              [("Order medicines", "/app#/p/meds", "light"), ("How it works", "/medicines", "outline")],
              phone("slide-2.jpg", "Choosing a nearby medical shop in the app"), "Medicines"),
        slide(2, "s-green", "One network for labs, clinics, shops and distributors",
              "Clinic samples reach the lab on fixed two-hour rounds, medical shops buy in bulk from distributors, and "
              "the same riders deliver for all of them.",
              [("Sign up your business", "/signup", "light"), ("Partner with us", "/partners", "outline")],
              phone("slide-3.jpg", "A clinic sending samples to a lab in the app"), "Partners"),
        slide(3, "s-paper", f"Trusted in South India. Now in {city}.",
              "We have run home collection and medicine delivery in Chennai, Bengaluru and Kochi. "
              f"{city} is our newest city.",
              [("See our cities", "#cities", ""), ("Check your area", "#gurugram", "ghost")],
              f'<ol class="city-route" aria-label="Our cities">{route}</ol>', "Our cities"),
    ])
    dots = "".join(f'<button type="button" class="dot" aria-label="Show slide {i + 1}"'
                   f'{" aria-current=true" if i == 0 else ""} data-go="{i}"></button>' for i in range(4))
    slider = f"""<section class="slider" aria-roledescription="carousel" aria-label="What {E(B['name'])} does">
<div class="slides">{slides}</div>
<div class="slider-ctl"><div class="wrap row gap"><button type="button" class="sbtn" data-step="-1" aria-label="Previous slide">‹</button>
<div class="dots">{dots}</div><button type="button" class="sbtn" data-step="1" aria-label="Next slide">›</button>
<button type="button" class="sbtn pause" aria-label="Pause the slides" aria-pressed="false">Pause</button></div></div></section>"""

    # ---- about and services
    svc = [
        ("Home sample collection", f"Trained collectors from {first_slot}, sealed numbered boxes, live tracking and "
         "reports explained in plain words.", "/tests"),
        ("Medicines from nearby shops", f"One shop quotes within {reply} minutes; if it cannot, we send your order to the "
         "next open shop or you choose another.", "/medicines"),
        ("Family health in one place", "Reports, trends, home BP and sugar readings, re-test reminders and a free "
         "doctor call about the report.", "/app#/p/health"),
        ("Clinic and hospital pickups", "Packed samples go from clinics to the lab on fixed rounds every two hours, "
         "with a code at each handover.", "/partners"),
        ("Bulk medicine supply", "Medical shops compare distributors' rates and order in bulk; our riders deliver "
         "and collect cash.", "/partners"),
        ("One rider network", "Riders work in their own area for patients, clinics, shops and distributors, and are "
         "paid every week.", "/partners#rider"),
    ]
    svc_html = "".join(f'<a class="svc" href="{h}"><h3>{E(t)}</h3><p>{E(d)}</p></a>' for t, d, h in svc)
    roles = [
        ("patient", "Patients", ["Book lab tests at home for the family", "Order medicines from an open shop nearby",
                                 "Reports, trends and reminders", "₹500 welcome credit in the wallet"]),
        ("shop", "Medical shops", ["Prescription orders from your own area", "Send a price from the phone, with chat",
                                   "Riders deliver and collect cash", "Buy stock in bulk from distributors"]),
        ("diag", "Labs and clinics", ["Home-collection bookings with sealed boxes", "Add your clinics and their pickups",
                                      "Samples on two-hour drop rounds", "Reports and bills sent to patients"]),
        ("distributor", "Distributors", ["Orders from clinics, hospitals and shops", "Your rates and stock in one place",
                                         "Delivery by our riders", "Cash and statements tracked"]),
        ("rider", "Riders", ["Jobs in your own area", "Next pickup and lab drop time on screen",
                             "Handover with a code", "Paid every week"]),
    ]
    as_ = {"patient": "a patient", "shop": "a medical shop", "diag": "a lab or clinic", "distributor": "a distributor",
           "rider": "a rider"}
    roles_html = "".join(f'<div class="role"><h3>{E(t)}</h3><ul>{"".join(f"<li>{E(i)}</li>" for i in items)}</ul>'
                         f'<a href="/app#/signup/{k}">Sign up as {as_[k]}</a></div>' for k, t, items in roles)

    # ---- cities
    fmt = lambda n: f"{n:,}" if n < 100000 else f"{n / 100000:.1f} lakh"
    any_sample = any(c["tag_sample"] for c in cities)
    served = [c for c in cities if c["figures"]]
    tot = {k: sum(c[k] for c in served) for k in ("customers", "samples", "deliveries", "partners")}

    def city_card(c):
        live = c["status"] == "live"
        figs = ""
        if c["figures"]:
            figs = "<dl>" + "".join(f"<div><dt>{lbl}</dt><dd>{fmt(c[k])}</dd></div>" for k, lbl in (
                ("customers", "Customers"), ("samples", "Samples collected"), ("deliveries", "Medicine deliveries"),
                ("partners", "Partner labs and shops")) if c[k]) + "</dl>"
        elif live:
            figs = (f'<p class="live-line">Now live: {len(covered)} localities, {len(labs)} partner labs and {shops} '
                    f'medical shops. <a href="#gurugram">Check your area</a></p>')
        sub = E(c["state"]) + (f" · since {E(c['since'])}" if c["since"] and not live else "")
        note = f'<p class="city-note">{E(c["note"])}</p>' if c["note"] else ""
        pill = '<span class="pill-live">Now live</span>' if live else ""
        tag = '<span class="sample-tag">Sample</span>' if c["tag_sample"] else ""
        return (f'<article class="city{" live" if live else ""}"><h3>{E(c["name"])}{pill}{tag}</h3>'
                f'<p class="city-sub">{sub}</p>{figs}{note}</article>')

    city_pts = json.dumps([{"name": c["name"], "lat": c["lat"], "lng": c["lng"], "live": c["status"] == "live"}
                           for c in cities])
    totals = ""
    if served:
        totals = '<ul class="totals">' + "".join(f"<li><b>{fmt(tot[k])}</b><span>{lbl}</span></li>" for k, lbl in (
            ("customers", "customers served"), ("samples", "samples collected"), ("deliveries", "medicine deliveries"),
            ("partners", "partner labs and shops")) if tot[k]) + "</ul>"
    cities_html = "".join(city_card(c) for c in cities)

    # ---- Gurugram map: zones over the real map
    zones = q("SELECT z.*, t.color FROM zones z LEFT JOIN territories t ON t.id=z.territory_id WHERE z.active=1")
    zone_js = json.dumps([{"id": z["id"], "c": geo.hex_corners(z["q"], z["r"]), "color": z["color"] or "#0E5E6F",
                           "name": z["name"]} for z in zones])
    lab_js = json.dumps([{"name": l["name"], "lat": l["lat"], "lng": l["lng"]} for l in labs])

    # ---- reviews and videos
    reviews = public_reviews()
    kinds_present = [k for k in REVIEW_KINDS if any(r["kind"] == k for r in reviews)]
    stars = lambda n: f'<span class="stars" aria-label="{n} out of 5">{"★" * n}{"☆" * (5 - n)}</span>'
    rev_html = "".join(
        f'<figure class="rev" data-kind="{E(r["kind"])}">{stars(r["stars"])}<blockquote>{E(r["quote"])}</blockquote>'
        f'<figcaption><b>{E(r["name"])}</b><span>{E(REVIEW_KINDS.get(r["kind"], ""))}{" · " + E(r["place"]) if r["place"] else ""}'
        f'</span>{"<span class=sample-tag>Sample</span>" if r["tag_sample"] else ""}</figcaption></figure>'
        for r in reviews if r["quote"])
    plural = {"patient": "Patients", "shop": "Medical shops", "lab": "Labs and clinics", "rider": "Riders"}
    rev_tabs = ('<div class="chips rev-tabs" role="group" aria-label="Show reviews from">'
                '<button type="button" class="chip on" data-kind="">Everyone</button>'
                + "".join(f'<button type="button" class="chip" data-kind="{k}">{plural[k]}</button>' for k in kinds_present)
                + "</div>") if len(kinds_present) > 1 else ""
    vids = []
    for r in reviews:
        v = video_embed(r["video_url"])
        if not v:
            continue
        media = (f'<iframe src="{E(v[1])}" title="{E(r["name"])}" loading="lazy" allow="encrypted-media; '
                 f'picture-in-picture" allowfullscreen></iframe>' if v[0] == "youtube"
                 else f'<video src="{E(v[1])}" controls preload="metadata"></video>')
        vids.append(f'<figure class="vid"><div class="vid-frame">{media}</div><figcaption><b>{E(r["name"])}</b> · '
                    f'{E(REVIEW_KINDS.get(r["kind"], ""))}{" · " + E(r["place"]) if r["place"] else ""}</figcaption></figure>')
    vid_html = (f'<h3 class="mt">Videos</h3><div class="vids">{"".join(vids)}</div>') if vids else ""
    any_rev_sample = any(r["tag_sample"] for r in reviews)

    pk_html = "".join(f"""<a class="pk" href="/tests/{p['slug']}"><h3>{E(p['name'])}</h3>
<p class="inc">{E(p['includes'])}</p><div class="pk-foot"><span class="price">{rupee(p['price'])}</span>
{f"<s>{rupee(p['mrp'])}</s>" if p['mrp'] > p['price'] else ''}<span class="meta">{len(p['includes'].split(','))} tests
{' · fasting' if p['fasting'] else ''}</span></div></a>""" for p in pk)
    faq = [
        ("How early can the collector come?", f"Visits start at {first_slot} every day. Tests that need fasting are "
         f"best booked in the first morning slots."),
        ("What does home collection cost?", f"A collection fee of {rupee(fee)} is added to the test price. It is free "
         f"when your tests add up to {rupee(free)} or more. Pay online and get {rupee(int(setting('pay_now_off')))} off."),
        ("How do medicine orders work?", f"Upload the prescription and choose one open shop near you. It replies with a "
         f"price within {reply} minutes. If it cannot supply, choose Auto and we send it to the next nearest open shop, "
         f"or pick another shop yourself."),
        ("Who collects the sample?", "A trained phlebotomist from our own team, with a sealed single-use kit. The "
         "sample goes into a numbered, sealed box that is scanned again at the lab."),
        ("I run a lab, clinic or medical shop. How do I join?", "Tap Sign up and choose your business. Our team checks "
         "the details, makes your login ID and password and starts a free trial."),
        ("Which areas do you cover?", f"{len(covered)} localities across {nz} zones of {B['city']}. Check your "
         f"sector in the map section of this page."),
    ]
    faq_html = "".join(f"<details><summary>{E(qn)}</summary><p>{E(a)}</p></details>" for qn, a in faq)
    ld = [org_ld(req), {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": qn, "acceptedAnswer": {"@type": "Answer", "text": a}} for qn, a in faq]}]
    phone_link = E(re.sub(r'[^0-9+]', '', B['support_phone']))
    body = f"""{slider}

<section class="wrap pad about" id="about"><div class="about-grid">
<div><h2>About {E(B['name'])}</h2>
<p class="lead">Setu means bridge. We connect homes with labs and medical shops, and labs, clinics, shops and distributors
with each other, through one team of trained riders and one app.</p></div>
<div><p>We began with home sample collection and medicine delivery in Chennai, Bengaluru and Kochi. The same system now runs
in {city}: collectors assigned by area, samples in sealed boxes with a code at every handover, and medicines from shops near
you with a one-time code at the door.</p><p><a href="/about">More about us</a></p></div></div>
<div class="svc-grid">{svc_html}</div></section>

<section class="band"><div class="wrap pad"><div class="sec-head"><h2>One app for everyone</h2><a href="/signup">Sign up</a></div>
<p class="lead">Patients, medical shops, labs, clinics, distributors and riders each get their own screens after logging in.</p>
<div class="roles">{roles_html}</div></div></section>

<section class="wrap pad" id="cities"><div class="sec-head"><h2>Already serving South India</h2>
{'<span class="sample-note">Figures marked Sample are placeholders until we publish our own numbers.</span>' if any_sample else ''}</div>
{totals}
<div class="cities-grid"><div class="map-box"><div id="india-map" class="lmap" data-cities='{E(city_pts)}' role="img"
aria-label="Map of India with the cities we serve"></div></div>
<div class="city-list">{cities_html}</div></div></section>

<section class="band" id="gurugram"><div class="wrap pad"><div class="gg-grid">
<div><h2>Now in {city}</h2>
<p class="lead">{len(covered)} localities across {nz} zones, {len(labs)} partner labs and {shops} medical shops. Collectors
start at {first_slot}.</p>
<form class="check" id="check" onsubmit="return checkArea(event)">
<label for="area">Check your area</label>
<div class="check-row"><select id="area" required><option value="">Choose your sector or locality</option>{opts}</select>
<button class="btn" type="submit">Check</button></div>
<button class="linkish" type="button" onclick="useLocation()">Use my current location</button>
<div id="check-out" class="check-out" aria-live="polite"></div>
</form>
<ul class="facts"><li><b>{rupee(fee)}</b> collection fee, free above {rupee(free)}</li><li><b>{reply} min</b> for a shop's price</li></ul>
</div>
<figure class="gg-map"><div id="gg-map" class="lmap tall" data-zones='{E(zone_js)}' data-labs='{E(lab_js)}' role="img"
aria-label="Map of {city} with the zones we cover"></div><figcaption>Each hexagon is a 2.8 km zone with its own collector;
white dots are partner labs.</figcaption></figure></div></div></section>

<section class="wrap pad steps-sec"><h2>How a home visit works</h2>
<ol class="steps">
<li><h3>Book in a minute</h3><p>Pick tests, then a lab by distance, rating and price, the person, your address and a time.</p></li>
<li><h3>Collector arrives</h3><p>You get their name before the visit and can follow them live. Share your 4-digit code at the door.</p></li>
<li><h3>Sealed and scanned</h3><p>Tubes go into a numbered box. The lab scans it and confirms the tube count with a one-time code.</p></li>
<li><h3>Report on your phone</h3><p>Usually the same day, by app, email and WhatsApp, with every value explained against the lab’s range.</p></li>
</ol></section>

<section class="band"><div class="wrap pad"><div class="sec-head"><h2>Health packages</h2><a href="/tests#packages">All packages and tests</a></div>
<div class="pk-grid">{pk_html}</div></div></section>

<section class="wrap pad" id="reviews"><div class="sec-head"><h2>What people say</h2>
{'<span class="sample-note">Reviews marked Sample show the layout until real reviews are added.</span>' if any_rev_sample else ''}</div>
{rev_tabs}<div class="revs">{rev_html}</div>{vid_html}</section>

<section class="band"><div class="wrap pad faq"><h2>Questions people ask</h2>{faq_html}</div></section>

<section class="cta-band"><div class="wrap row-split"><div><h2>Join {E(B['name'])}</h2>
<p>Patients sign up with a mobile number. Labs, clinics, shops, distributors and riders sign up and we call you back.</p></div>
<div class="row gap"><a class="btn light" href="/signup">Sign up</a><a class="btn outline" href="tel:{phone_link}">Call {E(B['support_phone'])}</a></div></div></section>"""
    return page(req, f"Lab tests at home and medicines in {B['city']} · {B['name']}",
                f"{B['name']}: blood tests at home and medicines from nearby shops in {B['city']}, after Chennai, "
                f"Bengaluru and Kochi. Collectors from {first_slot}, sealed sample boxes, reports on your phone.",
                body, "/", ld, leaflet=True)


@router.get("/signup", response_class=HTMLResponse)
def signup(req: Request):
    B = C.BRAND
    opts = [
        ("patient", "Patient", "Book lab tests at home and order medicines for you and your family. Takes a minute with "
         "your mobile number."),
        ("diag", "Diagnostic lab or clinic", "Get home-collection bookings, add your clinics and send samples to the lab "
         "on fixed rounds."),
        ("shop", "Medical shop", "Receive prescription orders from your area, send prices from the phone and buy stock "
         "in bulk."),
        ("distributor", "Distributor", "Supply clinics, hospitals and medical shops, with delivery by our riders."),
        ("rider", "Rider or sample collector", "Work in your own area for patients, clinics and shops. Paid every week."),
    ]
    cards = "".join(f'<a class="su" href="/app#/signup/{k}"><h2>{E(t)}</h2><p>{E(d)}</p><span class="su-go">Sign up as '
                    f'{E(t.split(" or ")[0].lower())}</span></a>' for k, t, d in opts)
    body = f"""<section class="wrap pad narrow-wide"><h1>Sign up</h1>
<p class="lead">Choose who you are signing up as. Patients start straight away; for businesses and riders our team checks
the details and sends the login ID and password.</p>
<div class="su-grid">{cards}</div>
<p class="mt">Already have an account? <a href="/app#/login">Log in</a></p></section>"""
    return page(req, f"Sign up · {B['name']}", f"Sign up to {B['name']} as a patient, lab, clinic, medical shop, "
                f"distributor or rider in {B['city']}.", body, "/signup", [org_ld(req)])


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
<p>We started with home sample collection and medicine delivery in Chennai, Bengaluru and Kochi. {E(B['city'])} is our
newest city: today we cover {nz} zones here, grouped into {nt} territories, each with its own collector. As bookings grow
we split territories and add riders, so travel times stay short.</p>
<p>The same riders also carry packed samples from clinics to labs on fixed rounds, and medicines from shops to patients
and from distributors to shops, so labs, clinics, medical shops and distributors work on one network.</p>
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
    paths = ["/", "/tests", "/areas", "/medicines", "/partners", "/signup", "/about", "/contact", "/privacy", "/terms",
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


@router.get("/admin")
def staff_door():
    """Staff log in here with ID and password; the same web app opens the Admin pages."""
    return FileResponse(C.BASE / "static" / "index.html",
                        headers={"Cache-Control": "no-cache", "X-Robots-Tag": "noindex, nofollow"})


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
