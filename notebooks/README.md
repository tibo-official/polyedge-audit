# Zero-Install Jupyter / Google Colab & Pure-Python Interactive Buyer Notebook Pack

Two self-contained, zero-dependency `nbformat v4.5` buyer notebooks (pure Python 3.9+ stdlib, with optional DuckDB & Polars acceleration cells) aligned with our live **v6.4 / README v6.1** stack that fetch live audited datasets from `https://tibo-official.github.io`, verify SHA-256 digests, reproduce every published benchmark, and emit router-verified `INQ-SELF-*` / `INQ-SIM-*` quote links and private-email drafts.

- **Snapshot UTC**: `2026-12-26T12:34:22Z`
- **Pinned Origin**: `https://tibo-official.github.io` (HTTPS port `443` only, redirect-hop origin pinning, max `5` hops, hard `2 MiB` read & decompression cap)
- **Zero Sensitive Identifiers, Channel Separation (V10-03) & Mailto Hygiene (V19-03)**: zero raw `0x` 40-hex wallet addresses, zero Google Ads `AR/CR` IDs, public GitHub Issue URLs explicitly promise public thread replies (never email-only delivery or private target lists), `mailto:` links target `tibo95271@gmail.com` with `subject` and `body` parameters only (zero `cc`/`bcc`), and custom B2B watchlists strictly emit private `mailto:` drafts.
- **Fail-Closed Remote Script Verification & Shell Hygiene (V16-01 / V14-01 / V14-03 / V14-04)**: every terminal Gist snippet runs inside a strict `( set -euo pipefail ... )` subshell, downloads with `curl -fsSL` into a fresh `mktemp -d` directory, verifies the exact live SHA-256 via `shasum -a 256 -c -` before executing `python3 -B`, quotes all shell variables (`"$VAR"`), and contains zero bare `<placeholder>` tokens.

## Included Notebooks

| Notebook | Cells (Stdlib / Optional) | SHA-256 (first 16) | Open in Colab (once published) |
|---|---:|---|---|
| `polymarket_slippage_and_fee_audit.ipynb` | `10` (`6` / `1`) | `2d7dcc27e05d3f1a` | `https://colab.research.google.com/github/tibo-official/polyedge-audit/blob/main/notebooks/polymarket_slippage_and_fee_audit.ipynb` |
| `b2b_hiring_x_google_ads_quadrants.ipynb` | `9` (`5` / `1`) | `f73a673f3c1b9c5f` | `https://colab.research.google.com/github/tibo-official/polyedge-audit/blob/main/notebooks/b2b_hiring_x_google_ads_quadrants.ipynb` |

## 10-Second Cloner Quickstart (`--match-file`), Live Release `v0.7.0` Demo Bundle, Offline Target Matcher, Stdlib SQL & Quote CLIs + Autonomous AI Buyer Agent Feed (v6.4 / README v6.1)

- **1-Command 10-Second Offline Cloner Quickstart (`scripts/try_in_10_seconds.py`, `--match-file`)**: [https://github.com/tibo-official/polyedge-audit/blob/main/scripts/try_in_10_seconds.py](https://github.com/tibo-official/polyedge-audit/blob/main/scripts/try_in_10_seconds.py) ([Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/scripts/try_in_10_seconds.py) · `295` lines · `21,025` bytes · SHA-256 `9e74b7eb0b2a4dda73eaa0fa20a76d5a23af5f27107224a0dc23218c8c63b6a9` · `0` network imports · `13` offline self-test checks) — verifies all `4` pinned sample CSVs (`927` rows), prints `3` empirical proof metrics (`8/15` Polymarket post-fee survivors, NegRisk conversions, `208/872` dual-signal B2B domains led by `close.com` `118.00x`), matches local `.txt`/`.csv`/`.jsonl` domain & `0x` wallet files via `--match-file` offline, and emits zero-wallet Issue / private `mailto:` quote links.
- **Live Free Demo Preview Bundle (GitHub Release `v0.7.0`)**: [https://github.com/tibo-official/polyedge-audit/releases/tag/v0.7.0](https://github.com/tibo-official/polyedge-audit/releases/tag/v0.7.0) · Direct download [`polyedge_demo_preview_bundle_v0.7.0.tar.gz`](https://github.com/tibo-official/polyedge-audit/releases/download/v0.7.0/polyedge_demo_preview_bundle_v0.7.0.tar.gz) (`4,660` bytes · SHA-256 `2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17` · `15` masked rows / `32` cols · `0` raw wallets · `8/8` offline `buyer_bundle_verifier` v`1.0.0` checks).
- **Zero-Clone 15-Second Buyer Fit & Quote-Link Router — Public Gist #18 (`try_tibo_buyer_fit.py`)**: [https://gist.github.com/tibo-official/71e140c87cfc23acb8daf3b025cb67a9](https://gist.github.com/tibo-official/71e140c87cfc23acb8daf3b025cb67a9) ([Raw](https://gist.githubusercontent.com/tibo-official/71e140c87cfc23acb8daf3b025cb67a9/raw/try_tibo_buyer_fit.py) · `44,982` bytes · SHA-256 `c8e2d428d78ad1d8cec0940f059ed24d37d3913af32a64d58478598f4dbe168a` · `34/34` offline checks) — verifies all 4 pinned CSVs (`927` rows) + 33 slices (`346` preview rows) via `--fetch-live`, prints cross-vertical proofs, and routes to the lowest-cost SKU (`$39`–`$149`).
- **In-Repo Zero-Dependency Target Matcher CLI (`scripts/match_my_targets.py`, live in `0c9c45e`)**: [https://github.com/tibo-official/polyedge-audit/blob/main/scripts/match_my_targets.py](https://github.com/tibo-official/polyedge-audit/blob/main/scripts/match_my_targets.py) ([Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/scripts/match_my_targets.py) · `158,761` bytes · SHA-256 `81033555740d102ab3d78f3ba99f448217117eda4126cab8b1961095b4e6c49e` · `0` network imports · `28` offline self-test checks across `872` B2B domains, `103` Polymarket preview profiles, and `8` rails; zero target leak on public GitHub Issues).
- **In-Repo Zero-Dependency Stdlib SQLite Buyer Query CLI (`scripts/run_stdlib_sql_queries.py`) & DuckDB/Polars Recipes (`docs/DUCKDB_POLARS_BUYER_QUERIES.md`)**: [https://github.com/tibo-official/polyedge-audit/blob/main/scripts/run_stdlib_sql_queries.py](https://github.com/tibo-official/polyedge-audit/blob/main/scripts/run_stdlib_sql_queries.py) ([Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/scripts/run_stdlib_sql_queries.py) · `30,362` bytes · SHA-256 `2089c27dbd3ee8d87c9f78aaf3d52fb2e8fd696a04d8c1c1a948192a1047a145` · `0` network imports · `11` offline self-test checks & `python3 scripts/run_stdlib_sql_queries.py --query all` across 8 empirical queries with V26-07 honest ROI-proxy columns over all 4 pinned CSVs and 33 slices); matching DuckDB & Polars recipes at [https://github.com/tibo-official/polyedge-audit/blob/main/docs/DUCKDB_POLARS_BUYER_QUERIES.md](https://github.com/tibo-official/polyedge-audit/blob/main/docs/DUCKDB_POLARS_BUYER_QUERIES.md) ([Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/docs/DUCKDB_POLARS_BUYER_QUERIES.md) · `29,435` bytes · SHA-256 `f61a9ccef8fc8b5da5722c3ff47d719a8aa754f403cad382bd45d2b3e6fc007f`).
- **Zero-Clone Stdlib SQLite Buyer Evaluator — Public Gist #15 (`query_tibo_samples_sql.py`)**: [https://gist.github.com/tibo-official/cc30853c178451ef4b33be47d58bf37d](https://gist.github.com/tibo-official/cc30853c178451ef4b33be47d58bf37d) ([Raw](https://gist.githubusercontent.com/tibo-official/cc30853c178451ef4b33be47d58bf37d/raw/query_tibo_samples_sql.py) · `43,019` bytes · SHA-256 `abeada59d2f97824f17eaa087408098889a1a3ac75f935a65efa5a07bfb7366f` · `36/36` offline checks) — run all 8 empirical SQLite queries directly over HTTPS via `python3 -B query_tibo_samples_sql.py --fetch-live --query all` (same-host redirect lock, `2 MiB` cap, SHA-256-pinned CSVs + 33-slice catalog) without cloning the repository.
- **B2B Dual-Blitzscaler & Ad-Efficiency Auditor — Public Gist #16 (`audit_b2b_blitzscaler_ad_efficiency.py`)**: [https://gist.github.com/tibo-official/e8511ce09366e0d1a81cf0c30becfc58](https://gist.github.com/tibo-official/e8511ce09366e0d1a81cf0c30becfc58) ([Raw](https://gist.githubusercontent.com/tibo-official/e8511ce09366e0d1a81cf0c30becfc58/raw/audit_b2b_blitzscaler_ad_efficiency.py) · `41,518` bytes · SHA-256 `737cb996a78b9d2fe1eeb0499d7379d0cedecf14e962c5aa8237ab2f701798d7` · `45/45` offline checks) — audits `63` dual-blitzscalers (`34` Ashby `69.97%` remote vs `29` Greenhouse `15.70%` remote) and `161` active advertisers at `>=20x` creative-to-role imbalance (`close.com` `118.00x` ATS-bound).
- **Polymarket Maker-Rebate & Two-Sided Inventory Illusion Auditor — Public Gist #17 (`audit_polymarket_maker_rebate_illusion.py`)**: [https://gist.github.com/tibo-official/586f30b31abfe182157b12db100531d1](https://gist.github.com/tibo-official/586f30b31abfe182157b12db100531d1) ([Raw](https://gist.githubusercontent.com/tibo-official/586f30b31abfe182157b12db100531d1/raw/audit_polymarket_maker_rebate_illusion.py) · `46,405` bytes · SHA-256 `f1cb289133a5e72d298f2f4b141ba1331ff5cac3ec541497aff9831b48942b69` · `47/47` offline checks) — proves `86.89%` (`106/122`) sample reward concentration in hybrid wallets, `89.47%` (`68/76`) sector preview trap rate, and `99.98%` of `2,000ms` latency bleed coming from traps.
- **In-Repo Zero-Dependency Quote & Verify CLI (`scripts/quote_and_verify.py`)**: [https://github.com/tibo-official/polyedge-audit/blob/main/scripts/quote_and_verify.py](https://github.com/tibo-official/polyedge-audit/blob/main/scripts/quote_and_verify.py) ([Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/scripts/quote_and_verify.py) · `103,324` bytes · SHA-256 `0d72559d4938e41c2466b98b78decc3f9624f9465265dd60669e22bd0629e6bf` · `0` network imports · `33` offline self-test checks across `5` SKUs, `33` slices, `8` rails, and `528` V10-03/V19-03 quote combinations).
- **12th Static Machine-Readable Feed for AI Buyer Agents (`/agent-procurement.json`)**: [https://tibo-official.github.io/agent-procurement.json](https://tibo-official.github.io/agent-procurement.json) (`tibo-agent-order-protocol/v1` v`1.2.0` · `106,123` bytes · `descriptor_sha256` `c5daab865786ef52e93181b78142d97cdae2d1278fffc1f35af1346b671ee9ab` · `5` SKUs, `33` slices, `8` rails, `264` deterministic penny-salted quotes, `528` claim combinations, and `3` tool schemas: `verify_sample_slice`, `compute_salted_quote`, `build_settlement_claim`).
- **Canonical AI Discovery Stack (v6.4)**: [`/llms.txt`](https://tibo-official.github.io/llms.txt) · [`/llms-full.txt`](https://tibo-official.github.io/llms-full.txt) · [`/ai-catalog.json`](https://tibo-official.github.io/ai-catalog.json) · [`/agent-procurement.json`](https://tibo-official.github.io/agent-procurement.json)

```bash
python3 scripts/try_in_10_seconds.py
python3 scripts/try_in_10_seconds.py --match-file targets.txt
python3 scripts/try_in_10_seconds.py --self-test
python3 scripts/match_my_targets.py --self-test
python3 scripts/match_my_targets.py match-domains --domains stripe.com,vercel.com
python3 scripts/match_my_targets.py match-polymarket --max-latency-ms 500
python3 scripts/run_stdlib_sql_queries.py --self-test
python3 scripts/run_stdlib_sql_queries.py --query all
python3 scripts/quote_and_verify.py --self-test
python3 scripts/quote_and_verify.py list-slices
python3 scripts/quote_and_verify.py quote --slice poly-audit-50:cohort:latency_2s_resilient --rail base-usdc --channel email
python3 scripts/quote_and_verify.py quote --slice b2b-intent-25:quadrant:stealth_hiring_zero_ads --rail base-usdc --channel email
```

### Verify Live GitHub Release `v0.7.0` Demo `.tar.gz` Offline (V16-01 Fail-Closed)

```bash
(
  set -euo pipefail
  WORKDIR="$(mktemp -d)"
  DEMO_TGZ="$WORKDIR/polyedge_demo_preview_bundle_v0.7.0.tar.gz"
  DEMO_SHA256="2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17"
  curl -fsSL "https://github.com/tibo-official/polyedge-audit/releases/download/v0.7.0/polyedge_demo_preview_bundle_v0.7.0.tar.gz" -o "$DEMO_TGZ"
  printf '%s  %s\n' "$DEMO_SHA256" "$DEMO_TGZ" | shasum -a 256 -c -
  VERIFIER_SCRIPT="$WORKDIR/verify_tibo_sample_or_bundle.py"
  VERIFIER_SHA256="f8e896602bed879df910fb4bfa68c5c22679641b03950d5e724e3e249d4faf4e"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/13991cbe6e2676798c55dd29042ff759/raw/verify_tibo_sample_or_bundle.py" -o "$VERIFIER_SCRIPT"
  printf '%s  %s\n' "$VERIFIER_SHA256" "$VERIFIER_SCRIPT" | shasum -a 256 -c -
  python3 -B "$VERIFIER_SCRIPT" verify-archive "$DEMO_TGZ" --expect-sku "POLY-AUDIT-50" --expect-sha256 "$DEMO_SHA256" --json
)
```

## All 10 Live Zero-Login Micro-Apps & Companion Docs

| # | Live Micro-App / Companion Doc | URL | Purpose |
|---:|---|---|---|
| **1** | **Storefront Explorer** (`/`) | [https://tibo-official.github.io/](https://tibo-official.github.io/) | Zero-login data storefront, audited KPIs, and pinned public CSV samples. |
| **2** | **Copy-Decay Simulator** (`/simulator/`) | [https://tibo-official.github.io/simulator/](https://tibo-official.github.io/simulator/) | Interactive 80-cell Polymarket 0ms-2,000ms execution-delay half-life & fee-flip simulator. |
| **3** | **B2B Stealth Radar** (`/b2b-radar/`) | [https://tibo-official.github.io/b2b-radar/](https://tibo-official.github.io/b2b-radar/) | Interactive 872-domain B2B ATS hiring x Field-14 Google Ads GTM quadrant explorer. |
| **4** | **Verify Before You Pay** (`/verify/`) | [https://tibo-official.github.io/verify/](https://tibo-official.github.io/verify/) | Browser bundle/sample SHA-256 verifier and 15-line live spot-checkers. |
| **5** | **Build-vs-Buy ROI** (`/compare/`) | [https://tibo-official.github.io/compare/](https://tibo-official.github.io/compare/) | DIY scraping cost & maintenance ROI modeler vs flat-price verified packs. |
| **6** | **Open Schema & DDL** (`/schema/`) | [https://tibo-official.github.io/schema/](https://tibo-official.github.io/schema/) | DuckDB, PostgreSQL, Pandas, Polars, and JSON Schema contracts for all 5 SKUs. |
| **7** | **Self-Serve Checkout** (`/checkout/`) | [https://tibo-official.github.io/checkout/](https://tibo-official.github.io/checkout/) | All 33 pre-packaged preview slices (346 rows) with INQ-SELF-* CRC-32 tickets. |
| **8** | **Procurement FAQ** (`/faq/`) | [https://tibo-official.github.io/faq/](https://tibo-official.github.io/faq/) | Zero-KYC 8-rail / 5-chain settlement, exact-cents salt, and offline verification FAQ. |
| **9** | **Quote Estimator** (`/estimator/`) | [https://tibo-official.github.io/estimator/](https://tibo-official.github.io/estimator/) | Custom scope & USD list-price estimator across 5 SKUs, 4 cohort tiers, 2 cadences, and 8 rails. |
| **10** | **Cloner Cookbook** (`/cookbook/`) | [https://tibo-official.github.io/cookbook/](https://tibo-official.github.io/cookbook/) | Interactive 5-minute terminal cookbook with SHA-256-pinned Gist #5-#18 & 33-slice recipes. |
| **CLI #0** | **10-Second Offline Cloner Quickstart (`scripts/try_in_10_seconds.py`)** | [GitHub](https://github.com/tibo-official/polyedge-audit/blob/main/scripts/try_in_10_seconds.py) · [Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/scripts/try_in_10_seconds.py) | Zero-dependency stdlib CLI (`295` lines, `21,025` B, `13` self-tests): verifies 4 pinned CSVs (`927` rows), `--match-file` local target matching, prints 3 proofs & quote links. |
| **Release `v0.7.0`** | **Live Free Demo Preview `.tar.gz` Bundle (`polyedge_demo_preview_bundle_v0.7.0.tar.gz`)** | [Release `v0.7.0`](https://github.com/tibo-official/polyedge-audit/releases/tag/v0.7.0) · [Download `.tar.gz`](https://github.com/tibo-official/polyedge-audit/releases/download/v0.7.0/polyedge_demo_preview_bundle_v0.7.0.tar.gz) | `4,660` B, SHA-256 `2b5706e3d0c271fb`, `15` rows / `32` cols, `0` raw wallets, `8/8` offline `buyer_bundle_verifier` checks. |
| **CLI #1** | **In-Repo Offline Target Matcher CLI (`scripts/match_my_targets.py`, `0c9c45e`)** | [GitHub](https://github.com/tibo-official/polyedge-audit/blob/main/scripts/match_my_targets.py) · [Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/scripts/match_my_targets.py) | Zero-network-import stdlib CLI (`28` self-tests): `match-domains`, `match-polymarket`, and `--self-test`. |
| **CLI #2** | **In-Repo Offline Quote & Verify CLI (`scripts/quote_and_verify.py`)** | [GitHub](https://github.com/tibo-official/polyedge-audit/blob/main/scripts/quote_and_verify.py) · [Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/scripts/quote_and_verify.py) | Zero-dependency stdlib CLI (`33` self-tests): `--self-test`, `list-slices`, `verify-local`, and `quote`. |
| **CLI #3** | **In-Repo Stdlib SQLite Buyer Queries CLI (`scripts/run_stdlib_sql_queries.py`)** | [GitHub](https://github.com/tibo-official/polyedge-audit/blob/main/scripts/run_stdlib_sql_queries.py) · [Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/scripts/run_stdlib_sql_queries.py) | Zero-dependency stdlib `sqlite3` CLI (`11` self-tests): `--query all` across 8 empirical queries & 33 slices. |
| **Feed #12** | **AI Buyer Agent Procurement Descriptor (`/agent-procurement.json`)** | [https://tibo-official.github.io/agent-procurement.json](https://tibo-official.github.io/agent-procurement.json) | `tibo-agent-order-protocol/v1` x402/MCP feed: `264` penny-salted quotes & `528` claims across `8` rails. |
| **Doc** | **5-Minute Cloner CLI Cookbook (`docs/CLONER_5MIN_COOKBOOK.md`)** | [GitHub](https://github.com/tibo-official/polyedge-audit/blob/main/docs/CLONER_5MIN_COOKBOOK.md) · [Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/docs/CLONER_5MIN_COOKBOOK.md) | 4-recipe 300s terminal guide covering all 4 sample CSVs, 33 slices, and SHA-256-pinned Gists `#5`–`#18`. |
| **Doc** | **DuckDB & Polars Buyer Queries (`docs/DUCKDB_POLARS_BUYER_QUERIES.md`)** | [GitHub](https://github.com/tibo-official/polyedge-audit/blob/main/docs/DUCKDB_POLARS_BUYER_QUERIES.md) · [Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/docs/DUCKDB_POLARS_BUYER_QUERIES.md) | Column-for-column DuckDB v1.0+ & Polars v1.0+ parity for all 8 queries in `scripts/run_stdlib_sql_queries.py` & Gist `#15`. |
| **Doc** | **Paid Bundle Anatomy Walkthrough (`docs/PAID_BUNDLE_ANATOMY.md`)** | [GitHub](https://github.com/tibo-official/polyedge-audit/blob/main/docs/PAID_BUNDLE_ANATOMY.md) | Exact 5-file `.tar.gz` delivery envelope and 8 fail-closed offline verification checks. |

## All 18 Live Runnable Public Gists (`#1`–`#18`, Stdlib Python 3.9+)

| # | Gist & Script | Bytes | Pinned SHA-256 (16-hex) | Self-Test |
|---:|---|---:|---|---:|
| **#1** | [Polymarket 2-Tier Word-Boundary Sector Classifier](https://gist.github.com/tibo-official/4512c0ee13a391d9e200e0d3cd75f686) · [`polymarket_word_boundary_classifier.py`](https://gist.githubusercontent.com/tibo-official/4512c0ee13a391d9e200e0d3cd75f686/raw/polymarket_word_boundary_classifier.py) | `48,464` | `6d8b324e099296d7` | deterministic CLI |
| **#2** | [Polymarket Maker-Rebate Mirage & Copy-Latency Decay Filter](https://gist.github.com/tibo-official/241deb26a9296a2129154d6aa8ab54fd) · [`polymarket_maker_rebate_mirage_filter.py`](https://gist.githubusercontent.com/tibo-official/241deb26a9296a2129154d6aa8ab54fd/raw/polymarket_maker_rebate_mirage_filter.py) | `17,506` | `e9d885bce1485a9b` | deterministic CLI |
| **#3** | [Multi-ATS 33.3x Incremental Delta Poller](https://gist.github.com/tibo-official/75ab24846ce8d27a481a8af49814c977) · [`multi_ats_33x_delta_poller.py`](https://gist.githubusercontent.com/tibo-official/75ab24846ce8d27a481a8af49814c977/raw/multi_ats_33x_delta_poller.py) | `21,263` | `eea87e349f2265fa` | deterministic CLI |
| **#4** | [Google Ads Transparency RPC Field-14 Domain Binder](https://gist.github.com/tibo-official/a6328ec6f3ea69205a4522b9c159a73c) · [`google_ads_field14_domain_binder.py`](https://gist.githubusercontent.com/tibo-official/a6328ec6f3ea69205a4522b9c159a73c/raw/google_ads_field14_domain_binder.py) | `16,962` | `4f534830c03470b0` | deterministic CLI |
| **#5** | [Polymarket 80-Cell Execution-Delay & Fee-Flip Reproducer CLI](https://gist.github.com/tibo-official/0a343c8bba98c93d6e6ade47aa81044f) · [`reproduce_polymarket_decay.py`](https://gist.githubusercontent.com/tibo-official/0a343c8bba98c93d6e6ade47aa81044f/raw/reproduce_polymarket_decay.py) | `111,914` | `75453bbbfd32c755` | `48-check` |
| **#6** | [Pre-Purchase CSV Sample & Paid .tar.gz Bundle Checksum Verifier CLI](https://gist.github.com/tibo-official/13991cbe6e2676798c55dd29042ff759) · [`verify_tibo_sample_or_bundle.py`](https://gist.githubusercontent.com/tibo-official/13991cbe6e2676798c55dd29042ff759/raw/verify_tibo_sample_or_bundle.py) | `290,301` | `f8e896602bed879d` | `56-check` |
| **#7** | [872-Domain B2B ATS Hiring x Google Ads RPC Quadrant Explorer CLI](https://gist.github.com/tibo-official/e7c08ac7c05326ce2a2e78b96aa6d03d) · [`query_b2b_intent_quadrants.py`](https://gist.githubusercontent.com/tibo-official/e7c08ac7c05326ce2a2e78b96aa6d03d/raw/query_b2b_intent_quadrants.py) | `183,147` | `c813097970af16b1` | `59-check` |
| **#8** | [ATS Platform Hiring Velocity & Paid-Search Overlap Benchmark CLI](https://gist.github.com/tibo-official/0df665aa8f1d24114ab6ad8bb2d71109) · [`benchmark_ats_hiring_signals.py`](https://gist.githubusercontent.com/tibo-official/0df665aa8f1d24114ab6ad8bb2d71109/raw/benchmark_ats_hiring_signals.py) | `179,183` | `9aea4ba847048bed` | `58-check` |
| **#9** | [Google Ads Transparency Creative Density vs Active Engineering Hiring CLI](https://gist.github.com/tibo-official/596669ff84cecf1ad56b161143359648) · [`audit_b2b_google_ads_signals.py`](https://gist.githubusercontent.com/tibo-official/596669ff84cecf1ad56b161143359648/raw/audit_b2b_google_ads_signals.py) | `186,447` | `12043abd4523cd89` | `60-check` |
| **#10** | [Polymarket Copy-Trade Slippage Decay & Specialist-vs-Generalist Sector Bleed CLI](https://gist.github.com/tibo-official/4bc7f5d6ea177d836e025b6079950c03) · [`audit_polymarket_sector_bleed.py`](https://gist.githubusercontent.com/tibo-official/4bc7f5d6ea177d836e025b6079950c03/raw/audit_polymarket_sector_bleed.py) | `180,015` | `2abdd17f1e77e2d2` | `65-check` |
| **#11** | [Polymarket Quarter-Kelly Bankroll Sizing & Drawdown Ruin Auditor CLI](https://gist.github.com/tibo-official/71c573082017b0738a98cdd9f61525e2) · [`audit_polymarket_kelly_drawdown.py`](https://gist.githubusercontent.com/tibo-official/71c573082017b0738a98cdd9f61525e2/raw/audit_polymarket_kelly_drawdown.py) | `178,340` | `82da33bf1de62592` | `67-check` |
| **#12** | [B2B Engineering-vs-GTM Hiring Ratio & Zero-Ad Stealth Builder Auditor CLI](https://gist.github.com/tibo-official/19481e11d47856992ff1066d5de55a19) · [`audit_b2b_eng_to_gtm_velocity.py`](https://gist.githubusercontent.com/tibo-official/19481e11d47856992ff1066d5de55a19/raw/audit_b2b_eng_to_gtm_velocity.py) | `213,981` | `09497f1929536534` | `62-check` |
| **#13** | [Polymarket NegRisk Multi-Outcome Arb Fee-Drag & Conservation Auditor CLI](https://gist.github.com/tibo-official/f960335da353b442250e1385792b7e0c) · [`audit_polymarket_negrisk_fee_drag.py`](https://gist.githubusercontent.com/tibo-official/f960335da353b442250e1385792b7e0c/raw/audit_polymarket_negrisk_fee_drag.py) | `195,723` | `7d8ff188284d5a64` | `71-check` |
| **#14** | [B2B Stealth ABM Domain Matcher & Hiring/Ad Signal Audit CLI](https://gist.github.com/tibo-official/b71aa812a6b9e15db003c57dfca9543a) · [`match_b2b_abm_stealth_signals.py`](https://gist.githubusercontent.com/tibo-official/b71aa812a6b9e15db003c57dfca9543a/raw/match_b2b_abm_stealth_signals.py) | `243,998` | `770192c1dec8aff6` | `71-check` |
| **#15** | [Zero-Clone Buyer SQLite Evaluator CLI (8 Empirical Queries over 4 Sample CSVs & 33 Slices)](https://gist.github.com/tibo-official/cc30853c178451ef4b33be47d58bf37d) · [`query_tibo_samples_sql.py`](https://gist.githubusercontent.com/tibo-official/cc30853c178451ef4b33be47d58bf37d/raw/query_tibo_samples_sql.py) | `43,019` | `abeada59d2f97824` | `36-check` |
| **#16** | [B2B Dual-Blitzscaler & Creative-to-Role Ad-Efficiency Audit CLI](https://gist.github.com/tibo-official/e8511ce09366e0d1a81cf0c30becfc58) · [`audit_b2b_blitzscaler_ad_efficiency.py`](https://gist.githubusercontent.com/tibo-official/e8511ce09366e0d1a81cf0c30becfc58/raw/audit_b2b_blitzscaler_ad_efficiency.py) | `41,518` | `737cb996a78b9d2f` | `45-check` |
| **#17** | [Polymarket Maker-Rebate & Two-Sided Inventory Copy-Trade Illusion Audit CLI](https://gist.github.com/tibo-official/586f30b31abfe182157b12db100531d1) · [`audit_polymarket_maker_rebate_illusion.py`](https://gist.githubusercontent.com/tibo-official/586f30b31abfe182157b12db100531d1/raw/audit_polymarket_maker_rebate_illusion.py) | `46,405` | `f1cb289133a5e72d` | `47-check` |
| **#18** | [Zero-Clone 15-Second Buyer Fit & Quote-Link Router CLI (Cross-Vertical Proofs & Lowest-Cost SKU Routing)](https://gist.github.com/tibo-official/71e140c87cfc23acb8daf3b025cb67a9) · [`try_tibo_buyer_fit.py`](https://gist.githubusercontent.com/tibo-official/71e140c87cfc23acb8daf3b025cb67a9/raw/try_tibo_buyer_fit.py) | `44,982` | `c8e2d428d78ad1d8` | `34-check` |

### Pre-Execution SHA-256 Verified CLI Self-Tests (Gists `#5`–`#18` · V16-01 / V14-01 / V14-03 / V14-04)

```bash
(
  set -euo pipefail
  WORKDIR="$(mktemp -d)"

  # Gist #5: reproduce_polymarket_decay.py (48-check offline self-test)
  SCRIPT_PATH="$WORKDIR/reproduce_polymarket_decay.py"
  EXPECTED_SHA256="75453bbbfd32c7551dd0126b2ca062fb29c9a759f0524ea59c0203ef5b34f6b3"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/0a343c8bba98c93d6e6ade47aa81044f/raw/reproduce_polymarket_decay.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json

  # Gist #6: verify_tibo_sample_or_bundle.py (56-check offline self-test)
  SCRIPT_PATH="$WORKDIR/verify_tibo_sample_or_bundle.py"
  EXPECTED_SHA256="f8e896602bed879df910fb4bfa68c5c22679641b03950d5e724e3e249d4faf4e"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/13991cbe6e2676798c55dd29042ff759/raw/verify_tibo_sample_or_bundle.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" self-test --json

  # Gist #7: query_b2b_intent_quadrants.py (59-check offline self-test)
  SCRIPT_PATH="$WORKDIR/query_b2b_intent_quadrants.py"
  EXPECTED_SHA256="c813097970af16b166944856f2055b11e78354854898ee3c6e780582f6c51548"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/e7c08ac7c05326ce2a2e78b96aa6d03d/raw/query_b2b_intent_quadrants.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json

  # Gist #8: benchmark_ats_hiring_signals.py (58-check offline self-test)
  SCRIPT_PATH="$WORKDIR/benchmark_ats_hiring_signals.py"
  EXPECTED_SHA256="9aea4ba847048bed8d6de53688e74eaff8702e0b8941cace699ed71beec5caef"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/0df665aa8f1d24114ab6ad8bb2d71109/raw/benchmark_ats_hiring_signals.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json

  # Gist #9: audit_b2b_google_ads_signals.py (60-check offline self-test)
  SCRIPT_PATH="$WORKDIR/audit_b2b_google_ads_signals.py"
  EXPECTED_SHA256="12043abd4523cd8952a25861a6d7fb9104972f1af0897d3aa5374515f3cdb0d9"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/596669ff84cecf1ad56b161143359648/raw/audit_b2b_google_ads_signals.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json

  # Gist #10: audit_polymarket_sector_bleed.py (65-check offline self-test)
  SCRIPT_PATH="$WORKDIR/audit_polymarket_sector_bleed.py"
  EXPECTED_SHA256="2abdd17f1e77e2d212e0f9cc059a5fc6f1979a00b6df521440a9727f626add16"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/4bc7f5d6ea177d836e025b6079950c03/raw/audit_polymarket_sector_bleed.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json

  # Gist #11: audit_polymarket_kelly_drawdown.py (67-check offline self-test)
  SCRIPT_PATH="$WORKDIR/audit_polymarket_kelly_drawdown.py"
  EXPECTED_SHA256="82da33bf1de62592516f44d60e5a31d26c68d4545cdd8b2545c20e44eaf9d4f2"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/71c573082017b0738a98cdd9f61525e2/raw/audit_polymarket_kelly_drawdown.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json

  # Gist #12: audit_b2b_eng_to_gtm_velocity.py (62-check offline self-test)
  SCRIPT_PATH="$WORKDIR/audit_b2b_eng_to_gtm_velocity.py"
  EXPECTED_SHA256="09497f19295365343481e31a58ecea457021ea01d8521e973b0c31b187bcbcb9"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/19481e11d47856992ff1066d5de55a19/raw/audit_b2b_eng_to_gtm_velocity.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json

  # Gist #13: audit_polymarket_negrisk_fee_drag.py (71-check offline self-test)
  SCRIPT_PATH="$WORKDIR/audit_polymarket_negrisk_fee_drag.py"
  EXPECTED_SHA256="7d8ff188284d5a648c1eba05d84d425ee29bff4a7beb6f27ea4970c6d6b0d2f7"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/f960335da353b442250e1385792b7e0c/raw/audit_polymarket_negrisk_fee_drag.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json

  # Gist #14: match_b2b_abm_stealth_signals.py (71-check offline self-test)
  SCRIPT_PATH="$WORKDIR/match_b2b_abm_stealth_signals.py"
  EXPECTED_SHA256="770192c1dec8aff6d5360d36fe03441d5e113c3ebc15f5118fa2ef8b260c208d"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/b71aa812a6b9e15db003c57dfca9543a/raw/match_b2b_abm_stealth_signals.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json

  # Gist #15: query_tibo_samples_sql.py (36-check offline self-test)
  SCRIPT_PATH="$WORKDIR/query_tibo_samples_sql.py"
  EXPECTED_SHA256="abeada59d2f97824f17eaa087408098889a1a3ac75f935a65efa5a07bfb7366f"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/cc30853c178451ef4b33be47d58bf37d/raw/query_tibo_samples_sql.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json
  # Optional zero-clone live 8-query SQLite run: python3 -B "$SCRIPT_PATH" --fetch-live --query all

  # Gist #16: audit_b2b_blitzscaler_ad_efficiency.py (45-check offline self-test)
  SCRIPT_PATH="$WORKDIR/audit_b2b_blitzscaler_ad_efficiency.py"
  EXPECTED_SHA256="737cb996a78b9d2fe1eeb0499d7379d0cedecf14e962c5aa8237ab2f701798d7"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/e8511ce09366e0d1a81cf0c30becfc58/raw/audit_b2b_blitzscaler_ad_efficiency.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json
  # Optional zero-clone live B2B dual-blitzscaler & ad-efficiency audit: python3 -B "$SCRIPT_PATH" --fetch-live

  # Gist #17: audit_polymarket_maker_rebate_illusion.py (47-check offline self-test)
  SCRIPT_PATH="$WORKDIR/audit_polymarket_maker_rebate_illusion.py"
  EXPECTED_SHA256="f1cb289133a5e72d298f2f4b141ba1331ff5cac3ec541497aff9831b48942b69"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/586f30b31abfe182157b12db100531d1/raw/audit_polymarket_maker_rebate_illusion.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json
  # Optional zero-clone live Polymarket maker-rebate & two-sided illusion audit: python3 -B "$SCRIPT_PATH" --fetch-live

  # Gist #18: try_tibo_buyer_fit.py (34-check offline self-test)
  SCRIPT_PATH="$WORKDIR/try_tibo_buyer_fit.py"
  EXPECTED_SHA256="c8e2d428d78ad1d8cec0940f059ed24d37d3913af32a64d58478598f4dbe168a"
  curl -fsSL "https://gist.githubusercontent.com/tibo-official/71e140c87cfc23acb8daf3b025cb67a9/raw/try_tibo_buyer_fit.py" -o "$SCRIPT_PATH"
  printf '%s  %s\n' "$EXPECTED_SHA256" "$SCRIPT_PATH" | shasum -a 256 -c -
  python3 -B "$SCRIPT_PATH" --self-test --json
  # Optional zero-clone 15-second cross-vertical buyer-fit & SKU router: python3 -B "$SCRIPT_PATH" --fetch-live --use-case auto
)
```

## Verified Headline Benchmarks

### 1. Polymarket Slippage & Fee-Illusion Audit (`polymarket_slippage_and_fee_audit.ipynb`)

- **Sports vs Crypto Top-200 at `2,000ms`**: Sports holds **`75.97%`** (`98/129`) of all `2,000ms` survivors (`6.84%` of `1,433` Sports wallets), while Crypto Top-200 (`#1-#200`) collapses to **`0.40%`** (`1/249`) vs **`4.22%`** (`22/521`, `22.0x` more) at `#201+`.
- **Taker Fee-Illusion Flip Rate**: **`26.88%`** (`154/573` pre-fee winners flip negative post-fee; Crypto `34.72%`, Crypto Top-200 `47.06%`, Sports `22.76%`).
- **Maker-Rebate Dependence & Privacy Suppression**: **`14.99%`** (`1,531/10,216`) rebate-dependent wallets; **`54/80`** cells USD-suppressed (`48` primary `<3` + `6` complementary; `26` published).
- **Sample CSV Audit & Gist #17 Maker-Rebate Trap Check**: `poly-audit-50-sample.csv` (`15` masked rows: `10` `copy_eligible=true` vs `5` disqualified traps) splits into `4` clean directional wallets (`+$1,102,778.75` post-fee), `5` maker-rebate/two-sided hybrid wallets capturing `106/122` (`86.89%`) of sample rewards, `2` fee-illusion flips (`+$2,717.44` -> `-$6,025.43`), and `2` disqualified two-sided market makers (`$158.61M` reported volume).

### 2. B2B Hiring x Google Ads Quadrants (`b2b_hiring_x_google_ads_quadrants.ipynb`)

- **Verified Universe**: **`872`** verified / **`871`** publicly listed corporate domains (`1` privacy-withheld), **`13,598`** open roles (`4,161` remote = `30.60%`) across `412` strict-v4 ATS boards (`275` Ashby, `107` Greenhouse, `21` Lever, `9` Workday), and **`13,253`** Google Ads RPC Field-`14` creatives (`454` active / `768` probed).
- **`BLITZSCALING`** (`dual_blitzscaler`): `208` companies, `9,414` open roles, `6,194` Field-14 ads (`stripe.com`, `databricks.com`, `anthropic.com`).
- **`STEALTH_BUILD`** (`stealth_hiring_zero_ads`): `100` companies, `789` open roles, `0` verified ads (`87/100 = 87.00%` on Ashby; `adaptyvbio.com`, `versemedical.com`, `akidolabs.com`).
- **`CASH_COW_ADS`** (`paid_ads_no_ats`): `246` verified / `245` listed companies, `0` bound ATS roles, `7,059` verified Field-14 ads (`ironcladapp.com`, `juicebox.ai`, `legora.com`, `posthog.com`, `usepylon.com`, `vanta.com`).
- **Gist #16 Dual-Blitzscaler & Ad-Efficiency Check**: `161` active advertisers exceed `20.0x` creative-to-role imbalance and `23` ATS-bound domains exceed `10.0x` (`close.com` #1 at `118.00x` = `118` creatives / `1` role); `63` dual-blitzscalers (`>=15` roles & `>=25` ads; `7,069` roles, `28.94%` remote, `2,979` ads) split `34` Ashby (`69.97%` remote) vs `29` Greenhouse (`15.70%` remote).

## Pinned Dataset SHA-256 Digests

| Dataset | Live Pinned URL | Bytes | SHA-256 |
|---|---|---:|---|
| `decay-cohorts.json` | `https://tibo-official.github.io/simulator/decay-cohorts.json` | `136,481` | `37ba47fb40f38d4f9874a31f91d10f1d6137df214fe5e6d046236de7cac50754` |
| `poly-audit-50-sample.csv` | `https://tibo-official.github.io/samples/poly-audit-50-sample.csv` | `4,236` | `92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d` |
| `b2b-radar-index.json` | `https://tibo-official.github.io/b2b-radar/b2b-radar-index.json` | `94,935` | `3be78e0d860abf487fafa6ce076df8d28892ac3c6c3fac010f9befd7f00150a6` |
| `b2b-verified-coverage.csv` | `https://tibo-official.github.io/samples/b2b-verified-coverage.csv` | `42,776` | `df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7` |

## Build & Offline Dual-Python Verification

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -W error build_buyer_notebooks.py --build
PYTHONDONTWRITEBYTECODE=1 python3 -B -W error build_buyer_notebooks.py --verify --json
```

`--verify` parses both `.ipynb` files strictly (rejecting `NaN`/`Infinity`), executes every stdlib Python code cell in-process against our local checked-in JSON/CSV files under both Python 3.12 and Python 3.9, verifies every emitted `INQ-SELF-*` and `INQ-SIM-*` ticket against `autopilot_deep_router.ticket_gate()`, removes any `__pycache__`, and runs `release_shield scan`.
