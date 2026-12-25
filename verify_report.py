#!/usr/bin/env python3
"""Top-level clean-room verifier for offline deterministic report bundles.

Uses only the Python 3.9+ standard library and executes each bundle's
`recompute.py` in a subprocess with Python isolated mode (`-I`).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parent
REPORTS_DIR = REPO_ROOT / "reports"
DEFAULT_BUNDLE = REPORTS_DIR / "polymarket-top200-audit"


def _resolve_bundle_dir(raw_path: str) -> Path:
    candidate = Path(raw_path)
    if not candidate.exists() and not candidate.is_absolute():
        alt = REPO_ROOT / candidate
        if alt.exists():
            candidate = alt
    resolved = candidate.resolve()
    if resolved.is_file() and resolved.name == "recompute.py":
        return resolved.parent
    return resolved


def _discover_all_bundles(reports_dir: Path = REPORTS_DIR) -> List[Path]:
    if not reports_dir.is_dir():
        return []
    bundles: List[Path] = []
    for child in sorted(reports_dir.iterdir()):
        if child.is_dir() and (child / "recompute.py").is_file():
            bundles.append(child.resolve())
    return bundles


def _bundle_label(bundle_dir: Path) -> str:
    try:
        return bundle_dir.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(bundle_dir)


def verify_bundle(bundle_dir: Path) -> Dict[str, Any]:
    resolved = bundle_dir.resolve()
    label = _bundle_label(resolved)
    recompute_path = resolved / "recompute.py"

    if not resolved.is_dir() or not recompute_path.is_file():
        return {
            "bundle": label,
            "ok": False,
            "sha256_ok": False,
            "diff_count": None,
            "returncode": None,
            "error": f"recompute.py not found in {label}",
        }

    proc = subprocess.run(
        [sys.executable, "-I", "-B", str(recompute_path)],
        cwd=str(resolved),
        capture_output=True,
        text=True,
        check=False,
    )

    payload: Optional[Dict[str, Any]] = None
    parse_error: Optional[str] = None
    stdout_text = proc.stdout.strip()
    if stdout_text:
        try:
            decoded = json.loads(stdout_text)
            if isinstance(decoded, dict):
                payload = decoded
            else:
                parse_error = "recompute.py output is not a JSON object"
        except json.JSONDecodeError as exc:
            parse_error = f"invalid JSON from recompute.py: {exc}"
    else:
        parse_error = "empty stdout from recompute.py"

    ok_flag = payload is not None and payload.get("ok") is True
    sha256_ok = payload is not None and payload.get("sha256_ok") is True
    diff_count = payload.get("diff_count") if payload is not None else None
    diff_ok = (
        isinstance(diff_count, int)
        and not isinstance(diff_count, bool)
        and diff_count == 0
    )
    bundle_ok = proc.returncode == 0 and ok_flag and sha256_ok and diff_ok

    entry: Dict[str, Any] = {
        "bundle": label,
        "report": str(payload.get("report")) if payload and payload.get("report") else resolved.name,
        "ok": bundle_ok,
        "sha256_ok": sha256_ok,
        "diff_count": diff_count,
        "files_checked": payload.get("files_checked") if payload is not None else None,
        "returncode": proc.returncode,
    }
    if not bundle_ok:
        if parse_error:
            entry["error"] = parse_error
        elif payload and payload.get("errors"):
            entry["errors"] = payload["errors"]
        elif proc.stderr.strip():
            entry["error"] = proc.stderr.strip()[:300]
    return entry


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="verify_report.py",
        description=(
            "Run isolated-mode (`python3 -I`) verification on deterministic "
            "recompute bundles under reports/."
        ),
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--bundle",
        default=None,
        help="Path to a specific report bundle directory (or its recompute.py)",
    )
    group.add_argument(
        "--all",
        action="store_true",
        help="Verify every bundle under reports/ containing recompute.py",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.all:
        targets = _discover_all_bundles()
    elif args.bundle is not None:
        targets = [_resolve_bundle_dir(args.bundle)]
    else:
        targets = [DEFAULT_BUNDLE]

    results = [verify_bundle(target) for target in targets]
    overall_ok = bool(results) and all(item["ok"] is True for item in results)
    output = {
        "ok": overall_ok,
        "verified_bundles": results,
    }
    print(json.dumps(output))
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
