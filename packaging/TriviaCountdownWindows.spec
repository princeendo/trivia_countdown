import argparse
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument("--test-per-monitor-dpi", action="store_true")
manifest = None
if parser.parse_args().test_per_monitor_dpi:
    from PyInstaller.utils.win32.winmanifest import create_application_manifest

    # Retain PyInstaller's compatibility, long-path and execution settings.
    template = create_application_manifest().decode("utf-8")
    if template.count("</windowsSettings>") != 1:
        raise RuntimeError("Cannot add DPI awareness to this PyInstaller manifest")
    manifest = template.replace(
        "</windowsSettings>",
        '<dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">'
        'PerMonitorV2</dpiAwareness></windowsSettings>',
    )


ROOT = Path(SPECPATH).parent
ICON = ROOT / "build" / "windows" / "TriviaCountdown.ico"
BINARIES = ROOT / "build" / "vendor" / "windows" / "bin"

a = Analysis(
    [str(ROOT / "make_trivia_countdown_gui.py")],
    pathex=[str(ROOT)],
    binaries=[
        (str(BINARIES / "ffmpeg.exe"), "bin"),
        (str(BINARIES / "ffprobe.exe"), "bin"),
    ],
    datas=[
        (str(ROOT / "assets" / "app_icon.png"), "assets"),
        (str(ROOT / "assets" / "fonts"), "assets/fonts"),
        (str(ROOT / "LICENSE"), "."),
        (str(ROOT / "THIRD_PARTY_NOTICES.md"), "."),
        (str(ROOT / "build" / "vendor" / "licenses"), "licenses"),
        (str(ROOT / "sample_objects" / "sample_of_5_trivia_questions.csv"), "sample_objects"),
        (str(ROOT / "pyproject.toml"), "build_metadata"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Trivia Countdown",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    manifest=manifest,
    icon=str(ICON),
)

COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Trivia Countdown",
)
