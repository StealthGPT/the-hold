# Review a novel and measure what survived the edit

Use Python 3.10 or newer. Run the commands in the folder containing `evaluate.py`. The evaluator runs offline, reads local files, and makes no API calls. You supply three independent ratings. It calculates their weighted mean and measures word retention.

## Check the published example

```sh
python3 evaluate.py --example
```

For *The Hold*, the three blind AI readers each gave the edited manuscript **8.90/10**. The edit retained **22,154 of 27,537** normalized words from the raw rewrite in order, or **80.45%**. The matched words account for **71.29%** of the edited text.

This calculation uses the 24 recorded scores and 36 scene counts in `the-hold-scores.json`. It reproduces the arithmetic. It does not read the book, repeat the reviews or run an AI detector.

## 1. Freeze the manuscript

Keep the unedited Super responses in `Raw` and the corresponding finished scenes in `Edited`. Each folder needs the same sequence of UTF-8 text files, starting with `01.txt`, `02.txt` and continuing through `99.txt`, `100.txt` and so on. Use one file per scene. Keep chapter titles and other added headings out of both folders. Store notes and manuscript exports elsewhere.

Save a copy of both folders for each round. Prepare one reading copy from the current edited scenes in order. Preserve chapter boundaries and scene breaks. Use a neutral filename like `Wren.txt`. Remove the byline, tool names, review notes and version history. Give every reader the same complete text. Keep this copy with the scores so you can tell which version received them.

## 2. Get three blind readings

Start three fresh, isolated AI sessions. Choose a model that can read the complete book. For the closest comparison with *The Hold*, use the same model family for all three readers. Keep the writing agents and their conversation history out of the review sessions. Record model names, dates and the version reviewed separately.

Give each reader only the reading copy and the prompt below. Keep the scoring thresholds, weights, past scores, detector results and other readers’ feedback private until all three reports are in.

```text
Read the attached short novel from beginning to end.
If you need to read in chunks, cover every chapter in order.
If you cannot access the whole book, stop and say where you stopped.

Judge the manuscript on its own merits. Give exactly eight scores
from 1 to 10 in half-point increments, in this order.

1. Character consistency
2. Plot and scene continuity
3. Natural prose
4. Dialogue
5. Emotional depth
6. Narrative voice
7. Pacing
8. Originality and imagery

Name one highlight and the two leading weaknesses, with chapters.
Flag any serious continuity errors. Do not edit the manuscript.
```

Check that each reader reached the ending. If a session missed part of the text, resolve the access issue and repeat that reading. Keep the first complete review from each reader, including low scores. Save their comments for the next edit. AI ratings are subjective and can vary across runs.

## 3. Enter the scores

Copy `scores.example.json` to `scores.json`. In a plain-text editor, replace every `null` with the corresponding number from each review. The three rows under `scores` belong to readers 1, 2 and 3. Within each row, use the order below. Enter numbers like `8` or `8.5` without quotes. Keep the category names and order unchanged.

| Column | Criterion | Weight |
| --- | --- | ---: |
| 1 | Character consistency | 20% |
| 2 | Plot and scene continuity | 20% |
| 3 | Natural prose | 15% |
| 4 | Dialogue | 15% |
| 5 | Emotional depth | 10% |
| 6 | Narrative voice | 10% |
| 7 | Pacing | 5% |
| 8 | Originality and imagery | 5% |

## 4. Evaluate both targets

```sh
python3 evaluate.py Raw Edited scores.json
```

**Quality** must average at least **8.50/10**. The calculation multiplies each rating by its weight, sums the eight contributions for each reader and averages the three reader totals. The rating belongs to the edited book.

**Retention** must reach **80%** across the book. The evaluator folds case, treats straight and curly apostrophes inside words alike and ignores other punctuation. This is why the normalized word totals can differ from a word processor’s count. For each scene, it finds the longest sequence of matching words that appear in the same order in both versions. It allows intervening words and uses each occurrence at most once. A word moved to a different scene cannot match its original occurrence.

The evaluator adds up the matches and divides by the total normalized raw words. Longer scenes carry proportionally more weight. The additional figure for the share of edited words matched uses the final word count as its denominator. Adding a new paragraph can lower that share while leaving retention unchanged. Neither metric tells you who originated a word.

Both targets use unrounded values. A result that rounds up to 80.00% can still fall short. Exit status `0` means both targets passed, `1` means revise, and `2` means check the input files or scores.

If a target falls short, revisit scenes the readers identified. Compare each against its raw counterpart, keeping useful phrasing and repairing errors in meaning, timing or voice. Save the changes as a new version and repeat the full blind review before claiming a new score.

To check the evaluator itself, run `python3 -B test_evaluate.py`. Its tests use local examples and require no accounts.
