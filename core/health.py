"""Health engine: test parameters with reference ranges, smart-report flags, trends, retest due dates, wallet and
referral helpers. Reference ranges are common adult ranges used as defaults; the lab can change the range on every
result, and the lab's range is what the patient sees. Nothing here gives a diagnosis: notes only say where a value
sits against the lab's range and suggest talking to a doctor."""
import json
import secrets
from datetime import date as Date
from datetime import datetime, timedelta

from .common import IST, notify, today_ist, user_email
from .db import jl, now, q, setting, x

# key: name, unit, low, high (the normal range), optional warn_low / warn_high (edge of the borderline band),
# decimals, group (for retest rules) and a plain-language line on what it measures.
PARAMS = {
    "hb": dict(name="Haemoglobin", unit="g/dL", low=12.0, high=16.5, warn_low=11.0, dp=1, group="cbc",
               what="Carries oxygen in the blood. Low values are seen with anaemia."),
    "wbc": dict(name="White blood cells (WBC)", unit="10³/µL", low=4.0, high=11.0, dp=1, group="cbc",
                what="Cells that fight infection."),
    "plt": dict(name="Platelets", unit="10³/µL", low=150, high=410, dp=0, group="cbc",
                what="Help the blood to clot."),
    "rbc": dict(name="Red blood cells (RBC)", unit="10⁶/µL", low=4.0, high=5.8, dp=2, group="cbc",
                what="Number of red cells that carry haemoglobin."),
    "tchol": dict(name="Total cholesterol", unit="mg/dL", low=0, high=199, warn_high=239, dp=0, group="lipid",
                  what="All the cholesterol in the blood."),
    "ldl": dict(name="LDL cholesterol", unit="mg/dL", low=0, high=129, warn_high=159, dp=0, group="lipid",
                what="Often called “bad” cholesterol; it can build up in blood vessels."),
    "hdl": dict(name="HDL cholesterol", unit="mg/dL", low=40, high=100, dp=0, group="lipid",
                what="Often called “good” cholesterol; higher is usually better."),
    "tg": dict(name="Triglycerides", unit="mg/dL", low=0, high=149, warn_high=199, dp=0, group="lipid",
               what="A type of fat in the blood that rises with sugar, alcohol and extra calories."),
    "hba1c": dict(name="HbA1c", unit="%", low=4.0, high=5.6, warn_high=6.4, dp=1, group="hba1c",
                  what="Average blood sugar over the last 2–3 months."),
    "fbs": dict(name="Glucose, fasting", unit="mg/dL", low=70, high=99, warn_high=125, dp=0, group="fbs",
                what="Blood sugar after 10–12 hours without food."),
    "tsh": dict(name="TSH", unit="µIU/mL", low=0.4, high=4.5, warn_high=10, dp=2, group="thyroid",
                what="The brain’s signal to the thyroid gland; it shows how the thyroid is working."),
    "t3": dict(name="T3", unit="ng/dL", low=80, high=200, dp=0, group="thyroid", what="A thyroid hormone."),
    "t4": dict(name="T4", unit="µg/dL", low=5.1, high=14.1, dp=1, group="thyroid", what="The main thyroid hormone."),
    "alt": dict(name="ALT (SGPT)", unit="U/L", low=7, high=40, dp=0, group="liver",
                what="A liver enzyme; it rises when liver cells are stressed."),
    "ast": dict(name="AST (SGOT)", unit="U/L", low=8, high=40, dp=0, group="liver", what="An enzyme from the liver and muscles."),
    "bili": dict(name="Bilirubin, total", unit="mg/dL", low=0.3, high=1.2, dp=1, group="liver",
                 what="A yellow pigment cleared by the liver."),
    "alb": dict(name="Albumin", unit="g/dL", low=3.5, high=5.0, dp=1, group="liver", what="The main protein made by the liver."),
    "creat": dict(name="Creatinine", unit="mg/dL", low=0.6, high=1.3, dp=2, group="kidney",
                  what="A waste product filtered by the kidneys."),
    "urea": dict(name="Blood urea", unit="mg/dL", low=15, high=40, dp=0, group="kidney", what="A waste product cleared by the kidneys."),
    "uric": dict(name="Uric acid", unit="mg/dL", low=3.5, high=7.2, dp=1, group="kidney",
                 what="High levels can cause gout and kidney stones."),
    "vitd": dict(name="Vitamin D (25-OH)", unit="ng/mL", low=30, high=100, warn_low=20, dp=1, group="vitd",
                 what="Needed for strong bones and muscles. Many people in India are low."),
    "b12": dict(name="Vitamin B12", unit="pg/mL", low=300, high=900, warn_low=200, dp=0, group="b12",
                what="Needed for nerves and red blood cells."),
    "crp": dict(name="C-reactive protein (CRP)", unit="mg/L", low=0, high=6, dp=1, group="crp",
                what="Rises with inflammation or infection."),
}

TEST_PARAMS = {  # booked test name (or a word in it) → parameters the lab enters
    "Complete Blood Count": ["hb", "wbc", "plt", "rbc"], "CBC": ["hb", "wbc", "plt", "rbc"],
    "Lipid": ["tchol", "ldl", "hdl", "tg"], "HbA1c": ["hba1c"], "Fasting Blood Sugar": ["fbs"],
    "Thyroid": ["tsh", "t3", "t4"], "Liver": ["alt", "ast", "bili", "alb"], "Kidney": ["creat", "urea", "uric"],
    "Vitamin D": ["vitd"], "Vitamin B12": ["b12"], "C-Reactive Protein": ["crp"], "CRP": ["crp"],
}

GROUPS = {  # retest rule per group: days when in range, days when out of range, test to book, label
    "hba1c": dict(ok=365, bad=90, test="HbA1c", label="HbA1c (3-month sugar)"),
    "fbs": dict(ok=365, bad=90, test="Fasting Blood Sugar", label="Fasting blood sugar"),
    "lipid": dict(ok=365, bad=180, test="Lipid Profile", label="Lipid profile (cholesterol)"),
    "thyroid": dict(ok=365, bad=180, test="Thyroid Profile (T3, T4, TSH)", label="Thyroid profile"),
    "vitd": dict(ok=365, bad=90, test="Vitamin D (25-OH)", label="Vitamin D"),
    "b12": dict(ok=365, bad=90, test="Vitamin B12", label="Vitamin B12"),
    "liver": dict(ok=365, bad=180, test="Liver Function Test", label="Liver function"),
    "kidney": dict(ok=365, bad=180, test="Kidney Function Test", label="Kidney function"),
    "cbc": dict(ok=365, bad=90, test="Complete Blood Count (CBC)", label="Complete blood count"),
    "crp": dict(ok=0, bad=30, test="C-Reactive Protein (CRP)", label="CRP"),
}

VITALS = {  # self-recorded readings
    # ISH 2020: normal below 130/85, high-normal up to 139/89, hypertension from 140/90
    "bp": dict(name="Blood pressure", unit="mmHg", low=90, high=129, low2=60, high2=84, warn_high=140, warn_high2=90,
               two=True),
    "sugar": dict(name="Blood sugar", unit="mg/dL", low=70, high=140),
    "weight": dict(name="Weight", unit="kg"),
    "pulse": dict(name="Pulse", unit="bpm", low=60, high=100),
    "spo2": dict(name="Oxygen (SpO2)", unit="%", low=95, high=100),
}


def params_for_tests(tests):
    """Parameter keys for the tests in a booking, packages expanded through their 'includes' text."""
    keys = []

    def add(text):
        for word, ks in TEST_PARAMS.items():
            if word.lower() in (text or "").lower():
                for k in ks:
                    if k not in keys:
                        keys.append(k)

    for t in tests:
        add(t.get("name"))
        if t.get("is_package") or t.get("includes"):
            add(t.get("includes") or "")
        if t.get("is_package") and not t.get("includes"):
            row = q("SELECT includes FROM tests WHERE id=?", (t.get("id"),), one=True)
            add(row["includes"] if row else "")
    return keys


def flag(key, value, low=None, high=None):
    p = PARAMS.get(key) or {}
    lo = p.get("low") if low is None else low
    hi = p.get("high") if high is None else high
    if value is None:
        return "na"
    if lo is not None and value < lo:
        wl = p.get("warn_low")
        return "borderline" if (wl is not None and low is None and value >= wl) else "low"
    if hi is not None and value > hi:
        wh = p.get("warn_high")
        return "borderline" if (wh is not None and high is None and value <= wh) else "high"
    return "normal"


def range_text(key, low, high):
    p = PARAMS.get(key, {})
    if low in (None, 0) and high is not None:
        return f"up to {fmt(key, high)}"
    if high in (None, 100) and key == "hdl":
        return f"{fmt(key, low)} or more"
    return f"{fmt(key, low)} – {fmt(key, high)}" + ("" if not p else "")


def fmt(key, v):
    if v is None:
        return "—"
    dp = PARAMS.get(key, {}).get("dp", 1)
    return f"{v:.{dp}f}" if dp else f"{round(v):,}"


NOTE = {
    "normal": "Within the lab’s reference range.",
    "borderline": "Just outside the reference range. Worth keeping an eye on and discussing with your doctor.",
    "high": "Above the lab’s reference range. Please discuss this result with your doctor.",
    "low": "Below the lab’s reference range. Please discuss this result with your doctor.",
}
SPECIAL = {  # well-known public-health bands, said plainly without diagnosing
    ("hba1c", "borderline"): "Between 5.7% and 6.4% is often called the prediabetes range. Diet, activity and a "
                             "doctor’s advice can bring it down.",
    ("hba1c", "high"): "6.5% or more is in the range doctors use to assess diabetes. Please see your doctor.",
    ("fbs", "borderline"): "Between 100 and 125 mg/dL is often called impaired fasting glucose.",
    ("vitd", "borderline"): "20–29 ng/mL is usually called insufficient.",
    ("vitd", "low"): "Below 20 ng/mL is usually called deficient. Doctors often prescribe a supplement.",
}


def note_for(key, fl):
    return SPECIAL.get((key, fl)) or NOTE.get(fl, "")


def save_results(b, rows, by="lab"):
    """Store the lab's values for a booking. rows: [{key, value, low?, high?}]. Replaces earlier values."""
    m = q("SELECT * FROM members WHERE id=?", (b["member_id"],), one=True) if b.get("member_id") else None
    x("DELETE FROM results WHERE booking_id=?", (b["id"],))
    ts = b.get("report_at") or b.get("delivered_at") or now()
    saved = 0
    for r in rows:
        k = r.get("key")
        if k not in PARAMS or r.get("value") in (None, ""):
            continue
        try:
            v = float(r["value"])
        except (TypeError, ValueError):
            continue
        p = PARAMS[k]
        lo = _num(r.get("low"), p.get("low"))
        hi = _num(r.get("high"), p.get("high"))
        custom = (lo != p.get("low")) or (hi != p.get("high"))
        f = flag(k, v, lo if custom else None, hi if custom else None)
        x("INSERT INTO results(booking_id,user_id,member_id,patient_name,key,name,value,unit,low,high,flag,ts) "
          "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (b["id"], b.get("user_id"), b.get("member_id"),
                                              m["name"] if m else b.get("patient_name"), k, p["name"], v, p["unit"],
                                              lo, hi, f, ts))
        saved += 1
    return saved


def _num(v, d):
    try:
        return float(v) if v not in (None, "") else d
    except (TypeError, ValueError):
        return d


def booking_results(bid):
    rows = q("SELECT * FROM results WHERE booking_id=? ORDER BY id", (bid,))
    out = []
    for r in rows:
        prev = q("SELECT value, flag, ts FROM results WHERE user_id IS ? AND member_id IS ? AND key=? AND ts<? "
                 "ORDER BY ts DESC LIMIT 1", (r["user_id"], r["member_id"], r["key"], r["ts"]), one=True)
        p = PARAMS.get(r["key"], {})
        out.append({**r, "what": p.get("what", ""), "note": note_for(r["key"], r["flag"]), "dp": p.get("dp", 1),
                    "range": range_text(r["key"], r["low"], r["high"]), "group": p.get("group"),
                    "prev": prev, "change": (r["value"] - prev["value"]) if prev else None})
    return out


def summary(results):
    n = len(results)
    out_of = [r for r in results if r["flag"] in ("high", "low")]
    border = [r for r in results if r["flag"] == "borderline"]
    return {"total": n, "normal": n - len(out_of) - len(border), "borderline": len(border), "out": len(out_of)}


def trend(user_id, member_id, key):
    return q("SELECT r.value, r.flag, r.ts, r.low, r.high, b.code FROM results r LEFT JOIN bookings b ON b.id=r.booking_id "
             "WHERE r.user_id=? AND r.member_id IS ? AND r.key=? ORDER BY r.ts", (user_id, member_id, key))


def latest_by_member(user_id, member_id):
    """Latest value of every parameter for one person, with how many readings exist."""
    rows = q("SELECT * FROM results WHERE user_id=? AND member_id IS ? ORDER BY ts", (user_id, member_id))
    last, count = {}, {}
    for r in rows:
        last[r["key"]] = r
        count[r["key"]] = count.get(r["key"], 0) + 1
    out = []
    for k, r in last.items():
        p = PARAMS.get(k, {})
        out.append({**r, "count": count[k], "what": p.get("what", ""), "dp": p.get("dp", 1),
                    "range": range_text(k, r["low"], r["high"]), "note": note_for(k, r["flag"]), "group": p.get("group")})
    order = {"high": 0, "low": 0, "borderline": 1, "normal": 2}
    return sorted(out, key=lambda r: (order.get(r["flag"], 3), r["name"]))


def retests(user_id, member_id=None, within_days=30):
    """Groups whose retest date falls within the next N days (or is overdue), per person."""
    sql, args = "SELECT * FROM results WHERE user_id=?", [user_id]
    if member_id is not None:
        sql += " AND member_id IS ?"
        args.append(member_id)
    rows = q(sql + " ORDER BY ts", tuple(args))
    last = {}
    for r in rows:
        g = PARAMS.get(r["key"], {}).get("group")
        if not g or g not in GROUPS:
            continue
        k = (r["member_id"], g)
        cur = last.get(k)
        if not cur or r["ts"] > cur["ts"] + 3600:
            last[k] = {"ts": r["ts"], "bad": r["flag"] != "normal", "member_id": r["member_id"],
                       "patient_name": r["patient_name"], "keys": [r["key"]]}
        elif abs(r["ts"] - cur["ts"]) <= 3600:
            cur["bad"] = cur["bad"] or r["flag"] != "normal"
            cur["keys"].append(r["key"])
    today = today_ist()
    out = []
    related = {"fbs": "hba1c"}   # a newer HbA1c covers an older fasting sugar
    for (mid, g), v in last.items():
        rel = last.get((mid, related.get(g)))
        if rel and rel["ts"] > v["ts"]:
            continue
        rule = GROUPS[g]
        days = rule["bad"] if v["bad"] else rule["ok"]
        if not days:
            continue
        due = datetime.fromtimestamp(v["ts"], IST).date() + timedelta(days=days)
        left = (due - today).days
        if left <= within_days:
            out.append({"group": g, "label": rule["label"], "test": rule["test"], "member_id": mid,
                        "patient_name": v["patient_name"], "due": due.isoformat(), "days_left": left,
                        "reason": "last result was outside the range" if v["bad"] else "yearly check",
                        "last": datetime.fromtimestamp(v["ts"], IST).date().isoformat()})
    return sorted(out, key=lambda r: r["days_left"])


def test_id_for(name, lab_id=None):
    row = None
    if lab_id:
        row = q("SELECT id, lab_id FROM tests WHERE name=? AND lab_id=? AND active=1", (name, lab_id), one=True)
    return row or q("SELECT id, lab_id FROM tests WHERE name=? AND active=1 ORDER BY lab_id LIMIT 1", (name,), one=True)


# ---------------------------------------------------------------- wallet and referral
def wallet_balance(user_id):
    r = q("SELECT COALESCE(SUM(amount),0) AS b FROM wallet_tx WHERE user_id=?", (user_id,), one=True)
    return int(r["b"] or 0)


def wallet_add(user_id, amount, kind, note, ref=""):
    if not amount:
        return
    x("INSERT INTO wallet_tx(user_id,ts,amount,kind,note,ref) VALUES(?,?,?,?,?,?)",
      (user_id, now(), int(amount), kind, note[:160], ref[:40]))


def ref_code(user):
    if user.get("ref_code"):
        return user["ref_code"]
    base = "".join(ch for ch in (user.get("name") or "SWAN").split(" ")[0].upper() if ch.isalpha())[:6] or "SWAN"
    for _ in range(20):
        code = f"{base}{secrets.randbelow(900) + 100}"
        if not q("SELECT id FROM users WHERE ref_code=?", (code,), one=True):
            x("UPDATE users SET ref_code=? WHERE id=?", (code, user["id"]))
            return code
    code = "SW" + secrets.token_hex(3).upper()
    x("UPDATE users SET ref_code=? WHERE id=?", (code, user["id"]))
    return code


def referral_reward(b):
    """The friend's first sample is collected: pay the person who referred them, once."""
    if not b or b.get("type") != "home" or not b.get("user_id"):
        return
    u = q("SELECT * FROM users WHERE id=?", (b["user_id"],), one=True)
    if not u or not u["referred_by"] or u["ref_rewarded"]:
        return
    x("UPDATE users SET ref_rewarded=1 WHERE id=?", (u["id"],))
    amt = int(setting("referral_reward") or 100)
    wallet_add(u["referred_by"], amt, "referral", f"{u['name'].split(' ')[0]} took their first test with us", b["code"])
    notify(u["referred_by"], "You earned referral credit",
           f"{u['name'].split(' ')[0]} took their first test. ₹{amt} is added to your Swansetu wallet.", "#/p/wallet",
           email=True)


# ---------------------------------------------------------------- daily reminders (retests and medicine refills)
def daily_reminders():
    from .db import set_setting, setting_raw
    nowi = datetime.now(IST)
    d = nowi.date().isoformat()
    if setting_raw("care_reminder_day") == d or nowi.hour < 10:
        return
    set_setting("care_reminder_day", d)
    users = [r["user_id"] for r in q("SELECT DISTINCT user_id FROM results WHERE user_id IS NOT NULL")]
    for uid in users:
        for r in retests(uid, within_days=7):
            key = f"rt:{uid}:{r['member_id']}:{r['group']}:{r['due']}"
            if q("SELECT key FROM reminders_sent WHERE key=?", (key,), one=True):
                continue
            x("INSERT INTO reminders_sent(key, ts) VALUES(?,?)", (key, now()))
            when = "is due" if r["days_left"] <= 0 else f"is due on {Date.fromisoformat(r['due']).strftime('%d %b')}"
            notify(uid, "Time for a re-test", f"{r['patient_name']}'s {r['label']} {when} ({r['reason']}). Book a home "
                                              f"collection in the app.", "#/p/health", email=True)
    for mo in q("SELECT * FROM med_orders WHERE refill_due!='' AND refill_due<=? AND refill_notified=0", (d,)):
        x("UPDATE med_orders SET refill_notified=1 WHERE id=?", (mo["id"],))
        notify(mo["user_id"], "Medicines running low?",
               f"It is time to reorder {mo['code']} for {mo['patient_name']}. Reorder in one tap; the pharmacy "
               f"checks it again before sending a quote.", "#/p/meds", email=True)


def out_of_range_temp(c):
    try:
        c = float(c)
    except (TypeError, ValueError):
        return None
    return not (setting("temp_min") <= c <= setting("temp_max"))


def temps(b):
    try:
        return json.loads(b.get("flags") or "{}").get("temps", [])
    except Exception:
        return []


def member_of(user_id, member_id):
    if member_id in (None, "", 0, "0"):
        return q("SELECT * FROM members WHERE user_id=? AND relation='Self'", (user_id,), one=True)
    return q("SELECT * FROM members WHERE id=? AND user_id=?", (int(member_id), user_id), one=True)


def jlist(s):
    return jl(s) or []
