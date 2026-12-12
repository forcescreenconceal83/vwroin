<div align="center">

# 🚀 Deploy your own

**The page is one static file. The server side is optional and takes one command.**

[1. The page](#1-the-page-on-cloudflare-pages) · [2. The server side](#2-the-server-side-optional) · [3. Updates](#3-updates) · [4. When something is off](#4-when-something-is-off)

</div>

<br>

```mermaid
flowchart LR
  classDef me fill:#0f0c1b,stroke:#ccff00,color:#efebfb
  classDef cf fill:#0f0c1b,stroke:#6ef6ff,color:#efebfb
  classDef srv fill:#0f0c1b,stroke:#9945ff,color:#efebfb

  A["src/ + build.py"]:::me -->|"python3 build.py"| B["index.html + _headers"]:::me
  B -->|"upload"| P["Cloudflare Pages<br/>your-domain.com"]:::cf
  S["Ubuntu server<br/>sudo bash server/install.sh"]:::srv -->|"Cloudflare Tunnel"| T["bot.your-domain.com<br/>api.your-domain.com"]:::cf
```

What you need:

| | For the page | For the server side |
| --- | --- | --- |
| A domain on Cloudflare (the free plan is enough) | ✓ | ✓ |
| Python 3.8 or newer on your computer | ✓ | |
| An Ubuntu 22.04 or 24.04 server, 1 GB of memory is enough | | ✓ |
| A [GMGN](https://gmgn.ai) OpenAPI key | | optional |
| Your own Solana RPC address (a free Helius or QuickNode plan) | | optional |

<br>

## 1. The page on Cloudflare Pages

**Make it yours.** Three lines in `src/app_core.js`:

```js
var SITE = { domain: 'your-domain.com' };            // the domain the site is served from
links: { x: 'https://x.com/your_account' },          // the project's X account in the header and the footer
refs: { gmgn: '', axiom: '', photon: '' },           // referral codes in the trade links: yours, or empty
```

`SITE.domain` decides how the page behaves:

| On your domain | Anywhere else (a file, localhost, a preview) |
| --- | --- |
| The portal and the Phantom gate open the terminal | No gate (`?gate=phantom` turns it on for a test) |
| The setup cards (GMGN source, own nodes) are hidden; `?setup=1` shows them to you | Shown |
| Address parameters that name a data server (`?api=`, `?calls=`, `?gmgn=` …) are ignored | Honoured |
| The calls, the ranking and the known traders come from `bot.your-domain.com` | The same, when `SITE.domain` is set; leave it empty for public sources only |

**Build it and put it in a folder:**

```bash
python3 build.py
mkdir -p site
cp dist/trenchlight_feed.html site/index.html
cp cloudflare/_headers site/
```

**Upload it.** In the Cloudflare dashboard: **Workers & Pages → Create → Pages → Upload assets**, name the project, drag the `site` folder in and deploy. Or from a terminal:

```bash
npx wrangler pages deploy site --project-name your-project
```

Then, in the Pages project, **Custom domains → Set up a custom domain** and give it your domain. Every later upload replaces the page within a minute.

> [!NOTE]
> The BTC Machine, Course, Poly Smart, Trading bot and Valley tabs are windows into a partner's terminal and a separate game, which are not part of this repository. On a deployment of your own they have nothing to show: remove their buttons from the tab strip at the top of `src/body.html` (`data-tab="btc"`, `"course"`, `"bot"`, `"poly"`, `"valley"`) and build again.

<br>

## 2. The server side (optional)

Without a server the page still runs: every visitor's browser reads the chains by itself and makes its own calls. The server adds what everyone shares:

- **the call journal**: the same calls for every visitor, made by the engine around the clock;
- **the Smart Tracking ranking** and **the registry of known traders**, built once for everyone;
- **GMGN for every visitor**, through one key that stays on the server.

On a fresh Ubuntu server, as a user with `sudo`:

```bash
git clone https://github.com/shmidtqq65/chameleonscope
sudo bash chameleonscope/server/install.sh
```

It asks four things, each one optional (Enter skips it): the site's address, a GMGN API key (the typing is hidden), your own Solana RPC address, and the Cloudflare Tunnel command. Then it sets up:

| Service | Port | What it does |
| --- | --- | --- |
| `chameleon-feed` | 8790 | The data service (`server/feed/`): the page's own engine, headless in Node 22. `/calls.json`, `/board.json`, `/known.json` |
| `chameleon-gmgn` | 8788 | The GMGN proxy (`server/gmgn_proxy.py`), when there is a key: read routes only, every answer cached, one rate budget, 90 requests a minute per visitor |
| `cloudflared` | | The Cloudflare Tunnel, when you paste its command |

Both services listen on `127.0.0.1` only, start on boot and restart on failure. A server under 2.5 GB of memory with no swap gets 2 GB of swap, once.

**The tunnel.** In Cloudflare: **Networking → Tunnels → Create a tunnel** (older dashboards: **Zero Trust → Networks → Tunnels**), choose Cloudflared, and copy the one-line command it shows with a long token at the end (`sudo cloudflared service install eyJ…`). Paste it when the script asks: the script installs cloudflared itself, takes the token out of the line and runs the tunnel as a service.

**Two routes.** In your tunnel, **Routes → Add route → Published application** (older dashboards: **Public Hostname**), point two names of your domain at this server:

| Hostname | Service |
| --- | --- |
| `bot.your-domain.com` | `http://localhost:8790` |
| `api.your-domain.com` | `http://localhost:8788` |

**Check it:**

```bash
curl -s http://127.0.0.1:8790/health                  # on the server: "ok": true, how many tokens and calls
curl -s https://bot.your-domain.com/calls.json | head -c 300
```

On your site, the header shows **GMGN live** once the page has found the proxy.

**Settings** live in `/etc/chameleon/site.env`, readable by its owner only. Edit them with `sudo nano /etc/chameleon/site.env`, then `sudo systemctl restart chameleon-feed chameleon-gmgn`.

| Setting | What it is |
| --- | --- |
| `CHAMELEON_URL` | The site's address, `https://your-domain.com` |
| `GMGN_API_KEY`, `GMGN_PLAN` | The GMGN key and its plan: `free`, `plus` or `pro` (the rate budget follows it) |
| `GMGN_PROXY` | Set by the installer: the data service reads GMGN through the proxy, one budget for both |
| `ALLOWED_ORIGIN` | Set by the installer: the only site whose browsers the proxy answers |
| `SOL_RPC`, `HOOD_RPC` | Your own Solana and Robinhood Chain nodes (else the public ones) |
| `FEED_RPC_RPS` | Requests a second to `SOL_RPC` at most (4), so the node keeps room for anything else |
| `FEED_BOARD_EVERY` | Minutes between two builds of the Smart Tracking ranking (20; 0 = never) |
| `FEED_LAUNCHPADS` | `all` (every Solana launchpad the lists carry) or `pump` (pump.fun only) |
| `GMGN_PER_IP_MINUTE` | Requests a minute per visitor to the proxy (90) |

<br>

## 3. Updates

```bash
cd chameleonscope && git pull
sudo bash server/install.sh        # keeps every answer and site.env, refreshes and restarts the services
```

Then build the page again and upload it (part 1). The journal of calls survives a restart: the engine keeps it in `server/feed/engine_cache.json`.

<br>

## 4. When something is off

| What you see | What to do |
| --- | --- |
| The calls strip is empty right after the first start | Normal: the engine needs its first cycles, and a call needs a graduation that clears every rule. `/health` shows `booted` and the number of tokens it watches |
| `site feed: did not start` | The installer prints the last lines of the log. Follow it live: `journalctl -u chameleon-feed -f` |
| `another service has this port` in the log | Something else holds 8790: stop it, or give the data service another port with `FEED_PORT` (and the route the same port) |
| The header says **GMGN paused** | The plan's rate budget is spent for a moment. Check that `GMGN_PLAN` matches your key's plan |
| The page still shows an old version | Look at the version and build time in **Data sources**; reload with Cmd+Shift+R (Ctrl+Shift+R) |
| The page on your domain shows the setup cards | Set `SITE.domain` to that exact domain and build again |


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
