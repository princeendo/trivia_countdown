"""Command-line interface for trivia countdown video generation."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .app import (
    ProgressEvent,
    RenderOptions,
    RenderRequest,
    default_output_path,
    load_preset,
    prepare_render,
    run_render,
)
from .lib.overlays import OVERLAY_THEMES
from .lib.progress import ProgressReporter, format_duration, format_seconds


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Overlay trivia question panels onto a countdown video.",
    )
    parser.add_argument("video_file", type=Path, help="Input video file, such as mp4, mkv, or avi.")
    parser.add_argument("trivia_file", type=Path, help="CSV file containing trivia questions.")
    parser.add_argument(
        "--output",
        type=Path,
        help="Output MP4 path. Defaults to <input_stem>_trivia_countdown.mp4 next to the input video.",
    )
    parser.add_argument(
        "--preset",
        type=Path,
        help="Load timing and question-order settings from a JSON preset file. Explicit CLI flags override preset values.",
    )
    parser.add_argument(
        "--random",
        action="store_true",
        default=None,
        dest="randomize",
        help="Randomize the order of questions.",
    )
    parser.add_argument("--seed", type=int, help="Seed for repeatable randomized question order.")
    parser.add_argument(
        "--max-questions",
        type=positive_int,
        help="Maximum number of questions to render, even if the video has room for more.",
    )
    parser.add_argument(
        "--topic",
        dest="topic_filter",
        help="Filter questions by case-insensitive substring match against the optional CSV 'topic' column.",
    )
    parser.add_argument(
        "--min-difficulty",
        type=positive_int,
        help="Minimum inclusive difficulty rating from the optional CSV 'difficulty' column.",
    )
    parser.add_argument(
        "--max-difficulty",
        type=positive_int,
        help="Maximum inclusive difficulty rating from the optional CSV 'difficulty' column.",
    )
    parser.add_argument(
        "--duration",
        type=positive_float,
        default=None,
        help="Seconds to show each question before revealing the answer. Accepts decimals. Default: 10.",
    )
    parser.add_argument(
        "--answer-duration",
        type=positive_float,
        default=None,
        help="Approximate seconds to highlight the correct answer. Accepts decimals. Default: 2.5.",
    )
    parser.add_argument(
        "--answer-flash-duration",
        type=nonnegative_float,
        default=None,
        help=(
            "Seconds for the answer to alternate between normal and highlighted before staying solid. "
            "Accepts decimals. Use 0 to disable blinking. Default: 1.5."
        ),
    )
    parser.add_argument(
        "--answer-flash-interval",
        type=nonnegative_float,
        default=None,
        help=(
            "Seconds between answer flash state changes. Accepts decimals. "
            "Use 0 to disable blinking. Default: 0.2."
        ),
    )
    parser.add_argument(
        "--start-delay",
        type=nonnegative_float,
        default=None,
        help="Seconds to wait before showing the first trivia overlay. Accepts decimals. Default: 10.",
    )
    parser.add_argument(
        "--end-early",
        type=nonnegative_float,
        default=None,
        help="Seconds before video end when trivia overlays must finish. Accepts decimals. Default: 15.",
    )
    parser.add_argument(
        "--fade-in-time",
        type=nonnegative_float,
        default=None,
        help="Seconds for the first trivia overlay to fade in. Accepts decimals. Use 0 to disable. Default: 0.5.",
    )
    parser.add_argument(
        "--fade-out-time",
        type=nonnegative_float,
        default=None,
        help="Seconds for the last trivia overlay to fade out. Accepts decimals. Use 0 to disable. Default: 0.5.",
    )
    parser.add_argument(
        "--mid-question-fade",
        type=nonnegative_float,
        default=None,
        help="Seconds to crossfade between questions. Accepts decimals. Use 0 to disable. Default: 0.3.",
    )
    parser.add_argument(
        "--theme",
        choices=tuple(OVERLAY_THEMES),
        default=None,
        help=f"Overlay color theme ({', '.join(OVERLAY_THEMES)}). Default: classic.",
    )
    parser.add_argument(
        "--reencode-audio",
        action="store_true",
        default=None,
        help="Re-encode the audio as AAC. By default, audio in an MP4-compatible format "
        "(such as AAC, MP3 or Opus) is copied unchanged and other formats are converted to AAC.",
    )
    parser.add_argument(
        "--overlay-dir",
        type=Path,
        help="Persist generated overlay PNGs in this directory for inspection.",
    )
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="Disable live progress updates. Final timing summaries are still shown.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate inputs, inspect video capacity, and print the render plan without creating a video.",
    )
    return parser.parse_args()


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not an integer") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("value must be greater than 0")
    return parsed


def positive_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not a number") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("value must be greater than 0")
    return parsed


def nonnegative_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{value!r} is not a number") from exc
    if parsed < 0:
        raise argparse.ArgumentTypeError("value must be greater than or equal to 0")
    return parsed


def main() -> int:
    total_start = time.monotonic()
    args = parse_args()
    output = args.output or default_output_path(args.video_file)
    progress_reporter = ProgressReporter(enabled=not args.no_progress)

    try:
        base = load_preset(args.preset) if args.preset else RenderOptions()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    options = RenderOptions(
        randomize=base.randomize if args.randomize is None else args.randomize,
        seed=base.seed if args.seed is None else args.seed,
        max_questions=base.max_questions if args.max_questions is None else args.max_questions,
        topic_filter=base.topic_filter if args.topic_filter is None else (args.topic_filter.strip() or None),
        min_difficulty=base.min_difficulty if args.min_difficulty is None else args.min_difficulty,
        max_difficulty=base.max_difficulty if args.max_difficulty is None else args.max_difficulty,
        question_duration=base.question_duration if args.duration is None else args.duration,
        answer_duration=base.answer_duration if args.answer_duration is None else args.answer_duration,
        answer_flash_duration=(
            base.answer_flash_duration if args.answer_flash_duration is None else args.answer_flash_duration
        ),
        answer_flash_interval=(
            base.answer_flash_interval if args.answer_flash_interval is None else args.answer_flash_interval
        ),
        start_delay=base.start_delay if args.start_delay is None else args.start_delay,
        end_early=base.end_early if args.end_early is None else args.end_early,
        fade_in_time=base.fade_in_time if args.fade_in_time is None else args.fade_in_time,
        fade_out_time=base.fade_out_time if args.fade_out_time is None else args.fade_out_time,
        mid_question_fade=base.mid_question_fade if args.mid_question_fade is None else args.mid_question_fade,
        theme=base.theme if args.theme is None else args.theme,
        reencode_audio=base.reencode_audio if args.reencode_audio is None else args.reencode_audio,
        overlay_dir=args.overlay_dir,
    )

    try:
        prepared = prepare_render(RenderRequest(args.video_file, args.trivia_file, output, options))
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    for warning in prepared.warnings:
        print(f"warning: {warning}", file=sys.stderr)

    print(f"Validated {prepared.validated_question_count} trivia question(s).")
    print(f"Input video: {args.video_file}")
    print(f"Video dimensions: {prepared.video.dimensions.width}x{prepared.video.dimensions.height}")
    print(f"Video duration: {prepared.video.duration:.1f}s")
    print(f"Video FPS: {prepared.video.fps:.3f}")
    print(f"Output video: {output}")
    if args.preset:
        print(f"Preset file: {args.preset}")
    print(f"Question duration: {format_seconds(options.question_duration)}")
    print(f"Answer highlight duration: approximately {format_seconds(options.answer_duration)}")
    print(f"Answer flash duration: {format_seconds(options.answer_flash_duration)}")
    print(f"Answer flash interval: {format_seconds(options.answer_flash_interval)}")
    print(f"Start delay: {format_seconds(options.start_delay)}")
    print(f"End early: {format_seconds(options.end_early)}")
    print(f"Fade in time: {format_seconds(options.fade_in_time)}")
    print(f"Fade out time: {format_seconds(options.fade_out_time)}")
    print(f"Mid-question fade: {format_seconds(options.mid_question_fade)}")
    print(f"Overlay theme: {options.theme}")
    print(f"Audio: {'re-encode as AAC' if options.reencode_audio else 'copy when MP4-compatible, otherwise AAC'}")
    if options.randomize:
        seed_note = f" with seed {options.seed}" if options.seed is not None else ""
        print(f"Question order: randomized{seed_note}")
    else:
        print("Question order: CSV order")
    if options.max_questions is not None:
        print(f"Max questions limit: {options.max_questions}")
    if options.topic_filter:
        print(f"Topic filter: {options.topic_filter}")
    if options.min_difficulty is not None or options.max_difficulty is not None:
        low = options.min_difficulty if options.min_difficulty is not None else "any"
        high = options.max_difficulty if options.max_difficulty is not None else "any"
        print(f"Difficulty range: {low} to {high}")
    if len(prepared.questions) < prepared.validated_question_count:
        reason = "max questions limit and video length" if options.max_questions is not None else "video length"
        print(
            f"Using {len(prepared.questions)} of {prepared.validated_question_count} question(s) based on {reason}."
        )
    else:
        print(f"Using all {len(prepared.questions)} question(s).")
    sys.stdout.flush()

    if args.dry_run:
        print("Dry run complete. No video was created.")
        return 0

    phase_starts: dict[str, float] = {}

    def report_progress(event: ProgressEvent) -> None:
        phase_start = phase_starts.setdefault(event.phase, time.monotonic())
        progress_reporter.update_fraction(event.phase, event.fraction, event.detail, phase_start)
        if event.fraction >= 1:
            progress_reporter.complete_phase(event.phase, phase_start)
            phase_starts.pop(event.phase, None)

    try:
        result = run_render(prepared, progress_callback=report_progress)
    except (OSError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if result.persisted_overlay_dir:
        print(
            f"Rendered {result.overlay_count} overlay image(s) in {result.persisted_overlay_dir} "
            f"in {format_duration(result.timings.overlay_seconds)}."
        )
    else:
        print(
            f"Rendered {result.overlay_count} temporary overlay image(s) "
            f"in {format_duration(result.timings.overlay_seconds)}."
        )
    print(f"Composed video in {format_duration(result.timings.compose_seconds)}.")
    print(f"Created MP4: {output}")
    print(f"Total time: {format_duration(time.monotonic() - total_start)}.")
    return 0
