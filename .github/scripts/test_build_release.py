"""Offline packaging checks, runnable with Python alone or via pytest."""

from collections.abc import Iterator
from contextlib import contextmanager
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from zipfile import ZipFile

from build_release import (
    ASSET,
    COMPONENT,
    ROOT,
    archive,
    package_release,
    sources,
    version_number,
)
from release_footer import apply_footer


@contextmanager
def rejected(message: str) -> Iterator[None]:
    """Check the release diagnostic without installing pytest in the build job."""
    try:
        yield
    except ValueError as err:
        if message not in str(err):
            raise
    else:
        raise AssertionError(f"Expected build rejection: {message}")


class ReleaseTests(TestCase):
    """Exercise the real package layout without publishing an asset."""

    def test_version(self) -> None:
        """Never interpret arbitrary input as a release tag."""
        assert version_number("v0.19.0") == "0.19.0"
        with rejected("placeholder"):
            version_number("0.0.0")
        for value in ("v1", "01.2.3", "../v1.2.3", "1.2.3\n", "1.2.3; ls"):
            with self.subTest(value=value), rejected("Expected a version"):
                version_number(value)

    def test_archive(self) -> None:
        """The tag, integration, translations and original license travel together."""
        files = sources(ROOT)
        data = archive(files, "v1.2.3")
        assert data == archive(dict(reversed(files.items())), "1.2.3")
        with ZipFile(BytesIO(data)) as package:
            assert package.testzip() is None
            assert package.namelist() == sorted(files)
            assert package.read("LICENSE") == files["LICENSE"]
            assert package.read("translations/en.json")
            manifest = json.loads(package.read("manifest.json"))
            assert manifest["domain"] == "ttlock"
            assert manifest["version"] == "1.2.3"
        assert json.loads(files["manifest.json"])["version"] == "v0.0.0"

    def test_fail_closed(self) -> None:
        """Missing mandatory files and tracked extras stop a build."""
        files = sources(ROOT)
        del files["LICENSE"]
        with rejected("LICENSE"):
            archive(files, "1.2.3")
        with (
            patch(
                "build_release.subprocess.check_output",
                return_value=f"{COMPONENT}/.env\0".encode(),
            ),
            rejected("unexpected tracked file"),
        ):
            sources(ROOT)

    def test_metadata(self) -> None:
        """A changed domain, placeholder or asset name must be reviewed."""
        files = sources(ROOT)
        for domain, version in (("other", "v0.0.0"), ("ttlock", "1.2.2")):
            files["manifest.json"] = json.dumps(
                {"domain": domain, "version": version}
            ).encode()
            with rejected("source manifest"):
                archive(files, "1.2.3")
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "hacs.json").write_bytes(
                b'{"filename":"other.zip","zip_release":true}'
            )
            with rejected("HACS"):
                package_release(root, "1.2.3", root / "dist", verify_only=False)
            assert not (root / "dist").exists()

    def test_tampering(self) -> None:
        """Reject a different tag, corrupt asset or incorrect checksum."""
        with TemporaryDirectory() as folder:
            output = Path(folder)
            digest = package_release(ROOT, "1.2.3", output, verify_only=False)
            assert package_release(ROOT, "1.2.3", output, verify_only=True) == digest
            with rejected("does not match"):
                package_release(ROOT, "1.2.4", output, verify_only=True)
            for filename in (ASSET, f"{ASSET}.sha256"):
                file = output / filename
                original = file.read_bytes()
                file.write_bytes(b"tampered")
                with rejected("does not match"):
                    package_release(ROOT, "1.2.3", output, verify_only=True)
                file.write_bytes(original)

    def test_contributor_credit(self) -> None:
        """Give credit once, including upstream authors, excluding bots."""
        notes = "Fix by @jbergler in https://example.org/1\nDoc by @bot[bot] in https://example.org/2"
        body = apply_footer(notes, "Credit")
        assert "Thanks to @jbergler for contributing" in body
        assert apply_footer(body, "Credit") == body


if __name__ == "__main__":
    main()
