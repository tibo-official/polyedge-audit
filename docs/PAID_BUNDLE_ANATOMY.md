# Paid Bundle Anatomy Walkthrough — Exact 5-File `.tar.gz` Archive & Offline Verification Contract

> **Scope & Snapshot**: Authoritative technical reference pinned to catalog snapshot `2026-12-26T12:34:22Z` across all **5 quotable SKUs**, **33 checkout preview slices** (`346` rows), and `buyer_bundle_verifier_cli.py` v`1.0.0`.
> **Synthetic Sample & Zero-Static-Wallet Notice**: Every record shown below is a clearly marked **synthetic 3-row demo record** (RFC 2606 `*.example.*` domains, `trader_001..003` pseudonyms, `0x000...0101..0103` placeholder addresses) with **zero sensitive data, zero private keys, and zero static treasury wallet addresses**. Receive-only settlement addresses are issued exclusively inside private point-to-point confirmed quotes from `tibo95271@gmail.com`.

## Quick Verification & Inspection Links

- **Interactive Bundle & Receipt Verifier**: [https://tibo-official.github.io/verify/](https://tibo-official.github.io/verify/)
- **Schema Registry & SQL/Python DDL Hub**: [https://tibo-official.github.io/schema/](https://tibo-official.github.io/schema/)
- **Self-Serve Checkout & Sample Slices (33 slices / 346 rows)**: [https://tibo-official.github.io/checkout/](https://tibo-official.github.io/checkout/)
- **Gist #6 Standalone Offline Verifier CLI (`verify_tibo_sample_or_bundle.py`)**: [View Gist #6](https://gist.github.com/tibo-official/13991cbe6e2676798c55dd29042ff759) · [Raw Python CLI](https://gist.github.com/tibo-official/13991cbe6e2676798c55dd29042ff759/raw/verify_tibo_sample_or_bundle.py)

---

## 1. Exact Post-Settlement Delivery Envelope & 5-File `.tar.gz` Archive Layout

After on-chain stablecoin finality clears (`verified_amount_micro == amount_due_micro` on Base, Arbitrum One, Polygon PoS, Solana, or Tron) and the staging directory clears `release-shield` (`status=CLEAN, findings=0`), fulfillment publishes a deterministic **5-file `.tar.gz` archive** paired with a machine-readable settlement receipt (`delivery_manifest.json`) and human-readable receipt (`delivery_reply.md`):

```text
post-settlement-delivery/
├── <sku_lower>-<INQUIRY_ID>.tar.gz   # Deterministic USTAR .tar.gz (<= 14.5 MiB, mtime=1735084800, gzip mtime=0)
│   ├── data.csv                      # [1/5] RFC 4180 UTF-8 CSV (LF, exact SKU column order, formula-neutralized)
│   ├── data.jsonl                    # [2/5] Strict RFC 8259 JSON Lines (allow_nan=False, 100% parity w/ data.csv)
│   ├── summary.json                  # [3/5] Sorted-key metadata: sku, price_usd, columns, rows_exported, quote_sha256
│   ├── METHODOLOGY.md                # [4/5] Pinned snapshot_at UTC, metric basis, exclusion gates, zero-key notice
│   └── SHA256SUMS.txt                # [5/5] POSIX sha256sum digests for all 4 peer archive members
├── delivery_manifest.json            # Paired settlement receipt: tx_hash, network, verified_amount, archive_sha256
└── delivery_reply.md                 # Paired human receipt + copy-paste shasum / tar -xzf verify commands

# Independent offline verifier (never bundled inside untrusted data; download once from Gist #6):
verify_tibo_sample_or_bundle.py       # Identical stdlib engine to buyer_bundle_verifier_cli.py (Python 3.9+, 0 deps)
```

**Why canonical flat names inside `.tar.gz`?**
- Inside the archive, data members are always named `data.csv` and `data.jsonl` (rather than `<sku_lower>_data.*`) so downstream DuckDB/PostgreSQL loaders and `buyer_bundle_verifier_cli.py` run identically across all 5 SKUs without renaming scripts. The outer archive name (`<sku_lower>-<INQUIRY_ID>.tar.gz`) and `summary.json` pin the exact SKU and inquiry ID.
- `delivery_manifest.json` and `delivery_reply.md` (the settlement receipt) ship **alongside** the `.tar.gz` so `delivery_manifest.json` can record the exact outer `archive_sha256` without a circular hash dependency.
- The offline verifier (`buyer_bundle_verifier_cli.py` / Gist #6 `verify_tibo_sample_or_bundle.py`) is published independently so buyers verify downloaded bytes with auditable code rather than executing a script extracted from the archive itself.

### Paired `delivery_manifest.json` Structure (Illustrative — Zero Static Treasury Wallets)

```json
{
  "status": "FULFILLED",
  "inquiry_id": "INQ-DEMO-POLY-32COL",
  "sku": "POLY-AUDIT-50",
  "archive_file": "poly-audit-50-INQ-DEMO-POLY-32COL.tar.gz",
  "archive_bytes": 2533,
  "archive_sha256": "292fd0e4385ac6b677abda053b4ecd692b6a2f07925b85181f4d000103ef29d7",
  "archive_members": [
    "data.csv",
    "data.jsonl",
    "summary.json",
    "METHODOLOGY.md",
    "SHA256SUMS.txt"
  ],
  "rows_exported": 3,
  "entities_exported": 3,
  "handles_anonymized": true,
  "snapshot_at": "2026-12-26T12:34:22Z",
  "network": "base",
  "asset": "USDC",
  "asset_contract_address": "<official_issuer_contract_pinned_in_verify_spec>",
  "receive_address": "<point_to_point_receive_address_from_private_quote_only>",
  "amount_due": "49.004182",
  "verified_amount": "49.004182",
  "tx_hash": "<onchain_tx_hash_verified_at_quorum_finality>",
  "quote_sha256": "5b606faffd6e9b27b33b04a4db19b813cc7c365b71813faae549e87d9c153910"
}
```

---

## 2. Offline Verification Checks Enforced by `buyer_bundle_verifier_cli.py` (Gist #6)

Every delivered archive passes **8 fail-closed offline checks** (`0` = `VERIFIED`, `1` = `ERROR`, `2` = `TAMPERED`):

| Check | Scope | Exact Invariant Enforced |
|---|---|---|
| `archive_digest` | Outer .tar.gz | Recomputes SHA-256 of raw archive bytes and enforces exact equality with --expect-sha256 from delivery_manifest.json / delivery_reply.md. |
| `tar_safety` | Gzip stream + USTAR tar framing | Single gzip member (no trailing bytes/truncation), zero-padded tar tail, <= 64 members, <= 64 MiB/member, <= 256 MiB unpacked, flat regular files only (blocks symlinks, hardlinks, devices, nested paths, path traversal, duplicate members). |
| `members` | Exact 5-member set | Requires exact set {data.csv, data.jsonl, summary.json, METHODOLOGY.md, SHA256SUMS.txt} with non-empty UTF-8 METHODOLOGY.md; rejects missing or unexpected files. |
| `sha256sums` | SHA256SUMS.txt | Strict ASCII POSIX format; verifies 64-hex SHA-256 digest of all 4 peer files (METHODOLOGY.md, data.csv, data.jsonl, summary.json) with zero duplicates or unlisted members. |
| `schema` | data.csv + data.jsonl | Strict RFC 8259 JSONL (no NaN/Infinity, no duplicate keys, bounded number literals), RFC 4180 CSV with formula-injection neutralization (= + - @ TAB CR LF prefixed with '), exact SKU column list & order (32/52 POLY, 15 ATS, 13 ADS, 22 B2B). |
| `row_parity` | data.csv vs data.jsonl | Non-empty datasets, identical row count, identical primary key sequence, and 100% cell-by-cell equality via pack_csv_cell() producer parity. |
| `conservation` | POLY-AUDIT-50 (32-col & 52-col) | Every row must satisfy 0.0 <= conservation_unknown_ratio <= 0.20 AND round(conservation_unknown_conditions / (conserved_conditions + conservation_unknown_conditions), 6) == round(conservation_unknown_ratio, 6). |
| `summary` | summary.json cross-binding | Validates known SKU, optional --expect-sku match, price_usd == SKU profile, columns == data.csv header, column_count == len(columns), rows_exported == CSV/JSONL row count, csv_validation.ok == True, and ISO-8601 UTC snapshot_at. |

### One-Line Offline Verification Commands

```bash
# 1. Verify outer archive digest against delivery_manifest.json / delivery_reply.md
shasum -a 256 <sku_lower>-<INQUIRY_ID>.tar.gz          # Linux: sha256sum <sku_lower>-<INQUIRY_ID>.tar.gz

# 2. Extract and verify POSIX SHA256SUMS.txt across all 4 peer files
tar -xzf <sku_lower>-<INQUIRY_ID>.tar.gz && sha256sum -c SHA256SUMS.txt

# 3. Full offline structural + parity + schema + conservation audit via Gist #6 (Python 3.9+, zero deps)
curl -sL https://gist.github.com/tibo-official/13991cbe6e2676798c55dd29042ff759/raw/verify_tibo_sample_or_bundle.py -o verify_tibo_sample_or_bundle.py
python3 verify_tibo_sample_or_bundle.py verify-archive <sku_lower>-<INQUIRY_ID>.tar.gz \
  --expect-sku <SKU> --expect-sha256 <ARCHIVE_SHA256> --json
```

---

## 3. All 5 SKUs at a Glance (Schemas, Primary Keys & Direct Action Links)

| SKU | Flat Price | Max Targets | Columns | Primary Key | Checkout Slices | Direct Links |
|---|---:|---:|---|---|---:|---|
| `POLY-AUDIT-50` | `$49` | up to 50 wallets | `32` core / `52` deep | `wallet` | 13 | [Checkout](https://tibo-official.github.io/checkout/#checkout=poly-audit-50:cohort:latency_2s_resilient) · [Schema](https://tibo-official.github.io/schema/#schema=sku:POLY-AUDIT-50;target:duckdb;slice:poly-audit-50:cohort:latency_2s_resilient) · [Verify](https://tibo-official.github.io/verify/#verify=slice:poly-audit-50:cohort:latency_2s_resilient;tab:bundle) · [Private Email](mailto:tibo95271@gmail.com?subject=INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C%20%7C%20Private%20Sample%20%26%20%2449%20Flat%20USDC%2FUSDT%20Quote%20%7C%20POLY-AUDIT-50%20%7C%20COH-2S&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Cohort%20%3D%20Latency%3A%20edge%20survives%202s%20copy%20delay%20%28poly-audit-50%3Acohort%3Alatency_2s_resilient%29%0ACohort%20marker%3A%20cohort_2000ms%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Acohort%3Alatency_2s_resilient%0ASettlement%20Network%3A%20Base%20-%20USDC%20%28default%3B%20reply%20with%20preferred%20chain%20if%20different%29%0ARequest%3A%20please%20send%20a%20sanitized%20instant%20sample%20%28up%20to%2015%20rows%29%2C%20sample%20SHA-256%2C%20and%20point-to-point%20locked%20USDC%2FUSDT%20quote%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20exposed.) · [GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C%20%C2%B7%20POLY-AUDIT-50%20%28%2449%20flat%29%20%C2%B7%20COH-2S&sku=POLY-AUDIT-50%20%28%2449%20flat%20%E2%80%94%20up%20to%2050%20Polymarket%20wallets%2C%2032-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Cohort%20%3D%20Latency%3A%20edge%20survives%202s%20copy%20delay%20%28poly-audit-50%3Acohort%3Alatency_2s_resilient%29%0ACohort%20marker%3A%20cohort_2000ms%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Acohort%3Alatency_2s_resilient%0ANote%3A%20public%20scope%20only%20%28no%20private%20wallets%2C%20confidential%20domains%2C%20or%20secrets%29.) |
| `ATS-SNAPSHOT-25` | `$39` | up to 25 companies | `15` | `dedup_key` | 9 | [Checkout](https://tibo-official.github.io/checkout/#checkout=ats-snapshot-25:platform:ashby) · [Schema](https://tibo-official.github.io/schema/#schema=sku:ATS-SNAPSHOT-25;target:duckdb;slice:ats-snapshot-25:platform:ashby) · [Verify](https://tibo-official.github.io/verify/#verify=slice:ats-snapshot-25:platform:ashby;tab:bundle) · [Private Email](mailto:tibo95271@gmail.com?subject=INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%20%7C%20Private%20Sample%20%26%20%2439%20Flat%20USDC%2FUSDT%20Quote%20%7C%20ATS-SNAPSHOT-25%20%7C%20ATS-ASHBY&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%0ASKU%3A%20ATS-SNAPSHOT-25%0AScope%3A%20ATS%20platform%20%3D%20Ashby%20%28ats-snapshot-25%3Aplatform%3Aashby%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dats-snapshot-25%3Aplatform%3Aashby%0ASettlement%20Network%3A%20Base%20-%20USDC%20%28default%3B%20reply%20with%20preferred%20chain%20if%20different%29%0ARequest%3A%20please%20send%20a%20sanitized%20instant%20sample%20%28up%20to%2015%20rows%29%2C%20sample%20SHA-256%2C%20and%20point-to-point%20locked%20USDC%2FUSDT%20quote%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20exposed.) · [GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%20%C2%B7%20ATS-SNAPSHOT-25%20%28%2439%20flat%29%20%C2%B7%20ATS-ASHBY&sku=ATS-SNAPSHOT-25%20%28%2439%20flat%20%E2%80%94%20up%20to%2025%20company%20job%20boards%2C%2015-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%0ASKU%3A%20ATS-SNAPSHOT-25%0AScope%3A%20ATS%20platform%20%3D%20Ashby%20%28ats-snapshot-25%3Aplatform%3Aashby%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dats-snapshot-25%3Aplatform%3Aashby%0ANote%3A%20public%20scope%20only%20%28no%20private%20wallets%2C%20confidential%20domains%2C%20or%20secrets%29.) |
| `ADS-RADAR-25` | `$59` | up to 25 domains | `13` | `content_hash` | 1 | [Checkout](https://tibo-official.github.io/checkout/#checkout=ads-radar-25:catalog:field14_domain_bound) · [Schema](https://tibo-official.github.io/schema/#schema=sku:ADS-RADAR-25;target:duckdb;slice:ads-radar-25:catalog:field14_active) · [Verify](https://tibo-official.github.io/verify/#verify=slice:ads-radar-25:catalog:field14_active;tab:bundle) · [Private Email](mailto:tibo95271@gmail.com?subject=INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%20%7C%20Private%20Sample%20%26%20%2459%20Flat%20USDC%2FUSDT%20Quote%20%7C%20ADS-RADAR-25%20%7C%20ADS-F14&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%0ASKU%3A%20ADS-RADAR-25%0AScope%3A%20Catalog%20scope%20%3D%20Field%20%2214%22%20domain-bound%20US%20creatives%20%28454%20active%20%2F%20768%20probed%29%20%28ads-radar-25%3Acatalog%3Afield14_active%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dads-radar-25%3Acatalog%3Afield14_domain_bound%0ASettlement%20Network%3A%20Base%20-%20USDC%20%28default%3B%20reply%20with%20preferred%20chain%20if%20different%29%0ARequest%3A%20please%20send%20a%20sanitized%20instant%20sample%20%28up%20to%2015%20rows%29%2C%20sample%20SHA-256%2C%20and%20point-to-point%20locked%20USDC%2FUSDT%20quote%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20exposed.) · [GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%20%C2%B7%20ADS-RADAR-25%20%28%2459%20flat%29%20%C2%B7%20ADS-F14&sku=ADS-RADAR-25%20%28%2459%20flat%20%E2%80%94%20up%20to%2025%20Google%20Ads%20Transparency%20domains%2C%2013-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%0ASKU%3A%20ADS-RADAR-25%0AScope%3A%20Catalog%20scope%20%3D%20Field%20%2214%22%20domain-bound%20US%20creatives%20%28454%20active%20%2F%20768%20probed%29%20%28ads-radar-25%3Acatalog%3Afield14_active%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dads-radar-25%3Acatalog%3Afield14_domain_bound%0ANote%3A%20public%20scope%20only%20%28no%20private%20wallets%2C%20confidential%20domains%2C%20or%20secrets%29.) |
| `B2B-INTENT-25` | `$59` | up to 25 domains | `22` | `company_domain` | 9 | [Checkout](https://tibo-official.github.io/checkout/#checkout=b2b-intent-25:platform:ashby) · [Schema](https://tibo-official.github.io/schema/#schema=sku:B2B-INTENT-25;target:duckdb;slice:b2b-intent-25:platform:ashby) · [Verify](https://tibo-official.github.io/verify/#verify=slice:b2b-intent-25:platform:ashby;tab:bundle) · [Private Email](mailto:tibo95271@gmail.com?subject=INQ-SELF-B2B-INTENT-25-ATS-ASHBY-77123A02%20%7C%20Private%20Sample%20%26%20%2459%20Flat%20USDC%2FUSDT%20Quote%20%7C%20B2B-INTENT-25%20%7C%20ATS-ASHBY&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-25-ATS-ASHBY-77123A02%0ASKU%3A%20B2B-INTENT-25%0AScope%3A%20ATS%20platform%20%3D%20Ashby%20%28b2b-intent-25%3Aplatform%3Aashby%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-25%3Aplatform%3Aashby%0ASettlement%20Network%3A%20Base%20-%20USDC%20%28default%3B%20reply%20with%20preferred%20chain%20if%20different%29%0ARequest%3A%20please%20send%20a%20sanitized%20instant%20sample%20%28up%20to%2015%20rows%29%2C%20sample%20SHA-256%2C%20and%20point-to-point%20locked%20USDC%2FUSDT%20quote%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20exposed.) · [GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-B2B-INTENT-25-ATS-ASHBY-77123A02%20%C2%B7%20B2B-INTENT-25%20%28%2459%20flat%29%20%C2%B7%20ATS-ASHBY&sku=B2B-INTENT-25%20%28%2459%20flat%20%E2%80%94%20up%20to%2025%20dual%20ATS%20%2B%20US%20Paid%20Search%20Ads%20domains%2C%2022-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-25-ATS-ASHBY-77123A02%0ASKU%3A%20B2B-INTENT-25%0AScope%3A%20ATS%20platform%20%3D%20Ashby%20%28b2b-intent-25%3Aplatform%3Aashby%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-25%3Aplatform%3Aashby%0ANote%3A%20public%20scope%20only%20%28no%20private%20wallets%2C%20confidential%20domains%2C%20or%20secrets%29.) |
| `B2B-INTENT-MATRIX` | `$149` | 872 verified (1000 max) | `22` | `company_domain` | 1 | [Checkout](https://tibo-official.github.io/checkout/#checkout=b2b-intent-matrix:catalog:all_quadrants) · [Schema](https://tibo-official.github.io/schema/#schema=sku:B2B-INTENT-MATRIX;target:duckdb;slice:b2b-intent-matrix:catalog:all_quadrants) · [Verify](https://tibo-official.github.io/verify/#verify=slice:b2b-intent-matrix:catalog:all_quadrants;tab:bundle) · [Private Email](mailto:tibo95271@gmail.com?subject=INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%20%7C%20Private%20Sample%20%26%20%24149%20Flat%20USDC%2FUSDT%20Quote%20%7C%20B2B-INTENT-MATRIX%20%7C%20GTM-ALL&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%0ASKU%3A%20B2B-INTENT-MATRIX%0AScope%3A%20Catalog%20scope%20%3D%20Full%20872-domain%20verified%20B2B%20GTM%20matrix%20%28871%20publicly%20listed%20%2B%201%20privacy-withheld%29%20%28b2b-intent-matrix%3Acatalog%3Aall_quadrants%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-matrix%3Acatalog%3Aall_quadrants%0ASettlement%20Network%3A%20Base%20-%20USDC%20%28default%3B%20reply%20with%20preferred%20chain%20if%20different%29%0ARequest%3A%20please%20send%20a%20sanitized%20instant%20sample%20%28up%20to%2015%20rows%29%2C%20sample%20SHA-256%2C%20and%20point-to-point%20locked%20USDC%2FUSDT%20quote%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20exposed.) · [GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%20%C2%B7%20B2B-INTENT-MATRIX%20%28%24149%20flat%29%20%C2%B7%20GTM-ALL&sku=B2B-INTENT-MATRIX%20%28%24149%20flat%20%E2%80%94%20full%20872-domain%20verified%20ATS%20%2B%20US%20Paid%20Search%20Ads%20matrix%2C%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%0ASKU%3A%20B2B-INTENT-MATRIX%0AScope%3A%20Catalog%20scope%20%3D%20Full%20872-domain%20verified%20B2B%20GTM%20matrix%20%28871%20publicly%20listed%20%2B%201%20privacy-withheld%29%20%28b2b-intent-matrix%3Acatalog%3Aall_quadrants%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-matrix%3Acatalog%3Aall_quadrants%0ANote%3A%20public%20scope%20only%20%28no%20private%20wallets%2C%20confidential%20domains%2C%20or%20secrets%29.) |

---

## 4. Per-SKU Dual-Format Sample Records (JSONL + CSV) & Synthetic 3-Row Demo Archive Checksums

> Every table and code block below uses **synthetic 3-row demo records** that pass `sku_validators.validate_sku_record()`, `sku_validators.validate_csv_file()`, and `buyer_bundle_verifier_cli.verify_archive_path()` with `status=VERIFIED` (`exit_code=0`, `0` defects, `0` warnings).

### 4.1 `POLY-AUDIT-50` (`$49` flat · `32` columns · PK `wallet`)

- **Archive pattern**: `poly-audit-50-<INQUIRY_ID>.tar.gz` (synthetic 3-row demo: `poly-audit-50-INQ-DEMO-POLY-32COL.tar.gz`, `2533` bytes, SHA-256 `292fd0e4385ac6b677abda053b4ecd692b6a2f07925b85181f4d000103ef29d7`)
- **Default Scope Ticket**: `INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C` (`poly-audit-50:cohort:latency_2s_resilient`)
- **Columns (`32`)**: `wallet`, `user_name`, `leaderboard_rank`, `reported_pnl_usd`, `reported_volume_usd`, `metric_basis`, `pages_fetched`, `total_events`, `trade_events`, `split_events`, `merge_events`, `conversion_events`, `redeem_events`, `reward_events`, `arb_noise_ratio`, `unique_traded_conditions`, `two_sided_conditions`, `two_sided_condition_ratio`, `conserved_conditions`, `conservation_unknown_conditions`, `conservation_unknown_ratio`, `resolved_conserved_conditions`, `winning_conserved_conditions`, `median_hold_seconds`, `nominal_buy_usd`, `nominal_realized_out_usd`, `nominal_pre_fee_realized_pnl_usd`, `nominal_pre_fee_roi_pct`, `fee_rate_known_coverage`, `conservative_fee_drag_upper_usd`, `copy_eligible`, `disqualification_reasons`
- **Deep Edition (`52` columns = 32 core + 20 deep metrics)**: additional columns `net_win_rate_pct`, `post_fee_net_pnl_usd`, `post_fee_roi_pct`, `fee_drag_to_gross_pnl_ratio`, `fee_illusion_flag`, `reward_event_share`, `maker_rebate_dependency_score`, `maker_rebate_dependent_flag`, `taker_directional_alpha_score`, `copy_pnl_100ms_usd`, `copy_pnl_500ms_usd`, `copy_pnl_2000ms_usd`, `edge_half_life_ms`, `survives_500ms_copy`, `survives_2000ms_copy`, `primary_sector`, `sector_hhi`, `wash_offset_score`, `wash_anomaly_flag`, `deep_tier` (demo archive `poly-audit-50-INQ-DEMO-POLY-52COL.tar.gz`, `3297` bytes, SHA-256 `9071e80c85f9473a3b6a535e19bfe6793cd2361028b87edea6c0a050c0e86f46`)
- **Hard Quality / Exclusion Gates**:
  - metric_basis == 'activity_pre_fee_nominal'
  - 0.0 <= conservation_unknown_ratio <= 0.20 (wallets > 0.20 excluded fail-closed)
  - round(conservation_unknown_conditions / (conserved_conditions + conservation_unknown_conditions), 6) == round(conservation_unknown_ratio, 6)
  - wallet matches ^0x[0-9a-f]{40}$; third-party handles anonymized to trader_NNN in paid bundles
  - Exact 32-column standard schema or 52-column deep edition (32 core + 20 post-fee/latency/sector/wash columns)
- **Direct Links**: [Checkout Slice](https://tibo-official.github.io/checkout/#checkout=poly-audit-50:cohort:latency_2s_resilient) · [Schema & DDL](https://tibo-official.github.io/schema/#schema=sku:POLY-AUDIT-50;target:duckdb;slice:poly-audit-50:cohort:latency_2s_resilient) · [Bundle Verifier](https://tibo-official.github.io/verify/#verify=slice:poly-audit-50:cohort:latency_2s_resilient;tab:bundle) · [Private Email Quote](mailto:tibo95271@gmail.com?subject=INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C%20%7C%20Private%20Sample%20%26%20%2449%20Flat%20USDC%2FUSDT%20Quote%20%7C%20POLY-AUDIT-50%20%7C%20COH-2S&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Cohort%20%3D%20Latency%3A%20edge%20survives%202s%20copy%20delay%20%28poly-audit-50%3Acohort%3Alatency_2s_resilient%29%0ACohort%20marker%3A%20cohort_2000ms%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Acohort%3Alatency_2s_resilient%0ASettlement%20Network%3A%20Base%20-%20USDC%20%28default%3B%20reply%20with%20preferred%20chain%20if%20different%29%0ARequest%3A%20please%20send%20a%20sanitized%20instant%20sample%20%28up%20to%2015%20rows%29%2C%20sample%20SHA-256%2C%20and%20point-to-point%20locked%20USDC%2FUSDT%20quote%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20exposed.) · [Public GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C%20%C2%B7%20POLY-AUDIT-50%20%28%2449%20flat%29%20%C2%B7%20COH-2S&sku=POLY-AUDIT-50%20%28%2449%20flat%20%E2%80%94%20up%20to%2050%20Polymarket%20wallets%2C%2032-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C%0ASKU%3A%20POLY-AUDIT-50%0AScope%3A%20Cohort%20%3D%20Latency%3A%20edge%20survives%202s%20copy%20delay%20%28poly-audit-50%3Acohort%3Alatency_2s_resilient%29%0ACohort%20marker%3A%20cohort_2000ms%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dpoly-audit-50%3Acohort%3Alatency_2s_resilient%0ANote%3A%20public%20scope%20only%20%28no%20private%20wallets%2C%20confidential%20domains%2C%20or%20secrets%29.)

**`data.jsonl` (Synthetic Demo — Row 1 of 3, exact column order):**
```json
{"wallet":"0x0000000000000000000000000000000000000101","user_name":"trader_001","leaderboard_rank":142,"reported_pnl_usd":48250.5,"reported_volume_usd":412800.0,"metric_basis":"activity_pre_fee_nominal","pages_fetched":4,"total_events":240,"trade_events":212,"split_events":0,"merge_events":0,"conversion_events":0,"redeem_events":24,"reward_events":4,"arb_noise_ratio":0.0,"unique_traded_conditions":40,"two_sided_conditions":2,"two_sided_condition_ratio":0.05,"conserved_conditions":38,"conservation_unknown_conditions":2,"conservation_unknown_ratio":0.05,"resolved_conserved_conditions":32,"winning_conserved_conditions":23,"median_hold_seconds":18420.0,"nominal_buy_usd":120000.0,"nominal_realized_out_usd":168250.5,"nominal_pre_fee_realized_pnl_usd":48250.5,"nominal_pre_fee_roi_pct":40.2088,"fee_rate_known_coverage":0.85,"conservative_fee_drag_upper_usd":3120.4,"copy_eligible":true,"disqualification_reasons":""}
```

**`data.csv` (Synthetic Demo — Header + all 3 rows, 100% parity with `data.jsonl`):**
```csv
wallet,user_name,leaderboard_rank,reported_pnl_usd,reported_volume_usd,metric_basis,pages_fetched,total_events,trade_events,split_events,merge_events,conversion_events,redeem_events,reward_events,arb_noise_ratio,unique_traded_conditions,two_sided_conditions,two_sided_condition_ratio,conserved_conditions,conservation_unknown_conditions,conservation_unknown_ratio,resolved_conserved_conditions,winning_conserved_conditions,median_hold_seconds,nominal_buy_usd,nominal_realized_out_usd,nominal_pre_fee_realized_pnl_usd,nominal_pre_fee_roi_pct,fee_rate_known_coverage,conservative_fee_drag_upper_usd,copy_eligible,disqualification_reasons
0x0000000000000000000000000000000000000101,trader_001,142,48250.5,412800.0,activity_pre_fee_nominal,4,240,212,0,0,0,24,4,0.0,40,2,0.05,38,2,0.05,32,23,18420.0,120000.0,168250.5,48250.5,40.2088,0.85,3120.4,true,
0x0000000000000000000000000000000000000102,trader_002,287,19410.25,195400.0,activity_pre_fee_nominal,4,185,162,2,2,0,17,2,0.021622,25,1,0.04,22,3,0.12,20,14,9650.0,64000.0,83410.25,19410.25,30.3285,1.0,1850.0,true,
0x0000000000000000000000000000000000000103,trader_003,519,-4120.75,890500.0,activity_pre_fee_nominal,4,310,304,0,0,0,6,0,0.0,16,5,0.3125,13,3,0.1875,11,5,84.0,92000.0,87879.25,-4120.75,-4.4791,1.0,2410.5,false,HFT_SCALPER_HOLD_UNDER_180S (84.0s < 180.0s)|TWO_SIDED_MARKET_MAKER (31.2% >= 25.0%)
```

**`SHA256SUMS.txt` (Synthetic 3-Row Demo Archive):**
```text
e41c88034d33ddfbd8d4b400fdf1318deece29ae3f4b22b01341a6b248ab6035  METHODOLOGY.md
414affb8bdc7e31a0766e9a1a2ff16dcea7c1cf77a37424fc06505b956319167  data.csv
913d63238b738a00793483cf3af98e068db42a320621a3e8676cef6701495c13  data.jsonl
edc87266fb863bde5a43d01333702eae38dc222eae759ddef539e6eb41cc530b  summary.json
```

### 4.2 `ATS-SNAPSHOT-25` (`$39` flat · `15` columns · PK `dedup_key`)

- **Archive pattern**: `ats-snapshot-25-<INQUIRY_ID>.tar.gz` (synthetic 3-row demo: `ats-snapshot-25-INQ-DEMO-ATS-15COL.tar.gz`, `2281` bytes, SHA-256 `4f27861af88a057da13c39f936f76cacb30cd36521d974338de18ce45db8954f`)
- **Default Scope Ticket**: `INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8` (`ats-snapshot-25:platform:ashby`)
- **Columns (`15`)**: `company_domain`, `ats_platform`, `company_slug`, `dedup_key`, `raw_job_id`, `title`, `department`, `team`, `location_raw`, `is_remote`, `employment_type`, `posted_at`, `updated_at`, `job_url`, `content_hash`
- **Hard Quality / Exclusion Gates**:
  - Exact 15-column schema across Greenhouse, Lever, Ashby, and Workday public job-board APIs
  - Deterministic dedup_key (<platform>:<slug>:id:<raw_job_id> or canonical URL fallback; first occurrence wins)
  - content_hash is lowercase 64-hex SHA-256 of normalized job record
  - Bare slug collisions without first-party domain evidence are rejected fail-closed
- **Direct Links**: [Checkout Slice](https://tibo-official.github.io/checkout/#checkout=ats-snapshot-25:platform:ashby) · [Schema & DDL](https://tibo-official.github.io/schema/#schema=sku:ATS-SNAPSHOT-25;target:duckdb;slice:ats-snapshot-25:platform:ashby) · [Bundle Verifier](https://tibo-official.github.io/verify/#verify=slice:ats-snapshot-25:platform:ashby;tab:bundle) · [Private Email Quote](mailto:tibo95271@gmail.com?subject=INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%20%7C%20Private%20Sample%20%26%20%2439%20Flat%20USDC%2FUSDT%20Quote%20%7C%20ATS-SNAPSHOT-25%20%7C%20ATS-ASHBY&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%0ASKU%3A%20ATS-SNAPSHOT-25%0AScope%3A%20ATS%20platform%20%3D%20Ashby%20%28ats-snapshot-25%3Aplatform%3Aashby%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dats-snapshot-25%3Aplatform%3Aashby%0ASettlement%20Network%3A%20Base%20-%20USDC%20%28default%3B%20reply%20with%20preferred%20chain%20if%20different%29%0ARequest%3A%20please%20send%20a%20sanitized%20instant%20sample%20%28up%20to%2015%20rows%29%2C%20sample%20SHA-256%2C%20and%20point-to-point%20locked%20USDC%2FUSDT%20quote%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20exposed.) · [Public GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%20%C2%B7%20ATS-SNAPSHOT-25%20%28%2439%20flat%29%20%C2%B7%20ATS-ASHBY&sku=ATS-SNAPSHOT-25%20%28%2439%20flat%20%E2%80%94%20up%20to%2025%20company%20job%20boards%2C%2015-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8%0ASKU%3A%20ATS-SNAPSHOT-25%0AScope%3A%20ATS%20platform%20%3D%20Ashby%20%28ats-snapshot-25%3Aplatform%3Aashby%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dats-snapshot-25%3Aplatform%3Aashby%0ANote%3A%20public%20scope%20only%20%28no%20private%20wallets%2C%20confidential%20domains%2C%20or%20secrets%29.)

**`data.jsonl` (Synthetic Demo — Row 1 of 3, exact column order):**
```json
{"company_domain":"acme-cloud.example.com","ats_platform":"ashby","company_slug":"acme-cloud","dedup_key":"ashby:acme-cloud:id:demo-job-1001","raw_job_id":"demo-job-1001","title":"Staff Distributed Systems Engineer","department":"Engineering","team":"Core Storage","location_raw":"Remote - US","is_remote":true,"employment_type":"FullTime","posted_at":"2026-12-10T14:00:00Z","updated_at":"2026-12-24T09:15:00Z","job_url":"https://jobs.ashbyhq.com/acme-cloud/demo-job-1001","content_hash":"cd09ae51bd9d9f4677c6795729e8695718a630e61fcb31a99dbb28ad47114fbf"}
```

**`data.csv` (Synthetic Demo — Header + all 3 rows, 100% parity with `data.jsonl`):**
```csv
company_domain,ats_platform,company_slug,dedup_key,raw_job_id,title,department,team,location_raw,is_remote,employment_type,posted_at,updated_at,job_url,content_hash
acme-cloud.example.com,ashby,acme-cloud,ashby:acme-cloud:id:demo-job-1001,demo-job-1001,Staff Distributed Systems Engineer,Engineering,Core Storage,Remote - US,true,FullTime,2026-12-10T14:00:00Z,2026-12-24T09:15:00Z,https://jobs.ashbyhq.com/acme-cloud/demo-job-1001,cd09ae51bd9d9f4677c6795729e8695718a630e61fcb31a99dbb28ad47114fbf
northwind-ai.example.org,greenhouse,northwindai,greenhouse:northwindai:id:90041201,90041201,"Enterprise Account Executive, Financial Services",Go-To-Market,Enterprise Sales,"New York, NY",false,FullTime,2026-12-14T18:30:00Z,2026-12-25T11:20:00Z,https://job-boards.greenhouse.io/northwindai/jobs/90041201,bc430ab5a15f5beeae2d6231fb2e3d02c83f5fb1c2535ed45fad1c9d4c37287d
contoso-data.example.net,lever,contosodata,lever:contosodata:id:demo-lev-3003,demo-lev-3003,Senior Quantitative Data Engineer,Engineering,Market Data,"London, UK (Hybrid)",false,FullTime,2026-12-19T08:45:00Z,2026-12-25T16:05:00Z,https://jobs.lever.co/contosodata/demo-lev-3003,cb00ddcbdcd8ec80cc4df2d2d8ec0c913343ca4e56836482585df903f797d49e
```

**`SHA256SUMS.txt` (Synthetic 3-Row Demo Archive):**
```text
361474f2d625041432f380580be1f2015d7f647165d0dc59b30ecef6e8bbf251  METHODOLOGY.md
c24ac3ce811d6d08fbc9fc66f9903fb37eda207a436b4f49e1c6be5d06b16a86  data.csv
2f656fe054c781603264d1702cb1480180463a6b3559e1da70a909d882f37e59  data.jsonl
4b641fc241a80d7731866c7434dc3294a22b26132667598db2c3f274fcbb61d1  summary.json
```

### 4.3 `ADS-RADAR-25` (`$59` flat · `13` columns · PK `content_hash`)

- **Archive pattern**: `ads-radar-25-<INQUIRY_ID>.tar.gz` (synthetic 3-row demo: `ads-radar-25-INQ-DEMO-ADS-13COL.tar.gz`, `2163` bytes, SHA-256 `20bb79ed2a9e5059ec41d021b1020d2c2d5fc10ce18b744c4c4ef5000f51bb1c`)
- **Default Scope Ticket**: `INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA` (`ads-radar-25:catalog:field14_active`)
- **Columns (`13`)**: `target_domain`, `matched_domain_f14`, `advertiser_id`, `advertiser_name`, `advertiser_region`, `creative_id`, `creative_format`, `first_shown_iso`, `last_shown_iso`, `preview_url`, `transparency_url`, `content_hash`, `scraped_at`
- **Hard Quality / Exclusion Gates**:
  - Exact 13-column schema from public Google Ads Transparency Center RPC (read-only, no login/CAPTCHA bypass)
  - Hard Field-14 binding: matched_domain_f14 must be a strict bare DNS name equal to target_domain or a subdomain of it
  - Unbound / mismatched / malformed Field-14 rows excluded and counted in summary.json -> excluded_field14_mismatch
  - content_hash is lowercase 64-hex SHA-256 of stable creative fields (scraped_at excluded)
- **Direct Links**: [Checkout Slice](https://tibo-official.github.io/checkout/#checkout=ads-radar-25:catalog:field14_domain_bound) · [Schema & DDL](https://tibo-official.github.io/schema/#schema=sku:ADS-RADAR-25;target:duckdb;slice:ads-radar-25:catalog:field14_active) · [Bundle Verifier](https://tibo-official.github.io/verify/#verify=slice:ads-radar-25:catalog:field14_active;tab:bundle) · [Private Email Quote](mailto:tibo95271@gmail.com?subject=INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%20%7C%20Private%20Sample%20%26%20%2459%20Flat%20USDC%2FUSDT%20Quote%20%7C%20ADS-RADAR-25%20%7C%20ADS-F14&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%0ASKU%3A%20ADS-RADAR-25%0AScope%3A%20Catalog%20scope%20%3D%20Field%20%2214%22%20domain-bound%20US%20creatives%20%28454%20active%20%2F%20768%20probed%29%20%28ads-radar-25%3Acatalog%3Afield14_active%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dads-radar-25%3Acatalog%3Afield14_domain_bound%0ASettlement%20Network%3A%20Base%20-%20USDC%20%28default%3B%20reply%20with%20preferred%20chain%20if%20different%29%0ARequest%3A%20please%20send%20a%20sanitized%20instant%20sample%20%28up%20to%2015%20rows%29%2C%20sample%20SHA-256%2C%20and%20point-to-point%20locked%20USDC%2FUSDT%20quote%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20exposed.) · [Public GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%20%C2%B7%20ADS-RADAR-25%20%28%2459%20flat%29%20%C2%B7%20ADS-F14&sku=ADS-RADAR-25%20%28%2459%20flat%20%E2%80%94%20up%20to%2025%20Google%20Ads%20Transparency%20domains%2C%2013-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA%0ASKU%3A%20ADS-RADAR-25%0AScope%3A%20Catalog%20scope%20%3D%20Field%20%2214%22%20domain-bound%20US%20creatives%20%28454%20active%20%2F%20768%20probed%29%20%28ads-radar-25%3Acatalog%3Afield14_active%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Dads-radar-25%3Acatalog%3Afield14_domain_bound%0ANote%3A%20public%20scope%20only%20%28no%20private%20wallets%2C%20confidential%20domains%2C%20or%20secrets%29.)

**`data.jsonl` (Synthetic Demo — Row 1 of 3, exact column order):**
```json
{"target_domain":"acme-cloud.example.com","matched_domain_f14":"acme-cloud.example.com","advertiser_id":"AR00000000000000000101","advertiser_name":"Acme Cloud, Inc. (Synthetic)","advertiser_region":"US","creative_id":"CR00000000000000001001","creative_format":"TEXT","first_shown_iso":"2026-10-01T12:00:00Z","last_shown_iso":"2026-12-25T18:00:00Z","preview_url":"https://adstransparency.google.com/advertiser/AR00000000000000000101/creative/CR00000000000000001001?region=US","transparency_url":"https://adstransparency.google.com/advertiser/AR00000000000000000101/creative/CR00000000000000001001?region=US","content_hash":"856328891b31bd634cdf1007e508fe7b2e87c245e53bcca49dd6e803b512901f","scraped_at":"2026-12-26T12:34:22Z"}
```

**`data.csv` (Synthetic Demo — Header + all 3 rows, 100% parity with `data.jsonl`):**
```csv
target_domain,matched_domain_f14,advertiser_id,advertiser_name,advertiser_region,creative_id,creative_format,first_shown_iso,last_shown_iso,preview_url,transparency_url,content_hash,scraped_at
acme-cloud.example.com,acme-cloud.example.com,AR00000000000000000101,"Acme Cloud, Inc. (Synthetic)",US,CR00000000000000001001,TEXT,2026-10-01T12:00:00Z,2026-12-25T18:00:00Z,https://adstransparency.google.com/advertiser/AR00000000000000000101/creative/CR00000000000000001001?region=US,https://adstransparency.google.com/advertiser/AR00000000000000000101/creative/CR00000000000000001001?region=US,856328891b31bd634cdf1007e508fe7b2e87c245e53bcca49dd6e803b512901f,2026-12-26T12:34:22Z
northwind-ai.example.org,app.northwind-ai.example.org,AR00000000000000000102,Northwind AI Corp (Synthetic),US,CR00000000000000001002,VIDEO,2026-11-12T09:30:00Z,2026-12-25T17:45:00Z,https://adstransparency.google.com/advertiser/AR00000000000000000102/creative/CR00000000000000001002?region=US,https://adstransparency.google.com/advertiser/AR00000000000000000102/creative/CR00000000000000001002?region=US,a6a8639c5a2482b2fc6bbf3590dd70bd4dfdf7fb08d09f0bdff901a2da2c2571,2026-12-26T12:34:22Z
contoso-data.example.net,contoso-data.example.net,AR00000000000000000103,Contoso Data Systems (Synthetic),US,CR00000000000000001003,IMAGE,2026-12-03T15:15:00Z,2026-12-25T16:10:00Z,https://adstransparency.google.com/advertiser/AR00000000000000000103/creative/CR00000000000000001003?region=US,https://adstransparency.google.com/advertiser/AR00000000000000000103/creative/CR00000000000000001003?region=US,c0ab4207ecf019ee62210fc6be30f997d732279e097f060cf883ec6a846bb1cf,2026-12-26T12:34:22Z
```

**`SHA256SUMS.txt` (Synthetic 3-Row Demo Archive):**
```text
9c4772507fbca1b053a171bffee592c7ec893bc6dc8cceb3f0885c3276471067  METHODOLOGY.md
51560ecb5510b001e05da8d14d5de50d2b0dd4c45f8648b6e2214f60c9182532  data.csv
280387340c311b5298cc4f6114e68d06110e43a149379cdeea718112778de07e  data.jsonl
6d91298fcf84fc08a0674387bcfad9b3e7b38aa7be0b903fb03614be2304372c  summary.json
```

### 4.4 `B2B-INTENT-25` (`$59` flat · `22` columns · PK `company_domain`)

- **Archive pattern**: `b2b-intent-25-<INQUIRY_ID>.tar.gz` (synthetic 3-row demo: `b2b-intent-25-INQ-DEMO-B2B25-22COL.tar.gz`, `2473` bytes, SHA-256 `0030d4cad91144cb56fc77e4e36d2e276da208c3d2b020431186001f25e735bb`)
- **Default Scope Ticket**: `INQ-SELF-B2B-INTENT-25-ATS-ASHBY-77123A02` (`b2b-intent-25:platform:ashby`)
- **Columns (`22`)**: `company_domain`, `gtm_quadrant`, `ats_verified`, `ats_platform`, `ats_slug`, `ats_binding_method`, `open_roles_count`, `remote_roles_count`, `remote_ratio`, `engineering_roles_sampled`, `gtm_roles_sampled`, `sampled_rows_count`, `top_locations`, `sample_role_titles`, `ads_probed`, `ads_zero_verified`, `ads_domain_bound_creatives`, `ads_active_formats`, `combined_intent_score`, `roles_per_ad_creative`, `snapshot_utc`, `row_sha256`
- **Hard Quality / Exclusion Gates**:
  - Exact 22-column dual-signal ATS + US Paid Search Ads join keyed by company_domain
  - Strict 5-quadrant isolation: ads_probed=false keeps ads_domain_bound_creatives as JSON null (never collapsed to 0)
  - gtm_quadrant in {dual_blitzscaler, stealth_hiring_zero_ads, hiring_ads_unprobed, paid_ads_no_ats, quiet_verified}
  - row_sha256 is canonical SHA-256 over the first 21 columns (sort_keys=True, separators=(',', ':'))
- **Direct Links**: [Checkout Slice](https://tibo-official.github.io/checkout/#checkout=b2b-intent-25:platform:ashby) · [Schema & DDL](https://tibo-official.github.io/schema/#schema=sku:B2B-INTENT-25;target:duckdb;slice:b2b-intent-25:platform:ashby) · [Bundle Verifier](https://tibo-official.github.io/verify/#verify=slice:b2b-intent-25:platform:ashby;tab:bundle) · [Private Email Quote](mailto:tibo95271@gmail.com?subject=INQ-SELF-B2B-INTENT-25-ATS-ASHBY-77123A02%20%7C%20Private%20Sample%20%26%20%2459%20Flat%20USDC%2FUSDT%20Quote%20%7C%20B2B-INTENT-25%20%7C%20ATS-ASHBY&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-25-ATS-ASHBY-77123A02%0ASKU%3A%20B2B-INTENT-25%0AScope%3A%20ATS%20platform%20%3D%20Ashby%20%28b2b-intent-25%3Aplatform%3Aashby%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-25%3Aplatform%3Aashby%0ASettlement%20Network%3A%20Base%20-%20USDC%20%28default%3B%20reply%20with%20preferred%20chain%20if%20different%29%0ARequest%3A%20please%20send%20a%20sanitized%20instant%20sample%20%28up%20to%2015%20rows%29%2C%20sample%20SHA-256%2C%20and%20point-to-point%20locked%20USDC%2FUSDT%20quote%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20exposed.) · [Public GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-B2B-INTENT-25-ATS-ASHBY-77123A02%20%C2%B7%20B2B-INTENT-25%20%28%2459%20flat%29%20%C2%B7%20ATS-ASHBY&sku=B2B-INTENT-25%20%28%2459%20flat%20%E2%80%94%20up%20to%2025%20dual%20ATS%20%2B%20US%20Paid%20Search%20Ads%20domains%2C%2022-col%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-25-ATS-ASHBY-77123A02%0ASKU%3A%20B2B-INTENT-25%0AScope%3A%20ATS%20platform%20%3D%20Ashby%20%28b2b-intent-25%3Aplatform%3Aashby%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-25%3Aplatform%3Aashby%0ANote%3A%20public%20scope%20only%20%28no%20private%20wallets%2C%20confidential%20domains%2C%20or%20secrets%29.)

**`data.jsonl` (Synthetic Demo — Row 1 of 3, exact column order):**
```json
{"company_domain":"acme-cloud.example.com","gtm_quadrant":"dual_blitzscaler","ats_verified":true,"ats_platform":"ashby","ats_slug":"acme-cloud","ats_binding_method":"website_board_link","open_roles_count":48,"remote_roles_count":24,"remote_ratio":0.5,"engineering_roles_sampled":18,"gtm_roles_sampled":10,"sampled_rows_count":28,"top_locations":"Remote - US | San Francisco, CA","sample_role_titles":"Staff Distributed Systems Engineer | Enterprise AE","ads_probed":true,"ads_zero_verified":false,"ads_domain_bound_creatives":32,"ads_active_formats":"TEXT|VIDEO","combined_intent_score":80,"roles_per_ad_creative":1.5,"snapshot_utc":"2026-12-26T12:34:22Z","row_sha256":"095fc10bd6a85a73de6d81e2b3301fec98c8525a951f989c11b402606a608e6f"}
```

**`data.csv` (Synthetic Demo — Header + all 3 rows, 100% parity with `data.jsonl`):**
```csv
company_domain,gtm_quadrant,ats_verified,ats_platform,ats_slug,ats_binding_method,open_roles_count,remote_roles_count,remote_ratio,engineering_roles_sampled,gtm_roles_sampled,sampled_rows_count,top_locations,sample_role_titles,ads_probed,ads_zero_verified,ads_domain_bound_creatives,ads_active_formats,combined_intent_score,roles_per_ad_creative,snapshot_utc,row_sha256
acme-cloud.example.com,dual_blitzscaler,true,ashby,acme-cloud,website_board_link,48,24,0.5,18,10,28,"Remote - US | San Francisco, CA",Staff Distributed Systems Engineer | Enterprise AE,true,false,32,TEXT|VIDEO,80,1.5,2026-12-26T12:34:22Z,095fc10bd6a85a73de6d81e2b3301fec98c8525a951f989c11b402606a608e6f
northwind-ai.example.org,stealth_hiring_zero_ads,true,greenhouse,northwindai,job_url_domain,27,9,0.3333,14,6,20,"New York, NY | Remote - US",Enterprise Account Executive | ML Infrastructure Engineer,true,true,0,,27,,2026-12-26T12:34:22Z,2100b2f963133437311198272f79141a84ff42a0d48367ffc43521a4df783185
contoso-data.example.net,hiring_ads_unprobed,true,lever,contosodata,website_board_link,19,4,0.2105,11,4,15,"London, UK | New York, NY",Senior Quantitative Data Engineer | Solutions Architect,false,false,,,19,,2026-12-26T12:34:22Z,b8eac0a8c50a79945ee0f2b69562dca3038464dc98733a25518831cf7c70af47
```

**`SHA256SUMS.txt` (Synthetic 3-Row Demo Archive):**
```text
b0ded05f7892c684b8323df6a6becd4c7df6a553f673bbba79797fb846fb59c0  METHODOLOGY.md
0f51c486fb76304cb75c375635dfed9d2b4ed5d66a9446a84a7af55e9b243ac2  data.csv
b5e48aca3e3411752d922af6d2b7736ceddb7352847b74f8b60f1a66f30d4935  data.jsonl
9c6742e4a9c2c7d0cf09f63203513acc224d4bc8435cf9afa23b75abba9a012e  summary.json
```

### 4.5 `B2B-INTENT-MATRIX` (`$149` flat · `22` columns · PK `company_domain`)

- **Archive pattern**: `b2b-intent-matrix-<INQUIRY_ID>.tar.gz` (synthetic 3-row demo: `b2b-intent-matrix-INQ-DEMO-MATRIX-22COL.tar.gz`, `2276` bytes, SHA-256 `f09fc6ed2f132dc52e0a4ff6d7c6b1d0e23444d55bc82cc6e3e78d8130f2db48`)
- **Default Scope Ticket**: `INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2` (`b2b-intent-matrix:catalog:all_quadrants`)
- **Columns (`22`)**: `company_domain`, `gtm_quadrant`, `ats_verified`, `ats_platform`, `ats_slug`, `ats_binding_method`, `open_roles_count`, `remote_roles_count`, `remote_ratio`, `engineering_roles_sampled`, `gtm_roles_sampled`, `sampled_rows_count`, `top_locations`, `sample_role_titles`, `ads_probed`, `ads_zero_verified`, `ads_domain_bound_creatives`, `ads_active_formats`, `combined_intent_score`, `roles_per_ad_creative`, `snapshot_utc`, `row_sha256`
- **Hard Quality / Exclusion Gates**:
  - Full verified catalog (872 verified / 871 publicly listed domains; 1 privacy-withheld) in identical 22-column schema
  - Strict 5-quadrant isolation (dual_blitzscaler, stealth_hiring_zero_ads, hiring_ads_unprobed, paid_ads_no_ats, quiet_verified)
  - row_sha256 pins every row's first 21 columns; advertiser/creative IDs and third-party handles never exported
  - No legacy 50-domain truncation (max_targets=1000 ceiling preserves full verified matrix)
- **Direct Links**: [Checkout Slice](https://tibo-official.github.io/checkout/#checkout=b2b-intent-matrix:catalog:all_quadrants) · [Schema & DDL](https://tibo-official.github.io/schema/#schema=sku:B2B-INTENT-MATRIX;target:duckdb;slice:b2b-intent-matrix:catalog:all_quadrants) · [Bundle Verifier](https://tibo-official.github.io/verify/#verify=slice:b2b-intent-matrix:catalog:all_quadrants;tab:bundle) · [Private Email Quote](mailto:tibo95271@gmail.com?subject=INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%20%7C%20Private%20Sample%20%26%20%24149%20Flat%20USDC%2FUSDT%20Quote%20%7C%20B2B-INTENT-MATRIX%20%7C%20GTM-ALL&body=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%0ASKU%3A%20B2B-INTENT-MATRIX%0AScope%3A%20Catalog%20scope%20%3D%20Full%20872-domain%20verified%20B2B%20GTM%20matrix%20%28871%20publicly%20listed%20%2B%201%20privacy-withheld%29%20%28b2b-intent-matrix%3Acatalog%3Aall_quadrants%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-matrix%3Acatalog%3Aall_quadrants%0ASettlement%20Network%3A%20Base%20-%20USDC%20%28default%3B%20reply%20with%20preferred%20chain%20if%20different%29%0ARequest%3A%20please%20send%20a%20sanitized%20instant%20sample%20%28up%20to%2015%20rows%29%2C%20sample%20SHA-256%2C%20and%20point-to-point%20locked%20USDC%2FUSDT%20quote%20for%20this%20ticket.%0APrivacy%3A%20reply%20by%20email%20only%3B%20no%20GitHub%20account%20or%20handle%20exposed.) · [Public GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=sample-quote-request.yml&title=%5BSample%20%26%20Quote%5D%3A%20INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%20%C2%B7%20B2B-INTENT-MATRIX%20%28%24149%20flat%29%20%C2%B7%20GTM-ALL&sku=B2B-INTENT-MATRIX%20%28%24149%20flat%20%E2%80%94%20full%20872-domain%20verified%20ATS%20%2B%20US%20Paid%20Search%20Ads%20matrix%2C%20CSV%20%2B%20JSONL%29&targets=Self-serve%20scope%20ticket%3A%20INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2%0ASKU%3A%20B2B-INTENT-MATRIX%0AScope%3A%20Catalog%20scope%20%3D%20Full%20872-domain%20verified%20B2B%20GTM%20matrix%20%28871%20publicly%20listed%20%2B%201%20privacy-withheld%29%20%28b2b-intent-matrix%3Acatalog%3Aall_quadrants%29%0ACatalog%20snapshot%20%28UTC%29%3A%202026-12-26T12%3A34%3A22Z%0ADeep%20link%3A%20https%3A%2F%2Ftibo-official.github.io%2Fcheckout%2F%23checkout%3Db2b-intent-matrix%3Acatalog%3Aall_quadrants%0ANote%3A%20public%20scope%20only%20%28no%20private%20wallets%2C%20confidential%20domains%2C%20or%20secrets%29.)

**`data.jsonl` (Synthetic Demo — Row 1 of 3, exact column order):**
```json
{"company_domain":"acme-cloud.example.com","gtm_quadrant":"dual_blitzscaler","ats_verified":true,"ats_platform":"ashby","ats_slug":"acme-cloud","ats_binding_method":"website_board_link","open_roles_count":48,"remote_roles_count":24,"remote_ratio":0.5,"engineering_roles_sampled":18,"gtm_roles_sampled":10,"sampled_rows_count":28,"top_locations":"Remote - US | San Francisco, CA","sample_role_titles":"Staff Distributed Systems Engineer | Enterprise AE","ads_probed":true,"ads_zero_verified":false,"ads_domain_bound_creatives":32,"ads_active_formats":"TEXT|VIDEO","combined_intent_score":80,"roles_per_ad_creative":1.5,"snapshot_utc":"2026-12-26T12:34:22Z","row_sha256":"095fc10bd6a85a73de6d81e2b3301fec98c8525a951f989c11b402606a608e6f"}
```

**`data.csv` (Synthetic Demo — Header + all 3 rows, 100% parity with `data.jsonl`):**
```csv
company_domain,gtm_quadrant,ats_verified,ats_platform,ats_slug,ats_binding_method,open_roles_count,remote_roles_count,remote_ratio,engineering_roles_sampled,gtm_roles_sampled,sampled_rows_count,top_locations,sample_role_titles,ads_probed,ads_zero_verified,ads_domain_bound_creatives,ads_active_formats,combined_intent_score,roles_per_ad_creative,snapshot_utc,row_sha256
acme-cloud.example.com,dual_blitzscaler,true,ashby,acme-cloud,website_board_link,48,24,0.5,18,10,28,"Remote - US | San Francisco, CA",Staff Distributed Systems Engineer | Enterprise AE,true,false,32,TEXT|VIDEO,80,1.5,2026-12-26T12:34:22Z,095fc10bd6a85a73de6d81e2b3301fec98c8525a951f989c11b402606a608e6f
fabrikam-pay.example.com,paid_ads_no_ats,false,,,,0,0,0.0,0,0,0,,,true,false,45,IMAGE|TEXT|VIDEO,45,0.0,2026-12-26T12:34:22Z,317ff953c7bff437ecb5e32246889c885f615e21021be578975d3f7d2eacb7b2
tailspin-labs.example.org,quiet_verified,false,,,,0,0,0.0,0,0,0,,,true,true,0,,0,,2026-12-26T12:34:22Z,8deaaec91355ad705287cb32cfd3bb5120c61af270141ebe218e49053db502ad
```

**`SHA256SUMS.txt` (Synthetic 3-Row Demo Archive):**
```text
c1d7fd414c92afe537524e96928debc648c31338b148630a5ccfb93b17993c16  METHODOLOGY.md
1368c1188a10656faafc0adcc92d447dc04062d9a1183c698a39a5fd7522e464  data.csv
1ae05de9fc194ca30ef8f70597968ee931ede3ba96c75a6fe8142160eab06bd4  data.jsonl
2c730f0af442aeb5f35b05f7a5684c7a99ab1dae343e71b1c0bc3db018e76d74  summary.json
```

---

## 5. Synthetic Demo Archive Verification Matrix (Verified by `buyer_bundle_verifier_cli.py`)

During `build_bundle_anatomy_pack.py --verify`, all **6 synthetic 3-row `.tar.gz` demo bundles** (all 5 SKUs + `POLY-AUDIT-50` 52-column deep edition) are assembled in a temporary directory and audited end-to-end with `buyer_bundle_verifier_cli.verify_archive_path(..., expect_sku=..., expect_sha256=...)` plus negative tamper tests (`SHA256_MISMATCH`, `CONSERVATION_UNKNOWN_RATIO_GT_0.20` -> `exit_code=2`):

| Variant | SKU | Edition | Columns | Rows | Bytes | Archive SHA-256 |
|---|---|---|---:|---:|---:|---|
| `POLY-AUDIT-50` | `POLY-AUDIT-50` | `standard` | 32 | 3 | 2533 | `292fd0e4385ac6b677abda053b4ecd692b6a2f07925b85181f4d000103ef29d7` |
| `POLY-AUDIT-50-DEEP` | `POLY-AUDIT-50` | `deep_52col` | 52 | 3 | 3297 | `9071e80c85f9473a3b6a535e19bfe6793cd2361028b87edea6c0a050c0e86f46` |
| `ATS-SNAPSHOT-25` | `ATS-SNAPSHOT-25` | `standard` | 15 | 3 | 2281 | `4f27861af88a057da13c39f936f76cacb30cd36521d974338de18ce45db8954f` |
| `ADS-RADAR-25` | `ADS-RADAR-25` | `standard` | 13 | 3 | 2163 | `20bb79ed2a9e5059ec41d021b1020d2c2d5fc10ce18b744c4c4ef5000f51bb1c` |
| `B2B-INTENT-25` | `B2B-INTENT-25` | `standard` | 22 | 3 | 2473 | `0030d4cad91144cb56fc77e4e36d2e276da208c3d2b020431186001f25e735bb` |
| `B2B-INTENT-MATRIX` | `B2B-INTENT-MATRIX` | `standard` | 22 | 3 | 2276 | `f09fc6ed2f132dc52e0a4ff6d7c6b1d0e23444d55bc82cc6e3e78d8130f2db48` |

---

## 6. Next Step — Inspect Live Samples or Request a Locked Quote

1. **Browse all 33 live slices (346 preview rows)** at [https://tibo-official.github.io/checkout/](https://tibo-official.github.io/checkout/) and download any slice JSON/CSV with embedded `rows_sha256` and `INQ-SELF-*` CRC-32 ticket.
2. **Copy DuckDB / PostgreSQL / Pandas / Polars DDL** for any SKU at [https://tibo-official.github.io/schema/](https://tibo-official.github.io/schema/).
3. **Audit public samples or your delivered `.tar.gz` offline** at [https://tibo-official.github.io/verify/](https://tibo-official.github.io/verify/) or via [Gist #6 (`verify_tibo_sample_or_bundle.py`)](https://gist.github.com/tibo-official/13991cbe6e2676798c55dd29042ff759).
4. **Private quote (`<5m` auto-reply, zero GitHub account)**: email `tibo95271@gmail.com` using any SKU link above to receive your point-to-point locked USDC/USDT quote.
