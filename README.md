# polyedge-audit

A small, read-only Python CLI for auditing public Polymarket data:

- Screen leaderboard wallets for `SPLIT` / `MERGE` / `CONVERSION` arbitrage noise, two-sided market-making, and sub-180s scalping.
- Walk a live CLOB L2 orderbook for `$500` and `$2,000` notional to compute VWAP, depth slippage, and the CLOB V2 dynamic taker fee.
- Print machine-readable JSON so results can be checked or fed into your own research scripts.

It is read-only by design. It never signs transactions, places orders, or requests authentication tokens or credentials. All data comes from unauthenticated public HTTPS `GET` endpoints on Polymarket's Data API v2, CLOB `/book`, and Gamma market metadata APIs.

## Installation

Requires Python 3.9+ (standard library only, zero external dependencies).

```bash
pip install .
```

Or run directly from the repository without installing:

```bash
python3 -m polyedge_audit.cli --help
```

## Commands

```bash
polyedge-audit --help

# Audit one wallet's recent activity (cursor-paginated via Data API v2)
polyedge-audit audit-wallet \
  --wallet 0xad5353afe30c2da57709e2704ef3ccdcf67eef24 \
  --limit 100 \
  --time-period month \
  --max-pages 10 \
  --anonymize-handles

# Audit any Data API v2 leaderboard board (day/week/month/all x PNL/VOLUME)
polyedge-audit audit-leaderboard \
  --time-period month \
  --sort-by PNL \
  --limit 10 \
  --activity-limit 100 \
  --max-pages 10 \
  --anonymize-handles

# Audit volume leaders over the past week (VOL is also accepted as a CLI alias for VOLUME)
polyedge-audit audit-leaderboard --time-period week --sort-by VOLUME --limit 25 --max-pages 10

# Walk a live CLOB orderbook for $500 and $2,000 notional
polyedge-audit probe-book --token-id 671823201227746892826170778506691485442439428322156528097239570937112690689 --side BUY

# Offline deterministic bundle verification (clean-room isolated mode, Python 3.9+ stdlib only)
python3 -I verify_report.py
python3 -I verify_report.py --all
python3 -I verify_report.py --bundle reports/polymarket-top200-audit
```

### v0.2.0 Multi-board & Data API v2 cursor pagination flags

- `--time-period {day,week,month,all}` (default `month`): selects the Data API v2 leaderboard window on `audit-leaderboard` and `audit-wallet`.
- `--sort-by {PNL,VOLUME}` (default `PNL`): selects the Data API v2 leaderboard ranking metric on `audit-leaderboard` (`VOL` is accepted as a CLI alias and normalized to `VOLUME` on the wire).
- `--max-pages` (default `10`): bounds Data API v2 cursor pagination (`next_cursor` while `pagination.has_more` is true; `offset=` is never sent).
- `--anonymize-handles`: replaces reported `user_name` fields with sequential `trader_001`, `trader_002`, ... labels in rank order (`trader_001` on `audit-wallet`).

All commands print JSON by default (`--json`, explicit) or a human-readable summary with `--text`, and include a `sampled_at_utc` field (`audit-leaderboard` also reports `time_period` and `sort_by`). The two orderbook probes use `vwap_500` and `vwap_2000` keys.

### `--with-copy-decay`: post-fee net edge, rebate dependency & 100ms / 500ms / 2s copy latency

Optional on `audit-wallet` and `audit-leaderboard`. Without the flag, output is unchanged.

```bash
# JSON: attaches "copy_decay" (audit-wallet) or reports[i].copy_decay + copy_decay_summary (audit-leaderboard)
polyedge-audit audit-wallet --wallet <0x-wallet> --with-copy-decay --json

# Human-readable "Copy-Latency & Post-Fee Survival (100ms / 500ms / 2s)" block;
# optionally feed a live book's depth slippage (probe-book depth_slippage_pct x 100) as bps
polyedge-audit audit-wallet --wallet <0x-wallet> --with-copy-decay --text --copy-slippage-bps 30
```

Computed by `polyedge_audit/latency_decay.py` (stdlib only, exact `Decimal` math, `allow_nan=False` JSON) on the **realized basis** (closed conditions only; open positions are counted, never marked to market; `SPLIT`/`MERGE`/`CONVERSION` conditions are excluded):

| Field | Meaning |
|---|---|
| `headline_pre_fee_pnl_usd` | Realized trading PnL + reward/rebate income, before fees |
| `post_fee_net_pnl_usd`, `post_fee_roi_pct` | Headline minus CLOB V2 taker-fee drag `rate * (1 - price) ** exponent` (fills labelled `MAKER` pay 0) |
| `fee_illusion_flag` | `true` when headline PnL `> 0` but post-fee PnL `<= 0` |
| `taker_alpha_net_pnl_usd` | Post-fee PnL with all rebates/rewards stripped (what a copier can actually capture) |
| `maker_rebate_dependency_score` / `maker_rebate_dependent` | `0.7 x` maker-rebate share of positive income `+ 0.3 x` maker-fill share (or two-sided condition ratio when fills are unlabelled), in `[0, 1]`; dependent at `>= 0.5`. Separates rebate/MM farmers from directional takers |
| `copy_decay_curve.copy_pnl_{100,500,2000}ms_usd` | Follower replicates every closed BUY as a taker, entering at `price * (1 + (slippage_bps + k * sqrt(delay_ms / 1000)) / 10_000)`; rebates are not copyable. Always `100ms >= 500ms >= 2000ms` |
| `edge_half_life_ms` | Smallest delay at which copy PnL falls to half its 0 ms value (`0` = no copyable edge, `null` = not reached within 1 h) |
| `survives_500ms`, `survives_2000ms` | Copy PnL still `> 0` at that delay |

`k` (bps per sqrt-second) is the median positive same-token BUY refill drift observed in the wallet's own tape when at least 5 refills within 60 s exist (`drift_source: "observed_same_token_refills"`), otherwise a documented `15` bps prior (`"default_prior"`). Fees are held at the whale's reference price so the curve isolates latency cost. This is a screening model, not a fill simulator.

**Need this for thousands of wallets?** Precomputed **10,216-wallet** deep packs (32 core audit columns + 20 deep metrics: post-fee net edge, maker-rebate vs taker alpha, 100ms/500ms/2s copy-latency decay, `/v2/activity` USDC-weighted sector HHI, wash flags) ship as `POLY-AUDIT-50` — `$49` flat, settled in USDC/USDT on 5 chains (Base, Polygon, Arbitrum, Solana, Tron). Check any `0x00`..`0xff` wallet prefix bucket or `820` verified B2B domains (`359` Ashby/Greenhouse/Lever/Workday ATS boards + `768` Ads domains) in the zero-input [live static explorer](https://tibo-official.github.io/#explorer), or request a free 15-row preview and locked quote via the [1-click Sample & Quote Issue Form](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml).

## What the checks mean

### Wallet eligibility screen

`score_wallet_eligibility` reads up to the requested number of recent activity events and takes an optional 30-day leaderboard row (fetched automatically by both `audit-wallet` and `audit-leaderboard`). Non-trading reward/rebate/yield events (`REWARD`, `MAKER_REBATE`, `TAKER_REBATE`, `YIELD`, `REFERRAL_REWARD`) are tracked in `reward_events` and excluded from the `arb_noise_ratio` denominator. A wallet is marked `copy_eligible = true` only if it passes all of these checks:

| Check | Default threshold |
|---|---|
| Directional `TRADE` events | at least 5 |
| `(SPLIT + MERGE + CONVERSION) / non-reward events` | at most 10% |
| Two-sided condition ratio | below 25% |
| Median hold time | at least 180 seconds |
| Closed non-MM positions (`closed_positions_n`) | at least 10 |
| Observed directional edge (`historical_directional_edge_pct`) | at least 0.5% |

A condition is counted as two-sided when it trades more than one outcome token or both buys and sells within a 4-hour window. `estimated_directional_win_rate` and `historical_directional_edge_pct` are computed only from observed closed non-MM conditions (`SELL` or `REDEEM` exits) when `closed_positions_n >= 10` (`estimate_status = "observed"`), with edge shrunk toward zero and clamped to `[-25%, +25%]` (`edge_capped = true` when the clamp is hit). When `closed_positions_n < 10`, both fields are `null` (`estimate_status = "insufficient_sample"`), no prior or leaderboard fallback is fabricated, and the wallet fails closed (`copy_eligible = false`).

### Orderbook normalization, VWAP, and fees

Raw CLOB `/book` responses on the sampled markets delivered `asks` in descending price order and `bids` in ascending order. The normalizer drops `size <= 0`, merges duplicate price ticks, sorts asks ascending (`asks[0] == best_ask`) and bids descending (`bids[0] == best_bid`), then walks levels for the requested notional.

The CLOB V2 dynamic taker fee is calculated as:

```text
fee_fraction_of_notional = feeRate * ((1 - vwap_price) ** exponent)
```

`feeRate` and `exponent` come from Gamma `feeSchedule` when present, with category fallbacks. The deprecated `/fee-rate` `base_fee` flag is ignored. Fees are gated on Gamma `feesEnabled`.

## Live sample: 2026-12-16

These are point-in-time results from the public APIs on 2026-12-16 (UTC). Live orderbooks and leaderboard activity move, so rerunning the commands later will produce different numbers. No values below are extrapolated or edited.

### Leaderboard audit

Sampled `2026-12-16T15:00:43Z` to `2026-12-16T15:01:11Z` UTC (100 recent activity events per wallet). Leaderboard endpoint latency: `1046.0 ms`. Raw observable counts from that historical snapshot are preserved below without re-running or fabricating `closed_positions_n`; note that `Arb noise` in this 2026-12-16 snapshot used all 100 sampled events as the denominator (prior to reward-event exclusion and prior to the `closed_positions_n >= 10` fail-closed gate). Top 10 by 30-day PnL:

| Rank | Wallet | Name | 30d PnL (USD) | TRADE | SPLIT / MERGE / CONVERSION | Arb noise | Two-sided |
|---:|---|---|---:|---:|---|---:|---:|
| 1 | `0xad5353afe30c2da57709e2704ef3ccdcf67eef24` | `trader_001` | 5,227,479.24 | 74 | 0 / 25 / 0 | 25.0% | 7.84% |
| 2 | `0xeaab5847277e54bac3b3c63d4306f08208fdb786` | `trader_002` | 3,007,755.26 | 0 | 0 / 86 / 13 | 99.0% | 0.0% |
| 3 | `0x2c335066fe58fe9237c3d3dc7b275c2a034a0563` | `trader_003` | 2,901,041.92 | 86 | 0 / 0 / 0 | 0.0% | 8.33% |
| 4 | `0x6ac5bb06a9eb05641fd5e82640268b92f3ab4b6e` | `trader_004` | 2,753,782.13 | 68 | 6 / 2 / 0 | 8.0% | 0.0% |
| 5 | `0x629c2844d5c0e36774a67fe10dcd43ca31a76c01` | `trader_005` | 1,922,864.38 | 74 | 0 / 0 / 1 | 1.0% | 23.08% |
| 6 | `0xcb8deb73fbdd20b366d51c91e6e2c80365368d08` | `trader_006` | 1,620,430.53 | 86 | 7 / 0 / 7 | 14.0% | 0.0% |
| 7 | `0xe40ecff63ec661d218a86c048186ac83389a9770` | `trader_007` | 1,378,268.11 | 96 | 0 / 0 / 0 | 0.0% | 0.0% |
| 8 | `0x58b3380f71bd6c706dd398a5e60bde55fa3a653c` | `trader_008` | 1,308,164.28 | 94 | 0 / 0 / 0 | 0.0% | 4.0% |
| 9 | `0x1a5c09d9a082aaf2a543b1fc7bce36c41dd8a375` | `trader_009` | 1,271,086.15 | 89 | 0 / 0 / 0 | 0.0% | 33.33% |
| 10 | `0x56280cd4cf8f902b3971338ddb04038e9dbfabbc` | `trader_010` | 1,238,742.82 | 5 | 0 / 0 / 0 | 0.0% | 0.0% |

In that raw snapshot, 4 of the top 10 wallets tripped structural noise rules (2 for arb noise, 1 for arb noise plus zero directional trades, 1 for two-sided market-making). Under the current CLI, wallets must also show at least 10 closed non-MM positions (`closed_positions_n >= 10`) in the sampled window before win rate or edge is reported.

### Orderbook probes

Sampled `2026-12-16T15:01:14Z` and `2026-12-16T15:01:22Z` UTC.

| Market slug | Sampled (UTC) | Best bid / ask | Ask depth (USD) | Notional | Levels | VWAP | Depth slippage | Fee rate | Taker fee | Total vs top |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `dota2-z10-synaps-2026-12-16` | 15:01:14 | 0.46 / 0.47 | 98,211.08 | $500 | 4 | 0.484704 | 3.1286% | 0.05 | 2.5765% | 5.7051% |
| `dota2-z10-synaps-2026-12-16` | 15:01:14 | 0.46 / 0.47 | 98,211.08 | $2,000 | 7 | 0.507326 | 7.9416% | 0.05 | 2.4634% | 10.4050% |
| `spl-sha-neo-2026-12-16-total-2pt5` | 15:01:22 | 0.52 / 0.53 | 119,511.58 | $500 | 2 | 0.539892 | 1.8664% | 0.05 | 2.3005% | 4.1669% |
| `spl-sha-neo-2026-12-16-total-2pt5` | 15:01:22 | 0.52 / 0.53 | 119,511.58 | $2,000 | 3 | 0.542476 | 2.3540% | 0.05 | 2.2876% | 4.6416% |

Token IDs:

- `dota2-z10-synaps-2026-12-16`: `671823201227746892826170778506691485442439428322156528097239570937112690689`
- `spl-sha-neo-2026-12-16-total-2pt5`: `888430335486857405656079254394626148311162513398171724729584799677140697089`

Both raw books on that snapshot had `raw_asks_descending_trap: true` and `raw_bids_ascending_note: true`. Example `vwap_500` object for the Dota 2 market:

```json
{
  "side": "BUY",
  "target_usd": 500.0,
  "filled_usd": 500.0,
  "unfilled_usd": 0.0,
  "fully_filled": true,
  "shares_executed": 1031.5566,
  "levels_walked": 4,
  "top_of_book_price": 0.47,
  "vwap_price": 0.484704,
  "depth_slippage_pct": 3.1286,
  "fee": {
    "fees_enabled": true,
    "effective_fee_rate": 0.05,
    "exponent": 1,
    "reference_price": 0.484704,
    "taker_fee_pct": 2.5765,
    "taker_fee_bps": 257.65,
    "taker_fee_usd": 12.882391,
    "fee_source": "gamma_schedule"
  },
  "total_friction_vs_top_pct": 5.7051
}
```

## Multi-board & active-tape cross-section: 2026-12-26 (10,216 distinct wallets)

On `2026-12-26T12:34:22Z` (UTC), we expanded the deterministic audit + copy-latency decay + `/v2/activity` sector-HHI run to **10,216** distinct Polymarket wallets across multi-page slices of all 8 Data API v2 leaderboards (`day`/`week`/`month`/`all` × `PNL`/`VOLUME`), 7 sector leaderboards, and recent active CLOB market participants:

- **977 / 10,216 (9.56%)** passed chronological share-conservation cleanly (`conservation_unknown_ratio <= 0.20`).
- **169 / 10,216 (1.65%)** passed all 6 directional copy-eligibility checks.
- **129 / 10,216 (1.26%)** remained net-profitable at **2,000 ms (2 s)** follower copy latency after conservative taker-fee drag and wash exclusion:
  - Crowded front page (`#1–#200`, `1,149` wallets): **24** 2s-resilient wallets (`2.09%`).
  - Less-crowded `#201+` & active-market discovery pool (`9,067` wallets): **105** 2s-resilient wallets (**4.38×** more 2s-resilient directional wallets outside the top 200).
- **Sector specialization & HHI (`2,837` `/v2/activity`-classified wallets (`3,210` enriched across `29,965` indexed conditions)):** **`sports`** holds **98 / 1,054 (`9.30%`)** 2s-resilient survivors (median post-fee ROI `+11.41%`, median `sector_hhi = 1.0`, rebate-dependent `7.78%`) vs **`crypto`** **23 / 640 (`3.59%`)** (`-0.79%` median post-fee ROI, `12.50%` rebate-dependent) and **`politics`** **3 / 289 (`1.04%`)** (`26.64%` rebate-dependent). Single-sector specialists account for **99.2%** of classified 2s survivors (`multi_sector`: `1 / 52`).
- **Structural traps flagged across the 10,216-wallet cross-section:** **1,531** maker-rebate-dependent wallets (`14.99%`), **154** post-fee illusions (positive pre-fee PnL turning `<= $0` after fees), and **121** two-sided rapid-flip wash anomalies.

Earlier `2,020`-wallet `#1–#600` leaderboard sub-slice per-board breakdown (wallets can appear on more than one board):

| Board (`time_period:sort_by`) | Wallets audited | Conservation clean | Copy-eligible |
|---|---:|---:|---:|
| `day:PNL` | 802 | 73 | 33 |
| `day:VOLUME` | 666 | 86 | 22 |
| `week:PNL` | 551 | 41 | 23 |
| `week:VOLUME` | 553 | 79 | 16 |
| `month:PNL` | 529 | 37 | 16 |
| `month:VOLUME` | 539 | 65 | 16 |
| `all:PNL` | 472 | 40 | 11 |
| `all:VOLUME` | 479 | 40 | 9 |

## Tests

```bash
python3 -W error -m unittest discover -s tests -v
python3 -I verify_report.py --all
```

The suite is offline and uses only the standard library; it does not call Polymarket endpoints.

## Limitations

- Each wallet audit inspects only the most recent 100 activity events by default (`--limit` / `--activity-limit`). This tool is a screening filter, not a backtest, complete wallet history, or investment advice.
- `estimated_directional_win_rate` and `historical_directional_edge_pct` output `null` (`estimate_status: "insufficient_sample"`) whenever `closed_positions_n < 10`, and the wallet fails closed (`copy_eligible: false`).
- When `closed_positions_n >= 10`, `historical_directional_edge_pct` uses realized `SELL`/`REDEEM` payouts and is capped at `±25%` (`edge_capped: true` when triggered). Unredeemed open losing positions are not marked-to-market in this CLI.
- Orderbook results are a snapshot of a live book and can change between the HTTP request and any actual order.
- Fee metadata comes from Gamma responses; if metadata is missing the CLI falls back to category defaults. Public endpoints may rate-limit or change schemas without notice.

## License

MIT. See `LICENSE`.

## Fixed-Scope Read-Only Data Packs & Free 15-Row Samples

Fixed-price read-only data packs are delivered as a 5-file `.tar.gz` archive (`data.csv`, `data.jsonl`, `summary.json`, `METHODOLOGY.md`, `SHA256SUMS.txt`) built strictly from public unauthenticated endpoints:

| SKU | Price | Scope & Schema | Live Public Sample |
|---|---:|---|---|
| `POLY-AUDIT-50` | `$49` | Up to 50 Polymarket wallets (`32-col` core or `52-col` Deep Edition CSV + JSONL) | [`poly-audit-50-sample.csv`](https://tibo-official.github.io/samples/poly-audit-50-sample.csv) |
| `ATS-SNAPSHOT-25` | `$39` | Up to 25 company job boards (`15-col` CSV + JSONL) | [`ats-snapshot-25-sample.csv`](https://tibo-official.github.io/samples/ats-snapshot-25-sample.csv) |
| `ADS-RADAR-25` | `$59` | Up to 25 Google Ads Transparency domains (`13-col` CSV + JSONL) | [`ads-radar-25-sample.csv`](https://tibo-official.github.io/samples/ads-radar-25-sample.csv) |

- **Zero-input Instant Preview Explorer (256-bucket wallet prefix & 792 B2B domain lookup):** [tibo-official.github.io/#explorer](https://tibo-official.github.io/#explorer)
- **Verified B2B domain coverage & sample index:** [`b2b-verified-coverage.csv`](https://tibo-official.github.io/samples/b2b-verified-coverage.csv) · [tibo-official.github.io/#samples](https://tibo-official.github.io/#samples)
- **Request a free 15-row sanitized preview & locked quote (1-click form):** [Open Sample & Quote Request Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml)
- **Private scope submission (email):** `tibo95271@gmail.com` (point-to-point non-custodial USDC/USDT settlement instructions are sent privately per quote ID; static receive addresses are never posted publicly).

<!-- PUBLIC-REPORTS-START -->
## Public reports (zero-dependency recompute bundles)

| Report | Live page | Bundle in this repo |
|---|---|---|
| `polymarket-top200-audit` | https://tibo-official.github.io/reports/polymarket-top200-audit/ | [`reports/polymarket-top200-audit/`](reports/polymarket-top200-audit/) |
| `ai-saas-signals-2026q4` | https://tibo-official.github.io/reports/ai-saas-signals-2026q4/ | [`reports/ai-saas-signals-2026q4/`](reports/ai-saas-signals-2026q4/) |

Verify offline with the Python 3.9+ standard library only (no network, no `pip install`):

```bash
cd reports/polymarket-top200-audit && python3 -I recompute.py
cd ../ai-saas-signals-2026q4 && python3 -I recompute.py
```

Each run checks every file against `SHA256SUMS.txt`, recomputes the expected CSV/JSON outputs from the raw
snapshots and prints `{"ok": true, "diff_count": 0, ...}`; changing any single byte of any file exits non-zero.
<!-- PUBLIC-REPORTS-END -->
