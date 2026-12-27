"""Stdlib-only validation tests for GitHub Issue Form v7 templates."""

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ISSUE_TEMPLATE_DIR = REPO_ROOT / ".github" / "ISSUE_TEMPLATE"

SAMPLE_QUOTE_TEMPLATE = ISSUE_TEMPLATE_DIR / "sample-quote-request.yml"
BUG_REPORT_TEMPLATE = ISSUE_TEMPLATE_DIR / "bug-report.yml"
CONFIG_TEMPLATE = ISSUE_TEMPLATE_DIR / "config.yml"

ALL_TEMPLATES = (SAMPLE_QUOTE_TEMPLATE, BUG_REPORT_TEMPLATE, CONFIG_TEMPLATE)
FORM_TEMPLATES = (SAMPLE_QUOTE_TEMPLATE, BUG_REPORT_TEMPLATE)

EXPECTED_FIELD_LABELS = [
    "SKU",
    "Targets",
    "Settlement Network",
    "Copy-Eligible Only",
    "Filter Keyword",
    "Settlement Transaction Hash",
    "Additional Scope Notes",
    "Public Visibility Confirmation",
]
EXPECTED_SKUS = (
    "POLY-AUDIT-50",
    "ATS-SNAPSHOT-25",
    "ADS-RADAR-25",
    "B2B-INTENT-25",
    "B2B-INTENT-MATRIX",
)
FORBIDDEN_WALLET_FRAGMENTS = ("0x2eaa", "TUnUxg", "BujnGMzq")
EXPECTED_STOREFRONT_URL = "https://tibo-official.github.io/"


def _strip_yaml_quotes(value: str) -> str:
    stripped = value.strip()
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in ("'", '"'):
        return stripped[1:-1]
    return stripped


def _extract_body_blocks(text: str) -> list:
    body_match = re.search(r"^body:\s*$", text, flags=re.MULTILINE)
    if not body_match:
        return []
    body_text = text[body_match.end():]
    parts = re.split(r"(?m)^  - type:\s*", body_text)
    return ["  - type: " + part for part in parts[1:]]


def _extract_block_options(block: str) -> list:
    opt_match = re.search(r"(?m)^(\s*)options:\s*$", block)
    if not opt_match:
        return []
    base_indent = len(opt_match.group(1))
    options = []
    for line in block[opt_match.end():].splitlines():
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent <= base_indent:
            break
        item_match = re.match(r"^\s*-\s+(.*)$", line)
        if item_match:
            options.append(_strip_yaml_quotes(item_match.group(1)))
    return options


class TestIssueTemplates(unittest.TestCase):
    def test_templates_exist_and_have_no_tabs(self) -> None:
        for path in ALL_TEMPLATES:
            with self.subTest(template=path.name):
                self.assertTrue(path.is_file(), f"Missing {path}")
                content = path.read_text(encoding="utf-8")
                self.assertNotIn("\t", content)

    def test_sample_quote_request_field_labels(self) -> None:
        content = SAMPLE_QUOTE_TEMPLATE.read_text(encoding="utf-8")
        blocks = _extract_body_blocks(content)
        labels = []
        for block in blocks:
            match = re.search(r"(?m)^    attributes:[\s\S]*?^      label:\s*(.+?)\s*$", block)
            if match:
                labels.append(_strip_yaml_quotes(match.group(1)))
        self.assertEqual(labels, EXPECTED_FIELD_LABELS)

    def test_sample_quote_request_exposes_all_five_skus(self) -> None:
        content = SAMPLE_QUOTE_TEMPLATE.read_text(encoding="utf-8")
        blocks = _extract_body_blocks(content)
        sku_blocks = [b for b in blocks if re.search(r"(?m)^      label:\s*['\"]?SKU['\"]?\s*$", b)]
        self.assertEqual(len(sku_blocks), 1)
        sku_options = _extract_block_options(sku_blocks[0])
        self.assertEqual(len(sku_options), len(EXPECTED_SKUS))
        for sku in EXPECTED_SKUS:
            self.assertTrue(any(opt.startswith(sku) for opt in sku_options), f"Missing {sku}")

    def test_copy_eligible_no_option_omits_copy_eligible_substring(self) -> None:
        content = SAMPLE_QUOTE_TEMPLATE.read_text(encoding="utf-8")
        blocks = _extract_body_blocks(content)
        copy_blocks = [b for b in blocks if re.search(r"(?m)^      label:\s*['\"]?Copy-Eligible Only['\"]?\s*$", b)]
        self.assertEqual(len(copy_blocks), 1)
        options = _extract_block_options(copy_blocks[0])
        no_options = [opt for opt in options if opt.startswith("No —")]
        self.assertEqual(len(no_options), 1)
        self.assertNotIn("copy-eligible", no_options[0].lower())

    def test_no_forbidden_static_cold_wallet_fragments(self) -> None:
        for path in ALL_TEMPLATES:
            content = path.read_text(encoding="utf-8")
            for fragment in FORBIDDEN_WALLET_FRAGMENTS:
                self.assertNotIn(fragment.lower(), content.lower())

    def test_storefront_url_is_linked(self) -> None:
        content = SAMPLE_QUOTE_TEMPLATE.read_text(encoding="utf-8")
        self.assertIn(EXPECTED_STOREFRONT_URL, content)


if __name__ == "__main__":
    unittest.main()
