"""Offline self-checks. Run python3 -B test_evaluate.py in the kit directory."""
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from io import StringIO
import json
from pathlib import Path
import random
import tempfile
import unittest

import evaluate as ev


def slow_lcs(left, right):
    previous = [0] * (len(right) + 1)
    for a in left:
        row = [0]
        for j, b in enumerate(right):
            row.append(previous[j] + 1 if a == b else max(row[-1], previous[j + 1]))
        previous = row
    return previous[-1]


class TestEvaluation(unittest.TestCase):
    def run_cli(self, *args):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            try:
                code = ev.main([str(arg) for arg in args])
            except SystemExit as exc:
                code = exc.code
        return code, output.getvalue()

    def test_example(self):
        code, output = self.run_cli("--example")
        self.assertEqual(code, 0)
        for expected in ("Derived from archived", "36 scenes", "8.90/10",
                         "80.45%", "22,154 of 27,537", "71.29%"):
            self.assertIn(expected, output)

    def test_words(self):
        self.assertEqual(ev.words("“DON’T,” she said. It's a café-bar!"),
                         ["don't", "she", "said", "it's", "a", "café", "bar"])

    def test_lcs(self):
        rng = random.Random(2)
        for _ in range(150):
            a, b = (rng.choices("abcde", k=rng.randrange(22)) for _ in range(2))
            self.assertEqual(ev.lcs(a, b), slow_lcs(a, b))

    def test_weighting(self):
        row = [10, 9, 8, 7, 6, 5, 4, 3]
        scores = ev.reader_scores({"scores": [row, [10]*8, [1]*8]})
        self.assertEqual(scores, [Decimal("7.5"), Decimal(10), Decimal(1)])

    def test_invalid_panels(self):
        row = [9] * 8
        for rows in ([row] * 2, [row]*4, [row, row, row[:7]]):
            with self.assertRaises(ValueError):
                ev.reader_scores({"scores": rows})
        for bad in (None, -1, 0, 0.5, 8.75, 11, "9", True, float("nan")):
            with self.assertRaises(ValueError):
                ev.reader_scores({"scores": [row, [bad] + row[1:], row]})
        with self.assertRaises(ValueError):
            ev.reader_scores({"categories": list(reversed(ev.CATEGORIES)), "scores": [row]*3})

    def test_counts_checked(self):
        for match in [-1, True, 4]:
            with self.assertRaises(ValueError):
                ev.aggregate([dict(raw=3, edited=4, matched=match)])

    def test_cutoffs_before_rounding(self):
        scores = [Decimal("8.50")] * 3
        counts = [dict(raw=20000, edited=20000, matched=16000)]
        with redirect_stdout(StringIO()):
            self.assertEqual(ev.report(scores, counts), 0)
            counts[0]["matched"] -= 1
            self.assertEqual(ev.report(scores, counts), 1)
            counts[0]["matched"] += 1
            scores[1] -= Decimal("0.025")
            self.assertEqual(ev.report(scores, counts), 1)

    def test_local_book(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            raw, edited = root / "Raw", root / "Edited"
            raw.mkdir()
            edited.mkdir()
            (raw / ".runs").mkdir()
            for folder, texts in [(raw, ["red blue", "One two three"]),
                                  (edited, ["RED.", "One TWO three."])]:
                for n, text in enumerate(texts, 1):
                    (folder / f"{n:02}.txt").write_text(text, encoding="utf-8")
            template = ev.EXAMPLE.with_name("scores.example.json")
            self.assertEqual(self.run_cli(raw, edited, template)[0], 2)
            self.assertEqual(self.run_cli(raw, edited, ev.EXAMPLE)[0], 2)
            data = json.loads(template.read_text(encoding="utf-8"))
            data["scores"] = [[8.5]*8 for _ in range(3)]
            path = root / "scores.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            code, output = self.run_cli(raw, edited, path)
            self.assertEqual(code, 0)
            self.assertIn("80.00%", output)
            self.assertIn("100.00%", output)
            (raw / "01.txt").write_text("red blue green", encoding="utf-8")
            (edited / "02.txt").write_text("blue green One two three", encoding="utf-8")
            code, output = self.run_cli(raw, edited, path)
            self.assertEqual(code, 1)
            self.assertIn("4 of 6", output)
            self.assertEqual(self.run_cli(raw, raw, path)[0], 2)
            (edited / "02.txt").write_text(" ... ", encoding="utf-8")
            self.assertEqual(self.run_cli(raw, edited, path)[0], 2)
            (edited / "02.txt").unlink()
            self.assertEqual(self.run_cli(raw, edited, path)[0], 2)
            (raw / "02.txt").rename(raw / "03.txt")
            self.assertEqual(self.run_cli(raw, edited, path)[0], 2)


if __name__ == "__main__":
    unittest.main()
