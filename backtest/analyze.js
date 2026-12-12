// 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
// Chameleon backtest v1: runs inside the site page (window.__kl = 1m klines per token, window.__feat = features, window.__pop).
// Returns strategy tables. Evaluate: (function(){ ... })()
(function () {
  const feat = {}; (window.__feat || []).forEach(f => { feat[f.a] = f; });
  const pop = window.__pop || {};
  const H = 120; // minutes after a call to judge it
  function series(a) {
    const L = window.__kl[a]; if (!L || !L.length) return null;
    const f = feat[a] || {}; const supply = f.supply || 1e9;
    const byMin = {}; L.forEach(c => { byMin[c[0]] = c; });
    const maxM = L[L.length - 1][0];
    const close = new Array(maxM + 1), high = new Array(maxM + 1), low = new Array(maxM + 1), vol = new Array(maxM + 1);
    let last = null;
    for (let m = 0; m <= maxM; m++) {
      const c = byMin[m];
      if (c) { close[m] = c[4] * supply; high[m] = c[2] * supply; low[m] = c[3] * supply; vol[m] = c[5]; last = close[m]; }
      else { close[m] = last; high[m] = last; low[m] = last; vol[m] = 0; }
    }
    // the first minute before any trade: carry the first known value backwards
    let firstKnown = close.findIndex(x => x != null); for (let m = 0; m < firstKnown; m++) { close[m] = close[firstKnown]; high[m] = close[firstKnown]; low[m] = close[firstKnown]; }
    return { close, high, low, vol, maxM, gm: f.g ? Math.round((f.g - f.c) / 60e3) : null, f };
  }
  const S = {}; Object.keys(window.__kl).forEach(a => { const s = series(a); if (s) S[a] = s; });
  function peak(s, m1, m2) { let p = 0; for (let m = m1 + 1; m <= Math.min(m2, s.maxM); m++) if (s.high[m] > p) p = s.high[m]; return p; }
  function trough(s, m1, m2) { let p = Infinity; for (let m = m1 + 1; m <= Math.min(m2, s.maxM); m++) if (s.low[m] < p) p = s.low[m]; return p === Infinity ? null : p; }
  function volume(s, m1, m2) { let v = 0; for (let m = Math.max(0, m1 + 1); m <= Math.min(m2, s.maxM); m++) v += s.vol[m]; return v; }
  function at(s, m) { return m <= s.maxM ? s.close[m] : s.close[s.maxM]; }
  function outcome(s, m) { // judge a call made at minute m
    const mc = at(s, m); if (!mc) return null;
    const horizon = Math.min(m + H, s.maxM); if (horizon - m < 45) return null; // not enough history yet
    const pk = peak(s, m, horizon) / mc, tr = trough(s, m, horizon) / mc, end = at(s, horizon) / mc;
    return { mc, peakX: pk, troughX: tr, endX: end, rug: end < 0.35, hit15: pk >= 1.5, hit2: pk >= 2, hit3: pk >= 3 };
  }
  function summarize(name, rows) {
    const n = rows.length; if (!n) return { name, n: 0 };
    const q = (arr, p) => { const a = arr.slice().sort((x, y) => x - y); return a[Math.min(a.length - 1, Math.floor(p * a.length))]; };
    const pk = rows.map(r => r.o.peakX), end = rows.map(r => r.o.endX);
    return { name, n, hit15: +(rows.filter(r => r.o.hit15).length / n).toFixed(2), hit2: +(rows.filter(r => r.o.hit2).length / n).toFixed(2), hit3: +(rows.filter(r => r.o.hit3).length / n).toFixed(2), rug: +(rows.filter(r => r.o.rug).length / n).toFixed(2), medPeak: +q(pk, 0.5).toFixed(2), medEnd: +q(end, 0.5).toFixed(2), meanEnd: +(end.reduce((a, b) => a + b, 0) / n).toFixed(2), p75End: +q(end, 0.75).toFixed(2) };
  }
  const out = { tokens: Object.keys(S).length, strategies: [] };
  // ---- A: the early call (age >= 6 min, cap >= $9K, 1h volume >= $8K) on the launches seen from birth, then on every token ----
  function stratA(addrs, name, minM, minMc, minVol) {
    const rows = [];
    addrs.forEach(a => { const s = S[a]; if (!s) return; for (let m = minM; m <= 60 && m <= s.maxM; m++) { const mc = at(s, m); if (mc >= minMc && mc <= 1e6 && volume(s, m - 60, m) >= minVol) { const o = outcome(s, m); if (o) rows.push({ a, m, o }); break; } } });
    return summarize(name, rows);
  }
  out.strategies.push(stratA(pop.fresh || [], 'A early call · launches seen from birth', 6, 9000, 8000));
  out.strategies.push(stratA(Object.keys(S), 'A early call · every token with history', 6, 9000, 8000));
  out.strategies.push(stratA(Object.keys(S), 'A early call, cap >= $25K', 6, 25000, 8000));
  // ---- graduated tokens: what happens after graduation, and after a confirmation wait ----
  const grads = (pop.grad || []).filter(a => S[a] && S[a].gm != null && S[a].gm >= 0);
  out.graduated = grads.length;
  function stratB(name, wait, holdFrac, filter) {
    const rows = [];
    grads.forEach(a => { const s = S[a], m = s.gm + wait; if (m > s.maxM) return; const mcG = at(s, s.gm), mcNow = at(s, m), pk = Math.max(mcG, peak(s, s.gm, m)); if (!mcG || !mcNow) return;
      if (mcNow < holdFrac * pk) return; if (filter && !filter(s.f, s, m)) return; const o = outcome(s, m); if (o) rows.push({ a, m, o }); });
    return summarize(name, rows);
  }
  out.strategies.push(stratB('B at graduation, no wait', 0, 0));
  [10, 15, 20, 30, 45].forEach(w => { out.strategies.push(stratB('B graduation + ' + w + ' min, holds >= 70% of its post-grad peak', w, 0.7)); });
  [15, 30].forEach(w => { out.strategies.push(stratB('B graduation + ' + w + ' min, holds >= 85%', w, 0.85)); });
  const clean = f => (f.bu == null || f.bu <= 0.15) && (f.sn == null || f.sn <= 0.15) && (!f.dev || f.dev.pct == null || f.dev.pct <= 0.05) && (f.top10 == null || f.top10 <= 0.3) && (f.rug == null || f.rug <= 0.15) && !f.wash;
  out.strategies.push(stratB('C graduation + 15 min, holds >= 70%, clean structure', 15, 0.7, f => clean(f)));
  out.strategies.push(stratB('C graduation + 30 min, holds >= 70%, clean structure', 30, 0.7, f => clean(f)));
  out.strategies.push(stratB('C + smart money >= 2 (as of now)', 15, 0.7, f => clean(f) && f.smart && f.smart.w >= 2));
  out.strategies.push(stratB('C + socials present', 15, 0.7, f => clean(f) && f.soc && (f.soc[0] || f.soc[1] || f.soc[2])));
  out.strategies.push(stratB('C + dev with no rug history and <= 3 launches', 15, 0.7, f => clean(f) && f.dev && !f.dev.rugs && (f.dev.l == null || f.dev.l <= 3)));
  out.strategies.push(stratB('C + graduation cap >= $60K', 15, 0.7, (f, s) => clean(f) && at(s, s.gm) >= 60000));
  out.strategies.push(stratB('C + volume 15 min after grad >= $50K', 15, 0.7, (f, s, m) => clean(f) && volume(s, s.gm, m) >= 50000));
  // ---- feature splits on the graduated set: does the feature separate winners (2x within 2 h of grad+15) from the rest? ----
  const base = []; grads.forEach(a => { const s = S[a], m = s.gm + 15; if (m > s.maxM) return; const o = outcome(s, m); if (o) base.push({ a, s, o, f: s.f }); });
  function split(name, pred) { const yes = base.filter(r => pred(r.f, r.s)), no = base.filter(r => !pred(r.f, r.s)); const rate = rows => rows.length ? +(rows.filter(r => r.o.hit2).length / rows.length).toFixed(2) : null; const rug = rows => rows.length ? +(rows.filter(r => r.o.rug).length / rows.length).toFixed(2) : null; return { name, yes: yes.length, yesHit2: rate(yes), yesRug: rug(yes), no: no.length, noHit2: rate(no), noRug: rug(no) }; }
  out.splits = [
    split('bundle <= 15%', f => f.bu != null && f.bu <= 0.15), split('sniper <= 15%', f => f.sn != null && f.sn <= 0.15), split('dev holds <= 5%', f => f.dev && f.dev.pct != null && f.dev.pct <= 0.05),
    split('top10 <= 30%', f => f.top10 != null && f.top10 <= 0.3), split('GMGN rug ratio <= 15%', f => f.rug != null && f.rug <= 0.15), split('smart wallets >= 2', f => f.smart && f.smart.w >= 2), split('smart wallets >= 5', f => f.smart && f.smart.w >= 5),
    split('any social link', f => f.soc && (f.soc[0] || f.soc[1] || f.soc[2])), split('X followers >= 1000', f => f.xf != null && f.xf >= 1000), split('dev first launch', f => f.dev && f.dev.l === 1), split('dev has rugs', f => f.dev && f.dev.rugs > 0),
    split('graduated within 30 min of birth', (f, s) => s.gm <= 30), split('graduated after 2 h', (f, s) => s.gm >= 120), split('grad cap >= $60K', (f, s) => at(s, s.gm) >= 60000), split('holds >= 85% of post-grad peak at +15', (f, s) => at(s, s.gm + 15) >= 0.85 * Math.max(at(s, s.gm), peak(s, s.gm, s.gm + 15))),
    split('vol 15 min after grad >= $50K', (f, s) => volume(s, s.gm, s.gm + 15) >= 50000), split('vol 15 min after grad >= $150K', (f, s) => volume(s, s.gm, s.gm + 15) >= 150000), split('insiders <= 10%', f => f.ins != null && f.ins <= 0.1), split('not wash', f => !f.wash), split('bot rate <= 20%', f => f.bot != null && f.bot <= 0.2)
  ];
  out.baseGrad15 = summarize('all graduated at +15 (no filter)', base.map(r => ({ o: r.o })));
  return out;
})()
