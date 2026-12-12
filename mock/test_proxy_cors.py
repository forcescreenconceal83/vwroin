#!/usr/bin/env python3
# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""v2.10: the GMGN proxy (server/gmgn_proxy.py) answers a browser with exactly one origin. ALLOWED_ORIGIN on the server lists the site
twice ("https://chameleonscope.com,https://www.chameleonscope.com"); until 2.10 the list went out as written in Access-Control-Allow-Origin
and every browser refused the answer, so the site's visitors never had GMGN. Starts the proxy with that list (no key needed for /health)
and checks the header for each origin. Prints one line per check; 'FAIL' marks a broken one."""
import os, sys, time, subprocess, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 8893
fails = []
def check(name, ok, detail=''):
    print(('ok   ' if ok else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))
    if not ok: fails.append(name)
def acao(origin):
    req = urllib.request.Request('http://127.0.0.1:%d/gmgn/health' % PORT, headers={'Origin': origin} if origin else {})
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.headers.get_all('Access-Control-Allow-Origin') or []
env = dict(os.environ, ALLOWED_ORIGIN='https://chameleonscope.com,https://www.chameleonscope.com', GMGN_API_KEY='')
proxy = subprocess.Popen([sys.executable, str(ROOT / 'server' / 'gmgn_proxy.py'), str(PORT)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(40):
        try: acao('https://chameleonscope.com'); break
        except Exception: time.sleep(0.15)
    a = acao('https://chameleonscope.com')
    check('the site gets one origin back, its own', a == ['https://chameleonscope.com'], a)
    b = acao('https://www.chameleonscope.com')
    check('the www address gets its own origin back', b == ['https://www.chameleonscope.com'], b)
    c = acao('https://evil.example')
    check('another site gets the site\'s origin, never its own (the browser refuses it)', c == ['https://chameleonscope.com'], c)
    check('never a list in the header', all(',' not in v for v in a + b + c), a + b + c)
finally:
    proxy.terminate()
# the same proxy with the default "*"
env2 = dict(os.environ, GMGN_API_KEY=''); env2.pop('ALLOWED_ORIGIN', None)
proxy2 = subprocess.Popen([sys.executable, str(ROOT / 'server' / 'gmgn_proxy.py'), str(PORT)], env=env2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(40):
        try: acao('https://x.example'); break
        except Exception: time.sleep(0.15)
    d = acao('https://x.example')
    check('no ALLOWED_ORIGIN: "*" as before', d == ['*'], d)
finally:
    proxy2.terminate()
print('\n%d failed' % len(fails) if fails else '\nall proxy checks passed')
sys.exit(1 if fails else 0)
