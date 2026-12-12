#!/bin/bash
# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
# |CHAMELEON> server side in one command: the site's data service and its GMGN proxy, as services that start on boot and restart on
# failure, plus (optionally) the Cloudflare Tunnel that puts them on your domain. Ubuntu 22.04 / 24.04, run as root.
#
#   git clone https://github.com/shmidtqq65/chameleonscope && sudo bash chameleonscope/server/install.sh
#
#   chameleon-feed   the data service (server/feed/feed.js, port 8790): the call journal, the Smart Tracking ranking and the registry
#                    of known traders that every visitor's page shows (GET /calls.json, /board.json, /known.json)
#   chameleon-gmgn   the GMGN OpenAPI proxy (server/gmgn_proxy.py, port 8788), when you give it a GMGN key: the key stays on the
#                    server, every answer is cached, one rate-limit budget for the whole site
#   cloudflared      the Cloudflare Tunnel, when you paste the token Cloudflare gives you
# Settings live in /etc/chameleon/site.env (owner-only). Safe to run again after a git pull: answers already given are kept.
set -e
if [ "$(id -u)" -ne 0 ]; then echo "Run it as root: sudo bash server/install.sh"; exit 1; fi
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OWNER="${SUDO_USER:-root}"
ENV=/etc/chameleon/site.env
say() { printf '\n== %s\n' "$*"; }

say "Packages"
apt-get update -qq
apt-get install -y -qq curl ca-certificates python3 >/dev/null
if ! command -v node >/dev/null 2>&1 || [ "$(node -e 'console.log(+process.versions.node.split(".")[0])' 2>/dev/null || echo 0)" -lt 22 ]; then
  echo "Installing Node 22..."
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash - >/dev/null
  apt-get install -y -qq nodejs >/dev/null
fi
echo "Node $(node -v), Python $(python3 --version 2>&1 | cut -d' ' -f2)"

# a small server (1 GB) runs everything, but with no swap a burst can kill a process: give it 2 GB of swap once
if [ "$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)" -lt 2500 ] && [ "$(swapon --show --noheadings | wc -l)" -eq 0 ]; then
  echo "Adding 2 GB of swap..."
  if fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile; then
    grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
  fi
fi

say "The data service (calls, ranking, known traders)"
frc=0; bash "$HERE/server/feed/install.sh" || frc=$?
set +e; . "$ENV" 2>/dev/null; set -e
DOMAIN="$(printf '%s' "${CHAMELEON_URL:-}" | sed -E 's#^https?://##; s#/.*$##; s#^www\.##')"

say "GMGN proxy"
if [ -z "${GMGN_API_KEY:-}" ] && [ -t 0 ]; then
  read -r -s -p "GMGN API key (optional, typing is hidden, Enter to skip): " NEWKEY; echo
  NEWKEY="$(printf '%s' "$NEWKEY" | tr -d '[:space:]')"
  if [ -n "$NEWKEY" ]; then
    ( umask 077; { grep -v '^GMGN_API_KEY=' "$ENV" || true; echo "GMGN_API_KEY=$NEWKEY"; } > "$ENV.new" ) && cat "$ENV.new" > "$ENV" && rm -f "$ENV.new"
    grep -q '^GMGN_PLAN=' "$ENV" || echo "GMGN_PLAN=free" >> "$ENV"
    GMGN_API_KEY="$NEWKEY"
  fi
fi
if [ -n "${GMGN_API_KEY:-}" ]; then
  [ -n "$DOMAIN" ] && ! grep -q '^ALLOWED_ORIGIN=' "$ENV" && echo "ALLOWED_ORIGIN=https://$DOMAIN" >> "$ENV"   # browsers on other sites get no answer
  cat > /etc/systemd/system/chameleon-gmgn.service <<UNIT
[Unit]
Description=Chameleon GMGN proxy
After=network-online.target
Wants=network-online.target

[Service]
User=$OWNER
WorkingDirectory=$HERE/server
EnvironmentFile=$ENV
ExecStart=$(command -v python3) $HERE/server/gmgn_proxy.py 8788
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
  systemctl daemon-reload; systemctl enable chameleon-gmgn >/dev/null 2>&1 || true; systemctl restart chameleon-gmgn
  echo "running on port 8788 (the site reaches it as api.<your domain>/gmgn)"
  if ! grep -q '^GMGN_PROXY=' "$ENV"; then   # the data service reads GMGN through the same proxy: one budget, one cache
    echo "GMGN_PROXY=http://127.0.0.1:8788/gmgn" >> "$ENV"; systemctl restart chameleon-feed 2>/dev/null || true
  fi
else
  echo "skipped: no GMGN key. Add GMGN_API_KEY=... to $ENV and run this script again."
fi

say "Cloudflare Tunnel"
if systemctl list-unit-files 2>/dev/null | grep -q '^cloudflared.service'; then
  echo "already installed: $(systemctl is-active cloudflared)"
elif [ -t 0 ]; then
  echo "In Cloudflare: Networking > Tunnels > Create a tunnel (Cloudflared), then copy the one-line command that ends with a long token:"
  echo "  sudo cloudflared service install eyJ..."
  read -r -p "Paste that line (or only its token; Enter to skip): " TCMD
  TOKEN="$(printf '%s' "$TCMD" | sed -E 's/.*install[[:space:]]+//' | tr -d '[:space:]')"
  if [ -n "$TOKEN" ]; then
    if ! command -v cloudflared >/dev/null 2>&1; then
      pkg=cloudflared-linux-amd64.deb; [ "$(uname -m)" = "aarch64" ] && pkg=cloudflared-linux-arm64.deb
      curl -fsSL -o /tmp/cloudflared.deb "https://github.com/cloudflare/cloudflared/releases/latest/download/$pkg" && dpkg -i /tmp/cloudflared.deb >/dev/null
    fi
    cloudflared service install "$TOKEN"; systemctl enable cloudflared >/dev/null 2>&1 || true; systemctl restart cloudflared || true
  fi
fi

say "Done"
for s in chameleon-feed chameleon-gmgn cloudflared; do printf '  %-16s %s\n' "$s" "$(systemctl is-active "$s" 2>/dev/null || echo 'not installed')"; done
cat <<TXT

In Cloudflare (your tunnel > Routes > Add route > Published application), point two names of your domain at this server:
  bot.<your domain>  ->  http://localhost:8790   (the data service: calls, ranking, known traders)
  api.<your domain>  ->  http://localhost:8788   (GMGN data for every visitor)
Then set SITE.domain in src/app_core.js to your domain and build the page again (python3 build.py).
Logs: journalctl -u chameleon-feed -f        Settings: sudo nano $ENV (restart the services after editing)
TXT
[ $frc -eq 0 ] || exit $frc
