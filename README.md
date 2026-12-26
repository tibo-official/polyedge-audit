# polyedge-audit

Read-only, zero-dependency Python 3.9+ CLI for auditing public Polymarket wallets and live CLOB L2 orderbooks — backed by our precomputed **`11,088`-target** catalog (`10,216` Polymarket wallets + `872` verified B2B domains, snapshot `2026-12-26T12:34:22Z`).

## All 7 Live Zero-Login Browser Micro-Apps (No Wallet Connect, No Account Needed)

| Zero-Login Micro-App | Live URL | What You Can Inspect Instantly |
| --- | --- | --- |
| **Live Sample Explorer** | [https://tibo-official.github.io/](https://tibo-official.github.io/) | Filter all `11,088` verified targets (`10,216` Polymarket wallets + `872` B2B domains) and download HTTP 200 sanitized CSV samples |
| **Execution-Delay PnL Decay Simulator** (`0ms` / `100ms` / `500ms` / `2,000ms`) | [https://tibo-official.github.io/simulator/](https://tibo-official.github.io/simulator/) | Compare leaderboard collapse from `10,216` audited -> `977` conservation-clean -> `129` `>=2,000ms` survivors (`98.74%` collapse; `81.40%` [`105/129`] hidden below rank `#200`) |
| **B2B Stealth Hiring & Paid-Search Radar** (`872` domains / `412` v4 ATS boards / `13,598` roles) | [https://tibo-official.github.io/b2b-radar/](https://tibo-official.github.io/b2b-radar/) | Filter Ashby `275` / Greenhouse `107` / Lever `21` / Workday `9`, `4,161` remote roles, `13,253` US paid-search creatives across `768` ad domains & `308` dual ATS+Ads overlap |
| **Verify Before You Pay** (15-Line Spot-Checker & 5-SKU `.tar.gz` Schema Inspector) | [https://tibo-official.github.io/verify/](https://tibo-official.github.io/verify/) | Inspect full column dictionaries across all 5 SKUs (`$39`-`$149`), copy 15-line stdlib Python live spot-check scripts, verify deterministic 5-file `.tar.gz` `SHA256SUMS.txt` rules & 5-chain settlement finality specs |
| **Build-vs-Buy ROI Calculator** (4 workflows · `24`-`36h` DIY vs `$39`-`$149` flat) | [https://tibo-official.github.io/compare/](https://tibo-official.github.io/compare/) | Model DIY engineering build + refresh hours across 4 pipelines (6 empirical data-corruption traps each) against flat `$39`-`$149` SHA-256 packs, with instant ROI multiple & break-even minutes |
| **Open Schema, SQL DDL & Live DuckDB/JSON Hub** (5 SKUs · 4 targets · 7 live feeds) | [https://tibo-official.github.io/schema/](https://tibo-official.github.io/schema/) | Copy production DuckDB `httpfs` queries, PostgreSQL/SQLite `CREATE TABLE` DDL, JSON Schema Draft-2020-12 specs, and Python Polars/stdlib loaders backed by [`schema-registry.json`](https://tibo-official.github.io/schema/schema-registry.json) |
| **Zero-Account Quote & 10-Row Sample Builder** (USDC on Base/Polygon/Arbitrum/Solana + TRC-20 USDT) | [https://tibo-official.github.io/checkout/](https://tibo-official.github.io/checkout/) | Preview `322` verified rows across `31` slices in-browser, lock a deterministic `INQ-SELF-*` scope ticket, and request private `<5m` delivery without a GitHub handle |

---

## Machine-Readable AI Agent & CLI Discovery Endpoints

[https://tibo-official.github.io/llms.txt](https://tibo-official.github.io/llms.txt) · [https://tibo-official.github.io/llms-full.txt](https://tibo-official.github.io/llms-full.txt) · [https://tibo-official.github.io/ai-catalog.json](https://tibo-official.github.io/ai-catalog.json)

| Endpoint | Format | What Agents & CLI Scripts Consume |
| --- | --- | --- |
| [`/llms.txt`](https://tibo-official.github.io/llms.txt) | `text/plain` (`llms.txt`) | Compact index of all 7 micro-apps, 5 flat-price SKUs (`$39`-`$149`), 8 JSON sample feeds, 4 runnable Gists, and `<5m` ordering endpoints |
| [`/llms-full.txt`](https://tibo-official.github.io/llms-full.txt) | `text/plain` (full spec) | Complete column-by-column schemas for all 5 SKUs, `SHA256SUMS.txt` verification commands, `INQ-SELF-*` email/Issue protocol, and 5-chain finality rules |
| [`/ai-catalog.json`](https://tibo-official.github.io/ai-catalog.json) | RFC 8259 JSON | Machine-readable catalog of `11,088` targets, 5 SKUs, `31` precomputed slices with `rows_sha256`, and prefilled `mailto` / checkout deep links |

---

## All 4 Live Runnable Benchmark Gists (Stdlib Python 3.9+)

Zero external dependencies — run offline or inspect directly via `curl -sL <raw_url> | python3 -`:

| Runnable Benchmark Gist | Live Gist & Raw Script | Verified Benchmark Result |
| --- | --- | --- |
| **Polymarket 94.39% 2-Tier Classifier** | [View Gist](https://gist.github.com/tibo-official/4512c0ee13a391d9e200e0d3cd75f686) · [`polymarket_word_boundary_classifier.py`](https://gist.github.com/tibo-official/4512c0ee13a391d9e200e0d3cd75f686/raw/polymarket_word_boundary_classifier.py) | Lifts Polymarket sector coverage from `54.60%` (`20,350/37,270`) to **`94.39%`** (`35,178/37,270`, `+39.79 pp`) with `54/54` zero-leak checks passing |
| **Polymarket 126 Maker-Rebate Farmer Mirage Filter** | [View Gist](https://gist.github.com/tibo-official/241deb26a9296a2129154d6aa8ab54fd) · [`polymarket_maker_rebate_mirage_filter.py`](https://gist.github.com/tibo-official/241deb26a9296a2129154d6aa8ab54fd/raw/polymarket_maker_rebate_mirage_filter.py) | Filters `10,216` wallets -> `977` conserved -> `169` copy-eligible -> `129` 2s survivors; isolates **`126` maker-rebate farmers** averaging `+$95,301.53` reported PnL vs `-$1,969.28` at `2,000ms` copy delay |
| **Multi-ATS 33x Incremental Delta Poller** | [View Gist](https://gist.github.com/tibo-official/75ab24846ce8d27a481a8af49814c977) · [`multi_ats_33x_delta_poller.py`](https://gist.github.com/tibo-official/75ab24846ce8d27a481a8af49814c977/raw/multi_ats_33x_delta_poller.py) | Cuts steady-state polling across `412` strict v4 ATS boards (`13,598` roles) from `14,010` naive requests to `421` list requests (**`33.3x`** / `97.0%` reduction) with Workday rate-guard handling |
| **Google Ads Field-14 Landing-Domain Binder** | [View Gist](https://gist.github.com/tibo-official/a6328ec6f3ea69205a4522b9c159a73c) · [`google_ads_field14_domain_binder.py`](https://gist.github.com/tibo-official/a6328ec6f3ea69205a4522b9c159a73c/raw/google_ads_field14_domain_binder.py) | Enforces strict RPC field `"14"` landing-domain binding across `768` probed B2B domains (`454` active, `13,253` creatives), separating `163/454` (`35.9%`) legal-entity stem mismatches & `89/454` (`19.6%`) multi-advertiser-ID splits |

---

## 1-Click Private Email 10-Row Custom Sample (<5m Auto-Reply)

Click any verified `INQ-SELF-*` scope ticket across all 5 SKUs below to open a prefilled private email to [`tibo95271@gmail.com`](mailto:tibo95271@gmail.com) — zero GitHub account, zero public Issue username, deterministic `<5m` automated 10-row custom sample + flat quote reply:

| Slice & SKU (All 5 SKUs) | Verified Pool | Scope Ticket | 1-Click Private Email (`<5m` Auto-Reply) | In-Browser Preview / Verify |
| --- | ---: | --- | --- | --- |
| **Polymarket `>=2,000ms` Resilient Tier-A** (`POLY-AUDIT-50` · $49) | `128` wallets | `INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C%20%7C%20Private%20quote%20%7C%20POLY-AUDIT-50%20%7C%20COH-2S%20%7C%20cohort_2000ms%20%7C%20Cohort%20%3D%20Latency%3A%20edge%20survives%202s%20copy%20delay&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Cohort%20%3D%20Latency%3A%20edge%20survives%202s%20copy%20delay%20%28poly-audit-50%3Acohort%3Alatency_2s_resilient%29%0ACohort%20marker%3A%20cohort_2000ms%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%2012%20of%20128%20verified%20rows%20%28rows%20sha256%20d0704fd6f4a31664%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Acohort%3Alatency_2s_resilient%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Preview in Checkout](https://tibo-official.github.io/checkout/#checkout=poly-audit-50:cohort:latency_2s_resilient) |
| **Polymarket Sports Conserved Pool** (`POLY-AUDIT-50` · $49) | `359` wallets | `INQ-SELF-POLY-AUDIT-50-SEC-SPORTS-26651E65` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-POLY-AUDIT-50-SEC-SPORTS-26651E65%20%7C%20Private%20quote%20%7C%20POLY-AUDIT-50%20%7C%20SEC-SPORTS%20%7C%20cohort_all%20%7C%20Sector%20%3D%20Sports&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-SEC-SPORTS-26651E65%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Sector%20%3D%20Sports%20%28poly-audit-50%3Asector%3Asports%29%0ASectors%3A%20sports%0ACohort%20marker%3A%20cohort_all%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%2012%20of%20359%20verified%20rows%20%28rows%20sha256%20f8c27d20d6963759%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Asector%3Asports%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Preview in Checkout](https://tibo-official.github.io/checkout/#checkout=poly-audit-50:sector:sports) |
| **Polymarket Crypto Conserved Pool** (`POLY-AUDIT-50` · $49) | `306` wallets | `INQ-SELF-POLY-AUDIT-50-SEC-CRYPTO-4B0A7552` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-POLY-AUDIT-50-SEC-CRYPTO-4B0A7552%20%7C%20Private%20quote%20%7C%20POLY-AUDIT-50%20%7C%20SEC-CRYPTO%20%7C%20cohort_all%20%7C%20Sector%20%3D%20Crypto&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-SEC-CRYPTO-4B0A7552%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Sector%20%3D%20Crypto%20%28poly-audit-50%3Asector%3Acrypto%29%0ASectors%3A%20crypto%0ACohort%20marker%3A%20cohort_all%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%2012%20of%20306%20verified%20rows%20%28rows%20sha256%20b8ca79194c4be293%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Asector%3Acrypto%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Preview in Checkout](https://tibo-official.github.io/checkout/#checkout=poly-audit-50:sector:crypto) |
| **Polymarket Politics Conserved Pool** (`POLY-AUDIT-50` · $49) | `84` wallets | `INQ-SELF-POLY-AUDIT-50-SEC-POLITICS-9FA04626` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-POLY-AUDIT-50-SEC-POLITICS-9FA04626%20%7C%20Private%20quote%20%7C%20POLY-AUDIT-50%20%7C%20SEC-POLITICS%20%7C%20cohort_all%20%7C%20Sector%20%3D%20Politics&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-SEC-POLITICS-9FA04626%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Sector%20%3D%20Politics%20%28poly-audit-50%3Asector%3Apolitics%29%0ASectors%3A%20politics%0ACohort%20marker%3A%20cohort_all%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%2012%20of%2084%20verified%20rows%20%28rows%20sha256%207ea2f659c11be605%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Asector%3Apolitics%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Preview in Checkout](https://tibo-official.github.io/checkout/#checkout=poly-audit-50:sector:politics) |
| **Polymarket Fee-Illusion Trap Cohort** (`POLY-AUDIT-50` · $49) | `149` wallets | `INQ-SELF-POLY-AUDIT-50-COH-FEE-2C7C0E2B` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-POLY-AUDIT-50-COH-FEE-2C7C0E2B%20%7C%20Private%20quote%20%7C%20POLY-AUDIT-50%20%7C%20COH-FEE%20%7C%20cohort_traps%20%7C%20Cohort%20%3D%20Trap%3A%20fee%20illusion%20%28profit%20only%20pre-fee%29&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-COH-FEE-2C7C0E2B%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Cohort%20%3D%20Trap%3A%20fee%20illusion%20%28profit%20only%20pre-fee%29%20%28poly-audit-50%3Acohort%3Atrap_fee_illusion%29%0ACohort%20marker%3A%20cohort_traps%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%2012%20of%20149%20verified%20rows%20%28rows%20sha256%206366f0f37a070012%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Acohort%3Atrap_fee_illusion%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Preview in Checkout](https://tibo-official.github.io/checkout/#checkout=poly-audit-50:cohort:trap_fee_illusion) |
| **Polymarket Maker-Rebate Farmer Cohort** (`POLY-AUDIT-50` · $49) | `126` wallets | `INQ-SELF-POLY-AUDIT-50-COH-REBATE-866783CC` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-POLY-AUDIT-50-COH-REBATE-866783CC%20%7C%20Private%20quote%20%7C%20POLY-AUDIT-50%20%7C%20COH-REBATE%20%7C%20cohort_traps%20%7C%20Cohort%20%3D%20Trap%3A%20maker-rebate%20farmer&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-COH-REBATE-866783CC%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Cohort%20%3D%20Trap%3A%20maker-rebate%20farmer%20%28poly-audit-50%3Acohort%3Atrap_rebate_farmer%29%0ACohort%20marker%3A%20cohort_traps%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%2012%20of%20126%20verified%20rows%20%28rows%20sha256%20213d70bdb726215a%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Acohort%3Atrap_rebate_farmer%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Preview in Checkout](https://tibo-official.github.io/checkout/#checkout=poly-audit-50:cohort:trap_rebate_farmer) |
| **Polymarket Two-Sided MM / Arb / Wash Traps** (`POLY-AUDIT-50` · $49) | `555` wallets | `INQ-SELF-POLY-AUDIT-50-COH-MMWASH-5D8F6A3D` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-POLY-AUDIT-50-COH-MMWASH-5D8F6A3D%20%7C%20Private%20quote%20%7C%20POLY-AUDIT-50%20%7C%20COH-MMWASH%20%7C%20cohort_traps%20%7C%20Cohort%20%3D%20Trap%3A%20two-sided%20MM%20%2F%20arb%20%2F%20wash%20volume&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-COH-MMWASH-5D8F6A3D%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Cohort%20%3D%20Trap%3A%20two-sided%20MM%20%2F%20arb%20%2F%20wash%20volume%20%28poly-audit-50%3Acohort%3Atrap_mm_arb_wash%29%0ACohort%20marker%3A%20cohort_traps%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%2012%20of%20555%20verified%20rows%20%28rows%20sha256%20925f66e3a321da29%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Acohort%3Atrap_mm_arb_wash%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Preview in Checkout](https://tibo-official.github.io/checkout/#checkout=poly-audit-50:cohort:trap_mm_arb_wash) |
| **Companion B2B Dual Blitzscalers (ATS + US Ads)** (`B2B-INTENT-25` · $59) | `208` domains | `INQ-SELF-B2B-INTENT-25-GTM-DUAL-F17715D6` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-B2B-INTENT-25-GTM-DUAL-F17715D6%20%7C%20Private%20quote%20%7C%20B2B-INTENT-25%20%7C%20GTM-DUAL%20%7C%20GTM%20quadrant%20%3D%20Dual%20blitzscaler%3A%20hiring%20%2B%20active%20US%20Paid%20Search%20Ads&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-25-GTM-DUAL-F17715D6%0ASKU%3A%20B2B-INTENT-25%0AScope%3A%20GTM%20quadrant%20%3D%20Dual%20blitzscaler%3A%20hiring%20%2B%20active%20Google%20Ads%20%28b2b-intent-25%3Aquadrant%3Adual_blitzscaler%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%2012%20of%20208%20verified%20rows%20%28rows%20sha256%20f6493aa5410762c4%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-25%3Aquadrant%3Adual_blitzscaler%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Preview in Checkout](https://tibo-official.github.io/checkout/#checkout=b2b-intent-25:quadrant:dual_blitzscaler) |
| **Companion B2B Stealth Hiring (Zero Ads)** (`B2B-INTENT-25` · $59) | `100` domains | `INQ-SELF-B2B-INTENT-25-GTM-STEALTH-E8D1120F` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-B2B-INTENT-25-GTM-STEALTH-E8D1120F%20%7C%20Private%20quote%20%7C%20B2B-INTENT-25%20%7C%20GTM-STEALTH%20%7C%20GTM%20quadrant%20%3D%20Stealth%20hiring%3A%20open%20roles%2C%20verified%20zero%20ads&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-25-GTM-STEALTH-E8D1120F%0ASKU%3A%20B2B-INTENT-25%0AScope%3A%20GTM%20quadrant%20%3D%20Stealth%20hiring%3A%20open%20roles%2C%20verified%20zero%20ads%20%28b2b-intent-25%3Aquadrant%3Astealth_hiring_zero_ads%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%2012%20of%20100%20verified%20rows%20%28rows%20sha256%208082cc27fe59a6fc%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-25%3Aquadrant%3Astealth_hiring_zero_ads%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Preview in Checkout](https://tibo-official.github.io/checkout/#checkout=b2b-intent-25:quadrant:stealth_hiring_zero_ads) |
| **Companion Google Ads Field-14 Active Domains** (`ADS-RADAR-25` · $59) | `454` domains | `INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%20%7C%20Private%20quote%20%7C%20ADS-RADAR-25%20%7C%20ADS-F14%20%7C%20Catalog%20scope%20%3D%20Field%20%2214%22%20domain-bound%20US%20creatives%20%28454%20active%20%2F%20768%20probed%29&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%0ASKU%3A%20ADS-RADAR-25%0AScope%3A%20Catalog%20scope%20%3D%20Field%20%2214%22%20domain-bound%20US%20creatives%20%28454%20active%20%2F%20768%20probed%29%20%28ads-radar-25%3Acatalog%3Afield14_active%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%2020%20of%20454%20verified%20rows%20%28rows%20sha256%204f9049ba5d4ee8a7%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fverify%2F%23verify%3Dslice%3Aads-radar-25%3Acatalog%3Afield14_active%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Inspect in /verify/](https://tibo-official.github.io/verify/#verify=slice:ads-radar-25:catalog:field14_active) |
| **Companion Full 5-Quadrant B2B Intent Matrix** (`B2B-INTENT-MATRIX` · $149) | `872` domains | `INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%20%7C%20Private%20quote%20%7C%20B2B-INTENT-MATRIX%20%7C%20GTM-ALL%20%7C%20Catalog%20scope%20%3D%20Full%20872-domain%20verified%20B2B%20GTM%20matrix%20%28871%20publicly%20listed%20%2B%201%20privacy-withheld%29&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%0ASKU%3A%20B2B-INTENT-MATRIX%0AScope%3A%20Catalog%20scope%20%3D%20Full%20872-domain%20verified%20B2B%20GTM%20matrix%20%28871%20publicly%20listed%20%2B%201%20privacy-withheld%29%20%28b2b-intent-matrix%3Acatalog%3Aall_quadrants%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%20871%20of%20872%20verified%20rows%20%28rows%20sha256%20df27e7d2339c9da4%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fverify%2F%23verify%3Dslice%3Ab2b-intent-matrix%3Acatalog%3Aall_quadrants%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Inspect in /verify/](https://tibo-official.github.io/verify/#verify=slice:b2b-intent-matrix:catalog:all_quadrants) |
| **Companion B2B Workday Enterprise Boards (v4)** (`ATS-SNAPSHOT-25` · $39) | `9` domains | `INQ-SELF-ATS-SNAPSHOT-25-ATS-WORKDAY-B9BB60C3` | [**1-Click Private Email Sample**](mailto:tibo95271@gmail.com?subject=INQ-SELF-ATS-SNAPSHOT-25-ATS-WORKDAY-B9BB60C3%20%7C%20Private%20quote%20%7C%20ATS-SNAPSHOT-25%20%7C%20ATS-WORKDAY%20%7C%20ATS%20platform%20%3D%20Workday&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-ATS-SNAPSHOT-25-ATS-WORKDAY-B9BB60C3%0ASKU%3A%20ATS-SNAPSHOT-25%0AScope%3A%20ATS%20platform%20%3D%20Workday%20%28ats-snapshot-25%3Aplatform%3Aworkday%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreview%20seen%3A%209%20of%209%20verified%20rows%20%28rows%20sha256%20254ae4abe7648fef%29%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dats-snapshot-25%3Aplatform%3Aworkday%0ARequest%3A%20please%20quote%20the%20full%20slice%20delivery%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20needed.) | [Preview in Checkout](https://tibo-official.github.io/checkout/#checkout=ats-snapshot-25:platform:workday) |

_All 5 flat-price SKUs verified against [`verify-spec.json`](https://tibo-official.github.io/verify/verify-spec.json) & [`ai-catalog.json`](https://tibo-official.github.io/ai-catalog.json): `POLY-AUDIT-50` (`$49`), `ATS-SNAPSHOT-25` (`$39`), `ADS-RADAR-25` (`$59`), `B2B-INTENT-25` (`$59`), and `B2B-INTENT-MATRIX` (`$149`)._

---

## Verified Empirical Benchmarks (`11,088` Targets · Snapshot `2026-12-26T12:34:22Z`)

### Polymarket Execution-Adjusted Wallet Audit (`poly-deep-v1` + 2-Tier Taxonomy v2)

- **Universe Collapse (`98.74%`):** **`10,216`** audited Polymarket wallets -> **`977`** (`9.56%`) conservation-clean -> **`169`** (`1.65%`) 6-check copy-eligible -> **`129`** (`1.26%`) `>=2,000ms` execution-adjusted survivors evaluated across `0ms` / `100ms` / `500ms` / `2,000ms` copy-delay horizons (aggregate 2s copy PnL `$4,098,586` vs `$4,103,179` at 0ms; `99.89%` retention).
- **Hidden Below Rank `#200` (`81.40%`):** **`105/129`** `>=2,000ms` survivors sit outside the Top-200 vs `24/129` in `#1-#200` (**`4.38x`** uncrowded pool). Leaderboard `#1-#50` retains only **`3/311`** (`0.96%`); Sports holds **`98/129`** (`75.97%`, `6.84%` survival), while Crypto Top-200 collapses to **`1/249`** (`0.40%`) vs **`22/521`** (`4.22%`) at `#201+`.
- **Fee Illusion & Maker-Rebate Mirage:** **`1,531`** (`14.99%`) of audited wallets lean on maker rebates (`126` maker-rebate farmers average `+$95,301.53` reported PnL vs `-$1,969.28` at `2,000ms` copy delay), and **`154/573`** (`26.88%`) of pre-fee winners flip to post-fee losers.
- **2-Tier Taxonomy Coverage (`94.39%`):** Structured slug-prefix precedence + strict ASCII word-boundary rules classify **`35,178/37,270`** conditions across `0ms`/`100ms`/`500ms`/`2,000ms` horizons (up `+39.79 pp` from `54.60%` [`20,350/37,270`] via `14,828/16,920` [`87.64%`] rescued conditions; `54/54` adversarial zero-leak checks passing with `0` leaks).

### B2B Stealth Hiring & US Paid-Search Matrix (`evidence_version = 4`)

- **`872` Verified B2B Domains:** Union of first-party domain-bound ATS job boards (`evidence_version = 4`, unverified slug collisions rejected fail-closed) and US Google Ads Transparency Center probes.
- **`412` Strict v4 ATS Boards Across 4 Platforms:** **Ashby `275` / Greenhouse `107` / Lever `21` / Workday `9`**, totaling **`13,598` open roles** & **`4,161` remote roles** (`30.60%`; `33.3x` incremental delta polling reduction from `14,010` to `421` requests).
- **`13,253` Field-`"14"` US Paid Search Ad Creatives Across `768` Ad Domains:** `454` domains with live domain-bound US creatives (`163/454` [`35.9%`] holding/DBA stem mismatches; `89/454` [`19.6%`] multi-advertiser-ID splits) and `314` verified zero-ads domains.
- **`308` Dual ATS+Ads Overlap:** **`208`** `dual_blitzscaler` (active hiring + live US paid search) + **`100`** `stealth_hiring_zero_ads` (active hiring + verified zero US ads); plus `104` `hiring_ads_unprobed`, `246` `paid_ads_no_ats`, and `214` `quiet_verified`.

---

## CLI Quickstart (Read-Only, Zero Private Keys)

Requires Python 3.9+ (standard library only; never signs transactions, places orders, or requests API keys).

```bash
pip install .
# Or run directly without installing:
python3 -m polyedge_audit.cli --help

# Screen a single Polymarket wallet's recent activity
polyedge-audit audit-wallet --wallet 0x<WALLET_ADDRESS> --limit 100

# Screen the current leaderboard
polyedge-audit audit-leaderboard --limit 10

# Walk a live CLOB L2 orderbook for $500 and $2,000 notional + CLOB V2 dynamic taker fee
polyedge-audit probe-book --token-id <CLOB_TOKEN_ID> --side BUY
```

### Core Wallet Eligibility Gates (Fail-Closed)

| Check | Default Threshold | Why It Matters |
| --- | --- | --- |
| Directional `TRADE` events | `>= 5` | Filters pure mint/burn or empty wallets |
| `(SPLIT + MERGE + CONVERSION) / non-reward events` | `<= 10%` | Excludes structural arbitrage & unresolved conservation noise |
| Two-sided condition ratio | `< 25%` | Excludes two-sided market makers & spread quoters |
| Median hold time | `>= 180s` | Excludes sub-minute scalpers uncopyable at `500ms`/`2,000ms` delay |
| Closed non-MM positions (`closed_positions_n`) | `>= 10` | Fails closed (`null`) instead of fabricating edge on tiny samples |
| Observed directional edge (`historical_directional_edge_pct`) | `>= 0.5%` | Shrinks toward zero and clamps to `[-25%, +25%]` |

Live CLOB `/book` normalization drops `size <= 0`, merges duplicate ticks, sorts asks ascending (`asks[0] == best_ask`) and bids descending (`bids[0] == best_bid`), then computes `$500`/`$2,000` VWAP slippage and CLOB V2 dynamic taker fees (`feeRate * ((1 - vwap_price) ** exponent)` gated on Gamma `feesEnabled`).

### Offline Unit Tests

```bash
python3 -m unittest discover -s tests -v
```

---

<!-- PUBLIC-REPORTS-START -->
## Public Reports (Zero-Dependency Recompute Bundles)

| Report | Live Page | Bundle in This Repo |
| --- | --- | --- |
| `polymarket-top200-audit` | [https://tibo-official.github.io/reports/polymarket-top200-audit/](https://tibo-official.github.io/reports/polymarket-top200-audit/) | [`reports/polymarket-top200-audit/`](reports/polymarket-top200-audit/) |
| `ai-saas-signals-2026q4` | [https://tibo-official.github.io/reports/ai-saas-signals-2026q4/](https://tibo-official.github.io/reports/ai-saas-signals-2026q4/) | [`reports/ai-saas-signals-2026q4/`](reports/ai-saas-signals-2026q4/) |

Verify offline with Python 3.9+ stdlib only (no network, no `pip install`):

```bash
cd reports/polymarket-top200-audit && python3 -I recompute.py
cd ../ai-saas-signals-2026q4 && python3 -I recompute.py
```
<!-- PUBLIC-REPORTS-END -->

---

## Fixed-Scope Data Packs (All 5 SKUs), Settlement & License

- **All 5 Flat-Price Packs (`$39`-`$149`):** [`poly-audit-50-sample.csv`](https://tibo-official.github.io/samples/poly-audit-50-sample.csv) (`POLY-AUDIT-50`, `$49`, `32`/`52` cols) · [`ats-snapshot-25-sample.csv`](https://tibo-official.github.io/samples/ats-snapshot-25-sample.csv) (`ATS-SNAPSHOT-25`, `$39`, `15` cols) · [`ads-radar-25-sample.csv`](https://tibo-official.github.io/samples/ads-radar-25-sample.csv) (`ADS-RADAR-25`, `$59`, `13` cols) · [`b2b-verified-coverage.csv`](https://tibo-official.github.io/samples/b2b-verified-coverage.csv) (`B2B-INTENT-25`, `$59`, `22` cols; `B2B-INTENT-MATRIX`, `$149`, `22` cols, up to `872` domains). Full column dictionaries & 15-line live spot-checkers in [`/verify/`](https://tibo-official.github.io/verify/); DuckDB/SQL DDL & JSON Schema specs in [`/schema/`](https://tibo-official.github.io/schema/).
- **AI Agent & CLI Discovery:** [`/llms.txt`](https://tibo-official.github.io/llms.txt) · [`/llms-full.txt`](https://tibo-official.github.io/llms-full.txt) · [`/ai-catalog.json`](https://tibo-official.github.io/ai-catalog.json).
- **Private Email & Non-Custodial Settlement:** Email [`tibo95271@gmail.com`](mailto:tibo95271@gmail.com) with any `INQ-SELF-*` scope ticket above for `<5m` deterministic auto-reply (or use the public [GitHub Issue Form](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml)). Accepted in **USDC on Base, Polygon, Arbitrum, or Solana** plus **TRC-20 USDT on Tron** — receive instructions are issued point-to-point inside your confirmed quote reply only (never static public addresses; zero private keys).
- **License:** MIT. See `LICENSE`. Read-only screening & data tooling only; not investment advice.
