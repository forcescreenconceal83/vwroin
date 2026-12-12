#!/usr/bin/env python3
# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Mock of the public APIs the prototype calls, with the real response shapes observed on 15 Sep 2026.
Run: python3 mock/server.py 8787  then open dist/trenchlight_feed.html?api=http://localhost:8787"""
import os, re, json, sys, time, random, hashlib, struct, threading, base64
COUNTS = {}
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
PNG4 = 'iVBORw0KGgoAAAANSUhEUgAAAAQAAAAECAYAAACp8Z5+AAAAEklEQVR4nGPQe3b0PzJmIF0AAPj/LYEHSRf3AAAAAElFTkSuQmCC'
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import os as _os
sys_path = _os.path.dirname(_os.path.abspath(__file__))
import sys as _sys
_sys.path.insert(0, sys_path)
import gmgn_mock

NOW = int(time.time() * 1000)
random.seed(7)

def pump_coin(i, complete=False):
    real = 793100000000000 - int(random.random() * 400000000000000)
    return {
        "mint": "Mock%02dxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump" % i, "name": "Mock Coin %d" % i, "symbol": "MOCK%d" % i,
        "image_uri": "https://ipfs.io/ipfs/x", "creator": "Creator%dxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" % (i % 3),
        "created_timestamp": NOW - i * 90000, "complete": complete, "virtual_sol_reserves": 30000000000,
        "virtual_token_reserves": 1073000000000000, "total_supply": 1000000000000000, "market_cap": 27.9 + i,
        "usd_market_cap": (27.9 + i) * 100.6, "real_sol_reserves": int(random.random() * 5e9), "real_token_reserves": 0 if complete else real,
        "reply_count": i * 3, "twitter": "https://x.com/mock" if i % 2 else None, "telegram": None, "website": None,
        "last_trade_timestamp": NOW - i * 1000, "pool_address": "Pool%dxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" % i,
        "king_of_the_hill_timestamp": NOW - 60000 if i == 2 else None
    }

HEAD_BLOCK = 63710000
T_LAUNCH = "0x8d4aad4953d0ca700d468f3753aa14432d1b35b43ec6409f051fb6aa43a89607"
T_GRAD = "0x0a44ef75df69c534f43cd6c1aa3ef8983065fe5fe79ef9e79f6494e6f258c259"
T_BUY = "0xec36bf571f136799e8dc0b0b8bea4b04d8bd3d43de838aab0d5fc21d4cbfc455"
T_SELL = "0x8113d738abdcb6b38357e9d53a54a7157861a09031b453651f0fe7fe151f59df"
T_INIT = "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438"
T_SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
POOL_MANAGER = "0x8366a39cc670b4001a1121b8f6a443a643e40951"
USDG = "0x5fc5360d0400a0fd4f2af552add042d716f1d168"
POOL_ID = "0x" + "95" * 32
def word_signed(n): return "%064x" % (n & (2 ** 256 - 1))
import base64, struct, hashlib
SPECIAL_CURVES = {}  # filled once the special mints are defined: their curve accounts have a fixed state
def curve_account(addr):
    h = int(hashlib.sha256(addr.encode()).hexdigest()[:8], 16)
    complete = (h % 7 == 0)
    fill = (h % 100) / 100.0
    if addr in SPECIAL_CURVES: complete, fill = SPECIAL_CURVES[addr]
    r_token = 0 if complete else int(793100000000000 * (1 - fill))
    v_token = 1073000000000000 - (793100000000000 - r_token)
    v_sol = int(30e9 * 1073000000000000 / v_token)
    raw = b"\x00" * 8 + struct.pack("<QQQQQ", v_token, v_sol, r_token, v_sol - int(30e9), 1000000000000000) + (b"\x01" if complete else b"\x00") + b"\x07" * 32
    return {"data": [base64.b64encode(raw).decode(), "base64"], "owner": "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P", "lamports": 1, "executable": False}
def topic_addr(a): return "0x" + "0" * 24 + a[2:].lower()
def word(n): return "%064x" % n
def enc_string(s):
    b = s.encode(); return "0x" + word(32) + word(len(b)) + (b.hex() + "0" * 64)[:64 * ((len(b) + 31) // 32)]
LAUNCHES = [{"token": "0x%040x" % (0xa11ce000 + i), "curve": "0x%040x" % (0xc0ffee00 + i), "deployer": "0x%040x" % (0xdeadbeef + i), "block": HEAD_BLOCK - 300 * (i + 1), "name": "Hood Mock %d" % i, "symbol": "HM%d" % i, "raised": int((0.2 + 0.7 * i) * 1e18) if i < 6 else int(4.3e18)} for i in range(int(os.environ.get("HOOD_N", "7")))]
def jup_token(mint, i, created_min_ago, graduated=False):
    return {"bondingCurve": None if graduated else (i * 9) % 100, "graduatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - created_min_ago * 30)) if graduated else None, "graduatedPool": ("GradPool%d" % i) if graduated else None,"id": mint, "name": "Jup Token %d" % i, "symbol": "JT%d" % i, "icon": ("http://localhost:%s/img/jup%d.png" % (PORT, i)) if i % 3 != 1 else ("https://img.example/jup%d.png" % i), "decimals": 6, "dev": "Dev%d" % i, "launchpad": "pump.fun", "holderCount": 20 + i * 3,
            "mcap": 4000 + i * 900, "fdv": 4000 + i * 900, "usdPrice": 0.000004, "liquidity": 2000 + i * 100, "createdAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - created_min_ago * 60)),
            "stats5m": {"priceChange": 3.1, "holderChange": 1, "buyVolume": 120, "sellVolume": 40, "numBuys": 4, "numSells": 1, "numTraders": 4},
            # v1.41: every eighth launch trades like a real mover (an hour of five-figure volume, buyers ahead, holders arriving): the conviction calls come from these
            "stats1h": {"priceChange": 12, "holderChange": 30, "buyVolume": 12000, "sellVolume": 5000, "numBuys": 140, "numSells": 60, "numTraders": 90} if i % 8 == 1 else {"priceChange": 12, "holderChange": 4, "buyVolume": 900, "sellVolume": 400, "numBuys": 30, "numSells": 12, "numTraders": 20},
            "stats6h": {"priceChange": 20, "buyVolume": 3000, "sellVolume": 2000, "numBuys": 90, "numSells": 60}, "stats24h": {"priceChange": 40, "buyVolume": 9000, "sellVolume": 7000, "numBuys": 300, "numSells": 200},
            "audit": dict({"mintAuthorityDisabled": True, "freezeAuthorityDisabled": True, "topHoldersPercentage": 50.4 if i % 13 == 7 else 18.5, "devMigrations": 1, "devMints": 3, "devBalancePercentage": 18.0 if i % 11 == 5 else 2.5}, **({"isSus": True} if i % 17 == 9 else {})),
            "circSupply": 5e8 if i % 13 == 7 else 1e9, "totalSupply": 1e9, "organicScore": 40, "firstPool": {"id": "Pool%d" % i, "createdAt": "x"}, "twitter": (lambda k: ("https://x.com/u%dgone/status/17000%d" % (k, k)) if k % 9 == 4 else ("https://x.com/u%ddev/status/16000%d" % (k, k)) if k % 2 else ("https://x.com/u%ddev" % k))(int(hashlib.sha256(mint.encode()).hexdigest()[:2], 16))}

# ---------- v1.26: a graduated token whose trades live on the bonding curve and in the pool vault, not on the mint ----------
# The mint address is a real 32-byte key, so the browser derives the same bonding-curve PDA that this mock computes here.
_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
def b58enc(b):
    n = int.from_bytes(b, "big"); out = ""
    while n: n, r = divmod(n, 58); out = _B58[r] + out
    for c in b:
        if c == 0: out = "1" + out
        else: break
    return out
def b58dec(s):
    n = 0
    for c in s: n = n * 58 + _B58.index(c)
    out = n.to_bytes((n.bit_length() + 7) // 8, "big")
    pad = len(s) - len(s.lstrip("1"))
    return b"\x00" * pad + out
_P = 2 ** 255 - 19; _D = (-121665 * pow(121666, _P - 2, _P)) % _P; _I = pow(2, (_P - 1) // 4, _P)
def on_curve(b):
    y = int.from_bytes(b, "little"); sign = y >> 255; y &= (1 << 255) - 1
    if y >= _P: return False
    y2 = y * y % _P; u = (y2 - 1) % _P; v = (_D * y2 + 1) % _P
    x2 = u * pow(v, _P - 2, _P) % _P; x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P != 0:
        x = x * _I % _P
        if (x * x - x2) % _P != 0: return False
    if x == 0 and sign == 1: return False
    return True
def find_pda(seeds, program):
    for bump in range(255, -1, -1):
        h = hashlib.sha256(b"".join(seeds) + bytes([bump]) + program + b"ProgramDerivedAddress").digest()
        if not on_curve(h): return b58enc(h)
    return None
PUMP = b58dec("6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P")
GRAD_MINT = b58enc(hashlib.sha256(b"chameleon graduated mock").digest())
GRAD_CURVE = find_pda([b"bonding-curve", b58dec(GRAD_MINT)], PUMP)
GRAD_POOL = "GradPoolMock" + "1" * 32
GRAD_VAULT = "GradVaultMock" + "2" * 31
GRAD_EARLY = ["EarlyOne%s" % ("1" * 36), "EarlyTwo%s" % ("2" * 36), "EarlyThr%s" % ("3" * 36), "EarlyFou%s" % ("4" * 36), "EarlyFiv%s" % ("5" * 36)]
GRAD_LATE = ["LatePone%s" % ("6" * 36), "LatePtwo%s" % ("7" * 36), "LatePthr%s" % ("8" * 36), "LatePfou%s" % ("9" * 36)]
GRAD_HOLD = {GRAD_EARLY[0]: 60000000.0, GRAD_EARLY[1]: 0.0, GRAD_EARLY[2]: 20000000.0, GRAD_EARLY[3]: 45000000.0, GRAD_EARLY[4]: 30000000.0,
             GRAD_LATE[0]: 24000000.0, GRAD_LATE[1]: 21000000.0, GRAD_LATE[2]: 24000000.0, GRAD_LATE[3]: 0.0}
GRAD_BORN = int(time.time()) - 3 * 86400  # launched three days ago: curve buys in its first minutes, pool swaps right now
def grad_when(kind, i):  # blockTime and slot of the i-th signature of a venue (newest first, as the node lists them)
    if kind == "c": t = GRAD_BORN + 60 + (24 - i) * 20
    elif kind == "m": t = GRAD_BORN + 86400 - i * 600
    else: t = int(time.time()) - i * 37
    return t, 447000000 - (int(time.time()) - t) // 2
def grad_sigs(kind, n, before=None):
    if before: return []
    out = []
    for i in range(n):
        t, slot = grad_when(kind, i); out.append({"signature": "sigGRAD%s_%d" % (kind, i), "slot": slot, "blockTime": t, "err": None})
    return out
def grad_tx(sig):
    kind, i = sig[7], int(sig.split("_")[-1]); base = int(time.time()); bt, slot = grad_when(kind, i)
    if kind == "m":  # an associated-token-account creation: references the mint, moves no tokens
        w = "AtaMaker%s" % (str(i % 9) * 36)
        return {"blockTime": bt, "slot": slot, "meta": {"err": None, "fee": 5000, "preBalances": [20000000000, 1], "postBalances": [19997900000, 1], "preTokenBalances": [], "postTokenBalances": [{"accountIndex": 1, "mint": GRAD_MINT, "owner": w, "uiTokenAmount": {"amount": "0", "decimals": 6}}]},
                "transaction": {"message": {"accountKeys": [{"pubkey": w, "signer": True}, {"pubkey": "ata%d" % i}]}}}
    if kind == "c":  # the first buys on the curve: five wallets, cheap
        w = GRAD_EARLY[i % 5]; tok = 12000000 * 10 ** 6; sol = int(0.4 * 10 ** 9) + i * 10 ** 7  # five buys of 12M each per wallet: 60M bought
        pre_tok = (4 - i // 5) * tok; post_tok = pre_tok + tok
        return {"blockTime": bt, "slot": slot, "meta": {"err": None, "fee": 5000, "preBalances": [50 * 10 ** 9, 1, 1], "postBalances": [50 * 10 ** 9 - sol - 5000, 1, 1],
                "preTokenBalances": [{"accountIndex": 1, "mint": GRAD_MINT, "owner": w, "uiTokenAmount": {"amount": str(pre_tok), "decimals": 6}}, {"accountIndex": 2, "mint": GRAD_MINT, "owner": GRAD_CURVE, "uiTokenAmount": {"amount": "793100000000000", "decimals": 6}}],
                "postTokenBalances": [{"accountIndex": 1, "mint": GRAD_MINT, "owner": w, "uiTokenAmount": {"amount": str(post_tok), "decimals": 6}}, {"accountIndex": 2, "mint": GRAD_MINT, "owner": GRAD_CURVE, "uiTokenAmount": {"amount": str(793100000000000 - tok), "decimals": 6}}]},
                "transaction": {"message": {"accountKeys": [{"pubkey": w, "signer": True}, {"pubkey": "tok%d" % i}, {"pubkey": "curvetok"}]}}}
    # kind == "v": the newest pool swaps, four wallets, at today's price (buys and one sell)
    w = GRAD_LATE[i % 4]; buy = (i % 4) != 3; tok = 3000000 * 10 ** 6; sol = 4 * 10 ** 9 + i * 10 ** 7
    pre_tok = 0 if buy else tok; post_tok = tok if buy else 0
    pre_sol = 30 * 10 ** 9; post_sol = pre_sol - sol if buy else pre_sol + sol
    return {"blockTime": bt, "slot": slot, "meta": {"err": None, "fee": 5000, "preBalances": [pre_sol, 1, 1], "postBalances": [post_sol - 5000, 1, 1],
            "preTokenBalances": [{"accountIndex": 1, "mint": GRAD_MINT, "owner": w, "uiTokenAmount": {"amount": str(pre_tok), "decimals": 6}}, {"accountIndex": 2, "mint": GRAD_MINT, "owner": GRAD_POOL, "uiTokenAmount": {"amount": "200000000000000", "decimals": 6}}],
            "postTokenBalances": [{"accountIndex": 1, "mint": GRAD_MINT, "owner": w, "uiTokenAmount": {"amount": str(post_tok), "decimals": 6}}, {"accountIndex": 2, "mint": GRAD_MINT, "owner": GRAD_POOL, "uiTokenAmount": {"amount": str(200000000000000 - (tok if buy else -tok)), "decimals": 6}}]},
            "transaction": {"message": {"accountKeys": [{"pubkey": w, "signer": True}, {"pubkey": "tok%d" % i}, {"pubkey": "vault"}]}}}
# v1.31: what the wallets of the graduated token did on their OTHER tokens. Each wallet has 60 recent signatures; every six of
# them belong to one token (a sell, two plain transfers, a buy, two more transfers), so a sample finds the tokens and the
# token account's own history holds the complete buy and sell. The profile decides whether the wallet is up, down, flat,
# holding unpriced bags, or never trading anything readable.
REC_PROFILE = {GRAD_EARLY[0]: "up", GRAD_EARLY[1]: "down", GRAD_EARLY[2]: "up", GRAD_EARLY[3]: "hold", GRAD_EARLY[4]: "none",
               GRAD_LATE[0]: "up", GRAD_LATE[1]: "down", GRAD_LATE[2]: "flat", GRAD_LATE[3]: "down"}
REC_N = 60
REC_AMOUNTS = {"up": (2.0, 3.0), "down": (3.0, 1.0), "flat": (2.0, 2.02), "hold": (2.0, None), "none": (None, None)}
def rec_prefix(addr): return addr[:8]
def rec_wallet_of(prefix): return next((w for w in REC_PROFILE if w.startswith(prefix)), None)
def rec_mint(prefix, k): return ("RecTok%s%d" % (prefix, k)).ljust(44, "r")
def rec_ata(prefix, k): return ("ata%s_%d" % (prefix, k)).ljust(44, "a")
def rec_when(i): t = int(time.time()) - i * 3600; return t, 447000000 - i
def rec_sigs(addr):
    p = rec_prefix(addr)
    return [dict(signature="sigREC_%s_%d" % (p, i), slot=rec_when(i)[1], blockTime=rec_when(i)[0], err=None) for i in range(REC_N)]
def rec_ata_sigs(ata):
    p, k = ata[3:11], int(ata.rstrip("a").split("_")[-1]); prof = REC_PROFILE[rec_wallet_of(p)]
    idx = [6 * k + 3] if prof == "hold" else [] if prof == "none" else [6 * k, 6 * k + 3]  # the sell (newer) and the buy (older)
    return [dict(signature="sigREC_%s_%d" % (p, i), slot=rec_when(i)[1], blockTime=rec_when(i)[0], err=None) for i in idx]
def rec_tx(sig):
    _, p, i = sig.split("_"); i = int(i); w = rec_wallet_of(p); prof = REC_PROFILE[w]; k = i // 6; kind = {0: "sell", 3: "buy"}.get(i % 6, "other")
    spend, proceeds = REC_AMOUNTS[prof]
    if prof == "none" or kind == "other" or (kind == "sell" and proceeds is None):
        kind = "other"
    bt, slot = rec_when(i); T = 1000000 * 10 ** 6; L = 10 ** 9
    keys = [{"pubkey": w, "signer": True}, {"pubkey": rec_ata(p, k)}, {"pubkey": "RecPool%s" % ("p" * 37)}]
    if kind == "other":  # a plain SOL transfer out: no token moved
        return {"blockTime": bt, "slot": slot, "meta": {"err": None, "fee": 5000, "preBalances": [50 * L, 1, 1], "postBalances": [50 * L - L // 10 - 5000, 1, 1], "preTokenBalances": [], "postTokenBalances": []},
                "transaction": {"message": {"accountKeys": keys}}}
    tb = lambda amt: {"accountIndex": 1, "mint": rec_mint(p, k), "owner": w, "uiTokenAmount": {"amount": str(amt), "decimals": 6, "uiAmount": amt / 10 ** 6}}
    if kind == "buy":
        return {"blockTime": bt, "slot": slot, "meta": {"err": None, "fee": 5000, "preBalances": [50 * L, 1, 1], "postBalances": [50 * L - int(spend * L) - 5000, 1, 1], "preTokenBalances": [tb(0)], "postTokenBalances": [tb(T)]},
                "transaction": {"message": {"accountKeys": keys}}}
    return {"blockTime": bt, "slot": slot, "meta": {"err": None, "fee": 5000, "preBalances": [50 * L, 1, 1], "postBalances": [50 * L + int(proceeds * L) - 5000, 1, 1], "preTokenBalances": [tb(T)], "postTokenBalances": [tb(0)]},
            "transaction": {"message": {"accountKeys": keys}}}
# v1.32: a wallet the bot tracks. A new transaction every 12 s (buy, sell, buy...) of a token the feed knows, so /track has
# something to report within a test's patience; "until" returns only what is newer than the signature given.
TRACK_WALLET = ("TrackW%s" % ("t" * 38))[:44]
TRACK_MINT = "JupTrend00xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump"
def trk_sigs(until=None, limit=12):
    n = int(time.time() // 12); out = []
    for i in range(limit):
        k = n - i
        if until and k <= int(until.split("_")[-1]): break
        out.append({"signature": "sigTRK_%d" % k, "slot": 447000000 + k, "blockTime": k * 12, "err": None})
    return out
def trk_tx(sig):
    k = int(sig.split("_")[-1]); buy = k % 2 == 0; L = 10 ** 9; T = 250000 * 10 ** 6; sol = int(1.5 * L)
    keys = [{"pubkey": TRACK_WALLET, "signer": True}, {"pubkey": "ataTrack%s" % ("k" * 36)}, {"pubkey": "TrkPool%s" % ("p" * 37)}]
    tb = lambda amt: {"accountIndex": 1, "mint": TRACK_MINT, "owner": TRACK_WALLET, "uiTokenAmount": {"amount": str(amt), "decimals": 6, "uiAmount": amt / 10 ** 6}}
    pre_tok, post_tok = (0, T) if buy else (T, 0); post_sol = 40 * L - sol - 5000 if buy else 40 * L + sol - 5000
    return {"blockTime": k * 12, "slot": 447000000 + k, "meta": {"err": None, "fee": 5000, "preBalances": [40 * L, 1, 1], "postBalances": [post_sol, 1, 1], "preTokenBalances": [tb(pre_tok)], "postTokenBalances": [tb(post_tok)]},
            "transaction": {"message": {"accountKeys": keys}}}
# v1.33: two tokens the feed must not call. LATE_DUMP is 50 minutes old, met late, sits at $18.5K with lively numbers, but its
# last trades (served below) were at a $140K cap: the SUPER case. GRAD_DUMP graduated and now trades at $12K, under 30% of the
# cap every pump.fun graduation happens at (410.9 SOL): it dumped, whether anyone watched or not.
LATE_DUMP = "LateDumpxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump"
GRAD_DUMP = "GradDumpxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump"
CONC_TOK = "ConcTokxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump"   # v1.34: 60 holders, 8% of the curve sold, and ten wallets own 79% of what was sold: the TAX case
# v1.47: the one launch the graduation rule calls. Bonded 25 minutes after launch, graduated 25 minutes ago, sits at $120K (well above the
# $41K every pump.fun graduation happens at in this mock), $18.5K through it in the last 5 minutes, buyers ahead, holders arriving, dev
# holding, a social link. Its pool trades (sigGOOD_*) all sit near $120K, so the recent-peak read finds no blow-off either.
GRAD_GOOD = "GradGoodxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump"
# v1.74: a star wallet (the stand-in for Cupsey in the bot's tests). /_star?mint=<mint>&sol=<SOL>&kind=buy|sell&tokens=<n> adds a trade of it;
# the wallet's signatures list the trades newest first ("until" = only what is newer than that signature), each transaction is a swap
# signed by the wallet: SOL out and tokens in for a buy, the reverse for a sell, the token balance carried from trade to trade.
STAR_WALLET = ("StarW%s" % ("s" * 39))[:44]
STAR_WALLET2 = ("StarX%s" % ("x" * 39))[:44]   # v1.76: the same trader's second wallet (/_star?...&w=2)
STAR_WALLETS = (STAR_WALLET, STAR_WALLET2)
STAR_TRADES = []   # [{sig, wallet, mint, kind, sol, tokens, pre, post, at, slot}]
TRADE_WALLETS = set()   # v1.80: the other wallets that traded through /_trade (the smart money wallets of the tests)
PCALLOUTS = {}          # v1.80: pump.fun profile id -> its public calls, newest first
STAR_HELD = {}     # (wallet, mint) -> tokens held after the last trade
STAR_V1 = set()    # v1.90: transactions in a newer format: refused when asked as version 0 ("Transaction version (1) is not supported ...")
STAR_RAWONLY = set()  # v1.90: transactions the node cannot give parsed (encoding jsonParsed refused): only raw (encoding json)
STAR_NOFLAGS = set()  # v1.95: transactions whose parsed keys come without the signer flags (the fee payer, first, signs all the same)
STAR_PARTIAL = {}  # v1.97: sig -> how many reads still come incomplete (no token moved: it reads as no trade), the next ones whole
PLAIN_LOGS = ["Program 11111111111111111111111111111111 invoke [1]", "Program 11111111111111111111111111111111 success", "Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA invoke [1]", "Program log: Instruction: Transfer", "Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA success"]  # v1.97
V1_ERR = {"code": -32015, "message": "Transaction version (1) is not supported by the requesting client. Please try the request again with the following configuration parameter: \"maxSupportedTransactionVersion\": 1"}
def v1_refused(sig, opts):  # v1.93: a third of the engine's transactions (the token trades /smart, the wallets' records, the peak, the live trades
    # read) are in Solana's version-1 format, as on mainnet since 15 Sep 2026: asked for version 0 at most, refused like a real node
    o = opts if isinstance(opts, dict) else {}; COUNTS["eng_v" + str(o.get("maxSupportedTransactionVersion"))] = COUNTS.get("eng_v" + str(o.get("maxSupportedTransactionVersion")), 0) + 1
    if (o.get("maxSupportedTransactionVersion") or 0) >= 1 or int(hashlib.sha256(str(sig).encode()).hexdigest()[:2], 16) % 3: return False
    COUNTS["v0_refused"] = COUNTS.get("v0_refused", 0) + 1; return True
def tx_raw(tx):  # v1.90: a transaction as encoding json gives it: the keys as strings with the header, instructions by program index
    m = tx["transaction"]["message"]; keys = [k["pubkey"] for k in m["accountKeys"]]; n = sum(1 for k in m["accountKeys"] if k.get("signer"))
    ins = [{"programIdIndex": keys.index(i["programId"]) if i.get("programId") in keys else 0, "accounts": [], "data": ""} for i in m.get("instructions", [])]
    return dict(tx, transaction={"signatures": ["x"], "message": {"accountKeys": keys, "header": {"numRequiredSignatures": max(1, n), "numReadonlySignedAccounts": 0, "numReadonlyUnsignedAccounts": 1}, "instructions": ins, "recentBlockhash": "1"}})
RPC429 = [0]       # v1.88: the next n requests to /solrpc are refused with HTTP 429 (/_rpc429?n=30), the way Helius answers over its limit
STAR_SLOW = {"ms": 0}  # v1.93: /_starslow?ms=400: the node takes that long to refuse a version-1 transaction asked as version 0 (reads in flight together)
STAR_HANG = {}     # v1.86: wallet -> seconds the node (/solrpc, not /solrpc2) sits on that wallet's signature list (/_starhang?w=1&s=25)
def star_add(mint, kind, sol, tokens, wallet=STAR_WALLET):
    n = len(STAR_TRADES) + 1; held = STAR_HELD.get((wallet, mint), 0.0)
    if kind == "sell" and held <= 0: held = tokens   # v1.77: a sell of tokens the wallet never bought here: they came by transfer, which the bot never saw
    post = held + tokens if kind == "buy" else max(0.0, held - tokens)
    STAR_TRADES.append({"sig": "sigSTAR_%d" % n, "wallet": wallet, "mint": mint, "kind": kind, "sol": sol, "tokens": tokens, "pre": held, "post": post, "at": int(time.time()), "slot": 448000000 + n})
    STAR_HELD[(wallet, mint)] = post
    return STAR_TRADES[-1]
def star_sigs(wallet, until=None, limit=25, before=None):
    out = []; started = not before
    for t in reversed(STAR_TRADES):
        if t["wallet"] != wallet: continue
        if until and t["sig"] == until: break
        if not started:
            started = t["sig"] == before; continue   # v1.87: "before" = only what is older than that signature (the next page)
        out.append({"signature": t["sig"], "slot": t["slot"], "blockTime": t["at"], "err": {"InstructionError": [2, {"Custom": 6002}]} if t["kind"] == "fail" else None})
        if len(out) >= limit: break
    return out
def star_spam(wallet, n):  # v1.87: his bot's failed attempts: transactions he signed that the chain rejected (nothing changed hands)
    for i in range(n):
        k = len(STAR_TRADES) + 1
        STAR_TRADES.append({"sig": "sigFAIL_%d" % k, "wallet": wallet, "mint": "", "kind": "fail", "sol": 0, "tokens": 0, "pre": 0, "post": 0, "at": int(time.time()), "slot": 448000000 + k})
def star_tx(sig):
    t = next((x for x in STAR_TRADES if x["sig"] == sig), None)
    if not t: return None
    if t["kind"] == "fail":
        return {"blockTime": t["at"], "slot": t["slot"], "meta": {"err": {"InstructionError": [2, {"Custom": 6002}]}, "fee": 5000, "preBalances": [80 * 10 ** 9, 1, 1], "postBalances": [80 * 10 ** 9 - 5000, 1, 1], "preTokenBalances": [], "postTokenBalances": []},
                "transaction": {"message": {"accountKeys": [{"pubkey": t["wallet"], "signer": True}, {"pubkey": "ComputeBudget111111111111111111111111111111"}, {"pubkey": "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"}],
                                            "instructions": [{"programId": "ComputeBudget111111111111111111111111111111"}, {"programId": "ComputeBudget111111111111111111111111111111"}, {"programId": "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"}]}}}
    L = 10 ** 9; sol = int(t["sol"] * L); w = t["wallet"]
    if t["kind"] in ("burn", "junk"):  # v1.91: he throws airdropped tokens away: burns them (junk: sends them to a dead address) and closes five token accounts, their rent back to him; nothing is sold
        R = 2039280; n = 5; keys = [{"pubkey": w, "signer": True}] + [{"pubkey": "ataJunk%d%s" % (i, "j" * 35)} for i in range(n)] + [{"pubkey": "deadJunk%s" % ("d" * 35)}]
        pre_tb = [{"accountIndex": 1 + i, "mint": t["mint"] if i == 0 else "JunkMint%d%s" % (i, "m" * 34), "owner": w, "uiTokenAmount": {"amount": str(int((t["tokens"] if i == 0 else 1000) * 10 ** 6)), "decimals": 6}} for i in range(n)]
        dead = lambda amt: {"accountIndex": n + 1, "mint": t["mint"], "owner": "DeadAddr%s" % ("d" * 36), "uiTokenAmount": {"amount": str(int(amt * 10 ** 6)), "decimals": 6}}
        return {"blockTime": t["at"], "slot": t["slot"], "meta": {"err": None, "fee": 5000, "preBalances": [80 * L] + [R] * n + [R], "postBalances": [80 * L + n * R - 5000] + [0] * n + [R],
                "preTokenBalances": pre_tb + ([dead(0)] if t["kind"] == "junk" else []), "postTokenBalances": [dead(t["tokens"])] if t["kind"] == "junk" else []}, "transaction": {"message": {"accountKeys": keys}}}
    keys = [{"pubkey": w, "signer": True}, {"pubkey": "ataStar%s" % ("k" * 37)}, {"pubkey": "StarPool%s" % ("p" * 36)}]
    if sig in STAR_NOFLAGS: keys = [{"pubkey": k["pubkey"]} for k in keys]  # v1.95
    tb = lambda amt: {"accountIndex": 1, "mint": t["mint"], "owner": w, "uiTokenAmount": {"amount": str(int(amt * 10 ** 6)), "decimals": 6, "uiAmount": amt}}
    pool = lambda amt: {"accountIndex": 2, "mint": t["mint"], "owner": "StarPoolAuth%s" % ("a" * 32), "uiTokenAmount": {"amount": str(int(amt * 10 ** 6)), "decimals": 6, "uiAmount": amt}}  # v1.91: the other side of the trade
    P0 = 500000000.0; pool_post = P0 - t["tokens"] if t["kind"] == "buy" else P0 + t["tokens"]
    post_sol = 80 * L - sol - 5000 if t["kind"] == "buy" else 80 * L + sol - 5000
    return {"blockTime": t["at"], "slot": t["slot"], "meta": {"err": None, "fee": 5000, "preBalances": [80 * L, 1, 1], "postBalances": [post_sol, 1, 1], "preTokenBalances": [tb(t["pre"]), pool(P0)], "postTokenBalances": [tb(t["post"]), pool(pool_post)]},
            "transaction": {"message": {"accountKeys": keys}}}
# v1.75: the WebSocket end of the mock node (RFC 6455 by hand: the handshake, masked frames in, plain text frames out). The bot opens
# ws://<mock>/solrpc and sends logsSubscribe with mentions=[wallet]; every trade a test adds with /_star (unless silent=1) is pushed to
# every subscriber of that wallet as a logsNotification, the way a real node pushes a confirmed transaction.
WS_CLIENTS = []   # [(socket, lock, subs)] subs: sub_id -> wallet
WS_LOCK = threading.Lock()
WS_SUB_SEQ = [1000]
def ws_frame(text):
    data = text.encode(); n = len(data)
    head = bytes([0x81]) + (bytes([n]) if n < 126 else (bytes([126]) + struct.pack(">H", n) if n < 65536 else bytes([127]) + struct.pack(">Q", n)))
    return head + data
def ws_read(rfile):
    h = rfile.read(2)
    if len(h) < 2: return None, b""
    op = h[0] & 0x0F; masked = h[1] & 0x80; n = h[1] & 0x7F
    if n == 126: n = struct.unpack(">H", rfile.read(2))[0]
    elif n == 127: n = struct.unpack(">Q", rfile.read(8))[0]
    mask = rfile.read(4) if masked else b""
    data = rfile.read(n)
    if masked: data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
    return op, data
def ws_push(wallet, sig, slot, err=None, logs=None):
    msg = {"jsonrpc": "2.0", "method": "logsNotification"}
    with WS_LOCK: clients = list(WS_CLIENTS)
    n = 0
    for sock, lock, subs in clients:
        for sub_id, w in list(subs.items()):
            if w != wallet: continue
            m = dict(msg, params={"result": {"context": {"slot": slot}, "value": {"signature": sig, "err": err, "logs": logs or ["Program log: swap"]}}, "subscription": sub_id})
            try:
                with lock: sock.sendall(ws_frame(json.dumps(m)))
                n += 1
            except Exception: pass
    return n
BOOST = {}  # v1.66: mint -> cap multiplier set by a test
SURGE = {}  # v1.73: mint -> {stats5m, stats1h, holderCount, organicScore, ...} a test sets, shown in every Jupiter answer
SPECIAL_CURVES[find_pda([b"bonding-curve", b58dec(LATE_DUMP)], PUMP)] = (False, 0.61)
SPECIAL_CURVES[find_pda([b"bonding-curve", b58dec(GRAD_DUMP)], PUMP)] = (True, 1.0)
SPECIAL_CURVES[find_pda([b"bonding-curve", b58dec(CONC_TOK)], PUMP)] = (False, 0.08)
SPECIAL_CURVES[find_pda([b"bonding-curve", b58dec(GRAD_GOOD)], PUMP)] = (True, 1.0)
def special_jup(m):
    if m == LATE_DUMP:
        t = jup_token(m, 62, 50); t["name"] = "Late Dump"; t["symbol"] = "LDUMP"; t["holderCount"] = 262; t["mcap"] = 18500; t["fdv"] = 18500; t["usdPrice"] = 0.0000185; t["liquidity"] = 4310
        t["stats5m"] = {"priceChange": -14.6, "holderChange": 5, "buyVolume": 1200, "sellVolume": 1100, "numBuys": 14, "numSells": 28, "numTraders": 30}
        t["stats1h"] = {"priceChange": 27.6, "holderChange": 240, "buyVolume": 96000, "sellVolume": 90700, "numBuys": 1681, "numSells": 1555, "numTraders": 900}
        t["stats6h"] = {"priceChange": 438, "buyVolume": 104000, "sellVolume": 99000, "numBuys": 1898, "numSells": 1686}; t["stats24h"] = dict(t["stats6h"]); t["bondingCurve"] = 61
        return t
    if m == GRAD_DUMP:
        t = jup_token(m, 61, 95, graduated=True); t["name"] = "Grad Dump"; t["symbol"] = "GDUMP"; t["holderCount"] = 300; t["mcap"] = 9000; t["fdv"] = 9000; t["usdPrice"] = 0.000009; t["liquidity"] = 6000
        t["stats1h"] = {"priceChange": 15, "holderChange": 40, "buyVolume": 30000, "sellVolume": 28000, "numBuys": 400, "numSells": 380, "numTraders": 300}
        return t
    if m == GRAD_GOOD:
        t = jup_token(m, 65, 50, graduated=True); t["name"] = "Grad Good"; t["symbol"] = "GGOOD"; t["holderCount"] = 320; t["mcap"] = 120000; t["fdv"] = 120000; t["usdPrice"] = 0.00012; t["liquidity"] = 30000
        t["stats5m"] = {"priceChange": 4, "holderChange": 9, "buyVolume": 12000, "sellVolume": 6500, "numBuys": 70, "numSells": 30, "numTraders": 80}
        t["stats1h"] = {"priceChange": 60, "holderChange": 80, "buyVolume": 60000, "sellVolume": 35000, "numBuys": 700, "numSells": 350, "numTraders": 400}
        t["stats6h"] = {"priceChange": 60, "buyVolume": 60000, "sellVolume": 35000, "numBuys": 700, "numSells": 350}; t["stats24h"] = dict(t["stats6h"])
        t["twitter"] = "https://x.com/gradgood"; t["icon"] = "http://localhost:%s/img/gradgood.png" % PORT  # a picture the mock really serves: the bot uploads it with the call
        return t
    if m == CONC_TOK:
        t = jup_token(m, 63, 20); t["name"] = "Concentrated"; t["symbol"] = "CONC"; t["holderCount"] = 60; t["mcap"] = 9000; t["fdv"] = 9000; t["usdPrice"] = 0.000009; t["liquidity"] = 4000; t["bondingCurve"] = 8
        t["circSupply"] = 63400000; t["audit"] = dict(t["audit"], topHoldersPercentage=5.0)   # 5% of the supply = 79% of the 6.3% that circulates
        t["stats1h"] = {"priceChange": 30, "holderChange": 50, "buyVolume": 5000, "sellVolume": 2000, "numBuys": 120, "numSells": 40, "numTraders": 60}
        return t
    return None
# v2.20: the quantum narrative, as Jupiter's search answers a word (lite-api.jup.ag/tokens/v2/search?query=quantum). Six coins on the
# narrative (v2.21: QuantTrade too, "quant" counts as a word of its own), a rug with a quantum name the gate must keep out, and one that
# only looks close (Quantico Pizza) and must not count. Asked by mint (the refresh of a visible token) the same coin comes back with the
# same numbers.
#   (mint prefix, name, symbol, cap, 1h buy and sell volume, 5m buy and sell volume, 1h change, graduated, curve %, kind)
QUANTUM = [("QntmCat", "Quantum Cat", "QCAT", 820000, (42000, 17000), (3200, 1400), 18, True, None, ""),
           ("QubitAx", "Qubit AI", "QUBIT", 210000, (16000, 7000), (900, 500), 9, True, None, ""),
           ("QDayComes", "Q-Day is coming", "QDAY", 52000, (8000, 3500), (600, 200), 42, False, 82, ""),
           ("PostQDoge", "Post Quantum Doge", "PQDOGE", 38000, (5200, 2600), (300, 100), -6, False, 55, ""),
           ("EntgFrog", "Entangled Frogs", "ENTGL", 26000, (3000, 1800), (0, 0), 4, False, 33, ""),
           ("QRugPull", "Quantum Rugpull", "QRUG", 150000, (30000, 26000), (2000, 1900), -12, True, None, "rug"),
           ("QuanticoP", "Quantico Pizza", "QPIZZA", 77000, (9000, 4000), (500, 300), 7, True, None, "near"),
           ("QuantTrd", "QuantTrade", "QUANT", 120000, (11000, 6000), (700, 400), 3, True, None, "")]
QUANTUM_MINTS = [(q[0] + "x" * 44)[:40] + "pump" for q in QUANTUM]
def quantum_jup(k):
    pre, name, sym, cap, v1, v5, chg1, grad, curve, kind = QUANTUM[k]
    t = jup_token(QUANTUM_MINTS[k], 200 + k, 60 * 26 if grad else 50, graduated=grad)
    t.update({"name": name, "symbol": sym, "mcap": cap, "fdv": cap, "usdPrice": cap / 1e9, "icon": "http://localhost:%s/img/q%d.png" % (PORT, k), "holderCount": 420 + 37 * k, "liquidity": 40000 + 3000 * k, "twitter": "https://x.com/%sdev" % sym.lower()})
    if not grad: t["bondingCurve"] = curve
    t["stats5m"] = {"priceChange": 2.0, "holderChange": 1, "buyVolume": v5[0], "sellVolume": v5[1], "numBuys": 12 if v5[0] else 0, "numSells": 6 if v5[1] else 0, "numTraders": 14 if v5[0] else 0}
    t["stats1h"] = {"priceChange": chg1, "holderChange": 12, "buyVolume": v1[0], "sellVolume": v1[1], "numBuys": 210, "numSells": 120, "numTraders": 160}
    t["stats6h"] = {"priceChange": chg1 * 2, "buyVolume": v1[0] * 4, "sellVolume": v1[1] * 4, "numBuys": 800, "numSells": 500}; t["stats24h"] = dict(t["stats6h"])
    t["audit"] = {"mintAuthorityDisabled": True, "freezeAuthorityDisabled": True, "topHoldersPercentage": 16.0, "devMigrations": 2, "devMints": 3, "devBalancePercentage": 0.4}
    if kind == "rug": t["audit"].update({"isSus": True, "topHoldersPercentage": 71.0})
    t["organicScore"] = 70
    return t
QUANTUM_ASKED = []  # the words the site searched for, oldest first (the tests read them at /_quantum)
def quantum_search(word):
    QUANTUM_ASKED.append(word)
    w = re.sub(r"[^a-z0-9]", "", word.lower())
    out = []
    for k, q in enumerate(QUANTUM):
        hay = re.sub(r"[^a-z0-9]", "", (q[1] + " " + q[2]).lower())
        if w and (w in hay or (len(w) >= 5 and w[:5] in hay)): out.append(quantum_jup(k))  # loose, the way a search box is: "quantum" finds "Quantico" too
    return out

def grad_jup():
    now = time.time()
    return {"id": GRAD_MINT, "name": "Graduated Mock", "symbol": "GRADM", "icon": "https://img.example/grad.png", "decimals": 6, "dev": "DevGrad", "launchpad": "pumpswap", "holderCount": 6144,
            "mcap": 1370000, "fdv": 1370000, "usdPrice": 0.00137, "liquidity": 180000, "createdAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 3 * 86400)),
            "graduatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 3 * 86400 + 1200)), "graduatedPool": GRAD_POOL, "bondingCurve": None,
            "stats5m": {"priceChange": 1, "holderChange": 3, "buyVolume": 5000, "sellVolume": 3000, "numBuys": 40, "numSells": 25, "numTraders": 50}, "stats1h": {"priceChange": 4, "holderChange": 60, "buyVolume": 90000, "sellVolume": 70000, "numBuys": 700, "numSells": 500, "numTraders": 600},
            "stats6h": {"priceChange": 12, "buyVolume": 400000, "sellVolume": 350000, "numBuys": 3000, "numSells": 2500}, "stats24h": {"priceChange": 40, "buyVolume": 1500000, "sellVolume": 1300000, "numBuys": 12000, "numSells": 10000},
            "audit": {"mintAuthorityDisabled": True, "freezeAuthorityDisabled": True, "topHoldersPercentage": 16.0, "devMigrations": 1, "devMints": 2, "devBalancePercentage": 0.5},
            "circSupply": 1e9, "totalSupply": 1e9, "organicScore": 80, "firstPool": {"id": GRAD_POOL, "createdAt": "x"}, "twitter": "https://x.com/gradmock"}

# v1.94: the site keeps no accounts. Any request to the old account API (/account/...) is counted and refused, and /_account
# tells the tests how many came: none, or something asked for an account server
ACCT_HITS = {"puts": 0, "users": {}}
def account_gone(handler, path):
    if path == "/_account": handler.send_json(ACCT_HITS); return True
    if path.startswith("/account/"): ACCT_HITS["puts"] += 1; handler.send_json({"error": "the site keeps no accounts"}, 404); return True
    return False

# v1.43: the site's static files the Trading bot tab looks for: /_nft?dl=1 publishes a small kit zip under /downloads/ (the switch
# keeps the name the tests call it by)
NFT_STATE = {"down": False, "dl": False}
def nft_routes(handler, method, path, q):
    if path == "/_nft":
        if "down" in q: NFT_STATE["down"] = q["down"][0] == "1"
        if "dl" in q: NFT_STATE["dl"] = q["dl"][0] == "1"
        handler.send_json(NFT_STATE); return True
    if path.startswith("/downloads/"):
        name = path.rsplit("/", 1)[-1]
        if not NFT_STATE["dl"] or not re.match(r"^[\w.-]+\.zip$", name): handler.send_json({"error": "no such file"}, 404); return True
        data = b"PK\x05\x06" + b"\x00" * 18  # an empty zip: enough for a size and a content type
        handler.send_response(200); handler.send_header("Content-Type", "application/zip"); handler.send_header("Content-Disposition", 'attachment; filename="%s"' % name); handler.send_header("Content-Length", str(len(data))); handler.send_header("Access-Control-Allow-Origin", "*"); handler.end_headers()
        if method != "HEAD": handler.wfile.write(data)
        return True
    return False

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def gmgn(self, method, body=None):
        u = urlparse(self.path)
        if not u.path.startswith("/gmgn/") and not u.path.startswith("/proxy/"): return False
        if self.headers.get("X-APIKEY"): gmgn_mock.STATE["keyed_paths"][u.path.split("/")[1]] = gmgn_mock.STATE["keyed_paths"].get(u.path.split("/")[1], 0) + 1
        st, payload, extra = gmgn_mock.handle(method, u.path, u.query, self.headers, body)
        data = json.dumps(payload).encode()
        self.send_response(st); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*")
        for k, v in extra.items(): self.send_header(k, v)
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        return True
    def do_OPTIONS(self):
        u = urlparse(self.path)
        if account_gone(self, u.path): return
        self.send_response(204); self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Access-Control-Allow-Headers", "*"); self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, OPTIONS"); self.end_headers()
    def do_HEAD(self):
        u = urlparse(self.path)
        if nft_routes(self, "HEAD", u.path, parse_qs(u.query)): return
        self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers()
    def do_PUT(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length", "0")); body = json.loads(self.rfile.read(n) or b"{}")
        if account_gone(self, u.path): return
        self.send_json({"error": "not mocked"}, 404)
    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length", "0")); body = json.loads(self.rfile.read(n) or b"{}")
        if nft_routes(self, "POST", u.path, parse_qs(u.query)): return
        if account_gone(self, u.path): return
        if self.gmgn("POST", body): return
        if self.headers.get("X-APIKEY"): gmgn_mock.STATE["keyed_paths"][u.path] = gmgn_mock.STATE["keyed_paths"].get(u.path, 0) + 1
        if u.path == "/solrpc" and RPC429[0] > 0:  # v1.88: over the limit
            RPC429[0] -= 1; COUNTS["r429"] = COUNTS.get("r429", 0) + 1
            data = b'{"jsonrpc":"2.0","error":{"code":429,"message":"Too many requests"}}'
            self.send_response(429); self.send_header("Content-Type", "application/json"); self.send_header("Retry-After", "1"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
        if u.path in ("/solrpc", "/solrpc2"):  # v1.86: /solrpc2 = a second node with the same chain (the bot's backup node in the tests)
            m, p = body.get("method"), body.get("params", [])
            if u.path == "/solrpc2": COUNTS["solrpc2"] = COUNTS.get("solrpc2", 0) + 1
            elif m == "getSignaturesForAddress" and p and STAR_HANG.get(p[0]): time.sleep(STAR_HANG[p[0]])  # v1.86: a node that does not answer
            if m == "getMultipleAccounts": return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": {"context": {"slot": 1}, "value": [curve_account(a) for a in p[0]]}})
            if m == "getSignaturesForAddress" and p[0] in (GRAD_MINT, GRAD_CURVE, GRAD_VAULT, GRAD_POOL):
                kind = {GRAD_MINT: "m", GRAD_CURVE: "c", GRAD_VAULT: "v", GRAD_POOL: "v"}[p[0]]; COUNTS["grad_" + kind] = COUNTS.get("grad_" + kind, 0) + 1
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": grad_sigs(kind, {"m": 40, "c": 25, "v": 30}[kind], (p[1] or {}).get("before"))})
            if m == "getTransaction" and str(p[0]).startswith("sigGRAD"):
                if v1_refused(p[0], p[1] if len(p) > 1 else None): return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "error": V1_ERR})
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": grad_tx(p[0])})
            if m == "getTokenAccountsByOwner":
                owner, mint = p[0], (p[1] or {}).get("mint")
                if mint == GRAD_MINT and owner == GRAD_POOL:
                    return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": {"context": {"slot": 1}, "value": [{"pubkey": GRAD_VAULT, "account": {"data": {"parsed": {"info": {"owner": GRAD_POOL, "tokenAmount": {"amount": "200000000000000", "decimals": 6, "uiAmount": 200000000.0}}}}}}]}})
                if mint == GRAD_MINT and owner in GRAD_HOLD:
                    ui = GRAD_HOLD[owner]; return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": {"context": {"slot": 1}, "value": ([{"pubkey": "ata_" + owner[:6], "account": {"data": {"parsed": {"info": {"owner": owner, "tokenAmount": {"amount": str(int(ui * 10 ** 6)), "decimals": 6, "uiAmount": ui}}}}}}] if ui > 0 else [])}})
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": {"context": {"slot": 1}, "value": []}})
            if m == "getAccountInfo":  # what kind of address: wallets are system-owned, mints belong to the token program
                a = str(p[0]); wallet = not (a.endswith("pump") or a == GRAD_MINT or a.startswith(("RecTok", "JupRecent", "JupTrend", "JupTraded", "TopMeme", "Mock")))
                v = {"owner": "11111111111111111111111111111111", "lamports": 1, "executable": False, "data": ["", "base64"]} if wallet else {"owner": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", "lamports": 1, "executable": False, "data": {"parsed": {"type": "mint", "info": {"decimals": 6}}, "program": "spl-token"}}
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": {"context": {"slot": 1}, "value": v}})
            if m == "getSignaturesForAddress" and p[0] == TRACK_WALLET:
                COUNTS["trk_polls"] = COUNTS.get("trk_polls", 0) + 1
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": trk_sigs((p[1] or {}).get("until"), (p[1] or {}).get("limit", 12))})
            if m == "getTransaction" and str(p[0]).startswith("sigTRK_"):
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": trk_tx(p[0])})
            if m == "getSignaturesForAddress" and (p[0] in STAR_WALLETS or p[0] in TRADE_WALLETS):  # v1.74: the star wallet's trades, as the test added them; v1.76: two wallets; v1.80: any wallet that traded through /_trade
                COUNTS["star_polls"] = COUNTS.get("star_polls", 0) + 1
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": star_sigs(p[0], (p[1] or {}).get("until"), (p[1] or {}).get("limit", 25), (p[1] or {}).get("before"))})
            if m == "getTransaction" and str(p[0]).startswith(("sigSTAR_", "sigFAIL_")):  # v1.87: the failed ones too
                o = (p[1] if len(p) > 1 and isinstance(p[1], dict) else {}); COUNTS["tx_" + str(o.get("encoding")) + "_v" + str(o.get("maxSupportedTransactionVersion"))] = COUNTS.get("tx_" + str(o.get("encoding")) + "_v" + str(o.get("maxSupportedTransactionVersion")), 0) + 1
                if p[0] in STAR_V1 and (o.get("maxSupportedTransactionVersion") or 0) < 1:  # v1.90: the newer format, asked as version 0
                    COUNTS["star_v0_refused"] = COUNTS.get("star_v0_refused", 0) + 1
                    if STAR_SLOW["ms"]: time.sleep(STAR_SLOW["ms"] / 1000.0)
                    return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "error": {"code": -32015, "message": "Transaction version (1) is not supported by the requesting client. Please try the request again with the following configuration parameter: \"maxSupportedTransactionVersion\": 1"}})
                if p[0] in STAR_RAWONLY and o.get("encoding") == "jsonParsed":
                    return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "error": {"code": -32602, "message": "Encoding jsonParsed is not supported for this transaction"}})
                tx = star_tx(p[0])
                if tx and STAR_PARTIAL.get(p[0], 0) > 0:  # v1.97: an incomplete first answer: the balances as before the trade
                    STAR_PARTIAL[p[0]] -= 1; COUNTS["star_partial"] = COUNTS.get("star_partial", 0) + 1
                    meta = dict(tx["meta"]); meta["postTokenBalances"] = json.loads(json.dumps(meta.get("preTokenBalances") or [])); meta["postBalances"] = [meta["preBalances"][0] - 5000] + list(meta["preBalances"][1:]); tx = dict(tx, meta=meta)
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": tx_raw(tx) if tx and o.get("encoding") == "json" else tx})
            if m == "getSignaturesForAddress" and p[0] in REC_PROFILE:   # a wallet of the graduated token: its own recent history
                COUNTS["rec_wallets"] = COUNTS.get("rec_wallets", 0) + 1
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": rec_sigs(p[0])[:(p[1] or {}).get("limit", 1000)]})
            if m == "getSignaturesForAddress" and str(p[0]).startswith("ata") and rec_wallet_of(str(p[0])[3:11]):
                COUNTS["rec_positions"] = COUNTS.get("rec_positions", 0) + 1
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": rec_ata_sigs(p[0])})
            if m == "getTransaction" and str(p[0]).startswith("sigREC_"):
                if v1_refused(p[0], p[1] if len(p) > 1 else None): return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "error": V1_ERR})
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": rec_tx(p[0])})
            if m == "getSignaturesForAddress" and p[0] in (GRAD_GOOD, "GradPool65"):  # the mint and its pool (jup_token 65 names the pool GradPool65): the swaps live at the pool after graduation
                lim = (p[1] or {}).get("limit", 1000); base = int(time.time())
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": [{"signature": "sigGOOD_%d" % i, "slot": 447200000 - i, "blockTime": base - 30 - i * 20, "err": None} for i in range(min(60, lim))]})
            if m == "getTransaction" and str(p[0]).startswith("sigGOOD_"):
                if v1_refused(p[0], p[1] if len(p) > 1 else None): return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "error": V1_ERR})
                i = int(p[0].split("_")[-1]); w = "GoodBuyer%s" % (str(i % 7) * 35); L = 10 ** 9; buy = i % 3 != 0
                price = 1.15e-6 * (1 + 0.06 * ((i * 7) % 5) / 4.0)   # SOL per token: 1150-1219 SOL for the supply, $116K-$122K at $100.5
                tok = 400000 * 10 ** 6; sol = int(price * 400000 * L)
                pre_tok, post_tok = (0, tok) if buy else (tok, 0); pre_sol = 40 * L; post_sol = pre_sol - sol - 5000 if buy else pre_sol + sol - 5000
                tb = lambda amt: {"accountIndex": 1, "mint": GRAD_GOOD, "owner": w, "uiTokenAmount": {"amount": str(amt), "decimals": 6, "uiAmount": amt / 10 ** 6}}
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": {"blockTime": int(time.time()) - 30 - i * 20, "slot": 447200000 - i, "meta": {"err": None, "fee": 5000, "preBalances": [pre_sol, 1, 1], "postBalances": [post_sol, 1, 1], "preTokenBalances": [tb(pre_tok)], "postTokenBalances": [tb(post_tok)]},
                    "transaction": {"message": {"accountKeys": [{"pubkey": w, "signer": True}, {"pubkey": "goodAta%d" % i}, {"pubkey": "GoodPool%s" % ("g" * 36)}]}}}})
            if m == "getSignaturesForAddress" and p[0] in (LATE_DUMP, GRAD_DUMP):
                COUNTS["dump_reads"] = COUNTS.get("dump_reads", 0) + 1; lim = (p[1] or {}).get("limit", 1000); base = int(time.time())
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": [{"signature": "sigDUMP_%d" % i, "slot": 447100000 - i, "blockTime": base - 120 - i * 40, "err": None} for i in range(min(60, lim))]})
            if m == "getTransaction" and str(p[0]).startswith("sigDUMP_"):
                if v1_refused(p[0], p[1] if len(p) > 1 else None): return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "error": V1_ERR})
                i = int(p[0].split("_")[-1]); w = "DumpBuyer%s" % (str(i % 7) * 35); L = 10 ** 9; buy = i % 2 == 0
                # the last 60 trades: the newest twenty at a cap sliding from $18K, the forty before them at $140K (price 0.0014 SOL per token)
                price = 1.84e-7 * (1 + i * 0.01) if i < 20 else 1.4e-6   # SOL per token: 184 SOL for the supply ($18.5K) lately, 1400 SOL ($140K) before
                tok = 1000000 * 10 ** 6; sol = int(price * 1000000 * L)
                pre_tok, post_tok = (0, tok) if buy else (tok, 0); pre_sol = 40 * L; post_sol = pre_sol - sol - 5000 if buy else pre_sol + sol - 5000
                tb = lambda amt: {"accountIndex": 1, "mint": LATE_DUMP, "owner": w, "uiTokenAmount": {"amount": str(amt), "decimals": 6, "uiAmount": amt / 10 ** 6}}
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": {"blockTime": int(time.time()) - 120 - i * 40, "slot": 447100000 - i, "meta": {"err": None, "fee": 5000, "preBalances": [pre_sol, 1, 1], "postBalances": [post_sol, 1, 1], "preTokenBalances": [tb(pre_tok)], "postTokenBalances": [tb(post_tok)]},
                    "transaction": {"message": {"accountKeys": [{"pubkey": w, "signer": True}, {"pubkey": "dumpAta%d" % i}, {"pubkey": "DumpCurve%s" % ("c" * 35)}]}}}})
            if m == "getSignaturesForAddress":
                addr = p[0]; lim = (p[1] or {}).get("limit", 1000); COUNTS.setdefault("sigaddr", {})[addr[:6]] = addr
                n = 40 if addr.endswith("pump") else (12 + int(hashlib.sha256(addr.encode()).hexdigest()[:2], 16) % 900)
                base = int(time.time())
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": [{"signature": "sig%s_%d" % (addr[:6], i), "slot": 447000000 + (n - i), "blockTime": base - i * 37, "err": None} for i in range(min(n, lim))]})
            if m == "getTransaction":
                gv = "gtx_v" + str((p[1] if len(p) > 1 and isinstance(p[1], dict) else {}).get("maxSupportedTransactionVersion")); COUNTS[gv] = COUNTS.get(gv, 0) + 1  # v1.93: the versions asked for
                if str(COUNTS.get("sigaddr", {}).get(str(p[0])[3:9], "")).endswith("pump") and v1_refused(p[0], p[1] if len(p) > 1 else None): return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "error": V1_ERR})  # a token's history (the engine), not a tracked wallet's (the bot's own reads)
                sig = p[0]; i = int(sig.split("_")[-1]); mint = COUNTS.get("sigaddr", {}).get(sig[3:9], "JupTrend00xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump")
                wallets = ["WalletA%s" % ("1" * 36), "WalletB%s" % ("2" * 36), "WalletC%s" % ("3" * 36), "WalletD%s" % ("4" * 36), "WalletE%s" % ("5" * 36),
                           ("DropW%s" % ("6" * 39))[:44], ("MicroW%s" % ("7" * 38))[:44]]
                w = wallets[i % 7]; buy = (i % 3) != 0; tok = 900000000000 - i * 10000000000; sol = 500000000 + i * 12345678
                if w.startswith("DropW"): buy = False          # never bought: the tokens arrived by transfer, then were sold
                if w.startswith("MicroW"): buy = True; sol = 200000   # a $0.03 punt
                pre_tok = 5000000000000 if not buy else 3000000000000; post_tok = pre_tok - tok if not buy else pre_tok + tok
                pre_sol = 20000000000; post_sol = pre_sol - sol if buy else pre_sol + sol
                tx = {"blockTime": int(time.time()) - i * 37, "slot": 447000000 + (40 - i), "meta": {"err": None, "fee": 5000, "preBalances": [pre_sol, 1, 1], "postBalances": [post_sol - 5000, 1, 1],
                      "preTokenBalances": [{"accountIndex": 1, "mint": mint, "owner": w, "uiTokenAmount": {"amount": str(pre_tok), "decimals": 6}}, {"accountIndex": 2, "mint": mint, "owner": "CurveOwner%s" % ("9" * 34), "uiTokenAmount": {"amount": "700000000000000", "decimals": 6}}],
                      "postTokenBalances": [{"accountIndex": 1, "mint": mint, "owner": w, "uiTokenAmount": {"amount": str(post_tok), "decimals": 6}}, {"accountIndex": 2, "mint": mint, "owner": "CurveOwner%s" % ("9" * 34), "uiTokenAmount": {"amount": "690000000000000", "decimals": 6}}]},
                      "transaction": {"message": {"accountKeys": [{"pubkey": w, "signer": True}, {"pubkey": "tokacc1"}, {"pubkey": "tokacc2"}]}}}
                return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": tx})
            if m == "getBalance": return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "result": {"context": {"slot": 1}, "value": 123456789000}})
            return self.send_json({"jsonrpc": "2.0", "id": body.get("id"), "error": {"code": -32601, "message": "not mocked"}})
        if u.path not in ("/rpc", "/rpc2"): return self.send_json({"error": "not mocked"}, 404)
        single = not isinstance(body, list); reqs = [body] if single else body
        import os
        if u.path == "/rpc" and os.environ.get("RPC_DOWN"): return self.send_json({"error": "node down"}, 503)
        if u.path == "/rpc2" and os.environ.get("RPC2_DOWN"): return self.send_json({"error": "node 2 down"}, 503)
        if u.path == "/rpc2": COUNTS["rpc2"] = COUNTS.get("rpc2", 0) + 1
        if len(reqs) > int(os.environ.get("BATCH_LIMIT", "50")): return self.send_json({"error": "batch too large (the public node drops batches over ~50)"}, 400)
        def handle(r):
            m, p = r.get("method"), r.get("params", [])
            if m == "eth_blockNumber": return hex(HEAD_BLOCK)
            if m == "eth_getLogs":
                f = p[0]; topics = f.get("topics", []); t0 = topics[0] if topics else None
                fb, tb = int(f.get("fromBlock", "0x0"), 16), (HEAD_BLOCK if f.get("toBlock") == "latest" else int(f["toBlock"], 16))
                if t0 == T_SWAP:
                    out = []
                    for k in range(6):
                        buy = k % 3 != 2; tick = 379790 + k * 40
                        out.append({"address": POOL_MANAGER, "topics": [T_SWAP, POOL_ID, topic_addr("0x%040x" % 0x1234)], "data": "0x" + word_signed(-2921542 if buy else 2921542) + word_signed(91000000000000000000000 if buy else -91000000000000000000000) + word(0xa847e4232875bbed53722f297664eb4) + word(0x11d4f44c605590ad) + word(tick) + word(0), "blockNumber": hex(HEAD_BLOCK - 20 + k), "transactionHash": "0x%064x" % (0x8800 + k)})
                    return out if fb <= HEAD_BLOCK - 20 <= tb else []
                if t0 == T_LAUNCH and len(topics) > 1 and topics[1]:
                    return [{"address": "0x7ed598bcef8bd9edd8c97a195c6d13f40801ec7e", "topics": [T_LAUNCH, topic_addr(L["token"]), topic_addr(L["curve"]), topic_addr(L["deployer"])],
                             "data": "0x" + word(0) + word(0) + word(int(4.2e18)), "blockNumber": hex(L["block"]), "transactionHash": "0x%064x" % (0x5555 + i)} for i, L in enumerate(LAUNCHES) if topic_addr(L["token"]) == topics[1]]
                if t0 == T_LAUNCH:
                    return [{"address": "0x7ed598bcef8bd9edd8c97a195c6d13f40801ec7e", "topics": [T_LAUNCH, topic_addr(L["token"]), topic_addr(L["curve"]), topic_addr(L["deployer"])],
                             "data": "0x" + word(0) + word(0) + word(int(4.2e18)), "blockNumber": hex(L["block"]), "transactionHash": "0x%064x" % (0x5555 + i)} for i, L in enumerate(LAUNCHES) if fb <= L["block"] <= tb]
                if isinstance(t0, list) and T_GRAD in t0:
                    L = LAUNCHES[6]; return [{"address": "0x7ed598bcef8bd9edd8c97a195c6d13f40801ec7e", "topics": [T_GRAD, topic_addr(L["token"])], "data": "0x" + word(1) + word(2) + word(3), "blockNumber": hex(L["block"] + 50), "transactionHash": "0x%064x" % 0x7777}] if fb <= L["block"] + 50 <= tb else []
                if isinstance(t0, list) and T_BUY in t0:
                    out = []
                    # like a live Pons curve: the dev buys 3% in the launch block, 14 wallets buy 1-2% each later, one of them sells half
                    want = f.get("address"); want = set(a.lower() for a in (want if isinstance(want, list) else [want])) if want else None
                    for i, L in enumerate(LAUNCHES[:4]):
                        if want is not None and L["curve"].lower() not in want: continue
                        ev = [(L["block"], L["deployer"], True, int(3e25))]
                        for j in range(14): ev.append((L["block"] + 50 + j * 5, "0x%040x" % (0xb0b000 + i * 100 + j), True, int((1 + (j % 3) * 0.5) * 1e25)))
                        ev.append((L["block"] + 130, "0x%040x" % (0xb0b000 + i * 100), False, int(0.5e25)))
                        for k, (blk, who, buy, amt) in enumerate(ev):
                            if not (fb <= blk <= tb): continue
                            data = "0x" + (word(int(0.05e18)) + word(amt) if buy else word(amt) + word(int(0.05e18))) + word(1) + word(0)
                            out.append({"address": L["curve"], "topics": [T_BUY if buy else T_SELL, topic_addr(who), topic_addr(who)], "data": data, "blockNumber": hex(blk), "logIndex": hex(k), "transactionHash": "0x%064x" % (0x9000 + i * 100 + k)})
                    return out
                return []
            if m == "eth_getBlockByNumber":
                bn = HEAD_BLOCK if p[0] == "latest" else int(p[0], 16)
                return {"number": hex(bn), "timestamp": hex(int(time.time()) - (HEAD_BLOCK - bn) // 10)}
            if m == "eth_getCode":
                a = p[0].lower(); k = int(a, 16) - 0x70b0
                if k == 9: return "0x6080604052" + "360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc" + "f4" * 4  # an upgradeable proxy
                code = "6080604052" + "63a9059cbb" + "6342966c68" + ("6340c10f19" if k in (7, 8) else "")  # HTM7, HTM8 expose mint(address,uint256)
                return "0x" + code + "00" * 40
            if m == "eth_call":
                to, data = p[0]["to"].lower(), p[0]["data"]
                if data.startswith("0x8da5cb5b"): return "0x" + word(0) if int(to, 16) - 0x70b0 == 8 else "0x" + "0" * 24 + "ab" * 20  # HTM8 renounced ownership
                for i, L in enumerate(LAUNCHES):
                    if to == L["token"].lower():
                        if data.startswith("0x06fdde03"): return enc_string(L["name"])
                        if data.startswith("0x95d89b41"): return enc_string(L["symbol"])
                return "0x" + word(0)
            if m == "eth_getBalance":
                for L in LAUNCHES:
                    if p[0].lower() == L["curve"].lower(): return hex(L["raised"])
                return "0x0"
            if m == "eth_getTransactionReceipt":
                if int(p[0], 16) == 0x7777:
                    L = LAUNCHES[6]
                    return {"transactionHash": p[0], "logs": [{"address": POOL_MANAGER, "topics": [T_INIT, POOL_ID, topic_addr(USDG), topic_addr(L["token"])], "data": "0x" + word(0) + word(200) + word(0xe5e702641ea86f4ae6cc3cdaed2b886f976be044) + word(0x97786c64012c5d2dd39477afe1c3a72) + word(377685)}]}
                return None
            if m == "eth_getTransactionByHash":
                if 0x8800 <= int(p[0], 16) < 0x8810: return {"hash": p[0], "from": "0x%040x" % (0xb0b0 + (int(p[0], 16) % 3)), "input": "0x"}
                # curve trades: the sender is a different address than the one in the log topics, so the analyzer must use this one
                if 0x9000 <= int(p[0], 16) < 0x9400: return {"hash": p[0], "from": "0x%040x" % (0xeeee0000 + (int(p[0], 16) - 0x9000)), "input": "0x"}
                idx = int(p[0], 16) - 0x5555
                if 0 <= idx < len(LAUNCHES):
                    L = LAUNCHES[idx]; txt = ("\x00" * 40 + L["name"] + "\x00" * 8 + L["symbol"] + "\x00" * 8 + "ipfs://bafkreiggmockcidabcdefghijklmnopqrstuvwxyz234567%dabcdefghijklmnopqrstuvwxyz" % idx + "\x00" * 8 + "https://x.com/hm%d" % idx + "\x00" * 16).encode()
                    return {"hash": p[0], "input": "0x" + txt.hex()}
                return None
            return None
        out = [{"jsonrpc": "2.0", "id": r.get("id"), "result": handle(r)} for r in reqs]
        self.send_json(out[0] if single else out)
    def send_json(self, obj, code=200):
        if BOOST and self.path.startswith("/jup/") and isinstance(obj, list):  # v1.66: a test moved a coin's cap (/_boost): every Jupiter answer shows it
            for t in obj:
                if isinstance(t, dict) and t.get("id") in BOOST:
                    x = BOOST[t["id"]]
                    for k in ("mcap", "fdv", "usdPrice"):
                        if isinstance(t.get(k), (int, float)): t[k] = t[k] * x
        if SURGE and self.path.startswith("/jup/") and isinstance(obj, list):  # v1.73: a test made a coin surge (/_surge): every Jupiter answer shows the burst
            for t in obj:
                if isinstance(t, dict) and t.get("id") in SURGE: t.update(SURGE[t["id"]])
        data = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def ws_serve(self):  # v1.75: one client per thread (ThreadingHTTPServer): the handshake, then frames until the client closes
        key = self.headers.get("Sec-WebSocket-Key") or ""
        accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        self.send_response(101); self.send_header("Upgrade", "websocket"); self.send_header("Connection", "Upgrade"); self.send_header("Sec-WebSocket-Accept", accept); self.end_headers()
        self.close_connection = True
        sock, lock, subs = self.connection, threading.Lock(), {}
        with WS_LOCK: WS_CLIENTS.append((sock, lock, subs))
        COUNTS["ws_clients"] = COUNTS.get("ws_clients", 0) + 1
        try:
            while True:
                op, data = ws_read(self.rfile)
                if op is None: break
                if op == 8:
                    try:
                        with lock: sock.sendall(bytes([0x88, 0]))
                    except Exception: pass
                    break
                if op == 9:
                    with lock: sock.sendall(bytes([0x8A, len(data)]) + data)
                    continue
                if op != 1: continue
                try: m = json.loads(data.decode())
                except Exception: continue
                if m.get("method") == "logsSubscribe":
                    WS_SUB_SEQ[0] += 1; sid = WS_SUB_SEQ[0]; subs[sid] = ((m.get("params") or [{}])[0].get("mentions") or [""])[0]
                    COUNTS["ws_subs"] = COUNTS.get("ws_subs", 0) + 1
                    wl = COUNTS.setdefault("ws_wallets", [])
                    if subs[sid] not in wl: wl.append(subs[sid])  # v1.80: which wallets the bot watches live (the star wallets, the smart ones)
                    with lock: sock.sendall(ws_frame(json.dumps({"jsonrpc": "2.0", "result": sid, "id": m.get("id")})))
                elif m.get("method") == "logsUnsubscribe":
                    subs.pop((m.get("params") or [None])[0], None)
                    with lock: sock.sendall(ws_frame(json.dumps({"jsonrpc": "2.0", "result": True, "id": m.get("id")})))
                else:
                    with lock: sock.sendall(ws_frame(json.dumps({"jsonrpc": "2.0", "error": {"code": -32601, "message": "Method not found"}, "id": m.get("id")})))
        except Exception: pass
        finally:
            with WS_LOCK:
                WS_CLIENTS[:] = [c for c in WS_CLIENTS if c[0] is not sock]
    def do_GET(self):
        if (self.headers.get("Upgrade") or "").lower() == "websocket": return self.ws_serve()  # v1.75: the node's WebSocket
        if account_gone(self, urlparse(self.path).path): return
        u = urlparse(self.path); p = u.path; q = parse_qs(u.query)
        if p == "/_boost":  # v1.66: multiply a coin's cap in every Jupiter answer from now on (a follow / milestone test): /_boost?mint=...&x=2.3
            BOOST[q["mint"][0]] = float(q.get("x", ["1"])[0]); return self.send_json({"boost": BOOST})
        if p == "/_surge":  # v1.73: /_surge?mint=..&vol5m=&vol1h=&traders=&buys=&sells=&holders=&chg5m=&organic= (off=1 clears): the coin bursts in every Jupiter answer
            m = q["mint"][0]
            if q.get("off"): SURGE.pop(m, None); return self.send_json({"surge": list(SURGE.keys())})
            f = lambda k, d: float(q.get(k, [d])[0])
            v5, v1, tr, b, sl = f("vol5m", 113000), f("vol1h", 688000), int(f("traders", 600)), int(f("buys", 1101)), int(f("sells", 877))
            try: SPECIAL_CURVES[find_pda([b"bonding-curve", b58dec(m)], PUMP)] = (True, 1.0)  # graduated on-chain too: the cap comes from Jupiter, not the curve
            except Exception: pass
            SURGE[m] = {"bondingCurve": None, "graduatedPool": "SurgePool" + m[:6], "graduatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 20 * 60)), "mcap": f("mcap", 103000), "fdv": f("mcap", 103000), "liquidity": f("liq", 13344), "usdPrice": 0.000105,
                        "stats5m": {"priceChange": f("chg5m", 8.8), "holderChange": f("hold5m", 6.5), "buyVolume": v5 * 0.51, "sellVolume": v5 * 0.49, "numBuys": b, "numSells": sl, "numTraders": tr, "numNetBuyers": int(f("net", tr * 0.4)),
                                    "numOrganicBuyers": int(f("orgbuyers", 0)), "buyOrganicVolume": f("orgvol", 0) * 0.55, "sellOrganicVolume": f("orgvol", 0) * 0.45},  # v1.79: the real buyers and their volume (default: none, a bot burst)
                        "stats1h": {"priceChange": f("chg1h", 1776), "holderChange": 1259, "buyVolume": v1 * 0.51, "sellVolume": v1 * 0.49, "numBuys": b * 6, "numSells": sl * 6, "numTraders": tr * 3, "numNetBuyers": tr},
                        "holderCount": int(f("holders", 938)), "organicScore": f("organic", 0), "audit": {"mintAuthorityDisabled": True, "freezeAuthorityDisabled": True, "topHoldersPercentage": 23.2, "devMigrations": int(f("devmig", 23)), "devMints": int(f("devmints", 947)), "devBalancePercentage": 0.5}}
            if q.get("symbol"): SURGE[m]["symbol"] = q["symbol"][0]; SURGE[m]["name"] = (q.get("name") or q["symbol"])[0]  # v1.79: a copy under another coin's ticker
            return self.send_json({"surge": list(SURGE.keys())})
        if p == "/_star":  # v1.74: /_star?mint=..&kind=buy|sell&sol=1.5&tokens=12000000: the star wallet trades on the mock chain (its address in the answer)
            pushed = 0
            if q.get("mint"):
                wallet = STAR_WALLET2 if (q.get("w") or ["1"])[0] == "2" else STAR_WALLET
                t = star_add(q["mint"][0], (q.get("kind") or ["buy"])[0], float((q.get("sol") or ["1.5"])[0]), float((q.get("tokens") or ["12000000"])[0]), wallet)
                if q.get("v1"): STAR_V1.add(t["sig"])          # v1.90: in the newer format
                if q.get("raw"): STAR_RAWONLY.add(t["sig"])    # v1.90: only raw
                if q.get("noflags"): STAR_NOFLAGS.add(t["sig"])  # v1.95: no signer flags in the parsed keys
                if q.get("partial"): STAR_PARTIAL[t["sig"]] = int(q["partial"][0])  # v1.97: the first read(s) come incomplete
                if not q.get("silent"): pushed = ws_push(wallet, t["sig"], t["slot"], logs=PLAIN_LOGS if q.get("plainlogs") else None)  # v1.75: the live feed, unless the test wants the poll to find it; v1.97: plainlogs = a notice that looks like a plain transfer
            return self.send_json({"wallet": STAR_WALLET, "wallet2": STAR_WALLET2, "trades": len(STAR_TRADES), "held": {k[0][:6] + ":" + k[1][:10]: v for k, v in STAR_HELD.items()}, "pushed": pushed, "ws_clients": len(WS_CLIENTS)})
        if p == "/_starspam":  # v1.87: /_starspam?w=1&n=1200: the wallet's bot sends n failed transactions (newer than its trades so far)
            wallet = STAR_WALLET2 if (q.get("w") or ["1"])[0] == "2" else STAR_WALLET
            k0 = len(STAR_TRADES); star_spam(wallet, int((q.get("n") or ["100"])[0]))
            if q.get("push"):  # v1.88: the live feed hears each failed one too (with its error)
                for t in STAR_TRADES[k0:]: ws_push(wallet, t["sig"], t["slot"], err={"InstructionError": [2, {"Custom": 6002}]})
            return self.send_json({"trades": len(STAR_TRADES)})
        if p == "/_starplain":  # v1.88: a transfer into the wallet: the live feed's logs show only the system and token programs
            wallet = STAR_WALLET2 if (q.get("w") or ["1"])[0] == "2" else STAR_WALLET
            n = ws_push(wallet, "sigPLAIN_%d" % int(time.time() * 1000), 449000000, logs=["Program 11111111111111111111111111111111 invoke [1]", "Program 11111111111111111111111111111111 success", "Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA invoke [1]", "Program log: Instruction: Transfer", "Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA success"])
            return self.send_json({"pushed": n})
        if p == "/_rpc429":  # v1.88: /_rpc429?n=30: the next 30 requests to /solrpc get HTTP 429
            RPC429[0] = int((q.get("n") or ["30"])[0]); return self.send_json({"r429": COUNTS.get("r429", 0), "left": RPC429[0]})
        if p == "/_starslow":  # v1.93
            STAR_SLOW["ms"] = int((q.get("ms") or ["0"])[0]); return self.send_json({"ok": True, "ms": STAR_SLOW["ms"]})
        if p == "/_starhang":  # v1.86: /_starhang?w=1&s=25: the first node sits on the wallet's list for 25 s (s=0 ends it); the answer counts the backup node's requests so far
            wallet = STAR_WALLET2 if (q.get("w") or ["1"])[0] == "2" else STAR_WALLET; before = COUNTS.get("solrpc2", 0)
            STAR_HANG[wallet] = float((q.get("s") or ["0"])[0])
            return self.send_json({"solrpc2": before, "hang": {k[:6]: v for k, v in STAR_HANG.items()}})
        if p == "/_trade":  # v1.80: any wallet trades on the mock chain (/_trade?w=<address>&mint=..&kind=buy|sell&sol=..&tokens=..), pushed to its live subscribers
            wallet = (q.get("w") or [""])[0]; t = star_add(q["mint"][0], (q.get("kind") or ["buy"])[0], float((q.get("sol") or ["1.5"])[0]), float((q.get("tokens") or ["12000000"])[0]), wallet)
            TRADE_WALLETS.add(wallet)
            pushed = 0 if q.get("silent") else ws_push(wallet, t["sig"], t["slot"])
            return self.send_json({"sig": t["sig"], "pushed": pushed})
        if p == "/_pcallout":  # v1.80: a public call on pump.fun by the profile ?user=<id>: &mint=..&cap=..&thesis=.. (newest first in /pump/callout/list/<id>)
            uid = (q.get("user") or [""])[0]; n = sum(len(v) for v in PCALLOUTS.values()) + 1
            PCALLOUTS.setdefault(uid, []).insert(0, {"calloutId": "pc%05d-0000-4000-8000-000000000000" % n, "userId": "mockwallet", "coinMint": q["mint"][0], "marketCap": float((q.get("cap") or ["50000"])[0]), "createdAt": int(time.time() * 1000) - int(float((q.get("age") or ["0"])[0]) * 1000), "thesis": (q.get("thesis") or [""])[0], "multiple": 1.0, "maxMultiplier": 1.0})
            return self.send_json({"n": len(PCALLOUTS[uid])})
        if p.startswith("/pump/callout/list/"):  # the profile's own calls, newest first (the real API's shape)
            COUNTS["pump_callouts"] = COUNTS.get("pump_callouts", 0) + 1
            return self.send_json({"callouts": PCALLOUTS.get(p.split("/")[-1], [])[:int((q.get("limit") or ["10"])[0])], "nextPageToken": None})
        if nft_routes(self, "GET", p, q): return
        if self.gmgn("GET"): return
        if self.headers.get("X-APIKEY"): gmgn_mock.STATE["keyed_paths"][p] = gmgn_mock.STATE["keyed_paths"].get(p, 0) + 1
        if p == "/counts": return self.send_json(COUNTS)
        if p == "/_quantum": return self.send_json({"asked": QUANTUM_ASKED, "mints": QUANTUM_MINTS, "symbols": [x[2] for x in QUANTUM]})
        if p.startswith("/img/"):  # every third token's picture is served here; the rest point at hosts that do not exist (the race must survive them)
            data = base64.b64decode(PNG4); self.send_response(200); self.send_header("Content-Type", "image/png"); self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data); return
        if p == "/oembed":
            url = q.get("url", [""])[0]
            if "gone" in url: return self.send_json({"errors": [{"message": "not found"}]}, 404)
            user = url.split("/")[3] if url.count("/") >= 3 else "someone"
            return self.send_json({"url": url, "author_name": user.capitalize() + " Dev", "author_url": "https://twitter.com/" + user, "type": "rich", "html": '<blockquote class="twitter-tweet"><p lang="en" dir="ltr">Launching $%s today: the first memecoin about mocks &amp; tests <a href="https://t.co/abc">https://t.co/abc</a><br>LFG <a href="https://t.co/pic1">pic.twitter.com/pic1</a></p>&mdash; %s Dev (@%s) <a href="%s">September 17, 2026</a></blockquote>' % (user.upper(), user.capitalize(), user, url)})
        if p == "/pump/coins/king-of-the-hill": return self.send_json(pump_coin(2))
        if p.startswith("/pump/coins/user-created-coins/"): return self.send_json([pump_coin(i, complete=(i == 1)) for i in range(6)])
        if p.startswith("/pump/coins/"):
            c = pump_coin(3); c["mint"] = p.split("/")[-1]; c["image_uri"] = "https://ipfs.io/ipfs/QmMockDetail"; return self.send_json(c)
        if p == "/jup/price/v3": return self.send_json({"So11111111111111111111111111111111111111112": {"usdPrice": 100.5, "blockId": 1, "decimals": 9, "priceChange24h": -1.0}})
        if p == "/blockscout/stats": return self.send_json({"coin_price": "2400.5", "average_block_time": 111.0})
        if p == "/gradmint": return self.send_json({"mint": GRAD_MINT, "curve": GRAD_CURVE, "vault": GRAD_VAULT, "pool": GRAD_POOL})
        if p.startswith("/dexscreener/token-pairs/v1/solana/"):  # the pair list of a token: only the graduated mock has a pool
            mint = p.rsplit("/", 1)[-1]
            return self.send_json([{"chainId": "solana", "dexId": "pumpswap", "pairAddress": GRAD_POOL, "baseToken": {"address": mint}, "liquidity": {"usd": 180000}, "volume": {"h24": 900000}}] if mint == GRAD_MINT else [])
        if p.startswith("/jup/tokens/v2/search"):
            # the same token must come back with the same numbers whatever its position in the batch, as it does on the real API
            def by_mint(m, pos):
                if m in QUANTUM_MINTS: return quantum_jup(QUANTUM_MINTS.index(m))
                r = re.match(r"^(JupRecent|JupTrend|JupTraded|TopMeme)(\d\d)", m)
                if not r: return jup_token(m, 30 + pos, 30 + pos)
                kind, i = r.group(1), int(r.group(2))
                if kind == "JupRecent": return jup_token(m, i, i * 2 + 1, graduated=(i % 4 == 3))
                if kind == "JupTrend": return dict(jup_token(m, 50 + i, 600 + i * 60), mcap=250000 + i * 10000, fdv=250000 + i * 10000)
                if kind == "JupTraded": return dict(jup_token(m, 70 + i, 120 + i * 30), mcap=60000 + i * 5000, fdv=60000 + i * 5000)
                return jup_token(m, i, 60 * 24 * (8 + i * 3))
            query = q.get("query", [""])[0]
            if "," not in query and len(query) < 30: return self.send_json(quantum_search(query))  # v2.20: a word, not a mint list
            mints = query.split(",")
            return self.send_json([(grad_jup() if m == GRAD_MINT else (special_jup(m) or by_mint(m, i))) for i, m in enumerate(mints) if m and not m.startswith(("Test", "Gm", "Probe"))])  # Test* mints are injected by the test itself; Gm* belong to the GMGN mock
        if p == "/jup/tokens/v2/tag":
            # the verified list: memes (old and big), plus majors and stables that must not land in Top
            out = []
            for i in range(60):
                t = jup_token("TopMeme%02d%s" % (i, "x" * 30), i, 60 * 24 * (8 + i * 3))
                t["mcap"] = 2e8 / (i + 1); t["fdv"] = t["mcap"]; t["tags"] = ["verified", "meme"] if i % 4 else ["verified", "strict", "stable"]; t["symbol"] = "TOP%d" % i; t["name"] = "Top Meme %d" % i; t["holderCount"] = 5000 + i * 37
                t["liquidity"] = 400000 / (i + 1) + 40000  # a pool that can take an exit
                t["stats24h"] = {"priceChange": 8, "buyVolume": 3000 if i % 10 == 6 else 150000 / (i + 1) + 20000, "sellVolume": 2000 if i % 10 == 6 else 120000 / (i + 1) + 15000, "numBuys": 900, "numSells": 800}  # TOP6, TOP16...: under $20K a day, dead for Top
                t["firstPool"] = {"id": "TP%d" % i, "createdAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - (8 + i * 3) * 86400))}; t["graduatedAt"] = None; t["bondingCurve"] = None
                if i % 7 == 3: t["firstPool"]["createdAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 2 * 86400))  # too young for Top
                out.append(t)
            return self.send_json(out)
        if p == "/jup/tokens/v2/recent":
            out = [jup_token("JupRecent%02dxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump" % i, i, i * 2 + 1, graduated=(i % 4 == 3)) for i in range(24)]
            out.append(special_jup(LATE_DUMP)); out.append(special_jup(GRAD_DUMP)); out.append(special_jup(CONC_TOK)); out.append(special_jup(GRAD_GOOD))
            # launches from other launchpads, exactly as Jupiter lists them: must never reach the feeds
            for i, lp in enumerate(["letsbonk.fun", "met-dbc", "stonkfun", None, "boop", "jup-studio"]):
                t = jup_token("OtherPad%02dxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxbonk" % i, 30 + i, i * 2 + 1); t["name"] = "Other Pad %d" % i; t["symbol"] = "OP%d" % i
                if lp: t["launchpad"] = lp
                else: del t["launchpad"]
                out.append(t)
            return self.send_json(out)
        if p.startswith("/jup/tokens/v2/toptraded") or p.startswith("/jup/tokens/v2/toporganicscore"):
            return self.send_json([dict(jup_token("JupTraded%02dxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump" % i, 70 + i, 120 + i * 30), mcap=60000 + i * 5000, fdv=60000 + i * 5000) for i in range(6)] + [{"id": "MajorCoinxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx", "name": "Major", "symbol": "MAJ", "tags": ["verified"], "mcap": 9e9, "createdAt": "2024-01-01T00:00:00Z"}])
        if p.startswith("/jup/tokens/v2/toptrending"):
            out = [dict(jup_token("JupTrend%02dxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump" % i, 50 + i, 600 + i * 60), mcap=250000 + i * 10000, fdv=250000 + i * 10000) for i in range(5)]
            if p.endswith("24h"):  # the day's hot list: a fresh $3.5M coin nobody verified yet, and a 400-day-old one that Top must skip
                for name, days, mcap in (("HotFresh", 20, 3.5e6), ("HotOld", 400, 5e7)):
                    t = jup_token("%sxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxpump" % name, 5, 60 * 24 * days); t.update({"mcap": mcap, "fdv": mcap, "name": name, "symbol": name.upper(), "bondingCurve": None, "graduatedPool": "HotPool" + name, "liquidity": 250000, "firstPool": {"id": "HP" + name, "createdAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - days * 86400))}})
                    t["stats24h"] = {"priceChange": 12, "buyVolume": 500000, "sellVolume": 400000, "numBuys": 3000, "numSells": 2500}
                    out.append(t)
            return self.send_json(out)
        if p == "/pump/coins":
            complete = q.get("complete", ["false"])[0] == "true"
            base = 40 if complete else (20 if q.get("sort", [""])[0] == "last_trade_timestamp" else 0)
            return self.send_json([pump_coin(i + base, complete) for i in range(12)])
        if p.startswith("/blockscout/transactions/"):
            h = p.split("/")[-1]
            if int(h, 16) >= 0xc0de00:  # creation transactions of the Top list tokens: 12 days old for HTM0, two days more per index
                k = int(h, 16) - 0xc0de00
                return self.send_json({"hash": h, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000000Z", time.gmtime(time.time() - (12 + 2 * k) * 86400))})
            idx = int(h, 16) - 0x5555
            if 0 <= idx < len(LAUNCHES):
                L = LAUNCHES[idx]
                return self.send_json({"hash": h, "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000000Z", time.gmtime(time.time() - 300 * (idx + 1) // 10)), "from": {"hash": L["deployer"]}, "raw_input": "0x" + ("ipfs://bafkreiggmockcidabcdefghijklmnopqrstuvwxyz234567%dabcdefghijklmnopqrstuvwxyz" % idx).encode().hex(),
                    "decoded_input": {"method_call": "launchAndBuy(...)", "parameters": [{"name": "params", "type": "tuple", "value": [L["name"], L["symbol"], "ipfs://bafkreiggmockcidabcdefghijklmnopqrstuvwxyz234567%dabcdefghijklmnopqrstuvwxyz" % idx, "desc", ["https://x.com/hm%d" % idx, "", "https://hm%d.example" % idx, "", ""], "0x0", 0, False, "0x0", "0x0"]}]}})
            return self.send_json({"message": "not found"}, 404)
        if p == "/blockscout/addresses/0x7ed598bcef8bd9edd8c97a195c6d13f40801ec7e/logs":
            items = [{"address": {"hash": "0x7ed598bcef8bd9edd8c97a195c6d13f40801ec7e"}, "block_number": L["block"], "block_timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000000Z", time.gmtime(time.time() - 30 * (i + 1))), "data": "0x" + word(0) + word(0) + word(int(4.2e18)), "index": i, "topics": [T_LAUNCH, topic_addr(L["token"]), topic_addr(L["curve"]), topic_addr(L["deployer"])], "transaction_hash": "0x%064x" % (0x5555 + i)} for i, L in enumerate(LAUNCHES)]
            return self.send_json({"items": items, "next_page_params": None})
        if p.startswith("/blockscout/addresses/"):
            parts = p.split("/")
            if parts[-1] == "counters": return self.send_json({"transactions_count": "1543", "token_transfers_count": "420", "gas_usage_count": "1", "validations_count": "0"})
            bal = next((L["raised"] for L in LAUNCHES if parts[3].lower() == L["curve"].lower()), int(12.5e18))
            out = {"hash": parts[3], "coin_balance": str(bal), "is_contract": False, "has_tokens": True}
            k = int(parts[3], 16) - 0x70b0
            if 0 <= k < 100: out.update({"is_contract": True, "creation_transaction_hash": "0x%064x" % (0xc0de00 + k)})
            return self.send_json(out)
        if p == "/blockscout/tokens":
            # token list sorted by market cap: memes mixed with bridged majors and tokenized stocks, two pages
            page2 = "market_cap" in q
            base = 1 if page2 else 0
            items = []
            for i in range(50):
                k = base * 50 + i; mc = 5e8 / (k + 1)
                kind = k % 5
                if kind == 0: name, sym, holders = "Bridged Major %d" % k, ["LINK", "APE", "TAO", "1INCH", "SUSHI", "USDE", "WETH", "CBBTC", "NPC", "MGLO"][k % 10], 120
                elif kind == 1: name, sym, holders = "NVIDIA • Robinhood %d" % k, "NVDA%d" % k, 90000
                else: name, sym, holders = "Hood Top Meme %d" % k, "HTM%d" % k, 5000 + k * 37
                items.append({"address_hash": "0x%040x" % (0x70b0 + k), "circulating_market_cap": str(mc), "exchange_rate": str(mc / 1e9), "holders_count": str(holders), "icon_url": "http://localhost:8787/img/top%d.png" % k, "name": name, "symbol": sym, "reputation": "ok", "total_supply": str(int(1e27)), "type": "ERC-20", "volume_24h": str(mc / 20)})
            return self.send_json({"items": items, "next_page_params": None if page2 else {"market_cap": str(5e8 / 51), "items_count": 50}})
        if p.startswith("/blockscout/tokens/"):
            parts = p.split("/")
            if parts[-1] == "holders":
                # the same wallets the curve logs show as transaction senders, so the two views agree
                hs = [{"address": {"hash": "0x%040x" % (0xeeee0000 + 100 + k * 5), "is_contract": False}, "value": str(int(1e25 / (k + 1)))} for k in range(12)]
                hs.insert(0, {"address": {"hash": "0x%040x" % 0xf00, "is_contract": True, "name": "Pool"}, "value": str(int(3e26))})
                return self.send_json({"items": hs, "next_page_params": None})
                return self.send_json({"items": [{"address": {"hash": "0x%040x" % (0xf00 + i), "is_contract": i == 0, "name": "Pool" if i == 0 else None}, "value": str(int(1e24 / (i + 2)))} for i in range(50)], "next_page_params": None})
            return self.send_json({"address_hash": parts[3], "holders_count": "812", "total_supply": str(int(1e25)), "symbol": "GK1", "name": "Hood Mock 6", "decimals": "18", "icon_url": None, "exchange_rate": None})
        self.send_json({"error": "not mocked: " + p}, 404)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    print("mock on", port); ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()  # the app now polls fast enough that a single-threaded mock queues up
