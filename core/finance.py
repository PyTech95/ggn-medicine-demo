"""Money: lab settlements, rider earnings and cash, distributor COD remittance."""
from datetime import date, datetime, timedelta

from .common import IST, day_start, today_ist
from .db import q, setting


def month_range(month):
    y, m = int(month[:4]), int(month[5:7])
    a = datetime(y, m, 1, tzinfo=IST).timestamp()
    b = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=IST).timestamp()
    return a, b


def lab_statement(lab_id, month):
    """Tests are billed at the lab's own price; the platform keeps its commission and the pickup fees, and pays
    the rest to the lab. Collection fees and coupon discounts belong to the platform."""
    lab = q("SELECT * FROM labs WHERE id=?", (lab_id,), one=True)
    a, b = month_range(month)
    rows = q("SELECT id, code, patient_name, tests_total, amount, pay_method, pay_status, status, delivered_at, "
             "created FROM bookings WHERE lab_id=? AND type='home' AND status IN ('DELIVERED','REPORT_READY',"
             "'SAMPLE_REJECTED') AND delivered_at>=? AND delivered_at<? ORDER BY delivered_at", (lab_id, a, b))
    pickups = q("SELECT COUNT(*) AS n FROM bookings WHERE lab_id=? AND type='transport' AND status='DELIVERED' AND "
                "delivered_at>=? AND delivered_at<?", (lab_id, a, b), one=True)["n"]
    gross = sum(r["tests_total"] or 0 for r in rows if r["status"] != "SAMPLE_REJECTED")
    pct = lab["commission_pct"] if lab else 15
    commission = round(gross * pct / 100)
    pickup_fees = round(pickups * setting("pickup_fee"))
    net = gross - commission - pickup_fees
    st = q("SELECT * FROM settlements WHERE lab_id=? AND month=?", (lab_id, month), one=True)
    return {"lab": lab, "month": month, "rows": rows, "collections": len(rows), "gross": gross, "commission_pct": pct,
            "commission": commission, "pickups": pickups, "pickup_fees": pickup_fees, "net": net,
            "status": st["status"] if st else ("open" if b > datetime.now(IST).timestamp() else "due"),
            "paid_at": st["paid_at"] if st else None, "ref": st["ref"] if st else ""}


def recent_months(n=4):
    d = today_ist().replace(day=1)
    out = []
    for _ in range(n):
        out.append(d.strftime("%Y-%m"))
        d = (d - timedelta(days=1)).replace(day=1)
    return out


# Cash is owed by the rider who took it from the patient or customer, not by whoever holds the box later.
CASH_HELD = "COALESCE(cash_rider_id, rider_id)=? AND cash_amount>0 AND cash_settled=0"


def rider_credit(rider_id, since=None, unpaid=True):
    """Pay for the part of a job a rider did before handing the sample or parcel to another rider."""
    where, args = "rider_id=?", [rider_id]
    if unpaid:
        where += " AND payout_id IS NULL"
    if since is not None:
        where += " AND ts>=?"
        args.append(since)
    c = q(f"SELECT COUNT(*) AS n, COALESCE(SUM(km),0) AS km, COALESCE(SUM(amount),0) AS pay, MIN(ts) AS since "
          f"FROM rider_credits WHERE {where}", tuple(args), one=True)
    return c


def rider_unpaid(rider_id):
    r = q("SELECT * FROM riders WHERE id=?", (rider_id,), one=True)
    u = q("SELECT COUNT(*) AS jobs, COALESCE(SUM(rider_km),0) AS km, COALESCE(SUM(rider_pay),0) AS pay, "
          "MIN(delivered_at) AS since FROM bookings WHERE rider_id=? AND delivered_at IS NOT NULL AND payout_id IS NULL",
          (rider_id,), one=True)
    cash = q(f"SELECT COALESCE(SUM(cash_amount),0) AS c, COUNT(*) AS n FROM bookings WHERE {CASH_HELD}",
             (rider_id,), one=True)
    cr = rider_credit(rider_id)     # visits whose sample or parcel he then handed to another rider
    pay = u["pay"] + cr["pay"]
    since = min([t for t in (u["since"], cr["since"]) if t] or [None]) if (u["since"] or cr["since"]) else None
    return {"rider": r, "jobs": u["jobs"], "handed_over": cr["n"], "km": round(u["km"] + cr["km"], 1),
            "earned": round(pay), "since": since, "cash_in_hand": round(cash["c"]), "cash_jobs": cash["n"],
            "net": round(pay - cash["c"])}


def dist_statement(dist_id, since=None):
    since = since or day_start() - 30 * 86400
    rows = q("SELECT id, code, drop_name, status, cod_amount, cod_status, delivery_fee, delivered_at, created, remit_id, "
             "cold_chain, attempt FROM bookings WHERE type='delivery' AND dist_id=? AND created>=? ORDER BY created DESC",
             (dist_id, since))
    pending = q("SELECT COUNT(*) AS n, COALESCE(SUM(CASE WHEN status='DELIVERED' THEN cod_amount ELSE 0 END),0) AS cod, "
                "COALESCE(SUM(delivery_fee),0) AS fees FROM bookings WHERE type='delivery' AND dist_id=? AND "
                "status IN ('DELIVERED','RETURNED') AND remit_id IS NULL", (dist_id,), one=True)
    rem = q("SELECT * FROM remittances WHERE dist_id=? ORDER BY ts DESC LIMIT 12", (dist_id,))
    return {"rows": rows, "pending": {"orders": pending["n"], "cod": round(pending["cod"]), "fees": round(pending["fees"]),
                                      "net": round(pending["cod"] - pending["fees"])}, "remittances": rem}
