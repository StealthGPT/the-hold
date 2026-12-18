"""Offline checks. All HTTPS connections are mocked."""
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

import rewrite


class TestRewrite(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.draft = Path(folder.name) / "Draft"
        self.draft.mkdir()
        self.raw = Path(folder.name) / "Raw"
        self.args = [str(self.draft), str(self.raw)]
        self.source = self.draft / "01.txt"
        self.source.write_text("One scene.", encoding="utf-8")
        for mock in (patch("rewrite.time.sleep"), patch("sys.stdout", io.StringIO()),
                     patch.dict(os.environ, {"STEALTHGPT_API_KEY": "offline-example"})):
            mock.start()
            self.addCleanup(mock.stop)
        network = patch("rewrite.http.client.HTTPSConnection")
        self.conn = network.start()
        self.addCleanup(network.stop)

    def test_whole_paragraphs(self):
        paragraphs = [("word " * n).strip() for n in (110, 130, 185, 69, 215)]
        text = "\n\n".join(paragraphs)
        chunks = rewrite.split(text)
        self.assertEqual([len(s.split()) for s in chunks], [240, 254, 215])
        self.assertEqual("\n\n".join(chunks), text)
        self.assertEqual(len(rewrite.split("word " * 500)), 1)

    def test_dry_run_and_missing_key(self):
        os.environ.pop("STEALTHGPT_API_KEY")
        rewrite.main(self.args)
        with self.assertRaisesRegex(ValueError, "STEALTHGPT_API_KEY"):
            rewrite.main(self.args + ["--live"])
        self.conn.assert_not_called()
        self.assertFalse(self.raw.exists())

    def test_resume_then_cache(self):
        http = self.conn.return_value

        def response(code, stage, result=None):
            r = Mock(status=code)
            r.read.return_value = json.dumps(dict(runId="job", status=stage, result=result)).encode()
            return r

        http.getresponse.side_effect = [response(202, "queued"), TimeoutError(),
                                        response(200, "running"), response(200, "completed", "Done.")]
        with self.assertRaises(TimeoutError):
            rewrite.main(self.args + ["--live"])
        self.assertFalse((self.raw / "01.txt").exists())
        rewrite.main(self.args + ["--live"])
        rewrite.main(self.args + ["--live"])
        calls = http.request.call_args_list
        self.assertEqual([c.args[0] for c in calls], ["POST", "GET", "GET", "GET"])
        self.assertEqual(calls[-1].args[1], "/api/stealthify/runs/job")
        self.assertIn("idempotency-key", calls[0].args[3])
        self.assertEqual(json.loads(calls[0].args[2]), dict(text="One scene.", model="super",
                         outputFormat="text", rephrase=True, qualityMode="quality"))
        self.assertEqual((self.raw / "01.txt").read_text(encoding="utf-8"), "Done.\n")
        self.assertEqual(self.source.read_text(encoding="utf-8"), "One scene.")
        self.source.write_text("Different scene.", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "overwrite"):
            rewrite.main(self.args + ["--live"])
        self.assertEqual(len(http.request.call_args_list), 4)

    def test_failure_stops(self):
        with patch("rewrite.request", return_value={"runId": "job", "status": "failed"}) as api:
            with self.assertRaisesRegex(ValueError, "stopped"):
                rewrite.main(self.args + ["--live"])
            api.assert_called_once()
        self.assertFalse((self.raw / "01.txt").exists())


if __name__ == "__main__":
    unittest.main()
