"""Check blind reader ratings and scene-by-scene word retention offline."""
import argparse
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

CATEGORIES = (
    "Character consistency", "Plot and scene continuity", "Natural prose",
    "Dialogue", "Emotional depth", "Narrative voice", "Pacing",
    "Originality and imagery",
)
WEIGHTS = (20, 20, 15, 15, 10, 10, 5, 5)
QUALITY_TARGET = Decimal("8.50")
RETENTION_TARGET = Decimal("0.80")
HALF_POINTS = {Decimal(n) / 2 for n in range(2, 21)}
EXAMPLE = Path(__file__).resolve().with_name("the-hold-scores.json")


def words(text):
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", text.casefold().replace("’", "'"))


def lcs(left, right):
    """Length of the longest common subsequence, using a bitset per word."""
    masks = {}
    for j, word in enumerate(right):
        masks[word] = masks.get(word, 0) | (1 << j)
    rises = 0
    for word in left:
        candidates = rises | masks.get(word, 0)
        rises = candidates & ~(candidates - ((rises << 1) | 1))
    return rises.bit_count()


def scenes(folder):
    if not folder.is_dir():
        raise ValueError(f"Missing scene folder {folder}")
    names = set()
    for file in folder.iterdir():
        if file.suffix.lower() == ".txt":
            if file.is_symlink() or not file.is_file():
                raise ValueError(f"Expected a regular text file at {file}")
            names.add(file.name)
    ordered = [f"{n:02d}.txt" for n in range(1, len(names) + 1)]
    if not names or names != set(ordered):
        raise ValueError(f"Use consecutive 01.txt, 02.txt, … files in {folder}")
    return ordered


def scene_counts(raw, edited):
    if raw.resolve() == edited.resolve():
        raise ValueError("Supply separate Raw and Edited folders")
    names = scenes(raw)
    if names != scenes(edited):
        raise ValueError("The two scene folders must contain matching filenames")
    counts = []
    for name in names:
        a, b = (words((folder / name).read_text(encoding="utf-8-sig"))
                for folder in (raw, edited))
        if not a or not b:
            raise ValueError(f"Both versions of {name} need at least one word")
        counts.append({"raw": len(a), "edited": len(b), "matched": lcs(a, b)})
    return counts


def reader_scores(data):
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object containing scores")
    if "categories" in data and data["categories"] != list(CATEGORIES):
        raise ValueError("Keep the category order shown in scores.example.json")
    rows = data.get("scores")
    if not isinstance(rows, list) or len(rows) != 3:
        raise ValueError("Enter exactly three readers’ scores")
    weighted = []
    for n, row in enumerate(rows, 1):
        if not isinstance(row, list) or len(row) != len(WEIGHTS):
            raise ValueError(f"Reader {n} needs exactly eight scores")
        total = Decimal(0)
        for label, value, weight in zip(CATEGORIES, row, WEIGHTS):
            if type(value) not in (int, float, Decimal):
                raise ValueError(f"Reader {n}, {label} needs a numeric score")
            score = Decimal(str(value))
            if not score.is_finite() or score not in HALF_POINTS:
                raise ValueError(f"Reader {n}, {label} must use 1–10 in half points")
            total += score * weight
        weighted.append(total / 100)
    return weighted


def aggregate(counts):
    if not isinstance(counts, list) or not counts:
        raise ValueError("Expected per-scene word counts")
    raw = edited = matched = 0
    for n, row in enumerate(counts, 1):
        if not isinstance(row, dict) or any(type(row.get(key)) is not int
                                            for key in ("raw", "edited", "matched")):
            raise ValueError(f"Invalid counts for scene {n}")
        if min(row["raw"], row["edited"]) < 1 or not 0 <= row["matched"] <= min(
            row["raw"], row["edited"]
        ):
            raise ValueError(f"Impossible counts for scene {n}")
        raw += row["raw"]
        edited += row["edited"]
        matched += row["matched"]
    return raw, edited, matched


def fmt(value):
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def report(readers, counts):
    raw, edited, matched = aggregate(counts)
    quality = sum(readers) / len(readers)
    retention = Decimal(matched) / raw
    coverage = Decimal(matched) / edited
    quality_pass = quality >= QUALITY_TARGET
    retention_pass = retention >= RETENTION_TARGET
    print(f"{len(counts)} scenes | {matched:,} normalized words matched in order")
    print("Weighted reader scores", " / ".join(fmt(r) for r in readers))
    print(f"Quality {fmt(quality)}/10  (target 8.50)  "
          f"{'PASS' if quality_pass else 'REVISE'}")
    print(f"Raw wording retained {fmt(100 * retention)}%  ({matched:,} of {raw:,}, "
          f"target 80%)  {'PASS' if retention_pass else 'REVISE'}")
    print(f"Share of edited words matched {fmt(100 * coverage)}%  "
          f"({matched:,} of {edited:,})")
    return 0 if quality_pass and retention_pass else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
        usage="%(prog)s Raw Edited scores.json | %(prog)s --example")
    parser.add_argument("--example", action="store_true",
                        help="recalculate The Hold from published scores and counts")
    parser.add_argument("paths", nargs="*", type=Path, metavar="PATH")
    args = parser.parse_args(argv)
    if len(args.paths) != (0 if args.example else 3):
        parser.error("Pass Raw Edited scores.json or --example")
    try:
        source = EXAMPLE if args.example else args.paths[2]
        data = json.loads(source.read_text(encoding="utf-8-sig"), parse_float=Decimal)
        readers = reader_scores(data)
        if args.example:
            print("The Hold | Derived from archived reader scores and scene counts.")
            print("This example does not read the manuscript or run new reviews.")
            counts = data.get("scene_counts")
        else:
            if source.resolve() == EXAMPLE or "scene_counts" in data:
                raise ValueError("Enter three new reviews using scores.example.json")
            counts = scene_counts(*args.paths[:2])
        return report(readers, counts)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
