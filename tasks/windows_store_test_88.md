# Windows App Certification Kit Test 88 review

Reviewed 2026-12-12 for [Store package 1.0.1.0](windows_store_qualification.md).
The optional test failed. The 41 messages in
`build/verification/WACK-1.0.1.0-report.xml` comprise four process API references
and 37 executable string matches. Each reported filename and case-sensitive
token was located in the original unsigned MSIX. All flagged files matched
the installed test package byte for byte.

## What the findings establish

- The launcher, Python runtime and Tcl runtime reference `CreateProcessW`.
  Python also references `ShellExecuteW`. Imports alone do not identify the
  program launched or establish that any particular code path ran.
- In `init.tcl`, Tcl sets `COMSPEC` to `cmd.exe` when the variable is missing.
  This assignment does not launch a shell. In the classic Tk `button.tcl`,
  `cmd` is a widget subcommand argument. The separate ttk file of the same
  name did not contain the reported token.
- The other strings remain static observations. Their presence alone cannot
  establish intent or runtime behavior. Retain the original report for review.

## Application behavior

At commit `5bc6f63`, [video processing](../trivia_countdown/lib/video.py) and
[package verification](../trivia_countdown/package_smoke.py) pass argument
lists to Python subprocess calls without enabling a shell. The frozen
[tool resolver](../trivia_countdown/resources.py) requires bundled FFmpeg and
ffprobe. A missing tool raises an error before any system PATH lookup.

The installed verifier passed preview, silent and audio rendering, and decode
checks. The report records both media tool paths under the installed package.
This check covers those workflows only. It does not trace every child process
or constitute a Microsoft certification decision.

Local reports under `build/verification/` are
`STORE-003-20261212-150737-c37b2c831b474f14bef12af50c43da28.json` and
`WIN-405-20261212-150739-a5fc6b9eeba24d3997d9f041955b9318.json`.

## File inventory

| MSIX path | Reported API names and literal strings |
| --- | --- |
| `app/Trivia Countdown.exe` | `CreateProcessW`, `cMD`, `REg`, `cdb` |
| `app/_internal/PIL/_imagingft.cp312-win_amd64.pyd` | `CdB` |
| `app/_internal/_socket.pyd` | `cmd` |
| `app/_internal/_tcl_data/auto.tcl` | `cmd` |
| `app/_internal/_tcl_data/history.tcl` | `cmd` |
| `app/_internal/_tcl_data/init.tcl` | `cmd.exe`, `cmd` |
| `app/_internal/_tcl_data/package.tcl` | `cmd` |
| `app/_internal/_tcl_data/safe.tcl` | `cmd` |
| `app/_internal/_tcl_data/tm.tcl` | `cmd` |
| `app/_internal/_tk_data/button.tcl` | `cmd` |
| `app/_internal/_tk_data/comdlg.tcl` | `cmd` |
| `app/_internal/_tk_data/console.tcl` | `Cmd` |
| `app/_internal/_tk_data/obsolete.tcl` | `cmd` |
| `app/_internal/_tk_data/scrlbar.tcl` | `cmd` |
| `app/_internal/_tk_data/tearoff.tcl` | `cmd` |
| `app/_internal/_tk_data/tk.tcl` | `cmd` |
| `app/_internal/_tk_data/ttk/scrollbar.tcl` | `cmd` |
| `app/_internal/_tk_data/unsupported.tcl` | `cmd` |
| `app/_internal/bin/ffmpeg.exe` | `CSi` |
| `app/_internal/bin/ffprobe.exe` | `CsI` |
| `app/_internal/libcrypto-3.dll` | `cmd` |
| `app/_internal/libssl-3.dll` | `cmd` |
| `app/_internal/python312.dll` | `CreateProcessW`, `ShellExecuteW`, `cSI`, `cmd` |
| `app/_internal/tcl8/8.5/msgcat-1.6.1.tm` | `cmd` |
| `app/_internal/tcl8/8.5/tcltest-2.5.8.tm` | `cmd` |
| `app/_internal/tcl86t.dll` | `CreateProcessW`, `reg`, `cmd`, `cmd.exe` |
| `app/_internal/tk86t.dll` | `cmd` |
| `app/_internal/ucrtbase.dll` | `cmd.exe`, `CDb` |
| `app/_internal/unicodedata.pyd` | `CSI`, `BASH` |
