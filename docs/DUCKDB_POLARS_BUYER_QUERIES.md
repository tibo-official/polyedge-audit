# DuckDB SQL & Polars Buyer Evaluation Queries (`polyedge-audit` Public Samples)

> **Zero-login local evaluation pack for quants and B2B data engineers.**
> Reproduces all **8** empirical buyer evaluation queries across the **4** SHA-256-pinned public sample CSVs (`samples/*.csv`) and the **33**-slice checkout catalog (`checkout/sample-slices.json`, snapshot `2026-12-26T12:34:22Z`, `346` preview rows).
> Every command below runs from the root of a `polyedge-audit` checkout (`samples/`, `checkout/`, `scripts/` side by side). Every shell snippet runs inside a **V16-01 fail-closed `( set -euo pipefail; ... )`** subshell and pins exact byte-for-byte SHA-256 digests before touching any CSV.
> DuckDB and Polars outputs return the **same column names, column order and row ranking** as `scripts/run_stdlib_sql_queries.py` for Q1..Q8; the Polars block asserts complete rows across every column against the stdlib JSON (numerics within `1e-6`) before printing. Q6 `sample_formats` is a deterministic ascending, comma-joined distinct list in all three engines.
> **Zero-Wallet Conversion Loop (`V27-02`)**: Export zero-wallet buyer scope JSON offline via `scripts/try_in_10_seconds.py --emit-order-json` or `scripts/match_my_targets.py --emit-order-json`, inspect the free [GitHub Release `v0.7.0`](https://github.com/tibo-official/polyedge-audit/releases/tag/v0.7.0) demo `.tar.gz` (`4,660` bytes) in one fail-closed SQL command, or evaluate zero-clone via live Public Gists `#18` (`71e140c8`), `#19` (`ab821460`), and `#20` (`13f9fbc071c698f33c4d5b93cc28fce5`). Zero raw `0x` wallet strings or static treasury addresses appear anywhere in this pack.

## 1. Pinned Sample Artifacts (`snapshot_utc = 2026-12-26T12:34:22Z`)

| File (relative to `polyedge-audit` root) | Rows | Cols | Pinned SHA-256 |
| --- | ---: | ---: | --- |
| `samples/ads-radar-25-sample.csv` | 20 | 13 | `4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa` |
| `samples/ats-snapshot-25-sample.csv` | 20 | 15 | `164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64` |
| `samples/b2b-verified-coverage.csv` | 872 | 9 | `df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7` |
| `samples/poly-audit-50-sample.csv` | 15 | 32 | `92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d` |

## 2. V16-01 Fail-Closed Verification & Stdlib SQLite Baseline

Run this block from the `polyedge-audit` root to verify all 4 pinned CSV SHA-256 digests, validate the 33-slice catalog (`totals.slices == 33`), and run all 8 queries using zero-dependency Python stdlib `sqlite3`. The script auto-discovers `samples/` + `checkout/sample-slices.json` (or `samples/sample-slices.json`); explicit `--samples-dir` / `--slices-json` always take precedence:

```bash
(
  set -euo pipefail
  printf '%s  %s\n' \
    "4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa" "samples/ads-radar-25-sample.csv" \
    "164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64" "samples/ats-snapshot-25-sample.csv" \
    "df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7" "samples/b2b-verified-coverage.csv" \
    "92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d" "samples/poly-audit-50-sample.csv" \
    | shasum -a 256 -c -
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/run_stdlib_sql_queries.py --self-test --json
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/run_stdlib_sql_queries.py --query all
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/run_stdlib_sql_queries.py --query 8 --json \
    --samples-dir samples --slices-json checkout/sample-slices.json
)
```

---

## 3. DuckDB SQL Equivalents (Queries 1 through 8)

Each query below runs directly in `duckdb` (v1.0+) from the `polyedge-audit` root against the verified local files. Catalog JSON is read with `read_text` + `CAST(content AS JSON)` so the heterogeneous per-slice schemas never hit struct auto-inference.

### Q1 — Polymarket 500ms / 2000ms Copy Survival by Sector

Empirical snapshot from the 7 sector slices (`76` preview rows across `794` matched wallets): **sports** leads with `7/12` (`58.33%`) 2000ms survivors (`$35,376.33` avg 2000ms PnL), while **multi_sector** drops to `2/12` (`16.67%`, `5` fee-illusion traps).

```sql
WITH doc AS (
  SELECT CAST(content AS JSON) AS j FROM read_text('checkout/sample-slices.json')
),
sector_slices AS (
  SELECT slice_id, j
  FROM (SELECT unnest(json_keys(j, '$.slices')) AS slice_id, j FROM doc)
  WHERE slice_id LIKE 'poly-audit-50:sector:%'
),
expanded AS (
  SELECT
    CAST(json_extract(j, '$.slices."' || slice_id || '".matched_total') AS BIGINT) AS sector_matched_wallets,
    unnest(CAST(json_extract(j, '$.slices."' || slice_id || '".rows') AS JSON[])) AS r
  FROM sector_slices
)
SELECT
  json_extract_string(r, '$[2]') AS sector,
  sector_matched_wallets,
  COUNT(*) AS preview_wallets,
  SUM(CASE WHEN CAST(json_extract(r, '$[7]') AS DOUBLE) > 0 THEN 1 ELSE 0 END) AS survive_500ms,
  SUM(CASE WHEN CAST(json_extract(r, '$[8]') AS DOUBLE) > 0 THEN 1 ELSE 0 END) AS survive_2000ms,
  ROUND(100.0 * SUM(CASE WHEN CAST(json_extract(r, '$[8]') AS DOUBLE) > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS survival_2000ms_pct,
  SUM(CAST(json_extract(r, '$[9]') AS BIGINT)) AS fee_illusion_cnt,
  SUM(CAST(json_extract(r, '$[10]') AS BIGINT)) AS rebate_dep_cnt,
  ROUND(AVG(CAST(json_extract(r, '$[8]') AS DOUBLE)), 2) AS avg_2000ms_pnl_usd
FROM expanded
GROUP BY sector, sector_matched_wallets
ORDER BY survive_2000ms DESC, sector_matched_wallets DESC, sector ASC;
```

### Q2 — Top-200 Capped ROI-Proxy & Pre-Fee Overbetting Traps

`capped_pre_fee_roi_pct` is realized pre-fee PnL divided by buy notional, capped at `100%`: an **ROI proxy, not a Kelly fraction** (there is no edge/odds model behind it). Sizing a copy position off that pre-fee proxy is the overbetting trap: once conservative fee drag is subtracted, `quarter_scaled_post_fee_roi_pct` (`0.25` x the capped post-fee ROI proxy) collapses to `0.0` for every trap wallet. The query surfaces the **2** exact pre-fee-to-post-fee flip traps (`sample_trader_08`: pre-fee `+$2,715.83` vs fee drag `$7,737.31` -> net `-$5,021.49`, capped pre-fee ROI proxy `29.81%`; `sample_trader_15`: pre-fee `+$1.61` vs fee drag `$1,005.55` -> net `-$1,003.94`, capped pre-fee ROI proxy `100.0%`) out of the `15` Top-200 sample wallets, then labels every row with one of 4 `sizing_trap_verdict` values (`FEE_FLIP_OVERBET_TRAP`, `DISQUALIFIED_COPY_TRAP`, `NEGATIVE_POST_FEE_TRAP`, `POST_FEE_ROI_SURVIVOR`).

```sql
SELECT
  user_name,
  leaderboard_rank,
  CAST(copy_eligible AS INTEGER) AS copy_eligible,
  ROUND(nominal_pre_fee_realized_pnl_usd, 2) AS pre_fee_pnl_usd,
  ROUND(conservative_fee_drag_upper_usd, 2) AS fee_drag_upper_usd,
  ROUND(nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd, 2) AS net_post_fee_pnl_usd,
  CASE WHEN resolved_conserved_conditions > 0
       THEN ROUND(100.0 * winning_conserved_conditions / resolved_conserved_conditions, 2)
       ELSE 0.0 END AS win_rate_pct,
  CASE WHEN nominal_buy_usd > 0 AND nominal_pre_fee_realized_pnl_usd > 0
       THEN ROUND(LEAST(100.0, 100.0 * nominal_pre_fee_realized_pnl_usd / nominal_buy_usd), 2)
       ELSE 0.0 END AS capped_pre_fee_roi_pct,
  CASE WHEN nominal_buy_usd > 0 AND (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) > 0
       THEN ROUND(0.25 * LEAST(100.0, 100.0 * (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) / nominal_buy_usd), 2)
       ELSE 0.0 END AS quarter_scaled_post_fee_roi_pct,
  CASE
    WHEN nominal_pre_fee_realized_pnl_usd > 0
         AND (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) <= 0
      THEN 'FEE_FLIP_OVERBET_TRAP'
    WHEN NOT copy_eligible THEN 'DISQUALIFIED_COPY_TRAP'
    WHEN (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) <= 0
      THEN 'NEGATIVE_POST_FEE_TRAP'
    ELSE 'POST_FEE_ROI_SURVIVOR'
  END AS sizing_trap_verdict
FROM read_csv_auto('samples/poly-audit-50-sample.csv')
WHERE leaderboard_rank <= 200
ORDER BY
  CASE WHEN nominal_pre_fee_realized_pnl_usd > 0
            AND (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) <= 0 THEN 0 ELSE 1 END,
  net_post_fee_pnl_usd ASC, leaderboard_rank ASC;
```

### Q3 — NegRisk Conversion Bleed vs Gross Spread

Quantifies fee bleed (`322.5%` of gross spread on split/merge-active wallets: `$8,635.01` fee bleed against `$2,677.55` gross spread -> `-$5,957.46` net) versus `10.95%` on clean directional flow.

```sql
SELECT
  CASE
    WHEN (split_events + merge_events + conversion_events) > 0 THEN 'negrisk_split_merge_active'
    WHEN two_sided_conditions > 0 THEN 'two_sided_mm_no_split_merge'
    ELSE 'directional_clean_flow'
  END AS flow_regime,
  COUNT(*) AS wallets,
  SUM(split_events + merge_events + conversion_events) AS negrisk_ops,
  ROUND(AVG(arb_noise_ratio), 4) AS avg_arb_noise_ratio,
  ROUND(AVG(two_sided_condition_ratio), 4) AS avg_two_sided_ratio,
  ROUND(SUM(nominal_pre_fee_realized_pnl_usd), 2) AS gross_spread_pnl_usd,
  ROUND(SUM(conservative_fee_drag_upper_usd), 2) AS fee_bleed_usd,
  ROUND(SUM(nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd), 2) AS net_after_bleed_usd,
  CASE WHEN ABS(SUM(nominal_pre_fee_realized_pnl_usd)) > 0
       THEN ROUND(100.0 * SUM(conservative_fee_drag_upper_usd) / ABS(SUM(nominal_pre_fee_realized_pnl_usd)), 2)
       ELSE NULL END AS fee_bleed_pct_of_gross
FROM read_csv_auto('samples/poly-audit-50-sample.csv')
GROUP BY flow_regime
ORDER BY negrisk_ops DESC, fee_bleed_usd DESC;
```

### Q4 — B2B Zero-Ad Stealth Hiring Leaders

Ranks the top `15` of `100` verified ATS companies with `0` active Google Ads creatives (`adaptyvbio.com` 44 roles, `versemedical.com` 32 roles / 100% remote, `akidolabs.com` 30 roles, `reacherapp.com` 27 roles).

```sql
SELECT
  domain,
  ats_platform,
  ats_binding_method,
  open_roles_count,
  remote_roles_count,
  CASE WHEN open_roles_count > 0
       THEN ROUND(100.0 * remote_roles_count / open_roles_count, 1)
       ELSE 0.0 END AS remote_pct,
  ads_domain_bound_creatives
FROM read_csv_auto('samples/b2b-verified-coverage.csv')
WHERE in_ats_pool AND in_ads_pool AND NOT ads_active
ORDER BY open_roles_count DESC, remote_roles_count DESC, domain ASC
LIMIT 15;
```

### Q5 — ATS Platform Engineering Velocity (Ashby vs Greenhouse vs Lever vs Workday)

Benchmarks all `412` strict-v4 ATS boards (`275` Ashby, `107` Greenhouse, `21` Lever, `9` Workday) across open roles, remote share (`55.58%` Ashby vs `18.52%` Greenhouse), and the engineering-vs-GTM mix joined from the 4 `ats-snapshot-25:platform:*` preview slices (Workday `47.94%` engineering share / `1.69` eng-to-GTM ratio, Ashby `44.33%` / `1.21`, Lever `37.5%` / `1.16`, Greenhouse `15.33%` / `0.23`).

```sql
WITH doc AS (
  SELECT CAST(content AS JSON) AS j FROM read_text('checkout/sample-slices.json')
),
platform_slices AS (
  SELECT slice_id, j
  FROM (SELECT unnest(json_keys(j, '$.slices')) AS slice_id, j FROM doc)
  WHERE slice_id LIKE 'ats-snapshot-25:platform:%'
),
ats_platform_preview AS (
  SELECT unnest(CAST(json_extract(j, '$.slices."' || slice_id || '".rows') AS JSON[])) AS r
  FROM platform_slices
),
eng AS (
  SELECT
    json_extract_string(r, '$[1]') AS ats_platform,
    SUM(CAST(json_extract(r, '$[7]') AS BIGINT)) AS eng_roles_sampled,
    SUM(CAST(json_extract(r, '$[8]') AS BIGINT)) AS gtm_roles_sampled,
    SUM(CAST(json_extract(r, '$[9]') AS BIGINT)) AS sampled_rows_count
  FROM ats_platform_preview
  GROUP BY 1
),
cov AS (
  SELECT
    ats_platform,
    COUNT(*) AS verified_companies,
    SUM(open_roles_count) AS total_open_roles,
    ROUND(AVG(open_roles_count), 2) AS avg_open_roles,
    ROUND(100.0 * SUM(remote_roles_count) / NULLIF(SUM(open_roles_count), 0), 2) AS remote_role_pct
  FROM read_csv_auto('samples/b2b-verified-coverage.csv')
  WHERE in_ats_pool AND ats_platform IS NOT NULL AND ats_platform != ''
  GROUP BY ats_platform
)
SELECT
  c.ats_platform,
  c.verified_companies,
  c.total_open_roles,
  c.avg_open_roles,
  c.remote_role_pct,
  e.eng_roles_sampled,
  e.gtm_roles_sampled,
  ROUND(100.0 * e.eng_roles_sampled / NULLIF(e.sampled_rows_count, 0), 2) AS eng_share_pct,
  ROUND(1.0 * e.eng_roles_sampled / NULLIF(e.gtm_roles_sampled, 0), 2) AS eng_to_gtm_ratio
FROM cov c
LEFT JOIN eng e ON e.ats_platform = c.ats_platform
ORDER BY c.verified_companies DESC, c.ats_platform ASC;
```

### Q6 — High-Intensity Google Ads SaaS Scalers

Filters active Field-14 ad scalers with at least `40` domain-bound US Paid Search creatives (`campfire.ai`, `deepgram.com`, `numeral.com`, `salt.security` at `120` creatives each) and joins creative formats from `samples/ads-radar-25-sample.csv`.

```sql
WITH sample_ads AS (
  SELECT
    target_domain,
    COUNT(*) AS sample_csv_creatives,
    string_agg(DISTINCT creative_format, ',' ORDER BY creative_format ASC) AS sample_formats
  FROM read_csv_auto('samples/ads-radar-25-sample.csv')
  GROUP BY target_domain
)
SELECT
  b.domain,
  CASE WHEN b.in_ats_pool THEN 'dual_blitzscaler' ELSE 'paid_ads_no_ats' END AS gtm_quadrant,
  COALESCE(b.ats_platform, '') AS ats_platform,
  b.open_roles_count,
  b.ads_domain_bound_creatives,
  COALESCE(a.sample_csv_creatives, 0) AS sample_csv_creatives,
  COALESCE(a.sample_formats, '') AS sample_formats
FROM read_csv_auto('samples/b2b-verified-coverage.csv') b
LEFT JOIN sample_ads a ON a.target_domain = b.domain
WHERE b.ads_active AND b.ads_domain_bound_creatives >= 40
ORDER BY b.ads_domain_bound_creatives DESC, b.open_roles_count DESC, b.domain ASC
LIMIT 20;
```

### Q7 — Dual-Blitzscaler Hiring x Ad Density Matrix

Partitions all `872` verified B2B domains (`13,598` open roles, `4,161` remote roles, `13,253` Field-14 creatives) into the 5 GTM quadrants (`208` dual-blitzscalers carry `9,414` open roles + `6,194` ad creatives = `15,608` combined signal mass), ranked by `combined_signal_mass DESC, companies DESC`.

```sql
WITH tagged AS (
  SELECT
    *,
    CASE
      WHEN in_ats_pool AND ads_active THEN 'dual_blitzscaler'
      WHEN in_ats_pool AND in_ads_pool AND NOT ads_active THEN 'stealth_hiring_zero_ads'
      WHEN in_ats_pool AND NOT in_ads_pool THEN 'hiring_ads_unprobed'
      WHEN NOT in_ats_pool AND ads_active THEN 'paid_ads_no_ats'
      ELSE 'quiet_verified'
    END AS gtm_quadrant
  FROM read_csv_auto('samples/b2b-verified-coverage.csv')
)
SELECT
  gtm_quadrant,
  COUNT(*) AS companies,
  ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
  SUM(open_roles_count) AS total_open_roles,
  SUM(remote_roles_count) AS total_remote_roles,
  SUM(ads_domain_bound_creatives) AS total_ad_creatives,
  ROUND(AVG(open_roles_count), 2) AS avg_open_roles,
  ROUND(AVG(ads_domain_bound_creatives), 2) AS avg_ad_creatives,
  SUM(open_roles_count + ads_domain_bound_creatives) AS combined_signal_mass
FROM tagged
GROUP BY gtm_quadrant
ORDER BY combined_signal_mass DESC, companies DESC;
```

### Q8 — Full 33-Slice Price-Per-Verified-Row ROI Ranking

Ranks all `33` self-serve `/checkout/` slices (`30` instant catalog slices first, then `3` custom live harvest slices) by USD per verified catalog row (`poly-audit-50:cohort:trap_mm_arb_wash` at `$0.0883/row`, `ads-radar-25:catalog:field14_domain_bound` at `$0.1300/row`, `b2b-intent-matrix:catalog:all_quadrants` at `$0.1709/row`), tie-broken by `verified_rows DESC, slice_id ASC`.

```sql
WITH doc AS (
  SELECT CAST(content AS JSON) AS j FROM read_text('checkout/sample-slices.json')
),
kv AS (
  SELECT unnest(json_keys(j, '$.slices')) AS slice_id, j FROM doc
),
parsed AS (
  SELECT
    slice_id,
    json_extract_string(j, '$.slices."' || slice_id || '".sku') AS sku,
    CAST(json_extract(j, '$.slices."' || slice_id || '".price_usd') AS BIGINT) AS price_usd,
    COALESCE(
      CAST(json_extract(j, '$.slices."' || slice_id || '".catalog_universe_rows') AS BIGINT),
      CAST(json_extract(j, '$.slices."' || slice_id || '".matched_total') AS BIGINT),
      0
    ) AS verified_rows,
    CAST(json_extract(j, '$.slices."' || slice_id || '".preview_slice_rows') AS BIGINT) AS preview_slice_rows
  FROM kv
)
SELECT
  slice_id,
  sku,
  price_usd,
  verified_rows,
  preview_slice_rows,
  CASE WHEN verified_rows > 0 THEN ROUND(CAST(price_usd AS DOUBLE) / verified_rows, 4) ELSE NULL END AS usd_per_verified_row,
  CASE WHEN verified_rows > 0 THEN 'instant_catalog_slice' ELSE 'custom_live_harvest' END AS delivery_mode
FROM parsed
ORDER BY CASE WHEN verified_rows > 0 THEN 0 ELSE 1 END, usd_per_verified_row ASC, verified_rows DESC, slice_id ASC;
```

---

## 4. Polars Equivalent Pipeline (All 8 Queries in One Fail-Closed Subshell)

Run this **V16-01** block from the `polyedge-audit` root in any environment with `polars` (v1.0+) installed. It verifies all 4 pinned SHA-256 digests first and aborts immediately on any checksum mismatch, then asserts every Polars frame matches `scripts/run_stdlib_sql_queries.py --query all --json` column-for-column and row-for-row across **all columns** (strings/NULLs exact, numerics within `1e-6` absolute tolerance):

```bash
(
  set -euo pipefail
  printf '%s  %s\n' \
    "4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa" "samples/ads-radar-25-sample.csv" \
    "164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64" "samples/ats-snapshot-25-sample.csv" \
    "df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7" "samples/b2b-verified-coverage.csv" \
    "92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d" "samples/poly-audit-50-sample.csv" \
    | shasum -a 256 -c -

  PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
import json
import math
import subprocess
import sys
from pathlib import Path

import polars as pl

samples = Path('samples')
doc = json.loads(Path('checkout/sample-slices.json').read_text(encoding='utf-8'))
assert isinstance(doc.get('totals'), dict) and doc['totals'].get('slices') == 33

poly = pl.read_csv(samples / 'poly-audit-50-sample.csv')
b2b = pl.read_csv(samples / 'b2b-verified-coverage.csv')
ads = pl.read_csv(samples / 'ads-radar-25-sample.csv')


def preview_rows(prefix):
    return [dict(zip(s['columns'], r), sector_matched_wallets=s.get('matched_total'))
            for sid, s in sorted(doc['slices'].items()) if sid.startswith(prefix) for r in s['rows']]


pre, fee = pl.col('nominal_pre_fee_realized_pnl_usd'), pl.col('conservative_fee_drag_upper_usd')
net, buy = pre - fee, pl.col('nominal_buy_usd')

# Q1: Polymarket 500ms/2000ms copy survival by sector
q1 = (pl.DataFrame(preview_rows('poly-audit-50:sector:'), infer_schema_length=None)
      .group_by(['sector', 'sector_matched_wallets'])
      .agg([pl.len().alias('preview_wallets'),
            (pl.col('copy_pnl_500ms_usd') > 0).sum().alias('survive_500ms'),
            (pl.col('copy_pnl_2000ms_usd') > 0).sum().alias('survive_2000ms'),
            (100.0 * (pl.col('copy_pnl_2000ms_usd') > 0).sum() / pl.len()).round(2).alias('survival_2000ms_pct'),
            pl.col('fee_illusion_flag').sum().alias('fee_illusion_cnt'),
            pl.col('maker_rebate_dependent_flag').sum().alias('rebate_dep_cnt'),
            pl.col('copy_pnl_2000ms_usd').mean().round(2).alias('avg_2000ms_pnl_usd')])
      .sort(['survive_2000ms', 'sector_matched_wallets', 'sector'], descending=[True, True, False]))

# Q2: Top-200 capped ROI-proxy pre-fee overbetting traps (all 4 sizing_trap_verdict branches)
q2 = (poly.filter(pl.col('leaderboard_rank') <= 200)
      .select([
          'user_name', 'leaderboard_rank', pl.col('copy_eligible').cast(pl.Int64),
          pre.round(2).alias('pre_fee_pnl_usd'), fee.round(2).alias('fee_drag_upper_usd'),
          net.round(2).alias('net_post_fee_pnl_usd'),
          pl.when(pl.col('resolved_conserved_conditions') > 0)
            .then((100.0 * pl.col('winning_conserved_conditions') / pl.col('resolved_conserved_conditions')).round(2))
            .otherwise(0.0).alias('win_rate_pct'),
          pl.when((buy > 0) & (pre > 0)).then(pl.min_horizontal(pl.lit(100.0), 100.0 * pre / buy).round(2))
            .otherwise(0.0).alias('capped_pre_fee_roi_pct'),
          pl.when((buy > 0) & (net > 0)).then((0.25 * pl.min_horizontal(pl.lit(100.0), 100.0 * net / buy)).round(2))
            .otherwise(0.0).alias('quarter_scaled_post_fee_roi_pct'),
          pl.when((pre > 0) & (net <= 0)).then(pl.lit('FEE_FLIP_OVERBET_TRAP'))
            .when(~pl.col('copy_eligible')).then(pl.lit('DISQUALIFIED_COPY_TRAP'))
            .when(net <= 0).then(pl.lit('NEGATIVE_POST_FEE_TRAP'))
            .otherwise(pl.lit('POST_FEE_ROI_SURVIVOR')).alias('sizing_trap_verdict')])
      .sort([pl.col('sizing_trap_verdict') != 'FEE_FLIP_OVERBET_TRAP', 'net_post_fee_pnl_usd', 'leaderboard_rank']))

# Q3: NegRisk conversion bleed vs gross spread
q3 = (poly.with_columns((pl.col('split_events') + pl.col('merge_events') + pl.col('conversion_events')).alias('negrisk_ops'),
                        net.alias('net_pnl'))
      .with_columns(pl.when(pl.col('negrisk_ops') > 0).then(pl.lit('negrisk_split_merge_active'))
                    .when(pl.col('two_sided_conditions') > 0).then(pl.lit('two_sided_mm_no_split_merge'))
                    .otherwise(pl.lit('directional_clean_flow')).alias('flow_regime'))
      .group_by('flow_regime')
      .agg([pl.len().alias('wallets'), pl.col('negrisk_ops').sum(),
            pl.col('arb_noise_ratio').mean().round(4).alias('avg_arb_noise_ratio'),
            pl.col('two_sided_condition_ratio').mean().round(4).alias('avg_two_sided_ratio'),
            pre.sum().round(2).alias('gross_spread_pnl_usd'),
            fee.sum().round(2).alias('fee_bleed_usd'),
            pl.col('net_pnl').sum().round(2).alias('net_after_bleed_usd'),
            pl.when(pre.sum().abs() > 0).then((100.0 * fee.sum() / pre.sum().abs()).round(2))
              .otherwise(None).alias('fee_bleed_pct_of_gross')])
      .sort(['negrisk_ops', 'fee_bleed_usd'], descending=[True, True]))

# Q4: B2B zero-ad stealth hiring leaders
q4 = (b2b.filter(pl.col('in_ats_pool') & pl.col('in_ads_pool') & ~pl.col('ads_active'))
      .with_columns(pl.when(pl.col('open_roles_count') > 0)
                    .then((100.0 * pl.col('remote_roles_count') / pl.col('open_roles_count')).round(1))
                    .otherwise(0.0).alias('remote_pct'))
      .select(['domain', 'ats_platform', 'ats_binding_method', 'open_roles_count', 'remote_roles_count',
               'remote_pct', 'ads_domain_bound_creatives'])
      .sort(['open_roles_count', 'remote_roles_count', 'domain'], descending=[True, True, False]).head(15))

# Q5: ATS platform engineering velocity joined with ats_platform_preview engineering ratios
eng = (pl.DataFrame(preview_rows('ats-snapshot-25:platform:'), infer_schema_length=None)
       .group_by('ats_platform')
       .agg([pl.col('engineering_roles_sampled').sum().alias('eng_roles_sampled'),
             pl.col('gtm_roles_sampled').sum(),
             pl.col('sampled_rows_count').sum()])
       .with_columns(pl.when(pl.col('sampled_rows_count') > 0)
                     .then((100.0 * pl.col('eng_roles_sampled') / pl.col('sampled_rows_count')).round(2))
                     .otherwise(None).alias('eng_share_pct'),
                     pl.when(pl.col('gtm_roles_sampled') > 0)
                     .then((pl.col('eng_roles_sampled') / pl.col('gtm_roles_sampled')).round(2))
                     .otherwise(None).alias('eng_to_gtm_ratio'))
       .drop('sampled_rows_count'))
q5 = (b2b.filter(pl.col('in_ats_pool') & (pl.col('ats_platform').fill_null('') != ''))
      .group_by('ats_platform')
      .agg([pl.len().alias('verified_companies'),
            pl.col('open_roles_count').sum().alias('total_open_roles'),
            pl.col('open_roles_count').mean().round(2).alias('avg_open_roles'),
            pl.when(pl.col('open_roles_count').sum() > 0)
              .then((100.0 * pl.col('remote_roles_count').sum() / pl.col('open_roles_count').sum()).round(2))
              .otherwise(None).alias('remote_role_pct')])
      .join(eng, on='ats_platform', how='left')
      .sort(['verified_companies', 'ats_platform'], descending=[True, False]))

# Q6: High-intensity Google Ads SaaS scalers
sample_ads = (ads.group_by('target_domain')
              .agg([pl.len().alias('sample_csv_creatives'), pl.col('creative_format').unique().sort().alias('sample_formats')])
              .with_columns(pl.col('sample_formats').list.join(',')))
q6 = (b2b.filter(pl.col('ads_active') & (pl.col('ads_domain_bound_creatives') >= 40))
      .join(sample_ads, left_on='domain', right_on='target_domain', how='left')
      .select(['domain',
               pl.when(pl.col('in_ats_pool')).then(pl.lit('dual_blitzscaler')).otherwise(pl.lit('paid_ads_no_ats')).alias('gtm_quadrant'),
               pl.col('ats_platform').fill_null(''), 'open_roles_count', 'ads_domain_bound_creatives',
               pl.col('sample_csv_creatives').fill_null(0), pl.col('sample_formats').fill_null('')])
      .sort(['ads_domain_bound_creatives', 'open_roles_count', 'domain'], descending=[True, True, False]).head(20))

# Q7: Dual-blitzscaler hiring x ad density matrix
q7 = (b2b.with_columns(
          pl.when(pl.col('in_ats_pool') & pl.col('ads_active')).then(pl.lit('dual_blitzscaler'))
          .when(pl.col('in_ats_pool') & pl.col('in_ads_pool') & ~pl.col('ads_active')).then(pl.lit('stealth_hiring_zero_ads'))
          .when(pl.col('in_ats_pool') & ~pl.col('in_ads_pool')).then(pl.lit('hiring_ads_unprobed'))
          .when(~pl.col('in_ats_pool') & pl.col('ads_active')).then(pl.lit('paid_ads_no_ats'))
          .otherwise(pl.lit('quiet_verified')).alias('gtm_quadrant'))
      .group_by('gtm_quadrant')
      .agg([pl.len().alias('companies'),
            (100.0 * pl.len() / b2b.height).round(2).alias('share_pct'),
            pl.col('open_roles_count').sum().alias('total_open_roles'),
            pl.col('remote_roles_count').sum().alias('total_remote_roles'),
            pl.col('ads_domain_bound_creatives').sum().alias('total_ad_creatives'),
            pl.col('open_roles_count').mean().round(2).alias('avg_open_roles'),
            pl.col('ads_domain_bound_creatives').mean().round(2).alias('avg_ad_creatives'),
            (pl.col('open_roles_count') + pl.col('ads_domain_bound_creatives')).sum().alias('combined_signal_mass')])
      .sort(['combined_signal_mass', 'companies'], descending=[True, True]))

# Q8: Full 33-slice price-per-verified-row ROI ranking (instant slices first)
q8_rows = [
    {'slice_id': sid, 'sku': s['sku'], 'price_usd': s['price_usd'],
     'verified_rows': s['catalog_universe_rows'] if s.get('catalog_universe_rows') is not None else (s.get('matched_total') or 0),
     'preview_slice_rows': s['preview_slice_rows']}
    for sid, s in doc['slices'].items()
]
q8 = (pl.DataFrame(q8_rows)
      .with_columns(pl.when(pl.col('verified_rows') > 0)
                    .then((pl.col('price_usd') / pl.col('verified_rows')).round(4)).otherwise(None).alias('usd_per_verified_row'),
                    pl.when(pl.col('verified_rows') > 0).then(pl.lit('instant_catalog_slice'))
                    .otherwise(pl.lit('custom_live_harvest')).alias('delivery_mode'))
      .sort([pl.col('delivery_mode') != 'instant_catalog_slice', 'usd_per_verified_row', 'verified_rows', 'slice_id'],
            descending=[False, False, True, False], nulls_last=True))

ref = json.loads(subprocess.run(
    [sys.executable, '-B', 'scripts/run_stdlib_sql_queries.py', '--query', 'all', '--json'],
    check=True, capture_output=True, text=True).stdout)


def same_cell(got, want, tol=1e-6):
    if got is None or want is None:
        return got is None and want is None
    if isinstance(got, (int, float)) and isinstance(want, (int, float)):
        return math.isclose(float(got), float(want), rel_tol=0.0, abs_tol=tol)
    return got == want


for idx, df in enumerate((q1, q2, q3, q4, q5, q6, q7, q8), 1):
    want = ref['queries'][idx - 1]
    assert df.columns == want['columns'], (idx, df.columns, want['columns'])
    got_rows = df.rows(named=True)
    assert len(got_rows) == len(want['rows']), (idx, len(got_rows), len(want['rows']))
    for pos, (g, w) in enumerate(zip(got_rows, want['rows'])):
        bad = [c for c in want['columns'] if not same_cell(g[c], w[c])]
        assert not bad, (idx, pos, bad, {c: (g[c], w[c]) for c in bad})
    print(f'=== Polars Q{idx} ({df.height} rows x {df.width} cols, full rows == stdlib within 1e-6) ===')
    print(df.head(5))
PY
)
```

---

## 5. V10-03 / V19-03 / V27-02 Zero-Wallet Buyer Scope Export & Local Quote Commands

After reviewing the empirical query outputs, run the 10-second offline quickstart or match your own targets 100% offline (`0` network imports) and export a **zero-wallet buyer scope JSON** (`wallet_address_count: 0`, `V27-02`: zero raw `0x` wallet addresses or static treasury strings anywhere; receive addresses are issued strictly point-to-point inside confirmed private email quotes). Private email uses single recipient `tibo95271@gmail.com` with `subject` and `body` keys only; public GitHub Issue Form v7 uses salted cohort hashes with zero private target names or private-email-only promises:

- `scripts/try_in_10_seconds.py` (`24,862` bytes · `15` offline checks · SHA-256 `14666b2486ce25cc3725a8a1f3d14874f3c1cdf46b88a0b4aa7e134fd013835d`): writes `tibo-order-request/v1` via `--emit-order-json` (supports `--domain` and `--match-file`).
- `scripts/match_my_targets.py` (`158,761` bytes · `28` offline checks · SHA-256 `81033555740d102ab3d78f3ba99f448217117eda4126cab8b1961095b4e6c49e`): writes `polyedge-audit-order-request/v1` via `--emit-order-json` (pins Release `v0.7.0` demo SHA-256, `wallet_address_count: 0`).

```bash
(
  set -euo pipefail

  # 1. 10-second offline proof + zero-wallet buyer scope JSON export (tibo-order-request/v1, V27-02)
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/try_in_10_seconds.py --self-test
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/try_in_10_seconds.py --domain stripe.com --emit-order-json order-scope.json

  # 2. Offline B2B domain overlap check + zero-wallet order-request JSON (polyedge-audit-order-request/v1, V27-02)
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/match_my_targets.py match-domains --domains stripe.com,vercel.com --rail base-usdc --emit-order-json order.json

  # 3. Offline Polymarket cohort filter + zero-wallet order-request JSON (V27-02)
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/match_my_targets.py match-polymarket --sector sports --max-latency-ms 2000 --rail base-usdc --emit-order-json poly-order.json

  # 4. Offline SHA-256 verification of local samples and all 33 checkout slices
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/quote_and_verify.py verify-local --json

  # 5. Private email quote (V10-03 / V19-03: single recipient, subject/body only, private reply channel)
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/quote_and_verify.py quote --slice poly-audit-50:cohort:latency_2s_resilient --rail base-usdc --channel email

  # 6. Public GitHub Issue quote (V10-03: public thread reply only, zero private target lists)
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/quote_and_verify.py quote --slice b2b-intent-matrix:catalog:all_quadrants --rail base-usdc --channel issue
)
```

---

## 6. Free GitHub Release `v0.7.0` Demo `.tar.gz` SQL Inspection One-Liner

Inspect the exact 5-file deterministic USTAR paid-delivery envelope offline before paying anything using our live [GitHub Release `v0.7.0`](https://github.com/tibo-official/polyedge-audit/releases/tag/v0.7.0) demo bundle ([`polyedge_demo_preview_bundle_v0.7.0.tar.gz`](https://github.com/tibo-official/polyedge-audit/releases/download/v0.7.0/polyedge_demo_preview_bundle_v0.7.0.tar.gz) · `4,660` bytes · SHA-256 `2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17` · `15` rows x `32` cols `POLY-AUDIT-50` preview · `rows_sha256` `8c25111e7bcfb72affb108893e56e5bc4ec91fca9188ccc1acbe9d594517f21d` · `0` raw wallet addresses · `buyer_bundle_verifier` `VERIFIED` `8/8`).

This fail-closed **V16-01** one-liner downloads the `.tar.gz` into `mktemp -d`, verifies both the outer archive SHA-256 and inner `SHA256SUMS.txt`, and executes a stdlib `sqlite3` SQL audit over `data.csv` reproducing `(15, 8, 2, 10)` (`15` rows, `8` post-fee positive survivors, `2` fee-illusion flips, `10` copy-eligible):

```bash
(set -euo pipefail; d="$(mktemp -d)"; trap 'rm -rf "$d"' EXIT; curl -fsSL -o "$d/polyedge_demo_preview_bundle_v0.7.0.tar.gz" "https://github.com/tibo-official/polyedge-audit/releases/download/v0.7.0/polyedge_demo_preview_bundle_v0.7.0.tar.gz"; printf '%s  %s\n' "2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17" "$d/polyedge_demo_preview_bundle_v0.7.0.tar.gz" | shasum -a 256 -c -; tar -xzf "$d/polyedge_demo_preview_bundle_v0.7.0.tar.gz" -C "$d"; (cd "$d" && shasum -a 256 -c SHA256SUMS.txt); PYTHONDONTWRITEBYTECODE=1 python3 -B -c 'import csv,sqlite3,sys; c=sqlite3.connect(":memory:"); r=list(csv.DictReader(open(sys.argv[1],encoding="utf-8"))); c.execute("CREATE TABLE d(u TEXT,pre REAL,fee REAL,e TEXT)"); c.executemany("INSERT INTO d VALUES(?,?,?,?)",[(x["user_name"],float(x["nominal_pre_fee_realized_pnl_usd"]),float(x["conservative_fee_drag_upper_usd"]),x["copy_eligible"]) for x in r]); print(c.execute("SELECT COUNT(*),SUM(CASE WHEN pre-fee>0 THEN 1 ELSE 0 END),SUM(CASE WHEN pre>0 AND pre-fee<=0 THEN 1 ELSE 0 END),SUM(CASE WHEN e=\"true\" THEN 1 ELSE 0 END) FROM d").fetchone())' "$d/data.csv")
```

DuckDB equivalent on the extracted `data.csv` (`read_csv_auto`):

```sql
SELECT
  COUNT(*) AS rows,
  SUM(CASE WHEN nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd > 0 THEN 1 ELSE 0 END) AS post_fee_survivors,
  SUM(CASE WHEN nominal_pre_fee_realized_pnl_usd > 0 AND nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd <= 0 THEN 1 ELSE 0 END) AS fee_flips,
  SUM(CASE WHEN copy_eligible THEN 1 ELSE 0 END) AS copy_eligible
FROM read_csv_auto('data.csv');
```

---

## 7. Zero-Clone Live Public Gists `#18`, `#19`, and `#20` (Fail-Closed V16-01 Subshell)

Evaluate buyer fit, score up to `10,000` B2B ABM target domains against all `872` verified domains, or screen up to `10,000` followed Polymarket wallets under `500ms`/`2,000ms` latency & fee-cliff rules without cloning the repo (zero wallet strings anywhere per `V27-02`; zero upfront payment on custom gaps per `V27-01`):

| Gist | Script | Bytes | Checks | Pinned SHA-256 | Purpose |
| --- | --- | ---: | ---: | --- | --- |
| [Gist #18 (`71e140c8`)](https://gist.github.com/tibo-official/71e140c87cfc23acb8daf3b025cb67a9) | `try_tibo_buyer_fit.py` | `44,982` | `34` | `c8e2d428d78ad1d8cec0940f059ed24d37d3913af32a64d58478598f4dbe168a` | Zero-clone 15s cross-vertical buyer fit & lowest-cost SKU quote router (`--fetch-live --use-case auto`). |
| [Gist #19 (`ab821460`)](https://gist.github.com/tibo-official/ab8214601086f3c452dfcc50aa15368e) | `match_b2b_872_targets.py` | `53,374` | `46` | `1ad6e062bb256a0b7694e575b40056e8568b2e20b29b56eab9974d8f3d8915c7` | B2B 872-domain batch target overlap & `T1`–`T5` ABM ROI scorer (`$59`–`$179` or `V27-01` `no_pay` if gap exceeds `50%`). |
| [Gist #20 (`13f9fbc071c698f33c4d5b93cc28fce5`)](https://gist.github.com/tibo-official/13f9fbc071c698f33c4d5b93cc28fce5) | `screen_polymarket_followed_wallets.py` | `56,956` | `44` | `60d1b38085059f100237811995298b2b236712a4dd88ec8223e66e9a19587afc` | Polymarket followed-wallet `500ms`/`2,000ms` latency, CLOB fee-cliff & NegRisk batch screener (`128` `2s` survivors; `V27-01` `no_pay`). |

```bash
(
  set -euo pipefail
  dir="$(mktemp -d)"
  trap 'rm -rf "$dir"' EXIT
  curl -fsSL -o "$dir/try_tibo_buyer_fit.py" "https://gist.githubusercontent.com/tibo-official/71e140c87cfc23acb8daf3b025cb67a9/raw/try_tibo_buyer_fit.py"
  curl -fsSL -o "$dir/match_b2b_872_targets.py" "https://gist.githubusercontent.com/tibo-official/ab8214601086f3c452dfcc50aa15368e/raw/match_b2b_872_targets.py"
  curl -fsSL -o "$dir/screen_polymarket_followed_wallets.py" "https://gist.githubusercontent.com/tibo-official/13f9fbc071c698f33c4d5b93cc28fce5/raw/screen_polymarket_followed_wallets.py"
  printf '%s  %s\n' \
    "c8e2d428d78ad1d8cec0940f059ed24d37d3913af32a64d58478598f4dbe168a" "$dir/try_tibo_buyer_fit.py" \
    "1ad6e062bb256a0b7694e575b40056e8568b2e20b29b56eab9974d8f3d8915c7" "$dir/match_b2b_872_targets.py" \
    "60d1b38085059f100237811995298b2b236712a4dd88ec8223e66e9a19587afc" "$dir/screen_polymarket_followed_wallets.py" \
    | shasum -a 256 -c -
  PYTHONDONTWRITEBYTECODE=1 python3 -B "$dir/try_tibo_buyer_fit.py" --self-test --json
  PYTHONDONTWRITEBYTECODE=1 python3 -B "$dir/try_tibo_buyer_fit.py" --fetch-live --use-case auto --rail base-usdc
  PYTHONDONTWRITEBYTECODE=1 python3 -B "$dir/match_b2b_872_targets.py" --self-test --json
  PYTHONDONTWRITEBYTECODE=1 python3 -B "$dir/match_b2b_872_targets.py" --fetch-live --domains "stripe.com,close.com,vercel.com" --rail base-usdc
  PYTHONDONTWRITEBYTECODE=1 python3 -B "$dir/screen_polymarket_followed_wallets.py" --self-test --json
  PYTHONDONTWRITEBYTECODE=1 python3 -B "$dir/screen_polymarket_followed_wallets.py" --fetch-live --rail base-usdc
)
```
