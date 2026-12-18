"""Exercise the paid paths with local response samples only."""
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import zipfile
import json
import scan

HERE = Path(__file__).resolve().parent


class TestScan(unittest.TestCase):
    def test_replay(self):
        with zipfile.ZipFile(HERE / "The_Hold_Detector_Evidence.zip") as z:
            prose = z.read("Prose.txt").decode()
            groups = [(k, z.read(f"GPTZero/{k}.txt").decode()) for k in ("01-06", "07-12")]
            pangram = json.loads(z.read("Pangram.json"))
            records = [json.loads(z.read(f"GPTZero/{k}.json")) for k, _ in groups]
        calls = []

        def respond(host, route, token, body=None):
            calls.append(route)
            if host == scan.GPTZERO:
                self.assertEqual(route, "/v2/predict/text")
                doc = body["document"]
                record = next(r for r in records if r["text_sha256"] == scan.sha(doc))
                self.assertEqual(record["model"], body["modelVersion"])
                return {"documents": [dict(record, inputText=doc)], "neatVersion": "5.0b"}
            self.assertEqual(host, scan.PANGRAM)
            item = {"id": "book-" + scan.sha(prose)[:12], "text": prose}
            job = {"bulk_id": "example-job"}
            if route == "/bulk":
                self.assertEqual(body, {"items": [item], "model": "pangram-4"})
                return dict(job, failed_items=[])
            if route == "/bulk/example-job":
                return dict(job, status="succeeded")
            self.assertEqual(route, "/bulk/example-job/results?offset=0&limit=100")
            return dict(job, items=[dict(id=item["id"], result=pangram)])

        with tempfile.TemporaryDirectory() as d, patch.object(scan, "api", respond):
            folder = Path(d)
            self.assertEqual("\n\n".join(t for _, t in groups), prose)
            for _ in range(2):
                scan.gptzero(folder, groups, "offline", scan.GPT_MODEL)
                scan.pangram(folder, prose, "offline")
            self.assertEqual(len(calls), 5)

    def test_order_and_limits(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            for n in range(1, 13):
                (folder / f"{n:02}.txt").write_text(str(n)*10000, encoding="utf-8")
            prose, parts = scan.prepare(folder, 1)
            self.assertEqual([k for k, _ in parts], ["01-06", "07-12"])
            self.assertTrue(prose.endswith("12"*10000))
            (folder / "02.txt").unlink()
            with self.assertRaises(ValueError):
                scan.prepare(folder, 1)

    def test_ambiguous_post_is_not_repeated(self):
        with tempfile.TemporaryDirectory() as d:
            receipt = Path(d) / "receipt.json"
            with self.assertRaises(TimeoutError):
                scan.cached(receipt, lambda: (_ for _ in ()).throw(TimeoutError()))
            with self.assertRaises(ValueError):
                scan.cached(receipt, lambda: self.fail("duplicate POST"))


if __name__ == "__main__":
    unittest.main()
