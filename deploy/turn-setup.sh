#!/usr/bin/env bash
# Voice-call relay (TURN) for Swansetu's in-app calls, on the same VPS. Run as root:
#
#   bash /var/www/swansetu/deploy/turn-setup.sh swansetu.com
#
# Calls go phone-to-phone when they can; on mobile networks that block that, audio goes through this relay.
# Installs coturn with a shared secret (short-lived passwords made by the app), listens on 3478 (UDP and TCP) and
# relays on UDP 49160-49200. It refuses to relay to private addresses, so it cannot reach other services on this
# server or network. Other sites on the server are not touched.
set -euo pipefail
DOMAIN="${1:?usage: turn-setup.sh <domain>}"
APP=/var/www/swansetu
ENVF=$APP/.env
[ "$(id -u)" = 0 ] || { echo "Run as root."; exit 1; }
[ -f "$ENVF" ] || { echo "$ENVF not found"; exit 1; }
say() { printf '\n== %s\n' "$*"; }

say "Port 3478"
if ss -lntuH 'sport = :3478' | grep -q . && ! systemctl is-active --quiet coturn; then
  echo "Port 3478 is used by another program; stopping so nothing breaks."; ss -lntup 'sport = :3478'; exit 1
fi

say "coturn"
dpkg -s coturn >/dev/null 2>&1 || { apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq coturn; }
SECRET=$(grep -E '^TURN_SECRET=' "$ENVF" | cut -d= -f2- || true)
[ -n "$SECRET" ] || SECRET=$(openssl rand -hex 32)
IP=$(curl -fsS4 --max-time 5 https://api.ipify.org || hostname -I | awk '{print $1}')
[ -f /etc/turnserver.conf ] && [ ! -f /etc/turnserver.conf.before-swansetu ] && cp /etc/turnserver.conf /etc/turnserver.conf.before-swansetu
cat > /etc/turnserver.conf <<EOF
# Swansetu in-app calls (written by deploy/turn-setup.sh)
listening-port=3478
external-ip=$IP
min-port=49160
max-port=49200
realm=$DOMAIN
use-auth-secret
static-auth-secret=$SECRET
fingerprint
no-cli
no-multicast-peers
no-tlsv1
no-tlsv1_1
stale-nonce=600
user-quota=12
total-quota=120
max-bps=96000
# never relay into private or local networks
denied-peer-ip=0.0.0.0-0.255.255.255
denied-peer-ip=10.0.0.0-10.255.255.255
denied-peer-ip=100.64.0.0-100.127.255.255
denied-peer-ip=127.0.0.0-127.255.255.255
denied-peer-ip=169.254.0.0-169.254.255.255
denied-peer-ip=172.16.0.0-172.31.255.255
denied-peer-ip=192.168.0.0-192.168.255.255
denied-peer-ip=::1
denied-peer-ip=fc00::-fdff:ffff:ffff:ffff:ffff:ffff:ffff:ffff
denied-peer-ip=fe80::-febf:ffff:ffff:ffff:ffff:ffff:ffff:ffff
log-file=syslog
simple-log
EOF
chmod 640 /etc/turnserver.conf; chgrp turnserver /etc/turnserver.conf 2>/dev/null || true
[ -f /etc/default/coturn ] && sed -i 's/^#\?TURNSERVER_ENABLED=.*/TURNSERVER_ENABLED=1/' /etc/default/coturn
systemctl enable -q coturn
systemctl restart coturn
sleep 1
systemctl is-active coturn && ss -lntuH 'sport = :3478'

say "Firewall"
if command -v ufw >/dev/null && ufw status | grep -q "Status: active"; then
  ufw allow 3478/udp && ufw allow 3478/tcp && ufw allow 49160:49200/udp
else
  echo "ufw is not active; if the Hostinger firewall is on, allow 3478 UDP+TCP and 49160-49200 UDP there."
fi

say "App settings"
python3 - "$ENVF" "$DOMAIN" <<'PY'
import os, re, sys
path, dom = sys.argv[1:3]
secret = open("/etc/turnserver.conf").read().split("static-auth-secret=")[1].split()[0]
want = {"TURN_URLS": f"turn:{dom}:3478?transport=udp,turn:{dom}:3478?transport=tcp", "TURN_SECRET": secret}
lines = open(path).read().splitlines()
out = [l for l in lines if not re.match(r"^(TURN_URLS|TURN_SECRET)=", l)]
out += [f"{k}={v}" for k, v in want.items()]
open(path, "w").write("\n".join(out) + "\n")
PY
chown swansetu:swansetu "$ENVF"; chmod 600 "$ENVF"
systemctl restart swansetu
sleep 2
grep -E '^TURN_URLS=' "$ENVF"; echo "TURN_SECRET is set"
curl -fsS http://127.0.0.1:$(grep -oE -- '--port [0-9]+' /etc/systemd/system/swansetu.service | awk '{print $2}')/healthz && echo " ← app is running"
