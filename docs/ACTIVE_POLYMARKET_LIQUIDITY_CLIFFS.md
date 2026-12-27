# Active Polymarket Liquidity Cliffs & Copy-Trade Slippage Decay Atlas (Live 50-Market Harvest)

> **Pack:** `2026-12-27-live-polymarket-active-liquidity-cliff-pack` | **Model:** `poly-cliff-v1` | **Harvest Window (UTC):** `2026-12-27T16:53:30Z` -> `2026-12-27T16:54:00Z` | **Markets:** `50` (`100%` HTTP `200`, `0` synthetic rows, `V27-02` zero receiving wallets)

## 1. Executive Summary (Live Gamma + CLOB Orderbook Snapshot)

- **Active Universe Harvested:** `50` currently active (`active=true`, `closed=false`), orderbook-enabled high-volume markets balanced across all `5` target sectors (`Politics`, `Macro`, `Crypto`, `Sports`, `Tech/AI`).
- **Aggregate Capital & Flow:** `$78.08M` cumulative volume, `$8.81M` 24h turnover, `$16.42M` reported Gamma liquidity, and `$8.49M` resting CLOB depth within `±200 bps` of midpoint.
- **Fee & Matching-Delay Exposure:** `38/50` markets carry active parabolic CLOB taker fees (`mean = 36.12 bps` per side); `12` have zero scheduled taker fees; `9` enforce live `secondsDelay > 0` batching.
- **500ms vs 2,000ms Copy-Trade Liquidity Cliff:** Mean round-trip execution drag rises from **`2294.45 bps`** (`stress=71.49`) at `500ms` to **`3183.35 bps`** (`stress=74.33`) at `2,000ms` — an average latency cliff delta of **`+888.89 bps`** (range `129.23..12633.25 bps`).
- **Severity Mix:** `SEVERE_CLIFF` = `29`, `ELEVATED_DRAG` = `12`, `MODERATE_DRAG` = `7`, `RESILIENT_BOOK` = `2`.
- **Cryptographic Provenance & Hygiene:** Every market row carries exact Gamma payload SHA-256, live CLOB book SHA-256, fetch UTC timestamp, and canonical `row_sha256` (cohort `rows_sha256`: `547993fb51e8a644...`). Zero synthetic rows and zero receiving wallet strings (`V27-02`).

## 2. Deterministic Microstructure & Stress-Score Specification (`poly-cliff-v1`)

Every metric is computed deterministically from the live Gamma market metadata and the live CLOB orderbook (`clob.polymarket.com/book`) with zero random draws or synthetic fill assumptions:

1. **Live Spread & Orderbook Sweep (`sweep_1k_slippage_bps`, `sweep_5k_slippage_bps`):** Midpoint `p = (bestBid + bestAsk) / 2`, relative spread `bid_ask_spread_bps = ((bestAsk - bestBid) / p) * 10000`, and exact VWAP buy slippage walking the live ask ladder for `$1,000` and `$5,000` USD orders.
2. **Parabolic CLOB Taker Fee (`parabolic_taker_fee_bps`):** From live Gamma `feeSchedule` (`rate`, `exponent`), effective one-way taker fee at midpoint `p` is `rate * (p * (1 - p))^exponent * 10000` (`0.0 bps` when `feesEnabled=false` or `rate=0`).
3. **Diffusive `500ms` vs `2,000ms` Adverse-Selection Decay:** Anchored to live half-spread, incremental `$1k` book impact beyond top-of-book, `±$0.02` (`±200 prob-bps`) resting depth thinness, 24h turnover-to-liquidity ratio, and live `secondsDelay` batching (`12 bps/s`), scaling by `sqrt(delay_ms / 1000)` so `adverse_selection_2000ms_bps / adverse_selection_500ms_bps == 2.00x` (`sqrt(4)`).
4. **Round-Trip Drag & Bounded `0..100` Stress Score:** `total_drag_Xms_bps = bid_ask_spread_bps + 2 * parabolic_taker_fee_bps + max(0, sweep_1k_slippage_bps - bid_ask_spread_bps / 2) + adverse_selection_Xms_bps`, mapped monotonically via `stress_score_Xms = 100 * (1 - exp(-total_drag_Xms_bps / 650))`.

## 3. Cross-Sector Liquidity Cliff Breakdown

| Sector | Markets | 24h Volume | Liquidity | Mean Spread (bps) | Mean 1-Way Fee (bps) | Mean Drag 500ms (bps) | Mean Drag 2000ms (bps) | Mean Cliff Delta (bps) | Stress 500ms -> 2000ms | Severe Cliffs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Politics | 10 | $1.48M | $2.49M | 597.58 | 18.59 | 3896.30 | 5527.76 | +1631.46 | 84.4 -> 85.8 | 8 |
| Macro | 10 | $479,707 | $2.93M | 509.36 | 17.17 | 2576.80 | 3514.70 | +937.90 | 66.8 -> 70.0 | 5 |
| Crypto | 10 | $561,924 | $535,149 | 462.56 | 17.00 | 2342.28 | 3335.10 | +992.82 | 71.9 -> 75.9 | 7 |
| Sports | 10 | $5.82M | $9.98M | 291.71 | 115.13 | 565.60 | 609.22 | +43.63 | 55.9 -> 58.1 | 1 |
| Tech/AI | 10 | $471,431 | $478,931 | 608.88 | 12.72 | 2091.28 | 2929.94 | +838.65 | 78.5 -> 81.9 | 8 |

## 4. Full 50-Market Live Liquidity Cliff Table (Ranked by 2,000ms Total Drag)

> Note: In `active-markets-cliff-50.jsonl`, `conditionId` holds the raw `0x<64-hex>` Polymarket string. In `active-markets-cliff-50.csv`, it is tagged `cid:0x<64-hex>` so static 64-hex EVM key scanners recognize explicit public hash context.

| Rank | Sector | Slug | ConditionId (12) | Mid | Spread (bps) | 24h Vol | ±200bps Depth | 1-Way Fee (bps) | 500ms Drag (bps) | 2000ms Drag (bps) | Stress 500->2000 | Tier | Book SHA (10) |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1 | Macro | `will-the-bank-of-korea-increase-the-base-rate-by-25-bps-at-the-february-2027-meeting` | `0xb85fb2b729...` | 0.315 | 317.5 | $5,725 | $29.96 | 21.6 | 8772.5 | 12633.2 | 100.0->100.0 | `SEVERE_CLIFF` | `87af70128f` |
| 2 | Politics | `will-export-control-chip-security-become-law-this-year` | `0xbd264d3ca8...` | 0.084 | 598.8 | $71,200 | $112.53 | 7.7 | 8219.6 | 11743.0 | 100.0->100.0 | `SEVERE_CLIFF` | `ebec5dd158` |
| 3 | Politics | `will-sheikh-hasina-return-to-bangladesh-by-december-31` | `0xdeb3184fc7...` | 0.235 | 1276.6 | $66,596 | $143.64 | 0.0 | 7809.3 | 11333.0 | 100.0->100.0 | `SEVERE_CLIFF` | `5ef3d40784` |
| 4 | Macro | `will-the-ecb-increase-the-deposit-facility-rate-by-25-bps-at-the-february-2027-meeting` | `0x5da16404d8...` | 0.075 | 1721.8 | $11,379 | $201.87 | 7.0 | 8106.1 | 10834.1 | 100.0->100.0 | `SEVERE_CLIFF` | `197d2c06a9` |
| 5 | Politics | `will-ai-chip-export-licensing-become-law-this-year` | `0xc2a2b9fb87...` | 0.107 | 1581.4 | $59,391 | $571.61 | 9.6 | 6439.9 | 9193.1 | 100.0->100.0 | `SEVERE_CLIFF` | `e9ff0782fb` |
| 6 | Crypto | `btc-updown-1h-1798387200` | `0x01ca0054f8...` | 0.270 | 740.7 | $26,730 | $96.88 | 19.7 | 6005.6 | 9172.0 | 100.0->100.0 | `SEVERE_CLIFF` | `22215521c2` |
| 7 | Politics | `miguel-daz-canel-out-as-leader-of-cuba-by-december-31-113-682` | `0x115374e9cb...` | 0.054 | 550.5 | $106,023 | $1,792 | 0.0 | 6420.4 | 9098.7 | 100.0->100.0 | `SEVERE_CLIFF` | `e7222597f2` |
| 8 | Crypto | `will-bitcoin-dip-to-48k-december-21-27-2026` | `0x012b837315...` | 0.075 | 1333.3 | $58,548 | $675.08 | 6.9 | 6327.8 | 8895.5 | 100.0->100.0 | `SEVERE_CLIFF` | `a3badfa17f` |
| 9 | Tech/AI | `will-safe-superintelligence-ssi-be-acquired-or-acquihired-before-2028` | `0x01b648e9a1...` | 0.170 | 1176.5 | $42,325 | $177.66 | 0.0 | 5536.3 | 8272.7 | 100.0->100.0 | `SEVERE_CLIFF` | `ba42f07118` |
| 10 | Crypto | `will-bitcoin-reach-52k-december-21-27-2026` | `0x019297ce04...` | 0.076 | 263.2 | $78,103 | $987.21 | 7.0 | 4972.9 | 7335.7 | 100.0->100.0 | `SEVERE_CLIFF` | `45dbc6dbba` |
| 11 | Macro | `section-232-rate-on-canadian-aluminum-end-of-2027-above-20-to-40` | `0x48be24f9a3...` | 0.370 | 540.5 | $12,763 | $973.31 | 23.3 | 4813.6 | 6840.1 | 99.9->100.0 | `SEVERE_CLIFF` | `5af239ccdc` |
| 12 | Tech/AI | `will-mistral-ai-be-acquired-or-acquihired-before-2028` | `0x01591dacf6...` | 0.115 | 869.6 | $34,231 | $1,159 | 0.0 | 3779.4 | 5351.6 | 99.7->100.0 | `SEVERE_CLIFF` | `22f2f95375` |
| 13 | Tech/AI | `will-google-have-the-best-ai-model-at-the-end-of-december-2026` | `0x94f240d042...` | 0.072 | 689.7 | $59,772 | $1,093 | 33.6 | 3672.0 | 5067.0 | 99.7->100.0 | `SEVERE_CLIFF` | `c70f12134d` |
| 14 | Politics | `houthis-capture-taiz-city-by-december-31` | `0x719da011ba...` | 0.364 | 27.4 | $152,493 | $1,039 | 0.0 | 3232.7 | 4864.1 | 99.3->99.9 | `SEVERE_CLIFF` | `937a2aa9b4` |
| 15 | Politics | `will-the-us-invade-cuba-in-2026` | `0x80ebf0a88a...` | 0.053 | 377.4 | $544,086 | $11,078 | 0.0 | 3290.1 | 4707.4 | 99.4->99.9 | `SEVERE_CLIFF` | `38277db249` |
| 16 | Crypto | `will-bitcoin-dip-to-49k-on-december-27-2026` | `0x01c0d2e391...` | 0.300 | 666.7 | $36,166 | $918.20 | 21.0 | 2675.8 | 3656.9 | 98.4->99.6 | `SEVERE_CLIFF` | `532493f3d7` |
| 17 | Tech/AI | `h200-average-rental-price-in-december-2026-above-5pt50` | `0xca11df505a...` | 0.147 | 272.1 | $66,523 | $1,014 | 0.0 | 2162.1 | 3138.5 | 96.4->99.2 | `SEVERE_CLIFF` | `c6907d846f` |
| 18 | Tech/AI | `will-meta-acquire-or-acquihire-an-ai-lab-before-2028` | `0x011ce80e28...` | 0.265 | 1132.1 | $41,238 | $785.24 | 0.0 | 2078.8 | 2780.4 | 95.9->98.6 | `SEVERE_CLIFF` | `a492e21a93` |
| 19 | Politics | `will-pete-buttigieg-win-the-2028-democratic-presidential-nomination-687` | `0x4c325469d9...` | 0.079 | 127.4 | $115,704 | $7,529 | 36.2 | 1647.6 | 2232.8 | 92.1->96.8 | `SEVERE_CLIFF` | `b9b463f066` |
| 20 | Tech/AI | `will-google-acquire-or-acquihire-an-ai-lab-before-2028` | `0x0138a2dfd1...` | 0.280 | 714.3 | $54,287 | $4,198 | 0.0 | 1241.9 | 1657.8 | 85.2->92.2 | `SEVERE_CLIFF` | `5db4b898ab` |
| 21 | Politics | `will-jean-luc-mlenchon-win-the-2027-french-presidential-election` | `0x174ea87d01...` | 0.085 | 1176.5 | $99,704 | $21,994 | 38.9 | 1392.5 | 1530.8 | 88.3->90.5 | `SEVERE_CLIFF` | `19762e490c` |
| 22 | Crypto | `will-bitcoin-reach-55000-by-december-31-2026-from-december-9` | `0x97181f970f...` | 0.141 | 283.7 | $24,894 | $6,845 | 12.1 | 1117.6 | 1477.2 | 82.1->89.7 | `SEVERE_CLIFF` | `c4069b3187` |
| 23 | Sports | `nba-okc-hou-2026-12-27` | `0x017268df22...` | 0.095 | 1052.6 | $219,177 | $21,758 | 43.0 | 1302.3 | 1466.0 | 86.5->89.5 | `SEVERE_CLIFF` | `762125a926` |
| 24 | Macro | `section-232-rate-on-canadian-aluminum-end-of-2027-above-40-to-50` | `0x1b2378126f...` | 0.465 | 215.1 | $16,831 | $639.23 | 24.9 | 1021.1 | 1399.8 | 79.2->88.4 | `SEVERE_CLIFF` | `b47bc70859` |
| 25 | Tech/AI | `jensen-huang-announced-resignation-or-removal-again-by-march-31-2027` | `0x128e8e725f...` | 0.125 | 800.0 | $32,349 | $11,806 | 54.7 | 1196.5 | 1383.7 | 84.1->88.1 | `SEVERE_CLIFF` | `23419639a5` |
| 26 | Macro | `will-there-be-no-change-in-fed-interest-rates-after-the-january-2027-meeting-20260729233815505` | `0xf6e7c89ec4...` | 0.085 | 1176.5 | $130,157 | $87,286 | 7.8 | 1286.5 | 1380.9 | 86.2->88.0 | `SEVERE_CLIFF` | `afd5f40ff8` |
| 27 | Tech/AI | `b200-average-rental-price-in-january-2027-above-8pt00` | `0x6c992cb75d...` | 0.385 | 259.7 | $53,879 | $2,163 | 0.0 | 859.2 | 1200.5 | 73.3->84.2 | `SEVERE_CLIFF` | `ed8585f9e2` |
| 28 | Crypto | `will-bitcoin-dip-to-47pt5k-in-december-2026-from-december-24` | `0x010a822cc9...` | 0.445 | 224.7 | $31,982 | $6,937 | 24.7 | 670.2 | 862.2 | 64.3->73.5 | `SEVERE_CLIFF` | `fc9b8ac73d` |
| 29 | Crypto | `will-satoshi-move-any-bitcoin-by-june-30-2027` | `0xf36edb44b6...` | 0.155 | 645.2 | $188,578 | $43,425 | 13.1 | 764.8 | 858.2 | 69.2->73.3 | `SEVERE_CLIFF` | `24b26b655e` |
| 30 | Macro | `will-the-ecb-make-no-change-to-the-deposit-facility-rate-at-the-february-2027-meeting` | `0x14552c507e...` | 0.905 | 331.5 | $5,038 | $579.53 | 8.6 | 580.5 | 718.2 | 59.1->66.9 | `ELEVATED_DRAG` | `1a24b1455b` |
| 31 | Crypto | `will-bitcoin-reach-52pt5k-in-december-2026` | `0x01a1750b4b...` | 0.405 | 246.9 | $52,694 | $6,085 | 24.1 | 484.7 | 601.5 | 52.6->60.4 | `ELEVATED_DRAG` | `abf0983983` |
| 32 | Sports | `epl-mun-not-2026-12-27-total-2pt5` | `0x01e3ee0dc2...` | 0.465 | 215.1 | $876,201 | $50,399 | 124.4 | 513.9 | 564.0 | 54.6->58.0 | `ELEVATED_DRAG` | `4b82a5812a` |
| 33 | Sports | `nfl-cle-bal-2026-12-27` | `0x01cf505262...` | 0.405 | 246.9 | $677,174 | $1.16M | 120.5 | 515.1 | 542.4 | 54.7->56.6 | `ELEVATED_DRAG` | `a2999f2a27` |
| 34 | Sports | `epl-mun-not-2026-12-27-mun` | `0x02a766f848...` | 0.505 | 198.0 | $1.69M | $130,039 | 125.0 | 489.3 | 530.6 | 52.9->55.8 | `ELEVATED_DRAG` | `436d102960` |
| 35 | Sports | `nfl-sf-kc-2026-12-27-total-48pt5` | `0x01e0f77a9a...` | 0.465 | 215.1 | $260,537 | $77,045 | 124.4 | 496.0 | 528.1 | 53.4->55.6 | `ELEVATED_DRAG` | `442d268272` |
| 36 | Sports | `nfl-ne-nyj-2026-12-27` | `0x0129ba8f38...` | 0.445 | 224.7 | $791,721 | $1.21M | 123.5 | 497.5 | 523.3 | 53.5->55.3 | `ELEVATED_DRAG` | `ed216a95eb` |
| 37 | Sports | `nfl-cle-bal-2026-12-27-spread-home-3pt5` | `0x01495efecd...` | 0.455 | 219.8 | $300,628 | $892,693 | 124.0 | 492.0 | 516.2 | 53.1->54.8 | `ELEVATED_DRAG` | `4f4486b7dc` |
| 38 | Sports | `nfl-sf-kc-2026-12-27-total-46pt5` | `0x017081e24b...` | 0.535 | 186.9 | $284,458 | $71,477 | 124.4 | 465.1 | 494.6 | 51.1->53.3 | `ELEVATED_DRAG` | `9a9b5e418e` |
| 39 | Sports | `nfl-ne-nyj-2026-12-27-spread-home-2pt5` | `0x0184a5bd98...` | 0.505 | 198.0 | $310,670 | $841,403 | 125.0 | 470.6 | 493.3 | 51.5->53.2 | `ELEVATED_DRAG` | `92c4e4d641` |
| 40 | Macro | `will-there-be-no-change-in-fed-interest-rates-after-the-march-2027-meeting` | `0x473aa7f3b0...` | 0.325 | 307.7 | $14,332 | $7,432 | 21.9 | 413.2 | 474.9 | 47.0->51.8 | `ELEVATED_DRAG` | `e2da487e2a` |
| 41 | Sports | `nfl-tb-atl-2026-12-27` | `0x01637a892f...` | 0.625 | 160.0 | $404,036 | $1.77M | 117.2 | 414.1 | 433.8 | 47.1->48.7 | `ELEVATED_DRAG` | `33b4fc1adc` |
| 42 | Macro | `will-no-fed-rate-cuts-happen-in-2027` | `0x02694bdbcd...` | 0.465 | 215.1 | $9,307 | $41,768 | 24.9 | 350.1 | 383.9 | 41.6->44.6 | `MODERATE_DRAG` | `09683eb2dd` |
| 43 | Politics | `us-x-iran-effective-ceasefire-continues-through-december-31-20261130` | `0x2babfad04b...` | 0.910 | 219.8 | $81,388 | $15,645 | 0.0 | 279.9 | 340.0 | 35.0->40.7 | `MODERATE_DRAG` | `e54136ff95` |
| 44 | Macro | `will-the-fed-increase-interest-rates-by-25-bps-after-the-march-2027-meeting` | `0xb1a8312921...` | 0.635 | 157.5 | $13,307 | $9,201 | 23.2 | 288.9 | 338.6 | 35.9->40.6 | `MODERATE_DRAG` | `1101b20fd7` |
| 45 | Crypto | `btc-updown-5m-1798390200` | `0x01e8529a8d...` | 0.935 | 107.0 | $36,713 | $3,417 | 30.4 | 249.6 | 320.2 | 31.9->38.9 | `MODERATE_DRAG` | `355e99767a` |
| 46 | Tech/AI | `will-openai-have-the-best-ai-model-at-the-end-of-december-2026` | `0xccc84033ab...` | 0.915 | 65.6 | $44,730 | $14,927 | 38.9 | 267.4 | 318.1 | 33.7->38.7 | `MODERATE_DRAG` | `60128b28f1` |
| 47 | Politics | `will-jon-ossoff-win-the-2028-democratic-presidential-nomination-885` | `0x74dba1ce1a...` | 0.249 | 40.1 | $181,111 | $65,899 | 93.6 | 231.0 | 234.7 | 29.9->30.3 | `MODERATE_DRAG` | `fe9e9aa96d` |
| 48 | Crypto | `variational-fdv-above-500m-one-day-after-launch-547-272` | `0x76e7f72aef...` | 0.875 | 114.3 | $27,515 | $15,325 | 10.9 | 153.9 | 171.6 | 21.1->23.2 | `MODERATE_DRAG` | `c49cabfc5c` |
| 49 | Macro | `will-the-fed-increase-interest-rates-by-25-bps-after-the-january-2027-meeting-20260729233815506` | `0x50642b28be...` | 0.905 | 110.5 | $260,867 | $1.78M | 8.6 | 135.4 | 143.2 | 18.8->19.8 | `RESILIENT_BOOK` | `ef52a26d26` |
| 50 | Tech/AI | `will-anthropic-ant-2027-revenue-be-above-100b` | `0x01ce58c490...` | 0.915 | 109.3 | $42,097 | $88,568 | 0.0 | 119.3 | 129.2 | 16.8->18.0 | `RESILIENT_BOOK` | `b264288807` |

## 5. Offline Verification & Zero-Leak Gate Commands

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B 01-market-research/campaigns/2026-12-27-live-polymarket-active-liquidity-cliff-pack/harvest_live_polymarket_cliffs.py --verify --json
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s 01-market-research/campaigns/2026-12-27-live-polymarket-active-liquidity-cliff-pack -p 'test_*.py' -v
TMPDIR=/tmp PYTHONPATH=03-ops-tools/release-shield python3.12 -B -m release_shield scan 01-market-research/campaigns/2026-12-27-live-polymarket-active-liquidity-cliff-pack --json
TMPDIR=/tmp PYTHONPATH=03-ops-tools/release-shield python3.12 -B -m release_shield qa-data 01-market-research/campaigns/2026-12-27-live-polymarket-active-liquidity-cliff-pack/active-markets-cliff-50.csv --dedup-field slug --json
TMPDIR=/tmp PYTHONPATH=03-ops-tools/release-shield python3.12 -B -m release_shield qa-data 01-market-research/campaigns/2026-12-27-live-polymarket-active-liquidity-cliff-pack/active-markets-cliff-50.jsonl --dedup-field slug --json
```
