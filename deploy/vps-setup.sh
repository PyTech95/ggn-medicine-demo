#!/usr/bin/env bash
# Install or update Swansetu on an Ubuntu/Debian VPS that may already host other sites.
# Runs the app with Python + systemd on a private port and puts it behind the server's existing nginx
# (installs nginx only if nothing serves port 80). Other sites are not touched.
#
#   sudo bash vps-setup.sh swansetu.com [demo|prod] [port]
#   CERT_EMAIL=you@example.com sudo -E bash vps-setup.sh swansetu.com demo   # also gets the HTTPS certificate
#
# Re-running it updates the code and keeps the data and settings.
set -euo pipefail

DOMAIN="${1:?usage: vps-setup.sh <domain> [demo|prod] [port]}"
MODE="${2:-demo}"
PORT="${3:-8010}"
APP=/var/www/swansetu
REPO=https://github.com/PyTech95/ggn-medicine-demo.git
BRANCH=v2
SVC=swansetu

say() { printf '\n== %s\n' "$*"; }
[ "$(id -u)" = 0 ] || { echo "Run as root (sudo)."; exit 1; }

say "Server"
. /etc/os-release && echo "$PRETTY_NAME, $(nproc) CPU, $(free -m | awk '/Mem/{print $2}') MB RAM, $(df -h / | awk 'NR==2{print $4}') free"
ME=$(hostname -I | tr ' ' '\n' | grep -E '^[0-9.]+$' | head -1)
echo "IP: $ME"

say "Port $PORT"
if ss -ltnH "sport = :$PORT" | grep -q . && ! systemctl is-active --quiet "$SVC"; then
  echo "Port $PORT is used by another program. Run again with a free port, e.g.: bash vps-setup.sh $DOMAIN $MODE 8020"
  ss -ltnp "sport = :$PORT"; exit 1
fi
echo "free (or already Swansetu)"

say "Web server on port 80"
WEB=none
if systemctl is-active --quiet nginx; then WEB=nginx
elif systemctl is-active --quiet apache2; then WEB=apache2
elif systemctl is-active --quiet caddy; then WEB=caddy
elif ss -ltnH 'sport = :80' | grep -q .; then WEB=other
fi
echo "$WEB"
ss -ltnp 'sport = :80' || true
if [ "$WEB" = apache2 ] || [ "$WEB" = caddy ] || [ "$WEB" = other ]; then
  echo "Port 80 is served by $WEB, not nginx. Stopping here so nothing breaks; add a reverse proxy to 127.0.0.1:$PORT by hand."
  exit 1
fi

say "Packages"
export DEBIAN_FRONTEND=noninteractive
NEED=""
for p in git python3-venv python3-pip curl openssl; do dpkg -s "$p" >/dev/null 2>&1 || NEED="$NEED $p"; done
[ "$WEB" = none ] && NEED="$NEED nginx"
dpkg -s certbot >/dev/null 2>&1 || NEED="$NEED certbot python3-certbot-nginx"
dpkg -s python3-certbot-nginx >/dev/null 2>&1 || NEED="$NEED python3-certbot-nginx"
if [ -n "$NEED" ]; then apt-get update -qq && apt-get install -y -qq $NEED; fi
python3 --version
[ "$WEB" = none ] && systemctl enable --now nginx && WEB=nginx

say "Code ($BRANCH)"
id -u swansetu >/dev/null 2>&1 || useradd --system --home "$APP" --shell /usr/sbin/nologin swansetu
G() { git -c safe.directory="$APP" -C "$APP" "$@"; }   # the folder belongs to the swansetu user
if [ -d "$APP/.git" ]; then
  G fetch -q origin "$BRANCH" && G reset -q --hard "origin/$BRANCH"
else
  mkdir -p "$(dirname "$APP")" && git clone -q -b "$BRANCH" "$REPO" "$APP"
fi
G log --oneline -1
python3 -m venv "$APP/.venv"
"$APP/.venv/bin/pip" install -q --upgrade pip
"$APP/.venv/bin/pip" install -q -r "$APP/requirements.txt"
mkdir -p "$APP/data"

say "Settings ($APP/.env)"
if [ ! -f "$APP/.env" ]; then
  DM=1; [ "$MODE" = prod ] && DM=0
  cat > "$APP/.env" <<EOF
DEMO_MODE=$DM
SHOW_DUMMY_OTP=$DM
PUBLIC_URL=https://$DOMAIN
APP_SECRET=$(openssl rand -hex 32)
DATA_DIR=$APP/data
SUPPORT_EMAIL=support@$DOMAIN
# Email: fill these in, then: systemctl restart swansetu
SMTP_HOST=
SMTP_PORT=587
SMTP_SECURITY=starttls
SMTP_USER=
SMTP_PASS=
MAIL_FROM=Swansetu <no-reply@$DOMAIN>
# Production first admin (DEMO_MODE=0): ADMIN_PHONE=, ADMIN_EMAIL=
EOF
  echo "created (mode: $MODE)"
else
  sed -i "s#^PUBLIC_URL=.*#PUBLIC_URL=https://$DOMAIN#" "$APP/.env"
  echo "kept existing settings"
fi
chmod 600 "$APP/.env"
chown -R swansetu:swansetu "$APP"

say "Service"
cat > /etc/systemd/system/$SVC.service <<EOF
[Unit]
Description=Swansetu web app ($DOMAIN)
After=network.target

[Service]
User=swansetu
WorkingDirectory=$APP
EnvironmentFile=$APP/.env
ExecStart=$APP/.venv/bin/uvicorn app:app --host 127.0.0.1 --port $PORT --proxy-headers --forwarded-allow-ips 127.0.0.1
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable -q "$SVC"
systemctl restart "$SVC"
for i in $(seq 1 30); do curl -fsS "http://127.0.0.1:$PORT/healthz" >/dev/null 2>&1 && break; sleep 1; done
curl -fsS "http://127.0.0.1:$PORT/healthz" && echo " ← app is running" || { journalctl -u "$SVC" -n 40 --no-pager; exit 1; }

say "nginx site for $DOMAIN"
if [ -d /etc/nginx/sites-available ]; then CONF=/etc/nginx/sites-available/$SVC.conf; else CONF=/etc/nginx/conf.d/$SVC.conf; fi
if ! grep -q "listen 443" "$CONF" 2>/dev/null; then   # certbot adds the 443 part; don't overwrite it on re-runs
cat > "$CONF" <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name $DOMAIN www.$DOMAIN;
    client_max_body_size 20m;

    location / {
        proxy_pass http://127.0.0.1:$PORT;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 60s;
    }
}
EOF
fi
[ -d /etc/nginx/sites-enabled ] && ln -sf "$CONF" /etc/nginx/sites-enabled/$SVC.conf
nginx -t && systemctl reload nginx
curl -fsS -H "Host: $DOMAIN" http://127.0.0.1/healthz && echo " ← nginx serves $DOMAIN"

say "DNS"
for h in "$DOMAIN" "www.$DOMAIN"; do echo "$h → $(getent ahostsv4 "$h" | awk '{print $1}' | sort -u | tr '\n' ' ')"; done

say "HTTPS certificate"
if grep -q "listen 443" "$CONF"; then
  echo "already has a certificate"
elif [ -n "${CERT_EMAIL:-}" ]; then
  NAMES="-d $DOMAIN"
  getent ahostsv4 "www.$DOMAIN" | grep -q "$ME" && NAMES="$NAMES -d www.$DOMAIN"
  if getent ahostsv4 "$DOMAIN" | grep -q "$ME"; then
    certbot --nginx $NAMES --non-interactive --agree-tos -m "$CERT_EMAIL" --redirect
  else
    echo "$DOMAIN does not point to $ME yet. When it does, run: CERT_EMAIL=$CERT_EMAIL bash $0 $DOMAIN $MODE $PORT"
  fi
else
  echo "Skipped: run again with CERT_EMAIL=... to get the free Let's Encrypt certificate."
fi

say "Done"
echo "Site:    http://$DOMAIN  (https once the certificate is issued)"
echo "Logs:    journalctl -u $SVC -f"
echo "Update:  bash $APP/deploy/vps-setup.sh $DOMAIN $MODE $PORT"
