#!/bin/bash
# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
# Chameleon site: every automated check in one go.
#   bash test_all.sh          all the suites (site, live domain, the site's data service, GMGN proxy and source; the Cloudflare worker and
#                             the Valley game when their files are here), about 12 minutes
#   bash test_all.sh quick    the site suite, the live-domain suite and the GMGN proxy suite, about 4 minutes
# Needs: node 22+, python3 with playwright (pip3 install playwright && python3 -m playwright install chromium).
# Each suite writes its full output to logs/<suite>.log; the summary at the end names what failed.
cd "$(dirname "$0")" || exit 1
mkdir -p logs
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

fail=0; ran=0; results=()

need() { command -v "$1" >/dev/null 2>&1 || { echo "missing: $1 ($2)"; exit 1; }; }
need node "install from https://nodejs.org, LTS"
need python3 "macOS: xcode-select --install, or python.org"
python3 -c "import playwright" 2>/dev/null || { echo "missing: playwright (run: pip3 install playwright && python3 -m playwright install chromium)"; exit 1; }
[ "$(node -e 'console.log(+process.versions.node.split(".")[0])')" -ge 22 ] || { echo "node 22 or newer is needed, you have $(node -v)"; exit 1; }

cleanup() {
  pkill -f "^python3 mock/server.py" 2>/dev/null
  pkill -f "server/feed/feed.js" 2>/dev/null
  pkill -f "server/valley/server.mjs" 2>/dev/null
}

run() { # run <name> <expected line> <command...>
  local name="$1" expect="$2"; shift 2
  cleanup; sleep 1
  ran=$((ran + 1))
  printf '%-10s running... ' "$name"
  local start=$(date +%s)
  "$@" > "logs/$name.log" 2>&1
  local code=$? took=$(( $(date +%s) - start ))
  if [ $code -eq 0 ] && grep -q "$expect" "logs/$name.log" && ! grep -q "correct: False" "logs/$name.log"; then
    echo "ok (${took}s)"; results+=("ok    $name")
  else
    echo "FAILED (${took}s), see logs/$name.log"; fail=$((fail + 1)); results+=("FAIL  $name")
    grep -n "correct: False\|^fail\|Error\|Traceback\|AssertionError" "logs/$name.log" | head -12 | sed 's/^/    /'
  fi
}

echo "Chameleon checks, $(date '+%Y-%m-%d %H:%M')"
python3 build.py > logs/build.log 2>&1 || { echo "build failed, see logs/build.log"; tail -5 logs/build.log; exit 1; }
echo "build      ok ($(tail -1 logs/build.log))"

run site    "correct: True" python3 mock/test.py
run live    "all site checks passed"    python3 mock/test_site.py   # v1.40: the page as served from the domain (own GMGN proxy found, setup cards hidden)
[ -f mock/test_worker.mjs ] && run worker  "worker: all"               node mock/test_worker.mjs   # v1.43: the site's Cloudflare script: the NFT preview API answers closed and read-only
[ -f mock/test_valley.py ] && [ -f valley/web/index.html ] && run valley  "all valley checks passed"  python3 mock/test_valley.py # v2.00: Chameleon Valley Online: the game server and page, wallets, 100 places, walkers, the site's Valley tab
run proxy   "all proxy checks passed"   python3 mock/test_proxy_cors.py # v2.10: the GMGN proxy answers a browser with one origin (a list in ALLOWED_ORIGIN broke GMGN on the site)
if [ "$1" != "quick" ]; then
  run feed    "all feed checks passed"    python3 mock/test_feed.py   # v2.11: the site's own data service: calls, ranking, known traders, cached answers, a restart
  run gmgn    "all GMGN checks passed"    python3 mock/test_gmgn.py
fi
cleanup

echo
echo "summary: $((ran - fail)) of $ran suites passed"
printf '  %s\n' "${results[@]}"
[ $fail -eq 0 ]
