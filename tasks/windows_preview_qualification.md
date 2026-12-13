# Windows Preview Qualification

**Installation smoke test passed on 2026-12-13. Publication approval remains pending.**

The maintainer confirmed that the standalone 0.1.1 installer worked in the
Windows 11 Hyper-V guest and closed this test session. Installation required
no elevation. Launch, icons, all three tabs, audio and silent exports, playback,
cancellation, overwrite protection and locked-file recovery worked as reported below.

The maintainer limited this session to installation and basic use. Detailed
DPI testing, version-changing upgrade and uninstall were deferred. Unchecked
items remain unverified. This session covered the standalone EXE only.

Keep the existing published `v0.1.0` release unchanged; use a new project version
and matching tag for the eventual Windows preview.

The selected next app candidate is `0.1.1`. Its independently versioned Store
MSIX is `1.0.1.0`; retain [MSIX-specific results](windows_store_qualification.md)
separately. Neither packaging path is approved by changing the version.

Copy this checklist into a qualification report and retain the completed report
with the release evidence. Do not tick a box without observing its result.
Use a separate live Windows 10 22H2 or Windows 11 x64 system. A separately
installed Hyper-V guest on the development PC qualifies as a separate system.
A pristine account is optional. Do not overwrite an existing installation without the
owner's approval. Never disable SmartScreen or other Windows security controls.

## Hyper-V test procedure

Record the guest build, virtual CPU count, memory, display resolution, session
mode and audio redirection. Download the candidate in the guest browser.
Keep the guest isolated from host development tools and use copies of test
media. Keep the standalone installer and test-signed MSIX results separate.

- Record the scaling reported by Windows in the guest for each DPI check.
  Viewer zoom does not change the guest DPI. Mark inaccessible scales untested.
- Check actual playback with working guest audio. Record limitations of the
  virtual display and audio path. A VM cannot verify physical monitor changes
  or hardware-specific behavior.
- Test an older version followed by the candidate in the same guest. Verify
  file preservation after uninstall before restoring any checkpoint. Save
  reports and screenshots outside the guest before reverting it.

## Candidate Identity

Record before testing:

- Tester and date:
- Windows edition, version, build, and native architecture (`winver`):
- Display resolution and available scaling settings:
- Candidate version and Git commit: `0.1.1` / `5bc6f631cced7302704315ee3687a59e3ac665a1`
- GitHub Actions build URL: https://github.com/princeendo/trivia_countdown/actions/runs/48879251003 (macOS regression: https://github.com/princeendo/trivia_countdown/actions/runs/48879255415)
- Installer filename and SHA-256: `Trivia-Countdown-0.1.1-Windows-x64-Setup.exe` / `5d3355ccbac33697acf19e401cb76c50c6bcdc074d824c3a07ab3263baa45114`
- Corresponding-source filename and SHA-256: `Trivia-Countdown-FFmpeg-9.0.1-Windows-x64-sources.tar.gz` / `5056e3ce320c242d505ea646518589287fe15735acf5172d4089157c362b51cb`
- SHA-256 checksum-file filename: `Trivia-Countdown-0.1.1-Windows-x64-SHA256SUMS.txt`
- Previous installed version (or “none”):

## Artifact and Source Review

- [ ] Download the installer, matching Windows FFmpeg source archive, and
  Windows checksum file from the successful workflow or draft prerelease.
  Download through a browser for the final check so Windows download-security
  behavior is exercised. GitHub's automatic repository source downloads are not
  the FFmpeg corresponding-source archive.
- [x] Verify both SHA-256 entries using the PowerShell instructions in
  [Installation](../docs/01-installation.md#windows-preview-candidates).
- [x] Verify GitHub provenance for **all three files** using
  `gh attestation verify '<filename>' --repo princeendo/trivia_countdown`.
  Record the workflow and commit reported by the verifier.
- [x] Review the archive against
  [the source manifest and rebuild guide](../packaging/FFMPEG_WINDOWS_SOURCE_README.md).
  Confirm the pinned FFmpeg, x264, and zlib trees, actual build script,
  configurations, package/compiler inventory, and license/exception texts.
- [ ] Inspect installed `_internal\licenses\`, `_internal\THIRD_PARTY_NOTICES.md`,
  and `_internal\LICENSE`. Confirm Python, Tcl/Tk, Pillow/native-library,
  PyInstaller, Noto Sans, FFmpeg, x264, zlib, MinGW, and GCC runtime notices.
- [x] The maintainer approved the shared source and license materials on
  2026-12-13. See [Store sign-off](windows_store_qualification.md#approval).
  Desktop binary publication remains separate.

### Local candidate evidence (2026-12-13)

- Downloaded the three Windows installer assets from the private v0.1.1
  draft with GitHub CLI. All matched the retained CI files. PowerShell
  verified both checksum entries. The browser download check remains open.
- Verified all three installer files and all three original Store workflow
  files with GitHub attestations restricted to
  `.github/workflows/windows-installer.yml` and the full candidate commit above.
  The six results and clean checkout log are under
  `build/verification/release-review-20261213/` on the review machine.
- Compared every regular source file in the Store archive against Git archives
  of the three pinned commits with automatic line ending conversion disabled.
  All 10,422 FFmpeg, 270 x264 and 262 zlib files matched. The build script
  matched the candidate exactly and the rebuild guide matched after line ending
  normalization. Confirmed configuration, compiler and package records and
  compared all 13 native license files with the unsigned MSIX.
- A clean local clone at the candidate commit passed frozen sync, compilation,
  CLI help and test discovery (55 passed, 2 skipped). A targeted rerun passed
  the long-path render. The UNC render still needs a writable share.
  The standalone app on
  this machine is still 0.1.0. Candidate installation, human review and
  separate-system qualification remain open.

### Hyper-V browser download and launch (2026-12-13)

The tester reported that Edge flagged the unsigned 0.1.1 installer as
untrusted and required two **Keep** confirmations in the guest. The exact
warning text was not captured. The tester confirmed that the downloaded
installer matched the candidate SHA-256 above and reported no warnings
when launching it. Installation required no administrator prompt.
The tester reported that all icons looked correct and that Main, Advanced
and Questions were visible. The default path and dependency checks remain open.

### Hyper-V rendering (2026-12-13)

The tester confirmed that the AUDIO.MP4 render completed, all five questions
displayed correctly, audio played and no command prompt windows flashed.
The 90-second SILENT.MP4 input has one video stream and no audio stream.
The tester confirmed a 90-second silent export with all five questions,
working answer reveals and transitions, and no overlays at the end. Both
progress bars worked and no console windows flashed during the silent render.

The tester used a copy of the silent export named `Protection Test.mp4`
with AUDIO.MP4 as input. The SHA-256 matched the original after declining
replacement, cancelling overlay generation and cancelling composition.
It changed after a completed overwrite. The app stayed responsive and
the tester found no partial files. Temporary overlay directory cleanup
was not separately confirmed.

With the audio export held open for reading in PowerShell, the tester
attempted to replace it using SILENT.MP4. The app advised closing the
application using the file and retrying. The SHA-256 matched the baseline
after the failed replacement and changed after releasing the lock and
completing the retry. The tester found no partial files.

## Install, Launch, and Render

- [ ] Launch the unsigned installer as a standard user. Record SmartScreen or
  antivirus messages and the decision made after verifying the download.
- [ ] Confirm per-user installation without an administrator prompt; check the
  default install directory and the optional desktop shortcut setting.
- [ ] Inspect the installer icon, Explorer executable icon, Start menu shortcut,
  optional desktop shortcut, and running application's taskbar icon.
- [ ] Open the installed app from its shortcut without system Python, uv,
  FFmpeg, or ffprobe on `PATH`. The packaged app has Main, Advanced, and Questions
  tabs, not the source-only CLI tab.
- [ ] Use file dialogs to choose a source video, the installed
  `Sample Trivia Questions.csv`, and an output path containing spaces and Unicode.
  Supply a video at least 90 seconds long for all five sample questions at defaults,
  or reduce the timing settings for a shorter video.
- [ ] Generate the preview, select another question, and toggle answer reveal.
  Confirm legible regular/bold fonts and correctly highlighted answers.
- [x] Complete a render with source audio and one without audio. Observe the
  two progress bars and confirm no child console windows flash.
- [ ] Play the completed files in a normal Windows video player. Inspect the
  opening delay, question order, answer flashing/reveal, transitions, final
  frames, audio, duration, and readability. A successful FFmpeg decode alone is
  not human playback approval.
- [ ] Cancel during overlay generation and again during video composition.
  Confirm responsiveness, unchanged existing output, and no leftover partial
  MP4s or temporary overlay directories.
- [x] Decline an overwrite prompt and confirm the existing output is unchanged.
  Then accept an overwrite and confirm only successful completion replaces it.
- [x] Lock the output in another program and confirm a useful error, preserved
  original output, and successful retry after closing the other program.

## Display Scaling

At each setting below, restart the app if Windows requests it. Check Main,
Advanced, and Questions; file dialogs; question-table scrolling; preview;
progress; status messages; and Create/Cancel controls. No required control or
message should be clipped or unreachable. Record resolution and screenshots.
If a setting cannot be tested, leave its box empty and record the limitation.

- [ ] 100%
- [ ] 125%
- [ ] 150%
- [ ] 200%

## Upgrade, Uninstall, and Source Workflow

- [ ] Install a newer-version candidate over an older approved candidate. Record
  both versions/hashes, launch and render again, and confirm shortcuts and
  uninstall registration are correct. A same-version reinstall is insufficient.
- [ ] Uninstall through Windows Settings. Confirm app files, shortcuts, and
  uninstall registration are removed, while user videos/CSVs/outputs remain.
- [x] Follow the documented source setup from a fresh checkout with
  `uv sync --frozen`, compilation, test discovery, and CLI help.
- [ ] In the source GUI, copy the CLI command and run it in PowerShell using
  paths with spaces, Unicode, and apostrophes. Confirm successful output and
  newline-delimited redirected progress without terminal escape sequences.

## Publication Approval

- [ ] Windows source and package CI and macOS regression CI passed for the
  candidate commit. Review skips; the local WIN-302 UNC/long-path report must
  qualify the same bundled FFmpeg build.
- [ ] All required checks above passed on the separate system. Attach reports,
  screenshots, hashes, build URLs, and human reviewer/tester sign-off.
- [ ] Reconcile `README.md`, every file under `docs/`, third-party notices, and
  [the Windows task tracker](port_to_windows.md). Do not advertise an installer
  as published before it is actually available.
- [ ] On a **new** matching version tag, inspect the draft prerelease containing
  the installer, Windows sources/checksums, provenance, and accurate unsigned
  preview caveats. A branch workflow run intentionally creates no release.
- [ ] Download the draft assets through a browser and repeat the primary
  install/launch/render/playback workflow against those exact files.
- [ ] Maintainer explicitly approves publication and publishes the prerelease.

Approval, date, exact approved installer hash, and remaining caveats:

**Pending.**
