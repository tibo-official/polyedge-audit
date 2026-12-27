# DuckDB SQL & Polars Buyer Evaluation Queries (`polyedge-audit` Public Samples)

> **Zero-login local evaluation pack for quants and B2B data engineers.**
> Reproduces all **8** empirical buyer evaluation queries across the **4** SHA-256-pinned public sample CSVs (`03-ops-tools/storefront/pages/samples/*.csv`) and the **33**-slice checkout catalog (`03-ops-tools/storefront/pages/checkout/sample-slices.json`, snapshot `2026-12-26T12:34:22Z`, `346` preview rows).
> Every shell snippet runs inside a **V16-01 fail-closed `( set -euo pipefail; ... )`** subshell and pins exact byte-for-byte SHA-256 digests before touching any CSV.

## 1. Pinned Sample Artifacts (`snapshot_utc = 2026-12-26T12:34:22Z`)

| File (relative to repo root) | Rows | Cols | Pinned SHA-256 |
| --- | ---: | ---: | --- |
| `03-ops-tools/storefront/pages/samples/ads-radar-25-sample.csv` | 20 | 13 | `4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa` |
| `03-ops-tools/storefront/pages/samples/ats-snapshot-25-sample.csv` | 20 | 15 | `164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64` |
| `03-ops-tools/storefront/pages/samples/b2b-verified-coverage.csv` | 872 | 9 | `df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7` |
| `03-ops-tools/storefront/pages/samples/poly-audit-50-sample.csv` | 15 | 32 | `92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d` |

## 2. V16-01 Fail-Closed Verification & Stdlib SQLite Baseline

Run this block from the repository root to verify all 4 pinned CSV SHA-256 digests, validate the 33-slice catalog (`totals.slices == 33`), and run all 8 queries using zero-dependency Python stdlib `sqlite3`:

```bash
(
  set -euo pipefail
  printf '%s  %s\n' \
    "4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa" "03-ops-tools/storefront/pages/samples/ads-radar-25-sample.csv" \
    "164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64" "03-ops-tools/storefront/pages/samples/ats-snapshot-25-sample.csv" \
    "df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7" "03-ops-tools/storefront/pages/samples/b2b-verified-coverage.csv" \
    "92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d" "03-ops-tools/storefront/pages/samples/poly-audit-50-sample.csv" \
    | shasum -a 256 -c -
  PYTHONDONTWRITEBYTECODE=1 python3 -B 01-market-research/campaigns/2026-12-27-sqlite-duckdb-buyer-queries/run_stdlib_sql_queries.py --self-test --json
  PYTHONDONTWRITEBYTECODE=1 python3 -B 01-market-research/campaigns/2026-12-27-sqlite-duckdb-buyer-queries/run_stdlib_sql_queries.py --query all
)
```

---

## 3. DuckDB SQL Equivalents (Queries 1 through 8)

Each query below runs directly in `duckdb` against the verified local files.

### Q1 — Polymarket 500ms / 2000ms Copy Survival by Sector

Empirical snapshot from the 7 sector slices (`76` preview rows across `794` matched wallets): **sports** leads with `7/12` (`58.33%`) 2000ms survivors (`$35,376.33` avg 2000ms PnL), while **multi_sector** drops to `2/12` (`16.67%`, `5` fee-illusion traps).

```sql
WITH raw_doc AS (
  SELECT slices FROM read_json_auto('03-ops-tools/storefront/pages/checkout/sample-slices.json')
),
sector_keys AS (
  SELECT unnest([
    'poly-audit-50:sector:sports', 'poly-audit-50:sector:crypto',
    'poly-audit-50:sector:politics', 'poly-audit-50:sector:tech_ai',
    'poly-audit-50:sector:macro', 'poly-audit-50:sector:culture',
    'poly-audit-50:sector:multi_sector'
  ]) AS slice_id
),
expanded AS (
  SELECT
    k.slice_id,
    CAST(json_extract(d.slices, '$."' || k.slice_id || '".matched_total') AS BIGINT) AS sector_matched_wallets,
    unnest(CAST(json_extract(d.slices, '$."' || k.slice_id || '".rows') AS JSON[])) AS r
  FROM raw_doc d CROSS JOIN sector_keys k
)
SELECT
  json_extract_string(r, '$[2]') AS sector,
  sector_matched_wallets,
  COUNT(*) AS preview_wallets,
  SUM(CASE WHEN CAST(json_extract(r, '$[7]') AS DOUBLE) > 0 THEN 1 ELSE 0 END) AS survive_500ms,
  SUM(CASE WHEN CAST(json_extract(r, '$[8]') AS DOUBLE) > 0 THEN 1 ELSE 0 END) AS survive_2000ms,
  ROUND(100.0 * SUM(CASE WHEN CAST(json_extract(r, '$[8]') AS DOUBLE) > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS survival_2000ms_pct,
  SUM(CAST(json_extract(r, '$[9]') AS BIGINT)) AS fee_illusion_cnt,
  ROUND(AVG(CAST(json_extract(r, '$[8]') AS DOUBLE)), 2) AS avg_2000ms_pnl_usd
FROM expanded
GROUP BY sector, sector_matched_wallets
ORDER BY survive_2000ms DESC, sector_matched_wallets DESC, sector ASC;
```

### Q2 — Top-200 Kelly & Pre-Fee Overbetting Traps

Surfaces the **2** exact pre-fee-to-post-fee flip traps (`sample_trader_08`: pre-fee `+$2,715.83` vs fee drag `$7,737.31` -> net `-$5,021.49`; `sample_trader_15`: pre-fee `+$1.61` vs fee drag `$1,005.55` -> net `-$1,003.94`) out of the `15` Top-200 sample wallets.

```sql
SELECT
  user_name,
  leaderboard_rank,
  copy_eligible,
  ROUND(nominal_pre_fee_realized_pnl_usd, 2) AS pre_fee_pnl_usd,
  ROUND(conservative_fee_drag_upper_usd, 2) AS fee_drag_upper_usd,
  ROUND(nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd, 2) AS net_post_fee_pnl_usd,
  CASE WHEN resolved_conserved_conditions > 0
       THEN ROUND(100.0 * winning_conserved_conditions / resolved_conserved_conditions, 2)
       ELSE 0.0 END AS win_rate_pct,
  CASE WHEN nominal_buy_usd > 0 AND nominal_pre_fee_realized_pnl_usd > 0
       THEN ROUND(LEAST(100.0, 100.0 * nominal_pre_fee_realized_pnl_usd / nominal_buy_usd), 2)
       ELSE 0.0 END AS naive_pre_fee_kelly_pct,
  CASE WHEN nominal_buy_usd > 0 AND (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) > 0
       THEN ROUND(0.25 * LEAST(100.0, 100.0 * (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) / nominal_buy_usd), 2)
       ELSE 0.0 END AS quarter_kelly_cap_pct,
  CASE
    WHEN nominal_pre_fee_realized_pnl_usd > 0
         AND (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) <= 0
      THEN 'FEE_FLIP_OVERBET_TRAP'
    WHEN NOT copy_eligible THEN 'DISQUALIFIED_COPY_TRAP'
    WHEN (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) <= 0
      THEN 'NEGATIVE_POST_FEE_TRAP'
    ELSE 'SURVIVING_QUARTER_KELLY'
  END AS kelly_verdict
FROM read_csv_auto('03-ops-tools/storefront/pages/samples/poly-audit-50-sample.csv')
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
  ROUND(100.0 * SUM(conservative_fee_drag_upper_usd) / NULLIF(ABS(SUM(nominal_pre_fee_realized_pnl_usd)), 0), 2) AS fee_bleed_pct_of_gross
FROM read_csv_auto('03-ops-tools/storefront/pages/samples/poly-audit-50-sample.csv')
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
  ROUND(100.0 * remote_roles_count / NULLIF(open_roles_count, 0), 1) AS remote_pct,
  ads_domain_bound_creatives
FROM read_csv_auto('03-ops-tools/storefront/pages/samples/b2b-verified-coverage.csv')
WHERE in_ats_pool AND in_ads_pool AND NOT ads_active
ORDER BY open_roles_count DESC, remote_roles_count DESC, domain ASC
LIMIT 15;
```

### Q5 — ATS Platform Engineering Velocity (Ashby vs Greenhouse vs Lever vs Workday)

Benchmarks all `412` strict-v4 ATS boards (`275` Ashby, `107` Greenhouse, `21` Lever, `9` Workday) across open roles, remote share (`55.58%` Ashby vs `18.52%` Greenhouse), and engineering-to-GTM sampling ratios.

```sql
SELECT
  ats_platform,
  COUNT(*) AS verified_companies,
  SUM(open_roles_count) AS total_open_roles,
  ROUND(AVG(open_roles_count), 2) AS avg_open_roles,
  ROUND(100.0 * SUM(remote_roles_count) / NULLIF(SUM(open_roles_count), 0), 2) AS remote_role_pct
FROM read_csv_auto('03-ops-tools/storefront/pages/samples/b2b-verified-coverage.csv')
WHERE in_ats_pool AND ats_platform IS NOT NULL AND ats_platform != ''
GROUP BY ats_platform
ORDER BY verified_companies DESC, ats_platform ASC;
```

### Q6 — High-Intensity Google Ads SaaS Scalers

Filters active Field-14 ad scalers with at least `40` domain-bound US Paid Search creatives (`campfire.ai`, `deepgram.com`, `numeral.com`, `salt.security` at `120` creatives each) and joins creative formats from `ads-radar-25-sample.csv`.

```sql
WITH sample_ads AS (
  SELECT
    target_domain,
    COUNT(*) AS sample_csv_creatives,
    string_agg(DISTINCT creative_format, ',') AS sample_formats
  FROM read_csv_auto('03-ops-tools/storefront/pages/samples/ads-radar-25-sample.csv')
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
FROM read_csv_auto('03-ops-tools/storefront/pages/samples/b2b-verified-coverage.csv') b
LEFT JOIN sample_ads a ON a.target_domain = b.domain
WHERE b.ads_active AND b.ads_domain_bound_creatives >= 40
ORDER BY b.ads_domain_bound_creatives DESC, b.open_roles_count DESC, b.domain ASC
LIMIT 20;
```

### Q7 — Dual-Blitzscaler Hiring x Ad Density Matrix

Partitions all `872` verified B2B domains (`13,598` open roles, `4,161` remote roles, `13,253` Field-14 creatives) into the 5 GTM quadrants (`208` dual-blitzscalers carry `9,414` open roles + `6,194` ad creatives = `15,608` combined signal mass).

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
  FROM read_csv_auto('03-ops-tools/storefront/pages/samples/b2b-verified-coverage.csv')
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

Ranks all `33` self-serve `/checkout/` slices (`30` instant catalog slices + `3` custom live harvest slices) by USD per verified catalog row (`poly-audit-50:cohort:trap_mm_arb_wash` at `$0.0883/row`, `ads-radar-25:catalog:field14_domain_bound` at `$0.1300/row`, `b2b-intent-matrix:catalog:all_quadrants` at `$0.1709/row`).

```sql
WITH raw_doc AS (
  SELECT slices FROM read_json_auto('03-ops-tools/storefront/pages/checkout/sample-slices.json')
),
kv AS (
  SELECT
    unnest(json_keys(slices)) AS slice_id,
    slices
  FROM raw_doc
),
parsed AS (
  SELECT
    slice_id,
    json_extract_string(slices, '$."' || slice_id || '".sku') AS sku,
    CAST(json_extract(slices, '$."' || slice_id || '".price_usd') AS BIGINT) AS price_usd,
    COALESCE(
      CAST(json_extract(slices, '$."' || slice_id || '".catalog_universe_rows') AS BIGINT),
      CAST(json_extract(slices, '$."' || slice_id || '".matched_total') AS BIGINT)
    ) AS verified_rows,
    CAST(json_extract(slices, '$."' || slice_id || '".preview_slice_rows') AS BIGINT) AS preview_slice_rows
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

Run this **V16-01** block in any environment with `polars` installed. It verifies all 4 pinned SHA-256 digests first and aborts immediately on any checksum mismatch:

```bash
(
  set -euo pipefail
  printf '%s  %s\n' \
    "4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa" "03-ops-tools/storefront/pages/samples/ads-radar-25-sample.csv" \
    "164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64" "03-ops-tools/storefront/pages/samples/ats-snapshot-25-sample.csv" \
    "df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7" "03-ops-tools/storefront/pages/samples/b2b-verified-coverage.csv" \
    "92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d" "03-ops-tools/storefront/pages/samples/poly-audit-50-sample.csv" \
    | shasum -a 256 -c -

  PYTHONDONTWRITEBYTECODE=1 python3 -B -c "
import json
from pathlib import Path
import polars as pl

samples = Path('03-ops-tools/storefront/pages/samples')
doc = json.loads(Path('03-ops-tools/storefront/pages/checkout/sample-slices.json').read_text(encoding='utf-8'))
assert isinstance(doc.get('totals'), dict) and doc['totals'].get('slices') == 33

poly = pl.read_csv(samples / 'poly-audit-50-sample.csv')
b2b = pl.read_csv(samples / 'b2b-verified-coverage.csv')
ads = pl.read_csv(samples / 'ads-radar-25-sample.csv')

# Q1: Polymarket 500ms/2000ms copy survival by sector
q1_rows = [
    {'sector': r[2], 'matched': s['matched_total'], 'pnl_500ms': r[7], 'pnl_2000ms': r[8], 'fee_ill': r[9]}
    for sid, s in doc['slices'].items() if sid.startswith('poly-audit-50:sector:') for r in s['rows']
]
q1 = (pl.DataFrame(q1_rows).group_by(['sector', 'matched'])
      .agg([pl.len().alias('preview_wallets'), (pl.col('pnl_500ms') > 0).sum().alias('survive_500ms'),
            (pl.col('pnl_2000ms') > 0).sum().alias('survive_2000ms'), pl.col('fee_ill').sum().alias('fee_illusion_cnt')])
      .sort(['survive_2000ms', 'matched'], descending=[True, True]))

# Q2: Top-200 Kelly & pre-fee overbetting traps
q2 = (poly.filter(pl.col('leaderboard_rank') <= 200)
      .with_columns((pl.col('nominal_pre_fee_realized_pnl_usd') - pl.col('conservative_fee_drag_upper_usd')).alias('net_post_fee_pnl_usd'))
      .with_columns(pl.when((pl.col('nominal_pre_fee_realized_pnl_usd') > 0) & (pl.col('net_post_fee_pnl_usd') <= 0))
                    .then(pl.lit('FEE_FLIP_OVERBET_TRAP')).otherwise(pl.lit('OTHER')).alias('verdict'))
      .select(['user_name', 'leaderboard_rank', 'nominal_pre_fee_realized_pnl_usd', 'conservative_fee_drag_upper_usd', 'net_post_fee_pnl_usd', 'verdict'])
      .sort(['verdict', 'net_post_fee_pnl_usd']))

# Q3: NegRisk conversion bleed vs gross spread
q3 = (poly.with_columns((pl.col('split_events') + pl.col('merge_events') + pl.col('conversion_events')).alias('negrisk_ops'))
      .with_columns(pl.when(pl.col('negrisk_ops') > 0).then(pl.lit('negrisk_split_merge_active'))
                    .when(pl.col('two_sided_conditions') > 0).then(pl.lit('two_sided_mm_no_split_merge'))
                    .otherwise(pl.lit('directional_clean_flow')).alias('flow_regime'))
      .group_by('flow_regime').agg([pl.len().alias('wallets'), pl.col('negrisk_ops').sum(),
                                    pl.col('nominal_pre_fee_realized_pnl_usd').sum().round(2).alias('gross_spread_pnl_usd'),
                                    pl.col('conservative_fee_drag_upper_usd').sum().round(2).alias('fee_bleed_usd')])
      .sort('negrisk_ops', descending=True))

# Q4: B2B zero-ad stealth hiring leaders
q4 = (b2b.filter(pl.col('in_ats_pool') & pl.col('in_ads_pool') & (~pl.col('ads_active')))
      .sort(['open_roles_count', 'remote_roles_count'], descending=True).head(15))

# Q5: ATS platform velocity (Ashby vs Greenhouse vs Lever vs Workday)
q5 = (b2b.filter(pl.col('in_ats_pool') & (pl.col('ats_platform') != ''))
      .group_by('ats_platform').agg([pl.len().alias('verified_companies'), pl.col('open_roles_count').sum().alias('total_open_roles'),
                                     (100.0 * pl.col('remote_roles_count').sum() / pl.col('open_roles_count').sum()).round(2).alias('remote_role_pct')])
      .sort('verified_companies', descending=True))

# Q6: High-intensity Google Ads SaaS scalers
q6 = (b2b.filter(pl.col('ads_active') & (pl.col('ads_domain_bound_creatives') >= 40))
      .join(ads.group_by('target_domain').agg(pl.len().alias('sample_csv_creatives')), left_on='domain', right_on='target_domain', how='left')
      .sort(['ads_domain_bound_creatives', 'open_roles_count'], descending=True).head(20))

# Q7: Dual-blitzscaler hiring x ad density matrix
q7 = (b2b.with_columns(
          pl.when(pl.col('in_ats_pool') & pl.col('ads_active')).then(pl.lit('dual_blitzscaler'))
          .when(pl.col('in_ats_pool') & pl.col('in_ads_pool') & (~pl.col('ads_active'))).then(pl.lit('stealth_hiring_zero_ads'))
          .when(pl.col('in_ats_pool') & (~pl.col('in_ads_pool'))).then(pl.lit('hiring_ads_unprobed'))
          .when((~pl.col('in_ats_pool')) & pl.col('ads_active')).then(pl.lit('paid_ads_no_ats'))
          .otherwise(pl.lit('quiet_verified')).alias('gtm_quadrant'))
      .group_by('gtm_quadrant').agg([pl.len().alias('companies'), pl.col('open_roles_count').sum().alias('total_open_roles'),
                                     pl.col('ads_domain_bound_creatives').sum().alias('total_ad_creatives')])
      .sort('total_open_roles', descending=True))

# Q8: Full 33-slice price-per-verified-row ROI ranking
q8_rows = [
    {'slice_id': sid, 'sku': s['sku'], 'price_usd': s['price_usd'],
     'verified_rows': s.get('catalog_universe_rows') or s.get('matched_total', 0)}
    for sid, s in doc['slices'].items()
]
q8 = (pl.DataFrame(q8_rows)
      .with_columns(pl.when(pl.col('verified_rows') > 0)
                    .then((pl.col('price_usd') / pl.col('verified_rows')).round(4)).otherwise(None).alias('usd_per_verified_row'))
      .sort(['usd_per_verified_row', 'slice_id'], nulls_last=True))

for idx, df in enumerate((q1, q2, q3, q4, q5, q6, q7, q8), 1):
    print(f'=== Polars Q{idx} ({df.height} rows) ===')
    print(df.head(5))
"
)
```

---

## 5. V10-03 / V19-03 Compliant Local Matching & Quote Ordering Commands

After reviewing the empirical query outputs, match your own targets 100% offline or compose a channel-separated quote link (private email uses single recipient `tibo95271@gmail.com` with `subject` and `body` keys only; public GitHub Issue uses salted cohort hashes with zero private target names or private-email-only promises):

```bash
(
  set -euo pipefail

  # 1. Offline B2B domain overlap check (0 network imports; private targets never leave your machine)
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/match_my_targets.py match-domains --domains stripe.com,vercel.com --rail base-usdc

  # 2. Offline Polymarket cohort filter by sector and max copy latency
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/match_my_targets.py match-polymarket --sector sports --max-latency-ms 2000 --rail base-usdc

  # 3. Offline SHA-256 verification of local samples and all 33 checkout slices
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/quote_and_verify.py verify-local --json

  # 4. Private email quote (V10-03 / V19-03: single recipient, subject/body only, private reply channel)
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/quote_and_verify.py quote --slice poly-audit-50:cohort:latency_2s_resilient --rail base-usdc --channel email

  # 5. Public GitHub Issue quote (V10-03: public thread reply only, zero private target lists)
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/quote_and_verify.py quote --slice b2b-intent-matrix:catalog:all_quadrants --rail base-usdc --channel issue
)
```
