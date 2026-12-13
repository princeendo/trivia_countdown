# Distribution and Release Roadmap

Recorded on 2026-10-18. This roadmap tracks the next release, Homebrew,
Microsoft Store distribution, and an installation website. It records planned
work, not the availability or approval of those distribution channels.

## Release preparation (2026-12-13)

Submission 1 passed Microsoft certification. Manual publishing
is enabled. Keep the Store on hold pending source access and qualification.

The [private v0.1.1 draft](https://github.com/princeendo/trivia_countdown/releases/tag/untagged-9e0d7468d15c5b1eee7f)
targets `5bc6f63` with eight verified assets from the runs below and the
Store-specific copy and checksum. No tag was pushed. The proposed
[Store source release](windows_store_qualification.md) can publish the two
Store source assets independently after approval. Verify anonymous access
and retain that release even if the desktop prerelease is delayed. After qualification,
compare the tag workflow outputs against the tested files and repeat verification
for changed assets. Preserve the Store copy. Publish only with maintainer approval,
then verify anonymous access and record the source URL before Store distribution.

## Historical handoff snapshot (2026-12-11, before submission)

- **Candidate & confirmed order:** App `0.1.1` (eventual tag `v0.1.1`) and
  Microsoft Store MSIX `1.0.1.0` from commit
  `5bc6f631cced7302704315ee3687a59e3ac665a1`. Publish the `v0.1.1` GitHub
  prerelease first so `Trivia-Countdown-FFmpeg-9.0.1-Windows-x64-sources.tar.gz`
  has a durable public URL, then submit `1.0.1.0` to Partner Center linking to
  that URL.
- **Completed:**
  - Fixed OPC percent-encoded ZIP entry verification in `scripts/windows_msix.py`
    (`5bc6f63`); full test suite passed (`57` tests, `2` unconfigured skips).
  - Windows CI [run 48879251003](https://github.com/princeendo/trivia_countdown/actions/runs/48879251003)
    (MakeAppx `10.0.26100.0`) and macOS CI
    [run 48879255415](https://github.com/princeendo/trivia_countdown/actions/runs/48879255415)
    both passed on `5bc6f63`.
  - Downloaded Windows CI artifacts to `build/verification/ci-windows-48879251003/`
    and verified SHA-256 checksums + `gh attestation verify` provenance for all
    5 files:
    - `Trivia-Countdown-1.0.1.0-Windows-x64.msix`: `35e4940bddec59e2c9c7af65f05e7e92585ea9ddeb2abf8508efcced82df449d`
    - `Trivia-Countdown-0.1.1-Windows-x64-Setup.exe`: `5d3355ccbac33697acf19e401cb76c50c6bcdc074d824c3a07ab3263baa45114`
    - `Trivia-Countdown-FFmpeg-9.0.1-Windows-x64-sources.tar.gz`: `5056e3ce320c242d505ea646518589287fe15735acf5172d4089157c362b51cb`
    - Both `*-SHA256SUMS.txt` files
  - Installed Windows 11 SDK `10.0.26100.0` on the local Windows 11 Pro machine,
    test-signed a copy (`build/msix-local-test/Trivia-Countdown-local-test.msix`,
    SHA-256 `32c6a67f930376b6416831fe2509fdd09012f11c9857c01fd1df0af9c65ed308`)
    with temporary cert `7CB24C2F6F0F8042E3C051ED5E0E37FBF88E0344`, installed
    `ColinWhite.TriviaCountdown_1.0.1.0_x64__p8apkydb9kfmt`, passed
    `scripts/verify_windows_msix.ps1` (`STORE-003` + `WIN-405`), and confirmed
    normal Start menu launch works.
  - Ran WACK `10.0.26100.7705` (`build/verification/WACK-1.0.1.0-report.xml`):
    overall `WARNING` (22/24 `PASS`; optional Test 88 `Blocked executables` returned `FAIL` for
    `runFullTrust` Python/Tcl/FFmpeg static-scan findings; Test 92
    `DPIAwarenessValidation` returned `WARNING`).
- **Local machine test state (clean up after local MSIX testing):**
  - Installed test package: `ColinWhite.TriviaCountdown_1.0.1.0_x64__p8apkydb9kfmt`
    (`Get-AppxPackage -Name 'ColinWhite.TriviaCountdown' | Remove-AppxPackage`)
  - Temporary cert `7CB24C2F6F0F8042E3C051ED5E0E37FBF88E0344` in
    `Cert:\CurrentUser\My` and `Cert:\LocalMachine\TrustedPeople`, plus
    `build/msix-local-test/`.
- **Next steps:**
  1. Complete interactive GUI checks (sample CSV export, file dialogs, preview,
     real video playback with/without audio, cancel/overwrite/locked-output,
     icons/no-console-flash, 100%–200% DPI), human FFmpeg source/license review,
     and separate live Windows x64 qualification (`BLK-007`) + upgrade/uninstall
     per [windows_preview_qualification.md](windows_preview_qualification.md)
     and [windows_store_qualification.md](windows_store_qualification.md).
  2. Clean up the local test MSIX and temporary certificate.
  3. Reconcile docs/release notes, push tag `v0.1.1` to generate the draft
     GitHub prerelease, browser-download & re-verify draft assets, and publish
     `v0.1.1`.
  4. Confirm Partner Center identity/account verification, complete the Store
     listing (including `runFullTrust` explanation for WACK Test 88 and the
     durable `v0.1.1` FFmpeg source URL), and manually upload the **original
     unsigned CI MSIX** (`35e4940b...`) for certification.

## Confirmed Decisions

| ID | Decision | Status |
| --- | --- | --- |
| DIST-001 | Offer a Mac DMG, optional Homebrew installation, an unsigned Windows installer, and a Microsoft Store version. | `RECORDED` |
| DIST-002 | Keep the Mac app unsigned for public distribution for now: no Apple Developer ID signing or notarization. Retain the build's existing technical ad-hoc signature and accurate first-launch instructions. | `RECORDED` |
| DIST-003 | Keep the project free, open source, and independently published by its US-based maintainer. No church or other organization account is required. | `RECORDED` |

Developer ID signing and notarization are deferred until the maintainer chooses
to revisit them. Microsoft Store signing applies to the Store-distributed MSIX;
the separate Windows EXE installer remains unsigned under this roadmap.

## Baseline and Dependencies

- The requested release baseline is `master` at
  `c793d0f9a4e7598d8a93b1b49e36ad1298f8abe2`. The project version and existing tag
  were `0.1.0` / `v0.1.0`. The maintainer approved app `0.1.1` and independent
  Store package `1.0.1.0` for the next candidate. Do not replace published assets
  or reuse the published tag. Store packaging, verification, Windows sample
  export, and required metadata/documentation changes are approved candidate
  scope; the exact candidate commit remains to record.
- macOS currently produces an ad-hoc-signed Apple Silicon DMG for macOS 14+.
  Homebrew must not be described as removing its first-launch restrictions.
- Windows currently produces an unsigned Inno Setup x64 installer containing a
  PyInstaller application and bundled FFmpeg tools. MSIX packaging and CI
  artifact generation are implemented for the next candidate; their first
  Windows run and installed-package qualification remain pending.
- The maintainer has created the `Trivia Countdown` MSIX/PWA product and its
  package identity in Partner Center, created and associated the
  `TriviaCountdown.onmicrosoft.com` Entra tenant, registered a Store automation
  application, and granted it the `Manager (Windows)` role. The four expected
  GitHub Actions secrets are configured. Authenticated CLI read access to the
  product is verified. User screenshots now show `Submission 1: In draft`
  with the expected submission sections and no visible account blocker;
  final account-verification status remains to confirm. The first Store
  submission must be made through Partner Center; the CLI is for updates after
  the app is published.
- [Windows preview qualification](windows_preview_qualification.md) still says
  **NOT APPROVED FOR PUBLICATION**. Separate-system testing, DPI/icon/playback,
  version-changing upgrade, and human source/license approvals remain pending.
  [The Windows tracker](port_to_windows.md) remains the source of detailed
  Windows evidence; this roadmap does not close or duplicate those approvals.
- Builds and draft releases follow [Building and Releasing](../docs/06-building-and-releasing.md).
  Each distributed media build needs its matching corresponding-source archive,
  notices, and build instructions. The repository's automatic source ZIP is not
  a substitute for the FFmpeg source archive.

## Task Statuses

- `READY`: requirements are clear and work can start.
- `PLANNED`: identified work with unfinished dependencies or decisions.
- `BLOCKED`: an explicit unresolved blocker prevents completion.
- `IN_PROGRESS`: actively being worked on.
- `IN_REVIEW`: implementation or submission exists and awaits verification.
- `VERIFIED`: completion criteria passed, with evidence recorded.

All implementation checkboxes start unchecked. When completing a task, update
its status and record the commit, build/submission URL, test results, or public
URL that establishes completion. A successful build alone is not release or
Store approval. `RECORDED` above means a product decision, not tested software.

## 1. Release From the Current Master Baseline

### REL-001 — Select the release version and channel

- [ ] **Status: IN_PROGRESS. Dependencies: none.**
- Choose the next version and whether this release is a preview/prerelease or
  stable. Reconcile that choice with the current preview-only release guidance.
- Record the baseline and exact release commit. Explain any changes beyond
  version metadata, documentation, and necessary qualification fixes.
- **Done when:** version, release designation, scope, and candidate commit are
  recorded; `v0.1.0` remains unchanged.
- **Decision:** app `0.1.1` / eventual `v0.1.1`, Store package `1.0.1.0`, still
  a qualification candidate rather than an approved stable publication. Candidate
  commit is `5bc6f631cced7302704315ee3687a59e3ac665a1`. Confirmed channel order
  (2026-12-11): publish the `v0.1.1` GitHub prerelease first so the matching
  FFmpeg corresponding-source archive has a durable public URL, then submit the
  Microsoft Store `1.0.1.0` MSIX referencing that URL.

### REL-002 — Complete the outstanding publication qualification

- [ ] **Status: BLOCKED. Dependencies: REL-001; existing Windows qualification blockers.**
- Review and finish the applicable checks in
  [Windows preview qualification](windows_preview_qualification.md), including
  securing a separate live Windows x64 machine and retaining human approvals.
- Re-run applicable Windows and macOS checks for the actual release candidate;
  earlier automation for a different commit is supporting evidence only.
- **Done when:** the linked tracker/checklist records the candidate's required
  results and approvals, with no unresolved publication blocker.

### REL-003 — Prepare version metadata, release notes, and documentation

- [ ] **Status: IN_REVIEW. Dependencies: REL-001.**
- Update `pyproject.toml`, regenerate `uv.lock`, and describe changes since
  `v0.1.0`, including the Windows build and paginated question browser.
- Reconcile README, every file in `docs/`, and notices against actual platform
  support, unsigned-installation behavior, and the selected release channel.
- **Done when:** version/lockfile agree and reviewed notes and instructions
  describe the candidate without advertising unfinished channels.
- **Preparation:** project/lockfile now select `0.1.1`, the Store pairing is
  `1.0.1.0`, and `CHANGELOG.md` records unreleased candidate notes. Documentation
  distinguishes MSIX structure/staged checks from installed qualification and
  publication. Windows evidence and final release review remain pending.

### REL-004 — Build and verify the release artifacts

- [ ] **Status: IN_PROGRESS. Dependencies: REL-003.**
- Build Mac and Windows artifacts using the existing workflows; retain test
  reports, platform-specific corresponding sources, checksums, and provenance.
- Verify both app packages and source archives; qualify the exact artifacts
  intended for publication under REL-002.
- **Done when:** candidate artifacts are identified by commit, workflow run,
  filenames, and hashes, and their required checks pass.

### REL-005 — Tag and publish the new release

- [ ] **Status: PLANNED. Dependencies: REL-002, REL-003, REL-004.**
- Create a new tag matching the project version. Inspect the workflows' draft
  prerelease, repeat required verification for the tagged artifacts, and obtain
  maintainer publication approval. Explicitly set the agreed release channel.
- Include both platform downloads, corresponding-source archives, checksums,
  and accurate unsigned-build caveats. Never overwrite a published asset.
- **Done when:** the new release is public with the approved artifacts and
  release notes; the previous release remains intact.

### REL-006 — Verify the published download experience

- [ ] **Status: PLANNED. Dependencies: REL-005.**
- Download through a browser using public release links and follow the Mac and
  Windows installation, launch, sample-input, and render instructions.
- **Done when:** public URLs, downloaded hashes, platform results, and any
  observed security prompts are recorded for the published artifacts.

## 2. Homebrew Installation for macOS

### BREW-001 — Confirm the unsigned app's Homebrew distribution approach

- [ ] **Status: READY. Dependencies: none.**
- Investigate a project-maintained tap/cask for the existing DMG and verify
  current Homebrew behavior and policy on a supported Mac.
- Official `homebrew/cask` has Gatekeeper acceptance requirements; upstream
  inclusion is not assumed. A custom tap is the proposed initial route, subject
  to verification. Do not remove quarantine or disable Gatekeeper to make the
  installation appear warning-free.
- **Done when:** a workable approach, tap/token naming, supported versions, and
  observed first-launch behavior are documented. If the unsigned binary path
  is not viable, record the blocker and a maintainer decision before proceeding.

### BREW-002 — Create the tap and versioned cask

- [ ] **Status: PLANNED. Dependencies: BREW-001, REL-006.**
- Create a public maintainer-owned tap repository and cask with an immutable
  release URL, SHA-256, application bundle, macOS/architecture requirements,
  homepage, and accurate caveats. Provide sample-CSV access and source links.
- **Done when:** the tap is public and a documented install command resolves
  to the approved release without installing separate Python or FFmpeg tools.

### BREW-003 — Verify install, launch, upgrade, and uninstall

- [ ] **Status: PLANNED. Dependencies: BREW-002.**
- Test download validation, installation, documented first launch, preview and
  render, version-changing upgrade, and uninstall without deleting user files.
- **Done when:** commands and results are recorded on a supported Apple Silicon
  Mac, including any trust prompts and Gatekeeper interaction.

### BREW-004 — Document and maintain the Homebrew channel

- [ ] **Status: PLANNED. Dependencies: BREW-003.**
- Add verified installation/update/uninstall commands to the tap README and
  project installation guide. Document how releases update the cask version,
  URL, and checksum, with testing before publication.
- **Done when:** instructions match the tested tap and the update procedure is
  repeatable. Homebrew is described as optional for DMG users.

## 3. Microsoft Partner Center and Store Distribution

### STORE-001 — Confirm account access and reserve the product

- [ ] **Status: IN_REVIEW. Dependencies: none.**
- Confirm the independent developer account can submit Windows apps. Reserve
  the product name and record Store product ID, package identity name,
  publisher identity, and publisher display name from Partner Center.
- **Done when:** the product exists and its exact non-secret identity values
  are available for packaging; account verification and submission access are
  confirmed. Product creation and identity capture are complete; account access
  confirmation remains open. A user screenshot confirms a draft submission can
  be created, and the identity screenshot matches Store ID `9PBDS94C8XD0` used
  in the verified connection workflow. Manifest identity/publisher values are
  recorded in `packaging/windows-store/AppxManifest.xml`; compare against the
  current page before upload. Do not put credentials in the repository.

### STORE-002 — Add MSIX packaging for the existing desktop application

- [ ] **Status: IN_REVIEW. Dependencies: STORE-001.**
- Package the existing PyInstaller output with a manifest, Store visual assets,
  x64/Windows requirements, valid version mapping, and necessary desktop
  capabilities. Include bundled tools, fonts, notices, and sample CSV access.
- Account for protected installation files and writable user/temp/output paths.
  Retain the separate unsigned Inno Setup distribution.
- **Done when:** a repeatable Windows command produces a Partner Center-ready
  MSIX with the correct identity, without purchasing a public signing certificate
  for Store submission. Record the separate local-test installation method.
- **Implementation:** `scripts/build_windows_msix.ps1` reuses the frozen app,
  checks source/binary pairing, stages base visual assets and the Store manifest,
  runs staged frozen rendering, builds with MakeAppx validation enabled, and
  compares archive payloads. Versions are explicitly paired in `pyproject.toml`.
  The Windows GUI exports an editable sample CSV. Windows build success and
  Partner Center upload validation are not yet observed. See
  [build/signing instructions](../docs/06-building-and-releasing.md#microsoft-store-msix-candidate).
- **Local supporting checks:** 57 tests ran on macOS, with 11 Windows-only skips;
  all remaining tests passed, including real FFmpeg smoke renders and a
  PowerShell build-failure/stale-output cleanup check. Compilation, CLI help,
  lockfile validation, actionlint 1.7.12, PowerShell 7.5.4 syntax parsing, and
  92 local documentation links passed. These do not qualify MakeAppx, Windows
  PowerShell 5.1 installed execution, WACK, or Partner Center acceptance.

### STORE-003 — Qualify the installed MSIX

- [ ] **Status: PLANNED. Dependencies: STORE-002.**
- Test installed startup without system Python/FFmpeg, file dialogs and paths,
  previews, audio/silent renders, cancellation, overwrite/locked-output behavior,
  sample access, DPI/icons, version-changing upgrade, and uninstall.
- Run applicable Windows App Certification Kit checks. Verify packaged FFmpeg
  subprocesses and preservation of user inputs/outputs through updates/removal.
- **Done when:** automated and live-system MSIX results are recorded and
  package-specific failures are resolved; EXE results alone are insufficient.
- **Preparation:** installed identity-aware smoke verification is implemented in
  `scripts/verify_windows_msix.ps1`. All live checks and WACK remain pending in
  [the MSIX qualification checklist](windows_store_qualification.md).

### STORE-004 — Prepare the Store listing and distribution materials

- [ ] **Status: PLANNED. Dependencies: STORE-001.**
- Prepare the description, screenshots, logos, category, free pricing/markets,
  age-rating answers, privacy/support URLs, and capability explanations needed
  for certification. Explain local processing and user-provided video/CSV inputs.
- Provide durable public access to matching FFmpeg sources/build instructions
  and licenses for every Store version, including after a later update.
- **Done when:** required listing fields and public materials are reviewed,
  accessible, and consistent with the package and its actual data behavior.

### STORE-005 — Build in GitHub Actions and make the first submission

- [x] **Status: SUBMITTED. Dependencies: REL-002, STORE-003, STORE-004.**
- Add reproducible MSIX artifact generation and validation to Windows CI.
  Download the verified package and upload the first submission manually in
  Partner Center; check identity and validation results before certification.
- **Done when:** a submission references the exact tested CI package and its
  corresponding-source materials, with build URL, hash, and submission ID recorded.
- **CI evidence (2026-12-11):** [Windows CI run 48879251003](https://github.com/princeendo/trivia_countdown/actions/runs/48879251003)
  at commit `5bc6f631cced7302704315ee3687a59e3ac665a1` built and validated both
  the EXE installer (`5d3355ccbac33697acf19e401cb76c50c6bcdc074d824c3a07ab3263baa45114`)
  and the Store MSIX (`35e4940bddec59e2c9c7af65f05e7e92585ea9ddeb2abf8508efcced82df449d`)
  with MakeAppx `10.0.26100.0`, passed `STORE-002` payload/OPC verification and
  staged `WIN-405` renders, and verified all SHA-256 checksums and GitHub
  provenance attestations. [macOS CI run 48879255415](https://github.com/princeendo/trivia_countdown/actions/runs/48879255415)
  also passed on the same commit. Installed MSIX automation passed locally.
  WACK reported an optional failure and a DPI warning. On 2026-12-11 Partner Center marked Packages
  complete in Submission 1 with a restricted capability warning for `runFullTrust`.
  The justification was saved and the submission entered certification.
  See [Store qualification](windows_store_qualification.md) for the submission ID and open checks.

### STORE-006 — Complete certification and verify Store installation

- [ ] **Status: IN PROGRESS. Dependencies: STORE-005.**
- Partner Center showed **Ready to publish** on 2026-12-13. After source access
  and qualification sign-off, obtain approval, publish the free listing and install from
  the actual Store. Recheck launch, preview, render, sample access, and updates
  when a newer Store version is available.
- **Done when:** certification and public listing are confirmed, a Store-installed
  render passes, and the public product URL and tested version are recorded.

### STORE-007 — Verify GitHub Actions authentication and product read access

- [x] **Status: VERIFIED. Dependencies: STORE-001.**
- Configure the Microsoft Store CLI in a manually triggered GitHub Actions
  workflow using the Entra tenant/client IDs, client secret, and Partner Center
  Seller ID stored as repository secrets. The workflow checks secret presence,
  authenticates, and makes a read-only request for the reserved Store product.
- Do not print secrets or product response data. A reserved, unpublished product
  may not be accessible through CLI APIs; record authentication and product-access
  outcomes separately and interpret any pre-publication limitation accordingly.
- **Done when:** the workflow run proves authentication and read access to the
  intended product, or records a documented Microsoft first-publication limit;
  no secrets appear in source or logs.
- **Evidence:** [GitHub Actions run 39179255985](https://github.com/princeendo/trivia_countdown/actions/runs/39179255985)
  succeeded on commit `846873940e7ed9f2f9e22dbb3e31312f480b3010`; the workflow
  configured credentials and read the reserved product. GitHub reported a
  non-blocking warning that the setup action targets Node.js 20 and ran under
  Node.js 24. Revisit the action runtime when Microsoft updates the action.

### STORE-008 — Automate subsequent Partner Center submissions

- [ ] **Status: PLANNED. Dependencies: STORE-006, STORE-007.**
- Use the supported Microsoft Store CLI/GitHub Actions authentication to submit
  tested, versioned MSIX updates, with an explicit maintainer-controlled
  submission step. Document credential renewal and required account configuration.
  Track certification separately from upload success.
- **Done when:** a later release is submitted through Actions and its Store
  update is verified; no secrets appear in source or logs.

## 4. Installation Website

### WEB-001 — Build a static site and deploy it with GitHub Pages

- [ ] **Status: IN_PROGRESS. Dependencies: none.**
- Select a source directory that does not conflict with the existing `docs/`
  guides. Use a small static site and a repeatable Pages deployment; the free
  GitHub Pages address is sufficient initially.
- **Done when:** the public HTTPS site deploys from the repository and works at
  its actual project-site base path. A custom domain is optional later work.
- **Local progress:** Static site source added under `site/` (with relative
  project-site-safe paths), local assembly/preview script in
  `scripts/build_site.py` (`build/site/`), automated integrity tests in
  `tests/test_site.py`, and GitHub Pages workflow in
  `.github/workflows/pages.yml`. Live GitHub Pages deployment on `master`
  remains pending.

### WEB-002 — Add product information and getting-started resources

- [ ] **Status: IN_REVIEW. Dependencies: WEB-001.**
- Add the demo, short explanation, platform requirements, sample CSV, own-video
  requirement, local-processing privacy explanation, documentation, support,
  releases, and source/license links.
- **Done when:** a visitor can understand the app, obtain sample questions, and
  find the requirements and help without navigating the source repository.
- **Local progress:** Added rendered demo GIF + interactive overlay preview,
  3-step workflow, video capacity estimator, direct CSV downloads (5-question
  starter, curated 23-question Set #1, and 895-question master bank), own-video
  and local-privacy callouts, and documentation/license/support links.

### WEB-003 — Add all four installation paths

- [ ] **Status: IN_PROGRESS. Dependencies: WEB-002; channel tasks listed below.**
- Mac DMG: direct versioned download, drag-to-Applications/sample instructions,
  and accurate unsigned first-launch guidance; requires REL-006.
- Windows EXE: direct installer download, requirements, installation steps,
  checksum/source access, and accurate SmartScreen guidance; requires REL-006.
- Homebrew: tested tap/install/update commands and first-launch caveats;
  requires BREW-004.
- Microsoft Store: verified product link, requirements, and installation steps;
  requires STORE-006. Prefer this path for ordinary Windows users once available.
- **Done when:** each available path is usable from the website and links to the
  verified artifact/product/commands. Until then, show an honest planned or
  unavailable state instead of a working-looking placeholder button.
- **Local progress:** Implemented all four channels plus Run from Source in
  `site/index.html` and `site/releases.json`: Mac DMG links directly to
  published `v0.1.0` with accurate Open Anyway and verification commands, while
  Microsoft Store, Windows EXE, and Homebrew display honest pre-publication
  states without placeholder download buttons.

### WEB-004 — Keep availability and versions accurate

- [ ] **Status: IN_PROGRESS. Dependencies: WEB-002, REL-001.**
- Define how public release assets, tap versions, and Store availability are
  represented. Do not assume GitHub's `releases/latest` resolves a prerelease or
  that both platforms publish simultaneously.
- **Done when:** links target the intended public version, unpublished channels
  stay unavailable, and website updates follow verified channel publication.
- **Local progress:** Structured `site/releases.json` tracks each channel
  independently with exact versioned URLs (verified not to use
  `releases/latest` by `tests/test_site.py`).

### WEB-005 — Verify website instructions and documentation consistency

- [ ] **Status: PLANNED. Dependencies: WEB-003, WEB-004.**
- Follow all four paths on their supported systems. Check downloads, checksums,
  commands, Store links, mobile layout, keyboard navigation, image descriptions,
  and legible requirements/security information.
- Compare README, every file under `docs/`, tap guidance, and website text;
  update conflicting commands, statuses, defaults, and platform claims together.
- **Done when:** installation evidence and link/accessibility checks are recorded
  and the documentation agrees with all publicly available channels.

### WEB-006 — Document ongoing release and website maintenance

- [ ] **Status: PLANNED. Dependencies: WEB-005, BREW-004, STORE-008.**
- Document the sequence for GitHub artifacts/sources, cask changes, Store
  submission/certification, and website links, including partial publication
  failures and retaining older versions' required source materials.
- **Done when:** a maintainer can follow one documented release/update procedure
  without advertising a channel before it is ready.

## Suggested Execution Order

1. Start REL-001, BREW-001, and STORE-001; build the website skeleton in parallel
   if desired. Source/license and separate-system qualification remain explicit
   release dependencies.
2. Prepare candidate metadata and builds (REL-003/REL-004), finish qualification
   (REL-002), then publish and verify the unsigned downloads (REL-005/REL-006).
3. Complete Homebrew and MSIX packaging/testing. These tracks can proceed
   independently once their prerequisites are available.
4. Publish each installation path on the website only after its verification.
5. Configure and verify the Store automation identity and GitHub Actions read
   access early (STORE-007); defer Store update automation until after the app's
   first manual Partner Center publication (STORE-008).
6. Finish the shared release and website maintenance procedure.

## References

- [Installation guide](../docs/01-installation.md)
- [Building and releasing](../docs/06-building-and-releasing.md)
- [Windows task tracker](port_to_windows.md)
- [Windows preview qualification](windows_preview_qualification.md)
- [Homebrew acceptable casks](https://docs.brew.sh/Acceptable-Casks)
- [Creating and maintaining a Homebrew tap](https://docs.brew.sh/How-to-Create-and-Maintain-a-Tap)
- [Microsoft Store MSIX package requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-package-requirements)
- [Microsoft Store EXE/MSI requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msi/app-package-requirements)
- [Microsoft Store updates with GitHub Actions](https://learn.microsoft.com/en-us/windows/apps/publish/msstore-dev-cli/github-actions)
- [Microsoft Store Developer CLI (MSIX)](https://learn.microsoft.com/en-us/windows/apps/publish/msstore-dev-cli/overview)
