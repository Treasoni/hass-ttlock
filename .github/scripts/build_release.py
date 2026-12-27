"""Build or verify the HACS archive without modifying the integration sources."""

import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
COMPONENT = "custom_components/ttlock"
ASSET = "ttlock.zip"
REQUIRED = {
    "LICENSE",
    "__init__.py",
    "config_flow.py",
    "manifest.json",
    "services.yaml",
    "strings.json",
    "translations/en.json",
}
RUNTIME_FILE = re.compile(
    r"[a-z_][a-z0-9_]*\.py|manifest\.json|services\.yaml|strings\.json"
    r"|translations/[a-z]{2,3}(?:-[a-zA-Z0-9]{2,4})*\.json"
    r"|brand/(?:icon|logo)(?:@2x)?\.png"
)


def version_number(value: str) -> str:
    """Use one numeric version for HA and a matching v-prefixed Git tag."""
    version = value.removeprefix("v")
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version):
        raise ValueError("Expected a version such as 0.19.0 or v0.19.0")
    if version == "0.0.0":
        raise ValueError("The development placeholder cannot be released")
    return version


def sources(root: Path) -> dict[str, bytes]:
    """Allow only Git-tracked runtime files, never local captures or caches."""
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "LICENSE", COMPONENT], cwd=root
    )
    files = {}
    for relative in tracked.decode("utf-8").split("\0"):
        if not relative:
            continue
        name = relative.removeprefix(f"{COMPONENT}/")
        if relative != "LICENSE" and not RUNTIME_FILE.fullmatch(name):
            raise ValueError(f"Review unexpected tracked file: {relative!r}")
        path = root / relative
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Expected a regular file: {relative!r}")
        content = path.read_bytes()
        # A Windows checkout must produce the same bytes as the Linux runner.
        if not name.endswith(".png"):
            content = content.replace(b"\r\n", b"\n")
        files[name] = content
    return files


def archive(files: dict[str, bytes], version: str) -> bytes:
    """Build a flat archive with fixed metadata and stable byte ordering."""
    version = version_number(version)
    if missing := REQUIRED.difference(files):
        raise ValueError(f"Missing required files: {sorted(missing)}")
    manifest = json.loads(files["manifest.json"])
    if manifest.get("domain") != "ttlock" or manifest.get("version") != "v0.0.0":
        raise ValueError("Expected the ttlock source manifest with version v0.0.0")
    manifest["version"] = version
    output = BytesIO()
    with ZipFile(output, "w") as package:
        for name, data in sorted(files.items()):
            if name == "manifest.json":
                data = (json.dumps(manifest, indent=2) + "\n").encode()
            # ZipInfo defaults to 1980-01-01 and ZIP_STORED, independent of zlib.
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            package.writestr(entry, data)
    return output.getvalue()


def package_release(
    root: Path, version: str, output: Path, *, verify_only: bool
) -> str:
    """Validate both files against the source tree, not just the checksum file."""
    hacs = json.loads((root / "hacs.json").read_bytes())
    if hacs.get("filename") != ASSET or hacs.get("zip_release") is not True:
        raise ValueError("HACS must select the ttlock.zip release asset")
    data = archive(sources(root), version)
    digest = hashlib.sha256(data).hexdigest()
    checksum = f"{digest}  {ASSET}\n".encode()
    if not verify_only:
        output.mkdir(parents=True, exist_ok=True)
    for path, expected in (
        (output / ASSET, data),
        (output / f"{ASSET}.sha256", checksum),
    ):
        if path.is_symlink():
            raise ValueError(f"Refusing symbolic link: {path}")
        if not verify_only:
            path.write_bytes(expected)
        if path.read_bytes() != expected:
            raise ValueError(f"File does not match this version and source: {path}")
    return digest


def main() -> None:
    """Build the candidate or verify an existing download."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", type=version_number)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    digest = package_release(
        ROOT, args.version, args.output, verify_only=args.verify_only
    )
    sys.stdout.write(f"v{args.version}  {ASSET}  sha256={digest}\n")


if __name__ == "__main__":
    main()
