"""Focused tests for the shared render service and preview primitives."""

from __future__ import annotations

import io
import math
import os
from pathlib import Path, PureWindowsPath
import shutil
import subprocess
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest
from unittest.mock import MagicMock, patch

from PIL import Image

from trivia_countdown.app import (
    RenderOptions,
    RenderRequest,
    default_output_path,
    load_questions,
    prepare_render,
    run_render,
    validate_options,
)
from trivia_countdown.lib.cancellation import CancellationToken, RenderCancelled
from trivia_countdown.lib.models import RenderedOverlay, TriviaQuestion, VideoDimensions
from trivia_countdown.lib.overlays import build_panel_layout, load_font, render_question_image, render_overlays
from trivia_countdown.lib.progress import ProgressReporter
from trivia_countdown.lib.video import (
    compose_video,
    extract_video_still,
    quote_ffconcat_path,
    windows_subprocess_kwargs,
    write_overlay_concat_file,
)
from trivia_countdown.resources import executable_path, resource_path


class GuiSmokeTests(unittest.TestCase):
    def test_macos_rejects_unsupported_tk(self) -> None:
        from trivia_countdown.gui import validate_tk_runtime

        with patch("trivia_countdown.gui.sys.platform", "darwin"), patch("trivia_countdown.gui.tk.TkVersion", 8.5):
            with self.assertRaisesRegex(RuntimeError, "Tcl/Tk 8.6 or later"):
                validate_tk_runtime()

    def test_supported_tk_is_accepted(self) -> None:
        from trivia_countdown.gui import validate_tk_runtime

        with patch("trivia_countdown.gui.sys.platform", "darwin"), patch("trivia_countdown.gui.tk.TkVersion", 8.6):
            validate_tk_runtime()

    def test_gui_constructs_when_a_tk_display_is_available(self) -> None:
        from trivia_countdown.gui import TriviaCountdownApp, quote_cli_argument

        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        try:
            root.withdraw()
            app = TriviaCountdownApp(root)
            with TemporaryDirectory() as directory:
                source_path = Path(directory) / "source video.mp4"
                trivia_path = Path(directory) / "trivia.csv"
                app.video_path.set(str(source_path))
                app.trivia_path.set(str(trivia_path))
                command_with_defaults = app._build_cli_command()
                duration_argument = " ".join(
                    quote_cli_argument(value) for value in ("--duration", "10")
                )
                self.assertIn(duration_argument, command_with_defaults)
                self.assertIn(quote_cli_argument(str(source_path)), command_with_defaults)
                app.include_default_parameters.set(False)
                self.assertNotIn(duration_argument, app._build_cli_command())

            question = TriviaQuestion("Question", ("One", "Two", "Three", "Four"), 2)
            app.question_table.set_questions([question])
            app.question_table.select(0)
            self.assertEqual(app.question_status.get(), "Preview updated to show question 1.")
            self.assertEqual(app.question_table._row_widgets[0][0].cget("background"), "#d9f2df")
        finally:
            root.destroy()

    def test_powershell_command_escapes_apostrophes(self) -> None:
        from trivia_countdown.gui import quote_cli_argument

        with patch("trivia_countdown.gui.sys.platform", "win32"):
            self.assertEqual(
                quote_cli_argument(r"C:\Trivia's\source video.mp4"),
                "'C:\\Trivia''s\\source video.mp4'",
            )


CSV_CONTENT = """question,answer_1,answer_2,answer_3,answer_4,correct_answer
Which planet is known as the Red Planet?,Venus,Mars,Jupiter,Saturn,2
Which element has the symbol O?,Gold,Oxygen,Silver,Iron,2
"""


class FakeFfmpegProcess:
    def __init__(self, return_code: int, stderr: str = "") -> None:
        self.return_code = return_code
        self.stdout = io.StringIO()
        self.stderr = io.StringIO(stderr)

    def poll(self) -> int:
        return self.return_code

    def wait(self, timeout: object = None) -> int:
        return self.return_code

    def terminate(self) -> None:
        pass

    def kill(self) -> None:
        pass


class RenderServiceTests(unittest.TestCase):
    def write_csv(self, directory: Path) -> Path:
        path = directory / "trivia.csv"
        path.write_text(CSV_CONTENT, encoding="utf-8")
        return path

    def compose_test_video(
        self,
        root: Path,
        output: Path,
        process: FakeFfmpegProcess,
        audio_codecs: tuple[str, ...] = (),
        written_audio: str = "",
        **kwargs,
    ) -> tuple[MagicMock, MagicMock]:
        """audio_codecs: the source's audio streams; written_audio: the composed output's audio duration."""
        normal = root / "normal.png"
        reveal = root / "reveal.png"
        Image.new("RGBA", (16, 16)).save(normal)
        Image.new("RGBA", (16, 16)).save(reveal)
        with patch("trivia_countdown.lib.video.executable_path", return_value=Path("ffmpeg")), patch(
            "trivia_countdown.lib.video.subprocess.Popen", return_value=process
        ) as popen, patch(
            "trivia_countdown.lib.video.probe_audio_codecs", return_value=list(audio_codecs)
        ), patch("trivia_countdown.lib.video.probe_audio_duration", return_value=written_audio), patch(
            "trivia_countdown.lib.video.prepare_audio_track", return_value=60.0
        ) as prepare_audio:
            compose_video(
                root / "source.mp4",
                output,
                [RenderedOverlay(normal, reveal)],
                VideoDimensions(16, 16),
                video_duration=1,
                video_fps=30,
                question_duration=0.5,
                answer_duration=0.5,
                answer_flash_duration=0,
                answer_flash_interval=0,
                start_delay=0,
                fade_in_time=0,
                fade_out_time=0,
                **kwargs,
            )
        return popen, prepare_audio

    def test_default_output_path(self) -> None:
        self.assertEqual(
            default_output_path(Path("/tmp/countdown.mov")),
            Path("/tmp/countdown_trivia_countdown.mp4"),
        )

    def test_source_resource_path_finds_app_icon(self) -> None:
        icon_path = resource_path("assets", "app_icon.png")
        self.assertTrue(icon_path.is_file())
        with Image.open(icon_path) as icon:
            self.assertEqual(icon.mode, "RGBA")
            self.assertEqual(icon.getpixel((0, 0))[3], 0)

    def test_frozen_executable_path_uses_bundled_binary(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / "bin" / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
            binary.parent.mkdir()
            binary.touch()
            with patch("trivia_countdown.resources.sys.frozen", True, create=True), patch(
                "trivia_countdown.resources.sys._MEIPASS", str(root), create=True
            ):
                self.assertEqual(executable_path("ffmpeg"), binary)

    def test_frozen_windows_executable_path_uses_exe_suffix(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / "bin" / "ffmpeg.exe"
            binary.parent.mkdir()
            binary.touch()
            with patch("trivia_countdown.resources.sys.frozen", True, create=True), patch(
                "trivia_countdown.resources.sys._MEIPASS", str(root), create=True
            ), patch("trivia_countdown.resources.sys.platform", "win32"):
                self.assertEqual(executable_path("ffmpeg"), binary)

    def test_missing_windows_media_tools_never_fall_back_to_path(self) -> None:
        with TemporaryDirectory() as directory, patch(
            "trivia_countdown.resources.sys.frozen", True, create=True
        ), patch("trivia_countdown.resources.sys._MEIPASS", directory, create=True), patch(
            "trivia_countdown.resources.sys.platform", "win32"
        ), patch("trivia_countdown.resources.shutil.which") as lookup:
            for name in ("ffmpeg", "ffprobe"):
                with self.subTest(name=name), self.assertRaisesRegex(
                    RuntimeError, rf"Required bundled executable not found: {name}\.exe"
                ):
                    executable_path(name)
            lookup.assert_not_called()

    def test_bundled_fonts_load_at_requested_sizes(self) -> None:
        regular = load_font(18)
        bold = load_font(34, bold=True)
        self.assertEqual(regular.size, 18)
        self.assertEqual(bold.size, 34)

    def test_concat_manifest_uses_absolute_escaped_paths(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            overlay = root / "relative overlays" / "question's.png"
            concat_file = root / "timeline.ffconcat"
            write_overlay_concat_file([(overlay, 1.25)], concat_file)
            escaped_path = quote_ffconcat_path(overlay.resolve())
            self.assertEqual(
                concat_file.read_text(encoding="utf-8"),
                f"ffconcat version 1.0\nfile '{escaped_path}'\nduration 1.250000\nfile '{escaped_path}'\n",
            )

    def test_concat_path_uses_ffmpeg_apostrophe_escaping(self) -> None:
        self.assertEqual(
            quote_ffconcat_path(Path("C:/Trivia Files/question's.png")),
            r"C:/Trivia Files/question'\''s.png",
        )

    def test_concat_path_preserves_windows_unc_paths(self) -> None:
        self.assertEqual(
            quote_ffconcat_path(PureWindowsPath(r"\\server\Trivia Files\question's.png")),
            r"//server/Trivia Files/question'\''s.png",
        )

    def test_failed_composition_preserves_existing_output(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "result.mp4"
            output.write_bytes(b"existing output")

            with self.assertRaises(RuntimeError):
                self.compose_test_video(root, output, FakeFfmpegProcess(1, "ffmpeg test failure\n"))

            self.assertEqual(output.read_bytes(), b"existing output")
            self.assertEqual(list(root.glob(".result.*.mp4")), [])

    def test_composition_reports_locked_output_and_preserves_existing_file(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "result.mp4"
            output.write_bytes(b"existing output")

            with patch("trivia_countdown.lib.video.Path.replace", side_effect=PermissionError):
                with self.assertRaisesRegex(RuntimeError, "Close any application using the file"):
                    self.compose_test_video(root, output, FakeFfmpegProcess(0))

            self.assertEqual(output.read_bytes(), b"existing output")
            self.assertEqual(list(root.glob(".result.*.mp4")), [])

    def test_short_output_audio_fails_and_preserves_existing_output(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "result.mp4"
            output.write_bytes(b"existing output")
            with self.assertRaisesRegex(RuntimeError, "audio stops at 5.0s of an expected 60.0s"):
                self.compose_test_video(root, output, FakeFfmpegProcess(0), audio_codecs=("opus",), written_audio="5.0")
            self.assertEqual(output.read_bytes(), b"existing output")
            self.assertEqual(list(root.glob(".result.*.mp4")), [])

    def test_composition_copies_separately_encoded_audio(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "result.mp4"
            popen, prepare_audio = self.compose_test_video(
                root, output, FakeFfmpegProcess(0), audio_codecs=("opus",), written_audio="60.0"
            )
            command = popen.call_args.args[0]
            self.assertIn("-nostdin", command)
            self.assertEqual(command[command.index("-map", command.index("[vout]")) + 1], "2:a")
            self.assertEqual(command[command.index("-c:a") + 1], "copy")
            self.assertTrue(output.exists())
            self.assertTrue(prepare_audio.call_args.kwargs["copy"])

    def test_audio_is_reencoded_when_requested_or_not_mp4_compatible(self) -> None:
        for codecs, reencode in ((("opus",), True), (("vorbis",), False), (("aac", "pcm_s16le"), False)):
            with self.subTest(codecs=codecs, reencode=reencode), TemporaryDirectory() as directory:
                root = Path(directory)
                _, prepare_audio = self.compose_test_video(
                    root,
                    root / "result.mp4",
                    FakeFfmpegProcess(0),
                    audio_codecs=codecs,
                    written_audio="60.0",
                    reencode_audio=reencode,
                )
                self.assertFalse(prepare_audio.call_args.kwargs["copy"])

    def test_silent_source_maps_no_audio(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            popen, prepare_audio = self.compose_test_video(root, root / "result.mp4", FakeFfmpegProcess(0))
            prepare_audio.assert_not_called()
            self.assertNotIn("2:a", popen.call_args.args[0])

    def test_cancellation_at_ffmpeg_exit_preserves_existing_output(self) -> None:
        token = CancellationToken()

        class CancellingProcess(FakeFfmpegProcess):
            def wait(self, timeout=None):
                token.cancel()
                return 0

        with TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "result.mp4"
            output.write_bytes(b"existing output")
            with self.assertRaises(RenderCancelled):
                self.compose_test_video(root, output, CancellingProcess(0), cancel_check=token.cancelled)
            self.assertEqual(output.read_bytes(), b"existing output")
            self.assertEqual(list(root.glob(".result.*.mp4")), [])

    def test_redirected_progress_uses_newlines_without_ansi(self) -> None:
        output = io.StringIO()
        with patch("trivia_countdown.lib.progress.sys.stderr", output):
            reporter = ProgressReporter(enabled=True)
            reporter.update_fraction("Rendering overlays", 0.5, "1/2", 0.0)
            reporter.complete_phase("Rendering overlays", 0.0)
        self.assertNotIn("\r", output.getvalue())
        self.assertNotIn("\033", output.getvalue())
        self.assertEqual(len(output.getvalue().splitlines()), 2)

    def test_frozen_windows_processes_hide_child_consoles(self) -> None:
        with patch("trivia_countdown.lib.video.os.name", "nt"), patch(
            "trivia_countdown.lib.video.is_frozen", return_value=True
        ), patch("trivia_countdown.lib.video.subprocess.CREATE_NO_WINDOW", 0x08000000, create=True):
            self.assertEqual(windows_subprocess_kwargs(), {"creationflags": 0x08000000})

    def test_options_reject_nonfinite_and_invalid_cross_fields(self) -> None:
        with self.assertRaisesRegex(ValueError, "finite"):
            validate_options(RenderOptions(question_duration=math.nan))
        with self.assertRaisesRegex(ValueError, "flash duration"):
            validate_options(RenderOptions(answer_flash_duration=3.0, answer_duration=2.0))
        with self.assertRaisesRegex(ValueError, "fade"):
            validate_options(RenderOptions(mid_question_fade=3.0, answer_duration=2.0))

    def test_seeded_question_order_is_repeatable(self) -> None:
        with TemporaryDirectory() as directory:
            csv_file = self.write_csv(Path(directory))
            options = RenderOptions(randomize=True, seed=19)
            first_order = load_questions(csv_file, options)
            second_order = load_questions(csv_file, options)
        self.assertEqual(first_order, second_order)

    def test_question_image_marks_only_the_correct_answer(self) -> None:
        dimensions = VideoDimensions(960, 540)
        question = TriviaQuestion("Question", ("One", "Two", "Three", "Four"), 2)
        image = render_question_image(question, dimensions, reveal_answer=True)
        layout = build_panel_layout(dimensions)
        first_box = layout.answer_boxes[0]
        second_box = layout.answer_boxes[1]
        self.assertEqual(image.getpixel((first_box[0] + 12, first_box[1] + 12))[:3], (11, 34, 82))
        self.assertEqual(image.getpixel((second_box[0] + 12, second_box[1] + 12))[:3], (255, 224, 36))

    def test_cancelled_overlay_render_stops_before_writing_images(self) -> None:
        token = CancellationToken()
        token.cancel()
        question = TriviaQuestion("Question", ("One", "Two", "Three", "Four"), 1)
        with TemporaryDirectory() as directory:
            with self.assertRaises(RenderCancelled):
                render_overlays(
                    [question],
                    VideoDimensions(160, 90),
                    Path(directory),
                    mid_question_fade=0,
                    video_fps=30,
                    cancel_check=token.cancelled,
                )


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg and ffprobe are required")
class VideoIntegrationTests(unittest.TestCase):
    def create_source_video(self, source: Path) -> None:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "color=c=blue:s=160x90:d=2",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(source),
            ],
            capture_output=True,
            check=True,
        )

    def prepare_overwrite_render(self, root: Path):
        source = root / "source.mp4"
        trivia = root / "trivia.csv"
        output = root / "result.mp4"
        self.create_source_video(source)
        trivia.write_text(CSV_CONTENT, encoding="utf-8")
        output.write_bytes(b"existing output")
        return prepare_render(RenderRequest(
            source, trivia, output,
            RenderOptions(
                question_duration=0.5, answer_duration=0.3,
                answer_flash_duration=0, answer_flash_interval=0,
                start_delay=0, end_early=0, fade_in_time=0,
                fade_out_time=0, mid_question_fade=0,
            ),
        ))

    def test_real_composition_cancellation_preserves_output_and_cleans_temporary_files(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            prepared = self.prepare_overwrite_render(root)
            token = CancellationToken()

            def cancel_composition(event):
                if event.phase == "Composing video":
                    token.cancel()

            def temporary_directory(**kwargs):
                return TemporaryDirectory(dir=root, **kwargs)

            with patch("trivia_countdown.lib.pipeline.TemporaryDirectory", side_effect=temporary_directory), patch(
                "trivia_countdown.lib.video.TemporaryDirectory", side_effect=temporary_directory
            ):
                with self.assertRaises(RenderCancelled):
                    run_render(prepared, progress_callback=cancel_composition, cancellation_token=token)
                self.assertTrue(token.cancelled(), "Cancellation must occur during real FFmpeg progress")
                self.assertEqual(prepared.request.output_file.read_bytes(), b"existing output")
                self.assertEqual({path.name for path in root.iterdir()}, {"source.mp4", "trivia.csv", "result.mp4"})
                run_render(prepared)
                self.assertNotEqual(prepared.request.output_file.read_bytes(), b"existing output")
                self.assertEqual({path.name for path in root.iterdir()}, {"source.mp4", "trivia.csv", "result.mp4"})

    @unittest.skipUnless(os.name == "nt", "Windows file handles deny output replacement")
    def test_real_windows_locked_output_is_preserved_and_retry_succeeds(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            prepared = self.prepare_overwrite_render(root)
            with prepared.request.output_file.open("rb"):
                with self.assertRaisesRegex(RuntimeError, "Close any application using the file"):
                    run_render(prepared)
            self.assertEqual(prepared.request.output_file.read_bytes(), b"existing output")
            self.assertEqual(list(root.glob(".result.*.mp4")), [])
            run_render(prepared)
            self.assertNotEqual(prepared.request.output_file.read_bytes(), b"existing output")
            self.assertEqual(list(root.glob(".result.*.mp4")), [])

    def test_preview_and_short_render(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.mp4"
            trivia = root / "trivia.csv"
            output = root / "result.mp4"
            trivia.write_text(CSV_CONTENT, encoding="utf-8")
            self.create_source_video(source)
            frame = extract_video_still(source, 0.5)
            self.assertEqual(frame.size, (160, 90))
            request = RenderRequest(
                source,
                trivia,
                output,
                RenderOptions(
                    question_duration=0.5,
                    answer_duration=0.3,
                    answer_flash_duration=0,
                    answer_flash_interval=0,
                    start_delay=0,
                    end_early=0,
                    fade_in_time=0,
                    fade_out_time=0,
                    mid_question_fade=0,
                ),
            )
            prepared = prepare_render(request)
            progress = []
            result = run_render(prepared, progress_callback=progress.append)
            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 0)
            self.assertGreater(result.overlay_count, 0)
            self.assertTrue(any(event.phase == "Composing video" for event in progress))

    @unittest.skipUnless(os.name == "nt", "Executes the source GUI command in PowerShell")
    def test_generated_powershell_command_renders_and_redirects_progress(self) -> None:
        from trivia_countdown.gui import TriviaCountdownApp

        try:
            window = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        try:
            window.withdraw()
            app = TriviaCountdownApp(window)
            with TemporaryDirectory(prefix="trivia-caf\u00e9's ") as directory:
                root = Path(directory)
                source = root / "source video's.mp4"
                trivia = root / "trivia questions.csv"
                output = root / "finished video's.mp4"
                trivia.write_text(CSV_CONTENT, encoding="utf-8")
                self.create_source_video(source)
                app.video_path.set(str(source))
                app.trivia_path.set(str(trivia))
                app.output_path.set(str(output))
                app.keep_overlays.set(True)
                app.overlay_directory.set(str(root / "overlay's PNGs"))
                app.randomize.set(True)
                app.seed.set("19")
                for name in app.option_values:
                    app.option_values[name].set("0")
                app.option_values["question_duration"].set("0.5")
                app.option_values["answer_duration"].set("0.3")
                command = app._build_cli_command()
                self.assertTrue(command.startswith("& 'uv' "))
                # -EncodedCommand preserves Unicode under Windows PowerShell 5.1.
                import base64
                encoded = base64.b64encode(command.encode("utf-16-le")).decode("ascii")
                result = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                    cwd=Path(__file__).resolve().parents[1],
                    capture_output=True, timeout=60,
                )
                self.assertEqual(result.returncode, 0, (result.stdout + result.stderr).decode(errors="replace"))
                self.assertTrue(output.is_file())
                self.assertGreater(output.stat().st_size, 0)
                self.assertTrue(list((root / "overlay's PNGs").glob("*.png")))
                self.assertNotIn(b"\x1b[", result.stderr)
                self.assertIn(b"Composing video", result.stderr)
        finally:
            window.destroy()

    def test_special_paths_render_with_relative_overlay_directory(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory) / "spaces unicode-cafe-\u00e9's"
            root.mkdir()
            source = root / "source video's.mp4"
            trivia = root / "trivia questions.csv"
            output = root / "output video's.mp4"
            trivia.write_text(CSV_CONTENT, encoding="utf-8")
            self.create_source_video(source)

            previous_directory = Path.cwd()
            try:
                os.chdir(root)
                request = RenderRequest(
                    source,
                    trivia,
                    output,
                    RenderOptions(
                        question_duration=0.5,
                        answer_duration=0.3,
                        answer_flash_duration=0,
                        answer_flash_interval=0,
                        start_delay=0,
                        end_early=0,
                        fade_in_time=0,
                        fade_out_time=0,
                        mid_question_fade=0,
                        overlay_dir=Path("relative overlays cafe-\u00e9's"),
                    ),
                )
                run_render(prepare_render(request))
            finally:
                os.chdir(previous_directory)

            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 0)
            self.assertTrue(list(root.glob("relative overlays cafe-\u00e9's/*.png")))

    @unittest.skipUnless(os.name == "nt", "Windows-only path qualification")
    def test_configured_unc_path_render(self) -> None:
        unc_root_text = os.environ.get("TRIVIA_COUNTDOWN_UNC_TEST_ROOT")
        if not unc_root_text:
            self.skipTest("Set TRIVIA_COUNTDOWN_UNC_TEST_ROOT to a writable UNC directory")
        if not unc_root_text.startswith("\\\\"):
            self.skipTest("TRIVIA_COUNTDOWN_UNC_TEST_ROOT must be a UNC path")
        self._render_configured_path_case(Path(unc_root_text), "UNC")

    @unittest.skipUnless(os.name == "nt", "Windows-only path qualification")
    def test_configured_long_path_render(self) -> None:
        long_path_root = os.environ.get("TRIVIA_COUNTDOWN_LONG_PATH_TEST_ROOT")
        if not long_path_root:
            self.skipTest("Set TRIVIA_COUNTDOWN_LONG_PATH_TEST_ROOT on a long-path-enabled system")
        with TemporaryDirectory(prefix="trivia_countdown_path_test_", dir=long_path_root) as directory:
            root = Path(directory)
            while len(str(root)) < 270:
                root /= "long-path-segment"
                root.mkdir()
            self._render_configured_path_case(root, "long path")

    def _render_configured_path_case(self, root: Path, label: str) -> None:
        root.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="trivia_countdown_path_test_", dir=root) as directory:
            case_root = Path(directory)
            source = case_root / f"{label} source.mp4"
            trivia = case_root / "trivia.csv"
            output = case_root / f"{label} output.mp4"
            trivia.write_text(CSV_CONTENT, encoding="utf-8")
            self.create_source_video(source)
            request = RenderRequest(
                source,
                trivia,
                output,
                RenderOptions(
                    question_duration=0.5,
                    answer_duration=0.3,
                    answer_flash_duration=0,
                    answer_flash_interval=0,
                    start_delay=0,
                    end_early=0,
                    fade_in_time=0,
                    fade_out_time=0,
                    mid_question_fade=0,
                ),
            )
            run_render(prepare_render(request))
            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 0)

    def test_cli_dry_run_validates_without_calling_run_render(self) -> None:
        from trivia_countdown import cli
        from trivia_countdown.app import PreparedRender, VideoInfo

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "countdown.mp4"
            csv_file = root / "trivia.csv"
            csv_file.write_text(CSV_CONTENT, encoding="utf-8")
            output = root / "out.mp4"
            video.write_bytes(b"fake")

            prepared = PreparedRender(
                request=RenderRequest(video, csv_file, output, RenderOptions()),
                video=VideoInfo(dimensions=VideoDimensions(1920, 1080), duration=60.0, fps=30.0),
                questions=tuple(
                    load_questions(csv_file, RenderOptions())
                ),
                validated_question_count=2,
                warnings=(),
            )
            stdout = io.StringIO()
            with (
                patch("sys.argv", ["make_trivia_countdown.py", str(video), str(csv_file), "--output", str(output), "--dry-run"]),
                patch("trivia_countdown.cli.prepare_render", return_value=prepared) as mock_prepare,
                patch("trivia_countdown.cli.run_render") as mock_render,
                patch("sys.stdout", stdout),
            ):
                exit_code = cli.main()

            self.assertEqual(exit_code, 0)
            mock_prepare.assert_called_once()
            mock_render.assert_not_called()
            self.assertIn("Dry run complete. No video was created.", stdout.getvalue())
            self.assertFalse(output.exists())

    def test_max_questions_validation_and_prepare_render_cap(self) -> None:
        from trivia_countdown.app import validate_options

        validate_options(RenderOptions(max_questions=None))
        validate_options(RenderOptions(max_questions=1))
        for invalid in (0, -3, True):
            with self.assertRaises(ValueError):
                validate_options(RenderOptions(max_questions=invalid))  # type: ignore[arg-type]

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "countdown.mp4"
            csv_file = root / "trivia.csv"
            output = root / "out.mp4"
            video.write_bytes(b"fake")
            csv_file.write_text(CSV_CONTENT, encoding="utf-8")

            with (
                patch("trivia_countdown.app.require_executable"),
                patch("trivia_countdown.app.get_video_dimensions", return_value=VideoDimensions(1920, 1080)),
                patch("trivia_countdown.app.get_video_duration", return_value=120.0),
                patch("trivia_countdown.app.get_video_fps", return_value=30.0),
            ):
                prepared = prepare_render(
                    RenderRequest(video, csv_file, output, RenderOptions(max_questions=1))
                )

            self.assertEqual(prepared.validated_question_count, 2)
            self.assertEqual(len(prepared.questions), 1)

    def test_preset_round_trip_validation_and_cli_override(self) -> None:
        from trivia_countdown import cli
        from trivia_countdown.app import PreparedRender, VideoInfo, load_preset, save_preset

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            preset_path = root / "sunday.json"
            original = RenderOptions(
                randomize=True,
                seed=42,
                max_questions=12,
                question_duration=12.5,
                answer_duration=3.0,
                answer_flash_duration=1.0,
                answer_flash_interval=0.25,
                start_delay=15.0,
                end_early=20.0,
                fade_in_time=0.4,
                fade_out_time=0.6,
                mid_question_fade=0.2,
                reencode_audio=True,
                overlay_dir=root / "ignored_local_overlays",
            )
            save_preset(preset_path, original)
            loaded = load_preset(preset_path)
            self.assertEqual(loaded.randomize, True)
            self.assertTrue(loaded.reencode_audio)
            self.assertEqual(loaded.seed, 42)
            self.assertEqual(loaded.max_questions, 12)
            self.assertEqual(loaded.question_duration, 12.5)
            self.assertEqual(loaded.start_delay, 15.0)
            self.assertIsNone(loaded.overlay_dir)

            bad_audio = root / "bad_audio.json"
            bad_audio.write_text('{"reencode_audio": "yes"}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "'reencode_audio' must be true or false"):
                load_preset(bad_audio)

            # Reject unknown keys and invalid JSON
            bad_key = root / "bad_key.json"
            bad_key.write_text('{"unknown_setting": 5}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_preset(bad_key)

            # CLI --preset applies preset values while explicit flags override them
            video = root / "countdown.mp4"
            csv_file = root / "trivia.csv"
            output = root / "out.mp4"
            video.write_bytes(b"fake")
            csv_file.write_text(CSV_CONTENT, encoding="utf-8")

            captured_requests: list[RenderRequest] = []

            def fake_prepare(req: RenderRequest) -> PreparedRender:
                captured_requests.append(req)
                return PreparedRender(
                    request=req,
                    video=VideoInfo(dimensions=VideoDimensions(1920, 1080), duration=300.0, fps=30.0),
                    questions=tuple(load_questions(csv_file, req.options)),
                    validated_question_count=2,
                    warnings=(),
                )

            stdout = io.StringIO()
            with (
                patch(
                    "sys.argv",
                    [
                        "make_trivia_countdown.py",
                        str(video),
                        str(csv_file),
                        "--output",
                        str(output),
                        "--preset",
                        str(preset_path),
                        "--duration",
                        "8.5",
                        "--dry-run",
                    ],
                ),
                patch("trivia_countdown.cli.prepare_render", side_effect=fake_prepare),
                patch("trivia_countdown.cli.run_render") as mock_render,
                patch("sys.stdout", stdout),
            ):
                exit_code = cli.main()

            self.assertEqual(exit_code, 0)
            mock_render.assert_not_called()
            self.assertEqual(len(captured_requests), 1)
            applied = captured_requests[0].options
            self.assertTrue(applied.randomize)
            self.assertEqual(applied.seed, 42)
            self.assertEqual(applied.max_questions, 12)
            self.assertEqual(applied.question_duration, 8.5)
            self.assertEqual(applied.start_delay, 15.0)

    def test_topic_and_difficulty_filtering_on_master_and_custom_csv(self) -> None:
        from trivia_countdown.app import validate_options

        with self.assertRaises(ValueError):
            validate_options(RenderOptions(min_difficulty=6, max_difficulty=3))

        master = Path(__file__).resolve().parents[1] / "sample_objects" / "master_trivia.csv"
        gospels_easy = load_questions(
            master,
            RenderOptions(topic_filter="gospels", min_difficulty=1, max_difficulty=3),
        )
        self.assertGreater(len(gospels_easy), 0)
        for q in gospels_easy:
            self.assertIsNotNone(q.topic)
            assert q.topic is not None
            self.assertIn("gospels", q.topic.lower())
            self.assertIsNotNone(q.difficulty)
            assert q.difficulty is not None
            self.assertGreaterEqual(q.difficulty, 1)
            self.assertLessEqual(q.difficulty, 3)

        # Filtering a 6-column CSV without topic/difficulty raises a clear error
        sample_5 = Path(__file__).resolve().parents[1] / "sample_objects" / "sample_of_5_trivia_questions.csv"
        with self.assertRaisesRegex(ValueError, "topic"):
            load_questions(sample_5, RenderOptions(topic_filter="science"))
        with self.assertRaisesRegex(ValueError, "difficulty"):
            load_questions(sample_5, RenderOptions(min_difficulty=1))

    def test_overlay_themes_render_distinct_palettes_and_validate(self) -> None:
        from trivia_countdown.app import validate_options
        from trivia_countdown.lib.models import TriviaQuestion
        from trivia_countdown.lib.overlays import OVERLAY_THEMES, render_question_image

        question = TriviaQuestion("Sample question?", ("A", "B", "C", "D"), 2)
        dimensions = VideoDimensions(640, 360)

        rendered_bytes = {}
        for theme_name in OVERLAY_THEMES:
            validate_options(RenderOptions(theme=theme_name))
            image = render_question_image(question, dimensions, reveal_answer=True, theme=theme_name)
            self.assertEqual(image.size, (640, 360))
            rendered_bytes[theme_name] = image.tobytes()

        # Every curated theme should produce a visually distinct overlay image
        self.assertEqual(len(set(rendered_bytes.values())), len(OVERLAY_THEMES))

        with self.assertRaisesRegex(ValueError, "Unknown overlay theme"):
            validate_options(RenderOptions(theme="neon-invalid"))


if __name__ == "__main__":
    unittest.main()
