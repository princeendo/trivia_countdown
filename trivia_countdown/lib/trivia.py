"""Trivia CSV parsing and question ordering."""

from __future__ import annotations

import csv
import random
from pathlib import Path
from typing import Optional

from .models import REQUIRED_COLUMNS, TriviaQuestion


def load_trivia(path: Path) -> list[TriviaQuestion]:
    with path.open("r", newline="", encoding="utf-8-sig") as trivia_file:
        reader = csv.DictReader(trivia_file)
        fieldnames = reader.fieldnames or []

        if not fieldnames:
            raise ValueError("Trivia CSV is empty")

        missing_columns = [column for column in REQUIRED_COLUMNS if column not in fieldnames]
        if missing_columns:
            raise ValueError(f"Trivia CSV is missing required columns: {', '.join(missing_columns)}")

        questions = [
            parse_trivia_row(row_number, row)
            for row_number, row in enumerate(reader, start=2)
            if any((row.get(column) or "").strip() for column in fieldnames)
        ]

    if not questions:
        raise ValueError("Trivia CSV does not contain any questions")
    return questions


def parse_trivia_row(row_number: int, row: dict[str, str]) -> TriviaQuestion:
    text_values = {column: (row.get(column) or "").strip() for column in REQUIRED_COLUMNS}
    empty_columns = [column for column, value in text_values.items() if not value]
    if empty_columns:
        raise ValueError(f"Row {row_number} has empty required columns: {', '.join(empty_columns)}")

    try:
        correct_answer = int(text_values["correct_answer"])
    except ValueError as exc:
        raise ValueError(f"Row {row_number} correct_answer must be an integer from 1 to 4") from exc

    if correct_answer not in {1, 2, 3, 4}:
        raise ValueError(f"Row {row_number} correct_answer must be an integer from 1 to 4")

    raw_topic = (row.get("topic") or "").strip()
    topic = raw_topic or None
    raw_difficulty = (row.get("difficulty") or "").strip()
    difficulty: Optional[int] = None
    if raw_difficulty:
        try:
            difficulty = int(raw_difficulty)
        except ValueError:
            difficulty = None

    return TriviaQuestion(
        question=text_values["question"],
        answers=(
            text_values["answer_1"],
            text_values["answer_2"],
            text_values["answer_3"],
            text_values["answer_4"],
        ),
        correct_answer=correct_answer,
        topic=topic,
        difficulty=difficulty,
    )


def filter_questions(
    questions: list[TriviaQuestion],
    *,
    topic: Optional[str] = None,
    min_difficulty: Optional[int] = None,
    max_difficulty: Optional[int] = None,
) -> list[TriviaQuestion]:
    """Filter questions by optional case-insensitive topic substring and inclusive difficulty bounds."""
    filtered = list(questions)
    cleaned_topic = (topic or "").strip()
    if cleaned_topic:
        if not any(q.topic for q in filtered):
            raise ValueError("Cannot filter by topic: CSV does not contain any 'topic' values")
        needle = cleaned_topic.casefold()
        filtered = [q for q in filtered if q.topic and needle in q.topic.casefold()]

    if min_difficulty is not None or max_difficulty is not None:
        if not any(q.difficulty is not None for q in questions):
            raise ValueError("Cannot filter by difficulty: CSV does not contain numeric 'difficulty' values")
        filtered = [
            q
            for q in filtered
            if q.difficulty is not None
            and (min_difficulty is None or q.difficulty >= min_difficulty)
            and (max_difficulty is None or q.difficulty <= max_difficulty)
        ]

    if (cleaned_topic or min_difficulty is not None or max_difficulty is not None) and not filtered:
        raise ValueError("No trivia questions match the selected topic/difficulty filters")
    return filtered


def order_questions(
    questions: list[TriviaQuestion],
    *,
    randomize: bool,
    seed: Optional[int],
) -> list[TriviaQuestion]:
    ordered = list(questions)
    if randomize:
        rng = random.Random(seed)
        rng.shuffle(ordered)
    return ordered


def max_full_questions_for_video(
    video_duration: float,
    question_duration: float,
    answer_duration: float,
    *,
    start_delay: float,
    end_early: float,
) -> int:
    available_duration = video_duration - start_delay - end_early
    if available_duration <= 0:
        return 0
    segment_duration = question_duration + answer_duration
    return int(available_duration // segment_duration)
