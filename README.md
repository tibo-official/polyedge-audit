# polyedge-audit

Find out if a Polymarket wallet is actually worth copying (after fees, order-book slippage and your real copy delay) with a read-only, zero-dependency Python CLI.

```bash
git clone https://github.com/tibo-official/polyedge-audit.git && cd polyedge-audit
python3 -m polyedge_audit.cli audit-leaderboard --limit 5
```

Needs only the Python 3.9+ standard library. No `pip install`, no API keys, no wallet connect. It sends public `GET` requests and never signs or places orders. Output is JSON.

What it checks:

- **Wallet screen (`polyedge_audit/eligibility.py`):** flags `SPLIT` / `MERGE` / `CONVERSION` arbitrage noise, two-sided market making and sub-180s scalping. Thin samples fail closed (`copy_eligible = false`) instead of getting a guessed edge. The benchmark also fails closed on any wallet whose cash flows don't conserve (for example, unresolved neg-risk `CONVERSION` events).
- **Execution cost (`polyedge_audit/orderbook.py`):** walks the live CLOB L2 book for `$500` / `$2,000` to get VWAP, depth slippage and the CLOB V2 dynamic taker fee.
- **Copy-delay survival (`polyedge_audit/latency_decay.py`):** replays post-fee copy PnL at `0` / `100` / `500` / `2,000` ms delay, so you can see which wallets still have an edge after 2 seconds.

See it on real data in the [reproducible 200-wallet benchmark](https://tibo-official.github.io/reports/polymarket-top200-audit/), or paste your own list into the in-browser [Release Inspector](https://tibo-official.github.io/release-inspector/).

---

## V1 + Protocol V2 wallet ledger & maker-rebate batch packs (one-off USDC/USDT)

Since Polymarket retired Data API v1 (`2026-11-02`) and rolled out **Protocol V2** (`2026-11-23` → `12-02`), wallets split across V1 (`CTF Exchange` `0xE111…996B` / `Neg Risk CTF Exchange` `0xe222…0F59` on Conditional Tokens) and V2 (`ExchangeV3` `0xe333…00Aa` on `PositionManager` `0x006F…9fEF` + `Router` / `AutoRedeemer`) are undercounted by V1-only indexers, while summing `/v2/positions` drops already-redeemed winners.

- **Reproducible 3-wallet sample & stdlib verifier (Polygon block `99,896,864`, `2026-12-29T13:27:09Z`):** [`samples/v2-ledger-reconciliation/`](https://github.com/tibo-official/polyedge-audit/tree/main/samples/v2-ledger-reconciliation) (`CSV` + `JSON` + `python3 -B reproduce_samples.py`).
- **SKU-A — V1+V2 migration-safe wallet ledger & `/v2/positions` reconciliation pack (Parquet + CSV + JSON):** **`$49 USDC`** (`<=25` wallets, one-off) · **`$149 USDC`** (`<=250` wallets, includes 30-day daily refresh). Covers V1 CTF + V2 `PositionManager`/`Router`/`ExchangeV3` + `NegRisk` splits/merges/conversions/redemptions + separate `pUSD` maker-rebate column, stamped with cutoff block height and backed by a **30-day free re-run guarantee** if Polymarket updates contracts again.
- **SKU-B — Maker fee & `$200,000` weighted-volume (`wV`) rebate tier audit:** **`$29 USDC`** (automated wallet report) · **`$99 USDC`** (full category fee, markout & on-chain `pUSD` rebate payout reconciliation).
- **Settlement:** Multi-chain `USDC` / `USDT` (Polygon, Base, Arbitrum, Solana, Tron), no subscription required. Request a **free 3-wallet custom diff sample first** below before paying anything.

## Get a free 3-wallet / 10-row custom sample ($0 upfront)

Send us 3-20 Polymarket wallets (for V1+V2 ledger reconciliation or maker-rebate audit) or market slugs. We send back a verified sample **first**, and you decide afterwards whether you want the full batch export.

- **GitHub (2 fields, about 10 seconds):** [open a free sample request](https://github.com/tibo-official/polyedge-audit/issues/new?template=00-free-10-row-sample.yml). Issues are public, so use email for private wallet lists.
- **Private email (no GitHub account needed):** [tibo95271@gmail.com](mailto:tibo95271@gmail.com?subject=Free%20V1%2BV2%20wallet%20reconciliation%20sample&body=Wallets%20%283-20%2C%20one%200x...%20address%20per%20line%29%3A%0A%0A%0AScope%3A%20SKU-A%20V1%2BV2%20wallet%20ledger%20%28%2449%2F%24149%20USDC%29%20%7C%20SKU-B%20Maker%20rebate%20%26%20fee%20audit%20%28%2429%2F%2499%20USDC%29%0A)

## More commands

```bash
python3 -m polyedge_audit.cli --help
python3 -m polyedge_audit.cli audit-wallet --wallet "<PUBLIC_POLYMARKET_ADDRESS>" --limit 100
python3 -m polyedge_audit.cli probe-book --token-id "<CLOB_TOKEN_ID>" --side BUY
python3 -m unittest discover -s tests
```

## Benchmark at a glance

The [200-wallet benchmark](https://tibo-official.github.io/reports/polymarket-top200-audit/) (snapshot `2026-12-25T12:29:19Z`) found that of the top 200 leaderboard wallets, only 14 had cash flows that conserved and only 8 passed every copy-eligibility screen. It failed closed 512 `CONVERSION` events. A `$500` market buy across 30 active books cost a median 364.94 bps of slippage against the best ask. You can recompute it offline: `cd reports/polymarket-top200-audit && python3 recompute.py`.

## Verify the v0.9.2 release

[Release `v0.9.2`](https://github.com/tibo-official/polyedge-audit/releases/tag/v0.9.2) is a free offline bundle (`polyedge_buyer_quickstart_bundle_v0.9.2.tar.gz`, 181,066 bytes). Check its hash before you run anything in it:

```bash
(
  set -euo pipefail
  dir="$(mktemp -d)"; trap 'rm -rf "$dir"' EXIT; cd "$dir"
  base="https://github.com/tibo-official/polyedge-audit/releases/download/v0.9.2"
  curl -fsSL "$base/polyedge_buyer_quickstart_bundle_v0.9.2.tar.gz" -o "polyedge_buyer_quickstart_bundle_v0.9.2.tar.gz"
  curl -fsSL "$base/SHA256SUMS.txt" -o "SHA256SUMS.txt"
  printf '%s  %s\n' "bb45f0973184c730d3adb0a315cbaed7f8c6972ee05f43b6948195bcfb9e59d2" "polyedge_buyer_quickstart_bundle_v0.9.2.tar.gz" | shasum -a 256 -c -
  shasum -a 256 -c "SHA256SUMS.txt"
  mkdir bundle && tar -xzf "polyedge_buyer_quickstart_bundle_v0.9.2.tar.gz" -C bundle && cd bundle
  shasum -a 256 -c "SHA256SUMS.txt"
  python3 -B try_in_10_seconds.py --self-test
)
```

## Browser tools (no install, no login)

| Tool | What it does |
| --- | --- |
| [Release Inspector](https://tibo-official.github.io/release-inspector/) | Paste wallets, markets or domains and match them client-side |
| [Copy-delay simulator](https://tibo-official.github.io/simulator/) | Compare wallet PnL at 0 / 100 / 500 / 2,000 ms copy delay |
| [Sample explorer](https://tibo-official.github.io/) | Filter and download sanitized sample rows |
| [Verify before you pay](https://tibo-official.github.io/verify/) | Column dictionaries and offline spot-check scripts |
| [Quote estimator](https://tibo-official.github.io/estimator/) | Rough price for a custom scope |
| [FAQ](https://tibo-official.github.io/faq/) | Payment, delivery and privacy questions |

## License

MIT. See `LICENSE`. These are read-only research tools, not investment advice.
