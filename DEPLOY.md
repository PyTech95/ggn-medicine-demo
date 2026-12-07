# Going live: domain, hosting, email and apps

This is the launch checklist for Swansetu on your own domain. Nothing here needs code changes; everything is set in
the hosting dashboard, the domain's DNS and GitHub.

## 1. Choose where it runs

**Option A, Render (recommended; least maintenance).** Render → New → Blueprint → this repository, branch `v2`. The
`render.yaml` creates the `swansetu` web service on the Starter plan with a 1 GB persistent disk at `/data`, so data
survives restarts and the site never sleeps. Render shows the monthly price before you confirm. Then type the secret
values into Render → swansetu → Environment (see section 3).

**Option B, your own server (VPS).** Any Linux server with Docker:

```bash
git clone -b v2 https://github.com/PyTech95/ggn-medicine-demo.git swansetu && cd swansetu
cp .env.example .env && nano .env          # fill in section 3
DOMAIN=swansetu.in docker compose -f deploy/docker-compose.yml up -d --build
```

Caddy gets the HTTPS certificate by itself once the domain points to the server. Run `deploy/backup.sh` daily from cron
to keep 14 days of database and upload backups.

## 2. Point the domain (GoDaddy)

Log in to GoDaddy yourself → My Products → your domain → DNS. Then:

| Type | Name | Value (Render) | Value (own server) | TTL |
| --- | --- | --- | --- | --- |
| A | @ | 216.24.57.1 | your server's IP | 1/2 hour |
| CNAME | www | swansetu.onrender.com (the service's own onrender.com name) | — (use an A record for `www` to the server IP) | 1 hour |

- Delete any other `A` record on `@` (for example GoDaddy's "Parked" or "WebsiteBuilder" record) and any `AAAA`
  record. Extra `@` records are the most common reason Render keeps saying "DNS update needed".
- On Render: swansetu → Settings → Custom Domains → add `swansetu.in` (Render adds `www` as a redirect). It verifies
  the records and issues the certificate, usually within an hour.
- Set `PUBLIC_URL=https://swansetu.in` (your domain) so email links and the sitemap use it.

## 3. Environment values

All variables are listed in `.env.example`. The ones to set before launch:

| Variable | Value |
| --- | --- |
| `DEMO_MODE` | `0` |
| `PUBLIC_URL` | `https://your-domain` |
| `APP_SECRET` | a long random string (Render generates one); never change it afterwards |
| `ADMIN_PHONE`, `ADMIN_EMAIL`, `ADMIN_NAME` | the first Super Admin; log in at `/app` with this email or mobile |
| `SUPPORT_PHONE`, `SUPPORT_EMAIL`, `BRAND_COMPANY` | shown on the website, emails and receipts |
| `SMTP_*`, `MAIL_FROM` | email account, below |

### Email (SMTP)

Use a mailbox on your own domain so emails don't land in spam, for example `no-reply@your-domain`.

| Provider | SMTP_HOST | SMTP_PORT | SMTP_SECURITY | SMTP_USER / SMTP_PASS |
| --- | --- | --- | --- | --- |
| Google Workspace | smtp.gmail.com | 587 | starttls | full address / an App Password (needs 2-step verification) |
| Microsoft 365 (incl. GoDaddy's Microsoft email) | smtp.office365.com | 587 | starttls | full address / mailbox password (SMTP AUTH must be on for the mailbox) |
| GoDaddy Professional Email | smtpout.secureserver.net | 465 | ssl | full address / mailbox password |
| Brevo (free tier, good delivery) | smtp-relay.brevo.com | 587 | starttls | Brevo login / SMTP key |

Add the SPF, DKIM and DMARC records your email provider gives you in the same GoDaddy DNS page. Then open
Admin → Settings → Email → **Send test email**. The mail log on that page shows every email the system sends, with
a preview.

SMS stays dummy (logged only). To switch it on later: DLT registration, MSG91 templates, then `SMS_LIVE=1` with the
`MSG91_*` keys.

## 4. First login and real data

1. Open `https://your-domain/app`, log in with `ADMIN_EMAIL`. The code arrives by email.
2. Admin → Labs and partners: rename the sample labs to your real partner labs (or add new ones and pause the
   samples), set their email and login mobile. Add your partner pharmacies under Distributors and pharmacies, with
   "Partner pharmacy" ticked and the drug licence number.
3. Admin → Riders: add the 5 territory riders with mobile and email, each on their territory (T1–T5). Riders can also
   apply from the website and you approve them.
4. Admin → Staff: add operations and finance staff with their emails.
5. Admin → Settings: check fees, slot capacity and the reminder hour.
6. Read the Privacy, Terms and Refund pages with your legal adviser and adjust the company details.
7. Submit `https://your-domain/sitemap.xml` in Google Search Console.

## 5. Apps

**Android.** GitHub → Actions → Android APKs → Run workflow, `app_url` = `https://your-domain`. The release page gets
both APKs. For the Play Store, create an upload keystore once and add these repository secrets:
`ANDROID_KEYSTORE_BASE64` (the .jks file, base64), `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`,
`ANDROID_KEY_PASSWORD`. The same workflow then also builds signed `.aab` bundles. The Play listing needs the privacy
policy URL (`/privacy`) and the account deletion URL (`/delete-account`).

**iPhone.** Needs an Apple Developer account (paid yearly) and a Mac with Xcode:
`brew install xcodegen && cd ios && xcodegen && open Swansetu.xcodeproj`. In `project.yml` set `APP_BASE` to your
domain and `DEVELOPMENT_TEAM` to your Team ID, run `xcodegen` again, then Product → Archive → Distribute to App Store
Connect for each of the Patient and Rider schemes. GitHub Actions → iOS apps checks that both still build.

## 6. After launch

- Watch Admin → Live operations and Support daily; the alerts and support emails go to `ADMIN_EMAILS`.
- On Render, the disk has daily snapshots; on your own server keep `deploy/backup.sh` in cron.
- Payments: add the Razorpay keys and the webhook (`/api/webhooks/razorpay`) when the account is approved.
