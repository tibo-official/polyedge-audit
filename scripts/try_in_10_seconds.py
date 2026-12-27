#!/usr/bin/env python3
"""polyedge-audit 10-second quickstart (Python 3.9+, stdlib only, offline): verify samples, print proofs, quote."""
import sys
sys.dont_write_bytecode = True

import argparse, csv, hashlib, io, json, os, re, stat, statistics, tempfile, urllib.parse  # noqa: E401,E402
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
MAX_BYTES = 8 * 1024 * 1024
# Why: output must never carry a wallet, token contract or truncated wallet (0x9b3d...), on any chain.
WALLET_RE = re.compile(r"0x[0-9a-fA-F]{4,}|\b(?:T[1-9A-HJ-NP-Za-km-z]{33}|[1-9A-HJ-NP-Za-km-z]{32,44})\b")
DOMAIN_RE = re.compile(r"^(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
SECOND_LEVEL = {"co", "com", "org", "net", "ac", "gov", "edu", "ne", "or"}

class VerifyError(Exception):
    pass

def safe_read(path):
    try:
        fd = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | getattr(os, "O_CLOEXEC", 0))
    except OSError as exc:  # ELOOP here means the final path component is a symlink
        raise VerifyError("refused %s: %s" % (path.name, exc.strerror or "cannot open"))
    try:
        if not stat.S_ISREG((st := os.fstat(fd)).st_mode) or st.st_size > MAX_BYTES:
            raise VerifyError("refused %s: not a regular file under %d bytes" % (path.name, MAX_BYTES))
        chunks, total = [], 0
        while total <= MAX_BYTES:
            chunk = os.read(fd, 65536)
            if not chunk:
                return b"".join(chunks)
            total += len(chunk)
            chunks.append(chunk)
        raise VerifyError("refused %s: grew past the size cap" % path.name)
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

def proofs(rows):
    poly, b2b = rows["poly-audit-50-sample.csv"], rows["b2b-verified-coverage.csv"]
    elig = [r for r in poly if r.get("copy_eligible") == "true" and num(r.get("nominal_buy_usd")) > 0]
    roi = sorted(x for x in (round((num(r["nominal_pre_fee_realized_pnl_usd"]) - num(r["conservative_fee_drag_upper_usd"]))
                                   / num(r["nominal_buy_usd"]) * 100, 2) for r in elig) if x > 0)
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

def normalize_domain(raw):
    d = re.sub(r"^[a-z][a-z0-9+.-]*://", "", (raw or "").strip().lower())
    d = re.split(r"[/?#]", d)[0].rsplit("@", 1)[-1].split(":")[0].rstrip(".")
    d = d[4:] if d.startswith("www.") else d
    if not DOMAIN_RE.match(d):
        raise ValueError("not a domain: %r" % (raw or "")[:80])
    return d

def registrable(d):
    lab = d.split(".")
    return ".".join(lab[-3:] if len(lab) >= 3 and len(lab[-1]) == 2 and lab[-2] in SECOND_LEVEL else lab[-2:])

def match_domain(domain, rows):
    b2b, reg = {r["domain"]: r for r in rows["b2b-verified-coverage.csv"]}, registrable(domain)
    hit = b2b.get(domain) or b2b.get(reg) or next((r for k, r in sorted(b2b.items()) if registrable(k) == reg), None)
    if hit is None:
        return {"domain": domain, "match": "none", "note": "not in the free preview; quote a custom live harvest"}
    keys = ("in_ats_pool", "ats_platform", "open_roles_count", "ads_active", "ads_domain_bound_creatives")
    return dict({"domain": domain, "match": "exact" if hit["domain"] == domain else "registrable",
                 "matched_domain": hit["domain"]}, **{k: hit.get(k, "") for k in keys})

def links(doc, sku, domain, total_rows):
    rec = next(s for s in doc["skus"] if s.get("code") == sku)
    url = ((doc.get("slices") or {}).get(rec.get("default_slice") or "") or {}).get("issue_url") or ""
    option = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query)).get("sku") or ""
    option, target, q = option if option.startswith(sku + " (") else sku, domain or "(add your targets here)", urllib.parse.quote
    proof = "Quickstart proof: 4 pinned sample CSVs verified (%d rows). SKU: %s. Target: %s." % (total_rows, sku, target)
    issue = "%s?template=%s&title=%s&sku=%s&targets=%s" % (
        ISSUE_BASE, TEMPLATE, q("[Sample & Quote]: %s quickstart · %s" % (sku, target), safe=""), q(option, safe=""),
        q(proof + "\nReply channel: public GitHub Issue thread, visible to anyone. Never paste private keys.", safe=""))
    mail = "mailto:%s?subject=%s&body=%s" % (EMAIL, q("Private quote lock | %s | %s" % (sku, target), safe=""),
                                            q(proof + "\nReply channel: private email. Please send the locked quote "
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
    out.append("SKUs (USDC/USDT, quote first, pay nothing until the desk confirms):")
    out += ["  %s %-18s $%-4s %s" % ("*" if s["code"] == r["sku"] else " ", s["code"], s["price_usd"], s["title"])
            for s in r["skus"]]
    return "\n".join(out + ["Public Issue Form (zero wallet): " + r["links"]["issue_url"],
                            "Private quote lock: " + r["links"]["mailto_url"]])

def run(root, domain=None, sku=None, as_json=False, pins=PINS):
    doc, rows, files = verify(root, pins)
    codes, slices = [s.get("code") for s in doc["skus"]], doc.get("slices") or {}
    sku = sku or (domain and "B2B-INTENT-25" in codes and "B2B-INTENT-25") or (slices.get(doc.get("default_slice") or "") or {}).get("sku") or codes[0]
    if sku not in codes:
        raise ValueError("unknown --sku %r; choose from %s" % (sku, ", ".join(codes)))
    res = {"status": "VERIFIED", "rows_total": sum(f["rows"] for f in files), "files": files, "proofs": proofs(rows),
           "sku": sku, "skus": [{k: s.get(k) for k in ("code", "price_usd", "title")} for s in doc["skus"]]}
    if domain:
        res["domain_match"] = match_domain(normalize_domain(domain), rows)
    res["links"] = links(doc, sku, res.get("domain_match", {}).get("domain"), res["rows_total"])
    text = json.dumps(res, indent=1, ensure_ascii=False) if as_json else render(res)
    if WALLET_RE.search(text):
        raise VerifyError("refused to print: output contains a wallet-like string")
    return text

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
    print("self-test: %d/%d checks passed" % (sum(checks), len(checks)))
    return 0 if all(checks) else 2

def main(argv=None):
    ap = argparse.ArgumentParser(description="Verify polyedge-audit sample CSVs and print 3 proof numbers in 10 seconds.")
    ap.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--domain", help="your target domain, e.g. example.com")
    ap.add_argument("--sku", help="SKU code for the quote links")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    try:
        return print(run(a.repo_root, a.domain, a.sku, a.json)) or 0
    except VerifyError as exc:
        print("FAIL-CLOSED: %s (run inside a polyedge-audit clone or pass --repo-root)" % exc, file=sys.stderr)
        return 2
    except (ValueError, KeyError) as exc:
        print("usage error: %s" % exc, file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
