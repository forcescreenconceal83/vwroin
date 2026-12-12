#!/usr/bin/env python3
# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""GMGN mode against the mock OpenAPI: key flow (wrong key, private key refused, good key), feeds from trenches with the rug gate,
Top from rank with the age window, Robinhood launchpad filter, token page signals, Smart Tracking board, wallet profile, token traders,
the 429 ban and key hygiene. Prints one line per check; 'FAIL' marks a broken expectation."""
import subprocess, sys, time, pathlib, json, urllib.request, base64
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'shots'; OUT.mkdir(exist_ok=True)
FILE = (ROOT / 'dist' / 'trenchlight_feed.html').as_uri()
PORT = 8791
srv = subprocess.Popen([sys.executable, str(ROOT / 'mock' / 'server.py'), str(PORT)])
time.sleep(0.8)
API = 'http://localhost:%d' % PORT
errors, fails = [], []
def check(name, ok, detail=''):
    print(('ok   ' if ok else 'FAIL ') + name + (' | ' + str(detail) if detail != '' else ''))
    if not ok: fails.append(name)
def mock(path):
    return json.loads(urllib.request.urlopen(API + path).read())
# v2.10: a row shows only once its picture has loaded. The mock's pictures live on gmgn.example (no such host): a stand-in answers
# every outside picture with a tiny PNG, and DexScreener (which knows none of the mock's mints) answers nothing
_PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAYAAACp8Z5+AAAAEklEQVR4nGPQe3b0PzJmIF0AAPj/LYEHSRf3AAAAAElFTkSuQmCC')
def fake_cdn(ctx):
    def handle(route):
        u = route.request.url
        if route.request.resource_type == 'image':
            if 'dexscreener' in u: route.abort(); return
            route.fulfill(status=200, content_type='image/png', body=_PNG); return
        route.fallback()
    ctx.route(lambda u: u.startswith('http') and 'localhost' not in u and '127.0.0.1' not in u, handle)
def attach(page):
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'ERR_' not in m.text and 'status of 4' not in m.text and 'status of 5' not in m.text else None)
    page.on('pageerror', lambda e: errors.append('PAGEERROR ' + str(e)))
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 1440, 'height': 960}, color_scheme='dark'); fake_cdn(ctx)
        page = ctx.new_page(); attach(page)
        page.goto(FILE + '?api=' + API, wait_until='domcontentloaded')
        page.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=20000)
        time.sleep(1.5)
        check('no source: nothing in the header for visitors', page.locator('#gmPill').count() == 0)
        check('no key: GMGN sends nothing', mock('/gmgn/__state')['calls'] == 0, mock('/gmgn/__state')['calls'])
        page.evaluate("TL.ui.openGmgn()"); time.sleep(0.3)
        check('Data sources opens the GMGN block', page.evaluate("document.getElementById('srcModal').classList.contains('open') && !!document.querySelector('#gmCard details[open]')"))
        # a stub, not a key: the page must refuse anything shaped like one
        page.fill('#gmKey', '-----BEGIN ' + 'PRIVATE KEY-----\nMC4CAQAwBQYDK2VwBCIEIDy\n-----END ' + 'PRIVATE KEY-----'); page.click('#gmSave'); time.sleep(0.3)
        check('private key refused and not stored', 'private key' in page.inner_text('#gmCard .gm-msg') and page.evaluate("!localStorage.getItem('tl.gmgnKey')"), page.inner_text('#gmCard .gm-msg'))
        page.fill('#gmKey', 'bad-key'); page.click('#gmSave')
        page.wait_for_function("TL.gmgn.state === 'auth'", timeout=15000); time.sleep(0.3)
        check('wrong key: rejected', 'invalid api key' in page.inner_text('#gmCard').lower(), page.inner_text('#gmCard').replace('\n', ' | ')[-200:])
        calls_after_auth = mock('/gmgn/__state')['calls']; time.sleep(4)
        check('wrong key: polling stops', mock('/gmgn/__state')['calls'] == calls_after_auth, (calls_after_auth, mock('/gmgn/__state')['calls']))
        page.fill('#gmKey', 'test-key'); page.select_option('#gmPlan', 'free'); page.click('#gmSave')
        page.wait_for_function("TL.gmgn.state === 'ok' && TL.gmgn.stat.solana && TL.gmgn.stat.solana.n > 50", timeout=20000); time.sleep(0.5)
        page.evaluate("document.getElementById('srcModal').classList.remove('open'); TL.ui.renderContext()"); time.sleep(0.3)
        check('good key: connected, pill appears', 'GMGN live' in page.inner_text('#gmPill') and page.evaluate("localStorage.getItem('tl.gmgnKey') === 'test-key'"), page.evaluate("TL.gmgn.statusNote()"))
        page.evaluate("TL.ui.openGmgn()"); time.sleep(0.3)
        check('card shows per-network counts', 'Solana' in page.inner_text('#gmCard .gm-stats'), page.inner_text('#gmCard .gm-stats')[:160])
        page.evaluate("document.getElementById('srcModal').classList.remove('open')")
        time.sleep(3)
        chips = page.evaluate("[...document.querySelectorAll('#stageChips .chip')].map(c => c.textContent.trim())")
        counts = {c.split(' ')[0]: int(c.split(' ')[-1]) for c in chips}
        check('Solana New fills from GMGN', counts.get('New', 0) >= 45, chips)
        # v1.47: with GMGN connected a call is confirmed on the 1-minute chart, not estimated from the feed: DONE2 (bonded 32 min after launch,
        # graduated 55 min ago, 20% above its graduation cap, $67K through it in the last 15 minutes, dev holding) is the one call
        page.evaluate("TL.calls.RULE.minWatch = 3000")
        page.wait_for_function("(function(){ try { TL.calls.tick(); } catch (e) {} return TL.calls.list.length > 0; })()", timeout=60000, polling=1000); time.sleep(0.5)
        grec = page.evaluate("(function(){ var r = TL.calls.list[0]; return { symbol: r.symbol, address: r.address, kind: r.kind, after: r.gradAt ? Math.round((r.at - r.gradAt) / 60000) : null, gradMc: r.gradMc, hold: r.hold, vol15: r.vol15, why: r.gradWhy, n: TL.calls.list.length, cooldown: TL.calls.canCall('solana'), checked: TL.store.all().filter(function(t){ return t._gradCheck && t._gradCheck.state === 'ok'; }).map(function(t){ return t.symbol; }) }; })()")
        kl = mock('/gmgn/__state').get('klines', [])
        # v2.10: a bond call comes 4 to 30 minutes after the graduation. GGOOD (from Jupiter; GMGN's mock names every token it is asked
        # about INFO) graduated 25 minutes ago and holds 1.29x its graduation cap: the one call, confirmed on the 1-minute chart. DONE2
        # graduated 55 minutes ago and has not broken out (a new high and $80K in 15 minutes), so it waits; the cooldown lets one through
        check('v1.47 (v2.10) a bond call is confirmed on the GMGN chart (1m candles, the last 500), one per cooldown', grec['n'] == 1 and grec['kind'] == 'bond' and 4 <= (grec['after'] or 0) <= 30 and grec['gradMc'] and 90000 <= grec['gradMc'] <= 116000 and grec['hold'] and grec['hold'] >= 0.9 and 'estimated' not in (grec['why'] or '') and 'min ago' in grec['cooldown'] and any(k[0] == grec['address'] and k[1] == '1m' and k[2] == 500 for k in kl), (grec, kl[-3:]))
        st = lambda a: page.evaluate("(function(){ var t = TL.store.get('solana:%s'); if (!t) return 'missing'; TL.ensureVet(t); return t._hide || 'shown'; })()" % a)
        A = lambda prefix, i: ((prefix + '%02d' % i + 'x' * 40)[:40] + 'pump')
        check('rug ratio 55% hidden', 'rug risk' in st(A('GmNew', 3)), st(A('GmNew', 3)))
        check('dev 22% hidden', 'dev holds' in st(A('GmNew', 5)), st(A('GmNew', 5)))
        check('bundles 45% hidden', 'bundles' in st(A('GmNew', 7)), st(A('GmNew', 7)))
        check('wash trading hidden', 'wash' in st(A('GmNew', 9)), st(A('GmNew', 9)))
        check('dev sold at 12 holders hidden', 'dev sold' in st(A('GmNew', 11)), st(A('GmNew', 11)))
        check('top 10 at 70% with 80 holders hidden', 'top 10' in st(A('GmNew', 13)), st(A('GmNew', 13)))
        check('top 10 at 90% with 6 holders shown', st(A('GmNew', 15)) == 'shown', st(A('GmNew', 15)))
        check('insiders 35% hidden', 'insiders' in st(A('GmNew', 21)), st(A('GmNew', 21)))
        check('snipers 40% hidden', 'snipers' in st(A('GmNew', 23)), st(A('GmNew', 23)))
        check('rug ratio 20% shown (caution at most)', st(A('GmNew', 19)) == 'shown', page.evaluate("TL.store.get('solana:%s').verdict" % A('GmNew', 19)))
        check('letsbonk launch dropped at the source', page.evaluate("!TL.store.all().some(t => /^GmBonk/.test(t.address))") and page.evaluate("TL.gmgn.stat.solana.dropped") >= 1)
        check('progress given in percent normalized', abs(page.evaluate("TL.gmgn.norm('solana', { address: 'ProbeXpump', progress: 42, usd_market_cap: '9000' }, 'new_creation').curve") - 0.42) < 0.001)
        check('top 10 above 100% ignored as a data fault', page.evaluate("TL.store.get('solana:%s').top10" % A('GmNew', 27)) is None)
        # a row found rugged by the recent-trades read a moment ago leaves at the next 2-second re-vet: wait for that pass before judging the screen
        BAD_ROWS = "[...document.querySelectorAll('#feed .row')].map(r => TL.ensureVet(TL.store.get(r.dataset.id))).filter(t => !(t._ok && t.verdict !== 'AVOID')).map(t => ({ symbol: t.symbol, verdict: t.verdict, hide: t._hide || '', ok: !!t._ok, stage: t.stage, mc: t.mc }))"
        try: page.wait_for_function("(" + BAD_ROWS + ").length === 0", timeout=6000, polling=500)
        except Exception: pass
        bad_rows = page.evaluate(BAD_ROWS)
        check('every row passes the gate, no AVOID', not bad_rows, bad_rows)
        check('CAUTION tokens can show', page.evaluate("(function(){ var m = {}; ['new','almost','graduated'].forEach(function(g){ TL.ui.state.group = g; TL.ui.invalidate(); TL.ui.visible().forEach(function(t){ m[t.verdict] = (m[t.verdict]||0)+1; }); }); TL.ui.state.group = 'new'; TL.ui.invalidate(); return m; })()"), '')
        page.click('#stageChips [data-group="almost"]'); time.sleep(0.6)
        check('Almost bonded from near completion', page.locator('#feed .row').count() >= 20, page.locator('#feed .row').count())
        check('dev exited on a proven token stays', st(A('GmNear', 4)) == 'shown', st(A('GmNear', 4)))
        page.click('#stageChips [data-group="graduated"]'); time.sleep(0.6)
        # v1.48: known traders. The KOL feed (three "top followed" KOLs among thirty, buying the DONE tokens) fills the registry, a top
        # KOL's $500+ buy on a token the feed shows is an alert, and the rows of the tokens they bought carry their names
        page.wait_for_function("TL.known && TL.known.trades.length > 0 && TL.known.alerts('solana').length > 0", timeout=60000); time.sleep(0.8)
        kn = page.evaluate("""(function(){ var K = TL.known, all = K.all('solana'); return { wallets: all.length, top: all.filter(function(e){ return e.tier === 'top'; }).map(function(e){ return K.label(e); }), kol: all.filter(function(e){ return e.tier === 'kol'; }).length,
          alerts: K.alerts('solana').map(function(x){ return [x.name, Math.round(x.usd), x.symbol, x.tier]; }), refused: K.trades.filter(function(x){ return x.side === 'buy' && x.usd >= 500 && !x.alerted && x.why; }).map(function(x){ return x.why; }).slice(0, 3),
          small: K.trades.filter(function(x){ return x.alerted && x.usd < 500; }).length, untiered: K.alerts('solana').filter(function(x){ return ['top', 'proven', 'kol'].indexOf(x.tier) < 0; }).length,
          topEvent: (function(){ var x = K.alerts('solana').filter(function(y){ return y.tier === 'top'; })[0]; return x ? K.event(x, K.get('solana', x.wallet), TL.store.get('solana:' + x.token)) : null; })(), kolEvent: (function(){ var x = K.alerts('solana').filter(function(y){ return y.tier === 'kol'; })[0]; return x ? K.event(x, K.get('solana', x.wallet), TL.store.get('solana:' + x.token)) : null; })(),
          flags: [...document.querySelectorAll('#feed .row .knownflag')].map(function(f){ return f.textContent.trim(); }).slice(0, 3), cards: document.querySelectorAll('#alerts .al.whale').length, prefs: K.prefs }; })()""")
        check('v1.48 the registry fills from the KOL feed, names and tiers included', kn['wallets'] >= 30 and 'Cupsey Mock' in kn['top'] and len(kn['top']) == 3 and kn['kol'] >= 20, (kn['wallets'], kn['top'], kn['kol']))
        check('v1.48 a KOL buying $500+ of a shown token qualifies, nothing smaller and nobody untiered', len(kn['alerts']) >= 1 and kn['small'] == 0 and kn['untiered'] == 0 and all(a[1] >= 500 for a in kn['alerts']) and any(a[3] == 'top' for a in kn['alerts']), (kn['alerts'][:4], kn['refused']))
        # v1.49: nothing is pushed unasked: no card until the person turns them on, and then only for the tiers and size they chose
        wanted = page.evaluate("""(function(top, kol){ var K = TL.known, out = { off: K.wanted(top) }; K.prefs.alerts = true; out.topOn = K.wanted(top); out.kolOn = kol ? K.wanted(kol) : null; K.prefs.tiers = 'kol'; out.kolWide = kol ? K.wanted(kol) : null; K.prefs.minUsd = 100000; out.tooSmall = K.wanted(top); K.prefs.alerts = false; K.prefs.tiers = 'top'; K.prefs.minUsd = 500; return out; })(%s, %s)""" % (json.dumps(kn['topEvent']), json.dumps(kn['kolEvent'])))
        check('v1.49 cards are off until turned on, then follow the chosen tiers and size', kn['cards'] == 0 and kn['prefs']['alerts'] is False and wanted['off'] is False and wanted['topOn'] is True and (wanted['kolOn'] is False or wanted['kolOn'] is None) and (wanted['kolWide'] is True or wanted['kolWide'] is None) and wanted['tooSmall'] is False, (kn['cards'], wanted))
        check('v1.48 the rows of the tokens they bought carry the name', any(f.startswith('🐋') and 'Mock' in f for f in kn['flags']), kn['flags'])
        page.click('#winSeg [data-win="h24"]'); time.sleep(0.5)
        done10 = page.evaluate("(function(){var t=TL.store.all().filter(x=>x.symbol==='DONE10')[0]; return t ? {vol:t.vol, min:t._volMin, raw:TL.rawWindows(t).vol} : null})()")
        check('a window the source never reported is filled from a shorter one', bool(done10) and done10['vol']['h24'] >= 14000 and 'h24' not in (done10['raw'] or {}), done10 and (done10['vol']['h24'], list((done10['raw'] or {}).keys())))
        cells = page.evaluate("[...document.querySelectorAll('#feed .row')].map(r => ({sym:(r.querySelector('.sym')||{}).textContent, mc:(r.querySelector('.mc .v')||{}).textContent, vol:(r.querySelector('.vol .v')||{}).textContent}))")
        blank = [c for c in cells if c['mc'] not in ('\u2013', '-', '') and c['vol'] in ('\u2013', '-', '$0')]
        check('no row shows a market cap with an empty 24h volume', not blank, blank[:3])
        page.click('#winSeg [data-win="h1"]'); time.sleep(0.4)
        check('Migrated from completed, last 24h', page.locator('#feed .row').count() >= 25 and page.evaluate("TL.ui.visible().every(t => Date.now() - (t.graduatedAt || t.createdAt) <= 864e5)"), page.locator('#feed .row').count())
        check('no trades for an hour after migration hidden', 'no trades' in st(A('GmDone', 6)), st(A('GmDone', 6)))
        check('migrated with dev exited shown', st(A('GmDone', 8)) == 'shown', st(A('GmDone', 8)))
        page.click('#stageChips [data-group="top"]')
        page.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=30000); time.sleep(0.6)
        ages = page.evaluate("TL.ui.visible().map(t => (Date.now() - t.createdAt) / 864e5)")
        check('Top from GMGN rank: a day to a month (default)', ages and min(ages) >= 1 and max(ages) <= 30.1, [round(a, 1) for a in ages])
        check('Top skips stocks, vault names and wash trading', page.evaluate("TL.ui.visible().every(t => !/Tokenized|USD Plus/.test(t.name) && t.symbol !== 'TOP13')"))
        check('Top rule text', 'a day to a month old' in page.inner_text('#feedRule'), page.inner_text('#feedRule'))
        page.click('#topAge [data-age="7"]'); time.sleep(2.5)
        ages7 = page.evaluate("TL.ui.visible().map(t => (Date.now() - t.createdAt) / 864e5)")
        check('Top 7D: only the first week', ages7 and max(ages7) <= 7.1 and min(ages7) >= 1, [round(a, 1) for a in ages7])
        page.click('#topAge [data-age="180"]'); time.sleep(1)
        # v2.10: the older coins arrive with the refetch and each joins the list once its picture is in (a few seconds at most)
        try: page.wait_for_function("TL.ui.visible().some(function(t){ return (Date.now() - t.createdAt) / 864e5 > 31; })", timeout=15000, polling=300); time.sleep(1.5)
        except Exception: pass
        ages6 = page.evaluate("TL.ui.visible().map(t => (Date.now() - t.createdAt) / 864e5)")
        check('Top 6M: up to six months, refetched', len(ages6) > len(ages) and max(ages6) <= 180.1, (len(ages), len(ages6), round(max(ages6 or [0]), 1)))
        recent = mock('/gmgn/__state')['recent']
        check('rank asked with the age window', any('/v1/market/rank' in c[1] for c in recent), '')
        page.click('#topAge [data-age="30"]'); time.sleep(0.4)
        page.screenshot(path=str(OUT / 'v14_gmgn_top.png'))
        page.click('#netSwitch [data-net="robinhood"]'); time.sleep(0.5)
        page.wait_for_function("TL.gmgn.stat.robinhood && TL.gmgn.stat.robinhood.n > 10", timeout=20000); time.sleep(2.5)
        ev = lambda tag, i: '0x' + ('%s%02d' % (tag, i)).encode().hex().ljust(40, '0')[:40]
        check('Robinhood: trench launchpad dropped', page.evaluate("!TL.store.get('robinhood:%s')" % ev('hn', 2)) and page.evaluate("TL.gmgn.stat.robinhood.dropped") == 3, page.evaluate("TL.gmgn.stat.robinhood"))
        hp = page.evaluate("(function(){ var t = TL.store.get('robinhood:%s'); return t ? TL.ensureVet(t)._hide : 'missing'; })()" % ev('hn', 8))
        check('Robinhood: honeypot hidden', 'honeypot' in hp, hp)
        page.click('#stageChips [data-group="new"]'); time.sleep(0.6)
        try: page.wait_for_function("document.querySelectorAll('#feed .row').length >= 10", timeout=10000)  # v2.10: each row comes in with its picture
        except Exception: pass
        check('Robinhood New rows', page.locator('#feed .row').count() >= 10, page.evaluate("[...document.querySelectorAll('#stageChips .chip')].map(c => c.textContent.trim())"))
        page.click('#netSwitch [data-net="solana"]'); page.click('#stageChips [data-group="graduated"]'); time.sleep(0.8)
        page.goto(FILE + '?api=' + API + '#/sol/token/' + A('GmDone', 1), wait_until='domcontentloaded'); page.wait_for_function("document.querySelector('#tpGmgn .kv')", timeout=20000); page.wait_for_function("document.querySelectorAll('#tpHolders .th-row').length >= 15", timeout=20000); time.sleep(0.5)
        gm = page.inner_text('#tpGmgn')
        check('token page: GMGN signals card', 'smart money' in gm.lower() and '7' in gm and 'ATHX' in gm and 'rug risk' in gm.lower(), gm[:200].replace('\n', ' | '))
        check('token page: holders from GMGN with names and tags', page.locator('#tpHolders .th-row').count() >= 15 and 'Smart money' in page.inner_text('#tpHolders'), page.inner_text('#tpHolders')[:160].replace('\n', ' | '))
        check('token page: dev funded by', 'Funded by' in page.inner_text('#tpDev'))
        page.screenshot(path=str(OUT / 'v14_gmgn_token.png'), full_page=True)
        page.goto(FILE + '?api=' + API + '#/smart', wait_until='domcontentloaded'); page.wait_for_function("document.querySelectorAll('#smartBoard .bd-row:not(.head)').length > 10", timeout=30000)
        page.wait_for_function("!document.querySelector('#smartBoard .x-progress')", timeout=40000); time.sleep(0.5)
        # v1.48: the Known traders panel above the ranking: cards for the top KOLs, the latest buys with the announced ones marked, a search box
        page.wait_for_function("document.querySelectorAll('#knownPanel .kn-card').length >= 3", timeout=20000)
        kp = page.evaluate("(function(){ return { cards: document.querySelectorAll('#knownPanel .kn-card').length, first: document.querySelector('#knownPanel .kn-card .kn-name').textContent.trim(), buys: document.querySelectorAll('#knownPanel .kn-buy').length, hot: document.querySelectorAll('#knownPanel .kn-buy.hot').length, chips: [...document.querySelectorAll('#knownPanel [data-kfilter]')].map(function(b){ return b.textContent.replace(/\\s+/g, ' ').trim(); }) }; })()")
        check('v1.48 Known traders panel: top KOLs as cards, the latest trades, the qualified ones marked', kp['cards'] == 3 and 'Mock' in kp['first'] and 'Top KOL' in kp['first'] and kp['buys'] >= 5 and kp['hot'] >= 1 and any(c.startswith('All KOLs') for c in kp['chips']), kp)
        # v1.49: the panel folds to one line and remembers it; its settings open in place; a trader of the person's own joins with a star
        page.click('#knownPanel [data-kact="fold"]'); time.sleep(0.3)
        fold = page.evaluate("({ folded: !!document.querySelector('#knownPanel .kn-panel.folded'), cards: document.querySelectorAll('#knownPanel .kn-card').length, pref: TL.known.prefs.collapsed, ranking: document.querySelectorAll('#smartBoard .bd-row:not(.head)').length })")
        page.click('#knownPanel [data-kact="settings"]'); time.sleep(0.3)
        page.click('#knownSettings [data-kpref="alerts"][data-val="true"]'); page.click('#knownSettings [data-kpref="minUsd"][data-val="1000"]'); time.sleep(0.3)
        st = page.evaluate("({ unfolded: !document.querySelector('#knownPanel .kn-panel.folded'), prefs: TL.known.prefs, btn: document.querySelector('#knownPanel [data-kact=\"settings\"]').textContent.trim(), saved: JSON.parse(localStorage.getItem('tl.knownprefs1') || '{}') })")
        check('v1.49 the panel folds to one line (the ranking stays) and opens its settings in place', fold['folded'] and fold['cards'] == 0 and fold['pref'] is True and fold['ranking'] > 10 and st['unfolded'] and st['prefs']['alerts'] is True and st['prefs']['minUsd'] == 1000 and 'Cards on' in st['btn'] and st['saved']['minUsd'] == 1000, (fold, st['btn']))
        page.click('#knownPanel .kn-card [data-watch]'); time.sleep(0.3)
        page.fill('#knownAddr', ('TrackW' + 't' * 38)[:44]); page.fill('#knownName', 'Whale A'); page.click('#knownAdd button'); time.sleep(0.5)
        page.wait_for_function("TL.known.trades.some(function(x){ return x.kind === 'watch'; })", timeout=30000); time.sleep(0.6)
        page.click('#knownPanel [data-kpref="mine"]'); time.sleep(0.3)
        mine = page.evaluate("(function(){ var rows = [...document.querySelectorAll('#knownPanel .kn-buy:not(.head)')]; return { watch: Object.values(TL.known.watch).map(function(w){ return w.name; }), filter: TL.smart.knownFilter, cards: [...document.querySelectorAll('#knownGrid .kn-card .kn-name b')].map(function(b){ return b.textContent; }), starred: document.querySelectorAll('#knownGrid .kn-card.mine').length, rows: rows.length, allMine: rows.every(function(r){ return /★ mine/.test(r.textContent); }), first: rows[0] ? rows[0].textContent.replace(/\\s+/g, ' ').trim().slice(0, 120) : '', since: rows.filter(function(r){ return /[+-]\\d+%/.test(r.querySelector('.kn-since').textContent); }).length }; })()")
        check('v1.49 a star on a card and a pasted address make my traders; their trades list with the result since', 'Cupsey Mock' in mine['watch'] and 'Whale A' in mine['watch'] and mine['filter'] == 'mine' and mine['starred'] == 2 and mine['rows'] >= 5 and mine['allMine'] and mine['since'] >= 1, mine)
        page.click('#knownPanel [data-kpref="mine"]'); page.click('#knownPanel [data-kpref="side"][data-val="all"]'); page.click('#knownPanel [data-kpref="sort"][data-val="usd"]'); time.sleep(0.3)
        lst = page.evaluate("(function(){ var rows = [...document.querySelectorAll('#knownPanel .kn-buy:not(.head)')]; var usd = rows.map(function(r){ return TL.util.num(r.querySelector('.kn-act b').textContent.replace(/[$,K]/g, '')) * (/K/.test(r.querySelector('.kn-act b').textContent) ? 1000 : 1); }); return { n: rows.length, sold: rows.filter(function(r){ return /SOLD/.test(r.textContent); }).length, sorted: usd.every(function(v, i){ return i === 0 || usd[i - 1] >= v - 1; }) }; })()")
        check('v1.49 the trade list filters sells in and sorts by size', lst['n'] >= 10 and lst['sold'] >= 1 and lst['sorted'], lst)
        page.click('#knownGrid .kn-card.mine [data-watch]'); time.sleep(0.3)
        check('v1.49 the star also unwatches', page.evaluate("Object.keys(TL.known.watch).length") == 1)
        page.evaluate("TL.known.prefs.alerts = false; TL.known.prefs.minUsd = 500; TL.known.savePrefs(); TL.known.removeWatch('solana', ('TrackW' + 't'.repeat(38)).slice(0, 44)); TL.smart.knownFilter = 'top'; TL.smart.renderKnown();"); time.sleep(0.3)
        page.fill('#knownSearch', 'theo'); time.sleep(0.4)
        try: page.wait_for_function("[...document.querySelectorAll('#knownGrid .kn-card .kn-name b')].map(function(b){ return b.textContent; }).join('|') === 'Theo Mock'", timeout=6000)
        except Exception: pass
        found = page.evaluate("[...document.querySelectorAll('#knownGrid .kn-card .kn-name b')].map(function(b){ return b.textContent; })")
        check('v1.48 the search box finds a trader by name', found == ['Theo Mock'], (found, page.evaluate("({ q: TL.smart.knownQuery, f: TL.smart.knownFilter, view: TL.smart.view, input: (document.getElementById('knownSearch') || {}).value })")))
        page.fill('#knownSearch', ''); page.click('#knownPanel [data-kfilter="kol"]'); time.sleep(0.4)
        check('v1.48 the All KOLs chip widens the list', page.locator('#knownGrid .kn-card').count() >= 10, page.locator('#knownGrid .kn-card').count())
        # the ranking built at key time knew no trader yet; rebuilt now, it takes the registry as a source and its top KOLs as candidates
        page.click('#smartBoard [data-act="bdRefresh"]'); page.wait_for_function("document.querySelector('#smartBoard .x-progress')", timeout=10000); page.wait_for_function("!document.querySelector('#smartBoard .x-progress')", timeout=60000); time.sleep(0.5)
        check('v1.48 the ranking counts the registry as a source', page.evaluate("[...document.querySelectorAll('#smartBoard [data-source=\"known\"] .cnt')].map(function(c){ return +c.textContent; })[0]") >= 3, page.evaluate("[...document.querySelectorAll('#smartBoard [data-source]')].map(function(c){ return c.textContent.replace(/\\s+/g, ' ').trim(); })"))
        rows = page.locator('#smartBoard .bd-row:not(.head)').count()
        scores = page.evaluate("[...document.querySelectorAll('#smartBoard .bd-row:not(.head) .bd-score b')].map(b => +b.textContent || -1)")
        check('board: wallets scored, best first', rows >= 12 and all(scores[i] >= scores[i + 1] for i in range(len(scores) - 1)), (rows, scores[:6]))  # v1.41: 30 full records a board, one request each
        check('board: avatars from GMGN', page.locator('#smartBoard .bd-row .av img').count() > 5)
        # v1.41: records one wallet a request after a batch screen; GMGN's generated face for every address
        # every build (the one at key time, the refresh above, a rebuild once a board is 5 minutes old) screens with one batch request,
        # then reads at most 40 records, one wallet a request
        paths = mock('/gmgn/__state')['paths']; pf = paths.get('/v1/user/wallet_profits', 0); stc = paths.get('/v1/user/wallet_stats', 0)
        check('v1.41 board: a batch screen, then one record a request', pf >= 1 and 12 <= stc <= 40 * pf, {k: v for k, v in paths.items() if 'user' in k})
        check('v1.41 GMGN face formula', page.evaluate("TL.gmgn.avatarUrl('9F6YHAsrgQpvzTCwQ5GgDfnieZ4mv547qJ1aJyffwwJw')").endswith('/avator/377.png'), page.evaluate("TL.gmgn.avatarUrl('9F6YHAsrgQpvzTCwQ5GgDfnieZ4mv547qJ1aJyffwwJw')"))
        check('v1.41 avatars: GMGN face over our drawing for any address', '/avator/377.png' in page.evaluate("TL.smart.avatar('9F6YHAsrgQpvzTCwQ5GgDfnieZ4mv547qJ1aJyffwwJw', '', 30)") and 'class="pa"' in page.evaluate("TL.smart.avatar('9F6YHAsrgQpvzTCwQ5GgDfnieZ4mv547qJ1aJyffwwJw', '', 30)"))
        check('board: sources counted', page.evaluate("[...document.querySelectorAll('#smartBoard [data-source]')].map(b => b.textContent.trim())"), page.evaluate("[...document.querySelectorAll('#smartBoard [data-source]')].map(b => b.textContent.trim())"))
        pats = page.evaluate("[...document.querySelectorAll('#smartBoard [data-pattern]')].map(b => b.textContent.trim())")
        check('board: pattern filters with counts', len(pats) == 6, pats)
        page.click('#smartBoard [data-source="kol"]'); time.sleep(0.3)
        check('board: KOL filter', page.evaluate("[...document.querySelectorAll('#smartBoard .bd-row:not(.head)')].length") > 0 and page.evaluate("[...document.querySelectorAll('#smartBoard .bd-row:not(.head) .bd-tags')].every(t => /KOL/.test(t.textContent))"))
        page.click('#smartBoard [data-source="all"]'); time.sleep(0.2)
        page.select_option('#bdSort', 'winrate'); time.sleep(0.3)
        wr = page.evaluate("[...document.querySelectorAll('#smartBoard .bd-row:not(.head) .bd-win b')].slice(0, 8).map(b => parseInt(b.textContent))")
        check('board: win rate sort', all(wr[i] >= wr[i + 1] for i in range(len(wr) - 1)), wr)
        page.select_option('#bdSort', 'score'); time.sleep(0.2)
        strong = page.evaluate("[...document.querySelectorAll('#smartBoard [data-strong]')].map(b => b.textContent.trim())")
        check('board: worth following vs everyone', any('Worth following' in x for x in strong) and any('Everyone' in x for x in strong), strong)
        follow = page.evaluate("[...document.querySelectorAll('#smartBoard .bd-row:not(.head) .bd-score b')].map(b => +b.textContent || 0)")
        check('board: every ranked wallet clears the score bar', len(follow) > 3 and min(follow) >= 55, (len(follow), min(follow) if follow else None))
        gates = page.evaluate("TL.smart.boards[Object.keys(TL.smart.boards)[0]] ? Object.values(TL.smart.boards[Object.keys(TL.smart.boards)[0]].wallets).filter(w => w.stats && w.gateWhy).length : 0")
        page.click('#smartBoard [data-strong=\"0\"]'); time.sleep(0.4)
        check('board: Everyone brings back the dropped wallets with a reason', gates > 0 and page.locator('#smartBoard .bd-row.dim').count() > 0, (gates, page.locator('#smartBoard .bd-row.dim').count()))
        page.click('#smartBoard [data-strong=\"1\"]'); time.sleep(0.4)
        page.screenshot(path=str(OUT / 'v14_gmgn_board.png'))
        page.locator('#smartBoard .bd-row:not(.head)').first.click()
        page.wait_for_function("document.querySelectorAll('#xrayOut .wa:not(.head)').length > 5", timeout=20000); time.sleep(0.3)
        check('wallet profile: tiles, distribution, patterns, trades', page.locator('#xrayOut .x-tile').count() == 8 and page.locator('#xrayOut .db-row').count() >= 5 and page.locator('#xrayOut .wa:not(.head)').count() == 30, (page.locator('#xrayOut .x-tile').count(), page.locator('#xrayOut .wa:not(.head)').count()))
        page.click('#wpPeriod [data-wperiod="30d"]'); time.sleep(0.2)
        check('wallet profile: 30D switch', page.evaluate("document.querySelector('#wpPeriod [data-wperiod=\"30d\"]').getAttribute('aria-pressed')") == 'true')
        page.screenshot(path=str(OUT / 'v14_gmgn_wallet.png'), full_page=True)
        page.fill('#xrayInput', A('GmDone', 2)); page.click('#xrayGo')
        page.wait_for_function("document.querySelectorAll('#xrayOut .st-w:not(.head)').length > 5", timeout=30000); time.sleep(0.5)
        check('token traders: only wallets worth following by default', page.locator('#xrayOut .st-w:not(.head)').count() >= 5 and 'worth following' in page.inner_text('#xrayOut .x-tiles').lower(), page.locator('#xrayOut .st-w:not(.head)').count())
        # v1.48: the KOLs GMGN lists for the token (tag=renowned) are in the report whatever their profit, named, the top ones marked
        kt = page.evaluate("(function(){ var rep = TL.xray.report; var kols = rep.list.filter(function(w){ return w.roles.indexOf('kol') >= 0; }); return { knownIn: rep.knownIn, listed: kols.filter(function(w){ return w.kolListed; }).map(function(w){ return w.name; }), top: kols.filter(function(w){ return w.roles.indexOf('top') >= 0; }).length, tile: [...document.querySelectorAll('#xrayOut .x-tile')].map(function(t){ return t.textContent.replace(/\\s+/g, ' ').trim(); }).filter(function(x){ return /KOL/.test(x); })[0] }; })()")
        check('v1.48 token traders: GMGN\'s KOL list joins the report, named, the top ones marked', kt['knownIn'] == 4 and 'Cupsey Mock' in kt['listed'] and 'Lupo Mock' in kt['listed'] and kt['top'] >= 3 and 'Mock' in (kt['tile'] or ''), kt)
        page.click('#xrayOut [data-tgroup="kol"]'); time.sleep(0.3)
        check('v1.48 token traders: the KOL group shows them with Top KOL badges', page.evaluate("[...document.querySelectorAll('#xrayOut .st-w:not(.head) .bd-pats .pat')].some(function(p){ return p.textContent === 'Top KOL'; })"))
        bought = page.evaluate("[...document.querySelectorAll('#xrayOut .st-w:not(.head)')].map(r => r.children[2].textContent.trim())")
        check('token traders: no empty wallets in the list', all(not b.startswith('$0') and b != '–' for b in bought), bought[:6])
        skipped = page.inner_text('#xrayOut') 
        check('token traders: the skipped ones are counted and explained', 'received tokens without buying' in skipped and 'under $' in skipped, [l for l in skipped.split('\n') if 'Left out' in l][:1])
        groups = page.evaluate("[...document.querySelectorAll('#xrayOut [data-tgroup]')].map(b => b.textContent.trim())")
        entries = page.evaluate("[...document.querySelectorAll('#xrayOut .st-w:not(.head)')].slice(0,3).map(function(r){ return r.children[6].textContent.trim(); })")
        check('token traders: entry column is just the market cap', all(e.startswith('$') and '\n' not in e and 'MC' not in e for e in entries), entries)
        check('token traders: every row has an avatar', page.locator('#xrayOut .st-w:not(.head) img.pa').count() >= 3, page.locator('#xrayOut .st-w:not(.head) img.pa').count())
        check('token traders: groups with counts', any('KOLs' in g for g in groups) and any(g.startswith('Smart') for g in groups) and any('Whales' in g for g in groups) and any('Snipers' in g for g in groups), groups)
        page.click('#xrayOut [data-tgroup="kol"]'); time.sleep(0.3)
        kolRows = page.evaluate("[...document.querySelectorAll('#xrayOut .st-w:not(.head) .bd-pats')].map(p => p.textContent)")
        check('token traders: KOL group holds only KOLs', len(kolRows) > 0 and all('KOL' in r for r in kolRows), len(kolRows))
        page.click('#xrayOut [data-tgroup="all"]'); time.sleep(0.3)
        allRows = page.locator('#xrayOut .st-w:not(.head)').count()
        dim = page.locator('#xrayOut .st-w.dim').count()
        check('token traders: Everyone shows the rest with a reason', allRows > 5 and (dim > 0 or 'screened' in page.inner_text('#xrayOut')), (allRows, dim))  # v1.41: the rest carry the screen's money instead of a full record
        page.click('#stSort [data-tsort="strength"]'); page.click('#xrayOut [data-tgroup="strong"]'); time.sleep(0.3)
        sc2 = page.evaluate("[...document.querySelectorAll('#xrayOut .st-w:not(.head) .bd-score b')].slice(0, 10).map(b => +b.textContent || -1)")
        # v1.24: the default order is "most interesting" - the record counts for about half of it, next to what the wallet did on
        # this token - so the strength column is no longer monotonic. What must hold: the top of the list is genuinely strong.
        iv = page.evaluate("(TL.smart.tokenRows(TL.xray.report) || []).slice(0, 10).map(w => Math.round(TL.smart.interest(w)))")
        check('token traders: most interesting first', all(iv[i] >= iv[i + 1] for i in range(len(iv) - 1)) and sum(sc2[:5]) / 5 >= 55, (iv, sc2))
        page.click('#xrayOut [data-tgroup="all"]'); time.sleep(0.3)
        ivAll = page.evaluate("(TL.smart.tokenRows(TL.xray.report) || []).slice(0, 12).map(w => Math.round(TL.smart.interest(w)))")
        nAll = page.locator('#xrayOut .st-w:not(.head)').count()
        check('token traders: a strong token never returns a short list', nAll >= 20 and all(ivAll[i] >= ivAll[i + 1] for i in range(len(ivAll) - 1)), (nAll, ivAll))
        page.click('#xrayOut [data-tgroup="strong"]'); time.sleep(0.2)
        page.screenshot(path=str(OUT / 'v14_gmgn_traders.png'))
        nobody = ('NobodyW01' + 'n' * 44)[:44]
        page.fill('#xrayInput', nobody); page.click('#xrayGo')
        page.wait_for_function("location.hash.indexOf('#/smart/wallet/sol/') === 0", timeout=20000); time.sleep(1.5)
        check('an address that is not a token opens the wallet profile', page.locator('#xrayOut .wp-head').count() == 1, page.evaluate("location.hash")[:40])
        sent1 = page.evaluate("TL.gmgn.sent.map(function(s){ return [s.at / 1000, s.path, s.w]; })")  # this page's own send log (the Smart Tracking and X-ray work above), before a fresh page
        # rate limit: a ban from GMGN stops every request until the reset, then the feed comes back
        page.goto(FILE + '?api=' + API, wait_until='domcontentloaded'); page.wait_for_function("TL.gmgn.state === 'ok'", timeout=20000); time.sleep(2)
        mock('/gmgn/__ban?seconds=6')
        page.wait_for_function("TL.gmgn.state === 'limited'", timeout=15000)
        check('429: paused with the reset time', 'paused' in page.inner_text('#gmPill').lower(), page.evaluate("TL.gmgn.note"))
        time.sleep(3.5)
        during = mock('/gmgn/__state')['during_ban']
        check('429: no request storm during the ban', during <= 3, during)
        page.wait_for_function("TL.gmgn.state === 'ok'", timeout=20000)
        check('429: back to live after the reset', True)
        # removing the key mid-flight: late answers to the old key never flip the pill back to live
        page.evaluate("TL.ui.openGmgn()"); time.sleep(0.2); page.click('#gmRemove'); time.sleep(3)
        check('key removed: stays disconnected despite late answers', page.evaluate("TL.gmgn.state === 'off' && !localStorage.getItem('tl.gmgnKey')"), page.evaluate("TL.gmgn.state"))
        # the way a live site runs: the key sits on the owner's server, the browser sends none
        page.evaluate("TL.gmgn.setProxy('%s/proxy')" % API)
        page.wait_for_function("TL.gmgn.state === 'ok' && TL.gmgn.stat.solana && TL.gmgn.stat.solana.n > 50", timeout=20000); time.sleep(0.5)
        keyed_before = mock('/gmgn/__state')['keyed'].get('gmgn', 0)
        check('server proxy: feeds fill with no key in the browser', page.evaluate("TL.gmgn.mode() === 'proxy' && !TL.gmgn.key") and page.evaluate("TL.gmgn.stat.solana.n") > 50, page.evaluate("TL.gmgn.statusNote()"))
        time.sleep(2)
        check('server proxy: browser never sends a key', mock('/gmgn/__state')['keyed'].get('gmgn', 0) == keyed_before and mock('/gmgn/__state')['keyed'].get('proxy') is None, mock('/gmgn/__state')['keyed'])
        page.evaluate("TL.gmgn.setProxy('')"); time.sleep(0.5)
        state = mock('/gmgn/__state')
        check('key sent to GMGN paths only', list(state['keyed'].keys()) == ['gmgn'], state['keyed'])
        # weight per sliding second on the free plan (5 per second, bucket 5): allow the documented burst. Measured where the pace is
        # set, in the page's own send log: the browser holds requests to one host behind its six connections (v2.10: the mock serves the
        # pictures too), so their arrival times at the mock bunch up in a way GMGN's server never sees
        sent2 = page.evaluate("TL.gmgn.sent.map(function(s){ return [s.at / 1000, s.path, s.w]; })")  # the fresh page: a ban, a removed key, the proxy
        worst, wwin = 0, []
        for calls in (sent1, sent2):  # each page paces its own requests (two pages back to back are two clients, not one)
            for i, c in enumerate(calls):
                win = [d for d in calls if 0 <= d[0] - c[0] < 1.0]
                w = sum(d[2] for d in win)
                if w > worst: worst, wwin = w, [(round(d[0] - c[0], 2), d[1].replace('/v1/', ''), d[2]) for d in win]
        check('pacing within the free plan', len(sent1) > 50 and worst <= 9, (len(sent1), len(sent2), worst, wwin))
        b.close()
finally:
    srv.terminate()
check('no JS errors', not errors, errors[:5])
print('\n%d failed' % len(fails) if fails else '\nall GMGN checks passed')
