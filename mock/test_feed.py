#!/usr/bin/env python3
"""v2.11: the site's own data service (server/feed/feed.js) against the stand-in data server: it makes the calls itself and publishes
the journal (/calls.json), the ranking (/board.json) and the registry of known traders (/known.json) for every visitor, builds each
answer at most every few seconds and gzips it once, keeps /health to this server, has no accounts and no Telegram, keeps its journal
across a restart (answering with it before the sources are back), and says what to do when another service holds its port.
Prints one line per check; 'FAIL' marks a broken one."""
import subprocess, sys, time, json, pathlib, os, urllib.request, urllib.error, tempfile, gzip, socket

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_PORT, FEED_PORT = 8894, 8895
fails = []
def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + (" | " + str(detail)[:300] if detail != "" else ""))
    if not ok: fails.append(name)
def req(path, headers=None):
    r = urllib.request.Request("http://127.0.0.1:%d%s" % (FEED_PORT, path), headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=10) as res:
            body = res.read(); return res.status, dict(res.headers), body
    except urllib.error.HTTPError as e: return e.code, dict(e.headers), e.read()
    except Exception as e: return None, {}, str(e).encode()
def js(path):
    st, h, b = req(path)
    try: return json.loads(b)
    except Exception: return {"status": st, "body": b[:120]}
def wait(fn, secs, step=1.0):
    t0 = time.time(); last = None
    while time.time() - t0 < secs:
        try:
            last = fn()
            if last: return last
        except Exception: pass
        time.sleep(step)
    return last

tmp = tempfile.mkdtemp()
data = subprocess.Popen([sys.executable, str(ROOT / "mock" / "server.py"), str(DATA_PORT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
env = dict(os.environ, TL_API="http://localhost:%d" % DATA_PORT, GMGN_PROXY="http://localhost:%d/proxy" % DATA_PORT, SOL_RPC="http://localhost:%d/solrpc" % DATA_PORT,
           FEED_PORT=str(FEED_PORT), FEED_CACHE=os.path.join(tmp, "engine_cache.json"), FEED_CALL_MIN_WATCH="4", FEED_BOARD_EVERY="1", FEED_GMGN_SLOW="1", FEED_RPC_RPS="40")
for k in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy", "TELEGRAM_BOT_TOKEN"): env.pop(k, None)
logp = os.path.join(tmp, "feed.log"); logf = open(logp, "w")
feed = subprocess.Popen(["node", str(ROOT / "server" / "feed" / "feed.js")], env=env, stdout=logf, stderr=subprocess.STDOUT)
procs = [data]
try:
    h = wait(lambda: (lambda x: x if x.get("booted") else None)(js("/health")), 60)
    check("it starts with no Telegram token, no accounts: /health answers here", isinstance(h, dict) and h.get("ok") and h.get("service") == "chameleon-feed", h)
    cj = wait(lambda: (lambda x: x if isinstance(x, dict) and len(x.get("list") or []) >= 1 else None)(js("/calls.json")), 120, 2)
    rec = (cj or {}).get("list", [{}])[0] if cj else {}
    check("it makes the calls itself: /calls.json has a call with the record the site reads", bool(cj) and all(k in rec for k in ("mc", "peakX", "status", "at", "symbol", "kind")), {"n": len((cj or {}).get("list") or []), "keys": list(rec.keys())[:14]})
    kj = wait(lambda: (lambda x: x if isinstance(x, dict) and len(x.get("wallets") or []) >= 3 else None)(js("/known.json")), 90, 2)
    check("it keeps the registry of known traders: /known.json has named wallets", bool(kj) and any(w.get("name") for w in kj.get("wallets", [])), {"wallets": len((kj or {}).get("wallets") or []), "trades": len((kj or {}).get("trades") or [])})
    bj = wait(lambda: (lambda x: x if isinstance(x, dict) and x.get("boards") else None)(js("/board.json")), 150, 3)
    check("it builds the Smart Tracking ranking: /board.json has boards with records", bool(bj) and any(any(w.get("stats") for w in b.get("wallets", [])) for b in bj["boards"].values()), {"boards": list((bj or {}).get("boards", {}).keys())})
    # the answers: one build every few seconds whatever the number of visitors, gzipped once
    s1, h1, b1 = req("/calls.json"); s2, h2, b2 = req("/calls.json")
    check("two visitors a moment apart get the same built answer", s1 == 200 and b1 == b2, (s1, len(b1), len(b2)))
    time.sleep(6); s3, h3, b3 = req("/calls.json")
    check("a few seconds later the answer is built again", s3 == 200 and json.loads(b3).get("at") != json.loads(b1).get("at"), (json.loads(b1).get("at"), json.loads(b3).get("at")))
    sg, hg, bg = req("/known.json", {"Accept-Encoding": "gzip"})
    ok_gz = sg == 200 and hg.get("Content-Encoding") == "gzip"
    try: unz = json.loads(gzip.decompress(bg)) if ok_gz else None
    except Exception: unz = None
    check("a large answer goes out gzipped for a browser that takes it", ok_gz and isinstance(unz, dict) and len(unz.get("wallets") or []) >= 3, (sg, hg.get("Content-Encoding"), len(bg)))
    check("every answer allows the site's pages (CORS *)", h1.get("Access-Control-Allow-Origin") == "*" and hg.get("Access-Control-Allow-Origin") == "*", (h1.get("Access-Control-Allow-Origin"), hg.get("Access-Control-Allow-Origin")))
    st_cf, _, _ = req("/health", {"cf-connecting-ip": "1.2.3.4"}); st_acc, _, _ = req("/account/rules"); st_post = None
    try: urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d/calls.json" % FEED_PORT, data=b"{}", method="POST"), timeout=5); st_post = 200
    except urllib.error.HTTPError as e: st_post = e.code
    check("/health never through the tunnel; no accounts; nothing but reading", st_cf == 404 and st_acc == 404 and st_post == 405, (st_cf, st_acc, st_post))
    hh = js("/health")
    check("/health counts what it serves and the node's gate", hh.get("served", {}).get("calls", 0) >= 3 and isinstance(hh.get("node"), dict) and hh["node"].get("asked", 0) > 0, {"served": hh.get("served"), "node": hh.get("node")})
    # another service on the port: the feed says so and stops
    env2 = dict(env, FEED_CACHE=os.path.join(tmp, "second.json")); log2 = os.path.join(tmp, "feed2.log")
    second = subprocess.run(["node", str(ROOT / "server" / "feed" / "feed.js")], env=env2, stdout=open(log2, "w"), stderr=subprocess.STDOUT, timeout=40)
    t2 = open(log2).read()
    check("a port already taken: it stops and says what to do", second.returncode == 3 and "another service has this port" in t2, (second.returncode, t2[-200:]))
    # a restart: the journal is written when the service stops, and answers at once on the next start
    n_before = len(js("/calls.json").get("list") or [])
    feed.terminate(); feed.wait(timeout=20)
    kept = json.load(open(os.path.join(tmp, "engine_cache.json")))
    check("on a stop the engine's storage is written (the journal among it)", any("call" in k.lower() for k in kept.keys()), list(kept.keys())[:12])
    logf2 = open(os.path.join(tmp, "feed3.log"), "w")
    feed = subprocess.Popen(["node", str(ROOT / "server" / "feed" / "feed.js")], env=env, stdout=logf2, stderr=subprocess.STDOUT)
    first = wait(lambda: (lambda x: x if isinstance(x, dict) and "list" in x else None)(js("/calls.json")), 20, 0.3)
    check("after a restart the kept journal answers at once", bool(first) and len(first.get("list") or []) >= n_before >= 1, {"before": n_before, "after": len((first or {}).get("list") or [])})
    logf.flush(); lt = open(logp).read()
    check("the log names the service and its sources, no uncaught errors", "Chameleon site feed starting" in lt and "the site's data at" in lt and "uncaught" not in lt.lower() and "TypeError" not in lt, lt[-400:])
finally:
    try: feed.terminate()
    except Exception: pass
    for p in procs: p.terminate()
print("\n" + ("%d failed" % len(fails) if fails else "all feed checks passed"))
sys.exit(1 if fails else 0)
