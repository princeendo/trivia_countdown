# Backlog

## Loop questions to fill a long video

Recorded on 2026-12-17.

The renderer stops when the CSV runs out, so a video longer than the question set ends with no trivia. The interim answer is `scripts/make_looped_playlist.py`, which writes a pre-expanded playlist CSV (see `sample_objects/christmas/README.md`).

Build this into the app:

- Add a loop option to the CLI, GUI, and presets that repeats the question set until the video is full.
- Reshuffle each pass, and add a minimum repeat gap given in minutes rather than a question count.
- Keep consecutive questions on different topics when the CSV has a `topic` column.
- Move `build_playlist` from the script into `trivia_countdown/lib/trivia.py`, cover it in `tests/test_app.py`, and reduce the script to a thin wrapper or remove it.
- Update `README.md` and `docs/03-usage-and-reference.md`.
