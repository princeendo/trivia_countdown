"""Shared application services for command-line and desktop interfaces."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any, Callable, Optional

from .lib.cancellation import CancellationToken
from .lib.models import RenderTimings, TriviaQuestion, VideoDimensions
from .lib.overlays import DEFAULT_THEME, OVERLAY_THEMES, get_overlay_theme
from .lib.pipeline import render_and_compose
from .lib.trivia import filter_questions, load_trivia, max_full_questions_for_video, order_questions
from .lib.video import (
    get_video_dimensions,
    get_video_duration,
    get_video_fps,
    require_executable,
    validate_input_paths,
)


@dataclass(frozen=True)
class RenderOptions:
    randomize: bool = False
    seed: Optional[int] = None
    max_questions: Optional[int] = None
    topic_filter: Optional[str] = None
    min_difficulty: Optional[int] = None
    max_difficulty: Optional[int] = None
    question_duration: float = 10.0
    answer_duration: float = 2.5
    answer_flash_duration: float = 1.5
    answer_flash_interval: float = 0.2
    start_delay: float = 10.0
    end_early: float = 15.0
    fade_in_time: float = 0.5
    fade_out_time: float = 0.5
    mid_question_fade: float = 0.3
    theme: str = DEFAULT_THEME
    reencode_audio: bool = False
    overlay_dir: Optional[Path] = None


@dataclass(frozen=True)
class RenderRequest:
    video_file: Path
    trivia_file: Path
    output_file: Path
    options: RenderOptions


@dataclass(frozen=True)
class VideoInfo:
    dimensions: VideoDimensions
    duration: float
    fps: float


@dataclass(frozen=True)
class PreparedRender:
    request: RenderRequest
    video: VideoInfo
    questions: tuple[TriviaQuestion, ...]
    validated_question_count: int
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class ProgressEvent:
    phase: str
    fraction: float
    detail: str


@dataclass(frozen=True)
class RenderResult:
    overlay_count: int
    persisted_overlay_dir: Optional[Path]
    timings: RenderTimings


ProgressCallback = Callable[[ProgressEvent], None]


def default_output_path(video_file: Path) -> Path:
    return video_file.with_name(f"{video_file.stem}_trivia_countdown.mp4")


def _validate_finite(value: float, name: str, *, positive: bool) -> None:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if positive and value <= 0:
        raise ValueError(f"{name} must be greater than 0")
    if not positive and value < 0:
        raise ValueError(f"{name} must be greater than or equal to 0")


def validate_options(options: RenderOptions) -> None:
    _validate_finite(options.question_duration, "Question duration", positive=True)
    _validate_finite(options.answer_duration, "Answer duration", positive=True)
    for value, name in (
        (options.answer_flash_duration, "Answer flash duration"),
        (options.answer_flash_interval, "Answer flash interval"),
        (options.start_delay, "Start delay"),
        (options.end_early, "End early"),
        (options.fade_in_time, "Fade in time"),
        (options.fade_out_time, "Fade out time"),
        (options.mid_question_fade, "Mid-question fade"),
    ):
        _validate_finite(value, name, positive=False)
    if options.answer_flash_duration > options.answer_duration:
        raise ValueError("Answer flash duration cannot exceed answer duration")
    if options.mid_question_fade > options.answer_duration:
        raise ValueError("Mid-question fade cannot exceed answer duration")
    if options.max_questions is not None:
        if isinstance(options.max_questions, bool) or not isinstance(options.max_questions, int) or options.max_questions <= 0:
            raise ValueError("Max questions must be a positive integer")
    for value, name in (
        (options.min_difficulty, "Min difficulty"),
        (options.max_difficulty, "Max difficulty"),
    ):
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value <= 0):
            raise ValueError(f"{name} must be a positive integer")
    if (
        options.min_difficulty is not None
        and options.max_difficulty is not None
        and options.min_difficulty > options.max_difficulty
    ):
        raise ValueError("Min difficulty cannot exceed max difficulty")
    get_overlay_theme(options.theme)


def load_questions(trivia_file: Path, options: RenderOptions) -> list[TriviaQuestion]:
    validate_options(options)
    filtered = filter_questions(
        load_trivia(trivia_file),
        topic=options.topic_filter,
        min_difficulty=options.min_difficulty,
        max_difficulty=options.max_difficulty,
    )
    return order_questions(filtered, randomize=options.randomize, seed=options.seed)


PRESET_FIELDS = (
    "randomize",
    "seed",
    "max_questions",
    "topic_filter",
    "min_difficulty",
    "max_difficulty",
    "question_duration",
    "answer_duration",
    "answer_flash_duration",
    "answer_flash_interval",
    "start_delay",
    "end_early",
    "fade_in_time",
    "fade_out_time",
    "mid_question_fade",
    "theme",
    "reencode_audio",
)


def render_options_to_dict(options: RenderOptions) -> dict[str, Any]:
    """Serialize portable RenderOptions fields (excluding machine-specific paths)."""
    validate_options(options)
    return {field: getattr(options, field) for field in PRESET_FIELDS}


def render_options_from_dict(data: dict[str, Any]) -> RenderOptions:
    """Parse and validate portable RenderOptions fields from a preset mapping."""
    if not isinstance(data, dict):
        raise ValueError("Preset file must contain a JSON object")
    unknown = sorted(set(data) - set(PRESET_FIELDS))
    if unknown:
        raise ValueError(f"Preset contains unrecognized option(s): {', '.join(unknown)}")

    defaults = RenderOptions()
    kwargs: dict[str, Any] = {field: getattr(defaults, field) for field in PRESET_FIELDS}
    for key, value in data.items():
        if key in ("randomize", "reencode_audio"):
            if not isinstance(value, bool):
                raise ValueError(f"Preset '{key}' must be true or false")
            kwargs[key] = value
        elif key == "topic_filter":
            if value is None:
                kwargs[key] = None
            elif not isinstance(value, str):
                raise ValueError("Preset 'topic_filter' must be a string or null")
            else:
                kwargs[key] = value.strip() or None
        elif key == "theme":
            if not isinstance(value, str):
                raise ValueError("Preset 'theme' must be a string")
            kwargs[key] = value
        elif key in ("seed", "max_questions", "min_difficulty", "max_difficulty"):
            if value is None:
                kwargs[key] = None
            elif isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"Preset '{key}' must be an integer or null")
            else:
                kwargs[key] = value
        else:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"Preset '{key}' must be a number")
            kwargs[key] = float(value)

    options = RenderOptions(**kwargs)
    validate_options(options)
    return options


def save_preset(path: Path, options: RenderOptions) -> None:
    """Write validated portable RenderOptions to a JSON preset file."""
    payload = render_options_to_dict(options)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def load_preset(path: Path) -> RenderOptions:
    """Load and validate a JSON preset file into RenderOptions."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid preset JSON: {exc.msg}") from exc
    return render_options_from_dict(raw)


def prepare_render(request: RenderRequest) -> PreparedRender:
    validate_options(request.options)
    validate_input_paths(request.video_file, request.trivia_file)
    if request.video_file.resolve() == request.output_file.resolve():
        raise ValueError("Output video must be different from the input video")
    require_executable("ffmpeg")
    require_executable("ffprobe")

    video = VideoInfo(
        dimensions=get_video_dimensions(request.video_file),
        duration=get_video_duration(request.video_file),
        fps=get_video_fps(request.video_file),
    )
    questions = load_questions(request.trivia_file, request.options)
    max_questions = max_full_questions_for_video(
        video.duration,
        request.options.question_duration,
        request.options.answer_duration,
        start_delay=request.options.start_delay,
        end_early=request.options.end_early,
    )
    if max_questions <= 0:
        raise ValueError("Input video is too short to show even one full trivia question")
    if request.options.max_questions is not None:
        max_questions = min(max_questions, request.options.max_questions)

    warnings: list[str] = []
    if request.options.question_duration < 1.0:
        warnings.append("Question duration is less than 1.0s and may be hard to read.")
    if request.options.answer_duration < 1.0:
        warnings.append("Answer highlight duration is less than 1.0s and may be hard to notice.")
    return PreparedRender(
        request=request,
        video=video,
        questions=tuple(questions[:max_questions]),
        validated_question_count=len(questions),
        warnings=tuple(warnings),
    )


def run_render(
    prepared: PreparedRender,
    *,
    progress_callback: Optional[ProgressCallback] = None,
    cancellation_token: Optional[CancellationToken] = None,
) -> RenderResult:
    def report(phase: str, fraction: float, detail: str) -> None:
        if progress_callback:
            progress_callback(ProgressEvent(phase, fraction, detail))

    overlay_count, persisted_overlay_dir, timings = render_and_compose(
        prepared.request.video_file,
        prepared.request.output_file,
        list(prepared.questions),
        prepared.video.dimensions,
        video_duration=prepared.video.duration,
        video_fps=prepared.video.fps,
        question_duration=prepared.request.options.question_duration,
        answer_duration=prepared.request.options.answer_duration,
        answer_flash_duration=prepared.request.options.answer_flash_duration,
        answer_flash_interval=prepared.request.options.answer_flash_interval,
        start_delay=prepared.request.options.start_delay,
        fade_in_time=prepared.request.options.fade_in_time,
        fade_out_time=prepared.request.options.fade_out_time,
        mid_question_fade=prepared.request.options.mid_question_fade,
        overlay_dir=prepared.request.options.overlay_dir,
        theme=prepared.request.options.theme,
        reencode_audio=prepared.request.options.reencode_audio,
        progress_callback=report,
        cancel_check=cancellation_token.cancelled if cancellation_token else None,
    )
    return RenderResult(overlay_count, persisted_overlay_dir, timings)
