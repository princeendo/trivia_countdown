# Limitations, Privacy, and Support

## Current Limitations

- The downloadable app supports Apple Silicon Macs running macOS 14 or later. A Windows x64 installer preview is under qualification for Windows 10 22H2 and Windows 11; it is not yet a published download.
- The Microsoft Store submission for Windows x64 passed certification. Publication awaits maintainer authorization. [FFmpeg sources, license texts and rebuild instructions for Store package 1.0.1.0](https://github.com/princeendo/trivia_countdown/releases/tag/store-source-1.0.1.0) are public. See the [Store qualification checklist](../tasks/windows_store_qualification.md).
- The Windows candidate bundles source-built FFmpeg/x264/zlib. Its built-in input codecs remain enabled, but optional external decoders such as libaom/libdav1d for AV1 are not included. Source users can use a different FFmpeg installation when an unsupported input codec is needed.
- The current downloadable preview is ad-hoc signed, but is not signed with an Apple Developer ID or notarized, so macOS may require its per-app **Open Anyway** override on first launch.
- Typography and the lower-screen panel layout are fixed. Panel colors can be selected from five curated themes (`classic`, `midnight`, `emerald`, `crimson`, `light`) via `--theme` or the GUI **Advanced** tab, but arbitrary custom colors are not yet supported.
- The layout is intended primarily for landscape video. Portrait and unusual aspect ratios may not produce an ideal composition.
- Text fitting is automatic, but very long wording may become too small for comfortable viewing.
- One source video and one trivia CSV are processed per command.
- The GUI provides static frame-and-overlay previews and a read-only question inspector; it does not provide video playback, a timeline editor, or CSV editing.
- The Questions tab creates widgets for at most 25 rows per page. CSV data is still loaded and validated in memory, so exceptionally large input files can still consume significant memory.

## Privacy

The application performs trivia rendering and video composition on your computer and contains no upload or telemetry functionality. The downloadable app bundles its runtime dependencies and does not contact Homebrew or Python package registries. Source installation and release builds may contact those services and upstream source repositories. FFmpeg may copy supported source metadata into the generated video, so review the source file's metadata if that matters for your privacy.

Read the full [Privacy Policy](../PRIVACY.md).

## Responsible Use

You are responsible for having permission to use and distribute the source video, audio, trivia questions, and any other input content. The project's software license does not grant rights to third-party media.

Do not share private videos or trivia files when requesting help unless you are comfortable making them available to repository maintainers.

## Support Information

When asking the project maintainer or community for help, open a report on the project's [GitHub Issues page](https://github.com/princeendo/trivia_countdown/issues) and provide:

- Whether you installed the GitHub DMG, are testing a Windows installer candidate, or launched `make_trivia_countdown_gui.py` from source
- For MSIX candidates, the app version and four-part package version, installation method, and deployment/verification report; distinguish a local test-signed copy from a Store installation
- The complete error message
- Your operating system version/build
- Your processor architecture (Apple Silicon/Intel on Mac, native x64 on Windows)
- The release version or candidate filename, and whether its SHA-256 checksum and provenance passed
- For source installations only, the output of `uv --version` and `ffmpeg -version`

Start with the [Troubleshooting Guide](04-troubleshooting.md), which covers the most common setup, input, and rendering problems.

## License

Trivia Countdown is available under the [MIT License](../LICENSE). The license applies to this project's software and documentation, not to videos or other content processed with it.

The downloadable app contains FFmpeg and ffprobe executables built with x264 support and distributed under the GNU General Public License. Their notices and the location of exact corresponding source code are documented in [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md).

---

[Previous: Troubleshooting](04-troubleshooting.md) | [Back to README](../README.md)
