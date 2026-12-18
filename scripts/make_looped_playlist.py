#!/usr/bin/env python3
"""Repeat a trivia CSV into one long playlist CSV for videos longer than the question set.

Each pass shows every question once in a fresh order. Consecutive questions
come from different topics where the CSV has a 'topic' column, and no question
returns within --min-gap questions of its last showing. Render the result
without --random.

    uv run python scripts/make_looped_playlist.py set.csv playlist.csv --passes 6 --min-gap 45
"""
from __future__ import annotations

import argparse
import csv
import random


def build_playlist(rows: list[dict], passes: int, min_gap: int, seed: int | None = None) -> list[dict]:
    n = len(rows)
    if passes > 1 and min_gap > n // 2:
        raise ValueError(f"--min-gap {min_gap} is too large for {n} questions (max {n // 2})")
    rng = random.Random(seed)
    last_shown: dict[int, int] = {}
    order: list[int] = []
    for _ in range(passes):
        remaining: dict[str, list[int]] = {}
        for i, row in enumerate(rows):
            remaining.setdefault(row.get("topic") or "", []).append(i)
        previous_topic = None
        while remaining:
            now = len(order)
            eligible = {
                topic: [i for i in ids if now - last_shown.get(i, -min_gap) >= min_gap]
                for topic, ids in remaining.items()
            }
            # Take from the fullest topic that isn't the one just shown, so no topic is left to clump at the end.
            choices = [t for t in eligible if eligible[t] and t != previous_topic] or [t for t in eligible if eligible[t]]
            most = max(len(remaining[t]) for t in choices)
            topic = rng.choice([t for t in choices if len(remaining[t]) == most])
            pick = rng.choice(eligible[topic])
            remaining[topic].remove(pick)
            if not remaining[topic]:
                del remaining[topic]
            last_shown[pick] = now
            order.append(pick)
            previous_topic = topic

    # Self-check: every pass is a full permutation and the repeat gap holds everywhere.
    for p in range(passes):
        assert sorted(order[p * n : (p + 1) * n]) == list(range(n))
    seen: dict[int, int] = {}
    for position, i in enumerate(order):
        assert position - seen.get(i, -min_gap) >= min_gap, f"repeat gap broken at row {position}"
        seen[i] = position
    return [rows[i] for i in order]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("trivia_file", help="Source trivia CSV.")
    parser.add_argument("output", help="Playlist CSV to write.")
    parser.add_argument("--passes", type=int, default=6, help="Times to show the whole set. Default: 6.")
    parser.add_argument(
        "--min-gap",
        type=int,
        default=0,
        help="Minimum questions between two showings of the same question. "
        "Divide the wanted minutes by the seconds per question. Default: 0.",
    )
    parser.add_argument("--seed", type=int, help="Seed for a repeatable order.")
    args = parser.parse_args()
    if args.passes < 1 or args.min_gap < 0:
        parser.error("--passes must be at least 1 and --min-gap cannot be negative")

    with open(args.trivia_file, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        rows, fields = list(reader), reader.fieldnames
    if not rows:
        parser.error(f"{args.trivia_file} has no questions")
    try:
        playlist = build_playlist(rows, args.passes, args.min_gap, args.seed)
    except ValueError as error:
        parser.error(str(error))
    with open(args.output, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(playlist)
    print(f"Wrote {len(playlist)} rows ({args.passes} passes of {len(rows)} questions) to {args.output}")


if __name__ == "__main__":
    main()
