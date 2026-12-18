# Rewrite your own scenes with StealthGPT Super

Use Python 3.10 or later. No packages are needed. Save each scene as UTF-8 plain text in a folder named `Draft`, with filenames such as `01.txt` and `02.txt`. Leave a blank line between paragraphs. Run the following from the folder containing `rewrite.py`.

```sh
python3 rewrite.py Draft Raw
```

The dry run lists passage sizes and cache hits without writing files or sending text. The splitter keeps paragraphs intact, aims for 239 words and favors 200–275 words. It reproduces the 90 planned passages for chapters 4–12 of *The Hold*. One passage was later divided during the original experiment. The median length of the 91 inputs behind the retained responses was 245 words.

To send your drafts, set `STEALTHGPT_API_KEY` in your environment using your [API](https://www.stealthgpt.ai/stealthapi) key. The live command uses API credits. Try one scene first.

```sh
python3 rewrite.py Draft Raw --live
```

The script submits one passage at a time with Super, quality mode, rephrasing enabled and plain text output. It saves each returned scene as `Raw/01.txt`, `Raw/02.txt` and so on. Copy those files to an `Edited` folder before revising. Check names, point of view, timing and the dialogue at each passage boundary.

Keep `Raw/.runs` private. It contains run IDs and the returned prose. After an interruption, repeat the same command to resume. Use one process per output folder. The script stops on failed runs. Review them in your dashboard. If you change a draft after saving its output, choose a fresh output folder. The script never calls a detector or reruns a scene to improve a score.

Run `python3 -B test_rewrite.py` for offline tests with simulated API responses.
