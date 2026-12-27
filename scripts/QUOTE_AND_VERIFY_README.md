# scripts/quote_and_verify.py

Offline companion for polyedge-audit cloners: browse the 33 verified sample slices, verify the public sample files you downloaded, and compose a deterministic stablecoin quote request without leaving the terminal.

- Python 3.9+ standard library only: no `pip install`, no third-party packages.
- Offline: zero network imports. The script never opens a socket and never sends anything; `quote` only prints a URL that you decide to open.
- Embedded and SHA-256 pinned: 5 SKUs, 33 slices (catalog snapshot `2026-12-26T12:34:22Z`), 4 public sample CSV digests and 8 official stablecoin token contracts. `--self-test` re-checks the pin.

## Quick start

```bash
python3 -B scripts/quote_and_verify.py --self-test
python3 -B scripts/quote_and_verify.py list-slices
python3 -B scripts/quote_and_verify.py list-slices --sku POLY-AUDIT-50
python3 -B scripts/quote_and_verify.py quote --slice poly-audit-50:cohort:latency_2s_resilient --rail base-usdc --channel email
python3 -B scripts/quote_and_verify.py quote --slice poly-audit-50:cohort:latency_2s_resilient --rail tron-usdt --channel issue --json
```

`--self-test` runs 33 offline checks (catalog pin, V13-01 digests, all 528 slice x rail x channel quotes, verify-local guards, zero network imports) and exits 0 only if every check passes.

## Commands

| Command | What it does |
| --- | --- |
| `list-slices [--sku SKU] [--json]` | Every SKU and slice: flat price ($39-$149), live stock vs custom live harvest, and the preview-row SHA-256. |
| `verify-local [--samples-dir DIR] [--slices-json FILE] [--json]` | Re-hashes local sample CSVs and `sample-slices.json` preview rows (canonical `{"columns","rows"}` JSON) against the embedded pins. |
| `quote --slice SLICE_ID --rail RAIL_ID --channel {issue,email} [--json]` | One exact penny-salted amount for that slice and rail, plus a prefilled public GitHub Issue URL or a private mailto URL. |

Exit codes: `0` OK / VERIFIED, `1` usage error (unknown slice, rail, SKU or missing input), `2` verification failed or tampered input.

## Verify the public samples before you pay

```bash
set -euo pipefail
work="$(mktemp -d)"
curl -fsSL -o "$work/sample-slices.json" https://tibo-official.github.io/checkout/sample-slices.json
mkdir "$work/samples"
for f in ads-radar-25-sample.csv ats-snapshot-25-sample.csv b2b-verified-coverage.csv poly-audit-50-sample.csv; do
  curl -fsSL -o "$work/samples/$f" "https://tibo-official.github.io/samples/$f"
done
python3 -B scripts/quote_and_verify.py verify-local --samples-dir "$work/samples" --slices-json "$work/sample-slices.json"
```

With no flags, `verify-local` looks for `samples/` and `sample-slices.json` in the current directory and in the repository root. An empty samples directory, an empty `slices` object, a missing `preview_slice_rows`, a mailto bound to any recipient other than `tibo95271@gmail.com` (a second recipient before `?`, or any mailto query key other than `subject` / `body` such as `cc`, `bcc` or `reply-to`, fails as V19-03), a non-string `default_slice` or a non-scalar preview cell fails verification (V16-03..06). A full catalog `sample-slices.json` must also satisfy `totals.slices == len(slices) == 33`; whenever `totals` / `catalog_totals` is present it must state `slices = 33`, `preview_rows_total = 346` and (if given) `skus = 5`, otherwise verify-local exits 2 (V20-05).

A 33-slice document without a `totals` JSON object fails as V22-04 even when `catalog_totals` is present. Every string in the file is also rendered the way a Markdown viewer would show it: link labels such as `[first half](https://x.test/a(b(c)))second half` or `Pay [**50**](https://x.test/a(b))` are joined with the surrounding text (target parentheses balanced up to depth 16) and link targets are scanned on their own line, so a wallet, token contract or amount split across links fails as V22-01 / V23-01; numeric HTML character references (`&#48;`, `&#x30;`) fail as V23-06 wherever they appear. Input files are opened with `O_NOFOLLOW`, must be regular files (no symlinks or FIFOs) and are read with a bounded size cap (V23-05).

Pinned public sample CSVs (SHA-256 of the file bytes):

| File | Data rows | SHA-256 |
| --- | ---: | --- |
| `ads-radar-25-sample.csv` | 20 | `4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa` |
| `ats-snapshot-25-sample.csv` | 20 | `164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64` |
| `b2b-verified-coverage.csv` | 872 | `df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7` |
| `poly-audit-50-sample.csv` | 15 | `92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d` |

Embedded `sample-slices.json` snapshot SHA-256: `4404f0ff1ab013f0bf088dd450583aaa965a1cb2c58ab9b30f9a47a9126f2969`

## Quotes, rails and reply channels

`quote` prints one exact amount, for example `49.00xxxx`: the flat SKU price plus a deterministic 1-9999 micro-unit salt unique to that slice and rail. Send nothing until the desk confirms the ticket; then send exactly that amount, in one transfer, to the one-time receive address issued with the confirmed quote. This script and this repository never contain a receive address.

| Rail | Network | Asset | Official token contract |
| --- | --- | --- | --- |
| `base-usdc` | Base | USDC | `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` |
| `base-usdt` | Base | USDT | `0xfde4C96c8593536E31F229EA8f37b2ADa2699bb2` |
| `arbitrum-usdc` | Arbitrum One | USDC | `0xaf88d065e77c8cC2239327C5EDb3A432268e5831` |
| `arbitrum-usdt` | Arbitrum One | USDT | `0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9` |
| `polygon-usdc` | Polygon PoS | USDC | `0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359` |
| `polygon-usdt` | Polygon PoS | USDT | `0xc2132D05D31c914a87C6611C10748AEb04B58e8F` |
| `solana-usdc` | Solana | USDC | `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v` |
| `tron-usdt` | Tron (TRC-20) | USDT | `TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t` |

- `--channel issue` opens the public GitHub Issue Form on `tibo-official/polyedge-audit`. The quote reply is posted on that public thread, visible to anyone, so never paste private keys or confidential target lists.
- `--channel email` opens a mailto to `tibo95271@gmail.com`. The quote reply arrives by private email; no GitHub account is needed.

## Zero-stock slices (custom live harvest)

These 3 slices have 0 precomputed rows in the current snapshot. Their quotes say so plainly: the desk runs a fresh live harvest after confirming the ticket and states the deliverable row count (it can be 0) before any payment.

- `ats-snapshot-25:quadrant:paid_ads_no_ats`
- `ats-snapshot-25:quadrant:quiet_verified`
- `poly-audit-50:cohort:latency_500ms_only`

## Related: match your own targets first

Before you quote, check which of your own domains or Polymarket filters overlap the catalog, fully offline:

```bash
python3 scripts/match_my_targets.py --help
python3 scripts/match_my_targets.py match-domains --domains stripe.com,vercel.com
```

`quote_and_verify.py --help` points to the same companion script.

Generated by the storefront builder from the `2026-12-26T12:34:22Z` catalog snapshot; regenerate instead of editing.
