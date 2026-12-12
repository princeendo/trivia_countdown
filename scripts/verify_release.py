"""Automated repository readiness and release artifact verification.

Subcommands:
    check-repo        Verify version/lockfile/changelog consistency, local
                      documentation links, and static site build integrity.
    verify-artifacts  Verify SHA-256 checksum manifests, corresponding FFmpeg
                      source archives, and optional GitHub build provenance
                      attestations for a downloaded release or CI directory.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPO_SLUG = "princeendo/trivia_countdown"

SHA256_LINE_RE = re.compile(r"^(?P<digest>[0-9a-fA-F]{64})\s+\*?(?P<filename>.+?)\s*$")
MSIX_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+\.\d+$")
MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")

BINARY_DISTRIBUTION_SUFFIXES = (".dmg", ".exe", ".msix")
SOURCE_ARCHIVE_SUFFIX = "-sources.tar.gz"


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    detail: str


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_checksum_manifest(manifest_path: Path) -> list[tuple[str, str]]:
    """Parse GNU/BSD/PowerShell SHA-256 manifest lines ('<hash>  <file>' or '<hash> *<file>')."""
    entries: list[tuple[str, str]] = []
    for line_no, raw_line in enumerate(
        manifest_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw_line.strip()
        if not line:
            continue
        match = SHA256_LINE_RE.match(line)
        if not match:
            raise ValueError(f"{manifest_path.name}:{line_no}: malformed SHA-256 line: {raw_line!r}")
        digest = match.group("digest").lower()
        filename = match.group("filename")
        # Reject path traversal or absolute paths in checksum manifests.
        candidate = Path(filename)
        if candidate.is_absolute() or ".." in candidate.parts or "\\" in filename or "/" in filename:
            raise ValueError(
                f"{manifest_path.name}:{line_no}: unsafe filename in checksum manifest: {filename!r}"
            )
        entries.append((digest, filename))
    if not entries:
        raise ValueError(f"{manifest_path.name}: checksum manifest is empty")
    return entries


def check_version_metadata(repo_root: Path, expected_tag: str | None = None) -> list[CheckResult]:
    results: list[CheckResult] = []
    pyproject = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    project_version = str(pyproject["project"]["version"])
    store_cfg = pyproject.get("tool", {}).get("trivia-countdown", {}).get("windows-store", {})
    store_app_version = str(store_cfg.get("app-version", ""))
    store_pkg_version = str(store_cfg.get("package-version", ""))

    # 1. Store app-version pairing
    if store_app_version == project_version:
        results.append(
            CheckResult(
                "version.store_app_pairing",
                True,
                f"pyproject.toml app-version ({store_app_version}) matches project version ({project_version})",
            )
        )
    else:
        results.append(
            CheckResult(
                "version.store_app_pairing",
                False,
                f"Mismatch: project.version={project_version!r}, windows-store.app-version={store_app_version!r}",
            )
        )

    # 2. Store MSIX 4-part version format
    if MSIX_VERSION_RE.match(store_pkg_version):
        results.append(
            CheckResult(
                "version.store_package_format",
                True,
                f"MSIX package-version {store_pkg_version} is a valid 4-part version",
            )
        )
    else:
        results.append(
            CheckResult(
                "version.store_package_format",
                False,
                f"Invalid MSIX package-version: {store_pkg_version!r}",
            )
        )

    # 3. uv.lock version match
    lock_path = repo_root / "uv.lock"
    lock_data = tomllib.loads(lock_path.read_text(encoding="utf-8"))
    lock_versions = [
        str(pkg.get("version", ""))
        for pkg in lock_data.get("package", [])
        if pkg.get("name") == pyproject["project"]["name"]
    ]
    if lock_versions == [project_version]:
        results.append(
            CheckResult(
                "version.uv_lock",
                True,
                f"uv.lock matches project version {project_version}",
            )
        )
    else:
        results.append(
            CheckResult(
                "version.uv_lock",
                False,
                f"uv.lock versions {lock_versions!r} do not match pyproject.toml {project_version!r}",
            )
        )

    # 4. CHANGELOG.md contains section for current version
    changelog_text = (repo_root / "CHANGELOG.md").read_text(encoding="utf-8")
    heading_re = re.compile(rf"^##\s+{re.escape(project_version)}\b", re.MULTILINE)
    if heading_re.search(changelog_text):
        results.append(
            CheckResult(
                "version.changelog",
                True,
                f"CHANGELOG.md contains a section for {project_version}",
            )
        )
    else:
        results.append(
            CheckResult(
                "version.changelog",
                False,
                f"CHANGELOG.md is missing a '## {project_version}' heading",
            )
        )

    # 5. Optional tag match
    if expected_tag is not None:
        expected = f"v{project_version}"
        ok = expected_tag == expected
        results.append(
            CheckResult(
                "version.tag_match",
                ok,
                f"Tag {expected_tag} matches {expected}"
                if ok
                else f"Tag {expected_tag!r} does not match expected {expected!r}",
            )
        )

    return results


def _iter_markdown_files(repo_root: Path) -> list[Path]:
    files: list[Path] = []
    for name in ("README.md", "PRIVACY.md", "CHANGELOG.md", "THIRD_PARTY_NOTICES.md"):
        candidate = repo_root / name
        if candidate.is_file():
            files.append(candidate)
    for folder in ("docs", "tasks", "sample_objects"):
        base = repo_root / folder
        if base.is_dir():
            files.extend(sorted(base.rglob("*.md")))
    return files


def check_local_markdown_links(repo_root: Path) -> CheckResult:
    broken: list[str] = []
    checked_count = 0

    for md_path in _iter_markdown_files(repo_root):
        in_fence = False
        for line_no, line in enumerate(md_path.read_text(encoding="utf-8").splitlines(), start=1):
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            # Strip inline code spans before scanning for links.
            cleaned = re.sub(r"`[^`]*`", "", line)
            for match in MARKDOWN_LINK_RE.finditer(cleaned):
                raw_target = match.group(1).strip()
                if (
                    not raw_target
                    or raw_target.startswith("#")
                    or raw_target.startswith("http://")
                    or raw_target.startswith("https://")
                    or raw_target.startswith("mailto:")
                ):
                    continue
                target_path_str = unquote(raw_target.split("#", 1)[0].split("?", 1)[0])
                if not target_path_str:
                    continue
                checked_count += 1
                resolved = (md_path.parent / target_path_str).resolve()
                if not resolved.exists():
                    rel_md = md_path.relative_to(repo_root).as_posix()
                    broken.append(f"{rel_md}:{line_no} -> {raw_target}")

    if broken:
        return CheckResult(
            "docs.local_links",
            False,
            f"{len(broken)} broken local link(s) out of {checked_count}: " + "; ".join(broken[:10]),
        )
    return CheckResult(
        "docs.local_links",
        True,
        f"All {checked_count} local Markdown links resolve to existing files or directories",
    )


def check_static_site(repo_root: Path) -> CheckResult:
    site_dir = repo_root / "site"
    if not site_dir.is_dir():
        return CheckResult("site.build", True, "No site/ directory present (skipped)")

    # Import lazily so verify_release stays self-contained even if called standalone.
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from scripts.build_site import build_site

    manifest_path = site_dir / "releases.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for name, channel in manifest.get("channels", {}).items():
        for key, value in channel.items():
            if isinstance(value, str) and "releases/latest" in value:
                return CheckResult(
                    "site.build",
                    False,
                    f"site/releases.json channel {name}.{key} must not use releases/latest",
                )

    with tempfile.TemporaryDirectory() as tmp:
        build_site(source_dir=site_dir, output_dir=Path(tmp) / "site")

    return CheckResult(
        "site.build",
        True,
        "Static site assembled cleanly and all relative references resolved",
    )


def verify_artifact_directory(
    directory: Path,
    *,
    verify_attestations: bool = False,
    repo_slug: str = DEFAULT_REPO_SLUG,
) -> list[CheckResult]:
    results: list[CheckResult] = []
    if not directory.is_dir():
        return [CheckResult("artifacts.directory", False, f"Directory not found: {directory}")]

    manifests = sorted(
        path
        for path in directory.iterdir()
        if path.is_file()
        and (path.name == "SHA256SUMS" or path.name.endswith("SHA256SUMS.txt"))
    )
    if not manifests:
        return [
            CheckResult(
                "artifacts.manifests",
                False,
                f"No SHA256SUMS or *SHA256SUMS.txt manifest found in {directory}",
            )
        ]

    verified_files: set[str] = set()
    all_entries_ok = True
    for manifest in manifests:
        try:
            entries = parse_checksum_manifest(manifest)
        except ValueError as exc:
            results.append(CheckResult(f"checksum.{manifest.name}", False, str(exc)))
            all_entries_ok = False
            continue

        for expected_digest, filename in entries:
            target = directory / filename
            if not target.is_file():
                results.append(
                    CheckResult(
                        f"checksum.{filename}",
                        False,
                        f"Listed in {manifest.name} but missing from {directory}",
                    )
                )
                all_entries_ok = False
                continue

            actual_digest = sha256_file(target)
            if actual_digest.lower() != expected_digest.lower():
                results.append(
                    CheckResult(
                        f"checksum.{filename}",
                        False,
                        f"SHA-256 mismatch: expected {expected_digest}, got {actual_digest}",
                    )
                )
                all_entries_ok = False
            else:
                verified_files.add(filename)
                results.append(
                    CheckResult(
                        f"checksum.{filename}",
                        True,
                        f"SHA-256 verified ({actual_digest[:12]}...)",
                    )
                )

    # GPL corresponding-source compliance check: any binary distribution must be paired
    # with a verified *-sources.tar.gz archive in the same release set.
    binary_files = sorted(
        name
        for name in verified_files
        if name.lower().endswith(BINARY_DISTRIBUTION_SUFFIXES)
    )
    source_archives = sorted(
        name for name in verified_files if name.endswith(SOURCE_ARCHIVE_SUFFIX)
    )
    if binary_files:
        if source_archives:
            results.append(
                CheckResult(
                    "artifacts.corresponding_source",
                    True,
                    f"Binary package(s) {', '.join(binary_files)} paired with verified source archive(s) {', '.join(source_archives)}",
                )
            )
        else:
            results.append(
                CheckResult(
                    "artifacts.corresponding_source",
                    False,
                    f"Binary package(s) {', '.join(binary_files)} found without a verified *{SOURCE_ARCHIVE_SUFFIX} archive",
                )
            )

    if verify_attestations and all_entries_ok:
        gh_exe = shutil.which("gh")
        if not gh_exe:
            results.append(
                CheckResult(
                    "attestation.gh_cli",
                    False,
                    "GitHub CLI ('gh') not found on PATH for --attestations verification",
                )
            )
        else:
            targets_to_attest = sorted(verified_files) + [m.name for m in manifests]
            for filename in targets_to_attest:
                proc = subprocess.run(
                    [gh_exe, "attestation", "verify", str(directory / filename), "--repo", repo_slug],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if proc.returncode == 0:
                    results.append(
                        CheckResult(
                            f"attestation.{filename}",
                            True,
                            f"GitHub build provenance verified against {repo_slug}",
                        )
                    )
                else:
                    detail = (proc.stderr or proc.stdout).strip() or f"exit code {proc.returncode}"
                    results.append(
                        CheckResult(
                            f"attestation.{filename}",
                            False,
                            f"Attestation failed: {detail}",
                        )
                    )

    return results


def _emit_results(results: list[CheckResult], report_path: Path | None) -> int:
    passed = all(item.passed for item in results)
    for item in results:
        status = "PASS" if item.passed else "FAIL"
        print(f"[{status}] {item.name}: {item.detail}")

    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "passed": passed,
            "summary": {
                "total": len(results),
                "passed": sum(1 for r in results if r.passed),
                "failed": sum(1 for r in results if not r.passed),
            },
            "checks": [asdict(item) for item in results],
        }
        report_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote verification report to {report_path}")

    return 0 if passed else 1


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Automated repository and release artifact verification."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    repo_cmd = sub.add_parser(
        "check-repo",
        help="Verify version/lockfile/changelog consistency, local doc links, and static site.",
    )
    repo_cmd.add_argument(
        "--repo-root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root directory (default: current checkout).",
    )
    repo_cmd.add_argument(
        "--tag",
        default=None,
        help="Optional release tag (e.g. v0.1.1) that must match pyproject.toml version.",
    )
    repo_cmd.add_argument(
        "--report",
        type=Path,
        default=None,
        help="Optional path to write a JSON verification report.",
    )

    art_cmd = sub.add_parser(
        "verify-artifacts",
        help="Verify SHA-256 manifests, corresponding FFmpeg sources, and optional attestations.",
    )
    art_cmd.add_argument(
        "directory",
        type=Path,
        help="Directory containing downloaded release artifacts and SHA256SUMS manifest(s).",
    )
    art_cmd.add_argument(
        "--attestations",
        action="store_true",
        help="Also run 'gh attestation verify' for each verified artifact and checksum manifest.",
    )
    art_cmd.add_argument(
        "--repo",
        default=DEFAULT_REPO_SLUG,
        help=f"GitHub repository slug for attestation checks (default: {DEFAULT_REPO_SLUG}).",
    )
    art_cmd.add_argument(
        "--report",
        type=Path,
        default=None,
        help="Optional path to write a JSON verification report.",
    )

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.command == "check-repo":
        results = check_version_metadata(args.repo_root, expected_tag=args.tag)
        results.append(check_local_markdown_links(args.repo_root))
        results.append(check_static_site(args.repo_root))
        return _emit_results(results, args.report)

    if args.command == "verify-artifacts":
        results = verify_artifact_directory(
            args.directory,
            verify_attestations=args.attestations,
            repo_slug=args.repo,
        )
        return _emit_results(results, args.report)

    return 2


if __name__ == "__main__":
    sys.exit(main())
