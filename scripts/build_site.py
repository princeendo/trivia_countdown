"""Build and optionally serve the static GitHub Pages product website."""

from __future__ import annotations

import argparse
from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE_DIR = REPO_ROOT / "site"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "build" / "site"

SHARED_ASSETS: tuple[tuple[Path, str], ...] = (
    (REPO_ROOT / "assets" / "app_icon.png", "assets/app_icon.png"),
    (REPO_ROOT / "assets" / "trivia-demo.gif", "assets/trivia-demo.gif"),
    (
        REPO_ROOT / "sample_objects" / "sample_of_5_trivia_questions.csv",
        "downloads/sample_of_5_trivia_questions.csv",
    ),
    (
        REPO_ROOT / "sample_objects" / "sets" / "trivia_set_001.csv",
        "downloads/trivia_set_001.csv",
    ),
    (
        REPO_ROOT / "sample_objects" / "master_trivia.csv",
        "downloads/master_trivia.csv",
    ),
)


class _RelativeAssetParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.relative_paths: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name in ("href", "src") and value and value.startswith("./"):
                clean = value.split("#", 1)[0].split("?", 1)[0]
                if clean:
                    self.relative_paths.append(clean)


def _write_favicon(icon_source: Path, favicon_dest: Path) -> None:
    favicon_dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image
    except ImportError:
        shutil.copy2(icon_source, favicon_dest)
        return

    with Image.open(icon_source) as image:
        resized = image.convert("RGBA").resize((64, 64), Image.Resampling.LANCZOS)
        resized.save(favicon_dest, format="PNG")


def verify_built_site(output_dir: Path) -> list[Path]:
    """Validate that required files exist and all relative HTML references resolve."""
    index_path = output_dir / "index.html"
    if not index_path.is_file():
        raise FileNotFoundError(f"Missing built index page: {index_path}")

    releases_path = output_dir / "releases.json"
    if not releases_path.is_file():
        raise FileNotFoundError(f"Missing release manifest: {releases_path}")
    json.loads(releases_path.read_text(encoding="utf-8"))

    parser = _RelativeAssetParser()
    parser.feed(index_path.read_text(encoding="utf-8"))

    missing: list[str] = []
    resolved: list[Path] = []
    for rel in parser.relative_paths:
        target = (output_dir / rel).resolve()
        if not target.is_file():
            missing.append(rel)
        else:
            resolved.append(target)

    if missing:
        raise FileNotFoundError(
            "Built site has unresolved relative references: " + ", ".join(sorted(set(missing)))
        )

    return resolved


def build_site(
    source_dir: Path = DEFAULT_SOURCE_DIR,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> Path:
    """Assemble the static website into output_dir without duplicating large repo assets in Git."""
    if not source_dir.is_dir():
        raise FileNotFoundError(f"Site source directory not found: {source_dir}")

    if output_dir.exists():
        shutil.rmtree(output_dir)
    shutil.copytree(source_dir, output_dir)

    for src, rel_dest in SHARED_ASSETS:
        if not src.is_file():
            raise FileNotFoundError(f"Required shared asset not found: {src}")
        dest = output_dir / rel_dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)

    _write_favicon(REPO_ROOT / "assets" / "app_icon.png", output_dir / "assets" / "favicon.png")
    verify_built_site(output_dir)
    return output_dir


def serve_site(output_dir: Path, host: str, port: int) -> None:
    handler = partial(SimpleHTTPRequestHandler, directory=str(output_dir))
    with ThreadingHTTPServer((host, port), handler) as server:
        actual_host, actual_port = server.server_address[:2]
        print(f"Serving {output_dir} at http://{actual_host}:{actual_port}/ (Ctrl+C to stop)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped local preview server.")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the Trivia Countdown static website into build/site/."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE_DIR,
        help="Static site source directory (default: site/).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Destination directory for assembled site (default: build/site/).",
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Start a local HTTP server after building.",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host interface for --serve (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port for --serve (default: 8000).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    output_dir = build_site(source_dir=args.source, output_dir=args.output)
    print(f"Built static site in {output_dir}")
    if args.serve:
        serve_site(output_dir, args.host, args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
