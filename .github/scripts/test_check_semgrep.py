"""Regression checks for the single reviewed Semgrep finding."""

from pathlib import Path
from unittest import TestCase, main

from check_semgrep import PROTOCOL, RULE, classify, reviewed_line

SOURCE = (Path(__file__).resolve().parents[2] / PROTOCOL).read_text(encoding="utf-8")


class ScanPolicyTests(TestCase):
    """Exercise policy decisions using the actual file and synthetic reports."""

    def setUp(self) -> None:
        """Start with one result at the reviewed location."""
        line = reviewed_line(SOURCE)
        assert line is not None
        self.location = {"line": line}
        self.finding = {
            "check_id": RULE,
            "path": PROTOCOL,
            "start": self.location,
            "end": self.location,
        }
        self.report = {
            "errors": [],
            "paths": {"scanned": [PROTOCOL]},
            "results": [self.finding],
        }

    def test_exact_match(self) -> None:
        """Count the known case, and accept a clean report without a finding."""
        assert classify(self.report, SOURCE, 1) == (1, 0)
        assert classify({**self.report, "results": []}, SOURCE, 0) == (0, 0)

    def test_new_findings_block(self) -> None:
        """Never extend the decision to a second result, path, rule or line."""
        for change in (
            {},
            {"path": "other.py"},
            {"check_id": "different.rule"},
            {"start": {"line": 1}},
            {"end": {"line": 9999}},
        ):
            with self.subTest(change=change):
                other = {**self.finding, **change}
                report = {**self.report, "results": [self.finding, other]}
                assert classify(report, SOURCE, 1) == (1, 1)
                if change:
                    assert classify({**report, "results": [other]}, SOURCE, 1) == (0, 1)

    def test_changed_code_blocks(self) -> None:
        """A changed function or call must be reviewed again."""
        for source in (
            SOURCE.replace("def _cipher(", "def other("),
            SOURCE.replace("return Cipher(", "return other("),
        ):
            assert classify(self.report, source, 1) == (0, 1)

    def test_scan_errors_block(self) -> None:
        """Do not accept an incomplete scan as a clean report."""
        for change, status in (
            ({"errors": ["parse error"]}, 1),
            ({"paths": {"scanned": []}}, 1),
            ({"results": []}, 1),
            ({}, 0),
            ({}, 2),
        ):
            with self.subTest(change=change, status=status):
                try:
                    classify({**self.report, **change}, SOURCE, status)
                except ValueError:
                    continue
                raise AssertionError("An incomplete scan was accepted")


if __name__ == "__main__":
    main()
