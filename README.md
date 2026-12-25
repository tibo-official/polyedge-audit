# polyedge-audit

A small, read-only Python CLI for auditing public Polymarket data:

- Screen leaderboard wallets for `SPLIT` / `MERGE` / `CONVERSION` arbitrage noise, two-sided market-making, and sub-180s scalping.
- Walk a live CLOB L2 orderbook for `$500` and `$2,000` notional to compute VWAP, depth slippage, and the CLOB V2 dynamic taker fee.
- Print machine-readable JSON so results can be checked or fed into your own research scripts.

It is read-only by design. It never signs transactions, places orders, requests API keys, or touches private keys. All data comes from unauthenticated public `GET` requests to Polymarket's Data API v2, CLOB `/book`, and Gamma market metadata endpoints.

## Installation

Requires Python 3.10+.

```bash
pip install .
```

Or run directly from the repository without installing:

```bash
python -m polyedge_audit.cli --help
```

## Commands

```bash
polyedge-audit --help

# Audit one wallet's recent activity
polyedge-audit audit-wallet --wallet 0xad5353afe30c2da57709e2704ef3ccdcf67eef24 --limit 100

# Audit the current 30-day PnL leaderboard
polyedge-audit audit-leaderboard --limit 10

# Walk a live CLOB orderbook for $500 and $2,000 notional
polyedge-audit probe-book --token-id 671823201227746892826170778506691485442439428322156528097239570937112690689 --side BUY
```

All commands print JSON and include a `sampled_at_utc` field. The two orderbook probes use `vwap_500` and `vwap_2000` keys.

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
| 1 | `0xad5353afe30c2da57709e2704ef3ccdcf67eef24` | xtxpleasecallme | 5,227,479.24 | 74 | 0 / 25 / 0 | 25.0% | 7.84% |
| 2 | `0xeaab5847277e54bac3b3c63d4306f08208fdb786` | `0xEaab...-1795660926723` | 3,007,755.26 | 0 | 0 / 86 / 13 | 99.0% | 0.0% |
| 3 | `0x2c335066fe58fe9237c3d3dc7b275c2a034a0563` | `0x2c33...-1759935795465` | 2,901,041.92 | 86 | 0 / 0 / 0 | 0.0% | 8.33% |
| 4 | `0x6ac5bb06a9eb05641fd5e82640268b92f3ab4b6e` | Robloxlegend2008 | 2,753,782.13 | 68 | 6 / 2 / 0 | 8.0% | 0.0% |
| 5 | `0x629c2844d5c0e36774a67fe10dcd43ca31a76c01` | CoffeeDespiser | 1,922,864.38 | 74 | 0 / 0 / 1 | 1.0% | 23.08% |
| 6 | `0xcb8deb73fbdd20b366d51c91e6e2c80365368d08` | pleaseletmealone | 1,620,430.53 | 86 | 7 / 0 / 7 | 14.0% | 0.0% |
| 7 | `0xe40ecff63ec661d218a86c048186ac83389a9770` | lllllllIlll | 1,378,268.11 | 96 | 0 / 0 / 0 | 0.0% | 0.0% |
| 8 | `0x58b3380f71bd6c706dd398a5e60bde55fa3a653c` | timetowander | 1,308,164.28 | 94 | 0 / 0 / 0 | 0.0% | 4.0% |
| 9 | `0x1a5c09d9a082aaf2a543b1fc7bce36c41dd8a375` | `0x1a5c...-1774116788380` | 1,271,086.15 | 89 | 0 / 0 / 0 | 0.0% | 33.33% |
| 10 | `0x56280cd4cf8f902b3971338ddb04038e9dbfabbc` | Po1yamory | 1,238,742.82 | 5 | 0 / 0 / 0 | 0.0% | 0.0% |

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

## Tests

```bash
python -m unittest discover -s tests -v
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

## Custom Read-Only Audits

Custom read-only Polymarket wallet/orderbook audits and tailored data scripts are available, settled in USDC on Polygon or Base.
Open a GitHub issue to discuss scope and requirements.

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
