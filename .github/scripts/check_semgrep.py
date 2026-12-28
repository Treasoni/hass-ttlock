"""Validate Semgrep's unfiltered report against one TTLock compatibility decision."""

import ast
import json
import os
from pathlib import Path
import sys

PROTOCOL = "custom_components/ttlock/ble_protocol.py"
RULE = "python.cryptography.security.mode-without-authentication.crypto-mode-without-authentication"
# See docs/adr/0003-local-ble-transport.md. Bind the exception to the original
# return statement. Moving the function is fine, changing the call needs review.
REVIEWED = "return Cipher(algorithms.AES(aes_key), modes.CBC(aes_key))"


def reviewed_line(source: str) -> int | None:
    """Locate only the reviewed return inside the module-level _cipher function."""
    functions = [
        fn
        for fn in ast.parse(source).body
        if isinstance(fn, ast.FunctionDef) and fn.name == "_cipher"
    ]
    if len(functions) != 1:
        return None
    statement = functions[0].body[-1]
    if ast.get_source_segment(source, statement) != REVIEWED:
        return None
    return statement.lineno


def classify(report: dict, source: str, status: int) -> tuple[int, int]:
    """Fail closed for scan errors, missing targets and inconsistent reports."""
    results = report["results"]
    if (
        report["errors"]
        or PROTOCOL not in report["paths"]["scanned"]
        or status != int(bool(results))
    ):
        raise ValueError("Semgrep scan incomplete or inconsistent with its exit status")
    line = reviewed_line(source)
    known = 0
    for result in results:
        if (
            line is not None
            and result["check_id"] == RULE
            and result["path"] == PROTOCOL
            and result["start"]["line"] == result["end"]["line"] == line
        ):
            known = 1
    return known, len(results) - known


def main() -> int:
    """Keep the residual risk visible in the Actions summary and scan log."""
    report = json.loads(Path(sys.argv[1]).read_bytes())
    source = Path(PROTOCOL).read_text(encoding="utf-8")
    known, blocking = classify(report, source, int(sys.argv[2]))
    summary = (
        f"### Semgrep\n\nBlocking findings: {blocking}. Reviewed findings: {known}.\n"
    )
    if known:
        summary += (
            "\nTTLock BLE status reads use the device's fixed protocol. "
            "Replies lack cryptographic authentication. "
            f"Reviewed location: `{PROTOCOL}` in `_cipher`. Rule: `{RULE}`. "
            "See ADR 0003 for precautions.\n"
        )
    sys.stdout.write(summary)
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a", encoding="utf-8") as output:
            output.write(summary)
    return int(bool(blocking))


if __name__ == "__main__":
    sys.exit(main())
