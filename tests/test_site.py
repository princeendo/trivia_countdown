"""Tests for the static GitHub Pages product website build and content integrity."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from scripts.build_site import build_site, verify_built_site
from trivia_countdown.lib.trivia import load_trivia

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestStaticSiteBuild(unittest.TestCase):
    def test_build_site_assembles_assets_and_validates_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "site"
            built = build_site(output_dir=out_dir)

            self.assertEqual(built, out_dir)
            self.assertTrue((out_dir / "index.html").is_file())
            self.assertTrue((out_dir / "styles.css").is_file())
            self.assertTrue((out_dir / "app.js").is_file())
            self.assertTrue((out_dir / "releases.json").is_file())
            self.assertTrue((out_dir / ".nojekyll").is_file())
            self.assertTrue((out_dir / "assets" / "app_icon.png").is_file())
            self.assertTrue((out_dir / "assets" / "favicon.png").is_file())
            self.assertTrue((out_dir / "assets" / "trivia-demo.gif").is_file())

            resolved = verify_built_site(out_dir)
            self.assertGreaterEqual(len(resolved), 8)

    def test_bundled_sample_csv_downloads_are_valid_trivia_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "site"
            build_site(output_dir=out_dir)

            expected_counts = {
                "sample_of_5_trivia_questions.csv": 5,
                "trivia_set_001.csv": 23,
                "master_trivia.csv": 919,
            }
            for filename, expected_count in expected_counts.items():
                csv_path = out_dir / "downloads" / filename
                self.assertTrue(csv_path.is_file(), f"Missing sample download: {filename}")
                questions = load_trivia(csv_path)
                self.assertEqual(len(questions), expected_count)

    def test_release_manifest_matches_honest_channel_availability(self) -> None:
        manifest = json.loads((REPO_ROOT / "site" / "releases.json").read_text(encoding="utf-8"))
        channels = manifest["channels"]

        self.assertEqual(channels["macos_dmg"]["status"], "available")
        self.assertIn("releases/download/v0.1.0/", channels["macos_dmg"]["download_url"])
        self.assertNotIn("releases/latest", channels["macos_dmg"]["download_url"])

        store = channels["windows_store"]
        self.assertEqual(store["status"], "available")
        self.assertEqual(store["store_url"], "https://apps.microsoft.com/detail/9PBDS94C8XD0")
        html = (REPO_ROOT / "site/index.html").read_text(encoding="utf-8")
        self.assertGreaterEqual(html.count(f'href="{store["store_url"]}"'), 2)
        self.assertIn(store["store_url"], (REPO_ROOT / "README.md").read_text(encoding="utf-8"))

        self.assertNotEqual(channels["windows_exe"]["status"], "available")
        self.assertIsNone(channels["windows_exe"]["download_url"])

        self.assertNotEqual(channels["macos_homebrew"]["status"], "available")
        self.assertIsNone(channels["macos_homebrew"]["tap"])

    def test_index_html_uses_project_site_safe_relative_paths(self) -> None:
        html = (REPO_ROOT / "site" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn('href="/', html)
        self.assertNotIn('src="/', html)
        self.assertIn('href="./styles.css"', html)
        self.assertIn('src="./app.js"', html)
        self.assertIn('src="./assets/trivia-demo.gif"', html)
        self.assertIn('href="./downloads/sample_of_5_trivia_questions.csv"', html)


if __name__ == "__main__":
    unittest.main()
