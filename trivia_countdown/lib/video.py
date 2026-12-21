"""Video probing and ffmpeg composition helpers."""

from __future__ import annotations

import json
import locale
import math
import os
import subprocess
import threading
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory, mkstemp
from typing import Callable, Optional

from PIL import Image

from ..resources import executable_path, is_frozen
from .cancellation import RenderCancelled, check_cancelled
from .models import RenderedOverlay, VideoDimensions


def require_executable(name: str) -> None:
    executable_path(name)


def windows_subprocess_kwargs() -> dict[str, int]:
    if os.name == "nt" and is_frozen():
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def text_subprocess_kwargs() -> dict[str, object]:
    return {
        "encoding": locale.getpreferredencoding(False),
        "errors": "replace",
        **windows_subprocess_kwargs(),
    }


def validate_input_paths(video_file: Path, trivia_file: Path) -> None:
    if not video_file.is_file():
        raise ValueError(f"Video file does not exist: {video_file}")
    if not trivia_file.is_file():
        raise ValueError(f"Trivia CSV does not exist: {trivia_file}")


def get_video_dimensions(video_file: Path) -> VideoDimensions:
    command = [
        str(executable_path("ffprobe")),
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height",
        "-of",
        "json",
        str(video_file),
    ]
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
        **text_subprocess_kwargs(),
    )
    if result.returncode != 0:
        message = result.stderr.strip() or "ffprobe failed to inspect the input video"
        raise RuntimeError(message)

    try:
        streams = json.loads(result.stdout).get("streams", [])
        width = int(streams[0]["width"])
        height = int(streams[0]["height"])
    except (IndexError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError("Could not determine input video dimensions") from exc

    if width <= 0 or height <= 0:
        raise RuntimeError("Input video dimensions must be greater than zero")
    return VideoDimensions(width=width, height=height)


def get_video_duration(video_file: Path) -> float:
    command = [
        str(executable_path("ffprobe")),
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(video_file),
    ]
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
        **text_subprocess_kwargs(),
    )
    if result.returncode != 0:
        message = result.stderr.strip() or "ffprobe failed to inspect the input video duration"
        raise RuntimeError(message)

    try:
        duration = float(result.stdout.strip())
    except ValueError as exc:
        raise RuntimeError("Could not determine input video duration") from exc

    if duration <= 0:
        raise RuntimeError("Input video duration must be greater than zero")
    return duration


def parse_frame_rate(value: object) -> Optional[float]:
    if not isinstance(value, str) or not value:
        return None
    try:
        if "/" in value:
            numerator_text, denominator_text = value.split("/", 1)
            denominator = float(denominator_text)
            if denominator == 0:
                return None
            frame_rate = float(numerator_text) / denominator
        else:
            frame_rate = float(value)
    except ValueError:
        return None

    if not math.isfinite(frame_rate) or frame_rate <= 0:
        return None
    return frame_rate


def get_video_fps(video_file: Path) -> float:
    command = [
        str(executable_path("ffprobe")),
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=avg_frame_rate,r_frame_rate",
        "-of",
        "json",
        str(video_file),
    ]
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
        **text_subprocess_kwargs(),
    )
    if result.returncode != 0:
        message = result.stderr.strip() or "ffprobe failed to inspect the input video FPS"
        raise RuntimeError(message)

    try:
        stream = json.loads(result.stdout).get("streams", [])[0]
    except (IndexError, TypeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Could not determine input video FPS") from exc

    for key in ("avg_frame_rate", "r_frame_rate"):
        frame_rate = parse_frame_rate(stream.get(key))
        if frame_rate is not None:
            return frame_rate

    raise RuntimeError("Could not determine input video FPS")


def extract_video_still(video_file: Path, timestamp: float) -> Image.Image:
    """Return a PNG-decoded frame suitable for a static UI preview."""
    if not math.isfinite(timestamp) or timestamp < 0:
        raise ValueError("Preview timestamp must be a finite non-negative number")
    result = subprocess.run(
        [
            str(executable_path("ffmpeg")),
            "-nostdin",
            "-v",
            "error",
            "-ss",
            f"{timestamp:.3f}",
            "-i",
            str(video_file),
            "-frames:v",
            "1",
            "-f",
            "image2pipe",
            "-vcodec",
            "png",
            "pipe:1",
        ],
        capture_output=True,
        check=False,
        **windows_subprocess_kwargs(),
    )
    if result.returncode != 0:
        message = result.stderr.decode(locale.getpreferredencoding(False), errors="replace").strip()
        message = message or "ffmpeg failed to extract a preview frame"
        raise RuntimeError(message)
    try:
        with Image.open(BytesIO(result.stdout)) as frame:
            return frame.convert("RGBA")
    except OSError as exc:
        raise RuntimeError("Could not decode the preview frame") from exc


def parse_ffmpeg_time(value: str) -> Optional[float]:
    parts = value.split(":")
    if len(parts) != 3:
        return None
    try:
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = float(parts[2])
    except ValueError:
        return None
    return hours * 3600 + minutes * 60 + seconds


def quote_ffconcat_path(path: Path) -> str:
    return path.as_posix().replace("'", r"'\''")


def build_overlay_schedule(
    overlay_paths: list[RenderedOverlay],
    *,
    blank_overlay_path: Path,
    question_duration: float,
    answer_duration: float,
    answer_flash_duration: float,
    answer_flash_interval: float,
    start_delay: float,
    video_duration: float,
) -> list[tuple[Path, float]]:
    schedule: list[tuple[Path, float]] = []
    elapsed = 0.0

    def add_overlay_window(path: Path, duration: float) -> None:
        nonlocal elapsed
        if duration <= 0:
            return
        schedule.append((path, duration))
        elapsed += duration

    if start_delay > 0:
        add_overlay_window(blank_overlay_path, start_delay)

    for overlay in overlay_paths:
        add_overlay_window(overlay.normal_path, question_duration)

        transition_duration = sum(frame.duration for frame in overlay.transition_frames)
        answer_display_duration = max(0.0, answer_duration - transition_duration)

        flash_end = min(answer_flash_duration, answer_display_duration)
        flash_enabled = answer_flash_duration > 0 and answer_flash_interval > 0
        if flash_enabled and flash_end > 0:
            flash_window_duration = flash_end
            flash_chunk_count = max(1, int(flash_window_duration // answer_flash_interval))
            flash_chunk_duration = flash_window_duration / flash_chunk_count
            flash_start_time = 0.0
            chunk_index = 0

            while flash_start_time < flash_end:
                chunk_end_time = min(flash_start_time + flash_chunk_duration, flash_end)
                use_reveal_overlay = chunk_index % 2 == 1 or chunk_end_time >= answer_display_duration
                add_overlay_window(
                    overlay.reveal_path if use_reveal_overlay else overlay.normal_path,
                    chunk_end_time - flash_start_time,
                )
                flash_start_time = chunk_end_time
                chunk_index += 1
        else:
            flash_end = 0.0

        add_overlay_window(overlay.reveal_path, answer_display_duration - flash_end)
        for frame in overlay.transition_frames:
            add_overlay_window(frame.path, frame.duration)

    if elapsed < video_duration:
        add_overlay_window(blank_overlay_path, video_duration - elapsed)

    return schedule


def write_overlay_concat_file(schedule: list[tuple[Path, float]], concat_file: Path) -> None:
    lines = ["ffconcat version 1.0"]
    for path, duration in schedule:
        lines.append(f"file '{quote_ffconcat_path(path.resolve())}'")
        lines.append(f"duration {duration:.6f}")
    if schedule:
        lines.append(f"file '{quote_ffconcat_path(schedule[-1][0].resolve())}'")
    concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_filter_graph(
    *,
    video_fps: float,
    fade_in_start: float,
    fade_in_duration: float,
    fade_out_start: float,
    fade_out_duration: float,
) -> str:
    overlay_filters = ["setpts=PTS-STARTPTS", "format=rgba"]
    if fade_in_duration > 0 or fade_out_duration > 0:
        overlay_filters.append(f"fps=fps={video_fps:.6f}:start_time=0")
    if fade_in_duration > 0:
        overlay_filters.append(
            f"fade=t=in:st={fade_in_start:.6f}:d={fade_in_duration:.6f}:alpha=1"
        )
    if fade_out_duration > 0:
        overlay_filters.append(
            f"fade=t=out:st={fade_out_start:.6f}:d={fade_out_duration:.6f}:alpha=1"
        )

    filters = [
        "[0:v]format=rgba[base]",
        f"[1:v]{','.join(overlay_filters)}[overlay]",
        "[base][overlay]overlay=0:0:format=auto:eof_action=pass,format=yuv420p[vout]",
    ]

    return ";".join(filters)


# Audio codecs the MP4 muxer accepts, so they can be copied without re-encoding.
MP4_AUDIO_CODECS = frozenset({"aac", "mp3", "opus", "flac", "alac", "ac3", "eac3"})


def probe_audio_codecs(media_file: Path) -> list[str]:
    """Return the codec name of each audio stream, in order; empty when there is no audio."""
    result = subprocess.run(
        [
            str(executable_path("ffprobe")),
            "-v",
            "error",
            "-select_streams",
            "a",
            "-show_entries",
            "stream=codec_name",
            "-of",
            "csv=p=0",
            str(media_file),
        ],
        capture_output=True,
        text=True,
        check=False,
        **text_subprocess_kwargs(),
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"ffprobe failed to inspect the audio in {media_file}")
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def probe_audio_duration(media_file: Path) -> str:
    """Return the first audio stream's duration as ffprobe prints it: '' with no audio, 'N/A' if unknown."""
    result = subprocess.run(
        [
            str(executable_path("ffprobe")),
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=duration",
            "-of",
            "csv=p=0",
            str(media_file),
        ],
        capture_output=True,
        text=True,
        check=False,
        **text_subprocess_kwargs(),
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"ffprobe failed to inspect the audio in {media_file}")
    return result.stdout.strip()


def prepare_audio_track(video_file: Path, audio_file: Path, video_duration: float, *, copy: bool) -> float:
    """Copy or AAC-encode the source audio on its own and return its duration in seconds."""
    result = subprocess.run(
        [
            str(executable_path("ffmpeg")),
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-i",
            str(video_file),
            "-map",
            "0:a",
            "-vn",
            *(["-c:a", "copy"] if copy else ["-c:a", "aac", "-b:a", "192k"]),
            "-t",
            f"{video_duration:.3f}",
            str(audio_file),
        ],
        capture_output=True,
        text=True,
        check=False,
        **text_subprocess_kwargs(),
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "ffmpeg failed to prepare the input audio")
    try:
        return float(probe_audio_duration(audio_file))
    except ValueError as exc:
        raise RuntimeError("Could not determine the prepared audio duration") from exc


def compose_video(
    video_file: Path,
    output_file: Path,
    overlay_paths: list[RenderedOverlay],
    dimensions: VideoDimensions,
    *,
    video_duration: float,
    video_fps: float,
    question_duration: float,
    answer_duration: float,
    answer_flash_duration: float,
    answer_flash_interval: float,
    start_delay: float,
    fade_in_time: float,
    fade_out_time: float,
    reencode_audio: bool = False,
    progress_callback: Optional[Callable[[float], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
) -> None:
    output_file.parent.mkdir(parents=True, exist_ok=True)
    check_cancelled(cancel_check)
    trivia_overlay_duration = len(overlay_paths) * (question_duration + answer_duration)
    trivia_end = start_delay + trivia_overlay_duration
    fade_in_duration = min(fade_in_time, trivia_overlay_duration)
    fade_out_duration = min(fade_out_time, trivia_overlay_duration)
    fade_out_start = trivia_end - fade_out_duration

    with TemporaryDirectory(prefix="trivia_countdown_compose_") as compose_directory:
        compose_directory_path = Path(compose_directory)
        blank_overlay_path = compose_directory_path / "blank_overlay.png"
        Image.new(
            "RGBA",
            (dimensions.width, dimensions.height),
            (0, 0, 0, 0),
        ).save(blank_overlay_path)
        concat_file = compose_directory_path / "overlay_timeline.ffconcat"
        write_overlay_concat_file(
            build_overlay_schedule(
                overlay_paths,
                blank_overlay_path=blank_overlay_path,
                question_duration=question_duration,
                answer_duration=answer_duration,
                answer_flash_duration=answer_flash_duration,
                answer_flash_interval=answer_flash_interval,
                start_delay=start_delay,
                video_duration=video_duration,
            ),
            concat_file,
        )

        # Audio is prepared in its own quick pass and copied into the slow video pass: during a
        # multi-hour 4K render, audio encoded inside that pass stopped at 2h06m while video continued.
        audio_file: Optional[Path] = None
        expected_audio_duration = 0.0
        audio_codecs = probe_audio_codecs(video_file)
        if audio_codecs:
            audio_file = compose_directory_path / "audio.mp4"
            copy = not reencode_audio and all(codec in MP4_AUDIO_CODECS for codec in audio_codecs)
            expected_audio_duration = prepare_audio_track(video_file, audio_file, video_duration, copy=copy)
            check_cancelled(cancel_check)

        file_descriptor, partial_output_name = mkstemp(
            prefix=f".{output_file.stem}.",
            suffix=".mp4",
            dir=output_file.parent,
        )
        os.close(file_descriptor)
        partial_output = Path(partial_output_name)
        command = [
            str(executable_path("ffmpeg")),
            "-nostdin",
            "-y",
            "-i",
            str(video_file),
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
        ]
        if audio_file:
            command.extend(["-i", str(audio_file)])

        command.extend(
            [
                "-filter_complex",
                build_filter_graph(
                    video_fps=video_fps,
                    fade_in_start=start_delay,
                    fade_in_duration=fade_in_duration,
                    fade_out_start=fade_out_start,
                    fade_out_duration=fade_out_duration,
                ),
                "-map",
                "[vout]",
                *(["-map", "2:a"] if audio_file else []),
                "-map_metadata",
                "0",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "copy",
                "-t",
                f"{video_duration:.3f}",
                "-progress",
                "pipe:1",
                "-nostats",
                "-movflags",
                "+faststart",
                str(partial_output),
            ]
        )
        process: Optional[subprocess.Popen[str]] = None
        stderr_thread: Optional[threading.Thread] = None
        stderr_lines: list[str] = []
        try:
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                **text_subprocess_kwargs(),
            )

            def collect_stderr() -> None:
                assert process is not None and process.stderr is not None
                for line in process.stderr:
                    stderr_lines.append(line)

            stderr_thread = threading.Thread(target=collect_stderr, daemon=True)
            stderr_thread.start()

            assert process.stdout is not None
            last_reported_seconds = -1.0
            for raw_line in process.stdout:
                if cancel_check and cancel_check():
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                    raise RenderCancelled("Render cancelled")
                line = raw_line.strip()
                if not line or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                encoded_seconds: Optional[float] = None
                if key in {"out_time_ms", "out_time_us"}:
                    try:
                        encoded_seconds = int(value) / 1_000_000
                    except ValueError:
                        encoded_seconds = None
                elif key == "out_time":
                    encoded_seconds = parse_ffmpeg_time(value)

                if (
                    encoded_seconds is not None
                    and progress_callback
                    and encoded_seconds > last_reported_seconds
                ):
                    last_reported_seconds = encoded_seconds
                    progress_callback(min(video_duration, encoded_seconds))

            return_code = process.wait()
            if return_code != 0:
                message = "".join(stderr_lines).strip() or "ffmpeg failed while composing the output video"
                raise RuntimeError(message)
            check_cancelled(cancel_check)
            if audio_file:
                try:
                    written_duration = float(probe_audio_duration(partial_output))
                except ValueError:  # '' or 'N/A': the output has no measurable audio
                    written_duration = 0.0
                if written_duration < expected_audio_duration - 1:
                    log = "".join(stderr_lines[-40:]).strip()
                    raise RuntimeError(
                        f"The output audio stops at {written_duration:.1f}s of an expected "
                        f"{expected_audio_duration:.1f}s, so the video was not saved.\n{log}"
                    )
            try:
                partial_output.replace(output_file)
            except PermissionError as exc:
                raise RuntimeError(
                    f"Could not replace output file {output_file}. Close any application using the file and try again."
                ) from exc
        finally:
            if process and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
            if stderr_thread:
                stderr_thread.join()
            if process and process.stdout:
                process.stdout.close()
            if process and process.stderr:
                process.stderr.close()
            try:
                partial_output.unlink(missing_ok=True)
            except OSError:
                pass
