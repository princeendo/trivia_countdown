# Christmas Trivia

[`christmas_trivia.csv`](christmas_trivia.csv) holds 135 easy-to-moderate Christmas questions for a general United States audience. It is separate from the Bible and church master collection.

| Topic | Questions |
| --- | ---: |
| Christmas story (Bible) | 25 |
| History of Christmas practices | 22 |
| Christmas songs | 25 |
| Christmas movies and TV | 25 |
| Christmas in popular history | 18 |
| Christmas traditions and lore | 20 |

Difficulty uses the 1–10 scale from the [sample collection guide](../README.md) and stops at 6. Eight questions open with "Did you know?" and turn on a common assumption, such as the number of wise men. [`christmas_sources.csv`](christmas_sources.csv) lists a reference for every answer.

## Fill a long video

At 15 seconds per question and 5 seconds per answer, the set lasts 45 minutes. For a longer video, build a playlist that repeats the set in a fresh order each pass:

```sh
uv run python scripts/make_looped_playlist.py sample_objects/christmas/christmas_trivia.csv christmas_playlist.csv --passes 7 --min-gap 45
uv run python make_trivia_countdown.py video.mp4 christmas_playlist.csv --duration 15 --answer-duration 5
```

`--min-gap` counts questions. A gap of 45 at 20 seconds each keeps every question at least 15 minutes from its last showing. Each pass shows every question once and alternates topics. Do not add `--random` when rendering, because it would undo the playlist order. Extra passes are harmless: the renderer stops when the video is full.
