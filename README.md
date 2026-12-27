# Swansetu · GGN Medicine Delivery System (v4)

Gurugram's shared network for home sample collection, lab handover and medicine delivery: a public website, a patient
app, a rider app, a lab panel, a distributor and pharmacy panel and a Super Admin panel, all on one live system, with
Android and iPhone apps.

## New in v4

- **Smart reports.** Labs enter result values with the report (ranges come pre-filled and are editable). Patients see
  each value against the lab's range in plain words, what it measures, and the change since their last test. The lab
  report page uses the same values.
- **Trends and readings.** A health hub per family member: latest results, trend charts across visits, and home
  readings for blood pressure, sugar, weight, pulse and SpO2.
- **Re-test reminders.** Due dates from the last result (e.g. HbA1c in 3 months when out of range, yearly when in
  range), a home-screen card with one-tap booking, and a daily app and email reminder.
- **Share with a doctor.** A private link to the report that expires in 1, 7 or 30 days, with a WhatsApp button and a
  view count. Patients can stop a link at any time.
- **Free doctor call.** Patients ask from the smart report; Admin → Doctor calls schedules a doctor and time and the
  patient is told by app and email.
- **Checkup finder.** Four questions (age, gender, concerns) suggest a package and tests to book.
- **Wallet and refer a friend.** A referral code per patient, welcome credit for the friend, a reward when the friend's
  first sample is collected, wallet use at checkout (up to a set share of the bill) and instant return on cancellation.
- **Medicines.** Pharmacies can offer a cheaper same-salt substitute on each line; patients switch per item and see
  the saving. Refill reminders and one-tap reorder of a past order.
- **Sample journey.** Riders record the cool-box temperature at collection and labs on arrival; readings outside the
  set range raise an alert. Patients see the journey on the smart report.
- **Rider route.** Today's stops in visit order with the shortest way between them, and the whole route in Google Maps.
- **Admin insights.** Care and growth: re-tests due, doctor calls, shared reports, referrals and wallet, per-lab
  turnaround and quality, and the results most often outside the range.
- New settings: referral credits, wallet share of a bill, cool-box temperature range.

## New in v3

- **Public website** (server-rendered for Google): home page with a live coverage check on the hexagon zone map, the
  test rate list with tube colours, a page per test and package, a page per area covered, medicine delivery, partners,
  about, contact, privacy, terms, cancellation and refunds, and account deletion. Sitemap, robots.txt, structured data
  (MedicalBusiness, FAQ, products with prices, breadcrumbs) and Open Graph tags. The web app moved to `/app`.
- **Email is live, SMS is dummy.** Login codes, welcome, booking confirmation, collector assigned, sample collected,
  report ready (with the report link), payment receipt, cancellation and refund, the evening-before fasting reminder,
  medicine quotes and delivery OTPs, support replies and partner alerts all go by email. SMS is only logged.
  Admin → Settings → Email shows every email with a preview and has a "send test email" button. Without SMTP
  settings the emails are kept there marked "simulated".
- **Login with mobile or email.** New patients give name, email and mobile; codes go to the email. Patients can change
  and verify their email, turn email updates off, and delete their account (needed for Play Store and App Store).
- **Medicine orders for patients.** Upload a prescription → the nearest partner pharmacy sends a priced quote → the
  patient approves and pays online or chooses cash on delivery → a rider delivers with the patient's OTP. Pharmacies
  get a "Patient orders" screen; Admin sees all orders and can move one to another pharmacy.
- **Help desk.** Support tickets from patients, riders, labs and distributors with replies by app and email, and the
  website's contact and partner enquiries, in Admin → Support.
- **Apps.** The web app works offline-first as a PWA (service worker). Android apps open `<domain>/app`, can be built
  for any domain from GitHub Actions and as signed Play Store bundles. A new iPhone project (`ios/`) builds the Patient
  and Rider apps.
- **Production mode.** `DEMO_MODE=0` starts with zones, territories and the test catalogue only, creates the first
  Super Admin from `ADMIN_PHONE` / `ADMIN_EMAIL`, and hides demo logins and on-screen codes. A Render blueprint and a
  Docker + Caddy kit for your own server are included. See [DEPLOY.md](DEPLOY.md).

## From v2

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

The website is at `/`; the app with one-tap logins for every role is at `/app`. Any other mobile number or email becomes
a new patient. SMS is a dummy, so the code is shown on screen ("dummy SMS") and the email is kept in Admin → Settings →
Email.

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
| Partner pharmacy | 9810000202 | Patient orders: read the prescription, send a quote; Ankit has a quote waiting to approve. |

## Run locally

```bash
pip install -r requirements.txt
uvicorn app:app --reload
```

Open http://localhost:8000 (website) and http://localhost:8000/app (apps). Data is kept in SQLite under `./data` (set `DATA_DIR` to change). It is filled with demo
data on first start: 30 days of history plus a live "today". API docs are at `/api/docs`.

Run the end-to-end checks:

```bash
pip install requests pytest aiosmtpd
pytest -q tests/                 # every role through the API, demo and live mode, on a test clock fixed at 11:00 IST
```

The same flows in a real browser, several people at once (needs `pip install playwright` and Google Chrome):

```bash
python3 tests/e2e/sweep.py                 # opens every screen of every login and clicks every button once
python3 tests/e2e/sweep.py --nasty         # the same with apostrophes, quotes and & in every name
python3 tests/e2e/run.py dist home meds handover admin prod slow   # deep scenarios; prod is the live service (DEMO_MODE=0), slow is a slow connection with quick taps
```

## Configuration

Everything is set with environment variables (Render → Environment). Nothing secret is in the code.

| Variable | Purpose |
| --- | --- |
| `BRAND_NAME`, `BRAND_TAGLINE`, `BRAND_COMPANY`, `SUPPORT_PHONE`, `SUPPORT_EMAIL`, `CODE_PREFIX` | Name and contact details shown everywhere (default "Swansetu"). |
| `DEMO_MODE` | `1` (default): demo logins, OTP on screen, simulated movement, reset button. `0`: production. |
| `APP_SECRET` | Long random string; signs private file links and OTP hashes. **Set it in production.** |
| `PUBLIC_URL` | e.g. `https://swansetu.in`; used in email links, tracking links and the sitemap. |
| `SHOW_DUMMY_OTP` | Show the login code on screen. Defaults to `DEMO_MODE`; keep `0` in production. |
| `ADMIN_PHONE`, `ADMIN_EMAIL`, `ADMIN_NAME`, `ADMIN_EMAILS` | First Super Admin (created at start-up) and extra addresses for operations alerts. |
| `SEED_CATALOG` | `1` (default): load the sample labs, tests and packages on an empty production database. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY`, `SMTP_USER`, `SMTP_PASS`, `MAIL_FROM`, `MAIL_REPLY_TO` | Email through any SMTP server. |
| `SMS_LIVE` | SMS stays dummy unless this is `1` and the MSG91 DLT templates are set. |
| `DATA_DIR` | Where the database and uploads live; point it at a persistent disk. |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | Live payments. Webhook URL: `/api/webhooks/razorpay` (events `payment.captured`, `order.paid`). |
| `UPI_VPA`, `UPI_PAYEE` | Makes the UPI QR a real, payable QR to your account. |
| `MSG91_AUTH_KEY`, `MSG91_OTP_TEMPLATE`, `MSG91_FLOW_TEMPLATE`, `MSG91_SENDER` | SMS OTP and status messages (DLT-approved templates). |
| `EXOTEL_SID`, `EXOTEL_API_KEY`, `EXOTEL_API_TOKEN`, `EXOTEL_CALLER_ID`, `EXOTEL_SUBDOMAIN` | Masked calls through an ExoPhone. |
| `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_TEMPLATE` | Optional WhatsApp updates (Meta Cloud API). |
| `TEST_OTP_PHONES`, `TEST_OTP` | Numbers that may log in with a fixed OTP when `DEMO_MODE=0` (store reviewers, internal testing). |

Admin → Settings shows which services are live and which are simulated.

## Deploy

Full steps for Render or your own server, the domain records for GoDaddy, email settings and the launch checklist are
in [DEPLOY.md](DEPLOY.md). All variables are listed in `.env.example`.

On the free Render plan the disk is temporary, so the demo returns to its starting data after a restart. Production
needs a persistent disk mounted at `DATA_DIR`. SQLite in WAL mode is enough for one city at this scale; the data layer
is in `core/db.py`, so moving to PostgreSQL later is contained.

## Code layout

```
app.py              FastAPI app, routers, background tick (dispatch, offers, simulation)
core/config.py      environment, brand, modes, provider keys
core/db.py          SQLite schema, settings, audit
core/geo.py         hexagon zones, territories, coverage plans (5 / 9 / 14 / 27)
core/dispatch.py    coverage, slot capacity, zone-first dispatch, simulation, alerts
core/integrations.py Razorpay, UPI, MSG91, Exotel, WhatsApp (live or simulated)
core/mailer.py      SMTP email, templates and the mail log
core/site.py        public website pages, sitemap, robots
core/r_meds.py      patient medicine orders through partner pharmacies
core/r_support.py   support tickets, website enquiries, email tools
core/r_*.py         API for public/auth, patient, rider, lab, distributor, admin
core/finance.py     lab settlements, rider earnings and cash, distributor COD
core/seed.py        demo data
static/js/*.js      front end per role (no build step); charts.js for analytics; support.js help desk
static/site.*       website styles and script; static/sw.js PWA service worker
static/track.html   public tracking page
android/            WebView apps "Swansetu" and "Swansetu Rider" (camera, GPS, uploads)
ios/                iPhone apps (XcodeGen + WKWebView), built by .github/workflows/ios.yml
deploy/, Dockerfile Docker + Caddy kit for your own server; render.yaml for Render
tests/              end-to-end API checks
```

## Mobile apps

`android/` holds two app flavours, **Swansetu** (patients) and **Swansetu Rider**. Both open `<site>/app` in app mode
(`?app=patient` / `?app=rider`) with camera, location and file upload. GitHub Actions builds both APKs on every change
under `android/` and publishes them as a release. To point them at your domain: Actions → Android APKs → Run workflow,
with `app_url` set to `https://your-domain`. With the signing secrets set (see DEPLOY.md) it also builds signed `.aab`
bundles for the Play Store.

`ios/` holds the iPhone apps. Actions → iOS apps builds both for the simulator to check every change. To publish:
on a Mac, `brew install xcodegen && cd ios && xcodegen`, open `Swansetu.xcodeproj`, set your Apple Team, Archive and
upload to App Store Connect (an Apple Developer account is needed).

Built by Pytech Digital Private Limited.

## v5 (17 Dec 2026) — client meeting changes
- **App entry:** location is required before anything else in the apps; four doors — Patient, Medical shop, Distributor, Diagnostic (lab / clinic) — plus a rider/staff login. Partners log in with an ID (mobile or email) and a password made by Admin (`/api/auth/password-login`); patients use OTP.
- **Wallet and referral:** welcome credit for every new patient; referrer and friend are paid when the friend completes a first order (test collected or medicines delivered) and see it as pending until then; wallet pays up to a set % of orders above a minimum, never on excluded tests or medicines. All in Admin → Settings.
- **Tests first, then labs:** the booking wizard picks tests from one catalogue, then compares labs by distance, rating and price (featured labs first). Pay now gets a discount; paying at collection shows the door-cancel visit charge. Patients rate the collector and the lab.
- **Medicines:** a patient asks one open shop at a time; if it declines or does not reply in 20 minutes, the patient chooses Auto (nearest open shop not asked yet, and so on) or Manual (picks another shop). Delivery is charged by road distance (base + per km, minimum, night and evening extras) and shown as its own line. Shops set hours or 24×7 and go online/offline. Monthly orders from the same shop, chat and photos with the shop, shop and rider ratings.
- **Distributors and shops:** distributors keep products with trade rates and stock and supply clinics, hospitals and medical shops only; shops compare distributors' rates and place bulk orders that are dispatched with our riders.
- **Diagnostics:** labs add their clinics (one by one or pasted in bulk); each clinic shares its location through a link (`/loc/...`); Admin activates clinics and makes their login. Clinics call a rider and choose the lab (their usual lab is preselected; a lab's own clinics send only to that lab or chain).
- **Riders:** samples get a lab drop round (every two hours by default); a rider can hand sample boxes to another rider who is on duty: he gets a 4-digit code, and the boxes move only when the other rider enters it. The cash he collected stays in his name and his visit is paid to him; the second rider is paid for his kilometres. Admin → Insights shows samples per lab per month (with growth) and each rider's km by job type.
- **Partner plans:** labs, clinics, distributors and shops get a free trial, then pay 1, 2 or 6 months in advance; reminders from two days before the end; service pauses when a plan ends (Admin can record payments or stop a plan).
- **Staff payroll:** staff records, joining letters, leave, PF/ESI and monthly salary slips (Admin → Staff payroll).
- **Reports:** the report and the bill go to the patient by app, email and WhatsApp (simulated until WhatsApp Business is connected), and to a family member's own phone and email when saved.
- **Maps:** tile requests now send the site origin (OpenStreetMap blocks tiles without a referrer).
