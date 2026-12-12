#!/bin/bash
# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
# Chameleon site feed (v2.11): the site's own data service (calls, ranking, known traders) as a service that starts on boot.
#
#   sudo bash server/feed/install.sh        (server/install.sh runs it for you)
#
# Settings live in /etc/chameleon/site.env (owner-only). The first time it asks for the site address, a GMGN key and your own
# Solana node (each one optional). Run it again after an update: it keeps site.env and refreshes the service.
# It answers on 127.0.0.1:8790, where the Cloudflare route bot.<domain> points.
set -e
if [ "$(id -u)" -ne 0 ]; then echo "Run it with sudo: sudo bash server/feed/install.sh"; exit 1; fi
HERE="$(cd "$(dirname "$0")/../.." && pwd)"   # the repository
OWNER="${SUDO_USER:-root}"
ENV=/etc/chameleon/site.env
PORT=8790

need_node=1
if command -v node >/dev/null 2>&1; then
  major=$(node -e 'console.log(+process.versions.node.split(".")[0])' 2>/dev/null || echo 0)
  [ "$major" -ge 22 ] && need_node=0
fi
if [ $need_node -eq 1 ]; then
  echo "Installing Node 22..."
  apt-get update -qq; apt-get install -y -qq curl ca-certificates >/dev/null
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash - >/dev/null
  apt-get install -y -qq nodejs >/dev/null
fi

mkdir -p /etc/chameleon
umask 077
if [ -f "$ENV" ]; then
  echo "site feed: keeping $ENV"
else
  echo "The site's data service can use a GMGN key and your own Solana node (both optional, Enter to skip)."
  read -r -p "Site address (for example https://your-site.com): " SITE
  read -r -s -p "GMGN API key (typing is hidden): " GMGN; echo
  read -r -p "Your own Solana RPC (a Helius or QuickNode address): " SOLRPC
  { echo "CHAMELEON_URL=$SITE"; echo "GMGN_API_KEY=$GMGN"; echo "GMGN_PLAN=free"; echo "SOL_RPC=$SOLRPC"; } > "$ENV"
  chmod 600 "$ENV"
fi
# the site's GMGN proxy on this server is the one way to GMGN (one budget for the proxy, this service and every visitor)
if ! grep -q '^GMGN_PROXY=' "$ENV" && systemctl is-enabled chameleon-gmgn >/dev/null 2>&1; then echo "GMGN_PROXY=http://127.0.0.1:8788/gmgn" >> "$ENV"; fi
grep -q '^FEED_PORT=' "$ENV" || echo "FEED_PORT=$PORT" >> "$ENV"

cat > /etc/systemd/system/chameleon-feed.service <<UNIT
[Unit]
Description=Chameleon site feed (calls, ranking, known traders)
After=network-online.target
Wants=network-online.target

[Service]
User=$OWNER
WorkingDirectory=$HERE
EnvironmentFile=$ENV
ExecStart=$(command -v node) server/feed/feed.js
Restart=always
RestartSec=5
NoNewPrivileges=yes
PrivateTmp=yes
ProtectKernelTunables=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes

[Install]
WantedBy=multi-user.target
UNIT
chmod 644 /etc/systemd/system/chameleon-feed.service
chown -R "$OWNER" "$HERE"
systemctl daemon-reload
systemctl enable chameleon-feed >/dev/null 2>&1 || true
systemctl restart chameleon-feed
for i in 1 2 3 4 5 6 7 8 9 10; do
  sleep 2
  if curl -s -m 5 -o /dev/null "http://127.0.0.1:$PORT/health" 2>/dev/null; then echo "site feed: running on port $PORT (the site reaches it as bot.<domain>)"; exit 0; fi
done
if systemctl is-active --quiet chameleon-feed; then echo "site feed: started, answering in a minute (check: curl http://127.0.0.1:$PORT/health)"; exit 0; fi
echo "site feed: did not start. The last lines of its log:"
journalctl -u chameleon-feed -n 20 --no-pager
exit 1
