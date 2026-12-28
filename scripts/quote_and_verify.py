#!/usr/bin/env python3
"""quote_and_verify.py - offline sample verifier and stablecoin quote composer for polyedge-audit cloners.

    python3 -B scripts/quote_and_verify.py list-slices [--sku SKU] [--json]
    python3 -B scripts/quote_and_verify.py verify-local [--samples-dir DIR] [--slices-json FILE] [--json]
    python3 -B scripts/quote_and_verify.py quote --slice SLICE_ID --rail RAIL_ID --channel {issue,email} [--json]
        [--targets stripe.com,unknownxyz.example] [--match-file my-targets.txt] [--samples-dir samples]
    python3 -B scripts/quote_and_verify.py --self-test

Python 3.9+ standard library only, zero pip installs, zero network imports: the script never opens a socket and
never sends anything. `quote` only prints a prefilled public GitHub Issue URL (--channel issue) or a private mailto
URL (--channel email) that you open yourself. Embedded catalog snapshot: 2026-12-26T12:34:22Z (33 slices, 5 SKUs).
The embedded catalog is SHA-256 pinned by --self-test. With --targets / --match-file the quote is bound to your targets,
matched offline against the SHA-256-pinned local sample CSVs: any unmatched domain or wallet (mixed hit+miss lists
included) turns the quote into a quote-first custom live harvest scope request (fulfillment_mode=custom_harvest,
no_pay=true) with zero payment instructions and an explicit QUOTE_ONLY mailto marker (V32-04 / V33-01 / V34); the
private mailto carries one `Target: <domain>` line per matched domain and zero wallet addresses (V32-03 / V27-02).
Live pointers: GitHub Release v0.9.2 buyer bundle alongside v0.9.1..v0.7.0 and 29 Public Gists (#1-#29, including
Gist #28 ebbf3b098746075e102499a4ccdc883e).
"""
import argparse
import ast
import csv
import hashlib
import html
import io
import json
import os
import re
import stat
import sys
import tempfile
import urllib.parse

TOOL_VERSION = "1.1.0"
QUOTE_SCHEMA = "polyedge-audit-quote/v1"
VERIFY_SCHEMA = "polyedge-audit-verify-local/v1"
MICRO = 1000000
SALT_MODULUS = 9999
MAX_SALT_NONCE = 64
MAX_INPUT_BYTES = 32 * 1024 * 1024
CHANNELS = ("issue", "email")
ISSUE_TITLE_PREFIX = "[Sample & Quote]: "
CHECKOUT_URL = "https://tibo-official.github.io/checkout/"
SITE_SLICES_URL = "https://tibo-official.github.io/checkout/sample-slices.json"
SITE_SAMPLES_URL = "https://tibo-official.github.io/samples/"
LIVE_HARVEST = "custom live harvest"
RELEASE_BASE = "https://github.com/tibo-official/polyedge-audit/releases/"
BUYER_BUNDLE = {"release": "v0.9.2", "archive": "polyedge_buyer_quickstart_bundle_v0.9.2.tar.gz", "bytes": 181066,
                "sha256": "bb45f0973184c730d3adb0a315cbaed7f8c6972ee05f43b6948195bcfb9e59d2",
                "release_url": RELEASE_BASE + "tag/v0.9.2",
                "download_url": RELEASE_BASE + "download/v0.9.2/polyedge_buyer_quickstart_bundle_v0.9.2.tar.gz"}
PRIOR_RELEASES = (
    {"release": "v0.9.1", "archive": "polyedge_buyer_quickstart_bundle_v0.9.1.tar.gz", "bytes": 127729,
     "sha256": "6a5d0fb4031da1e12291c52a9939bbc3a4fbb2d620691fe70d9b10d73cb3ef10",
     "release_url": RELEASE_BASE + "tag/v0.9.1",
     "download_url": RELEASE_BASE + "download/v0.9.1/polyedge_buyer_quickstart_bundle_v0.9.1.tar.gz"},
    {"release": "v0.9.0", "archive": "polyedge_buyer_quickstart_bundle_v0.9.0.tar.gz", "bytes": 125583,
     "sha256": "c40193eda23ae4cd693349e1abfa28e23081588bdbaad2793ff99d3d864549e4",
     "release_url": RELEASE_BASE + "tag/v0.9.0",
     "download_url": RELEASE_BASE + "download/v0.9.0/polyedge_buyer_quickstart_bundle_v0.9.0.tar.gz"},
    {"release": "v0.8.0", "archive": "polyedge_buyer_quickstart_bundle_v0.8.0.tar.gz", "bytes": 34895,
     "sha256": "28c08bcdd63b76cd96ea27fe637d48e1a902c9944b21e5b4206fa15559ed7bd4",
     "release_url": RELEASE_BASE + "tag/v0.8.0",
     "download_url": RELEASE_BASE + "download/v0.8.0/polyedge_buyer_quickstart_bundle_v0.8.0.tar.gz"},
)
DEMO_BUNDLE = {"release": "v0.7.0", "archive": "polyedge_demo_preview_bundle_v0.7.0.tar.gz", "bytes": 4660,
               "sha256": "2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17",
               "release_url": RELEASE_BASE + "tag/v0.7.0",
               "download_url": RELEASE_BASE + "download/v0.7.0/polyedge_demo_preview_bundle_v0.7.0.tar.gz"}
PINNED_RELEASES = (dict(BUYER_BUNDLE, role="buyer quickstart bundle"),) + tuple(
    dict(r, role="prior buyer quickstart bundle") for r in PRIOR_RELEASES) + (
    dict(DEMO_BUNDLE, role="free demo preview bundle"),)
GIST_ROWS = (
    (1, "4512c0ee13a391d9e200e0d3cd75f686", "polymarket_word_boundary_classifier.py", "Polymarket word-boundary sector classifier"),
    (2, "241deb26a9296a2129154d6aa8ab54fd", "polymarket_maker_rebate_mirage_filter.py", "Polymarket maker-rebate mirage filter"),
    (3, "75ab24846ce8d27a481a8af49814c977", "multi_ats_33x_delta_poller.py", "Multi-ATS 33.3x delta poller"),
    (4, "a6328ec6f3ea69205a4522b9c159a73c", "google_ads_field14_domain_binder.py", "Google Ads field-14 domain binder"),
    (5, "0a343c8bba98c93d6e6ade47aa81044f", "reproduce_polymarket_decay.py", "Polymarket execution-delay decay reproducer"),
    (6, "13991cbe6e2676798c55dd29042ff759", "verify_tibo_sample_or_bundle.py", "Sample CSV and bundle verifier"),
    (7, "e7c08ac7c05326ce2a2e78b96aa6d03d", "query_b2b_intent_quadrants.py", "B2B ATS x Google Ads quadrant explorer"),
    (8, "0df665aa8f1d24114ab6ad8bb2d71109", "benchmark_ats_hiring_signals.py", "ATS hiring velocity benchmark"),
    (9, "596669ff84cecf1ad56b161143359648", "audit_b2b_google_ads_signals.py", "Google Ads creative density vs hiring audit"),
    (10, "4bc7f5d6ea177d836e025b6079950c03", "audit_polymarket_sector_bleed.py", "Polymarket sector bleed auditor"),
    (11, "71c573082017b0738a98cdd9f61525e2", "audit_polymarket_kelly_drawdown.py", "Polymarket fractional-Kelly drawdown auditor"),
    (12, "19481e11d47856992ff1066d5de55a19", "audit_b2b_eng_to_gtm_velocity.py", "B2B engineering-to-GTM velocity audit"),
    (13, "f960335da353b442250e1385792b7e0c", "audit_polymarket_negrisk_fee_drag.py", "Polymarket NegRisk fee-drag auditor"),
    (14, "b71aa812a6b9e15db003c57dfca9543a", "match_b2b_abm_stealth_signals.py", "B2B stealth ABM domain matcher"),
    (15, "cc30853c178451ef4b33be47d58bf37d", "query_tibo_samples_sql.py", "Zero-clone SQLite sample evaluator"),
    (16, "e8511ce09366e0d1a81cf0c30becfc58", "audit_b2b_blitzscaler_ad_efficiency.py", "B2B blitzscaler ad-efficiency audit"),
    (17, "586f30b31abfe182157b12db100531d1", "audit_polymarket_maker_rebate_illusion.py", "Polymarket maker-rebate illusion auditor"),
    (18, "71e140c87cfc23acb8daf3b025cb67a9", "try_tibo_buyer_fit.py", "Zero-clone buyer-fit evaluator"),
    (19, "ab8214601086f3c452dfcc50aa15368e", "match_b2b_872_targets.py", "872-domain batch target matcher"),
    (20, "13f9fbc071c698f33c4d5b93cc28fce5", "screen_polymarket_followed_wallets.py", "Polymarket followed-wallet screener"),
    (21, "0b493f11432aac008e8f81efbfdb8a03", "preview_and_order_tibo_slice.py", "5-SKU slice previewer and order composer"),
    (22, "3d2c8d50df374dce7b93f92731a15c73", "calc_b2b_abm_signal_roi.py", "B2B ABM signal ROI calculator"),
    (23, "2295d2c809a1ddade62d7d5a4bc91ce4", "match_b2b_928_expanded_targets.py", "928-company expanded B2B matcher"),
    (24, "1a418537fbc442bf8724a6750f2f51aa", "audit_polymarket_copy_portfolio.py", "Polymarket basket NegRisk auditor"),
    (25, "1d3f68205c0f38c51ef3767ee624c9b5", "inspect_and_order_from_v080_release.py", "Release v0.8.0 tarball inspector and order CLI"),
    (26, "2c4e8094400e6666d33326239aa24ebb", "screen_active_polymarket_50_cliffs.py", "Active 50-market Polymarket liquidity-cliff screener"),
    (27, "5d454b849bafbf9b9c7ac9c79f5f1841", "inspect_and_order_from_v090_release.py", "Release v0.9.0 cliff bundle inspector and order CLI"),
    (28, "ebbf3b098746075e102499a4ccdc883e", "inspect_and_scope_v091_release.py", "Release v0.9.1 batch scoper and zero-wallet order CLI"),
    (29, "d5f91c781e67b8d7b43bae1f2e059f90", "inspect_and_scope_v092_release.py", "Release v0.9.2 1,111-target scoper and zero-wallet order CLI"))
PUBLIC_GISTS = tuple({"number": n, "gist_id": g, "short_id": g[:8], "filename": f, "title": t,
                      "url": "https://gist.github.com/tibo-official/" + g} for n, g, f, t in GIST_ROWS)
TARGET_LINE_PREFIX, CUSTOM_LINE_PREFIX, QUOTE_ONLY_MARKER = "Target: ", "Custom harvest target: ", "QUOTE_ONLY"
TARGET_BEARING_PREFIXES = (TARGET_LINE_PREFIX, CUSTOM_LINE_PREFIX)
TARGET_CAP, MAX_TARGETS = 25, 5000
NO_PAY_LINE = ("Payment: none with this request. No wallet connection, address or transfer is needed; the desk "
               "confirms the scope and the deliverable row count (it can be 0) first.")
FULFILL_NO_PAY_LINE = ("Fulfillment: custom_harvest (QUOTE_ONLY, no_pay=true). At least one target is outside the "
                       "verified sample, so this whole ask is a quote-first custom live harvest.")
NO_PAY_FORBIDDEN = ("payment instruction", "send exactly", "settlement network", "receive address", "single transfer",
                    "token contract")
TARGET_CSVS = {"b2b-verified-coverage.csv": "domain", "ats-snapshot-25-sample.csv": "company_domain",
               "ads-radar-25-sample.csv": "target_domain"}
POLY_CSV = "poly-audit-50-sample.csv"
_SPLIT_RE = re.compile(r"[\s,;|\"'<>(){}\[\]]+")
_DOMAIN_RE = re.compile(r"(?=.{3,253}\Z)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
_POLY_ID_RE = re.compile(r"0x[0-9a-fA-F]{4}\.\.\.[0-9a-fA-F]{4}")
_WALLET_FIND_RE = re.compile(r"(?<![0-9A-Za-z])0x[0-9a-fA-F]{40}(?![0-9A-Za-z])")
_WALLET_LIKE_RE = re.compile(r"0x[0-9a-fA-F]{4,}|(?<![0-9A-Za-z])(?:T[1-9A-HJ-NP-Za-km-z]{33}|"
                             r"[1-9A-HJ-NP-Za-km-z]{32,44})(?![0-9A-Za-z])")
# Why: V10-03 / V13-02 - the public Issue promises a public thread reply and never a private / email-only one; the
# mailto promises a private email reply and never a public thread. Each URL carries exactly one channel.
ISSUE_REPLY = ("Reply channel: public GitHub Issue. The quote reply will be posted on this public GitHub Issue "
               "thread, visible to anyone.")
ISSUE_SAFETY = ("Public thread: never paste private keys, seed phrases, wallet connections or confidential target "
                "lists here.")
EMAIL_REPLY = ("Reply channel: private email. Please send the quote by private email reply only; no GitHub account "
               "or handle needed.")
ISSUE_FORBIDDEN = ("mailto", "@", "e-mail", "private email", "email only", "email reply", "reply by email",
                   "private quote", "private reply", "private custom cohort")
# Why: V18-04 - same six phrases as buyer_bundle_verifier_cli.py, matched on up-to-3x URL-decoded, lowercase
# alnum-folded text so %2520 / + / punctuation / doubled whitespace cannot split a phrase.
ISSUE_URL_FORBIDDEN_WORDING = ("reply by email only", "private email reply only", "private custom cohort quote",
                               "email only", "reply channel private email", "no github account or handle needed")
ISSUE_URL_KEYS = ("issue_url", "github_issue_url")
TOTALS_KEYS = ("totals", "catalog_totals")
URL_DECODE_PASSES = 3
# Why: V19-03 - a mailto may carry exactly one recipient and only these query keys; cc / bcc / to / reply-to / from /
# sender (or anything else) could silently copy the request to a third party, so the allowlist fails closed.
MAILTO_ALLOWED_KEYS = ("subject", "body")
# Why: V19-03 - `E-mail--Only` / `e_mail_only` must fold to the same `email only` banned phrase.
_E_MAIL_RE = re.compile(r"(?<![a-z0-9])e[\s_-]+mail(?![a-z0-9])", re.IGNORECASE)
LIVE_HARVEST_FORBIDDEN = ("live stock", "instant", "exact match", "in stock")
NETWORK_MODULES = ('socket', 'ssl', 'http', 'urllib.request', 'urllib.error', 'urllib.response', 'ftplib', 'smtplib', 'poplib', 'imaplib', 'telnetlib', 'nntplib', 'xmlrpc', 'asyncio', 'subprocess', 'webbrowser', 'requests', 'urllib3', 'httpx', 'aiohttp', 'selectors', 'multiprocessing', 'ctypes', 'importlib', 'socketserver', 'wsgiref', 'email.mime', 'smtpd')
_EMAIL_ONLY_RE = re.compile(r"\be-?mail\b[^.\n]{0,40}\bonly\b|\bonly\b[^.\n]{0,24}\bby\s+(?:private\s+)?e-?mail\b",
                            re.IGNORECASE)
_PUBLIC_REPLY_RE = re.compile(r"public\s+github\s+issue|issue\s+thread|github\.com/", re.IGNORECASE)
_AMOUNT_RE = re.compile(r"(?<![0-9.])[0-9]+\.[0-9]{6}(?![0-9])")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")
_EVM_ADDR_RE = re.compile(r"0x[0-9a-fA-F]{40}")
_TRON_ADDR_RE = re.compile(r"T[1-9A-HJ-NP-Za-km-z]{33}")
_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
# Why: V22-01 - `[first half](#)second half` renders as one joined address / amount, so labels are kept inline and
# targets are scanned on their own lines. V23-01 - targets may nest balanced parentheses (`(https://x.test/a(b(c)))`);
# a character scanner follows them up to MD_LINK_MAX_PAREN_DEPTH levels and fails closed beyond that.
MD_LINK_PASSES = 4
MD_LINK_MAX_PAREN_DEPTH = 16
HTML_UNESCAPE_PASSES = 3
# Why: V23-06 - numeric character references decode to any digit / letter and are never producer output, so they are
# rejected unconditionally, even when surrounded by whitespace.
_NUMERIC_CHAR_REF_RE = re.compile(r"&#(?:[0-9]+|[xX][0-9a-fA-F]+);?")
_MD_EMPHASIS_RE = re.compile(r"[*_~`]+")
_EVM_LIKE_RE = re.compile(r"0x[0-9a-fA-F]{40}")
_B58_RUN_RE = re.compile(r"(?<![0-9A-Za-z])[1-9A-HJ-NP-Za-km-z]{32,44}(?![0-9A-Za-z])")
_NUM = r"[0-9]+(?:[.,][0-9]+)*"
_PAY_AMOUNT_RE = re.compile(
    r"\b(?:pay|send|transfer|remit|deposit|wire)\b[ \t\u00a0]*[:=]?[ \t\u00a0]*"
    r"(?:(?:exactly|only|just|now|then|us|me|the|a|total|of|another|extra)[ \t\u00a0]+){0,3}"
    r"(%s)(?!\w|[.,][0-9])" % _NUM, re.IGNORECASE)
_ASSET_AMOUNT_RE = re.compile(r"(?<![\w.,])(%s)[ \t\u00a0]*(?:USDC|USDT|USD|dollars?)\b|"
                              r"\b(?:USDC|USDT|USD)[ \t\u00a0]*(%s)(?![\w.,])" % (_NUM, _NUM), re.IGNORECASE)
_DOLLAR_AMOUNT_RE = re.compile(r"\$[ \t\u00a0]*(%s)(?![\w.,])" % _NUM)

EMBEDDED_SHA256 = "56688ba11711392720f2eef90715fa735cd8b7f0949e778d47eb1d1cc3ca5684"
EMBEDDED_JSON = r"""{
 "contact": {
  "email": "tibo95271@gmail.com",
  "issue_base": "https://github.com/tibo-official/polyedge-audit/issues/new",
  "issue_template": "sample-quote-request.yml"
 },
 "digest_vector": {
  "columns": [
   "slice",
   "rank",
   "pnl",
   "flag"
  ],
  "rows": [
   [
    "vector",
    1,
    -2.5,
    true
   ],
   [
    "\u00e9",
    0,
    null,
    false
   ]
  ],
  "sha256": "99b52026a7e69a0992c007048579fde7c750918885442565e37baa136d732cf4"
 },
 "rails": [
  {
   "asset": "USDC",
   "chain_id": 8453,
   "chain_label": "Base",
   "contract_address": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
   "contract_address_masked": "0x8335...2913",
   "decimals": 6,
   "family": "evm",
   "issue_option": "Base \u2014 USDC (default)",
   "key": "base-usdc",
   "label": "Base \u2014 USDC",
   "network": "base"
  },
  {
   "asset": "USDT",
   "chain_id": 8453,
   "chain_label": "Base",
   "contract_address": "0xfde4C96c8593536E31F229EA8f37b2ADa2699bb2",
   "contract_address_masked": "0xfde4...9bb2",
   "decimals": 6,
   "family": "evm",
   "issue_option": "Base \u2014 USDT",
   "key": "base-usdt",
   "label": "Base \u2014 USDT",
   "network": "base"
  },
  {
   "asset": "USDC",
   "chain_id": 42161,
   "chain_label": "Arbitrum One",
   "contract_address": "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
   "contract_address_masked": "0xaf88...5831",
   "decimals": 6,
   "family": "evm",
   "issue_option": "Arbitrum \u2014 USDC",
   "key": "arbitrum-usdc",
   "label": "Arbitrum \u2014 USDC",
   "network": "arbitrum"
  },
  {
   "asset": "USDT",
   "chain_id": 42161,
   "chain_label": "Arbitrum One",
   "contract_address": "0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9",
   "contract_address_masked": "0xFd08...Cbb9",
   "decimals": 6,
   "family": "evm",
   "issue_option": "Arbitrum \u2014 USDT",
   "key": "arbitrum-usdt",
   "label": "Arbitrum \u2014 USDT",
   "network": "arbitrum"
  },
  {
   "asset": "USDC",
   "chain_id": 137,
   "chain_label": "Polygon PoS",
   "contract_address": "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359",
   "contract_address_masked": "0x3c49...3359",
   "decimals": 6,
   "family": "evm",
   "issue_option": "Polygon \u2014 USDC",
   "key": "polygon-usdc",
   "label": "Polygon \u2014 USDC",
   "network": "polygon"
  },
  {
   "asset": "USDT",
   "chain_id": 137,
   "chain_label": "Polygon PoS",
   "contract_address": "0xc2132D05D31c914a87C6611C10748AEb04B58e8F",
   "contract_address_masked": "0xc213...8e8F",
   "decimals": 6,
   "family": "evm",
   "issue_option": "Polygon \u2014 USDT",
   "key": "polygon-usdt",
   "label": "Polygon \u2014 USDT",
   "network": "polygon"
  },
  {
   "asset": "USDC",
   "chain_id": null,
   "chain_label": "Solana",
   "contract_address": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
   "contract_address_masked": "EPjFWd...Dt1v",
   "decimals": 6,
   "family": "solana",
   "issue_option": "Solana \u2014 USDC",
   "key": "solana-usdc",
   "label": "Solana \u2014 USDC",
   "network": "solana"
  },
  {
   "asset": "USDT",
   "chain_id": null,
   "chain_label": "Tron (TRC-20)",
   "contract_address": "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t",
   "contract_address_masked": "TR7NHq...Lj6t",
   "decimals": 6,
   "family": "tron",
   "issue_option": "Tron (TRC-20) \u2014 USDT",
   "key": "tron-usdt",
   "label": "Tron (TRC-20) \u2014 USDT",
   "network": "tron"
  }
 ],
 "sample_csvs": {
  "ads-radar-25-sample.csv": {
   "bytes": 8544,
   "data_rows": 20,
   "sha256": "4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa"
  },
  "ats-snapshot-25-sample.csv": {
   "bytes": 6993,
   "data_rows": 20,
   "sha256": "164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64"
  },
  "b2b-verified-coverage.csv": {
   "bytes": 42776,
   "data_rows": 872,
   "sha256": "df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7"
  },
  "poly-audit-50-sample.csv": {
   "bytes": 4236,
   "data_rows": 15,
   "sha256": "92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d"
  }
 },
 "schema": "polyedge-audit-quote-catalog/v1",
 "skus": [
  {
   "code": "POLY-AUDIT-50",
   "default_slice": "poly-audit-50:cohort:latency_2s_resilient",
   "dimensions": [
    {
     "key": "sector",
     "label": "By sector",
     "slices": [
      "poly-audit-50:sector:politics",
      "poly-audit-50:sector:macro",
      "poly-audit-50:sector:crypto",
      "poly-audit-50:sector:sports",
      "poly-audit-50:sector:tech_ai",
      "poly-audit-50:sector:culture",
      "poly-audit-50:sector:multi_sector"
     ]
    },
    {
     "key": "cohort",
     "label": "By latency / trap cohort",
     "slices": [
      "poly-audit-50:cohort:latency_2s_resilient",
      "poly-audit-50:cohort:latency_500ms_only",
      "poly-audit-50:cohort:latency_100ms_fragile",
      "poly-audit-50:cohort:trap_fee_illusion",
      "poly-audit-50:cohort:trap_rebate_farmer",
      "poly-audit-50:cohort:trap_mm_arb_wash"
     ]
    }
   ],
   "price_usd": 49,
   "title": "POLY-AUDIT-50 \u2014 Polymarket copy-decay wallet audit",
   "unit": "wallets"
  },
  {
   "code": "B2B-INTENT-25",
   "default_slice": "b2b-intent-25:platform:ashby",
   "dimensions": [
    {
     "key": "platform",
     "label": "By ATS platform",
     "slices": [
      "b2b-intent-25:platform:ashby",
      "b2b-intent-25:platform:greenhouse",
      "b2b-intent-25:platform:lever",
      "b2b-intent-25:platform:workday"
     ]
    },
    {
     "key": "quadrant",
     "label": "By GTM intent quadrant",
     "slices": [
      "b2b-intent-25:quadrant:dual_blitzscaler",
      "b2b-intent-25:quadrant:stealth_hiring_zero_ads",
      "b2b-intent-25:quadrant:hiring_ads_unprobed",
      "b2b-intent-25:quadrant:paid_ads_no_ats",
      "b2b-intent-25:quadrant:quiet_verified"
     ]
    }
   ],
   "price_usd": 59,
   "title": "B2B-INTENT-25 \u2014 hiring x Google Ads GTM intent matrix",
   "unit": "companies"
  },
  {
   "code": "ATS-SNAPSHOT-25",
   "default_slice": "ats-snapshot-25:platform:ashby",
   "dimensions": [
    {
     "key": "platform",
     "label": "By ATS platform",
     "slices": [
      "ats-snapshot-25:platform:ashby",
      "ats-snapshot-25:platform:greenhouse",
      "ats-snapshot-25:platform:lever",
      "ats-snapshot-25:platform:workday"
     ]
    },
    {
     "key": "quadrant",
     "label": "By GTM intent quadrant",
     "slices": [
      "ats-snapshot-25:quadrant:dual_blitzscaler",
      "ats-snapshot-25:quadrant:stealth_hiring_zero_ads",
      "ats-snapshot-25:quadrant:hiring_ads_unprobed",
      "ats-snapshot-25:quadrant:paid_ads_no_ats",
      "ats-snapshot-25:quadrant:quiet_verified"
     ]
    }
   ],
   "price_usd": 39,
   "title": "ATS-SNAPSHOT-25 \u2014 verified ATS job-board snapshot",
   "unit": "companies"
  },
  {
   "code": "ADS-RADAR-25",
   "default_slice": "ads-radar-25:catalog:field14_domain_bound",
   "dimensions": [
    {
     "key": "catalog",
     "label": "Full catalog",
     "slices": [
      "ads-radar-25:catalog:field14_domain_bound"
     ]
    }
   ],
   "price_usd": 59,
   "title": "ADS-RADAR-25 \u2014 Field 14 domain-bound US Paid Search Ads creative radar",
   "unit": "creatives"
  },
  {
   "code": "B2B-INTENT-MATRIX",
   "default_slice": "b2b-intent-matrix:catalog:all_quadrants",
   "dimensions": [
    {
     "key": "catalog",
     "label": "Full catalog",
     "slices": [
      "b2b-intent-matrix:catalog:all_quadrants"
     ]
    }
   ],
   "price_usd": 149,
   "title": "B2B-INTENT-MATRIX \u2014 full 872-domain hiring x US Paid Search Ads GTM matrix",
   "unit": "companies"
  }
 ],
 "slices": [
  {
   "catalog_universe_rows": 454,
   "catalog_universe_unit": "Field-14 active ad domains",
   "columns": [
    "target_domain",
    "matched_domain_f14",
    "field14_domain_bound",
    "advertiser_region",
    "creative_format",
    "first_shown_iso",
    "last_shown_iso",
    "scraped_at"
   ],
   "dimension": "catalog",
   "hash": "#checkout=ads-radar-25:catalog:field14_domain_bound",
   "id": "ads-radar-25:catalog:field14_domain_bound",
   "issue_sku_option": "ADS-RADAR-25 ($59 flat \u2014 up to 25 Google Ads Transparency domains, 13-col CSV + JSONL)",
   "label": "Field 14 domain-bound US Paid Search Ads creatives",
   "matched_total": 20,
   "preview_rows_sha256": "c30b8f5e1da3ccc07f4c5183ea2304b5bc16a13343f34b43bbf881a64aba4abe",
   "preview_slice_rows": 12,
   "price_usd": 59,
   "public_sample_csv": "ads-radar-25-sample.csv",
   "public_sample_csv_rows": 20,
   "public_sample_csv_sha256": "4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa",
   "scope": "ADS-F14",
   "sku": "ADS-RADAR-25",
   "ticket_request_id": "INQ-SELF-ADS-RADAR-25-ADS-F14-4F9049BA",
   "value": "field14_domain_bound"
  },
  {
   "columns": [
    "company_domain",
    "ats_platform",
    "ats_binding_method",
    "gtm_quadrant",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "sampled_rows_count",
    "sample_role_title",
    "sample_location"
   ],
   "dimension": "platform",
   "hash": "#checkout=ats-snapshot-25:platform:ashby",
   "id": "ats-snapshot-25:platform:ashby",
   "issue_sku_option": "ATS-SNAPSHOT-25 ($39 flat \u2014 up to 25 company job boards, 15-col CSV + JSONL)",
   "label": "Ashby",
   "matched_total": 275,
   "preview_rows_sha256": "47cd7ce955b9421de8ac4bc7b8ea01b242337ce16169478fe54915c7f08abde2",
   "preview_slice_rows": 12,
   "price_usd": 39,
   "scope": "ATS-ASHBY",
   "sku": "ATS-SNAPSHOT-25",
   "ticket_request_id": "INQ-SELF-ATS-SNAPSHOT-25-ATS-ASHBY-490CB3C8",
   "value": "ashby"
  },
  {
   "columns": [
    "company_domain",
    "ats_platform",
    "ats_binding_method",
    "gtm_quadrant",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "sampled_rows_count",
    "sample_role_title",
    "sample_location"
   ],
   "dimension": "platform",
   "hash": "#checkout=ats-snapshot-25:platform:greenhouse",
   "id": "ats-snapshot-25:platform:greenhouse",
   "issue_sku_option": "ATS-SNAPSHOT-25 ($39 flat \u2014 up to 25 company job boards, 15-col CSV + JSONL)",
   "label": "Greenhouse",
   "matched_total": 107,
   "preview_rows_sha256": "5da7a79acc5aab8207e7c038dc4e3d14b6a0fcaff2445fff99b14dfc483ada1c",
   "preview_slice_rows": 12,
   "price_usd": 39,
   "scope": "ATS-GREENHOUSE",
   "sku": "ATS-SNAPSHOT-25",
   "ticket_request_id": "INQ-SELF-ATS-SNAPSHOT-25-ATS-GREENHOUSE-6AF51673",
   "value": "greenhouse"
  },
  {
   "columns": [
    "company_domain",
    "ats_platform",
    "ats_binding_method",
    "gtm_quadrant",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "sampled_rows_count",
    "sample_role_title",
    "sample_location"
   ],
   "dimension": "platform",
   "hash": "#checkout=ats-snapshot-25:platform:lever",
   "id": "ats-snapshot-25:platform:lever",
   "issue_sku_option": "ATS-SNAPSHOT-25 ($39 flat \u2014 up to 25 company job boards, 15-col CSV + JSONL)",
   "label": "Lever",
   "matched_total": 21,
   "preview_rows_sha256": "15e31318a306cafa8b4109a1dc3589fbb50a939e8119482617f36da42d33e0ee",
   "preview_slice_rows": 12,
   "price_usd": 39,
   "scope": "ATS-LEVER",
   "sku": "ATS-SNAPSHOT-25",
   "ticket_request_id": "INQ-SELF-ATS-SNAPSHOT-25-ATS-LEVER-FB449051",
   "value": "lever"
  },
  {
   "columns": [
    "company_domain",
    "ats_platform",
    "ats_binding_method",
    "gtm_quadrant",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "sampled_rows_count",
    "sample_role_title",
    "sample_location"
   ],
   "dimension": "platform",
   "hash": "#checkout=ats-snapshot-25:platform:workday",
   "id": "ats-snapshot-25:platform:workday",
   "issue_sku_option": "ATS-SNAPSHOT-25 ($39 flat \u2014 up to 25 company job boards, 15-col CSV + JSONL)",
   "label": "Workday",
   "matched_total": 9,
   "preview_rows_sha256": "254ae4abe7648fef0bd83af62251be23c08664777b1d8c79389ad3765927a1f6",
   "preview_slice_rows": 9,
   "price_usd": 39,
   "scope": "ATS-WORKDAY",
   "sku": "ATS-SNAPSHOT-25",
   "ticket_request_id": "INQ-SELF-ATS-SNAPSHOT-25-ATS-WORKDAY-B9BB60C3",
   "value": "workday"
  },
  {
   "columns": [
    "company_domain",
    "ats_platform",
    "ats_binding_method",
    "gtm_quadrant",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "sampled_rows_count",
    "sample_role_title",
    "sample_location"
   ],
   "dimension": "quadrant",
   "hash": "#checkout=ats-snapshot-25:quadrant:dual_blitzscaler",
   "id": "ats-snapshot-25:quadrant:dual_blitzscaler",
   "issue_sku_option": "ATS-SNAPSHOT-25 ($39 flat \u2014 up to 25 company job boards, 15-col CSV + JSONL)",
   "label": "Dual blitzscaler: hiring + active Google Ads",
   "matched_total": 208,
   "preview_rows_sha256": "20eb354d92ed548fa3d22a7132044102b9dbb00f3dfb04f173126e076e37d8d4",
   "preview_slice_rows": 12,
   "price_usd": 39,
   "scope": "GTM-DUAL",
   "sku": "ATS-SNAPSHOT-25",
   "ticket_request_id": "INQ-SELF-ATS-SNAPSHOT-25-GTM-DUAL-CDCA5174",
   "value": "dual_blitzscaler"
  },
  {
   "columns": [
    "company_domain",
    "ats_platform",
    "ats_binding_method",
    "gtm_quadrant",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "sampled_rows_count",
    "sample_role_title",
    "sample_location"
   ],
   "dimension": "quadrant",
   "hash": "#checkout=ats-snapshot-25:quadrant:hiring_ads_unprobed",
   "id": "ats-snapshot-25:quadrant:hiring_ads_unprobed",
   "issue_sku_option": "ATS-SNAPSHOT-25 ($39 flat \u2014 up to 25 company job boards, 15-col CSV + JSONL)",
   "label": "Hiring, Google Ads not yet probed",
   "matched_total": 104,
   "preview_rows_sha256": "dcfe22e9353c379e698f4f92507b0036882682e5088fddabd6ce42525e24d76f",
   "preview_slice_rows": 12,
   "price_usd": 39,
   "scope": "GTM-UNPROBED",
   "sku": "ATS-SNAPSHOT-25",
   "ticket_request_id": "INQ-SELF-ATS-SNAPSHOT-25-GTM-UNPROBED-461D6C31",
   "value": "hiring_ads_unprobed"
  },
  {
   "columns": [
    "company_domain",
    "ats_platform",
    "ats_binding_method",
    "gtm_quadrant",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "sampled_rows_count",
    "sample_role_title",
    "sample_location"
   ],
   "dimension": "quadrant",
   "hash": "#checkout=ats-snapshot-25:quadrant:paid_ads_no_ats",
   "id": "ats-snapshot-25:quadrant:paid_ads_no_ats",
   "issue_sku_option": "ATS-SNAPSHOT-25 ($39 flat \u2014 up to 25 company job boards, 15-col CSV + JSONL)",
   "label": "Paid ads, no open ATS roles",
   "matched_total": 0,
   "preview_rows_sha256": "8d9720443dcecbdf37a1ebfa3f1bef2da5bd936615cf99b38e61bec4de22412b",
   "preview_slice_rows": 0,
   "price_usd": 39,
   "scope": "GTM-ADSONLY",
   "sku": "ATS-SNAPSHOT-25",
   "ticket_request_id": "INQ-SELF-ATS-SNAPSHOT-25-GTM-ADSONLY-0D983934",
   "value": "paid_ads_no_ats"
  },
  {
   "columns": [
    "company_domain",
    "ats_platform",
    "ats_binding_method",
    "gtm_quadrant",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "sampled_rows_count",
    "sample_role_title",
    "sample_location"
   ],
   "dimension": "quadrant",
   "hash": "#checkout=ats-snapshot-25:quadrant:quiet_verified",
   "id": "ats-snapshot-25:quadrant:quiet_verified",
   "issue_sku_option": "ATS-SNAPSHOT-25 ($39 flat \u2014 up to 25 company job boards, 15-col CSV + JSONL)",
   "label": "Quiet: no open roles, verified zero ads",
   "matched_total": 0,
   "preview_rows_sha256": "8d9720443dcecbdf37a1ebfa3f1bef2da5bd936615cf99b38e61bec4de22412b",
   "preview_slice_rows": 0,
   "price_usd": 39,
   "scope": "GTM-QUIET",
   "sku": "ATS-SNAPSHOT-25",
   "ticket_request_id": "INQ-SELF-ATS-SNAPSHOT-25-GTM-QUIET-A05B4150",
   "value": "quiet_verified"
  },
  {
   "columns": [
    "company_domain",
    "ats_platform",
    "ats_binding_method",
    "gtm_quadrant",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "sampled_rows_count",
    "sample_role_title",
    "sample_location"
   ],
   "dimension": "quadrant",
   "hash": "#checkout=ats-snapshot-25:quadrant:stealth_hiring_zero_ads",
   "id": "ats-snapshot-25:quadrant:stealth_hiring_zero_ads",
   "issue_sku_option": "ATS-SNAPSHOT-25 ($39 flat \u2014 up to 25 company job boards, 15-col CSV + JSONL)",
   "label": "Stealth hiring: open roles, verified zero ads",
   "matched_total": 100,
   "preview_rows_sha256": "d05eb3603623d9d4f53e10040c1075b362ec0531f7c5017f58721f62b022093e",
   "preview_slice_rows": 12,
   "price_usd": 39,
   "scope": "GTM-STEALTH",
   "sku": "ATS-SNAPSHOT-25",
   "ticket_request_id": "INQ-SELF-ATS-SNAPSHOT-25-GTM-STEALTH-1CDCB95A",
   "value": "stealth_hiring_zero_ads"
  },
  {
   "columns": [
    "company_domain",
    "gtm_quadrant",
    "ats_platform",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "ads_probed",
    "ads_domain_bound_creatives",
    "combined_intent_score",
    "roles_per_ad_creative"
   ],
   "dimension": "platform",
   "hash": "#checkout=b2b-intent-25:platform:ashby",
   "id": "b2b-intent-25:platform:ashby",
   "issue_sku_option": "B2B-INTENT-25 ($59 flat \u2014 up to 25 dual ATS + US Paid Search Ads domains, 22-col CSV + JSONL)",
   "label": "Ashby",
   "matched_total": 275,
   "preview_rows_sha256": "4f4b6442a965ad5c137f7080b42119a700c6e050863ab6c129fa4b93f5ee5f6d",
   "preview_slice_rows": 12,
   "price_usd": 59,
   "scope": "ATS-ASHBY",
   "sku": "B2B-INTENT-25",
   "ticket_request_id": "INQ-SELF-B2B-INTENT-25-ATS-ASHBY-77123A02",
   "value": "ashby"
  },
  {
   "columns": [
    "company_domain",
    "gtm_quadrant",
    "ats_platform",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "ads_probed",
    "ads_domain_bound_creatives",
    "combined_intent_score",
    "roles_per_ad_creative"
   ],
   "dimension": "platform",
   "hash": "#checkout=b2b-intent-25:platform:greenhouse",
   "id": "b2b-intent-25:platform:greenhouse",
   "issue_sku_option": "B2B-INTENT-25 ($59 flat \u2014 up to 25 dual ATS + US Paid Search Ads domains, 22-col CSV + JSONL)",
   "label": "Greenhouse",
   "matched_total": 107,
   "preview_rows_sha256": "586daac3200ab376de799ad32dbbbf171ffa5d14b310fbc7fc07e5029e0f9ed8",
   "preview_slice_rows": 12,
   "price_usd": 59,
   "scope": "ATS-GREENHOUSE",
   "sku": "B2B-INTENT-25",
   "ticket_request_id": "INQ-SELF-B2B-INTENT-25-ATS-GREENHOUSE-B1CF688B",
   "value": "greenhouse"
  },
  {
   "columns": [
    "company_domain",
    "gtm_quadrant",
    "ats_platform",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "ads_probed",
    "ads_domain_bound_creatives",
    "combined_intent_score",
    "roles_per_ad_creative"
   ],
   "dimension": "platform",
   "hash": "#checkout=b2b-intent-25:platform:lever",
   "id": "b2b-intent-25:platform:lever",
   "issue_sku_option": "B2B-INTENT-25 ($59 flat \u2014 up to 25 dual ATS + US Paid Search Ads domains, 22-col CSV + JSONL)",
   "label": "Lever",
   "matched_total": 21,
   "preview_rows_sha256": "edfff4418c7c40977a2639d970dd6a08996dc6c9becfd8c1f6cd66ac5c798b23",
   "preview_slice_rows": 12,
   "price_usd": 59,
   "scope": "ATS-LEVER",
   "sku": "B2B-INTENT-25",
   "ticket_request_id": "INQ-SELF-B2B-INTENT-25-ATS-LEVER-67D76A9F",
   "value": "lever"
  },
  {
   "columns": [
    "company_domain",
    "gtm_quadrant",
    "ats_platform",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "ads_probed",
    "ads_domain_bound_creatives",
    "combined_intent_score",
    "roles_per_ad_creative"
   ],
   "dimension": "platform",
   "hash": "#checkout=b2b-intent-25:platform:workday",
   "id": "b2b-intent-25:platform:workday",
   "issue_sku_option": "B2B-INTENT-25 ($59 flat \u2014 up to 25 dual ATS + US Paid Search Ads domains, 22-col CSV + JSONL)",
   "label": "Workday",
   "matched_total": 9,
   "preview_rows_sha256": "ffaa73430104b967f9c0254c33f9645d43a9c1aff845435271447b1ff489b3fe",
   "preview_slice_rows": 9,
   "price_usd": 59,
   "scope": "ATS-WORKDAY",
   "sku": "B2B-INTENT-25",
   "ticket_request_id": "INQ-SELF-B2B-INTENT-25-ATS-WORKDAY-654A9F33",
   "value": "workday"
  },
  {
   "columns": [
    "company_domain",
    "gtm_quadrant",
    "ats_platform",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "ads_probed",
    "ads_domain_bound_creatives",
    "combined_intent_score",
    "roles_per_ad_creative"
   ],
   "dimension": "quadrant",
   "hash": "#checkout=b2b-intent-25:quadrant:dual_blitzscaler",
   "id": "b2b-intent-25:quadrant:dual_blitzscaler",
   "issue_sku_option": "B2B-INTENT-25 ($59 flat \u2014 up to 25 dual ATS + US Paid Search Ads domains, 22-col CSV + JSONL)",
   "label": "Dual blitzscaler: hiring + active Google Ads",
   "matched_total": 208,
   "preview_rows_sha256": "f6493aa5410762c42f27b36a7b650d3e09453f6f24c0cdae8dc263fc2afa3f56",
   "preview_slice_rows": 12,
   "price_usd": 59,
   "scope": "GTM-DUAL",
   "sku": "B2B-INTENT-25",
   "ticket_request_id": "INQ-SELF-B2B-INTENT-25-GTM-DUAL-F17715D6",
   "value": "dual_blitzscaler"
  },
  {
   "columns": [
    "company_domain",
    "gtm_quadrant",
    "ats_platform",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "ads_probed",
    "ads_domain_bound_creatives",
    "combined_intent_score",
    "roles_per_ad_creative"
   ],
   "dimension": "quadrant",
   "hash": "#checkout=b2b-intent-25:quadrant:hiring_ads_unprobed",
   "id": "b2b-intent-25:quadrant:hiring_ads_unprobed",
   "issue_sku_option": "B2B-INTENT-25 ($59 flat \u2014 up to 25 dual ATS + US Paid Search Ads domains, 22-col CSV + JSONL)",
   "label": "Hiring, Google Ads not yet probed",
   "matched_total": 104,
   "preview_rows_sha256": "2087b33f3d6334831ea59d294c048424b6ee39d83f354a24f3338579bbdc2fed",
   "preview_slice_rows": 12,
   "price_usd": 59,
   "scope": "GTM-UNPROBED",
   "sku": "B2B-INTENT-25",
   "ticket_request_id": "INQ-SELF-B2B-INTENT-25-GTM-UNPROBED-72F51B37",
   "value": "hiring_ads_unprobed"
  },
  {
   "columns": [
    "company_domain",
    "gtm_quadrant",
    "ats_platform",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "ads_probed",
    "ads_domain_bound_creatives",
    "combined_intent_score",
    "roles_per_ad_creative"
   ],
   "dimension": "quadrant",
   "hash": "#checkout=b2b-intent-25:quadrant:paid_ads_no_ats",
   "id": "b2b-intent-25:quadrant:paid_ads_no_ats",
   "issue_sku_option": "B2B-INTENT-25 ($59 flat \u2014 up to 25 dual ATS + US Paid Search Ads domains, 22-col CSV + JSONL)",
   "label": "Paid ads, no open ATS roles",
   "matched_total": 245,
   "preview_rows_sha256": "95e9e828c8964cc1272b36f9f5361e69d763fcb35234d9e940d1f16b67f8dc9f",
   "preview_slice_rows": 12,
   "price_usd": 59,
   "scope": "GTM-ADSONLY",
   "sku": "B2B-INTENT-25",
   "ticket_request_id": "INQ-SELF-B2B-INTENT-25-GTM-ADSONLY-F46BDB99",
   "value": "paid_ads_no_ats"
  },
  {
   "columns": [
    "company_domain",
    "gtm_quadrant",
    "ats_platform",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "ads_probed",
    "ads_domain_bound_creatives",
    "combined_intent_score",
    "roles_per_ad_creative"
   ],
   "dimension": "quadrant",
   "hash": "#checkout=b2b-intent-25:quadrant:quiet_verified",
   "id": "b2b-intent-25:quadrant:quiet_verified",
   "issue_sku_option": "B2B-INTENT-25 ($59 flat \u2014 up to 25 dual ATS + US Paid Search Ads domains, 22-col CSV + JSONL)",
   "label": "Quiet: no open roles, verified zero ads",
   "matched_total": 214,
   "preview_rows_sha256": "d5dbe1b7bb659f8ffba38e54363fd0ee2a905c7519b0c116f6e2fe88e28e3c4a",
   "preview_slice_rows": 12,
   "price_usd": 59,
   "scope": "GTM-QUIET",
   "sku": "B2B-INTENT-25",
   "ticket_request_id": "INQ-SELF-B2B-INTENT-25-GTM-QUIET-392442FB",
   "value": "quiet_verified"
  },
  {
   "columns": [
    "company_domain",
    "gtm_quadrant",
    "ats_platform",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "engineering_roles_sampled",
    "gtm_roles_sampled",
    "ads_probed",
    "ads_domain_bound_creatives",
    "combined_intent_score",
    "roles_per_ad_creative"
   ],
   "dimension": "quadrant",
   "hash": "#checkout=b2b-intent-25:quadrant:stealth_hiring_zero_ads",
   "id": "b2b-intent-25:quadrant:stealth_hiring_zero_ads",
   "issue_sku_option": "B2B-INTENT-25 ($59 flat \u2014 up to 25 dual ATS + US Paid Search Ads domains, 22-col CSV + JSONL)",
   "label": "Stealth hiring: open roles, verified zero ads",
   "matched_total": 100,
   "preview_rows_sha256": "8082cc27fe59a6fc7b43f05e8362feded92b65b50b6f0e7e53576640bab82424",
   "preview_slice_rows": 12,
   "price_usd": 59,
   "scope": "GTM-STEALTH",
   "sku": "B2B-INTENT-25",
   "ticket_request_id": "INQ-SELF-B2B-INTENT-25-GTM-STEALTH-E8D1120F",
   "value": "stealth_hiring_zero_ads"
  },
  {
   "catalog_universe_rows": 872,
   "catalog_universe_unit": "verified B2B domains",
   "columns": [
    "company_domain",
    "gtm_quadrant",
    "ats_platform",
    "ats_binding_method",
    "open_roles_count",
    "remote_roles_count",
    "remote_ratio",
    "ads_probed",
    "ads_active",
    "ads_domain_bound_creatives",
    "combined_intent_score",
    "roles_per_ad_creative"
   ],
   "dimension": "catalog",
   "hash": "#checkout=b2b-intent-matrix:catalog:all_quadrants",
   "id": "b2b-intent-matrix:catalog:all_quadrants",
   "issue_sku_option": "B2B-INTENT-MATRIX ($149 flat \u2014 full 872-domain verified ATS + US Paid Search Ads matrix, CSV + JSONL)",
   "label": "All 5 GTM quadrants (preview: top 12 dual-covered ATS + Ads domains)",
   "matched_total": 872,
   "preview_rows_sha256": "9f2b0e72bcab40e2cc7a993e25c2d64f2a4070351c16d34beeb768dda2fb65f0",
   "preview_slice_rows": 12,
   "price_usd": 149,
   "public_sample_csv": "b2b-verified-coverage.csv",
   "public_sample_csv_rows": 872,
   "public_sample_csv_sha256": "df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7",
   "scope": "GTM-ALL",
   "sku": "B2B-INTENT-MATRIX",
   "ticket_request_id": "INQ-SELF-B2B-INTENT-MATRIX-GTM-ALL-DF27E7D2",
   "value": "all_quadrants"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "cohort",
   "hash": "#checkout=poly-audit-50:cohort:latency_100ms_fragile",
   "id": "poly-audit-50:cohort:latency_100ms_fragile",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Latency: edge gone by 500ms",
   "matched_total": 19,
   "preview_rows_sha256": "6f9abe67623858d9a1ec50562d74ee2aadabc6b730b16f4c6a0904e11b484bc4",
   "preview_slice_rows": 12,
   "price_usd": 49,
   "scope": "COH-100MS",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-COH-100MS-FBAD4019",
   "value": "latency_100ms_fragile"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "cohort",
   "hash": "#checkout=poly-audit-50:cohort:latency_2s_resilient",
   "id": "poly-audit-50:cohort:latency_2s_resilient",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Latency: edge survives 2s copy delay",
   "matched_total": 128,
   "preview_rows_sha256": "d0704fd6f4a31664cd113a391f5f3f989e76a564129ff4667ed79a55203270c0",
   "preview_slice_rows": 12,
   "price_usd": 49,
   "scope": "COH-2S",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-COH-2S-A501746C",
   "value": "latency_2s_resilient"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "cohort",
   "hash": "#checkout=poly-audit-50:cohort:latency_500ms_only",
   "id": "poly-audit-50:cohort:latency_500ms_only",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Latency: survives 500ms, decays by 2s",
   "matched_total": 0,
   "preview_rows_sha256": "abbe9680aacd18881c0907a7a8865e9b73144e13e896f5e30abee958b2c13043",
   "preview_slice_rows": 0,
   "price_usd": 49,
   "scope": "COH-500MS",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-COH-500MS-765DA19A",
   "value": "latency_500ms_only"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "cohort",
   "hash": "#checkout=poly-audit-50:cohort:trap_fee_illusion",
   "id": "poly-audit-50:cohort:trap_fee_illusion",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Trap: fee illusion (profit only pre-fee)",
   "matched_total": 149,
   "preview_rows_sha256": "6366f0f37a070012a28bb84f35fcbcef8c5435adf5cf17d67b8f1892bcb47a4c",
   "preview_slice_rows": 12,
   "price_usd": 49,
   "scope": "COH-FEE",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-COH-FEE-2C7C0E2B",
   "value": "trap_fee_illusion"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "cohort",
   "hash": "#checkout=poly-audit-50:cohort:trap_mm_arb_wash",
   "id": "poly-audit-50:cohort:trap_mm_arb_wash",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Trap: two-sided MM / arb / wash volume",
   "matched_total": 555,
   "preview_rows_sha256": "925f66e3a321da29cb060122633ec20121def5b103d272ac9a50a6308175d34f",
   "preview_slice_rows": 12,
   "price_usd": 49,
   "scope": "COH-MMWASH",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-COH-MMWASH-5D8F6A3D",
   "value": "trap_mm_arb_wash"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "cohort",
   "hash": "#checkout=poly-audit-50:cohort:trap_rebate_farmer",
   "id": "poly-audit-50:cohort:trap_rebate_farmer",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Trap: maker-rebate farmer",
   "matched_total": 126,
   "preview_rows_sha256": "213d70bdb726215a310e959075247716cac2d62b8ca969e69ea911fc3c50d7e0",
   "preview_slice_rows": 12,
   "price_usd": 49,
   "scope": "COH-REBATE",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-COH-REBATE-866783CC",
   "value": "trap_rebate_farmer"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "sector",
   "hash": "#checkout=poly-audit-50:sector:crypto",
   "id": "poly-audit-50:sector:crypto",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Crypto",
   "matched_total": 306,
   "preview_rows_sha256": "b8ca79194c4be293cf973d0827f0e0ebd83e49e03fbe7511ac1784dc40ea011c",
   "preview_slice_rows": 12,
   "price_usd": 49,
   "scope": "SEC-CRYPTO",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-SEC-CRYPTO-4B0A7552",
   "value": "crypto"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "sector",
   "hash": "#checkout=poly-audit-50:sector:culture",
   "id": "poly-audit-50:sector:culture",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Culture",
   "matched_total": 5,
   "preview_rows_sha256": "71701f96618b6e51d378dd3123f605f9aa052171f0be9da98c17deeaf0869ca3",
   "preview_slice_rows": 5,
   "price_usd": 49,
   "scope": "SEC-CULTURE",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-SEC-CULTURE-BDBD1C4F",
   "value": "culture"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "sector",
   "hash": "#checkout=poly-audit-50:sector:macro",
   "id": "poly-audit-50:sector:macro",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Macro / Fed",
   "matched_total": 11,
   "preview_rows_sha256": "7ea9cfafbe59d48fe896c2d3746bd6c2f3b84984ac7d1d67f92f0795db1d66e2",
   "preview_slice_rows": 11,
   "price_usd": 49,
   "scope": "SEC-MACRO",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-SEC-MACRO-572833C3",
   "value": "macro"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "sector",
   "hash": "#checkout=poly-audit-50:sector:multi_sector",
   "id": "poly-audit-50:sector:multi_sector",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Multi-Sector",
   "matched_total": 14,
   "preview_rows_sha256": "290132f100c3d339ab8d3dd35d8d79d60dd59c1e5b045670fa54e0fd74178dc7",
   "preview_slice_rows": 12,
   "price_usd": 49,
   "scope": "SEC-MULTI",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-SEC-MULTI-BA51F0AC",
   "value": "multi_sector"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "sector",
   "hash": "#checkout=poly-audit-50:sector:politics",
   "id": "poly-audit-50:sector:politics",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Politics",
   "matched_total": 84,
   "preview_rows_sha256": "7ea2f659c11be605ae047351aff67d46b86ddb6413e6f27ceb5afc730f10dc89",
   "preview_slice_rows": 12,
   "price_usd": 49,
   "scope": "SEC-POLITICS",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-SEC-POLITICS-9FA04626",
   "value": "politics"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "sector",
   "hash": "#checkout=poly-audit-50:sector:sports",
   "id": "poly-audit-50:sector:sports",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Sports",
   "matched_total": 359,
   "preview_rows_sha256": "f8c27d20d69637596784d128ce3720e3e1c7581547850d8e1613f3dd008a29a6",
   "preview_slice_rows": 12,
   "price_usd": 49,
   "scope": "SEC-SPORTS",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-SEC-SPORTS-26651E65",
   "value": "sports"
  },
  {
   "columns": [
    "anon_id",
    "rank_tier",
    "sector",
    "deep_tier",
    "post_fee_net_pnl_usd",
    "post_fee_roi_pct",
    "net_win_rate_pct",
    "copy_pnl_500ms_usd",
    "copy_pnl_2000ms_usd",
    "fee_illusion_flag",
    "maker_rebate_dependent_flag",
    "wash_anomaly_flag"
   ],
   "dimension": "sector",
   "hash": "#checkout=poly-audit-50:sector:tech_ai",
   "id": "poly-audit-50:sector:tech_ai",
   "issue_sku_option": "POLY-AUDIT-50 ($49 flat \u2014 up to 50 Polymarket wallets, 32-col CSV + JSONL)",
   "label": "Tech & AI",
   "matched_total": 15,
   "preview_rows_sha256": "125a1c799ccd87d5c504e57d300f39761879ac436376f04d37673c938538fb79",
   "preview_slice_rows": 12,
   "price_usd": 49,
   "scope": "SEC-TECHAI",
   "sku": "POLY-AUDIT-50",
   "ticket_request_id": "INQ-SELF-POLY-AUDIT-50-SEC-TECHAI-30D5439D",
   "value": "tech_ai"
  }
 ],
 "snapshot_utc": "2026-12-26T12:34:22Z",
 "source_sample_slices_sha256": "4404f0ff1ab013f0bf088dd450583aaa965a1cb2c58ab9b30f9a47a9126f2969",
 "totals": {
  "live_harvest_slices": 3,
  "preview_rows_total": 346,
  "skus": 5,
  "slices": 33
 }
}"""


class CliError(Exception):
    def __init__(self, code, detail, exit_code=1):
        Exception.__init__(self, "%s: %s" % (code, detail))
        self.code, self.detail, self.exit_code = code, detail, exit_code


def _reject_constant(name):
    raise ValueError("non-finite JSON number %s" % name)


def _unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key %r" % key)
        out[key] = value
    return out


def strict_json_loads(text):
    return json.loads(text, parse_constant=_reject_constant, object_pairs_hook=_unique_object)


EMBEDDED = strict_json_loads(EMBEDDED_JSON)
SNAPSHOT_UTC = EMBEDDED["snapshot_utc"]
CONTACT_EMAIL = EMBEDDED["contact"]["email"]
ISSUE_BASE = EMBEDDED["contact"]["issue_base"]
ISSUE_TEMPLATE = EMBEDDED["contact"]["issue_template"]
SKUS = EMBEDDED["skus"]
SKU_BY_CODE = dict((s["code"], s) for s in SKUS)
SLICES = dict((s["id"], s) for s in EMBEDDED["slices"])
RAILS = EMBEDDED["rails"]
RAIL_BY_KEY = dict((r["key"], r) for r in RAILS)
SAMPLE_CSVS = EMBEDDED["sample_csvs"]


# ---------------------------------------------------------------- primitives

def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def canonical_dumps(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def rows_digest(columns, rows):
    """V13-01: SHA-256 of the canonical {"columns","rows"} JSON of the preview rows."""
    blob = json.dumps({"columns": list(columns), "rows": [list(r) for r in rows]}, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(blob.encode("ascii")).hexdigest()


def format_micro(amount_micro):
    if isinstance(amount_micro, bool) or not isinstance(amount_micro, int) or amount_micro < 0:
        raise ValueError("amount must be a non-negative integer of micro-units")
    return "%d.%06d" % (amount_micro // MICRO, amount_micro % MICRO)


def b58decode(text):
    n = 0
    for ch in text:
        n = n * 58 + _B58_ALPHABET.index(ch)
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\x00" * (len(text) - len(text.lstrip("1"))) + body


def is_token_contract(family, value):
    if not isinstance(value, str):
        return False
    try:
        if family == "evm":
            return bool(_EVM_ADDR_RE.fullmatch(value)) and int(value[2:], 16) != 0
        if family == "solana":
            return len(b58decode(value)) == 32
        if family == "tron":
            raw = b58decode(value).rjust(25, b"\x00")
            return (bool(_TRON_ADDR_RE.fullmatch(value)) and len(raw) == 25 and raw[0] == 0x41 and
                    hashlib.sha256(hashlib.sha256(raw[:21]).digest()).digest()[:4] == raw[21:])
    except ValueError:
        return False
    return False


def is_live_harvest(s):
    return s["preview_slice_rows"] == 0


def price_range():
    prices = sorted(s["price_usd"] for s in SKUS)
    return prices[0], prices[-1]


# ---------------------------------------------------------------- resolution

def resolve_slice(value):
    sid = str(value or "").strip().lower()
    if sid.startswith("#checkout="):
        sid = sid[len("#checkout="):]
    s = SLICES.get(sid)
    if s is None:
        raise CliError("UNKNOWN_SLICE", "%r is not one of the %d slices; run `list-slices`" % (value, len(SLICES)))
    return s


def resolve_rail(value):
    key = str(value or "").strip().lower()
    rail = RAIL_BY_KEY.get(key)
    if rail is None:
        raise CliError("UNKNOWN_RAIL", "rail must be one of %s" % ", ".join(r["key"] for r in RAILS))
    return rail


def resolve_sku(value):
    code = str(value or "").strip().upper()
    if code not in SKU_BY_CODE:
        raise CliError("UNKNOWN_SKU", "sku must be one of %s" % ", ".join(SKU_BY_CODE))
    return code


# ---------------------------------------------------------------- quotes

def _salt_micro(s, rail, nonce):
    seed = "%s|%s|%s|%s/%s" % (s["ticket_request_id"], s["sku"], s["id"], rail["network"], rail["asset"])
    if nonce:
        seed += "|%d" % nonce
    return 1 + int(sha256_hex(seed.encode("utf-8"))[:8], 16) % SALT_MODULUS


_AMOUNT_TABLE = {}


def amount_table():
    """Deterministic penny-salted amounts: every (slice, rail) pair owns a distinct amount within its price tier."""
    if not _AMOUNT_TABLE:
        used = {}
        for sid in sorted(SLICES):
            s = SLICES[sid]
            base = s["price_usd"] * MICRO
            taken = used.setdefault(base, set())
            for rail in RAILS:
                for nonce in range(MAX_SALT_NONCE + 1):
                    salt = _salt_micro(s, rail, nonce)
                    if salt not in taken:
                        break
                else:
                    raise RuntimeError("salt space exhausted for %s / %s" % (sid, rail["key"]))
                taken.add(salt)
                _AMOUNT_TABLE[(sid, rail["key"])] = (base, salt, nonce)
    return _AMOUNT_TABLE


def _chain_text(rail):
    if rail["chain_id"] is not None:
        return "EVM chain_id %d" % rail["chain_id"]
    return {"solana": "Solana mainnet, SPL token", "tron": "Tron mainnet"}[rail["family"]]


def stock_line(s):
    if is_live_harvest(s):
        return ("Stock: %s \u2014 0 precomputed rows in the %s snapshot. Nothing is pre-built for this scope today; "
                "the desk runs a fresh live harvest after confirming this ticket and states the deliverable row "
                "count (it can be 0) in the quote reply before any payment." % (LIVE_HARVEST, SNAPSHOT_UTC))
    extra = ""
    if "catalog_universe_rows" in s:
        extra = "; catalog universe %d %s" % (s["catalog_universe_rows"], s["catalog_universe_unit"])
    return ("Stock: live stock \u2014 %d preview rows published; %d matched rows in the %s snapshot%s."
            % (s["preview_slice_rows"], s["matched_total"], SNAPSHOT_UTC, extra))


def payment_instruction(s, rail, amount, channel):
    text = ("Payment instruction: only after the desk confirms ticket %s, send exactly %s %s on %s (%s) as one "
            "single transfer of the official %s token (contract %s) to the one-time receive address issued with "
            "that confirmed quote. Do not round, split or add network fees to this amount; it identifies this "
            "ticket and rail." % (s["ticket_request_id"], amount, rail["asset"], rail["chain_label"],
                                  _chain_text(rail), rail["asset"], rail["contract_address_masked"]))
    if channel == "email":
        return text + " The receive address arrives only inside the desk's confirmed quote reply."
    return text + " This thread never shows a receive address; ignore any address posted by other accounts."


def _enc(value):
    return urllib.parse.quote(value, safe="")


def build_quote(slice_id, rail_key, channel, match=None):
    s, rail = resolve_slice(slice_id), resolve_rail(rail_key)
    if channel not in CHANNELS:
        raise CliError("UNKNOWN_CHANNEL", "channel must be one of %s" % ", ".join(CHANNELS))
    base, salt, nonce = amount_table()[(s["id"], rail["key"])]
    due = base + salt
    amount = format_micro(due)
    ref_fields = {"ticket": s["ticket_request_id"], "slice": s["id"], "rail": rail["key"],
                  "amount_due_micro": due, "snapshot_utc": SNAPSHOT_UTC}
    quote_ref = "Q-" + sha256_hex(canonical_dumps(ref_fields).encode("utf-8"))[:12].upper()
    instruction = payment_instruction(s, rail, amount, channel)
    lines = [
        "Self-serve scope ticket: " + s["ticket_request_id"],
        "Quote reference: " + quote_ref,
        "SKU: %s ($%d flat)" % (s["sku"], s["price_usd"]),
        "Scope: %s (%s)" % (s["label"], s["id"]),
        "Catalog snapshot (UTC): " + SNAPSHOT_UTC,
        stock_line(s),
        "Provenance: preview_rows_sha256=%s (canonical columns+rows JSON of the preview rows)"
        % s["preview_rows_sha256"],
        "Settlement network: " + rail["label"],
        instruction,
        "Checkout: " + CHECKOUT_URL + s["hash"],
    ] + (target_block(match, channel) + ["Fulfillment: in_stock (no_pay=false); every submitted target matched the "
                                         "verified sample."] if match else []) + [
        "Request: please confirm the quote for this ticket.",
    ]
    short = " \u00b7 ".join([s["ticket_request_id"], s["sku"], s["scope"], s["label"]])
    if channel == "issue":
        body = "\n".join(lines + [ISSUE_REPLY, ISSUE_SAFETY])
        params = [("template", ISSUE_TEMPLATE), ("title", ISSUE_TITLE_PREFIX + short),
                  ("sku", s["issue_sku_option"]), ("targets", body), ("network", rail["issue_option"])]
        url = ISSUE_BASE + "?" + "&".join("%s=%s" % (k, _enc(v)) for k, v in params)
        url_kind = "github_issue"
    else:
        body = "\n".join(lines + [EMAIL_REPLY])
        subject = "%s | Private quote | %s | %s | %s" % (s["ticket_request_id"], s["sku"], s["scope"], rail["key"])
        url = "mailto:%s?subject=%s&body=%s" % (CONTACT_EMAIL, _enc(subject), _enc(body))
        url_kind = "mailto"
    return {
        "schema": QUOTE_SCHEMA, "tool_version": TOOL_VERSION, "snapshot_utc": SNAPSHOT_UTC,
        "quote_ref": quote_ref, "slice": s["id"], "sku": s["sku"], "label": s["label"],
        "ticket_request_id": s["ticket_request_id"], "price_usd": s["price_usd"],
        "stock_status": "live_harvest" if is_live_harvest(s) else "live_stock",
        "preview_slice_rows": s["preview_slice_rows"], "matched_total": s["matched_total"],
        "preview_rows_sha256": s["preview_rows_sha256"],
        "rail": {"key": rail["key"], "network": rail["network"], "asset": rail["asset"],
                 "chain_label": rail["chain_label"], "chain_id": rail["chain_id"], "decimals": rail["decimals"],
                 "contract_address": rail["contract_address"]},
        "base_amount_micro": base, "salt_micro": salt, "salt_nonce": nonce, "amount_due_micro": due,
        "amount_due": amount, "payment_instruction": instruction, "stock_line": stock_line(s),
        "channel": channel, "url_kind": url_kind, "url": url, "body": body,
        "fulfillment": fulfillment(match), "no_pay": False, "live_links": live_links(),
    }


def fulfillment(match, slice_obj=None):
    m = match or {"matched": [], "unmatched": [], "wallets": 0, "wallets_unmatched": 0}
    unmatched = len(m["unmatched"]) + m["wallets_unmatched"]
    custom = bool(unmatched) or (slice_obj is not None and is_live_harvest(slice_obj))
    return {"fulfillment_mode": "custom_harvest" if custom else "in_stock", "no_pay": custom,
            "matched_count": len(m["matched"]), "unmatched_count": unmatched,
            "unmatched_targets": list(m["unmatched"][:TARGET_CAP]), "matched_wallets": m["wallets"] - m["wallets_unmatched"],
            "unmatched_wallets": m["wallets_unmatched"]}


def target_block(match, channel):
    """Public Issue: counts only (V10-03). Private mailto: one Target line per matched domain (V32-03), zero wallets."""
    m = match
    lines = ["Targets: %d submitted (%d domains, %d wallets); %d matched, %d custom harvest." % (
        len(m["matched"]) + len(m["unmatched"]) + m["wallets"], len(m["matched"]) + len(m["unmatched"]), m["wallets"],
        len(m["matched"]) + m["wallets"] - m["wallets_unmatched"], len(m["unmatched"]) + m["wallets_unmatched"])]
    if channel == "issue":
        return lines + ["Target names are withheld from this public thread; wallet addresses are never included."]
    sample = m["matched"][:TARGET_CAP]
    lines.append("Matched domains: %d (%d listed below)" % (len(m["matched"]), len(sample)))
    lines += [TARGET_LINE_PREFIX + d for d in sample]
    lines += [CUSTOM_LINE_PREFIX + d for d in m["unmatched"][:TARGET_CAP]]
    more = max(len(m["matched"]) - TARGET_CAP, 0) + max(len(m["unmatched"]) - TARGET_CAP, 0)
    if more:
        lines.append("Targets not listed: %d more (I will attach the full list)." % more)
    if m["wallets"]:
        lines.append("Wallets: %d submitted (%d matched by sample fingerprint, %d custom harvest); addresses withheld, "
                     "shared privately on request." % (m["wallets"], m["wallets"] - m["wallets_unmatched"],
                                                       m["wallets_unmatched"]))
    return lines


def custom_stock_line(unmatched, total):
    why = ("%d of %d target(s) are outside the verified sample" % (unmatched, total) if unmatched else
           "0 precomputed rows in the %s snapshot" % SNAPSHOT_UTC)
    return ("Stock: %s \u2014 %s, so this whole ask is quoted as a %s. "
            "Nothing is due now; the desk confirms the scope and states the deliverable row count (it can be 0) "
            "before any quote." % (LIVE_HARVEST, why, LIVE_HARVEST))


def build_scope_request(slice_id, channel, match):
    """V32-04 / V33-01 / V27-01: quote-first custom harvest scope request - no rail, amount, price or payment instruction."""
    s = resolve_slice(slice_id)
    if channel not in CHANNELS:
        raise CliError("UNKNOWN_CHANNEL", "channel must be one of %s" % ", ".join(CHANNELS))
    fill = fulfillment(match, s)
    total = len(match["matched"]) + len(match["unmatched"]) + match["wallets"]
    ref_fields = {"ticket": s["ticket_request_id"], "slice": s["id"], "snapshot_utc": SNAPSHOT_UTC,
                  "fulfillment_mode": fill["fulfillment_mode"], "unmatched_count": fill["unmatched_count"]}
    scope_ref = "S-" + sha256_hex(canonical_dumps(ref_fields).encode("utf-8"))[:12].upper()
    stock = custom_stock_line(fill["unmatched_count"], total)
    lines = ["Self-serve scope ticket: " + s["ticket_request_id"],
             "Scope request reference: " + scope_ref,
             "SKU: " + s["sku"],
             "Scope: %s (%s)" % (s["label"], s["id"]),
             "Catalog snapshot (UTC): " + SNAPSHOT_UTC,
             stock] + target_block(match, channel) + [
             FULFILL_NO_PAY_LINE, NO_PAY_LINE,
             "Request: please confirm the scope and the deliverable row count for this ticket before any quote."]
    short = " \u00b7 ".join([s["ticket_request_id"], s["sku"], s["scope"], "scope confirmation"])
    if channel == "issue":
        body = "\n".join(lines + [ISSUE_REPLY, ISSUE_SAFETY])
        # Why: the Issue Form `sku` dropdown option embeds the flat price, so a no-pay request leaves it unset.
        params = [("template", ISSUE_TEMPLATE), ("title", ISSUE_TITLE_PREFIX + short), ("targets", body)]
        url = ISSUE_BASE + "?" + "&".join("%s=%s" % (k, _enc(v)) for k, v in params)
        url_kind = "github_issue"
    else:
        body = "\n".join(lines + [EMAIL_REPLY])
        subject = "%s | %s scope confirmation, no payment | %s | %s" % (
            s["ticket_request_id"], QUOTE_ONLY_MARKER, s["sku"], s["scope"])
        url = "mailto:%s?subject=%s&body=%s" % (CONTACT_EMAIL, _enc(subject), _enc(body))
        url_kind = "mailto"
    return {"schema": QUOTE_SCHEMA, "tool_version": TOOL_VERSION, "snapshot_utc": SNAPSHOT_UTC,
            "quote_ref": scope_ref, "slice": s["id"], "sku": s["sku"], "label": s["label"],
            "ticket_request_id": s["ticket_request_id"], "price_usd": s["price_usd"],
            "stock_status": "custom_live_harvest", "preview_slice_rows": s["preview_slice_rows"],
            "matched_total": s["matched_total"], "preview_rows_sha256": s["preview_rows_sha256"], "rail": None,
            "base_amount_micro": None, "salt_micro": None, "salt_nonce": None, "amount_due_micro": None,
            "amount_due": None, "payment_instruction": None, "stock_line": stock, "channel": channel,
            "url_kind": url_kind, "url": url, "body": body, "fulfillment": fill, "no_pay": True,
            "target_sample": match["matched"][:TARGET_CAP] if channel == "email" else [], "live_links": live_links()}


def compose(slice_id, rail_key, channel, match=None):
    """Any unmatched target (or zero-stock slice with targets) forces the no-pay scope request; only an all-matched ask is priced."""
    if match and fulfillment(match, resolve_slice(slice_id))["no_pay"]:
        return build_scope_request(slice_id, channel, match)
    if rail_key is None:
        raise CliError("RAIL_REQUIRED", "pass --rail for a priced quote (an all-matched or target-free ask)")
    q = build_quote(slice_id, rail_key, channel, match)
    q["target_sample"] = match["matched"][:TARGET_CAP] if match and channel == "email" else []
    return q


def live_links():
    return {"releases": [dict(r) for r in PINNED_RELEASES],
            "public_gists": [dict(g) for g in PUBLIC_GISTS]}


def live_link_lines():
    out = ["Live downloads and companion tools (verify offline; no wallet, nothing to pay):"]
    out += ["  GitHub Release %s %s %s (%d bytes, SHA-256 %s): %s" % (
        r["release"], r["role"], r["archive"], r["bytes"], r["sha256"], r["release_url"]) for r in live_links()["releases"]]
    out.append("  %d live Public Gists (#1-#%d), stdlib-only, verify offline:" % (len(PUBLIC_GISTS), len(PUBLIC_GISTS)))
    out += ["  Public Gist #%d (%s) %s, %s: %s" % (g["number"], g["short_id"], g["filename"], g["title"], g["url"])
            for g in PUBLIC_GISTS]
    return out


def strip_pinned_gists(text):
    # Why: Gists #2/#3/#9/#27 have 0-free 32-hex ids that look Base58; only these exact pinned ids are exempt.
    for g in PUBLIC_GISTS:
        text = text.replace(g["gist_id"], "")
    return text


# ---------------------------------------------------------------- targets (offline, pinned local samples)

def normalize_host(raw):
    d = re.sub(r"^[a-z][a-z0-9+.-]*://", "", str(raw or "").strip().lower()).lstrip("/")
    d = re.split(r"[/?#\\]", d)[0].rsplit("@", 1)[-1].split(":")[0].rstrip(".")
    while d.startswith("www.") and d.count(".") > 1:
        d = d[4:]
    return d if _DOMAIN_RE.match(d) else ""


def scan_targets(text):
    """(domains, wallets) in first-seen order; wallet-like non-addresses are dropped, never echoed."""
    domains, wallets = {}, {}
    for line in text.replace("\\/", "/").splitlines():
        for w in _WALLET_FIND_RE.findall(line):
            wallets.setdefault(w.lower(), True)
        for tok in _SPLIT_RE.split(_WALLET_FIND_RE.sub(" ", line)):
            host = normalize_host(tok) if "." in tok else ""
            if host and not _WALLET_LIKE_RE.search(host):
                domains.setdefault(host, True)
    if len(domains) + len(wallets) > MAX_TARGETS:
        raise CliError("TOO_MANY_TARGETS", "at most %d targets per quote" % MAX_TARGETS)
    return list(domains), list(wallets)


def load_target_catalog(samples_dir, pins=None):
    """Domain + wallet-fingerprint catalog from the pinned sample CSVs; any missing / tampered file fails closed."""
    pins = pins or SAMPLE_CSVS
    if samples_dir is None or not os.path.isdir(str(samples_dir)):
        raise CliError("SAMPLES_REQUIRED", "--targets / --match-file need the public sample CSVs: run inside a "
                       "polyedge-audit clone or pass --samples-dir DIR", 2)
    domains, fingerprints = {}, set()
    for name in sorted(set(TARGET_CSVS) | {POLY_CSV}):
        blob = _read_limited(os.path.join(str(samples_dir), name))
        if sha256_hex(blob) != pins[name]["sha256"]:
            raise CliError("TAMPERED", "SHA-256 mismatch %s: refusing to match targets" % name, 2)
        rows = list(csv.DictReader(io.StringIO(blob.decode("utf-8-sig"), newline="")))
        if name == POLY_CSV:
            fingerprints.update((r.get("wallet") or "")[2:6].lower() + (r.get("wallet") or "")[-4:].lower()
                                for r in rows if _POLY_ID_RE.fullmatch(r.get("wallet") or ""))
            continue
        for r in rows:
            host = normalize_host(r.get(TARGET_CSVS[name]) or "")
            if host:
                domains.setdefault(host, name)
    return {"domains": domains, "fingerprints": fingerprints}


def match_targets(catalog, domains, wallets):
    matched, unmatched = set(), []
    for host in domains:
        labels = host.split(".")
        hit = next((".".join(labels[i:]) for i in range(len(labels) - 1) if ".".join(labels[i:]) in catalog["domains"]),
                   None)
        matched.add(hit) if hit else unmatched.append(host)
    # Why: the public sample keeps only first4...last4 hex of each wallet, so a full address matches on that fingerprint.
    w_miss = sum(1 for w in wallets if (w[2:6] + w[-4:]) not in catalog["fingerprints"])
    return {"matched": sorted(matched), "unmatched": unmatched, "wallets": len(wallets), "wallets_unmatched": w_miss}


def read_match_inputs(targets=None, match_file=None):
    text = (targets or "").replace(",", "\n")
    if match_file:
        if os.path.splitext(str(match_file))[1].lower() not in (".txt", ".csv", ".jsonl"):
            raise CliError("BAD_MATCH_FILE", "--match-file must be a .txt, .csv or .jsonl file")
        text += "\n" + _read_limited(match_file).decode("utf-8-sig", "replace")
    domains, wallets = scan_targets(text)
    if not domains and not wallets:
        raise CliError("NO_TARGETS", "no domains or 0x wallet addresses found in --targets / --match-file")
    return domains, wallets


def split_url(url):
    """urlsplit that returns None instead of raising (V18-06: e.g. 'https://[' -> ValueError Invalid IPv6 URL)."""
    try:
        return urllib.parse.urlsplit(url)
    except ValueError:
        return None


def fold_words(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def decode_url_text(url):
    text = url
    for _ in range(URL_DECODE_PASSES):
        decoded = urllib.parse.unquote_plus(text)
        if decoded == text:
            break
        text = decoded
    return text


def issue_url_private_wording(url):
    """V18-04: banned private / email-only promises inside a public Issue URL (empty list = clean)."""
    decoded = _E_MAIL_RE.sub("email", decode_url_text(url))
    folded = fold_words(decoded)
    found = [w for w in ISSUE_URL_FORBIDDEN_WORDING if fold_words(w) in folded]
    if "private custom cohort" in folded and "private custom cohort quote" not in found:
        found.append("private custom cohort")
    if _EMAIL_ONLY_RE.search(decoded) and "email only" not in found:
        found.append("email-only")
    return found


def _url_text(url):
    split = split_url(url)
    query = split.query if split is not None else ""
    return "\n".join(v for _k, v in urllib.parse.parse_qsl(query, keep_blank_values=True))


# ---------------------------------------------------------------- markup (V22-01 / V23-01 / V23-06)

def _md_paren_pairs(text):
    """Linear pre-pass: each `(` -> (index of its balancing `)` or -1, deepest inner nesting); a backslash escapes."""
    pairs, stack = {}, []

    def close(end):
        opened, deepest = stack.pop()
        pairs[opened] = (end, deepest)
        if stack:
            stack[-1][1] = max(stack[-1][1], deepest + 1)

    j, n = 0, len(text)
    while j < n:
        ch = text[j]
        if ch == "\\" and j + 1 < n:
            j += 2
            continue
        if ch == "(":
            stack.append([j, 0])
        elif ch == ")" and stack:
            close(j)
        j += 1
    while stack:
        close(-1)
    return pairs


def _scan_md_links(text):
    """One pass over innermost `[label](target)` / `![label](target)` links -> (rendered, targets, too deep)."""
    out, targets, overflow, pairs = [], [], False, None
    i, n = 0, len(text)
    while i < n:
        lb = text.find("[", i)
        if lb < 0:
            out.append(text[i:])
            break
        out.append(text[i:lb])
        close = lb + 1
        while close < n and text[close] not in "[]":
            close += 1
        if close + 1 >= n or text[close] != "]" or text[close + 1] != "(":
            out.append("[")
            i = lb + 1
            continue
        if pairs is None:
            pairs = _md_paren_pairs(text)
        end, deepest = pairs.get(close + 1, (-1, 0))
        overflow = overflow or deepest > MD_LINK_MAX_PAREN_DEPTH
        if end < 0:
            out.append("[")
            i = lb + 1
            continue
        if lb > i and text[lb - 1] == "!":
            out[-1] = out[-1][:-1]
        out.append(text[lb + 1:close])
        targets.append(text[close + 2:end])
        i = end + 1
    return "".join(out), targets, overflow


def render_md_links(text):
    """V22-01 / V23-01: (text with every link replaced by its label, extracted targets, a target nested deeper than
    MD_LINK_MAX_PAREN_DEPTH parentheses)."""
    targets, overflow = [], False
    for _ in range(MD_LINK_PASSES):
        if "](" not in text:
            break
        nxt, found, deep = _scan_md_links(text)
        targets.extend(found)
        overflow = overflow or deep
        if nxt == text:
            break
        text = nxt
    return text, targets, overflow


def decode_layers(text):
    """Every percent (unquote_plus) x HTML-unescape decoding layer of `text`, up to 3 passes each."""
    seen, order, frontier = set(), [], [(text, 0, 0)]
    while frontier:
        nxt = []
        for t, p, h in frontier:
            if t in seen:
                continue
            seen.add(t)
            order.append(t)
            if p < URL_DECODE_PASSES:
                nxt.append((urllib.parse.unquote_plus(t), p + 1, h))
            if h < HTML_UNESCAPE_PASSES:
                nxt.append((html.unescape(t), p, h + 1))
        frontier = nxt
    return order


def payload_tokens(text):
    """Address-like runs, pinned token contracts and money amounts a reader would copy out of `text`."""
    toks = [("address", m.group(0)) for rx in (_EVM_LIKE_RE, _B58_RUN_RE) for m in rx.finditer(text)]
    low = text.lower()
    for r in RAILS:
        toks += [("contract", r["contract_address"])] * low.count(r["contract_address"].lower())
    for rx in (_PAY_AMOUNT_RE, _ASSET_AMOUNT_RE, _DOLLAR_AMOUNT_RE, _AMOUNT_RE):
        for m in rx.finditer(text):
            toks.append(("amount", next((g for g in m.groups() if g), m.group(0))))
    return toks


def _new_tokens(before, after):
    have = {}
    for t in payload_tokens(before):
        have[t] = have.get(t, 0) + 1
    out = []
    for t in payload_tokens(after):
        if have.get(t, 0):
            have[t] -= 1
        elif t not in out:
            out.append(t)
    return out


def _describe(tokens):
    shown = ["%s %r" % (k, v if len(v) <= 14 else v[:8] + "..." + v[-4:]) for k, v in tokens[:3]]
    return ", ".join(shown) + (" (+%d more)" % (len(tokens) - 3) if len(tokens) > 3 else "")


def markup_problems(text):
    """V22-01 / V23-01 / V23-06 on every percent x HTML decoding layer; [(code, detail)], [] = clean."""
    if not isinstance(text, str) or not ("&" in text or "%" in text or "](" in text):
        return []
    out, hidden, in_targets, deep = [], [], [], False
    layers = decode_layers(text)
    if any(_NUMERIC_CHAR_REF_RE.search(v) for v in layers):
        out.append(("V23-06", "carries a numeric HTML character reference (&#...; / &#x...;)"))
    for v in layers:
        if "](" not in v:
            continue
        rendered, targets, overflow = render_md_links(v)
        deep = deep or overflow
        for tok in _new_tokens(_MD_EMPHASIS_RE.sub("", v), _MD_EMPHASIS_RE.sub("", rendered)):
            if tok not in hidden:
                hidden.append(tok)
        for tok in payload_tokens("\n".join(_MD_EMPHASIS_RE.sub("", t) for t in targets)):
            if tok[0] != "amount" and tok not in in_targets:
                in_targets.append(tok)
    if deep:
        out.append(("V23-01", "nests a Markdown link target deeper than %d parentheses" % MD_LINK_MAX_PAREN_DEPTH))
    if hidden:
        out.append(("V22-01", "hides %s behind Markdown link wrappers" % _describe(hidden)))
    if in_targets:
        out.append(("V22-01", "carries %s inside a Markdown link target" % _describe(in_targets)))
    return out


def iter_strings(obj, path):
    """(path, text) for every string value and object key below `obj`."""
    stack = [(path, obj)]
    while stack:
        p, o = stack.pop()
        if isinstance(o, str):
            yield p, o
        elif isinstance(o, dict):
            for k in sorted((k for k in o if isinstance(k, str)), reverse=True):
                yield "%s{key}" % p, k
                stack.append(("%s.%s" % (p, k), o[k]))
        elif isinstance(o, list):
            for i in range(len(o) - 1, -1, -1):
                stack.append(("%s[%d]" % (p, i), o[i]))


def mailto_url_problems(url):
    """V16-05 / V19-03: one exact recipient before '?' and only subject/body keys; [(code, detail)], [] = clean."""
    if not isinstance(url, str):
        return [("V16-05", "is not a string")]
    if split_url(url) is None:
        return [("V18-06", "is not a parseable URL")]
    head, _sep, query = url.partition("?")
    if re.search(r"[,;]", decode_url_text(head)):
        return [("V19-03", "names a secondary recipient before '?' (only %s allowed)" % CONTACT_EMAIL)]
    if head != "mailto:" + CONTACT_EMAIL:
        return [("V16-05", "is not bound to exactly %s" % CONTACT_EMAIL)]
    if "#" in url or any(ord(ch) < 0x21 or ord(ch) == 0x7F for ch in url):
        return [("V19-03", "carries whitespace, control characters or a fragment")]
    try:
        params = urllib.parse.parse_qsl(query, keep_blank_values=True, strict_parsing=True) if query else []
    except ValueError:
        return [("V19-03", "query string is malformed")]
    keys = [decode_url_text(k).lower() for k, _v in params]
    out = []
    bad = sorted(set(k for k in keys if k not in MAILTO_ALLOWED_KEYS))
    if bad:
        out.append(("V19-03", "carries forbidden query key(s) %s (only subject/body allowed)"
                    % ",".join(repr(k[:40]) for k in bad)))
    if len(set(keys)) != len(keys):
        out.append(("V19-03", "repeats a query key"))
    return out


def audit_quote(q):
    """V10-03 / V13-02 / V16-02 compliance of one composed quote; returns a list of violations (empty = clean)."""
    errs = []
    s, rail = SLICES[q["slice"]], RAIL_BY_KEY[q["rail"]["key"]]
    amounts = _AMOUNT_RE.findall(q["payment_instruction"])
    if amounts != [q["amount_due"]]:
        errs.append("V16-02 payment instruction must carry exactly one amount, got %r" % amounts)
    base = s["price_usd"] * MICRO
    if not (base + 1 <= q["amount_due_micro"] <= base + SALT_MODULUS) or format_micro(q["amount_due_micro"]) != \
            q["amount_due"] or q["amount_due_micro"] != q["base_amount_micro"] + q["salt_micro"]:
        errs.append("V16-02 amount outside the penny-salt window")
    labels = sorted(set(r["chain_label"] for r in RAILS if (" on %s (" % r["chain_label"]) in q["payment_instruction"]))
    if labels != [rail["chain_label"]] or (" %s on " % rail["asset"]) not in q["payment_instruction"]:
        errs.append("V16-02 payment instruction network/asset is not exactly %s" % rail["key"])
    decoded = _url_text(q["url"])
    url_amounts = _AMOUNT_RE.findall(decoded)
    if url_amounts != [q["amount_due"]]:
        errs.append("V16-02 URL must carry exactly one amount, got %r" % url_amounts)
    if _EVM_ADDR_RE.search(decoded) or any(r["contract_address"] in decoded for r in RAILS):
        errs.append("V10-03 full address inside a prefilled URL")
    split = split_url(q["url"])
    if split is None:
        errs.append("V18-06 quote URL is not a parseable URL")
        split = urllib.parse.SplitResult("", "", "", "", "")
    params = urllib.parse.parse_qsl(split.query, keep_blank_values=True)
    low = decoded.lower()
    if q["channel"] == "issue":
        if not q["url"].startswith(ISSUE_BASE + "?") or [k for k, _v in params] != [
                "template", "title", "sku", "targets", "network"]:
            errs.append("V10-03 Issue URL shape")
        got = dict(params)
        if got.get("template") != ISSUE_TEMPLATE or got.get("network") != rail["issue_option"] or \
                got.get("sku") != s["issue_sku_option"]:
            errs.append("V10-03 Issue Form fields drift")
        if ISSUE_REPLY not in decoded or not _PUBLIC_REPLY_RE.search(decoded):
            errs.append("V10-03 public Issue must promise a public thread reply")
        bad = [p for p in ISSUE_FORBIDDEN if p in low] + issue_url_private_wording(q["url"])
        if bad or CONTACT_EMAIL in low:
            errs.append("V13-02 private / email wording in public Issue URL: %s" % ",".join(bad or ["contact"]))
    else:
        if split.scheme != "mailto" or urllib.parse.unquote(split.path) != CONTACT_EMAIL or \
                [k for k, _v in params] != ["subject", "body"]:
            errs.append("V16-05 mailto recipient / fields")
        errs.extend("%s mailto URL %s" % p for p in mailto_url_problems(q["url"]) if p[0] == "V19-03")
        if EMAIL_REPLY not in decoded or _PUBLIC_REPLY_RE.search(decoded):
            errs.append("V10-03 mailto must promise only a private email reply")
    if is_live_harvest(s):
        if LIVE_HARVEST not in q["stock_line"] or "0 precomputed rows" not in decoded:
            errs.append("V13-04 zero-stock slice missing live-harvest wording")
        if any(p in low for p in LIVE_HARVEST_FORBIDDEN):
            errs.append("V13-04 zero-stock slice claims stock")
    elif LIVE_HARVEST in low or "live stock" not in low:
        errs.append("V13-04 live-stock slice wording")
    for what, text in (("quote URL", q["url"]), ("payment instruction", q["payment_instruction"])):
        errs.extend("%s %s %s" % (code, what, detail) for code, detail in markup_problems(text))
    return errs


def audit_scope_request(q, private_names=()):
    """V32-04 / V27-02: a custom harvest scope request carries zero amounts, rails, prices or payment instructions."""
    errs = []
    fill = q.get("fulfillment") or {}
    s = SLICES.get(q.get("slice"))
    if (fill.get("fulfillment_mode"), fill.get("no_pay"), q.get("no_pay")) != ("custom_harvest", True, True) or \
            (fill.get("unmatched_count", 0) <= 0 and not (s and is_live_harvest(s))) or \
            q.get("stock_status") != "custom_live_harvest":
        errs.append("V32-04 scope request must be fulfillment_mode=custom_harvest, no_pay=true with unmatched targets")
    if any(q.get(k) is not None for k in ("rail", "amount_due", "amount_due_micro", "payment_instruction")):
        errs.append("V32-04 scope request must not carry a rail, amount or payment instruction")
    decoded = _url_text(q["url"])
    lines = decoded.split("\n")
    plain = "\n".join(x for x in lines if not x.startswith(TARGET_BEARING_PREFIXES))
    layers = decode_layers(plain)
    if any(_AMOUNT_RE.search(v) or _ASSET_AMOUNT_RE.search(v) or _DOLLAR_AMOUNT_RE.search(v) or "$" in v or
           _PAY_AMOUNT_RE.search(v) for v in layers):
        errs.append("V32-04 scope request carries an amount or price")
    if any(w in fold_words(v) for v in layers for w in (fold_words(x) for x in NO_PAY_FORBIDDEN)):
        errs.append("V32-04 scope request carries payment-instruction wording")
    if FULFILL_NO_PAY_LINE not in plain or NO_PAY_LINE not in plain or QUOTE_ONLY_MARKER not in plain or \
            q["stock_line"] not in plain:
        errs.append("V32-04 scope request must state custom_harvest / QUOTE_ONLY / no payment")
    full = decode_url_text(q["url"])
    if _EVM_ADDR_RE.search(full) or _TRON_ADDR_RE.search(full) or _B58_RUN_RE.search(strip_pinned_gists(full)) or \
            any(r["contract_address"].lower() in full.lower() or r["contract_address_masked"].lower() in full.lower()
                for r in RAILS):
        errs.append("V27-02 scope request URL carries a wallet / contract address")
    listed = [x[len(TARGET_LINE_PREFIX):] for x in lines if x.startswith(TARGET_LINE_PREFIX)]
    if listed != list(q.get("target_sample", [])) or listed != sorted(set(listed)):
        errs.append("V32-03 Target lines must be exactly the sorted matched-domain sample")
    split = split_url(q["url"])
    params = urllib.parse.parse_qsl(split.query, keep_blank_values=True) if split else []
    low = decoded.lower()
    if q["channel"] == "issue":
        if not q["url"].startswith(ISSUE_BASE + "?") or [k for k, _v in params] != ["template", "title", "targets"]:
            errs.append("V10-03 scope request Issue URL shape")
        if ISSUE_REPLY not in decoded or not _PUBLIC_REPLY_RE.search(decoded):
            errs.append("V10-03 public Issue must promise a public thread reply")
        bad = [p for p in ISSUE_FORBIDDEN if p in low] + issue_url_private_wording(q["url"])
        if bad or CONTACT_EMAIL in low:
            errs.append("V13-02 private / email wording in public Issue URL: %s" % ",".join(bad or ["contact"]))
        if listed or any(x.startswith(TARGET_BEARING_PREFIXES) for x in lines) or \
                any(re.search(r"(?<![a-z0-9.-])%s(?![a-z0-9-])" % re.escape(n), low) for n in private_names):
            errs.append("V10-03 public Issue URL leaks a raw target name")
    else:
        if split is None or split.scheme != "mailto" or urllib.parse.unquote(split.path) != CONTACT_EMAIL or \
                [k for k, _v in params] != ["subject", "body"]:
            errs.append("V16-05 mailto recipient / fields")
        errs.extend("%s mailto URL %s" % p for p in mailto_url_problems(q["url"]) if p[0] == "V19-03")
        if EMAIL_REPLY not in decoded or _PUBLIC_REPLY_RE.search(decoded):
            errs.append("V10-03 mailto must promise only a private email reply")
    errs.extend("%s scope request URL %s" % (code, detail) for code, detail in markup_problems(q["url"]))
    return errs


def audit_any(q, private_names=()):
    if q.get("no_pay"):
        return audit_scope_request(q, private_names)
    errs = audit_quote(q)
    listed = [x[len(TARGET_LINE_PREFIX):] for x in _url_text(q["url"]).split("\n") if x.startswith(TARGET_LINE_PREFIX)]
    if listed != list(q.get("target_sample", [])):
        errs.append("V32-03 Target lines must be exactly the sorted matched-domain sample")
    if q["channel"] == "issue" and any(re.search(r"(?<![a-z0-9.-])%s(?![a-z0-9-])" % re.escape(n),
                                                 _url_text(q["url"]).lower()) for n in private_names):
        errs.append("V10-03 public Issue URL leaks a raw target name")
    return errs


def all_quotes():
    for sid in sorted(SLICES):
        for rail in RAILS:
            for channel in CHANNELS:
                yield build_quote(sid, rail["key"], channel)


# ---------------------------------------------------------------- list-slices

def list_slices(sku=None):
    code = resolve_sku(sku) if sku else None
    out = []
    for k in SKUS:
        if code and k["code"] != code:
            continue
        for dim in k["dimensions"]:
            for sid in dim["slices"]:
                s = SLICES[sid]
                out.append({"id": sid, "sku": s["sku"], "dimension": s["dimension"], "label": s["label"],
                            "price_usd": s["price_usd"],
                            "stock_status": "live_harvest" if is_live_harvest(s) else "live_stock",
                            "preview_slice_rows": s["preview_slice_rows"], "matched_total": s["matched_total"],
                            "preview_rows_sha256": s["preview_rows_sha256"]})
    return out


def render_slice_table(rows, sku=None):
    lo, hi = price_range()
    lines = ["polyedge-audit catalog snapshot %s: %d SKUs, %d slices, flat prices $%d-$%d, %d stablecoin rails"
             % (SNAPSHOT_UTC, len(SKUS), len(SLICES), lo, hi, len(RAILS)), ""]
    for k in SKUS:
        if sku and k["code"] != resolve_sku(sku):
            continue
        n = sum(len(d["slices"]) for d in k["dimensions"])
        lines.append("  %-18s $%-4d %2d slices  %s" % (k["code"], k["price_usd"], n, k["title"]))
    width = max(len(r["id"]) for r in rows) if rows else 10
    lines += ["", "%-*s  %-6s  %-22s  %s" % (width, "SLICE_ID", "PRICE", "STOCK", "PREVIEW_ROWS_SHA256")]
    for r in rows:
        stock = ("LIVE-HARVEST (0 rows)" if r["stock_status"] == "live_harvest"
                 else "live %d/%d rows" % (r["preview_slice_rows"], r["matched_total"]))
        lines.append("%-*s  $%-5d  %-22s  %s" % (width, r["id"], r["price_usd"], stock, r["preview_rows_sha256"]))
    harvest = sum(1 for r in rows if r["stock_status"] == "live_harvest")
    lines += ["", "%d slices listed (%d live stock, %d %s = 0 precomputed rows, quoted only after a fresh harvest)."
              % (len(rows), len(rows) - harvest, harvest, LIVE_HARVEST),
              "Rails: " + ", ".join(r["key"] for r in RAILS),
              "Next: quote --slice SLICE_ID --rail RAIL_ID --channel {issue,email}"]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- verify-local

def _read_limited(path):
    """V23-05: O_NOFOLLOW open, fstat S_ISREG, then a bounded MAX_INPUT_BYTES + 1 read from the same fd."""
    name = os.path.basename(str(path))
    # Why: O_NONBLOCK keeps a planted FIFO from hanging open(); fstat then rejects it as non-regular.
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        fd = os.open(str(path), flags)
    except OSError as exc:
        raise CliError("UNSAFE_INPUT", "V23-05 %s cannot be opened safely (symlink, missing or unreadable: %s)"
                       % (name, exc.strerror or exc), 2)
    chunks, total = [], 0
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise CliError("UNSAFE_INPUT", "V23-05 %s is not a regular file" % name, 2)
        while total <= MAX_INPUT_BYTES:
            chunk = os.read(fd, MAX_INPUT_BYTES + 1 - total)
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
    finally:
        os.close(fd)
    if total > MAX_INPUT_BYTES:
        raise CliError("INPUT_TOO_LARGE", "V23-05 %s exceeds %d bytes" % (name, MAX_INPUT_BYTES), 2)
    return b"".join(chunks)


def csv_data_rows(blob):
    rows = [r for r in csv.reader(io.StringIO(blob.decode("utf-8-sig"), newline="")) if r]
    return max(len(rows) - 1, 0)


def verify_samples_dir(path):
    rep = {"path": str(path), "files": [], "errors": [], "verified": 0, "missing": []}
    if not os.path.isdir(path):
        rep["errors"].append("V16-03 samples directory not found: %s" % path)
        return rep
    names = sorted(n for n in os.listdir(path)
                   if n.lower().endswith(".csv") and not os.path.isdir(os.path.join(path, n)))
    if not names:
        rep["errors"].append("V16-03 empty samples directory: no *.csv files to verify")
        return rep
    for name in names:
        pin = SAMPLE_CSVS.get(name)
        if pin is None:
            rep["files"].append({"name": name, "status": "UNPINNED"})
            continue
        try:
            blob = _read_limited(os.path.join(path, name))
        except CliError as exc:
            rep["files"].append({"name": name, "status": "UNSAFE"})
            rep["errors"].append(exc.detail)
            continue
        digest = sha256_hex(blob)
        try:
            rows = csv_data_rows(blob)
        except UnicodeDecodeError:
            rows = -1
        ok = digest == pin["sha256"] and rows == pin["data_rows"]
        rep["files"].append({"name": name, "status": "VERIFIED" if ok else "TAMPERED", "sha256": digest,
                             "data_rows": rows, "expected_sha256": pin["sha256"]})
        if ok:
            rep["verified"] += 1
        else:
            rep["errors"].append("SHA-256 mismatch %s: got %s, pinned %s" % (name, digest[:16], pin["sha256"][:16]))
    rep["missing"] = sorted(set(SAMPLE_CSVS) - set(names))
    if not rep["verified"] and not rep["errors"]:
        rep["errors"].append("V16-03 no pinned sample CSV found (expected one of %s)" % ", ".join(sorted(SAMPLE_CSVS)))
    return rep


def _is_int(v):
    return type(v) is int


def _scalar(v):
    return v is None or isinstance(v, (str, bool, int, float))


def _check_mailto(url):
    return not mailto_url_problems(url)


def _verify_slice(sid, s, csv_digests):
    errs = []
    if not isinstance(s, dict):
        return ["V16-06 slice %s must be a JSON object" % sid]
    if s.get("id") != sid:
        errs.append("V16-06 slice %s id field mismatch" % sid)
    cols, rows = s.get("columns"), s.get("rows")
    shape_ok = (isinstance(cols, list) and bool(cols) and all(isinstance(c, str) for c in cols) and
                isinstance(rows, list) and all(isinstance(r, list) and len(r) == len(cols) for r in rows))
    if not shape_ok:
        errs.append("V16-06 slice %s columns/rows are not a list of equal-width row lists" % sid)
    elif not all(_scalar(c) for r in rows for c in r):
        shape_ok = False
        errs.append("V16-06 slice %s has a non-scalar (unhashable object/array) preview cell" % sid)
    if "preview_slice_rows" not in s:
        errs.append("V16-04 slice %s is missing preview_slice_rows" % sid)
    elif not _is_int(s["preview_slice_rows"]) or (shape_ok and s["preview_slice_rows"] != len(rows)):
        errs.append("V16-04 slice %s preview_slice_rows does not equal its preview row count" % sid)
    if "row_count" in s and shape_ok and (not _is_int(s["row_count"]) or s["row_count"] != len(rows)):
        errs.append("V16-04 slice %s row_count does not equal its preview row count" % sid)
    digest = s.get("preview_rows_sha256")
    if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
        errs.append("V13-01 slice %s preview_rows_sha256 missing or not 64 lowercase hex" % sid)
    elif shape_ok:
        actual = rows_digest(cols, rows)
        if actual != digest:
            errs.append("V13-01 slice %s preview rows hash to %s, not preview_rows_sha256 %s"
                        % (sid, actual[:16], digest[:16]))
        if "rows_sha256" in s and s["rows_sha256"] != actual:
            errs.append("V13-01 slice %s rows_sha256 does not match the preview rows" % sid)
    pin = SLICES.get(sid)
    if pin is None:
        errs.append("V13-01 slice %s is not in the embedded catalog" % sid)
    else:
        if digest != pin["preview_rows_sha256"]:
            errs.append("V13-01 slice %s differs from the embedded catalog pin (newer snapshot? fetch the latest "
                        "script)" % sid)
        for key in ("sku", "price_usd", "ticket_request_id"):
            if key in s and s[key] != pin[key]:
                errs.append("V13-01 slice %s %s differs from the embedded catalog" % (sid, key))
    if "mailto_url" in s:
        for code, detail in mailto_url_problems(s["mailto_url"]):
            errs.append("%s slice %s mailto_url %s" % (code, sid, detail))
    for key in ISSUE_URL_KEYS:
        if key not in s:
            continue
        url = s[key]
        split = split_url(url) if isinstance(url, str) else None
        if isinstance(url, str) and split is None:
            errs.append("V18-06 slice %s %s is not a parseable URL" % (sid, key))
        elif split is None or not url.startswith(ISSUE_BASE + "?") or \
                "%s://%s%s" % (split.scheme, split.netloc, split.path) != ISSUE_BASE:
            errs.append("V10-03 slice %s %s is not the polyedge-audit Issue Form" % (sid, key))
        if isinstance(url, str):
            bad = issue_url_private_wording(url)
            if bad:
                errs.append("V18-04 slice %s public %s promises a private / email-only reply: %s"
                            % (sid, key, ",".join(bad)))
    if "public_sample_csv" in s:
        name = s["public_sample_csv"]
        cpin = SAMPLE_CSVS.get(name) if isinstance(name, str) else None
        if cpin is None or s.get("public_sample_csv_sha256") != cpin["sha256"] or \
                s.get("public_sample_csv_rows") != cpin["data_rows"]:
            errs.append("V13-01 slice %s public_sample_csv_* differs from the pinned sample CSV" % sid)
        elif csv_digests and name in csv_digests and csv_digests[name] != s["public_sample_csv_sha256"]:
            errs.append("V13-01 slice %s public_sample_csv_sha256 does not match local %s" % (sid, name))
    for path, text in iter_strings(s, "$"):
        for code, detail in markup_problems(text):
            errs.append("%s slice %s %s %s" % (code, sid, path[2:] if path.startswith("$.") else path, detail))
    return errs


def verify_slices_doc(doc, csv_digests=None):
    rep = {"errors": [], "slices_present": 0, "slices_verified": 0, "preview_rows_rehashed": 0,
           "catalog_slices": len(SLICES), "missing": []}
    errs = rep["errors"]
    if not isinstance(doc, dict):
        errs.append("V16-06 sample-slices.json root must be a JSON object")
        return rep
    slices = doc.get("slices")
    if not isinstance(slices, dict):
        errs.append("V16-06 'slices' must be a JSON object keyed by slice id")
        slices = {}
    elif not slices:
        errs.append("V16-03 'slices' is empty: nothing to verify")
    if "default_slice" in doc and not (isinstance(doc["default_slice"], str) and doc["default_slice"] in SLICES):
        errs.append("V16-06 default_slice must be a string naming a catalog slice")
    contact = doc.get("contact")
    if contact is not None and (not isinstance(contact, dict) or contact.get("email") != CONTACT_EMAIL or
                                contact.get("issue_base", ISSUE_BASE) != ISSUE_BASE):
        errs.append("V16-05 contact must be bound to %s and the polyedge-audit Issue Form" % CONTACT_EMAIL)
    skus = doc.get("skus")
    if skus is not None:
        if not isinstance(skus, list) or not all(isinstance(k, dict) for k in skus):
            errs.append("V16-06 'skus' must be a list of objects")
        else:
            for k in skus:
                code = k.get("code")
                if not isinstance(code, str) or code not in SKU_BY_CODE:
                    errs.append("V16-06 unknown or non-string SKU code %r" % (code,))
                    continue
                if "default_slice" in k and not (isinstance(k["default_slice"], str) and
                                                 k["default_slice"] in SLICES):
                    errs.append("V16-06 %s default_slice must be a string naming a catalog slice" % code)
                if "price_usd" in k and (not _is_int(k["price_usd"]) or
                                         k["price_usd"] != SKU_BY_CODE[code]["price_usd"]):
                    errs.append("V13-01 %s price_usd differs from the embedded catalog" % code)
    for sid in sorted(k for k in slices if isinstance(k, str)):
        rep["slices_present"] += 1
        try:
            found = _verify_slice(sid, slices[sid], csv_digests)
        except ValueError as exc:
            found = ["V18-06 slice %s could not be parsed (%s)" % (sid, exc)]
        errs.extend(found)
        if not found:
            rep["slices_verified"] += 1
            rep["preview_rows_rehashed"] += len(slices[sid]["rows"])
    rep["missing"] = sorted(set(SLICES) - set(slices))
    totals = doc.get("totals")
    if isinstance(totals, dict) and not rep["missing"] and "preview_rows_total" in totals and slices and \
            totals["preview_rows_total"] != sum(len(v.get("rows") or []) for v in slices.values()
                                                if isinstance(v, dict) and isinstance(v.get("rows"), list)):
        errs.append("V16-04 totals.preview_rows_total does not match the preview rows")
    errs.extend(_catalog_totals_errors(doc, slices, not rep["missing"] and bool(slices)))
    for path, text in iter_strings(dict((k, v) for k, v in doc.items() if k != "slices"), "$"):
        for code, detail in markup_problems(text):
            errs.append("%s sample-slices.json %s %s" % (code, path, detail))
    return rep


def _catalog_totals_errors(doc, slices, full):
    errs = []
    want = EMBEDDED["totals"]
    present = [k for k in TOTALS_KEYS if k in doc]
    # Why: V22-04 - a 33-slice document must carry its own `totals` object; `catalog_totals` alone cannot stand in.
    if (full or len(slices) == want["slices"]) and not isinstance(doc.get("totals"), dict):
        errs.append("V22-04 %d-slice catalog document needs `totals` as a JSON object (got %s)"
                    % (len(slices), type(doc.get("totals")).__name__ if "totals" in doc else "nothing"))
    if full:
        if len(slices) != want["slices"]:
            errs.append("V20-05 full catalog document holds %d slices, expected exactly %d"
                        % (len(slices), want["slices"]))
        if not present:
            errs.append("V20-05 full catalog document is missing totals.slices")
        skus = doc.get("skus")
        if isinstance(skus, list) and len(skus) != want["skus"]:
            errs.append("V20-05 full catalog document lists %d SKUs, expected %d" % (len(skus), want["skus"]))
    for key in present:
        t = doc[key]
        if not isinstance(t, dict):
            errs.append("V20-05 %s must be a JSON object" % key)
            continue
        for field, required in (("slices", True), ("skus", False), ("preview_rows_total", True)):
            if field not in t:
                if required:
                    errs.append("V20-05 %s.%s is missing" % (key, field))
                continue
            v = t[field]
            if not _is_int(v) or v != want[field] or (field == "slices" and full and v != len(slices)):
                errs.append("V20-05 %s.%s = %s, expected %d%s" % (
                    key, field, json.dumps(v, allow_nan=True)[:40], want[field],
                    " == len(slices)" if field == "slices" else ""))
    return errs


def verify_slices_file(path, csv_digests=None):
    if not os.path.lexists(path):
        rep = verify_slices_doc(None)
        rep["errors"] = ["V16-03 sample-slices.json not found: %s" % path]
        return rep
    try:
        raw = _read_limited(path)
    except CliError as exc:
        rep = verify_slices_doc(None)
        rep["errors"] = [exc.detail]
        return rep
    try:
        doc = strict_json_loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        rep = verify_slices_doc(None)
        rep["errors"] = ["V16-06 sample-slices.json is not strict UTF-8 JSON (%s)" % exc]
        return rep
    return verify_slices_doc(doc, csv_digests)


_SAMPLE_DIR_CANDIDATES = ("samples", "data/samples", "pages/samples", "docs/samples")
_SLICES_CANDIDATES = ("sample-slices.json", "data/sample-slices.json", "pages/checkout/sample-slices.json",
                      "checkout/sample-slices.json")


def discover_inputs():
    roots = []
    for root in (os.getcwd(), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))):
        if root not in roots:
            roots.append(root)
    samples = slices = None
    for root in roots:
        for rel in _SAMPLE_DIR_CANDIDATES:
            cand = os.path.join(root, rel)
            if samples is None and os.path.isdir(cand) and any(
                    os.path.isfile(os.path.join(cand, n)) for n in SAMPLE_CSVS):
                samples = cand
        for rel in _SLICES_CANDIDATES:
            cand = os.path.join(root, rel)
            if slices is None and os.path.isfile(cand):
                slices = cand
    return samples, slices


def verify_local(samples_dir=None, slices_json=None):
    if samples_dir is None and slices_json is None:
        samples_dir, slices_json = discover_inputs()
        if samples_dir is None and slices_json is None:
            raise CliError("NOTHING_TO_VERIFY", "pass --samples-dir DIR and/or --slices-json FILE (download them "
                           "from %s and %s<name>.csv)" % (SITE_SLICES_URL, SITE_SAMPLES_URL))
    report = {"schema": VERIFY_SCHEMA, "tool_version": TOOL_VERSION, "snapshot_utc": SNAPSHOT_UTC,
              "samples": None, "slices": None, "errors": []}
    digests = None
    if samples_dir is not None:
        report["samples"] = verify_samples_dir(samples_dir)
        digests = dict((f["name"], f["sha256"]) for f in report["samples"]["files"] if "sha256" in f)
        report["errors"] += report["samples"]["errors"]
    if slices_json is not None:
        report["slices"] = verify_slices_file(slices_json, digests)
        report["slices"]["path"] = str(slices_json)
        report["errors"] += report["slices"]["errors"]
    report["status"] = "FAILED" if report["errors"] else "VERIFIED"
    return report


def render_verify(rep):
    lines = ["verify-local (offline; embedded snapshot %s)" % SNAPSHOT_UTC]
    sm = rep.get("samples")
    if sm is not None:
        lines.append("[samples] %s" % sm["path"])
        for f in sm["files"]:
            extra = "" if "sha256" not in f else "  sha256=%s  rows=%d" % (f["sha256"], f["data_rows"])
            lines.append("  %-9s %s%s" % (f["status"], f["name"], extra))
        for name in sm["missing"]:
            lines.append("  %-9s %s (not present locally)" % ("MISSING", name))
        lines.append("  %d/%d pinned sample CSVs verified" % (sm["verified"], len(SAMPLE_CSVS)))
    sl = rep.get("slices")
    if sl is not None:
        lines.append("[slices] %s" % sl.get("path", "sample-slices.json"))
        lines.append("  %d/%d slices verified, %d preview rows re-hashed (V13-01 canonical {\"columns\",\"rows\"})"
                     % (sl["slices_verified"], sl["catalog_slices"], sl["preview_rows_rehashed"]))
        if sl["missing"] and sl["slices_present"]:
            lines.append("  %d catalog slices not present in this file" % len(sl["missing"]))
        lines.append("  guards: V16-03 non-empty, V16-04 preview_slice_rows, V16-05 mailto recipient, "
                     "V16-06 JSON types, V19-03 subject/body-only single-recipient mailto, V20-05 / V22-04 totals.slices "
                     "== len(slices) == %d, V22-01 / V23-01 Markdown-link-hidden addresses and amounts, V23-06 numeric "
                     "HTML references, V23-05 regular non-symlink inputs" % len(SLICES))
    for e in rep["errors"]:
        lines.append("  ERROR " + e)
    lines.append("RESULT: " + rep["status"])
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- self-test

def network_imports(source):
    """Imports of network-capable (or dynamic-import) modules in `source`; empty list = offline-safe."""
    hits = []
    for node in ast.walk(ast.parse(source)):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            names = [mod] + ["%s.%s" % (mod, a.name) for a in node.names]
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and \
                node.func.id in ("__import__", "eval", "exec", "compile"):
            hits.append(node.func.id)
        for name in names:
            if any(name == m or name.startswith(m + ".") for m in NETWORK_MODULES):
                hits.append(name)
    return sorted(set(hits))


def _zero_stock_doc():
    zero = [s for s in SLICES.values() if is_live_harvest(s)]
    slices = {}
    for s in zero:
        slices[s["id"]] = {"id": s["id"], "sku": s["sku"], "price_usd": s["price_usd"], "columns": list(s["columns"]),
                           "rows": [], "preview_slice_rows": 0, "row_count": 0,
                           "preview_rows_sha256": s["preview_rows_sha256"],
                           "mailto_url": "mailto:%s?subject=x&body=y" % CONTACT_EMAIL}
    return {"default_slice": SKUS[0]["default_slice"], "contact": {"email": CONTACT_EMAIL}, "slices": slices}


def _full_doc_errors(mutate, code="V20-05"):
    # Why: the embedded catalog carries digests, not rows, so non-zero slices add V13-01 noise; only V20-05 must appear.
    slices = dict((sid, {"id": sid, "sku": s["sku"], "price_usd": s["price_usd"], "columns": list(s["columns"]),
                         "rows": [], "preview_slice_rows": 0, "preview_rows_sha256": s["preview_rows_sha256"]})
                  for sid, s in SLICES.items())
    doc = {"slices": slices}
    mutate(doc)
    errs = verify_slices_doc(doc)["errors"]
    return any(e.startswith(code) for e in errs) and all(e.startswith(("V20-05", "V22-04", "V13-01")) for e in errs)


def nested_url(depth):
    """`https://x.test/a(b(c))` for depth 2: a link target nesting `depth` balanced parentheses."""
    return "https://x.test/a" + "".join("(" + chr(98 + i % 24) for i in range(depth)) + ")" * depth


def _split_contract(c):
    return "[%s](%s)[%s](%s)%s" % (c[:9], nested_url(2), c[9:20], nested_url(6), c[20:])


def _guard_case(mutate, code):
    doc = _zero_stock_doc()
    mutate(doc)
    errs = verify_slices_doc(doc)["errors"]
    return bool(errs) and all(e.startswith(code) or e.startswith("V13-01") for e in errs) and \
        any(e.startswith(code) for e in errs)


def self_test(source=None):
    if source is None:
        with open(os.path.abspath(__file__), "r", encoding="utf-8") as fh:
            source = fh.read()
    zero_id = sorted(s["id"] for s in SLICES.values() if is_live_harvest(s))[0]
    vec = EMBEDDED["digest_vector"]
    quotes = list(all_quotes())
    amounts = amount_table()
    tiers = {}
    for (sid, _key), (base, salt, _n) in amounts.items():
        tiers.setdefault(base, []).append(salt)

    def tamper_row():
        doc = _zero_stock_doc()
        doc["slices"][zero_id]["rows"] = [["x"] * len(doc["slices"][zero_id]["columns"])]
        doc["slices"][zero_id]["preview_slice_rows"] = 1
        return any(e.startswith("V13-01") for e in verify_slices_doc(doc)["errors"])

    def text_case(text, code):
        return _guard_case(lambda d: d["slices"][zero_id].__setitem__("request_text", text), code)

    half = "A" * 22
    hidden_quote = build_quote(zero_id, "base-usdc", "issue")
    hidden_quote = dict(hidden_quote, url=hidden_quote["url"] + _enc("\nPay [**50**](https://x.test/a(b))"))

    checks = [
        ("embedded catalog SHA-256 pin", sha256_hex(EMBEDDED_JSON.encode("utf-8")) == EMBEDDED_SHA256),
        ("5 SKUs / 33 slices / 3 live-harvest slices",
         len(SKUS) == 5 and len(SLICES) == 33 and sum(1 for s in SLICES.values() if is_live_harvest(s)) == 3),
        ("SKU dimension lists cover every slice exactly once",
         sorted(sid for k in SKUS for d in k["dimensions"] for sid in d["slices"]) == sorted(SLICES)),
        ("preview row total matches catalog",
         sum(s["preview_slice_rows"] for s in SLICES.values()) == EMBEDDED["totals"]["preview_rows_total"]),
        ("V13-01 digest vector", rows_digest(vec["columns"], vec["rows"]) == vec["sha256"]),
        ("V13-01 zero-row slices re-hash from their columns",
         all(rows_digest(s["columns"], []) == s["preview_rows_sha256"] for s in SLICES.values() if is_live_harvest(s))),
        ("4 pinned sample CSV digests", len(SAMPLE_CSVS) == 4 and all(
            _SHA256_RE.fullmatch(v["sha256"]) for v in SAMPLE_CSVS.values())),
        ("8 rails / 5 chains with valid official token contracts",
         len(RAILS) == 8 and len(set(r["network"] for r in RAILS)) == 5 and
         all(is_token_contract(r["family"], r["contract_address"]) for r in RAILS)),
        ("528 quotes = 33 slices x 8 rails x 2 channels", len(quotes) == 528),
        ("V10-03 / V13-02 / V16-02 audit clean on all 528 quotes", all(not audit_quote(q) for q in quotes)),
        ("264 distinct salted amounts within each price tier",
         len(amounts) == 264 and all(len(v) == len(set(v)) for v in tiers.values())),
        ("quotes are deterministic", build_quote(zero_id, "tron-usdt", "issue") == build_quote(
            zero_id, "tron-usdt", "issue")),
        ("verify-local accepts the untouched zero-row slices", not verify_slices_doc(_zero_stock_doc())["errors"]),
        ("V13-01 tampered preview row is rejected", tamper_row()),
        ("V16-03 empty slices object is rejected", _guard_case(lambda d: d.__setitem__("slices", {}), "V16-03")),
        ("V16-04 missing preview_slice_rows is rejected",
         _guard_case(lambda d: d["slices"][zero_id].pop("preview_slice_rows"), "V16-04")),
        ("V16-05 foreign mailto recipient is rejected", _guard_case(
            lambda d: d["slices"][zero_id].__setitem__("mailto_url", "mailto:someone@example.org?subject=x"),
            "V16-05")),
        ("V16-06 non-string default_slice is rejected",
         _guard_case(lambda d: d.__setitem__("default_slice", 7), "V16-06")),
        ("V16-06 unhashable preview cell is rejected", _guard_case(
            lambda d: d["slices"][zero_id].__setitem__("rows", [[{"x": 1}] * len(d["slices"][zero_id]["columns"])]),
            "V16-06")),
        ("V18-04 %2520 double-encoded email-only promise in issue_url / github_issue_url is rejected", all(
            _guard_case(lambda d, k=k: d["slices"][zero_id].__setitem__(
                k, ISSUE_BASE + "?template=x&body=reply%2520by%2520email%2520only"), "V18-04")
            for k in ISSUE_URL_KEYS)),
        ("V18-06 unparseable issue / mailto URL is a structured failure", all(
            _guard_case(lambda d, k=k, u=u: d["slices"][zero_id].__setitem__(k, u), "V18-06")
            for k, u in (("issue_url", "https://["), ("github_issue_url", "https://["),
                         ("mailto_url", "mailto://[")))),
        ("V19-03 mailto cc / bcc / to / reply-to / from / sender / unknown query keys are rejected", all(
            _guard_case(lambda d, t=t: d["slices"][zero_id].__setitem__(
                "mailto_url", "mailto:%s?subject=x&body=y&%s=audit%%40example.invalid" % (CONTACT_EMAIL, t)), "V19-03")
            for t in ("cc", "BCC", "to", "Reply-To", "from", "sender", "c%63", "x-extra"))),
        ("V19-03 comma / semicolon / %2C / %3B secondary mailto recipients are rejected", all(
            _guard_case(lambda d, sep=sep: d["slices"][zero_id].__setitem__(
                "mailto_url", "mailto:%s%saudit@example.invalid?subject=x&body=y" % (CONTACT_EMAIL, sep)), "V19-03")
            for sep in (",", ";", "%2C", "%3b", "%252C"))),
        ("V19-03 hyphen / underscore e-mail-only wording in a public Issue URL is rejected", all(
            _guard_case(lambda d, t=t: d["slices"][zero_id].__setitem__(
                "issue_url", ISSUE_BASE + "?template=x&body=" + t), "V18-04") for t in ("E-mail--Only", "e_mail_only", "E%2520-%2520mail%2520only"))),
        ("V20-05 totals / catalog_totals slices=34, missing slices, skus!=5 or preview_rows_total!=346 is rejected",
         all(_guard_case(lambda d, k=k, t=t: d.__setitem__(k, t), "V20-05") for k in TOTALS_KEYS for t in (
             dict(EMBEDDED["totals"], slices=34), {"preview_rows_total": EMBEDDED["totals"]["preview_rows_total"]},
             dict(EMBEDDED["totals"], skus=6), dict(EMBEDDED["totals"], preview_rows_total=345),
             dict(EMBEDDED["totals"], slices="33"), [])) and
         not verify_slices_doc(dict(_zero_stock_doc(), totals=dict(EMBEDDED["totals"])))["errors"]),
        ("V20-05 full catalog document needs totals.slices == len(slices) == 33", all(_full_doc_errors(m) for m in (
            lambda d: None, lambda d: d.__setitem__("totals", {"preview_rows_total": 0}),
            lambda d: d["slices"].__setitem__("extra:slice", dict(next(iter(d["slices"].values())), id="extra:slice")),
            lambda d: d.__setitem__("catalog_totals", {"slices": 34, "preview_rows_total": 0})))),
        ("V22-04 33-slice document with only catalog_totals (no totals object) is rejected", all(
            _full_doc_errors(m, "V22-04") for m in (
                lambda d: d.__setitem__("catalog_totals", dict(EMBEDDED["totals"])),
                lambda d: d.__setitem__("totals", [dict(EMBEDDED["totals"])])))),
        ("V22-01 / V23-01 first22A nested-link split and `Pay [**50**](...)` are rejected", all(
            text_case(t, "V22-01") for t in ("[%s](https://x.test/a(b(c)))%s" % (half, half),
                                              "Pay [**50**](https://x.test/a(b))", "Pay [5](%s)0" % nested_url(5),
                                              "See [docs](https://x.test/0x%s) now" % ("ab" * 20))) and
         any(e.startswith("V22-01 quote URL") for e in audit_quote(hidden_quote))),
        ("V22-01 / V23-01 8 token contracts split across nested links are rejected",
         all(text_case("Token: " + _split_contract(r["contract_address"]), "V22-01") for r in RAILS)),
        ("V23-01 link targets nest up to 16 parentheses; 17 fails closed",
         not verify_slices_doc(dict(_zero_stock_doc(), note="See [docs](%s) now" % nested_url(16)))["errors"] and
         text_case("See [docs](%s) now" % nested_url(17), "V23-01")),
        ("V23-06 numeric / hex HTML character references are rejected even between spaces", all(
            text_case("Pay %s now" % ref, "V23-06") for ref in ("&#48;", " &#x30; ", "&#X4A", "&amp;#48;",
                                                                "%26%2348%3B"))),
        ("strict JSON rejects NaN and duplicate keys", _rejects('{"a": NaN}') and _rejects('{"a": 1, "a": 2}')),
        ("zero network imports", network_imports(source) == []),
    ] + _v32_checks()
    return [(name, bool(ok)) for name, ok in checks]


SELF_TEST_TARGET_CSVS = {
    "b2b-verified-coverage.csv": "domain,in_ats_pool\nacme.co.uk,true\nbeta.com,true\n",
    "ats-snapshot-25-sample.csv": "company_domain\ngamma.io\n", "ads-radar-25-sample.csv": "target_domain\nbeta.com\n",
    POLY_CSV: "wallet,user_name\n0x9b3d...7422,sample_trader_01\n"}


def _v32_checks():
    """V32-03 / V32-04 / V33-01 / V27-02 + v0.9.2..v0.7.0 / 29-Gist pointers against a synthetic, self-pinned samples dir."""
    sid = "b2b-intent-25:quadrant:dual_blitzscaler"
    out = []

    def case(name, fn):
        try:
            out.append((name, bool(fn())))
        except Exception as exc:  # noqa: BLE001 - every failure must surface as a failed check
            out.append(("%s (%s: %s)" % (name, type(exc).__name__, exc), False))

    with tempfile.TemporaryDirectory() as tmp:
        for name, body in SELF_TEST_TARGET_CSVS.items():
            with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                fh.write(body)
        pins = dict((n, {"sha256": sha256_hex(b.encode("utf-8"))}) for n, b in SELF_TEST_TARGET_CSVS.items())
        cat = load_target_catalog(tmp, pins)

        def ask(text, channel="email", rail=None):
            d, w = read_match_inputs(text)
            m = match_targets(cat, d, w)
            q = compose(sid, rail, channel, m)
            return q, audit_any(q, tuple(d))

        miss, miss_errs = ask("unknownxyz.example")
        mix, mix_errs = ask("https://jobs.acme.co.uk/x, unknownxyz.example")
        body = _url_text(mix["url"]).split("\n")
        case("V32-04 / V33-01 pure-miss + mixed --targets -> custom_harvest / no_pay / QUOTE_ONLY, zero rail / amount", lambda: (
            not miss_errs and not mix_errs and
            all((x["fulfillment"]["fulfillment_mode"], x["no_pay"], x["stock_status"]) ==
                ("custom_harvest", True, "custom_live_harvest") and x["rail"] is None and x["amount_due"] is None and
                x["payment_instruction"] is None and QUOTE_ONLY_MARKER in _url_text(x["url"]) and
                not _AMOUNT_RE.search(_url_text(x["url"])) and "$" not in _url_text(x["url"]) for x in (miss, mix))))
        case("V32-03 one Target line per matched domain; misses are Custom harvest target lines", lambda: (
            [x for x in body if x.startswith(TARGET_LINE_PREFIX)] == ["Target: acme.co.uk"] and
            CUSTOM_LINE_PREFIX + "unknownxyz.example" in body))
        pub, pub_errs = ask("acme.co.uk,unknownxyz.example", "issue")
        case("V10-03 public Issue scope request: counts only, no sku price option, zero target names", lambda: (
            not pub_errs and "acme.co.uk" not in _url_text(pub["url"]) and
            "unknownxyz" not in _url_text(pub["url"]) and "sku=" not in pub["url"]))
        hit, hit_errs = ask("acme.co.uk,beta.com,gamma.io", rail="base-usdc")
        case("V32-04 pure all-matched list stays in_stock with exactly one salted amount", lambda: (
            not hit_errs and (hit["fulfillment"]["fulfillment_mode"], hit["no_pay"]) == ("in_stock", False) and
            QUOTE_ONLY_MARKER not in _url_text(hit["url"]) and
            _AMOUNT_RE.findall(_url_text(hit["url"])) == [hit["amount_due"]] and
            [x for x in _url_text(hit["url"]).split("\n") if x.startswith(TARGET_LINE_PREFIX)] ==
            ["Target: acme.co.uk", "Target: beta.com", "Target: gamma.io"]))
        wal, wal_errs = ask("beta.com 0x9b3d%s7422 0x%s" % ("ab" * 16, "cd" * 20))
        case("V27-02 mixed domains + wallets: unmatched wallet forces no_pay, zero wallet strings", lambda: (
            not wal_errs and wal["fulfillment"]["unmatched_wallets"] == 1 and wal["no_pay"] is True and
            "9b3d" not in canonical_dumps(wal) and "cdcdcd" not in canonical_dumps(wal)))
        case("scope request audit rejects an amount / price / instruction / wallet / in_stock flag", lambda: all(
            audit_scope_request(x, ("unknownxyz.example",)) for x in (
                dict(mix, url=mix["url"] + _enc("\nsend exactly 59.001234 USDC")),
                dict(mix, url=mix["url"] + _enc("\nPrice: $59")),
                dict(mix, url=mix["url"] + _enc("\nPayment instruction: later")),
                dict(mix, url=mix["url"] + _enc("\n0x" + "ab" * 20)),
                dict(mix, url=mix["url"] + _enc("\nTarget: unknownxyz.example")),
                dict(mix, fulfillment=dict(mix["fulfillment"], fulfillment_mode="in_stock")),
                dict(mix, rail={"key": "base-usdc"}))))
        case("priced quote without --rail and tampered / missing samples fail closed", lambda: (
            _raises_cli(lambda: ask("acme.co.uk")) and
            _raises_cli(lambda: load_target_catalog(tmp, dict(pins, **{POLY_CSV: {"sha256": "0" * 64}}))) and
            _raises_cli(lambda: load_target_catalog(os.path.join(tmp, "missing"), pins)) and
            _raises_cli(lambda: read_match_inputs("hello world"))))
    links = live_links()
    text = "\n".join(live_link_lines() + [build_parser().format_help()])
    case("live GitHub Release v0.9.2..v0.7.0 and 29 Public Gists #1-#29 (incl. #28), zero wallet strings", lambda: (
        [r["release"] for r in links["releases"]] == ["v0.9.2", "v0.9.1", "v0.9.0", "v0.8.0", "v0.7.0"] and
        BUYER_BUNDLE["bytes"] == 181066 and
        BUYER_BUNDLE["sha256"] == "bb45f0973184c730d3adb0a315cbaed7f8c6972ee05f43b6948195bcfb9e59d2" and
        [g["number"] for g in links["public_gists"]] == list(range(1, 30)) and
        PUBLIC_GISTS[27]["gist_id"] == "ebbf3b098746075e102499a4ccdc883e" and
        all(g["url"] in text for g in PUBLIC_GISTS) and BUYER_BUNDLE["release_url"] in text and
        not _B58_RUN_RE.search(strip_pinned_gists(text)) and not _EVM_ADDR_RE.search(text)))
    return out


def _raises_cli(fn):
    try:
        fn()
    except CliError:
        return True
    return False


def _rejects(text):
    try:
        strict_json_loads(text)
    except ValueError:
        return True
    return False


# ---------------------------------------------------------------- CLI

def build_parser():
    p = argparse.ArgumentParser(prog="quote_and_verify.py",
                                description="Offline polyedge-audit sample verifier and stablecoin quote composer.",
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog="Related: `python3 scripts/match_my_targets.py --help` checks your own domains "
                                       "or Polymarket filters\nagainst the same catalog offline before you quote.\n\n" +
                                       "\n".join(live_link_lines()))
    p.add_argument("--self-test", action="store_true", help="run the built-in offline self-test and exit")
    p.add_argument("--version", action="version", version="%(prog)s " + TOOL_VERSION + " (snapshot " +
                   SNAPSHOT_UTC + ")")
    sub = p.add_subparsers(dest="command")
    ls = sub.add_parser("list-slices", help="tabular summary of all SKUs and slices")
    ls.add_argument("--sku", help="only this SKU (e.g. POLY-AUDIT-50)")
    ls.add_argument("--json", action="store_true")
    vl = sub.add_parser("verify-local", help="verify local sample CSVs and/or sample-slices.json")
    vl.add_argument("--samples-dir", help="directory holding the public sample CSVs")
    vl.add_argument("--slices-json", help="path to sample-slices.json")
    vl.add_argument("--json", action="store_true")
    q = sub.add_parser("quote", help="compose a deterministic single-amount stablecoin quote request")
    q.add_argument("--slice", required=True, help="slice id from list-slices (a #checkout= hash also works)")
    q.add_argument("--rail", help="one of: %s (required for a priced quote; ignored for a no-pay custom harvest)"
                   % ", ".join(r["key"] for r in RAILS))
    q.add_argument("--channel", required=True, choices=CHANNELS,
                   help="issue = public GitHub Issue thread reply; email = private email reply")
    q.add_argument("--targets", help="comma-separated domains/URLs and/or 0x wallets, e.g. stripe.com,unknownxyz.example")
    q.add_argument("--match-file", help="local .txt/.csv/.jsonl of target domains/URLs and/or 0x wallets")
    q.add_argument("--samples-dir", help="directory holding the pinned public sample CSVs (default: auto-discover)")
    q.add_argument("--json", action="store_true")
    return p


def render_scope_request(q):
    fill = q["fulfillment"]
    chan = ("public GitHub Issue (world-readable thread reply)" if q["channel"] == "issue"
            else "private email to %s (private email reply)" % CONTACT_EMAIL)
    lines = ["quote_and_verify.py quote (offline: nothing was sent)",
             "Slice:    %s \u2014 %s" % (q["slice"], q["label"]),
             "SKU:      %s" % q["sku"],
             "Stock:    " + q["stock_line"][len("Stock: "):],
             "Fulfillment: %s (no_pay=%s, matched=%d, unmatched=%d)" % (
                 fill["fulfillment_mode"], fill["no_pay"], fill["matched_count"], fill["unmatched_count"]),
             "Ticket:   %s   Scope ref: %s" % (q["ticket_request_id"], q["quote_ref"]),
             "Channel:  " + chan, "",
             "NO PAYMENT: quote-first custom live harvest scope request with zero payment instructions (V32-04).", "",
             ("Open this prefilled public GitHub Issue (review it before submitting):" if q["channel"] == "issue" else
              "Open this prefilled mailto URL in your mail client (this script never sends mail):"), q["url"], ""]
    return "\n".join(lines + live_link_lines()) + "\n"


def render_quote(q):
    if q.get("no_pay"):
        return render_scope_request(q)
    rail = q["rail"]
    chan = ("public GitHub Issue (world-readable thread reply)" if q["channel"] == "issue"
            else "private email to %s (private email reply)" % CONTACT_EMAIL)
    lines = [
        "quote_and_verify.py quote (offline: nothing was sent)",
        "Slice:    %s \u2014 %s" % (q["slice"], q["label"]),
        "SKU:      %s ($%d flat)" % (q["sku"], q["price_usd"]),
        "Stock:    " + q["stock_line"][len("Stock: "):],
        "Preview rows SHA-256: " + q["preview_rows_sha256"],
        "Ticket:   %s   Quote ref: %s" % (q["ticket_request_id"], q["quote_ref"]),
        "Rail:     %s %s on %s; official token contract %s" % (rail["key"], rail["asset"], rail["chain_label"],
                                                               rail["contract_address"]),
        "Channel:  " + chan,
        "",
        "PAYMENT INSTRUCTION (single exact amount):",
        "  " + q["payment_instruction"],
        "",
    ]
    if q["channel"] == "issue":
        lines += ["Open this prefilled public GitHub Issue (review it before submitting):", q["url"], "",
                  "Want a private reply instead? Re-run with --channel email."]
    else:
        lines += ["Open this prefilled mailto URL in your mail client (this script never sends mail):", q["url"]]
    if q["fulfillment"]["matched_count"] or q["fulfillment"]["matched_wallets"]:
        lines += ["", "Fulfillment: in_stock (no_pay=False, matched=%d, unmatched=0)" % q["fulfillment"]["matched_count"]]
    return "\n".join(lines + [""] + live_link_lines()) + "\n"


def _emit_json(obj):
    sys.stdout.write(json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.self_test:
            results = self_test()
            for name, ok in results:
                sys.stdout.write("%s  %s\n" % ("PASS" if ok else "FAIL", name))
            passed = sum(1 for _n, ok in results if ok)
            sys.stdout.write("self-test: %d/%d checks passed\n" % (passed, len(results)))
            return 0 if passed == len(results) else 2
        if args.command == "list-slices":
            rows = list_slices(args.sku)
            if args.json:
                _emit_json({"snapshot_utc": SNAPSHOT_UTC, "skus": SKUS, "slices": rows,
                            "rails": [r["key"] for r in RAILS]})
            else:
                sys.stdout.write(render_slice_table(rows, args.sku))
            return 0
        if args.command == "verify-local":
            rep = verify_local(args.samples_dir, args.slices_json)
            if args.json:
                _emit_json(rep)
            else:
                sys.stdout.write(render_verify(rep))
            return 0 if rep["status"] == "VERIFIED" else 2
        if args.command == "quote":
            match, names = None, ()
            if args.targets or args.match_file:
                domains, wallets = read_match_inputs(args.targets, args.match_file)
                catalog = load_target_catalog(args.samples_dir or discover_inputs()[0])
                match, names = match_targets(catalog, domains, wallets), tuple(domains)
            q = compose(args.slice, args.rail, args.channel, match)
            errs = audit_any(q, names)
            if errs:
                raise CliError("COMPLIANCE", "; ".join(errs), 2)
            if args.json:
                _emit_json(q)
            else:
                sys.stdout.write(render_quote(q))
            return 0
        build_parser().print_help()
        return 1
    except CliError as exc:
        sys.stderr.write("error: %s\n" % exc)
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
