#!/usr/bin/env python3
# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Chameleon: GMGN OpenAPI proxy for a live site.

Why: GMGN's API needs one API key. Nobody visiting your site should have to get one, and the key must never be shipped to a browser.
This one file keeps the key on your server, answers the read-only routes Chameleon uses, caches every answer so many visitors share one
upstream call, and holds one rate-limit budget for the whole site.

Run:
    GMGN_API_KEY=your_key python3 gmgn_proxy.py 8788
    # optional: GMGN_PLAN=free|plus|pro (rate limit), ALLOWED_ORIGIN=https://your-site.com (default *), GMGN_HOST=https://openapi.gmgn.ai

Point the page at it:
    chameleon.html?gmgn=http://localhost:8788/gmgn
    or paste the same address in Data sources -> GMGN source -> "On a live site: your server".

Behind nginx / Caddy: proxy_pass to this port and keep the /gmgn prefix, or drop it (both spellings are accepted).
Only the read routes below are forwarded. Trading routes are not proxied at all, and the private key is never used or needed.
"""
import json, os, sys, time, threading, uuid, urllib.request, urllib.error, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = os.environ.get("GMGN_API_KEY", "").strip()
HOST = os.environ.get("GMGN_HOST", "https://openapi.gmgn.ai").rstrip("/")
ORIGIN = os.environ.get("ALLOWED_ORIGIN", "*")
# v2.10: ALLOWED_ORIGIN may list several sites ("https://chameleonscope.com,https://www.chameleonscope.com"). A browser accepts one origin
# per answer, never a list: until 2.10 the list went out as written and every browser refused the answer, so the site's visitors never
# got GMGN. Now the answer names the one origin that asked, when it is on the list.
ORIGINS = [o.strip().rstrip("/") for o in ORIGIN.split(",") if o.strip()]
PLAN = os.environ.get("GMGN_PLAN", "free").lower()
PLANS = {"free": (5, 5), "plus": (20, 20), "pro": (50, 50)}          # weight per second, bucket capacity
RATE, CAP = PLANS.get(PLAN, PLANS["free"])

# v1.59: per-caller limit (the address Cloudflare passes as CF-Connecting-IP, else the socket): 90 requests a minute each, so one
# abuser cannot spend the whole site's budget; the data service on this server (loopback) is not limited. Bind to the loopback: the tunnel connects
# locally, the server's public IP shows nothing (GMGN_PROXY_HOST=0.0.0.0 widens it on purpose).
PER_IP = int(os.environ.get("GMGN_PER_IP_MINUTE", "90") or 90)
BIND = os.environ.get("GMGN_PROXY_HOST", "127.0.0.1")
ip_hits = {}        # ip -> [window start, count]
# route -> (weight, seconds an answer may be reused). Anything not listed is refused.
ROUTES = {
    "/v1/trenches":                 (2, 3),     # three seconds of reuse: two pages on the same network share one upstream call
    "/v1/market/rank":              (3, 8),
    "/v1/token/info":               (1, 6),
    "/v1/token/security":           (1, 60),
    "/v1/token/pool_info":          (1, 30),
    "/v1/market/token_top_holders": (5, 30),
    "/v1/market/token_top_traders": (5, 30),
    "/v1/market/token_kline":       (2, 20),
    "/v1/user/smartmoney":          (1, 15),
    "/v1/user/kol":                 (1, 15),
    "/v1/user/wallet_stats":        (3, 600),   # a 30-day record moves slowly: ten minutes of reuse across every visitor and the data service
    "/v1/user/wallet_profits":      (3, 300),   # POST, up to 100 wallets a call: the cheap screen before wallet_stats
    "/v1/user/wallet_activity":     (3, 60),
    "/v1/user/created_tokens":      (2, 120),
}
DROP_PARAMS = ("timestamp", "client_id")   # the proxy signs every request itself

lock = threading.Lock()
cache = {}          # key -> (until, status, body)
inflight = {}       # key -> threading.Event, so one upstream call serves a burst of visitors
bucket = {"level": 0.0, "at": time.time()}
ban_until = 0.0
stats = {"served": 0, "upstream": 0, "cached": 0, "limited": 0, "errors": 0}


def take(weight, max_wait=8.0):
    """Leaky bucket for the whole site; returns True when the request may go upstream.
    v1.41: a request that arrives while the bucket is full waits for room (up to max_wait seconds) instead of being refused:
    with the data service and every visitor on one free-plan key, a burst is a short delay, not a 'paused' state on every screen."""
    global ban_until
    deadline = time.time() + max_wait
    while True:
        with lock:
            now = time.time()
            if now < ban_until:
                return False
            bucket["level"] = max(0.0, bucket["level"] - (now - bucket["at"]) * RATE * 0.8)
            bucket["at"] = now
            if bucket["level"] + weight <= CAP:
                bucket["level"] += weight
                return True
            wait = (bucket["level"] + weight - CAP) / (RATE * 0.8)
        if time.time() + wait > deadline:
            return False
        time.sleep(min(wait + 0.02, 2.0))


def upstream(method, path, query, body):
    """One request to GMGN with the server's key; returns (status, bytes)."""
    global ban_until
    params = urllib.parse.parse_qsl(query, keep_blank_values=True)
    params = [(k, v) for k, v in params if k not in DROP_PARAMS]
    params += [("timestamp", str(int(time.time()))), ("client_id", str(uuid.uuid4()))]
    url = HOST + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, data=body if body else None, method=method)
    req.add_header("X-APIKEY", KEY)
    req.add_header("User-Agent", "chameleon-proxy/1.0")
    if body:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            stats["upstream"] += 1
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        raw = e.read()
        if e.code == 429:                      # every request sent during a ban extends it: go quiet until reset_at
            reset = 0
            try:
                reset = float(json.loads(raw.decode("utf-8", "replace")).get("reset_at") or 0)
            except Exception:
                pass
            hdr = e.headers.get("X-RateLimit-Reset")
            if not reset and hdr and hdr.isdigit():
                reset = float(hdr)
            with lock:
                ban_until = max(ban_until, (reset + 5) if reset else time.time() + 30)
                bucket["level"] = CAP
            stats["limited"] += 1
        else:
            stats["errors"] += 1
        return e.code, raw
    except Exception as e:
        stats["errors"] += 1
        return 502, json.dumps({"code": 502, "error": "PROXY_UPSTREAM", "message": str(e)}).encode()


def answer(method, path, query, body):
    weight, ttl = ROUTES[path]
    ck = method + " " + path + "?" + query.replace("&timestamp=", "&_ts=") + ("|" + body.decode("utf-8", "replace") if body else "")
    for k in DROP_PARAMS:                                  # the browser's own timestamp must not split the cache
        ck = "&".join(p for p in ck.split("&") if not p.startswith(k + "="))
    now = time.time()
    with lock:
        hit = cache.get(ck)
        if hit and hit[0] > now:
            stats["cached"] += 1
            return hit[1], hit[2], True
        ev = inflight.get(ck)
        if ev is None:
            ev = threading.Event()
            inflight[ck] = ev
            mine = True
        else:
            mine = False
    if not mine:                                           # someone else is already asking: wait for their answer
        ev.wait(20)
        with lock:
            hit = cache.get(ck)
        if hit:
            stats["cached"] += 1
            return hit[1], hit[2], True
        return 503, json.dumps({"code": 503, "error": "PROXY_BUSY", "message": "upstream busy, try again"}).encode(), False
    try:
        if not take(weight):
            with lock:
                hit = cache.get(ck)                        # over the site's budget: a slightly stale answer beats an error
            if hit:
                stats["cached"] += 1
                return hit[1], hit[2], True
            return 429, json.dumps({"code": 429, "error": "RATE_LIMIT_EXCEEDED", "message": "site rate limit, try again shortly", "reset_at": int(time.time() + 2)}).encode(), False
        status, raw = upstream(method, path, query, body)
        if status == 200:
            with lock:
                cache[ck] = (time.time() + ttl, status, raw)
                if len(cache) > 4000:
                    for k in sorted(cache, key=lambda k: cache[k][0])[:2000]:
                        cache.pop(k, None)
        return status, raw, False
    finally:
        with lock:
            inflight.pop(ck, None)
        ev.set()


def ip_limited(ip):
    """True when this caller went over PER_IP requests in the current minute."""
    if ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1", ""):
        return False
    now = time.time()
    with lock:
        w = ip_hits.get(ip)
        if not w or now - w[0] > 60:
            w = [now, 0]
            ip_hits[ip] = w
        w[1] += 1
        if len(ip_hits) > 20000:
            for k in list(ip_hits)[:10000]:
                ip_hits.pop(k, None)
        return w[1] > PER_IP


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 20                                           # a client that stops sending is dropped, not kept for ever

    def log_message(self, *a):
        pass

    def cors(self):
        if "*" in ORIGINS or not ORIGINS:
            allow = "*"
        else:
            asked = (self.headers.get("Origin") or "").strip().rstrip("/")
            allow = asked if asked in ORIGINS else ORIGINS[0]
        self.send_header("Access-Control-Allow-Origin", allow)
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Max-Age", "86400")

    def reply(self, status, payload, cached=False):
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Proxy-Cache", "hit" if cached else "miss")
        self.cors()
        self.end_headers()
        self.wfile.write(data)
        stats["served"] += 1

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def handle_any(self, method):
        u = urllib.parse.urlparse(self.path)
        path = u.path
        if path.startswith("/gmgn"):
            path = path[len("/gmgn"):] or "/"
        if path in ("/", "/health", "/__health"):
            return self.reply(200, {"ok": bool(KEY), "plan": PLAN, "routes": len(ROUTES), "stats": stats, "banned_for_s": max(0, int(ban_until - time.time()))})
        if path not in ROUTES:
            return self.reply(404, {"code": 404, "error": "PROXY_ROUTE_BLOCKED", "message": "this route is not proxied"})
        if (method == "POST") != (path == "/v1/user/wallet_profits"):   # one method per route: wallet_profits is the POST, everything else GET
            return self.reply(405, {"code": 405, "error": "PROXY_METHOD", "message": "wrong method for this route"})
        if not KEY:
            return self.reply(500, {"code": 500, "error": "PROXY_NO_KEY", "message": "set GMGN_API_KEY on the server"})
        caller = self.headers.get("CF-Connecting-IP") or self.client_address[0]
        if ip_limited(caller):
            return self.reply(429, {"code": 429, "error": "RATE_LIMIT_EXCEEDED", "message": "too many requests from you, slow down", "reset_at": int(time.time() + 30)})
        body = b""
        if method == "POST":
            try:
                n = int(self.headers.get("Content-Length", "0") or 0)
            except ValueError:
                n = -1
            if n < 0 or n > 200000:
                return self.reply(413, {"code": 413, "error": "PROXY_BODY_TOO_BIG", "message": "body too big"})
            body = self.rfile.read(n)
        status, raw, cached = answer(method, path, u.query, body)
        self.reply(status, raw, cached)

    def do_GET(self):
        self.handle_any("GET")

    def do_POST(self):
        self.handle_any("POST")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8788
    if not KEY:
        print("warning: GMGN_API_KEY is not set, every request will answer 500", file=sys.stderr)
    print("GMGN proxy on http://%s:%d/gmgn (plan %s, %d weight/s), allowed origin %s, %d requests a minute per caller" % (BIND, port, PLAN, RATE, ORIGIN, PER_IP))
    srv = ThreadingHTTPServer((BIND, port), H)
    srv.daemon_threads = True
    srv.serve_forever()
