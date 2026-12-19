#!/usr/bin/env bash
# Switch Swansetu on this server from the demo to production (real launch). Run as root:
#
#   ADMIN_NAME="Name" ADMIN_PHONE=98xxxxxxxx ADMIN_EMAIL=you@example.com \
#   SUPPORT_PHONE="+91 98xxxxxxxx" SUPPORT_EMAIL=support@swansetu.com \
#   SMTP_HOST=smtp.gmail.com SMTP_PORT=587 SMTP_USER=you@example.com MAIL_FROM="Swansetu <you@example.com>" \
#   REVIEW_PHONE=9000000001 \
#   bash /var/www/swansetu/deploy/go-live.sh
#
# What it does
#  1. Backs up the demo database, uploads and settings to /root/swansetu-backups/ (nothing is deleted).
#  2. Sets production settings: no demo logins, no code on screen, no sample labs, real support contacts, email.
#     It asks for the email (SMTP) password itself; type it in, it is not shown.
#  3. Starts a fresh, empty database (only when the server is still in demo mode; a production database is never
#     replaced), makes the Super Admin and asks you to type its password.
#  4. Makes the store reviewer's patient login (fixed code, printed at the end), sends a test email, checks the site.
#
# Back to the demo: see the restore lines printed at the end.
set -euo pipefail

APP=/var/www/swansetu
ENVF=$APP/.env
SVC=swansetu
say() { printf '\n== %s\n' "$*"; }
[ "$(id -u)" = 0 ] || { echo "Run as root (sudo)."; exit 1; }
[ -f "$ENVF" ] || { echo "$ENVF not found. Install first with deploy/vps-setup.sh."; exit 1; }
: "${ADMIN_NAME:?set ADMIN_NAME}" "${ADMIN_PHONE:?set ADMIN_PHONE}"

getv() { grep -E "^$1=" "$ENVF" | tail -1 | cut -d= -f2- || true; }
setv() {   # set KEY=VALUE in .env (value written as given; no secrets are printed)
  local k=$1
  V="$2" python3 - "$ENVF" "$k" <<'PY'
import os, sys, re
path, k = sys.argv[1:3]
v = os.environ["V"].replace("\n", " ").strip()
lines = open(path).read().splitlines()
out, done = [], False
for ln in lines:
    if re.match(rf"^{re.escape(k)}=", ln):
        if not done:
            out.append(f"{k}={v}"); done = True
        continue
    out.append(ln)
if not done:
    out.append(f"{k}={v}")
open(path, "w").write("\n".join(out) + "\n")
PY
}
run_app() { sudo -u swansetu ENV_FILE="$ENVF" bash -c "cd '$APP' && .venv/bin/python -m core.manage $*"; }

WAS_DEMO=$(getv DEMO_MODE); [ "$WAS_DEMO" = 0 ] && WAS_DEMO=0 || WAS_DEMO=1
STAMP=$(date +%Y%m%d-%H%M)
BK=/root/swansetu-backups/$STAMP
say "Backup to $BK"
mkdir -p "$BK"; chmod 700 /root/swansetu-backups "$BK"
cp -a "$ENVF" "$BK/env"
systemctl stop "$SVC"
[ -d "$APP/data" ] && tar -C "$APP" -czf "$BK/data.tar.gz" data
ls -la "$BK"

say "Production settings"
setv DEMO_MODE 0
setv SHOW_DUMMY_OTP 0
setv SEED_CATALOG 0
setv ADMIN_NAME "$ADMIN_NAME"
setv ADMIN_PHONE "$ADMIN_PHONE"
[ -n "${ADMIN_EMAIL:-}" ] && setv ADMIN_EMAIL "$ADMIN_EMAIL" && setv ADMIN_EMAILS "$ADMIN_EMAIL"
[ -n "${SUPPORT_PHONE:-}" ] && setv SUPPORT_PHONE "$SUPPORT_PHONE"
[ -n "${SUPPORT_EMAIL:-}" ] && setv SUPPORT_EMAIL "$SUPPORT_EMAIL" && setv MAIL_REPLY_TO "$SUPPORT_EMAIL"
if [ -n "${SMTP_HOST:-}" ]; then
  setv SMTP_HOST "$SMTP_HOST"; setv SMTP_PORT "${SMTP_PORT:-587}"
  setv SMTP_SECURITY "$([ "${SMTP_PORT:-587}" = 465 ] && echo ssl || echo starttls)"
  setv SMTP_USER "${SMTP_USER:?set SMTP_USER}"; setv MAIL_FROM "${MAIL_FROM:-$SMTP_USER}"
  if [ -z "$(getv SMTP_PASS)" ] || [ "${NEW_SMTP_PASS:-0}" = 1 ]; then
    read -r -s -p "Email (SMTP) password for $SMTP_USER, not shown: " SP; echo
    [ -n "$SP" ] && setv SMTP_PASS "$SP"; unset SP
  fi
fi
if [ -n "${REVIEW_PHONE:-}" ]; then
  setv TEST_OTP_PHONES "$REVIEW_PHONE"
  [ -z "$(getv TEST_OTP)" ] && setv TEST_OTP "$(python3 -c 'import secrets;print(f"{secrets.randbelow(900000)+100000}")')"
fi
chmod 600 "$ENVF"; chown swansetu:swansetu "$ENVF"
grep -E '^(DEMO_MODE|SHOW_DUMMY_OTP|SEED_CATALOG|PUBLIC_URL|ADMIN_NAME|ADMIN_PHONE|ADMIN_EMAIL|SUPPORT_PHONE|SUPPORT_EMAIL|SMTP_HOST|SMTP_PORT|SMTP_USER|MAIL_FROM|TEST_OTP_PHONES)=' "$ENVF"
echo "SMTP_PASS is $( [ -n "$(getv SMTP_PASS)" ] && echo set || echo empty ), APP_SECRET is $( [ -n "$(getv APP_SECRET)" ] && echo set || echo MISSING )"
[ -n "$(getv APP_SECRET)" ] || setv APP_SECRET "$(openssl rand -hex 32)"

say "Database"
if [ "$WAS_DEMO" = 1 ]; then
  mkdir -p "$BK/old-data" && mv "$APP"/data/* "$BK/old-data/" 2>/dev/null || true
  mkdir -p "$APP/data/uploads"; chown -R swansetu:swansetu "$APP/data"
  echo "Demo data moved to $BK/old-data; starting a fresh production database."
else
  echo "Already in production: the database is kept as it is."
fi
systemctl start "$SVC"
PORT=$(grep -oE -- '--port [0-9]+' /etc/systemd/system/$SVC.service | awk '{print $2}')
for i in $(seq 1 30); do curl -fsS "http://127.0.0.1:$PORT/healthz" >/dev/null 2>&1 && break; sleep 1; done
curl -fsS "http://127.0.0.1:$PORT/healthz" >/dev/null && echo "app is running" || { journalctl -u "$SVC" -n 40 --no-pager; exit 1; }

say "Super Admin (type the password when asked)"
run_app admin --name "'$ADMIN_NAME'" --phone "$ADMIN_PHONE" ${ADMIN_EMAIL:+--email "$ADMIN_EMAIL"}

if [ -n "${REVIEW_PHONE:-}" ]; then
  say "Store reviewer login"
  run_app reviewer --phone "$REVIEW_PHONE"
fi

if [ -n "$(getv SMTP_HOST)" ] && [ -n "${ADMIN_EMAIL:-}" ]; then
  say "Test email to $ADMIN_EMAIL"
  run_app test-email --to "$ADMIN_EMAIL" || echo "!! Email did not send. Patients cannot get login codes until it works."
fi

say "Checks"
systemctl restart "$SVC"; sleep 3
DOM=$(getv PUBLIC_URL)
for u in / /app /admin /signup /api/config; do printf '%-12s %s\n' "$u" "$(curl -s -o /dev/null -w '%{http_code}' "$DOM$u")"; done
curl -s "$DOM/api/config" | python3 -c 'import sys,json;d=json.load(sys.stdin);print("demo:",d["demo"],"· pay:",d.get("pay"),"· email:",d["integrations"]["email"],"· code on screen:",d["integrations"]["dummy_otp"])'
for s in bill4pe.com tonyoga.com; do printf '%-12s %s\n' "$s" "$(curl -s -o /dev/null -w '%{http_code}' https://$s/)"; done
run_app status

say "Done"
echo "Staff log in at $DOM/admin (User ID $ADMIN_PHONE${ADMIN_EMAIL:+ or $ADMIN_EMAIL})."
[ -n "${REVIEW_PHONE:-}" ] && echo "Store reviewer: mobile $REVIEW_PHONE, code $(getv TEST_OTP) (Log in → Mobile and OTP)."
echo "Backup: $BK"
echo "Back to the demo if ever needed:"
echo "  systemctl stop $SVC && rm -rf $APP/data && tar -C $APP -xzf $BK/data.tar.gz && cp $BK/env $ENVF && chown -R swansetu:swansetu $APP && systemctl start $SVC"
