"""Verify The Hold's published detector evidence offline. Requires Python 3.10+."""

import argparse
import csv
import hashlib
import io
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

EVIDENCE = Path(__file__).resolve().with_name("The_Hold_Detector_Evidence.zip")
RESULTS = "The_Hold_Detector_Results.csv"
# Anchor the file checksums to the published edition, even if someone repacks it.
MANIFEST_SHA256 = "f703e36239dd8ad8e9fcb43964d9fcd1f8c1ec7df9648bb9840f9f85241b4d24"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_evidence(path):
    """Read only in memory and verify every member before parsing the reports."""
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        check(len(names) == len(set(names)), "Duplicate ZIP entry")
        check(sum(f.file_size for f in archive.infolist()) <= 5_000_000,
              "Unexpected size for this edition")
        manifest = archive.read("SHA256SUMS")
        check(sha(manifest) == MANIFEST_SHA256, "The published SHA256SUMS has changed")
        files = {}
        for line in manifest.decode("utf-8").splitlines():
            digest, name = line.split("  ", 1)
            files[name] = archive.read(name)
            check(sha(files[name]) == digest, f"SHA-256 mismatch for {name}")
        check(set(names) == set(files) | {"SHA256SUMS"}, "Unexpected ZIP contents")
        return files


def pangram(files):
    report = json.loads(files["Pangram.json"])
    prose = files["Prose.txt"]
    text = report["text"]
    # Pangram returns one LF for each pair in the submitted manuscript.
    check(text == prose.decode("utf-8").replace("\n\n", "\n"), "Pangram text mismatch")
    check(report["stage"] == "STAGE_SUCCESS", "Incomplete Pangram scan")
    segments = report["windows"]
    cursor = 0
    for i, segment in enumerate(segments, 1):
        end = segment["end_index"]
        check(segment["start_index"] == cursor and end > cursor
              and segment["text"] == text[cursor:end], f"Pangram segment {i} mismatch")
        cursor = end
    check(cursor == len(text), "Incomplete Pangram segment coverage")
    confidence = Counter(s["confidence"] for s in segments)
    human = sum(s["label"] == "Human Written" for s in segments)
    check(human == len(segments) == report["num_human_segments"]
          and report["prediction_short"] == "Human", "Pangram human count mismatch")
    check(report["num_ai_segments"] == report["num_ai_assisted_segments"] == 0,
          "Pangram AI counts disagree with segment labels")
    check(all(isinstance(s["is_humanized"], bool) for s in segments),
          "Invalid Pangram humanizer flag")
    return dict(detector="Pangram", version=report["version"], chapters="1–12",
                words=len(text.split()), input_sha256=sha(prose),
                classification=report["prediction_short"], human_probability_pct="",
                human_segments=human, ai_segments=report["num_ai_segments"],
                ai_assisted_segments=report["num_ai_assisted_segments"],
                humanizer_flags=sum(s["is_humanized"] for s in segments),
                high_confidence_segments=confidence["High"],
                medium_confidence_segments=confidence["Medium"],
                input_file="Prose.txt", result_file="Pangram.json")


def gptzero(files, chapters):
    stem = "GPTZero/" + chapters
    data = files[stem + ".txt"]
    text = data.decode("utf-8")
    report = json.loads(files[stem + ".json"])
    check(report["text_sha256"] == sha(data) and report["echo_matches"] is True,
          f"{stem} input mismatch")
    check(report["chapters"] == chapters and report["words"] == len(text.split())
          and report["characters"] == len(text), f"{stem} coverage mismatch")
    for kind in ("sentences", "paragraphs"):
        detail = json.loads(files[f"{stem}-{kind}.json"])
        check(len(detail) == report[kind], f"{stem} {kind} count mismatch")
    probs = report["class_probabilities"]
    check(report["predicted_class"] == max(probs, key=probs.get) == "human"
          and report["document_classification"] == "HUMAN_ONLY",
          f"{stem} classification mismatch")
    return dict(detector="GPTZero", version=report["neat_version"],
                chapters="–".join(str(int(n)) for n in chapters.split("-")),
                words=len(text.split()), input_sha256=sha(data),
                classification=report["predicted_class"],
                human_probability_pct=f"{100 * probs['human']:.2f}",
                input_file=stem + ".txt", result_file=stem + ".json")


def verify(path):
    files = read_evidence(path)
    full = pangram(files)
    halves = [gptzero(files, chapters) for chapters in ("01-06", "07-12")]
    combined = b"\n\n".join(files[row["input_file"]] for row in halves)
    check(combined == files["Prose.txt"], "GPTZero inputs do not reconstruct Prose.txt")
    reader = csv.DictReader(io.StringIO(files[RESULTS].decode("utf-8")))
    check(reader.fieldnames == list(full), "Unexpected CSV columns")
    rows = list(reader)
    check(len(rows) == 3, "Expected three CSV results")
    for row, expected in zip(rows, [full, *halves]):
        for field, value in row.items():
            check(field in full and value == str(expected.get(field, "")),
                  f"CSV mismatch for {expected['result_file']} in {field}")

    print(f"Verified {len(files)} file checksums and all 3 CSV results offline.")
    print(f"Both detectors covered the same {full['words']:,} words.")
    print("Prose.txt SHA-256", full["input_sha256"])
    total = full["human_segments"] + full["ai_segments"] + full["ai_assisted_segments"]
    print(f"Pangram {full['version']} rated {full['human_segments']}/{total} segments human "
          f"({full['high_confidence_segments']} high, {full['medium_confidence_segments']} "
          "medium confidence).")
    print(f"  {full['ai_segments']} AI-generated, {full['ai_assisted_segments']} AI-assisted, "
          f"{full['humanizer_flags']} humanizer flags.")
    for row in halves:
        print(f"GPTZero {row['version']} chapters {row['chapters']} "
              f"— {row['human_probability_pct']}% human probability")
        print("  Input SHA-256", row["input_sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, default=EVIDENCE,
                        help="Defaults to the evidence ZIP beside this script.")
    args = parser.parse_args()
    try:
        verify(args.archive)
    except (OSError, zipfile.BadZipFile, RuntimeError, KeyError, TypeError,
            ValueError, csv.Error) as exc:
        print(f"Verification failed — {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
