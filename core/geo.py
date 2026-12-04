"""Distances, the Gurugram hexagon grid, territories and coverage plans.

Zones are fixed hexagon cells, 2.8 km across (flat side to flat side), so every address is within about 1.6 km of
its zone centre. A territory is a group of neighbouring zones served by one rider. Phase 1 runs 5 territories
(5 riders for all of core Gurugram); as riders are added, territories split until every zone has its own rider.
"""
import math

LAT0, LNG0 = 28.4446, 77.0653          # grid origin = centre of zone Z16 (Sector 45)
WIDTH_KM = 2.8
S = WIDTH_KM / math.sqrt(3)            # centre-to-corner, about 1.62 km
KLAT = 110.574
KLNG = 111.320 * math.cos(math.radians(LAT0))
DIRS = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]


def hav(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def hex_center(q, r):
    x = S * math.sqrt(3) * (q + r / 2)
    y = -S * 1.5 * r
    return LAT0 + y / KLAT, LNG0 + x / KLNG


def hex_corners(q, r):
    la, ln = hex_center(q, r)
    out = []
    for i in range(6):
        ang = math.radians(60 * i - 30)
        out.append([round(la + S * math.sin(ang) / KLAT, 6), round(ln + S * math.cos(ang) / KLNG, 6)])
    return out


def point_to_hex(lat, lng):
    x = (lng - LNG0) * KLNG
    y = -(lat - LAT0) * KLAT
    qf = (math.sqrt(3) / 3 * x - y / 3) / S
    rf = (2 / 3 * y) / S
    sf = -qf - rf
    q, r, s = round(qf), round(rf), round(sf)
    dq, dr, ds = abs(q - qf), abs(r - rf), abs(s - sf)
    if dq > dr and dq > ds:
        q = -r - s
    elif dr > ds:
        r = -q - s
    return int(q), int(r)


def hex_dist(a, b):
    (q1, r1), (q2, r2) = a, b
    return (abs(q1 - q2) + abs(r1 - r2) + abs((q1 + r1) - (q2 + r2))) // 2


def neighbours(q, r):
    return [(q + dq, r + dr) for dq, dr in DIRS]


# 27 zones over core Gurugram (about 180 km²). Names are the main locality in each cell; boundaries are indicative.
ZONE_DEFS = [
    ("Z01", 0, -3, "Palam Vihar"), ("Z02", 1, -3, "Sector 23"), ("Z03", 2, -3, "Udyog Vihar"),
    ("Z04", -1, -2, "Sector 4"), ("Z05", 0, -2, "Sector 17"), ("Z06", 1, -2, "Sector 18"),
    ("Z07", 2, -2, "DLF Phase 2 · Cyber City"), ("Z08", 3, -2, "Nathupur"), ("Z09", -2, -1, "Basai"),
    ("Z10", -1, -1, "Old Gurugram"), ("Z11", 0, -1, "Sector 14"), ("Z12", 1, -1, "DLF Phase 4"),
    ("Z13", 2, -1, "DLF Phase 1"), ("Z14", -2, 0, "Sector 9"), ("Z15", -1, 0, "Sector 38"),
    ("Z16", 0, 0, "Sector 45"), ("Z17", 1, 0, "Golf Course Road"), ("Z18", 2, 0, "Wazirabad"),
    ("Z19", -2, 1, "Hero Honda Chowk"), ("Z20", -1, 1, "Sector 47 · Sohna Road"), ("Z21", 0, 1, "Sector 57"),
    ("Z22", 1, 1, "Sector 56"), ("Z23", -2, 2, "Sector 69"), ("Z24", -1, 2, "Sector 65"),
    ("Z25", 0, 2, "Sector 63"), ("Z26", -2, 3, "Badshahpur"), ("Z27", -1, 3, "Sector 67"),
]

# Phase 1: five territories, one rider each. Hand-balanced for expected demand (dense business areas get fewer cells).
PLAN5 = [
    ("T1", "North · Palam Vihar to Udyog Vihar", "#257de0", ["Z01", "Z02", "Z03", "Z05", "Z06"]),
    ("T2", "East · Cyber City and DLF", "#008a17", ["Z07", "Z08", "Z12", "Z13"]),
    ("T3", "West · Old Gurugram", "#00b894", ["Z04", "Z09", "Z10", "Z11", "Z14", "Z15"]),
    ("T4", "Central-South · Sector 45 and Sohna Road", "#6a4ce2", ["Z16", "Z19", "Z20", "Z23", "Z24", "Z26"]),
    ("T5", "Golf Course Road and Extension", "#ee7fac", ["Z17", "Z18", "Z21", "Z22", "Z25", "Z27"]),
]
# Territory colours were checked for colour-blind separation between neighbouring territories (dataviz validator,
# light and dark). Hue can only carry identity for a handful of territories; with more than five, every territory
# uses the brand colour and is told apart by its boundary line and its T-number label.
PAL5 = [p[2] for p in PLAN5]
MANY = "#0E5E6F"


def terr_color(i, n):
    return PAL5[i % 5] if n <= 5 else MANY
PLAN_SIZES = [5, 9, 14, 27]


def _centroid(cells):
    return sum(c[0] for c in cells) / len(cells), sum(c[1] for c in cells) / len(cells)


def _connected(cells):
    cells = set(cells)
    if not cells:
        return True
    start = next(iter(cells))
    seen, stack = {start}, [start]
    while stack:
        c = stack.pop()
        for n in neighbours(*c):
            if n in cells and n not in seen:
                seen.add(n)
                stack.append(n)
    return len(seen) == len(cells)


def plan_partition(k):
    """Split the 27 zones into k compact, connected territories of near-equal size (deterministic)."""
    zones = {z[0]: (z[1], z[2]) for z in ZONE_DEFS}
    if k >= len(zones):
        return [[zid] for zid in zones]
    if k == 5:
        return [p[3] for p in PLAN5]
    ids = list(zones)
    sizes = [len(ids) // k + (1 if i < len(ids) % k else 0) for i in range(k)]

    def xy(zid):
        la, ln = hex_center(*zones[zid])
        return (ln - LNG0) * KLNG, (la - LAT0) * KLAT

    pts = {z: xy(z) for z in ids}
    # farthest-point seeds starting from the north-west corner, then a few balanced k-means rounds
    seeds = [min(ids, key=lambda z: (pts[z][1] * -1, pts[z][0]))]
    while len(seeds) < k:
        seeds.append(max(ids, key=lambda z: min(math.dist(pts[z], pts[s]) for s in seeds)))
    cents = [pts[s] for s in seeds]
    groups = []
    for _ in range(12):
        order = sorted(((math.dist(pts[z], c), z, gi) for z in ids for gi, c in enumerate(cents)))
        groups = [[] for _ in range(k)]
        taken = set()
        for d, z, gi in order:
            if z in taken or len(groups[gi]) >= sizes[gi]:
                continue
            groups[gi].append(z)
            taken.add(z)
        new = []
        for g in groups:
            xs = [pts[z] for z in g]
            new.append((sum(p[0] for p in xs) / len(xs), sum(p[1] for p in xs) / len(xs)))
        if new == cents:
            break
        cents = new
    # grow connected regions from the cell nearest each centroid (only ever adds a touching cell)
    qr = zones
    by_qr = {v: k2 for k2, v in qr.items()}
    seeds = []
    for c in cents:
        seeds.append(min((z for z in ids if z not in seeds), key=lambda z: math.dist(pts[z], c)))
    groups = [[s0] for s0 in seeds]
    owner = {s0: gi for gi, s0 in enumerate(seeds)}
    changed = True
    while len(owner) < len(ids) and changed:
        changed = False
        for gi in sorted(range(k), key=lambda i: len(groups[i])):
            if len(groups[gi]) >= sizes[gi]:
                continue
            c = _centroid([pts[z] for z in groups[gi]])
            cand = {by_qr[n] for z in groups[gi] for n in neighbours(*qr[z]) if n in by_qr and by_qr[n] not in owner}
            if cand:
                z = min(cand, key=lambda zz: math.dist(pts[zz], c))
                groups[gi].append(z)
                owner[z] = gi
                changed = True
    # any cell boxed in: join the smallest touching region
    for z in ids:
        if z in owner:
            continue
        touching = {owner[by_qr[n]] for n in neighbours(*qr[z]) if n in by_qr and by_qr[n] in owner}
        gi = min(touching, key=lambda i: len(groups[i])) if touching else 0
        groups[gi].append(z)
        owner[z] = gi
    return [sorted(g) for g in groups]


def plan_territories(k):
    """Territory records for a coverage plan: id, name, colour and zone ids."""
    if k == 5:
        return [{"id": t, "name": n, "color": c, "zones": z} for t, n, c, z in PLAN5]
    names = {z[0]: z[3] for z in ZONE_DEFS}
    out = []
    for i, g in enumerate(plan_partition(k)):
        g = sorted(g)
        main = names[g[0]].split(" · ")[0]
        label = main if len(g) == 1 else f"{main} + {len(g) - 1} zone{'s' if len(g) > 2 else ''}"
        out.append({"id": f"T{i + 1}", "name": label, "color": terr_color(i, k), "zones": g})
    return out
