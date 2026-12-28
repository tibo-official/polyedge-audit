# match_my_targets.py

Test your own target list against the polyedge-audit verified samples **100% locally and offline** before you buy.
Python 3.9+ standard library only, zero network imports, one file, no install.

```bash
python3 -B scripts/match_my_targets.py match-domains --domains stripe.com,vercel.com
python3 -B scripts/match_my_targets.py match-domains --domains-file my-targets.txt --json
python3 -B scripts/match_my_targets.py match-polymarket --sector crypto --max-latency-ms 2000
python3 -B scripts/match_my_targets.py match-polymarket --negrisk-only
python3 -B scripts/match_my_targets.py --self-test
```

Common options: `--rail RAIL` (default `base-usdc`; one of `base-usdc`, `base-usdt`, `arbitrum-usdc`, `arbitrum-usdt`, `polygon-usdc`, `polygon-usdt`, `solana-usdc`, `tron-usdt`), `--cohort-salt SALT` (reproduce a cohort hash),
`--json`, `--emit-order-json PATH` (see below).

Companion tool: [`scripts/quote_and_verify.py`](quote_and_verify.py) re-verifies the published sample CSVs offline
and quotes any single catalog slice; use it once this matcher has named your best-fit slice.

## match-domains

Accepts bare domains, URLs, protocol-relative `//host/path`, subdomains, `host:port` and `name@company.com`
addresses; normalizes them (lowercase, `www.` stripped, `。` / `．` / `｡` folded to `.`, IDN to ASCII) and matches each
against the **872-domain verified B2B coverage sample**, walking up to the parent domain (`jobs.stripe.com` ->
`stripe.com`). The host always comes from the URL authority: an `@` after the first `/`, `?` or `#`
(`stripe.com/login?email=user@gmail.com`) never names the target. Ports must be ASCII `1..65535`, and more than one
trailing root dot is rejected. `--domains-file` is opened once without following symlinks, must be a regular file and
is read through that same descriptor (at most 4 MiB). For every match it prints the ATS provider, open / remote roles,
domain-bound Google Ads creatives, the GTM quadrant and any rows in the ATS / Ads sample CSVs, then recommends the
best-fit SKU slice:

| Dominant GTM quadrant | Sample domains | Best-fit slice |
| --- | ---: | --- |
| `dual_blitzscaler` | 208 | `b2b-intent-25:quadrant:dual_blitzscaler` |
| `stealth_hiring_zero_ads` | 100 | `ats-snapshot-25:quadrant:stealth_hiring_zero_ads` |
| `hiring_ads_unprobed` | 104 | `ats-snapshot-25:quadrant:hiring_ads_unprobed` |
| `paid_ads_no_ats` | 246 | `ads-radar-25:catalog:field14_domain_bound` |
| `quiet_verified` | 214 | `b2b-intent-25:quadrant:quiet_verified` |

More than 25 matched targets, or zero overlap, falls back to `b2b-intent-matrix:catalog:all_quadrants`; unmatched
targets are quoted as a custom live harvest.

## match-polymarket

Filters the 103 de-duplicated POLY-AUDIT-50 preview profiles (sectors: `crypto`, `culture`, `macro`, `multi_sector`, `politics`, `sports`, `tech_ai`) and the 15-row
top-200 audit sample. A profile survives a copy latency only if it is in a clean tier (not a fee / rebate / MM-arb /
wash trap) and its copy PnL is positive at the measured checkpoint; `1000` ms has no measured checkpoint and is graded
against `2000` ms (conservative). `--negrisk-only` keeps only rows with `conversion_events > 0`: the local public
samples hold **0** such rows, so the tool says so and quotes the conversion cohort as a custom live harvest.

## Quote links and privacy

* **Private mailto** to the single desk inbox, `subject` + `body` only (no `cc` / `bcc` / extra recipients, V19-03).
  For pure in-stock matches it carries your matched targets, the cohort salt and exactly one penny-salted amount on your
  chosen rail; whenever any target is unmatched or zero targets match (pure miss, mixed hit+miss, or zero-survivor
  Polymarket filter, V33-01), it switches to a no-pay `custom_live_harvest` scope confirmation with `amount_due: null`,
  `payment_instruction: null`, and zero USDC/USDT amounts or payment instructions in text or JSON.
* **Public GitHub Issue** link: carries ONLY the target count and the salted SHA-256 cohort hash. No domain, wallet,
  amount or contact detail is ever placed in it (V10-03 / V13-02). The salt is random per run unless you pass
  `--cohort-salt`, so nobody can confirm a guessed list against the public hash.
* **8-rail quote** (pure in-stock matches only): SKU flat price + a deterministic 1..9999 micro-unit salt, distinct per
  rail for your cohort (USDC / USDT, 6 decimals). Pay only after the desk confirms the ticket, to the one-time receive
  address in that reply; the token contract shown (masked) identifies the token and is never a destination (V20-02).

Every composed quote is audited before printing (exit `2` on any violation): HTML-entity / percent / Markdown-decoded
address and pay-to-contract scans (V20-01..04), Markdown links unwrapped with balanced parentheses up to depth 16 and
fail-closed beyond it (V22-01 / V23-01), any numeric / hex HTML entity rejected with or without `;` (V23-06), and
type-exact `totals` equal to the totals re-derived from the catalog itself: 33 slices, 5 SKUs and
346 preview rows (V20-05 / V22-04). `--self-test` runs 32 offline checks.

## --emit-order-json PATH

Adds a ready-to-send, zero-wallet order request next to the normal output (stdout is unchanged):

```bash
python3 -B scripts/match_my_targets.py match-domains --domains-file my-targets.txt --emit-order-json order.json
```

The JSON (sorted keys, no timestamps; byte-identical for the same input and `--cohort-salt`) carries
`recommended_sku`, `recommended_slice`, the flat `price_usd`, `matched_domain_count`, `matched_domains_sample` (at most
25 sorted, normalized matched domains), `in_stock_or_custom_no_pay` (`in_stock`, or `custom_live_harvest` whenever any target is unmatched, zero targets match,
or the slice is a live-harvest slice, always with `payment_due_now: false`), `free_demo_bundle_release_v070`
(`polyedge_demo_preview_bundle_v0.7.0.tar.gz`, SHA-256 `2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17`), the count-only
`public_github_issue_url` and a `private_email_mailto_url` that asks for a confirmed quote with no payment now. It holds
no salted amount, rail, token contract or wallet address: `wallet_address_count` must be `0` or the tool exits `2`.
The file is opened once with `O_NOFOLLOW`, so a symlink at PATH is refused (exit `1`, `OUTPUT_IS_SYMLINK`), and
only a regular file is truncated and written.

The order JSON always has exactly the 18 keys of `polyedge-audit-order-request/v1`, and
`free_demo_bundle_release_v070` keeps only its 5 pinned v0.7.0 fields, so every order desk parser accepts it unchanged.
The v0.8.0 release and Gist pointers below are printed next to it and never nested inside it.

## Live releases and companion Gists

Every `match-domains` / `match-polymarket` run (text and `--json` `live_links`) and `--help` list these pointers. They
are offline-verifiable downloads with no wallet and nothing to pay:

| Pointer | Asset | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| [GitHub Release v0.8.0](https://github.com/tibo-official/polyedge-audit/releases/tag/v0.8.0) buyer quickstart bundle | `polyedge_buyer_quickstart_bundle_v0.8.0.tar.gz` | 34895 | `28c08bcdd63b76cd96ea27fe637d48e1a902c9944b21e5b4206fa15559ed7bd4` |
| [GitHub Release v0.7.0](https://github.com/tibo-official/polyedge-audit/releases/tag/v0.7.0) free demo preview bundle | `polyedge_demo_preview_bundle_v0.7.0.tar.gz` | 4660 | `2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17` |

* [Public Gist #23](https://gist.github.com/tibo-official/2295d2c809a1ddade62d7d5a4bc91ce4) `match_b2b_928_expanded_targets.py`: 928-company expanded B2B matcher.
* [Public Gist #24](https://gist.github.com/tibo-official/1a418537fbc442bf8724a6750f2f51aa) `audit_polymarket_copy_portfolio.py`: Polymarket basket auditor.

## Provenance

Catalog snapshot `2026-12-26T12:34:22Z`; `sample-slices.json` SHA-256 `4404f0ff1ab013f0bf088dd450583aaa965a1cb2c58ab9b30f9a47a9126f2969`.

| Sample CSV | Rows | SHA-256 |
| --- | ---: | --- |
| `ads-radar-25-sample.csv` | 20 | `4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa` |
| `ats-snapshot-25-sample.csv` | 20 | `164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64` |
| `b2b-verified-coverage.csv` | 872 | `df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7` |
| `poly-audit-50-sample.csv` | 15 | `92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d` |
