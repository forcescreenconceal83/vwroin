#!/usr/bin/env python3
# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""Load test: fill the store with N tokens, simulate a trade stream, measure recompute / render / visible timings."""
import subprocess, sys, time, pathlib, json
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = (ROOT / 'dist' / 'trenchlight_feed.html').as_uri()
N = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
srv = subprocess.Popen([sys.executable, str(ROOT / 'mock' / 'server.py'), '8787']); time.sleep(0.8)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1440, 'height': 960})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(FILE + '?api=http://localhost:8787'); pg.wait_for_function("document.querySelectorAll('#feed .row').length > 3", timeout=20000); time.sleep(2)
        res = pg.evaluate("""(N) => {
          const t0 = performance.now();
          for (let i = 0; i < N; i++) {
            const t = TL.store.upsert({ chain: 'solana', address: 'Load' + i + 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump', name: 'Load ' + i, symbol: 'LD' + (i % 97), launchpad: 'pump.fun', createdAt: Date.now() - i * 4000, curve: (i % 100) / 100, mc: 3000 + (i % 50) * 200, holders: i % 40, dev: { address: 'd' + (i % 300) }, mintAuth: false, freezeAuth: false, lpLocked: true, tx: { m5: { b: i % 5, s: i % 3 }, h1: { b: i % 30, s: i % 20 } }, vol: { m5: i % 100, h1: i % 1000 }, chg: { m5: (i % 20) - 10, h1: (i % 60) - 30 } });
          }
          const t1 = performance.now();
          TL.store.recompute();
          const t2 = performance.now();
          TL.ui.renderAll();
          const t3 = performance.now();
          const vis = TL.ui.visible(); const t4 = performance.now();
          TL.ui.renderFeed(); const t5 = performance.now();
          // simulate 200 trade updates like the PumpPortal stream would deliver in ~10 s
          const ids = Object.keys(TL.store.tokens).slice(0, 200);
          const t6 = performance.now();
          ids.forEach((id, k) => { const tok = TL.store.tokens[id]; tok.tx.m5 = tok.tx.m5 || { b: 0, s: 0 }; tok.tx.m5.b++; TL.store.upsert({ chain: tok.chain, address: tok.address, mc: (tok.mc || 1000) * 1.01, curve: Math.min(0.99, (tok.curve || 0) + 0.001) }); if (TL.ui.markDirty) TL.ui.markDirty(tok); });
          const t7 = performance.now();
          return { tokens: Object.keys(TL.store.tokens).length, upsertMs: Math.round(t1 - t0), recomputeMs: Math.round(t2 - t1), renderAllMs: Math.round(t3 - t2), visibleMs: Math.round(t4 - t3), renderFeedMs: Math.round(t5 - t4), tradeUpsertsMs: Math.round(t7 - t6), rows: document.querySelectorAll('#feed .row').length, visibleCount: vis.length };
        }""", N)
        print(json.dumps(res))
        # let timers run for a while and measure long tasks
        pg.evaluate("window.__lt = []; new PerformanceObserver(l => l.getEntries().forEach(e => window.__lt.push(Math.round(e.duration)))).observe({ entryTypes: ['longtask'] });")
        time.sleep(12)
        print('long tasks (ms) in 12 s:', pg.evaluate("window.__lt"), '| errors:', errs[:3])
        b.close()
finally:
    srv.terminate()
