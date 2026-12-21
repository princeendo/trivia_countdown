# Changelog

## Unreleased (0.2.0 preparation)

- Copy source audio unchanged when its format fits in MP4 (such as AAC, MP3 or
  Opus) instead of re-encoding it. `--reencode-audio`, the GUI **Advanced** tab
  **Always re-encode audio as AAC** checkbox, and the `reencode_audio` preset key
  restore AAC encoding.
- Fix long renders whose audio could stop partway while the video continued
  (seen at 2h06m of a 4.5-hour 4K render). Audio is now encoded in a separate
  quick pass and copied into the video pass, and a render whose output audio
  ends early fails with ffmpeg's log instead of being saved.
- Add a static GitHub Pages product website under `site/` with local build and
  preview (`scripts/build_site.py`), interactive overlay preview, sample CSV
  downloads, and deployment workflow (`.github/workflows/pages.yml`).
- Add automated repository and release-artifact verification
  (`scripts/verify_release.py`) and integrate it into CI workflows.
- Add `--dry-run` to `make_trivia_countdown.py` to validate inputs and inspect
  video capacity without rendering.
- Add standalone CSV validation (`python -m trivia_countdown.check_csv`) with
  optional `--summary` and `--json` diagnostics.
- Add live search filtering to the paginated GUI **Questions** tab while keeping
  native widget usage bounded to 25 rows per page.
- Show live video question-capacity feedback (including overflow warnings when
  previewing a question beyond the video length) directly in the GUI **Main**
  tab preview caption.
- Add `--max-questions` (CLI) and **Max questions (optional)** (GUI **Advanced**
  tab) to cap how many questions are rendered even when the video has room for
  more.
- Add portable JSON settings presets: **Save Preset...** and **Load Preset...**
  on the GUI **Advanced** tab, and `--preset PATH` on the command line (with
  explicit CLI flags overriding preset values).
- Add optional `topic` and `difficulty` CSV filtering (`--topic`,
  `--min-difficulty`, `--max-difficulty` in CLI and under **Question Order** in
  the GUI **Advanced** tab, and saved in JSON presets).
- Add five curated overlay color themes (`classic`, `midnight`, `emerald`,
  `crimson`, `light`) selectable via `--theme`, the GUI **Advanced** tab (with
  live preview updates), and JSON presets, plus an interactive theme picker on
  the product website.
- Add **Save Preview PNG...** on the GUI **Main** tab to export the full-size
  composited preview frame.

## 0.1.1 — Unreleased candidate

- Add Windows x64 desktop packaging with bundled source-built FFmpeg/ffprobe,
  fonts, sample questions, license/source materials, and package verification.
- Add Microsoft Store MSIX packaging and CI artifact generation with the
  reserved Trivia Countdown identity. Store package version `1.0.1.0` is
  tracked independently from the app version.
- Add **Save sample CSV...** to the packaged Windows GUI so sample questions
  can be saved and edited outside the protected installation directory.
- Paginate the Questions tab and display native file-dialog path separators.
- Improve Windows path, subprocess, cancellation, and output-replacement handling.

Windows installation qualification, source/license approvals, MSIX certification,
and Store publication remain pending. This entry does not announce a download.
