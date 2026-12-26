"""Stdlib-only validation tests for GitHub Issue Form templates."""

import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
ISSUE_TEMPLATE_DIR = REPO_ROOT / ".github" / "ISSUE_TEMPLATE"

SAMPLE_QUOTE_TEMPLATE = ISSUE_TEMPLATE_DIR / "sample-quote-request.yml"
BUG_REPORT_TEMPLATE = ISSUE_TEMPLATE_DIR / "bug-report.yml"
CONFIG_TEMPLATE = ISSUE_TEMPLATE_DIR / "config.yml"

ALL_TEMPLATES = (
    SAMPLE_QUOTE_TEMPLATE,
    BUG_REPORT_TEMPLATE,
    CONFIG_TEMPLATE,
)
FORM_TEMPLATES = (
    SAMPLE_QUOTE_TEMPLATE,
    BUG_REPORT_TEMPLATE,
)

EXPECTED_FIELD_LABELS = [
    "SKU",
    "Target Wallets or Domains",
    "Copy-Eligible Only",
    "Filter Keyword",
    "Preferred Network",
]
EXPECTED_SKUS = (
    "POLY-AUDIT-50",
    "ATS-SNAPSHOT-25",
    "ADS-RADAR-25",
)
FORBIDDEN_WALLET_FRAGMENTS = (
    "0x2eaa",
    "TUnUxg",
    "BujnGMzq",
)
EXPECTED_SAMPLES_URL = "https://tibo-official.github.io/#samples"


def _strip_yaml_quotes(value: str) -> str:
    stripped = value.strip()
    if len(stripped) >= 2 and stripped[0] == stripped[-1] and stripped[0] in ("'", '"'):
        return stripped[1:-1]
    return stripped


def _validate_yaml_structure(text: str) -> dict:
    """Perform stdlib-only structural validation of simple GitHub YAML files.

    Returns a mapping of top-level keys to their raw scalar values (or empty string
    for block mappings/sequences) and raises AssertionError on structural errors.
    """
    if "\t" in text:
        raise AssertionError("YAML file must not contain tab characters")

    lines = text.splitlines()
    if not any(line.strip() and not line.lstrip().startswith("#") for line in lines):
        raise AssertionError("YAML file must not be empty")

    top_level_keys = {}
    in_block_scalar = False
    block_indent = -1

    for lineno, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if in_block_scalar:
            if indent > block_indent:
                continue
            in_block_scalar = False
            block_indent = -1

        if indent % 2 != 0:
            raise AssertionError(f"Line {lineno} has odd indentation ({indent} spaces): {raw_line!r}")

        top_match = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s*(.*))?$", raw_line)
        if indent == 0:
            if not top_match:
                raise AssertionError(f"Line {lineno} is not a valid top-level key: {raw_line!r}")
            key = top_match.group(1)
            val = (top_match.group(2) or "").strip()
            if key in top_level_keys:
                raise AssertionError(f"Duplicate top-level key {key!r} at line {lineno}")
            top_level_keys[key] = val
            if val in ("|", ">", "|-", ">-"):
                in_block_scalar = True
                block_indent = indent
            continue

        seq_match = re.match(r"^\s*-\s+(.*)$", raw_line)
        map_match = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_-]*):(?:\s*(.*))?$", raw_line)
        if not seq_match and not map_match:
            raise AssertionError(f"Line {lineno} has invalid YAML syntax: {raw_line!r}")

        scalar = (seq_match.group(1) if seq_match else (map_match.group(2) or "")).strip()
        if scalar in ("|", ">", "|-", ">-"):
            in_block_scalar = True
            block_indent = indent
        elif scalar.startswith('"') and not scalar.endswith('"'):
            raise AssertionError(f"Line {lineno} has an unterminated double-quoted string: {raw_line!r}")
        elif scalar.startswith("'") and not scalar.endswith("'"):
            raise AssertionError(f"Line {lineno} has an unterminated single-quoted string: {raw_line!r}")

    return top_level_keys


def _extract_body_blocks(text: str) -> list:
    """Split the `body:` sequence of an Issue Form YAML into individual item blocks."""
    body_match = re.search(r"^body:\s*$", text, flags=re.MULTILINE)
    if not body_match:
        return []
    body_text = text[body_match.end():]
    parts = re.split(r"(?m)^  - type:\s*", body_text)
    return ["  - type: " + part for part in parts[1:]]


def _extract_block_options(block: str) -> list:
    """Extract list entries under `options:` from a single Issue Form body block."""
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
        item_match = re.match(r"^\s*-\s+(.+?)\s*$", line)
        if item_match:
            options.append(_strip_yaml_quotes(item_match.group(1)))
    return options


class IssueTemplateTests(unittest.TestCase):
    def test_required_template_files_exist(self) -> None:
        for path in ALL_TEMPLATES:
            with self.subTest(template=path.name):
                self.assertTrue(path.is_file(), f"Missing template file: {path}")
                self.assertGreater(path.stat().st_size, 0, f"Template file is empty: {path}")

    def test_valid_yaml_structure_and_required_keys(self) -> None:
        for path in ALL_TEMPLATES:
            with self.subTest(template=path.name):
                content = path.read_text(encoding="utf-8")
                self.assertNotIn("\t", content, f"Tabs are forbidden in YAML: {path.name}")
                top_keys = _validate_yaml_structure(content)

                if path in FORM_TEMPLATES:
                    for required in ("name", "description", "body"):
                        self.assertIn(required, top_keys, f"{path.name} missing required key {required!r}")
                    self.assertTrue(_strip_yaml_quotes(top_keys["name"]), f"{path.name} has empty name")
                    self.assertTrue(_strip_yaml_quotes(top_keys["description"]), f"{path.name} has empty description")
                    blocks = _extract_body_blocks(content)
                    self.assertGreater(len(blocks), 0, f"{path.name} body must contain at least one element")
                else:
                    self.assertIn("blank_issues_enabled", top_keys)
                    self.assertIn("contact_links", top_keys)
                    self.assertRegex(content, r"(?m)^\s+-\s+name:\s+")
                    self.assertRegex(content, r"(?m)^\s+url:\s+")
                    self.assertRegex(content, r"(?m)^\s+about:\s+")
                    urls = [
                        _strip_yaml_quotes(m.group(1))
                        for m in re.finditer(r"(?m)^\s+url:\s*(.+?)\s*$", content)
                    ]
                    self.assertGreater(len(urls), 0)
                    for u in urls:
                        self.assertTrue(
                            u.startswith("https://"),
                            f"GitHub config.yml contact_links url must start with https://, got {u!r}",
                        )

    def test_sample_quote_request_exact_five_field_labels(self) -> None:
        content = SAMPLE_QUOTE_TEMPLATE.read_text(encoding="utf-8")
        blocks = _extract_body_blocks(content)
        labels = []
        for block in blocks:
            match = re.search(r"(?m)^\s+label:\s*(.+?)\s*$", block)
            if match:
                labels.append(_strip_yaml_quotes(match.group(1)))
        self.assertEqual(labels, EXPECTED_FIELD_LABELS)

    def test_sample_quote_request_exposes_all_three_skus(self) -> None:
        content = SAMPLE_QUOTE_TEMPLATE.read_text(encoding="utf-8")
        blocks = _extract_body_blocks(content)
        sku_blocks = [
            block for block in blocks
            if re.search(r"(?m)^\s+label:\s*['\"]?SKU['\"]?\s*$", block)
        ]
        self.assertEqual(len(sku_blocks), 1, "Expected exactly one SKU field block")
        sku_options = _extract_block_options(sku_blocks[0])
        self.assertEqual(len(sku_options), len(EXPECTED_SKUS))
        for sku in EXPECTED_SKUS:
            with self.subTest(sku=sku):
                self.assertTrue(
                    any(option.startswith(sku) for option in sku_options),
                    f"SKU {sku!r} missing from SKU dropdown options: {sku_options}",
                )

        config_content = CONFIG_TEMPLATE.read_text(encoding="utf-8")
        for sku in EXPECTED_SKUS:
            with self.subTest(file="config.yml", sku=sku):
                self.assertIn(sku, config_content)

    def test_copy_eligible_no_option_omits_copy_eligible_substring(self) -> None:
        content = SAMPLE_QUOTE_TEMPLATE.read_text(encoding="utf-8")
        blocks = _extract_body_blocks(content)
        copy_blocks = [
            block for block in blocks
            if re.search(r"(?m)^\s+label:\s*['\"]?Copy-Eligible Only['\"]?\s*$", block)
        ]
        self.assertEqual(len(copy_blocks), 1, "Expected exactly one Copy-Eligible Only field block")
        options = _extract_block_options(copy_blocks[0])
        no_options = [opt for opt in options if opt.startswith("No —")]
        self.assertEqual(len(no_options), 1, f"Expected exactly one 'No —' option, got: {options}")
        self.assertNotIn(
            "copy-eligible",
            no_options[0].lower(),
            f"'No —' option must not contain 'copy-eligible': {no_options[0]!r}",
        )

    def test_no_forbidden_static_cold_wallet_fragments(self) -> None:
        for path in ALL_TEMPLATES:
            content = path.read_text(encoding="utf-8")
            content_lower = content.lower()
            for fragment in FORBIDDEN_WALLET_FRAGMENTS:
                with self.subTest(template=path.name, fragment=fragment):
                    self.assertNotIn(fragment, content)
                    self.assertNotIn(fragment.lower(), content_lower)

    def test_samples_url_is_linked(self) -> None:
        for path in (SAMPLE_QUOTE_TEMPLATE, CONFIG_TEMPLATE):
            with self.subTest(template=path.name):
                content = path.read_text(encoding="utf-8")
                self.assertIn(EXPECTED_SAMPLES_URL, content)


if __name__ == "__main__":
    unittest.main()
