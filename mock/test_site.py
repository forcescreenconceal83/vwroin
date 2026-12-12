#!/usr/bin/env python3
"""v1.40: the page as visitors get it from the live domain. v1.94: the gate is a Phantom sign-in for anyone; the page never asks a
server for an account (bot.<domain>/account is watched and must stay silent), and shows no Telegram link, no NFT tab. The site's own GMGN proxy (api.<domain>/gmgn) is found automatically
when its /health says a key is on the server, nothing is saved in the browser, the setup cards stay hidden unless ?setup=1,
and a proxy that answers "no key" or does not answer at all leaves the page on the public sources without delaying the boot.
The domain is played by Playwright routes: chameleonscope.com serves dist/trenchlight_feed.html, api.chameleonscope.com goes
to the mock OpenAPI's /proxy paths, every other host is refused at once. Prints one line per check; 'FAIL' marks a broken one."""
import subprocess, sys, time, pathlib, json, re, urllib.request, base64
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = (ROOT / 'dist' / 'trenchlight_feed.html').read_bytes()
DOMAIN = re.search(r"SITE\s*=\s*\{\s*domain:\s*['\"]([^'\"]*)['\"]", HTML.decode('utf-8', 'replace')).group(1)  # v1.94: the page ships without comments or spacing
PORT = 8797
srv = subprocess.Popen([sys.executable, str(ROOT / 'mock' / 'server.py'), str(PORT)])
time.sleep(0.8)
API = 'http://localhost:%d' % PORT
SITE = 'https://' + DOMAIN
PROXY = 'https://api.' + DOMAIN + '/gmgn'
ACCOUNT = 'https://bot.' + DOMAIN + '/account'
STUB = """(async function(){ if (!window.crypto || !crypto.subtle || window.__walletAddr) return; var kp = await crypto.subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify']); var raw = new Uint8Array(await crypto.subtle.exportKey('raw', kp.publicKey));
  var A = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'; var b58 = function (bytes) { var d = [], s = ''; for (var i = 0; i < bytes.length; i++) { var c = bytes[i]; for (var j = 0; j < d.length; j++) { c += d[j] << 8; d[j] = c % 58; c = (c / 58) | 0; } while (c > 0) { d.push(c % 58); c = (c / 58) | 0; } } for (var k = 0; k < bytes.length && bytes[k] === 0; k++) s += '1'; for (var m = d.length - 1; m >= 0; m--) s += A[d[m]]; return s; };
  var addr = b58(raw); window.__walletAddr = addr;
  window.solana = { isPhantom: true, publicKey: { toString: function () { return addr; } }, connect: async function () { return { publicKey: { toString: function () { return addr; } } }; }, signMessage: async function (bytes) { return { signature: new Uint8Array(await crypto.subtle.sign({ name: 'Ed25519' }, kp.privateKey, bytes)) }; }, disconnect: function () {} }; })()"""
errors, fails = [], []
def check(name, ok, detail=''):
    print(('ok   ' if ok else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))
    if not ok: fails.append(name)
def mock(path):
    return json.loads(urllib.request.urlopen(API + path).read())
def attach(page):
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'ERR_' not in m.text and 'status of 4' not in m.text and 'status of 5' not in m.text and 'Failed to load resource' not in m.text and 'WebSocket connection' not in m.text else None)  # every other host is refused here, those are not page errors
    page.on('pageerror', lambda e: errors.append('PAGEERROR ' + str(e)))
health_mode = {'mode': 'ok'}   # ok | nokey | down
account_hits = []
def wire(ctx):
    def site(route):
        route.fulfill(status=200, content_type='text/html; charset=utf-8', body=HTML)
    def proxy(route):
        req = route.request
        sub = req.url.split(PROXY, 1)[1]
        if sub.split('?')[0] in ('/health', '/', '/__health'):
            if health_mode['mode'] == 'down': route.abort(); return
            route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'ok': health_mode['mode'] == 'ok', 'plan': 'free'})); return
        r = urllib.request.Request(API + '/proxy' + sub, data=req.post_data_buffer if req.method == 'POST' else None, method=req.method)
        for k, v in req.headers.items():
            if k.lower() in ('content-type', 'x-apikey'): r.add_header(k, v)
        try:
            with urllib.request.urlopen(r) as resp: st, body = resp.status, resp.read()
        except urllib.error.HTTPError as e: st, body = e.code, e.read()
        route.fulfill(status=st, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=body)
    def files(route):  # v1.43: the site's own static files (the NFT collection) and its /api/nft/ worker, both played by the mock
        sub = route.request.url.split(SITE, 1)[1].split('#')[0]
        r = urllib.request.Request(API + sub, method=route.request.method)
        try:
            with urllib.request.urlopen(r) as resp: st, body, ct = resp.status, resp.read(), resp.headers.get('Content-Type', 'application/octet-stream')
        except urllib.error.HTTPError as e: st, body, ct = e.code, e.read(), 'application/json'
        route.fulfill(status=st, content_type=ct, body=body)
    def account(route):  # v1.94: the bots' server keeps no accounts for the site any more: any request here is a failure
        account_hits.append(route.request.url); route.abort()
    ctx.route(lambda u: u.startswith(SITE + '/') or u == SITE, site)
    ctx.route(lambda u: u.startswith(ACCOUNT), account)
    ctx.route(lambda u: u.startswith(SITE + '/nft/') or u.startswith(SITE + '/api/nft/') or u.startswith(SITE + '/downloads/'), files)  # registered last: Playwright tries the newest route first
    ctx.route(lambda u: u.startswith(PROXY), proxy)
    def outside(route):  # v2.10: a token is listed only with its picture: outside pictures answer with a tiny PNG (img.example never does), everything else is refused
        if route.request.resource_type == 'image' and 'img.example' not in route.request.url and 'dexscreener' not in route.request.url:
            route.fulfill(status=200, content_type='image/png', body=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAYAAACp8Z5+AAAAEklEQVR4nGPQe3b0PzJmIF0AAPj/LYEHSRf3AAAAAElFTkSuQmCC')); return
        route.abort()
    ctx.route(lambda u: not (u.startswith(SITE) or u.startswith(PROXY) or u.startswith(ACCOUNT)), outside)
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 1440, 'height': 960}, color_scheme='dark'); wire(ctx); ctx.add_init_script(STUB)
        page = ctx.new_page(); attach(page)
        # v1.94: on the domain the gate is Phantom: the sign-in first, About and Roadmap open, nothing polled; Phantom opens it for anyone
        # v1.59: on the domain no URL parameter may point the page at another server
        page.goto(SITE + '/?api=https://evil.example&calls=https://evil.example/c.json&known=https://evil.example/k.json&terminal=https://evil.example&nft=https://evil.example/nft/&rpc=https://evil.example/rpc&gmgn=https://evil.example/gmgn', wait_until='domcontentloaded'); time.sleep(1.2)
        pin = page.evaluate("({ api: TL.CONFIG.apiOverride, calls: TL.CONFIG.callsFeed, known: TL.CONFIG.knownFeed, btc: TL.CONFIG.btcServer, rpc: TL.CONFIG.solRpc, gmgn: TL.gmgn.proxy })")
        check('v1.59: on the domain ?api=, ?calls=, ?known=, ?terminal=, ?nft=, ?rpc= and ?gmgn= are ignored', pin['api'] is None and 'evil' not in json.dumps(pin), pin)
        page.goto(SITE + '/', wait_until='domcontentloaded'); time.sleep(1.2)
        g = page.evaluate("({ api: TL.CONFIG.accountApi, phantom: TL.CONFIG.phantomGate, gated: document.body.classList.contains('gated'), gate: !document.getElementById('tabGate').hidden, tabs: [...document.querySelectorAll('#siteTabs button')].filter(b => getComputedStyle(b).display !== 'none').map(b => b.textContent.trim()), booted: !!TL.ui._engineBooted, buttons: [...document.querySelectorAll('#gateActions [data-gate]')].map(b => b.textContent.trim()), nftTab: !!document.querySelector('[data-tab=nft]'), botLinks: document.querySelectorAll('a[href*=\"t.me/\"], .social-tg').length, portal: !document.getElementById('portal').hidden, eyes: document.querySelectorAll('#portal .pt-eye svg').length, xlink: [...document.querySelectorAll('#portal a[data-link=x]')].map(a => a.href), ghost: document.querySelectorAll('#ptGhost .gt').length, title: document.title, name: document.getElementById('ptTitle').innerText, ket: /svg/.test(getComputedStyle(document.querySelector('#ptTitle span'), '::after').webkitMaskImage || '') })")
        check('visitor: the domain shows the Phantom sign-in: Valley, About and Roadmap only (v2.00: the game is open to all), nothing polled, no account server, no NFT tab, no Telegram link', g['api'] is None and g['phantom'] is True and g['gated'] and g['gate'] and g['tabs'] == ['Valley', 'About', 'Roadmap'] and not g['booted'] and g['buttons'] == ['Connect Phantom'] and not g['nftTab'] and g['botLinks'] == 0, g)
        check('v2.10: the visitor meets the portal: two eyes, the Phantom button, the new X account', g['portal'] and g['eyes'] == 2 and g['xlink'] == ['https://x.com/ChameleonScopee'], g)
        check('v2.20: the portal is quantum: |CHAMELEON> drawn as a ket over the plain name, the terminal behind it in two ghost states', g['ghost'] == 2 and g['title'].startswith('|CHAMELEON') and g['name'] == 'CHAMELEON' and g['ket'], {k: g[k] for k in ('ghost', 'title', 'name', 'ket')})
        try: page.wait_for_function("document.getElementById('ptRadar').hidden === true", timeout=8000); rh = True
        except Exception: rh = False
        check('v2.21: Jupiter out of reach (here every outside host is refused): the portal\'s live radar steps aside quietly, the badge stays', rh and page.evaluate("!!document.querySelector('#portal .pt-badge') && !TL.ui._engineBooted"), page.evaluate("({ hidden: document.getElementById('ptRadar').hidden, count: document.getElementById('ptRadarCount').textContent })"))
        t0 = time.time()
        page.click('#gateActions [data-gate="in"]'); time.sleep(0.5)
        page.wait_for_function("document.getElementById('portal').hidden === true", timeout=8000)  # v2.10: the light plays, then the portal is gone
        check('v2.10: through the portal into the terminal (the server makes the calls, this page follows them)', page.evaluate("!document.body.classList.contains('portal-open') && TL.calls.followOnly === true && !!TL.ui._engineBooted"), page.evaluate("[document.body.className, TL.calls.followOnly]"))
        page.wait_for_function("TL.gmgn.state === 'ok' && TL.gmgn.stat.solana && TL.gmgn.stat.solana.n > 50", timeout=20000)
        took = time.time() - t0
        check('anyone: Phantom signs in, the site opens and boots', page.evaluate("!document.body.classList.contains('gated') && TL.account.access() && !!TL.ui._engineBooted && TL.account.session.address === window.__walletAddr"), page.evaluate("TL.account.session"))
        check('visitor: the site\'s own proxy is found and feeds fill from it', page.evaluate("TL.gmgn.mode() === 'proxy' && TL.gmgn.auto === true && TL.gmgn.proxy === '%s'" % PROXY), page.evaluate("[TL.gmgn.mode(), TL.gmgn.auto, TL.gmgn.proxy]"))
        check('visitor: found within a few seconds', took < 8, round(took, 1))
        check('visitor: nothing saved in this browser', page.evaluate("!localStorage.getItem('tl.gmgnProxy') && !localStorage.getItem('tl.gmgnKey')"))
        page.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=15000); time.sleep(1)
        check('visitor: rows on screen', page.evaluate("document.querySelectorAll('#feed .row').length") > 3)
        check('visitor: header pill says live', page.locator('#gmPill').count() == 1 and 'GMGN live' in page.inner_text('#gmPill'), page.locator('#gmPill').count() and page.inner_text('#gmPill'))
        check('visitor: the pill names the site\'s own server', 'site' in page.evaluate("TL.gmgn.statusNote()"), page.evaluate("TL.gmgn.statusNote()"))
        check('visitor: setup cards hidden', page.evaluate("TL.CONFIG.setupCards === false && document.getElementById('gmCard').hidden && document.getElementById('rpcCard').hidden"))
        page.evaluate("TL.ui.openGmgn()"); time.sleep(0.3)
        check('visitor: Data sources opens without the key form', page.evaluate("document.getElementById('srcModal').classList.contains('open') && !document.querySelector('#gmProxy') && !document.querySelector('#gmKey')"))
        check('visitor: no key ever leaves the browser', mock('/gmgn/__state')['keyed'].get('proxy') is None and mock('/gmgn/__state')['keyed'].get('gmgn') is None, mock('/gmgn/__state')['keyed'])
        check('visitor: no connected toast', page.evaluate("![...document.querySelectorAll('.toast, #toast, .toasts *')].some(function (e) { return /GMGN connected/.test(e.textContent); })"))
        page.evaluate("document.getElementById('srcModal').classList.remove('open'); location.hash = '#smart'"); time.sleep(0.8)
        page.screenshot(path=str(ROOT / 'shots' / 'site_visitor.png'))
        # v1.43: the Trading bot tab reads from the site's own address, never from another host (v1.94: no Mint NFT tab)
        page.evaluate("location.hash = '#/bot'"); page.wait_for_function("TL.bottab && TL.bottab.checked", timeout=15000); time.sleep(1.5)
        check('visitor: kit downloads looked up on the site and the terminal only', page.evaluate("(function(){ var b = TL.CONFIG.downloads; return b.length === 1 && b[0] === '%s/downloads/'; })()" % SITE), page.evaluate("TL.CONFIG.downloads"))
        check('visitor: no kit published yet: buttons off, note shown', page.evaluate("[...document.querySelectorAll('#tabBot [data-dl]')].every(function (a) { return a.getAttribute('aria-disabled') === 'true' && !a.getAttribute('href'); }) && !document.getElementById('botDlNote').hidden"))
        page.evaluate("if (document.getElementById('botWarn').classList.contains('open')) document.getElementById('botWarnOk').click(); location.hash = '#/'"); time.sleep(0.5)
        # v2.10: a returning visitor in a new tab: Phantom still answers for the saved address -> a short welcome, then in by itself
        pageR = ctx.new_page(); attach(pageR)
        pageR.goto(SITE + '/', wait_until='domcontentloaded')
        pageR.wait_for_function("document.querySelector('#portal .pt-welcome') !== null", timeout=6000)
        welcome = pageR.evaluate("document.querySelector('#portal .pt-welcome').textContent")
        pageR.wait_for_function("document.getElementById('portal').hidden === true && !document.body.classList.contains('gated')", timeout=8000)
        check('v2.10: a returning visitor is greeted by the portal and goes in by himself', 'Welcome back' in welcome, welcome)
        pageR.close()
        # ... and when Phantom no longer trusts the site, the saved address is not enough: the portal asks to connect again
        # (a context of its own: a saved address in the browser, a Phantom that answers a quiet connect with "rejected")
        ctxN = b.new_context(viewport={'width': 1280, 'height': 860}, color_scheme='dark'); wire(ctxN)
        ctxN.add_init_script("""try { localStorage.setItem('tl.session1', JSON.stringify({ chain: 'solana', address: '7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU', wallet: 'Phantom', at: Date.now() })); } catch (e) {}
          window.solana = { isPhantom: true, publicKey: null, on: function () {}, disconnect: function () {}, connect: function (o) { window.__asked = (window.__asked || 0) + 1; if (o && o.onlyIfTrusted) return Promise.reject(new Error('User rejected')); return Promise.resolve({ publicKey: { toString: function () { return '7xKXtg2CW87d97TXJSDpbD5jBkheTqA83TZRuJosgAsU'; } } }); } };""")
        pageN = ctxN.new_page(); attach(pageN)
        pageN.goto(SITE + '/', wait_until='domcontentloaded')
        try: pageN.wait_for_function("document.querySelector('#gateActions [data-gate=in]') !== null", timeout=8000)
        except Exception: pass
        nstate = pageN.evaluate("({ gated: document.body.classList.contains('gated'), portal: !document.getElementById('portal').hidden, signed: TL.account.signedIn(), booted: !!TL.ui._engineBooted, actions: document.getElementById('gateActions').textContent.slice(0, 80), checking: TL.gate.checking, provider: !!TL.account.provider() })")
        check('v2.10: a saved address without Phantom\'s word opens nothing: the portal asks to connect again', nstate['gated'] and nstate['portal'] and not nstate['signed'] and not nstate['booted'] and nstate['provider'] and 'Connect Phantom' in nstate['actions'], nstate)
        pageN.close(); ctxN.close()
        # the owner: same page with ?setup=1 shows the cards and says which server runs
        page2 = ctx.new_page(); attach(page2)
        page2.goto(SITE + '/?setup=1', wait_until='domcontentloaded')
        page2.wait_for_function("TL.gmgn.state === 'ok'", timeout=20000); time.sleep(0.3)
        page2.evaluate("TL.ui.openGmgn()"); time.sleep(0.3)
        txt = page2.inner_text('#gmCard')
        check('owner (?setup=1): cards shown, the found address is named', page2.evaluate("TL.CONFIG.setupCards === true && !document.getElementById('gmCard').hidden && !document.getElementById('rpcCard').hidden") and PROXY in txt and 'runs now' in txt, txt.replace('\n', ' | ')[:240])
        check('owner: the found address fills the server field, no Clear button for it', page2.evaluate("document.getElementById('gmProxy').value === '%s' && !document.getElementById('gmProxyClear')" % PROXY))
        page2.screenshot(path=str(ROOT / 'shots' / 'site_owner.png'))
        page2.close()
        # a proxy with no key on the server: the page stays on the public sources, the boot is not held up
        health_mode['mode'] = 'nokey'
        page3 = ctx.new_page(); attach(page3)
        t0 = time.time(); page3.goto(SITE + '/', wait_until='domcontentloaded')
        page3.wait_for_function("TL.store._booted === true", timeout=20000); booted = time.time() - t0; time.sleep(0.5)
        check('no key on the server: GMGN stays off, no pill', page3.evaluate("TL.gmgn.state === 'off' && !TL.gmgn.proxy && !TL.gmgn.auto") and page3.locator('#gmPill').count() == 0, page3.evaluate("[TL.gmgn.state, TL.gmgn.proxy]"))
        check('no key on the server: boot not delayed', booted < 6, round(booted, 1))
        check('no key on the server: the visitor note explains', 'own server' in page3.evaluate("TL.gmgn.statusNote()"), page3.evaluate("TL.gmgn.statusNote()"))
        page3.close()
        # the proxy address does not answer at all (the api route not added yet): same, quickly
        health_mode['mode'] = 'down'
        page4 = ctx.new_page(); attach(page4)
        t0 = time.time(); page4.goto(SITE + '/', wait_until='domcontentloaded')
        page4.wait_for_function("TL.store._booted === true", timeout=20000); booted = time.time() - t0; time.sleep(0.5)
        check('proxy unreachable: GMGN off, boot not delayed', page4.evaluate("TL.gmgn.state === 'off' && !TL.gmgn.auto") and booted < 6, (page4.evaluate("TL.gmgn.state"), round(booted, 1)))
        page4.close()
        b.close()
finally:
    srv.terminate()
check('the bots\' server was never asked for an account', not account_hits, account_hits[:3])
check('no JS errors', not errors, errors[:5])
print('\n%d failed' % len(fails) if fails else '\nall site checks passed')
