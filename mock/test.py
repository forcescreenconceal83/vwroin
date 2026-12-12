#!/usr/bin/env python3
# free signals: https://194-242-56-10.sslip.io/m/gh
"""Functional check of the prototype in headless Chromium against the mock APIs (live mode) and in demo mode."""
import subprocess, sys, time, pathlib, json, re, urllib.request
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'shots'; OUT.mkdir(exist_ok=True)
FILE = (ROOT / 'dist' / 'trenchlight_feed.html').as_uri()

srv = subprocess.Popen([sys.executable, str(ROOT / 'mock' / 'server.py'), '8787'])
time.sleep(0.8)
errors = []
def attach(page):
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'ERR_' not in m.text and not re.search(r'status of (404|409|503)', m.text) else None)  # a 404 answer (deleted post, unindexed token), a refused mint (409) or a service that is down (503, tested on purpose) is data, not a script error
    page.on('pageerror', lambda e: errors.append('PAGEERROR ' + str(e)))
# v2.10: a token is listed only once its picture has loaded. The test machine reaches no outside host, so the picture CDNs (pinata,
# filebase, the image proxies, DexScreener) are played here: every outside picture answers with a tiny PNG, except img.example, which
# stays the host that does not exist (the pictures that must never load)
import base64
_PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAYAAACp8Z5+AAAAEklEQVR4nGPQe3b0PzJmIF0AAPj/LYEHSRf3AAAAAElFTkSuQmCC')
def fake_cdn(ctx):
    def handle(route):
        u = route.request.url
        if route.request.resource_type == 'image' and u.startswith('http') and 'localhost' not in u and '127.0.0.1' not in u:
            if 'img.example' in u or 'dexscreener' in u: route.abort(); return  # DexScreener knows none of the mock's mints
            route.fulfill(status=200, content_type='image/png', body=_PNG); return
        route.fallback()
    ctx.route(lambda u: u.startswith('http') and 'localhost' not in u and '127.0.0.1' not in u, handle)
def feed_state(page):
    return page.evaluate("""() => { const rows=[...document.querySelectorAll('#feed .row')]; return { rows: rows.length,
      first: rows.slice(0,6).map(r => r.querySelector('.sym').textContent + '|' + r.querySelector('.meta-line .num').textContent + '|' + (r.querySelector('.stage-name b')||{}).textContent),
      logos: rows.filter(r => r.querySelector('.logo img')).length, chips: [...document.querySelectorAll('#stageChips .chip')].map(c => c.textContent.trim()) }; }""")
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 1440, 'height': 960}, color_scheme='dark'); fake_cdn(ctx)
        page = ctx.new_page(); attach(page)
        page.goto(FILE + '?api=http://localhost:8787', wait_until='domcontentloaded')
        page.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=20000)
        time.sleep(2.5)
        print('LIVE pill:', page.inner_text('#modePill'), '| header has no pill:', page.locator('.top #modePill').count() == 0)
        print('quick facts first row:', page.evaluate("[...document.querySelectorAll('#feed .row')][0].querySelector('.facts-line').textContent.trim()"), '| links:', page.evaluate("[...document.querySelectorAll('#feed .row .ql')].slice(0,6).map(a => a.title)"))
        print('SOL New feed:', json.dumps(feed_state(page), ensure_ascii=False))
        # order check: ages ascending in New
        ages = page.evaluate("[...document.querySelectorAll('#feed .row .meta-line .num')].map(e => e.textContent)")
        print('ages in New:', ages[:10])
        # v1.28: pictures are raced across candidates; the third of the mock tokens whose picture is really served must be on screen within seconds
        page.wait_for_function("document.querySelectorAll('#feed .row .logo img.ready').length >= 3", timeout=25000)
        pics = page.evaluate("(function(){ var rows=[...document.querySelectorAll('#feed .row')].filter(function(r){ return r.getBoundingClientRect().top < window.innerHeight + 300; }); var served = rows.filter(function(r){ var t=TL.store.get(r.dataset.id); return t && /localhost/.test(t.logo||''); }); var ready = served.filter(function(r){ return r.querySelector('.logo img.ready'); }); var okSrc = ready.every(function(r){ return /localhost/.test(r.querySelector('.logo img').getAttribute('src')); }); var noBroken = !rows.some(function(r){ var t=TL.store.get(r.dataset.id); return t && /img\\.example/.test(t.logo||''); }); var allPics = rows.every(function(r){ var im = r.querySelector('.logo img'); return im && im.getAttribute('src') && TL.store.get(r.dataset.id).logoOk; }); return { served: served.length, ready: ready.length, okSrc: okSrc, remembered: TL.store.all().filter(function(t){ return t.logoOk; }).length, noBroken: noBroken, allPics: allPics, waiting: TL.ui.visible && (document.getElementById('hiddenNote').textContent.match(/(\\d+) loading pictures/) || [0, 0])[1] }; })()")
        # v2.10: pictures first: every row on the feed has its picture loaded; a token whose picture never loads (img.example) is not on the feed at all
        print('v1.28 pictures raced to the screen:', pics, '| correct:', pics['served'] > 0 and pics['ready'] == pics['served'] and pics['okSrc'] and pics['noBroken'] and pics['allPics'])
        # ---- v2.20, v2.21: |CHAMELEON⟩ and the quantum narrative. The name is drawn as a ket (the brackets are CSS, the text stays the plain
        # name). The Quantum radar is the first block of the terminal: the narrative's hour in four tiles, then its coins. It searches Jupiter
        # for the narrative's words: six coins are on it (QCAT, QUBIT, QUANT, QDAY, PQDOGE, ENTGL; v2.21 "quant" counts as a word of its own),
        # a rug with a quantum name (QRUG) is kept out by the gate, one that only looks close (Quantico Pizza) does not count. The Quantum
        # button, now the first of the feed's controls, turns the feed into the narrative's coins, hottest first; a stage chip brings it back ----
        kets = page.evaluate("(function(){ var n = document.querySelector('header .brand-name'); var b = getComputedStyle(n, '::before'), a = getComputedStyle(n, '::after'); return { text: n.textContent, bar: parseFloat(b.width) > 0 && b.display === 'inline-block', ket: /svg/.test(a.webkitMaskImage || a.maskImage || ''), title: document.title, orbit: getComputedStyle(document.querySelector('header .brand-mark'), '::before').borderTopStyle }; })()")
        page.wait_for_function("document.querySelectorAll('#qHero .qc').length >= 6", timeout=30000); time.sleep(0.5)
        qv = page.evaluate("""(function(){ var Q = TL.quantum, r = document.getElementById('qHero');
          var tokOf = function(c){ return TL.store.get('solana:' + decodeURIComponent(c.getAttribute('href').split('/token/')[1] || '')); };
          var cards = [...r.querySelectorAll('.qc')].map(function(c){ return c.querySelector('.qc-b b').textContent + ':' + c.querySelector('.qc-word').textContent; });
          var heat = [...r.querySelectorAll('.qc')].map(function(c){ var t = tokOf(c); return t ? Q.heat(t) : -1; });
          var bars = [...r.querySelectorAll('.qc .qc-heat i')].map(function(i){ return parseFloat(i.style.width); });
          var inStore = function(sym){ return TL.store.all().some(function(t){ return t.symbol === sym; }); };
          var ix = Q.index('solana'), tiles = [...r.querySelectorAll('.qh-k')].map(function(k){ return k.querySelector('.qh-l').textContent + '=' + k.querySelector('.qh-v').textContent.trim(); });
          var vol = Q.all('solana').reduce(function(s, t){ return s + (t.vol.h1 || 0); }, 0);
          return { cards: cards, heat: heat, heatSorted: heat.every(function(h, i){ return h >= 0 && (i === 0 || heat[i - 1] >= h); }), bars: bars, pics: [...r.querySelectorAll('.qc .logo img')].filter(function(im){ return im.getAttribute('src'); }).length,
            title: r.querySelector('h2').textContent, tiles: tiles, ix: { n: ix.n, vol1h: ix.vol1h, chg1h: ix.chg1h, up: ix.up, leader: ix.leader && ix.leader.symbol }, vol: vol, fmtVol: TL.util.fmtUsd(vol),
            first: document.getElementById('tabTrenches').firstElementChild.id, heroTop: Math.round(r.getBoundingClientRect().top), ctlFirst: document.querySelector('.controls').firstElementChild.id,
            rugInStore: inStore('QRUG'), rugHidden: (function(){ var t = TL.store.all().filter(function(t){ return t.symbol === 'QRUG'; })[0]; return t ? (TL.ensureVet(t), t._hide || '') : 'not fetched'; })(), nearInStore: inStore('QPIZZA'),
            match: { pizza: Q.match({ name: 'Quantico Pizza', symbol: 'QPIZZA' }), quant: Q.match({ name: 'QuantTrade', symbol: 'QUANT' }), quantity: Q.match({ name: 'Quantity Surveyor', symbol: 'QTY' }), quantAI: Q.match({ name: 'QUANT AI', symbol: 'QAI' }), qday: Q.match({ name: 'Q-Day is coming', symbol: 'QDAY' }), photon: Q.match({ name: 'Photon', symbol: 'PHOTON' }), heis: Q.match({ name: 'Heisenberg', symbol: 'HEIS' }), qubits: Q.match({ name: 'Entangled Qubits', symbol: 'EQ' }), pq: Q.match({ name: 'Post-Quantum Bitcoin', symbol: 'PQBTC' }), willow: Q.match({ name: 'Willow Chip', symbol: 'WILLOW' }), shor: Q.match({ name: "Shor's Algorithm", symbol: 'SHOR' }), short: Q.match({ name: 'Short Squeeze', symbol: 'SHORT' }) },
            btn: document.getElementById('qBtn').textContent.trim() }; })()""")
        page.screenshot(path=str(OUT / 'v221_radar.png'))
        page.click('#qBtn'); time.sleep(1.2)
        qf = page.evaluate("""(function(){ var rows = [...document.querySelectorAll('#feed .row')], Q = TL.quantum;
          var heat = rows.map(function(r){ return Q.heat(TL.store.get(r.dataset.id)); });
          return { pressed: document.getElementById('qBtn').getAttribute('aria-pressed'), syms: rows.map(function(r){ return r.querySelector('.sym').textContent; }), allQuantum: rows.every(function(r){ return !!Q.match(TL.store.get(r.dataset.id)); }),
            flags: rows.filter(function(r){ return r.querySelector('.qflag'); }).length, sorted: heat.every(function(h, i){ return i === 0 || heat[i - 1] >= h; }), rule: document.getElementById('feedRule').textContent,
            stageOff: !document.querySelector('#stageChips [aria-pressed="true"]'), radarBtn: (document.querySelector('#qHero .q-all') || {}).textContent }; })()""")
        page.screenshot(path=str(OUT / 'v220_quantum.png'))
        page.click('#stageChips [data-group="new"]'); time.sleep(0.8)
        qback = page.evaluate("({ pressed: document.getElementById('qBtn').getAttribute('aria-pressed'), rows: document.querySelectorAll('#feed .row').length, stage: (document.querySelector('#stageChips [aria-pressed=\"true\"]') || {}).textContent, radarBtn: (document.querySelector('#qHero .q-all') || {}).textContent })")
        asked = json.loads(urllib.request.urlopen('http://localhost:8787/_quantum').read())['asked']
        qsyms = [c.split(':')[0] for c in qv['cards']]
        print('v2.21 quantum: brand:', json.dumps(kets, ensure_ascii=False), '| radar:', json.dumps(qv, ensure_ascii=False), '| filter:', json.dumps(qf, ensure_ascii=False), '| back:', json.dumps(qback, ensure_ascii=False), '| searched:', asked[:10])
        qOk = kets['text'] == 'Chameleon' and kets['bar'] and kets['ket'] and kets['title'].startswith('|CHAMELEON') and kets['orbit'] == 'solid' \
            and qsyms == ['QCAT', 'QUBIT', 'QUANT', 'QDAY', 'PQDOGE', 'ENTGL'] and qv['heatSorted'] and qv['pics'] == len(qsyms) and qv['bars'][0] == 100 and all(0 < x <= 100 for x in qv['bars']) \
            and 'QCAT:quantum' in qv['cards'] and 'QUANT:quant' in qv['cards'] and 'QDAY:Q-Day' in qv['cards'] and 'PQDOGE:post-quantum' in qv['cards'] and 'ENTGL:entanglement' in qv['cards'] and 'QUBIT:qubit' in qv['cards'] \
            and qv['title'] == 'Quantum radar' and qv['first'] == 'qHero' and qv['heroTop'] < 140 and qv['ctlFirst'] == 'qBtn' \
            and qv['ix']['n'] == 6 and qv['ix']['leader'] == 'QCAT' and qv['ix']['up'] == 5 and qv['ix']['chg1h'] > 0 and ('Traded in the last hour=' + qv['fmtVol']) in qv['tiles'] and 'Coins moving=6' in qv['tiles'] and any(t.startswith('Leading=') and 'QCAT' in t for t in qv['tiles']) \
            and qv['rugInStore'] and qv['rugHidden'] and qv['nearInStore'] and qv['match']['pizza'] is None and qv['match']['quant'] == 'quant' and qv['match']['quantity'] is None and qv['match']['quantAI'] == 'quant' \
            and qv['match']['photon'] is None and qv['match']['heis'] is None and qv['match']['short'] is None and qv['match']['willow'] == 'Willow chip' and qv['match']['shor'] == "Shor's algorithm" \
            and qv['match']['qday'] == 'Q-Day' and qv['match']['qubits'] == 'qubit' and qv['match']['pq'] == 'post-quantum' and 'Quantum 6' in qv['btn'] and 'hot' in qv['btn'] \
            and qf['pressed'] == 'true' and set(qf['syms']) == set(qsyms) and qf['allQuantum'] and qf['flags'] == len(qf['syms']) and qf['sorted'] and 'quantum narrative' in qf['rule'] and qf['stageOff'] and 'Back to the feed' in (qf['radarBtn'] or '') \
            and qback['pressed'] == 'false' and qback['rows'] > 3 and (qback['stage'] or '').startswith('New') and 'All 6 in the feed' in (qback['radarBtn'] or '') and all(w in asked for w in ('quantum', 'qubit', 'quant', 'qday', 'entangled'))
        print('v2.21 quantum radar on top, index and filter | correct:', qOk)
        assert qOk, 'the quantum radar'
        # ---- v1.32: calls. The journal calls a launch at the cap of the moment, a card lands in the corner, the row and the page carry the record ----
        page.evaluate("TL.calls.RULE.minWatch = 3000")  # the test cannot wait the 90 s a real page gives a token before calling it
        page.wait_for_function("TL.calls && TL.calls.list.length > 0 && document.querySelector('#alerts .al.call')", timeout=45000); time.sleep(2.5)  # the journal write is debounced
        callsv = page.evaluate("""(function(){ var CL = TL.calls; var rec = CL.recent('solana', 1)[0]; var row = rec ? document.querySelector('#feed .row[data-id="' + CSS.escape(rec.id) + '"]') : null;
          var al = document.querySelector('#alerts .al.call'); var strip = document.querySelector('#dayBar .callstrip');
          return { calls: CL.list.length, rec: rec && { symbol: rec.symbol, mc: rec.mc, pot: rec.pot, verdict: rec.verdict, status: rec.status, peakX: rec.peakX }, alert: al ? al.textContent.replace(/\\s+/g, ' ').trim() : null, alertHref: al ? al.getAttribute('href') : null,
            strip: strip ? strip.querySelector('.cs-lead').textContent.replace(/\\s+/g, ' ').trim() : null, cards: strip ? strip.querySelectorAll('.cc').length : 0, rowFlag: row ? (row.querySelector('.callflag') || {}).textContent : 'row not on screen',
            stored: !!(JSON.parse(localStorage.getItem('tl.calls1') || '{}').list || []).length, allUnderCap: CL.list.every(function(r){ return r.mc >= CL.RULE.minMc && r.mc <= CL.RULE.maxMc[r.chain]; }) }; })()""")
        print('v1.32 calls:', json.dumps(callsv, ensure_ascii=False))
        page.evaluate("location.hash = TL.ui.tokenHref({ chain: 'solana', address: TL.calls.recent('solana', 1)[0].address })"); time.sleep(1.2)
        callPage = page.evaluate("(function(){ var el = document.querySelector('#tabToken .tp-call'); return el ? el.textContent.replace(/\\s+/g, ' ').trim() : null; })()")
        print('v1.32 token page call record:', callPage)
        # v1.66: every terminal link on the token page carries the team's referral code: GMGN in the path, Axiom after the mint, Photon in its referral path
        refs = page.evaluate("(function(){ var a = [...document.querySelectorAll('#tabToken a[href]')].map(function(x){ return x.getAttribute('href'); }); var addr = TL.calls.recent('solana', 1)[0].address; return { gmgn: a.filter(function(h){ return h.indexOf('gmgn.ai/sol/token/') >= 0; }), axiom: a.filter(function(h){ return h.indexOf('axiom.trade') >= 0; }), photon: a.filter(function(h){ return h.indexOf('photon-sol') >= 0; }), addr: addr }; })()")
        print('v1.66 referral links on the token page:', json.dumps(refs)[:400])
        rOk = bool(refs['gmgn']) and all(h == 'https://gmgn.ai/sol/token/D095yRgq_' + refs['addr'] for h in refs['gmgn']) and refs['axiom'] and all(h == 'https://axiom.trade/t/' + refs['addr'] + '/@chamscope' for h in refs['axiom']) and refs['photon'] and all(h == 'https://photon-sol.tinyastro.io/en/r/@mmet/' + refs['addr'] for h in refs['photon'])
        foot = page.evaluate("(function(){ var el = document.getElementById('footTrade'); return el ? [...el.querySelectorAll('a')].map(function(a){ return a.getAttribute('href') + '|' + a.textContent; }) : []; })()")
        print('v1.67 footer invite links:', foot)
        fOk = 'https://gmgn.ai/?ref=D095yRgq|GMGN' in foot and 'https://axiom.trade/@chamscope|Axiom' in foot and 'https://photon-sol.tinyastro.io/@mmet|Photon' in foot and not any('pump.fun' in x for x in foot)  # v2.10: no pump.fun invite code
        print('v1.66 referral links correct:', bool(rOk and fOk))
        assert rOk and fOk, 'v1.66 referral links regressed'
        page.evaluate("location.hash = '#/'"); time.sleep(0.8)
        cOk = callsv['calls'] >= 1 and callsv['rec'] and callsv['alert'] and 'CALL' in callsv['alert'] and 'at $' in callsv['alert'] and 'potential' in callsv['alert'] and callsv['alertHref'] and callsv['strip'] and 'Calls' in callsv['strip'] and callsv['cards'] >= 1 \
            and callsv['stored'] and callsv['allUnderCap'] and callPage and 'Called' in callPage and 'at $' in callPage and 'now $' in callPage and (callsv['rowFlag'] == 'row not on screen' or 'CALL' in (callsv['rowFlag'] or ''))
        print('v1.32 calls correct:', cOk)
        assert cOk, 'call system regressed'
        # ---- v1.47: a call is made after graduation, never on the curve. The record carries the graduation, the wait and what the chart said;
        # the curve movers of the mock (JupRecent09/17: five-figure hourly volume while still bonding) are never called; the journal drops and
        # never merges the records of the older rules (v < 3); the card and the page say how long after graduation the call came ----
        v147 = page.evaluate("""(function(){ var CL = TL.calls, rec = CL.recent('solana', 1)[0], t = rec && TL.store.get(rec.id);
          var movers = TL.store.all().filter(function(x){ return /JupRecent(09|17)/.test(x.address); });
          var old = { v: 2, id: 'solana:OldRule', chain: 'solana', address: 'OldRule', symbol: 'OLD', at: Date.now() - 60000, mc: 20000, peakMc: 25000, peakX: 1.25, nowMc: 22000, nowX: 1.1, status: 'open', stage: 1, src: 'local' };
          var merged = CL.merge([old], 'server');
          return { symbol: rec.symbol, afterMin: TL.util.isNum(rec.gradAt) ? Math.round((rec.at - rec.gradAt) / 60000) : null, gradMc: rec.gradMc, hold: rec.hold, vol15: rec.vol15, gradWhy: rec.gradWhy, v: rec.v, calls: CL.list.length,
            graduated: !!(t && t.complete), state: t ? CL.gradState(t) : null, movers: movers.map(function(x){ return { s: x.symbol, called: !!CL.byId[x.id], state: CL.gradState(x) }; }),
            oldMerged: merged, oldKept: !!CL.byId['solana:OldRule'], words: CL.words(rec), cooldown: CL.canCall('solana'), kind: rec.kind, rule: { requireGrad: CL.RULE.requireGrad, wait: CL.RULE.bond.wait, window: CL.RULE.bond.window, perDay: CL.RULE.maxPerDay } }; })()""")
        print('v1.47 graduation rule:', json.dumps(v147, ensure_ascii=False))
        page.evaluate("location.hash = TL.ui.tokenHref({ chain: 'solana', address: TL.calls.recent('solana', 1)[0].address })"); time.sleep(1.0)
        gradPage = page.evaluate("(function(){ var el = document.querySelector('#tabToken .tp-call'); return el ? el.textContent.replace(/\\s+/g, ' ').trim() : ''; })()")
        page.evaluate("location.hash = '#/'"); time.sleep(0.6)
        # v2.10: a bond call 4 to 30 minutes after graduation (the mock's GGOOD graduated 25 minutes ago): the record says it was a bond call
        v147ok = v147['symbol'] == 'GGOOD' and v147['calls'] == 1 and v147['graduated'] and v147['afterMin'] is not None and 4 <= v147['afterMin'] <= 30 and v147['v'] == 3 and v147['hold'] is not None and v147['hold'] >= 0.7 \
            and v147['kind'] == 'bond' and 'holding' in (v147['gradWhy'] or '') and len(v147['movers']) == 2 and not any(m['called'] for m in v147['movers']) and all(m['state'] == 'not graduated' for m in v147['movers']) \
            and v147['oldMerged'] == 0 and not v147['oldKept'] and 'after graduation' in v147['words'] and 'min ago' in v147['cooldown'] and v147['rule']['requireGrad'] and v147['rule']['wait'] == 240000 and 'after graduation' in gradPage
        print('v1.47 graduation rule correct:', v147ok, '| page:', gradPage[:120])
        assert v147ok, 'graduation rule regressed'
        # ---- v1.41: call cards can be switched off with the bell, and never show over the BTC Machine, Course and Poly Smart tabs ----
        v141 = page.evaluate("""(function(){ var out = {}; var CL = TL.calls, rec = CL.recent('solana', 1)[0], bell = document.querySelector('#bellBtn');
          bell.click(); out.offPressed = bell.getAttribute('aria-pressed'); out.stored = localStorage.getItem('tl.alerts'); out.chipOff = !!document.querySelector('#alertsChip');
          document.querySelectorAll('#alerts .al').forEach(function(e){ e.remove(); });
          TL.ui.alert(rec, 'milestone', 2); out.cardWhileOff = document.querySelectorAll('#alerts .al').length;
          bell.click(); out.onPressed = bell.getAttribute('aria-pressed'); out.chipOn = !!document.querySelector('#alertsChip');
          TL.ui.state.tab = 'btc'; TL.ui.alert(rec, 'milestone', 3); out.cardOnBtc = document.querySelectorAll('#alerts .al').length;
          TL.ui.state.tab = 'trenches'; TL.ui.alert(rec, 'milestone', 5); out.cardOnTrenches = document.querySelectorAll('#alerts .al').length;
          out.rule = { minMc: CL.RULE.minMc, minHolders: CL.RULE.minHolders, minAge: CL.RULE.minAge, weakOnCalled: CL.weak(TL.store.get(rec.id)) }; out.why = rec.why;
          out.v2 = CL.list.every(function (r) { return r.demo || r.v >= 2; }); // v1.42: every record carries the rule it was made under
          // v1.42: a rugged call is counted in the strip's summary but never shown as a card
          var fake = { v: 2, id: 'solana:RugFake', chain: 'solana', address: 'RugFake', symbol: 'RUGF', at: Date.now() - 60000, mc: 20000, peakMc: 25000, peakX: 1.25, nowMc: 2000, nowX: 0.1, status: 'rugged', stage: 1, src: 'local', logo: '' };
          CL.list.push(fake); CL.byId[fake.id] = fake; TL.ui.renderDay();
          out.rugHidden = !document.querySelector('#dayBar .cc[href*="RugFake"]') && /1 rugged/.test(document.querySelector('#dayBar .cs-lead').textContent);
          CL.list.splice(CL.list.indexOf(fake), 1); delete CL.byId[fake.id]; TL.ui.renderDay();
          return out; })()""")
        print('v1.41 call cards:', json.dumps(v141, ensure_ascii=False))
        v141ok = v141['offPressed'] == 'false' and v141['stored'] == '"off"' and v141['chipOff'] and v141['cardWhileOff'] == 0 and v141['onPressed'] == 'true' and not v141['chipOn'] and v141['cardOnBtc'] == 0 and v141['cardOnTrenches'] == 1 \
            and v141['rule']['minMc'] >= 9000 and v141['rule']['minHolders'] >= 30 and v141['rule']['minAge'] >= 240000 and isinstance(v141['why'], list) and len(v141['why']) >= 1 and v141['v2'] and v141['rugHidden']
        print('v1.41 call cards correct:', v141ok)
        assert v141ok, 'call card switch or tab gating regressed'
        # ---- v1.33: the SUPER case. A token met late at $18.5K that did $140K an hour ago is not a call: its last trades are read first.
        # A graduated token far under its graduation cap is RUGGED without any history at all. ----
        page.wait_for_function("(function(){ var t = TL.store.get('solana:LateDumpxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump'); return t && t._callCheck && t._callCheck.state !== 'pending'; })()", timeout=60000); time.sleep(0.5)
        dump = page.evaluate("""(function(){ var t = TL.store.get('solana:LateDumpxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump'), g = TL.store.get('solana:GradDumpxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump');
          TL.ensureVet(t); if (g) TL.ensureVet(g);
          return { late: { firstAt: !!t._firstAt, check: t._callCheck && t._callCheck.state, why: t._callCheck && t._callCheck.why, athMc: t.athMc, athSrc: t.athSrc, mc: t.mc, verdict: t.verdict, hidden: t._hide, called: !!TL.calls.byId[t.id], isCall: TL.calls.isCall(t) },
            grad: g && { mc: g.mc, gradCap: TL.gradCapUsd(g), verdict: g.verdict, hidden: g._hide, called: !!TL.calls.byId[g.id], isCall: TL.calls.isCall(g), rugged: TL.rugged(g) },
            neverCalled: !TL.calls.list.some(function(r){ return /LateDump|GradDump/.test(r.address); }) }; })()""")
        print('v1.33 SUPER case:', json.dumps(dump, ensure_ascii=False))
        L, G = dump['late'], dump['grad']
        dOk = L['check'] == 'refused' and 'peaked at' in (L['why'] or '') and L['athMc'] and L['athMc'] > 100000 and L['athSrc'] == 'recent trades' and not L['called'] and not L['isCall'] \
            and (L['verdict'] == 'RUGGED' if L['mc'] <= 28000 else True) and G and G['verdict'] == 'RUGGED' and G['rugged'] and 'graduated at' in (G['rugged'] or '') and not G['called'] and not G['isCall'] and dump['neverCalled']
        print('v1.33 SUPER case correct:', dOk)
        assert dOk, 'late-met dump was called or not recognised'
        # ---- v1.34: ten wallets owning most of what circulates is hidden and never called (the TAX case); search finds anything; a wallet signs in ----
        conc = page.evaluate("""(function(){ var t = TL.store.get('solana:ConcTokxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump'); if (!t) return null; TL.ensureVet(t);
          return { top10: t.top10, circ: TL.circShare(t), t10c: TL.top10circ(t), bar: TL.top10circBar(t), hidden: t._hide, verdict: t.verdict, isCall: TL.calls.isCall(t), called: !!TL.calls.byId[t.id], flag: (t._flags || []).filter(function(f){ return f.key === 'top10c'; }).map(function(f){ return f.label + (f.hard ? ' (hard)' : ''); }) }; })()""")
        print('v1.34 concentration:', json.dumps(conc))
        cOk2 = conc and conc['t10c'] and conc['t10c'] > 0.7 and 'in circulation' in (conc['hidden'] or '') and not conc['isCall'] and not conc['called'] and conc['flag']
        page.fill('#search', 'conc'); time.sleep(0.5)
        srch = page.evaluate("""(function(){ var d = document.getElementById('searchDrop'); var rows = [...d.querySelectorAll('.sr')]; return { shown: !d.hidden, n: rows.length, first: rows[0] ? rows[0].textContent.replace(/\\s+/g, ' ').trim().slice(0, 140) : null, href: rows[0] ? rows[0].dataset.href : null }; })()""")
        print('v1.34 search by ticker:', json.dumps(srch, ensure_ascii=False))
        page.fill('#search', 'JupRecent03xxxxxxxxxxxxxxxxxxxxxxxxxxxxpump'); time.sleep(0.5)
        srch2 = page.evaluate("""(function(){ var d = document.getElementById('searchDrop'); var rows = [...d.querySelectorAll('.sr')]; return { n: rows.length, first: rows[0] ? rows[0].textContent.replace(/\\s+/g, ' ').trim().slice(0, 80) : null }; })()""")
        page.fill('#search', 'Unknown11111111111111111111111111111111111'); time.sleep(0.5)
        srch3 = page.evaluate("""(function(){ var d = document.getElementById('searchDrop'); var rows = [...d.querySelectorAll('.sr')]; return { n: rows.length, open: rows[0] ? rows[0].textContent.replace(/\\s+/g, ' ').trim().slice(0, 60) : null, href: rows[0] ? rows[0].dataset.href : null, smart: rows[1] ? rows[1].dataset.href : null }; })()""")
        print('v1.34 search by contract:', json.dumps(srch2), '| unknown contract:', json.dumps(srch3))
        page.keyboard.press('Escape'); page.fill('#search', ''); page.evaluate("TL.ui.state.q = ''; TL.ui.renderAll()"); time.sleep(0.3)
        sOk = srch['shown'] and srch['n'] >= 1 and 'CONC' in (srch['first'] or '') and 'hidden' in (srch['first'] or '') and srch2['n'] >= 1 and 'JT3' in (srch2['first'] or '') and srch3['n'] == 2 and 'Open' in (srch3['open'] or '') and '/token/' in (srch3['href'] or '') and '#/smart/sol/' in (srch3['smart'] or '')
        # v1.94: a wallet in the page: a stub of Phantom that only connects (the site asks nothing else now: no message, no account server)
        page.evaluate("""(function(){ if (window.__walletAddr) return; var addr = 'Phan' + '7'.repeat(40); window.__walletAddr = addr; window.__connects = [];
          window.solana = { isPhantom: true, publicKey: null, connect: async function (o) { window.__connects.push(o || null); if (o && o.onlyIfTrusted && !window.__trusted) throw new Error('not trusted'); window.__trusted = true; window.solana.publicKey = { toString: function () { return addr; } }; return { publicKey: window.solana.publicKey }; }, disconnect: async function () { window.__trusted = false; }, signMessage: async function () { window.__signedMsg = true; throw new Error('no signing expected'); } };
          window.ethereum = { request: function () { window.__eth = true; return Promise.reject(new Error('no EVM wallet expected')); } }; })()""")
        time.sleep(0.3); page.click('#acctBtn'); time.sleep(0.3)
        menu0 = page.evaluate("document.getElementById('acctMenu').textContent.replace(/\\s+/g, ' ').trim().slice(0, 200)")
        wallets0 = page.evaluate("[...document.querySelectorAll('#acctMenu [data-ac=in]')].map(function (b) { return b.textContent.replace(/\\s+/g, ' ').trim(); })")
        page.click('#acctMenu [data-ac="in"]'); time.sleep(1.0)
        acct = page.evaluate("""(function(){ var AC = TL.account; return { signed: AC.signedIn(), addr: AC.session && AC.session.address, wallet: AC.session && AC.session.wallet, hasToken: !!(AC.session && AC.session.token), configured: AC.configured(), btn: document.getElementById('acctBtn').textContent, stored: !!localStorage.getItem('tl.session1'), signedMsg: !!window.__signedMsg, eth: !!window.__eth }; })()""")
        print('v1.94 Phantom sign-in:', json.dumps(acct), '| menu before:', menu0[:120], '| wallets offered:', wallets0)
        page.evaluate("TL.ui.state.tab = 'trenches'; location.hash = '#/'"); time.sleep(0.5)
        page.locator('#feed .row .star').first.click(); time.sleep(1.0)
        import urllib.request as _u2
        synced = json.loads(_u2.urlopen('http://localhost:8787/_account').read())
        watched = page.evaluate("Object.keys(JSON.parse(localStorage.getItem('tl.watch') || '{}')).length")
        print('v1.94 the watchlist stays in this browser, no account server is asked:', watched, json.dumps(synced)[:160])
        wOk = acct['signed'] and acct['addr'] == page.evaluate('window.__walletAddr') and not acct['hasToken'] and not acct['configured'] and acct['wallet'] == 'Phantom' and acct['stored'] and not acct['signedMsg'] and not acct['eth'] and acct['btn'] == acct['addr'][:4] + '…' + acct['addr'][-4:] and wallets0 == ['Phantom Solana'] and 'Sign in with Phantom' in menu0 and watched >= 1 and synced.get('puts', 0) == 0 and not synced.get('users')
        page.locator('#feed .row .star').first.click(); time.sleep(0.5)  # unstar again so the later watchlist checks start clean
        # the second part of the site: the tab probes the terminal; without it, the note says how to start it
        page.evaluate("TL.CONFIG.btcServer = 'http://localhost:8811'"); page.click('#siteTabs [data-tab="btc"]'); time.sleep(6.5)
        embed = page.evaluate("""(function(){ var el = document.getElementById('tabBtc'); return { shown: !el.hidden, tab: TL.ui.state.tab, hash: location.hash, note: el.querySelector('.embed-note') ? el.querySelector('.embed-note').textContent.replace(/\\s+/g, ' ').trim().slice(0, 120) : null, frame: !!el.querySelector('iframe'), retry: !!document.getElementById('embedRetry') }; })()""")
        print('v1.34 BTC tab without the server:', json.dumps(embed))
        eOk = embed['shown'] and embed['tab'] == 'btc' and embed['hash'] == '#/btc' and embed['note'] and 'did not answer' in embed['note'] and embed['retry'] and not embed['frame']
        page.click('#siteTabs [data-tab="trenches"]'); time.sleep(0.5)
        print('v1.34 correct:', {'concentration': bool(cOk2), 'search': bool(sOk), 'wallet': bool(wOk), 'embed': bool(eOk)})
        assert cOk2 and sOk and wOk and eOk, 'v1.34 regressed'
        page.click('#stageChips [data-group="graduated"]'); time.sleep(0.6)
        print('SOL Graduated:', json.dumps(feed_state(page), ensure_ascii=False))
        page.click('#stageChips [data-group="almost"]'); time.sleep(0.4)
        print('SOL Almost:', json.dumps(feed_state(page), ensure_ascii=False))
        page.click('#stageChips [data-group="top"]'); page.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=30000); time.sleep(0.5)
        print('SOL Top:', page.locator('#feed .row').count(), '| first:', page.evaluate("[...document.querySelectorAll('#feed .row')].slice(0,3).map(r => r.querySelector('.sym').textContent + '|' + r.querySelector('.cell.mc .v').textContent + '|' + r.querySelector('.age').textContent)"), '| no stables:', page.evaluate("TL.ui.visible().every(t => !(t.tags||[]).includes('stable'))"), '| all 1d-1M and $1M+:', page.evaluate("TL.ui.visible().every(t => Date.now() - t.createdAt >= 864e5 && Date.now() - t.createdAt <= 30*864e5 && t.mc >= 1e6)"), '| rule:', page.inner_text('#feedRule'))
        print('SOL Top alive:', page.evaluate("TL.ui.visible().every(t => t.vol.h24 >= 20000 && t.liq >= 20000)"), '| dead TOP6 hidden:', page.evaluate("TL.ui.visible().every(t => t.symbol !== 'TOP6') + ' (' + TL.ensureVet(TL.store.all().filter(t => t.symbol === 'TOP6')[0])._hide + ')'"), '| fresh hot coin in:', page.evaluate("TL.ui.visible().some(t => t.symbol === 'HOTFRESH')"), '| 400-day hot coin out:', page.evaluate("!TL.store.all().some(t => t.symbol === 'HOTOLD' && t.top)"), '| age switch shown:', page.evaluate("!document.getElementById('topAge').hidden"))
        page.click('#topAge [data-age="30"]'); time.sleep(0.4)
        print('SOL Top 1M:', page.locator('#feed .row').count(), '| all under 30 days:', page.evaluate("TL.ui.visible().every(t => Date.now() - t.createdAt <= 30*864e5)"), '| chip:', page.inner_text('#stageChips [data-group=\"top\"]'))
        page.select_option('#sort', 'new'); time.sleep(0.3)
        ages = page.evaluate("TL.ui.visible().map(t => t.createdAt)")
        print('SOL Top newest first:', all(ages[i] >= ages[i+1] for i in range(len(ages)-1)), '| rule:', page.inner_text('#feedRule'))
        page.select_option('#sort', 'big'); page.click('#topAge [data-age="180"]'); time.sleep(0.3)
        page.click('#stageChips [data-group="graduated"]'); time.sleep(0.4); print('SOL Migrated excludes old:', page.evaluate("TL.ui.visible().every(t => !t.top)"), '| rows:', page.locator('#feed .row').count())
        page.click('#netSwitch [data-net="robinhood"]'); time.sleep(0.6)
        print('HOOD chips:', feed_state(page)['chips'], '| switch pressed:', page.evaluate("document.querySelector('#netSwitch [data-net=\"robinhood\"]').getAttribute('aria-pressed')"))
        print('HOOD first rows:', page.evaluate("[...document.querySelectorAll('#feed .row')].slice(0,3).map(r => r.querySelector('.sym').textContent + ' | ' + r.querySelector('.facts-line').textContent.trim() + ' | ' + r.querySelector('.cell.mc .v').textContent + ' | holders ' + r.querySelector('.cell.hold .v').textContent + ' | vol ' + r.querySelector('.cell.vol .v').textContent)"))
        page.click('#stageChips [data-group="graduated"]'); time.sleep(2.5)
        print('HOOD Graduated:', json.dumps(feed_state(page), ensure_ascii=False))
        page.click('#stageChips [data-group="top"]'); page.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=30000); time.sleep(0.5)
        print('HOOD Top:', page.locator('#feed .row').count(), '| first:', page.evaluate("[...document.querySelectorAll('#feed .row')].slice(0,3).map(r => r.querySelector('.sym').textContent + '|' + r.querySelector('.cell.mc .v').textContent + '|' + r.querySelector('.cell.hold .v').textContent)"), '| no majors/stocks:', page.evaluate("TL.ui.visible().every(t => !/NVDA|LINK|APE|TAO|1INCH|SUSHI|USDE|WETH|CBBTC|NPC|MGLO/.test(t.symbol))"))
        print('HOOD bytecode check:', page.evaluate("(function(){ var sy = TL.ui.visible().map(function(t){ return t.symbol; }); return { mintable_HTM7_hidden: sy.indexOf('HTM7') < 0, renounced_HTM8_shown: sy.indexOf('HTM8') >= 0, proxy_HTM9_hidden: sy.indexOf('HTM9') < 0, clean_HTM2_shown: sy.indexOf('HTM2') >= 0, reasons: ['HTM7','HTM9'].map(function(x){ var t = TL.store.all().filter(function(o){ return o.symbol === x; })[0]; return t ? TL.ensureVet(t)._hide : 'missing'; }) }; })()"))
        page.click('#stageChips [data-group="graduated"]'); time.sleep(0.4)
        page.locator('#feed .row').first.locator('.cell.mc').click(); page.wait_for_function("!document.getElementById('tabToken').hidden", timeout=5000); time.sleep(2.5)
        print('HOOD token page:', page.evaluate("location.hash").split('/token/')[0], '|', page.inner_text('#tpHead')[:120].replace('\n', ' | '), '| checks:', page.locator('#tpChecks .checks .c').count(), '| holders rows:', page.locator('#tpHolders .th-row').count(), '| trades note:', page.inner_text('#tpTradesNote'), '| title:', page.title())
        page.go_back(); time.sleep(0.6)
        print('back to the feed:', page.evaluate("!document.getElementById('tabTrenches').hidden && document.getElementById('tabToken').hidden"), '| group kept:', page.evaluate("TL.ui.state.group"))
        # pending bar simulation: inject a streamed token through the store
        page.click('#netSwitch [data-net="solana"]'); page.click('#stageChips [data-group="new"]'); time.sleep(0.5)
        page.evaluate('window.scrollTo(0,0)')
        # a launch that is not checked yet never shows; the same launch shows the moment its record arrives
        page.evaluate("""() => { const t = TL.store.upsert({chain:'solana', address:'TestStreamXYZpump', name:'Streamed', symbol:'STRM', launchpad:'pump.fun', logo: 'http://localhost:8787/img/stream.png', createdAt: Date.now(), curve: 0.02, mc: 3000, dev:{address:'devStreamA', pct: 0.02}, devInit: 0.02, holders: 1, holdersSrc: 'stream', mintAuth: false, freezeAuth: false, lpLocked: true}); TL.ui.offer(t); }""")
        time.sleep(0.5)
        print('unchecked launch hidden:', page.evaluate("!document.querySelector('#feed .row[data-id=\"solana:TestStreamXYZpump\"]')"))
        page.evaluate("""() => { const t = TL.store.upsert({chain:'solana', address:'TestStreamXYZpump', checkedAt: Date.now(), holders: 14, holdersSrc: 'jupiter', dev: {address:'devStreamA', launches: 1, graduated: 0, pct: 0.02}, top10: 0.08, tx: {m5:{b:9,s:1}, h1:{b:9,s:1}}}); TL.ui.offer(t); }""")
        page.wait_for_selector('#feed .row[data-id="solana:TestStreamXYZpump"]', timeout=10000); time.sleep(0.3)  # v2.10: it lands once its picture has loaded
        print('v2.10 the streamed launch landed with its picture:', page.evaluate("!!document.querySelector('#feed .row[data-id=\"solana:TestStreamXYZpump\"] .logo img[src]')"))
        print('live insert first row:', page.evaluate("document.querySelector('#feed .row .sym').textContent"), '| arrive class:', page.evaluate("document.querySelector('#feed .row').classList.contains('arrive')"), '| verdict:', page.evaluate("TL.store.get('solana:TestStreamXYZpump').verdict"))
        # the record turns bad while the cursor sits on the row: serial deployer -> the row leaves within one sweep, no full render needed
        page.hover('#feed .row[data-id="solana:TestStreamXYZpump"] .cell.mc'); page.mouse.move(700, 330); time.sleep(0.2)
        page.evaluate("""() => { TL.store.upsert({chain:'solana', address:'TestStreamXYZpump', dev: {address:'devStreamA', launches: 9, graduated: 0}}); }""")
        time.sleep(2.3)
        print('serial deployer row removed under the cursor:', page.evaluate("!document.querySelector('#feed .row[data-id=\"solana:TestStreamXYZpump\"]')"), '| reason:', page.evaluate("TL.ensureVet(TL.store.get('solana:TestStreamXYZpump'))._hide"))
        # a clean one, then the dev's balance jumps to 15% (Jupiter devBalancePercentage)
        page.evaluate("""() => { const t = TL.store.upsert({chain:'solana', address:'TestCleanXYZpump', name:'Clean', symbol:'CLEAN', launchpad:'pump.fun', logo: 'http://localhost:8787/img/clean.png', createdAt: Date.now(), curve: 0.04, mc: 4000, dev:{address:'devClean', pct: 0.02, launches: 1, graduated: 0}, holders: 16, holdersSrc: 'jupiter', top10: 0.09, mintAuth: false, freezeAuth: false, lpLocked: true, checkedAt: Date.now(), tx: {m5:{b:8,s:1}, h1:{b:8,s:1}}}); TL.ui.offer(t); }""")
        time.sleep(1.5); shown = page.evaluate("!!document.querySelector('#feed .row[data-id=\"solana:TestCleanXYZpump\"]')")
        page.evaluate("""() => { TL.store.upsert({chain:'solana', address:'TestCleanXYZpump', dev: {pct: 0.15}}); }""")
        time.sleep(2.3)
        print('clean shown:', shown, '| dev 15% removed:', page.evaluate("!document.querySelector('#feed .row[data-id=\"solana:TestCleanXYZpump\"]')"), '| reason:', page.evaluate("TL.ensureVet(TL.store.get('solana:TestCleanXYZpump'))._hide"))
        # a copy wave from one wallet (three "Save Kate" in a second): none of them shows
        page.evaluate("""() => { ['TestKateAAApump','TestKateBBBpump','TestKateCCCpump'].forEach(function (a, i) { const t = TL.store.upsert({chain:'solana', address:a, name:'Save Kate', symbol:'Kate', launchpad:'pump.fun', createdAt: Date.now() - 16000 + i * 300, curve: 0.01, mc: 2790, dev:{address:'devKate', pct: 0.0, launches: 2, graduated: 0}, holders: 2, holdersSrc: 'jupiter', mintAuth: false, freezeAuth: false, lpLocked: true, checkedAt: Date.now()}); TL.ui.offer(t); }); }""")
        time.sleep(2.3)
        print('copy wave hidden:', page.evaluate("['TestKateAAApump','TestKateBBBpump','TestKateCCCpump'].every(a => !document.querySelector('#feed .row[data-id=\"solana:' + a + '\"]'))"), '| reasons:', page.evaluate("['TestKateAAApump','TestKateBBBpump','TestKateCCCpump'].map(a => TL.ensureVet(TL.store.get('solana:' + a))._hide)"))
        print('zero means unknown:', page.evaluate("(function(){ var t = TL.blank('solana','TestZero'+'x'.repeat(34)); t.ready=true; t.createdAt=Date.now()-50000; t.holders=6; t.top10=0; t.holdersDelta1h=50; t.mc=268; var sc=TL.score(t); return { top10rules: sc.reasons.safety.filter(function(r){return /Top 10/.test(r.label);}).length, holderrules: sc.reasons.momentum.filter(function(r){return /holders/.test(r.label);}).length, unknownHasTop10: sc.unknown.indexOf('top10') >= 0 }; })()"))
        # ---- v1.24: the cap a chart shows, a token that is already over, and runners that stay clean ----
        cap = page.evaluate("""(function(){
          var mk = function (a, o) { var t = TL.blank('solana', a); t.ready = true; t.launchpad = 'pump.fun'; t.createdAt = Date.now() - 6e5; Object.keys(o).forEach(function(k){ t[k] = o[k]; }); return t; };
          // a curve token as an index API reports it: the price is right, the *circulating* cap is a hundredth of the real one
          var curve = mk('CircCap' + 'p'.repeat(37) + 'pump', { price: 4.85e-6, mc: 62, mcCirc: 62, liq: 7 });
          TL.capFix(curve);
          // an established coin keeps its own reported cap: it can have a float and vesting
          var top = mk('TopCoin' + 'p'.repeat(37), { price: 0.002, mc: 2.4e6, top: true, supply: 5e9 });
          TL.capFix(top);
          return { curveMc: Math.round(curve.mc), curveSrc: curve.capSrc, topMc: top.mc };
        })()""")
        print('v1.24 cap from price x supply:', cap, '| fixed:', cap['curveMc'] == 4850 and cap['topMc'] == 2.4e6)
        rug = page.evaluate("""(function(){
          var mk = function (a, o) { var t = TL.blank('solana', a); t.ready = true; t.launchpad = 'pump.fun'; t.checkedAt = Date.now(); t.holders = 240; t.createdAt = Date.now() - 3e6; t.mintAuth = false; t.freezeAuth = false; t.lpLocked = true; t.tx = { m5: {b:2,s:9}, h1: {b:20,s:60}, h6: null, h24: null }; t.vol = { m5: 900, h1: 9000, h6: null, h24: null }; Object.keys(o).forEach(function(k){ t[k] = o[k]; }); return t; };
          var t = mk('Rugged1' + 'r'.repeat(37) + 'pump', { mc: 40000, mcFirst: 4300, athMc: 900000, complete: true, graduatedAt: Date.now() - 2e6 });
          TL.vet(t);
          var fine = mk('Alive11' + 'a'.repeat(37) + 'pump', { mc: 700000, mcFirst: 4300, athMc: 900000, complete: true, graduatedAt: Date.now() - 2e6 });
          TL.vet(fine);
          return { rugVerdict: t.verdict, rugHidden: !!t._hide, rugWhy: (t.scores.rugged || '').slice(0, 40), aliveVerdict: fine.verdict, aliveShown: !fine._hide };
        })()""")
        print('v1.24 rugged status:', rug, '| correct:', rug['rugVerdict'] == 'RUGGED' and rug['rugHidden'] and rug['aliveVerdict'] != 'RUGGED')
        run = page.evaluate("""(function(){
          var before = TL.dayOf('solana').runners;
          var mk = function (a, o) { var t = TL.store.upsert(Object.assign({ chain: 'solana', address: a, launchpad: 'pump.fun', createdAt: Date.now() - 12e5, holders: 300, mintAuth: false, freezeAuth: false, lpLocked: true, checkedAt: Date.now() }, o)); t.ready = true; t._dayCounted = true; t.mcFirst = 4300; return t; };
          var scam = mk('ScamRun' + 's'.repeat(37) + 'pump', { mc: 420000, sus: true });
          scam.athMc = 420000; TL.vet(scam);
          var good = mk('GoodRun' + 'g'.repeat(37) + 'pump', { mc: 380000, vol: { h1: 90000 }, tx: { h1: { b: 400, s: 300 } } });
          good.athMc = 380000; TL.vet(good);
          var d = TL.dayOf('solana');
          return { scamRunner: !!scam.runner, goodRunner: !!good.runner, scamInList: (d.list || []).some(function(r){ return r.id === scam.id; }), bestIsScam: !!(d.best && d.best.id === scam.id), added: d.runners - before };
        })()""")
        print('v1.24 scam never a runner:', run, '| correct:', run['scamRunner'] is False and run['scamInList'] is False and run['bestIsScam'] is False)
        # v1.68: a bot-pumped ramp (Jupiter organic score near zero) or a seven-figure cap on a pool under 2% of it is never a runner, and is dropped once the numbers show it
        ramp = page.evaluate("""(function(){
          var mk = function (a, o) { var t = TL.store.upsert(Object.assign({ chain: 'solana', address: a, launchpad: 'pump.fun', createdAt: Date.now() - 12e5, holders: 4000, mintAuth: false, freezeAuth: false, lpLocked: true, checkedAt: Date.now(), complete: true, graduatedAt: Date.now() - 6e6, vol: { h1: 9000, h24: 300000 }, tx: { h1: { b: 170, s: 110 } } }, o)); t.ready = true; t._dayCounted = true; t.mcFirst = 4300; return t; };
          var bot = mk('BotRamp' + 'b'.repeat(37) + 'pump', { mc: 8490000, athMc: 8490000, liq: 133900, organic: 0 });
          TL.vet(bot);
          var thin = mk('ThinPool' + 't'.repeat(36) + 'pump', { mc: 11820000, athMc: 11820000, liq: 157600, organic: 60 });
          TL.vet(thin);
          var ok = mk('RealRun' + 'r'.repeat(37) + 'pump', { mc: 2000000, athMc: 2000000, liq: 180000, organic: 55 });
          TL.vet(ok);
          var d = TL.dayOf('solana'); var clean = TL.dayClean(d.list || []);
          // a runner that was flagged before the organic score arrived leaves the list when the score does
          var late = mk('LateBot' + 'l'.repeat(37) + 'pump', { mc: 3000000, athMc: 3000000, liq: 200000, organic: 70 }); TL.vet(late); var wasRunner = !!late.runner; late.organic = 1; TL.vet(late); var cleaned = TL.dayClean(TL.dayOf('solana').list || []);
          return { botWhy: TL.botPumped(bot), botRunner: !!bot.runner, thinWhy: TL.botPumped(thin), thinRunner: !!thin.runner, okRunner: !!ok.runner, okWhy: TL.botPumped(ok), inList: clean.some(function(r){ return r.id === bot.id || r.id === thin.id; }), lateWas: wasRunner, lateNow: !!late.runner, lateListed: cleaned.some(function(r){ return r.id === late.id; }) };
        })()""")
        rampOk = 'bot trading' in ramp['botWhy'] and ramp['botRunner'] is False and 'liquidity' in ramp['thinWhy'] and ramp['thinRunner'] is False and ramp['okRunner'] is True and ramp['okWhy'] == '' and ramp['inList'] is False and ramp['lateWas'] is True and ramp['lateNow'] is False and ramp['lateListed'] is False
        print('v1.68 bot-pumped ramps are never runners:', ramp, '| correct:', bool(rampOk))
        assert rampOk, 'v1.68 runner filter regressed'
        winf = page.evaluate("""(function(){
          var t = TL.blank('solana', 'Quiet11' + 'q'.repeat(37) + 'pump');
          t.createdAt = Date.now() - 3 * 3600 * 1000; t.tx = { m5: { b: 0, s: 0 }, h1: { b: 0, s: 0 }, h6: { b: 4, s: 9 }, h24: { b: 4, s: 9 } }; t.vol = { m5: 0, h1: 0, h6: 800, h24: 800 };
          var live = TL.blank('solana', 'Busy111' + 'b'.repeat(37) + 'pump');
          live.createdAt = t.createdAt; live.tx = { m5: { b: 3, s: 1 }, h1: { b: 30, s: 12 }, h6: null, h24: null }; live.vol = { m5: 400, h1: 5000, h6: null, h24: null };
          var young = TL.blank('solana', 'Young11' + 'y'.repeat(37) + 'pump'); young.createdAt = Date.now() - 60000;
          return { quiet5m: TL.activeIn(t, 'm5'), quiet1h: TL.activeIn(t, 'h1'), quiet6h: TL.activeIn(t, 'h6'), live1h: TL.activeIn(live, 'h1'), young: TL.activeIn(young, 'm5'), day: TL.activeIn(t, 'h24') };
        })()""")
        dump = page.evaluate("""(function(){
          var mk = function (a, o) { var t = TL.blank('solana', a); t.ready = true; t.name = 'Probe'; t.symbol = 'PRB'; t.launchpad = 'pump.fun'; t.checkedAt = Date.now(); t.createdAt = Date.now() - 6e5; t.holdersSrc = 'jupiter'; t.mintAuth = false; t.freezeAuth = false; t.lpLocked = true; Object.keys(o).forEach(function(k){ t[k] = o[k]; }); return t; };
          // the screenshot case: seconds old, sixty trades, two holders, the holder count collapsed inside the hour
          var gone = mk('Dumped1' + 'd'.repeat(37) + 'pump', { createdAt: Date.now() - 34000, holders: 2, holdersDelta1h: -83, mc: 3270, athMc: 6410, mcFirst: 4300, liq: 6890, tx: { m5: {b:29,s:34}, h1: {b:29,s:34}, h6: null, h24: null }, vol: { m5: 3950, h1: 3950 } });
          TL.vet(gone);
          // nobody left after the trades: same token an hour later, without the holder delta
          var empty = mk('Empty11' + 'e'.repeat(37) + 'pump', { holders: 1, mc: 3000, tx: { h1: { b: 20, s: 60 } }, vol: { h1: 4000 } });
          TL.vet(empty);
          // a healthy young token with the same shape of numbers must not be touched
          var ok = mk('Health1' + 'h'.repeat(37) + 'pump', { holders: 140, holdersDelta1h: 120, mc: 38000, athMc: 41000, mcFirst: 4300, tx: { h1: { b: 220, s: 90 } }, vol: { h1: 42000 } });
          TL.vet(ok);
          // Robinhood Chain runs on single-digit holders: four holders there is not "everyone sold"
          var hood = TL.blank('robinhood', '0x' + 'a'.repeat(40)); hood.ready = true; hood.launchpad = 'pons'; hood.name = 'Probe'; hood.symbol = 'PRB'; hood.checkedAt = Date.now(); hood.createdAt = Date.now() - 6e5; hood.holdersSrc = 'blockscout'; hood.holders = 4; hood.mc = 9000; hood.tx = { h1: { b: 14, s: 12 } }; hood.vol = { h1: 3000 };
          TL.vet(hood);
          return { goneVerdict: gone.verdict, goneWhy: (TL.dumped(gone) || '').slice(0, 44), goneHidden: !!gone._hide,
                   emptyVerdict: empty.verdict, okVerdict: ok.verdict, okShown: !ok._hide, hoodDump: TL.dumped(hood) };
        })()""")
        late = page.evaluate("""(function(){
          var mk = function (a, o) { var t = TL.blank('solana', a); t.ready = true; t.name = 'Probe'; t.symbol = 'PRB'; t.launchpad = 'pump.fun'; t.checkedAt = Date.now(); t.createdAt = Date.now() - 2 * 3600e3; t.holdersSrc = 'jupiter'; t.holders = 60; t.mintAuth = false; t.freezeAuth = false; t.lpLocked = true; t.tx = { h1: { b: 8, s: 30 } }; t.vol = { h1: 2500 }; Object.keys(o).forEach(function(k){ t[k] = o[k]; }); return t; };
          // met after the pump: no peak on record, the sources say -86% in an hour at a cap back on the floor
          var a = mk('LateOne' + 'l'.repeat(37) + 'pump', { mc: 3900, chg: { m5: -3, h1: -86, h6: -86, h24: -86 } }); TL.vet(a);
          // the curve was sold back down: 48% filled at its peak, 9% now
          var b = mk('LateTwo' + 'm'.repeat(37) + 'pump', { mc: 6000, curve: 0.09, curvePeak: 0.48, chg: { h1: -40 } }); TL.vet(b);
          // a volatile but alive token: -55% in an hour is not a rug
          var c = mk('LateThr' + 'n'.repeat(37) + 'pump', { mc: 42000, curve: 0.5, curvePeak: 0.62, chg: { h1: -55 } }); TL.vet(c);
          return { a: a.verdict, aWhy: (TL.rugged(a) || '').slice(0, 30), b: b.verdict, bWhy: (TL.rugged(b) || '').slice(0, 30), c: c.verdict, cShown: !c._hide };
        })()""")
        sound = page.evaluate("""(function(){
          var S = TL.sources, k = 30e9 * 1.073e15;
          var fresh = { vToken: 1.073e15, vSol: 30e9, rToken: 793100000000000, rSol: 0, supply: 1e15, complete: false };
          var traded = { vToken: 9.5e14, vSol: k / 9.5e14, rToken: 6.7e14, rSol: 8e9, supply: 1e15, complete: false };
          var odd = { vToken: 1.0705e15, vSol: 5.56e12, rToken: 7.93e14, rSol: 7, supply: 1e15, complete: false };   // the Pepe read: 185x the SOL a curve can hold
          var junk = { vToken: 5e12, vSol: 1e9, rToken: 1e12, rSol: 0, supply: 1e15, complete: false };
          var a = S.soundCurve(fresh), b = S.soundCurve(traded), c = S.soundCurve(odd), d = S.soundCurve(junk);
          return { fresh: a.ok && !a.derived, traded: b.ok && !b.derived, oddDerived: !!(c.ok && c.derived), oddVSol: c.vSol ? Math.round(c.vSol / 1e9 * 100) / 100 : null, junkDropped: !d.ok };
        })()""")
        print('v1.29 curve read checked against the constant product:', sound, '| correct:', sound['fresh'] and sound['traded'] and sound['oddDerived'] and 29 < (sound['oddVSol'] or 0) < 31 and sound['junkDropped'])
        farm = page.evaluate("""(function(){
          var mk = function (a, o) { var t = TL.blank('solana', a); t.ready = true; t.name = 'Probe'; t.symbol = 'PRB'; t.launchpad = 'pump.fun'; t.checkedAt = Date.now(); t.createdAt = Date.now() - 3e5; t.holdersSrc = 'jupiter'; t.holders = 40; t.mintAuth = false; t.freezeAuth = false; t.lpLocked = true; t.tx = { h1: { b: 30, s: 10 } }; t.vol = { h1: 6000 }; t.mc = 9000; Object.keys(o).forEach(function(k){ t[k] = o[k]; }); return t; };
          var farm = mk('Farm111' + 'f'.repeat(37) + 'pump', { dev: { address: 'd', launches: 7429, graduated: 42, pct: 0.01 } }); TL.vet(farm);
          var ok = mk('Okdev11' + 'o'.repeat(37) + 'pump', { dev: { address: 'd2', launches: 12, graduated: 3, pct: 0.01 } }); TL.vet(ok);
          var few = mk('FewHold' + 'h'.repeat(37) + 'pump', { holders: 3, mc: 400000, athMc: 400000, mcFirst: 4300, mcFirstSeen: true }); TL.vet(few);
          var real = mk('RealRun' + 'r'.repeat(37) + 'pump', { holders: 260, mc: 400000, athMc: 400000, mcFirst: 4300, mcFirstSeen: true, tx: { h1: { b: 500, s: 300 } }, vol: { h1: 90000 } }); TL.vet(real);
          // v1.74: the same farm dev, but the coin graduated and drew a crowd (the SI case: 648 launches, 10 migrated, 1,947 holders, organic 65): shown, with the flag
          var crowd = mk('FarmCrw' + 'c'.repeat(37) + 'pump', { dev: { address: 'd3', launches: 648, graduated: 10, pct: 0.01 }, complete: true, holders: 1947, organic: 64.7, mc: 258000, athMc: 300000, liq: 22000, tx: { h1: { b: 4000, s: 3000 } }, vol: { h1: 1120000 } }); TL.vet(crowd);
          var quiet = mk('FarmQt1' + 'q'.repeat(37) + 'pump', { dev: { address: 'd3', launches: 648, graduated: 10, pct: 0.01 }, complete: true, holders: 1947, organic: 4, mc: 258000, tx: { h1: { b: 4000, s: 3000 } }, vol: { h1: 1120000 } }); TL.vet(quiet);
          var flag = TL.flags(crowd).filter(function (f) { return f.key === 'devhist'; })[0];
          return { farmHidden: !!farm._hide, farmWhy: (farm._hide || '').slice(0, 20), okShown: !ok._hide, fewRunner: !!few.runner, realRunner: !!real.runner, crowdShown: !crowd._hide, crowdFlag: flag ? flag.label + (flag.hard ? ' (hard)' : ' (soft)') : '', botsHidden: !!quiet._hide && /launch farm/.test(quiet._hide) };
        })()""")
        print('v1.29 launch farm hidden, runner needs holders:', farm, '| correct:', farm['farmHidden'] and 'launch farm' in farm['farmWhy'] and farm['okShown'] and not farm['fewRunner'] and farm['realRunner'])
        print('v1.74 a launch-farm coin that drew a crowd (graduated, 1000+ holders, organic 50+) is shown with a soft flag; the same with bot volume stays hidden:', {k: farm[k] for k in ('crowdShown', 'crowdFlag', 'botsHidden')}, '| correct:', farm['crowdShown'] and farm['crowdFlag'] == 'Launch farm dev: 648 launches (soft)' and farm['botsHidden'])
        journal = page.evaluate("""(function(){
          // a runner recorded yesterday's session that turns out to be a rug after the reload: the journal drops it on every path
          var mk = function (a, o) { var t = TL.store.upsert(Object.assign({ chain: 'solana', address: a, launchpad: 'pump.fun', name: 'Probe', symbol: 'PRB', createdAt: Date.now() - 6e5, holders: 300, mintAuth: false, freezeAuth: false, lpLocked: true, checkedAt: Date.now() }, o)); t.ready = true; return t; };
          var t = mk('OldRun1' + 'z'.repeat(37) + 'pump', { mc: 250000, athMc: 250000, mcFirst: 4300, mcFirstSeen: true, runner: true, vol: { h1: 40000 }, tx: { h1: { b: 300, s: 200 } } });
          var c = TL.dayOf('solana'); var before = c.runners;
          c.list.unshift({ id: t.id, address: t.address, symbol: 'PRB', name: 'Probe', x: 58, mc: 250000, at: Date.now() }); c.runners++; c.best = c.list[0];
          t.dev = { address: 'd', pct: 0.37, launches: 1, graduated: 0 }; TL.vet(t);   // the dev turns out to hold 37%
          var clean = TL.dayClean(c.list);
          var c2 = TL.dayOf('solana');
          return { verdict: t.verdict, inClean: clean.some(function(r){ return r.id === t.id; }), inList: c2.list.some(function(r){ return r.id === t.id; }), bestIsIt: !!(c2.best && c2.best.id === t.id), runnersBack: c2.runners === before };
        })()""")
        print('v1.30 journal drops a runner that turned bad, after a reload too:', journal, '| correct:', journal['verdict'] == 'AVOID' and not journal['inClean'] and not journal['inList'] and not journal['bestIsIt'] and journal['runnersBack'])
        print('v1.27 rug read from the sources for a token met late:', late, '| correct:', late['a'] == 'RUGGED' and late['b'] == 'RUGGED' and late['c'] != 'RUGGED' and late['cShown'])
        print('v1.25 dumped tokens leave the feed:', dump, '| correct:', dump['goneVerdict'] == 'RUGGED' and dump['goneHidden'] and dump['emptyVerdict'] == 'RUGGED' and dump['okVerdict'] != 'RUGGED' and dump['okShown'] and dump['hoodDump'] is None)
        brand = page.evaluate("(function(){ var a = document.querySelector('header .brand'); var f = document.querySelector('.foot .brand'); return { headHref: a && a.getAttribute('href'), headSvg: !!(a && a.querySelector('svg.cham')), footHref: f && f.getAttribute('href'), footName: f && f.querySelector('.brand-name').textContent, memes: document.querySelectorAll('.brand-mod').length, bodyHasMemes: /\\bmemes\\b/i.test(document.querySelector('header').textContent) }; })()")
        print('v1.25 brand:', brand, '| correct:', brand['headHref'] == '#/' and brand['headSvg'] and brand['footHref'] == '#/' and brand['memes'] == 0 and not brand['bodyHasMemes'])
        print('v1.24 time window filters:', winf, '| correct:', winf['quiet1h'] is False and winf['live1h'] is True and winf['young'] is None and winf['day'] is None)
        print('mock records: dev 18% hidden:', page.evaluate("(function(){ var l = TL.store.all().filter(function(t){ return t.chain === 'solana' && !t.top && t.dev.pct >= 0.18; }); return l.length + ' tokens, all hidden: ' + l.every(function(t){ return !TL.ensureVet(t)._ok; }); })()"), '| isSus hidden:', page.evaluate("TL.store.all().filter(t => t.sus).length + ' sus, all hidden: ' + TL.store.all().filter(t => t.sus).every(t => !TL.ensureVet(t)._ok)"), '| half-locked top10 not counted:', page.evaluate("(function(){ var t = TL.store.all().filter(function(x){ return x.circPct === 0.5; })[0]; return t ? TL.top10eff(t).toFixed(3) + ' flags=' + TL.flags(t).filter(function(f){ return f.key === 'top10'; }).length + ' hide=' + (TL.ensureVet(t)._hide || 'no') : 'none'; })()"))
        page.screenshot(path=str(OUT / 'v3_live_mock.png'))
        print('sources:', page.evaluate("Object.keys(TL.sources.status).map(k => k + ':' + TL.sources.status[k].state).join(' ')"))
        # quality filter + chart modal
        print('quality gate always on:', page.locator('#qualityBtn').count() == 0 and page.locator('#drawer [data-f="quality"]').count() == 0, '| hidden note:', page.inner_text('#hiddenNote'), '| hidden:', page.evaluate("TL.ui.state.hiddenByQuality"), '| rows:', page.locator('#feed .row').count(), '| stale reasons:', page.evaluate("(function(){ var m = {}; TL.store.all().forEach(function(t){ if (t.chain !== 'solana' || !t.ready) return; var r = TL.stale(t); if (r) m[r] = (m[r]||0) + 1; }); return m; })()"))
        # no AVOID verdict and no hard red flag reaches any feed on either network; Top tokens are judged as established coins
        print('every row on screen passes the gate:', page.evaluate("[...document.querySelectorAll('#feed .row')].every(r => TL.ensureVet(TL.store.get(r.dataset.id))._ok)"))
        print('no AVOID anywhere:', page.evaluate("(function(){ var bad = []; var st = TL.ui.state; var net0 = st.net, g0 = st.group; ['solana','robinhood'].forEach(function(n){ st.net = n; ['new','almost','graduated','top'].forEach(function(g){ st.group = g; TL.ui.invalidate(); TL.ui.visible().forEach(function(t){ if (t.verdict === 'AVOID' || t.stage === 'dead' || TL.rugSign(t) || !TL.checked(t)) bad.push(n + '/' + g + '/' + t.symbol + '/' + t.verdict + '/' + TL.hideReason(t)); }); }); }); st.net = net0; st.group = g0; TL.ui.invalidate(); return bad.length ? bad : 'clean'; })()"))
        print('top verdicts:', page.evaluate("(function(){ TL.ui.state.group = 'top'; TL.ui.invalidate(); var m = {}; TL.ui.visible().forEach(function(t){ m[t.verdict] = (m[t.verdict]||0) + 1; }); TL.ui.state.group = 'new'; TL.ui.invalidate(); return m; })()"), '| mature scoring:', page.evaluate("(function(){ var t = TL.store.all().filter(function(x){ return x.top && x.chain === 'solana'; })[0]; if (!t) return 'no top token'; var probe = Object.assign({}, t, { top10: 0.81, dev: { address: 'd', launches: 9, graduated: 0, pct: null, sold: true }, clones: [] }); var sc = TL.score(probe); var fl = TL.flags(probe); return { verdict: sc.verdict, safety: sc.safety, flags: fl.map(function(f){ return f.label + (f.hard ? '!' : ''); }), keys: sc.reasons.safety.map(function(r){ return r.key; }) }; })()"))
        print('young token same numbers:', page.evaluate("(function(){ var t = TL.store.all().filter(function(x){ return x.chain === 'solana' && !x.top && x.ready; })[0]; var probe = Object.assign({}, t, { top: false, top10: 0.81, dev: { address: 'd', launches: 9, graduated: 0, pct: null, sold: true }, clones: [] }); var sc = TL.score(probe); return sc.verdict + ' ' + TL.flags(probe).filter(function(f){ return f.hard; }).length + ' hard, passes=' + TL.passesQuality(Object.assign(probe, { verdict: sc.verdict })); })()"))
        # DexScreener-style window + rank: 24H window changes the column labels, Volume sort orders by it
        page.click('#winSeg [data-win="h24"]'); time.sleep(0.4)
        print('window 24H:', page.evaluate("document.querySelector('#feed .row .cell.vol .k').textContent"), '|', page.evaluate("document.querySelector('#feed .row .cell.chg .k').textContent"))
        page.select_option('#sort', 'vol'); time.sleep(0.4)
        vols = page.evaluate("[...document.querySelectorAll('#feed .row')].slice(0,5).map(r => TL.store.get(r.dataset.id).vol.h24)")
        print('sort by volume 24H desc:', all((vols[i] or 0) >= (vols[i+1] or 0) for i in range(len(vols)-1)), [round(v) if v else v for v in vols[:4]], '| rule:', page.inner_text('#feedRule'))
        page.select_option('#sort', 'feed'); page.click('#winSeg [data-win="h1"]'); time.sleep(0.3)
        # logo zoom on hover
        page.evaluate("window.scrollTo(0,0)"); logo = page.locator('#feed .row .logo img.ready').first
        if logo.count(): logo.hover(); time.sleep(0.4); print('logo zoom shown:', page.evaluate("document.getElementById('logoZoom').classList.contains('show')"), '| src same:', page.evaluate("document.querySelector('#logoZoom img').getAttribute('src') === document.querySelector('#feed .row .logo img.ready').getAttribute('src')"), '| cap:', page.inner_text('#logoZoom .cap')); page.mouse.move(5, 5); time.sleep(0.2); print('zoom hidden after leave:', page.evaluate("!document.getElementById('logoZoom').classList.contains('show')"))
        else: print('logo zoom: no ready logo to hover')
        # filters drawer
        page.click('#filtersBtn'); time.sleep(0.3)
        print('drawer launchpad note:', page.inner_text('#lpNote'), '| lp chips gone:', page.locator('#lpChips').count() == 0)
        # trusted launchpads only: the six OtherPad tokens from Jupiter recent never enter the store, the feeds show pump.fun only
        print('untrusted in store:', page.evaluate("TL.store.all().filter(t => t.chain === 'solana' && /^OtherPad/.test(t.address)).length"), '| launchpads in feeds:', page.evaluate("(function(){ var m = {}; ['new','almost','graduated','top'].forEach(function(g){ TL.ui.state.group = g; TL.ui.invalidate(); TL.ui.visible().forEach(function(t){ m[t.launchpad] = (m[t.launchpad]||0) + 1; }); }); TL.ui.state.group = 'new'; TL.ui.invalidate(); return m; })()"), '| skipped counter:', page.evaluate("TL.sources.droppedLaunchpads"), '| row shows no launchpad text:', page.evaluate("!/pump\\.fun|pumpswap/.test(document.querySelector('#feed .row .meta-line').textContent)"))
        page.evaluate("""() => { TL.store.upsert({chain:'solana', address:'LetsBonkMintXYZbonk', name:'Bonk Pad', symbol:'BNKP', launchpad:'letsbonk.fun', createdAt: Date.now(), curve: 0.2, mc: 9000, holders: 40, dev:{address:'x'}}); TL.store.recompute(); TL.ui.renderControls(); }""")
        time.sleep(0.4); print('untrusted upsert hidden:', page.evaluate("TL.ui.visible().every(t => t.address !== 'LetsBonkMintXYZbonk')"), '| chip count = shown New tokens:', page.evaluate("(function(){ var n = TL.store.all().filter(function(t){ return t.chain === 'solana' && t.ready && TL.trusted(t) && TL.checked(t) && TL.ensureVet(t)._ok && !t.complete && typeof t.curve === 'number' && t.stage !== 'dead'; }).length; var c = +document.querySelector('#stageChips [data-group=\"new\"] .cnt').textContent; return c === n ? true : c + '!=' + n; })()"), '| trusted():', page.evaluate("[TL.trusted({chain:'solana', address:'abcpump'}), TL.trusted({chain:'solana', address:'abc', launchpad:'letsbonk.fun'}), TL.trusted({chain:'solana', address:'abc', launchpad:'unknown', top:true}), TL.trusted({chain:'robinhood', address:'0x1', launchpad:'pons'})]"))
        page.fill('#drawer [data-f="holdersMin"]', '10'); time.sleep(0.4); print('holders>=10 rows:', page.locator('#feed .row').count(), '| badge:', page.inner_text('#filtersBtn'))
        page.click('#drawer #resetBtn'); time.sleep(0.3); page.click('#drawerClose'); time.sleep(0.3)
        print('presets gone:', page.locator('#presetChips, #presetRow, [data-preset]').count() == 0)
        page.fill('#search', 'JT1'); time.sleep(0.5); print('search JT1 rows:', page.locator('#feed .row').count(), '| rule:', page.inner_text('#feedRule')); page.fill('#search', ''); time.sleep(0.4)
        # watchlist: star a row, chip count, Watchlist tab shows it on any stage, star again removes it
        page.evaluate('window.scrollTo(0,0)'); time.sleep(0.2)
        first_id = page.evaluate("document.querySelector('#feed .row').dataset.id")
        print('row overflow:', page.evaluate("(function(){ var r = document.querySelector('#feed .row'); var f = document.getElementById('feed'); return (r.scrollWidth > f.clientWidth + 1) ? (r.scrollWidth + '>' + f.clientWidth) : 'none'; })()"))
        page.locator('#feed .row .star').first.click(); time.sleep(0.5)
        print('star pressed:', page.evaluate("document.querySelector('#feed .row .star').getAttribute('aria-pressed')"), '| toast:', page.inner_text('#toast')[:60], '| watch btn:', page.inner_text('#watchBtn').strip(), '| btn size:', page.evaluate("(function(){ var b = document.querySelector('#feed .row .chart-open').getBoundingClientRect(); var s = document.querySelector('#feed .row .star').getBoundingClientRect(); return Math.round(b.width) + 'x' + Math.round(b.height) + ' star ' + Math.round(s.width) + 'x' + Math.round(s.height); })()"))
        page.click('#watchBtn'); time.sleep(0.5); page.evaluate('window.scrollTo(0,0)')
        print('watch toggle rows:', page.locator('#feed .row').count(), '| same token:', page.evaluate("document.querySelector('#feed .row').dataset.id") == first_id, '| rule:', page.inner_text('#feedRule'), '| survives reload:', page.evaluate("JSON.parse(localStorage.getItem('tl.watchcache2')).tokens.length"), '| chips pressed:', page.evaluate("[...document.querySelectorAll('#stageChips .chip[aria-pressed=\"true\"]')].length"))
        page.locator('#feed .row .star').first.click(); time.sleep(0.5)
        print('after unstar rows:', page.locator('#feed .row').count(), '| empty text:', page.inner_text('#feed')[:40], '| watch btn:', page.inner_text('#watchBtn').strip())
        page.click('#stageChips [data-group="new"]'); time.sleep(0.5); page.evaluate('window.scrollTo(0,0)')
        # per-tab sort: Almost bonded and Migrated default to biggest market cap, New stays by time
        page.click('#stageChips [data-group="almost"]'); time.sleep(0.5)
        cvs = page.evaluate("[...document.querySelectorAll('#feed .row')].slice(0,6).map(r => Math.round((TL.store.get(r.dataset.id).curve || 0) * 100))")
        # v1.24: Almost bonded opens on the one order that tab is for - closest to bonding first
        print('almost sort:', page.evaluate("document.getElementById('sort').value"), '| curve desc:', all(cvs[i] >= cvs[i+1] for i in range(len(cvs)-1)), cvs[:6], '| rule:', page.inner_text('#feedRule'))
        page.select_option('#sort', 'holders'); time.sleep(0.4); page.click('#stageChips [data-group="graduated"]'); time.sleep(0.4)
        print('migrated sort:', page.evaluate("document.getElementById('sort').value"), '| almost remembered:', page.evaluate("TL.ui.state.sortBy.almost"), '| stored:', page.evaluate("localStorage.getItem('tl.sortBy')"))
        page.select_option('#sort', 'feed'); page.click('#stageChips [data-group="almost"]'); page.select_option('#sort', 'big'); page.click('#stageChips [data-group="new"]'); time.sleep(0.5); page.evaluate('window.scrollTo(0,0)')
        page.locator('#feed .row .chart-open').first.click(); time.sleep(1.0)
        print('chart modal open:', page.evaluate("document.getElementById('chartModal').classList.contains('open')"), '| iframe:', page.locator('#chartFrame iframe').count(), '| src host:', page.evaluate("(document.querySelector('#chartFrame iframe')||{src:''}).src.split('/').slice(2,5).join('/')"), '| links:', page.evaluate("[...document.querySelectorAll('#chartLinks a')].map(a => a.textContent)"))
        page.wait_for_function("document.querySelectorAll('#chartTrades .tr:not(.head)').length > 0", timeout=15000); time.sleep(0.5)
        print('live trades SOL:', page.locator('#chartTrades .tr:not(.head)').count(), '| first:', page.evaluate("document.querySelector('#chartTrades .tr:not(.head)').textContent.replace(/\\s+/g, ' ').trim().slice(0, 80)"), '| wallet link:', page.evaluate("(document.querySelector('#chartTrades .tr:not(.head) a.addr')||{href:''}).href.split('/').slice(2,5).join('/')"), '| tabs gone:', page.locator('#chartTabs').count() == 0, '| note:', page.inner_text('#chartTradesNote')[:40])
        age0 = page.evaluate("document.querySelector('#chartTitle [data-born]').textContent"); time.sleep(1.3); age1 = page.evaluate("document.querySelector('#chartTitle [data-born]').textContent")
        print('age ticks in chart title:', age0, '->', age1, '| feed ages tick:', page.evaluate("(function(){ var a = [...document.querySelectorAll('#feed .row .age[data-born]')]; return a.length + ' with data-born, first ' + (a[0] ? a[0].textContent : '-'); })()"))
        page.screenshot(path=str(OUT / 'v14_chart_trades.png')); page.keyboard.press('Escape'); time.sleep(0.3)
        print('trades polling stopped:', page.evaluate("TL.xray.trades.timer === null && TL.xray.trades.token === null"))
        print('SOL curve reads:', page.evaluate("(function(){ var t = TL.ui.visible().filter(function(x){ return x.curveAt; })[0]; return t ? { sym: t.symbol, curve: Math.round(t.curve*100), mc: Math.round(t.mc), src: t.source.core, pts: (t.series||[]).length } : 'none'; })()"))
        print('HOOD pool liquidity:', page.evaluate("(function(){var t=TL.store.all().filter(function(x){return x.chain==='robinhood'&&x.complete;})[0]; return t? {sym:t.symbol, liq:t.liq, src:t.liqSrc, hidden:t._hide, fromCurve:t.liq===0} : 'none';})()"))
        print('HOOD pool:', page.evaluate("(function(){ var t = TL.store.all().filter(function(x){ return x.chain==='robinhood' && x.pair && x.pair.indexOf('0x95')===0; })[0]; return t ? { sym: t.symbol, quote: t.quote, price: t.price, mc: Math.round(t.mc), tx: t.tx.h1, vol: Math.round(t.vol.h1||0), src: t.source.market, pts: (t.series||[]).length, stage: t.stage } : 'none'; })()"))
        # rows are links: a star or the Chart button never navigates, a click opens the token page, the middle button opens a new tab
        page.evaluate('window.scrollTo(0, 0)'); rid = page.evaluate("document.querySelector('#feed .row').dataset.id")
        page.locator('#feed .row .star').first.click(); time.sleep(0.3); page.locator('#feed .row .star').first.click(); time.sleep(0.3)
        live1 = page.evaluate("(function(){var r=document.querySelector('#feed .row'); return r ? r.dataset.sig : '';})()")
        page.evaluate("(function(){var t=TL.ui.visible()[0]; t.mc=(t.mc||1000)*1.4; t.liq=(t.liq||100)*1.2; t._rev++; TL.ui.markDirty(t);})()"); time.sleep(1.4)
        print('live row update:', page.evaluate("(function(){var r=document.querySelector('#feed .row'); return {sigChanged: r.dataset.sig !== %r, bumps: document.querySelectorAll('#feed .row .bump').length};})()" % live1))
        print('row is a link:', page.evaluate("document.querySelector('#feed .row').tagName === 'A' && /^#\\/(sol|robinhood)\\/token\\//.test(document.querySelector('#feed .row').getAttribute('href'))"), '| star kept the feed:', page.evaluate("location.hash === '' || location.hash === '#/'"))
        with ctx.expect_page() as info:
            page.locator('#feed .row').first.locator('.cell.hold').click(button='middle')
        tab = info.value; attach(tab); tab.wait_for_load_state(); tab.wait_for_function("!document.getElementById('tabToken').hidden && document.querySelector('#tpHead .sym')", timeout=15000); time.sleep(3)
        print('middle click opened a tab:', tab.evaluate("location.hash").split('/token/')[0], '| same token:', tab.evaluate("TL.ui.state.page") == rid, '| light polling:', tab.evaluate("!!TL.sources.lite && !TL.sources.ws"), '| links:', tab.evaluate("[...document.querySelectorAll('#tpLinks .links a')].map(a => a.textContent)"), '| sections:', tab.evaluate("['tpStats','tpVerdict','tpChecks','tpHolders','tpDev','tpTimeline'].every(id => document.getElementById(id).innerText.length > 20)"))
        tab.close()
        page.click('#netSwitch [data-net="robinhood"]'); page.click('#stageChips [data-group="new"]'); time.sleep(0.6); page.evaluate('window.scrollTo(0,0)')
        page.locator('#feed .row .chart-open').first.click()
        page.wait_for_function("document.querySelectorAll('#chartTrades .tr:not(.head)').length > 0 || document.querySelector('#chartTrades .tr-note')", timeout=15000); time.sleep(0.5)
        print('live trades HOOD:', page.locator('#chartTrades .tr:not(.head)').count(), '| first:', page.evaluate("(document.querySelector('#chartTrades .tr:not(.head)')||document.querySelector('#chartTrades .tr-note')).textContent.replace(/\\s+/g, ' ').trim().slice(0, 80)"))
        page.keyboard.press('Escape'); page.click('#netSwitch [data-net="solana"]'); time.sleep(0.4)
        # Smart Tracking tab
        page.click('#siteTabs [data-tab="xray"]'); time.sleep(0.3)
        print('xray tab shown:', page.evaluate("!document.getElementById('tabXray').hidden && document.getElementById('tabTrenches').hidden"), '| recent chips:', page.locator('#xrayRecent .chip').count())
        page.fill('#xrayInput', 'JupTrend00xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump'); page.click('#xrayGo')
        page.wait_for_function("document.querySelectorAll('#xrayOut .x-w:not(.head)').length > 0 || document.querySelector('#xrayShowAll')", timeout=30000); time.sleep(0.3)
        print('xray SOL:', page.evaluate("(function(){ var r = TL.xray.report; return { wallets: r.stats.wallets, trades: r.trades.length, sampled: r.sampled, total: r.total, first: r.list.slice(0,3).map(function(w){ return w.addr.slice(0,7) + ' pnl=' + w.pnl.toFixed(2) + ' tags=' + w.tags.map(function(t){ return t.k; }).join('/') + ' rep=' + (w.rep ? w.rep.txCount : '-'); }), tiles: [...document.querySelectorAll('.x-tile b')].map(function(b){ return b.textContent; }) }; })()"))
        # ---- v1.26: a graduated token is read where its trades are (curve first buys + pool vault), not on the mint ----
        gradMint = page.evaluate("(function(){ return null; })()")
        import urllib.request as _u
        gradMint = json.loads(_u.urlopen('http://localhost:8787/gradmint').read())['mint']
        page.fill('#xrayInput', gradMint); page.click('#xrayGo')
        page.wait_for_function("TL.xray.report && TL.xray.report.address === '" + gradMint + "' && TL.xray.report.list && document.querySelectorAll('#xrayOut .x-w:not(.head)').length > 0", timeout=40000); time.sleep(0.4)
        grad = page.evaluate("""(function(){ var r = TL.xray.report; var byA = {}; r.list.forEach(function(w){ byA[w.addr.slice(0,8)] = w; });
          var one = byA['EarlyOne'], two = byA['EarlyTwo'], thr = byA['EarlyThr'], fou = byA['EarlyFou'], late = byA['LatePone'];
          var rows = [...document.querySelectorAll('#xrayOut .x-w:not(.head) .addr')].map(function(a){ return a.textContent; });
          return { venues: r.venues && { curve: !!r.venues.curve, vault: !!(r.venues.pools && r.venues.pools.length), src: (r.venues.pools && r.venues.pools[0] && r.venues.pools[0].src) || null, dex: (r.venues.pools || []).map(function(pl){ return pl.dex; }).join('/') }, curveCount: r.curveCount, poolCount: r.poolCount, sawStart: r.sawStart,
            real: r.stats.wallets, sample: (document.querySelector('#xrayOut .x-sample')||{}).textContent,
            one: one && { pnlUp: one.pnl > 0, holdsSrc: one.holdsSrc, holds: one.holds, tags: one.tags.map(function(t){ return t.k; }).join('/') },
            two: two && { left: !!two.unseenExit, holds: two.holds, status: (function(){ var i = r.list.indexOf(two); return i; })() },
            thr: thr && { left: !!thr.unseenExit, holds: thr.holds },
            fou: fou && { left: !!fou.unseenExit, holds: fou.holds, pnlUp: fou.pnl > 0 },
            late: late && { buys: late.buys, pnl: Math.round(late.pnl * 100) / 100 },
            firstRows: rows.slice(0, 4), mintTxDropped: !r.list.some(function(w){ return w.addr.indexOf('AtaMaker') === 0 && !w.passive; }) }; })()""")
        print('v1.26 graduated token read at its venues:', json.dumps(grad, ensure_ascii=False))
        gOk = bool(grad['venues'] and grad['venues']['curve'] and grad['venues']['vault']) and grad['sawStart'] and grad['real'] >= 8 and grad['one'] and grad['one']['pnlUp'] and grad['one']['holdsSrc'] == 'chain' \
            and grad['two'] and grad['two']['left'] and grad['thr'] and grad['thr']['left'] and grad['fou'] and not grad['fou']['left'] and grad['fou']['pnlUp'] and grad['mintTxDropped'] and 'from the first buy' in (grad['sample'] or '') and 'pool swaps' in (grad['sample'] or '')
        print('v1.26 graduated check correct:', gOk)
        assert gOk, 'graduated token analysis regressed'
        # ---- v1.31: the leading wallets' records on their other tokens. Winners = up overall first; a net loser elsewhere leaves the view ----
        page.wait_for_function("TL.xray.report && TL.xray.report.address === '" + gradMint + "' && TL.xray.report.recState === 'done' && !document.querySelector('#xrayRec')", timeout=60000); time.sleep(0.5)
        page.click('#xrayOut [data-xview="winners"]'); time.sleep(0.3)
        recs = page.evaluate("""(function(){ var r = TL.xray.report; var rows = [...document.querySelectorAll('#xrayOut .x-w:not(.head)')];
          var who = function(row){ return (row.querySelector('.addr').getAttribute('title') || '').slice(0, 8); };
          var recOf = {}; r.list.forEach(function(w){ if (w.record) recOf[w.addr.slice(0,8)] = w.record.verdict; });
          return { read: r.recRead, up: r.recUp, down: r.recDown, verdicts: recOf,
            rows: rows.map(function(row){ return who(row) + ':' + [...row.querySelectorAll('.tags .tag')].map(function(t){ return t.textContent; }).join('/'); }),
            firstTag: rows[0] ? (rows[0].querySelector('.tags .tag') || {}).textContent : null,
            recCells: rows.filter(function(row){ return row.querySelector('.c-rep small.rec'); }).length,
            tile: (function(){ var t = [...document.querySelectorAll('#xrayOut .x-tile')].filter(function(e){ return /Up overall/.test(e.textContent); })[0]; return t ? t.textContent.replace(/\\s+/g,' ').trim() : null; })(),
            sample: (document.querySelector('#xrayOut .x-sample')||{}).textContent }; })()""")
        print('v1.31 wallet records:', json.dumps(recs, ensure_ascii=False))
        page.click('#xrayOut [data-xview="all"]'); time.sleep(0.3)
        everyone = page.evaluate("""[...document.querySelectorAll('#xrayOut .x-w:not(.head)')].map(function(row){ return (row.querySelector('.addr').getAttribute('title') || '').slice(0, 8) + ':' + (row.classList.contains('dim') ? 'dim' : 'lit') + ':' + [...row.querySelectorAll('.tags .tag')].map(function(t){ return t.textContent; }).join('/'); })""")
        print('v1.31 everyone view:', everyone)
        v = recs['verdicts']; rows = recs['rows']
        rOk = recs['read'] >= 8 and v.get('EarlyOne') == 'up' and v.get('EarlyTwo') == 'down' and v.get('EarlyFou') == 'down' and v.get('EarlyFiv') == 'unclear' and v.get('LatePthr') == 'flat' \
            and recs['firstTag'] == 'Up overall' and len(rows) >= 5 and all(r.split(':')[0] in ('EarlyOne', 'EarlyThr', 'LatePone') for r in rows[:3]) \
            and not any(r.startswith(('EarlyFou', 'EarlyTwo', 'LatePtwo')) for r in rows) and recs['recCells'] >= 5 \
            and recs['tile'] and re.search(r'Up overall\s*3\s*of 8 records read', recs['tile']) and 'records of 8 leading wallets read' in (recs['sample'] or '') and '3 up overall, 3 down' in (recs['sample'] or '') \
            and any(e.startswith('EarlyFou:dim:Down overall') for e in everyone)
        print('v1.31 wallet records correct:', rOk)
        assert rOk, 'wallet records regressed'
        page.click('#xrayOut [data-xview="winners"]'); time.sleep(0.2)
        page.fill('#xrayInput', 'JupTrend00xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump'); page.click('#xrayGo')
        page.wait_for_function("TL.xray.report && TL.xray.report.address === 'JupTrend00xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump' && document.querySelectorAll('#xrayOut .x-w:not(.head)').length > 0", timeout=30000); time.sleep(0.3)
        print('xray truth check:', page.evaluate("(function(){var st=TL.xray.report.stats||{}; var tiles=[...document.querySelectorAll('#xrayOut .x-tile')].map(function(e){return e.textContent.replace(/\\s+/g,' ').trim();}); return {top10: st.top10Share, top10Src: st.top10Src, holdersReal: st.holdersReal, stillIn: st.stillIn, tiles: tiles.length};})()"))
        page.evaluate("TL.xray.view = 'all'; TL.xray.render(TL.xray.report)"); time.sleep(0.4)
        print('xray entry column:', page.evaluate("[...document.querySelectorAll('#xrayOut .x-w:not(.head) .c-entry')].slice(0,3).map(function(e){return e.textContent.trim();})"))
        print('xray avatars:', page.evaluate("document.querySelectorAll('#xrayOut .x-w img.pa').length"))
        page.evaluate("TL.xray.view = 'strong'; TL.xray.render(TL.xray.report)"); time.sleep(0.3)
        print('xray junk filter:', page.evaluate("(function(){var r=TL.xray.report; var rows=[...document.querySelectorAll('#xrayOut .x-w:not(.head) .c-in b')].map(e=>e.textContent); return {noBuy:r.list.filter(w=>w.noBuy).length, micro:r.list.filter(w=>w.micro).length, rowsWithZero: rows.filter(v=>v==='$0'||v==='\u2013').length, sortDefault: TL.xray.sort};})()"))
        # v1.27: three views instead of a toggle. Strong with few clean wallets falls back to everyone (dimmed), never to an empty table
        views = page.evaluate("[...document.querySelectorAll('#xrayOut [data-xview]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim() + (b.getAttribute('aria-pressed') === 'true' ? '*' : ''))")
        print('xray views:', views, '| rows:', page.locator('#xrayOut .x-w:not(.head)').count(), '| dimmed:', page.locator('#xrayOut .x-w.dim').count(), '| empty note:', page.locator('#xrayShowAll').count())
        page.click('#xrayOut [data-xview="winners"]'); time.sleep(0.3)
        print('xray winners view:', page.evaluate("TL.xray.view"), '| rows:', page.locator('#xrayOut .x-w:not(.head)').count(), '| stored:', page.evaluate("localStorage.getItem('tl.xrayView')"))
        page.click('#xraySort [data-sort="early"]'); time.sleep(0.2); print('xray sort early first:', page.evaluate("(document.querySelector('#xrayOut .x-w:not(.head) .addr')||{textContent:'-'}).textContent"))
        page.click('#xrayOut [data-xview="all"]'); time.sleep(0.2); print('everyone view:', page.evaluate("TL.xray.view"), '| rows:', page.locator('#xrayOut .x-w:not(.head)').count())
        page.screenshot(path=str(OUT / 'v9_xray_sol.png'))
        page.fill('#xrayInput', '0x%040x' % 0xa11ce006); page.press('#xrayInput', 'Enter')
        page.wait_for_function("document.querySelectorAll('#xrayOut .x-w:not(.head)').length > 0 || document.querySelector('#xrayOut .x-error') || document.querySelector('#xrayOut .x-note')", timeout=30000); time.sleep(0.3)
        page.fill('#xrayInput', '0x%040x' % 0xa11ce001); page.press('#xrayInput', 'Enter')
        page.wait_for_function("!!TL.xray.report && !!TL.xray.report.trades && TL.xray.report.trades.length > 0", timeout=30000); time.sleep(0.4)
        print('xray curve maker from tx:', page.evaluate("(function(){var r=TL.xray.report; var c=r.trades.filter(function(t){return t.src==='curve';}); return {curveTrades: c.length, fromTx: c.filter(function(t){return /eeee/.test(t.wallet);}).length, sample: c.slice(0,2).map(function(t){return t.wallet.slice(0,10);})};})()"))
        page.fill('#xrayInput', '0x%040x' % 0xa11ce006); page.press('#xrayInput', 'Enter')
        page.wait_for_function("document.querySelectorAll('#xrayOut .x-w:not(.head)').length > 0 || document.querySelector('#xrayOut .x-error') || document.querySelector('#xrayOut .x-note')", timeout=30000); time.sleep(0.3)
        print('xray HOOD maker source:', page.evaluate("(function(){var r=TL.xray.report; if(!r||!r.trades) return 'none'; var c=r.trades.filter(function(t){return t.src==='curve';}); return {curveTrades: c.length, fromTx: c.filter(function(t){return /eeee/.test(t.wallet);}).length, sample: c.slice(0,2).map(function(t){return t.wallet.slice(0,10);})};})()"))
        print('xray HOOD wallet quality:', page.evaluate("(function(){var r=TL.xray.report; if(!r||!r.list) return 'none'; return r.list.map(function(w){ return {a:w.addr.slice(0,6), buys:w.buys, inUsd:w.usdIn, turn:w.turnover, noBuy:w.noBuy, micro:w.micro, score:(TL.xray.scoreOf(r,w)||{}).value}; });})()"))
        print('xray HOOD:', page.evaluate("(function(){ var r = TL.xray.report; var e = document.querySelector('#xrayOut .x-error'); if (e) return 'ERROR ' + e.textContent; return { wallets: r.stats.wallets, trades: r.trades.length, curve: r.curveTrades, quote: r.quote, first: r.list.slice(0,3).map(function(w){ return w.addr.slice(0,8) + ' pnl=' + w.pnl.toFixed(4) + ' tags=' + w.tags.map(function(t){ return t.k; }).join('/') + ' rep=' + (w.rep ? w.rep.txCount + '/' + w.rep.balance : '-'); }) }; })()"))
        page.screenshot(path=str(OUT / 'v9_xray_hood.png'))
        page.click('#siteTabs [data-tab="trenches"]'); time.sleep(0.3)
        print('xray hidden after switch:', page.evaluate("getComputedStyle(document.getElementById('tabXray')).display === 'none' && document.getElementById('tabXray').getBoundingClientRect().height === 0"), '| xray addr links:', page.evaluate("[...document.querySelectorAll('#xrayOut .x-w a.addr')].length"))
        print('logo candidates sample:', page.evaluate("(function(){ var t = TL.ui.visible()[0]; return { cands: TL.logoCandidates(t).map(function(u){ return u.split('/')[2]; }), flags: TL.flags(t).map(function(f){ return f.label; }), junk: TL.junk(t) }; })()"))

        page2 = ctx.new_page(); attach(page2)
        page2.goto(FILE + '?mode=demo', wait_until='domcontentloaded'); page2.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=15000); time.sleep(1.0)
        print('DEMO pill:', page2.inner_text('#modePill'), '| SOL New:', json.dumps(feed_state(page2), ensure_ascii=False)[:300])
        # v1.32: the preview seeds fictional calls (marked demo) and shows one sample card, so the journal is visible in the artifact
        page2.wait_for_function("TL.calls && TL.calls.list.some(function(r){ return r.demo; }) && document.querySelector('#alerts .al.demo')", timeout=15000)
        dcalls = page2.evaluate("(function(){ var s = document.querySelector('#dayBar .callstrip'); return { seeded: TL.calls.list.filter(function(r){ return r.demo; }).length, strip: !!s, cards: s ? s.querySelectorAll('.cc').length : 0, card: (document.querySelector('#alerts .al.demo')||{}).textContent, noRealCall: !TL.calls.list.some(function(r){ return !r.demo && r.at > performance.timeOrigin; }) }; })()")
        print('DEMO calls:', json.dumps(dcalls, ensure_ascii=False), '| correct:', dcalls['seeded'] >= 3 and dcalls['strip'] and dcalls['cards'] >= 3 and dcalls['noRealCall'] and 'demo' in (dcalls['card'] or ''))
        page2.click('#netSwitch [data-net="robinhood"]'); time.sleep(0.8)
        st = feed_state(page2); ready = page2.evaluate("[...document.querySelectorAll('#feed .logo img.ready')].length")
        day = page2.evaluate("(function(){var el=document.getElementById('dayBar'); var st=TL.dayStats('solana').day; return {shown: !!el && !el.hidden, launches: st.launches, runners: st.runners, best: st.best && st.best.symbol, text: (el||{}).textContent ? el.textContent.replace(/\\s+/g,' ').slice(0,120) : ''};})()")
        print('DEMO day bar:', day)
        pots = page2.evaluate("TL.ui.visible().map(function(t){ return t._pot || 0; })")
        print('DEMO potential order:', pots[:6], '| monotonic:', all(pots[i] >= pots[i+1] for i in range(len(pots)-1)))
        page2.click('#stageChips [data-group="graduated"]'); time.sleep(0.8)
        print('DEMO runner badges:', page2.evaluate("[...document.querySelectorAll('#feed .tag.run')].slice(0,5).map(function(e){ return e.textContent; })"))
        page2.click('#stageChips [data-group="new"]'); time.sleep(0.5)
        print('HOOD demo New:', st['rows'], 'rows, logos ready', ready, '| chips', st['chips'])
        page2.click('#stageChips [data-group="top"]'); time.sleep(0.4); print('HOOD demo Top:', page2.evaluate("TL.ui.visible().map(t => t.symbol).join(',')"))
        page2.click('#stageChips [data-group="graduated"]'); time.sleep(0.5)
        page2.evaluate("(function(){ var r = [...document.querySelectorAll('#feed .row')].filter(function(x){ return /^robinhood:0x[0-9a-fA-F]{40}$/.test(x.dataset.id) && !TL.store.get(x.dataset.id).demo; })[0]; r.querySelector('.cell.mc').click(); })()"); time.sleep(0.8)
        print('DEMO token page:', page2.evaluate("!document.getElementById('tabToken').hidden"), '| canvas chart:', page2.locator('#tpCanvas').count(), '| trades:', page2.locator('#tpTrades .tr:not(.head)').count())
        page2.click('#tpHead a[href^="#/smart/"]'); time.sleep(0.8)
        print('DEMO xray:', page2.evaluate("(function(){ var r = TL.xray.report; return r ? { traders: r.list.length, gmgnStyle: !!r.gmgn, note: (r.notes[0]||'').slice(0,40), rows: document.querySelectorAll('#xrayOut .st-w:not(.head)').length } : 'none'; })()"))
        page2.click('#xrayOut .tp-back'); time.sleep(0.8)
        print('DEMO board:', page2.locator('#smartBoard .bd-row:not(.head)').count(), 'wallets | first:', page2.evaluate("(document.querySelector('#smartBoard .bd-row:not(.head) .bd-id b')||{textContent:'-'}).textContent"))
        page2.screenshot(path=str(OUT / 'v9_xray_demo.png')); page2.click('#siteTabs [data-tab="trenches"]'); time.sleep(0.3)
        page2.screenshot(path=str(OUT / 'v3_demo_dark.png'))
        page3 = ctx.new_page(); page3.set_viewport_size({'width': 400, 'height': 860}); attach(page3)
        page3.goto(FILE + '?mode=demo', wait_until='domcontentloaded'); page3.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=15000); time.sleep(0.8)
        print('phone overflow:', page3.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1"))
        page4 = ctx.new_page(); attach(page4)
        page4.route('**/*', lambda route: route.abort() if route.request.url.startswith('http') and 'fonts.g' not in route.request.url else route.continue_())
        page4.goto(FILE, wait_until='domcontentloaded'); page4.wait_for_function("(document.getElementById('modePill')||{textContent:''}).textContent.indexOf('offline') >= 0", timeout=30000)
        print('NO-NETWORK pill:', page4.inner_text('#modePill'), '| rows:', page4.locator('#feed .row').count(), '| note:', page4.inner_text('#bootNote')[:50])
        # v1.35: an offline boot heals itself when the sources come back (the page first sees nothing, then the mock answers)
        page5 = ctx.new_page(); attach(page5)
        blocked = {'on': True}
        page5.route('**/*', lambda route: route.abort() if blocked['on'] and route.request.url.startswith('http') and 'fonts.g' not in route.request.url else route.fallback())  # v2.10: fallback, so the context's picture CDNs answer once unblocked
        page5.goto(FILE + '?api=http://localhost:8787', wait_until='domcontentloaded')
        page5.wait_for_function("TL.store && TL.store.mode === 'offline'", timeout=30000)
        blocked['on'] = False
        page5.wait_for_function("TL.store.mode === 'live' && document.querySelectorAll('#feed .row').length > 3", timeout=100000)  # the retry backoff grows while the sources are blocked: a slow machine needs more than 40 s here
        page5.click('#netSwitch [data-net="solana"]'); time.sleep(0.6)
        heal = page5.evaluate("(function(){ return { mode: TL.store.mode, chain: TL.store.chainMode.solana, pill: document.getElementById('modePill').textContent.trim(), note: document.getElementById('bootNote').textContent.slice(0, 30), callsStarted: !!(TL.calls && TL.calls.started) }; })()")
        print('v1.35 offline boot heals itself:', json.dumps(heal), '| correct:', heal['mode'] == 'live' and heal['chain'] == 'live' and 'live' in heal['pill'].lower() and heal['callsStarted'])
        assert heal['mode'] == 'live' and heal['callsStarted'], 'offline boot did not recover'
        # v1.35: your own RPC node, saved from the Data sources panel and applied at once
        page5.evaluate("document.getElementById('srcModal').classList.add('open'); document.querySelector('#rpcCard details').open = true")
        page5.fill('#rpcSol', 'https://mainnet.helius-rpc.com/?api-key=test'); page5.click('#rpcSolSave'); time.sleep(0.3)
        rpc = page5.evaluate("(function(){ return { cfg: TL.CONFIG.solRpc, stored: localStorage.getItem('tl.solRpc'), msg: document.getElementById('rpcMsg').textContent.slice(0, 40) }; })()")
        page5.fill('#rpcSol', ''); page5.click('#rpcSolSave'); time.sleep(0.2)
        rpc2 = page5.evaluate("(function(){ return { cfg: TL.CONFIG.solRpc, stored: localStorage.getItem('tl.solRpc') }; })()")
        print('v1.35 own RPC node:', json.dumps(rpc), '| cleared:', json.dumps(rpc2), '| correct:', rpc['cfg'].startswith('https://mainnet.helius-rpc.com') and rpc['stored'] and 'your node' in rpc['msg'] and rpc2['stored'] is None and 'publicnode' in rpc2['cfg'])
        # v1.36: the panel names the build, so a freshly installed file can be told from the old one
        page5.evaluate("TL.ui.renderStatus()")
        build = page5.evaluate("(function(){ return { tag: document.getElementById('buildTag').textContent, v: window.TL_BUILD && window.TL_BUILD.version }; })()")
        print('v1.36 build tag in the panel:', json.dumps(build), '| correct:', bool(build['v']) and build['tag'].startswith('v' + build['v']) and 'UTC' in build['tag'])
        # v1.37: the project's links sit in the header and the footer and come from CONFIG.links; v1.94: X only
        links = page5.evaluate("(function(){ var a = Array.from(document.querySelectorAll('a[data-link]')).filter(function (x) { return !x.hidden; }); return { n: a.length, hrefs: a.map(function (x) { return x.href; }), header: !!document.querySelector('.top-right .social a[data-link=\"x\"]'), footer: !!document.querySelector('.foot-links a[data-link=\"x\"]'), botLinks: document.querySelectorAll('a[data-link=\"bot\"], a[href*=\"t.me/\"]').length, tgIcon: !!document.querySelector('.social-tg'), cfg: TL.CONFIG.links }; })()")
        print('v1.37 project links:', json.dumps(links), '| correct:', links['n'] >= 2 and links['header'] and links['footer'] and all(h == links['cfg']['x'] for h in links['hrefs']) and links['cfg']['x'] == 'https://x.com/ChameleonScopee' and 'bot' not in links['cfg'] and links['botLinks'] == 0 and not links['tgIcon'])
        page5.close()
        # ---------- v1.43: the Trading bot tab (v1.94: the Mint NFT tab is gone: the collection was on Robinhood Chain) ----------
        import urllib.request
        def nft_mock(qs): urllib.request.urlopen('http://localhost:8787/_nft?' + qs).read()  # the mock's switches for the site's static files (here: the kit downloads)
        nft_mock('down=0&dl=0')
        page6 = ctx.new_page(); attach(page6)
        page6.goto(FILE + '?api=http://localhost:8787#/nft', wait_until='domcontentloaded')
        page6.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=20000); time.sleep(0.8)
        tabs = page6.evaluate("[...document.querySelectorAll('#siteTabs button')].filter(function(b){ return getComputedStyle(b).display !== 'none'; }).map(function(b){ return b.dataset.tab; })")  # v1.52: About and Roadmap exist in the strip but show only while the gate is up
        nonft = page6.evaluate("({ tab: document.querySelector('#siteTabs [aria-pressed=\"true\"]').dataset.tab, nftTab: !!document.getElementById('tabNft'), nftModule: !!TL.nft, mint: document.body.innerText.indexOf('Mint NFT') >= 0, feed: !document.getElementById('tabTrenches').hidden })")
        print('v1.43 tabs (v2.00: + Valley):', tabs, '| v1.94 no NFT tab, #/nft lands on the feed:', json.dumps(nonft), '| correct:', tabs == ['trenches', 'xray', 'btc', 'course', 'bot', 'poly', 'valley'] and not nonft['nftTab'] and not nonft['nftModule'] and not nonft['mint'] and nonft['feed'] and nonft['tab'] == 'trenches')
        assert tabs == ['trenches', 'xray', 'btc', 'course', 'bot', 'poly', 'valley'], 'tab order'
        # v1.44: the network switch shows only where there is a feed per network (Trenches, Smart Tracking); elsewhere it is hidden
        sw = {}
        for h in ('#/bot', '#/btc', '#/course', '#/poly', '#/smart', '#/'):
            page6.evaluate("location.hash = '%s'" % h); time.sleep(0.4)
            sw[h] = page6.evaluate("(function(){ var el = document.getElementById('netSwitch'); return !el.hidden && getComputedStyle(el).display !== 'none'; })()")
        page6.evaluate("location.hash = TL.ui.tokenHref(TL.ui.visible()[0])"); time.sleep(0.6)
        sw['token'] = page6.evaluate("(function(){ var el = document.getElementById('netSwitch'); return !el.hidden && getComputedStyle(el).display !== 'none'; })()")
        page6.evaluate("location.hash = '#/'; TL.bottab.closeWarn(); TL.bottab.warned = false"); time.sleep(0.5)  # the visit to #/bot above used up the once-per-page warning; the bot checks below expect it fresh
        print('v1.44 network switch shown:', json.dumps(sw))
        # v1.45: the calls strip stays on the screen on a network without calls today, naming the other network's count
        page6.evaluate("location.hash = '#/'"); time.sleep(0.5); page6.click('#netSwitch [data-net="robinhood"]'); time.sleep(1.2)
        es = page6.evaluate("(function(){ var s = document.querySelector('#dayBar .callstrip'); var sol = TL.calls.stats('solana', TL.DAY).calls, hood = TL.calls.stats('robinhood', TL.DAY).calls; return { strip: !!s, hood: hood, sol: sol, lead: s ? s.querySelector('.cs-lead').textContent.replace(/\\s+/g, ' ').trim() : '', empty: s ? !!s.querySelector('.cs-empty') : null, text: s ? s.textContent.replace(/\\s+/g, ' ').slice(0, 160) : '' }; })()")
        page6.click('#netSwitch [data-net="solana"]'); time.sleep(0.8)
        print('v1.45 calls strip on the quiet network:', json.dumps(es))
        assert es['strip'] and (es['hood'] > 0 or (es['empty'] and 'none in 24h on Robinhood Chain' in es['lead'])), 'calls strip must stay on screen'  # v2.10: a quiet network says so, then the best of the week
        assert sw == {'#/bot': False, '#/btc': False, '#/course': False, '#/poly': False, '#/smart': True, '#/': True, 'token': False}, 'network switch visibility'
        # ---- Trading bot ----
        page6.evaluate("window.scrollTo(0, 0)"); page6.click('#siteTabs [data-tab="bot"]'); time.sleep(0.8)
        b1 = page6.evaluate("""({ tab: document.querySelector('#siteTabs [aria-pressed="true"]').dataset.tab, shown: !document.getElementById('tabBot').hidden, warn: document.getElementById('botWarn').classList.contains('open'), os: TL.bottab.os,
          dl: [...document.querySelectorAll('#tabBot [data-dl]')].map(function(a){ return { off: a.getAttribute('aria-disabled'), href: a.getAttribute('href'), size: a.parentNode.querySelector('[data-dlsize]').textContent }; }), note: !document.getElementById('botDlNote').hidden && document.getElementById('botDlNote').textContent.slice(0, 40), toc: document.querySelectorAll('#tabBot .tbot-toc a').length, sections: [...document.querySelectorAll('#tabBot .tbot-sec')].map(function(s){ return s.id; }), pins: document.querySelectorAll('#tabBot .tbot-pin').length, shots: [...document.querySelectorAll('#tabBot .tbot-frame img')].map(function(i){ return i.naturalWidth; }) })""")
        print('v1.43 bot tab:', json.dumps(b1))
        assert b1['tab'] == 'bot' and b1['shown'] and b1['warn'] and b1['os'] in ('mac', 'win') and len(b1['dl']) == 2 and all(d['off'] == 'true' and d['href'] is None and d['size'] == 'not available yet' for d in b1['dl']) and b1['note'] and b1['toc'] == 6 and b1['sections'] == ['tbotHow', 'tbotCalls', 'tbotRecord', 'tbotSettings', 'tbotSetup', 'tbotDownload'] and b1['pins'] == 20 and all(w > 0 for w in b1['shots']), 'bot tab'
        page6.click('#botWarnOk'); time.sleep(0.3)
        page6.click('#siteTabs [data-tab="trenches"]'); time.sleep(0.3); page6.click('#siteTabs [data-tab="bot"]'); time.sleep(0.4)
        b2 = page6.evaluate("({ warn: document.getElementById('botWarn').classList.contains('open'), shown: !document.getElementById('tabBot').hidden })")
        page6.click('#botRisks'); time.sleep(0.3); b3 = page6.evaluate("document.getElementById('botWarn').classList.contains('open')")
        page6.check('#botWarnNever'); page6.click('#botWarnOk'); time.sleep(0.2)
        print('v1.43 bot warning once per visit:', json.dumps(b2), '| reopened by the button:', b3, '| never again stored:', page6.evaluate("localStorage.getItem('tl.botWarnNever')"))
        assert not b2['warn'] and b2['shown'] and b3 and page6.evaluate("localStorage.getItem('tl.botWarnNever')") == 'true', 'bot warning'
        # Mac / Windows steps
        page6.click('#botOs [data-pick="win"]'); time.sleep(0.2)
        os_ = page6.evaluate("({ cls: document.getElementById('tabBot').className, macHidden: getComputedStyle(document.querySelector('#tabBot [data-os=\"mac\"]')).display === 'none', winShown: getComputedStyle(document.querySelector('#tabBot [data-os=\"win\"]')).display !== 'none', note: document.getElementById('botOsNote').textContent, stored: localStorage.getItem('tl.botOs') })")
        page6.click('#botOs [data-pick="mac"]'); time.sleep(0.2)
        os2 = page6.evaluate("({ macShown: getComputedStyle(document.querySelector('#tabBot [data-os=\"mac\"]')).display !== 'none', winHidden: getComputedStyle(document.querySelector('#tabBot [data-os=\"win\"]')).display === 'none' })")
        print('v1.43 bot OS switch:', json.dumps(os_), '| back to mac:', json.dumps(os2))
        assert 'os-win' in os_['cls'] and os_['macHidden'] and os_['winShown'] and os_['note'].startswith('Steps for Windows') and os_['stored'] == '"win"' and os2['macShown'] and os2['winHidden'], 'OS switch'
        # the kit files appear on the site: the buttons go live by themselves on the next check
        nft_mock('dl=1'); page6.evaluate("TL.bottab.checkDownloads()"); time.sleep(1.0)
        dl = page6.evaluate("({ links: [...document.querySelectorAll('#tabBot [data-dl]')].map(function(a){ return { off: a.getAttribute('aria-disabled'), href: a.getAttribute('href'), download: a.getAttribute('download'), size: a.parentNode.querySelector('[data-dlsize]').textContent }; }), note: document.getElementById('botDlNote').hidden })")
        nft_mock('dl=0')
        print('v1.43 bot downloads published:', json.dumps(dl))
        assert all(d['off'] is None and d['href'].endswith('/downloads/' + d['download']) and d['size'] == '1 KB' for d in dl['links']) and dl['note'] and dl['links'][0]['download'] == 'Trenchlight-kit-mac.zip' and dl['links'][1]['download'] == 'Trenchlight-kit-windows.zip', 'downloads'
        # in-page navigation, pins and the terminal button
        page6.click('#tabBot .tbot-toc a[data-jump="tbotDownload"]'); page6.wait_for_function('window.scrollY > 500', timeout=5000); time.sleep(0.2)
        jb = page6.evaluate("({ hash: location.hash, tab: document.querySelector('#siteTabs [aria-pressed=\"true\"]').dataset.tab, scrolled: window.scrollY > 500 })")
        page6.evaluate("document.querySelector('#tbotCalls .tbot-pin[data-pin=\"3\"]').click()"); time.sleep(0.2)
        pin = page6.evaluate("({ lit: document.querySelector('#tbotCalls .tbot-legend [data-pin=\"3\"]').classList.contains('is-on'), pinLit: document.querySelector('#tbotCalls .tbot-pin[data-pin=\"3\"]').classList.contains('is-on') })")
        page6.click('#botToTerminal'); time.sleep(0.5)
        term = page6.evaluate("({ hash: location.hash, tab: document.querySelector('#siteTabs [aria-pressed=\"true\"]').dataset.tab, botHidden: document.getElementById('tabBot').hidden, btcShown: !document.getElementById('tabBtc').hidden })")
        print('v1.43 bot jump:', json.dumps(jb), '| pin 3:', json.dumps(pin), '| open the BTC Machine:', json.dumps(term))
        assert jb['hash'] == '#/bot' and jb['tab'] == 'bot' and jb['scrolled'] and pin['lit'] and pin['pinLit'] and term['hash'] == '#/btc' and term['tab'] == 'btc' and term['botHidden'] and term['btcShown'], 'bot navigation'
        page6.evaluate("location.hash = '#/bot'"); time.sleep(0.4); page6.evaluate("window.scrollTo(0, 0)"); page6.screenshot(path=str(OUT / 'v143_bot.png'))
        # a fresh page with the warning switched off: the tab opens quietly
        page6b = ctx.new_page(); attach(page6b)
        page6b.goto(FILE + '?api=http://localhost:8787#/bot', wait_until='domcontentloaded'); page6b.wait_for_function("TL.bottab && TL.bottab.bound", timeout=15000); time.sleep(0.5)
        print('v1.43 bot tab on a fresh page, warning off:', page6b.evaluate("({ warn: document.getElementById('botWarn').classList.contains('open'), shown: !document.getElementById('tabBot').hidden })"))
        assert not page6b.evaluate("document.getElementById('botWarn').classList.contains('open')"), 'warning must stay off once declined'
        page6b.close(); page6.close()
        # the phone: no sideways overflow on the Trading bot tab
        page7 = ctx.new_page(); page7.set_viewport_size({'width': 390, 'height': 844}); attach(page7)
        page7.goto(FILE + '?api=http://localhost:8787#/bot', wait_until='domcontentloaded'); page7.wait_for_function("TL.bottab && TL.bottab.bound", timeout=15000); time.sleep(0.8)
        if page7.evaluate("document.getElementById('botWarn').classList.contains('open')"): page7.click('#botWarnOk'); time.sleep(0.3)
        m3 = page7.evaluate("({ overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1, shown: !document.getElementById('tabBot').hidden })")
        page7.screenshot(path=str(OUT / 'v143_bot_phone.png'))
        print('v1.43 phone bot:', json.dumps(m3))
        assert not m3['overflow'] and m3['shown'], 'phone layout'
        page7.close()
        # v1.50: one header line on every desktop width: the tabs and the right cluster share a row, the page never scrolls sideways,
        # the strip gives way (scrolls, with a fade on the side that hides more) instead of the cluster wrapping under the tabs
        page8 = ctx.new_page(); attach(page8)
        hdr = {}
        for w in (1512, 1280, 1000):
            page8.set_viewport_size({'width': w, 'height': 700}); page8.goto(FILE + '?api=http://localhost:8787', wait_until='domcontentloaded'); page8.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=20000); time.sleep(0.5)
            hdr[w] = page8.evaluate("""(function(){ var tabs = document.querySelector('.tabs'), tr = document.querySelector('.top-right'), net = document.querySelector('#netSwitch'), acct = document.getElementById('acctBtn'); var r = function(e){ return e.getBoundingClientRect(); };
              return { sameRow: Math.abs(r(tabs).top - r(tr).top) < 8, overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1, soonHidden: getComputedStyle(document.querySelector('.net-soon')).display === 'none', netShown: !net.hidden && r(net).width > 30, acctShown: r(acct).width > 30, tabsScroll: tabs.scrollWidth - tabs.clientWidth, fade: tabs.classList.contains('fade-r'), rightInside: r(tr).right <= document.documentElement.clientWidth }; })()""")
        print('v1.50 header:', json.dumps(hdr), '| correct:', all(v['sameRow'] and not v['overflow'] and v['soonHidden'] and v['netShown'] and v['acctShown'] and v['rightInside'] for v in hdr.values()) and hdr[1512]['tabsScroll'] == 0 and hdr[1280]['tabsScroll'] == 0 and (hdr[1000]['tabsScroll'] == 0 or hdr[1000]['fade']))
        assert all(v['sameRow'] and not v['overflow'] and v['soonHidden'] and v['netShown'] and v['acctShown'] and v['rightInside'] for v in hdr.values()) and hdr[1512]['tabsScroll'] == 0 and hdr[1280]['tabsScroll'] == 0 and (hdr[1000]['tabsScroll'] == 0 or hdr[1000]['fade']), 'header row'
        page8.close()
        # ---------- v1.94: the gate. On the domain (here ?gate=phantom) the terminal opens for anyone who signs in with Phantom: a visitor
        # sees About, Roadmap and the sign-in; nothing polls until Phantom gives an address; a returning visitor goes straight in; a sign-out
        # brings the gate back. No account server is asked at any point, no other wallet is offered, nothing about a token
        # subscription or an NFT is shown anywhere
        nft_mock('down=0&dl=0')
        STUB = """(function(){ if (window.__walletAddr) return; var addr = 'Gate' + '8'.repeat(40); window.__walletAddr = addr; window.__connects = [];
          window.solana = { isPhantom: true, publicKey: null, connect: async function (o) { window.__connects.push(o || null); if (o && o.onlyIfTrusted && !sessionStorage.getItem('__trusted')) throw new Error('not trusted'); sessionStorage.setItem('__trusted', '1'); window.solana.publicKey = { toString: function () { return addr; } }; return { publicKey: window.solana.publicKey }; }, disconnect: async function () { sessionStorage.removeItem('__trusted'); }, signMessage: async function () { window.__signedMsg = true; throw new Error('no signing expected'); } }; })()"""
        acct0 = json.loads(urllib.request.urlopen('http://localhost:8787/_account').read())
        # no Phantom in the browser: the gate offers to get it, nothing else
        ctxn = b.new_context(viewport={'width': 1440, 'height': 960}, color_scheme='dark'); fake_cdn(ctxn); pageN = ctxn.new_page(); attach(pageN)
        pageN.goto(FILE + '?api=http://localhost:8787&gate=phantom#/', wait_until='domcontentloaded'); time.sleep(1.5)
        gn = pageN.evaluate("""({ gated: document.body.classList.contains('gated'), gate: !document.getElementById('tabGate').hidden, connect: !!document.querySelector('#gateActions [data-gate="in"]'), get: (document.querySelector('#gateActions a.pt-cta') || {}).href || '', note: document.getElementById('gateActions').textContent.indexOf('Phantom is not in this browser') >= 0, booted: !!TL.ui._engineBooted })""")
        pageN.close(); ctxn.close()
        # Phantom in the browser
        ctxg = b.new_context(viewport={'width': 1440, 'height': 960}, color_scheme='dark'); fake_cdn(ctxg); page9 = ctxg.new_page(); attach(page9); page9.add_init_script(STUB)
        page9.goto(FILE + '?api=http://localhost:8787&gate=phantom#/smart', wait_until='domcontentloaded'); time.sleep(1.5)
        g1 = page9.evaluate("""({ gated: document.body.classList.contains('gated'), gate: !document.getElementById('tabGate').hidden, xray: document.getElementById('tabXray').hidden, tabs: [...document.querySelectorAll('#siteTabs button')].filter(function(b){ return getComputedStyle(b).display !== 'none'; }).map(function(b){ return b.textContent.trim(); }), booted: !!TL.ui._engineBooted, rows: document.querySelectorAll('#feed .row').length,
          title: document.getElementById('ptTitle').innerText.replace(/\\s+/g, ' ').trim(), lead: document.getElementById('ptSub').textContent + ' ' + document.getElementById('gateNote').textContent, buttons: [...document.querySelectorAll('#gateActions [data-gate]')].map(function(b){ return b.textContent.trim(); }), rules: [], portal: !document.getElementById('portal').hidden, eyes: document.querySelectorAll('#portal .pt-eye svg').length, ghost: document.querySelectorAll('#ptGhost .gt').length, header: document.getElementById('acctBtn').textContent })""")
        # v2.21: the narrative before the door: the portal asks Jupiter for the first three words itself (the engine stays off) and shows the
        # hottest quantum coins in superposition: pictures blurred, tickers flickering, numbers hidden; the rug and the look-alike stay out
        page9.wait_for_function("document.querySelectorAll('#ptRadar .pr-card:not(.ph)').length >= 4", timeout=15000); time.sleep(0.3)
        gq = page9.evaluate("""({ count: document.getElementById('ptRadarCount').textContent, cards: [...document.querySelectorAll('#ptRadar .pr-card:not(.ph) .pr-b b')].map(function(b){ return b.textContent; }),
          words: [...document.querySelectorAll('#ptRadar .pr-card:not(.ph) .pr-b small')].map(function(b){ return b.textContent; }), text: document.getElementById('ptRadar').innerText.replace(/\\s+/g, ' '),
          blurred: getComputedStyle(document.querySelector('#ptRadar .pr-card:not(.ph) .pr-pic img')).filter, badge: document.querySelector('#portal .pt-badge').textContent, hidden: document.getElementById('ptRadar').hidden,
          booted: !!TL.ui._engineBooted, rows: document.querySelectorAll('#feed .row').length, hero: document.querySelectorAll('#qHero .qc').length })""")
        askedGate = json.loads(urllib.request.urlopen('http://localhost:8787/_quantum').read())['asked']
        # v2.24: lighter. Under the portal the terminal is not drawn, and the portal has no big blurred, blended or backdrop-blurred layer
        gl = page9.evaluate("""(function(){ var big = 0, back = 0, blend = 0;
          document.querySelectorAll('#portal *').forEach(function(el){ var cs = getComputedStyle(el), r = el.getBoundingClientRect(), area = r.width * r.height;
            if (cs.filter.indexOf('blur') >= 0 && area > 60000) big++; if (cs.backdropFilter && cs.backdropFilter !== 'none') back++; if (cs.mixBlendMode !== 'normal' && area > 60000) blend++; });
          return { big: big, back: back, blend: blend, cover: document.body.classList.contains('portal-cover'), shell: getComputedStyle(document.querySelector('.shell')).visibility }; })()""")
        page9.click('#portal .pt-foot a[href="#/about"]'); time.sleep(0.5)  # v2.10: About is reached from the portal, which steps aside for it
        g2 = page9.evaluate("({ hash: location.hash, about: !document.getElementById('tabAbout').hidden, cards: [...document.querySelectorAll('#tabAbout .pub-card h3')].map(function(h){ return h.textContent; }), text: document.getElementById('tabAbout').innerText })")
        page9.click('#siteTabs [data-tab="roadmap"]'); time.sleep(0.4)
        g3 = page9.evaluate("({ roadmap: !document.getElementById('tabRoadmap').hidden, steps: [...document.querySelectorAll('#tabRoadmap .rm-step h3')].map(function(h){ return h.textContent; }), now: document.querySelectorAll('#tabRoadmap .rm-step.now').length, tree: !!document.querySelector('#rmTree .apple'), plain: document.getElementById('rmTree').classList.contains('plain'), links: document.querySelectorAll('#rmTree a').length, text: document.getElementById('tabRoadmap').innerText })")
        page9.screenshot(path=str(OUT / 'v194_roadmap.png'))
        page9.evaluate("location.hash = '#/'"); time.sleep(0.5); page9.screenshot(path=str(OUT / 'v194_gate.png'))
        page9.click('#gateActions [data-gate="in"]')
        page9.wait_for_function("document.getElementById('portal').hidden && document.querySelectorAll('#feed .row').length > 3", timeout=20000); time.sleep(2.2)  # v2.10: the light plays first
        page9.wait_for_function("document.querySelectorAll('#qHero .qc').length >= 4", timeout=10000)  # v2.21: the portal's coins are handed to the terminal: the radar on top is full at once
        gh = page9.evaluate("({ cards: [...document.querySelectorAll('#qHero .qc .qc-b b')].map(function(b){ return b.textContent; }), first: document.getElementById('tabTrenches').firstElementChild.id, hidden: document.getElementById('qHero').hidden })")
        # v2.24: past the door the terminal is drawn again; no backdrop blur in it, and the logo runs no endless animation on its drawing
        gl2 = page9.evaluate("""(function(){ var back = 0; document.querySelectorAll('.shell *').forEach(function(el){ var cs = getComputedStyle(el); if (cs.backdropFilter && cs.backdropFilter !== 'none') back++; });
          var endless = document.getAnimations().filter(function(a){ var t = a.effect && a.effect.target; return a.playState === 'running' && a.animationName !== 'chamBlinkOnce' && t && t.closest && t.closest('svg.cham'); }).length;
          return { back: back, endless: endless, cover: document.body.classList.contains('portal-cover'), shell: getComputedStyle(document.querySelector('.shell')).visibility, orbit: document.querySelectorAll('.brand-mark .q-orb').length }; })()""")
        g4 = page9.evaluate("({ signed: TL.account.signedIn(), addr: TL.account.session && TL.account.session.address, gated: document.body.classList.contains('gated'), booted: !!TL.ui._engineBooted, tabs: [...document.querySelectorAll('#siteTabs button')].filter(function(b){ return getComputedStyle(b).display !== 'none'; }).length, hash: location.hash, toast: (document.getElementById('toast') || {}).textContent || '', header: document.getElementById('acctBtn').textContent, signedMsg: !!window.__signedMsg })")
        # a returning visitor: straight in, Phantom asked quietly (onlyIfTrusted)
        page9.goto(FILE + '?api=http://localhost:8787&gate=phantom&r=1#/smart', wait_until='domcontentloaded'); time.sleep(2.0)
        g5 = page9.evaluate("({ gated: document.body.classList.contains('gated'), xray: !document.getElementById('tabXray').hidden, booted: !!TL.ui._engineBooted, quiet: (window.__connects || []).some(function(o){ return o && o.onlyIfTrusted; }) })")
        # a sign-out from the header menu: the page comes back on the gate
        page9.click('#acctBtn'); time.sleep(0.3)
        g6 = page9.evaluate("({ text: document.getElementById('acctMenu').textContent.replace(/\\s+/g, ' ').trim(), buttons: [...document.querySelectorAll('#acctMenu [data-ac]')].map(function(b){ return b.dataset.ac; }) })")
        page9.click('#acctMenu [data-ac="out"]'); time.sleep(0.5)
        page9.wait_for_function("!!(window.TL && TL.ui && TL.account) && document.body.classList.contains('gated')", timeout=20000); time.sleep(0.8)  # the sign-out reloads the page: wait for the new one
        g7 = page9.evaluate("({ gated: document.body.classList.contains('gated'), gate: !document.getElementById('tabGate').hidden, booted: !!TL.ui._engineBooted, signed: TL.account.signedIn() })")
        acct1 = json.loads(urllib.request.urlopen('http://localhost:8787/_account').read())
        print('v2.21 portal radar:', json.dumps(gq, ensure_ascii=False), '| asked:', askedGate[-6:], '| after the door:', json.dumps(gh))
        gqOk = gq['count'] == '4 quantum coins moving on Solana right now' and gq['cards'] == ['QCAT', 'QUBIT', 'QUANT', 'PQDOGE'] and gq['words'] == ['quantum', 'qubit', 'quant', 'post-quantum'] \
            and '$??.?K' in gq['text'] and '$820' not in gq['text'] and 'QRUG' not in gq['text'] and 'QPIZZA' not in gq['text'] and 'blur' in gq['blurred'] and 'quantum narrative' in gq['badge'].lower() and not gq['hidden'] \
            and not gq['booted'] and gq['rows'] == 0 and gq['hero'] == 0 and all(w in askedGate for w in ('quantum', 'qubit', 'quant')) \
            and not gh['hidden'] and gh['first'] == 'qHero' and all(c in gh['cards'] for c in ('QCAT', 'QUBIT', 'QUANT', 'PQDOGE'))
        print('v2.21 the narrative on the portal, in superposition, then on top of the terminal | correct:', gqOk)
        assert gqOk, 'the portal radar'
        print('v2.24 lighter: on the portal', json.dumps(gl), '| past the door', json.dumps(gl2))
        glOk = gl['big'] == 0 and gl['back'] == 0 and gl['blend'] == 0 and gl['cover'] and gl['shell'] == 'hidden' \
            and gl2['back'] == 0 and gl2['endless'] == 0 and not gl2['cover'] and gl2['shell'] == 'visible' and gl2['orbit'] == 4
        print('v2.24 lighter: no big blurs on the portal, the terminal not drawn under it, no backdrop blur in the feed | correct:', glOk)
        assert glOk, 'the lighter site'
        print('v1.94 gate: no Phantom:', json.dumps(gn), '| visitor:', json.dumps(g1)[:500], '| about:', json.dumps({k: v for k, v in g2.items() if k != 'text'}), '| roadmap:', json.dumps({k: v for k, v in g3.items() if k != 'text'}), '| signed in:', json.dumps(g4), '| return:', json.dumps(g5), '| menu:', json.dumps(g6), '| signed out:', json.dumps(g7), '| account server:', acct0.get('puts'), acct1.get('puts'))
        words = g1['lead'] + ' ' + g1['title'] + ' ' + g2['text'] + ' ' + g3['text'] + ' ' + ' '.join(g1['rules'])
        gOk = gn['gated'] and gn['gate'] and not gn['connect'] and gn['get'].startswith('https://phantom.com/download') and gn['note'] and not gn['booted'] \
            and g1['gated'] and g1['gate'] and g1['xray'] and g1['tabs'] == ['Valley', 'About', 'Roadmap'] and not g1['booted'] and g1['rows'] == 0 and g1['title'] == 'CHAMELEON' and g1['buttons'] == ['Connect Phantom'] and g1['portal'] and g1['eyes'] == 2 and g1['ghost'] == 2 and 'superposition' in g1['lead'] and 'public address' in g1['lead'] and g1['header'] == 'Connect Phantom' \
            and g2['hash'] == '#/about' and g2['about'] and 'The Telegram bot' not in g2['cards'] and len(g2['cards']) == 7 and g2['cards'][0] == 'Quantum radar' and 'Chameleon Valley' in g2['cards'] and 'not a quantum computer' in g2['text'] and 'Phantom' in g2['text'] and 'Robinhood Chain' in g2['text'] \
            and g3['roadmap'] and g3['steps'] == ['The observation', 'Measurement', 'Entanglement', 'Many worlds', 'More qubits'] and g3['now'] == 1 and g3['tree'] and g3['plain'] and g3['links'] == 0 and 'Chameleon on Solana' not in g3['text'] \
            and not any(w in words for w in ('Telegram', 'NFT', 'subscription', 'treasury', 'MetaMask', 'Solflare', 'Robinhood Chain wallet')) \
            and g4['signed'] and g4['addr'] == 'Gate' + '8' * 40 and not g4['gated'] and g4['booted'] and g4['tabs'] == 7 and g4['hash'] == '#/' and 'Signed in with Phantom' in g4['toast'] and g4['header'] == 'Gate…8888' and not g4['signedMsg'] \
            and not g5['gated'] and g5['xray'] and g5['booted'] and g5['quiet'] \
            and 'Phantom · Solana' in g6['text'] and g6['buttons'] == ['out'] and 'bot' not in g6['text'].lower() \
            and g7['gated'] and g7['gate'] and not g7['booted'] and not g7['signed'] and acct1.get('puts') == acct0.get('puts')
        print('v1.94 Phantom gate: | correct:', gOk)
        assert gOk, 'the Phantom gate'
        page9.close(); ctxg.close()
        b.close()
finally:
    srv.terminate()
print('js errors:', json.dumps(errors[:10], indent=1) if errors else 'none')
