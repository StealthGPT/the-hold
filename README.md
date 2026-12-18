# The Hold

**[Download the entire kit](https://github.com/StealthGPT/the-hold/archive/refs/heads/main.zip)** · [Copy the full prompt](The_Hold_Replication_Prompt.txt) · [Read the PDF](book/The_Hold_by_StealthGPT_Super.pdf) · [Get the EPUB](https://raw.githubusercontent.com/StealthGPT/the-hold/main/book/The_Hold_by_StealthGPT_Super.epub)

We wrote a 31,034-word novella, rewrote it with [StealthGPT Super](https://www.stealthgpt.ai/feature/ai-humanizer), edited all 36 scenes and sent the finished prose to Pangram and GPTZero. This repository includes the book, the prompt, the Python scripts and the detector reports. [Read the experiment](https://www.stealthgpt.ai/blog/can-ai-write-a-book).

## Write your own book

1. Download the ZIP above and extract it into a private folder. Open that folder in an AI coding agent that can read files and run Python.
2. Copy [the full prompt](The_Hold_Replication_Prompt.txt) into the agent. Fill in **MY BOOK** with your premise, genre, voice, ending, byline and budget. You can also start with a draft you already have.
3. Run the offline checks below. Your agent can plan and draft before you connect paid services. For live rewrites or scans, use your own API keys in the environment. Keep keys out of the prompt.

[Rewrite settings](REWRITE.md) · [Blind review and scoring](REVIEW.md) · [EPUB and PDF export](EXPORT.md) · [Results CSV](The_Hold_Detector_Results.csv) · [Detector evidence](The_Hold_Detector_Evidence.zip)

## Verify the published results offline

Use Python 3.10 or newer in the folder containing this README. No account or extra packages are required. On Windows, substitute `py -3` for `python3`. Leave `The_Hold_Detector_Evidence.zip` zipped.

```sh
python3 verify.py
python3 evaluate.py --example
python3 -B -m unittest discover
```

The first command compares the manuscript, submissions, returned classifications and CSV using the stored checksums. Look for 31,034 words, Pangram 39/39 human segments and GPTZero human probabilities of 98.74% and 99.37%. The second recalculates 8.90/10 and 80.45% from the recorded review scores and scene counts. The last runs local tests with simulated network responses. New writing, reviews and paid scans can yield different results.

## Run the workflow by hand

1. Give your writing agent [AGENTS.md](AGENTS.md) and a brief. The agent handles drafting and literary edits. For an existing book, split it into numbered scene files. Make a folder called `Draft` next to this README. Use UTF-8, one scene per file, from `01.txt` onward. Leave one blank line between paragraphs. Keep headings, notes and front matter separate.
2. Run `python3 rewrite.py Draft Raw` to preview the passages. Follow [REWRITE.md](REWRITE.md) for the paid run and recovery. Set `STEALTHGPT_API_KEY` in your terminal environment or secret manager. Never put a real key in an agent prompt, a script, or a file you share. When ready, run `python3 rewrite.py Draft Raw --live`.
3. Copy just the numbered text files from `Raw` into a new `Edited` folder, then edit those copies. Check the last paragraph of each passage alongside the first paragraph of the next. Keep a ledger with each person's knowledge, exact promises, deadlines and the location of props. For example, a missing earring back explains why someone has photos of her ear on her phone. Check that the reason survives the rewrite.
4. Follow [REVIEW.md](REVIEW.md). Ask three blind readers to score the whole edited book. Fill in `scores.json` from the provided template. Run `python3 evaluate.py Raw Edited scores.json`. Revise specific scenes if needed, then repeat the review on the new edition.
5. Freeze the files and run `python3 scan.py Edited`. Record the SHA-256. The default three scenes per chapter matches our book. The preview shows the number and size of requests. Run [the export step](EXPORT.md) on those same files to create an EPUB and printable HTML.
6. To buy new scans, set `GPTZERO_API_KEY` and/or `PANGRAM_API_KEY` in your environment. Choose **one** command below. Live commands send your story to the named services and use your accounts' credits. Check available units and rates first.

```sh
python3 scan.py Edited --live gptzero
python3 scan.py Edited --live pangram
python3 scan.py Edited --live both
```

## What the scripts reproduce

For *The Hold*, we used the Super web app for chapters 1–3, then automated chapters 4–12. The kit lets new authors use the API for every scene. The original continuation had 90 planned passages. We split one in two during processing, giving 91 retained responses. The code preserves the original planning algorithm. An interrupted or failed rewrite stops for inspection. There is no detector feedback loop.

We sent the final prose to [GPTZero](https://docs.gptzero.me/api-reference/) via POST /v2/predict/text with modelVersion 2026-11-04-base. Our text exceeded the 150,000-character limit, so we divided it into two groups of six chapters. The script splits larger texts further at chapter boundaries. Use `--gpt-model` followed by an available model ID if you need a different version. Never average the returned document probabilities.

We submitted the entire book to the [Pangram Bulk API](https://docs.pangram.com/api-reference/bulk-api) as one item with model pangram-4, then polled the job and fetched its result. The returned version was 4.1. The service can update the version behind a selector. A very long book may require separate volumes. The preview estimates 100-word units from whitespace-delimited words.

The scan script saves inputs and private responses in `Scans/<prose SHA-256>/`. Use one process at a time. Repeating the same command uses saved results and resumes a pending Pangram job. A .started file without a response means a submission may have gone through. Check the provider's dashboard before removing that marker or resubmitting. If you change the prose, the SHA-256 and output folder change. Retain the previous reports with their original edition.

Keep your private working folder and API receipts out of public source control. The included detector evidence ZIP contains the released story text and sanitized results only.
