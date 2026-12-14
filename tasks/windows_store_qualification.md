# Microsoft Store MSIX Qualification

**Status: PUBLISHED. STORE INSTALLATION VERIFIED.**
The Windows CI build and local automated installed-package checks passed.
WACK reported an optional failure and a DPI warning. Submission 1 was published manually.
The maintainer approved the source and accepted the limited installation tests.
The maintainer authorized Store publication. See [Approval](#approval).
The selected candidate is app **0.1.1** with Store package **1.0.1.0**. Do not check an unobserved result.

## Candidate identity and build

- Tester/date and Windows edition/build/native x64 architecture: 2026-12-11, Microsoft Windows 11 Pro `10.0.26300` (64-bit x64) — local dev machine (test-signed MSIX)
- App version, four-part Store version, commit and CI run URL: `0.1.1` / `1.0.1.0`, commit `5bc6f631cced7302704315ee3687a59e3ac665a1`, [Windows CI run 48879251003](https://github.com/princeendo/trivia_countdown/actions/runs/48879251003) (macOS regression [run 48879255415](https://github.com/princeendo/trivia_countdown/actions/runs/48879255415))
- SDK/MakeAppx version/path, WACK version: CI `C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\makeappx.exe`; local SDK `10.0.26100.0`, WACK `10.0.26100.7705`
- Original unsigned MSIX filename/SHA-256: `Trivia-Countdown-1.0.1.0-Windows-x64.msix` / `35e4940bddec59e2c9c7af65f05e7e92585ea9ddeb2abf8508efcced82df449d`
- Original CI archive and SHA-256: `Trivia-Countdown-FFmpeg-9.0.1-Windows-x64-sources.tar.gz` / `5056e3ce320c242d505ea646518589287fe15735acf5172d4089157c362b51cb`
- Published [Store sources and checksum](https://github.com/princeendo/trivia_countdown/releases/tag/store-source-1.0.1.0) with archive at
  `https://github.com/princeendo/trivia_countdown/releases/download/store-source-1.0.1.0/Trivia-Countdown-Store-1.0.1.0-FFmpeg-9.0.1-Windows-x64-sources.tar.gz`.
  Keep this asset and `Store-1.0.1.0-SHA256SUMS.txt` available across future releases.
  Both assets were verified anonymously on 2026-12-13.
- Test-signed copy hash and temporary certificate thumbprint: `32c6a67f930376b6416831fe2509fdd09012f11c9857c01fd1df0af9c65ed308` / temporary cert `7CB24C2F6F0F8042E3C051ED5E0E37FBF88E0344`
- Partner Center product `9PBDS94C8XD0`, Submission 1 ID `1152921505702164943`

- [x] Compared Partner Center Product Identity with the original CI MSIX manifest
  on 2026-12-11. Package name `ColinWhite.TriviaCountdown`, publisher
  `CN=49A512EA-D5D6-441A-8499-B44017F81C7D` and publisher display name
  `Colin White` matched.
- [x] Run the Windows build and retain MakeAppx validation, STORE-002 payload
  inspection, and staged frozen-render reports for the exact candidate.
  (Run `48879251003`, artifacts and reports retained under
  `build/verification/ci-windows-48879251003/`.)
- [x] Download the Store artifact, verify both MSIX checksum entries, and verify
  GitHub provenance for MSIX, sources, and the MSIX checksum file.
  (Verified on 2026-12-11 with `gh attestation verify` constrained to
  `princeendo/trivia_countdown/.github/workflows/windows-installer.yml`.)
- [x] Review installed licenses and the matching native source archive; retain
  the human source/license approval required by the shared
  [Windows qualification](windows_preview_qualification.md#artifact-and-source-review).
- [x] Checked the three CI checksum manifests and verified original artifact
  attestations against commit `5bc6f63` and the respective platform workflows.
  The archive includes FFmpeg, x264, zlib, configuration, compiler records and
  build instructions. All 13 Windows native license files matched the MSIX.
  The Store-specific archive downloaded from the draft matched the CI hash above.
- [x] On 2026-12-12, compared all 21 installed license and notice files with
  the unsigned MSIX. All matched byte for byte. The bundled FFmpeg, x264 and
  zlib license texts matched the archive originals. Its README matched the
  repository rebuild guide. Both candidate hashes above and the Store draft
  checksum entry matched. Human approval remains open.
- [x] On 2026-12-12, downloaded both Store assets again from the private
  GitHub draft. The [source verifier](../docs/06-building-and-releasing.md)
  passed locally against the original unsigned MSIX. Anonymous access to
  the checksum returned HTTP 404 while the release was a draft. Repeat
  with `--source-only` after independent publication and retain the public result.
- [x] On 2026-12-13, freshly downloaded the versioned archive and checksum
  from the private v0.1.1 draft. Both passed the local source verifier against
  the original MSIX. All 22 license and notice files including the app LICENSE
  in the test installation matched the unsigned package. See the
  [source comparison](windows_preview_qualification.md#local-candidate-evidence-2026-12-13).
- [x] Publish and verify durable public source/build-instruction links for this
  exact Store version before it is distributed. Record retention for old versions.

## Installed MSIX checks

For a separate Hyper-V installation, follow the [guest test procedure](windows_preview_qualification.md#hyper-v-test-procedure).
Keep the test-signed installation separate from the later Store-signed test.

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
- [x] Use **Save sample CSV...** to save and select a copy in Documents, including
  paths with spaces/Unicode/apostrophes. Edit the copy and reload it. Cancel an
  export and decline an overwrite; confirm existing files/selection are preserved.
- [ ] Choose real user videos, CSVs, output, and retained-overlay folders with
  dialogs. Confirm protected install files remain unchanged and temporary
  previews/overlays/partial renders are cleaned up outside the installation.
- [x] Render with and without audio, inspect playback, question/answer effects,
  duration, readability, final frames, and sound in a normal Windows player.
- [x] Exercise cancellation in both phases, overwrite decline/success, and a
  locked-output failure/retry. Preserve the previous output on failure/cancel.
- [ ] Check Main/Advanced/Questions, dialogs, progress, previews, and sample
  export at 100%, 125%, 150%, and 200% DPI; retain screenshots/results.
- [ ] Install a higher four-part version over an older candidate, then launch
  and render. Record both hashes/versions; a same-version reinstall is insufficient.
- [ ] Uninstall via Settings and confirm user videos/CSVs/outputs/retained
  overlays survive. Remove only the temporary test certificates and test copies.
- [x] Record the [guest EXE results](windows_preview_qualification.md) and
  scoped maintainer acceptance below. No guest MSIX test is claimed.

## Local verification and reviewer handoff (2026-12-11)

**Keep publication on hold.** These checks cover the locally test-signed MSIX.
The standalone installer and Store-signed build require separate testing.

### Installed app and playback

- On 2026-12-12, `Get-StartApps` showed two entries named Trivia Countdown.
  The standalone launcher and MSIX have different AppIDs. Use the
  [identification steps](../docs/04-troubleshooting.md#two-trivia-countdown-entries-in-windows-start)
  before recording results. The submitted package predates the title change.

- Windows PowerShell 5.1 installed checks passed again. See
  `build/verification/STORE-003-20261211-225451-ed4cce9e0b0142ab9e62b260460caa9d.json`
  and `WIN-405-20261211-225452-71a31a4abb864255bf31ab0ff46b3bfe.json` in that folder.
  The suite passed 56 tests including the long-path case. Only the unconfigured
  UNC share test was skipped (`store-tests.txt`).
- Saved a sample in Documents using spaces, an apostrophe and é. Cancelled
  another export and declined overwrite. The sample hash still matched.
  Edited and reloaded the first question. Preview and Questions showed the edit.
- VLC displayed readable questions in both generated 1280×720 exports.
  The 85-second H.264/AAC video played the test tone. The 35-second H.264
  video had no audio stream. Sampled decoded frames showed the answer flash,
  transition and clear ending frames. See `qa-frames-1010.png`,
  `qa-answer-1010.png` and `qa-silent-1010.png` under `build/verification/`.
  The Advanced folder picker retained two valid 1280×720 PNGs. Real user
  footage and the full scaling matrix remain open.
- Declined MP4 replacement, cancelled at 7% overlay generation and 12%
  composition, then tested a Windows read lock. The app explained how to
  close the file and retry. No partial MP4 remained. SHA-256 after cancellation
  and locked failure matched the original
  `89feb76083885ad7ab11d5db24e6ea6ed11a32029a95530d0f097b59d08daf13`.
  After unlocking, the retry replaced the output successfully in 20.8 seconds.

### Additional checks on 2026-12-12

- Anonymous requests to the [privacy policy](https://github.com/princeendo/trivia_countdown/blob/master/PRIVACY.md),
  [support page](https://github.com/princeendo/trivia_countdown/issues) and
  [rebuild guide](https://github.com/princeendo/trivia_countdown/blob/master/packaging/FFMPEG_WINDOWS_SOURCE_README.md)
  returned HTTP 200. Both published documents matched the checkout line for
  line. These checks cover the listing draft URLs. The source archive still
  needs its own public download check.
- On the development branch, 63 of 64 tests passed when the long-path root
  was configured. The UNC test was skipped because no writable share was
  configured. See `build/verification/current-path-suite.log`.
- The source runner received Windows error 5 launching media tools directly
  from WindowsApps. Repeated the long-path render using temporary copies from
  the hash-verified original CI MSIX. Both executables matched the installed
  files byte for byte and the render passed with a directory longer than 270
  characters. This tests the media binaries outside package activation.
  Full WIN-302 qualification and installed GUI path checks remain separate.

### Technical source review for human sign-off

- All 1,033 installed app files matched the CI MSIX before and after testing.
  Root `StoreBuild.json` identifies the original source archive and its hash.
  Compared archived regular files with Git exports of the three revisions
  from `SOURCES.txt` using `core.autocrlf=false` to avoid local text conversion.
  FFmpeg 10,422, x264 270 and zlib 262 files matched with zero differences.
  See `store-source-git-1.0.1.0.txt` and `store-post-test-1010.txt`.
- Both installed media binaries contain the archived configuration string.
  The build enables GPL, static x264 and zlib and disables autodetection.
  The archived build script and README match the repository after newline
  normalization. Bundled FFmpeg and x264 GPLv2 texts and the zlib license
  matched upstream source copies. The 13 native license files also cover
  GCC runtime, MinGW headers/runtime and the build script. The app includes
  notices and Python, Tcl/Tk, Pillow, PyInstaller and Noto Sans license files.
- The 41 Test 88 messages are static findings. The video code launches
  bundled tools with argument lists. The report does not demonstrate that
  each flagged executable name ran. Test 92 still warrants live scaling checks.
- Human reviewer should confirm source and license coverage for the exact
  hashes above, review the [rebuild guide](../packaging/FFMPEG_WINDOWS_SOURCE_README.md),
  and record approval below. No independent rebuild or legal sign-off was
  performed. The private draft still needs a verified public source link.

## Certification and Store installation

- [x] Run applicable Windows App Certification Kit checks on the installed/test
  package. Retain full results and explanations/resolutions for reported failures.
  (Ran WACK `10.0.26100.7705` on 2026-12-11 against the test-signed `1.0.1.0` MSIX;
  report saved at `build/verification/WACK-1.0.1.0-report.xml`. Overall result:
  `WARNING` — 22/24 tests `PASS`; optional Test 88 `Blocked executables` returned `FAIL` for static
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
- [x] Uploaded the original unsigned CI MSIX identified above on 2026-12-11.
  Partner Center recognized version `1.0.1.0`, x64, Windows Desktop. Package
  validation warned that `runFullTrust` requires approval. Saved Packages and
  verified **Complete** on the overview while Submission 1 remained **In draft**.
- [x] Saved the runFullTrust explanation and manual hold. Partner Center marked
  Properties and Store listings complete. The maintainer submitted Submission 1
  before the planned qualification sequence was complete.
- [x] On 2026-12-13, [Partner Center](https://partner.microsoft.com/en-us/dashboard/products/9PBDS94C8XD0/overview)
  confirmed that Submission 1 passed certification and showed **Ready to publish**.
  Publishing requires a manual action.
- [x] Rechecked on 2026-12-13. The local Store source verifier passed against
  the original CI MSIX. The archive hash matched the Store asset digest in the
  private v0.1.1 draft. The anonymous checksum request still returned HTTP 404.
- [x] Verified the independent public source release and recorded source
  and installation sign-off. The desktop draft remains private.
- [x] Obtain publication approval and record the verified public listing URL.
- [x] Install the Store-signed release and check launch via Store Open, sample
  export, preview, rendering and visual playback.
- [ ] Check Start activation and upgrades when a later Store version ships.

## If certification requests clarification

Retain the exact report and policy ID with the submission ID above. Respond
only to the reported issue. For a capability question, the following details
describe the submitted package.

> Trivia Countdown is a desktop video editor. The GUI runs as the signed-in
> user and launches bundled ffprobe to read media properties and FFmpeg to
> extract preview frames and render the selected MP4. It uses runFullTrust
> for these desktop processes. Its executable requests asInvoker privileges.
> To reproduce, export the sample questions, choose a local video and the
> exported CSV, preview a question, and create a video in a writable folder.

For Test 88, use the [file inventory and launch review](windows_store_test_88.md)
with the original WACK entries. For Test 92, inspection on
2026-12-12 confirmed the installed EXE declares only `longPathAware` in
`windowsSettings`. The Windows spec supplies no custom manifest. For a future
build, test PerMonitorV2 with Tk on mixed-scale monitors before enabling it.
Move the open window between displays and check text, dialogs, preview bounds
and button access at the scales above. Repeat WACK on any changed package.

### Separate development experiment (2026-12-12)

The opt-in [DPI build](../docs/06-building-and-releasing.md#test-per-monitor-dpi-awareness)
retained asInvoker, long-path support and common controls. Frozen render checks
passed with and without audio (`build/dpi-test/render.json`). Separate source
processes with the packaged tab selection and simulated Tk scaling measured
these startup sizes in pixels.

| Simulated scale | Requested layout | Revised minimum |
| --- | --- | --- |
| 100% | 763 × 515 | 1152 × 648 |
| 125% | 936 × 604 | 1152 × 648 |
| 150% | 1106 × 684 | 1152 × 684 |
| 200% | 1412 × 796 | 1412 × 796 |

These measurements exclude native dialogs and monitor transitions. They do
not qualify the submitted MSIX or resolve its WACK warning.

## Store availability check (2026-12-13)

The [public product page](https://apps.microsoft.com/detail/9PBDS94C8XD0)
returned HTTP 410 after redirects. An exact winget lookup in the msstore
source found no package. Neither result establishes the certification outcome.
The installed 1.0.1.0 package has SignatureKind Developer. Keep its test
results separate from STORE-006. After manual publication, verify the listing
and record the Store installation's version and signature before testing
launch, sample export, preview and render.

## Approval

On 2026-12-13 the maintainer approved the reviewed source and license materials
for the unsigned MSIX and archive hashes in [Candidate identity and build](#candidate-identity-and-build).
The maintainer accepted the installation testing as sufficient, deferring
detailed DPI, upgrade and uninstall testing. The guest tested the standalone
EXE. Local MSIX evidence covers the test-signed copy only.

The [source-only prerelease](https://github.com/princeendo/trivia_countdown/releases/tag/store-source-1.0.1.0) points to the original CI commit.
Anonymous verification of the checksum and archive passed against the original
MSIX. Retain both files permanently for this package version. The public report
is under `build/verification/store-source-1.0.1.0-public.json`. The pinned
rebuild guide, privacy policy and support page also returned HTTP 200.

## Public Store installation (2026-12-13)

The maintainer authorized publication of Submission 1. The [public listing](https://apps.microsoft.com/detail/9PBDS94C8XD0)
offered Trivia Countdown by Colin White for free. In the Windows 11 guest,
WinGet reported a source certificate mismatch. Installation via Get in
Microsoft Store succeeded. Get-AppxPackage reported ColinWhite.TriviaCountdown
1.0.1.0, SignatureKind Store and Status Ok.

Store Open launched the app. Exporting the sample loaded five questions.
The preview highlighted Mars. Rendering AUDIO.MP4 took 30.8 seconds. Windows
reported a 90-second 1280 x 720 MP4 with one audio channel. Media Player
showed the opening and the first question at 10.75 seconds. Audio was not
auditioned. Windows denied external execution of the packaged media tools,
so no independent full decode is claimed.
