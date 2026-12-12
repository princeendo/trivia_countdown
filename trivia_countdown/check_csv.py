"""Check a trivia CSV without loading video tools."""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

from .app import RenderOptions
from .lib.models import TriviaQuestion
from .lib.progress import format_duration
from .lib.trivia import load_trivia


def summarize_questions(questions: list[TriviaQuestion]) -> dict[str, object]:
    """Compute non-mutating editorial and timing diagnostics for validated questions."""
    defaults = RenderOptions()
    min_video_seconds = (
        defaults.start_delay
        + defaults.end_early
        + len(questions) * (defaults.question_duration + defaults.answer_duration)
    )
    answer_counts = Counter(q.correct_answer for q in questions)
    normalized_prompts = [" ".join(q.question.lower().split()) for q in questions]
    prompt_counts = Counter(normalized_prompts)
    duplicate_prompts = sum(count - 1 for count in prompt_counts.values() if count > 1)
    longest_question = max((len(q.question) for q in questions), default=0)
    longest_answer = max((len(ans) for q in questions for ans in q.answers), default=0)

    return {
        "question_count": len(questions),
        "min_video_seconds": min_video_seconds,
        "min_video_formatted": format_duration(min_video_seconds),
        "correct_answer_distribution": {str(i): answer_counts.get(i, 0) for i in range(1, 5)},
        "duplicate_question_count": duplicate_prompts,
        "longest_question_chars": longest_question,
        "longest_answer_chars": longest_answer,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Trivia CSV file")
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Show timing capacity, answer balance, duplicate prompts, and max text lengths.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output validation summary as JSON.",
    )
    args = parser.parse_args(argv)
    try:
        questions = load_trivia(args.csv)
    except (OSError, ValueError, csv.Error) as error:
        print(f"{args.csv}: {error}", file=sys.stderr)
        return 1

    if args.as_json:
        summary = summarize_questions(questions)
        summary["valid"] = True
        summary["path"] = str(args.csv)
        print(json.dumps(summary, indent=2))
        return 0

    print(f"Valid CSV. Questions: {len(questions)}")
    if args.summary:
        summary = summarize_questions(questions)
        dist = summary["correct_answer_distribution"]
        assert isinstance(dist, dict)
        print(
            f"Minimum video length (default timing): {summary['min_video_formatted']} "
            f"({summary['min_video_seconds']:.1f}s)"
        )
        print(
            "Answer positions: "
            + ", ".join(f"{pos}={dist[str(pos)]}" for pos in range(1, 5))
        )
        print(f"Duplicate prompts: {summary['duplicate_question_count']}")
        print(
            f"Max lengths: question {summary['longest_question_chars']} chars, "
            f"answer {summary['longest_answer_chars']} chars"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
