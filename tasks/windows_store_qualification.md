# Microsoft Store MSIX Qualification

**Status: NOT APPROVED FOR SUBMISSION OR PUBLICATION.** Packaging implementation
is present; its first Windows build, installed-package checks, WACK, source/license
approval, and live-system qualification are pending. App **0.1.1** / Store
package **1.0.1.0** is the selected candidate pair. Do not check an unobserved result.

## Candidate identity and build

- Tester/date and Windows edition/build/native x64 architecture: 2026-12-11, Microsoft Windows 11 Pro `10.0.26300` (64-bit x64) — local dev machine (separate live system still required for final sign-off)
- App version, four-part Store version, commit and CI run URL: `0.1.1` / `1.0.1.0`, commit `5bc6f631cced7302704315ee3687a59e3ac665a1`, [Windows CI run 48879251003](https://github.com/princeendo/trivia_countdown/actions/runs/48879251003) (macOS regression [run 48879255415](https://github.com/princeendo/trivia_countdown/actions/runs/48879255415))
- SDK/MakeAppx version/path, WACK version: CI `C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\makeappx.exe`; local SDK `10.0.26100.0`, WACK `10.0.26100.7705`
- Original unsigned MSIX filename/SHA-256: `Trivia-Countdown-1.0.1.0-Windows-x64.msix` / `35e4940bddec59e2c9c7af65f05e7e92585ea9ddeb2abf8508efcced82df449d`
- Source archive filename/SHA-256 and durable public source URL: `Trivia-Countdown-FFmpeg-9.0.1-Windows-x64-sources.tar.gz` / `5056e3ce320c242d505ea646518589287fe15735acf5172d4089157c362b51cb` (durable public URL will be the published `v0.1.1` GitHub release asset)
- Test-signed copy hash and temporary certificate thumbprint: `32c6a67f930376b6416831fe2509fdd09012f11c9857c01fd1df0af9c65ed308` / temporary cert `7CB24C2F6F0F8042E3C051ED5E0E37FBF88E0344`
- Partner Center product `9PBDS94C8XD0`, submission ID and upload results:

- [ ] Compare current Partner Center Product Identity against the manifest's
  package name, publisher, and display name. A draft submission is confirmed
  by user screenshots; final account-verification status has not been inspected.
- [x] Run the Windows build and retain MakeAppx validation, STORE-002 payload
  inspection, and staged frozen-render reports for the exact candidate.
  (Run `48879251003`, artifacts and reports retained under
  `build/verification/ci-windows-48879251003/`.)
- [x] Download the Store artifact, verify both MSIX checksum entries, and verify
  GitHub provenance for MSIX, sources, and the MSIX checksum file.
  (Verified on 2026-12-11 with `gh attestation verify` constrained to
  `princeendo/trivia_countdown/.github/workflows/windows-installer.yml`.)
- [ ] Review installed licenses and the matching native source archive; retain
  the human source/license approval required by the shared
  [Windows qualification](windows_preview_qualification.md#artifact-and-source-review).
- [ ] Publish and verify durable public source/build-instruction links for this
  exact Store version before it is distributed. Record retention for old versions.

## Installed MSIX checks

Follow [the local test procedure](../docs/06-building-and-releasing.md#local-msix-installation-and-verification)
on Windows 10 22H2 or Windows 11 x64. A staged EXE launch is not an MSIX install.

- [x] Install the separately test-signed package for a standard user. Record any
  required administrator action for the temporary certificate trust.
  (Installed `ColinWhite.TriviaCountdown_1.0.1.0_x64__p8apkydb9kfmt` via
  `Add-AppxPackage` as standard user after importing temporary cert
  `7CB24C2F6F0F8042E3C051ED5E0E37FBF88E0344` into `Cert:\LocalMachine\TrustedPeople`
  in an elevated PowerShell window.)
- [x] Run `scripts\verify_windows_msix.ps1` in Windows PowerShell 5.1. Retain
  STORE-003 and WIN-405 reports proving the installed identity and bundled
  preview, silent/audio rendering, dimensions/duration/codecs, and full decoding.
  (Passed on 2026-12-11: `build/verification/STORE-003-20261211-172852-047ae78c03b8466db9d28fac3f8f25fd.json`
  and `build/verification/WIN-405-20261211-172853-229bec298f424da1b80a5c7b0e58afe2.json`.)
- [ ] Launch normally from Start; inspect Explorer/Start/taskbar icons and
  confirm no child console flashes during preview or render.
  (2026-12-11: normal Start menu launch verified working on local Windows 11 Pro;
  full icon and no-console-flash inspection during preview/render still to record.)
- [ ] Use **Save sample CSV...** to save and select a copy in Documents, including
  paths with spaces/Unicode/apostrophes. Edit the copy and reload it. Cancel an
  export and decline an overwrite; confirm existing files/selection are preserved.
- [ ] Choose real user videos, CSVs, output, and retained-overlay folders with
  dialogs. Confirm protected install files remain unchanged and temporary
  previews/overlays/partial renders are cleaned up outside the installation.
- [ ] Render with and without audio, inspect playback, question/answer effects,
  duration, readability, final frames, and sound in a normal Windows player.
- [ ] Exercise cancellation in both phases, overwrite decline/success, and a
  locked-output failure/retry. Preserve the previous output on failure/cancel.
- [ ] Check Main/Advanced/Questions, dialogs, progress, previews, and sample
  export at 100%, 125%, 150%, and 200% DPI; retain screenshots/results.
- [ ] Install a higher four-part version over an older candidate, then launch
  and render. Record both hashes/versions; a same-version reinstall is insufficient.
- [ ] Uninstall via Settings and confirm user videos/CSVs/outputs/retained
  overlays survive. Remove only the temporary test certificates and test copies.
- [ ] Retain separate-live-system results/sign-off and shared source/license
  approval; [the existing Windows environment blocker](port_to_windows.md#blocker-register)
  still applies. EXE-specific installer steps do not replace these MSIX checks.

## Certification and Store installation

- [x] Run applicable Windows App Certification Kit checks on the installed/test
  package. Retain full results and explanations/resolutions for reported failures.
  (Ran WACK `10.0.26100.7705` on 2026-12-11 against the test-signed `1.0.1.0` MSIX;
  report saved at `build/verification/WACK-1.0.1.0-report.xml`. Overall result:
  `WARNING` — 22/24 tests `PASS`; Test 88 `Blocked executables` reported static
  substring matches (`cmd`/`reg`/`csi`/`cdb`/`bash`) in Python/Tcl/CRT/FFmpeg
  binaries and `.tcl` scripts plus `CreateProcessW`/`ShellExecuteW` imports
  expected for a `runFullTrust` Python desktop app launching bundled FFmpeg;
  Test 92 `DPIAwarenessValidation` reported `WARNING` because the PyInstaller
  executable does not declare `PerMonitorV2` DPI awareness.)
- [ ] Complete free pricing/markets, properties/category, age-rating answers,
  description/screenshots/assets, privacy/support and source/license materials.
  Explain `runFullTrust`: this is the existing medium-integrity desktop GUI with
  bundled FFmpeg subprocesses, not an elevated application or AppContainer app.
- [ ] Confirm account verification/submission eligibility in Partner Center.
- [ ] Upload the **original CI MSIX** to the draft, record package validation
  results and exact artifact/source identities, then obtain maintainer approval
  before submitting for certification. Local test signing changes the file hash.
- [ ] Record certification outcome separately from successful upload. Resolve
  feedback, obtain publication approval, and record the public listing URL.
- [ ] Install the actual Store-signed release and repeat Start launch, sample
  export, preview/render/playback; test a later Store update when available.

Approval, date, approved hashes, public source URL, and remaining caveats:

**Pending.**
