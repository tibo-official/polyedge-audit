#!/usr/bin/env python3
"""polyedge-audit 10-second quickstart (Python 3.9+, stdlib only, offline): verify samples, print proofs, quote.

Any unmatched domain or wallet (--domain / --targets / --match-file, mixed hit+miss lists included) turns the whole ask
into a quote-first custom live harvest: fulfillment_mode=custom_harvest, no_pay=true, zero payment instructions and an
explicit QUOTE_ONLY mailto marker (V32-04 / V33-01 / V34). Private mailto bodies carry one `Target: <domain>` line per
matched domain (V32-03) and zero wallets (V27-02). Live pointers: GitHub Release v0.9.2 buyer bundle alongside
v0.9.1..v0.7.0 and 29 Public Gists (#1-#29, including Gist #28 ebbf3b098746075e102499a4ccdc883e).
"""
import sys
sys.dont_write_bytecode = True

import argparse, collections, csv, hashlib, io, json, os, re, stat, statistics, tempfile, urllib.parse  # noqa: E401,E402
from pathlib import Path  # noqa: E402

PINS = {
    "ads-radar-25-sample.csv": "4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa",
    "ats-snapshot-25-sample.csv": "164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64",
    "b2b-verified-coverage.csv": "df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7",
    "poly-audit-50-sample.csv": "92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d",
}
EMAIL = "tibo95271@gmail.com"
ISSUE_BASE = "https://github.com/tibo-official/polyedge-audit/issues/new"
TEMPLATE = "sample-quote-request.yml"
ORDER_SCHEMA, ORDER_CAP, ORDER_COUNT_MAX, TOOL_VERSION = "polyedge-audit-order-request/v1", 25, 5000, "1.2.0"
# Why: inquiry_desk.parse_embedded_order_request_json() rejects any top-level key outside this exact 18-key allowlist.
ORDER_KEYS = ("cohort_sha256", "free_demo_bundle_release_v070", "in_stock_or_custom_no_pay", "matched_domain_count",
              "matched_domains_sample", "mode", "price_usd", "private_email_mailto_url", "public_github_issue_url",
              "recommended_scope_label", "recommended_sku", "recommended_slice", "schema", "snapshot_utc",
              "target_count", "ticket", "tool_version", "wallet_address_count")
SLICE_RE = re.compile(r"[a-z0-9-]{3,32}:[a-z]{3,16}:[a-z0-9_]{2,48}")
RELEASE_BASE = "https://github.com/tibo-official/polyedge-audit/releases/"
DEMO_URL = RELEASE_BASE + "tag/v0.7.0"
DEMO_SHA256 = "2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17"
DEMO_BUNDLE = {"release": "v0.7.0", "archive": "polyedge_demo_preview_bundle_v0.7.0.tar.gz", "bytes": 4660,
               "sha256": DEMO_SHA256, "release_url": DEMO_URL,
               "download_url": RELEASE_BASE + "download/v0.7.0/polyedge_demo_preview_bundle_v0.7.0.tar.gz"}
BUYER_URL = RELEASE_BASE + "tag/v0.9.2"
BUYER_BUNDLE = {"release": "v0.9.2", "archive": "polyedge_buyer_quickstart_bundle_v0.9.2.tar.gz", "bytes": 181066,
                "sha256": "bb45f0973184c730d3adb0a315cbaed7f8c6972ee05f43b6948195bcfb9e59d2", "release_url": BUYER_URL,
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
PINNED_RELEASES = (dict(BUYER_BUNDLE, role="buyer quickstart bundle"),) + tuple(
    dict(r, role="prior buyer quickstart bundle") for r in PRIOR_RELEASES) + (
    dict(DEMO_BUNDLE, role="free demo preview bundle"),)
# Why: agent_order_protocol_cli / inquiry_desk accept only this 5-key v0.7.0 pin; v0.9.2..v0.8.0 and Gists stay in stdout / --json.
ORDER_DEMO_KEYS = ("archive", "bytes", "download_url", "release", "sha256")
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
GISTS = tuple({"number": n, "short_id": g[:8], "filename": f, "title": t, "url": "https://gist.github.com/tibo-official/" + g}
              for n, g, f, t in GIST_ROWS)
TARGET_PREFIX, CUSTOM_PREFIX, QUOTE_ONLY_MARKER = "Target: ", "Custom harvest target: ", "QUOTE_ONLY"
NO_PAY_LINE = ("Payment: none with this request. No wallet connection, address or transfer is needed; the desk confirms the "
               "scope and the deliverable row count (it can be 0) first.")
PAY_WORDS_RE = re.compile(r"(?i)send exactly|payment instruction|receive address|settlement network|pay now|"
                          r"(?<![0-9.])[0-9]+\.[0-9]{6}(?![0-9])|\$[0-9]")
MAX_BYTES, MATCH_BYTES, MATCH_CAP = 8 * 1024 * 1024, 2 * 1024 * 1024, 10000
# Why: output must never carry a wallet, token contract or truncated wallet (0x9b3d...), on any chain.
WALLET_RE = re.compile(r"0x[0-9a-fA-F]{4,}|\b(?:T[1-9A-HJ-NP-Za-km-z]{33}|[1-9A-HJ-NP-Za-km-z]{32,44})\b")
DOMAIN_RE = re.compile(r"^(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
HIT_KEYS = ("in_ats_pool", "ats_platform", "open_roles_count", "ads_active", "ads_domain_bound_creatives")
SECOND_LEVEL = {"co", "com", "org", "net", "ac", "gov", "edu", "ne", "or"}
EVM_RE, POLY_ID_RE = re.compile(r"(?<![0-9A-Za-z])0x[0-9a-fA-F]{40}(?![0-9A-Za-z])"), re.compile(r"0x[0-9a-fA-F]{4}\.\.\.[0-9a-fA-F]{4}")
SPLIT_RE, TLD_RE = re.compile(r"[\s,;|\"'<>(){}\[\]]+"), re.compile(r"\.[a-z][a-z0-9-]+$")

class VerifyError(Exception):
    hint = " (run inside a polyedge-audit clone or pass --repo-root)"

InputError = type("InputError", (VerifyError,), {"hint": ""})

def wallet_hit(text):
    # Why: Gists #2/#3/#9/#27 have 0-free 32-hex ids that look Base58; exempt only these exact pinned URLs.
    for g in GISTS:
        text = text.replace(g["url"], "")
    return WALLET_RE.search(text) or WALLET_RE.search(urllib.parse.unquote(text))

def safe_read(path, cap=MAX_BYTES, err=VerifyError):
    try:
        fd = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0))
    except OSError as exc:  # ELOOP here means the final path component is a symlink
        raise err("refused %s: %s" % (path.name, exc.strerror or "cannot open"))
    try:
        if not stat.S_ISREG((st := os.fstat(fd)).st_mode) or st.st_size > cap:
            raise err("refused %s: not a regular file under %d bytes" % (path.name, cap))
        chunks, total = [], 0
        while total <= cap:
            chunk = os.read(fd, 65536)
            if not chunk:
                return b"".join(chunks)
            total += len(chunk)
            chunks.append(chunk)
        raise err("refused %s: grew past the size cap" % path.name)
    finally:
        os.close(fd)

def real_dir(path):
    if path.is_symlink() or not path.is_dir():
        raise VerifyError("refused %s/: missing, symlinked or not a directory" % path.name)
    return path

def verify(root, pins=PINS):
    doc = json.loads(safe_read(real_dir(root / "checkout") / "sample-slices.json").decode("utf-8"))
    if not isinstance(doc, dict) or not isinstance(doc.get("skus"), list) or not doc["skus"]:
        raise VerifyError("checkout/sample-slices.json has no skus list")
    if doc.get("sample_csvs_sha256") is not None and doc["sample_csvs_sha256"] != pins:
        raise VerifyError("checkout/sample-slices.json digest map disagrees with the pinned SHA-256 set")
    samples, rows, files = real_dir(root / "samples"), {}, []
    for name in sorted(pins):
        blob = safe_read(samples / name)
        digest = hashlib.sha256(blob).hexdigest()
        if digest != pins[name]:
            raise VerifyError("TAMPERED %s: sha256 %s... != pinned %s..." % (name, digest[:12], pins[name][:12]))
        rows[name] = list(csv.DictReader(io.StringIO(blob.decode("utf-8"))))
        files.append({"name": name, "rows": len(rows[name]), "sha256_12": digest[:12]})
    return doc, rows, files

def num(value):
    return float(value) if re.fullmatch(r"-?\d+(?:\.\d+)?", value or "") else 0.0

def post_fee_roi(r):
    buy = num(r.get("nominal_buy_usd"))
    return round((num(r.get("nominal_pre_fee_realized_pnl_usd")) - num(r.get("conservative_fee_drag_upper_usd")))
                 / buy * 100, 2) if buy > 0 else None

def proofs(rows):
    poly, b2b = rows["poly-audit-50-sample.csv"], rows["b2b-verified-coverage.csv"]
    elig = [r for r in poly if r.get("copy_eligible") == "true" and num(r.get("nominal_buy_usd")) > 0]
    roi = sorted(x for x in map(post_fee_roi, elig) if x > 0)
    total = lambda key: int(sum(num(r.get(key)) for r in poly))  # noqa: E731
    both = [r for r in b2b if r.get("in_ats_pool") == "true" and r.get("ads_active") == "true"
            and num(r.get("open_roles_count")) > 0]
    top = sorted(((round(num(r["ads_domain_bound_creatives"]) / num(r["open_roles_count"]), 2), r["domain"],
                   int(num(r["ads_domain_bound_creatives"])), int(num(r["open_roles_count"]))) for r in both),
                 key=lambda t: (-t[0], t[1]))[:3]
    return {
        "polymarket_fee_cliff": {"wallets": len(poly), "copy_eligible": len(elig), "post_fee_survivors": len(roi),
                                 "median_post_fee_roi_pct": round(statistics.median(roi), 2) if roi else None,
                                 "top_post_fee_roi_pct": roi[-1] if roi else None},
        "negrisk_conversion": {"wallets_with_conversions": sum(1 for r in poly if num(r.get("conversion_events")) > 0),
                               "conversion_events": total("conversion_events"), "split_events": total("split_events"),
                               "merge_events": total("merge_events")},
        "b2b_ats_x_ads": {"domains": len(b2b), "ats_and_ads_active": len(both), "top_ad_to_role": [
            {"domain": d, "ratio": x, "creatives": c, "open_roles": o} for x, d, c, o in top]},
    }

def normalize_domain(raw, strict=True):
    d = re.sub(r"^[a-z][a-z0-9+.-]*://", "", (raw or "").strip().lower())
    d = re.split(r"[/?#]", d)[0].rsplit("@", 1)[-1].split(":")[0].rstrip(".")
    d = d[4:] if d.startswith("www.") else d
    if strict and not DOMAIN_RE.match(d):
        raise ValueError("not a domain: %r" % (raw or "")[:80])
    return d if DOMAIN_RE.match(d) else ""

def registrable(d):
    lab = d.split(".")
    return ".".join(lab[-3:] if len(lab) >= 3 and len(lab[-1]) == 2 and lab[-2] in SECOND_LEVEL else lab[-2:])

def domain_index(rows):
    b2b = {r["domain"]: r for r in rows["b2b-verified-coverage.csv"]}
    return b2b, {registrable(k): b2b[k] for k in sorted(b2b, reverse=True)}

def match_domain(domain, rows, idx=None):
    (b2b, by_reg), reg = idx or domain_index(rows), registrable(domain)
    hit = b2b.get(domain) or b2b.get(reg) or by_reg.get(reg)
    if hit is None:
        return {"domain": domain, "match": "none", "note": "not in the free preview; quote a custom live harvest"}
    return dict({"domain": domain, "match": "exact" if hit["domain"] == domain else "registrable",
                 "matched_domain": hit["domain"]}, **{k: hit.get(k, "") for k in HIT_KEYS})

def scan_targets(text, kind, nbytes):
    found, skipped = {}, 0
    for cell in text.replace("\\/", "/").splitlines():
        found.update({w.lower(): "wallet" for w in EVM_RE.findall(cell) if w.lower() not in found})
        for d in (normalize_domain(t, strict=False) for t in SPLIT_RE.split(EVM_RE.sub(" ", cell)) if "." in t):
            skipped += bool(WALLET_RE.search(d))  # Why: never echo a wallet-like token, even disguised as a hostname
            found.setdefault(d, "domain") if d and not WALLET_RE.search(d) and TLD_RE.search(d) else None
    return {"format": kind, "bytes": nbytes, "found": found, "skipped": skipped}

def finish_targets(parts, flag):
    found, skipped = {}, 0
    for part in parts:
        skipped += part["skipped"]
        for k, v in part["found"].items():
            found.setdefault(k, v)
    if not (keys := list(found)):
        raise ValueError("no domains or 0x wallet addresses found in %s" % flag)
    return {"format": "+".join(p["format"] for p in parts), "bytes": sum(p["bytes"] for p in parts),
            "stats": {"unique_found": len(keys), "truncated": len(keys) > MATCH_CAP, "skipped_wallet_like": skipped},
            **{k + "s": [x for x in keys[:MATCH_CAP] if found[x] == k] for k in ("domain", "wallet")}}

def scan_file(path):
    path = Path(path)
    if (kind := path.suffix.lower().lstrip(".")) not in ("txt", "csv", "jsonl"):
        raise ValueError("--match-file must be a .txt, .csv or .jsonl file")
    blob = safe_read(path, MATCH_BYTES, InputError)
    return scan_targets(blob.decode("utf-8-sig", "replace"), kind, len(blob))

def scan_cli(text):
    if len(text.encode("utf-8")) > MATCH_BYTES:
        raise ValueError("--targets is larger than %d bytes; use --match-file" % MATCH_BYTES)
    return scan_targets(text.replace(",", "\n"), "cli", len(text.encode("utf-8")))

def read_targets(path):
    return finish_targets([scan_file(path)], "--match-file")

def match_targets(doc, rows, t):
    idx, n_dom, n_wal = domain_index(rows), len(t["domains"]), len(t["wallets"])
    ats_n, ads_n = (collections.Counter(registrable(r.get(k) or "") for r in rows[f]) for k, f in
                    (("company_domain", "ats-snapshot-25-sample.csv"), ("target_domain", "ads-radar-25-sample.csv")))
    idx[1].update({k: dict(dict.fromkeys(HIT_KEYS, "-"), domain=k) for k in ats_n + ads_n if k not in idx[1]})  # sample-only
    poly = {(r["wallet"][2:6] + r["wallet"][-4:]).lower(): r for r in rows["poly-audit-50-sample.csv"]
            if POLY_ID_RE.fullmatch(r.get("wallet") or "")}  # Why: public rows keep only first4...last4 hex
    every = [dict(match_domain(d, rows, idx), sample_ats_rows=ats_n[registrable(d)], sample_ads_rows=ads_n[registrable(d)])
             for d in t["domains"]]
    hits = [h for h in every if h["match"] != "none"]
    whits = [{"trader": r.get("user_name") or "anon", "match": "fingerprint", "post_fee_roi_pct": post_fee_roi(r), **{k: r.get(
        k, "") for k in ("copy_eligible", "leaderboard_rank")}} for r in filter(None, (poly.get(w[2:6] + w[-4:]) for w in t["wallets"]))]
    price = {s.get("code"): s for s in doc["skus"] if 39 <= num(str(s.get("price_usd"))) <= 179}
    ats, ads = (any(h.get(k) == "true" or h[n] for h in hits) for k, n in
                (("in_ats_pool", "sample_ats_rows"), ("ads_active", "sample_ads_rows")))
    dom = ("B2B-INTENT-MATRIX" if n_dom > 25 else "B2B-INTENT-25") if ats == ads else "ATS-SNAPSHOT-25" if ats else "ADS-RADAR-25"
    picks = [price[c] for c in ([dom] if n_dom else []) + (["POLY-AUDIT-50"] if n_wal else []) if c in price]
    n_hit = len(hits) + len(whits)
    rate, top = round(100.0 * n_hit / max(n_dom + n_wal, 1), 1), sorted(hits, key=lambda h: (
        -num(h["ads_domain_bound_creatives"]), -num(h["open_roles_count"]), h["domain"]))[:10]
    return {"format": t["format"], "bytes": t["bytes"], "targets": dict(total=n_dom + n_wal, domains=n_dom, wallets=n_wal, **t["stats"]),
            "matched": {"total": n_hit, "domains": len(hits), "wallets": len(whits)}, "hit_rate_pct": rate,
            "summary": "%d targets (%d domains, %d wallets) -> %d verified sample hits (%d domains, %d wallets), %.1f%% hit rate" % (
                n_dom + n_wal, n_dom, n_wal, n_hit, len(hits), len(whits), rate), "top_domain_hits": top,
            "top_wallet_hits": sorted(whits, key=lambda h: -(h["post_fee_roi_pct"] or -1e9))[:5],
            "recommended": {"sku": picks[0]["code"], "price_usd": picks[0].get("price_usd"), "title": picks[0].get("title"),
                            "reason": "%d domains (ATS signal=%s, Ads signal=%s), %d wallets" % (n_dom, ats, ads, n_wal),
                            "also": ["%s $%s" % (x["code"], x.get("price_usd")) for x in picks[1:]]} if picks else None,
            "mailto_scope": list(dict.fromkeys([h["domain"] for h in hits] + t["domains"]))[:25], "_matched": [h["domain"] for h in hits],
            "_unmatched": [h["domain"] for h in every if h["match"] == "none"], "_wallets_unmatched": n_wal - len(whits)}

def fill_lines(fill, has_targets):
    if fill["no_pay"]:
        return ["Fulfillment: custom_harvest (%s, no_pay=true): %d target(s) are outside the verified free preview, so the "
                "whole list is a quote-first custom live harvest." % (QUOTE_ONLY_MARKER, fill["unmatched_count"]), NO_PAY_LINE]
    return ["Fulfillment: in_stock (no_pay=false): %s. Quote first; nothing is due until the desk confirms the scope." % (
        "all %d target(s) matched the verified free preview" % fill["matched_count"] if has_targets else "catalog sample quote")]

def links(doc, sku, total_rows, label=None, fill=None, sample=(), unmatched=(), public_lines=(), private_lines=()):
    rec = next(s for s in doc["skus"] if s.get("code") == sku)
    url = ((doc.get("slices") or {}).get(rec.get("default_slice") or "") or {}).get("issue_url") or ""
    option = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query)).get("sku") or ""
    option, scope, q = option if option.startswith(sku + " (") else sku, label or "(add your targets here)", urllib.parse.quote
    fill = fill or {"no_pay": False, "matched_count": 0, "unmatched_count": 0}
    proof = "Quickstart proof: 4 pinned sample CSVs verified (%d rows). SKU: %s. Scope: %s." % (total_rows, sku, scope)
    tail = fill_lines(fill, bool(label))
    # Why: V32-03 - one `Target: <domain>` line per matched_domains_sample entry, as agent_order_protocol_cli parses them.
    private = list(private_lines) + [TARGET_PREFIX + d for d in sample] + [CUSTOM_PREFIX + d for d in unmatched[:ORDER_CAP]]
    if len(unmatched) > ORDER_CAP:
        private.append("Custom harvest targets not listed: %d more (I will attach the full list)." % (len(unmatched) - ORDER_CAP))
    issue = "%s?template=%s&title=%s%s&targets=%s" % (
        ISSUE_BASE, TEMPLATE, q("[Sample & Quote]: %s quickstart · %s" % (sku, scope), safe=""),
        "" if fill["no_pay"] else "&sku=" + q(option, safe=""),  # Why: the form's sku option embeds the flat price
        q("\n".join([proof] + list(public_lines) + tail + [
            "Reply channel: public GitHub Issue thread, visible to anyone. Never paste private keys."]), safe=""))
    subj = "%s | Custom harvest scope | %s | %s" % (QUOTE_ONLY_MARKER, sku, scope) if fill["no_pay"] else \
        "Private quote lock | %s | %s" % (sku, scope)
    reply = ("Reply channel: private email. Please confirm the scope and deliverable row count by private email reply "
             "before any quote." if fill["no_pay"] else
             "Reply channel: private email. Please send the locked quote by private email reply.")
    mail = "mailto:%s?subject=%s&body=%s" % (EMAIL, q(subj, safe=""), q("\n".join([proof] + private + tail + [reply]), safe=""))
    return {"issue_url": issue, "mailto_url": mail}

def mail_body_lines(url):
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query)).get("body", "").split("\n")

def render(r):
    p, out = r["proofs"], ["polyedge-audit quickstart: VERIFIED %d sample CSVs, %d rows" % (len(r["files"]), r["rows_total"])]
    out += ["  ok  %-28s %4d rows  sha256 %s..." % (f["name"], f["rows"], f["sha256_12"]) for f in r["files"]]
    pf, nr, bx = p["polymarket_fee_cliff"], p["negrisk_conversion"], p["b2b_ats_x_ads"]
    out.append("1. Polymarket fee cliff: %d/%d wallets (%d copy-eligible) stay positive after worst-case fees; median "
               "post-fee ROI %s%%, top %s%%" % (pf["post_fee_survivors"], pf["wallets"], pf["copy_eligible"],
                                                pf["median_post_fee_roi_pct"], pf["top_post_fee_roi_pct"]))
    out.append("2. NegRisk conversions: %d wallets, %d conversion / %d split / %d merge events" % (
        nr["wallets_with_conversions"], nr["conversion_events"], nr["split_events"], nr["merge_events"]))
    out.append("3. B2B ATS x Google Ads: %d of %d domains hiring + advertising; top ad-to-role: %s" % (
        bx["ats_and_ads_active"], bx["domains"], ", ".join(
            "%s %.2f (%d/%d)" % (t["domain"], t["ratio"], t["creatives"], t["open_roles"]) for t in bx["top_ad_to_role"])))
    m = r.get("domain_match") or {}
    out += ["Domain %s: " % m["domain"] + (m.get("note") or "{match} match {matched_domain} | ats={in_ats_pool} {ats_platform} "
            "roles={open_roles_count} | ads_active={ads_active} creatives={ads_domain_bound_creatives}".format(**m))] if m else []
    if (mf := r.get("match")):
        out.append(("Target list" if "cli" in mf["format"] else "Match file") + " ({format}, {bytes} bytes): {summary}".format(**mf))
        out += ["  {domain} -> {matched_domain} ({match}) | ATS {in_ats_pool} {ats_platform} {open_roles_count} roles | Ads "
                "{ads_active} {ads_domain_bound_creatives} creatives | sample rows {sample_ats_rows}/{sample_ads_rows}".format(**d)
                for d in mf["top_domain_hits"]]
        out += ["  wallet {trader} ({match}) copy={copy_eligible} post-fee ROI {post_fee_roi_pct}%".format(**w) for w in mf["top_wallet_hits"]]
        out += ["Recommended lowest-cost SKU: {sku} ${price_usd} ({reason})".format(**rec) + " + ".join([""] + rec["also"])
                ] if (rec := mf["recommended"]) else []
    fl = r["fulfillment"]
    out.append("Fulfillment: {fulfillment_mode} (no_pay={no_pay}, matched={matched_count}, unmatched={unmatched_count})".format(**fl)
               + (": quote-first custom live harvest, zero payment instructions" if fl["no_pay"] else ""))
    out.append("SKUs (catalog reference only; custom live harvest is quote-first, no payment requested):" if fl["no_pay"]
               else "SKUs (USDC/USDT, quote first, pay nothing until the desk confirms):")
    out += ["  %s %-18s $%-4s %s" % ("*" if s["code"] == r["sku"] else " ", s["code"], s["price_usd"], s["title"])
            for s in r["skus"]]
    out += ["Order scope JSON (zero wallet, sha256 %s...): %s" % (o["sha256"][:12], o["file"])] if (o := r.get("order_json")) else []
    return "\n".join(out + ["Public Issue Form (zero wallet): " + r["links"]["issue_url"],
                            "Private quote lock: " + r["links"]["mailto_url"],
                            "%d live Public Gists (#1-#%d), stdlib-only, verify offline:" % (len(GISTS), len(GISTS))] + [
        "Public Gist #{number} ({short_id}) {filename}, {title}: {url}".format(**g) for g in GISTS] + [
        "Buyer quickstart bundle (GitHub Release %s %s, %d bytes, sha256 %s..., no wallet, no pay): %s" % (
            BUYER_BUNDLE["release"], BUYER_BUNDLE["archive"], BUYER_BUNDLE["bytes"], BUYER_BUNDLE["sha256"][:12], BUYER_URL),
        "Prior releases (verify offline, no wallet, no pay): " + ", ".join(
            "%s (sha256 %s...)" % (pr["release"], pr["sha256"][:12]) for pr in PRIOR_RELEASES),
        "Free demo bundle (GitHub Release v0.7.0 .tar.gz, no wallet, no pay): " + DEMO_URL])

def live_links():
    return {"releases": [dict(r) for r in PINNED_RELEASES], "public_gists": [dict(g) for g in GISTS]}

def order_scope(doc, res, matched, n_tgt):
    rec, cap, fill = next(s for s in doc["skus"] if s.get("code") == res["sku"]), lambda n: min(n, ORDER_COUNT_MAX), res["fulfillment"]
    poly = res["sku"] == "POLY-AUDIT-50"
    sample = [] if poly else matched[:ORDER_CAP]  # Why: desk rejects domains on a wallet SKU
    custom = fill["no_pay"] or (bool(n_tgt) and not matched and not poly)  # Why: V32-04 / V27-01 - any miss is no-pay
    order = {"schema": ORDER_SCHEMA, "tool_version": TOOL_VERSION, "recommended_sku": res["sku"],
             "price_usd": rec.get("price_usd"), "target_count": cap(n_tgt), "matched_domain_count": 0 if poly else cap(len(matched)),
             "matched_domains_sample": sample, "wallet_address_count": 0,
             "in_stock_or_custom_no_pay": {"status": "custom_live_harvest" if custom else "in_stock",
                                           "unmatched_targets_custom_live_harvest": cap(max(n_tgt - len(matched), 0)),
                                           "payment_due_now": False, "wallet_connection_required": False},
             "free_demo_bundle_release_v070": {k: DEMO_BUNDLE[k] for k in ORDER_DEMO_KEYS},
             "public_github_issue_url": res["links"]["issue_url"], "private_email_mailto_url": res["links"]["mailto_url"]}
    if [x[len(TARGET_PREFIX):] for x in mail_body_lines(order["private_email_mailto_url"]) if x.startswith(TARGET_PREFIX)] != sample:
        raise VerifyError("refused order JSON: mailto Target lines differ from matched_domains_sample")
    slice_id = rec.get("default_slice")
    if isinstance(slice_id, str) and SLICE_RE.fullmatch(slice_id) and slice_id.startswith(res["sku"].lower() + ":"):
        order["recommended_slice"] = slice_id
    if isinstance(doc.get("snapshot_utc"), str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", doc["snapshot_utc"]):
        order["snapshot_utc"] = doc["snapshot_utc"]
    if set(order) - set(ORDER_KEYS):
        raise VerifyError("refused order JSON: keys outside the 18-key order-request/v1 allowlist")
    if custom and QUOTE_ONLY_MARKER not in urllib.parse.unquote(order["private_email_mailto_url"]):
        raise VerifyError("refused order JSON: custom live harvest mailto lacks QUOTE_ONLY marker")
    text = json.dumps(order, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    if any(r["archive"] in text or r["release_url"] in text for r in (BUYER_BUNDLE,) + PRIOR_RELEASES) or \
            "gist.github.com" in text:
        raise VerifyError("refused order JSON: non-v0.7.0 release or Gist pointers leaked into order-request/v1")
    if wallet_hit(text):
        raise VerifyError("refused order JSON: contains a wallet-like string")
    return text.encode("ascii")

def regular_or_missing(path):
    if os.path.lexists(str(path)) and not stat.S_ISREG(os.lstat(str(path)).st_mode):  # Why: never write through a planted link
        raise InputError("refused %s: --emit-order-json target is a symlink or not a regular file" % path.name)

def write_order(path, blob):
    path, tmp = Path(path), None
    regular_or_missing(path)
    try:  # mkstemp opens O_CREAT|O_EXCL|O_NOFOLLOW; os.replace swaps the link itself, never its target
        fd, tmp = tempfile.mkstemp(prefix=".%s." % path.name, suffix=".tmp", dir=str(path.parent))
        with os.fdopen(fd, "wb") as fh:
            fh.write(blob), fh.flush(), os.fsync(fh.fileno())
        regular_or_missing(path)
        os.replace(tmp, str(path))
    except (OSError, InputError) as exc:
        if tmp and os.path.lexists(tmp):
            os.unlink(tmp)
        raise exc if isinstance(exc, InputError) else InputError("refused %s: %s" % (path.name, exc.strerror or "cannot write"))

def run(root, domain=None, sku=None, as_json=False, pins=PINS, match_file=None, order_path=None, targets=None):
    doc, rows, files = verify(root, pins)
    codes, slices = [s.get("code") for s in doc["skus"]], doc.get("slices") or {}
    parts = ([scan_file(match_file)] if match_file else []) + ([scan_cli(targets)] if targets else [])
    mf = match_targets(doc, rows, finish_targets(parts, "--match-file / --targets")) if parts else None
    sku = sku or ((mf or {}).get("recommended") or {}).get("sku") or (domain and "B2B-INTENT-25" in codes and "B2B-INTENT-25") or (slices.get(doc.get("default_slice") or "") or {}).get("sku") or codes[0]
    if sku not in codes:
        raise ValueError("unknown --sku %r; choose from %s" % (sku, ", ".join(codes)))
    res = {"status": "VERIFIED", "rows_total": sum(f["rows"] for f in files), "files": files, "proofs": proofs(rows),
           "sku": sku, "skus": [{k: s.get(k) for k in ("code", "price_usd", "title")} for s in doc["skus"]],
           "live_links": live_links()}
    if domain:
        res["domain_match"] = match_domain(normalize_domain(domain), rows)
    dm, mf_ = res.get("domain_match"), mf or {}
    matched = sorted(set(mf_.pop("_matched", [])) | ({dm["domain"]} if dm and dm["match"] != "none" else set()))
    unmatched = [d for d in dict.fromkeys(mf_.pop("_unmatched", []) + ([dm["domain"]] if dm and dm["match"] == "none" else []))
                 if d not in matched]
    w_total, w_miss = mf_.get("targets", {}).get("wallets", 0), mf_.pop("_wallets_unmatched", 0)
    n_tgt = len(matched) + len(unmatched)
    res["fulfillment"] = fill = {"fulfillment_mode": "custom_harvest" if unmatched or w_miss else "in_stock",
                                 "no_pay": bool(unmatched or w_miss), "matched_count": len(matched),
                                 "unmatched_count": len(unmatched) + w_miss, "unmatched_targets": unmatched[:ORDER_CAP],
                                 "matched_wallets": w_total - w_miss, "unmatched_wallets": w_miss}
    sample = [] if sku == "POLY-AUDIT-50" else matched[:ORDER_CAP]
    label = "%d-target list" % (n_tgt + w_total) if mf else "1 target" if domain else None
    pub, priv = [], ["Matched domains: %d (%d listed below)." % (len(matched), len(sample))] if label else []
    if matched and len(sample) < len(matched):
        priv.append("Matched domains not listed: %d (%s)." % (len(matched) - len(sample), "outside the POLY-AUDIT-50 wallet "
                                                               "scope" if not sample else "first %d listed" % ORDER_CAP))
    if mf:  # Why: public Issue gets counts only; wallets never leave this machine, domains go only via private mail.
        pub = ["%s: %s." % ("Target list" if "cli" in mf["format"] else "Match file", mf["summary"]),
               "Target list withheld from this public Issue; wallet addresses are never included."]
        priv = pub[:1] + priv + (["Wallets: %d submitted (%d matched by sample fingerprint, %d custom harvest); addresses "
                                  "withheld, I will share them privately." % (w_total, w_total - w_miss, w_miss)] if w_total else [])
        res["match"] = mf
    elif domain:
        pub = ["Target domain withheld from this public Issue."]
    res["links"] = links(doc, sku, res["rows_total"], label, fill, sample, unmatched, pub, priv)
    if fill["no_pay"] and (any(PAY_WORDS_RE.search(urllib.parse.unquote(u)) for u in res["links"].values()) or
                           QUOTE_ONLY_MARKER not in urllib.parse.unquote(res["links"]["mailto_url"])):
        raise VerifyError("refused to print: a no-pay custom harvest link carries payment wording or lacks QUOTE_ONLY")
    if order_path:
        blob = order_scope(doc, res, matched, n_tgt)
        res["order_json"] = {"file": Path(order_path).name, "sha256": hashlib.sha256(blob).hexdigest(), "wallet_address_count": 0}
    text = json.dumps(res, indent=1, ensure_ascii=False) if as_json else render(res)
    if wallet_hit(text):
        raise VerifyError("refused to print: output contains a wallet-like string")
    return text if not order_path else write_order(order_path, blob) or text

SELF_CSVS = {
    "poly-audit-50-sample.csv": "wallet,copy_eligible,nominal_buy_usd,nominal_pre_fee_realized_pnl_usd,conservative_fee_"
    "drag_upper_usd,conversion_events,split_events,merge_events\n0x9b3d...7422,true,100,30,10,2,1,0\n"
    "0xef2a...25c5,true,100,10,5,0,0,1\nanon3,false,100,50,1,0,0,0\n",
    "b2b-verified-coverage.csv": "domain,in_ats_pool,ats_platform,open_roles_count,ads_active,ads_domain_bound_creatives\n"
    "acme.co.uk,true,ashby,10,true,40\nbeta.com,true,lever,4,true,4\n",
    "ats-snapshot-25-sample.csv": "company_domain\nacme.co.uk\n", "ads-radar-25-sample.csv": "target_domain\nbeta.com\n"}

def self_test():
    checks = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, body in dict(SELF_CSVS, **{"../checkout/sample-slices.json": json.dumps(
                {"skus": [{"code": "B2B-INTENT-25", "price_usd": 59, "title": "t"}]})}).items():
            (root / "samples" / name).parent.mkdir(parents=True, exist_ok=True)
            (root / "samples" / name).write_text(body)
        pins = {n: hashlib.sha256(b.encode()).hexdigest() for n, b in SELF_CSVS.items()}
        res = json.loads(run(root, domain="https://WWW.jobs.acme.co.uk/x", as_json=True, pins=pins))
        pf, links_ = res["proofs"]["polymarket_fee_cliff"], res["links"]
        checks += [res["rows_total"] == 7, pf["post_fee_survivors"] == 2, pf["median_post_fee_roi_pct"] == 12.5,
                   res["proofs"]["b2b_ats_x_ads"]["top_ad_to_role"][0]["domain"] == "acme.co.uk",
                   res["domain_match"]["match"] == "registrable", links_["mailto_url"].startswith("mailto:%s?subject=" % EMAIL),
                   links_["issue_url"].startswith("%s?template=%s&" % (ISSUE_BASE, TEMPLATE)) and "mailto" not in links_["issue_url"]]
        target, spare = root / "samples" / "ads-radar-25-sample.csv", root / "samples" / "spare.csv"
        for mutate in (lambda: target.write_text("target_domain\nevil.com\n"), lambda: os.symlink(str(spare), str(target)),
                       lambda: os.mkfifo(str(target))):
            os.replace(str(target), str(spare)), mutate()
            try:
                checks.append(not run(root, pins=pins))
            except VerifyError:
                checks.append(True)
            os.unlink(str(target)), os.replace(str(spare), str(target))
        checks.append(bool(WALLET_RE.search("0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913")) and not wallet_hit(json.dumps(res)))
        (root / "t.txt").write_text("https://www.beta.com/jobs\nnope.example\n0x9b3d%s7422\n" % ("0" * 32))
        mf = json.loads(run(root, as_json=True, pins=pins, match_file=root / "t.txt"))
        checks += [mf["match"]["hit_rate_pct"] == 66.7 and mf["match"]["matched"] == {"total": 2, "domains": 1, "wallets": 1},
                   "nope.example" not in mf["links"]["issue_url"] and "nope.example" in mf["links"]["mailto_url"]]
        run(root, pins=pins, match_file=root / "t.txt", order_path=root / "o.json"), os.symlink("o.json", str(root / "l.json"))
        checks.append((order := json.loads((root / "o.json").read_text()))["matched_domains_sample"] == ["beta.com"]
                      and order["wallet_address_count"] == 0)
        demo = order["free_demo_bundle_release_v070"]
        checks += [order["schema"] == ORDER_SCHEMA and len(ORDER_KEYS) == len(set(ORDER_KEYS)) == 18
                   and set(order) <= set(ORDER_KEYS), demo["sha256"] == DEMO_SHA256 and tuple(sorted(demo)) == ORDER_DEMO_KEYS]
        body = mail_body_lines(order["private_email_mailto_url"])
        checks += [mf["fulfillment"]["fulfillment_mode"] == "custom_harvest" and mf["fulfillment"]["no_pay"] is True
                   and order["in_stock_or_custom_no_pay"]["status"] == "custom_live_harvest",
                   [x for x in body if x.startswith(TARGET_PREFIX)] == ["Target: beta.com"]
                   and CUSTOM_PREFIX + "nope.example" in body and NO_PAY_LINE in body
                   and QUOTE_ONLY_MARKER in urllib.parse.unquote(order["private_email_mailto_url"])]
        miss_only = json.loads(run(root, as_json=True, pins=pins, targets="nope.example"))
        mix = json.loads(run(root, as_json=True, pins=pins, targets="acme.co.uk, beta.com,unknownxyz.example"))
        hit = json.loads(run(root, as_json=True, pins=pins, targets="acme.co.uk,beta.com"))
        miss_w = json.loads(run(root, as_json=True, pins=pins, targets="beta.com,0x%s" % ("cd" * 20)))
        checks += [(miss_only["fulfillment"]["fulfillment_mode"], miss_only["fulfillment"]["no_pay"]) == ("custom_harvest", True)
                   and QUOTE_ONLY_MARKER in urllib.parse.unquote(miss_only["links"]["mailto_url"])
                   and not any(PAY_WORDS_RE.search(urllib.parse.unquote(u)) for u in miss_only["links"].values()),
                   (mix["fulfillment"]["no_pay"], mix["fulfillment"]["unmatched_targets"]) == (True, ["unknownxyz.example"])
                   and QUOTE_ONLY_MARKER in urllib.parse.unquote(mix["links"]["mailto_url"]),
                   [x for x in mail_body_lines(mix["links"]["mailto_url"]) if x.startswith(TARGET_PREFIX)]
                   == ["Target: acme.co.uk", "Target: beta.com"],
                   (hit["fulfillment"]["fulfillment_mode"], hit["fulfillment"]["no_pay"]) == ("in_stock", False)
                   and QUOTE_ONLY_MARKER not in urllib.parse.unquote(hit["links"]["mailto_url"]),
                   (miss_w["fulfillment"]["no_pay"], miss_w["fulfillment"]["unmatched_wallets"]) == (True, 1)
                   and "cdcdcd" not in json.dumps(miss_w),
                   not any(PAY_WORDS_RE.search(urllib.parse.unquote(u)) for u in mix["links"].values())
                   and "unknownxyz.example" not in urllib.parse.unquote(mix["links"]["issue_url"])]
        checks += [[g["number"] for g in GISTS] == list(range(1, 30)) and len({g["url"] for g in GISTS}) == 29
                   and GISTS[27]["url"].endswith("/ebbf3b098746075e102499a4ccdc883e"),
                   BUYER_BUNDLE["release"] == "v0.9.2" and BUYER_BUNDLE["bytes"] == 181066
                   and BUYER_BUNDLE["sha256"] == "bb45f0973184c730d3adb0a315cbaed7f8c6972ee05f43b6948195bcfb9e59d2"
                   and [r["release"] for r in live_links()["releases"]] == ["v0.9.2", "v0.9.1", "v0.9.0", "v0.8.0", "v0.7.0"],
                   not wallet_hit(render(mix)) and bool(wallet_hit("https://gist.github.com/tibo-official/" + "5d454b849bafbf9b9c7ac9c79f5f1842"))]
        try:
            checks.append(not run(root, pins=pins, order_path=root / "l.json"))
        except InputError:
            checks.append(json.loads((root / "o.json").read_text()) == order)
    print("self-test: %d/%d checks passed" % (sum(checks), len(checks)))
    return 0 if all(checks) else 2

def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify polyedge-audit sample CSVs and print 3 proof numbers in 10 seconds.")
    ap.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--domain", help="your target domain, e.g. example.com")
    ap.add_argument("--sku", help="SKU code for the quote links")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--match-file", type=Path, help="local .txt/.csv/.jsonl of target domains/URLs and/or 0x wallets")
    ap.add_argument("--targets", help="comma-separated domains/URLs and/or 0x wallets, e.g. stripe.com,unknownxyz.example")
    ap.add_argument("--emit-order-json", type=Path, metavar="PATH", help="write a zero-wallet polyedge-audit-order-request/v1 JSON")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    try:
        return print(run(a.repo_root, a.domain, a.sku, a.json, match_file=a.match_file, order_path=a.emit_order_json,
                         targets=a.targets)) or 0
    except VerifyError as exc:
        print("FAIL-CLOSED: %s%s" % (exc, exc.hint), file=sys.stderr)
        return 2
    except (ValueError, KeyError) as exc:
        print("usage error: %s" % exc, file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
