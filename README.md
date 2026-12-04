# Swansetu · GGN Medicine Delivery System (v2)

Gurugram's shared network for home sample collection, lab handover and medicine delivery: a patient app, a rider
app, a lab panel, a distributor panel and a Super Admin panel, all on one live system.

v2 builds on the demo shown to the client (branch `main`, https://ggn-medicine-demo.onrender.com) and completes every
item that was marked "production build", "Phase 2/3" or "to be confirmed":

- **Zones and the riders plan.** Core Gurugram is split into 27 hexagon zones, each 2.8 km across. Zones are grouped
  into territories, with one rider per territory.
  - Phase 1 runs 5 territories (5 riders cover all of Gurugram).
  - Admin → Zones switches to 9, 14 or 27 territories as riders are added. It can also split or merge territories,
    add zones in new areas, and add a peak-hour support rider.
- **Zone-first dispatch.** The territory rider gets the offer first. If they are busy or don't answer in time, the offer
  goes to neighbouring territories, nearest first, then to any free collector, then to Admin. Slot capacity is the
  territory's riders × visits per rider per slot, so slots never get overbooked.
- **Full distributor workflow.** Medicine and supply orders with items, batches, cold chain and COD. Also: a recipients
  book, products, CSV import and automatic rider dispatch.
  - Rider flow: pickup check at the warehouse, then live tracking, then proof of delivery (receiver's OTP, name and
    photo). A failed attempt records the reason, and the order can be returned or re-attempted.
  - Return pickups from pharmacies are supported.
  - The distributor gets a COD statement and weekly remittance.
- **Live payments, SMS and masked calls.** Razorpay checkout with signature check, a webhook and refunds. UPI QR to the
  company's own VPA. MSG91 OTP and status SMS, Exotel masked calls and optional WhatsApp updates. Each provider goes
  live as soon as its keys are set; without keys it runs simulated and logs to the messages log.
- **Finance.**
  - Labs: monthly settlement with commission and pickup fees.
  - Riders: earnings per km and per job, cash-in-hand tracking, payouts with cash adjustment, cash deposits.
  - Patients: refund approvals, coupons, home-collection fee.
  - Distributors: COD remittance.
- **Lab extras.** Health packages, the prescription shown to the lab, and sample rejection. A rejected sample gets a
  free re-collection, and the patient picks the time.
- **Admin extras.**
  - Analytics with charts and table views, CSV exports and a daily summary (text and voice).
  - Riders with KYC documents and the public "Join as a rider" application with approval.
  - Labs, pickup points and distributors managed from the panel.
  - Staff roles (Super Admin, Operations, Finance), an audit log, the messages and calls log, and settings.
- **Patient extras.** Packages and test search, coupon codes, prescription upload and a receipt. A live tracking link
  can be shared with family, and the report link is private. There's a notifications inbox, profile editing, and the
  app installs on a phone home screen (PWA).
- **Rider extras.**
  - The rider's own territory, with its zones and neighbours, on the home screen.
  - Live GPS from the phone, with a simulated mode in the demo.
  - An earnings screen with payouts, and the option to hand a job back before the trip starts.
- **Security.**
  - OTPs are stored as hashes, with rate limits and an attempt limit.
  - Sessions expire.
  - Report, photo and prescription links are signed.
  - Each role sees only its own data, and codes are shown only to the person who reads them out.
  - Admin actions are written to the audit log.

## Try it (demo mode)

The home page has one-tap logins for every role. Any other 10-digit number becomes a new patient, and the OTP is shown
on screen.

| Role | Demo login | What to try |
| --- | --- | --- |
| Patient | Ankit Verma · 9810000001 | Book for Sunita (mother) at Home, Sector 45 (zone Z16, territory T4). Try a package, coupon HEALTH10, then pay. |
| Rider, territory T4 | Deepak Yadav · 9810000014 | Gets Ankit's booking first. Confirm by masked call, start, arrive within 150 m, enter the patient's code, scan box BX-2210, hand over with OTP. |
| Rider on a trip | Amit Kumar · 9810000011 | Already riding to a patient in DLF Phase 4. |
| Rider, medicine delivery | Ravi Chauhan · 9810000018 | Cold-chain order out for delivery; deliver with OTP and name. |
| Rider, clinic pickup | Sunil Kumar · 9810000016 | Packed samples from Clinic B to Partner Lab A. |
| Lab | Partner Lab A · 9810000101 | Receive with QR, OTP and count; upload a report; reject a sample; settlement. |
| Super Admin | Operations Head · 9810000999 | Live map with territories, alerts, Zones and riders plan, finance, analytics. |
| Operations staff | Dispatch Desk · 9810000998 | Same panel without settings, zones changes or finance actions. |
| Distributor | 9810000201 | New order, CSV import, live deliveries, failed attempts, COD statement. |

## Run locally

```bash
pip install -r requirements.txt
uvicorn app:app --reload
```

Open http://localhost:8000. Data is kept in SQLite under `./data` (set `DATA_DIR` to change). It is filled with demo
data on first start: 30 days of history plus a live "today". API docs are at `/api/docs`.

Run the end-to-end checks:

```bash
pip install requests pytest
pytest -q tests/test_flows.py
```

## Configuration

Everything is set with environment variables (Render → Environment). Nothing secret is in the code.

| Variable | Purpose |
| --- | --- |
| `BRAND_NAME`, `BRAND_TAGLINE`, `BRAND_COMPANY`, `SUPPORT_PHONE`, `SUPPORT_EMAIL`, `CODE_PREFIX` | Name and contact details shown everywhere (default "Swansetu"). |
| `DEMO_MODE` | `1` (default): demo logins, OTP on screen, simulated movement, reset button. `0`: production. |
| `APP_SECRET` | Long random string; signs private file links and OTP hashes. **Set it in production.** |
| `PUBLIC_URL` | e.g. `https://swansetu.in`; used in SMS tracking links. |
| `DATA_DIR` | Where the database and uploads live; point it at a persistent disk. |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | Live payments. Webhook URL: `/api/webhooks/razorpay` (events `payment.captured`, `order.paid`). |
| `UPI_VPA`, `UPI_PAYEE` | Makes the UPI QR a real, payable QR to your account. |
| `MSG91_AUTH_KEY`, `MSG91_OTP_TEMPLATE`, `MSG91_FLOW_TEMPLATE`, `MSG91_SENDER` | SMS OTP and status messages (DLT-approved templates). |
| `EXOTEL_SID`, `EXOTEL_API_KEY`, `EXOTEL_API_TOKEN`, `EXOTEL_CALLER_ID`, `EXOTEL_SUBDOMAIN` | Masked calls through an ExoPhone. |
| `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_TEMPLATE` | Optional WhatsApp updates (Meta Cloud API). |
| `TEST_OTP_PHONES`, `TEST_OTP` | Numbers that may log in with a fixed OTP when `DEMO_MODE=0` (store reviewers, internal testing). |

Admin → Settings shows which services are live and which are simulated.

## Deploy

Render web service, Python:

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`

On the free plan the disk is temporary, so the demo returns to its starting data after a restart. For production use
a paid instance with a persistent disk mounted at `DATA_DIR` (or a small VPS), set `DEMO_MODE=0` and `APP_SECRET`, and
add the provider keys. SQLite in WAL mode is enough for one city at this scale. The data layer is in `core/db.py`, so
moving to PostgreSQL later is contained.

## Code layout

```
app.py              FastAPI app, routers, background tick (dispatch, offers, simulation)
core/config.py      environment, brand, modes, provider keys
core/db.py          SQLite schema, settings, audit
core/geo.py         hexagon zones, territories, coverage plans (5 / 9 / 14 / 27)
core/dispatch.py    coverage, slot capacity, zone-first dispatch, simulation, alerts
core/integrations.py Razorpay, UPI, MSG91, Exotel, WhatsApp (live or simulated)
core/r_*.py         API for public/auth, patient, rider, lab, distributor, admin
core/finance.py     lab settlements, rider earnings and cash, distributor COD
core/seed.py        demo data
static/js/*.js      front end per role (no build step); charts.js for analytics
static/track.html   public tracking page
android/            WebView apps "Swansetu" and "Swansetu Rider" (camera, GPS, uploads)
tests/              end-to-end API checks
```

## Android apps

`android/` holds two app flavours, **Swansetu** (patients) and **Swansetu Rider**. Both open the live system in app
mode (`?app=patient` / `?app=rider`) with camera, location and file upload. The GitHub Actions workflow builds both
APKs on every change under `android/` (branches `main` and `v2`) and publishes them as a GitHub release. To point them
at your domain, change `appUrl` in `android/app/build.gradle`.

Built by Pytech Digital Private Limited.
