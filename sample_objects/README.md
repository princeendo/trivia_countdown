# Sample Trivia Collection

The active collection contains **919 Bible and church-related questions**. It includes 795 retained from the original CSVs, the first 100 additions, and 24 more on poetry, wisdom, and worship.

## Choose a File

| Path | Contents |
| --- | --- |
| [`master_trivia.csv`](master_trivia.csv) | All 919 questions, with repeated prompts and same-fact paraphrases consolidated. |
| [`sets/trivia_set_001.csv`](sets/trivia_set_001.csv) through [`sets/trivia_set_039.csv`](sets/trivia_set_039.csv) | 39 numbered files, each containing exactly 23 questions plus a header. |
| [`sets/trivia_remainder.csv`](sets/trivia_remainder.csv) | The remaining 22 questions plus a header. |
| [`sample_of_5_trivia_questions.csv`](sample_of_5_trivia_questions.csv) | The separate general-trivia demo used by the Mac DMG and quick-start documentation. |
| [`christmas/`](christmas/) | A separate 135-question Christmas set with its own guide, sources, and a looping recipe for long videos. |
| [`archive/`](archive/) | The 42 original batch CSVs, preserved byte-for-byte for reference. |
| [`audit/`](audit/) | Source mappings, clarification records, and references for all 124 additions. |

The master and playable sets use the following header.

```csv
question,answer_1,answer_2,answer_3,answer_4,correct_answer,difficulty,topic
```

`correct_answer` is the 1-based answer position. Across the 124 additions, each of the four positions is correct 31 times. The two optional editorial columns record the difficulty on a 1–10 scale and the primary topic. The application reads the six gameplay columns.

For a random draw, choose the master and enable **Randomize question order** or use `--random`. Every question has the same chance of appearing. The numbered sets offer fixed rounds that progress from lower to higher difficulty. Concatenating the numbered sets in order and then the remainder, without their headers, exactly reproduces the master.

## Topic and difficulty profile

The editorial goal is roughly one eighth of the master in each topic, with half of each topic at difficulty 4 or 5. For the current bank, an equal share would be about 115 questions per topic. Each cell below counts questions at that difficulty. The target row gives the desired percentages **within each topic**.

| Primary topic | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Law and historical books | 11 | 15 | 26 | 66 | 52 | 44 | 32 | 15 | 0 | 0 | 261 |
| Poetry and wisdom | 0 | 1 | 4 | 13 | 12 | 6 | 9 | 6 | 3 | 0 | 54 |
| Prophets | 2 | 1 | 3 | 12 | 17 | 18 | 16 | 8 | 3 | 0 | 80 |
| Gospels and teachings of Jesus | 8 | 8 | 12 | 33 | 34 | 14 | 9 | 2 | 0 | 0 | 120 |
| Acts and the early church | 0 | 2 | 8 | 16 | 24 | 13 | 5 | 5 | 0 | 0 | 73 |
| Letters and Revelation | 0 | 3 | 9 | 14 | 26 | 11 | 10 | 8 | 0 | 0 | 81 |
| Church history, missions, and biography | 0 | 0 | 4 | 6 | 26 | 40 | 46 | 51 | 25 | 2 | 200 |
| Theology, worship, and hymns | 0 | 0 | 6 | 8 | 20 | 6 | 6 | 3 | 1 | 0 | 50 |
| **All questions** | **21** | **30** | **72** | **168** | **211** | **152** | **133** | **98** | **32** | **2** | **919** |
| Target share | 2% | 5% | 11% | 24% | 26% | 16% | 8% | 5% | 2% | 1% | 100% |

Choose the topic from the fact a player needs to recall. For example, Elijah on Mount Carmel belongs to the historical books, Isaiah's temple vision to Prophets, and Elijah as an example of prayer in James to Letters and Revelation. Use Acts for people, places, and events in its narrative. Use church history for later figures, councils, missions, and translations. Questions about a belief, worship practice, or hymn belong to theology, worship, and hymns.

### Rating a question

Read the prompt **with all four choices** and estimate how a regular churchgoer would answer. These are editorial judgments. Player results could support a later recalibration.

| Score | What the player recalls | Example from the master |
| --- | --- | --- |
| 1–2 | A central figure or event recognizable on sight | Jesus' birthplace (1) |
| 3 | A familiar story detail with a helpful cue | The number of sheep before one was lost in Luke 15 (3) |
| 4 | Something recognizable from regular reading, teaching, or worship | The image of a tree by streams in Psalm 1 (4) |
| 5 | Familiar material that takes a moment to place | The island where Paul landed after the shipwreck (5) |
| 6–7 | A detail that usually takes focused reading or study | The Roman governor alarmed by Paul's speech about judgment (6) |
| 8–10 | An increasingly specialized name, number, text, or historical distinction | The lawyer named in Titus (8), the pair of psalms attributed to Solomon in their headings (9), the bishop who defended Quartodeciman observance against Victor of Rome (10) |

**Priorities for additions.** Worship and wisdom remain the two smallest topics. At levels 4–5, worship now has 28 questions out of 50 and wisdom has 25 out of 54. Further additions can widen coverage with prayers of thanksgiving, congregational responses, psalms of lament, and wisdom sayings about fairness and generosity. Church history has 200 questions, with just 32 at levels 4–5. Favor accessible material when revising those items. Across the master, 379 of 919 questions (41.2%) fall at 4–5.

## Use a Set

Choose a numbered CSV in the GUI, or run this from the repository root:

```sh
uv run python make_trivia_countdown.py input.mp4 sample_objects/sets/trivia_set_001.csv
```

With the default timing settings, all 23 questions require a video at least **312.5 seconds (5 minutes 12.5 seconds)** long. See [Timing and Video Capacity](../docs/03-usage-and-reference.md#timing-and-video-capacity) for the calculation and timing options.

## Collection Review

The original 43 CSVs contained 1,279 data rows, including full-batch/split-file copies and the five-question demo. Their disposition is:

| Disposition | Original rows |
| --- | ---: |
| Retained as distinct questions | 795 |
| Repeated prompts or equivalent tested facts | 438 |
| Non-Bible/non-church topics | 38 |
| Unsupported or ambiguous premises | 8 |
| **Total** | **1,279** |

Of the 795 retained questions, 51 received wording or answer-choice clarifications. For example, Philip in Acts 8 is identified as an evangelist, traditional authorship is qualified, and Reuel is no longer offered as a wrong alternative to Jethro. The eight excluded ambiguous rows represent six distinct questions, some of which had split-file copies; see the [audit notes](audit/README.md).

The review compared the fact being tested, not just matching strings. Different wording, reversed question/answer direction, and reordered choices did not make a repeated fact new. Distinct details about the same person or event remain separate questions. The [source table](audit/new_question_sources.csv) records a passage, hymn stanza, or historical or liturgical reference for each addition. Entries 101–112 cover poetry and wisdom. Entries 113–124 cover prayers, creeds, worship practices, and hymns.

## Editing and Splitting

Treat `master_trivia.csv` as the active source of truth. The files in `sets/` are snapshots, so edits to the master do not automatically update them. The audit tables document this consolidation; their row references must be updated if questions are reordered or removed.

For other CSVs, the repository's splitter can create parts beside its input:

```sh
uv run python csv_splitter.py /path/to/questions.csv 23
```

It writes `questions_part_001.csv`, `questions_part_002.csv`, and so on. Every part repeats the header and contains at most 23 data records; the last part contains any smaller remainder. A header is not counted as a question. This replaces the previous behavior that appended leftovers to an oversized last part. Existing matching part filenames are overwritten, but obsolete parts from earlier runs are not removed; use a clean working folder when re-splitting. This generic command does not recreate the curated `sets/` filenames or mix questions by topic and difficulty.
