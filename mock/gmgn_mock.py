"""Mock of GMGN OpenAPI (openapi.gmgn.ai) for the regression test: auth, trenches, rank, token info / security / holders / traders,
smart money and KOL trades, wallet stats and activity, and a switchable rate-limit ban. Response shapes follow gmgn-cli 1.6.1 and the
GMGN skill docs (field names as documented, numbers sometimes as strings on purpose)."""
import time, hashlib, json, math, re
from urllib.parse import parse_qs

KEY = "test-key"
STATE = {"ban_until": 0, "during_ban": 0, "calls": [], "keyed_paths": {}, "unkeyed": 0}
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

def h(s, mod):
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16) % mod

def sol_addr(prefix, i):
    base = prefix + "%02d" % i
    return (base + "x" * 40)[:40] + "pump"

def plain_sol(prefix, i):
    return (prefix + "%02d" % i + "Q" * 44)[:44]

def evm(tag, i):
    return "0x" + ("%s%02d" % (tag, i)).encode().hex().ljust(40, "0")[:40]

def now():
    return int(time.time())

def trench_item(chain, kind, i):
    t = now()
    if chain == "sol":
        addr = sol_addr({"new_creation": "GmNew", "near_completion": "GmNear", "completed": "GmDone"}[kind], i)
        pad = "Pump.fun"
    else:
        addr = evm({"new_creation": "hn", "near_completion": "hp", "completed": "hd"}[kind], i)
        pad = "pons"
    if kind == "new_creation":
        created = t - (5 + i * 11)
        progress = round(0.01 + (i % 9) * 0.03, 3)
        holders = 3 + (i * 7) % 60
        mc = 3000 + progress * 60000
    elif kind == "near_completion":
        created = t - (300 + i * 97)
        progress = round(0.6 + (i % 10) * 0.037, 3)
        holders = 80 + (i * 13) % 320
        mc = 30000 + progress * 30000
    else:
        created = t - (1800 + i * 1700)
        progress = 1
        holders = 150 + (i * 71) % 2800
        mc = 60000 + (i * 37111) % 4000000
    it = {
        "address": addr, "symbol": ("%s%d" % ({"new_creation": "NEW", "near_completion": "NEAR", "completed": "DONE"}[kind], i)) if chain == "sol" else ("H%s%d" % (kind[:1].upper(), i)),
        "name": "GMGN %s %d" % (kind.replace("_", " "), i), "logo": "https://gmgn.example/logo/%s.png" % addr[:8],
        "launchpad_platform": pad, "exchange": "pump_amm" if kind == "completed" else "pump", "usd_market_cap": str(round(mc, 2)), "liquidity": round(mc * (0.2 if kind == "completed" else 0.45), 2),
        "total_supply": 1000000000, "created_timestamp": created, "holder_count": holders,
        "swaps_1m": (i % 4), "swaps_1h": 12 + (i * 5) % 300, "swaps_24h": 40 + (i * 9) % 900, "buys_24h": 30 + (i * 5) % 500, "sells_24h": 10 + (i * 3) % 400,
        "volume_1h": 900 + (i * 431) % 40000, "volume_24h": 3000 + (i * 977) % 200000, "net_buy_24h": 100,
        "renounced_mint": 1, "renounced_freeze_account": 1, "burn_status": "burn" if kind == "completed" else "",
        "rug_ratio": "0.04", "top_10_holder_rate": 0.18 + (i % 5) * 0.03, "rat_trader_amount_rate": 0.02, "bundler_trader_amount_rate": 0.03, "is_wash_trading": False,
        "sniper_count": i % 7, "suspected_insider_hold_rate": 0.01, "top70_sniper_hold_rate": 0.02 + (i % 6) * 0.01, "is_honeypot": "" if chain == "sol" else "no",
        "creator": ("Crt%02d" % i + "C" * 40)[:44] if chain == "sol" else evm("cr", i), "creator_token_status": "creator_hold", "creator_balance_rate": 0.012 + (i % 5) * 0.008, "dev_team_hold_rate": 0.02,
        "smart_degen_count": (i % 4) if kind != "new_creation" else 0, "renowned_count": 1 if i % 6 == 0 else 0,
        "twitter": "https://x.com/gmgnmock%d" % i if i % 2 == 0 else "", "telegram": "https://t.me/gmgnmock" if i % 3 == 0 else "", "website": "", "x_user_follower": 1200 + i * 10,
        "has_at_least_one_social": i % 2 == 0, "cto_flag": 0, "dexscr_ad": 1 if i % 10 == 0 else 0, "hot_level": i % 3,
    }
    if kind != "completed":
        it["progress"] = progress
    else:
        it["complete_timestamp"] = t - (300 + i * 1500)
        it["open_timestamp"] = it["complete_timestamp"]
    # risk cases the gate must catch (Solana new launches)
    if chain == "sol" and kind == "new_creation":
        if i == 3: it["rug_ratio"] = "0.55"
        if i == 5: it["creator_balance_rate"] = 0.22
        if i == 7: it["bundler_trader_amount_rate"] = 0.45
        if i == 9: it["is_wash_trading"] = True
        if i == 11: it["creator_token_status"] = "creator_close"; it["creator_balance_rate"] = 0; it["holder_count"] = 12
        if i == 13: it["top_10_holder_rate"] = 0.7; it["holder_count"] = 80
        if i == 15: it["top_10_holder_rate"] = 0.9; it["holder_count"] = 6
        if i == 17: it["launchpad_platform"] = "letsbonk"; it["address"] = plain_sol("GmBonk", i)
        if i == 19: it["rug_ratio"] = "0.2"
        if i == 21: it["suspected_insider_hold_rate"] = 0.35
        if i == 23: it["top70_sniper_hold_rate"] = 0.4
        if i == 25: it["progress"] = 42  # a percent instead of a share
        if i == 27: it["top_10_holder_rate"] = 2.2  # a data fault, not a risk
    if chain == "sol" and kind == "near_completion" and i == 4: it["creator_token_status"] = "creator_close"; it["creator_balance_rate"] = 0  # proven: stays
    if chain == "sol" and kind == "completed":
        if i == 6: it["swaps_1h"] = 0; it["volume_1h"] = 0; it["complete_timestamp"] = t - 7200; it["open_timestamp"] = t - 7200
        if i == 10: it.pop("volume_24h", None); it.pop("buys_24h", None); it.pop("sells_24h", None); it["volume_1h"] = 20000  # a source that reports the hour but not the day
        if i == 8: it["creator_token_status"] = "creator_close"
        if i == 2: it["volume_1h"] = 95000; it["swaps_1h"] = 420; it["volume_24h"] = 260000; it["price_change_percent5m"] = 22; it["smart_degen_count"] = 3  # v1.47: the graduate the call rule picks (created 87 min ago, graduated 55 min ago, cap $134K)
    if chain == "robinhood":
        if kind == "new_creation" and i in (2, 4, 6): it["launchpad_platform"] = "trench"
        if kind == "new_creation" and i == 8: it["is_honeypot"] = "yes"
    return it

def trenches(chain):
    n = {"sol": (70, 25, 40), "robinhood": (20, 6, 12)}[chain]
    return {"new_creation": [trench_item(chain, "new_creation", i) for i in range(n[0])],
            "pump": [trench_item(chain, "near_completion", i) for i in range(n[1])],
            "completed": [trench_item(chain, "completed", i) for i in range(n[2])]}

def top_item(chain, i):
    t = now()
    ages_d = [1.5, 2, 3, 4.5, 6, 8, 10, 13, 17, 22, 26, 29, 35, 44, 52, 61, 75, 88, 99, 120, 140, 160, 175, 0.5, 250, 3, 9, 15, 40, 70]
    age = ages_d[i % len(ages_d)]
    addr = sol_addr("GmTop", i) if chain == "sol" and i % 5 and i != 11 else (plain_sol("GmTopX", i) if chain == "sol" else evm("tp", i))
    it = {"address": addr, "symbol": "TOP%d" % i if chain == "sol" else "HTOP%d" % i, "name": "Top Coin %d" % i, "logo": "https://gmgn.example/top%d.png" % i,
          "creation_timestamp": int(t - age * 86400), "open_timestamp": int(t - age * 86400 + 1800), "launchpad_platform": "Pump.fun" if i % 5 else "letsbonk", "exchange": "pump_amm",
          "price": 0.0021, "market_cap": 1500000 + i * 900000 if chain == "sol" else 400000 + i * 150000, "liquidity": 120000 + i * 10000, "volume": 250000 + i * 17000, "swaps": 3000 + i * 50,
          "buys": 1700 + i * 20, "sells": 1300 + i * 20, "holder_count": 4000 + i * 300, "price_change_percent": 12.5 - i, "price_change_percent1h": 1.5, "price_change_percent5m": 0.2,
          "renounced_mint": 1, "renounced_freeze_account": 1, "top_10_holder_rate": 0.21, "rug_ratio": 0.01, "is_wash_trading": False, "smart_degen_count": 5 + i % 7, "renowned_count": i % 4,
          "creator_token_status": "creator_close", "twitter_username": "topcoin%d" % i, "bundler_rate": 0.02}
    if i == 7: it["launchpad_platform"] = "xstocks"; it["name"] = "Tokenized Stock 7"
    if i == 11: it["name"] = "USD Plus Vault"
    if i == 13: it["is_wash_trading"] = True
    return it

def rank(q):
    chain = q.get("chain", ["sol"])[0]; interval = q.get("interval", ["1h"])[0]
    if interval == "24h":
        items = [top_item(chain, i) for i in range(30 if chain == "sol" else 12)]
        def dur(v):
            if not v: return None
            v = v[0]; mult = {"m": 60, "h": 3600, "d": 86400}[v[-1]]; return float(v[:-1]) * mult
        lo, hi = dur(q.get("min_created")), dur(q.get("max_created"))
        t = now()
        items = [x for x in items if (lo is None or t - x["creation_timestamp"] >= lo) and (hi is None or t - x["creation_timestamp"] <= hi)]
        mmc = float(q.get("min_marketcap", ["0"])[0])
        items = [x for x in items if x["market_cap"] >= mmc]
        return {"rank": items}
    # the hour's most traded young tokens: the migrated ones from the trenches, with hourly numbers
    out = []
    for i in range(20):
        it = trench_item(chain, "completed", i)
        out.append({"address": it["address"], "symbol": it["symbol"], "name": it["name"], "logo": it["logo"], "creation_timestamp": it["created_timestamp"], "open_timestamp": it["open_timestamp"],
                    "launchpad_platform": it["launchpad_platform"], "market_cap": float(it["usd_market_cap"]), "liquidity": it["liquidity"], "volume": 5000 + i * 900, "buys": 60 + i, "sells": 40 + i,
                    "swaps": 100 + 2 * i, "holder_count": it["holder_count"], "price_change_percent": 5.0, "top_10_holder_rate": it["top_10_holder_rate"], "rug_ratio": 0.03, "is_wash_trading": False,
                    "creator_token_status": it["creator_token_status"], "smart_degen_count": 2})
    return {"rank": out}

def token_info(chain, addr):
    t = now()
    known = addr.startswith(("GmNew", "GmNear", "GmDone", "GmTop")) or addr.startswith("0x68") or addr.endswith("pump")
    if not known: return None
    done = addr.startswith(("GmDone", "GmTop"))
    if addr.startswith("GmNew"):   # young launch: the source only reports the 5m window, everything longer is missing
        return {"address": addr, "symbol": "INFO", "name": "Info Token", "decimals": 6, "total_supply": "1000000000", "circulating_supply": "1000000000", "logo": "https://gmgn.example/info.png",
                "price": {"price": "0.000125", "price_5m": "0.00012", "buys_5m": 5, "sells_5m": 5, "volume_5m": "601"},
                "liquidity": "311", "holder_count": 1, "creation_timestamp": t - 190, "open_timestamp": 0,
                "launchpad": "pump", "launchpad_status": 1, "launchpad_progress": 0.02, "launchpad_platform": "Pump.fun" if chain == "sol" else "pons",
                "dev": {"creator_address": "DevInfo" + "D" * 37, "creator_token_status": "hold", "creator_open_count": 1},
                "link": {"twitter_username": "getkivo", "website": "", "telegram": ""},
                "stat": {"holder_count": 1, "top_10_holder_rate": "0.04", "creator_hold_rate": "0"},
                "wallet_tags_stat": {}}
    return {"address": addr, "symbol": "INFO", "name": "Info Token", "decimals": 6, "total_supply": "1000000000", "circulating_supply": "1000000000", "logo": "https://gmgn.example/info.png",
            "price": {"price": "0.000125", "price_5m": "0.00012", "price_1h": "0.0001", "price_6h": "0.00008", "price_24h": "0.00005", "buys_5m": 14, "sells_5m": 6, "buys_1h": 160, "sells_1h": 90, "buys_6h": 700, "sells_6h": 500, "buys_24h": 2100, "sells_24h": 1800,
                      "volume_5m": "4200", "volume_1h": "51000", "volume_6h": "190000", "volume_24h": "640000"},
            "liquidity": "41000", "holder_count": 1234, "creation_timestamp": t - 5 * 3600, "open_timestamp": (t - 4 * 3600) if done else 0,
            "launchpad": "pump", "launchpad_status": 2 if done else 1, "launchpad_progress": 1 if done else 0.44, "launchpad_platform": "Pump.fun" if chain == "sol" else "pons", "ath_price": "0.0002",
            "dev": {"creator_address": "DevInfo" + "D" * 37, "creator_token_status": "hold" if addr.startswith("GmDone02") else "sell", "creator_open_count": 4, "cto_flag": 0, "fund_from": "FundSrc" + "F" * 37, "ath_token_info": {"ath_token": "AthTok" + "A" * 38, "ath_mc": "2100000", "symbol": "ATHX", "name": "Ath X"}},
            "link": {"twitter_username": "infotoken", "website": "https://info.example", "telegram": "https://t.me/info", "description": "mock"},
            "stat": {"holder_count": 1234, "top_10_holder_rate": "0.19", "dev_team_hold_rate": "0.0", "creator_hold_rate": "0", "top_rat_trader_percentage": "0.05", "top_bundler_trader_percentage": "0.04", "bot_degen_rate": "0.11", "fresh_wallet_rate": "0.08"},
            "wallet_tags_stat": {"smart_wallets": 7, "renowned_wallets": 2, "sniper_wallets": 9, "rat_trader_wallets": 1, "bundler_wallets": 0, "whale_wallets": 3, "fresh_wallets": 40}}

def security(chain, addr):
    hold = addr.startswith("GmDone02")  # v1.47: the one graduate whose dev still holds (the call rule refuses a dev who sold)
    return {"is_honeypot": "" if chain == "sol" else "no", "buy_tax": "0", "sell_tax": "0", "renounced_mint": True, "renounced_freeze_account": True, "top_10_holder_rate": "0.19", "creator_balance_rate": "0.02" if hold else "0",
            "creator_token_status": "creator_hold" if hold else "creator_close", "suspected_insider_hold_rate": "0.02", "rug_ratio": "0.05", "is_wash_trading": False, "rat_trader_amount_rate": "0.05", "bundler_trader_amount_rate": "0.04", "sniper_count": 9, "burn_status": "burn"}

# v1.47: 1-minute candles as /v1/market/token_kline returns them (time in ms, prices as strings, volume in USD, the LAST `limit` candles of the
# window). A completed trench item has a curve from $4K to its graduation cap, then a climb to 1.3x in ten minutes and a hold around 1.25x
# with $4.5K a minute through it; the dead DONE6 stops trading at graduation; anything else trades flat.
def kline(chain, q):
    addr = q.get("address", [""])[0]; res = q.get("resolution", [""])[0]
    if not res: return 400, {"code": 40000301, "error": "INVALID_PARAM", "message": "missing resolution"}, {}
    if res == "1s": return 403, {"code": 40300, "error": "PLAN_REQUIRED", "message": "1s resolution requires the Pro plan"}, {}
    step = {"30s": 30, "1m": 60, "5m": 300, "15m": 900, "1h": 3600, "4h": 14400, "1d": 86400}.get(res)
    if not step: return 400, {"code": 40000301, "error": "INVALID_PARAM", "message": "invalid resolution"}, {}
    t = now()
    frm = int(float(q.get("from", ["0"])[0])) // 1000; to = int(float(q.get("to", [str(t * 1000)])[0])) // 1000; limit = max(1, min(int(q.get("limit", ["100"])[0]), 500))
    m = re.match(r"^GmDone(\d\d)", addr)
    supply = 1e9
    if addr.startswith("GradGood"):  # the Jupiter-fed graduate of mock/server.py: bonded in 25 minutes, graduated 25 minutes ago, $120K now
        created, grad, mc, grad_mc, dead = t - 3000, t - 1500, 120000.0, 96000.0, False
    elif m:
        it = trench_item(chain, "completed", int(m.group(1)))
        created, grad, mc = it["created_timestamp"], it["complete_timestamp"], float(it["usd_market_cap"]); grad_mc = mc / 1.25; dead = int(m.group(1)) == 6
    else:
        created, grad, mc, grad_mc, dead = t - 3600, None, 20000.0, None, False
    def cap_at(ts):
        if grad is None: return mc * (1 + 0.05 * math.sin(ts / 300.0))
        if ts < grad: return 4000 + (grad_mc - 4000) * max(0, ts - created) / max(1, grad - created)
        if dead: return grad_mc * 0.4
        mm = (ts - grad) / 60.0
        if mm <= 10: return grad_mc * (1 + 0.3 * mm / 10)
        return grad_mc * (1.25 + 0.03 * math.sin(mm))
    out = []; ts = max(frm, created) // step * step
    while ts <= to:
        o, c = cap_at(ts) / supply, cap_at(ts + step) / supply
        hi, lo = max(o, c) * 1.01, min(o, c) * 0.99
        vol = 0 if (dead and grad is not None and ts >= grad) else (1500 if grad is None or ts < grad else 4500) * step / 60.0
        out.append({"time": ts * 1000, "open": "%.12f" % o, "high": "%.12f" % hi, "low": "%.12f" % lo, "close": "%.12f" % c, "volume": "%.2f" % vol, "amount": "%.2f" % (vol / o / 2 if o else 0)})
        ts += step
    STATE.setdefault("klines", []).append([addr, res, limit, len(out)])
    return 200, {"code": 0, "data": {"list": out[-limit:]}, "message": "success"}, {}

def wallet_addr(kind, i, chain):
    if chain == "robinhood": return evm(kind[:2].lower(), i)
    return ("%sW%02d" % (kind, i) + "w" * 44)[:44]

def holders(chain, addr):
    tags = [["smart_degen"], ["renowned"], [], ["sniper"], ["whale"], [], ["fresh_wallet"], [], ["bundler"], []]
    out = [{"address": "PoolAcct" + "P" * 36, "addr_type": 2, "exchange": "pump_amm", "amount_percentage": "0.21", "usd_value": 90000, "tags": []}]
    for i in range(19):
        out.append({"address": wallet_addr("Hold", i, chain), "addr_type": 0, "amount_percentage": round(0.03 - i * 0.001, 4), "usd_value": 3000 - i * 100, "profit": 900 - i * 80,
                    "name": "Holder %d" % i if i % 4 == 0 else "", "twitter_username": "holder%d" % i if i % 4 == 0 else "", "avatar": "https://gmgn.example/av/h%d.png" % i if i % 4 == 0 else "",
                    "tags": tags[i % len(tags)], "maker_token_tags": ["top_holder"] if i < 3 else []})
    return {"list": out}

def traders(chain, addr, tag=""):
    out = []
    if tag == "renowned":  # v1.48: GMGN's own list of the KOL wallets in the token, named, whatever their profit here
        for k in range(4):
            info = kol_info(k)
            out.append({"address": wallet_addr("Kol", k, chain), "addr_type": 0, "name": info["twitter_name"], "twitter_username": info["twitter_username"], "twitter_name": info["twitter_name"], "avatar": info["avatar"], "tags": info["tags"], "maker_token_tags": [],
                        "profit": 120 - k * 90, "realized_profit": 60, "unrealized_profit": 60 - k * 90, "profit_change": 0.4, "buy_volume_cur": 150 + k * 260, "sell_volume_cur": 0 if k < 2 else 140, "buy_tx_count_cur": 1 + k, "sell_tx_count_cur": 0 if k < 2 else 1,
                        "usd_value": 300 - k * 90 if k < 3 else 0, "amount_percentage": 0.002, "sell_amount_percentage": 0 if k < 2 else 1, "start_holding_at": now() - 1500 + k * 200, "last_active_timestamp": now() - 200 - k * 100})
        return {"list": out}
    if tag == "smart_degen":
        return {"list": []}
    # the pool itself, wallets that never bought (airdrop / transfer / bundle) and $40 punts: GMGN returns them all
    out.append({"address": "PoolAcct" + "P" * 36, "addr_type": 2, "exchange": "pump_amm", "profit": 4000, "buy_volume_cur": 0, "sell_volume_cur": 0, "usd_value": 90000, "tags": []})
    for i in range(9):
        out.append({"address": wallet_addr("Drop", i, chain), "addr_type": 0, "name": "", "twitter_username": "", "tags": ["bundler"] if i < 2 else [],
                    "profit": 78 - i * 4, "realized_profit": 78 - i * 4, "unrealized_profit": 0, "profit_change": 1.0,
                    "buy_volume_cur": 0, "sell_volume_cur": 78 - i * 4, "buy_tx_count_cur": 0, "sell_tx_count_cur": 1, "usd_value": 0,
                    "amount_percentage": 0, "start_holding_at": now() - 3600, "last_active_timestamp": now() - 600})
    for i in range(6):
        out.append({"address": wallet_addr("Micro", i, chain), "addr_type": 0, "name": "", "tags": [],
                    "profit": 12 + i, "realized_profit": 12 + i, "profit_change": 0.3, "buy_volume_cur": 40 + i, "sell_volume_cur": 50 + i,
                    "buy_tx_count_cur": 1, "sell_tx_count_cur": 1, "usd_value": 0, "amount_percentage": 0, "start_holding_at": now() - 1800, "last_active_timestamp": now() - 300})
    for i in range(60):
        profit = 12000 - i * 350
        out.append({"address": wallet_addr("Trad", i, chain), "addr_type": 0, "name": "Trader %d" % i if i % 3 == 0 else "", "twitter_username": "trader%d" % i if i % 6 == 0 else "", "avatar": "https://gmgn.example/av/t%d.png" % i if i % 3 == 0 else "",
                    "tags": ["smart_degen"] if i % 5 == 0 else (["renowned"] if i % 7 == 0 else []), "maker_token_tags": ["sniper"] if i < 4 else [],
                    "profit": profit, "profit_change": round(profit / 2000.0, 3), "realized_profit": profit * 0.7, "unrealized_profit": profit * 0.3, "buy_volume_cur": (12000 - i * 120) if i < 12 else (2000 + i * 10), "sell_volume_cur": 1500 + profit * 0.5 if i % 2 else 0,
                    "buy_tx_count_cur": 2 + i % 4, "sell_tx_count_cur": i % 3, "usd_value": 800 + i * 5, "amount_percentage": 0.004, "avg_cost": 0.00005, "start_holding_at": now() - 4 * 3600 + i * 60, "last_active_timestamp": now() - i * 30})
    return {"list": out}

KOL_NAMES = ["Cupsey Mock", "Daumen Mock", "Theo Mock", "Lupo Mock", "Chester Mock", "Phineas Mock"]
def kol_info(i):  # v1.48: the KOL feed names its makers: name, X handle, picture, tags; the first three are GMGN's most followed
    k = i % 30
    return {"twitter_username": "kol%d" % k, "twitter_name": KOL_NAMES[k] if k < len(KOL_NAMES) else "", "name": "", "avatar": "https://gmgn.example/av/kol%d.png" % k,
            "tags": ["kol", "top_followed", "gmgn"] if k < 3 else (["kol", "smart_degen"] if k % 4 == 0 else ["kol", "axiom"])}
def trades(chain, kind):
    out = []
    bucket = now() // 30  # a fresh set of hashes every 30 seconds: the feed keeps moving under a long test
    for i in range(60):
        maker = wallet_addr("Smart" if kind == "smartmoney" else "Kol", i % 30, chain)
        # v1.49: two of the sixty move to a new token every 30 seconds (Daumen Mock's $2.94K buy and Phineas Mock's $3.30K buy, over the
        # ten tokens the feed shows), so a chat that turns the cards on after the first read still meets fresh qualified buys; the other 58
        # repeat, as GMGN's own feed does, and the oldest third are sells so the three-alerts-an-hour rule of a token leaves room for them
        t = i % 20
        if kind == "kol" and i == 31: t = 10 + bucket % 10
        if kind == "kol" and i == 35: t = 10 + (bucket + 5) % 10
        out.append({"transaction_hash": "tx%s%d_%d" % (kind, i, bucket), "maker": maker, "side": "buy" if (i % 3 and i < 40) else "sell", "base_address": sol_addr("GmDone", t) if chain == "sol" else evm("hd", i % 12),
                    "base_token": {"symbol": "DONE%d" % t, "launchpad": "pump", "logo": "https://gmgn.example/logo/done%d.png" % t}, "amount_usd": 150 + i * 90, "token_amount": 100000, "price_usd": 0.0001, "buy_cost_usd": 0, "is_open_or_close": i % 2, "timestamp": now() - i * 4,
                    "maker_info": kol_info(i) if kind == "kol" else {"twitter_username": "", "tags": ["smart_degen"]}})
    return {"list": out}

def wallet_record(addr, period):
    k = h(addr + period, 1000)
    tokens = 8 + k % 120
    winrate = 0.25 + (k % 60) / 100.0
    wins = int(tokens * winrate); losses = tokens - wins
    gt5 = (k // 7) % 5; x25 = max(0, min(wins - gt5, (k // 3) % 12)); lt50 = (k // 11) % max(1, losses) if losses else 0
    cost = 5000 + k * 90
    roi = -0.3 + (k % 90) / 100.0
    if addr.startswith("Smart") or addr.startswith("Kol") or addr.startswith("Trad"):
        roi = 0.25 + (k % 70) / 100.0
        winrate = 0.42 + (k % 40) / 100.0
        wins = int(tokens * winrate); losses = tokens - wins
        gt5 = (k // 7) % 5; x25 = max(0, min(wins - gt5, (k // 3) % 12)); lt50 = (k // 11) % max(1, losses) if losses else 0
    idle_days = 9 if k % 23 == 0 else (k % 3)
    rec = {"wallet_address": addr, "last_active_timestamp": now() - idle_days * 86400 - 600, "realized_profit": str(round(cost * roi, 2)), "unrealized_profit": 120.5, "winrate": winrate, "total_cost": cost, "bought_cost": cost, "buy_count": tokens * 2, "sell_count": tokens * 2 - 3,
           "buy": tokens * 2, "sell": tokens * 2 - 3, "pnl": roi, "realized_profit_pnl": roi,
           "pnl_stat": {"token_num": tokens, "winrate": winrate, "pnl_gt_5x_num": gt5, "pnl_2x_5x_num": x25, "pnl_0x_2x_num": max(0, wins - gt5 - x25), "pnl_nd5_0x_num": max(0, losses - lt50), "pnl_lt_nd5_num": lt50, "avg_holding_period": 120 + k * 40}}
    if not addr.startswith("Nobody"):
        rec["common"] = {"avatar": "https://gmgn.example/av/%s.png" % addr[:6], "name": ("Wallet " + addr[:6]) if k % 2 else "", "twitter_username": ("w" + addr[:6].lower()) if k % 3 == 0 else "", "followers_count": 1000 + k * 20,
                         "is_blue_verified": k % 4 == 0, "tags": ["smart_degen"] if addr.startswith("Smart") else (["kol"] if addr.startswith("Kol") else []), "created_at": now() - (2 + k % 400) * 86400,
                         "fund_from": "Exchange", "fund_from_address": "Fund" + "f" * 40, "fund_amount": 12.5, "created_token_count": 90 if k % 17 == 0 else 0, "follow_count": k % 500}
    return rec

def activity(chain, addr):
    acts = []
    # v1.50: a fresh trade every 40 seconds at the head of the list (a buy, then a sell that closes the bag at +18%), each a new hash,
    # so a bot tracking the wallet through GMGN meets news after its first read; the sell is routed through a middle token (two records,
    # one hash: the middle token is the other's quote) the way GMGN reports a swap through xStocks or another coin
    b = now() // 40
    for j in range(2):
        k = b - j; sell = k % 2 == 1; t = 10 + k % 10
        rec = {"tx_hash": "live%d" % k, "event_type": "sell" if sell else "buy", "token": {"address": sol_addr("GmDone", t) if chain == "sol" else evm("hd", t % 12), "symbol": "DONE%d" % t, "logo": "https://gmgn.example/logo/done%d.png" % t, "total_supply": "1000000000"},
               "cost_usd": "1180" if sell else "640", "buy_cost_usd": "1000" if sell else None, "price_usd": "0.00043", "token_amount": "2744186", "is_open_or_close": 1 if sell else 0, "timestamp": now() - 40 * j - 5, "quote_address": "MidTok" + "m" * 38 if sell else "So11111111111111111111111111111111111111112", "launchpad_platform": "Pump.fun"}
        acts.append(rec)
        if sell: acts.append({"tx_hash": "live%d" % k, "event_type": "sell", "token": {"address": "MidTok" + "m" * 38, "symbol": "MIDX", "total_supply": "150000"}, "cost_usd": "1180", "buy_cost_usd": "1181", "price_usd": "300", "token_amount": "3.9", "is_open_or_close": 0, "timestamp": now() - 40 * j - 5, "quote_address": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"})
    for i in range(30):
        buy = i % 3 != 0
        acts.append({"tx_hash": "act%d" % i, "event_type": "buy" if buy else "sell", "token": {"address": sol_addr("GmDone", i % 20) if chain == "sol" else evm("hd", i % 12), "symbol": "DONE%d" % (i % 20)},
                     "cost_usd": 300 + i * 40, "buy_cost_usd": 0 if buy else 200 + i * 30, "price_usd": 0.0001, "token_amount": 100000, "timestamp": now() - 600 - i * 600, "launchpad_platform": "Pump.fun"})
    acts.append({"tx_hash": "tr", "event_type": "transferIn", "token": {"address": "x", "symbol": "AIR"}, "cost_usd": 0, "timestamp": now() - 99999})
    return {"activities": acts, "next": ""}

def handle(method, path, query, headers, body):
    """returns (status, payload, extra_headers) or None when the path is not a GMGN path"""
    proxied = path.startswith("/proxy/")
    if not path.startswith("/gmgn/") and not proxied: return None
    q = parse_qs(query)
    sub = path[len("/proxy"):] if proxied else path[len("/gmgn"):]
    if sub == "/__ban":
        STATE["ban_until"] = now() + int(q.get("seconds", ["4"])[0]); STATE["during_ban"] = 0
        return 200, {"ok": True, "until": STATE["ban_until"]}, {}
    if sub == "/__state":
        return 200, {"during_ban": STATE["during_ban"], "calls": len(STATE["calls"]), "recent": STATE["calls"][-40:], "keyed": STATE["keyed_paths"], "unkeyed": STATE["unkeyed"], "paths": STATE.get("paths", {}), "klines": STATE.get("klines", [])[-20:]}, {}
    if proxied and sub in ("/", "/health", "/__health"):  # v1.40: what server/gmgn_proxy.py answers; ok says a key is on the server (?nokey=1 plays a proxy without one)
        return 200, {"ok": not q.get("nokey"), "plan": "free", "routes": 13}, {}
    key = headers.get("X-APIKEY") or headers.get("x-apikey")
    STATE["calls"].append([time.time(), sub, bool(key)])
    STATE.setdefault("paths", {})[sub] = STATE.get("paths", {}).get(sub, 0) + 1
    if proxied:
        key = KEY  # a real proxy holds the key on the server and signs the request itself
        ts, cid = int(q.get("timestamp", [now()])[0]), "server-side-client-id-0000000000"
    if not key:
        STATE["unkeyed"] += 1
        return 401, {"code": 401, "error": "AUTH_INVALID", "message": "missing api key or client_id"}, {}
    if key != KEY:
        return 401, {"code": 401, "error": "AUTH_KEY_INVALID", "message": "invalid api key"}, {}
    if not proxied:
        ts = int(q.get("timestamp", ["0"])[0]); cid = q.get("client_id", [""])[0]
    if abs(ts - now()) > 5 or len(cid) < 30:
        return 401, {"code": 401, "error": "AUTH_INVALID", "message": "timestamp or client_id invalid"}, {}
    if STATE["ban_until"] > now():
        STATE["during_ban"] += 1
        return 429, {"code": 429, "error": "RATE_LIMIT_BANNED", "message": "rate limit banned", "reset_at": STATE["ban_until"]}, {"X-RateLimit-Reset": str(STATE["ban_until"])}
    chain = q.get("chain", ["sol"])[0]
    ok = lambda data: (200, {"code": 0, "data": data, "message": "success"}, {})
    if sub == "/v1/trenches" and method == "POST": return ok(trenches(chain))
    if sub == "/v1/market/rank": return ok(rank(q))
    if sub == "/v1/token/info":
        d = token_info(chain, q.get("address", [""])[0])
        return ok(d) if d else (404, {"code": 40400, "error": "TOKEN_NOT_FOUND", "message": "token not found"}, {})
    if sub == "/v1/token/security": return ok(security(chain, q.get("address", [""])[0]))
    if sub == "/v1/market/token_kline": return kline(chain, q)
    if sub == "/v1/market/token_top_holders": return ok(holders(chain, q.get("address", [""])[0]))
    if sub == "/v1/market/token_top_traders": return ok(traders(chain, q.get("address", [""])[0], q.get("tag", [""])[0]))
    if sub in ("/v1/user/smartmoney", "/v1/user/kol"): return ok(trades(chain, sub.split("/")[-1]))
    if sub == "/v1/user/wallet_stats":  # as the live API (22 Sep 2026): one wallet per request, a repeated parameter is read once, a comma list is refused
        addrs = q.get("wallet_address", []); period = q.get("period", ["7d"])[0]
        if not addrs or "," in addrs[0]: return 400, {"code": 40000301, "error": "INVALID_PARAM", "message": "invalid wallet address: " + ",".join(addrs)}, {}
        return ok(wallet_record(addrs[0], period))
    if sub == "/v1/user/wallet_profits" and method == "POST":  # the batch screen: the money of up to 100 wallets in one call
        b = body if isinstance(body, dict) else {}
        addrs = b.get("wallet_addresses") or []
        if not addrs: return 400, {"code": 400, "error": "INVALID_PARAM", "message": "missing wallet_addresses"}, {}
        period = b.get("period", "30d"); rows = []
        for a in addrs[:100]:
            r = wallet_record(a, period)
            rows.append({"wallet_address": a, "buy": r["buy"], "sell": r["sell"], "realized_profit": r["realized_profit"], "realized_profit_cost": str(r["total_cost"]), "total_cost": str(r["total_cost"]),
                         "unrealized_profit": str(r["unrealized_profit"]), "total_profit": str(float(r["realized_profit"]) + r["unrealized_profit"])})
        return ok({"list": rows})
    if sub == "/v1/user/wallet_activity": return ok(activity(chain, q.get("wallet_address", [""])[0]))
    return 404, {"code": 404, "error": "NOT_FOUND", "message": "not mocked: " + sub}, {}
