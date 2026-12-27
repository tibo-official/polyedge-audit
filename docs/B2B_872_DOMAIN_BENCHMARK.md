# B2B 872-Domain Verified ABM Vertical Benchmark (Hiring Velocity x US Paid Search Ads)

> **Target Buyers**: B2B ABM, RevOps, and Clay / Apollo power users · **Catalog Snapshot (UTC)**: `2026-12-26T12:34:22Z` · **Corpus**: `872` verified B2B domains (`412` bound ATS boards · `454` Field-14 active US Google Ads advertisers · `208` dual-signal domains) · **Zero Public Wallets (`V27-02`)** · **No Upfront Payment on Custom Harvests (`V27-01`)**

## 1. Executive Census Across All 872 Verified B2B Domains

Every integer and ratio in this benchmark is deterministically computed from the pinned read-only storefront corpus (`b2b-verified-coverage.csv`, `ads-radar-25-sample.csv`, `ats-snapshot-25-sample.csv`, and `sample-slices.json`) with zero fabricated counts:

| Metric | Observed Value | Share / Basis |
| --- | ---: | --- |
| Verified B2B domains (`b2b-verified-coverage.csv`) | `872` | `100.00%` unique (`872` distinct domains) |
| Verified ATS job boards (`in_ats_pool=true`) | `412` | `47.25%` of `872` (`460` non-ATS = `52.75%`) |
| Google Ads probed (`in_ads_pool=true`) | `768` | `88.07%` of `872` (`104` unprobed = `11.93%`) |
| Active US Google Ads (`ads_active=true`) | `454` | `52.06%` of `872` · `59.11%` of `768` probed |
| Verified-zero Google Ads (`in_ads_pool=true, ads_active=false`) | `314` | `40.89%` of `768` probed |
| Dual-signal domains (`ATS + Active US Google Ads`) | `208` | `23.85%` of `872` (`63` high-intensity blitzscalers with `>=15` roles & `>=25` creatives) |
| Total open ATS roles | `13,598` | `4,161` remote (`30.60%` weighted remote share) |
| Total Field-14 domain-bound US ad creatives | `13,253` | Across `454` active advertisers (mean `29.19`, median `34.0`) |
| Storefront precomputed slices (`sample-slices.json`) | `33` | `20` B2B slices · `346` total preview rows |

### Five GTM Intent Quadrants (`872` Domains)

| GTM Quadrant | Domains | Share of `872` | Open Roles | Remote Roles | Remote % | Ad Creatives | Creative Share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dual_blitzscaler` — Dual Blitzscaler (Verified ATS + Active US Google Ads) | `208` | `23.85%` | `9,414` | `3,026` | `32.14%` | `6,194` | `46.74%` |
| `stealth_hiring_zero_ads` — Stealth Hiring (Verified ATS + Probed Zero Ads) | `100` | `11.47%` | `789` | `242` | `30.67%` | `0` | `0.00%` |
| `hiring_ads_unprobed` — Hiring, Ads Unprobed (Verified ATS + Ads Not Yet Probed) | `104` | `11.93%` | `3,395` | `893` | `26.30%` | `0` | `0.00%` |
| `paid_ads_no_ats` — Paid Ads, No ATS (Active US Google Ads + No Bound ATS Board) | `246` | `28.21%` | `0` | `0` | `0.00%` | `7,059` | `53.26%` |
| `quiet_verified` — Quiet Verified (Probed Zero Ads + No Bound ATS Board) | `214` | `24.54%` | `0` | `0` | `0.00%` | `0` | `0.00%` |

- **High-Intensity Dual-Blitzscaler Tier (`open_roles_count >= 15 AND ads_domain_bound_creatives >= 25`)**: **`63` companies** (`30.29%` of all `208` dual-signal accounts) drive **`7,069` open roles** (`2,046` remote = `28.94%`) and **`2,979` US paid-search creatives** — split exclusively between **Ashby** (`34` companies, `69.97%` remote) and **Greenhouse** (`29` companies, `15.70%` remote).

## 2. Active Google Ads Creative Distribution (`454` Advertisers + `20`-Row Deep Preview)

Across `454` active B2B advertisers (`13,253` Field-14 domain-bound US creatives), per-domain creative counts span **`1` to `120`** (mean **`29.19`**, p25 **`10.0`**, median **`34.0`**, p75 **`40.0`**, p90 **`40.0`**). Because Google Ads Transparency Center returns `40` creatives per RPC page, `40` and `120` mark verified pagination floors (`>=40` and `>=120`).

| Creative Volume Bucket | Active Domains | Share of `454` | Total Creatives | Share of `13,253` | Operational Interpretation |
| --- | ---: | ---: | ---: | ---: | --- |
| `1-5` | `77` | `16.96%` | `193` | `1.46%` | Early paid-search tests |
| `6-15` | `82` | `18.06%` | `842` | `6.35%` | Targeted core-keyword campaigns |
| `16-39` | `74` | `16.30%` | `1,843` | `13.91%` | Scaled multi-variant search programs |
| `40 (page-1 RPC floor)` | `189` | `41.63%` | `7,560` | `57.04%` | Page-1 Google Ads Transparency lower bound (>=40 creatives) |
| `41-119` | `22` | `4.85%` | `1,615` | `12.19%` | Multi-page / multi-advertiser creative portfolios |
| `120 (3-page RPC floor)` | `10` | `2.20%` | `1,200` | `9.05%` | 3-page RPC ceiling lower bound (>=120 creatives) |

### Deep Preview Audit (`ads-radar-25-sample.csv` · `20` Rows / `10` Domains)

- **Field-14 Domain Binding Integrity**: **`20/20` (`100.00%`)** satisfy `target_domain == matched_domain_f14` across `US` region (`20/20`).
- **Creative Format Mix**: **`TEXT`: `15` (`75.00%`)** · **`VIDEO`: `5` (`25.00%`)** (video active on `anthropic.com`, `shopify.com`, and `stripe.com`).
- **Multi-Entity DBA Capture (`11` Advertiser IDs across `10` Domains)**: `notion.so` resolves to `2` distinct external advertiser entities in the 20-row sample, demonstrating why Field-14 domain binding catches partner/agency spend missed by naive legal-name lookups.

| Preview Domain | Sample Rows | Formats | Distinct Adv IDs | Corpus Open Roles | Corpus Ads Creatives | ATS Vendor |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| `anthropic.com` | `2` | `VIDEO` | `1` | `736` | `7` | `greenhouse` |
| `cloudflare.com` | `2` | `TEXT` | `1` | `542` | `40` | `greenhouse` |
| `datadoghq.com` | `2` | `TEXT` | `1` | `375` | `40` | `greenhouse` |
| `figma.com` | `2` | `TEXT` | `1` | `152` | `40` | `greenhouse` |
| `linear.app` | `2` | `TEXT` | `1` | `30` | `15` | `ashby` |
| `notion.so` | `2` | `TEXT` | `2` | `0` | `3` | `none` |
| `openai.com` | `2` | `TEXT` | `1` | `0` | `40` | `none` |
| `shopify.com` | `2` | `VIDEO` | `1` | `n/a (sample-only)` | `n/a (sample-only)` | `sample-only` |
| `stripe.com` | `2` | `TEXT, VIDEO` | `1` | `721` | `40` | `greenhouse` |
| `vercel.com` | `2` | `TEXT` | `1` | `0` | `40` | `none` |

## 3. ATS Vendor Shares (`Ashby`, `Greenhouse`, `Lever`, `Workday`, & `Workable` V27-01 Disclosure)

Among all `412` strongly bound ATS job boards in the `872`-domain census, **Ashby** leads board count (`275` boards, `66.75%` of ATS pool, `55.58%` remote), while **Greenhouse** leads total hiring volume (`8,554` open roles, `62.91%` of all `13,598` open roles, `18.52%` remote). **Workable** has **`0` precomputed boards** in the v4 catalog and is explicitly flagged `no_pay_until_sample_confirmed: true` per `codex V27-01`.

| ATS Vendor | Boards | Share of `412` | Share of `872` | Open Roles | Remote % | Dual-Active Ads | Ads Overlap | Creatives | Stock Status (`V27-01`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **Ashby** (`ashby`) | `275` | `66.75%` | `31.54%` | `4,451` | `55.58%` | `144` | `52.36%` | `4,025` | `live_stock` |
| **Greenhouse** (`greenhouse`) | `107` | `25.97%` | `12.27%` | `8,554` | `18.52%` | `55` | `51.40%` | `1,864` | `live_stock` |
| **Lever** (`lever`) | `21` | `5.10%` | `2.41%` | `294` | `18.71%` | `9` | `42.86%` | `305` | `live_stock` |
| **Workday** (`workday`) | `9` | `2.18%` | `1.03%` | `299` | `16.05%` | `0` | `0.00%` | `0` | `live_stock` |
| **Workable** (`workable`) | `0` | `0.00%` | `0.00%` | `0` | `0.00%` | `0` | `0.00%` | `0` | `zero_stock_custom_harvest` (`no_pay`) |

**ATS Domain-Binding Provenance (`412` Boards)**: `website_board_link`: `332` (`80.58%`) · `job_url_domain`: `43` (`10.44%`) · `first_party_job_id_url`: `15` (`3.64%`) · `website_redirect`: `9` (`2.18%`) · `website_script_json_url`: `9` (`2.18%`) · `seed_bundle`: `4` (`0.97%`).

## 4. Open ATS Engineering vs. GTM Role Distributions (`412` Boards + `20`-Row Deep Preview + Slice Samples)

Across `412` hiring boards (`13,598` open roles; mean **`33.00`**, median **`10.0`**, p75 **`26.2`**, p90 **`67.3`**, max **`736`**), headcount velocity separates stealth builders from late-stage GTM blitzscalers:

| Open-Roles Bucket | Boards | Share of `412` | Open Roles | Share of `13,598` |
| --- | ---: | ---: | ---: | ---: |
| `1-5` roles | `126` | `30.58%` | `369` | `2.71%` |
| `6-15` roles | `137` | `33.25%` | `1,281` | `9.42%` |
| `16-49` roles | `99` | `24.03%` | `2,812` | `20.68%` |
| `50-99` roles | `22` | `5.34%` | `1,606` | `11.81%` |
| `100+` roles | `28` | `6.80%` | `7,530` | `55.38%` |

### Remote-Work Tier Breakdown (`412` ATS Boards)

| Remote Tier | Boards | Share of `412` | Open Roles | Remote Roles |
| --- | ---: | ---: | ---: | ---: |
| 0% (on-site / hybrid) | `122` | `29.61%` | `2,407` | `0` |
| 1%-49% (partially remote) | `121` | `29.37%` | `7,600` | `935` |
| 50%-99% (remote-leaning) | `68` | `16.50%` | `2,116` | `1,751` |
| 100% (remote-first) | `101` | `24.51%` | `1,475` | `1,475` |

### Deep Job-Posting Audit (`ats-snapshot-25-sample.csv` · `20` Rows / `10` Domains)

- **Functional Split (`20` Live Job Rows)**: **GTM / Revenue / Growth**: `14` (`70.00%`) · **Engineering / AI Research**: `4` (`20.00%`) · **Operations / Admin**: `2` (`10.00%`).
- **Platform & Remote Mix (`20` Rows)**: `greenhouse=12`, `ashby=6`, `lever=2` · `4` remote (`20.00%`) vs `16` on-site/hybrid.

### Engineering vs. GTM Role Ratios Across Storefront Preview Slices (`sample-slices.json`)

| Slice Cohort | Matched Boards | Preview Boards | Sampled Roles | Eng Sampled (%) | GTM Sampled (%) | Eng:GTM Ratio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Platform: **Ashby** (`ats-snapshot-25:platform:ashby`) | `275` | `12` | `300` | `133` (`44.33%`) | `110` (`36.67%`) | `1.21x` |
| Platform: **Greenhouse** (`ats-snapshot-25:platform:greenhouse`) | `107` | `12` | `300` | `46` (`15.33%`) | `199` (`66.33%`) | `0.23x` |
| Platform: **Lever** (`ats-snapshot-25:platform:lever`) | `21` | `12` | `176` | `66` (`37.50%`) | `57` (`32.39%`) | `1.16x` |
| Platform: **Workday** (`ats-snapshot-25:platform:workday`) | `9` | `9` | `194` | `93` (`47.94%`) | `55` (`28.35%`) | `1.69x` |
| Quadrant: **Dual blitzscaler: hiring + active Google Ads** (`ats-snapshot-25:quadrant:dual_blitzscaler`) | `208` | `12` | `300` | `50` (`16.67%`) | `195` (`65.00%`) | `0.26x` |
| Quadrant: **Hiring, Google Ads not yet probed** (`ats-snapshot-25:quadrant:hiring_ads_unprobed`) | `104` | `12` | `300` | `86` (`28.67%`) | `143` (`47.67%`) | `0.60x` |
| Quadrant: **Stealth hiring: open roles, verified zero ads** (`ats-snapshot-25:quadrant:stealth_hiring_zero_ads`) | `100` | `12` | `244` | `78` (`31.97%`) | `76` (`31.15%`) | `1.03x` |

## 5. Top Ad-to-Hiring Ratios (`208` Dual-Signal Domains)

Measuring **`ads_domain_bound_creatives / open_roles_count`** across all `208` dual-signal accounts surfaces lean-team heavy paid-search spenders (`23` ATS-bound companies at `>=10.0x`, and `161` active advertisers overall at `>=20.0x` when including `154` non-ATS accounts with `>=20` creatives):

### Top 15 Ad-Heavy / Lean-Hiring Dual-Signal Accounts (`creatives / open_roles`)

| Rank | Domain | ATS Vendor | US Ad Creatives | Open Roles | Remote Roles | Creatives / Role |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| `1` | `close.com` | `ashby` | `118` | `1` | `1` | **`118.00x`** |
| `2` | `fly.io` | `lever` | `40` | `1` | `1` | **`40.00x`** |
| `3` | `liveflow.com` | `ashby` | `40` | `1` | `0` | **`40.00x`** |
| `4` | `useparagon.com` | `ashby` | `40` | `1` | `1` | **`40.00x`** |
| `5` | `govdash.com` | `ashby` | `40` | `2` | `1` | **`20.00x`** |
| `6` | `netlify.com` | `greenhouse` | `40` | `2` | `2` | **`20.00x`** |
| `7` | `zapier.com` | `ashby` | `40` | `2` | `2` | **`20.00x`** |
| `8` | `vapi.ai` | `ashby` | `79` | `4` | `4` | **`19.75x`** |
| `9` | `veriff.com` | `greenhouse` | `115` | `6` | `4` | **`19.17x`** |
| `10` | `pirros.com` | `ashby` | `34` | `2` | `0` | **`17.00x`** |
| `11` | `popl.co` | `ashby` | `88` | `6` | `6` | **`14.67x`** |
| `12` | `dili.com` | `ashby` | `14` | `1` | `1` | **`14.00x`** |
| `13` | `mastra.ai` | `ashby` | `14` | `1` | `1` | **`14.00x`** |
| `14` | `quartzy.com` | `lever` | `40` | `3` | `2` | **`13.33x`** |
| `15` | `quicknode.com` | `ashby` | `40` | `3` | `3` | **`13.33x`** |

### Top 10 Hiring-Heavy / Under-Advertised Dual-Signal Accounts (`open_roles / creatives`)

| Rank | Domain | ATS Vendor | Open Roles | US Ad Creatives | Roles / Creative |
| ---: | --- | --- | ---: | ---: | ---: |
| `1` | `anthropic.com` | `greenhouse` | `736` | `7` | **`105.14x`** |
| `2` | `shepherdinsurance.com` | `ashby` | `24` | `1` | **`24.00x`** |
| `3` | `focal.systems` | `greenhouse` | `21` | `1` | **`21.00x`** |
| `4` | `stripe.com` | `greenhouse` | `721` | `40` | **`18.02x`** |
| `5` | `databricks.com` | `greenhouse` | `719` | `40` | **`17.98x`** |
| `6` | `signoz.io` | `ashby` | `17` | `1` | **`17.00x`** |
| `7` | `cloudflare.com` | `greenhouse` | `542` | `40` | **`13.55x`** |
| `8` | `maymobility.com` | `greenhouse` | `37` | `3` | **`12.33x`** |
| `9` | `mongodb.com` | `greenhouse` | `441` | `40` | **`11.03x`** |
| `10` | `arqfinance.com` | `ashby` | `41` | `4` | **`10.25x`** |

## 6. 1-Command Local & Zero-Clone Verification Recipes

Verify every CSV SHA-256 digest and reproduce these exact counts before requesting a quote — zero API keys, zero wallet prompts, zero data upload:

### Recipe A — 10-Second Offline Cloner Quickstart (`scripts/try_in_10_seconds.py`)

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/try_in_10_seconds.py --self-test
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/try_in_10_seconds.py --domain stripe.com
```

Source: [`scripts/try_in_10_seconds.py`](https://github.com/tibo-official/polyedge-audit/blob/main/scripts/try_in_10_seconds.py) ([Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/scripts/try_in_10_seconds.py)).

### Recipe B — Offline ABM Target Overlap Matcher (`scripts/match_my_targets.py`, `0` Network Calls)

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/match_my_targets.py --self-test
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/match_my_targets.py match-domains --domains stripe.com,close.com,vercel.com --rail base-usdc
```

Source: [`scripts/match_my_targets.py`](https://github.com/tibo-official/polyedge-audit/blob/main/scripts/match_my_targets.py) ([Raw](https://raw.githubusercontent.com/tibo-official/polyedge-audit/main/scripts/match_my_targets.py)).

### Recipe C — Zero-Clone SHA-256-Pinned Public Gist #16 (`e8511ce09366e0d1a81cf0c30becfc58`)

```bash
(
  set -euo pipefail
  dir="$(mktemp -d)"
  trap 'rm -rf "$dir"' EXIT
  curl -fsSL -o "$dir/audit_b2b_blitzscaler_ad_efficiency.py" "https://gist.githubusercontent.com/tibo-official/e8511ce09366e0d1a81cf0c30becfc58/raw/audit_b2b_blitzscaler_ad_efficiency.py"
  printf '%s  %s\n' "737cb996a78b9d2fe1eeb0499d7379d0cedecf14e962c5aa8237ab2f701798d7" "$dir/audit_b2b_blitzscaler_ad_efficiency.py" | shasum -a 256 -c -
  PYTHONDONTWRITEBYTECODE=1 python3 -B "$dir/audit_b2b_blitzscaler_ad_efficiency.py" --self-test --json
  PYTHONDONTWRITEBYTECODE=1 python3 -B "$dir/audit_b2b_blitzscaler_ad_efficiency.py" --fetch-live --top 15
)
```

Source: [Public Gist #16 (`audit_b2b_blitzscaler_ad_efficiency.py`)](https://gist.github.com/tibo-official/e8511ce09366e0d1a81cf0c30becfc58) ([Raw](https://gist.githubusercontent.com/tibo-official/e8511ce09366e0d1a81cf0c30becfc58/raw/audit_b2b_blitzscaler_ad_efficiency.py) · SHA-256 `737cb996a78b9d2fe1eeb0499d7379d0cedecf14e962c5aa8237ab2f701798d7`).

## 7. Exact SKU Ordering Paths & Zero-Upfront-Payment Custom Harvest (`V27-01` `no_pay`)

All live SKU prices and pre-filled scope links below are pinned directly to `sample-slices.json` (live storefront list pricing; receive addresses are **never** published on public GitHub Issues or docs and arrive only inside private confirmed quotes):

| SKU | Live Flat Price (`sample-slices.json`) | Deliverable Scope | Anchor Slice & Ticket | Ordering Links (Zero-Wallet Issue Form v7 · Private Email) |
| --- | ---: | --- | --- | --- |
| **`ATS-SNAPSHOT-25`** | **`$39`** | Up to 25 verified company job boards, 15-col CSV + JSONL | `ats-snapshot-25:platform:ashby` (`INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8`) | [Checkout](https://tibo-official.github.io/checkout/#checkout=ats-snapshot-25:platform:ashby) · [GitHub Issue Form v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%20%C2%B7%20ATS-SNAPSHOT-25%20%C2%B7%20ATS-ASHBY%20%C2%B7%20ATS%20platform%20%3D%20Ashby&sku=ATS-SNAPSHOT-25%20%28%2439%20flat%20%E2%80%94%20up%20to%2025%20company%20job%20boards%2C%2015-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%0ASKU%3A%20ATS-SNAPSHOT-25%0AScope%3A%20ATS%20platform%20%3D%20Ashby%20%28ats-snapshot-25%3Aplatform%3Aashby%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARow%20counts%3A%20preview_slice_rows%3D12%3B%20slice_matched_rows%3D275%0ADigests%20%28first%2016%20hex%29%3A%20preview_rows_sha256%3D47cd7ce955b9421d%20%28preview%20rows%20only%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dats-snapshot-25%3Aplatform%3Aashby%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0AReply%20channel%3A%20public%20GitHub%20Issue.%20The%20quote%20reply%20will%20be%20posted%20on%20this%20public%20GitHub%20Issue%20thread%2C%20visible%20to%20anyone.%0APrivate%20alternative%3A%20for%20private%20domain%20cohorts%2C%20switch%20to%20mailto%3Atibo95271%40gmail.com%20instead%20of%20this%20public%20Issue.) · [Private `mailto:`](mailto:tibo95271@gmail.com?subject=INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%20%7C%20Private%20quote%20%7C%20ATS-SNAPSHOT-25%20%7C%20ATS-ASHBY%20%7C%20ATS%20platform%20%3D%20Ashby&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%0ASKU%3A%20ATS-SNAPSHOT-25%0AScope%3A%20ATS%20platform%20%3D%20Ashby%20%28ats-snapshot-25%3Aplatform%3Aashby%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARow%20counts%3A%20preview_slice_rows%3D12%3B%20slice_matched_rows%3D275%0ADigests%20%28first%2016%20hex%29%3A%20preview_rows_sha256%3D47cd7ce955b9421d%20%28preview%20rows%20only%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dats-snapshot-25%3Aplatform%3Aashby%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0AReply%20channel%3A%20private%20email.%20Please%20send%20the%20quote%20by%20private%20email%20reply%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) |
| **`ADS-RADAR-25`** | **`$59`** | Up to 25 Field-14 domain-bound Google Ads domains, 13-col CSV + JSONL | `ads-radar-25:catalog:field14_domain_bound` (`INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA`) | [Checkout](https://tibo-official.github.io/checkout/#checkout=ads-radar-25:catalog:field14_domain_bound) · [GitHub Issue Form v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%20%C2%B7%20ADS-RADAR-25%20%C2%B7%20ADS-F14%20%C2%B7%20Catalog%20scope%20%3D%20Field%2014%20domain-bound%20US%20Paid%20Search%20Ads%20creatives&sku=ADS-RADAR-25%20%28%2459%20flat%20%E2%80%94%20up%20to%2025%20Google%20Ads%20Transparency%20domains%2C%2013-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%0ASKU%3A%20ADS-RADAR-25%0AScope%3A%20Catalog%20scope%20%3D%20Field%2014%20domain-bound%20US%20Paid%20Search%20Ads%20creatives%20%28ads-radar-25%3Acatalog%3Afield14_domain_bound%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARow%20counts%3A%20preview_slice_rows%3D12%3B%20public_sample_csv_rows%3D20%3B%20catalog_universe_rows%3D454%20%28Field-14%20active%20ad%20domains%29%0ADigests%20%28first%2016%20hex%29%3A%20preview_rows_sha256%3Dc30b8f5e1da3ccc0%20%28preview%20rows%20only%29%3B%20public_sample_csv_sha256%3D4f9049ba5d4ee8a7%20%28full%20public%20sample%20CSV%20file%20bytes%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dads-radar-25%3Acatalog%3Afield14_domain_bound%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0AReply%20channel%3A%20public%20GitHub%20Issue.%20The%20quote%20reply%20will%20be%20posted%20on%20this%20public%20GitHub%20Issue%20thread%2C%20visible%20to%20anyone.%0APrivate%20alternative%3A%20for%20private%20domain%20cohorts%2C%20switch%20to%20mailto%3Atibo95271%40gmail.com%20instead%20of%20this%20public%20Issue.) · [Private `mailto:`](mailto:tibo95271@gmail.com?subject=INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%20%7C%20Private%20quote%20%7C%20ADS-RADAR-25%20%7C%20ADS-F14%20%7C%20Catalog%20scope%20%3D%20Field%2014%20domain-bound%20US%20Paid%20Search%20Ads%20creatives&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%0ASKU%3A%20ADS-RADAR-25%0AScope%3A%20Catalog%20scope%20%3D%20Field%2014%20domain-bound%20US%20Paid%20Search%20Ads%20creatives%20%28ads-radar-25%3Acatalog%3Afield14_domain_bound%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARow%20counts%3A%20preview_slice_rows%3D12%3B%20public_sample_csv_rows%3D20%3B%20catalog_universe_rows%3D454%20%28Field-14%20active%20ad%20domains%29%0ADigests%20%28first%2016%20hex%29%3A%20preview_rows_sha256%3Dc30b8f5e1da3ccc0%20%28preview%20rows%20only%29%3B%20public_sample_csv_sha256%3D4f9049ba5d4ee8a7%20%28full%20public%20sample%20CSV%20file%20bytes%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dads-radar-25%3Acatalog%3Afield14_domain_bound%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0AReply%20channel%3A%20private%20email.%20Please%20send%20the%20quote%20by%20private%20email%20reply%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) |
| **`B2B-INTENT-25`** | **`$59`** | Up to 25 dual ATS + US Paid Search Ads domains, 22-col CSV + JSONL | `b2b-intent-25:quadrant:dual_blitzscaler` (`INQ-SELF-B2B-INTENT-25-GTM-DUAL-F17715D6`) | [Checkout](https://tibo-official.github.io/checkout/#checkout=b2b-intent-25:quadrant:dual_blitzscaler) · [GitHub Issue Form v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-B2B-INTENT-25-GTM-DUAL-F17715D6%20%C2%B7%20B2B-INTENT-25%20%C2%B7%20GTM-DUAL%20%C2%B7%20GTM%20quadrant%20%3D%20Dual%20blitzscaler%3A%20hiring%20%2B%20active%20US%20Paid%20Search%20Ads&sku=B2B-INTENT-25%20%28%2459%20flat%20%E2%80%94%20up%20to%2025%20dual%20ATS%20%2B%20US%20Paid%20Search%20Ads%20domains%2C%2022-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-25-GTM-DUAL-F17715D6%0ASKU%3A%20B2B-INTENT-25%0AScope%3A%20GTM%20quadrant%20%3D%20Dual%20blitzscaler%3A%20hiring%20%2B%20active%20Google%20Ads%20%28b2b-intent-25%3Aquadrant%3Adual_blitzscaler%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARow%20counts%3A%20preview_slice_rows%3D12%3B%20slice_matched_rows%3D208%0ADigests%20%28first%2016%20hex%29%3A%20preview_rows_sha256%3Df6493aa5410762c4%20%28preview%20rows%20only%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-25%3Aquadrant%3Adual_blitzscaler%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0AReply%20channel%3A%20public%20GitHub%20Issue.%20The%20quote%20reply%20will%20be%20posted%20on%20this%20public%20GitHub%20Issue%20thread%2C%20visible%20to%20anyone.%0APrivate%20alternative%3A%20for%20private%20domain%20cohorts%2C%20switch%20to%20mailto%3Atibo95271%40gmail.com%20instead%20of%20this%20public%20Issue.) · [Private `mailto:`](mailto:tibo95271@gmail.com?subject=INQ-SELF-B2B-INTENT-25-GTM-DUAL-F17715D6%20%7C%20Private%20quote%20%7C%20B2B-INTENT-25%20%7C%20GTM-DUAL%20%7C%20GTM%20quadrant%20%3D%20Dual%20blitzscaler%3A%20hiring%20%2B%20active%20US%20Paid%20Search%20Ads&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-25-GTM-DUAL-F17715D6%0ASKU%3A%20B2B-INTENT-25%0AScope%3A%20GTM%20quadrant%20%3D%20Dual%20blitzscaler%3A%20hiring%20%2B%20active%20Google%20Ads%20%28b2b-intent-25%3Aquadrant%3Adual_blitzscaler%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARow%20counts%3A%20preview_slice_rows%3D12%3B%20slice_matched_rows%3D208%0ADigests%20%28first%2016%20hex%29%3A%20preview_rows_sha256%3Df6493aa5410762c4%20%28preview%20rows%20only%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-25%3Aquadrant%3Adual_blitzscaler%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0AReply%20channel%3A%20private%20email.%20Please%20send%20the%20quote%20by%20private%20email%20reply%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) |
| **`B2B-INTENT-MATRIX`** | **`$149`** | Full 872-domain verified ATS + US Paid Search Ads matrix (all 5 quadrants), 22-col CSV + JSONL | `b2b-intent-matrix:catalog:all_quadrants` (`INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2`) | [Checkout](https://tibo-official.github.io/checkout/#checkout=b2b-intent-matrix:catalog:all_quadrants) · [GitHub Issue Form v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%20%C2%B7%20B2B-INTENT-MATRIX%20%C2%B7%20GTM-ALL%20%C2%B7%20Catalog%20scope%20%3D%20All%205%20GTM%20quadrants%20%28preview%3A%20top%2012%20dual-covered%20ATS%20%2B%20Ads%20domains%29&sku=B2B-INTENT-MATRIX%20%28%24149%20flat%20%E2%80%94%20full%20872-domain%20verified%20ATS%20%2B%20US%20Paid%20Search%20Ads%20matrix%2C%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%0ASKU%3A%20B2B-INTENT-MATRIX%0AScope%3A%20Catalog%20scope%20%3D%20All%205%20GTM%20quadrants%20%28preview%3A%20top%2012%20dual-covered%20ATS%20%2B%20Ads%20domains%29%20%28b2b-intent-matrix%3Acatalog%3Aall_quadrants%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARow%20counts%3A%20preview_slice_rows%3D12%3B%20public_sample_csv_rows%3D872%3B%20catalog_universe_rows%3D872%20%28verified%20B2B%20domains%29%0ADigests%20%28first%2016%20hex%29%3A%20preview_rows_sha256%3D9f2b0e72bcab40e2%20%28preview%20rows%20only%29%3B%20public_sample_csv_sha256%3Ddf27e7d2339c9da4%20%28full%20public%20sample%20CSV%20file%20bytes%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-matrix%3Acatalog%3Aall_quadrants%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0AReply%20channel%3A%20public%20GitHub%20Issue.%20The%20quote%20reply%20will%20be%20posted%20on%20this%20public%20GitHub%20Issue%20thread%2C%20visible%20to%20anyone.%0APrivate%20alternative%3A%20for%20private%20domain%20cohorts%2C%20switch%20to%20mailto%3Atibo95271%40gmail.com%20instead%20of%20this%20public%20Issue.) · [Private `mailto:`](mailto:tibo95271@gmail.com?subject=INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%20%7C%20Private%20quote%20%7C%20B2B-INTENT-MATRIX%20%7C%20GTM-ALL%20%7C%20Catalog%20scope%20%3D%20All%205%20GTM%20quadrants%20%28preview%3A%20top%2012%20dual-covered%20ATS%20%2B%20Ads%20domains%29&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%0ASKU%3A%20B2B-INTENT-MATRIX%0AScope%3A%20Catalog%20scope%20%3D%20All%205%20GTM%20quadrants%20%28preview%3A%20top%2012%20dual-covered%20ATS%20%2B%20Ads%20domains%29%20%28b2b-intent-matrix%3Acatalog%3Aall_quadrants%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARow%20counts%3A%20preview_slice_rows%3D12%3B%20public_sample_csv_rows%3D872%3B%20catalog_universe_rows%3D872%20%28verified%20B2B%20domains%29%0ADigests%20%28first%2016%20hex%29%3A%20preview_rows_sha256%3D9f2b0e72bcab40e2%20%28preview%20rows%20only%29%3B%20public_sample_csv_sha256%3Ddf27e7d2339c9da4%20%28full%20public%20sample%20CSV%20file%20bytes%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-matrix%3Acatalog%3Aall_quadrants%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0AReply%20channel%3A%20private%20email.%20Please%20send%20the%20quote%20by%20private%20email%20reply%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) |
| **`CUSTOM-DOMAIN-LIST-HARVEST`** | **`$0` upfront (`no_pay`)** | Custom ABM domain list, Clay/Apollo CSV overlap, or Workable zero-stock live harvest (`no_pay_until_sample_confirmed: true`) | `codex V27-01` (`zero_stock_custom_harvest`) | [Public Scope Issue Form v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20Custom%20B2B%20ABM%20Cohort%20Scope%20%28V27-01%20No%20Upfront%20Payment%20%C2%B7%20Public%20Scope%20Only%29&sku=B2B-INTENT-25%20%28%2459%20flat%20%E2%80%94%20up%20to%2025%20dual%20ATS%20%2B%20US%20Paid%20Search%20Ads%20domains%2C%2022-col%20CSV%20%2B%20JSONL%29&targets=Request%20Type%3A%20Public%20Custom%20B2B%20ABM%20Scope%20Inquiry%20%28no_pay_until_sample_confirmed%29%0AStock%20Policy%20%28codex%20V27-01%29%3A%20no_pay_until_sample_confirmed%3A%20true%20%28zero%20upfront%20payment%20requested%20before%20sample%20row%20count%20confirmation%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APublic%20Scope%20Note%3A%20Specify%20public%20industry%20vertical%20or%20ATS%20vendor%20%28e.g.%2C%20Workable%20custom%20harvest%29%20%E2%80%94%20NEVER%20paste%20confidential%20domain%20lists%2C%20personal%20emails%2C%20or%20wallet%20addresses%20in%20this%20public%20GitHub%20Issue.%0APrivate%20domain%20list%20alternative%3A%20email%20tibo95271%40gmail.com%20directly%20for%20confidential%20ABM%20target%20lists.&network=Base%20%E2%80%94%20USDC%20%28default%29) · [Private `mailto:` (`<5m` reply)](mailto:tibo95271@gmail.com?subject=Private%20Custom%20Domain-List%20Harvest%20%28V27-01%20No%20Upfront%20Payment%29%20%7C%20B2B%20ABM%20Overlap%20%26%20Workable%2FOff-Catalog%20Scope&body=Request%20Type%3A%20Custom%20Domain-List%20%2F%20Off-Catalog%20Harvest%20%28no_pay_until_sample_confirmed%29%0AStock%20Policy%20%28codex%20V27-01%29%3A%20no_pay_until_sample_confirmed%3A%20true%20%28zero%20upfront%20payment%20until%20deliverable%20row%20count%20and%20sanitized%20preview%20sample%20are%20confirmed%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0AScope%3A%20Attach%20or%20paste%20your%20private%20ABM%20domain%20list%20%28Clay%20%2F%20Apollo%20CSV%20export%2C%20Workable%20boards%2C%20or%20custom%20target%20domains%29%0ADesired%20SKU%20tier%20after%20sample%20confirmation%3A%20ATS-SNAPSHOT-25%20%28%2439%29%20%2F%20ADS-RADAR-25%20%28%2459%29%20%2F%20B2B-INTENT-25%20%28%2459%29%20%2F%20B2B-INTENT-MATRIX%20%28%24149%29%0ASettlement%20Network%20%28after%20confirmation%20only%29%3A%20Base%20%E2%80%94%20USDC%0AReply%20channel%3A%20private%20email.%20Please%20send%20the%20verified%20overlap%20count%20and%20preview%20sample%20by%20private%20email%20reply%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) |

### Channel Privacy & Stock-Honesty Policy (`V10-03`, `V13-02`, `V27-01`, `V27-02`)

- **Zero Upfront Payment on Custom / Zero-Stock Harvests (`codex V27-01`)**: Requests containing private Clay/Apollo target domain lists, off-catalog domains, or **Workable** ATS boards (`0` precomputed rows in v4) are marked `no_pay_until_sample_confirmed: true`. No payment is requested until the desk verifies deliverable row counts and returns a sanitized preview sample.
- **Public vs. Private Channel Separation (`V10-03` & `V13-02`)**: [GitHub Issue Form v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml) is world-readable — use it only for public catalog slices. Send confidential ABM account lists exclusively via private email ([`tibo95271@gmail.com`](mailto:tibo95271@gmail.com)).
- **Zero Public Wallet Guarantee (`V27-02`)**: This benchmark contains `0` raw receive addresses. Interactive exploration: [B2B Stealth Radar](https://tibo-official.github.io/b2b-radar/) · [Checkout](https://tibo-official.github.io/checkout/) · [Estimator](https://tibo-official.github.io/estimator/) · [Verify](https://tibo-official.github.io/verify/) · [Compare & ROI](https://tibo-official.github.io/compare/) · [Cookbook](https://tibo-official.github.io/cookbook/).

## 8. Pinned Read-Only Source Provenance

| Source File | Bytes | SHA-256 |
| --- | ---: | --- |
| `b2b-verified-coverage.csv` | `42,776` | `df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7` |
| `ads-radar-25-sample.csv` | `8,544` | `4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa` |
| `ats-snapshot-25-sample.csv` | `6,993` | `164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64` |
| `sample-slices.json` | `208,418` | `4404f0ff1ab013f0bf088dd450583aaa965a1cb2c58ab9b30f9a47a9126f2969` |
