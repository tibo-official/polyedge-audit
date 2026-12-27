#!/usr/bin/env python3
"""polyedge-audit 10-second quickstart (Python 3.9+, stdlib only, offline): verify samples, print proofs, quote."""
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
ORDER_SCHEMA, ORDER_CAP, ORDER_COUNT_MAX, TOOL_VERSION = "polyedge-audit-order-request/v1", 25, 5000, "1.1.0"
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
BUYER_URL = RELEASE_BASE + "tag/v0.8.0"
BUYER_BUNDLE = {"release": "v0.8.0", "archive": "polyedge_buyer_quickstart_bundle_v0.8.0.tar.gz", "bytes": 34895,
                "sha256": "28c08bcdd63b76cd96ea27fe637d48e1a902c9944b21e5b4206fa15559ed7bd4", "release_url": BUYER_URL,
                "download_url": RELEASE_BASE + "download/v0.8.0/polyedge_buyer_quickstart_bundle_v0.8.0.tar.gz"}
GISTS = tuple({"number": n, "short_id": g[:8], "filename": f, "title": t, "url": "https://gist.github.com/tibo-official/" + g}
              for n, g, f, t in ((23, "2295d2c809a1ddade62d7d5a4bc91ce4", "match_b2b_928_expanded_targets.py",
                                  "928-company expanded B2B matcher"),
                                 (24, "1a418537fbc442bf8724a6750f2f51aa", "audit_polymarket_copy_portfolio.py",
                                  "Polymarket basket NegRisk auditor")))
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

def read_targets(path):
    path, found, skipped = Path(path), {}, 0
    if (kind := path.suffix.lower().lstrip(".")) not in ("txt", "csv", "jsonl"):
        raise ValueError("--match-file must be a .txt, .csv or .jsonl file")
    for cell in (blob := safe_read(path, MATCH_BYTES, InputError)).decode("utf-8-sig", "replace").replace("\\/", "/").splitlines():
        found.update({w.lower(): "wallet" for w in EVM_RE.findall(cell) if w.lower() not in found})
        for d in (normalize_domain(t, strict=False) for t in SPLIT_RE.split(EVM_RE.sub(" ", cell)) if "." in t):
            skipped += bool(WALLET_RE.search(d))  # Why: never echo a wallet-like token, even disguised as a hostname
            found.setdefault(d, "domain") if d and not WALLET_RE.search(d) and TLD_RE.search(d) else None
    if not (keys := list(found)):
        raise ValueError("no domains or 0x wallet addresses found in --match-file")
    return {"format": kind, "bytes": len(blob), "stats": {"unique_found": len(keys), "truncated": len(keys) > MATCH_CAP,
            "skipped_wallet_like": skipped}, **{k + "s": [x for x in keys[:MATCH_CAP] if found[x] == k] for k in ("domain", "wallet")}}

def match_targets(doc, rows, t):
    idx, n_dom, n_wal = domain_index(rows), len(t["domains"]), len(t["wallets"])
    ats_n, ads_n = (collections.Counter(registrable(r.get(k) or "") for r in rows[f]) for k, f in
                    (("company_domain", "ats-snapshot-25-sample.csv"), ("target_domain", "ads-radar-25-sample.csv")))
    idx[1].update({k: dict(dict.fromkeys(HIT_KEYS, "-"), domain=k) for k in ats_n + ads_n if k not in idx[1]})  # sample-only
    poly = {(r["wallet"][2:6] + r["wallet"][-4:]).lower(): r for r in rows["poly-audit-50-sample.csv"]
            if POLY_ID_RE.fullmatch(r.get("wallet") or "")}  # Why: public rows keep only first4...last4 hex
    hits = [h for h in (dict(match_domain(d, rows, idx), sample_ats_rows=ats_n[registrable(d)], sample_ads_rows=ads_n[
        registrable(d)]) for d in t["domains"]) if h["match"] != "none"]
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
            "mailto_scope": list(dict.fromkeys([h["domain"] for h in hits] + t["domains"]))[:25], "_matched": [h["domain"] for h in hits]}

def links(doc, sku, domain, total_rows, pub="", priv=""):
    rec = next(s for s in doc["skus"] if s.get("code") == sku)
    url = ((doc.get("slices") or {}).get(rec.get("default_slice") or "") or {}).get("issue_url") or ""
    option = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query)).get("sku") or ""
    option, target, q = option if option.startswith(sku + " (") else sku, domain or "(add your targets here)", urllib.parse.quote
    proof = "Quickstart proof: 4 pinned sample CSVs verified (%d rows). SKU: %s. Target: %s." % (total_rows, sku, target)
    issue = "%s?template=%s&title=%s&sku=%s&targets=%s" % (
        ISSUE_BASE, TEMPLATE, q("[Sample & Quote]: %s quickstart · %s" % (sku, target), safe=""), q(option, safe=""),
        q(proof + pub + "\nReply channel: public GitHub Issue thread, visible to anyone. Never paste private keys.", safe=""))
    mail = "mailto:%s?subject=%s&body=%s" % (EMAIL, q("Private quote lock | %s | %s" % (sku, target), safe=""),
                                            q(proof + priv + "\nReply channel: private email. Please send the locked quote "
                                              "by private email reply.", safe=""))
    return {"issue_url": issue, "mailto_url": mail}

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
        out.append("Match file ({format}, {bytes} bytes): {summary}".format(**mf))
        out += ["  {domain} -> {matched_domain} ({match}) | ATS {in_ats_pool} {ats_platform} {open_roles_count} roles | Ads "
                "{ads_active} {ads_domain_bound_creatives} creatives | sample rows {sample_ats_rows}/{sample_ads_rows}".format(**d)
                for d in mf["top_domain_hits"]]
        out += ["  wallet {trader} ({match}) copy={copy_eligible} post-fee ROI {post_fee_roi_pct}%".format(**w) for w in mf["top_wallet_hits"]]
        out += ["Recommended lowest-cost SKU: {sku} ${price_usd} ({reason})".format(**rec) + " + ".join([""] + rec["also"])
                ] if (rec := mf["recommended"]) else []
    out.append("SKUs (USDC/USDT, quote first, pay nothing until the desk confirms):")
    out += ["  %s %-18s $%-4s %s" % ("*" if s["code"] == r["sku"] else " ", s["code"], s["price_usd"], s["title"])
            for s in r["skus"]]
    out += ["Order scope JSON (zero wallet, sha256 %s...): %s" % (o["sha256"][:12], o["file"])] if (o := r.get("order_json")) else []
    return "\n".join(out + ["Public Issue Form (zero wallet): " + r["links"]["issue_url"],
                            "Private quote lock: " + r["links"]["mailto_url"]] + [
        "Public Gist #{number} ({short_id}) {filename}, {title}: {url}".format(**g) for g in GISTS] + [
        "Buyer quickstart bundle (GitHub Release v0.8.0 %s, sha256 %s..., no wallet, no pay): %s" % (
            BUYER_BUNDLE["archive"], BUYER_BUNDLE["sha256"][:12], BUYER_URL),
        "Free demo bundle (GitHub Release v0.7.0 .tar.gz, no wallet, no pay): " + DEMO_URL])

def live_links():
    return {"releases": [dict(DEMO_BUNDLE), dict(BUYER_BUNDLE)], "public_gists": [dict(g) for g in GISTS]}

def order_scope(doc, res, matched, n_tgt):
    rec, cap = next(s for s in doc["skus"] if s.get("code") == res["sku"]), lambda n: min(n, ORDER_COUNT_MAX)
    sample = [] if res["sku"] == "POLY-AUDIT-50" else matched[:ORDER_CAP]  # Why: desk rejects domains on a wallet SKU
    # Why: v0.8.0 + Gists #23/#24 nest inside the allowlisted v070 key; a new top-level key would be ORDER_JSON_KEYS.
    order = {"schema": ORDER_SCHEMA, "tool_version": TOOL_VERSION, "recommended_sku": res["sku"],
             "price_usd": rec.get("price_usd"), "target_count": cap(n_tgt), "matched_domain_count": cap(len(matched)),
             "matched_domains_sample": sample, "wallet_address_count": 0,
             "in_stock_or_custom_no_pay": {"status": "in_stock" if matched or not n_tgt else "custom_live_harvest",
                                           "unmatched_targets_custom_live_harvest": cap(max(n_tgt - len(matched), 0)),
                                           "payment_due_now": False, "wallet_connection_required": False},
             "free_demo_bundle_release_v070": dict(DEMO_BUNDLE, buyer_quickstart_bundle_release_v080=dict(BUYER_BUNDLE),
                                                   public_gists=[dict(g) for g in GISTS]),
             "public_github_issue_url": res["links"]["issue_url"], "private_email_mailto_url": res["links"]["mailto_url"]}
    slice_id = rec.get("default_slice")
    if isinstance(slice_id, str) and SLICE_RE.fullmatch(slice_id) and slice_id.startswith(res["sku"].lower() + ":"):
        order["recommended_slice"] = slice_id
    if isinstance(doc.get("snapshot_utc"), str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", doc["snapshot_utc"]):
        order["snapshot_utc"] = doc["snapshot_utc"]
    if set(order) - set(ORDER_KEYS):
        raise VerifyError("refused order JSON: keys outside the 18-key order-request/v1 allowlist")
    text = json.dumps(order, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    if WALLET_RE.search(text) or WALLET_RE.search(urllib.parse.unquote(text)):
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

def run(root, domain=None, sku=None, as_json=False, pins=PINS, match_file=None, order_path=None):
    doc, rows, files = verify(root, pins)
    codes, slices = [s.get("code") for s in doc["skus"]], doc.get("slices") or {}
    mf = match_targets(doc, rows, read_targets(match_file)) if match_file else None
    sku = sku or ((mf or {}).get("recommended") or {}).get("sku") or (domain and "B2B-INTENT-25" in codes and "B2B-INTENT-25") or (slices.get(doc.get("default_slice") or "") or {}).get("sku") or codes[0]
    if sku not in codes:
        raise ValueError("unknown --sku %r; choose from %s" % (sku, ", ".join(codes)))
    res = {"status": "VERIFIED", "rows_total": sum(f["rows"] for f in files), "files": files, "proofs": proofs(rows),
           "sku": sku, "skus": [{k: s.get(k) for k in ("code", "price_usd", "title")} for s in doc["skus"]],
           "live_links": live_links()}
    if domain:
        res["domain_match"] = match_domain(normalize_domain(domain), rows)
    dm, n_tgt = res.get("domain_match"), (mf["targets"]["domains"] if mf else 0) + bool(domain)
    matched = sorted(set((mf or {}).pop("_matched", [])) | ({dm["domain"]} if dm and dm["match"] != "none" else set()))
    res["links"] = links(doc, sku, res.get("domain_match", {}).get("domain"), res["rows_total"])
    if mf:  # Why: public Issue gets counts only; wallets never leave this machine, domains go only via private mail.
        t, s = mf["targets"], "\nMatch file: %s." % mf["summary"]
        res["match"], res["links"] = mf, links(doc, sku, "%d-target match file" % t["total"], res["rows_total"], s + " Target list "
                                               "withheld from this public Issue; wallet addresses are never included.", s + "\nDomain "
                                               "scope (first 25): %s\nWallets: %d addresses withheld; I will share them privately." % (
                                                   ", ".join(mf["mailto_scope"]) or "(none)", t["wallets"]))
    if order_path:
        blob = order_scope(doc, res, matched, n_tgt)
        res["order_json"] = {"file": Path(order_path).name, "sha256": hashlib.sha256(blob).hexdigest(), "wallet_address_count": 0}
    text = json.dumps(res, indent=1, ensure_ascii=False) if as_json else render(res)
    if WALLET_RE.search(text):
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
        checks.append(bool(WALLET_RE.search("0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913")) and not WALLET_RE.search(json.dumps(res)))
        (root / "t.txt").write_text("https://www.beta.com/jobs\nnope.example\n0x9b3d%s7422\n" % ("0" * 32))
        mf = json.loads(run(root, as_json=True, pins=pins, match_file=root / "t.txt"))
        checks += [mf["match"]["hit_rate_pct"] == 66.7 and mf["match"]["matched"] == {"total": 2, "domains": 1, "wallets": 1},
                   "nope.example" not in mf["links"]["issue_url"] and "nope.example" in mf["links"]["mailto_url"]]
        run(root, pins=pins, match_file=root / "t.txt", order_path=root / "o.json"), os.symlink("o.json", str(root / "l.json"))
        checks.append((order := json.loads((root / "o.json").read_text()))["matched_domains_sample"] == ["beta.com"]
                      and order["wallet_address_count"] == 0)
        demo = order["free_demo_bundle_release_v070"]
        checks += [order["schema"] == ORDER_SCHEMA and len(ORDER_KEYS) == len(set(ORDER_KEYS)) == 18
                   and set(order) <= set(ORDER_KEYS), demo["sha256"] == DEMO_SHA256
                   and demo["buyer_quickstart_bundle_release_v080"]["release_url"] == BUYER_URL
                   and [g["short_id"] for g in demo["public_gists"]] == ["2295d2c8", "1a418537"]]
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
    ap.add_argument("--emit-order-json", type=Path, metavar="PATH", help="write a zero-wallet polyedge-audit-order-request/v1 JSON")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    try:
        return print(run(a.repo_root, a.domain, a.sku, a.json, match_file=a.match_file, order_path=a.emit_order_json)) or 0
    except VerifyError as exc:
        print("FAIL-CLOSED: %s%s" % (exc, exc.hint), file=sys.stderr)
        return 2
    except (ValueError, KeyError) as exc:
        print("usage error: %s" % exc, file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
