# GGN Medicine Delivery System — live demo

A working web demo of the GGN shared healthcare-logistics platform for Gurugram: one network of trained sample
collectors, riders and vehicles serving many labs and clinics.

## What you can try

| Role | Demo login | What it shows |
| --- | --- | --- |
| Patient | Ankit Verma · 9810000001 | Book home collection for self or family, confirmed address with map pin and coverage check, slot capacity, online / UPI-QR / cash payment, live collector tracking with verification code, masked call, chat, reschedule/cancel, reports, rating |
| Rider (collector) | Deepak Yadav · 9810000014 | Job offers with countdown and auto re-offer, masked confirmation calls (main then alternate), trip simulation, geo-fenced arrival, patient code check, box QR scan, tube count, photo, cash collection, handover OTP, earnings, SOS |
| Rider (on a trip) | Amit Kumar · 9810000011 | A collector already driving to a patient |
| Transport rider | Sunil Kumar · 9810000016 | Clinic-to-lab pickup of packed samples |
| Lab | Partner Lab A · 9810000101 | Only its own samples, receive with QR + OTP + count match, report upload, pickup requests, tests and prices, monthly statement, printable box labels |
| Super Admin | GGN Operations · 9810000999 | Live map, KPIs, alerts (no rider update, lab deadline, unreachable patient, UPI awaiting bank match, SOS, count mismatch), manual assign/reassign, rider status, settings, service areas, daily summary, demo reset |
| Distributor | 9810000201 | Basic pickups and deliveries dashboard |

Any other 10-digit number registers as a new patient. OTPs are shown on screen (no SMS in the demo).

Everything is demo data: no real payments, calls, SMS or medical results. Rider movement is simulated in fast-forward.
Map tiles © OpenStreetMap contributors. Area coordinates are approximate.

## Run locally

```bash
pip install -r requirements.txt
uvicorn app:app --reload
```

Open http://localhost:8000. Data is stored in SQLite under `./data` (set `DATA_DIR` to change) and re-seeded on first start.

## Deploy on Render

Web service, runtime Python:

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`

On the free plan the disk is temporary, so demo data resets to the starting state after a restart or redeploy.

Built by Pytech Digital Private Limited.

## Android demo apps

`android/` holds a small WebView app with two flavours, **GGN Patient** and **GGN Rider**, that open the live demo in
app mode (`?app=patient` / `?app=rider`) with camera (QR scan, box photo), location and file upload support.
The GitHub Actions workflow `.github/workflows/android.yml` builds both APKs on every change under `android/` and
publishes them as a GitHub release.
