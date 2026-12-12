"""Unit tests for scripts/verify_release.py."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import tomllib
import unittest

from scripts.verify_release import (
    REPO_ROOT,
    check_local_markdown_links,
    check_version_metadata,
    main,
    parse_checksum_manifest,
    sha256_file,
    verify_artifact_directory,
)


class TestVerifyRelease(unittest.TestCase):
    def test_current_repository_passes_check_repo(self) -> None:
        pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        version = pyproject["project"]["version"]

        with tempfile.TemporaryDirectory() as tmp:
            report_path = Path(tmp) / "repo-report.json"
            exit_code = main(
                [
                    "check-repo",
                    "--tag",
                    f"v{version}",
                    "--report",
                    str(report_path),
                ]
            )
            self.assertEqual(exit_code, 0)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertTrue(report["passed"])
            self.assertEqual(report["summary"]["failed"], 0)
            self.assertGreaterEqual(report["summary"]["total"], 6)

    def test_tag_mismatch_fails_version_check(self) -> None:
        results = check_version_metadata(REPO_ROOT, expected_tag="v99.99.99")
        tag_checks = [r for r in results if r.name == "version.tag_match"]
        self.assertEqual(len(tag_checks), 1)
        self.assertFalse(tag_checks[0].passed)

    def test_parse_checksum_manifest_supports_macos_and_windows_formats(self) -> None:
        digest_a = "a" * 64
        digest_b = "b" * 64
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "SHA256SUMS"
            manifest.write_text(
                f"{digest_a}  Trivia-Countdown-0.1.1-macOS-arm64.dmg\n"
                f"{digest_b} *Trivia-Countdown-0.1.1-Windows-x64-Setup.exe\n",
                encoding="utf-8",
            )
            entries = parse_checksum_manifest(manifest)
            self.assertEqual(
                entries,
                [
                    (digest_a, "Trivia-Countdown-0.1.1-macOS-arm64.dmg"),
                    (digest_b, "Trivia-Countdown-0.1.1-Windows-x64-Setup.exe"),
                ],
            )

    def test_parse_checksum_manifest_rejects_path_traversal(self) -> None:
        digest = "c" * 64
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "SHA256SUMS"
            manifest.write_text(f"{digest}  ../outside.dmg\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                parse_checksum_manifest(manifest)

    def test_verify_artifacts_passes_with_binary_and_corresponding_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "Trivia-Countdown-0.1.1-Windows-x64-Setup.exe"
            src = root / "Trivia-Countdown-FFmpeg-9.0.1-Windows-x64-sources.tar.gz"
            exe.write_bytes(b"fake-installer-binary")
            src.write_bytes(b"fake-ffmpeg-sources")

            manifest = root / "Trivia-Countdown-0.1.1-Windows-x64-SHA256SUMS.txt"
            manifest.write_text(
                f"{sha256_file(exe)} *{exe.name}\n"
                f"{sha256_file(src)} *{src.name}\n",
                encoding="utf-8",
            )

            results = verify_artifact_directory(root)
            self.assertTrue(all(r.passed for r in results), results)
            self.assertTrue(any(r.name == "artifacts.corresponding_source" for r in results))

    def test_verify_artifacts_fails_without_corresponding_source_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dmg = root / "Trivia-Countdown-0.1.1-macOS-arm64.dmg"
            dmg.write_bytes(b"fake-dmg-binary")

            manifest = root / "SHA256SUMS"
            manifest.write_text(f"{sha256_file(dmg)}  {dmg.name}\n", encoding="utf-8")

            results = verify_artifact_directory(root)
            source_checks = [r for r in results if r.name == "artifacts.corresponding_source"]
            self.assertEqual(len(source_checks), 1)
            self.assertFalse(source_checks[0].passed)

    def test_verify_artifacts_detects_checksum_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "Trivia-Countdown-0.1.1-Windows-x64-Setup.exe"
            src = root / "Trivia-Countdown-FFmpeg-9.0.1-Windows-x64-sources.tar.gz"
            exe.write_bytes(b"original")
            src.write_bytes(b"sources")

            manifest = root / "Trivia-Countdown-0.1.1-Windows-x64-SHA256SUMS.txt"
            manifest.write_text(
                f"{'0' * 64} *{exe.name}\n"
                f"{sha256_file(src)} *{src.name}\n",
                encoding="utf-8",
            )

            results = verify_artifact_directory(root)
            failed = [r for r in results if not r.passed]
            self.assertTrue(any(r.name == f"checksum.{exe.name}" for r in failed))

    def test_check_local_markdown_links_catches_broken_and_ignores_code_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "docs" / "real.md").write_text("# Real\n", encoding="utf-8")
            (root / "README.md").write_text(
                "# Test\n"
                "[ok](docs/real.md)\n"
                "[external](https://example.com/missing)\n"
                "```md\n"
                "[ignored](docs/does-not-exist.md)\n"
                "```\n"
                "[broken](docs/missing.md)\n",
                encoding="utf-8",
            )

            result = check_local_markdown_links(root)
            self.assertFalse(result.passed)
            self.assertIn("docs/missing.md", result.detail)
            self.assertNotIn("does-not-exist.md", result.detail)


if __name__ == "__main__":
    unittest.main()
