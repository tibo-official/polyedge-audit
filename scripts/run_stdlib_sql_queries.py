#!/usr/bin/env python3
"""Zero-dependency stdlib sqlite3 CLI for empirical buyer evaluation of polyedge-audit samples."""
from __future__ import annotations

import argparse, csv, errno, hashlib, io, json, os, re, sqlite3, stat, sys, urllib.parse
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

SCHEMA_VERSION = "polyedge-buyer-sql-eval/v1"
EXPECTED_SLICES, EXPECTED_PREVIEW_ROWS, MAX_FILE_BYTES = 33, 346, 8 * 1024 * 1024
CONTACT_EMAIL = "tibo95271@gmail.com"
ISSUE_BASE = "https://github.com/tibo-official/polyedge-audit/issues/new"

PINNED_SAMPLE_SHA256: Dict[str, str] = {
    "ads-radar-25-sample.csv": "4f9049ba5d4ee8a79cabe691d6184018a0a97775ca0f380b82f8da9c8355f7fa",
    "ats-snapshot-25-sample.csv": "164a8da598fedea252f044f4f9fbd4625146aa13e912c93e4b5d590a74846a64",
    "b2b-verified-coverage.csv": "df27e7d2339c9da4a27cff949777d74486fc8983620bfe6bfdc5db6272f79ef7",
    "poly-audit-50-sample.csv": "92b55d43d1032e8d1b958e3911a610d5a07d58d1295201c8fb162f3385088b7d",
}

MAILTO_ALLOWED_KEYS = ("subject", "body")
ISSUE_FORBIDDEN_PHRASES = (
    "reply by email only", "private email reply only", "private custom cohort quote",
    "email only", "reply channel private email", "no github account or handle needed",
)
_E_MAIL_RE = re.compile(r"(?<![a-z0-9])e[\s_-]+mail(?![a-z0-9])", re.IGNORECASE)
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_RAW_WALLET_RE = re.compile(r"0[xX][0-9a-fA-F]{40}")
# Split so public source never carries literal cold-wallet fragments (V27-02).
_COLD_WALLET_FRAGMENTS = (("0x2e" "aa", True), ("TUnU" "xg", False), ("Bujn" "GMzq", False))

def _gist(rank: int, gid: str, fname: str, checks: int, sha: str, role: str) -> Dict[str, Any]:
    return {"rank": rank, "gist_id": gid, "filename": fname, "checks": checks, "sha256": sha, "role": role,
            "url": f"https://gist.github.com/tibo-official/{gid}",
            "raw_url": f"https://gist.githubusercontent.com/tibo-official/{gid}/raw/{fname}"}


LIVE_PUBLIC_GISTS: List[Dict[str, Any]] = [
    _gist(18, "71e140c87cfc23acb8daf3b025cb67a9", "try_tibo_buyer_fit.py", 34,
          "c8e2d428d78ad1d8cec0940f059ed24d37d3913af32a64d58478598f4dbe168a",
          "Zero-clone 15s cross-vertical buyer fit & lowest-cost SKU router (--fetch-live --use-case auto)"),
    _gist(19, "ab8214601086f3c452dfcc50aa15368e", "match_b2b_872_targets.py", 46,
          "1ad6e062bb256a0b7694e575b40056e8568b2e20b29b56eab9974d8f3d8915c7",
          "B2B 872-domain batch ABM overlap & T1-T5 ROI scorer (up to 10,000 domains; V27-01 no_pay >50% gap)"),
    _gist(20, "13f9fbc071c698f33c4d5b93cc28fce5", "screen_polymarket_followed_wallets.py", 44,
          "60d1b38085059f100237811995298b2b236712a4dd88ec8223e66e9a19587afc",
          "Polymarket followed-wallet 500ms/2s latency, fee-cliff & NegRisk batch screener (up to 10,000 wallets)"),
]

_V070_ARCHIVE = "polyedge_demo_preview_bundle_v0.7.0.tar.gz"
_V070_SHA256 = "2b5706e3d0c271fb02c0a01366b6f1b358384f63fbb7a78f12f2349784229c17"
_V070_DL_URL = f"https://github.com/tibo-official/polyedge-audit/releases/download/v0.7.0/{_V070_ARCHIVE}"
RELEASE_V070_DEMO: Dict[str, Any] = {
    "tag": "v0.7.0", "archive": _V070_ARCHIVE, "bytes": 4660, "rows": 15, "columns": 32,
    "sha256": _V070_SHA256, "rows_sha256": "8c25111e7bcfb72affb108893e56e5bc4ec91fca9188ccc1acbe9d594517f21d",
    "release_url": "https://github.com/tibo-official/polyedge-audit/releases/tag/v0.7.0", "download_url": _V070_DL_URL,
    "sql_inspect_one_liner": (
        f'(set -euo pipefail; d="$(mktemp -d)"; trap \'rm -rf "$d"\' EXIT; curl -fsSL -o "$d/{_V070_ARCHIVE}" "{_V070_DL_URL}"; '
        f'printf \'%s  %s\\n\' "{_V070_SHA256}" "$d/{_V070_ARCHIVE}" | shasum -a 256 -c -; '
        f'tar -xzf "$d/{_V070_ARCHIVE}" -C "$d"; (cd "$d" && shasum -a 256 -c SHA256SUMS.txt); '
        'PYTHONDONTWRITEBYTECODE=1 python3 -B -c \'import csv,sqlite3,sys; c=sqlite3.connect(":memory:"); '
        'r=list(csv.DictReader(open(sys.argv[1],encoding="utf-8"))); c.execute("CREATE TABLE d(u TEXT,pre REAL,fee REAL,e TEXT)"); '
        'c.executemany("INSERT INTO d VALUES(?,?,?,?)",[(x["user_name"],float(x["nominal_pre_fee_realized_pnl_usd"]),float(x["conservative_fee_drag_upper_usd"]),x["copy_eligible"]) for x in r]); '
        'print(c.execute("SELECT COUNT(*),SUM(CASE WHEN pre-fee>0 THEN 1 ELSE 0 END),SUM(CASE WHEN pre>0 AND pre-fee<=0 THEN 1 ELSE 0 END),SUM(CASE WHEN e=\\"true\\" THEN 1 ELSE 0 END) FROM d").fetchone())\' "$d/data.csv")'
    ),
}

ORDERING_COMMANDS: List[Dict[str, str]] = [
    {"channel": "offline_scope_export", "purpose": "10s offline proof + zero-wallet buyer scope JSON export (V27-02)",
     "command": "PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/try_in_10_seconds.py --domain stripe.com --emit-order-json order-scope.json"},
    {"channel": "offline_match", "purpose": "Match B2B domains offline + export zero-wallet order-request JSON (V27-02)",
     "command": "PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/match_my_targets.py match-domains --domains stripe.com,vercel.com --rail base-usdc --emit-order-json order.json"},
    {"channel": "offline_match", "purpose": "Filter Polymarket cohorts offline + export zero-wallet order-request JSON (V27-02)",
     "command": "PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/match_my_targets.py match-polymarket --sector sports --max-latency-ms 2000 --rail base-usdc --emit-order-json poly-order.json"},
    {"channel": "offline_verify", "purpose": "Verify all 4 pinned local sample CSVs and 33 slices offline",
     "command": "PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/quote_and_verify.py verify-local --json"},
    {"channel": "private_email", "purpose": "Compose V10-03/V19-03 private-email-only quote (single recipient, subject/body only)",
     "command": "PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/quote_and_verify.py quote --slice poly-audit-50:cohort:latency_2s_resilient --rail base-usdc --channel email"},
    {"channel": "public_issue", "purpose": "Compose V10-03 public GitHub Issue quote (public thread reply; zero private targets)",
     "command": "PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/quote_and_verify.py quote --slice b2b-intent-matrix:catalog:all_quadrants --rail base-usdc --channel issue"},
]

QUERY_SPECS: Dict[int, Dict[str, str]] = {
    1: {"title": "Polymarket 500ms/2000ms copy survival by sector", "sql": (
        "SELECT p.sector, s.matched_total AS sector_matched_wallets, COUNT(*) AS preview_wallets,"
        " SUM(CASE WHEN p.copy_pnl_500ms_usd > 0 THEN 1 ELSE 0 END) AS survive_500ms,"
        " SUM(CASE WHEN p.copy_pnl_2000ms_usd > 0 THEN 1 ELSE 0 END) AS survive_2000ms,"
        " ROUND(100.0 * SUM(CASE WHEN p.copy_pnl_2000ms_usd > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS survival_2000ms_pct,"
        " SUM(p.fee_illusion_flag) AS fee_illusion_cnt, SUM(p.maker_rebate_dependent_flag) AS rebate_dep_cnt,"
        " ROUND(AVG(p.copy_pnl_2000ms_usd), 2) AS avg_2000ms_pnl_usd"
        " FROM poly_sector_preview p JOIN catalog_slices s ON s.slice_id = ('poly-audit-50:sector:' || p.sector)"
        " GROUP BY p.sector, s.matched_total ORDER BY survive_2000ms DESC, sector_matched_wallets DESC, p.sector ASC")},
    # Q2 ROI proxies = realized PnL / buy notional capped at 100%; not a Kelly fraction (no edge/odds model).
    2: {"title": "Top-200 capped ROI-proxy pre-fee overbetting traps", "sql": (
        "SELECT user_name, leaderboard_rank, copy_eligible,"
        " ROUND(nominal_pre_fee_realized_pnl_usd, 2) AS pre_fee_pnl_usd,"
        " ROUND(conservative_fee_drag_upper_usd, 2) AS fee_drag_upper_usd,"
        " ROUND(nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd, 2) AS net_post_fee_pnl_usd,"
        " CASE WHEN resolved_conserved_conditions > 0 THEN ROUND(100.0 * winning_conserved_conditions / resolved_conserved_conditions, 2) ELSE 0.0 END AS win_rate_pct,"
        " CASE WHEN nominal_buy_usd > 0 AND nominal_pre_fee_realized_pnl_usd > 0 THEN ROUND(MIN(100.0, 100.0 * nominal_pre_fee_realized_pnl_usd / nominal_buy_usd), 2) ELSE 0.0 END AS capped_pre_fee_roi_pct,"
        " CASE WHEN nominal_buy_usd > 0 AND (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) > 0"
        " THEN ROUND(0.25 * MIN(100.0, 100.0 * (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) / nominal_buy_usd), 2) ELSE 0.0 END AS quarter_scaled_post_fee_roi_pct,"
        " CASE WHEN nominal_pre_fee_realized_pnl_usd > 0 AND (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) <= 0 THEN 'FEE_FLIP_OVERBET_TRAP'"
        " WHEN copy_eligible = 0 THEN 'DISQUALIFIED_COPY_TRAP'"
        " WHEN (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) <= 0 THEN 'NEGATIVE_POST_FEE_TRAP'"
        " ELSE 'POST_FEE_ROI_SURVIVOR' END AS sizing_trap_verdict"
        " FROM poly_audit_sample WHERE leaderboard_rank <= 200"
        " ORDER BY CASE WHEN nominal_pre_fee_realized_pnl_usd > 0 AND (nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd) <= 0 THEN 0 ELSE 1 END,"
        " net_post_fee_pnl_usd ASC, leaderboard_rank ASC")},
    3: {"title": "NegRisk conversion bleed vs gross spread", "sql": (
        "SELECT CASE WHEN (split_events + merge_events + conversion_events) > 0 THEN 'negrisk_split_merge_active'"
        " WHEN two_sided_conditions > 0 THEN 'two_sided_mm_no_split_merge' ELSE 'directional_clean_flow' END AS flow_regime,"
        " COUNT(*) AS wallets, SUM(split_events + merge_events + conversion_events) AS negrisk_ops,"
        " ROUND(AVG(arb_noise_ratio), 4) AS avg_arb_noise_ratio, ROUND(AVG(two_sided_condition_ratio), 4) AS avg_two_sided_ratio,"
        " ROUND(SUM(nominal_pre_fee_realized_pnl_usd), 2) AS gross_spread_pnl_usd,"
        " ROUND(SUM(conservative_fee_drag_upper_usd), 2) AS fee_bleed_usd,"
        " ROUND(SUM(nominal_pre_fee_realized_pnl_usd - conservative_fee_drag_upper_usd), 2) AS net_after_bleed_usd,"
        " CASE WHEN ABS(SUM(nominal_pre_fee_realized_pnl_usd)) > 0"
        " THEN ROUND(100.0 * SUM(conservative_fee_drag_upper_usd) / ABS(SUM(nominal_pre_fee_realized_pnl_usd)), 2) ELSE NULL END AS fee_bleed_pct_of_gross"
        " FROM poly_audit_sample GROUP BY flow_regime ORDER BY negrisk_ops DESC, fee_bleed_usd DESC")},
    4: {"title": "B2B zero-ad stealth hiring leaders", "sql": (
        "SELECT domain, ats_platform, ats_binding_method, open_roles_count, remote_roles_count,"
        " CASE WHEN open_roles_count > 0 THEN ROUND(100.0 * remote_roles_count / open_roles_count, 1) ELSE 0.0 END AS remote_pct,"
        " ads_domain_bound_creatives FROM b2b_verified_coverage"
        " WHERE in_ats_pool = 1 AND in_ads_pool = 1 AND ads_active = 0"
        " ORDER BY open_roles_count DESC, remote_roles_count DESC, domain ASC LIMIT 15")},
    5: {"title": "ATS platform engineering velocity Ashby vs Greenhouse vs Lever vs Workday", "sql": (
        "WITH cov AS (SELECT ats_platform, COUNT(*) AS verified_companies, SUM(open_roles_count) AS total_open_roles,"
        " ROUND(AVG(open_roles_count), 2) AS avg_open_roles,"
        " ROUND(100.0 * SUM(remote_roles_count) / NULLIF(SUM(open_roles_count), 0), 2) AS remote_role_pct"
        " FROM b2b_verified_coverage WHERE in_ats_pool = 1 AND ats_platform != '' GROUP BY ats_platform),"
        " eng AS (SELECT ats_platform, SUM(engineering_roles_sampled) AS eng_roles_sampled, SUM(gtm_roles_sampled) AS gtm_roles_sampled,"
        " ROUND(100.0 * SUM(engineering_roles_sampled) / NULLIF(SUM(sampled_rows_count), 0), 2) AS eng_share_pct,"
        " ROUND(1.0 * SUM(engineering_roles_sampled) / NULLIF(SUM(gtm_roles_sampled), 0), 2) AS eng_to_gtm_ratio"
        " FROM ats_platform_preview GROUP BY ats_platform)"
        " SELECT c.ats_platform, c.verified_companies, c.total_open_roles, c.avg_open_roles, c.remote_role_pct,"
        " e.eng_roles_sampled, e.gtm_roles_sampled, e.eng_share_pct, e.eng_to_gtm_ratio"
        " FROM cov c LEFT JOIN eng e ON e.ats_platform = c.ats_platform ORDER BY c.verified_companies DESC, c.ats_platform ASC")},
    6: {"title": "High-intensity Google Ads SaaS scalers", "sql": (
        # Why: SQLite <3.44 lacks GROUP_CONCAT(... ORDER BY); an ordered DISTINCT subquery pins format order across engines.
        "WITH sample_fmt AS (SELECT target_domain, GROUP_CONCAT(creative_format, ',') AS sample_formats"
        " FROM (SELECT DISTINCT target_domain, creative_format FROM ads_radar_sample ORDER BY target_domain ASC, creative_format ASC)"
        " GROUP BY target_domain),"
        " sample_ads AS (SELECT r.target_domain, COUNT(*) AS sample_creatives, f.sample_formats FROM ads_radar_sample r"
        " JOIN sample_fmt f ON f.target_domain = r.target_domain GROUP BY r.target_domain, f.sample_formats)"
        " SELECT b.domain, b.gtm_quadrant, b.ats_platform, b.open_roles_count, b.ads_domain_bound_creatives,"
        " COALESCE(a.sample_creatives, 0) AS sample_csv_creatives, COALESCE(a.sample_formats, '') AS sample_formats"
        " FROM b2b_verified_coverage b LEFT JOIN sample_ads a ON a.target_domain = b.domain"
        " WHERE b.ads_active = 1 AND b.ads_domain_bound_creatives >= 40"
        " ORDER BY b.ads_domain_bound_creatives DESC, b.open_roles_count DESC, b.domain ASC LIMIT 20")},
    7: {"title": "Dual-blitzscaler hiring x ad density matrix", "sql": (
        "SELECT gtm_quadrant, COUNT(*) AS companies,"
        " ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM b2b_verified_coverage), 2) AS share_pct,"
        " SUM(open_roles_count) AS total_open_roles, SUM(remote_roles_count) AS total_remote_roles,"
        " SUM(ads_domain_bound_creatives) AS total_ad_creatives, ROUND(AVG(open_roles_count), 2) AS avg_open_roles,"
        " ROUND(AVG(ads_domain_bound_creatives), 2) AS avg_ad_creatives,"
        " SUM(open_roles_count + ads_domain_bound_creatives) AS combined_signal_mass"
        " FROM b2b_verified_coverage GROUP BY gtm_quadrant ORDER BY combined_signal_mass DESC, companies DESC")},
    8: {"title": "Full 33-slice price-per-verified-row ROI ranking", "sql": (
        "SELECT slice_id, sku, price_usd, COALESCE(catalog_universe_rows, matched_total) AS verified_rows, preview_slice_rows,"
        " CASE WHEN COALESCE(catalog_universe_rows, matched_total) > 0"
        " THEN ROUND(CAST(price_usd AS REAL) / COALESCE(catalog_universe_rows, matched_total), 4) ELSE NULL END AS usd_per_verified_row,"
        " CASE WHEN COALESCE(catalog_universe_rows, matched_total) > 0 THEN 'instant_catalog_slice' ELSE 'custom_live_harvest' END AS delivery_mode"
        " FROM catalog_slices ORDER BY CASE WHEN COALESCE(catalog_universe_rows, matched_total) > 0 THEN 0 ELSE 1 END,"
        " usd_per_verified_row ASC, verified_rows DESC, slice_id ASC")},
}

DDL_SCRIPT = (
    "CREATE TABLE poly_audit_sample (wallet TEXT, user_name TEXT, leaderboard_rank INTEGER, reported_pnl_usd REAL,"
    " reported_volume_usd REAL, total_events INTEGER, trade_events INTEGER, split_events INTEGER, merge_events INTEGER,"
    " conversion_events INTEGER, redeem_events INTEGER, reward_events INTEGER, arb_noise_ratio REAL,"
    " unique_traded_conditions INTEGER, two_sided_conditions INTEGER, two_sided_condition_ratio REAL,"
    " conserved_conditions INTEGER, resolved_conserved_conditions INTEGER, winning_conserved_conditions INTEGER,"
    " median_hold_seconds REAL, nominal_buy_usd REAL, nominal_realized_out_usd REAL, nominal_pre_fee_realized_pnl_usd REAL,"
    " nominal_pre_fee_roi_pct REAL, fee_rate_known_coverage REAL, conservative_fee_drag_upper_usd REAL,"
    " copy_eligible INTEGER, disqualification_reasons TEXT);"
    "CREATE TABLE b2b_verified_coverage (domain TEXT, in_ats_pool INTEGER, ats_platform TEXT, ats_binding_method TEXT,"
    " open_roles_count INTEGER, remote_roles_count INTEGER, in_ads_pool INTEGER, ads_active INTEGER,"
    " ads_domain_bound_creatives INTEGER, gtm_quadrant TEXT);"
    "CREATE TABLE ats_snapshot_sample (company_domain TEXT, ats_platform TEXT, company_slug TEXT, title TEXT,"
    " department TEXT, location_raw TEXT, is_remote INTEGER, posted_at TEXT);"
    "CREATE TABLE ads_radar_sample (target_domain TEXT, matched_domain_f14 TEXT, advertiser_name TEXT,"
    " advertiser_region TEXT, creative_format TEXT, first_shown_iso TEXT, last_shown_iso TEXT);"
    "CREATE TABLE catalog_slices (slice_id TEXT PRIMARY KEY, sku TEXT, dimension TEXT, label TEXT, price_usd INTEGER,"
    " matched_total INTEGER, catalog_universe_rows INTEGER, preview_slice_rows INTEGER, ticket_request_id TEXT);"
    "CREATE TABLE poly_sector_preview (sector TEXT, anon_id TEXT, rank_tier TEXT, deep_tier TEXT,"
    " post_fee_net_pnl_usd REAL, post_fee_roi_pct REAL, net_win_rate_pct REAL, copy_pnl_500ms_usd REAL,"
    " copy_pnl_2000ms_usd REAL, fee_illusion_flag INTEGER, maker_rebate_dependent_flag INTEGER, wash_anomaly_flag INTEGER);"
    "CREATE TABLE ats_platform_preview (company_domain TEXT, ats_platform TEXT, gtm_quadrant TEXT, open_roles_count INTEGER,"
    " remote_roles_count INTEGER, remote_ratio REAL, engineering_roles_sampled INTEGER, gtm_roles_sampled INTEGER,"
    " sampled_rows_count INTEGER);"
)


def _layouts(root: Path) -> Iterator[Tuple[Path, Path]]:
    pub, pages = root / "samples", root / "03-ops-tools" / "storefront" / "pages"
    yield pub, root / "checkout" / "sample-slices.json"
    yield pub, pub / "sample-slices.json"
    yield pages / "samples", pages / "checkout" / "sample-slices.json"


def discover_layout(samples_dir: Optional[Path] = None, slices_json: Optional[Path] = None,
                    start: Optional[Path] = None) -> Tuple[Path, Path]:
    """Explicit args win; otherwise walk up for the public polyedge-audit layout, then the internal storefront layout."""
    if samples_dir is not None and slices_json is not None:
        return samples_dir, slices_json
    seeds: List[Path] = []
    if samples_dir is not None: seeds.append(samples_dir.resolve().parent)
    if slices_json is not None: seeds.append(slices_json.resolve().parent.parent)
    if os.environ.get("COMPANY_ROOT"): seeds.append(Path(os.environ["COMPANY_ROOT"]))
    seeds += [start or Path(__file__).resolve().parent, Path.cwd()]
    seen = set()
    for seed in (s.resolve() for s in seeds):
        for root in (seed, *seed.parents):
            if root in seen: continue
            seen.add(root)
            for s, j in _layouts(root):
                s, j = samples_dir or s, slices_json or j
                if j.is_file() and all((s / f).is_file() for f in PINNED_SAMPLE_SHA256):
                    return s, j
    raise FileNotFoundError("No samples/*.csv + checkout/sample-slices.json layout found; pass --samples-dir and --slices-json")


def read_regular_file_bytes(path: Path, max_bytes: int = MAX_FILE_BYTES) -> bytes:
    """Bounded O_NOFOLLOW + S_ISREG reader preventing symlink escape and unbounded reads."""
    if os.path.islink(path): raise ValueError(f"Symlink rejected (O_NOFOLLOW): {path.name}")
    try:
        fd = os.open(str(path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.EMLINK): raise ValueError(f"Symlink rejected (O_NOFOLLOW): {path.name}") from exc
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode): raise ValueError(f"Non-regular file rejected (S_ISREG): {path.name}")
        if st.st_size > max_bytes: raise ValueError(f"File exceeds {max_bytes} byte cap: {path.name}")
        chunks, total = [], 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk: break
            total += len(chunk)
            if total > max_bytes: raise ValueError(f"Stream exceeded {max_bytes} byte cap: {path.name}")
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


def verify_pinned_csvs(samples_dir: Path) -> Tuple[Dict[str, bytes], Dict[str, str]]:
    raw_files, digests = {}, {}
    for fname, expected in PINNED_SAMPLE_SHA256.items():
        data = read_regular_file_bytes(samples_dir / fname)
        actual = hashlib.sha256(data).hexdigest()
        if actual != expected: raise ValueError(f"SHA-256 mismatch for {fname}: expected {expected}, got {actual}")
        raw_files[fname], digests[fname] = data, actual
    return raw_files, digests


def _reject_non_finite(token: str) -> None: raise ValueError(f"Non-finite JSON constant rejected: {token}")


def validate_slices_doc(doc: Any) -> Dict[str, Any]:
    """V20-05 / V22-04: require totals dict and exact totals.slices == 33 across all slices."""
    if not isinstance(doc, Mapping): raise ValueError("sample-slices.json root must be a JSON object")
    slices = doc.get("slices")
    if not isinstance(slices, Mapping) or len(slices) != EXPECTED_SLICES: raise ValueError(f"sample-slices.json must contain exactly {EXPECTED_SLICES} slices")
    totals = doc.get("totals")
    if not isinstance(totals, Mapping): raise ValueError("sample-slices.json missing required 'totals' dict (V20-05/V22-04)")
    for tkey in ("totals", "catalog_totals"):
        if tkey in doc:
            tval = doc[tkey]
            if not isinstance(tval, Mapping): raise ValueError(f"sample-slices.json '{tkey}' must be a dict")
            sc = tval.get("slices")
            if isinstance(sc, bool) or not isinstance(sc, int) or sc != EXPECTED_SLICES:
                raise ValueError(f"sample-slices.json {tkey}.slices={sc!r} must equal {EXPECTED_SLICES}")
    preview_sum = 0
    for sid, entry in slices.items():
        if not isinstance(sid, str) or not isinstance(entry, Mapping): raise ValueError(f"Invalid slice entry: {sid!r}")
        rows, cols, psr = entry.get("rows"), entry.get("columns"), entry.get("preview_slice_rows")
        if not isinstance(rows, list) or not isinstance(cols, list): raise ValueError(f"Slice {sid} missing columns/rows arrays")
        if isinstance(psr, bool) or not isinstance(psr, int) or psr != len(rows):
            raise ValueError(f"Slice {sid} preview_slice_rows={psr!r} != len(rows)={len(rows)}")
        preview_sum += psr
    declared = totals.get("preview_rows_total")
    if isinstance(declared, bool) or declared != preview_sum or preview_sum != EXPECTED_PREVIEW_ROWS:
        raise ValueError(f"totals.preview_rows_total={declared!r} mismatch (expected {EXPECTED_PREVIEW_ROWS})")
    return dict(doc)


def validate_channel_hygiene(url_or_text: str, channel: str) -> None:
    """V10-03 / V19-03 validator for mailto (single recipient, subject/body only) and public Issues."""
    if channel == "email":
        parsed = urllib.parse.urlsplit(url_or_text)
        if parsed.scheme != "mailto" or parsed.path.strip().lower() != CONTACT_EMAIL or any(s in parsed.path for s in (",", ";")):
            raise ValueError("V19-03: mailto must target single pinned recipient")
        for key, _ in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True):
            if key.lower() not in MAILTO_ALLOWED_KEYS: raise ValueError(f"V19-03: forbidden mailto query key {key!r}")
    elif channel == "issue":
        decoded = url_or_text
        for _ in range(3): decoded = urllib.parse.unquote_plus(decoded)
        folded = _NON_ALNUM_RE.sub(" ", _E_MAIL_RE.sub("email", decoded.lower())).strip()
        for phrase in ISSUE_FORBIDDEN_PHRASES:
            if phrase in folded: raise ValueError(f"V10-03/V19-03: forbidden private-email wording in Issue: {phrase!r}")
        if "mailto:" in decoded.lower() or "@" in decoded: raise ValueError("V10-03: mailto/@ forbidden in public GitHub Issue")
    else:
        raise ValueError(f"Unknown channel: {channel}")


def assert_zero_wallet_strings(text: str) -> None:
    """V27-02 fail-closed guard rejecting raw 40-hex wallets and cold-wallet fragments."""
    if _RAW_WALLET_RE.search(text): raise ValueError("V27-02: raw 40-hex wallet string rejected")
    for frag, ci in _COLD_WALLET_FRAGMENTS:
        if (frag.lower() in text.lower()) if ci else (frag in text): raise ValueError("V27-02: forbidden cold-wallet fragment rejected")


def _to_int(v: Any) -> int: return int(v) if v not in (None, "") else 0
def _to_float(v: Any) -> Optional[float]: return float(v) if v not in (None, "") else None
def _to_bool(v: Any) -> int: return 1 if str(v).strip().lower() in ("true", "1", "yes") else 0


def _b2b_quadrant(in_ats: int, in_ads: int, ads_active: int) -> str:
    if in_ats and ads_active: return "dual_blitzscaler"
    if in_ats and in_ads and not ads_active: return "stealth_hiring_zero_ads"
    if in_ats and not in_ads: return "hiring_ads_unprobed"
    return "paid_ads_no_ats" if ads_active else "quiet_verified"


def build_memory_db(raw_csvs: Mapping[str, bytes], slices_doc: Mapping[str, Any]) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()
    cur.executescript(DDL_SCRIPT)
    _csv = lambda k: csv.DictReader(io.StringIO(raw_csvs[k].decode("utf-8")))
    cur.executemany("INSERT INTO poly_audit_sample VALUES (" + ",".join("?" * 28) + ")", [
        (r["wallet"], r["user_name"], _to_int(r["leaderboard_rank"]), _to_float(r["reported_pnl_usd"]),
         _to_float(r["reported_volume_usd"]), _to_int(r["total_events"]), _to_int(r["trade_events"]),
         _to_int(r["split_events"]), _to_int(r["merge_events"]), _to_int(r["conversion_events"]),
         _to_int(r["redeem_events"]), _to_int(r["reward_events"]), _to_float(r["arb_noise_ratio"]),
         _to_int(r["unique_traded_conditions"]), _to_int(r["two_sided_conditions"]), _to_float(r["two_sided_condition_ratio"]),
         _to_int(r["conserved_conditions"]), _to_int(r["resolved_conserved_conditions"]), _to_int(r["winning_conserved_conditions"]),
         _to_float(r["median_hold_seconds"]), _to_float(r["nominal_buy_usd"]), _to_float(r["nominal_realized_out_usd"]),
         _to_float(r["nominal_pre_fee_realized_pnl_usd"]), _to_float(r["nominal_pre_fee_roi_pct"]),
         _to_float(r["fee_rate_known_coverage"]), _to_float(r["conservative_fee_drag_upper_usd"]),
         _to_bool(r["copy_eligible"]), r["disqualification_reasons"]) for r in _csv("poly-audit-50-sample.csv")])
    cur.executemany("INSERT INTO b2b_verified_coverage VALUES (?,?,?,?,?,?,?,?,?,?)", [
        (r["domain"], a, r["ats_platform"], r["ats_binding_method"], _to_int(r["open_roles_count"]),
         _to_int(r["remote_roles_count"]), p, act, _to_int(r["ads_domain_bound_creatives"]), _b2b_quadrant(a, p, act))
        for r in _csv("b2b-verified-coverage.csv")
        for a, p, act in [(_to_bool(r["in_ats_pool"]), _to_bool(r["in_ads_pool"]), _to_bool(r["ads_active"]))]])
    cur.executemany("INSERT INTO ats_snapshot_sample VALUES (?,?,?,?,?,?,?,?)", [
        (r["company_domain"], r["ats_platform"], r["company_slug"], r["title"], r["department"],
         r["location_raw"], _to_bool(r["is_remote"]), r["posted_at"]) for r in _csv("ats-snapshot-25-sample.csv")])
    cur.executemany("INSERT INTO ads_radar_sample VALUES (?,?,?,?,?,?,?)", [
        (r["target_domain"], r["matched_domain_f14"], r["advertiser_name"], r["advertiser_region"],
         r["creative_format"], r["first_shown_iso"], r["last_shown_iso"]) for r in _csv("ads-radar-25-sample.csv")])
    for sid, entry in sorted(slices_doc["slices"].items()):
        cur.execute("INSERT INTO catalog_slices VALUES (?,?,?,?,?,?,?,?,?)", (
            sid, entry["sku"], entry.get("dimension", ""), entry.get("label", ""), _to_int(entry.get("price_usd")),
            _to_int(entry.get("matched_total")), entry.get("catalog_universe_rows"),
            _to_int(entry.get("preview_slice_rows")), entry.get("ticket_request_id", "")))
        if sid.startswith("poly-audit-50:sector:"):
            cur.executemany("INSERT INTO poly_sector_preview VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                            [(r[2], r[0], r[1], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11]) for r in entry["rows"]])
        elif sid.startswith("ats-snapshot-25:platform:"):
            cur.executemany("INSERT INTO ats_platform_preview VALUES (?,?,?,?,?,?,?,?,?)",
                            [(r[0], r[1], r[3], r[4], r[5], r[6], r[7], r[8], r[9]) for r in entry["rows"]])
    conn.commit()
    return conn


def run_queries(conn: sqlite3.Connection, qids: Sequence[int]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for qid in qids:
        spec = QUERY_SPECS[qid]
        cur = conn.execute(spec["sql"])
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        out.append({"id": qid, "title": spec["title"], "row_count": len(rows), "columns": cols, "rows": rows})
    return out


def _expect_reject(fn: Any, *args: Any) -> None:
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"Expected ValueError for {args!r}")


def run_self_test(samples_dir: Path, slices_path: Path) -> Dict[str, Any]:
    checks: List[str] = []
    raw_csvs, digests = verify_pinned_csvs(samples_dir)
    assert len(digests) == 4
    checks.append("pinned_csv_sha256_4of4")
    slices_doc = validate_slices_doc(json.loads(read_regular_file_bytes(slices_path).decode("utf-8"), parse_constant=_reject_non_finite))
    checks.append("slices_totals_33_valid")
    for name, bad in (
        ("missing_totals", {"slices": slices_doc["slices"]}),
        ("bool_slices", {"slices": slices_doc["slices"], "totals": {"slices": True, "preview_rows_total": 346}}),
        ("wrong_slices_34", {"slices": slices_doc["slices"], "totals": {"slices": 34, "preview_rows_total": 346}}),
        ("bad_catalog_totals", {"slices": slices_doc["slices"], "totals": slices_doc["totals"], "catalog_totals": {"slices": 34}}),
    ):
        _expect_reject(validate_slices_doc, bad)
        checks.append(f"reject_{name}")
    conn = build_memory_db(raw_csvs, slices_doc)
    try:
        res = run_queries(conn, list(range(1, 9)))
        assert len(res) == 8 and all(item["row_count"] > 0 for item in res) and res[7]["row_count"] == EXPECTED_SLICES
        checks.append("all_8_queries_nonempty_and_33_slice_roi")
    finally:
        conn.close()
    validate_channel_hygiene(f"mailto:{CONTACT_EMAIL}?subject=Quote&body=Private%20reply", "email")
    validate_channel_hygiene(f"{ISSUE_BASE}?template=sample-quote-request.yml&title=Quote&targets=Public%20thread", "issue")
    for ch, bad_val in (
        ("email", f"mailto:{CONTACT_EMAIL}?cc=evil@example.com&subject=x"),
        ("email", f"mailto:{CONTACT_EMAIL},extra@example.com?subject=x"),
        ("issue", f"{ISSUE_BASE}?targets=Please%20E-mail--Only%20reply"),
        ("issue", f"{ISSUE_BASE}?targets=mailto:{CONTACT_EMAIL}"),
    ):
        _expect_reject(validate_channel_hygiene, bad_val, ch)
        checks.append(f"reject_hygiene_{ch}")
    assert_zero_wallet_strings(json.dumps({"ordering_commands": ORDERING_COMMANDS, "companion_gists": LIVE_PUBLIC_GISTS, "release_v070_demo": RELEASE_V070_DEMO}, sort_keys=True))
    checks.append("v27_02_zero_wallet_metadata")
    for bad_w in ("0x" + "ab" * 20, _COLD_WALLET_FRAGMENTS[0][0] + "99"):
        _expect_reject(assert_zero_wallet_strings, bad_w)
        checks.append("reject_v27_02_wallet")
    return {"status": "PASS", "checks_passed": len(checks), "checks": checks, "slices": EXPECTED_SLICES}


def _format_table(item: Dict[str, Any]) -> str:
    cols, rows = item["columns"], item["rows"]
    w = {c: max(len(c), max((len(str(r.get(c, ""))) for r in rows), default=0)) for c in cols}
    lines = [f"\n=== Q{item['id']}: {item['title']} ({item['row_count']} rows) ===",
             " | ".join(c.ljust(w[c]) for c in cols), "-+-".join("-" * w[c] for c in cols)]
    return "\n".join(lines + [" | ".join(str("" if r.get(c) is None else r.get(c)).ljust(w[c]) for c in cols) for r in rows])


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Stdlib sqlite3 empirical buyer evaluator for polyedge-audit samples.")
    ap.add_argument("--query", choices=["all", "1", "2", "3", "4", "5", "6", "7", "8"], default="all")
    ap.add_argument("--json", action="store_true", help="Emit strict RFC 8259 JSON to stdout")
    ap.add_argument("--self-test", action="store_true", help="Run offline verification & adversarial self-test")
    ap.add_argument("--samples-dir", type=Path, default=None, help="Dir with the 4 pinned CSVs (default: auto-discover samples/)")
    ap.add_argument("--slices-json", type=Path, default=None, help="Checkout catalog (default: checkout/sample-slices.json)")
    args = ap.parse_args(argv)
    try:
        samples_dir, slices_path = discover_layout(args.samples_dir, args.slices_json)
    except FileNotFoundError as exc:
        ap.error(str(exc))
    if args.self_test:
        rep = run_self_test(samples_dir, slices_path)
        print(json.dumps(rep, indent=2, sort_keys=True, allow_nan=False) if args.json else f"SELF-TEST PASS ({rep['checks_passed']} checks, {rep['slices']} slices verified)")
        return 0
    raw_csvs, digests = verify_pinned_csvs(samples_dir)
    slices_doc = validate_slices_doc(json.loads(read_regular_file_bytes(slices_path).decode("utf-8"), parse_constant=_reject_non_finite))
    conn = build_memory_db(raw_csvs, slices_doc)
    try:
        results = run_queries(conn, list(range(1, 9)) if args.query == "all" else [int(args.query)])
    finally:
        conn.close()
    payload = {
        "schema": SCHEMA_VERSION, "snapshot_utc": slices_doc.get("snapshot_utc"), "verified_csv_sha256": digests,
        "catalog_totals": slices_doc["totals"], "queries": results, "ordering_commands": ORDERING_COMMANDS,
        "companion_gists": LIVE_PUBLIC_GISTS, "release_v070_demo": RELEASE_V070_DEMO, "v27_02_zero_wallet_policy": True,
    }
    serialized = json.dumps(payload, indent=2, sort_keys=True, allow_nan=False)
    assert_zero_wallet_strings(serialized)
    if args.json:
        print(serialized)
    else:
        print(f"Verified 4/4 pinned CSVs + {EXPECTED_SLICES} checkout slices ({EXPECTED_PREVIEW_ROWS} preview rows).")
        for item in results: print(_format_table(item))
        print("\n=== V10-03 / V19-03 / V27-02 Zero-Wallet Scope Export & Ordering Commands ===")
        for cmd in ORDERING_COMMANDS: print(f"[{cmd['channel']}] {cmd['purpose']}:\n  {cmd['command']}")
        print(f"\n=== Free GitHub Release {RELEASE_V070_DEMO['tag']} Demo .tar.gz SQL Inspection ({RELEASE_V070_DEMO['bytes']} bytes) ===")
        print(f"Release: {RELEASE_V070_DEMO['release_url']} (SHA-256: {RELEASE_V070_DEMO['sha256']})\n  {RELEASE_V070_DEMO['sql_inspect_one_liner']}")
        print("\n=== Zero-Clone Live Public Gists (#18, #19, #20) ===")
        for g in LIVE_PUBLIC_GISTS: print(f"Gist #{g['rank']} ({g['filename']}, {g['checks']} checks, sha256={g['sha256'][:16]}): {g['url']}")
    return 0


if __name__ == "__main__": sys.exit(main())
