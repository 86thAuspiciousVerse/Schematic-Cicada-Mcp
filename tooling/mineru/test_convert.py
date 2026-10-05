"""Offline API doubles only; never use real credentials or cloud quota."""
import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import convert


class ConversionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.out = self.root / "job"
        self.env = patch.dict(os.environ, {"MINERU_API_TOKEN": "fake-test-credential"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def args(self, command, *extra):
        return convert.parse_args([command, "--out", str(self.out), *extra])

    def test_url_submit_and_duplicate_refusal(self):
        args = self.args("submit", "--url", "https://example.com/any.pdf")
        with patch.object(convert, "api_call", return_value={"task_id": "test-task"}) as call:
            convert.submit(args)
            with self.assertRaises(FileExistsError):
                convert.submit(args)
            self.assertEqual(call.call_count, 1)
            self.assertEqual(call.call_args.args[3]["model_version"], "vlm")
        text = (self.out / "task.json").read_text()
        self.assertNotIn("fake-test-credential", text)
        self.assertEqual(convert.load(self.out / "task.json")["task_id"], "test-task")

    def test_local_upload_not_exposed(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.args("submit", "--file", "example.pdf")

    def test_unknown_submission_retained_without_retry(self):
        with patch.object(convert, "api_call", side_effect=convert.requests.Timeout):
            with self.assertRaises(convert.requests.Timeout):
                convert.submit(self.args("submit", "--url", "https://example.com/any.pdf"))
        with patch.object(convert, "api_call") as call:
            with self.assertRaises(ValueError):
                convert.poll(self.args("poll"))
            call.assert_not_called()
        self.assertEqual(convert.load(self.out / "task.json")["submission"], "unconfirmed")

    def test_poll_url(self):
        self.out.mkdir()
        convert.save(self.out / "task.json", {"kind": "url", "task_id": "test-task"})
        with patch.object(convert, "api_call", return_value={"state": "running", "err_msg": "secret"}):
            convert.poll(self.args("poll"))
        self.assertEqual(convert.load(self.out / "status.json"), {"state": "running"})

    def test_done_preserves_download_url(self):
        self.out.mkdir()
        convert.save(self.out / "task.json", {"kind": "url", "task_id": "test-task"})
        with patch.object(convert, "api_call", return_value={
                "state": "done", "full_zip_url": "https://example.com/result.zip"}):
            convert.poll(self.args("poll"))
        self.assertEqual(convert.load(self.out / "download.json")["full_zip_url"],
                         "https://example.com/result.zip")

    def test_archive_safe_and_traversal_rejected(self):
        self.out.mkdir()
        good = self.out / "full.zip"
        with zipfile.ZipFile(good, "w") as archive:
            archive.writestr("full.md", "fixture")
        dest = convert.extract_archive(good, self.out)
        self.assertEqual((dest / "full.md").read_text(), "fixture")
        for name in ("../escape", "..\\escape", "C:/escape"):
            bad = self.root / "bad.zip"
            with zipfile.ZipFile(bad, "w") as archive:
                archive.writestr(name, "fixture")
            with self.assertRaises(ValueError):
                convert.extract_archive(bad, self.out)

    def test_fetch_existing_archive_and_repeat(self):
        self.out.mkdir()
        with zipfile.ZipFile(self.out / "full.zip", "w") as archive:
            archive.writestr("full.md", "fixture")
        with patch.object(convert.requests, "get") as call:
            convert.fetch(self.args("fetch"))
            convert.fetch(self.args("fetch"))
            call.assert_not_called()

    def test_errors_do_not_echo_secrets(self):
        stderr = io.StringIO()
        with patch.object(convert, "submit", side_effect=ValueError("fake-test-credential")), \
                contextlib.redirect_stderr(stderr):
            self.assertEqual(convert.main(["submit", "--out", str(self.out), "--url", "https://example.com/x"]), 1)
        self.assertNotIn("fake-test-credential", stderr.getvalue())

    def test_archive_limits_checked_before_decompression(self):
        self.out.mkdir()
        archive_path = self.out / "full.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr("full.md", "fixture")
        with zipfile.ZipFile(archive_path) as archive, \
                patch.object(convert, "MAX_UNPACKED_BYTES", 1), \
                patch.object(archive, "testzip") as crc:
            with self.assertRaises(ValueError):
                convert.validate_archive(archive)
            crc.assert_not_called()
        with patch.object(convert, "MAX_ARCHIVE_BYTES", 1):
            with self.assertRaises(ValueError):
                convert.extract_archive(archive_path, self.out)

    def test_missing_credential(self):
        with patch.dict(os.environ, {"MINERU_API_TOKEN": ""}):
            with self.assertRaises(ValueError):
                convert.credential(self.args("poll"))


if __name__ == "__main__":
    unittest.main()
