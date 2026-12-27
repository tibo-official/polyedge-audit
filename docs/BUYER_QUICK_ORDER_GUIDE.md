# PolyEdge Audit — Buyer Quick Order Guide (<90s)

For **245 `polyedge-audit` cloners**: verify offline, pay **$0 upfront** for custom cohorts, and hash-verify every `.tar.gz` byte. Snapshot `2026-12-26T12:34:22Z` (`927` CSV rows, `33` slices / `346` preview rows, `22` live Gists `#1`–`#22`).

## Step 1 — Verify Free Proof Offline (10 Seconds)

Match local domains or wallets offline inside your clone:

```bash
(
  set -euo pipefail
  printf 'stripe.com\nclose.com\n' > your_targets.txt
  PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/try_in_10_seconds.py --match-file your_targets.txt
)
```

Verify free Release `v0.7.0` `.tar.gz` (`4660` B, `15` rows, `32` cols, `0` wallets, SHA-256 `2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17`) via Gist #6 `verify_tibo_sample_or_bundle.py`:

```bash
(
  set -euo pipefail
  d="$(mktemp -d)"
  trap 'rm -rf "$d"' EXIT
  curl -fsSL -o "$d/verify_tibo_sample_or_bundle.py" "https://gist.githubusercontent.com/tibo-official/13991cbe6e2676798c55dd29042ff759/raw/verify_tibo_sample_or_bundle.py"
  curl -fsSL -o "$d/polyedge_demo_preview_bundle_v0.7.0.tar.gz" "https://github.com/tibo-official/polyedge-audit/releases/download/v0.7.0/polyedge_demo_preview_bundle_v0.7.0.tar.gz"
  printf '%s  %s\n' \
    "f8e896602bed879df910fb4bfa68c5c22679641b03950d5e724e3e249d4faf4e" "$d/verify_tibo_sample_or_bundle.py" \
    "2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17" "$d/polyedge_demo_preview_bundle_v0.7.0.tar.gz" \
    | shasum -a 256 -c -
  PYTHONDONTWRITEBYTECODE=1 python3 -B "$d/verify_tibo_sample_or_bundle.py" verify-archive "$d/polyedge_demo_preview_bundle_v0.7.0.tar.gz" --expect-sku POLY-AUDIT-50 --expect-sha256 2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17
)
```

No clone? Run pinned Gist #18 `try_tibo_buyer_fit.py` (`34` checks), [Gist #21 `preview_and_order_tibo_slice.py`](https://gist.github.com/tibo-official/0b493f11432aac008e8f81efbfdb8a03) (`38`-check order composer), or [Gist #22 `calc_b2b_abm_signal_roi.py`](https://gist.github.com/tibo-official/3d2c8d50df374dce7b93f92731a15c73) (`40`-check B2B ROI):

```bash
(
  set -euo pipefail
  d="$(mktemp -d)"
  trap 'rm -rf "$d"' EXIT
  curl -fsSL -o "$d/try_tibo_buyer_fit.py" "https://gist.githubusercontent.com/tibo-official/71e140c87cfc23acb8daf3b025cb67a9/raw/try_tibo_buyer_fit.py"
  printf '%s  %s\n' "c8e2d428d78ad1d8cec0940f059ed24d37d3913af32a64d58478598f4dbe168a" "$d/try_tibo_buyer_fit.py" | shasum -a 256 -c -
  PYTHONDONTWRITEBYTECODE=1 python3 -B "$d/try_tibo_buyer_fit.py" --fetch-live --use-case auto --rail base-usdc
)
```

## Step 2 — Free Custom 10-Row Sample or Salted Quote

All **5 flat-price SKUs** (`$39`–`$149` USDC/USDT on Base, Arbitrum, Polygon, Solana, Tron; CSV + JSONL; no wallet connect):

| SKU | Price | Scope | Public Issue v7 | Private Email |
| --- | ---: | --- | --- | --- |
| `ATS-SNAPSHOT-25` | `$39` | 25 ATS boards (`15`-col) | [Issue v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20ATS-SNAPSHOT-25%20quick-order%20%28ats-snapshot-25%3Aplatform%3Aashby%29&sku=ATS-SNAPSHOT-25%20%28%2439%20flat%20%E2%80%94%20up%20to%2025%20company%20job%20boards%2C%2015-col%20CSV%20%2B%20JSONL%29&targets=SKU%3A%20ATS-SNAPSHOT-25%20%28%2439%20flat%20USDC%2FUSDT%29%0AAnchor%20slice%3A%20ats-snapshot-25%3Aplatform%3Aashby%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARequest%3A%20quote%20in-stock%20slice%20or%20confirm%20free%2010-row%20custom%20sample%20first%20%28V27-01%20zero%20upfront%20for%20custom%29.%0ATarget%20scope%20%28public%20counts%20or%20public%20catalog%20slice%20only%3B%20omit%20confidential%20domains%2Fwallets%29%3A%20%28describe%20here%29%0AReply%20channel%3A%20public%20GitHub%20Issue%20thread%2C%20visible%20to%20anyone.%20Zero%20wallet%20addresses%20are%20posted%20on%20GitHub%20%28V27-02%29.) | [Email](mailto:tibo95271@gmail.com?subject=Private%20quote%20or%20free%2010-row%20sample%20%7C%20ATS-SNAPSHOT-25%20%28%2439%29&body=SKU%3A%20ATS-SNAPSHOT-25%20%28%2439%20flat%20USDC%2FUSDT%29%0AAnchor%20slice%3A%20ats-snapshot-25%3Aplatform%3Aashby%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreferred%20rail%20%28Base%2FArbitrum%2FPolygon%20USDC%20or%20USDT%2C%20Solana%20USDC%2C%20Tron%20USDT%29%3A%20base-usdc%0ATarget%20domains%20or%20wallet%20cohort%20%28private%29%3A%20%28paste%20here%29%0ARequest%3A%20please%20send%20a%20free%2010-row%20custom%20sample%20%28V27-01%29%20or%20a%20private%20single-rail%20salted%20quote%20%28V27-02%29.%0AReply%20channel%3A%20private%20email.%20Please%20reply%20by%20private%20email%20only.) |
| `POLY-AUDIT-50` | `$49` | 50 Polymarket wallets (`32`/`52`-col) | [Issue v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20POLY-AUDIT-50%20quick-order%20%28poly-audit-50%3Acohort%3Alatency_2s_resilient%29&sku=POLY-AUDIT-50%20%28%2449%20flat%20%E2%80%94%20up%20to%2050%20Polymarket%20wallets%2C%2032-col%20CSV%20%2B%20JSONL%29&targets=SKU%3A%20POLY-AUDIT-50%20%28%2449%20flat%20USDC%2FUSDT%29%0AAnchor%20slice%3A%20poly-audit-50%3Acohort%3Alatency_2s_resilient%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARequest%3A%20quote%20in-stock%20slice%20or%20confirm%20free%2010-row%20custom%20sample%20first%20%28V27-01%20zero%20upfront%20for%20custom%29.%0ATarget%20scope%20%28public%20counts%20or%20public%20catalog%20slice%20only%3B%20omit%20confidential%20domains%2Fwallets%29%3A%20%28describe%20here%29%0AReply%20channel%3A%20public%20GitHub%20Issue%20thread%2C%20visible%20to%20anyone.%20Zero%20wallet%20addresses%20are%20posted%20on%20GitHub%20%28V27-02%29.) | [Email](mailto:tibo95271@gmail.com?subject=Private%20quote%20or%20free%2010-row%20sample%20%7C%20POLY-AUDIT-50%20%28%2449%29&body=SKU%3A%20POLY-AUDIT-50%20%28%2449%20flat%20USDC%2FUSDT%29%0AAnchor%20slice%3A%20poly-audit-50%3Acohort%3Alatency_2s_resilient%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreferred%20rail%20%28Base%2FArbitrum%2FPolygon%20USDC%20or%20USDT%2C%20Solana%20USDC%2C%20Tron%20USDT%29%3A%20base-usdc%0ATarget%20domains%20or%20wallet%20cohort%20%28private%29%3A%20%28paste%20here%29%0ARequest%3A%20please%20send%20a%20free%2010-row%20custom%20sample%20%28V27-01%29%20or%20a%20private%20single-rail%20salted%20quote%20%28V27-02%29.%0AReply%20channel%3A%20private%20email.%20Please%20reply%20by%20private%20email%20only.) |
| `ADS-RADAR-25` | `$59` | 25 Field-14 Ads domains (`13`-col) | [Issue v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20ADS-RADAR-25%20quick-order%20%28ads-radar-25%3Acatalog%3Afield14_domain_bound%29&sku=ADS-RADAR-25%20%28%2459%20flat%20%E2%80%94%20up%20to%2025%20Google%20Ads%20Transparency%20domains%2C%2013-col%20CSV%20%2B%20JSONL%29&targets=SKU%3A%20ADS-RADAR-25%20%28%2459%20flat%20USDC%2FUSDT%29%0AAnchor%20slice%3A%20ads-radar-25%3Acatalog%3Afield14_domain_bound%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARequest%3A%20quote%20in-stock%20slice%20or%20confirm%20free%2010-row%20custom%20sample%20first%20%28V27-01%20zero%20upfront%20for%20custom%29.%0ATarget%20scope%20%28public%20counts%20or%20public%20catalog%20slice%20only%3B%20omit%20confidential%20domains%2Fwallets%29%3A%20%28describe%20here%29%0AReply%20channel%3A%20public%20GitHub%20Issue%20thread%2C%20visible%20to%20anyone.%20Zero%20wallet%20addresses%20are%20posted%20on%20GitHub%20%28V27-02%29.) | [Email](mailto:tibo95271@gmail.com?subject=Private%20quote%20or%20free%2010-row%20sample%20%7C%20ADS-RADAR-25%20%28%2459%29&body=SKU%3A%20ADS-RADAR-25%20%28%2459%20flat%20USDC%2FUSDT%29%0AAnchor%20slice%3A%20ads-radar-25%3Acatalog%3Afield14_domain_bound%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreferred%20rail%20%28Base%2FArbitrum%2FPolygon%20USDC%20or%20USDT%2C%20Solana%20USDC%2C%20Tron%20USDT%29%3A%20base-usdc%0ATarget%20domains%20or%20wallet%20cohort%20%28private%29%3A%20%28paste%20here%29%0ARequest%3A%20please%20send%20a%20free%2010-row%20custom%20sample%20%28V27-01%29%20or%20a%20private%20single-rail%20salted%20quote%20%28V27-02%29.%0AReply%20channel%3A%20private%20email.%20Please%20reply%20by%20private%20email%20only.) |
| `B2B-INTENT-25` | `$59` | 25 dual ATS+Ads domains (`22`-col) | [Issue v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20B2B-INTENT-25%20quick-order%20%28b2b-intent-25%3Aplatform%3Aashby%29&sku=B2B-INTENT-25%20%28%2459%20flat%20%E2%80%94%20up%20to%2025%20dual%20ATS%20%2B%20US%20Paid%20Search%20Ads%20domains%2C%2022-col%20CSV%20%2B%20JSONL%29&targets=SKU%3A%20B2B-INTENT-25%20%28%2459%20flat%20USDC%2FUSDT%29%0AAnchor%20slice%3A%20b2b-intent-25%3Aplatform%3Aashby%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARequest%3A%20quote%20in-stock%20slice%20or%20confirm%20free%2010-row%20custom%20sample%20first%20%28V27-01%20zero%20upfront%20for%20custom%29.%0ATarget%20scope%20%28public%20counts%20or%20public%20catalog%20slice%20only%3B%20omit%20confidential%20domains%2Fwallets%29%3A%20%28describe%20here%29%0AReply%20channel%3A%20public%20GitHub%20Issue%20thread%2C%20visible%20to%20anyone.%20Zero%20wallet%20addresses%20are%20posted%20on%20GitHub%20%28V27-02%29.) | [Email](mailto:tibo95271@gmail.com?subject=Private%20quote%20or%20free%2010-row%20sample%20%7C%20B2B-INTENT-25%20%28%2459%29&body=SKU%3A%20B2B-INTENT-25%20%28%2459%20flat%20USDC%2FUSDT%29%0AAnchor%20slice%3A%20b2b-intent-25%3Aplatform%3Aashby%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreferred%20rail%20%28Base%2FArbitrum%2FPolygon%20USDC%20or%20USDT%2C%20Solana%20USDC%2C%20Tron%20USDT%29%3A%20base-usdc%0ATarget%20domains%20or%20wallet%20cohort%20%28private%29%3A%20%28paste%20here%29%0ARequest%3A%20please%20send%20a%20free%2010-row%20custom%20sample%20%28V27-01%29%20or%20a%20private%20single-rail%20salted%20quote%20%28V27-02%29.%0AReply%20channel%3A%20private%20email.%20Please%20reply%20by%20private%20email%20only.) |
| `B2B-INTENT-MATRIX` | `$149` | All 872 ATS+Ads domains (`22`-col) | [Issue v7](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20B2B-INTENT-MATRIX%20quick-order%20%28b2b-intent-matrix%3Acatalog%3Aall_quadrants%29&sku=B2B-INTENT-MATRIX%20%28%24149%20flat%20%E2%80%94%20full%20872-domain%20verified%20ATS%20%2B%20US%20Paid%20Search%20Ads%20matrix%2C%20CSV%20%2B%20JSONL%29&targets=SKU%3A%20B2B-INTENT-MATRIX%20%28%24149%20flat%20USDC%2FUSDT%29%0AAnchor%20slice%3A%20b2b-intent-matrix%3Acatalog%3Aall_quadrants%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ARequest%3A%20quote%20in-stock%20slice%20or%20confirm%20free%2010-row%20custom%20sample%20first%20%28V27-01%20zero%20upfront%20for%20custom%29.%0ATarget%20scope%20%28public%20counts%20or%20public%20catalog%20slice%20only%3B%20omit%20confidential%20domains%2Fwallets%29%3A%20%28describe%20here%29%0AReply%20channel%3A%20public%20GitHub%20Issue%20thread%2C%20visible%20to%20anyone.%20Zero%20wallet%20addresses%20are%20posted%20on%20GitHub%20%28V27-02%29.) | [Email](mailto:tibo95271@gmail.com?subject=Private%20quote%20or%20free%2010-row%20sample%20%7C%20B2B-INTENT-MATRIX%20%28%24149%29&body=SKU%3A%20B2B-INTENT-MATRIX%20%28%24149%20flat%20USDC%2FUSDT%29%0AAnchor%20slice%3A%20b2b-intent-matrix%3Acatalog%3Aall_quadrants%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0APreferred%20rail%20%28Base%2FArbitrum%2FPolygon%20USDC%20or%20USDT%2C%20Solana%20USDC%2C%20Tron%20USDT%29%3A%20base-usdc%0ATarget%20domains%20or%20wallet%20cohort%20%28private%29%3A%20%28paste%20here%29%0ARequest%3A%20please%20send%20a%20free%2010-row%20custom%20sample%20%28V27-01%29%20or%20a%20private%20single-rail%20salted%20quote%20%28V27-02%29.%0AReply%20channel%3A%20private%20email.%20Please%20reply%20by%20private%20email%20only.) |

- **`V27-01` (Zero Upfront)**: Custom cohorts receive a free 10-row sample first; pay nothing until approved.
- **`V27-02` (Zero Public Wallets)**: No receive address appears on GitHub. Penny-salted quotes arrive privately via `tibo95271@gmail.com`.

## Step 3 — Deterministic 5-File `.tar.gz` Delivery

Exact USTAR + single-stream gzip 5-file layout of `v0.7.0`:

- `data.csv` — formula-safe RFC 4180 CSV.
- `data.jsonl` — 1:1 JSONL parity with `data.csv`.
- `summary.json` — bundle manifest (`sku`, `rows_sha256`, file hashes).
- `METHODOLOGY.md` — delivery README & verify command.
- `SHA256SUMS.txt` — SHA-256 checksums of all 4 payload files.

**Guarantees**:

- **Conservation (`POLY-AUDIT-50`)**: `0.0 <= conservation_unknown_ratio <= 0.20` (`977` conserved / `9239` excluded; `8/15` sample positive post-fee).
- **B2B Hygiene + Expansion**: `20/20` Field-14 exact ads, `412` ATS + `454` Ads across `872` domains, plus [+56 live ATS boards](https://github.com/tibo-official/polyedge-audit/blob/main/docs/B2B_ATS_EXPANSION_PREVIEW.md) (`2,526` roles -> `928` total).
- **Offline Gate**: Gist #6 or `buyer_bundle_verifier_cli.py` verifies all `8` checks (`0 = VERIFIED`, `2 = TAMPERED`).

Links: https://tibo-official.github.io/checkout/ | https://tibo-official.github.io/verify/ | https://tibo-official.github.io/faq/ | https://github.com/tibo-official/polyedge-audit/blob/main/docs/B2B_ATS_EXPANSION_PREVIEW.md
