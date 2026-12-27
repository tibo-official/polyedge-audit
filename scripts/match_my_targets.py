#!/usr/bin/env python3
"""match_my_targets.py - 100% offline target-overlap matcher and quote composer for polyedge-audit cloners.

    python3 -B scripts/match_my_targets.py match-domains --targets stripe.com,vercel.com [--match-file FILE]
    python3 -B scripts/match_my_targets.py match-polymarket [--sector SECTOR] [--max-latency-ms {500,1000,2000}]
                                                            [--negrisk-only]
    common options: [--rail RAIL] [--cohort-salt SALT] [--json] [--emit-order-json PATH]
    python3 -B scripts/match_my_targets.py --self-test

Python 3.9+ stdlib only, zero network imports: your targets never leave this machine. The tool prints two optional
quote links: a private mailto (single recipient, subject/body only) that carries your matched targets, and a public
GitHub Issue link that carries ONLY the target count and a salted SHA-256 cohort hash - never a target name.
Companion tool: scripts/quote_and_verify.py re-verifies the published sample CSVs and quotes any single slice.
V32-04: any unmatched target (mixed hit+miss lists and 0x wallets in --match-file included) makes the whole ask a
quote-first custom live harvest (fulfillment_mode=custom_harvest, no_pay=true) with zero payment instructions.
V32-03: private mailto bodies carry one `Target: <domain>` line per matched domain and zero wallet addresses (V27-02).
Live downloads: GitHub Release v0.9.1 buyer quickstart bundle (polyedge_buyer_quickstart_bundle_v0.9.1.tar.gz) next to
the v0.7.0 free demo bundle, plus 27 live Public Gists (#1-#27). --emit-order-json keeps the 18-key
polyedge-audit-order-request/v1 allowlist and the v0.7.0 demo pin.
"""
from __future__ import annotations

import argparse
import ast
import errno
import hashlib
import html
import json
import os
import re
import secrets
import stat
import sys
import urllib.parse
from pathlib import Path

TOOL_VERSION = "1.2.0"
REPORT_SCHEMA = "polyedge-audit-target-match/v1"
COHORT_SCHEMA = "polyedge-audit-cohort/v1"
MICRO = 1000000
SALT_MODULUS = 9999
MAX_SALT_NONCE = 64
MAX_TARGETS = 5000
MAX_FILE_BYTES = 4 * 1024 * 1024
MAILTO_LIST_CAP = 40
TOP_ROWS = 10
LATENCIES = (500, 1000, 2000)
DEFAULT_RAIL = "base-usdc"
EXPECTED_SLICES, EXPECTED_SKUS, EXPECTED_PREVIEW_ROWS, EXPECTED_RAILS = 33, 5, 346, 8
ISSUE_TITLE_PREFIX = "[Sample & Quote]: "
LIVE_HARVEST = "custom live harvest"
# Why: V10-03 / V13-02 - the public Issue promises a public thread reply and never a private / email-only one; the
# mailto promises a private email reply and never a public thread. Each URL carries exactly one channel.
ISSUE_REPLY = ("Reply channel: public GitHub Issue. The quote reply will be posted on this public GitHub Issue "
               "thread, visible to anyone.")
ISSUE_SAFETY = ("Public thread: never paste private keys, seed phrases, wallet connections or confidential target "
                "lists here.")
EMAIL_REPLY = ("Reply channel: private email. Please send the quote by private email reply only; no GitHub account "
               "or handle needed.")
ISSUE_PARAMS = ("template", "title", "targets")
ISSUE_FORBIDDEN = ("mailto", "@", "e-mail", "private email", "email only", "email reply", "reply by email",
                   "private quote", "private reply", "private custom cohort")
ISSUE_URL_FORBIDDEN_WORDING = ("reply by email only", "private email reply only", "private custom cohort quote",
                               "email only", "reply channel private email", "no github account or handle needed")
LIVE_HARVEST_FORBIDDEN = ("live stock", "instant", "exact match", "in stock")
# Why: V19-03 - a mailto may carry exactly one recipient and only these query keys; cc / bcc / to / reply-to / from /
# sender (or anything else) could silently copy the buyer's target list to a third party.
MAILTO_ALLOWED_KEYS = ("subject", "body")
DECODE_PASSES = 3
MD_LINK_MAX_DEPTH = 16
NETWORK_MODULES = ('socket', 'ssl', 'http', 'urllib.request', 'urllib.error', 'urllib.response', 'ftplib', 'smtplib', 'poplib', 'imaplib', 'telnetlib', 'nntplib', 'xmlrpc', 'asyncio', 'subprocess', 'webbrowser', 'requests', 'urllib3', 'httpx', 'aiohttp', 'selectors', 'multiprocessing', 'ctypes', 'importlib', 'socketserver', 'wsgiref', 'email.mime', 'smtpd')
TARGET_LINE_PREFIX = "Target: "
CUSTOM_LINE_PREFIX = "Custom harvest target: "
MATCHED_LINE_PREFIX = "Matched: "
# Why: these lines carry buyer target names (digits allowed), so amount scans skip them like Target lines.
TARGET_BEARING_PREFIXES = (TARGET_LINE_PREFIX, CUSTOM_LINE_PREFIX, MATCHED_LINE_PREFIX)
NO_PAY_FORBIDDEN = ("payment instruction", "send exactly", "settlement network", "receive address", "single transfer")
COMPANION_TOOL = "scripts/quote_and_verify.py"
TOTALS_KEYS = ("b2b_domains", "poly_audit_sample_rows", "poly_preview_profiles", "poly_verified_conserved_wallets",
               "preview_rows_total", "rails", "skus", "slices")
ORDER_SCHEMA = "polyedge-audit-order-request/v1"
ORDER_SAMPLE_CAP = 25
ORDER_KEYS = ("cohort_sha256", "free_demo_bundle_release_v070", "in_stock_or_custom_no_pay", "matched_domain_count",
              "matched_domains_sample", "mode", "price_usd", "private_email_mailto_url", "public_github_issue_url",
              "recommended_scope_label", "recommended_sku", "recommended_slice", "schema", "snapshot_utc",
              "target_count", "ticket", "tool_version", "wallet_address_count")
DEMO_BUNDLE = {"release": "v0.7.0", "archive": "polyedge_demo_preview_bundle_v0.7.0.tar.gz", "bytes": 4660,
               "sha256": "2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17",
               "download_url": "https://github.com/tibo-official/polyedge-audit/releases/download/v0.7.0/"
                               "polyedge_demo_preview_bundle_v0.7.0.tar.gz"}
DEMO_RELEASE_URL = "https://github.com/tibo-official/polyedge-audit/releases/tag/v0.7.0"
# Why: every order-request/v1 parser allowlists exactly 18 top-level keys and a 5-key v0.7.0 demo object, so the
# v0.9.1 release and the Gists are surfaced only in stdout / --json / --help and never nested into the order JSON.
ORDER_DEMO_KEYS = ("archive", "bytes", "download_url", "release", "sha256")
BUYER_BUNDLE = {"release": "v0.9.1", "archive": "polyedge_buyer_quickstart_bundle_v0.9.1.tar.gz", "bytes": 127729,
                "sha256": "6a5d0fb4031da1e12291c52a9939bbc3a4fbb2d620691fe70d9b10d73cb3ef10",
                "release_url": "https://github.com/tibo-official/polyedge-audit/releases/tag/v0.9.1",
                "download_url": "https://github.com/tibo-official/polyedge-audit/releases/download/v0.9.1/"
                                "polyedge_buyer_quickstart_bundle_v0.9.1.tar.gz"}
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
    (27, "5d454b849bafbf9b9c7ac9c79f5f1841", "inspect_and_order_from_v090_release.py", "Release v0.9.0 cliff bundle inspector and order CLI"))
PUBLIC_GISTS = tuple({"number": n, "gist_id": g, "short_id": g[:8], "filename": f, "title": t,
                      "url": "https://gist.github.com/tibo-official/" + g} for n, g, f, t in GIST_ROWS)
ORDER_NO_PAY = ("Payment: none with this request. No wallet connection, address or transfer is needed; the desk "
                "replies with a confirmed quote first.")
FULFILL_NO_PAY_LINE = ("Fulfillment: custom_harvest (no_pay=true). This whole ask is a quote-first custom live harvest; "
                       "the desk confirms the scope and the deliverable row count (it can be 0) before any quote.")

_LABEL_RE = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_SCHEME_RE = re.compile(r"[a-z][a-z0-9+.-]*://")
_AUTHORITY_END_RE = re.compile(r"[/?#\\]")
_PORT_RE = re.compile(r"[0-9]{1,5}")
# Why: V23-04 - IDNA treats these as label separators, so they are folded to '.' before any trailing-dot handling.
_DOT_EQUIVALENTS = ("\u3002", "\uff0e", "\uff61")
_SALT_RE = re.compile(r"[A-Za-z0-9]{1,16}(?:-[A-Za-z0-9]{1,16}){0,7}")
_E_MAIL_RE = re.compile(r"(?<![a-z0-9])e[\s_-]+mail(?![a-z0-9])", re.IGNORECASE)
_EMAIL_ONLY_RE = re.compile(r"\be-?mail\b[^.\n]{0,40}\bonly\b|\bonly\b[^.\n]{0,24}\bby\s+(?:private\s+)?e-?mail\b",
                            re.IGNORECASE)
_PUBLIC_REPLY_RE = re.compile(r"public\s+github\s+issue|issue\s+thread|github\.com/", re.IGNORECASE)
_AMOUNT_RE = re.compile(r"(?<![0-9.])[0-9]+\.[0-9]{6}(?![0-9])")
_NUM = r"[0-9]+(?:[.,][0-9]+)*"
# Why: V18-01 - "or 59 USDT" / "USDC 59.5" / "$58" next to the salted amount would give the buyer two prices.
_ASSET_AMOUNT_RE = re.compile(r"(?<![\w.,])(%s)[ \t\u00a0]*(?:USDC|USDT|USD|dollars?)\b|"
                              r"\b(?:USDC|USDT|USD)[ \t\u00a0]*(%s)(?![\w.,])" % (_NUM, _NUM), re.IGNORECASE)
_DOLLAR_AMOUNT_RE = re.compile(r"\$[ \t\u00a0]*(%s)(?![\w.,])" % _NUM)
_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_EVM_ADDR_RE = re.compile(r"(?<![0-9a-fA-Fx])0x[0-9a-fA-F]{40}(?![0-9a-fA-F])")
_TRON_ADDR_RE = re.compile(r"(?<![%s])T[%s]{33}(?![%s])" % (_B58, _B58, _B58))
# Why: V20-04 - a Solana pubkey may be hex-looking; the alnum boundary keeps 64-hex digests from sub-matching.
_SOL_ADDR_RE = re.compile(r"(?<![0-9A-Za-z])[%s]{32,44}(?![0-9A-Za-z])" % _B58)
# Why: V20-03 - `**59** USDT` hides integers from the amount regexes until Markdown emphasis is stripped.
_MD_EMPHASIS_RE = re.compile(r"[*_~`]+")
_HTML_ENTITY_RE = re.compile(r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);")
# Why: V23-06 - html.unescape decodes `&#54` / `&#x36` without ';', so numeric references fail closed unconditionally.
_NUMERIC_ENTITY_RE = re.compile(r"&#(?:[0-9]|[xX][0-9a-fA-F])")
_PCT_ESCAPE_RE = re.compile(r"%[0-9A-Fa-f]{2}")

EMBEDDED_SHA256 = "d1c688dd5fcb6f3385cdd5d786147f97321e84a742ea4b4988d069e847048936"
EMBEDDED_JSON = r"""{"ads_sample":{"anthropic.com":{"formats":{"VIDEO":2},
"last_shown_utc":"2026-12-02T07:52:43Z","rows":2},
"cloudflare.com":{"formats":{"TEXT":2},
"last_shown_utc":"2026-12-25T08:50:28Z","rows":2},
"datadoghq.com":{"formats":{"TEXT":2},
"last_shown_utc":"2026-12-25T08:57:37Z","rows":2},
"figma.com":{"formats":{"TEXT":2},
"last_shown_utc":"2026-12-25T08:07:06Z","rows":2},
"linear.app":{"formats":{"TEXT":2},
"last_shown_utc":"2026-12-25T07:06:29Z","rows":2},
"notion.so":{"formats":{"TEXT":2},
"last_shown_utc":"2026-05-01T14:00:28Z","rows":2},
"openai.com":{"formats":{"TEXT":2},
"last_shown_utc":"2026-12-25T09:01:13Z","rows":2},
"shopify.com":{"formats":{"VIDEO":2},
"last_shown_utc":"2026-12-25T09:06:12Z","rows":2},
"stripe.com":{"formats":{"TEXT":1,"VIDEO":1},
"last_shown_utc":"2026-12-25T08:53:55Z","rows":2},
"vercel.com":{"formats":{"TEXT":2},
"last_shown_utc":"2026-12-25T08:16:28Z","rows":2}},
"ats_sample":{"anthropic.com":{"rows":2,"titles":["Account Executive, AI Native","Account Executive, Beneficial Deployments"]},
"cloudflare.com":{"rows":2,"titles":["Account Executive, Commercial","Account Executive - Digital Natives and Startups, Belgium & Luxembourg"]},
"datadoghq.com":{"rows":2,"titles":["AI Research Engineer - Datadog AI Research","AI Research Scientist - Datadog AI Research"]},
"figma.com":{"rows":2,"titles":["Account Executive, Emerging Enterprise","Account Executive, Enterprise"]},
"linear.app":{"rows":2,"titles":["Senior / Staff Fullstack Engineer"]},
"palantir.com":{"rows":2,"titles":["Administrative Business Partner"]},
"ramp.com":{"rows":2,"titles":["Paid Growth Lead, International","Organic Growth Lead, International"]},
"stripe.com":{"rows":2,"titles":["Account Executive, AI Sales"]},
"vanta.com":{"rows":2,"titles":["Senior Solutions Engineer, AI Security (EMEA)"]},
"vercel.com":{"rows":2,"titles":["Account Executive, Commercial","Account Executive, Majors"]}},
"b2b":{"columns":["domain","ats_platform","ats_binding_method","open_roles","remote_roles","ads_probed","ads_active","ads_creatives","gtm_quadrant"],"rows":[["1password.com","ashby","website_board_link",61,61,1,1,40,"dual_blitzscaler"],
["99minutos.com","","",0,0,1,0,0,"quiet_verified"],
["a16zcrypto.com","","",0,0,1,0,0,"quiet_verified"],
["aave.com","","",0,0,1,0,0,"quiet_verified"],
["abacum.ai","ashby","website_board_link",16,16,1,1,47,"dual_blitzscaler"],
["abundant.ai","ashby","website_board_link",6,0,1,0,0,"stealth_hiring_zero_ads"],
["adalat.ai","","",0,0,1,0,0,"quiet_verified"],
["adaptyvbio.com","ashby","website_board_link",44,3,1,0,0,"stealth_hiring_zero_ads"],
["advantageclub.co","","",0,0,1,0,0,"quiet_verified"],
["adyen.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["aellaapp.com","","",0,0,1,0,0,"quiet_verified"],
["afriexapp.com","","",0,0,1,0,0,"quiet_verified"],
["afterquery.com","ashby","website_board_link",41,1,1,1,21,"dual_blitzscaler"],
["agendapro.com","","",0,0,1,1,16,"paid_ads_no_ats"],
["agentmail.to","ashby","website_board_link",8,1,1,1,14,"dual_blitzscaler"],
["aiosmedical.notion.site","","",0,0,1,0,0,"quiet_verified"],
["aiprise.com","ashby","website_board_link",16,4,1,1,8,"dual_blitzscaler"],
["airbnb.com","greenhouse","job_url_domain",198,11,0,0,0,"hiring_ads_unprobed"],
["airbyte.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["airtable.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["ajaib.co.id","","",0,0,1,0,0,"quiet_verified"],
["akidolabs.com","greenhouse","website_board_link",30,3,1,0,0,"stealth_hiring_zero_ads"],
["alaan.com","","",0,0,1,1,5,"paid_ads_no_ats"],
["alchemy.com","ashby","website_board_link",14,14,1,1,24,"dual_blitzscaler"],
["alephee.com","","",0,0,1,0,0,"quiet_verified"],
["algolia.com","greenhouse","website_board_link",22,7,1,1,40,"dual_blitzscaler"],
["allium.so","ashby","website_board_link",9,4,1,1,2,"dual_blitzscaler"],
["alokai.com","","",0,0,1,1,6,"paid_ads_no_ats"],
["alpaca.markets","greenhouse","website_board_link",72,69,1,1,8,"dual_blitzscaler"],
["alteryx.com","workday","website_board_link",40,12,0,0,0,"hiring_ads_unprobed"],
["amberdata.io","","",0,0,1,1,3,"paid_ads_no_ats"],
["ambient.ai","","",0,0,1,1,9,"paid_ads_no_ats"],
["ambition.com","","",0,0,1,0,0,"quiet_verified"],
["amboras.com","ashby","website_board_link",1,0,0,0,0,"hiring_ads_unprobed"],
["amenli.com","","",0,0,1,1,1,"paid_ads_no_ats"],
["amplitude.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["anakin.io","","",0,0,1,1,3,"paid_ads_no_ats"],
["anchorage.com","lever","website_board_link",9,9,1,1,20,"dual_blitzscaler"],
["anglehealth.com","ashby","website_board_link",1,1,1,1,3,"dual_blitzscaler"],
["animahealth.com","ashby","website_board_link",7,6,0,0,0,"hiring_ads_unprobed"],
["anjuna.io","","",0,0,1,1,10,"paid_ads_no_ats"],
["anthropic.com","greenhouse","website_board_link",736,62,1,1,7,"dual_blitzscaler"],
["anyscale.com","","",0,0,1,1,18,"paid_ads_no_ats"],
["aon3d.com","greenhouse","website_board_link",5,0,0,0,0,"hiring_ads_unprobed"],
["apollo.io","ashby","website_board_link",28,28,1,1,40,"dual_blitzscaler"],
["apollographql.com","ashby","website_script_json_url",9,9,1,1,16,"dual_blitzscaler"],
["aptoslabs.com","greenhouse","website_board_link",7,2,1,0,0,"stealth_hiring_zero_ads"],
["archil.com","ashby","website_board_link",2,0,1,0,0,"stealth_hiring_zero_ads"],
["argalabs.com","ashby","website_board_link",1,0,1,0,0,"stealth_hiring_zero_ads"],
["argon-ai.com","ashby","website_board_link",4,0,1,0,0,"stealth_hiring_zero_ads"],
["arini.ai","ashby","website_board_link",3,0,1,1,19,"dual_blitzscaler"],
["arintra.com","","",0,0,1,1,6,"paid_ads_no_ats"],
["arketa.com","ashby","website_board_link",10,10,1,1,40,"dual_blitzscaler"],
["arkhamintelligence.com","","",0,0,1,0,0,"quiet_verified"],
["arqfinance.com","ashby","website_board_link",41,41,1,1,4,"dual_blitzscaler"],
["artemis.xyz","","",0,0,1,0,0,"quiet_verified"],
["artie.com","ashby","first_party_job_id_url",4,0,0,0,0,"hiring_ads_unprobed"],
["artisan.co","","",0,0,1,1,23,"paid_ads_no_ats"],
["asana.com","greenhouse","job_url_domain",117,5,1,1,40,"dual_blitzscaler"],
["ashbyhq.com","ashby","job_url_domain",57,57,1,1,40,"dual_blitzscaler"],
["aspireapp.com","","",0,0,1,1,4,"paid_ads_no_ats"],
["aspora.com","","",0,0,1,1,1,"paid_ads_no_ats"],
["assembly.com","ashby","website_board_link",4,1,0,0,0,"hiring_ads_unprobed"],
["assemblyai.com","greenhouse","website_board_link",22,0,1,1,95,"dual_blitzscaler"],
["astranis.com","greenhouse","website_board_link",143,1,0,0,0,"hiring_ads_unprobed"],
["astromecha.co","ashby","website_board_link",50,2,0,0,0,"hiring_ads_unprobed"],
["athelas.com","","",0,0,1,1,31,"paid_ads_no_ats"],
["atob.com","ashby","website_board_link",9,5,1,1,7,"dual_blitzscaler"],
["atomic.industries","","",0,0,1,0,0,"quiet_verified"],
["atomicvest.com","","",0,0,1,1,3,"paid_ads_no_ats"],
["atratopago.com","","",0,0,1,0,0,"quiet_verified"],
["aurelian.com","","",0,0,1,1,6,"paid_ads_no_ats"],
["authzed.com","ashby","website_board_link",5,5,1,1,12,"dual_blitzscaler"],
["avalabs.org","","",0,0,1,0,0,"quiet_verified"],
["avallon.ai","ashby","website_board_link",7,0,1,1,1,"dual_blitzscaler"],
["avoca.ai","ashby","website_board_link",8,2,1,1,43,"dual_blitzscaler"],
["awesomic.com","","",0,0,1,1,23,"paid_ads_no_ats"],
["axle.insure","ashby","website_board_link",5,0,0,0,0,"hiring_ads_unprobed"],
["axlehealth.com","ashby","website_board_link",6,0,0,0,0,"hiring_ads_unprobed"],
["axonius.com","greenhouse","job_url_domain",18,5,0,0,0,"hiring_ads_unprobed"],
["azuro.org","","",0,0,1,0,0,"quiet_verified"],
["backblaze.com","greenhouse","website_board_link",30,30,0,0,0,"hiring_ads_unprobed"],
["bankjoy.com","","",0,0,1,1,13,"paid_ads_no_ats"],
["baseten.co","ashby","website_board_link",118,116,1,1,40,"dual_blitzscaler"],
["baubap.com","","",0,0,1,0,0,"quiet_verified"],
["bego.ai","","",0,0,1,0,0,"quiet_verified"],
["belvo.com","ashby","website_board_link",2,1,1,0,0,"stealth_hiring_zero_ads"],
["benchling.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["benepass.com","ashby","website_board_link",2,2,1,0,0,"stealth_hiring_zero_ads"],
["beparallel.com","ashby","website_board_link",20,10,1,0,0,"stealth_hiring_zero_ads"],
["bigid.com","greenhouse","job_url_domain",14,3,0,0,0,"hiring_ads_unprobed"],
["bik.ai","","",0,0,1,0,0,"quiet_verified"],
["bild.ai","ashby","website_redirect",5,0,1,0,0,"stealth_hiring_zero_ads"],
["biorender.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["bird.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["bitgo.com","greenhouse","website_board_link",50,3,1,1,40,"dual_blitzscaler"],
["bitmovin.com","greenhouse","job_url_domain",10,4,1,1,3,"dual_blitzscaler"],
["bitrise.io","","",0,0,1,1,29,"paid_ads_no_ats"],
["bitstack-app.com","ashby","website_board_link",2,2,1,0,0,"stealth_hiring_zero_ads"],
["blacksmith.sh","ashby","website_board_link",17,0,1,1,18,"dual_blitzscaler"],
["bland.ai","ashby","website_board_link",14,1,1,1,40,"dual_blitzscaler"],
["bland.com","","",0,0,1,0,0,"quiet_verified"],
["blee.com","ashby","website_board_link",8,8,1,1,21,"dual_blitzscaler"],
["blissway.com","ashby","website_board_link",9,6,1,0,0,"stealth_hiring_zero_ads"],
["blockdaemon.com","ashby","website_board_link",1,1,1,0,0,"stealth_hiring_zero_ads"],
["blockworks.co","","",0,0,1,0,0,"quiet_verified"],
["bloomtech.com","","",0,0,1,0,0,"quiet_verified"],
["bolna.ai","ashby","website_board_link",11,0,1,0,0,"stealth_hiring_zero_ads"],
["boostly.com","","",0,0,1,0,0,"quiet_verified"],
["bootloop.ai","ashby","website_redirect",1,0,1,1,3,"dual_blitzscaler"],
["borong.com","","",0,0,1,0,0,"quiet_verified"],
["braze.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["bretton.com","","",0,0,1,1,15,"paid_ads_no_ats"],
["brex.com","greenhouse","job_url_domain",283,0,1,1,40,"dual_blitzscaler"],
["broccoli.com","","",0,0,1,1,12,"paid_ads_no_ats"],
["browserbase.com","","",0,0,1,1,33,"paid_ads_no_ats"],
["buildkite.com","greenhouse","website_board_link",1,0,0,0,0,"hiring_ads_unprobed"],
["bukuwarung.com","","",0,0,1,0,0,"quiet_verified"],
["bulkmro.com","","",0,0,1,0,0,"quiet_verified"],
["bunkerhillhealth.com","ashby","website_board_link",7,1,1,0,0,"stealth_hiring_zero_ads"],
["business.stayflexi.com","","",0,0,1,0,0,"quiet_verified"],
["buypower.ng","","",0,0,1,0,0,"quiet_verified"],
["bymason.com","","",0,0,1,0,0,"quiet_verified"],
["cadence.com","workday","website_board_link",40,0,0,0,0,"hiring_ads_unprobed"],
["cambio.ai","ashby","website_board_link",8,8,1,0,0,"stealth_hiring_zero_ads"],
["cambly.com","ashby","website_board_link",8,8,0,0,0,"hiring_ads_unprobed"],
["campfire.ai","ashby","website_board_link",41,2,1,1,120,"dual_blitzscaler"],
["canarytechnologies.com","lever","website_board_link",11,4,1,1,12,"dual_blitzscaler"],
["candidhealth.com","ashby","website_board_link",26,3,0,0,0,"hiring_ads_unprobed"],
["canva.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["captivateiq.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["cardboard.ai","ashby","website_board_link",7,0,1,1,8,"dual_blitzscaler"],
["careerist.cc","","",0,0,1,0,0,"quiet_verified"],
["caremessage.org","ashby","website_board_link",3,3,1,0,0,"stealth_hiring_zero_ads"],
["carta.com","greenhouse","website_board_link",60,1,1,1,40,"dual_blitzscaler"],
["cartpanda.com","","",0,0,1,1,1,"paid_ads_no_ats"],
["cascading.ai","ashby","website_board_link",6,0,1,0,0,"stealth_hiring_zero_ads"],
["cashfree.com","","",0,0,1,0,0,"quiet_verified"],
["catonetworks.com","greenhouse","job_url_domain",107,0,0,0,0,"hiring_ads_unprobed"],
["celestia.org","","",0,0,1,0,0,"quiet_verified"],
["cerebras.ai","","",0,0,1,1,40,"paid_ads_no_ats"],
["chainalysis.com","","",0,0,1,1,24,"paid_ads_no_ats"],
["chainguard.dev","","",0,0,1,1,40,"paid_ads_no_ats"],
["chainlinklabs.com","","",0,0,1,0,0,"quiet_verified"],
["chaoslabs.xyz","","",0,0,1,0,0,"quiet_verified"],
["chargerobotics.com","ashby","website_board_link",15,0,0,0,0,"hiring_ads_unprobed"],
["chari.com","","",0,0,1,0,0,"quiet_verified"],
["chatfuel.com","","",0,0,1,1,4,"paid_ads_no_ats"],
["checkr.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["cinder.ai","ashby","website_board_link",9,2,1,1,40,"dual_blitzscaler"],
["circle.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["circleci.com","greenhouse","job_url_domain",17,13,1,1,33,"dual_blitzscaler"],
["cityfurnish.com","","",0,0,1,0,0,"quiet_verified"],
["claimhealth.com","ashby","website_board_link",10,0,1,0,0,"stealth_hiring_zero_ads"],
["claimsorted.com","ashby","website_board_link",17,2,1,0,0,"stealth_hiring_zero_ads"],
["classdojo.com","ashby","website_board_link",13,13,0,0,0,"hiring_ads_unprobed"],
["clear.in","","",0,0,1,0,0,"quiet_verified"],
["clickhouse.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["clickup.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["clicoh.com","","",0,0,1,0,0,"quiet_verified"],
["close.com","ashby","website_board_link",1,1,1,1,118,"dual_blitzscaler"],
["cloudflare.com","greenhouse","website_board_link",542,2,1,1,40,"dual_blitzscaler"],
["cockroachlabs.com","greenhouse","job_url_domain",7,1,1,1,40,"dual_blitzscaler"],
["codeium.com","","",0,0,1,0,0,"quiet_verified"],
["codingal.com","","",0,0,1,1,25,"paid_ads_no_ats"],
["cohere.com","ashby","website_board_link",141,131,1,1,40,"dual_blitzscaler"],
["coinbase.com","greenhouse","job_url_domain",214,190,1,1,40,"dual_blitzscaler"],
["cointracker.com","ashby","website_redirect",3,3,1,1,30,"dual_blitzscaler"],
["colabsoftware.com","","",0,0,1,1,14,"paid_ads_no_ats"],
["collectly.co","","",0,0,1,1,40,"paid_ads_no_ats"],
["collibra.com","greenhouse","job_url_domain",20,10,0,0,0,"hiring_ads_unprobed"],
["communityphone.org","","",0,0,1,1,40,"paid_ads_no_ats"],
["complete.so","ashby","website_board_link",6,1,1,1,2,"dual_blitzscaler"],
["complif.com","","",0,0,1,1,1,"paid_ads_no_ats"],
["complir.io","ashby","website_board_link",3,2,1,0,0,"stealth_hiring_zero_ads"],
["concourse.ai","ashby","website_board_link",7,0,1,0,0,"stealth_hiring_zero_ads"],
["conduit.ai","ashby","website_board_link",10,2,0,0,0,"hiring_ads_unprobed"],
["confidotech.com","ashby","website_board_link",35,2,1,1,9,"dual_blitzscaler"],
["confluent.io","","",0,0,1,1,40,"paid_ads_no_ats"],
["consensys.io","","",0,0,1,0,0,"quiet_verified"],
["contalink.com","","",0,0,1,1,1,"paid_ads_no_ats"],
["contasimples.com","","",0,0,1,1,3,"paid_ads_no_ats"],
["conveo.ai","ashby","website_board_link",35,33,1,1,107,"dual_blitzscaler"],
["coreweave.com","greenhouse","job_url_domain",332,5,0,0,0,"hiring_ads_unprobed"],
["corgi.com","","",0,0,1,1,2,"paid_ads_no_ats"],
["cortex.io","greenhouse","website_board_link",6,6,1,1,40,"dual_blitzscaler"],
["cosine.sh","ashby","website_board_link",7,0,1,0,0,"stealth_hiring_zero_ads"],
["cosmicrobotics.com","ashby","website_board_link",7,0,0,0,0,"hiring_ads_unprobed"],
["craniometrix.com","","",0,0,1,0,0,"quiet_verified"],
["cratejoy.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["credal.ai","ashby","website_board_link",6,0,1,0,0,"stealth_hiring_zero_ads"],
["credibook.com","","",0,0,1,0,0,"quiet_verified"],
["crowdstrike.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["ctgt.ai","ashby","website_board_link",3,0,1,0,0,"stealth_hiring_zero_ads"],
["curri.com","ashby","website_board_link",34,28,1,1,40,"dual_blitzscaler"],
["cursor.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["cyble.com","","",0,0,1,1,34,"paid_ads_no_ats"],
["daily.co","","",0,0,1,0,0,"quiet_verified"],
["darrow.ai","","",0,0,1,1,10,"paid_ads_no_ats"],
["databricks.com","greenhouse","job_url_domain",719,70,1,1,40,"dual_blitzscaler"],
["datadoghq.com","greenhouse","job_url_domain",375,70,1,1,40,"dual_blitzscaler"],
["datafold.com","ashby","website_board_link",2,2,1,0,0,"stealth_hiring_zero_ads"],
["datasaur.ai","","",0,0,1,1,28,"paid_ads_no_ats"],
["datlo.com","","",0,0,1,0,0,"quiet_verified"],
["dealls.com","","",0,0,1,0,0,"quiet_verified"],
["decagon.ai","","",0,0,1,1,40,"paid_ads_no_ats"],
["decentro.tech","","",0,0,1,0,0,"quiet_verified"],
["decodahealth.com","ashby","website_board_link",5,0,1,0,0,"stealth_hiring_zero_ads"],
["deel.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["deepgram.com","ashby","website_board_link",36,31,1,1,120,"dual_blitzscaler"],
["delphidigital.io","","",0,0,1,0,0,"quiet_verified"],
["depot.dev","ashby","website_board_link",2,2,1,0,0,"stealth_hiring_zero_ads"],
["dfns.co","","",0,0,1,0,0,"quiet_verified"],
["dili.com","ashby","website_board_link",1,1,1,1,14,"dual_blitzscaler"],
["diligencesquared.com","ashby","website_board_link",8,0,1,0,0,"stealth_hiring_zero_ads"],
["dimorder.com","","",0,0,1,0,0,"quiet_verified"],
["diode.computer","ashby","website_board_link",5,0,1,0,0,"stealth_hiring_zero_ads"],
["djamo.com","","",0,0,1,0,0,"quiet_verified"],
["docker.com","","",0,0,1,1,28,"paid_ads_no_ats"],
["dodo.ai","ashby","website_board_link",6,0,0,0,0,"hiring_ads_unprobed"],
["domu.ai","","",0,0,1,1,7,"paid_ads_no_ats"],
["doola.com","lever","website_board_link",6,5,1,1,40,"dual_blitzscaler"],
["doublehq.com","","",0,0,1,1,18,"paid_ads_no_ats"],
["draftwise.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["drift.trade","","",0,0,1,0,0,"quiet_verified"],
["dripcapital.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["dropbox.com","greenhouse","job_url_domain",82,82,0,0,0,"hiring_ads_unprobed"],
["druva.com","greenhouse","job_url_domain",17,1,0,0,0,"hiring_ads_unprobed"],
["duffel.com","ashby","website_board_link",12,9,1,0,0,"stealth_hiring_zero_ads"],
["dune.com","","",0,0,1,1,4,"paid_ads_no_ats"],
["duolingo.com","greenhouse","job_url_domain",61,2,0,0,0,"hiring_ads_unprobed"],
["dydx.exchange","","",0,0,1,0,0,"quiet_verified"],
["dynamic.xyz","","",0,0,1,1,15,"paid_ads_no_ats"],
["dynatrace.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["dyneti.com","ashby","website_board_link",9,9,1,1,10,"dual_blitzscaler"],
["easol.com","","",0,0,1,1,8,"paid_ads_no_ats"],
["easypost.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["edenfarm.id","","",0,0,1,0,0,"quiet_verified"],
["edenmed.com","","",0,0,1,1,10,"paid_ads_no_ats"],
["eigenlabs.org","","",0,0,1,0,0,"quiet_verified"],
["eigenlayer.xyz","","",0,0,1,0,0,"quiet_verified"],
["eightsleep.com","ashby","website_board_link",33,6,0,0,0,"hiring_ads_unprobed"],
["elastic.co","greenhouse","job_url_domain",316,0,1,1,40,"dual_blitzscaler"],
["electricair.io","ashby","website_board_link",5,1,0,0,0,"hiring_ads_unprobed"],
["electroneek.com","","",0,0,1,0,0,"quiet_verified"],
["elevenlabs.io","","",0,0,1,1,40,"paid_ads_no_ats"],
["elliptic.co","","",0,0,1,1,34,"paid_ads_no_ats"],
["ello.com","ashby","website_board_link",8,0,1,1,40,"dual_blitzscaler"],
["eloquentai.co","ashby","website_board_link",13,6,1,0,0,"stealth_hiring_zero_ads"],
["emilabs.ai","lever","website_board_link",9,3,1,0,0,"stealth_hiring_zero_ads"],
["encord.com","","",0,0,1,1,94,"paid_ads_no_ats"],
["endorlabs.com","greenhouse","website_board_link",29,7,0,0,0,"hiring_ads_unprobed"],
["enode.com","ashby","website_board_link",6,6,0,0,0,"hiring_ads_unprobed"],
["epsilon3.io","lever","website_board_link",4,0,1,1,29,"dual_blitzscaler"],
["equinix.com","workday","website_board_link",40,0,0,0,0,"hiring_ads_unprobed"],
["erudifi.com","","",0,0,1,0,0,"quiet_verified"],
["escape.tech","ashby","website_board_link",9,9,1,1,5,"dual_blitzscaler"],
["estoca.com.br","","",0,0,1,0,0,"quiet_verified"],
["ethena.fi","","",0,0,1,0,0,"quiet_verified"],
["euler.finance","","",0,0,1,0,0,"quiet_verified"],
["exa.ai","ashby","website_board_link",68,0,1,1,43,"dual_blitzscaler"],
["expel.com","greenhouse","job_url_domain",3,1,0,0,0,"hiring_ads_unprobed"],
["expo.dev","","",0,0,1,1,40,"paid_ads_no_ats"],
["extend.ai","ashby","website_redirect",5,0,1,1,4,"dual_blitzscaler"],
["extremenetworks.com","workday","website_board_link",40,0,0,0,0,"hiring_ads_unprobed"],
["f5.com","workday","website_board_link",2,0,0,0,0,"hiring_ads_unprobed"],
["faire.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["farcast.com","lever","website_board_link",1,0,0,0,0,"hiring_ads_unprobed"],
["farmtheory.in","","",0,0,1,0,0,"quiet_verified"],
["fastly.com","greenhouse","job_url_domain",49,2,0,0,0,"hiring_ads_unprobed"],
["fazeshift.com","ashby","website_board_link",3,1,1,1,12,"dual_blitzscaler"],
["fazzfinancial.com","","",0,0,1,0,0,"quiet_verified"],
["fernstone.com","ashby","website_board_link",3,0,1,1,35,"dual_blitzscaler"],
["fetii.com","","",0,0,1,1,2,"paid_ads_no_ats"],
["fieldguide.com","","",0,0,1,1,16,"paid_ads_no_ats"],
["figma.com","greenhouse","website_board_link",152,0,1,1,40,"dual_blitzscaler"],
["finary.com","","",0,0,1,0,0,"quiet_verified"],
["finnihealth.com","ashby","website_board_link",118,18,0,0,0,"hiring_ads_unprobed"],
["finny.com","ashby","website_board_link",2,0,1,0,0,"stealth_hiring_zero_ads"],
["fintoc.com","","",0,0,1,0,0,"quiet_verified"],
["fintual.com","","",0,0,1,0,0,"quiet_verified"],
["fireblocks.com","greenhouse","job_url_domain",37,0,1,1,40,"dual_blitzscaler"],
["firecrawl.dev","ashby","website_board_link",13,9,1,1,33,"dual_blitzscaler"],
["fireworks.ai","ashby","website_board_link",101,96,1,1,40,"dual_blitzscaler"],
["firstbase.io","","",0,0,1,1,40,"paid_ads_no_ats"],
["firstwork.com","ashby","website_board_link",12,12,1,1,7,"dual_blitzscaler"],
["five9.com","greenhouse","job_url_domain",96,45,0,0,0,"hiring_ads_unprobed"],
["fivetran.com","greenhouse","job_url_domain",170,37,1,1,40,"dual_blitzscaler"],
["flagright.com","","",0,0,1,1,8,"paid_ads_no_ats"],
["flashbots.net","","",0,0,1,0,0,"quiet_verified"],
["fleetworks.ai","ashby","website_board_link",5,1,1,0,0,"stealth_hiring_zero_ads"],
["flexport.com","greenhouse","website_board_link",231,4,1,1,40,"dual_blitzscaler"],
["flocksafety.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["flutterflow.io","ashby","website_board_link",3,3,1,1,10,"dual_blitzscaler"],
["flutterwave.com","","",0,0,1,0,0,"quiet_verified"],
["fluxauto.ai","","",0,0,1,0,0,"quiet_verified"],
["fly.io","lever","website_board_link",1,1,1,1,40,"dual_blitzscaler"],
["focal.systems","greenhouse","website_board_link",21,3,1,1,1,"dual_blitzscaler"],
["fondeadora.com","","",0,0,1,0,0,"quiet_verified"],
["fondo.com","","",0,0,1,1,14,"paid_ads_no_ats"],
["formal.ai","ashby","website_board_link",11,0,1,1,6,"dual_blitzscaler"],
["formance.com","ashby","website_board_link",3,2,1,1,1,"dual_blitzscaler"],
["fountain.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["fours.com","ashby","website_board_link",6,6,1,0,0,"stealth_hiring_zero_ads"],
["freshfactory.id","","",0,0,1,0,0,"quiet_verified"],
["freshpaint.io","ashby","website_board_link",4,4,1,1,22,"dual_blitzscaler"],
["front.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["gaiia.com","","",0,0,1,1,16,"paid_ads_no_ats"],
["gauntlet.xyz","","",0,0,1,0,0,"quiet_verified"],
["geckorobotics.com","ashby","website_board_link",22,0,1,0,0,"stealth_hiring_zero_ads"],
["general.legal","greenhouse","website_board_link",18,12,1,1,30,"dual_blitzscaler"],
["getaccept.com","","",0,0,1,1,20,"paid_ads_no_ats"],
["getagency.com","","",0,0,1,1,6,"paid_ads_no_ats"],
["getaleph.com","ashby","website_board_link",23,20,1,1,40,"dual_blitzscaler"],
["getauctor.com","ashby","website_board_link",11,0,1,0,0,"stealth_hiring_zero_ads"],
["getbalance.com","","",0,0,1,1,2,"paid_ads_no_ats"],
["getdbt.com","","",0,0,1,1,38,"paid_ads_no_ats"],
["getjusto.com","","",0,0,1,0,0,"quiet_verified"],
["getkosh.com","","",0,0,1,0,0,"quiet_verified"],
["getmagic.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["getontop.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["getoxygen.com","","",0,0,1,0,0,"quiet_verified"],
["getprospa.com","","",0,0,1,0,0,"quiet_verified"],
["getprosper.ai","ashby","website_board_link",20,6,1,1,34,"dual_blitzscaler"],
["getshogun.com","","",0,0,1,1,16,"paid_ads_no_ats"],
["getsphere.com","ashby","website_board_link",16,5,1,1,9,"dual_blitzscaler"],
["getswipe.in","","",0,0,1,0,0,"quiet_verified"],
["gigs.com","ashby","website_script_json_url",20,20,1,1,13,"dual_blitzscaler"],
["gimo.vn","","",0,0,1,0,0,"quiet_verified"],
["gitlab.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["glean.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["glideapps.com","greenhouse","website_board_link",1,1,0,0,0,"hiring_ads_unprobed"],
["gmx.io","","",0,0,1,0,0,"quiet_verified"],
["go.givecampus.com","greenhouse","website_board_link",13,0,1,0,0,"stealth_hiring_zero_ads"],
["go1.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["gojom.com","","",0,0,1,0,0,"quiet_verified"],
["goldsky.com","","",0,0,1,1,9,"paid_ads_no_ats"],
["golinks.io","ashby","website_board_link",4,3,1,1,10,"dual_blitzscaler"],
["gong.io","","",0,0,1,1,40,"paid_ads_no_ats"],
["goradar.com","greenhouse","website_board_link",4,0,1,0,0,"stealth_hiring_zero_ads"],
["goteleport.com","ashby","website_script_json_url",31,31,1,1,90,"dual_blitzscaler"],
["gotlanded.com","","",0,0,1,1,23,"paid_ads_no_ats"],
["govdash.com","ashby","website_board_link",2,1,1,1,40,"dual_blitzscaler"],
["goveagle.com","ashby","website_board_link",4,0,1,1,4,"dual_blitzscaler"],
["grafana.com","greenhouse","website_board_link",97,97,1,1,40,"dual_blitzscaler"],
["greenboard.com","ashby","website_board_link",4,0,1,1,33,"dual_blitzscaler"],
["greptile.com","ashby","first_party_job_id_url",18,1,0,0,0,"hiring_ads_unprobed"],
["gridware.io","lever","website_board_link",20,1,0,0,0,"hiring_ads_unprobed"],
["gromo.in","","",0,0,1,0,0,"quiet_verified"],
["groq.com","","",0,0,1,0,0,"quiet_verified"],
["grubmarket.com","","",0,0,1,0,0,"quiet_verified"],
["guesty.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["gumloop.com","","",0,0,1,1,57,"paid_ads_no_ats"],
["gusto.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["hackerrank.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["hadrius.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["halluminate.ai","ashby","website_board_link",5,0,1,0,0,"stealth_hiring_zero_ads"],
["handoff.ai","lever","first_party_job_id_url",17,0,0,0,0,"hiring_ads_unprobed"],
["happl.com","ashby","website_board_link",3,2,1,0,0,"stealth_hiring_zero_ads"],
["happyrobot.ai","","",0,0,1,1,32,"paid_ads_no_ats"],
["harperinsure.com","ashby","website_board_link",41,0,1,1,40,"dual_blitzscaler"],
["harvey.ai","","",0,0,1,1,40,"paid_ads_no_ats"],
["hashicorp.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["healiahealth.com","","",0,0,1,0,0,"quiet_verified"],
["healthtech1.uk","ashby","website_board_link",5,2,0,0,0,"hiring_ads_unprobed"],
["hedgehogfoods.com","","",0,0,1,0,0,"quiet_verified"],
["hedgespecialty.com","ashby","website_board_link",19,2,0,0,0,"hiring_ads_unprobed"],
["helicone.ai","","",0,0,1,1,1,"paid_ads_no_ats"],
["helius.dev","","",0,0,1,1,3,"paid_ads_no_ats"],
["helloverify.ae","","",0,0,1,0,0,"quiet_verified"],
["herondata.io","ashby","website_board_link",2,0,1,0,0,"stealth_hiring_zero_ads"],
["heru.app","","",0,0,1,0,0,"quiet_verified"],
["heygotrade.com","","",0,0,1,0,0,"quiet_verified"],
["hightouch.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["hillclimb.com","ashby","website_board_link",2,0,1,0,0,"stealth_hiring_zero_ads"],
["hioperator.com","","",0,0,1,0,0,"quiet_verified"],
["hireart.com","","",0,0,1,0,0,"quiet_verified"],
["hive.co","","",0,0,1,1,14,"paid_ads_no_ats"],
["honeycomb.io","greenhouse","website_board_link",13,13,0,0,0,"hiring_ads_unprobed"],
["howdy.com","","",0,0,1,0,0,"quiet_verified"],
["hub.la","","",0,0,1,0,0,"quiet_verified"],
["hub.xyz","","",0,0,1,1,5,"paid_ads_no_ats"],
["hubble.com","","",0,0,1,1,3,"paid_ads_no_ats"],
["hubspot.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["hud.ai","ashby","first_party_job_id_url",33,7,0,0,0,"hiring_ads_unprobed"],
["hudu.com","ashby","first_party_job_id_url",11,9,0,0,0,"hiring_ads_unprobed"],
["huggingface.co","","",0,0,1,1,21,"paid_ads_no_ats"],
["humaans.io","ashby","website_script_json_url",12,0,1,0,0,"stealth_hiring_zero_ads"],
["humanarchive.ai","","",0,0,1,0,0,"quiet_verified"],
["humand.co","","",0,0,1,1,34,"paid_ads_no_ats"],
["humaninterest.com","greenhouse","website_board_link",45,30,1,1,40,"dual_blitzscaler"],
["hyperbound.ai","ashby","website_board_link",5,1,1,1,40,"dual_blitzscaler"],
["hypercore.ai","ashby","website_board_link",3,3,1,1,2,"dual_blitzscaler"],
["hypercubic.ai","ashby","website_board_link",2,0,1,0,0,"stealth_hiring_zero_ads"],
["hyperliquid.xyz","","",0,0,1,1,1,"paid_ads_no_ats"],
["idler.ai","ashby","website_board_link",3,0,1,0,0,"stealth_hiring_zero_ads"],
["immutable.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["indinero.com","","",0,0,1,1,36,"paid_ads_no_ats"],
["inevent.com","","",0,0,1,0,0,"quiet_verified"],
["infeedo.ai","","",0,0,1,0,0,"quiet_verified"],
["infina.vn","","",0,0,1,0,0,"quiet_verified"],
["infisical.com","ashby","website_script_json_url",11,11,1,1,40,"dual_blitzscaler"],
["influxdata.com","ashby","website_board_link",5,5,1,1,40,"dual_blitzscaler"],
["infura.io","","",0,0,1,0,0,"quiet_verified"],
["inkeep.com","ashby","website_board_link",3,0,1,1,4,"dual_blitzscaler"],
["instawork.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["instrumentl.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["intel.com","workday","website_board_link",17,0,0,0,0,"hiring_ads_unprobed"],
["intercom.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["invertbio.com","ashby","website_board_link",6,6,1,0,0,"stealth_hiring_zero_ads"],
["iotflows.com","","",0,0,1,0,0,"quiet_verified"],
["ironcladapp.com","","",0,0,1,1,120,"paid_ads_no_ats"],
["jasper.ai","","",0,0,1,1,40,"paid_ads_no_ats"],
["jerry.ai","","",0,0,1,1,40,"paid_ads_no_ats"],
["jfrog.com","greenhouse","job_url_domain",85,8,1,1,40,"dual_blitzscaler"],
["jito.network","","",0,0,1,0,0,"quiet_verified"],
["joinfleek.com","ashby","website_board_link",10,0,1,1,10,"dual_blitzscaler"],
["joinflo.com","","",0,0,1,0,0,"quiet_verified"],
["joinforage.com","","",0,0,1,0,0,"quiet_verified"],
["juicebox.ai","","",0,0,1,1,120,"paid_ads_no_ats"],
["julius.ai","ashby","website_redirect",6,2,1,1,40,"dual_blitzscaler"],
["junction.com","ashby","first_party_job_id_url",12,11,0,0,0,"hiring_ads_unprobed"],
["jupiter.ag","","",0,0,1,0,0,"quiet_verified"],
["kaiko.com","","",0,0,1,0,0,"quiet_verified"],
["kalshi.com","","",0,0,1,1,26,"paid_ads_no_ats"],
["kapital.mx","","",0,0,1,0,0,"quiet_verified"],
["karboncard.com","","",0,0,1,0,0,"quiet_verified"],
["kastle.ai","ashby","website_board_link",19,1,1,0,0,"stealth_hiring_zero_ads"],
["kernel.sh","ashby","website_board_link",17,2,0,0,0,"hiring_ads_unprobed"],
["khatabook.com","","",0,0,1,0,0,"quiet_verified"],
["kingdomsuperculture.com","ashby","website_board_link",4,0,0,0,0,"hiring_ads_unprobed"],
["kivohealth.com","ashby","website_board_link",5,3,1,0,0,"stealth_hiring_zero_ads"],
["klaviyo.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["knowtex.ai","ashby","website_board_link",3,3,1,0,0,"stealth_hiring_zero_ads"],
["kodexglobal.com","ashby","website_board_link",1,1,1,1,1,"dual_blitzscaler"],
["kombo.dev","ashby","website_board_link",23,1,1,1,18,"dual_blitzscaler"],
["kraken.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["kredi.mx","","",0,0,1,0,0,"quiet_verified"],
["kunduz.com","","",0,0,1,1,4,"paid_ads_no_ats"],
["lance.live","ashby","website_board_link",9,1,1,0,0,"stealth_hiring_zero_ads"],
["lancedb.com","ashby","website_board_link",8,2,1,1,40,"dual_blitzscaler"],
["langchain.com","ashby","website_board_link",99,32,1,1,40,"dual_blitzscaler"],
["langdock.com","","",0,0,1,1,1,"paid_ads_no_ats"],
["lapel.com","ashby","website_board_link",8,0,1,0,0,"stealth_hiring_zero_ads"],
["lapzo.com","","",0,0,1,0,0,"quiet_verified"],
["latenthealth.com","ashby","website_board_link",22,9,1,1,40,"dual_blitzscaler"],
["lattice.com","greenhouse","job_url_domain",14,13,1,1,40,"dual_blitzscaler"],
["launchdarkly.com","greenhouse","website_board_link",29,16,1,1,40,"dual_blitzscaler"],
["layerzero.network","","",0,0,1,0,0,"quiet_verified"],
["leadgenius.com","","",0,0,1,0,0,"quiet_verified"],
["ledger.com","ashby","website_board_link",13,12,1,1,40,"dual_blitzscaler"],
["ledgerinvesting.com","","",0,0,1,0,0,"quiet_verified"],
["leena.ai","","",0,0,1,1,40,"paid_ads_no_ats"],
["legalist.com","greenhouse","job_url_domain",2,2,1,0,0,"stealth_hiring_zero_ads"],
["legionhealth.com","ashby","website_board_link",157,145,1,1,19,"dual_blitzscaler"],
["legora.com","","",0,0,1,1,120,"paid_ads_no_ats"],
["lemfi.com","ashby","website_board_link",27,27,1,1,15,"dual_blitzscaler"],
["lendflow.com","","",0,0,1,1,7,"paid_ads_no_ats"],
["letter.ai","","",0,0,1,1,15,"paid_ads_no_ats"],
["lezzoo.com","","",0,0,1,0,0,"quiet_verified"],
["lido.fi","","",0,0,1,0,0,"quiet_verified"],
["lightdash.com","ashby","website_board_link",2,2,1,0,0,"stealth_hiring_zero_ads"],
["limitless.exchange","","",0,0,1,0,0,"quiet_verified"],
["linear.app","ashby","first_party_job_id_url",30,30,1,1,15,"dual_blitzscaler"],
["lio.ai","","",0,0,1,0,0,"quiet_verified"],
["litellm.ai","ashby","website_board_link",18,1,1,1,7,"dual_blitzscaler"],
["litmushiring.com","ashby","website_board_link",3,1,1,0,0,"stealth_hiring_zero_ads"],
["liveflow.com","ashby","website_board_link",1,0,1,1,40,"dual_blitzscaler"],
["livelyme.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["lob.com","greenhouse","job_url_domain",2,0,1,1,19,"dual_blitzscaler"],
["logicmonitor.com","greenhouse","job_url_domain",35,3,0,0,0,"hiring_ads_unprobed"],
["lovable.dev","","",0,0,1,1,40,"paid_ads_no_ats"],
["ltse.com","greenhouse","website_board_link",3,3,1,1,15,"dual_blitzscaler"],
["luciq.ai","","",0,0,1,1,22,"paid_ads_no_ats"],
["lucis.life","ashby","website_board_link",7,6,1,0,0,"stealth_hiring_zero_ads"],
["luminai.com","ashby","website_board_link",15,2,1,0,0,"stealth_hiring_zero_ads"],
["mach9.ai","ashby","website_board_link",23,3,1,1,11,"dual_blitzscaler"],
["make.com","greenhouse","job_url_domain",6,0,0,0,0,"hiring_ads_unprobed"],
["manifold.markets","","",0,0,1,1,25,"paid_ads_no_ats"],
["marketforce.io","","",0,0,1,0,0,"quiet_verified"],
["marqvision.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["mashgin.com","lever","website_board_link",8,1,1,1,6,"dual_blitzscaler"],
["mastra.ai","ashby","website_board_link",1,1,1,1,14,"dual_blitzscaler"],
["matillion.com","lever","website_board_link",10,5,0,0,0,"hiring_ads_unprobed"],
["matter-labs.io","","",0,0,1,0,0,"quiet_verified"],
["mattermost.com","greenhouse","website_board_link",11,0,1,1,28,"dual_blitzscaler"],
["maymobility.com","greenhouse","website_board_link",37,18,1,1,3,"dual_blitzscaler"],
["medmehealth.com","","",0,0,1,0,0,"quiet_verified"],
["medpiper.com","","",0,0,1,0,0,"quiet_verified"],
["mem0.ai","ashby","website_board_link",2,0,1,1,2,"dual_blitzscaler"],
["mercura.ai","ashby","website_board_link",13,0,1,0,0,"stealth_hiring_zero_ads"],
["mercury.com","greenhouse","website_board_link",54,48,1,1,40,"dual_blitzscaler"],
["meru.com","","",0,0,1,0,0,"quiet_verified"],
["mesh.ai","","",0,0,1,0,0,"quiet_verified"],
["messari.io","","",0,0,1,1,40,"paid_ads_no_ats"],
["metaculus.com","","",0,0,1,1,13,"paid_ads_no_ats"],
["metal.so","ashby","website_redirect",2,1,0,0,0,"hiring_ads_unprobed"],
["meticulous.ai","ashby","website_board_link",6,0,1,1,21,"dual_blitzscaler"],
["metriport.com","ashby","website_board_link",14,6,1,0,0,"stealth_hiring_zero_ads"],
["mezmo.com","","",0,0,1,1,28,"paid_ads_no_ats"],
["middesk.com","ashby","website_board_link",15,14,1,1,40,"dual_blitzscaler"],
["mindee.com","","",0,0,1,1,25,"paid_ads_no_ats"],
["mindtickle.com","lever","website_board_link",17,1,0,0,0,"hiring_ads_unprobed"],
["mintlify.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["miro.com","greenhouse","website_board_link",10,2,1,1,40,"dual_blitzscaler"],
["miso.kr","","",0,0,1,0,0,"quiet_verified"],
["mistral.ai","","",0,0,1,1,1,"paid_ads_no_ats"],
["mixpanel.com","greenhouse","website_board_link",42,9,1,1,40,"dual_blitzscaler"],
["modal.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["modelml.com","","",0,0,1,1,3,"paid_ads_no_ats"],
["modernhealth.com","greenhouse","website_board_link",5,5,0,0,0,"hiring_ads_unprobed"],
["moderntreasury.com","ashby","website_board_link",4,3,1,1,40,"dual_blitzscaler"],
["momentic.ai","ashby","website_board_link",3,0,1,1,35,"dual_blitzscaler"],
["monday.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["mongodb.com","greenhouse","job_url_domain",441,0,1,1,40,"dual_blitzscaler"],
["moonpay.com","","",0,0,1,1,11,"paid_ads_no_ats"],
["moonvalley.com","","",0,0,1,0,0,"quiet_verified"],
["moralis.io","","",0,0,1,0,0,"quiet_verified"],
["morpho.org","","",0,0,1,0,0,"quiet_verified"],
["mutinyhq.com","ashby","website_board_link",7,0,1,0,0,"stealth_hiring_zero_ads"],
["mux.com","ashby","website_board_link",1,1,1,1,2,"dual_blitzscaler"],
["mystenlabs.com","ashby","website_board_link",4,4,1,0,0,"stealth_hiring_zero_ads"],
["mytos.bio","lever","website_board_link",14,1,0,0,0,"hiring_ads_unprobed"],
["myworkpay.com","","",0,0,1,0,0,"quiet_verified"],
["n8n.io","ashby","website_board_link",75,75,0,0,0,"hiring_ads_unprobed"],
["nabis.com","greenhouse","website_board_link",12,1,1,0,0,"stealth_hiring_zero_ads"],
["nala.com","","",0,0,1,0,0,"quiet_verified"],
["nango.dev","ashby","website_board_link",2,2,1,1,1,"dual_blitzscaler"],
["nanonets.com","","",0,0,1,1,16,"paid_ads_no_ats"],
["nansen.ai","","",0,0,1,0,0,"quiet_verified"],
["navan.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["near.org","","",0,0,1,1,5,"paid_ads_no_ats"],
["neon.tech","","",0,0,1,0,0,"quiet_verified"],
["netlify.com","greenhouse","website_board_link",2,2,1,1,40,"dual_blitzscaler"],
["newrelic.com","greenhouse","website_script_json_url",34,0,1,1,40,"dual_blitzscaler"],
["nexu.mx","","",0,0,1,0,0,"quiet_verified"],
["niraenergy.com","greenhouse","website_board_link",4,4,0,0,0,"hiring_ads_unprobed"],
["nomba.com","","",0,0,1,0,0,"quiet_verified"],
["nomic.bio","ashby","website_board_link",5,1,0,0,0,"hiring_ads_unprobed"],
["nomod.com","","",0,0,1,0,0,"quiet_verified"],
["notabene.id","ashby","website_board_link",3,3,1,0,0,"stealth_hiring_zero_ads"],
["notion.so","","",0,0,1,1,3,"paid_ads_no_ats"],
["nourish.com","greenhouse","website_board_link",79,20,0,0,0,"hiring_ads_unprobed"],
["novacredit.com","greenhouse","website_board_link",4,2,1,0,0,"stealth_hiring_zero_ads"],
["novig.com","","",0,0,1,1,13,"paid_ads_no_ats"],
["nowadays.ai","ashby","website_board_link",10,0,1,1,1,"dual_blitzscaler"],
["nowports.com","","",0,0,1,0,0,"quiet_verified"],
["noxmetals.com","ashby","website_board_link",26,0,0,0,0,"hiring_ads_unprobed"],
["numeral.com","ashby","website_board_link",17,17,1,1,120,"dual_blitzscaler"],
["numerionlabs.ai","","",0,0,1,0,0,"quiet_verified"],
["numida.com","","",0,0,1,0,0,"quiet_verified"],
["nuvocargo.com","","",0,0,1,0,0,"quiet_verified"],
["observe.ai","greenhouse","seed_bundle",6,1,1,1,11,"dual_blitzscaler"],
["odeko.com","","",0,0,1,1,4,"paid_ads_no_ats"],
["offchainlabs.com","","",0,0,1,0,0,"quiet_verified"],
["offdeal.io","ashby","website_board_link",5,0,1,1,6,"dual_blitzscaler"],
["okcredit.in","","",0,0,1,0,0,"quiet_verified"],
["okta.com","greenhouse","job_url_domain",314,19,1,1,40,"dual_blitzscaler"],
["onebrief.com","ashby","website_board_link",53,40,1,1,8,"dual_blitzscaler"],
["onechronos.com","","",0,0,1,0,0,"quiet_verified"],
["oneleet.com","ashby","website_board_link",10,10,1,1,104,"dual_blitzscaler"],
["onelocal.com","","",0,0,1,0,0,"quiet_verified"],
["oneschema.co","ashby","website_board_link",2,0,1,1,6,"dual_blitzscaler"],
["onesignal.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["onshore.com","","",0,0,1,1,25,"paid_ads_no_ats"],
["openai.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["opensea.io","ashby","website_board_link",2,2,1,1,1,"dual_blitzscaler"],
["ophelia.com","greenhouse","website_board_link",14,0,0,0,0,"hiring_ads_unprobed"],
["optimism.io","ashby","website_board_link",4,4,1,0,0,"stealth_hiring_zero_ads"],
["orca.so","","",0,0,1,0,0,"quiet_verified"],
["outset.ai","ashby","website_board_link",31,29,1,1,42,"dual_blitzscaler"],
["overwatchdata.ai","greenhouse","website_board_link",6,1,1,0,0,"stealth_hiring_zero_ads"],
["padlet.com","","",0,0,1,1,14,"paid_ads_no_ats"],
["pagerduty.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["pairteam.com","greenhouse","first_party_job_id_url",12,4,0,0,0,"hiring_ads_unprobed"],
["paloaltonetworks.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["panoramaed.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["paradigm.xyz","","",0,0,1,0,0,"quiet_verified"],
["paradigmai.com","ashby","website_board_link",4,0,1,1,8,"dual_blitzscaler"],
["parameter.ai","ashby","website_board_link",5,1,0,0,0,"hiring_ads_unprobed"],
["pave.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["paxos.com","","",0,0,1,1,6,"paid_ads_no_ats"],
["paymongo.com","","",0,0,1,0,0,"quiet_verified"],
["pendle.finance","","",0,0,1,0,0,"quiet_verified"],
["people.ai","","",0,0,1,1,5,"paid_ads_no_ats"],
["peoplebox.ai","","",0,0,1,1,3,"paid_ads_no_ats"],
["peoplecq.com","","",0,0,1,0,0,"quiet_verified"],
["permitflow.com","ashby","website_board_link",25,25,1,1,40,"dual_blitzscaler"],
["permutive.com","","",0,0,1,0,0,"quiet_verified"],
["perplexity.ai","","",0,0,1,1,40,"paid_ads_no_ats"],
["phantom.app","","",0,0,1,0,0,"quiet_verified"],
["phonely.ai","ashby","website_board_link",3,0,1,1,13,"dual_blitzscaler"],
["photoroom.com","ashby","website_board_link",7,2,1,1,40,"dual_blitzscaler"],
["pibit.ai","","",0,0,1,0,0,"quiet_verified"],
["picnic.ai","greenhouse","job_url_domain",3,3,1,0,0,"stealth_hiring_zero_ads"],
["pidedirecto.mx","","",0,0,1,0,0,"quiet_verified"],
["pika.art","ashby","website_board_link",12,6,0,0,0,"hiring_ads_unprobed"],
["pinecone.io","ashby","website_board_link",10,9,1,1,40,"dual_blitzscaler"],
["pirros.com","ashby","website_board_link",2,0,1,1,34,"dual_blitzscaler"],
["pivotrobotics.com","ashby","website_board_link",3,0,0,0,0,"hiring_ads_unprobed"],
["plaid.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["planetscale.com","greenhouse","website_board_link",6,5,1,1,1,"dual_blitzscaler"],
["plateiq.com","","",0,0,1,0,0,"quiet_verified"],
["platzi.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["plivo.com","","",0,0,1,1,10,"paid_ads_no_ats"],
["podium.com","","",0,0,1,1,66,"paid_ads_no_ats"],
["polleverywhere.com","","",0,0,1,0,0,"quiet_verified"],
["polygon.technology","","",0,0,1,0,0,"quiet_verified"],
["polymarket.com","","",0,0,1,1,8,"paid_ads_no_ats"],
["polymathlabs.ai","ashby","website_board_link",4,1,1,0,0,"stealth_hiring_zero_ads"],
["popl.co","ashby","website_board_link",6,6,1,1,88,"dual_blitzscaler"],
["posthog.com","","",0,0,1,1,120,"paid_ads_no_ats"],
["postman.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["postscript.io","greenhouse","website_board_link",6,6,1,1,3,"dual_blitzscaler"],
["povio.com","","",0,0,1,0,0,"quiet_verified"],
["powerus.de","","",0,0,1,0,0,"quiet_verified"],
["prembly.com","","",0,0,1,0,0,"quiet_verified"],
["primordiant.com","ashby","website_board_link",4,0,1,0,0,"stealth_hiring_zero_ads"],
["privy.io","","",0,0,1,1,4,"paid_ads_no_ats"],
["prodigaltech.com","greenhouse","website_board_link",9,0,1,0,0,"stealth_hiring_zero_ads"],
["prolific.com","greenhouse","website_board_link",37,11,1,1,17,"dual_blitzscaler"],
["promise-pay.com","ashby","website_board_link",11,8,1,0,0,"stealth_hiring_zero_ads"],
["protocol.ai","","",0,0,1,0,0,"quiet_verified"],
["pulley.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["pulumi.com","greenhouse","website_board_link",4,1,0,0,0,"hiring_ads_unprobed"],
["pump.co","","",0,0,1,1,40,"paid_ads_no_ats"],
["pylonump.com","","",0,0,1,0,0,"quiet_verified"],
["pyth.network","","",0,0,1,1,9,"paid_ads_no_ats"],
["qualtrics.com","greenhouse","job_url_domain",207,50,0,0,0,"hiring_ads_unprobed"],
["quantstamp.com","","",0,0,1,0,0,"quiet_verified"],
["quartzy.com","lever","website_board_link",3,2,1,1,40,"dual_blitzscaler"],
["querypie.com","","",0,0,1,0,0,"quiet_verified"],
["quicknode.com","ashby","website_board_link",3,3,1,1,40,"dual_blitzscaler"],
["quindar.space","","",0,0,1,0,0,"quiet_verified"],
["quo.com","ashby","website_board_link",11,11,1,1,40,"dual_blitzscaler"],
["quotabook.com","","",0,0,1,0,0,"quiet_verified"],
["qventus.com","greenhouse","job_url_domain",9,9,1,1,2,"dual_blitzscaler"],
["rackspace.com","workday","website_board_link",40,17,0,0,0,"hiring_ads_unprobed"],
["railway.app","","",0,0,1,1,10,"paid_ads_no_ats"],
["raindrop.ai","ashby","website_board_link",9,0,1,1,22,"dual_blitzscaler"],
["rallyuxr.com","ashby","website_board_link",3,3,1,1,11,"dual_blitzscaler"],
["ramani.io","","",0,0,1,0,0,"quiet_verified"],
["ramp.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["rappi.com","","",0,0,1,1,8,"paid_ads_no_ats"],
["raydium.io","","",0,0,1,0,0,"quiet_verified"],
["razorpay.com","","",0,0,1,1,21,"paid_ads_no_ats"],
["rdash.io","","",0,0,1,0,0,"quiet_verified"],
["reacherapp.com","ashby","website_board_link",27,26,1,0,0,"stealth_hiring_zero_ads"],
["readme.com","","",0,0,1,1,29,"paid_ads_no_ats"],
["ready.net","ashby","website_board_link",1,1,1,0,0,"stealth_hiring_zero_ads"],
["realitydefender.com","","",0,0,1,0,0,"quiet_verified"],
["recall.ai","ashby","website_board_link",7,0,1,0,0,"stealth_hiring_zero_ads"],
["recidiviz.org","greenhouse","website_board_link",13,13,0,0,0,"hiring_ads_unprobed"],
["recurrency.com","","",0,0,1,0,0,"quiet_verified"],
["redcarpetup.com","","",0,0,1,0,0,"quiet_verified"],
["redditinc.com","greenhouse","website_board_link",170,107,0,0,0,"hiring_ads_unprobed"],
["reducto.ai","ashby","first_party_job_id_url",38,1,0,0,0,"hiring_ads_unprobed"],
["relativityspace.com","","",0,0,1,0,0,"quiet_verified"],
["remedial.health","","",0,0,1,0,0,"quiet_verified"],
["remote.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["render.com","ashby","website_board_link",48,48,1,1,40,"dual_blitzscaler"],
["replicate.com","","",0,0,1,0,0,"quiet_verified"],
["replit.com","ashby","website_script_json_url",31,31,1,1,40,"dual_blitzscaler"],
["replo.app","ashby","website_board_link",2,0,1,1,7,"dual_blitzscaler"],
["rescale.com","ashby","website_board_link",22,16,1,1,24,"dual_blitzscaler"],
["resend.com","ashby","first_party_job_id_url",15,15,0,0,0,"hiring_ads_unprobed"],
["retellai.com","","",0,0,1,1,57,"paid_ads_no_ats"],
["retool.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["revenuecat.com","ashby","website_board_link",7,7,1,1,40,"dual_blitzscaler"],
["revion.inc","ashby","website_board_link",1,0,1,0,0,"stealth_hiring_zero_ads"],
["ridecell.com","","",0,0,1,0,0,"quiet_verified"],
["rinsed.com","","",0,0,1,1,21,"paid_ads_no_ats"],
["rippling.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["robinhood.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["roboflow.com","ashby","website_board_link",38,27,1,1,62,"dual_blitzscaler"],
["rocketpool.net","","",0,0,1,0,0,"quiet_verified"],
["rootly.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["roserocket.com","","",0,0,1,0,0,"quiet_verified"],
["runahr.com","","",0,0,1,1,1,"paid_ads_no_ats"],
["runwayml.com","","",0,0,1,1,34,"paid_ads_no_ats"],
["rupin.pk","","",0,0,1,0,0,"quiet_verified"],
["safe.global","","",0,0,1,0,0,"quiet_verified"],
["safetykit.com","ashby","website_board_link",9,0,1,1,1,"dual_blitzscaler"],
["safetywing.com","","",0,0,1,1,10,"paid_ads_no_ats"],
["salespatriot.com","ashby","website_board_link",6,1,1,0,0,"stealth_hiring_zero_ads"],
["salt.security","greenhouse","seed_bundle",12,0,1,1,120,"dual_blitzscaler"],
["sanity.io","ashby","website_board_link",35,35,0,0,0,"hiring_ads_unprobed"],
["savein.money","","",0,0,1,0,0,"quiet_verified"],
["scale.com","","",0,0,1,1,2,"paid_ads_no_ats"],
["scribd.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["sendbird.com","greenhouse","seed_bundle",4,0,1,1,30,"dual_blitzscaler"],
["sentinelone.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["sentry.io","ashby","first_party_job_id_url",32,31,0,0,0,"hiring_ads_unprobed"],
["sf-tensor.com","ashby","website_board_link",7,0,1,0,0,"stealth_hiring_zero_ads"],
["sfox.com","","",0,0,1,0,0,"quiet_verified"],
["shepherdinsurance.com","ashby","website_board_link",24,0,1,1,1,"dual_blitzscaler"],
["shipblu.com","","",0,0,1,0,0,"quiet_verified"],
["shipper.id","","",0,0,1,0,0,"quiet_verified"],
["shopgarage.com","","",0,0,1,1,47,"paid_ads_no_ats"],
["shortstorybox.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["sierra.ai","ashby","website_board_link",195,23,1,1,40,"dual_blitzscaler"],
["signoz.io","ashby","website_redirect",17,9,1,1,1,"dual_blitzscaler"],
["sim.ai","ashby","website_board_link",6,0,1,1,1,"dual_blitzscaler"],
["simetrik.com","ashby","website_board_link",7,7,1,1,14,"dual_blitzscaler"],
["simplyinsured.com","greenhouse","website_board_link",8,8,0,0,0,"hiring_ads_unprobed"],
["singlestore.com","greenhouse","website_board_link",35,0,1,1,40,"dual_blitzscaler"],
["skydropx.com","","",0,0,1,1,3,"paid_ads_no_ats"],
["skyways.com","lever","website_board_link",18,0,1,0,0,"stealth_hiring_zero_ads"],
["slash.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["slopepay.com","ashby","website_board_link",1,1,1,0,0,"stealth_hiring_zero_ads"],
["smartasset.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["smartsheet.com","greenhouse","first_party_job_id_url",76,19,0,0,0,"hiring_ads_unprobed"],
["snapdocs.com","ashby","website_board_link",2,2,1,1,11,"dual_blitzscaler"],
["snapmagic.com","ashby","website_redirect",7,7,0,0,0,"hiring_ads_unprobed"],
["snappr.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["snowflake.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["snyk.io","","",0,0,1,1,40,"paid_ads_no_ats"],
["socket.dev","ashby","website_board_link",27,27,0,0,0,"hiring_ads_unprobed"],
["solana.com","","",0,0,1,0,0,"quiet_verified"],
["solarwinds.com","greenhouse","job_url_domain",75,12,0,0,0,"hiring_ads_unprobed"],
["solidroad.com","ashby","website_board_link",8,0,1,1,40,"dual_blitzscaler"],
["solveintelligence.com","ashby","website_board_link",20,0,1,1,49,"dual_blitzscaler"],
["sonarsource.com","lever","website_board_link",110,7,0,0,0,"hiring_ads_unprobed"],
["sorcerer.earth","ashby","website_board_link",1,0,1,0,0,"stealth_hiring_zero_ads"],
["sourcegraph.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["soyhenry.com","","",0,0,1,1,3,"paid_ads_no_ats"],
["speak.com","ashby","website_board_link",28,21,1,1,40,"dual_blitzscaler"],
["spellbrush.com","ashby","website_script_json_url",11,1,0,0,0,"hiring_ads_unprobed"],
["spherecast.ai","ashby","website_board_link",4,0,1,0,0,"stealth_hiring_zero_ads"],
["sphinxhq.com","ashby","website_board_link",7,0,1,0,0,"stealth_hiring_zero_ads"],
["spott.io","","",0,0,1,1,7,"paid_ads_no_ats"],
["sproutsocial.com","greenhouse","job_url_domain",21,15,0,0,0,"hiring_ads_unprobed"],
["spruceid.com","ashby","website_board_link",8,7,1,0,0,"stealth_hiring_zero_ads"],
["spurtest.com","ashby","website_board_link",3,0,1,1,2,"dual_blitzscaler"],
["squarespace.com","greenhouse","job_url_domain",28,1,0,0,0,"hiring_ads_unprobed"],
["stability.ai","greenhouse","website_board_link",5,1,1,1,2,"dual_blitzscaler"],
["standard.ai","","",0,0,1,0,0,"quiet_verified"],
["starburst.io","greenhouse","website_board_link",2,0,0,0,0,"hiring_ads_unprobed"],
["starkbank.com","lever","website_board_link",2,0,1,0,0,"stealth_hiring_zero_ads"],
["starkware.co","","",0,0,1,0,0,"quiet_verified"],
["stepful.com","ashby","website_board_link",33,20,1,1,40,"dual_blitzscaler"],
["stilta.com","ashby","website_board_link",6,0,1,0,0,"stealth_hiring_zero_ads"],
["storyblok.com","greenhouse","job_url_domain",9,9,0,0,0,"hiring_ads_unprobed"],
["storylane.io","","",0,0,1,1,40,"paid_ads_no_ats"],
["stownest.com","","",0,0,1,1,4,"paid_ads_no_ats"],
["strikingly.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["stripe.com","greenhouse","job_url_domain",721,110,1,1,40,"dual_blitzscaler"],
["submittable.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["summitglobal.com","","",0,0,1,0,0,"quiet_verified"],
["sumologic.com","greenhouse","website_board_link",26,5,0,0,0,"hiring_ads_unprobed"],
["suno.com","ashby","website_board_link",44,1,0,0,0,"hiring_ads_unprobed"],
["supabase.com","ashby","website_board_link",78,78,1,1,14,"dual_blitzscaler"],
["superb-ai.com","","",0,0,1,0,0,"quiet_verified"],
["superside.com","lever","website_board_link",11,10,1,1,105,"dual_blitzscaler"],
["svix.com","ashby","website_board_link",3,0,1,1,18,"dual_blitzscaler"],
["swayable.com","greenhouse","website_board_link",6,1,1,1,40,"dual_blitzscaler"],
["tailor.tech","","",0,0,1,1,11,"paid_ads_no_ats"],
["tailscale.com","greenhouse","website_board_link",102,88,1,1,40,"dual_blitzscaler"],
["taktile.com","ashby","website_board_link",46,46,1,1,9,"dual_blitzscaler"],
["talkable.com","","",0,0,1,0,0,"quiet_verified"],
["tavus.io","ashby","website_board_link",19,9,1,1,51,"dual_blitzscaler"],
["tekton-dynamics.com","ashby","website_board_link",1,0,1,0,0,"stealth_hiring_zero_ads"],
["telli.com","ashby","first_party_job_id_url",14,1,1,1,3,"dual_blitzscaler"],
["tempo.fit","greenhouse","website_script_json_url",4,0,1,1,20,"dual_blitzscaler"],
["temporal.io","ashby","first_party_job_id_url",98,98,1,1,40,"dual_blitzscaler"],
["tenderd.com","","",0,0,1,1,16,"paid_ads_no_ats"],
["tenderly.co","","",0,0,1,0,0,"quiet_verified"],
["tennr.com","ashby","website_board_link",29,24,1,1,56,"dual_blitzscaler"],
["termii.com","","",0,0,1,1,4,"paid_ads_no_ats"],
["tesorio.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["thinkbright.mx","","",0,0,1,0,0,"quiet_verified"],
["thirdweb.com","","",0,0,1,0,0,"quiet_verified"],
["thndr.app","ashby","website_board_link",16,9,1,0,0,"stealth_hiring_zero_ads"],
["thriveagric.com","","",0,0,1,0,0,"quiet_verified"],
["throxy.com","","",0,0,1,0,0,"quiet_verified"],
["timescale.com","","",0,0,1,0,0,"quiet_verified"],
["titan.com","ashby","website_board_link",13,0,1,1,11,"dual_blitzscaler"],
["todoscomemos.com","","",0,0,1,0,0,"quiet_verified"],
["together.ai","","",0,0,1,1,40,"paid_ads_no_ats"],
["tokenterminal.com","","",0,0,1,0,0,"quiet_verified"],
["toplinepro.com","ashby","website_board_link",6,0,1,1,5,"dual_blitzscaler"],
["touchandpay.me","","",0,0,1,0,0,"quiet_verified"],
["tovala.com","lever","website_redirect",15,1,0,0,0,"hiring_ads_unprobed"],
["tractian.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["transmitsecurity.com","greenhouse","job_url_domain",9,1,0,0,0,"hiring_ads_unprobed"],
["treasuryprime.com","","",0,0,1,1,20,"paid_ads_no_ats"],
["treinta.co","","",0,0,1,0,0,"quiet_verified"],
["tremendous.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["triomics.com","ashby","website_board_link",10,4,1,0,0,"stealth_hiring_zero_ads"],
["trmlabs.com","ashby","first_party_job_id_url",80,78,1,1,40,"dual_blitzscaler"],
["truelinkfinancial.com","ashby","website_board_link",4,4,1,1,40,"dual_blitzscaler"],
["truora.com","","",0,0,1,1,2,"paid_ads_no_ats"],
["tryfinch.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["tryglimpse.com","","",0,0,1,1,9,"paid_ads_no_ats"],
["tryjeeves.com","","",0,0,1,1,19,"paid_ads_no_ats"],
["tryriot.com","","",0,0,1,1,2,"paid_ads_no_ats"],
["trysalient.com","ashby","website_board_link",14,1,1,1,7,"dual_blitzscaler"],
["trytoku.com","","",0,0,1,0,0,"quiet_verified"],
["tuesdaylabs.com","ashby","website_board_link",1,0,1,0,0,"stealth_hiring_zero_ads"],
["turnkey.com","","",0,0,1,1,18,"paid_ads_no_ats"],
["twilio.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["ubits.com","","",0,0,1,0,0,"quiet_verified"],
["understoodcare.com","greenhouse","website_board_link",3,3,1,1,1,"dual_blitzscaler"],
["uniswap.org","","",0,0,1,1,40,"paid_ads_no_ats"],
["upequity.com","","",0,0,1,1,39,"paid_ads_no_ats"],
["uplane.com","ashby","website_board_link",17,4,1,0,0,"stealth_hiring_zero_ads"],
["upstash.com","","",0,0,1,0,0,"quiet_verified"],
["urbankisaan.com","","",0,0,1,0,0,"quiet_verified"],
["useagave.com","","",0,0,1,0,0,"quiet_verified"],
["useflai.com","ashby","website_board_link",19,14,0,0,0,"hiring_ads_unprobed"],
["useparagon.com","ashby","website_board_link",1,1,1,1,40,"dual_blitzscaler"],
["usepylon.com","","",0,0,1,1,120,"paid_ads_no_ats"],
["usergems.com","greenhouse","website_board_link",5,3,1,1,20,"dual_blitzscaler"],
["usesimple.ai","ashby","website_board_link",9,0,1,1,4,"dual_blitzscaler"],
["usestable.com","ashby","website_board_link",7,5,1,1,40,"dual_blitzscaler"],
["usul.com","ashby","website_board_link",7,0,1,0,0,"stealth_hiring_zero_ads"],
["vahan.ai","","",0,0,1,0,0,"quiet_verified"],
["vanta.com","","",0,0,1,1,120,"paid_ads_no_ats"],
["vapi.ai","ashby","website_board_link",4,4,1,1,79,"dual_blitzscaler"],
["variance.com","ashby","website_board_link",9,0,1,0,0,"stealth_hiring_zero_ads"],
["vector.co","greenhouse","website_board_link",9,0,0,0,0,"hiring_ads_unprobed"],
["vendease.com","","",0,0,1,0,0,"quiet_verified"],
["veracode.com","greenhouse","job_url_domain",12,8,0,0,0,"hiring_ads_unprobed"],
["vercel.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["vergesense.com","lever","website_board_link",3,3,1,1,13,"dual_blitzscaler"],
["veriff.com","greenhouse","seed_bundle",6,4,1,1,115,"dual_blitzscaler"],
["verihubs.com","","",0,0,1,1,1,"paid_ads_no_ats"],
["veritus.com","ashby","website_board_link",3,2,1,1,3,"dual_blitzscaler"],
["versemedical.com","ashby","website_board_link",32,32,1,0,0,"stealth_hiring_zero_ads"],
["vertofx.com","","",0,0,1,0,0,"quiet_verified"],
["veryfi.com","","",0,0,1,1,34,"paid_ads_no_ats"],
["vetcove.com","","",0,0,1,0,0,"quiet_verified"],
["vidyard.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["vitablehealth.com","ashby","website_board_link",7,7,0,0,0,"hiring_ads_unprobed"],
["vitalize.care","ashby","website_board_link",14,14,1,0,0,"stealth_hiring_zero_ads"],
["voize.de","","",0,0,1,0,0,"quiet_verified"],
["voltalabs.com","lever","website_board_link",5,1,0,0,0,"hiring_ads_unprobed"],
["vori.com","ashby","website_board_link",11,4,1,0,0,"stealth_hiring_zero_ads"],
["vouch.us","","",0,0,1,1,20,"paid_ads_no_ats"],
["wafer.ai","ashby","website_board_link",10,0,1,0,0,"stealth_hiring_zero_ads"],
["wallbit.io","ashby","website_board_link",1,1,0,0,0,"hiring_ads_unprobed"],
["wandb.ai","","",0,0,1,1,13,"paid_ads_no_ats"],
["warp.co","ashby","website_board_link",18,1,1,1,6,"dual_blitzscaler"],
["wave.com","","",0,0,1,0,0,"quiet_verified"],
["weaviate.io","","",0,0,1,0,0,"quiet_verified"],
["webflow.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["weekend.com","ashby","website_board_link",1,1,1,1,13,"dual_blitzscaler"],
["whitelabgx.com","","",0,0,1,0,0,"quiet_verified"],
["wintermute.com","","",0,0,1,0,0,"quiet_verified"],
["wise.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["within.ai","","",0,0,1,1,3,"paid_ads_no_ats"],
["wiz.io","","",0,0,1,1,40,"paid_ads_no_ats"],
["wonderly.com","","",0,0,1,1,15,"paid_ads_no_ats"],
["workato.com","greenhouse","job_url_domain",37,0,0,0,0,"hiring_ads_unprobed"],
["workday.com","workday","website_board_link",40,4,0,0,0,"hiring_ads_unprobed"],
["wormhole.com","","",0,0,1,0,0,"quiet_verified"],
["writer.com","ashby","website_board_link",46,46,1,1,40,"dual_blitzscaler"],
["xendit.co","","",0,0,1,0,0,"quiet_verified"],
["ycombinator.com","","",0,0,1,0,0,"quiet_verified"],
["z1.app","","",0,0,1,0,0,"quiet_verified"],
["zapier.com","ashby","website_board_link",2,2,1,1,40,"dual_blitzscaler"],
["zayo.com","workday","website_board_link",40,15,0,0,0,"hiring_ads_unprobed"],
["zeit-ai.com","ashby","website_board_link",7,0,1,0,0,"stealth_hiring_zero_ads"],
["zeitview.com","","",0,0,1,1,10,"paid_ads_no_ats"],
["zendesk.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["zeplin.io","","",0,0,1,1,2,"paid_ads_no_ats"],
["zeroheight.com","","",0,0,1,1,14,"paid_ads_no_ats"],
["ziina.com","ashby","website_board_link",10,2,1,0,0,"stealth_hiring_zero_ads"],
["ziphq.com","","",0,0,1,1,27,"paid_ads_no_ats"],
["zippi.com.br","","",0,0,1,0,0,"quiet_verified"],
["zscaler.com","","",0,0,1,1,40,"paid_ads_no_ats"],
["zuddl.com","","",0,0,1,1,19,"paid_ads_no_ats"]]},
"contact":{"email":"tibo95271@gmail.com","issue_base":"https://github.com/tibo-official/polyedge-audit/issues/new","issue_template":"sample-quote-request.yml"},
"poly_audit_sample":{"columns":["leaderboard_rank","copy_eligible","conversion_events","split_events","merge_events","arb_noise_ratio","two_sided_condition_ratio","nominal_pre_fee_roi_pct","primary_disqualification"],"rows":[[58,1,0,0,0,0.0,0.0,11.4672,""],
[82,1,0,0,0,0.0,0.0625,98.7673,""],
[91,0,0,0,0,0.0,0.3,null,"TWO_SIDED_MARKET_MAKER"],
[95,0,0,0,0,0.0,0.090909,-100.0,"HFT_SCALPER_HOLD_UNDER_180S"],
[109,1,0,0,27,0.067669,0.0,29.8082,""],
[118,1,0,0,0,0.0,0.0,26.6161,""],
[118,0,0,0,0,0.0,0.0,100.0,"INSUFFICIENT_CLOSED_POSITIONS_FOR_EDGE"],
[138,0,0,0,0,0.0,1.0,0.0,"TWO_SIDED_MARKET_MAKER"],
[139,1,0,0,0,0.0,0.0,41.6572,""],
[155,1,0,0,0,0.0,0.048544,44.9211,""],
[162,1,0,2,3,0.012563,0.208333,-0.0988,""],
[162,0,0,0,0,0.0,0.0,-100.0,"INSUFFICIENT_HISTORICAL_EDGE"],
[168,1,0,0,0,0.0,0.178571,46.8261,""],
[170,1,0,0,0,0.0,0.0,41.2153,""],
[178,1,0,0,0,0.0,0.0,100.6037,""]]},
"poly_preview":{"columns":["sample_id","rank_tier","sector","deep_tier","post_fee_net_pnl_usd","post_fee_roi_pct","net_win_rate_pct","copy_pnl_500ms_usd","copy_pnl_2000ms_usd","fee_illusion_flag","maker_rebate_dependent_flag","wash_anomaly_flag"],"rows":[["PS-001","1-200","crypto","disqualified_mm_arb",-23,-125,0,-23,-23,0,0,0],
["PS-002","1-200","crypto","disqualified_mm_arb",310,2,75,270,220,0,0,0],
["PS-003","1-200","macro","disqualified_mm_arb",31,7,97,31,31,0,0,0],
["PS-004","1-200","multi_sector","disqualified_mm_arb",-140,-92,11,-140,-140,0,0,0],
["PS-005","1-200","multi_sector","disqualified_mm_arb",-1500,-27,14,-1500,-1500,0,0,0],
["PS-006","1-200","multi_sector","fee_illusion",-5000,-55,15,-5000,-5000,1,0,0],
["PS-007","1-200","sports","disqualified_mm_arb",-3900,null,null,-3900,-3900,0,0,0],
["PS-008","1-200","sports","tier_a_2s_resilient",1100000,91,91,1100000,1100000,0,0,0],
["PS-009","1-200","sports","tier_a_2s_resilient",31000,56,84,31000,31000,0,0,0],
["PS-010","1-200","sports","tier_a_2s_resilient",390,28,46,390,390,0,0,0],
["PS-011","1-200","sports","tier_a_2s_resilient",53000,20,91,53000,53000,0,0,0],
["PS-012","1-200","sports","tier_a_2s_resilient",9400,98,85,9400,9400,0,0,0],
["PS-013","1-200","sports","tier_c_100ms_fragile",-27000,-58,51,-27000,-27000,0,0,0],
["PS-014","1-200","sports","tier_c_100ms_fragile",-940,-2,70,-940,-940,0,0,0],
["PS-015","1-200","unclassified","fee_illusion",-390,-7,58,-390,-400,1,0,0],
["PS-016","201+","crypto","disqualified_mm_arb",-1400,-21,38,-1400,-1400,0,0,0],
["PS-017","201+","crypto","disqualified_mm_arb",-960,-10,90,-960,-970,0,0,0],
["PS-018","201+","crypto","disqualified_mm_arb",260,98,87,260,260,0,0,0],
["PS-019","201+","crypto","disqualified_mm_arb",280,13,93,270,270,0,0,0],
["PS-020","201+","crypto","fee_illusion",-1300,-4,95,-1300,-1400,1,0,0],
["PS-021","201+","crypto","fee_illusion",-170000,-49,50,-170000,-170000,1,0,0],
["PS-022","201+","crypto","fee_illusion",-220,-4,95,-230,-230,1,0,0],
["PS-023","201+","crypto","fee_illusion",-3.6,-2,40,-3.7,-3.8,1,0,0],
["PS-024","201+","crypto","fee_illusion",-7.2,-2,54,-7.4,-7.5,1,0,0],
["PS-025","201+","crypto","fee_illusion",-87,-4,41,-88,-89,1,0,0],
["PS-026","201+","crypto","rebate_farmer",-260,-8,57,-270,-270,0,1,0],
["PS-027","201+","crypto","rebate_farmer",1200,55,91,1200,1200,0,1,0],
["PS-028","201+","crypto","tier_a_2s_resilient",69,3,92,67,66,0,0,0],
["PS-029","201+","crypto","tier_c_100ms_fragile",-110,-9,45,-110,-110,0,0,0],
["PS-030","201+","crypto","tier_c_100ms_fragile",-420,-27,55,-420,-420,0,0,0],
["PS-031","201+","crypto","tier_c_100ms_fragile",-47,-27,66,-47,-47,0,0,0],
["PS-032","201+","crypto","tier_c_100ms_fragile",-62,-30,37,-62,-62,0,0,0],
["PS-033","201+","crypto","tier_c_100ms_fragile",-850,-29,60,-850,-850,0,0,0],
["PS-034","201+","culture","disqualified_mm_arb",-0.046,null,null,-0.046,-0.046,0,0,0],
["PS-035","201+","culture","disqualified_mm_arb",-0.063,null,null,-0.063,-0.063,0,0,0],
["PS-036","201+","culture","disqualified_mm_arb",1.6,67,49,1.6,1.6,0,0,0],
["PS-037","201+","culture","disqualified_mm_arb",7,6,99,7,7,0,0,0],
["PS-038","201+","culture","tier_a_2s_resilient",19000,102,91,19000,19000,0,0,0],
["PS-039","201+","macro","disqualified_mm_arb",-1.1,null,null,-1.1,-1.1,0,0,0],
["PS-040","201+","macro","disqualified_mm_arb",-1100,-43,38,-1100,-1100,0,0,0],
["PS-041","201+","macro","disqualified_mm_arb",-120,null,null,-120,-120,0,0,0],
["PS-042","201+","macro","disqualified_mm_arb",-160,-31,60,-160,-160,0,0,0],
["PS-043","201+","macro","disqualified_mm_arb",-1800,-90,4,-1800,-1800,0,0,0],
["PS-044","201+","macro","disqualified_mm_arb",-230,-43,19,-230,-230,0,0,0],
["PS-045","201+","macro","disqualified_mm_arb",-570,-105,0,-570,-570,0,0,0],
["PS-046","201+","macro","disqualified_mm_arb",130000,269,95,130000,130000,0,0,0],
["PS-047","201+","macro","disqualified_mm_arb",43000,9,100,43000,43000,0,0,0],
["PS-048","201+","macro","wash_suspect",0,0,0,-2000,-3900,0,1,1],
["PS-049","201+","multi_sector","disqualified_mm_arb",-0.18,null,null,-0.18,-0.18,0,0,0],
["PS-050","201+","multi_sector","disqualified_mm_arb",-12,-23,7,-12,-12,0,0,0],
["PS-051","201+","multi_sector","disqualified_mm_arb",4.1,6855,0,4.1,4.1,0,0,0],
["PS-052","201+","multi_sector","fee_illusion",-0.27,-6,55,-0.27,-0.27,1,0,0],
["PS-053","201+","multi_sector","fee_illusion",-6.3,-21,5,-6.3,-6.3,1,0,0],
["PS-054","201+","multi_sector","fee_illusion",-650,-2,98,-660,-680,1,0,0],
["PS-055","201+","multi_sector","fee_illusion",-780,-1,81,-780,-780,1,0,0],
["PS-056","201+","multi_sector","rebate_farmer",-2900,-125,0,-2900,-2900,0,1,0],
["PS-057","201+","multi_sector","tier_a_2s_resilient",130,14,94,130,130,0,0,0],
["PS-058","201+","politics","disqualified_mm_arb",-1,-1225,0,-1,-1,0,0,0],
["PS-059","201+","politics","disqualified_mm_arb",-100,-108,0,-100,-100,0,0,0],
["PS-060","201+","politics","disqualified_mm_arb",-100,-17,75,-100,-100,0,0,0],
["PS-061","201+","politics","disqualified_mm_arb",-4300,-45,39,-4300,-4300,0,0,0],
["PS-062","201+","politics","disqualified_mm_arb",-47000,-100,0,-47000,-47000,0,0,0],
["PS-063","201+","politics","disqualified_mm_arb",-620,0,32,-630,-640,0,0,0],
["PS-064","201+","politics","disqualified_mm_arb",-870,-84,9,-870,-870,0,0,0],
["PS-065","201+","politics","disqualified_mm_arb",120000,66,50,120000,120000,0,0,0],
["PS-066","201+","politics","disqualified_mm_arb",1500,11,37,1400,1400,0,0,0],
["PS-067","201+","politics","disqualified_mm_arb",33000,152,29,33000,33000,0,0,0],
["PS-068","201+","politics","fee_illusion",-3600,-4,87,-3600,-3600,1,0,0],
["PS-069","201+","politics","wash_suspect",0,0,0,-3.9,-7.7,0,1,1],
["PS-070","201+","sports","disqualified_mm_arb",-15000,-53,27,-15000,-15000,0,0,0],
["PS-071","201+","sports","disqualified_mm_arb",-2000,-21,26,-2000,-2000,0,0,0],
["PS-072","201+","sports","disqualified_mm_arb",110000,355,100,110000,110000,0,0,0],
["PS-073","201+","sports","disqualified_mm_arb",180000,88,95,180000,180000,0,0,0],
["PS-074","201+","sports","disqualified_mm_arb",26,30,34,26,26,0,0,0],
["PS-075","201+","sports","fee_illusion",-1000,-4,95,-1100,-1100,1,0,0],
["PS-076","201+","sports","fee_illusion",-1000,-6,90,-1000,-1000,1,0,0],
["PS-077","201+","sports","rebate_farmer",1400,26,33,1400,1400,0,1,0],
["PS-078","201+","sports","rebate_farmer",18000,81,49,18000,18000,0,1,0],
["PS-079","201+","sports","tier_a_2s_resilient",150,18,50,150,150,0,0,0],
["PS-080","201+","sports","tier_a_2s_resilient",1800,31,92,1800,1800,0,0,0],
["PS-081","201+","sports","tier_a_2s_resilient",240,2,55,240,240,0,0,0],
["PS-082","201+","sports","tier_a_2s_resilient",570,53,74,570,570,0,0,0],
["PS-083","201+","sports","tier_a_2s_resilient",72000,34,67,72000,72000,0,0,0],
["PS-084","201+","sports","tier_a_2s_resilient",75000,60,68,75000,75000,0,0,0],
["PS-085","201+","sports","tier_c_100ms_fragile",-12000,-10,70,-12000,-12000,0,0,0],
["PS-086","201+","sports","tier_c_100ms_fragile",-13000,-23,52,-13000,-13000,0,0,0],
["PS-087","201+","sports","tier_c_100ms_fragile",-480,-11,60,-480,-480,0,0,0],
["PS-088","201+","sports","tier_c_100ms_fragile",-810000,-15,50,-810000,-810000,0,0,0],
["PS-089","201+","tech_ai","disqualified_mm_arb",-0.71,null,null,-0.71,-0.71,0,0,0],
["PS-090","201+","tech_ai","disqualified_mm_arb",-3.3,null,null,-3.3,-3.3,0,0,0],
["PS-091","201+","tech_ai","disqualified_mm_arb",-44,-106,0,-44,-44,0,0,0],
["PS-092","201+","tech_ai","disqualified_mm_arb",29000,43,75,29000,29000,0,0,0],
["PS-093","201+","tech_ai","disqualified_mm_arb",48,96,84,48,48,0,0,0],
["PS-094","201+","tech_ai","disqualified_mm_arb",6500,43,89,6300,6200,0,0,0],
["PS-095","201+","tech_ai","fee_illusion",-220000,-27,18,-220000,-230000,1,1,0],
["PS-096","201+","tech_ai","rebate_farmer",-120,null,null,-120,-120,0,1,0],
["PS-097","201+","tech_ai","rebate_farmer",-260000,-11,20,-270000,-290000,0,1,0],
["PS-098","201+","tech_ai","rebate_farmer",-310,-122,0,-310,-310,0,1,0],
["PS-099","201+","tech_ai","rebate_farmer",-600,-1063,0,-600,-600,0,1,0],
["PS-100","201+","tech_ai","tier_c_100ms_fragile",-310,-2,74,-310,-320,0,0,0],
["PS-101","201+","unclassified","disqualified_mm_arb",0,null,null,0,0,0,0,0],
["PS-102","201+","unclassified","rebate_farmer",-6,null,null,-6,-6,0,1,0],
["PS-103","201+","unclassified","rebate_farmer",0,null,null,0,0,0,1,0]],"sectors":["crypto","culture","macro","multi_sector","politics","sports","tech_ai"]},
"quadrants":[{"best_fit_slice":"b2b-intent-25:quadrant:dual_blitzscaler","key":"dual_blitzscaler","label":"Dual blitzscaler: hiring + active Google Ads","sample_domains":208},{"best_fit_slice":"ats-snapshot-25:quadrant:stealth_hiring_zero_ads","key":"stealth_hiring_zero_ads","label":"Stealth hiring: open roles, verified zero ads","sample_domains":100},{"best_fit_slice":"ats-snapshot-25:quadrant:hiring_ads_unprobed","key":"hiring_ads_unprobed","label":"Hiring, Google Ads not yet probed","sample_domains":104},{"best_fit_slice":"ads-radar-25:catalog:field14_domain_bound","key":"paid_ads_no_ats","label":"Paid ads, no open ATS roles","sample_domains":246},{"best_fit_slice":"b2b-intent-25:quadrant:quiet_verified","key":"quiet_verified","label":"Quiet: no open roles, verified zero ads","sample_domains":214}],"rails":[{"asset":"USDC","chain_id":8453,"chain_label":"Base","contract_address":"0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913","contract_address_masked":"0x8335...2913","decimals":6,"family":"evm","key":"base-usdc","label":"Base \u2014 USDC","network":"base"},{"asset":"USDT","chain_id":8453,"chain_label":"Base","contract_address":"0xfde4C96c8593536E31F229EA8f37b2ADa2699bb2","contract_address_masked":"0xfde4...9bb2","decimals":6,"family":"evm","key":"base-usdt","label":"Base \u2014 USDT","network":"base"},{"asset":"USDC","chain_id":42161,"chain_label":"Arbitrum One","contract_address":"0xaf88d065e77c8cC2239327C5EDb3A432268e5831","contract_address_masked":"0xaf88...5831","decimals":6,"family":"evm","key":"arbitrum-usdc","label":"Arbitrum \u2014 USDC","network":"arbitrum"},{"asset":"USDT","chain_id":42161,"chain_label":"Arbitrum One","contract_address":"0xFd086bC7CD5C481DCC9C85ebE478A1C0b69FCbb9","contract_address_masked":"0xFd08...Cbb9","decimals":6,"family":"evm","key":"arbitrum-usdt","label":"Arbitrum \u2014 USDT","network":"arbitrum"},{"asset":"USDC","chain_id":137,"chain_label":"Polygon PoS","contract_address":"0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359","contract_address_masked":"0x3c49...3359","decimals":6,"family":"evm","key":"polygon-usdc","label":"Polygon \u2014 USDC","network":"polygon"},{"asset":"USDT","chain_id":137,"chain_label":"Polygon PoS","contract_address":"0xc2132D05D31c914a87C6611C10748AEb04B58e8F","contract_address_masked":"0xc213...8e8F","decimals":6,"family":"evm","key":"polygon-usdt","label":"Polygon \u2014 USDT","network":"polygon"},{"asset":"USDC","chain_id":null,"chain_label":"Solana","contract_address":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v","contract_address_masked":"EPjFWd...Dt1v","decimals":6,"family":"solana","key":"solana-usdc","label":"Solana \u2014 USDC","network":"solana"},{"asset":"USDT","chain_id":null,"chain_label":"Tron (TRC-20)","contract_address":"TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t","contract_address_masked":"TR7NHq...Lj6t","decimals":6,"family":"tron","key":"tron-usdt","label":"Tron (TRC-20) \u2014 USDT","network":"tron"}],"recommend":{"b2b_matrix_slice":"b2b-intent-matrix:catalog:all_quadrants","b2b_sku_cap":25,"poly_clean_tiers":["tier_a_2s_resilient","tier_b_500ms_only","tier_c_100ms_fragile"],"poly_default_slice":"poly-audit-50:cohort:latency_2s_resilient","poly_negrisk_slice":"poly-audit-50:cohort:trap_mm_arb_wash"},
"sample_csvs":{"ads-radar-25-sample.csv":{"data_rows":20,"sha256":"4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa"},
"ats-snapshot-25-sample.csv":{"data_rows":20,"sha256":"164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64"},
"b2b-verified-coverage.csv":{"data_rows":872,"sha256":"df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7"},
"poly-audit-50-sample.csv":{"data_rows":15,"sha256":"92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d"}},
"schema":"polyedge-audit-target-matcher-catalog/v1","skus":[{"code":"POLY-AUDIT-50","default_slice":"poly-audit-50:cohort:latency_2s_resilient","price_usd":49,"title":"POLY-AUDIT-50 \u2014 Polymarket copy-decay wallet audit","unit":"wallets"},{"code":"B2B-INTENT-25","default_slice":"b2b-intent-25:platform:ashby","price_usd":59,"title":"B2B-INTENT-25 \u2014 hiring x Google Ads GTM intent matrix","unit":"companies"},{"code":"ATS-SNAPSHOT-25","default_slice":"ats-snapshot-25:platform:ashby","price_usd":39,"title":"ATS-SNAPSHOT-25 \u2014 verified ATS job-board snapshot","unit":"companies"},{"code":"ADS-RADAR-25","default_slice":"ads-radar-25:catalog:field14_domain_bound","price_usd":59,"title":"ADS-RADAR-25 \u2014 Field 14 domain-bound US Paid Search Ads creative radar","unit":"creatives"},{"code":"B2B-INTENT-MATRIX","default_slice":"b2b-intent-matrix:catalog:all_quadrants","price_usd":149,"title":"B2B-INTENT-MATRIX \u2014 full 872-domain hiring x US Paid Search Ads GTM matrix","unit":"companies"}],"slices":[{"catalog_universe_rows":454,"catalog_universe_unit":"Field-14 active ad domains","dimension":"catalog","id":"ads-radar-25:catalog:field14_domain_bound","label":"Field 14 domain-bound US Paid Search Ads creatives","matched_total":20,"preview_slice_rows":12,"price_usd":59,"scope":"ADS-F14","sku":"ADS-RADAR-25","value":"field14_domain_bound"},{"dimension":"platform","id":"ats-snapshot-25:platform:ashby","label":"Ashby","matched_total":275,"preview_slice_rows":12,"price_usd":39,"scope":"ATS-ASHBY","sku":"ATS-SNAPSHOT-25","value":"ashby"},{"dimension":"platform","id":"ats-snapshot-25:platform:greenhouse","label":"Greenhouse","matched_total":107,"preview_slice_rows":12,"price_usd":39,"scope":"ATS-GREENHOUSE","sku":"ATS-SNAPSHOT-25","value":"greenhouse"},{"dimension":"platform","id":"ats-snapshot-25:platform:lever","label":"Lever","matched_total":21,"preview_slice_rows":12,"price_usd":39,"scope":"ATS-LEVER","sku":"ATS-SNAPSHOT-25","value":"lever"},{"dimension":"platform","id":"ats-snapshot-25:platform:workday","label":"Workday","matched_total":9,"preview_slice_rows":9,"price_usd":39,"scope":"ATS-WORKDAY","sku":"ATS-SNAPSHOT-25","value":"workday"},{"dimension":"quadrant","id":"ats-snapshot-25:quadrant:dual_blitzscaler","label":"Dual blitzscaler: hiring + active Google Ads","matched_total":208,"preview_slice_rows":12,"price_usd":39,"scope":"GTM-DUAL","sku":"ATS-SNAPSHOT-25","value":"dual_blitzscaler"},{"dimension":"quadrant","id":"ats-snapshot-25:quadrant:hiring_ads_unprobed","label":"Hiring, Google Ads not yet probed","matched_total":104,"preview_slice_rows":12,"price_usd":39,"scope":"GTM-UNPROBED","sku":"ATS-SNAPSHOT-25","value":"hiring_ads_unprobed"},{"dimension":"quadrant","id":"ats-snapshot-25:quadrant:paid_ads_no_ats","label":"Paid ads, no open ATS roles","matched_total":0,"preview_slice_rows":0,"price_usd":39,"scope":"GTM-ADSONLY","sku":"ATS-SNAPSHOT-25","value":"paid_ads_no_ats"},{"dimension":"quadrant","id":"ats-snapshot-25:quadrant:quiet_verified","label":"Quiet: no open roles, verified zero ads","matched_total":0,"preview_slice_rows":0,"price_usd":39,"scope":"GTM-QUIET","sku":"ATS-SNAPSHOT-25","value":"quiet_verified"},{"dimension":"quadrant","id":"ats-snapshot-25:quadrant:stealth_hiring_zero_ads","label":"Stealth hiring: open roles, verified zero ads","matched_total":100,"preview_slice_rows":12,"price_usd":39,"scope":"GTM-STEALTH","sku":"ATS-SNAPSHOT-25","value":"stealth_hiring_zero_ads"},{"dimension":"platform","id":"b2b-intent-25:platform:ashby","label":"Ashby","matched_total":275,"preview_slice_rows":12,"price_usd":59,"scope":"ATS-ASHBY","sku":"B2B-INTENT-25","value":"ashby"},{"dimension":"platform","id":"b2b-intent-25:platform:greenhouse","label":"Greenhouse","matched_total":107,"preview_slice_rows":12,"price_usd":59,"scope":"ATS-GREENHOUSE","sku":"B2B-INTENT-25","value":"greenhouse"},{"dimension":"platform","id":"b2b-intent-25:platform:lever","label":"Lever","matched_total":21,"preview_slice_rows":12,"price_usd":59,"scope":"ATS-LEVER","sku":"B2B-INTENT-25","value":"lever"},{"dimension":"platform","id":"b2b-intent-25:platform:workday","label":"Workday","matched_total":9,"preview_slice_rows":9,"price_usd":59,"scope":"ATS-WORKDAY","sku":"B2B-INTENT-25","value":"workday"},{"dimension":"quadrant","id":"b2b-intent-25:quadrant:dual_blitzscaler","label":"Dual blitzscaler: hiring + active Google Ads","matched_total":208,"preview_slice_rows":12,"price_usd":59,"scope":"GTM-DUAL","sku":"B2B-INTENT-25","value":"dual_blitzscaler"},{"dimension":"quadrant","id":"b2b-intent-25:quadrant:hiring_ads_unprobed","label":"Hiring, Google Ads not yet probed","matched_total":104,"preview_slice_rows":12,"price_usd":59,"scope":"GTM-UNPROBED","sku":"B2B-INTENT-25","value":"hiring_ads_unprobed"},{"dimension":"quadrant","id":"b2b-intent-25:quadrant:paid_ads_no_ats","label":"Paid ads, no open ATS roles","matched_total":245,"preview_slice_rows":12,"price_usd":59,"scope":"GTM-ADSONLY","sku":"B2B-INTENT-25","value":"paid_ads_no_ats"},{"dimension":"quadrant","id":"b2b-intent-25:quadrant:quiet_verified","label":"Quiet: no open roles, verified zero ads","matched_total":214,"preview_slice_rows":12,"price_usd":59,"scope":"GTM-QUIET","sku":"B2B-INTENT-25","value":"quiet_verified"},{"dimension":"quadrant","id":"b2b-intent-25:quadrant:stealth_hiring_zero_ads","label":"Stealth hiring: open roles, verified zero ads","matched_total":100,"preview_slice_rows":12,"price_usd":59,"scope":"GTM-STEALTH","sku":"B2B-INTENT-25","value":"stealth_hiring_zero_ads"},{"catalog_universe_rows":872,"catalog_universe_unit":"verified B2B domains","dimension":"catalog","id":"b2b-intent-matrix:catalog:all_quadrants","label":"All 5 GTM quadrants (preview: top 12 dual-covered ATS + Ads domains)","matched_total":872,"preview_slice_rows":12,"price_usd":149,"scope":"GTM-ALL","sku":"B2B-INTENT-MATRIX","value":"all_quadrants"},{"dimension":"cohort","id":"poly-audit-50:cohort:latency_100ms_fragile","label":"Latency: edge gone by 500ms","matched_total":19,"preview_slice_rows":12,"price_usd":49,"scope":"COH-100MS","sku":"POLY-AUDIT-50","value":"latency_100ms_fragile"},{"dimension":"cohort","id":"poly-audit-50:cohort:latency_2s_resilient","label":"Latency: edge survives 2s copy delay","matched_total":128,"preview_slice_rows":12,"price_usd":49,"scope":"COH-2S","sku":"POLY-AUDIT-50","value":"latency_2s_resilient"},{"dimension":"cohort","id":"poly-audit-50:cohort:latency_500ms_only","label":"Latency: survives 500ms, decays by 2s","matched_total":0,"preview_slice_rows":0,"price_usd":49,"scope":"COH-500MS","sku":"POLY-AUDIT-50","value":"latency_500ms_only"},{"dimension":"cohort","id":"poly-audit-50:cohort:trap_fee_illusion","label":"Trap: fee illusion (profit only pre-fee)","matched_total":149,"preview_slice_rows":12,"price_usd":49,"scope":"COH-FEE","sku":"POLY-AUDIT-50","value":"trap_fee_illusion"},{"dimension":"cohort","id":"poly-audit-50:cohort:trap_mm_arb_wash","label":"Trap: two-sided MM / arb / wash volume","matched_total":555,"preview_slice_rows":12,"price_usd":49,"scope":"COH-MMWASH","sku":"POLY-AUDIT-50","value":"trap_mm_arb_wash"},{"dimension":"cohort","id":"poly-audit-50:cohort:trap_rebate_farmer","label":"Trap: maker-rebate farmer","matched_total":126,"preview_slice_rows":12,"price_usd":49,"scope":"COH-REBATE","sku":"POLY-AUDIT-50","value":"trap_rebate_farmer"},{"dimension":"sector","id":"poly-audit-50:sector:crypto","label":"Crypto","matched_total":306,"preview_slice_rows":12,"price_usd":49,"scope":"SEC-CRYPTO","sku":"POLY-AUDIT-50","value":"crypto"},{"dimension":"sector","id":"poly-audit-50:sector:culture","label":"Culture","matched_total":5,"preview_slice_rows":5,"price_usd":49,"scope":"SEC-CULTURE","sku":"POLY-AUDIT-50","value":"culture"},{"dimension":"sector","id":"poly-audit-50:sector:macro","label":"Macro / Fed","matched_total":11,"preview_slice_rows":11,"price_usd":49,"scope":"SEC-MACRO","sku":"POLY-AUDIT-50","value":"macro"},{"dimension":"sector","id":"poly-audit-50:sector:multi_sector","label":"Multi-Sector","matched_total":14,"preview_slice_rows":12,"price_usd":49,"scope":"SEC-MULTI","sku":"POLY-AUDIT-50","value":"multi_sector"},{"dimension":"sector","id":"poly-audit-50:sector:politics","label":"Politics","matched_total":84,"preview_slice_rows":12,"price_usd":49,"scope":"SEC-POLITICS","sku":"POLY-AUDIT-50","value":"politics"},{"dimension":"sector","id":"poly-audit-50:sector:sports","label":"Sports","matched_total":359,"preview_slice_rows":12,"price_usd":49,"scope":"SEC-SPORTS","sku":"POLY-AUDIT-50","value":"sports"},{"dimension":"sector","id":"poly-audit-50:sector:tech_ai","label":"Tech & AI","matched_total":15,"preview_slice_rows":12,"price_usd":49,"scope":"SEC-TECHAI","sku":"POLY-AUDIT-50","value":"tech_ai"}],"snapshot_utc":"2026-12-26T12:34:22Z","source_sample_slices_sha256":"4404f0ff1ab013f0bf088dd450583aaa965a1cb2c58ab9b30f9a47a9126f2969","totals":{"b2b_domains":872,"poly_audit_sample_rows":15,"poly_preview_profiles":103,"poly_verified_conserved_wallets":977,"preview_rows_total":346,"rails":8,"skus":5,"slices":33}}"""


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
TOTALS = EMBEDDED["totals"]
SKU_BY_CODE = dict((s["code"], s) for s in EMBEDDED["skus"])
SLICES = dict((s["id"], s) for s in EMBEDDED["slices"])
RAILS = EMBEDDED["rails"]
RAIL_BY_KEY = dict((r["key"], r) for r in RAILS)
QUADRANTS = EMBEDDED["quadrants"]
QUADRANT_BY_KEY = dict((q["key"], q) for q in QUADRANTS)
QUADRANT_ORDER = [q["key"] for q in QUADRANTS]
RECOMMEND = EMBEDDED["recommend"]
B2B_COLUMNS = EMBEDDED["b2b"]["columns"]
B2B = dict((r[0], dict(zip(B2B_COLUMNS, r))) for r in EMBEDDED["b2b"]["rows"])
ATS_SAMPLE = EMBEDDED["ats_sample"]
ADS_SAMPLE = EMBEDDED["ads_sample"]
POLY_COLUMNS = EMBEDDED["poly_preview"]["columns"]
POLY_ROWS = [dict(zip(POLY_COLUMNS, r)) for r in EMBEDDED["poly_preview"]["rows"]]
POLY_SECTORS = EMBEDDED["poly_preview"]["sectors"]
POLY_AUDIT = [dict(zip(EMBEDDED["poly_audit_sample"]["columns"], r)) for r in EMBEDDED["poly_audit_sample"]["rows"]]


# ---------------------------------------------------------------- primitives

def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def canonical_dumps(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def format_micro(amount_micro):
    if isinstance(amount_micro, bool) or not isinstance(amount_micro, int) or amount_micro < 0:
        raise ValueError("amount must be a non-negative integer of micro-units")
    return "%d.%06d" % (amount_micro // MICRO, amount_micro % MICRO)


def _is_int(v):
    return type(v) is int


def fmt_num(v):
    if v is None:
        return "-"
    return "%d" % v if float(v).is_integer() else "%.1f" % v


def catalog_totals():
    """V22-04: totals re-derived from the embedded catalog content, never from the stored `totals` block."""
    return {"skus": len(SKU_BY_CODE), "slices": len(SLICES), "rails": len(RAIL_BY_KEY), "b2b_domains": len(B2B),
            "poly_preview_profiles": len(POLY_ROWS), "poly_audit_sample_rows": len(POLY_AUDIT),
            "preview_rows_total": sum(s["preview_slice_rows"] for s in SLICES.values()
                                      if _is_int(s.get("preview_slice_rows")))}


def catalog_errors():
    """V20-05 / V22-04: type-exact `totals` == `catalog_totals()` == the pinned catalog shape."""
    errs = []
    if sha256_hex(EMBEDDED_JSON.encode("utf-8")) != EMBEDDED_SHA256:
        errs.append("embedded catalog SHA-256 mismatch (file was edited)")
    if not isinstance(TOTALS, dict) or sorted(TOTALS) != sorted(TOTALS_KEYS):
        errs.append("V22-04 totals keys drifted from %s" % ",".join(TOTALS_KEYS))
        return errs
    for what, listed, unique in (("skus", EMBEDDED["skus"], SKU_BY_CODE), ("slices", EMBEDDED["slices"], SLICES),
                                 ("rails", RAILS, RAIL_BY_KEY), ("b2b rows", EMBEDDED["b2b"]["rows"], B2B)):
        if len(listed) != len(unique):
            errs.append("V22-04 catalog repeats a key in %s" % what)
    if not all(_is_int(s.get("preview_slice_rows")) and s["preview_slice_rows"] >= 0 for s in SLICES.values()):
        errs.append("V22-04 a slice preview_slice_rows is not a non-negative integer")
    derived = catalog_totals()
    pinned = {"slices": EXPECTED_SLICES, "skus": EXPECTED_SKUS, "rails": EXPECTED_RAILS,
              "preview_rows_total": EXPECTED_PREVIEW_ROWS}
    for key in sorted(derived):
        got = TOTALS[key]
        if not _is_int(got) or got != derived[key] or got != pinned.get(key, derived[key]):
            errs.append("V20-05 / V22-04 totals.%s = %r, catalog_totals %d, pinned %r"
                        % (key, got, derived[key], pinned.get(key, derived[key])))
    wallets = TOTALS["poly_verified_conserved_wallets"]
    if not _is_int(wallets) or wallets < 0:
        errs.append("V20-05 / V22-04 totals.poly_verified_conserved_wallets must be a non-negative integer")
    return errs


def network_imports(source):
    hits = []
    for node in ast.walk(ast.parse(source)):
        names = []
        if isinstance(node, ast.Import):
            names = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""] + ["%s.%s" % (node.module, a.name) for a in node.names]
        for n in names:
            if any(n == m or n.startswith(m + ".") for m in NETWORK_MODULES):
                hits.append(n)
    return sorted(set(hits))


# ---------------------------------------------------------------- targets

def normalize_target(raw):
    """URL / e-mail address / subdomain / host:port -> lowercase host without www.; (host, "") or (None, reason)."""
    t = str(raw).strip().strip("<>\"'()[]").strip()
    if not t:
        return None, "empty"
    if len(t) > 2048:
        return None, "too long"
    low = t.lower()
    for ch in _DOT_EQUIVALENTS:
        low = low.replace(ch, ".")
    if any(ord(ch) < 0x21 or ord(ch) == 0x7F or ch.isspace() for ch in low):
        return None, "whitespace or control character"
    scheme = _SCHEME_RE.match(low)
    if scheme:
        rest = low[scheme.end():]
    elif low.startswith("//"):
        rest = low[2:]
    else:
        rest = low
    # Why: V23-03 - the authority ends at the first / ? # (or \), so an '@' inside a path, query or fragment never
    # names the host (`stripe.com/login?email=user@gmail.com`); only a userinfo / bare `user@domain` '@' does.
    authority = _AUTHORITY_END_RE.split(rest, 1)[0]
    hostport = authority.rpartition("@")[2]
    if hostport.startswith("["):
        return None, "not a domain name"
    host, sep, port = hostport.partition(":")
    if sep and (not _PORT_RE.fullmatch(port) or not 1 <= int(port) <= 65535):
        return None, "invalid port"
    if not host:
        return None, "no host"
    if host.endswith(".."):
        return None, "multiple trailing dots"
    if host.endswith("."):
        host = host[:-1]
    if not host or any(not x for x in host.split(".")):
        return None, "not a domain name"
    try:
        host = host.encode("idna").decode("ascii").lower()
    except UnicodeError:
        return None, "invalid internationalized name"
    labels = host.split(".")
    if len(labels) < 2 or len(host) > 253 or not all(_LABEL_RE.fullmatch(x) for x in labels) or \
            not labels[-1][0].isalpha():
        return None, "not a domain name"
    while labels[0] == "www" and len(labels) > 2:
        labels = labels[1:]
    return ".".join(labels), ""


def match_domain(host):
    """Exact host, else the closest parent domain present in the verified sample (jobs.stripe.com -> stripe.com)."""
    labels = host.split(".")
    for i in range(len(labels) - 1):
        cand = ".".join(labels[i:])
        if cand in B2B:
            return cand, "exact" if i == 0 else "parent"
    return None, "none"


def match_side_sample(host):
    """Targets outside the coverage CSV can still appear in the ATS / Ads sample CSVs."""
    labels = host.split(".")
    for i in range(len(labels) - 1):
        cand = ".".join(labels[i:])
        if cand in ATS_SAMPLE or cand in ADS_SAMPLE:
            return cand
    return None


def is_wallet_token(tok):
    t = str(tok).strip().strip("<>\"'()[]").strip()
    return bool(_EVM_ADDR_RE.fullmatch(t) or _TRON_ADDR_RE.fullmatch(t) or _SOL_ADDR_RE.fullmatch(t) or
                re.search(r"0x[0-9a-fA-F]{4,}", t))


def split_tokens(text):
    out = []
    for line in str(text).splitlines():
        line = line.split("#", 1)[0]
        out.extend(t for t in re.split(r"[\s,;]+", line) if t)
    return out


def read_domains_file(path):
    # Why: V23-05 - one fd opened without following a final symlink is type-checked and read, so the file cannot be
    # swapped (or turn out to be a FIFO / device) between the check and the read.
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(str(path), flags)
    except OSError as exc:
        if exc.errno == errno.ENOENT:
            raise CliError("INPUT_NOT_FOUND", "domains file not found")
        if exc.errno == errno.ELOOP:
            raise CliError("INPUT_NOT_REGULAR", "domains file must be a regular file, not a symlink")
        raise CliError("INPUT_UNREADABLE", "domains file cannot be opened (%s)" % (exc.strerror or "OSError"))
    try:
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise CliError("INPUT_NOT_REGULAR", "domains file must be a regular file")
            chunks, left = [], MAX_FILE_BYTES + 1
            while left > 0:
                chunk = os.read(fd, min(left, 1 << 16))
                if not chunk:
                    break
                chunks.append(chunk)
                left -= len(chunk)
        except OSError as exc:
            raise CliError("INPUT_UNREADABLE", "domains file cannot be read (%s)" % (exc.strerror or "OSError"))
    finally:
        os.close(fd)
    data = b"".join(chunks)
    if len(data) > MAX_FILE_BYTES:
        raise CliError("INPUT_TOO_LARGE", "domains file exceeds %d bytes" % MAX_FILE_BYTES)
    try:
        return split_tokens(data.decode("utf-8-sig"))
    except UnicodeDecodeError:
        raise CliError("INPUT_NOT_UTF8", "domains file must be UTF-8 text")


def new_salt():
    return "-".join(secrets.token_hex(4) for _ in range(4))


def check_salt(salt):
    if not isinstance(salt, str) or not _SALT_RE.fullmatch(salt) or not 8 <= len(salt) <= 80:
        raise CliError("BAD_SALT", "cohort salt must be 8-80 chars of [A-Za-z0-9] groups (max 16) joined by '-'")
    return salt


def cohort_hash(mode, items, salt):
    """Salted so nobody can confirm a guessed target list against the public count-only Issue."""
    payload = canonical_dumps({"schema": COHORT_SCHEMA, "mode": mode, "salt": salt, "items": sorted(set(items))})
    return sha256_hex(payload.encode("utf-8"))


def ticket_id(mode, digest):
    return "LM-%s-%s" % ("B2B" if mode == "b2b" else "POLY", digest[:10].upper())


# ---------------------------------------------------------------- quotes

def resolve_rail(value):
    rail = RAIL_BY_KEY.get(str(value or "").strip().lower())
    if rail is None:
        raise CliError("UNKNOWN_RAIL", "rail must be one of %s" % ", ".join(r["key"] for r in RAILS))
    return rail


def rail_amounts(digest, slice_id):
    """Penny-salted micro-unit amounts: 8 distinct values per (cohort, slice), each inside price + 1..9999 micro."""
    s = SLICES[slice_id]
    base = s["price_usd"] * MICRO
    taken, out = set(), []
    for rail in RAILS:
        for nonce in range(MAX_SALT_NONCE + 1):
            seed = "%s|%s|%s/%s" % (digest, slice_id, rail["network"], rail["asset"])
            if nonce:
                seed += "|%d" % nonce
            salt = 1 + int(sha256_hex(seed.encode("utf-8"))[:8], 16) % SALT_MODULUS
            if salt not in taken:
                break
        else:
            raise RuntimeError("salt space exhausted for %s" % rail["key"])
        taken.add(salt)
        out.append({"rail": rail["key"], "label": rail["label"], "asset": rail["asset"],
                    "base_amount_micro": base, "salt_micro": salt, "salt_nonce": nonce,
                    "amount_due_micro": base + salt, "amount_due": format_micro(base + salt)})
    return out


def is_live_harvest(s):
    return s["preview_slice_rows"] == 0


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


def _chain_text(rail):
    if rail["chain_id"] is not None:
        return "EVM chain_id %d" % rail["chain_id"]
    return {"solana": "Solana mainnet, SPL token", "tron": "Tron mainnet"}[rail["family"]]


def payment_instruction(ticket, rail, amount):
    """V16-02 / V20-02: one amount, one network, one asset; the token contract is never the destination."""
    return ("Payment instruction: only after the desk confirms ticket %s, send exactly %s %s on %s (%s) as one "
            "single transfer of the official %s token (contract %s) to the one-time receive address issued with "
            "that confirmed quote. Do not round, split or add network fees to this amount; it identifies this "
            "ticket and rail. The receive address arrives only inside the desk's confirmed quote reply."
            % (ticket, amount, rail["asset"], rail["chain_label"], _chain_text(rail), rail["asset"],
               rail["contract_address_masked"]))


def _enc(value):
    return urllib.parse.quote(value, safe="")


def issue_title(ticket, count, digest):
    return "%s%s \u00b7 target count %d \u00b7 cohort %s" % (ISSUE_TITLE_PREFIX, ticket, count, digest[:12])


def issue_body(ticket, count, digest, no_pay=False):
    """The ONLY buyer-derived facts here are the target count and the salted cohort hash (V10-03 / V13-02)."""
    return "\n".join([
        "Local target match ticket: " + ticket,
        "Target count: %d" % count,
        "Cohort SHA-256 (salted): " + digest,
        "Generated offline by the polyedge-audit local target matcher v%s against the %s catalog snapshot; "
        "target names are not part of this ticket." % (TOOL_VERSION, SNAPSHOT_UTC)] + (
        [FULFILL_NO_PAY_LINE, ORDER_NO_PAY,
         "Request: please reply with the best-fit SKU scope and the deliverable row count for this cohort."]
        if no_pay else ["Request: please reply with the best-fit SKU scope and a quote for this cohort."]) + [
        ISSUE_REPLY,
        ISSUE_SAFETY,
    ])


def issue_url(ticket, count, digest, no_pay=False):
    params = [("template", ISSUE_TEMPLATE), ("title", issue_title(ticket, count, digest)),
              ("targets", issue_body(ticket, count, digest, no_pay))]
    return ISSUE_BASE + "?" + "&".join("%s=%s" % (k, _enc(v)) for k, v in params)


def custom_stock_line(unmatched, total):
    why = ("%d of %d target(s) are outside the verified sample" % (unmatched, total) if unmatched else
           "0 precomputed rows in the %s snapshot" % SNAPSHOT_UTC)
    return ("Stock: %s \u2014 %s, so this whole ask is quoted as a %s. Nothing is due now; the desk confirms the "
            "scope and states the deliverable row count (it can be 0) before any quote." % (LIVE_HARVEST, why,
                                                                                            LIVE_HARVEST))


def compose_quote(mode, ticket, digest, salt, count, slice_id, rail_key, detail_lines, sample=(), unmatched=0):
    s, rail = SLICES[slice_id], resolve_rail(rail_key)
    sku = SKU_BY_CODE[s["sku"]]
    # Why: V32-04 - any unmatched target (or a zero-stock scope, V27-01) is a quote-first custom harvest: no amount,
    # no rail, no payment instruction; only an all-matched in-stock ask gets the salted single-amount quote.
    no_pay = unmatched > 0 or is_live_harvest(s)
    head = ["Local target match ticket: " + ticket,
            "Tool: match_my_targets.py %s, offline, catalog snapshot (UTC) %s" % (TOOL_VERSION, SNAPSHOT_UTC),
            "Cohort SHA-256 (salted): " + digest,
            "Cohort salt: " + salt] + list(detail_lines)
    fill = {"fulfillment_mode": "custom_harvest" if no_pay else "in_stock", "no_pay": no_pay,
            "matched_count": len(sample) if mode == "b2b" else 0, "unmatched_count": unmatched}
    common = {"mode": mode, "ticket": ticket, "cohort_sha256": digest, "cohort_salt": salt, "target_count": count,
              "slice": s["id"], "sku": s["sku"], "sku_title": sku["title"], "label": s["label"],
              "price_usd": s["price_usd"], "target_sample": list(sample), "issue_url": issue_url(ticket, count, digest,
                                                                                                no_pay)}
    common.update(fill)
    if no_pay:
        stock = custom_stock_line(unmatched, count)
        lines = head + ["Recommended scope: %s \u2014 %s (%s)" % (s["sku"], s["label"], s["id"]), stock,
                        FULFILL_NO_PAY_LINE, ORDER_NO_PAY,
                        "Request: please confirm the scope and the deliverable row count for this ticket before any "
                        "quote.", EMAIL_REPLY]
        subject = "%s | Scope confirmation, no payment | %s | %s" % (ticket, s["sku"], s["scope"])
        mailto = "mailto:%s?subject=%s&body=%s" % (CONTACT_EMAIL, _enc(subject), _enc("\n".join(lines)))
        return dict(common, stock_status="custom_live_harvest", stock_line=stock, rail=None, rail_amounts=[],
                    amount_due=None, amount_due_micro=None, payment_instruction=None, mailto_url=mailto)
    amounts = rail_amounts(digest, slice_id)
    chosen = [a for a in amounts if a["rail"] == rail["key"]][0]
    instruction = payment_instruction(ticket, rail, chosen["amount_due"])
    lines = (head +
             ["Recommended scope: %s ($%d flat) \u2014 %s (%s)" % (s["sku"], s["price_usd"], s["label"], s["id"]),
              stock_line(s),
              "Fulfillment: in_stock (no_pay=false); every submitted target matched the verified sample.",
              "Settlement network: " + rail["label"],
              instruction,
              "Request: please confirm the quote for this ticket.",
              EMAIL_REPLY])
    body = "\n".join(lines)
    subject = "%s | Private quote | %s | %s | %s" % (ticket, s["sku"], s["scope"], rail["key"])
    mailto = "mailto:%s?subject=%s&body=%s" % (CONTACT_EMAIL, _enc(subject), _enc(body))
    return dict(common, stock_status="live_stock", stock_line=stock_line(s), rail=rail["key"], rail_amounts=amounts,
                amount_due=chosen["amount_due"], amount_due_micro=chosen["amount_due_micro"],
                payment_instruction=instruction, mailto_url=mailto)


# ---------------------------------------------------------------- order request JSON

def order_mailto(rep, sample, matched_count):
    q = rep["quote"]
    s = SLICES[q["slice"]]
    fill = rep["fulfillment"]
    scope = ("Recommended scope: %s \u2014 %s (%s)" % (s["sku"], s["label"], s["id"]) if fill["no_pay"] else
             "Recommended scope: %s ($%d flat) \u2014 %s (%s)" % (s["sku"], s["price_usd"], s["label"], s["id"]))
    lines = ["Order request ticket: " + q["ticket"],
             "Tool: match_my_targets.py %s, offline, catalog snapshot (UTC) %s" % (TOOL_VERSION, SNAPSHOT_UTC),
             "Cohort SHA-256 (salted): " + q["cohort_sha256"],
             "Cohort salt: " + q["cohort_salt"],
             "Target count: %d" % q["target_count"],
             scope,
             q["stock_line"],
             "Matched domains: %d (%d listed below)" % (matched_count, len(sample))]
    lines += [TARGET_LINE_PREFIX + d for d in sample]
    lines += [CUSTOM_LINE_PREFIX + d for d in fill["unmatched_targets"]]
    if fill.get("wallet_targets"):
        lines.append("Wallet targets: %d submitted, addresses withheld (shared privately on request); quoted as a %s."
                     % (fill["wallet_targets"], LIVE_HARVEST))
    lines += ["Free demo bundle %s verified first: %s, %d bytes, SHA-256 %s" % (
                  DEMO_BUNDLE["release"], DEMO_BUNDLE["archive"], DEMO_BUNDLE["bytes"], DEMO_BUNDLE["sha256"])]
    lines += [FULFILL_NO_PAY_LINE] if fill["no_pay"] else []
    lines += [ORDER_NO_PAY,
              "Request: please confirm the scope, stock and quote for this order request.",
              EMAIL_REPLY]
    subject = "%s | Order request | %s | %s" % (q["ticket"], s["sku"], s["scope"])
    return "mailto:%s?subject=%s&body=%s" % (CONTACT_EMAIL, _enc(subject), _enc("\n".join(lines)))


def build_order_request(rep):
    """Zero-wallet order scope: no amount, no rail, no contract or wallet address; only the flat SKU price."""
    q = rep["quote"]
    s = SLICES[q["slice"]]
    targets = rep.get("targets", [])
    matched = sorted(set(t["matched_domain"] for t in targets if t["matched_domain"]))
    sample = matched[:ORDER_SAMPLE_CAP]
    unmatched = sum(1 for t in targets if not t["matched_domain"])
    custom = is_live_harvest(s) or rep["fulfillment"]["no_pay"] or unmatched > 0
    order = {
        "schema": ORDER_SCHEMA, "tool_version": TOOL_VERSION, "snapshot_utc": SNAPSHOT_UTC, "mode": rep["mode"],
        "ticket": q["ticket"], "cohort_sha256": q["cohort_sha256"], "target_count": q["target_count"],
        "recommended_sku": s["sku"], "recommended_slice": s["id"], "recommended_scope_label": s["label"],
        "price_usd": s["price_usd"], "matched_domain_count": len(matched), "matched_domains_sample": sample,
        "in_stock_or_custom_no_pay": {
            "status": "custom_live_harvest" if custom else "in_stock",
            "slice_preview_rows": s["preview_slice_rows"], "slice_matched_rows": s["matched_total"],
            "unmatched_targets_custom_live_harvest": unmatched,
            "payment_due_now": False, "wallet_connection_required": False},
        "free_demo_bundle_release_v070": dict(DEMO_BUNDLE),
        "public_github_issue_url": q["issue_url"],
        "private_email_mailto_url": order_mailto(rep, sample, len(matched)),
        "wallet_address_count": 0,
    }
    order["wallet_address_count"] = len(wallet_address_hits(order_json_text(order)))
    errs = order_request_errors(order, rep)
    if errs:
        raise CliError("AUDIT_FAILED", "; ".join(errs[:5]), exit_code=2)
    return order


def fulfillment_of(order):
    """V32-04 view of an order JSON: custom_harvest / no_pay whenever anything is unmatched or nothing is stocked."""
    stock = order["in_stock_or_custom_no_pay"]
    unmatched = stock.get("unmatched_targets_custom_live_harvest", 0)
    custom = stock["status"] == "custom_live_harvest" or unmatched > 0 or stock.get("slice_preview_rows", 1) == 0
    return {"fulfillment_mode": "custom_harvest" if custom else "in_stock", "no_pay": custom,
            "matched_count": order["matched_domain_count"], "unmatched_count": unmatched}


def order_json_text(order):
    return json.dumps(order, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n"


def strip_pinned_gists(text):
    # Why: Gists #2/#3/#9/#27 have 0-free 32-hex ids that look Base58; only these exact pinned ids are exempt.
    for g in PUBLIC_GISTS:
        text = text.replace(g["gist_id"], "")
    return text


def wallet_address_hits(text):
    """Every EVM / Tron / Solana-style address and every pinned contract (full or masked) in any decoded form."""
    hits = set()
    for f in decode_forms(strip_pinned_gists(text)):
        for rx in (_EVM_ADDR_RE, _TRON_ADDR_RE, _SOL_ADDR_RE):
            hits.update(m.group(0).lower() for m in rx.finditer(f))
        low = f.lower()
        for r in RAILS:
            for addr in (r["contract_address"], r["contract_address_masked"]):
                if addr.lower() in low:
                    hits.add(addr.lower())
    return sorted(hits)


def order_request_errors(order, rep):
    errs = list(catalog_errors())
    q = rep["quote"]
    if sorted(order) != sorted(ORDER_KEYS):
        return errs + ["ORDER-01 order request keys drifted from %s" % ",".join(ORDER_KEYS)]
    s = SLICES.get(order["recommended_slice"])
    if s is None or order["recommended_sku"] != s["sku"] or order["price_usd"] != s["price_usd"] or \
            order["recommended_slice"] != q["slice"]:
        errs.append("ORDER-01 recommended SKU / slice / flat price drifted from the catalog")
    if order["free_demo_bundle_release_v070"] != DEMO_BUNDLE or \
            sorted(order["free_demo_bundle_release_v070"]) != list(ORDER_DEMO_KEYS) or \
            not re.fullmatch(r"[0-9a-f]{64}", DEMO_BUNDLE["sha256"]):
        errs.append("ORDER-02 free demo bundle v0.7.0 pin drifted")
    text = order_json_text(order)
    if BUYER_BUNDLE["archive"] in text or BUYER_BUNDLE["release_url"] in text or \
            any(g["gist_id"] in text for g in PUBLIC_GISTS):
        errs.append("ORDER-06 v0.9.1 / Gist pointers must stay out of the 18-key order JSON")
    fill = rep.get("fulfillment") or {}
    stock = order["in_stock_or_custom_no_pay"]
    if (fill.get("no_pay") or stock["unmatched_targets_custom_live_harvest"] > 0) and \
            (stock["status"] != "custom_live_harvest" or fulfillment_of(order)["no_pay"] is not True):
        errs.append("V32-04 an order with unmatched targets must be custom_live_harvest / no_pay")
    sample = order["matched_domains_sample"]
    if not isinstance(sample, list) or len(sample) > ORDER_SAMPLE_CAP or sample != sorted(set(sample)) or \
            any(normalize_target(d) != (d, "") or d not in B2B for d in sample) or \
            not _is_int(order["matched_domain_count"]) or order["matched_domain_count"] < len(sample):
        errs.append("ORDER-03 matched_domains_sample must be <= %d sorted normalized matched domains"
                    % ORDER_SAMPLE_CAP)
    iu = order["public_github_issue_url"]
    if iu != q["issue_url"] or iu != issue_url(q["ticket"], q["target_count"], q["cohort_sha256"], q["no_pay"]):
        errs.append("V10-03 order public Issue URL is not the count + salted hash Issue")
    names = set(t["target"] for t in rep.get("targets", [])) | set(
        t["matched_domain"] for t in rep.get("targets", []) if t["matched_domain"])
    issue_forms = [f.lower() for f in decode_forms(url_values(iu))]
    if any(_target_pattern(n).search(f) for n in names for f in issue_forms):
        errs.append("V10-03 order public Issue URL leaks a raw target name")
    mu = order["private_email_mailto_url"]
    errs.extend(mailto_url_problems(mu))
    decoded = url_values(mu)
    body_lines = decoded.split("\n")
    non_target = "\n".join(x for x in body_lines if not x.startswith(TARGET_BEARING_PREFIXES))
    if [x[len(TARGET_LINE_PREFIX):] for x in body_lines if x.startswith(TARGET_LINE_PREFIX)] != sample:
        errs.append("ORDER-03 order mailto Target lines differ from matched_domains_sample")
    if stock["status"] == "custom_live_harvest" and (FULFILL_NO_PAY_LINE not in non_target or "$" in non_target or
                                                     any(w in non_target.lower() for w in NO_PAY_FORBIDDEN)):
        errs.append("V32-04 custom harvest order mailto must carry zero price / payment instructions")
    if EMAIL_REPLY not in non_target or ORDER_NO_PAY not in non_target or _PUBLIC_REPLY_RE.search(non_target):
        errs.append("V10-03 order mailto must promise only a private email reply and no payment now")
    if any(_AMOUNT_RE.findall(f) or _amount_conflicts(f, None, order["price_usd"], True)
           for f in decode_forms(decoded)):
        errs.append("ORDER-04 order mailto must not carry any payment amount besides the flat SKU price")
    errs.extend(payment_text_errors(non_target, "the order mailto"))
    if numeric_entity_hit(mu) or numeric_entity_hit(iu):
        errs.append("V23-06 numeric / hex HTML entity inside the order request URLs")
    hits = wallet_address_hits(order_json_text(order))
    if hits or order["wallet_address_count"] != 0:
        errs.append("ORDER-05 order request JSON carries %d wallet / contract address(es)" % len(hits))
    return list(dict.fromkeys(errs))


def write_order_json(path, data):
    # Why: one O_NOFOLLOW fd (O_NONBLOCK so a FIFO cannot hang the open) is fstat-checked before truncation, so a
    # symlink / FIFO / device planted at the output path is never followed or clobbered.
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    if not nofollow and os.path.islink(str(path)):
        raise CliError("OUTPUT_IS_SYMLINK", "order JSON output must not be a symlink")
    flags = os.O_WRONLY | os.O_CREAT | nofollow | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_BINARY", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        fd = os.open(str(path), flags, 0o644)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise CliError("OUTPUT_IS_SYMLINK", "order JSON output must not be a symlink")
        if exc.errno in (errno.EISDIR, errno.ENXIO):
            raise CliError("OUTPUT_NOT_REGULAR", "order JSON output must be a regular file")
        raise CliError("OUTPUT_UNWRITABLE", "order JSON output cannot be opened (%s)" % (exc.strerror or "OSError"))
    try:
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise CliError("OUTPUT_NOT_REGULAR", "order JSON output must be a regular file")
            os.ftruncate(fd, 0)
            view = memoryview(data)
            while view:
                view = view[os.write(fd, view):]
        except OSError as exc:
            raise CliError("OUTPUT_UNWRITABLE", "order JSON output cannot be written (%s)"
                           % (exc.strerror or "OSError"))
    finally:
        os.close(fd)


def _same_file(a, b):
    try:
        return os.path.samefile(str(a), str(b))
    except OSError:
        return False


# ---------------------------------------------------------------- live release / Gist pointers

def live_links():
    """GitHub Releases v0.9.1 + v0.7.0 and the 27 Public Gists #1-#27 for stdout / --json (never the order JSON)."""
    return {"releases": [dict(BUYER_BUNDLE, role="buyer quickstart bundle"),
                         dict(DEMO_BUNDLE, release_url=DEMO_RELEASE_URL, role="free demo preview bundle")],
            "public_gists": [dict(g) for g in PUBLIC_GISTS]}


def live_link_lines():
    out = ["Live downloads and companion tools (verify offline; no wallet, nothing to pay):"]
    for r in live_links()["releases"]:
        out.append("  GitHub Release %s %s %s (%d bytes, SHA-256 %s): %s" % (
            r["release"], r["role"], r["archive"], r["bytes"], r["sha256"], r["release_url"]))
    out.append("  %d live Public Gists (#1-#%d), stdlib-only, verify offline:" % (len(PUBLIC_GISTS), len(PUBLIC_GISTS)))
    for g in PUBLIC_GISTS:
        out.append("  Public Gist #%d (%s) %s, %s: %s" % (g["number"], g["short_id"], g["filename"], g["title"],
                                                       g["url"]))
    return out


# ---------------------------------------------------------------- audits

def split_url(url):
    try:
        return urllib.parse.urlsplit(url)
    except ValueError:
        return None


def unquote_passes(text):
    out = [text]
    for _ in range(DECODE_PASSES):
        nxt = urllib.parse.unquote_plus(out[-1])
        if nxt == out[-1]:
            break
        out.append(nxt)
    return out


def _md_label_open(text, close, lo):
    """Index of the '[' that balances the ']' at `close`, -1 if none, -2 if brackets nest deeper than the cap."""
    depth, i = 0, close - 1
    while i >= lo:
        ch = text[i]
        if ch == "]":
            depth += 1
            if depth > MD_LINK_MAX_DEPTH:
                return -2
        elif ch == "[":
            if depth == 0:
                return i
            depth -= 1
        elif ch == "\n":
            return -1
        i -= 1
    return -1


def _md_dest_close(text, start):
    """Index of the ')' closing a link destination that starts at `start`, -1 if none, -2 if parens nest > cap."""
    depth, i = 0, start
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "(":
            depth += 1
            if depth > MD_LINK_MAX_DEPTH:
                return -2
        elif ch == ")":
            if depth == 0:
                return i
            depth -= 1
        elif ch == "\n":
            return -1
        i += 1
    return -1


def _unwrap_md_links_once(text):
    out, pos, too_deep = [], 0, False
    while True:
        mid = text.find("](", pos)
        if mid < 0:
            out.append(text[pos:])
            break
        opening, closing = _md_label_open(text, mid, pos), _md_dest_close(text, mid + 2)
        if opening == -2 or closing == -2:
            too_deep = True
        if opening < 0 or closing < 0:
            out.append(text[pos:mid + 1])
            pos = mid + 1
            continue
        start = opening - 1 if opening > pos and text[opening - 1] == "!" else opening
        out.append(text[pos:start])
        out.append(text[opening + 1:mid])
        pos = closing + 1
    return "".join(out), too_deep


def unwrap_md_links(text):
    """V22-01 / V23-01: `[label](dest)` / `![alt](src)` -> label, with balanced parens / brackets up to depth 16.

    Returns (rendered_text, too_deep); nesting past MD_LINK_MAX_DEPTH (in one link or across nested link labels)
    is reported so callers fail closed instead of scanning a half-unwrapped form."""
    cur, too_deep = text, False
    for _ in range(MD_LINK_MAX_DEPTH + 1):
        nxt, deep = _unwrap_md_links_once(cur)
        too_deep = too_deep or deep
        if nxt == cur:
            return cur, too_deep
        cur = nxt
    return cur, True


def _markdown_forms(text):
    stripped = _MD_EMPHASIS_RE.sub("", text)
    linked = unwrap_md_links(text)[0]
    return [stripped, linked, _MD_EMPHASIS_RE.sub("", linked), unwrap_md_links(stripped)[0]]


def decode_forms(text):
    """V18-04 / V20-01 / V20-03 / V22-01: percent x HTML-entity layers, each also emphasis-stripped / link-unwrapped."""
    forms = []
    for layer in unquote_passes(text):
        cur = layer
        for _ in range(DECODE_PASSES + 1):
            if cur not in forms:
                forms.append(cur)
            nxt = html.unescape(cur)
            if nxt == cur:
                break
            cur = nxt
    out = list(forms)
    for f in forms:
        out.extend(g for g in _markdown_forms(f) if g not in out)
    return out


def _fold(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def url_values(url):
    split = split_url(url)
    query = split.query if split is not None else ""
    return "\n".join(v for _k, v in urllib.parse.parse_qsl(query, keep_blank_values=True))


def mailto_url_problems(url):
    """V16-05 / V19-03: one exact recipient before '?' and only subject/body keys; [] = clean."""
    if not isinstance(url, str):
        return ["V16-05 mailto is not a string"]
    if split_url(url) is None:
        return ["V18-06 mailto is not a parseable URL"]
    head, _sep, query = url.partition("?")
    if re.search(r"[,;]", unquote_passes(head)[-1]):
        return ["V19-03 mailto names a secondary recipient before '?'"]
    if head != "mailto:" + CONTACT_EMAIL:
        return ["V16-05 mailto is not bound to exactly %s" % CONTACT_EMAIL]
    if "#" in url or any(ord(ch) < 0x21 or ord(ch) == 0x7F for ch in url):
        return ["V19-03 mailto carries whitespace, control characters or a fragment"]
    try:
        params = urllib.parse.parse_qsl(query, keep_blank_values=True, strict_parsing=True) if query else []
    except ValueError:
        return ["V19-03 mailto query string is malformed"]
    keys = [unquote_passes(k)[-1].lower() for k, _v in params]
    out = []
    bad = sorted(set(k for k in keys if k not in MAILTO_ALLOWED_KEYS))
    if bad:
        out.append("V19-03 mailto carries forbidden query key(s) %s" % ",".join(repr(k[:40]) for k in bad))
    if len(set(keys)) != len(keys) or keys != list(MAILTO_ALLOWED_KEYS):
        out.append("V19-03 mailto must carry exactly subject then body once")
    return out


def _contract_form(mask):
    head, _sep, tail = mask.partition("...")
    return r"%s(?:\.{2,}|\u2026|[0-9A-Za-z]{0,60})%s" % (re.escape(head), re.escape(tail))


# Why: V20-02 - telling the buyer to pay *to* a token contract burns the funds; any pay-to / address lead followed by a
# pinned contract (masked or full) fails closed.
_PAY_TO_CONTRACT_RE = re.compile(
    r"(?:\b(?:pay|send|transfer|remit|deposit|wire)\b[^\n.]{0,60}?\b(?:to|into)\b|\bpay[- ]?to\b|"
    r"\b(?:address|wallet|recipient|payee|beneficiary|destination)\b)"
    r"[ \t\u00a0]*[:=\-]?[ \t\u00a0]*(?:the[ \t\u00a0]+)?"
    r"(?:(?:official|usdc|usdt|token|contract|address|asset|smart|spl|trc-?20|erc-?20|wallet)[ \t\u00a0]+){0,4}"
    r"[:=]?[ \t\u00a0]*\(?[ \t\u00a0]*(?:%s)" % "|".join(_contract_form(r["contract_address_masked"]) for r in RAILS),
    re.IGNORECASE)


def _amount_tokens(text):
    return (_AMOUNT_RE.findall(text), _ASSET_AMOUNT_RE.findall(text), _DOLLAR_AMOUNT_RE.findall(text))


def numeric_entity_hit(text):
    """V23-06: any `&#<digit>` / `&#x<hex>` reference in any percent / entity layer, with or without ';'."""
    return any(_NUMERIC_ENTITY_RE.search(f) for f in decode_forms(text))


def _amount_conflicts(text, amount_due, price_usd, allow_price):
    bad = []
    for m in _ASSET_AMOUNT_RE.finditer(text):
        tok = m.group(1) or m.group(2)
        if tok != amount_due:
            bad.append(tok)
    for m in _DOLLAR_AMOUNT_RE.finditer(text):
        if not (allow_price and m.group(1) == str(price_usd)):
            bad.append("$" + m.group(1))
    return bad


def payment_text_errors(text, what):
    """V10-03 / V20-01..04 / V22-01 / V23-01 / V23-06 on every decoded / emphasis-stripped / link-unwrapped form."""
    errs = []
    forms = decode_forms(text)
    if any(_EVM_ADDR_RE.search(f) or _TRON_ADDR_RE.search(f) for f in forms):
        errs.append("V10-03 full address inside %s" % what)
    if any(_SOL_ADDR_RE.search(f) for f in forms):
        errs.append("V20-04 Base58 Solana-style address inside %s" % what)
    if any(r["contract_address"].lower() in f.lower() for f in forms for r in RAILS):
        errs.append("V10-03 full token contract inside %s" % what)
    if any(_PAY_TO_CONTRACT_RE.search(f) for f in forms):
        errs.append("V20-02 %s names a token contract as the pay-to address" % what)
    if any(_HTML_ENTITY_RE.search(f) for f in unquote_passes(text)):
        errs.append("V20-01 HTML entity encoding inside %s" % what)
    if numeric_entity_hit(text):
        errs.append("V23-06 numeric / hex HTML entity inside %s" % what)
    if any(unwrap_md_links(f)[1] for f in forms):
        errs.append("V23-01 Markdown link nesting deeper than %d inside %s" % (MD_LINK_MAX_DEPTH, what))
    if any(_amount_tokens(unwrap_md_links(f)[0]) != _amount_tokens(f) for f in forms):
        errs.append("V22-01 Markdown link hides an amount inside %s" % what)
    stripped = _MD_EMPHASIS_RE.sub("", text)
    if stripped != text and (_AMOUNT_RE.findall(stripped) != _AMOUNT_RE.findall(text) or
                             _ASSET_AMOUNT_RE.findall(stripped) != _ASSET_AMOUNT_RE.findall(text)):
        errs.append("V20-03 Markdown emphasis hides an amount inside %s" % what)
    return errs


def _issue_banned_hits(text):
    hits = []
    for form in decode_forms(text):
        low = _E_MAIL_RE.sub("email", form).lower()
        hits.extend(p for p in ISSUE_FORBIDDEN if p in low)
        hits.extend(w for w in ISSUE_URL_FORBIDDEN_WORDING if _fold(w) in _fold(low))
        if _EMAIL_ONLY_RE.search(low):
            hits.append("email-only")
        if CONTACT_EMAIL in low:
            hits.append("contact")
    return sorted(set(hits))


def _target_pattern(name):
    return re.compile(r"(?<![a-z0-9.-])%s(?![a-z0-9-])" % re.escape(name.lower()))


def _issue_errors(q, private_names):
    errs = []
    iu = q["issue_url"]
    split = split_url(iu)
    if split is None or not iu.startswith(ISSUE_BASE + "?"):
        errs.append("V10-03 Issue URL is not bound to %s" % ISSUE_BASE)
    else:
        params = urllib.parse.parse_qsl(split.query, keep_blank_values=True)
        if [k for k, _v in params] != list(ISSUE_PARAMS) or dict(params).get("template") != ISSUE_TEMPLATE:
            errs.append("V10-03 Issue URL must carry exactly template, title, targets")
        want_title = issue_title(q["ticket"], q["target_count"], q["cohort_sha256"])
        want_body = issue_body(q["ticket"], q["target_count"], q["cohort_sha256"], q.get("no_pay", False))
        if dict(params).get("title") != want_title or dict(params).get("targets") != want_body:
            errs.append("V10-03 public Issue carries more than the target count and cohort hash")
    decoded_issue = url_values(iu)
    if ISSUE_REPLY not in decoded_issue or not _PUBLIC_REPLY_RE.search(decoded_issue):
        errs.append("V10-03 public Issue must promise a public thread reply")
    bad = _issue_banned_hits(iu)
    if _PCT_ESCAPE_RE.search(unquote_passes(decoded_issue)[-1]):
        bad.append("percent-encoding nested deeper than %d passes" % DECODE_PASSES)
    if bad:
        errs.append("V13-02 private / email wording in public Issue URL: %s" % ",".join(bad))
    issue_forms = [f.lower() for f in decode_forms(decoded_issue)]
    leaked = sorted(set(n for n in private_names if any(_target_pattern(n).search(f) for f in issue_forms)))
    if leaked:
        errs.append("V10-03 public Issue URL leaks %d raw target name(s)" % len(leaked))
    if _AMOUNT_RE.search(decoded_issue) or _ASSET_AMOUNT_RE.search(decoded_issue) or "$" in decoded_issue:
        errs.append("V16-02 public Issue URL must not carry any amount")
    errs.extend(payment_text_errors(decoded_issue, "the public Issue URL"))
    return errs


def _target_lines_errors(q, decoded_mail):
    lines = decoded_mail.split("\n")
    listed = [x[len(TARGET_LINE_PREFIX):] for x in lines if x.startswith(TARGET_LINE_PREFIX)]
    # Why: V32-03 - agent_order_protocol_cli reads one `Target: <domain>` line per matched domain, nothing else.
    if listed != list(q.get("target_sample", [])) or listed != sorted(set(listed)):
        return ["V32-03 mailto Target lines must be exactly the sorted matched-domain sample"]
    return []


def audit_no_pay_quote(q, private_names=()):
    """V32-04 / V27-01 / V27-02: a custom harvest quote carries zero amounts, rails or payment instructions."""
    errs = list(catalog_errors())
    s = SLICES.get(q["slice"])
    if s is None:
        return errs + ["V17-01 quote slice is not in the pinned catalog"]
    if q.get("fulfillment_mode") != "custom_harvest" or q.get("no_pay") is not True or \
            q.get("stock_status") != "custom_live_harvest" or (q.get("unmatched_count", 0) <= 0 and not is_live_harvest(s)):
        errs.append("V32-04 custom harvest quote must be fulfillment_mode=custom_harvest, no_pay=true")
    if any(q.get(k) not in (None, []) for k in ("rail", "rail_amounts", "amount_due", "amount_due_micro",
                                                 "payment_instruction")):
        errs.append("V32-04 custom harvest quote must not carry a rail, amount or payment instruction")
    errs.extend(_issue_errors(q, private_names))
    mu = q["mailto_url"]
    errs.extend(mailto_url_problems(mu))
    decoded_mail = url_values(mu)
    non_target = "\n".join(x for x in decoded_mail.split("\n") if not x.startswith(TARGET_BEARING_PREFIXES))
    if EMAIL_REPLY not in non_target or _PUBLIC_REPLY_RE.search(non_target):
        errs.append("V10-03 mailto must promise only a private email reply")
    if FULFILL_NO_PAY_LINE not in non_target or ORDER_NO_PAY not in non_target or q["stock_line"] not in non_target:
        errs.append("V32-04 custom harvest mailto must state custom_harvest / no payment")
    if any(_amount_tokens(f) != ([], [], []) or "$" in f for f in decode_forms(non_target)) or \
            any(w in f.lower() for f in decode_forms(non_target) for w in NO_PAY_FORBIDDEN):
        errs.append("V32-04 custom harvest mailto carries an amount, price or payment instruction")
    errs.extend(payment_text_errors(non_target, "the mailto URL"))
    errs.extend(_target_lines_errors(q, decoded_mail))
    if wallet_address_hits(mu):
        errs.append("V27-02 custom harvest mailto carries a wallet / contract address")
    low = q["stock_line"].lower()
    if LIVE_HARVEST not in low or any(p in low for p in LIVE_HARVEST_FORBIDDEN):
        errs.append("V13-04 custom harvest stock wording")
    for what, value in (("the raw public Issue URL", q["issue_url"]), ("the raw mailto URL", mu)):
        if numeric_entity_hit(value):
            errs.append("V23-06 numeric / hex HTML entity inside %s" % what)
    return list(dict.fromkeys(errs))


def audit_quote(q, private_names=()):
    """V10-03 / V13-02 / V16-02 / V18-01 / V19-03 / V20-01..05 / V32-03 / V32-04 for one composed quote; [] = clean."""
    if q.get("no_pay"):
        return audit_no_pay_quote(q, private_names)
    errs = list(catalog_errors())
    s = SLICES.get(q["slice"])
    rail = RAIL_BY_KEY.get(q["rail"])
    if s is None or rail is None:
        return errs + ["V17-01 quote slice / rail is not in the pinned catalog"]
    # -- public Issue: count + salted hash only
    iu = q["issue_url"]
    errs.extend(_issue_errors(q, private_names))
    # -- private mailto: single recipient, subject/body only, exactly one salted amount
    mu = q["mailto_url"]
    errs.extend(mailto_url_problems(mu))
    decoded_mail = url_values(mu)
    non_target = "\n".join(x for x in decoded_mail.split("\n") if not x.startswith(TARGET_BEARING_PREFIXES))
    if EMAIL_REPLY not in non_target or _PUBLIC_REPLY_RE.search(non_target):
        errs.append("V10-03 mailto must promise only a private email reply")
    if q.get("fulfillment_mode") != "in_stock" or q.get("no_pay") is not False or q.get("unmatched_count", 0) != 0:
        errs.append("V32-04 a paid quote must be in_stock with zero unmatched targets")
    errs.extend(_target_lines_errors(q, decoded_mail))
    if _AMOUNT_RE.findall(non_target) != [q["amount_due"]] or _AMOUNT_RE.findall(decoded_mail) != [q["amount_due"]]:
        errs.append("V16-02 mailto must carry exactly one amount")
    # Why: V20-01 / V20-03 - entity-encoded or emphasis-wrapped numbers are amounts too, so scan every decoded form.
    if any(_amount_conflicts(f, q["amount_due"], s["price_usd"], True) or len(_ASSET_AMOUNT_RE.findall(f)) != 1
           or _AMOUNT_RE.findall(f) != [q["amount_due"]] for f in decode_forms(non_target)):
        errs.append("V18-01 mailto carries a conflicting payment amount")
    errs.extend(payment_text_errors(non_target, "the mailto URL"))
    instr = q["payment_instruction"]
    if any(_AMOUNT_RE.findall(f) != [q["amount_due"]] or _amount_conflicts(f, q["amount_due"], None, False) or
           len(_ASSET_AMOUNT_RE.findall(f)) != 1 for f in decode_forms(instr)) \
            or (" %s on %s (" % (rail["asset"], rail["chain_label"])) not in instr:
        errs.append("V16-02 payment instruction must name exactly one amount / asset / network")
    errs.extend(payment_text_errors(instr, "the payment instruction"))
    # Why: V23-06 - unconditional: whole raw URLs incl. Target lines and keys, not only the scanned payment text.
    for what, value in (("the raw public Issue URL", iu), ("the raw mailto URL", mu),
                        ("the stock line", q["stock_line"])):
        if numeric_entity_hit(value):
            errs.append("V23-06 numeric / hex HTML entity inside %s" % what)
    # -- amounts: 8 distinct penny salts inside the price window
    amounts = q["rail_amounts"]
    base = s["price_usd"] * MICRO
    if [a["rail"] for a in amounts] != [r["key"] for r in RAILS] or \
            len(set(a["amount_due_micro"] for a in amounts)) != len(RAILS) or \
            any(not (base + 1 <= a["amount_due_micro"] <= base + SALT_MODULUS) or
                a["amount_due_micro"] != a["base_amount_micro"] + a["salt_micro"] or
                format_micro(a["amount_due_micro"]) != a["amount_due"] for a in amounts):
        errs.append("V16-02 rail amounts are not 8 distinct penny-salted micro-unit values")
    # Why: unmatched targets legitimately say "custom live harvest"; V13-04 binds the stock line of the scope itself.
    low = q["stock_line"].lower()
    if q["stock_line"] != stock_line(s) or q["stock_line"] not in decoded_mail:
        errs.append("V13-04 stock line missing or drifted from the catalog")
    if is_live_harvest(s):
        if LIVE_HARVEST not in low or "0 precomputed rows" not in low or \
                any(p in low for p in LIVE_HARVEST_FORBIDDEN):
            errs.append("V13-04 zero-stock slice wording")
    elif LIVE_HARVEST in low or "live stock" not in low:
        errs.append("V13-04 live-stock slice wording")
    return list(dict.fromkeys(errs))


# ---------------------------------------------------------------- B2B matching

def recommend_b2b(matched_rows):
    if not matched_rows:
        return RECOMMEND["b2b_matrix_slice"], ("0 targets overlap the %d-domain verified sample; the full matrix "
                                               "catalog is the closest scope and unmatched targets are quoted as %s"
                                               % (len(B2B), LIVE_HARVEST))
    if len(matched_rows) > RECOMMEND["b2b_sku_cap"]:
        return RECOMMEND["b2b_matrix_slice"], ("%d matched targets exceed the %d-company cap of the single-quadrant "
                                               "SKUs" % (len(matched_rows), RECOMMEND["b2b_sku_cap"]))
    counts = dict((q, 0) for q in QUADRANT_ORDER)
    for r in matched_rows:
        counts[r["gtm_quadrant"]] += 1
    best = sorted(QUADRANT_ORDER, key=lambda q: (-counts[q], QUADRANT_ORDER.index(q)))[0]
    return QUADRANT_BY_KEY[best]["best_fit_slice"], ("%d of %d matched targets sit in GTM quadrant %s"
                                                    % (counts[best], len(matched_rows), best))


def match_domains(tokens, salt, rail_key=DEFAULT_RAIL):
    if len(tokens) > MAX_TARGETS:
        raise CliError("TOO_MANY_TARGETS", "at most %d targets per run" % MAX_TARGETS)
    targets, rejected, seen, wallets = [], [], set(), set()
    for tok in tokens:
        # Why: V27-02 - a wallet in a mixed --match-file is an unmatched custom-harvest target and is never echoed.
        if is_wallet_token(tok):
            wallets.add(str(tok).strip().lower())
            continue
        host, why = normalize_target(tok)
        if host is None:
            rejected.append({"input": tok[:80], "reason": why})
            continue
        if host in seen:
            continue
        seen.add(host)
        dom, kind = match_domain(host)
        entry = {"target": host, "matched_domain": dom, "match": kind}
        if dom is None:
            side = match_side_sample(host)
            if side is not None:
                entry.update({"sample_csv_domain": side, "ats_sample_rows": ATS_SAMPLE.get(side, {}).get("rows", 0),
                              "ats_sample_titles": ATS_SAMPLE.get(side, {}).get("titles", []),
                              "ads_sample_rows": ADS_SAMPLE.get(side, {}).get("rows", 0),
                              "ads_sample_formats": ADS_SAMPLE.get(side, {}).get("formats", {})})
        else:
            row = B2B[dom]
            entry.update({"ats_platform": row["ats_platform"] or None, "ats_binding_method":
                          row["ats_binding_method"] or None, "open_roles": row["open_roles"],
                          "remote_roles": row["remote_roles"], "ads_probed": bool(row["ads_probed"]),
                          "ads_active": bool(row["ads_active"]), "google_ads_creatives": row["ads_creatives"],
                          "gtm_quadrant": row["gtm_quadrant"],
                          "ats_sample_rows": ATS_SAMPLE.get(dom, {}).get("rows", 0),
                          "ats_sample_titles": ATS_SAMPLE.get(dom, {}).get("titles", []),
                          "ads_sample_rows": ADS_SAMPLE.get(dom, {}).get("rows", 0),
                          "ads_sample_formats": ADS_SAMPLE.get(dom, {}).get("formats", {})})
        targets.append(entry)
    if not targets:
        raise CliError("NO_VALID_TARGETS", "no valid domain names in the input%s" % (
            " (%d wallet address(es) withheld; quote wallets with try_in_10_seconds.py --targets)" % len(wallets)
            if wallets else ""))
    matched = [t for t in targets if t["matched_domain"]]
    unmatched_hosts = [t["target"] for t in targets if not t["matched_domain"]]
    sample = sorted(set(t["matched_domain"] for t in matched))[:ORDER_SAMPLE_CAP]
    rows = [B2B[t["matched_domain"]] for t in matched]
    unique_rows = list(dict((r["domain"], r) for r in rows).values())
    slice_id, why = recommend_b2b(unique_rows)
    salt = check_salt(salt)
    digest = cohort_hash("b2b", [t["target"] for t in targets], salt)
    ticket = ticket_id("b2b", digest)
    quad = dict((q, sum(1 for r in unique_rows if r["gtm_quadrant"] == q)) for q in QUADRANT_ORDER)
    detail = ["Mode: B2B domain overlap against the %d-domain verified sample" % len(B2B),
              "Targets submitted: %d unique (%d matched, %d unmatched)" % (len(targets), len(matched),
                                                                         len(targets) - len(matched))]
    if wallets:
        detail.append("Wallet targets: %d submitted, addresses withheld (shared privately on request); quoted as a %s."
                      % (len(wallets), LIVE_HARVEST))
    detail.append("Matched domains: %d (%d listed below)" % (len(set(t["matched_domain"] for t in matched)),
                                                             len(sample)))
    detail += [TARGET_LINE_PREFIX + d for d in sample]
    for t in matched[:MAILTO_LIST_CAP]:
        detail.append("%s%s -> %s | ATS %s | %d open roles | %d Google Ads creatives | %s" % (
            MATCHED_LINE_PREFIX, t["target"], t["matched_domain"], t["ats_platform"] or "none",
            t["open_roles"], t["google_ads_creatives"], t["gtm_quadrant"]))
    detail += [CUSTOM_LINE_PREFIX + h for h in unmatched_hosts[:ORDER_SAMPLE_CAP]]
    listed = min(len(matched), MAILTO_LIST_CAP) + min(len(unmatched_hosts), ORDER_SAMPLE_CAP)
    if len(targets) > listed:
        detail.append("Target list truncated: %d more targets not listed; attach the domains file so the desk can "
                      "re-derive the cohort hash." % (len(targets) - listed))
    detail.append("Why this scope: " + why)
    unmatched_n = len(unmatched_hosts) + len(wallets)
    quote = compose_quote("b2b", ticket, digest, salt, len(targets), slice_id, rail_key, detail, sample, unmatched_n)
    names = set(t["target"] for t in targets) | set(t["matched_domain"] for t in matched)
    errs = audit_quote(quote, names)
    if errs:
        raise CliError("AUDIT_FAILED", "; ".join(errs[:5]), exit_code=2)
    return {"schema": REPORT_SCHEMA, "tool_version": TOOL_VERSION, "snapshot_utc": SNAPSHOT_UTC, "mode": "b2b",
            "sample_domains": len(B2B), "targets": targets, "rejected": rejected,
            "summary": {"submitted_unique": len(targets), "matched": len(matched),
                        "unmatched": len(targets) - len(matched), "rejected_tokens": len(rejected),
                        "wallet_targets_withheld": len(wallets),
                        "matched_by_quadrant": quad,
                        "matched_open_roles": sum(r["open_roles"] for r in unique_rows),
                        "matched_google_ads_creatives": sum(r["ads_creatives"] for r in unique_rows)},
            "recommendation": {"slice": slice_id, "sku": SLICES[slice_id]["sku"], "why": why},
            "fulfillment": {"fulfillment_mode": quote["fulfillment_mode"], "no_pay": quote["no_pay"],
                            "matched_count": len(set(t["matched_domain"] for t in matched)),
                            "unmatched_count": unmatched_n, "unmatched_targets": unmatched_hosts[:ORDER_SAMPLE_CAP],
                            "wallet_targets": len(wallets)},
            "quote": quote, "live_links": live_links()}


# ---------------------------------------------------------------- Polymarket filters

def survives(row, latency_ms):
    """Clean tiers only. 1000 ms has no measured checkpoint, so it is graded against the 2000 ms one (conservative)."""
    if row["deep_tier"] not in RECOMMEND["poly_clean_tiers"] or row["wash_anomaly_flag"]:
        return False
    if latency_ms == 500:
        return row["copy_pnl_500ms_usd"] > 0
    return row["copy_pnl_500ms_usd"] > 0 and row["copy_pnl_2000ms_usd"] > 0


def recommend_poly(sector, negrisk_only):
    if sector:
        return "poly-audit-50:sector:" + sector, "sector filter %s maps to its own stocked sector slice" % sector
    if negrisk_only:
        return RECOMMEND["poly_negrisk_slice"], ("0 NegRisk conversion-active wallets in the local public samples; "
                                                 "the closest stocked cohort is the copy-disqualified MM / arb / "
                                                 "split-merge-conversion noise trap; a conversion-only cohort is "
                                                 "quoted as %s" % LIVE_HARVEST)
    return RECOMMEND["poly_default_slice"], "copy-latency survivors map to the stocked 2s-resilient cohort"


def match_polymarket(sector, max_latency_ms, negrisk_only, salt, rail_key=DEFAULT_RAIL):
    if sector is not None and sector not in POLY_SECTORS:
        raise CliError("UNKNOWN_SECTOR", "sector must be one of %s" % ", ".join(POLY_SECTORS))
    if max_latency_ms not in LATENCIES:
        raise CliError("BAD_LATENCY", "max latency must be one of %s ms" % ", ".join(str(x) for x in LATENCIES))
    pool = [r for r in POLY_ROWS if sector is None or r["sector"] == sector]
    audit_pool = list(POLY_AUDIT)
    if negrisk_only:
        # Why: preview profiles carry no conversion counts, so they cannot be proven NegRisk-active and are excluded.
        pool = []
        audit_pool = [r for r in audit_pool if r["conversion_events"] > 0]
    clean = [r for r in pool if r["deep_tier"] in RECOMMEND["poly_clean_tiers"]]
    surv = dict((lat, [r for r in pool if survives(r, lat)]) for lat in LATENCIES)
    chosen = surv[max_latency_ms]
    key = "copy_pnl_500ms_usd" if max_latency_ms == 500 else "copy_pnl_2000ms_usd"
    top = sorted(chosen, key=lambda r: (-r[key], -r["post_fee_net_pnl_usd"], r["sample_id"]))[:TOP_ROWS]
    if not top:
        top = sorted(pool, key=lambda r: (-r["post_fee_net_pnl_usd"], r["sample_id"]))[:TOP_ROWS]
    tiers = {}
    for r in pool:
        tiers[r["deep_tier"]] = tiers.get(r["deep_tier"], 0) + 1
    slice_id, why = recommend_poly(sector, negrisk_only)
    universe = dict((sid.split(":", 2)[2], SLICES[sid]["matched_total"]) for sid in sorted(SLICES)
                    if sid.startswith("poly-audit-50:cohort:"))
    salt = check_salt(salt)
    filters = ["sector=%s" % (sector or "any"), "max_latency_ms=%d" % max_latency_ms,
               "negrisk_only=%s" % ("yes" if negrisk_only else "no")]
    digest = cohort_hash("poly", ["filter:" + f for f in filters] + ["row:" + r["sample_id"] for r in chosen], salt)
    ticket = ticket_id("poly", digest)
    pct = (100.0 * len(chosen) / len(pool)) if pool else 0.0
    detail = ["Mode: Polymarket wallet-cohort filters on the local public samples",
              "Filters: " + "; ".join(filters),
              "Sample survivors: %d of %d preview profiles (%.1f%%); clean tiers %d" % (len(chosen), len(pool), pct,
                                                                                      len(clean)),
              "Top-200 audit sample rows after filters: %d of %d (copy eligible %d, NegRisk conversion-active %d)"
              % (len(audit_pool), len(POLY_AUDIT), sum(r["copy_eligible"] for r in audit_pool),
                 sum(1 for r in audit_pool if r["conversion_events"] > 0))]
    for r in top[:5]:
        detail.append("Row: %s | %s | %s | %s | copy PnL 500ms %s / 2000ms %s" % (
            r["sample_id"], r["sector"], r["rank_tier"], r["deep_tier"], fmt_num(r["copy_pnl_500ms_usd"]),
            fmt_num(r["copy_pnl_2000ms_usd"])))
    detail.append("Why this scope: " + why)
    quote = compose_quote("poly", ticket, digest, salt, len(chosen), slice_id, rail_key, detail)
    errs = audit_quote(quote)
    if errs:
        raise CliError("AUDIT_FAILED", "; ".join(errs[:5]), exit_code=2)
    return {"schema": REPORT_SCHEMA, "tool_version": TOOL_VERSION, "snapshot_utc": SNAPSHOT_UTC, "mode": "poly",
            "filters": {"sector": sector, "max_latency_ms": max_latency_ms, "negrisk_only": bool(negrisk_only)},
            "summary": {"preview_profiles_total": len(POLY_ROWS), "pool": len(pool), "clean_tier_rows": len(clean),
                        "survivors": dict((str(lat), len(surv[lat])) for lat in LATENCIES),
                        "selected_survivors": len(chosen), "selected_survival_pct": round(pct, 2),
                        "deep_tiers": dict(sorted(tiers.items())),
                        "rank_tiers": dict((t, sum(1 for r in pool if r["rank_tier"] == t))
                                           for t in sorted(set(r["rank_tier"] for r in POLY_ROWS))),
                        "audit_sample_rows": len(audit_pool), "audit_sample_total": len(POLY_AUDIT),
                        "audit_copy_eligible": sum(r["copy_eligible"] for r in audit_pool),
                        "audit_negrisk_conversion_active": sum(1 for r in audit_pool if r["conversion_events"] > 0),
                        "snapshot_cohorts": universe,
                        "snapshot_verified_conserved_wallets": TOTALS["poly_verified_conserved_wallets"]},
            "top_rows": top,
            "recommendation": {"slice": slice_id, "sku": SLICES[slice_id]["sku"], "why": why},
            "fulfillment": {"fulfillment_mode": quote["fulfillment_mode"], "no_pay": quote["no_pay"],
                            "matched_count": 0, "unmatched_count": 0, "unmatched_targets": [], "wallet_targets": 0},
            "quote": quote, "live_links": live_links()}


# ---------------------------------------------------------------- rendering

def render_quote(q, out):
    s = SLICES[q["slice"]]
    out.append("")
    out.append("Fulfillment: %s (no_pay=%s, matched=%d, unmatched=%d)" % (
        q["fulfillment_mode"], q["no_pay"], q["matched_count"], q["unmatched_count"]))
    out.append("Best-fit SKU: %s ($%d flat)" % (q["sku_title"], q["price_usd"]))
    out.append("Best-fit slice: %s (%s)" % (q["slice"], s["label"]))
    out.append(q["stock_line"])
    out.append("Ticket %s | cohort SHA-256 (salted) %s" % (q["ticket"], q["cohort_sha256"]))
    out.append("Cohort salt (keep it; only the desk needs it to re-derive the hash): %s" % q["cohort_salt"])
    if q["no_pay"]:
        out.append("Custom live harvest: quote-first scope confirmation with zero payment instructions (V32-04).")
        out.append("Private scope request (mailto, carries your matched targets; one recipient, subject/body only):")
        out.append("  " + q["mailto_url"])
        out.append("Public scope request (GitHub Issue, carries ONLY the target count and the salted cohort hash):")
        out.append("  " + q["issue_url"])
        return
    out.append("Salted micro-unit quote across the 8 rails (pay only after the desk confirms the ticket):")
    for a in q["rail_amounts"]:
        mark = "*" if a["rail"] == q["rail"] else " "
        out.append(" %s %-14s %-24s %s %s" % (mark, a["rail"], a["label"], a["amount_due"], a["asset"]))
    out.append("Private quote (mailto, carries your matched targets; one recipient, subject/body only):")
    out.append("  " + q["mailto_url"])
    out.append("Public quote (GitHub Issue, carries ONLY the target count and the salted cohort hash):")
    out.append("  " + q["issue_url"])


def render_b2b(rep):
    sm = rep["summary"]
    out = ["match-domains: %d unique targets, %d matched / %d unmatched against the %d-domain verified sample "
           "(snapshot %s)" % (sm["submitted_unique"], sm["matched"], sm["unmatched"], rep["sample_domains"],
                              rep["snapshot_utc"])]
    if sm["rejected_tokens"]:
        out.append("rejected %d token(s) that are not domain names" % sm["rejected_tokens"])
    if sm["wallet_targets_withheld"]:
        out.append("%d wallet address(es) withheld from output; counted as %s targets" % (
            sm["wallet_targets_withheld"], LIVE_HARVEST))
    for t in rep["targets"]:
        if not t["matched_domain"]:
            extra = ""
            if t.get("sample_csv_domain"):
                extra = " (sample CSV rows: ATS %d, Ads %d)" % (t["ats_sample_rows"], t["ads_sample_rows"])
            out.append("  %-32s not in the verified coverage sample -> %s%s" % (t["target"][:32], LIVE_HARVEST,
                                                                               extra))
            continue
        via = "" if t["match"] == "exact" else " (via %s)" % t["matched_domain"]
        out.append("  %-32s ATS %-10s open roles %5d (remote %d) | Google Ads creatives %3d | %s%s" % (
            t["target"][:32], t["ats_platform"] or "none", t["open_roles"], t["remote_roles"],
            t["google_ads_creatives"], t["gtm_quadrant"], via))
        if t["ats_sample_rows"] or t["ads_sample_rows"]:
            out.append("  %-32s sample CSV rows: ATS %d%s | Ads %d %s" % (
                "", t["ats_sample_rows"], (" (e.g. %s)" % t["ats_sample_titles"][0]) if t["ats_sample_titles"]
                else "", t["ads_sample_rows"], ",".join("%s=%d" % kv for kv in sorted(t["ads_sample_formats"].items()))))
    out.append("Matched by GTM quadrant: " + ", ".join("%s=%d" % kv for kv in sm["matched_by_quadrant"].items()))
    out.append("Recommendation: %s \u2014 %s" % (rep["recommendation"]["slice"], rep["recommendation"]["why"]))
    render_quote(rep["quote"], out)
    out += [""] + live_link_lines()
    return "\n".join(out) + "\n"


def render_poly(rep):
    sm, f = rep["summary"], rep["filters"]
    out = ["match-polymarket: sector=%s max_latency_ms=%d negrisk_only=%s (snapshot %s)" % (
        f["sector"] or "any", f["max_latency_ms"], "yes" if f["negrisk_only"] else "no", rep["snapshot_utc"]),
        "Preview pool: %d of %d de-duplicated POLY-AUDIT-50 preview profiles; clean tiers %d" % (
            sm["pool"], sm["preview_profiles_total"], sm["clean_tier_rows"]),
        "Copy-latency survivors: " + ", ".join("%sms=%d" % kv for kv in sm["survivors"].items()) +
        " (selected %d = %.2f%%; 1000ms graded on the 2000ms checkpoint)" % (sm["selected_survivors"],
                                                                            sm["selected_survival_pct"]),
        "Deep tiers: " + (", ".join("%s=%d" % kv for kv in sm["deep_tiers"].items()) or "none"),
        "Rank tiers: " + ", ".join("%s=%d" % kv for kv in sm["rank_tiers"].items()),
        "Top-200 audit sample: %d of %d rows, copy eligible %d, NegRisk conversion-active %d" % (
            sm["audit_sample_rows"], sm["audit_sample_total"], sm["audit_copy_eligible"],
            sm["audit_negrisk_conversion_active"]),
        "Snapshot cohorts (of %d verified conserved wallets): " % sm["snapshot_verified_conserved_wallets"] +
        ", ".join("%s=%d" % kv for kv in sm["snapshot_cohorts"].items())]
    if rep["top_rows"]:
        out.append("Top sample rows:")
        for r in rep["top_rows"]:
            out.append("  %s %-12s %-6s %-22s net %9s roi %4s%% win %3s%% copy500 %9s copy2000 %9s" % (
                r["sample_id"], r["sector"], r["rank_tier"], r["deep_tier"], fmt_num(r["post_fee_net_pnl_usd"]),
                fmt_num(r["post_fee_roi_pct"]), fmt_num(r["net_win_rate_pct"]), fmt_num(r["copy_pnl_500ms_usd"]),
                fmt_num(r["copy_pnl_2000ms_usd"])))
    else:
        out.append("Top sample rows: none in the local public samples for these filters")
    out.append("Recommendation: %s \u2014 %s" % (rep["recommendation"]["slice"], rep["recommendation"]["why"]))
    render_quote(rep["quote"], out)
    out += [""] + live_link_lines()
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- self-test

SELF_TEST_SALT = "selftest-0001"


def self_test(source=None):
    results = []

    def check(name, fn):
        try:
            ok = bool(fn())
        except Exception as exc:  # noqa: BLE001 - every failure must surface as a failed check
            ok = False
            name = "%s (%s: %s)" % (name, type(exc).__name__, exc)
        results.append((name, ok))

    if source is None:
        source = Path(__file__).read_text(encoding="utf-8")
    check("embedded catalog digest + V20-05 type-exact totals", lambda: not catalog_errors())
    check("zero network imports", lambda: not network_imports(source))
    check("8 rails with masked contracts", lambda: len(RAILS) == 8 and all(
        r["contract_address_masked"] == "%s...%s" % (r["contract_address"][:6], r["contract_address"][-4:])
        for r in RAILS))
    check("normalize URLs / subdomains / ports / addresses", lambda: [normalize_target(x)[0] for x in (
        "https://WWW.Stripe.com/pricing?x=1", "jobs.stripe.com:443", "jane@stripe.com", "stripe.com.",
        "http://user@vercel.com/", "1.2.3.4", "not a domain", "localhost")] == [
        "stripe.com", "jobs.stripe.com", "stripe.com", "stripe.com", "vercel.com", None, None, None])
    check("V23-03 protocol-relative / scheme-less URLs: '@' after / ? # never names the host",
          lambda: [normalize_target(x)[0] for x in (
              "//stripe.com/jobs", "//hr@stripe.com/x", "stripe.com/login?email=user@gmail.com",
              "stripe.com?next=a@gmail.com", "stripe.com#a@gmail.com", "https://stripe.com/u?e=a@gmail.com",
              "stripe.com/a?u=http://gmail.com", "stripe.com\\@gmail.com", "mailto:hr@stripe.com")] ==
          ["stripe.com"] * 9)
    check("V23-04 ports 1..65535 ASCII only, one root dot, Unicode separators folded",
          lambda: [normalize_target(x)[0] for x in (
              "stripe.com:1", "stripe.com:65535/x", "stripe\u3002com", "stripe\uff0ecom\uff61", "stripe.com\u3002")] ==
          ["stripe.com"] * 5 and all(normalize_target(x)[0] is None for x in (
              "stripe.com:", "stripe.com:abc", "stripe.com:0", "stripe.com:65536", "stripe.com:99999",
              "stripe.com:\uff14\uff14\uff13", "stripe.com:443:1", "stripe.com..", "stripe.com\u3002\u3002",
              "stripe.com.\uff0e", "stripe..com", "[::1]:443")))
    check("V23-05 domains file opened via one O_NOFOLLOW fd", lambda: _raises(lambda: read_domains_file(
        "zz-missing-%s.txt" % secrets.token_hex(8))) and _raises(lambda: read_domains_file(".")))
    check("V22-04 totals == catalog_totals() == pinned shape", lambda: not catalog_errors() and all(
        TOTALS[k] == v for k, v in catalog_totals().items()) and sorted(TOTALS) == sorted(TOTALS_KEYS))
    nest = "".join("(" for _ in range(MD_LINK_MAX_DEPTH)) + "x" + "".join(")" for _ in range(MD_LINK_MAX_DEPTH))
    check("V22-01 / V23-01 Markdown links unwrap up to depth 16 and fail closed past it", lambda: (
        unwrap_md_links("[60](a%s) USDC" % nest) == ("60 USDC", False) and
        unwrap_md_links("[60](a(%s)) USDC" % nest)[1] and
        unwrap_md_links("![[6[0](a(b))](c)](d) USDC") == ("60 USDC", False) and
        payment_text_errors("or [60](https://x.example/(a)) USDC", "t") and
        payment_text_errors("or [60](a(%s)) USDC" % nest, "t")))
    check("V23-06 numeric / hex entities rejected with or without ';'", lambda: all(
        numeric_entity_hit(x) for x in ("&#54&#48 USDC", "&#x36;0", "&#X36", "%26%2354", "&amp;#54;")) and not
        numeric_entity_hit("Sample & Quote #1 &body"))
    sample = sorted(B2B)[:3]
    check("exact + parent-domain matching", lambda: match_domain(sample[0]) == (sample[0], "exact") and
          match_domain("careers.eu." + sample[1]) == (sample[1], "parent") and
          match_domain("zz-unlisted-target.invalid") == (None, "none"))
    check("GTM quadrants re-derive from coverage flags", lambda: all(
        r["gtm_quadrant"] == (("dual_blitzscaler" if r["ads_active"] else ("stealth_hiring_zero_ads"
                              if r["ads_probed"] else "hiring_ads_unprobed")) if r["ats_platform"] else
                              ("paid_ads_no_ats" if r["ads_active"] else "quiet_verified"))
        for r in B2B.values()) and all(sum(1 for r in B2B.values() if r["gtm_quadrant"] == q["key"]) ==
                                       q["sample_domains"] for q in QUADRANTS))
    check("cohort hash: salted, order / duplicate invariant", lambda: (
        cohort_hash("b2b", ["a.com", "b.com"], SELF_TEST_SALT) == cohort_hash("b2b", ["b.com", "a.com", "a.com"],
                                                                              SELF_TEST_SALT) and
        cohort_hash("b2b", ["a.com"], SELF_TEST_SALT) != cohort_hash("b2b", ["a.com"], SELF_TEST_SALT + "x")))
    check("bad salts rejected", lambda: all(_raises(lambda s=s: check_salt(s)) for s in (
        "short", "has space here", "a" * 20, "ok-ok-ok&x")))
    rep = _quiet(lambda: match_domains(sample + ["https://careers." + sample[1] + "/jobs",
                                                 "zz-unlisted-target.invalid"], SELF_TEST_SALT))
    check("match-domains composes an audited quote", lambda: rep is not None)
    if rep is None:
        return results
    q = rep["quote"]
    names = set(sample) | {"zz-unlisted-target.invalid", "careers." + sample[1]}
    check("match-domains counts", lambda: rep["summary"]["submitted_unique"] == 5 and rep["summary"]["matched"] == 4)
    check("public Issue: count + salted hash only, zero target names", lambda: not audit_quote(q, names) and not any(
        n in url_values(q["issue_url"]).lower() for n in names) and str(q["target_count"]) in q["issue_url"])
    check("mailto: single recipient, subject/body only (V19-03)",
          lambda: not mailto_url_problems(q["mailto_url"]) and all(mailto_url_problems(u) for u in (
              q["mailto_url"] + "&cc=x", q["mailto_url"] + "&bcc=x",
              q["mailto_url"].replace("mailto:", "mailto:a%2C", 1),
              q["mailto_url"].replace("?subject=", "?to=x&subject=", 1))))
    check("audit catches a leaked domain in the public Issue", lambda: any("leaks" in e for e in audit_quote(
        dict(q, issue_url=q["issue_url"] + "%0A" + sample[0]), names)))
    paid = _quiet(lambda: match_domains(sample + ["https://careers." + sample[1] + "/jobs"], SELF_TEST_SALT))
    pq = paid["quote"] if paid else {}
    check("V32-04 mixed hit+miss list -> custom_harvest / no_pay, zero rail / amount / payment instruction", lambda: (
        (rep["fulfillment"]["fulfillment_mode"], rep["fulfillment"]["no_pay"], rep["fulfillment"]["unmatched_count"]) ==
        ("custom_harvest", True, 1) and q["no_pay"] is True and q["rail"] is None and q["amount_due"] is None and
        q["payment_instruction"] is None and not _AMOUNT_RE.search(url_values(q["mailto_url"])) and
        not any(w in url_values(q["mailto_url"]).lower() for w in NO_PAY_FORBIDDEN)))
    check("V32-03 one Target line per matched domain; unmatched -> Custom harvest target lines", lambda: (
        [x for x in url_values(q["mailto_url"]).split("\n") if x.startswith(TARGET_LINE_PREFIX)] ==
        [TARGET_LINE_PREFIX + d for d in sorted(sample)] and
        CUSTOM_LINE_PREFIX + "zz-unlisted-target.invalid" in url_values(q["mailto_url"]).split("\n") and
        "zz-unlisted-target.invalid" not in url_values(q["issue_url"])))
    check("V32-04 pure all-matched list stays in_stock with one salted amount", lambda: (
        (paid["fulfillment"]["fulfillment_mode"], pq["no_pay"]) == ("in_stock", False) and not audit_quote(pq, names) and
        _AMOUNT_RE.findall(url_values(pq["mailto_url"])) == [pq["amount_due"]]))
    check("V32-04 audit rejects a no-pay quote carrying an amount / instruction / wallet / in_stock flag", lambda: all(
        audit_quote(x, names) for x in (
            dict(q, mailto_url=q["mailto_url"] + _enc("\nsend exactly 59.001234 USDC")),
            dict(q, mailto_url=q["mailto_url"] + _enc("\nPrice $59")),
            dict(q, mailto_url=q["mailto_url"] + _enc("\nPayment instruction: later")),
            dict(q, mailto_url=q["mailto_url"] + _enc("\nwallet 0x" + "ab" * 20)),
            dict(q, mailto_url=q["mailto_url"] + _enc("\n" + TARGET_LINE_PREFIX + "zz-unlisted-target.invalid")),
            dict(q, fulfillment_mode="in_stock"), dict(q, rail=DEFAULT_RAIL))))
    mixed_order = _quiet(lambda: build_order_request(rep))
    check("V32-04 mixed order JSON is custom_live_harvest; tampered in_stock fails closed", lambda: (
        mixed_order["in_stock_or_custom_no_pay"]["status"] == "custom_live_harvest" and
        fulfillment_of(mixed_order) == {"fulfillment_mode": "custom_harvest", "no_pay": True, "matched_count": 3,
                                        "unmatched_count": 1} and
        any(e.startswith("V32-04") for e in order_request_errors(dict(mixed_order, in_stock_or_custom_no_pay=dict(
            mixed_order["in_stock_or_custom_no_pay"], status="in_stock")), rep))))
    wallet = "0x9b3d" + "ab" * 16 + "7422"
    wrep = _quiet(lambda: match_domains([sample[0], wallet, "0x9b3d...7422"], SELF_TEST_SALT))
    check("V27-02 wallets in a mixed --match-file are withheld and force custom_harvest", lambda: (
        wrep["fulfillment"]["wallet_targets"] == 2 and wrep["fulfillment"]["no_pay"] is True and
        wrep["summary"]["rejected_tokens"] == 0 and "9b3d" not in canonical_dumps(wrep).lower() and
        not wallet_address_hits(canonical_dumps(build_order_request(wrep)))))
    check("audit catches cc / second, emphasis or entity amount / pay-to-contract", lambda: all(audit_quote(x, names) for x in (
        dict(q, mailto_url=q["mailto_url"] + "&cc=x"),
        dict(q, mailto_url=q["mailto_url"] + _enc("\nor 1.000000 USDC")),
        dict(q, mailto_url=q["mailto_url"] + _enc("\nor **60** USDC")),
        dict(q, mailto_url=q["mailto_url"] + _enc("\nor &#54;&#48; USDC")),
        dict(q, mailto_url=q["mailto_url"] + _enc("\nor [60](https://x.example/(a(b))) USDC")),
        dict(q, mailto_url=q["mailto_url"] + _enc("\n" + TARGET_LINE_PREFIX + "&#54&#48 USDC")),
        dict(q, issue_url=q["issue_url"] + _enc("\n&#x36;0")),
        dict(pq, mailto_url=pq["mailto_url"] + _enc("\nor 1.000000 USDC")),
        dict(pq, mailto_url=pq["mailto_url"] + _enc("\nor **60** USDC")),
        dict(pq, payment_instruction=pq["payment_instruction"] + " Pay to " +
             RAIL_BY_KEY[pq["rail"]]["contract_address_masked"]))))
    check("8 distinct salted amounts for every slice", lambda: all(
        len(set(a["amount_due_micro"] for a in rail_amounts("0" * 64, sid))) == 8 for sid in SLICES))
    check("every rail composes a clean quote", lambda: all(not audit_quote(
        match_domains(sample, SELF_TEST_SALT, rail["key"])["quote"], set(sample)) for rail in RAILS))
    check("zero-overlap cohort falls back to the matrix catalog",
          lambda: match_domains(["zz-unlisted-target.invalid"], SELF_TEST_SALT)["recommendation"]["slice"] ==
          RECOMMEND["b2b_matrix_slice"])
    surv = _quiet(lambda: match_polymarket(None, 2000, False, SELF_TEST_SALT)["summary"]["survivors"])
    check("latency survivors are monotone (500 >= 1000 >= 2000)",
          lambda: surv["500"] >= surv["1000"] >= surv["2000"] > 0)
    check("every sector filter composes a clean quote", lambda: all(
        match_polymarket(sec, 2000, False, SELF_TEST_SALT)["recommendation"]["slice"] ==
        "poly-audit-50:sector:" + sec for sec in POLY_SECTORS))
    neg = _quiet(lambda: match_polymarket(None, 2000, True, SELF_TEST_SALT))
    check("NegRisk filter is honest about local stock", lambda: neg["summary"]["audit_negrisk_conversion_active"] ==
          sum(1 for r in POLY_AUDIT if r["conversion_events"] > 0) and neg["summary"]["pool"] == 0)
    check("unknown sector / latency / rail fail closed", lambda: _raises(
        lambda: match_polymarket("nope", 2000, False, SELF_TEST_SALT)) and _raises(
        lambda: match_polymarket(None, 750, False, SELF_TEST_SALT)) and _raises(
        lambda: match_domains(sample, SELF_TEST_SALT, "eth-usdc")))
    big = _quiet(lambda: match_domains(sorted(B2B)[:30], SELF_TEST_SALT))
    order = _quiet(lambda: build_order_request(big))
    check("order request JSON: <=25 sample, pinned demo SHA-256, zero wallets, no amount", lambda: (
        order["matched_domain_count"] == 30 and order["matched_domains_sample"] == sorted(B2B)[:25] and
        order["wallet_address_count"] == 0 and order["free_demo_bundle_release_v070"]["sha256"] ==
        DEMO_BUNDLE["sha256"] and not _AMOUNT_RE.search(order_json_text(order)) and
        order_request_errors(dict(order, private_email_mailto_url=order["private_email_mailto_url"] + _enc(
            "\nwallet " + RAILS[0]["contract_address"])), big) and
        order_request_errors(dict(order, public_github_issue_url=order["public_github_issue_url"] + _enc(
            "\n" + sorted(B2B)[0])), big)))
    check("order JSON keeps the 18-key v1 allowlist + 5-key v0.7.0 demo pin; v0.9.1 / Gists stay out", lambda: (
        len(ORDER_KEYS) == 18 and sorted(order) == sorted(ORDER_KEYS) and
        sorted(order["free_demo_bundle_release_v070"]) == list(ORDER_DEMO_KEYS) and
        order["free_demo_bundle_release_v070"]["release"] == "v0.7.0" and
        not any(x in order_json_text(order) for x in ("v0.9.1", "gist.github.com")) and
        order_request_errors(dict(order, free_demo_bundle_release_v070=dict(
            DEMO_BUNDLE, buyer_quickstart_bundle_release_v091=dict(BUYER_BUNDLE))), big)))
    links = live_links()
    link_text = "\n".join(live_link_lines() + [build_parser().format_help(), canonical_dumps(links)])
    check("live GitHub Release v0.9.1 + v0.7.0 and 27 Public Gists #1-#27 surfaced with zero wallet strings", lambda: (
        [r["release"] for r in links["releases"]] == ["v0.9.1", "v0.7.0"] and
        BUYER_BUNDLE["sha256"] == "6a5d0fb4031da1e12291c52a9939bbc3a4fbb2d620691fe70d9b10d73cb3ef10" and
        [g["number"] for g in links["public_gists"]] == list(range(1, 28)) and
        len(set(g["gist_id"] for g in PUBLIC_GISTS)) == 27 and
        all(re.fullmatch(r"[0-9a-f]{64}", r["sha256"]) and r["download_url"] == r["release_url"].replace(
            "/releases/tag/", "/releases/download/") + "/" + r["archive"] for r in links["releases"]) and
        all(re.fullmatch(r"[0-9a-f]{32}", g["gist_id"]) and g["url"] in link_text for g in PUBLIC_GISTS) and
        BUYER_BUNDLE["release_url"] in link_text and DEMO_RELEASE_URL in link_text and
        not wallet_address_hits(link_text) and "live_links" in big and big["live_links"] == links and
        wallet_address_hits("5d454b849bafbf9b9c7ac9c79f5f1842")))
    check("--targets / --match-file aliases on match-domains", lambda: all(
        f in build_parser()._subparsers._group_actions[0].choices["match-domains"].format_help()
        for f in ("--targets", "--match-file")))
    return results


def _quiet(fn):
    try:
        return fn()
    except Exception:  # noqa: BLE001 - surfaced as a failed self-test check by the caller
        return None


def _raises(fn):
    try:
        fn()
    except (CliError, ValueError):
        return True
    return False


# ---------------------------------------------------------------- CLI

def build_parser():
    # Why: textwrap breaks on the hyphens in tibo-official/polyedge-audit, so the epilog keeps its own line breaks.
    p = argparse.ArgumentParser(prog="match_my_targets.py", description=__doc__.splitlines()[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog="\n".join(["Companion tool: %s re-verifies the published sample CSVs offline "
                                                  "and quotes\nany single catalog slice." % COMPANION_TOOL, ""] +
                                                 live_link_lines()))
    p.add_argument("--self-test", action="store_true", help="run the offline self-test and exit")
    sub = p.add_subparsers(dest="command")

    def common(sp):
        sp.add_argument("--rail", default=DEFAULT_RAIL, help="settlement rail for the mailto quote (%s)"
                        % ", ".join(r["key"] for r in RAILS))
        sp.add_argument("--cohort-salt", default=None, help="reuse a salt to reproduce a cohort hash")
        sp.add_argument("--json", action="store_true")
        sp.add_argument("--emit-order-json", default=None, metavar="PATH",
                        help="also write a zero-wallet order-request JSON (symlink targets are refused)")

    d = sub.add_parser("match-domains", help="overlap your B2B domains with the verified sample")
    d.add_argument("--domains", default="", help="comma-separated domains or URLs")
    d.add_argument("--targets", default="", help="alias of --domains (mixed lists like stripe.com,unknownxyz.example)")
    d.add_argument("--domains-file", default=None, help="text / CSV file of domains or URLs (one or more per line)")
    d.add_argument("--match-file", default=None, help="alias of --domains-file; 0x wallets inside are withheld")
    common(d)
    m = sub.add_parser("match-polymarket", help="filter the verified Polymarket samples")
    m.add_argument("--sector", default=None, choices=POLY_SECTORS)
    m.add_argument("--max-latency-ms", type=int, default=2000, choices=LATENCIES)
    m.add_argument("--negrisk-only", action="store_true")
    common(m)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.self_test:
        results = self_test()
        for name, ok in results:
            sys.stdout.write("%s %s\n" % ("PASS" if ok else "FAIL", name))
        passed = sum(1 for _n, ok in results if ok)
        sys.stdout.write("SELF-TEST %s %d/%d\n" % ("PASS" if passed == len(results) else "FAIL", passed,
                                                    len(results)))
        return 0 if passed == len(results) else 2
    if not args.command:
        build_parser().print_usage(sys.stderr)
        sys.stderr.write("error: choose match-domains, match-polymarket or --self-test\n")
        return 1
    try:
        errs = catalog_errors()
        if errs:
            raise CliError("CATALOG_TAMPERED", "; ".join(errs), exit_code=2)
        salt = args.cohort_salt if args.cohort_salt is not None else new_salt()
        if args.command == "match-domains":
            tokens = split_tokens((args.domains + "," + args.targets).replace(",", "\n"))
            for path in (args.domains_file, args.match_file):
                tokens += read_domains_file(path) if path else []
            if not tokens:
                raise CliError("NO_TARGETS", "pass --targets / --domains and/or --match-file / --domains-file")
            rep = match_domains(tokens, salt, args.rail)
            text = render_b2b(rep)
        else:
            rep = match_polymarket(args.sector, args.max_latency_ms, args.negrisk_only, salt, args.rail)
            text = render_poly(rep)
        if args.emit_order_json:
            if any(p and _same_file(p, args.emit_order_json) for p in (getattr(args, "domains_file", None),
                                                                         getattr(args, "match_file", None))):
                raise CliError("OUTPUT_IS_INPUT", "order JSON output must not overwrite the domains file")
            data = order_json_text(build_order_request(rep)).encode("utf-8")
            write_order_json(args.emit_order_json, data)
            sys.stderr.write("order request JSON written: %s (%d bytes, sha256 %s)\n"
                             % (Path(args.emit_order_json).name, len(data), sha256_hex(data)))
    except CliError as exc:
        if getattr(args, "json", False):
            sys.stdout.write(json.dumps({"status": "ERROR", "code": exc.code, "detail": exc.detail},
                                        sort_keys=True) + "\n")
        else:
            sys.stderr.write("error %s: %s\n" % (exc.code, exc.detail))
        return exc.exit_code
    sys.stdout.write(json.dumps(rep, sort_keys=True, indent=2) + "\n" if args.json else text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
